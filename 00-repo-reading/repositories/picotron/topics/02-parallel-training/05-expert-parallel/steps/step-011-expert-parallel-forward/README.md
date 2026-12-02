# Step 011 · Expert Parallel 前向：E 怎样找到两位专家，再回到原位置？

Step 010 跟着 E 走过 attention。现在跟着同一个位置的隐藏向量 `x_E` 进入前馈层。Picotron 在这里使用稠密 MLP；本章切换到 Megatron Core 0.19.2，沿 `MoELayer.forward` 看一次专家并行前向。 [Picotron 的前馈层](../../../../../../../../../picotron/picotron/model.py) · [Megatron 层入口][layer] · [MoE 主流程][flow]

```text
章节    主图位置    这一节要看清什么
1       章首        只追 E：一个输入经过两位专家，怎样得到一个输出？
2       ①–⑩        把 E 放回微批，看两张卡完整的去程和回程
  2.1   ②           选专家：为什么选 1 和 3？0.7 和 0.3 从哪来？
  2.2   ③–⑥         送输入：怎样分段发送，让 x_E 和 0.3 一起到达专家 3？
  2.3   ⑦           算贡献：专家交给回程的是哪一行向量？
  2.4   ⑧–⑩         收结果：怎样找回来源卡，再把 E₁ 和 E₃ 加回原行？
3       章末        只追 E：两份贡献怎样回到 rank 0，再加回原行 0？
```

## 1. 章首 · 只跟着一个 E 走

Step 004 中，E 进入一个 MLP，得到一个四维输出。本例中，每位专家都有一套 MLP 参数，router 为 E 选两位专家。沿两列向下读，看到最后，E 仍对应一行四维输出。

```text
                         rank 0                         rank 1
输入                     x_E[4]
                          │
选择                     E → 专家 1，权重 0.7
                           → 专家 3，权重 0.3
                          │
分发                     (x_E, 0.7) 留在本卡            (x_E, 0.3) 从 rank 0 收到
                          ↓                              ↓
计算                     E₁ = 0.7 × MLP₁(x_E)           E₃ = 0.3 × MLP₃(x_E)
                          ↓                              │
回收                     E₁ 留在 E 的来源卡  ←────────── E₃ 发回 E 的来源卡
                          ↓
输出                     原位置 E：y_E[4] = E₁ + E₃
```

本例取 EP=2、四个路由专家、softmax top-2，其他并行维度取 1。使用普通 `alltoall` dispatcher 和无 bias 的 grouped MLP 路径，不启用共享专家、token 丢弃或容量填充。以下数值用于手算。 [专家归属][owner]

---

## 2. 章中 · 把 E 放回微批，看完整的去程和回程

E、F、G、H 是四个 token 位置。图里的 `E→3` 表示**给专家 3 的输入行**；`E₃` 表示**专家 3 给 E 的已加权输出行**。先看左侧节号，再沿两个 rank 向下读。

```text
小节    阶段                  rank 0                          rank 1
─────   ──────────────────    ────────────────────────────    ────────────────────────────
起点    ① 卡上已有            输入 E、F ｜ 专家 0、1          输入 G、H ｜ 专家 2、3
                              ↓                               ↓
§2.1    ② 逐行选择专家        E → 1 (0.7), 3 (0.3)            G → 0, 2
                              F → 2, 3                        H → 2, 3
                              ↓                               ↓
§2.2    ③ 按目标卡分段        给 rank 0：[E→1]                给 rank 0：[G→0]
                              给 rank 1：[F→2, E→3, F→3]      给 rank 1：[G→2, H→2, H→3]
                              ↓                               ↓
        ④ 去程统一收发        └──── EP 组 all_to_all：先交换隐藏向量，再交换路由权重 ────┘
                              ↓                               ↓
        ⑤ 按来源收到输入      来自 rank 0：[E→1]              来自 rank 0：[F→2, E→3, F→3]
                              来自 rank 1：[G→0]              来自 rank 1：[G→2, H→2, H→3]
                              ↓                               ↓
        ⑥ 按本地专家归拢      专家 0 ← [G]                    专家 2 ← [F, G, H]
                              专家 1 ← [E]                    专家 3 ← [E, F, H]
                              ↓                               ↓
§2.3    ⑦ 计算已加权贡献      专家 0 → [G₀]                   专家 2 → [F₂, G₂, H₂]
                              专家 1 → [E₁]                   专家 3 → [E₃, F₃, H₃]
        放大 E                E₁ = 0.7 × MLP₁(x_E)            E₃ = 0.3 × MLP₃(x_E)
                              ↓                               ↓
§2.4    ⑧ 按原来源准备回程    回 rank 0：[E₁]                 回 rank 0：[F₂, E₃, F₃]
                              回 rank 1：[G₀]                 回 rank 1：[G₂, H₂, H₃]
                              ↓                               ↓
        ⑨ 回程统一收发        └──── EP 组 all_to_all：将已加权贡献送回 token 的来源卡 ────┘
                              ↓                               ↓
        ⑩ 按原 token 行累加   原位置 E：y_E = E₁ + E₃         原位置 G：y_G = G₀ + G₂
                              原位置 F：y_F = F₂ + F₃         原位置 H：y_H = H₂ + H₃
```

### 2.1 E 为什么选中专家 1 和 3，各占多少？

<details open>
<summary>② 路由打分与专家选择</summary>

看主图②。rank 0 的 router 用 `x_E` 为四位专家打分，取分数最高的两位，再在入选分数之间做 softmax。

```text
专家编号            0       1       2       3
router logits[E]   -1     ln(7)    -2     ln(3)
routing_map[E]      0       1       0       1
probs[E]            0      0.7      0      0.3
```

入选只看排名，即使四个分数都为负数，仍取最大的两个。本例入选分数取指数后分别是 7 和 3，因此专家 1 的权重是 `7/(7+3)=0.7`，专家 3 的权重是 `3/(7+3)=0.3`。

```python
# Router 打分；以无 bias 投影为例
logits = self.gating(input)                                               # logit[E,j] = x_E · w_router[j]

# top-k 路径选编号、算权重（跨函数摘录）
scores, top_indices = compute_topk(logits, topk, num_groups, group_topk)  # 本例选出 1、3
probs = torch.softmax(scores, dim=-1, dtype=torch.float32)                # 入选权重 [0.7, 0.3]
```

把入选权重按编号写回四列，就得到表里的 `probs[E]`。此时 E 仍在 rank 0，下一节用这两张表分发。 [Router 打分][router] · [top-k 与权重写回][topk]

</details>

---

### 2.2 x_E 和 0.3 分两次发送，到了 rank 1 怎样对上？

<details open>
<summary>③–⑥ 分发、接收与本地排列</summary>

看主图③–⑥。这里只跟 rank 0 的两行原输入 E、F。每个路由权重属于一对「输入 token、目标专家」，例如 `p_E3` 是 E 给专家 3 的权重，`p_F3` 是 F 给同一位专家的权重。

```text
§2.2 · 只追踪 rank 0 的 E、F，从上往下读 ↓

                          来源 rank 0
§2.1 已给出的结果          输入 E（原行 0）                  输入 F（原行 1）
                          E → 专家 1，p_E1 = 0.7            F → 专家 2，p_F2
                          E → 专家 3，p_E3 = 0.3            F → 专家 3，p_F3
                                        ↓
                          四条「输入 → 专家」记录按目标专家排列

③ rank 0 的发送缓冲区     给 rank 0         │ 给 rank 1
发送行号                  0                 │ 1                2                3
输入 → 目标专家           E → 专家 1        │ F → 专家 2       E → 专家 3       F → 专家 3
隐藏向量与路由权重        (x_E, 0.7)        │ (x_F, p_F2)      (x_E, 0.3)       (x_F, p_F3)
留在来源卡的原行号        0                 │ 1                0                1
                          └──── 1 行 ────┘    └─────────────── 3 行 ───────────────┘
                                        ↓
④ 统一收发                隐藏向量和路由权重分别交换，两次都沿上面的分界线切分
                                        ↓
⑤ 接收卡                  ┌──────── rank 0 ────────┐        ┌────────── rank 1 ──────────┐
⑥ 卡上的专家              专家 0          专家 1            专家 2           专家 3
   来自 rank 0 的输入     ·               (x_E, 0.7)        (x_F, p_F2)      (x_E, 0.3)
                                                                             (x_F, p_F3)
```

图③的外层函数 `dispatch_preprocess` 准备发送缓冲区，其中的 `permute` 排列输入和权重。图④的 `token_dispatch` 使用这些缓冲区进行交换。以下代码按普通、非融合路径裁剪。

#### ③ 准备发送：专家 0 的空段在哪里？

<details open>
<summary>路由计数与输入排列</summary>

只看 rank 0 的原输入 `[E,F]`。E 是第 0 行，F 是第 1 行。沿专家编号从左往右读：

```text
目标专家             专家 0     专家 1     专家 2     专家 3
从 rank 0 取几行        0          1          1          2
取原输入的哪几行       []         [0]        [1]       [0,1]
得到的输入             []         [E]        [F]       [E,F]
                                  └──── 顺次排成 E、F、E、F ────┘
```

```python
# preprocess：按专家列计数，保留空段
num_local_tokens_per_expert = routing_map.sum(dim=0).long()  # [0, 1, 1, 2]

# permute：按已选位置对应的原行号，取出要发送的隐藏向量
permuted_input = tokens.index_select(0, sorted_indices)    # [0, 1, 0, 1] → [E, F, E, F]
```

这是两个函数的摘录。**段长**回答“每位专家占几行”，**原行索引**回答“每行从 E、F 中取谁”。专家 0 占零行，因此专家 1 取到缓冲区的第一行 E。 [计算分段][splits] · [排列并保存索引][perm] · [按路由位置取权重和输入行](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/moe_utils.py)

</details>

#### ④–⑤ 交换并返回：怎样让 E 和 0.3 到达同一位置？

<details open>
<summary>两次通信与返回值</summary>

③ 已经排好输入和权重。现在沿竖线切开两个缓冲区，分别发送：

```text
rank 0 的发送缓冲区      给 rank 0  │ 给 rank 1
④ 第一次：隐藏向量          x_E     │ x_F     x_E     x_F
④ 第二次：路由权重          0.7     │ p_F2    0.3     p_F3
                                     └──── 同一段的三行 ────┘
⑤ rank 1 收到这一段                   第1行   第2行   第3行
                                               ↑
                                         x_E 配 0.3
```

```python
# token_dispatch：两个调用只换载荷，收发分段相同（参数裁剪）
global_input_tokens = all_to_all(
    self.ep_group, permutated_local_input_tokens, self.output_splits, self.input_splits
)
global_probs = all_to_all(
    self.ep_group, permuted_probs, self.output_splits, self.input_splits
)
return global_input_tokens, global_probs  # ⑤ 交出已收到的两个缓冲区
```

rank 0 的 `input_splits=[1,3]` 表示一行给本卡、三行给 rank 1。**先按同一顺序排列，再按同一边界发送**，因此 rank 1 在第二个位置同时找到 `x_E` 和它的权重 0.3。 [交换和返回][send]

</details>

#### ⑥ 卡内归拢：专家 3 怎样取齐 E、F、H？

<details open>
<summary>按本地专家切分与拼接</summary>

现在站在 rank 1。分发前，各 rank 已收集按专家统计的行数。rank 1 知道，每个来源送来的行该怎样切给本地两位专家：

```text
                         专家 2 的段         专家 3 的段
来自 rank 0               [F]      1 行       [E,F]    2 行
来自 rank 1               [G,H]    2 行       [H]      1 行
                            ↓                   ↓
按专家拼好                [F,G,H]             [E,F,H]
```

```python
# dispatch_postprocess 调用 sort_chunks_by_idxs；下面是普通路径中的两行
input = torch.split(input, split_sizes.tolist(), dim=0)
output = torch.cat([input[i] for i in sorted_idxs.tolist()], dim=0)
```

横着读两条来源行，`split` 的段长是 `[1,2,2,1]`。竖着读专家 3 这一列，`cat` 把 `[E,F]` 和 `[H]` 拼成 `[E,F,H]`。权重按相同顺序拼成 `[0.3,p_F3,p_H3]`。**到这里，§2.2 的任务就完成了：每位专家已经拿到自己的输入行和逐行对应的权重。** [接收端重排调用][sort] · [切分并拼接输入和权重](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/moe_utils.py)

</details>

</details>

---

### 2.3 专家收到输入和路由权重后，交给回程的是什么？

<details open>
<summary>⑦ 专家的已加权输出</summary>

看主图⑦。§2.2 把同一个 `x_E` 交给两位专家：专家 1 配 0.7，专家 3 配 0.3。两位专家各用自己的 MLP 处理 E，再按各自的路由系数给出贡献。假设这一次算出的数值如下。 [本地专家计算入口][expert-call]

```text
                     rank 0 · 专家 1                 rank 1 · 专家 3
收到的输入与系数     x_E，0.7                        x_E，0.3
                         ↓                               ↓
专家 MLP 的结果      MLP₁(x_E) = [2,0,0,0]           MLP₃(x_E) = [0,4,0,0]
                         ↓ × 0.7                         ↓ × 0.3
交给回程的贡献       E₁ = [1.4,0,0,0]                E₃ = [0,1.2,0,0]
```

**到这里，E 有两份已加权贡献，各在一张卡上。** §2.4 接着看 `E₃` 怎样回到 rank 0，与 `E₁` 加到 E 的原位置。

<details open>
<summary>源码中，0.3 具体乘在哪里？</summary>

```python
intermediate_parallel = intermediate_parallel * permuted_probs
```

只看专家 3 处理 E 的那一行：`intermediate_parallel` 是激活后的中间向量，`permuted_probs` 在该行是 0.3，整行的每个特征都乘这个系数。随后执行无 bias 的线性投影 `linear_fc2`。因为这次投影是线性的，先乘 0.3 再投影，与图中写的 `0.3 × MLP₃(x_E)` 等价。 [权重与第二次投影][mlp]

</details>
</details>

---

### 2.4 两份贡献回到 rank 0，怎样加回 E 的原位置？

<details open>
<summary>⑧–⑩ 回程交换与原行累加</summary>

**先看完整回程。** §2.3 结束时，专家 1 给 E 的贡献 `E₁` 在 rank 0，专家 3 给 E 的贡献 `E₃` 在 rank 1。沿着 E₃ 从上往下读，看它在哪一步换了排列、在哪一步换了卡、最后在哪一步加回 E。

```text
阶段                  rank 0                             rank 1
──────────────────    ───────────────────────────────    ───────────────────────────────
§2.3 专家算完         专家 0：[G₀]                       专家 2：[F₂, G₂, H₂]
                      专家 1：[E₁]                       专家 3：[E₃, F₃, H₃]
                         ↓                                  ↓
⑧ 按来源卡排好        回 rank 0：[E₁]                    回 rank 0：[F₂, E₃, F₃]
                      回 rank 1：[G₀]                    回 rank 1：[G₂, H₂, H₃]
                         ↓                                  ↓
⑨ 统一回传            └──────────── EP 组 all_to_all：各段回到来源卡 ────────────┘
   收到的贡献          [E₁, F₂, E₃, F₃]                   [G₀, G₂, H₂, H₃]
                         ↓
⑩ 放大 rank 0         去程排列          E→1      F→2      E→3      F→3
                      回来的贡献        E₁       F₂       E₃       F₃
                      保存的原行号      0        1        0        1
                                       ↓        ↓        ↓        ↓
                      原位置 E（0）     E₁               + E₃       → y_E
                      原位置 F（1）              F₂               + F₃ → y_F
```

#### ⑧ 为什么先排一次？

<details open>
<summary>恢复来源卡分段</summary>

看右列的 E₃。专家刚算完时，它和 F₃、H₃ 放在一起，因为三行都由专家 3 算出。现在 E、F 要回 rank 0，H 要回 rank 1，所以 `combine_preprocess` 撤销去程⑥的专家排序，把 E₃ 排进**回 rank 0 的那一段**。此时 E₃ 的数值仍是 `[0,1.2,0,0]`，它也仍在 rank 1。 [准备回程][back]

</details>

#### ⑨ 哪一步真正把 E₃ 送回去？

<details open>
<summary>回程交换的收发计数</summary>

`token_combine` 执行回程 `all_to_all`。沿用 rank 0 的计数：去程发出 `[1,3]`、收到 `[1,1]`；回程发出 `[1,1]`、收到 `[1,3]`。于是 rank 0 从本卡分段取回一行 E₁，从 rank 1 取回三行 F₂、E₃、F₃。**E₁ 和 E₃ 已经回到同一张卡，此时仍占两行。** [回程交换][back]

</details>

#### ⑩ 怎样知道 E₃ 要加给 E？

<details open>
<summary>用去程索引累加</summary>

看原图里最重要的两行：回来的贡献是 `[E₁,F₂,E₃,F₃]`，§2.2 保存的原行号是 `[0,1,0,1]`。`combine_postprocess` 调用 `unpermute`，把标为 0 的两份贡献累加到 E，把标为 1 的两份累加到 F。[按原行累加][unperm]

沿用 §2.3 的数值：

```text
E 的原位置得到 y_E = E₁ + E₃ = [1.4,0,0,0] + [0,1.2,0,0] = [1.4,1.2,0,0]
```

</details>

</details>

---

## 3. 章末 · E 怎样回到原位置？

```text
           rank 0                              rank 1                         对应阶段
输入       x_E[4]                                                             ① 起点
            │
选择       E → 专家 1（0.7）、专家 3（0.3）                                   ②     §2.1
            │
分发       (x_E, 0.7) 留在本卡                 (x_E, 0.3) 从 rank 0 收到       ③–⑥   §2.2
           本卡记住：两份记录都来自原行 0
            ↓                                   ↓
计算       E₁ = 0.7 × MLP₁(x_E)                E₃ = 0.3 × MLP₃(x_E)           ⑦     §2.3
            ↓                                   │
回收       E₁ 留在本卡     ←────────────────── E₃ 排入回程段，发回 rank 0      ⑧–⑨   §2.4
            ↓
输出       按原行 0 累加：y_E[4] = E₁ + E₃                                    ⑩     §2.4
```

⑨结束时，E₁ 和 E₃ 同在 rank 0，仍占两条记录。⑩使用去程保存的原行号 0，将两份贡献加到 E 的原位置，下一层读取一行 `y_E`。

<details>
<summary>对照 Megatron 实现：调用树与六处前向调用</summary>

```text
TransformerLayer._forward_mlp
└─ MoELayer.forward                         ① 起点：E 在 rank 0，专家 3 在 rank 1
   ├─ route                                 ② 选中专家 1、3，得到权重 0.7、0.3
   ├─ preprocess
   │  └─ dispatch_preprocess                ③ 排列输入与权重，保存原行索引
   ├─ dispatch
   │  └─ token_dispatch                     ④ 交换输入与权重 → ⑤ 得到接收缓冲区
   ├─ routed_experts_compute
   │  ├─ dispatch_postprocess               ⑥ 把收到的行归到本地专家
   │  ├─ experts                            ⑦ 算出已加权贡献 E₁、E₃
   │  └─ combine_preprocess                 ⑧ 按来源卡排好待回传的贡献
   ├─ combine
   │  └─ token_combine                      ⑨ 把 E₃ 发回 rank 0
   └─ postprocess
      └─ combine_postprocess → unpermute    ⑩ 按原行号累加，得到 y_E = E₁ + E₃
```

```python
probs, routing_map = self.route(hidden_states, padding_mask)
hidden_states, probs = self.preprocess(hidden_states, probs, routing_map)
dispatched_input, probs = self.dispatch(hidden_states, probs)
output, mlp_bias = self.routed_experts_compute(dispatched_input, probs)
output = self.combine(output)
output = self.postprocess(output, shared_expert_output)
```

</details>

[Megatron 前向编排][flow] · [EP 专题与五维分组](../../README.md)

[layer]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/transformer_layer.py#L916-L932
[flow]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/moe_layer.py#L650-L687
[owner]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/moe_layer.py#L178-L194
[router]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/router.py#L840-L868
[topk]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/moe_utils.py#L839-L895
[splits]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/token_dispatcher.py#L539-L589
[perm]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/token_dispatcher.py#L618-L673
[send]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/token_dispatcher.py#L693-L719
[sort]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/token_dispatcher.py#L745-L787
[mlp]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/experts.py#L853-L902
[back]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/token_dispatcher.py#L789-L899
[unperm]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/moe_utils.py#L549-L571
[expert-call]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/moe_layer.py#L529-L563
