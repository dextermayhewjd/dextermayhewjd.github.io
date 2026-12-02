# Expert Parallel · 专题阅读记录

用户：好的，那么现在看一下下面的 Expert Parallel。

助手：我会先看本地 EP 专题入口和它指向的源码，再沿用 token E，定位它从选中 expert 到需要跨卡发送的那一步。

助手：**Expert Parallel（EP）把一层里的不同专家放在不同 GPU 上。** 从你读过的 Step 004 接过来最好理解：Picotron 的稠密前馈层让每个 token 经过同一个 MLP。换成 MoE 前馈层后，这一层有多个各自持有权重的专家 MLP，router 根据每个 token 的隐藏向量，选出这次要用的专家。Picotron 当前阅读版本实现的是稠密 MLP，所以 EP 沿专题已固定的 Megatron 源码来读。[Picotron 的 MLP 入口](/home/hongshi/projects/picotron/picotron/model.py:222) · [Megatron 的 MoE 前向流程](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/moe_layer.py#L562-L574)

**先只跟一个 token E。** 假设它的隐藏向量 `x_E` 起初在 rank 0。两张卡各放两个专家，router 给 E 选中了专家 1 和专家 3，路由权重分别为 0.7 和 0.3。数字是教学示例。

```text
                      rank 0                         rank 1
持有的专家            专家 0、专家 1                 专家 2、专家 3

E 的输入              x_E
                       ├─ 本地交给专家 1
                       └─ 发送 x_E ────────────────→ 专家 3 收到 x_E

各自计算              专家 1(x_E)                    专家 3(x_E)
E 的原位置            收回远端结果 ←─────────────────┘

这一层给 E 的输出      0.7 × 专家 1(x_E) + 0.3 × 专家 3(x_E)
```

这里有一个和 Step 004 很接近、又容易混淆的地方。**TP 的两张卡共同完成同一个 MLP 的矩阵乘法；上图的两张卡分别用专家 1 和专家 3 的权重，对同一个 `x_E` 各算一次。** 专家权重留在各自的卡上。需要跨卡的是送往专家 3 的输入，以及送回 E 原位置的那份结果。

**第一处源码只看 `MoELayer.route` 的两个返回值。** 把它们读成 E 的一行，就能分清谁决定计算、谁负责通信：

```text
专家编号          0       1       2       3
routing_map[E]   否      是      否      是     → 哪些专家要算 E
probs[E]          0      0.7      0      0.3    → 各自结果占多少
```

读到这里先抓住一个交接：**router 选出的是专家编号。** 因为专家 3 部署在 rank 1，后面的 dispatcher 才需要把 `x_E` 送过去。下一处值得打开的就是这根发送箭头：当同一个微批里还有其他 token 时，dispatcher 怎样把发往 rank 1 的那些向量整理到一起？[Megatron 路由与分发入口](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/moe_layer.py#L406-L460)

用户：我可以理解为，在解析对应的一个 embedding 时，会考虑到底分配给哪一个专家层，通过某一个特定的专家层实现对应的 MLP 的矩阵变化，而并非通过这种方式将前馈层做大做宽，需要来直接修改对应的 token 的 embedding 的维度。？

助手：我会沿用刚才的 token E，把 router 选择的专家数和 `x_E` 的隐藏维度放在一起看。

助手：对。你抓住的是：**router 决定由哪些专家处理这个 token，而 token 进出这一层的隐藏维度可以保持一样。**

把“分给哪一个专家层”再说精确一点：E 已经走到了模型的某一层，这一层的前馈部分是 MoE。router 读取 E **在当前层的隐藏向量** `x_E`，从**同一层并列的多个专家 MLP** 中挑出一个或几个。这里的 `x_E` 已经经过前面各层的计算，比“最初查表得到的 embedding”更准确。

沿用刚才的 top-2 例子，假设模型隐藏维度是 4，每个专家的中间维度是 8：

```text
                         专家 1：4 维 → 8 维 → 4 维，得到 y₁
x_E（4 维）→ router 选中 ┤
                         专家 3：4 维 → 8 维 → 4 维，得到 y₃

E 在这一层的前馈输出 = 0.7 × y₁ + 0.3 × y₃ → 仍是 4 维
```

图里有三个可以独立理解的数：**4 维**决定 token 交给下一层时向量有多长；**8 维**决定一个专家内部的 MLP 有多宽；**专家数**决定 router 有多少套不同的 MLP 权重可选。比如把专家从 4 个增加到 8 个，同时保持 top-2，每个 token 仍只经过选中的两套 MLP，输出仍是 4 维。模型增加的是可选择的参数容量。

再接回 **Expert Parallel**：上图的选择和加权属于 MoE。把专家 1 放在 rank 0、专家 3 放在 rank 1，才出现 EP 的跨卡问题——权重各留在本卡，把同一个 4 维 `x_E` 送到选中的专家计算，再把结果送回 E 的位置。[Megatron 的路由、分发与合并](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/moe_layer.py#L562-L574)
