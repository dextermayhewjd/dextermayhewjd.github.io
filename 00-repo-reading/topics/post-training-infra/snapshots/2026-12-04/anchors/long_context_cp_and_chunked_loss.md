> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [联立调研：WeLM 专项检索](../searches/2026-12-07-welm-rl-infra-targets.md)

# PR 锚点 · 长序列并行与显存治理（`long_context_cp_and_chunked_loss`）

- **所属 Domain**：`Domain 03 · 训练打包与训推一致性` · **跨仓覆盖**：`9/9`（全量 26,517 PR 定向检索口径）
- **数据底座**：`snapshots/2026-12-04` / 全量 `frameworks/*/raw/prs.jsonl` · **原始证据记录**：[raw/2026-12-07-welm-rl-infra-targets.md](../searches/raw/2026-12-07-welm-rl-infra-targets.md)
- **检索口径**：源自 [2026-12-07-welm-rl-infra-targets.md](../searches/2026-12-07-welm-rl-infra-targets.md)（T1 专项扫描，9 仓均有 `MERGED` 主线实现，已补入 `domains.json` 供后续 `v2` 重算扩散基准）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. Context Parallelism（Ulysses SP vs Ring-Attn）演进与收敛** | `verl` [#109](https://github.com/verl-project/verl/pull/109)、[#970](https://github.com/verl-project/verl/pull/970)<br>`slime` [#467](https://github.com/THUDM/slime/pull/467)、[#73](https://github.com/THUDM/slime/pull/73)<br>`areal` [#278](https://github.com/areal-project/AReaL/pull/278)、[#297](https://github.com/areal-project/AReaL/pull/297)、[#817](https://github.com/areal-project/AReaL/pull/817)<br>`miles` [#4727](https://github.com/radixark/miles/pull/4727)、[#5056](https://github.com/radixark/miles/pull/5056) [OPEN]<br>`prime-rl` [#1305](https://github.com/PrimeIntellect-ai/prime-rl/pull/1305) → [#4134](https://github.com/PrimeIntellect-ai/prime-rl/pull/4134)<br>`skyrl` [#2418](https://github.com/skyrl-project/SkyRL/pull/2418)、[#2607](https://github.com/skyrl-project/SkyRL/pull/2607)<br>`nemo-rl` [#450](https://github.com/NVIDIA-NeMo/RL/pull/450)、[#704](https://github.com/NVIDIA-NeMo/RL/pull/704)<br>`roll` [#530](https://github.com/alibaba/ROLL/pull/530) [OPEN] | MERGED<br>OPEN | 沿 `seqlen` 维切分超长轨迹（最高至 256K–262K）；`prime-rl #4134` 移除 Ring CP 全面收敛为 Ulysses SP；面向混合线性注意力/DSA 的 head-wise / all-gather CP 适配 |
| **2. `[B, S, V]` 大词表 Logits / Logprob 显存峰值治理（Chunked + Fused CE）** | `verl` [#6593](https://github.com/verl-project/verl/pull/6593)、[#7945](https://github.com/verl-project/verl/pull/7945)、[#8654](https://github.com/verl-project/verl/pull/8654)、[#8888](https://github.com/verl-project/verl/pull/8888)、[#9009](https://github.com/verl-project/verl/pull/9009)<br>`areal` [#375](https://github.com/areal-project/AReaL/pull/375)、[#1871](https://github.com/areal-project/AReaL/pull/1871)<br>`skyrl` [#902](https://github.com/skyrl-project/SkyRL/pull/902)、[#1610](https://github.com/skyrl-project/SkyRL/pull/1610)、[#1841](https://github.com/skyrl-project/SkyRL/pull/1841)<br>`nemo-rl` [#4973](https://github.com/NVIDIA-NeMo/RL/pull/4973)<br>`relax` [#492](https://github.com/redai-studio/Relax/pull/492)、[#884](https://github.com/redai-studio/Relax/pull/884) | MERGED | 通过 chunked logprob、Fused Linear Cross-Entropy（Triton/TileLang/Liger，262K 下可省 23× 显存）、grad 复用 logits 缓冲以及 Ulysses 下只 allgather 标量 logprob 消除长序列峰值 OOM |
| **3. 动态 CP 调度、动态微批均衡与激活显存控制** | `verl` [#2651](https://github.com/verl-project/verl/pull/2651)、[#6555](https://github.com/verl-project/verl/pull/6555)<br>`areal` [#786](https://github.com/areal-project/AReaL/pull/786)<br>`slime` [#1530](https://github.com/THUDM/slime/pull/1530)<br>`nemo-rl` [#274](https://github.com/NVIDIA-NeMo/RL/pull/274)、[#381](https://github.com/NVIDIA-NeMo/RL/pull/381)<br>`prime-rl` [#2055](https://github.com/PrimeIntellect-ai/prime-rl/pull/2055)、[#3419](https://github.com/PrimeIntellect-ai/prime-rl/pull/3419)<br>`relax` [#490](https://github.com/redai-studio/Relax/pull/490)、[#505](https://github.com/redai-studio/Relax/pull/505)<br>`roll` [#376](https://github.com/alibaba/ROLL/pull/376)、[#494](https://github.com/alibaba/ROLL/pull/494) [OPEN] | MERGED<br>OPEN | 按轨迹实际长度动态分配 CP 组与 token budget 消除木桶效应；配合选择性/算子级 Activation Checkpointing 与原生 Activation Offload 压低激活显存 |
| **4. CP 下 RL 算法与特殊结构正确性对齐（Packing / Advantage / MTP / OPD / VLM）** | `slime` [#59](https://github.com/THUDM/slime/pull/59)、[#61](https://github.com/THUDM/slime/pull/61)、[#2235](https://github.com/THUDM/slime/pull/2235)<br>`miles` [#1754](https://github.com/radixark/miles/pull/1754)、[#2038](https://github.com/radixark/miles/pull/2038)、[#3219](https://github.com/radixark/miles/pull/3219)、[#3320](https://github.com/radixark/miles/pull/3320)<br>`verl` [#1739](https://github.com/verl-project/verl/pull/1739)、[#6660](https://github.com/verl-project/verl/pull/6660)<br>`areal` [#1672](https://github.com/areal-project/AReaL/pull/1672)、[#1675](https://github.com/areal-project/AReaL/pull/1675)<br>`skyrl` [#2240](https://github.com/skyrl-project/SkyRL/pull/2240)、[#2404](https://github.com/skyrl-project/SkyRL/pull/2404)<br>`nemo-rl` [#3320](https://github.com/NVIDIA-NeMo/RL/pull/3320)、[#3494](https://github.com/NVIDIA-NeMo/RL/pull/3494)<br>`prime-rl` [#3103](https://github.com/PrimeIntellect-ai/prime-rl/pull/3103) | MERGED | 修复 CP 切分后特有的 RL 静默错位：含 CP 的 DP 组 advantage whitening、MTP/OPD 响应信号在 CP 切片前对齐、THD packed sequence / Multi-LoRA / VLM 视觉 token 与 CP 协同 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [Remove Padding / 变长序列打包](sequence_packing_varlen.md)**：`miles` [#2038](https://github.com/radixark/miles/pull/2038)、`nemo-rl` [#704](https://github.com/NVIDIA-NeMo/RL/pull/704) / [#3320](https://github.com/NVIDIA-NeMo/RL/pull/3320)（THD 紧凑打包与 CP 跨卡切分边界协同）。
- **交叉 [RL 专用融合 Kernel](fused_rl_kernels.md)**：`verl` [#8654](https://github.com/verl-project/verl/pull/8654) / [#8888](https://github.com/verl-project/verl/pull/8888)、`skyrl` [#1841](https://github.com/skyrl-project/SkyRL/pull/1841)（用 Triton/TileLang Fused Linear CE 直接消除长序列词表 logits 显存峰）。
- **交叉 [On-Policy Distillation（OPD）](on_policy_distillation_opd.md)** & **[Score Centering + 采样支持集重放](score_centering_and_sampling_replay.md)**：`miles` [#1754](https://github.com/radixark/miles/pull/1754)、`skyrl` [#2240](https://github.com/skyrl-project/SkyRL/pull/2240)（Ulysses SP 下保持响应信号与采样支撑集逐 token 对齐）。

---

## 三、底座口径与阅读衔接

- 本项原属 `v1-baseline` 词表盲区，经 2026-12-07 全量 `raw/prs.jsonl` 扫描确认为 **9/9 全覆盖**，已正式收录至 `domains.json` 与 `README.md` 总表。
- 暂未列入原主线 [current-reading-list.md](../../../current-reading-list.md)；作为 WXG WeLM RL Infra 增量项收录在 [reading-list-welm-rl-infra.md](../../../reading-list-welm-rl-infra.md)。
