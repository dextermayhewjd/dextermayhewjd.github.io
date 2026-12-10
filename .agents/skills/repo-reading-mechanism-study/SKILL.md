---
name: repo-reading-mechanism-study
description: Use when starting, planning, restructuring, or auditing a cross-repository mechanism study from PR anchors or surveys, deciding how to prioritize multiple engineering sub-directions, or judging whether to split files or promote a sub-direction into a new top-level mechanism. Not for single-repo function-level scope or function memory cards.
---

# 跨仓机制精读：分诊、轻启动与目录演进

跨仓库横向机制精读的通用方法（以 `00-repo-reading/topics/post-training-infra/` 的三维度结构为参考样板，可复用于其他跨仓专题）。

## 核心原则与职责边界

先立机制要解决的**根本问题与硬不变量**，再对多仓聚类出的工程子方向分层分诊，用**3 文件轻量目录 + 1–2 个互补主锚点仓**起步精读，待确认掌握或真正信息过载后再决定是否拆页、扩仓或升格。

- **本 skill 负责**：跨仓机制立项、工程子方向三层分诊、轻量 4 步精读流、目录生长/升格判定与草稿质量审计。
- **交接边界**：一旦需要钻进**单个仓库的某个长函数**建立调用骨架、函数记忆卡或 `05-task-flow.md`，交给 [repo-reading-scope](../repo-reading-scope/SKILL.md)、[repo-reading-short-term-memory](../repo-reading-short-term-memory/SKILL.md) 与 [repo-reading-task-flow](../repo-reading-task-flow/SKILL.md)。

## 按用途读取 Reference

| 要解决什么问题 | 先读哪份 Reference | 里面有什么 |
| :--- | :--- | :--- |
| **给多个工程子方向定优先级与深浅** | [sub-direction-triage.md](references/sub-direction-triage.md) | 三层分诊判据（地基 / 主战场 / 外溢与试错）、多核机制处理与 `TITO` 完整实操样例 |
| **判断建多少文件、何时拆页或升格新机制** | [folder-hierarchy-and-split-criteria.md](references/folder-hierarchy-and-split-criteria.md) | 三维度职责与四层目录树、`implementations/` / `reports/` 触发门槛、升格双条件与 `scenarios/` 边界 |
| **落地草稿、带读、审计既有专题与闭卷验收** | [lightweight-4-step-workflow.md](references/lightweight-4-step-workflow.md) | 4 步轻量推进流、主文正反范式、7 项合规审计量表与三态（`draft`/`published`/`☑ 已读`）解耦 |
| **设计/重构机制主文的图示与概念/源码分层** | [diagram-and-layering-patterns.md](references/diagram-and-layering-patterns.md) | 机制与源码双层分离边界、4 类高可读 ASCII 原理图样板（锚定 `#12` / `#13`）与终端防折行/先审后改红线 |

## 立项与分诊输出契约（进入任一机制前）

进入一个新机制时（无论用户是否说“时间充裕”或“尽量全面系统”），**不要预先铺设多仓报告或逐节完整蓝图**；先向用户输出以下严格按序的 **4 块短提案**，确认后再建文件与展开源码：

1. **本质与硬不变量（3–4 行内）**
   - 1 句话说清该机制在解什么根本问题，紧跟 2–3 条不可破坏的工程不变量；先立问题，不先罗列 PR 编号。
2. **工程子方向三层分诊表**
   - 读取对应 `anchors/<concept_id>.md`（或跨仓检索底稿）的全部工程子方向，逐项归类到：
     - **地基 / 默认层**：前提简写（仅作入口或边界背景，不深挖引擎内部）；
     - **核心主战场**：本轮主攻（直接决定正确性、性能或高发生产故障）；
     - **外溢前沿 / 历史试错层**：显式留白（只保留概念边界与 PR 索引，不挤占 v1 主干）。
3. **轻锚点与启动形态**
   - 目录形态默认只建 **3 文件轻量目录**（`README.md`、`*-mechanism.md`、`flow.md`），不预建 `reports/` 与 `implementations/`。
   - 默认只选 **1–2 个本机可核实固定 commit 且设计路线互补的主锚点仓**（仅在用户明确指定更多仓位时扩展）。
4. **范围确认**
   - 明确向用户确认：**本轮只攻哪 1–2 个主战场子方向 + 选哪 1–2 个主锚点仓**，拿到确认再落盘。

## 机制主文与导航的刚性检查清单（创建与审计共用）

落盘草稿（`*-mechanism.md`、`README.md`）以及审计既有机制专题时，逐条核对以下 4 项（细化评分见 [lightweight-4-step-workflow.md](references/lightweight-4-step-workflow.md)）：

| 检查项 | 必须满足的可观测标准 |
| :--- | :--- |
| **1. 三维度导航齐全** | 若存在维度一 `anchors/<concept_id>.md`，专题 `README.md` 与 `*-mechanism.md` 顶部须直接链回该 PR 锚点页；全量跨仓 PR 列表交给维度一，主文折叠区只留“本机核查边界与待查线索”。 |
| **2. 显式分诊留白** | PR 锚点页中本轮未展开的子方向，必须在 `README.md` 或 `*-mechanism.md` 边界处显式写明归类与留白去向，避免读者误以为遗漏或以为该方向不存在。 |
| **3. 先图与交接、后折叠细节** | `§0` 用同一个贯穿微案例 + 1–2 张核心小图立因果；主干只留决定行为的极短关键代码（~5–15 行）与对照表；长异常枚举表、完整调用树、次要补丁与未深挖线索放进 `<details>`。 |
| **4. 证据边界与三态解耦** | 末尾显式区分“本机固定 commit 静态源码核实”与“未 clone/未拉取/未上机 PR 线索”；新落盘或修订中专题在 `domains.json` 保持 `draft`，在 `current-reading-list.md` 保持 `☐` 未读，直到闭卷验收并由用户确认。 |

## 目录层级与生长 / 升格速查判定

顶层目录严格遵守 **`1 概念 ID = 1 mechanisms/<slug>/`**（外层 `1:1`），工程子方向默认向目录内部按需生长（详查 [folder-hierarchy-and-split-criteria.md](references/folder-hierarchy-and-split-criteria.md)）：

| 触发条件（可观测信号） | 正确动作 | 禁止动作 |
| :--- | :--- | :--- |
| 刚起步、核心交接可在 1 篇主文讲清 | 维持 **3 文件轻量目录**（`README.md` + `*-mechanism.md` + `flow.md`） | 预先建齐 9 仓 `reports/` 或按锚点子方向建空目录 |
| 出现跨仓设计取舍分叉且主文表格/折叠区装不下 | 在**同一目录内**新建 `implementations/<设计问题>.md` | 直接升格成新的顶层 `mechanisms/` 目录 |
| 已对多仓做完整固定 commit 源码采证且调用清单过长 | 在**同一目录内**按需新建已核实仓库的 `reports/<repo>.md` | 为未 clone 或只读过 PR 标题的仓库建报告占位文件 |
| 某个子方向同时具备**独立故障模型/不变量**且**合并导致跨仓覆盖矩阵失真** | 提议**升格**：更新 `domains.json`、总表、`anchors/` 与新顶层 `mechanisms/` | 仅因“内容多”或“重要”就拆分顶层概念行 |

## 常见合理化反驳表

| 常见合理化借口 | 硬约束与事实 |
| :--- | :--- |
| “用户说时间充裕、尽量全面系统，所以我一次把 4 个子方向和 7 仓报告/5 节大纲都规划进 v1。” | 充裕时间应投入**图稿打磨、固定 commit 源码核对、最小验证与闭卷排障验收**，而非前期铺摊子；v1 仍只建 3 文件 + 1–2 个主锚点仓。 |
| “PR 锚点页列了 3–4 个工程子方向，主文漏掉任何一条就不完整。” | 维度一 `anchors/` 已承担全貌与 PR 索引，维度三 `mechanisms/` 只攻主战场与硬不变量；地基与外溢子方向在导航或边界处**显式留白**即可。 |
| “这个子方向独立成块，直接在 `mechanisms/` 下再开一个顶层文件夹更清楚。” | 外层 `mechanisms/` 必须与 `domains.json` 概念行保持 `1:1`；子方向先内生为 `implementations/<设计问题>.md`，只有同时满足**双升格条件**才可向用户提议拆分概念 ID。 |
| “第一版机制主文已经核对过源码并写得很细，可以把清单标成 `☑ 已读` 或 `published`。” | 文档可读不代表用户闭卷掌握；`draft` / `published` 管文档定型，`☐` / `☑ 已读` 只记录个人理解并须经闭卷检验与用户确认。 |
