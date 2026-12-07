> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md)

# PR 锚点 · 训推分布对齐（Mismatch / TIS / MIS / TOP）（`train_infer_mismatch_tis_top`）

- **所属 Domain**：`Domain 03 · 训练打包与训推一致性` · **跨仓覆盖**：`5/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/train_infer_mismatch_tis_top.json](raw/train_infer_mismatch_tis_top.json)
- **扩散基准**：Originator = `skyrl`（2025-08-15 [#145](https://github.com/skyrl-project/SkyRL/pull/145)） · 1st→4th 扩散时滞 `95d` · 全量 `01_features` 主命中共 **34 条 PR**（`04_shortlist` 主命中 6 条，5/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. TIS / MIS 截断重要性采样基础落地** | `skyrl` [#145](https://github.com/skyrl-project/SkyRL/pull/145)、[#570](https://github.com/skyrl-project/SkyRL/pull/570)、[#579](https://github.com/skyrl-project/SkyRL/pull/579)<br>`verl` [#2953](https://github.com/verl-project/verl/pull/2953)、[#3984](https://github.com/verl-project/verl/pull/3984)<br>`nemo-rl` [#1348](https://github.com/NVIDIA-NeMo/RL/pull/1348)、[#1899](https://github.com/NVIDIA-NeMo/RL/pull/1899)、[#5213](https://github.com/NVIDIA-NeMo/RL/pull/5213)、[#5428](https://github.com/NVIDIA-NeMo/RL/pull/5428) [OPEN]<br>`areal` [#930](https://github.com/areal-project/AReaL/pull/930)、[#1843](https://github.com/areal-project/AReaL/pull/1843)<br>`prime-rl` [#1300](https://github.com/PrimeIntellect-ai/prime-rl/pull/1300) [CLOSED] | MERGED<br>OPEN<br>CLOSED | 对 rollout 与 trainer logprob 偏差做截断重要性采样（TIS/MIS/seq-mask-tis），从逐轮逐步训练（`StepWiseGenerator`）到两阶段 Ascend 校正全覆盖 |
| **2. 解耦 Mismatch 监控指标与校正开关** | `slime` [#690](https://github.com/THUDM/slime/pull/690)、[#948](https://github.com/THUDM/slime/pull/948)、[#1483](https://github.com/THUDM/slime/pull/1483) [OPEN]<br>`miles` [#3322](https://github.com/radixark/miles/pull/3322) [OPEN] | MERGED<br>OPEN | 支持在不开启 TIS 校正时单独观测训推 KL/比例偏移（mismatch metrics）并配合跳过重算、FP8 链路排障 |
| **3. 演进至 Bypass Mode、Score Centering 与支持集对齐** | `verl` [#8010](https://github.com/verl-project/verl/pull/8010)、[#8961](https://github.com/verl-project/verl/pull/8961) [OPEN]、[#8983](https://github.com/verl-project/verl/pull/8983) [OPEN]<br>`relax` [#440](https://github.com/redai-studio/Relax/pull/440)<br>`areal` [#1084](https://github.com/areal-project/AReaL/pull/1084) [CLOSED] | MERGED<br>OPEN<br>CLOSED | 探索跳过老旧重算的 bypass-mode REINFORCE / PPO-clip 结合 score centering 与 learner 重算截断支撑集对齐 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [Score Centering + 截断采样支撑集重放](score_centering_and_sampling_replay.md)**：`verl` [#8010](https://github.com/verl-project/verl/pull/8010)、`relax` [#440](https://github.com/redai-studio/Relax/pull/440)（从单纯 TIS 比率截断走向记录 top-k/top-p 采样支撑集与得分中心化）。
- **交叉 [全异步解耦与 Staleness 控流](fully_async_and_staleness.md)**：`skyrl` [#579](https://github.com/skyrl-project/SkyRL/pull/579)、`verl` [#3984](https://github.com/verl-project/verl/pull/3984)（Off-Policy 版本滞后与引擎后端数值差异共同表现为 logprob mismatch）。
- **交叉 [FP8 / NVFP4 / QAT 训推低精度闭环](fp8_fp4_qat_low_precision.md)**：`slime` [#948](https://github.com/THUDM/slime/pull/948)（FP8 rollout 与 FP8 train 下的 TIS 稳态实验）。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（5/9 仓合入，扩散仅 95 天）；目前尚未建立 `mechanisms/` 精读专题，对应阅读清单位置 14（`#9`）。
- 建议先读 `slime #690`（怎么在不加 TIS 的前提下度量 mismatch）与 `verl #3984`（通用 off-policy rollout correction），再往 `score_centering_and_sampling_replay` 延伸。
