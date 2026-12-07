# Post Training Infra 专题的交流过程

## 2026-12-04 · 从小红书 Relax 岗位与 12 个 RFC 竞标任务切入

你贴出了小红书大模型 RL 训练引擎与全模态长程 Agentic RL 两个实习岗位描述，以及 `redai-studio/Relax` 的 12 个社区任务/RFC 竞标表，提出两个核心问题：
1. 这些 RFC 与其他主流 RL 框架的演化历程是否相似、在时间节点上是否存在必然性？
2. 是否有必要对历史 PR 做全量爬取，并针对关键性质做筛选？

助手结合 `Relax` 及 `veRL / AReaL / slime / ROLL / OpenRLHF` 的架构演进做了对照：宏观上存在由显存墙、通信墙和长尾延迟驱动的四阶段趋同演化（同步混部 → 长 CoT 吞吐与复读治理 → 异步训推分离与 Agentic/增量权重/不可变 LoRA → 千卡级 Straggler 与故障可观测性），而具体 RFC 形态因底座抽象不同而分叉。在方法上，建议采用「元数据全量爬取 + 漏斗式关键性质筛选 + 重点 RFC/PR 精读（含已关闭竞标方案对比）」，而不是盲拉全量代码 Diff。

## 2026-12-04 · 按 2026 年 12 月中美工业界现状重新筛选目标仓库

你要求在已有 5 个框架基础上加入 `SkyRL` 做全量爬取，并先给详细方案；随后你连续追问了两个关键视角：
1. 从「当前 Agentic 表现 + 面向未来多模态能力」视角应如何取舍框架？
2. 站在 **2026 年 12 月** 中美工业界真实招聘需求视角，在锁定 `veRL / slime / AReaL / ROLL` 的前提下，其余框架该如何保留？

助手通过 GitHub GraphQL 拉取了截至 2026-12-04 近 90 天与近 30 天的真实工程流速，核验出三处关键事实：
- `radixark/miles`（近 90 天 1,889 PR / 1,631 commits）已成为 `slime`（近 90 天 208 PR / 54 commits）2026 H2 的生产与前沿演进正统接棒者；
- 北美 2026 Q4 工程流速最猛的训练引擎是 `PrimeIntellect-ai/prime-rl`（近 30 天 540 PR）、`NVIDIA-NeMo/RL`（近 30 天 431 PR）与 `skyrl-project/SkyRL`（近 30 天 208 PR），而 `meta-pytorch/torchforge` 近 90 天仅 3 PR、`OpenRLHF` 退居低速维护；
- `redai-studio/Relax` 正处于 2026 Q4 爆发期（近 90 天占总 PR 77%），且直接对应你的定向求职与全模态观察；`alibaba/ROLL` 开源侧近 90 天仅 8 commits，保留成本极低。

双方最终拍板 **9 个目标仓库**：`verl`、`slime`、`miles`、`areal`、`roll`、`skyrl`、`relax`、`nemo-rl`、`prime-rl`。

## 2026-12-04 · 确认目录层级与 Stage 0 全量爬取方案

围绕目录组织，你明确了最终落盘规范：
- 原版源码仓库（如后续 clone 源码）放在 `/home/hongshi/projects/`；
- 研究文档与爬取分析产物放在本专题目录 `00-repo-reading/topics/post-training-infra/` 下，每个框架在 `frameworks/<fw>/` 内各自包含 `raw/`、`filtered/`、`deep_dive/` 三层，不覆盖既有 `README.md`。

关于全量爬取方式，双方核定了三轨零遗漏方案：GitHub GraphQL 全量拉取 PR（含 Open/Merged/Closed）与 Issue/RFC，本地 blobless bare clone 零配额导出默认分支 Commits 并回填已合入 PR 的文件路径，再通过独立 REST 与批量 GraphQL 补齐全部未合入 PR 的文件路径。

Stage 0 执行完成并生成验收报告：**26,517/26,517 PR、6,636/6,636 Issue、17,565 Commit、9 仓文件路径覆盖率 100.0%**，原始数据共 ~181 MB。[Stage 0 全量验收报告](snapshots/2026-12-04/crawl_summary.md)

## 2026-12-04 · 提出类「搜广推」漏斗建模与三层解耦架构

完成原始数据采集后，你提出好设计的三条判断直觉——**抗重构留存性、跨框架共性、特异性改进及后续被吸收扩散**——并提出把 PR/RFC 筛选建模成类似「搜广推（推荐/广告）」的多层漏斗问题，同时要求整个方案具备**清晰的角色分工、高度解耦、可逐层审计、不满意可局部重设计重跑**的能力。

助手结合本仓库已有的 `00-repo-reading/` 体系，设计了三层物理隔离方案：
1. **通用引擎层**：抽离至 [pr-evolution-funnel](../../tools/pr-evolution-funnel/DESIGN.md)（100% 领域无关，含 `Stage 0`–`Stage 5`，通过 `--topic-dir` 跨专题复用）；
2. **专题配置层**：留在 [funnel_config/](funnel_config/repos.json)（纯声明式 JSON，修改决策不改引擎代码）；
3. **专题产物层**：原始数据与逐层筛选/审计结果分别落盘在 `frameworks/<fw>/{raw,filtered,deep_dive}` 与 `comparison/`。

你确认采用该方案（选项 A）。助手完成了 Stage 0 脚本向 `tools/pr-evolution-funnel/stage0_ingest/` 的迁移并落盘了正式设计文档 [DESIGN.md](../../tools/pr-evolution-funnel/DESIGN.md)。

## 2026-12-04 · 实测 9 仓数据可行性与启动 Stage 1 特征工程

你要求先评估类搜广推算法在这 9 个仓库上是否直接可行。助手对已落盘数据运行了一次实测探针，确认纯本地运行仅需 5–10 秒、零 API 成本且正文与互引信号充足，同时识别出 4 个必须在特征工程阶段规避的真实陷阱：
1. `slime`（15.2%）与 `roll`（8.8%）的 GitHub Review 率远低于其他仓库，且 `latestReviews` 会覆盖历史 `CHANGES_REQUESTED`，需改用 `review_threads_count` 并做仓内归一化与低 Review 仓权重兜底；
2. 9 个仓库存在数千次文件 Rename（`skyrl` 1,186 次、`prime-rl` 767 次等），需从 `commits.jsonl` 构建 Rename 血缘追踪链，避免把目录搬家误判为文件死亡；
3. 不同框架对同一机制存在同义异名，需在 `domains.json` 中使用同义正则簇并用审计表查漏；
4. 本机环境未装 `PyYAML`，专题配置统一采用零依赖标准 JSON。

你确认启动编写 `funnel_config/` 与 Stage 1 特征库，并将交流过程持续记录在本页。

## 2026-12-04 · Stage 1 审计微调与 Stage 2–5 全链路跑通

完成首轮 Stage 1 特征计算后，通过逐仓 `01_feature_audit.md` 极值抽检定位出 3 处噪音源并立即做了微调：
1. 在 [noise_rules.json](funnel_config/noise_rules.json) 增加 `cosmetic_chore_title_patterns` 标记全仓刷格式/Lint/docstring 类 PR；
2. 修正 `in_degree_citations`，强制因果时间约束（引用者晚于被引用 PR）并剔除 `#1–#9` 列表假阳性；
3. 将概念匹配拆分为 `primary_concepts`（仅标题/标签/核心路径，用于精准计算首创与扩散）与 `matched_concepts`（含正文前 1,500 字，用于宽召回）。

随后编写并一次性跑通通用引擎 [stage2_recall.py](../../tools/pr-evolution-funnel/stage2_recall.py) → [stage3_rank.py](../../tools/pr-evolution-funnel/stage3_rank.py) → [stage4_rerank.py](../../tools/pr-evolution-funnel/stage4_rerank.py) → [stage5_cross_repo.py](../../tools/pr-evolution-funnel/stage5_cross_repo.py)（Stage 2–5 合计仅耗 **2.5 秒**，后续调参可秒级重跑）：
- **全局漏斗转化**：26,517 PR → 18,568 核心非噪音 → 8,077 多路召回（30.5%）→ **385 条主线精读清单（68.9:1）** + **766 条架构墓地样本**。[全局漏斗审计总表](snapshots/2026-12-04/runs/v1-baseline/comparison/05_global_funnel_audit.md)
- **盲测交叉验证**：`verl` 的自动 Top 45（压缩比 133:1）无人工干预即自动捞出了此前人工整理的几乎全部核心里程碑 PR（`#7971`、`#8395`、`#8287`、`#6974`、`#5041`、`#5401`、`#4211`、`#5051`、`#6804`、`#5031`、`#6779`、`#3984`、`#6710`、`#7181` 等）；`relax` 自动捞出了 No.1/No.3/No.7/No.11 等核心 RFC 演进主线与 RFC #71 竞标对照组。
- **跨仓扩散时滞规律**：[跨框架扩散时滞矩阵](snapshots/2026-12-04/runs/v1-baseline/comparison/05_diffusion_matrix.md) 与 [共性收敛 vs 分叉报告](snapshots/2026-12-04/runs/v1-baseline/comparison/05_convergence_vs_divergence.md) 清晰刻画了 20 个核心机制的 Originator 与吸收顺序（如增量权重同步 1st→4th 扩散仅 64 天、OPD 仅 67 天、FP8/QAT 与 LoRA RL 仅 91 天、MoE R2/R3 156 天，而 Tinker API 仍处 4/9 分叉前夜）。
- **二轮自审净化与 Git 归档**：已将上述两项小瑕疵（`sync: gitlab/main` 镜像同步、`remove copyright headers`、Ascend/NPU 专项适配）写入 [noise_rules.json](funnel_config/noise_rules.json) 并完整重跑 Stage 1–5 验证；同时在仓库根 `.gitignore` 忽略本地可重生的超大原始/中间 JSONL（保留全套通用引擎脚本、配置、`DESIGN.md`、`flow.md`、全部审计/精读 Markdown 与 `04_shortlist.jsonl` 入库推送）。

## 2026-12-04 · 专题深挖 Delta Weight Sync、跨框架复用边界与「八大核心暗礁」地图

漏斗跑通并推送（commit `694bd541`）后，你沿着漏斗产出的热点进一步追问了一组直击工程本质的问题：
1. **Delta Weight Sync 在 9 个框架里到底哪里处理过？它究竟是什么？**
   助手直接检索本地全量原始数据并核验一手 PR/RFC 正文（`slime #1806`、`verl #6974`、`nemo-rl #2444`、`relax #410` 等），确认 **8/9 框架** 已在 2026 年 5–11 月集中布局（6 仓已合入主干，2 仓 RFC/OPEN 冲刺，仅 `roll` 暂无），并拆清了其核心物理机制（RL 小学习率下 BF16 97%–99% 比特未变 → 1%–3% 无损稀疏原地覆写）。
2. **个人硬件（本地 2×3090 + 学校 1×A100）能否测试与复现？在 Relax 上具体怎么做？**
   确认完全可行：本地 2×3090 可跑通 BF16 同机训推闭环与小 MoE 异构切分；将学校 A100（训）与本地 2×3090（推，TP=2）跨公网串联，恰是验证跨机房低带宽 Delta 30× 加速的天然实验床。梳理了 Relax 上 3 模块解耦最小复现路线与三轮验收指标。
3. **为什么不同框架不能直接复用？为什么原理简单但工业落地问题如此之大？其他领域是否遇到过类似问题？**
   归纳了卡死直接复用的 4 道硬耦合墙（控制面生命周期、内部轨迹 Schema、水平 vs 垂直后端策略、康威定律业务假设），并把 Delta Weight Sync 的 5 层工程复杂度拆解为「3 类可抄老系统原型（搜广推 Monolith 稀疏同步、数据库 WAL/Raft Snapshot、视频 I/P 帧与 rsync）」+「2 类 GPU 大模型独有新坑（异构多维张量重映射、CUDA 异步流与在线热切换）」。
4. **沉淀产出**：
   - [Delta Weight Sync 跨 9 框架实证调研与复现蓝图](mechanisms/delta-weight-sync/README.md)
   - [Post-Training Infra「八大核心暗礁」研读地图](mechanisms/README.md)（除 Delta Weight Sync 外，系统梳理了 TITO、Partial Rollout + Staleness、MoE R2/R3 + TIS/TOP、Sequence Packing × CP × VLM、OPD 多教师蒸馏、FP8/NVFP4 QAT 闭环、不可变 LoRA 会话绑定与安全回收共 8 大同级别机制及适配 2×3090+A100 的学习顺序）

## 2026-12-04 · 专题目录重组：分离机器横评、定向检索留痕与推荐评测闭环

为解决“单次漏斗词表未覆盖全部热点”“每次定向检索缺少原始记录与跨次统计”以及“推荐算法调参缺少可对比基线”三个问题，双方确认并落地了以下目录重组：
1. **机制知识库收口**：将 `core-mechanisms-reading-map.md`、`delta-weight-sync-deep-dive.md`（独立建夹 `mechanisms/delta-weight-sync/`）以及外层的 `trajectory-management/` 统一迁入 [mechanisms/](mechanisms/README.md)，并同步更新了 Hugo `readingSource` 与 `00-repo-reading/README.md` 入口；`comparison/` 仅保留 Stage 0/1/5 自动生成的最新横评报表（重跑可安全覆盖）。
2. **定向检索留痕与统计（[searches/](snapshots/2026-12-04/searches/README.md)）**：确立“用户确认后落盘”规则——在 `searches/raw/` 保留原始检索命令与命中片段，在 `searches/` 下保留每次独立成稿，并在 `searches/README.md` 维护跨次汇总统计表与漏斗盲区清单；已补录本日「跨仓集体机制盘点」与「Mega Kernel / 融合算子调研」两份记录。
3. **推荐质量评测闭环（[runs/](snapshots/2026-12-04/runs/README.md)）**：建立 `v1-baseline` 快照与短板清单，将后续推荐算法改造（P1 未知热点自动发现、P2 Stage 4 真 MMR 去重、P3 Originator 与低 Review 补偿）与知识沉淀彻底解耦。
4. **单页总控查表台（已随后并入 [README.md](README.md)）**：最初曾试建 `00-DASHBOARD.md` 与 `evaluations/.../snapshots/` 备份；随后从依赖制约关系重新梳理，直接升级为下方按 `snapshots/<抓取日期>/runs/<版本号>/` 原生版本化架构。

## 2026-12-04 · 按依赖制约关系重构为最终蓝图（`snapshots/<日期>/` + 唯一 `README.md` 导航页）

从「自动产物不可静默覆盖、每份产物可按抓取日期 + 算法版本号 + 配置 + 引擎 Commit 倒推」出发，完成了最终目录蓝图重构：
1. **根目录压至 6 项**：[README.md](README.md)（唯一 Domain 导航页）、[mechanisms/](mechanisms/README.md)（横向机制精读）、[frameworks/](frameworks/README.md)（纵向单框架深读）、`funnel_config/`（工作区配置模板）、`flow.md`、[snapshots/](snapshots/README.md)（不可变抓取与推荐周期层）；移除重复的 `00-DASHBOARD.md`、顶层 `comparison/`、`evaluations/` 与 `searches/`。
2. **补齐 4 处可追溯要素**：新增跨周期总账 [snapshots/README.md](snapshots/README.md)、抓取仓库清单 [repos_manifest.json](snapshots/2026-12-04/repos_manifest.json)、含 `engine_git_commit` 与相对上版差异的 [run_meta.md](snapshots/2026-12-04/runs/v1-baseline/run_meta.md)，以及全部 49 份自动生成 Markdown 顶部的版本号/生成时间/一键回跳头。
3. **后续独立步骤预留**：`tools/pr-evolution-funnel/` 引擎脚本支持原生 `--snapshot-date` + `--run-id` 输出将在下一步单独改造，本轮未改动引擎脚本代码。

## 2026-12-06 · 把两轮 walkthrough 与 #3 TITO 分开

按用户确认执行第二批本地迁移。完整案例、两仓报告和六张 SVG 进入 [scenarios/trajectory-management](scenarios/trajectory-management/README.md)；#3 从清单进入 [TITO 独立精读](mechanisms/tito-token-continuity/README.md)。#1 与 #3 保留已读勾选，本轮回读 #3 的前缀续接，下一项新机制仍是 #14。用户选择只迁本地材料，网页 Markdown 的旧 readingSource 保留。

## 2026-12-07 · 新建 #14 自动化评估体系（3 文件轻量结构 + Harbor/Miles 双锚点）

按用户确认沿用 3 文件轻量结构，在 [mechanisms/automated-eval-and-judge/](mechanisms/automated-eval-and-judge/README.md) 落地 `#14 自动化评估体系` v1 草稿：以 Harbor `v0.25.0`（`fdba28fc`）为主锚点讲清微观单任务 Verifier 与 `ErrorPolicy` 异常硬隔离，以 Miles（`cf91d625b3`）为主锚点讲清异步旁路 `EvalDispatcher` / `EvalFleet` 权重 pin 与可归因跳过，并附 `verl`（`e5a627cf`）LLM-as-Judge 限流与 `reward=0.0` 软兜底轻量对照。状态登记为 `draft`，`#14` 保持 `☐` 未读，待审阅图稿与闭卷验收。

## 2026-12-07 · 新建 #13 实验复现与全链路 Trace / 可观测性（4 仓漏斗锚点 + v2 轻量结构）

按用户选定「方案 1（verl `#2345` + AReaL `#539/#591` + Miles `#1654`/`debug_data.py`）+ Slime `#2298`（`Sample` 内嵌 Span）」，沿用 v2 轻量结构在 [mechanisms/repro-and-observability-trace/](mechanisms/repro-and-observability-trace/README.md) 落地 `#13` v1 草稿。同时记录对 `2026-12-04-eval-repro-sandbox.md` Section 二漏斗 PR 的本地核查边界（区分本机已落地 PR、已归口 `#9`/`#20`/FT 的 PR 与未拉取/未 clone 线索）。状态登记为 `draft`，`#13` 保持 `☐` 未读，待审图、带读与闭卷验收。

---

## 2026-12-07 · 落地三维度导航架构与 30/30 概念级 PR 锚点库

依据用户确认的方案 **1.A** 与 **三维度分层架构** 完成总入口重构：

1. **维度一（`snapshots/2026-12-04/anchors/`）**：通过 [extract_concept_anchors.py](../../tools/pr-evolution-funnel/extract_concept_anchors.py) 从 `2026-12-04` 全量 `raw/*.jsonl`、`runs/v1-baseline/` 与检索主稿抽取 30 个概念级原始证据池（`anchors/raw/<concept_id>.json`），建成 **30 / 30 概念级 PR 锚点页**与总索引 [anchors/README.md](snapshots/2026-12-04/anchors/README.md)，每页按工程子方向聚类具体 PR/Issue，并附扩散基准或盲区来源及跨机制交叉点。
2. **维度二（`snapshots/2026-12-04/searches/`）**：完整保留 4 篇跨机制横向联立调研主稿（不再被单个概念入口替代）。
3. **维度三（`mechanisms/`）**与主表对齐：将 [README.md](README.md) 七张 Domain 主表从 14 列拆分为 15 列（`| 来源（底座 · 检索） | PR 锚点 | 精读 |`）；`精读` 列仅保留已建的 6 个长期专题，其余 24 行明确留 `—`；同步将 21 个 PR 锚点入口接入 [current-reading-list.md](current-reading-list.md) 与 [tests/test_post_training_reading_list.py](../../../tests/test_post_training_reading_list.py)（`#13` / `#14` 继续保持 `☐` 未读）。
