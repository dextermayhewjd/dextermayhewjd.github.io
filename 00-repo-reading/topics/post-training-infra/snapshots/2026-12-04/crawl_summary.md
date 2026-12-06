> **抓取底座验收** · 抓取周期：`2026-12-04` · 仓库清单：[repos_manifest.json](repos_manifest.json) · [← 返回 Post-Training Infra 导航页](../../README.md)

# Post-Training Infra 9 框架全量元数据爬取验收报告

- **生成时间**: 2026-12-04 17:39:00
- **数据根目录**: `/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra`

## 一、完整性总览

| 框架 | GitHub 仓库 | PR (本地/线上) | Merged/Closed/Open | Issue (本地/线上) | Commits | 文件路径覆盖率 | 疑似RFC (Issue/PR) | PR 时间跨度 |
| :--- | :--- | --: | --: | --: | --: | --: | --: | :---: |
| `verl` | `verl-project/verl` | 5985/5985 | 3368/1708/909 | 2892/2892 | 3315 | 100.0% | 117/11 | 2024-10-31 ~ 2026-12-04 |
| `slime` | `THUDM/slime` | 2031/2031 | 1392/278/361 | 538/538 | 1676 | 100.0% | 9/2 | 2025-06-19 ~ 2026-12-03 |
| `miles` | `radixark/miles` | 4783/4783 | 3051/853/879 | 264/264 | 3518 | 100.0% | 15/6 | 2025-10-09 ~ 2026-12-04 |
| `areal` | `areal-project/AReaL` | 1583/1583 | 1198/210/175 | 462/462 | 1227 | 100.0% | 7/9 | 2025-02-25 ~ 2026-12-04 |
| `roll` | `alibaba/ROLL` | 284/284 | 196/33/55 | 243/243 | 507 | 100.0% | 7/1 | 2025-05-30 ~ 2026-12-04 |
| `skyrl` | `skyrl-project/SkyRL` | 2364/2364 | 1528/397/439 | 468/468 | 1531 | 100.0% | 12/8 | 2025-05-10 ~ 2026-12-04 |
| `relax` | `redai-studio/Relax` | 698/698 | 379/131/188 | 182/182 | 684 | 100.0% | 60/2 | 2026-04-14 ~ 2026-12-04 |
| `nemo-rl` | `NVIDIA-NeMo/RL` | 4269/4269 | 2487/900/882 | 1204/1204 | 2022 | 100.0% | 11/3 | 2025-03-18 ~ 2026-12-04 |
| `prime-rl` | `PrimeIntellect-ai/prime-rl` | 4520/4520 | 2793/1426/301 | 383/383 | 3085 | 100.0% | 5/5 | 2025-02-19 ~ 2026-12-04 |
| **合计** | **9 repos** | **26517/26517** | — | **6636/6636** | **17565** | **100.0%** | — | — |

## 二、各框架目录、标签与关联分布（供阶段二漏斗设计）

### `verl` (`verl-project/verl`)
- **文件来源分布**: empty=43, git_merge_sha=3265, git_pr_ref=2, graphql_batch=316, rest_api=2359
- **Issue↔PR 关联**: 共 800 个 Issue 被 PR 引用，其中 228 个 Issue 关联 ≥2 个 PR（含多方案竞标/迭代）
- **高频改动顶层目录**: `verl`(4241), `tests`(2140), `docs`(1295), `.github`(918), `examples`(862), `(root)`(700), `recipe`(464), `docker`(269)
- **高频标签**: `bug`(589), `Ascend`(240), `dependencies`(154), `python`(150), `status: need review`(49), `status: review in process`(32), `call for contribution`(29), `question`(23)

### `slime` (`THUDM/slime`)
- **文件来源分布**: empty=7, git_merge_sha=1387, git_pr_ref=1, graphql_batch=399, rest_api=237
- **Issue↔PR 关联**: 共 158 个 Issue 被 PR 引用，其中 24 个 Issue 关联 ≥2 个 PR（含多方案竞标/迭代）
- **高频改动顶层目录**: `slime`(1422), `tests`(516), `docs`(266), `(root)`(259), `examples`(253), `docker`(249), `scripts`(207), `.github`(197)
- **高频标签**: `question`(84), `bug`(65), `run-ci-megatron`(65), `run-ci-short`(61), `run-ci-changed`(23), `good first issue`(20), `run-ci-image`(19), `run-ci-ckpt`(10)

### `miles` (`radixark/miles`)
- **文件来源分布**: empty=31, git_merge_sha=2976, git_pr_ref=11, graphql_batch=547, rest_api=1218
- **Issue↔PR 关联**: 共 147 个 Issue 被 PR 引用，其中 51 个 Issue 关联 ≥2 个 PR（含多方案竞标/迭代）
- **高频改动顶层目录**: `miles`(3337), `tests`(3212), `docs`(986), `examples`(547), `scripts`(464), `(root)`(457), `.github`(400), `docker`(319)
- **高频标签**: `run-ci-megatron`(157), `run-ci-sglang`(86), `run-ci-lora`(68), `run-ci-image`(61), `run-ci-short`(56), `run-ci-model-scripts`(51), `bypass-fastfail`(39), `run-ci-fsdp`(38)

### `areal` (`areal-project/AReaL`)
- **文件来源分布**: empty=3, git_merge_sha=1100, git_pr_ref=2, graphql_batch=128, rest_api=350
- **Issue↔PR 关联**: 共 228 个 Issue 被 PR 引用，其中 43 个 Issue 关联 ≥2 个 PR（含多方案竞标/迭代）
- **高频改动顶层目录**: `areal`(1160), `tests`(618), `examples`(495), `docs`(486), `(root)`(295), `.github`(153), `realhf`(45), `assets`(29)
- **高频标签**: `stale`(308), `safe-to-test`(288), `bug`(139), `question`(34), `call-for-contribution`(22), `good first issue`(20), `documentation`(19), `reviewed`(15)

### `roll` (`alibaba/ROLL`)
- **文件来源分布**: empty=2, git_merge_sha=194, graphql_batch=30, rest_api=58
- **Issue↔PR 关联**: 共 26 个 Issue 被 PR 引用，其中 3 个 Issue 关联 ≥2 个 PR（含多方案竞标/迭代）
- **高频改动顶层目录**: `roll`(140), `docs_roll`(89), `(root)`(68), `tests`(56), `examples`(47), `mcore_adapter`(28), `"docs_roll`(24), `docker`(14)
- **高频标签**: `enhancement`(3), `documentation`(1), `good first issue`(1)

### `skyrl` (`skyrl-project/SkyRL`)
- **文件来源分布**: empty=9, git_merge_sha=1501, graphql_batch=204, rest_api=650
- **Issue↔PR 关联**: 共 253 个 Issue 被 PR 引用，其中 47 个 Issue 关联 ≥2 个 PR（含多方案竞标/迭代）
- **高频改动顶层目录**: `skyrl`(1134), `tests`(981), `skyrl-train`(611), `examples`(365), `docs`(311), `(root)`(272), `skyrl-tx`(261), `.github`(143)
- **高频标签**: `tx`(260), `skyrl-train`(107), `run_megatron_gpu_ci`(44), `x-lila`(43), `run_megatron_gpu_ci_models`(36), `run_gpu_ci`(27), `run_h100_gpu_ci`(25), `bug`(21)

### `relax` (`redai-studio/Relax`)
- **文件来源分布**: empty=1, git_merge_sha=373, rest_api=324
- **Issue↔PR 关联**: 共 92 个 Issue 被 PR 引用，其中 18 个 Issue 关联 ≥2 个 PR（含多方案竞标/迭代）
- **高频改动顶层目录**: `tests`(508), `relax`(496), `docs`(201), `scripts`(179), `examples`(179), `docker`(138), `(root)`(66), `.github`(53)
- **高频标签**: `Hackathon 2nd`(127), `RFC`(25), `enhancement`(21), `nyanpasu: skip-review`(14), `bug`(13), `Hackathon 1st`(7), `Hackathon: RFC selected`(4), `roadmap`(2)

### `nemo-rl` (`NVIDIA-NeMo/RL`)
- **文件来源分布**: empty=12, git_merge_sha=1993, git_pr_ref=4, graphql_batch=2260
- **Issue↔PR 关联**: 共 558 个 Issue 被 PR 引用，其中 101 个 Issue 关联 ≥2 个 PR（含多方案竞标/迭代）
- **高频改动顶层目录**: `nemo_rl`(2660), `tests`(2540), `examples`(1556), `(root)`(1270), `docs`(1209), `3rdparty`(469), `.github`(395), `docker`(219)
- **高频标签**: `CI:Lfast`(1359), `Documentation`(944), `CI:L1`(928), `community-request`(756), `bug`(499), `CI:docs`(447), `CI`(319), `waiting-on-maintainers`(279)

### `prime-rl` (`PrimeIntellect-ai/prime-rl`)
- **文件来源分布**: empty=12, git_merge_sha=2647, git_pr_ref=1, graphql_batch=1860
- **Issue↔PR 关联**: 共 188 个 Issue 被 PR 引用，其中 46 个 Issue 关联 ≥2 个 PR（含多方案竞标/迭代）
- **高频改动顶层目录**: `src`(3498), `tests`(1662), `(root)`(1218), `packages`(936), `docs`(859), `configs`(591), `deps`(324), `examples`(323)
- **高频标签**: `enhancement`(26), `bug`(21), `good first issue`(11), `internal-only`(9), `Feature`(5), `documentation`(4), `dependencies`(4), `python:uv`(4)

