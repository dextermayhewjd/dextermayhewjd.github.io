# D04-2 · FP8 / NVFP4 / QAT 训推低精度闭环

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-fp8_fp4_qat_low_precision)

## 1. 最基本原理（白板层）

推理引擎常用 FP8 或 NVFP4 压低显存、翻倍吐字速度，但如果只有推理端自己私下对训练权重做一次后量化，两边的权重与激活舍入分布立刻分裂——采样出的轨迹对训练端来说变成隐性 off-policy，极易把 RL 训崩。**低精度闭环**不走“单边量化”，而是**由训练端按约定的量化格式和缩放因子（scale）导出（或结合 QAT 量化感知训练），隔离 Router/Norm 等敏感层，再让推理端原样加载同一份低精度表示**。

## 2. 一张最小白板图

```text
单边量化（易训崩）：  训练端 BF16 ──► 推理端私下量化成 FP8 ──► 两端算出的分布漂移分裂

低精度闭环（对齐）：  训练端（BF16/QAT，Router/Norm 留高精度）──导出权重 + scale + 布局──► 推理端原样加载 FP8/NVFP4
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **权重与 `scale` / 布局 / 版本的原子切换**：热更新时如果把重量矩阵换成了 `v2`，但部分分块的量化 `scale` 还沿用 `v1`，模型照样能吐出 token 不会崩溃，生成概率却已经彻底歪掉。
2. **多卡分块量化边界与异构切分对齐**：块级缩放（block-wise scaling，如 FP8 128×128 块或 NVFP4 微块）在训练 TP/EP 到推理 TP 之间在线重排时，绝不能把同一个缩放块切裂。
3. **跨代际 GPU 数值行为差异**：Hopper 与 Blackwell 的 FP8/NVFP4 底层算子舍入与累积规则不同，还常需结合融合算子和 TIS 才能在长程任务上训稳。

## 4. 已知锚点与证据边界

- **本地地图与底稿**：[八大暗礁地图](../mechanisms/README.md) · [跨仓集体核心机制盘点](../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)
- **代表框架与 PR 线索**：`skyrl` [#169](https://github.com/skyrl-project/SkyRL/pull/169) · `nemo-rl` [#543](https://github.com/NVIDIA-NeMo/RL/pull/543) · `slime` [#561](https://github.com/THUDM/slime/pull/561) · `verl` [#3519](https://github.com/verl-project/verl/pull/3519) / [#7971](https://github.com/verl-project/verl/pull/7971) / [#8287](https://github.com/verl-project/verl/pull/8287) · `miles` [#383](https://github.com/radixark/miles/pull/383) · `prime-rl` [#1909](https://github.com/PrimeIntellect-ai/prime-rl/pull/1909)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
