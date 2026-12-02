# Topic 02 · 并行训练 / 序列并行（SP）

[Picotron 阅读路线](../../../README.md) · [Step 004 · 张量并行](../01-tensor-parallel/steps/step-004-tensor-parallel/README.md) · [上一专题 · 专家并行](../05-expert-parallel/README.md)

**[Step 012 · 同一个 TP 组怎样按序列保存激活？](steps/step-012-sequence-parallel/README.md)**　跟同一条序列里的 E 走过一个稠密 MLP。进入投影时两张卡都需要 E，离开投影时只需一张卡保留完整的 E。对照 Megatron Core 0.19.2 的两处通信，看清这个变化怎样发生。

与 Context Parallel 对读时，可以问「为了算 E，另一张卡要交出什么？」Step 009 的 Ring Attention 需要历史位置的 K/V。Step 012 的上投影需要 E 自己的输入向量，下投影需要两份权重分片对 E 的输出贡献。SP 复用已有的 TP 组。[Step 009 · Ring Attention 前向](../04-context-parallel/steps/step-009-context-parallel-forward/README.md)
