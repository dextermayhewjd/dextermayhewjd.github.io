> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 2 多路召回审计报告：`miles` (`radixark/miles`)

- **总 PR**: 4783 | **核心非噪音池**: 3306
- **总召回 PR**: **1851** (38.7% of all, 56.0% of core)
- **多路命中 (≥2 channels)**: 646 (34.9%)
- **架构墓地分流 (`02_graveyard.jsonl`)**: 75 条
- **动态阈值**: `ds_thresh=12.0`, `eng_thresh=15.0`

## 1. 各通道召回量分布

| 召回通道 | 命中数 | 占召回池比例 |
| :--- | --: | --: |
| `R1_rfc_and_competition` | 758 | 41.0% |
| `R2_survival_foundation` | 89 | 4.8% |
| `R3_structural_fanout` | 554 | 29.9% |
| `R4_core_consensus` | 607 | 32.8% |
| `R5_domain_probe` | 646 | 34.9% |
| `R6_cross_repo_pioneer` | 56 | 3.0% |

## 2. 【漏召回抽检】未被召回的高互动核心 PR Top 15

- `#680` [CLOSED] eng=14 | core=40 | fanout=2 | Install ethtool and nccl-tests in docker image
- `#4688` [CLOSED] eng=14 | core=11 | fanout=2 | feat(session): cap a trajectory's generated tokens with --rollout-max-trajectory-generated
- `#873` [MERGED] eng=14 | core=10 | fanout=2 | Refactor parallel_state to global variable
- `#1030` [OPEN] eng=14 | core=7 | fanout=2 | feat: rollout-data replay and all-gather CP for megatron runner
- `#858` [MERGED] eng=14 | core=6 | fanout=2 | [session] Allow appened role limit to a custom param
- `#1406` [MERGED] eng=14 | core=5 | fanout=1 | Add event-log checksum-consistency analysis rules
- `#1417` [MERGED] eng=14 | core=5 | fanout=1 | Thread independent-DP / role / cell-index / rollout-manager context through the train grou
- `#857` [MERGED] eng=14 | core=3 | fanout=3 | [session] Limit roll back to one step
- `#1405` [MERGED] eng=14 | core=3 | fanout=2 | Trace witness ids through the model via injected witness parameters
- `#1523` [MERGED] eng=14 | core=3 | fanout=1 | (1/4) feat(ci): metric-history gate foundation — storage contract + collection backend (M0
- `#4961` [MERGED] eng=14 | core=3 | fanout=1 | perf(session): merge a session's samples in one pass over its turns
- `#1090` [OPEN] eng=14 | core=2 | fanout=1 | Qwen35 lora miles v2
- `#1202` [OPEN] eng=14 | core=2 | fanout=1 | [5/12] Add common Qwen3 MoE weight update helpers
- `#1392` [MERGED] eng=14 | core=2 | fanout=1 | Add control-server data models
- `#2774` [MERGED] eng=14 | core=2 | fanout=2 | feat(session): configure session server workers explicitly

## 3. 【漏召回抽检】未被召回的大核心文件改动 PR Top 15

- `#4026` [OPEN] core=110 | fanout=2 | churn=102992+/52- | DSA: deterministic generated top-k selection (`--miles-dsa-topk-backend cake`) and a fused
- `#3597` [OPEN] core=64 | fanout=2 | churn=39445+/34- | cake_gdn: deterministic chunked GDN training kernels (--linear-attention-backend cake) for
- `#680` [CLOSED] core=40 | fanout=2 | churn=9268+/8- | Install ethtool and nccl-tests in docker image
- `#3666` [CLOSED] core=35 | fanout=2 | churn=7995+/1827- | [Review only] Deliver 2 chunk-004: op18-48 through op16-23
- `#2757` [OPEN] core=33 | fanout=2 | churn=2721+/3269- | [do not merge] full weight update refactor
- `#4424` [MERGED] core=29 | fanout=1 | churn=7038+/0- | Compare expanded snapshots across the configuration refactor
- `#3667` [CLOSED] core=27 | fanout=1 | churn=8196+/104- | [Review only] Deliver 2 chunk-005: op16-24 through op17-3
- `#4070` [CLOSED] core=26 | fanout=2 | churn=2070+/237- | Review Deliver-4 chunk-04 for correctness and regressions
- `#3606` [MERGED] core=25 | fanout=1 | churn=375+/353- | [2/8] refactor(kernels): move attention kernels to miles/kernels/attention
- `#3607` [MERGED] core=23 | fanout=2 | churn=609+/3265- | [3/8] refactor(kernels): unify the DSA kernels of GLM-5 and DeepSeek-V4 / V4.1
- `#3663` [CLOSED] core=22 | fanout=2 | churn=8869+/524- | [Review only] Deliver 2 chunk-001: op10-2 through op15-8
- `#4077` [CLOSED] core=18 | fanout=2 | churn=5391+/1478- | Review Deliver-4 chunk-11 for correctness and regressions
- `#4819` [OPEN] core=16 | fanout=2 | churn=2845+/10- | Inkling 2 Small day-0 RL support
- `#5030` [MERGED] core=15 | fanout=2 | churn=608+/28- | feat(reasoning): share reasoning answer delimiter SSOT across session server and rm_hub
- `#4074` [CLOSED] core=14 | fanout=2 | churn=5582+/192- | Review Deliver-4 chunk-08 for correctness and regressions
