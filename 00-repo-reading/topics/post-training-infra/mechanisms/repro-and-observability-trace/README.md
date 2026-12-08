# 实验复现与全链路 Trace / 可观测性 · 阅读导航

[机制主文（草稿）](repro-and-observability-trace-mechanism.md) · [切口一：跨边界 Trace](implementations/cross-boundary-trace-propagation.md) · [切口二：落盘与双阀门](implementations/tiered-rollout-dump-and-replay.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/repro_and_observability_trace.md) · [阅读记录](flow.md) · [评估/复现/沙箱检索主稿](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) · [返回机制对照](../README.md) · [Domain 07 第 2 项](../../README.md#mechanism-repro_and_observability_trace) · [阅读清单 #13](../../current-reading-list.md#reading-13)

**核心问题。** 昨晚 `v10` 评测或训练跑出一道异常 `0.0` 分样本（`#12`），并发协程早已散场——框架怎样把同一道题跨协程与跨 HTTP 服务的步骤不串台地收进同一条 Trace，又怎样通过分层落盘与复现阀门在今早切开“昨晚采样采坏了”还是“下游训练/评分算坏了”？

**观察点。** 紧接 `#1 Agent Harness` 的修代码链路与 `#14 自动化评估` 的低分产出：追到 Slime 怎样用 `open_session` 显式传载体跨过 HTTP 边界、用 `ContextVar` 在协程内挂父子 Span 并随 `sample.trace` 导出（附 AReaL 本地耗时账本与 verl 外部平台轻对照）；再追到 Miles `save_debug_rollout_data()` 如何把单条 `Sample` 一拆三（`.jsonl` / `.parquet` / `.pt`），以及 `RolloutExecutor._get_rollout_data()` 两道阀门如何分别实现离线短路回放与 CI 吻合率对账注入。

**停止位置。** 追到能说清“同协程 `ContextVar` 与跨 HTTP 会话传递的分工”“三份落盘产物各自的消费方与 `pop('messages')` 瘦身原因”，以及“离线短路回放 vs CI 对账注入分别在测哪一端”。上游有效低分与跳过归因见 [自动化评估专题](../automated-eval-and-judge/README.md)，容器卡死与沙箱健康检查见 [#5 沙箱编排与排障](../../current-reading-list.md#reading-5)，底层算子确定性与数值重放见 [#9 训推分布对齐](../../current-reading-list.md#reading-9)、[#19 MoE 路由重放](../../current-reading-list.md#reading-19) 与 [#20 采样支持集重放](../../current-reading-list.md#reading-20)。

## 今天从哪里读？

| 带着什么问题进来 | 主入口 | 里面有什么 |
| :--- | :--- | :--- |
| **精读在线 Trace、分层落盘与双阀门回放（第 1 层概览 · 推荐起点）** | [机制主文：一道 0 分题怎样找回昨晚现场，又怎样切开是谁坏了？](repro-and-observability-trace-mechanism.md) | §0 开篇三图（`ContextVar` 防串台 + 复现二分路径 + 四仓三阶段坐标表） · §1 Slime 叠在 `#1` 骨架上的 `sample.trace` 双道泳道图（附 AReaL/verl 3 行落点对照） · §2 Miles `Sample` 一拆三扇出图 · §3 `_get_rollout_data` 双阀门图与排障选路表 · §4 代码核对清单 |
| **定点打穿源码切口（第 2 层实感 · 消除“空感”）** | [切口一：跨边界 Trace 接力](implementations/cross-boundary-trace-propagation.md) · [切口二：分层落盘与复现路线](implementations/tiered-rollout-dump-and-replay.md) | 切口一：Slime `_TRACE_STACK` + 跨 HTTP `open_session` 源码、`#12` 事件 JSON 标本与 verl 抽样短路对照；切口二：Miles 三份落盘字段切片、双阀门源码与 verl `#8026` 批不变算子对照 |
| **以后拿日志或 PR 做代码级对照（供 agent 查找）** | [主文 §4 代码核对清单](repro-and-observability-trace-mechanism.md#code-check) | 四条白板错觉各自要记住的一句话，以及遇到时去哪个函数、字段、行号查 |
| **先扫九仓 PR 聚类与检索线索** | [PR 锚点页（3 方向聚类）](../../snapshots/2026-12-04/anchors/repro_and_observability_trace.md) · [2026-12-04 检索主稿](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) | 来自 `runs/v1-baseline` 的跨仓 PR 聚类（确定性重放与批不变性、`ContextVar` Rollout Trace、OTel / Dashboard / 分层录盘） |

## 已核对的固定版本证据

| 锚点仓库 | 源码版本 | 角色定位 | 本篇核对的核心实现与职责边界 |
| :--- | :--- | :--- | :--- |
| **Slime** | [18868a79](https://github.com/THUDM/slime/tree/18868a79b0b083a093798a94ed0f8cb4f71b9c14) | 在线留证主锚点（`#2298`） | 复用 `#1` 修代码主线：`open_session` 经 `export_trace`/`import_trace` 显式跨过 HTTP 边界，协程内双 `ContextVar` 栈自动挂父子 Span，最终随 `sample.trace` 导出。 |
| **Miles** | [cf91d625b3](https://github.com/radixark/miles/tree/cf91d625b3074f480b31ddcfd6604298407899f3) | 分层落盘与回放主锚点（`#1654` + `debug_data.py`） | `save_debug_rollout_data()` 一次拆出 `.jsonl`（并 `pop("messages")` 瘦身）、`.parquet` 看板点读列与 `.pt` 快照；`_get_rollout_data()` 提供离线短路回放与 `RolloutDataInjectionUtil` 阈值对账注入双阀门。 |
| **AReaL** | [ba237a1b](https://github.com/areal-project/AReaL/tree/ba237a1b21703417541c2f107adb923d8ca1f504) | 本地阶段账本轻对照（`#539/#591`） | `SessionTracer` + `atrace_session_phase` 靠 `ContextVar` 统计 `generate` / `toolcall` / `reward` 阶段耗时，满阈值批量 `os.fsync` 刷 JSONL 并支持写失败回滚。 |
| **verl** | [e5a627cf](https://github.com/verl-project/verl/tree/e5a627cf55c94d85406556854c2c1a22db4ff5e7) · [2b4ed682](https://github.com/verl-project/verl/commit/2b4ed6826a39205838d0ca004bdd942334dbe4b6) | 外部观测平台与批不变路线对照（`#2345` / `#8026`） | `RolloutTraceConfig` + `rollout_trace_attr` + `@rollout_trace_op` 对接 Weave / MLflow / Trackio（按步采样短路）；`#8026` 在 FSDP 引入 `enable_batch_invariance()` 与 sampler 同款 logprob 公式。 |

> **分诊与轻量边界**：本专题遵循「横向机制 4 步轻量 Workflow」并按需进入二阶内部生长：以 **在线 `ContextVar`/会话 Trace（子方向 2）+ 一式三份分层录盘（子方向 3 核心面）+ 轨迹级离线回放/CI 注入阀门（子方向 1 轨迹面）** 为核心主战场，在 `implementations/` 内只拆 **2 篇源码切口**（不另建 `examples/` 独立脚本目录与九仓 `reports/`）。**集群级通用 OTel / Prometheus / Observer 插件**作为外围观测层仅保留落点对照；**底层算子级 Batch-Invariant 前向**在切口二给出 verl `#8026` 路线对照，其余概率/路由重放继续**显式留白**并交接给 `#9`、`#19`、`#20`（跨仓 PR 聚类详见 [PR 锚点页](../../snapshots/2026-12-04/anchors/repro_and_observability_trace.md) 与主文末尾折叠区）。当前文档状态为 `draft`；已于 2026-12-08 经用户确认完成首轮收口并记为 `☑ 已读`（`ContextVar` 可结合 Python 异步第 24 单元继续巩固）。
