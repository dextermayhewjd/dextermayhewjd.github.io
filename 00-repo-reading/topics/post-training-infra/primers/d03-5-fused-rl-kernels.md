# D03-5 · RL 专用融合 Kernel（Fused Logprob / MoE Overlap / NVFP4）

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-fused_rl_kernels)

## 1. 最基本原理（白板层）

大模型词表动辄十几万（`V ≈ 150K`），RL 训练每一步都要算全词表的 `logprob`、熵（entropy）和 KL 散度。如果按常规 PyTorch 写法先把完整 logits `[B, S, V]` 物化到显存再做 softmax，十几 GB 显存瞬间炸穿且大量时间耗在 HBM 读写上。**RL 专用融合 Kernel**（Triton / TileLang / CUDA）在片上分块把最后线性投影和损失归约一次算完，只吐标量/目标 token 概率，彻底省掉巨型中间 logits 张量。

## 2. 一张最小白板图

```text
普通 PyTorch：  hidden [B,S,H] ──► lm_head ──► 完整 logits [B,S,V] (巨型显存易 OOM) ──► softmax / KL
专用融合 Kernel：hidden [B,S,H] ──► [片上 SRAM 分块乘 lm_head + Online Softmax + Logprob/Entropy] ──► 直接出标量
                                    ▲ 绝不把完整 [B,S,V] 物化回 HBM 显存
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **序列并行 / 梯度累积融合下的数值精确性**：分块在线归约（Online Softmax）加上 FP16/BF16 反向梯度累积，极易在极小概率处引入与标准前向微小的数值差，影响训推对齐。
2. **SM100 NVFP4 往返量化与确定性 Attention/Top-K**：除线性损失外，RL 框架还围绕 Blackwell 原生低精度、确定性门控 Top-K 和 MoE 通信计算重叠定制专门算子，弥补通用底座空白。
3. **跨硬件架构维护独立 Kernel 层的负担**：Triton / TileLang / CUDA 算子高度耦合特定 GPU 架构与编译器版本，必须配套完善的精度单测与非融合回退路径。

## 4. 已知锚点与证据边界

- **本地检索底稿**：[Mega Kernel 与 RL 专用融合 Kernel 调研](../snapshots/2026-12-04/searches/2026-12-04-mega-kernel-and-fused-ops.md)
- **代表框架与 PR 线索**：`verl` [#8654](https://github.com/verl-project/verl/pull/8654) / [#8096](https://github.com/verl-project/verl/pull/8096) · `miles` [#3741](https://github.com/radixark/miles/pull/3741) / [#3606](https://github.com/radixark/miles/pull/3606) / [#4026](https://github.com/radixark/miles/pull/4026) · `nemo-rl` [#5514](https://github.com/NVIDIA-NeMo/RL/pull/5514) · `slime` [#2383](https://github.com/THUDM/slime/pull/2383) · `prime-rl` [#3651](https://github.com/PrimeIntellect-ai/prime-rl/pull/3651) · `skyrl` [#2685](https://github.com/skyrl-project/SkyRL/pull/2685) / [#691](https://github.com/skyrl-project/SkyRL/pull/691)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
