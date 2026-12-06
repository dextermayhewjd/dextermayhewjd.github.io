> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 3 白盒精排审计报告：`miles` (`radixark/miles`)

- **精排候选数**: 1851 | **Review 覆盖率**: 84.2% | **启用低 Review 权重覆盖**: `False`
- **采用权重**: `impact=0.3`, `survival=0.25`, `consensus=0.2`, `diffusion=0.25`
- **Top 30 状态分布**: Merged=29, Open=1, Closed=0

## 1. 四因子正交性检验（Pearson 相关系数，越接近 0 越正交）

| 因子对 | 相关系数 r |
| :--- | --: |
| `impact` vs `survival` | -0.161 |
| `impact` vs `consensus` | 0.056 |
| `impact` vs `diffusion` | 0.259 |
| `survival` vs `consensus` | 0.225 |
| `survival` vs `diffusion` | -0.11 |
| `consensus` vs `diffusion` | 0.005 |

## 2. Top 30 白盒打分明细

| Rank | PR | 状态 | 日期 | 总分 | Impact | Surv | Cons | Diff | 召回通道 | 标题 |
| --: | :--- | :---: | :---: | --: | --: | --: | --: | --: | :--- | :--- |
| 1 | `#4550` | MERGED | 2026-11-19 | **0.9240** | 0.92 | 0.62 | 0.89 | 0.76 | `R3,R4,R5` | [1/3] Add a plugin interface that lets packages watch a training run |
| 2 | `#492` | MERGED | 2026-01-22 | **0.9076** | 0.94 | 0.92 | 0.80 | 0.76 | `R2,R3,R4,R5` | Enable experimental rollout flag for CI tests |
| 3 | `#4571` | MERGED | 2026-11-19 | **0.8964** | 0.92 | 0.57 | 0.85 | 0.76 | `R3,R4,R5` | [2/3] Move the built-in dashboard onto the observer interface |
| 4 | `#4267` | MERGED | 2026-10-28 | **0.8916** | 0.88 | 0.73 | 0.88 | 0.68 | `R3,R4,R5` | [6/6] Add --use-output-store |
| 5 | `#1469` | MERGED | 2026-07-28 | **0.8703** | 0.88 | 0.71 | 0.88 | 0.77 | `R2,R3,R4,R5,R6` | [fsdp] fsdp backend fix |
| 6 | `#3171` | MERGED | 2026-10-02 | **0.8615** | 0.88 | 0.85 | 0.68 | 0.68 | `R2,R3,R4,R5` | feat (trainer): trainer refactor with torchtitan backend support |
| 7 | `#4213` | MERGED | 2026-11-06 | **0.8582** | 0.89 | 0.62 | 0.81 | 0.68 | `R3,R4,R5` | Run the torchtitan trainer on TPU (torch_tpu) |
| 8 | `#1559` | MERGED | 2026-07-07 | **0.8462** | 0.86 | 0.74 | 0.85 | 0.70 | `R2,R3,R4,R5,R6` | Add GLM-5/5.1/5.2 (744B MoE) LoRA RL support  |
| 9 | `#1740` | MERGED | 2026-08-04 | **0.8452** | 0.92 | 0.78 | 0.81 | 0.68 | `R2,R3,R4,R5` | feat (async): support evaluation for fully-async training (dedicated |
| 10 | `#4625` | MERGED | 2026-11-06 | **0.8355** | 0.87 | 0.57 | 0.81 | 0.68 | `R3,R4,R5` | Add Tinker external weights downloads, checkpoint TTLs and deletes |
| 11 | `#4264` | MERGED | 2026-10-28 | **0.8340** | 0.82 | 0.60 | 0.80 | 0.76 | `R3,R4,R5` | [5/6] Delete output store objects once nothing can read them |
| 12 | `#4209` | MERGED | 2026-10-20 | **0.8298** | 0.82 | 0.76 | 0.62 | 0.68 | `R2,R3,R4,R5` | [1/9] Route the training path's device calls through miles.platforms |
| 13 | `#383` | MERGED | 2026-01-03 | **0.8269** | 0.94 | 0.77 | 0.61 | 0.77 | `R2,R3,R5,R6` | update code |
| 14 | `#4608` | MERGED | 2026-11-06 | **0.8266** | 0.73 | 0.77 | 0.79 | 0.61 | `R2,R4,R5` | Add the backend-agnostic LoRA adapter checkpoint library |
| 15 | `#4589` | MERGED | 2026-11-06 | **0.8213** | 0.82 | 0.65 | 0.70 | 0.68 | `R3,R4,R5` | [TPU] Weight sync over ICI for a trainer and engine sharing one slic |
| 16 | `#4957` | MERGED | 2026-11-26 | **0.8212** | 0.68 | 0.67 | 0.84 | 0.68 | `R4,R5` | [TPU] True on-policy training for Qwen3 and dense Qwen3.5-family mod |
| 17 | `#515` | MERGED | 2026-01-24 | **0.8157** | 0.98 | 0.79 | 0.47 | 0.77 | `R2,R3,R4,R5,R6` | Rebase |
| 18 | `#4703` | MERGED | 2026-11-19 | **0.8119** | 0.85 | 0.55 | 0.70 | 0.68 | `R3,R4,R5` | TPU: train Qwen3.5 / Qwen3.6 / Qwen3.8 with torchtitan, with a launc |
| 19 | `#3318` | MERGED | 2026-09-23 | **0.8097** | 0.84 | 0.75 | 0.77 | 0.61 | `R2,R3,R4,R5` | Unify LoRA target selection with HF model layouts |
| 20 | `#575` | MERGED | 2026-02-18 | **0.8062** | 0.81 | 0.69 | 0.71 | 0.77 | `R2,R3,R4,R5,R6` | Refactor and fix rollout routing replay (R3) |
| 21 | `#591` | MERGED | 2026-07-27 | **0.8040** | 0.77 | 0.73 | 0.77 | 0.77 | `R3,R4,R5,R6` | [feat]support rollout data transfer with mooncake |
| 22 | `#3198` | MERGED | 2026-09-24 | **0.8019** | 0.79 | 0.71 | 0.82 | 0.68 | `R3,R4,R5` | Unify HF snapshot and checkpoint writing |
| 23 | `#4724` | MERGED | 2026-11-10 | **0.8012** | 0.77 | 0.59 | 0.74 | 0.68 | `R3,R4,R5` | TPU trainer: compile the first step while the engine starts (--compi |
| 24 | `#2851` | MERGED | 2026-09-25 | **0.7996** | 0.71 | 0.72 | 0.82 | 0.76 | `R3,R4,R5` | Let agents outside the cluster reach session servers on more than on |
| 25 | `#502` | MERGED | 2026-02-05 | **0.7979** | 0.82 | 0.59 | 0.71 | 0.84 | `R2,R3,R4,R5,R6` | [feat] Support OAI TITO v1 |
| 26 | `#994` | MERGED | 2026-06-16 | **0.7972** | 0.82 | 0.72 | 0.69 | 0.77 | `R3,R4,R5,R6` | [OPD] [2/N] Move to miles/rollout, add CI test and docs |
| 27 | `#3995` | MERGED | 2026-10-26 | **0.7972** | 0.79 | 0.60 | 0.77 | 0.68 | `R3,R4,R5` | torchtitan: full-parameter GLM-5.3-Flash on 4×8 H200 with CPU offloa |
| 28 | `#4105` | OPEN | 2026-10-15 | **0.7939** | 0.94 | 0.50 | 0.70 | 0.76 | `R3,R4,R5` | feat(step5): add StepFun Step-5-Preview RL support |
| 29 | `#993` | MERGED | 2026-06-05 | **0.7935** | 0.84 | 0.70 | 0.66 | 0.77 | `R3,R4,R5,R6` | [OPD] [1/N] Decouple on-policy distillation from advantage estimator |
| 30 | `#4150` | MERGED | 2026-10-21 | **0.7929** | 0.80 | 0.61 | 0.66 | 0.76 | `R3,R4,R5` | dashboard: lightweight sandbox health monitor |
