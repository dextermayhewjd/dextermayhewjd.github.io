# In-Flight Rollout Checkpoint / Rollback & 前缀恢复 · 阅读导航

[机制主文（草稿）](inflight-rollout-recovery-mechanism.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/inflight_rollout_recovery.md) · [阅读记录](flow.md) · [盲区聚类底稿](../../snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md) · [L1 白板卡](../../primers/d07-4-inflight-rollout-recovery.md) · [返回机制对照](../README.md) · [Domain 07 第 4 项](../../README.md#mechanism-inflight_rollout_recovery) · [阅读清单 #17](../../current-reading-list.md#reading-17)

**核心问题。** 对比 [#7 长尾中断续跑](../../current-reading-list.md#reading-7) 的**计划内主动暂停**（Worker 进程与沙箱仍驻留内存），当多轮长程任务跑到一半突然遭遇 **Worker / 实例 / 整作业意外崩溃**（内存态与未拍快照的临时沙箱瞬间灭失）时：崩溃瞬间磁盘上究竟留下了哪几层一致边界？新拉起的实例该按哪一级粒度（`prompt_group` / `sibling` / `turn` / `prefix`）续接或干净回滚？尤其撞上“工具刚改写外部状态、结果尚未登记进快照”的危险窗时，怎样阻止半截调用被盲目重放造成重复副作用或上下文分裂？

**三条硬不变量。**

1. **联合提交栅栏与重放 Pin 后置释放**：已送达或已生成的批次在对应模型权重、优化器/RNG 与队列快照同步落盘并写出带摘要的联合清单前，绝不能释放重放 pin；重启只认原子提交清单，绝不单凭模型目录推断数据进度。
2. **未确认工具副作用 Fail-Closed 与代际隔离（Fencing）**：工具执行未在安全边界停靠封口（或沙箱无一致 VM 快照）时，恢复必须将其归入 `restarts`（或剥离全部半截生成态退回原始输入）重开干净环境，并用新 `attempt` 或 WAL `epoch` 隔离旧实例迟到写入。
3. **在途前缀恢复的采样/路由/计费完整闭环**：从模型单轮解码中途做 `prefix` 级恢复时，必须同步拼回采样支撑集（`sampler_topk`）与 MoE 路由（`routed_experts`）并把恢复前缀从 `prompt_tokens` 拨回 `completion_tokens`；遇 `stop` 词、多 token `bad_words` 或请求级 `seed` 等不可切分约束时，必须自动降级回上一 `turn` 边界。

**观察点。** 沿同一道多轮修代码任务 `task-42`（策略 `v7` 下刚完成第 1 轮工具调用改写 `solution.py`，正处于第 2 轮长生成 `600/2048` token 或第 2 次工具调用途中意外崩溃）看三件事：`Slime` 怎样区分“仅 Trainer 崩溃（`ServingCluster` 存活免重采重放）”与“整作业崩溃（`QueueController.rewind` 剥离未成批生成态还原原始输入 + WAL `epoch` 隔离旧 reader）”；`NeMo-RL` 怎样在 `GymCheckpointCoordinator` 中区分可续 `instances` 与从头重跑的 `restarts`、在跨 Actor 恢复异常时全员回滚新 `attempt`，并在 `PrefixRecovery` 中按四级标尺续接或降级 `600` 枚在途 token；以及 `Prime-RL` 怎样用沙箱 VM 内存快照 `.restore` 冻结保住第 1 轮已改写的 `solution.py`。

**停止位置。** 追到能按主文正常恢复路径步骤 ①–⑥ 讲清：联合提交清单为什么最后才调 `checkpoint_committed`、崩溃在“工具已改文件但未进快照”窗口时为何严禁原地重试这半步、在途 `600` 枚前缀 token 恢复后为什么要改写 `usage` 账本並检查 `_generation_cut_blockers`。计划内主动抢占跨步续跑对照 [阅读清单 #7](../../current-reading-list.md#reading-7)。

## 今天从哪里读？

| 带着什么问题进来 | 主入口 | 里面有什么 |
| :--- | :--- | :--- |
| **精读崩溃边界持久化、工具副作用 Fail-Closed 与在途前缀恢复（推荐起点）** | [机制主文：Worker 或作业中途意外崩溃，磁盘留下了什么，重启从哪一级安全恢复？](inflight-rollout-recovery-mechanism.md) | §0 开篇三图（`#7` vs `#17` 磁盘遗留三边界 + 工具/模型双危险窗 + 三框架分工表） · §1 `Slime` 联合提交栅栏与 Straw `rewind`（步骤 ①–⑥ 与失败/降级出口表） · §2 `NeMo-RL` Gym 跨 Actor 快照协调与 `Prime-RL` VM 快照轻注 · §3 `NeMo-RL` 四级恢复标尺与在途 `600` token 前缀续接 |
| **以后拿崩溃恢复日志或 PR 做代码级对照（供 agent 查找）** | [主文 §4 代码核对清单](inflight-rollout-recovery-mechanism.md#code-check) | 四条白板错觉各自要记住的一句话，以及遇到时去哪个函数、字段、行号查 |
| **先扫九仓 PR 聚类与盲区检索线索** | [PR 锚点页（3 方向聚类）](../../snapshots/2026-12-04/anchors/inflight_rollout_recovery.md) · [2026-12-04 盲区聚类发现](../../snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md) | 在途生成前缀（Token/多模态/路由）局部恢复、Gym Turn-Level 快照与 Straw Rollback、已发货 Rollout 保留栅栏 |

## 已核对的固定版本证据

| 锚点仓库 | 源码版本 | 角色定位 | 本篇核对的核心实现 |
| :--- | :--- | :--- | :--- |
| **Slime** | [8ec3d9edd9](https://github.com/THUDM/slime/tree/8ec3d9edd9d19ac08e989770dad502f9e3d4db89) | 联合提交栅栏 + Straw 队列回滚主锚点 | `save_checkpoint` / `commit_checkpoint` 逐文件 `fsync` 写 SHA-256 `committed_{id}.json` 并最后调 `checkpoint_committed` 释放重放 pin；`QueueController.rewind` 剥离生成态还原原始输入；`reset_journal` 递增 WAL epoch 与 `_retired_readers` 隔离旧 reader |
| **NeMo-RL** | [cd0e68a18d](https://github.com/NVIDIA-NeMo/RL/tree/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba) | Gym Turn-Level 快照 + 四级在途前缀恢复主锚点 | `GymCheckpointManifest` 拆分 `instances` 与 `restarts`；`prepare → commit → restore` 与跨 Actor 失败 `_discard_restore` 全员废除新 `attempt`；`RecoveryTargetLevel` 四级标尺、`PrefixRecovery` 拼接 `sampler_topk`/路由、`_generation_cut_blockers` 自动降级与 `_count_restored_prefix_as_completion` 计费回拨 |
| **Prime-RL** | [1d67a81c95](https://github.com/PrimeIntellect-ai/prime-rl/tree/1d67a81c959d197d376b9567b54de4ddc6288ac6) | 沙箱 VM 内存快照 `.restore` 折叠轻对照 | `CheckpointManager.fork_writer` 冻结 GC 零拷贝落盘 `open_work.pkl`（区分 `in_queue` / `restorable` / `restart`）；`EnvWorker._save_and_write` 拍沙箱 VM 快照写 `<episode_id>.restore` 保住已改文件并即时清理孤儿快照 |

> **分诊与轻量边界**：本专题遵循「横向机制 4 步轻量 Workflow」，围绕 **PR 锚点页子方向 1（在途生成前缀持久化与局部恢复）与子方向 2（Gym Turn-Level 快照、Straw Rollback 与沙箱恢复）** 两大核心主战场，连带覆盖 **子方向 3 中“已送达样本保留至 Trainer 检查点落盘”的地基栅栏**，以 `Slime + NeMo-RL` 双主锚点附 `Prime-RL` 折叠轻注建立 3 文件草稿，不另建 `implementations/` 与九仓 `reports/`。其余交叉细节显式留白如下：
>
> - **子方向 1 中的多模态前缀与训练端重放算子**：多模态视觉特征前缀恢复归 Domain 06 VLM 专题；前缀携带的 MoE R3 专家索引与 top-k 采样支撑集在训练前向中如何消费，分别交接 [#19 MoE 路由重放](../../current-reading-list.md#reading-19) 与 [#20 采样支持集重放](../../current-reading-list.md#reading-20)。
> - **子方向 2 中的计划内抢占与常规沙箱生命周期**：换权重窗口主动暂停慢任务归 [#7 长尾中断续跑](../../current-reading-list.md#reading-7)；非崩溃态下的容器创建限流、超时分类与异步回收归 [#5 沙箱编排、限流与排障](../../current-reading-list.md#reading-5)。
> - **子方向 3 中的在途并发封顶与换权暂停协调**：`max_inflight_episodes` 反压、版本陈旧度淘汰与换权排空窗口分别归 [#8 独立异步缓冲队列](../transfer-queue/README.md)、[#6 全异步与 Staleness](../fully-async-and-staleness/README.md) 与 [#15 自适应并发](../../current-reading-list.md#reading-15)。
- **`verl` 的真实架构边界（为何本篇不选 `verl` 作主锚点）**：经核查本机 `verl`（`4f35088dd0`），总表该项为 `—`——`verl` 目前仅提供训练模型自身的 checkpoint 与 `#13` 调试期的 `RolloutTqSkip` 离线缓存重放，早期的在途生成前缀恢复提案（[#4872](https://github.com/verl-project/verl/pull/4872) `[CLOSED]`）并未合入主线，Worker 崩溃重启后未落定的在途会话直接作废重采。
>
> 当前状态为 `draft`，尚未记录个人闭卷验收。
