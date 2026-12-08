# 自动化评估体系（Eval / Verifier / Judge）· 阅读导航

[机制主文（草稿）](automated-eval-and-judge-mechanism.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/automated_eval_and_judge.md) · [阅读记录](flow.md) · [评估/复现/沙箱检索主稿](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) · [返回机制对照](../README.md) · [Domain 07 第 3 项](../../README.md#mechanism-automated_eval_and_judge) · [阅读清单 #14](../../current-reading-list.md#reading-14)

**核心问题。** 一次 Agent 任务结束后，评估系统怎样接手产物并计算得分（`Verifier` / `Judge`），如何把“模型真没做好（合法 0 分）”与“工具/沙箱/评分器自身出错（无效分数）”硬隔离，以及在持续 RL 训练中怎样用异步旁路 `EvalFleet` 跑定期评测而不阻塞主训练循环？

**观察点。** 紧接 `#1 Agent Harness` 与 `#3 TITO` 的工具任务：追到 `Verifier.verify()` 上传测试并解析 `reward.json` / `reward.txt` 的边界、`ErrorPolicy` 与 `TrialResult.reward_valid` 如何按异常归因、`verl` LLM-as-Judge 限流与超时兜底的差异，以及 `Miles` 的 `EvalDispatcher` 与 `InferenceControllerEvalFleet` 如何通过快照队列、版本 pin 回读和 `EvalSkip` 实现可归因的非阻塞评测。

**停止位置。** 追到能区分“合法低分 / 预算耗尽 0 分 / 评分器异常 / 基建故障”、说清 `EvalFleet` 权重锁定与 `eval/skipped_{reason}` 归因机制。上游执行结果交付见 [Agent Harness 专题](../agent-sandbox-harness/README.md)，低分反查与确定性重放见 [#13 实验复现与全链路 Trace](../../current-reading-list.md#reading-13)，容器创建限流与基建排障见 [#5 沙箱编排与排障](../../current-reading-list.md#reading-5)。

## 今天从哪里读？

| 带着什么问题进来 | 主入口 | 里面有什么 |
| :--- | :--- | :--- |
| **精读评估契约、异常隔离与异步 Eval 编排（推荐起点）** | [机制主文：一道题怎样评分，一批分数属于哪版模型？](automated-eval-and-judge-mechanism.md) | §0 开篇三图（单题 4 路分流 + `v10 → v12` 时间轴 + 生成 / 打分 / 管控三框架对照） · §1 Harbor `reward_valid` · §2 `verl` 限流调用树与真/假 `0.0` · §3 Miles 正常路径泳道图（步骤 ①–⑥）+ 训练 / 评测路径对照 + 失败出口表 · §4 代码核对清单与源码行号速查 |
| **以后拿日志或 PR 做代码级对照（供 agent 查找）** | [主文 §4 代码核对清单](automated-eval-and-judge-mechanism.md#code-check) | 五条白板错觉各自要记住的一句话，以及遇到时去哪个函数、字段、日志项查 |
| **先扫九仓 PR 聚类与检索线索** | [PR 锚点页（3 方向聚类）](../../snapshots/2026-12-04/anchors/automated_eval_and_judge.md) · [2026-12-04 检索主稿](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) | 来自 `runs/v1-baseline` 的跨仓 PR 聚类（异步旁路 EvalFleet、评分协议 Verifier/Judge、统一 Eval CLI / Eval-Only） |

## 已核对的固定版本证据

| 锚点仓库 | 源码版本 | 角色定位 | 本篇核对的核心契约与实现 |
| :--- | :--- | :--- | :--- |
| **Harbor** | `v0.25.0` · [fdba28fc](https://github.com/harbor-framework/harbor/tree/fdba28fc411e47e8765420a1a063b4918fce3def) | 单任务微观评分主锚点 | `SingleStepTrial` 依 `SHARED`/`SEPARATE` 模式衔接 `Verifier.verify()`；清旧分、验数值有限性；`ErrorPolicy` + `TrialResult.reward_valid` 将 8 类异常与有效评分硬隔离。 |
| **Miles** | [cf91d625b3](https://github.com/radixark/miles/tree/cf91d625b3074f480b31ddcfd6604298407899f3) | 训练期异步旁路 Eval 主锚点 | `EvalDispatcher` 控在途快照数与超时跳过；`InferenceControllerEvalFleet._pin_fleet` 并发加载并回读校验 `weight_version` + router 探针；7 种 `EvalSkip` 归因并支持 `--ci-test` 门禁。 |
| **verl** | [e5a627cf](https://github.com/verl-project/verl/tree/e5a627cf55c94d85406556854c2c1a22db4ff5e7) | LLM-as-Judge 轻量对照 | `RewardLoopWorker` 统一规则 / `DisRM` / `GenRM`；`RateLimitedRewardManager` 串联 RPM/TPM 令牌桶、信号量与超时；展示“异常兜底 `reward=0.0` + `extra_info`”与 Harbor 硬隔离的差别。 |

> **分诊与轻量边界**：本专题遵循「横向机制 4 步轻量 Workflow」，以 **子方向 2（单题 Verifier / Judge 异常隔离）+ 子方向 1（全异步旁路 EvalFleet）** 为双核主战场，先用 `Harbor + Miles` 双主锚点并附 `verl` 轻量对照建 3 文件草稿，暂不另建 `implementations/` 与九仓 `reports/`。**子方向 3（统一 Eval CLI、Step-Wise Eval 与 `--num-rollout 0` 独立 Eval-Only 模式）**属外围启动入口，本轮**显式留白**（跨仓 PR 线索详见 [PR 锚点页](../../snapshots/2026-12-04/anchors/automated_eval_and_judge.md) 与主文末尾折叠区）。文档状态仍为 `draft`；用户已于 2026-12-08 通过闭卷验收（第 1、2 题；第 3 题按本专题范围略去，作答记录见 [flow.md](flow.md)），阅读清单 #14 已勾为已读。
