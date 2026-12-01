# Step 5 · 两个模型副本怎样同步同一个参数的梯度？

**Topic 02 · 并行训练 / 数据并行**　[八步路线](../../../../../README.md) · [上一章](../../../01-tensor-parallel/steps/step-004-tensor-parallel/README.md) · [教程训练入口][train]

## 1. 章首 · 从前向的 TP 求和走到反向的 DP 同步

先接回 Step 004 的章末图。找到 `down_proj 局部贡献 → TP 求和`，回想参与运算的两个张量：形状相同，同一个坐标对应同一个输出特征，两边的数值各来自一块权重。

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

本章沿用两列 rank，把配置切换到 **TP=1、DP=2**。两边各有完整模型，DP 组为 [0,1]。先取每个进程一个微批、每次更新只做一次反向。官方脚本开头的示例用 DP=4、累积 8 次；多微批情形在 §2.4 回看。[启动与模型包装][train]

| 同一个通信原语 | 哪个组参与 | 传给 all_reduce 的张量 | 两边得到什么 |
| --- | --- | --- | --- |
| Step 004 下投影的前向 | TP 组 | 对同一层输出的局部贡献 | 对应元素的和，作为 MLP 输出 |
| Step 005 参数的反向 | DP 组 | 同一个参数在各自样本上产生的梯度 | 对应元素先求和，再除以 DP 组大小，作为平均梯度 |

两次操作都要求对应的位置有相同含义。DP 的通信调用接收梯度张量和进程组，层名用于我们追踪这块张量。下面沿着 **第 0 层 MLP 的 up_proj.weight** 走一遍。[模型参数][model] · [DP 通信原语][dp]

## 2. 章中 · 一个参数的两份本地梯度怎样变成同一个平均梯度？

跟住第 0 层的 `up_proj.weight`，记作 W。先竖着看本地前向，再横着看反向时两份梯度怎样配对。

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
```

把主图里的 W 换成第 0 层的两个实际参数。同步开启时，每一行各触发一次 `all_reduce`：

| 跟踪的参数 | rank 0 的本地梯度 | rank 1 的本地梯度 | 两边各自收到 |
| --- | --- | --- | --- |
| 第 0 层 `up_proj.weight` | G₀_up | G₁_up | (G₀_up + G₁_up) / 2 |
| 第 0 层 `down_proj.weight` | G₀_down | G₁_down | (G₀_down + G₁_down) / 2 |

横着读，同一个参数在两个副本上的对应坐标逐元素求和，再除以 DP 组大小。假设 `up_proj.weight` 的形状是 [4,2]，第一行的一次通信就处理全部 8 个梯度元素。两行按参数名称列出，实际触发时机取决于反向传播中相应梯度何时就绪。[参数同步函数][dp]

### 2.1 两边为什么会算出不同的梯度？

先盯住配对表的第一行，把两个模型副本各自的 `up_proj.weight` 都记作 W。第一次前向前，两份 W 的值相同。每个进程在本地构造 `DistributedSampler` 时，传入 DP 组的大小和自己在组内的编号。[数据加载器][loader]

```python
num_replicas=pgm.process_group_manager.dp_world_size,
rank=pgm.process_group_manager.dp_rank,
```

假设数据集依次是 A、B、C、D，DP=2，每个进程每批取一条，沿用教程的 `shuffle=False`。两列从第一次取数一直读到梯度同步之前。[本地前向][dp] · [训练脚本][train]

```text
                          rank 0                 rank 1
分到的样本索引            0、2 → A、C            1、3 → B、D
第一次取到                A                      B
用于前向的权重            W                      W
本地计算的损失            loss_A                 loss_B
反向时对 W 求梯度         ∂loss_A/∂W             ∂loss_B/∂W
```

看 W[0,0] 这个格子。rank 0 算的是改变这个权重会怎样影响样本 A 的损失，rank 1 算的是同一个权重会怎样影响样本 B 的损失。因此，两边在这个格子上可以得到不同的本地梯度。

**如果两边都取到了 A，能从梯度平均看出来吗？** 在这个单样本例子里，如果输入、目标、权重和计算过程都相同，两边算出的本地梯度也相同。可同步后，两边看到的都是平均值。假设 W[0,0] 上的两个本地梯度是 4 和 4，平均是 4；换成 2 和 6，平均也一样是 4。即使在同步前看到梯度相同，也可能是不同样本恰好产生了相同梯度。

要确认两边是否取到了同一条记录，可以在第一次前向前并排查看两个进程的 `dp_rank` 和本次实际取到的样本索引。如果索引不同，但怀疑两条记录内容重复，再逐项比较 `input_ids` 和 `target_ids`。

### 2.2 谁为表中的每一行发起通信？

**两个 rank 都会调用 `all_reduce`。** 从上一节的 `up_proj.weight` 接着看，先看建模时 hook 挂在哪里，再看反向时谁把梯度交给它。

**建模时**，每个 rank 都用 `DataParallelNaive(model)` 包装自己的模型副本。包装器遍历模型里的参数，把同一个回调函数 `_allreduce_grads` 逐个挂到每个需要梯度的参数张量上。一层 MLP 里的 `up_proj.weight` 和 `down_proj.weight` 因此各有一次注册。[包装位置][train] · [注册源码][dp]

```python
for p in self.module.parameters():
    if p.requires_grad is True:
        p.register_hook(hook)
```

**反向时**，只看第 0 层的 `up_proj.weight`。沿用 §2.1 的单样本例子，两个副本从相同的权重出发。同步开启时，从上往下读这两列。[参数回调][dp]

| rank 0 | rank 1 |
|---|---|
| 用样本 A 算出这个权重的梯度 G₀ | 用样本 B 算出这个权重的梯度 G₁ |
| autograd 把 G₀ 交给本地 hook，hook 在 DP 组中调用 `all_reduce` 求和 | autograd 把 G₁ 交给本地 hook，hook 在同一 DP 组中调用 `all_reduce` 求和 |
| 得到 G₀ + G₁，再除以 2 | 得到 G₀ + G₁，再除以 2 |

两列中配对的是**同一层、同一个参数在两个副本上的梯度**。换到第 0 层的 `down_proj.weight`，两边就为它单独做一次归约。即使两个不同参数的形状相同，它们也各自归约。这里除以 2，是因为例子里 DP 组有两个 rank，源码实际除以 `dp_world_size`。

**hook 决定本进程交出哪个梯度，`all_reduce` 本身看不到参数名。** 两个 rank 需要在同一个 DP 组里按一致的参数顺序调用归约。这样，当 rank 0 交出第 0 层 `up_proj.weight` 的梯度时，rank 1 在对应的那次调用里交出的也是第 0 层 `up_proj.weight` 的梯度。

### 2.3 一次 all_reduce 怎样处理整个梯度张量？

放大表中第一行，只看 G₀_up 和 G₁_up 的一个 2×2 窗口。本例中两个本地微批等大，下面四个坐标取方便手算的数值。

```text
                rank 0 · 样本 A       rank 1 · 样本 B
本地梯度           [ 2   4 ]             [ 6   0 ]
                   [ 0  -2 ]             [ 4   2 ]
                         └──────────┬──────────┘
                                    ↓
                   all_reduce(SUM, group=dp_group)
                   两边都得到  [ 8   4 ]
                               [ 4   0 ]
                                    ↓
                         除以 dp_world_size = 2
                   两边都得到  [ 4   2 ]
                               [ 2   0 ]
```

只算左上角就是 `(2 + 6) / 2 = 4`。全张量的形状始终相同。教程用两行实现图中的两次运算，同步开启时执行，再返回处理后的梯度。[DataParallelNaive._allreduce_grads][dp]

```python
dist.all_reduce(grad, op=dist.ReduceOp.SUM, group=pgm.process_group_manager.dp_group)
grad /= pgm.process_group_manager.dp_world_size
```

在一次反向的例子里，返回的梯度进入本地参数的 `.grad`。两个优化器从相同的参数和状态出发，使用同一份平均梯度，各自在本地完成相同的 AdamW 更新。[参数更新][train]

### 2.4 接回 Step 003 · 累积多个微批时，同步的是哪一份梯度？

<details>
<summary>展开三个微批的例子 · 哪一次反向会同步？</summary>

教程在最后一个微批才开启同步。[同步开关][train]

```python
model.require_backward_grad_sync = (i == dataloader.grad_acc_steps - 1)
```

这里要区分已有的 `p.grad` 和回调刚收到的 `grad`。`p.register_hook` 在当前反向梯度累加进参数之前触发。按源码与该接口语义推导，若累积三次，前两次的贡献已各自在本地保存，最后一次传入 hook 的是第三个微批的贡献。假设下列各项已包含 loss 除以 3 的缩放：[教程回调][dp] · [PyTorch 的 hook 执行顺序](https://docs.pytorch.org/docs/main/notes/autograd.html#the-order-in-which-the-different-hooks-are-fired)

```text
                       rank 0                      rank 1
前两次后的 p.grad       a₁ + a₂                     b₁ + b₂
第三次同步后的 grad     m = (a₃ + b₃) / 2           同一个 m
更新前的 p.grad         a₁ + a₂ + m                 b₁ + b₂ + m
```

所以官方多微批示例一般不能保证两个副本拿到相同的累计梯度。这个推导说明了 §2.3 为什么选单微批，也给复习时留下一个可检查的问题：传入集合通信的张量究竟包含哪几次反向的贡献？

</details>

## 3. 章末 · 把一个参数的同步放回一次训练更新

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

上图跟住的是一个参数。换到同层的 `down_proj.weight`，两边的 hook 会为这个参数单独发起一次归约。

**接回 §2.4 · 如果每个 rank 累积三个微批**

```text
                        rank 0                         rank 1
前两次后的 W.grad       a₁ + a₂                        b₁ + b₂
第三次交给 hook         a₃                             b₃
                                   └───── DP 组求平均 ─────┘
                                          m = (a₃ + b₃) / 2
更新前的 W.grad         a₁ + a₂ + m                    b₁ + b₂ + m
```

进入 Step 006，继续跟住同一个 W。

1. **跨微批**：第一次得到的 a₁ 存在哪里，才能让第三次通信时交出 a₁ + a₂ + a₃？
2. **跨参数**：如果 `up_proj.weight` 和 `down_proj.weight` 分到同一个桶，谁判断两份累计梯度都已就绪，让它们共用一次归约？[下一步的分桶实现][next]

**Megatron Core 0.19.2 对照**　官方小训练循环在前后向调度返回后调用 `finalize_model_grads`，随后才执行优化器更新。沿“更新前从哪里接住已经处理好的梯度”这个边界对读。[固定版本的小训练循环](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/examples/run_simple_mcore_train_loop.py#L229-L245)

[本步带读记录](flow.md) · [八步路线](../../../../../README.md)

[train]: ../../../../../../../../../picotron_tutorial/step5_data_parallel_naive/train.py
[loader]: ../../../../../../../../../picotron_tutorial/step5_data_parallel_naive/dataloader.py
[model]: ../../../../../../../../../picotron_tutorial/step5_data_parallel_naive/model.py
[dp]: ../../../../../../../../../picotron_tutorial/step5_data_parallel_naive/data_parallel.py
[next]: ../../../../../../../../../picotron_tutorial/step6_data_parallel_bucket/data_parallel.py
