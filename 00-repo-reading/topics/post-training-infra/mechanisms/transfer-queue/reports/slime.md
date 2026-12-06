# Slime · 已完成的 group、可续跑任务和训练分片分别怎样交接

[专题导航](../README.md) · [机制正文](../transfer-queue-mechanism.md) · 源码版本 [540ea919e45b](https://github.com/THUDM/slime/tree/540ea919e45b8b929198abce008a103be9cfc779)（2026-10-27） · 本地源码根目录 `/home/fredkeira/projects/slime`

本版本的生产主包没有找到外部 Python 包 `transfer_queue` 的调用。Slime 在这里有三个不同的交接点。沿上篇《Trajectory Management》导出的 `Sample` 继续读，最短入口是 **完成回调 → 本地结果队列 → 本轮收集器**。[上一专题](../../../scenarios/trajectory-management/README.md) · [slime/rollout/fully_async_rollout.py:273](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L273)

| 观察点 | 实际传递的对象 | 启用与消费 |
| --- | --- | --- |
| 本地 fully-async worker 的 `output_queue` | `(gid, list[Sample])`，一组已完成生成的结果 | fully-async 函数检查数据源能力；没有 `reader_config` 时创建本地 `AsyncRolloutWorker`。上层按本轮还缺的 group 数领取。[slime/rollout/fully_async_rollout.py:58](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L58) · [slime/rollout/fully_async_rollout.py:312](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L312) |
| straw 的任务队列与共享存储 | 带 lease 的任务、partial 数据引用、已完成结果的引用和回执 | `--rollout-data-transport straw` 默认选 `QueueDataSource`。具备 `reader_config` 时选分布式 worker；worker 通过 Ray 调控制器，实际 payload 在共享存储里。[slime/utils/arguments.py:2008](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/utils/arguments.py#L2008) · [slime/rollout/fully_async_rollout.py:65](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L65) · [slime/data/queue_data_source.py:1050](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1050) |
| RolloutManager → 训练 rank | 默认是每个 DP rank 的 Ray 对象引用；straw 模式下引用中携带 `TrainBatchRef` | `BatchBuilder` 转换、分片并发布。训练端按 DP rank 找回自己的分片。默认传输是 `object-store`，另有 `straw` 与 `nixl`。[slime/utils/arguments.py:607](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/utils/arguments.py#L607) · [slime/data/batch_builder.py:510](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/batch_builder.py#L510) · [slime/utils/data.py:307](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/utils/data.py#L307) |

## 先看已完成的 group

1. `AsyncRolloutWorker.__init__` 创建普通 `queue.Queue()`。完成回调把正常结果以 `(gid, result)` 入队；需要重试的组经 `data_buffer.add_samples` 交回数据源。两个分支保留的数据用途不同。[slime/rollout/fully_async_rollout.py:102](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L102) · [slime/rollout/fully_async_rollout.py:269](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L269) · [slime/rollout/fully_async_rollout.py:273](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L273)
2. `_generate_rollout_async` 调 `get_completed_groups(limit=...)`，后者以 `get_nowait()` 领取。调用方再做动态过滤，保留通过的组。超过本轮所需的结果留到下一轮。[slime/rollout/fully_async_rollout.py:158](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L158) · [slime/rollout/fully_async_rollout.py:312](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L312)
3. 消费变慢时，worker 在提交新任务前检查输出队列长度和在途任务。这里的反压位置在**接纳新任务**，已经在途的回调仍可能完成入队。快照读取 ready 列表，恢复时把结果放回队列。[slime/rollout/fully_async_rollout.py:131](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L131) · [slime/rollout/fully_async_rollout.py:138](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L138) · [slime/rollout/fully_async_rollout.py:204](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L204)

## 再看分布式 worker 和训练端

- **领任务和归还 partial。** 分布式生成 actor 调 `QueueReader.get_samples_async`，最终从控制器领取 lease 和引用。中断分支保留可重试的输入，经 `_rebuffer`、`_flush_rebuffers` 归还，由 `QueueReader.add_samples` 调 `controller.return_groups.remote`。这一步决定谁能接手任务。[slime/rollout/fully_async_distributed.py:345](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L345) · [slime/rollout/fully_async_distributed.py:390](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L390) · [slime/rollout/fully_async_distributed.py:437](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L437) · [slime/data/queue_data_source.py:1195](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1195)
- **交付完成结果。** 成功生成并通过过滤的 group 经发布路径保存，控制器按 lease 确认结果；actor 把输出交给自己的 `outputs` 队列，调度端通过 `worker.next.remote()` 领取。此处读到的是生成结果的交付。[slime/data/transport.py:233](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L233) · [slime/data/transport.py:248](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L248) · [slime/rollout/fully_async_distributed.py:336](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L336) · [slime/rollout/fully_async_distributed.py:123](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L123)
- **交付训练分片。** `RolloutManager._generate` 依次执行转换和 `split_by_dp`。默认走 `ray.put`，NIXL 分支指定 tensor transport；straw 分支构造带批次、rank 和 plan 身份的引用。Megatron actor 经 `process_rollout_data` 取引用、校验并解包。训练完成后另行通知 batch builder。[slime/ray/rollout.py:385](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/rollout.py#L385) · [slime/data/batch_builder.py:510](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/batch_builder.py#L510) · [slime/data/batch_builder.py:525](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/batch_builder.py#L525) · [slime/backends/megatron_utils/actor.py:226](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/backends/megatron_utils/actor.py#L226) · [slime/ray/rollout.py:430](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/rollout.py#L430)

**容易混入统计的材料。** 默认内存数据源也能把退回的样本优先取出。可选 HTTP rollout-buffer 插件有独立的 write/read 路由；旧矩阵的 #86 修改的是 rollout buffer 文档。Slime README 提到的外部 TransferQueue 使用方是 Relax，SGLang 的 prefill transfer queue 则是推理侧耗时指标。[slime/data/data_source.py:200](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/data_source.py#L200) · [slime_plugins/rollout_buffer/buffer.py:260](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime_plugins/rollout_buffer/buffer.py#L260) · [slime_plugins/rollout_buffer/buffer.py:278](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime_plugins/rollout_buffer/buffer.py#L278) · [README_zh.md:112](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/README_zh.md#L112) · [slime/observability/rollout_metrics.py:32](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/observability/rollout_metrics.py#L32) · [历史 PR #86](https://github.com/THUDM/slime/pull/86)

## 源码调用位置

按文件展开可查调用者与行号。同一函数中的每个行号都链接到本页固定的提交。方法作为回调传入或交给执行器时单列。直接接入的框架收录数据平面 API 与框架适配入口，其他框架收录上文所述对应路径的交接调用。

<details>
<summary>slime/backends/megatron_utils/actor.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `MegatronTrainRayActor._get_rollout_data` | `process_rollout_data` [L226](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/backends/megatron_utils/actor.py#L226) |
| `MegatronTrainRayActor.train` | `self._get_rollout_data` [L408](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/backends/megatron_utils/actor.py#L408) |

</details>

<details>
<summary>slime/data/batch_builder.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `BatchBuilder.begin` | `controller.batch.remote` [L87](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/batch_builder.py#L87)<br>`controller.result.remote` [L106](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/batch_builder.py#L106)<br>`pack_rollout_payload` [L117](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/batch_builder.py#L117)<br>`controller.plan_batch.remote` [L118](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/batch_builder.py#L118) |
| `BatchBuilder.publish_converted` | `pack_rollout_payload` [L139](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/batch_builder.py#L139)<br>`self.controller.ready_batch.remote` [L141](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/batch_builder.py#L141) |
| `BatchBuilder.training_completed` | `self.controller.finish_batch.remote` [L148](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/batch_builder.py#L148) |
| `BatchBuilder.save` | `self.controller.training_state.remote` [L155](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/batch_builder.py#L155) |
| `BatchBuilder.load` | `self.controller.restore_training_state.remote` [L199](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/batch_builder.py#L199) |
| `BatchBuilder.split_by_dp` | `ray.put` [L525](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/batch_builder.py#L525), [L527](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/batch_builder.py#L527) |

</details>

<details>
<summary>slime/data/queue_data_source.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `QueueReader._heartbeat_loop` | `self.controller.heartbeat.remote` [L1037](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1037) |
| `QueueReader.get_samples` | `self.controller.take.remote` [L1069](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1069) |
| `QueueReader.add_samples` | `self.controller.release.remote` [L1132](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1132)<br>`self.controller.results.remote` [L1145](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1145)<br>`self.controller.return_groups.remote` [L1195](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1195) |
| `QueueReader.state_dict` | `self.controller.pending_snapshot.remote` [L1223](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1223)<br>`pack_rollout_payload` [L1225](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1225) |
| `QueueReader.load_state_dict` | `unpack_rollout_payload` [L1228](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1228)<br>`self.controller.restore_pending.remote` [L1234](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1234) |
| `QueueReader.get_buffer_length` | `self.controller.pending_count.remote` [L1249](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1249) |
| `QueueReader.update_metadata` | `self.controller.reader_metadata.remote` [L1254](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1254) |
| `QueueReader.get_metadata` | `self.controller.reader_metadata.remote` [L1257](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1257) |
| `QueueReader.close` | `self.controller.release.remote` [L1275](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1275) |
| `QueueDataSource.__init__` | `create_queue_controller` [L1292](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1292)<br>`controller.configuration.remote` [L1293](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1293)<br>`controller.identity.remote` [L1294](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1294) |
| `QueueDataSource.restore_manager` | `self.controller.recover_manager_readers.remote` [L1318](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1318) |
| `QueueDataSource.save` | `pack_rollout_payload` [L1359](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1359)<br>`self.controller.handoff_restored_source.remote` [L1378](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1378) |
| `QueueDataSource.load` | `self.controller.rewind.remote` [L1388](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1388), [L1410](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1410), [L1424](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1424) |
| `QueueDataSource.close` | `self.controller.close.remote` [L1439](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/queue_data_source.py#L1439) |

</details>

<details>
<summary>slime/data/transport.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `pack_rollout_group` | `pack_rollout_payload` [L241](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L241)<br>`controller.complete.remote` [L248](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L248) |
| `discard_rollout_group` | `controller.reject.remote` [L285](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L285)<br>`pack_rollout_payload` [L293](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L293)<br>`controller.record_dispositions.remote` [L294](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L294) |
| `load_rollout_samples.read_group` | `unpack_rollout_payload` [L302](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L302) |
| `load_rollout_samples` | `unpack_rollout_payload` [L318](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L318) |
| `accept_raw_rollout` | `controller.accepted.remote` [L411](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L411)<br>`unpack_rollout_payload` [L421](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L421), [L424](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L424)<br>`controller.result.remote` [L430](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L430)<br>`pack_rollout_group` [L431](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L431)<br>`controller.begin_collection.remote` [L432](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L432)<br>`controller.complete.remote` [L440](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L440) |
| `_storage_probe` | `pack_rollout_payload` [L447](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L447) |
| `check_rollout_storage` | `pack_rollout_payload` [L454](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/data/transport.py#L454) |

</details>

<details>
<summary>slime/ray/rollout.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `RolloutManager.__init__` | `create_queue_controller` [L101](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/rollout.py#L101) |
| `RolloutManager._generate` | `self.batch_builder.replay_converted` [L342](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/rollout.py#L342)<br>`self._get_rollout_data` [L355](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/rollout.py#L355)<br>`self.batch_builder.begin` [L380](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/rollout.py#L380)<br>`self.batch_builder.convert` [L385](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/rollout.py#L385)<br>`self.batch_builder.publish_converted` [L387](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/rollout.py#L387)<br>`self.batch_builder.split_by_dp` [L390](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/rollout.py#L390) |
| `RolloutManager.save` | `self.batch_builder.save` [L422](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/rollout.py#L422) |
| `RolloutManager.training_completed` | `self.batch_builder.training_completed` [L431](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/rollout.py#L431) |
| `RolloutManager.load` | `self.batch_builder.load` [L444](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/rollout.py#L444) |
| `RolloutManager._get_rollout_data` | `accept_raw_rollout` [L521](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/rollout.py#L521), [L548](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/rollout.py#L548) |

</details>

<details>
<summary>slime/ray/serving.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `ServingCluster.get_queue_controller` | `create_queue_controller` [L86](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/serving.py#L86) |

</details>

<details>
<summary>slime/ray/training_recovery.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `TrainingRecovery.reconcile_collection` | `controller.status.remote` [L326](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/training_recovery.py#L326)<br>`controller.result.remote` [L328](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/training_recovery.py#L328)<br>`controller.batch.remote` [L336](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/training_recovery.py#L336) |
| `TrainingRecovery.remember_converted` | `pack_rollout_payload` [L383](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/ray/training_recovery.py#L383) |

</details>

<details>
<summary>slime/rollout/base_types.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `finalize_rollout_groups` | `pack_rollout_payload` [L78](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/base_types.py#L78), [L82](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/base_types.py#L82), [L89](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/base_types.py#L89) |

</details>

<details>
<summary>slime/rollout/fully_async_distributed.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `RolloutScheduler._run` | `.next.remote` [L123](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L123) |
| `_GenerationActor._next` | `self.outputs.get` [L317](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L317)<br>`self.outputs.empty` [L323](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L323) |
| `_GenerationActor._produce.generate_slot` | `self.outputs.put` [L336](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L336) |
| `_GenerationActor._produce` | `self.data_source.get_samples_async` [L345](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L345) |
| `_GenerationActor._generate_group` | `self.data_source.get_samples_async` [L375](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L375)<br>`publish_rollout_async` [L412](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L412), [L417](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L417)<br>`self.data_source.materialize_samples〔方法引用〕` [L424](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L424) |
| `_GenerationActor._flush_rebuffers` | `self.data_source.add_samples〔方法引用〕` [L443](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L443) |
| `_GenerationActor.load_state_dict` | `unpack_rollout_payload` [L458](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L458) |
| `DistributedRollout._recover_worker_results` | `pack_rollout_payload` [L495](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L495)<br>`self.controller.recover_reader_results.remote` [L496](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L496) |
| `DistributedRollout.__init__` | `data_source.controller.recover_pending_rollout.remote` [L515](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_distributed.py#L515) |

</details>

<details>
<summary>slime/rollout/fully_async_rollout.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `_get_worker` | `DistributedRollout` [L68](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L68)<br>`AsyncRolloutWorker` [L70](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L70) |
| `AsyncRolloutWorker.load_state_dict` | `self.output_queue.put` [L138](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L138) |
| `AsyncRolloutWorker.get_completed_groups` | `self.output_queue.get_nowait` [L158](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L158) |
| `AsyncRolloutWorker.queue_size` | `self.output_queue.qsize` [L164](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L164) |
| `AsyncRolloutWorker._loop` | `self.output_queue.qsize` [L204](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L204)<br>`self.data_buffer.get_samples` [L208](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L208) |
| `AsyncRolloutWorker._make_done_cb._cb` | `self.data_buffer.add_samples` [L269](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L269)<br>`self.output_queue.put` [L273](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L273) |
| `_generate_rollout_async` | `worker.get_completed_groups` [L312](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L312)<br>`publish_rollout_async` [L318](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/fully_async_rollout.py#L318) |

</details>

<details>
<summary>slime/rollout/sft_rollout.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `generate_rollout` | `data_buffer.get_samples` [L41](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/sft_rollout.py#L41) |

</details>

<details>
<summary>slime/rollout/sglang_rollout.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `generate_rollout_async` | `reader.get_samples_async` [L533](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/sglang_rollout.py#L533)<br>`publish_rollout_async` [L578](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/sglang_rollout.py#L578), [L602](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/sglang_rollout.py#L602), [L605](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/sglang_rollout.py#L605) |
| `generate_rollout` | `data_source.get_samples〔方法引用〕` [L789](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/sglang_rollout.py#L789)<br>`data_source.add_samples` [L791](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/rollout/sglang_rollout.py#L791) |

</details>

<details>
<summary>slime/utils/data.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `process_rollout_data` | `ray.get` [L307](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/utils/data.py#L307), [L309](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/utils/data.py#L309)<br>`unpack_rollout_payload` [L318](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/utils/data.py#L318) |

</details>

<details>
<summary>slime_plugins/rollout_buffer/buffer.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `RolloutBuffer.write` | `self.buffer.append` [L240](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime_plugins/rollout_buffer/buffer.py#L240) |
| `RolloutBuffer.read` | `self.buffer.get` [L251](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime_plugins/rollout_buffer/buffer.py#L251) |
| `write_to_buffer` | `buffer.write` [L263](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime_plugins/rollout_buffer/buffer.py#L263) |
| `get_rollout_data` | `buffer.read` [L279](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime_plugins/rollout_buffer/buffer.py#L279) |

</details>

<details>
<summary>slime_plugins/rollout_buffer/rollout_buffer_example.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `get_rollout_data` | `session.post` [L142](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime_plugins/rollout_buffer/rollout_buffer_example.py#L142) |
| `generate_rollout_async` | `data_buffer.get_buffer_length` [L220](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime_plugins/rollout_buffer/rollout_buffer_example.py#L220), [L223](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime_plugins/rollout_buffer/rollout_buffer_example.py#L223), [L229](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime_plugins/rollout_buffer/rollout_buffer_example.py#L229)<br>`data_buffer.get_samples` [L225](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime_plugins/rollout_buffer/rollout_buffer_example.py#L225), [L300](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime_plugins/rollout_buffer/rollout_buffer_example.py#L300)<br>`data_buffer.add_samples` [L299](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime_plugins/rollout_buffer/rollout_buffer_example.py#L299) |

</details>
