# 全异步解耦与 Staleness 控流 · 阅读导航

[机制主文（草稿）](fully-async-and-staleness-mechanism.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/fully_async_and_staleness.md) · [阅读记录](flow.md) · [跨框架检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [L1 白板卡](../../primers/d02-1-fully-async-and-staleness.md) · [返回机制对照](../README.md) · [Domain 02 第 1 项](../../README.md#mechanism-fully_async_and_staleness) · [阅读清单 #6](../../current-reading-list.md#reading-6)

**核心问题。** Rollout 生成与 Trainer 训练全异步并行后，慢任务（如在策略 `v7` 下启动的多轮任务 `task-42`）等到完成入队、被训练端领取时，Trainer 已更新到 `v10`（版本差 `lag = 3`）：调度器怎样在**提交前**掐住预算，避免超发注定作废的生成任务？权重切换窗口怎样与抽样动作同步版本标尺？消费端又依据什么判断样本还能不能入训，以及对超限或跨版本样本（如 `v7 → v8`）该整组丢弃/重跑、局部掩掉旧 token，还是按 KV 污染硬切断？

**三条硬不变量。**

1. **陈旧度按策略权重发布次数计，不按墙钟秒数计**；推理产出的每个采样片段必须携带真实数值 `weight_version`，严禁未完成首次同步的 `"default"` 占位符或漏发版本号静默入训。
2. **源头预算门控与出口版本清扫必须双端闭环**：入口按 `(max_staleness + current_version + 1) * batch_size` 封顶累计在途与已接纳量（须做 DP 缩放与断点恢复校准），出口按消费时刻的 `current_version` 二次核验。
3. **权重更新窗口必须原子交接**：即将换权时须推迟下一批预取，待引擎换权完成并发布新版本号后再按新标尺抽样；若需主动取消过期在途任务，必须在暂停推理引擎前完成退订。

**观察点。** 紧接 [Server Mode 专题](../server-mode-rollout/README.md) 在 `v7` 下发出模型请求的 `task-42`（设 `max_staleness = 2`）：先看首发仓 `AReaL` 的 `StalenessManager.get_capacity()` 怎样用预算公式把超发拦在提交前，以及 DP 扩容与断点恢复为何会让容量虚高；再顺着 `Slime`（`pop_oldest` 与 `sample_staleness` 计量）到同源演进仓 `Miles` 的脉络，跟完 `admits`、`defer_next_drain`、`set_weight_version(10)`、`_drop_stale(10)` 与双版本合法性断言的 6 步闭环；最后对照 `verl` `StreamingDataloaderAsync` 的 **`drop`（超限淘汰）vs `wait`（等老慢组跑完）** 双策略开关与乐观/最坏双界陈旧度（折叠保留 `Prime-RL` Token 掩码与 `strict_staleness` KV 界限）。

**停止位置。** 追到能按图五的步骤编号讲清：提交前依据什么公式拦单、换权窗口为何推迟抽样、`v10` 领取 `v7` 样本时怎样算 `lag` 并分流 `drop / retry / wait`。**与 `#8` 的零重叠边界**：有界缓冲区满时谁挂起在 `Condition` 上、谁唤醒，以及列式 `meta` 按需读列与 DP 分片跨进程搬运，全部留在 [Transfer Queue 专题](../transfer-queue/README.md)；半截中断样本保存什么状态跨步续写交接 [#7 长尾中断续跑](../partial-rollout-abort/README.md)；窗口内合法 Off-Policy 样本（`lag <= 2`）的概率比截断校正交接 [#9 训推分布对齐](../../current-reading-list.md#reading-9)。

## 今天从哪里读？

| 带着什么问题进来 | 主入口 | 里面有什么 |
| :--- | :--- | :--- |
| **精读源头预算门控、换权窗口协调与消费端 Staleness 处置（推荐起点）** | [机制主文：v7 生成的样本到 v10 才领，凭什么判断还能不能训？](fully-async-and-staleness-mechanism.md) | §0 开篇三图（两道版本关卡 + `v7 → v10` 时间轴与换权窗口 + 三线控流表） · §1 `AReaL` 源头预算公式与 DP/恢复校准 · §2 `Slime → Miles` 正常路径（步骤 ①–⑥）与丢弃/回收出口表 · §3 `verl` 辅助对照（`drop` vs `wait` 双策略 + 双界陈旧度，折叠附 `Prime-RL` KV 界限） |
| **以后拿日志或 PR 做代码级对照（供 agent 查找）** | [主文 §4 代码核对清单](fully-async-and-staleness-mechanism.md#code-check) | 五条白板错觉各自要记住的一句话，以及遇到时去哪个函数、字段、行号查 |
| **先扫九仓 PR 聚类与检索线索** | [PR 锚点页（3 方向聚类）](../../snapshots/2026-12-04/anchors/fully_async_and_staleness.md) · [2026-12-04 跨仓盘点](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | 异步调度与 Trainer 解耦、Staleness 版本控流与严格 KV 界限、全异步指标对齐与旁路评估 |

## 已核对的固定版本证据

| 锚点仓库 | 源码版本 | 角色定位 | 本篇核对的核心实现 |
| :--- | :--- | :--- | :--- |
| **AReaL** | [112f6643fc](https://github.com/areal-project/AReaL/tree/112f6643fcbcaabea0af3c28983488f277a758a8) | 源头预算门控主锚点 | `StalenessManager.get_capacity` 双约束容量公式；`WorkflowExecutor.initialize` 按 `dp_world_size` 缩放预算；`on_version_recovered` 校准断点恢复后的 `accepted` 基数防瞬时超发 |
| **Miles / Slime** | [c8ccfc541a](https://github.com/radixark/miles/tree/c8ccfc541a95695edd2c9863e051357763064baa) · [8ec3d9edd9](https://github.com/THUDM/slime/tree/8ec3d9edd9d19ac08e989770dad502f9e3d4db89) | 双端 Group 级闭环主锚点（`Slime → Miles` 同源演进） | `Slime` 提供 `AsyncRolloutWorker`、`--buffer-sort-by-staleness`（`pop_oldest`）与 `sample_staleness` 计量；`Miles` 在其上补齐 `DefaultDataBuffer.admits`、`defer_next_drain`、`_drop_stale` 超限拦截与 `weight_version.py` 双合法性断言 |
| **verl** | [4f35088dd0](https://github.com/verl-project/verl/tree/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e) | `drop` vs `wait` 双策略与双界陈旧度辅助对照（折叠附 Prime-RL [1d67a81c95](https://github.com/PrimeIntellect-ai/prime-rl/tree/1d67a81c959d197d376b9567b54de4ddc6288ac6)） | `StreamingDataloaderAsync` 以 `max_outstanding_groups` 控源头总量、以 `max_off_policy_strategy` 切换 `"drop"`（超阈值 `kv_clear` 淘汰）与 `"wait"`（有老慢组未完则暂停组批）；`trainer_base` 统计 `[min, max]_global_steps` 双界陈旧度 |

> **分诊与轻量边界**：本专题遵循「横向机制 4 步轻量 Workflow」，以 **PR 锚点页子方向 2（Staleness 容量预算、消费端 `drop / retry / wait` 窗口与 KV 界限）** 为核心主战场，用 `AReaL + Miles（承接 Slime）` 双主锚点并附 `verl` 辅助对照（折叠注 `Prime-RL`）建立 3 文件草稿，暂不另建 `implementations/` 与九仓 `reports/`。其余两个子方向按职责显式处理如下：
>
> - **子方向 1（异步调度框架与 Trainer 抽象解耦）**：属地基前提，本篇只取“Staleness 控制器与执行器剥离”及“换权窗口推迟抽样（`defer_next_drain`）”作为交接基座；不展开各仓统一 sync/async Trainer 重构史，物理队列容器、满队挂起/唤醒与跨进程分片传输全部交由 [#8 TransferQueue](../transfer-queue/README.md) 承担。
> - **子方向 3（全异步下的指标对齐、权重快照与旁路评估）**：属跨机制外溢交叉，本篇仅在 `§2/§4` 保留 `avg_staleness / version_span / stale_groups_filtered` 观测入口；异步旁路 `EvalFleet` 与快照锁定已在 [#14 自动化评估](../automated-eval-and-judge/README.md) 精读，`output_store` 引用释放归 [#8 TransferQueue](../transfer-queue/README.md)，按陈旧度分桶的 `mismatch_kl_by_staleness` 与 TIS 重要性校正归阶段 3 [#9 训推分布对齐](../../current-reading-list.md#reading-9)。
>
> 当前状态为 `draft`，尚未记录个人闭卷验收。
