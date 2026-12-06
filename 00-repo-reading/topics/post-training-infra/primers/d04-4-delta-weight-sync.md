# D04-4 · #21 增量/差分权重同步（Delta / DTE / DCS）

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-delta_incremental_weight_sync) · [阅读清单 #21](../current-reading-list.md#reading-21) · [L2 源码精读](../mechanisms/delta-weight-sync/README.md)

## 1. 最基本原理（白板层）

RL 训练步长很温和（学习率通常在 `1e-6` 量级），相邻两步之间 BF16 权重绝大多数比特纹丝不动，只有极小比例参数发生有效变化。推理端手里本来就有上一版完整基线 `W_t`，训练端不需要每步再搬一遍完整权重，只把变动的稀疏增量 `Δ = W_{t+1} - W_t`（索引 + 差值）发过去，接收端原地累加/覆写即可无损还原新权重。

## 2. 一张最小白板图

```text
全量同步：  训练端 ──传输 100% BF16 参数 (数十/上百 GB)──► 推理端

增量同步：  训练端 (W_{t+1} 对比 W_t) ──► 提取稀疏 Δ (仅传极少数变动位置+差值)
                                                 │
            推理端已有基线 W_t ◄─────────────────┘ 原地覆写/叠加 ──► 无损还原 W_{t+1}
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **训推异构并行拓扑的多维张量重映射**：训练端（TP+PP+EP）和推理端（更大 TP 或不同 EP）切法不同，差分稀疏下标必须准确重映射到各自物理卡切片，才能对齐“同一权重位置”。
2. **稀疏压缩/解包算子与 CUDA 异步流热切换**：计算差值、压缩传输、解压与原地覆写必须调整算子配合非阻塞 CUDA 流，避免读取旧权重的生成流和写入新权重的更新流踩踏。
3. **三时刻分离下的部分失败恢复**：区分“差分已发布”“主机 checkpoint 已重建”“推理 GPU 已切换”；如果只有部分 rank 更新成功或节点掉队，继续发下一版前必须核对各 rank 实际基线并决策续传或回退全量同步。

## 4. 已知锚点与证据边界

- **已有 L2 专题**：[Delta Weight Sync L2 专题](../mechanisms/delta-weight-sync/README.md) · [八大暗礁地图](../mechanisms/README.md)
- **代表框架与 PR 线索**：`slime` [#1806](https://github.com/THUDM/slime/pull/1806) · `miles` [#1235](https://github.com/radixark/miles/pull/1235) · `verl` [#6974](https://github.com/verl-project/verl/pull/6974) · `skyrl` [#1935](https://github.com/skyrl-project/SkyRL/pull/1935) · `areal` [#1623](https://github.com/areal-project/AReaL/pull/1623) · `nemo-rl` [#2444](https://github.com/NVIDIA-NeMo/RL/pull/2444) · `relax` [#410](https://github.com/redai-studio/Relax/issues/410)

> **证据边界**：本卡为 L1 白板原理，固定提交源码核对见上方 L2 专题，本卡不计为个人已掌握。
