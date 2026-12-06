> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 2 多路召回审计报告：`prime-rl` (`PrimeIntellect-ai/prime-rl`)

- **总 PR**: 4520 | **核心非噪音池**: 3559
- **总召回 PR**: **859** (19.0% of all, 24.1% of core)
- **多路命中 (≥2 channels)**: 137 (15.9%)
- **架构墓地分流 (`02_graveyard.jsonl`)**: 188 条
- **动态阈值**: `ds_thresh=38.0`, `eng_thresh=15.0`

## 1. 各通道召回量分布

| 召回通道 | 命中数 | 占召回池比例 |
| :--- | --: | --: |
| `R1_rfc_and_competition` | 75 | 8.7% |
| `R2_survival_foundation` | 29 | 3.4% |
| `R3_structural_fanout` | 7 | 0.8% |
| `R4_core_consensus` | 592 | 68.9% |
| `R5_domain_probe` | 268 | 31.2% |
| `R6_cross_repo_pioneer` | 38 | 4.4% |

## 2. 【漏召回抽检】未被召回的高互动核心 PR Top 15

- `#4044` [CLOSED] eng=14 | core=27 | fanout=2 | fix(orchestrator): drop restored work that points at deleted by-handle payload files
- `#4151` [OPEN] eng=14 | core=19 | fanout=2 | feat(optim): per-head Muon, decay_bias_and_scales and Sinkhorn embeddings on native Muon
- `#2474` [CLOSED] eng=14 | core=17 | fanout=2 | Support routed experts replay for vLLM P/D
- `#2364` [CLOSED] eng=14 | core=12 | fanout=1 | MoE refactor + SonicMoE
- `#2107` [CLOSED] eng=14 | core=11 | fanout=1 | Add delta compression for NCCL weight broadcast
- `#2901` [MERGED] eng=14 | core=9 | fanout=2 | feat(algo): linear length penalty (completion + context + turns) for GRPO
- `#543` [MERGED] eng=14 | core=8 | fanout=1 | Refactor weight checkpointing
- `#2207` [CLOSED] eng=14 | core=8 | fanout=1 | feat: add env args scheduler hot reload
- `#3364` [MERGED] eng=14 | core=8 | fanout=1 | fix(orchestrator): make dispatch failures explicit
- `#1238` [MERGED] eng=14 | core=6 | fanout=1 | Activations offloading
- `#3821` [MERGED] eng=14 | core=6 | fanout=1 | perf(orchestrator): move the remaining batch path off the event loop
- `#285` [MERGED] eng=14 | core=5 | fanout=1 | Add rewards server
- `#680` [MERGED] eng=14 | core=5 | fanout=1 | More detailed W&B logs + tensor metrics + loss refactor
- `#2102` [MERGED] eng=14 | core=5 | fanout=1 | use quack for rms norm and sft loss
- `#3463` [MERGED] eng=14 | core=5 | fanout=2 | feat: constant trainer batch size

## 3. 【漏召回抽检】未被召回的大核心文件改动 PR Top 15

- `#4919` [MERGED] core=135 | fanout=2 | churn=4232+/3791- | feat: organize prime-rl-configs into entrypoints, components and blocks
- `#4921` [CLOSED] core=84 | fanout=2 | churn=6843+/5702- | feat: set the run-level fields of rl once
- `#4372` [CLOSED] core=60 | fanout=2 | churn=12083+/5901- | feat(trainer): upload checkpoints to an object store with ckpt.remote_dir
- `#558` [MERGED] core=59 | fanout=1 | churn=257+/257- | Rename to `prime_rl`
- `#1871` [MERGED] core=52 | fanout=1 | churn=510+/521- | chore: consolidate config modules into prime_rl.configs
- `#465` [CLOSED] core=47 | fanout=1 | churn=1501+/12397- | Refactor
- `#469` [MERGED] core=45 | fanout=1 | churn=226+/14430- | Custom inference entrypoint
- `#4949` [OPEN] core=45 | fanout=2 | churn=1336+/1307- | feat: wire every process from PRL_HOSTS
- `#545` [MERGED] core=45 | fanout=1 | churn=807+/482- | Implement single-node RL entrypoint
- `#4230` [OPEN] core=44 | fanout=2 | churn=5736+/281- | Mario/deepseek v41 pp kernels
- `#4381` [MERGED] core=39 | fanout=2 | churn=312+/287- | refactor: rename env servers to env worker pools
- `#4579` [MERGED] core=35 | fanout=2 | churn=16228+/3367- | chore: merge main into sparse filesystem weight broadcast
- `#4822` [OPEN] core=35 | fanout=2 | churn=2766+/135- | feat(modelexpress): engines pull weight versions themselves
- `#1310` [CLOSED] core=35 | fanout=1 | churn=1896+/924- | Feature/zmq environments execution
- `#576` [CLOSED] core=34 | fanout=1 | churn=6285+/17083- | Main test
