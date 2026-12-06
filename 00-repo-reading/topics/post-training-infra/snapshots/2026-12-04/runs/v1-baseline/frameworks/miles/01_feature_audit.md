> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 1 特征工程审计报告：`miles` (`radixark/miles`)

- **总 PR 数**: 4783 | **含核心代码非噪音 PR**: 3306 (69.1%)
- **Core Maintainer 识别数**: 23 人 | **Review 覆盖率**: 84.2%
- **含新建核心文件 PR 数**: 599 | **平均 Rename 追踪后文件存活率**: 92.9%

## 1. 噪音与结构标记分布

- `is_bot`: 4
- `is_docs_only`: 198
- `is_tests_only`: 321
- `is_ci_only`: 212
- `is_deps_only`: 8
- `is_cosmetic_chore`: 52
- `is_rfc_explicit`: 23
- `linked_issue_competition_size >= 2`: 892
- `is_revert / is_deprecation_or_removal`: 14 / 71

## 2. 核心数值特征分布

| 特征 | 非零数 (%) | P50 | P90 | P99 | Max |
| :--- | --: | --: | --: | --: | --: |
| `core_files_count` | 3334/4783 (69.7%) | 1.00 | 9.00 | 53.00 | 250.00 |
| `cross_module_fanout` | 3334/4783 (69.7%) | 1.00 | 3.00 | 5.00 | 9.00 |
| `new_core_files_count` | 856/4783 (17.9%) | 0.00 | 1.00 | 18.00 | 174.00 |
| `log_churn` | 4748/4783 (99.3%) | 4.94 | 7.24 | 9.70 | 12.85 |
| `downstream_touch_count_90d` | 1896/4783 (39.6%) | 0.00 | 54.00 | 228.00 | 717.00 |
| `downstream_touch_count_total` | 1931/4783 (40.4%) | 0.00 | 87.00 | 426.00 | 958.00 |
| `in_degree_citations` | 1062/4783 (22.2%) | 0.00 | 1.00 | 5.00 | 13.00 |
| `review_threads_count` | 1790/4783 (37.4%) | 0.00 | 4.00 | 12.00 | 273.00 |
| `comments_count` | 2298/4783 (48.0%) | 0.00 | 3.00 | 17.00 | 286.00 |
| `cochange_decoupling_score` | 179/4783 (3.7%) | 0.00 | 0.00 | 0.13 | 0.56 |

## 3. 极值样本抽检（验证特征没有算歪）

### Top 8 · 跨模块扇出 (`cross_module_fanout`)
- `#4327` [CLOSED] **cross_module_fanout=9** | fanout=9 | core=250 | [DO NOT MERGE] CI 5c
- `#3739` [CLOSED] **cross_module_fanout=9** | fanout=9 | core=247 | [DO NOT MERGE] CI 5
- `#4254` [CLOSED] **cross_module_fanout=8** | fanout=8 | core=158 | Review Deliver5 chunk-06 for regressions
- `#4284` [CLOSED] **cross_module_fanout=8** | fanout=8 | core=158 | Review Deliver5 chunk-06 for regressions
- `#3497` [MERGED] **cross_module_fanout=8** | fanout=8 | core=120 | Enforce explicit exemptions for dynamic configuration attribute access
- `#3577` [CLOSED] **cross_module_fanout=7** | fanout=7 | core=169 | Add an e2e scenario that scales the trainer's DP cells up and down under a live run
- `#3040` [CLOSED] **cross_module_fanout=6** | fanout=6 | core=198 | Build the shared event loop once
- `#2880` [CLOSED] **cross_module_fanout=6** | fanout=6 | core=195 | CI: deliver-2 acceptance round 2 (2026-09-02)

### Top 8 · 后续引用引力 (`in_degree_citations`)
- `#1059` [OPEN] **in_degree_citations=13** | fanout=4 | core=22 | [feat] Add Qwen3 MoE true-on-policy parity
- `#4213` [MERGED] **in_degree_citations=13** | fanout=4 | core=15 | Run the torchtitan trainer on TPU (torch_tpu)
- `#3321` [MERGED] **in_degree_citations=13** | fanout=2 | core=3 | Bump sglang to v0.5.20
- `#1153` [CLOSED] **in_degree_citations=13** | fanout=1 | core=1 | rocm: fix hipBLASLt BGRADB wgrad failure on gfx950
- `#2273` [CLOSED] **in_degree_citations=12** | fanout=4 | core=53 | [multi-lora] 1/n operation backend: explicit training with Tinker compatibility
- `#1825` [MERGED] **in_degree_citations=12** | fanout=3 | core=12 | Kimi-K3 full-model and LoRA RL support
- `#4491` [MERGED] **in_degree_citations=9** | fanout=2 | core=5 | [rollout] Let a sample lower its own response budget via Sample.max_response_len
- `#4492` [MERGED] **in_degree_citations=9** | fanout=1 | core=3 | Add --rollout-data-yaml-config: a validated list of training datasets to mix

### Top 8 · 下游增量修改热度 (`downstream_touch_count_total`)
- `#401` [MERGED] **downstream_touch_count_total=958** | fanout=5 | core=20 | update code
- `#77` [MERGED] **downstream_touch_count_total=934** | fanout=3 | core=6 | Split offload to train and rollout
- `#184` [MERGED] **downstream_touch_count_total=859** | fanout=4 | core=28 | Tiny change printing to logging
- `#1735` [MERGED] **downstream_touch_count_total=798** | fanout=3 | core=12 | [PPO] Share Actor/Critic GPUs
- `#411` [MERGED] **downstream_touch_count_total=716** | fanout=3 | core=10 | update code
- `#351` [MERGED] **downstream_touch_count_total=715** | fanout=4 | core=10 | Revert "Add LoRA for FSDP backend. (#307)" [will merge on later]
- `#370` [MERGED] **downstream_touch_count_total=693** | fanout=4 | core=10 | Revert "[Feat] Lora FSDP RL training - #326 and add CI/CD tests (#351)"
- `#1843` [MERGED] **downstream_touch_count_total=690** | fanout=4 | core=17 | Wire up InferenceController and RolloutExecutor and make the controller API async

### Top 8 · 评审讨论线程 (`review_threads_count`)
- `#2273` [CLOSED] **review_threads_count=273** | fanout=4 | core=53 | [multi-lora] 1/n operation backend: explicit training with Tinker compatibility
- `#2137` [CLOSED] **review_threads_count=55** | fanout=4 | core=35 | [multi-lora] change multi-LoRA training backend design 
- `#517` [MERGED] **review_threads_count=55** | fanout=1 | core=1 | docs: add Miles server arguments
- `#4625` [MERGED] **review_threads_count=39** | fanout=4 | core=16 | Add Tinker external weights downloads, checkpoint TTLs and deletes
- `#1794` [MERGED] **review_threads_count=39** | fanout=2 | core=3 | feat(multi-lora): enable and validate MoE expert adapters
- `#409` [MERGED] **review_threads_count=29** | fanout=4 | core=15 | [feat] miles lora megatron backend
- `#4550` [MERGED] **review_threads_count=27** | fanout=4 | core=25 | [1/3] Add a plugin interface that lets packages watch a training run
- `#1313` [MERGED] **review_threads_count=22** | fanout=3 | core=10 | RDT weight sync: GPU->GPU zero copy transfer through SGLang Ray actor backend

### Top 8 · 模块共变打破重构 (`cochange_decoupling_score`)
- `#804` [MERGED] **cochange_decoupling_score=0.564** | fanout=2 | core=2 | Add pin_rollout_manager_to_head for rollout manager
- `#842` [MERGED] **cochange_decoupling_score=0.5589** | fanout=2 | core=2 | Extract compute_ray_pin_head_options to allow pinning other things
- `#4317` [MERGED] **cochange_decoupling_score=0.5333** | fanout=2 | core=2 | router: move the router launch command behind a RouterBackend
- `#4527` [MERGED] **cochange_decoupling_score=0.5333** | fanout=2 | core=2 | router: delegate worker environment to RouterBackend
- `#260` [MERGED] **cochange_decoupling_score=0.3846** | fanout=2 | core=2 | add background health check to miles native router
- `#385` [MERGED] **cochange_decoupling_score=0.3742** | fanout=4 | core=7 | update code
- `#507` [MERGED] **cochange_decoupling_score=0.3472** | fanout=4 | core=27 | Revert "Enable experimental rollout flag for CI tests"
- `#750` [MERGED] **cochange_decoupling_score=0.3407** | fanout=3 | core=5 | Add environment report collection for training runs
