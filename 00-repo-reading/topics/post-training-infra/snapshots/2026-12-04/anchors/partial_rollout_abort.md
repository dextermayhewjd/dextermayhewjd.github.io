> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [精读草稿（Slime + verl）](../../../mechanisms/partial-rollout-abort/README.md)

# PR 锚点 · 长尾中断续跑（Partial Rollout / APRIL / Abort）（`partial_rollout_abort`）

- **所属 Domain**：`Domain 02 · 异步调度、缓冲与长尾治理` · **跨仓覆盖**：`7/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/partial_rollout_abort.json](raw/partial_rollout_abort.json)
- **扩散基准**：Originator = `slime`（2025-06-30 [#2](https://github.com/THUDM/slime/pull/2)） · 1st→4th 扩散时滞 `270d` · 全量 `01_features` 主命中共 **50 条 PR**（`04_shortlist` 主命中 2 条，7/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. 引擎侧暂停 / 中止与权重切换协调** | `slime` [#2](https://github.com/THUDM/slime/pull/2)、[#217](https://github.com/THUDM/slime/pull/217)、[#811](https://github.com/THUDM/slime/pull/811)、[#814](https://github.com/THUDM/slime/pull/814)、[#1632](https://github.com/THUDM/slime/pull/1632)、[#1949](https://github.com/THUDM/slime/pull/1949)<br>`verl` [#5253](https://github.com/verl-project/verl/pull/5253)<br>`areal` [#1091](https://github.com/areal-project/AReaL/pull/1091)<br>`miles` [#190](https://github.com/radixark/miles/pull/190)、[#924](https://github.com/radixark/miles/pull/924)、[#3075](https://github.com/radixark/miles/pull/3075)、[#3375](https://github.com/radixark/miles/pull/3375)<br>`nemo-rl` [#3839](https://github.com/NVIDIA-NeMo/RL/pull/3839) | MERGED | 从粗暴 `abort_all_req` 演进为引擎原生 `pause_generation / continue_generation`；在权重 offload 或 in-flight refit 前暂停在途请求，支持 retract 与 PD prefill 中止容错 |
| **2. 跨步续跑队列、陈旧度门控与剩余预算** | `areal` [#1721](https://github.com/areal-project/AReaL/pull/1721)<br>`skyrl` [#579](https://github.com/skyrl-project/SkyRL/pull/579)、[#2670](https://github.com/skyrl-project/SkyRL/pull/2670)、[#2673](https://github.com/skyrl-project/SkyRL/pull/2673)<br>`verl` [#6090](https://github.com/verl-project/verl/pull/6090)、[#6882](https://github.com/verl-project/verl/pull/6882)、[#7207](https://github.com/verl-project/verl/pull/7207)<br>`miles` [#3381](https://github.com/radixark/miles/pull/3381)；`relax` [#839](https://github.com/redai-studio/Relax/pull/839) | MERGED | 支持 partial rollout groups 跨步回流、配置 `stale_group_policy`（wait/drop）；参数同步后提前恢复 drain loop；续跑按剩余 response 预算截断 `max_new_tokens` |
| **3. 跨版本续跑后的训练一致性（Loss Mask / MoE R3）** | `slime` [#1445](https://github.com/THUDM/slime/pull/1445)<br>`verl` [#6029](https://github.com/verl-project/verl/pull/6029)、[#6046](https://github.com/verl-project/verl/pull/6046)、[#7158](https://github.com/verl-project/verl/pull/7158)、[#8701](https://github.com/verl-project/verl/pull/8701) [OPEN]<br>`miles` [#4972](https://github.com/radixark/miles/pull/4972) [OPEN]、[#4736](https://github.com/radixark/miles/pull/4736) [OPEN] | MERGED<br>OPEN | 跨版本续跑时屏蔽 off-policy 片段梯度（`mask_offpolicy_in_partial_rollout`）；保留并合并逐轮 MoE `routed_experts` 以保 R3 路由一致；复用中断 GPU 跑 Eval |
| **4. 典型架构试错 / 未合入方案（对照线索）** | `slime` [#172](https://github.com/THUDM/slime/pull/172) → [#186](https://github.com/THUDM/slime/pull/186) (Revert)<br>`nemo-rl` [#3506](https://github.com/NVIDIA-NeMo/RL/pull/3506)、[#3507](https://github.com/NVIDIA-NeMo/RL/pull/3507)、[#3508](https://github.com/NVIDIA-NeMo/RL/pull/3508) [CLOSED]<br>`slime` [#1781](https://github.com/THUDM/slime/pull/1781) [OPEN]；`verl` [#4349](https://github.com/verl-project/verl/pull/4349) [OPEN] | Revert<br>CLOSED<br>OPEN | 早期 `PartialRolloutFn` 抽象被回退；NeMo-RL 曾探索独立 partial-rollout lineage 与周期性恢复快照 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [全异步解耦与 Staleness 控流](fully_async_and_staleness.md)**：`skyrl` [#579](https://github.com/skyrl-project/SkyRL/pull/579)、[#2670](https://github.com/skyrl-project/SkyRL/pull/2670)（全异步训练与同址 partial rollout 的调度集成）。
- **交叉 [Server Mode / 独立推理服务化](server_mode_rollout.md)**：`miles` [#3375](https://github.com/radixark/miles/pull/3375)、`verl` [#5253](https://github.com/verl-project/verl/pull/5253)（向独立推理服务下发 pause / continue / flush）。
- **交叉 [MoE 路由重放（R2 / R3）](moe_routing_replay_r2_r3.md)**：`verl` [#8701](https://github.com/verl-project/verl/pull/8701) [OPEN]（跨权重同步恢复续跑时如何维持 R3 专家路由一致）。
- **交叉 [独立异步缓冲队列](transfer_queue_buffer.md)** & **[In-Flight Rollout Checkpoint 恢复](inflight_rollout_recovery.md)**：部分完成任务通过缓冲队列租约交还续跑，详见 [任务领取与重试](../../../mechanisms/transfer-queue/implementations/task-leases-and-retry.md)。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（7/9 仓合入）；现已建立精读草稿 [长尾中断续跑](../../../mechanisms/partial-rollout-abort/README.md)（局部队列租约另见 [任务领取与重试](../../../mechanisms/transfer-queue/implementations/task-leases-and-retry.md)）。
- 对应阅读清单位置 10（`#7`），建议与位置 11 的 [In-Flight Rollout Checkpoint / Rollback](inflight_rollout_recovery.md)（主动抢占 vs 意外崩溃恢复）对照阅读。
