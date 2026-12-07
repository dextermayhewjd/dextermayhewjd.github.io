> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md)

# PR 锚点 · Remove Padding / 变长序列打包（`sequence_packing_varlen`）

- **所属 Domain**：`Domain 03 · 训练打包与训推一致性` · **跨仓覆盖**：`8/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/sequence_packing_varlen.json](raw/sequence_packing_varlen.json)
- **扩散基准**：Originator = `verl`（2025-01-21 [#118](https://github.com/verl-project/verl/pull/118)） · 1st→4th 扩散时滞 `231d` · 全量 `01_features` 主命中共 **136 条 PR**（`04_shortlist` 主命中 13 条，8/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. 动态 Batch、去 Padding 与 `cu_seqlens` / Varlen 内核** | `verl` [#118](https://github.com/verl-project/verl/pull/118)<br>`areal` [#786](https://github.com/areal-project/AReaL/pull/786)<br>`slime` [#890](https://github.com/THUDM/slime/pull/890)、[#1649](https://github.com/THUDM/slime/pull/1649)、[#1860](https://github.com/THUDM/slime/pull/1860) [OPEN]<br>`miles` [#221](https://github.com/radixark/miles/pull/221)、[#412](https://github.com/radixark/miles/pull/412)<br>`nemo-rl` [#381](https://github.com/NVIDIA-NeMo/RL/pull/381)、[#3932](https://github.com/NVIDIA-NeMo/RL/pull/3932)<br>`prime-rl` [#185](https://github.com/PrimeIntellect-ai/prime-rl/pull/185)、[#483](https://github.com/PrimeIntellect-ai/prime-rl/pull/483)、[#2723](https://github.com/PrimeIntellect-ai/prime-rl/pull/2723)、[#2346](https://github.com/PrimeIntellect-ai/prime-rl/pull/2346)、[#2352](https://github.com/PrimeIntellect-ai/prime-rl/pull/2352) | MERGED<br>OPEN | 动态 batch 调度与通用 remove-padding 权重匹配；补全 `bshd` 格式 `packed_seq_params`；CPU 侧计算序列边界、防 DP 空微批与 Ring-Attn / FA3 varlen 适配 |
| **2. Context Parallel（CP）与 SFT / 蒸馏打包支持** | `skyrl` [#274](https://github.com/skyrl-project/SkyRL/pull/274)、[#1734](https://github.com/skyrl-project/SkyRL/pull/1734)<br>`slime` [#2474](https://github.com/THUDM/slime/pull/2474)<br>`roll` [#295](https://github.com/alibaba/ROLL/pull/295)、[#355](https://github.com/alibaba/ROLL/pull/355)、[#376](https://github.com/alibaba/ROLL/pull/376)<br>`nemo-rl` [#4105](https://github.com/NVIDIA-NeMo/RL/pull/4105) | MERGED | 联合 Megatron Context Parallel 与 Sequence Packing 支撑 128K 长上下文；统一 SFTTrainer 与 Energon 序列打包配置（及蒸馏路径校验） |
| **3. 多模态 VLM / TorchTitan / 树状打包延伸** | `skyrl` [#2357](https://github.com/skyrl-project/SkyRL/pull/2357)<br>`slime` [#2233](https://github.com/THUDM/slime/pull/2233) [OPEN]<br>`nemo-rl` [#3917](https://github.com/NVIDIA-NeMo/RL/pull/3917)<br>`miles` [#3989](https://github.com/radixark/miles/pull/3989)、[#4957](https://github.com/radixark/miles/pull/4957)<br>`areal` [#912](https://github.com/areal-project/AReaL/pull/912)、[#920](https://github.com/areal-project/AReaL/pull/920) | MERGED<br>OPEN | 允许 Qwen3.5-VL 多模态样本在打包序列下保留视觉边界；在 TorchTitan `FSDP + EP + PP + CP` 与 Archon Tree-Attn 下落地无 Padding 训练 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [FSDP2 / TorchTitan / DTensor 现代 PyTorch 后端](fsdp2_torchtitan_backend.md)**：共享 15 条核心 PR，如 `areal` [#799](https://github.com/areal-project/AReaL/pull/799)（Archon FSDP2）、`miles` [#4957](https://github.com/radixark/miles/pull/4957)（TorchTitan 真 on-policy 打包训练）。
- **交叉 [VLM / Omni 全模态 RL 训练闭环](multimodal_vlm_omni_rl.md)**：`nemo-rl` [#3917](https://github.com/NVIDIA-NeMo/RL/pull/3917)（Energon 多模态数据路径）、`skyrl` [#2357](https://github.com/skyrl-project/SkyRL/pull/2357)。
- **交叉 [Shared-Prefix Packing / Tree Training](shared_prefix_tree_training.md)**：`areal` [#912](https://github.com/areal-project/AReaL/pull/912)（树状打包与 Tree Attention 是变长序列打包在多轮共享前缀下的进阶）。
- **交叉 [Rollout 投机解码 / MTP 加速](speculative_decoding_rollout.md)**：`nemo-rl` [#2078](https://github.com/NVIDIA-NeMo/RL/pull/2078)、`areal` [#1659](https://github.com/areal-project/AReaL/pull/1659)。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（8/9 仓合入，仅 `relax` 未检出）；目前尚未建立 `mechanisms/` 精读专题，对应阅读清单位置 13（`#18`）。
- 建议先看 `skyrl #274`（Packing + CP）和 `slime #1649`（`packed_seq_params` 边界对齐），核对打包后 `loss_mask` 与 `cu_seqlens` 如何跟随样本边界。
