# D05-4 · Megatron-Bridge 统一桥接 + QSA / Chunked Loss

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-megatron_bridge_unified_adapter)

## 1. 最基本原理（白板层）

RL 框架训练侧常用 Megatron-Core 榨干吞吐，但模型发布格式是 HuggingFace，推理侧 SGLang/vLLM 吃的也是 HF 命名规范——手写权重互转脚本极易因模型改版而崩；同时长上下文训练下稠密注意力与长尾损失极占显存。**Megatron-Bridge** 提供统一的自动化双向权重格式与切分桥接层，再叠加 **QSA 稀疏注意力** 和 **Chunked Loss（分块算损）** 把超长轨迹训练的显存峰值压下来。

## 2. 一张最小白板图

```text
HuggingFace 检查点/命名规范  ◄════[ Megatron-Bridge 统一映射 & 切分转换 ]════►  Megatron-Core (TP/PP/EP)
                                                                                 ├─ QSA 稀疏注意力（降长程算力）
                                                                                 └─ Chunked Loss（分块算损降峰值）
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **新 MoE / 混合注意力架构的键值零遗漏映射**：Qwen3.5、DeepSeek 等模型含融合 QKV、门控投影、共享/路由专家和混合线性注意力（GDN/MLA），桥接映射稍有偏差就会静默训偏。
2. **免落盘内存直转同步推理引擎**：离线转换可以写磁盘，RL 在线训练每步都要在显存/内存里把 Megatron 分片重映射成 HF 逻辑张量并按 SGLang/vLLM 布局直发，兼顾速度与显存上限。
3. **Chunked Loss 与 CP / 变长打包协同**：把长输出拆成多个小 chunk 算损失和梯度累积时，必须严格对齐 `cu_seqlens`、Context Parallel 分片边界与群体归一化分母。

## 4. 已知锚点与证据边界

- **本地检索底稿**：[无标签聚类发现主稿 §一](../snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md)
- **代表框架与 PR 线索**：`verl` [#4063](https://github.com/verl-project/verl/pull/4063) · `skyrl` [#2513](https://github.com/skyrl-project/SkyRL/pull/2513) · `nemo-rl` [#2188](https://github.com/NVIDIA-NeMo/RL/pull/2188) / [#2036](https://github.com/NVIDIA-NeMo/RL/pull/2036) · `relax` [#691](https://github.com/redai-studio/Relax/pull/691)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
