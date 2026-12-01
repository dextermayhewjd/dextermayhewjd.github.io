# Topic 02 · 并行训练 / 专家并行（EP）

**Megatron Core 0.19.2 对照与实现规划**　[Picotron 八步路线](../../../README.md) · [上下文并行](../04-context-parallel/README.md)

## 1. 从 Picotron 的哪一层进入？

官方教程的八步覆盖 TP、DP、PP。Picotron 主仓固定提交 `59714b1b` 增加 CP，进程网格是 `[DP, PP, CP, TP]`。其 DecoderLayer 直接构建稠密 `MLP(config)`，这个版本没有 MoE 路由器、分布到不同 rank 的专家或 EP 进程组。[分组实现](../../../../../../../picotron/picotron/process_group_manager.py) · [DecoderLayer](../../../../../../../picotron/picotron/model.py)

沿 Step 004 的前馈层切入。EP 把不同专家的 MLP 权重放在不同 EP rank；若每个专家内部还要切矩阵，Megatron 另有 expert tensor parallel（ETP）。EP 的主要通信对象是被路由到专家的 token 隐藏向量。[专家的本地编号与并行组](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/moe_layer.py#L166-L182)

## 2. 跟一个 token 到专家，再回原位置

教学例子取 EP=2、4 个路由专家、ETP=1。EP rank 0 持有 E0、E1，EP rank 1 持有 E2、E3。观察起初在 rank 0 的 token A；假设 top-2 router 为它选 E1 和 E3，权重分别为 p1、p3。

```text
原位置 A → router → 两个目标 (E1,p1)、(E3,p3)
                   ├─ 本地 E1 收到 x_A → E1(x_A)
                   └─ dispatch 到 rank 1 → E3 收到 x_A → E3(x_A)
combine 回到 A 的位置 → p1·E1(x_A) + p3·E3(x_A)
```

上式表示数学结果。选用 Megatron 的 `alltoall` dispatcher 时，按目的 rank 整理 token，经过 EP 组的 all-to-all 送到专家所在 rank；本地专家计算后沿反向交换路径发回，恢复位置并合并。每个 rank 收到的 token 数可以不同，dispatcher 要随路由结果计算交换大小。实现也提供其他 dispatcher。本专题先读这一条路径。[MoELayer 选择 dispatcher](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/moe_layer.py#L278-L310) · [token 分发与回收](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/token_dispatcher.py)

## 3. 在 Megatron 中怎样组合五种并行？

本专题所说的 **5D** 指 TP、DP、PP、CP、EP 五种能力。在常规配置中，Megatron 在同一批进程上为稠密层和专家层分别生成 rank 网格，PP 分段须一致。以下按常规训练取额外重计算分组因子为 1。[分组与可整除性检查](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/parallel_state.py#L793-L826)

| 16 个进程的示例 | 如何核算 | 有什么含义 |
| --- | --- | --- |
| 稠密层 | TP=2 × CP=2 × PP=2 × DP=2 = 16 | 注意力、稠密权重和数据副本的分组 |
| 专家层 | ETP=2 × EP=2 × PP=2 × 专家 DP=2 = 16 | 专家内部的矩阵分片、不同专家的归属和同一专家的副本 |

这里 EP 已经出现在第二行；两行共用这 16 个进程。专家总数需能被 EP 整除。同一专家分片在多个副本上的梯度走 expert-DP 组；共享参数按它们所属的并行组同步。[本地专家归属](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/moe_layer.py#L166-L182) · [专家副本组](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/parallel_state.py#L1341-L1357)

在已有 Megatron MoE 训练配置中，先用 2 个进程、4 个专家验证路由与回收。例如配置 `--num-experts 4 --expert-model-parallel-size 2 --expert-tensor-parallel-size 1 --moe-router-topk 2 --moe-token-dispatcher-type alltoall`，先取 TP=CP=PP=1。再扩大到表中的 16 个进程，配置 TP、CP、PP 各 2，ETP 改为 2，EP 保持 2，并为 TP + MoE 配置序列并行。DP 和专家 DP 由各自网格推得。上述是并行配置示例，需与具体 MoE 模型、层数、序列长度及训练启动配置配套。[Megatron 并行组初始化](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/parallel_state.py) · [MoE 层训练入口](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/moe/moe_layer.py)

## 4. 如果要给 Picotron 增加 EP

1. **先建立单进程参照。** 在选定的 DecoderLayer 中接入 router 和多个专家 MLP。固定权重和输入，保存每个 token 的专家选择、路由权重和输出。
2. **用两个 rank 跑通 EP。** 按专家编号分配本地权重，按路由结果分发隐藏状态、运行本地专家，再把结果送回原 token。通信需支持反向传播。用相同输入对照单进程的输出、输入梯度和对应专家权重梯度，覆盖某个专家收到零个 token 的情况。
3. **再组合训练网格。** 扩展进程组管理器以区分 EP、ETP 和专家副本组。接回 CP 的序列分片、PP 的阶段归属、稠密参数与专家参数的梯度同步，以及按专家编号保存和恢复的 checkpoint。先逐组验证，再跑一次组合后的参数更新。[Picotron 训练入口](../../../../../../../picotron/train.py) · [Megatron 分组参照](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/parallel_state.py)

本入口记录实现路线和静态源码对照。两个拓扑例子均为教学配置。
