> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 2 多路召回审计报告：`slime` (`THUDM/slime`)

- **总 PR**: 2031 | **核心非噪音池**: 1377
- **总召回 PR**: **429** (21.1% of all, 31.2% of core)
- **多路命中 (≥2 channels)**: 115 (26.8%)
- **架构墓地分流 (`02_graveyard.jsonl`)**: 73 条
- **动态阈值**: `ds_thresh=11.0`, `eng_thresh=4.0`

## 1. 各通道召回量分布

| 召回通道 | 命中数 | 占召回池比例 |
| :--- | --: | --: |
| `R1_rfc_and_competition` | 45 | 10.5% |
| `R2_survival_foundation` | 17 | 4.0% |
| `R3_structural_fanout` | 185 | 43.1% |
| `R4_core_consensus` | 172 | 40.1% |
| `R5_domain_probe` | 111 | 25.9% |
| `R6_cross_repo_pioneer` | 47 | 11.0% |

## 2. 【漏召回抽检】未被召回的高互动核心 PR Top 15

- `#1172` [MERGED] eng=3 | core=6 | fanout=2 | feat: add int4 reinforcement learning training support (Part2) 
- `#1176` [OPEN] eng=3 | core=5 | fanout=1 | Integrate Sonic-Moe in FSDP
- `#2135` [MERGED] eng=3 | core=5 | fanout=2 | feat(gemma4): add Gemma4 dense and MoE support
- `#1306` [MERGED] eng=3 | core=4 | fanout=2 | Set base_gpu_id for sglang from placement groups
- `#1742` [MERGED] eng=3 | core=3 | fanout=2 | Support qwen3.5 loss mask for multi-turn SFT
- `#330` [MERGED] eng=3 | core=2 | fanout=1 | fix incorrect sft loss mask for qwen3 thinking series models.
- `#341` [MERGED] eng=3 | core=2 | fanout=1 | [FSDP] Add update weight class from distributed
- `#584` [CLOSED] eng=3 | core=2 | fanout=1 | [FSDP] Fix ref model loading
- `#732` [CLOSED] eng=3 | core=2 | fanout=2 | [WIP][feat] update ue8m0 quant update weight
- `#1012` [MERGED] eng=3 | core=2 | fanout=2 | refactor: expose compute_metrics_from_samples as public
- `#1025` [CLOSED] eng=3 | core=2 | fanout=2 | Support Tau2 bench evalutation
- `#1135` [OPEN] eng=3 | core=2 | fanout=1 | [On Policy Distillation] resolve log prob dimension mismatch in on-policy distillation wit
- `#1283` [MERGED] eng=3 | core=2 | fanout=1 | fix: remove invalid None default and fix misleading underscore variable naming
- `#1844` [OPEN] eng=3 | core=2 | fanout=1 | Add GLM5 SFT support
- `#1929` [MERGED] eng=3 | core=2 | fanout=1 | Feat/minimax m2.5 support

## 3. 【漏召回抽检】未被召回的大核心文件改动 PR Top 15

- `#2251` [MERGED] core=25 | fanout=2 | churn=1975+/9452- | Internalize mbridge and remove megatron-bridge
- `#2440` [OPEN] core=18 | fanout=2 | churn=7546+/15- | Add Megatron LoRA support for actor training with dense and MoE models
- `#1442` [MERGED] core=17 | fanout=2 | churn=1664+/1420- | [revert] revert the parallel state change
- `#1373` [MERGED] core=14 | fanout=2 | churn=1529+/1465- | [1/X] Refactor: unify training backends by general utils, tested Megatron & FSDP alignment
- `#2478` [MERGED] core=11 | fanout=2 | churn=1758+/29- | Support GLM-5.3 Flash training and bump Docker image
- `#78` [MERGED] core=10 | fanout=2 | churn=265+/219- | refactor: extract common data utils and add fsdp skeleton
- `#2471` [MERGED] core=9 | fanout=2 | churn=4480+/25- | feat: support NVIDIA Nemotron 3.5 Super VL (GRPO on GEO3K, Megatron backend)
- `#1050` [CLOSED] core=9 | fanout=1 | churn=3863+/152- | feat: Add Qwen3Moe backward kernel
- `#1658` [MERGED] core=8 | fanout=2 | churn=1254+/32- | support gpt-oss
- `#2146` [OPEN] core=8 | fanout=2 | churn=1138+/2- | feat(p2p): add shard-level weight update with automatic broadcast fallback
- `#392` [CLOSED] core=8 | fanout=2 | churn=779+/38- | Feature/memory visualization
- `#329` [MERGED] core=8 | fanout=2 | churn=243+/243- | [refactor] remove slime/backend/utils and extract slime_validate_args
- `#1029` [MERGED] core=8 | fanout=1 | churn=60+/112- | extract all sglang deps in megatron actor to one file
- `#2383` [OPEN] core=7 | fanout=2 | churn=2522+/3- | feat: add fused Triton log-probability backend for Megatron
- `#1599` [MERGED] core=7 | fanout=2 | churn=2120+/34- | Add support for GLM5
