> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 1 特征工程审计报告：`relax` (`redai-studio/Relax`)

- **总 PR 数**: 698 | **含核心代码非噪音 PR**: 482 (69.1%)
- **Core Maintainer 识别数**: 12 人 | **Review 覆盖率**: 85.4%
- **含新建核心文件 PR 数**: 87 | **平均 Rename 追踪后文件存活率**: 98.3%

## 1. 噪音与结构标记分布

- `is_bot`: 5
- `is_docs_only`: 32
- `is_tests_only`: 24
- `is_ci_only`: 34
- `is_deps_only`: 1
- `is_cosmetic_chore`: 25
- `is_rfc_explicit`: 33
- `linked_issue_competition_size >= 2`: 157
- `is_revert / is_deprecation_or_removal`: 1 / 7

## 2. 核心数值特征分布

| 特征 | 非零数 (%) | P50 | P90 | P99 | Max |
| :--- | --: | --: | --: | --: | --: |
| `core_files_count` | 496/698 (71.1%) | 2.00 | 18.00 | 74.00 | 112.00 |
| `cross_module_fanout` | 496/698 (71.1%) | 1.00 | 5.00 | 8.00 | 10.00 |
| `new_core_files_count` | 204/698 (29.2%) | 0.00 | 5.00 | 29.00 | 84.00 |
| `log_churn` | 697/698 (99.9%) | 6.24 | 8.86 | 10.16 | 11.02 |
| `downstream_touch_count_90d` | 188/698 (26.9%) | 0.00 | 18.00 | 93.00 | 129.00 |
| `downstream_touch_count_total` | 190/698 (27.2%) | 0.00 | 18.00 | 124.00 | 283.00 |
| `in_degree_citations` | 175/698 (25.1%) | 0.00 | 1.00 | 3.00 | 23.00 |
| `review_threads_count` | 437/698 (62.6%) | 2.00 | 12.00 | 35.00 | 100.00 |
| `comments_count` | 623/698 (89.3%) | 2.00 | 6.00 | 20.00 | 99.00 |
| `cochange_decoupling_score` | 52/698 (7.4%) | 0.00 | 0.00 | 0.21 | 0.41 |

## 3. 极值样本抽检（验证特征没有算歪）

### Top 8 · 跨模块扇出 (`cross_module_fanout`)
- `#560` [CLOSED] **cross_module_fanout=10** | fanout=10 | core=112 | 【No.13】refactor(args): 集中管理参数默认值与 Megatron 兼容逻辑
- `#521` [CLOSED] **cross_module_fanout=10** | fanout=10 | core=98 | 【No.13 2/2】refactor(args): read Relax parameters directly and build test args from declara
- `#730` [OPEN] **cross_module_fanout=10** | fanout=10 | core=71 | feat(replay): add reference delivery for rollout replay
- `#515` [CLOSED] **cross_module_fanout=9** | fanout=9 | core=79 | 【No.13 5/N】refactor(args): Megatron compat helpers and optional_arg
- `#514` [CLOSED] **cross_module_fanout=9** | fanout=9 | core=63 | 【No.13 4/N】refactor(args): sweep remaining Relax-owned getattr defaults
- `#761` [MERGED] **cross_module_fanout=9** | fanout=9 | core=52 | feat(replay): add router and multimodal replay manager
- `#486` [OPEN] **cross_module_fanout=9** | fanout=9 | core=37 | [DRAFT] feat(replay): add replay manager prototype
- `#896` [OPEN] **cross_module_fanout=8** | fanout=8 | core=52 | Draft: feat(tracing): add otel tracing across the RL training lifecycle

### Top 8 · 后续引用引力 (`in_degree_citations`)
- `#456` [OPEN] **in_degree_citations=23** | fanout=1 | core=1 | feat(data): route multimodal pixel tensors exclusively to PP0 for Qwen VL models
- `#461` [MERGED] **in_degree_citations=4** | fanout=8 | core=49 | feat(training): [1/4] integrate SFT data and recovery contracts
- `#205` [MERGED] **in_degree_citations=4** | fanout=5 | core=8 | 【NO.28】实现 RLOO advantage estimator
- `#381` [OPEN] **in_degree_citations=3** | fanout=7 | core=57 | 【No.3】feat(inference): Unified Inference Service
- `#469` [MERGED] **in_degree_citations=3** | fanout=4 | core=55 | feat(megatron): [3/4] integrate Qwen3.8 training and model operators
- `#619` [OPEN] **in_degree_citations=3** | fanout=4 | core=29 | perf(weight-sync): redistribute colocated expert and TP shards
- `#705` [MERGED] **in_degree_citations=3** | fanout=6 | core=25 | feat(recovery): add local recovery for Rollout and ActorFwd
- `#691` [MERGED] **in_degree_citations=3** | fanout=3 | core=22 | perf(qwen38): add opt-in CuTe QSA and CP optimizations

### Top 8 · 下游增量修改热度 (`downstream_touch_count_total`)
- `#205` [MERGED] **downstream_touch_count_total=187** | fanout=5 | core=8 | 【NO.28】实现 RLOO advantage estimator
- `#146` [MERGED] **downstream_touch_count_total=144** | fanout=2 | core=3 | fix(megatron): make FP16 optimizer settings configurable
- `#433` [MERGED] **downstream_touch_count_total=129** | fanout=5 | core=9 | feat(rollout): complete managed PD disaggregation
- `#202` [MERGED] **downstream_touch_count_total=129** | fanout=4 | core=6 | feat(rl): implement REINFORCE++ variants with global normalization
- `#56` [MERGED] **downstream_touch_count_total=125** | fanout=2 | core=3 | feat(npu): add NPU training support for Qwen3-4B and Qwen3.5-9B in full async and colocate
- `#554` [MERGED] **downstream_touch_count_total=107** | fanout=5 | core=8 | feat(hybrid): 通过 DCS 同步权重并支持弹性 Rollout
- `#91` [MERGED] **downstream_touch_count_total=107** | fanout=2 | core=3 | 【No.16】feat(data): configurable media-encoding thread pool via --encode-max-workers
- `#710` [MERGED] **downstream_touch_count_total=105** | fanout=4 | core=11 | 【No.13 4/N】refactor(args): read fully_async / sft_chunked_logits directly instead of getat

### Top 8 · 评审讨论线程 (`review_threads_count`)
- `#758` [MERGED] **review_threads_count=100** | fanout=4 | core=26 | feat(fsdp-turbo): add fsdp-turbo backend
- `#762` [OPEN] **review_threads_count=65** | fanout=7 | core=65 | 【No.3 3b/3】refactor(inference): migrate inference roles to a unified task control plane
- `#741` [OPEN] **review_threads_count=48** | fanout=6 | core=25 | feat(sft): support MiniMax-M3.1-Flash SFT
- `#688` [OPEN] **review_threads_count=42** | fanout=4 | core=34 | feat(glm): support GLM-5.3 LoRA SFT and HF export
- `#891` [OPEN] **review_threads_count=39** | fanout=7 | core=35 | feat(agentic): support cc harness harbor qwen38
- `#751` [CLOSED] **review_threads_count=37** | fanout=2 | core=3 | feat(checkpoint): merge native LoRA weights during CPU HF export
- `#815` [CLOSED] **review_threads_count=36** | fanout=6 | core=20 | Qwen38_pp_recipe
- `#381` [OPEN] **review_threads_count=35** | fanout=7 | core=57 | 【No.3】feat(inference): Unified Inference Service

### Top 8 · 模块共变打破重构 (`cochange_decoupling_score`)
- `#467` [MERGED] **cochange_decoupling_score=0.4091** | fanout=2 | core=5 | build(cuda): [2/4] package pinned runtimes and static patches for Hopper and Blackwell
- `#768` [MERGED] **cochange_decoupling_score=0.2857** | fanout=2 | core=2 | feat(sft): add Muon optimizer support
- `#497` [MERGED] **cochange_decoupling_score=0.2611** | fanout=2 | core=5 | perf(deepseek-v4): reduce QAT copy-back and DSA compilation overhead
- `#455` [MERGED] **cochange_decoupling_score=0.2571** | fanout=2 | core=7 | 【No.12 1/3】feat(fault-events): add bounded history and read-only queries
- `#551` [MERGED] **cochange_decoupling_score=0.2562** | fanout=2 | core=4 | feat(gemma4): add packed image-input SFT
- `#716` [MERGED] **cochange_decoupling_score=0.25** | fanout=2 | core=2 | perf(qwen38): reduce frozen PLE memory under CP
- `#474` [MERGED] **cochange_decoupling_score=0.2469** | fanout=3 | core=4 | fix: resolve ROCm blockers on newer Ray, SGLang, and transformers
- `#507` [MERGED] **cochange_decoupling_score=0.2143** | fanout=2 | core=6 | perf(kimi-k3): optimize LoRA and fused training operators
