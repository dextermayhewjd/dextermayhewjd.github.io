> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 3 白盒精排审计报告：`relax` (`redai-studio/Relax`)

- **精排候选数**: 295 | **Review 覆盖率**: 85.4% | **启用低 Review 权重覆盖**: `False`
- **采用权重**: `impact=0.3`, `survival=0.25`, `consensus=0.2`, `diffusion=0.25`
- **Top 30 状态分布**: Merged=15, Open=15, Closed=0

## 1. 四因子正交性检验（Pearson 相关系数，越接近 0 越正交）

| 因子对 | 相关系数 r |
| :--- | --: |
| `impact` vs `survival` | -0.077 |
| `impact` vs `consensus` | 0.192 |
| `impact` vs `diffusion` | 0.09 |
| `survival` vs `consensus` | 0.291 |
| `survival` vs `diffusion` | 0.054 |
| `consensus` vs `diffusion` | -0.041 |

## 2. Top 30 白盒打分明细

| Rank | PR | 状态 | 日期 | 总分 | Impact | Surv | Cons | Diff | 召回通道 | 标题 |
| --: | :--- | :---: | :---: | --: | --: | --: | --: | --: | :--- | :--- |
| 1 | `#761` | MERGED | 2026-11-23 | **0.9695** | 0.96 | 0.81 | 0.67 | 0.76 | `R2,R3,R4,R5` | feat(replay): add router and multimodal replay manager |
| 2 | `#257` | MERGED | 2026-10-04 | **0.8703** | 0.81 | 0.80 | 0.67 | 0.77 | `R1,R3,R4,R5,R6` | 【Task.31】feat(dpo): add pair-aware DPO training |
| 3 | `#256` | MERGED | 2026-10-21 | **0.8700** | 0.77 | 0.80 | 0.82 | 0.63 | `R1,R3,R4,R5,R6` | feat(data-plane): enable RDMA transport for TransferQueue |
| 4 | `#682` | OPEN | 2026-11-14 | **0.8689** | 0.95 | 0.50 | 0.77 | 0.76 | `R1,R3,R4,R5` | 【No.1 2/4】feat(weight-sync): consume checkpoint deltas over shared s |
| 5 | `#683` | OPEN | 2026-11-14 | **0.8446** | 0.96 | 0.50 | 0.66 | 0.76 | `R1,R3,R4,R5` | 【No.1 3/4】feat(weight-sync): transfer versioned checkpoints over TCP |
| 6 | `#891` | OPEN | 2026-12-04 | **0.8376** | 0.91 | 0.50 | 0.66 | 0.76 | `R3,R4,R5` | feat(agentic): support cc harness harbor qwen38 |
| 7 | `#461` | MERGED | 2026-10-22 | **0.8293** | 0.93 | 0.85 | 0.72 | 0.50 | `R2,R3,R4` | feat(training): [1/4] integrate SFT data and recovery contracts |
| 8 | `#705` | MERGED | 2026-11-25 | **0.8192** | 0.83 | 0.79 | 0.87 | 0.44 | `R3,R4` | feat(recovery): add local recovery for Rollout and ActorFwd |
| 9 | `#684` | OPEN | 2026-11-14 | **0.8188** | 0.97 | 0.50 | 0.56 | 0.76 | `R1,R3,R4,R5` | 【No.1 4/4】perf(weight-sync): reuse source shards and reduce verifica |
| 10 | `#469` | MERGED | 2026-10-26 | **0.7951** | 0.81 | 0.90 | 0.75 | 0.44 | `R2,R3,R4` | feat(megatron): [3/4] integrate Qwen3.8 training and model operators |
| 11 | `#741` | OPEN | 2026-11-19 | **0.7834** | 0.84 | 0.50 | 0.60 | 0.76 | `R3,R4,R5` | feat(sft): support MiniMax-M3.1-Flash SFT |
| 12 | `#758` | MERGED | 2026-11-26 | **0.7777** | 0.76 | 0.70 | 0.73 | 0.44 | `R1,R2,R3,R4` | feat(fsdp-turbo): add fsdp-turbo backend |
| 13 | `#694` | MERGED | 2026-11-18 | **0.7603** | 0.87 | 0.76 | 0.69 | 0.44 | `R3` | feat(diffusion): add SenseNova ART RL on the SFT model |
| 14 | `#804` | MERGED | 2026-11-26 | **0.7487** | 0.68 | 0.55 | 0.55 | 0.76 | `R3,R4,R5` | fix: harden rollout and multimodal lifecycles |
| 15 | `#545` | OPEN | 2026-11-03 | **0.7473** | 0.84 | 0.50 | 0.52 | 0.76 | `R1,R3,R5` | 【No.17 2/2】feat(sft): add bounded frozen conditioning cache for mult |
| 16 | `#619` | OPEN | 2026-11-10 | **0.7466** | 0.75 | 0.50 | 0.67 | 0.68 | `R3,R4,R5` | perf(weight-sync): redistribute colocated expert and TP shards |
| 17 | `#476` | MERGED | 2026-11-16 | **0.7315** | 0.77 | 0.55 | 0.44 | 0.70 | `R1,R3,R5,R6` | 【No.7 2/2】feat(lora): publish immutable adapters for resident sessio |
| 18 | `#460` | OPEN | 2026-10-21 | **0.7272** | 0.91 | 0.50 | 0.56 | 0.68 | `R3,R5` | feat: add DeepSeek V4.1, fix BSHD training, and unify Hopper/Blackwe |
| 19 | `#669` | OPEN | 2026-11-13 | **0.7247** | 0.70 | 0.50 | 0.62 | 0.68 | `R3,R4,R5` | 【No.15】feat(agentic): weight version tracking and staleness audit fo |
| 20 | `#568` | OPEN | 2026-11-05 | **0.7245** | 0.63 | 0.50 | 0.62 | 0.76 | `R1,R3,R4,R5` | 【No.1】feat(weight-sync): add versioned FULL checkpoint export |
| 21 | `#626` | MERGED | 2026-12-02 | **0.7171** | 0.62 | 0.76 | 0.70 | 0.44 | `R3,R4` | perf(weight-sync): sync weights directly from the GPU source and ove |
| 22 | `#685` | OPEN | 2026-11-14 | **0.7137** | 0.88 | 0.50 | 0.45 | 0.68 | `R3,R5` | 【No.3 2/3】feat(inference): unify independent GenRM and OPD teacher i |
| 23 | `#765` | OPEN | 2026-11-22 | **0.7115** | 0.85 | 0.50 | 0.44 | 0.68 | `R3,R5` | fix(weight-sync): reconstruct native expert exports |
| 24 | `#734` | OPEN | 2026-11-19 | **0.7012** | 0.69 | 0.50 | 0.46 | 0.76 | `R3,R4,R5` | feat(osworld): 新增 Nex 桌面训练接入及 VCS、视觉缓存和内存优化 |
| 25 | `#767` | MERGED | 2026-11-24 | **0.7000** | 0.54 | 0.76 | 0.63 | 0.77 | `R3,R4,R5,R6` | feat(Qwen3.8): Support FP8 SFT and BF16 Reference Runs |
| 26 | `#849` | OPEN | 2026-11-30 | **0.6978** | 0.83 | 0.50 | 0.67 | 0.44 | `R3,R4` | feat(glm): integrate GLM-5.3 and GLM-5.3-Flash |
| 27 | `#381` | OPEN | 2026-09-26 | **0.6965** | 0.95 | 0.50 | 0.76 | 0.47 | `R3,R4,R5` | 【No.3】feat(inference): Unified Inference Service |
| 28 | `#518` | MERGED | 2026-10-30 | **0.6964** | 0.72 | 0.65 | 0.38 | 0.70 | `R3,R5,R6` | fix: reduce R3 memory usage and fix async agentic rollout bugs |
| 29 | `#842` | MERGED | 2026-12-03 | **0.6961** | 0.73 | 0.55 | 0.59 | 0.50 | `R3,R4` | feat(megatron): Support Megatron FSDP |
| 30 | `#363` | MERGED | 2026-11-13 | **0.6931** | 0.57 | 0.76 | 0.82 | 0.55 | `R1,R4,R5,R6` | 【No.11】feat(straggler): low-overhead per-rank straggler profiler for |
