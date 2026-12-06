> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 1 特征工程审计报告：`roll` (`alibaba/ROLL`)

- **总 PR 数**: 284 | **含核心代码非噪音 PR**: 142 (50.0%)
- **Core Maintainer 识别数**: 9 人 | **Review 覆盖率**: 8.8%
- **含新建核心文件 PR 数**: 14 | **平均 Rename 追踪后文件存活率**: 74.3%

## 1. 噪音与结构标记分布

- `is_bot`: 2
- `is_docs_only`: 96
- `is_tests_only`: 1
- `is_ci_only`: 11
- `is_deps_only`: 0
- `is_cosmetic_chore`: 24
- `is_rfc_explicit`: 5
- `linked_issue_competition_size >= 2`: 7
- `is_revert / is_deprecation_or_removal`: 1 / 5

## 2. 核心数值特征分布

| 特征 | 非零数 (%) | P50 | P90 | P99 | Max |
| :--- | --: | --: | --: | --: | --: |
| `core_files_count` | 154/284 (54.2%) | 1.00 | 7.00 | 155.00 | 230.00 |
| `cross_module_fanout` | 154/284 (54.2%) | 1.00 | 3.00 | 10.00 | 12.00 |
| `new_core_files_count` | 28/284 (9.9%) | 0.00 | 0.00 | 34.00 | 65.00 |
| `log_churn` | 279/284 (98.2%) | 4.19 | 7.69 | 10.50 | 11.57 |
| `downstream_touch_count_90d` | 65/284 (22.9%) | 0.00 | 4.00 | 18.00 | 22.00 |
| `downstream_touch_count_total` | 75/284 (26.4%) | 0.00 | 8.00 | 45.00 | 113.00 |
| `in_degree_citations` | 13/284 (4.6%) | 0.00 | 0.00 | 1.00 | 2.00 |
| `review_threads_count` | 23/284 (8.1%) | 0.00 | 0.00 | 4.00 | 27.00 |
| `comments_count` | 125/284 (44.0%) | 0.00 | 2.00 | 6.00 | 15.00 |
| `cochange_decoupling_score` | 10/284 (3.5%) | 0.00 | 0.00 | 0.32 | 0.42 |

## 3. 极值样本抽检（验证特征没有算歪）

### Top 8 · 跨模块扇出 (`cross_module_fanout`)
- `#202` [MERGED] **cross_module_fanout=12** | fanout=12 | core=126 | (feat): publish roll flash.
- `#338` [MERGED] **cross_module_fanout=11** | fanout=11 | core=230 | (feat): publish roll v0.2.0.
- `#341` [MERGED] **cross_module_fanout=11** | fanout=11 | core=230 | (chore): append commiter for v0.2.0.
- `#463` [MERGED] **cross_module_fanout=10** | fanout=10 | core=155 | (feat): publish v0.3.0.
- `#273` [CLOSED] **cross_module_fanout=10** | fanout=10 | core=101 | 添加训推修复功能（add feature train-infer-mismatch）
- `#504` [MERGED] **cross_module_fanout=9** | fanout=9 | core=184 | (feat): publish v0.4.0.
- `#68` [MERGED] **cross_module_fanout=8** | fanout=8 | core=115 | translate comment to English and add copyright signature
- `#70` [MERGED] **cross_module_fanout=8** | fanout=8 | core=115 | Revert "translate comment to English and add copyright signature"

### Top 8 · 后续引用引力 (`in_degree_citations`)
- `#273` [CLOSED] **in_degree_citations=2** | fanout=10 | core=101 | 添加训推修复功能（add feature train-infer-mismatch）
- `#524` [OPEN] **in_degree_citations=2** | fanout=4 | core=7 | fix: use device-neutral platform calls instead of torch.cuda
- `#526` [OPEN] **in_degree_citations=2** | fanout=3 | core=7 | feat(xpu): add Intel XPU platform support
- `#288` [CLOSED] **in_degree_citations=1** | fanout=3 | core=10 |  添加训推修复功能（add feature train-infer-mismatch），更完整，更全面
- `#527` [OPEN] **in_degree_citations=1** | fanout=4 | core=8 | fix(xpu): add explicit device placement for Ray workers and vLLM
- `#5` [MERGED] **in_degree_citations=1** | fanout=1 | core=1 | (fix): fix value pos.
- `#189` [CLOSED] **in_degree_citations=1** | fanout=1 | core=1 | fix(vllm_strategy): llm.generate params 'prompt_token_ids' become part of 'prompts'
- `#304` [MERGED] **in_degree_citations=1** | fanout=1 | core=1 | (fix): fix get_pad_mask for eos_token_id and pad_token_id.

### Top 8 · 下游增量修改热度 (`downstream_touch_count_total`)
- `#30` [MERGED] **downstream_touch_count_total=113** | fanout=5 | core=13 | (feat): update mcore 0.12
- `#338` [MERGED] **downstream_touch_count_total=53** | fanout=11 | core=230 | (feat): publish roll v0.2.0.
- `#341` [MERGED] **downstream_touch_count_total=53** | fanout=11 | core=230 | (chore): append commiter for v0.2.0.
- `#27` [MERGED] **downstream_touch_count_total=45** | fanout=2 | core=4 | (refactor): refactor io register.
- `#62` [MERGED] **downstream_touch_count_total=45** | fanout=1 | core=2 | wrong sampling_params comparison
- `#68` [MERGED] **downstream_touch_count_total=33** | fanout=8 | core=115 | translate comment to English and add copyright signature
- `#202` [MERGED] **downstream_touch_count_total=32** | fanout=12 | core=126 | (feat): publish roll flash.
- `#49` [MERGED] **downstream_touch_count_total=31** | fanout=2 | core=2 | fix: avoid clear cache when adding requests to improve performance

### Top 8 · 评审讨论线程 (`review_threads_count`)
- `#364` [MERGED] **review_threads_count=4** | fanout=2 | core=4 | feat: Add Reward Model Cluster for LLM-as-Judge in RLVR Pipeline  
- `#353` [MERGED] **review_threads_count=3** | fanout=1 | core=1 | feat: Add NPU support for fsdp2 and fix compatibility issues
- `#439` [OPEN] **review_threads_count=3** | fanout=1 | core=1 | fix: account for multi-turn chunks in agentic LR scheduler budget (#407)
- `#504` [MERGED] **review_threads_count=2** | fanout=9 | core=184 | (feat): publish v0.4.0.
- `#380` [OPEN] **review_threads_count=2** | fanout=5 | core=8 | feat: Add npu megatron support
- `#202` [MERGED] **review_threads_count=1** | fanout=12 | core=126 | (feat): publish roll flash.
- `#169` [CLOSED] **review_threads_count=1** | fanout=4 | core=6 | WIP: Megatron backend support in critic models
- `#27` [MERGED] **review_threads_count=1** | fanout=2 | core=4 | (refactor): refactor io register.

### Top 8 · 模块共变打破重构 (`cochange_decoupling_score`)
- `#135` [MERGED] **cochange_decoupling_score=0.4167** | fanout=2 | core=2 | Validate rollout_batch_size for trainer data parallelism compatibility
- `#356` [MERGED] **cochange_decoupling_score=0.3701** | fanout=2 | core=3 | (fix): fix train_infer_is_weight  KeyError for rlvr_vlm_pipeline and remove rlvr_math_vlm_
- `#126` [MERGED] **cochange_decoupling_score=0.3393** | fanout=2 | core=2 | multi dim numpy array support
- `#139` [MERGED] **cochange_decoupling_score=0.3242** | fanout=2 | core=2 | [Hardware] Provide dockerfile and Pre-built docker images for AMD GPUs
- `#333` [MERGED] **cochange_decoupling_score=0.2972** | fanout=3 | core=3 | feat: NPU `device_memory_used` fix
- `#349` [MERGED] **cochange_decoupling_score=0.2208** | fanout=2 | core=2 | fix: address resource leaks and code quality issues
- `#318` [MERGED] **cochange_decoupling_score=0.1806** | fanout=4 | core=6 | feat: Add DeepSpeed SFT support and quality-of-life improvements
- `#137` [MERGED] **cochange_decoupling_score=0.1628** | fanout=3 | core=15 | [Hardware]Add support of 0.5B, 7B and 30B models on AMD GPUs.
