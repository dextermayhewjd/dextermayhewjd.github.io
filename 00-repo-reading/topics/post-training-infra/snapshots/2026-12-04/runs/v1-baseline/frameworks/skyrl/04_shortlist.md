> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 架构演进精读清单：`skyrl` (`skyrl-project/SkyRL`)

- **入选主线 PR 数**: 45（来自 2364 总 PR，压缩比 **52.5:1**）
- **覆盖时间段**: T1_early=7 | T2_mid=12 | T3_recent=26

## 一、主线架构演进 Top 清单（按 `arch_score` 排序）

| # | PR | 状态 | 日期 | 总分 | Impact/Surv/Cons/Diff | 命中概念 | 入选理由 | 标题 |
| --: | :--- | :---: | :---: | --: | :---: | :--- | :--- | :--- |
| 1 | [#1273](https://github.com/skyrl-project/SkyRL/pull/1273) | MERGED | 2026-03-14 | **0.8925** | 0.80/0.82/0.96/0.77 | `transfer_queue_buffer, moe_routing_replay_r2_r3` | `phaseB_domain_floor:01` | R3 PR: Rollout Routing Replay |
| 2 | [#2142](https://github.com/skyrl-project/SkyRL/pull/2142) | MERGED | 2026-09-18 | **0.8189** | 0.80/0.82/0.79/0.68 | `nixl_ipc_p2p_weight_sync` | `phaseA_cold_start_frontier` | vLLM Stateful Weight Sync Sender |
| 3 | [#2256](https://github.com/skyrl-project/SkyRL/pull/2256) | MERGED | 2026-11-01 | **0.8167** | 0.73/0.59/0.74/0.84 | `on_policy_distillation_opd` | `phaseA_cold_start_frontier` | feat(opd): On-Policy Distillation Entrypoint |
| 4 | [#1898](https://github.com/skyrl-project/SkyRL/pull/1898) | MERGED | 2026-09-05 | **0.8149** | 0.78/0.82/0.79/0.76 | `nixl_ipc_p2p_weight_sync, fp8_fp4_qat_low_precision, multimodal_vlm_omni_rl` | `phaseA_cold_start_frontier` | FP8 RL Training and Rollout Weight Synchronization |
| 5 | [#1935](https://github.com/skyrl-project/SkyRL/pull/1935) | MERGED | 2026-07-29 | **0.8110** | 0.87/0.59/0.79/0.77 | `delta_incremental_weight_sync, nixl_ipc_p2p_weight_sync` | `phaseD_top_arch_score` | [feat] Add Delta Weight Sync Support in SkyRL |
| 6 | [#2683](https://github.com/skyrl-project/SkyRL/pull/2683) | MERGED | 2026-11-20 | **0.8055** | 0.74/0.64/0.75/0.68 | `fp8_fp4_qat_low_precision` | `phaseA_cold_start_frontier` | [mirror of #2593] Routed-expert NVFP4 in trainer and sampler (re |
| 7 | [#2684](https://github.com/skyrl-project/SkyRL/pull/2684) | MERGED | 2026-11-20 | **0.7891** | 0.75/0.64/0.66/0.68 | `fp8_fp4_qat_low_precision` | `phaseA_cold_start_frontier` | [megatron][vllm] expert_nvfp4_mode w4a16 (default) / w4a4 on vLL |
| 8 | [#2399](https://github.com/skyrl-project/SkyRL/pull/2399) | MERGED | 2026-11-02 | **0.7804** | 0.63/0.66/0.80/0.76 | `fp8_fp4_qat_low_precision, multimodal_vlm_omni_rl` | `phaseA_cold_start_frontier` | Enable Custom Quantization |
| 9 | [#222](https://github.com/skyrl-project/SkyRL/pull/222) | MERGED | 2025-09-10 | **0.7591** | 0.73/0.53/0.83/0.91 | `agent_sandbox_harness` | `phaseC_time_floor:T1_early` | [Examples] Add an example for training on SWEBench task with Min |
| 10 | [#2464](https://github.com/skyrl-project/SkyRL/pull/2464) | MERGED | 2026-10-30 | **0.7581** | 0.74/0.72/0.92/0.39 | `tinker_training_service_api` | `phaseA_cold_start_frontier` | [tinker] Honour train_attn/train_mlp from Tinker's LoraConfig on |
| 11 | [#2179](https://github.com/skyrl-project/SkyRL/pull/2179) | MERGED | 2026-09-28 | **0.7562** | 0.76/0.76/0.65/0.61 | `lora_online_serving_rl` | `phaseA_cold_start_frontier` | [megatron] GLM-5.3-Flash (glm5_next) support: KDA + k-pool DSA + |
| 12 | [#1486](https://github.com/skyrl-project/SkyRL/pull/1486) | MERGED | 2026-04-17 | **0.7559** | 0.59/0.75/0.92/0.76 | `multimodal_vlm_omni_rl` | `phaseB_domain_floor:01` | [train][multimodal][3/3] Add multi-turn VLM generator  |
| 13 | [#2614](https://github.com/skyrl-project/SkyRL/pull/2614) | MERGED | 2026-11-04 | **0.7519** | 0.82/0.55/0.62/0.68 | `fully_async_and_staleness` | `phaseB_domain_floor:02` | [feat][megatron] Log model FLOPs utilization (MFU) for policy tr |
| 14 | [#2090](https://github.com/skyrl-project/SkyRL/pull/2090) | MERGED | 2026-08-24 | **0.7460** | 0.79/0.68/0.71/0.68 | `nixl_ipc_p2p_weight_sync` | `phaseD_top_arch_score` | Sharded RDT weight sync  |
| 15 | [#2235](https://github.com/skyrl-project/SkyRL/pull/2235) | MERGED | 2026-09-22 | **0.7420** | 0.81/0.68/0.67/0.61 | `transfer_queue_buffer, moe_routing_replay_r2_r3` | `phaseB_domain_floor:02` | perf(r3): route rollout experts to the trainer packed with cu_se |
| 16 | [#1139](https://github.com/skyrl-project/SkyRL/pull/1139) | MERGED | 2026-02-16 | **0.7223** | 0.97/0.66/0.46/0.68 | `fully_async_and_staleness, tinker_training_service_api` | `phaseC_time_floor:T2_mid` | [2/N] Add back skyrl code to top level and delete skyrl-train an |
| 17 | [#1909](https://github.com/skyrl-project/SkyRL/pull/1909) | MERGED | 2026-08-03 | **0.7199** | 0.67/0.77/0.63/0.70 | `moe_routing_replay_r2_r3` | `phaseD_top_arch_score` | perf(r3): accelerate routed-expert transport with packed arrays |
| 18 | [#1832](https://github.com/skyrl-project/SkyRL/pull/1832) | MERGED | 2026-07-16 | **0.7198** | 0.76/0.65/0.57/0.77 | `speculative_decoding_rollout` | `phaseD_top_arch_score` | [feat] Add Spec Decoding and MTP training support |
| 19 | [#923](https://github.com/skyrl-project/SkyRL/pull/923) | MERGED | 2026-01-28 | **0.7177** | 0.81/0.56/0.63/0.76 | `agent_sandbox_harness` | `phaseC_time_floor:T2_mid` | [train][Harbor][1/N] Upstream Harbor integration |
| 20 | [#2758](https://github.com/skyrl-project/SkyRL/pull/2758) | MERGED | 2026-12-01 | **0.7079** | 0.68/0.63/0.42/0.68 | `speculative_decoding_rollout` | `phaseD_top_arch_score` | [megatron] Train MTP heads with a hard-label draft loss under CP |
| 21 | [#1579](https://github.com/skyrl-project/SkyRL/pull/1579) | MERGED | 2026-05-07 | **0.7010** | 0.71/0.72/0.65/0.61 | `lora_online_serving_rl` | `phaseC_time_floor:T2_mid` | [feat] Multi-LoRA serving for RemoteInferenceClient |
| 22 | [#2762](https://github.com/skyrl-project/SkyRL/pull/2762) | MERGED | 2026-12-02 | **0.6789** | 0.62/0.58/0.48/0.68 | `speculative_decoding_rollout` | `phaseD_top_arch_score` | [weight sync] sharded_rdt: sync the spec-decode drafter in the t |
| 23 | [#145](https://github.com/skyrl-project/SkyRL/pull/145) | MERGED | 2025-08-15 | **0.6775** | 0.70/0.41/0.84/0.78 | `transfer_queue_buffer, train_infer_mismatch_tis_top` | `phaseC_time_floor:T1_early` | [FlashRL 1/N] Add support for truncated importance sampling |
| 24 | [#1153](https://github.com/skyrl-project/SkyRL/pull/1153) | MERGED | 2026-02-16 | **0.6771** | 0.71/0.65/0.47/0.76 | `agent_sandbox_harness` | `phaseD_top_arch_score` | [train][Config] Make `trainer.algorithm.max_seq_len` configurabl |
| 25 | [#1331](https://github.com/skyrl-project/SkyRL/pull/1331) | MERGED | 2026-03-27 | **0.6754** | 0.53/0.63/0.61/0.84 | `transfer_queue_buffer, fsdp2_torchtitan_backend, multimodal_vlm_omni_rl` | `phaseB_domain_floor:06` | [train] Multi-modal inputs support in FSDP2 |
| 26 | [#579](https://github.com/skyrl-project/SkyRL/pull/579) | MERGED | 2025-11-25 | **0.6747** | 0.72/0.52/0.66/0.77 | `fully_async_and_staleness` | `phaseC_time_floor:T1_early` | [AsyncRL][3/N] Support fully async training for any generator |
| 27 | [#1750](https://github.com/skyrl-project/SkyRL/pull/1750) | MERGED | 2026-07-08 | **0.6637** | 0.63/0.60/0.70/0.68 | `fully_async_and_staleness` | `phaseB_domain_floor:07` | feat(profiler): drive torch.profiler around the training loop |
| 28 | [#1659](https://github.com/skyrl-project/SkyRL/pull/1659) | MERGED | 2026-05-13 | **0.6591** | 0.71/0.61/0.44/0.77 | `fsdp2_torchtitan_backend` | `phaseD_top_arch_score` | [cleanup] Remove FSDP1 support + make 'fsdp' default to fsdp2 |
| 29 | [#1908](https://github.com/skyrl-project/SkyRL/pull/1908) | MERGED | 2026-07-29 | **0.6536** | 0.68/0.65/0.47/0.70 | `transfer_queue_buffer, moe_routing_replay_r2_r3` | `phaseD_top_arch_score` | fix(r3): align routed-expert metadata and padding |
| 30 | [#260](https://github.com/skyrl-project/SkyRL/pull/260) | MERGED | 2025-09-12 | **0.6509** | 0.60/0.58/0.75/0.62 | `tito_token_continuity` | `phaseC_time_floor:T1_early` | [Generator][HTTP] Support /completion endpoint for token-in-toke |
| 31 | [#849](https://github.com/skyrl-project/SkyRL/pull/849) | MERGED | 2026-02-03 | **0.6508** | 0.73/0.34/0.74/0.84 | `fully_async_and_staleness, on_policy_distillation_opd` | `phaseD_top_arch_score` | [skyrl-train] Refactor TIS to use more comprehensive off policy  |
| 32 | [#1467](https://github.com/skyrl-project/SkyRL/pull/1467) | MERGED | 2026-04-11 | **0.6505** | 0.78/0.79/0.52/0.44 | `-` | `phaseD_top_arch_score` | [feat][train] Add prefill-decode disaggregation support and refa |
| 33 | [#2357](https://github.com/skyrl-project/SkyRL/pull/2357) | MERGED | 2026-10-14 | **0.6495** | 0.52/0.69/0.62/0.76 | `sequence_packing_varlen, multimodal_vlm_omni_rl` | `phaseB_domain_floor:06` | [megatron][vlm] Allow sequence packing for VLMs incl. Qwen3.5-VL |
| 34 | [#388](https://github.com/skyrl-project/SkyRL/pull/388) | MERGED | 2025-10-04 | **0.6397** | 0.87/0.40/0.54/0.64 | `tinker_training_service_api` | `phaseC_time_floor:T1_early` | Add tx to the SkyRL repository |
| 35 | [#2190](https://github.com/skyrl-project/SkyRL/pull/2190) | MERGED | 2026-09-10 | **0.6369** | 0.72/0.66/0.72/0.39 | `tinker_training_service_api` | `phaseB_domain_floor:07` | [feat][tinker] Enable torch profiling on a running Tinker server |
| 36 | [#2513](https://github.com/skyrl-project/SkyRL/pull/2513) | MERGED | 2026-10-30 | **0.6296** | 0.54/0.77/0.83/0.50 | `-` | `phaseD_top_arch_score` | [megatron][vllm] Qwen3.8-Flash-Next (qwen4_exp) support: Megatro |
| 37 | [#2311](https://github.com/skyrl-project/SkyRL/pull/2311) | MERGED | 2026-09-28 | **0.6276** | 0.64/0.60/0.48/0.68 | `on_policy_distillation_opd` | `phaseD_top_arch_score` | feat(opd): Support Launching Teacher Models |
| 38 | [#2237](https://github.com/skyrl-project/SkyRL/pull/2237) | MERGED | 2026-09-22 | **0.6230** | 0.69/0.73/0.69/0.39 | `-` | `phaseD_top_arch_score` | feat(sample-support): capture the sampler's bounded support and  |
| 39 | [#2567](https://github.com/skyrl-project/SkyRL/pull/2567) | MERGED | 2026-10-30 | **0.6106** | 0.69/0.76/0.76/0.25 | `-` | `phaseD_top_arch_score` | [megatron] DeepSeek-V4.1-Flash (text only) model support |
| 40 | [#1734](https://github.com/skyrl-project/SkyRL/pull/1734) | MERGED | 2026-06-03 | **0.6041** | 0.70/0.65/0.29/0.77 | `transfer_queue_buffer, sequence_packing_varlen` | `phaseD_top_arch_score` | [feat] Add support for sequence packing with `SFTTrainer` |
| 41 | [#2305](https://github.com/skyrl-project/SkyRL/pull/2305) | MERGED | 2026-09-25 | **0.6035** | 0.71/0.59/0.41/0.61 | `lora_online_serving_rl` | `phaseD_top_arch_score` | [weight_sync] In-memory LoRA adapter sync for Megatron (lora.syn |
| 42 | [#713](https://github.com/skyrl-project/SkyRL/pull/713) | MERGED | 2025-11-27 | **0.5950** | 0.96/0.70/0.63/0.25 | `-` | `phaseD_top_arch_score` | SkyRL-Agent Release Part 1 |
| 43 | [#1621](https://github.com/skyrl-project/SkyRL/pull/1621) | MERGED | 2026-05-09 | **0.5925** | 0.56/0.60/0.60/0.61 | `lora_online_serving_rl, tinker_training_service_api` | `phaseD_top_arch_score` | [tinker][megatron] Multi-LoRA Megatron + Tinker API RL Training |
| 44 | [#2490](https://github.com/skyrl-project/SkyRL/pull/2490) | MERGED | 2026-10-30 | **0.5870** | 0.80/0.58/0.71/0.25 | `-` | `phaseD_top_arch_score` | [feat][megatron] Support optimizer state offload to disk (`optim |
| 45 | [#539](https://github.com/skyrl-project/SkyRL/pull/539) | MERGED | 2025-10-23 | **0.4632** | 0.28/0.59/0.79/0.39 | `tinker_training_service_api` | `phaseB_domain_floor:07` | [tx] Add generation profiling + Improve generation speed by jitt |

## 二、1-to-N RFC 与多方案竞标对照组（Top 12）

### Issue [#1200](https://github.com/skyrl-project/SkyRL/issues/1200) · [skyrl][RFC] VLM Training in SkyRL with the SkyRL train backend (6 PRs)
- **[MERGED]** [#1352](https://github.com/skyrl-project/SkyRL/pull/1352) (2026-03-19, core=8, threads=13) — [skyrl][tx] Move ModelInput token extraction to backends
- **[MERGED]** [#1331](https://github.com/skyrl-project/SkyRL/pull/1331) (2026-03-17, core=5, threads=11) — [train] Multi-modal inputs support in FSDP2
- **[MERGED]** [#1496](https://github.com/skyrl-project/SkyRL/pull/1496) (2026-04-10, core=1, threads=4) — [skyrl][tinker] Use VLLMRenderer in SkyRL train backend
- **[MERGED]** [#1373](https://github.com/skyrl-project/SkyRL/pull/1373) (2026-03-23, core=1, threads=3) — [SkyRL] Introduce /render endpoint to the new http inference client
- **[MERGED]** [#1484](https://github.com/skyrl-project/SkyRL/pull/1484) (2026-04-09, core=1, threads=3) — [skyrl][tinker] Multi-modal Tinker Sampling
- **[CLOSED]** [#1282](https://github.com/skyrl-project/SkyRL/pull/1282) (2026-03-05, core=20, threads=11) — WIP VLM SFT Training via SkyRL with SkyRL train
### Issue [#2575](https://github.com/skyrl-project/SkyRL/issues/2575) · [RFC] Day-0 RL support for Mistral Large 4 (NVFP4) on FSDP and Megatron (5 PRs)
- **[OPEN]** [#2576](https://github.com/skyrl-project/SkyRL/pull/2576) (2026-10-29, core=22, threads=0) — feat(fsdp): ML4 (Mistral Large 4 NVFP4) LoRA RL on FSDP2
- **[OPEN]** [#2577](https://github.com/skyrl-project/SkyRL/pull/2577) (2026-10-29, core=36, threads=0) — feat(megatron): ML4 bridge, layer spec and modules with NVFP4/FP8 QAT
- **[OPEN]** [#2578](https://github.com/skyrl-project/SkyRL/pull/2578) (2026-10-29, core=39, threads=0) — fix(megatron): old logprobs from the update forward, per-rank RNG, expert LoRA import
- **[OPEN]** [#2579](https://github.com/skyrl-project/SkyRL/pull/2579) (2026-10-29, core=41, threads=0) — perf(lora-sync): faster colocated adapter sync and frozen-weight offload
- **[OPEN]** [#2580](https://github.com/skyrl-project/SkyRL/pull/2580) (2026-10-29, core=42, threads=0) — perf(trainer): trainer.balance_dp_tokens balances tokens across DP ranks per mini-bat
### Issue [#139](https://github.com/skyrl-project/SkyRL/issues/139) · Support exporting environment-specific metrics (6 PRs)
- **[MERGED]** [#386](https://github.com/skyrl-project/SkyRL/pull/386) (2025-10-04, core=7, threads=3) — Support exporting environment-specific metrics 
- **[OPEN]** [#189](https://github.com/skyrl-project/SkyRL/pull/189) (2025-08-24, core=3, threads=12) — Support exporting environment-specific metrics
- **[OPEN]** [#349](https://github.com/skyrl-project/SkyRL/pull/349) (2025-09-26, core=4, threads=4) — Remove aggregation statistics & add tests
- **[CLOSED]** [#163](https://github.com/skyrl-project/SkyRL/pull/163) (2025-08-19, core=5, threads=3) — Support exporting environment-specific metrics
- **[CLOSED]** [#162](https://github.com/skyrl-project/SkyRL/pull/162) (2025-08-19, core=6, threads=1) — Support exporting environment-specific metrics
- **[CLOSED]** [#345](https://github.com/skyrl-project/SkyRL/pull/345) (2025-09-24, core=3, threads=0) — Export per-environment metrics without aggregation and update tests + docs
### Issue [#1288](https://github.com/skyrl-project/SkyRL/issues/1288) · [SkyRL][tinker] Add renderer endpoint to inference client (2 PRs)
- **[MERGED]** [#1373](https://github.com/skyrl-project/SkyRL/pull/1373) (2026-03-23, core=1, threads=3) — [SkyRL] Introduce /render endpoint to the new http inference client
- **[CLOSED]** [#1287](https://github.com/skyrl-project/SkyRL/pull/1287) (2026-03-06, core=2, threads=20) — [tinker][SkyRL] Add sample and renderer API to new inference client
### Issue [#1492](https://github.com/skyrl-project/SkyRL/issues/1492) · [train] Incorrect advantage assignment for step_wise_trajectores in RayPPOTrainer? (2 PRs)
- **[MERGED]** [#1507](https://github.com/skyrl-project/SkyRL/pull/1507) (2026-04-13, core=2, threads=0) — [fix][train][step-wise] Broadcast step-wise advantage with each step's own response_m
- **[CLOSED]** [#1506](https://github.com/skyrl-project/SkyRL/pull/1506) (2026-04-13, core=2, threads=0) — [fix][train] Fix advantage response masking for step wise training 
### Issue [#815](https://github.com/skyrl-project/SkyRL/issues/815) · [skyrl-train] Enable routing replay in SkyRL (4 PRs)
- **[MERGED]** [#1273](https://github.com/skyrl-project/SkyRL/pull/1273) (2026-03-04, core=19, threads=18) — R3 PR: Rollout Routing Replay
- **[MERGED]** [#1335](https://github.com/skyrl-project/SkyRL/pull/1335) (2026-03-17, core=3, threads=18) — [train][2/N] Support for Megatron PP + CP for R3
- **[CLOSED]** [#1334](https://github.com/skyrl-project/SkyRL/pull/1334) (2026-03-17, core=2, threads=5) — [Outdated] PR for R3 CP and PP
- **[CLOSED]** [#1327](https://github.com/skyrl-project/SkyRL/pull/1327) (2026-03-16, core=19, threads=2) — [train][2/N] Support for Megatron PP + CP for R3
### Issue [#699](https://github.com/skyrl-project/SkyRL/issues/699) · [skyrl-train] Track inference vs trainer logprobs mismatch as a logger metric (2 PRs)
- **[MERGED]** [#758](https://github.com/skyrl-project/SkyRL/pull/758) (2025-12-09, core=2, threads=18) — [skyrl-train] default logprobs=0
- **[CLOSED]** [#767](https://github.com/skyrl-project/SkyRL/pull/767) (2025-12-10, core=1, threads=2) — [skyrl-train] logprobs for batched:false
### Issue [#533](https://github.com/skyrl-project/SkyRL/issues/533) · [tx] Implement top_k and top_p and eos / stop tokens for sampling (3 PRs)
- **[MERGED]** [#680](https://github.com/skyrl-project/SkyRL/pull/680) (2025-11-18, core=3, threads=11) — [tx] Support `top_k` sampling
- **[MERGED]** [#541](https://github.com/skyrl-project/SkyRL/pull/541) (2025-10-21, core=3, threads=8) — [tx] feat: implemented stop tokens for sampling
- **[CLOSED]** [#742](https://github.com/skyrl-project/SkyRL/pull/742) (2025-12-05, core=3, threads=2) — [tx] Add top_p sampling feature and basic test implementations
### Issue [#1632](https://github.com/skyrl-project/SkyRL/issues/1632) · [tinker] Support additional Tinker LoraConfig parameters (3 PRs)
- **[MERGED]** [#2464](https://github.com/skyrl-project/SkyRL/pull/2464) (2026-10-12, core=7, threads=18) — [tinker] Honour train_attn/train_mlp from Tinker's LoraConfig on the skyrl-train back
- **[OPEN]** [#1643](https://github.com/skyrl-project/SkyRL/pull/1643) (2026-05-10, core=8, threads=7) — [tinker] Support additional LoRA config parameters
- **[CLOSED]** [#2465](https://github.com/skyrl-project/SkyRL/pull/2465) (2026-10-12, core=0, threads=0) — [tinker] Reproduction harness for the train_attn/train_mlp results (not for merge)
### Issue [#647](https://github.com/skyrl-project/SkyRL/issues/647) · [tx] Improve performance of accumulate_grads (2 PRs)
- **[MERGED]** [#691](https://github.com/skyrl-project/SkyRL/pull/691) (2025-11-20, core=2, threads=6) — [tx] accumulate_grads optimisation by fusing with forward backward kernel
- **[CLOSED]** [#685](https://github.com/skyrl-project/SkyRL/pull/685) (2025-11-18, core=1, threads=1) — [tx] Optimize accumulate_grads with global JIT-compiled accumulator
### Issue [#1315](https://github.com/skyrl-project/SkyRL/issues/1315) · [fully async] Inform/warn/break about log_probs=old_log_probs (3 PRs)
- **[MERGED]** [#1850](https://github.com/skyrl-project/SkyRL/pull/1850) (2026-06-30, core=2, threads=2) — [chore] Raise assertion error when policy_loss_type uses recomputed logprobs for full
- **[CLOSED]** [#1965](https://github.com/skyrl-project/SkyRL/pull/1965) (2026-07-31, core=0, threads=0) — [CI] Rebaseline gsm8k fully-async E2E regression thresholds
- **[OPEN]** [#2794](https://github.com/skyrl-project/SkyRL/pull/2794) (2026-11-22, core=0, threads=0) — [test][train] Cover rollout-anchored CISPO backward
### Issue [#1279](https://github.com/skyrl-project/SkyRL/issues/1279) · [tinker] Implement better validation for CLI parameters with the skyrl-train backend (2 PRs)
- **[MERGED]** [#2516](https://github.com/skyrl-project/SkyRL/pull/2516) (2026-10-20, core=9, threads=11) — [tinker] Reject backend_config values the server overrides on the SkyRL-Train backend
- **[CLOSED]** [#1436](https://github.com/skyrl-project/SkyRL/pull/1436) (2026-04-02, core=3, threads=0) — [tinker] Validate skyrl-train backend config at startup and reject unsupported overri

## 三、架构墓地 / 被淘汰或大规模替换设计（Top 15）

| PR | 状态 | 日期 | 删/增行数 | 墓地原因 | 标题 |
| :--- | :---: | :---: | --: | :--- | :--- |
| [#1678](https://github.com/skyrl-project/SkyRL/pull/1678) | MERGED | 2026-05-16 | -1309/+32 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "[lora][tinker] Add pause and resume for multi-tenant lora " |
| [#706](https://github.com/skyrl-project/SkyRL/pull/706) | MERGED | 2025-11-25 | -298/+608 | `revert_title,deprecation_or_removal_title,low_survival_dead_code` | Revert "[skyrl-train][step-wise] 1/N - Support step-wise training with `ste |
| [#1537](https://github.com/skyrl-project/SkyRL/pull/1537) | MERGED | 2026-04-20 | -805/+27 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "[train][step-wise] Add prefix-aware merging for step-wise training" |
| [#1138](https://github.com/skyrl-project/SkyRL/pull/1138) | MERGED | 2026-02-16 | -77350/+4 | `deprecation_or_removal_title,mass_deletion` | [1/N] Remove `skyrl` folder on main |
| [#1136](https://github.com/skyrl-project/SkyRL/pull/1136) | MERGED | 2026-02-16 | -77346/+0 | `deprecation_or_removal_title,mass_deletion` | 1/N Remove `skyrl` folder |
| [#1249](https://github.com/skyrl-project/SkyRL/pull/1249) | MERGED | 2026-03-03 | -66309/+38 | `deprecation_or_removal_title,mass_deletion` | [train] Remove deprecated `skyrl-train` package |
| [#1133](https://github.com/skyrl-project/SkyRL/pull/1133) | MERGED | 2026-02-15 | -0/+17486 | `deprecation_or_removal_title,low_survival_dead_code` | [migration] copy old docs, examples, integrations, scripts |
| [#1134](https://github.com/skyrl-project/SkyRL/pull/1134) | MERGED | 2026-02-16 | -10010/+1379 | `mass_deletion,low_survival_dead_code` | 2/n the great renaming |
| [#1835](https://github.com/skyrl-project/SkyRL/pull/1835) | MERGED | 2026-07-01 | -9317/+1334 | `deprecation_or_removal_title,mass_deletion` | [refactor] Remove legacy inference codepath |
| [#1253](https://github.com/skyrl-project/SkyRL/pull/1253) | MERGED | 2026-03-02 | -5879/+0 | `deprecation_or_removal_title,mass_deletion` | [train][docs] Remove old docs in `skyrl/train/old_docs` |
| [#1220](https://github.com/skyrl-project/SkyRL/pull/1220) | MERGED | 2026-02-26 | -856/+126 | `deprecation_or_removal_title,mass_deletion` | [train] Remove deprecated SGLang backend from `skyrl/` |
| [#69](https://github.com/skyrl-project/SkyRL/pull/69) | MERGED | 2025-07-08 | -191/+190 | `revert_title,deprecation_or_removal_title` | Revert "Minor cleanup pt 2." |
| [#695](https://github.com/skyrl-project/SkyRL/pull/695) | MERGED | 2025-11-21 | -114/+49 | `revert_title,deprecation_or_removal_title` | Revert "[skyrl-train] Updated RoPE Configuration for HF Models transformers |
| [#1344](https://github.com/skyrl-project/SkyRL/pull/1344) | MERGED | 2026-03-19 | -75/+12 | `revert_title,deprecation_or_removal_title` | Revert "[train] Add `worker_process_setup_hook` to set mp start method to ` |
| [#300](https://github.com/skyrl-project/SkyRL/pull/300) | MERGED | 2025-09-16 | -29/+16 | `revert_title,deprecation_or_removal_title` | Revert "[Fix] Fix pass_at_k missing for SkRLGymGenerator.agent_loop flow du |
