> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 架构演进精读清单：`verl` (`verl-project/verl`)

- **入选主线 PR 数**: 45（来自 5985 总 PR，压缩比 **133.0:1**）
- **覆盖时间段**: T1_early=6 | T2_mid=10 | T3_recent=29

## 一、主线架构演进 Top 清单（按 `arch_score` 排序）

| # | PR | 状态 | 日期 | 总分 | Impact/Surv/Cons/Diff | 命中概念 | 入选理由 | 标题 |
| --: | :--- | :---: | :---: | --: | :---: | :--- | :--- | :--- |
| 1 | [#7971](https://github.com/verl-project/verl/pull/7971) | MERGED | 2026-11-02 | **0.9598** | 0.92/0.77/0.97/0.68 | `fp8_fp4_qat_low_precision` | `phaseA_cold_start_frontier` | [megatron, vllm, env] feat: add native NVFP4 training and rollou |
| 2 | [#8968](https://github.com/verl-project/verl/pull/8968) | MERGED | 2026-12-02 | **0.9272** | 0.96/0.69/0.68/0.76 | `multimodal_vlm_omni_rl` | `phaseA_cold_start_frontier` | [BREAKING][fsdp, veomni, model] refactor: modularize transformer |
| 3 | [#8395](https://github.com/verl-project/verl/pull/8395) | MERGED | 2026-11-27 | **0.9103** | 0.91/0.75/0.72/0.68 | `server_mode_rollout, nixl_ipc_p2p_weight_sync, fp8_fp4_qat_low_precision` | `phaseA_cold_start_frontier` | [ckpt, megatron, rollout, vllm, ci, doc] feat: sharded_nixl chec |
| 4 | [#8780](https://github.com/verl-project/verl/pull/8780) | MERGED | 2026-11-26 | **0.9083** | 0.89/0.73/0.76/0.68 | `server_mode_rollout, delta_incremental_weight_sync, nixl_ipc_p2p_weight_sync` | `phaseA_cold_start_frontier` | [vllm, rollout] refactor: refit through vLLM reload lifecycle, d |
| 5 | [#8287](https://github.com/verl-project/verl/pull/8287) | MERGED | 2026-10-19 | **0.9057** | 0.92/0.79/0.79/0.68 | `fully_async_and_staleness, fp8_fp4_qat_low_precision` | `phaseA_cold_start_frontier` | [BREAKING][megatron, vllm, sglang, rollout, doc] refactor: unify |
| 6 | [#6974](https://github.com/verl-project/verl/pull/6974) | MERGED | 2026-07-16 | **0.8892** | 0.91/0.73/0.88/0.84 | `delta_incremental_weight_sync, nixl_ipc_p2p_weight_sync` | `phaseB_domain_floor:02` | [ckpt,rollout] feat: sharded delta weight sync over NCCL for dis |
| 7 | [#5041](https://github.com/verl-project/verl/pull/5041) | MERGED | 2026-03-21 | **0.8854** | 0.92/0.81/0.75/0.77 | `fully_async_and_staleness, on_policy_distillation_opd` | `phaseC_time_floor:T2_mid` | [fsdp,megatron,vllm,trainer,algo] feat: On-Policy Distillation  |
| 8 | [#8625](https://github.com/verl-project/verl/pull/8625) | MERGED | 2026-11-16 | **0.8833** | 0.82/0.75/0.78/0.68 | `fully_async_and_staleness` | `phaseA_cold_start_frontier` | [BREAKING][trainer, recipe, ci, doc] refactor: remove V0 trainer |
| 9 | [#8926](https://github.com/verl-project/verl/pull/8926) | MERGED | 2026-12-01 | **0.8456** | 0.85/0.62/0.60/0.76 | `multimodal_vlm_omni_rl` | `phaseA_cold_start_frontier` | [BREAKING][cfg, hardware, training_utils] feat: enable hardware- |
| 10 | [#8654](https://github.com/verl-project/verl/pull/8654) | MERGED | 2026-11-13 | **0.8370** | 0.89/0.55/0.70/0.76 | `multimodal_vlm_omni_rl` | `phaseA_cold_start_frontier` | [perf, fsdp, megatron, veomni] feat: add TileLang fused linear c |
| 11 | [#5401](https://github.com/verl-project/verl/pull/5401) | MERGED | 2026-04-10 | **0.8287** | 0.93/0.77/0.88/0.54 | `transfer_queue_buffer` | `phaseD_top_arch_score` | [trainer] feat: add new trainer with TranferQueue |
| 12 | [#109](https://github.com/verl-project/verl/pull/109) | MERGED | 2025-01-18 | **0.8152** | 0.88/0.55/0.70/1.00 | `multimodal_vlm_omni_rl` | `phaseC_time_floor:T1_early` | [misc][Long Context] feat: support ulysses for long context trai |
| 13 | [#4211](https://github.com/verl-project/verl/pull/4211) | MERGED | 2025-11-24 | **0.8077** | 0.87/0.77/0.72/0.68 | `fsdp2_torchtitan_backend` | `phaseC_time_floor:T2_mid` | [trainer] feat: refactor workers with model engine |
| 14 | [#5051](https://github.com/verl-project/verl/pull/5051) | MERGED | 2026-02-20 | **0.8048** | 0.79/0.80/0.85/0.68 | `fsdp2_torchtitan_backend` | `phaseC_time_floor:T2_mid` | [trainer] feat: Add Torchtitan as alternative training engine |
| 15 | [#6804](https://github.com/verl-project/verl/pull/6804) | MERGED | 2026-08-14 | **0.8042** | 0.70/0.70/0.75/0.91 | `tito_token_continuity, multimodal_vlm_omni_rl` | `phaseD_top_arch_score` | [BREAKING][rollout] feat: Add Multimodal Continuous Token |
| 16 | [#8096](https://github.com/verl-project/verl/pull/8096) | MERGED | 2026-12-02 | **0.8005** | 0.71/0.55/0.62/0.76 | `fsdp2_torchtitan_backend, multimodal_vlm_omni_rl` | `phaseD_top_arch_score` | [fsdp, model] fix: run fused LM heads through FSDP2 hooks |
| 17 | [#8010](https://github.com/verl-project/verl/pull/8010) | MERGED | 2026-10-01 | **0.7838** | 0.87/0.76/0.80/0.47 | `server_mode_rollout, train_infer_mismatch_tis_top` | `phaseD_top_arch_score` | [rollout, vllm, algo, fsdp, trainer, doc] feat: score centering  |
| 18 | [#2345](https://github.com/verl-project/verl/pull/2345) | MERGED | 2025-07-08 | **0.7812** | 0.79/0.78/0.67/0.76 | `agent_sandbox_harness` | `phaseC_time_floor:T1_early` | [misc] feat: trace rollout generation and tool calls using weave |
| 19 | [#5031](https://github.com/verl-project/verl/pull/5031) | MERGED | 2026-01-27 | **0.7780** | 0.87/0.73/0.69/0.68 | `transfer_queue_buffer, nixl_ipc_p2p_weight_sync` | `phaseC_time_floor:T2_mid` | [ckpt] feat: add CheckpointEngineManager |
| 20 | [#8961](https://github.com/verl-project/verl/pull/8961) | OPEN | 2026-12-02 | **0.7699** | 0.88/0.50/0.76/0.47 | `server_mode_rollout, train_infer_mismatch_tis_top` | `phaseD_top_arch_score` | [algo, trainer, rollout, cfg, doc] feat: add learner-recomputed  |
| 21 | [#6779](https://github.com/verl-project/verl/pull/6779) | MERGED | 2026-06-22 | **0.7639** | 0.80/0.76/0.68/0.62 | `tito_token_continuity` | `phaseD_top_arch_score` | [rollout] feat: add Continuous Token for Agentic Rollout |
| 22 | [#7855](https://github.com/verl-project/verl/pull/7855) | MERGED | 2026-10-20 | **0.7609** | 0.61/0.64/0.87/0.68 | `on_policy_distillation_opd` | `phaseD_top_arch_score` | [algo, fsdp, megatron, veomni] feat: add tail-aware top-k KL for |
| 23 | [#6051](https://github.com/verl-project/verl/pull/6051) | MERGED | 2026-04-20 | **0.7551** | 0.70/0.73/0.81/0.68 | `server_mode_rollout, fully_async_and_staleness, on_policy_distillation_opd` | `phaseD_top_arch_score` | [trainer,cfg,rollout,algo] feat: Multi-Teacher OPD |
| 24 | [#8825](https://github.com/verl-project/verl/pull/8825) | MERGED | 2026-11-26 | **0.7514** | 0.73/0.68/0.70/0.50 | `-` | `phaseD_top_arch_score` | [veomni, rollout] feat: stream frozen Engram/PLE weights from sa |
| 25 | [#6086](https://github.com/verl-project/verl/pull/6086) | MERGED | 2026-06-04 | **0.7469** | 0.93/0.77/0.76/0.47 | `server_mode_rollout` | `phaseB_domain_floor:07` | [hardware] feat: add platform abstraction layer and plugin-based |
| 26 | [#1026](https://github.com/verl-project/verl/pull/1026) | MERGED | 2025-05-02 | **0.7413** | 0.62/0.67/0.70/0.84 | `fsdp2_torchtitan_backend` | `phaseC_time_floor:T1_early` | [fsdp] feat: support fsdp2 training and inference in fsdp_worker |
| 27 | [#4632](https://github.com/verl-project/verl/pull/4632) | MERGED | 2026-01-24 | **0.7382** | 0.63/0.68/0.74/0.77 | `server_mode_rollout, lora_online_serving_rl` | `phaseC_time_floor:T2_mid` | [megatron] feat: LoRA adapter only refit (TensorLoRARequest) |
| 28 | [#3984](https://github.com/verl-project/verl/pull/3984) | MERGED | 2025-11-07 | **0.7322** | 0.67/0.75/0.80/0.62 | `train_infer_mismatch_tis_top` | `phaseD_top_arch_score` | [BREAKING][algo] feat: Rollout Correction for General Off-Policy |
| 29 | [#6710](https://github.com/verl-project/verl/pull/6710) | MERGED | 2026-06-12 | **0.7308** | 0.83/0.67/0.61/0.68 | `fully_async_and_staleness, transfer_queue_buffer` | `phaseD_top_arch_score` | [trainer] feat: add unify trainer abstraction for sync and async |
| 30 | [#4063](https://github.com/verl-project/verl/pull/4063) | MERGED | 2025-11-25 | **0.7235** | 0.88/0.74/0.86/0.44 | `-` | `phaseD_top_arch_score` | [megatron] feat: Integrate Megatron-Bridge and support LoRA/PEFT |
| 31 | [#8026](https://github.com/verl-project/verl/pull/8026) | MERGED | 2026-11-11 | **0.7229** | 0.64/0.64/0.84/0.50 | `-` | `phaseD_top_arch_score` | [fsdp, trainer, cfg, doc, tests] feat: batch-invariant actor for |
| 32 | [#8578](https://github.com/verl-project/verl/pull/8578) | OPEN | 2026-11-06 | **0.7179** | 0.75/0.50/0.69/0.54 | `transfer_queue_buffer` | `phaseD_top_arch_score` | [trainer, rollout] feat: share prompt preprocessing and Transfer |
| 33 | [#4320](https://github.com/verl-project/verl/pull/4320) | MERGED | 2026-01-21 | **0.7171** | 0.86/0.70/0.79/0.47 | `server_mode_rollout` | `phaseB_domain_floor:07` | [perf] feat: verl profiler system support Agent Loop scenario an |
| 34 | [#7181](https://github.com/verl-project/verl/pull/7181) | MERGED | 2026-07-31 | **0.7138** | 0.71/0.69/0.51/0.84 | `delta_incremental_weight_sync, nixl_ipc_p2p_weight_sync` | `phaseD_top_arch_score` | [megatron] feat: delta_sharded on Megatron-Bridge param mappings |
| 35 | [#1037](https://github.com/verl-project/verl/pull/1037) | MERGED | 2025-04-29 | **0.7120** | 0.90/0.61/0.86/0.50 | `-` | `phaseC_time_floor:T1_early` | [sglang] feat: Add SGLang async multi-turn rollout with tool sup |
| 36 | [#4981](https://github.com/verl-project/verl/pull/4981) | MERGED | 2026-01-29 | **0.7117** | 0.70/0.57/0.58/0.84 | `speculative_decoding_rollout` | `phaseD_top_arch_score` | [megatron] feat: Support MTP training in SFT  |
| 37 | [#1769](https://github.com/verl-project/verl/pull/1769) | MERGED | 2025-06-06 | **0.7090** | 0.50/0.72/0.79/0.84 | `fully_async_and_staleness` | `phaseC_time_floor:T1_early` | [rollout] feat: ChatScheduler requests sglang fully async |
| 38 | [#8827](https://github.com/verl-project/verl/pull/8827) | OPEN | 2026-11-24 | **0.6979** | 0.91/0.50/0.61/0.44 | `-` | `phaseD_top_arch_score` | [trainer, rollout, vllm] feat: transfer teacher hidden states fo |
| 39 | [#8983](https://github.com/verl-project/verl/pull/8983) | OPEN | 2026-12-03 | **0.6956** | 0.64/0.50/0.74/0.47 | `train_infer_mismatch_tis_top` | `phaseD_top_arch_score` | [BREAKING][algo, fsdp, megatron, cfg, doc] feat: score centering |
| 40 | [#6432](https://github.com/verl-project/verl/pull/6432) | MERGED | 2026-05-25 | **0.6937** | 0.78/0.68/0.50/0.68 | `server_mode_rollout, speculative_decoding_rollout` | `phaseD_top_arch_score` | [megatron,rollout] fix: align MTP loss and rollout metrics |
| 41 | [#8300](https://github.com/verl-project/verl/pull/8300) | OPEN | 2026-10-20 | **0.6915** | 0.86/0.50/0.74/0.44 | `-` | `phaseD_top_arch_score` | [fsdp, perf, trainer] feat: shared-prefix packing for the FSDP e |
| 42 | [#5599](https://github.com/verl-project/verl/pull/5599) | MERGED | 2026-07-21 | **0.6888** | 0.60/0.68/0.71/0.68 | `speculative_decoding_rollout` | `phaseD_top_arch_score` | [megatron] fix: Qwen3.5 LoRA & MTP support (with Megatron-Bridge |
| 43 | [#4072](https://github.com/verl-project/verl/pull/4072) | MERGED | 2025-12-19 | **0.6770** | 0.74/0.78/0.70/0.44 | `-` | `phaseD_top_arch_score` | [trainer] feat: Implemented VeomniEngine as a alternative traini |
| 44 | [#2194](https://github.com/verl-project/verl/pull/2194) | MERGED | 2025-07-09 | **0.6709** | 0.84/0.69/0.71/0.44 | `-` | `phaseB_domain_floor:07` | [perf] feat: add npu profiler for FSDP backend |
| 45 | [#8463](https://github.com/verl-project/verl/pull/8463) | MERGED | 2026-11-04 | **0.6655** | 0.66/0.61/0.67/0.47 | `tito_token_continuity` | `phaseD_top_arch_score` | [rollout] feat: check Continuous Token merges against the chat t |

## 二、1-to-N RFC 与多方案竞标对照组（Top 12）

### Issue [#8186](https://github.com/verl-project/verl/issues/8186) · [roadmap] verl 26Q4 roadmap (7 PRs)
- **[MERGED]** [#8330](https://github.com/verl-project/verl/pull/8330) (2026-10-22, core=4, threads=3) — [veomni] feat: expose low-precision ReduceScatter communication
- **[MERGED]** [#8329](https://github.com/verl-project/verl/pull/8329) (2026-10-22, core=1, threads=1) — [megatron, ci] fix: honor module ignore patterns in ModelOpt QAT
- **[OPEN]** [#8899](https://github.com/verl-project/verl/pull/8899) (2026-11-28, core=8, threads=20) — [rollout, sglang, cfg, doc, tests] feat: support SGLang rollout for score centering
- **[OPEN]** [#8961](https://github.com/verl-project/verl/pull/8961) (2026-12-02, core=20, threads=11) — [algo, trainer, rollout, cfg, doc] feat: add learner-recomputed truncation support al
- **[OPEN]** [#8602](https://github.com/verl-project/verl/pull/8602) (2026-11-08, core=16, threads=9) — [rollout, vllm, trainer] feat: offload partial KV during colocated training
- **[OPEN]** [#8273](https://github.com/verl-project/verl/pull/8273) (2026-10-18, core=12, threads=3) — [vllm, rollout, ckpt] feat: preserve requests across weight updates
- **[CLOSED]** [#8224](https://github.com/verl-project/verl/pull/8224) (2026-10-13, core=2, threads=2) — [rollout] guard delta-loader masked copy to model param/buffer storage (part of #7060
### Issue [#7060](https://github.com/verl-project/verl/issues/7060) · [Tracking] Sharded delta weight sync (delta_sharded): roadmap & known issues (7 PRs)
- **[MERGED]** [#7144](https://github.com/verl-project/verl/pull/7144) (2026-07-25, core=9, threads=0) — [ckpt, fsdp] feat: sharded delta block placements + backend-owned HF export (engine c
- **[MERGED]** [#7181](https://github.com/verl-project/verl/pull/7181) (2026-07-28, core=8, threads=0) — [megatron] feat: delta_sharded on Megatron-Bridge param mappings (TP+EP, hybrid-Mamba
- **[MERGED]** [#7223](https://github.com/verl-project/verl/pull/7223) (2026-08-01, core=2, threads=0) — [megatron] feat: PP/VPP support for the steady delta export
- **[CLOSED]** [#8272](https://github.com/verl-project/verl/pull/8272) (2026-10-17, core=13, threads=8) — [ckpt, rollout, vllm] feat: support delta weight sync on Ascend NPU (HCCL transport)
- **[CLOSED]** [#7080](https://github.com/verl-project/verl/pull/7080) (2026-07-16, core=11, threads=3) — [ckpt,trainer] feat: block-placement sharded delta sync + Automodel FSDP2+EP support
- **[CLOSED]** [#8224](https://github.com/verl-project/verl/pull/8224) (2026-10-13, core=2, threads=2) — [rollout] guard delta-loader masked copy to model param/buffer storage (part of #7060
- **[CLOSED]** [#7113](https://github.com/verl-project/verl/pull/7113) (2026-07-22, core=1, threads=0) — [rollout, ckpt] fix: scope SGLang delta masked copies
### Issue [#400](https://github.com/verl-project/verl/issues/400) · TP rollout + FSDP / TP actor (5 PRs)
- **[MERGED]** [#6699](https://github.com/verl-project/verl/pull/6699) (2026-06-11, core=1, threads=0) — [fsdp, trainer] fix: detach model_output and loss metrics to stop per-micro-batch gra
- **[OPEN]** [#4876](https://github.com/verl-project/verl/pull/4876) (2026-01-10, core=1, threads=1) — [vllm, rollout] fix: Add TP-aware weight loading for async rollout with different par
- **[CLOSED]** [#6697](https://github.com/verl-project/verl/pull/6697) (2026-06-11, core=2, threads=0) — [fsdp, trainer] fix: detach model_output and loss metrics to stop per-micro-batch gra
- **[OPEN]** [#7432](https://github.com/verl-project/verl/pull/7432) (2026-08-15, core=1, threads=0) — [ckpt] feat: add NCCL M2N Reshard layout primitives
- **[OPEN]** [#7552](https://github.com/verl-project/verl/pull/7552) (2026-08-25, core=10, threads=0) — [ckpt, fsdp] feat: add NCCL M2N Reshard backend
### Issue [#4604](https://github.com/verl-project/verl/issues/4604) · [RFC][rollout] Should `actor_rollout_ref.rollout.mode` be removed since it should alw (4 PRs)
- **[MERGED]** [#4690](https://github.com/verl-project/verl/pull/4690) (2025-12-27, core=5, threads=1) — [misc] fix: deprecate rollout.mode config option
- **[CLOSED]** [#5058](https://github.com/verl-project/verl/pull/5058) (2026-01-27, core=0, threads=0) — refactor(actor_rollout): remove sync mode condition for issue4604
- **[OPEN]** [#5352](https://github.com/verl-project/verl/pull/5352) (2026-02-19, core=34, threads=0) — [config] remove deprecated actor_rollout_ref.rollout.mode config field
- **[CLOSED]** [#7502](https://github.com/verl-project/verl/pull/7502) (2026-08-21, core=29, threads=0) — [config] chore: remove deprecated actor_rollout_ref.rollout.mode (#4604)
### Issue [#1782](https://github.com/verl-project/verl/issues/1782) · Atropos integration ($2500 bounty) (9 PRs)
- **[CLOSED]** [#5806](https://github.com/verl-project/verl/pull/5806) (2026-03-30, core=8, threads=16) — feat: Atropos integration for GRPO training (bounty #1782) - $2,500
- **[CLOSED]** [#5744](https://github.com/verl-project/verl/pull/5744) (2026-03-25, core=8, threads=9) — feat: Atropos integration for GRPO training (bounty #1782) - $2,500
- **[CLOSED]** [#6368](https://github.com/verl-project/verl/pull/6368) (2026-05-16, core=2, threads=4) — feat: Atropos Agent Loop Integration (Decoupled RL Environments)
- **[OPEN]** [#5520](https://github.com/verl-project/verl/pull/5520) (2026-03-09, core=11, threads=3) — [trainer, algo] feat: Atropos RL environment integration with verl GRPO
- **[CLOSED]** [#5017](https://github.com/verl-project/verl/pull/5017) (2026-01-22, core=0, threads=1) — [feat]  Atropos integration with GRPO (#1782)
- **[OPEN]** [#5026](https://github.com/verl-project/verl/pull/5026) (2026-01-22, core=2, threads=1) — [feat] Atropos integration with GRPO (#1782)
- **[CLOSED]** [#2268](https://github.com/verl-project/verl/pull/2268) (2025-06-29, core=8, threads=0) — [recipe, algo, env] feat: Atropos-VeRL GRPO Integration with Environment Feedback **[
- **[CLOSED]** [#2269](https://github.com/verl-project/verl/pull/2269) (2025-06-29, core=3, threads=0) — [recipe] feat: Atropos integration ($2500 bounty)
### Issue [#6676](https://github.com/verl-project/verl/issues/6676) · 【OPD】Support student-top-k renormalized reverse-KL OPD (5 PRs)
- **[MERGED]** [#7855](https://github.com/verl-project/verl/pull/7855) (2026-09-13, core=10, threads=21) — [algo, fsdp, megatron, veomni] feat: add tail-aware top-k KL for on-policy distillati
- **[OPEN]** [#7806](https://github.com/verl-project/verl/pull/7806) (2026-09-09, core=13, threads=24) — [algo, trainer, rollout, vllm] feat: add reverse KL top-k with fixed-token prefill sc
- **[OPEN]** [#8703](https://github.com/verl-project/verl/pull/8703) (2026-11-16, core=13, threads=4) — [algo, trainer, fsdp, megatron, cfg, doc] feat: add topk_rb KL loss (top-k Rao-Blackw
- **[OPEN]** [#6920](https://github.com/verl-project/verl/pull/6920) (2026-07-02, core=18, threads=0) — [trainer, fsdp, worker, algo, cfg, recipe] feat: add reverse-KL on-policy distillatio
- **[OPEN]** [#8228](https://github.com/verl-project/verl/pull/8228) (2026-10-14, core=7, threads=0) — [algo, trainer, vllm] feat: add ResOPD sparse on-policy distillation
### Issue [#7269](https://github.com/verl-project/verl/issues/7269) · [RFC] API Refactor: New abstraction of devices and machines allocation to each RL Rol (5 PRs)
- **[OPEN]** [#7840](https://github.com/verl-project/verl/pull/7840) (2026-09-11, core=129, threads=7) — [BREAKING] [single_controller] feat: add backend-neutral Runtime with Ray and Monarch
- **[OPEN]** [#8411](https://github.com/verl-project/verl/pull/8411) (2026-10-28, core=1, threads=1) — [single_controller] feat: track unavailable placement group slots
- **[OPEN]** [#7531](https://github.com/verl-project/verl/pull/7531) (2026-08-23, core=13, threads=0) — [ray, trainer, rollout] feat: support accelerator-affine resource pools
- **[OPEN]** [#8092](https://github.com/verl-project/verl/pull/8092) (2026-10-02, core=5, threads=0) — [single_controller] feat: enable FusedWorker in v1 trainer and await async sub-worker
- **[CLOSED]** [#8440](https://github.com/verl-project/verl/pull/8440) (2026-10-29, core=8, threads=0) — [trainer, rollout] feat: split shared physical pools for separate async
### Issue [#8020](https://github.com/verl-project/verl/issues/8020) · With `top_p` / `top_k` / `min_p` truncation, the Geo-RS and Seq-MIS rollout-correctio (5 PRs)
- **[MERGED]** [#8196](https://github.com/verl-project/verl/pull/8196) (2026-10-11, core=1, threads=6) — [algo, rollout, cfg, doc] feat: automatically align score centering with sampler supp
- **[OPEN]** [#8961](https://github.com/verl-project/verl/pull/8961) (2026-12-02, core=20, threads=11) — [algo, trainer, rollout, cfg, doc] feat: add learner-recomputed truncation support al
- **[OPEN]** [#8206](https://github.com/verl-project/verl/pull/8206) (2026-10-12, core=3, threads=0) — [algo, fsdp, perf] refactor: share support normalization in score centering
- **[OPEN]** [#8207](https://github.com/verl-project/verl/pull/8207) (2026-10-12, core=2, threads=0) — [trainer, cfg] fix: guard rollout correction against truncated sample…
- **[OPEN]** [#8924](https://github.com/verl-project/verl/pull/8924) (2026-11-30, core=15, threads=0) — [rollout, fsdp] feat: keep vLLM's sampling mask in trainer log-probs
### Issue [#6383](https://github.com/verl-project/verl/issues/6383) · [RFC] KV-cache-aware request load balancer for rollout servers (4 PRs)
- **[MERGED]** [#7115](https://github.com/verl-project/verl/pull/7115) (2026-07-22, core=13, threads=5) — [rollout, vllm] feat: pluggable router with FQN/YAML plugins
- **[MERGED]** [#7677](https://github.com/verl-project/verl/pull/7677) (2026-09-02, core=1, threads=0) — [rollout] test: simplify router test suite, drop stale yaml comment
- **[CLOSED]** [#6712](https://github.com/verl-project/verl/pull/6712) (2026-06-12, core=9, threads=0) — [rollout] feat: extract load balancing into pluggable router module
- **[CLOSED]** [#7668](https://github.com/verl-project/verl/pull/7668) (2026-09-02, core=13, threads=0) — [rollout, vllm] feat: pluggable router with FQN/YAML plugins
### Issue [#7787](https://github.com/verl-project/verl/issues/7787) · [RFC] Delta weight sync on Ascend NPU (HCCL transport) (5 PRs)
- **[CLOSED]** [#8272](https://github.com/verl-project/verl/pull/8272) (2026-10-17, core=13, threads=8) — [ckpt, rollout, vllm] feat: support delta weight sync on Ascend NPU (HCCL transport)
- **[OPEN]** [#8516](https://github.com/verl-project/verl/pull/8516) (2026-11-03, core=4, threads=0) — [rollout, vllm] feat: support native vLLM-Ascend IPC weight updates
- **[OPEN]** [#8517](https://github.com/verl-project/verl/pull/8517) (2026-11-03, core=4, threads=0) — [rollout, vllm] feat: bridge full weights to the Ascend HCCL trainer engine
- **[OPEN]** [#8518](https://github.com/verl-project/verl/pull/8518) (2026-11-03, core=4, threads=0) — [rollout, vllm] feat: stream full weights through Ascend reload_weights
- **[OPEN]** [#8639](https://github.com/verl-project/verl/pull/8639) (2026-11-11, core=8, threads=0) — [ckpt, fsdp, vllm] feat: broadcast full weights directly to disaggregated vLLM-Ascend
### Issue [#6988](https://github.com/verl-project/verl/issues/6988) · [RFC] NeoProto: a ref/index-only data container with pluggable storage engine for RL  (4 PRs)
- **[MERGED]** [#6999](https://github.com/verl-project/verl/pull/6999) (2026-07-09, core=11, threads=0) — [single_controller] fix: remove transfer queue and restore RayPPOTrainer
- **[MERGED]** [#7557](https://github.com/verl-project/verl/pull/7557) (2026-08-25, core=22, threads=0) — [BREAKING][data, trainer] refactor: make NeoProto the default V0 DataProto
- **[OPEN]** [#7000](https://github.com/verl-project/verl/pull/7000) (2026-07-09, core=11, threads=0) — [single_controller] fix: remove transfer queue and restore RayPPOTrainer
- **[CLOSED]** [#7556](https://github.com/verl-project/verl/pull/7556) (2026-08-25, core=22, threads=0) — [BREAKING][data, trainer] refactor: make NeoProto the V0 DataProto implementation
### Issue [#4639](https://github.com/verl-project/verl/issues/4639) · [RFC] Support Qwen-Image Flow-GRPO Training based on vLLM-Omni (3 PRs)
- **[MERGED]** [#5716](https://github.com/verl-project/verl/pull/5716) (2026-03-23, core=13, threads=12) — [2/n][rollout] feat: flowgrpo - add diffusion agent loop support
- **[MERGED]** [#5713](https://github.com/verl-project/verl/pull/5713) (2026-03-23, core=7, threads=6) — [3/n][reward] feat: flowgrpo - support image-based rewards (rule-based & genrm)
- **[CLOSED]** [#5297](https://github.com/verl-project/verl/pull/5297) (2026-02-12, core=44, threads=9) — [fsdp,trainer,vllm_omni,algo] feat: support FlowGRPO training for QwenImage

## 三、架构墓地 / 被淘汰或大规模替换设计（Top 15）

| PR | 状态 | 日期 | 删/增行数 | 墓地原因 | 标题 |
| :--- | :---: | :---: | --: | :--- | :--- |
| [#883](https://github.com/verl-project/verl/pull/883) | MERGED | 2025-04-02 | -1494/+296 | `revert_title,deprecation_or_removal_title,mass_deletion` | revert: "Use Mcore GPTModel" |
| [#5525](https://github.com/verl-project/verl/pull/5525) | MERGED | 2026-03-09 | -937/+28 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "[rollout] feat: Fix partial load problem, Add vlm support for trtll |
| [#7173](https://github.com/verl-project/verl/pull/7173) | MERGED | 2026-07-28 | -598/+92 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "[megatron] fix: Qwen3.5 LoRA & MTP support (with Megatron-Bridge) ( |
| [#2176](https://github.com/verl-project/verl/pull/2176) | MERGED | 2025-06-24 | -466/+42 | `revert_title,deprecation_or_removal_title,mass_deletion` | [model] fix: Revert "[model] feat: Add MiniCPM-o 2.6 support" |
| [#7786](https://github.com/verl-project/verl/pull/7786) | MERGED | 2026-09-08 | -448/+38 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "[megatron] fix: preserve R2 router replay for THD-packed batches" |
| [#4259](https://github.com/verl-project/verl/pull/4259) | MERGED | 2025-11-24 | -193/+26 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "[worker] feat: add support for colocate replicas" |
| [#6360](https://github.com/verl-project/verl/pull/6360) | MERGED | 2026-05-15 | -156/+0 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "[fsdp] fix: emit distillation outputs in use_remove_padding=False p |
| [#4795](https://github.com/verl-project/verl/pull/4795) | MERGED | 2026-01-06 | -34100/+2592 | `deprecation_or_removal_title,mass_deletion` | [recipe] feat: migrate `recipe` to the dedicated repo `verl-recipe` as a su |
| [#8625](https://github.com/verl-project/verl/pull/8625) | MERGED | 2026-11-16 | -19847/+755 | `deprecation_or_removal_title,mass_deletion` | [BREAKING][trainer, recipe, ci, doc] refactor: remove V0 trainer and migrat |
| [#6067](https://github.com/verl-project/verl/pull/6067) | MERGED | 2026-04-20 | -7751/+755 | `deprecation_or_removal_title,mass_deletion` | [BREAKING] [misc] refactor: deprecate workers, migrate to engines |
| [#6200](https://github.com/verl-project/verl/pull/6200) | MERGED | 2026-04-29 | -7713/+58 | `deprecation_or_removal_title,mass_deletion` | [BREAKING][misc] refactor: migrate Diffusion RL stack to verl-omni |
| [#2257](https://github.com/verl-project/verl/pull/2257) | MERGED | 2025-06-30 | -7134/+91 | `deprecation_or_removal_title,mass_deletion` | [BREAKING][rollout] refactor: drop vllm v0.5.4 and v0.6.3 support |
| [#8968](https://github.com/verl-project/verl/pull/8968) | MERGED | 2026-12-02 | -5295/+1455 | `deprecation_or_removal_title,mass_deletion` | [BREAKING][fsdp, veomni, model] refactor: modularize transformer monkey pat |
| [#6074](https://github.com/verl-project/verl/pull/6074) | MERGED | 2026-04-20 | -2010/+6 | `deprecation_or_removal_title,mass_deletion` | [BREAKING] [env] refactor: deprecate verl/interactions |
| [#5382](https://github.com/verl-project/verl/pull/5382) | MERGED | 2026-02-24 | -1738/+83 | `deprecation_or_removal_title,mass_deletion` | [trainer] refactor: remove fsdp_sft_trainer.py |
