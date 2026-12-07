# 目录层级规范：三维度分工、内部生长与升格双门槛

跨仓研究很容易犯两个相反的错误：要么在顶层把子方向拆得碎片化（坐标爆炸），要么在单个主题下过早建齐 N 个仓库的厚文件夹（陷入百科全书陷阱）。用本规范的四层结构与三阶门槛控制复杂度。

---

## 一、三维度职责与四层目录树

以 `00-repo-reading/topics/post-training-infra/` 为基准样板：

```text
L1 · 稳定机制坐标（外层严格 1:1）
README.md（Domain 表中的每行 concept_id）  <── 1:1 ──>  funnel_config/domains.json
  │
  ├── 1:1 ──> L2-A · 维度一：周期 PR 锚点（高全貌、按工程子方向聚类）
  │           snapshots/<YYYY-MM-DD>/anchors/<concept_id>.md
  │
  ├── N:M ──> L2-B · 维度二：跨机制联立调研（横向组合主题）
  │           snapshots/<YYYY-MM-DD>/searches/<survey>.md
  │
  └── 1:1（按需建夹）──> L2-C · 维度三：长期源码精读（1 机制 ID = 1 Folder）
              mechanisms/<slug>/
              ├── README.md                  ← 专题导航（登记在 domains.json 的 reading_topic）
              ├── <slug>-mechanism.md        ← 核心心智模型与主线交接
              ├── implementations/           ← 【L3 · 内部子方向拆页层】按设计问题按需生长
              ├── reports/                   ← 【L4 · 单仓固定 commit 证据层】按需补建
              └── flow.md                    ← 本专题交流、修订、纠错与闭卷验收记录
```

### 关键松耦合规则

1. **维度一负责“全且散的 PR 分布”，维度三负责“聚焦的源码心智模型”**。不能因为 `anchors/<concept_id>.md` 有 4 个子方向、7 个框架，就强迫 `mechanisms/<slug>/` 一开场铺出 4 个子文件或 7 份逐仓报告。
2. **外层 `mechanisms/` 文件夹始终与 `domains.json` 的机制 ID 保持 `1:1`**（单测校验 `registered_topics == topics_on_disk`）。任何内部子方向深化，默认留在 L3 `implementations/`。

---

## 二、三阶生长决策表（何时保持轻量 vs 拆页 vs 升格）

| 阶段 | 目录形态 | 可观测触发条件 | 参考样板 / 反例 |
| :---: | :--- | :--- | :--- |
| **一阶<br>默认启动** | **3 文件轻量目录**<br>`README.md`<br>`<slug>-mechanism.md`<br>`flow.md` | 一切新立项机制的默认起点：用 1–2 个互补固定 commit 仓把主战场子方向讲透，次要细节进 `<details>` | `tito-token-continuity/`<br>`automated-eval-and-judge/`<br>`repro-and-observability-trace/` |
| **二阶<br>内部生长** | 在**同一目录内**新增：<br>• `implementations/<设计问题>.md`<br>• `reports/<repo>.md` | 满足**任一条件**时才拆：<br>1. 多个子方向出现多仓设计取舍分叉，单篇主文已装不下；<br>2. 对单仓做了完整固定 commit 源码采证，调用链过长且被多个子页引用 | **正例**：<br>`agent-sandbox-harness/`（拆 3 篇 `implementations/` + `reports/`）<br>`transfer-queue/`（拆 4 篇 `implementations/` + `reports/`） |
| **三阶<br>升格拆行** | 在 `domains.json`、`README.md`、`anchors/` 与 `mechanisms/` 新建独立顶级条目 | **必须同时满足两项硬条件**：<br>1. **独立故障模型与工程不变量**：拥有独立的“输入 → 处理 → 输出”契约与停止位置，不再只是同一状态机的一段或一个入口；<br>2. **合并导致跨仓覆盖失真**：各仓仅实现 A 或 B 导致总表 `✅/🚧/—` 与扩散时滞无法如实反映 | **已验证正例**：<br>• `agent_sandbox_harness`（执行交接） vs `sandbox_orchestration_governance`（限流/健康监控/K8s 剥离）<br>• `partial_rollout_abort`（主动暂停续跑） vs `inflight_rollout_recovery`（意外崩溃恢复）<br>**不应升格反例**：<br>Eval CLI（入口封装）、`ContextVar` vs `OTel`（目前先放同一机制内部观察） |

### 命名与边界提醒

- **L3 拆页按“设计问题”命名，不按机械编号命名**：例如 `implementations/async-eval-topologies.md`、`implementations/verifier-vs-llm-judge-isolation.md`，而非 `sub-direction-1.md`。
- **L4 单仓 `reports/` 只记录本机可核实的固定 commit**：严禁为本机未 clone 或只看过 PR 标题的仓库预建空白 `reports/<repo>.md`；且 `README.md` 中的 `reports/` 索引须与磁盘文件严格一致。
- **跨机制串联放进 `scenarios/`**：如果要沿着一条完整任务把多个机制串联起来（如 `Harness → TITO → 评估 → Trace 排障`），放到专题级 `scenarios/<scene>/`，不新造顶层机制 ID。
- **真的要执行三阶升格时的 5 步同步**：① 决策写入顶层 `flow.md` → ② 在 `domains.json` 新增 `concept_id` 并在 `README.md` 加行 → ③ 在 `anchors/` 新建独立 `<new_id>.md` → ④ 同步 `mechanisms/README.md` 与 `current-reading-list.md` → ⑤ 只有开始精读该新机制时才建对应 `mechanisms/<new-slug>/` 并跑通过仓库校验单测。
