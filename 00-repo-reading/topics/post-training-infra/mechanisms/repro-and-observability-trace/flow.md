# 实验复现与全链路 Trace / 可观测性 · 阅读交流记录

[专题导航](README.md) · [机制主文](repro-and-observability-trace-mechanism.md) · [上层决策日志](../../flow.md)

## 2026-12-07 · 对齐漏斗 Section 二 PR，按「方案 1 + Slime 内嵌 Span」落地 v1 草稿

**用户**

> 好的，那么先再重新看一下这里的实验复兴和全链路 trace 的可观测性，对这个 mechanism 先按照之前的 skill 或者说对应的方法，借鉴一下 agent sandbox 或者说 token into token out 的 continuity，看一下当时的流程。
> （贴出 2026-12-04 检索主稿全文）你有接见这里当时通过漏斗图筛选下来的 PR 里看那些这里的实验复现和 trace 的部分吗？
> 也就是说，这个方案不仅仅包含自动化评估部分，还有实验复现、全链路垂子可观测性以及沙浆变排部分。那么我们现在需要看的是这里的实验实现复现和全链路垂子可观测性部分，对吗
> 是否能够使用方案 1 的同时再加上 SLIME？因为 SAMPLE 中内嵌 SPAN 的部分，我记得我当时有简单读到过。
> 先给出这里的草稿

**助手核查与选型记录**

- 先对 `2026-12-04-eval-repro-sandbox.md` Section 二的 9 仓 PR 做了本地逐条核查：
  - **本机已落地直击 `#13`**：`verl #2345`（`rollout_trace.py`）、`AReaL #539/#591`（`perf_tracer.py`）、`slime #2298`（`trace_utils.py`）、`miles #1654` + `debug_data.py`。
  - **归口其他编号或非请求 Trace**：`miles #3354`（→ `#20`）、`verl #5986`（→ `#9`）、`miles #1405`（实为权重 witness 容错参数注入）。
  - **晚于本地提交或未 clone 的 PR**：`verl #8026`、`miles #4550/#4571/#1030`、`relax` / `skyrl` / `prime-rl` / `nemo-rl` 等仅作线索保留。
- 按用户最终选定 **方案 1 + Slime 内嵌 Span**，沿用 `#14` v2 轻量范式直接产出 3 文件专题草稿：
  - [README.md](README.md)：固定 4 仓版本表与上下游边界；
  - [repro-and-observability-trace-mechanism.md](repro-and-observability-trace-mechanism.md)：§0 开篇双小图（`ContextVar` 并发防串台 + 为什么裸重跑复现不出）→ §1 三家 Trace 落点对比（Slime `sample.trace` / AReaL `SessionTracer` / verl 外部平台）→ §2 Miles 一式三份录盘（JSONL sidecar / Parquet 看板列 / `.pt` 快照）→ §3 三层复现闭环（离线跳过采样回放 + CI 容忍 ULP 阈值注入 + 确定性边界）→ §4 白板错觉表与折叠函数树；
  - [flow.md](flow.md)：记录本轮核对结论与草稿产出。
- 当前状态：`draft`（v1 草稿待用户审阅开篇图并开展交互带读与闭卷故障验收；`#13` 保持 `☐` 未读）。
