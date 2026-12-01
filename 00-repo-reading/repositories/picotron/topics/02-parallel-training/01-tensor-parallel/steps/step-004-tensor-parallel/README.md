# Step 4 · 同一个 TP 组的两个 rank 怎样切分 MLP 权重？

**Topic 02 · 并行训练 / 张量并行**　[八步路线](../../../../../README.md) · [上一章](../../../../01-training-basics/steps/step-003-dataloader/README.md) · [教程训练入口][train]

## 1. 章首 · 从 Step 03 的双列图进入 DecoderLayer

先沿用上一章的章末图。找到左右两列的 `DecoderLayer × N`，本章打开其中**同一层的同一个 MLP**。两边都处理同一批 token；Step 04 改动的是这一层里由谁持有哪些权重、输出在哪里合起来。[Step 03 的训练闭环](../../../../01-training-basics/steps/step-003-dataloader/README.md)

```text
torchrun                 rank 0 / GPU 0                 rank 1 / GPU 1                 Step 03
                              │                              │
进程组                   TP [0, 1] · DP [0]             TP [0, 1] · DP [1]
                              ↓                              ↓
开始一次更新             optimizer.zero_grad()          optimizer.zero_grad()
                              ↓                              ↓
  ┌ 取微批               batch = next(dataloader)       batch = next(dataloader)       每批 2 条，每条 4 个预测位置
  │ 模型输入             batch["input_ids"]             batch["input_ids"]
  │                           ↓                              ↓
  │ 完整 Llama           embedding                      embedding
  │                           ↓                              ↓
  │                      DecoderLayer × N               DecoderLayer × N
  │                           ↓                              ↓
  │                      final_norm → final_proj        final_norm → final_proj
  │                           ↓                              ↓
  │ 模型输出             logits                         logits
  │                           ↓                              ↓
  │ 计算损失             cross_entropy(logits,          cross_entropy(logits,
  │                        batch["target_ids"])           batch["target_ids"])
  │                           ↓                              ↓
  │ 反向传播             (mean_loss / 3).backward()     (mean_loss / 3).backward()
  └ 参数梯度             param.grad                     param.grad                     累积 3 个微批
                              ↓                              ↓
优化器更新               optimizer.step()               optimizer.step()               每个进程更新 1 次
                              ↓                              ↓
结果                     updated weights                updated weights
```

Step 02 已经给出了伙伴名单 `tp_group_ids=[0,1]` 和各自的位置 `tp_rank=0/1`。现在有两个不同的问题：**建模时，我留下哪一块权重？前向时，我需要和谁交换计算结果？** 下面沿用 TP=2、DP=PP=1；官方 Step 4 脚本开头的启动示例用 TP=4。[建模入口][train] · [并行层实现][tp]

## 2. 章中 · 两个 rank 怎样共同完成一次矩阵计算？

沿用 Step 03 的一个微批：**2 条样本，每条 4 个 token 位置**。假设进入 MLP 时，每个位置有 **2 个隐藏特征**。于是输入 `X` 的形状是 `[2,4,2]`：`X[0,0,:]` 取出第 0 条样本、第 0 个位置的两个特征。

为了在终端里画矩阵，把前两维合起来，写成 `X[8,2]`。**每行是一个 token 位置，每列是一个隐藏特征。** rank 0 和 rank 1 都有这完整的 8 行。接下来要追踪的是：两边拿到同一个 `X`，各自乘哪块权重，最终怎样得到与单卡相同的输出？

<details>
<summary>矩阵读图方法 · 形状、转置、逐元素乘法和分块</summary>

- `[8,2] @ [2,4] → [8,4]`：左矩阵的每一行与右矩阵的每一列做点积。
- `F.linear(X, W)`：本例没有 bias，计算式是 `X @ Wᵀ`。源码存储的 `W` 按 `[输出通道, 输入通道]` 排列。
- `G ⊙ U`：相同位置、相同通道上的两个数相乘，结果留在同一坐标。
- 分块矩阵乘法：可以把一个小矩阵看作一个“大元素”。分块边界对齐、块的形状相容时，仍按“块行乘块列”计算，并保留乘法顺序。

</details>

### 2.1 建模时：我的 rank 留下哪块权重？

设 MLP 的隐藏宽度为 2，中间通道数为 4。下面按 **Picotron 源码实际存储的权重**画。沿一行从左往右读，就能看见完整矩阵怎样分给两个 rank。

```text
                        切分前 · 单卡            切分后 · rank 0         切分后 · rank 1
输入 X                  X[8,2]                  完整 X[8,2]             完整 X[8,2]

W_up [4,2]              [ a  b ]  通道 0         [ a  b ]
                        [ c  d ]  通道 1         [ c  d ]
                        [ e  f ]  通道 2                                 [ e  f ]
                        [ g  h ]  通道 3                                 [ g  h ]
                                                前两行 [2,2]            后两行 [2,2]

W_gate [4,2]            另一份独立的权重         同样取前两行           同样取后两行

W_down [2,4]            [ p  q │ r  s ] 输出 0   [ p  q ]                [ r  s ]
                        [ t  u │ v  w ] 输出 1   [ t  u ]                [ v  w ]
                                                前两列 [2,2]            后两列 [2,2]
```

教程在 `apply_tensor_parallel()` 里用三行映射决定切法。[投影映射源码][tp]

```python
("mlp", "up_proj", "column"),
("mlp", "gate_proj", "column"),
("mlp", "down_proj", "row"),
```

对照主图，真正产生切口的是两个类里的 `torch.split`。下面按各自的源码位置摘录：

```python
# ColumnParallelLinear.reset_parameters()：up、gate 各自沿输出行切
weight_list = torch.split(master_weight, self.output_size_per_partition, dim=0)

# RowParallelLinear.reset_parameters()：down 沿输入列切
weight_list = torch.split(master_weight, self.input_size_per_partition, dim=1)

# 两种层都用组内编号选择本地参数
self.weight.data = weight_list[self.tp_rank].contiguous()
```

**为什么上投影叫 column，图里却切了行？** 看实际乘法就能对上：源码存的是 `W_up[4,2]`，每一行产生一个输出通道；右乘时用的是 `W_upᵀ[2,4]`。源码取 `W_up` 的前两行，等价于数学式里取 `W_upᵀ` 的前两列。两种画法都选中了输出通道 0、1。[列并行与行并行切片][tp]

### 2.2 前向时：同一个输入，两边各算出什么？

建模结束后，每个 rank 已经持有自己的权重分片。前向时，`up_proj` 和 `gate_proj` 都执行这行本地乘法。`input_parallel` 在前向中保留完整输入，`self.weight` 是 §2.1 选中的本地分片。[列并行前向源码][tp]

```python
output = F.linear(input_parallel, self.weight, self.bias)
```

先只看上投影。把右乘矩阵 `W_upᵀ` 写成左右两块 `[B₀ | B₁]`。左块对应通道 0、1，右块对应通道 2、3。

```text
切分前 · 单卡                          切分后 · 两个 rank

U = X @ [ B₀ | B₁ ]                   rank 0：U₀ = X @ B₀    [8,2]
                                      rank 1：U₁ = X @ B₁    [8,2]

同一个结果：X @ [ B₀ | B₁ ] = [ X @ B₀ | X @ B₁ ] = [ U₀ | U₁ ]
```

这就是“之后可以拼起来”的数学含义：`U₀` 和 `U₁` 分别是完整输出的左两列和右两列。教程让 `gate_proj` 沿同一条通道边界产生 `G₀`、`G₁`，所以门控也能各自在本地完成。实际 MLP 的调用关系只有一行。[MLP 前向源码][model]

```python
return self.down_proj(F.silu(self.gate_proj(x)) * self.up_proj(x))
```

```text
                         rank 0                         rank 1

上投影、门控输出         U₀、G₀，各为 [8,2]            U₁、G₁，各为 [8,2]
                              ↓                              ↓
逐元素乘法               H₀ = SiLU(G₀) ⊙ U₀            H₁ = SiLU(G₁) ⊙ U₁
                              ↓                              ↓
交给本地 down_proj       八个位置的通道 0、1            八个位置的通道 2、3
```

到这里，`H₀` 和 `H₁` 都是 `[8,2]`，**但两边第一列的含义不同**：`H₀` 的第一列是全局通道 0，`H₁` 的第一列是全局通道 2。数学上可以写 `H = [H₀ | H₁]`。实际运行时两块继续留在各自的 rank，直接进入下投影。

### 2.3 下投影时：为什么两边算完以后要加起来？

**把小矩阵当作“大元素”，照常做矩阵乘法。**

单卡的下投影是 `Y = H @ A`，其中 `A = W_downᵀ`。回看 §2.1 的主图：源码里的 `W_down[2,4]` 是左右切的。转置后，右乘矩阵 `A[4,2]` 就变成**上下两块**。前两行配 `H₀` 的两个通道，后两行配 `H₁` 的两个通道。

```text
中间结果 H：一个块行、两个块列          右乘矩阵 A：两个块行、一个块列

H = [ H₀ | H₁ ]                        A = ┌ A₀ ┐
                                          └ A₁ ┘
H₀、H₁ 各为 [8,2]                      A₀、A₁ 各为 [2,2]
```

像算两个普通向量的点积一样，**左边第一个块乘右边第一个块，左边第二个块乘右边第二个块，然后将两项相加**：

```text
切分前 · 单卡                            切分后 · 两个 rank

                      ┌ A₀ ┐             rank 0：P₀ = H₀ @ A₀   [8,2]
Y = [ H₀ | H₁ ]   @   ├────┤
                      └ A₁ ┘             rank 1：P₁ = H₁ @ A₁   [8,2]

同一个结果：Y = H₀ @ A₀ + H₁ @ A₁ = P₀ + P₁
```

**这一步改变了两边输出的含义。** 在 §2.2，`H₀` 和 `H₁` 的第一列是不同的中间通道。现在乘过 `A₀` 和 `A₁`，`P₀` 和 `P₁` 的第一列都在给**最终输出特征 0**贡献数值。于是 `P₀[0,0]` 和 `P₁[0,0]` 正好是同一个 token、同一个输出格子的两部分，可以相加。

**只取一个 token，手算这两个输出格子。** 假设该位置的四个中间值是 `[2,3,5,7]`：

```text
切分前 · 单卡                                切分后 · 两个 rank

右乘矩阵 A     ┌ 1  0 ┐                      rank 0 持有 [2,3] 和 A₀
               │ 2  1 │ A₀                   [2×1 + 3×2,  2×0 + 3×1] = [8,3]
               ├──────┤
               │ 3  1 │ A₁                   rank 1 持有 [5,7] 和 A₁
               └ 4  2 ┘                      [5×3 + 7×4,  5×1 + 7×2] = [43,19]

[2,3,5,7] @ A = [51,22]                     [8,3] + [43,19] = [51,22]
```

只看第一个格子就能核对。单卡做完整点积 `2×1 + 3×2 + 5×3 + 7×4 = 51`。rank 0 算前半段得到 8，rank 1 算后半段得到 43。代码里的通信就是把 8 + 43 加回这一格。第二个格子是 3 + 19 = 22，其余七个 token 位置遵循同一条规则。

源码与公式可以逐行对上。[下投影前向与 TP 组内求和][tp]

```python
output_parallel = F.linear(input, self.weight)  # 本地算 P₀ 或 P₁
output = Reduce.apply(output_parallel)          # 两边都得到 P₀ + P₁
```

`Reduce.forward()` 调用 `dist.all_reduce(..., op=dist.ReduceOp.SUM, group=tp_group)`。把结果还原到微批维度，两边都得到 `[2,4,2]` 的完整 MLP 输出，随后 `DecoderLayer` 将它加回残差。[返回 DecoderLayer 的位置][model]

## 3. 章末 · 把分片与求和放回训练循环

```text
torchrun                     rank 0 / GPU 0                 rank 1 / GPU 1
TP 成员 / 组内位置           [0, 1] / 0                     [0, 1] / 1
建模时替换投影               apply_tensor_parallel          apply_tensor_parallel
                                  ↓                              ↓
取微批与前向                 input_ids → embedding          input_ids → embedding
                                  ↓                              ↓
DecoderLayer · MLP           up/gate 通道 0、1              up/gate 通道 2、3
                             down_proj 局部贡献             down_proj 局部贡献
                                  └──────────→ TP 求和 ←──────────┘
                                  ↓                              ↓
回到层内残差                 完整 MLP 输出                  完整 MLP 输出
                                  ↓                              ↓
训练更新                     logits → loss → backward       logits → loss → backward
                             AdamW → updated weights        AdamW → updated weights
```

这张图展开了 MLP 的前向。沿实际映射表还可以定位注意力里的 Q/K/V 和输出投影、按词表切分的 embedding，以及会收齐 logits 的 `final_proj`。反向传播的通信入口在 `Copy.backward()` 等实现里。[完整映射与通信实现][tp]

**Megatron Core 0.19.2 对照**　沿同一个交接看它的 MLP：构造 `linear_fc1` 时设置 `gather_output=False`，构造 `linear_fc2` 时设置 `input_is_parallel=True`。这两个参数分别对应中间结果留在本地、下一次投影接收分片输入。[固定版本的 MLP 构造](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/mlp.py#L206-L237)

## 补充材料 · 复习时对照

| 计算 | 单卡 | TP=2 |
| --- | --- | --- |
| 上投影 | `U = X @ W_upᵀ` → [8,4] | `U₀ = X @ B₀`，`U₁ = X @ B₁`，各 [8,2] |
| 门控与逐元素乘法 | `H = SiLU(G) ⊙ U` → [8,4] | `H₀ = SiLU(G₀) ⊙ U₀`，`H₁ = SiLU(G₁) ⊙ U₁`，各 [8,2] |
| 下投影 | `Y = H @ W_downᵀ` → [8,2] | `P₀ = H₀ @ A₀`，`P₁ = H₁ @ A₁`，各 [8,2] |
| 完整输出 | 单卡持有 Y | TP 组逐元素求和，两个 rank 都持有 `Y = P₀ + P₁` |

再用一个容易心算的特例验证分块公式。仍取输入 `[2,3,5,7]`，这次选另一组下投影权重，两边的本地权重块都是 2×2 单位矩阵：

```text
                    rank 0               rank 1
本地输入            [2,3]                [5,7]
本地乘积            [2,3]                [5,7]
组内求和            [2,3] + [5,7] = [7,10]
```

两个例子用的是同一条分块公式。这里能直接看见逐位置求和；§2.3 的 `[51,22]` 则能追清每个部分积怎样从输入和权重算出来。

[本步带读记录](flow.md) · [八步路线](../../../../../README.md) · [下一章 · 数据并行的梯度同步](../../../02-data-parallel/steps/step-005-data-parallel-naive/README.md)

[train]: ../../../../../../../../../picotron_tutorial/step4_tensor_parallel/train.py
[model]: ../../../../../../../../../picotron_tutorial/step4_tensor_parallel/model.py
[tp]: ../../../../../../../../../picotron_tutorial/step4_tensor_parallel/tensor_parallel.py
