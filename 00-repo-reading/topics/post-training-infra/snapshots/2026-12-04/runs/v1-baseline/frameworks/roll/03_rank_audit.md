> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 3 白盒精排审计报告：`roll` (`alibaba/ROLL`)

- **精排候选数**: 66 | **Review 覆盖率**: 8.8% | **启用低 Review 权重覆盖**: `True`
- **采用权重**: `impact=0.35`, `survival=0.3`, `consensus=0.1`, `diffusion=0.25`
- **Top 30 状态分布**: Merged=15, Open=12, Closed=3

## 1. 四因子正交性检验（Pearson 相关系数，越接近 0 越正交）

| 因子对 | 相关系数 r |
| :--- | --: |
| `impact` vs `survival` | 0.058 |
| `impact` vs `consensus` | -0.073 |
| `impact` vs `diffusion` | 0.109 |
| `survival` vs `consensus` | -0.114 |
| `survival` vs `diffusion` | 0.095 |
| `consensus` vs `diffusion` | -0.143 |

## 2. Top 30 白盒打分明细

| Rank | PR | 状态 | 日期 | 总分 | Impact | Surv | Cons | Diff | 召回通道 | 标题 |
| --: | :--- | :---: | :---: | --: | --: | --: | --: | --: | :--- | :--- |
| 1 | `#202` | MERGED | 2025-10-29 | **0.8367** | 0.96 | 0.63 | 0.55 | 0.91 | `R2,R3,R5,R6` | (feat): publish roll flash. |
| 2 | `#504` | MERGED | 2026-09-29 | **0.8142** | 0.96 | 0.62 | 0.58 | 0.76 | `R3,R4,R5` | (feat): publish v0.4.0. |
| 3 | `#338` | MERGED | 2026-02-04 | **0.8065** | 0.97 | 0.76 | 0.39 | 0.76 | `R2,R3,R5` | (feat): publish roll v0.2.0. |
| 4 | `#463` | MERGED | 2026-06-18 | **0.7766** | 0.95 | 0.74 | 0.39 | 0.76 | `R3,R5` | (feat): publish v0.3.0. |
| 5 | `#341` | MERGED | 2026-02-05 | **0.7475** | 0.83 | 0.76 | 0.39 | 0.76 | `R2,R3` | (chore): append commiter for v0.2.0. |
| 6 | `#527` | OPEN | 2026-11-24 | **0.6928** | 0.64 | 0.50 | 0.49 | 0.68 | `R1,R3,R5` | fix(xpu): add explicit device placement for Ray workers and vLLM |
| 7 | `#273` | CLOSED | 2025-12-03 | **0.6524** | 0.92 | 0.35 | 0.59 | 0.76 | `R3,R4,R5` | 添加训推修复功能（add feature train-infer-mismatch） |
| 8 | `#28` | MERGED | 2025-06-13 | **0.6309** | 0.78 | 0.37 | 0.39 | 0.91 | `R3,R5,R6` | (feat): add qwen2.5-vl pipeline. |
| 9 | `#378` | OPEN | 2026-03-14 | **0.6178** | 0.88 | 0.50 | 0.29 | 0.61 | `R3,R5` | [WIP] Enable concurrent Multi-LoRA training and GPU time-sharing for |
| 10 | `#384` | MERGED | 2026-03-17 | **0.5947** | 0.46 | 0.64 | 0.39 | 0.84 | `R5,R6` | feat: support rock native env and provide demo to run agent rollout  |
| 11 | `#526` | OPEN | 2026-11-23 | **0.5943** | 0.56 | 0.50 | 0.49 | 0.68 | `R1,R3,R4,R5` | feat(xpu): add Intel XPU platform support |
| 12 | `#502` | OPEN | 2026-09-27 | **0.5835** | 0.89 | 0.50 | 0.29 | 0.44 | `R3` | feat: add experimental Qwen3.8-Flash-Next post-training support |
| 13 | `#530` | OPEN | 2026-11-27 | **0.5764** | 0.58 | 0.50 | 0.39 | 0.68 | `R1,R3,R5` | feat(xpu): enable Ulysses context parallel on XPU |
| 14 | `#494` | OPEN | 2026-08-30 | **0.5672** | 0.59 | 0.50 | 0.38 | 0.68 | `R3,R5` | fix(dynamic batching): preserve static mini-batch updates |
| 15 | `#522` | OPEN | 2026-11-11 | **0.5603** | 0.56 | 0.50 | 0.38 | 0.76 | `R5` | feat(agentic): add Runta sandbox env and Python code tool |
| 16 | `#524` | OPEN | 2026-11-18 | **0.5488** | 0.53 | 0.50 | 0.39 | 0.68 | `R3,R4` | fix: use device-neutral platform calls instead of torch.cuda |
| 17 | `#251` | MERGED | 2025-11-17 | **0.5412** | 0.36 | 0.62 | 0.39 | 0.84 | `R5,R6` | (feat): Add sokoban sandbox env example and script demo for ROCK |
| 18 | `#216` | MERGED | 2025-11-05 | **0.5172** | 0.37 | 0.53 | 0.39 | 0.84 | `R5,R6` | (fix): fix patch version and mcp client. |
| 19 | `#315` | CLOSED | 2026-01-08 | **0.5155** | 0.71 | 0.35 | 0.46 | 0.47 | `R3,R4,R5` | feat: Add DeepSpeed SFT support and vLLM server mode for reward mode |
| 20 | `#438` | OPEN | 2026-05-08 | **0.5141** | 0.58 | 0.50 | 0.38 | 0.50 | `R3` | fix: resolve distributed stability issues, LoRA weight sync, and rec |
| 21 | `#68` | MERGED | 2025-06-25 | **0.5140** | 0.80 | 0.61 | 0.39 | 0.25 | `R3` | translate comment to English and add copyright signature |
| 22 | `#70` | MERGED | 2025-06-30 | **0.5105** | 0.80 | 0.60 | 0.39 | 0.25 | `R3` | Revert "translate comment to English and add copyright signature" |
| 23 | `#473` | MERGED | 2026-07-14 | **0.5069** | 0.41 | 0.51 | 0.39 | 0.76 | `R5` | feat(mcore-adapter): support rope_parameters for Transformers v5+ co |
| 24 | `#369` | OPEN | 2026-03-09 | **0.5040** | 0.41 | 0.50 | 0.38 | 0.76 | `R5` | feat(vlm): 添加可配置的 prompt 过滤功能 |
| 25 | `#30` | MERGED | 2025-06-13 | **0.4970** | 0.66 | 0.63 | 0.48 | 0.25 | `R3` | (feat): update mcore 0.12 |
| 26 | `#137` | MERGED | 2025-08-12 | **0.4924** | 0.71 | 0.52 | 0.54 | 0.25 | `R3,R4` | [Hardware]Add support of 0.5B, 7B and 30B models on AMD GPUs. |
| 27 | `#380` | OPEN | 2026-03-16 | **0.4853** | 0.64 | 0.50 | 0.72 | 0.25 | `R3,R4` | feat: Add npu megatron support |
| 28 | `#393` | OPEN | 2026-03-20 | **0.4839** | 0.78 | 0.50 | 0.44 | 0.25 | `R3` | Add CoreX BI-V150 compatibility support |
| 29 | `#318` | MERGED | 2026-01-14 | **0.4701** | 0.54 | 0.65 | 0.44 | 0.25 | `R3,R4` | feat: Add DeepSpeed SFT support and quality-of-life improvements |
| 30 | `#105` | CLOSED | 2025-07-22 | **0.4564** | 0.42 | 0.35 | 0.38 | 0.76 | `R5` | update for glm4_moe |
