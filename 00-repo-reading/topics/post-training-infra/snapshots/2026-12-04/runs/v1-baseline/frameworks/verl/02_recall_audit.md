> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 2 多路召回审计报告：`verl` (`verl-project/verl`)

- **总 PR**: 5985 | **核心非噪音池**: 4014
- **总召回 PR**: **1751** (29.3% of all, 43.6% of core)
- **多路命中 (≥2 channels)**: 752 (42.9%)
- **架构墓地分流 (`02_graveyard.jsonl`)**: 200 条
- **动态阈值**: `ds_thresh=35.0`, `eng_thresh=18.0`

## 1. 各通道召回量分布

| 召回通道 | 命中数 | 占召回池比例 |
| :--- | --: | --: |
| `R1_rfc_and_competition` | 426 | 24.3% |
| `R2_survival_foundation` | 30 | 1.7% |
| `R3_structural_fanout` | 781 | 44.6% |
| `R4_core_consensus` | 773 | 44.1% |
| `R5_domain_probe` | 751 | 42.9% |
| `R6_cross_repo_pioneer` | 58 | 3.3% |

## 2. 【漏召回抽检】未被召回的高互动核心 PR Top 15

- `#2533` [CLOSED] eng=17 | core=4 | fanout=2 | Debugging json
- `#5634` [OPEN] eng=17 | core=4 | fanout=1 | [schedule]Topology-Aware Scheduling Enhancement for NPU Placement Groups
- `#6334` [MERGED] eng=17 | core=3 | fanout=2 | [fsdp, ckpt] fix: drop tied target keys before HF save_pretrained
- `#480` [MERGED] eng=17 | core=2 | fanout=2 | [feat] add val_generations_to_log_to_swanlab
- `#979` [CLOSED] eng=17 | core=2 | fanout=1 | misc: update kl penaty names
- `#3700` [MERGED] eng=17 | core=2 | fanout=1 | [megatron, model] fix: VLMs using mbridge together with fused kernels
- `#4499` [CLOSED] eng=17 | core=2 | fanout=2 | update previous script on custom_rl folder
- `#8963` [MERGED] eng=17 | core=2 | fanout=1 | [fsdp, vllm] feat: Support deepseek v4 context parallel function with FSDPTurbo on NPU
- `#3332` [MERGED] eng=17 | core=1 | fanout=1 | [trainer] fix: Loss calculations for grad accumulation steps
- `#6659` [MERGED] eng=17 | core=1 | fanout=1 | [model] fix: fix vocab_weights device and shard handling for qwen3_vl.py
- `#6932` [MERGED] eng=17 | core=1 | fanout=1 | [rollout] fix: disable vLLM multimodal processor cache for vLLM < v0.22.0
- `#8542` [MERGED] eng=17 | core=1 | fanout=1 | [fully_async, ckpt, rollout] feat: decouple checkpoint publish and rollout commit
- `#5604` [MERGED] eng=16 | core=17 | fanout=2 | [BREAKING][trainer] feat: deprecate legacy engine fsdp and megatron workers
- `#2606` [MERGED] eng=16 | core=6 | fanout=2 | [fsdp] fix: use torch 2.7 state dict api for torch 2.6 to resolve OOM
- `#4335` [CLOSED] eng=16 | core=5 | fanout=2 | [rollout] chore: Add allowed_token_ids into config

## 3. 【漏召回抽检】未被召回的大核心文件改动 PR Top 15

- `#3782` [CLOSED] core=74 | fanout=2 | churn=12178+/71- | Alex/dev
- `#6162` [MERGED] core=48 | fanout=1 | churn=0+/12490- | [repo] refactor: move experimental/vla to standalone verl-vla repository
- `#6940` [OPEN] core=41 | fanout=1 | churn=3574+/7- | [rollout, vllm] feat: KV-cache-aware request load balancer
- `#5707` [MERGED] core=26 | fanout=1 | churn=0+/5672- | [megatron] fix: remove llama and qwen2 files
- `#45` [MERGED] core=23 | fanout=2 | churn=91+/91- | [BREAKING][core] move single_controller into verl directory
- `#5645` [MERGED] core=19 | fanout=1 | churn=1513+/820- | [algo] feat: SAC Performance Improvements for Pi0.5
- `#33` [MERGED] core=17 | fanout=2 | churn=3004+/10- | [rollout] feat: support vLLM v0.6.3 and fix hf rollout import issue
- `#5604` [MERGED] core=17 | fanout=2 | churn=68+/33- | [BREAKING][trainer] feat: deprecate legacy engine fsdp and megatron workers
- `#1190` [MERGED] core=15 | fanout=2 | churn=135+/35- | Log gpu mem refactor
- `#6907` [CLOSED] core=14 | fanout=1 | churn=4430+/0- | Add NPU Triton GDN kernels for Qwen3.5
- `#126` [CLOSED] core=14 | fanout=1 | churn=2967+/0- | vllm-npu-support
- `#2604` [CLOSED] core=14 | fanout=2 | churn=907+/179- | [cfg] feat: Add ActorConfig, MegatronActorConfig, and FSDPActorConfig and post_init checks
- `#6465` [CLOSED] core=14 | fanout=1 | churn=847+/0- | [reward] feat: add NP reasoning reward functions
- `#5986` [MERGED] core=14 | fanout=2 | churn=278+/87- | [perf] feat: simplify precision_debugger config behavior and docs
- `#8724` [CLOSED] core=13 | fanout=2 | churn=709+/186- | [WIP][trainer, cfg] feat: add step-selective training skips
