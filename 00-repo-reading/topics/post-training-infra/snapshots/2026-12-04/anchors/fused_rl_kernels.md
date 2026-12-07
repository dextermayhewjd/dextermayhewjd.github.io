> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [联立调研：Mega Kernel 与融合算子](../searches/2026-12-04-mega-kernel-and-fused-ops.md)

# PR 锚点 · RL 专用融合 Kernel（Logprob / MoE Overlap / NVFP4）（`fused_rl_kernels`）

- **所属 Domain**：`Domain 03 · 训练打包与训推一致性` · **跨仓覆盖**：`5✅+1🚧`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/fused_rl_kernels.json](raw/fused_rl_kernels.json)
- **检索口径**：属 `v1-baseline` 词表盲区，源自 [2026-12-04-mega-kernel-and-fused-ops.md](../searches/2026-12-04-mega-kernel-and-fused-ops.md)（共 13 条实证 PR）及全量 `01_features` 标题正则补充命中（81 条 PR）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. Fused Linear CE / Logprob + Entropy（防 `[B,S,V]` OOM）** | `verl` [#8654](https://github.com/verl-project/verl/pull/8654)、[#8096](https://github.com/verl-project/verl/pull/8096)、[#7945](https://github.com/verl-project/verl/pull/7945)、[#8851](https://github.com/verl-project/verl/pull/8851)、[#9009](https://github.com/verl-project/verl/pull/9009)<br>`miles` [#3741](https://github.com/radixark/miles/pull/3741)<br>`slime` [#2383](https://github.com/THUDM/slime/pull/2383) [OPEN]<br>`skyrl` [#1841](https://github.com/skyrl-project/SkyRL/pull/1841)、[#2375](https://github.com/skyrl-project/SkyRL/pull/2375)<br>`nemo-rl` [#2036](https://github.com/NVIDIA-NeMo/RL/pull/2036)、[#5514](https://github.com/NVIDIA-NeMo/RL/pull/5514)、[#5481](https://github.com/NVIDIA-NeMo/RL/pull/5481) [OPEN]<br>`relax` [#643](https://github.com/redai-studio/Relax/pull/643)<br>`prime-rl` [#858](https://github.com/PrimeIntellect-ai/prime-rl/pull/858)、[#1525](https://github.com/PrimeIntellect-ai/prime-rl/pull/1525)、[#1958](https://github.com/PrimeIntellect-ai/prime-rl/pull/1958) | MERGED<br>OPEN | 使用 TileLang / Triton / Liger / 分块线性交叉熵避免 RL/OPD 阶段物化 `[B, S, V]` 大词表 logits；262K 上下文下省显存 23x，并支持 top-k、softcap、温度缩放与 FSDP2 hooks |
| **2. MoE 通信-计算重叠与 SM100 NVFP4 往返 Kernel** | `prime-rl` [#3651](https://github.com/PrimeIntellect-ai/prime-rl/pull/3651)、[#3120](https://github.com/PrimeIntellect-ai/prime-rl/pull/3120) [CLOSED]<br>`skyrl` [#2685](https://github.com/skyrl-project/SkyRL/pull/2685) | MERGED<br>CLOSED | 集成 MoE overlap kernel；针对 Blackwell SM100 编写 expert NVFP4 往返融合算子以抑制训推数值偏差 |
| **3. 独立 Kernel 层、确定性算子与前反向梯度融合** | `miles` [#3606](https://github.com/radixark/miles/pull/3606)、[#3607](https://github.com/radixark/miles/pull/3607)、[#4026](https://github.com/radixark/miles/pull/4026) [OPEN]、[#3597](https://github.com/radixark/miles/pull/3597) [OPEN]<br>`skyrl` [#691](https://github.com/skyrl-project/SkyRL/pull/691)、[#2758](https://github.com/skyrl-project/SkyRL/pull/2758) | MERGED<br>OPEN | 抽出独立 `miles/kernels` 模块、统一 GLM-5/DeepSeek-V4 DSA kernel；研发确定性 `cake` DSA Top-K 与分块 GDN 算子对齐训推；融合 MTP LM-Head 与前反向梯度累积 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [Rollout 投机解码 / MTP 加速](speculative_decoding_rollout.md)**：`skyrl` [#2758](https://github.com/skyrl-project/SkyRL/pull/2758)（融合 LM head 下的 MTP 训练）。
- **交叉 [FP8 / NVFP4 / QAT 训推低精度闭环](fp8_fp4_qat_low_precision.md)**：`skyrl` [#2685](https://github.com/skyrl-project/SkyRL/pull/2685)、`prime-rl` [#3120](https://github.com/PrimeIntellect-ai/prime-rl/pull/3120)（NVFP4 算子层面保数值一致性）。
- **交叉 [On-Policy Distillation（OPD）](on_policy_distillation_opd.md)**：`verl` [#8654](https://github.com/verl-project/verl/pull/8654)、`miles` [#3741](https://github.com/radixark/miles/pull/3741)（融合 logprob + entropy / Top-K 算子大幅降低蒸馏与 GRPO 显存）。

---

## 三、底座口径与阅读衔接

- 本项属 `v1-baseline` 词表盲区（整网 Mega Kernel 为 0 命中，专用融合 Kernel 已在 5✅+1🚧 仓落地），详见 [2026-12-04 调研主稿](../searches/2026-12-04-mega-kernel-and-fused-ops.md)；尚未纳入当前 21 项岗位优先阅读清单，后续扩表时可作为重点补充算子层材料。
