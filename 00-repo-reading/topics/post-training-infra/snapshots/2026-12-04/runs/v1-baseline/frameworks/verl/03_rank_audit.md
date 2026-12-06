> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 3 白盒精排审计报告：`verl` (`verl-project/verl`)

- **精排候选数**: 1751 | **Review 覆盖率**: 80.1% | **启用低 Review 权重覆盖**: `False`
- **采用权重**: `impact=0.3`, `survival=0.25`, `consensus=0.2`, `diffusion=0.25`
- **Top 30 状态分布**: Merged=24, Open=6, Closed=0

## 1. 四因子正交性检验（Pearson 相关系数，越接近 0 越正交）

| 因子对 | 相关系数 r |
| :--- | --: |
| `impact` vs `survival` | -0.02 |
| `impact` vs `consensus` | 0.138 |
| `impact` vs `diffusion` | 0.192 |
| `survival` vs `consensus` | 0.251 |
| `survival` vs `diffusion` | 0.003 |
| `consensus` vs `diffusion` | 0.012 |

## 2. Top 30 白盒打分明细

| Rank | PR | 状态 | 日期 | 总分 | Impact | Surv | Cons | Diff | 召回通道 | 标题 |
| --: | :--- | :---: | :---: | --: | --: | --: | --: | --: | :--- | :--- |
| 1 | `#7971` | MERGED | 2026-11-02 | **0.9598** | 0.92 | 0.77 | 0.97 | 0.68 | `R1,R3,R4,R5` | [megatron, vllm, env] feat: add native NVFP4 training and rollout wi |
| 2 | `#8968` | MERGED | 2026-12-02 | **0.9272** | 0.96 | 0.69 | 0.68 | 0.76 | `R3,R4,R5` | [BREAKING][fsdp, veomni, model] refactor: modularize transformer mon |
| 3 | `#8395` | MERGED | 2026-11-27 | **0.9103** | 0.91 | 0.75 | 0.72 | 0.68 | `R3,R4,R5` | [ckpt, megatron, rollout, vllm, ci, doc] feat: sharded_nixl checkpoi |
| 4 | `#8780` | MERGED | 2026-11-26 | **0.9083** | 0.89 | 0.73 | 0.76 | 0.68 | `R3,R4,R5` | [vllm, rollout] refactor: refit through vLLM reload lifecycle, drop  |
| 5 | `#8287` | MERGED | 2026-10-19 | **0.9057** | 0.92 | 0.79 | 0.79 | 0.68 | `R1,R3,R4,R5` | [BREAKING][megatron, vllm, sglang, rollout, doc] refactor: unify QAT |
| 6 | `#6974` | MERGED | 2026-07-16 | **0.8892** | 0.91 | 0.73 | 0.88 | 0.84 | `R3,R4,R5,R6` | [ckpt,rollout] feat: sharded delta weight sync over NCCL for disaggr |
| 7 | `#5041` | MERGED | 2026-03-21 | **0.8854** | 0.92 | 0.81 | 0.75 | 0.77 | `R2,R3,R4,R5,R6` | [fsdp,megatron,vllm,trainer,algo] feat: On-Policy Distillation  |
| 8 | `#8625` | MERGED | 2026-11-16 | **0.8833** | 0.82 | 0.75 | 0.78 | 0.68 | `R3,R4,R5` | [BREAKING][trainer, recipe, ci, doc] refactor: remove V0 trainer and |
| 9 | `#1138` | MERGED | 2025-04-25 | **0.8596** | 0.88 | 0.68 | 0.97 | 0.71 | `R1,R3,R4,R5,R6` | [rollout] feat: introduce vLLM AsyncLLM to support multi-turn rollou |
| 10 | `#8926` | MERGED | 2026-12-01 | **0.8456** | 0.85 | 0.62 | 0.60 | 0.76 | `R3,R4,R5` | [BREAKING][cfg, hardware, training_utils] feat: enable hardware-awar |
| 11 | `#8654` | MERGED | 2026-11-13 | **0.8370** | 0.89 | 0.55 | 0.70 | 0.76 | `R3,R4,R5` | [perf, fsdp, megatron, veomni] feat: add TileLang fused linear cross |
| 12 | `#8602` | OPEN | 2026-11-08 | **0.8337** | 0.93 | 0.50 | 0.78 | 0.68 | `R1,R3,R4,R5` | [rollout, vllm, trainer] feat: offload partial KV during colocated t |
| 13 | `#5401` | MERGED | 2026-04-10 | **0.8287** | 0.93 | 0.77 | 0.88 | 0.54 | `R1,R2,R3,R4,R5` | [trainer] feat: add new trainer with TranferQueue |
| 14 | `#9000` | OPEN | 2026-12-03 | **0.8210** | 0.83 | 0.50 | 0.70 | 0.68 | `R1,R3,R4,R5` | [fsdp, vllm, ckpt] feat: add Mooncake sparse weight resharding |
| 15 | `#109` | MERGED | 2025-01-18 | **0.8152** | 0.88 | 0.55 | 0.70 | 1.00 | `R3,R4,R5,R6` | [misc][Long Context] feat: support ulysses for long context training |
| 16 | `#4211` | MERGED | 2025-11-24 | **0.8077** | 0.87 | 0.77 | 0.72 | 0.68 | `R2,R3,R4,R5` | [trainer] feat: refactor workers with model engine |
| 17 | `#8249` | OPEN | 2026-10-15 | **0.8075** | 0.85 | 0.50 | 0.80 | 0.76 | `R1,R3,R4,R5` | [model, fsdp, cfg] feat: restore freeze_vision_tower and skip the du |
| 18 | `#5051` | MERGED | 2026-02-20 | **0.8048** | 0.79 | 0.80 | 0.85 | 0.68 | `R3,R4,R5` | [trainer] feat: Add Torchtitan as alternative training engine |
| 19 | `#6804` | MERGED | 2026-08-14 | **0.8042** | 0.70 | 0.70 | 0.75 | 0.91 | `R3,R4,R5,R6` | [BREAKING][rollout] feat: Add Multimodal Continuous Token |
| 20 | `#8096` | MERGED | 2026-12-02 | **0.8005** | 0.71 | 0.55 | 0.62 | 0.76 | `R1,R3,R4,R5` | [fsdp, model] fix: run fused LM heads through FSDP2 hooks |
| 21 | `#8526` | OPEN | 2026-11-03 | **0.7911** | 0.83 | 0.50 | 0.80 | 0.68 | `R3,R4,R5` | [ckpt, trainer, rollout, vllm, doc] feat: decoupled_async trainer wi |
| 22 | `#386` | MERGED | 2025-03-03 | **0.7889** | 0.91 | 0.49 | 0.65 | 1.00 | `R3,R4,R5,R6` | [feat] Initial support for VLMs, add Qwen2.5VL GRPO example |
| 23 | `#2981` | MERGED | 2025-10-17 | **0.7882** | 0.68 | 0.70 | 0.79 | 0.84 | `R3,R4,R5,R6` | [trainer, recipe] feat: fully async training recipe |
| 24 | `#8010` | MERGED | 2026-10-01 | **0.7838** | 0.87 | 0.76 | 0.80 | 0.47 | `R1,R3,R4,R5` | [rollout, vllm, algo, fsdp, trainer, doc] feat: score centering for  |
| 25 | `#2345` | MERGED | 2025-07-08 | **0.7812** | 0.79 | 0.78 | 0.67 | 0.76 | `R3,R4,R5` | [misc] feat: trace rollout generation and tool calls using weave |
| 26 | `#3496` | MERGED | 2025-09-18 | **0.7805** | 0.66 | 0.69 | 0.91 | 0.76 | `R1,R3,R4,R5` | [model] fix: refactor qwen2vl patches & support no-image input for f |
| 27 | `#5031` | MERGED | 2026-01-27 | **0.7780** | 0.87 | 0.73 | 0.69 | 0.68 | `R3,R4,R5` | [ckpt] feat: add CheckpointEngineManager |
| 28 | `#6097` | MERGED | 2026-06-04 | **0.7746** | 0.90 | 0.64 | 0.75 | 0.68 | `R3,R4,R5` | [tool, rollout] feat: Use SkipManager to uniformly manage the skippi |
| 29 | `#8961` | OPEN | 2026-12-02 | **0.7699** | 0.88 | 0.50 | 0.76 | 0.47 | `R1,R3,R4,R5` | [algo, trainer, rollout, cfg, doc] feat: add learner-recomputed trun |
| 30 | `#8701` | OPEN | 2026-11-16 | **0.7690** | 0.82 | 0.50 | 0.64 | 0.68 | `R3,R4,R5` | [rollout, fully_async, trainer] fix: keep R3 routing consistent acro |
