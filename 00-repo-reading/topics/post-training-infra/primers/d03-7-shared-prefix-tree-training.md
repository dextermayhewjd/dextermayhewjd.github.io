# D03-7 · Shared-Prefix Packing / Tree Training（共享前缀树状训练）

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-shared_prefix_tree_training)

## 1. 最基本原理（白板层）

GRPO 等算法通常针对同一道长达几万 token 的题（或共同的前几轮工具交互）采样一组 `G = 8` 条甚至更多条回复。普通打包把 8 条轨迹拼在一起时，同一份 32K 的共享题面要在训练端前向、反向各硬算 8 遍。**共享前缀树状训练（Shared-Prefix / Tree Training）**把整组轨迹压成一棵前缀树：共同前缀只在内存和计算里放 **1 份**，后面各分支通过自定义**树形 Attention Mask** 只回看自己的祖先前缀、绝不跨分支偷看，大幅压低训练 FLOPs 与显存。

## 2. 一张最小白板图

```text
普通变长打包（前缀算 G 次）：[ P(32K), 分支A ] [ P(32K), 分支B ] ...（重复计算 G-1 遍 P）

树状前缀打包（前缀只算 1 次）：
               ┌── 分支 A（mask 只见自身与 P，不可见 B/C）
  [ 共享前缀 P ]┼── 分支 B（mask 只见自身与 P，不可见 A/C）
               └── 分支 C ...
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **树形掩码与高效注意力算子融合**：FlashAttention / FlexAttention 习惯按一维区间 `cu_seqlens` 做分块优化；不规则树拓扑既要保证零分支泄露，又要保持高 Tensor Core 利用率。
2. **多子树共享祖先的梯度去重与归约**：公共前缀节点在前向只算一次，反向时有多条子路径回传梯度；若前缀里包含多轮分支生成 token（如树搜索路径），还必须叠加节点级 `loss_mask` 去重防止对同一段重复计权。
3. **与 Context Parallel 及异步批次编排耦合**：单棵大树跨卡做序列并行切分、或与普通无公共前缀样本混拼装箱时，图结构切分与负载均衡实现极其复杂。

## 4. 已知锚点与证据边界

- **本地检索底稿**：[无标签聚类发现主稿 §一](../snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md)
- **代表框架与 PR 线索**：`verl` [#8300](https://github.com/verl-project/verl/pull/8300) · `areal` [#804](https://github.com/areal-project/AReaL/pull/804)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
