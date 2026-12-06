> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 架构演进精读清单：`miles` (`radixark/miles`)

- **入选主线 PR 数**: 45（来自 4783 总 PR，压缩比 **106.3:1**）
- **覆盖时间段**: T1_early=8 | T2_mid=6 | T3_recent=31

## 一、主线架构演进 Top 清单（按 `arch_score` 排序）

| # | PR | 状态 | 日期 | 总分 | Impact/Surv/Cons/Diff | 命中概念 | 入选理由 | 标题 |
| --: | :--- | :---: | :---: | --: | :---: | :--- | :--- | :--- |
| 1 | [#4550](https://github.com/radixark/miles/pull/4550) | MERGED | 2026-11-19 | **0.9240** | 0.92/0.62/0.89/0.76 | `agent_sandbox_harness` | `phaseA_cold_start_frontier` | [1/3] Add a plugin interface that lets packages watch a training |
| 2 | [#492](https://github.com/radixark/miles/pull/492) | MERGED | 2026-01-22 | **0.9076** | 0.94/0.92/0.80/0.76 | `agent_sandbox_harness` | `phaseC_time_floor:T1_early` | Enable experimental rollout flag for CI tests |
| 3 | [#4571](https://github.com/radixark/miles/pull/4571) | MERGED | 2026-11-19 | **0.8964** | 0.92/0.57/0.85/0.76 | `agent_sandbox_harness` | `phaseA_cold_start_frontier` | [2/3] Move the built-in dashboard onto the observer interface |
| 4 | [#4267](https://github.com/radixark/miles/pull/4267) | MERGED | 2026-10-28 | **0.8916** | 0.88/0.73/0.88/0.68 | `fully_async_and_staleness, moe_routing_replay_r2_r3, nixl_ipc_p2p_weight_sync` | `phaseA_cold_start_frontier` | [6/6] Add --use-output-store |
| 5 | [#3171](https://github.com/radixark/miles/pull/3171) | MERGED | 2026-10-02 | **0.8615** | 0.88/0.85/0.68/0.68 | `moe_routing_replay_r2_r3, fsdp2_torchtitan_backend` | `phaseA_cold_start_frontier` | feat (trainer): trainer refactor with torchtitan backend support |
| 6 | [#4213](https://github.com/radixark/miles/pull/4213) | MERGED | 2026-11-06 | **0.8582** | 0.89/0.62/0.81/0.68 | `fsdp2_torchtitan_backend` | `phaseA_cold_start_frontier` | Run the torchtitan trainer on TPU (torch_tpu) |
| 7 | [#1559](https://github.com/radixark/miles/pull/1559) | MERGED | 2026-07-07 | **0.8462** | 0.86/0.74/0.85/0.70 | `lora_online_serving_rl` | `phaseC_time_floor:T2_mid` | Add GLM-5/5.1/5.2 (744B MoE) LoRA RL support  |
| 8 | [#1740](https://github.com/radixark/miles/pull/1740) | MERGED | 2026-08-04 | **0.8452** | 0.92/0.78/0.81/0.68 | `server_mode_rollout, fully_async_and_staleness` | `phaseB_domain_floor:02` | feat (async): support evaluation for fully-async training (dedic |
| 9 | [#4625](https://github.com/radixark/miles/pull/4625) | MERGED | 2026-11-06 | **0.8355** | 0.87/0.57/0.81/0.68 | `fsdp2_torchtitan_backend, tinker_training_service_api` | `phaseA_cold_start_frontier` | Add Tinker external weights downloads, checkpoint TTLs and delet |
| 10 | [#4264](https://github.com/radixark/miles/pull/4264) | MERGED | 2026-10-28 | **0.8340** | 0.82/0.60/0.80/0.76 | `agent_sandbox_harness, fully_async_and_staleness` | `phaseA_cold_start_frontier` | [5/6] Delete output store objects once nothing can read them |
| 11 | [#4209](https://github.com/radixark/miles/pull/4209) | MERGED | 2026-10-20 | **0.8298** | 0.82/0.76/0.62/0.68 | `fsdp2_torchtitan_backend` | `phaseA_cold_start_frontier` | [1/9] Route the training path's device calls through miles.platf |
| 12 | [#383](https://github.com/radixark/miles/pull/383) | MERGED | 2026-01-03 | **0.8269** | 0.94/0.77/0.61/0.77 | `fp8_fp4_qat_low_precision` | `phaseC_time_floor:T1_early` | update code |
| 13 | [#4608](https://github.com/radixark/miles/pull/4608) | MERGED | 2026-11-06 | **0.8266** | 0.73/0.77/0.79/0.61 | `lora_online_serving_rl` | `phaseD_top_arch_score` | Add the backend-agnostic LoRA adapter checkpoint library |
| 14 | [#4957](https://github.com/radixark/miles/pull/4957) | MERGED | 2026-11-26 | **0.8212** | 0.68/0.67/0.84/0.68 | `sequence_packing_varlen, fsdp2_torchtitan_backend` | `phaseB_domain_floor:03` | [TPU] True on-policy training for Qwen3 and dense Qwen3.5-family |
| 15 | [#515](https://github.com/radixark/miles/pull/515) | MERGED | 2026-01-24 | **0.8157** | 0.98/0.79/0.47/0.77 | `fp8_fp4_qat_low_precision` | `phaseC_time_floor:T1_early` | Rebase |
| 16 | [#3318](https://github.com/radixark/miles/pull/3318) | MERGED | 2026-09-23 | **0.8097** | 0.84/0.75/0.77/0.61 | `lora_online_serving_rl, tinker_training_service_api` | `phaseD_top_arch_score` | Unify LoRA target selection with HF model layouts |
| 17 | [#575](https://github.com/radixark/miles/pull/575) | MERGED | 2026-02-18 | **0.8062** | 0.81/0.69/0.71/0.77 | `moe_routing_replay_r2_r3` | `phaseC_time_floor:T1_early` | Refactor and fix rollout routing replay (R3) |
| 18 | [#591](https://github.com/radixark/miles/pull/591) | MERGED | 2026-07-27 | **0.8040** | 0.77/0.73/0.77/0.77 | `nixl_ipc_p2p_weight_sync` | `phaseD_top_arch_score` | [feat]support rollout data transfer with mooncake |
| 19 | [#3198](https://github.com/radixark/miles/pull/3198) | MERGED | 2026-09-24 | **0.8019** | 0.79/0.71/0.82/0.68 | `fully_async_and_staleness, tinker_training_service_api` | `phaseD_top_arch_score` | Unify HF snapshot and checkpoint writing |
| 20 | [#502](https://github.com/radixark/miles/pull/502) | MERGED | 2026-02-05 | **0.7979** | 0.82/0.59/0.71/0.84 | `tito_token_continuity, agent_sandbox_harness` | `phaseC_time_floor:T1_early` | [feat] Support OAI TITO v1 |
| 21 | [#994](https://github.com/radixark/miles/pull/994) | MERGED | 2026-06-16 | **0.7972** | 0.82/0.72/0.69/0.77 | `on_policy_distillation_opd` | `phaseC_time_floor:T2_mid` | [OPD] [2/N] Move to miles/rollout, add CI test and docs |
| 22 | [#993](https://github.com/radixark/miles/pull/993) | MERGED | 2026-06-05 | **0.7935** | 0.84/0.70/0.66/0.77 | `on_policy_distillation_opd` | `phaseC_time_floor:T2_mid` | [OPD] [1/N] Decouple on-policy distillation from advantage estim |
| 23 | [#4017](https://github.com/radixark/miles/pull/4017) | MERGED | 2026-11-17 | **0.7847** | 0.82/0.55/0.63/0.68 | `fp8_fp4_qat_low_precision` | `phaseD_top_arch_score` | feat(dsv4): MXFP4 rollout and routed-expert QAT |
| 24 | [#723](https://github.com/radixark/miles/pull/723) | MERGED | 2026-03-17 | **0.7810** | 0.86/0.73/0.67/0.62 | `straggler_fault_tolerance` | `phaseB_domain_floor:07` | [feat] (1/n) fault tolerance and slime rollout structure |
| 25 | [#4614](https://github.com/radixark/miles/pull/4614) | MERGED | 2026-11-06 | **0.7766** | 0.69/0.71/0.78/0.61 | `lora_online_serving_rl` | `phaseD_top_arch_score` | Add Bridge LoRA adapter slots and route Bridge `--save-hf` throu |
| 26 | [#1861](https://github.com/radixark/miles/pull/1861) | MERGED | 2026-09-04 | **0.7731** | 0.74/0.68/0.72/0.77 | `nixl_ipc_p2p_weight_sync` | `phaseD_top_arch_score` | Directly call SGLang engines instead of via ray actors in traine |
| 27 | [#4272](https://github.com/radixark/miles/pull/4272) | MERGED | 2026-11-10 | **0.7692** | 0.88/0.73/0.62/0.47 | `tito_token_continuity` | `phaseD_top_arch_score` | [2/4] MLLM Refactor Core: build training inputs in token space |
| 28 | [#2845](https://github.com/radixark/miles/pull/2845) | MERGED | 2026-09-16 | **0.7692** | 0.76/0.73/0.64/0.70 | `lora_online_serving_rl, tinker_training_service_api` | `phaseD_top_arch_score` | [multi-lora v2 6/7] Tinker gateway runtime and entry point |
| 29 | [#1654](https://github.com/radixark/miles/pull/1654) | MERGED | 2026-07-23 | **0.7653** | 0.98/0.78/0.83/0.44 | `-` | `phaseD_top_arch_score` | feat: miles dashboard |
| 30 | [#3620](https://github.com/radixark/miles/pull/3620) | MERGED | 2026-09-23 | **0.7618** | 0.91/0.77/0.42/0.68 | `nixl_ipc_p2p_weight_sync` | `phaseD_top_arch_score` | [refactor] (mechanical move) group LoRA and HF utilities into su |
| 31 | [#2598](https://github.com/radixark/miles/pull/2598) | MERGED | 2026-09-11 | **0.7487** | 0.81/0.57/0.71/0.76 | `agent_sandbox_harness, speculative_decoding_rollout` | `phaseD_top_arch_score` | fix(metrics): propagate and correctly aggregate speculative deco |
| 32 | [#426](https://github.com/radixark/miles/pull/426) | MERGED | 2026-01-13 | **0.7422** | 0.71/0.65/0.66/0.84 | `multimodal_vlm_omni_rl` | `phaseB_domain_floor:06` | [squashed] Support VLM Multi-turn Training with Megatron, Suppor |
| 33 | [#3741](https://github.com/radixark/miles/pull/3741) | MERGED | 2026-10-13 | **0.7359** | 0.79/0.71/0.87/0.44 | `-` | `phaseD_top_arch_score` | perf(loss): fused Triton log-prob + entropy op (--log-probs-back |
| 34 | [#5130](https://github.com/radixark/miles/pull/5130) | MERGED | 2026-12-03 | **0.7318** | 0.80/0.55/0.67/0.47 | `tito_token_continuity` | `phaseD_top_arch_score` | Bump sglang to v1.0.0 |
| 35 | [#4035](https://github.com/radixark/miles/pull/4035) | MERGED | 2026-12-02 | **0.7264** | 0.76/0.65/0.77/0.39 | `-` | `phaseD_top_arch_score` | Decode both R3 payload formats, keep narrow rows, fetch only new |
| 36 | [#784](https://github.com/radixark/miles/pull/784) | MERGED | 2026-03-26 | **0.7206** | 0.70/0.68/0.63/0.76 | `tito_token_continuity, agent_sandbox_harness` | `phaseC_time_floor:T2_mid` | [rollout] (4.3/N) Integrate TITO main logic into generations and |
| 37 | [#3476](https://github.com/radixark/miles/pull/3476) | MERGED | 2026-10-24 | **0.7203** | 0.62/0.72/0.42/0.77 | `transfer_queue_buffer, on_policy_distillation_opd, straggler_fault_tolerance` | `phaseB_domain_floor:07` | Declare Miles argument categories with explicit Arg metadata |
| 38 | [#3354](https://github.com/radixark/miles/pull/3354) | MERGED | 2026-09-23 | **0.7197** | 0.75/0.71/0.84/0.50 | `-` | `phaseD_top_arch_score` | [Sampling Replay] Bounded sampling-support replay |
| 39 | [#2030](https://github.com/radixark/miles/pull/2030) | MERGED | 2026-08-08 | **0.7087** | 0.55/0.77/0.80/0.68 | `fully_async_and_staleness` | `phaseB_domain_floor:07` | [async] async data buffer: unified filters and better observabil |
| 40 | [#623](https://github.com/radixark/miles/pull/623) | MERGED | 2026-02-23 | **0.7069** | 0.63/0.63/0.65/0.77 | `speculative_decoding_rollout` | `phaseD_top_arch_score` | [feat] glm-4.7-flash support with r3+mtp ci |
| 41 | [#1792](https://github.com/radixark/miles/pull/1792) | MERGED | 2026-10-15 | **0.7035** | 0.89/0.83/0.88/0.25 | `-` | `phaseD_top_arch_score` | Native LoRA for raw mode (miles/backends/megatron_utils/lora/nat |
| 42 | [#412](https://github.com/radixark/miles/pull/412) | MERGED | 2026-01-13 | **0.6994** | 0.74/0.89/0.76/0.44 | `-` | `phaseD_top_arch_score` | refactor [1/X]: unify training backends by general utils, tested |
| 43 | [#4581](https://github.com/radixark/miles/pull/4581) | MERGED | 2026-11-01 | **0.6887** | 0.80/0.62/0.63/0.44 | `-` | `phaseD_top_arch_score` | [1/4] Add MiniMax-M3 support |
| 44 | [#3935](https://github.com/radixark/miles/pull/3935) | MERGED | 2026-10-14 | **0.6638** | 0.59/0.60/0.69/0.76 | `moe_routing_replay_r2_r3, multimodal_vlm_omni_rl` | `phaseB_domain_floor:06` | fsdp: one ArchAdapter per architecture; HF padding-free kwargs f |
| 45 | [#1219](https://github.com/radixark/miles/pull/1219) | MERGED | 2026-05-28 | **0.6059** | 0.41/0.67/0.59/0.84 | `multimodal_vlm_omni_rl` | `phaseB_domain_floor:06` | 1/5 support kimi 2.5 full + lora: unify multimodal processor inv |

## 二、1-to-N RFC 与多方案竞标对照组（Top 12）

### Issue [#1837](https://github.com/radixark/miles/issues/1837) · Tracking issue for refactoring and enhancements (706 PRs)
- **[MERGED]** [#2468](https://github.com/radixark/miles/pull/2468) (2026-08-12, core=0, threads=6) — Let every e2e script pick its backend from the environment
- **[MERGED]** [#2120](https://github.com/radixark/miles/pull/2120) (2026-08-03, core=4, threads=5) — Crash rollout engines from the soak harness instead of the controller
- **[MERGED]** [#2119](https://github.com/radixark/miles/pull/2119) (2026-08-03, core=1, threads=4) — Generalize the ft soak harness beyond trainer cells
- **[MERGED]** [#2356](https://github.com/radixark/miles/pull/2356) (2026-08-10, core=1, threads=4) — Replace all the `.sh` launch scripts with `.py` launch script
- **[MERGED]** [#2431](https://github.com/radixark/miles/pull/2431) (2026-08-12, core=0, threads=4) — Give every launch script the same three subcommands
- **[MERGED]** [#2463](https://github.com/radixark/miles/pull/2463) (2026-08-12, core=4, threads=4) — Run a command in the cluster the same way a run is launched
- **[MERGED]** [#2111](https://github.com/radixark/miles/pull/2111) (2026-08-03, core=6, threads=3) — Give each rollout cell a health checker driven by its own state
- **[MERGED]** [#2115](https://github.com/radixark/miles/pull/2115) (2026-08-03, core=4, threads=3) — Serve rollout cells over the api server
### Issue [#4914](https://github.com/radixark/miles/issues/4914) · [RFC] Monarch as a new cluster backend (--cluster-backend monarch) (10 PRs)
- **[OPEN]** [#4904](https://github.com/radixark/miles/pull/4904) (2026-11-17, core=5, threads=0) — refactor(workers): extract ManagerWorkerProvider to share with Monarch
- **[OPEN]** [#4905](https://github.com/radixark/miles/pull/4905) (2026-11-17, core=9, threads=0) — refactor(workers): give the worker manager a backend-neutral core behind a WorkerRunt
- **[OPEN]** [#4906](https://github.com/radixark/miles/pull/4906) (2026-11-17, core=15, threads=0) — refactor(workers): ask a cluster backend what it can do, not whether it is kubernetes
- **[CLOSED]** [#4907](https://github.com/radixark/miles/pull/4907) (2026-11-17, core=14, threads=0) — refactor(workers): pick the native serve path by what the wire does, not by naming Ra
- **[OPEN]** [#4908](https://github.com/radixark/miles/pull/4908) (2026-11-17, core=17, threads=0) — refactor(ray): let the backend fork launch the driver's worker manager
- **[OPEN]** [#4909](https://github.com/radixark/miles/pull/4909) (2026-11-17, core=20, threads=0) — feat(ray): let a trainer take the physical gpu ids its runtime placed it on
- **[CLOSED]** [#4910](https://github.com/radixark/miles/pull/4910) (2026-11-17, core=22, threads=0) — feat(workers): call a whole cell through one cell handle
- **[OPEN]** [#4911](https://github.com/radixark/miles/pull/4911) (2026-11-17, core=29, threads=0) — feat(workers): add --cluster-backend monarch
### Issue [#2254](https://github.com/radixark/miles/issues/2254) · [rollout] Define lifecycle ownership and recovery for fully async rollout (19 PRs)
- **[CLOSED]** [#2245](https://github.com/radixark/miles/pull/2245) (2026-08-07, core=1, threads=0) — fix(ray): allow 120 seconds for router startup
- **[OPEN]** [#2246](https://github.com/radixark/miles/pull/2246) (2026-08-07, core=1, threads=0) — [1/2] feat(rollout): define train batch lease settlement
- **[OPEN]** [#2247](https://github.com/radixark/miles/pull/2247) (2026-08-07, core=1, threads=0) — [1/6] feat(rollout): fingerprint logical rollout sources
- **[OPEN]** [#2248](https://github.com/radixark/miles/pull/2248) (2026-08-07, core=3, threads=0) — [2/2] feat(ray): settle leased rollout publication
- **[OPEN]** [#2249](https://github.com/radixark/miles/pull/2249) (2026-08-07, core=2, threads=0) — [2/6] feat(rollout): reserve rollout source groups
- **[OPEN]** [#2250](https://github.com/radixark/miles/pull/2250) (2026-08-07, core=3, threads=0) — [3/6] feat(rollout): persist and replay source reservations
- **[OPEN]** [#2251](https://github.com/radixark/miles/pull/2251) (2026-08-07, core=5, threads=0) — [4/6] feat(rollout): track exact fully async execution receipts
- **[OPEN]** [#2252](https://github.com/radixark/miles/pull/2252) (2026-08-07, core=8, threads=0) — [5/6] feat(rollout): execute receipt-bound fully async inference
### Issue [#1105](https://github.com/radixark/miles/issues/1105) · Miles CI gap Between ROCm & CUDA (18 PRs)
- **[CLOSED]** [#1118](https://github.com/radixark/miles/pull/1118) (2026-05-12, core=3, threads=3) — Add ROCm support for CI test_qwen3_4B_ckpt
- **[CLOSED]** [#1159](https://github.com/radixark/miles/pull/1159) (2026-05-19, core=1, threads=3) — rocm: disable gradient_accumulation_fusion on gfx950 in test_qwen2.5_0.5B_gsm8k
- **[CLOSED]** [#1163](https://github.com/radixark/miles/pull/1163) (2026-05-21, core=0, threads=3) — tests/mimo-7B: switch ROCm path to async 4+4 to avoid 8-rank RCCL hang and no gradien
- **[CLOSED]** [#1155](https://github.com/radixark/miles/pull/1155) (2026-05-19, core=1, threads=2) — rocm: disable gradient_accumulation_fusion on gfx950 in test_qwen2.5_0.5B_gsm8k_async
- **[CLOSED]** [#1156](https://github.com/radixark/miles/pull/1156) (2026-05-19, core=1, threads=2) — rocm: disable gradient_accumulation_fusion on gfx950 in test_sglang_config
- **[CLOSED]** [#1158](https://github.com/radixark/miles/pull/1158) (2026-05-19, core=1, threads=2) — rocm: disable gradient_accumulation_fusion on gfx950 in test_sglang_config_mixed_offl
- **[CLOSED]** [#1160](https://github.com/radixark/miles/pull/1160) (2026-05-19, core=1, threads=2) — rocm: disable gradient_accumulation_fusion on gfx950 in test_qwen2.5_0.5B_gsm8k_async
- **[CLOSED]** [#1165](https://github.com/radixark/miles/pull/1165) (2026-05-21, core=0, threads=2) — rocm/ ci: support Qwen3-30B-A3B R3 test on ROCm
### Issue [#3947](https://github.com/radixark/miles/issues/3947) · [Feature] YAML-configured multi-dataset mixing for RL training with per-step prompt r (15 PRs)
- **[MERGED]** [#4561](https://github.com/radixark/miles/pull/4561) (2026-10-30, core=9, threads=15) — Let each mixed dataset name its own agent function and sequence limit
- **[MERGED]** [#4613](https://github.com/radixark/miles/pull/4613) (2026-11-02, core=8, threads=8) — Add --rollout-data-reset-on-load to resume a run with different training datasets
- **[MERGED]** [#4559](https://github.com/radixark/miles/pull/4559) (2026-10-30, core=6, threads=7) — Let each mixed dataset name its own generate function
- **[MERGED]** [#4492](https://github.com/radixark/miles/pull/4492) (2026-10-28, core=3, threads=4) — Add --rollout-data-yaml-config: a validated list of training datasets to mix
- **[MERGED]** [#4490](https://github.com/radixark/miles/pull/4490) (2026-10-28, core=1, threads=3) — [rm_hub] Give reward_spec.custom_rm_path the same hook and batched-group rules as --c
- **[MERGED]** [#4553](https://github.com/radixark/miles/pull/4553) (2026-10-30, core=3, threads=3) — Add a weighted mixing data source for --rollout-data-yaml-config
- **[MERGED]** [#4555](https://github.com/radixark/miles/pull/4555) (2026-10-30, core=1, threads=3) — Check mixed datasets against their pinned sha256
- **[MERGED]** [#4557](https://github.com/radixark/miles/pull/4557) (2026-10-30, core=2, threads=3) — Log rollout metrics per mixed dataset
### Issue [#1360](https://github.com/radixark/miles/issues/1360) · [refactor] weight update refactor (11 PRs)
- **[MERGED]** [#2756](https://github.com/radixark/miles/pull/2756) (2026-08-25, core=13, threads=7) — refactor(update-weight): rewrite LoRA weight update path
- **[MERGED]** [#2747](https://github.com/radixark/miles/pull/2747) (2026-08-25, core=14, threads=2) — refactor(update-weight): distributed weight sync on the unified iterator
- **[MERGED]** [#2751](https://github.com/radixark/miles/pull/2751) (2026-08-25, core=6, threads=1) — refactor(update-weight): extract the engine session RPCs into session.py
- **[MERGED]** [#2754](https://github.com/radixark/miles/pull/2754) (2026-08-25, core=19, threads=1) — refactor(update-weight): move the transfer protocols into training_utils/weight_updat
- **[MERGED]** [#2740](https://github.com/radixark/miles/pull/2740) (2026-08-25, core=11, threads=0) — refactor(update-weight): backend-neutral HfWeightIterator API
- **[MERGED]** [#2745](https://github.com/radixark/miles/pull/2745) (2026-08-25, core=8, threads=0) — refactor(update-weight): unit-stream bucketing with HF-namespace atomic groups
- **[MERGED]** [#2746](https://github.com/radixark/miles/pull/2746) (2026-08-25, core=1, threads=0) — refactor(update-weight): symmetric EP all_gather in the direct iterator
- **[MERGED]** [#2752](https://github.com/radixark/miles/pull/2752) (2026-08-25, core=11, threads=0) — refactor(update-weight): weight transfer protocol ABC and backend-neutral updater
### Issue [#4526](https://github.com/radixark/miles/issues/4526) · RFC: Intel GPU Support Roadmap for the FSDP Backend (4 PRs)
- **[OPEN]** [#4525](https://github.com/radixark/miles/pull/4525) (2026-10-29, core=9, threads=0) — feat(platforms): support Intel XPU for the FSDP backend
- **[OPEN]** [#4785](https://github.com/radixark/miles/pull/4785) (2026-11-11, core=0, threads=0) — Add XPU Dockerfile for Intel GPU FSDP backend
- **[OPEN]** [#4956](https://github.com/radixark/miles/pull/4956) (2026-11-19, core=1, threads=0) — fix(fsdp): device-agnostic checkpoint for save and load
- **[OPEN]** [#5064](https://github.com/radixark/miles/pull/5064) (2026-11-26, core=12, threads=0) — [XPU] Refuse at startup what has no XPU path yet (stacked on #4525)
### Issue [#2804](https://github.com/radixark/miles/issues/2804) · Agentic rollout: shared miles-side layer and Harbor in-process follow-ups (8 PRs)
- **[MERGED]** [#2837](https://github.com/radixark/miles/pull/2837) (2026-08-31, core=0, threads=10) — docs: the in-process Harbor example
- **[MERGED]** [#2806](https://github.com/radixark/miles/pull/2806) (2026-08-28, core=0, threads=4) — examples: in-process Harbor agent function
- **[MERGED]** [#2836](https://github.com/radixark/miles/pull/2836) (2026-08-31, core=1, threads=1) — examples: launcher for the in-process Harbor path
- **[MERGED]** [#2805](https://github.com/radixark/miles/pull/2805) (2026-08-28, core=3, threads=0) — rollout: shared miles-side layer for agent-function legs (session URL, sandbox creden
- **[CLOSED]** [#3112](https://github.com/radixark/miles/pull/3112) (2026-09-04, core=0, threads=2) — docs: the in-process Harbor example
- **[CLOSED]** [#2807](https://github.com/radixark/miles/pull/2807) (2026-08-28, core=1, threads=0) — examples: move the Harbor-on-Daytona recipe onto the in-process path
- **[CLOSED]** [#2838](https://github.com/radixark/miles/pull/2838) (2026-08-31, core=2, threads=0) — examples: move the Harbor-on-Daytona recipe onto the in-process path
- **[OPEN]** [#3617](https://github.com/radixark/miles/pull/3617) (2026-09-23, core=0, threads=0) — fix(harbor): discard infrastructure-only failures
### Issue [#2705](https://github.com/radixark/miles/issues/2705) · [AMD][LoRA] AMD LoRA RL support tracker (10 PRs)
- **[CLOSED]** [#2516](https://github.com/radixark/miles/pull/2516) (2026-08-13, core=1, threads=0) — fix(lora): persist distributed optimizer parameter state
- **[CLOSED]** [#2520](https://github.com/radixark/miles/pull/2520) (2026-08-13, core=2, threads=0) — fix(lora): restore checker-scrambled base weights once
- **[CLOSED]** [#2580](https://github.com/radixark/miles/pull/2580) (2026-08-17, core=1, threads=0) — fix(lora): export PEFT adapters through Megatron-Bridge
- **[CLOSED]** [#2661](https://github.com/radixark/miles/pull/2661) (2026-08-18, core=6, threads=0) — fix(lora): resume rollout id, LR schedule and dataset cursor
- **[CLOSED]** [#2665](https://github.com/radixark/miles/pull/2665) (2026-08-19, core=0, threads=0) — test(lora): cover multi-adapter training on AMD
- **[CLOSED]** [#2666](https://github.com/radixark/miles/pull/2666) (2026-08-19, core=0, threads=0) — fix(inkling): support native LoRA on ROCm
- **[CLOSED]** [#2669](https://github.com/radixark/miles/pull/2669) (2026-08-19, core=3, threads=0) — fix(lora): deduplicate native adapter checkpoints
- **[CLOSED]** [#2708](https://github.com/radixark/miles/pull/2708) (2026-08-22, core=3, threads=0) — fix(lora): let a resumed disaggregated run reach the rollout engine
### Issue [#3113](https://github.com/radixark/miles/issues/3113) · TITO strict gate trips on model-side behavior (alternate EOS, mid-turn control tokens (3 PRs)
- **[MERGED]** [#2876](https://github.com/radixark/miles/pull/2876) (2026-09-01, core=0, threads=5) — ci(e2e): Harbor trials on real e2b sandboxes through the full rollout path (manual fo
- **[MERGED]** [#3167](https://github.com/radixark/miles/pull/3167) (2026-09-09, core=1, threads=0) — docs(tito): explain abnormal Qwen3 endoftext output
- **[CLOSED]** [#3161](https://github.com/radixark/miles/pull/3161) (2026-09-09, core=3, threads=0) — tito: Qwen3's second EOS is a turn end, and an alias for the comparator
### Issue [#314](https://github.com/radixark/miles/issues/314) · [Feature Request] Improving logging processing logics (3 PRs)
- **[OPEN]** [#348](https://github.com/radixark/miles/pull/348) (2025-12-24, core=7, threads=0) — feat: unify logging processing and add detailed metrics
- **[OPEN]** [#365](https://github.com/radixark/miles/pull/365) (2025-12-28, core=5, threads=0) — Feature 314: unify logging processing and add detailed global metrics for rollouts
- **[OPEN]** [#368](https://github.com/radixark/miles/pull/368) (2025-12-29, core=6, threads=0) — refactor: Improve logging process
### Issue [#1724](https://github.com/radixark/miles/issues/1724) · [Bug] Recovered SGLang engines receive traffic before actor weight synchronization (5 PRs)
- **[OPEN]** [#1801](https://github.com/radixark/miles/pull/1801) (2026-07-26, core=1, threads=0) — [1/5] feat(router): model asynchronous worker lifecycle
- **[OPEN]** [#1804](https://github.com/radixark/miles/pull/1804) (2026-07-26, core=4, threads=0) — [2/5] fix(sglang): confirm router worker activation
- **[OPEN]** [#1805](https://github.com/radixark/miles/pull/1805) (2026-07-26, core=9, threads=0) — [3/5] fix(ray): gate recovered engines on weight publication
- **[OPEN]** [#1806](https://github.com/radixark/miles/pull/1806) (2026-07-26, core=11, threads=0) — [4/5] fix(rollout): reject initial weights after publication
- **[OPEN]** [#1807](https://github.com/radixark/miles/pull/1807) (2026-07-26, core=12, threads=0) — [5/5] fix(session): validate published rollout weights

## 三、架构墓地 / 被淘汰或大规模替换设计（Top 15）

| PR | 状态 | 日期 | 删/增行数 | 墓地原因 | 标题 |
| :--- | :---: | :---: | --: | :--- | :--- |
| [#507](https://github.com/radixark/miles/pull/507) | MERGED | 2026-01-23 | -6230/+54 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "Enable experimental rollout flag for CI tests" |
| [#1658](https://github.com/radixark/miles/pull/1658) | MERGED | 2026-07-15 | -1259/+30 | `revert_title,deprecation_or_removal_title,mass_deletion` | (1/N) Revert "(4/7) feat(session): multi-process session-server data plane  |
| [#2824](https://github.com/radixark/miles/pull/2824) | MERGED | 2026-09-04 | -743/+24 | `revert_title,deprecation_or_removal_title,mass_deletion` | Temporarily revert PR 1313 |
| [#4142](https://github.com/radixark/miles/pull/4142) | MERGED | 2026-10-16 | -390/+18 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "feat(optimizer): cap the host page cache of NVMe-streamed optimizer |
| [#370](https://github.com/radixark/miles/pull/370) | MERGED | 2025-12-29 | -330/+62 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "[Feat] Lora FSDP RL training - #326 and add CI/CD tests (#351)" |
| [#351](https://github.com/radixark/miles/pull/351) | MERGED | 2025-12-25 | -284/+50 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "Add LoRA for FSDP backend. (#307)" [will merge on later] |
| [#372](https://github.com/radixark/miles/pull/372) | MERGED | 2025-12-31 | -115/+38 | `revert_title,deprecation_or_removal_title` | Revert "feat: Implement lazy data loading for Dataset" |
| [#2203](https://github.com/radixark/miles/pull/2203) | MERGED | 2026-08-05 | -8/+0 | `revert_title,deprecation_or_removal_title` | Revert "Reject --disable-weights-backuper for LoRA + colocate + offload-tra |
| [#369](https://github.com/radixark/miles/pull/369) | MERGED | 2025-12-29 | -1/+1 | `revert_title,deprecation_or_removal_title` | Revert "Fix lora_rank attribute check in arguments.py" |
| [#882](https://github.com/radixark/miles/pull/882) | MERGED | 2026-04-05 | -1/+0 | `revert_title,deprecation_or_removal_title` | Revert "[BUGFIX] [P2PRDMA] Add rollout post-processing after P2PRDMA weight |
| [#1091](https://github.com/radixark/miles/pull/1091) | MERGED | 2026-05-08 | -1/+0 | `revert_title,deprecation_or_removal_title` | Revert "[lora] avoid merge adapter weights for base weight sync" |
| [#4425](https://github.com/radixark/miles/pull/4425) | MERGED | 2026-10-24 | -305145/+586 | `mass_deletion` | Disable refactor snapshot capture and remove its recorded baselines |
| [#2356](https://github.com/radixark/miles/pull/2356) | MERGED | 2026-08-12 | -11035/+4931 | `deprecation_or_removal_title` | Replace all the `.sh` launch scripts with `.py` launch script |
| [#1910](https://github.com/radixark/miles/pull/1910) | MERGED | 2026-08-09 | -2881/+3302 | `deprecation_or_removal_title` | Replace the model config shell scripts with python |
| [#2839](https://github.com/radixark/miles/pull/2839) | MERGED | 2026-09-16 | -5202/+229 | `mass_deletion` | [multi-lora v2 0/7] Remove the multi-LoRA v1 implementation |
