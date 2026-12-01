# Step 3 · 一段文本怎样变成训练用的输入和目标？

**训练基础**　[八步路线](../../../../README.md) · [上一章](../step-002-process-group-manager/README.md) · [教程训练入口][train]

## 1. 章首 · 接回 Step 02 的 rank 0

```text
                         rank 0 / GPU 0                 rank 1 / GPU 1                 Step 03 在这里改了什么
torchrun                      │                              │
                              ▼                              ▼
Step 2 · 建组
  TP 成员名单            [0, 1]                         [0, 1]
  我在 TP 组的位置       0                              1
                              │                              │
                              ▼                              ▼
Step 1 · 各自更新
  输入                   input_ids                      input_ids                      ← ① 每轮取 batch = next(dataloader)
                              ↓                              ↓                             从 batch["input_ids"] 取输入
  完整 Llama             embedding                      embedding
                              ↓                              ↓
                         DecoderLayer × N               DecoderLayer × N
                              ↓                              ↓
                         final_norm → final_proj        final_norm → final_proj
                              ↓                              ↓
  模型输出               logits                         logits
                              ↓                              ↓
  计算损失               cross_entropy(logits,          cross_entropy(logits,
                                       target_ids)                    target_ids)      ← ① 从同一批的 batch["target_ids"] 取目标
                              ↓                              ↓
  反向传播               loss.backward()                loss.backward()                ← ② 本例先把微批的平均 loss 除以 3，再反向
                              ↓                              ↓
  参数上的梯度           param.grad                     param.grad                     ← ② 第 1、2 次到这里，回到 ① 取下一批
                              ↓                              ↓
  优化器更新             AdamW.step()                   AdamW.step()                   ← ② 第 3 次反向完成后，才更新一次
                              ↓                              ↓
  结果                   updated weights                updated weights
```

沿左列看 rank 0。它从哪里拿到 `input_ids` 和 `target_ids`？从清空梯度到更新权重，中间要取几次数据？

## 2. 章中 · 打开 rank 0 的一次参数更新

沿用 Step 02 的 TP=2、DP=1。为了能数清图中的每一次交接，设每条样本有 4 个预测位置（`seq_len=4`），每个微批有 2 条样本（`micro_batch_size=2`），一次更新累积 3 个微批（`grad_acc_steps=3`）。字母 A–I 代表文本编码后的 token ID。

```text
rank 0 的一次参数更新
  │
  ├─ optimizer.zero_grad()
  │
  ├─ 第 1 次取微批：next(dataloader) → 2 条样本
  │    放大其中一条 [A B C D E]
  │      input_ids  = [A B C D] → Llama → 4 个位置的 logits ─┐
  │      target_ids = [B C D E] ─────────────────────────────┴→ 交叉熵
  │    整个微批的平均 loss ÷ 3 → backward() → 梯度留在参数上
  │
  ├─ 第 2 次取微批：再取 2 条 → 前向、算 loss、反向 → 梯度累加
  ├─ 第 3 次取微批：再取 2 条 → 前向、算 loss、反向 → 梯度累加
  │
  └─ optimizer.step() → updated weights
```

### 2.1 第一次 `next(dataloader)` 取到什么？

跟着主图中的 rank 0，进入 `train_step()` 的第一次取数：

```python
batch = next(dataloader)
input_ids = batch["input_ids"].to(device)
target_ids = batch["target_ids"].to(device)
```

本例中，`input_ids` 和 `target_ids` 的形状都是 `[2, 4]`。沿行看，一行是一条样本；沿列看，这条样本有四个预测位置。下面只打开第一行。[训练源码][train]

### 2.2 放大第一条样本，为什么两个片段都含 E？

假设加载器为第一条样本取到了五个 token `[A B C D E]`。`collate_batch()` 把一个微批的样本叠成行，再对每一行切两次：

```python
input_ids = batch_input_ids[:, :-1].contiguous()
target_ids = batch_input_ids[:, 1:].contiguous()
```

| 第一条样本 | 位置 0 | 位置 1 | 位置 2 | 位置 3 |
| --- | --- | --- | --- | --- |
| `input_ids` 去掉末尾 | A | B | C | D |
| `target_ids` 去掉开头 | B | C | D | E |

看最后一列：模型读到 D，在这个位置给出一组 logits；交叉熵用 E 评价这组预测。**这就是输入长度为 4，原始片段却要多取一个 token 的原因。** [微批切片源码][loader]

再把文本延长到 I，就能看见**下一个片段从哪里开始**：

```text
连续文本     A B C D E F G H I

第一段       A B C D E          A→B   B→C   C→D   D→E
第二段               E F G H I  E→F   F→G   G→H   H→I
```

只看交界处的 `D→E` 和 `E→F` 就够了。第一段里，E 是 D 要预测的**目标**；第二段里，E 是预测 F 时的**输入**。如果第二段直接从 F 开始，就会漏掉 `E→F`。所以源码每次取 **5 个 token**，下一段的起点前进 **4 格**。[文本分块源码][loader]

### 2.3 回到整个微批，平均 loss 为什么还要除以 3？

刚才看的是第一条样本。回到主图里的第一个微批，两条样本各有四个预测位置，合起来是 **8 个位置**。训练代码把 logits 和目标按这八个位置对齐，然后执行：

```python
loss = F.cross_entropy(outputs, target_ids, reduction='mean') / dataloader.grad_acc_steps

loss.backward()
```

这一行有两层计算：

- **`reduction='mean'` 管当前微批。** 八个预测位置各有一个 loss，先取平均，得到这个微批的 loss。
- **`/ grad_acc_steps` 管这次参数更新。** 本例有三个等大的微批。每个微批都用自己的平均 loss 除以 3，再做反向。三份梯度累加起来，每个微批各占三分之一。[损失与反向源码][train]

### 2.4 收束一次更新 · 三次反向分别留下什么？

沿 rank 0 往下看。方括号里每个点代表一个预测位置，右列是本次反向结束时参数上的梯度。每一批的贡献都已按 §2.3 除以 3。[反向与优化器更新][train]

```text
rank 0      optimizer.zero_grad()

            本轮取到的两条样本                      backward() 后的 param.grad
第 1 批      样本 1 [· · · ·]  样本 2 [· · · ·]       第 1 批的贡献
第 2 批      样本 3 [· · · ·]  样本 4 [· · · ·]       第 1 + 2 批的贡献
第 3 批      样本 5 [· · · ·]  样本 6 [· · · ·]       第 1 + 2 + 3 批的贡献
                                                     ↓
                                                optimizer.step()
                                                     ↓
                                                updated weights
```

## 3. 章末 · 微批在完整训练流程中的位置

上一张图里的三行，在下面每个 rank 的训练流程里对应同一段循环：从取微批走到 `param.grad`。循环结束后，各自的 AdamW 更新本地权重。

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

两列是同一 TP 组的两个进程，各自的 DP 组大小为 1。按教程的公式换算全局样本数和训练 token 数。[加载器初始化][loader] · [训练计数][train]

```text
global_batch_size = micro_batch_size × grad_acc_steps × dp_world_size
                  = 2 × 3 × 1 = 6 条样本/更新

tokens_per_step   = global_batch_size × seq_len
                  = 6 × 4 = 24 个预测位置/更新
```

**Megatron Core 0.19.2 对照**　小训练循环里，`forward_step_func()` 同样先从迭代器取一个 batch。输入字段叫 `tokens`，监督目标叫 `labels`，二者一起传给 GPT 模型。[固定版本的取数与前向](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/examples/run_simple_mcore_train_loop.py#L141-L151)

进入 Step 4 时，继续跟着这批输入走进 DecoderLayer，看 TP 组怎样分担层内投影。

[本步带读记录](flow.md) · [下一章 · 两个 rank 怎样切分 MLP 权重？](../../../02-parallel-training/01-tensor-parallel/steps/step-004-tensor-parallel/README.md) · [Step 4 教程入口](../../../../../../../../picotron_tutorial/step4_tensor_parallel/train.py)

[train]: ../../../../../../../../picotron_tutorial/step3_dataloader/train.py
[loader]: ../../../../../../../../picotron_tutorial/step3_dataloader/dataloader.py
