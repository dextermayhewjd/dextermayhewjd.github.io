> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 架构演进精读清单：`prime-rl` (`PrimeIntellect-ai/prime-rl`)

- **入选主线 PR 数**: 45（来自 4520 总 PR，压缩比 **100.4:1**）
- **覆盖时间段**: T1_early=6 | T2_mid=6 | T3_recent=33

## 一、主线架构演进 Top 清单（按 `arch_score` 排序）

| # | PR | 状态 | 日期 | 总分 | Impact/Surv/Cons/Diff | 命中概念 | 入选理由 | 标题 |
| --: | :--- | :---: | :---: | --: | :---: | :--- | :--- | :--- |
| 1 | [#2746](https://github.com/PrimeIntellect-ai/prime-rl/pull/2746) | MERGED | 2026-06-27 | **0.8250** | 0.90/0.77/0.83/0.68 | `on_policy_distillation_opd` | `phaseB_domain_floor:03` | feat: algorithm abstraction — named algorithm classes + inline f |
| 2 | [#4456](https://github.com/PrimeIntellect-ai/prime-rl/pull/4456) | MERGED | 2026-11-25 | **0.7974** | 0.84/0.72/0.79/0.50 | `-` | `phaseA_cold_start_frontier` | feat: checkpoint in-queue and in-flight rollouts with memory sna |
| 3 | [#3861](https://github.com/PrimeIntellect-ai/prime-rl/pull/3861) | MERGED | 2026-10-29 | **0.7949** | 0.80/0.71/0.58/0.76 | `multimodal_vlm_omni_rl` | `phaseA_cold_start_frontier` | refactor(trainer)!: fold multimodal into trainer/vlm.py; one VLM |
| 4 | [#4365](https://github.com/PrimeIntellect-ai/prime-rl/pull/4365) | MERGED | 2026-11-09 | **0.7882** | 0.75/0.64/0.63/0.76 | `multimodal_vlm_omni_rl` | `phaseA_cold_start_frontier` | chore: bump vLLM to 0.33.0 (torch 2.14.0) |
| 5 | [#4551](https://github.com/PrimeIntellect-ai/prime-rl/pull/4551) | MERGED | 2026-11-23 | **0.7841** | 0.88/0.76/0.74/0.44 | `-` | `phaseA_cold_start_frontier` | feat(inkling2): add Inkling 2 Small RL support on H200 |
| 6 | [#4575](https://github.com/PrimeIntellect-ai/prime-rl/pull/4575) | MERGED | 2026-11-22 | **0.7700** | 0.75/0.63/0.59/0.68 | `nixl_ipc_p2p_weight_sync` | `phaseA_cold_start_frontier` | feat(inference): bidirectional KV transfer for P/D |
| 7 | [#2546](https://github.com/PrimeIntellect-ai/prime-rl/pull/2546) | MERGED | 2026-05-19 | **0.7635** | 0.75/0.67/0.75/0.77 | `on_policy_distillation_opd` | `phaseB_domain_floor:02` | feat: first-class sft+opd training modes |
| 8 | [#3313](https://github.com/PrimeIntellect-ai/prime-rl/pull/3313) | MERGED | 2026-08-21 | **0.7352** | 0.65/0.63/0.76/0.77 | `fully_async_and_staleness` | `phaseB_domain_floor:02` | feat: drop on in-queue staleness + first-class cancellation type |
| 9 | [#4466](https://github.com/PrimeIntellect-ai/prime-rl/pull/4466) | MERGED | 2026-11-12 | **0.7338** | 0.80/0.55/0.45/0.77 | `speculative_decoding_rollout, nixl_ipc_p2p_weight_sync` | `phaseA_cold_start_frontier` | feat: live draft swaps and sampling replay under speculative dec |
| 10 | [#4015](https://github.com/PrimeIntellect-ai/prime-rl/pull/4015) | MERGED | 2026-10-29 | **0.7321** | 0.80/0.68/0.78/0.44 | `-` | `phaseA_cold_start_frontier` | feat(modelexpress): test #3890 end to end on MX f24c721 (server  |
| 11 | [#4558](https://github.com/PrimeIntellect-ai/prime-rl/pull/4558) | MERGED | 2026-11-17 | **0.7287** | 0.66/0.55/0.65/0.68 | `nixl_ipc_p2p_weight_sync` | `phaseA_cold_start_frontier` | chore: bump vLLM to 0.34.0 |
| 12 | [#3651](https://github.com/PrimeIntellect-ai/prime-rl/pull/3651) | MERGED | 2026-10-20 | **0.7084** | 0.77/0.72/0.75/0.44 | `-` | `phaseD_top_arch_score` | Mario/overlap moe kernel integration |
| 13 | [#4375](https://github.com/PrimeIntellect-ai/prime-rl/pull/4375) | MERGED | 2026-11-03 | **0.7082** | 0.83/0.66/0.59/0.50 | `-` | `phaseD_top_arch_score` | feat: move the env server from verifiers into prime_rl.env |
| 14 | [#4620](https://github.com/PrimeIntellect-ai/prime-rl/pull/4620) | MERGED | 2026-11-26 | **0.7078** | 0.72/0.61/0.41/0.68 | `fp8_fp4_qat_low_precision` | `phaseD_top_arch_score` | feat(trainer): NVFP4 routed experts matching vLLM's online nvfp4 |
| 15 | [#3075](https://github.com/PrimeIntellect-ai/prime-rl/pull/3075) | MERGED | 2026-07-21 | **0.6982** | 0.69/0.69/0.58/0.76 | `multimodal_vlm_omni_rl` | `phaseB_domain_floor:06` | feat(sft): multimodal (VLM) SFT |
| 16 | [#3429](https://github.com/PrimeIntellect-ai/prime-rl/pull/3429) | MERGED | 2026-09-12 | **0.6906** | 0.87/0.70/0.68/0.50 | `-` | `phaseD_top_arch_score` | feat(models): add native Qwen3.5 family implementation |
| 17 | [#4743](https://github.com/PrimeIntellect-ai/prime-rl/pull/4743) | MERGED | 2026-11-26 | **0.6882** | 0.61/0.65/0.47/0.68 | `on_policy_distillation_opd` | `phaseB_domain_floor:01` | feat: keep training samples on the env workers, build micro batc |
| 18 | [#4791](https://github.com/PrimeIntellect-ai/prime-rl/pull/4791) | MERGED | 2026-11-26 | **0.6870** | 0.77/0.56/0.35/0.76 | `nixl_ipc_p2p_weight_sync, multimodal_vlm_omni_rl` | `phaseD_top_arch_score` | feat: remove the nixl weight broadcast |
| 19 | [#4273](https://github.com/PrimeIntellect-ai/prime-rl/pull/4273) | MERGED | 2026-10-28 | **0.6865** | 0.79/0.69/0.62/0.44 | `-` | `phaseD_top_arch_score` | feat(orchestrator): update the orchestrator config live through  |
| 20 | [#4253](https://github.com/PrimeIntellect-ai/prime-rl/pull/4253) | MERGED | 2026-10-25 | **0.6720** | 0.62/0.59/0.45/0.77 | `fully_async_and_staleness` | `phaseD_top_arch_score` | feat: rename off-policy steps to staleness |
| 21 | [#4324](https://github.com/PrimeIntellect-ai/prime-rl/pull/4324) | MERGED | 2026-11-04 | **0.6712** | 0.77/0.60/0.66/0.44 | `-` | `phaseD_top_arch_score` | feat(transport): serve trainer replacements from a background lo |
| 22 | [#2166](https://github.com/PrimeIntellect-ai/prime-rl/pull/2166) | MERGED | 2026-05-06 | **0.6702** | 0.81/0.63/0.41/0.77 | `fp8_fp4_qat_low_precision` | `phaseD_top_arch_score` | Feat: deep-gemm-fp8 |
| 23 | [#2473](https://github.com/PrimeIntellect-ai/prime-rl/pull/2473) | MERGED | 2026-05-21 | **0.6691** | 0.69/0.65/0.52/0.76 | `multimodal_vlm_omni_rl` | `phaseB_domain_floor:01` | feat: renderer-only multimodal path — rip MITO branch, pack pixe |
| 24 | [#1433](https://github.com/PrimeIntellect-ai/prime-rl/pull/1433) | MERGED | 2025-12-29 | **0.6487** | 0.60/0.50/0.67/0.77 | `lora_online_serving_rl` | `phaseC_time_floor:T2_mid` | [Feat] Multi-lora layer, data packing, optimizer, broadcast and  |
| 25 | [#4403](https://github.com/PrimeIntellect-ai/prime-rl/pull/4403) | MERGED | 2026-11-10 | **0.6405** | 0.72/0.61/0.53/0.44 | `-` | `phaseD_top_arch_score` | feat(orchestrator): adaptive concurrency on queued share and mar |
| 26 | [#4928](https://github.com/PrimeIntellect-ai/prime-rl/pull/4928) | MERGED | 2026-12-03 | **0.6405** | 0.83/0.59/0.38/0.44 | `-` | `phaseD_top_arch_score` | feat: resolve each config value in one place |
| 27 | [#2742](https://github.com/PrimeIntellect-ai/prime-rl/pull/2742) | MERGED | 2026-06-24 | **0.6401** | 0.79/0.70/0.65/0.44 | `-` | `phaseD_top_arch_score` | feat: vf v1 <> nano bridge |
| 28 | [#4909](https://github.com/PrimeIntellect-ai/prime-rl/pull/4909) | MERGED | 2026-12-03 | **0.6388** | 0.88/0.63/0.65/0.25 | `-` | `phaseD_top_arch_score` | fix: give every process its own complete component config |
| 29 | [#4899](https://github.com/PrimeIntellect-ai/prime-rl/pull/4899) | MERGED | 2026-12-03 | **0.6325** | 0.89/0.70/0.53/0.25 | `-` | `phaseD_top_arch_score` | feat: split public entrypoint configs from internal component co |
| 30 | [#4377](https://github.com/PrimeIntellect-ai/prime-rl/pull/4377) | MERGED | 2026-11-04 | **0.6303** | 0.87/0.67/0.65/0.25 | `-` | `phaseD_top_arch_score` | feat(pretrain): minimal pretraining entrypoint (token shards, fr |
| 31 | [#4210](https://github.com/PrimeIntellect-ai/prime-rl/pull/4210) | MERGED | 2026-10-22 | **0.6244** | 0.72/0.70/0.46/0.44 | `-` | `phaseD_top_arch_score` | feat(inference): allow independent eval sampling alongside repla |
| 32 | [#1458](https://github.com/PrimeIntellect-ai/prime-rl/pull/1458) | MERGED | 2025-12-31 | **0.6202** | 0.43/0.59/0.71/0.77 | `on_policy_distillation_opd` | `phaseC_time_floor:T2_mid` | On policy distillation |
| 33 | [#3840](https://github.com/PrimeIntellect-ai/prime-rl/pull/3840) | MERGED | 2026-10-20 | **0.6175** | 0.47/0.66/0.68/0.68 | `fsdp2_torchtitan_backend` | `phaseD_top_arch_score` | refactor: MFU as torchtitan computes it; relative packing cost |
| 34 | [#4297](https://github.com/PrimeIntellect-ai/prime-rl/pull/4297) | MERGED | 2026-11-10 | **0.6174** | 0.71/0.68/0.81/0.25 | `-` | `phaseD_top_arch_score` | feat(transport): retain shipped rollouts until a trainer checkpo |
| 35 | [#2053](https://github.com/PrimeIntellect-ai/prime-rl/pull/2053) | MERGED | 2026-03-22 | **0.5762** | 0.53/0.59/0.41/0.76 | `tito_token_continuity, multimodal_vlm_omni_rl` | `phaseC_time_floor:T2_mid` | SFT distillation: bug fixes, VLM support, and pretokenization op |
| 36 | [#2436](https://github.com/PrimeIntellect-ai/prime-rl/pull/2436) | MERGED | 2026-05-17 | **0.5499** | 0.57/0.62/0.45/0.50 | `-` | `phaseB_domain_floor:07` | feat(renderer): expose preserve_*_thinking flags in RendererConf |
| 37 | [#1299](https://github.com/PrimeIntellect-ai/prime-rl/pull/1299) | MERGED | 2025-11-18 | **0.5451** | 0.62/0.67/0.76/0.25 | `-` | `phaseC_time_floor:T2_mid` | Decouple weight checkpointing and broadcasting |
| 38 | [#650](https://github.com/PrimeIntellect-ai/prime-rl/pull/650) | MERGED | 2025-08-19 | **0.5304** | 0.52/0.59/0.59/0.44 | `-` | `phaseC_time_floor:T1_early` | [feat] expert parallel trainer |
| 39 | [#185](https://github.com/PrimeIntellect-ai/prime-rl/pull/185) | MERGED | 2025-04-12 | **0.5304** | 0.38/0.58/0.40/0.84 | `sequence_packing_varlen` | `phaseC_time_floor:T1_early` | sequence packing  |
| 40 | [#649](https://github.com/PrimeIntellect-ai/prime-rl/pull/649) | MERGED | 2025-07-31 | **0.5304** | 0.40/0.65/0.68/0.50 | `-` | `phaseC_time_floor:T1_early` | Reorganize environments into standalone modules |
| 41 | [#1859](https://github.com/PrimeIntellect-ai/prime-rl/pull/1859) | MERGED | 2026-02-24 | **0.5287** | 0.61/0.76/0.62/0.25 | `-` | `phaseC_time_floor:T2_mid` | unify rl and sft slurm entrypoints to enable single-node slurm d |
| 42 | [#2278](https://github.com/PrimeIntellect-ai/prime-rl/pull/2278) | MERGED | 2026-04-30 | **0.5147** | 0.56/0.37/0.70/0.50 | `-` | `phaseB_domain_floor:07` | feat: per-model client-side renderers for RL rollouts (+ /v1/gen |
| 43 | [#708](https://github.com/PrimeIntellect-ai/prime-rl/pull/708) | MERGED | 2025-08-13 | **0.5016** | 0.61/0.64/0.60/0.25 | `-` | `phaseC_time_floor:T1_early` | Add SFT support |
| 44 | [#481](https://github.com/PrimeIntellect-ai/prime-rl/pull/481) | MERGED | 2025-07-01 | **0.4878** | 0.64/0.58/0.54/0.25 | `-` | `phaseC_time_floor:T1_early` | Cleanup trainer (+configs) |
| 45 | [#1027](https://github.com/PrimeIntellect-ai/prime-rl/pull/1027) | MERGED | 2025-09-29 | **0.4763** | 0.60/0.67/0.49/0.25 | `-` | `phaseC_time_floor:T1_early` | [Feat] better custom |

## 二、1-to-N RFC 与多方案竞标对照组（Top 12）

### Issue [#2199](https://github.com/PrimeIntellect-ai/prime-rl/issues/2199) · Single-node local DP NCCL rank assignment uses duplicate worker ranks (3 PRs)
- **[MERGED]** [#2237](https://github.com/PrimeIntellect-ai/prime-rl/pull/2237) (2026-04-09, core=3, threads=1) — fix: use device index for NCCL worker rank instead of dp_group
- **[MERGED]** [#2223](https://github.com/PrimeIntellect-ai/prime-rl/pull/2223) (2026-04-07, core=1, threads=0) — fix: set api_server_count to match DP for single-node NCCL broadcast
- **[CLOSED]** [#2200](https://github.com/PrimeIntellect-ai/prime-rl/pull/2200) (2026-04-05, core=1, threads=0) — fix: derive inference nccl rank from worker local rank and add unit test
### Issue [#2812](https://github.com/PrimeIntellect-ai/prime-rl/issues/2812) · `TARGET_LAG = 1` is a silent, hardcoded config choice that I think should be surfaced (3 PRs)
- **[MERGED]** [#2938](https://github.com/PrimeIntellect-ai/prime-rl/pull/2938) (2026-07-02, core=2, threads=1) — feat: log time/wait_for_policy for dispatch gate stalls
- **[CLOSED]** [#2845](https://github.com/PrimeIntellect-ai/prime-rl/pull/2845) (2026-06-20, core=2, threads=1) — feat(orchestrator): make target_lag a configurable field
- **[CLOSED]** [#3008](https://github.com/PrimeIntellect-ai/prime-rl/pull/3008) (2026-07-13, core=2, threads=1) — feat(orchestrator): expose target_lag config
### Issue [#853](https://github.com/PrimeIntellect-ai/prime-rl/issues/853) · Support multiple workers in SFT dataloader (2 PRs)
- **[MERGED]** [#3750](https://github.com/PrimeIntellect-ai/prime-rl/pull/3750) (2026-10-02, core=0, threads=0) — chore: bump verifiers to 185b67d and prime-envs to e82de8b
- **[CLOSED]** [#871](https://github.com/PrimeIntellect-ai/prime-rl/pull/871) (2025-09-02, core=3, threads=0) — Multiple dataloader workers #853
### Issue [#798](https://github.com/PrimeIntellect-ai/prime-rl/issues/798) · Fix grad norm nan issue with moonlight RL training on reverse text (3 PRs)
- **[MERGED]** [#808](https://github.com/PrimeIntellect-ai/prime-rl/pull/808) (2025-08-22, core=1, threads=0) — [fix] add epsilon to loss scale division to prevent nan loss for padding batches
- **[MERGED]** [#3502](https://github.com/PrimeIntellect-ai/prime-rl/pull/3502) (2026-09-08, core=2, threads=0) — chore: update agentic syn-gen environment pins
- **[CLOSED]** [#3507](https://github.com/PrimeIntellect-ai/prime-rl/pull/3507) (2026-09-08, core=27, threads=0) — chore: sync agentic syn-gen stack with latest main
### Issue [#926](https://github.com/PrimeIntellect-ai/prime-rl/issues/926) · Remove pynvml fron uv.lock (3 PRs)
- **[MERGED]** [#1121](https://github.com/PrimeIntellect-ai/prime-rl/pull/1121) (2025-10-19, core=0, threads=0) — Remove `flashinfer`
- **[CLOSED]** [#930](https://github.com/PrimeIntellect-ai/prime-rl/pull/930) (2025-09-16, core=0, threads=0) — Fix `pynvml` warnings
- **[CLOSED]** [#1082](https://github.com/PrimeIntellect-ai/prime-rl/pull/1082) (2025-10-09, core=0, threads=0) — Bump `flashinfer>=0.4.0` to remove `pynvml` warnings
### Issue [#2358](https://github.com/PrimeIntellect-ai/prime-rl/issues/2358) · loss_scale variance across DP ranks **may** introduce slight gradient bias in RL trai (2 PRs)
- **[MERGED]** [#2562](https://github.com/PrimeIntellect-ai/prime-rl/pull/2562) (2026-05-19, core=1, threads=1) — fix(rl): normalize loss by global token count across dp_cp
- **[CLOSED]** [#2359](https://github.com/PrimeIntellect-ai/prime-rl/pull/2359) (2026-04-25, core=2, threads=0) — Fix/loss scale skew
### Issue [#881](https://github.com/PrimeIntellect-ai/prime-rl/issues/881) · pynvml is apparently deprecated (2 PRs)
- **[MERGED]** [#891](https://github.com/PrimeIntellect-ai/prime-rl/pull/891) (2025-09-11, core=0, threads=0) — Remove GCP dep and bump `pynvml` to `nvidia-ml-py`
- **[CLOSED]** [#930](https://github.com/PrimeIntellect-ai/prime-rl/pull/930) (2025-09-16, core=0, threads=0) — Fix `pynvml` warnings
### Issue [#2515](https://github.com/PrimeIntellect-ai/prime-rl/issues/2515) · Validation loop deadlocks with FSDP due to unsynchronized iteration (2 PRs)
- **[MERGED]** [#2636](https://github.com/PrimeIntellect-ai/prime-rl/pull/2636) (2026-05-25, core=1, threads=0) — fix(sft): sync validation iteration to prevent FSDP deadlock
- **[CLOSED]** [#2516](https://github.com/PrimeIntellect-ai/prime-rl/pull/2516) (2026-05-16, core=1, threads=0) — fix(sft): prevent validation deadlock with FSDP
### Issue [#769](https://github.com/PrimeIntellect-ai/prime-rl/issues/769) · Rename `outputs_dir` to `output_dir` throughout repo (2 PRs)
- **[MERGED]** [#822](https://github.com/PrimeIntellect-ai/prime-rl/pull/822) (2025-08-24, core=17, threads=0) — Rename `outputs_dir` to `output_dir` throughout repo
- **[CLOSED]** [#775](https://github.com/PrimeIntellect-ai/prime-rl/pull/775) (2025-08-18, core=17, threads=0) — Rename outputs_dir to output_dir throughout repo #769
### Issue [#1029](https://github.com/PrimeIntellect-ai/prime-rl/issues/1029) · Complex data loading + ETL pipeline (2 PRs)
- **[MERGED]** [#2051](https://github.com/PrimeIntellect-ai/prime-rl/pull/2051) (2026-03-19, core=0, threads=0) — chore: bump verifiers (1960e77)
- **[CLOSED]** [#1398](https://github.com/PrimeIntellect-ai/prime-rl/pull/1398) (2025-12-08, core=2, threads=5) — feat(data): nested per-subset splits with ratio validation (closes #1029)
### Issue [#1343](https://github.com/PrimeIntellect-ai/prime-rl/issues/1343) · Support AFMOE (2 PRs)
- **[MERGED]** [#1515](https://github.com/PrimeIntellect-ai/prime-rl/pull/1515) (2025-12-31, core=5, threads=0) — feat: Add AFMoE support 
- **[CLOSED]** [#1395](https://github.com/PrimeIntellect-ai/prime-rl/pull/1395) (2025-12-07, core=5, threads=6) — add afmoe model support
### Issue [#740](https://github.com/PrimeIntellect-ai/prime-rl/issues/740) · Add TP support (2 PRs)
- **[MERGED]** [#845](https://github.com/PrimeIntellect-ai/prime-rl/pull/845) (2025-08-27, core=7, threads=5) — [Feat] support cp in sft trainer
- **[CLOSED]** [#865](https://github.com/PrimeIntellect-ai/prime-rl/pull/865) (2025-09-02, core=7, threads=1) — Feat tp

## 三、架构墓地 / 被淘汰或大规模替换设计（Top 15）

| PR | 状态 | 日期 | 删/增行数 | 墓地原因 | 标题 |
| :--- | :---: | :---: | --: | :--- | :--- |
| [#623](https://github.com/PrimeIntellect-ai/prime-rl/pull/623) | MERGED | 2025-07-22 | -702/+43 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "Wordle + misc. envs in registry, test script, multi-turn vLLM logpr |
| [#1709](https://github.com/PrimeIntellect-ai/prime-rl/pull/1709) | MERGED | 2026-02-02 | -387/+13 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "Single cat dataset" |
| [#579](https://github.com/PrimeIntellect-ai/prime-rl/pull/579) | MERGED | 2025-07-13 | -2662/+0 | `deprecation_or_removal_title,mass_deletion` | Deprecate genesys |
| [#3767](https://github.com/PrimeIntellect-ai/prime-rl/pull/3767) | MERGED | 2026-10-04 | -1487/+7 | `deprecation_or_removal_title,mass_deletion` | chore: remove Kubernetes deployment path (Helm chart, trainer metrics serve |
| [#2426](https://github.com/PrimeIntellect-ai/prime-rl/pull/2426) | MERGED | 2026-05-06 | -513/+485 | `revert_title,deprecation_or_removal_title` | Revert "chore: bump vllm 0.20.1 + migrate cu128 → cu130 (#2403)" |
| [#895](https://github.com/PrimeIntellect-ai/prime-rl/pull/895) | MERGED | 2025-09-11 | -615/+193 | `deprecation_or_removal_title,mass_deletion` | Deprecate monitor abstraction |
| [#1277](https://github.com/PrimeIntellect-ai/prime-rl/pull/1277) | MERGED | 2025-11-12 | -216/+580 | `revert_title,deprecation_or_removal_title` | Revert "refactor buffers" |
| [#770](https://github.com/PrimeIntellect-ai/prime-rl/pull/770) | MERGED | 2025-08-18 | -748/+10 | `deprecation_or_removal_title,mass_deletion` | Deprecate `genesys` and remove unused code |
| [#3781](https://github.com/PrimeIntellect-ai/prime-rl/pull/3781) | MERGED | 2026-10-03 | -606/+100 | `deprecation_or_removal_title,mass_deletion` | chore(trainer): remove torch full-offload backend, fold gradient offload ma |
| [#1915](https://github.com/PrimeIntellect-ai/prime-rl/pull/1915) | MERGED | 2026-03-02 | -441/+145 | `deprecation_or_removal_title,mass_deletion` | migrate config system to pydantic_config |
| [#3581](https://github.com/PrimeIntellect-ai/prime-rl/pull/3581) | MERGED | 2026-09-17 | -447/+20 | `deprecation_or_removal_title,mass_deletion` | Replace trainer-side FP8 transfer with online inference quantization |
| [#2549](https://github.com/PrimeIntellect-ai/prime-rl/pull/2549) | MERGED | 2026-05-19 | -390/+32 | `deprecation_or_removal_title,mass_deletion` | chore(orchestrator): deprecate `use_token_client` |
| [#2177](https://github.com/PrimeIntellect-ai/prime-rl/pull/2177) | MERGED | 2026-04-01 | -38/+163 | `revert_title,deprecation_or_removal_title` | Revert "vllm 0.18.0 (#2141)" |
| [#3769](https://github.com/PrimeIntellect-ai/prime-rl/pull/3769) | MERGED | 2026-10-04 | -172/+11 | `deprecation_or_removal_title,mass_deletion` | chore: remove legacy dead code |
| [#1187](https://github.com/PrimeIntellect-ai/prime-rl/pull/1187) | MERGED | 2025-10-28 | -59/+96 | `revert_title,deprecation_or_removal_title` | Revert "Fix multi-API server mode with import-time patching (#1164)" |
