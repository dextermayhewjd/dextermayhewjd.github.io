# Miles · 已完成的 group 在哪里等待，训练 rank 从哪里取数据

[专题导航](../README.md) · [机制正文](../transfer-queue-mechanism.md) · 源码版本 `v0.2.0` · [8e419cc739fb](https://github.com/radixark/miles/tree/8e419cc739fb09b5f21085aeacc7f6fd951084e1)（2026-11-11） · 本地源码根目录 `/home/fredkeira/projects/miles`

本版本没有找到外部 `transfer_queue` 包的生产调用。要找 Miles 的对应实现，沿 **FullyAsyncRolloutFn → DataBuffer → RolloutExecutor → ObjectStore → 训练 rank** 读。前半段选择哪一组可以训练，后半段把训练数据送到对应进程。

## 第一次交接：完成的 group 进入异步缓冲区

| 问题 | 源码中的答案 |
| --- | --- |
| 谁创建 | 类式 rollout 的 `--fully-async` 选 `FullyAsyncRolloutFn`。单策略默认 `DefaultDataBuffer`；多策略默认 `DefaultMultiDataBuffer`，按 trainer model ID 分流；配置可替换缓冲类。[miles/utils/arguments.py:79](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/arguments.py#L79) · [miles/rollout/fully_async_rollout.py:95](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L95) · [miles/rollout/fully_async_data_buffer.py:399](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L399) |
| 谁写、写什么 | `_generate_group` 返回带原始 prompt group 和生成 group 的 `DataBufferInput`。`_worker_loop` 收集完成任务，调用 `await self._output.put(entry)`。默认实现先做过滤，再把通过的 entry 放入列表。[miles/rollout/fully_async_rollout.py:166](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L166) · [miles/rollout/fully_async_rollout.py:192](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L192) · [miles/rollout/fully_async_data_buffer.py:201](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L201) |
| 谁取、何时取 | 每次训练 rollout 经 `_drain` 调 `_output.get(num_groups=rollout_batch_size, current_version=..., trainer_model_id=...)`。默认缓冲等待可用数据，取出候选并按消费时的版本检查 staleness，组合成本轮输出。[miles/rollout/fully_async_rollout.py:232](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L232) · [miles/rollout/fully_async_data_buffer.py:233](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L233) |
| 消费慢会怎样 | 容量按 `int(async_data_buffer_capacity_factor × rollout_batch_size)` 以 group 计数。默认实现满时，生产协程在 `asyncio.Condition` 上等待；消费方从列表删除取出的条目并通知等待者。这是一个可具体定位的写入端反压点。[miles/rollout/fully_async_data_buffer.py:165](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L165) · [miles/rollout/fully_async_data_buffer.py:199](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L199) · [miles/rollout/fully_async_data_buffer.py:261](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L261) |
| 未使用的组去哪 | `drop` 和 `retry` 决定特定未使用情形的处理。retry 把 prompt group 放入 `_retry_buffer`，提交时优先取出重新生成；缺 reward 或未通过自定义过滤等分支需分别看。checkpoint 另有状态保存与恢复。[miles/rollout/fully_async_rollout.py:83](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L83) · [miles/rollout/fully_async_rollout.py:158](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L158) · [miles/rollout/fully_async_rollout.py:281](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L281) · [miles/rollout/fully_async_data_buffer.py:306](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L306) |

## 第二次交接：训练数据跨进程

1. `RolloutExecutor.get` 把 Sample 转成训练字典。延迟 DP 切分时把整批 `put` 一次；提前切分时每份 shard 单独 `put`，返回 `RolloutDataPack.data_ref`。改这个选项会改变生产和消费两端读取的单位。[miles/ray/rollout/rollout_executor.py:242](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/ray/rollout/rollout_executor.py#L242) · [miles/ray/rollout/rollout_executor.py:251](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/ray/rollout/rollout_executor.py#L251) · [miles/ray/rollout/rollout_executor.py:257](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/ray/rollout/rollout_executor.py#L257)
2. `--object-store-backend` 默认是 Ray，可选 Mooncake。对应调用分别是 `ray.put/get` 和 bundle transfer 的 `put/get`。调度已经由前面的 DataBuffer 完成，对象存储在这里处理 payload。[miles/utils/args/configs/rollout.py:103](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/args/configs/rollout.py#L103) · [miles/utils/object_store.py:95](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/object_store.py#L95) · [miles/utils/object_store.py:150](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/object_store.py#L150) · [miles/utils/object_store.py:197](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/object_store.py#L197)
3. Megatron、LoRA 和 torch-native 的 actor 通过 `get_rollout_data → process_rollout_data` 读数据。延迟切分读整批再取当前 rank；另一条分支直接读该 rank 的引用。训练循环完成后调 `remove_rollout_data_refs`，逐个移除。[miles/backends/megatron_utils/actor.py:677](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/megatron_utils/actor.py#L677) · [miles/backends/megatron_utils/lora/actor.py:29](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/megatron_utils/lora/actor.py#L29) · [miles/backends/training_utils/torch_native/actor.py:169](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/training_utils/torch_native/actor.py#L169) · [miles/utils/data.py:335](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/data.py#L335) · [miles/utils/data.py:384](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/data.py#L384) · [train_async.py:124](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/train_async.py#L124)

**历史与旁支。** 旧矩阵锚点 #3476 整理 Miles 参数类别。legacy rollout 有可归还中断样本的 `LegacyRolloutDataSourceWithBuffer`；dashboard 采集的 `sglang_num_decode_transfer_queue_reqs` 描述推理服务内部队列。这两处的调用与上述全异步训练样本路径各有用途。[miles/rollout/data_source.py:181](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/data_source.py#L181) · [miles/rollout/sglang_rollout.py:766](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/sglang_rollout.py#L766) · [miles/dashboard/sglang_scraper.py:52](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/dashboard/sglang_scraper.py#L52) · [历史 PR #3476](https://github.com/radixark/miles/pull/3476)

## 源码调用位置

按文件展开可查调用者与行号。同一函数中的每个行号都链接到本页固定的提交。方法作为回调传入或交给执行器时单列。直接接入的框架收录数据平面 API 与框架适配入口，其他框架收录上文所述对应路径的交接调用。

<details>
<summary>miles/backends/megatron_utils/actor.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `MegatronTrainRayActor.train` | `get_rollout_data` [L677](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/megatron_utils/actor.py#L677) |
| `MegatronTrainRayActor._train_critic` | `object_store.get_instance` [L743](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/megatron_utils/actor.py#L743)<br>`object_store.get_instance().put` [L743](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/megatron_utils/actor.py#L743) |
| `MegatronTrainRayActor._train_actor` | `object_store.get_instance` [L844](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/megatron_utils/actor.py#L844)<br>`object_store.get_instance().get` [L844](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/megatron_utils/actor.py#L844) |

</details>

<details>
<summary>miles/backends/megatron_utils/lora/actor.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `MultiLoRATrainRayActor.forward_backward` | `get_rollout_data` [L29](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/megatron_utils/lora/actor.py#L29) |
| `MultiLoRATrainRayActor.forward_only` | `get_rollout_data` [L52](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/megatron_utils/lora/actor.py#L52) |

</details>

<details>
<summary>miles/backends/training_utils/data/rollout.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `get_rollout_data` | `process_rollout_data` [L60](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/training_utils/data/rollout.py#L60) |

</details>

<details>
<summary>miles/backends/training_utils/torch_native/actor.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `TorchNativeTrainRayActor.train` | `get_rollout_data` [L169](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/training_utils/torch_native/actor.py#L169) |

</details>

<details>
<summary>miles/ray/rollout/rollout_executor.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `RolloutExecutor.init` | `object_store.init_instance` [L119](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/ray/rollout/rollout_executor.py#L119) |
| `RolloutExecutor.get` | `object_store.get_instance` [L251](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/ray/rollout/rollout_executor.py#L251), [L256](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/ray/rollout/rollout_executor.py#L256)<br>`object_store.get_instance().put` [L251](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/ray/rollout/rollout_executor.py#L251)<br>`store.put` [L257](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/ray/rollout/rollout_executor.py#L257) |

</details>

<details>
<summary>miles/ray/train/group.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `TrainerController.train._fn` | `remove_train_output_refs` [L227](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/ray/train/group.py#L227) |
| `TrainerController.init` | `object_store.init_instance` [L348](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/ray/train/group.py#L348) |

</details>

<details>
<summary>miles/ray/train_actor.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `TrainRayActor.__init__` | `object_store.init_instance` [L139](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/ray/train_actor.py#L139) |

</details>

<details>
<summary>miles/rollout/data_source.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `LegacyRolloutDataSourceWithBuffer.add_samples` | `self.buffer.append` [L224](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/data_source.py#L224) |

</details>

<details>
<summary>miles/rollout/fully_async_data_buffer.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `DefaultDataBuffer.put` | `self._cond.wait` [L200](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L200)<br>`self._buffer.append` [L201](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L201)<br>`self._cond.notify_all` [L202](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L202) |
| `DefaultDataBuffer._take` | `self._cond.wait` [L255](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L255)<br>`self._cond.notify_all` [L261](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L261) |
| `DefaultDataBuffer._drop_stale` | `self._cond.notify_all` [L284](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L284) |
| `DefaultDataBuffer.load_state_dict` | `self._buffer.append` [L316](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L316) |
| `DefaultMultiDataBuffer.put` | `self._inner_of().put` [L399](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L399) |
| `DefaultMultiDataBuffer.get` | `self._inner_of().get` [L402](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L402) |
| `DefaultMultiDataBuffer.get_metrics` | `self._inner_of().get_metrics` [L405](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_data_buffer.py#L405) |

</details>

<details>
<summary>miles/rollout/fully_async_rollout.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `FullyAsyncRolloutFn.__init__` | `buffer_cls` [L100](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L100) |
| `FullyAsyncRolloutFn._submit_one_group` | `self._retry_buffer.popleft` [L158](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L158)<br>`self.data_source.get_samples` [L158](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L158) |
| `FullyAsyncRolloutFn._worker_loop` | `self._output.admits` [L181](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L181)<br>`self._output.put` [L192](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L192) |
| `FullyAsyncRolloutFn._drain` | `self._output.get` [L232](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L232)<br>`self._output.get_metrics` [L276](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L276) |
| `FullyAsyncRolloutFn._recycle` | `self._retry_buffer.append` [L281](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L281) |
| `FullyAsyncRolloutFn.save` | `self._output.state_dict` [L292](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L292) |
| `FullyAsyncRolloutFn.load` | `self._output.load_state_dict` [L301](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L301) |
| `FullyAsyncRolloutFn.drop_saved_in_flight` | `self._output.drop_saved_state` [L310](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/fully_async_rollout.py#L310) |

</details>

<details>
<summary>miles/rollout/inference_rollout/inference_rollout_common.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `InferenceRolloutFn._call_train` | `self.data_source.get_samples〔方法引用〕` [L252](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/inference_rollout/inference_rollout_common.py#L252)<br>`self.data_source.add_samples` [L256](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/inference_rollout/inference_rollout_common.py#L256) |

</details>

<details>
<summary>miles/rollout/sft_rollout.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `generate_rollout` | `data_buffer.get_samples` [L44](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/sft_rollout.py#L44) |

</details>

<details>
<summary>miles/rollout/sglang_rollout.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `generate_rollout` | `data_source.get_samples〔方法引用〕` [L764](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/sglang_rollout.py#L764)<br>`data_source.add_samples` [L766](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/rollout/sglang_rollout.py#L766) |

</details>

<details>
<summary>miles/tinker/runtime.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `MilesBackend._call_trainer` | `object_store.get_instance` [L219](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/tinker/runtime.py#L219)<br>`store.put` [L220](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/tinker/runtime.py#L220)<br>`store.remove` [L226](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/tinker/runtime.py#L226) |

</details>

<details>
<summary>miles/utils/data.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `process_rollout_data` | `object_store.get_instance` [L332](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/data.py#L332)<br>`store.get` [L335](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/data.py#L335), [L351](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/data.py#L351) |
| `remove_rollout_data_refs` | `object_store.get_instance` [L385](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/data.py#L385)<br>`store.remove` [L387](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/data.py#L387) |
| `remove_train_output_refs` | `object_store.get_instance` [L391](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/data.py#L391)<br>`store.remove` [L394](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/data.py#L394) |

</details>

<details>
<summary>miles/utils/object_store.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `RayObjectStore.put` | `ray.put` [L151](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/object_store.py#L151) |
| `RayObjectStore.get` | `ray.get` [L154](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/object_store.py#L154) |
| `MooncakeObjectStore.put` | `_retry_transfer` [L198](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/object_store.py#L198)<br>`self._transfer.put` [L199](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/object_store.py#L199) |
| `MooncakeObjectStore.get` | `_retry_transfer` [L213](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/object_store.py#L213)<br>`self._transfer.get` [L213](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/object_store.py#L213) |
| `MooncakeObjectStore.remove` | `self._transfer.cleanup_dataproto` [L217](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/object_store.py#L217) |

</details>

<details>
<summary>miles/utils/orchestration_utils.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `init_orchestration_script` | `object_store.init_instance` [L81](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/utils/orchestration_utils.py#L81) |

</details>

<details>
<summary>train.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `train` | `remove_train_output_refs` [L136](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/train.py#L136)<br>`remove_rollout_data_refs` [L139](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/train.py#L139) |

</details>

<details>
<summary>train_async.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `train` | `remove_train_output_refs` [L121](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/train_async.py#L121)<br>`remove_rollout_data_refs` [L124](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/train_async.py#L124) |

</details>

<details>
<summary>train_multi_policy.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `_run_policy` | `remove_rollout_data_refs` [L151](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/train_multi_policy.py#L151) |

</details>
