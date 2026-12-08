# 全异步解耦与 Staleness 控流 · 阅读交流记录

[专题导航](README.md) · [机制主文](fully-async-and-staleness-mechanism.md) · [上层决策日志](../../flow.md)

## 2026-12-08 · 阶段 2 分诊确认与落地 `#14 v6` 范式 3 文件草稿

**立项分诊与跨机制职责切分**

- 紧接阶段 2 第一个机制 [Server Mode](../server-mode-rollout/README.md) 的 `task-42` 微案例（在策略 `v7` 下发起请求），将场景推进到消费端：Trainer 已更新到 `v10`（`lag = 3`，`max_staleness = 2`），追查全异步解耦下的版本门控闭环。
- 对齐 `anchors/fully_async_and_staleness.md` 全部 3 个工程子方向完成三层分诊：
  - **主战场**：子方向 2（Staleness 容量预算、消费端丢弃/回收窗口与严格 KV 界限，含 DP 扩容与断点恢复导致的容量虚高修复）；
  - **地基前提**：子方向 1（仅取 Staleness 控制器与 Workflow 执行剥离、换权窗口 `defer_next_drain` 推迟抽样作为交接基座；物理队列容器、`Condition` 满队挂起/唤醒、列式 `meta` 按需读列与 DP 分片传输零重叠切给 [#8 TransferQueue](../transfer-queue/README.md)）；
  - **显式留白**：子方向 3（异步旁路 `EvalFleet` 已在 [#14 自动化评估](../automated-eval-and-judge/README.md) 精读，`output_store` 引用释放归 `#8`，`mismatch_kl_by_staleness` 分桶与 TIS 重要性采样校正分流至阶段 3 [#9 训推分布对齐](../../current-reading-list.md#reading-9)）。
- 本轮产出（严格对标 `#14 v6` 与 `#4 Server Mode` 的 3 文件轻量结构，不预建 `implementations/` 与 `reports/`）：
  - 新建 [README.md](README.md)：核心问题、三条硬不变量、观察点、与 `#8` 零重叠停止位置、三仓固定版本表（`AReaL` `112f6643fc` + `Miles` `c8ccfc541a` 双主锚点，附 `Prime-RL` `1d67a81c95` 轻对照）与三子方向分诊留白；
  - 新建 [fully-async-and-staleness-mechanism.md](fully-async-and-staleness-mechanism.md)（v1 草稿）：贯通 `task-42`（`v7 → v10, lag = 3`）展开 `§0` 开篇三图 → `§1` `AReaL` 源头预算公式与 DP/恢复校准 → `§2` `Miles` 正常路径（步骤 `①–⑥`）与失败/丢弃出口表 → `§3` `Prime-RL` 跨版本样本 Token 级掩码 vs `strict_staleness` KV 硬界限及引擎 pause 前退订 → `§4` 代码核对清单（`#code-check`）与上下游衔接。
- 当前状态：`draft`，待用户审阅图稿、交互带读与闭卷验收。


## 2026-12-08 · 用户确认保留 `AReaL` 主锚点、将 `§3` 调整为 `verl` 辅助对照并串通 `Slime → Miles`

- **用户确认**：保留首发仓 `AReaL` 作源头预算主锚点，以 `verl` 作辅助对照，串齐 `Slime / verl / AReaL` 主线。
- **修改**：`§2` 显式点明 `Slime`（`8ec3d9edd9` `pop_oldest` 与 `sample_staleness` 计量）到同源仓 `Miles`（`_drop_stale` 硬丢弃）的演进；`§3` 主干替换为 `verl`（`4f35088dd0`）`StreamingDataloaderAsync` 的 `drop` vs `wait` 双策略与 `[min, max]_global_steps` 双界陈旧度（无缝衔接 `#8`），将 `Prime-RL` Token 掩码与 `strict_staleness` 收进折叠区与 `#code-check`。状态保持 `draft` / `☐`。
