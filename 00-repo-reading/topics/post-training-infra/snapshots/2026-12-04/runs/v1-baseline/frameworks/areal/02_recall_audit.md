> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 2 多路召回审计报告：`areal` (`areal-project/AReaL`)

- **总 PR**: 1583 | **核心非噪音池**: 1123
- **总召回 PR**: **627** (39.6% of all, 55.8% of core)
- **多路命中 (≥2 channels)**: 294 (46.9%)
- **架构墓地分流 (`02_graveyard.jsonl`)**: 45 条
- **动态阈值**: `ds_thresh=22.0`, `eng_thresh=29.0`

## 1. 各通道召回量分布

| 召回通道 | 命中数 | 占召回池比例 |
| :--- | --: | --: |
| `R1_rfc_and_competition` | 104 | 16.6% |
| `R2_survival_foundation` | 29 | 4.6% |
| `R3_structural_fanout` | 394 | 62.8% |
| `R4_core_consensus` | 261 | 41.6% |
| `R5_domain_probe` | 187 | 29.8% |
| `R6_cross_repo_pioneer` | 43 | 6.9% |

## 2. 【漏召回抽检】未被召回的高互动核心 PR Top 15

- `#451` [MERGED] eng=28 | core=3 | fanout=2 | refactor: simplify rollout in training scripts with the `connect_engine` API
- `#1360` [OPEN] eng=28 | core=3 | fanout=3 | Add rollout trace logging with `trackio`
- `#538` [MERGED] eng=28 | core=1 | fanout=1 | docs: add "Performance Profiling" guide to best practices
- `#823` [MERGED] eng=27 | core=5 | fanout=2 | refactor(core): simplify HTTP client lifecycle with event loop cleanup
- `#375` [MERGED] eng=27 | core=4 | fanout=2 | [Feature]Allgather logprobs rather than logits in seqlen dim in FSDP Ulysses sp
- `#501` [MERGED] eng=27 | core=3 | fanout=3 | feat: implement GSPO (Group-level Sequential Policy Optimization)
- `#483` [MERGED] eng=27 | core=1 | fanout=1 | fix: access weight_update_mode from config.actor for GRPOConfig (#482)
- `#781` [MERGED] eng=27 | core=1 | fanout=1 | chore: Expose error when lauch sglang server
- `#1447` [MERGED] eng=26 | core=13 | fanout=2 | feat(cli): add agent service cli
- `#1249` [MERGED] eng=25 | core=3 | fanout=2 | fix(sft): report CP-invariant token-count stats (#1242)
- `#521` [MERGED] eng=25 | core=2 | fanout=2 | [Doc] Add Megatron training tutorial doc.
- `#653` [MERGED] eng=25 | core=1 | fanout=1 | fix: prevent port overflow in vLLM server with high data parallelism (fixes #652)
- `#721` [MERGED] eng=24 | core=3 | fanout=2 | feat: Support beam_search in vllm backend
- `#623` [MERGED] eng=23 | core=1 | fanout=1 | fix: prevent zombie vLLM processes when Ray launcher kills tasks
- `#1183` [MERGED] eng=22 | core=14 | fanout=2 | feat(service): add external model API support for inference service

## 3. 【漏召回抽检】未被召回的大核心文件改动 PR Top 15

- `#1540` [CLOSED] core=42 | fanout=1 | churn=41881+/246- | [codex] define exact Agent session lifecycle wire protocol
- `#1539` [CLOSED] core=41 | fanout=1 | churn=40186+/246- | [codex] own complete Agent session lifecycles
- `#1538` [CLOSED] core=40 | fanout=1 | churn=38407+/246- | [codex] add exact Memory session retirement receipts
- `#1537` [CLOSED] core=39 | fanout=1 | churn=37491+/247- | [codex] keep Memory leases through Agent responses
- `#1536` [CLOSED] core=39 | fanout=1 | churn=36051+/247- | [codex] bind Worker Memory turn leases
- `#1535` [CLOSED] core=39 | fanout=1 | churn=35427+/247- | [codex] reap idle Agent sessions concurrently
- `#1533` [CLOSED] core=38 | fanout=1 | churn=34225+/247- | [codex] restore nullable inference routing compatibility
- `#1532` [CLOSED] core=38 | fanout=1 | churn=34180+/247- | [codex] clear broker pin candidate after integrity failure
- `#1530` [CLOSED] core=38 | fanout=1 | churn=33581+/247- | [codex] authenticate Agent session history reads
- `#1527` [CLOSED] core=38 | fanout=1 | churn=33064+/240- | [codex] preserve Agent session identity across HTTP hops
- `#1526` [CLOSED] core=35 | fanout=1 | churn=31808+/206- | [codex] add revocable Agent Memory grant store
- `#1525` [CLOSED] core=34 | fanout=1 | churn=30122+/206- | [codex] enforce Agent Memory grants at Worker admission
- `#1522` [CLOSED] core=33 | fanout=1 | churn=28342+/206- | [codex] define exact Agent Memory scope grants
- `#1520` [CLOSED] core=32 | fanout=1 | churn=26943+/206- | [codex] authenticate DataProxy Worker pair hops
- `#1519` [CLOSED] core=30 | fanout=1 | churn=26371+/190- | [codex] define Worker-scoped Memory turn capability
