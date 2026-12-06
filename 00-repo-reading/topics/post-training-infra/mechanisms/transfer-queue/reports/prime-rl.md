# Prime-RL · TrainSink 组批，ZMQ 把 StepBatch 交给训练 rank

[专题导航](../README.md) · [机制正文](../transfer-queue-mechanism.md) · 源码版本 `v0.11.1.dev149`、`v0.12.0` · [0c846e03b025](https://github.com/PrimeIntellect-ai/prime-rl/tree/0c846e03b025a65b3c9a62a439f547a48ecc938a)（2026-12-04） · 本地源码根目录 `/home/fredkeira/projects/prime-rl`

本版本未找到外部 `transfer_queue` 的生产调用。orchestrator 先按 episode/group 累积可训练数据，再通过批次传输接口交给训练进程。[src/prime_rl/orchestrator/train_sink.py:269](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/train_sink.py#L269) · [src/prime_rl/orchestrator/orchestrator.py:822](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L822)

1. **进入待训练集合。** orchestrator 对已结束 episode 调 `train_sink.add`，取消和失败走单独的方法。`take_batch` 选出可发批次。这里积压的是待组批样本。[src/prime_rl/orchestrator/orchestrator.py:647](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L647) · [src/prime_rl/orchestrator/orchestrator.py:682](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L682) · [src/prime_rl/orchestrator/orchestrator.py:703](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L703)
2. **交付。** orchestrator 调 `sender.send(step_batch)`。ZMQ `BatchSender` 处理当前 step 的请求；trainer 的接收方等待数据并调用 `receive`，预取分支可通过 `poll/batch` 准备批次。这里传递的单位是 step。[src/prime_rl/orchestrator/orchestrator.py:822](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L822) · [src/prime_rl/transports/batch/zmq.py:87](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/transports/batch/zmq.py#L87) · [src/prime_rl/trainer/rl/data.py:280](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/trainer/rl/data.py#L280)
3. **确认与恢复。** 正常发出后调用 `train_sink.shipped`。启用 `retain` 时应结合 step log 的写入、发布与读取理解重启恢复；保留已发 step 和重复训练采样是不同的协议动作。[src/prime_rl/orchestrator/orchestrator.py:834](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L834) · [src/prime_rl/transports/batch/zmq.py:144](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/transports/batch/zmq.py#L144) · [src/prime_rl/transports/batch/log.py:18](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/transports/batch/log.py#L18)

## 源码调用位置

按文件展开可查调用者与行号。同一函数中的每个行号都链接到本页固定的提交。方法作为回调传入或交给执行器时单列。直接接入的框架收录数据平面 API 与框架适配入口，其他框架收录上文所述对应路径的交接调用。

<details>
<summary>src/prime_rl/orchestrator/orchestrator.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `Orchestrator.ingest` | `self.train_sink.cancel` [L647](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L647)<br>`self.train_sink.fail` [L657](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L657)<br>`self.train_sink.add` [L682](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L682) |
| `Orchestrator.discard` | `self.train_sink.release_samples` [L698](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L698)<br>`self.train_sink.discard_queued` [L699](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L699) |
| `Orchestrator.take_queued_batch` | `self.train_sink.take_batch` [L703](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L703) |
| `Orchestrator.ship` | `self.sender.send` [L822](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L822)<br>`self.train_sink.shipped` [L834](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L834) |
| `Orchestrator.start_draining` | `self.train_sink.discard_queued` [L930](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L930)<br>`self.train_sink.cancel` [L934](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L934) |
| `Orchestrator.open_work` | `self.train_sink.state_dict` [L1305](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L1305) |
| `Orchestrator.resume_open_work` | `self.train_sink.load_state_dict` [L1321](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/orchestrator/orchestrator.py#L1321) |

</details>

<details>
<summary>src/prime_rl/trainer/rl/data.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `StepPrefetcher._run` | `self.receiver.poll` [L280](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/trainer/rl/data.py#L280)<br>`self.receiver.batch` [L281](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/trainer/rl/data.py#L281)<br>`self.receiver.wait` [L283](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/trainer/rl/data.py#L283)<br>`self.receiver.receive` [L284](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/trainer/rl/data.py#L284) |

</details>

<details>
<summary>src/prime_rl/transports/batch/zmq.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `BatchSender.send` | `self.socket.send_multipart` [L107](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/transports/batch/zmq.py#L107) |
| `BatchSender._offer` | `self.socket.send_multipart` [L132](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/transports/batch/zmq.py#L132) |
| `BatchSender._receive_request` | `self.socket.recv_multipart` [L161](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/transports/batch/zmq.py#L161) |
| `BatchSender._queued_requests` | `self.socket.recv_multipart` [L169](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/transports/batch/zmq.py#L169) |
| `BatchReceiver.poll` | `self.socket.recv_multipart` [L250](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/transports/batch/zmq.py#L250) |
| `BatchReceiver.wait` | `self.socket.send` [L268](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/transports/batch/zmq.py#L268)<br>`self.socket.recv_multipart` [L271](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/transports/batch/zmq.py#L271) |

</details>
