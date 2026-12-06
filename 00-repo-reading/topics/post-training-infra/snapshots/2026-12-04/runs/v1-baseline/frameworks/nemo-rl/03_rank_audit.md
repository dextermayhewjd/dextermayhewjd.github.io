> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 3 白盒精排审计报告：`nemo-rl` (`NVIDIA-NeMo/RL`)

- **精排候选数**: 1223 | **Review 覆盖率**: 66.4% | **启用低 Review 权重覆盖**: `False`
- **采用权重**: `impact=0.3`, `survival=0.25`, `consensus=0.2`, `diffusion=0.25`
- **Top 30 状态分布**: Merged=30, Open=0, Closed=0

## 1. 四因子正交性检验（Pearson 相关系数，越接近 0 越正交）

| 因子对 | 相关系数 r |
| :--- | --: |
| `impact` vs `survival` | -0.03 |
| `impact` vs `consensus` | -0.018 |
| `impact` vs `diffusion` | 0.047 |
| `survival` vs `consensus` | 0.558 |
| `survival` vs `diffusion` | -0.009 |
| `consensus` vs `diffusion` | -0.052 |

## 2. Top 30 白盒打分明细

| Rank | PR | 状态 | 日期 | 总分 | Impact | Surv | Cons | Diff | 召回通道 | 标题 |
| --: | :--- | :---: | :---: | --: | --: | --: | --: | --: | :--- | :--- |
| 1 | `#712` | MERGED | 2025-08-19 | **0.9204** | 0.94 | 0.75 | 0.87 | 0.84 | `R1,R2,R3,R4,R5,R6` | feat: GRPO + SFT Dtensor support for multimodal training  |
| 2 | `#4539` | MERGED | 2026-11-06 | **0.8910** | 0.86 | 0.74 | 0.76 | 0.68 | `R2,R3,R4,R5` | feat(data_plane): add NIXL-only RDMA data plane backend (backend: ni |
| 3 | `#2608` | MERGED | 2026-07-21 | **0.8885** | 0.92 | 0.76 | 0.83 | 0.77 | `R1,R3,R4,R5,R6` | feat: add checkpoint-engine refit interface and integrate NIXL |
| 4 | `#4429` | MERGED | 2026-11-04 | **0.8827** | 0.84 | 0.65 | 0.86 | 0.76 | `R3,R4,R5` | feat(gym): support Environment Server tasksets |
| 5 | `#2439` | MERGED | 2026-05-24 | **0.8697** | 0.97 | 0.79 | 0.86 | 0.63 | `R2,R3,R4,R5,R6` | feat: data plane transfer queue integration |
| 6 | `#4500` | MERGED | 2026-11-02 | **0.8581** | 0.87 | 0.78 | 0.87 | 0.54 | `R3,R4,R5` | feat(checkpoint): add Gym turn-level rollout recovery |
| 7 | `#3917` | MERGED | 2026-09-07 | **0.8538** | 0.92 | 0.72 | 0.80 | 0.76 | `R2,R3,R4,R5` | feat(sft): add SFT v2 stage 1 with the Energon multimodal data path |
| 8 | `#3294` | MERGED | 2026-10-18 | **0.8447** | 0.79 | 0.71 | 0.87 | 0.68 | `R3,R4,R5` | perf: Reduce MXFP8 refit weight-transfer overheads |
| 9 | `#5153` | MERGED | 2026-11-13 | **0.8384** | 0.80 | 0.64 | 0.78 | 0.68 | `R3,R4,R5` | build: bump vllm to 0.33.0 |
| 10 | `#4080` | MERGED | 2026-09-28 | **0.8363** | 0.87 | 0.74 | 0.81 | 0.68 | `R3,R4,R5` | build: bump vllm to 0.29.0 |
| 11 | `#4277` | MERGED | 2026-10-15 | **0.8262** | 0.77 | 0.69 | 0.79 | 0.68 | `R1,R3,R4,R5` | docs(automodel): rename the DTensor backend to Automodel |
| 12 | `#4472` | MERGED | 2026-10-22 | **0.8096** | 0.72 | 0.67 | 0.68 | 0.76 | `R1,R3,R4,R5` | feat(vlm): support Super video RL data and model loading |
| 13 | `#3480` | MERGED | 2026-08-29 | **0.8034** | 0.86 | 0.77 | 0.94 | 0.54 | `R1,R3,R4,R5` | feat(sc): recover replay buffer from native TQ checkpoints |
| 14 | `#3837` | MERGED | 2026-09-05 | **0.8018** | 0.93 | 0.82 | 0.77 | 0.54 | `R2,R3,R4,R5` | feat(sc): gate-authoritative token capture via an external TransferQ |
| 15 | `#1006` | MERGED | 2025-09-29 | **0.8009** | 0.64 | 0.70 | 0.75 | 0.93 | `R2,R3,R4,R5,R6` | feat: add on policy distillation algorithm |
| 16 | `#4105` | MERGED | 2026-09-18 | **0.8007** | 0.78 | 0.72 | 0.77 | 0.76 | `R3,R4,R5` | feat: add Energon-owned SFT sequence packing |
| 17 | `#3566` | MERGED | 2026-09-19 | **0.8000** | 0.85 | 0.72 | 0.75 | 0.68 | `R3,R4,R5` | feat: add end-to-end TE NVFP4 training with per-token vLLM rollout |
| 18 | `#3960` | MERGED | 2026-10-19 | **0.7979** | 0.67 | 0.73 | 0.88 | 0.68 | `R4,R5` | feat(automodel): speculative decoding draft co-training |
| 19 | `#4191` | MERGED | 2026-09-30 | **0.7944** | 0.78 | 0.70 | 0.68 | 0.76 | `R3,R4,R5` | feat(capture): capture vLLM VLM media alongside token deltas |
| 20 | `#3898` | MERGED | 2026-09-18 | **0.7937** | 0.80 | 0.73 | 0.78 | 0.68 | `R3,R4,R5` | feat(data-plane): add Mooncake storage checkpoints |
| 21 | `#4818` | MERGED | 2026-11-01 | **0.7916** | 0.88 | 0.76 | 0.84 | 0.44 | `R3,R4` | feat(loss): add score centering with sampler top-k capture |
| 22 | `#4905` | MERGED | 2026-11-11 | **0.7891** | 0.96 | 0.67 | 0.79 | 0.44 | `R3,R4` | feat(dynamo)!: serve NeMo RL's own vLLM rollouts through Dynamo's ba |
| 23 | `#2078` | MERGED | 2026-04-01 | **0.7836** | 0.73 | 0.72 | 0.66 | 0.84 | `R3,R4,R5,R6` | feat: Add Eagle3 online speculative decoding support |
| 24 | `#2957` | MERGED | 2026-09-04 | **0.7778** | 0.81 | 0.65 | 0.78 | 0.76 | `R3,R4,R5` | feat(vlm): route VLM GRPO through TQ trainer when data_plane.enabled |
| 25 | `#3345` | MERGED | 2026-09-08 | **0.7773** | 0.86 | 0.68 | 0.66 | 0.76 | `R3,R4,R5` | feat(mpo): add Nemotron Omni Nano and Super training |
| 26 | `#4959` | MERGED | 2026-12-01 | **0.7717** | 0.83 | 0.55 | 0.69 | 0.54 | `R3,R4,R5` | feat(ppo): privileged value on the SingleController |
| 27 | `#4506` | MERGED | 2026-11-11 | **0.7699** | 0.91 | 0.80 | 0.86 | 0.33 | `R3,R4` | feat(checkpoint): recover active vLLM generation prefixes |
| 28 | `#3527` | MERGED | 2026-08-11 | **0.7675** | 0.88 | 0.67 | 0.62 | 0.76 | `R3,R4,R5` | feat(grpo): deduplicate multimodal payloads |
| 29 | `#4198` | MERGED | 2026-09-23 | **0.7664** | 0.71 | 0.69 | 0.73 | 0.68 | `R1,R3,R4,R5` | refactor(dtensor): remove the DTensor v1 policy worker |
| 30 | `#4282` | MERGED | 2026-10-08 | **0.7650** | 0.65 | 0.66 | 0.77 | 0.68 | `R1,R3,R4,R5` | refactor(automodel): rename the DTensor v2 workers to Automodel |
