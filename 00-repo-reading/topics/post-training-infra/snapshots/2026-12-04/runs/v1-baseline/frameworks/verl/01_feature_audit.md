> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 1 特征工程审计报告：`verl` (`verl-project/verl`)

- **总 PR 数**: 5985 | **含核心代码非噪音 PR**: 4009 (67.0%)
- **Core Maintainer 识别数**: 135 人 | **Review 覆盖率**: 80.1%
- **含新建核心文件 PR 数**: 302 | **平均 Rename 追踪后文件存活率**: 59.5%

## 1. 噪音与结构标记分布

- `is_bot`: 175
- `is_docs_only`: 616
- `is_tests_only`: 72
- `is_ci_only`: 511
- `is_deps_only`: 165
- `is_cosmetic_chore`: 531
- `is_rfc_explicit`: 93
- `linked_issue_competition_size >= 2`: 466
- `is_revert / is_deprecation_or_removal`: 47 / 154

## 2. 核心数值特征分布

| 特征 | 非零数 (%) | P50 | P90 | P99 | Max |
| :--- | --: | --: | --: | --: | --: |
| `core_files_count` | 4222/5985 (70.5%) | 1.00 | 8.00 | 32.00 | 306.00 |
| `cross_module_fanout` | 4222/5985 (70.5%) | 1.00 | 3.00 | 5.00 | 11.00 |
| `new_core_files_count` | 702/5985 (11.7%) | 0.00 | 1.00 | 8.00 | 208.00 |
| `log_churn` | 5931/5985 (99.1%) | 4.20 | 6.88 | 8.89 | 13.99 |
| `downstream_touch_count_90d` | 2114/5985 (35.3%) | 0.00 | 42.00 | 170.00 | 388.00 |
| `downstream_touch_count_total` | 2196/5985 (36.7%) | 0.00 | 107.00 | 486.00 | 1191.00 |
| `in_degree_citations` | 1335/5985 (22.3%) | 0.00 | 1.00 | 4.00 | 21.00 |
| `review_threads_count` | 3131/5985 (52.3%) | 1.00 | 4.00 | 17.00 | 64.00 |
| `comments_count` | 3736/5985 (62.4%) | 1.00 | 4.00 | 13.00 | 46.00 |
| `cochange_decoupling_score` | 419/5985 (7.0%) | 0.00 | 0.00 | 0.18 | 0.67 |

## 3. 极值样本抽检（验证特征没有算歪）

### Top 8 · 跨模块扇出 (`cross_module_fanout`)
- `#8978` [MERGED] **cross_module_fanout=11** | fanout=11 | core=306 | [BREAKING][worker, rollout, trainer, training_utils, tool, reward] refactor: reorganize pa
- `#2970` [CLOSED] **cross_module_fanout=9** | fanout=9 | core=78 | [WIP][sglang] feat: add native sgl server
- `#3091` [CLOSED] **cross_module_fanout=9** | fanout=9 | core=42 | [sglang] fix: remove unused padding in SGLang rollout
- `#5547` [CLOSED] **cross_module_fanout=8** | fanout=8 | core=147 | Wanjuan
- `#7840` [OPEN] **cross_module_fanout=8** | fanout=8 | core=129 | [BREAKING] [single_controller] feat: add backend-neutral Runtime with Ray and Monarch
- `#7716` [CLOSED] **cross_module_fanout=8** | fanout=8 | core=29 | Grrm port v0.7.1
- `#3389` [OPEN] **cross_module_fanout=7** | fanout=7 | core=102 | [worker, example] feat: add DeepSpeed engine and SFT example
- `#6797` [CLOSED] **cross_module_fanout=7** | fanout=7 | core=91 | Ifgym multiturn rl

### Top 8 · 后续引用引力 (`in_degree_citations`)
- `#7519` [CLOSED] **in_degree_citations=21** | fanout=4 | core=21 | [megatron, rollout] feat: MXFP8 training and SGLang/vLLM rollout
- `#8203` [MERGED] **in_degree_citations=12** | fanout=1 | core=18 | [BREAKING][trainer, cfg] feat: stream V1 rollout dispatch through a dataloader actor with 
- `#7971` [MERGED] **in_degree_citations=11** | fanout=4 | core=23 | [megatron, vllm, env] feat: add native NVFP4 training and rollout with live refit
- `#8010` [MERGED] **in_degree_citations=11** | fanout=4 | core=21 | [rollout, vllm, algo, fsdp, trainer, doc] feat: score centering for bypass-mode REINFORCE
- `#8026` [MERGED] **in_degree_citations=11** | fanout=3 | core=10 | [fsdp, trainer, cfg, doc, tests] feat: batch-invariant actor forward and sampler log-prob 
- `#8127` [MERGED] **in_degree_citations=11** | fanout=3 | core=5 | [megatron] feat: MXFP8 training recipe and end-to-end example
- `#8287` [MERGED] **in_degree_citations=10** | fanout=4 | core=33 | [BREAKING][megatron, vllm, sglang, rollout, doc] refactor: unify QAT and low-precision rol
- `#5599` [MERGED] **in_degree_citations=10** | fanout=3 | core=6 | [megatron] fix: Qwen3.5 LoRA & MTP support (with Megatron-Bridge)

### Top 8 · 下游增量修改热度 (`downstream_touch_count_total`)
- `#136` [MERGED] **downstream_touch_count_total=1191** | fanout=3 | core=14 | [BREAKING][misc] feat: change micro_batch_size to micro_batch_size_per_gpu
- `#3530` [MERGED] **downstream_touch_count_total=910** | fanout=4 | core=13 | [2/N][rollout] feat: support vllm/sglang DP+EP in server mode
- `#45` [MERGED] **downstream_touch_count_total=844** | fanout=2 | core=23 | [BREAKING][core] move single_controller into verl directory
- `#49` [MERGED] **downstream_touch_count_total=843** | fanout=2 | core=12 | [sft] feat: fix sft dataset with latest preprocess code
- `#724` [MERGED] **downstream_touch_count_total=842** | fanout=3 | core=8 | [Feat] add max_ckpt_to_keep for old ckpt removal
- `#1100` [MERGED] **downstream_touch_count_total=822** | fanout=3 | core=9 | Move entropy to comput log probs to reduce peak memory when calculating entropy.
- `#222` [MERGED] **downstream_touch_count_total=813** | fanout=3 | core=7 | [ckpt] feat: integrate checkpoint resume in RL ray trainer
- `#1464` [MERGED] **downstream_touch_count_total=804** | fanout=3 | core=15 | [rollout] fix: Make `free_cache_engine` option workable in latest vLLM/SGLang

### Top 8 · 评审讨论线程 (`review_threads_count`)
- `#7483` [OPEN] **review_threads_count=64** | fanout=4 | core=39 | [vllm,sglang] feat: Support LoRA for DeepSeek V4 & DeepSeek V4.1 & GLM5.3 Flash
- `#2988` [OPEN] **review_threads_count=47** | fanout=2 | core=11 | [trainer] feat: Upstream Dynamic Sampling
- `#4063` [MERGED] **review_threads_count=39** | fanout=4 | core=18 | [megatron] feat: Integrate Megatron-Bridge and support LoRA/PEFT
- `#8805` [OPEN] **review_threads_count=36** | fanout=4 | core=18 | [fsdp, ckpt, worker] feat: phase 1 resident multi-LoRA adapters on one base model
- `#490` [MERGED] **review_threads_count=36** | fanout=5 | core=12 | [rollout] feat: add SGLang as rollout engine to verl
- `#3975` [MERGED] **review_threads_count=36** | fanout=2 | core=2 | [trainer, vllm, megatron, recipe] feat: one/two step off async on-policy distillation reci
- `#917` [CLOSED] **review_threads_count=34** | fanout=4 | core=15 | [WIP] SGLang rollout multiturn support 
- `#4897` [CLOSED] **review_threads_count=32** | fanout=3 | core=32 | [fsdp,vllm,trainer,algo] feat: On-Policy Distillation

### Top 8 · 模块共变打破重构 (`cochange_decoupling_score`)
- `#38` [MERGED] **cochange_decoupling_score=0.6667** | fanout=3 | core=3 | [ci] feat: add more CI workflow
- `#1464` [MERGED] **cochange_decoupling_score=0.6** | fanout=3 | core=15 | [rollout] fix: Make `free_cache_engine` option workable in latest vLLM/SGLang
- `#1948` [MERGED] **cochange_decoupling_score=0.4804** | fanout=2 | core=6 | [tool] feat: Add Search Tool implemented with MCP
- `#52` [MERGED] **cochange_decoupling_score=0.4444** | fanout=3 | core=34 | [BREAKING][refact]: move actor/critic/hybrid_engine/reward_model/rollout/workers out of pp
- `#4296` [MERGED] **cochange_decoupling_score=0.4286** | fanout=2 | core=2 | [misc] fix: support nested datastructure in dataproto to convert to tensordict
- `#2463` [MERGED] **cochange_decoupling_score=0.4246** | fanout=2 | core=8 | [rollout] feat: add ReactAgentLoop based on LangGraph
- `#2381` [MERGED] **cochange_decoupling_score=0.4242** | fanout=2 | core=4 | [data] refactor: move sampler api to experimental
- `#2036` [MERGED] **cochange_decoupling_score=0.4111** | fanout=2 | core=2 | [ci] fix: add tests for vllm
