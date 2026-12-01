# Step 7 · 一个微批怎样走过三个流水线阶段，再把梯度传回来？

**Topic 02 · 并行训练 / 流水线并行**　[八步路线](../../../../../README.md) · [上一章](../../../02-data-parallel/steps/step-006-data-parallel-bucket/README.md) · [教程训练入口][train]

## 1. 章首 · 从两个数据并行副本切换到三个流水线阶段

接回 Step 006 的章末图。先认出两列各自的模型和样本：两列各自处理本地微批，各副本把同一参数的累计梯度放进桶里同步。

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

本章的教学配置是 **PP=3、TP=1、DP=1**。从这里起只有一份模型：GPU 0 是首段，GPU 1 是中段，GPU 2 是末段。先跟微批 A 看清两道阶段边界，§2.4 再加入微批 B。两个微批都经过这三张卡。[模型包装与 AFAB 调用][train]

| 追踪问题 | Step 006 · 数据并行 | Step 007 · 流水线并行 |
| --- | --- | --- |
| 对方持有什么？ | 同一参数的另一份副本 | 相邻的一段模型层 |
| 前向时 A 去哪里？ | 留在处理 A 的模型副本内 | 依次经过首段、中段、末段 |
| 跨卡传什么？ | 桶里累计的参数梯度，组内归约 | 前向传隐藏状态，反向传损失对该隐藏状态的梯度，逐对收发 |

## 2. 章中 · 先跟一个微批穿过阶段边界

假设模型有三个解码层，每张卡负责一层。微批 A 经过第一层得到 h₁(A)，经过第二层得到 h₂(A)。图中向下传隐藏状态，向上传损失对同一个边界张量的梯度。

```text
        ┌────────────────────────────────────────────────────────────────────┐
        │ GPU 0 · 首段                                                       │
        │ 前向：input_ids → embedding → 第一层 → h₁(A)                       │
        │ 反向：收到 ∂loss_A/∂h₁(A)，算出首段各参数的梯度                    │
        └────────────────────────────────────────────────────────────────────┘
                     │                         ▲
边界 1               │ h₁(A)                    │ ∂loss_A/∂h₁(A)
                     ▼                         │
        ┌────────────────────────────────────────────────────────────────────┐
        │ GPU 1 · 中段                                                       │
        │ 前向：收到 h₁(A) → 第二层 → h₂(A)                                  │
        │ 反向：收到 ∂loss_A/∂h₂(A)，算中段梯度，传回 ∂loss_A/∂h₁(A)         │
        └────────────────────────────────────────────────────────────────────┘
                     │                         ▲
边界 2               │ h₂(A)                    │ ∂loss_A/∂h₂(A)
                     ▼                         │
        ┌────────────────────────────────────────────────────────────────────┐
        │ GPU 2 · 末段                                                       │
        │ 前向：收到 h₂(A) → 第三层 → final_norm → final_proj → logits_A     │
        │ 反向：从交叉熵 loss_A 开始，算末段梯度，传回 ∂loss_A/∂h₂(A)        │
        └────────────────────────────────────────────────────────────────────┘
```

### 2.1 模型从哪里切开？三张卡各自留下什么？

`PipelineParallel.distribute_layers` 按 PP 组内位置分配连续的层编号，不能均分时靠前的阶段多取一层。本例恰好一段一层。正文的“第一层、第二层、第三层”对应源码中的层索引 0、1、2。[PipelineParallel][pp]

| 阶段 | 本地模型从哪里开始 | 持有的解码层 | 本地前向返回什么 |
|---|---|---|---|
| GPU 0 · 首段 | embedding 接收 A 的 input_ids | 第一层（索引 0） | h₁(A)，交给 GPU 1 |
| GPU 1 · 中段 | 从首段接收 h₁(A) | 第二层（索引 1） | h₂(A)，交给 GPU 2 |
| GPU 2 · 末段 | 从中段接收 h₂(A) | 第三层（索引 2） | 经 final_norm、final_proj 得到 logits_A |

### 2.2 同一微批怎样走过两道前向边界？

三个 rank 都执行 `next(data_loader)`。采样器按 DP 组内编号选样本，教学配置里三段的 dp_rank 都是 0，所以按同一顺序取得 A、B。收到的隐藏状态决定本段从哪里开始计算：[数据采样器][loader] · [PipelineParallel.forward][pp]

```python
x = hidden_states if hidden_states is not None else input_ids
```

| 阶段 | 对微批 A 执行的前向动作 | 为反向保存的 (input_tensor, output_tensor) |
|---|---|---|
| GPU 0 · 首段 | `recv_forward` 返回 None。从 input_ids 开始，算出 h₁(A)，发送给中段 | (None, 本地输出 h₁(A)) |
| GPU 1 · 中段 | 接收 h₁(A)，经过第二层得到 h₂(A)，发送给末段 | (收到的 h₁(A), 本地输出 h₂(A)) |
| GPU 2 · 末段 | 接收 h₂(A)，算出 logits_A，用本地 A 的 target_ids 算交叉熵 | (收到的 h₂(A), 本地 loss_A) |

两道边界都用成对的 `dist.isend` 和 `dist.irecv`，接收方提前分配 `[micro_batch_size, seq_len, hidden_size]` 形状的张量。教程在通信函数里等待请求完成。[点对点通信][pp] · [接收形状][train]

只盯住中段：它为什么既保留收到的 h₁(A)，又保留已经发出去的 h₂(A)？反向时要从本地输出接住下游梯度，沿这段计算图算回本地输入。

### 2.3 为什么每道边界都要传回对那个隐藏状态的梯度？

把主图里的两道边界展开。沿左列向下追微批 A 的前向，到了末段，从 loss_A 沿右列向上读反向。

```text
                     前向：本段算出了什么？                 反向：本段收到了什么，又传回什么？

GPU 0 · 首段         输入 A → embedding                     算出第一层权重 W₁ 的梯度
                         │                                      ▲
                         ▼                                      │
                     算出 h₁(A)                             收到 ∂loss_A/∂h₁(A)
                         │                                      ▲
边界 1 ──────────────────┼──────────────────────────────────────┼────────
                         ▼                                      │
GPU 1 · 中段         收到 h₁(A)                             算出 ∂loss_A/∂h₁(A)，传回 GPU 0
                         │                                      ▲
                         │ 第二层使用权重 W₂                     │ 沿第二层的计算图反向
                         ▼                                      │ 同时算出 W₂ 的梯度，留在本地
                     算出 h₂(A)                             收到 ∂loss_A/∂h₂(A)
                         │                                      ▲
边界 2 ──────────────────┼──────────────────────────────────────┼────────
                         ▼                                      │
GPU 2 · 末段         收到 h₂(A)                             算出 ∂loss_A/∂h₂(A)，传回 GPU 1
                         │                                      ▲
                         ▼                                      │
                     第三层 → final_norm → final_proj → logits_A → 交叉熵 → loss_A
```

**盯住 GPU 1。** 前向时，它知道第二层怎样用 h₁(A) 和 W₂ 算出 h₂(A)，并保留了这段计算图。W₂ 表示此层中正在追踪的权重参数。反向时，GPU 2 传来的 ∂loss_A/∂h₂(A) 告诉它：第二层的每个输出特征变化一点，会怎样影响最终损失。把这份梯度沿本地计算图往回传，就能同时求出两份梯度：

| GPU 1 求出的梯度 | 去向 | 用途 |
|---|---|---|
| ∂loss_A/∂W₂ | 留在 GPU 1 的参数 `.grad` | A、B 的贡献都累积后，由本地优化器更新 W₂ |
| ∂loss_A/∂h₁(A) | 发给 GPU 0 | 让第一层从自己的输出 h₁(A) 继续反向 |

这就是选取特定隐藏状态的原因：**前向跨边界传出哪个张量，反向就沿那道边界传回损失对它的梯度。** GPU 1 可以全程只使用自己的计算图和收到的输出梯度。标量 loss_A 保存在 GPU 2。

对照教程的 `model.backward(input_tensor, output_tensor, output_tensor_grad)`，从末段往首段依次代入三个实参。前两个实参是**前向时保存**的对象。第三个实参在首段和中段来自下游；末段从本地 loss_A 开始反向。[PipelineParallel.backward][pp]

| 执行反向的阶段 | input_tensor | output_tensor | output_tensor_grad |
|---|---|---|---|
| GPU 2 · 末段 | 前向收到的 h₂(A) | 本地算出的 loss_A | None，函数为标量 loss_A 建立初始梯度 1 |
| GPU 1 · 中段 | 前向收到的 h₁(A) | 本地算出的 h₂(A) | 刚从 GPU 2 收到的 ∂loss_A/∂h₂(A) |
| GPU 0 · 首段 | None | 本地算出的 h₁(A) | 刚从 GPU 1 收到的 ∂loss_A/∂h₁(A) |

三段执行的是同一行源码。末段从 loss_A 开始，其余阶段从本地输出开始；末段与中段把本段输入的梯度交回上游，首段完成本地反向后就结束了 A 的这条路径。

```python
torch.autograd.backward(output_tensor, grad_tensors=output_tensor_grad, retain_graph=False, create_graph=False)
```

### 2.4 加入微批 B 后，AFAB 怎样安排三个阶段？

沿用 §2.3 的三个阶段，现在加入微批 B。A 和 B 都经过 GPU 0 → GPU 1 → GPU 2，各自跨过两道边界。`train_step_pipeline_afab` 在每个阶段先完成前向循环，再进入反向循环。[两个调度循环][pp]

```text
时间向右 →       ①       ②       ③       ④       ⑤       ⑥       ⑦       ⑧
GPU 0 · 首段     前向 A   前向 B   ·        ·        ·        ·        反向 A   反向 B
GPU 1 · 中段     ·        前向 A   前向 B   ·        ·        反向 A   反向 B   ·
GPU 2 · 末段     ·        ·        前向 A   前向 B   反向 A   反向 B   ·        ·
```

**先只追 A。** ① GPU 0 算出 h₁(A)，② GPU 1 接住它并算出 h₂(A)，③ GPU 2 算出 loss_A。末段还要在④完成 B 的前向。到了⑤，GPU 2 才从 loss_A 反向；⑥ GPU 1 收到 ∂loss_A/∂h₂(A)，⑦ GPU 0 收到 ∂loss_A/∂h₁(A)。这就是 §2.3 的两道边界在时间图里的位置。

**再看第③格。** GPU 1 可以算 B 的中段，GPU 2 同时可以算 A 的末段。沿每一行读，三张卡各自的顺序都是前向 A、前向 B、反向 A、反向 B。圆点表示该格没有安排本段的前向或反向，八格展示计算依赖；实际耗时与重叠程度取决于计算和点对点收发。

### 2.5 刚算完 loss_B，反向时怎样找回 A？

看末段 GPU 2 从④进入⑤：最近算完的是 loss_B，接下来却要对 loss_A 做反向。三个阶段都按 A、B 的顺序保存各自的输入和输出。表里每一对都是该阶段的本地记录，中段尤其要记住同一微批的两道边界。[保存与取回微批记录][pp]

| 操作 | GPU 0 · 首段 | GPU 1 · 中段 | GPU 2 · 末段 |
|---|---|---|---|
| A 前向结束，追加 | (None, h₁(A)) | (h₁(A), h₂(A)) | (h₂(A), loss_A) |
| B 前向结束，追加 | (None, h₁(B)) | (h₁(B), h₂(B)) | (h₂(B), loss_B) |
| 第一次反向，取出 A | 第⑦格 | 第⑥格 | 第⑤格 |
| 第二次反向，取出 B | 第⑧格 | 第⑦格 | 第⑥格 |

表里把一份微批的输入和输出并排写。源码实际使用两个列表，每次同时追加，再分别取第 0 项：

```python
# 前向循环中
input_tensors.append(input_tensor)
output_tensors.append(output_tensor)

# 反向循环中
input_tensor, output_tensor = input_tensors.pop(0), output_tensors.pop(0)
```

因此，第⑥格 GPU 1 取出 A 的记录，用收到的 ∂loss_A/∂h₂(A) 从本地输出 h₂(A) 开始反向，再把对本地输入 h₁(A) 的梯度发回 GPU 0。代价是各阶段做 B 的前向时，还要保留 A 的前向记录和计算图，直到 A 完成反向。

<details>
<summary>接回 Step 003：这里的 loss 怎样缩放？</summary>

教程提交 `8c14c925` 的 AFAB 路径只在累加 `logging_loss` 时除以微批数。放入 `output_tensors` 用来反向的是每个微批自己的平均交叉熵。因此本例中参数梯度累加的是两个微批梯度之和，日志记录的是两个 loss 的平均值。[末段计算交叉熵与保存输出][pp]

</details>

## 3. 章末 · 把三段的前后向交接放回一次权重更新

沿用章中主图，仍放大微批 A 的两道边界。一次更新开始时，各段执行 `optimizer.zero_grad()`；§2.4 的时间图里，A、B 先依次前向再依次反向。当本段的两份参数梯度已经累积，训练循环调用本地 AdamW 更新这一段。[训练循环][train]

```text
        ┌────────────────────────────────────────────────────────────────────┐
        │ GPU 0 · 首段                                                       │
        │ 前向：input_ids → embedding → 第一层 → h₁(A)                       │
        │ 反向：收到 ∂loss_A/∂h₁(A)，算出首段各参数的梯度                    │
        │ 更新：本段 A、B 的累计梯度 → optimizer.step() → updated weights    │
        └────────────────────────────────────────────────────────────────────┘
                     │                         ▲
边界 1               │ h₁(A)                    │ ∂loss_A/∂h₁(A)
                     ▼                         │
        ┌────────────────────────────────────────────────────────────────────┐
        │ GPU 1 · 中段                                                       │
        │ 前向：收到 h₁(A) → 第二层 → h₂(A)                                  │
        │ 反向：收到 ∂loss_A/∂h₂(A)，算中段梯度，传回 ∂loss_A/∂h₁(A)         │
        │ 更新：本段 A、B 的累计梯度 → optimizer.step() → updated weights    │
        └────────────────────────────────────────────────────────────────────┘
                     │                         ▲
边界 2               │ h₂(A)                    │ ∂loss_A/∂h₂(A)
                     ▼                         │
        ┌────────────────────────────────────────────────────────────────────┐
        │ GPU 2 · 末段                                                       │
        │ 前向：收到 h₂(A) → 第三层 → final_norm → final_proj → logits_A     │
        │ 反向：从交叉熵 loss_A 开始，算末段梯度，传回 ∂loss_A/∂h₂(A)        │
        │ 更新：本段 A、B 的累计梯度 → optimizer.step() → updated weights    │
        └────────────────────────────────────────────────────────────────────┘
```

### 接到 Step 008 · 中段在等哪份梯度？

沿用 §2.4 的三张卡，在同一次更新中加入第三个微批 C。F 表示本段前向，R 表示本段反向，圆点表示该格没有前向或反向计算。横轴按计算依赖示意。

```text
AFAB
时间 →           ①      ②      ③      ④      ⑤      ⑥      ⑦      ⑧      ⑨      ⑩
GPU 0 · 首段     F(A)   F(B)   F(C)    ·      ·      ·      ·     R(A)   R(B)   R(C)
GPU 1 · 中段      ·     F(A)   F(B)   F(C)    ·      ·     R(A)   R(B)   R(C)    ·
GPU 2 · 末段      ·      ·     F(A)   F(B)   F(C)   R(A)   R(B)   R(C)    ·      ·

1F1B
时间 →           ①      ②      ③      ④      ⑤      ⑥      ⑦      ⑧      ⑨      ⑩
GPU 0 · 首段     F(A)   F(B)   F(C)    ·      ·     R(A)    ·     R(B)    ·     R(C)
GPU 1 · 中段      ·     F(A)   F(B)    ·     R(A)   F(C)   R(B)    ·     R(C)    ·
GPU 2 · 末段      ·      ·     F(A)   R(A)   F(B)   R(B)   F(C)   R(C)    ·      ·
```

**盯住 GPU 1 的第⑤格。** 在 AFAB 里，中段已做完三个前向，却还在等 GPU 2 传回 ∂loss_A/∂h₂(A)。此时末段正在前向 C，第⑥格才反向 A。换成 1F1B，末段第④格就反向 A，中段第⑤格便能接着反向，A 的前向记录也能更早释放。下一步沿这两格看相邻阶段怎样配合收发。[Step 008 · 1F1B](../step-008-pipeline-parallel-1f1b/README.md)

**Megatron Core 0.19.2 对照**　沿同一职责查看前后向调度入口，再对照一个阶段什么时候发送激活、什么时候接收对应梯度。[前后向调度源码](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/pipeline_parallel/schedules.py)

[本步带读记录](flow.md) · [八步路线](../../../../../README.md)

[pp]: ../../../../../../../../../picotron_tutorial/step7_pipeline_parallel_afab/pipeline_parallel.py
[train]: ../../../../../../../../../picotron_tutorial/step7_pipeline_parallel_afab/train.py
[loader]: ../../../../../../../../../picotron_tutorial/step7_pipeline_parallel_afab/dataloader.py
