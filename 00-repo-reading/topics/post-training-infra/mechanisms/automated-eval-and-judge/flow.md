# 自动化评估体系 · 阅读交流记录

[专题导航](README.md) · [机制主文](automated-eval-and-judge-mechanism.md) · [上层决策日志](../../flow.md)

## 2026-12-07 · 确定 3 文件轻量结构与「Harbor + Miles（附 verl 对照）」双锚点，生成 v1 草稿

**用户**

> 好的，那么按照当前的 token in、token out 和外部 agent harness 的杀向，那我们现在应该看的是自动化评估体系、实验线完整的 trace 可可观测性以及杀向编排，对吗？
> 好的，那么按照之前的 agent sandbox harness 和 token in token out 的方式，当前应该如何在 mechanism 当中具体查看这个自动化评估，到底应该如何构建？
> 重点看一下 agent、sandbox、harnessed 文件夹下的文件数，以及 token in、token out 的文件数，还有当时应该有的针对的 flow。应该有讨论类似 mechanism 的构建顺序。
> 好的，那么按照这里的对应结构来展开这里的 automatic evaluation and judge。呃，毛点使用的是，你推荐哪一个呢？因为我们其实已经看过 SLIME 和 HARBOR，但没有看过一步旁路的 miles。国内使用 verl 的方案会比较多。那还是看这里的 B 呢，还是 A？但是 HARBOR 目前似乎变成了主流的方式。
> 按照这里的推荐方式，我选择 1。

**助手对齐与范围确认**

- 对照 `agent-sandbox-harness/`（17 文件）与 `tito-token-continuity/`（3 文件）及两份 `flow.md` 的复盘结论，确立沿用 **3 文件轻量结构 + 4 步顺序**构建 `#14 自动化评估体系`（不先建 `implementations/` 与 9 仓 `reports/`）。
- 按用户最终选定的 **方案 1**：以 **Harbor `v0.25.0`（`fdba28fc411e47e8765420a1a063b4918fce3def`）** 作为微观单任务 Verifier / 异常硬隔离主锚点，以 **Miles（`cf91d625b3074f480b31ddcfd6604298407899f3`）** 作为宏观训练期异步旁路 `EvalDispatcher` / `EvalFleet` 主锚点，并附 **verl（`e5a627cf55c94d85406556854c2c1a22db4ff5e7`）** `RewardLoopWorker` + `RateLimitedRewardManager` 作为 LLM-as-Judge 轻量对照。

**本轮产出**

- 新建 [README.md](README.md)：定义核心问题、观察点、停止位置与双锚点固定版本入口表。
- 新建 [automated-eval-and-judge-mechanism.md](automated-eval-and-judge-mechanism.md)（v1 草稿）：
  - §0 · 开篇双图（图一：确定性 Verifier vs 启发式 LLM-as-Judge 的输入输出；图二：合法失败 / 预算耗尽 / 评分器异常 / 基建故障四路分流）；
  - §1 · Harbor `SingleStepTrial` 到 `Verifier.verify()` 与 `ErrorPolicy` / `TrialResult.reward_valid` 的硬隔离机制（图三 + 决策表）；
  - §2 · `verl` `RateLimitedRewardManager` 三层限流与 `reward = 0.0` 软兜底工程坑对照（含 Miles `none_reward_ratio` 防呆旁注）；
  - §3 · Miles `EvalDispatcher` + `InferenceControllerEvalFleet` 双轨时序（图四）、3 种部署形态、Pin 回读纪律与 7 种 `EvalSkip` 归因 / `--ci-test` 门禁；
  - §4 · 3 条极短源码入口树、串联 `#1 → #14 → #13 / #5` 上下游交接及跨仓 PR 线索。
- 登记更新 `domains.json`、`README.md`、`mechanisms/README.md`、`current-reading-list.md` 与上层 `flow.md`。
- 当前状态：`draft`（v1 草稿完成，待用户审阅图稿并展开交互带读与闭卷故障验收；`#14` 保持 `☐` 未读）。

## 2026-12-07 · 按「先双小图 + 主干瘦身 + 细节折叠」重构主文为 v2

**用户反馈与方向对齐**

- 用户提出改进意见与示例结构：保留同篇双主线（Harbor 单题评分 + Miles 异步批次），但原 v1 一上来过于细碎；应先用两张最小图交代“一道题怎样得有效分”和“`v10 → v12` 分数记到哪版”，把详细的函数调用树与重表收进折叠区按需打开，章末用“白板错觉 vs 生产现实”三行表收束。

**本轮重构（v2）**

- 重写 [automated-eval-and-judge-mechanism.md](automated-eval-and-judge-mechanism.md)：
  - **§0 开篇双图**：改为“补丁 → 4 路分流（含沙箱故障跳评重试、有效 1/0 与无效分）”和“`v10` 前台导快照 → 校验引擎版本 → `v12` 返回记回 `v10`”时间轴，点破评测滞后（观测延迟）与 `#6 Staleness`（样本漂移）的区别；
  - **§1 Harbor**：主干只留 4 路简图与紧贴图下的 6 行 `TrialResult.reward_valid` 源码，把 `SHARED/SEPARATE`、`Verifier.verify()` 5 步及完整 `ErrorPolicy` 表格收进 `<details>`；
  - **§2 verl 对照**：主干直接并排展示真实 `0.0` vs 超时兜底 `0.0` 返回字典与 3 行硬隔离/软打标对照表，`RewardLoopWorker` 路由与 RPM/TPM 三层限流收进 `<details>`；
  - **§3 Miles 异步旁路**：主干保留精简双轨泳道图（标清前台导出短等与后台并行）及 3 条核心纪律，3 种部署形态、7 种 `EvalSkip` 归因与 `_retire` GC 收进 `<details>`；
  - **§4 收束与入口**：新增 3 行“白板错觉 vs 生产现实”对照表与上下游交接表，将 3 棵带行号函数调用树与跨仓 PR 线索收进 `<details>`。
- 同步更新 [README.md](README.md) 主入口标题与节次简介；状态仍保持 `draft`（未做闭卷验收）。

## 2026-12-07 · 按 `repo-reading-mechanism-study` 审计修复（补齐锚点回链与显式留白）

- 对照新建立的 [repo-reading-mechanism-study](../../../../../.agents/skills/repo-reading-mechanism-study/SKILL.md) 7 项量表与维度一 [PR 锚点页](../../snapshots/2026-12-04/anchors/automated_eval_and_judge.md)，补齐三处合规修正：
  1. 在 [README.md](README.md) 与 [automated-eval-and-judge-mechanism.md](automated-eval-and-judge-mechanism.md) 顶部和检索条目补充维度一 PR 锚点页直接回链；
  2. 在 [README.md](README.md) 显式声明“主战场（单题 Verifier/Judge 异常隔离 + 异步旁路 EvalFleet）”与“外围显式留白（统一 Eval CLI / Step-Wise / Eval-Only）”三层分诊边界；
  3. 修正主文 `L51` 错误处理注释表述，并将末尾折叠区跨仓 PR 线索按锚点页 3 个工程子方向重新归类（不再把 Eval CLI 混入全异步旁路条目），补齐未核查/未 clone 框架边界说明。
- 状态仍保持 `draft` 与清单 `☐` 未读，待进入 `§0` 审图与闭卷验收。

## 2026-12-07 · 对齐 H05 风格重构主文为 v3（§1–§3 函数调用树 / 真实函数泳道图 + §4 去重收束）

**用户反馈与设计定稿**

- 对比既有 [Harbor H05](../../../../repositories/harbor/topics/01-trial-sandbox-backend/steps/step-005-trial-job-result/README.md) 阅读体验后，确认调整方案：**§0 保留跨框架概念双图**；**§1（Harbor）** 按用户要求保留原 v2 图三与 `reward_valid` 结构；**§2（verl）** 改为带真实函数名的限流调用树（直出真/假 `0.0` 返回）；**§3（Miles）** 升级为 H05 同款带真实函数名与注释列的 3 列横向泳道图；**§4** 删除与正文重复的三棵函数树，改为 7 行源码文件与行号速查表。

**本轮更新（v3）**

- 重写 [automated-eval-and-judge-mechanism.md](automated-eval-and-judge-mechanism.md)（全部函数名经本地 `harbor@fdba28fc`、`verl@e5a627cf`、`miles@cf91d625b3` 核验）；
- 同步更新 [README.md](README.md) 入口简介；状态仍保持 `draft`，待完成闭卷验收。
