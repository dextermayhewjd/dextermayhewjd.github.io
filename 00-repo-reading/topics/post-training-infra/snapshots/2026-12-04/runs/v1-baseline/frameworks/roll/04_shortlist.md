> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 架构演进精读清单：`roll` (`alibaba/ROLL`)

- **入选主线 PR 数**: 35（来自 284 总 PR，压缩比 **8.1:1**）
- **覆盖时间段**: T1_early=14 | T2_mid=15 | T3_recent=6

## 一、主线架构演进 Top 清单（按 `arch_score` 排序）

| # | PR | 状态 | 日期 | 总分 | Impact/Surv/Cons/Diff | 命中概念 | 入选理由 | 标题 |
| --: | :--- | :---: | :---: | --: | :---: | :--- | :--- | :--- |
| 1 | [#202](https://github.com/alibaba/ROLL/pull/202) | MERGED | 2025-10-29 | **0.8367** | 0.96/0.63/0.55/0.91 | `multimodal_vlm_omni_rl` | `phaseD_relaxed_fill` | (feat): publish roll flash. |
| 2 | [#504](https://github.com/alibaba/ROLL/pull/504) | MERGED | 2026-09-29 | **0.8142** | 0.96/0.62/0.58/0.76 | `sequence_packing_varlen, multimodal_vlm_omni_rl` | `phaseA_cold_start_frontier` | (feat): publish v0.4.0. |
| 3 | [#338](https://github.com/alibaba/ROLL/pull/338) | MERGED | 2026-02-04 | **0.8065** | 0.97/0.76/0.39/0.76 | `multimodal_vlm_omni_rl` | `phaseB_domain_floor:04` | (feat): publish roll v0.2.0. |
| 4 | [#463](https://github.com/alibaba/ROLL/pull/463) | MERGED | 2026-06-18 | **0.7766** | 0.95/0.74/0.39/0.76 | `multimodal_vlm_omni_rl` | `phaseB_domain_floor:07` | (feat): publish v0.3.0. |
| 5 | [#341](https://github.com/alibaba/ROLL/pull/341) | MERGED | 2026-02-05 | **0.7475** | 0.83/0.76/0.39/0.76 | `multimodal_vlm_omni_rl` | `phaseD_relaxed_fill` | (chore): append commiter for v0.2.0. |
| 6 | [#527](https://github.com/alibaba/ROLL/pull/527) | OPEN | 2026-11-24 | **0.6928** | 0.64/0.50/0.49/0.68 | `fsdp2_torchtitan_backend` | `phaseA_cold_start_frontier` | fix(xpu): add explicit device placement for Ray workers and vLLM |
| 7 | [#28](https://github.com/alibaba/ROLL/pull/28) | MERGED | 2025-06-13 | **0.6309** | 0.78/0.37/0.39/0.91 | `multimodal_vlm_omni_rl` | `phaseB_domain_floor:02` | (feat): add qwen2.5-vl pipeline. |
| 8 | [#384](https://github.com/alibaba/ROLL/pull/384) | MERGED | 2026-03-17 | **0.5947** | 0.46/0.64/0.39/0.84 | `agent_sandbox_harness` | `phaseB_domain_floor:01` | feat: support rock native env and provide demo to run agent roll |
| 9 | [#526](https://github.com/alibaba/ROLL/pull/526) | OPEN | 2026-11-23 | **0.5943** | 0.56/0.50/0.49/0.68 | `fsdp2_torchtitan_backend` | `phaseA_cold_start_frontier` | feat(xpu): add Intel XPU platform support |
| 10 | [#251](https://github.com/alibaba/ROLL/pull/251) | MERGED | 2025-11-17 | **0.5412** | 0.36/0.62/0.39/0.84 | `agent_sandbox_harness` | `phaseB_domain_floor:01` | (feat): Add sokoban sandbox env example and script demo for ROCK |
| 11 | [#216](https://github.com/alibaba/ROLL/pull/216) | MERGED | 2025-11-05 | **0.5172** | 0.37/0.53/0.39/0.84 | `agent_sandbox_harness` | `phaseB_domain_floor:01` | (fix): fix patch version and mcp client. |
| 12 | [#68](https://github.com/alibaba/ROLL/pull/68) | MERGED | 2025-06-25 | **0.5140** | 0.80/0.61/0.39/0.25 | `-` | `phaseC_time_floor:T1_early` | translate comment to English and add copyright signature |
| 13 | [#70](https://github.com/alibaba/ROLL/pull/70) | MERGED | 2025-06-30 | **0.5105** | 0.80/0.60/0.39/0.25 | `-` | `phaseD_top_arch_score` | Revert "translate comment to English and add copyright signature |
| 14 | [#30](https://github.com/alibaba/ROLL/pull/30) | MERGED | 2025-06-13 | **0.4970** | 0.66/0.63/0.48/0.25 | `-` | `phaseD_top_arch_score` | (feat): update mcore 0.12 |
| 15 | [#137](https://github.com/alibaba/ROLL/pull/137) | MERGED | 2025-08-12 | **0.4924** | 0.71/0.52/0.54/0.25 | `-` | `phaseD_top_arch_score` | [Hardware]Add support of 0.5B, 7B and 30B models on AMD GPUs. |
| 16 | [#318](https://github.com/alibaba/ROLL/pull/318) | MERGED | 2026-01-14 | **0.4701** | 0.54/0.65/0.44/0.25 | `-` | `phaseC_time_floor:T2_mid` | feat: Add DeepSpeed SFT support and quality-of-life improvements |
| 17 | [#454](https://github.com/alibaba/ROLL/pull/454) | MERGED | 2026-06-12 | **0.4348** | 0.52/0.51/0.55/0.25 | `-` | `phaseC_time_floor:T3_recent` | feat: add npu ci yaml and fix tests |
| 18 | [#135](https://github.com/alibaba/ROLL/pull/135) | MERGED | 2025-08-10 | **0.4317** | 0.41/0.72/0.44/0.25 | `-` | `phaseD_top_arch_score` | Validate rollout_batch_size for trainer data parallelism compati |
| 19 | [#295](https://github.com/alibaba/ROLL/pull/295) | MERGED | 2025-12-16 | **0.4295** | 0.25/0.53/0.29/0.77 | `sequence_packing_varlen` | `phaseB_domain_floor:03` | (feat): add validation for distill(no support for `use_sequence_ |
| 20 | [#353](https://github.com/alibaba/ROLL/pull/353) | MERGED | 2026-03-10 | **0.4197** | 0.18/0.50/0.78/0.77 | `fsdp2_torchtitan_backend` | `phaseC_time_floor:T2_mid` | feat: Add NPU support for fsdp2 and fix compatibility issues |
| 21 | [#333](https://github.com/alibaba/ROLL/pull/333) | MERGED | 2026-01-28 | **0.4185** | 0.41/0.63/0.48/0.25 | `-` | `phaseD_top_arch_score` | feat: NPU `device_memory_used` fix |
| 22 | [#364](https://github.com/alibaba/ROLL/pull/364) | MERGED | 2026-03-10 | **0.4162** | 0.43/0.54/0.59/0.25 | `-` | `phaseB_domain_floor:03` | feat: Add Reward Model Cluster for LLM-as-Judge in RLVR Pipeline |
| 23 | [#27](https://github.com/alibaba/ROLL/pull/27) | MERGED | 2025-06-11 | **0.4149** | 0.39/0.62/0.55/0.25 | `-` | `phaseD_top_arch_score` | (refactor): refactor io register. |
| 24 | [#89](https://github.com/alibaba/ROLL/pull/89) | MERGED | 2025-07-11 | **0.4106** | 0.26/0.54/0.56/0.50 | `-` | `phaseD_top_arch_score` | (feat): muilt-images RL-VL support & some bug fix. |
| 25 | [#356](https://github.com/alibaba/ROLL/pull/356) | MERGED | 2026-02-13 | **0.4010** | 0.42/0.62/0.29/0.25 | `-` | `phaseD_top_arch_score` | (fix): fix train_infer_is_weight  KeyError for rlvr_vlm_pipeline |
| 26 | [#139](https://github.com/alibaba/ROLL/pull/139) | MERGED | 2025-08-14 | **0.3901** | 0.35/0.64/0.39/0.25 | `-` | `phaseB_domain_floor:02` | [Hardware] Provide dockerfile and Pre-built docker images for AM |
| 27 | [#126](https://github.com/alibaba/ROLL/pull/126) | MERGED | 2025-08-07 | **0.3765** | 0.31/0.66/0.38/0.25 | `-` | `phaseB_domain_floor:02` | multi dim numpy array support |
| 28 | [#376](https://github.com/alibaba/ROLL/pull/376) | MERGED | 2026-04-01 | **0.3744** | 0.18/0.48/0.38/0.77 | `sequence_packing_varlen` | `phaseD_top_arch_score` | fix: use Cluster instead of WorkerConfig for ref log prob dynami |
| 29 | [#355](https://github.com/alibaba/ROLL/pull/355) | MERGED | 2026-02-12 | **0.3594** | 0.15/0.51/0.39/0.77 | `sequence_packing_varlen` | `phaseD_top_arch_score` | (fix): use default_factory for mutable SequencePackingConfig fie |
| 30 | [#320](https://github.com/alibaba/ROLL/pull/320) | MERGED | 2026-01-19 | **0.3559** | 0.22/0.48/0.47/0.44 | `-` | `phaseD_top_arch_score` | [model] support glm4_moe conversion |
| 31 | [#455](https://github.com/alibaba/ROLL/pull/455) | MERGED | 2026-06-11 | **0.3523** | 0.31/0.50/0.45/0.25 | `-` | `phaseC_time_floor:T3_recent` | [vLLM] Fix vLLM Ray executor env var compatibility |
| 32 | [#349](https://github.com/alibaba/ROLL/pull/349) | MERGED | 2026-02-28 | **0.3479** | 0.30/0.57/0.29/0.25 | `-` | `phaseD_top_arch_score` | fix: address resource leaks and code quality issues |
| 33 | [#426](https://github.com/alibaba/ROLL/pull/426) | MERGED | 2026-05-12 | **0.3247** | 0.24/0.47/0.65/0.25 | `-` | `phaseD_top_arch_score` | ROLL with Atropos environments |
| 34 | [#188](https://github.com/alibaba/ROLL/pull/188) | MERGED | 2025-10-11 | **0.3128** | 0.19/0.59/0.47/0.25 | `-` | `phaseD_top_arch_score` | [fix] skip _align_special_tokens during training. |
| 35 | [#413](https://github.com/alibaba/ROLL/pull/413) | OPEN | 2026-03-31 | **0.2917** | 0.18/0.50/0.48/0.25 | `-` | `phaseD_top_arch_score` | docs(architecture): add English ROLL deep-dive guides |

## 二、1-to-N RFC 与多方案竞标对照组（Top 12）

### Issue [#525](https://github.com/alibaba/ROLL/issues/525) · [RFC] [Roadmap] ROLL on Intel XPU (3 PRs)
- **[OPEN]** [#526](https://github.com/alibaba/ROLL/pull/526) (2026-11-23, core=7, threads=0) — feat(xpu): add Intel XPU platform support
- **[OPEN]** [#527](https://github.com/alibaba/ROLL/pull/527) (2026-11-24, core=8, threads=0) — fix(xpu): add explicit device placement for Ray workers and vLLM
- **[OPEN]** [#530](https://github.com/alibaba/ROLL/pull/530) (2026-11-27, core=8, threads=0) — feat(xpu): enable Ulysses context parallel on XPU
### Issue [#495](https://github.com/alibaba/ROLL/issues/495) · BatchStratifiedSampler crashes with ZeroDivisionError when a domain_ratios entry has  (2 PRs)
- **[CLOSED]** [#498](https://github.com/alibaba/ROLL/pull/498) (2026-09-14, core=1, threads=0) — fix(sampler): keep empty domain_ratios pruned when renormalizing
- **[OPEN]** [#542](https://github.com/alibaba/ROLL/pull/542) (2026-12-04, core=1, threads=0) — fix(sampler): keep empty domain_ratios pruned when renormalizing
### Issue [#387](https://github.com/alibaba/ROLL/issues/387) · [Type Hints] Add type annotations to utility functions in roll/utils/functionals.py (2 PRs)
- **[OPEN]** [#388](https://github.com/alibaba/ROLL/pull/388) (2026-03-18, core=1, threads=0) — chore: add type hints to utility functions in functionals.py
- **[OPEN]** [#389](https://github.com/alibaba/ROLL/pull/389) (2026-03-18, core=1, threads=0) — chore: add return type hints to utility functions in functionals.py   (Phase 2)

## 三、架构墓地 / 被淘汰或大规模替换设计（Top 15）

| PR | 状态 | 日期 | 删/增行数 | 墓地原因 | 标题 |
| :--- | :---: | :---: | --: | :--- | :--- |
| [#70](https://github.com/alibaba/ROLL/pull/70) | MERGED | 2025-06-30 | -2373/+389 | `revert_title,deprecation_or_removal_title,mass_deletion` | Revert "translate comment to English and add copyright signature" |
| [#137](https://github.com/alibaba/ROLL/pull/137) | MERGED | 2025-08-12 | -11/+2731 | `low_survival_dead_code` | [Hardware]Add support of 0.5B, 7B and 30B models on AMD GPUs. |
| [#356](https://github.com/alibaba/ROLL/pull/356) | MERGED | 2026-02-13 | -1317/+9 | `mass_deletion` | (fix): fix train_infer_is_weight  KeyError for rlvr_vlm_pipeline and remove |
| [#19](https://github.com/alibaba/ROLL/pull/19) | MERGED | 2025-06-09 | -0/+1 | `deprecation_or_removal_title` | add: replace special token </im_end>/ in response |
| [#134](https://github.com/alibaba/ROLL/pull/134) | CLOSED | 2025-08-08 | -329/+1614 | `deprecation_or_removal_title` | [Draft] Dynamic Load Balancing via Request Interruption and Migration for v |
