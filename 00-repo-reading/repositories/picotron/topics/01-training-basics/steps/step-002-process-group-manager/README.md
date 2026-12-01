# Step 2 · 两个训练进程怎样找到并行伙伴？

**训练基础**　[八步路线][route] · [上一章][previous] · [官方训练脚本][train]

## 0. 读前定位 · Step 2 在 Picotron 的哪里？

### 0.1 项目架构图 · 谁负责什么？

```text
torchrun ──starts──→ train.py (one per rank)
                        ├── sets up ──→ ProcessGroupManager
                        ├── reads ────→ MicroBatchDataLoader
                        ├── builds ───→ Llama
                        └── creates ──→ AdamW ──updates──→ Llama weights
```

本章跟着 `train.py` 创建 `ProcessGroupManager`。官方例子启动两个进程，每个进程各有一份管理器；数据加载器要到 Step 3 才接进来。[教程启动入口][train]

### 0.2 任务全景图 · 建组发生在哪里？

```text
torchrun → train.py → distributed setup   ← Step 2
                            │
                            ▼
                      build Llama + AdamW
                            │
                            ▼
tokens + targets ──→ one training update
                            │
                            ▼
                     updated Llama weights
```

Step 1 展开了 `one training update`。本章回到建模之前，打开 `distributed setup`。跟着同一次启动，看每个进程怎样得到自己的组和组内位置。

## 1. 章首 · 接回 Step 1 的最后一张图

```text
             ┌───────── Llama ──────────┐
input_ids ──→│ embedding                │
             │     ↓                    │
             │ DecoderLayer × N         │
             │   attention + residual   │
             │   MLP       + residual   │
             │     ↓                    │
             │ final_norm → final_proj  │──→ logits ─┐
             └──────────▲───────────────┘            ├─→ cross_entropy ─→ loss
                        │ weights       target_ids ──┘                      │
                        └── AdamW.step() ←── param.grad ←── backward() ←────┘
```

上一章，一个训练进程就能让 Llama 完成一次参数更新。现在 `torchrun` 把同一份脚本启动两次，两张 GPU 各运行一个进程。**这两个进程准备分担哪一部分工作？**

## 2. 章中 · 打开 distributed setup

先看同样两张 GPU 可以怎样分工。假设一个 batch 有 **4 条样本**，每条有 **8 个 token**，模型有 **4 个 layer**，前馈层有 **8 个中间通道**。下面每行单独看。

| 并行方式 | 切在哪里？ | GPU 0 负责什么？ | GPU 1 负责什么？ |
| --- | --- | --- | --- |
| **TP · 张量并行** | 同一层内部的通道 | 看同一个微批，算前馈层的通道 0–3 | 看同一个微批，算通道 4–7 |
| **DP · 数据并行** | batch 里的样本 | 持有完整的四层模型，处理样本 0、1 | 也持有完整的四层模型，处理样本 2、3 |
| **PP · 流水线并行** | 模型的 layer | 放第 1、2 层，把隐藏状态传给 GPU 1 | 放第 3、4 层，接着处理同一个微批 |
| **CP · 上下文并行**（主仓扩展） | 同一条样本的 token 位置 | 处理每条样本的位置 0–3 | 处理同一批样本的位置 4–7 |

纯 DP 的两张卡各自保留完整模型，更新前汇总对应参数的梯度。官方 Tutorial 的进程组覆盖前三行，完整 Picotron 主仓还支持第四行的 CP。[教程网格][groups] · [主仓网格][main-groups]

<details open>
<summary>看看 TP 的“一半通道”怎样切</summary>

```text
X[A, B] @ W[B, 8] → Y[A, 8]

GPU 0    X[A, B] @ W[:, 0:4] → Y[:, 0:4]
GPU 1    X[A, B] @ W[:, 4:8] → Y[:, 4:8]
```

`A` 是微批里的 token 位置总数，`B` 是输入通道数。两张卡读同一个 `X`，各自拿 4 列权重，算出 4 个输出通道。[教程的投影切分][tp-layers]

</details>

**回到本章。** 官方例子选择 `TP=2、DP=1、PP=1`。`torchrun` 启动两个训练进程，给它们全局编号 0 和 1。两边都执行建组代码。下面只跟着 **rank 1** 往下读，图里的 `me` 始终指它。[本步训练入口][train]

```text
torchrun
  ├── rank 0
  └── rank 1 (me)
        │
        ▼
      init WORLD [0, 1]
        │
        ▼
      ProcessGroupManager
        ├── TP  [ slot 0: rank 0 (peer) | slot 1: rank 1 (me) ]
        ├── DP  [ slot 0: rank 1 (me) ]
        └── PP  [ slot 0: rank 1 (me) ]
```

- **我是谁？** 从图顶端就能读出 `global_rank = 1`。往下走到哪一行，`me` 都还是 rank 1。
- **做 TP 时和谁合作？** 看 TP 的整个方括号。成员名单 `tp_group_ids = [0, 1]` 里还有一个 `peer`，是 rank 0。
- **我在 TP 组里排哪里？** 找到 TP 行的 `me`，读它前面的 `slot 1`，所以 `tp_rank = 1`。
- **换到 DP 呢？** DP 的方括号里只有 `me`，它坐在唯一的 `slot 0`。所以 `global_rank = 1` 和 `dp_rank = 0` 同时成立。PP 这一行的读法相同。[组成员与组内位置的计算][groups]

### 2.1 从默认组到各自的管理器

Step 1 已有 `dist.init_process_group(...)`。Step 2 紧接着调用下面的函数，并把新管理器保存在当前进程的模块变量 `pgm.process_group_manager` 中。[训练脚本][train] · [管理器入口][groups]

<details open>
<summary>查看源码 · train.py 新增的调用</summary>

```python
setup_process_group_manager(dp_size=args.dp_size, pp_size=args.pp_size, tp_size=args.tp_size)
```

</details>

#### 2.1.1 打开初始化 · 我在网格的哪一格？

管理器读取当前的全局 rank，将所有 rank 按 `(DP, PP, TP)` 排列。本例的网格是 `[[[0, 1]]]`。沿 TP 轴取这一行，两边都得到 `[0, 1]`；当前进程在行里的位置分别是 0 和 1。

<details open>
<summary>查看源码 · ProcessGroupManager.__init__ 定位当前 rank</summary>

```python
self.grid = torch.arange(self.world_size).view(dp_size, pp_size, tp_size)
self.dp_rank, self.pp_rank, self.tp_rank = (self.grid == self.global_rank).nonzero().flatten().tolist()
```

</details>

### 2.2 建组以后，两个进程各自拿到了什么？

`tp_group` 是后续通信使用的进程组句柄，`tp_group_ids` 是成员的全局 rank 名单。对 DP 和 PP 也可以读出相应的名单。[各组与成员字段][groups]

一个框代表一个进程组，`rank` 是进程的全局编号，`slot` 是它在该组里的位置，从 0 开始。

```text
     +--------------------------------------+
TP   | slot 0: rank 0        slot 1: rank 1 |
     +--------------------------------------+

     +----------------+    +----------------+
DP   | slot 0: rank 0 |    | slot 0: rank 1 |
     +----------------+    +----------------+

     +----------------+    +----------------+
PP   | slot 0: rank 0 |    | slot 0: rank 1 |
     +----------------+    +----------------+
```

沿右列追踪 `rank 1`。在 TP 组里，它和 `rank 0` 共享一个框，排在 slot 1。在 DP 和 PP 行，它各自独占一个框，所以两次都排在 slot 0。

<details open>
<summary>查看源码 · 取出本进程所在 TP 组的成员</summary>

```python
self.tp_group_ids = self.grid[self.dp_rank, self.pp_rank, :].tolist()
```

</details>

### 2.3 回到 train.py · 谁先用到了这份分组信息？

训练脚本随即读取组内位置，挑选负责 W&B 日志的进程。在本例中，两个进程各是自己 PP 组的最后一段，DP 组内编号也都是 0；其中 rank 0 满足 `tp_rank == 0`。官方命令启用 `--use_wandb` 时由它记录日志。[建组后的使用点][train]

<details open>
<summary>查看源码 · 日志进程的选择条件（仅调整换行）</summary>

```python
is_wandb_rank = (
    pgm.process_group_manager.tp_rank == 0
    and pgm.process_group_manager.dp_rank == 0
    and pgm.process_group_manager.pp_is_last_stage
)
```

</details>

**Megatron Core 0.19.2 对照**　官方小训练循环也先初始化默认进程组，再调用 `parallel_state.initialize_model_parallel(...)` 建立并行组。沿同一个问题对照到“本进程能取到哪个 TP 组”即可。[示例初始化][megatron-example] · [Megatron 并行组接口][megatron-groups]

## 3. 章末 · 把建组结果接回原来的训练

```text
torchrun                 rank 0 / GPU 0                 rank 1 / GPU 1
                            │                              │
Step 2 · 建组               ▼                              ▼
  TP 成员名单            [0, 1]                         [0, 1]
  我在 TP 组的位置       0                              1
                            │                              │
Step 1 · 各自更新           ▼                              ▼
  输入                   input_ids                      input_ids
                            ↓                              ↓
  完整 Llama             embedding                      embedding
                            ↓                              ↓
                         DecoderLayer × N               DecoderLayer × N
                            ↓                              ↓
                         final_norm → final_proj        final_norm → final_proj
                            ↓                              ↓
  模型输出               logits                         logits
                            ↓                              ↓
  计算损失               cross_entropy(logits,          cross_entropy(logits,
                                       target_ids)                    target_ids)
                            ↓                              ↓
  反向传播               loss.backward()                loss.backward()
                            ↓                              ↓
  参数上的梯度           param.grad                     param.grad
                            ↓                              ↓
  优化器更新             AdamW.step()                   AdamW.step()
                            ↓                              ↓
  结果                   updated weights                updated weights
```

**Step 2 新增的是训练前的分组。** 两边都知道自己的 TP 伙伴，随后各自构建完整的 Llama 和 AdamW，走 Step 1 的更新闭环。等 Step 4 调用 `apply_tensor_parallel(model)`，才会把投影层的工作分给 TP 组成员。[本步模型构建][train] · [Step 4 切分入口][tp]

**[接到 Step 3 · 数据加载](../step-003-dataloader/README.md)。** 微批加载器会读取本步留下的 `dp_world_size`，把微批大小、梯度累积次数和数据并行组大小相乘，得到全局 batch 大小。[下一步的数据加载器][data]

本章的组成员和日志选择来自对官方教程提交 `8c14c925` 的静态核对。[本步交流记录](flow.md)

[route]: ../../../../README.md
[previous]: ../step-001-modeling/README.md
[train]: ../../../../../../../../picotron_tutorial/step2_process_group_manager/train.py
[groups]: ../../../../../../../../picotron_tutorial/step2_process_group_manager/process_group_manager.py
[main-groups]: ../../../../../../../../picotron/picotron/process_group_manager.py
[tp-layers]: ../../../../../../../../picotron_tutorial/step4_tensor_parallel/tensor_parallel.py
[data]: ../../../../../../../../picotron_tutorial/step3_dataloader/dataloader.py
[tp]: ../../../../../../../../picotron_tutorial/step4_tensor_parallel/train.py
[megatron-example]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/examples/run_simple_mcore_train_loop.py
[megatron-groups]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/parallel_state.py
