> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md)

# PR 锚点 · NIXL / CUDA IPC / P2P 零拷贝权重传输（`nixl_ipc_p2p_weight_sync`）

- **所属 Domain**：`Domain 04 · 权重同步与低精度闭环` · **跨仓覆盖**：`8/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/nixl_ipc_p2p_weight_sync.json](raw/nixl_ipc_p2p_weight_sync.json)
- **扩散基准**：Originator = `skyrl`（2025-11-07 [#635](https://github.com/skyrl-project/SkyRL/pull/635)） · 1st→4th 扩散时滞 `145d` · 全量 `01_features` 主命中共 **422 条 PR**（`04_shortlist` 主命中 24 条，8/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. 单机共置 CUDA IPC 零拷贝同步与泄漏修复** | `skyrl` [#635](https://github.com/skyrl-project/SkyRL/pull/635)<br>`slime` [#1731](https://github.com/THUDM/slime/pull/1731)<br>`areal` [#1310](https://github.com/areal-project/AReaL/pull/1310)、[#1361](https://github.com/areal-project/AReaL/pull/1361) [OPEN]<br>`relax` [#465](https://github.com/redai-studio/Relax/pull/465)、[#626](https://github.com/redai-studio/Relax/pull/626) | MERGED<br>OPEN | 在同卡/同节点共置训练与推理间通过 CUDA IPC 直接共享 GPU 权重指针（免经主机内存），重叠 Actor 备份并修复 IPC handle 缓存泄漏 |
| **2. NIXL / RDMA / Mooncake 跨节点分片点对点传输** | `verl` [#5031](https://github.com/verl-project/verl/pull/5031)、[#8395](https://github.com/verl-project/verl/pull/8395)<br>`nemo-rl` [#2608](https://github.com/NVIDIA-NeMo/RL/pull/2608)、[#4539](https://github.com/NVIDIA-NeMo/RL/pull/4539)、[#3294](https://github.com/NVIDIA-NeMo/RL/pull/3294)<br>`miles` [#591](https://github.com/radixark/miles/pull/591)、[#781](https://github.com/radixark/miles/pull/781)<br>`slime` [#2088](https://github.com/THUDM/slime/pull/2088)、[#1972](https://github.com/THUDM/slime/pull/1972)<br>`skyrl` [#2090](https://github.com/skyrl-project/SkyRL/pull/2090)、[#2142](https://github.com/skyrl-project/SkyRL/pull/2142)<br>`relax` [#256](https://github.com/redai-studio/Relax/pull/256)<br>`roll` [#469](https://github.com/alibaba/ROLL/pull/469) [OPEN] | MERGED<br>OPEN | 抽象 CheckpointEngine 接口并落地 `sharded_nixl` / `sharded RDT` / RDMA P2P / Mooncake 传输，无需训练侧先做全节点 `all-gather` |
| **3. 推理侧生命周期接管、分片重映射与架构演进** | `verl` [#8780](https://github.com/verl-project/verl/pull/8780)<br>`miles` [#1861](https://github.com/radixark/miles/pull/1861)<br>`prime-rl` [#2883](https://github.com/PrimeIntellect-ai/prime-rl/pull/2883)、[#4575](https://github.com/PrimeIntellect-ai/prime-rl/pull/4575)、[#4791](https://github.com/PrimeIntellect-ai/prime-rl/pull/4791)<br>`relax` [#619](https://github.com/redai-studio/Relax/pull/619) [OPEN]、[#765](https://github.com/redai-studio/Relax/pull/765) [OPEN] | MERGED<br>OPEN | 通过 vLLM reload 生命周期接管 refit、移除入侵式权重补丁；处理 TP/EP 异构重分片映射；Prime-RL 接入 Mooncake 后转向更轻的权重通道 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [Server Mode / 独立推理服务化](server_mode_rollout.md)**：共享 36 条核心 PR，如 `verl` [#8395](https://github.com/verl-project/verl/pull/8395)、[#8780](https://github.com/verl-project/verl/pull/8780)（独立推理服务化倒逼去 all-gather 的分片 NIXL refit）。
- **交叉 [FP8 / NVFP4 / QAT 训推低精度闭环](fp8_fp4_qat_low_precision.md)**：`verl` [#8395](https://github.com/verl-project/verl/pull/8395)、`nemo-rl` [#3294](https://github.com/NVIDIA-NeMo/RL/pull/3294)（MXFP8/FP8 refit 同步传输开销优化）。
- **交叉 [推理路由演进：PD 分离 / Dynamo / 自适应并发](pd_disaggregation_and_routing.md)**：`verl` [#6243](https://github.com/verl-project/verl/pull/6243)、`prime-rl` [#4575](https://github.com/PrimeIntellect-ai/prime-rl/pull/4575)（NIXL/Mooncake 兼任 KV 缓存与权重传输数据面）。
- **交叉 [增量/差分权重同步](delta_incremental_weight_sync.md)**：`verl` [#6974](https://github.com/verl-project/verl/pull/6974)（分片增量与底层传输通道正交组合）。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（8/9 仓合入，仅 `roll` 仍停留在 `OPEN` PR `#469`）；目前尚未建立 `mechanisms/` 精读专题，对应全表 Domain 04 第 1 项。
- 推荐结合已建的 [Delta Weight Sync 精读专题](../../../mechanisms/delta-weight-sync/README.md)，优先核对 `verl #8395`（`sharded_nixl` 去 all-gather）与 `areal #1310`（CUDA IPC 零拷贝）。
