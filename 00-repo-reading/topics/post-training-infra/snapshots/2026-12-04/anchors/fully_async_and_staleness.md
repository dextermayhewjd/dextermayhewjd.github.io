> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [精读草稿（AReaL + Miles）](../../../mechanisms/fully-async-and-staleness/README.md)

# PR 锚点 · 全异步解耦与 Staleness 控流（`fully_async_and_staleness`）

- **所属 Domain**：`Domain 02 · 异步调度、缓冲与长尾治理` · **跨仓覆盖**：`8/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/fully_async_and_staleness.json](raw/fully_async_and_staleness.json)
- **扩散基准**：Originator = `areal`（2025-05-28 [#52](https://github.com/areal-project/AReaL/pull/52)） · 1st→4th 扩散时滞 `144d` · 全量 `01_features` 主命中共 **550 条 PR**（`04_shortlist` 主命中 26 条，8/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. 异步调度框架与 Trainer 抽象解耦** | `verl` [#1769](https://github.com/verl-project/verl/pull/1769)、[#6710](https://github.com/verl-project/verl/pull/6710)、[#8625](https://github.com/verl-project/verl/pull/8625)<br>`areal` [#52](https://github.com/areal-project/AReaL/pull/52)、[#444](https://github.com/areal-project/AReaL/pull/444)<br>`slime` [#519](https://github.com/THUDM/slime/pull/519)、[#2410](https://github.com/THUDM/slime/pull/2410)、[#2474](https://github.com/THUDM/slime/pull/2474)<br>`skyrl` [#537](https://github.com/skyrl-project/SkyRL/pull/537)、[#579](https://github.com/skyrl-project/SkyRL/pull/579)<br>`nemo-rl` [#1098](https://github.com/NVIDIA-NeMo/RL/pull/1098)、[#3266](https://github.com/NVIDIA-NeMo/RL/pull/3266)、[#3773](https://github.com/NVIDIA-NeMo/RL/pull/3773) | MERGED | 把 staleness 控制从 workflow 执行剥离；统一 sync/async trainer 抽象；支持分布式全异步 rollout、straw 接入与 128K 长上下文 coding-agent RL |
| **2. Staleness 版本控流、丢弃窗口与严格 KV 界限** | `miles` [#958](https://github.com/radixark/miles/pull/958)、[#2030](https://github.com/radixark/miles/pull/2030)<br>`areal` [#1345](https://github.com/areal-project/AReaL/pull/1345)、[#1471](https://github.com/areal-project/AReaL/pull/1471)<br>`nemo-rl` [#2458](https://github.com/NVIDIA-NeMo/RL/pull/2458)、[#3582](https://github.com/NVIDIA-NeMo/RL/pull/3582)<br>`prime-rl` [#1677](https://github.com/PrimeIntellect-ai/prime-rl/pull/1677)、[#3313](https://github.com/PrimeIntellect-ai/prime-rl/pull/3313)、[#4253](https://github.com/PrimeIntellect-ai/prime-rl/pull/4253)、[#4836](https://github.com/PrimeIntellect-ai/prime-rl/pull/4836)、[#4935](https://github.com/PrimeIntellect-ai/prime-rl/pull/4935) [OPEN]、[#4719](https://github.com/PrimeIntellect-ai/prime-rl/pull/4719) [OPEN] | MERGED<br>OPEN | 引入 `max_staleness`、`strict_staleness` 与队列超时丢弃策略；新增 staleness 窗口和 ready-first 采样器；修复容错恢复或 DP 扩展导致的 staleness 容量虚高 |
| **3. 全异步下的指标对齐、权重快照与旁路评估** | `prime-rl` [#4295](https://github.com/PrimeIntellect-ai/prime-rl/pull/4295)、[#4743](https://github.com/PrimeIntellect-ai/prime-rl/pull/4743)<br>`miles` [#1740](https://github.com/radixark/miles/pull/1740)、[#4264](https://github.com/radixark/miles/pull/4264)、[#4267](https://github.com/radixark/miles/pull/4267)、[#3198](https://github.com/radixark/miles/pull/3198)<br>`relax` [#612](https://github.com/redai-studio/Relax/pull/612)<br>`skyrl` [#849](https://github.com/skyrl-project/SkyRL/pull/849) | MERGED | 按 staleness 分桶统计 mismatch KL；修正全异步微批 loss 归一化与 TIS 校正配置；支撑异步旁路 EvalFleet 与 output store 生命周期管理 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [Server Mode / 独立推理服务化](server_mode_rollout.md)**：共享 43 条核心 PR，代表如 `miles` [#1740](https://github.com/radixark/miles/pull/1740)、`verl` [#2981](https://github.com/verl-project/verl/pull/2981)（`fully async training` 配方）。
- **交叉 [独立异步缓冲队列（TransferQueue / ReplayBuffer）](transfer_queue_buffer.md)**：`verl` [#6710](https://github.com/verl-project/verl/pull/6710)、[#5031](https://github.com/verl-project/verl/pull/5031)（异步生产与消费靠队列和版本门控解耦）。
- **交叉 [外部 Agent Harness / 沙箱 / 工具环境](agent_sandbox_harness.md)**：`slime` [#2474](https://github.com/THUDM/slime/pull/2474)、`miles` [#4264](https://github.com/radixark/miles/pull/4264)（128K 长程工具调用下异步控流尤为关键）。
- **交叉 [长尾中断续跑（Partial Rollout / APRIL / Abort）](partial_rollout_abort.md)**：`skyrl` [#579](https://github.com/skyrl-project/SkyRL/pull/579)、`prime-rl` [#3313](https://github.com/PrimeIntellect-ai/prime-rl/pull/3313)（过期弃用与抢占续跑是一体两面）。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（8/9 仓合入，仅 `roll` 未检出）；现已建立精读草稿 [全异步解耦与 Staleness 控流](../../../mechanisms/fully-async-and-staleness/README.md)，对应阅读清单位置 06（`#6`）。
- 建议先看 `areal #444`（staleness 与 workflow 解耦）和 `prime-rl #3313 / #4836`（队列丢弃与 KV staleness 界限），再配合 [Transfer Queue 精读专题](../../../mechanisms/transfer-queue/README.md) 走通样本版本检查。
