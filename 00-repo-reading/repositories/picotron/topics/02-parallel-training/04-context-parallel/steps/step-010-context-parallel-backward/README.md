# Step 010 · Context Parallel Backward（上下文并行反向）

Step 009 的 rank 1 用过 rank 0 的 `v_A`，算出的 `out_E` 留在 rank 1。现在后续层把梯度传给 `out_E`。**rank 1 怎样算出 E 对 `v_A` 的梯度贡献，rank 0 又怎样把它接回来？**

沿用 Picotron 主仓 `59714b1b`、CP=2、TP=DP=PP=1 的例子。图中只放大一条样本的一个注意力头；源码一次处理整个本地查询块。[上一步 · CP 前向](../step-009-context-parallel-forward/README.md) · [本步范围](01-scope.md)

**章中阅读目录**

```text
2.1 rank 1 怎样算回前向时 E 给 A 的注意力权重？
2.2 ABCD 到了，rank 1 怎样算出对 dV[A] 的贡献？
2.3 同一次调用还返回 dQ、dK，它们各属于谁？
2.4 两份 ABCD 梯度怎样相加，再回到 rank 0？
```

---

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

沿右列从下往上看：E 的预测已经和目标 F 算出了 loss。前向时，rank 1 的 E 用过 rank 0 的 K/V[ABCD]。**反向时，E 对这块 K/V 的梯度贡献怎样回到 rank 0？**

---

## 2. 章中 · 跟住 K/V[ABCD] 的梯度

先看主图①右侧的 E 列。这条样本在 E 后面出现 F，目标分布给 F 的权重为 1，其余为 0。设 `p_E = softmax(logits_E)`，这一位置的交叉熵就是 `loss_E = −ln p_E[F]`。沿 E～H 四列各取一次真实目标的损失，再取平均。图中取一条样本、一个微批，并设梯度累积步数为 1。[训练入口的交叉熵与反向](../../../../../../../../../picotron/train.py)

反向走回本层时，`dout_E` 汇集了所有经过 `out_E` 的损失贡献。例如，若后面还有一层因果 attention，位置 F 可以用到 E 的表示，`loss_F` 也可能对 `dout_E` 有贡献。

```text
Step 010 · 章中主图：前向用过 rank 0 的 ABCD，反向怎样把它的梯度还回来？

                         rank 0 (A..D)                      rank 1 (E..H)
                         -------------                      -----------------------------------------
① 从每个位置的预测走回本层 attention（放大右列）
   query position        A..D                               E          F          G          H
   attention out         out[ABCD]                          out_E      out_F      out_G      out_H
   logits                logits[ABCD]                       logits_E   logits_F   logits_G   logits_H
   target token          B..E                               F          G          H          I
   cross-entropy         loss_A .. loss_D                   loss_E     loss_F     loss_G     loss_H
   mean loss             mean(loss_A .. loss_D)             (loss_E + loss_F + loss_G + loss_H) / 4
   loss.backward()       |                                  |
   dout                  dout[ABCD]                         dout_E     dout_F     dout_G     dout_H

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

读到③，先停在“算出自己的贡献”。§2.1 跟住到达 rank 1 的 ABCD；§2.2 和 §2.3 打开一次 `ring_attention_backward`；§2.4 带着它的三个返回值回到外层循环。

---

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

**为什么普通打分 `s_EA` 能直接减去对数分母？** 从分式出发，对整个权重取自然对数。分子已经是 `exp(s_EA)`，所以对分子取对数恰好得到原来的打分：

```text
原来的分式   P[E,A]     = exp(s_EA) / Z_E
两边取 ln    ln(P[E,A]) = ln(exp(s_EA) / Z_E)
商变成差                = ln(exp(s_EA)) − ln(Z_E)
                        = s_EA − LSE_E
两边取 exp   P[E,A]     = exp(s_EA − LSE_E)
```

这里 `Z_E = Σ exp(s_Et)`，求和覆盖 E 能看见的 A～E。前向保存的是这个和的自然对数 `LSE_E`。上面的取对数是为了推导等式；反向代码直接用最后一行，先相减，再取指数。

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

---

### 2.2 ABCD 到了，rank 1 怎样算出对 dV[A] 的贡献？

§2.1 已经算回了 E 给 A 的权重 `P[E,A] = 0.2`。现在固定住同一个 `v_A`，沿 A 这一列往下看。rank 1 上的 E、F、G、H 都用过它，每个查询给 A 的权重可以不同，后续层传回的输出梯度也各有一行。

```text
查询    给 A 的权重     输出梯度       对同一个 v_A 的梯度贡献
 E      0.2             [10, 5]        0.2 × [10, 5] = [2, 1]
 F      P[F,A]          dout_F         P[F,A] × dout_F
 G      P[G,A]          dout_G         P[G,A] × dout_G
 H      P[H,A]          dout_H         P[H,A] × dout_H
                                       ↓ 四个向量按分量相加
                                       rank 1 对 dV[A] 的贡献
```

这次相加就在 rank 1 本地完成。对应到源码，`dO` 是本轮传入的 `dout[EFGH]`。前两行恢复权重，第三行把上图的四份贡献加起来：

```python
S = torch.matmul(Q, K.transpose(-2, -1)) * sm_scale
P = torch.exp(S - softmax_lse.unsqueeze(-1))
dV = torch.matmul(P.transpose(-2, -1), dO)
```

沿用 E 的 `[2, 1]`，再给 F、G、H 各取一组示意值。只展开这次矩阵乘法的结果中 A 那一行：

```text
来自哪个查询          E          F          G          H
对 v_A 的贡献       [2, 1]     [2, 0]     [0, 3]     [1, 2]
rank 1 的 dV[A]  =  [2+2+0+1,  1+0+3+2]  =  [5, 6]
```

前向固定查询 E，横着读 P 的一行，看 E 用了哪些 V。反向固定 `v_A`，竖着读 P 的 A 列。转置把这一列的四个权重排成 A 行，`matmul` 用它们分别乘上对应的 `dout_E` 到 `dout_H`，按分量求和，于是结果矩阵的 A 行就是 `[5, 6]`。B、C、D 三行同理，一次矩阵乘法便得到 rank 1 对整个 `dV[ABCD]` 的贡献。[块内反向][cp]

这一块怎样回到持有 `v_A` 的 rank 0？§2.3 先看同一次调用还算出了哪些梯度，各属于谁；§2.4 再跟着 ABCD 看两张卡怎样汇总、回传。

---

### 2.3 同一次调用还返回 dQ、dK，它们各属于谁？

改变 V 会改变加权和；改变 Q 或 K 则会先改变打分 S。源码用 `dP = dO @ Vᵀ` 计算损失对权重 P 的梯度，再用完整 out 和 dO 求出本块的打分梯度 dS。沿前向打分 `S = scale × QKᵀ` 反推，两份梯度的归属就清楚了：

```text
dS 的行 = 查询 EFGH，列 = 键 ABCD
   ├─ dQ = scale × dS @ K     → 对查询 EFGH 的贡献 → 留在 rank 1 累加
   └─ dK = scale × dSᵀ @ Q    → 对键 ABCD 的贡献  → 和 §2.2 的 dV 一起沿环传递
```

<details>
<summary>为什么这里还要用前向保存的完整 out？</summary>

对查询 E，整行 softmax 的反向需要一个公共项：所有可见位置的 `P[E,j] × dP[E,j]` 之和。因为 `dP[E,j] = dout_E · v_j`，这个和等于 `dout_E · out_E`。即使手里只有 ABCD，也能从保存的完整 out 算出它：

```python
dP = torch.matmul(dO, V.transpose(-2, -1))
D = torch.sum(dO * O, dim=-1, keepdim=True)
dS = P * (dP - D)
```

块内反向最后返回 `dQ, dK, dV`；外层循环接到的是这一轮各自的贡献。[打分梯度与返回值][cp]

</details>

---

### 2.4 两份 ABCD 梯度怎样相加，再回到 rank 0？

沿 §2.2 的 A 那一行继续看。在本章的两卡例子里，rank 0 先把自己的 ABCD 梯度块发给 rank 1。rank 1 已经把 E～H 对 `v_A` 的贡献加成一行，现在做第二次相加：

```text
收到的 A 行   A～D 的查询对 v_A 的贡献    next_dv 的 A 行
本地的 A 行   E～H 的查询对 v_A 的贡献    block_dv_buffer 的 A 行
              ↓ 两行按分量相加
累计的 A 行   全部八个查询对 v_A 的贡献   dv 的 A 行
```

“汇总后一次性传回”说的是**最后一跳**。A 的累计梯度占 `dV[ABCD]` 的一行，和 B、C、D 三行一起发回 rank 0。看整轮通信，还要算上 rank 0 先送出已有贡献的那一跳。

回到章中主图的两次发送。`kv_comm` 运原始 K/V；`d_kv_comm` 运它们已经累积的梯度。下面只追 ABCD，记 `g₀`、`g₁` 为两组查询分别对 **同一块 ABCD** 算出的 (dK, dV)。

```text
轮次 / 调用               rank 0                          rank 1                      | 载荷
0 · kv_comm               K,V[ABCD] ------------------->  next_k,next_v               | 原始块
0 · d_kv_comm             g₀ -------------------------->  next_dk,next_dv             | rank 0 已算的贡献
1 · 块内计算                                              ring_attention_backward     | 得到 g₁
1 · 等梯度收发完成                                         g₀ + g₁                     | A 对 A，B 对 B……
1 · d_kv_comm             next_dk,next_dv <-------------  g₀ + g₁                     | 发回累计梯度
```

rank 1 把 §2.3 的本地查询梯度加到 `dq`，然后按源码顺序等待旧的 ABCD 梯度到达，再逐位置相加：

```python
dq += block_dq_buffer
d_kv_comm.wait()
dk = block_dk_buffer + next_dk
dv = block_dv_buffer + next_dv
```

每轮末尾，`d_kv_comm.send_recv(dk)`、`send_recv(dv)` 登记收发，`commit()` 发起传输。最后一轮结束后还有一次 `d_kv_comm.wait()`。这时 rank 0 返回的 `next_dk, next_dv` 已对应原始 ABCD，其中 A 的那一行包含 §2.2 算出的 E 的贡献。autograd 可以接着沿 rank 0 的本地 K/V 投影反向。[累加、最后一次等待与返回][cp]

**章末 · 梯度回到原卡以后，谁接着算？**

```text
① Ring Attention 反向   rank 0 接回 dV[ABCD]，其中 A 行是损失对 v_A 的梯度
② 本地 V 投影反向       PyTorch 用 X[ABCD] 和 dV[ABCD] 算出 rank 0 对 v_proj.weight.grad 的贡献
③ 训练循环更新参数      optimizer.step() 使用参数的 .grad 更新本地 v_proj.weight
```

§2.4 把梯度送到了①。`v_A` 是位置 A 的值向量，`v_proj.weight` 是各位置共用的投影矩阵。②把表示梯度继续传到这个矩阵，③才改变矩阵里的参数。[本地 V 投影][model] · [训练循环][train]

<details>
<summary>源码注记：CP=2、DP=1 时，两张卡怎样更新投影权重？</summary>

rank 0 从 A～D 的输入和表示梯度算出一份参数梯度，rank 1 从 E～H 算出另一份。要让两个权重副本使用全序列的梯度，还需要跨卡汇总这两份 `v_proj.weight.grad`。

本章所读版本的训练入口在 `dp_world_size > 1` 时才挂载 `DataParallelBucket`，由梯度桶在 `cp_dp_group` 内同步参数梯度。本例的 DP 大小为 1，训练循环在反向结束后平均的是 loss 标量，随后各卡用本地参数梯度执行 `optimizer.step()`。因此，即使 `dV[ABCD]` 已完整回到 rank 0，两张卡上的投影权重仍可能更新为不同的值。[梯度桶与进程组][bucket] · [挂载条件与优化器更新][train]

</details>

[model]: ../../../../../../../../../picotron/picotron/model.py
[train]: ../../../../../../../../../picotron/train.py
[bucket]: ../../../../../../../../../picotron/picotron/data_parallel/data_parallel.py
[cp]: ../../../../../../../../../picotron/picotron/context_parallel/context_parallel.py
[p2p]: ../../../../../../../../../picotron/picotron/context_parallel/cp_communications.py
