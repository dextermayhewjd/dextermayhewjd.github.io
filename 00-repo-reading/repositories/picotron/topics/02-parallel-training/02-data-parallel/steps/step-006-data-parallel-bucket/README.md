# Step 6 · 三个微批的梯度怎样攒进桶，再交给优化器？

**Topic 02 · 并行训练 / 数据并行**　[八步路线](../../../../../README.md) · [上一章](../step-005-data-parallel-naive/README.md) · [教程训练入口][train]

## 1. 章首 · 接回 Step 005 的同一个参数

先沿用上一章的章末图。找出第 0 层的 `up_proj.weight`，从它的 hook 一直读到 `optimizer.step()`。

```text
Step 005 · 纯数据并行
DP=2，TP=1，PP=1。每个 rank 取 1 个微批，做 1 次反向，然后更新参数。

                             rank 0                           rank 1
模型                         完整模型副本                     完整模型副本
                               ↓                                ↓
本地前向                     样本 A                           样本 B
                               ↓                                ↓
                             第 0 层                          第 0 层
                               ↓ A 的隐藏状态                   ↓ B 的隐藏状态
                             第 1 层及后续层                  第 1 层及后续层
                               ↓                                ↓
                             loss_A                           loss_B
                               ↓                                ↓
本地反向                     loss_A.backward()                loss_B.backward()
                               ↓                                ↓
跟住第 0 层的 W              W = up_proj.weight               W = up_proj.weight
W 的参数 hook 收到           grad_A(W)                        grad_B(W)
                               ↓                                ↓
两个 rank 各自调用           all_reduce(SUM, dp_group)        all_reduce(SUM, dp_group)
                               └─────── 同一次 DP 组归约 ───────┘
                               ↓                                ↓
调用返回后，各自持有         grad_A(W) + grad_B(W)            grad_A(W) + grad_B(W)
                               ↓                                ↓
各自在 hook 中除以 2         返回平均梯度                     返回平均梯度
                               ↓                                ↓
本次 backward 完成           W.grad = 平均梯度                W.grad = 平均梯度
                               ↓                                ↓
本地优化器                   optimizer.step() 更新 W          optimizer.step() 更新 W
                               ↓                                ↓
结果                         updated weights                  updated weights
```

现在把一次更新改成三个等大的微批。上一章 §2.4 中，第三次 hook 收到的是本次贡献 a₃，前两次的 a₁ + a₂ 已在本地。Step 006 的训练脚本把模型包装成 `DataParallelBucket(model)`。变化发生在同一段反向路径里：每个微批先往桶里累加，最后一个微批才允许桶开始通信。[训练循环与包装位置][train]

| 沿用的观察点 | Step 005 | Step 006 |
| --- | --- | --- |
| 第三次反向时，rank 0 给 W 贡献什么？ | hook 把 a₃ 交给归约 | 先把 a₃ 加进 W 的累计梯度，桶里对应位置已有 a₁ + a₂ + a₃ |
| 一次通信处理什么？ | 一个参数的梯度张量 | 整个桶，各参数占用各自的一段 |
| 优化器从哪里读？ | 参数的 `.grad` | 桶通信结束后，平均梯度交回各参数的 `.grad` |

## 2. 章中 · 跟着 W 走完三次反向与一次整桶归约

沿用 DP=2、TP=1、PP=1。A₁、A₂、A₃ 是 rank 0 先后取到的微批，B₁、B₂、B₃ 是 rank 1 的。小写 aᵢ、bᵢ 表示对应微批对 W 的梯度贡献，已包含本地平均 loss 除以 3 的缩放。图里只展开 W，一个桶里的其他参数也各自累积。[本地训练循环][train]

```text
rank 0                               rank 1                               | 一次参数更新
DataParallelBucket(model)            DataParallelBucket(model)            | 每个副本建桶，为 W 分配视图
optimizer.zero_grad()                optimizer.zero_grad()                | 开始本轮
A₁ → logits → loss/3 → backward      B₁ → logits → loss/3 → backward      | 第一个微批
W.main_grad = a₁                     W.main_grad = b₁
A₂ → logits → loss/3 → backward      B₂ → logits → loss/3 → backward      | 第二个微批
W.main_grad = a₁+a₂                  W.main_grad = b₁+b₂
A₃ → logits → loss/3 → backward      B₃ → logits → loss/3 → backward      | 最后一个微批
W.main_grad = a₁+a₂+a₃               W.main_grad = b₁+b₂+b₃               | 标记 W 就绪
             ↓                                    ↓
bucket.grad_data /= 2                bucket.grad_data /= 2                | 各自等到桶内参数全部就绪
all_reduce(bucket, async_op=True)    all_reduce(bucket, async_op=True)    | 同一次 DP 组归约，传入整桶梯度
             ↓                                    ↓
wait() → W.grad                      wait() → W.grad                      | 等待完成，按参数类型交回平均梯度
optimizer.step()                     optimizer.step()                     | updated weights
```

### 2.1 三次反向，梯度攒在哪里？

先跟住第 0 层的 `W = up_proj.weight`。第一次反向算出 a₁，参数 hook 执行两行：[参数 hook][dp]

```python
param.main_grad.add_(param.grad.data)
param.grad = None
```

读到第二行，先回看第一行：把 `W.grad` 设为 `None` 之前，a₁ 已经加进了 `W.main_grad`。第二次反向算出 a₂，再加到同一位置。沿着每一列往下读，就能看出第三次准备通信时到底攒了多少。

```text
                              rank 0 的 W.main_grad       rank 1 的 W.main_grad
第一个微批反向后               a₁                         b₁
第二个微批反向后               a₁ + a₂                    b₁ + b₂
第三个微批加入、通信前         a₁ + a₂ + a₃               b₁ + b₂ + b₃
```

Step 005 的 hook 接收本次传入的梯度；Step 006 的 hook 挂在梯度累积节点上，执行时可以从 `param.grad` 读到本次贡献。每次反向都执行上面的累加，只有最后一个微批才开启同步并标记 W 就绪。[hook 注册][dp] · [训练循环的同步开关][train]

### 2.2 W.main_grad 和桶是什么关系？

桶是 Step 006 新引入的。把时间拨回第一次反向之前：建模时，每个 rank 就已经建好了本地桶。桶里有一块连续的梯度缓冲区 `bucket.grad_data`，每个参数分到其中一段。借用 Step 004 的教学尺寸，假设这个桶只有以下两个参数，各占 8 格：

```text
本地桶的位置              [ 0  1  2  3  4  5  6  7 | 8  9 10 11 12 13 14 15 ]
                            up_proj 的 8 格          down_proj 的 8 格
从参数一侧访问这段存储      up_proj.weight.main_grad  down_proj.weight.main_grad
参数看到的形状              [4,2]                    [2,4]
```

这里的 **视图** 就是用参数原来的形状访问桶里的那段存储。源码记下每个参数的桶号、起点和终点，再用下面这行创建视图。[建桶与视图][dp]

```python
# BucketManager._get_view_from_tensor
return tensor[start:end].view(shape)
```

把 `up_proj.weight` 记作 W。桶是一排格子；W 看到的是其中前 8 格排成的 4 行 2 列。例如，`bucket.grad_data[3]` 和 `W.main_grad[1,1]` 都指向第 3 号格（从 0 编号）：

```text
                                       从桶读第 3 号格      从 W 读第 1 行第 1 列（从 0 编号）
初始值                                 0                    0
给 W.main_grad[1,1] 加 5 之后          5                    5
把 W.grad 设为 None 之后               5                    5
```

这里只有一份数值，两种索引访问同一个存储位置，这就是本例的**视图**。`W.grad` 是本次反向交来的梯度；把它设为 `None` 时，已经写进桶的 5 仍在。另一个参数 `down_proj.weight` 从第 8 号格开始写。

**有累计值，什么时候能通信？** 第一个微批过后，W 的区间已经有值，但还要接收后两个微批。等最后一个微批的贡献也写入，W 才标记就绪；如果同桶的另一个参数还没就绪，这个桶仍需等待。下一节看这两个参数何时能一起发出。

### 2.3 谁判断桶已经就绪？实际发送的是什么？

**谁判断？** 每个参数的 hook 报告自己就绪，由当前 rank 上的 `Bucket` 判断本桶的参数是否到齐。沿用 §2.2 的 W 和 V：前两个微批只往各自的 `main_grad` 累加；最后一个微批开启同步，hook 完成本次累加后，才调用 `bucket_manager.mark_param_as_ready(param)`。V 的 hook 传入 V，W 的 hook 传入 W。管理器找到它们所属的桶，桶执行下面三行：[参数 hook 与桶的就绪判断][dp]

```python
self.params_with_grad_ready.add(param)
if len(self.params_with_grad_ready) == len(self.params):
    self.sync_gradient()
```

`self.params` 是建桶时确定的成员 `{W, V}`。`self.params_with_grad_ready` 记录本轮已经报到的成员。假设两边都是 V 先就绪，rank 0 的 W 比 rank 1 的 W 更早到：

| 时刻 | rank 0 的本地桶 | rank 1 的本地桶 |
|---|---|---|
| 两边的 V 都已报到 | `{V}`，还差 W | `{V}`，还差 W |
| rank 0 的 W 到了 | `{V, W}`，还差 0 个，发起异步归约 | `{V}`，仍在等 W |
| rank 1 的 W 也到了 | 已发起归约，可以继续后续反向计算 | `{V, W}`，参加同一次归约 |

**实际发送什么？** 传给 `all_reduce` 的是整个本地桶的累计梯度 `self.grad_data`。W 和 V 各占一段，每段都已经包含三个微批的贡献。每个 rank 先将本地桶除以 DP 组大小，再发起异步求和。[Bucket.sync_gradient][dp]

```python
self.grad_data /= self.process_group_size
self.handle = dist.all_reduce(self.grad_data, group=self.process_group, async_op=True)
```

只看 W 的一个坐标。假设 rank 0 的三次贡献是 1、2、3，rank 1 的是 4、5、6，这些数已包含 loss 除以 3 的缩放。两个本地桶的这一格分别攒到 6 和 15。DP 组大小为 2，归约后两边这一格都是 `6/2 + 15/2 = 10.5`。V 的每个坐标也在同一次归约里与对方的对应坐标求平均。

**一个桶到齐时，其他桶可以继续算。** 假设桶 A 先就绪，桶 B 的梯度还在计算，时间从左向右读：

```text
时间      ─────────────────────────────────────────────────────────→
反向计算  [算完桶 A 所需的梯度] [继续算桶 B 所需的梯度]
DP 通信                       [归约桶 A ·········] [归约桶 B ···]
优化器                                                          ↑
                                                    等各桶完成，再更新
```

结合这张图，Step 006 有四个好处：

1. **保留所有微批的梯度贡献。** 每次反向都往 `main_grad` 累加，所以最后发送的 W 区间包含 `a₁ + a₂ + a₃`。
2. **省去发送前的临时拼接。** W 和 V 的 `main_grad` 已经是桶中各自区间的视图，桶就绪后可以直接通信。
3. **减少通信调用次数。** 同一个桶里的 W 和 V 共用一次 `all_reduce`；梯度元素总数相同。
4. **让通信与反向计算有机会重叠。** 桶 A 可以边传，桶 B 的梯度可以边算。代价是同桶的 W 先就绪时要等 V；若两者就绪时间相隔较远，分桶可能让 W 更早发出，但会多一次通信调用。

本桶参数到齐，决定**什么时候可以发**。§2.4 接着看：谁等待通信完成，让 AdamW **可以使用**平均梯度？

### 2.4 异步归约之后，AdamW 从哪里拿梯度？

最后一次反向里，第一个需要同步的参数 hook 登记一次 `_post_backward` 回调。反向收尾时，回调等待各桶的 handle 完成，再逐个把结果按参数类型写回 `p.grad`。下面摘出等待和交回的关键行。[DataParallelBucket._post_backward][dp]

```python
self.bucket_manager.wait()
# … 遍历可训练参数
p.grad = p.main_grad.to(p.dtype)
```

训练脚本接着执行 `optimizer.step()`。更新结束后，`model.reset()` 把桶里的梯度清零、清空就绪集合并重置 handle，下一轮第一个微批从零开始累加。[参数更新][train] · [Bucket.reset][dp]

## 3. 章末 · 把整桶归约放回一次参数更新

再沿章中同一张双列图读一遍。盯住 W 的一个坐标：先在本地连续写入三次，再随整桶跨 rank 求平均，最后由各自的 AdamW 使用。

```text
rank 0                               rank 1                               | 一次参数更新
DataParallelBucket(model)            DataParallelBucket(model)            | 每个副本建桶，为 W 分配视图
optimizer.zero_grad()                optimizer.zero_grad()                | 开始本轮
A₁ → logits → loss/3 → backward      B₁ → logits → loss/3 → backward      | 第一个微批
W.main_grad = a₁                     W.main_grad = b₁
A₂ → logits → loss/3 → backward      B₂ → logits → loss/3 → backward      | 第二个微批
W.main_grad = a₁+a₂                  W.main_grad = b₁+b₂
A₃ → logits → loss/3 → backward      B₃ → logits → loss/3 → backward      | 最后一个微批
W.main_grad = a₁+a₂+a₃               W.main_grad = b₁+b₂+b₃               | 标记 W 就绪
             ↓                                    ↓
bucket.grad_data /= 2                bucket.grad_data /= 2                | 各自等到桶内参数全部就绪
all_reduce(bucket, async_op=True)    all_reduce(bucket, async_op=True)    | 同一次 DP 组归约，传入整桶梯度
             ↓                                    ↓
wait() → W.grad                      wait() → W.grad                      | 等待完成，按参数类型交回平均梯度
optimizer.step()                     optimizer.step()                     | updated weights
model.reset()                        model.reset()                        | 清空桶，准备下一轮
```

回看 Step 005 §2.4 的问题，现在可以在图上指出 a₁ 的去向：从第一次反向直到通信开始，它一直保存在 W 对应的桶区间。

**接回 Step 004：当 TP=2、DP=2 时，一个梯度桶和谁归约？**

以 MLP 下投影为例，GPU 0、1 合作计算微批 A，GPU 2、3 合作计算微批 B。反向时，GPU 0 和 GPU 2 持有相同的权重分片 `W₀`，在 DP 组 `[0,2]` 内归约对应的桶；GPU 1 和 GPU 3 持有 `W₁`，在 DP 组 `[1,3]` 内归约。

<details>
<summary>展开四卡图：从 TP 下投影，到 DP 梯度平均，再到本地更新</summary>

```text
同一层 MLP 的下投影 · TP = 2，DP = 2
                        放大一个输出位置 y，每个权重分片各看一个坐标：y = h₀ × w₀ + h₁ × w₁

                     ┌──────────── 微批 A · 模型副本 0 ────────────┐       ┌──────────── 微批 B · 模型副本 1 ────────────┐
                     GPU 0                         GPU 1                  GPU 2                         GPU 3
                     ─────────────────────────     ─────────────────────  ─────────────────────────     ─────────────────────
持有的权重坐标        W₀ 中的 w₀                    W₁ 中的 w₁             W₀ 中的 w₀                    W₁ 中的 w₁

① 前向 · 下投影
   本地中间特征       A 的 h₀ = 1                   A 的 h₁ = 2            B 的 h₀ = 3                   B 的 h₁ = 4
   对 y 的局部贡献    1 × w₀                        2 × w₁                 3 × w₀                        4 × w₁
   TP 组内求和        └──── [0,1]：y_A = 1 × w₀ + 2 × w₁ ────────┘       └──── [2,3]：y_B = 3 × w₀ + 4 × w₁ ────────┘

② 反向 · 各算自己权重坐标的梯度
   上游传回的梯度     δ_A = 2                       δ_A = 2                δ_B = 2                       δ_B = 2
   本地梯度 δ × h     对 w₀：2 × 1 = 2              对 w₁：2 × 2 = 4       对 w₀：2 × 3 = 6              对 w₁：2 × 4 = 8
   按 [w₀,w₁] 排列    └────── A 的两个梯度坐标是 [2, 4] ─────────┘       └────── B 的两个梯度坐标是 [6, 8] ─────────┘

③ DP 平均 · 只合并同一权重坐标的贡献
   w₀                GPU 0 的 2  ───────────── DP 组 [0,2] ─────────────  GPU 2 的 6     → 两卡都得到 (2 + 6)/2 = 4
   w₁                                              GPU 1 的 4  ───────────── DP 组 [1,3] ─────────────  GPU 3 的 8
                                                                                                         → 两卡都得到 (4 + 8)/2 = 6

                     GPU 0                         GPU 1                  GPU 2                         GPU 3
                     ─────────────────────────     ─────────────────────  ─────────────────────────     ─────────────────────
④ 同步后的梯度        w₀ 的梯度 = 4                 w₁ 的梯度 = 6          w₀ 的梯度 = 4                 w₁ 的梯度 = 6
⑤ 本地更新            用 4 更新 w₀                  用 6 更新 w₁           用 4 更新 w₀                  用 6 更新 w₁
                     └───── 副本 0 使用的平均梯度是 [4, 6] ───────┘       └───── 副本 1 使用的平均梯度是 [4, 6] ───────┘
```

图中放大了每个分片的一个权重坐标；Step 006 实际传给 `all_reduce` 的是包含这些坐标的整个本地梯度桶。

</details>

接下来的 [Step 007 · 流水线并行](../../../03-pipeline-parallel/steps/step-007-pipeline-parallel-afab/README.md) 从前向路径接续：当相邻层归属不同的 rank，一个微批的隐藏状态如何交给下一段模型？

**Megatron Core 0.19.2 对照**　沿同一个观察点找 `main_grad`、桶就绪和梯度通信，再看优化器更新前在哪里完成同步。[DDP 包装器](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/distributed/distributed_data_parallel.py) · [梯度缓冲区](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/distributed/param_and_grad_buffer.py)

[本步带读记录](flow.md) · [八步路线](../../../../../README.md)

[train]: ../../../../../../../../../picotron_tutorial/step6_data_parallel_bucket/train.py
[dp]: ../../../../../../../../../picotron_tutorial/step6_data_parallel_bucket/data_parallel.py
