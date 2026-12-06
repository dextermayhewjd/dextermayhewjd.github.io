> [← 返回 Post-Training Infra 导航页](../../../../README.md) · [← 返回本次运行元信息](run_meta.md)

# Baseline 人工/半自动抽检观察表（2026-12-04）

> 用于对照后续 P1/P2/P3 算法改动前后的推荐质量变化。

## 一、已确认的合理命中（盲测验证）

- **`verl`**：Top 45 自动召回并排入此前人工梳理的核心里程碑（`#7971`, `#8395`, `#8287`, `#6974`, `#5041`, `#5401`, `#4211`, `#5051`, `#6804`, `#5031`, `#6779`, `#3984`, `#6710`, `#7181` 等）；并在无预设探针情况下靠结构分捞出 TileLang/FSDP2 融合头 PR（`#8654`, `#8096`）。
- **`relax`**：自动捞出核心 RFC 主线及竞标对照组（如 RFC #71）。
- **`miles` / `prime-rl` / `skyrl`**：在无融合算子探针情况下，`04_shortlist` 依然靠结构信号捞出了 `miles #3741`（Triton fused logprob）、`prime-rl #3651`（overlap moe kernel）、`skyrl #2685`（NVFP4 round-trip kernel）。

## 二、已观测到的算法短板（待后续版本修复）

| 问题编号 | 现象与位置 | 根因定位 | 对应改造阶段 |
| :--- | :--- | :--- | :--- |
| **Gap-1** | `domains.json` 20 个概念之外的高分机制（如 Fused Kernel、Async Checkpoint、调度抽象）无法在 Stage 5 矩阵自动浮现 | Stage 5 仅扫描封闭词表，缺少无概念高分 PR 聚类 | **P1（未知热点自动发现）** |
| **Gap-2** | `04_shortlist` 同簇去重仅靠 `max_per_concept_cluster=4`，无概念标签的同类重构 PR 仍可能扎堆 | `stage4_rerank.py` 未实现基于改动文件 Jaccard / 标题重合度的 MMR | **P2（Stage 4 真 MMR 去重）** |
| **Gap-3** | Stage 5 仅按最早合入 `primary_concepts` PR 算 Originator，早期小修撞词可能抢占首创；低 Review 仓（`slime` 15.2% / `roll` 8.8%）共识信号偏弱 | `stage5_cross_repo.py` 未区分小修与实质实现/RFC；`stage3_rank.py` 缺乏单测/下游引用补偿 | **P3（Originator 与低 Review 修正）** |

## 三、待补充抽检（下一轮人工打标预留）

- [ ] `verl` Top 15 逐条打标（合理 / 水PR / 原因）
- [ ] `miles` / `slime` Top 15 逐条打标
- [ ] `relax` Top 15 逐条打标
