# D02-1 · #6 全异步解耦与 Staleness 控流

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-fully_async_and_staleness) · [阅读清单 #6](../current-reading-list.md#reading-6)

## 1. 最基本原理（白板层）

同步 RL 必须等最慢那条轨迹生成完才能一起反向更新，训推互相干等。**全异步解耦**让 rollout 持续采样、trainer 独立流水线训练，中间不再同步卡死；但样本一旦在路上放久了就会变成旧策略（比如 `v7` 产的数据到 `v10` 才消费），所以必须给样本标上策略版本号并用 **Staleness 控流**限制最大版本差 `max_staleness`，防止严重 off-policy 数据把策略训崩。

## 2. 一张最小白板图

```text
Rollout 端（持续生成）                      Trainer 端（持续更新权重）
  v7 样本产出一组 ──► 队列排队（训练已升至 v10）──► 核对版本差 Δ = 10 - 7 = 3
                                                       ├─ Δ <= max_staleness → 收下训练
                                                       └─ Δ >  max_staleness → 丢弃/触发限流
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **接纳前限流 vs 消费时丢弃**：只在消费端丢弃过旧样本虽安全但白烧前面采样算力；必须在提交任务前限制在途并发数（`in-flight cap`），让产出速率匹配消费速率。
2. **按策略版本步数计而非按秒计**：同样的等待时间里，训练快可能跨 3 个版本、训练慢跨 0 个版本；高长尾任务往往跑到一半刚要交回就已经超限过期。
3. **与权重发布窗口及分布校正协同**：异步流水线下，一条多轮轨迹内部可能跨越两个策略版本（需要与 Partial Rollout / TIS 截断重要性采样联合收口）。

## 4. 已知锚点与证据边界

- **本地地图与底稿**：[八大暗礁地图](../mechanisms/README.md) · [跨仓集体核心机制盘点](../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)
- **代表框架与 PR 线索**：`areal` [#52](https://github.com/areal-project/AReaL/pull/52) / [#444](https://github.com/areal-project/AReaL/pull/444) · `verl` [#1769](https://github.com/verl-project/verl/pull/1769) · `slime` [#519](https://github.com/THUDM/slime/pull/519) · `skyrl` [#537](https://github.com/skyrl-project/SkyRL/pull/537) · `prime-rl` [#1677](https://github.com/PrimeIntellect-ai/prime-rl/pull/1677) / [#3313](https://github.com/PrimeIntellect-ai/prime-rl/pull/3313) · `miles` [#958](https://github.com/radixark/miles/pull/958) · `relax` [#612](https://github.com/redai-studio/Relax/pull/612)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
