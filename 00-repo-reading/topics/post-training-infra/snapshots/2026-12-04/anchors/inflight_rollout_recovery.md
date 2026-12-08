> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [精读草稿（Slime + NeMo-RL）](../../../mechanisms/inflight-rollout-recovery/README.md) · [联立调研：无标签热点聚类](../searches/2026-12-04-unlabeled-cluster-discovery.md)

# PR 锚点 · In-Flight Rollout Checkpoint / Rollback & 前缀恢复（`inflight_rollout_recovery`）

- **所属 Domain**：`Domain 07 · 千卡稳定性、容错与可观测性` · **跨仓覆盖**：`4/9`（`v1-baseline` 词表盲区检索口径）
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/inflight_rollout_recovery.json](raw/inflight_rollout_recovery.json)
- **检索口径**：属 `v1-baseline` 词表盲区 Cluster 4/5 相关高分集群，源自 [2026-12-04-unlabeled-cluster-discovery.md](../searches/2026-12-04-unlabeled-cluster-discovery.md)（共引用 8 条检索记录，`04_shortlist` 命中 7 条）及全量 `01_features` 标题正则补充命中（22 条 PR）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. 在途生成前缀（Token / 多模态 / 路由）持久化与局部恢复** | `nemo-rl` [#3263](https://github.com/NVIDIA-NeMo/RL/pull/3263)、[#4506](https://github.com/NVIDIA-NeMo/RL/pull/4506)、[#4583](https://github.com/NVIDIA-NeMo/RL/pull/4583)、[#4612](https://github.com/NVIDIA-NeMo/RL/pull/4612)<br>`relax` [#461](https://github.com/redai-studio/Relax/pull/461)、[#705](https://github.com/redai-studio/Relax/pull/705)<br>`verl` [#4872](https://github.com/verl-project/verl/pull/4872) [CLOSED] | MERGED<br>CLOSED | 恢复仍在 vLLM 生成中的文本与多模态生成前缀，连带保存并恢复 MoE Router Replay 状态；在 Rollout 与 ActorFwd 之间落盘恢复契约与局部容错恢复 |
| **2. Gym Turn-Level 快照、Straw Rollback 与 Live Box 续跑** | `slime` [#2427](https://github.com/THUDM/slime/pull/2427)、[#2482](https://github.com/THUDM/slime/pull/2482)<br>`nemo-rl` [#4500](https://github.com/NVIDIA-NeMo/RL/pull/4500)、[#3507](https://github.com/NVIDIA-NeMo/RL/pull/3507) [CLOSED]、[#4265](https://github.com/NVIDIA-NeMo/RL/pull/4265) [CLOSED]<br>`prime-rl` [#4456](https://github.com/PrimeIntellect-ai/prime-rl/pull/4456)、[#4348](https://github.com/PrimeIntellect-ai/prime-rl/pull/4348) [OPEN]<br>`areal` [#234](https://github.com/areal-project/AReaL/pull/234)、[#2047](https://github.com/areal-project/AReaL/pull/2047) | MERGED<br>OPEN<br>CLOSED | 对 Gym 多轮交互实施 turn-level / 内存快照（in-queue & in-flight）、Straw 检查点原地回滚与带索引的 rollout archive 游标回退，支持服务断线或在存活沙箱（live boxes）中续跑 |
| **3. 已发货 Rollout 保留栅栏与在途并发上限控制** | `prime-rl` [#1802](https://github.com/PrimeIntellect-ai/prime-rl/pull/1802)、[#2530](https://github.com/PrimeIntellect-ai/prime-rl/pull/2530)、[#2533](https://github.com/PrimeIntellect-ai/prime-rl/pull/2533)、[#3151](https://github.com/PrimeIntellect-ai/prime-rl/pull/3151)、[#4297](https://github.com/PrimeIntellect-ai/prime-rl/pull/4297)<br>`areal` [#1588](https://github.com/areal-project/AReaL/pull/1588) [CLOSED] | MERGED<br>CLOSED | 保留已送达 Trainer 的 rollout 直至对应的 trainer checkpoint 完成落盘覆盖（防恢复丢样本）；封顶 `max_inflight_episodes` 并协调恢复前权重暂停窗口 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [独立异步缓冲队列](transfer_queue_buffer.md)**：`nemo-rl` [#4500](https://github.com/NVIDIA-NeMo/RL/pull/4500)（turn-level 恢复与队列/缓冲持久化接口联动）。
- **交叉 [沙箱编排、限流与排障](sandbox_orchestration_governance.md)**：`nemo-rl` [#4500](https://github.com/NVIDIA-NeMo/RL/pull/4500)、`relax` [#705](https://github.com/redai-studio/Relax/pull/705)（工具环境断线/退出的 turn-level 恢复）。
- **交叉 [长尾中断续跑（Partial Rollout / Abort）](partial_rollout_abort.md)**：`nemo-rl` [#3507](https://github.com/NVIDIA-NeMo/RL/pull/3507) [CLOSED]（`#7` 关注调度器**主动抢占暂停**，本项关注 Worker/Pod **意外退出后的前缀与边界恢复**）。
- **交叉 [VLM / Omni 全模态 RL 训练闭环](multimodal_vlm_omni_rl.md)**：`nemo-rl` [#4583](https://github.com/NVIDIA-NeMo/RL/pull/4583)（恢复多模态生成前缀）。

---

## 三、底座口径与阅读衔接

- 本项原属 `v1-baseline` 词表盲区（已写入 `domains.json` 待后续 `v2` 重跑获取扩散时滞），现已建立精读草稿 [In-Flight Rollout Checkpoint / Rollback & 前缀恢复](../../../mechanisms/inflight-rollout-recovery/README.md)。
- 对应阅读清单位置 11（`#17`），建议紧接位置 10（`#7 长尾中断续跑`）之后对照精读：重点核对 `prime-rl #4297/#4456`、`slime #2427/#2482` 与 `nemo-rl #4500/#4506` 如何处理“工具已执行、结果尚未登记”的崩溃边界。
