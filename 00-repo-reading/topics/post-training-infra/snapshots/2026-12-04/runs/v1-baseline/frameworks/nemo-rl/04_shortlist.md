> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 架构演进精读清单：`nemo-rl` (`NVIDIA-NeMo/RL`)

- **入选主线 PR 数**: 45（来自 4269 总 PR，压缩比 **94.9:1**）
- **覆盖时间段**: T1_early=6 | T2_mid=6 | T3_recent=33

## 一、主线架构演进 Top 清单（按 `arch_score` 排序）

| # | PR | 状态 | 日期 | 总分 | Impact/Surv/Cons/Diff | 命中概念 | 入选理由 | 标题 |
| --: | :--- | :---: | :---: | --: | :---: | :--- | :--- | :--- |
| 1 | [#712](https://github.com/NVIDIA-NeMo/RL/pull/712) | MERGED | 2025-08-19 | **0.9204** | 0.94/0.75/0.87/0.84 | `fsdp2_torchtitan_backend, multimodal_vlm_omni_rl` | `phaseB_domain_floor:06` | feat: GRPO + SFT Dtensor support for multimodal training  |
| 2 | [#4539](https://github.com/NVIDIA-NeMo/RL/pull/4539) | MERGED | 2026-11-06 | **0.8910** | 0.86/0.74/0.76/0.68 | `transfer_queue_buffer, nixl_ipc_p2p_weight_sync` | `phaseA_cold_start_frontier` | feat(data_plane): add NIXL-only RDMA data plane backend (backend |
| 3 | [#4429](https://github.com/NVIDIA-NeMo/RL/pull/4429) | MERGED | 2026-11-04 | **0.8827** | 0.84/0.65/0.86/0.76 | `transfer_queue_buffer, on_policy_distillation_opd, multimodal_vlm_omni_rl` | `phaseA_cold_start_frontier` | feat(gym): support Environment Server tasksets |
| 4 | [#2439](https://github.com/NVIDIA-NeMo/RL/pull/2439) | MERGED | 2026-05-24 | **0.8697** | 0.97/0.79/0.86/0.63 | `transfer_queue_buffer` | `phaseB_domain_floor:07` | feat: data plane transfer queue integration |
| 5 | [#4500](https://github.com/NVIDIA-NeMo/RL/pull/4500) | MERGED | 2026-11-02 | **0.8581** | 0.87/0.78/0.87/0.54 | `transfer_queue_buffer` | `phaseA_cold_start_frontier` | feat(checkpoint): add Gym turn-level rollout recovery |
| 6 | [#3917](https://github.com/NVIDIA-NeMo/RL/pull/3917) | MERGED | 2026-09-07 | **0.8538** | 0.92/0.72/0.80/0.76 | `multimodal_vlm_omni_rl` | `phaseA_cold_start_frontier` | feat(sft): add SFT v2 stage 1 with the Energon multimodal data p |
| 7 | [#3294](https://github.com/NVIDIA-NeMo/RL/pull/3294) | MERGED | 2026-10-18 | **0.8447** | 0.79/0.71/0.87/0.68 | `nixl_ipc_p2p_weight_sync, fp8_fp4_qat_low_precision` | `phaseA_cold_start_frontier` | perf: Reduce MXFP8 refit weight-transfer overheads |
| 8 | [#5153](https://github.com/NVIDIA-NeMo/RL/pull/5153) | MERGED | 2026-11-13 | **0.8384** | 0.80/0.64/0.78/0.68 | `nixl_ipc_p2p_weight_sync, fp8_fp4_qat_low_precision` | `phaseA_cold_start_frontier` | build: bump vllm to 0.33.0 |
| 9 | [#4080](https://github.com/NVIDIA-NeMo/RL/pull/4080) | MERGED | 2026-09-28 | **0.8363** | 0.87/0.74/0.81/0.68 | `nixl_ipc_p2p_weight_sync, fp8_fp4_qat_low_precision` | `phaseA_cold_start_frontier` | build: bump vllm to 0.29.0 |
| 10 | [#4277](https://github.com/NVIDIA-NeMo/RL/pull/4277) | MERGED | 2026-10-15 | **0.8262** | 0.77/0.69/0.79/0.68 | `nixl_ipc_p2p_weight_sync, fsdp2_torchtitan_backend` | `phaseA_cold_start_frontier` | docs(automodel): rename the DTensor backend to Automodel |
| 11 | [#1006](https://github.com/NVIDIA-NeMo/RL/pull/1006) | MERGED | 2025-09-29 | **0.8009** | 0.64/0.70/0.75/0.93 | `on_policy_distillation_opd` | `phaseC_time_floor:T1_early` | feat: add on policy distillation algorithm |
| 12 | [#4105](https://github.com/NVIDIA-NeMo/RL/pull/4105) | MERGED | 2026-09-18 | **0.8007** | 0.78/0.72/0.77/0.76 | `sequence_packing_varlen, multimodal_vlm_omni_rl` | `phaseD_top_arch_score` | feat: add Energon-owned SFT sequence packing |
| 13 | [#3566](https://github.com/NVIDIA-NeMo/RL/pull/3566) | MERGED | 2026-09-19 | **0.8000** | 0.85/0.72/0.75/0.68 | `fp8_fp4_qat_low_precision` | `phaseB_domain_floor:01` | feat: add end-to-end TE NVFP4 training with per-token vLLM rollo |
| 14 | [#3960](https://github.com/NVIDIA-NeMo/RL/pull/3960) | MERGED | 2026-10-19 | **0.7979** | 0.67/0.73/0.88/0.68 | `speculative_decoding_rollout` | `phaseD_top_arch_score` | feat(automodel): speculative decoding draft co-training |
| 15 | [#4818](https://github.com/NVIDIA-NeMo/RL/pull/4818) | MERGED | 2026-11-01 | **0.7916** | 0.88/0.76/0.84/0.44 | `-` | `phaseD_top_arch_score` | feat(loss): add score centering with sampler top-k capture |
| 16 | [#4905](https://github.com/NVIDIA-NeMo/RL/pull/4905) | MERGED | 2026-11-11 | **0.7891** | 0.96/0.67/0.79/0.44 | `-` | `phaseD_top_arch_score` | feat(dynamo)!: serve NeMo RL's own vLLM rollouts through Dynamo' |
| 17 | [#2078](https://github.com/NVIDIA-NeMo/RL/pull/2078) | MERGED | 2026-04-01 | **0.7836** | 0.73/0.72/0.66/0.84 | `speculative_decoding_rollout` | `phaseC_time_floor:T2_mid` | feat: Add Eagle3 online speculative decoding support |
| 18 | [#4506](https://github.com/NVIDIA-NeMo/RL/pull/4506) | MERGED | 2026-11-11 | **0.7699** | 0.91/0.80/0.86/0.33 | `-` | `phaseD_top_arch_score` | feat(checkpoint): recover active vLLM generation prefixes |
| 19 | [#4326](https://github.com/NVIDIA-NeMo/RL/pull/4326) | MERGED | 2026-10-04 | **0.7641** | 0.78/0.80/0.80/0.44 | `-` | `phaseD_top_arch_score` | feat(sc): compute advantages in dedicated and sharded Ray actors |
| 20 | [#4554](https://github.com/NVIDIA-NeMo/RL/pull/4554) | MERGED | 2026-10-27 | **0.7478** | 0.67/0.65/0.64/0.68 | `on_policy_distillation_opd` | `phaseD_top_arch_score` | feat(opd): joint MOPD for vision students with text and vision t |
| 21 | [#4045](https://github.com/NVIDIA-NeMo/RL/pull/4045) | MERGED | 2026-09-21 | **0.7423** | 0.71/0.68/0.71/0.68 | `transfer_queue_buffer, on_policy_distillation_opd` | `phaseD_top_arch_score` | feat(mopd): support multiple teacher checkpoints in full-vocabul |
| 22 | [#4612](https://github.com/NVIDIA-NeMo/RL/pull/4612) | MERGED | 2026-11-19 | **0.7401** | 0.66/0.67/0.82/0.50 | `-` | `phaseD_top_arch_score` | feat(checkpoint): recover router replay across prefixes |
| 23 | [#3494](https://github.com/NVIDIA-NeMo/RL/pull/3494) | MERGED | 2026-08-14 | **0.7396** | 0.74/0.69/0.65/0.76 | `speculative_decoding_rollout, multimodal_vlm_omni_rl` | `phaseD_top_arch_score` | feat(vlm): Nemotron Super Omni GRPO with MTP under context paral |
| 24 | [#2530](https://github.com/NVIDIA-NeMo/RL/pull/2530) | MERGED | 2026-06-10 | **0.7347** | 0.84/0.80/0.83/0.44 | `-` | `phaseD_top_arch_score` | feat: PPO with MCore |
| 25 | [#794](https://github.com/NVIDIA-NeMo/RL/pull/794) | MERGED | 2025-08-25 | **0.7310** | 0.63/0.73/0.68/0.68 | `fsdp2_torchtitan_backend` | `phaseC_time_floor:T1_early` | feat: Create DTensorPolicyWorkerV2 to integrate nemo-automodel a |
| 26 | [#2420](https://github.com/NVIDIA-NeMo/RL/pull/2420) | MERGED | 2026-07-23 | **0.7208** | 0.85/0.78/0.76/0.44 | `-` | `phaseD_top_arch_score` | feat(generation): add TensorRT-LLM rollout backend |
| 27 | [#3266](https://github.com/NVIDIA-NeMo/RL/pull/3266) | MERGED | 2026-07-24 | **0.7113** | 0.79/0.83/0.74/0.44 | `-` | `phaseD_top_arch_score` | feat(sc): setup + entrypoint |
| 28 | [#3932](https://github.com/NVIDIA-NeMo/RL/pull/3932) | MERGED | 2026-10-06 | **0.7086** | 0.68/0.61/0.61/0.68 | `sequence_packing_varlen` | `phaseD_top_arch_score` | perf(sequence-packing): use CPU sequence boundaries |
| 29 | [#4801](https://github.com/NVIDIA-NeMo/RL/pull/4801) | MERGED | 2026-11-25 | **0.7054** | 0.64/0.70/0.70/0.44 | `-` | `phaseD_top_arch_score` | feat(megatron): dynamo switch and per-role engine layouts |
| 30 | [#4979](https://github.com/NVIDIA-NeMo/RL/pull/4979) | MERGED | 2026-11-18 | **0.6875** | 0.88/0.73/0.79/0.25 | `-` | `phaseD_top_arch_score` | feat(dynamo): serve NeMo-Gym through the Dynamo frontend |
| 31 | [#3773](https://github.com/NVIDIA-NeMo/RL/pull/3773) | MERGED | 2026-08-26 | **0.6852** | 0.72/0.70/0.87/0.44 | `-` | `phaseD_top_arch_score` | feat(sc): support PPO in single controller |
| 32 | [#5115](https://github.com/NVIDIA-NeMo/RL/pull/5115) | MERGED | 2026-11-20 | **0.6851** | 0.82/0.58/0.66/0.39 | `-` | `phaseD_top_arch_score` | feat(dynamo)!: Dynamo 1.8 nightly, high session cap, frontends a |
| 33 | [#4124](https://github.com/NVIDIA-NeMo/RL/pull/4124) | MERGED | 2026-10-30 | **0.6844** | 0.94/0.76/0.76/0.25 | `-` | `phaseD_top_arch_score` | feat(cc): reconstruct training segments from ordinary rollout hi |
| 34 | [#4914](https://github.com/NVIDIA-NeMo/RL/pull/4914) | MERGED | 2026-12-03 | **0.6833** | 0.69/0.61/0.79/0.33 | `-` | `phaseB_domain_floor:07` | feat(single-controller): vLLM rollout-only simulator (no_op trai |
| 35 | [#3130](https://github.com/NVIDIA-NeMo/RL/pull/3130) | MERGED | 2026-07-26 | **0.6826** | 0.79/0.73/0.67/0.50 | `-` | `phaseD_top_arch_score` | feat(trtllm): support agentic training for SWE rollout |
| 36 | [#4588](https://github.com/NVIDIA-NeMo/RL/pull/4588) | MERGED | 2026-11-10 | **0.6818** | 0.66/0.75/0.94/0.28 | `-` | `phaseD_top_arch_score` | feat(sc): enable single-controller dynamic sampling |
| 37 | [#2508](https://github.com/NVIDIA-NeMo/RL/pull/2508) | MERGED | 2026-06-09 | **0.6788** | 0.75/0.72/0.76/0.44 | `-` | `phaseD_top_arch_score` | feat(xtoken): cross-tokenizer off-policy distillation |
| 38 | [#1756](https://github.com/NVIDIA-NeMo/RL/pull/1756) | MERGED | 2026-05-05 | **0.6742** | 0.85/0.64/0.71/0.44 | `-` | `phaseC_time_floor:T2_mid` | feat: Adding quantization aware training support with Model-Opti |
| 39 | [#487](https://github.com/NVIDIA-NeMo/RL/pull/487) | MERGED | 2025-06-19 | **0.6738** | 0.80/0.61/0.48/0.68 | `fsdp2_torchtitan_backend` | `phaseC_time_floor:T1_early` | feat: add nsys profiling for for dtensor and vllm workers  |
| 40 | [#1098](https://github.com/NVIDIA-NeMo/RL/pull/1098) | MERGED | 2025-09-22 | **0.6722** | 0.41/0.73/0.72/0.84 | `fully_async_and_staleness` | `phaseC_time_floor:T1_early` | feat: add async RL support |
| 41 | [#1115](https://github.com/NVIDIA-NeMo/RL/pull/1115) | MERGED | 2025-10-01 | **0.6338** | 0.46/0.66/0.69/0.76 | `multimodal_vlm_omni_rl` | `phaseC_time_floor:T1_early` | feat: VLM support via megatron backend |
| 42 | [#2188](https://github.com/NVIDIA-NeMo/RL/pull/2188) | MERGED | 2026-04-04 | **0.6303** | 0.66/0.61/0.79/0.44 | `-` | `phaseC_time_floor:T2_mid` | feat: Add YaRN rope scaling support on Magatron-Bridge |
| 43 | [#1506](https://github.com/NVIDIA-NeMo/RL/pull/1506) | MERGED | 2025-12-13 | **0.6124** | 0.87/0.74/0.81/0.25 | `-` | `phaseC_time_floor:T2_mid` | refactor: refactor env and data processor & add nemotron super 4 |
| 44 | [#2036](https://github.com/NVIDIA-NeMo/RL/pull/2036) | MERGED | 2026-03-19 | **0.5954** | 0.52/0.75/0.72/0.44 | `-` | `phaseC_time_floor:T2_mid` | feat: Add chunked linear ce loss function from hidden states |
| 45 | [#1920](https://github.com/NVIDIA-NeMo/RL/pull/1920) | MERGED | 2026-03-02 | **0.5844** | 0.71/0.78/0.72/0.25 | `-` | `phaseC_time_floor:T2_mid` | refactor: refactor loss function |

## 二、1-to-N RFC 与多方案竞标对照组（Top 12）

### Issue [#5044](https://github.com/NVIDIA-NeMo/RL/issues/5044) · SingleController parity with legacy GRPO/PPO: remaining features and validation gaps (15 PRs)
- **[MERGED]** [#5282](https://github.com/NVIDIA-NeMo/RL/pull/5282) (2026-11-18, core=2, threads=10) — feat(single-controller): run SGLang generation on the SingleController
- **[MERGED]** [#5514](https://github.com/NVIDIA-NeMo/RL/pull/5514) (2026-12-02, core=3, threads=4) — fix(single-controller): wire fused linear logprobs into the SC loss
- **[MERGED]** [#5098](https://github.com/NVIDIA-NeMo/RL/pull/5098) (2026-11-05, core=8, threads=3) — feat(gym): do not capture tokens for validation rollouts
- **[MERGED]** [#5528](https://github.com/NVIDIA-NeMo/RL/pull/5528) (2026-12-02, core=0, threads=0) — test: validate SingleController init from pretrained Bridge/MLM checkpoints
- **[OPEN]** [#5262](https://github.com/NVIDIA-NeMo/RL/pull/5262) (2026-11-17, core=6, threads=11) — feat(sc): per-token NVFP4 vLLM rollout on SingleController
- **[OPEN]** [#5423](https://github.com/NVIDIA-NeMo/RL/pull/5423) (2026-11-24, core=13, threads=8) — feat(sc): add GRPO training-time validation
- **[OPEN]** [#5301](https://github.com/NVIDIA-NeMo/RL/pull/5301) (2026-11-19, core=6, threads=7) — feat(sc): support GDPO on the SingleController path
- **[OPEN]** [#5357](https://github.com/NVIDIA-NeMo/RL/pull/5357) (2026-11-21, core=9, threads=2) — feat(sc): support GDPO with token capture on the SingleController path
### Issue [#2625](https://github.com/NVIDIA-NeMo/RL/issues/2625) · [Single Controller / Async RL] cleanup tracking issue (9 PRs)
- **[MERGED]** [#3773](https://github.com/NVIDIA-NeMo/RL/pull/3773) (2026-08-23, core=18, threads=29) — feat(sc): support PPO in single controller
- **[MERGED]** [#3266](https://github.com/NVIDIA-NeMo/RL/pull/3266) (2026-07-17, core=14, threads=22) — feat(sc): setup + entrypoint
- **[MERGED]** [#3219](https://github.com/NVIDIA-NeMo/RL/pull/3219) (2026-07-15, core=4, threads=10) — feat(sc): rollout path — TQReplayBuffer, rollout_manager, _rollout_pump
- **[MERGED]** [#5410](https://github.com/NVIDIA-NeMo/RL/pull/5410) (2026-11-23, core=14, threads=8) — feat(telemetry): tee the FLOP tracker's output to OTel
- **[MERGED]** [#4410](https://github.com/NVIDIA-NeMo/RL/pull/4410) (2026-10-01, core=2, threads=1) — feat(ppo): enable ready-first full-batch scheduling
- **[OPEN]** [#3813](https://github.com/NVIDIA-NeMo/RL/pull/3813) (2026-08-25, core=3, threads=4) — feat(sc): support drop_incomplete_targets_on_restore in in_order
- **[CLOSED]** [#3962](https://github.com/NVIDIA-NeMo/RL/pull/3962) (2026-09-02, core=9, threads=0) — feat(sc): support multi-reward GDPO rollouts
- **[CLOSED]** [#3963](https://github.com/NVIDIA-NeMo/RL/pull/3963) (2026-09-02, core=5, threads=0) — feat(sc): stream PPO actor and critic minibatches
### Issue [#4246](https://github.com/NVIDIA-NeMo/RL/issues/4246) · Support DeepSeek V4.1 Flash (7 PRs)
- **[MERGED]** [#4873](https://github.com/NVIDIA-NeMo/RL/pull/4873) (2026-10-23, core=0, threads=0) — feat(recipes): add an H100 (8x8) DAPO recipe for DeepSeek V4.1 Flash
- **[MERGED]** [#4874](https://github.com/NVIDIA-NeMo/RL/pull/4874) (2026-10-23, core=1, threads=0) — perf(vllm): read frozen Engram tables with buffered bulk reads
- **[OPEN]** [#4876](https://github.com/NVIDIA-NeMo/RL/pull/4876) (2026-10-23, core=2, threads=4) — feat(automodel): make the process-group timeout configurable
- **[OPEN]** [#4228](https://github.com/NVIDIA-NeMo/RL/pull/4228) (2026-09-21, core=29, threads=0) — feat(model): add DeepSeek V4.1 Flash support
- **[OPEN]** [#5064](https://github.com/NVIDIA-NeMo/RL/pull/5064) (2026-11-04, core=26, threads=0) — feat(recipes): async non-colocated DAPO recipe for DeepSeek V4.1 Flash (GB200)
- **[OPEN]** [#5070](https://github.com/NVIDIA-NeMo/RL/pull/5070) (2026-11-04, core=1, threads=0) — feat(grpo): print the mean generation length in the async GRPO step summary
- **[OPEN]** [#5087](https://github.com/NVIDIA-NeMo/RL/pull/5087) (2026-11-05, core=26, threads=0) — fix(dtensor): stage CPU-offloaded shards per tensor in the collective refit
### Issue [#2124](https://github.com/NVIDIA-NeMo/RL/issues/2124) · Many layers missing when converting GPTOSS Megatron checkpoint to HF format (4 PRs)
- **[MERGED]** [#2202](https://github.com/NVIDIA-NeMo/RL/pull/2202) (2026-04-03, core=0, threads=0) — feat: support override HF model name in convert_megatron_to_hf
- **[OPEN]** [#3407](https://github.com/NVIDIA-NeMo/RL/pull/3407) (2026-07-29, core=7, threads=1) — feat(nemo-gym): train on rollouts from external agent harnesses
- **[CLOSED]** [#3421](https://github.com/NVIDIA-NeMo/RL/pull/3421) (2026-07-30, core=25, threads=0) — feat(sc): gate-authoritative token capture for async Gym rollouts (token-in/token-out
- **[CLOSED]** [#3455](https://github.com/NVIDIA-NeMo/RL/pull/3455) (2026-07-31, core=25, threads=0) — feat(sc): gate-authoritative token capture on the Gym tokidcap stack
### Issue [#1597](https://github.com/NVIDIA-NeMo/RL/issues/1597) · LoRa DTensor GPRO (5 PRs)
- **[MERGED]** [#1797](https://github.com/NVIDIA-NeMo/RL/pull/1797) (2026-01-20, core=1, threads=4) — feat: Support lora in dtensor grpo workflow by merging weight
- **[CLOSED]** [#1748](https://github.com/NVIDIA-NeMo/RL/pull/1748) (2026-01-09, core=12, threads=21) — feat: Support lora in dtensor grpo workflow[1/3]: sync and colocated setup
- **[CLOSED]** [#1702](https://github.com/NVIDIA-NeMo/RL/pull/1702) (2025-12-28, core=14, threads=0) — feat: Support lora for grpo workflow
- **[CLOSED]** [#1751](https://github.com/NVIDIA-NeMo/RL/pull/1751) (2026-01-09, core=13, threads=0) — feat: Support lora in dtensor grpo workflow[2/3]: sync and non-colocated setup
- **[CLOSED]** [#1752](https://github.com/NVIDIA-NeMo/RL/pull/1752) (2026-01-09, core=3, threads=0) — feat: Support lora in dtensor grpo workflow[3/3]: async vllm
### Issue [#2229](https://github.com/NVIDIA-NeMo/RL/issues/2229) · Expose hardcoded Megatron infrastructure parameters to user config (5 PRs)
- **[MERGED]** [#4481](https://github.com/NVIDIA-NeMo/RL/pull/4481) (2026-10-05, core=4, threads=6) — fix(megatron): make the NCCL collective timeout configurable
- **[OPEN]** [#4876](https://github.com/NVIDIA-NeMo/RL/pull/4876) (2026-10-23, core=2, threads=4) — feat(automodel): make the process-group timeout configurable
- **[OPEN]** [#2230](https://github.com/NVIDIA-NeMo/RL/pull/2230) (2026-04-08, core=2, threads=2) — Expose hardcoded Megatron infrastructure parameters to user config
- **[CLOSED]** [#2390](https://github.com/NVIDIA-NeMo/RL/pull/2390) (2026-05-04, core=2, threads=0) — feat(megatron): expose hardcoded infrastructure params to user config
- **[CLOSED]** [#2391](https://github.com/NVIDIA-NeMo/RL/pull/2391) (2026-05-04, core=2, threads=0) — feat(megatron): expose checkpoint parallelism and RNG knobs
### Issue [#5482](https://github.com/NVIDIA-NeMo/RL/issues/5482) · Async GRPO: generation, a model-judged reward and training on separate GPUs wait for  (7 PRs)
- **[OPEN]** [#5546](https://github.com/NVIDIA-NeMo/RL/pull/5546) (2026-12-04, core=2, threads=0) — perf: await environment steps in async rollouts instead of threads
- **[OPEN]** [#5547](https://github.com/NVIDIA-NeMo/RL/pull/5547) (2026-12-04, core=4, threads=0) — perf(rollouts): yield each native prompt group as soon as it finishes
- **[OPEN]** [#5548](https://github.com/NVIDIA-NeMo/RL/pull/5548) (2026-12-04, core=1, threads=0) — perf(grpo): write the async train data log on its own thread
- **[OPEN]** [#5549](https://github.com/NVIDIA-NeMo/RL/pull/5549) (2026-12-04, core=6, threads=0) — perf(grpo): let async refits proceed while rewards are still scored
- **[OPEN]** [#5550](https://github.com/NVIDIA-NeMo/RL/pull/5550) (2026-12-04, core=2, threads=0) — feat(environments): let environments report the load of their services
- **[OPEN]** [#5551](https://github.com/NVIDIA-NeMo/RL/pull/5551) (2026-12-04, core=6, threads=0) — feat(rollouts): time environment steps and the async reward tail
- **[OPEN]** [#5552](https://github.com/NVIDIA-NeMo/RL/pull/5552) (2026-12-04, core=8, threads=0) — feat(grpo): report idle generation and train data log waits
### Issue [#1973](https://github.com/NVIDIA-NeMo/RL/issues/1973) · NGC v0.5.0 container LD_LIBRARY_PATH missing /opt/amazon/aws-ofi-nccl/lib (NCCL falls (2 PRs)
- **[MERGED]** [#2585](https://github.com/NVIDIA-NeMo/RL/pull/2585) (2026-05-27, core=0, threads=0) — fix(docker): set LD_LIBRARY_PATH for AWS EFA OFI plugin discovery
- **[CLOSED]** [#2410](https://github.com/NVIDIA-NeMo/RL/pull/2410) (2026-05-05, core=0, threads=0) — deps: re-export LD_LIBRARY_PATH for AWS EFA OFI discovery
### Issue [#578](https://github.com/NVIDIA-NeMo/RL/issues/578) · [Epic] NeMo-Automodel integration (5 PRs)
- **[MERGED]** [#1023](https://github.com/NVIDIA-NeMo/RL/pull/1023) (2025-08-29, core=8, threads=33) — feat: Implement safetensors checkpointing format support using nemo-automodel
- **[MERGED]** [#794](https://github.com/NVIDIA-NeMo/RL/pull/794) (2025-07-29, core=9, threads=15) — feat: Create DTensorPolicyWorkerV2 to integrate nemo-automodel apis
- **[MERGED]** [#622](https://github.com/NVIDIA-NeMo/RL/pull/622) (2025-07-07, core=0, threads=0) — feat: add flash-attn==2.7.4.post1 to backend dependencies
- **[CLOSED]** [#1073](https://github.com/NVIDIA-NeMo/RL/pull/1073) (2025-09-05, core=9, threads=10) — feat: Configure the use liger-kernel from Automodel apis
- **[CLOSED]** [#649](https://github.com/NVIDIA-NeMo/RL/pull/649) (2025-07-11, core=4, threads=3) — feat: Add automodel repo as a submodule and migrate corresponding api calls 
### Issue [#1675](https://github.com/NVIDIA-NeMo/RL/issues/1675) · Use `dataclass` instead of `TypedDict` for config (4 PRs)
- **[MERGED]** [#4278](https://github.com/NVIDIA-NeMo/RL/pull/4278) (2026-09-27, core=9, threads=12) — refactor(utils): migrate logger configs to BaseModel
- **[MERGED]** [#3916](https://github.com/NVIDIA-NeMo/RL/pull/3916) (2026-08-30, core=14, threads=7) — refactor(distributed): migrate ClusterConfig from TypedDict to BaseModel
- **[MERGED]** [#2650](https://github.com/NVIDIA-NeMo/RL/pull/2650) (2026-05-31, core=0, threads=0) — docs: update docs for TypedDict → BaseModel/dataclass
- **[CLOSED]** [#4152](https://github.com/NVIDIA-NeMo/RL/pull/4152) (2026-09-16, core=15, threads=11) — refactor(utils): migrate checkpointing configs to BaseModel
### Issue [#945](https://github.com/NVIDIA-NeMo/RL/issues/945) · Refit Performance for Large MoE Models (3 PRs)
- **[MERGED]** [#1267](https://github.com/NVIDIA-NeMo/RL/pull/1267) (2025-10-03, core=12, threads=21) — feat: refit refactoring with zmq and overlapping
- **[MERGED]** [#1341](https://github.com/NVIDIA-NeMo/RL/pull/1341) (2025-10-11, core=9, threads=6) — fix: Fix policy worker placement when using unified placement group
- **[CLOSED]** [#1417](https://github.com/NVIDIA-NeMo/RL/pull/1417) (2025-10-23, core=2, threads=0) — feat: Output buffer cache in megatron->hf generator
### Issue [#1968](https://github.com/NVIDIA-NeMo/RL/issues/1968) · skip_reference_policy_logprobs_calculation=true crashes training with RuntimeError /  (2 PRs)
- **[MERGED]** [#2443](https://github.com/NVIDIA-NeMo/RL/pull/2443) (2026-05-08, core=2, threads=1) — fix: fix skip_reference_policy_logprobs_calculation and skip_prev_logprobs
- **[CLOSED]** [#2174](https://github.com/NVIDIA-NeMo/RL/pull/2174) (2026-03-30, core=5, threads=0) — fix: skip_reference_policy_logprobs_calculation=true crashes training

## 三、架构墓地 / 被淘汰或大规模替换设计（Top 15）

| PR | 状态 | 日期 | 删/增行数 | 墓地原因 | 标题 |
| :--- | :---: | :---: | --: | :--- | :--- |
| [#5302](https://github.com/NVIDIA-NeMo/RL/pull/5302) | MERGED | 2026-11-19 | -1374/+330 | `revert_title,deprecation_or_removal_title,mass_deletion` | revert: undo the 21 data-plane commits pushed to main by mistake |
| [#973](https://github.com/NVIDIA-NeMo/RL/pull/973) | MERGED | 2025-08-25 | -604/+35 | `revert_title,deprecation_or_removal_title,mass_deletion` | revert: "feat: GSPO" |
| [#4198](https://github.com/NVIDIA-NeMo/RL/pull/4198) | MERGED | 2026-09-23 | -3646/+235 | `deprecation_or_removal_title,mass_deletion` | refactor(dtensor): remove the DTensor v1 policy worker |
| [#475](https://github.com/NVIDIA-NeMo/RL/pull/475) | MERGED | 2025-06-04 | -112/+33 | `revert_title,deprecation_or_removal_title` | fix: Revert "Merge remote-tracking branch 'origin/main' into sahilj/parall… |
| [#2658](https://github.com/NVIDIA-NeMo/RL/pull/2658) | MERGED | 2026-06-01 | -94/+6 | `revert_title,deprecation_or_removal_title` | revert: Discard weight when finish generation in the main loop (#2495) |
| [#3218](https://github.com/NVIDIA-NeMo/RL/pull/3218) | MERGED | 2026-07-16 | -14/+8 | `revert_title,deprecation_or_removal_title` | fix: revert max_concurrency and label fast |
| [#1296](https://github.com/NVIDIA-NeMo/RL/pull/1296) | MERGED | 2025-10-07 | -1/+1 | `revert_title,deprecation_or_removal_title` | chore: Revert "chore: 0.4.0.rc0 -> 0.4.0 (#1285)" |
| [#4905](https://github.com/NVIDIA-NeMo/RL/pull/4905) | MERGED | 2026-11-11 | -12506/+2951 | `mass_deletion` | feat(dynamo)!: serve NeMo RL's own vLLM rollouts through Dynamo's backend S |
| [#3286](https://github.com/NVIDIA-NeMo/RL/pull/3286) | MERGED | 2026-10-21 | -1448/+7583 | `deprecation_or_removal_title` | feat(xtoken): replace DP token alignment with offset-based cluster alignmen |
| [#5433](https://github.com/NVIDIA-NeMo/RL/pull/5433) | MERGED | 2026-12-02 | -7256/+339 | `mass_deletion` | refactor(grpo): remove grpo_sync and the non-SC data plane path |
| [#905](https://github.com/NVIDIA-NeMo/RL/pull/905) | MERGED | 2025-08-30 | -2831/+1517 | `deprecation_or_removal_title` | feat: Migration from NeMo Tron to Megatron Bridge  |
| [#3799](https://github.com/NVIDIA-NeMo/RL/pull/3799) | MERGED | 2026-08-31 | -1967/+2085 | `deprecation_or_removal_title` | fix(vllm): replace fastokens-b10 with fastokens |
| [#614](https://github.com/NVIDIA-NeMo/RL/pull/614) | MERGED | 2025-07-08 | -2610/+83 | `mass_deletion` | refactor: remove fsdp1 path |
| [#454](https://github.com/NVIDIA-NeMo/RL/pull/454) | MERGED | 2025-06-09 | -1848/+558 | `mass_deletion` | fix(chore): bump vllm, TE, ray, torch + more performant cuda base |
| [#3665](https://github.com/NVIDIA-NeMo/RL/pull/3665) | MERGED | 2026-08-19 | -72/+2136 | `deprecation_or_removal_title` | feat(sc): tolerate and replace dropped rollouts in the SingleController |
