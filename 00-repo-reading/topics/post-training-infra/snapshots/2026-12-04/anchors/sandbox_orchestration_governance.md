> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [精读草稿（Harbor + OpenSandbox）](../../../mechanisms/sandbox-orchestration-governance/README.md) · [联立调研：评估/复现/沙箱](../searches/2026-12-04-eval-repro-sandbox.md#三沙箱编排限流与排障--89-仓含-kubernetes-分工真相)

# PR 锚点 · 沙箱编排、限流与排障（`sandbox_orchestration_governance`）

- **所属 Domain**：`Domain 01 · Rollout 与轨迹样本构建` · **跨仓覆盖**：`8/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/sandbox_orchestration_governance.json](raw/sandbox_orchestration_governance.json)
- **检索口径**：属 `v1-baseline` 词表盲区项，源自 [2026-12-04-eval-repro-sandbox.md](../searches/2026-12-04-eval-repro-sandbox.md)（共引用 26 条 PR/Issue）及全量 `01_features` 标题正则补充命中（53 条 PR）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR / Issue | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. Harbor + 云/独立沙箱后端抽象** | `miles` Issue [#2804](https://github.com/radixark/miles/issues/2804) [OPEN]、[#2805](https://github.com/radixark/miles/pull/2805)、[#2806](https://github.com/radixark/miles/pull/2806)、[#2876](https://github.com/radixark/miles/pull/2876)、[#4756](https://github.com/radixark/miles/pull/4756)<br>`skyrl` [#923](https://github.com/skyrl-project/SkyRL/pull/923)、[#2695](https://github.com/skyrl-project/SkyRL/pull/2695)<br>`areal` [#1231](https://github.com/areal-project/AReaL/pull/1231)、[#1955](https://github.com/areal-project/AReaL/pull/1955) [OPEN]、[#1921](https://github.com/areal-project/AReaL/pull/1921) [OPEN]<br>`roll` [#384](https://github.com/alibaba/ROLL/pull/384)、[#251](https://github.com/alibaba/ROLL/pull/251)、[#522](https://github.com/alibaba/ROLL/pull/522) [OPEN]<br>`slime` [#1956](https://github.com/THUDM/slime/pull/1956)、[#2447](https://github.com/THUDM/slime/pull/2447) [OPEN]<br>`prime-rl` [#4375](https://github.com/PrimeIntellect-ai/prime-rl/pull/4375)、[#4381](https://github.com/PrimeIntellect-ai/prime-rl/pull/4381)、[#4898](https://github.com/PrimeIntellect-ai/prime-rl/pull/4898)<br>`relax` [#891](https://github.com/redai-studio/Relax/pull/891) [OPEN]；`verl` [#8657](https://github.com/verl-project/verl/pull/8657) [OPEN] | MERGED<br>OPEN | 对接 Harbor、E2B、Daytona、OpenSandbox、ROCK、Runta 等云/容器沙箱后端与 `env worker pools`；在 episode 结束时及时关闭远端沙箱防泄漏 |
| **2. 并发限流、健康监控与异步回收** | `skyrl` [#1074](https://github.com/skyrl-project/SkyRL/pull/1074)、[#1165](https://github.com/skyrl-project/SkyRL/pull/1165)<br>`miles` [#4150](https://github.com/radixark/miles/pull/4150)、[#260](https://github.com/radixark/miles/pull/260)、[#4264](https://github.com/radixark/miles/pull/4264)<br>`slime` [#2161](https://github.com/THUDM/slime/pull/2161)<br>`prime-rl` [#4883](https://github.com/PrimeIntellect-ai/prime-rl/pull/4883) | MERGED | 为 Harbor trials/sec 与最大并发加限流；轻量沙箱健康监控与后台探活；并发回收旧 attempt 沙箱池与 output store 引用清理 |
| **3. 基建故障过滤与细粒度恢复** | `miles` [#3617](https://github.com/radixark/miles/pull/3617) [OPEN]<br>`slime` [#405](https://github.com/THUDM/slime/pull/405)、[#1222](https://github.com/THUDM/slime/pull/1222)<br>`nemo-rl` [#4500](https://github.com/NVIDIA-NeMo/RL/pull/4500)<br>`relax` [#705](https://github.com/redai-studio/Relax/pull/705) | MERGED<br>OPEN | 显式丢弃纯基建故障（不污染指标与训练样本）；支持 Gym turn-level 与 Rollout 局部容错恢复 |
| **4. Kubernetes 编排剥离与能力抽象** | `prime-rl` [#3767](https://github.com/PrimeIntellect-ai/prime-rl/pull/3767)、[#4916](https://github.com/PrimeIntellect-ai/prime-rl/pull/4916) [OPEN]<br>`miles` [#4906](https://github.com/radixark/miles/pull/4906) [OPEN] | MERGED<br>OPEN | 主动移除仓内 Kubernetes/Helm 部署路径，改由集群能力接口或外部沙箱编排层负责调度 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [外部 Agent Harness / 沙箱 / 工具环境](agent_sandbox_harness.md)**：共享 48 条核心记录（如 `miles #4264`、`#4150`、`slime #1956`、`skyrl #923`、`roll #384`），`#1` 关注执行与轨迹交接，本项关注限流、健康检查、K8s 剥离与故障过滤。
- **交叉 [自动化评估体系](automated_eval_and_judge.md)**：`slime` [#2161](https://github.com/THUDM/slime/pull/2161)（评分协议与沙箱 RPC 鲁棒性）、`prime-rl` [#4375](https://github.com/PrimeIntellect-ai/prime-rl/pull/4375)（环境服务内化）。
- **交叉 [Straggler 诊断与弹性容错恢复](straggler_fault_tolerance.md)**：`slime` [#405](https://github.com/THUDM/slime/pull/405)、[#1222](https://github.com/THUDM/slime/pull/1222)（rollout engine 容错与 CI）。

---

## 三、底座口径与阅读衔接

- 本项目前属 `v1-baseline` 词表盲区，已写入 `domains.json` 供后续 `v2` 全量重跑获取扩散时滞；在 [评估/复现/沙箱联立调研](../searches/2026-12-04-eval-repro-sandbox.md) 中已作为第三部分独立成节。
- 进入 `mechanisms/` 精读（对应阅读清单位置 04 · `#5`）时，建议配合 [OpenSandbox 阅读入口](../../../../../repositories/opensandbox/README.md) 与 [Kubernetes 专题入口](../../../../../repositories/kubernetes/README.md)，优先核对 `skyrl #1074`（限流）、`miles #4150` / `#3617`（健康监控与基建失败丢弃）和 `prime-rl #4883`（后台并发清理）。
