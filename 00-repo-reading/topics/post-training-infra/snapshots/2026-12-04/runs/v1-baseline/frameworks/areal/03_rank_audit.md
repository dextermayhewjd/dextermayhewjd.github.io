> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 3 白盒精排审计报告：`areal` (`areal-project/AReaL`)

- **精排候选数**: 627 | **Review 覆盖率**: 76.1% | **启用低 Review 权重覆盖**: `False`
- **采用权重**: `impact=0.3`, `survival=0.25`, `consensus=0.2`, `diffusion=0.25`
- **Top 30 状态分布**: Merged=26, Open=3, Closed=1

## 1. 四因子正交性检验（Pearson 相关系数，越接近 0 越正交）

| 因子对 | 相关系数 r |
| :--- | --: |
| `impact` vs `survival` | 0.092 |
| `impact` vs `consensus` | 0.096 |
| `impact` vs `diffusion` | -0.016 |
| `survival` vs `consensus` | 0.168 |
| `survival` vs `diffusion` | 0.059 |
| `consensus` vs `diffusion` | -0.054 |

## 2. Top 30 白盒打分明细

| Rank | PR | 状态 | 日期 | 总分 | Impact | Surv | Cons | Diff | 召回通道 | 标题 |
| --: | :--- | :---: | :---: | --: | --: | --: | --: | --: | :--- | :--- |
| 1 | `#1496` | MERGED | 2026-10-15 | **0.8648** | 0.96 | 0.61 | 0.80 | 0.70 | `R3,R4,R5,R6` | feat(engine): add native R3 router replay |
| 2 | `#1811` | MERGED | 2026-10-27 | **0.8647** | 0.88 | 0.72 | 0.68 | 0.76 | `R3,R4,R5` | feat: add Qwen3.8-27B Arena RL training |
| 3 | `#799` | MERGED | 2026-01-07 | **0.8420** | 0.93 | 0.74 | 0.66 | 0.77 | `R2,R3,R4,R5,R6` | feat: add Archon Engine - PyTorch native FSDP2 training backend |
| 4 | `#1592` | MERGED | 2026-09-06 | **0.8409** | 0.97 | 0.71 | 0.79 | 0.76 | `R3,R4,R5` | feat(trainer): add multi-objective policy distillation |
| 5 | `#829` | MERGED | 2026-01-15 | **0.8056** | 0.92 | 0.76 | 0.77 | 0.55 | `R1,R2,R3,R4,R5,R6` | refactor(openai): modularize proxy architecture and add inline mode |
| 6 | `#1774` | MERGED | 2026-10-13 | **0.7916** | 0.86 | 0.63 | 0.60 | 0.76 | `R3,R4,R5` | fix: stabilize Qwen Flash Next multimodal RL |
| 7 | `#1825` | MERGED | 2026-10-30 | **0.7768** | 0.81 | 0.71 | 0.45 | 0.76 | `R3,R4,R5` | fix(engine): align Qwen VLM image preprocessing across engines |
| 8 | `#1861` | MERGED | 2026-11-18 | **0.7752** | 0.74 | 0.66 | 0.55 | 0.68 | `R3,R4,R5` | feat: Support Qwen35 dense fp8 RL  |
| 9 | `#758` | MERGED | 2025-12-31 | **0.7747** | 0.77 | 0.64 | 0.75 | 0.77 | `R3,R4,R5,R6` | [Feat] Add FP8 training support |
| 10 | `#1659` | MERGED | 2026-09-06 | **0.7638** | 0.80 | 0.60 | 0.71 | 0.77 | `R3,R4,R5,R6` | feat: add MTP training with speculative decoding rollout |
| 11 | `#1169` | MERGED | 2026-04-14 | **0.7442** | 0.93 | 0.68 | 0.65 | 0.55 | `R2,R3,R5,R6` | feat(infra): add microservice-based training service (controller v2) |
| 12 | `#1751` | MERGED | 2026-10-08 | **0.7383** | 0.95 | 0.71 | 0.60 | 0.47 | `R3,R4,R5` | feat(models): support Qwen Flash Next vision and chunked training |
| 13 | `#1703` | MERGED | 2026-09-15 | **0.7378** | 0.79 | 0.70 | 0.53 | 0.76 | `R3,R4,R5` | feat: support Qwen3.5 hybrid AWEX training and SWE data |
| 14 | `#1797` | MERGED | 2026-11-21 | **0.7289** | 0.85 | 0.74 | 0.44 | 0.47 | `R3,R4,R5` | feat(trainer): add score centering for off-policy RL |
| 15 | `#802` | MERGED | 2026-01-13 | **0.7241** | 0.67 | 0.63 | 0.66 | 0.77 | `R3,R4,R5,R6` | [FEAT] Add direct TE FP8-PyTorch FP8 conversion |
| 16 | `#1546` | MERGED | 2026-10-12 | **0.7215** | 0.75 | 0.65 | 0.88 | 0.44 | `R1,R3,R4` | feat(ppo): make loss aggregation configurable |
| 17 | `#1671` | MERGED | 2026-09-05 | **0.7120** | 0.71 | 0.62 | 0.66 | 0.76 | `R3,R4,R5` | perf: reduce duplicated VLM rollout processing and transfers |
| 18 | `#817` | MERGED | 2026-01-12 | **0.7049** | 0.81 | 0.62 | 0.56 | 0.76 | `R3,R5` | feat(archon): add Context Parallelism (Ulysses SP) support |
| 19 | `#470` | MERGED | 2025-10-28 | **0.6961** | 0.48 | 0.66 | 0.76 | 0.84 | `R3,R4,R5,R6` | [FEAT] integrates openai-agents |
| 20 | `#1598` | MERGED | 2026-09-02 | **0.6952** | 0.90 | 0.67 | 0.78 | 0.44 | `R3,R4` | feat: add Bailing V3 SWE SFT support |
| 21 | `#1123` | MERGED | 2026-04-07 | **0.6868** | 0.59 | 0.67 | 0.66 | 0.70 | `R1,R3,R5,R6` | feat: enable LoRA RL-training in Megatron via megatron-bridge |
| 22 | `#1265` | MERGED | 2026-04-29 | **0.6839** | 0.78 | 0.71 | 0.71 | 0.47 | `R3,R4,R5` | refactor(service): rename service controllers and unify service cont |
| 23 | `#1015` | OPEN | 2026-03-11 | **0.6838** | 0.81 | 0.50 | 0.65 | 0.68 | `R3,R4,R5` | feat(archon): implement LoRA infrastructure with FSDP2/DTensor compa |
| 24 | `#771` | MERGED | 2025-12-30 | **0.6794** | 0.79 | 0.55 | 0.56 | 0.76 | `R3,R5` | feat: improve logging |
| 25 | `#1731` | CLOSED | 2026-09-18 | **0.6766** | 0.98 | 0.35 | 0.65 | 0.68 | `R3,R4,R5` | feat: add Qwen Flash Next training and compact 256K recipes |
| 26 | `#444` | MERGED | 2025-10-20 | **0.6750** | 0.50 | 0.62 | 0.65 | 0.93 | `R3,R5,R6` | refactor: separate staleness control from workflow execution |
| 27 | `#1376` | MERGED | 2026-06-08 | **0.6736** | 0.54 | 0.65 | 0.62 | 0.77 | `R1,R3,R5,R6` | feat(distillation): add on-policy distillation using RolloutEngine |
| 28 | `#1391` | OPEN | 2026-06-05 | **0.6734** | 0.92 | 0.50 | 0.54 | 0.68 | `R3,R5` | feat(experimental): enable DTA training for Archon DP |
| 29 | `#248` | MERGED | 2025-08-19 | **0.6704** | 0.61 | 0.80 | 0.35 | 0.84 | `R2,R3,R5,R6` | feat: support openai-compatible rollout and add an unittest for prep |
| 30 | `#1808` | OPEN | 2026-10-19 | **0.6687** | 0.84 | 0.50 | 0.48 | 0.61 | `R3,R5` | perf: bound R3 routing storage and transport memory |
