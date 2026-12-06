# D02-3 · #8 独立异步缓冲队列（TransferQueue / ReplayBuffer）

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-transfer_queue_buffer) · [阅读清单 #8](../current-reading-list.md#reading-8) · [L2 源码精读](../mechanisms/transfer-queue/README.md)

## 1. 最基本原理（白板层）

Rollout 生成一组组轨迹的节奏，和训练端按固定全局批次消耗样本的节奏很难严丝合缝。**独立异步缓冲队列 / 分区存储（TransferQueue / ReplayBuffer）**在生产者和消费者之间架起一块有界缓冲区：生成好的一组组结果先进缓冲排队（或按列写表等待评估补齐字段），训练端攒够一批再从另一头取走消费；队列写满就对上游施加反压，空了则挂起等待新样本唤醒。

## 2. 一张最小白板图

```text
Rollout Workers（按组生产）               Trainer Ranks（按批消费）
   ├─ 完成组写入 ──► [ 有界队列 / 按列分区存储 ] ──► 取够一轮 Batch 分片交付训练
                        ├─ 写满时：上游限流 / 挂起等待（反压）
                        └─ 缺数据时：消费端挂起等通知唤醒
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **反压落点与死锁风险**：是在提交新任务前看积压主动限流（Slime），还是缓冲区满时直接挂起写入协程（Miles `DataBuffer`）——一旦反压位置或条件唤醒漏掉，就会在长尾/异常时双边卡死。
2. **按字段补列存储与释放时机**：在 TransferQueue 类共享表里，生成写轨迹列、Verifier 补 reward 列、训练按需只读某些列——同一行数据必须等最后一个消费者用完才敢清理。
3. **未完成任务的租约（Lease）交接与大对象传输**：半途归还或超时的任务靠 `lease` 防重复消费；百万 token 级别的分片从缓冲区送往多个训练 rank 还需控制序列化与通信开销（如 `ObjectStore` 引用）。

## 4. 已知锚点与证据边界

- **已有 L2 专题**：[TransferQueue L2 专题](../mechanisms/transfer-queue/README.md) · [八大暗礁地图](../mechanisms/README.md)
- **代表框架与 PR 线索**：`slime` [#86](https://github.com/THUDM/slime/pull/86) · `skyrl` [#145](https://github.com/skyrl-project/SkyRL/pull/145) · `verl` [#3649](https://github.com/verl-project/verl/pull/3649) · `nemo-rl` [#2439](https://github.com/NVIDIA-NeMo/RL/pull/2439) / [#2448](https://github.com/NVIDIA-NeMo/RL/pull/2448) · `relax` [#286](https://github.com/redai-studio/Relax/pull/286) · `miles` [#3476](https://github.com/radixark/miles/pull/3476)

> **证据边界**：本卡为 L1 白板原理，固定提交源码核对见上方 L2 专题，本卡不计为个人已掌握。
