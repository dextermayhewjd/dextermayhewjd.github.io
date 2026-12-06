# 完成组缓冲 · 消费端赶不上时谁等待？

[专题导航](../README.md) · [机制正文](../transfer-queue-mechanism.md)

一个 prompt group 已经生成，训练端还差几组才能凑够一个 batch。先找完成回调或生产协程，再从写入动作反查积压在哪里被限制。

| 框架与版本 | 观察这一组数据 | 关键调用 |
| --- | --- | --- |
| [Slime 报告](../reports/slime.md) · [540ea919e45b](https://github.com/THUDM/slime/tree/540ea919e45b8b929198abce008a103be9cfc779) | 完成回调把 (gid, result) 放入本地 output_queue。收集器只取本轮还缺的组；生产循环在接纳新任务时检查 ready 数量。已经在途的任务仍能完成。 | [完成回调入队](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L273) · [接纳条件](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L204) · [按缺口领取](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L312) |
| [Miles 报告](../reports/miles.md) · `v0.2.0` · [8e419cc739fb](https://github.com/radixark/miles/tree/8e419cc739fb09b5f21085aeacc7f6fd951084e1) | _worker_loop 写 DataBufferInput。默认实现满时 await Condition，消费者删除所取条目后 notify_all，再按消费时的权重版本处理过旧组。 | [写入前等待](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L199) · [唤醒生产者](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L261) · [带版本领取](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L232) |
| [SkyRL 报告](../reports/skyrl.md) · `skyrl-v0.5.0` · [87d196532420](https://github.com/skyrl-project/SkyRL/tree/87d1965324200dcfa73f57f1e58de86514f14172) | 每个 epoch 建一个有界 asyncio.Queue。生成方先取得 admission slot，完成后 put_nowait；达到 QueueFull 是断言失败。训练方等待组到达，另一分支同时检查生成是否结束。 | [创建队列](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L517) · [接纳与入队](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L983) · [等待领取](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L877) |

排查长尾时可分别记录在途组数、已完成组数和等待领取的时间。特别是写入前被挂起的 Miles 生产协程，与 Slime 暂缓接纳新任务，停在不同的生命周期位置。
