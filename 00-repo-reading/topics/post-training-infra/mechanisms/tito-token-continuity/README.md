# TITO / Token 级连续轨迹 · 阅读导航

[机制主文（草稿）](tito-token-continuity-mechanism.md) · [阅读记录](flow.md) · [两轮 walkthrough §2.2](../../scenarios/trajectory-management/trajectory-management-mechanism.md#match-second-request) · [返回机制对照](../README.md) · [Domain 01 第 4 项](../../README.md#mechanism-tito_token_continuity) · [阅读清单 #3](../../current-reading-list.md#reading-3)

**核心问题。** 多轮交互拿到工具返回 `"4"` 后，第 2 轮送进推理引擎的 `input_ids` 怎样保住第 1 轮实际使用的输入 IDs 和采样得到的输出 IDs，避免二次分词（retokenization）导致采样 `logprob` 与训练 `loss_mask` 错位？

**观察点。** 沿用同一两轮案例 `P → call → "4" → done`：追到 Adapter/Proxy 如何保存第 1 轮真实 token、第 2 轮在何处检查候选与切口并接上新后缀、歧义或摘要替换时何时回退，以及最终导出成 1 份还是 2 份带 `loss_mask` 的训练样本。

**停止位置。** 追到能指明“复用的前缀来自哪、新编后缀如何切出、回退后怎样切段及标 `loss_mask`”。上游谁把 `"4"` 喂给下一轮见 [Agent Harness 机制主文](../agent-sandbox-harness/agent-sandbox-harness-mechanism.md)，推理侧前缀缓存联动见 [#2 Prefix Cache](../../current-reading-list.md#reading-2)，下游变长打包与训推分布对齐见[阅读清单](../../current-reading-list.md)。

## 今天从哪里读？

| 带着什么问题进来 | 主入口 | 里面有什么 |
| :--- | :--- | :--- |
| **精读 TITO 原理与代码（推荐起点）** | [机制主文：第二轮模型输入怎样保住第一轮实际采样的 token？](tito-token-continuity-mechanism.md) | 开篇双半段问题（decode→encode 漂移 + 非纯追加） · §1 四道严进安检 · §2 Slime/Dressage 切后缀与取舍 · §3 回退切段与 `loss_mask` · §4 源码入口与跨框架对照 |
| **放回端到端两轮任务全程** | [两轮 walkthrough §2.2](../../scenarios/trajectory-management/trajectory-management-mechanism.md#match-second-request) · [样本导出 §2.3](../../scenarios/trajectory-management/trajectory-management-mechanism.md#trajectory-export) | 从第 1 轮 HTTP 请求、消息树/StepRecord 写入到第 2 轮续接与最终导出 `Sample` 的完整泳道 |

## 已核对的固定版本证据

| 固定版本报告 | 源码版本 | 这一版怎么保住连续 token |
| :--- | :--- | :--- |
| [Slime 固定版本报告](../../scenarios/trajectory-management/reports/slime.md) | [18868a79b0b0](https://github.com/THUDM/slime/tree/18868a79b0b083a093798a94ed0f8cb4f71b9c14) | `_session_prompt_ids` 先算完整 `rendered`，再按历史/歧义/`anchor` 切口逐关验证后拼接 `turn.prompt_ids + turn.output_ids + rendered[end + 1:]`；全不通过则回退 `rendered`。 |
| [Dressage 固定版本报告](../../scenarios/trajectory-management/reports/dressage.md) | [3e3142fe8ea0](https://github.com/Accio-Lab/Dressage/tree/3e3142fe8ea07e4504c3b20a936a4c201a3de44c) | `_select_route` 命中历史 `base_step` 后，`_tokenize_rendered_suffix` 用模板文本做差并检查 `startswith`、只编码新增后缀；失败抛异常并标记新分段边界。 |

> 本专题遵循「横向机制 4 步轻量 Workflow」：直接用 Slime + Dressage 两个已核对的固定版本作为双锚点讲清机制，暂不另建 `implementations/` 与九仓 `reports/`。其余框架演进仅在主文第 4 节列出 PR 线索索引；本轮尚未记录个人闭卷验收。
