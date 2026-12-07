> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md)

# PR 锚点 · FP8 / NVFP4 / QAT 训推低精度闭环（`fp8_fp4_qat_low_precision`）

- **所属 Domain**：`Domain 04 · 权重同步与低精度闭环` · **跨仓覆盖**：`8/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/fp8_fp4_qat_low_precision.json](raw/fp8_fp4_qat_low_precision.json)
- **扩散基准**：Originator = `skyrl`（2025-08-20 [#169](https://github.com/skyrl-project/SkyRL/pull/169)） · 1st→4th 扩散时滞 `91d` · 全量 `01_features` 主命中共 **458 条 PR**（`04_shortlist` 主命中 24 条，8/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. FP8 训练、Blockwise Scaling 与 Rollout 同步** | `skyrl` [#169](https://github.com/skyrl-project/SkyRL/pull/169)、[#1898](https://github.com/skyrl-project/SkyRL/pull/1898)、[#2399](https://github.com/skyrl-project/SkyRL/pull/2399)<br>`nemo-rl` [#543](https://github.com/NVIDIA-NeMo/RL/pull/543)、[#3294](https://github.com/NVIDIA-NeMo/RL/pull/3294)<br>`verl` [#3519](https://github.com/verl-project/verl/pull/3519)<br>`areal` [#758](https://github.com/areal-project/AReaL/pull/758)、[#802](https://github.com/areal-project/AReaL/pull/802)、[#1087](https://github.com/areal-project/AReaL/pull/1087)、[#1861](https://github.com/areal-project/AReaL/pull/1861)<br>`slime` [#561](https://github.com/THUDM/slime/pull/561)、[#2262](https://github.com/THUDM/slime/pull/2262)<br>`prime-rl` [#1909](https://github.com/PrimeIntellect-ai/prime-rl/pull/1909)、[#2166](https://github.com/PrimeIntellect-ai/prime-rl/pull/2166)<br>`relax` [#57](https://github.com/redai-studio/Relax/pull/57)、[#767](https://github.com/redai-studio/Relax/pull/767)<br>`roll` [#492](https://github.com/alibaba/ROLL/pull/492) [OPEN] | MERGED<br>OPEN | 分块 FP8（block scaling / UE8M0）训练与 DeepGEMM-FP8 推理；打通 TE FP8 到 PyTorch FP8 直接转换；修复 TP > 1 下 FP8 rollout 同步与 MXFP8 refit 开销 |
| **2. 原生 NVFP4 / MXFP4 训练与 Blackwell 闭环** | `verl` [#7971](https://github.com/verl-project/verl/pull/7971)、[#8287](https://github.com/verl-project/verl/pull/8287)<br>`skyrl` [#2683](https://github.com/skyrl-project/SkyRL/pull/2683)、[#2684](https://github.com/skyrl-project/SkyRL/pull/2684)<br>`miles` [#4017](https://github.com/radixark/miles/pull/4017)<br>`nemo-rl` [#3566](https://github.com/NVIDIA-NeMo/RL/pull/3566)<br>`prime-rl` [#4620](https://github.com/PrimeIntellect-ai/prime-rl/pull/4620) | MERGED | 端到端 TE NVFP4 / W4A16 / W4A4 训练并严格匹配 vLLM `nvfp4_per_token` 在线数值；统合 MoE routed-expert 低精度闭环与 live refit |
| **3. QAT / INT4 量化感知训练与敏感层隔离** | `slime` [#1220](https://github.com/THUDM/slime/pull/1220)、[#1390](https://github.com/THUDM/slime/pull/1390)<br>`verl` [#8287](https://github.com/verl-project/verl/pull/8287)<br>`miles` [#4017](https://github.com/radixark/miles/pull/4017)<br>`relax` [#497](https://github.com/redai-studio/Relax/pull/497) | MERGED | 编写 INT4 QAT CUDA kernel 与重构通用 QAT 框架；在训练端模拟量化误差并直接导出推理端量化张量，降低 copy-back 开销 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [NIXL / CUDA IPC / P2P 零拷贝权重传输](nixl_ipc_p2p_weight_sync.md)**：共享 22 条核心 PR，如 `verl` [#8395](https://github.com/verl-project/verl/pull/8395)、[#8780](https://github.com/verl-project/verl/pull/8780)（低精度权重及 scale 参数随分片 NIXL 同步且对齐版本）。
- **交叉 [RL 专用融合 Kernel](fused_rl_kernels.md)**：`skyrl` [#2685](https://github.com/skyrl-project/SkyRL/pull/2685)（SM100 NVFP4 往返融合算子直接消减单边量化分布漂移）。
- **交叉 [增量/差分权重同步](delta_incremental_weight_sync.md)**：`slime` [#2089](https://github.com/THUDM/slime/pull/2089)、`verl` [#8780](https://github.com/verl-project/verl/pull/8780)（低精度量化参数与增量传输块格式协调）。
- **交叉 [训推分布对齐](train_infer_mismatch_tis_top.md)**：`slime` [#948](https://github.com/THUDM/slime/pull/948)（FP8 rollout 与 FP8 train 对齐验证）。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（8/9 仓合入，扩散仅 91 天）；目前尚未建立 `mechanisms/` 精读专题，对应全表 Domain 04 第 2 项。
- 核心读法：**不要把“推理端单独量化”当作低精度 RL**——建议重点看 `verl #8287`、`skyrl #2684` 和 `prime-rl #4620`，理解训练端如何产出与推理端逐位一致的 NVFP4/FP8 scale 与布局。
