# In-Flight Rollout Checkpoint / Rollback & 前缀恢复 · 阅读交流记录

[专题导航](README.md) · [机制主文](inflight-rollout-recovery-mechanism.md) · [上层决策日志](../../flow.md)

## 2026-12-08 · 阶段 2 分诊采证与落地 `#14 v6` / `#4 Server Mode` 范式 3 文件草稿

**分诊与立项边界记录**

- 紧接阶段 2 `08. #7 长尾中断续跑（Partial Rollout / Abort）`，沿同一条 `task-42`（策略 `v7` 下刚完成第 1 轮工具调用改写 `solution.py`，正处于第 2 轮长生成 `600/2048` token 或第 2 次工具调用途中）建立成对对照：把 `#7` 的**计划内主动暂停（进程与沙箱仍驻留内存）**切换为本篇 `09. #17` 的 **Worker / 实例 / 整作业意外崩溃（内存态与未拍快照的临时沙箱瞬间灭失）**。
- 对齐 `anchors/inflight_rollout_recovery.md` 3 个工程子方向完成三层分诊：
  - **主战场**：子方向 1（在途生成前缀 Token / 采样支撑集 / MoE 路由持久化、不可切分采样约束自动降级与计费账本回拨；多模态前缀留 Domain 06 VLM，训练端重放算子交接 `#19` / `#20`）与子方向 2（Gym Turn-Level `prepare → commit → restore/_discard_restore` 快照协调、工具未确认副作用 Fail-Closed、Straw 队列 `rewind` 原地回滚与沙箱 VM 内存快照 `.restore`）；
  - **地基前提**：子方向 3 中的“已发货 / 已采完批次保留至对应 Trainer 检查点同步落盘（联合提交清单 `committed_{rollout_id}.json` + `checkpoint_committed` 后置释放 pin）”；
  - **显式留白**：子方向 3 中的 `max_inflight_episodes` 并发封顶与换权暂停窗口协调分别分流至 `#8`、`#6` 与 `#15`。
- 本轮核实固定版本源码与产出（严格维持 3 文件轻量目录，不预建 `implementations/` 与 `reports/`）：
  - 新建 [README.md](README.md)：核心问题、三条硬不变量、观察点、停止位置、三仓固定版本表（Slime `8ec3d9edd9` + NeMo-RL `cd0e68a18d` 双主锚点，附 Prime-RL `1d67a81c95` 沙箱 VM 快照轻对照，注：本地核实 Prime-RL 环境 Worker 实际路径为 `src/prime_rl/env/worker.py`）与显式留白；
  - 新建 [inflight-rollout-recovery-mechanism.md](inflight-rollout-recovery-mechanism.md)（v1 草稿）：贯通 `task-42` 微案例，覆盖 §0 开篇三图 → §1 Slime 联合提交栅栏与 Straw `QueueController.rewind`（步骤 ①–⑥ 与失败/降级出口表） → §2 NeMo-RL `GymCheckpointCoordinator` 跨 Actor 快照与原子回滚（附 Prime-RL `.restore` 折叠轻注） → §3 NeMo-RL 四级恢复标尺与 `PrefixRecovery` `600` token 续接闭环 → §4 代码核对清单（`#code-check`）与上下游衔接；
  - 新建本文件 [flow.md](flow.md)：记录立项分诊、本机核实坐标与与 `#7` 的成对边界。
- 当前状态：`draft`，待用户审阅图稿、交互带读与闭卷验收。


## 2026-12-08 · 补充 `verl` 未合入在途崩溃前缀恢复（`#4872 [CLOSED]`）的真实架构边界

- 按用户统一对齐 `Slime / verl` 的要求核查本机 `verl`（`4f35088dd0`）：确认 `verl` 尚未合入在途崩溃前缀或轮次级环境恢复（仅保留模型自身 checkpoint 与离线 `RolloutTqSkip`），不硬凑不存在的实现，在 `README.md` 与主文 `§0` 显式补入 2 句边界说明。
