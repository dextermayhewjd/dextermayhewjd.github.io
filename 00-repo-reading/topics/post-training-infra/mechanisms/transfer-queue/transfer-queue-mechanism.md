# Transfer Queue · rollout 样本完成后，训练端怎样取走？

[专题导航](README.md) · [机制阅读地图](../README.md) · [上一篇：Trajectory Management](../../scenarios/trajectory-management/README.md)

上一篇跟着一个 Agent，看两轮模型请求怎样形成训练样本。本篇从**一个已经完成的 prompt group** 出发，追踪它在哪里等待、谁选中它、训练进程拿到的是数据还是引用，以及什么时候可以释放它。

九个本地版本中，**verl、Relax、NeMo-RL、ROLL 有外部 Python 包 `transfer_queue` 的生产调用**。**Slime 和 Miles 用自己的完成队列、任务调度或对象存储交接样本。** 2026-12-04 的推荐矩阵将 TransferQueue 和 ReplayBuffer 合在一项，记录了 6/9；各框架的调用结论对应导航表所列的固定提交。[原始矩阵与 PR](../../snapshots/2026-12-04/runs/v1-baseline/comparison/05_diffusion_matrix.md)

## 从一份完成的 group 到一次训练读取

1. **生成方交付结果。** 一条 rollout 可以产生多个训练行。verl 先写每条轨迹，再标记整组的完成状态；Slime 本地 worker 和 Miles 缓冲的是已经生成的 group。
2. **收集方决定能否组批。** 把生成结束与样本被训练端选中分开看。失败、版本过旧或不满足过滤条件时，生成成功过的数据也可能离开候选集合。[完成组缓冲](implementations/completed-group-buffering.md)
3. **训练进程取字段或分片。** 跨进程后追踪消费者手上的对象。它可能是分区内的行键、允许选择字段的 meta，或者训练 rank 对应的对象引用。[分区存储](implementations/partitioned-sample-storage.md) · [训练分片交付](implementations/training-shard-transfer.md)
4. **完成消费或恢复执行。** 已选行的清理、训练引用的释放、未完成任务的归还发生在不同位置。发生中断时，先确认保存的是部分结果、原始 prompt 还是可直接训练的分片。[任务领取与重试](implementations/task-leases-and-retry.md)

## 先看 verl、Slime、Miles

| 跟踪同一份结果 | verl · PPO v1 | Slime · 本地 fully-async 分支 | Miles · fully-async 分支 |
| --- | --- | --- | --- |
| 刚生成完，谁写？ | Agent worker 分别写轨迹行与 prompt 状态 | Task 完成回调把 `(gid, group)` 放进 worker 的 `output_queue` | 后台生成循环把 `DataBufferInput` 交给 `DataBuffer.put` |
| 下游慢，结果在哪里等？ | 在 train 分区等 trainer 选中 prompt 组 | 在完成队列等本轮领取；worker 按积压量控制新任务接纳 | 在有容量上限的列表中等待；满时生产者挂起在 Condition 上 |
| 谁取走？ | ReplayBuffer 选择组并返回轨迹键，训练路径按 meta 读列 | rollout 收集器领取 group，经转换和 DP 切分后交给训练 rank | rollout 函数按本轮版本领取 group，executor 组批，训练 rank 从对象存储取数据 |
| 最值得追的一处源码 | 选组时清 prompt 键，本轮训练结束后清轨迹键 | 本地完成队列、straw 任务 lease、训练 payload 分别位于三次交接 | DataBuffer 决定哪些组可训练，ObjectStore 决定训练字典怎样跨进程 |
| 调用文件 | [verl](reports/verl.md) | [Slime](reports/slime.md) | [Miles](reports/miles.md) |

## 怎样核查一个“队列”命中

- **看写入和读取两端。** 外部包的依赖或 import 是定位线索。这里将框架业务入口、客户端初始化、一次可到达的写入与读取连起来，再标为直接调用。有的仓走框架封装、装饰器、方法引用、Ray RPC 或字符串方法分派，在详细文件里单独定位。
- **认清交接单位。** 未完成任务的 lease、已生成的 Sample group、训练用的 tensor 列和指向这些数据的引用各有生命周期。仅凭 `queue` 名称无法推出 FIFO、有界容量、允许重复采样或提供重试保证。
- **复查版本。** 各份报告中的提交均对应本机主项目目录，同名版本副本不混用。源码链接固定到 commit。扫描各仓受 Git 跟踪的依赖、配置、导入与包名，再沿生产包的初始化、读写和框架适配函数追调用。各报告下方的索引按文件、调用者、方法和行号组织；叙述中另标历史 PR、示例入口、监控字段与可选插件。集群吞吐、故障恢复效果和运行时加载的用户插件未实测。
