# ROLL · DataProto 通过 TransferQueue 存放和读取远端列

[专题导航](../README.md) · [机制正文](../transfer-queue-mechanism.md) · 源码版本 `v0.4.0` · [581046abce14](https://github.com/alibaba/ROLL/tree/581046abce143e643221f8e292895c46a3b20112)（2026-09-29） · 本地源码根目录 `/home/fredkeira/projects/ROLL`

旧扩散矩阵在 ROLL 列留空。当前源码在配置、初始化、生产者和消费者上均有直接证据。通用 requirements 指定 TransferQueue 0.1.6；默认 `transfer_backend.backend_name` 是 `TransferQueue`，设为 null 才走 dummy 分支。[requirements_common.txt:24](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/requirements_common.txt#L24) · [roll/configs/base_config.py:96](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/configs/base_config.py#L96) · [roll/distributed/scheduler/transfer_backend.py:67](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L67)

1. **启动。** `BasePipeline` 调 `init_transfer_backend`，根据配置启动 TQ 服务；子进程第一次读写时初始化客户端。[roll/pipeline/base_pipeline.py:63](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/base_pipeline.py#L63) · [roll/distributed/scheduler/transfer_backend.py:41](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L41) · [roll/distributed/scheduler/transfer_backend.py:195](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L195)
2. **生产。** 两个 rollout scheduler 都会经 executor 调 `DataProto.to_remote`；worker 的分发装饰器也可把计算结果写回原行。`to_remote` 确定 row IDs、分区和待存字段，通过 `transfer_backend.put → TransferQueueClient.put → tq.kv_batch_put` 保存。返回的 `RowRemoteBatch` 有行 ID、字段清单和本地 cache。[roll/distributed/scheduler/generate_scheduler.py:747](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/generate_scheduler.py#L747) · [roll/distributed/scheduler/rollout_scheduler.py:709](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/rollout_scheduler.py#L709) · [roll/distributed/scheduler/decorator.py:348](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/decorator.py#L348) · [roll/distributed/scheduler/protocol.py:1273](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/protocol.py#L1273) · [roll/distributed/scheduler/transfer_backend.py:214](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L214)
3. **消费。** `RowRemoteBatch.materialize` 针对本地缺的字段，通过 `transfer_backend.get` 调 `tq.kv_batch_get(keys, select_fields, partition_id)`。因此同一份 batch 的不同消费者可请求不同列。[roll/distributed/scheduler/remote_protocol.py:386](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/remote_protocol.py#L386) · [roll/distributed/scheduler/transfer_backend.py:228](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L228)
4. **释放。** Agentic、RLVR 和 diffusion pipeline 有各自的 `DataProto.drop` 调用；row 视图最终走 `TransferQueueClient.delete → tq.kv_clear`。正常读取不触发这里的删除。[roll/pipeline/agentic/agentic_pipeline.py:303](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/agentic_pipeline.py#L303) · [roll/pipeline/rlvr/rlvr_pipeline.py:614](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/rlvr/rlvr_pipeline.py#L614) · [roll/distributed/scheduler/remote_protocol.py:403](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/remote_protocol.py#L403) · [roll/distributed/scheduler/transfer_backend.py:231](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L231)

这个接口解决的是大字段如何跨 worker 交付，不能据此推断它有按策略版本挑选 rollout 的 replay 策略。当前调用点中，批次选择和远端列读写位于不同的函数。

## 源码调用位置

按文件展开可查调用者与行号。同一函数中的每个行号都链接到本页固定的提交。方法作为回调传入或交给执行器时单列。直接接入的框架收录数据平面 API 与框架适配入口，其他框架收录上文所述对应路径的交接调用。

<details>
<summary>roll/distributed/scheduler/decorator.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `register.decorator.inner` | `DataProto.to_remote` [L348](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/decorator.py#L348) |

</details>

<details>
<summary>roll/distributed/scheduler/generate_scheduler.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `DynamicSamplingScheduler._get_batch_impl` | `DataProto.to_remote〔方法引用〕` [L747](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/generate_scheduler.py#L747) |

</details>

<details>
<summary>roll/distributed/scheduler/protocol.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `DataProto.rename` | `self._remote_batch.materialize` [L864](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/protocol.py#L864) |
| `DataProto.make_iterator` | `self._remote_batch.materialize` [L935](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/protocol.py#L935) |
| `DataProto.group_by` | `self._remote_batch.materialize` [L1111](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/protocol.py#L1111) |
| `DataProto.to_remote` | `transfer_backend.put` [L1273](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/protocol.py#L1273) |
| `DataProto.prefetch` | `self._remote_batch.materialize` [L1297](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/protocol.py#L1297) |
| `DataProto.drop` | `data._remote_batch.drop` [L1307](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/protocol.py#L1307) |

</details>

<details>
<summary>roll/distributed/scheduler/remote_protocol.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `BatchProxy.items` | `self._remote_batch.materialize` [L245](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/remote_protocol.py#L245) |
| `RowRemoteBatch.materialize` | `transfer_backend.get` [L386](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/remote_protocol.py#L386) |
| `RowRemoteBatch.drop` | `transfer_backend.delete` [L403](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/remote_protocol.py#L403) |
| `ColumnRemoteBatch.materialize` | `transfer_backend.get` [L755](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/remote_protocol.py#L755) |
| `ColumnRemoteBatch.drop` | `transfer_backend.delete` [L778](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/remote_protocol.py#L778) |

</details>

<details>
<summary>roll/distributed/scheduler/rollout_scheduler.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `RolloutScheduler._get_batch_impl` | `DataProto.to_remote〔方法引用〕` [L709](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/rollout_scheduler.py#L709) |

</details>

<details>
<summary>roll/distributed/scheduler/transfer_backend.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `init_transfer_backend` | `init_transfer_queue_server` [L41](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L41) |
| `init_client` | `TransferQueueClient` [L70](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L70) |
| `put` | `_client.put` [L78](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L78) |
| `get` | `_client.get` [L82](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L82) |
| `delete` | `_client.delete` [L86](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L86) |
| `init_transfer_queue_server` | `tq.init` [L201](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L201) |
| `TransferQueueClient.__init__` | `tq.init` [L206](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L206) |
| `TransferQueueClient.put` | `tq.kv_batch_put` [L214](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L214) |
| `TransferQueueClient.get` | `tq.kv_batch_get` [L228](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L228) |
| `TransferQueueClient.delete` | `tq.kv_clear` [L231](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/scheduler/transfer_backend.py#L231) |

</details>

<details>
<summary>roll/pipeline/agentic/agentic_pipeline.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `AgenticPipeline.run` | `DataProto.drop` [L303](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/agentic_pipeline.py#L303) |
| `AgenticPipeline.val` | `DataProto.drop` [L648](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/agentic_pipeline.py#L648) |

</details>

<details>
<summary>roll/pipeline/agentic/agentic_rollout_pipeline.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `AgenticRolloutPipeline.run` | `DataProto.drop` [L139](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/agentic_rollout_pipeline.py#L139) |

</details>

<details>
<summary>roll/pipeline/base_pipeline.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `BasePipeline.__init__` | `init_transfer_backend` [L63](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/base_pipeline.py#L63) |

</details>

<details>
<summary>roll/pipeline/diffusion/diffusion_pipeline.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `DiffusionPipeline.val` | `DataProto.drop` [L317](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/diffusion/diffusion_pipeline.py#L317) |
| `DiffusionPipeline.run` | `DataProto.drop` [L420](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/diffusion/diffusion_pipeline.py#L420) |

</details>

<details>
<summary>roll/pipeline/diffusion/diffusion_rollout_pipeline.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `DiffusionRolloutPipeline.run` | `DataProto.drop` [L350](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/diffusion/diffusion_rollout_pipeline.py#L350) |

</details>

<details>
<summary>roll/pipeline/rlvr/rlvr_pipeline.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `RLVRPipeline.run` | `DataProto.drop` [L614](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/rlvr/rlvr_pipeline.py#L614) |
| `RLVRPipeline.val` | `DataProto.drop` [L951](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/rlvr/rlvr_pipeline.py#L951) |

</details>

<details>
<summary>roll/pipeline/rlvr/rlvr_vlm_pipeline.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `RLVRVLMPipeline.run` | `DataProto.drop` [L530](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/rlvr/rlvr_vlm_pipeline.py#L530) |
| `RLVRVLMPipeline.val` | `DataProto.drop` [L789](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/rlvr/rlvr_vlm_pipeline.py#L789) |

</details>

<details>
<summary>roll/pipeline/rlvr/rlvr_vlm_rollout_pipeline.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `RLVRVLMPipeline.run` | `DataProto.drop` [L454](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/rlvr/rlvr_vlm_rollout_pipeline.py#L454) |

</details>
