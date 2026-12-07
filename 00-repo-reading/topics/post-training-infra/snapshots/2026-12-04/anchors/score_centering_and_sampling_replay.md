> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [联立调研：无标签热点聚类](../searches/2026-12-04-unlabeled-cluster-discovery.md)

# PR 锚点 · Score Centering + Bounded Sampling-Support Replay（`score_centering_and_sampling_replay`）

- **所属 Domain**：`Domain 03 · 训练打包与训推一致性` · **跨仓覆盖**：`5/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/score_centering_and_sampling_replay.json](raw/score_centering_and_sampling_replay.json)
- **检索口径**：属 `v1-baseline` 词表盲区 Cluster 1，源自 [2026-12-04-unlabeled-cluster-discovery.md](../searches/2026-12-04-unlabeled-cluster-discovery.md)（共 6 条实证锚点）及全量 `01_features` 标题正则补充命中（106 条 PR）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. 截断采样支撑集（Top-K / Top-P）记录与跨轮回传** | `miles` [#2200](https://github.com/radixark/miles/pull/2200)、[#2595](https://github.com/radixark/miles/pull/2595)、[#3354](https://github.com/radixark/miles/pull/3354)<br>`skyrl` [#2237](https://github.com/skyrl-project/SkyRL/pull/2237)<br>`prime-rl` [#3431](https://github.com/PrimeIntellect-ai/prime-rl/pull/3431)、[#4286](https://github.com/PrimeIntellect-ai/prime-rl/pull/4286)<br>`nemo-rl` [#5006](https://github.com/NVIDIA-NeMo/RL/pull/5006)、[#5034](https://github.com/NVIDIA-NeMo/RL/pull/5034)<br>`relax` [#769](https://github.com/redai-studio/Relax/pull/769) [OPEN]、[#836](https://github.com/redai-studio/Relax/pull/836)、[#882](https://github.com/redai-studio/Relax/pull/882) [OPEN] | MERGED<br>OPEN | 推理采样器在 top-k/top-p 截断后采集当时的有效候选集（如 CSR 压缩或向量化捕获），并在多轮交互中传回训练端重放，避免全词表软最大化分母不一致 |
| **2. Score Centering 训练目标与 bypass / IcePop 组合** | `slime` [#2405](https://github.com/THUDM/slime/pull/2405)、[#2406](https://github.com/THUDM/slime/pull/2406)、[#2457](https://github.com/THUDM/slime/pull/2457)、[#2487](https://github.com/THUDM/slime/pull/2487) [OPEN]<br>`verl` [#8010](https://github.com/verl-project/verl/pull/8010)、[#8196](https://github.com/verl-project/verl/pull/8196)、[#8199](https://github.com/verl-project/verl/pull/8199)、[#8983](https://github.com/verl-project/verl/pull/8983) [OPEN]<br>`miles` [#3622](https://github.com/radixark/miles/pull/3622)、[#3623](https://github.com/radixark/miles/pull/3623)、[#3625](https://github.com/radixark/miles/pull/3625)<br>`areal` [#1797](https://github.com/areal-project/AReaL/pull/1797)、[#1817](https://github.com/areal-project/AReaL/pull/1817)、[#1855](https://github.com/areal-project/AReaL/pull/1855)、[#1884](https://github.com/areal-project/AReaL/pull/1884)、[#1941](https://github.com/areal-project/AReaL/pull/1941)<br>`skyrl` [#2484](https://github.com/skyrl-project/SkyRL/pull/2484)、[#2608](https://github.com/skyrl-project/SkyRL/pull/2608)<br>`relax` [#440](https://github.com/redai-studio/Relax/pull/440)、[#636](https://github.com/redai-studio/Relax/pull/636)<br>`nemo-rl` [#4818](https://github.com/NVIDIA-NeMo/RL/pull/4818)<br>`prime-rl` [#4012](https://github.com/PrimeIntellect-ai/prime-rl/pull/4012)、[#4176](https://github.com/PrimeIntellect-ai/prime-rl/pull/4176)、[#4232](https://github.com/PrimeIntellect-ai/prime-rl/pull/4232) | MERGED<br>OPEN | 基于记录的候选分布做概率中心化（score centering），在 FSDP/Megatron/TP/CP 下与 TIS / IcePop / bypass REINFORCE 组合，对齐采样分布并压缩偏差 |
| **3. 投机解码兼容与偏差诊断指标** | `prime-rl` [#4466](https://github.com/PrimeIntellect-ai/prime-rl/pull/4466)<br>`nemo-rl` [#5168](https://github.com/NVIDIA-NeMo/RL/pull/5168) [OPEN]、[#5102](https://github.com/NVIDIA-NeMo/RL/pull/5102) [OPEN]、[#5313](https://github.com/NVIDIA-NeMo/RL/pull/5313)<br>`miles` [#3625](https://github.com/radixark/miles/pull/3625) | MERGED<br>OPEN | 投机解码下仍保持 sampling replay 一致；上报采样器与训练端分布距离及候选集截断覆盖率诊断 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [外部 Agent Harness / 沙箱 / 工具环境](agent_sandbox_harness.md)**：`miles` [#2595](https://github.com/radixark/miles/pull/2595)、[#3623](https://github.com/radixark/miles/pull/3623)、`slime` [#2457](https://github.com/THUDM/slime/pull/2457)（Agent 多轮环境里跨轮次搬运并对齐采样支持集）。
- **交叉 [训推分布对齐（Mismatch / TIS / MIS / TOP）](train_infer_mismatch_tis_top.md)**：`verl` [#8010](https://github.com/verl-project/verl/pull/8010)、`relax` [#440](https://github.com/redai-studio/Relax/pull/440)（从被动校正比率升级到严格重放采样支持集）。
- **交叉 [实验复现与全链路 Trace / 可观测性](repro_and_observability_trace.md)**：`miles` [#3354](https://github.com/radixark/miles/pull/3354)、`prime-rl` [#4466](https://github.com/PrimeIntellect-ai/prime-rl/pull/4466)（数值级采样支撑重放）。

---

## 三、底座口径与阅读衔接

- 本项是 `runs/v1-baseline` 无监督聚类的第 1 大盲区簇（106 条标题命中、跨 6–7 仓急速扩散），对应阅读清单位置 16（`#20`）。
- 精读建议：先读 `miles #3354`（`docs/advanced/sampling-support-replay.md` 已在本地）理解 top-k/top-p 候选集合如何表示、搬运与重算概率，再对照 `skyrl #2237` 与 `prime-rl #4286`。
