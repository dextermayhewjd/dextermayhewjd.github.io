# Step 1 · 搭起 Llama，完成第一次参数更新

**训练基础**　[八步路线][route] · [教程 train.py][train]

## 0. 读前定位 · Step 1 在 Picotron 的哪里？

### 0.1 项目架构图 · 谁负责什么？

先看官方教程逐步搭出的训练系统。`torchrun` 启动进程，每个进程运行一份 `train.py`，由脚本把下面这些部件接起来。

```text
torchrun ──starts──→ train.py (one per rank)
                        ├── sets up ──→ ProcessGroupManager
                        ├── reads ────→ MicroBatchDataLoader
                        ├── builds ───→ Llama
                        └── creates ──→ AdamW ──updates──→ Llama weights
```

**本章先看下方两条线。** `train.py` 构建 Llama，把模型参数交给 AdamW，用随机 token 走通训练。上方的进程组管理器在 Step 2 加入，数据加载器在 Step 3 接手微批。[Step 1 训练入口][train] · [教程最终训练入口][tutorial-final]

### 0.2 任务全景图 · 一次运行走到哪里？

沿一个训练进程从启动走到第一次参数更新。

```text
torchrun → train.py → distributed setup
                            │
                            ▼
                      build Llama + AdamW
                            │
                            ▼
tokens + targets ──→ one training update   ← Step 1
                            │
                            ▼
                     updated Llama weights
```

**下一张图打开 `one training update`。** 跟着输入进入 Llama，拿回预测，再看 AdamW 怎样更新这份模型的权重。到 Step 2，视线会移回上方的 `distributed setup`，看默认进程组怎样进一步划分出协作伙伴。

## 1. 章首 · 一批 token 怎样完成一次参数更新？

`train.py` 建好 Llama，把它的参数交给 AdamW，然后分别随机生成 `input_ids` 和 `target_ids`。从左边的 `input_ids` 出发，沿箭头走一圈。

```text
             ┌───────── Llama ──────────┐
input_ids ──→│ forward(input_ids)       │──→ logits ─┐
             └──────────▲───────────────┘            ├─→ cross_entropy ─→ loss
                        │ weights       target_ids ──┘                      │
                        └── AdamW.step() ←── param.grad ←── backward() ←────┘
```

**上半圈做预测，下半圈改参数。** `input_ids` 进入 Llama，`target_ids` 在模型外与 `logits` 相遇。底边的箭头回到 Llama，因为 AdamW 更新的正是这个模型的权重。[训练脚本][train]

## 2. 章中 · 打开总图里的 Llama

**当前位置是 `input_ids → Llama → logits`。** 输入是一批词表编号，出口是每个位置对各个候选 token 的预测分数。

### 2.1 Llama.forward 怎样走完整个模型？

```text
input_ids → embedding → [DecoderLayer × N] → final_norm → final_proj → logits
```

<details open>
<summary>查看源码 · Llama.forward</summary>

```python
x = self.embedding(input_ids)
for layer in self.decoder_layers:
    x = layer(x)
x = self.final_norm(x)
logits = self.final_proj(x)
return logits
```

</details>

每个 token ID 从嵌入矩阵中选出一行向量。沿图读到 `layer(x)` 时，就到了下面要打开的位置。[Llama.forward][model]

#### 2.1.1 打开 layer(x)，一个解码层做了什么？

**现在还在总图的 Llama 框里。** 这一层接住隐藏状态 `x`，经过两次残差相加，交回本层输出 `y`。

```text
x ──┬───────────────────────→ (+) ─→ h
    └─→ RMSNorm ─→ attention ──┘

h ──┬───────────────────────→ (+) ─→ y
    └─→ RMSNorm ─→ MLP ────────┘
```

<details open>
<summary>查看源码 · DecoderLayer.forward</summary>

```python
cos, sin = self.cos, self.sin
x = x + self.attention(
    self.input_layernorm(x), cos, sin, attention_mask, position_ids
)
x = x + self.mlp(self.post_attention_layernorm(x))
return x
```

</details>

图里的两个加号对应源码里的两次 `x = x + …`。第一次得到图中的 `h`，第二次得到 `y`。`return x` 把结果交回 2.1 的循环。[DecoderLayer.forward][model]

### 2.2 返回的 logits 交回到哪里？

<details open>
<summary>查看源码 · 训练脚本接收模型输出</summary>

```python
outputs = model(input_ids=input_ids)
```

</details>

左边的 `outputs` 接住 2.1 返回的 `logits`。到这行，视线就从 Llama 框里回到了总图。[训练脚本的调用位置][train]

## 3. 章中 · 回到训练脚本，沿下半圈更新权重

### 3.1 预测和目标在哪里相遇？

<details open>
<summary>查看源码 · 计算交叉熵</summary>

```python
target_ids = target_ids.reshape(-1)
outputs = outputs.view(-1, model_config.vocab_size)
loss = F.cross_entropy(outputs, target_ids)
```

</details>

脚本把每个位置的预测分数排成一行，配上该位置的目标编号，算出本次前向的损失。

### 3.2 哪一行写梯度，哪一行改权重？

<details open>
<summary>查看源码 · 反向传播与优化器更新</summary>

```python
loss.backward()
optimizer.step()
```

</details>

`backward()` 把梯度留在参数的 `.grad` 上。AdamW 创建时接手了 `model.parameters()`，此处据梯度更新这些权重，底边的箭头就回到了 Llama。[训练脚本][train]

末尾打印的仍是更新前算出的 loss。[用三词实验比较更新前后的 loss](gradient-example.md)

**Megatron 0.19.2 对照**　前后向调度 → 完成梯度同步 → `optim.step()`。官方小例子使用 TP=2、PP=1。[对照源码][megatron]

## 4. 章末 · 把刚打开的部分放回原图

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

对着章首看，原来写着 `forward(input_ids)` 的框，现在能看出模型由什么构成、数据怎样穿过去，以及优化器最终更新的是谁。

**接到 Step 2。** Step 1 已经初始化了默认进程组。现在把视角从一个训练进程移到多个进程，每个进程怎样找到自己的并行伙伴？[Step 2 的进程组管理器][groups]

[route]: ../../../../README.md
[train]: ../../../../../../../../picotron_tutorial/step1_modeling/train.py
[tutorial-final]: ../../../../../../../../picotron_tutorial/step8_pipeline_parallel_1f1b/train.py
[model]: ../../../../../../../../picotron_tutorial/step1_modeling/model.py
[megatron]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/examples/run_simple_mcore_train_loop.py
[groups]: ../../../../../../../../picotron_tutorial/step2_process_group_manager/process_group_manager.py
