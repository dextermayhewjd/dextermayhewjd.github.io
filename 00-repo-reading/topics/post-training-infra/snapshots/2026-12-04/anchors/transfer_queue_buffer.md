> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [精读专题](../../../mechanisms/transfer-queue/README.md)

# PR 锚点 · 独立异步缓冲队列（TransferQueue / ReplayBuffer）（`transfer_queue_buffer`）

- **所属 Domain**：`Domain 02 · 异步调度、缓冲与长尾治理` · **跨仓覆盖**：`6/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/transfer_queue_buffer.json](raw/transfer_queue_buffer.json)
- **扩散基准**：Originator = `slime`（2025-07-21 [#86](https://github.com/THUDM/slime/pull/86)） · 1st→4th 扩散时滞 `294d` · 全量 `01_features` 主命中共 **299 条 PR**（`04_shortlist` 主命中 17 条，6/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. TransferQueue 流式队列与列式共享存储** | `verl` [#3649](https://github.com/verl-project/verl/pull/3649)、[#5401](https://github.com/verl-project/verl/pull/5401)、[#6710](https://github.com/verl-project/verl/pull/6710)、[#8578](https://github.com/verl-project/verl/pull/8578) [OPEN]<br>`nemo-rl` [#2439](https://github.com/NVIDIA-NeMo/RL/pull/2439)、[#2448](https://github.com/NVIDIA-NeMo/RL/pull/2448)<br>`relax` [#286](https://github.com/redai-studio/Relax/pull/286)、[#814](https://github.com/redai-studio/Relax/pull/814) | MERGED<br>OPEN | 独立流式数据管理（支持列式存储、NestedTensor 打包、跨 GRPO rollout 共享 prompt 预处理及 TransferQueue 读取与步骤清理重叠） |
| **2. RDMA / NIXL 高速数据面分片传输** | `relax` [#256](https://github.com/redai-studio/Relax/pull/256)<br>`nemo-rl` [#4539](https://github.com/NVIDIA-NeMo/RL/pull/4539) | MERGED | 缓冲队列对接 RDMA 与纯 NIXL 数据面，减少大轨迹批在 CPU/Ray Object Store 间的拷贝开销 |
| **3. Rollout Buffer / DataBuffer 与动态批策略** | `slime` [#86](https://github.com/THUDM/slime/pull/86)、[#87](https://github.com/THUDM/slime/pull/87)、[#110](https://github.com/THUDM/slime/pull/110)、[#328](https://github.com/THUDM/slime/pull/328)<br>`miles` [#3476](https://github.com/radixark/miles/pull/3476)、[#3575](https://github.com/radixark/miles/pull/3575)、[#5061](https://github.com/radixark/miles/pull/5061) [OPEN] | MERGED<br>OPEN | 独立 rollout buffer 示例与反压消费（`--dynamic-global-batch-steps` 与 executor 配置解耦） |
| **4. 队列驱动 R3 / TIS / Replay 与内存保护（含未合入线索）** | `skyrl` [#145](https://github.com/skyrl-project/SkyRL/pull/145)、[#1273](https://github.com/skyrl-project/SkyRL/pull/1273)、[#2235](https://github.com/skyrl-project/SkyRL/pull/2235)、[#1908](https://github.com/skyrl-project/SkyRL/pull/1908)<br>`prime-rl` [#1284](https://github.com/PrimeIntellect-ai/prime-rl/pull/1284) / [#2332](https://github.com/PrimeIntellect-ai/prime-rl/pull/2332) / [#2796](https://github.com/PrimeIntellect-ai/prime-rl/pull/2796) / [#2941](https://github.com/PrimeIntellect-ai/prime-rl/pull/2941) [CLOSED] | MERGED<br>CLOSED | 通过缓冲数据流承载 TIS 校正与 R3 `routed_experts` 打包对齐；Prime-RL 曾探索有界内存 ReplayBuffer 与重查回放（未合入主线） |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [全异步解耦与 Staleness 控流](fully_async_and_staleness.md)**：`verl` [#6710](https://github.com/verl-project/verl/pull/6710)（统一 sync/async 调度抽象）、`skyrl` [#2483](https://github.com/skyrl-project/SkyRL/pull/2483)（随队列传递采样支持集 CSR）。
- **交叉 [NIXL / CUDA IPC / P2P 零拷贝权重传输](nixl_ipc_p2p_weight_sync.md)**：`nemo-rl` [#4539](https://github.com/NVIDIA-NeMo/RL/pull/4539)（NIXL 数据面与权重/checkpoint 共用高速传输原语）。
- **交叉 [VLM / Omni 全模态 RL 训练闭环](multimodal_vlm_omni_rl.md)**：`relax` [#761](https://github.com/redai-studio/Relax/pull/761)、`nemo-rl` [#4429](https://github.com/NVIDIA-NeMo/RL/pull/4429)（缓冲队列承载多模态特征与环境任务集）。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（6/9 仓合入），已落地精读专题 [mechanisms/transfer-queue/README.md](../../../mechanisms/transfer-queue/README.md)（含四类实现与九仓固定版本报告）。
- 对应阅读清单位置 08（`#8`），建议沿“完成组缓冲与反压”和“任务领取与重试”两条局部线配合 `verl #5401`、`relax #256` 对照读通。
