# 沙箱编排、限流、超时回收与健康探测 · 阅读导航

[机制主文（草稿）](sandbox-orchestration-governance-mechanism.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/sandbox_orchestration_governance.md) · [阅读记录](flow.md) · [评估/复现/沙箱检索主稿](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) · [L1 白板卡](../../primers/d01-6-sandbox-orchestration.md) · [返回机制对照](../README.md) · [Domain 01 第 6 项](../../README.md#mechanism-sandbox_orchestration_governance) · [阅读清单 #5](../../current-reading-list.md#reading-5)

**核心问题。** RL 训练一次要同时跑几十到上千份沙箱。每一份沙箱从申请到释放，谁控制起箱速度、凭什么判断它可以用了、各层超时由谁设置、超时之后归到哪类失败，以及在正常收尾、超时和取消三条路径上，最终由谁把它删掉、谁来兜底？

**三条硬不变量。**

1. 基建故障不能伪装成 `reward = 0` 混进训练或指标。
2. 每个创建出来的沙箱，包括取消和超时路径，最终都要有回收责任人。
3. 「受理」不等于「完成」：创建返回 ID 不等于就绪，删除返回 `204` 不等于已回收。

**观察点。** 沿同一条 Harbor trial（后端为 OpenSandbox 的 Kubernetes 部署）看四件事：调用方怎样限流（SkyRL `AsyncRateLimiter`、Harbor `TrialQueue`）；`OpenSandboxEnvironment._create_sandbox` 怎样等就绪、怎样快速失败；`Trial` 里几层超时怎样嵌套并归类到 `ErrorPolicy`；`_finalize` 发出删除后，OpenSandbox Server 与控制器怎样接力回收，`expireTime` 怎样兜底。

**停止位置。** 追到能按图一的步骤编号讲清：每一步失败时异常归到哪类、样本去哪、沙箱由谁删。Kubernetes 调度与 Pod 启动只当地基，见 [Kubernetes 专题](../../../../repositories/kubernetes/README.md)；OpenSandbox 创建与删除的请求细节已在 [OpenSandbox 阅读入口](../../../../repositories/opensandbox/README.md) 读过，本篇只回链。

## 今天从哪里读？

| 带着什么问题进来 | 主入口 | 里面有什么 |
| :--- | :--- | :--- |
| **一份沙箱的一生：限流、就绪、超时、回收（推荐起点）** | [机制主文：一份沙箱从申请到删除，每一步谁负责？](sandbox-orchestration-governance-mechanism.md) | §0 四泳道生命周期图（图一，步骤 ①–⑦） · §1 两道限流闸（图二） · §2 三种「就绪」与快速失败（图三） · §3 嵌套超时与归类（图四） · §4 回收接力、兜底与失败出口表（图五） |
| **以后拿日志或 PR 做代码级对照（供 agent 查找）** | [主文 §5 代码核对清单](sandbox-orchestration-governance-mechanism.md#code-check) | 白板错觉各自要记住的一句话，以及遇到时去哪个函数、字段、配置项查 |
| **先扫九仓 PR 聚类与检索线索** | [PR 锚点页（4 方向聚类）](../../snapshots/2026-12-04/anchors/sandbox_orchestration_governance.md) · [2026-12-04 检索主稿](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) | 云/独立沙箱后端抽象、并发限流与健康监控、基建故障过滤、Kubernetes 编排剥离 |

## 已核对的固定版本证据

| 锚点仓库 | 源码版本 | 角色定位 | 本篇核对的核心实现 |
| :--- | :--- | :--- | :--- |
| **Harbor** | `v0.25.0` · [fdba28fc](https://github.com/harbor-framework/harbor/tree/fdba28fc411e47e8765420a1a063b4918fce3def) | 调用方主锚点（与 `#14` 同一版本） | `TrialQueue` 并发信号量与重试；`Trial` 的环境启动超时、Agent 超时、`_finalize` 与 `_stop_agent_environment`；`OpenSandboxEnvironment` 的创建重试、自定义就绪等待、`_safe_kill`；`ErrorPolicy` 归类 |
| **OpenSandbox** | [c86fd198](https://github.com/opensandbox-group/OpenSandbox/tree/c86fd198fe45474bfc6394da10b033396e33b3d1) | 沙箱服务主锚点（与既有阅读同一版本） | Server 的 K8s 读写令牌桶、创建等待与失败回滚、`delete_sandbox` / `delete_workload` 的「仅受理」语义；控制器 `expireTime` 到期删除与 `reconcileDeletion` |
| **SkyRL** | [0c1a0f02](https://github.com/skyrl-project/SkyRL/tree/0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95)（本机 HEAD） | RL 训练端轻量对照 | `AsyncRateLimiter`（速率令牌 + 并发名额）包住整次 `trial.run()`；`HarborGenerator` 对无评分结果的 trial 重试，最终失败置 loss mask `[0]` |

> **分诊与轻量边界**：本专题遵循「横向机制 4 步轻量 Workflow」。按 2026-12-08 用户确认，主战场为 **就绪与健康探测、超时归类、回收接力**，并按用户要求把 **调用方限流** 纳入主战场（PR 锚点页子方向 2 的「限流」部分）。以下显式留白：
>
> - **运行期健康看板**（`miles` [#4150](https://github.com/radixark/miles/pull/4150)）：属可观测性，且不在 `#14` 所用的 Miles 固定提交 `cf91d625b3` 内，归 [#13 Trace / 可观测性](../repro-and-observability-trace/README.md)。
> - **基建失败显式丢弃**（`miles` [#3617](https://github.com/radixark/miles/pull/3617) [OPEN]）：分类规则已在 [#14 自动化评估](../automated-eval-and-judge/README.md) 的 `ErrorPolicy` 读过，本篇只在 §4 出口表引用，并用 SkyRL 的 loss mask 做一处对照。
> - **云/独立沙箱后端抽象**（子方向 1）与 **Kubernetes 编排剥离**（子方向 4，`prime-rl` [#3767](https://github.com/PrimeIntellect-ai/prime-rl/pull/3767)）：地基与外溢，只保留 PR 索引。
> - **预热池领取**（OpenSandbox `poolRef`、Agent Sandbox WarmPool）：属沙箱后端内部，见 [OpenSandbox Topic 02](../../../../repositories/opensandbox/topics/02-kubernetes-backend/README.md) 与 [Agent Sandbox](../../../../repositories/agent-sandbox/README.md)。
>
> 当前文档状态为 `draft`；已于 2026-12-09 经用户确认完成首轮收口并记为 `☑ 已读`（`§0` 之上已补入脑内常驻口袋卡）。
