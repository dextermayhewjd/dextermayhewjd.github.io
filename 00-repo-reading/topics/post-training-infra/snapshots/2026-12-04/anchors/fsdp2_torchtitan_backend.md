> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md)

# PR 锚点 · FSDP2 / TorchTitan / DTensor 现代 PyTorch 后端（`fsdp2_torchtitan_backend`）

- **所属 Domain**：`Domain 05 · 执行引擎、资源拓扑与服务化` · **跨仓覆盖**：`8/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/fsdp2_torchtitan_backend.json](raw/fsdp2_torchtitan_backend.json)
- **扩散基准**：Originator = `verl`（2025-05-02 [#1026](https://github.com/verl-project/verl/pull/1026)） · 1st→4th 扩散时滞 `160d` · 全量 `01_features` 主命中共 **405 条 PR**（`04_shortlist` 主命中 20 条，8/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. FSDP2 / TorchTitan / Archon / Automodel 后端重构与接入** | `verl` [#1026](https://github.com/verl-project/verl/pull/1026)、[#4211](https://github.com/verl-project/verl/pull/4211)、[#4882](https://github.com/verl-project/verl/pull/4882)、[#5051](https://github.com/verl-project/verl/pull/5051)<br>`miles` [#3171](https://github.com/radixark/miles/pull/3171)<br>`areal` [#799](https://github.com/areal-project/AReaL/pull/799)、[#1029](https://github.com/areal-project/AReaL/pull/1029)<br>`skyrl` [#1659](https://github.com/skyrl-project/SkyRL/pull/1659)<br>`nemo-rl` [#289](https://github.com/NVIDIA-NeMo/RL/pull/289)、[#794](https://github.com/NVIDIA-NeMo/RL/pull/794)、[#4198](https://github.com/NVIDIA-NeMo/RL/pull/4198)、[#4277](https://github.com/NVIDIA-NeMo/RL/pull/4277)、[#4282](https://github.com/NVIDIA-NeMo/RL/pull/4282) | MERGED | 淘汰 legacy FSDP1/DTensor v1，统一为 FSDP2 + DTensor + TorchTitan / Archon / Automodel ModelEngine 抽象 |
| **2. DTensor / DeviceMesh 切分、MoE EP 与 True On-Policy 对齐** | `slime` [#357](https://github.com/THUDM/slime/pull/357)、[#448](https://github.com/THUDM/slime/pull/448)、[#617](https://github.com/THUDM/slime/pull/617)、[#906](https://github.com/THUDM/slime/pull/906)、[#915](https://github.com/THUDM/slime/pull/915)、[#917](https://github.com/THUDM/slime/pull/917)、[#934](https://github.com/THUDM/slime/pull/934)、[#1001](https://github.com/THUDM/slime/pull/1001)<br>`miles` [#8](https://github.com/radixark/miles/pull/8)、[#1469](https://github.com/radixark/miles/pull/1469)、[#4957](https://github.com/radixark/miles/pull/4957)<br>`prime-rl` [#433](https://github.com/PrimeIntellect-ai/prime-rl/pull/433)、[#650](https://github.com/PrimeIntellect-ai/prime-rl/pull/650)、[#2035](https://github.com/PrimeIntellect-ai/prime-rl/pull/2035)、[#2911](https://github.com/PrimeIntellect-ai/prime-rl/pull/2911)、[#3737](https://github.com/PrimeIntellect-ai/prime-rl/pull/3737)<br>`areal` [#1015](https://github.com/areal-project/AReaL/pull/1015) [OPEN]、[#1365](https://github.com/areal-project/AReaL/pull/1365) [OPEN]<br>`skyrl` [#1331](https://github.com/skyrl-project/SkyRL/pull/1331)、[#1298](https://github.com/skyrl-project/SkyRL/pull/1298) [OPEN]、[#1370](https://github.com/skyrl-project/SkyRL/pull/1370) [OPEN]、[#2088](https://github.com/skyrl-project/SkyRL/pull/2088) [OPEN]、[#2576](https://github.com/skyrl-project/SkyRL/pull/2576) [OPEN] | MERGED<br>OPEN | 修复空 DeviceMesh 与 Embedding/Router-Gate DTensor hooks 误切分；支持 Rank-0 broadcast 加载、EP 梯度裁剪与 FSDP2 True On-Policy |
| **3. Chunked Loss / Fused LM Head / MFU 与 Profiling 观测** | `verl` [#8096](https://github.com/verl-project/verl/pull/8096)、[#8968](https://github.com/verl-project/verl/pull/8968)<br>`prime-rl` [#3673](https://github.com/PrimeIntellect-ai/prime-rl/pull/3673)、[#3840](https://github.com/PrimeIntellect-ai/prime-rl/pull/3840)、[#3766](https://github.com/PrimeIntellect-ai/prime-rl/pull/3766) [OPEN]<br>`skyrl` [#1750](https://github.com/skyrl-project/SkyRL/pull/1750)、[#2614](https://github.com/skyrl-project/SkyRL/pull/2614)<br>`nemo-rl` [#487](https://github.com/NVIDIA-NeMo/RL/pull/487) | MERGED<br>OPEN | 模块化替换 forward monkey patch，使 fused LM heads / chunked loss 走通 FSDP2 hooks；对齐 TorchTitan 口径计算 MFU |
| **4. 多硬件平台扩展（Cloud TPU / Ascend NPU / Intel XPU）** | `verl` [#8155](https://github.com/verl-project/verl/pull/8155)<br>`miles` [#4209](https://github.com/radixark/miles/pull/4209)、[#4213](https://github.com/radixark/miles/pull/4213)、[#4589](https://github.com/radixark/miles/pull/4589)、[#4703](https://github.com/radixark/miles/pull/4703)<br>`roll` [#353](https://github.com/alibaba/ROLL/pull/353)、[#441](https://github.com/alibaba/ROLL/pull/441)、[#451](https://github.com/alibaba/ROLL/pull/451)、[#524](https://github.com/alibaba/ROLL/pull/524) [OPEN]、[#526](https://github.com/alibaba/ROLL/pull/526) [OPEN]、[#530](https://github.com/alibaba/ROLL/pull/530) [OPEN]<br>`skyrl` [#2591](https://github.com/skyrl-project/SkyRL/pull/2591) [OPEN] | MERGED<br>OPEN | 抽象设备平台层后，将 FSDP2 / TorchTitan 训练环扩展至 TPU（torch_tpu / ICI sync）、华为 Ascend NPU 与 Intel XPU |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [VLM / Omni 全模态 RL 训练闭环](multimodal_vlm_omni_rl.md)**：共享 18 条 PR（如 `verl` [#8968](https://github.com/verl-project/verl/pull/8968)、[#8096](https://github.com/verl-project/verl/pull/8096)、`nemo-rl` [#712](https://github.com/NVIDIA-NeMo/RL/pull/712)、`skyrl` [#1331](https://github.com/skyrl-project/SkyRL/pull/1331)），解决多模态输入与 fused head 在 FSDP2 下的 sharding 兼容性。
- **交叉 [NIXL / CUDA IPC / P2P 零拷贝权重传输](nixl_ipc_p2p_weight_sync.md)**：共享 15 条 PR（如 `verl` [#6974](https://github.com/verl-project/verl/pull/6974) 配合新 ModelEngine/FSDP2 接口传输分片权重）。
- **交叉 [Remove Padding / 变长序列打包](sequence_packing_varlen.md)**：共享 12 条 PR（如 `miles` [#4957](https://github.com/radixark/miles/pull/4957)、`nemo-rl` [#704](https://github.com/NVIDIA-NeMo/RL/pull/704)、[#3320](https://github.com/NVIDIA-NeMo/RL/pull/3320) 在 FSDP+EP+PP+CP 下做变长序列打包）。
- **交叉 [LoRA 在线发布 / Multi-LoRA RL](lora_online_serving_rl.md)**：`miles` [#4608](https://github.com/radixark/miles/pull/4608)、[#4762](https://github.com/radixark/miles/pull/4762) [OPEN]、`prime-rl` [#2035](https://github.com/PrimeIntellect-ai/prime-rl/pull/2035)、`skyrl` [#2576](https://github.com/skyrl-project/SkyRL/pull/2576) [OPEN]（DTensor 切分与 Multi-LoRA 分组专家兼容）。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（8/9 仓合入，仅 `relax` 未检出 FSDP2 主线 PR，偏向 Megatron/FSDP），暂未建独立 `mechanisms/` 精读专题。
- 在当前岗位阅读清单之外可作为执行后端参考；若排查 FSDP2 + DTensor hook 或 TPU/NPU 后端适配问题，建议从 `verl #5051`、`areal #799`（Archon Engine）与 `slime #917/#906/#934` 系列切入。
