# D03-1 · #18 Remove Padding / 变长序列打包

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-sequence_packing_varlen) · [阅读清单 #18](../current-reading-list.md#reading-18)

## 1. 最基本原理（白板层）

多轮 Agent 轨迹长度相差极大：一条 2 轮只有 500 token，另一条 20 轮长达 64K。如果按传统矩形 Batch 对齐补零（Padding），90% 显存和算力都在算无效的 `0`。**Remove Padding / 变长序列打包**把多条长度不一的样本去掉空白紧挨着拼成一条连续长序列，同时附一张边界偏移表（`cu_seqlens`），告诉 Attention 算子每条样本从哪开始到哪结束，做到互不越界偷看却吃满 GPU 利用率。

## 2. 一张最小白板图

```text
传统 Padding（大量无效 0）：  [ 样本 A (500)  | pad pad ... pad (63.5K 个 0) ]
                             [ 样本 B (64K)                               ]

Remove Padding 紧拼一维流：  [ 样本 A (500) | 样本 B (64K) | 样本 C (2K) ]
  附带 cu_seqlens 边界表：    [ 0,           500,          64500,       66500 ]
                              ▲ Attention 只允许各段内部互看，绝不跨样本泄露
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **边界错位“静默污染”不报错**：如果打包后 `cu_seqlens` 或位置 ID 错偏 1 位，训练照常跑完不会崩溃，却悄悄让样本 B 看见了样本 A 的结尾、甚至把 tool 输出 `loss_mask` 对歪到下一条样本。
2. **叠加 Context Parallel（Ulysses / Ring-Attn）跨卡切分**：超长打包序列跨多张卡切分后，每个 CP rank 仍必须持有同一套样本边界和精确匹配的 `loss_mask` 切片，极易在边界跨卡处写错 loss 归一化分母。
3. **动态装箱均衡与长尾**：如果某几条超长样本和大量短样本装箱不均，不同微批次（micro-batch）计算量相差数倍，仍会形成数据并行卡间的等待长尾。

## 4. 已知锚点与证据边界

- **本地地图与底稿**：[八大暗礁地图](../mechanisms/README.md) · [跨仓集体核心机制盘点](../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)
- **代表框架与 PR 线索**：`verl` [#118](https://github.com/verl-project/verl/pull/118) · `prime-rl` [#185](https://github.com/PrimeIntellect-ai/prime-rl/pull/185) · `nemo-rl` [#381](https://github.com/NVIDIA-NeMo/RL/pull/381) · `skyrl` [#274](https://github.com/skyrl-project/SkyRL/pull/274) · `miles` [#221](https://github.com/radixark/miles/pull/221) · `slime` [#890](https://github.com/THUDM/slime/pull/890) · `roll` [#295](https://github.com/alibaba/ROLL/pull/295) · `areal` [#786](https://github.com/areal-project/AReaL/pull/786)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
