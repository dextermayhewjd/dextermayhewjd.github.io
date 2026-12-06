> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 1 特征工程审计报告：`prime-rl` (`PrimeIntellect-ai/prime-rl`)

- **总 PR 数**: 4520 | **含核心代码非噪音 PR**: 3559 (78.7%)
- **Core Maintainer 识别数**: 19 人 | **Review 覆盖率**: 67.1%
- **含新建核心文件 PR 数**: 394 | **平均 Rename 追踪后文件存活率**: 63.7%

## 1. 噪音与结构标记分布

- `is_bot`: 7
- `is_docs_only`: 121
- `is_tests_only`: 57
- `is_ci_only`: 263
- `is_deps_only`: 163
- `is_cosmetic_chore`: 82
- `is_rfc_explicit`: 5
- `linked_issue_competition_size >= 2`: 93
- `is_revert / is_deprecation_or_removal`: 50 / 102

## 2. 核心数值特征分布

| 特征 | 非零数 (%) | P50 | P90 | P99 | Max |
| :--- | --: | --: | --: | --: | --: |
| `core_files_count` | 3594/4520 (79.5%) | 2.00 | 11.00 | 32.00 | 135.00 |
| `cross_module_fanout` | 3594/4520 (79.5%) | 1.00 | 2.00 | 2.00 | 3.00 |
| `new_core_files_count` | 708/4520 (15.7%) | 0.00 | 1.00 | 8.00 | 43.00 |
| `log_churn` | 4507/4520 (99.7%) | 4.29 | 6.92 | 8.68 | 11.59 |
| `downstream_touch_count_90d` | 2031/4520 (44.9%) | 0.00 | 84.00 | 226.00 | 427.00 |
| `downstream_touch_count_total` | 2056/4520 (45.5%) | 0.00 | 253.00 | 711.00 | 1392.00 |
| `in_degree_citations` | 1056/4520 (23.4%) | 0.00 | 1.00 | 5.00 | 13.00 |
| `review_threads_count` | 1621/4520 (35.9%) | 0.00 | 4.00 | 21.00 | 84.00 |
| `comments_count` | 1160/4520 (25.7%) | 0.00 | 1.00 | 5.00 | 16.00 |
| `cochange_decoupling_score` | 22/4520 (0.5%) | 0.00 | 0.00 | 0.00 | 0.21 |

## 3. 极值样本抽检（验证特征没有算歪）

### Top 8 · 跨模块扇出 (`cross_module_fanout`)
- `#4423` [CLOSED] **cross_module_fanout=3** | fanout=3 | core=92 | refactor(inference): prime-rl's vLLM changes as a vLLM plugin, plus a stock-vLLM image
- `#4424` [CLOSED] **cross_module_fanout=3** | fanout=3 | core=88 | refactor(inference): vLLM plugin package and stock-vLLM image (vLLM 0.33)
- `#3143` [CLOSED] **cross_module_fanout=3** | fanout=3 | core=35 | feat: add NVFP4 grouped expert recipe
- `#3120` [CLOSED] **cross_module_fanout=3** | fanout=3 | core=26 | feat(kernels): add SM100 NVFP4 grouped GEMM
- `#2462` [CLOSED] **cross_module_fanout=3** | fanout=3 | core=20 | [codex] add sglang backend and nccl broadcast
- `#4438` [CLOSED] **cross_module_fanout=3** | fanout=3 | core=14 | [e2e, do not merge] vLLM 0.32 plugin image + ModelExpress pull
- `#4439` [CLOSED] **cross_module_fanout=3** | fanout=3 | core=14 | [e2e, do not merge] vLLM 0.33 plugin image + ModelExpress pull
- `#4919` [MERGED] **cross_module_fanout=2** | fanout=2 | core=135 | feat: organize prime-rl-configs into entrypoints, components and blocks

### Top 8 · 后续引用引力 (`in_degree_citations`)
- `#4232` [MERGED] **in_degree_citations=13** | fanout=2 | core=14 | feat(rl): one paired GPU capture and one support gather for score centering (exact on repl
- `#4297` [MERGED] **in_degree_citations=10** | fanout=2 | core=17 | feat(transport): retain shipped rollouts until a trainer checkpoint covers them
- `#4600` [OPEN] **in_degree_citations=10** | fanout=2 | core=13 | feat(sft): System One data and the decision loss
- `#3833` [CLOSED] **in_degree_citations=9** | fanout=2 | core=58 | Chore/remove transformers modeling
- `#4085` [OPEN] **in_degree_citations=9** | fanout=2 | core=22 | feat(weights): sparse XOR deltas for the filesystem weight broadcast
- `#2485` [CLOSED] **in_degree_citations=9** | fanout=2 | core=15 | feat(sft): Enable VLM SFT 
- `#4899` [MERGED] **in_degree_citations=8** | fanout=2 | core=90 | feat: split public entrypoint configs from internal component configs
- `#2746` [MERGED] **in_degree_citations=8** | fanout=2 | core=41 | feat: algorithm abstraction — named algorithm classes + inline frozen-model references (gr

### Top 8 · 下游增量修改热度 (`downstream_touch_count_total`)
- `#487` [MERGED] **downstream_touch_count_total=1392** | fanout=1 | core=17 | Decrease log verbosity and enable W&B logging
- `#520` [MERGED] **downstream_touch_count_total=1344** | fanout=1 | core=24 | Fix actual type errors
- `#482` [MERGED] **downstream_touch_count_total=1324** | fanout=1 | core=6 | Sami/clean data v2 rebase
- `#724` [MERGED] **downstream_touch_count_total=1288** | fanout=1 | core=12 | Improve benchmark suite
- `#795` [MERGED] **downstream_touch_count_total=1259** | fanout=1 | core=12 | Simple implementation of different loss scaling
- `#505` [MERGED] **downstream_touch_count_total=1205** | fanout=1 | core=8 | Implement W&B sample logging
- `#650` [MERGED] **downstream_touch_count_total=1202** | fanout=1 | core=14 | [feat] expert parallel trainer
- `#895` [MERGED] **downstream_touch_count_total=1168** | fanout=1 | core=12 | Deprecate monitor abstraction

### Top 8 · 评审讨论线程 (`review_threads_count`)
- `#2485` [CLOSED] **review_threads_count=84** | fanout=2 | core=15 | feat(sft): Enable VLM SFT 
- `#1617` [MERGED] **review_threads_count=64** | fanout=1 | core=6 | Add elastic inference pool with DNS-based service discovery
- `#2746` [MERGED] **review_threads_count=56** | fanout=2 | core=41 | feat: algorithm abstraction — named algorithm classes + inline frozen-model references (gr
- `#2336` [CLOSED] **review_threads_count=51** | fanout=1 | core=18 | feat: add orch2 — async-native orchestrator redesign
- `#1593` [MERGED] **review_threads_count=50** | fanout=1 | core=9 | [feat] Multi run ckpt
- `#1896` [MERGED] **review_threads_count=48** | fanout=1 | core=3 | Feature: Add platform integration.
- `#2030` [MERGED] **review_threads_count=46** | fanout=1 | core=15 | feat: disaggregated prefill-decode inference with multi-replica support
- `#3471` [MERGED] **review_threads_count=41** | fanout=2 | core=47 | feat: consolidate eval cli

### Top 8 · 模块共变打破重构 (`cochange_decoupling_score`)
- `#2521` [MERGED] **cochange_decoupling_score=0.213** | fanout=2 | core=3 | [codex] make renderers default for rollouts
- `#2436` [MERGED] **cochange_decoupling_score=0.2104** | fanout=2 | core=7 | feat(renderer): expose preserve_*_thinking flags in RendererConfig
- `#2496` [MERGED] **cochange_decoupling_score=0.2075** | fanout=2 | core=3 | feat: opt-in renderer-based tokenization for SFT (reland)
- `#2495` [MERGED] **cochange_decoupling_score=0.1985** | fanout=2 | core=3 | Revert "feat: opt-in renderer-based tokenization for SFT"
- `#2493` [MERGED] **cochange_decoupling_score=0.1884** | fanout=2 | core=3 | feat: opt-in renderer-based tokenization for SFT
- `#2459` [MERGED] **cochange_decoupling_score=0.1593** | fanout=2 | core=2 | feat(orchestrator): drop groups after max_error_reschedule_attempts
- `#2457` [MERGED] **cochange_decoupling_score=0.1321** | fanout=2 | core=5 | [Inference]: KV Cache offloading for non-PD deployments
- `#2454` [MERGED] **cochange_decoupling_score=0.1119** | fanout=2 | core=2 | [Weight Transfer]: Support quantize_in_weight_transfer + EPLB
