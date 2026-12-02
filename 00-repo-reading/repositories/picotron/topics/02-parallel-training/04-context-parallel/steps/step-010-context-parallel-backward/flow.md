# Step 010 · 带读记录

用户：好的，那么再开一个 step 吧。那这边应该算当前 step 9 对吧？也就是说，context parallel forward，那么一会就应该看一下 context parallel backward。

助手：我先核对 Step 008 之后的编号和 CP 目录，把现有前向材料归到 Step 009，再给反向建立接续入口。

助手：现有路线到 Step 008，CP 前向正文和讨论记录都在专题根目录。我会用 `repo-reading-scope` 的方式整理 Step 010 的入口和阅读边界，当前进度仍指向 Step 009 的章末。

助手：对。Step 009 是 Context Parallel Forward，当前读到章末；Step 010 是 Context Parallel Backward，已建立阅读入口。下一步从 rank 1 的输出梯度 dout 开始，追踪 E 对 A～D 的 K/V 梯度怎样回到 rank 0。

用户：好的，现在看一下这边的 contact parallel backward 部分。

助手：我们进入 Step 010。我会沿用 Step 009 的 E，先画出 rank 1 收到什么梯度、算出什么，以及哪一份要送回 rank 0。

**Step 010 先跟住一份梯度：rank 1 算出了位置 E 的注意力输出，为什么反向时 rank 0 的 `v_A` 也会收到梯度？**

沿用 Step 009 的等分例子。E 对 A～E 的五个打分都为 0，所以前向时：

```text
out_E = 0.2 v_A + 0.2 v_B + 0.2 v_C + 0.2 v_D + 0.2 v_E
```

现在反向走到 attention。后续层已把 loss 对 `out_E` 的梯度传到 rank 1，这个向量就是 `dout_E`。假设它是 `[10, 5]`。前向时 `v_A` 以 0.2 的系数进入输出，所以反向时，**仅由查询 E 产生的那一份**就是 `0.2 × [10,5] = [2,1]`。这已经解释了为什么梯度要跨卡：这份贡献在持有查询 E 的 rank 1 算出来，原来的 `v_A` 却是 rank 0 投影出来的。

**对回源码，先读这两行。** 这里 `P` 是注意力权重矩阵：

```python
P = torch.exp(S - softmax_lse.unsqueeze(-1))
dV = torch.matmul(P.transpose(-2, -1), dO)
```

第一行正好接住上一章的 LSE。rank 1 再次拿到 ABCD 时，E 对 A 的打分是 0，前向保存的**整行**对数分母是 `ln 5`，于是恢复出 `P[E,A] = exp(0 − ln 5) = 1/5`。第二行把每个查询的贡献加到对应的 V 上。刚才手算的 `[2,1]` 就是其中 E 对 `v_A` 的那一项；实际代码还会加上其他查询的贡献。[块内反向源码](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:139)

**沿两卡图看这一份怎么回去：**

```text
                           rank 0                              rank 1
前向归属                   持有 K/V[ABCD]                      持有 Q[EFGH]，保存 out 和 LSE

反向第 0 轮                 用本地查询算 ABCD 的 dK、dV          用本地查询算 EFGH 的块内梯度
                           K/V[ABCD] 和已有的 dK、dV ────────→   分别通过两个通信对象接收

反向第 1 轮                                                    用 Q[EFGH] 给 ABCD 算新贡献
                                                             加到收到的 ABCD 梯度上
                           收到本地 ABCD 的累计 dK、dV   ←─────  发回累计结果
```

最后看返回值 `return dq, next_dk, next_dv, None, None` 就有了具体含义。**Q 留在原 rank，所以各轮对本地 Q 的贡献直接累加到 `dq`；K/V 块经过多个 rank，所以它的梯度沿环累加，最后由生成这块 K/V 的 rank 接回。** 这里返回的是 Q/K/V 张量的梯度，接下来才轮到本地投影层继续反向。[环上累积与返回](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:85)

用户：好的，那么按照这里的内容把对应的先构建一开始的对应的 steps 构建起来，一句说按照过往 steps 的格式来构建当前的 backward step。

助手：我会用 `repo-reading-chapter-flow`，对照 Step 009 的阅读目录、章首交接、章中推导和章末图来写 Step 010。主例继续追踪 E 对 `v_A` 的梯度，再接到两卡的实际收发顺序。

助手：Step 010 的 README 已按之前的步骤建好，包含阅读目录、章首交接图、三个章中小节和章末图。整章跟住同一份梯度：从 `dout_E = [10,5]` 恢复 E 对 A 的权重 1/5，算出 E 对 `v_A` 的贡献 `[2,1]`，再沿两轮通信看它怎样回到 rank 0。正文已准备好，当前阅读仍从章首开始；参数同步与更新等价性留作后续验证。

用户：我其实这边就开始不太明白。我首先知道，因为利用了别的 rank 的 attention，那么最对应的梯度回传的时候，就需要把这一部分给还回去。但是问题是，怎么把这样的梯度给还回去？还回去的过程中，应该是需要知道哪些部分是哪一块贡献的。但问题特别大的是，在当这里的 attention 是可能是多个 context parallel 并行的情况下面，要如何把这一系列的 logic 给还回去，是另外一个问题。

同时还有一个问题是，这边是怎么把每一把 loss 传递到给每一个 weight matrix 的计算部分呢？我其实就非常的不理解。

或者说与其像当前这样子，你来、我来一点点地去理解，不如你一开始就告诉我这边有哪些内容，然后的话，我们一点一点地去过。

助手：我先把 Step 010 的问题排成一张阅读地图，从 loss 一直连到权重梯度。这样后面每读一段源码，都知道它回答的是哪一个问题。

你问的两件事分别是：**一份梯度怎么算出来**，以及**算出来以后，哪张卡该接到它**。先把两件事放进同一张图。我们固定一个 loss，看位置 E 对远端 `v_A` 的这一条贡献：

```text
rank 1  loss → 本地后续层反向 → dout_E → E 对 v_A 的梯度贡献
                                                   │
                             与其他查询对 v_A 的贡献相加，沿环传递
                                                   ↓
rank 0  本地 W_V 的梯度贡献 ← V 投影的反向 ← 收到累计的 dV[A]
```

这条线里有**五个问题**。我建议按下面的顺序读：

| 顺序 | 我们要弄清什么 | 在这一站先认清什么 |
|---|---|---|
| ① 从 loss 到 attention | loss 在哪里？到底传进了什么？ | PyTorch 沿本地计算图，从交叉熵经过后续模型层回到 attention 输出。进入 `RingAttentionFunc.backward` 的是 `dout = ∂loss/∂out`。 |
| ② 从输出梯度到块内梯度 | 已知 `dout_E`，为什么能算出 E 对 `v_A` 的贡献？ | 先只看 V 这条支路。前向时 `v_A` 乘过多少注意力权重，反向时它就分到相应比例的 `dout_E`。再看改变打分产生的 dQ、dK。 |
| ③ 多张卡怎样把梯度送对 | 四个 CP rank 都用过某个块，谁知道梯度属于谁？ | 固定跟住 **KV[ABCD]**。每个 rank 用自己的查询给这个块算一份 dK/dV，按相同位置加到该块的累计梯度上。Picotron 靠环上的固定邻居和轮次，使各轮收到的梯度缓冲区与当前块对齐，最后回到持有 ABCD 的 rank 0。 |
| ④ 从张量梯度到权重梯度 | rank 0 接回 `dV[A]`，怎么走到权重矩阵？ | 前向时 rank 0 做过本地投影 `V = X @ W_V.T`。接到整块 `dV` 后，autograd 继续沿这个运算反向，得到本地贡献 `dW_V = dV.T @ X`。 |
| ⑤ 从本地权重梯度到一次更新 | 多个 CP rank 持有相同的投影权重，各自的贡献怎么汇合？ | 这是参数同步和优化器的问题。在当前固定版本的 CP=2、DP=1 配置下，更新是否与单卡等价，仍待单独验证。 |

你担心“多个 rank 的贡献怎么认回来”，③里有一个很具体的区别：**需要对齐的是被求导的对象**。E 和 F 对 `v_A` 的贡献可以相加，因为它们都是对同一个 `v_A` 求导；对 `v_B` 的贡献就加到缓冲区里 B 的位置。相加以后，rank 0 要的是 `v_A` 的总梯度，无需再把这份总量拆回“多少来自 E、多少来自 F”。[块内梯度与环上累加](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:81)

**我们第一站只读①。** 你问“每个 loss 怎样传给每个 weight matrix”，起点就在这里：交叉熵产生标量 loss，反向时沿每条计算图边传递的是**对该边张量的梯度**。先认清谁把 `dout_E` 交给 attention，下一站再打开 attention 内部；到④才真正见到 `W_V` 的参数梯度。[反向入口](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:54) · [本地投影](/home/hongshi/projects/picotron/picotron/model.py:124)

用户：采用苏格拉底的方式一点点
我也认可这个理的方式，然后你问的这里的方式，其实应该也和这边的分二章中的分开的，每一步也是相对应的对吧。
如果是的话，我们就开始吧。

助手：我们先定位到章首，只看 `loss` 到 `dout_E` 这一次交接。

对，五个问题沿着 README 的顺序走。① 对应章首，② 对应 §2.1～2.2，③ 对应 §2.3，④ 接到章末的本地投影，⑤ 是章末留下的待验证问题。我们一次只过一个问题。

**第一问 · 章首：后续层要把什么信息传回给 `out_E`？**

先把 E 的输出向量缩成一个数 `y`。假设后续计算有两种可能：

```text
路径 A：loss = (y − 1)²
路径 B：loss = (y + 1)²

当前 y = 0，两条路径算出的 loss 都是 1。
```

现在把 `y` 从 0 稍微调大一点。**两条路径的 loss 各会往哪个方向变？如果 attention 只收到同一个数字 `loss = 1`，它能分清这两种情况吗？**

用户：路径 A 会往更小的地方偏，路径 B 会往加少的地方偏。

助手：我们把 `y` 增加到 `0.1`，用实际数值核对两个方向。

A 的方向你说对了。如果你说 B 会“往加的方向偏”，那也对。把 `y` 从 0 调到 0.1，同样增加一点，两条路径的反应相反：

```text
路径 A：loss 从 1 变成 (0.1 − 1)² = 0.81，减小
路径 B：loss 从 1 变成 (0.1 + 1)² = 1.21，增大
```

现在回到 `y = 0`。假设你就是算出 `y` 的 attention 层，后续层只告诉你“两条路径的 loss 都是 1”。**为了判断把 `y` 调大一点会让 loss 变好还是变坏，你还希望后续层告诉你什么？** 用自己的话说就好。

用户：后续计算的是最后解出来的 token 对不对吗？token 差多少？

助手：我们把这个问题放回 E 预测 F 的例子里。

你说的“token 对不对”是一个判断：**模型猜的那个 token 是不是目标 F？** 训练时，交叉熵还会看模型给正确 token F 的概率。比如两次都猜成 G，一次给 F 的概率是 0.4，另一次只有 0.01。虽然都猜错，第一次的 loss 更小。“差多少”在这里衡量的是模型给正确答案的概率。

回到 attention，它输出的是向量 `out_E`。我们只看其中一个数 `y`。假设在当前位置，**其他数保持不动，把 `y` 稍微调大，就会让模型给 F 的概率升高。那 loss 会变大还是变小？**

用户：这个泰苏格拉底太细了，好吗？按照这边的流程，一点点的去说。

助手：我们按 README 的流程走，一次讲清一个交接点。先走完章首的 `loss → dout_E`。

**第一步，对应章首：rank 1 怎样从预测 F 走到 `dout_E`？**

```text
前向   out_E → 后续模型层 → logits_E → 给目标 F 的概率 → 交叉熵 loss
反向   out_E ←   dout_E   ← 沿刚才的计算图逐层反向   ← loss.backward()
```

你刚才说的“token 差多少”，在这条链上对应两个不同的问题。**loss 衡量这次预测得怎样**：目标是 F，模型给 F 的概率越高，交叉熵越小。**梯度衡量怎样改变当前输出会影响 loss**：PyTorch 沿前向用过的运算逐层应用链式法则，回到 `out_E` 时，得到一个和 `out_E` 同形的向量 `dout_E = ∂loss/∂out_E`。每个分量说明把对应的输出分量调大一点，loss 会朝哪个方向、按多大比例变化。

到这里，**rank 1 已经拿到 attention 反向所需的输入**。源码入口是 `RingAttentionFunc.backward(ctx, dout, *args)`；`dout_E` 就是这批 `dout` 中 E 的那一行。[反向入口](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:54)

下一步接 §2.1，只追一个交接：前向时 rank 0 的 `v_A` 对 `out_E` 占了多少权重，反向时 rank 1 怎样找回这个权重。

用户：好的，我们知道这边要根据这个反向的入口，然后我觉得这边的前向和反向的内容还不错。
 前向   out_E → 后续模型层 → logits_E → 给目标 F 的概率 → 交叉熵 loss
  反向   out_E ←   dout_E   ← 沿刚才的计算图逐层反向   ← loss.backward()

看一下加在哪吧，然后我看一下张中的这张图应该怎么画。

助手：我先在终端预览两处：章首放你认可的前向、反向两行，章中主图从 `dout_E` 接着画。

**你认可的两行，放在 §1 章首图下面、解释 `dout_E` 的段落之前。** 原图让人看到 E 在 rank 1、A～D 在 rank 0；紧接着放大 rank 1，就能看清 attention 的反向入口：

```text
前向   out_E → 后续模型层 → logits_E → 给目标 F 的概率 → 交叉熵 loss
反向   out_E ←   dout_E   ← 沿刚才的计算图逐层反向   ← loss.backward()
```

**§2 的章中主图，我建议换成下面这张。** 入口就用章首最后拿到的 `dout_E`。图里固定追同一个 `v_A`，这样能看清 **E 的贡献在哪里算、加到哪一格、最后由谁接回**。

```text
                   rank 0 · 持有 v_A                   rank 1 · 持有 q_E 和 dout_E
                   ─────────────────                  ───────────────────────────
§2.1 找回权重       K/V[ABCD] ──────────────────────→  用 q_E 和 k_A 重算打分 s_EA
                                                      用前向保存的整行 LSE 恢复 P[E,A]
                                                      本例 P[E,A] = exp(0 − ln 5) = 1/5

§2.2 算一份贡献                                        dout_E = [10,5]
                                                      E 对 v_A 的贡献 = 1/5 × [10,5] = [2,1]
                                                      ↓ 加入 rank 1 算出的 dV[A]
                                                      同一格还包含 F、G、H 对 v_A 的贡献

§2.3 合并并送回     本地查询对 V[ABCD] 的梯度 ────────→  与 rank 1 的贡献按位置相加
                   收到累计的 dV[ABCD] ←──────────────  发回整个梯度块
                   其中 dV[A] 进入本地 V 投影的反向
```

这张是**按阅读问题展开的图**。图中数值 `[2,1]` 只是 E 对 A 的贡献；环上实际发送的是整个块的梯度，dK 也随对应的梯度通信传递。具体哪一轮先发、哪一轮等待，放在现有 §2.3 的时间图里看。

用户：好的，那把装置入这个主途换成这个吧。

助手：我把 Step 010 的章中主图换成刚才预览的两卡图，并核对图里的三个交接点是否对应 §2.1～§2.3。

助手：已替换 Step 010 的章中主图。现在可以沿两列看清：rank 1 恢复权重 `1/5`，算出 E 对 `v_A` 的贡献 `[2,1]`，再把累计的整块梯度送回 rank 0。[查看章中主图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:36)

### 跨 rank 的 K/V 梯度归属与本地 Q 的梯度

用户：但这里是不是有几步？首先，就是说这个是跨 rank 的，这是第一个问题。第二个问题是，它跨 rank 当中，它针对每一个 KB，到底是哪里出了问题？对吧。

以及这边的 Q 需要修改吗？是我的问题，请写在 flow 里面。

助手：我把你的原话记进 Step 010 的 flow，并把跨 rank 的归属、每个 K/V 的梯度贡献，以及 Q 的梯度去向分开说明。

已把你的三个问题按原话记入 Step 010 的 flow。这里先把三步分清：

1. **为什么跨 rank？** `q_E` 在 rank 1，`k_A、v_A` 由 rank 0 算出。前向时 E 用到了 A，反向时 rank 1 就要把自己算出的、对 A 的 K/V 的梯度贡献交回 rank 0。
2. **怎么知道这份贡献属于哪个 K/V？** 看前向用的是哪个位置。E 对 A 的注意力权重决定了 `v_A` 对输出的贡献，因此这条支路算出的梯度加到 `dV[A]`。E 与 A 的打分用到了 `k_A`，打分这条支路算出的梯度加到 `dK[A]`。这里“哪里出了问题”可以更精确地理解成：**改变哪个张量的哪个位置，会怎样影响 loss？**
3. **Q 需要修改吗？** 要算 `dQ`。同一个 `q_E` 先后和本地块、历史块的 K 打过分，两块都对 `dQ[E]` 有贡献。rank 1 把这些贡献累加在本地。反向结束后，autograd 用 `dQ` 继续算查询投影权重 `W_Q` 的梯度；优化器更新 `W_Q` 后，下次前向会重新算出 Q。[本地累加与跨卡返回](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:85)

[查看 Step 010 的 flow](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/flow.md)

用户：需要这么细的粒度吗 或者说，Picatron 内部是如何实现的？

助手：我对照块内计算和环形循环，看看 Picotron 实际按什么粒度计算、按什么粒度通信。

**读 Picotron 的实现，跟住一个 K/V 块就够了。** 前面放大“E 对 A 贡献了多少”，是为了看懂矩阵中的一个格子。源码实际有两层：

**① 块内计算。** 假设 rank 1 持有查询 EFGH，本轮拿到 K/V[ABCD]。对一个样本、一个头，注意力权重 `P` 是一张 4×4 的表，行是 EFGH，列是 ABCD。源码一次矩阵乘法就算出了**四个 V 的梯度贡献**：

```text
dV[ABCD] = Pᵀ @ dout[EFGH]

只读结果的 A 行：
dV[A] = P[E,A]·dout_E + P[F,A]·dout_F + P[G,A]·dout_G + P[H,A]·dout_H
```

所以“哪份贡献属于 A”已经体现在矩阵的列位置里。前面算出的 `[2,1]` 只是上式第一项。Picotron 用同样的张量运算算出本轮的 `block_dq、block_dk、block_dv`。[块内反向](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:139)

**② 块间通信。** 外层循环关心的是“这一轮轮到哪块 K/V”。当前轮的 `block_dq` 加到本地 `dq`，因为这些查询一直属于 rank 1。对于 ABCD，rank 1 把刚算的整块 `block_dk、block_dv` 与收到的 ABCD 累计梯度逐元素相加，再将 **整块 dK 和整块 dV** 分别发给环上的下一张卡。轮次和邻居顺序保证同一块对齐；环走完，原来持有 ABCD 的 rank 0 接回累计结果。[梯度累加](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:85) · [整块收发与返回](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:104)

因此章中主图适合按**块**读：**本地 Q 配上当前 K/V 块 → 算三块梯度 → dQ 留在本地累加，dK/dV 沿环累加并回到归属卡。** E 对 A 的算例只需在解释第一步时放大一次。

用户：好的，为了跟住这个 KV 块，请考虑当前的 step 整体应该按照怎样的叙述方式去呈现。

助手：我会沿用 Step 010 的章首、章中、章末结构，看看每张图怎样交接同一块 K/V[ABCD]。先给叙述方案。

我建议让 **K/V[ABCD] 成为 Step 010 从章首到章末的追踪对象**。章首只问一句：**ABCD 由 rank 0 生成，两张卡的查询都用过它。反向结束时，rank 0 手里的 `dK[ABCD]、dV[ABCD]` 是怎么凑齐的？** E 对 A 的 `[2,1]` 留作途中一次放大。

### 章首：先认清这块是谁的、谁用过它

继承 Step 009 的两卡图。rank 0 的查询 ABCD 用过本地 K/V[ABCD]，rank 1 的查询 EFGH 也用过这块。保留你认可的两行 `out_E → loss` 和 `loss.backward() → dout_E`，用来说明 rank 1 做反向时，手里已经有 EFGH 各位置的输出梯度。到这里，读者知道**谁拥有 ABCD、谁会为它贡献梯度**。

### 章中：主图按两轮画，三个小节各打开其中一步

主图里最值得分开画的是两次发送：**先送原来的 K/V，让下一张卡能算；再送已累计的 dK/dV，让下一张卡能接着加。** 只追 ABCD 时，时间线可以压成四行：

```text
                  rank 0                                  rank 1
第 0 轮 · K/V     K/V[ABCD] ────────────────────────────→ 接收 ABCD，供第 1 轮使用
第 0 轮 · 梯度    用 Q[ABCD] 算 g₀，发出 g₀ ───────────→ 接收 ABCD 已有的梯度
第 1 轮 · 计算                                             用 Q[EFGH] 算 g₁，按位置加到 g₀
第 1 轮 · 归还    接回 ABCD 的累计梯度 g₀ + g₁ ←──────── 发回整块 dK、dV
```

`g₀` 和 `g₁` 都指向**同一块 ABCD**，下标只说明贡献来自哪张卡的查询。图中第 0 轮先发起 K/V 通信，随后做本地计算，两者可以重叠。[Picotron 反向循环](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:72)

| 小节 | 顺着主图问什么 | 怎样呈现 |
|---|---|---|
| **2.1　为什么反向还要再传 ABCD？** | rank 1 已有本地 Q、dout、前向保存的 out 和 LSE，还缺什么？ | 画出 ABCD 到达前后。收到 K 后，才能重算 EFGH 对 ABCD 的打分；用每个查询的整行 LSE 恢复该块权重。 |
| **2.2　rank 1 给 ABCD 增加了哪份梯度？** | `g₁` 到底是什么？ | 先画整块运算 `block_dV = Pᵀ @ dout[EFGH]`。只放大一次 A 行，让读者看到 `[2,1]` 是 E 对 A 的一项贡献。再标出另外两个返回值的去向：`block_dK` 属于 ABCD，`block_dQ` 属于本地查询 EFGH。 |
| **2.3　累计梯度怎样回到归属卡？** | 哪两份梯度能相加？多于两卡还成立吗？ | 对照源码里的 `block_dk + next_dk` 和 `block_dv + next_dv`。再用一行四卡图扩展同一个 ABCD 块，展示每一跳的累计值。 |

四卡扩展只需这一行。每个 `gᵢ` 都是 rank i 的本地查询对 K/V[ABCD] 的贡献：

```text
rank 0: g₀ → rank 1: g₀+g₁ → rank 2: g₀+g₁+g₂ → rank 3: g₀+g₁+g₂+g₃ → rank 0 接回
```

### 章末：回到 rank 0，看返回值交给谁

最后一张图停在 `return dq, next_dk, next_dv, None, None`。点明 rank 0 接回的 `next_dk、next_dv` 对应它最初生成的 **K/V[ABCD]**，autograd 因此能沿本地计算图继续反向到 K/V 投影。Q 的问题也在这里收住：每张卡一直用自己的 Q，各轮的 `block_dQ` 都加到本地 `dq`，不必随 ABCD 绕环。[梯度累积与返回](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:85)

这样重排，**主图负责让你一直找得到 ABCD，§2.2 的小图负责让你看懂它的梯度里装了什么**。

用户：好的，那么先把这张图中的内容替换掉。

助手：我先替换 Step 010 的章中主图，用两轮通信跟住 K/V[ABCD]，并在图下说明 `g₀` 和 `g₁` 各是谁算出的贡献。

助手：已替换 Step 010 的章中主图。现在沿两轮跟踪 K/V[ABCD]：rank 0 发出原块和本地梯度贡献 `g₀`，rank 1 算出 `g₁`，再把累计的 dK、dV 送回 rank 0。[查看章中主图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:36)

用户：然後再把小節也替換掉

助手：我會把 §2.1～§2.3 和章中目錄一起改成跟住 K/V[ABCD] 的順序：先看為什麼重傳，再看 rank 1 算出什麼，最後看整塊梯度如何回到 rank 0。

助手：已替換 Step 010 的 §2.1～§2.3，並同步更新章中標題和目錄。三節依次跟住 K/V[ABCD] 的重傳、rank 1 的塊內梯度計算，以及整塊梯度沿環回到 rank 0。§2.3 補上了四卡逐跳累加圖。[從 §2.1 開始讀](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:50)

用户：好的，目前的这个问题在看章中这个主图的时候需要注意什么。我知道这边的在算 KB 的时候得到了一系列的内容，供第一轮使用了。然后 T 度的时候，为什么这边已经开始算 T 度了，不应该是 Loss 回传的时候才会开始算 T 度的吗？

助手：我们把章中主图的起点对回章首，看看第 0 轮开始之前，`dout` 是什么时候到的。

对，你判断的先后顺序是对的。**章中主图的「第 0 轮」是 attention 反向的第 0 轮。进入这张图时，loss 已经算完，反向也已经走到了这一层。** 图里省略了章首到主图之间的交接：

```text
前向完成 → 算 loss → loss.backward()
                   → 后续层逐层反向，得到 dout
                   → 进入 RingAttentionFunc.backward(ctx, dout)
                   →【章中主图从这里开始】反向第 0 轮
```

看主图时，特别注意 **rank 0 同时能推进两件事，它们用的是同一块 ABCD**：

| 反向第 0 轮，rank 0 做什么 | 给谁用、什么时候用 |
|---|---|
| 把已有的 `K/V[ABCD]` 发给 rank 1 | 给 **rank 1 下一轮**计算远端块的梯度用。这里发送的是前向保存的 K/V。 |
| 用本地 `Q[ABCD]`、`K/V[ABCD]` 和已经传回的 `dout[ABCD]` 算 `g₀` | **rank 0 这一轮**就能算出本地查询对 ABCD 的梯度贡献，再把它发出去。 |

所以，“供第 1 轮使用”指的是 **rank 1 何时用收到的 ABCD**。rank 0 早已持有 ABCD，也已经拿到自己的输出梯度，无需等 rank 1。到第 1 轮，rank 1 才用自己的 `dout[EFGH]` 算 `g₁`，再把 `g₀ + g₁` 发回。[反向入口与两轮循环](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:54)

用户：那么，如果按照这样子的话，这个边的张忠主图应该怎么写？

助手：我把主图改画成「反向入口 → 第 0 轮 → 第 1 轮」，先在终端预览，让 `dout` 出现在第一次计算梯度之前。

我建议在主图顶部直接标出 **“进入反向第 0 轮时，两张卡各自已经拿到 dout”**。章首解释梯度怎么从 loss 传来，章中从这个入口往下画：

```text
章中主图 · 反向已经到达 attention，跟住 K/V[ABCD]

进入主图前：前向完成 → 计算 loss → loss.backward() → 后续层逐层反向
                                                    ↓
                              RingAttentionFunc.backward(ctx, dout)

                    rank 0                              rank 1
反向入口            已有 dout[ABCD]                      已有 dout[EFGH]
                    取回本地 Q/K/V、out、LSE             取回本地 Q/K/V、out、LSE

反向第 0 轮
  发原块            K/V[ABCD] ────────────────────────→ 接收，留给第 1 轮
  算本地贡献        用 Q[ABCD]、dout[ABCD] 算 g₀         此时在算自己的 EFGH 块
  发已有梯度        g₀ ───────────────────────────────→ 接收 ABCD 已有的 dK、dV

反向第 1 轮
  算远端贡献                                            用 Q[EFGH]、dout[EFGH]
                                                       对收到的 K/V[ABCD] 算 g₁
  按位置累加                                            ABCD 的累计梯度 = g₀ + g₁
  送回归属卡        收到 dK[ABCD]、dV[ABCD] ←────────── 发回累计梯度
```

图下只需一句读图提示：**“留给第 1 轮”说的是 rank 1 什么时候用 ABCD。rank 0 在第 0 轮已经同时持有 ABCD 和自己的输出梯度，所以当轮就能算 `g₀`。** `g₀`、`g₁` 都是对同一块 K/V[ABCD] 的梯度贡献，下标表示由哪张卡的查询算出。

用户：好的，先用这个来替换。
或者说，我们还需要再考虑一个问题：这边发育 rank0 为什么要发给 rank1 元块？因为 rank1 在此时不应该已经在上一轮的过程中已经记得这边的元块是多少了吗？
我的意思是说，在开始计算的时候，这里的 kv 的 a b c d 其实就已经有了。

助手：我先用你确认的图替换章中主图，再对照前向的 `save_for_backward` 和反向的收发代码，说明 rank 1 用过的 ABCD 在反向入口是否还可用。

助手：对，rank 1 在前向时确实已经收到过 K/V[ABCD]。关键在前向结束时保存了哪一块：Picotron 保存的是进入循环前克隆的 k_og、v_og，在 rank 1 上是 EFGH。ABCD 对输出的贡献已经并入 out 和 LSE，但原来的 K/V[ABCD] 没有存入反向记录。因此反向重新进入时，rank 1 取回的是 EFGH，要算 ABCD 的梯度还需从 rank 0 再接收一次。章中主图已替换，这个前向与反向之间的区别也已补进 §2.1。

用户：为什么这里的 context parallel 没有那么好讲？为什么 Picatron Tutorial 里面是很容易的？为什么这边换了一个主仓之后变得那么复杂？主仓和 Picatron Tutorial 有什么区别吗？
我有说代码层面
主仓的代码是比配合状态推出多了，但是学下多数是一样的，还是说完全就是不一样的？

助手：我对照本地教程和主仓的代码，分别看已经学过的 TP、DP、PP 有没有沿用，以及 CP 具体增加了哪段执行逻辑。

从代码看，**你之前学的 TP、DP、PP 主线可以继续用。当前突然变复杂，主要因为教程 Step 008 到 attention 的函数调用就结束了，而我们在主仓里打开了教程没有实现的 CP 分支，还深入到了它的反向函数。**

我对照了本地教程 `8c14c92` 的 Step 008 和主仓 `59714b1`。有些核心逻辑甚至能逐行对上：

| 你学过的机制 | 两份代码实际怎样写 |
|---|---|
| TP 切权重 | 两边都有 `ColumnParallelLinear` 和 `RowParallelLinear`。列并行都用 `torch.split(..., dim=0)` 切存储权重，行并行都沿 `dim=1` 切。Step 004 的矩阵图照样适用。[教程 TP](/home/hongshi/projects/picotron_tutorial/step8_pipeline_parallel_1f1b/tensor_parallel.py:156) · [主仓 TP](/home/hongshi/projects/picotron/picotron/tensor_parallel/tensor_parallel.py:113) |
| PP 的 1F1B | 两边都有 `train_step_pipeline_1f1b`，连预热轮数的表达式都一样：`min(pp_world_size - pp_rank - 1, grad_acc_steps)`。你在 Step 008 建立的预热、稳定、排空模型可以直接迁移。[教程 PP](/home/hongshi/projects/picotron_tutorial/step8_pipeline_parallel_1f1b/pipeline_parallel.py:195) · [主仓 PP](/home/hongshi/projects/picotron/picotron/pipeline_parallel/pipeline_parallel.py:147) |
| DP 梯度桶 | 两边都把模型参数交给 `BucketManager`。这里有一个真正的行为差异：教程传 `dp_group`，主仓传 `cp_dp_group`。桶的概念沿用，参与同步的 rank 范围要重新核对。[教程 DP](/home/hongshi/projects/picotron_tutorial/step8_pipeline_parallel_1f1b/data_parallel.py:173) · [主仓 DP](/home/hongshi/projects/picotron/picotron/data_parallel/data_parallel.py:83) |

**真正的分叉就在模型算完 Q/K/V 之后。** 把两份 `model.py` 放在一起看，比比较文件数量更直观：

```text
教程 Step 008    x → Q/K/V 投影 → flash_attention(q, k, v) → 输出投影

主仓             x → Q/K/V 投影 → 按配置选择
                                 ├─ 开启 CP → ring_attention(q, k, v, ...)
                                 ├─ FlashAttention
                                 └─ PyTorch SDPA
                               → 输出投影
```

教程里也会反向传播，只是读 `model.py` 时，attention 内部的求导留给调用的实现。主仓开启 CP 后，同一条序列的 K/V 分布在不同 rank，Picotron 自己实现了 `RingAttentionFunc.forward` 和 `backward`。于是我们必须看到三个教程里没有的动作：**前向传 K/V 并合并输出，反向再传 K/V 来算本块梯度，最后把累计的 dK/dV 送回拥有该块的 rank。** 你刚才问“rank 1 已经见过 ABCD，为什么还要重传”，问的正是这个新增分支自己的保存策略。[教程 attention 调用](/home/hongshi/projects/picotron_tutorial/step8_pipeline_parallel_1f1b/model.py:87) · [主仓分支](/home/hongshi/projects/picotron/picotron/model.py:148) · [环形反向](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:54)

所以，**你感觉难度跳了一层，是因为阅读边界确实下沉了一层**。之前在模型层看“调用 attention 得到什么”；现在在算子内部看“多个 rank 怎样共同实现这一次 attention 及其梯度”。当前 Step 010 只要跟住 **K/V[ABCD] 发出去 → 各 rank 给这块算贡献 → dK/dV 回到 rank 0**，就能接着已有知识往下读。

用户：我们之前学习了 RingAttention Forward 相关的一系列内容，对了吧？那我们现在是否应该需要学习的是 RingAttention 反向部分的内容呢？
主要我想的是，这边都已经给了这一系列的情况，几乎把所有东西都给全了。我的意思是说，代码都给全了的情况下，我们应该非常好地去从代码能够去反推这一例到底应该怎么做了对吧。

助手：我把 Step 010 当前的入口对回源码，用两卡例子说明怎样从循环本身读出 ABCD 的去向。

对。Step 009 已经读过 Ring Attention 的前向，**现在 Step 010 要读的就是同一个算子的反向**。你说的阅读方法也合适：先固定两张卡、一个 K/V 块，沿源码走两轮。图上的每根箭头都应该能指回一次赋值、收发或返回。

这里有两个名字相近的函数，先按你要回答的问题选入口：

| 要回答的问题 | 读哪个函数 |
|---|---|
| **ABCD 在哪张卡上？已有梯度什么时候发出，最后回到谁手里？** | 外层 `RingAttentionFunc.backward`。读循环、通信和返回值。 |
| **rank 1 拿到 ABCD 后，怎样算出自己对这块的贡献？** | 内层 `ring_attention_backward`。读 `dV = Pᵀ @ dO` 等张量运算。 |

**先走外层。** 暂时把内层返回的 `block_dk_buffer、block_dv_buffer` 合称为 `gᵢ`，表示 rank i 的查询对 **K/V[ABCD]** 的贡献。顺着代码，就能推出主图的四行：

1. **rank 0，第 0 轮。** `ctx.saved_tensors` 取出自己的原块 ABCD。此时 `dout` 已由后续层传入。先用 `kv_comm.send_recv(k/v)` 发起原块交换，再用本地查询算出 `g₀`。[反向入口与块内调用](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:54)
2. **还是第 0 轮。** 首次计算进入 `if dq is None`，把本块贡献存进 `dk、dv`。随后 `d_kv_comm.send_recv(dk/dv)` 把它们发出去。由此可以看出，**原始 ABCD 和 ABCD 已有的梯度是两次不同的通信**。[首次保存](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:85) · [梯度收发](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:104)
3. **rank 1，第 1 轮。** 上轮末尾的 `k = next_k; v = next_v` 已把当前块换成 ABCD。本轮算出的 `block_dk_buffer、block_dv_buffer` 是 `g₁`；等梯度通信完成，`next_dk、next_dv` 是 rank 0 发来的 `g₀`。所以源码里的逐元素相加，具体就是 **同一块 ABCD 的 `g₁ + g₀`**。[换块](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:99) · [累加](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:89)
4. **回到 rank 0。** rank 1 发出累计结果，rank 0 最后一次 `wait()` 后返回 `next_dk、next_dv`。这就是原块 ABCD 的梯度回到归属卡的位置。[返回值](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:104)

这样，接下来只需打开第 3 步里的一个调用：**rank 1 已经有 `dout[EFGH]` 和 K/V[ABCD]，`ring_attention_backward` 具体怎样从它们算出 `g₁`？** 这就自然接到 §2.1 的权重恢复与 §2.2 的块内梯度。

用户：我到现在还没看得懂，而且我在阅读主图的时候，我就觉得很痛苦。
因为之前没有Doutabcd和Doutefgh的表示，这张图在我们之前没有。

助手：我先把主图开头缩成一张交接图，只用 Step 009 已经见过的输出引出 `dout`。

主图这里确实跳了一步。**Step 009 里你认识的是 `out_E`，Step 010 的图却一上来就写 `dout[ABCD]` 和 `dout[EFGH]`，没有画出它们分别是对哪个输出求的梯度。**

先只看 E。rank 1 在前向算出一个向量 `out_E`。后续层反向走到这里时，交回来一个同形的向量，表示 loss 对 `out_E` 各个分量的变化率。我们之前叫它 `dout_E`。现在把旁边几个位置并排画出来，关系就是：

```text
                         rank 0                    rank 1
Step 009 留下的输出       out_A out_B out_C out_D    out_E out_F out_G out_H
后续层反向到达时          ↑     ↑     ↑     ↑        ↑     ↑     ↑     ↑
每个输出收到的梯度        dA    dB    dC    dD       dE    dF    dG    dH
源码在各自 rank 上的名字  └────── dout ──────┘       └────── dout ──────┘
```

图里的 `dE` 就是熟悉的 `dout_E = ∂loss/∂out_E`。**源码入口只有一个参数名 `dout`**。同一个函数在 rank 0 上运行时，这个张量装着 A～D 四个输出位置的梯度；在 rank 1 上运行时，它装着 E～H 的。`dout[ABCD]` 和 `dout[EFGH]` 是之前画图时加的标签，容易让人误以为又多了两个变量。[反向入口](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:54)

我建议主图下一版把上面这张作为**第一小图**，到“每张卡都拿到自己的 `dout`”就停。**第二小图**才开始跟住 K/V[ABCD]。两张图之间只接一句：**rank 1 已经知道自己的 E～H 四个输出各收到了什么梯度；接下来要算的是，前向时用过的远端 K/V[ABCD] 应该分到多少贡献。**

用户：那么，是否需要把这一部分的内容加上去呢？我觉得这里非常有必要，因为我根本不知道 DOT 是什么东西。
或者说，这边的 output 到底是如何计算对应的 lost 的？我也不是很清楚。

助手：我会把 `out_E → logits_E → loss → dout_E` 补在 Step 010 章首，再让章中主图接到源码里的 `dout`。先核对本地模型和训练入口实际怎样计算交叉熵。

助手：已补在 Step 010 的章首。前向时，out_E 是 attention 为 E 算出的特征向量。模型经过后续层和词表投影得到 logits_E；因为 E 的目标是 F，这一行的交叉熵是 −ln P(F)。反向时，训练代码对微批 loss 调用 backward，PyTorch 沿后续运算回到 attention 输出。源码里的 dout 就是 loss 对 out 的梯度；dout_E 是其中对应 E 的一行。章中主图现在注明每张卡的 dout 各有哪些位置行。[查看章首](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:20)

用户：我觉得应该补在一个非常巨大的图中。然后能够按照 Picotron 主仓里面 Ring Attention 的 backward 的部分，从 input 然后到 forward 之后，到底是如何需要考虑回传的部分。那么是否应该用一个比较大的图来直接显示出来呢？今天在 Terminal 当中给我看一下。

助手：我先在终端画一张完整的两卡图，把 input、前向、loss、`dout` 和反向两轮放在同一条时间线上。图里一直跟住 ABCD，并标出哪些张量跨卡、哪些留在本地。

可以。這張大圖最重要的是把 **③ 的 loss、④ 的 dout、⑤ 的 dK/dV** 放在不同時間點。這樣讀到反向第 0 輪時，就知道它已經拿到了什麼。以下是終端預覽：

```text
Step 010 · 同一条样本 A B C D E F G H I，跟住 rank 0 的 K/V[ABCD]
时间向下。横箭头是跨卡发送；同一列内的计算都在本地。固定一个 attention 头。

                         rank 0 · 位置 A～D                         rank 1 · 位置 E～H
────────────────────────────────────────────────────────────────────────────────────────────
① 输入 → 本层 Q/K/V
  input / target         A B C D  /  B C D E                       E F G H  /  F G H I
  本层输入经投影          Q,K,V[ABCD]                               Q,K,V[EFGH]

② RingAttentionFunc.forward · Q 留在本地，K/V 交换
  第 0 轮 · 发原块        K/V[ABCD] ──────────────────────────────→ 收 ABCD
                        收 EFGH ←─────────────────────────────── K/V[EFGH]
            算本地块      Q[ABCD] × 本地块，块内因果掩码             Q[EFGH] × 本地块，E 只看 E

  第 1 轮 · 算收到的块    EFGH 在未来，跳过计算                     Q[EFGH] 用 ABCD，E 可看 A～D
            合并输出      out 的四行对应 A B C D                    out 的四行对应 E F G H
                                                                  ↑ 第一行就是熟悉的 out_E

  留给反向的 ctx          Q/K/V 原块 ABCD、out、LSE                  Q/K/V 原块 EFGH、out、LSE
                                                                  ABCD 用过，但未存入 rank 1 的 ctx

③ 本层 out → 模型输出 → loss                                      放大位置 E
  后续模型计算           out → … → logits[A..D]                    out_E → … → logits_E
  交叉熵                 各位置对照目标 B C D E                     目标 F：loss_E = −ln P(F)
                        两端各自对本地微批的位置取平均，并按梯度累积步数缩放，得到训练用的 loss

④ loss.backward() → 后续层反向 → 回到本层 attention
  前向输出的四行         out_A   out_B   out_C   out_D              out_E   out_F   out_G   out_H
                           ↑       ↑       ↑       ↑                  ↑       ↑       ↑       ↑
  对应的输出梯度         └──── 本地 dout 的四行 ────┘               └──── 本地 dout 的四行 ────┘
                                                                  第一行 dout_E = ∂loss/∂out_E
                        两端分别进入 backward(ctx, dout)。到这里，dout 已经到达。

⑤ RingAttentionFunc.backward · 第 0 轮：重传原块，计算本地贡献
  kv_comm               K/V[ABCD] ──────────────────────────────→ 收 ABCD，供第 1 轮使用
                        收 EFGH ←─────────────────────────────── K/V[EFGH]
  本地反向               Q[ABCD] 对 K/V[ABCD] 算出 g₀               Q[EFGH] 对 K/V[EFGH] 算出 h₁
  d_kv_comm             g₀（ABCD 已有的 dK、dV）─────────────────→ 收 g₀
                        收 h₁ ←──────────────────────────────── h₁（EFGH 已有的 dK、dV）

⑥ RingAttentionFunc.backward · 第 1 轮：计算远端贡献，加到对应块上
  当前 K/V               EFGH                                     ABCD
  本地动作               未来块，直接转发已有的 h₁                  用 Q[EFGH]、dout、out、LSE 算 g₁
                                                                  对 ABCD 的累计梯度 = g₀ + g₁
  放大 g₁ 中的一项                                                 前向若 P[E,A] = 1/5，dout_E = [10,5]
                                                                  E 对 v_A 的贡献 = [2,1]
  d_kv_comm             收回 ABCD 的 dK、dV ←─────────────────── g₀ + g₁
                        h₁ ────────────────────────────────────→ 收回 EFGH 的 dK、dV

⑦ 最后一次 wait() → return dq, next_dk, next_dv
  交回本地计算图         dQ,dK,dV[ABCD]                            dQ,dK,dV[EFGH]
  下一次交接             沿本地投影反向，计算参数梯度                沿本地投影反向，计算参数梯度

  g₀、g₁ 都属于 K/V[ABCD]，下标指贡献来自哪张卡的查询；h₁ 属于 K/V[EFGH]。
  每个 rank 的 dQ 始终在本地跨轮累加。
```

第一次讀，建議只沿 **rank 1 的 E** 走到④：`out_E → logits_E → loss → dout_E`。第二次再沿 **rank 0 的 ABCD** 走⑤～⑦：送出原塊、收到遠端貢獻、接回累計梯度。兩條路在⑥相遇，這正是 E 的梯度能影響遠端 `v_A` 的地方。[前向保存與反向入口](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:48) · [反向兩輪的收發與返回](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:72)

用户：一开始的部分确实沿用了之前的内容，但在这里，留给反向的部分到底留的是哪些东西？之前其实我们就一直没有弄清楚这里的 out 和 lse 到底是什么。我觉得这当前是不是应该考虑清楚，并且把我们觉得有用的部分一点点地画在这张图上，没码一下子来直接太多。

助手：这次我只在终端放大 rank 1 前向结束时的 `ctx`，用 E 这一行说明 `out` 和 `lse` 各保存什么。

是。大图现在写“本地 Q/K/V、out、LSE”，最容易误读的是“本地”这两个字：**K/V 保存的是本地原块 EFGH；out 和 LSE 的行属于本地查询，但每一行都已经计入它能看到的远端位置。** 我建议只把原图里“留给反向的 ctx”那一行换成下面的小窗。

沿用 Step 009 的例子，假设 E 对 A～E 的五个打分都是 0，每项取指数后都是 1：

```text
② 前向结束 · rank 1 给反向留下什么？

ctx.save_for_backward(q, k_og, v_og, out, lse.squeeze(-1))
                      └─────┬─────┘  └────┬────┘
                            │             │
                      本地原始 Q/K/V       本地四个查询 E、F、G、H 各自的完整结果
                      位置是 E～H          只展开 E 这一行 ↓

  out 的 E 行    一个向量    (v_A + v_B + v_C + v_D + v_E) / 5
  lse 的 E 行    一个数      ln(1 + 1 + 1 + 1 + 1) = ln 5
```

**怎么读这两行？** `out_E` 保存“E 看完 A～E 后得到的特征向量”；`lse_E` 保存“算这个向量时，softmax 的完整分母有多大”，用对数表示。这里特意把 A～D 写进两行，这样一眼能看到：**远端 ABCD 的贡献已经算进去了，远端原始 K/V 没有存进这份 ctx。** [Picotron 实际保存的五个张量](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:48)

这一小窗先停在“前向留下什么”。等读到反向入口，再往图上加单独的一行：后续层此时才传来 `dout`。

用户：好的，先把这个画下来。
把这里的 T 换成哪一部分？

助手：我先把确认的小窗放到章首，紧接前向图，对应大图②“留给反向的 ctx”这一行。

助手：已把小窗画在章首前向图下面、`out_E → logits_E → loss` 之前。它对应大图②末尾的“留给反向的 ctx”那一行。若你说的 T 是指梯度，`dout` 应放在④反向入口，等后续层回传时才出现。[查看小窗](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:30)

用户：把当前的所有部分全部丢掉，然后我们重新开始。

助手：好，Step 010 从头开始。先确认删除范围，因为 README 是教材，`flow.md` 保存的是你的原始讨论。

你是要**清空 Step 010 的 README，保留讨论记录**，还是要**删除整个 Step 010 文件夹，包括 README、阅读范围和 `flow.md`**？Step 009 的前向内容在另一个目录。等你确认后再动文件。

用户：删除当前 README 的绝大多数部分，我们从张手的这张图重新开始。

助手：我会把 Step 010 的 README 收到章首第一张图为止，删去旧目录、图后的解释、章中和章末。这样可以直接从原图重新讨论。

助手：已精简 Step 010 的 README，现在只保留标题、简短导言和原来的章首第一张图。旧目录和图后的正文已删除，可以从这张图重新开始。[查看章首图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:7)

用户：查看我们过去那么多的步骤，也就是说，在 Picotron 中的所有步骤。看一下他们的张手图的普遍是从哪边的地方取得的，以及我们需要从哪些地方学习，然后获得相同的章首的图

助手：我会逐步对照 Picotron 每章的章首图和上一章的章末图，看看哪些是直接承接，哪些只是沿用了样例，再判断 Step 010 应该从哪张图起笔。这次用 `repo-reading-chapter-flow` 来核对。

我逐章对照了 Step 001～010 的 README。**最常见的做法，是把上一章章末图原样放在下一章章首，再用图下的一句话指出这次要追哪一行。** Step 002、004、005、006、007 的第一张章首图，与各自上一章的章末主图逐字一致。

| 步骤 | 章首图从哪里来 | 读者从哪一处接着走 |
|---|---|---|
| 001 | 第一章从训练入口画出一次参数更新的闭环 | 从 `input_ids → Llama → logits` 进入模型 |
| 002 | 原样接回 001 章末的 Llama 训练图 | 看这条训练链运行之前，rank 怎样建组 |
| 003 | 沿用 002 的双 rank 图，右侧增加本步标注 | 聚焦 rank 0，追一批输入从哪里来 |
| 004 | 原样接回 003 章末的双 rank 训练循环 | 打开 `DecoderLayer × N` 里的同一个 MLP |
| 005 | 原样接回 004 章末的 TP 图 | 从已知的前向求和，引出 DP 反向时同步什么 |
| 006 | 原样接回 005 章末的 DP 图 | 固定同一个 `up_proj.weight`，追它的梯度怎样进入桶 |
| 007 | 原样接回 006 章末的双副本图 | 先认出两张卡原来各自负责什么，再切到流水线阶段 |
| 008 | 沿用 007 的三段流水线、微批 A 和两道边界，重新排图 | 先认出同一份前后向交接，再比较调度顺序 |
| 009 | 切到 CP 后，回取 003 的样本 A～I | 先画同一条序列怎样切给两张卡 |
| 010（当前） | 压缩了 009 的前向结果，从 ABCD 直接画到 `out_E → loss → dout_E` | 继承了样本和两张卡，但省掉了 009 已经走过的中间几行 |

**Step 010 最值得学的是 Step 004 和 Step 003。** 学 004 的“原图先回来”：读者先找到熟悉的那一格。学 003 的“只加本步标注”：新增问题放在原图旁边或图下。Step 009 的章末已经给了我们完整底图，也留下了恰好适合反向开篇的问题。[Step 004 章首](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/01-tensor-parallel/steps/step-004-tensor-parallel/README.md:5) · [Step 003 章首](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/01-training-basics/steps/step-003-dataloader/README.md:5) · [Step 009 章末原图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-009-context-parallel-forward/README.md:322)

**我建议 Step 010 的第一张图直接取 Step 009 章末原图。** 保留左右两列、前向两轮、`update_out_and_lse`、`out_proj` 和 `cross_entropy`。然后只在图下加这一句：

> 沿右列看 E：它的预测已经和目标 F 算出了 loss。现在沿这条计算路径往回走，E 在前向用过 rank 0 的 K/V[ABCD]，这将给 ABCD 带来什么梯度贡献？

这样，章首图一只负责接回上章。等读者在原图里找到 `out[E..H]` 和 `cross_entropy`，下一张局部图再引入 `dout`，说明它从哪里来。

用户：好的，那么根据你的推断，在 Terminal 中给出的双手图片是什么样的？

助手：我会直接从 Step 009 的 README 取出章末原图，在终端打印成 Step 010 的章首候选稿，图下只接一个反向问题。

## 1. 章首 · 接回 Step 009：从 E 的预测往回看

```text
                      CP rank 0                  CP rank 1                       | 注释
collate_batch         A B C D                    E F G H                         | 同一条样本，各四个位置
Q/K/V projection      Q,K,V[A..D]                Q,K,V[E..H]                     | 本层输入在本地投影
step 0 · send_recv    K,V[A..D] ---------------> next_k, next_v                  | 放大送往 rank 1 的方向
step 0 · compute      local block                O_local, LSE_local              | E 先算 {E}
step 1 · compute      skip future block          O_hist,  LSE_hist               | 换块后，E 再算 {A,B,C,D}
update_out_and_lse    out[A..D]                  out[E..H]                       | 每个查询按自己的分母合并
out_proj, ...         logits[A..D]               logits[E..H]                    | 本地输出继续经过后续层
cross_entropy         targets[B..E]              targets[F..I]                   | E 的预测与 F 比较
```

沿右列从下往上看：E 的预测已经和目标 F 算出了 loss。前向时，rank 1 的 E 用过 rank 0 的 K/V[ABCD]。反向时，E 对这块 K/V 的梯度贡献怎样回到 rank 0？

用户：那么也就用这样图吧

助手：我把终端里确认的图放进 Step 010 章首，并核对图中每一行都与 Step 009 的章末原图一致。

助手：Step 010 章首已换成 Step 009 的章末原图。图下接着问：E 在前向用过 rank 0 的 K/V[ABCD]，反向时，它对这块 K/V 的梯度贡献怎样回到 rank 0？[查看章首图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:7)

用户：好的，那我们现在来考虑一下这边的章中这个图是要如何一步步去体的返回回去呢？
看一下我们之前记得的唯一一个考虑返回的部分是 TensorPallery。这里会提到如何把如何核置不同的 Model 把这个梯度给传回去。当时有讲吗？

助手：我会查 Step 004、005～006 和 007～008 的正文，确认当时哪一章真的画过“梯度从一张卡传回另一张卡”，再用那张图给 Step 010 的章中图找起点。

**当时讲过。你记得的“这张卡前向用了上一张卡的张量，反向要把梯度传回去”，最直接的出处是 Step 007 的 Pipeline Parallel。** 那里是同一个模型切成三段。GPU 0 把隐藏状态 `h₁(A)` 发给 GPU 1；反向时，GPU 1 算出 `∂loss/∂h₁(A)`，发回生成它的 GPU 0。Step 008 的 §2.1.2 又用数字演示了一次：本地权重的梯度留下，对上游输入的梯度发回。[Step 007 §2.3 的双向图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/03-pipeline-parallel/steps/step-007-pipeline-parallel-afab/README.md:92) · [Step 008 §2.1.2 的算例](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/03-pipeline-parallel/steps/step-008-pipeline-parallel-1f1b/README.md:131)

Step 004 的 Tensor Parallel 主图展开的是 **MLP 前向时两张卡怎样合算输出**，章末指向了 `Copy.backward()`，正文没有逐跳画反向。Step 005～006 确实画了梯度通信，追的是**不同模型副本对同一权重的梯度怎样求平均**。所以这次可以借 Step 007 的画法：先认出前向用过哪个张量，再追对那个张量的梯度。[Step 004 章末](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/01-tensor-parallel/steps/step-004-tensor-parallel/README.md:209) · [Step 005 章中](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/02-data-parallel/steps/step-005-data-parallel-naive/README.md:35)

**Step 010 的章中，我建议分三次画。第一张只打开章首右列的最后几行：**

```text
Step 010 章中图一 · 先沿 Step 009 的右列，找到反向入口

                              rank 1 · 放大位置 E
前向已经走过                  out_E → 后续模型层 → logits_E → 与目标 F 算交叉熵
反向现在走回                  out_E ← 后续层沿计算图逐层反向 ← loss.backward()
                                ↑
                              到达 out_E 的梯度，记作 dout_E = ∂loss/∂out_E

交给谁？                      RingAttentionFunc.backward(ctx, dout)
                              rank 1 的 dout 有 E～H 四行，dout_E 是其中 E 的一行。
```

这张图停在 **`dout_E` 已经到达 rank 1**。这里画的是后续计算把梯度交给本层 attention；图中还没有从 rank 1 发给 rank 0 的箭头。[Picotron 反向入口](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:54)

后面每张只增加一件事：

1. **图二：从 `dout_E` 到 E 对 `v_A` 的贡献。** 前向时 `v_A` 在 `out_E` 里占了 1/5；反向时 E 对 `v_A` 的贡献就是 `dout_E/5`。这一步只回答“rank 1 算出了什么”。
2. **图三：从单个贡献回到整块通信。** ABCD 还被其他查询用过。沿源码的两轮画出各 rank 对同一块的贡献怎样累加，以及 rank 0 最终怎样接回 `dK[ABCD]、dV[ABCD]`。这是 CP 比之前那张 PP 边界图多出来的关系。[块内反向](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:139) · [梯度累加与返回](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:89)

用户：我们的当前 CEP 部分有专门的 backward 部分，但为什么当时的 tensor parallel 里面没有了？

助手：我查一下 Step 004 教程里 TP 的两个通信算子，看它们各自的 `backward` 做什么，再和 CP 的反向入口对照。

**TP 当时也有专门的 `backward`。** Step 004 的正文主要追的是“MLP 的权重怎么切、前向输出怎么合”，章末只点到了反向通信入口，所以读起来像是没有讲反向。这里要分清**教程源码实现了什么**和**我们当时展开读了什么**。[Step 004 章末](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/01-tensor-parallel/steps/step-004-tensor-parallel/README.md:209)

回到你熟悉的 Step 004 那张 MLP 图，沿前向箭头倒着读，就能找到两处：

| TP 的位置 | 前向时 | 反向时 |
|---|---|---|
| **下投影的输出** | 两张卡各算一份局部输出，`Reduce.forward` 求和得到 `Y = P₀ + P₁` | 加法对每个加数的导数都是 1，所以两条支路各自使用同一个上游梯度 `dY`。`Reduce.backward` 直接返回 `grad_output`。[源码](/home/hongshi/projects/picotron_tutorial/step4_tensor_parallel/tensor_parallel.py:17) |
| **上投影的输入** | 两张卡都用完整的 `X`，各算自己的权重分片。`Copy.forward` 直接返回本地已有的 `X` | 两个分片都对**同一个 X** 贡献了梯度，所以 `Copy.backward` 用 `all_reduce(SUM)` 把两份贡献相加，得到完整的 `dX`。[源码](/home/hongshi/projects/picotron_tutorial/step4_tensor_parallel/tensor_parallel.py:53) |

**为什么 CP 的反向值得单开一步？** 在教程的 TP 里，本地矩阵乘法交给 `F.linear`，PyTorch 会算本地权重分片和输入的梯度；跨卡规则写在上面这些小算子的 `backward` 里。CP 则把**整个环形 attention** 包成了一个自定义算子。它的 `backward` 自己负责重新传 K/V、恢复注意力权重、算各块的 dQ/dK/dV，再把累积的 dK/dV 送回原块所在的 rank。这里多了一整段要追踪的通信循环。[TP 的本地线性层](/home/hongshi/projects/picotron_tutorial/step4_tensor_parallel/tensor_parallel.py:160) · [CP 的反向循环](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:72)

两章之间可以用同一个问题接起来：**前向时，哪些计算用过同一个张量？** TP 的两个权重分片用过同一个 `X`，反向就合并对 `X` 的贡献；CP 的两组查询用过同一块 `K/V[ABCD]`，反向就合并对这块 K/V 的贡献，并让 rank 0 接回。这是 Step 010 可以从 Step 004 继承的理解。

用户：但是问题是我们当时这边的 tensor parallel 需要单独写这个 backward 吗？我的理解是我们当前的这个 cp 是不是要单独写这边的 backward，但是当时的 tp 不用。

助手：我把“单独写 backward”具体到两个对象来看：整个 MLP，以及 MLP 里的跨卡通信算子。

**如果你指的是“要不要给整个并行模块写一份 `backward`”，你的理解是对的。** 在我们读的 Picotron 实现里，Step 004 没有手写整个 TP MLP 的反向；Step 010 确实手写了整个 Ring Attention 的 `RingAttentionFunc.backward`。

区别在于，**哪些运算交给了 PyTorch，哪些需要 Picotron 明确写出跨卡规则**：

- **TP 的本地矩阵乘法**用 `F.linear(X, W分片)`。PyTorch 自动算出本地的 `dX` 贡献和 `dW分片`，所以不用写一份 `MLP.backward`。但两张卡都用过同一个 `X`，两份 `dX` 怎么合并？教程为这个通信边界写了 `Copy.backward`，里面执行 `all_reduce(SUM)`。[本地矩阵乘法](/home/hongshi/projects/picotron_tutorial/step4_tensor_parallel/tensor_parallel.py:160) · [手写的通信反向](/home/hongshi/projects/picotron_tutorial/step4_tensor_parallel/tensor_parallel.py:53)
- **CP 的环形 attention** 通过 `RingAttentionFunc.apply(...)` 整体接入 autograd。后续层把 `dout` 传回来后，Picotron 写的 `RingAttentionFunc.backward` 接手整个环：重新收发 K/V、计算各块梯度、把累计的 dK/dV 送回归属卡。[CP 的入口与反向实现](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:54)

所以可以这样记：**TP 手写的是通信边界的反向；CP 手写的是整个环形 attention 的反向。** 从训练循环看，两者都由同一次 `loss.backward()` 触发。

用户：那这边的 TP，我们这个 Picatron 里面需要手写这边的 backward 还是说这边其实交给了 Pytorch？

助手：我看一下主仓的列并行和行并行线性层实际调用哪条路径，确认哪些梯度由 PyTorch 算，哪些由 Picotron 手写。

**Picotron 主仓的 TP 既用了 PyTorch 自动求导，也有手写的 `backward`。** 从训练者的角度，你只调用 `loss.backward()`。从实现者的角度，关键是看本地线性层和跨卡通信分别由谁负责。

以 Step 004 熟悉的 MLP 上投影为例，两张卡持有不同权重分片，但使用同一个输入 `X`。**主仓默认路径**分两步：

1. **PyTorch 算本地梯度。** 每张卡执行 `F.linear(X, W分片)`。反向时，PyTorch 自动算出本地权重分片的梯度，以及这张卡对 `dX` 的贡献。[默认线性层](/home/hongshi/projects/picotron/picotron/tensor_parallel/tp_communications.py:103)
2. **Picotron 手写跨卡规则。** 两张卡算的都是对同一个 `X` 的贡献，必须相加。PyTorch 沿计算图走到 `CopyToModelParallelRegion.backward` 时，会调用 Picotron 写的 `all_reduce(SUM)`，得到完整的 `dX`。[通信算子的 backward](/home/hongshi/projects/picotron/picotron/tensor_parallel/tp_communications.py:29)

主仓还多了一条**可选的异步路径**。开启 `async_all_reduce` 时，`LinearWithAsyncAllReduce.backward` 连本地线性层的梯度也手写了：先算 `dX` 并发起异步求和，再趁通信进行时算 `dW`。这个选项默认关闭。[路径选择](/home/hongshi/projects/picotron/picotron/tensor_parallel/tensor_parallel.py:71) · [异步 backward](/home/hongshi/projects/picotron/picotron/tensor_parallel/tp_communications.py:83)

所以，之前说“TP 手写通信边界的反向”，准确适用于 **Step 004 教程和主仓的默认路径**。它们都无需给整个 MLP 另写一份 backward。

用户：好的，我们现在来看一下吧。我们看完了这张手之后，这个编的张中这边的图到底应该怎么画

助手：我会沿用章首的两个 rank 和同一块 K/V[ABCD]，先在终端画章中候选图。图里先交代梯度从哪里来，再画它怎样回到 rank 0。

我建议章中用**一张两列、三段的图**。章首已经把 E 走到 loss 的前向画完了，章中从这张图的底部接起。先解释 `dout`：它是后续层传给 attention 输出 `out` 的梯度；`out` 的每个位置都有对应的一行梯度。然后全图只跟住 **rank 0 的 K/V[ABCD]**。

```text
Step 010 · 章中主图：前向用过 rank 0 的 ABCD，反向怎样把它的梯度还回来？

                         rank 0 · 负责 A～D                   rank 1 · 负责 E～H
                         ──────────────────                  ──────────────────
① 接章首：先在本地走回 attention
   前向留下的输出         out 的 A～D 行                       out 的 E～H 行
   loss.backward()       ↓ 后续层沿计算图反向                 ↓ 后续层沿计算图反向
   attention 收到        dout 的 A～D 行                      dout 的 E～H 行
                                                            └─ E 这一行 = ∂loss/∂out_E

② 反向第 0 轮：同一个 ABCD，两种消息
   发原始块              K/V[ABCD] ────────────────────────→ 收下，下一轮拿来计算
   算本地贡献            用本地 Q 和 dout 算出 ABCD 的 dK、dV
   发已有贡献            ABCD 已有的 dK、dV ───────────────→ 收下，下一轮拿来累加

③ 反向第 1 轮：rank 1 给同一个 ABCD 加上自己的贡献
                                                            用本地 Q 和 dout，
                                                            对收到的 ABCD 算出 dK、dV
                                                            ↓ 同一位置相加：A 对 A，B 对 B……
   原块的归属卡接回       累计的 dK[ABCD]、dV[ABCD] ←──────── 发回整块累计梯度
                         ↓
                         沿本地 K/V 投影继续反向
```

图里最值得保留的是②的**两根向右箭头**。第一根运的是 **K/V 原块**，因为 rank 1 前向用过 ABCD，但留给反向的原始 K/V 是它自己的 EFGH。第二根运的是 **rank 0 已经算出的梯度贡献**。这样到了③，“拿什么来算”和“算完加到哪里”都有了对应的箭头。[前向保存](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:48) · [反向收发与累加](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:72)

图中省略了反方向流动的 EFGH 块。下一张局部图只放大③里的**“rank 1 怎样算出自己的贡献”**，再拿 E 对 A 的那一格解释。这样主图先解决“梯度怎么回来”，读者不必同时读 softmax 的求导公式。

用户：我觉得这好像也好多了，这样我就能够明白到底是在哪一步需要开始仔细去看对吗。

助手：我把这次的阅读落点记到 Step 010 的 flow。

对。你可以先用①确认 `dout` 已经到达，再用②认出 rank 1 收到的两样东西：**原始 K/V[ABCD]** 和 **rank 0 对它算出的梯度**。

**真正需要放慢的是③，在“rank 1 算出自己的贡献”和“把两份贡献相加”之间停一下。** 前一句是计算，后一句是累加。先只看计算里的一个格子：前向时，A 的 `v_A` 对 E 的输出占了多少；反向时，E 收到的 `dout_E` 有多少应计入 `dV[A]`。弄清这一格，再回主图看整块怎样相加、送回 rank 0。

这样下一步的阅读入口就很具体了：打开 `ring_attention_backward`，先读恢复权重 `P` 和计算 `dV` 的两行。[块内反向源码](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:139)

用户：那么先把这个写在张中途这边吧。

助手：我会把确认的三段图放在章首之后，并在图下标出第③步的细读入口：先看 rank 1 怎样算自己的贡献，再看两份梯度怎样相加。

助手：已把三段主图写入 Step 010 的章中。图下标出了细读入口：到③时，先追 E 对 `v_A` 的那一份梯度，再回图看整块贡献如何累加并送回 rank 0。[查看章中主图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:23)

用户：好的，那么现在的问题就变成了：例如这边的 rank，这边的 rank 已经拿到了，这边的 loss output e 对应的 loss，但是呢，他除了自己的 kv 之外，他还需要考虑很多部分，来源于这边的 ad 的 a 到 d 的 rank0。那么在这个这个时候，他就需要 rank0 发过来，呃，本本身的 kv 收下来了之后，用本地的 q 和 dout 来算出这边的 dv，我觉得我这边是没有明白。

那么接下去呢，我的意思是，我们之前看过这边的 The Out，我记得当时到上面一步有推过，但是后续的部分还是太麻烦了，所以就没有再具体看这边的内容。那么我觉得这里的反向的第二步，需要好好的看清楚。那么我觉得这里的分类本身没有什么太大的问题的情况下，你先看一下这边，章节应该分几个小节，并且每几个小节当中的内容需要怎样使用数学公式、代码块以及或者说更多的用图，把这里的内容讲清楚，最好也考虑一下，或者说如果这边用了哪些的通信原语，也需要看一下，然后最好参照的流程是基于这边的函数的调用的流程，也就是看一下本地的 Picotron 的主仓。

助手：我会沿本地 `RingAttentionFunc.backward` 核对调用顺序，把“rank 1 怎样从本地 Q、收到的 K/V 和 `dout` 算出 dV”单独列成一节，再看通信原语应放在哪一步解释。

我建议保留当前三段主图，下面分 **4 个小节**。其中 **§2.2 单独讲 dV**，这是你现在真正卡住的地方。进入 `RingAttentionFunc.backward(ctx, dout)` 时，rank 1 拿到的是损失对本地 attention 输出的梯度 `dout`，E 对应其中一行 `dout_E`。这一点在主图①已交代，后面直接从这个输入出发。

| 小节 | 顺着本地源码读什么 | 用什么讲清楚 |
|---|---|---|
| **2.1　rank 1 开始算 ABCD 前，手里已有和还缺哪些张量？** | 外层 `backward` 从 `ctx.saved_tensors` 取本地 Q/K/V、完整 out、LSE。第 0 轮发起 K/V 交换，同时算本地块；等 `kv_comm.wait()` 后换块，第 1 轮 rank 1 手里的 K/V 才是 ABCD。 | **一张到达前后图。** 左列写本地一直持有的 Q、dout、out、LSE，右列写 K/V 从 EFGH 换成 ABCD。图下用三行说明：`send_recv` 登记 `isend/irecv`，`commit` 用 `batch_isend_irecv` 发起，`wait` 等待完成。 |
| **2.2　ABCD 到了，rank 1 怎样算出对 dV[A] 的贡献？** | 进入内层 `ring_attention_backward`，沿 `S → P → dV` 读。 | **一张数据流图、一个 E→A 的数值例子、三行源码。** 先讲一个位置，再扩到整块。 |
| **2.3　同一次调用还返回 dQ、dK，它们各属于谁？** | 继续沿内层的 `dP → dS → dQ、dK` 读，此时才用到收到的 V 和前向完整 out。 | **一张分叉图。** 从 `S = scale × QKᵀ` 分两支：`dQ = scale × dS K` 属于本地查询 EFGH；`dK = scale × dSᵀ Q` 属于当前键块 ABCD。softmax 的求导细节可折叠。 |
| **2.4　两份 ABCD 梯度怎样相加，再回到 rank 0？** | 从内层返回外层。`dq` 留在本地累加；等 `d_kv_comm.wait()`，把本轮算出的 dK/dV 与收到的同块梯度逐元素相加，再发给环上邻居。最后一次 `wait()` 后返回归属卡收到的梯度。 | **一张两轮通信图。** 标清发件人、收件人和载荷。§2.1 的 `kv_comm` 运原始 K/V，这里的 `d_kv_comm` 运累计 dK/dV；两者使用同一套点对点原语。 |

这个顺序对应源码的嵌套关系：**§2.1 在外层准备输入 → §2.2、§2.3 打开一次块内计算 → §2.4 带着三个返回值回到外层。** [外层循环](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:72) · [块内反向](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:130) · [通信原语](/home/hongshi/projects/picotron/picotron/context_parallel/cp_communications.py:22)

**§2.2 应该怎样画？** “用本地 Q 和 dout 算 dV”这句话省掉了最重要的中间量：**前向时 E 给 A 分配了多少权重**。我建议图里明确画两条输入线：

```text
rank 1 · 放大 E 对 v_A 的这一份梯度

本地 q_E + 收到的 k_A  ──→  打分 s_EA  ──┐
前向保存的整行 LSE_E  ───────────────────┴─→  P[E,A] = exp(s_EA − LSE_E)
                                                      │
后续层传来的 dout_E  ─────────────────────────────────┴─→  P[E,A] × dout_E
                                                          E 对 dV[A] 的一份贡献
```

沿用原例子，`s_EA = 0`，`LSE_E = ln 5`，所以 `P[E,A] = 1/5`。前向的 `out_E` 里有一项 **`(1/5) × v_A`**。固定 Q 和 K，让 `v_A` 的某个分量增加一点，`out_E` 的对应分量只增加它的 1/5。沿这条乘法反向，E 对 `v_A` 的梯度贡献自然也是 **`(1/5) × dout_E`**。如果 `dout_E = [10,5]`，这份贡献就是 `[2,1]`。

最后再贴源码，读者就知道每一行在图中对应哪里。以下摘出当前历史块的三行：

```python
S = torch.matmul(Q, K.transpose(-2, -1)) * sm_scale
P = torch.exp(S - softmax_lse.unsqueeze(-1))
dV = torch.matmul(P.transpose(-2, -1), dO)
```

最后一行把查询 E、F、G、H 对同一个 A 的贡献加起来，同时算完 A～D 四行。**算 dV 这条支路，远端 K 用来恢复权重，`dO` 就是传入的 `dout`；远端 V 的数值在下一条 `dP = dO @ Vᵀ` 支路才用上。** 把这两件事分成 §2.2 和 §2.3，就不会在刚开始理解 dV 时，一下子被整套反向公式淹没。[对应源码](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:133)

用户：我觉得没问题，我们暂时先按照这样子来删写清，来划分这里的内容。

助手：我会把确认的四个小节写进 Step 010：§2.2 专门讲 E 对 `dV[A]` 的贡献，§2.3 再讲 dQ、dK，最后回到外层循环看梯度怎样送回 rank 0。

助手：已按本地 Picotron 的调用顺序写好四节，并同步加入阅读目录。建议先读 §2.2：从 E 对 A 的前向权重 1/5，推到 E 对 dV[A] 的梯度贡献 [2,1]，再对照源码看四个查询的贡献怎样相加。[查看 §2.2](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:76)

用户：每個小章節之間都用分格符把一頁給分乾淨

助手：我会在 Step 010 的各级章节标题前加上 Markdown 水平分隔线，让目录、章首、章中主图和 §2.1～§2.4 各自成段。

助手：已在 Step 010 加上 6 条水平分隔线，将目录、章首、章中主图和 §2.1～§2.4 清楚隔开。[查看 README](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md)

用户：但问题变成了这里的这个已经换快的内容。我其实不是特别清楚，特别是在读 2.1 的时候，读 2.1 的时候，本地查询和前向记录到底是哪里来的？KV 又是哪里来的？这一系列的东西，我觉得当前的这个 repo 不适合用之前类似于 Kubernetes 的形式来用函数调用，因为这边没有多个跳转的一个部分，而更多的是对于某一个特定的数据的戒毒，是我的理解。
或者说某一部分 data 到底是怎样的流动的？但是当前的这个 2.1 其实我也看不懂，我不知道这边的 2.1 到底是在讲解这中主图的哪一块的。

助手：我先对照 §2.1 和本地源码，把主图里它负责的那根箭头标出来，再用终端小图说明每个张量从哪里来，以及‘换块’究竟换了什么。

助手（终端图同下）：**§2.1 放大的是章中主图②的第一根箭头。** 从 rank 0 发出原始 `K/V[ABCD]`，一直读到 rank 1 可以拿它做第 1 轮反向计算。主图③里 E 对 A 的梯度怎么算，是 §2.2 接着讲的。这里按**张量从哪里来、在哪一轮被使用**来读，比按函数跳转来读更清楚。

当前 §2.1 有一处容易误读。图把 `Q、dout、out、LSE` 放在「本地查询与前向记录」同一列，但它们到达 rank 1 的时间不同。可以这样画：

```text
沿着 rank 1 读，两张卡分别负责 ABCD 和 EFGH

前向时
  rank 1 的隐藏状态 X[EFGH] → 本层的 Q、K、V 投影 → Q[EFGH]、K[EFGH]、V[EFGH]
  rank 0 的 K/V[ABCD] ─────→ rank 1 前向时用过它，和本地块一起算出 out、LSE
  rank 1 留给反向的五项       Q[EFGH]、K[EFGH]、V[EFGH]、out[EFGH]、LSE[EFGH]

反向时
  后续层沿计算图传回          dout[EFGH] = ∂loss/∂out[EFGH]
  第 0 轮                    rank 1 用本地 K/V[EFGH] 计算，同时收发 K/V
  主图②的第一根箭头           rank 0 的 K/V[ABCD] ──→ rank 1 的 next_k、next_v
  第 0 轮末                  wait() 完成 → k = next_k，v = next_v
  第 1 轮入口                查询仍是 Q[EFGH]，当前 k、v 已经指向 ABCD
```

这里的 **out 和 LSE 都按查询位置保存**。以 E 为例，`out_E` 是前向看完 A～E 后得到的输出向量，`LSE_E` 是这五个可见位置的 softmax 分母取自然对数。等后续层反向走回这个输出，PyTorch 才把 `dout_E` 交给 attention。这样，在读图时就能分清「前向留下了什么」和「反向刚收到什么」。[前向保存与反向入口](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:48)

**为什么 ABCD 要再发一次？** rank 1 在前向用过 ABCD，保存下来的是它对 EFGH 输出和分母的影响。源码在环开始转动前就复制了 rank 1 自己的 K/V，所以反向从保存记录里取出的原始块是 EFGH。要重新算「E 当时给 A 多少权重」，还得让 `q_E` 再遇到 `k_A`。**这就是 §2.1 的终点，也是 §2.2 的起点。** [保留本地原块](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:25) · [反向换块](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:100)

用户：把图放在 2.10 
然后我们再继续。当我们继续的时候，我们需要知道这边的 dout 是不是分别的 dout。
以及这边的 Loss 是不是 EFGH 每一个单独预测的 Logits 的 Loss

助手：我把刚才的图放进 Step 010 的 §2.1，再对照训练代码，用 E 的预测说明每个位置的 loss 和 `dout_E` 是怎样连起来的。

助手：图已放进 Step 010 的 §2.1，替换了原来的三行表。[查看 §2.1](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:69)

**是的，E、F、G、H 各有一次预测，各有一项交叉熵。** 沿用图中的一条样本，rank 1 上的对应关系是：

```text
位置          E          F          G          H
预测分数      logits_E   logits_F   logits_G   logits_H
目标 token    F          G          H          I
交叉熵        ℓ_E        ℓ_F        ℓ_G        ℓ_H
```

例如，`ℓ_E = −ln P(F | A…E)`。Picotron 在普通训练路径里用 `reduction='mean'`，所以这个单样本例子的本地微批 loss 是四项的平均值。代码再除以梯度累积步数，对得到的标量调用一次 `backward()`。[目标右移一位](/home/hongshi/projects/picotron/picotron/data.py:105) · [交叉熵与反向入口](/home/hongshi/projects/picotron/train.py:47)

**`dout` 也能按位置分开看。** rank 1 的 attention 收到一个与 `out[EFGH]` 同形状的梯度张量。沿序列维取 E，得到 `dout_E = ∂L/∂out_E`，它是一个向量。这里有两个容易混在一起的“分别”：

- **按查询位置分。** E、F、G、H 各有自己的输出梯度。如果后面还有一层因果 attention，F 的预测也可能用到 E 的表示，所以 F 的损失也可能对 `dout_E` 有贡献。
- **换 K/V 块时。** rank 1 第 0 轮算本地 EFGH，第 1 轮算远端 ABCD，**两轮用的是同一份 `dout[EFGH]`**。只看 E，前一轮用 `dout_E` 算 E 对本地 V 的贡献，后一轮仍用这个 `dout_E` 算 E 对 A～D 的 V 的贡献。这正是 §2.2 中 `P[E,A] × dout_E` 的来历。[反向循环传入的张量](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:81)

用户：那么，作为一个资深的工程师，你觉得在拆解这边的过程当中，这个是最好的方法吗？还是有别的更好的方法？

助手：我先核对 Step 010 现有四节各在追什么，再判断哪里适合沿数据流讲，哪里需要回到源码。

助手：我会保留现在的四节，但把阅读顺序稍微倒过来一点。**先用单卡弄清楚「要算出哪一项梯度」，再看分到两张卡后「谁有材料、谁来算、结果归谁」。** 这比一开始就跟着 `send_recv → commit → wait` 走，更适合这一章。

拿你刚问的 E 和 A 来看，只需要先看两行：

```text
前向   out_E 的加权和里，有一项  P[E,A] × v_A
反向   已知 dout_E，这条路径给 dV[A] 贡献  P[E,A] × dout_E
```

为什么这样拆？假设 E 给 A 的权重是 1/5，只改变 `v_A` 的一个分量，`out_E` 的同一分量就跟着变化 1/5。因此，反向走过这条路径时，传给 `v_A` 的梯度也是 `dout_E` 的 1/5。到这里，一张卡就能把数学讲清楚。**分卡之后才出现工程问题：`dout_E` 在 rank 1，`v_A` 来自 rank 0。**

用这个问题回看现有章节，每节就有了具体的用途：

| 小节 | 带着什么问题读 | 从源码里看什么 |
|---|---|---|
| §2.1 | rank 1 有了 `dout_E`，怎么算回 E 当时给 A 的权重？ | `q_E` 和整行 `LSE_E` 在本地。原始 K/V 块到达后，取其中的 `k_A` 就能恢复 `P[E,A]`。 |
| §2.2 | E 的贡献算出来了，F、G、H 的贡献放在哪里？ | `dV = Pᵀ @ dO` 把四个查询对同一个 A 的贡献加到 `dV[A]` 这一行。 |
| §2.3 | 同一次反向还算出 `dQ` 和 `dK`，各跟着谁走？ | `dQ[E]` 跟着查询 E 留在 rank 1 累加，`dK[A]` 跟着键 A 的梯度块走。 |
| §2.4 | rank 0 最后收到的 `dV[A]` 完整了吗？ | 核对两组查询对同一个 A 的贡献是否各加了一次，累计结果是否回到持有 `v_A` 的 rank 0。 |

你刚问的「每个位置是不是有自己的 loss 和 dout」，我会放在**章中主图①**，旁注一句就够了：**每个预测位置各有一项交叉熵；反向走到这一层时，每个查询位置各有一行输出梯度。换 K/V 块时，E 始终用同一行 `dout_E`。** 然后在 §2.1 图前放上面那两行前向与反向。这样第一次看到「rank 0 又发来 ABCD」时，你已经知道自己在等什么，以及它到了要用来算什么。[块内反向源码](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:130)

用户：那么，如果这样子修改的话，是全部都修改吗？还是说，按照当前的代质问题，对于这边来进行一次重构？

助手：我会按你刚问的「loss、dout、远端 K/V 怎么接起来」划出改动范围，标明具体到哪张图、哪一段。

助手：我建议做一次**局部重构**，集中改两处：**章中主图①**和 **§2.1 的开头**。现在 §2.2 已经能解释 E 怎样给 `dV[A]` 贡献一项梯度，§2.4 也已经讲清这份贡献怎样回到 rank 0。阅读时卡住的地方更早：看到 rank 0 发送 ABCD 时，你还不知道 rank 1 手里的 `dout_E` 从哪里来，也不知道它在等 ABCD 里的什么。

| 改动位置 | 具体怎么改 |
|---|---|
| **章中主图①** | 展开 rank 1 这一列。先画 E、F、G、H 分别预测 F、G、H、I，四项交叉熵取平均；再画后续层把梯度传回 `out[EFGH]`，其中 E 那一行叫 `dout_E`。这里还要看出一个区别：E 有自己的预测损失，而 `dout_E` 包含所有经过 `out_E` 的损失贡献。 |
| **§2.1 开头** | 替换现有导语，用两行把读者接到已有的换块图。前向时，`out_E` 里有一项 `P[E,A] × v_A`。反向时，E 给 `dV[A]` 的贡献是 `P[E,A] × dout_E`。此时 `dout_E` 已到，`q_E` 和 `LSE_E` 在本地，要恢复 `P[E,A]` 还缺远端的 `k_A`。读到这里再看原图的 `K/V[ABCD] → rank 1`，这根箭头就有了目的。 |

**§2.1 讲到「材料到齐」就停。** 到 §2.2 再用已有的 1/5 算例真正算一次，随后 §2.3 看 dQ、dK 的归属，§2.4 看梯度回到原卡。这样可以沿用现有四节，也能避免把同一个推导读两遍。

用户：好的，那么对这边来一次局部重构，并告诉我你打算局部重构哪些地方。

助手：我会用 repo-reading-chapter-flow 做这次局部重构。第一处改章中主图①，在 rank 1 一列画出四个位置的损失和 `dout_E` 的来源。第二处改 §2.1 导语，用 E 对 A 的一项贡献解释为什么要等远端的 `k_A`。

助手：已完成 Step 010 的两处局部重构。

1. **章中主图①** 展开了 rank 1 的四个预测位置。现在可以沿 E 这一列看到它用 `logits_E` 预测 F，得到交叉熵 `ℓ_E`，再看到四项损失如何取平均。反向走回本层时，`dout_E` 汇集所有经过 `out_E` 的损失贡献。图中采用单样本、梯度累积步数为 1 的例子。[章中主图①](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:45)
2. **§2.1 开头** 并排写出了前向的 `P[E,A] × v_A` 和反向的 `P[E,A] × dout_E`。这样读到换块图时，就知道 rank 1 已经有 `dout_E`、`q_E` 和 `LSE_E`，等 rank 0 发来的 `k_A` 到达，就凑齐了恢复 `P[E,A]` 的材料。[§2.1 导语与换块图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:75)

用户：所以，在圆码这边，这里的对应的是每个物流商各个位置的交叉商，对吗？
然后除以 4 之后变成了这边的 dEFGH。

用户：所以，在圆码这边，这里的对应的是每个物流商各个位置的交叉商，对吗？
然后除以 4 之后变成了这边的 dEFGH。有一点，我不是特别懂。这边的交叉商是预测某一个 Digit，预测某一个地方的 logist 的时候，对每一个位置都给出了对应的一个可能性。然后修剪了之后的话。
得到这里的 loss，这边的 loss 到底是怎么计算来着？我有点忘了。

助手：我先对照 Picotron 里计算交叉熵的几行，用 E 预测 F 的例子说明词表上的概率、四个位置的平均 loss，以及反向传回的 `dout[EFGH]`。

助手：对，**E、F、G、H 四个位置各有一项交叉熵。四项相加再除以 4，得到一个标量 `loss`。你说的 `dEFGH`，如果指图里的 `dout[EFGH]`，它要到反向传播时才算出来。**

先只看 E。模型读到 A～E，在 E 这个位置输出一整行 `logits_E`。这一行给**词表里的每个候选 token** 各打一个分。对这一行做 softmax，就得到“下一个 token 是谁”的概率分布。训练数据已经告诉我们，真实的下一个 token 是 F。[输入与右移一位的目标](/home/hongshi/projects/picotron/picotron/data.py:107)

假设在 E 这一行，模型给 F 的概率是 0.50。这个位置的交叉熵就是 **`ℓ_E = −ln(0.50) ≈ 0.693`**。如果给 F 的概率提高到 0.90，损失就降到约 0.105。训练时直接取真实目标 F 对应的概率，无需先挑出概率最高的 token。源码把原始 logits 直接交给 `F.cross_entropy`，它在内部完成等价的对数概率计算。[交叉熵源码调用](/home/hongshi/projects/picotron/train.py:49)

回到图里的单样本例子，梯度累积步数取 1：

```text
预测位置         E          F          G          H
真实下一 token   F          G          H          I
各位置损失       ℓ_E        ℓ_F        ℓ_G        ℓ_H
                  └─────────── 取平均 ────────────┘
前向得到         loss = (ℓ_E + ℓ_F + ℓ_G + ℓ_H) / 4     ← 一个数
                  │
                  └─ loss.backward()，沿后续模型层往回算
本层收到         dout[EFGH]                              ← 四个位置各一行梯度
```

所以，**`ℓ_E` 衡量“在 E 这里预测 F，损失有多大”；`dout_E` 回答“本层的输出向量 `out_E` 各分量变化一点，会怎样影响 loss”。** 前者是一个数，后者是一个与 `out_E` 同形状的梯度向量。[反向入口](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:54)

用户：其实一般情况下，我只知道下一个目标对应的概率是百分百，那不就对吧？那这边的交叉上不就只有这一个了吗？除非还有别的情况下的统计得到的这边的概率不一样。
但是这边的图中的这个部分是不是可以对齐一下呢？现在看上去没那么整齐。

助手：我会把 E 这一行里的目标概率和模型概率分开说明，再把 README 主图①的四个预测位置、目标和损失逐列对齐。

助手：对，**只看 E 这一个位置，交叉熵里只有真实目标 F 的那一项留下来。** 你说的 100% 属于训练标签。这条样本在 E 后面出现了 F，所以标签给 F 的权重是 1，其余 token 的权重都是 0。

假设模型给 F 的预测概率是 60%，那么：

```text
loss_E = −Σ 标签权重 × ln(模型概率)
       = −1 × ln(0.60)
       ≈ 0.511
```

因此，**一个位置得到一个损失，四个位置得到四个损失**。这里不需要统计别的样本中 F 出现了多少次。模型根据当前上下文算出概率，标签告诉我们该取哪一个。

我已把主图①中 rank 1 的四个位置按等宽列对齐。现在可以沿 E 这一列向下读，也可以横着看四项损失如何取平均。[查看修改后的主图①](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:38)

```text
position       E          F          G          H
logits         logits_E   logits_F   logits_G   logits_H
target         F          G          H          I
cross-entropy  loss_E     loss_F     loss_G     loss_H

mean loss      (loss_E + loss_F + loss_G + loss_H) / 4
```

用户：好的，那我们继续吧。那我们在 2.1 时看的是什么内容呢？

助手：我把 §2.1 接回主图②，沿着 rank 1 从第 0 轮到第 1 轮看一次换块。

助手：**§2.1 只追主图②的第一根箭头：rank 1 已经拿到 `dout_E`，为什么还要等 rank 0 把 `K/V[ABCD]` 再发过来？**

刚才算 loss 时，我们问的是「在位置 E，模型给下一个 token F 多大概率」。现在反向已经走回 attention，问题换成了「前向计算 `out_E` 时，E 给位置 A 多大注意力权重」。后面这个数叫 `P[E,A]`。知道它，才能算出 E 对 `dV[A]` 的那一份贡献。

站在 rank 1，只看 E 这一行：

| 时刻 | rank 1 手里有什么 | 此时能做什么 |
|---|---|---|
| 反向第 0 轮 | 前向留下的 `q_E`、`LSE_E`，后续层传回的 `dout_E`，以及本地 `K/V[EFGH]` | 先算本地块，同时接收 rank 0 的 `K/V[ABCD]`。 |
| 反向第 1 轮入口 | 仍用同一份 `q_E`、`LSE_E`、`dout_E`，当前 K/V 块已换成 ABCD | 现在可以取出 `k_A`，用 `q_E` 和它算回 E 对 A 的打分，再用 `LSE_E` 恢复注意力权重。 |

**为什么是“再发一次”？** 前向时，ABCD 确实经过了 rank 1，也参与算出了 `out_E`。但 Picotron 在 rank 1 为反向保存的是它自己的原始 K/V 块 EFGH。于是反向走到 E 和 A 这对位置时，要从 rank 0 再取一次 `k_A`。[前向保存的张量](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:48)

读完 §2.1，停在这个画面就够了：**`dout_E` 已经在 rank 1，`k_A` 刚刚到达。** §2.2 才把材料用起来，算 `P[E,A] × dout_E`。

用户：在计算前向时，是否可以理解为：这边的 QE 乘以这边的 KA，在一系列的相似度当中看到一个占比之后，再乘以这里的 VA？
反正就是 self-attention 上的内容。反向的时候，我对于 DVA 的贡献，前向按照百分比给，后向按照百分比给，好像也非常合理。
那理解的时候是直接这样理解的，还是应该看公式呢？

助手：我用 E 对 A 这一项，把你的「按百分比给」和 §2.2 的公式对起来。

助手：可以先按你的方式理解，再用一行公式核对。**对 V 这条路径，你说的“前向按百分比给，反向也按百分比给”是准确的。**

前向时，`q_E` 和 `k_A` 做点积并缩放，得到一个打分。把 E 对所有可见位置 A～E 的打分一起做 softmax，才得到你说的占比 `P[E,A]`。假设这个占比是 20%，那么：

```text
前向   A 对 out_E 的贡献  = 0.2 × v_A
反向   E 对 dV[A] 的贡献  = 0.2 × dout_E
```

为什么两边都是 0.2？固定 Q 和 K，只把 `v_A` 的某个分量增加 1，`out_E` 的对应分量就增加 0.2。这个 **0.2 就是这一步乘法的导数**。因此后续层传回 `dout_E` 时，链式法则把它乘以同一个 0.2。

读 §2.2，记住 **“E 对 A 的一份贡献”** 就够了。F、G、H 用过同一个 `v_A`，也会各按自己的注意力权重贡献一份。源码里的 `dV = Pᵀ @ dO` 就是在把这些份额加起来。等到 §2.3 看 Q、K 时，再追问“权重本身改变会怎样”。[Picotron 块内反向](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:141)

用户：为什么这里一定要用 PEAR，不能直接用 Attention 里面的 qk
还有对应的 Softmax 的部分

助手：我会把 `P[E,A]` 展开成 `q_E` 和各个 K 的打分，让你直接看到 softmax 在前向和反向式子里的位置。

助手：可以直接用 **QK 和 softmax**。你说的 `P[E,A]` 只是一个简写。按你熟悉的 attention 公式来讲，先把 E 这一行写出来更好：

```text
E 能看到的位置        A          B          C          D          E

① 算五个打分         [q_E·k_A,  q_E·k_B,  q_E·k_C,  q_E·k_D,  q_E·k_E] / √d

② 对这整行做 softmax → 五个权重，加起来等于 1
                       ↑
                       A 这一格的权重，源码记作 P[E,A]
```

这里要留意 **softmax 是对 A～E 五个打分一起做的**。如果只把 `q_E·k_A / √d` 这一个数送进 softmax，结果总是 1，就看不出 E 给 A 分了多少权重了。

所以 §2.2 完全可以先用你熟悉的写法，把同一个系数上下对齐：

```text
前向  A 对 out_E 的贡献  = softmax(q_E @ K[A:E]ᵀ / √d)[A] × v_A
反向  E 对 dV[A] 的贡献  = softmax(q_E @ K[A:E]ᵀ / √d)[A] × dout_E
```

这里 `K[A:E]` 表示从 A 到 E 的五个 key，`[A]` 表示取 softmax 结果中 A 的那一格。只改 `v_A` 时，Q、K 都固定，**上下两行那个完整的 softmax 系数就是同一个数**。

我会把 `P[E,A]` 放到这两行之后，再用它接源码。这样你第一次读看到的是熟悉的 attention；读到 Picotron 的 `P = exp(S − LSE)` 时，也知道它在用本块打分和前向保存的整行对数分母，恢复刚才 A 那一格的权重。[块内反向源码](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:130)

用户：就这样来修改 2.1 的，一开始的那个 PEA，否则后面读不懂。

助手：我会把 §2.1 开头改成先算 E 对 A～E 的五个打分，再做整行 softmax。等图里取出 A 那一格之后，再引入 `P[E,A]`。

助手：已修改 §2.1 开头。现在先看 `q_E` 和 A～E 的五个 key 怎样算出整行打分，再看 `softmax(S_E)[A]` 怎样取出 A 的权重。前向用这个权重乘 `v_A`，反向用它乘 `dout_E`。读完这两行，正文才引入简写 `P[E,A]`。[查看 §2.1](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md#21-rank-1-开始算-abcd-前手里已有和还缺哪些张量)

用户：好的，那么这边这里的内容知道了。前向是 Attention 的 Self-Attention 的这个公式，但是反向为什么这么写

助手：我用 E 对 A 的这一项把链式法则展开，看前向里的权重为什么会出现在反向式子里。

助手：因为你现在求的是**损失对 `v_A` 的梯度**。沿 E 这条路径，`v_A` 要先影响 `out_E`，`out_E` 再影响 loss。反向就是把这两段的变化率乘起来。

先看第一段。假设 `softmax(S_E)[A] = 0.2`，只改变 `v_A` 的第一个分量。Q 和 K 固定，所以五个注意力权重都固定：

```text
前向   out_E[0] = 0.2 × v_A[0] + B～E 对这一分量的贡献

如果 v_A[0] 增加 0.01，out_E[0] 就增加 0.002。
所以 ∂out_E[0] / ∂v_A[0] = 0.2。
```

再看第二段。假设后续层传回 `dout_E[0] = 10`，意思是当前 **`∂loss / ∂out_E[0] = 10`**。现在沿 E 这条路径往回走：

```text
E 对 dV[A][0] 的贡献 = (∂loss / ∂out_E[0]) × (∂out_E[0] / ∂v_A[0])
                     =          10         ×          0.2
                     = 2
```

**这就是为什么反向写成 `softmax(S_E)[A] × dout_E`。** 前向时，这个权重乘在 `v_A` 上；对 `v_A` 求导时，乘法的系数就留下来了。每个向量分量都乘同一个系数，所以整行也可以这样写。

这里得到的是 **E 对 A 的一份贡献**。F、G、H 各自也有一条通往 `v_A` 的路径，§2.2 的 `dV = Pᵀ @ dO` 把它们按同一个 A 加起来。

用户：请解释一下这部分内容，在反向下面是否可行？然后，该部分是可以展开和收缩的，默认展开。

助手：可以。我会把这段推导放在 §2.1 前向、反向两行公式的正下方，用默认展开的折叠块呈现。收起后可以直接接着读 K/V 换块图。

助手：已把推导放在 §2.1 反向公式正下方，默认展开，点击标题即可收起。例子沿着 `v_A[0] → out_E[0] → loss` 走两段：前向权重 0.2 给出第一段的变化率，后续层传回的梯度 10 给出第二段的变化率。两者相乘，得到 E 对 `dV[A][0]` 的贡献 2。[查看 §2.1 的折叠推导](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:87)

用户：但是有一個問題是往下看的时候其实我也看不懂，就是 2.1 的第二张图那边，我不知道这部分是在说什么。

助手：我会把 §2.1 的第二张图接回第一张图里的公式，只追 `k_A` 从哪里来、什么时候能用。

助手：**第二张图讲的是：反向要再用一次「E 给 A 的权重」，这一次 rank 1 从哪里把它找回来？** 你已经理解了第一张图的 `权重 × dout_E`。读第二张图时，先只盯住这个乘法里的**权重**。

前向时，rank 1 用过来自 rank 0 的 `k_A`，算过 E 对 A 的打分。到了反向，rank 1 保存了自己的查询 `q_E`，也保存了 E 对 A～E 做 softmax 时的**对数分母** `LSE_E`。但它保存的 K/V 是自己的 EFGH，也没有单独存下「E 给 A 的权重是 0.2」。所以反向开始时，**分母已经知道，算分子的 `k_A` 还在 rank 0。**

把原图压成三个时刻，就能看到到底换了什么：

```text
                         rank 1 当前拿来计算的 K/V       E 能用哪个 key？
反向第 0 轮              本地块 [E F G H]                用 k_E 算本地贡献
                         同时，rank 0 把 [A B C D] 发来
收发完成                 当前块从 [E F G H] 换成 [A B C D]
反向第 1 轮              收到的 [A B C D]                现在能取出 k_A
```

此时把第一张图的公式接回来：

```text
本地的 q_E × 刚到的 k_A   → 重新算出 E 对 A 的打分（点积后除以 √d）
这个打分 + 保存的 LSE_E   → 恢复权重：exp(打分 − LSE_E)
这个权重 × 已有的 dout_E  → E 对 dV[A] 的贡献
```

所以，图里 `wait() → k = next_k` 那一行，用人话读就是：**“ABCD 已经收齐，现在轮到 E 拿这块里的 key 来算了。”** 换的是手里的 K/V 块。问问题的还是同一个 E，用的也还是同一行 `dout_E`。

用户：有没有更简单、更容易一眼看明白的方法？

助手：我把视角固定在 E，只画收到 `k_A` 前后发生的变化。

助手：可以。第二张图只回答一个问题：**rank 1 要算回 E 给 A 的权重，还缺什么？**

```text
                     rank 1 已有               还缺
收到前               q_E、LSE_E                k_A
                                                │
                     rank 0 发来 K/V[ABCD]，里面就有 k_A
                                                ↓
收到后               q_E、LSE_E、k_A           材料齐了
```

**为什么只等 `k_A`？** 前向已经给 rank 1 留下了 softmax 的对数分母 `LSE_E`。现在拿到 `k_A`，就能和本地的 `q_E` 重新算出 A 的打分，恢复 A 那一格的权重。

这样两张图就接上了：**第一张图告诉你“反向要用这个权重”，第二张图告诉你“缺的 key 从 rank 0 来”。**

用户：好的，我觉得这张图很清楚，但问题在于当前能拿到的是 Rank1 的 QKV 的 E 的 QKV，即使 Rank0 发来了 ABCD 的 KV，这里还是需要计算一下，到底如何计算，就反向算回去，要把这里的相似度给算回去，到底有多少。对吗

助手：我用前面的 1/5 算例，把「收到 `k_A`」到「算回 E 给 A 的权重」这一步写出来。

助手：对。**rank 0 发来的是 A～D 的 K/V。E 给 A 多大权重，要由 rank 1 自己算回来**，因为查询 `q_E` 在 rank 1。

沿用之前的例子，E 能看 A～E，前向时五个打分恰好都是 0。rank 1 保存了这一行的对数分母 `LSE_E = ln(5)`。反向收到 `k_A` 后，只看 A 这一格：

```text
① 重算相似度打分   (q_E · k_A) / √d       = 0
② 恢复注意力权重   exp(打分 − LSE_E)       = exp(0 − ln 5) = 1/5
③ 算梯度贡献       (1/5) × dout_E         = E 对 dV[A] 的贡献
```

你说的「反向算回去」，具体就是**在反向阶段重做①，利用前向保存的分母完成②，然后才在③算梯度**。所以「相似度到底有多少」有两个数要分清：这个例子的**打分是 0，权重是 20%**。有了保存的分母，恢复 A 这一格时，只需用本地的 `q_E` 和刚收到的 `k_A` 重算这一格的打分。

用户：关键还是这边的 RSE 到底是什么东西

助手：我把 `LSE_E` 放回你熟悉的 softmax 分式里，直接指给你看它对应哪一部分。

助手：你说的 RSE，在 Picotron 里叫 **LSE（Log-Sum-Exp）**。对查询 E 来说，**`LSE_E` 就是这一行 softmax 的分母取自然对数**。把 E 给 A 的权重写成分式，就能看到它在哪里：

```text
                  exp(E 对 A 的打分)
E 给 A 的权重 = ─────────────────────────────────────────────
                 exp(E 对 A 的打分) + … + exp(E 对 E 的打分)
                 └──────────── 这整个分母叫 Z_E ────────────┘

前向保存：LSE_E = ln(Z_E)
```

沿用你的例子，E 能看 A～E，五个打分都是 0。每个 `exp(0) = 1`，所以**分母是 5，保存的 LSE 是 `ln(5)`**。A、B、C、D、E 这五格共用这一个分母，所以在这个注意力头里，rank 1 只需为查询 E 保存一个 `LSE_E`。

反向时，rank 0 发来 `k_A`，rank 1 用 `q_E · k_A / √d` 算回 A 的打分。现在**分子刚算出来，分母前向已经记住了**。熟悉的写法和源码的写法算的是同一个权重：

```text
softmax 分式    exp(0) / 5        = 1/5
源码写法        exp(0 − ln(5))    = 1/5
```

所以看到 `exp(S − LSE)` 时，可以直接读成：**“把这一格的打分取指数，再除以这一行所有可见位置共用的分母。”** [Picotron 恢复注意力权重的源码](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:139)

用户：好的，把这里的两个图都写上吧，一个是... • 你说的 RSE，在 Picotron 里叫 LSE（Log-Sum-Exp）。对查询 E 来说，LSE_E 就是这一行 softmax 的分母取自然对数。把 E 给 A
  的权重写成分式，就能看到它在哪里：
 
                    exp(E 对 A 的打分)
  E 给 A 的权重 = ─────────────────────────────────────────────
                   exp(E 对 A 的打分) + … + exp(E 对 E 的打分)
                   └──────────── 这整个分母叫 Z_E ────────────┘
 
  前向保存：LSE_E = ln(Z_E)

                      rank 1 已有               还缺
  收到前               q_E、LSE_E                k_A
                                                  │
                       rank 0 发来 K/V[ABCD]，里面就有 k_A
                                                  ↓
  收到后               q_E、LSE_E、k_A           材料齐了
还有一个是上面的这一幅图
按照先后顺序，在下面在上面的在下。将 Softmax 公式贴到下面

助手：我会把 §2.1 的两张图按你最后说的顺序排好：上面先看 rank 1 收到 `k_A` 前后有什么，下面紧接 softmax 分式，标出前向保存的 `LSE_E`。

用户：的，把这里的两个图都写上吧，一个是... • 你说的 RSE，在 Picotron 里叫 LSE（Log-Sum-Exp）。对查询 E 来说，LSE_E 就是
  这一行 softmax 的分母取自然对数。把 E 给 A
  的权重写成分式，就能看到它在哪里：
 
                      exp(E 对 A 的打分)
 
  E 给 A 的权重 = ─────────────────────────────────────────────
  exp(E 对 A 的打分) + … + exp(E 对 E 的打分)
  └──────────── 这整个分母叫 Z_E ────────────┘
 
  前向保存：LSE_E = ln(Z_E)
 
                        rank 1 已有               还缺
 
  收到前               q_E、LSE_E                k_A
  │
  rank 0 发来 K/V[ABCD]，里面就有 k_A
  ↓
  收到后               q_E、LSE_E、k_A           材料齐了
  还有一个是上面的这一幅图
不是，你看一下我刚才给你的这个部分，你觉得放在 2.1 的哪里比较合适。

助手：我会对照 §2.1 现有段落，指出两张图各自适合接在哪一句后面。

助手：我建议把两张图**连续放在 §2.1 后半段**。具体位置是现有的反向推导折叠块之后，紧接「下文把它简写成 `P[E,A]`」这句话。读到这里，你已经知道反向为什么要用这个权重，接下来的问题正好是：**rank 1 怎样把它算回来？** [查看插入位置](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:110)

1. **上面放「收到前／收到后」图。** 用它接主图②的通信箭头。先看到 rank 1 已有 `q_E、LSE_E`，缺的是 `k_A`；再看到 rank 0 发来 ABCD 后，三样就齐了。
2. **下面紧贴 softmax 分式图。** 两图之间只放一句：「收到的 `k_A` 用来重算分子，前向保存的 `LSE_E` 记住了分母。」然后在分式下面标出 `LSE_E = ln(Z_E)`。这样上一张图里的两个来源，刚好对应下一张图的分子和分母。

现有「前向保存了哪五项、第 0 轮怎样收发、第 1 轮怎样换块」那张长图，我建议移到这两张图之后，默认收起，标题用 **「对照源码：rank 1 在哪一轮换成 ABCD？」**。第一次读先看懂为什么需要 `k_A`，想核对 `wait()` 和 `next_k` 时再展开。

用户：好的，那么按照你的方法，首先将 2.1 在推门道中显示出来。

助手：我会在终端打印调整后的完整 §2.1，包括两张新图和后面默认收起的源码对照，再把同一份预览贴在回复里。

助手（终端预览与回复）：下面是 §2.1 的完整终端预览。反向推导默认展开，两张新图直接显示，逐轮源码对照默认收起。

````markdown
### 2.1 rank 1 开始算 ABCD 前，手里已有和还缺哪些张量？

本节放大主图②的第一根箭头。先回到前向。查询 E 能看见 A～E 五个位置，`q_E` 分别和这五个 key 做点积，再除以注意力头维度的平方根 `√d`。对这整行打分做一次 softmax，就得到五个和为 1 的权重。

```text
位置       A        B        C        D        E
打分 S_E = [q_E·k_A, q_E·k_B, q_E·k_C, q_E·k_D, q_E·k_E] / √d

前向   A 对 out_E 的贡献 = softmax(S_E)[A] × v_A
反向   E 对 dV[A] 的贡献 = softmax(S_E)[A] × dout_E
```

<details open>
<summary>为什么反向时，E 对 dV[A] 的贡献等于同一个注意力权重乘以 dout_E？</summary>

只看 `v_A → out_E → loss` 这条路径。假设 E 给 A 的注意力权重是 0.2。固定 Q、K 和其他位置的 V，只改变 `v_A` 的第一个分量：

```text
out_E[0] = 0.2 × v_A[0] + 其他四个位置的贡献

v_A[0] 增加 0.01 → out_E[0] 增加 0.002
因此 ∂out_E[0] / ∂v_A[0] = 0.2
```

后续层已经算好第二段的变化率。假设传回的 `dout_E[0] = ∂loss/∂out_E[0] = 10`，用链式法则把两段接起来：

```text
E 对 dV[A][0] 的贡献 = (∂loss / ∂out_E[0]) × (∂out_E[0] / ∂v_A[0])
                     = 10 × 0.2 = 2
```

同一个权重乘在 `v_A` 的每个分量上，所以合回向量，E 的贡献就是 `softmax(S_E)[A] × dout_E`。其他查询对 A 的贡献在 §2.2 相加。

</details>

`softmax(S_E)[A]` 表示从五个权重里取 A 那一格。下文把它简写成 **`P[E,A]`**。

主图①中，后续层已经把 `dout_E` 传给 rank 1。现在只看反向还缺的那个权重：rank 1 怎样算回 E 给 A 的 `P[E,A]`？

```text
             rank 1 已有           还缺
收到前       q_E、LSE_E            k_A
                                   │
             rank 0 发来 K/V[ABCD]，其中有 k_A
                                   ↓
收到后       q_E、LSE_E、k_A       算权重的材料齐了
```

收到的 `k_A` 和本地的 `q_E` 一起重算分子；前向保存的 `LSE_E` 记录了整行分母的自然对数。

```text
                          exp(E 对 A 的打分)
E 给 A 的权重 = ─────────────────────────────────────────────
                 exp(E 对 A 的打分) + … + exp(E 对 E 的打分)
                 └──────────── 整个分母叫 Z_E ─────────────┘

前向保存   LSE_E = ln(Z_E)
反向重算   s_EA  = (q_E · k_A) / √d
恢复权重   P[E,A] = exp(s_EA) / Z_E = exp(s_EA − LSE_E)
```

沿用上面的 0.2。若五个打分都是 0，分母就是 5。rank 1 重新算出 A 的打分是 0，配上已保存的 `LSE_E = ln(5)`，就得到 `exp(0 − ln(5)) = 1/5`。§2.2 接着把这个权重乘上 `dout_E`。

<details>
<summary>对照源码：rank 1 在哪一轮换成 ABCD？</summary>

```text
沿着 rank 1 读，两张卡分别负责 ABCD 和 EFGH

前向时
  rank 1 的隐藏状态 X[EFGH] → 本层的 Q、K、V 投影 → Q[EFGH]、K[EFGH]、V[EFGH]
  rank 0 的 K/V[ABCD] ─────→ rank 1 前向时用过它，和本地块一起算出 out、LSE
  rank 1 留给反向的五项       Q[EFGH]、K[EFGH]、V[EFGH]、out[EFGH]、LSE[EFGH]

反向时
  后续层沿计算图传回          dout[EFGH] = ∂loss/∂out[EFGH]
  第 0 轮                    rank 1 用本地 K/V[EFGH] 计算，同时收发 K/V
  主图②的第一根箭头           rank 0 的 K/V[ABCD] ──→ rank 1 的 next_k、next_v
  第 0 轮末                  wait() 完成 → k = next_k，v = next_v
  第 1 轮入口                查询仍是 Q[EFGH]，当前 k、v 已经指向 ABCD
```

`kv_comm.send_recv(k)` 和 `send_recv(v)` 分别登记向下一张卡的 `isend` 和从上一张卡的 `irecv`。`commit()` 用 `batch_isend_irecv` 发起这组收发。rank 1 此时可以先算手里的 EFGH；到 `kv_comm.wait()` 等请求完成后，才用收到的 ABCD 替换当前 k、v。[反向入口与换块][cp] · [点对点通信][p2p]

</details>
````

用户：确认一下这边的顺序是否正确，还有什么需要修改的吗？

助手：我会把预览里的阅读顺序和 Picotron 实际的反向执行顺序对照一下，重点看 `k_A` 到达、恢复权重和计算 `dV[A]` 这三步。

助手：**顺序正确。** §2.1 先用前向和反向两行公式说明「为什么要知道 E 给 A 的权重」，再放**收到前／收到后图**，紧接着放 **softmax 分式图**。第一张新图回答「缺什么」，第二张回答「拿到以后怎么算」。最后默认收起逐轮源码图，这个位置也合适。

我建议微调两处文字：

1. **在收发图前补一句，说明为什么要再收一次 ABCD。** 可以直接写：「前向时，rank 1 用过 ABCD。它保存了 E 这一整行的对数分母 `LSE_E`，保留的原始 K/V 块属于 EFGH。因此反向要恢复 E 给 A 的权重，还得再收到 `k_A`。」这样图里的“已有”和“还缺”都有来处。[前向保存的张量](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:48)

2. **把两图之间的“重算分子”写得更精确。** 可以写：「收到 `k_A` 后，rank 1 先用 `q_E · k_A / √d` 重算**打分** `s_EA`。下面分式的分子是 `exp(s_EA)`，分母的自然对数 `LSE_E` 已在前向保存。」这正好接到源码的 `P = exp(S − LSE)`，也把你前面问过的“打分是 0，为什么权重是 20%”解释清楚。[块内反向源码](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:134)

§2.1 读到 **rank 1 恢复出权重 1/5** 就可以收住。§2.2 再拿这个 1/5 乘 `dout_E`，并把 E、F、G、H 对 A 的贡献加起来。

用户：重点需要看一下，关注的是我的理解顺序。

助手：我会按你实际追问的先后，看看哪张图回答了眼前的问题，哪一步用了还没解释的概念。

助手：按你实际提问的顺序，我会保留**收发图在上、softmax 分式在下**。需要改的是两张图的入口：你上一刻还在想「为什么反向也乘 0.2」，下一刻图里就出现了 `LSE_E`。中间少了一个问题：**刚才假设权重是 0.2，真正运行时，rank 1 怎样把这个 0.2 找回来？**

按你的理解顺序，§2.1 适合这样读：

1. **先认出熟悉的前向。** E 对 A～E 的五个 key 打分，整行做 softmax，取 A 那一格乘 `v_A`。先写完整公式，到这里再给那一格起名 `P[E,A]`。
2. **再问为什么反向乘同一个数。** 暂时给定它是 0.2。只动 `v_A`，`out_E` 就按 0.2 的比例变化，所以 E 对 `dV[A]` 的贡献是 `0.2 × dout_E`。这一段沿用现在默认展开的推导。
3. **然后看收发图，只回答“缺什么”。** 图头写成「rank 1 怎样找回刚才的 0.2？」。“收到前”那一格用 **`q_E`、前向记下的分母信息（`LSE_E`）**。这样第一眼就知道它有什么用，也看得见还缺的是 rank 0 的 `k_A`。
4. **最后看分式，让 0.2 真正算出来。** 本地的 `q_E` 和刚收到的 `k_A` 算出打分 0，所以分子是 `exp(0) = 1`。然后指着分母解释 `LSE_E = ln(5)`，表示前向记下的分母是 5。两样合起来，**刚才给定的 0.2，现在由 rank 1 自己算回来了：1/5 = 0.2。**

我认为最值得改的就是这个首尾呼应：**第一次出现 0.2，是为了理解反向为什么这么乘；第二次出现 0.2，是为了理解跨卡以后这个数从哪里来。** 读通这两件事，再展开源码看 `wait()` 和换块，顺序就自然了。

用户：那么给出你觉得最合适的 201 的部分吧。

助手：我会把完整的 §2.1 打印成终端候选稿，沿用同一个 0.2：先解释反向为什么乘它，再看 rank 1 怎样把它算回来。

助手（终端候选稿及回复）：

### 2.1 rank 1 怎样算回前向时 E 给 A 的注意力权重？

先停在章中主图①。后续层已经把 `dout_E` 传回 rank 1。我们只追一条路径：前向时，rank 0 的 `v_A` 参与了 rank 1 的 `out_E`。反向时，E 给 `dV[A]` 贡献多少？

**先看你熟悉的 self-attention。** E 能看见 A～E。把本地查询 `q_E` 和这五个 key 分别做点积，除以头维度的平方根，再对这五个打分一起做 softmax：

```text
打分 S_E = [q_E·k_A, q_E·k_B, q_E·k_C, q_E·k_D, q_E·k_E] / √d

前向   A 对 out_E 的贡献 = softmax(S_E)[A] × v_A
反向   E 对 dV[A] 的贡献 = softmax(S_E)[A] × dout_E
```

`softmax(S_E)[A]` 就是从这五个权重里取 A 那一格，下文简写成 `P[E,A]`。先假设它是 **0.2**，看清反向为什么也乘这个数。

<details open>
<summary>为什么前向乘 0.2，反向也乘 0.2？</summary>

只动 `v_A` 的第一个分量，固定 Q、K 和其他位置的 V。注意力权重仍是 0.2，所以：

```text
out_E[0] = 0.2 × v_A[0] + 其他四个位置的贡献

v_A[0] 增加 0.01  →  out_E[0] 增加 0.002
因此 ∂out_E[0] / ∂v_A[0] = 0.2
```

后续层已经算出了损失对 `out_E[0]` 的梯度。假设传回的 `dout_E[0] = 10`，沿 E 这条路径用链式法则：

```text
E 对 dV[A][0] 的贡献 = (∂loss / ∂out_E[0]) × (∂out_E[0] / ∂v_A[0])
                     =          10         ×          0.2
                     = 2
```

每个分量都乘同一个权重，所以写回整个向量，E 的贡献就是 `0.2 × dout_E`。

</details>

**刚才给定了 0.2。真正运行时，rank 1 怎样找回这个数？** 前向时 ABCD 经过 rank 1，它用过 `k_A`。前向结束时，rank 1 保存了自己的查询、自己的原始 K/V、完整输出，以及每行 softmax 的分母信息。它保存的原始 K/V 属于 EFGH。现在只列恢复 E 对 A 的权重所需的材料：

```text
收到前   rank 1 已有  q_E、前向记下的分母信息（LSE_E）
         rank 1 还缺  k_A
                         ↑
         rank 0 发来 K/V[ABCD]，其中就有 k_A

收到后   rank 1 已有  q_E、k_A、LSE_E
```

**三样材料怎么用？** 看下面这个分式。收到的 `k_A` 和本地的 `q_E` 用来重算 A 的打分，打分取指数得到分子。前向保存的 `LSE_E` 是整行分母的自然对数：

```text
                         exp(E 对 A 的打分)
E 给 A 的权重 = ──────────────────────────────────────────
                exp(E 对 A 的打分) + … + exp(E 对 E 的打分)
                └────────── 这整个分母叫 Z_E ───────────┘

前向保存   LSE_E = ln(Z_E)
反向重算   s_EA  = (q_E · k_A) / √d
恢复权重   P[E,A] = exp(s_EA) / Z_E = exp(s_EA − LSE_E)
```

回到开头的 0.2。假设前向时这五个打分都是 0，每个打分取指数都是 1，所以 rank 1 存下 `LSE_E = ln(5)`。反向收到 `k_A` 后，它重新算出 A 那一格的打分是 0。于是：

```text
P[E,A] = exp(0 − ln(5)) = 1/5 = 0.2
```

到这里，rank 1 已经把开头给定的权重算回来了。§2.2 接着看 E、F、G、H 各自的输出梯度怎样乘上各自的权重，汇到同一个 `dV[A]`。

<details>
<summary>对照源码：rank 1 在哪一轮拿到 k_A？</summary>

```text
前向结束       rank 1 保存 Q[EFGH]、原始 K/V[EFGH]、out[EFGH]、LSE[EFGH]
反向入口       后续层传入 dout[EFGH]

反向第 0 轮    rank 1 发起 K/V 收发，同时用当前的 K/V[EFGH] 算本地贡献
第 0 轮末      kv_comm.wait() → k = next_k，v = next_v
反向第 1 轮    查询仍是 Q[EFGH]，当前 K/V 已换成 ABCD，E 这一行可以取出 k_A
```

`send_recv(k)` 和 `send_recv(v)` 分别登记发送和接收，`commit()` 发起通信。换块后，块内反向用 `P = torch.exp(S - softmax_lse.unsqueeze(-1))` 恢复权重。同一行查询处理哪一块 K/V，都使用前向保存的同一个整行对数分母。[反向入口与块内计算][cp] · [点对点通信][p2p]

</details>

[cp]: /home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py
[p2p]: /home/hongshi/projects/picotron/picotron/context_parallel/cp_communications.py

用户：好的，那么就按照这样子来修改。

助手：我会把刚确认的候选稿写进 Step 010 的 §2.1，同步开头的目录标题，并核对两张图的顺序和折叠状态。

助手：已按确认稿更新 Step 010 的 §2.1，并同步了章首目录。现在先解释反向为什么乘 0.2，再用「收到前／收到后」图说明 rank 1 缺哪个 key，随后用 softmax 分式算回同一个 0.2。反向推导默认展开，逐轮源码对照默认收起。[查看 §2.1](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:75)

用户：exp(E 对 A 的打分)
E 给 A 的权重 = ──────────────────────────────────────────
                exp(E 对 A 的打分) + … + exp(E 对 E 的打分)
                └────────── 这整个分母叫 Z_E ───────────┘

前向保存   LSE_E = ln(Z_E)
反向重算   s_EA  = (q_E · k_A) / √d
恢复权重   P[E,A] = exp(s_EA) / Z_E = exp(s_EA − LSE_E)
但是这里的 similarity 是否也需要变得和 Loin 一样呢？因为 LSE 的 e 的部分是 Loin 的 ZE，主要是这个 SEA 这边好像给出的是一个正常的数吧？那 LSE 它是对于分母的 log sum explanation，那么如果要得到这一个 LSE 的 e，是 e 对于 a 的打分的 exponential，我有点不懂。我总感觉好像最后一边数学的公式的推导，我好像觉得不是特别清楚。你有什么办法能够和我讲一下吗？
重点是这里
恢复权重   P[E,A] = exp(s_EA) / Z_E = exp(s_EA − LSE_E)
也就是说，我知道 E 给 A 的权重是如何计算的。我也知道那边使用的是 log-sum-exp，它是对 E 对过去所有 token 打分之和的 log 形式。如果要还原，应该是给它一个 exponent，但一般情况下，这个值很容易超出对应的数字区间，所以通常取 log。我能够理解这一点。取 log 之后，是否就变成了先取 log，然后外面再套一个 exponent？取 log 之后，就变成了 log 里面有一个除数，也就变成了两个部分相减，然后就把这个化解出来对吧。

我好像读着读着就把这个公式给做出来了。但是一般直接看的话是非常难看出来的。是否在下面给出一个对应的转化的这样一个公式呢？

助手：我会在「恢复权重」下面补上取对数、再取指数的中间步骤，让你看清为什么分子那边直接留下 `s_EA`。

助手：你推出来的方向是对的。**取 `ln` 时，取的是整个 softmax 分式的对数。** 分子已经是 `exp(s_EA)`，所以分子的对数就是原来的打分 `s_EA`。这正是普通打分可以直接减去对数分母的原因。

```text
原来的权重   P[E,A]     = exp(s_EA) / Z_E
两边取 ln    ln(P[E,A]) = ln(exp(s_EA) / Z_E)
商变成差                = ln(exp(s_EA)) − ln(Z_E)
                        = s_EA − LSE_E
两边取 exp   P[E,A]     = exp(s_EA − LSE_E)
```

这里有两个顺序值得记住。**前向算分母**时，每个可见位置的打分先取指数，再求和，最后取对数保存为 `LSE_E`。**反向恢复权重**时，直接算最后一行。代码可以跳过单独构造可能很大的 `exp(s_EA)` 和 `Z_E`。

用之前的例子验算：打分是 0，分子就是 `exp(0) = 1`。对分子取对数得到 `ln(1) = 0`，恰好回到原打分。分母是 5，所以权重的对数是 `0 − ln(5)`，再取指数就回到权重 `1/5`。

这段逐行推导已补在 §2.1 的「恢复权重」公式下方、0.2 的算例之前。[查看公式推导](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:138)

用户：好的，那么这样子的话就拿到了对应的影响的量对吧。
那么看一下下一步这边的 2.2 部分是想讲什么

助手：我先对照 §2.2 的图和那行矩阵乘法，把它和 §2.1 算出的 0.2 接起来。

助手：对。§2.1 拿到的 **0.2 是影响比例**：固定 Q 和 K，`v_A` 的某个分量增加 1，`out_E` 的同一个分量就增加 0.2。要知道 E 这条路径给 `v_A` 带来多少**损失梯度**，还要乘上后续层传回的 `dout_E`。

**§2.2 的新问题是：E、F、G、H 都用过同一个 `v_A`，rank 1 怎样把这四条路径的贡献合起来？** 读图时固定住 A，竖着看：

```text
查询   这个查询给 A 的权重   后续层传回的梯度   对同一个 v_A 的梯度贡献
 E         0.2                [10, 5]          0.2 × [10, 5] = [2, 1]
 F         P[F,A]             dout_F           P[F,A] × dout_F
 G         P[G,A]             dout_G           P[G,A] × dout_G
 H         P[H,A]             dout_H           P[H,A] × dout_H
                                               ↓ 四个向量按分量相加
                                               rank 1 对 dV[A] 的贡献
```

这就是源码里 **`dV = Pᵀ @ dO`** 的意思。前向时，固定查询 E，横着读一行，看 E 用了哪些 V。反向求 `dV[A]` 时，固定值 A，竖着读一列，看哪些查询用过它。转置让 A 的这一列变成一行，一次乘法就把四份贡献加起来了。读到这里，你得到的是 **rank 1 这一份**；它怎样和 rank 0 的贡献汇合，是 §2.4 的问题。[块内反向源码](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:141)

用户：我觉得这样子解释是否会好很多？对，但是下一个问题是否就是说，在计算相同内容的情况下，把这些内容汇总后，如何一次性传回给 A？对吗？

助手：我会把「对 A 的贡献在哪里相加」和「相加后实际发给谁」放在同一条路径上。

助手：对，这就是从 §2.2 自然会问到的 §2.4。你说的“相同”，更准确地说是**梯度都指向同一个 `v_A`**。E、F、G、H 各有自己的注意力权重和输出梯度，所以算出的贡献可以不同，但它们可以逐分量相加。

在当前两张卡的例子里，沿着 A 看，有两次相加：

```text
§2.2  rank 1 本地     E、F、G、H 对 v_A 的贡献相加 → rank 1 的那一份
§2.4  rank 1 跨卡汇总  自己的那一份 + rank 0 已传来的那一份 → 完整 dV[A]
                                                  ↓
                     随 dV[ABCD] 整块发回持有 v_A 的 rank 0
```

所以你说的**“汇总后一次性传回”**，对这次两卡例子的最后一跳成立：E、F、G、H 的贡献已经在本地加好了，A 的梯度放在 `dV[ABCD]` 的 A 那一行，和 B、C、D 三行一起回到 rank 0。整轮通信还包括前一跳，也就是 rank 0 先把自己对 ABCD 的贡献送到 rank 1。[梯度累加与块传输](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:93)

夹在中间的 §2.3 回答一个配套问题：同一次反向还算出了 `dQ` 和 `dK`，哪些留在 rank 1，哪些也要回到 rank 0？

用户：好的，那么按照当前的内容来实现。

助手：我会把 §2.2 改成固定住 `v_A`、逐行看 E～H 的贡献，再让 §2.4 接着这同一行讲清楚第二次相加和整块回传。

助手：已更新 Step 010 的 §2.2 和 §2.4，两节沿着同一个 `v_A` 讲清两次相加。

- **§2.2 看本地相加。** 从 E 的具体贡献 `0.2 × [10, 5] = [2, 1]` 往下读，把 F、G、H 的贡献也加进来，得到 rank 1 对 `dV[A]` 的一份梯度。这四行直接对应源码的 `Pᵀ @ dO`。[查看 §2.2](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:176)
- **§2.4 看跨卡汇总。** rank 1 将自己的 A 行与 rank 0 发来的 A 行相加。最后一跳，完整的 `dV[A]` 随 `dV[ABCD]` 整块回到持有 `v_A` 的 rank 0。[查看 §2.4](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:231)

用户：下面的代码其实我没有看到 Torch 的 Matrix Multiplication Q 和 K 相乘是 Similarity。这我知道了，这里的 P 应该就是对应着上面的计算对应的相似度，DV 应该就是这里的相似度乘以对应的 Dout 的部分。但是不是需要看一下这边到底是怎么结痂在一块的。我的意思是说，怎么就做到了能够在这里把这些都叠在一块，然后再传回给 D VA 或者说 A 的那个 Matrix 对吧？

助手：我会把 `torch.matmul(P.transpose(-2, -1), dO)` 展开成只算 A 这一行的矩阵乘法，再对照源码指出哪一行才开始跨卡发送。

助手：你问的是源码里那个看不见的加号：**四个查询对 A 的贡献，到底在哪一行加起来？就在 `torch.matmul(P.transpose(-2, -1), dO)` 里面。** 矩阵乘法算每个输出格子时，本身就会把对应的乘积求和。[块内反向源码](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:134)

先对准符号：`S` 是 Q 和 K 的相似度打分；`P` 是这些打分经过 softmax 得到的注意力权重。现在只盯住 **A**。原来 P 的 **A 列**从上到下是 E、F、G、H 各自给 A 的权重。转置以后，它成了 **A 行**。

沿用 E 的数字，再给 F、G、H 各放一组示意值。假设每个 `dout` 有两个分量，PyTorch 为 A 做的就是这次乘法：

```text
Pᵀ 的 A 行                           dO 的四行
    E    F    G    H                  分量0  分量1
                                     ┌ 10      5 ┐  E
 [ 0.2  0.1  0.3  0.1 ]       @      │ 20      0 │  F
                                     │  0     10 │  G
                                     └ 10     20 ┘  H

结果的 A 行：
分量0 = 0.2×10 + 0.1×20 + 0.3×0  + 0.1×10 = 5
分量1 = 0.2×5  + 0.1×0  + 0.3×10 + 0.1×20 = 6
```

所以 rank 1 这一份 `dV[A] = [5, 6]`。你之前算出的 E 的贡献 `[2, 1]`，就是上面两行各自的第一项。**为什么结果落在 A？因为左边取的就是 A 行，矩阵乘法的结果自然也写在 A 行。** 同一条 `matmul` 还计算 B、C、D 三行，返回整个 `dV[ABCD]`。

然后才是你说的“传回”。在这个两卡例子的最后一轮，外层代码做两件事：

```python
dv = block_dv_buffer + next_dv   # rank 1 算出的 ABCD 块 + rank 0 先传来的 ABCD 块
next_dv = d_kv_comm.send_recv(dv)
d_kv_comm.commit()               # 发起整块收发，rank 0 接回累计梯度
```

这里第二次相加是 **A 行加 A 行，B 行加 B 行**。最终接收方是持有原始 `V[ABCD]` 的 rank 0。它收到的梯度块中，A 行就是完整的 `dV[A]`，可以接着沿本地 V 投影反向。[跨卡累加与发送](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:93)

用户：所以这里我到底还需要加什么东西吗？不一定要写特别多的代码，但是我需要知道的是：每一个部分都有一个贡献，这个贡献量最后在代码当中到底是怎么去解决的，以及为什么这里就只是算 DV？对吧？那么 DQ 和 DK 这里好像 2.3 解释得很清楚，然后 2.4 应该指的是：如果收集到了各个不同部分的贡献，到底应该如何回传？对吧？然后 2.2 应该给出的是：在一份当中如何回传过去的部分。

助手：我会对照 §2.2 到 §2.4 的分工，看看“每份贡献怎样落到代码里”还缺哪一步说明。

助手：**我建议只在 §2.2 的 `dV = torch.matmul(P.transpose(-2, -1), dO)` 下面补一个小算例。** 现在的图已经写出“每个查询都有贡献”，你还想看清的是：**这四份贡献在代码里怎样变成结果矩阵的 A 行？** [§2.2 的矩阵乘法](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:195)

沿用刚才的示意数字，在代码下面放这三行就够了：

```text
来自哪个查询          E          F          G          H
对 v_A 的贡献       [2, 1]     [2, 0]     [0, 3]     [1, 2]
rank 1 的 dV[A]  =  [2+2+0+1,  1+0+3+2]  =  [5, 6]
```

然后点明代码里的加号在哪里：**转置把 E、F、G、H 给 A 的四个权重排成 A 行；`matmul` 用这行依次乘四个 `dout`，按分量求和。** 因此输出矩阵的 A 行就是 `[5, 6]`。这个数已经包含 rank 1 的四个查询，还要在 §2.4 加上 rank 0 的那一份。

你对三个小节的分工理解得对。把“回传”说得更具体，区别就清楚了：

- **§2.2 是本地反向计算。** 固定同一个 `v_A`，沿 `out = P @ V` 往回算，得到 rank 1 对它的梯度贡献。所以这一节先讲 `dV`。
- **§2.3 是同一次反向的另一条路径。** Q、K 会改变打分和注意力权重，沿这条路径得到 `dQ`、`dK`。源码的一次调用会返回三者。
- **§2.4 是跨卡回传。** rank 1 收到 rank 0 对 ABCD 已算出的贡献，逐行相加，再把累计的梯度块发回 rank 0。这里才出现你说的“传回给持有 A 的那张卡”。

因此，§2.2 最贴切的问题是 **“一张卡上的四份贡献怎样算成一行？”** §2.4 接着问 **“两张卡各算出一份后，这一行怎样汇总并回到原卡？”**

用户：好的，那么请在原文中按照这里terminal显示的部分进行相应修改。

助手：我会把终端里的三行算例放到 §2.2 的 `torch.matmul` 代码块下面，再用一句话说明 `[5, 6]` 为什么落在结果矩阵的 A 行。

助手：已把终端中的三行算例写入 §2.2，紧接 `torch.matmul` 代码块。现在可以直接看到 E、F、G、H 对同一个 `v_A` 的四份贡献怎样按分量相加，得到 rank 1 的 A 行 `[5, 6]`。这行在 §2.4 再与 rank 0 的贡献汇总。[查看 §2.2 算例](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:198)

用户：好的，我大概理解了。也就是说，首先 2.1 的部分告诉了我们这里每一步到底应该怎么往回加回去。一般来说，PyTorch 是管这一层的，但现在因为这个 Rean Attention 是自己的一个算子，所以说只能自己去写。之后 ABCD 都到了 Rank 1，应该如何对 DA 进行修复？也就是说，如果同一个部分、同一个也就是这里的 P 对吧？对吧？都 Rank 1 里面的 EFGH 都有对这里的 A 都使用这里的 A，那么都要计算相应的影响了，之后都需要把对应的这个影响返还给 A。然后并且最好是合在一块。然后 DQ 和 DK，DQ 的话不呃是在留在 Rank 1 当中累加，然后的话 DK 的话和呃对 ABCD 的贡献要返还回去。然后按照道理来说，最后的情况下面还是会有一个全部都这边在更新的时候，因为更新的都是最后 T 度全都回到对应的 Matrix 了的情况。如果带 Rank 1 的话另说对吧，那那然后在这样的一个情况下面需要更新回去。这里对应的一系列的内容是我的理解。

这样就能完成对整个 Attention 层的三个 Matrix 参数的更新，T2 都累积到了。
同意吗？

助手：我会核对两个交接点：Ring Attention 返回的梯度属于哪些张量，以及这些梯度怎样继续走到三个投影权重和优化器。

助手：**同意你对 §2.1～§2.4 的主线理解。最后一句要往后挪一步：Ring Attention 反向结束时，归位的是 `Q、K、V` 三个输入张量的梯度；三个投影权重的更新还在后面。**

你对 A 的理解是对的。E、F、G、H 用过**同一个 `v_A`**，各自给它的权重分别是 `P[E,A]`、`P[F,A]`、`P[G,A]`、`P[H,A]`。§2.1 讲怎样恢复其中一个权重；§2.2 把四份贡献加成 rank 1 的一行。§2.3 里，查询 E～H 属于 rank 1，所以对应的 `dQ` 留在 rank 1 累加。§2.4 里，A～D 的 K/V 原本属于 rank 0，所以累计的 `dK[ABCD]`、`dV[ABCD]` 回到 rank 0。换成 E～H 的 K/V，归属卡就是 rank 1，同一条规则成立。[Ring Attention 的反向返回值](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:110)

**为什么这时还没更新权重？** 只跟住你熟悉的 V，把前向多往前看一步：

```text
前向    本地输入 X ── v_proj.weight ──→ V ── Ring Attention ──→ out

反向    ① Picotron 的自定义 backward     从 dout 算回 dV，送回 V 的归属卡
        ② PyTorch 的线性层 backward      用本地 X 和 dV 算出 v_proj.weight.grad
        ③ 优化器 optimizer.step()        用参数梯度更新 v_proj.weight
```

这个区别可以用一句话记住：**`v_A` 是位置 A 算出来的向量，`v_proj.weight` 是所有位置共用的参数矩阵。** A 的梯度回家，说明可以继续算权重梯度了。Q、K 两条路径也一样。整个 attention 模块另外还有一个输出投影 `out_proj.weight`。[三个输入投影](/home/hongshi/projects/picotron/picotron/model.py:124) · [输出投影](/home/hongshi/projects/picotron/picotron/model.py:161)

这里还有一个与你最后推断直接相关的源码细节：本章用的是 **CP=2、DP=1**。两个 rank 都持有投影权重副本，各自从本地 token 算出一份参数梯度。要让副本一致更新，还需要汇总这些**参数梯度**。当前 Picotron 的训练入口只在 `dp_world_size > 1` 时挂载负责同步的 `DataParallelBucket`；纯 CP 配置下，这条路径只平均了 loss，随后各卡调用 `optimizer.step()`。因此，**本章可以确认 Ring Attention 的输入梯度已经归位，但不能据此说两个 rank 已用全序列的参数梯度一致更新了权重。** [同步器的挂载条件](/home/hongshi/projects/picotron/train.py:192) · [优化器更新位置](/home/hongshi/projects/picotron/train.py:233)

用户：那你觉得这个部分需要写在这个 step 当中吗？

助手：我会对照这个 Step 的开头和 §2.4 的结尾，看看这段最适合放在哪里、讲到哪一步。

助手：**值得写，放在 §2.4 最后一段，作为本章的收尾就够了。** 现在正文停在「autograd 可以接着沿 rank 0 的本地 K/V 投影反向」。你读到这里自然会问：**回来的 `dV[A]`，和优化器要用的 `v_proj.weight.grad` 到底是什么关系？** 我建议就在这句话下面放一张三行图。

**章末 · 梯度回到原卡以后，谁接着算？**

```text
① Ring Attention 反向   rank 0 接回 dV[ABCD]，其中 A 行是损失对 v_A 的梯度
② 本地 V 投影反向       PyTorch 用 X[ABCD] 和 dV[ABCD]，算出 rank 0 对 v_proj.weight.grad 的贡献
③ 训练循环更新参数      optimizer.step() 使用参数的 .grad，更新本地 v_proj.weight
```

图下只强调一句：**§2.4 完成的是①。②把每个位置的表示梯度变成共享权重的梯度，③才改变权重的数值。** 这样既回答了你最后的疑问，也接回 Step 003 已经读过的优化器更新。

至于“两张卡更新后的权重是否一致”，我建议放在图下一个**默认收起的源码注记**里。本章的 `CP=2、DP=1` 配置会走 Ring Attention，但当前训练入口只在 `dp_world_size > 1` 时挂载梯度桶。环上传回 `dV[ABCD]` 和副本间同步 `v_proj.weight.grad` 是两个不同步骤；平均 loss 也不会替代参数梯度同步。这个实现细节放在收起的注记里，第一次阅读就能顺着 A 走到章末，回查源码时也有准确的边界。[梯度桶的挂载条件](/home/hongshi/projects/picotron/train.py:192) · [优化器更新位置](/home/hongshi/projects/picotron/train.py:233)

用户：好的那么写在这边吧

助手：我会把三行交接图加在 §2.4 末尾，并把 `CP=2、DP=1` 下的参数梯度同步情况放进图下默认收起的源码注记。

助手：已把三行图加在 §2.4 末尾，沿着 `dV[A]` 说明 Ring Attention 回传表示梯度、PyTorch 计算投影权重梯度、优化器更新本地参数这三步。图下默认收起的源码注记说明了为什么在 `CP=2、DP=1` 时，两张卡的投影权重仍可能更新为不同的值。[查看章末图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md:274)

用户：好的，那么目前是否已经把 context parallel 的 backward 讲完了？讲完了。

助手：我会对照 Step 010 的阅读范围，把你这次确认记录在对应的 flow 里。

助手：是的，**Picotron Step 010 的 Context Parallel Backward 已经讲完了**。从后续层传回的 `dout` 开始，到 `dQ` 在查询所在的 rank 累积、`dK/dV` 汇总后回到原始 K/V 所在的 rank，再交给 PyTorch 沿本地投影继续反向，已经走到了本步约定的终点。

Step 009 的前向和 Step 010 的反向现在可以连起来复习了。已把这次确认记入本步 flow，并更新了[Picotron 阅读进度](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/README.md:46)。

用户：那当前的 context parallel 还有什么时候我们需要理解？

助手：我会对照 Picotron 的 CP 阅读范围和训练入口，用 repo-reading-order 判断哪些问题还值得接着看，以及什么场景才需要展开。

助手：**就你当前的目标，Picotron 的基础 Context Parallel 已经可以收尾。** Step 009 讲清了为什么 E 需要远端的 K/V 才能完成前向，Step 010 讲清了反向时 E 对 A 的梯度贡献怎样回到 A 所在的卡。以后有两个具体场景值得回来再看：

1. **要验证一次完整训练更新时，看共享参数梯度。** 这正好接你最后的问题。rank 0 收齐了 `dV[ABCD]`，rank 1 收齐了 `dV[EFGH]`，但两张卡持有同一份 `v_proj.weight` 的副本，各自只算出一份参数梯度。章末已经从源码查到，当前版本在 `CP=2、DP=1` 时不会挂载梯度桶。若以后要验证训练正确性，最直接的检查是用**同一份初始权重、同一条 A～H 样本**跑单卡和双卡各一步，对比更新后的 `v_proj.weight`。这是尚未做的运行验证。[训练入口](/home/hongshi/projects/picotron/train.py:192)
2. **要决定长上下文训练用几张卡时，看显存和通信。** 两卡例子回答了“算得对不对”。换成四卡还想知道“值不值得”，就要看每卡少存了多少激活、每轮要传多少 K/V，以及本地计算能盖住多少传输时间。这时再看性能测量最有意义。

**按你原来的五维并行阅读路线，我建议下一主题进入 Expert Parallel。** 可以沿用同一个 token E：在 CP 里，E 留在 rank 1，等别处的 K/V 过来；进入 EP 后，新的问题是 **router 给 E 选了哪个 expert，E 的隐藏向量怎样送过去，算完又怎样回到原位置？** [专家并行专题入口](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/05-expert-parallel/README.md)
