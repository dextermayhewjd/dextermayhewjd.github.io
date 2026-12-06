> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 2 多路召回审计报告：`nemo-rl` (`NVIDIA-NeMo/RL`)

- **总 PR**: 4269 | **核心非噪音池**: 2584
- **总召回 PR**: **1223** (28.6% of all, 47.3% of core)
- **多路命中 (≥2 channels)**: 546 (44.6%)
- **架构墓地分流 (`02_graveyard.jsonl`)**: 58 条
- **动态阈值**: `ds_thresh=25.0`, `eng_thresh=43.0`

## 1. 各通道召回量分布

| 召回通道 | 命中数 | 占召回池比例 |
| :--- | --: | --: |
| `R1_rfc_and_competition` | 207 | 16.9% |
| `R2_survival_foundation` | 34 | 2.8% |
| `R3_structural_fanout` | 699 | 57.2% |
| `R4_core_consensus` | 471 | 38.5% |
| `R5_domain_probe` | 506 | 41.4% |
| `R6_cross_repo_pioneer` | 41 | 3.4% |

## 2. 【漏召回抽检】未被召回的高互动核心 PR Top 15

- `#3751` [MERGED] eng=42 | core=7 | fanout=2 | feat: performance optimization of clipped pg loss
- `#4158` [MERGED] eng=42 | core=5 | fanout=1 | fix(LOO-Norm-Advantage): Fix spike in LOO normed advantage.
- `#3829` [MERGED] eng=42 | core=4 | fanout=1 | feat(ppo): decouple actor and critic training epochs
- `#3715` [MERGED] eng=42 | core=3 | fanout=2 | feat(draft): add projected soft CE for DFlash
- `#5403` [OPEN] eng=41 | core=10 | fanout=1 | build(automodel): bump Automodel to 41f926247376
- `#5202` [MERGED] eng=39 | core=7 | fanout=2 | feat(sc): support dynamic sampling on the token-capture path
- `#1534` [MERGED] eng=39 | core=5 | fanout=2 | feat: per-worker active/idle timeline + IFB size logging
- `#5365` [OPEN] eng=39 | core=5 | fanout=1 | fix(xtoken): correct teacher scoring, sample counts and optimizer offload
- `#3369` [MERGED] eng=39 | core=2 | fanout=1 | feat(nemo-gym): define shard configuration
- `#3427` [MERGED] eng=39 | core=1 | fanout=1 | feat: add single controller doc and gb200 nightly tests
- `#1891` [CLOSED] eng=38 | core=1 | fanout=1 | feat: skip logprob and reference logprob computation under certain conditions
- `#2489` [MERGED] eng=38 | core=1 | fanout=1 | feat: Add support for GLM 5.1 GRPO
- `#4859` [MERGED] eng=37 | core=7 | fanout=2 | perf: finalize async checkpoints at step boundaries
- `#360` [MERGED] eng=37 | core=4 | fanout=1 | feat: SFT on OpenMathInstruct-2
- `#4114` [MERGED] eng=37 | core=4 | fanout=2 | fix(automodel): honor training logprob chunks for local vocabulary

## 3. 【漏召回抽检】未被召回的大核心文件改动 PR Top 15

- `#1749` [CLOSED] core=20 | fanout=2 | churn=4281+/2260- | feat: Adding quantization aware training support with Model-Optimizer
- `#5097` [OPEN] core=20 | fanout=2 | churn=3363+/620- | feat(megatron): serve NeMo-Gym through the Dynamo frontend's chat engine
- `#4125` [OPEN] core=15 | fanout=2 | churn=7482+/208- | feat(draft) - Add Dynamic CP Support
- `#5239` [MERGED] core=15 | fanout=2 | churn=643+/623- | refactor(utils): migrate checkpointing configs to BaseModel
- `#3992` [OPEN] core=14 | fanout=2 | churn=3986+/2297- | feat: add Qwen3.8 Flash Next support
- `#2076` [CLOSED] core=12 | fanout=1 | churn=3134+/3095- | fix: add Qwen3.5 related changes
- `#3825` [OPEN] core=12 | fanout=2 | churn=2243+/8- | feat(oapl): add Offline Advantage-weighted Partition-function Loss algorithm [Work In Prog
- `#2133` [OPEN] core=12 | fanout=2 | churn=1809+/218- | feat: Enable Dynamic Context Parallelism for long context training
- `#5266` [OPEN] core=12 | fanout=1 | churn=1304+/106- | perf(vllm): add opt-in packed captured logprob histories
- `#1409` [MERGED] core=12 | fanout=2 | churn=721+/601- | cp: `feat: refit refactoring with zmq and overlapping (1267)` into `r0.4.0`
- `#1408` [CLOSED] core=12 | fanout=2 | churn=449+/593- | feat: [Draft do not merge] Bridge buffer cache
- `#5129` [CLOSED] core=12 | fanout=1 | churn=578+/357- | build(automodel): bump Automodel to 41f9262
- `#4729` [OPEN] core=12 | fanout=2 | churn=351+/4- | fix(checkpoint): stop training at the next step after a failed background save
- `#5364` [OPEN] core=11 | fanout=2 | churn=1826+/1710- | refactor(distillation): move cross-tokenizer code under neutral names
- `#4099` [MERGED] core=11 | fanout=2 | churn=2571+/187- | feat(capture): support reward penalties and effort shaping
