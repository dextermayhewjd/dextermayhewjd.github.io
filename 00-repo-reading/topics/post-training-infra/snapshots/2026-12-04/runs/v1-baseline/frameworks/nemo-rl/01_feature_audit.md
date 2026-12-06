> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 1 特征工程审计报告：`nemo-rl` (`NVIDIA-NeMo/RL`)

- **总 PR 数**: 4269 | **含核心代码非噪音 PR**: 2584 (60.5%)
- **Core Maintainer 识别数**: 35 人 | **Review 覆盖率**: 66.4%
- **含新建核心文件 PR 数**: 349 | **平均 Rename 追踪后文件存活率**: 92.2%

## 1. 噪音与结构标记分布

- `is_bot`: 79
- `is_docs_only`: 252
- `is_tests_only`: 163
- `is_ci_only`: 320
- `is_deps_only`: 77
- `is_cosmetic_chore`: 50
- `is_rfc_explicit`: 6
- `linked_issue_competition_size >= 2`: 261
- `is_revert / is_deprecation_or_removal`: 12 / 63

## 2. 核心数值特征分布

| 特征 | 非零数 (%) | P50 | P90 | P99 | Max |
| :--- | --: | --: | --: | --: | --: |
| `core_files_count` | 2657/4269 (62.2%) | 1.00 | 10.00 | 30.00 | 69.00 |
| `cross_module_fanout` | 2657/4269 (62.2%) | 1.00 | 3.00 | 7.00 | 12.00 |
| `new_core_files_count` | 585/4269 (13.7%) | 0.00 | 1.00 | 8.00 | 58.00 |
| `log_churn` | 4254/4269 (99.6%) | 5.00 | 7.92 | 9.61 | 11.36 |
| `downstream_touch_count_90d` | 1287/4269 (30.1%) | 0.00 | 48.00 | 221.00 | 454.00 |
| `downstream_touch_count_total` | 1316/4269 (30.8%) | 0.00 | 122.00 | 481.00 | 960.00 |
| `in_degree_citations` | 1121/4269 (26.3%) | 0.00 | 1.00 | 5.00 | 11.00 |
| `review_threads_count` | 1574/4269 (36.9%) | 0.00 | 9.00 | 37.00 | 137.00 |
| `comments_count` | 3811/4269 (89.3%) | 2.00 | 11.00 | 34.00 | 115.00 |
| `cochange_decoupling_score` | 235/4269 (5.5%) | 0.00 | 0.00 | 0.13 | 0.47 |

## 3. 极值样本抽检（验证特征没有算歪）

### Top 8 · 跨模块扇出 (`cross_module_fanout`)
- `#1782` [CLOSED] **cross_module_fanout=12** | fanout=12 | core=66 | Useability refactoring
- `#265` [MERGED] **cross_module_fanout=11** | fanout=11 | core=69 | feat: Updated Name to NeMo RL
- `#3921` [CLOSED] **cross_module_fanout=9** | fanout=9 | core=31 | feat(minf-mm-sc/tq): Support SC/TQ multimodal inference.
- `#350` [MERGED] **cross_module_fanout=8** | fanout=8 | core=44 | fix: Fixed a ton of mypy static typing issues
- `#4148` [OPEN] **cross_module_fanout=8** | fanout=8 | core=41 | feat(gym): integrate whole-episode exact-call capture with GRPO
- `#787` [CLOSED] **cross_module_fanout=8** | fanout=8 | core=38 | Rohit/test sft vlm
- `#675` [MERGED] **cross_module_fanout=8** | fanout=8 | core=31 | chore: switch from mypy to pyrefly
- `#3965` [CLOSED] **cross_module_fanout=8** | fanout=8 | core=30 | feat(osworld): add aligned asynchronous Molt B8 training

### Top 8 · 后续引用引力 (`in_degree_citations`)
- `#4124` [MERGED] **in_degree_citations=11** | fanout=7 | core=21 | feat(cc): reconstruct training segments from ordinary rollout history
- `#4198` [MERGED] **in_degree_citations=11** | fanout=4 | core=13 | refactor(dtensor): remove the DTensor v1 policy worker
- `#4680` [OPEN] **in_degree_citations=9** | fanout=4 | core=34 | feat(csd): add cross-tokenizer distillation and sub-token preparation
- `#2355` [MERGED] **in_degree_citations=9** | fanout=3 | core=16 | feat: Update Megatron Inference
- `#3929` [MERGED] **in_degree_citations=9** | fanout=2 | core=8 | feat: pause SingleController refits and enable KV recomputation by default
- `#3454` [CLOSED] **in_degree_citations=8** | fanout=6 | core=19 | feat: FT & R
- `#3498` [MERGED] **in_degree_citations=8** | fanout=3 | core=12 | build(automodel): bump Automodel to r0.6.0
- `#5047` [MERGED] **in_degree_citations=8** | fanout=2 | core=8 | feat(forest): train PPO on multi-row rollouts

### Top 8 · 下游增量修改热度 (`downstream_touch_count_total`)
- `#1267` [MERGED] **downstream_touch_count_total=960** | fanout=2 | core=12 | feat: refit refactoring with zmq and overlapping
- `#1409` [MERGED] **downstream_touch_count_total=960** | fanout=2 | core=12 | cp: `feat: refit refactoring with zmq and overlapping (1267)` into `r0.4.0`
- `#1264` [MERGED] **downstream_touch_count_total=960** | fanout=2 | core=11 | fix: enhancing non-colocated refit performance by having inclusive comm group
- `#1465` [MERGED] **downstream_touch_count_total=959** | fanout=7 | core=23 | fix: update async recipe to use inflight weight update
- `#1311` [MERGED] **downstream_touch_count_total=958** | fanout=2 | core=11 | cp: `fix: enhancing non-colocated refit performance by having inclusive comm group (1264)`
- `#436` [MERGED] **downstream_touch_count_total=841** | fanout=5 | core=10 | Geshen/work
- `#1212` [MERGED] **downstream_touch_count_total=832** | fanout=2 | core=12 | feat: KV cache quantization support in fp8 rollout in GRPO
- `#1382` [MERGED] **downstream_touch_count_total=817** | fanout=7 | core=14 | chore: use pydantic for yaml test validation

### Top 8 · 评审讨论线程 (`review_threads_count`)
- `#2267` [MERGED] **review_threads_count=137** | fanout=6 | core=29 | feat: Sglang Rollout Refactor
- `#4979` [MERGED] **review_threads_count=89** | fanout=4 | core=32 | feat(dynamo): serve NeMo-Gym through the Dynamo frontend
- `#3391` [MERGED] **review_threads_count=83** | fanout=7 | core=36 | feat(dynamo): add managed Slurm generation with W&B telemetry
- `#2508` [MERGED] **review_threads_count=81** | fanout=3 | core=17 | feat(xtoken): cross-tokenizer off-policy distillation
- `#602` [MERGED] **review_threads_count=75** | fanout=5 | core=16 | feat: Support DAPO dynamic sampling and reward shaping
- `#673` [MERGED] **review_threads_count=74** | fanout=2 | core=9 | feat: preference datasets
- `#3960` [MERGED] **review_threads_count=73** | fanout=2 | core=30 | feat(automodel): speculative decoding draft co-training
- `#4914` [MERGED] **review_threads_count=71** | fanout=3 | core=12 | feat(single-controller): vLLM rollout-only simulator (no_op train backend)

### Top 8 · 模块共变打破重构 (`cochange_decoupling_score`)
- `#2058` [MERGED] **cochange_decoupling_score=0.4667** | fanout=2 | core=7 | Bumping the remaining stack for transformers v5
- `#1462` [MERGED] **cochange_decoupling_score=0.4048** | fanout=2 | core=2 | cp: `Add DAPO dataset and Deepseek-v3 config` (#1281) into `r0.4.0`
- `#2335` [MERGED] **cochange_decoupling_score=0.3917** | fanout=2 | core=2 | fix: fix the blocking env issue
- `#686` [MERGED] **cochange_decoupling_score=0.3818** | fanout=2 | core=6 | feat: refit metadata optimization
- `#543` [MERGED] **cochange_decoupling_score=0.3704** | fanout=2 | core=4 | feat: fp8 block scaling
- `#2118` [MERGED] **cochange_decoupling_score=0.3455** | fanout=2 | core=2 | feat: support async GDPO
- `#3618` [MERGED] **cochange_decoupling_score=0.3393** | fanout=2 | core=3 | fix: make nccl_reshard_refit_info wire-safe for the generation-worker.
- `#1327` [MERGED] **cochange_decoupling_score=0.3214** | fanout=2 | core=3 | feat: Add Penguin env
