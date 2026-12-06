# D03-4 · #9 训推分布对齐（Mismatch / TIS / MIS / TOP）

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-train_infer_mismatch_tis_top) · [阅读清单 #9](../current-reading-list.md#reading-9)

## 1. 最基本原理（白板层）

哪怕模型权重丝毫没变，推理引擎（如 SGLang/vLLM TP）和训练引擎（如 Megatron/FSDP2）用的算子核、张量切分和 Batch 形状不同，双方算出的逐 token `logprob` 仍然存在细微数值偏移；一旦遇到低概率长尾 token 放大成极端比值，梯度立刻爆炸。**训推分布对齐**一方面持续监控对账两端 `logprob` 偏差，另一方面在训练损失里引入截断重要性采样（TIS / MIS / TOP），把失真过大的权重压住或屏蔽。

## 2. 一张最小白板图

```text
同一 token t：
  推理采样算得 π_infer(t)   vs   训练前向重算得 π_train(t)
                                      │
                                      ▼
  对账计算比值 r = π_train(t) / π_infer(t)
    ├─ 正常小偏移：乘入截断权重 min(r, C)（TIS/MIS/TOP，稳住梯度方差）
    └─ 极端暴涨异常：报警排查是版本过期、TITO 错位，还是后端算子 Bug
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **异常概率比的归因排查顺序**：见到 `logprob` 对不上，必须先查策略版本号（是否异步陈旧）、再查 token 与 `loss_mask` 对齐（TITO/打包有无错位），最后才定位同版本下的后端算子精度差——归因错直接改算法反而掩盖 Bug。
2. **截断阈值与方差/偏差权衡**：截断上限 `C` 设太紧会把有效更新全砍偏（有偏），设太松遇到少数异常 token 照样炸梯度（高方差），还需区分 sequence-level 与 token-level 截断形式。
3. **叠加 MoE、FP8 与投机解码时的复合偏移**：单一优化引入的数值微差在千卡长轨迹多轮累乘后放大，通常需要路由重放、量化对齐和 TIS 联动兜底。

## 4. 已知锚点与证据边界

- **本地地图与底稿**：[八大暗礁地图](../mechanisms/README.md) · [跨仓集体核心机制盘点](../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)
- **代表框架与 PR 线索**：`skyrl` [#145](https://github.com/skyrl-project/SkyRL/pull/145) · `verl` [#2953](https://github.com/verl-project/verl/pull/2953) / [#3984](https://github.com/verl-project/verl/pull/3984) · `nemo-rl` [#1348](https://github.com/NVIDIA-NeMo/RL/pull/1348) · `slime` [#690](https://github.com/THUDM/slime/pull/690) · `areal` [#930](https://github.com/areal-project/AReaL/pull/930)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
