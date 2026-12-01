# Step 009 · Context Parallel Forward（上下文并行前向）

Step 008 把模型层分给不同 GPU。这次两张卡处理同一层、同一条序列。**E 的输出归 rank 1，它怎样用到 rank 0 上的 A～D？**

本章读 Picotron 主仓 `59714b1b` 的训练前向，只画一条样本、一个注意力头。主例用 CP=2，TP=DP=PP=1。§2.1 临时扩成四卡来观察转发。[上一章 · 1F1B](../../../03-pipeline-parallel/steps/step-008-pipeline-parallel-1f1b/README.md) · [Picotron 阅读路线](../../../../../README.md)

**本章阅读目录**

```text
上下文并行
├─ §1  章首 · 同一条样本，两个 rank 各拿到什么？
├─ §2  章中 · 跟住 rank 1 上的 E
│  ├─ 主图  谁负责输出这一行？这一行需要看哪些列？
│  ├─ 2.1   K/V 怎样沿环到达？
│  ├─ 2.2   收到一块以后，E 能用哪些位置？
│  └─ 2.3   两个块内输出，怎样合成 out_E？
└─ §3  章末 · 从样本切片回到 E 的预测
   ├─ 前向终点  E 的 logits 与目标 F 计算交叉熵
   ├─ 下一问    E 对 A～D 的 K/V 梯度怎样从 rank 1 回到 rank 0？
   └─ 待验证    CP=2、DP=1 时的参数更新是否与单卡等价？
```

---

## 1. 章首 · 同一条样本，两个 rank 各拿到什么？

沿用 Step 003 的样本 `A B C D E F G H I`。它提供八个预测位置。两个 CP rank 的 `dp_rank` 相同，sampler 选中同一条样本。`collate_batch` 按 `cp_rank` 切序列，每个进程取四个位置。[进程组](../../../../../../../../../picotron/picotron/process_group_manager.py) · [样本选择与切片](../../../../../../../../../picotron/picotron/data.py)

```text
                 完整样本              CP rank 0      CP rank 1
input_ids        A B C D | E F G H     A B C D        E F G H
target_ids       B C D E | F G H I     B C D E        F G H I
position_ids     0 1 2 3 | 4 5 6 7     0 1 2 3        4 5 6 7
```

rank 1 已经拿到 E 的预测目标 F。计算 E 的注意力输出时，它还需要 rank 0 上 A～D 的信息。

<details>
<summary>collate_batch 的切片代码</summary>

```python
start_idx = pgm.process_group_manager.cp_rank * self.seq_length_per_gpu
end_idx = start_idx + self.seq_length_per_gpu
input_ids = batch_input_ids[:, start_idx:end_idx].contiguous()
target_ids = batch_input_ids[:, start_idx+1:end_idx+1].contiguous()
```

</details>

---

## 2. 章中 · 跟住 rank 1 上的 E

**主图 · 谁负责输出这一行？这一行需要看哪些列？**

横线划分输出行的归属，竖线划分 K/V 最初所在的位置。I 是 H 的预测目标，本次前向的输入位置为 A～H。

```text
                      K/V 最初在 rank 0   K/V 最初在 rank 1
                       A   B   C   D   │   E   F   G   H
                 ┌─────────────────────┼─────────────────
            Q_A  │     ●   ·   ·   ·   │   ·   ·   ·   ·
rank 0      Q_B  │     ●   ●   ·   ·   │   ·   ·   ·   ·
负责的行    Q_C  │     ●   ●   ●   ·   │   ·   ·   ·   ·
            Q_D  │     ●   ●   ●   ●   │   ·   ·   ·   ·
                 ├─────────────────────┼─────────────────
            Q_E  │     ●   ●   ●   ●   │   ●   ·   ·   ·   ← 跟住这一行
rank 1      Q_F  │     ●   ●   ●   ●   │   ●   ●   ·   ·
负责的行    Q_G  │     ●   ●   ●   ●   │   ●   ●   ●   ·
            Q_H  │     ●   ●   ●   ●   │   ●   ●   ●   ●

● 参与这行注意力计算      · 被因果掩码排除
```

**横读 $Q_E$ 这一行。** 单个注意力头的因果 Self-Attention 写作

$$
O=\operatorname{softmax}_{\mathrm{row}}\!\left(\operatorname{mask}_{\mathrm{causal}}\!\left(\frac{QK^\top}{\sqrt{d_{\mathrm{head}}}}\right)\right)V
$$

$d_{\mathrm{head}}$ 是每个头的查询向量维度。$\operatorname{mask}_{\mathrm{causal}}$ 保留图中下三角（含主对角线）● 处的打分，把 · 处的打分设为负无穷，再由 softmax 逐行归一化。令 $s_{Ej}=q_E^\top k_j/\sqrt{d_{\mathrm{head}}}$，E 的五个亮格给出一个输出向量：

$$
o_E=
\frac{
\overbrace{\sum_{j\in\{A,B,C,D\}}e^{s_{Ej}}v_j}^{\text{rank 0 的 KV}}
+
\overbrace{e^{s_{EE}}v_E}^{\text{rank 1 的 KV}}
}{
\sum_{j\in\{A,B,C,D\}}e^{s_{Ej}}+e^{s_{EE}}
}
$$

rank 1 从本地的 `x_E` 得到 E 的 Q/K/V。右边一个亮格已经能算，左边四个亮格还需要 rank 0 的 K/V。五项共用 E 这一行的分母。[模型前向](../../../../../../../../../picotron/picotron/model.py)

### 2.1 K/V 怎样沿环到达？

为了看清转发，把输入延长到 A～P，每卡仍负责四个位置。R0、R1、R2、R3 分别表示四个 CP rank。每张卡先从本层输入生成自己的 Q/K/V，Q 留在表头，K/V 沿 `R0 → R1 → R2 → R3 → R0` 移动。图中的 ABCD 表示 A～D 的 K 块和 V 块。

```text
轮次 / 动作       R0                R1                R2                R3
固定的查询        Q[A..D]           Q[E..H]           Q[I..L]           Q[M..P]
──────────────────────────────────────────────────────────────────────────────
0  ① 发起收发     ABCD → R1         EFGH → R2         IJKL → R3         MNOP → R0
   ② 算当前块     ✓ ABCD            ✓ EFGH            ✓ IJKL            ✓ MNOP
   ③ 等完换块     MNOP              ABCD              EFGH              IJKL

1  ① 发起收发     MNOP → R1         ABCD → R2         EFGH → R3         IJKL → R0
   ② 算当前块     × MNOP            ✓ ABCD            ✓ EFGH            ✓ IJKL
   ③ 等完换块     IJKL              MNOP              ABCD              EFGH

2  ① 发起收发     IJKL → R1         MNOP → R2         ABCD → R3         EFGH → R0
   ② 算当前块     × IJKL            × MNOP            ✓ ABCD            ✓ EFGH
   ③ 等完换块     EFGH              IJKL              MNOP              ABCD

3  ② 算当前块     × EFGH            × IJKL            × MNOP            ✓ ABCD
   返回本地输出   out[A..D]         out[E..H]         out[I..L]         out[M..P]

✓ 用当前块计算并合并结果。第 0 轮同时应用块内因果掩码。× 跳过当前未来块的计算。
```

**看第 1 轮的 R1。** 它一边用收到的 ABCD 给 E～H 算注意力，一边把同一块发给 R2。

<details>
<summary>对照 RingAttentionFunc.forward 的收发、计算与换块</summary>

```python
for step in range(comm.world_size):
    if step + 1 != comm.world_size:
        next_k = comm.send_recv(k)       # ① 登记当前块的发送和下一块的接收
        next_v = comm.send_recv(v)
        comm.commit()                    # 一起发起收发

    if not is_causal or step <= comm.rank:
        block_out, block_lse = ring_attention_forward(
            q, k, v, sm_scale, is_causal and step == 0
        )                                # ② 用当前块计算
        out, lse = update_out_and_lse(out, lse, block_out, block_lse)

    if step + 1 != comm.world_size:
        comm.wait()                      # ③ 收发完成，才换到下一块
        k = next_k
        v = next_v
```

**放大 rank 1 的第 0 轮。**

```text
rank 1 · 第 0 轮        当前块 k,v = EFGH       下一块 next_k,next_v 将接收 ABCD

send_recv(k/v)          登记发送 EFGH 和接收 ABCD
       │
    commit()            发起收发
       ├── 通信 ──→ EFGH 发给 rank 2；从 rank 0 接收 ABCD → 写入 next_k,next_v
       │
       └── 计算 ──→ ring_attention_forward(q, k, v)          ← 读当前块 EFGH
                     q_E 与 K 打分 → 掩住 FGH → softmax → 加权 V
                                   ↓
                     block_out_E（向量），block_lse_E（对数分母）
                                   ↓
                     update_out_and_lse(...) → 保存本轮的 out_E、lse_E

     wait()             等收发完成
       ↓
k,v = next_k,next_v     ABCD 成为当前块；下一轮仍用 q_E 打分
```

**接着看第 1 轮。** rank 1 已经收到 ABCD。固定查询 E，用这一块的 K/V 代入原来的 attention 公式，就得到 `ring_attention_forward` 的两个返回值：

```text
s = q_E K_ABCDᵀ / √d_head              E 对 A、B、C、D 的四个打分

block_out = softmax(s) @ V_ABCD         一个向量，当前块的 attention 输出
block_lse = ln(Σ exp(s_j))              一个数，当前块的 softmax 分母取自然对数
                j ∈ {A,B,C,D}

把 block_out 里的 softmax 展开一次，就能看到两行用的是同一个分母：

            exp(s_A)v_A + exp(s_B)v_B + exp(s_C)v_C + exp(s_D)v_D
block_out = ───────────────────────────────────────────────────────
               exp(s_A) + exp(s_B) + exp(s_C) + exp(s_D)
               └─────────── 这个分母就是 Z_B ───────────┘

block_lse = ln(Z_B)
```

`block_out` 和 `block_lse` 描述刚算完的这一块；`update_out_and_lse` 返回的 `out` 和 `lse` 描述截至本轮已算过的所有可见位置。第 0 轮只有 E，两对值相同。第 1 轮的 `block_out、block_lse` 只描述 ABCD，更新后的 `out、lse` 已经覆盖 A～E。

四卡走四轮，每块传三次。[环上邻居](../../../../../../../../../picotron/picotron/process_group_manager.py) · [点对点收发](../../../../../../../../../picotron/picotron/context_parallel/cp_communications.py)

第 1 轮的 R0 仍转发 MNOP，却因 M～P 都在未来而跳过计算。这里传的是同一次前向刚算出的 K/V，逐 token 推理的 KV cache 则留给后续生成步复用。[环形前向](../../../../../../../../../picotron/picotron/context_parallel/context_parallel.py)

</details>

### 2.2 收到一块以后，E 能用哪些位置？

回到章首的**两张卡、八个输入位置**。对照主图的 Q_E 行，先看竖线右边，再看左边。

```text
轮次     rank 0 · 放大 D                  rank 1 · 放大 E
0        本地 ABCD → D 可用 A B C D        本地 EFGH → E 只可用 E
1        收到 EFGH → 整块跳过              收到 ABCD → E 可用 A B C D
```

本地块里只有 E 可见，所以 `V_E` 占块内输出的 100%。**等 A～D 加入后，E 在整行里占多少？**

### 2.3 两个块内输出，怎样合成 out_E？

**① 从 E 在单卡上的 self-attention 开始。** E 能看 A～E。用 `s_A` 表示 E 对 A 的打分，把 `exp(s_A)` 简写为 `e_A`，其余位置同理。`V_ABCDE` 的五行依次是这五个位置的值向量。

```text
out_E = softmax([s_A, s_B, s_C, s_D, s_E]) @ V_ABCDE

        e_A v_A + e_B v_B + e_C v_C + e_D v_D + e_E v_E
      = ─────────────────────────────────────────────────
                    e_A + e_B + e_C + e_D + e_E
```

**② 按 rank 1 看到的两块给原式分组。** 第 0 轮只有 E 可见，第 1 轮收到 ABCD。对每一块，把它贡献的分子记为 N（向量），分母记为 Z（标量）。

```text
              本地块 · E             历史块 · ABCD
分子          N₀ = e_E v_E           N₁ = e_A v_A + e_B v_B + e_C v_C + e_D v_D
分母          Z₀ = e_E               Z₁ = e_A + e_B + e_C + e_D

把两列放回单卡原式：out_E = (N₀ + N₁) / (Z₀ + Z₁)
```

**③ 用两个块的实际输出换回分子。** §2.1 的 `block_out` 已经做过块内 softmax。把每块输出乘回自己的分母，正好恢复②中的分子。

```text
本地块输出 O₀ = N₀ / Z₀     所以 N₀ = Z₀ O₀
历史块输出 O₁ = N₁ / Z₁     所以 N₁ = Z₁ O₁

         N₀ + N₁       Z₀ O₀ + Z₁ O₁
out_E = ─────────  =  ───────────────
         Z₀ + Z₁           Z₀ + Z₁

      = [Z₀ / (Z₀ + Z₁)] × O₀ + [Z₁ / (Z₀ + Z₁)] × O₁
         └─ 本地块的占比 ─┘         └─ 历史块的占比 ─┘
```

**④ 对回 `update_out_and_lse`。** 第 1 轮到达时，rank 1 已经保存了本地块的输出和对数分母，手里又多了历史块的两个返回值。用这两个对数的差，就能求出③中的历史块占比。

```text
本地块    current_out = O₀       current_lse = ln Z₀
历史块    block_out   = O₁       block_lse   = ln Z₁

历史块占比 α = Z₁ / (Z₀ + Z₁)
             = 1 / (1 + Z₀/Z₁)
             = 1 / (1 + exp(current_lse − block_lse))
             = sigmoid(block_lse − current_lse)

合并后的 out = (1 − α) O₀ + α O₁
             = O₀ − α (O₀ − O₁)       ← 对应源码更新 current_out 的一行
合并后的 lse = ln(Z₀ + Z₁)
```

**如果有多个远端历史块，下一轮的 `current_out` 包含谁？** E 只需合入一个远端块 ABCD。沿 §2.1 的四卡图换到 rank 3 的查询 P，它能看 A～P，依次收到三个历史块。每算完一个可见块，前向循环就执行同一行：

```python
out, lse = update_out_and_lse(out, lse, block_out, block_lse)
```

```text
固定查询 P    调用前 out 已覆盖    本轮 block_out 覆盖     调用后 out 已覆盖
第 0 轮       空                  MNOP（本地块）          M～P
第 1 轮       M～P                IJKL（历史块 1）        I～P
第 2 轮       I～P                EFGH（历史块 2）        E～P
第 3 轮       E～P                ABCD（历史块 3）        A～P
```

放大第 2 轮。下面每个 Z 都是**查询 P** 在对应块上的 softmax 分母。进入本轮时，旧输出已经包含 MNOP 和 IJKL，所以它的分母也包含两块：

```text
旧分母 T = Z_MNOP + Z_IJKL     current_out 覆盖 I～P，current_lse = ln T
新分母 B = Z_EFGH              block_out   覆盖 E～H，block_lse   = ln B

新 out = [T/(T+B)] × current_out + [B/(T+B)] × block_out
新 lse = ln(T+B)
```

到第 3 轮，刚返回的 `out, lse` 成为下一次调用的旧值。此时旧分母是 `Z_MNOP + Z_IJKL + Z_EFGH`，再合入 ABCD。历史块再多，每轮合并的都是**此前所有已算块的累计结果**和**本轮刚到的一块**。

**⑤ 用同一组数验算。** 假设五个打分都是 0，每项对分母贡献 `exp(0) = 1`。取 `v_E = [10,0]`，A～D 四个 V 的平均值为 `[0,5]`，所以四个 V 的和是 `[0,20]`。

```text
单卡原式    out_E = ([10,0] + [0,20]) / 5 = [2,4]

分块计算    本地块 O₀ = [10,0]，Z₀ = 1
            历史块 O₁ = [0,5]， Z₁ = 4
            out_E = (1/5) × [10,0] + (4/5) × [0,5] = [2,4]
            lse_E = ln(1 + 4) = ln 5
```

E 在本地块里占 100%。本例五个打分相等，本地块占整行分母的 1/5，所以 E 在完整输出里占 20%。[块内计算与合并](../../../../../../../../../picotron/picotron/context_parallel/context_parallel.py)

<details>
<summary>分块矩阵与 Picotron 的 LSE 更新</summary>

标准因果注意力写作 `O = softmax_逐行(QKᵀ / √d_head + M) @ V`。一个头的维度是 `d_head`，掩码 M 在可见位置为 0，在未来位置为负无穷。rank 1 的四个查询组成 `Q₁`。它们分别与历史块、本地块打分，得到两块 `[4,4]` 的矩阵：

```text
S₀ = Q₁ K₀ᵀ / √d_head
S₁ = Q₁ K₁ᵀ / √d_head + M₁                  M₁ 掩住本地块的未来位置

                                      ┌ V₀ ┐
O₁ = softmax_逐行([ S₀ | S₁ ])  @     └ V₁ ┘
```

左右两块拼成 `[4,8]`，每行沿八列归一化，未来位置的权重为零。再乘以 `[8,d_head]` 的值矩阵，得到四个输出向量。Picotron 分块求同一个结果。每块先减本行最大分数，以 LSE 保留分母信息。rank 1 在本地合并，无须额外跨卡归约分母或最大值。分块与单卡公式在数学上等价，浮点计算可能有舍入差异。

```python
current_out = current_out - F.sigmoid(block_lse - current_lse) * (current_out - block_out)
current_lse = current_lse - F.logsigmoid(current_lse - block_lse)
```

</details>

---

## 3. 章末 · 从样本切片回到 E 的预测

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

E 的注意力输出留在 rank 1，经后续模型层得到 logits，与目标 F 计算交叉熵。[模型输出](../../../../../../../../../picotron/picotron/model.py) · [本地交叉熵](../../../../../../../../../picotron/train.py)

**下一问：E 的损失怎样对 rank 0 提供的 K/V 产生梯度？** [注意力反向](../../../../../../../../../picotron/picotron/context_parallel/context_parallel.py) · [带读记录](flow.md)

<details>
<summary>反向之后，参数同步还有哪一点待验证？</summary>

固定版本的梯度桶使用 `cp_dp_group`，训练入口在 `dp_world_size > 1` 时安装它。CP=2、DP=1 的参数更新等价性仍待单独验证。[训练入口](../../../../../../../../../picotron/train.py) · [梯度桶](../../../../../../../../../picotron/picotron/data_parallel/data_parallel.py)

</details>

[下一步 · Step 010 上下文并行反向](../step-010-context-parallel-backward/README.md)
