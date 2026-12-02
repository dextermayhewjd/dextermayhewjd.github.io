# Picotron · 一个训练程序怎样获得分布式训练能力

## 阅读导言

跟着同一个 Llama 训练程序，观察它怎样从一次参数更新扩展到多卡协作。先认出模型、参与计算的进程和训练数据，再看三种改动分别落在哪里。张量并行改变一层内部的计算，数据并行改变副本之间的梯度同步，流水线并行改变模型层的归属和微批的前后向顺序。

## 两个 Topic 与八个官方 Step

Topic 01 的三个步骤建立训练基础。Topic 02 沿同一训练循环，按张量并行、数据并行和流水线并行组织。Step 001–008 均可进入章节正文。

| 一级 Topic | 专题 | 官方 Step | 这一步给训练程序加了什么 |
| --- | --- | --- | --- |
| 01 · 训练基础 | — | [Step 1 · 建模](topics/01-training-basics/steps/step-001-modeling/README.md) | 构建 Llama，用随机 token 和目标值完成前向、反向和一次参数更新，得到后续各步共用的训练流程。[教程源码](../../../../picotron_tutorial/step1_modeling/train.py) |
| 01 · 训练基础 | — | [Step 2 · 进程组](topics/01-training-basics/steps/step-002-process-group-manager/README.md) | 按 TP、DP、PP 配置给进程分组，让每个进程知道自己在各组中的位置以及要和谁协作。[教程源码](../../../../picotron_tutorial/step2_process_group_manager/process_group_manager.py) |
| 01 · 训练基础 | — | [Step 3 · 数据加载](topics/01-training-basics/steps/step-003-dataloader/README.md) | 从文本序列生成输入 token 和错开一位的目标 token，按微批交给训练循环。 |
| 02 · 并行训练 | 张量并行（TP） | [Step 4 · 切分层内计算](topics/02-parallel-training/01-tensor-parallel/steps/step-004-tensor-parallel/README.md) | 把注意力和前馈层的指定投影换成并行层，让同组进程各算一个分片，共同完成这一层。 |
| 02 · 并行训练 | [数据并行（DP）](topics/02-parallel-training/02-data-parallel/README.md) | [Step 5 · 朴素数据并行](topics/02-parallel-training/02-data-parallel/steps/step-005-data-parallel-naive/README.md) | 各模型副本处理不同样本；同步开启时，参数 hook 在 DP 组内逐个参数归约本次反向的梯度。 |
| 02 · 并行训练 | [数据并行（DP）](topics/02-parallel-training/02-data-parallel/README.md) | [Step 6 · 梯度分桶](topics/02-parallel-training/02-data-parallel/steps/step-006-data-parallel-bucket/README.md) | 把多个参数的梯度放入同一桶，桶里的梯度就绪后一起发起异步同步。 |
| 02 · 并行训练 | [流水线并行（PP）](topics/02-parallel-training/03-pipeline-parallel/README.md) | [Step 7 · 全前向后全反向（AFAB）](topics/02-parallel-training/03-pipeline-parallel/steps/step-007-pipeline-parallel-afab/README.md) | 把连续模型层分给不同阶段，先完成所有微批的前向，再做反向，阶段间传递激活值和梯度。 |
| 02 · 并行训练 | [流水线并行（PP）](topics/02-parallel-training/03-pipeline-parallel/README.md) | [Step 8 · 交替前后向（1F1B）](topics/02-parallel-training/03-pipeline-parallel/steps/step-008-pipeline-parallel-1f1b/README.md) | 沿用模型分段，增加一种调度。预热后，每个阶段在稳定段交替做一次前向和一次反向，最后收完剩余反向。 |

## 官方八步之后的并行专题

| 专题 | 源码来源与阅读问题 |
| --- | --- |
| [04 · 上下文并行（CP）](topics/02-parallel-training/04-context-parallel/README.md) | Picotron 主仓已有实现。沿一条长序列看输入切片、Ring Attention 与训练更新。 |
| [05 · 专家并行（EP）](topics/02-parallel-training/05-expert-parallel/README.md) | Megatron Core 0.19.2 对照。跟一个 token 走完路由、跨 rank 分发、本地专家计算和回收，并规划怎样接入 Picotron。 |
| [06 · 序列并行（SP）](topics/02-parallel-training/06-sequence-parallel/README.md) | Megatron Core 0.19.2 对照。沿用 Step 004 的稠密 MLP，看同一 TP 组怎样在投影两侧收齐输入、按序列分发输出。 |

## 怎样对照 Megatron 0.19.2

教程里读新增机制，Picotron 主仓里看这些机制怎样组合。到 Megatron 时沿同一职责回查。下列 Megatron 链接均指向同一固定版本的源码。

- **训练基础**看模型、数据和更新在同一循环中的位置。官方小例子采用 TP=2、PP=1。[小训练循环](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/examples/run_simple_mcore_train_loop.py)
- **TP** 看构建 GPT 时怎样为前馈层选并行投影。[GPT 层定义](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/models/gpt/gpt_layer_specs.py)
- **DP** 看模型参数怎样接入梯度缓冲区。[分布式数据并行包装](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/distributed/distributed_data_parallel.py)
- **PP** 看配置怎样决定执行哪种前后向调度。[前后向调度入口](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/pipeline_parallel/schedules.py)

## 每步的正文怎样写

沿用官方 Step 编号。章首点出这一步改动的位置。正文沿同一份数据往下读，每问配一小段真实代码和一句交接说明。跨进程传递难以用一句话讲清时，再画局部图。

章末留一处 Megatron 对照。完整实验单独链接，读者可以按当前问题打开。[Step 1 的三个短问题](topics/01-training-basics/steps/step-001-modeling/README.md)

## 当前阅读位置与源码版本

当前阅读 [Step 012 · Megatron Sequence Parallel](topics/02-parallel-training/06-sequence-parallel/steps/step-012-sequence-parallel/README.md)。从 Step 004 的下投影求和进入，看完整的 E 在哪些阶段由两卡持有，又在哪一步回到 rank 1。

已讲完 [Step 011 · Megatron Expert Parallel 前向](topics/02-parallel-training/05-expert-parallel/steps/step-011-expert-parallel-forward/README.md)，从 token E 的专家选择跟到分发、专家计算与结果回收。

已讲完 [Step 010 · Context Parallel Backward](topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/README.md)，从 `dout_E` 追到 Q/K/V 的梯度归位，回到本地投影继续反向。[本步带读记录](topics/02-parallel-training/04-context-parallel/steps/step-010-context-parallel-backward/flow.md) · [回顾 Step 009 前向](topics/02-parallel-training/04-context-parallel/steps/step-009-context-parallel-forward/README.md)

- 教程 `projects/picotron_tutorial`，固定提交 `8c14c925`。[官方教程快照](https://github.com/huggingface/picotron_tutorial/tree/8c14c925e2069ec2756cdf1510ed2b8bb56a098e)
- 完整实现 `projects/picotron`，固定提交 `59714b1b`。[主仓训练入口](../../../../picotron/train.py) · [官方源码快照](https://github.com/huggingface/picotron/tree/59714b1bf25541dbeb6f5a721ed15f6d0768e786)
- 原版对照 `projects/Megatron-LM-0.19.2`，标签 `core_v0.19.2`，提交 `4b4acac9`。[NVIDIA 源码快照](https://github.com/NVIDIA/Megatron-LM/tree/4b4acac9a1d28ea6829c8d4f566d75698a21249d)
