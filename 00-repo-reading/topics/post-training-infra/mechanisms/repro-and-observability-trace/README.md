# 实验复现与全链路 Trace / 可观测性 · 阅读导航

[机制主文（草稿）](repro-and-observability-trace-mechanism.md) · [阅读记录](flow.md) · [评估/复现/沙箱检索主稿](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) · [返回机制对照](../README.md) · [Domain 07 第 2 项](../../README.md#mechanism-repro_and_observability_trace) · [阅读清单 #13](../../current-reading-list.md#reading-13)

**核心问题。** 昨天 `v10` 评测或训练跑出一条异常 `0` 分样本，并发协程早已结束——框架怎样靠全链路 Trace 把同一道题跨推理、工具和评分的步骤串在一起，又怎样通过录盘、离线回放与注入校验在今天确定性重演昨晚的故障、拆开“采坏了”还是“训/评坏了”？

**观察点。** 紧接 `#14 自动化评估`：追到三家如何用 `ContextVar` 防并发串台并把 Trace 放进不同落点（`Sample` 内嵌载体 / 会话阶段时间线 / 外部观测平台）、`save_debug_rollout_data()` 如何一式三份拆分对话/看板列/回放快照，以及 `RolloutDataInjectionUtil` 如何在容忍 ULP 微漂的同时拦截权重真实发散。

**停止位置。** 追到能画清“三类 Trace 载体差异”“三件套录盘分工”以及“离线回放 vs 在线注入校验”的边界。上游失败样本产出见 [自动化评估专题](../automated-eval-and-judge/README.md)，容器卡死与沙箱健康检查见 [#5 沙箱编排与排障](../../current-reading-list.md#reading-5)，底层数值与算子重放边界见 [#9 训推分布对齐](../../current-reading-list.md#reading-9)、[#19 MoE 路由重放](../../current-reading-list.md#reading-19) 与 [#20 采样支持集重放](../../current-reading-list.md#reading-20)。

## 今天从哪里读？

| 带着什么问题进来 | 主入口 | 里面有什么 |
| :--- | :--- | :--- |
| **精读全链路 Trace 与三层复现闭环（推荐起点）** | [机制主文：一条低分样本怎样查清现场，又怎样确定性重演？](repro-and-observability-trace-mechanism.md) | §0 开篇双图（并发防串台 + 为什么重跑复现不出） · §1 Slime/AReaL/verl 三路 Trace · §2 Miles 一式三份录盘 · §3 三层复现闭环 · §4 白板错觉表与折叠函数树 |
| **先扫九仓检索线索与 PR 分布** | [2026-12-04 检索主稿：自动化评估、复现与沙箱](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) | 来自 `runs/v1-baseline` 的 Section 二跨仓 PR 清单（确定性轨迹重放 / 批不变性 / OTel / 观测面板） |

## 已核对的固定版本证据

| 锚点仓库 | 源码版本 | 漏斗 PR 线索 | 本篇核对的核心实现与职责边界 |
| :--- | :--- | :--- | :--- |
| **Slime** | [18868a79](https://github.com/THUDM/slime/tree/18868a79b0b083a093798a94ed0f8cb4f71b9c14) | `#2298` | `sample.trace` 内嵌载体、`ContextVar` 双栈防并发串台、SGLang PD 子段自动展开、`trace_next_attempt` 与 `export_trace`/`import_trace` 跨边界透传。 |
| **AReaL** | [ba237a1b](https://github.com/areal-project/AReaL/tree/ba237a1b21703417541c2f107adb923d8ca1f504) | `#539` & `#591` | `SessionTracer` 以任务/会话为中心聚合 `generate` / `toolcall` / `reward` 阶段耗时，`atrace_session_phase` 靠 `ContextVar` 自动配对并支持 JSONL 批量刷盘与失败回滚。 |
| **verl** | [e5a627cf](https://github.com/verl-project/verl/tree/e5a627cf55c94d85406556854c2c1a22db4ff5e7) | `#2345` | `RolloutTraceConfig` + `rollout_trace_attr` + `rollout_trace_op` 对接 Weave / MLflow / Trackio 外部平台，支持按 worker 采样与 `token2text` 解码上报。 |
| **Miles** | [cf91d625b3](https://github.com/radixark/miles/tree/cf91d625b3074f480b31ddcfd6604298407899f3) | `#1654` + `debug_data.py` | `save_debug_rollout_data()` 一次输出 JSONL 对话 sidecar + Parquet 看板列 + `.pt` 快照；`load_debug_rollout_data()` 离线回放与 `RolloutDataInjectionUtil` 注入校验。 |

> 本专题遵循「横向机制 4 步轻量 Workflow」：直接用上述 4 仓已核对的漏斗 PR 固定版本讲清 Trace 与复现主线，暂不另建 `implementations/` 与九仓 `reports/`。本机未拉取或归口其他编号的 PR 在主文第 4 节折叠区如实标明边界；当前状态为 `draft`，尚未记录个人闭卷验收。
