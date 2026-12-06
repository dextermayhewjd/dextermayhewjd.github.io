# PR Evolution Funnel — 跨开源仓库架构演进漏斗引擎设计文档

> **定位**：面向多仓库横向架构演进研究的**通用、解耦、白盒可审计** PR / RFC / Commit 筛选与分析引擎。  
> **核心隐喻**：将“从数万条 PR / Issue / Commit 中发现真正关键的架构设计、被淘汰的路线与跨框架演化规律”建模为经典的 **搜广推（Multi-Stage Funnel：多路召回 → 白盒精排 → 多样性重排）** 系统。  
> **首个落地专题**：[post-training-infra](../../topics/post-training-infra/README.md)（9 个中美主流 RL 后训练框架，26,517 PR / 6,636 Issue / 17,565 Commit）。

---

## 1. 设计原则与三层物理隔离

为了保证引擎能够跨专题复用（如未来扩展至 `inference-engine`、`agent-harness`、`distributed-storage` 等），且任意一步决策不满意都可**独立审计与局部重跑**，本系统严格执行三层物理隔离：

```text
00-repo-reading/
├── tools/
│   └── pr-evolution-funnel/               # 【层 1：通用引擎层 — 100% 领域无关】
│       ├── DESIGN.md                      # 本文档：架构契约、角色边界与审计标准
│       ├── common.py                      # 通用 --topic-dir 路径与配置加载
│       ├── stage0_ingest/                 # Stage 0：全量元数据爬取与验收脚本
│       ├── stage1_features.py             # Stage 1：纯客观事实特征工程（零权重）
│       ├── stage2_recall.py               # Stage 2：6 路多路召回 + 负样本墓地分流
│       ├── stage3_rank.py                 # Stage 3：四因子白盒打分
│       ├── stage4_rerank.py               # Stage 4：跨仓配额 + Domain/时间打散 + 冷启动
│       └── stage5_cross_repo.py           # Stage 5：跨仓库概念扩散时滞与收敛/分叉矩阵
│
└── topics/<topic-name>/                   # 【层 2 & 3：专题配置与专题数据层】
    ├── funnel_config/                     # 纯声明式配置（修改决策只改这里，不改引擎代码）
    │   ├── repos.json                     # 目标仓库列表与角色标签
    │   ├── domains.yaml                   # 问题域 Taxonomy、核心路径与概念探针词表
    │   ├── noise_rules.yaml               # 噪音路径/标签/Bot 过滤规则
    │   └── ranking_policy.yaml            # 召回阈值、四因子权重、冷启动窗口、重排配额
    ├── comparison/                        # 跨仓库汇总校验、全局漏斗审计与扩散矩阵
    └── frameworks/<fw>/
        ├── raw/                           # Stage 0 不可变原始元数据（只读层）
        ├── filtered/                      # Stage 1~4 逐层中间产物 + 逐层审计报告
        └── deep_dive/                     # 最终精读、完整 Review 评论与核心 Diff
```

### 核心隔离契约
1. **引擎与领域解耦**：`tools/pr-evolution-funnel/` 中不得硬编码任何特定领域的框架名、目录名或领域关键词；所有领域知识必须以声明式文件放在 `<topic-dir>/funnel_config/` 中。
2. **阶段之间单向契约**：每一阶段只读取上一阶段的标准化 JSONL 输出与 `funnel_config/`，只写入本阶段输出与本阶段 Audit 报告。**任何阶段重跑均具备幂等性**，不会污染上游数据。
3. **白盒可解释 & 证据诚实**：
   - 每条进入精排的 PR 必须携带完整 `score_breakdown`（各项原始特征与归一化子分）；
   - 所有跨仓演进结论必须锚定可追溯的精确 `repo` + `PR/Issue #number` + `created_at/merged_at`，严禁臆造编号或日期。

---

## 2. 协作角色定义（Roles & Ownership）

本体系支持人机协同或多人分工，按职责拆分为 **4 个解耦角色**：

| 角色 | 负责目录 / 产物 | 核心职责 | 不应越界做的事 |
| :--- | :--- | :--- | :--- |
| **1. Engine Builder（引擎构建者）** | `tools/pr-evolution-funnel/` | 维护各阶段纯函数流水线、特征计算正确性、性能与脚本健壮性 | 不在代码里写死某个专题的业务偏好或领域词表 |
| **2. Domain Curator（专题策划者）** | `topics/<topic>/funnel_config/` | 定义研究范围（`repos.json`）、问题域与概念探针（`domains.yaml`）、噪音规则与排序策略（`ranking_policy.yaml`） | 不直接手改原始数据或硬改输出榜 |
| **3. Pipeline Auditor（漏斗审计者）** | `filtered/0*_audit.md`、`comparison/*_audit.md` | 逐层审查特征分布、漏召回抽检、权重敏感性、重排覆盖热力图，提出具体的配置或特征修订意见 | 不凭直觉全盘推翻，必须定位到具体 Stage 与具体规则 |
| **4. Deep-Dive Reader（深度研读者）** | `frameworks/<fw>/deep_dive/`、`frameworks/<fw>/README.md`、`domains/*` | 基于最终 Shortlist 与竞标对照组拉取深楼评论/代码 Diff，提炼架构取舍并回写专题知识库 | 不在未过滤的 2 万条噪音 PR 里盲目翻找 |

---

## 3. 核心架构思想：什么是“好设计”的可观测信号？

除了直觉上常见的“代码量大 / 评论多”，本引擎重点捕捉 **8 类高信噪比架构信号**：

### 基础三原则
1. **抗重构生存性（Survival / Lindy Effect）**：经历多次重构后，核心模块/抽象文件依然存活并持续被增量扩展，而非被删除或推倒重写。
2. **跨框架共性（Cross-Framework Convergence）**：同一工程矛盾与解法在多个独立框架中均演化为高权重核心组件，说明其由底层物理/算法约束驱动，具备必然性。
3. **特异性与扩散性（Differentiation & Viral Diffusion）**：某个框架率先落地的新机制，在随后的时间窗口内被其他框架快速吸收、讨论或跟进实现。

### 五个高穿透力衍生信号
4. **架构墓地 / 反生存负样本（Architecture Graveyard）**：曾经高改动、高讨论，但数月后被 `revert`、`deprecate`、`remove` 或大规模重写替代的失败路线——专门回答“**淘汰了什么、为什么淘汰**”。
5. **1-to-N 竞标对照组（Competitive RFC Selection）**：同一个 Issue/RFC 关联多个 PR（1 个 Merged 胜出 + N 个 Closed 落选），天然构成带正负标签的 Pairwise 设计博弈样本。
6. **后续引用引力中心（Downstream Citation / In-Degree）**：合入后被后续大量 PR / Issue 的正文 `#编号` 显式引用，或所创建文件在 30/90/180 天内持续被大量后续 PR 增量修改。
7. **模块共变打破度（Co-change Graph Decoupling）**：基于 `commits.jsonl` 统计模块两两共变频率；若某 PR 合入后显著降低了原本高频绑定修改的两个模块的共变率，则识别为一次成功解耦重构。
8. **跨框架概念扩散时滞（Diffusion Lag & Originator）**：针对关键机制提取其在各仓库首次出现 PR 的时间戳序列，量化区分 **范式发明者（Originator）**、**高速收敛热点** 与 **单仓私有定制**。

---

## 4. 六阶段解耦流水线与数据契约

### Stage 0：全量原始数据采集（Ingest — 已完成）
- **脚本**：`stage0_ingest/{crawl_commits,crawl_github,backfill_unmerged_files,backfill_files_graphql,verify_stats}.py`
- **输出**（`frameworks/<fw>/raw/`，只读不可变）：
  - `prs.jsonl`：全量 PR（`OPEN` / `MERGED` / `CLOSED`）+ 100% 改动文件路径 `files`
  - `issues.jsonl`：全量 Issue（含以 Issue 形式提交的 RFC）
  - `commits.jsonl`：默认分支全量 Commit 与 `--name-status` 文件列表
  - `issue_pr_links.json`：Issue/RFC $\leftrightarrow$ 引用 PR 映射表
  - `state.json`：抓取游标与线上总数校验记录
- **审计报告**：`comparison/crawl_summary.md`（验证本地/线上条数 100% 对齐、文件路径覆盖率 100%）。

---

### Stage 1：特征工程库（Feature Store）
- **脚本**：`stage1_features.py`
- **输入**：`raw/*.jsonl` + `raw/issue_pr_links.json` + `funnel_config/{domains.yaml,noise_rules.yaml}`
- **输出**：`filtered/01_features.jsonl`（与 `prs.jsonl` 1:1 对齐，不删任何一条 PR）
- **原则**：**纯客观事实计算，零主观权重、零截断**。每条记录计算 6 组特征：
  1. **噪音与基础过滤标记**：`is_bot`, `is_docs_only`, `is_tests_only`, `is_ci_only`, `is_deps_only`, `core_files_count`, `core_code_ratio`
  2. **结构冲击特征（Impact）**：`touched_core_modules`（命中的核心子目录集合）、`cross_module_fanout`（跨核心模块数）、`log_churn`（净增删规模）、`new_core_files_count`（新建核心代码文件数）
  3. **生存与演进特征（Survival & Graveyard）**：
     - `created_files_survived_ratio`（新建核心文件在仓库最新快照中仍存活的比例）
     - `created_files_lifespan_days`（新建文件存活天数）
     - `downstream_touch_count_90d / total`（后续 PR 增量修改这些文件的次数）
     - `is_reverted`, `is_deprecation_or_removal`, `replaces_old_code_ratio`（删除占比与替代关键词信号）
  4. **图谱与竞标特征（Graph & Competition）**：
     - `in_degree_citations`（被其他 PR / Issue 正文 `#编号` 引用的次数）
     - `linked_issue_competition_size`（关联 Issue 对应的总 PR 数，≥2 即竞标/多轮迭代组）
     - `is_rfc_explicit`（标题/标签/关联 Issue 明确为 RFC / Proposal / Design）
     - `cochange_decoupling_score`（合入前后相关模块共变率变化，可选高级特征）
  5. **核心圈博弈特征（Consensus）**：
     - `author_is_core`（作者提交量居该仓前 15% 或 `MEMBER/OWNER`）
     - `comments_count`, `review_threads_count`, `changes_requested_count`, `unique_reviewers_count`, `core_reviewer_participated`
  6. **主题与扩散特征（Domain & Concept Probes）**：
     - `matched_domains`: 命中的问题域列表（对齐 `domains.yaml`）
     - `matched_concepts`: 命中的细分技术概念列表（如 `partial_rollout`, `staleness`, `r3_routing_replay`, `immutable_lora`, `vlm_packing` 等）
- **审计报告（`filtered/01_feature_audit.md`）**：
  - 各数值特征的 P50 / P90 / P99 分位数与非零覆盖率；
  - 噪音过滤比例统计（确认没有把核心代码误标成噪音）；
  - 每个关键特征的 Top 10 极值样本抽检表。

---

### Stage 2：多路召回与墓地分流（Multi-Channel Recall）
- **脚本**：`stage2_recall.py`
- **输入**：`filtered/01_features.jsonl` + `funnel_config/ranking_policy.yaml`
- **输出**：
  - `filtered/02_recalled.jsonl`（通过至少 1 路召回的候选池，每条记录 `recall_channels: [...]`）
  - `filtered/02_graveyard.jsonl`（独立分流的“被淘汰/被回滚/大重构废弃”负样本池）
- **6 路并行召回通道**：
  - `R1_rfc_and_competition`：显式 RFC 或 1-to-N 竞标组内的全部 PR（**包含 Closed 落选方案**）
  - `R2_survival_foundation`：新建核心文件长期存活且下游增量修改热度居前（奠基 PR）
  - `R3_structural_fanout`：跨 ≥K 个核心子模块且非纯文档/CI 的边界变更 PR
  - `R4_core_consensus`：核心圈高争议 / 高 Review 深度 / 高下游引用入度 PR
  - `R5_domain_probe`：命中核心 Domain 探针且达到最低结构门槛的 PR
  - `R6_cross_repo_pioneer`：在任一关键概念中属于该仓最早一批（前 3 个）引入的 PR
- **审计报告（`filtered/02_recall_audit.md`）**：
  - 总召回率（目标压至原库 8%–15%）、各路召回量与两两重叠率；
  - **【核心审计项】漏召回抽检表**：在**未被任何一路召回**的 PR 中，列出评论数 Top 20 和核心改动量 Top 20，人工一眼核查是否有遗漏的重要设计。

---

### Stage 3：四因子白盒精排（White-Box Ranking）
- **脚本**：`stage3_rank.py`
- **输入**：`filtered/02_recalled.jsonl` + `funnel_config/ranking_policy.yaml`
- **输出**：`filtered/03_ranked.jsonl`
- **类比广告 eCPM 的正交打分模型**：
  - 先在**单仓内**对每个原始指标做分位数归一化（`rank_pct ∈ [0, 1]`），避免大仓绝对值碾压小仓；
  - 计算 4 个正交主因子（每个因子映射到 `[base, 1.0]` 防止单一零值误杀，具体权重全部由 `ranking_policy.yaml` 控制）：
    1. `S_impact`：跨模块扇出 + 核心改动占比 + 新建核心骨架
    2. `S_survival`：文件存活率 + 下游增量热度 + 引用入度（**对近 N 天新 PR 自动启用冷启动平滑下界，避免年龄歧视**）
    3. `S_consensus`：核心圈 Review 深度 + `CHANGES_REQUESTED` 博弈度 + RFC/竞标加成
    4. `S_diffusion`：所命中概念在跨 9 仓中的出现广度（共性分）+ 在该概念中的领先位置（先发分）
  - 综合得分：`arch_score = (S_impact^w1) * (S_survival^w2) * (S_consensus^w3) * (S_diffusion^w4) * cold_start_multiplier`
  - 每条 PR 强制保存完整 `score_breakdown` 字段。
- **审计报告（`filtered/03_rank_audit.md`）**：
  - Top 30 PR 的 `score_breakdown` 白盒明细表；
  - 因子相关性检查（确认四因子确实正交而非重复计分）；
  - Merged vs Closed 占比检查（确认竞标落选 RFC 保留在独立视图中，不干扰主线演进榜）。

---

### Stage 4：多样性重排与最终阅读清单（Re-ranking）
- **脚本**：`stage4_rerank.py`
- **输入**：`filtered/03_ranked.jsonl` + `funnel_config/ranking_policy.yaml`
- **输出**：
  - `filtered/04_shortlist.jsonl` & `filtered/04_shortlist.md`（每个框架最终精读清单，含主线演进 Top N + 竞标对照组 + 墓地对照）
- **重排策略（防塌缩）**：
  1. **Domain 覆盖保底**：确保每个框架在目标 Domain（如 5 大域 + 多模态/可观测）都有代表性 PR，防止全挤在单一热点；
  2. **时间切片打散**：将每个仓库按生命周期切分为 3–4 个窗口（早期奠基 / 成长期 / 近期前沿），按配额保底选取；
  3. **冷启动名额保护**：为近 90 天高 `S_impact × S_consensus` 的前沿 PR 保留专属槽位（保护 `Relax`、`miles`、`prime-rl` 等 2026 Q4 新特性）；
  4. **MMR 相似去重**：同一概念/同一 Issue 簇下避免连续塞入 5 个同类小修复，保留主 PR + 最具代表性的迭代/竞标 PR。
- **审计报告（`filtered/04_rerank_audit.md`）**：
  - `Domain × 时间窗口` 覆盖热力图；
  - **【核心审计项】边界变动表**：明确列出被重排规则**“捞上来”**的 Top 10 PR 与**“挤下去”**的 Top 10 PR 及其原因，供决策复盘。

---

### Stage 5：跨仓库扩散与共性/特异性综合（Cross-Repo Synthesis）
- **脚本**：`stage5_cross_repo.py`
- **输入**：全部框架的 `01_features.jsonl`、`02_recalled.jsonl`、`02_graveyard.jsonl`、`04_shortlist.jsonl`
- **输出**（版本化目录 `snapshots/<date>/runs/<run-id>/comparison/` 与 `run_meta.md`）：
  - `05_diffusion_matrix.md`：关键技术概念 × 全框架的**首次实质落地时间轴（Originator → 吸收顺序 → 扩散时滞）**（通过 `stage5_synthesis` 门槛滤除早期微小撞词 PR）；
  - `05_convergence_vs_divergence.md`：**跨仓强共性收敛清单**、**局部先行/分叉探索清单**与**跨仓共同墓地清单**；
  - `05_global_funnel_audit.md`：全框架全局漏斗转化率总表；
  - `05_unlabeled_discovery.md`：**无监督词表盲区自动聚类报告**（从所有无预设概念标签的高分 PR 中自动抽取跨仓高频候选词元与全局 Top PR，反哺下一版 `domains.json`）；
  - `run_meta.md`：自动记录 `run_id`、`generated_at`、`snapshot_date`、`engine_git_commit`、`diff_from_prev_run` 与冻结 `config/` 指针。

---

## 4.5 引擎 v2 完整升级要点（2026-12-04）

1. **不可变版本化快照路径**：所有 Stage 0–5 脚本均原生支持 `--snapshot-date YYYY-MM-DD --run-id <ver>`（不传时保持旧目录向后兼容），自动冻结当次 `config/*.json`、自动提取 `commits.jsonl` 默认分支 `head_sha` 写入 `repos_manifest.json`，并在每份自动生成 Markdown 顶行注入版本号、生成时间、配置链接与一键回跳导航页。
2. **Stage 3 低 Review 仓共识替代**：当仓库 Review 覆盖率低于阈值时，除权重覆盖外，自动将 `s_consensus` 切换为基于后续引用入度（`in_degree_citations`）与下游修改热度（`downstream_touch_count_total`）的替代共识公式。
3. **Stage 4 真 MMR 去重与声明式软控槽**：引入基于标题词元 + 核心改动模块加权 Jaccard 的真 MMR 相似度惩罚与硬截断（`stage4_reranking.mmr`），并支持声明式 `soft_cap_groups`（如限制无概念标签的单仓新模型/硬件适配 PR 占槽上限），引擎保持 100% 领域无关。
4. **Stage 5 实质 Originator 与自动盲区发现**：首创归因优先取满足实质规模/RFC 门槛的最早合入 PR；自动产出 `05_unlabeled_discovery.md` 打破封闭词表盲区。

---

## 5. 不满意时的快速定位与迭代手册

当最终榜单或跨仓结论不符合工程直觉时，**严禁直接手改输出文件**，按以下决策树定位并重跑单层：

| 现象 | 查阅的审计文件 | 定位根因 | 修正动作 & 重跑范围 |
| :--- | :--- | :--- | :--- |
| 某件公认的里程碑 PR 根本没出现在最终清单 | `02_recall_audit.md`（先查召回）$\rightarrow$ `04_rerank_audit.md`（再查是否被挤掉） | 召回规则漏掉，或重排配额太紧 | 调整 `domains.yaml` / 召回阈值（重跑 Stage 2–4），或调整重排槽位（仅重跑 Stage 4） |
| 刷行数/改配置的水 PR 排进前列 | `01_feature_audit.md` + `03_rank_audit.md` | 噪音路径没排干净，或 `S_impact` 对行数权重过高 | 补充 `noise_rules.yaml`（重跑 Stage 1–4），或降低 churn 权重（仅重跑 Stage 3–4） |
| 新仓库/近期新特性明显吃亏 | `03_rank_audit.md` + `04_rerank_audit.md` | `S_survival` 对新 PR 惩罚过重 | 调高 `ranking_policy.yaml` 中 `cold_start_days` 与平滑下界（仅重跑 Stage 3–4） |
| 某领域（如多模态/可观测）几乎为空 | `01_feature_audit.md` + `05_diffusion_matrix.md` | 探针关键词过窄，或该框架确实尚未投入 | 扩充 `domains.yaml` 探针后重跑 Stage 1，对比前后命中率确认是“词表问题”还是“事实空白” |

---

## 6. 迁移到新专题的最小步骤

未来研究任意新方向（如 `topics/inference-engine/`）：
1. 创建 `topics/<new-topic>/funnel_config/`（`repos.json`, `domains.yaml`, `noise_rules.yaml`, `ranking_policy.yaml`）；
2. 运行 `stage0_ingest/*.py --topic-dir topics/<new-topic>` 完成原始数据采集；
3. 依次运行 `stage1_features.py` ~ `stage5_cross_repo.py --topic-dir topics/<new-topic>`；
4. 审查逐层 `*_audit.md` 并微调 `funnel_config/`，定稿后进入 `deep_dive/`。
