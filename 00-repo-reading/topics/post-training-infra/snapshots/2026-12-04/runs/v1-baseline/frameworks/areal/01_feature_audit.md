> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 1 特征工程审计报告：`areal` (`areal-project/AReaL`)

- **总 PR 数**: 1583 | **含核心代码非噪音 PR**: 1123 (70.9%)
- **Core Maintainer 识别数**: 40 人 | **Review 覆盖率**: 76.1%
- **含新建核心文件 PR 数**: 221 | **平均 Rename 追踪后文件存活率**: 89.3%

## 1. 噪音与结构标记分布

- `is_bot`: 0
- `is_docs_only`: 142
- `is_tests_only`: 27
- `is_ci_only`: 72
- `is_deps_only`: 6
- `is_cosmetic_chore`: 103
- `is_rfc_explicit`: 25
- `linked_issue_competition_size >= 2`: 108
- `is_revert / is_deprecation_or_removal`: 7 / 38

## 2. 核心数值特征分布

| 特征 | 非零数 (%) | P50 | P90 | P99 | Max |
| :--- | --: | --: | --: | --: | --: |
| `core_files_count` | 1171/1583 (74.0%) | 2.00 | 14.00 | 45.00 | 328.00 |
| `cross_module_fanout` | 1171/1583 (74.0%) | 1.00 | 5.00 | 8.00 | 13.00 |
| `new_core_files_count` | 354/1583 (22.4%) | 0.00 | 2.00 | 21.00 | 181.00 |
| `log_churn` | 1570/1583 (99.2%) | 5.56 | 8.02 | 10.42 | 14.01 |
| `downstream_touch_count_90d` | 752/1583 (47.5%) | 0.00 | 55.00 | 162.00 | 394.00 |
| `downstream_touch_count_total` | 764/1583 (48.3%) | 0.00 | 130.00 | 456.00 | 1240.00 |
| `in_degree_citations` | 278/1583 (17.6%) | 0.00 | 1.00 | 3.00 | 8.00 |
| `review_threads_count` | 921/1583 (58.2%) | 1.00 | 9.00 | 29.00 | 50.00 |
| `comments_count` | 918/1583 (58.0%) | 1.00 | 3.00 | 8.00 | 13.00 |
| `cochange_decoupling_score` | 296/1583 (18.7%) | 0.00 | 0.10 | 0.30 | 0.52 |

## 3. 极值样本抽检（验证特征没有算歪）

### Top 8 · 跨模块扇出 (`cross_module_fanout`)
- `#771` [MERGED] **cross_module_fanout=13** | fanout=13 | core=56 | feat: improve logging
- `#154` [MERGED] **cross_module_fanout=13** | fanout=13 | core=52 | Refactor stage #1: AReaL-lite
- `#476` [CLOSED] **cross_module_fanout=13** | fanout=13 | core=42 | [wip] implement local sglang/vllm inference engine
- `#1171` [MERGED] **cross_module_fanout=12** | fanout=12 | core=328 | chore: ensure SPDX license header in python source files
- `#806` [MERGED] **cross_module_fanout=12** | fanout=12 | core=160 | chore: remove legacy code, config, and documentation
- `#875` [MERGED] **cross_module_fanout=11** | fanout=11 | core=67 | chore(infra): consolidate infrastructure and add create-pr command
- `#1496` [MERGED] **cross_module_fanout=10** | fanout=10 | core=35 | feat(engine): add native R3 router replay
- `#1340` [CLOSED] **cross_module_fanout=10** | fanout=10 | core=29 | Areal update

### Top 8 · 后续引用引力 (`in_degree_citations`)
- `#1491` [CLOSED] **in_degree_citations=8** | fanout=1 | core=5 | [codex] add immutable Memory Service evidence ledger
- `#1504` [CLOSED] **in_degree_citations=7** | fanout=1 | core=7 | [codex] add evidence-grounded Memory candidate revisions
- `#1505` [CLOSED] **in_degree_citations=6** | fanout=1 | core=9 | [codex] add immutable Memory release manifests
- `#1671` [MERGED] **in_degree_citations=4** | fanout=4 | core=13 | perf: reduce duplicated VLM rollout processing and transfers
- `#1702` [MERGED] **in_degree_citations=4** | fanout=5 | core=13 | feat: add Arena single- and multi-stream rollouts
- `#1797` [MERGED] **in_degree_citations=4** | fanout=7 | core=13 | feat(trainer): add score centering for off-policy RL
- `#1310` [MERGED] **in_degree_citations=4** | fanout=2 | core=12 | feat(awex): add colocated CUDA IPC weight transfer
- `#1509` [CLOSED] **in_degree_citations=4** | fanout=1 | core=11 | [codex] attest actual Memory runtime source reads

### Top 8 · 下游增量修改热度 (`downstream_touch_count_total`)
- `#154` [MERGED] **downstream_touch_count_total=1240** | fanout=13 | core=52 | Refactor stage #1: AReaL-lite
- `#297` [MERGED] **downstream_touch_count_total=774** | fanout=5 | core=13 | refactor: refactor examples structure, make fsdp and ulysses use independent device meshes
- `#567` [MERGED] **downstream_touch_count_total=737** | fanout=4 | core=10 | refactor: restrict the usage scope of the `rollout_batch` method
- `#555` [MERGED] **downstream_touch_count_total=692** | fanout=4 | core=11 | refactor: rename the `should_accept` argument in `rollout/prepare_batch` to `should_accept
- `#786` [MERGED] **downstream_touch_count_total=682** | fanout=6 | core=15 | refactor:  allow dynamic batch size without the `dynamic_filtering` function
- `#779` [MERGED] **downstream_touch_count_total=647** | fanout=6 | core=16 | feat: support colocated engines in the single-controller mode
- `#459` [MERGED] **downstream_touch_count_total=571** | fanout=5 | core=20 | refactor: migrate experimental Megatron components to main API; fix: fix several bugs in F
- `#789` [MERGED] **downstream_touch_count_total=549** | fanout=8 | core=20 | refactor: migrate grouped rollout from customized workflows to inference engines

### Top 8 · 评审讨论线程 (`review_threads_count`)
- `#388` [CLOSED] **review_threads_count=50** | fanout=3 | core=4 | New Algorithm: MAPO implementation
- `#758` [MERGED] **review_threads_count=47** | fanout=4 | core=15 | [Feat] Add FP8 training support
- `#607` [MERGED] **review_threads_count=45** | fanout=3 | core=5 | [FIx] Use gloo group barriers for distributed synchronization
- `#590` [MERGED] **review_threads_count=39** | fanout=5 | core=14 | [Feat] Add train/rollout offload support
- `#379` [MERGED] **review_threads_count=39** | fanout=3 | core=4 | impl distributed batch memory
- `#385` [MERGED] **review_threads_count=38** | fanout=1 | core=4 | [Feature] Update `ArealOpenAI` APIs, adds an example that finetunes Tongyi-DeepResearch ag
- `#1287` [CLOSED] **review_threads_count=37** | fanout=7 | core=25 | feat(archon): add ZERO1 DTA path with configs and tests
- `#525` [MERGED] **review_threads_count=35** | fanout=4 | core=9 | refactor: allow passing string paths and init kwargs as rollout workflows

### Top 8 · 模块共变打破重构 (`cochange_decoupling_score`)
- `#591` [MERGED] **cochange_decoupling_score=0.5221** | fanout=2 | core=3 | chore: automates session tracing context
- `#826` [MERGED] **cochange_decoupling_score=0.4727** | fanout=2 | core=5 | feat(scheduler): refactor fork_workers to public API with custom command support
- `#1098` [MERGED] **cochange_decoupling_score=0.4545** | fanout=2 | core=3 | fix(engine): restore SGLang VLM training
- `#964` [MERGED] **cochange_decoupling_score=0.395** | fanout=2 | core=3 | [Feat] Add on-policy distillation support
- `#862` [MERGED] **cochange_decoupling_score=0.3838** | fanout=2 | core=2 | feat(fsdp): add memory_efficient_load option for large model initialization
- `#1905` [MERGED] **cochange_decoupling_score=0.35** | fanout=3 | core=4 | feat(infra): replenish rejected rollout groups by stream
- `#452` [MERGED] **cochange_decoupling_score=0.3384** | fanout=2 | core=2 | feat: support additional bash cmds before running the training commands when using slurm
- `#511` [MERGED] **cochange_decoupling_score=0.3276** | fanout=3 | core=6 | [FEAT] Add experiment metadata (git commit) tracking and refactor version info
