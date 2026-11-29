# Picotron Step 1 · 从项目全景进入一次参数更新

当读者能跟完一次更新，却说不清这次更新在整个项目的哪里时，可参考本章的图与代码。以下图块取自[完整章节](../../../../00-repo-reading/repositories/picotron/topics/01-training-basics/steps/step-001-modeling/README.md)。教程源码固定在 `8c14c925`。

## 读前定位 · 谁参与，打开哪一格

```text
torchrun ──starts──→ train.py (one per rank)
                        ├── sets up ──→ ProcessGroupManager
                        ├── reads ────→ MicroBatchDataLoader
                        ├── builds ───→ Llama
                        └── creates ──→ AdamW ──updates──→ Llama weights
```

这张图展示八步教程逐步搭出的系统。第一步只需沿下方两条线认识 Llama 和 AdamW。进程组管理器到 Step 2 加入，微批加载器到 Step 3 加入。读者可以在系列全貌里辨认本步的真实范围。[Step 1 训练入口](https://github.com/huggingface/picotron_tutorial/blob/8c14c925e2069ec2756cdf1510ed2b8bb56a098e/step1_modeling/train.py#L64) · [教程最终训练入口](https://github.com/huggingface/picotron_tutorial/blob/8c14c925e2069ec2756cdf1510ed2b8bb56a098e/step8_pipeline_parallel_1f1b/train.py#L116)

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

下一张图打开 `one training update`。任务全景中的结果是更新后的 Llama 权重，随后放大的图也要解释这份结果如何产生。

## 章首基线 · 从预测走回同一份权重

```text
             ┌───────── Llama ──────────┐
input_ids ──→│ forward(input_ids)       │──→ logits ─┐
             └──────────▲───────────────┘            ├─→ cross_entropy ─→ loss
                        │ weights       target_ids ──┘                      │
                        └── AdamW.step() ←── param.grad ←── backward() ←────┘
```

输入与目标在不同位置进入。底边回到 Llama，因为优化器已接手 `model.parameters()`。后面的每次下钻都可以回到这个闭环。[优化器与训练步](https://github.com/huggingface/picotron_tutorial/blob/8c14c925e2069ec2756cdf1510ed2b8bb56a098e/step1_modeling/train.py#L70)

## 章中下钻 · 子节从父节的一行进入

**2.1 · 总图中从 input_ids 到 logits 的一段。** 先找到外层循环里的 `layer(x)`。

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

**2.1.1 · 打开上面那一行。** 解码层接住隐藏状态，经过两次残差相加，交回同形状的隐藏状态。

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

`return x` 回到 2.1 的 `for layer in self.decoder_layers`。所有层完成后，`return logits` 再回到训练脚本的 `outputs = model(input_ids=input_ids)`。层级编号在这里帮助读者沿同一调用进入和返回。局部图始终可见，两个源码块默认展开，各自可以点击标题收起。[解码层](https://github.com/huggingface/picotron_tutorial/blob/8c14c925e2069ec2756cdf1510ed2b8bb56a098e/step1_modeling/model.py#L112) · [模型前向](https://github.com/huggingface/picotron_tutorial/blob/8c14c925e2069ec2756cdf1510ed2b8bb56a098e/step1_modeling/model.py#L141) · [调用现场](https://github.com/huggingface/picotron_tutorial/blob/8c14c925e2069ec2756cdf1510ed2b8bb56a098e/step1_modeling/train.py#L82)

## 章末累计图 · 把解码层放回章首的位置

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

章首的 `forward(input_ids)` 已展开为嵌入、解码层和词表投影。沿相同位置的 `logits` 箭头返回损失计算，再沿底边看权重更新，读者可以直接对读章首和章末。

接到 Step 2 时，任务全景的标记移到 `distributed setup`。读取顺序进入下一章，代码则回到建模前的初始化。本章形成的训练闭环仍是下游的同一段流程。[Step 2 建组调用](https://github.com/huggingface/picotron_tutorial/blob/8c14c925e2069ec2756cdf1510ed2b8bb56a098e/step2_process_group_manager/train.py#L63)
