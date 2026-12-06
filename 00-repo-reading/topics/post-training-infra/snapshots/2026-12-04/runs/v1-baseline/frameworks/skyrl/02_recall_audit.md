> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 2 多路召回审计报告：`skyrl` (`skyrl-project/SkyRL`)

- **总 PR**: 2364 | **核心非噪音池**: 1843
- **总召回 PR**: **899** (38.0% of all, 48.8% of core)
- **多路命中 (≥2 channels)**: 335 (37.3%)
- **架构墓地分流 (`02_graveyard.jsonl`)**: 113 条
- **动态阈值**: `ds_thresh=8.0`, `eng_thresh=25.0`

## 1. 各通道召回量分布

| 召回通道 | 命中数 | 占召回池比例 |
| :--- | --: | --: |
| `R1_rfc_and_competition` | 107 | 11.9% |
| `R2_survival_foundation` | 24 | 2.7% |
| `R3_structural_fanout` | 199 | 22.1% |
| `R4_core_consensus` | 389 | 43.3% |
| `R5_domain_probe` | 556 | 61.8% |
| `R6_cross_repo_pioneer` | 45 | 5.0% |

## 2. 【漏召回抽检】未被召回的高互动核心 PR Top 15

- `#890` [MERGED] eng=24 | core=5 | fanout=1 | [train][OpenAI] Make engine_init_kwargs.chat_template config apply to vllm /chat/completio
- `#2042` [MERGED] eng=24 | core=4 | fanout=1 | [deps][megatron] bump megatron-bridge to 0.7.0 and megatron-core to 0.20.0
- `#146` [MERGED] eng=24 | core=2 | fanout=1 | [GPU CI] Add new workflow for GSM8k e2e convergence test
- `#605` [CLOSED] eng=24 | core=2 | fanout=1 | Added Convert Deepspeed to Huggingface Safetensors script
- `#803` [MERGED] eng=24 | core=2 | fanout=1 | [agent] add YouCom search engine
- `#363` [MERGED] eng=24 | core=1 | fanout=1 | [megatron] Docs for Megatron
- `#2286` [OPEN] eng=23 | core=10 | fanout=2 | Add looped LoRA training and inference for Qwen3
- `#2469` [MERGED] eng=23 | core=7 | fanout=2 | [feat][lora] Size MoE expert LoRA slots at the expert adapter rank with `normalize_moe_lor
- `#2364` [MERGED] eng=23 | core=4 | fanout=2 | [metrics 1/5] Add scoped vLLM offload and latency window metrics
- `#2174` [MERGED] eng=23 | core=3 | fanout=1 | [eval] Consolidate Eval Functions for Step-Wise and Non-Step Wise
- `#2720` [MERGED] eng=23 | core=3 | fanout=1 | [inference] RemoteInferenceClient: hold and resume aborted requests, sleep with frozen req
- `#2750` [MERGED] eng=23 | core=3 | fanout=2 | [trainer] Opt-in token-balanced data-parallel split (trainer.balance_dp_tokens)
- `#120` [MERGED] eng=23 | core=2 | fanout=1 | [Trainer] GSPO support
- `#477` [MERGED] eng=23 | core=2 | fanout=1 | Fix GPU CI Test Failures: Migrating Tests, NCCL P2P Access Errors, and Test Fixture Issues
- `#1252` [MERGED] eng=23 | core=2 | fanout=2 | [tx] replace calls to jax.process_index() to resolve rank ordering issue with multi-host T

## 3. 【漏召回抽检】未被召回的大核心文件改动 PR Top 15

- `#1133` [MERGED] core=129 | fanout=2 | churn=17486+/0- | [migration] copy old docs, examples, integrations, scripts
- `#2631` [OPEN] core=25 | fanout=2 | churn=5749+/123- | [megatron] DeepSeek-V4.1-Flash: context parallelism (packed THD, contiguous layout) [stack
- `#2220` [OPEN] core=23 | fanout=2 | churn=7609+/53- | [Native LoRA 3/3] Integrate persistent GPU adapter transport
- `#2074` [CLOSED] core=18 | fanout=2 | churn=6024+/15- | [feat][SFT] Add native Fireworks training backend
- `#2156` [CLOSED] core=17 | fanout=1 | churn=2535+/231- | [megatron] GLM-5.3-Flash (glm5_next) support + 4-layer GPU CI entry
- `#38` [CLOSED] core=17 | fanout=2 | churn=543+/39- | [Docs] Add more detailed example for Text2SQL
- `#37` [MERGED] core=16 | fanout=1 | churn=372+/39- | [Docs] Add more examples to the docs
- `#2057` [OPEN] core=15 | fanout=2 | churn=3501+/697- | [feat][SFT] Add native Fireworks training backend
- `#2849` [MERGED] core=15 | fanout=2 | churn=439+/1298- | [dependencies] Bump megatron-bridge to 52eccef3 and megatron-core to 73c11cf6
- `#1473` [OPEN] core=15 | fanout=2 | churn=872+/74- | feat: native Atropos-SHM integration and modular ingestion layer
- `#161` [MERGED] core=15 | fanout=2 | churn=255+/164- | [FlashRL 2/N] Support list of weights during weight sync for colocated training
- `#1220` [MERGED] core=14 | fanout=2 | churn=126+/856- | [train] Remove deprecated SGLang backend from `skyrl/`
- `#2696` [MERGED] core=13 | fanout=2 | churn=2188+/2916- | [megatron] Build each rank's microbatch on the host and upload it in one copy
- `#1948` [OPEN] core=13 | fanout=2 | churn=4220+/16- | [WIP] Add Fireworks backend
- `#182` [CLOSED] core=13 | fanout=2 | churn=2242+/3- | New reward and evaluation clean
