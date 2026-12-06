> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 3 白盒精排审计报告：`slime` (`THUDM/slime`)

- **精排候选数**: 429 | **Review 覆盖率**: 15.2% | **启用低 Review 权重覆盖**: `True`
- **采用权重**: `impact=0.35`, `survival=0.3`, `consensus=0.1`, `diffusion=0.25`
- **Top 30 状态分布**: Merged=23, Open=6, Closed=1

## 1. 四因子正交性检验（Pearson 相关系数，越接近 0 越正交）

| 因子对 | 相关系数 r |
| :--- | --: |
| `impact` vs `survival` | 0.15 |
| `impact` vs `consensus` | -0.265 |
| `impact` vs `diffusion` | 0.014 |
| `survival` vs `consensus` | 0.066 |
| `survival` vs `diffusion` | 0.002 |
| `consensus` vs `diffusion` | -0.161 |

## 2. Top 30 白盒打分明细

| Rank | PR | 状态 | 日期 | 总分 | Impact | Surv | Cons | Diff | 召回通道 | 标题 |
| --: | :--- | :---: | :---: | --: | --: | --: | --: | --: | :--- | :--- |
| 1 | `#2444` | MERGED | 2026-10-07 | **0.8292** | 0.97 | 0.70 | 0.51 | 0.68 | `R3,R4,R5` | Support manual Megatron restarts with retained serving |
| 2 | `#501` | MERGED | 2025-12-04 | **0.8267** | 0.85 | 0.62 | 0.76 | 0.84 | `R2,R3,R4,R5,R6` | [FSDP, VLM] feat: add vlm training for FSDP |
| 3 | `#640` | MERGED | 2025-10-31 | **0.7819** | 0.73 | 0.71 | 0.60 | 0.93 | `R3,R5,R6` | Support MTP training |
| 4 | `#2410` | MERGED | 2026-09-28 | **0.7811** | 0.98 | 0.65 | 0.41 | 0.68 | `R2,R3,R5` | Support distributed fully async rollout and add straw to slime |
| 5 | `#2474` | MERGED | 2026-10-15 | **0.7645** | 0.96 | 0.55 | 0.41 | 0.76 | `R3,R5` | Support fully async coding-agent RL with 128k Qwen contexts |
| 6 | `#2005` | MERGED | 2026-06-17 | **0.7315** | 0.58 | 0.71 | 0.86 | 0.84 | `R4,R5,R6` | [coding-agent-rl] Refactor coding-agent RL: turn-node TrajectoryMana |
| 7 | `#2390` | MERGED | 2026-09-18 | **0.7309** | 0.95 | 0.60 | 0.41 | 0.68 | `R3,R5` | sync from internal |
| 8 | `#2262` | MERGED | 2026-08-11 | **0.7300** | 0.85 | 0.70 | 0.62 | 0.61 | `R3,R5` | feat(glm5): align Megatron DeepEP training with SGLang rollout |
| 9 | `#1538` | MERGED | 2026-02-03 | **0.7290** | 0.69 | 0.61 | 0.60 | 0.84 | `R3,R4,R5,R6` | [Feature] Add megatron version for on policy distillation |
| 10 | `#2016` | MERGED | 2026-06-04 | **0.7254** | 0.88 | 0.59 | 0.41 | 0.77 | `R3,R5,R6` | Fully support --rollout-external-engine-addrs |
| 11 | `#2` | MERGED | 2025-06-30 | **0.7190** | 0.88 | 0.41 | 0.72 | 0.86 | `R3,R4,R5,R6` | [rollout] feat: implement partial rollout feature on rollout engine  |
| 12 | `#335` | MERGED | 2025-09-17 | **0.7184** | 0.63 | 0.64 | 0.61 | 0.84 | `R3,R4,R5,R6` |  Add basic VLM data pipeline |
| 13 | `#2448` | MERGED | 2026-10-09 | **0.7072** | 0.92 | 0.55 | 0.41 | 0.61 | `R3,R5` | [release] bump to v0.4.0 |
| 14 | `#673` | MERGED | 2025-11-12 | **0.7042** | 0.61 | 0.61 | 0.64 | 0.84 | `R3,R4,R5,R6` | [on-policy distillation] support and related data handling |
| 15 | `#552` | MERGED | 2025-10-22 | **0.7036** | 0.65 | 0.65 | 0.51 | 0.86 | `R2,R5,R6` | [docker] trim megatron and sglang patch |
| 16 | `#1234` | MERGED | 2025-12-27 | **0.6950** | 0.77 | 0.60 | 0.51 | 0.76 | `R3,R5` | [VLM] optimize VLM processing |
| 17 | `#1232` | MERGED | 2025-12-26 | **0.6938** | 0.60 | 0.65 | 0.77 | 0.76 | `R3,R4,R5` | Revert data processing of VLM |
| 18 | `#2472` | OPEN | 2026-10-15 | **0.6933** | 0.92 | 0.50 | 0.30 | 0.68 | `R3,R5` | Add Qwen3-30B FP8-experts deterministic stack (DeepGEMM, residual ch |
| 19 | `#2485` | OPEN | 2026-10-19 | **0.6918** | 0.83 | 0.50 | 0.41 | 0.68 | `R3,R5` | Add P2P weight synchronization for disaggregated Megatron and SGLang |
| 20 | `#242` | MERGED | 2025-09-22 | **0.6895** | 0.61 | 0.71 | 0.75 | 0.71 | `R5,R6` | [Feature] Support token in token out for multi turn tasks |
| 21 | `#2089` | MERGED | 2026-07-02 | **0.6787** | 0.82 | 0.72 | 0.52 | 0.47 | `R3,R4,R5` | [2/n] Disaggregated rollout: disk-level delta weight sync |
| 22 | `#2430` | OPEN | 2026-09-29 | **0.6758** | 0.85 | 0.50 | 0.40 | 0.68 | `R3,R5` | Form fully-async batches like molt and add the FlashREINFORCE recipe |
| 23 | `#2164` | OPEN | 2026-07-01 | **0.6695** | 0.93 | 0.50 | 0.30 | 0.76 | `R3,R5` | support multimodal qwen36 sft |
| 24 | `#715` | MERGED | 2025-11-13 | **0.6657** | 0.81 | 0.63 | 0.41 | 0.61 | `R3,R5` | Support rollout routing replay |
| 25 | `#2051` | OPEN | 2026-06-11 | **0.6656** | 0.91 | 0.50 | 0.41 | 0.68 | `R3,R5` | [Feature] Mopd (Multi-Teacher On-Policy distillation) supported |
| 26 | `#2216` | MERGED | 2026-08-20 | **0.6614** | 0.84 | 0.69 | 0.50 | 0.47 | `R3,R5` | feat: add backend-aware MUSA support |
| 27 | `#1318` | MERGED | 2026-01-04 | **0.6583** | 0.70 | 0.55 | 0.41 | 0.77 | `R3,R5,R6` | [refactor] Make sglang_rollout.py shorter and add prefix cached info |
| 28 | `#2431` | OPEN | 2026-09-29 | **0.6583** | 0.85 | 0.50 | 0.30 | 0.68 | `R3,R5` | Continue multi-turn agent turns across weight updates and add an MoE |
| 29 | `#2468` | CLOSED | 2026-10-12 | **0.6577** | 0.93 | 0.35 | 0.41 | 0.76 | `R3,R5` | Feat/prism omni colocate rl |
| 30 | `#405` | MERGED | 2025-09-30 | **0.6559** | 0.66 | 0.63 | 0.41 | 0.71 | `R3,R5,R6` | [feat] support fault tolerant for rollout engines |
