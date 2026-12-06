> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 3 白盒精排审计报告：`skyrl` (`skyrl-project/SkyRL`)

- **精排候选数**: 899 | **Review 覆盖率**: 87.1% | **启用低 Review 权重覆盖**: `False`
- **采用权重**: `impact=0.3`, `survival=0.25`, `consensus=0.2`, `diffusion=0.25`
- **Top 30 状态分布**: Merged=26, Open=4, Closed=0

## 1. 四因子正交性检验（Pearson 相关系数，越接近 0 越正交）

| 因子对 | 相关系数 r |
| :--- | --: |
| `impact` vs `survival` | -0.157 |
| `impact` vs `consensus` | -0.03 |
| `impact` vs `diffusion` | 0.093 |
| `survival` vs `consensus` | 0.204 |
| `survival` vs `diffusion` | -0.021 |
| `consensus` vs `diffusion` | -0.093 |

## 2. Top 30 白盒打分明细

| Rank | PR | 状态 | 日期 | 总分 | Impact | Surv | Cons | Diff | 召回通道 | 标题 |
| --: | :--- | :---: | :---: | --: | --: | --: | --: | --: | :--- | :--- |
| 1 | `#1273` | MERGED | 2026-03-14 | **0.8925** | 0.80 | 0.82 | 0.96 | 0.77 | `R1,R2,R3,R4,R5,R6` | R3 PR: Rollout Routing Replay |
| 2 | `#2142` | MERGED | 2026-09-18 | **0.8189** | 0.80 | 0.82 | 0.79 | 0.68 | `R2,R4,R5` | vLLM Stateful Weight Sync Sender |
| 3 | `#2256` | MERGED | 2026-11-01 | **0.8167** | 0.73 | 0.59 | 0.74 | 0.84 | `R4,R5,R6` | feat(opd): On-Policy Distillation Entrypoint |
| 4 | `#1898` | MERGED | 2026-09-05 | **0.8149** | 0.78 | 0.82 | 0.79 | 0.76 | `R2,R4,R5` | FP8 RL Training and Rollout Weight Synchronization |
| 5 | `#1935` | MERGED | 2026-07-29 | **0.8110** | 0.87 | 0.59 | 0.79 | 0.77 | `R1,R2,R3,R4,R5,R6` | [feat] Add Delta Weight Sync Support in SkyRL |
| 6 | `#2683` | MERGED | 2026-11-20 | **0.8055** | 0.74 | 0.64 | 0.75 | 0.68 | `R4,R5` | [mirror of #2593] Routed-expert NVFP4 in trainer and sampler (review |
| 7 | `#2684` | MERGED | 2026-11-20 | **0.7891** | 0.75 | 0.64 | 0.66 | 0.68 | `R4,R5` | [megatron][vllm] expert_nvfp4_mode w4a16 (default) / w4a4 on vLLM's  |
| 8 | `#2399` | MERGED | 2026-11-02 | **0.7804** | 0.63 | 0.66 | 0.80 | 0.76 | `R4,R5` | Enable Custom Quantization |
| 9 | `#2706` | OPEN | 2026-11-10 | **0.7744** | 0.83 | 0.50 | 0.69 | 0.68 | `R3,R4,R5` | [skyrl-train] Trace the rollout-to-gradient data path and report its |
| 10 | `#2702` | OPEN | 2026-11-10 | **0.7651** | 0.81 | 0.50 | 0.67 | 0.68 | `R3,R4,R5` | [fully_async] Stream training from stored groups, planned from their |
| 11 | `#222` | MERGED | 2025-09-10 | **0.7591** | 0.73 | 0.53 | 0.83 | 0.91 | `R4,R5,R6` | [Examples] Add an example for training on SWEBench task with Mini-SW |
| 12 | `#2464` | MERGED | 2026-10-30 | **0.7581** | 0.74 | 0.72 | 0.92 | 0.39 | `R1,R3,R4,R5` | [tinker] Honour train_attn/train_mlp from Tinker's LoraConfig on the |
| 13 | `#2179` | MERGED | 2026-09-28 | **0.7562** | 0.76 | 0.76 | 0.65 | 0.61 | `R2,R4,R5` | [megatron] GLM-5.3-Flash (glm5_next) support: KDA + k-pool DSA + mHC |
| 14 | `#1486` | MERGED | 2026-04-17 | **0.7559** | 0.59 | 0.75 | 0.92 | 0.76 | `R1,R4,R5` | [train][multimodal][3/3] Add multi-turn VLM generator  |
| 15 | `#2614` | MERGED | 2026-11-04 | **0.7519** | 0.82 | 0.55 | 0.62 | 0.68 | `R3,R5` | [feat][megatron] Log model FLOPs utilization (MFU) for policy traini |
| 16 | `#2090` | MERGED | 2026-08-24 | **0.7460** | 0.79 | 0.68 | 0.71 | 0.68 | `R2,R4,R5` | Sharded RDT weight sync  |
| 17 | `#2685` | MERGED | 2026-11-20 | **0.7430** | 0.64 | 0.63 | 0.63 | 0.68 | `R4,R5` | [megatron] Fused sm_100 NVFP4 round-trip kernels for expert_nvfp4 |
| 18 | `#2235` | MERGED | 2026-09-22 | **0.7420** | 0.81 | 0.68 | 0.67 | 0.61 | `R3,R4,R5` | perf(r3): route rollout experts to the trainer packed with cu_seqlen |
| 19 | `#2072` | MERGED | 2026-09-30 | **0.7371** | 0.73 | 0.68 | 0.60 | 0.76 | `R4,R5` | FP8 RL MXFP8 Weight Sync |
| 20 | `#2757` | MERGED | 2026-11-20 | **0.7359** | 0.62 | 0.62 | 0.65 | 0.68 | `R4,R5` | [megatron] KV cache QAT for absorbed-MLA (DSA) attention, with 4/6 a |
| 21 | `#1139` | MERGED | 2026-02-16 | **0.7223** | 0.97 | 0.66 | 0.46 | 0.68 | `R3,R4,R5` | [2/N] Add back skyrl code to top level and delete skyrl-train and sk |
| 22 | `#2347` | MERGED | 2026-10-29 | **0.7204** | 0.69 | 0.58 | 0.64 | 0.68 | `R3,R5` | [megatron] GLM-5.3 (glm_moe_dsa) with FP8 TP8 vLLM rollouts: LoRA an |
| 23 | `#2699` | MERGED | 2026-12-01 | **0.7200** | 0.62 | 0.58 | 0.64 | 0.68 | `R5` | [skyrl-train] Store a generated group's payloads in the Ray object s |
| 24 | `#1909` | MERGED | 2026-08-03 | **0.7199** | 0.67 | 0.77 | 0.63 | 0.70 | `R4,R5,R6` | perf(r3): accelerate routed-expert transport with packed arrays |
| 25 | `#1832` | MERGED | 2026-07-16 | **0.7198** | 0.76 | 0.65 | 0.57 | 0.77 | `R4,R5,R6` | [feat] Add Spec Decoding and MTP training support |
| 26 | `#2707` | OPEN | 2026-11-10 | **0.7186** | 0.83 | 0.50 | 0.46 | 0.76 | `R3,R5` | [skyrl-train] Name rollout and batch fields through StrEnums |
| 27 | `#923` | MERGED | 2026-01-28 | **0.7177** | 0.81 | 0.56 | 0.63 | 0.76 | `R3,R4,R5` | [train][Harbor][1/N] Upstream Harbor integration |
| 28 | `#2340` | MERGED | 2026-11-29 | **0.7167** | 0.65 | 0.69 | 0.58 | 0.54 | `R4,R5` | [skyrl-train] Normalize RL losses once per optimizer step, independe |
| 29 | `#2730` | OPEN | 2026-11-12 | **0.7153** | 0.96 | 0.50 | 0.69 | 0.44 | `R3,R4` | [DO NOT MERGE][inkling2] Inkling2 RL training (Small + Mini): Megatr |
| 30 | `#1636` | MERGED | 2026-05-12 | **0.7133** | 0.63 | 0.74 | 0.71 | 0.68 | `R2,R4,R5` | [feat] Add prometheus logging to new inference, add vllm metrics to  |
