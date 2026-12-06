# D01-2 · Rollout 投机解码 / MTP 加速

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-speculative_decoding_rollout)

## 1. 最基本原理（白板层）

大模型自回归生成是一个字一个字蹦的，每吐 1 个 token 都要把整张模型权重从 HBM 搬进计算单元一次，耗时极高且 GPU 算力大量闲置。**投机解码 / MTP** 用小草稿模型或模型自带的多步预测头（MTP）一次猜出后续几个 token，再让主模型**一次前向并行验算**：全猜对就一次收下多个 token，猜错则从分叉处回退重写，数学上保采样分布不变却显著降低 rollout 延迟。

## 2. 一张最小白板图

```text
普通解码：     前向1(读全权重)→t1 ──► 前向2(读全权重)→t2 ──► 前向3(读全权重)→t3
投机/MTP：     草稿头连猜 [t1, t2, t3]
                     │
                     ▼
               主模型 1 次并行验证前向 ──► 猜对 t1,t2 一次收下 2 枚；t3 不通过从此处重采
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **精确采样 logprob 保留与复现重放**：投机验证过程中的拒绝采样改写与实际接受 token 序列必须精准传给训练端，否则训练算出的重要度比值与采样分布对齐全会漂移。
2. **草稿头 / MTP 随主策略同步演进**：主模型不断被 RL 权重更新，如果 MTP 头或草稿模型不跟随更新，后期接受率暴跌，加速反而变成负优化。
3. **长轨迹高并发调度与显存平衡**：多轮并发长输出下，投机树验证与额外草稿权重/KV 会挤占推理显存，需要在吞吐、批次大小与加速比之间动态权衡。

## 4. 已知锚点与证据边界

- **本地检索与报告**：[跨仓集体核心机制盘点](../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [共性 vs 分叉报告 §一](../snapshots/2026-12-04/runs/v1-baseline/comparison/05_convergence_vs_divergence.md)
- **代表框架与 PR 线索**：`slime` [#204](https://github.com/THUDM/slime/pull/204) · `verl` [#4936](https://github.com/verl-project/verl/pull/4936) · `nemo-rl` [#1785](https://github.com/NVIDIA-NeMo/RL/pull/1785) · `miles` [#619](https://github.com/radixark/miles/pull/619) · `skyrl` [#1832](https://github.com/skyrl-project/SkyRL/pull/1832) · `prime-rl` [#4466](https://github.com/PrimeIntellect-ai/prime-rl/pull/4466)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
