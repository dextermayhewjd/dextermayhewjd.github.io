# 长尾中断续跑（Partial Rollout / APRIL / Abort）· 阅读交流记录

[专题导航](README.md) · [机制主文](partial-rollout-abort-mechanism.md) · [上层决策日志](../../flow.md)

## 2026-12-08 · 阶段 2 分诊确认与落地 `#14 v6` 范式 3 文件草稿

**分诊与立项边界记录**

- 遵循阶段 2 外层严格 `1 概念 ID = 1 mechanisms/<slug>/` 原则，本专题独立建于 `mechanisms/partial-rollout-abort/`（不预建 `implementations/` 与 `reports/`），并与同阶段 `#4 Server Mode` 及镜像篇 `#17 In-Flight Rollout Checkpoint` 共享同一条多轮工具任务微案例 `task-42`（在策略 `v7` 下已完成第 1 轮工具调用并改写了沙箱里的 `solution.py`，正处于第 2 轮长生成的 `600 / 2048` token 处迎来 `v7 → v8` 主动暂停）。
- 与既有局部记录 [task-leases-and-retry.md](../transfer-queue/implementations/task-leases-and-retry.md) 明确错位：既有局部页只覆盖队列层谁领取租约、谁归还组；本篇不重复队列租约机制，直接接手其末句留白，拆解**中断后保存的究竟是 token 前缀、存活沙箱连接还是原始输入**，以及**跨版本续写后的剩余预算、MoE R3 路由与梯度怎样对齐**。
- 对齐 [PR 锚点页](../../snapshots/2026-12-04/anchors/partial_rollout_abort.md) 全部 4 个工程子方向完成三层分诊：
  - **双核主战场**：子方向 2（跨步续跑载体、沙箱存活边界、`#7207` 剩余预算封顶与 `AReaL #1721` 残缺组伪友辨析；批级陈旧度淘汰分流至 `#6`）+ 子方向 3（跨版本 `mask_offpolicy_in_partial_rollout` 置零旧段 vs 逐段保留 `rollout_log_probs` 全段入训，以及 MoE R3 历史路由防覆盖；3 条 `[OPEN]` PR 留折叠线索区）；
  - **地基前提层**：子方向 1（引擎侧 `pause_generation` / `/abort_request` 与 `abort` vs `in_place` KV 外部契约）；
  - **显式留白**：子方向 4（未合入或已关闭的早期方案留在锚点页索引，`§1` 折叠区仅提炼 `slime #172 → #186` 回退独立 `PartialRolloutFn` 的一条反证教训）。
- 本轮产出：
  - 新建 [README.md](README.md)：核心问题、三条硬不变量、观察点、停止位置、固定版本证据表（Slime `8ec3d9edd9` + verl `4f35088dd0` 双主锚点，附 SkyRL `0c1a0f02cd` / AReaL `112f6643fc` 轻对照）与分诊留白声明；
  - 新建 [partial-rollout-abort-mechanism.md](partial-rollout-abort-mechanism.md)（v1 草稿）：沿 `task-42` 贯通 `§0` 开篇三图 → `§1` Slime 三种续跑载体与沙箱存活边界（步骤 ①–⑥ + 回退出口表）→ `§2` `verl` `pause_generation` 闸门、`#7207` 预算封顶与 R3 增量切片（折叠注 SkyRL 共卡冻结）→ `§3` 跨版入训两条梯度路线对照 → `§4` 代码核对清单（`#code-check`）与上下游衔接。
- 当前状态：`draft`，待用户审阅图稿、交互带读与闭卷验收（外层共享索引由协调主代理统一同步）。
