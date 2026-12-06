> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 1 特征工程审计报告：`slime` (`THUDM/slime`)

- **总 PR 数**: 2031 | **含核心代码非噪音 PR**: 1377 (67.8%)
- **Core Maintainer 识别数**: 30 人 | **Review 覆盖率**: 15.2%
- **含新建核心文件 PR 数**: 133 | **平均 Rename 追踪后文件存活率**: 65.0%

## 1. 噪音与结构标记分布

- `is_bot`: 1
- `is_docs_only`: 142
- `is_tests_only`: 30
- `is_ci_only`: 130
- `is_deps_only`: 5
- `is_cosmetic_chore`: 69
- `is_rfc_explicit`: 2
- `linked_issue_competition_size >= 2`: 52
- `is_revert / is_deprecation_or_removal`: 25 / 52

## 2. 核心数值特征分布

| 特征 | 非零数 (%) | P50 | P90 | P99 | Max |
| :--- | --: | --: | --: | --: | --: |
| `core_files_count` | 1422/2031 (70.0%) | 1.00 | 5.00 | 20.00 | 67.00 |
| `cross_module_fanout` | 1422/2031 (70.0%) | 1.00 | 3.00 | 4.00 | 7.00 |
| `new_core_files_count` | 201/2031 (9.9%) | 0.00 | 0.00 | 5.00 | 13.00 |
| `log_churn` | 2017/2031 (99.3%) | 3.91 | 6.53 | 8.60 | 10.19 |
| `downstream_touch_count_90d` | 893/2031 (44.0%) | 0.00 | 70.00 | 201.00 | 362.00 |
| `downstream_touch_count_total` | 915/2031 (45.1%) | 0.00 | 148.00 | 508.00 | 767.00 |
| `in_degree_citations` | 129/2031 (6.4%) | 0.00 | 0.00 | 2.00 | 4.00 |
| `review_threads_count` | 143/2031 (7.0%) | 0.00 | 0.00 | 7.00 | 49.00 |
| `comments_count` | 389/2031 (19.2%) | 0.00 | 1.00 | 7.00 | 18.00 |
| `cochange_decoupling_score` | 139/2031 (6.8%) | 0.00 | 0.00 | 0.13 | 0.55 |

## 3. 极值样本抽检（验证特征没有算歪）

### Top 8 · 跨模块扇出 (`cross_module_fanout`)
- `#2474` [MERGED] **cross_module_fanout=7** | fanout=7 | core=29 | Support fully async coding-agent RL with 128k Qwen contexts
- `#2427` [MERGED] **cross_module_fanout=6** | fanout=6 | core=29 | Support straw checkpoint rollback and indexed rollout archives
- `#2432` [MERGED] **cross_module_fanout=6** | fanout=6 | core=13 | Remove obsolete Straw queue limits
- `#1607` [CLOSED] **cross_module_fanout=5** | fanout=5 | core=67 | refactor: reorganize slime/utils into subpackages
- `#209` [CLOSED] **cross_module_fanout=5** | fanout=5 | core=34 | yaml
- `#2410` [MERGED] **cross_module_fanout=5** | fanout=5 | core=28 | Support distributed fully async rollout and add straw to slime
- `#2444` [MERGED] **cross_module_fanout=5** | fanout=5 | core=26 | Support manual Megatron restarts with retained serving
- `#2298` [MERGED] **cross_module_fanout=5** | fanout=5 | core=24 | [NFC] Add observability subfolder

### Top 8 · 后续引用引力 (`in_degree_citations`)
- `#1806` [MERGED] **in_degree_citations=4** | fanout=2 | core=9 | [1/n] Disaggregated rollout: delta weight sync (disk + NCCL transports)
- `#1856` [MERGED] **in_degree_citations=4** | fanout=3 | core=9 | refactor/ppo
- `#2089` [MERGED] **in_degree_citations=3** | fanout=3 | core=11 | [2/n] Disaggregated rollout: disk-level delta weight sync
- `#2204` [OPEN] **in_degree_citations=3** | fanout=2 | core=3 | fix: normalize rewards by explicit sample groups
- `#2363` [OPEN] **in_degree_citations=3** | fanout=2 | core=3 | [Performance] Offload multimodal rollout preprocessing from the asyncio event loop
- `#1866` [MERGED] **in_degree_citations=3** | fanout=2 | core=2 | Rename critic config to megatron config
- `#2444` [MERGED] **in_degree_citations=2** | fanout=5 | core=26 | Support manual Megatron restarts with retained serving
- `#1513` [MERGED] **in_degree_citations=2** | fanout=3 | core=9 | sync internal features

### Top 8 · 下游增量修改热度 (`downstream_touch_count_total`)
- `#234` [MERGED] **downstream_touch_count_total=767** | fanout=4 | core=8 | [refactor] refactor tis implementation
- `#405` [MERGED] **downstream_touch_count_total=689** | fanout=3 | core=8 | [feat] support fault tolerant for rollout engines
- `#335` [MERGED] **downstream_touch_count_total=679** | fanout=3 | core=7 |  Add basic VLM data pipeline
- `#342` [MERGED] **downstream_touch_count_total=653** | fanout=3 | core=9 | [feat] init support for PPO
- `#715` [MERGED] **downstream_touch_count_total=650** | fanout=4 | core=11 | Support rollout routing replay
- `#145` [MERGED] **downstream_touch_count_total=625** | fanout=3 | core=7 | [memory] support offload with pytorch_malloc
- `#126` [MERGED] **downstream_touch_count_total=595** | fanout=2 | core=5 | unify log_prob_data_iterator and train_data_iterator for better performance
- `#655` [MERGED] **downstream_touch_count_total=587** | fanout=3 | core=8 | [docker] fix mtp-rl training and upgrade to sglang 0.5.4.post1

### Top 8 · 评审讨论线程 (`review_threads_count`)
- `#2005` [MERGED] **review_threads_count=28** | fanout=1 | core=10 | [coding-agent-rl] Refactor coding-agent RL: turn-node TrajectoryManager + pluggable harnes
- `#1856` [MERGED] **review_threads_count=15** | fanout=3 | core=9 | refactor/ppo
- `#321` [MERGED] **review_threads_count=15** | fanout=1 | core=3 | [FSDP] Data Packing Implementation in FSDP backend
- `#406` [CLOSED] **review_threads_count=15** | fanout=1 | core=3 | [FSDP] [feature]Support save/load checkpointing
- `#2` [MERGED] **review_threads_count=11** | fanout=4 | core=10 | [rollout] feat: implement partial rollout feature on rollout engine side
- `#1311` [OPEN] **review_threads_count=11** | fanout=4 | core=6 | [2/2] add fault torlance
- `#673` [MERGED] **review_threads_count=9** | fanout=3 | core=5 | [on-policy distillation] support and related data handling
- `#999` [MERGED] **review_threads_count=9** | fanout=3 | core=5 | [Feature] Add off-policy sequence masking algorithm proposed in DeepSeek v3.2

### Top 8 · 模块共变打破重构 (`cochange_decoupling_score`)
- `#22` [MERGED] **cochange_decoupling_score=0.5502** | fanout=2 | core=2 | Fix: Correct two bugs in agent rollout process
- `#27` [MERGED] **cochange_decoupling_score=0.4162** | fanout=3 | core=7 | support sft
- `#18` [MERGED] **cochange_decoupling_score=0.4041** | fanout=3 | core=10 | [refactor] cleanup sglang_example.py
- `#25` [MERGED] **cochange_decoupling_score=0.3524** | fanout=2 | core=2 | extract compute_log_prob and add --disable-compute-advantages-and-ret…
- `#1608` [MERGED] **cochange_decoupling_score=0.3522** | fanout=2 | core=2 | fix: sync docs with current implementation
- `#66` [MERGED] **cochange_decoupling_score=0.3158** | fanout=2 | core=2 | Fix truncated ratio in agent training
- `#2` [MERGED] **cochange_decoupling_score=0.2622** | fanout=4 | core=10 | [rollout] feat: implement partial rollout feature on rollout engine side
- `#772` [MERGED] **cochange_decoupling_score=0.25** | fanout=2 | core=2 | Small cleanup router.py and fix of math_utils.py
