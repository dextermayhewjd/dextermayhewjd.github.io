> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [精读专题](../../../mechanisms/delta-weight-sync/README.md)

# PR 锚点 · 增量/差分权重同步（Delta / DTE / DCS）（`delta_incremental_weight_sync`）

- **所属 Domain**：`Domain 04 · 权重同步与低精度闭环` · **跨仓覆盖**：`5/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/delta_incremental_weight_sync.json](raw/delta_incremental_weight_sync.json)
- **扩散基准**：Originator = `slime`（2026-05-26 [#1806](https://github.com/THUDM/slime/pull/1806)） · 1st→4th 扩散时滞 **64d** · 全量 `01_features` 主命中共 **58 条 PR**（`04_shortlist` 主命中 8 条，5/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. 稀疏/分片差分同步（Disk + NCCL）** | `slime` [#1806](https://github.com/THUDM/slime/pull/1806)、[#2089](https://github.com/THUDM/slime/pull/2089)<br>`verl` [#6974](https://github.com/verl-project/verl/pull/6974)、[#7144](https://github.com/verl-project/verl/pull/7144)、[#7181](https://github.com/verl-project/verl/pull/7181)、[#7227](https://github.com/verl-project/verl/pull/7227)<br>`miles` [#1235](https://github.com/radixark/miles/pull/1235)、[#4998](https://github.com/radixark/miles/pull/4998)<br>`skyrl` [#1935](https://github.com/skyrl-project/SkyRL/pull/1935)、[#2834](https://github.com/skyrl-project/SkyRL/pull/2834)<br>`prime-rl` [#3881](https://github.com/PrimeIntellect-ai/prime-rl/pull/3881) [OPEN] | MERGED<br>OPEN | 在非共置训推分离场景下只传变化的稀疏参数（经共享磁盘或分片 NCCL 传输，在 Megatron-Bridge `TP+EP` 与 FSDP/vLLM 间映射并支持后台 32 worker 并发上传与波浪式重载） |
| **2. 基线校验、Canonical 布局约束与 Checkpoint 容错** | `miles` [#2692](https://github.com/radixark/miles/pull/2692)、[#3425](https://github.com/radixark/miles/pull/3425)、[#5091](https://github.com/radixark/miles/pull/5091)<br>`slime` [#2444](https://github.com/THUDM/slime/pull/2444) | MERGED | 拒绝非标准（noncanonical）张量字节布局；从训练 checkpoint 恢复时禁止盲目走 disk-delta 防基线断链；支撑 Megatron 手动重启后保留服务端状态 |
| **3. AdamW / DTE 差分解耦与 LoRA 增量同步** | `areal` [#1623](https://github.com/areal-project/AReaL/pull/1623)、[#1233](https://github.com/areal-project/AReaL/pull/1233) [OPEN]<br>`relax` [#485](https://github.com/redai-studio/Relax/pull/485)、[#184](https://github.com/redai-studio/Relax/pull/184) [CLOSED] | MERGED<br>OPEN<br>CLOSED | 分离式 AdamW delta 权重传输；尝试 FSDP + SGLang 磁盘级 LoRA 增量同步与 DCS 专家导出恢复 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [NIXL / CUDA IPC / P2P 零拷贝权重传输](nixl_ipc_p2p_weight_sync.md)**：`verl` [#6974](https://github.com/verl-project/verl/pull/6974)、[#8780](https://github.com/verl-project/verl/pull/8780)（增量编码算法与 NIXL/NCCL/Disk 传输通道分层组合）。
- **交叉 [Server Mode / 独立推理服务化](server_mode_rollout.md)**：`verl` [#7227](https://github.com/verl-project/verl/pull/7227)、[#8780](https://github.com/verl-project/verl/pull/8780)（独立常驻 vLLM 消费分片增量权重）。
- **交叉 [FP8 / NVFP4 / QAT 训推低精度闭环](fp8_fp4_qat_low_precision.md)**：`slime` [#2089](https://github.com/THUDM/slime/pull/2089)（低精度表示与字节级差异同步的格式对齐）。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（5/9 仓合入，扩散时滞仅 64 天），已落地精读专题 [mechanisms/delta-weight-sync/README.md](../../../mechanisms/delta-weight-sync/README.md)（包含 9 仓固定版本源码报告与 Relax 复现规划）。
- 对应阅读清单位置 19（`#21`），可重点结合 `miles #3425 / #5091` 加固“基线一致性检查”和“Canonical 字节布局校验”的实感。
