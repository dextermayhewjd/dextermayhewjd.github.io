> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [精读草稿（四仓方案）](../../../mechanisms/repro-and-observability-trace/README.md) · [联立调研：评估/复现/沙箱](../searches/2026-12-04-eval-repro-sandbox.md)

# PR 锚点 · 实验复现与全链路 Trace / 可观测性（`repro_and_observability_trace`）

- **所属 Domain**：`Domain 07 · 千卡稳定性、容错与可观测性` · **跨仓覆盖**：`8/9`（`v1-baseline` 词表盲区检索口径）
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/repro_and_observability_trace.json](raw/repro_and_observability_trace.json)
- **检索口径**：属 `v1-baseline` 词表盲区重点方向，源自 [2026-12-04-eval-repro-sandbox.md](../searches/2026-12-04-eval-repro-sandbox.md)（共引用 23 条 PR，`04_shortlist` 命中 8 条）及全量 `01_features` 标题正则补充命中（46 条 PR）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. 确定性 Rollout、批不变性（Batch-Invariant）与轨迹重放** | `relax` [#279](https://github.com/redai-studio/Relax/pull/279)、[#761](https://github.com/redai-studio/Relax/pull/761)<br>`verl` [#7808](https://github.com/verl-project/verl/pull/7808)、[#8026](https://github.com/verl-project/verl/pull/8026)、[#8521](https://github.com/verl-project/verl/pull/8521)<br>`slime` [#361](https://github.com/THUDM/slime/pull/361)、[#2472](https://github.com/THUDM/slime/pull/2472) [OPEN]<br>`miles` [#1405](https://github.com/radixark/miles/pull/1405)、[#3354](https://github.com/radixark/miles/pull/3354)、[#4184](https://github.com/radixark/miles/pull/4184)、[#1030](https://github.com/radixark/miles/pull/1030) [OPEN]<br>`skyrl` [#2237](https://github.com/skyrl-project/SkyRL/pull/2237)<br>`prime-rl` [#4466](https://github.com/PrimeIntellect-ai/prime-rl/pull/4466)<br>`nemo-rl` [#3848](https://github.com/NVIDIA-NeMo/RL/pull/3848) [OPEN]、[#4830](https://github.com/NVIDIA-NeMo/RL/pull/4830) [CLOSED]<br>`areal` [#1593](https://github.com/areal-project/AReaL/pull/1593) [CLOSED]、[#1607](https://github.com/areal-project/AReaL/pull/1607) [CLOSED] | MERGED<br>OPEN<br>CLOSED | 通过确定性轨迹重放、关闭重叠调度器与批不变（batch-invariant）Actor forward/logprob 公式消除同版本数值漂移；记录 Bounded Sampling-Support 与 Trace witness ID 做跨轮与离线重放验证 |
| **2. ContextVar / Session-Centric Rollout Trace 与多端录盘** | `areal` [#539](https://github.com/areal-project/AReaL/pull/539)、[#591](https://github.com/areal-project/AReaL/pull/591)、[#1360](https://github.com/areal-project/AReaL/pull/1360) [OPEN]<br>`verl` [#2345](https://github.com/verl-project/verl/pull/2345)、[#2440](https://github.com/verl-project/verl/pull/2440)、[#6048](https://github.com/verl-project/verl/pull/6048)、[#6423](https://github.com/verl-project/verl/pull/6423)、[#8158](https://github.com/verl-project/verl/pull/8158) [OPEN]<br>`slime` [#1776](https://github.com/THUDM/slime/pull/1776)、[#2298](https://github.com/THUDM/slime/pull/2298)、[#1935](https://github.com/THUDM/slime/pull/1935) [OPEN]<br>`skyrl` [#1697](https://github.com/skyrl-project/SkyRL/pull/1697) [OPEN]；`roll` [#450](https://github.com/alibaba/ROLL/pull/450) [OPEN] | MERGED<br>OPEN | 在 Sample 内嵌 Span / Weave / MLflow / Trackio / 自动化 `ContextVar` Session Tracer 上统一采集多轮 tool call 与采样生成树，支持 Rollout Trace Timeline 查看 |
| **3. OTel 遥测、Observer 插件、Timeline 与精度调试器** | `miles` [#1654](https://github.com/radixark/miles/pull/1654)、[#1932](https://github.com/radixark/miles/pull/1932)、[#2030](https://github.com/radixark/miles/pull/2030)、[#2300](https://github.com/radixark/miles/pull/2300)、[#4550](https://github.com/radixark/miles/pull/4550)、[#4571](https://github.com/radixark/miles/pull/4571)<br>`relax` [#484](https://github.com/redai-studio/Relax/pull/484)、[#555](https://github.com/redai-studio/Relax/pull/555)、[#556](https://github.com/redai-studio/Relax/pull/556)、[#642](https://github.com/redai-studio/Relax/pull/642) [OPEN]、[#896](https://github.com/redai-studio/Relax/pull/896) [OPEN]<br>`nemo-rl` [#1534](https://github.com/NVIDIA-NeMo/RL/pull/1534)、[#5410](https://github.com/NVIDIA-NeMo/RL/pull/5410)、[#5020](https://github.com/NVIDIA-NeMo/RL/pull/5020) [OPEN]、[#3268](https://github.com/NVIDIA-NeMo/RL/pull/3268) [CLOSED]<br>`skyrl` [#1636](https://github.com/skyrl-project/SkyRL/pull/1636)<br>`verl` [#1762](https://github.com/verl-project/verl/pull/1762)、[#5986](https://github.com/verl-project/verl/pull/5986)<br>`slime` [#2333](https://github.com/THUDM/slime/pull/2333) [OPEN] | MERGED<br>OPEN<br>CLOSED | 通过训练观察者插件（Observer）、内置 Dashboard、Prometheus、Per-Worker Active/Idle Timeline、OpenTelemetry 日志/跨度与 `precision_debugger` 实现可观测与故障溯源 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [Score Centering + Bounded Sampling-Support Replay](score_centering_and_sampling_replay.md)**：`miles` [#3354](https://github.com/radixark/miles/pull/3354)、`skyrl` [#2237](https://github.com/skyrl-project/SkyRL/pull/2237)、`prime-rl` [#4466](https://github.com/PrimeIntellect-ai/prime-rl/pull/4466)（从可观测溯源推进到数值级采样支撑集合重放）。
- **交叉 [外部 Agent Harness / 沙箱 / 工具环境](agent_sandbox_harness.md)**：`verl` [#2345](https://github.com/verl-project/verl/pull/2345)、`miles` [#4550](https://github.com/radixark/miles/pull/4550)/[#4571](https://github.com/radixark/miles/pull/4571)（贯穿 Agent 多轮工具调用链与 Observer 观察接口）。
- **交叉 [全异步解耦与 Staleness 控流](fully_async_and_staleness.md)**：`miles` [#2030](https://github.com/radixark/miles/pull/2030)、`skyrl` [#1636](https://github.com/skyrl-project/SkyRL/pull/1636)（异步数据缓冲区的指标过滤与推理队列可观测）。
- **交叉 [VLM / Omni 全模态 RL 训练闭环](multimodal_vlm_omni_rl.md)**：`relax` [#761](https://github.com/redai-studio/Relax/pull/761)、`verl` [#8521](https://github.com/verl-project/verl/pull/8521)（多模态确定性设置与 replay manager）。

---

## 三、底座口径与阅读衔接

- 本项原属 `v1-baseline` 词表盲区（已写入 `domains.json` 待后续 `v2` 重跑），当前已建立**四仓精读草稿** [mechanisms/repro-and-observability-trace/README.md](../../../mechanisms/repro-and-observability-trace/README.md)（Slime `#2298` Sample 内嵌 Span + AReaL `#539/#591` Session Tracer + verl `#2345` + Miles `#1654`/`debug_data.py`）。
- 对应阅读清单位置 03（`#13`），已于 2026-12-08 经用户确认勾为 `☑ 已读`（专题文档仍保持 `draft`）。
