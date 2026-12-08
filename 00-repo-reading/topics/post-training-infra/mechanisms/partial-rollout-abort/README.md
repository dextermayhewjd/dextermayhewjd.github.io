# 长尾中断续跑（Partial Rollout / APRIL / Abort）· 阅读导航

[机制主文（草稿）](partial-rollout-abort-mechanism.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/partial_rollout_abort.md) · [阅读记录](flow.md) · [跨框架检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [L1 白板卡](../../primers/d02-2-partial-rollout-abort.md) · [局部记录：任务领取与重试](../transfer-queue/implementations/task-leases-and-retry.md) · [返回机制对照](../README.md) · [Domain 02 第 2 项](../../README.md#mechanism-partial_rollout_abort) · [阅读清单 #7](../../current-reading-list.md#reading-7)

**核心问题。** 一批多轮任务里总有少数超长尾，死等它们跑完会让集群在切步或换权重窗口空转，直接砍掉重来又白费已算出的 token 甚至触发重复工具副作用。调度器**主动暂停或中止**在途慢任务时，保存的究竟是 token 前缀、存活沙箱上下文还是原始 prompt？切到新权重继续生成后，剩余预算、MoE 专家路由和跨版本梯度怎样对齐才不训坏模型？

**三条硬不变量。**

1. **续跑载体必须与沙箱存活态自洽**：外部沙箱会话仍存活时，在代理/客户端环内**不断连原地续写 token 前缀**以保住工具现场；一旦多轮会话已随取消关闭，严禁拿半截分段裸续，必须将该分支退回原始输入重跑（仅保留同组已完结 sibling）。
2. **剩余生成预算必须按累计产出显式封顶**：续跑把 `prompt + 已采前缀` 重新送入引擎时，须按 `original_budget - generated_so_far` 扣减上限，绝不能落回服务端按 `len(input_ids)` 扣减 prompt 预算的默认公式而超发慢尾 token。
3. **跨版本拼接序列的梯度与路由必须逐段对齐**：同一序列拼入 `v7` 前缀与 `v8` 后缀后，要么对旧版前缀置 `loss_mask = 0` 仅训新版后缀，要么逐位置保留当时策略的采样 `logprob` 做重要性校正；开启 MoE R3 时只追加新生成 token 的专家路由行，严禁新权重 prefill 覆盖历史路由。

**观察点。** 紧接 [#4 Server Mode](../server-mode-rollout/README.md) 的同一道修代码任务 `task-42`（在策略 `v7` 下已完成第 1 轮工具调用并改写了沙箱内的 `solution.py`，正处于第 2 轮长生成的 `600 / 2048` token 处迎来 `v7 → v8` 主动暂停）：先看 `Slime` 怎样按沙箱存活与否分流“代理环内原地续写 / 平铺样本回流队列 / 已关会话回退原输入”；再看 `verl` 怎样配合 `pause_generation` 闸门在 `FullyAsyncLLMServerClient` 锁死剩余预算（`#7207`）并切取增量 R3 路由；最后对照跨版本入训时“置零旧段 `loss_mask`”与“全段保留 `rollout_log_probs`”两条路线的取舍。

**停止位置。** 追到能说清 `task-42` 第 1 轮已改写的 `solution.py` 为什么不会在续跑时被重跑覆盖、漏钉 `original_max_tokens` 为何会吞掉未用完的 prompt 预算，以及 `v7 + v8` 混合序列在训练端怎样处理 `loss_mask`、`logprob` 与 `routed_experts`。队列层的租约发放与归还见既有局部记录 [任务领取与重试](../transfer-queue/implementations/task-leases-and-retry.md)，Worker 或 Pod **意外崩溃**后的落盘回滚与前缀恢复交接给镜像篇 [#17 In-Flight Rollout Checkpoint](../../current-reading-list.md#reading-17)。

## 今天从哪里读？

| 带着什么问题进来 | 主入口 | 里面有什么 |
| :--- | :--- | :--- |
| **精读主动中断载体分流、剩余预算封顶与跨版训练对齐（推荐起点）** | [机制主文：主动暂停慢任务时保存什么，跨版本续写怎样接回训练？](partial-rollout-abort-mechanism.md) | §0 开篇三图（沙箱存活三路分流 + `v7/v8` 拼接对齐尺 + 框架三层分工表） · §1 Slime 不断沙箱原地续写 vs 批级回流/回退（步骤 ①–⑥ + 出口表） · §2 `verl` `pause_generation` 闸门、`#7207` 预算封顶与 R3 切片（附 SkyRL 共卡冻结轻注） · §3 跨版梯度两种入训路线对照 |
| **以后拿日志或 PR 做代码级对照（供 agent 查找）** | [主文 §4 代码核对清单](partial-rollout-abort-mechanism.md#code-check) | 四条白板错觉（含 `AReaL #1721` 标题伪友辨析）各自要记住的一句话及源码核查坐标 |
| **先扫九仓 PR 聚类与扩散时滞** | [PR 锚点页（4 方向聚类）](../../snapshots/2026-12-04/anchors/partial_rollout_abort.md) · [2026-12-04 跨仓盘点](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | `7/9` 仓合入脉络：引擎暂停协调、跨步续跑队列与预算、跨版本 Loss Mask / R3 一致性、历史架构试错 |

## 已核对的固定版本证据

| 锚点仓库 | 源码版本 | 角色定位 | 本篇核对的核心实现 |
| :--- | :--- | :--- | :--- |
| **Slime** | [8ec3d9edd9](https://github.com/THUDM/slime/tree/8ec3d9edd9d19ac08e989770dad502f9e3d4db89) | 多载体续跑分流 + 旧段 Mask 置零主锚点 | `call_sglang_generate` 在单轮代理环内吸收 `finish == "abort"` 不断沙箱原地续写；`sglang_rollout.abort` 回收 `ABORTED` 半成品回流 `data_source`；`prepare_retry_group` 将已关会话分支退回 `original` 输入；`mask_offpolicy_in_partial_rollout` 置零旧段 `loss_mask` |
| **verl** | [4f35088dd0](https://github.com/verl-project/verl/tree/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e) | 客户端透明拼前缀 + 预算/R3/IS 入训主锚点 | `vLLMHttpServer.abort_all_requests` 调 `pause_generation(mode="abort", clear_cache=...)` 并关准入闸门；`FullyAsyncLLMServerClient.generate` 钉死 `original_max_tokens` 防超发（`#7207`）、切 `routed_experts[-len(output.token_ids):]`（`#6029/#6046/#7158`）并记录 `min/max_global_steps` |
| **SkyRL / AReaL** | [0c1a0f02cd](https://github.com/skyrl-project/SkyRL/tree/0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95) · [112f6643fc](https://github.com/areal-project/AReaL/tree/112f6643fcbcaabea0af3c28983488f277a758a8) | 共卡冻结与标题伪友轻量对照 | SkyRL `PartialRolloutRayPPOTrainer` 在训推共卡下 `sleep_with_frozen_requests(offload_kv=...)` 并强制断言 rollout-logprob 损失；核实 `AReaL #1721` 实为残缺 GRPO 组过滤入训而非跨步前缀续跑 |

> **分诊与轻量边界**：本专题遵循「横向机制 4 步轻量 Workflow」，以 **PR 锚点页子方向 2（跨步续跑载体、沙箱边界与剩余预算）+ 子方向 3（跨版本 Loss Mask / Logprob / MoE R3 训练一致性）** 为双核主战场，用 `Slime + verl` 双主锚点建立 3 文件草稿，不预建 `implementations/` 与九仓 `reports/`。其余方向显式留白如下：
>
> - **子方向 1（引擎侧暂停 / 中止与权重切换协调）**：作为入口地基前提简写（只区分 `abort` 清 KV 重 prefill 与 `in_place` 驻留/卸载 KV 的外部契约），不展开 SGLang/vLLM 引擎内部调度器与 PD 连接容错补丁；批级陈旧度淘汰窗口交接 [#6 全异步解耦与 Staleness 控流](../../current-reading-list.md#reading-6)。
> - **子方向 3 中的未合入分支**：`verl #8701 [OPEN]`、`miles #4736/#4972 [OPEN]` 仅留主文末尾折叠线索区跟踪，不写入已确认主干结论。
> - **子方向 4（典型架构试错与未合入方案）**：`slime #1781 [OPEN]`、`verl #4349 [OPEN]`、`nemo-rl #3506–#3508 [CLOSED]` 显式留白至 [PR 锚点页](../../snapshots/2026-12-04/anchors/partial_rollout_abort.md)，仅在 `§1` 折叠区提炼 `slime #172 → #186`（`d0712a50`）回退独立 `PartialRolloutFn` 的一条反证教训。
>
> 当前状态为 `draft`，尚未记录个人闭卷验收。
