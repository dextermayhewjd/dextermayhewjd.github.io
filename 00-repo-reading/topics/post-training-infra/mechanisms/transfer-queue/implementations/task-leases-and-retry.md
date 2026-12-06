# 任务领取与重试 · 未完成的工作怎样再进入生成？

[专题导航](../README.md) · [机制正文](../transfer-queue-mechanism.md)

假设一组会话里还有一个未完成，当前 worker 中断了。沿恢复路径先看留存的对象，再看下一次提交怎样取得它。

| 框架与版本 | 观察这一组数据 | 关键调用 |
| --- | --- | --- |
| [Slime 报告](../reports/slime.md) · [540ea919e45b](https://github.com/THUDM/slime/tree/540ea919e45b8b929198abce008a103be9cfc779) | straw reader 取得 lease 和数据引用。分布式生成 actor 对可重试组调用 _rebuffer，经 QueueReader.add_samples 将更新的交付归还 controller；下一次领取可接回 partial 或 ready 结果。 | [领取](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1050) · [生成侧重试](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L392) · [归还 controller](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1195) |
| [Miles 报告](../reports/miles.md) · `v0.2.0` · [8e419cc739fb](https://github.com/radixark/miles/tree/8e419cc739fb09b5f21085aeacc7f6fd951084e1) | 默认 fully-async DataBuffer 按 unused handler 决定 drop/retry。retry 路径将 prompt_group 放回本地 deque；下次提交优先 popleft 并重新生成。该路径的交接数据是 prompt group。 | [选择策略](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L83) · [回收 prompt](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L281) · [优先重新提交](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L158) |

一个需要区分的边界是工具副作用。重新获得 lease 或重新提交 prompt，只能证明框架重新接纳了任务；要判断上一次工具输出能否复用，还需查看具体 Agent 环境保存的状态。
