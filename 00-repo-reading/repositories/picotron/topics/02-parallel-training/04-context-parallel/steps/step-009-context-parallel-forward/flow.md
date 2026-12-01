# 上下文并行 · 带读记录

## 从数据切片进入基础 CP

**用户**

我们需要看一下 Picatron 主仓的 context parallel 具体是如何实现的？
在确定基础 Context Parallel 之后，我们再考虑 Expert Parallel，从而完成对 5D 并行的最终理解？

**助手 · 进度**

我会沿 Picotron 主仓追一条实际路径：两个 CP rank 怎样拿到同一条序列的不同片段，模型在哪里切到 Ring Attention，以及反向后参数梯度由哪个组同步。这样也能说清楚，后续加入 EP 时还缺哪一块。

**助手 · 回复**

对，**先沿 Picotron 主仓把基础 CP 读通，再到 Megatron 读 EP**。这条路线能接上已经读过的 TP、DP、PP。最后理解 5D，还要能对着同一个 token 说明：它在哪个 rank、这一层的权重归谁、每次通信传的是什么。

**CP 的第一步，从你熟悉的 Step 003 数据加载开始。** 设 `CP=2`、`TP=DP=PP=1`，一条训练样本是 `A B C D E F G H I`，其中 8 个位置用于预测。两个 CP rank 的 `dp_rank` 相同，因此 sampler 选中同一条样本；随后 `collate_batch` 根据各自的 `cp_rank` 切序列。[样本选择](/home/hongshi/projects/picotron/picotron/data.py:40) · [序列切片](/home/hongshi/projects/picotron/picotron/data.py:102)

```text
CP rank    input_ids    target_ids    position_ids
0          A B C D      B C D E       0 1 2 3
1          E F G H      F G H I       4 5 6 7
```

**盯住边界上的 D 和 E。** rank 0 的 D 要预测 E，所以 E 出现在 rank 0 的目标里。rank 1 的 E 要预测 F，而计算 E 的隐藏状态时又需要看到 A～D。这是两个不同的交接：目标 E 在切数据时已经取到；前半段的上下文则要等注意力层交换 K/V 才能用上。

接下来沿这条样本读三处就够了：

1. **CP 前向。** 模型进入 `RingAttentionFunc.forward`。rank 1 的 Q 留在本地，K/V 块沿 CP 组传递。跟住 E，看到它怎样把本地块和 A～D 那一块的注意力结果合并。[模型调用点](/home/hongshi/projects/picotron/picotron/model.py:148) · [环形前向](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:20)
2. **CP 反向与更新。** 先区分注意力输入的 `dQ/dK/dV` 和模型参数的梯度。这里有一个值得保留的源码问题：在固定版本 `59714b1b` 中，梯度桶使用 `cp_dp_group`，但训练入口只在 `dp_world_size > 1` 时安装它。因此，`CP=2, DP=1` 很适合读切片和注意力；这个配置下权重更新是否与单卡等价，还需单独验证。[注意力反向](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:54) · [训练入口](/home/hongshi/projects/picotron/train.py:187) · [梯度桶使用的组](/home/hongshi/projects/picotron/picotron/data_parallel/data_parallel.py:83)
3. **再进入 EP。** 继续跟住 E，不过观察位置换到 MoE 层：router 选了哪些专家，E 的隐藏向量发往哪些 rank，专家输出怎样回到 E 原来的位置。Picotron 这个版本使用稠密 MLP，这一段沿 Megatron 的 MoE 实现读。[Picotron 的 DecoderLayer](/home/hongshi/projects/picotron/picotron/model.py:214) · [已有 EP 专题](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/05-expert-parallel/README.md)

**当前最自然的下一问是：rank 1 已经拿到 E，怎样用本地的 Q_E 和远端 A～D 的 K/V，算出与完整因果注意力等价的输出？** 这就是读 Ring Attention 源码的具体目标。

## CP 开章前评审步骤 README 的写作 skill（方案预览）

**用户**

好的，我们来看一下。我们现在需要看一下这里的 context parallel。在进行 context parallel 之前，我们是否需要更新一下对于当前每一个 step 里面的 readme 的生成方式？需要考虑修改一下当前的 skill，能够在 terminal 中展示下当前的 skills，并且按照你对 Codex 的理解，来看一下哪些 skills 这个 skill 应该在哪些地方能够得到提升和补充？

**助手 · 进度**

我会先在终端列出当前与步骤 README 有关的 skills，再用 Step 008 已确认的目录、图和预览流程逐项对照。这一轮先给修改方案，暂不改 skill 文件。

我会按 skill-creator 的写法区分两类内容：哪些规则应写进 `SKILL.md`，哪些只需用 Step 008 做参考样例。这样写 CP 时能复用章节结构，也能按问题选择图形。

**助手 · 回复与终端预览**

**值得在 CP 开章之前更新一次，优先改 `repo-reading-chapter-flow`。** 它已经负责连续章节的章首、局部图和章末；Step 008 新积累的是“怎样让读者快速找到问题、读懂机制图、确认预览稿”。这些经验适合补进现有 skill。此次先给评审稿。

**当前仓库里的 skills**

```text
仓库 .agents/skills/                         在步骤 README 中的职责
├─ repo-reading-chapter-flow                 主写作 skill：导言、章首、章中、章末
├─ repo-reading-scope                        确定本步问题、源码入口和停止位置
├─ repo-reading-order                        推荐下一处阅读入口
├─ repo-reading-short-term-memory            记录单函数认识
├─ repo-reading-memory                       维护跨步骤的认识与继承
├─ repo-reading-task-flow                    编写读后的 05-task-flow.md
├─ learn-kubernetes-step                     Kubernetes 专用章节写法
├─ python-syntax-learning                    Python 语法教学
└─ dependency-upgrade-review                 依赖升级审查
```

**建议的修改位置**

```text
repo-reading-chapter-flow/SKILL.md           建议修改的位置
├─ description                              明确触发场景：创建或重构连续阅读 step 的 README
├─ §3 章首之前                              导言 → 本章阅读目录 → 章首图
├─ §4 接续上一章                            区分“继续追同一对象”和“沿用同一例子，切换并行机制”
├─ §5 局部图                                按问题选图，标清时间、rank、通信对象及本地状态
├─ §6 章末                                  将本章新增的交接放回完整任务，保留可观察结果
└─ 预览与核对                               终端和回复展示同一候选稿，写入时保留已确认格式
```

最值得改的是下面三处。

1. **让 Codex 知道“什么时候选这个 skill”。** 现有描述重点是读者难以定位函数的系统职责。建议改成：“创建或重构连续源码阅读步骤的 README 时使用。沿上一章的交接组织导言、阅读目录、章中局部图和章末累计图，适用于项目调用链和并行机制教学。”只问某个函数时沿用普通带读；明确要求写一章、重构图或整理目录时，就能准确选中它。[当前 skill](/home/hongshi/projects/dextermayhewjd.github.io/.agents/skills/repo-reading-chapter-flow/SKILL.md)
2. **把“继承上一章”写得更准确。** 从 Kubernetes 的 Pod 创建接到调度，原样继承对象和交接图很有效。从 Picotron 的 PP 切到 CP，最该继承的是同一条样本和一次训练更新。CP 的章首应让读者看到 A～I 怎样分到两个 rank，随后沿 `E` 的 Q 追 K/V。直接复制上一章的 14 格 PP 时间轴，读者仍然看不见 CP 切了什么。
3. **把预览到落盘的格式核对写成可执行动作。** 用户要求预览时，打印目标位置和完整候选内容，回复中也显示同一份。确认后从这份候选稿写入；`text` 围栏、换行、列顺序和编号逐项核对。Step 008 的 §2.3 曾把确认的等宽文本误写成 Markdown 表格，这条检查正好能抓住它。Kubernetes 专用 skill 已有“终端展示后确认”的做法，可以复用。[Kubernetes 章节 skill](/home/hongshi/projects/dextermayhewjd.github.io/.agents/skills/learn-kubernetes-step/SKILL.md)

**规则放正文，样例放参考。** 通用 skill 里保留选图原则：看并发用时间轴，看数据切片用前后对照，看跨卡传输标清发送方、接收方和张量。再给现有 Step 001 架构样例补一个指向 Step 008 的机制章节参考入口，标出阅读目录、§2.2 的状态图和章末流水线图即可。逐轮交流存 flow 继续由仓库的 AGENTS.md 负责。[Step 008 正文](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/03-pipeline-parallel/steps/step-008-pipeline-parallel-1f1b/README.md) · [仓库记录规则](/home/hongshi/projects/dextermayhewjd.github.io/AGENTS.md:21)

我的建议是**先更新这一处通用写作 skill，用 CP 的第一节试写验证**。验证时只问三个具体问题：目录能否直接找到“两个 rank 各拿哪些 token”？图里能否指出 D 的目标为什么是 E？终端确认的图写进 README 后，格式是否一致？

## 更新章节写作 skill

**用户**

好的，那么修改一下这边的 Ripple Reading Chapter Flow 吧。
但同样需要显示当前部分具体长什么样，以及打算修改的部分长什么样。

**助手 · 进度**

我会用 skill-creator 的写法修改 `repo-reading-chapter-flow`。先在终端逐处打印旧文和拟写入的新文，再按刚确认的方案落盘，并用 Step 008 和 CP 切片两个例子核对规则。

**终端旧文与新文**

```diff
diff --git a/.agents/skills/repo-reading-chapter-flow/SKILL.md b/.agents/skills/repo-reading-chapter-flow/SKILL.md
index 74e8e7f..d3b1cdc 100644
--- a/.agents/skills/repo-reading-chapter-flow/SKILL.md
+++ b/.agents/skills/repo-reading-chapter-flow/SKILL.md
@@ -1,6 +1,6 @@
 ---
 name: repo-reading-chapter-flow
-description: 为连续的源码阅读章节组织项目架构图、整条任务路径、本章局部流程和章末累计图。适用于读者能理解局部函数，但难以定位它在系统中的职责，或翻到下一章时认不出上一章交接点的情况。
+description: 创建或重构连续源码阅读步骤的 README 时使用。围绕同一任务组织导言、阅读目录、章首交接、章中局部图和章末累计图，适用于调用链和并行机制的讲解。
 ---
 
 # 连续源码阅读：从项目架构到本章交接
@@ -29,9 +29,11 @@ description: 为连续的源码阅读章节组织项目架构图、整条任务
 
 **导言。** 用一个问题连接上章结果与本章入口。读者已经看到了什么？凭这个结果还能继续追问哪一步？
 
+**本章阅读目录。** 导言之后、第一张图之前列出读者会遇到的问题。多级小节用 `text` 目录树，编号对应实际标题，图名旁点出看哪次交接或哪个状态。短章可用一行阅读顺序。增删、合并小节后同步目录。
+
 **整体位置图。** 复用主 README 的任务全程图，保留入口、组件、方向与最终结果，只移动 `<-- 本章`。标记放在本章实际展开的调用或交接旁。
 
-**章首图一。** 从第二章起，原样复用上一章的章末累计图。组件顺序、箭头和已有编号保持一致。新增标记或说明放在图下。第一章从主题路线选出第一次真实交接，建立最初的局部图。
+**章首图一。** 沿同一条任务链继续时，复用上一章章末图的对象、组件顺序、箭头和编号，在图下指出本章打开哪一处。切换机制时，沿用能说明新问题的样本、张量或训练任务，标明新的参与者和配置。第一章从主题路线选出第一次真实交接。
 
 ## 4. 说明本章怎样接上上一章
 
@@ -41,11 +43,14 @@ description: 为连续的源码阅读章节组织项目架构图、整条任务
 | --- | --- | --- |
 | 打开一个已有调用 | 保留调用和返回，在两者之间展开内部动作。标出从哪里进入、在哪里返回。 | K8s S02 展开 S01 的 Create(obj)，看它怎样写入 etcd，再交回 created Pod。 |
 | 接住一个已有结果 | 指出已保存的字段、已返回的对象或已发生的事件，再画下一位参与者如何取得它。 | K8s S04 接住 S03 已保存的 spec.nodeName，看 kubelet 怎样观察分给本机的 Pod。 |
+| 沿用一个例子，切换机制 | 先交代此前的划分单位，再画本章的划分单位及交接。 | Picotron 从 PP 转入 CP，沿用同一条样本，展示两个 CP rank 各持有哪些输入、目标和全局位置。 |
 
 章节编号表示阅读次序。运行时间由真实调用决定。如果下一章要回头打开前一章画过的函数，把下一章标在那个调用内部。若两个观察者从同一份已保存状态获得更新，避免暗示两者必然先后收到。
 
 ## 5. 局部图让人直接看出变化
 
+- 先按阅读问题选图。比较数据切片时并列切分前后及各 rank 的持有内容；查看多个参与者的等待与交替时共用一条时间轴；查看跨进程传输时在箭头旁标出发送方、接收方及张量。
+- 等宽状态图把短编号和状态列放在左侧，中文动作说明放在末列。标明每行的观察时刻、计数单位，区分队列中的记录、正在计算的对象和已完成的结果。
 - 图二保留上一章的交接点，只展开回答本章问题所需的角色和消息。旧流程太宽时，在被收起的位置写一行摘要，让读者看出“谁与谁交互，留下了什么结果”。
 - 当图二的一段仍然难懂，再用图三放大。图三保留局部阅读顺序，章末只保留以后还需要引用的交接。
 - 箭头写发送的对象、请求或返回值；组件自己的判断写在泳道内。已有编号只有在帮助跨图定位时才沿用。新角色可在列名标一次 [NEW]。
@@ -58,11 +63,17 @@ description: 为连续的源码阅读章节组织项目架构图、整条任务
 
 累计图接回主题入口，保留本章真正新增的交接和可观察结果。图后用一句话指出下一章从哪个调用、字段或返回对象接续。将实际提问、纠正和仍不清楚的地方写进本步 flow.md。
 
-章末累计图与章首基线使用相同的布局、外部交接和结果。展开某一格时，把读过的内部结构放回原位置；本章增加一段前置工作时，画在它真正执行的位置，再接回原路径。
+沿同一调用链时，沿用章首布局，把展开过的内部动作放回原交接处。机制章可复用正文中读者最熟悉的图，把新增机制放回完整任务，保留可核对的结果。例如流水线章末用共用时间轴展示跨卡等待，在右侧列出队列峰值，在下方接回本地权重更新。
 
 需要参考“从系列总图逐层进入函数，再把结果接回原图”的首章写法时，参见 [Picotron Step 1 · 从一次训练更新到解码层](references/picotron-step-1.md)。
 
-试读时只检查三件事：
+编写机制章时参见 [Picotron Step 008 · 1F1B](../../../00-repo-reading/repositories/picotron/topics/02-parallel-training/03-pipeline-parallel/steps/step-008-pipeline-parallel-1f1b/README.md)。依次看导言后的目录、§2.2 的时间轴与局部状态图、章末接回训练更新的流水线图。
+
+## 7. 终端预览与写入核对
+
+用户要求先预览时，标出目标文件和插入或替换位置，在终端打印完整候选内容，并在回复中展示同一版本。用户要求比较新旧时，给出受影响片段的原文和拟写入内容。确认后沿用候选稿的代码围栏、换行、列顺序和编号；写入后回读目标段落，对照目录、图例和源码链接。
+
+试读时检查三件事：
 
 1. 遮住函数名，读者还能指出本章在整个任务的哪里吗？
 2. 从章首图翻到局部图，能看出新增了什么、收起了什么吗？
```

**助手 · 回复**

已更新 repo-reading-chapter-flow，终端已逐段展示完整差异。更新了触发描述、章首目录、跨机制接续、选图、章末和预览核对规则，并链接 Step 008。正式文件与预览稿逐字一致，skill 校验通过，两处参考入口均可打开。

## 确认采用终端预览的章节写作规则

**用户**

那么就按照这样子修改

**助手 · 进度**

我会核对当前 skill 文件与上一轮确认的版本，确认修改已经落盘。

**助手 · 回复**

已按确认稿更新 [repo-reading-chapter-flow/SKILL.md](/home/hongshi/projects/dextermayhewjd.github.io/.agents/skills/repo-reading-chapter-flow/SKILL.md)。本轮复核确认，正式文件与终端预览稿逐字一致，skill 校验通过。

## 从序列切片进入 Ring Attention 前向

**用户**

修改完后，我们来阅读一下这边的 context parallel 部分

**助手 · 进度**

我们沿用上一轮的 A～I 样本，直接读 Picotron 主仓的 `RingAttentionFunc.forward`。这次只跟住 rank 1 的 token E，看它怎样用两轮计算得到完整的因果注意力输出。

**助手 · 回复**

这次读 Picotron 主仓上下文并行的第二个问题。**同一条序列被切到两张卡后，rank 1 上的 token E 怎样看到 rank 0 上的 A、B、C、D？**

沿用 CP=2、TP=DP=PP=1。单卡做因果注意力时，E 可以看 A 到 E。切开序列后，E 仍然需要这五个位置。Picotron 让 **E 的查询向量 `Q_E` 留在 rank 1，把另一段的 K 和 V 送过来**。K 用来给各位置打分，V 是按这些分数加权的内容。[模型调用入口](/home/hongshi/projects/picotron/picotron/model.py:151)

```text
            CP rank 0                      CP rank 1                 | 观察位置 E
input       A B C D                        E F G H                   | 同一条序列
step 0      send K/V[A..D] -------------> recv K/V[A..D]            | 为下一轮收块
            recv K/V[E..H] <------------- send K/V[E..H]            | 反方向也发送
            local attention                Q_E @ K[E..H]ᵀ            | 同轮用本地块，E 只看 E
step 1      skip K/V[E..H]                 Q_E @ K[A..D]ᵀ            | E 再看 A、B、C、D
return                                     out_E                     | 两块合并，结果留在 rank 1
```

**先沿 rank 1 这一列往下读。** 第 0 轮，rank 1 发起 K/V 收发，同时用手里的 E～H 做本地注意力。放大 E 这一行，F、G、H 都在它之后，被因果掩码挡住，所以本轮只贡献 `V_E`。等收发完成，第 1 轮仍然用原来的 `Q_E`，这次手里换成 A～D 的 K/V，四个位置都允许参与。图里只放大了 E，源码一次处理本地 E～H 的全部查询。[两轮循环与因果条件](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:30) · [点对点收发](/home/hongshi/projects/picotron/picotron/context_parallel/cp_communications.py:22)

**两轮怎样还原单卡的结果？** 假设 E 对 A～E 打出的五个分数恰好相同。单卡上每个位置占 1/5。分块后，本地块只有 E，另一块有四个位置，所以合并时应当这样算：

```text
本地块输出    V_E
远端块输出    (V_A + V_B + V_C + V_D) / 4
合并          out_E = (1/5) × 本地块输出 + (4/5) × 远端块输出
```

真实分数通常各不相同，所以源码让每块同时返回 `block_out` 和 `block_lse`。前者是块内加权后的 V，后者记录这块的分数取指数再求和后的对数。有了它，rank 1 就知道每块应占整体多少权重，得到 E 对 A～E 做一次完整注意力的结果。[块内计算](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:112) · [两块合并](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:157)

再回看图里的 `skip` 就能看出因果方向。rank 0 同样收到了 E～H，但它负责的 A～D 全都早于 E，因此整块跳过。**两张卡交换了 K/V，每张卡只为自己持有的 token 算输出。**

## 将序列切片与 Ring Attention 前向整理为专题 README

**用户**

好的，那么现在生成一下这边的 Context Parallel 的 ReadMe 文件。

**助手 · 进度**

我会用 `repo-reading-chapter-flow` 整理上下文并行的专题 README，沿用同一条 A～I 样本，把序列切片、两轮 K/V 收发和 E 的输出接成一条能对照源码阅读的主线。

**助手 · 回复**

已将 [Context Parallel README](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md) 写成完整的前向阅读章节。三张主图都跟着同一个位置 E 走：

- **章首**并排画出两个 rank 的输入、目标和全局位置，说明为什么 rank 1 拿到了目标 F，计算 E 时仍需要 rank 0 的 A～D。
- **章中**沿两轮 Ring Attention 追踪 `Q_E` 和 K/V，用一个五个分数相等的例子说明两个块内输出为什么分别占 1/5 和 4/5。
- **章末**回到训练链，画出 E 的注意力输出怎样留在 rank 1，经过后续模型层得到 logits，再与目标 F 计算交叉熵。

正文的两处代码摘录和源码链接均已核对。反向传播与参数同步保留为下一次阅读入口，CP=2、DP=1 的参数更新等价性仍待验证。

## 从章首的序列切片读到章中的注意力矩阵

**用户**

好的，那么我们现在来看一下这张手图，给出了同样的一个样例：Lit token 样例。从 A 到 I，如果从中间切分的话，每一个 rank 能拿到多少。
传统的 Attention 并行，能够做到的是在同一张卡上做对应的计算。那么问题变成了：在已知的情况下，如果把这个 Context 切成两份，接下来应该怎么看？
那么这里的“章中”部分的内容，我们要怎么理解？

**助手 · 进度**

我会沿用章首的 A～I，把单卡注意力矩阵按两个 rank 的位置切成四块。这样可以从同一张图读出章中三节各自解决的问题。

**助手 · 回复**

从章首往章中走，先对比边界上的 **D 和 E**。rank 0 负责 D，计算 D 的注意力需要 A～D，四个位置都在本地。rank 1 负责 E，计算 E 的注意力需要 A～E，可它手里只有 E～H。**章中要解决的就是这个缺口：E 的输出归 rank 1，计算这个输出所需的上下文却跨了两张卡。**

把单卡上一个注意力头的计算画出来。**行**表示给哪个位置算输出，**列**表示这个位置可以看谁。I 是 H 的预测目标，所以这次前向有八行、八列。

```text
                     K/V 最初在 rank 0    K/V 最初在 rank 1
                       A   B   C   D   │   E   F   G   H
                 ┌─────────────────────┼─────────────────
            Q_A  │     ●   ·   ·   ·   │   ·   ·   ·   ·
rank 0      Q_B  │     ●   ●   ·   ·   │   ·   ·   ·   ·
负责的行    Q_C  │     ●   ●   ●   ·   │   ·   ·   ·   ·
            Q_D  │     ●   ●   ●   ●   │   ·   ·   ·   ·
                 ├─────────────────────┼─────────────────
            Q_E  │     ●   ●   ●   ●   │   ●   ·   ·   ·   ← 先只读这一行
rank 1      Q_F  │     ●   ●   ●   ●   │   ●   ●   ·   ·
负责的行    Q_G  │     ●   ●   ●   ●   │   ●   ●   ●   ·
            Q_H  │     ●   ●   ●   ●   │   ●   ●   ●   ●

● 参与该行的注意力计算       · 未来位置，被因果掩码排除
```

沿着 **Q_E 这一行**读，章中的三节是连续的三个动作。

1. **§2.1 把缺的列送过来。** rank 1 留着自己的 `Q_E`。rank 0 把 A～D 的 K/V 块发给 rank 1。K 让 E 能给这四个位置打分，V 提供要按分数加权的向量。一次传来的块也供 F、G、H 三行使用。[点对点收发](/home/hongshi/projects/picotron/picotron/context_parallel/cp_communications.py:22)
2. **§2.2 分两轮算这一行。** 第 0 轮先看竖线右边，本地 E～H 中只有 E 那一格亮着。第 1 轮再看竖线左边，收到的 A～D 四格都亮着。反过来看 rank 0，它也收到了 E～H，但右上角整块都是未来位置，因此跳过该块。[两轮循环与因果条件](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:30)
3. **§2.3 把五个亮格合成一个输出。** 单卡对 E 这一行的五个分数做一次 softmax。分两轮算时，每块先在块内归一化，rank 1 再按每块分数取指数后的总和确定两块的权重。假设五个分数都相等，本地块只有 E，占 1/5，远端块有 A～D，占 4/5。最后得到一个 `out_E`，留在 rank 1，交给后续模型层去预测 F。[块内计算与合并](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:112)

可以用下一行 **Q_F** 检查这张图是否读通了。它与 E 收到同一块 A～D，为什么 F 最后能看六个位置？沿 F 行往右看，本地那一轮亮了 **E、F 两格**。这就是同一块 K/V 到了同一张卡，每一行仍然得到各自注意力输出的原因。

## 将注意力矩阵放在章中开头

**用户**

我觉得这个图非常重要，先把这个图放在这边。
放在章中的部分，还是直接代替张手的这张图？还是说在张手的这一张图下面写下来，还是说它是作为 2.1？

**助手 · 进度**

我会把这张图放在 §2「章中」标题下面、§2.1 之前。章首图负责说明每张卡拿到哪些 token，这张矩阵图接着说明每个输出位置需要看哪些 token，§2.1～§2.3 都可以沿用图里的 E 行。

**助手 · 回复**

已把这张矩阵图放在 **§2「章中」开头、§2.1 之前**，作为三个小节共用的主图。[查看 README 中的章中主图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:49)

章首的切片图让你看到 **E 分给了 rank 1**。翻到章中，沿矩阵的 `Q_E` 行横读，就能看到 **算 E 需要五个位置，其中 A～D 的 K/V 在 rank 0**。带着这个问题往下读，§2.1 看 K/V 怎么送过来，§2.2 看两轮各算哪几格，§2.3 看两块结果怎样合成一个 `out_E`。

## rank 1 如何收到前半段的 K/V

**用户**

好的，那么现在这个问题就变成了：在 rank1 对应的 token 是如何获取原本在 rank0 中的对应 token 的？
也就是说，更好奇的是这边的原理到底是什么。Q 需要自身的 Q 可以非常简单地获得，但旧的 KV 要如何获取是一个问题。

**助手 · 进度**

我会跟着 rank 0 手里的 K 块，看它从哪里产生、发给谁，以及 rank 1 在哪一步可以使用它。

**助手 · 回复**

**rank 1 收到的是 rank 0 刚刚在同一层算出的 K/V 张量。** 你说的“旧”，指 A～D 在序列中的位置早于 E。训练这条样本时，两张卡可以同时开始前向，各自用这一层的权重投影自己的四个隐藏向量。[本地 Q/K/V 投影](/home/hongshi/projects/picotron/picotron/model.py:122)

只画 E 需要的传输方向。K 和 V 各发送一个块，每块都包含 A～D 四个位置：

```text
rank 0                                       rank 1
h[A..D]                                      h[E..H]
   │                                            │
   ├─ 生成 K[A..D] ────── isend → irecv ──────→ next_k
   └─ 生成 V[A..D] ────── isend → irecv ──────→ next_v
                                                │
                      收发进行时                 │ Q_E 先用本地 K/V 算 E 那一格
                      wait() 完成后              │ next_k、next_v 已装入 A～D 的数据
                      下一轮                     └ 同一个 Q_E 再算 A～D 四格
```

源码里最容易读错的是 rank 1 执行的 **`next_k = comm.send_recv(k)`**。右边传进去的 `k` 是 rank 1 自己的 `K[E..H]`，用来发给邻居。左边返回的 `next_k` 是 rank 1 新建的、与 `k` 同形状的**接收缓冲区**。两个 rank 按 CP 组预先确定的邻居关系登记发送和接收，`commit()` 发起传输，rank 0 发出的 `K[A..D]` 就写进 rank 1 的 `next_k`。V 走同一条路径。[收发与缓冲区](/home/hongshi/projects/picotron/picotron/context_parallel/cp_communications.py:22)

最后回到章中主图。源码在 `wait()` 后执行 `k = next_k`、`v = next_v`，而 `q` 一直留在原处。**所以 E 始终由 rank 1 计算，两轮之间换掉的是 E 面前的那一块 K/V。** A～D 整块只传一次，rank 1 上的 E、F、G、H 四个查询都可以用它。[两轮之间的切换](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:30)

## 训练时的 K/V 交换与推理时的 KV cache

**用户**

这里有一个问题：也就是说，这里的 Q1 到 QH 部分，按照常理来说，不应该是从 Rank 0 那边拿到对应的 KV Cache（A 到 D），那么对应的这些只需要从 Rank 0 当中获取，但并不需要再重新写一遍，因为新生成的 KV 只会在新的 Rank 上。不然，说我们现在在讨论的是 training 的部分，所以有这样的需求。我不明白为什么会有这样的一个 context parallel 的需求。

**助手 · 进度**

我会把同一条 A～H 序列放进两个场景对照：训练时第一次计算这一层，以及推理时已经缓存了 A～D、现在生成 E。这个区别决定了 K/V 从哪里来。

**助手 · 回复**

对，你说的“从 rank 0 获取一次就够了”，在这张两卡图里是对的。**在这一层、这一次前向中，A～D 的 K/V 由 rank 0 计算一次，传给 rank 1 一次，rank 1 上的四个查询 `Q_E～Q_H` 共用这一块。** 写入接收缓冲区只是传输数据，rank 1 无须再对 A～D 做一遍 K/V 投影。[本地投影](/home/hongshi/projects/picotron/picotron/model.py:122) · [环上收发](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:30)

你想到的 **KV cache** 和这里的 **Context Parallel** 可以用两个问题分开看：

| 场景 | 进入这一层时，手里已经有什么？ | 这次要解决什么？ |
|---|---|---|
| 自回归推理，A～D 已处理，现在处理 E | 这一层已经缓存了 A～D 的 K/V | 计算 E 的 Q/K/V，让 `Q_E` 复用历史 K/V，把 E 的 K/V 追加进缓存，留给以后的位置 |
| 本章的训练前向，一次输入 A～H | 八个输入位置都已知，两张卡各持有四个位置的隐藏状态 | 两张卡同时生成各自的 Q/K/V。rank 1 要算 E～H 的输出，还需要 rank 0 刚算出的 A～D 的 K/V |

**为什么需要 CP？** 想象现在还是同一个微批，却只有一条特别长的样本。增加 DP 副本可以让另一张卡处理另一条样本，但这条长样本的全部位置仍由一张卡承担。CP 把**同一条样本的输出位置**分给两张卡，每张卡只保留自己的查询和输出，分块处理注意力。两侧的输出仍然要符合整条序列的因果关系，所以需要交换 K/V。

回到图里的 E，你可以这样记：**KV cache 是让以后生成的 token 复用以前算过的 K/V；这里的 CP 是让另一张卡上的查询用到同一次前向里已经算好的 K/V。** 两者都在复用，前者跨生成步，后者跨 GPU。

## 为什么 rank 1 会把未来块发给 rank 0

**用户**

我的意思是在另外一张卡上查看当前前项中已经看好的 KV，只需要把 rank0 的 KV 发向 rank1；如果有后续的话，那同样的只是发往后面的各个 rank 就可以了。
这就是我可以理解的 2.1 当中的 send A 到 D 的 KB，然后 cpRank1 这边需要接收，但是我不理解的是为什么 cpRank1 的 KB 要发还给 Rank0。

**助手 · 进度**

我会对照环上的邻居规则和因果判断，把“rank 0 收到了什么”和“rank 0 实际用了什么”分开看。

**助手 · 回复**

你的推断是对的。**在这个两卡、连续切片、因果注意力的例子里，计算只需要一次跨卡传输：rank 0 把 A～D 的 K/V 发给 rank 1。** rank 0 的查询都早于 E，所以它用不到 E～H。

那 §2.1 为什么还有反方向的箭头？因为 Picotron 的前向先按**固定的环**安排通信，再按**因果顺序**决定计算哪些块。两张卡组成环时，rank 1 的下一站恰好是 rank 0。两条箭头传的是各自的本地块：

```text
rank 0 ─── K/V[A..D] ───→ rank 1    收到并使用：E～H 可以看 A～D
rank 0 ←── K/V[E..H] ──── rank 1    收到后跳过：A～D 都不能看 E～H
```

源码里，两张卡在第 0 轮都调用 `send_recv`，发送目标由 `(cp_rank + 1) % cp_world_size` 决定。到第 1 轮处理收到的块时，才检查 `step <= comm.rank`。对 rank 0 来说，`1 <= 0` 为假，所以**通信已经发生，注意力乘法直接跳过**。这正对应章中矩阵右上角那块全是空点的区域。[环上邻居](/home/hongshi/projects/picotron/picotron/process_group_manager.py:43) · [先收发、再判断计算](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:30)

你提出的“历史块只往后面的 rank 传”也能满足这里的因果依赖。采用这种调度时，两卡例子可以同时省掉 **rank 1 的发送**和 **rank 0 配对的接收**。所以读 §2.1 时，可以直接给反向箭头加一句注释：**固定环会传这一块，本例的 rank 0 不使用它。**

## 用四个 rank 展示收到的 K/V 怎样继续沿环转发

**用户**

那么这里也就是说有两个 rank 不足以非常好的去描述，那么是否在一开始的图里面我们可以多增加几个 rank，达到三个甚至四个，来更好的体现这边的 Ring Attention 到底是在做什么。

**助手 · 进度**

我会先用同一条 A～H 序列画四个 rank，看看能否把两卡图里看不出的“收到后继续转发”画清楚。

**助手 · 回复**

可以。**我建议保留章首的两卡切片图，把四卡环图放在 §2.1 开头。** 两卡时，上一站和下一站恰好是同一张卡，很容易把环理解成“两边互换一次”。四卡时，rank 1 从 rank 0 收到一块，再把这块发给 rank 2，环的作用就看得见了。选四卡还有一个好处：原来的八个输入位置 A～H 可以原样保留，每卡两个位置。

**§2.1 候选图 · 固定每张卡的 Q，只移动 K/V 块**

```text
固定发送方向     rank 0 ───→ rank 1 ───→ rank 2 ───→ rank 3
                  ↑                                    │
                  └────────────────────────────────────┘

本地查询         rank 0       rank 1       rank 2       rank 3
始终留在本卡     Q[A,B]       Q[C,D]       Q[E,F]       Q[G,H]
                 ─────────    ─────────    ─────────    ─────────
第 0 轮 · 本地   AB ✓         CD ✓         EF ✓         GH ✓
第 1 轮 · 收到   GH ×         AB ✓         CD ✓         EF ✓
第 2 轮 · 收到   EF ×         GH ×         AB ✓         CD ✓
第 3 轮 · 收到   CD ×         EF ×         GH ×         AB ✓

AB 表示 K/V[A,B]。✓ 表示计算该块，× 表示收到但跳过计算。
第 0 轮的 ✓ 仍使用块内因果掩码，例如 Q_E 在 EF 块里只能看 E。
```

**先沿对角线追 AB。** 它从 rank 0 出发，第 1 轮到 rank 1，第 2 轮到 rank 2，第 3 轮到 rank 3。rank 2 用到的 AB 是 rank 1 转发来的。每张卡只和固定邻居通信，三次传递之后，最远的 rank 3 也拿到了 AB。

**再竖着读 rank 2，看我们一直跟踪的 E。** 这次 E 在 rank 2。第 0 轮用本地的 E，第 1 轮用 C、D，第 2 轮用 A、B，第 3 轮收到 G、H 并跳过。四轮结束，E 恰好看到了 A～E。尤其值得看的是 **GH**：rank 0 收到它时跳过计算，下一轮却仍然把它转发给 rank 1。这一格直接说明了你刚才追问的区别：**是否转发由环的位置决定，是否参与注意力由因果位置决定。** [Picotron 环形前向循环](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:30)

这样读图有两个方向：横跨各轮追一个 K/V 块，看懂通信；固定一列追一个 Q，看懂计算。四卡图作为 §2.1 的放大图，后面的两卡算例仍可以直接对照章中主图。

## 四卡环图沿用每卡四个 token

**用户**

还是使用 4 个 token，也就是 ABCD、EFGH、IJKL、MMOP。

**助手 · 进度**

我会把四卡候选图改成每个 rank 四个 token，继续跟踪第一块 K/V 和查询 `Q_E`。这样 E 仍在 rank 1，能直接对照前面的两卡图。

**助手 · 回复**

按**每个 rank 四个 token** 来画，一共十六个输入位置。最后一组我按连续字母把你写的 `MMOP` 理解为 `MNOP`。这样原图里的 ABCD 仍在 rank 0，EFGH 仍在 rank 1，往后加两张卡就能看见转发。

**§2.1 候选图 · Q 留在本卡，K/V 每轮沿箭头前进一站**

```text
            rank 0 ───────→ rank 1 ───────→ rank 2 ───────→ rank 3
              ↑                                               │
              └───────────────────────────────────────────────┘

            rank 0          rank 1          rank 2          rank 3
本地查询    Q[A B C D]      Q[E F G H]      Q[I J K L]      Q[M N O P]
            ──────────      ──────────      ──────────      ──────────
第 0 轮     ABCD ✓          EFGH ✓          IJKL ✓          MNOP ✓
第 1 轮     MNOP ×          ABCD ✓          EFGH ✓          IJKL ✓
第 2 轮     IJKL ×          MNOP ×          ABCD ✓          EFGH ✓
第 3 轮     EFGH ×          IJKL ×          MNOP ×          ABCD ✓

每格写的是该轮手里的 K/V 块。✓ 表示参与计算，× 表示收到后跳过计算。
第 0 轮在本地块内使用因果掩码，例如 Q_E 在 EFGH 中只能看 E。
```

**沿对角线追 ABCD，就能看懂通信。** rank 0 算出这块 K/V，发给 rank 1。rank 1 用它计算 E～H 的注意力，并把同一块转发给 rank 2。rank 2 再转发给 rank 3。三次传递，后面三张卡都用到了 rank 0 最初算出的 ABCD。

**沿 rank 1 这一列追 E，就能看懂计算。** 第 0 轮，E 在本地块里只看 E。第 1 轮，E 收到所需的 A～D。第 2、3 轮，MNOP 和 IJKL 都在 E 之后，直接跳过。**对 E 来说，第 1 轮结束时所需的上下文已经齐了。环还要继续转，因为更后面的 rank 2 和 rank 3 也需要 ABCD。**

## 四卡环图的位置

**用户**

是否考虑修改一下当前张中的这张图？
还是说这需要修改 2.1 的让图就可以了

**助手 · 进度**

我会对照章中主图和 §2.1 的现有图，看看四卡例子放在哪里最容易沿着 E 继续读。

**助手 · 回复**

**建议保留章中主图，只替换 §2.1 的双卡收发图，并调整它前后的两句说明。**

章中主图回答的是 **“算 E 需要哪些位置？”** 沿 `Q_E` 横读，A～D 和 E 正好五个亮格。即使把序列延长到 P，E 这一行右边新增的也全是未来位置。保留 8×8 的图，更容易一眼看清这五格。[章中主图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:49)

§2.1 回答的是 **“ABCD 在 rank 1 用过以后，还会去哪？”** 这里换成四卡图最有价值。沿对角线看，ABCD 从 rank 0 经过 rank 1、rank 2，到达 rank 3；再看 MNOP，它绕回 rank 0，rank 0 跳过计算，却仍会把它转发给 rank 1。这样就能看出“收到、使用、继续转发”是三个不同的动作。[§2.1 现有收发图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:72)

图前写一句 **“为了看见转发，这里临时把输入从 A～H 延长到 A～P，每卡仍负责四个位置，E 仍在 rank 1。”** 图后接一句 **“回到章中主图的两卡例子，下面只看 rank 1 怎样用本地 E 和收到的 A～D 算出同一个 `out_E`。”** 这样 §2.2 的“两轮”和 §2.3 的“五个位置”都能自然接上。

## 替换 §2.1 的双卡收发图

**用户**

我可以替换这边的双卡。

**助手 · 进度**

我会把 §2.1 的双卡收发图替换为刚才的四卡环图，并在图后接回 §2.2 的两卡例子。

**助手 · 回复**

已将 §2.1 的双卡收发图替换为四卡环图，每个 rank 负责四个 token。沿 ABCD 可以看到 K/V 连续转发三次，沿 MNOP 可以看到 rank 0 跳过计算后仍继续转发。图末接回 §2.2 的两卡例子，继续跟踪同一个 E。[查看修改后的 §2.1](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:72)

## 从四卡环图回到源码的收发顺序

**用户**

我想知道这边圆码是怎么写的。我理解就是说，rank 0 关于 a 到 d 的 KV Cache 是需要用来给 rank 1 提供计算 e 到 h 的部分，但是问题不就变成了，这个到底怎样写出一个比较好的通信逻辑，或者说运行顺序上的逻辑？

**助手 · 进度**

我会对照 Picotron 的前向循环和点对点收发函数，跟着 ABCD 从 rank 0 到 rank 1，再看 rank 1 在哪一行把它转发给 rank 2。

**助手 · 回复**

Picotron 让四个 rank **各自执行同一个循环**。每张卡预先知道两个邻居。以 rank 1 为例，它始终从 rank 0 收，向 rank 2 发。每轮变化的是手里的 K/V 块，`Q[E..H]` 一直留在 rank 1。[邻居的确定](/home/hongshi/projects/picotron/picotron/process_group_manager.py:43)

下面是前向循环的源码，中文注释标出了执行顺序。[RingAttentionFunc.forward](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:30)

```python
for step in range(comm.world_size):
    if step + 1 != comm.world_size:
        next_k = comm.send_recv(k)   # 登记：发出当前 k，把收到的 K 写进 next_k
        next_v = comm.send_recv(v)   # V 同理
        comm.commit()                # 一起发起 K、V 的发送和接收

    if not is_causal or step <= comm.rank:
        block_out, block_lse = ring_attention_forward(
            q, k, v, sm_scale, is_causal and step == 0
        )                            # 用当前块计算，此时仍读 k、v
        out, lse = update_out_and_lse(out, lse, block_out, block_lse)

    if step + 1 != comm.world_size:
        comm.wait()                  # 等这一轮收发完成
        k = next_k                   # 收到的块成为下一轮的当前块
        v = next_v
```

**只盯住 rank 1，就能看出 ABCD 是在哪一步被转发的。** 下表中的四个字母代表一整块 K 和 V。

```text
轮次   当前 k,v   发给 rank 2   从 rank 0 接收   rank 1 用当前块做什么
 0     EFGH       EFGH          ABCD             算本地块，E 只看 E
 1     ABCD       ABCD          MNOP             算历史块，E～H 都能看 A～D
 2     MNOP       MNOP          IJKL             跳过未来块，仍向 rank 2 转发
 3     IJKL       —             —                跳过未来块，循环结束
```

把第 0 轮末尾和第 1 轮开头连起来读。第 0 轮 `wait()` 返回后，`k = next_k` 让 rank 1 的当前 K 变成 ABCD。第 1 轮再次执行同一行 `comm.send_recv(k)`，**这次发往 rank 2 的自然就是 ABCD**。紧接着的 `ring_attention_forward(q, k, v, ...)` 仍然能读 ABCD，所以 rank 1 可以一边发起转发，一边用这块做自己的计算。

这段顺序靠两个缓冲区成立。**当前块 `k` 同时供发送和本地计算读取，下一块写进独立的 `next_k`。** 源码里 `send_recv` 用 `zeros_like` 分配接收缓冲区并登记 `isend/irecv`，`commit()` 用 `batch_isend_irecv` 提交请求。把 `wait()` 放在切换缓冲区之前，既给通信与当前计算留下重叠机会，也保证下一轮读到完整的数据。[收发与等待的实现](/home/hongshi/projects/picotron/picotron/context_parallel/cp_communications.py:22)

## 一句话读懂 Ring Attention 的前向循环

**用户**

代码部分可能比较适合用来直接对照，但这里的逻辑应该完全可以通过画图的方式来呈现。不过，当前的这个图，我完全没办法直接对应到当前的代码里面。能否先用最简练的语言告诉我 RainAttention 的逻辑是什么？

**助手 · 进度**

我会只保留一轮里的动作，让图上的箭头直接对应源码。

**助手 · 回复**

**Ring Attention 的前向逻辑：Q 留在本卡，K/V 块沿环传。每张卡用自己的 Q 依次计算可见的 K/V 块，把各轮结果合成自己的注意力输出。**

只看 rank 1 的第 0 轮，源码从上到下就是三步：

```text
① 发起收发   send_recv + commit    把手里的 EFGH 发给 rank 2，同时接收 rank 0 的 ABCD
② 算当前块   ring_attention_forward  此时仍用 EFGH 计算，Q_E 在这块里只看 E
③ 等待换块   wait → k,v = next_k,next_v   收发完成，手里的块从 EFGH 换成 ABCD
```

下一轮重复这三步。**同一个 `Q_E`，上一轮看 E，这一轮看 A～D。** 若收到的是未来块，就跳过该块的计算。最后一轮只处理手里的块，不再发起收发。[前向循环源码](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:30)

## 输入已知与训练、预填充、解码的区别

**用户**

我再想的一个问题是，Re-Attention 只是在训练条件下成立，因为所有的 Token 都是已经存在并且固定的。

**助手 · 进度**

我会核对 Picotron 的调用条件，再把训练、推理预填充和逐 token 解码这三个时刻区分开。

**助手 · 回复**

你抓住了四卡图的前提：**要让四张卡同时计算 A～P 的查询，这十六个输入位置必须已经给定。训练和推理的预填充（prefill）都满足这个条件。**

- **训练时**，A～P 来自训练样本。四张卡可以同时开始计算，但因果掩码仍然约束每一行。例如 F 虽然已经存在，`Q_E` 仍然只能看 A～E。
- **推理预填充时**，假设用户输入的提示词恰好就是 A～P。这十六个位置同样已经给定，所以前向仍可以按这张四卡图计算。算完提示词后，模型才预测第一个新 token。
- **逐 token 解码时**，假设模型刚生成第十七个 token。下一次前向只为这个新位置算 Q，并使用前十六个位置缓存的 K/V。历史 K/V 仍然可以分布在多张卡上，但此时要协作完成的是**一个新查询**，调度与图中“四张卡各算四个查询”不同。

所以判断这张图能否照用，先问一句：**这次前向是同时处理一整段已知输入，还是只处理刚生成的一个位置？** Picotron 主仓这里通过 `CONTEXT_PARALLEL` 选择环形前向；本章核对的是整段输入的路径。[模型调用点](/home/hongshi/projects/picotron/picotron/model.py:148)

## 推理的哪一个阶段会改变收发逻辑

**用户**

当前 RingAttention 是否只是解决在把同样的一个非常长的进行 preview 的过程当中，如果拆开在不同的 node 或 GPU 上应该怎么做？？
也就是这里的条件是否在任何推特的情况下会失去，或者说这边的调度，也就是说发送和接收的逻辑会和当前的 CP并不一样。

**助手 · 进度**

我会沿用 A～P，把提示词已经给定和刚生成第十七个 token 的两个时刻放在一起对照。

**助手 · 回复**

如果你说的 *preview* 是 **prefill（预填充）**，那么你的理解对了一半：**这张四卡图描述的是怎样把同一条长序列的注意力分给多张 GPU 计算。训练和推理的 prefill 都能用这套逻辑。进入逐 token 解码时，改变的是这一轮有多少个新 Q 要算。**

沿用同一条序列，两个时刻的区别是：

| 这一轮前向 | 有哪些 Q 要算 | 一种对应的通信方式 |
|---|---|---|
| 提示词 A～P 的 prefill | 16 个 Q，每卡负责 4 个 | 本章的 Ring Attention：Q 留在本卡，K/V 块沿环传，各卡算自己的 4 行输出 |
| 已生成第 17 个 token，用它预测第 18 个 | 这条序列只有 1 个新 Q | 一种做法是把新 Q 发给持有各段 K/V 的卡，每卡用自己的缓存算一份局部结果，再按 softmax 的归一化权重合成 1 行输出 |

所以，**进入推理本身不会让四卡图失效**。到了单步解码，A～P 的历史 K/V 仍然有效，也仍然可以分片；变化的是四张卡已经没有四组新查询可各自处理。这时通信可以改为“发一个 Q，合并各卡的局部结果”，也可以继续移动 K/V。**CP 决定上下文怎样分片，具体传 Q、传 K/V，还是归并局部结果，是实现选择。** 表中第一行对应当前读到的 Picotron 源码，第二行给的是解码调度示例。[Picotron 的环形前向](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:30)

## 只读 §2.1 中 rank 1 的两格

**用户**

主要这边到 2.1 我还是没有看过，这边到底是在做什么。

**助手 · 进度**

我会只看 §2.1 图里的一个交接：ABCD 怎样从 rank 0 到 rank 1，以及它到达后由谁使用。

**助手 · 回复**

**§2.1 只回答一个问题：E 在 rank 1，A～D 在 rank 0，怎样让 E 用上 A～D 的信息？**

先只读四卡图里 **rank 1 这一列的前两格**。表头和格子里的字母代表两样东西：表头的 `Q[E F G H]` 是这张卡负责的四个查询，一直留在这里；格子里的 `EFGH`、`ABCD` 是这一轮手里的 **K/V 块**。

```text
只看 rank 1 上的 E        E 的查询       手里的 K/V       E 这轮能看到谁
第 0 轮                  Q_E            E F G H          E
                            ↑            换成 rank 0 发来的块
第 1 轮                  Q_E            A B C D          A、B、C、D
```

两行里是**同一个 `Q_E`**。第 0 轮开始时，rank 1 只有本地的 K/V。它一边计算本地块，一边接收 rank 0 已经算好的 `K[A..D]` 和 `V[A..D]`。第 1 轮，`Q_E` 可以用收到的 K 给 A～D 打分，用收到的 V 计算它们对 E 的贡献。计算 E 的地点始终是 rank 1。

**这就是 §2.1 要让你看到的变化：查询留在原卡，需要的 K/V 被送到查询面前。** 四卡图只是把这次交接继续画下去，同一份 ABCD 还会从 rank 1 转发到 rank 2，再到 rank 3。[回看 §2.1 的四卡图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:72)

## 重新区分 Q/K/V 投影、注意力输出与下一 token 预测

**用户**

也就是说，Qrank0 可以计算出来，每个人都可以计算出自己对应的 Q 是什么。只需要把对应的 InputTensor 乘上 WeightMatrix 就可以做到。一般情况下，当前版本的 K 是需要积蓄的。当前版本的 K 也可以通过在原本的 Tensor 当中，是每一个单个字乘以自己的 QMatrix 来得到对应的 K。对应的 K 再乘以当前的 V 的情况下，得到下一个字对吗？
在 Ring Attention 中，假设这些 Context 存放在不同的地方。理论上，每个部分自身的 K 都是可以计算的，字对应的 Q 是完全是独立的。但是，每一个字对应的 K 之所以必须缓存起来，是因为 K 可以通过自己得到，而 V 并不可以。所以在当前的 Ring Attention 的情况下，Q 和 K 都是可以提前计算的。在 Ring Attention 中，假设这些 Context 存放在不同的地方。理论上，每个部分自身的 K 都是可以计算的，字对应的 Q 是完全是独立的。但是，每一个字对应的 K 之所以必须缓存起来，是因为 K 可以通过自己得到，而 V 并不可以。所以在当前的 Ring Attention 的情况下，Q 和 K 都是可以提前计算的。
我有点绕晕了
重新和我讲一遍attention吧

**助手 · 进度**

我会从 E 这一个位置重新讲，把“生成 Q/K/V”“计算注意力输出”和“预测下一个 token”拆开。

**助手 · 回复**

你说对了第一步：每张卡都能用本地输入算出自己的 Q。**把这句话扩展到 K 和 V 也成立。** 真正需要别的卡帮忙的地方，是 E 要用到 A～D 的信息。先放下 Ring，只看一张卡、一个注意力头。

### ① 一个位置怎样产生 Q、K、V？

设 `x_E` 是 E 进入当前层时的隐藏向量。它走三条并列的线：

```text
                  ┌─ q_proj(x_E) → Q_E
本地输入 x_E ─────┼─ k_proj(x_E) → K_E
                  └─ v_proj(x_E) → V_E
```

三条线各有自己的权重矩阵。同一层里的 A、B、C、D、E 都使用这套权重。所以有了 `x_A`，就能直接算出 `Q_A、K_A、V_A`。**V 和 K 一样，都可以在持有这个位置的卡上算出来。** [Picotron 的三行投影源码](/home/hongshi/projects/picotron/picotron/model.py:124)

### ② E 怎样用到前面的信息？

固定一个查询 `Q_E`。因为 E 可以看 A～E，它要做两次不同的运算：

```text
打分   Q_E 分别与 K_A、K_B、K_C、K_D、K_E 做点积
       五个分数经缩放和 softmax → 五个权重，加起来等于 1

取值   out_E = 权重A × V_A + 权重B × V_B + … + 权重E × V_E
```

比如 A 得到的权重是 0.4，那么 A 对这次输出的贡献就是 `0.4 × V_A`。**K 参与决定“取多少”，V 提供“取什么”。** 这一步得到的是 E 吸收了上下文后的向量。经过后续模型层和词表投影，才得到各个候选 token 的分数；训练样本里，E 这个位置的预测目标是 F。[注意力打分与加权](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:112) · [词表投影](/home/hongshi/projects/picotron/picotron/model.py:296)

### ③ 放回两张卡，哪一步需要通信？

rank 0 有 A～D 的输入，因此它能算出 A～D 的 **K 和 V**。rank 1 有 E 的输入，因此它能算出 E 的 **Q、K 和 V**。现在 rank 1 要执行上面的第②步：

```text
rank 0 把 K[A..D] 发过来  →  rank 1 用 Q_E 给 A～D 打分
rank 0 把 V[A..D] 发过来  →  rank 1 按这些权重取 A～D 的内容
```

这就是 §2.1 为什么同时传 K 和 V。你提到的 **KV cache** 服务于另一个时刻：逐 token 推理时，后来的查询还要给 A 打分、取 A 的内容，因此把已经算好的 `K_A` **和** `V_A` 一起保存，供以后复用。

回到 E，只记住这条顺序就够了：**从本地输入生成 Q、K、V → 用 E 的 Q 对各位置的 K 打分 → 按权重汇总各位置的 V → 得到 E 的注意力输出。**

## V_E 与 out_E 分别需要什么

**用户**

这里我就不是特别理解 KV 是用于俗于推理的。那么当前的 context parallel 唯一的限制是一个 context 放在同一张卡上面算太慢了。所以说在不同的卡上面直接把分段的文字对应的 QKV 直接全部算出来吗？还是说先算出每一个部分的 Q 和 K 对应的 V，依旧需要借助之前的传说的 KVCache？

**助手 · 进度**

我会沿着当前这一层的源码，看清楚两个时刻：rank 1 什么时候能算出 `V_E`，什么时候才需要 rank 0 的 K/V。

**助手 · 回复**

是你说的第一种。**在当前这一层，每张卡都能用本地分段的隐藏状态，直接算出这段的 Q、K、V。** rank 1 一拿到 `x_E`，就能算出 `V_E = v_proj(x_E)`。这一步无须等待 rank 0，也无须读取 KV cache。[Picotron 的三行投影代码](/home/hongshi/projects/picotron/picotron/model.py:124)

你现在卡住的地方，是 **`V_E` 和 `out_E` 是两个不同的量**：

| 要算什么 | rank 1 需要什么 |
|---|---|
| `V_E`，E 这个位置提供的值向量 | 本地的 `x_E` 和这一层的 V 投影权重 |
| `out_E`，E 看过 A～E 后的注意力输出 | 用 `Q_E` 给 A～E 的 K 打分，再按权重汇总 A～E 的 V。其中 A～D 的 K/V 由 rank 0 发来 |

所以，**收到 A～D 之前，rank 1 已经有了 `V_E`；收到之后，它才具备算出完整 `out_E` 所需的全部信息。** 这就是 §2.1 那根通信箭头的用途。[Ring Attention 前向循环](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:30)

**K/V 在训练和推理里都用。** “KV cache”里的 *cache* 才是你想到的推理优化：生成下一个 token 时，复用上一个生成步已经保存的 K/V。本章训练例子中，rank 1 收到的是 rank 0 **在同一层、同一次前向**刚算出的 K/V。

CP 的动机也包括**显存**。序列很长时，单卡既要承担所有位置的计算，也要存放相应的激活。沿序列切分后，多张卡分担这两项开销，代价是注意力层需要跨卡传 K/V。实际能加速多少，还取决于通信开销。

## Context Parallel 究竟并行计算什么

**用户**

Context bin Parallel 里面到底 Parallel 的部分是什么，我还是没有清楚。

**助手 · 进度**

我会把图定格在同一轮，只看 rank 0 和 rank 1 此刻各自在算什么。

**助手 · 回复**

**Context Parallel 并行的是同一条序列中，不同 token 位置的计算。** 回到章中那张矩阵图，每一行对应一个位置的输出。单卡负责全部八行；两卡时，rank 0 负责 A～D 四行，rank 1 负责 E～H 四行。两张卡用的是同一层的权重。

把画面定格在**第 0 轮**，各挑一行看：

| 同一时刻 | rank 0 正在算 D 这一行 | rank 1 正在算 H 这一行 |
|---|---|---|
| 第 0 轮 | 用 `Q_D` 看 A、B、C、D。这些是 D 的全部可见位置 | 用 `Q_H` 看 E、F、G、H。这是 H 的本地部分 |
| 第 1 轮 | 收到 E～H，都是 D 的未来位置，跳过 | 收到 A～D 的 K/V，补算 H 对 A～D 的注意力，合并得到完整的 `out_H` |

**并行就发生在表的第一行：rank 0 算 D 的同时，rank 1 已经在算 H。** H 需要 A～D 的信息，但它等的是 **A～D 在这一层的 K/V**。rank 0 从本层输入算出这些 K/V 就能发送，rank 1 无须等 rank 0 算完 `out_D` 才开始算 H。

所以读 §2.1 的四卡图时，先横看“本地查询”那一行：**四张卡同时负责四组输出位置，这就是 Context Parallel。** 再沿对角线看 ABCD：**K/V 沿环移动，是为了让每张卡能算完整自己负责的那些行。** [§2.1 四卡图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:72)

## 四个 rank 有几轮

**用户**

那么如果换成四个 rank，有多少论？

**助手 · 进度**

我会按 §2.1 的四卡例子，分别数循环轮数和 K/V 的传递次数。

**助手 · 回复**

**四个 rank，共 4 轮，K/V 沿环传 3 次。** 第 0 轮已经在用本地块，所以也算一轮。四张卡同时走这 4 轮。

跟住 rank 0 最初的 ABCD，就能数清楚：

```text
第 0 轮    rank 0 用 ABCD，同时发给 rank 1
第 1 轮    rank 1 用 ABCD，同时发给 rank 2
第 2 轮    rank 2 用 ABCD，同时发给 rank 3
第 3 轮    rank 3 用 ABCD，到这里结束
```

每张卡都经历这 4 轮，真正参与注意力计算的块数由因果掩码决定。例如 rank 1 依次拿到 EFGH、ABCD、MNOP、IJKL，前两块参与计算，后两块跳过。[Picotron 前向循环](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:30)

## 四卡环中每轮的收发、计算与换块

**用户**

能否用一张图展示这四个 Rank 在不同轮次中具体完成了哪些任务？能否用图表表示不同 Rank 之间的通行？配合相应的代码注释，或者利用图表来反映在每一轮次过程中具体有哪些流程？

**助手 · 进度**

我会把四个 rank 摊在同一行，每轮按源码顺序画出收发、计算和换块。这样既能横看同一轮四张卡在做什么，也能竖看一张卡手里的 K/V 怎样变化。

**助手 · 回复**

**横看一行，是四张卡在同一轮各做什么；竖看一列，是一张卡手里的 K/V 怎样变化。** 每张卡的 Q 固定在表头。箭头传的是 K/V 块，例如 `ABCD → R1` 表示把 A～D 的 K 和 V 发给 rank 1。✓ 表示计算并合并结果，× 表示跳过未来块。

```text
轮次 / 动作       R0                R1                R2                R3
固定的查询        Q[A..D]           Q[E..H]           Q[I..L]           Q[M..P]
──────────────────────────────────────────────────────────────────────────────
0  ① 发起收发     ABCD → R1         EFGH → R2         IJKL → R3         MNOP → R0
   ② 算当前块     ✓ ABCD            ✓ EFGH            ✓ IJKL            ✓ MNOP
   ③ 等完换块     接手 MNOP         接手 ABCD         接手 EFGH         接手 IJKL

1  ① 发起收发     MNOP → R1         ABCD → R2         EFGH → R3         IJKL → R0
   ② 算当前块     × MNOP            ✓ ABCD            ✓ EFGH            ✓ IJKL
   ③ 等完换块     接手 IJKL         接手 MNOP         接手 ABCD         接手 EFGH

2  ① 发起收发     IJKL → R1         MNOP → R2         ABCD → R3         EFGH → R0
   ② 算当前块     × IJKL            × MNOP            ✓ ABCD            ✓ EFGH
   ③ 等完换块     接手 EFGH         接手 IJKL         接手 MNOP         接手 ABCD

3  ② 算当前块     × EFGH            × IJKL            × MNOP            ✓ ABCD
   返回本地输出   out[A..D]         out[E..H]         out[I..L]         out[M..P]
```

**把图里的 ①②③ 放回源码**，每个 rank 都执行下面这个循环。第 3 轮只走 ②，因为已经没有下一块需要接收。[Picotron 前向循环](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:30)

```python
for step in range(comm.world_size):
    if step + 1 != comm.world_size:
        next_k = comm.send_recv(k)       # ① 登记发送当前块、接收下一块
        next_v = comm.send_recv(v)
        comm.commit()                    #    一起发起收发

    if not is_causal or step <= comm.rank:
        block_out, block_lse = ring_attention_forward(
            q, k, v, sm_scale, is_causal and step == 0
        )                                # ② 用当前块计算；第 0 轮有块内因果掩码
        out, lse = update_out_and_lse(out, lse, block_out, block_lse)

    if step + 1 != comm.world_size:
        comm.wait()                      # ③ 等待本轮收发完成
        k = next_k                       #    收到的块成为下一轮的当前块
        v = next_v
```

**最值得看的是第 1 轮的 R0 和 R1。** R0 把 MNOP 发给 R1，同时跳过 MNOP 的计算。R1 把 ABCD 发给 R2，同时用 ABCD 为自己的 E～H 计算注意力。等这一轮收发完成，R1 才把当前块从 ABCD 换成 MNOP。所以源码里的因果判断只管 **② 算不算**，环上的邻居关系管 **① 发给谁、从谁收**。

## 用逐行 softmax 分母重构 CP 章节（完整终端候选稿）

**用户**

所以我是否可以理解为，这里 context parallel 主要需要依靠别的 rank 来给出相对应信息，唯一的一步是来自于这里的 self attention，从最终输出的单个 token 来的输出向量。这里只是一个输出向量，它并不是单个的 token，而这个输出向量是需要依靠之前所有的别的 token。

标准 Self-Attention 的数学公式写出来只有一行，但把序列切分到多张卡上之后，真正缺失的其实有两样东西：一半是显而易见的“别人的 
𝐾
,
𝑉
K,V”，另一半是很多人容易忽略的“Softmax 的全局分母”。

我们直接从公式展开，用分块矩阵把“缺失的东西”揪出来。

1. 标准 Self-Attention 的数学公式
矩阵形式大家都很熟：

Attention
(
𝑄
,
𝐾
,
𝑉
)
=
softmax
(
𝑄
𝐾
𝑇
𝑑
)
𝑉
Attention(Q,K,V)=softmax( 
d

​
 
QK 
T
 
​
 )V
为了看清跨 token 的依赖，我们把它拆成单个 token 
𝑖
i 的输出向量 
𝑜
𝑖
o 
i
​
 （假设是 Causal Attention，只看自己和前面的 token，记 
𝑠
𝑖
𝑗
=
𝑞
𝑖
⋅
𝑘
𝑗
𝑑
s 
ij
​
 = 
d

​
 
q 
i
​
 ⋅k 
j
​
 
​
 ）：

𝑜
𝑖
=
∑
𝑗
=
1
𝑖
exp
⁡
(
𝑠
𝑖
𝑗
)
⋅
𝑣
𝑗
∑
𝑡
=
1
𝑖
exp
⁡
(
𝑠
𝑖
𝑡
)
o 
i
​
 = 
∑ 
t=1
i
​
 exp(s 
it
​
 )
∑ 
j=1
i
​
 exp(s 
ij
​
 )⋅v 
j
​
 
​
 
请盯住这个分式里的分子和分母：

分子： 
𝑞
𝑖
q 
i
​
  和历史上每一个 
𝑘
𝑗
k 
j
​
  算相关性，再乘上对应的 
𝑣
𝑗
v 
j
​
  求和。

分母： 归一化常数 
𝑍
𝑖
=
∑
𝑡
=
1
𝑖
exp
⁡
(
𝑠
𝑖
𝑡
)
Z 
i
​
 =∑ 
t=1
i
​
 exp(s 
it
​
 )，保证所有注意力权重加起来等于 
1
1。

2. 把序列切分到两张卡上，到底缺失了什么？
假设序列总长度是 
𝑆
S，我们用 2 张卡做 Context Parallel：

GPU 0 拿着前半段：
𝑄
0
,
𝐾
0
,
𝑉
0
Q 
0
​
 ,K 
0
​
 ,V 
0
​
 

GPU 1 拿着后半段：
𝑄
1
,
𝐾
1
,
𝑉
1
Q 
1
​
 ,K 
1
​
 ,V 
1
​
 

现在站在 GPU 1 的视角，它要算后半段的输出 
𝑂
1
O 
1
​
 。按照完整的矩阵乘法，GPU 1 真正需要算的是：

𝑂
1
=
softmax
(
[
𝑄
1
𝐾
0
𝑇
𝑑
𝑄
1
𝐾
1
𝑇
𝑑
]
)
[
𝑉
0
𝑉
1
]
O 
1
​
 =softmax([ 
d

​
 
Q 
1
​
 K 
0
T
​
 
​
  
d

​
 
Q 
1
​
 K 
1
T
​
 
​
 ])[ 
V 
0
​
 
V 
1
​
 
​
 ]
如果不做任何通信，GPU 1 手里只有 
𝑄
1
,
𝐾
1
,
𝑉
1
Q 
1
​
 ,K 
1
​
 ,V 
1
​
 ，它缺失了两样致命的东西：

缺失一：分子里的跨卡信息（
𝐾
0
,
𝑉
0
K 
0
​
 ,V 
0
​
  缺失）
GPU 1 算不出 
𝑄
1
𝐾
0
𝑇
Q 
1
​
 K 
0
T
​
  ，也没有 
𝑉
0
V 
0
​
 。这意味着后半段 token 的语义里，完全丢失了前半段文本的加权信息。这部分就是你说的“对别的部分的 KV 的需要”。

缺失二：Softmax 的全局分母（
𝑍
𝑖
Z 
i
​
  缺失）
这是分布式 Attention 最核心的难点。哪怕 GPU 1 只想先把本地的 
𝑄
1
,
𝐾
1
,
𝑉
1
Q 
1
​
 ,K 
1
​
 ,V 
1
​
  算出来，它算出来的权重也是错的。

看回单个 token 
𝑖
i（在 GPU 1 上）的公式，完整的分母被切成了两半：

𝑍
𝑖
=
∑
𝑗
∈
GPU 0
exp
⁡
(
𝑠
𝑖
𝑗
)
⏟
缺失的远端分母 
𝑍
𝑖
(
0
)
+
∑
𝑗
∈
GPU 1
exp
⁡
(
𝑠
𝑖
𝑗
)
⏟
本地分母 
𝑍
𝑖
(
1
)
Z 
i
​
 = 
缺失的远端分母 Z 
i
(0)
​
 

j∈GPU 0
∑
​
 exp(s 
ij
​
 )
​
 
​
 + 
本地分母 Z 
i
(1)
​
 

j∈GPU 1
∑
​
 exp(s 
ij
​
 )
​
 
​
 
因为 Softmax 是沿序列维度的全局非线性归一化：

GPU 1 本地算出的注意力结果，分母是 
𝑍
𝑖
(
1
)
Z 
i
(1)
​
 。

如果它不知道远端的 
𝑍
𝑖
(
0
)
Z 
i
(0)
​
 （以及用于防止 exp 溢出的全局最大值 
𝑚
𝑖
m 
i
​
 ），它甚至连本地每个 token 该分到多大权重都定不下来。

这也是为什么分布式 Attention 不能像普通矩阵乘那样，各卡算完直接 AllReduce 相加——因为两边的分母根本不一样。

3. 分布式 Attention 是怎么补齐这两样东西的？
理解了上面两个缺失，再看 Context Parallel（如 Ring Attention）的设计，就完全透明了：

补齐 
𝐾
,
𝑉
K,V（解决缺失一）： 通过 Ring P2P 通信，把 GPU 0 的 
𝐾
0
,
𝑉
0
K 
0
​
 ,V 
0
​
  传给 GPU 1，让 GPU 1 算出缺失的 
𝑄
1
𝐾
0
𝑇
Q 
1
​
 K 
0
T
​
  和 
𝑉
0
V 
0
​
  的加权和。

修正分母（解决缺失二）： 借鉴 FlashAttention 的 Online Softmax 技巧。每张卡在算完一块 
𝐾
,
𝑉
K,V 时，不仅存下局部输出 
𝑂
local
O 
local
​
 ，还额外存下这块对应的最大值 
𝑚
m 和分母和 
𝑙
l（通常合写成一个标量 LSE，即 Log-Sum-Exp）。
当下一块 
𝐾
,
𝑉
K,V 传过来时，GPU 1 用新旧两块的 LSE 算出真正的全局分母，把之前算好的旧输出按比例缩放（Rescale），再加上新块缩放后的输出，就能无损还原出和单卡一模一样的 
𝑂
1
O 
1
​
 。

一句话点破：普通矩阵乘切分后缺的只是“加数”，算完直接加起来就行；但 Self-Attention 切分后，缺的是“别人的 
𝐾
,
𝑉
K,V”和“跨越整条序列的 Softmax 全局分母”，所以分布式 Attention 的全部巧思，就是一边传 
𝐾
,
𝑉
K,V，一边动态修正这个全局分母。

那么是否需要看一下这里的这些内容

那么，是否可以根据上面那一系列的内容，来判断当前的 context parallel 里的这个 readme 到底应该怎么改？ 和之前一样，还是在 Terminal 中整个显示出来，不要直接打开 ReadMe。

**助手 · 进度**

我会沿用 `repo-reading-chapter-flow`，在终端完整预览一版候选稿。章中继续跟住 `out_E`，让 §2.1 的 K/V 收发、§2.2 的因果筛选和 §2.3 的 softmax 分母连成一条线，再用 Picotron 源码核对哪些量跨卡传输、哪些量在 rank 1 本地计算。

源码里跨卡传的是 K/V。rank 1 用同一个 `Q_E` 为每块算出 `block_out` 和 `block_lse`，再在本地合并。我会把这点放进 §2.3，用一个例子解释为什么 E 在本地块内的权重可以是 1，合并后却变成 1/5。

**用户 · 中断后重发**

所以我是否可以理解为，这里 context parallel 主要需要依靠别的 rank 来给出相对应信息，唯一的一步是来自于这里的 self attention，从最终输出的单个 token 来的输出向量。这里只是一个输出向量，它并不是单个的 token，而这个输出向量是需要依靠之前所有的别的 token。

标准 Self-Attention 的数学公式写出来只有一行，但把序列切分到多张卡上之后，真正缺失的其实有两样东西：一半是显而易见的“别人的 
𝐾
,
𝑉
K,V”，另一半是很多人容易忽略的“Softmax 的全局分母”。

我们直接从公式展开，用分块矩阵把“缺失的东西”揪出来。

1. 标准 Self-Attention 的数学公式
矩阵形式大家都很熟：

Attention
(
𝑄
,
𝐾
,
𝑉
)
=
softmax
(
𝑄
𝐾
𝑇
𝑑
)
𝑉
Attention(Q,K,V)=softmax( 
d

​
 
QK 
T
 
​
 )V
为了看清跨 token 的依赖，我们把它拆成单个 token 
𝑖
i 的输出向量 
𝑜
𝑖
o 
i
​
 （假设是 Causal Attention，只看自己和前面的 token，记 
𝑠
𝑖
𝑗
=
𝑞
𝑖
⋅
𝑘
𝑗
𝑑
s 
ij
​
 = 
d

​
 
q 
i
​
 ⋅k 
j
​
 
​
 ）：

𝑜
𝑖
=
∑
𝑗
=
1
𝑖
exp
⁡
(
𝑠
𝑖
𝑗
)
⋅
𝑣
𝑗
∑
𝑡
=
1
𝑖
exp
⁡
(
𝑠
𝑖
𝑡
)
o 
i
​
 = 
∑ 
t=1
i
​
 exp(s 
it
​
 )
∑ 
j=1
i
​
 exp(s 
ij
​
 )⋅v 
j
​
 
​
 
请盯住这个分式里的分子和分母：

分子： 
𝑞
𝑖
q 
i
​
  和历史上每一个 
𝑘
𝑗
k 
j
​
  算相关性，再乘上对应的 
𝑣
𝑗
v 
j
​
  求和。

分母： 归一化常数 
𝑍
𝑖
=
∑
𝑡
=
1
𝑖
exp
⁡
(
𝑠
𝑖
𝑡
)
Z 
i
​
 =∑ 
t=1
i
​
 exp(s 
it
​
 )，保证所有注意力权重加起来等于 
1
1。

2. 把序列切分到两张卡上，到底缺失了什么？
假设序列总长度是 
𝑆
S，我们用 2 张卡做 Context Parallel：

GPU 0 拿着前半段：
𝑄
0
,
𝐾
0
,
𝑉
0
Q 
0
​
 ,K 
0
​
 ,V 
0
​
 

GPU 1 拿着后半段：
𝑄
1
,
𝐾
1
,
𝑉
1
Q 
1
​
 ,K 
1
​
 ,V 
1
​
 

现在站在 GPU 1 的视角，它要算后半段的输出 
𝑂
1
O 
1
​
 。按照完整的矩阵乘法，GPU 1 真正需要算的是：

𝑂
1
=
softmax
(
[
𝑄
1
𝐾
0
𝑇
𝑑
𝑄
1
𝐾
1
𝑇
𝑑
]
)
[
𝑉
0
𝑉
1
]
O 
1
​
 =softmax([ 
d

​
 
Q 
1
​
 K 
0
T
​
 
​
  
d

​
 
Q 
1
​
 K 
1
T
​
 
​
 ])[ 
V 
0
​
 
V 
1
​
 
​
 ]
如果不做任何通信，GPU 1 手里只有 
𝑄
1
,
𝐾
1
,
𝑉
1
Q 
1
​
 ,K 
1
​
 ,V 
1
​
 ，它缺失了两样致命的东西：

缺失一：分子里的跨卡信息（
𝐾
0
,
𝑉
0
K 
0
​
 ,V 
0
​
  缺失）
GPU 1 算不出 
𝑄
1
𝐾
0
𝑇
Q 
1
​
 K 
0
T
​
  ，也没有 
𝑉
0
V 
0
​
 。这意味着后半段 token 的语义里，完全丢失了前半段文本的加权信息。这部分就是你说的“对别的部分的 KV 的需要”。

缺失二：Softmax 的全局分母（
𝑍
𝑖
Z 
i
​
  缺失）
这是分布式 Attention 最核心的难点。哪怕 GPU 1 只想先把本地的 
𝑄
1
,
𝐾
1
,
𝑉
1
Q 
1
​
 ,K 
1
​
 ,V 
1
​
  算出来，它算出来的权重也是错的。

看回单个 token 
𝑖
i（在 GPU 1 上）的公式，完整的分母被切成了两半：

𝑍
𝑖
=
∑
𝑗
∈
GPU 0
exp
⁡
(
𝑠
𝑖
𝑗
)
⏟
缺失的远端分母 
𝑍
𝑖
(
0
)
+
∑
𝑗
∈
GPU 1
exp
⁡
(
𝑠
𝑖
𝑗
)
⏟
本地分母 
𝑍
𝑖
(
1
)
Z 
i
​
 = 
缺失的远端分母 Z 
i
(0)
​
 

j∈GPU 0
∑
​
 exp(s 
ij
​
 )
​
 
​
 + 
本地分母 Z 
i
(1)
​
 

j∈GPU 1
∑
​
 exp(s 
ij
​
 )
​
 
​
 
因为 Softmax 是沿序列维度的全局非线性归一化：

GPU 1 本地算出的注意力结果，分母是 
𝑍
𝑖
(
1
)
Z 
i
(1)
​
 。

如果它不知道远端的 
𝑍
𝑖
(
0
)
Z 
i
(0)
​
 （以及用于防止 exp 溢出的全局最大值 
𝑚
𝑖
m 
i
​
 ），它甚至连本地每个 token 该分到多大权重都定不下来。

这也是为什么分布式 Attention 不能像普通矩阵乘那样，各卡算完直接 AllReduce 相加——因为两边的分母根本不一样。

3. 分布式 Attention 是怎么补齐这两样东西的？
理解了上面两个缺失，再看 Context Parallel（如 Ring Attention）的设计，就完全透明了：

补齐 
𝐾
,
𝑉
K,V（解决缺失一）： 通过 Ring P2P 通信，把 GPU 0 的 
𝐾
0
,
𝑉
0
K 
0
​
 ,V 
0
​
  传给 GPU 1，让 GPU 1 算出缺失的 
𝑄
1
𝐾
0
𝑇
Q 
1
​
 K 
0
T
​
  和 
𝑉
0
V 
0
​
  的加权和。

修正分母（解决缺失二）： 借鉴 FlashAttention 的 Online Softmax 技巧。每张卡在算完一块 
𝐾
,
𝑉
K,V 时，不仅存下局部输出 
𝑂
local
O 
local
​
 ，还额外存下这块对应的最大值 
𝑚
m 和分母和 
𝑙
l（通常合写成一个标量 LSE，即 Log-Sum-Exp）。
当下一块 
𝐾
,
𝑉
K,V 传过来时，GPU 1 用新旧两块的 LSE 算出真正的全局分母，把之前算好的旧输出按比例缩放（Rescale），再加上新块缩放后的输出，就能无损还原出和单卡一模一样的 
𝑂
1
O 
1
​
 。

一句话点破：普通矩阵乘切分后缺的只是“加数”，算完直接加起来就行；但 Self-Attention 切分后，缺的是“别人的 
𝐾
,
𝑉
K,V”和“跨越整条序列的 Softmax 全局分母”，所以分布式 Attention 的全部巧思，就是一边传 
𝐾
,
𝑉
K,V，一边动态修正这个全局分母。

那么是否需要看一下这里的这些内容

那么，是否可以根据上面那一系列的内容，来判断当前的 context parallel 里的这个 readme 到底应该怎么改？ 和之前一样，还是在 Terminal 中整个显示出来，不要直接打开 ReadMe。

**助手 · 进度**

我会把完整候选稿直接打印在终端。重点是 §2.3 的这一步：rank 1 收到 A～D 的 K/V 后，怎样用同一个 `Q_E` 算出历史块的分母，再与本地块合成 `out_E`。

**助手 · 终端候选稿与回复**

你的理解适用于本章只启用 CP 的模型前向。每个查询产生一个向量，因果 self-attention 让它依赖自己和之前的可见位置。你提到的两个缺口要区分清楚：**K/V 从对端传来，整行的 softmax 分母由持有 Q 的 rank 用各块的分数在本地恢复。**

建议保留章首切片图和章中矩阵，让 §2.1 讲收发、§2.2 讲因果筛选，重点改写 §2.3 的分母与合并。下面是 `04-context-parallel/README.md` 的完整终端候选稿。

---

# Topic 02 · 并行训练 / 上下文并行（CP）

Step 008 跟着微批走过不同 GPU 上的模型层。这次看**同一层、同一条序列**。rank 0 负责 A～D 的输出，rank 1 负责 E～H 的输出。**E 的输出归 rank 1，而 E 可以看 A～E。两张卡怎样让 rank 1 算出与单卡数学等价的 `out_E`？**

本章读 Picotron 主仓 `59714b1b` 的训练前向，只画一条样本、一个注意力头。主例用 CP=2，TP=DP=PP=1。§2.1 临时扩成四卡来观察转发。[上一章 · 1F1B](../03-pipeline-parallel/steps/step-008-pipeline-parallel-1f1b/README.md) · [Picotron 阅读路线](../../../README.md)

**本章阅读目录**

```text
上下文并行
├─ §1  章首 · 同一条样本，两个 rank 各拿到什么？
├─ §2  章中 · 跟住 rank 1 上的 E
│  ├─ 主图  谁负责输出这一行？这一行需要看哪些列？
│  ├─ 2.1   K/V 怎样沿环到达持有 Q 的 rank？
│  ├─ 2.2   收到一块以后，E 能用其中哪些位置？
│  └─ 2.3   两个块内输出，怎样还原整行的 softmax？
└─ §3  章末 · 从样本切片回到 E 的预测
```

## 1. 章首 · 同一条样本，两个 rank 各拿到什么？

沿用 Step 003 的样本 `A B C D E F G H I`。它提供八个预测位置。两个 CP rank 的 `dp_rank` 相同，sampler 选中同一条样本。`collate_batch` 按 `cp_rank` 切序列，每个进程取四个位置。[进程组](../../../../../../../picotron/picotron/process_group_manager.py) · [样本选择与切片](../../../../../../../picotron/picotron/data.py)

```text
                 完整样本              CP rank 0      CP rank 1
input_ids        A B C D | E F G H     A B C D        E F G H
target_ids       B C D E | F G H I     B C D E        F G H I
position_ids     0 1 2 3 | 4 5 6 7     0 1 2 3        4 5 6 7
```

**D 预测 E**，所以 rank 0 切数据时就拿到了目标 E。**E 预测 F**，所以 rank 1 也已经拿到了目标 F。rank 1 缺的是计算 E 的注意力输出时要用的 A～D 的信息。

<details>
<summary>展开 collate_batch 的四行切片代码</summary>

```python
start_idx = pgm.process_group_manager.cp_rank * self.seq_length_per_gpu
end_idx = start_idx + self.seq_length_per_gpu
input_ids = batch_input_ids[:, start_idx:end_idx].contiguous()
target_ids = batch_input_ids[:, start_idx+1:end_idx+1].contiguous()
```

</details>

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

**CP 并行的是不同行的计算。** rank 0 算 D 的同时，rank 1 就能开始算 E。在本章只启用 CP 的 Llama 解码器层前向中，Q/K/V 投影、逐位置的归一化和 MLP 都能用本地位置的输入计算。进入 self-attention 时，E 要使用的五个亮格分布在两张卡上。[模型前向](../../../../../../../picotron/picotron/model.py)

| 跟住 E | 算出来的是什么 | 需要哪些输入 |
|---|---|---|
| `V_E` | E 这个位置提供的值向量 | rank 1 的本层输入 `x_E` 和值投影权重。`Q_E`、`K_E` 也各由本地投影得到 |
| `out_E` | 这一个注意力头在 E 位置的输出向量 | `Q_E` 给 A～E 的 K 打分，按同一行的 softmax 权重汇总 A～E 的 V |

后续模型层和词表投影才把 E 的隐藏状态变成预测 F 的 logits。下面先看 A～D 的 K/V 怎么过卡，再看 E 的五个权重怎样算完整。

### 2.1 K/V 怎样沿环到达持有 Q 的 rank？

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

看 **第 1 轮的 R1**。上一轮末尾收到的 ABCD，已经成了本轮手里的块。R1 把 ABCD 发给 R2，同时用自己的 Q[E..H] 和这个块计算。再看同一轮的 **R0**。它也发出手里的 MNOP，但 M～P 对 A～D 都是未来位置，因此跳过计算。**环决定发给谁，因果位置决定用哪一块。** 四卡共四轮，每个块传三次。同一轮里，R1 接收上一站的块到独立缓冲区，当前 K/V 同时可供发送和本地计算读取。[环上邻居](../../../../../../../picotron/picotron/process_group_manager.py) · [点对点收发](../../../../../../../picotron/picotron/context_parallel/cp_communications.py)

<details>
<summary>按图中的 ①②③ 对照 RingAttentionFunc.forward</summary>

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

`send_recv` 登记发送与接收，`commit()` 批量提交。当前块可供计算读取，接收缓冲区留给下一块。图中跨卡传递的是**同一次前向**刚算出的 K/V。逐 token 推理的 KV cache 则把已算出的 K/V 留给后续生成步复用。[环形前向](../../../../../../../picotron/picotron/context_parallel/context_parallel.py)

</details>

### 2.2 收到一块以后，E 能用其中哪些位置？

回到章首的**两张卡、八个输入位置**。对照主图的 Q_E 行，先看竖线右边，再看左边。

```text
轮次     rank 0 · 放大 D                  rank 1 · 放大 E
0        本地 ABCD → D 可用 A B C D        本地 EFGH → E 只可用 E
1        收到 EFGH → 整块跳过              收到 ABCD → E 可用 A B C D
```

第 0 轮，E 在本地块里只有一个可见位置，所以块内 softmax 给 E 的权重是 **1**，块内输出就是 `V_E`。第 1 轮，rank 1 用同一个 `Q_E` 给 A～D 打分，得到另一份块内输出。此时五个亮格都算到了，但这两份输出各自在自己的块内归一化。**怎样把“E 在本地块里占 100%”换算成“E 在完整一行里占多少”？**

### 2.3 两个块内输出，怎样还原整行的 softmax？

标准因果注意力写成 `O = softmax_逐行(QKᵀ / √d_head + M) @ V`。`d_head` 是一个头的维度，掩码 M 在可见位置为 0，在未来位置为负无穷。现在只展开**单卡应得到的 E 这一行**，下面的求和都取 E 可以看见的位置。

```text
s_Ej  = (Q_E · K_j) / √d_head
Z_E   = Σ exp(s_Ej)                         对 j = A…E 求和
out_E = [Σ exp(s_Ej) × V_j] / Z_E            用同一个分母归一化这五项
```

**“全局分母”只指当前样本、当前注意力头、当前查询的全部可见列。** E 有自己的 `Z_E`，F 另有自己的 `Z_F`。rank 1 收到 A～D 的 K/V 后，在本地用 `Q_E` 算出历史块的打分和分母。这样可以把 E 的完整分母拆成左、右两块来看。

```text
                               块内分母                        块内输出
本地块 {E}                     Z_本地 = exp(s_EE)               O_本地 = V_E
历史块 {A,B,C,D}               Z_历史 = Σ exp(s_Ej)             O_历史 = Σ exp(s_Ej) V_j / Z_历史
                                       历史块的两处 Σ 都只取 j = A…D

整行分母   Z_E   = Z_本地 + Z_历史
整行输出   out_E = (Z_本地 / Z_E) × O_本地 + (Z_历史 / Z_E) × O_历史
```

下面两种情况都是“一格对四格”。只改变 E 对自己的打分，两个块占整行的比例也随之改变。

| E 对五个位置的打分 | 本地块分母 | 历史块分母 | E 的完整输出 |
|---|---:|---:|---|
| 五个分数都是 0 | 1 | 4 | `(1/5) × V_E + (4/5) × O_历史` |
| E 对自己的分数是 ln(4)，对 A～D 的分数仍是 0 | 4 | 4 | `(1/2) × V_E + (1/2) × O_历史` |

第一行里，E 的块内权重 **1** 是正确的。历史块到达后，整行的分母是 5，E 的最终权重变成 **1/5**。两块已经各自除过一次分母，直接把两个输出做 SUM 会丢掉这个比例。

**对回源码。** `ring_attention_forward` 返回 `block_out` 和 `block_lse`。针对 E，前者是一个向量，后者是一个标量 `log(Z_块)`。每块先减去本块每行的最大分数来稳定计算，再用 LSE 保留分母信息。`update_out_and_lse` 随每块到达更新累计输出和累计 LSE，数学上实现上面的加权式。**K/V 从对端传来，两块的 LSE 都由持有 Q_E 的 rank 1 算出。** 这条前向路径无须额外跨卡归约分母或最大值。分块与单卡公式在数学上等价，浮点运算顺序会影响末位舍入。[块内计算与合并](../../../../../../../picotron/picotron/context_parallel/context_parallel.py)

<details>
<summary>从分块矩阵看 softmax 的方向，再对照源码中的两行更新</summary>

把 rank 1 的四个查询写成 `Q₁`。左边四列对应历史块，右边四列对应本地块。`M₁` 把本地块中不可见的未来位置置为负无穷。

```text
S₀ = Q₁ K₀ᵀ / √d_head
S₁ = Q₁ K₁ᵀ / √d_head + M₁

                                      ┌ V₀ ┐
O₁ = softmax_逐行([ S₀ | S₁ ])   @    │    │
                                      └ V₁ ┘
```

两个分数块各是 `[4,4]`，横向并列后是 `[4,8]`。softmax 沿每行的八列归一化，掩住的列权重为零。再乘上纵向叠放的 `[8,d_head]` 的 V，得到 `O₁[4,d_head]`，恰好是 rank 1 负责的四个输出向量。Picotron 逐块计算这条等式。源码中 `sigmoid(block_lse - current_lse)` 等于 `Z_新块 / (Z_已累计 + Z_新块)`，正好给出新块应占的比例。

```python
current_out = current_out - F.sigmoid(block_lse - current_lse) * (current_out - block_out)
current_lse = current_lse - F.logsigmoid(current_lse - block_lse)
```

</details>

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

沿 rank 1 这一列读到底，它始终负责 E 的输出。环送来了 A～D 的 K/V，整行 softmax 确定这四个值和 `V_E` 各占多少，最终的 `out_E` 留在 rank 1。[注意力输出与词表投影](../../../../../../../picotron/picotron/model.py) · [本地交叉熵](../../../../../../../picotron/train.py)

下一次从 `RingAttentionFunc.backward` 接续，跟踪 E 的损失怎样对 rank 0 提供的 K/V 产生梯度，以及训练循环如何同步模型参数梯度。固定版本的梯度桶使用 `cp_dp_group`，训练入口在 `dp_world_size > 1` 时安装它。CP=2、DP=1 的参数更新等价性仍待单独验证。[注意力反向](../../../../../../../picotron/picotron/context_parallel/context_parallel.py) · [梯度桶](../../../../../../../picotron/picotron/data_parallel/data_parallel.py) · [带读记录](flow.md)

## 确认写入上下文并行专题 README

**用户**

好的，那把这个部分先修改到当前的 README 当中。

**助手 · 进度**

我会把上一轮确认的完整候选稿写入上下文并行专题 README，再逐字核对正文、四卡时序图和 §2.3 的分母算例。

**助手 · 回复**

已将确认稿写入上下文并行专题 README，并逐字核对了终端预览与正文。§2.1 的四卡图展示 K/V 收发，§2.2 标出 E 可见的五个位置，§2.3 用两组分数说明 rank 1 怎样在本地恢复整行的 softmax 分母。[直接阅读 §2.3](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:143)

## 为什么固定环也接收未来的 K/V

**用户**

OK，我理解当前的 Self-Attention 过程当中需要别的 Rank 计算相同的部分，计算不同的 Context Range 的过程当中产生的 KV 的 Cache 用于计算完整的 Self-Attention 的公式。但是这里的 Rank 计算是需要同时发送和接收。因为在我的理解范围之内，它只需要向前发送就可以了，但它并不需要接收来自于它用不到的部分的 Attention。还是说这里的 Send and Receive 只是为了能够统一这边的通信操作？

**助手 · 进度**

我会对照源码里决定「收发」和「计算」的两个条件，用 rank 1 的两轮说明哪些接收有用，哪些来自固定环的调度。

**助手 · 回复**

**对，接收“这张卡用不到的未来块”，是 Picotron 采用统一环形调度的结果。** 接收历史块则有实际计算用途。各 rank 执行同一层，负责不同位置的输出。环上传的是本次前向刚算出的 **K/V 张量**，完整的注意力输出由持有 Q 的 rank 在本地算出。

只看四卡例子里的 **rank 1**。它负责 E～H，固定从 rank 0 收、向 rank 2 发：

| 轮次 | rank 1 发给 rank 2 | rank 1 从 rank 0 收到 | 收到这块有什么用？ |
|---|---|---|---|
| 第 0 轮 | EFGH | ABCD | **需要。** 下一轮用它计算 E～H 对 A～D 的注意力 |
| 第 1 轮 | ABCD | MNOP | **本地用不到。** M～P 都在 E～H 之后，下一轮跳过计算，按环继续转发 |

所以你说的“只向后面的 rank 发”在这个**连续切片、因果注意力**例子里可行。比如 MNOP 已经在最后一个 rank 上，数学上无需再绕回 rank 0。若采用只向后传历史块的调度，就可以省掉这次发送，以及 rank 0 与它配对的接收。

Picotron 的源码把两个判断分开了：**只要还有下一轮，各卡就登记一发一收；只有当前块对本地查询可见，才执行注意力计算。** 一发一收让 K/V 块沿环前进，异步提交让当前块的计算有机会与传输重叠。代价就是图中出现了“收到、却跳过计算”的块。[前向循环](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:30)

## Picotron 与 Megatron 的环形收发及序列布局

**用户**

那么也就是说，这里的具体的同相同发送并且一起接收的这个部分是 Pegatron 的单独实现，并不代表 Megatron 的实现对吗？

**助手 · 进度**

我会对照这套阅读材料固定的 Megatron Core 0.19.2，核对它支持哪些 CP 通信方式，以及选择环形 P2P 时是否也会一边发、一边收。

**助手 · 回复**

可以把 §2.1 的四轮图理解为 **Picotron 这份实现的执行顺序**。但环上的“一发一收”也是 Megatron Core 0.19.2 支持的做法。选择 `cp_comm_type="p2p"` 时，Megatron 同样沿环异步交换 K/V 块。它还支持 `all_gather`、`a2a` 和 `a2a+p2p`，具体调度取决于配置。[Megatron 的 CP 通信配置](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/transformer_config.py#L879-L893)

你刚才追问的 **“rank 1 发给 rank 0 的块究竟有没有用”**，还取决于 token 怎样分给两张卡。用同一条 A～H 对照：

| 两卡切法 | rank 0 持有 | rank 1 持有 | rank 0 用得上 rank 1 的 K/V 吗？ |
|---|---|---|---|
| Picotron 本章的连续切片 | A B C D | E F G H | 全是未来位置，收到后整块跳过 |
| Megatron 的一种因果负载均衡切法 | A B ＋ G H | C D ＋ E F | 用得上。rank 0 要算 G、H，它们都能看 C～F |

第二行来自 Megatron 的序列分片代码：先分成 `2 × CP` 个块，再给每个 rank 配一前一后两个块。所以 **“沿环发送并接收”可以是两者共有的机制，而“rank 0 收到后整块跳过”是当前连续切片例子的具体结果。** [Megatron 的前后配对切片](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/utils.py#L2256-L2310)

## 从一行 attention 的依赖理解通信与计算重叠

**用户**

好的，我明白了。但是不可否认的是，Megatron 一样的话，就应该每次在计算过程当中，如果是均衡切割的话，AB 计算完了之后，传给了 Rank，G 也传给了 Rank，但是对应的 Attention，总觉得还是会更加麻烦一点点。
我们可以理解 5.1 的部分如何达到下一个 rank 的内容，它就已经结束了。也就是说，在 2.0 传输完之前就已经符合了当前 self-attention 所需要的计算，那么它完全可以先开始计算，之后才开始发送这边对应的 KV Cache。然后其次是这里的 eH 的部分，eH 的部分拿到了之后也可以先开始自行计算这边的 attention，然后再考虑把这里对应的部分传出去。或者说，KV Cache 里面可以有并行的部分，因为通信和计算这两者可以并行，这是我的理解。
所以我觉得我们是不是从一开始漏掉了一点点，或者说长期太久没有看，关于 attention 的这个公式就忘记掉了某些部分的内容。

**助手 · 进度**

我会用 Megatron 均衡切片里的 G 这一行，把公式和时间顺序对上：哪些量一算好就能发，哪些计算可以先做，哪些结果要等远端块到达。

**助手 · 回复**

对，**通信和计算可以重叠**。你说的“AB 计算完了”要具体到一个量：**只要 A、B 的 K/V 投影算好了，就可以发送；发送无须等待 A、B 的 attention 输出。** 同一份 K/V 可以一边被通信操作读取，一边被本地计算读取。

用刚才 Megatron 的均衡切片看这件事。rank 0 持有 **A、B、G、H**，rank 1 持有 **C、D、E、F**。同在 rank 0 上，B 和 G 的情况就不同：

| rank 0 要算哪一行 | 通信完成前，本地已经能算什么？ | 还需要等什么？ |
|---|---|---|
| B 的输出 | B 只看 A、B，两者的 K/V 都在本地。这一行可以算完整 | 这一行没有远端依赖 |
| G 的输出 | G 可以先用本地 A、B、G 的 K/V 算一部分。H 在 G 之后，被掩住 | 等 C、D、E、F 的 K/V 到达，才能补齐这一行 |

**公式里值得找回的是这一点：G 对每个位置的打分可以单独算，G 的最终输出要按整行归一化。** 写成两行就是：

```text
每一项先算     s_Gj = (Q_G · K_j) / √d_head
整行再合并     out_G = Σ[exp(s_Gj) × V_j] / Σ exp(s_Gj)     j 取 A～G
```

所以 rank 0 手里有 A、B、G 时，就能算这三项对**分子和分母**的贡献。等远端四项到齐，再合成完整的 `out_G`。这也解释了你说的“可以先开始计算”：**可以先算手里已有的项。**

回到 §2.1，Picotron 选择的实际顺序是 **先发起异步收发 → 用当前 K/V 块计算 → 等收发完成 → 换下一块**。从数据依赖上，先算本地块再发送也成立，但等算完才发会推迟对端拿到数据。源码把发送提早，正是为了给两件事留下重叠的机会。[Picotron 前向循环](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:30)

## 用分子与分母的贡献连接通信和合并公式

**用户**

标准 Self-Attention 的数学公式写出来只有一行，但把序列切分到多张卡上之后，真正缺失的其实有两样东西：一半是显而易见的“别人的 
𝐾
,
𝑉
K,V”，另一半是很多人容易忽略的“Softmax 的全局分母”。

我们直接从公式展开，用分块矩阵把“缺失的东西”揪出来。

1. 标准 Self-Attention 的数学公式
矩阵形式大家都很熟：

Attention
(
𝑄
,
𝐾
,
𝑉
)
=
softmax
(
𝑄
𝐾
𝑇
𝑑
)
𝑉
Attention(Q,K,V)=softmax( 
d

​
 
QK 
T
 
​
 )V
为了看清跨 token 的依赖，我们把它拆成单个 token 
𝑖
i 的输出向量 
𝑜
𝑖
o 
i
​
 （假设是 Causal Attention，只看自己和前面的 token，记 
𝑠
𝑖
𝑗
=
𝑞
𝑖
⋅
𝑘
𝑗
𝑑
s 
ij
​
 = 
d

​
 
q 
i
​
 ⋅k 
j
​
 
​
 ）：

𝑜
𝑖
=
∑
𝑗
=
1
𝑖
exp
⁡
(
𝑠
𝑖
𝑗
)
⋅
𝑣
𝑗
∑
𝑡
=
1
𝑖
exp
⁡
(
𝑠
𝑖
𝑡
)
o 
i
​
 = 
∑ 
t=1
i
​
 exp(s 
it
​
 )
∑ 
j=1
i
​
 exp(s 
ij
​
 )⋅v 
j
​
 
​
 
请盯住这个分式里的分子和分母：

分子： 
𝑞
𝑖
q 
i
​
  和历史上每一个 
𝑘
𝑗
k 
j
​
  算相关性，再乘上对应的 
𝑣
𝑗
v 
j
​
  求和。

分母： 归一化常数 
𝑍
𝑖
=
∑
𝑡
=
1
𝑖
exp
⁡
(
𝑠
𝑖
𝑡
)
Z 
i
​
 =∑ 
t=1
i
​
 exp(s 
it
​
 )，保证所有注意力权重加起来等于 
1
1。

2. 把序列切分到两张卡上，到底缺失了什么？
假设序列总长度是 
𝑆
S，我们用 2 张卡做 Context Parallel：

GPU 0 拿着前半段：
𝑄
0
,
𝐾
0
,
𝑉
0
Q 
0
​
 ,K 
0
​
 ,V 
0
​
 

GPU 1 拿着后半段：
𝑄
1
,
𝐾
1
,
𝑉
1
Q 
1
​
 ,K 
1
​
 ,V 
1
​
 

现在站在 GPU 1 的视角，它要算后半段的输出 
𝑂
1
O 
1
​
 。按照完整的矩阵乘法，GPU 1 真正需要算的是：

𝑂
1
=
softmax
(
[
𝑄
1
𝐾
0
𝑇
𝑑
𝑄
1
𝐾
1
𝑇
𝑑
]
)
[
𝑉
0
𝑉
1
]
O 
1
​
 =softmax([ 
d

​
 
Q 
1
​
 K 
0
T
​
 
​
  
d

​
 
Q 
1
​
 K 
1
T
​
 
​
 ])[ 
V 
0
​
 
V 
1
​
 
​
 ]
如果不做任何通信，GPU 1 手里只有 
𝑄
1
,
𝐾
1
,
𝑉
1
Q 
1
​
 ,K 
1
​
 ,V 
1
​
 ，它缺失了两样致命的东西：

缺失一：分子里的跨卡信息（
𝐾
0
,
𝑉
0
K 
0
​
 ,V 
0
​
  缺失）
GPU 1 算不出 
𝑄
1
𝐾
0
𝑇
Q 
1
​
 K 
0
T
​
  ，也没有 
𝑉
0
V 
0
​
 。这意味着后半段 token 的语义里，完全丢失了前半段文本的加权信息。这部分就是你说的“对别的部分的 KV 的需要”。

缺失二：Softmax 的全局分母（
𝑍
𝑖
Z 
i
​
  缺失）
这是分布式 Attention 最核心的难点。哪怕 GPU 1 只想先把本地的 
𝑄
1
,
𝐾
1
,
𝑉
1
Q 
1
​
 ,K 
1
​
 ,V 
1
​
  算出来，它算出来的权重也是错的。

看回单个 token 
𝑖
i（在 GPU 1 上）的公式，完整的分母被切成了两半：

𝑍
𝑖
=
∑
𝑗
∈
GPU 0
exp
⁡
(
𝑠
𝑖
𝑗
)
⏟
缺失的远端分母 
𝑍
𝑖
(
0
)
+
∑
𝑗
∈
GPU 1
exp
⁡
(
𝑠
𝑖
𝑗
)
⏟
本地分母 
𝑍
𝑖
(
1
)
Z 
i
​
 = 
缺失的远端分母 Z 
i
(0)
​
 

j∈GPU 0
∑
​
 exp(s 
ij
​
 )
​
 
​
 + 
本地分母 Z 
i
(1)
​
 

j∈GPU 1
∑
​
 exp(s 
ij
​
 )
​
 
​
 
因为 Softmax 是沿序列维度的全局非线性归一化：

GPU 1 本地算出的注意力结果，分母是 
𝑍
𝑖
(
1
)
Z 
i
(1)
​
 。

如果它不知道远端的 
𝑍
𝑖
(
0
)
Z 
i
(0)
​
 （以及用于防止 exp 溢出的全局最大值 
𝑚
𝑖
m 
i
​
 ），它甚至连本地每个 token 该分到多大权重都定不下来。

这也是为什么分布式 Attention 不能像普通矩阵乘那样，各卡算完直接 AllReduce 相加——因为两边的分母根本不一样。

3. 分布式 Attention 是怎么补齐这两样东西的？
理解了上面两个缺失，再看 Context Parallel（如 Ring Attention）的设计，就完全透明了：

补齐 
𝐾
,
𝑉
K,V（解决缺失一）： 通过 Ring P2P 通信，把 GPU 0 的 
𝐾
0
,
𝑉
0
K 
0
​
 ,V 
0
​
  传给 GPU 1，让 GPU 1 算出缺失的 
𝑄
1
𝐾
0
𝑇
Q 
1
​
 K 
0
T
​
  和 
𝑉
0
V 
0
​
  的加权和。

修正分母（解决缺失二）： 借鉴 FlashAttention 的 Online Softmax 技巧。每张卡在算完一块 
𝐾
,
𝑉
K,V 时，不仅存下局部输出 
𝑂
local
O 
local
​
 ，还额外存下这块对应的最大值 
𝑚
m 和分母和 
𝑙
l（通常合写成一个标量 LSE，即 Log-Sum-Exp）。
当下一块 
𝐾
,
𝑉
K,V 传过来时，GPU 1 用新旧两块的 LSE 算出真正的全局分母，把之前算好的旧输出按比例缩放（Rescale），再加上新块缩放后的输出，就能无损还原出和单卡一模一样的 
𝑂
1
O 
1
​
 。

一句话点破：普通矩阵乘切分后缺的只是“加数”，算完直接加起来就行；但 Self-Attention 切分后，缺的是“别人的 
𝐾
,
𝑉
K,V”和“跨越整条序列的 Softmax 全局分母”，所以分布式 Attention 的全部巧思，就是一边传 
𝐾
,
𝑉
K,V，一边动态修正这个全局分母。
能否借鉴一下这里的内容呢

**助手 · 进度**

我会对照现有 §2.3 和 Picotron 的合并代码，找出你这段推导里最值得补进去的一步，先在终端展示候选段落。

**助手 · 终端候选段落与回复**

可以。最值得借鉴的是把分子和分母**并排拆开**。现有 §2.3 已经写出了两块输出怎样加权，但从“收到 A～D 的 K/V”直接跳到了合并公式。中间补上这一步，就能同时解释两个问题：为什么通信完成前可以先算，以及为什么两个块内输出不能直接相加。

建议在 §2.3 的单行公式之后，用下面这段替换现有的“块内分母／块内输出”图，接回原有的 1/5 和 1/2 算例。

**固定 rank 1 的 `Q_E`。当 A～D 的 K/V 还在路上时，分式里哪些项已经能算？**

令 `a_j = exp((Q_E · K_j) / √d_head)`。每个可见位置 j 都贡献两样东西：给分子一个向量 `a_j × V_j`，给分母一个标量 `a_j`。E 可以看 A～E，所以 rank 1 按两轮把这五项补齐。

```text
rank 1 的同一个 Q_E       分子贡献 N（向量）              分母贡献 Z（标量）

第 0 轮 · 本地只有 E      N_本地 = a_E × V_E              Z_本地 = a_E
第 1 轮 · 收到 A～D       N_历史 = Σ a_j × V_j            Z_历史 = Σ a_j
                                  两处 Σ 都取 j ∈ {A,B,C,D}

整行输出                  out_E = (N_本地 + N_历史) / (Z_本地 + Z_历史)
```

**第 0 轮已经可以算，只是还不能定下 E 在整行里的权重。** 在本地块里，E 的权重是 `a_E / a_E = 1`，块内输出就是 `V_E`。收到历史块后，同一项在整行里的权重变成 `a_E / (a_E + Z_历史)`。这里的“全局”指这个注意力头里 **E 这一行的所有可见位置**。

**对回 Picotron。** 源码逐块保留 `block_out = N_块 / Z_块` 和 `block_lse = log(Z_块)`。因此，可直接相加的是上图中的**分子贡献和分母贡献**。对已经归一化的块内输出，要按各块分母占整行分母的比例合并：

```text
Z_E   = Z_本地 + Z_历史
out_E = (Z_本地 / Z_E) × O_本地 + (Z_历史 / Z_E) × O_历史
```

这也把“两个缺口”说得更准确了：**跨卡传来的是历史位置的 K/V。历史块对分子和分母各贡献多少，都由 rank 1 用自己的 `Q_E` 算出。** 源码在块内用最大值稳定地计算 LSE，再在 rank 1 本地合并，无须另做一次全局最大值或分母的通信。[块内计算](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:121) · [合并两块](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:165)

## §2.3 的阅读层次：先看 E 的权重，再展开推导

**用户**

我总觉得这里有些地方不太对，显得有点不能叫冗余，而是全挤在一块的感觉。虽然说往下拉其实也没有很多东西，但是感觉就是不太对。

**助手 · 进度**

我会从 §2.2 的最后一句接着读，看看 §2.3 在哪里让读者同时追太多东西，再把重新排过的 §2.3 打印在终端里。

**助手 · 终端候选稿与回复**

我觉得挤的地方在 **§2.2 到 §2.3 的转场**。§2.2 最后已经把目光落在 E 上，问的是“刚才还占 100% 的 E，等 A～D 到了以后占多少？”可翻到 §2.3，第一眼先看见整张矩阵公式，接着又要认 `Z`、两块输出和 LSE。读者要等到算例才重新找到 E。

我建议把算例提前。**默认展开时只看 E 的权重怎么变**，图下面用一句话接回 Picotron。想知道为什么能这样合并时，再打开推导。终端候选稿如下。

### 2.3 两个块内输出，怎样还原整行的 softmax？

先假设 `Q_E` 对 A～E 的打分都是 0。取指数后，每个位置都贡献 1。站在 rank 1，盯住 E 的那一份：

```text
                               A    B    C    D  │  E       E 的权重
第 0 轮   只算了本地块          ·    ·    ·    ·  │  1       1 / 1 = 100%
第 1 轮   加入历史块            1    1    1    1  │  1       1 / 5 =  20%
```

**E 自己贡献的 1 从头到尾都没变，变的是分母，从 1 变成了 5。** 因此完整输出里，`V_E` 占 1/5，A～D 的块内平均输出占 4/5。实际打分会变，比例也会变。例如只把 E 的打分提高到 `ln(4)`，E 就贡献 4，与 A～D 合计的 4 各占一半。

Picotron 让 rank 1 在每轮留下一份块内输出 `block_out`，以及这一块分母的对数 `block_lse`。下一块 K/V 到达后，rank 1 就能算出两块各占多少，在本地合成 `out_E`。[块内计算与合并](../../../../../../../picotron/picotron/context_parallel/context_parallel.py)

<details>
<summary>为什么两个块内输出要按分母加权？</summary>

固定同一个查询 `Q_E`。对每个可见位置 j，令 `a_j = exp((Q_E · K_j) / √d_head)`。每个位置给分子一个向量，给分母一个标量。

```text
                        分子 N                     分母 Z
本地块 {E}              a_E × V_E                  a_E
历史块 {A,B,C,D}        Σ a_j × V_j                Σ a_j       （j 取 A～D）

out_E = (N_本地 + N_历史) / (Z_本地 + Z_历史)
```

源码里的块内输出已经除过自己的分母，即 `O_块 = N_块 / Z_块`。把 `N_块 = Z_块 × O_块` 代回上式，就得到：

```text
Z_E   = Z_本地 + Z_历史
out_E = (Z_本地 / Z_E) × O_本地 + (Z_历史 / Z_E) × O_历史
```

这个分母属于 E 这一行。F 用自己的 `Q_F` 打分，也会算出自己的分母。

</details>

<details>
<summary>放回分块矩阵，怎样对应到源码？</summary>

rank 1 的四个查询组成 `Q₁`。它们分别与历史块、本地块打分，得到两块 `[4,4]` 的矩阵：

```text
S₀ = Q₁ K₀ᵀ / √d_head
S₁ = Q₁ K₁ᵀ / √d_head + M₁                  M₁ 掩住本地块的未来位置

                                      ┌ V₀ ┐
O₁ = softmax_逐行([ S₀ | S₁ ])  @     └ V₁ ┘
```

每行沿左右两块的八列归一化，可见位置参与求和，未来位置的权重为零。Picotron 分块求同一个结果。块内先减本行最大分数来稳定计算；合并时，源码用 `sigmoid(block_lse - current_lse)` 得到新块的占比 `Z_新块 / (Z_已累计 + Z_新块)`。

```python
current_out = current_out - F.sigmoid(block_lse - current_lse) * (current_out - block_out)
current_lse = current_lse - F.logsigmoid(current_lse - block_lse)
```

</details>

## 整章排版预览：章首、章中与章末的视觉边界

**用户**

我的意思是，这一章整体感觉有点冗余
或者是否在考虑在不同章节之间用线隔开，或者说通过空行的方式让视觉上这个 Markdown 文件更加可读呢？

**助手 · 进度**

我会把整章当作连续滚动的页面来看，重点看目录、章首、章中和章末之间的边界，也看哪些图下说明可以缩短。先在终端预览排版。

**助手 · 终端排版预览与回复**

上一轮我把问题看窄了。你说的是整章翻下来的感觉：章首刚读完切片图，章中就出现注意力矩阵、四卡时间图、两卡算例和公式。它们各有用途，但图下面的文字常常又走一遍图里的步骤，读者很难感觉到“这一段读完了”。

**我建议大段之间用横线，小节之间用留白，图下面只留一个值得看的观察点。** 具体在目录后、§2 前、§3 前各放一条 Markdown 横线 `---`，前后各空一行。§2.1～§2.3 沿着同一个 E 往下读，用三级标题和段落间的一行留白就够了。连续增加多个空行在原始 Markdown 里看得见，渲染后通常不会产生同等高度的空白。

**整章默认展开时的终端排版预览**（方括号标出图和折叠内容的位置）：

```text
导言
阅读目录

────────────────────────────────────────────────────
§1  章首 · 同一条样本，两个 rank 各拿到什么？

    [A～I 的输入、目标与位置切片图]

    rank 1 已经拿到预测目标 F。计算 E 时，它还需要 A～D 的信息。

    ▸ collate_batch 的切片代码

────────────────────────────────────────────────────
§2  章中 · 跟住 rank 1 上的 E

    [八行八列的因果注意力矩阵]

    横读 Q_E：五个亮格里，E 在本地，A～D 在另一张卡上。


    2.1  K/V 怎样沿环到达？

         [四卡、四轮的收发图]

         只看第 1 轮：R1 一边使用 ABCD，一边把它转发给 R2。
         ▸ 对照 forward 的收发、计算与换块


    2.2  收到一块以后，E 能用哪些位置？

         [两卡、两轮的可见位置图]

         本地块里 E 占 100%。加入 A～D 后，E 在整行里占多少？


    2.3  两个块内输出，怎样合成 out_E？

         [等分算例：E 的分母从 1 变成 5]

         E 自己贡献的 1 没变，完整输出中 V_E 的权重变成了 1/5。
         ▸ 为什么要按两个块的分母加权？
         ▸ 分块矩阵与 Picotron 的 LSE 更新


────────────────────────────────────────────────────
§3  章末 · 从样本切片回到 E 的预测

    [完整前向图：输入切片 → K/V 收发 → 合并 out_E → logits → 目标 F]

    下一问：E 的损失怎样对 rank 0 提供的 K/V 产生梯度？
```

其中最值得精简的是 **§2.1 四卡图下面的长段落**。正文留下“R1 同时使用和转发 ABCD”这个读图动作；接收缓冲区、`commit()` 和 `wait()` 的说明放进紧邻的源码折叠块。章末那张图则值得保留，它让读者从局部的 `out_E` 回到训练目标 F。这样横线标出章节边界，留白给图和结论各自一个位置，技术细节也仍然找得到。

## 按整章排版预览重构 README

**用户**

好的，那么按照你的想法，把这里的 MD 文件重构一下吧。

**助手 · 进度**

我会按确认的排版重构整章：用三条横线标出章首、章中和章末，保留已讨论的图，把 §2.1 的收发细节和 §2.3 的数学推导放进对应的折叠块。完成后会核对默认展开时的阅读顺序。

**助手 · 回复**

已重构整章 README。目录后、章中前和章末前各有一条分隔线，图下只保留读图提示。§2.1 可展开查看收发代码，§2.3 先展示 E 的权重怎样从 1 变成 1/5，再分别展开分母推导和 LSE 更新。[查看整章](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md)

## 本地 README 与 Hugo 网页预览

**用户**

为什么最近每次都这么慢？为什么要跑 Hugo？为什么要 Curl？这个 Server。

**助手 · 进度**

上一轮改的是本地 README，但我启动了网站预览，还检查了两次本机端口。额外耗时主要出在这里。

**助手 · 回复**

我把本地 README 修改走成了网站预览流程。仓库的 `AGENTS.md` 在「开发前的本地预览」里把阅读材料开发也列入了 Hugo 预览范围，所以我先用 `curl` 检查 1313 端口，连不上就启动 Hugo，再用 `curl` 确认网页能访问。上一轮这几次涉及权限审核的调用合计约 **16 秒**。

问题是，最后检查的是 **Picotron Step 001 的网页**，你让我改的是 **Context Parallel 的本地 README**。即使网页返回成功，也验证不了这份 README 的排版。这部分时间花错了。

以后这套 Picotron 本地带读和 Markdown 修改，我会直接查相关源码、改文档、核对改动并记录到 `flow.md`。只有任务涉及 Hugo 网页预览时，才启动服务和检查端口。

## 把 §2.1 的同一个循环读成 §2.2 和 §2.3

**用户**

我其实觉得 2.1 部分的代码可以用来理解 2.2 的部分，或者说 2.3 的内容。我能不能用 2.1 来理解 2.3 的内容，还是用来理解 2.2 的内容？

**助手 · 进度**

我会把 §2.1 循环中的判断、块内计算和合并分别对到 §2.2、§2.3，继续用 rank 1 上的 E 来读。

**助手 · 回复**

**两个都可以。建议先用 §2.1 的循环读懂 §2.2，再沿同一段代码进入 §2.3。** §2.2 的判断直接写在循环里；§2.3 的合并入口也在循环里，具体怎么算，要打开被调用的函数。

回到两卡例子，固定 rank 1 上的 `Q_E`，只看循环中间这几行。[Picotron 前向循环](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:36)

```python
if not is_causal or step <= comm.rank:                  # §2.2  这一整块要不要算？
    block_out, block_lse = ring_attention_forward(
        q, k, v, sm_scale, is_causal and step == 0      # §2.2  块内要不要遮住未来位置？
    )
    out, lse = update_out_and_lse(out, lse, block_out, block_lse)  # §2.3  怎样合并？
```

**读 §2.2 时，盯住 `step`。** 第 0 轮，rank 1 手里是 EFGH，块内因果掩码开启，所以 E 只能看 E。第 1 轮，手里换成 ABCD，`1 <= 1` 成立，整块参与计算。这四个位置都早于 E，块内掩码关闭。现在你已经回答了 §2.2：**哪五个位置参与？**

**读 §2.3 时，盯住返回值。** 每轮的 `block_out` 是当前块内的输出向量，`block_lse` 记录这一行块内分母的对数。第 0 轮只有本地块，`update_out_and_lse` 直接留下它的结果；第 1 轮再用两个块的分母确定各自占比。假设五个位置打分相同，本地块占 1/5，ABCD 块占 4/5。这一行调用正好承接 §2.3：**同样五个位置，怎样合成一个 `out_E`？** [块内返回值](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:121) · [首次保存与后续合并](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:165)

### 讨论 · 在 §2.1 之前读公式

用户：首先，图中的概念比较好理解。也就是说，Attention 中，别的 Token，或者说别的 Embedding，在别的 Rank 上，那么需要计算对应的 Self-Attention 的值，就需要拿别的地方的 KV 用来计算，所以就有了 2.2 上面部分的接收部分的代码。然后收到一块之后，E 还能用哪些 Wage？但我觉得是否应该在 2.1 的正上方先给出一个非常标准的数学公式，也就是说计算 Self-Attention 的部分。
请在 Terminal 中打出来，并考虑到 Markdown 文档中会变成的样子，最好考虑一下 Terminal 是否能渲染数学公式。

助手：我先在终端预览公式和 E 的例子，再对照 Markdown 里的显示方式。

```text
单头因果 Self-Attention

O = softmax_rows(QKᵀ / √dₖ + M) V

只看 rank 1 上的 E，把 softmax 的这一行展开

       exp(s_EA)v_A + exp(s_EB)v_B + exp(s_EC)v_C + exp(s_ED)v_D + exp(s_EE)v_E
o_E = ──────────────────────────────────────────────────────────────────────────
          exp(s_EA) + exp(s_EB) + exp(s_EC) + exp(s_ED) + exp(s_EE)

s_Ej = q_E · k_j / √dₖ。M 是因果掩码，可见位置取 0，未来位置取 −∞。
rank 1 本地有 EFGH，E 只用 E。rank 0 持有 ABCD，E 需要这四个位置的 K 和 V。
五项共用一个分母，结果 o_E 是 E 在这个注意力头上的输出向量。
```

我建议把标准公式放在**章中主图之后、§2.1 标题之前**。现在它在 §2.3 后面的推导里。提前看到公式，你带着一个具体问题读收发代码就够了：**rank 1 已经有了 E 的查询向量，要算出 E 的输出，还缺公式里的哪几项？**

普通终端直接打印 Markdown 时会原样显示 LaTeX，所以刚才的终端预览用了一条横线画分数。在支持数学渲染的 Markdown 里，同一段可以这样呈现：

**单头因果 Self-Attention**

$$
O=\operatorname{softmax}_{\mathrm{row}}\!\left(\frac{QK^\top}{\sqrt{d_k}}+M\right)V
$$

只看 E 这一行。令 $s_{Ej}=q_E^\top k_j/\sqrt{d_k}$。因果掩码 $M$ 让 E 只能看 A 到 E，五个位置共用一个分母：

$$
o_E=
\frac{
\overbrace{\sum_{j\in\{A,B,C,D\}} e^{s_{Ej}}v_j}^{\text{rank 0 的 KV}}
+
\overbrace{e^{s_{EE}}v_E}^{\text{rank 1 的 KV}}
}{
\sum_{j\in\{A,B,C,D\}} e^{s_{Ej}}+e^{s_{EE}}
}
$$

这样就能把你提到的两个动作分清楚。**§2.1 看“块怎么到”**：rank 1 保留自己的 $q_E$，接收 rank 0 的 ABCD 块。**§2.2 看“到了以后用哪些位置”**：本地 EFGH 只用 E，收到的 ABCD 四个都用。等读到 **§2.3**，再回看分式里的同一个分母，理解为什么两个块内输出要按各自的分母占比合并。

### 公式位置确认

用户：的张主图会吗

用户：放在章中图后面吗

用户：放在章中图后面吧

助手：我把公式放在章中主图之后、§2.1 标题之前，用 E 这一行接到后面的收发代码。

助手：已把标准 Self-Attention 公式和 E 的单行展开式放在章中主图之后、§2.1 之前。图里的五个亮格对应公式里的五项，共用一个分母。[查看 README](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:72)

用户：好的，但这里的 QQK、QKV 我可以理解，下面除以 Delta D 我也可以理解，Soft Mask 我也可以理解，但这里的 M 是什么东西啊？

助手：我们就看图里 E 这一行，算一下加上 M 之后会发生什么。

助手：**M 是因果掩码矩阵。** 横读章中图的 E 行，它就是把 ● 写成 0，把 · 写成 −∞。这行规定了 E 可以看 A、B、C、D 和自己。

```text
位置             A      B      C      D      E      F      G      H
原始打分        s_EA   s_EB   s_EC   s_ED   s_EE   s_EF   s_EG   s_EH
加上的 M           0      0      0      0      0     −∞     −∞     −∞
送入 softmax    s_EA   s_EB   s_EC   s_ED   s_EE    −∞     −∞     −∞
```

**为什么用这两个值？** 加 0 会保留原来的打分。加 −∞ 后，softmax 算指数时得到 0，所以 F、G、H 的注意力权重都是 0。剩下五个位置按各自的打分分配权重，合起来是 1。

对回 §2.2，rank 1 算本地块 EFGH 时，E 这一行的掩码是 `[0, −∞, −∞, −∞]`。收到 ABCD 时，这四个位置都早于 E，对应的掩码全是 0，整块都可以参与。

用户：你在外面直接加一个 Mask 可不好了吗？你在里面加一个这个 M 不太对啊，我还以为加了什么数字对吧？

助手：我用 `mask_future(...)` 把掩码的作用位置写出来。

助手：可以。把 **Mask 写在打分矩阵外面、softmax 里面**，会更直观：

```text
scores  = QKᵀ / √d_head
weights = softmax_rows(mask_future(scores))
output  = weights @ V
```

这里的 `mask_future` 表示“把未来位置的打分设成 −∞”。看 E 这一行，它保留 A～E 的打分，把 F～H 设成 −∞，然后 softmax 只在 A～E 之间分配权重。

你看到原式里的 `+ M`，理解成“加了数字”，其实读对了。那是同一操作的数学写法，每个可见位置加 0，每个未来位置加 −∞。我建议章中主图下用上面这三行，读起来更顺。

用户：那你打算怎么做呢？或者怎么写？这个，而且这个因果严马，其实就是一个三角矩阵嘛。

助手：我把候选写法打印在终端里，直接对照章中图的下三角和 E 这一行。

我建议保留章中主图，在图下用这段话引出公式：

**沿主图的下三角读 Self-Attention。** 行是查询位置，列是它要看的位置。每一行都能看自己和前面的位置，所以图里的 ● 连起来，正好是一个包含主对角线的下三角。

```text
scores  = QKᵀ / √d_head                 每个查询对每个位置打分
weights = softmax_rows(mask_future(scores))
output  = weights @ V                    每行按自己的权重对 V 求加权和
```

沿图看 E 这一行，`mask_future` 保留 A～E 的打分，把 F～H 的打分设为 −∞。随后 softmax 给 F～H 的权重为 0，给 A～E 的五个权重之和为 1。

这里说的“下三角”指**允许关注的位置**。如果把掩码画成 1 表示允许、0 表示屏蔽，它就是下三角的 0/1 矩阵。用原公式的加法写法时，同一片下三角填 **0**，上三角填 **−∞**。

后面直接接已有的 E 输出分式。这样先从图读出“哪五项参与”，再从分式看出“这五项共用一个分母”。

用户：但这个样子就把原来的一个数学公式给直接切割了，是不是不太好？能不能就直接使用 Soft Max？ mask

助手：我把 `mask` 直接写进 softmax 的括号里，保留一行完整公式。

可以。章中图下面保留一行完整公式，把因果掩码直接写成作用在打分矩阵上的操作：

$$
O=\operatorname{softmax}_{\mathrm{row}}\!\left(
\operatorname{mask}_{\mathrm{causal}}\!\left(\frac{QK^\top}{\sqrt{d_{\mathrm{head}}}}\right)
\right)V
$$

图里的下三角就是 \(\operatorname{mask}_{\mathrm{causal}}\) 保留的位置。看 E 这一行，mask 保留 A～E 的打分，把 F～H 设为 \( -\infty \)。接着 softmax 在 A～E 这五个位置之间分配权重，最后用这些权重对五个 V 向量求加权和，得到 E 的输出向量。

我建议用这一行替换主图下带 `+ M` 的总公式，后面直接接已有的 E 分式。

用户：好的，那么用这个来替代一下。

助手：我会替换章中主图下的总公式，并把紧接着的掩码说明对齐到图里的下三角。

助手：已将章中主图下的总公式替换为一行完整的 `softmax(mask_causal(…)) V`，并说明了因果掩码如何保留下三角的打分。往下就能对照 E 的五项分式。[查看 README](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:72)

用户：好的，那么看一下下一部分吧。在这里的 KV 其实就是说 2.1 的话，就是通过登记在当前块，然后发送给下一块来接收，如果能够计算的属于对应区间的，那就可以用这个 Q 来进行计算。
但这个 ring attention function 我其实还是有点没太理解他这边到底在看什么。
或者说，就是在传给下一个部分的情况下，那么是否会需要考虑到这里在做某一个具体的事情？
我的意思是说，这边的代码读起来没有那么好读，没有那么简单。因为这边的 ring attention forward 我并不知道它具体在做什么。Block out 和 Block LSE 具体在试什么东西我也不知道。Update out and LSE E E 我也不知道它是在做什么。

助手：我对照本地 `RingAttentionFunc.forward`，沿着 rank 1 上的 E 看一轮，说明每个返回值装的是什么。

这里最容易混的是两个名字很像的函数。**外层 `RingAttentionFunc.forward` 让 K/V 沿环移动；内层 `ring_attention_forward` 拿本地 Q 和手里这一块 K/V，算一次普通 attention。** 内层返回两个值，外层把它们留在本地，用来逐块拼出完整结果。

沿 §2.1 的四卡图，只看 **第 1 轮的 rank 1**。它已经收到 ABCD，手里的查询仍是 EFGH。放大 E 这一行：

```text
通信   把手里的 KV[ABCD] 发给 rank 2，同时准备从 rank 0 接收下一块
计算   用 q_E 和手里的 KV[ABCD] 打分 → 块内 softmax → 加权求和
                                      ↓
                         block_out_E，block_lse_E
                                      ↓
合并   把这两个值并入 rank 1 已经为 E 保存的 out_E、lse_E
```

**这两个返回值为什么要成对出现？** 假设 E 对 A、B、C、D 和自己的打分恰好都是 0。每个位置对 softmax 分母的贡献就是 $e^0=1$。

| E 看到的块 | `block_out` · 只看这块时的输出向量 | `block_lse` · 这块分母的自然对数 |
|---|---|---|
| 第 0 轮，本地 EFGH，E 只能看自己 | $v_E$ | $\log 1$ |
| 第 1 轮，收到 ABCD，四个位置都能看 | $(v_A+v_B+v_C+v_D)/4$ | $\log 4$ |

现在看 `update_out_and_lse` 就具体了。**第一轮**还没有累计结果，它直接保存第一行。**第二轮**它从两个 LSE 得知旧块和新块的分母分别是 1 和 4，于是更新本地结果：

```text
out_E = (1/5) × 旧块输出 + (4/5) × 新块输出
lse_E = log(1 + 4) = log 5
```

这就回答了你问的“传给下一张卡时，自己还在做什么”：**rank 1 向 rank 2 发的是 ABCD 的 K/V，同时自己用 ABCD 算 E 的输出贡献。** `block_out` 和 `block_lse` 都留在 rank 1。读这段代码时，把 `block_*` 读成“只看手里这块”，把 `out, lse` 读成“到这一轮为止看过的所有可见块”，两行调用就能接起来了。[块内计算](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:121) · [合并结果](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:165)

用户：关键这个 output 和 lse 到底是什么东西

助手：我们只看 E，把 `out` 和 `lse` 各算成一个看得见的结果。

**对 E 的一个注意力头来说，`out` 是一个向量，`lse` 是一个数。** `out` 回答“E 从看过的位置拿到了什么信息”，`lse` 记录“这些位置在 softmax 分母里贡献了多少”，存的是这个贡献的自然对数。

假设 E 目前只看 A、B 两个位置。打分取指数后，A 得到 1，B 得到 3。它们携带的信息分别是两个值向量：

```text
              exp(打分)      值向量 V       归一化后的权重
位置 A            1          [8, 0]             1/4
位置 B            3          [0, 4]             3/4

softmax 分母 = 1 + 3 = 4
lse = ln(4)
out = (1/4) × [8, 0] + (3/4) × [0, 4] = [2, 3]
```

所以 **`out = [2, 3]` 就是当前的 attention 输出**。为什么还要留 `lse`？因为只看向量 `[2, 3]`，看不出它原来的分母是 4。如果下一块对分母又贡献了 6，旧输出在合并时应该占 `4/(4+6)`，新块输出占 `6/(4+6)`。`lse` 保存的信息正好够算这个比例。

对回代码，`block_out, block_lse` 是**当前这一块**的向量和对数分母；`out, lse` 是**截至当前轮，所有已算块合起来**的向量和对数分母。等 E 的所有可见位置都算完，`out` 就是章中公式里的 $o_E$。

用户：或者他这边肯定需要通过某种数学公式来做出对应的判断对吧
我知道 Softmax 给出了对应的百分比之后才能得到一个对应的 O。
这里所有的相似度都应该都是可以计算的对吧？那每一个计算出来的相似度有高或者低，通过这种方式来做。

助手：沿用刚才 A、B 的例子，加上 E 自己，就能看到新的打分怎样改变原来的百分比。

对。**E 对每个可见位置都有一个打分，打分越高，这个位置的 V 在输出里占的比例就越大。** 这里有两条规则：因果掩码决定 E **能看谁**，softmax 决定 E **给每个可见位置多少权重**。低分的位置也参与加权。

E 对位置 $j$ 的打分是 $s_{Ej}=q_E^\top k_j/\sqrt{d_{\mathrm{head}}}$。只要对应的 K 块到了，rank 1 就能算这块的打分；要知道某个位置在**完整输出**里占多少，还得知道所有可见位置共同的分母。

把例子缩成 E 只看 A、B 和自己。假设三个打分取指数后分别是 1、3、6：

| 位置 | exp(打分) | 只在各自块内做 softmax | 合起来做 softmax |
|---|---:|---:|---:|
| A（远端块） | 1 | 1/4 = 25% | 1/10 = 10% |
| B（远端块） | 3 | 3/4 = 75% | 3/10 = 30% |
| E（本地块） | 6 | 6/6 = 100% | 6/10 = 60% |

看 B 就够了。**它的打分一直没变**，从 75% 变成 30%，是因为分母从块内的 4 变成了整体的 10。最终的输出向量就是 $o_E=0.1v_A+0.3v_B+0.6v_E$。

这也解释了 Picotron 为什么同时返回 `block_out` 和 `block_lse`。AB 块已经算好自己的向量 `block_out = 0.25 v_A + 0.75 v_B`，并用 `block_lse = ln(4)` 记住块内分母。合并时，AB 块整体占 4/10，E 块占 6/10。于是 B 最终占 **(4/10) × 75% = 30%**。这就是 `update_out_and_lse` 在做的数学运算。

用户：不用，真的是自己去跑吧。我只说一下，就是说，我只想比较想知道，就是这边的对应的代码。
或者我觉得画一张图来解释每一步大概是在做什么也会比较好，比如说对吧。Q 和对应的 K 计算完了，放在了某一个小的 bucket 里面，但是哪些 bucket 还没有被填满，我觉得这里肯定是对应着这里的 ring attention forward 的部分对吧。
然后这边的 Commit 一起收发，我觉得通信肯定适合计算重叠的，然后来消掉对应的气泡。

助手：我看一下 `commit()` 提交的队列和 `ring_attention_forward()` 写入的张量，把通信和计算画在同一轮里。

你想到的“小 bucket”可以对到代码里的两个地方。**等着被下一块数据填入的是 `next_k, next_v`；当前 Q 和 K 算出的相似度放在临时张量 `S` 里。** Picotron 每轮用完这块 `S` 就把结果合入 `out, lse`，没有等整条序列的分数填满才算。

沿 §2.1 的四卡图，只看 **rank 1 的第 0 轮**。它手里有 EFGH，同时需要从 rank 0 拿 ABCD：

```text
rank 1             通信                                      本地计算（放大 E 这一行）

① send_recv(k/v)   登记四个操作：发 K、收 K、发 V、收 V
                   准备接收位置 next_k、next_v

② commit()         一起发起这四个操作
                   │
                   ├─ 把 EFGH 的 K/V 发给 rank 2              ring_attention_forward(q, k, v, ...)
                   └─ 把 rank 0 的 ABCD 收进 next_k、next_v    ├─ q_E × 当前 Kᵀ → 四个打分，放进 S 的 E 行
                                                             ├─ 掩住 F、G、H，沿这一行做 softmax
                                                             └─ 得到 block_out_E 和 block_lse_E
                                                                ↓
                                                             update_out_and_lse(...)
                                                             第一轮直接保存为 out_E、lse_E

③ wait()           确认收发完成
   换块             k = next_k，v = next_v                     下一轮用同一个 q_E 算 ABCD
```

所以你说的**通信和计算可以重叠**，对应的正是图里的第 ② 步。读源码时留意那个很小的区别：`commit()` 后面传给计算函数的是 **`q, k, v`**。它读的是手里已有的 EFGH，因此可以在 ABCD 传来的同时做计算。直到要把 ABCD 用作下一轮输入，代码才 `wait()`。如果计算结束时传输还没完成，仍要等剩下的时间；实际覆盖了多少通信时间需要运行测量。[前向循环](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:29) · [收发的登记与提交](/home/hongshi/projects/picotron/picotron/context_parallel/cp_communications.py:21)

用户：如果要画图，该怎么画？
好的，我觉得这个反而倒是很好。这个图是直接放在哪里呢？还是直接代替掉原本的代码块？我觉得代替原本代码块可能还不太好，放在代码块下面，你觉得呢？

助手：我把建议的位置和图稿一起列出来，方便你对照现有的 §2.1。

我赞成**放在 §2.1 的代码块下面**。现有代码块在折叠区里，我会把图放在同一个折叠区：先看四个 rank 的轮次总图，需要对照源码时展开，读完循环，紧接着就能看见这一轮如何执行。

图只放大 **rank 1 的第 0 轮**，把最容易混的“当前块”和“下一块”画在两条线上：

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

这张图最值得保留的是 **`commit()` 后分出的两条线**：通信写 `next_k,next_v`，计算读 `k,v`，到 `wait()` 之后才换块。图下原有段落里重复解释“登记、提交、等待”的几句可以收短，保留“四卡走四轮，每块传三次”和源码链接即可。

用户：我也觉得这样子做比较好，那直接做对，直接放在当前的 MD 文件里面吧。

助手：我把这张单轮图放进 §2.1 的折叠区，紧接原有代码块，并收短图下重复的说明。

助手：已将 rank 1 第 0 轮的示意图放在 §2.1 原有代码块下方。展开后可以直接对照两条线：通信接收下一块 ABCD，本地计算读取当前块 EFGH，直到 `wait()` 完成才换块。[查看 README](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:143)

用户：好的，那么剩下的问题就是说，接收到之后，那么易用的什么的位置，这些都是根据对应的代码直接读出来的吗？还是说你怎么去查合作的对？
接下来非常好理解的部分，就是说，那么之前的如果 updated out 和 else 计算出来的向量也好，还有这边的对数分母也好，这边要给出一个具体的例子，对吧？才能和之前的内容接上。
然后才有这边的 2.2 和 2.3。2.2 知道用哪些内容，2.3 的话会有一个这边的内容。我觉得都是需要，要么是根据代码读到的，要么是根据说句公式来的。现在全都变成黑箱的话就不好玩了。这边 2.1 可以用来一步一步地接收和发送。我可以知道就是说，OK，目前哪些 KV 到了哪一个步骤，在这边发送和计算的过程当中，多了哪些部分，这些是可以通过这些图来能够得到的。
当然，这边的 2.2 其实也非常清楚，就是说第一步的时候只能本地地只能用 E，但是收到了 ABCD 之后，E 的话就可以用 ABCD 了。
然后块内一开始只计算了自己之后的，加上了历史块了之后的话，自己的全重值变成 20% 了。那么这里多个部分，并且是都使用 Softmax 的情况下面，是怎么做到在不计算整体的分母多大的情况下面，得到一个 softmax 的？这边是不是没有讲清楚。

助手：我对照 §2.2、§2.3 和本地源码，看看哪里能直接读出 E 的可见位置，哪里需要用公式解释那 20%。

是，§2.3 现在把 **100% → 20%** 画出来了，但中间少了一步：**第 0 轮算出的 100% 只在本地块内成立。Picotron 同时保存了这个块的对数分母，所以第 1 轮可以修正它在完整输出中的占比。** 完整分母的信息是随着块到达逐步算出来的。

**§2.2 的可见位置，可以直接从代码读出来。** 对 rank 1，第 0 轮传给 `ring_attention_forward` 的块内掩码开关是 `is_causal and step == 0`，值为真。EFGH 块里，E 位于第一行，掩掉右边的 FGH，只剩 E。第 1 轮收到 ABCD，`step <= comm.rank` 成立，进入计算；此时块内掩码关闭，而 ABCD 全在 E 之前，所以四个位置都参与。[轮次判断](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:36) · [块内掩码](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:116)

**§2.3 最值得补的是把两次函数返回值代进同一行源码。** 沿用五个打分都是 0 的例子，再给 V 两个具体坐标。假设 $v_E=[10,0]$，而 A～D 四个 V 的平均值是 $[0,5]$：

| rank 1 正在算 E | `ring_attention_forward` 返回的 `block_out` | 同时返回的 `block_lse` |
|---|---|---|
| 第 0 轮，只有 E 可见 | $[10,0]$ | $\ln 1=0$ |
| 第 1 轮，ABCD 全部可见 | $[0,5]$ | $\ln 4$ |

第 0 轮，`update_out_and_lse` 直接保存第一行。第 1 轮，源码用 **新块 LSE 减旧 LSE** 算新块的占比。把数代进去，就知道 20% 从哪儿来：

```text
新块 ABCD 占比 = sigmoid(block_lse - current_lse)
               = sigmoid(ln 4 - ln 1) = 4/(4+1) = 80%
旧块 E 的占比  = 1 - 80% = 20%

合并后的 out_E = 20% × [10,0] + 80% × [0,5] = [2,4]
合并后的 lse_E = ln(1+4) = ln 5
```

这里算出了**与完整 softmax 相同的输出向量**，整个过程只需要旧的 `out, lse` 和新块的 `block_out, block_lse`。E 的五个打分可以分两轮处理，也无需存下一整行最终百分比。例子中的 20% 来自五个打分恰好相等；实际占比由各块的打分决定。[块内返回值](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:125) · [两块合并](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:170)

我会把表格和这三步代数放在 **§2.3 的 100% → 20% 图正下方**。§2.2 在图下点明两个代码条件就够了。这样读到每个结论，都能找到产生它的那一行代码。

用户：这里是不是先要来看一下这边的公式具体是长什么样的，否则我也不明白为什么这边就可以直接这样写了。
以及上面的时候，它其实就没有讲清楚这边的 out 和 lse 到底是什么，blockout 和 blocklse。
考虑一下如何在这边讲清楚

助手：我把 §2.1 里的两行调用和 E 的注意力公式对在一起，先定义四个变量，再推导 §2.3 的合并式。

我建议分两处讲。**§2.1 在四个变量第一次出现时解释它们各自装什么；§2.3 再解释为什么两块可以这样合并。** §2.2 继续讲 E 能看哪些位置。这样读代码时先认得返回值，读到 20% 时再推公式。

**§2.1 放在单轮图下面：固定查询 E，只算手里的一块 KV，会得到什么？**

设 $B$ 是当前块里 **E 可见的位置集合**。第 0 轮手里是 EFGH，但 $B=\{E\}$；第 1 轮手里是 ABCD，$B=\{A,B,C,D\}$。对其中一个位置 $j$，记 $a_j=\exp(q_E^\top k_j/\sqrt{d_{\rm head}})$。把注意力公式写成一个分式，就能直接认出两个返回值：

$$
Z_B=\sum_{j\in B}a_j,\qquad
\underbrace{\frac{\sum_{j\in B}a_j v_j}{Z_B}}_{\text{block\_out：块内输出向量}},\qquad
\underbrace{\ln Z_B}_{\text{block\_lse：块内分母的自然对数}}.
$$

再看源码的两行，**四个变量其实是同一对量，区别在于覆盖了哪些位置**：

```python
block_out, block_lse = ring_attention_forward(...)   # 只覆盖手里这一块
out, lse = update_out_and_lse(out, lse, block_out, block_lse)
# 左边的 out、lse 覆盖截至本轮已算过的所有可见位置
```

第一次调用时，旧的 `out, lse` 都是 `None`，所以直接保存这一块的两个返回值。第二次调用时，才有“旧结果和新块怎么合”的问题。[块内返回值](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:125) · [首次保存](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:177)

**§2.3 放在 100% → 20% 图之前：先推为什么能合，再代数字。**

旧输出已经除过旧分母，所以 **旧分母 × 旧输出 = 旧分子**。新块同理。把两个分子相加，再除以两个分母之和，就是 E 对所有已见位置的注意力输出：

$$
o_{\rm 合并}
=\frac{Z_{\rm 旧}\,o_{\rm 旧}+Z_{\rm 块}\,o_{\rm 块}}{Z_{\rm 旧}+Z_{\rm 块}}.
$$

现在才看代码里的 `sigmoid`。上式中新块的系数本来就是 $Z_{\rm 块}/(Z_{\rm 旧}+Z_{\rm 块})$。源码手里存的是两个分母的**对数**，所以将同一个系数写成：

$$
\frac{Z_{\rm 块}}{Z_{\rm 旧}+Z_{\rm 块}}
=\frac{1}{1+\exp(\ln Z_{\rm 旧}-\ln Z_{\rm 块})}
=\operatorname{sigmoid}(\text{block\_lse}-\text{lse}).
$$

这时接回 E 的例子。五个打分都为 0，每项对分母贡献 1。旧块只有 E，$Z_{\rm 旧}=1$；新块有 ABCD，$Z_{\rm 块}=4$。于是旧输出占 $1/5$，新块输出占 $4/5$。若两个块的输出分别是 $[10,0]$ 和 $[0,5]$，合并后保存的就是 **`out = [2,4]`，`lse = ln(5)`**。[源码中的合并运算](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:170)

这也回答了“还不知道整体分母时怎么做 softmax”：**每轮先用已知的块内分母算出块内输出；下一块到达时，用两个分母修正各块的占比。** 最后一块合并完成，`lse` 就是 E 这一行完整分母的对数。

用户：直接修改吧

助手：我会在 §2.1 的单轮图下定义四个变量，在 §2.3 先推导合并公式，再用 E 的两轮数据算出 `out` 和 `lse`。

助手：已更新 [Context Parallel README](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:165)。§2.1 在单轮图下解释了当前块的 `block_out、block_lse` 和累计的 `out、lse`。§2.3 先从注意力分式推导合并权重，再沿 E 的两轮计算得到 `out = [2,4]`、`lse = ln 5`，说明 E 的占比为什么从 100% 变成 20%。

用户：我感觉这边写的东西，我不是特别的明白。并且你需要做到的是，先在 Terminal 中能显示这些对应的数学公式。
特别是 2.1 这一部分，沿着一行读四个变量，每一个变量去计算的贡献，我这是可以理解的。我知道 Softmax 需要计算对应的 Exponential 这一块的分母，这块分母是 ZB。我也可以理解，但是他不能够就直接写成原来的样子吗？

助手：我把 §2.1 的候选写法直接打印到终端，沿用你熟悉的 `softmax(打分) × V`，再指出源码从哪里取出 LSE。

可以。**§2.1 直接沿用原来的 attention 公式**，只是把 Q 固定为 E 的查询，把 K、V 换成当前收到的 ABCD 块。读到 `block_out` 时，你看到的就是熟悉的 softmax 加权求和。终端里可以这样写：

```text
§2.1 · 只看 E，当前收到的 K/V 块是 ABCD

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

再接回另外两个变量就够了：**`block_out、block_lse` 描述刚算完的这一块；`out、lse` 描述到这一轮为止已经算过的所有可见位置。** 对 E 来说，第 0 轮只看到了 E，所以两对值相同。第 1 轮收到 ABCD 后，带 `block_` 的那对只描述 ABCD，更新后的 `out、lse` 描述 A～E。

我建议 §2.1 就停在这里。上面这条分数线已经解释了 `Z_B` 从哪来，可以省去另定义 `a_j` 的步骤。怎样用两个分母合并输出，留到 §2.3。

用户：好的，我也觉得这样的修改比较好。

助手：我把刚才的终端版放到 §2.1 的单轮图下面，让 `block_out` 和 `block_lse` 直接对照同一个 softmax 分母。

助手：已更新 §2.1。现在先写熟悉的 `block_out = softmax(s) @ V_ABCD`，再展开分式，直接标出分母 `Z_B` 和 `block_lse = ln(Z_B)`。图下用 E 的两轮对照当前块与累计结果。[查看 README](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:165)

用户：好的，那么我们来看一下这两个块的输出是如何合成 outputE 的。首先，我依旧觉得这里的这个公式没有一开始的由来，没有任何推导过程，它只是直接给出来的，我觉得非常不合理。它需要从怎么从两个分块的 self-attention 这边推导出来，对吧？请你在 terminal 当中推导出来之后，再交给我来审阅，看怎么去合成这边的 outputE。

助手：我沿用 §2.1 的 E、ABCD 和 `Z_B`，在终端从完整的 self-attention 分式开始推导，每一步都对回两个块实际返回的值。

终端审阅稿与回复中的推导相同：

```text
§2.3 · 两个块的输出，怎样合成 out_E？

① 先写单卡算 E 时的原式

   out_E = softmax([s_A, s_B, s_C, s_D, s_E]) @ [v_A, v_B, v_C, v_D, v_E]ᵀ

   s_j 是查询 E 对位置 j 的打分。为让分式在终端里一眼读完，
   下面把 exp(s_j) 简写成 e_j。每个 e_j 是一个数，每个 v_j 是一个向量。

           e_A v_A + e_B v_B + e_C v_C + e_D v_D + e_E v_E
   out_E = ───────────────────────────────────────────────
                     e_A + e_B + e_C + e_D + e_E

② 按 rank 1 实际看到的两块，把原式里的项分组

   第 0 轮 · 本地块，只看 E        第 1 轮 · 历史块，看 ABCD
   Z₀ = e_E                        Z₁ = e_A + e_B + e_C + e_D
   N₀ = e_E v_E                    N₁ = e_A v_A + e_B v_B + e_C v_C + e_D v_D

   原式的分子 = N₀ + N₁，分母 = Z₀ + Z₁。所以 out_E = (N₀ + N₁)/(Z₀ + Z₁)。

③ 用每块实际算出的 attention 输出，换回上式中的分子

   本地块的输出 O₀ = N₀/Z₀  →  N₀ = Z₀ O₀
   历史块的输出 O₁ = N₁/Z₁  →  N₁ = Z₁ O₁

            N₀ + N₁       Z₀ O₀ + Z₁ O₁          Z₀                Z₁
   out_E = ────────── = ───────────────── = ────────── O₀ + ────────── O₁
            Z₀ + Z₁           Z₀ + Z₁         Z₀ + Z₁           Z₀ + Z₁

   两块各做过一次 softmax，各自的权重和都是 1。
   合并时，每块需乘上“自己的分母占整行分母的比例”。

④ 对回 update_out_and_lse：源码手里有 O 和 ln Z

   已保存的本地块     current_out = O₀      current_lse = ln Z₀
   刚算出的历史块     block_out   = O₁      block_lse   = ln Z₁

   历史块占比 α = Z₁/(Z₀ + Z₁)
                = 1/(1 + Z₀/Z₁)
                = 1/(1 + exp(current_lse − block_lse))
                = sigmoid(block_lse − current_lse)

   合并后的 out = (1 − α) O₀ + α O₁
                = O₀ − α (O₀ − O₁)           ← 源码更新 current_out 的写法
   合并后的 lse = ln(Z₀ + Z₁)

⑤ 用上一节的数验算一次

   假设五个打分都是 0，则每个 exp(0) = 1。取 v_E = [10,0]，
   A～D 四个 V 的平均值为 [0,5]，因此四个 V 的和为 [0,20]。

   单卡原式     out_E = ([10,0] + [0,20])/5           = [2,4]
   两块合并     out_E = (1/5) × [10,0] + (4/5) × [0,5] = [2,4]
                lse_E = ln(1 + 4) = ln 5

   E 的块内权重原本是 100%。历史块到达后，本地块只占整行分母的 1/5，
   所以 E 在完整输出中的权重是 100% × 1/5 = 20%。
```

用户：我也觉得可以，那你觉得这里的这个部分需要替换当前这个 MD 当中哪些部分呢？

助手：我核对一下 §2.3 的正文和折叠区，具体标出推导从哪句开始替换、到哪里结束。

我建议**替换 §2.3 标题下面、折叠区上面的正文**，也就是当前第 206–234 行。§2.2 结尾已经问了“等 A～D 加入后，E 在整行里占多少？”新的 §2.3 正好从这个问题接下去。[查看替换起点](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:206)

| 当前 §2.3 的内容 | 建议怎样替换 |
|---|---|
| 开头「先合分子和分母」及其公式 | 换成审阅稿的 **①②③**。先展开单卡 E 对 A～E 的 softmax，再把原分式的项分给 E 块和 ABCD 块，最后用两块实际返回的输出换回分子。这样第一次看到合并公式时，读者已经知道它从哪来。 |
| 「源码保存了两个分母的对数」及 sigmoid 公式 | 换成 **④**。先把旧块对到 `current_out/current_lse`、新块对到 `block_out/block_lse`，再把③得到的新块占比改写成源码里的 sigmoid。 |
| 「代回 rank 1 的两轮」、数字表及小结 | 换成 **⑤**。沿用同一组数，把「单卡直接算五个位置」和「分两块算再合并」上下排在一起，两条路都得到 `[2,4]`。末尾保留一句“20% 来自本例五个打分相等”和源码链接。 |

**下面的折叠区值得保留。** 正文只推 E 这一行，折叠区把它扩到 E～H 四行，并给出 Picotron 更新 `current_out` 和 `current_lse` 的两行真实代码。只需删去折叠区里重复解释 sigmoid 占比的那一句，读完④就能直接认出它。[查看折叠区](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:237)

用户：好的，那么替换这一部分。

助手：我会按审阅稿替换 §2.3 正文，保留下面的分块矩阵图和源码，并核对两种算法的结果。

助手：已替换 §2.3。现在从 E 在单卡上的完整 self-attention 分式开始，按 E 和 ABCD 分块，逐步推到源码里的合并权重。末尾用同一组数核对，两种算法都得到 `out_E = [2,4]`。分块矩阵图和两行 LSE 更新源码仍在下方折叠区。[查看 §2.3](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:204)

用户：我现在来口述一下。因为在计算 Self-Attention 的过程中，需要使用当前的 Q 与过去的所有的 Key 进行点积计算相似度。计算出来的相似度乘以对应的 Value，得到最终的 Outcome。问题在于，在某些情况下，这些部分可能是分开的。那么分开来的，就变成了当前这个 Q 在能计算范围内，相似度乘以所有能计算的 V，除以对应的相似度的和。如果把这两个东西加起来，考虑最后怎样化解，那是直接把原来对应的 Output 直接乘上去了。把 Output 乘上去了之后，分开，即能看到，即能看到对应部分的占比，比如说相似度、和的占比、分块相似度占和相似度的比例，乘以对应的 Output，两者相加。如果在同时，在除以分子，那么就能够得到 Z0/Z1，或者说，哦不，Z1 除以 Z0 和 Z0 除以 Z1，计算出来一个占比了，另外一个占比就是加上去。所以除了 KB 之外，所有的相似度的对应的对数分母也会得到，也就是说，一边要得到对应的 Output，一边要得到对应的对数分母，这样的话，两者相成就能够还原所有的相似度乘以对应的 Value。是我的理解。

但当前的例子的问题是这里只有两个部分，两个部分非常容易直接通过一减去α的方式来化简。但是，如果需要一个普世的方法，这个一定是一个特例。有没有普世的方法？

助手：我把你口述里的“占比”写成任意块数的公式，再用三个块对照 Picotron 的逐轮更新。

你的主线是对的：**每块输出都已经除过自己的分母。把输出乘回这个分母，就恢复了这一块对完整分子的贡献。**

把口述里的三个量区分一下，公式就清楚了：

- Q 与 K 的缩放点积是打分 $s_j$。在因果注意力里，当前查询可以看自己和此前的位置。进入加权和的是 **$e^{s_j}$**。
- 第 $b$ 块的分母是 $Z_b=\sum_{j\in b}e^{s_j}$，源码保存的是 $\mathrm{LSE}_b=\ln Z_b$。因此还原块内分子要算 **$Z_b O_b=\exp(\mathrm{LSE}_b)O_b$**。得到的是这一块的加权向量和，单个位置的打分无法从这对量中还原。
- $Z_1/Z_0$ 表示两块分母的**相对大小**。第 1 块在完整输出里占多少，要用它除以**所有块的分母之和**。

**任意多个块都用同一个公式。** 固定一个查询，把它能看的位置分成 $m$ 个互不重叠的块。每块算出自己的 $O_b$ 和 $Z_b$，然后把各块的分子相加、分母相加：

$$
O=\frac{Z_1O_1+Z_2O_2+\cdots+Z_mO_m}{Z_1+Z_2+\cdots+Z_m}.
$$

**为什么 Picotron 每轮仍然只写一个 $\alpha$？** 因为第二轮之后，代码里的 `current_out` 代表**此前所有块合起来的输出**。用三个块看最直观。假设它们的分母分别是 1、4、5，输出向量分别是 $O_A,O_B,O_C$：

```text
A 到达    保存 O_A，累计分母为 1

B 到达    O_AB  = (1/5) O_A + (4/5) O_B
          累计分母为 1 + 4 = 5

C 到达    O_ABC = (5/10) O_AB + (5/10) O_C
                = (1/10) O_A + (4/10) O_B + (5/10) O_C
          累计分母为 1 + 4 + 5 = 10
```

看 C 到达的那一行：$1-\alpha=5/10$ 分给了 **A 和 B 的整体**，它们内部原有的 $1:4$ 比例仍然保留。因此三个块最终各占 $1/10、4/10、5/10$，正好和一次合并三个块相同。

这就是可以一直往下走的原因。**每轮只要保留累计输出 `out` 和累计分母的对数 `lse`，下一块到达时就能继续。** 环上传来的是 K/V；新块的 `block_out` 和 `block_lse` 是当前 rank 用自己的 Q 在本地算出来的。

用户：或许这样解释起来可以，但在实际的部分当中，是否应该需要看一下原码对应是怎么写的，然后来反推这边到底应该怎么推才对，否则就不合理。

助手：我先核对本地源码里 `out` 和 `lse` 的两条赋值，再从这两条赋值反推第三块到达时实际发生了什么。

应该。要判断“两块的推导能不能用于任意多块”，源码里最值得盯住的是 **`out, lse` 在赋值号两边都出现了**：

```python
out, lse = update_out_and_lse(out, lse, block_out, block_lse)
```

这一行在环形前向循环内部，每遇到一个可见块就执行一次。首次调用时，`out` 是 `None`，函数直接返回 `block_out, block_lse`。之后每次调用，右边传进来的 `out, lse` 就是**上一次从左边接住的结果**。[前向循环](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:36) · [首次保存与后续更新](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:177)

**从真正执行的两行反推。** 固定一个查询，记旧的累计分母为 $Z$，新块分母为 $B$。这个记号有源码依据：块内函数算出 `O = P @ v`，同时返回 `log_sum_exp`，也就是该块分母的自然对数。因此新块的 `block_lse = ln B`。下面检验一次更新之后，累计量是否仍有同样的含义。[块内返回值](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:121)

```python
current_out = current_out - F.sigmoid(block_lse - current_lse) * (current_out - block_out)
current_lse = current_lse - F.logsigmoid(current_lse - block_lse)
```

**第一行更新向量。** 代入旧的 `current_lse = ln Z`，看乘在括号前面的数：

```text
α = sigmoid(ln B − ln Z) = B / (Z + B)

新 out = 旧 out − α × (旧 out − block_out)
       = [Z/(Z+B)] × 旧 out + [B/(Z+B)] × block_out
```

**第二行更新分母。** 留意源码把相减的顺序反过来了。此时 sigmoid 得到的是**旧块的占比**，而 `logsigmoid(x)` 就是 `ln(sigmoid(x))`：

```text
sigmoid(ln Z − ln B) = Z / (Z + B)

新 lse = ln Z − ln[Z/(Z+B)]
       = ln(Z+B)
```

这第二行解释了**下一轮为什么还能用同一段代码**。例如第一块分母是 1，第二块是 4，函数返回的 `lse` 已经是 `ln 5`。第三块分母若是 7，进入同一行源码就得到 `sigmoid(ln 7 − ln 5) = 7/12`。第三块占 $7/12$，此前两块合起来占 $5/12$，返回的 `lse` 随之变成 `ln 12`。[两行更新源码](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:170)

所以 §2.3 里我会保留从完整 self-attention 推到分块公式的过程，在“④ 对回源码”里补上**第二行的推导和第三块的代入**。前面的推导说明结果为什么正确，这里说明 Picotron 实际怎样把这个结果带进下一轮。

用户：那么，如何从 N 个历史块的角度去审视当前代码的正确性呢？
我希望能够沿着图 2.3 的第三张图，但是可能就是说如果是多个的情况下面应该怎么做，或者说为什么当前的代码和上面是等价的。我觉得我们可以先按照顺序推，然后最后再从代码那边倒退。代码肯定是一个优化的一个部分。

助手：我把 §2.3 的③扩成一张终端推导图，先算 N 个历史块的合计，再倒读源码的两条更新语句。

可以沿 §2.3 的③往下推。先固定**同一个查询、同一个注意力头**。章里的 E 实际只看到两个块。要在现有四卡图上观察三个历史块再来一个新块，可以改看 rank 3 的 P：它依次看到 MNOP、IJKL、EFGH、ABCD。等 ABCD 到达时，前三块就是我们下面说的“历史块”。

```text
固定同一个查询，按环上到达顺序编号。只数对它可见的块。

③ 从一个块推到 N 个块
第 i 块       分母 Zᵢ = Σ exp(sⱼ)       块输出 Oᵢ       分子 = Zᵢ Oᵢ
                       j 在第 i 块内

N 个历史块    累计分母 T = Z₁ + … + Zₙ
              累计输出 H = (Z₁ O₁ + … + Zₙ Oₙ) / T
              因此旧分子 = T H

下一块到达    新块分母 B，块输出 U，因此新块分子 = B U

                   旧分子 + 新分子       T H + B U
完整输出 H′ = ────────────────── = ─────────────
                   旧分母 + 新分母          T + B

              = [T/(T+B)] H + [B/(T+B)] U
              下一轮应保存 H′ 和 ln(T+B)
```

**为什么能把 N 个历史块压成一个 H？** 盯住图里的 `T H`。H 已经除过历史总分母 T，乘回 T，就精确恢复了所有历史块的合计分子。再加新块时，只需要这个合计分子和合计分母。历史块之间原有的比例也会保留：旧块 i 在 H 中占 $Z_i/T$，加入新块后，整个 H 占 $T/(T+B)$，所以旧块 i 的最终占比正好是

$$
\frac{Z_i}{T}\times\frac{T}{T+B}=\frac{Z_i}{T+B}.
$$

**现在倒读 Picotron 真正执行的两行。** 假设处理完 N 个历史块后，源码手里有 `current_out = H`、`current_lse = ln T`；刚到的一块给出 `block_out = U`、`block_lse = ln B`。[更新源码](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:165)

```python
current_out = current_out - F.sigmoid(block_lse - current_lse) * (current_out - block_out)
current_lse = current_lse - F.logsigmoid(current_lse - block_lse)
```

| 源码更新 | 把变量代进去 | 得到的结果 |
|---|---|---|
| 第 1 行更新输出 | `sigmoid(ln B − ln T) = B/(T+B)` | `H − [B/(T+B)](H−U) = [T/(T+B)]H + [B/(T+B)]U`，正是图中的 H′ |
| 第 2 行更新对数分母 | `sigmoid(ln T − ln B) = T/(T+B)` | `ln T − ln[T/(T+B)] = ln(T+B)`，正是下一轮需要的对数分母 |

这就完成了对任意块数的验证。**第一块**到达时，源码直接保存它的输出和对数分母，结论成立。**每多一块**，上面两行都把“前 N 块的正确结果”更新为“前 N+1 块的正确结果”。这是一条归纳证明。实现上的节省也落在这里：每个查询只需携带一份累计输出向量和一个对数分母，就能继续合并下一块。等价性指实数运算下的结果，浮点计算可能有舍入差异。[首次保存与循环更新](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:177)

用户：从终端这边给出之后，再在原文的 MD 文件中修改。
或者说，我是否可以理解为：只要这里使用了旧的分子和分母，那么旧的分子和分母、旧的新的分子和旧的新的分母结合起来的，只要在每一步推导的过程中没有出错，那么整体的公式就不会出错，对吗？

助手：我先在终端打印要写入的推导，再更新 §2.3 的③和④，把“每一轮究竟要保持什么”对到源码上。

用户：我确认了之后你再更新

终端候选稿：

```text
③ 从两个块推广到 N 个已算块

沿用 E 的两块推导：每一块的输出 Oᵢ 乘回它自己的分母 Zᵢ，就恢复了这一块的分子 ZᵢOᵢ。
若要在四卡图上看第三、第四块，可以跟住 rank 3 上的 P。它依次用到 MNOP、IJKL、EFGH、ABCD。

固定同一个查询、同一个注意力头，每个可见位置只计一次。

已算 N 块    累计分母 T = Z₁ + … + Zₙ
             累计输出 H = (Z₁O₁ + … + ZₙOₙ) / T
             旧分子 = T × H

新到一块     新块分母 B，新块输出 U
             新块分子 = B × U

合并         新分子 = T × H + B × U
             新分母 = T + B
             新输出 = (T × H + B × U) / (T + B)
                    = [T/(T+B)] × H + [B/(T+B)] × U

任选旧块 i，它原先占 H 的 Zᵢ/T。合并后它占 (Zᵢ/T) × [T/(T+B)] = Zᵢ/(T+B)，
正好等于把所有已见位置放进同一次 softmax 时，这个块应得的占比。

④ 从 Picotron 的两条赋值倒推：每轮都保住了哪两个量？

进入本轮     current_out = H      current_lse = ln T
刚算出的块   block_out   = U      block_lse   = ln B

源码第一行   current_out = current_out - F.sigmoid(block_lse - current_lse) * (current_out - block_out)
代入         α = sigmoid(ln B − ln T) = B/(T+B)
             新 out = H − α(H−U) = [T/(T+B)]H + [B/(T+B)]U

源码第二行   current_lse = current_lse - F.logsigmoid(current_lse - block_lse)
代入         sigmoid(ln T − ln B) = T/(T+B)
             新 lse = ln T − ln[T/(T+B)] = ln(T+B)

第一块到达时，源码直接保存 block_out 和 block_lse，起点正确。
每多一块，上面两行都把 out 更新为所有已算位置的注意力输出，把 lse 更新为同一批位置的对数分母。
所以当所有可见位置都恰好处理一次时，最后的 out 就是完整注意力输出（浮点运算允许舍入差异）。
```

助手：对。更精确地说，第一块的分子、分母算对了；之后每一轮都把新块的分子加到累计分子，把新块的分母加到累计分母。只要针对同一个查询，把所有可见位置各计入一次，最后得到的分式就与完整 self-attention 等价。Picotron 保存的是累计输出 H 和对数分母 ln T；因为 T × H 就是旧分子，这两个量足够继续下一轮。§2.3 的③和④候选稿已打印在终端，等你确认后再更新 README。

用户：最后给出一个，因为当前是第四步，它其实没有写清楚，清楚吗？就是说，如果因为这边其实就只有两部分，本地块和历史块，因为历史块就只有一块，对吧？那么历史块如果有多块，这边到底该怎样去拓展，我觉得需要在原来的基础上写清楚，看一下该怎么写清楚。

助手：我把④单独写成终端候选稿，先接住 E 的两块算例，再用四卡图里的 P 展开，标出每次调用前后 `current` 覆盖哪些块。

终端及回复候选稿：

```text
④ 如果历史块不止一块，下一轮的 current 到底是谁？

先对回 E。rank 1 上的 E 只看 A～E：第 0 轮算本地 E，第 1 轮算远端 ABCD。
因此在第 1 轮调用前，current 只含本地 E。多块情形从这里接着看。

换到四卡图的 rank 3，固定查询 P。P 可以看 A～P，因而有三个远端历史块。
环上每到一个可见块，循环就执行同一行：

    out, lse = update_out_and_lse(out, lse, block_out, block_lse)

轮次   调用前 current 已经覆盖       本轮 block 来自哪里       调用后 current 覆盖
 0     空                           MNOP（本地块）           M～P
 1     M～P                         IJKL（历史块 1）         I～P
 2     I～P                         EFGH（历史块 2）         E～P
 3     E～P                         ABCD（历史块 3）         A～P

放大第 2 轮。用 Z_MNOP、Z_IJKL、Z_EFGH 表示查询 P 在这三块上各自的 softmax 分母。

    旧分母 T = Z_MNOP + Z_IJKL       current_out 已含本地块和历史块 1
    新分母 B = Z_EFGH                block_out 只含历史块 2

    新 out = [T/(T+B)] × current_out + [B/(T+B)] × block_out
    新 lse = ln(T+B)

第 3 轮，刚算出的新 out 成为 current_out，ln(T+B) 成为 current_lse。
这时旧分母已经是三块之和，新块才是 ABCD。源码每次合并的两方始终是
「此前所有已算块的累计结果」和「本轮刚到的一块」。
```

助手：对，E 的例子只有一个远端历史块，所以读到④容易把 current_out 一直理解成本地块的输出。我建议在原有两行源码推导后，加上 P 的四轮对照。最值得看的是第 2 轮：左边的旧结果已经包含两块，右边刚到的是第三块。等你确认这一版再写入 README。

用户：好的，我接受。那么，请明确说明需要修改哪些地方，以及哪些地方被删除了。

助手：我按你确认的最后一版，在 §2.3 的④末尾补上 P 的四轮对照，核对差异后列出新增、替换和删除的内容。

助手：已在 §2.3 的④末尾、⑤的数值验算之前插入多历史块示例。新增了前向循环的调用、查询 P 的四轮覆盖图，以及第 2 轮如何合并累计分母的推导。本次替换 0 处，删除 0 行；原有 E 的两块推导、⑤的验算和折叠区源码均保留。

用户：好的，那么就这样加上去。

助手：我核对一下新增段落的位置和次数。

助手：已核对，多历史块示例已加在 §2.3 的④末尾、⑤之前，正文中只有一份。[查看 README](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:256)

用户：但是还有一个小问题，为什么这边有那么ln

助手：我对照源码里 `ln` 出现的两处，分别看它怎样保存一个块的分母，以及怎样合并两个分母。

这里看起来有很多 `ln`，其实它们都在描述**同一个量：softmax 分母的自然对数**。沿用 E 的例子，先把对数拿掉看一次：

```text
旧块 E      分母 = 1
新块 ABCD   分母 = 4
合并后      分母 = 5，新块占比 = 4/5
```

为什么源码把 1、4、5 存成 `ln 1`、`ln 4`、`ln 5`？**为了数值稳定。** 假设两个打分都是 1000。直接算 `exp(1000)` 会在常见浮点格式中溢出，但我们知道两个打分相等，各自的权重就该是 1/2。Picotron 先减去最大打分 1000，再取指数：

```text
两个权重            exp(0) / (exp(0) + exp(0)) = 1/2
原分母的自然对数    ln(exp(1000) + exp(1000)) = 1000 + ln 2
```

所以源码只需要算右边的 `1000 + ln 2`，就能保存原分母的信息。这正是 `log_sum_exp = torch.log(exp_sum) + S_max` 的来历。[块内计算](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:122)

回到 E，你在④看到的两个 `ln` **分别属于旧块和新块**。源码把它们相减，因为**对数之差等于比值的对数**：

```text
ln 4 − ln 1 = ln(4/1)                 新块分母是旧块的 4 倍
sigmoid(ln 4 − ln 1) = 4/(1+4) = 80%   新块在合计分母里占 80%
```

合并后保存的是 **`ln(1+4) = ln 5`**。这样第三块到来时，`current_lse` 就代表前两块合计的分母。读图时，把每个 `lse` 读成“**这批位置的分母，用对数保存**”，再看它覆盖的是当前块还是累计块，就容易跟上了。[合并计算](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:170)

用户：这里是不是也借鉴了 Flash Attention 和 Online Softmax

助手：我核对一下 Picotron 文件头的来源说明，再对照 Online Softmax 和 FlashAttention 的原论文，区分算法上的联系和实际调用。

是。你刚推过的 **“新块到达后，用新旧分母重新确定占比”**，就是这里与 **Online Softmax** 的联系。拿 E 来说，第一轮只看到自己，第二轮才收到 ABCD。Picotron 保留第一轮的 `out, lse`，再合入第二轮的 `block_out, block_lse`，就能得到 E 对全部五个位置的输出。这里 **online 指数据块陆续到达时，归一化结果可以随之更新**；`ln` 是 Picotron 保存分母信息的方式。[Online Softmax 原论文](https://arxiv.org/abs/1805.02867) · [Picotron 的跨块更新](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:165)

**FlashAttention 用同样的分块归一化思想解决单卡上的问题。** 它把 Q、K、V 分块载入 GPU 片上存储，逐块更新注意力输出，减少对显存的读写。你现在读的 **Ring Attention** 则让 K/V 块沿 GPU 环传递。对固定的查询 E 来说，两者共有的数学问题都是：**下一块 K/V 到了，怎样把它的贡献并入已有输出？** [FlashAttention 原论文](https://arxiv.org/abs/2205.14135)

具体到本地 Picotron，文件头明确标注实现参考了 `ring-flash-attention`。当前这条前向路径的块内计算使用 PyTorch 的 `matmul`、`exp` 和 `sum`，源码把接入 FlashAttention 内核列为 TODO。所以读 §2.3 时，可以准确地说：**这里借鉴了分块 attention 的算法思想，实际运行的是 Picotron 自己写的 PyTorch 实现。** [实现来源与 TODO](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:1) · [块内前向代码](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:112)

用户：然后我需要再看一下，那么当前这里对于 Context Parallel 的部分讲解完成了吗

助手：我看一下本章的阅读目标和章末图，确认我们走到了哪一步。

**按当前 README 的目标，Context Parallel 的前向讲解已经完成，可以在这里收束。** 章首问的是“E 归 rank 1，它怎样用到 rank 0 上的 A～D？”现在这条路径已经接通：

```text
rank 1 保留 q_E
  → 先用本地 E 的 K/V，再收到 rank 0 的 ABCD 的 K/V
  → 用因果掩码确定 E 可见的五个位置
  → 按各块的 softmax 分母合成 out_E，结果留在 rank 1
  → 经后续模型层得到 logits，与目标 F 计算交叉熵
```

§2.3 也已经解释了为什么这套更新可以用于任意多个可见块。Online Softmax 和 FlashAttention 的对照补充了算法背景，本章的前向主线到章末图就完整了。[本章阅读目标](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:5)

如果你问的是 **CP 在完整训练中怎样工作**，还剩一个实质问题：**E 的损失在 rank 1 算出来，但 A～D 的 K/V 来自 rank 0，那么反向时，这部分 K/V 的梯度怎样回到 rank 0？** 这适合单独接着读 `RingAttentionFunc.backward`。再往后的 CP=2、DP=1 参数更新等价性，章末也明确标成了待验证项。[章末与下一问](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:319)

用户：好的，那么再把这一个部分写在这里的 MD 文档的开头？

助手：我把这段放在导言和阅读目录之间，沿着 E 说明本章前向读到哪里，以及反向要接着追哪份梯度。

助手：已加在导言之后、阅读目录之前。开头现在说明本章沿 E 走完前向，直到与目标 F 计算交叉熵；接下来要追的是 E 对 A～D 的 K/V 梯度怎样从 rank 1 回到 rank 0。[查看 README 开头](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:7)

用户：不是，我是说在更新这边开头的目录。

助手：我刚才把说明加在了目录外。现在把前向的终点和章末的反向问题写进目录树，并撤回刚加的两段导言。

助手：已更新开头的阅读目录。§3 下面列出了前向终点、下一问和待验证项，刚才加在目录外的两段已撤回。[查看目录](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:7)

用户：然后这边的章末的部分，我们是不是没有搞清楚，还是说我们这边的 Context Parallel Nita 能开多个 step 来讲呢？
如果我们要没有结束的话，那这边就不应该直接跟我说结束了。

助手：我核对一下 Picotron 的当前阅读位置和章末记录，区分已经讨论过的前向机制、还要一起读的章末图，以及后续可以单开的步骤。

**Context Parallel 还在读。** 我之前说“前向讲解已经完成，可以收束”说早了。我们实际讨论到了 §2.3，已经推过多个 K/V 块怎样合成 `out_E`。章末图虽然已经写出来，但还没一起走完最后两行。项目的阅读入口也仍然指向 CP 前向。[当前阅读位置](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/README.md:44)

**章末现在要看的是从 `out_E` 到 loss 的交接。** `out_E` 是这一层注意力为位置 E 算出的向量，留在 rank 1。图中的 `out_proj, ...` 把后续模型计算压成了一行。走完这些计算，模型才为位置 E 给出一组覆盖词表的 logits。又因为训练目标向后错一位，输入 `E F G H` 配的是目标 `F G H I`，所以 E 这一行的 logits 要和 F 算交叉熵。这就是当前前向章该收束的地方。[章末图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md:322)

**CP 可以作为一个 topic，分多个 step 来读。** 我建议按三个能独立核对的问题拆：

| 阅读步骤 | 要回答的问题 | 当前状态 |
|---|---|---|
| 前向 | rank 1 怎样用远端 K/V 算出 `out_E`，再接到 E 对 F 的 loss？ | §2.1～§2.3 已讨论，当前接着读章末 |
| 反向 | E 的 loss 在 rank 1 产生。A～D 的 K/V 来自 rank 0，它们的梯度贡献怎样传回并累积？ | 候选下一步，入口是 `RingAttentionFunc.backward` |
| 训练更新验证 | 各段反向完成后，共享参数的梯度怎样汇合？固定版本在 CP=2、DP=1 时，更新是否与单卡等价？ | 待验证，结论留到核对训练入口和实际结果之后 |

所以当前进度应该说成：**CP 前向已读到章末，下一处是 `out_E → logits_E → target F`；CP 专题仍在进行中。**

Step 009 编号与 Step 010 接续的确认见[本轮交流](../step-010-context-parallel-backward/flow.md)。
