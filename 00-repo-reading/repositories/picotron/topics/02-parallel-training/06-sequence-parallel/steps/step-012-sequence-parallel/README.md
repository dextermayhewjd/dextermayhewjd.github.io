# Step 012 · Sequence Parallel：为什么每张卡只留一半位置，LayerNorm 仍能算对？

Step 004 里，两张卡各持一份 MLP 权重。对于同一个位置 E，两卡的下投影贡献要逐坐标相加，才能得到完整的输出行。现在接着问：**既然加完以后两卡拿到的是同一行，后续的 LayerNorm 有必要在两卡上各算一遍吗？** [回看 Step 004](../../../01-tensor-parallel/steps/step-004-tensor-parallel/README.md) · [上一章 Step 011](../../../05-expert-parallel/steps/step-011-expert-parallel-forward/README.md)

```text
      读图准备  LayerNorm 的公式与三种通信的输出矩阵
1     章首    普通 TP 和 TP＋SP，每张卡各保存几行？
2     章中    一块包含完整特征的矩阵，能独立算出什么？
  2.1         只看 E：四个输入特征怎样变成四个输出特征？
  2.2         同一个 E，为什么前一次要加，后一次只要拼？
3     章末    沿同一个 E，重走一次求和、归一化和收齐
```

## 读图准备 · 一行怎样归一化，通信后矩阵在哪里？

本例用一条样本的八个位置 A–H，每个位置有四个隐藏特征。矩阵形状写成 `[位置数, 特征数]`，省略大小为 1 的 batch 维。

**LayerNorm 的计算。** 设 `Y[i,j]` 是位置 i 的第 j 个输入特征，H 是隐藏宽度（本例 H = 4）。固定 i，横着读完这一行：

```text
行均值       μᵢ  = (1/H) × Σₖ Y[i,k]
行方差       σᵢ² = (1/H) × Σₖ (Y[i,k] − μᵢ)²
输出第 j 格  U[i,j] = γ[j] × (Y[i,j] − μᵢ) / √(σᵢ² + ε) + β[j]
```

两处求和的 k 都只遍历该行的 H 个特征。γ、β 是逐特征的缩放和平移参数，ε 是很小的正数。一张卡只要持有完整的一行，就有计算该行均值、方差和输出所需的全部输入值。

**三种通信各交付什么矩阵？** 设两卡的下投影贡献为 `P₀`、`P₁`，求和得到 `Y = P₀ + P₁`，逐行归一化得到 `U`。表中前两行是同一起点的两种选择；第三行接在 SP 的本地 LayerNorm 之后。

| 通信原语 | 两卡各自提供什么 | rank 0 得到 | rank 1 得到 |
| --- | --- | --- | --- |
| 普通 TP · `all-reduce(SUM)` | `P₀[8,4]` 和 `P₁[8,4]`，对应坐标相加 | `Y[A–H]`，8 × 4 | `Y[A–H]`，8 × 4 |
| TP＋SP · `reduce-scatter(SUM)` | 同样的两份贡献，求和后按行分段 | `Y[A–D]`，4 × 4 | `Y[E–H]`，4 × 4 |
| TP＋SP · `all-gather` | `U[A–D]` 和 `U[E–H]`，沿位置维拼接 | `U[A–H]`，8 × 4 | `U[A–H]`，8 × 4 |

---

## 1. 章首 · 开启 SP 后，哪一段变了？

同一个样本 A–H，同两张卡，每个位置有四个隐藏特征。图中省略残差等中间操作。`P₀`、`P₁` 是两份下投影贡献，`Y` 是求和后的完整输出，`U` 是逐行归一化后的结果。

```text
                       普通 TP                           TP + SP
                       rank 0          rank 1            rank 0          rank 1
下投影算完             P₀[A–H]         P₁[A–H]           P₀[A–H]         P₁[A–H]
                       8 行局部贡献    8 行局部贡献      8 行局部贡献    8 行局部贡献

合成完整输出           ─── all-reduce(SUM) ───           ── reduce-scatter(SUM) ──
                       Y[A–H]          Y[A–H]            Y[A–D]          Y[E–H]
                       8 行            8 行              4 行            4 行

逐行 LayerNorm         处理 8 行       处理 8 行         处理 4 行       处理 4 行

下一次 TP 投影前       两卡已经各有全部输出行            all-gather 收齐归一化后的行
                       U[A–H]          U[A–H]            U[A–H]          U[A–H]
```

只看中间两行。普通 TP 下，两卡都保存 E，也都给 E 做一次 LayerNorm。开启 SP 后，E 的完整输出行交给 rank 1，只有 rank 1 给它做归一化。这一段每卡持有的激活从八行降到四行，两边使用的权重分片相同。

---

## 2. 章中 · 怎样切矩阵，才能让每块独立做 LayerNorm？

从章首的「逐行 LayerNorm」进入。此时求和已经完成。下面把两卡持有的数据放在一起画，以便看清切口。每行是一个位置，每列是一个隐藏特征，点号表示省略的数值。

```text
                   已求和的 Y                       本地计算               输出 U
                   特征 0   1   2   3
            A           ·   ·   ·   ·   ┐
            B           ·   ·   ·   ·   │ rank 0
            C           ·   ·   ·   ·   │ 四个完整位置   ── LayerNorm ──→  U[A–D]
            D           ·   ·   ·   ·   ┘
                   ──────────────────     ← 沿序列切，切口在两行之间
            E           1   3   2   4   ┐
            F           ·   ·   ·   ·   │ rank 1
            G           ·   ·   ·   ·   │ 四个完整位置   ── LayerNorm ──→  U[E–H]
            H           ·   ·   ·   ·   ┘
```

切开后，rank 1 看不到 A–D，却能横着读完 E 的四个特征。接下来用这四个数检验：算 E 时，有哪一步需要其他行？

### 2.1　只看 E：四个输入特征怎样变成四个输出特征？

<details open>
<summary>从一个输出格子 U[E,0] 算到完整的一行 U[E]</summary>

`Y[E,j]` 是 E 的第 j 个输入特征，`U[E,j]` 是同一位置归一化后的输出特征。j 从 0 开始。四个输出格子共用 E 这一行的均值和方差。

```text
输入 Y[E]      [1, 3, 2, 4]

均值 μ_E       (1 + 3 + 2 + 4) / 4                          = 2.5
方差 σ²_E      ((1−2.5)² + (3−2.5)² + (2−2.5)² + (4−2.5)²) / 4 = 1.25

第 j 格输出    U[E,j] = γ[j] × (Y[E,j] − μ_E) / √(σ²_E + ε) + β[j]

放大第 0 格    取 γ = 1、β = 0，ε 为很小的正数
               Y[E,0] = 1  →  减去均值：−1.5  →  除以 √(1.25 + ε)  →  U[E,0] ≈ −1.34

整行输出       U[E] ≈ [−1.34, 0.45, −0.45, 1.34]
```

γ 和 β 是每个特征的可学习缩放和平移参数，ε 用来避免除零。沿公式从头读到尾，连同在 rank 1 的 F 都没用到。**只要持有 E 的完整特征，就能独立算完 E。** 如果切口落在 E 的第二、第三个特征之间，每卡单看自己的两个数，就连 E 的均值都算不全。

因此，上下两块可以分别做 LayerNorm，再按原行序拼回：

```text
concat(LayerNorm(Y[A–D]), LayerNorm(Y[E–H])) = LayerNorm(Y[A–H])
```

</details>

---

### 2.2　同一个 E，为什么前一次要加，后一次只要拼？

先问一句：**眼前缺的是 E 的一部分数值，还是缺已经算好的 E 这一整行？** 顺着右列读到 LayerNorm，再跟着结果回到左列。

```text
                              rank 0                         rank 1
① 下投影刚算完                P₀[E] = [1,0,2,0]              P₁[E] = [0,3,0,4]
                              两边都有四个数，各自只算了每个坐标的一部分
                                         │
                              reduce-scatter(SUM) · 对应坐标相加，按行交付
                                         ↓
② 完整输入 Y 在哪？           持有 Y[A–D]                    持有 Y[E–H]
                                                            Y[E] = [1,3,2,4]
                                                                 ↓
③ 本地 LayerNorm              算完 U[A–D]                    算完 U[E–H]
                                                            U[E] ≈ [−1.34,0.45,−0.45,1.34]
                                         │
                              all-gather · 按行拼接，保留每行数值
                                         ↓
④ 下一次 TP 投影前            持有 U[A–H]                    持有 U[A–H]
                              现在也能读 U[E]                仍能读到同一行 U[E]
```

**① → ②，缺的是贡献。** 只看 E 的第一个特征：rank 0 算出 1，rank 1 算出 0，完整值要算 `1 + 0 = 1`。其余三个坐标也这样相加。E 位于后四行，所以 `reduce-scatter` 把完整的 `Y[E]` 交给 rank 1。它现在可以直接做 §2.1 的计算。

**③ → ④，缺的是输入行。** 此时 E 的第一个输出特征已经是 −1.34。rank 0 要用自己的投影权重处理 E，需要读到这个 −1.34。`all-gather` 把 rank 1 的后四行接到 rank 0 的前四行后面，两卡得到同样的八行。传过去的 −1.34 仍然是 −1.34。

<details>
<summary>对照 Megatron 源码：图里的两次交接在哪里？</summary>

① → ② 在下投影的 `RowParallelLinear.forward` 中执行。`output_parallel` 是当前卡对所有位置的局部贡献。[规约并按行分片](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/tensor_parallel/layers.py#L1351-L1367)

```python
output_ = reduce_scatter_to_sequence_parallel_region(
    output_parallel, group=self.tp_group
)
```

③ → ④ 在下一次列并行投影的乘法前执行。`input` 是本卡已经归一化的四行，`total_input` 是投影权重要读取的八行。[收齐投影输入](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/tensor_parallel/layers.py#L517-L528)

```python
dist_all_gather_func(all_gather_buffer, input, group=tp_group)
total_input = all_gather_buffer
```

</details>

<details>
<summary>源码回查 · FC1、FC2 与这一段通信有什么关系？</summary>

FC1 是上投影，FC2 是下投影。当前段的两份贡献来自上一个 MLP 的 FC2；收齐的八行可以交给下一次列并行投影。若要复习贡献是怎样算出的，沿用 Step 004 的分块乘法即可：`P₀ = H₀ @ W₀ᵀ`，`P₁ = H₁ @ W₁ᵀ`，两块对相同输出坐标的贡献相加得到 `Y`。[MLP 的投影定义][mlp] · [下投影本地乘法][row]

</details>

---

## 3. 章末 · 回到 E，它在哪一步需要两张卡？

```text
                       普通 TP                         TP + SP
                       rank 0       rank 1              rank 0       rank 1
下投影对 E 的贡献      P₀[E]        P₁[E]               P₀[E]        P₁[E]
求和后持有 E           Y[E]         Y[E]                ·            Y[E]
本地归一化 E           U[E]         U[E]                ·            U[E]
下一次投影读取 E       U[E]         U[E]                U[E]         U[E]
```

两边算出了相同的 `U[E]`。右边只在需要同一行配合两份投影权重时，让两卡都持有它。在中间的 LayerNorm 阶段，一张卡持有一份完整的 E 就够了。

本章沿 Megatron Core 0.19.2 的原生可训练 TP 线性层阅读，取 TP = 2、batch size = 1，数值用于手算。[阅读范围](01-scope.md) · [带读记录](flow.md) · [专题入口](../../README.md)

[mlp]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/mlp.py#L206-L246
[row]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/tensor_parallel/layers.py#L1324-L1350
