# D03-3 · #19 MoE 路由重放（R2 / R3）

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-moe_routing_replay_r2_r3) · [阅读清单 #19](../current-reading-list.md#reading-19)

## 1. 最基本原理（白板层）

混合专家模型（MoE）每一层只挑得分最高的 Top-K 个专家来算。哪怕推理侧和训练侧**权重完全相同**，只要由于 Batch 大小不同、融合算子浮点舍入顺序或 FP8 精度导致某个边界 token 的门控分差了 `1e-4`，选出的专家就可能瞬间换人——整条轨迹前向激活路线一换，训推 logprob 直接跳崖，RL 极易训崩。**路由重放**把前向选中哪些专家编号录下来，后续训练前向强制按原索引重放这些专家，锁死计算路径。

## 2. 一张最小白板图

```text
不重放：  采样时 Gate(x) → [专家 3, 专家 7]  vs  训练时浮点微差 → [专家 3, 专家 11]（离散翻转，概率跳变）

路由重放：采样/首轮前向录下路由索引路由表 router_ids = [3, 7]
                │
                ▼ 训练引擎前向直接注入 router_ids 跳过重选（R2 用训练录的，R3 用 rollout 录的）
          训练前向严格走同一组专家 [专家 3, 专家 7]
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **R2 与 R3 路线选型分清**：R2 重放训练引擎（如参考/Actor 首轮前向）录下的路由，R3 直接把 rollout 推理引擎实际走过的路由传过来重放；各自解决不同阶段的路由抖动。
2. **序列打包、重排与 EP/CP 并行后的索引对齐**：训练端把样本拆进微批次并做 Remove Padding 打包重排后，每一枚 token 在每一层的专家索引必须严丝合缝跟着原 token 移动，少对齐 1 位就会把别条样本的专家塞进来。
3. **长序列全层路由记录的显存与通信开销**：64K 上下文乘以几十层 MoE，逐 token 录下专家索引和传输回训练端本身也会带来不可忽视的内存和总线压力。

## 4. 已知锚点与证据边界

- **本地地图与底稿**：[八大暗礁地图](../mechanisms/README.md) · [跨仓集体核心机制盘点](../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)
- **代表框架与 PR 线索**：`slime` [#387](https://github.com/THUDM/slime/pull/387) · `miles` [#486](https://github.com/radixark/miles/pull/486) · `verl` [#4973](https://github.com/verl-project/verl/pull/4973) · `areal` [#884](https://github.com/areal-project/AReaL/pull/884) · `skyrl` [#1273](https://github.com/skyrl-project/SkyRL/pull/1273) · `nemo-rl` [#2915](https://github.com/NVIDIA-NeMo/RL/pull/2915) · `relax` [#518](https://github.com/redai-studio/Relax/pull/518)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
