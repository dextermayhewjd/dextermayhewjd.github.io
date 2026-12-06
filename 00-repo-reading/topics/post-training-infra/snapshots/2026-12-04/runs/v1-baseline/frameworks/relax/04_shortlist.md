> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 架构演进精读清单：`relax` (`redai-studio/Relax`)

- **入选主线 PR 数**: 35（来自 698 总 PR，压缩比 **19.9:1**）
- **覆盖时间段**: T1_early=6 | T2_mid=6 | T3_recent=23

## 一、主线架构演进 Top 清单（按 `arch_score` 排序）

| # | PR | 状态 | 日期 | 总分 | Impact/Surv/Cons/Diff | 命中概念 | 入选理由 | 标题 |
| --: | :--- | :---: | :---: | --: | :---: | :--- | :--- | :--- |
| 1 | [#761](https://github.com/redai-studio/Relax/pull/761) | MERGED | 2026-11-23 | **0.9695** | 0.96/0.81/0.67/0.76 | `multimodal_vlm_omni_rl` | `phaseA_cold_start_frontier` | feat(replay): add router and multimodal replay manager |
| 2 | [#257](https://github.com/redai-studio/Relax/pull/257) | MERGED | 2026-10-04 | **0.8703** | 0.81/0.80/0.67/0.77 | `on_policy_distillation_opd` | `phaseA_cold_start_frontier` | 【Task.31】feat(dpo): add pair-aware DPO training |
| 3 | [#256](https://github.com/redai-studio/Relax/pull/256) | MERGED | 2026-10-21 | **0.8700** | 0.77/0.80/0.82/0.63 | `transfer_queue_buffer` | `phaseA_cold_start_frontier` | feat(data-plane): enable RDMA transport for TransferQueue |
| 4 | [#682](https://github.com/redai-studio/Relax/pull/682) | OPEN | 2026-11-14 | **0.8689** | 0.95/0.50/0.77/0.76 | `multimodal_vlm_omni_rl` | `phaseA_cold_start_frontier` | 【No.1 2/4】feat(weight-sync): consume checkpoint deltas over shar |
| 5 | [#683](https://github.com/redai-studio/Relax/pull/683) | OPEN | 2026-11-14 | **0.8446** | 0.96/0.50/0.66/0.76 | `multimodal_vlm_omni_rl` | `phaseA_cold_start_frontier` | 【No.1 3/4】feat(weight-sync): transfer versioned checkpoints over |
| 6 | [#461](https://github.com/redai-studio/Relax/pull/461) | MERGED | 2026-10-22 | **0.8293** | 0.93/0.85/0.72/0.50 | `-` | `phaseA_cold_start_frontier` | feat(training): [1/4] integrate SFT data and recovery contracts |
| 7 | [#705](https://github.com/redai-studio/Relax/pull/705) | MERGED | 2026-11-25 | **0.8192** | 0.83/0.79/0.87/0.44 | `-` | `phaseA_cold_start_frontier` | feat(recovery): add local recovery for Rollout and ActorFwd |
| 8 | [#469](https://github.com/redai-studio/Relax/pull/469) | MERGED | 2026-10-26 | **0.7951** | 0.81/0.90/0.75/0.44 | `-` | `phaseA_cold_start_frontier` | feat(megatron): [3/4] integrate Qwen3.8 training and model opera |
| 9 | [#758](https://github.com/redai-studio/Relax/pull/758) | MERGED | 2026-11-26 | **0.7777** | 0.76/0.70/0.73/0.44 | `-` | `phaseD_top_arch_score` | feat(fsdp-turbo): add fsdp-turbo backend |
| 10 | [#694](https://github.com/redai-studio/Relax/pull/694) | MERGED | 2026-11-18 | **0.7603** | 0.87/0.76/0.69/0.44 | `-` | `phaseD_top_arch_score` | feat(diffusion): add SenseNova ART RL on the SFT model |
| 11 | [#476](https://github.com/redai-studio/Relax/pull/476) | MERGED | 2026-11-16 | **0.7315** | 0.77/0.55/0.44/0.70 | `lora_online_serving_rl` | `phaseD_top_arch_score` | 【No.7 2/2】feat(lora): publish immutable adapters for resident se |
| 12 | [#626](https://github.com/redai-studio/Relax/pull/626) | MERGED | 2026-12-02 | **0.7171** | 0.62/0.76/0.70/0.44 | `-` | `phaseD_top_arch_score` | perf(weight-sync): sync weights directly from the GPU source and |
| 13 | [#767](https://github.com/redai-studio/Relax/pull/767) | MERGED | 2026-11-24 | **0.7000** | 0.54/0.76/0.63/0.77 | `fp8_fp4_qat_low_precision` | `phaseD_top_arch_score` | feat(Qwen3.8): Support FP8 SFT and BF16 Reference Runs |
| 14 | [#518](https://github.com/redai-studio/Relax/pull/518) | MERGED | 2026-10-30 | **0.6964** | 0.72/0.65/0.38/0.70 | `moe_routing_replay_r2_r3` | `phaseB_domain_floor:02` | fix: reduce R3 memory usage and fix async agentic rollout bugs |
| 15 | [#842](https://github.com/redai-studio/Relax/pull/842) | MERGED | 2026-12-03 | **0.6961** | 0.73/0.55/0.59/0.50 | `-` | `phaseD_top_arch_score` | feat(megatron): Support Megatron FSDP |
| 16 | [#363](https://github.com/redai-studio/Relax/pull/363) | MERGED | 2026-11-13 | **0.6931** | 0.57/0.76/0.82/0.55 | `straggler_fault_tolerance` | `phaseB_domain_floor:02` | 【No.11】feat(straggler): low-overhead per-rank straggler profiler |
| 17 | [#677](https://github.com/redai-studio/Relax/pull/677) | OPEN | 2026-11-14 | **0.6880** | 0.72/0.50/0.79/0.44 | `-` | `phaseD_top_arch_score` | 【No.3 1/3】feat(inference): separate rollout ownership from workl |
| 18 | [#691](https://github.com/redai-studio/Relax/pull/691) | MERGED | 2026-11-16 | **0.6828** | 0.63/0.83/0.48/0.44 | `-` | `phaseB_domain_floor:07` | perf(qwen38): add opt-in CuTe QSA and CP optimizations |
| 19 | [#729](https://github.com/redai-studio/Relax/pull/729) | OPEN | 2026-11-19 | **0.6716** | 0.91/0.50/0.52/0.44 | `-` | `phaseD_top_arch_score` | 【No.3 3a/3】feat(inference): coordinate shared GPU resources and  |
| 20 | [#470](https://github.com/redai-studio/Relax/pull/470) | MERGED | 2026-10-28 | **0.6635** | 0.87/0.83/0.67/0.25 | `-` | `phaseD_top_arch_score` | feat(qwen35): [4/4] integrate optimized training recipes and gua |
| 21 | [#555](https://github.com/redai-studio/Relax/pull/555) | MERGED | 2026-11-09 | **0.6579** | 0.89/0.80/0.41/0.33 | `-` | `phaseB_domain_floor:07` | feat(agentic): add trajectory and training observability |
| 22 | [#437](https://github.com/redai-studio/Relax/pull/437) | MERGED | 2026-10-14 | **0.6309** | 0.59/0.55/0.47/0.84 | `on_policy_distillation_opd, multimodal_vlm_omni_rl` | `phaseC_time_floor:T2_mid` | refactor(opd): use native SGLang image processing |
| 23 | [#440](https://github.com/redai-studio/Relax/pull/440) | MERGED | 2026-10-18 | **0.6267** | 0.75/0.79/0.63/0.28 | `-` | `phaseD_top_arch_score` | feat(algorithms): add score centering policy loss |
| 24 | [#498](https://github.com/redai-studio/Relax/pull/498) | MERGED | 2026-11-02 | **0.6215** | 0.74/0.57/0.44/0.50 | `-` | `phaseD_top_arch_score` | feat(keye-vl2): support text and image RL training |
| 25 | [#805](https://github.com/redai-studio/Relax/pull/805) | MERGED | 2026-11-26 | **0.6091** | 0.71/0.58/0.47/0.39 | `-` | `phaseD_top_arch_score` | refactor(rollout)!: replace SlimeRouter with native routing |
| 26 | [#382](https://github.com/redai-studio/Relax/pull/382) | OPEN | 2026-09-27 | **0.5979** | 0.65/0.50/0.44/0.61 | `prefix_cache_session_affinity` | `phaseC_time_floor:T2_mid` | 【No.7】feat(lora): immutable version publication, session binding |
| 27 | [#255](https://github.com/redai-studio/Relax/pull/255) | OPEN | 2026-08-10 | **0.5736** | 0.73/0.50/0.36/0.61 | `lora_online_serving_rl` | `phaseC_time_floor:T1_early` | Feat/task25 mixture of lora |
| 28 | [#377](https://github.com/redai-studio/Relax/pull/377) | OPEN | 2026-09-25 | **0.5661** | 0.85/0.50/0.44/0.39 | `-` | `phaseC_time_floor:T2_mid` | 【No.7】feat(lora): implement immutable adapter publication and se |
| 29 | [#279](https://github.com/redai-studio/Relax/pull/279) | MERGED | 2026-08-26 | **0.5455** | 0.66/0.71/0.45/0.33 | `-` | `phaseC_time_floor:T1_early` | feat(replay): add deterministic trajectory replay |
| 30 | [#370](https://github.com/redai-studio/Relax/pull/370) | OPEN | 2026-09-24 | **0.5334** | 0.64/0.50/0.80/0.25 | `-` | `phaseC_time_floor:T2_mid` | 【No.4】GenRM 弹性扩缩容与自动伸缩 |
| 31 | [#350](https://github.com/redai-studio/Relax/pull/350) | MERGED | 2026-09-22 | **0.5234** | 0.43/0.61/0.33/0.70 | `moe_routing_replay_r2_r3` | `phaseC_time_floor:T2_mid` | refactor(device): optimize `device.py` code structure |
| 32 | [#205](https://github.com/redai-studio/Relax/pull/205) | MERGED | 2026-08-18 | **0.5222** | 0.58/0.76/0.63/0.25 | `-` | `phaseC_time_floor:T1_early` | 【NO.28】实现 RLOO advantage estimator |
| 33 | [#274](https://github.com/redai-studio/Relax/pull/274) | OPEN | 2026-08-14 | **0.5191** | 0.67/0.50/0.22/0.68 | `on_policy_distillation_opd` | `phaseC_time_floor:T1_early` | feat(opd): [Task.39] EOPD cross-architecture distillation (arXiv |
| 34 | [#148](https://github.com/redai-studio/Relax/pull/148) | MERGED | 2026-07-28 | **0.4872** | 0.23/0.81/0.37/0.77 | `speculative_decoding_rollout` | `phaseC_time_floor:T1_early` | fix(convert): reconcile HF export index and supplement missing M |
| 35 | [#202](https://github.com/redai-studio/Relax/pull/202) | MERGED | 2026-08-06 | **0.4678** | 0.50/0.70/0.51/0.25 | `-` | `phaseC_time_floor:T1_early` | feat(rl): implement REINFORCE++ variants with global normalizati |

## 二、1-to-N RFC 与多方案竞标对照组（Top 12）

### Issue [#321](https://github.com/redai-studio/Relax/issues/321) · Relax 开源贡献者计划第二期｜活动流程指南 🚀 (51 PRs)
- **[MERGED]** [#737](https://github.com/redai-studio/Relax/pull/737) (2026-11-19, core=7, threads=16) — 【No.13 5/N】refactor(args): read declared fsdp/tq/opd args directly
- **[MERGED]** [#764](https://github.com/redai-studio/Relax/pull/764) (2026-11-22, core=13, threads=5) — 【No.13 8/N】refactor(args): read declared `task_type`/`loss_type`/`hybrid`/`advantage_
- **[MERGED]** [#330](https://github.com/redai-studio/Relax/pull/330) (2026-09-18, core=2, threads=3) — 【No.9】 feat(rollout): add stop-reason distribution and turn percentiles
- **[MERGED]** [#710](https://github.com/redai-studio/Relax/pull/710) (2026-11-17, core=11, threads=3) — 【No.13 4/N】refactor(args): read fully_async / sft_chunked_logits directly instead of 
- **[MERGED]** [#754](https://github.com/redai-studio/Relax/pull/754) (2026-11-20, core=8, threads=3) — 【No.13 6/N】refactor(args): read declared rollout/reward/metric args directly instead 
- **[MERGED]** [#638](https://github.com/redai-studio/Relax/pull/638) (2026-11-11, core=2, threads=2) — 【No.13 1/N】refactor(agentic_obs): read declared rollout/reward args directly instead 
- **[MERGED]** [#676](https://github.com/redai-studio/Relax/pull/676) (2026-11-14, core=3, threads=2) — 【No.13 3/N】refactor(metrics,replay): read core training args directly
- **[MERGED]** [#329](https://github.com/redai-studio/Relax/pull/329) (2026-09-18, core=3, threads=1) — 【No.6】feat(rollout): add full-response repetition diagnostics
### Issue [#123](https://github.com/redai-studio/Relax/issues/123) · [Contributor Program][Task 18] Add a format-aware reward router with startup validati (65 PRs)
- **[MERGED]** [#758](https://github.com/redai-studio/Relax/pull/758) (2026-11-21, core=26, threads=100) — feat(fsdp-turbo): add fsdp-turbo backend
- **[MERGED]** [#395](https://github.com/redai-studio/Relax/pull/395) (2026-09-30, core=0, threads=13) — ci(welcome): focus on contributor guidance
- **[MERGED]** [#394](https://github.com/redai-studio/Relax/pull/394) (2026-09-30, core=0, threads=12) — ci(bypass): add reusable bypass gates
- **[MERGED]** [#781](https://github.com/redai-studio/Relax/pull/781) (2026-11-24, core=1, threads=12) — feat(mtp): support shared-weight draft training depths
- **[MERGED]** [#392](https://github.com/redai-studio/Relax/pull/392) (2026-09-30, core=0, threads=11) — ci(config): add shared configuration and ownership
- **[MERGED]** [#396](https://github.com/redai-studio/Relax/pull/396) (2026-09-30, core=0, threads=11) — docs(skills): guide CI operations through APIs
- **[MERGED]** [#836](https://github.com/redai-studio/Relax/pull/836) (2026-11-29, core=1, threads=6) — perf(score-centering): speed up rollout candidate capture and parsing
- **[MERGED]** [#851](https://github.com/redai-studio/Relax/pull/851) (2026-11-30, core=0, threads=5) — fix(mini-swe-agent): fix false-positive R2E rewards from terminal log matching
### Issue [#86](https://github.com/redai-studio/Relax/issues/86) · Relax 开源贡献者招募·第一期 正式任务发布！ (9 PRs)
- **[MERGED]** [#146](https://github.com/redai-studio/Relax/pull/146) (2026-07-27, core=3, threads=3) — fix(megatron): make FP16 optimizer settings configurable
- **[MERGED]** [#94](https://github.com/redai-studio/Relax/pull/94) (2026-07-25, core=0, threads=1) — 【No.10】 test(rewards): add DAPO math utils coverage
- **[MERGED]** [#103](https://github.com/redai-studio/Relax/pull/103) (2026-07-25, core=0, threads=1) — test(data): cover multimodal prompt length filtering
- **[MERGED]** [#164](https://github.com/redai-studio/Relax/pull/164) (2026-07-28, core=0, threads=0) — 【No.017】Replace DeepEyes processor file override with dynamic registration
- **[CLOSED]** [#168](https://github.com/redai-studio/Relax/pull/168) (2026-07-29, core=16, threads=2) — 【No.35】 feat(doctor): add config doctor dry-run
- **[CLOSED]** [#229](https://github.com/redai-studio/Relax/pull/229) (2026-08-03, core=2, threads=1) — perf(megatron): reuse process groups for colocate weight sync
- **[CLOSED]** [#98](https://github.com/redai-studio/Relax/pull/98) (2026-07-25, core=0, threads=0) — test: add DAPO math reward unit tests
- **[CLOSED]** [#159](https://github.com/redai-studio/Relax/pull/159) (2026-07-28, core=0, threads=0) — 【No.14】test(data): add multimodal prompt length unit tests
### Issue [#71](https://github.com/redai-studio/Relax/issues/71) · [RFC] Unified Inference Service (6 PRs)
- **[CLOSED]** [#347](https://github.com/redai-studio/Relax/pull/347) (2026-09-21, core=47, threads=22) — 【No.3】unify role inference infrastructure
- **[OPEN]** [#677](https://github.com/redai-studio/Relax/pull/677) (2026-11-14, core=22, threads=21) — 【No.3 1/3】feat(inference): separate rollout ownership from workloads
- **[CLOSED]** [#368](https://github.com/redai-studio/Relax/pull/368) (2026-09-24, core=48, threads=12) — 【No.3】feat(inference): Unified Inference Service
- **[OPEN]** [#729](https://github.com/redai-studio/Relax/pull/729) (2026-11-19, core=44, threads=11) — 【No.3 3a/3】feat(inference): coordinate shared GPU resources and inference phases
- **[CLOSED]** [#356](https://github.com/redai-studio/Relax/pull/356) (2026-09-22, core=34, threads=6) — 【No.3】feat(inference): unify Rollout, GenRM, and Teacher service
- **[CLOSED]** [#428](https://github.com/redai-studio/Relax/pull/428) (2026-10-11, core=33, threads=0) — fix(genrm): integrate unified inference and elastic scaling
### Issue [#410](https://github.com/redai-studio/Relax/issues/410) · 【No.1】跨异构部署的增量权重同步引擎 - RFC (5 PRs)
- **[OPEN]** [#682](https://github.com/redai-studio/Relax/pull/682) (2026-11-14, core=74, threads=32) — 【No.1 2/4】feat(weight-sync): consume checkpoint deltas over shared storage
- **[OPEN]** [#683](https://github.com/redai-studio/Relax/pull/683) (2026-11-14, core=75, threads=23) — 【No.1 3/4】feat(weight-sync): transfer versioned checkpoints over TCP
- **[OPEN]** [#684](https://github.com/redai-studio/Relax/pull/684) (2026-11-14, core=80, threads=19) — 【No.1 4/4】perf(weight-sync): reuse source shards and reduce verification work
- **[OPEN]** [#565](https://github.com/redai-studio/Relax/pull/565) (2026-11-05, core=31, threads=3) — feat(weight-sync): add lossless disk and TCP memory updates
- **[OPEN]** [#568](https://github.com/redai-studio/Relax/pull/568) (2026-11-05, core=21, threads=2) — 【No.1】feat(weight-sync): add versioned FULL checkpoint export
### Issue [#709](https://github.com/redai-studio/Relax/issues/709) · [Tracking] `getattr(args, ...)` default fallback cleanup (12 PRs)
- **[MERGED]** [#737](https://github.com/redai-studio/Relax/pull/737) (2026-11-19, core=7, threads=16) — 【No.13 5/N】refactor(args): read declared fsdp/tq/opd args directly
- **[MERGED]** [#764](https://github.com/redai-studio/Relax/pull/764) (2026-11-22, core=13, threads=5) — 【No.13 8/N】refactor(args): read declared `task_type`/`loss_type`/`hybrid`/`advantage_
- **[MERGED]** [#710](https://github.com/redai-studio/Relax/pull/710) (2026-11-17, core=11, threads=3) — 【No.13 4/N】refactor(args): read fully_async / sft_chunked_logits directly instead of 
- **[MERGED]** [#754](https://github.com/redai-studio/Relax/pull/754) (2026-11-20, core=8, threads=3) — 【No.13 6/N】refactor(args): read declared rollout/reward/metric args directly instead 
- **[MERGED]** [#881](https://github.com/redai-studio/Relax/pull/881) (2026-12-03, core=1, threads=3) — 【No.13 30/N】refactor(examples): read rollout and training args directly
- **[MERGED]** [#638](https://github.com/redai-studio/Relax/pull/638) (2026-11-11, core=2, threads=2) — 【No.13 1/N】refactor(agentic_obs): read declared rollout/reward args directly instead 
- **[MERGED]** [#676](https://github.com/redai-studio/Relax/pull/676) (2026-11-14, core=3, threads=2) — 【No.13 3/N】refactor(metrics,replay): read core training args directly
- **[MERGED]** [#671](https://github.com/redai-studio/Relax/pull/671) (2026-11-13, core=1, threads=1) — 【No.13 2/N】refactor(sglang_rollout): read declared rollout args directly instead of g
### Issue [#402](https://github.com/redai-studio/Relax/issues/402) · 【No.12】故障事件时间线与查询接口 - RFC (3 PRs)
- **[MERGED]** [#484](https://github.com/redai-studio/Relax/pull/484) (2026-10-25, core=11, threads=20) — 【No.12 2/3】feat(fault-events): observe local recovery and export OTel logs
- **[MERGED]** [#556](https://github.com/redai-studio/Relax/pull/556) (2026-11-04, core=10, threads=2) — 【No.12 3/3】feat(fault-events): verify global recovery and reuse OTel logs
- **[MERGED]** [#455](https://github.com/redai-studio/Relax/pull/455) (2026-10-19, core=7, threads=0) — 【No.12 1/3】feat(fault-events): add bounded history and read-only queries
### Issue [#218](https://github.com/redai-studio/Relax/issues/218) · 【Task.27】解耦算法配置接入 GDPO - RFC (2 PRs)
- **[CLOSED]** [#276](https://github.com/redai-studio/Relax/pull/276) (2026-08-14, core=16, threads=8) — 【Task.27】refactor(algorithms): declare each algorithm once in a registry
- **[CLOSED]** [#277](https://github.com/redai-studio/Relax/pull/277) (2026-08-14, core=16, threads=3) — 【Task.27】feat(algorithms): add GDPO multi-reward advantage estimator
### Issue [#351](https://github.com/redai-studio/Relax/issues/351) · 【No.4】GenRM 弹性扩缩容设计（RFC） (2 PRs)
- **[OPEN]** [#370](https://github.com/redai-studio/Relax/pull/370) (2026-09-24, core=11, threads=29) — 【No.4】GenRM 弹性扩缩容与自动伸缩
- **[CLOSED]** [#428](https://github.com/redai-studio/Relax/pull/428) (2026-10-11, core=33, threads=0) — fix(genrm): integrate unified inference and elastic scaling
### Issue [#418](https://github.com/redai-studio/Relax/issues/418) · 【No.7】不可变 LoRA 版本的在线发布、会话绑定与安全回收 - RFC (2 PRs)
- **[MERGED]** [#475](https://github.com/redai-studio/Relax/pull/475) (2026-10-23, core=3, threads=1) — 【No.7 1/2】feat(lora): add immutable adapter version state machine
- **[MERGED]** [#476](https://github.com/redai-studio/Relax/pull/476) (2026-10-23, core=15, threads=0) — 【No.7 2/2】feat(lora): publish immutable adapters for resident sessions
### Issue [#208](https://github.com/redai-studio/Relax/issues/208) · 【Task.31】DPO / Reward Modeling - RFC (2 PRs)
- **[MERGED]** [#257](https://github.com/redai-studio/Relax/pull/257) (2026-08-11, core=22, threads=7) — 【Task.31】feat(dpo): add pair-aware DPO training
- **[MERGED]** [#258](https://github.com/redai-studio/Relax/pull/258) (2026-08-11, core=14, threads=4) — 【Task.31】feat(rm): add reward modeling and preference evaluation
### Issue [#233](https://github.com/redai-studio/Relax/issues/233) · 【Task 40】P3O / Adaptive Policy Optimization 论文复现进展 (3 PRs)
- **[OPEN]** [#271](https://github.com/redai-studio/Relax/pull/271) (2026-08-13, core=2, threads=2) — fix(sglang): clamp deterministic sampler endpoints
- **[OPEN]** [#272](https://github.com/redai-studio/Relax/pull/272) (2026-08-13, core=24, threads=2) — 【Task 40】Feat(p3o): add ESS-adaptive policy optimization
- **[CLOSED]** [#234](https://github.com/redai-studio/Relax/pull/234) (2026-08-04, core=22, threads=0) — feat(p3o): add ESS-adaptive policy optimization

## 三、架构墓地 / 被淘汰或大规模替换设计（Top 15）

| PR | 状态 | 日期 | 删/增行数 | 墓地原因 | 标题 |
| :--- | :---: | :---: | --: | :--- | :--- |
| [#747](https://github.com/redai-studio/Relax/pull/747) | MERGED | 2026-11-23 | -912/+13 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "feat(sft): add Muon optimizer support" |
| [#805](https://github.com/redai-studio/Relax/pull/805) | MERGED | 2026-11-26 | -1772/+769 | `deprecation_or_removal_title` | refactor(rollout)!: replace SlimeRouter with native routing |
| [#296](https://github.com/redai-studio/Relax/pull/296) | MERGED | 2026-09-03 | -108/+108 | `deprecation_or_removal_title` | chore: migrate references from `redai-infra` to `redai-studio` |
| [#486](https://github.com/redai-studio/Relax/pull/486) | OPEN | 2026-10-26 | -53596/+7744 | `mass_deletion` | [DRAFT] feat(replay): add replay manager prototype |
| [#762](https://github.com/redai-studio/Relax/pull/762) | OPEN | 2026-11-22 | -3879/+23758 | `deprecation_or_removal_title` | 【No.3 3b/3】refactor(inference): migrate inference roles to a unified task c |
| [#740](https://github.com/redai-studio/Relax/pull/740) | OPEN | 2026-11-19 | -8143/+278 | `mass_deletion` | fix(agentic): prelaunch the first rollout step |
| [#869](https://github.com/redai-studio/Relax/pull/869) | OPEN | 2026-12-02 | -42/+38 | `deprecation_or_removal_title` | chore(recipes): migrate Megatron CE settings to CLI flags |
