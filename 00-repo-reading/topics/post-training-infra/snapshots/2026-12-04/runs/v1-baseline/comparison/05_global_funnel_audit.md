> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../config/ranking_policy.json) · 元信息：[run_meta.md](../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../README.md)

# Stage 5 全局漏斗转化与质量审计总表

| 框架 | Stage 0 总 PR | Stage 1 核心非噪音 | Stage 2 召回池 (%) | Stage 4 精读清单 (压缩比) | 架构墓地池 | 单仓产物入口 |
| :--- | --: | --: | --: | --: | --: | :--- |
| `verl` | 5985 | 4009 | 1751 (29.3%) | **45** (133.0:1) | 200 | [shortlist](../frameworks/verl/04_shortlist.md) · [audit](../frameworks/verl/04_rerank_audit.md) |
| `slime` | 2031 | 1377 | 429 (21.1%) | **45** (45.1:1) | 73 | [shortlist](../frameworks/slime/04_shortlist.md) · [audit](../frameworks/slime/04_rerank_audit.md) |
| `miles` | 4783 | 3306 | 1851 (38.7%) | **45** (106.3:1) | 75 | [shortlist](../frameworks/miles/04_shortlist.md) · [audit](../frameworks/miles/04_rerank_audit.md) |
| `areal` | 1583 | 1123 | 627 (39.6%) | **45** (35.2:1) | 45 | [shortlist](../frameworks/areal/04_shortlist.md) · [audit](../frameworks/areal/04_rerank_audit.md) |
| `roll` | 284 | 142 | 66 (23.2%) | **35** (8.1:1) | 5 | [shortlist](../frameworks/roll/04_shortlist.md) · [audit](../frameworks/roll/04_rerank_audit.md) |
| `skyrl` | 2364 | 1843 | 899 (38.0%) | **45** (52.5:1) | 113 | [shortlist](../frameworks/skyrl/04_shortlist.md) · [audit](../frameworks/skyrl/04_rerank_audit.md) |
| `relax` | 698 | 482 | 295 (42.3%) | **35** (19.9:1) | 7 | [shortlist](../frameworks/relax/04_shortlist.md) · [audit](../frameworks/relax/04_rerank_audit.md) |
| `nemo-rl` | 4269 | 2584 | 1223 (28.6%) | **45** (94.9:1) | 58 | [shortlist](../frameworks/nemo-rl/04_shortlist.md) · [audit](../frameworks/nemo-rl/04_rerank_audit.md) |
| `prime-rl` | 4520 | 3559 | 859 (19.0%) | **45** (100.4:1) | 188 | [shortlist](../frameworks/prime-rl/04_shortlist.md) · [audit](../frameworks/prime-rl/04_rerank_audit.md) |
| **合计** | **26517** | **18425** | **8000 (30.2%)** | **385 (68.9:1)** | **764** | — |
