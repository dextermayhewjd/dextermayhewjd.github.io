# 并行章节试读：从图里的已知信息能推到下一步吗？

**状态**　先在 Picotron Step 012 试读。是否将这一办法纳入 `repo-reading-chapter-flow`，留待实际反馈后判断。[原讨论](../../00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/flow.md#对照-step-011-的-flow-试读本章)

## Step 011 暴露了什么问题？

在 Expert Parallel 的分发图中，rank 0 的原行号 `[0,1,0,1]` 只够读出 E、F、E、F。读者想知道专家 0 为什么收到空段、专家 3 为什么收到两行，还需要专家排列顺序和各段长度。按专家 0–3 列出段长 `[0,1,1,2]` 之后，才可以亲自切出 `[] | [E] | [F] | [E,F]`。一句“分给对应专家”不能提供这次划分的依据。[Step 011 的原始追问与小图](../../00-repo-reading/repositories/picotron/topics/02-parallel-training/05-expert-parallel/steps/step-011-expert-parallel-forward/flow.md)

这次回看还发现三处值得沿用的调整。章首先交代 router 工作前两卡已有什么；章中的整批收发图只展示一次，各小节放大其中一个交接；章末回到章首的 E 和相同的双 rank 布局，补上去程原行号怎样用于回程累加。

## 在 Step 012 怎样试读？

起草时从相近步骤的 Flow 选一个读者实际遇到的问题。读图时遮住下一行，只留下当前两张卡持有的数据和下一次运算所需的输入，看看凭这些能否推出交接。适合停下来问的地方，是同一个 E 的含义或持有者发生变化的地方。

| Step 012 的位置 | 一次只看一个关系 |
| --- | --- |
| 章首 → §2.1 | 下投影的本地贡献和求和后的完整输出，在哪个时刻可以由一张卡接手 E？ |
| §2.2 | E 的完整输入只在 rank 1 时，rank 0 的上投影缺哪一行？ |
| §2.3 → §2.4 | 两卡上同为四维的一行，什么时候是不同通道，什么时候可以逐坐标相加？ |

以上是带读的观察点。每次先听读者怎样判断，再对照图和源码。读者能推出交接，就继续往下；若缺少一项依据，先在终端展示补上这一项的局部图，经确认后再修订该段 README。具体反馈及改稿前后保存在[本步 Flow](../../00-repo-reading/repositories/picotron/topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/flow.md)。
