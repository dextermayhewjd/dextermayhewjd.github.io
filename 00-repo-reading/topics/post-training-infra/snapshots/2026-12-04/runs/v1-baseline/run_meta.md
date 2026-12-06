> [← 返回 Post-Training Infra 导航页](../../../../README.md) · [← 返回本周期运行对比表](../README.md)

# Run 元信息与转化总览 · `v1-baseline`

## 一、可追溯元信息（Provenance）

| 字段 | 值 |
| :--- | :--- |
| **推荐版本号 (`run_id`)** | `v1-baseline` |
| **生成时间 (`generated_at`)** | `2026-12-04 19:22:29 +0800` |
| **绑定抓取底座 (`snapshot_date`)** | `2026-12-04`（[crawl_summary.md](../../crawl_summary.md) · [repos_manifest.json](../../repos_manifest.json)） |
| **漏斗引擎代码 Commit (`engine_git_commit`)** | `694bd54189c54f0d650382ee4003ca92565882ae` |
| **相对上版改动 (`diff_from_prev_run`)** | 首个基线版本：20 个预设概念探针 + 四因子白盒精排 + 主概念硬上限去重 (`max_per_concept_cluster=4`) |
| **当次冻结配置副本** | [repos.json](config/repos.json) · [domains.json](config/domains.json) · [noise_rules.json](config/noise_rules.json) · [ranking_policy.json](config/ranking_policy.json) |
| **跨仓自动报表** | [01_global_feature_audit.md](comparison/01_global_feature_audit.md) · [05_global_funnel_audit.md](comparison/05_global_funnel_audit.md) · [05_diffusion_matrix.md](comparison/05_diffusion_matrix.md) · [05_convergence_vs_divergence.md](comparison/05_convergence_vs_divergence.md) |
| **人工核查结论** | [spot_check.md](spot_check.md) |

### 关键策略参数摘录
- **四因子权重**：`impact=0.30, survival=0.25, consensus=0.20, diffusion=0.25`（低 Review 仓 `<0.25` 切换为 `0.35 / 0.30 / 0.10 / 0.25`）
- **冷启动保护**：近 90 天 `survival_floor=0.55`、`boost_multiplier_max=1.15`、重排保留 `cold_start_reserved_slots=8`
- **重排去重**：`max_per_concept_cluster=4`（按主概念硬计数，尚无文件/标题相似度 MMR）

---

## 二、全局漏斗转化指标与 9 仓直达入口

| 框架 | Stage 0 总 PR | Stage 1 非噪音 | Stage 2 召回池 (%) | Stage 4 精读清单 (压缩比) | 墓地池 | 单仓产物直达 |
| :--- | --: | --: | --: | --: | --: | :--- |
| `verl` | 5985 | 4009 | 1751 (29.3%) | **45** (133.0:1) | 200 | [推荐榜](frameworks/verl/04_shortlist.md) · [未召回](frameworks/verl/02_recall_audit.md) · [重排进出](frameworks/verl/04_rerank_audit.md) |
| `slime` | 2031 | 1377 | 429 (21.1%) | **45** (45.1:1) | 73 | [推荐榜](frameworks/slime/04_shortlist.md) · [未召回](frameworks/slime/02_recall_audit.md) · [重排进出](frameworks/slime/04_rerank_audit.md) |
| `miles` | 4783 | 3306 | 1851 (38.7%) | **45** (106.3:1) | 75 | [推荐榜](frameworks/miles/04_shortlist.md) · [未召回](frameworks/miles/02_recall_audit.md) · [重排进出](frameworks/miles/04_rerank_audit.md) |
| `areal` | 1583 | 1123 | 627 (39.6%) | **45** (35.2:1) | 45 | [推荐榜](frameworks/areal/04_shortlist.md) · [未召回](frameworks/areal/02_recall_audit.md) · [重排进出](frameworks/areal/04_rerank_audit.md) |
| `roll` | 284 | 142 | 66 (23.2%) | **35** (8.1:1) | 5 | [推荐榜](frameworks/roll/04_shortlist.md) · [未召回](frameworks/roll/02_recall_audit.md) · [重排进出](frameworks/roll/04_rerank_audit.md) |
| `skyrl` | 2364 | 1843 | 899 (38.0%) | **45** (52.5:1) | 113 | [推荐榜](frameworks/skyrl/04_shortlist.md) · [未召回](frameworks/skyrl/02_recall_audit.md) · [重排进出](frameworks/skyrl/04_rerank_audit.md) |
| `relax` | 698 | 482 | 295 (42.3%) | **35** (19.9:1) | 7 | [推荐榜](frameworks/relax/04_shortlist.md) · [未召回](frameworks/relax/02_recall_audit.md) · [重排进出](frameworks/relax/04_rerank_audit.md) |
| `nemo-rl` | 4269 | 2584 | 1223 (28.6%) | **45** (94.9:1) | 58 | [推荐榜](frameworks/nemo-rl/04_shortlist.md) · [未召回](frameworks/nemo-rl/02_recall_audit.md) · [重排进出](frameworks/nemo-rl/04_rerank_audit.md) |
| `prime-rl` | 4520 | 3559 | 859 (19.0%) | **45** (100.4:1) | 188 | [推荐榜](frameworks/prime-rl/04_shortlist.md) · [未召回](frameworks/prime-rl/02_recall_audit.md) · [重排进出](frameworks/prime-rl/04_rerank_audit.md) |
| **合计** | **26517** | **18425** | **8000 (30.2%)** | **385 (68.9:1)** | **764** | — |
