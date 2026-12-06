# Relax · 多个组件通过 TransferQueue 共同完成一批样本

[专题导航](../README.md) · [机制正文](../transfer-queue-mechanism.md) · 源码版本 `v0.2.0` · [7ab2134bee3a](https://github.com/redai-studio/Relax/tree/7ab2134bee3a77158c29de82017bd2cd11dd75ac)（2026-11-25） · 本地源码根目录 `/home/fredkeira/projects/Relax`

Relax 的 Agent rollout 把已评分的完整 group 转成训练字段，写进物理分区 `train_{partition_id}`。随后 advantage 和训练组件分别读取所需字段。这里的 TQ 客户端是外部 `transfer_queue`；CUDA 镜像固定的是 redai-studio 的 fork。[docker/Dockerfile:189](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/docker/Dockerfile#L189) · [relax/agentic/pipeline/transfer.py:52](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/agentic/pipeline/transfer.py#L52)

| 阶段 | 谁调用什么 |
| --- | --- |
| 初始化和连接 | Controller 选择存储后端。默认 RDMA off 路径直接 `tq.init`；另一分支经 owner 初始化并按配置处理 fallback。组件用 `attach_tq_client` 接入，取得进程本地 TQ client。[relax/core/controller.py:438](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/core/controller.py#L438) · [relax/core/controller.py:458](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/core/controller.py#L458) · [relax/utils/tq/lifecycle.py:327](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/tq/lifecycle.py#L327) |
| 写轨迹 | Agent 的 `_transfer_and_record` 调 `_transfer_batch_to_data_system`，后者按组整理、转换后执行 `async_put(data, partition_id, custom_meta, is_last)`。通用 rollout 发布函数也写 `train_{rollout_id}`。物理分区与负责本次写入的 driver step 可以不同。[relax/agentic/rollout.py:592](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/agentic/rollout.py#L592) · [relax/agentic/pipeline/transfer.py:52](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/agentic/pipeline/transfer.py#L52) · [relax/utils/utils.py:696](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/utils.py#L696) |
| 计算并写回 | Advantage 组件按任务和分区获取 meta，用 `async_get_data` 拉取样本，在同一 meta 上用 `async_put` 补写优势与回报。训练读取路径有按字段取 meta/data 与 streaming loader 两种入口。[relax/components/advantages.py:92](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/advantages.py#L92) · [relax/components/advantages.py:114](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/advantages.py#L114) · [relax/utils/data/stream_dataloader.py:715](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/data/stream_dataloader.py#L715) · [relax/utils/data/stream_dataloader.py:246](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/data/stream_dataloader.py#L246) |
| 完成、清理与旁支 | 消费者会检查生产或消费状态；清分区有独立调用。SFT 有自己的 producer，Megatron actor 也在 meta 上补列。下方索引分开列出 RL、SFT、流式读取、清理及客户端 attach。[relax/components/rollout.py:651](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/rollout.py#L651) · [relax/components/critic.py:125](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/critic.py#L125) · [relax/components/sft.py:526](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/sft.py#L526) · [relax/backends/megatron/actor.py:3974](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L3974) |

Agent 路径在 TQ 写入返回后记录完成边界。排查「训练为什么还拿不到这一组」时，可分别查看 group 是否评分完成、分区写入是否返回，以及消费方等待的字段是否已经生产。[relax/agentic/rollout.py:567](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/agentic/rollout.py#L567) · [relax/components/advantages.py:92](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/advantages.py#L92) · [历史 PR #286](https://github.com/redai-studio/Relax/pull/286)

## 源码调用位置

按文件展开可查调用者与行号。同一函数中的每个行号都链接到本页固定的提交。方法作为回调传入或交给执行器时单列。直接接入的框架收录数据平面 API 与框架适配入口，其他框架收录上文所述对应路径的交接调用。

<details>
<summary>relax/agentic/pipeline/transfer.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `_transfer_batch_to_data_system` | `data_system_client.async_put` [L52](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/agentic/pipeline/transfer.py#L52) |

</details>

<details>
<summary>relax/agentic/rollout.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `AgenticResidentPipeline.run_step` | `self._data_system_client.async_clear_partition` [L372](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/agentic/rollout.py#L372) |
| `AgenticResidentPipeline._submit_tq_batch` | `self._transfer_and_record` [L552](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/agentic/rollout.py#L552) |
| `AgenticResidentPipeline._transfer_and_record` | `_transfer_batch_to_data_system` [L592](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/agentic/rollout.py#L592) |

</details>

<details>
<summary>relax/backends/fsdp/actor.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `FSDPTrainRayActor.__del__` | `detach_tq_client` [L2431](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/fsdp/actor.py#L2431) |
| `FSDPTrainRayActor._tq_client` | `tq.get_client` [L2450](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/fsdp/actor.py#L2450)<br>`attach_tq_client` [L2452](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/fsdp/actor.py#L2452) |
| `FSDPTrainRayActor._read_train_partition` | `client.get_meta` [L2559](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/fsdp/actor.py#L2559)<br>`client.get_data` [L2573](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/fsdp/actor.py#L2573) |

</details>

<details>
<summary>relax/backends/megatron/actor.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `MegatronTrainRayActor.__del__` | `detach_tq_client` [L396](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L396) |
| `MegatronTrainRayActor._init` | `attach_tq_client` [L437](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L437) |
| `MegatronTrainRayActor._run_step_evaluation` | `self.data_system_client.async_clear_partition` [L1389](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L1389) |
| `MegatronTrainRayActor.train` | `self._get_data_from_transfer_queue` [L1563](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L1563) |
| `MegatronTrainRayActor._fetch_sft_prepack_rollout_once` | `get_data_from_transfer_queue` [L1797](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L1797), [L1828](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L1828)<br>`self.data_system_client.async_get_partition_list` [L1820](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L1820) |
| `MegatronTrainRayActor.compute_ref_log_prob` | `self._get_data_from_transfer_queue` [L2375](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L2375)<br>`self._put_data_to_transfer_queue` [L2392](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L2392) |
| `MegatronTrainRayActor.compute_actor_log_prob` | `self._get_data_from_transfer_queue` [L2425](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L2425)<br>`self._put_data_to_transfer_queue` [L2443](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L2443) |
| `MegatronTrainRayActor._streaming_fwd_putback` | `self._put_data_to_transfer_queue` [L2592](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L2592) |
| `MegatronTrainRayActor.train_hybrid` | `self._get_data_from_transfer_queue` [L2677](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L2677) |
| `MegatronTrainRayActor.all_consumed` | `self.data_system_client.async_check_stream_drained` [L3453](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L3453)<br>`self.data_system_client.async_check_consumption_status` [L3455](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L3455) |
| `MegatronTrainRayActor.all_consumed_streaming` | `self.data_system_client.async_check_window_drained` [L3495](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L3495)<br>`self.data_system_client.async_check_stream_drained` [L3500](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L3500) |
| `MegatronTrainRayActor._drain_dynamic_batch_rollout` | `get_data_from_transfer_queue` [L3614](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L3614) |
| `MegatronTrainRayActor._get_data_from_transfer_queue` | `get_data_from_transfer_queue` [L3848](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L3848) |
| `MegatronTrainRayActor._get_data_from_transfer_queue.retry_fetch` | `get_data_from_transfer_queue` [L3866](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L3866) |
| `MegatronTrainRayActor._put_data_to_transfer_queue` | `self.data_system_client.async_put` [L3974](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L3974) |
| `MegatronTrainRayActor._put_critic_values_to_transfer_queue` | `self._put_data_to_transfer_queue` [L3996](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/backends/megatron/actor.py#L3996) |

</details>

<details>
<summary>relax/components/actor.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `Actor.__init__` | `attach_tq_client` [L78](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/actor.py#L78) |
| `Actor._reset_consumption` | `self.data_system_client.reset_consumption` [L169](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/actor.py#L169) |
| `Actor._background_run` | `self.data_system_client.async_clear_partition` [L204](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/actor.py#L204) |
| `Actor._wait_for_rollout_data` | `self.data_system_client.async_get_partition_list` [L243](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/actor.py#L243) |
| `Actor.train` | `self.data_system_client.async_get_partition_list` [L344](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/actor.py#L344)<br>`self.data_system_client.async_clear_partition` [L355](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/actor.py#L355) |

</details>

<details>
<summary>relax/components/actor_fwd.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `ActorFwd.__init__` | `attach_tq_client` [L36](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/actor_fwd.py#L36) |
| `ActorFwd._reset_consumption` | `self.data_system_client.reset_consumption` [L48](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/actor_fwd.py#L48) |

</details>

<details>
<summary>relax/components/advantages.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `Advantages.__init__` | `attach_tq_client` [L36](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/advantages.py#L36) |
| `Advantages._run_blocking` | `self.data_system_client.reset_consumption` [L53](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/advantages.py#L53)<br>`self.data_system_client.async_check_stream_drained〔方法引用〕` [L70](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/advantages.py#L70)<br>`self.data_system_client.async_check_consumption_status〔方法引用〕` [L72](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/advantages.py#L72)<br>`self.data_system_client.async_get_meta` [L92](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/advantages.py#L92)<br>`self.data_system_client.async_get_data` [L102](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/advantages.py#L102)<br>`self.data_system_client.async_check_stream_drained` [L110](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/advantages.py#L110)<br>`self.data_system_client.async_put` [L114](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/advantages.py#L114) |

</details>

<details>
<summary>relax/components/base.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `Base.__del__` | `detach_tq_client` [L103](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/base.py#L103) |

</details>

<details>
<summary>relax/components/critic.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `Critic.__init__` | `attach_tq_client` [L43](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/critic.py#L43) |
| `Critic._wait_for_rollout_data` | `self.data_system_client.async_get_partition_list` [L98](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/critic.py#L98) |
| `Critic.train` | `self.data_system_client.async_clear_partition` [L125](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/critic.py#L125) |

</details>

<details>
<summary>relax/components/image_sft.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `ImageSFT.__init__` | `attach_tq_client` [L26](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/image_sft.py#L26) |
| `ImageSFT._wait_for_capacity` | `self.client.async_get_partition_list` [L40](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/image_sft.py#L40) |
| `ImageSFT._produce` | `self.client.async_put` [L55](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/image_sft.py#L55) |

</details>

<details>
<summary>relax/components/rollout.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `Rollout.__init__` | `attach_tq_client` [L340](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/rollout.py#L340) |
| `Rollout._async_run` | `self.data_system_client.async_get_partition_list` [L476](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/rollout.py#L476) |
| `Rollout._async_check_production_for_update_weight` | `self.data_system_client.async_check_production_completed` [L651](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/rollout.py#L651), [L653](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/rollout.py#L653)<br>`self.data_system_client.async_check_production_status` [L654](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/rollout.py#L654), [L656](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/rollout.py#L656) |
| `Rollout._async_check_partition_production_complete` | `self.data_system_client.async_check_production_completed` [L660](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/rollout.py#L660)<br>`self.data_system_client.async_check_production_status` [L661](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/rollout.py#L661) |

</details>

<details>
<summary>relax/components/sft.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `_SFTBatchProducerActor.initialize` | `attach_tq_client` [L390](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/sft.py#L390) |
| `_SFTBatchProducerActor.produce_partition` | `self.data_system_client.async_put` [L526](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/sft.py#L526) |
| `_SFTBatchProducerActor._release_tq_client` | `detach_tq_client` [L549](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/sft.py#L549) |
| `SFT.__init__` | `attach_tq_client` [L588](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/sft.py#L588) |
| `SFT._wait_for_partition_drained` | `self.data_system_client.async_get_partition_list` [L930](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/sft.py#L930) |
| `SFT._wait_for_buffer_capacity` | `self.data_system_client.async_get_partition_list` [L971](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/sft.py#L971) |
| `SFT._produce_one_step` | `self.data_system_client.async_put` [L1088](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/sft.py#L1088) |
| `SFT._maybe_produce_eval` | `self.data_system_client.async_put` [L1243](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/sft.py#L1243)<br>`self.data_system_client.async_clear_partition` [L1259](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/components/sft.py#L1259) |

</details>

<details>
<summary>relax/core/controller.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `Controller._initialize_data_system` | `SeqlenBalancedSampler` [L400](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/core/controller.py#L400)<br>`tq.init` [L438](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/core/controller.py#L438)<br>`initialize_tq_with_fallback` [L458](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/core/controller.py#L458) |
| `Controller._confirm_mooncake_attach._close_owned_attempt` | `close_tq_owner` [L498](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/core/controller.py#L498) |
| `Controller._confirm_mooncake_attach` | `initialize_tq_with_fallback` [L536](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/core/controller.py#L536) |
| `Controller._close_data_system` | `tq.close` [L644](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/core/controller.py#L644)<br>`close_tq_owner` [L646](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/core/controller.py#L646) |

</details>

<details>
<summary>relax/distributed/ray/rollout.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `RolloutManager.__init__` | `attach_tq_client` [L936](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/distributed/ray/rollout.py#L936) |
| `RolloutManager.dispose` | `detach_tq_client` [L1306](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/distributed/ray/rollout.py#L1306) |

</details>

<details>
<summary>relax/engine/rollout/data_source.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `_create_dataset` | `StreamingDataset` [L133](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/rollout/data_source.py#L133) |

</details>

<details>
<summary>relax/engine/rollout/forge_load.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `generate_rollout` | `transfer_batch_to_data_system` [L114](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/rollout/forge_load.py#L114) |

</details>

<details>
<summary>relax/engine/rollout/native_generation.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `generate_rollout.publish` | `data_system_client.async_put` [L690](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/rollout/native_generation.py#L690) |
| `generate_rollout` | `transfer_batch_to_data_system` [L694](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/rollout/native_generation.py#L694) |

</details>

<details>
<summary>relax/engine/rollout/sglang_rollout.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `_generate_rollout_async` | `transfer_batch_to_data_system` [L1159](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/rollout/sglang_rollout.py#L1159), [L1180](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/rollout/sglang_rollout.py#L1180), [L1201](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/rollout/sglang_rollout.py#L1201), [L1222](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/rollout/sglang_rollout.py#L1222), [L1240](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/rollout/sglang_rollout.py#L1240), [L1256](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/rollout/sglang_rollout.py#L1256), [L1355](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/rollout/sglang_rollout.py#L1355)<br>`data_system_client.async_clear_partition` [L1374](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/rollout/sglang_rollout.py#L1374) |

</details>

<details>
<summary>relax/engine/sft/eval/runner.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `_wait_for_eval_plan` | `actor.data_system_client.async_get_partition_list` [L53](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/sft/eval/runner.py#L53) |
| `_wait_for_eval_partition_present` | `actor.data_system_client.async_get_partition_list` [L88](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/sft/eval/runner.py#L88) |
| `run_sft_eval` | `actor._get_data_from_transfer_queue` [L153](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/sft/eval/runner.py#L153)<br>`actor.data_system_client.async_clear_partition` [L185](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/sft/eval/runner.py#L185) |
| `_run_preference_eval` | `actor._get_data_from_transfer_queue` [L269](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/sft/eval/runner.py#L269)<br>`actor.data_system_client.async_clear_partition` [L328](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/sft/eval/runner.py#L328) |

</details>

<details>
<summary>relax/engine/sft/image_prefetch.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `SFTImagePrefetch.fetch` | `_prefetch_data_from_transfer_queue` [L202](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/engine/sft/image_prefetch.py#L202) |

</details>

<details>
<summary>relax/utils/data/stream_dataloader.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `create_stream_dataloader` | `StreamingDataset` [L246](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/data/stream_dataloader.py#L246)<br>`StreamingDataLoader` [L258](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/data/stream_dataloader.py#L258) |
| `fetch_data_from_transfer_queue` | `tq_client.get_meta` [L707](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/data/stream_dataloader.py#L707), [L715](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/data/stream_dataloader.py#L715)<br>`tq_client.get_data` [L725](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/data/stream_dataloader.py#L725) |
| `get_data_from_transfer_queue._fetch_once` | `fetch_data_from_transfer_queue` [L887](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/data/stream_dataloader.py#L887) |
| `StreamingTQIterator._warm_next_batch_index._task` | `self.tq_client.get_meta` [L1515](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/data/stream_dataloader.py#L1515) |
| `StreamingTQIterator.__next__` | `get_data_from_transfer_queue` [L1718](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/data/stream_dataloader.py#L1718) |

</details>

<details>
<summary>relax/utils/data/wholepack.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `WholepackSampler.__init__` | `SeqlenBalancedSampler` [L262](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/data/wholepack.py#L262) |

</details>

<details>
<summary>relax/utils/tq/lifecycle.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `assert_mooncake_rdma_configured` | `tq.get_client` [L203](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/tq/lifecycle.py#L203) |
| `_bounded_tq_init._run` | `tq.init` [L288](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/tq/lifecycle.py#L288) |
| `attach_tq_client` | `tq.get_client` [L327](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/tq/lifecycle.py#L327) |
| `detach_tq_client` | `tq.get_client` [L346](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/tq/lifecycle.py#L346)<br>`client.close` [L359](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/tq/lifecycle.py#L359) |
| `verify_cluster_attach._handshake` | `attach_tq_client` [L453](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/tq/lifecycle.py#L453)<br>`detach_tq_client` [L460](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/tq/lifecycle.py#L460) |
| `close_tq_and_unmount` | `tq.get_client` [L514](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/tq/lifecycle.py#L514)<br>`tq.close` [L519](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/tq/lifecycle.py#L519) |
| `_TransferQueueOwner.initialize` | `tq.init` [L546](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/tq/lifecycle.py#L546) |

</details>

<details>
<summary>relax/utils/utils.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `transfer_batch_to_data_system` | `data_system_client.async_put` [L696](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/utils/utils.py#L696) |

</details>
