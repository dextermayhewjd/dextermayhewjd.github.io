# 训练分片交付 · 训练 rank 收到的是哪份数据？

[专题导航](../README.md) · [机制正文](../transfer-queue-mechanism.md)

本轮 batch 已经选好。跟随 rank r 查两点：生产者什么时候切 DP 分片，以及跨进程传递的引用在哪里变回 tensor 字典。

| 框架与版本 | 观察这一组数据 | 关键调用 |
| --- | --- | --- |
| [Slime 报告](../reports/slime.md) · [540ea919e45b](https://github.com/THUDM/slime/tree/540ea919e45b8b929198abce008a103be9cfc779) | RolloutManager 转换样本后交 BatchBuilder 按 DP 切分。默认发布 Ray 引用；straw 发布 TrainBatchRef 并附批次、rank、plan 信息。训练 actor 取第 r 个引用、校验身份并解包。 | [转换](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/rollout.py#L385) · [straw 分片](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/batch_builder.py#L510) · [取回 rank 对应引用](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/utils/data.py#L307) |
| [Miles 报告](../reports/miles.md) · `v0.2.0` · [8e419cc739fb](https://github.com/radixark/miles/tree/8e419cc739fb09b5f21085aeacc7f6fd951084e1) | RolloutExecutor.get 可以整批 put 后让消费端切分，也可以每个 shard 分别 put。训练 actor 通过 process_rollout_data 选择读取单位；remove_rollout_data_refs 在训练完成后移除引用。 | [整批写入](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/ray/rollout/rollout_executor.py#L251) · [逐分片写入](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/ray/rollout/rollout_executor.py#L257) · [按配置读取](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/data.py#L335) · [释放](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/data.py#L384) |

Miles 的 delay_split_train_data_by_dp 改变切分位置。Slime 的 rollout_data_transport 改变发布方式。这两个配置作用于不同问题，排查某个 rank 的缓冲或读取成本时应分别定位。
