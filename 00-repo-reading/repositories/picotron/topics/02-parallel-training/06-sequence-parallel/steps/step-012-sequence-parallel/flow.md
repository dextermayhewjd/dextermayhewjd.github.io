# Step 012 · Sequence Parallel 带读记录

## 开立步骤

**用户**

那么，和 Expert Parallel 一样，这里单独开辟一个关于 Sequence Parallel 的对应内容step吧

**助手**

我会用 `repo-reading-chapter-flow` 来写 Step 012。章首接回 Step 004 的下投影，再沿同一组 token 对照 Megatron 源码，画清楚激活在哪一步按序列切开、在哪一步重新收齐。

我会用 `repo-reading-scope` 整理本步范围，沿用 Step 011 的专题入口、正文、范围和 Flow 四处记录。源码版本会单独标明，方便以后从图上的两次通信跳回实现。

已单独建立 **06 · 序列并行** 专题，并将 Picotron 阅读路线接到 [Step 012 · Sequence Parallel](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/README.md)。

本章沿用 Step 004 的稠密 MLP，跟着同一个 token E 看三次变化：归一化时，只有 rank 1 需要 E；上投影前，两卡通过 `all-gather` 都拿到 E，各用自己的权重分片计算；下投影后，`reduce-scatter` 把两份贡献相加，完整的 E 回到 rank 1，与本地残差相加。

正文保留了章首、双 rank 章中图和章末图。§2.1–§2.4 默认展开，可以逐节收起。两处通信均已对照 Megatron Core 0.19.2 固定版本源码，本章的数值例子用于手算。

## 对照 Step 011 的 Flow 试读本章

**用户**

首先，我们是否应该和之前一样，参考一下我们当时是如何构建对 Expert Parallel 的理解？
我的理解是，一开始直接通过 Scales 生成，但并没有能够快速自行理解。能否查看一下 Stab Chapter Expert Parallel 我们沟通的流程 flow，来反观一下为什么当前的 Scale 没有办法直接生成我想要的答案？

**助手**

我会回看 Step 011 的 `flow.md`，找出你在哪些图上卡住、又是哪次修改让你能顺着读下来，再对照当前的章节 skill 和 Step 012，判断哪些做法值得沿用。

应该。回看 Step 011 的 Flow，最值得借鉴的是**你在哪一行失去了线索，以及补上什么以后，你就能自己往下读**。只看最后的 README，很容易学到“双 rank、四个小节、三张图”的外形，却看不到这些安排的来由。

**Expert Parallel 的理解是在四次具体修改中逐渐清楚的。**

| 你当时遇到的问题 | 哪个改动让图能继续读下去 |
| --- | --- |
| “EF 和 GH 到底是什么？” | 把**路由前**单独画成一行。E 是一行隐藏向量，起初在 rank 0。下一行才画 router 为 E 选择专家 1 和 3。这样可以区分“输入原本在哪”和“接下来要发给谁”。[章首试读](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/05-expert-parallel/steps/step-011-expert-parallel-forward/flow.md:155) |
| “§2.2 已经包含了全部，为什么还要有 §2.3？” | 把完整的十步图移到章中开头。§2.2 停在专家收到 `x_E` 和 0.3；§2.3 只回答**回程要发的那一行是怎样算出来的**。上节的输出成了下节必须接住的输入。[调整章中主图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/05-expert-parallel/steps/step-011-expert-parallel-forward/flow.md:847) |
| “只看 `0101`，怎么知道专家 0 被跳过了？” | 这是最能说明问题的一次。原行号只告诉你依次取 E、F、E、F。把**各专家段长** `[0,1,1,2]` 放在它旁边，你才可以亲自切出 `[]｜[E]｜[F]｜[E,F]`。图里原来确实少了一项推导所需的信息。[原行号与专家段长](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/05-expert-parallel/steps/step-011-expert-parallel-forward/flow.md:1469) |
| “章末为什么不能直接用章首图？” | 沿用原来的 E、两列 rank 和箭头，只补上“去程记住原行号 0，回程按 0 累加”。这样复习时可以直接看到，**回到同一张卡**以后，还要做哪一步才能**回到同一行**。[章末图的取舍](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/05-expert-parallel/steps/step-011-expert-parallel-forward/flow.md:1978) |

**当前 skill 有一处具体缺口。** 它已经要求沿用同一个对象、标出数据交接、用局部图放大难点。它的试读检查也会问“结果交给谁”。但像 `0101` 这样的图，即使把“交给专家 3”标在箭头上，仍然可能通过这些检查。**图上写出了答案，读者却缺少得出答案的依据。** 我上一轮写 SP 时核对了张量形状、通信调用和章节链接，也应该用这个标准再读一遍主图。[当前 skill 的试读检查](/home/hongshi/projects/dextermayhewjd.github.io/.agents/skills/repo-reading-chapter-flow/SKILL.md:76)

放回 Step 012，最值得先试读的是章中图连续出现的三个 `[8,4]`。两卡的 `U[E]` 是**同一份输入**；两卡的 `H₀[E]`、`H₁[E]` 是**不同的中间通道**；两卡的 `P₀[E]`、`P₁[E]` 又变成了**对同一组输出坐标的两份贡献**。三行形状相同，最后一行才需要对应相加。现在这些含义写在右侧注释和 §2.3 里。沿用 EP 的经验，可以先在终端只放大 E，把两卡各自负责的通道和最终共同贡献的一个输出坐标画出来，看能否顺着图推到那次求和。[Step 012 章中主图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/README.md:35)

所以我建议给章节 skill 补一条试读方法：**写初稿前，从相近步骤的 Flow 取一处实际卡点；画完新图后，遮住下一行的结果，检查上一行是否已经给了推到它所需的信息。** 这比再规定一套图形格式，更贴近我们当时读懂 EP 的过程。

## 章首试读 · E 何时可以由一张卡接手？

**用户**

那么把这个放在 Backlook 里面吧？
然后让我们考虑一下，在当前的这个 step 当中，是否能通过类似的方式，在一些关键节点停下来，先问我对于某一些特定方向的理解了之后，再让我们一点一点的根据我们的认知，来逐渐完善这里的 readme 文件？

**助手**

我会把 Step 011 里发现的读图问题和试读办法记入源码阅读的 Backlog。Step 012 先从章首留一个问题，等你说出判断，再看 README 具体哪一行值得补。

已把这条方法放进 Backlog，作为 Step 012 的试读提案。等有了实际反馈，再判断是否写进通用 skill。[Backlog · 并行章节试读](/home/hongshi/projects/dextermayhewjd.github.io/backlog/repo-reading/2026-12-02-picotron-chapter-readthrough.md)

这章可以在三个地方停下来：**章首**看一行 E 何时可以交给一张卡，**§2.2** 看为什么下一次投影又需要两张卡都读到 E，**§2.3 → §2.4** 看两份同样长的向量何时可以相加。每次只谈眼前这一步。你能从图里推出下一行，我们就接着读；哪一步需要靠猜，我们就把缺的那项依据补到终端图里，你确认后再改对应的 README。

**先停在章首。** 回到 Step 004 已经读过的普通 TP，只看位置 E 的下投影前向：

```text
                         TP rank 0          TP rank 1
① 本地乘法刚结束          [1, 0, 2, 0]       [0, 3, 0, 4]
② all-reduce 求和后      [1, 3, 2, 4]       [1, 3, 2, 4]
```

假设接下来由 rank 1 给 E 做 LayerNorm。**你会从哪一行开始让 rank 1 独自接手 E？在那之前，rank 0 为 E 提供了什么？**

**用户**

我首先想问的是，为什么是 layer name 这一层来作为这个例子？
其次，我会想的是，使用了 The Sequence Parallel 之后，到底解决的是什么样的问题。和 TenSend Parallel 的区别

**助手**

我会把这两个问题记进 Step 012 的 Flow。先从普通 TP 求和后留下的两份输出讲起，这样能看出为什么用 LayerNorm 举例，以及 SP 具体省在哪里。

你说的 “layer name” 是 **LayerNorm（层归一化）**。我前面直接问哪张卡可以接手 E，跳过了更自然的起点：**普通 TP 已经把矩阵乘法分给两张卡了，哪里还在重复？**

回到 Step 004。做 MLP 下投影时，两卡持有不同的权重分片，对 E 各算一部分。这里两张卡的工作都有用。等 `all-reduce` 把两份贡献相加，**两卡就各自持有一份相同的完整输出**。假设之后各自在 A 到 H 上做 LayerNorm，同一个 E 就会被归一化两遍。

| 看同一条序列 A–H | 普通 TP | TP 开启 Sequence Parallel |
|---|---|---|
| MLP 下投影的本地乘法 | 两卡用不同权重分片，各算 A–H 的部分贡献 | 同样计算这两份贡献 |
| 求和后，每卡留下哪些完整输出行？ | rank 0 留 A–H，rank 1 也留 A–H | rank 0 留 A–D，rank 1 留 E–H |
| 做逐位置的 LayerNorm | 每卡各做 8 行 | 每卡各做 4 行 |

**为什么选 LayerNorm？** 因为很容易判断它需要哪些数据。假设 E 的完整隐藏向量是 `[1, 3, 2, 4]`，LayerNorm 给 E 算均值和方差，用的就是**这一行的四个特征**。它用不到 A、B、C、D 的数值。因此 rank 1 只要拿到 E 的完整一行，就能独自算出与普通 TP 相同的归一化结果。LayerNorm 是用来说明“为什么可以分开算”的例子。下投影出口的 `reduce-scatter` 才是图中把求和结果按位置交给两卡的那一步。[Step 012 的下投影出口](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/README.md:92)

**两种并行切的是不同的东西。** TP 切**权重矩阵**，回答“同一个 E 的投影，怎样由两张卡合算？” Megatron 的 SP 复用这个 TP 组，在适合逐位置处理的区段切**激活张量的序列维**，回答“投影已经合算完了，E 的完整一行还需要两张卡都保存、都处理吗？” 本例在这个区段把每卡的激活从 8 行减到 4 行，也省掉了重复的归一化。到了下一次 TP 上投影，两份权重又都要读 E，才通过 `all-gather` 把输入行收齐。[Step 012 的上投影入口](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/README.md:57)

所以这一章的章首更适合先问：**TP 合算完以后，哪一份工作开始重复了？** 等看见两卡都存着 A–H，再引入 LayerNorm，就知道为什么要看这一层了。

## 章首候选图 · 普通 TP 与 TP + SP 并排

**用户**

所以，Megasome 的 Sequence Parallel 到底是怎样的一个问题？它是在 Tencent Parallel 的基础上面加了什么东西，还是是否能在当前的张手部分，它用之前的 Tencent Parallel 做一张图，然后再通过 Sequence Parallel 再做另外一张图，一左一右能够方便我对比？

**助手**

我会把章首候选图打印在终端里，让普通 TP 和 TP＋SP 从同一份下投影结果出发，逐行对比两张卡各自持有什么。

**Megatron 的 Sequence Parallel 解决的是普通 TP 在两次投影之间重复保存、重复处理激活的问题。** 两卡仍然各持一份权重分片，合作完成同一个 MLP。SP 改变的是求和后的输出归谁持有，以及下一次投影前怎样收齐输入。

章首适合做成左右对照。两边都用同一个样本 A–H、同一个 TP 组。下面只画下投影、后续逐位置归一化和下一次 TP 投影的输入，省略中间的残差等操作。

```text
                     普通 TP（Step 004）                 TP + Sequence Parallel（Step 012）
                     rank 0          rank 1              rank 0          rank 1
                     ─────────────   ─────────────       ─────────────   ─────────────
① 下投影本地乘法     P₀[A…H]         P₁[A…H]             P₀[A…H]         P₁[A…H]
                           ↓                                     ↓
② 合成完整输出          all-reduce(SUM)                     reduce-scatter(SUM)
                     Y[A…H]          Y[A…H]              Y[A…D]          Y[E…H]
                           ↓                                     ↓
③ 逐行 LayerNorm     U[A…H]          U[A…H]              U[A…D]          U[E…H]
   只看位置 E        算 E            算 E                ·               算 E
                           ↓                                     ↓
④ 下一次 TP 投影前   两卡已经各有八行                    all-gather 收齐八行
                     U[A…H]          U[A…H]              U[A…H]          U[A…H]
```

**只盯住 E，从②读到④。** ②两边算的都是 `Y[E] = P₀[E] + P₁[E]`。左边把这个完整结果交给两张卡，右边只交给 rank 1，因为 E 属于后四行。到了③，LayerNorm 只需要 E 自己的完整特征，所以右边由 rank 1 算一次就够了。到了④，rank 0 的投影权重也要读 `U[E]`，右边才把这一行收回来。

这正是 SP 在 TP 基础上增加的安排：**需要两份权重共同计算时，两卡都读 E；可以逐位置独立计算时，只让一张卡保存和处理 E。** 本例在③每卡持有的激活由八行降到四行。章首用这张图就能同时看到节省发生在哪里，以及为什么随后还需要一次通信。

**用户**

好的，我觉得这个对比一下子就能抓住：这边每一个 rank 到底保存了多少参数量，以及这里是通过多加一次通信的方式，使得中间某一个特定步骤的计算量变少。这里的特定步骤指的是这边的 layernorm？

**助手**

我会把这次试读记进 Step 012 的 Flow。图里的③可以直接用来区分三件事：参数量、每卡持有的激活量，以及 LayerNorm 实际处理的行数。

对，**在这张图里，计算量变少的具体步骤就是③ LayerNorm**。你抓住了发生变化的位置。你说的“每个 rank 保存多少参数”，这里更准确地叫**每个 rank 持有多少激活**。

沿用图里的八个 token、每个 token 四个隐藏特征：

| 只看③ LayerNorm | 普通 TP | TP + SP |
|---|---|---|
| 每卡持有的输入激活 | 8 行 × 4 个特征 = 32 个数 | 4 行 × 4 个特征 = 16 个数 |
| 两卡合计做几次逐行归一化？ | 8 + 8 = 16 次，每个位置算两遍 | 4 + 4 = 8 次，每个位置算一遍 |
| 每卡持有的模型参数 | 本卡的 TP 权重分片、LayerNorm 参数 | 与左侧相同 |

所以位置 E 本身还是用四个特征做一次完整的归一化。省下来的是**另一张卡原本也会做的那一遍**。①下投影的矩阵乘法量也和之前一样。

至于“多加一次通信”，**从图上数通信调用，你说得对**。普通 TP 调一次 `all-reduce`；开启 SP 后，②调 `reduce-scatter`，④再调 `all-gather`。但调用多一次，并不必然多传一轮完整数据。常见的环形 `all-reduce` 本来就可以分成“规约并分片”和“收齐分片”两段。**SP 把收齐的时机推迟到下一次 TP 投影前，让 LayerNorm 在两段通信之间只处理本卡的四行**；最后收齐的是归一化后的 `U`。

**用户**

那么，是否适合在当前的这个 step的 readme 文件？

**助手**

我会对照 Step 012 章首和 §2.1，看看这次厘清的“激活量、计算量、通信次数”放在哪里最顺，也避免同一组数字讲两遍。

适合，**最合适的位置是 Step 012 的章首**。现有章首停在“求和以后，E 在哪张卡”，而你刚才抓住的是它的下一步：**E 放在哪张卡，决定了接下来有几张卡会对 E 做同一遍 LayerNorm。** 我建议用刚才认可的「普通 TP｜TP＋SP」左右对照图替换现有的小图，让读者顺着看到下投影、求和、LayerNorm、下一次投影。[当前章首](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/README.md:15)

图下面用两句话收住就够了：

> 两边使用相同的权重分片。普通 TP 下，每张卡都保存八行激活、做八行 LayerNorm；开启 SP 后，每张卡只保存四行、做四行，E 只在 rank 1 上归一化。  
> SP 把通信安排在 LayerNorm 的两侧：先用 `reduce-scatter` 分得完整的输出行，等下一次 TP 投影需要全部输入时，再用 `all-gather` 收齐。

这样，**章首回答“SP 省了什么”，§2.1 回答“为什么只拿四行也能算对”**。每卡激活从 32 个元素降到 16 个的算例已经在 §2.1，留在那里正合适。[当前 §2.1](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/README.md:46)

还有一个排版细节：章首对照图直接写动作名，把①–④留给章中。因为章首从**上一段的下投影**开始，章中从**本段的 LayerNorm**开始，同一个 LayerNorm 在两张图里会分别标成③和①。用动作名衔接，翻到 §2.1 时就能直接认出刚才那一步。

**用户**

章首适合做成左右对照。两边都用同一个样本 A–H、同一个 TP 组。下面只画下投影、后续逐位置归一化和下一次 TP 投影的输入，省略中间的残差等操作。

                     普通 TP（Step 004）                 TP + Sequence Parallel（Step 012）
                     rank 0          rank 1              rank 0          rank 1
                     ─────────────   ─────────────       ─────────────   ─────────────
① 下投影本地乘法     P₀[A…H]         P₁[A…H]             P₀[A…H]         P₁[A…H]
                           ↓                                     ↓
② 合成完整输出          all-reduce(SUM)                     reduce-scatter(SUM)
                     Y[A…H]          Y[A…H]              Y[A…D]          Y[E…H]
                           ↓                                     ↓
③ 逐行 LayerNorm     U[A…H]          U[A…H]              U[A…D]          U[E…H]
   只看位置 E        算 E            算 E                ·               算 E
                           ↓                                     ↓
④ 下一次 TP 投影前   两卡已经各有八行                    all-gather 收齐八行
                     U[A…H]          U[A…H]              U[A…H]          U[A…H]

我的意思是通过这个图来对比，同时我想要知道为什么选取的对象是这里的 Layernorm

**助手**

我会把你贴的左右对照图放进章首，保留四行编号，并在图下解释为什么选 LayerNorm。可以直接看 E 的那一行，判断 rank 1 手里的数据够不够。

已把你贴的四行左右对照图放进 [Step 012 章首](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/README.md:15)。

**选 LayerNorm，是因为它刚好能检验一件事：一张卡只有部分 token，但每个 token 的隐藏特征都是完整的，这张卡能不能独立完成下一步计算？**

看图里的 E。假设它这一行是 `[1, 3, 2, 4]`，LayerNorm 求均值和方差只用这四个数。即使 rank 1 看不到 A–D，它仍然能算出完整的 `U[E]`。所以左边③两张卡各算一次 E，右边③只让 rank 1 算一次，结果相同。

再看④，条件变了：rank 0 持有下一次投影的一份权重，也需要读 `U[E]`。这时才收齐八行。**把 LayerNorm 放在③，就能看见 SP 为什么可以推迟收齐输入，以及这段时间里究竟省掉了哪份激活和哪次重复计算。**

**用户（中断后重新表述）**

但是为什么 LayerNorm？我知道这边的球均值和那么是否需要结合一下这里的球均值的这样的一个公式，就用方插的公式来看一下，为什么这里可以直接通过 reduce scatter 和 all gather 来代替原有的 reduce？

**用户**

但是为什么 LayerNorm？我知道这边的球均值和那么是否需要结合一下这里的球均值的这样的一个公式，就用方插的公式来看一下，为什么这里可以直接通过 reduce scatter 和 all gather 来代替原有的 all reduce？

**助手**

我会用 E 的四个特征把均值和方差算一遍，再把同一个 LayerNorm 放到两条通信路径里，看看为什么移动 `all-gather` 的位置仍能得到相同结果。

**可以。均值和方差的公式恰好解释了，为什么 `all-gather` 能推迟到 LayerNorm 之后。** 这里要分清两个方向：下投影求和，是把**两张卡对同一个坐标的贡献**相加；LayerNorm 求均值和方差，是在**同一个 token 的隐藏特征**之间计算。

先只看 E。沿用章首的例子，两卡各有一份下投影贡献：

```text
rank 0 的贡献       P₀[E] = [1, 0, 2, 0]
rank 1 的贡献       P₁[E] = [0, 3, 0, 4]
逐坐标求和后         Y[E] = [1, 3, 2, 4]
```

普通 TP 的 `all-reduce` 让两卡都拿到这行。SP 的 `reduce-scatter` 做同样的加法，按 **token 行**分发结果。E 分给 rank 1，所以 rank 1 拿到的也是完整的 `[1, 3, 2, 4]`。

**现在看 LayerNorm 到底要用谁的数据。** 设隐藏宽度为 H，下面的 j 遍历 E 的隐藏特征。本例 H = 4：

```text
均值   μ_E = (1/H) Σⱼ Y[E,j]
           = (1 + 3 + 2 + 4) / 4 = 2.5

方差   σ²_E = (1/H) Σⱼ (Y[E,j] − μ_E)²
            = (2.25 + 0.25 + 0.25 + 2.25) / 4 = 1.25

输出   U[E,j] = γ[j] × (Y[E,j] − 2.5) / √(1.25 + ε) + β[j]
```

顺着公式找，右侧用到的每一个 `Y[E,j]` 都在 rank 1。**整个公式没有用到 A、B、C、D 的任何一个值。** 因此，先把 A–D 收过来再算 E，或者先在 rank 1 算完 E 再收齐各行，都会得到同一个 `U[E]`。

把这个结论放回八行，就能看清两条路径：

```text
普通 TP    all-reduce       → 两卡各有完整 Y[A…H]               → 两卡各算 U[A…H]
TP + SP    reduce-scatter   → rank 0 有 Y[A…D]，rank 1 有 Y[E…H]
                            → 两卡各算自己的四行 U               → all-gather 得到 U[A…H]
```

所以，**必须先完成的是 E 这一行的逐坐标求和；可以推迟的是把其他 token 的行收齐。** 如果 rank 1 只有自己的贡献 `P₁[E] = [0,3,0,4]` 就直接做 LayerNorm，连均值都会算成 1.75，而正确值是 2.5。这也说明为什么顺序必须是 **先规约出完整行 → 本地 LayerNorm → 再收齐各行**。

这段推导适合放在 **§2.1**：章首的左右图让你看到通信顺序变了，§2.1 的求和下标 j 则解释了为什么这样改仍然算对。

**用户**

考虑一下，这个应该放在图中的里面。我觉得需要集中讲述一下，否则我完全不理解为什么这些东西其实突然可用。

**助手**

我会把 E 的数值和均值、方差直接嵌进章首对照图：②先看完整的一行落在哪张卡，③用这行算 LayerNorm，④再看下一次投影为什么要收齐。这样可以在一张图里读完推导。

**终端图稿**

```text
                     普通 TP（Step 004）                 TP + Sequence Parallel（Step 012）
                     rank 0          rank 1              rank 0          rank 1
                     ─────────────   ─────────────       ─────────────   ─────────────
① 下投影本地乘法     P₀[A…H]         P₁[A…H]             P₀[A…H]         P₁[A…H]
   对 E 的贡献       [1,0,2,0]       [0,3,0,4]           [1,0,2,0]       [0,3,0,4]
                           ↓                                     ↓
② 合成完整输出          all-reduce(SUM)                     reduce-scatter(SUM)
   本卡持有          Y[A…H]          Y[A…H]              Y[A…D]          Y[E…H]
   完整的 Y[E]       [1,3,2,4]       [1,3,2,4]           ·               [1,3,2,4]
                           ↓                                     ↓
③ 逐行 LayerNorm
   ┌─ 放大 E：凡是持有完整 Y[E] 的卡，都用同一行里的四个特征计算 ────────────────
   │  均值   μ_E  = (1 + 3 + 2 + 4) / 4 = 2.5
   │  方差   σ²_E = ((1−2.5)² + (3−2.5)² + (2−2.5)² + (4−2.5)²) / 4 = 1.25
   │  第 j 个输出特征  U[E,j] = γ[j] × (Y[E,j] − μ_E) / √(σ²_E + ε) + β[j]
   └─ j 只遍历 E 的四个特征。右侧 rank 1 已有全部四项，可以直接算出 U[E]。
   谁算了 E？        算 E            算 E                ·               算 E
   本卡的结果        U[A…H]          U[A…H]              U[A…D]          U[E…H]
                           ↓                                     ↓
④ 下一次 TP 投影前   两卡已经各有八行                    all-gather 按位置拼回八行
                     U[A…H]          U[A…H]              U[A…H]          U[A…H]
```

已把推导嵌进[章首左右对照图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/README.md:19)。现在可以沿右侧 rank 1 从②直接读到④：

- **② 为什么已经能算？** rank 1 原来的贡献是 `[0,3,0,4]`。经过 `reduce-scatter`，它拿到 E 的完整一行 `[1,3,2,4]`。
- **③ 为什么可以先做 LayerNorm？** 图里直接用这四个数算出均值 2.5、方差 1.25。两个公式都只读 E 这一行，因此 rank 1 可以独立算完 `U[E]`。
- **④ 为什么这时才收齐？** 下一次投影需要两卡都读到 `U[E]`。此时 `all-gather` 拼回的是**已经归一化的输出行**。

这样图中能直接看出：**E 的四个特征要先齐，八个 token 的行可以稍后再齐。**

**用户**

首先先询问我，猜具体改对应的图

**助手**

我会先听你怎样读这张图，再根据你指出的那一步给出终端草图，等你确认后才改 README。

上一轮我直接改了章首图，跳过了先听你判断这一步。后面按你说的顺序来：先讨论，再看终端草图，你确认后才写入 README。

先问一个问题：**你沿右侧 rank 1 往下读时，第一处需要靠猜的是哪一步？** 是②里 rank 1 手上的 `[0,3,0,4]` 怎么变成了 `[1,3,2,4]`，还是③里为什么只拿到 E–H 就可以开始做 LayerNorm？也可以直接指出图里的另一行。

**用户**

首先，我觉得这边的 layer 层次划分得不是特别清楚。第一张图是用来对比 TP 和 TP+Sequence Parallel 的区别，明显的区别是每个 Rank 各自储存的 Tensor 部分的长度以及需要通信的量，这一点是可以直接看出来的。
其次，我想要了解和处理的内容是：需要解释为什么在特定的 Layer Norm 下，可以通过当前的一半参数量来计算，而不用全部参数量。这也是需要分开写清楚的。如果按照当前的方法来做拆解，我完全没有办法一步步地常识地去理解。

**助手**

我会先按你指出的两个问题梳理阅读顺序，把反馈记到 Flow，先讨论图该承担什么。

我把 LayerNorm 的推导塞进了第一张图，结果你刚开始比较两种并行，就得停下来算方差。这里适合分两层读。

**第一层放在章首，只看两张卡手里的张量怎样变化。** 用同一个 A–H 样本，左右对照普通 TP 和 TP＋SP。每行只读两件事：每张卡现在持有八行还是四行，这一步通信传的是下投影贡献还是归一化后的输出。LayerNorm 在这里占一行，标明左边每卡处理八行、右边每卡处理四行就够了。图能直接看出通信的时机和对象；要比较实际传输的字节数，还得结合张量大小和通信算法，不能只数调用次数。

**第二层放在 §2.1，只看 rank 1 手里的 E。** 你说的“一半”值得在这里点明：减半的是**激活张量的位置数**。原来有八个位置，现在有四个；E 自己的四个隐藏特征仍然齐全，LayerNorm 的参数也保持一样。读图顺序可以是：先从 E–H 四行里圈出 E → 展开 E 的四个特征 → 把这四个数代入均值和方差 → 看公式有没有用到 A–D。这样是从公式里自己看出“为什么半段序列就够”，而不是先接受这个结论。

我想先听你判断一个具体选择：**§2.1 的第二张图，你希望先看到完整的八行矩阵，亲眼看它怎样沿行切成两半，再放大 E；还是从 rank 1 已经拿到的 E–H 四行开始，就足以接上章首？**

**用户**

根据我的反馈，你打算如何画这边的张手的身上图以及张中的对应的图？

**助手**

我会在终端并排画出章首的两条路径，再画章中放大 E 的局部图。这次先看草图，你确认后再改 README。

**章首图回答「开启 SP 后，哪一段变了？」** 两边都用同一个样本 A–H、同两张卡。每个位置有 4 个隐藏特征。这里先看每卡持有几行，以及两次投影之间传了什么。

```text
                       普通 TP                           TP + SP
                       rank 0          rank 1            rank 0          rank 1
下投影算完             P₀[A–H]         P₁[A–H]           P₀[A–H]         P₁[A–H]
                       8 行局部贡献    8 行局部贡献      8 行局部贡献    8 行局部贡献

合成完整输出           ─── all-reduce(SUM) ───           ── reduce-scatter(SUM) ──
                       Y[A–H]          Y[A–H]            Y[A–D]          Y[E–H]
                       8 行            8 行              4 行            4 行

逐行 LayerNorm         处理 8 行       处理 8 行         处理 4 行       处理 4 行

下一次 TP 投影前       两卡已经各有全部输出行            all-gather 收齐归一化后的行
                       U[A–H]          U[A–H]            U[A–H]          U[A–H]
```

章首读到这里就够了：**同样八个位置，普通 TP 在 LayerNorm 这一段每卡保存八行，TP＋SP 每卡保存四行。** 图里标的是通信原语、张量内容和行数。比较实际通信字节数需要另外指定通信算法。

**章中 §2.1 回答「每卡只剩四行，为什么还能算对？」** 我建议从完整的八行画起。比直接从 E–H 起画多出的那一步，能让你亲眼看到：**切口落在 D 和 E 两行之间，E 自己这一行的四个特征全部保留。**

```text
② 求和后的 Y          隐藏特征 0   1   2   3         按行分给谁
                       ─────────────────────
位置 A                      ·   ·   ·   ·       ┐
位置 B                      ·   ·   ·   ·       │ rank 0
位置 C                      ·   ·   ·   ·       │ 四行 × 四个特征
位置 D                      ·   ·   ·   ·       ┘
                       ─────────────────────       ← 序列在这里切开
位置 E                      1   3   2   4       ┐
位置 F                      ·   ·   ·   ·       │ rank 1
位置 G                      ·   ·   ·   ·       │ 四行 × 四个特征
位置 H                      ·   ·   ·   ·       ┘

③ 只跟着 rank 1 的 E        1   3   2   4
                            └─────┬─────┘
                                  ↓  沿这一行计算
   均值 μ_E   = (1 + 3 + 2 + 4) / 4                           = 2.5
   方差 σ²_E  = ((1−2.5)² + (3−2.5)² + (2−2.5)² + (4−2.5)²) / 4 = 1.25
   输出 U[E,j] = γ[j] × (Y[E,j] − 2.5) / √(1.25 + ε) + β[j]
```

第二张图上半部是两卡合起来的逻辑视图，点号表示省略的特征值。下半部才是 rank 1 的本地计算。你可以直接沿公式检查：求 E 的均值和方差时，用到了 E 的全部四个特征，连同卡上的 F 都没用到。因此减少的是**每卡保存的激活行数和重复处理的行数**，LayerNorm 的参数 γ、β 以及每行的计算方式都一样。

我会把第一张放在章首，把第二张放在 §2.1，紧接章中主图的 LayerNorm 那一行。这样第一次读图只比较两种并行；到你自然追问「凭什么四行就够」时，才出现矩阵切口和公式。

**用户（中断后重新表述）**

这里的军持和方差我记得，但这边的输出公式是什么问题吗？

**用户**

这里的均值和方差公式我还记得或者理解，但这里的输出，UEJ 是做什么的我也忘了。

**助手**

我会沿用 E 的四个特征，只取其中一个算到输出，再把它放回整行。

**`U[E,j]` 就是位置 E 的第 j 个隐藏特征经过 LayerNorm 后的值。** `Y[E,j]` 是输入的那个格子，`U[E,j]` 是输出中同一位置的格子。

沿用 `Y[E] = [1, 3, 2, 4]`。只看第一个格子，按从 0 开始编号就是 `j = 0`。它的输入是 1，整行均值是 2.5，方差是 1.25：

```text
输入格子           Y[E,0] = 1
减去整行均值       1 − 2.5 = −1.5
除以整行标准差     −1.5 / √(1.25 + ε) ≈ −1.34
缩放并平移         U[E,0] = γ[0] × (−1.34) + β[0]   （近似）
```

这里的 **−1.34** 有直观含义：输入值 1 比 E 这一行的均值低约 1.34 个标准差。ε 是防止除以零的小量。最后的 γ 和 β 是 LayerNorm 学到的参数，分别控制这个特征的缩放和平移。

如果暂取所有 γ = 1、β = 0，四个格子共用**同一个 E 的均值和方差**，就得到：

```text
Y[E] = [ 1,     3,     2,     4    ]   输入的一行
U[E] ≈ [−1.34,  0.45, −0.45,  1.34 ]   交给下一次投影的一行
```

接回图里的 SP：**rank 1 手里有 E 的全部四个输入格子，所以它能算出全部四个输出格子。** 后面的 `all-gather` 收集的就是像 `U[E]` 这样已经算好的完整行。

**用户**

首图回答「开启 SP 后，哪一段变了？」 两边都用同一个样本 A–H、同两张卡。每个位置有 4 个隐藏特征。这里先看每卡持有几行，
  以及两次投影之间传了什么。

                       普通 TP                           TP + SP
                       rank 0          rank 1            rank 0          rank 1
下投影算完             P₀[A–H]         P₁[A–H]           P₀[A–H]         P₁[A–H]
                       8 行局部贡献    8 行局部贡献      8 行局部贡献    8 行局部贡献

合成完整输出           ─── all-reduce(SUM) ───           ── reduce-scatter(SUM) ──
                       Y[A–H]          Y[A–H]            Y[A–D]          Y[E–H]
                       8 行            8 行              4 行            4 行

逐行 LayerNorm         处理 8 行       处理 8 行         处理 4 行       处理 4 行

下一次 TP 投影前       两卡已经各有全部输出行            all-gather 收齐归一化后的行
                       U[A–H]          U[A–H]            U[A–H]          U[A–H]

  章首读到这里就够了：同样八个位置，普通 TP 在 LayerNorm 这一段每卡保存八行，TP＋SP 每卡保存四行。 图里标的是通信原语、张量
  内容和行数。比较实际通信字节数需要另外指定通信算法。

  章中 §2.1 回答「每卡只剩四行，为什么还能算对？」 我建议从完整的八行画起。比直接从 E–H 起画多出的那一步，能让你亲眼看到：
  切口落在 D 和 E 两行之间，E 自己这一行的四个特征全部保留。

② 求和后的 Y          隐藏特征 0   1   2   3         按行分给谁
                       ─────────────────────
位置 A                      ·   ·   ·   ·       ┐
位置 B                      ·   ·   ·   ·       │ rank 0
位置 C                      ·   ·   ·   ·       │ 四行 × 四个特征
位置 D                      ·   ·   ·   ·       ┘
                       ─────────────────────       ← 序列在这里切开
位置 E                      1   3   2   4       ┐
位置 F                      ·   ·   ·   ·       │ rank 1
位置 G                      ·   ·   ·   ·       │ 四行 × 四个特征
位置 H                      ·   ·   ·   ·       ┘

③ 只跟着 rank 1 的 E        1   3   2   4
                            └─────┬─────┘
                                  ↓  沿这一行计算
   均值 μ_E   = (1 + 3 + 2 + 4) / 4                           = 2.5
   方差 σ²_E  = ((1−2.5)² + (3−2.5)² + (2−2.5)² + (4−2.5)²) / 4 = 1.25
   输出 U[E,j] = γ[j] × (Y[E,j] − 2.5) / √(1.25 + ε) + β[j]
那么看一下这一部分吧
我希望你把这几个部分——这上面是张图，我提到的部分——和你当前给出的对于 EJ 的解释融合在一起。

**助手**

我会把 `Y[E,j] → U[E,j]` 接在第二张图的均值和方差下面，再用算出的 `U[E]` 接回章首的 `all-gather`。先在终端预览，等你确认后再写入 README。

### 章首图 · 开启 SP 后，哪一段变了？

同一个样本 A–H，同两张卡，每个位置有四个隐藏特征。沿两列配置往下看，先数每卡持有几行，再看哪一步需要通信。

```text
                       普通 TP                           TP + SP
                       rank 0          rank 1            rank 0          rank 1
下投影算完             P₀[A–H]         P₁[A–H]           P₀[A–H]         P₁[A–H]
                       8 行局部贡献    8 行局部贡献      8 行局部贡献    8 行局部贡献

合成完整输出           ─── all-reduce(SUM) ───           ── reduce-scatter(SUM) ──
                       Y[A–H]          Y[A–H]            Y[A–D]          Y[E–H]
                       8 行            8 行              4 行            4 行

逐行 LayerNorm         处理 8 行       处理 8 行         处理 4 行       处理 4 行

下一次 TP 投影前       两卡已经各有全部输出行            all-gather 收齐归一化后的行
                       U[A–H]          U[A–H]            U[A–H]          U[A–H]
```

下投影算完时，两种配置下每卡都有八行局部贡献。差异出现在求和以后：普通 TP 让两卡各自保存、归一化全部八行；TP＋SP 让两卡各做四行。到下一次投影前，两边又都有完整的八行 `U`。**下面只打开图里的「逐行 LayerNorm」，看 rank 1 怎样算出其中一行 `U[E]`。**

### 章中 §2.1 · 每卡只剩四行，为什么还能算出完整的 U[E]？

上半图把两卡分到的行放在一起看。点号表示省略的数值。下半图只读 rank 1 的位置 E。**`E` 指第几行，`j` 指这一行的第几个特征，从 0 开始编号。**

```text
② 求和后的 Y          隐藏特征 0   1   2   3         按行分给谁
                       ─────────────────────
位置 A                      ·   ·   ·   ·       ┐
位置 B                      ·   ·   ·   ·       │ rank 0
位置 C                      ·   ·   ·   ·       │ 四行 × 四个特征
位置 D                      ·   ·   ·   ·       ┘
                       ─────────────────────       ← 序列在这里切开
位置 E                      1   3   2   4       ┐
位置 F                      ·   ·   ·   ·       │ rank 1
位置 G                      ·   ·   ·   ·       │ 四行 × 四个特征
位置 H                      ·   ·   ·   ·       ┘

③ 只跟着 rank 1 的 E        1   3   2   4
                            └─────┬─────┘
                                  ↓  沿这一行计算
   均值 μ_E   = (1 + 3 + 2 + 4) / 4                           = 2.5
   方差 σ²_E  = ((1−2.5)² + (3−2.5)² + (2−2.5)² + (4−2.5)²) / 4 = 1.25
   输出 U[E,j] = γ[j] × (Y[E,j] − μ_E) / √(σ²_E + ε) + β[j]

   放大第一个格子（j = 0，本例取所有 γ = 1、β = 0）
   Y[E,0] = 1  →  减均值：1 − 2.5 = −1.5  →  除以标准差：−1.5 / √(1.25 + ε) ≈ −1.34
                                                                      ↓
                   特征 0     特征 1     特征 2     特征 3
   输入 Y[E]       [ 1,        3,         2,         4    ]
   输出 U[E]       [−1.34,     0.45,     −0.45,      1.34 ]   ← rank 1 算好的完整一行
```

读输出公式时，先认两个格子：**`Y[E,0]` 是归一化前的第一个数，`U[E,0]` 是归一化后放回同一格的数。** −1.34 表示输入值 1 比本行均值低约 1.34 个标准差。其余三个格子共用 E 的均值和方差，各用自己的输入值计算。一般情况下还会按特征乘上可学习的 γ[j]、加上 β[j]；ε 是防止除零的小量。

现在回看章首最后一行：rank 1 对 E、F、G、H 各做完这次运算，手里便有 `U[E–H]`；rank 0 同理得到 `U[A–D]`。**`all-gather` 按位置收齐的是这八行已经归一化的向量。**

**用户**

好的，那么按照这个部分来做对应的修改。

**助手**

我会按刚确认的终端稿更新 Step 012 的章首和 §2.1，并核对两张图里的 `U[E]` 能接回同一次 `all-gather`。

已按确认稿更新 Step 012。两张图已与终端稿逐一核对。

- [章首图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/README.md:15) 左右对照普通 TP 和 TP＋SP，展示每个 rank 在哪一步从八行变成四行，以及下一次投影前如何收齐。
- [§2.1 的 LayerNorm 图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/README.md:57) 从八行矩阵放大到 E 的四个特征，再从 `Y[E,0] = 1` 算到 `U[E,0] ≈ −1.34`。最后回到完整的 `U[E]`，说明 `all-gather` 收齐的是哪些行。

**用户**

那么我的简单理解是，在当前的情况下，如果只是使用 Layer Normalization，只需要知道单个位置的所有特征就可以了。因为 Layer Normalization 只会处理单个位置的所有隐藏特征的维度，而不会处理所有的内容，也不需要别的位置参与。所以在这样的情况下，并没有必要把维度的支持支撑到对应的四行就可以了，可以这么理解吗？

**助手**

我会把你的理解记进 Step 012 的 Flow，再用 E 这一行区分“四个特征”和“每卡四行”。

对。**这里给位置 E 做 LayerNorm，只需要 E 这一行的全部隐藏特征。** 均值和方差都沿这一行计算，其他位置不用参与。

最后那句里的“四”要分开看：

- **四个特征**是 E 这一行的宽度。本例要拿齐这四个数，才能算出完整的 `U[E]`。
- **四行**是 rank 1 分到的位置数。八个位置由两卡平分，所以 rank 1 持有 E、F、G、H。即使手里只有 E 一行，它也能算完 E 的 LayerNorm。

所以你的理解可以收成一句话：**每张卡可以只保存一部分位置，只要每个位置的隐藏特征是完整的，就能在本卡逐行做 LayerNorm。**

**用户**

我们是否需要考虑一下这边的 layer multiplication 本身计算的公式是什么？
然后找到对应的某一个适合他的 matrix block？
参考一下之前的 expertpyurl 里面我们是如何进行拆解的，以及基于我们当前的 flow.md 观察一下当前的 stepd 排版，应该做出怎样的修改。
因为我可以理解，如果 Layer Normalization 是计算均值和方差，然后处理当前某一个位置的所有特征的话，那么我完全不需要这里的 function1、function2 和 rs。我可能需要知道这里的通信是怎么走的，但别的情况我应该不需要知道。
所以，除非这里的 FC1、FC2、RS 和 Gather 是我需要了解的内容，否则它们是否不应该出现在章节的第一张图里？

**助手**

我会对照 Step 011 的拆图过程、Step 012 的 Flow 和现有两张图，看看哪些内容对理解 LayerNorm 是必要的，哪些只需在解释通信时出现。

我的判断是：**章首保留 TP 和 TP＋SP 的左右对照，通信写在箭头上；章中第一张图直接画 LayerNorm 的矩阵分块。** 你觉得多出来的 `FC1 → FC2 → RS`，目前实际出现在 **§2 开头的章中主图**。这张图带读者重新走了一遍 MLP，而你走到这里想弄清的是「为什么只拿四行也能算对」。最值得换的是这张图。[当前章中主图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/README.md:40)

Step 011 有过同样的取舍。当时你问「我已经知道专家会算 MLP，为什么还要单讲 §2.3？」最后保留的是一次必要的交接：专家收到 `x_E` 和 0.3，回程发出的是已加权的贡献。读懂这个变化，就可以往下走。Step 012 也可以这样处理：下投影只交代它给出了两份待求和的贡献，下一次投影只交代它为什么需要收齐输入。[Step 011 的这次讨论](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/05-expert-parallel/steps/step-011-expert-parallel-forward/flow.md:818)

**章中真正值得写的公式，是 LayerNorm 沿哪个维度计算。** 如果你说的 *layer multiplication* 指线性投影，它的公式是 `X @ Wᵀ`，Step 004 已经解释了怎样切权重。这里要选的 *matrix block* 是激活矩阵中的**连续几行，每行保留全部隐藏特征**。我会这样画章中主图：

```text
                     已经求和的输入 Y         本地逐行 LayerNorm       输出 U
rank 0 · 上半块       A–D：4 行 × 4 特征   ──────────────────────→   U[A–D]
rank 1 · 下半块       E–H：4 行 × 4 特征   ──────────────────────→   U[E–H]
                          │
                          └─ 放大 E：均值和方差只沿 E 的 4 个特征计算

按行拼回：concat(LN(Y[A–D]), LN(Y[E–H])) = LN(Y[A–H])
```

这条等式就是选这种分块的理由。沿 D 和 E 之间切，E 的均值和方差仍然能在 rank 1 算完。如果沿特征切，让两张卡各拿 E 的两个数，那么单卡就缺了计算 E 的整行均值和方差所需的数据。已有的 `Y[E,0] → U[E,0]` 数值例子很适合接在这张图下面。

我建议正文只保留两个主要问题：

| 位置 | 读者要弄清什么 |
|---|---|
| 章首 | **SP 改了哪里？** 保留左右图中的 `reduce-scatter` 和 `all-gather`，分别标出“求和后每卡留四行”和“下一次投影前收齐八行”。这是你想看的通信路径。 |
| §2.1 | **四行为什么够用？** 用上面的两块矩阵和 E 的手算例子。此处从完整的 `Y[E]` 起步，计算 LayerNorm 本身就能一路读完。 |
| §2.2 | **四行从哪里来，后来为什么又要八行？** 放大章首的两次通信，分别看输入和输出。把现有 §2.4 的规约源码放在去程这一侧，把现有 §2.2 的收集源码放在下一次投影入口。 |
| 源码对照 | 把现有 §2.3 的 FC1、FC2 矩阵乘法放进折叠块，供回查 Step 004。章末回到同一个 E，看它在哪张卡完成归一化、何时才被另一张卡读到。 |

这样，**读懂 LayerNorm 只需看完整的一行；读懂 SP 才需要看这行前后的通信**。我建议先确认这个拆分，再调整 README。

**用户**

那么请告诉我在当前的情况下，你打算修改之后，这整个 step 的 readme 长什么样子？

**助手**

我会在终端里打印完整候选稿，从目录一直到章末。章中只展开两个问题：为什么按行切还能算对，以及这些行怎样分到两卡、又怎样收齐。README 等你确认后再改。

# Step 012 · Sequence Parallel：为什么每张卡只留一半位置，LayerNorm 仍能算对？

Step 004 里，两张卡各持一份 MLP 权重。对于同一个位置 E，两卡的下投影贡献要逐坐标相加，才能得到完整的输出行。现在接着问：**既然加完以后两卡拿到的是同一行，后续的 LayerNorm 有必要在两卡上各算一遍吗？** [回看 Step 004](../../../01-tensor-parallel/steps/step-004-tensor-parallel/README.md) · [上一章 Step 011](../../../05-expert-parallel/steps/step-011-expert-parallel-forward/README.md)

```text
1     章首    普通 TP 和 TP＋SP，每张卡各保存几行？
2     章中    一块包含完整特征的矩阵，能独立算出什么？
  2.1         只看 E：四个输入特征怎样变成四个输出特征？
  2.2         只看通信：完整的 E 怎样到 rank 1，又在何时回到两卡？
3     章末    沿同一个 E，重走一次求和、归一化和收齐
```

## 1. 章首 · 开启 SP 后，哪一段变了？

同一个样本 A–H，同两张卡，每个位置有四个隐藏特征。图中省略残差等中间操作。`P₀`、`P₁` 是两份下投影贡献，`Y` 是求和后的完整输出，`U` 是逐行归一化后的结果。

```text
                       普通 TP                           TP + SP
                       rank 0          rank 1            rank 0          rank 1
下投影算完             P₀[A–H]         P₁[A–H]           P₀[A–H]         P₁[A–H]
                       8 行局部贡献    8 行局部贡献      8 行局部贡献    8 行局部贡献

合成完整输出           ─── all-reduce(SUM) ───           ── reduce-scatter(SUM) ──
                       Y[A–H]          Y[A–H]            Y[A–D]          Y[E–H]
                       8 行            8 行              4 行            4 行

逐行 LayerNorm         处理 8 行       处理 8 行         处理 4 行       处理 4 行

下一次 TP 投影前       两卡已经各有全部输出行            all-gather 收齐归一化后的行
                       U[A–H]          U[A–H]            U[A–H]          U[A–H]
```

只看中间两行。普通 TP 下，两卡都保存 E，也都给 E 做一次 LayerNorm。开启 SP 后，E 的完整输出行交给 rank 1，只有 rank 1 给它做归一化。这一段每卡持有的激活从八行降到四行，两边使用的权重分片相同。

---

## 2. 章中 · 怎样切矩阵，才能让每块独立做 LayerNorm？

从章首的「逐行 LayerNorm」进入。此时求和已经完成。下面把两卡持有的数据放在一起画，以便看清切口。每行是一个位置，每列是一个隐藏特征，点号表示省略的数值。

```text
                   已求和的 Y                       本地计算               输出 U
                   特征 0   1   2   3
            A           ·   ·   ·   ·   ┐
            B           ·   ·   ·   ·   │ rank 0
            C           ·   ·   ·   ·   │ 四个完整位置   ── LayerNorm ──→  U[A–D]
            D           ·   ·   ·   ·   ┘
                   ──────────────────     ← 沿序列切，切口在两行之间
            E           1   3   2   4   ┐
            F           ·   ·   ·   ·   │ rank 1
            G           ·   ·   ·   ·   │ 四个完整位置   ── LayerNorm ──→  U[E–H]
            H           ·   ·   ·   ·   ┘
```

切开后，rank 1 看不到 A–D，却能横着读完 E 的四个特征。接下来用这四个数检验：算 E 时，有哪一步需要其他行？

### 2.1　只看 E：四个输入特征怎样变成四个输出特征？

<details open>
<summary>从一个输出格子 U[E,0] 算到完整的一行 U[E]</summary>

`Y[E,j]` 是 E 的第 j 个输入特征，`U[E,j]` 是同一位置归一化后的输出特征。j 从 0 开始。四个输出格子共用 E 这一行的均值和方差。

```text
输入 Y[E]      [1, 3, 2, 4]

均值 μ_E       (1 + 3 + 2 + 4) / 4                          = 2.5
方差 σ²_E      ((1−2.5)² + (3−2.5)² + (2−2.5)² + (4−2.5)²) / 4 = 1.25

第 j 格输出    U[E,j] = γ[j] × (Y[E,j] − μ_E) / √(σ²_E + ε) + β[j]

放大第 0 格    取 γ = 1、β = 0，ε 为很小的正数
               Y[E,0] = 1  →  减去均值：−1.5  →  除以 √(1.25 + ε)  →  U[E,0] ≈ −1.34

整行输出       U[E] ≈ [−1.34, 0.45, −0.45, 1.34]
```

γ 和 β 是每个特征的可学习缩放和平移参数，ε 用来避免除零。沿公式从头读到尾，连同在 rank 1 的 F 都没用到。**只要持有 E 的完整特征，就能独立算完 E。** 如果切口落在 E 的第二、第三个特征之间，每卡单看自己的两个数，就连 E 的均值都算不全。

因此，上下两块可以分别做 LayerNorm，再按原行序拼回：

```text
concat(LayerNorm(Y[A–D]), LayerNorm(Y[E–H])) = LayerNorm(Y[A–H])
```

</details>

---

### 2.2　只看通信：完整的 E 怎样到 rank 1，又在何时回到两卡？

<details open>
<summary>在同一条时间线上看两次通信各传什么</summary>

```text
                              TP rank 0                  TP rank 1
下投影刚结束                  P₀[E] = [1,0,2,0]          P₁[E] = [0,3,0,4]
                                      ↓  reduce-scatter(SUM)  ↓
按位置收到求和结果            Y[A–D]                     Y[E–H]，其中 Y[E] = [1,3,2,4]
                                      ↓  各算本地四行         ↓
归一化完成                    U[A–D]                     U[E–H]，其中 U[E] 已完整
                                      ↓  all-gather           ↓
下一次 TP 投影读取输入        U[A–H]                     U[A–H]
```

**第一次通信解决“特征值还缺一份贡献”。** rank 1 原有的 `[0,3,0,4]` 只是 E 的局部贡献。两卡逐坐标求和，再按序列交付结果，rank 1 才能拿 `[1,3,2,4]` 进入 §2.1。在 Megatron 的 `RowParallelLinear.forward` 里，`output_parallel` 就是本卡的局部贡献。[下投影的通信分支][reduce]

```python
output_ = reduce_scatter_to_sequence_parallel_region(
    output_parallel, group=self.tp_group
)
```

**第二次通信解决“下一次投影还缺几行输入”。** rank 0 持有下一次投影的一份权重，轮到它给 E 计算自己的通道时，需要读到 `U[E]`。因此两卡各提供四行归一化结果，沿序列维收齐八行。这一步保留各行的数值和顺序。[上投影前收齐输入][gather]

```python
dist_all_gather_func(all_gather_buffer, input, group=tp_group)
total_input = all_gather_buffer
```

图中数的是通信调用和激活行数。一次 `all-reduce` 本身也可以用规约分片、再收齐分片来实现。在本例中，SP 将逐行 LayerNorm 放到两次通信之间，到下一次投影前才收齐 `U`。

</details>

<details>
<summary>源码回查 · FC1、FC2 与这一段通信有什么关系？</summary>

FC1 是上投影，FC2 是下投影。当前段的两份贡献来自上一个 MLP 的 FC2；收齐的八行可以交给下一次列并行投影。若要复习贡献是怎样算出的，沿用 Step 004 的分块乘法即可：`P₀ = H₀ @ W₀ᵀ`，`P₁ = H₁ @ W₁ᵀ`，两块对相同输出坐标的贡献相加得到 `Y`。[MLP 的投影定义][mlp] · [下投影本地乘法][row]

</details>

---

## 3. 章末 · 回到 E，它在哪一步需要两张卡？

```text
                       普通 TP                         TP + SP
                       rank 0       rank 1              rank 0       rank 1
下投影对 E 的贡献      P₀[E]        P₁[E]               P₀[E]        P₁[E]
求和后持有 E           Y[E]         Y[E]                ·            Y[E]
本地归一化 E           U[E]         U[E]                ·            U[E]
下一次投影读取 E       U[E]         U[E]                U[E]         U[E]
```

两边算出了相同的 `U[E]`。右边只在需要同一行配合两份投影权重时，让两卡都持有它。在中间的 LayerNorm 阶段，一张卡持有一份完整的 E 就够了。

本章沿 Megatron Core 0.19.2 的原生可训练 TP 线性层阅读，取 TP = 2、batch size = 1，数值用于手算。[阅读范围](01-scope.md) · [带读记录](flow.md) · [专题入口](../../README.md)

[mlp]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/mlp.py#L206-L246
[row]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/tensor_parallel/layers.py#L1324-L1350
[reduce]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/tensor_parallel/layers.py#L1351-L1367
[gather]: https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/tensor_parallel/layers.py#L517-L528

**用户**

我们先按照这个方式进行第一波重构，之后再进行对应的修改。
需要在完成完之后，在这边的章节之前给出这里的 Layer Normalization 的计算方式。
以及简单提一下这边的通信源语 overduce 和 reduce scatter。和对应的 allgather 拿到的矩阵分别是什么样子？

**助手**

我会先把确认过的整章稿写入 README，再在目录和章首图之间加一段速查：LayerNorm 沿哪一维计算，以及三种通信完成后，两张卡各自拿到什么矩阵。

已完成 Step 012 的第一轮重构。在目录和章首图之间新增了[读图准备](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/README.md:14)，先给出 LayerNorm 的行均值、行方差和输出公式，再用一张表对照三种通信：

- `all-reduce(SUM)` 后，两卡各拿到完整的 `Y[A–H]`，形状都是 `8 × 4`。
- `reduce-scatter(SUM)` 后，rank 0 拿 `Y[A–D]`，rank 1 拿 `Y[E–H]`，各为 `4 × 4`。
- 两卡分别做完 LayerNorm，再用 `all-gather` 拼接输出行，各自拿到完整的 `U[A–H]`，形状恢复为 `8 × 4`。

[章中](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/README.md:62)保留两个问题：§2.1 用 E 的四个特征算出完整输出，§2.2 追踪两次通信各自交付的矩阵。FC1、FC2 放在可展开的源码对照里。

**用户**

那么这样子其实就非常清楚，为什么这边可以通过 overdue 和 all gather，通过多增加一次通行量，来减少对应层的计算。
一开始是章钟的位置。因为我们已经知道 Layer Normalization 并不需要别的维度的参与，那么就并不需要留整个的所有维度的信息，只需要拿到各自需要的维度的信息就可以了。这里对应的 2.1 就是 Layer Normalization 的计算过程，后续需要拼回去的情况下面，再通过 All Gather 的方式做对应的拼接。
那么这里2.2需要了解的内容是什么呢？

**助手**

我会对照 §2.2 的原图，把这一节要看懂的交接和你已经说清楚的 LayerNorm 计算分开。

§2.1 讲清了**怎么算 E**。§2.2 要看的是 **E 的输入怎样到齐，以及 E 的输出为什么还要交给另一张卡**。你已经说对了后半段的“拼回去”，再沿 E 看两次通信各自缺什么就够了。

| 时刻 | 缺什么？ | 怎样补齐？ |
|---|---|---|
| **LayerNorm 之前** | rank 1 手中的 `[0,3,0,4]` 只是本卡对 E 的贡献。它有四个数，但每个坐标还缺 rank 0 的贡献。 | `reduce-scatter(SUM)` 把两卡对应坐标相加，让负责 E 的 rank 1 得到完整的 `Y[E] = [1,3,2,4]`。这时就能进入 §2.1。 |
| **LayerNorm 之后** | rank 1 已经算完 `U[E]`。现在缺数据的是 **rank 0**：它持有下一次 TP 投影的一份权重，却没有这份权重需要读取的 E。 | `all-gather` 把 `U[A–D]` 和 `U[E–H]` 按行拼回。两卡都能读到 `U[E]`，它的数值保持不变。 |

你说的“只留各自需要的维度”，更准确地说是**只留各自负责的 token 行，每一行的隐藏特征仍然完整**。还有一个用词值得分清：这里从一次 `all-reduce` 调用变成了 `reduce-scatter` 和 `all-gather` 两次调用；调用次数增加，不等于传输的总字节数必然增加。

读完 §2.2，能说明这句话就够了：**第一次通信把 E 的值算完整；第二次通信让已经完整的 E 出现在下一次投影需要它的两张卡上。**

**用户**

那么，是否应该有一种更加清晰的方式来表达呢？
这边 2.2 有什么比较好的重构提案？

**助手**

我会在终端预览一版 §2.2，把两次通信各自缺什么、实际交付什么画在同一张图里，等你确认后再改正文。

我建议把 §2.2 的标题改成 **「同一个 E，为什么前一次要加，后一次只要拼？」**。章首已经讲过每卡有几行，§2.1 已经算过 LayerNorm。到了 §2.2，直接让读者看到两次通信搬的是不同状态的 E。下面是正文候选稿。

### 2.2　同一个 E，为什么前一次要加，后一次只要拼？

先问一句：**眼前缺的是 E 的一部分数值，还是缺已经算好的 E 这一整行？** 顺着右列读到 LayerNorm，再跟着结果回到左列。

```text
                              rank 0                         rank 1
① 下投影刚算完                P₀[E] = [1,0,2,0]              P₁[E] = [0,3,0,4]
                              两边都有四个数，各自只算了每个坐标的一部分
                                         │
                              reduce-scatter(SUM) · 对应坐标相加，按行交付
                                         ↓
② 完整输入 Y 在哪？           持有 Y[A–D]                    持有 Y[E–H]
                                                            Y[E] = [1,3,2,4]
                                                                 ↓
③ 本地 LayerNorm              算完 U[A–D]                    算完 U[E–H]
                                                            U[E] ≈ [−1.34,0.45,−0.45,1.34]
                                         │
                              all-gather · 按行拼接，保留每行数值
                                         ↓
④ 下一次 TP 投影前            持有 U[A–H]                    持有 U[A–H]
                              现在也能读 U[E]                仍能读到同一行 U[E]
```

**① → ②，缺的是贡献。** 只看 E 的第一个特征：rank 0 算出 1，rank 1 算出 0，完整值要算 `1 + 0 = 1`。其余三个坐标也这样相加。E 位于后四行，所以 `reduce-scatter` 把完整的 `Y[E]` 交给 rank 1。它现在可以直接做 §2.1 的计算。

**③ → ④，缺的是输入行。** 此时 E 的第一个输出特征已经是 −1.34。rank 0 要用自己的投影权重处理 E，需要读到这个 −1.34。`all-gather` 把 rank 1 的后四行接到 rank 0 的前四行后面，两卡得到同样的八行。传过去的 −1.34 仍然是 −1.34。

<details>
<summary>对照 Megatron 源码：图里的两次交接在哪里？</summary>

① → ② 在下投影的 `RowParallelLinear.forward` 中执行。`output_parallel` 是当前卡对所有位置的局部贡献。[规约并按行分片](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/tensor_parallel/layers.py#L1351-L1367)

```python
output_ = reduce_scatter_to_sequence_parallel_region(
    output_parallel, group=self.tp_group
)
```

③ → ④ 在下一次列并行投影的乘法前执行。`input` 是本卡已经归一化的四行，`total_input` 是投影权重要读取的八行。[收齐投影输入](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/tensor_parallel/layers.py#L517-L528)

```python
dist_all_gather_func(all_gather_buffer, input, group=tp_group)
total_input = all_gather_buffer
```

</details>

这版最重要的改动是让你能**用一个坐标验证通信做了什么**：第一次看见 `1 + 0` 产生完整值，第二次看见 `−1.34` 原样出现在另一张卡。

**用户**

好的 那么就按照这个方法重构吧

**助手**

我会用刚确认的候选稿替换 Step 012 的 §2.2，同步目录标题，并核对图里的两个数值与 §2.1 的例子一致。

已按确认稿重构 [Step 012 的 §2.2](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/README.md:115)，并同步更新目录。新图跟着 E 的第一个坐标走完两次通信：`reduce-scatter` 将两份贡献相加得到 `1`，LayerNorm 将它变为约 `−1.34`，随后 `all-gather` 把含有这个值的完整输出行交给两张卡。对应的 Megatron 源码放在图下，默认折叠。

**用户**

我是否可以理解为，TensorParallel 和当前的 SequenceParallel 比较重要的区别是，TensorParallel 切割了对应的一部分模型，所以在之后需要修改这一部分矩阵参数的时候会麻烦一点？
但是，Sequence Parallel 更多是针对于特定层，例如 Layer Normalization。它更多只涉及计算，并不需要存储特定的值。也就是说，Layer Normalization 本身并不需要特定的 weight matrix，更多的只是一个 Python function，用来处理归一化这个问题？

**助手**

我会用同一个 E 把权重分片、LayerNorm 的参数和按位置保存的激活分清楚，并把这次澄清记进 Flow。

你的方向对：**TP 在投影层切权重矩阵，Megatron 的 SP 在 LayerNorm 这类逐位置运算的区段切激活张量。** 两者可以用在同一个 TP 组里。再把“存什么、更新什么”分开，就更准确了。

| 在本章的例子里 | 每个 rank 存什么？ | 训练时更新什么？ |
|---|---|---|
| TP 的线性投影 | 大权重矩阵的一块，如 `W₀` 或 `W₁` | 每个 rank 用对应分片的梯度更新自己的权重块。 |
| 开启 SP 的 LayerNorm | 本卡负责的激活行，如 rank 1 的 E–H；标准可学习 LayerNorm 还持有完整的缩放向量 `γ` 和平移向量 `β` | 两卡处理不同位置，对同一组 `γ、β` 各自产生梯度贡献。训练时需要汇总这些贡献，让两份参数保持一致。 |

所以，“TP 更新起来麻烦一点”没有抓到主要区别。Step 004 的 TP 分片各自对应不同的权重坐标，优化器可以在本地更新那一块；需要通信的是被拆开的计算结果或梯度贡献。

你说 LayerNorm 像一个函数，**如果指的是怎么算均值和方差，这个理解是对的**。拿 E 的第 j 个特征看，一次 LayerNorm 有两步：

```text
按本行统计量归一化     z[E,j] = (Y[E,j] − μ_E) / √(σ²_E + ε)
按特征缩放和平移       U[E,j] = γ[j] × z[E,j] + β[j]
```

第一步只读 E 的完整一行。第二步通常有可学习参数，但每个特征只用自己的 `γ[j]` 和 `β[j]`。因此隐藏宽度为 4 时，标准 LayerNorm 只有 **4 个缩放值和 4 个平移值**，用不到投影层那样混合不同特征的大矩阵。只有显式关闭可学习的缩放和平移时，它才是完全无可训练参数的归一化运算。

**SP 省下的是重复保存、重复处理的激活。** rank 1 仍要持有 E 的完整输入行，才能算出 `U[E]`；它可以省掉的是 A–D 那四行。

**用户**

好的，那么目前我们是否已经对 Megatron 的 6D 冰晶进行了全面且完整的处理了？

**助手**

我会核对阅读路线和各步的实际范围，再区分两个问题：六种机制是否都讲到了，以及哪些训练过程还没有串起来。

**按这一轮的目标，六种并行机制的第一遍原理阅读可以收束了。** 如果“全面且完整”指能沿 Megatron 源码追完六种机制组合后的一次训练更新，目前还差组合与反向这两部分。[当前阅读路线](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/README.md)

“6D”这个叫法也值得说准：我们读了 **TP、DP、PP、CP、EP、SP 六种机制**。其中 SP 复用 TP 组里的 rank，改变激活张量按位置存放的方式。比如已有两张 TP 卡，打开 SP 后仍然是这两张卡。稠密层和专家层也会在同一批进程上建立各自的分组，所以计算 GPU 数量时，不能把六个名称直接当作六个因子相乘。[Megatron 并行组的 16 rank 示例](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/05-expert-parallel/README.md)

| 机制 | 这轮实际讲到了哪里 |
|---|---|
| TP · Step 004 | 同一层的权重怎样切，两卡怎样合成完整输出。 |
| DP · Step 005–006 | 不同样本对同一权重分片的梯度怎样同步，梯度桶何时通信。 |
| PP · Step 007–008 | 微批怎样跨层传激活、回传梯度，AFAB 与 1F1B 怎样调度。 |
| CP · Step 009–010 | Ring Attention 前向怎样合并各块，反向怎样把 Q、K、V 的梯度归位。 |
| EP · Step 011 | MoE **前向**怎样选专家、分发、计算并把贡献加回原 token。 |
| SP · Step 012 | **前向**怎样按序列保存激活、逐行做 LayerNorm，再为下一次 TP 投影收齐。 |

**接下来最有价值的是串一次训练更新。** 沿一个含 MoE 的 Transformer 层，先看同一批 rank 在稠密层和专家层分别属于哪些组，再从 loss 往回追三类参数：TP 切开的投影权重、SP 下两卡共享的 LayerNorm 参数、以及被选中专家的权重。对每一类都回答同一个问题：**这份梯度来自哪张卡，在哪个组汇总，最后谁调用优化器更新它？**

这样既能把前十二步接成一个整体，也会自然暴露要补读的具体源码。现有记录覆盖了六种机制的主线，尚未记录一次全组合训练的实测闭环。

## 发布到 Repo Reading 与 GitHub Pages

**用户**

那么看一下把这一部分更新的内容放进 commit 并 push 到 GitHub 上。
同时更新 GitHub 页面的信息，同时在本地打开对应的页面，查看当前的 Pikatron 部分是否正确更新到了 Repo Reading 当中。

**助手**

我会用 `smart-commit` 核对 Picotron 这轮要提交的改动，再检查 Repo Reading 的网页入口。提交和推送后，我会打开本地页面，并核对 GitHub Pages 上的实际内容。

现有网页只接入了 Picotron 的 Step 001–002，GitHub Pages 实际从 `gh-pages` 分支发布。我会让 Repo Reading 入口直接链接 Picotron，补齐 Step 003–012 的网页，并用普通提交更新发布分支。

本地浏览器已打开 Repo Reading 和 Picotron。12 个章节链接都通过了检查，Step 011 和 012 的正文也已核对。两个分支都已推送，GitHub Pages 正在构建，我会等线上页面可访问后再确认。

Picotron 已发布到 Repo Reading。本地浏览器已打开对应页面，线上也已逐一验证 **Step 001–012** 都能从 Picotron 目录进入，并核对了 Step 011 的专家并行和 Step 012 的序列并行正文。

- 线上：[Repo Reading](https://dextermayhewjd.github.io/projects/source-reading/) → [Picotron](https://dextermayhewjd.github.io/projects/picotron/) → [Step 012 · Sequence Parallel](https://dextermayhewjd.github.io/projects/picotron/step-012/)
- 本地：[Repo Reading](http://127.0.0.1:1313/projects/source-reading/) → [Picotron](http://127.0.0.1:1313/projects/picotron/)
- GitHub：[内容提交 `5e10ae9b`](https://github.com/dextermayhewjd/dextermayhewjd.github.io/commit/5e10ae9b) · [网页发布 `b13499b2`](https://github.com/dextermayhewjd/dextermayhewjd.github.io/commit/b13499b2) · [部署成功记录](https://github.com/dextermayhewjd/dextermayhewjd.github.io/actions/runs/46830585581)

## 网页目录按训练基础与并行训练分组

**用户**

能否做到重新处理一下，这边的每个 step bug 应该属于哪一个 folder？
我指的是对应网页版的排布。因为 Step 3 的部分更多的是 Training Basic Parallel，是从 Step 4 到 Step 12。但是下面的数据并行、流水线并行、上下文并行、专家并行和序列并行，应该是基于 Parallel Training 下面的子文件夹。

**助手**

我会先看 Picotron 网页目录和侧栏怎样生成，再按本地学习目录调整层级，让 Step 001–003 归入训练基础，Step 004–012 归入并行训练下的各个专题。

本地已验证新的目录树。打开 Step 006 时，桌面和移动侧栏都会展开「并行训练 → 数据并行」。12 个旧章节地址也都能跳转到对应的新位置。现在同步到 GitHub Pages。

Picotron 网页已按学习层级重新分组。**Step 003「数据加载」归入训练基础，并行训练从 Step 004 开始。**

```text
Picotron
├── 训练基础（Training Basics）
│   ├── Step 001 · 建模
│   ├── Step 002 · 进程组
│   └── Step 003 · 数据加载
└── 并行训练（Parallel Training）
    ├── 张量并行 TP   · Step 004
    ├── 数据并行 DP   · Step 005–006
    ├── 流水线并行 PP · Step 007–008
    ├── 上下文并行 CP · Step 009–010
    ├── 专家并行 EP   · Step 011
    └── 序列并行 SP   · Step 012
```

已在本地和 GitHub Pages 核对全部 12 个章节。进入章节时，侧栏会展开所属专题，之前收藏的章节链接也能跳到新位置。[线上 Picotron 目录](https://dextermayhewjd.github.io/projects/picotron/) · [本地 Picotron 目录](http://127.0.0.1:1313/projects/picotron/)

## 2026-12-02 · 首轮收束后的原生 Megatron 与 Agent 框架阅读方案

**用户**

看一下吧，我们记得我们之前已经把这里的 Pictron 的部分全部给读完了，对吧？但是，我们遇到的一个问题是：如果我们需要掌握原生 Megatron 的所有内容，我们需要如何去阅读或构建关于这里 Megatron 的部分的内容？以及我们之前阅读 Slime 是通过某一条具体流程去读 Slime，如果我们想要通过一个骨架去读 Slime 的话，我们需要如何去阅读？

并且如果我们的主要目标是看
2.熟悉大模型与 Agent 相关应用技术，理解模型调用、工具调用、上下文管理、任务执行、日志 Trace 和结果评估等核心链路；
这里的这些部分，我们是否需要从 SLIME 或者 DREADSET 提取一些通用的信息、内容，或者关键的一些节点和知识呢？

请给出一个你比较具体的方案，或者说你想说的内容

**助手**

我会先核对 Slime 的阅读路线、已读记录和你提到的项目名称，再用 `repo-reading-scope` 和 `repo-reading-order` 两个 skill，把原生 Megatron、Slime 骨架和岗位里的六条链路分别落到具体的源码入口上。

在 Picotron 的 Step 012 里找到了上次的收束记录。六种并行机制已经走过第一遍，当时留下的问题是组合后的反向与参数更新。Slime 也已有整轮训练骨架。接下来我会核对两处最影响方案的交接：Slime 在哪里进入 Megatron，以及工具执行和模型请求在 Agent 任务里分别由谁负责。

**对，按我们当时定的范围，Picotron 这一轮已经读完，可以收束。** Step 001–008 走完官方教程，Step 009–010 补了 Picotron 主仓的上下文并行前向与反向，Step 011–012 借原生 Megatron 补了专家并行和序列并行的前向。最后一次讨论明确留下了一个问题：**这些机制组合起来以后，一份梯度从哪张卡产生，在哪个进程组汇总，最后谁更新参数？** 这正好可以作为原生 Megatron 专题的起点。[Picotron 阅读目录](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/README.md) · [Step 012 当时的收束记录](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/flow.md:902)

你说的 DREADSET，我按之前一起读的 **Dressage** 理解。针对你贴的岗位第 2 条，我建议优先做一件事：**把 Slime 和 Dressage 已读过的材料，整理成一份可以脱离仓库名称讲清楚的 Agent 任务案例。** 原生 Megatron 单列为分布式训练专题。两条线在“Agent 轨迹变成训练批次”那里接起来，学习上可以分别推进。

## 一、用骨架读 Slime，从已读的 Step 017 往里看

之前跟的是“一道代码题怎样做完”。现在换一个观察位置：**站在 `train.py::train`，看这一轮训练需要谁交付什么，再把那道代码题放回生成环节。** 你之前已经连贯复述过 Step 017，可以直接复用它的骨架。[Step 017 的整体位置与骨架](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/slime/topics/04-training-data-updates/steps/step-017-generation-training-loop/01-scope.md:35)

| 站在哪一层看 | 正常路径上发生什么 | 读到哪里就可以返回上一层 |
|---|---|---|
| **一轮训练** · `train` | `RolloutManager.generate` 交回数据引用 → actor 训练 → 登记本批已消费 → 暂停接纳并发布新权重 → 按条件恢复、评估 | 能指出这一轮用哪批数据、下一轮生成用哪版权重。[训练主循环](/home/hongshi/projects/slime/train.py:46) |
| **一个 rollout 批次** · `RolloutManager._generate` | 取得本批生成结果 → `BatchBuilder.convert` 转成训练字段 → `split_by_dp` 按训练侧的 DP 布局交付 | 能说明单题交出的 `Sample` 怎样成为上层收到的数据引用。[批次生成与转换](/home/hongshi/projects/slime/slime/ray/rollout.py:335) |
| **一次任务尝试** · Coding Agent 的 `_generate` | 开会话、准备工作区 → Harness 启动 CLI → CLI 运行期间调用模型与工具 → 提取补丁、独立评测 → 训练路径将轨迹和奖励整理成样本 | 能指出谁执行了任务、谁看到了模型交互、谁给出了分数。[单题编排](/home/hongshi/projects/slime/examples/coding_agent_rl/generate.py:254) |

读法是**先在一层把交接顺序走通，再选一个节点下钻**。例如，问“工具结果怎么进入下一轮模型输入”，就进入第三层；问“这些回复怎么参与参数更新”，才从第二层进入训练后端。两边真正共用的源码入口是 `get_forward_backward_func()`：Slime 的 `train_one_step` 把自己的批次和 loss 计算交给 Megatron 的前后向调度。这里就是跨仓库阅读时可以准确落脚的位置。[Slime 调用 Megatron 的位置](/home/hongshi/projects/slime/slime/backends/megatron_utils/model.py:668)

## 二、岗位里的六项能力，应该从 Slime 和 Dressage 提取什么

建议以**一次 SWE 代码修复尝试**串起六项。Slime 能从工作区跟到补丁和评分。Dressage 提供另一个视角：接入黑盒 Agent 时，CLI 输出记录程序报告的事件，模型代理记录请求与回复。两边对照的是同一个问题，各自的运行证据按尝试归属。[Slime 单题阅读索引](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/slime/topics/01-coding-agent-rl/README.md) · [Dressage 的两条观察通道](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/dressage/references/cli-output-and-model-api.md)

| 岗位节点 | 应当能够独立回答的问题 | 最合适的源码或证据 |
|---|---|---|
| 模型调用 | 一次请求带了哪些消息、工具定义和采样参数？返回内容怎样还给 Agent？ | Slime 的 `BaseAdapter._run_turn` 能看到从请求翻译、调用 SGLang 到记录本轮、返回 CLI 的全过程。[一次模型请求](/home/hongshi/projects/slime/slime/agent/adapters/common.py:387) |
| 工具调用 | 谁提出动作，谁真正执行，执行结果怎样回到 Agent？ | Coding Agent 把循环交给外部 CLI。Slime 自带的 tau-bench 例子把它摊开了：模型输出 → 解析成 `Action` → `env.step(action)` → 工具观察写回消息。[显式工具循环](/home/hongshi/projects/slime/examples/tau-bench/trainable_agents.py:177) |
| 上下文管理 | 第二次请求比第一次多了什么？历史被压缩或改写后，怎样知道模型当时实际看到了什么？ | 先对照连续两次请求的 `messages`，再看 Slime 的 `TrajectoryManager.record_turn` 和 Dressage 按会话取回的轨迹段。用于当前推理的上下文、事后保存的轨迹、交给训练的样本各有用途。[Slime 轨迹](/home/hongshi/projects/slime/slime/agent/trajectory.py:381) · [Dressage 轨迹收尾](/home/hongshi/projects/Dressage/dressage/rollout/generate/blackbox_dispatch.py:301) |
| 任务执行 | 一道题怎样成为一次有身份、有工作区、有结束状态的尝试？谁取回产物，谁清理环境？ | 对照 Slime 的会话、沙箱和 Harness，与 Dressage 原生 `blackbox_dispatch.generate` 的环境领取、Agent 执行和清理。[Dressage 单任务主线](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/dressage/topics/01-native-agent-rollout/README.md) |
| 日志与 Trace | 同一次尝试卡在模型、工具还是评测？各自有什么证据？ | Slime 的 `agent_run`、`agent_model_turn`、`evaluation` 给出阶段与耗时；Dressage 的 CLI stdout 和代理记录补充程序事件、请求内容。此前 Step 014 暂缓，这次可以只关联一条任务时间线。[Slime Trace 入口](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/slime/topics/03-trace-diagnostics/README.md) |
| 结果评估 | Agent 正常退出后，凭什么判定题目做对了？一个任务导出多个轨迹段时，成功率按什么计数？ | Slime 从工作区提取 diff，独立评测得到 `reward` 和 `applied_cleanly`。Dressage 能把同一会话的多个 segment 展开为多个 Sample，评估汇总要保留原任务和尝试的归属。[补丁评测](/home/hongshi/projects/slime/examples/coding_agent_rl/swe.py:290) · [分段转样本](/home/hongshi/projects/Dressage/dressage/rollout/multi_segment.py:118) |

**第一个具体阅读单元，我选 `TrainableAgentMixin.asolve`。** 只跟一个“调用工具后任务还没结束”的回合：看第一次模型请求，看 `env.step` 返回的 observation，再回到循环顶部看第二次请求。能指出工具输出在哪一步成为下一轮输入，就可以停。随后回看熟悉的 Coding Agent，问同一个问题：循环藏进 CLI 后，框架还能从哪里观察这次交接？这样就能带着一段看得见的交接，回到之前读过的黑盒路径。[工具结果写回的位置](/home/hongshi/projects/slime/examples/tau-bench/trainable_agents.py:302)

这一专题最终值得留下的是**一份可以复盘的任务记录**：题目和尝试身份、两轮实际请求、中间一次工具动作与结果、阶段耗时、最终产物、评分依据。优先复用已有运行产物；只有测试样例的字段就标明来源。一个具体的验收问题是：“CLI 退出码为 0，但 reward 为 0，我到哪里查是没有产生有效补丁、补丁没有成功应用，还是测试没有通过？”能拿同一次尝试的证据回答它，六项能力就接在了一起。

## 三、原生 Megatron，按一次参数更新构建独立专题

我建议沿用 Picotron 对照过的 **Megatron Core 0.19.2，提交 `4b4acac9`**。本机 `Megatron-LM` 当前 HEAD 是 `b5af8407`，下面的入口按 NVIDIA 固定提交核对。材料建议放在与 Picotron 并列的 `00-repo-reading/repositories/megatron/`。章首都标明正在读哪一层：Megatron-LM 的训练程序负责组织整次运行，Megatron Core 提供模型、并行、调度和优化器组件。[NVIDIA 对项目组成的说明](https://raw.githubusercontent.com/NVIDIA/Megatron-LM/4b4acac9a1d28ea6829c8d4f566d75698a21249d/README.md)

| 建议顺序 | 从哪里开始 | 本章交付什么认识 |
|---|---|---|
| 1. 一次最小更新 | 官方 `run_simple_mcore_train_loop.py` 用 TP=2、PP=1，显式调用前后向调度、`finalize_model_grads`、`optim.step()` | 跟一个微批指出 loss 在哪里形成、梯度何时就绪、哪一句改变参数。[官方小训练循环](https://raw.githubusercontent.com/NVIDIA/Megatron-LM/4b4acac9a1d28ea6829c8d4f566d75698a21249d/examples/run_simple_mcore_train_loop.py) |
| 2. 正式 GPT 预训练 | `pretrain_gpt.py → pretrain → train → train_step` | 把数据迭代器、模型构建、微批、loss 和优化器放回正式程序，画出与小循环对应的五个位置。[GPT 入口](https://raw.githubusercontent.com/NVIDIA/Megatron-LM/4b4acac9a1d28ea6829c8d4f566d75698a21249d/pretrain_gpt.py) · [训练驱动](https://raw.githubusercontent.com/NVIDIA/Megatron-LM/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/training/training.py) |
| 3. 组合并行与反向 | 从熟悉的稠密 MLP 开始，打开 SP，再换成 MoE 层；用 PP 跟微批、用 CP 跟序列分片 | 给 **TP 投影权重、SP 下的 LayerNorm 参数、一个专家的权重**各画一条梯度路径，标出持有者、通信组和更新者。这一章直接续上 Picotron 留下的问题。[梯度收尾源码](https://raw.githubusercontent.com/NVIDIA/Megatron-LM/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/distributed/finalize_model_grads.py) |
| 4. 规模化训练与恢复 | 从同一次更新伸到梯度桶、分布式优化器、混合精度、通信重叠和分片 checkpoint | 解释换一种配置后参数、梯度、优化器状态各在哪里；恢复训练时还要恢复哪些状态。用一次保存和续跑验证恢复边界。 |
| 5. 整仓能力覆盖 | 对固定版本的模型家族、数据与 tokenizer、推理、后训练、性能工具及测试逐项建索引 | 每项从一个真实入口追到可观察的输出或副作用，再选相应例子或测试验证。推理等具有独立入口的能力单开任务线。按版本记录已定位、已读、已验证与剩余缺口。 |

所以，**如果现在优先准备岗位第 2 条，就先读透“一次工具调用怎样进入下一次模型请求”，再用 Slime 和 Dressage 还原一份有 Trace、有产物、有评分的任务。** 如果下一轮专攻原生 Megatron，第一章就从官方小循环里相邻的 `finalize_model_grads` 和 `optim.step()` 开始。
