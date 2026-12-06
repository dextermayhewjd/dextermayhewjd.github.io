> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 架构演进精读清单：`areal` (`areal-project/AReaL`)

- **入选主线 PR 数**: 45（来自 1583 总 PR，压缩比 **35.2:1**）
- **覆盖时间段**: T1_early=6 | T2_mid=20 | T3_recent=19

## 一、主线架构演进 Top 清单（按 `arch_score` 排序）

| # | PR | 状态 | 日期 | 总分 | Impact/Surv/Cons/Diff | 命中概念 | 入选理由 | 标题 |
| --: | :--- | :---: | :---: | --: | :---: | :--- | :--- | :--- |
| 1 | [#1496](https://github.com/areal-project/AReaL/pull/1496) | MERGED | 2026-10-15 | **0.8648** | 0.96/0.61/0.80/0.70 | `server_mode_rollout, moe_routing_replay_r2_r3` | `phaseA_cold_start_frontier` | feat(engine): add native R3 router replay |
| 2 | [#1811](https://github.com/areal-project/AReaL/pull/1811) | MERGED | 2026-10-27 | **0.8647** | 0.88/0.72/0.68/0.76 | `server_mode_rollout, agent_sandbox_harness` | `phaseA_cold_start_frontier` | feat: add Qwen3.8-27B Arena RL training |
| 3 | [#799](https://github.com/areal-project/AReaL/pull/799) | MERGED | 2026-01-07 | **0.8420** | 0.93/0.74/0.66/0.77 | `fsdp2_torchtitan_backend` | `phaseC_time_floor:T2_mid` | feat: add Archon Engine - PyTorch native FSDP2 training backend |
| 4 | [#1592](https://github.com/areal-project/AReaL/pull/1592) | MERGED | 2026-09-06 | **0.8409** | 0.97/0.71/0.79/0.76 | `server_mode_rollout, agent_sandbox_harness` | `phaseA_cold_start_frontier` | feat(trainer): add multi-objective policy distillation |
| 5 | [#1774](https://github.com/areal-project/AReaL/pull/1774) | MERGED | 2026-10-13 | **0.7916** | 0.86/0.63/0.60/0.76 | `server_mode_rollout, agent_sandbox_harness, multimodal_vlm_omni_rl` | `phaseA_cold_start_frontier` | fix: stabilize Qwen Flash Next multimodal RL |
| 6 | [#1825](https://github.com/areal-project/AReaL/pull/1825) | MERGED | 2026-10-30 | **0.7768** | 0.81/0.71/0.45/0.76 | `multimodal_vlm_omni_rl` | `phaseA_cold_start_frontier` | fix(engine): align Qwen VLM image preprocessing across engines |
| 7 | [#1861](https://github.com/areal-project/AReaL/pull/1861) | MERGED | 2026-11-18 | **0.7752** | 0.74/0.66/0.55/0.68 | `fp8_fp4_qat_low_precision` | `phaseA_cold_start_frontier` | feat: Support Qwen35 dense fp8 RL  |
| 8 | [#758](https://github.com/areal-project/AReaL/pull/758) | MERGED | 2025-12-31 | **0.7747** | 0.77/0.64/0.75/0.77 | `fp8_fp4_qat_low_precision` | `phaseB_domain_floor:04` | [Feat] Add FP8 training support |
| 9 | [#1659](https://github.com/areal-project/AReaL/pull/1659) | MERGED | 2026-09-06 | **0.7638** | 0.80/0.60/0.71/0.77 | `speculative_decoding_rollout` | `phaseA_cold_start_frontier` | feat: add MTP training with speculative decoding rollout |
| 10 | [#1169](https://github.com/areal-project/AReaL/pull/1169) | MERGED | 2026-04-14 | **0.7442** | 0.93/0.68/0.65/0.55 | `tinker_training_service_api` | `phaseD_top_arch_score` | feat(infra): add microservice-based training service (controller |
| 11 | [#1703](https://github.com/areal-project/AReaL/pull/1703) | MERGED | 2026-09-15 | **0.7378** | 0.79/0.70/0.53/0.76 | `server_mode_rollout, agent_sandbox_harness` | `phaseA_cold_start_frontier` | feat: support Qwen3.5 hybrid AWEX training and SWE data |
| 12 | [#802](https://github.com/areal-project/AReaL/pull/802) | MERGED | 2026-01-13 | **0.7241** | 0.67/0.63/0.66/0.77 | `fp8_fp4_qat_low_precision` | `phaseB_domain_floor:04` | [FEAT] Add direct TE FP8-PyTorch FP8 conversion |
| 13 | [#1546](https://github.com/areal-project/AReaL/pull/1546) | MERGED | 2026-10-12 | **0.7215** | 0.75/0.65/0.88/0.44 | `-` | `phaseB_domain_floor:03` | feat(ppo): make loss aggregation configurable |
| 14 | [#1671](https://github.com/areal-project/AReaL/pull/1671) | MERGED | 2026-09-05 | **0.7120** | 0.71/0.62/0.66/0.76 | `server_mode_rollout, multimodal_vlm_omni_rl` | `phaseB_domain_floor:06` | perf: reduce duplicated VLM rollout processing and transfers |
| 15 | [#1598](https://github.com/areal-project/AReaL/pull/1598) | MERGED | 2026-09-02 | **0.6952** | 0.90/0.67/0.78/0.44 | `-` | `phaseD_top_arch_score` | feat: add Bailing V3 SWE SFT support |
| 16 | [#1123](https://github.com/areal-project/AReaL/pull/1123) | MERGED | 2026-04-07 | **0.6868** | 0.59/0.67/0.66/0.70 | `lora_online_serving_rl` | `phaseD_top_arch_score` | feat: enable LoRA RL-training in Megatron via megatron-bridge |
| 17 | [#444](https://github.com/areal-project/AReaL/pull/444) | MERGED | 2025-10-20 | **0.6750** | 0.50/0.62/0.65/0.93 | `fully_async_and_staleness` | `phaseD_top_arch_score` | refactor: separate staleness control from workflow execution |
| 18 | [#1376](https://github.com/areal-project/AReaL/pull/1376) | MERGED | 2026-06-08 | **0.6736** | 0.54/0.65/0.62/0.77 | `on_policy_distillation_opd` | `phaseD_top_arch_score` | feat(distillation): add on-policy distillation using RolloutEngi |
| 19 | [#1214](https://github.com/areal-project/AReaL/pull/1214) | MERGED | 2026-04-22 | **0.6657** | 0.72/0.67/0.56/0.55 | `tinker_training_service_api` | `phaseD_top_arch_score` | feat: add awex backend for weight update |
| 20 | [#1555](https://github.com/areal-project/AReaL/pull/1555) | MERGED | 2026-08-07 | **0.6657** | 0.87/0.70/0.63/0.44 | `-` | `phaseD_top_arch_score` | perf: reduce Megatron training memory peaks |
| 21 | [#52](https://github.com/areal-project/AReaL/pull/52) | MERGED | 2025-05-28 | **0.6625** | 0.85/0.51/0.34/0.93 | `fully_async_and_staleness` | `phaseC_time_floor:T1_early` | [Feature & Doc & Bug Fix] Add docs, simplified ray-based scripts |
| 22 | [#98](https://github.com/areal-project/AReaL/pull/98) | MERGED | 2025-06-16 | **0.6616** | 0.64/0.48/0.55/0.93 | `fully_async_and_staleness` | `phaseC_time_floor:T1_early` | Support using SwanLab for experiment tracking |
| 23 | [#1613](https://github.com/areal-project/AReaL/pull/1613) | MERGED | 2026-10-16 | **0.6570** | 0.91/0.61/0.84/0.28 | `-` | `phaseD_top_arch_score` | feat(engine): add CPU-staged Megatron AdamW |
| 24 | [#912](https://github.com/areal-project/AReaL/pull/912) | MERGED | 2026-02-10 | **0.6511** | 0.52/0.66/0.59/0.77 | `sequence_packing_varlen` | `phaseD_top_arch_score` | feat(archon): Add tree training support for Archon engine |
| 25 | [#1048](https://github.com/areal-project/AReaL/pull/1048) | MERGED | 2026-03-19 | **0.6500** | 0.61/0.80/0.69/0.50 | `-` | `phaseD_top_arch_score` | feat(agent-service): add Agent Service microservice infrastructu |
| 26 | [#218](https://github.com/areal-project/AReaL/pull/218) | MERGED | 2025-08-07 | **0.6498** | 0.74/0.65/0.26/0.91 | `multimodal_vlm_omni_rl` | `phaseC_time_floor:T1_early` | [WIP][BugFix] Fix forward bug of LLM and VLM  |
| 27 | [#1500](https://github.com/areal-project/AReaL/pull/1500) | MERGED | 2026-08-07 | **0.6494** | 0.88/0.59/0.80/0.39 | `-` | `phaseD_top_arch_score` | feat(colocate): support AWEX colocated actor-rollout training |
| 28 | [#920](https://github.com/areal-project/AReaL/pull/920) | MERGED | 2026-02-10 | **0.6489** | 0.69/0.58/0.45/0.77 | `sequence_packing_varlen` | `phaseD_top_arch_score` | refactor(tree-attn): simplify tree attention plumbing and restru |
| 29 | [#786](https://github.com/areal-project/AReaL/pull/786) | MERGED | 2026-01-04 | **0.6463** | 0.68/0.62/0.41/0.77 | `sequence_packing_varlen` | `phaseD_top_arch_score` | refactor:  allow dynamic batch size without the `dynamic_filteri |
| 30 | [#1903](https://github.com/areal-project/AReaL/pull/1903) | MERGED | 2026-11-11 | **0.6400** | 0.76/0.62/0.46/0.39 | `tinker_training_service_api` | `phaseD_top_arch_score` | feat: track Arena stream outcomes and configure accuracy filteri |
| 31 | [#1282](https://github.com/areal-project/AReaL/pull/1282) | MERGED | 2026-04-30 | **0.6389** | 0.56/0.70/0.78/0.50 | `-` | `phaseD_top_arch_score` | fix(infra): drain RTensor _fetch_buffer on all consumer workers |
| 32 | [#884](https://github.com/areal-project/AReaL/pull/884) | MERGED | 2026-03-02 | **0.6385** | 0.47/0.61/0.72/0.70 | `moe_routing_replay_r2_r3` | `phaseD_top_arch_score` | feat: correct routed_experts from sglang(trick of routing_replay |
| 33 | [#1923](https://github.com/areal-project/AReaL/pull/1923) | MERGED | 2026-11-18 | **0.6359** | 0.66/0.55/0.33/0.68 | `speculative_decoding_rollout` | `phaseD_top_arch_score` | fix: stabilize colocated MTP weight recovery and backend routing |
| 34 | [#445](https://github.com/areal-project/AReaL/pull/445) | MERGED | 2025-10-21 | **0.6327** | 0.64/0.71/0.69/0.44 | `-` | `phaseD_top_arch_score` | refactor: merge duplicate codes in SGLang/vLLM engines |
| 35 | [#1563](https://github.com/areal-project/AReaL/pull/1563) | MERGED | 2026-09-15 | **0.6323** | 0.82/0.69/0.93/0.25 | `-` | `phaseD_top_arch_score` | fix(rollout): train safely on incomplete groups |
| 36 | [#351](https://github.com/areal-project/AReaL/pull/351) | MERGED | 2025-09-26 | **0.6290** | 0.90/0.75/0.77/0.25 | `-` | `phaseC_time_floor:T1_early` | feat: support NPU and vLLM |
| 37 | [#804](https://github.com/areal-project/AReaL/pull/804) | MERGED | 2026-01-07 | **0.6187** | 0.68/0.68/0.60/0.44 | `-` | `phaseD_top_arch_score` | [Feature] Tree training support (Megatron Engine) for agentic RL |
| 38 | [#1310](https://github.com/areal-project/AReaL/pull/1310) | MERGED | 2026-05-20 | **0.6186** | 0.44/0.68/0.58/0.77 | `nixl_ipc_p2p_weight_sync, tinker_training_service_api` | `phaseD_top_arch_score` | feat(awex): add colocated CUDA IPC weight transfer |
| 39 | [#925](https://github.com/areal-project/AReaL/pull/925) | MERGED | 2026-02-13 | **0.6183** | 0.70/0.59/0.34/0.77 | `fp8_fp4_qat_low_precision` | `phaseD_top_arch_score` | refactor(utils): reorganize domain-specific utils into natural h |
| 40 | [#154](https://github.com/areal-project/AReaL/pull/154) | MERGED | 2025-08-01 | **0.6179** | 0.99/0.73/0.63/0.25 | `-` | `phaseC_time_floor:T1_early` | Refactor stage #1: AReaL-lite |
| 41 | [#1120](https://github.com/areal-project/AReaL/pull/1120) | MERGED | 2026-04-08 | **0.6132** | 0.92/0.75/0.73/0.25 | `-` | `phaseD_top_arch_score` | feat(infra): add distributed data loading service |
| 42 | [#1223](https://github.com/areal-project/AReaL/pull/1223) | MERGED | 2026-04-23 | **0.6050** | 0.62/0.69/0.65/0.44 | `-` | `phaseB_domain_floor:07` | feat: CP-local loss and configurable CUDA memory profiling |
| 43 | [#539](https://github.com/areal-project/AReaL/pull/539) | MERGED | 2025-11-10 | **0.5951** | 0.76/0.76/0.82/0.25 | `-` | `phaseB_domain_floor:07` | feat: introduces session-centric tracing APIs |
| 44 | [#807](https://github.com/areal-project/AReaL/pull/807) | MERGED | 2026-01-08 | **0.5839** | 0.63/0.68/0.55/0.44 | `-` | `phaseB_domain_floor:07` | feat(archon): add torch.compile support and profiling tools |
| 45 | [#304](https://github.com/areal-project/AReaL/pull/304) | MERGED | 2025-09-26 | **0.5605** | 0.45/0.72/0.82/0.39 | `-` | `phaseC_time_floor:T1_early` | Lora Feature |

## 二、1-to-N RFC 与多方案竞标对照组（Top 12）

### Issue [#1490](https://github.com/areal-project/AReaL/issues/1490) · [Feature/RFC] Evidence-grounded Memory Service for self-evolving agents (10 PRs)
- **[CLOSED]** [#1504](https://github.com/areal-project/AReaL/pull/1504) (2026-07-13, core=7, threads=6) — [codex] add evidence-grounded Memory candidate revisions
- **[CLOSED]** [#1506](https://github.com/areal-project/AReaL/pull/1506) (2026-07-13, core=10, threads=6) — [codex] define release-pinned Memory runtime contracts
- **[CLOSED]** [#1513](https://github.com/areal-project/AReaL/pull/1513) (2026-07-13, core=15, threads=4) — [codex] add async Memory coordinator for agents
- **[CLOSED]** [#1491](https://github.com/areal-project/AReaL/pull/1491) (2026-07-07, core=5, threads=2) — [codex] add immutable Memory Service evidence ledger
- **[CLOSED]** [#1508](https://github.com/areal-project/AReaL/pull/1508) (2026-07-13, core=10, threads=2) — [codex] define graph-bound Memory release control records
- **[CLOSED]** [#1511](https://github.com/areal-project/AReaL/pull/1511) (2026-07-13, core=13, threads=2) — [codex] enforce active Memory assignments at runtime
- **[CLOSED]** [#1509](https://github.com/areal-project/AReaL/pull/1509) (2026-07-13, core=11, threads=1) — [codex] attest actual Memory runtime source reads
- **[CLOSED]** [#1505](https://github.com/areal-project/AReaL/pull/1505) (2026-07-13, core=9, threads=0) — [codex] add immutable Memory release manifests
### Issue [#1381](https://github.com/areal-project/AReaL/issues/1381) · [Roadmap] 2026 H2 Milestones (6 PRs)
- **[MERGED]** [#1390](https://github.com/areal-project/AReaL/pull/1390) (2026-06-05, core=0, threads=5) — docs(roadmap): add 2026 Q2 and H2 milestones
- **[MERGED]** [#1567](https://github.com/areal-project/AReaL/pull/1567) (2026-07-29, core=0, threads=0) — docs: allow ray scheduler in agent workflow compatibility notes
- **[OPEN]** [#1410](https://github.com/areal-project/AReaL/pull/1410) (2026-06-15, core=6, threads=7) — feat(experimental): Diffusion RL post-training — Phase 1 PoC (SD1.5 + LoRA + REINFORC
- **[OPEN]** [#1487](https://github.com/areal-project/AReaL/pull/1487) (2026-07-04, core=4, threads=2) — feat(workflow): add stage-1 stepwise reward plumbing
- **[CLOSED]** [#1576](https://github.com/areal-project/AReaL/pull/1576) (2026-08-04, core=5, threads=0) — feat(workflow): add OpenEnvWorkflow adapter for HuggingFace OpenEnv
- **[OPEN]** [#1849](https://github.com/areal-project/AReaL/pull/1849) (2026-10-30, core=1, threads=0) — feat(tools): add offline Autopilot analysis
### Issue [#907](https://github.com/areal-project/AReaL/issues/907) · [Roadmap] 2026 Q1 Milestones (5 PRs)
- **[MERGED]** [#1140](https://github.com/areal-project/AReaL/pull/1140) (2026-04-07, core=3, threads=9) — feat(engine): support direct engine construction via from_pretrained without config d
- **[MERGED]** [#1231](https://github.com/areal-project/AReaL/pull/1231) (2026-04-22, core=4, threads=5) — feat: introduce Daytona cloud sandbox backend
- **[MERGED]** [#908](https://github.com/areal-project/AReaL/pull/908) (2026-02-06, core=0, threads=3) — docs: update roadmap to Q1 2026 and improve CI/CD documentation
- **[MERGED]** [#1113](https://github.com/areal-project/AReaL/pull/1113) (2026-03-30, core=3, threads=1) — feat(utils): add Trackio experiment tracking backend
- **[OPEN]** [#997](https://github.com/areal-project/AReaL/pull/997) (2026-03-06, core=0, threads=8) — docs: add reward function customization guide
### Issue [#1374](https://github.com/areal-project/AReaL/issues/1374) · [Feature] Operator CLI (`areal`) for the v2 microservice architecture (3 PRs)
- **[MERGED]** [#1390](https://github.com/areal-project/AReaL/pull/1390) (2026-06-05, core=0, threads=5) — docs(roadmap): add 2026 Q2 and H2 milestones
- **[CLOSED]** [#1375](https://github.com/areal-project/AReaL/pull/1375) (2026-05-28, core=23, threads=1) — feat: Initial scaffold for the v2 microservice operator CLI
- **[CLOSED]** [#1682](https://github.com/areal-project/AReaL/pull/1682) (2026-09-06, core=14, threads=0) — feat(v2): add `areal weight-update` operator console
### Issue [#542](https://github.com/areal-project/AReaL/issues/542) · [Roadmap] 2025 Q4 Milestones (4 PRs)
- **[MERGED]** [#574](https://github.com/areal-project/AReaL/pull/574) (2025-11-13, core=0, threads=7) — ci: automatically tag the dev image upon new releases
- **[MERGED]** [#552](https://github.com/areal-project/AReaL/pull/552) (2025-11-07, core=2, threads=6) — feat: add grpo trainer and simplify gsm8k grpo example
- **[MERGED]** [#908](https://github.com/areal-project/AReaL/pull/908) (2026-02-06, core=0, threads=3) — docs: update roadmap to Q1 2026 and improve CI/CD documentation
- **[CLOSED]** [#634](https://github.com/areal-project/AReaL/pull/634) (2025-11-26, core=10, threads=3) — [wip] refactor: apply `PPOTrainer` and `SFTTrainer` in example scripts
### Issue [#963](https://github.com/areal-project/AReaL/issues/963) · [Feature] Ray Support for Multinode vLLM Instances and Proxy Server (2 PRs)
- **[MERGED]** [#966](https://github.com/areal-project/AReaL/pull/966) (2026-03-02, core=5, threads=16) — Ray placement group refactor and preliminary architecture for multinode inference ins
- **[CLOSED]** [#1161](https://github.com/areal-project/AReaL/pull/1161) (2026-04-10, core=4, threads=11) — feat(infra): Support for proxy server through RayScheduler
### Issue [#609](https://github.com/areal-project/AReaL/issues/609) · [Feature] Multi-Lora support to allow asynchronous RL finetuning for multiple tasks. (6 PRs)
- **[MERGED]** [#1123](https://github.com/areal-project/AReaL/pull/1123) (2026-03-31, core=6, threads=7) — feat: enable LoRA RL-training in Megatron via megatron-bridge
- **[MERGED]** [#621](https://github.com/areal-project/AReaL/pull/621) (2025-11-24, core=5, threads=6) — [Feat] Single LoRA functionality for ascend-vLLM
- **[MERGED]** [#679](https://github.com/areal-project/AReaL/pull/679) (2025-12-05, core=5, threads=6) — [Feat] XCCL-updates for single LoRA functionality for ascend-vLLM
- **[MERGED]** [#735](https://github.com/areal-project/AReaL/pull/735) (2025-12-16, core=2, threads=4) — Single-controller LoRA RL fine-tuning with vLLM
- **[MERGED]** [#1159](https://github.com/areal-project/AReaL/pull/1159) (2026-04-09, core=4, threads=2) — feat(engine): lora support for MoE models (single node/ cross node)
- **[MERGED]** [#796](https://github.com/areal-project/AReaL/pull/796) (2026-01-06, core=2, threads=1) — [Bug Fix] XCCL weight synchronization fix for the single controller lora
### Issue [#1695](https://github.com/areal-project/AReaL/issues/1695) · [2026 Open Source Camp Exclusive Issue] Improve offline data preparation with validat (5 PRs)
- **[OPEN]** [#1852](https://github.com/areal-project/AReaL/pull/1852) (2026-10-30, core=3, threads=0) — feat(dataset): add offline validation CLI and custom-dataset walkthrough
- **[OPEN]** [#1875](https://github.com/areal-project/AReaL/pull/1875) (2026-11-03, core=2, threads=0) — feat(data): improve offline data prep with validation, tutorials, image util tests
- **[OPEN]** [#1968](https://github.com/areal-project/AReaL/pull/1968) (2026-11-18, core=2, threads=0) — feat(dataset): validate prepared datasets offline
- **[OPEN]** [#1974](https://github.com/areal-project/AReaL/pull/1974) (2026-11-19, core=7, threads=0) — feat(dataset): add offline dataset validation
- **[OPEN]** [#1999](https://github.com/areal-project/AReaL/pull/1999) (2026-11-24, core=2, threads=0) — feat(dataset): validate disk-loaded columns and add CPU-only image tests
### Issue [#1209](https://github.com/areal-project/AReaL/issues/1209) · [BUG] RTensor._fetch_buffer leaks unboundedly on worker processes, crashes long-runni (5 PRs)
- **[MERGED]** [#1281](https://github.com/areal-project/AReaL/pull/1281) (2026-04-27, core=5, threads=8) — feat(engine): add Megatron support for Qwen2.5-VL
- **[MERGED]** [#1282](https://github.com/areal-project/AReaL/pull/1282) (2026-04-28, core=11, threads=3) — fix(infra): drain RTensor _fetch_buffer on all consumer workers
- **[MERGED]** [#1297](https://github.com/areal-project/AReaL/pull/1297) (2026-04-30, core=1, threads=1) — fix(infra): gate RTensor.remotize on DP-head to plug _storage leak
- **[MERGED]** [#1402](https://github.com/areal-project/AReaL/pull/1402) (2026-06-09, core=5, threads=0) — fix(engine): default shard_ids=None on clear_batches across all engines
- **[MERGED]** [#1800](https://github.com/areal-project/AReaL/pull/1800) (2026-10-17, core=2, threads=0) — fix(trainer): drain single-teacher RTensor input caches
### Issue [#2014](https://github.com/areal-project/AReaL/issues/2014) · [RFC] Prefix-aware LCP trie packing for tree_attn/tree.py (-28.5% packed trees, -38.0 (2 PRs)
- **[OPEN]** [#2021](https://github.com/areal-project/AReaL/pull/2021) (2026-11-29, core=1, threads=0) — perf(tree_attn): vectorize CPU bitmask and sparse block index precomputation
- **[OPEN]** [#2022](https://github.com/areal-project/AReaL/pull/2022) (2026-11-29, core=2, threads=0) — feat(tree_attn): add PrefixPack-RSI prefix-aware trie packing scheduler
### Issue [#1117](https://github.com/areal-project/AReaL/issues/1117) · [Feature] `RTensor` optimization: caching and IPC backend (2 PRs)
- **[MERGED]** [#1122](https://github.com/areal-project/AReaL/pull/1122) (2026-03-31, core=1, threads=2) — feat(infra): add client-side fetch buffer for RTensor
- **[CLOSED]** [#1133](https://github.com/areal-project/AReaL/pull/1133) (2026-04-02, core=3, threads=10) — feat(infra): add SharedMemory IPC fast-path for RTensor
### Issue [#1423](https://github.com/areal-project/AReaL/issues/1423) · [Feature] Configurable loss aggregation level — token / seq / prompt mean (ScaleRL §3 (3 PRs)
- **[MERGED]** [#1546](https://github.com/areal-project/AReaL/pull/1546) (2026-07-18, core=9, threads=8) — feat(ppo): make loss aggregation configurable
- **[CLOSED]** [#1417](https://github.com/areal-project/AReaL/pull/1417) (2026-06-16, core=6, threads=4) — feat(ppo): add actor loss aggregation modes
- **[CLOSED]** [#1443](https://github.com/areal-project/AReaL/pull/1443) (2026-06-26, core=5, threads=3) — feat(ppo): support actor loss aggregation modes

## 三、架构墓地 / 被淘汰或大规模替换设计（Top 15）

| PR | 状态 | 日期 | 删/增行数 | 墓地原因 | 标题 |
| :--- | :---: | :---: | --: | :--- | :--- |
| [#390](https://github.com/areal-project/AReaL/pull/390) | MERGED | 2025-09-26 | -609/+16 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "Lora Feature" |
| [#880](https://github.com/areal-project/AReaL/pull/880) | MERGED | 2026-02-04 | -60582/+8 | `deprecation_or_removal_title,mass_deletion` | refactor: streamline CLI usage and remove unused files |
| [#806](https://github.com/areal-project/AReaL/pull/806) | MERGED | 2026-01-07 | -56418/+44 | `deprecation_or_removal_title,mass_deletion` | chore: remove legacy code, config, and documentation |
| [#1467](https://github.com/areal-project/AReaL/pull/1467) | MERGED | 2026-07-02 | -2570/+0 | `deprecation_or_removal_title,mass_deletion` | chore(swe): remove unused SWE SFT dataset loader |
| [#323](https://github.com/areal-project/AReaL/pull/323) | MERGED | 2025-09-14 | -83/+143 | `revert_title,deprecation_or_removal_title` | fix: revert the order of evaluation and recover in entrypoints, fix all uni |
| [#433](https://github.com/areal-project/AReaL/pull/433) | MERGED | 2025-10-11 | -129/+94 | `revert_title,deprecation_or_removal_title` | Revert "Bump v0.3.4" |
| [#1057](https://github.com/areal-project/AReaL/pull/1057) | MERGED | 2026-03-19 | -18/+0 | `revert_title,deprecation_or_removal_title` | Revert "feat: estimators for kl divergence" |
| [#887](https://github.com/areal-project/AReaL/pull/887) | MERGED | 2026-02-04 | -0/+8 | `revert_title,deprecation_or_removal_title` | Revert "fix(archon): enable torch.compile for attention_norm/ffn_norm" |
| [#279](https://github.com/areal-project/AReaL/pull/279) | MERGED | 2025-08-27 | -1/+0 | `revert_title,deprecation_or_removal_title` | fix: revert setting context parallel size when using ulysses |
| [#34](https://github.com/areal-project/AReaL/pull/34) | MERGED | 2025-04-27 | -1612/+7135 | `low_survival_dead_code` | Merge updates from ant repository. |
| [#6](https://github.com/areal-project/AReaL/pull/6) | MERGED | 2025-03-11 | -1707/+6486 | `low_survival_dead_code` | Update release v0.1.2 |
| [#47](https://github.com/areal-project/AReaL/pull/47) | MERGED | 2025-05-26 | -4556/+2358 | `low_survival_dead_code` | Support asynchronous RL training, Qwen3, and the latest SGLang |
| [#660](https://github.com/areal-project/AReaL/pull/660) | MERGED | 2025-12-03 | -5150/+1368 | `mass_deletion` | refactor: apply PPOTrainer and SFTTrainer in example scripts |
| [#1044](https://github.com/areal-project/AReaL/pull/1044) | MERGED | 2026-03-24 | -2119/+2452 | `deprecation_or_removal_title` | refactor(api): migrate allocation_mode to per-engine backend fields |
| [#297](https://github.com/areal-project/AReaL/pull/297) | MERGED | 2025-09-05 | -1635/+635 | `mass_deletion` | refactor: refactor examples structure, make fsdp and ulysses use independen |
