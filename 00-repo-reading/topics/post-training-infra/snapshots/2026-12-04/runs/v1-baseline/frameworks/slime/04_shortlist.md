> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 架构演进精读清单：`slime` (`THUDM/slime`)

- **入选主线 PR 数**: 45（来自 2031 总 PR，压缩比 **45.1:1**）
- **覆盖时间段**: T1_early=18 | T2_mid=8 | T3_recent=19

## 一、主线架构演进 Top 清单（按 `arch_score` 排序）

| # | PR | 状态 | 日期 | 总分 | Impact/Surv/Cons/Diff | 命中概念 | 入选理由 | 标题 |
| --: | :--- | :---: | :---: | --: | :---: | :--- | :--- | :--- |
| 1 | [#2444](https://github.com/THUDM/slime/pull/2444) | MERGED | 2026-10-07 | **0.8292** | 0.97/0.70/0.51/0.68 | `fully_async_and_staleness, delta_incremental_weight_sync` | `phaseA_cold_start_frontier` | Support manual Megatron restarts with retained serving |
| 2 | [#501](https://github.com/THUDM/slime/pull/501) | MERGED | 2025-12-04 | **0.8267** | 0.85/0.62/0.76/0.84 | `multimodal_vlm_omni_rl` | `phaseB_domain_floor:06` | [FSDP, VLM] feat: add vlm training for FSDP |
| 3 | [#640](https://github.com/THUDM/slime/pull/640) | MERGED | 2025-10-31 | **0.7819** | 0.73/0.71/0.60/0.93 | `speculative_decoding_rollout` | `phaseC_time_floor:T1_early` | Support MTP training |
| 4 | [#2410](https://github.com/THUDM/slime/pull/2410) | MERGED | 2026-09-28 | **0.7811** | 0.98/0.65/0.41/0.68 | `fully_async_and_staleness` | `phaseA_cold_start_frontier` | Support distributed fully async rollout and add straw to slime |
| 5 | [#2474](https://github.com/THUDM/slime/pull/2474) | MERGED | 2026-10-15 | **0.7645** | 0.96/0.55/0.41/0.76 | `agent_sandbox_harness, fully_async_and_staleness` | `phaseA_cold_start_frontier` | Support fully async coding-agent RL with 128k Qwen contexts |
| 6 | [#2005](https://github.com/THUDM/slime/pull/2005) | MERGED | 2026-06-17 | **0.7315** | 0.58/0.71/0.86/0.84 | `agent_sandbox_harness` | `phaseD_top_arch_score` | [coding-agent-rl] Refactor coding-agent RL: turn-node Trajectory |
| 7 | [#2390](https://github.com/THUDM/slime/pull/2390) | MERGED | 2026-09-18 | **0.7309** | 0.95/0.60/0.41/0.68 | `fully_async_and_staleness` | `phaseA_cold_start_frontier` | sync from internal |
| 8 | [#2262](https://github.com/THUDM/slime/pull/2262) | MERGED | 2026-08-11 | **0.7300** | 0.85/0.70/0.62/0.61 | `moe_routing_replay_r2_r3` | `phaseB_domain_floor:03` | feat(glm5): align Megatron DeepEP training with SGLang rollout |
| 9 | [#1538](https://github.com/THUDM/slime/pull/1538) | MERGED | 2026-02-03 | **0.7290** | 0.69/0.61/0.60/0.84 | `on_policy_distillation_opd` | `phaseC_time_floor:T2_mid` | [Feature] Add megatron version for on policy distillation |
| 10 | [#2](https://github.com/THUDM/slime/pull/2) | MERGED | 2025-06-30 | **0.7190** | 0.88/0.41/0.72/0.86 | `partial_rollout_abort` | `phaseC_time_floor:T1_early` | [rollout] feat: implement partial rollout feature on rollout eng |
| 11 | [#335](https://github.com/THUDM/slime/pull/335) | MERGED | 2025-09-17 | **0.7184** | 0.63/0.64/0.61/0.84 | `multimodal_vlm_omni_rl` | `phaseB_domain_floor:06` |  Add basic VLM data pipeline |
| 12 | [#2448](https://github.com/THUDM/slime/pull/2448) | MERGED | 2026-10-09 | **0.7072** | 0.92/0.55/0.41/0.61 | `moe_routing_replay_r2_r3` | `phaseA_cold_start_frontier` | [release] bump to v0.4.0 |
| 13 | [#673](https://github.com/THUDM/slime/pull/673) | MERGED | 2025-11-12 | **0.7042** | 0.61/0.61/0.64/0.84 | `on_policy_distillation_opd` | `phaseC_time_floor:T1_early` | [on-policy distillation] support and related data handling |
| 14 | [#552](https://github.com/THUDM/slime/pull/552) | MERGED | 2025-10-22 | **0.7036** | 0.65/0.65/0.51/0.86 | `moe_routing_replay_r2_r3` | `phaseC_time_floor:T1_early` | [docker] trim megatron and sglang patch |
| 15 | [#1234](https://github.com/THUDM/slime/pull/1234) | MERGED | 2025-12-27 | **0.6950** | 0.77/0.60/0.51/0.76 | `multimodal_vlm_omni_rl` | `phaseB_domain_floor:06` | [VLM] optimize VLM processing |
| 16 | [#1232](https://github.com/THUDM/slime/pull/1232) | MERGED | 2025-12-26 | **0.6938** | 0.60/0.65/0.77/0.76 | `multimodal_vlm_omni_rl` | `phaseC_time_floor:T2_mid` | Revert data processing of VLM |
| 17 | [#242](https://github.com/THUDM/slime/pull/242) | MERGED | 2025-09-22 | **0.6895** | 0.61/0.71/0.75/0.71 | `tito_token_continuity` | `phaseD_top_arch_score` | [Feature] Support token in token out for multi turn tasks |
| 18 | [#2089](https://github.com/THUDM/slime/pull/2089) | MERGED | 2026-07-02 | **0.6787** | 0.82/0.72/0.52/0.47 | `delta_incremental_weight_sync` | `phaseD_top_arch_score` | [2/n] Disaggregated rollout: disk-level delta weight sync |
| 19 | [#715](https://github.com/THUDM/slime/pull/715) | MERGED | 2025-11-13 | **0.6657** | 0.81/0.63/0.41/0.61 | `moe_routing_replay_r2_r3` | `phaseD_top_arch_score` | Support rollout routing replay |
| 20 | [#2216](https://github.com/THUDM/slime/pull/2216) | MERGED | 2026-08-20 | **0.6614** | 0.84/0.69/0.50/0.47 | `delta_incremental_weight_sync` | `phaseD_top_arch_score` | feat: add backend-aware MUSA support |
| 21 | [#1318](https://github.com/THUDM/slime/pull/1318) | MERGED | 2026-01-04 | **0.6583** | 0.70/0.55/0.41/0.77 | `prefix_cache_session_affinity` | `phaseC_time_floor:T2_mid` | [refactor] Make sglang_rollout.py shorter and add prefix cached  |
| 22 | [#405](https://github.com/THUDM/slime/pull/405) | MERGED | 2025-09-30 | **0.6559** | 0.66/0.63/0.41/0.71 | `straggler_fault_tolerance` | `phaseD_top_arch_score` | [feat] support fault tolerant for rollout engines |
| 23 | [#655](https://github.com/THUDM/slime/pull/655) | MERGED | 2025-10-31 | **0.6495** | 0.70/0.62/0.41/0.68 | `speculative_decoding_rollout` | `phaseD_top_arch_score` | [docker] fix mtp-rl training and upgrade to sglang 0.5.4.post1 |
| 24 | [#2088](https://github.com/THUDM/slime/pull/2088) | MERGED | 2026-06-16 | **0.6271** | 0.59/0.54/0.41/0.84 | `nixl_ipc_p2p_weight_sync` | `phaseD_top_arch_score` | Add rollout_data_transport nixl |
| 25 | [#133](https://github.com/THUDM/slime/pull/133) | MERGED | 2025-08-04 | **0.6259** | 0.52/0.63/0.59/0.71 | `tito_token_continuity` | `phaseD_top_arch_score` | Naive token in token out implement for sglang example |
| 26 | [#1329](https://github.com/THUDM/slime/pull/1329) | MERGED | 2026-01-05 | **0.6205** | 0.77/0.58/0.51/0.50 | `-` | `phaseC_time_floor:T2_mid` | code sync |
| 27 | [#186](https://github.com/THUDM/slime/pull/186) | MERGED | 2025-08-14 | **0.6154** | 0.53/0.60/0.41/0.86 | `partial_rollout_abort` | `phaseD_top_arch_score` | Revert "Implement PartialRolloutFn abstraction for clean partial |
| 28 | [#2437](https://github.com/THUDM/slime/pull/2437) | MERGED | 2026-10-02 | **0.6054** | 0.74/0.55/0.41/0.47 | `delta_incremental_weight_sync` | `phaseA_cold_start_frontier` | Support pipeline rl with --flush-cache-interval |
| 29 | [#7](https://github.com/THUDM/slime/pull/7) | MERGED | 2025-06-24 | **0.5875** | 0.88/0.66/0.56/0.25 | `-` | `phaseD_top_arch_score` | Support agent training |
| 30 | [#561](https://github.com/THUDM/slime/pull/561) | MERGED | 2025-10-23 | **0.5857** | 0.38/0.69/0.62/0.84 | `fp8_fp4_qat_low_precision` | `phaseD_top_arch_score` | Fix: rollback pipeline update weights because fp8 rollout bug wh |
| 31 | [#1222](https://github.com/THUDM/slime/pull/1222) | MERGED | 2026-01-06 | **0.5741** | 0.60/0.56/0.58/0.47 | `straggler_fault_tolerance` | `phaseC_time_floor:T2_mid` | [Feature] Add CI for fault tolerance |
| 32 | [#2161](https://github.com/THUDM/slime/pull/2161) | MERGED | 2026-07-02 | **0.5736** | 0.44/0.56/0.50/0.84 | `agent_sandbox_harness` | `phaseD_top_arch_score` | feat(coding_agent_rl): env-selectable grading protocol + sandbox |
| 33 | [#2427](https://github.com/THUDM/slime/pull/2427) | MERGED | 2026-09-29 | **0.5705** | 0.98/0.60/0.41/0.25 | `-` | `phaseA_cold_start_frontier` | Support straw checkpoint rollback and indexed rollout archives |
| 34 | [#2298](https://github.com/THUDM/slime/pull/2298) | MERGED | 2026-08-21 | **0.5655** | 0.96/0.63/0.41/0.25 | `-` | `phaseD_top_arch_score` | [NFC] Add observability subfolder |
| 35 | [#690](https://github.com/THUDM/slime/pull/690) | MERGED | 2025-11-18 | **0.5649** | 0.45/0.59/0.75/0.55 | `train_infer_mismatch_tis_top` | `phaseD_top_arch_score` | More TIS features; skip recompute; mismatch metrics without TIS |
| 36 | [#204](https://github.com/THUDM/slime/pull/204) | MERGED | 2025-08-20 | **0.5625** | 0.40/0.58/0.41/0.93 | `speculative_decoding_rollout` | `phaseD_top_arch_score` | [feat] support training with sglang draft model without mtp |
| 37 | [#2457](https://github.com/THUDM/slime/pull/2457) | MERGED | 2026-10-10 | **0.5592** | 0.94/0.55/0.41/0.25 | `-` | `phaseA_cold_start_frontier` | Add sunabako agent E2E and align top-p score centering |
| 38 | [#2482](https://github.com/THUDM/slime/pull/2482) | MERGED | 2026-10-19 | **0.5553** | 0.89/0.55/0.41/0.25 | `-` | `phaseD_top_arch_score` | Rewind Straw checkpoints in place with dataset cursor fallback |
| 39 | [#2405](https://github.com/THUDM/slime/pull/2405) | MERGED | 2026-09-23 | **0.5550** | 0.93/0.60/0.41/0.25 | `-` | `phaseD_top_arch_score` | [slime] Support score centering |
| 40 | [#1856](https://github.com/THUDM/slime/pull/1856) | MERGED | 2026-04-24 | **0.5489** | 0.69/0.69/0.74/0.25 | `-` | `phaseD_top_arch_score` | refactor/ppo |
| 41 | [#357](https://github.com/THUDM/slime/pull/357) | MERGED | 2025-10-01 | **0.5486** | 0.48/0.70/0.73/0.44 | `-` | `phaseD_top_arch_score` | [FSDP] optimize: fix FSDP memory overhead |
| 42 | [#2432](https://github.com/THUDM/slime/pull/2432) | MERGED | 2026-09-30 | **0.5473** | 0.92/0.55/0.41/0.25 | `-` | `phaseD_top_arch_score` | Remove obsolete Straw queue limits |
| 43 | [#1956](https://github.com/THUDM/slime/pull/1956) | MERGED | 2026-05-27 | **0.5462** | 0.38/0.60/0.41/0.84 | `agent_sandbox_harness` | `phaseD_top_arch_score` | Add slime/agent/ and move sandbox impl inside |
| 44 | [#1390](https://github.com/THUDM/slime/pull/1390) | MERGED | 2026-01-12 | **0.5440** | 0.50/0.55/0.41/0.68 | `fp8_fp4_qat_low_precision` | `phaseD_top_arch_score` | [refactor] refactor int4 qat code |
| 45 | [#76](https://github.com/THUDM/slime/pull/76) | MERGED | 2025-07-18 | **0.5435** | 0.76/0.73/0.41/0.25 | `-` | `phaseD_top_arch_score` | refactor: extract a TrainRayActor base class |

## 二、1-to-N RFC 与多方案竞标对照组（Top 12）

### Issue [#909](https://github.com/THUDM/slime/issues/909) · [Bug] Destroy_process_groups crashes when a wrapped process group is already invalid (3 PRs)
- **[MERGED]** [#918](https://github.com/THUDM/slime/pull/918) (2025-11-25, core=1, threads=1) — Add logger.warning for destroy_process_groups().
- **[MERGED]** [#910](https://github.com/THUDM/slime/pull/910) (2025-11-24, core=1, threads=0) — fix: dist.destroy_process_group
- **[CLOSED]** [#916](https://github.com/THUDM/slime/pull/916) (2025-11-25, core=1, threads=0) — Add logger.warning for destroy_process_groups().
### Issue [#80](https://github.com/THUDM/slime/issues/80) · Brainstorms about code refactor (3 PRs)
- **[MERGED]** [#84](https://github.com/THUDM/slime/pull/84) (2025-07-21, core=5, threads=1) — refactor: remove global var LOCAL_STORAGE
- **[MERGED]** [#89](https://github.com/THUDM/slime/pull/89) (2025-07-22, core=7, threads=0) — refactor: extract convert functions to folder
- **[MERGED]** [#91](https://github.com/THUDM/slime/pull/91) (2025-07-22, core=2, threads=0) — refactor: extract weight updators from TrainRayActor
### Issue [#488](https://github.com/THUDM/slime/issues/488) · TypeError: must be real number, not NoneType when running Fully Asynchronous Rollout  (2 PRs)
- **[MERGED]** [#519](https://github.com/THUDM/slime/pull/519) (2025-10-16, core=1, threads=0) — fix bug in fully async example (issue #488)
- **[CLOSED]** [#1245](https://github.com/THUDM/slime/pull/1245) (2025-12-28, core=1, threads=0) — fix: handle None rewards in tensor conversion
### Issue [#1440](https://github.com/THUDM/slime/issues/1440) · Error when using fully async + masking off policy + partial rollout (2 PRs)
- **[MERGED]** [#1445](https://github.com/THUDM/slime/pull/1445) (2026-01-17, core=1, threads=0) — fix the loss mask for mask_offpolicy_in_partial_rollout
- **[CLOSED]** [#2207](https://github.com/THUDM/slime/pull/2207) (2026-07-14, core=2, threads=0) — Fix partial rollout off-policy loss mask alignment
### Issue [#16](https://github.com/THUDM/slime/issues/16) · [feat] Supporting more RL algorithms. (2 PRs)
- **[MERGED]** [#61](https://github.com/THUDM/slime/pull/61) (2025-07-14, core=4, threads=0) — Add support of `reinforce++` with Context Parallelism
- **[CLOSED]** [#24](https://github.com/THUDM/slime/pull/24) (2025-07-03, core=0, threads=4) — Add support for `reinforce++` and `reinforce++-baseline`
### Issue [#297](https://github.com/THUDM/slime/issues/297) · [FSDP] Implement GSPO algorithm (2 PRs)
- **[MERGED]** [#454](https://github.com/THUDM/slime/pull/454) (2025-10-10, core=1, threads=2) — GSPO
- **[CLOSED]** [#348](https://github.com/THUDM/slime/pull/348) (2025-09-18, core=4, threads=0) — GSPO implementation
### Issue [#200](https://github.com/THUDM/slime/issues/200) · UX/Unintended bug: sample.reward is None on aborted sample (2 PRs)
- **[CLOSED]** [#1252](https://github.com/THUDM/slime/pull/1252) (2025-12-28, core=1, threads=0) — fix: set default reward of 0.0 for aborted samples
- **[OPEN]** [#2361](https://github.com/THUDM/slime/pull/2361) (2026-09-05, core=1, threads=0) — fix(rollout): reject aborted samples before reward tensor
### Issue [#1236](https://github.com/THUDM/slime/issues/1236) · [Bug] Duplicate Megatron-LM installation in build_conda.sh (2 PRs)
- **[MERGED]** [#1238](https://github.com/THUDM/slime/pull/1238) (2025-12-28, core=0, threads=0) — fix: remove duplicate Megatron-LM installation in build_conda.sh
- **[CLOSED]** [#1257](https://github.com/THUDM/slime/pull/1257) (2025-12-28, core=0, threads=0) — fix: remove duplicate Megatron-LM clone in build_conda.sh
### Issue [#1951](https://github.com/THUDM/slime/issues/1951) · [Question] retool example: compute_log_probs(logits.clone(), tokens, tp_group) torch. (2 PRs)
- **[CLOSED]** [#2011](https://github.com/THUDM/slime/pull/2011) (2026-06-02, core=2, threads=0) — perf(ppo): reduce log-prob + entropy cross-entropy peak memory
- **[OPEN]** [#2076](https://github.com/THUDM/slime/pull/2076) (2026-06-14, core=4, threads=0) — perf(ppo): gather response/loss-mask rows before log-prob+entropy CE (supersedes #201
### Issue [#397](https://github.com/THUDM/slime/issues/397) · if we use GRPO and args.kl_coef is non-zero, is the KL computation incorrect? (3 PRs)
- **[CLOSED]** [#399](https://github.com/THUDM/slime/pull/399) (2025-09-28, core=2, threads=0) — Fix GRPO ignoring KL penalty configuration
- **[CLOSED]** [#1247](https://github.com/THUDM/slime/pull/1247) (2025-12-28, core=2, threads=0) — fix: apply kl_coef to GRPO/GSPO returns
- **[OPEN]** [#2359](https://github.com/THUDM/slime/pull/2359) (2026-09-05, core=1, threads=0) — fix(args): reject --kl-coef for GRPO-style estimators
### Issue [#1008](https://github.com/THUDM/slime/issues/1008) · SFT for multi-turn tool call data is not supported properly (3 PRs)
- **[CLOSED]** [#1114](https://github.com/THUDM/slime/pull/1114) (2025-12-15, core=2, threads=1) — [FEATURE] Add tool call support for multi-turn SFT with delta-based loss masking 
- **[CLOSED]** [#1011](https://github.com/THUDM/slime/pull/1011) (2025-12-03, core=4, threads=0) — Fix : SFT tool support by preserving prompt structure and passing tools to tokenizer
- **[CLOSED]** [#1073](https://github.com/THUDM/slime/pull/1073) (2025-12-09, core=0, threads=0) — Add tool call support for multi-turn SFT with delta-based loss masking [FEATURE]
### Issue [#543](https://github.com/THUDM/slime/issues/543) · grade_answer_verl fails when rm_type="boxed_math" strips the \boxed{} wrapper upstrea (2 PRs)
- **[CLOSED]** [#1246](https://github.com/THUDM/slime/pull/1246) (2025-12-28, core=1, threads=0) — fix: prevent double extraction for boxed_math rm_type
- **[OPEN]** [#2357](https://github.com/THUDM/slime/pull/2357) (2026-09-05, core=1, threads=0) — fix(rm): stop double-extracting boxed answers for boxed_math

## 三、架构墓地 / 被淘汰或大规模替换设计（Top 15）

| PR | 状态 | 日期 | 删/增行数 | 墓地原因 | 标题 |
| :--- | :---: | :---: | --: | :--- | :--- |
| [#186](https://github.com/THUDM/slime/pull/186) | MERGED | 2025-08-14 | -474/+39 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "Implement PartialRolloutFn abstraction for clean partial rollout" |
| [#1442](https://github.com/THUDM/slime/pull/1442) | MERGED | 2026-01-17 | -1420/+1664 | `revert_title,deprecation_or_removal_title` | [revert] revert the parallel state change |
| [#2013](https://github.com/THUDM/slime/pull/2013) | MERGED | 2026-06-04 | -255/+176 | `revert_title,deprecation_or_removal_title` | Revert "rename rollout_ids to group_ids" |
| [#2391](https://github.com/THUDM/slime/pull/2391) | MERGED | 2026-09-18 | -322/+48 | `deprecation_or_removal_title,mass_deletion` | refactor: remove legacy async training entrypoint |
| [#1441](https://github.com/THUDM/slime/pull/1441) | MERGED | 2026-01-17 | -96/+97 | `revert_title,deprecation_or_removal_title` | Revert "[style] minor: remove subclass" |
| [#1232](https://github.com/THUDM/slime/pull/1232) | MERGED | 2025-12-26 | -111/+62 | `revert_title,deprecation_or_removal_title` | Revert data processing of VLM |
| [#187](https://github.com/THUDM/slime/pull/187) | MERGED | 2025-08-14 | -85/+71 | `revert_title,deprecation_or_removal_title` | Revert "Extract buffer logic to legacy adapter rollout fn" |
| [#190](https://github.com/THUDM/slime/pull/190) | MERGED | 2025-08-14 | -78/+77 | `revert_title,deprecation_or_removal_title` | Revert "Minor extract generate one sample" |
| [#692](https://github.com/THUDM/slime/pull/692) | MERGED | 2025-11-05 | -127/+1 | `revert_title,deprecation_or_removal_title` | Revert "Fix Mimo-7B-RL special mtp structure" |
| [#707](https://github.com/THUDM/slime/pull/707) | MERGED | 2025-11-12 | -1/+127 | `revert_title,deprecation_or_removal_title` | [Revert revert] Fix Mimo-7B-RL special mtp structure |
| [#182](https://github.com/THUDM/slime/pull/182) | MERGED | 2025-08-14 | -71/+39 | `revert_title,deprecation_or_removal_title` | Revert "Refactor sglang rollout main loop logic" |
| [#188](https://github.com/THUDM/slime/pull/188) | MERGED | 2025-08-14 | -98/+4 | `revert_title,deprecation_or_removal_title` | Revert "Add new API for rollout_fn" |
| [#185](https://github.com/THUDM/slime/pull/185) | MERGED | 2025-08-14 | -44/+42 | `revert_title,deprecation_or_removal_title` | Revert "Remove singleton GenerateState" |
| [#183](https://github.com/THUDM/slime/pull/183) | MERGED | 2025-08-14 | -32/+22 | `revert_title,deprecation_or_removal_title` | Revert "Minor cleanup sglang_rollout" |
| [#184](https://github.com/THUDM/slime/pull/184) | MERGED | 2025-08-14 | -23/+27 | `revert_title,deprecation_or_removal_title` | Revert "Remove several fields from global rollout state" |
