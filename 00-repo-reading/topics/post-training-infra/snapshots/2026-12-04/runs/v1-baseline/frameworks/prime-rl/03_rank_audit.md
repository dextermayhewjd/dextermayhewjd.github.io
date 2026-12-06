> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 3 白盒精排审计报告：`prime-rl` (`PrimeIntellect-ai/prime-rl`)

- **精排候选数**: 859 | **Review 覆盖率**: 67.1% | **启用低 Review 权重覆盖**: `False`
- **采用权重**: `impact=0.3`, `survival=0.25`, `consensus=0.2`, `diffusion=0.25`
- **Top 30 状态分布**: Merged=23, Open=5, Closed=2

## 1. 四因子正交性检验（Pearson 相关系数，越接近 0 越正交）

| 因子对 | 相关系数 r |
| :--- | --: |
| `impact` vs `survival` | -0.011 |
| `impact` vs `consensus` | 0.176 |
| `impact` vs `diffusion` | 0.114 |
| `survival` vs `consensus` | 0.093 |
| `survival` vs `diffusion` | -0.12 |
| `consensus` vs `diffusion` | -0.379 |

## 2. Top 30 白盒打分明细

| Rank | PR | 状态 | 日期 | 总分 | Impact | Surv | Cons | Diff | 召回通道 | 标题 |
| --: | :--- | :---: | :---: | --: | --: | --: | --: | --: | :--- | :--- |
| 1 | `#2746` | MERGED | 2026-06-27 | **0.8250** | 0.90 | 0.77 | 0.83 | 0.68 | `R2,R4,R5` | feat: algorithm abstraction — named algorithm classes + inline froze |
| 2 | `#4456` | MERGED | 2026-11-25 | **0.7974** | 0.84 | 0.72 | 0.79 | 0.50 | `R4` | feat: checkpoint in-queue and in-flight rollouts with memory snapsho |
| 3 | `#3861` | MERGED | 2026-10-29 | **0.7949** | 0.80 | 0.71 | 0.58 | 0.76 | `R4,R5` | refactor(trainer)!: fold multimodal into trainer/vlm.py; one VLM reg |
| 4 | `#3261` | MERGED | 2026-08-18 | **0.7894** | 0.87 | 0.76 | 0.78 | 0.68 | `R4,R5` | feat(orchestrator): add composable curricula |
| 5 | `#4365` | MERGED | 2026-11-09 | **0.7882** | 0.75 | 0.64 | 0.63 | 0.76 | `R4,R5` | chore: bump vLLM to 0.33.0 (torch 2.14.0) |
| 6 | `#4551` | MERGED | 2026-11-23 | **0.7841** | 0.88 | 0.76 | 0.74 | 0.44 | `R4` | feat(inkling2): add Inkling 2 Small RL support on H200 |
| 7 | `#4575` | MERGED | 2026-11-22 | **0.7700** | 0.75 | 0.63 | 0.59 | 0.68 | `R4,R5` | feat(inference): bidirectional KV transfer for P/D |
| 8 | `#2546` | MERGED | 2026-05-19 | **0.7635** | 0.75 | 0.67 | 0.75 | 0.77 | `R4,R5,R6` | feat: first-class sft+opd training modes |
| 9 | `#3313` | MERGED | 2026-08-21 | **0.7352** | 0.65 | 0.63 | 0.76 | 0.77 | `R1,R4,R5,R6` | feat: drop on in-queue staleness + first-class cancellation type |
| 10 | `#4466` | MERGED | 2026-11-12 | **0.7338** | 0.80 | 0.55 | 0.45 | 0.77 | `R5,R6` | feat: live draft swaps and sampling replay under speculative decodin |
| 11 | `#4015` | MERGED | 2026-10-29 | **0.7321** | 0.80 | 0.68 | 0.78 | 0.44 | `R1,R4` | feat(modelexpress): test #3890 end to end on MX f24c721 (server laun |
| 12 | `#4558` | MERGED | 2026-11-17 | **0.7287** | 0.66 | 0.55 | 0.65 | 0.68 | `R4,R5` | chore: bump vLLM to 0.34.0 |
| 13 | `#4916` | OPEN | 2026-12-02 | **0.7248** | 0.78 | 0.50 | 0.55 | 0.68 | `R5` | feat(inference): add mooncake-master entrypoint and Kubernetes Moonc |
| 14 | `#4747` | MERGED | 2026-11-26 | **0.7215** | 0.74 | 0.58 | 0.47 | 0.68 | `R4,R5` | feat(env): a per-replica sample server holds the samples and scores  |
| 15 | `#4423` | CLOSED | 2026-11-08 | **0.7118** | 0.92 | 0.35 | 0.54 | 0.76 | `R3,R4,R5` | refactor(inference): prime-rl's vLLM changes as a vLLM plugin, plus  |
| 16 | `#4473` | OPEN | 2026-11-11 | **0.7104** | 0.79 | 0.50 | 0.53 | 0.68 | `R4,R5` | feat(inference): EPLB for RL, placed by the trainer at weight update |
| 17 | `#3651` | MERGED | 2026-10-20 | **0.7084** | 0.77 | 0.72 | 0.75 | 0.44 | `R4` | Mario/overlap moe kernel integration |
| 18 | `#4375` | MERGED | 2026-11-03 | **0.7082** | 0.83 | 0.66 | 0.59 | 0.50 | `R2` | feat: move the env server from verifiers into prime_rl.env |
| 19 | `#4620` | MERGED | 2026-11-26 | **0.7078** | 0.72 | 0.61 | 0.41 | 0.68 | `R4,R5` | feat(trainer): NVFP4 routed experts matching vLLM's online nvfp4_per |
| 20 | `#4472` | OPEN | 2026-11-11 | **0.7035** | 0.68 | 0.50 | 0.64 | 0.68 | `R4,R5` | feat(trainer,inference): native NVFP4 routed experts with one switch |
| 21 | `#3434` | MERGED | 2026-10-03 | **0.7015** | 0.65 | 0.62 | 0.55 | 0.76 | `R2,R4,R5` | feat(models): add native Qwen3.8 Flash Next |
| 22 | `#3075` | MERGED | 2026-07-21 | **0.6982** | 0.69 | 0.69 | 0.58 | 0.76 | `R4,R5` | feat(sft): multimodal (VLM) SFT |
| 23 | `#4424` | CLOSED | 2026-11-08 | **0.6970** | 0.95 | 0.35 | 0.51 | 0.76 | `R3,R5` | refactor(inference): vLLM plugin package and stock-vLLM image (vLLM  |
| 24 | `#3429` | MERGED | 2026-09-12 | **0.6906** | 0.87 | 0.70 | 0.68 | 0.50 | `R4` | feat(models): add native Qwen3.5 family implementation |
| 25 | `#4743` | MERGED | 2026-11-26 | **0.6882** | 0.61 | 0.65 | 0.47 | 0.68 | `R5` | feat: keep training samples on the env workers, build micro batches  |
| 26 | `#4791` | MERGED | 2026-11-26 | **0.6870** | 0.77 | 0.56 | 0.35 | 0.76 | `R5` | feat: remove the nixl weight broadcast |
| 27 | `#4273` | MERGED | 2026-10-28 | **0.6865** | 0.79 | 0.69 | 0.62 | 0.44 | `R4` | feat(orchestrator): update the orchestrator config live through the  |
| 28 | `#4057` | OPEN | 2026-10-13 | **0.6783** | 0.87 | 0.50 | 0.85 | 0.44 | `R4` | feat: DeepSeek-V4.1-Flash model definition (EP + FSDP, row-sharded e |
| 29 | `#4085` | OPEN | 2026-10-14 | **0.6754** | 0.87 | 0.50 | 0.83 | 0.44 | `R4` | feat(weights): sparse XOR deltas for the filesystem weight broadcast |
| 30 | `#4181` | MERGED | 2026-10-23 | **0.6722** | 0.72 | 0.60 | 0.41 | 0.76 | `R5` | feat(models): add native Muse Glimmer text training |
