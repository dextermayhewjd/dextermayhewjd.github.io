# Picotron · 一个训练程序怎样获得分布式训练能力

## 阅读导言

跟着同一个 Llama 训练程序，观察它怎样从一次参数更新扩展到多卡协作。先认出模型、参与计算的进程和训练数据，再看三种改动分别落在哪里。张量并行改变一层内部的计算，数据并行改变副本之间的梯度同步，流水线并行改变模型层的归属和微批的前后向顺序。

## 四个 Topic 与八个官方 Step

Topic 只在每组首行标出，空白格沿用上方最近的 Topic。Step 沿用教程目录里的 1–8。每一行对应一个可以打开的代码版本。对读相邻两步时，先找下表点出的那一处变化。

| Topic | 官方 Step | 这一步给训练程序加了什么 |
| --- | --- | --- |
| 训练基础 | [Step 1 · 建模](topics/01-training-basics/steps/step-001-modeling/README.md) | 构建 Llama，用随机 token 和目标值完成前向、反向和一次参数更新，得到后续各步共用的训练流程。[教程源码](../../../../picotron_tutorial/step1_modeling/train.py) |
| | [Step 2 · 进程组](topics/01-training-basics/steps/step-002-process-group-manager/README.md) | 按 TP、DP、PP 配置给进程分组，让每个进程知道自己在各组中的位置以及要和谁协作。[教程源码](../../../../picotron_tutorial/step2_process_group_manager/process_group_manager.py) |
| | [Step 3 · 数据加载](../../../../picotron_tutorial/step3_dataloader/dataloader.py) | 从文本序列生成输入 token 和错开一位的目标 token，按微批交给训练循环。 |
| 张量并行（TP） | [Step 4 · 切分层内计算](../../../../picotron_tutorial/step4_tensor_parallel/tensor_parallel.py) | 把注意力和前馈层的指定投影换成并行层，让同组进程各算一个分片，共同完成这一层。 |
| 数据并行（DP） | [Step 5 · 朴素数据并行](../../../../picotron_tutorial/step5_data_parallel_naive/data_parallel.py) | 各模型副本处理不同样本，更新前逐个参数同步梯度，使对应参数按相同的平均梯度更新。 |
| | [Step 6 · 梯度分桶](../../../../picotron_tutorial/step6_data_parallel_bucket/data_parallel.py) | 把多个参数的梯度放入同一桶，桶里的梯度就绪后一起发起异步同步。 |
| 流水线并行（PP） | [Step 7 · 全前向后全反向（AFAB）](../../../../picotron_tutorial/step7_pipeline_parallel_afab/pipeline_parallel.py) | 把连续模型层分给不同阶段，先完成所有微批的前向，再做反向，阶段间传递激活值和梯度。 |
| | [Step 8 · 交替前后向（1F1B）](../../../../picotron_tutorial/step8_pipeline_parallel_1f1b/pipeline_parallel.py) | 沿用模型分段，增加一种调度。预热后，每个阶段在稳定段交替做一次前向和一次反向，最后收完剩余反向。 |

## 怎样对照 Megatron 0.19.2

教程里读新增机制，Picotron 主仓里看这些机制怎样组合。到 Megatron 时沿同一职责回查。下列源码与学习仓库在本机 `projects/` 下并排放置。

- **训练基础**看模型、数据和更新在同一循环中的位置。官方小例子采用 TP=2、PP=1。[小训练循环](../../../../Megatron-LM-0.19.2/examples/run_simple_mcore_train_loop.py)
- **TP** 看构建 GPT 时怎样为前馈层选并行投影。[GPT 层定义](../../../../Megatron-LM-0.19.2/megatron/core/models/gpt/gpt_layer_specs.py)
- **DP** 看模型参数怎样接入梯度缓冲区。[分布式数据并行包装](../../../../Megatron-LM-0.19.2/megatron/core/distributed/distributed_data_parallel.py)
- **PP** 看配置怎样决定执行哪种前后向调度。[前后向调度入口](../../../../Megatron-LM-0.19.2/megatron/core/pipeline_parallel/schedules.py)

## 每步的正文怎样写

沿用官方 Step 编号。章首点出这一步改动的位置。正文沿同一份数据往下读，每问配一小段真实代码和一句交接说明。跨进程传递难以用一句话讲清时，再画局部图。

章末留一处 Megatron 对照。完整实验单独链接，读者可以按当前问题打开。[Step 1 的三个短问题](topics/01-training-basics/steps/step-001-modeling/README.md)

## 当前阅读位置与源码版本

当前进入[官方 Step 2 · 进程组](topics/01-training-basics/steps/step-002-process-group-manager/README.md)，用两个进程看清建组发生在何处、各自怎样取得伙伴名单，以及何时接回 Step 1 的训练更新。[本步带读记录](topics/01-training-basics/steps/step-002-process-group-manager/flow.md) · [回顾 Step 1](topics/01-training-basics/steps/step-001-modeling/README.md)

- 教程 `projects/picotron_tutorial`，固定提交 `8c14c925`。[官方教程快照](https://github.com/huggingface/picotron_tutorial/tree/8c14c925e2069ec2756cdf1510ed2b8bb56a098e)
- 完整实现 `projects/picotron`，固定提交 `59714b1b`。[主仓训练入口](../../../../picotron/train.py) · [官方源码快照](https://github.com/huggingface/picotron/tree/59714b1bf25541dbeb6f5a721ed15f6d0768e786)
- 原版对照 `projects/Megatron-LM-0.19.2`，标签 `core_v0.19.2`，提交 `4b4acac9`。[NVIDIA 源码快照](https://github.com/NVIDIA/Megatron-LM/tree/4b4acac9a1d28ea6829c8d4f566d75698a21249d)
