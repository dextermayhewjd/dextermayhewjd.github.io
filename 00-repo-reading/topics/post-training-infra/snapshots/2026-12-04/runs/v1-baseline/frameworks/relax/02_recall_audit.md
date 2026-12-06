> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 2 多路召回审计报告：`relax` (`redai-studio/Relax`)

- **总 PR**: 698 | **核心非噪音池**: 482
- **总召回 PR**: **295** (42.3% of all, 61.2% of core)
- **多路命中 (≥2 channels)**: 161 (54.6%)
- **架构墓地分流 (`02_graveyard.jsonl`)**: 7 条
- **动态阈值**: `ds_thresh=4.0`, `eng_thresh=38.0`

## 1. 各通道召回量分布

| 召回通道 | 命中数 | 占召回池比例 |
| :--- | --: | --: |
| `R1_rfc_and_competition` | 107 | 36.3% |
| `R2_survival_foundation` | 15 | 5.1% |
| `R3_structural_fanout` | 212 | 71.9% |
| `R4_core_consensus` | 82 | 27.8% |
| `R5_domain_probe` | 93 | 31.5% |
| `R6_cross_repo_pioneer` | 26 | 8.8% |

## 2. 【漏召回抽检】未被召回的高互动核心 PR Top 15

- `#796` [MERGED] eng=32 | core=4 | fanout=2 | perf(megatron): add conservative async checkpoint staging
- `#633` [MERGED] eng=32 | core=2 | fanout=2 | feat(retool): add end-to-end native SFT, GRPO and K8 evaluation
- `#777` [OPEN] eng=29 | core=5 | fanout=2 | feat(megatron): support seeded random initialization
- `#613` [MERGED] eng=29 | core=2 | fanout=1 | ci: run integration tests on Qwen3.5-4B
- `#863` [OPEN] eng=24 | core=5 | fanout=2 | perf(megatron): reduce host synchronization and add staged shared-expert overlap
- `#875` [MERGED] eng=24 | core=1 | fanout=1 | fix(launch): select CUDA forward compatibility per node
- `#406` [OPEN] eng=23 | core=5 | fanout=2 | 【No.5】fix(metrics): deduplicate spec decoding metrics
- `#335` [MERGED] eng=23 | core=2 | fanout=1 | 【No.8】test(agentic): add cross-protocol request consistency tests
- `#654` [MERGED] eng=22 | core=1 | fanout=1 | ci: parallelize CPU and GPU unit tests with pytest-xdist
- `#269` [CLOSED] eng=21 | core=2 | fanout=2 | feat(rollout): add SGLang native group sampling
- `#718` [MERGED] eng=21 | core=1 | fanout=1 | refactor(docker): consolidate image patches
- `#771` [MERGED] eng=20 | core=8 | fanout=1 | perf(replay): store MoE routes as uint8 and prefetch layers progressively
- `#763` [MERGED] eng=20 | core=6 | fanout=1 | perf(qwen38): accelerate exact QSA top-k selection with score bounds
- `#127` [MERGED] eng=20 | core=2 | fanout=1 | feat(rollout): Optimize multi-turn Rollout request scheduling
- `#519` [OPEN] eng=20 | core=2 | fanout=1 | 【No.14】perf(agentic): materialize Session exports off the event loop

## 3. 【漏召回抽检】未被召回的大核心文件改动 PR Top 15

- `#42` [MERGED] core=15 | fanout=2 | churn=5182+/22- | feat(models): support dots.mocr training
- `#771` [MERGED] core=8 | fanout=1 | churn=438+/76- | perf(replay): store MoE routes as uint8 and prefetch layers progressively
- `#166` [CLOSED] core=7 | fanout=2 | churn=21209+/173- | 【No.21】Hybrid-async 多模态可归因性能优化
- `#753` [OPEN] core=7 | fanout=2 | churn=930+/0- | feat(sft): add 40-GPU MiMo-V2.6-Pro LoRA recipe
- `#540` [MERGED] core=7 | fanout=2 | churn=730+/63- | perf(weight-sync): automate MoE expert routing
- `#253` [CLOSED] core=7 | fanout=2 | churn=458+/29- | perf(megatron): skip zero-advantage backward
- `#763` [MERGED] core=6 | fanout=1 | churn=1385+/16- | perf(qwen38): accelerate exact QSA top-k selection with score bounds
- `#531` [CLOSED] core=6 | fanout=2 | churn=386+/2- | feat(precision): add direct FP32 language model heads
- `#810` [MERGED] core=6 | fanout=2 | churn=32+/11- | 【No.13 12/N】refactor(args): read checkpoint interval args directly
- `#863` [OPEN] core=5 | fanout=2 | churn=1864+/301- | perf(megatron): reduce host synchronization and add staged shared-expert overlap
- `#406` [OPEN] core=5 | fanout=2 | churn=1310+/58- | 【No.5】fix(metrics): deduplicate spec decoding metrics
- `#494` [OPEN] core=5 | fanout=2 | churn=908+/6- | feat(training): add FLOPs-balanced microbatches
- `#614` [MERGED] core=5 | fanout=2 | churn=424+/6- | fix(metrics): calculate Gemma4 native MFU
- `#681` [OPEN] core=5 | fanout=2 | churn=406+/12- | perf(data): project required Parquet columns from dataset config
- `#725` [OPEN] core=5 | fanout=2 | churn=270+/86- | feat(weight-sync): stage delta receive before the original apply barrier
