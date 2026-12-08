> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [精读草稿（Relax + Miles）](../../../mechanisms/straggler-fault-tolerance/README.md)

# PR 锚点 · Straggler 诊断与弹性容错恢复（`straggler_fault_tolerance`）

- **所属 Domain**：`Domain 07 · 千卡稳定性、容错与可观测性` · **跨仓覆盖**：`5/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/straggler_fault_tolerance.json](raw/straggler_fault_tolerance.json)
- **扩散基准**：Originator = `slime`（2025-09-30 [#405](https://github.com/THUDM/slime/pull/405)） · 1st→4th 扩散时滞 `343d` · 全量 `01_features` 主命中共 **83 条 PR**（`04_shortlist` 主命中 5 条，5/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. Rollout 推理引擎与 Router 故障隔离、在线替换** | `slime` [#405](https://github.com/THUDM/slime/pull/405)、[#497](https://github.com/THUDM/slime/pull/497)、[#600](https://github.com/THUDM/slime/pull/600)、[#622](https://github.com/THUDM/slime/pull/622)、[#1215](https://github.com/THUDM/slime/pull/1215)、[#1222](https://github.com/THUDM/slime/pull/1222)、[#1480](https://github.com/THUDM/slime/pull/1480) [OPEN]<br>`miles` [#100](https://github.com/radixark/miles/pull/100)、[#485](https://github.com/radixark/miles/pull/485)、[#723](https://github.com/radixark/miles/pull/723)、[#1388](https://github.com/radixark/miles/pull/1388)、[#3447](https://github.com/radixark/miles/pull/3447)、[#3561](https://github.com/radixark/miles/pull/3561)<br>`nemo-rl` [#3613](https://github.com/NVIDIA-NeMo/RL/pull/3613)、[#3187](https://github.com/NVIDIA-NeMo/RL/pull/3187) [OPEN]、[#3944](https://github.com/NVIDIA-NeMo/RL/pull/3944) [OPEN]<br>`skyrl` [#2835](https://github.com/skyrl-project/SkyRL/pull/2835) [OPEN]、[#127](https://github.com/skyrl-project/SkyRL/pull/127) [CLOSED]<br>`verl` [#8856](https://github.com/verl-project/verl/pull/8856) [OPEN] | MERGED<br>OPEN<br>CLOSED | 对失败推理引擎 / SGLang Router 会话实施探活隔离、仅按 pool 类别重启故障 cell，或在不停止训练的前提下替换故障推理节点，并在权重同步前加栅栏容错 |
| **2. Trainer 重启保留服务、动态 NCCL 重建与保底检查点** | `slime` [#2444](https://github.com/THUDM/slime/pull/2444)<br>`miles` [#2497](https://github.com/radixark/miles/pull/2497)、[#2647](https://github.com/radixark/miles/pull/2647)、[#2893](https://github.com/radixark/miles/pull/2893)<br>`verl` [#7770](https://github.com/verl-project/verl/pull/7770)、[#7910](https://github.com/verl-project/verl/pull/7910) [OPEN]、[#8492](https://github.com/verl-project/verl/pull/8492) [CLOSED]<br>`nemo-rl` [#3157](https://github.com/NVIDIA-NeMo/RL/pull/3157) | MERGED<br>OPEN<br>CLOSED | 支持 Megatron 训练端重启而推理服务不中断；探索亚秒级动态 NCCL re-rendezvous 与内存 failover、多步 OOM 显存快照及周期性 FT 保留策略（`ft_save_period`） |
| **3. Per-Rank Straggler 低开销剖析与慢卡上报** | `relax` [#363](https://github.com/redai-studio/Relax/pull/363)、[#828](https://github.com/redai-studio/Relax/pull/828)、[#829](https://github.com/redai-studio/Relax/pull/829)、[#378](https://github.com/redai-studio/Relax/pull/378) [OPEN]、[#423](https://github.com/redai-studio/Relax/pull/423) [OPEN] | MERGED<br>OPEN | 在 Megatron 训练侧运行低开销 per-rank 慢卡分析器，输出观测级慢节点报告并对接平台上报与故障参数声明 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [NIXL / CUDA IPC / P2P 零拷贝权重传输](nixl_ipc_p2p_weight_sync.md)**：`miles` [#3447](https://github.com/radixark/miles/pull/3447)、`verl` [#7910](https://github.com/verl-project/verl/pull/7910) [OPEN]、[#8856](https://github.com/verl-project/verl/pull/8856) [OPEN]、`nemo-rl` [#3944](https://github.com/NVIDIA-NeMo/RL/pull/3944) [OPEN]（权重同步故障边界、fenced refit 与通信域重建）。
- **交叉 [全异步解耦与 Staleness 控流](fully_async_and_staleness.md)**：`slime` [#2444](https://github.com/THUDM/slime/pull/2444)、`skyrl` [#2835](https://github.com/skyrl-project/SkyRL/pull/2835) [OPEN]（全异步模式允许 Trainer 单独重启或在线替换失效推理实例而不停训）。
- **交叉 [沙箱编排、限流与排障](sandbox_orchestration_governance.md)**：`slime` [#405](https://github.com/THUDM/slime/pull/405)、[#1222](https://github.com/THUDM/slime/pull/1222)（rollout engine 容错与外部工具/沙箱健康监控配合）。
- **交叉 [In-Flight Rollout Checkpoint / Rollback](inflight_rollout_recovery.md)**：本项偏节点/进程/通信级弹性容错，后者聚焦单条在途任务前缀的持久化与回滚。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（5/9 仓合入，扩散时滞 `343d`），现已建立精读草稿 [Straggler 诊断与弹性容错恢复](../../../mechanisms/straggler-fault-tolerance/README.md)。
- 对应阅读清单位置 12（`#12`），作为阶段 2 的收束章节，建议与位置 09–11（全异步、主动 abort、意外崩溃前缀恢复）及 [Kubernetes 专题](../../../../../repositories/kubernetes/README.md) 联读。
