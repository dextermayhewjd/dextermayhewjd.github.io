# Server Mode / 独立推理服务化 · 阅读导航

[机制主文（草稿）](server-mode-rollout-mechanism.md) · [源码切口：取消穿透与准入闸门](implementations/server-mode-cancel-and-admission.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/server_mode_rollout.md) · [阅读记录](flow.md) · [跨框架检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [L1 白板卡](../../primers/d01-5-server-mode.md) · [返回机制对照](../README.md) · [Domain 01 第 5 项](../../README.md#mechanism-server_mode_rollout) · [阅读清单 #4](../../current-reading-list.md#reading-4)

**核心问题。** 把推理引擎从训练循环里的同步批调用抽出来、变成常驻独立服务（HTTP / OpenAI 兼容网关或异步引擎副本池）以后：一次多轮模型请求怎样同时绑定会话和单轮生成槽位？调用方超时、断连或取消时，取消信号怎样穿透到远端推理引擎释放 KV 与算力？在对外返回标准 OpenAI 回复的同时，对内又怎样原位带回训练必需的 `token_ids`、`logprobs` 和实际执行版本？

**三条硬不变量。**

1. 会话级 `session_id`（管多轮粘性路由与轨迹归集）与单轮请求级 `rid`（管引擎单次生成 slot）必须拆分，不能混用同一个 ID。
2. 取消必须穿透到远端释放引擎槽位，且必须先确认回包成功刷写给客户端，才能把本轮记入训练轨迹（防孤儿请求与幽灵轮次）。
3. 对外兼容标准 OpenAI 协议，对内必须随响应原位截留真实采样 `token_ids`、`logprobs` 和实际执行本轮生成的策略版本号。

**观察点。** 沿同一道多轮修代码任务 `task-42` 在策略 `v7` 下发起的第 2 轮模型请求看三件事：`Slime` 怎样通过 `OpenAIAdapter` + `sgl-router` 拆分双层 ID、先刷回包再记轨迹，并在断连/取消时查 `/workers` 扇出 `POST /abort_request`；`verl` 怎样在进程内嵌 `AsyncLLM` 的 `vLLMHttpServer` 副本中管理准入栅栏并在 `CancelledError` 时同进程直调 `engine.abort`；以及 `AReaL` 在网络断连无法证明远端已停时，为何用租约护栏做 Fail-Closed。

**停止位置。** 追到能按图四的步骤编号讲清：双层 ID 各自传给谁、哪一步断连发远端 `abort`、哪一步断连拒写轨迹、策略版本 `v7` 从哪带回。多轮前缀续接细节已在 [TITO 专题](../tito-token-continuity/README.md) 读过，本篇只回链。

## 今天从哪里读？

| 带着什么问题进来 | 主入口 | 里面有什么 |
| :--- | :--- | :--- |
| **精读服务化请求关联、远端取消穿透与训练元数据回传（第 1 层概览 · 推荐起点）** | [机制主文：一次请求发往独立推理服务，怎样绑定任务，取消怎样传到远端？](server-mode-rollout-mechanism.md) | 顶部口袋卡 · §0 开篇三图（去程双 ID 与回程分流 + 断连两类脏现场 + 三框架分工表） · §1 Slime 两幕竖向流图（图四-1/2） · §2 verl 两幕流图（图五-1/2） · §3 AReaL 租约 Fail-Closed（图六） |
| **定点核对取消与准入源码（第 2 层实感 · 按需查阅）** | [源码切口：取消穿透与准入闸门](implementations/server-mode-cancel-and-admission.md) | Slime `_respond` 先刷后记与 `/workers` 扇出 `abort`、verl `_admitting -= 1` 与同进程 `engine.abort`、AReaL `fail_pool` 固定提交裁剪源码 |
| **以后拿日志或 PR 做代码级对照（供 agent 查找）** | [主文 §4 代码核对清单](server-mode-rollout-mechanism.md#code-check) | 四条白板错觉各自要记住的一句话，以及遇到时去哪个函数、字段、行号查 |
| **先扫九仓 PR 聚类与检索线索** | [PR 锚点页（4 方向聚类）](../../snapshots/2026-12-04/anchors/server_mode_rollout.md) · [2026-12-04 跨仓盘点](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | 独立 Async Server / Router 常驻架构、独立服务下权重 Refit 与异步 Eval、服务化高阶载荷与架构试错 |

## 已核对的固定版本证据

| 锚点仓库 | 源码版本 | 角色定位 | 本篇核对的核心实现 |
| :--- | :--- | :--- | :--- |
| **Slime** | [8ec3d9edd9](https://github.com/THUDM/slime/tree/8ec3d9edd9d19ac08e989770dad502f9e3d4db89) | 跨进程纯 HTTP 网关 + 独立 Router 主锚点 | `OpenAIAdapter` 解析 `Bearer <sid>`；`BaseAdapter._run_turn` 先 `_respond` 再 `record_turn`；`call_sglang_generate` 拆分 `X-SMG-Routing-Key` 与单轮 `rid`；`_abort_sglang_request` 查 `/workers` 并发扇出中止；`Sample._apply_meta_info` 记录 `weight_version` |
| **verl** | [4f35088dd0](https://github.com/verl-project/verl/tree/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e) | 进程内嵌 `AsyncLLM` 双模副本主锚点 | `LLMServerClient` 粘性 `acquire_server(session_id)` 与每轮新铸 `_vllm_request_id`；`vLLMHttpServer` 同进程挂载 FastAPI 与 Ray RPC、`_park_until_admitted` 准入闸门、`CancelledError` 直调 `engine.abort` 及 `global_steps` 回传 |
| **AReaL** | [112f6643fc](https://github.com/areal-project/AReaL/tree/112f6643fcbcaabea0af3c28983488f277a758a8) | 租约护栏 Fail-Closed 轻量对照 | `RouteClient.execute` 用 `asyncio.shield` 保护租约生命周期；HTTP 超时或 `5xx` 无法证明远端 SGLang 已停时拒扣租约并调 `fail_pool` 抛 `EXECUTION_UNCERTAIN`，成功时绑定发车 `lease.weight_version` |

> **分诊与轻量边界**：本专题遵循「横向机制 4 步轻量 Workflow」并按需进入二阶内部生长：聚焦 **PR 锚点页子方向 1（常驻独立服务 / Router 架构下的双层 ID 关联、超时/取消向远端穿透与训练元数据回传）**，第 1 层主文专注口袋卡与分幕原理图，第 2 层源码拆解沉至 `implementations/server-mode-cancel-and-admission.md`（不另建九仓 `reports/`）。其余方向显式留白如下：
>
> - **子方向 1 内部的路由调优扩展**：缓存命中 vs 排队等待的粘性路由权衡归 [#2 Prefix Cache 与会话亲和路由](../../current-reading-list.md#reading-2)；服务积压下的自适应并发限流与 PD 分离归 [#15 推理路由演进](../../current-reading-list.md#reading-15)。
> - **子方向 2（独立服务下的权重 Refit 与异步 Eval）**：本篇仅把“服务持有当前策略版本号并在换权窗口暂停/中止在途请求”作为控制面边界前提；跨进程权重传输归 [#21 增量权重同步](../delta-weight-sync/README.md) 与 Domain 04 `NIXL / CUDA IPC`，异步旁路 `EvalFleet` 已在 [#14 自动化评估](../automated-eval-and-judge/README.md) 精读。
> - **子方向 3（多模态 / OPD / 采样重放协议载荷）**：分别归 [#16 OPD](../../current-reading-list.md#reading-16)、[#19 MoE 路由重放](../../current-reading-list.md#reading-19)、[#20 采样支持集重放](../../current-reading-list.md#reading-20) 与 Domain 06 多模态。
> - **子方向 4（统一推理服务演进与架构试错）**：未合入 RFC 留在 [PR 锚点页](../../snapshots/2026-12-04/anchors/server_mode_rollout.md) 跟踪，仅在主文末尾折叠区保留 `prime-rl #1164 → #1187` 猴补丁回退的一条反证教训。
>
> 当前状态为 `draft`，尚未记录个人闭卷验收。
