> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 1 特征工程审计报告：`skyrl` (`skyrl-project/SkyRL`)

- **总 PR 数**: 2364 | **含核心代码非噪音 PR**: 1843 (78.0%)
- **Core Maintainer 识别数**: 22 人 | **Review 覆盖率**: 87.1%
- **含新建核心文件 PR 数**: 339 | **平均 Rename 追踪后文件存活率**: 60.3%

## 1. 噪音与结构标记分布

- `is_bot`: 3
- `is_docs_only`: 133
- `is_tests_only`: 85
- `is_ci_only`: 92
- `is_deps_only`: 44
- `is_cosmetic_chore`: 39
- `is_rfc_explicit`: 23
- `linked_issue_competition_size >= 2`: 110
- `is_revert / is_deprecation_or_removal`: 15 / 61

## 2. 核心数值特征分布

| 特征 | 非零数 (%) | P50 | P90 | P99 | Max |
| :--- | --: | --: | --: | --: | --: |
| `core_files_count` | 1887/2364 (79.8%) | 2.00 | 11.00 | 85.00 | 296.00 |
| `cross_module_fanout` | 1887/2364 (79.8%) | 1.00 | 2.00 | 5.00 | 13.00 |
| `new_core_files_count` | 558/2364 (23.6%) | 0.00 | 2.00 | 20.00 | 296.00 |
| `log_churn` | 2352/2364 (99.5%) | 5.02 | 7.49 | 10.01 | 15.71 |
| `downstream_touch_count_90d` | 806/2364 (34.1%) | 0.00 | 19.00 | 107.00 | 370.00 |
| `downstream_touch_count_total` | 1072/2364 (45.3%) | 0.00 | 35.00 | 232.00 | 503.00 |
| `in_degree_citations` | 530/2364 (22.4%) | 0.00 | 1.00 | 5.00 | 25.00 |
| `review_threads_count` | 1751/2364 (74.1%) | 2.00 | 9.00 | 26.00 | 85.00 |
| `comments_count` | 1198/2364 (50.7%) | 1.00 | 2.00 | 7.00 | 18.00 |
| `cochange_decoupling_score` | 161/2364 (6.8%) | 0.00 | 0.00 | 0.20 | 0.39 |

## 3. 极值样本抽检（验证特征没有算歪）

### Top 8 · 跨模块扇出 (`cross_module_fanout`)
- `#304` [CLOSED] **cross_module_fanout=13** | fanout=13 | core=188 | Improved max generation length for trajectories
- `#347` [CLOSED] **cross_module_fanout=12** | fanout=12 | core=193 | Added conversion pipeline of FSDP2 model checkpoint shards to Huggingface .safetensors
- `#1140` [MERGED] **cross_module_fanout=11** | fanout=11 | core=296 | [3/N] Add back skyrl-train and skyrl-tx code
- `#1139` [MERGED] **cross_module_fanout=11** | fanout=11 | core=164 | [2/N] Add back skyrl code to top level and delete skyrl-train and skyrl-tx to get git hist
- `#414` [OPEN] **cross_module_fanout=10** | fanout=10 | core=198 | Liheng sandboxes
- `#655` [CLOSED] **cross_module_fanout=10** | fanout=10 | core=183 | Added overlong filtering for tbench generator
- `#1134` [MERGED] **cross_module_fanout=9** | fanout=9 | core=271 | 2/n the great renaming
- `#1137` [MERGED] **cross_module_fanout=9** | fanout=9 | core=124 | copy back skyrl code to top level and delete skyrl-train and skyrl-tx

### Top 8 · 后续引用引力 (`in_degree_citations`)
- `#1911` [CLOSED] **in_degree_citations=25** | fanout=1 | core=1 | refactor(inference): extract reusable RemoteInferenceGenerator
- `#1912` [CLOSED] **in_degree_citations=23** | fanout=2 | core=5 | refactor(generators): assemble routed-expert traces incrementally
- `#2642` [OPEN] **in_degree_citations=20** | fanout=3 | core=33 | [DO NOT MERGE] DeepSeek-V4.1-Flash long-horizon LoRA RL on plain SkyRL (no Modal)
- `#2078` [CLOSED] **in_degree_citations=17** | fanout=3 | core=12 | perf(r3): collate routes through a container-aware pool, and refuse replay under VPP
- `#2079` [CLOSED] **in_degree_citations=15** | fanout=3 | core=14 | refactor(wire): generic packed-ndarray codec and an N-field response-body splice
- `#2080` [CLOSED] **in_degree_citations=13** | fanout=4 | core=21 | perf(r3): route rollout experts to the trainer packed with cu_seqlens
- `#2341` [OPEN] **in_degree_citations=13** | fanout=3 | core=13 | [sft] Enable GLM-5.3-Flash full fine-tuning in SFT (Megatron)
- `#2547` [OPEN] **in_degree_citations=11** | fanout=2 | core=23 | [megatron] DeepSeek-V4.1-Flash (text only): Megatron + vLLM training support

### Top 8 · 下游增量修改热度 (`downstream_touch_count_total`)
- `#1276` [MERGED] **downstream_touch_count_total=503** | fanout=3 | core=13 | [train] Make env vars file common
- `#1296` [MERGED] **downstream_touch_count_total=405** | fanout=3 | core=10 | [BREAKING][skyrl-train] Implement loss reduction via advantage normalization and fix `toke
- `#1300` [MERGED] **downstream_touch_count_total=396** | fanout=2 | core=10 | [vllm] enable mp distributed executor backend (no multi-node engines)
- `#1140` [MERGED] **downstream_touch_count_total=385** | fanout=11 | core=296 | [3/N] Add back skyrl-train and skyrl-tx code
- `#27` [MERGED] **downstream_touch_count_total=383** | fanout=5 | core=91 | SkyRL-Train + SkyGym code
- `#1579` [MERGED] **downstream_touch_count_total=356** | fanout=3 | core=11 | [feat] Multi-LoRA serving for RemoteInferenceClient
- `#1271` [MERGED] **downstream_touch_count_total=354** | fanout=1 | core=9 | [train][1/N] Native Weight Sync API: NCCL
- `#1750` [MERGED] **downstream_touch_count_total=333** | fanout=2 | core=12 | feat(profiler): drive torch.profiler around the training loop

### Top 8 · 评审讨论线程 (`review_threads_count`)
- `#178` [MERGED] **review_threads_count=85** | fanout=2 | core=4 | [SkyRLGymGenerator] Add genreator.chat_template and change Qwen3 default behavior to accum
- `#332` [CLOSED] **review_threads_count=56** | fanout=4 | core=17 | [trainer] Changed logging inside of skyrl_train folder from print() statement to use logge
- `#160` [OPEN] **review_threads_count=51** | fanout=2 | core=5 | Reasoning gym integration
- `#171` [MERGED] **review_threads_count=48** | fanout=2 | core=4 | [Feature] Eval Only Entry Point
- `#130` [MERGED] **review_threads_count=44** | fanout=3 | core=13 | [trainer/algorithm] Implement DAPO and Polaris style dynamic sampling + add DAPO docs + ex
- `#170` [OPEN] **review_threads_count=44** | fanout=1 | core=6 | feat: dynamic bsz
- `#2256` [MERGED] **review_threads_count=42** | fanout=2 | core=11 | feat(opd): On-Policy Distillation Entrypoint
- `#1187` [MERGED] **review_threads_count=40** | fanout=3 | core=28 | [train] Pythonic Configs 2/N: Switch to new dataclasses in entrypoint scripts; Change inst

### Top 8 · 模块共变打破重构 (`cochange_decoupling_score`)
- `#1945` [MERGED] **cochange_decoupling_score=0.3943** | fanout=2 | core=9 | [tinker] Return prompt and top-k prompt logprobs from sample requests
- `#849` [MERGED] **cochange_decoupling_score=0.3699** | fanout=2 | core=30 | [skyrl-train] Refactor TIS to use more comprehensive off policy correction config
- `#212` [MERGED] **cochange_decoupling_score=0.3523** | fanout=2 | core=5 | Fix `torch.autocast` incompatibility with DeepSpeed
- `#1001` [MERGED] **cochange_decoupling_score=0.3357** | fanout=4 | core=36 | [train] Pythonic Configs 1/N - Introduce configuration dataclasses for the current YAML an
- `#222` [MERGED] **cochange_decoupling_score=0.3143** | fanout=2 | core=11 | [Examples] Add an example for training on SWEBench task with Mini-SWE-Agent 
- `#1000` [MERGED] **cochange_decoupling_score=0.2955** | fanout=2 | core=3 | [skyrl-train] Add example for 235B LoRA training with Megatron on 4 H100 nodes
- `#178` [MERGED] **cochange_decoupling_score=0.2839** | fanout=2 | core=4 | [SkyRLGymGenerator] Add genreator.chat_template and change Qwen3 default behavior to accum
- `#1074` [MERGED] **cochange_decoupling_score=0.2778** | fanout=2 | core=3 | [Harbor] Add rate limit for trials/sec and max concurrency
