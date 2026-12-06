> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 2 多路召回审计报告：`roll` (`alibaba/ROLL`)

- **总 PR**: 284 | **核心非噪音池**: 142
- **总召回 PR**: **66** (23.2% of all, 46.5% of core)
- **多路命中 (≥2 channels)**: 25 (37.9%)
- **架构墓地分流 (`02_graveyard.jsonl`)**: 5 条
- **动态阈值**: `ds_thresh=32.0`, `eng_thresh=4.0`

## 1. 各通道召回量分布

| 召回通道 | 命中数 | 占召回池比例 |
| :--- | --: | --: |
| `R1_rfc_and_competition` | 9 | 13.6% |
| `R2_survival_foundation` | 3 | 4.5% |
| `R3_structural_fanout` | 31 | 47.0% |
| `R4_core_consensus` | 28 | 42.4% |
| `R5_domain_probe` | 22 | 33.3% |
| `R6_cross_repo_pioneer` | 10 | 15.2% |

## 2. 【漏召回抽检】未被召回的高互动核心 PR Top 15

- `#81` [MERGED] eng=3 | core=4 | fanout=1 | (sync): add webshop env, env global limiter, etc.
- `#255` [MERGED] eng=3 | core=1 | fanout=1 | [fix] per-token loss calculation
- `#479` [MERGED] eng=3 | core=1 | fanout=1 | fix(scheduler): preserve multi_modal_data when building gen_batch in get_batch_opt_level_0
- `#44` [CLOSED] eng=2 | core=2 | fanout=1 | temporal reward filtering
- `#49` [MERGED] eng=2 | core=2 | fanout=2 | fix: avoid clear cache when adding requests to improve performance
- `#62` [MERGED] eng=2 | core=2 | fanout=1 | wrong sampling_params comparison
- `#476` [MERGED] eng=2 | core=2 | fanout=2 | fix(advantage): skip whitening for short responses
- `#531` [OPEN] eng=2 | core=2 | fanout=1 | fix(sglang): return log-probs before temperature scaling
- `#5` [MERGED] eng=2 | core=1 | fanout=1 | (fix): fix value pos.
- `#18` [MERGED] eng=2 | core=1 | fanout=1 | fix ray status query for multi-tenant case
- `#45` [MERGED] eng=2 | core=1 | fanout=1 | fix: correct synchronous execution method in Cluster class
- `#46` [MERGED] eng=2 | core=1 | fanout=1 | Fix: move time-related metric collection to right place
- `#189` [CLOSED] eng=2 | core=1 | fanout=1 | fix(vllm_strategy): llm.generate params 'prompt_token_ids' become part of 'prompts'
- `#269` [MERGED] eng=2 | core=1 | fanout=1 | the meta = tensors_meta[name] is redundant.
- `#278` [MERGED] eng=2 | core=1 | fanout=1 | fixed_llm_proxy_mode_rollout_pipeline

## 3. 【漏召回抽检】未被召回的大核心文件改动 PR Top 15

- `#81` [MERGED] core=4 | fanout=1 | churn=1710+/266- | (sync): add webshop env, env global limiter, etc.
- `#491` [CLOSED] core=3 | fanout=3 | churn=764+/43- | (feat): support OPSD
- `#497` [OPEN] core=3 | fanout=1 | churn=376+/1- | Fix Qwen3.5 hybrid attention and add torch GDN fallback
- `#543` [OPEN] core=3 | fanout=3 | churn=168+/0- | feat(worker): add GPU-local NUMA affinity for training workers
- `#517` [OPEN] core=3 | fanout=2 | churn=131+/0- | fix(rlvr): report response entropy per domain
- `#414` [OPEN] core=2 | fanout=2 | churn=1060+/10- | refactor: improve error handling with custom exceptions
- `#44` [CLOSED] core=2 | fanout=1 | churn=374+/0- | temporal reward filtering
- `#540` [OPEN] core=2 | fanout=2 | churn=129+/3- | fix(rollout): preserve sampled EOS when pad_token_id equals eos_token_id
- `#424` [MERGED] core=2 | fanout=2 | churn=68+/24- | Optimize ROCm for send_recv and model_update
- `#375` [OPEN] core=2 | fanout=1 | churn=85+/4- | fix: rename loop variable to avoid shadowing outer `data` in CriticWorker.train_step
- `#476` [MERGED] core=2 | fanout=2 | churn=65+/4- | fix(advantage): skip whitening for short responses
- `#437` [OPEN] core=2 | fanout=2 | churn=40+/13- | feat: support mm_token_type_ids and 3D RoPE alignment for Qwen2/3-VL …
- `#510` [OPEN] core=2 | fanout=2 | churn=34+/4- | fix(advantage): mask critic values before GAE
- `#422` [OPEN] core=2 | fanout=2 | churn=26+/5- | fix: resolve HCCL port conflict and LoRA weight update issues
- `#49` [MERGED] core=2 | fanout=2 | churn=9+/8- | fix: avoid clear cache when adding requests to improve performance
