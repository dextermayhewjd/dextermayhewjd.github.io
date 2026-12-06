# D05-1 · FSDP2 / TorchTitan / DTensor 现代 PyTorch 后端

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-fsdp2_torchtitan_backend)

## 1. 最基本原理（白板层）

Megatron-Core 性能极强，但每次 HuggingFace 开源一个新模型架构（比如新版 MoE 或 VLM），都要重写大量专有并行层，维护极重。**FSDP2 / TorchTitan / DTensor** 用 PyTorch 原生 `DTensor`（分布式张量）和多维 `DeviceMesh` 统一表达 TP / FSDP / CP / EP 并行切分——新模型只要基于标准 PyTorch 写法即可快速插进分布式训练，大幅压低框架适配成本。

## 2. 一张最小白板图

```text
传统 Megatron：HF 新模型 ──► 人工重写一套专有并行模型层 ──► 接入 RL 训练
现代 PyTorch： HF 模型  ──► 统一注入 DTensor + DeviceMesh(TP/FSDP/CP/EP) ──► 直接跑 RL 训练
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **DTensor 分片权重在线同步给 SGLang/vLLM**：训练侧参数是按多维 Mesh 切碎的 `DTensor`，推送给推理引擎前必须高效 `full_tensor()` 聚合或按推理端布局在线重分片并防止峰值 OOM。
2. **超大 MoE 与超长序列的通信重叠与碎片治理**：FSDP2 `per-parameter` 切分在 64K 长轨迹与大规模 EP 下，异步 AllGather/ReduceScatter 重叠调度和激活值重计算需要精细调优才追得上 Megatron。
3. **双后端统一引擎接口**：同一框架往往同时支持 Megatron 和 FSDP2 两套训练后端，控制面需要在底层切分完全不同时向上暴露统一的训练/同步原语。

## 4. 已知锚点与证据边界

- **本地底稿与报告**：[跨仓集体核心机制盘点](../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [共性 vs 分叉报告 §一](../snapshots/2026-12-04/runs/v1-baseline/comparison/05_convergence_vs_divergence.md)
- **代表框架与 PR 线索**：`verl` [#1026](https://github.com/verl-project/verl/pull/1026) · `nemo-rl` [#289](https://github.com/NVIDIA-NeMo/RL/pull/289) · `prime-rl` [#433](https://github.com/PrimeIntellect-ai/prime-rl/pull/433) · `slime` [#448](https://github.com/THUDM/slime/pull/448) · `miles` [#8](https://github.com/radixark/miles/pull/8) · `areal` [#799](https://github.com/areal-project/AReaL/pull/799) · `roll` [#353](https://github.com/alibaba/ROLL/pull/353) · `skyrl` [#1331](https://github.com/skyrl-project/SkyRL/pull/1331)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
