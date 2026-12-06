# NeMo-RL · rollout 写数据平面，训练端拿 meta 取列

[专题导航](../README.md) · [机制正文](../transfer-queue-mechanism.md) · 源码版本 `v0.8.0` · [5e012b45e820](https://github.com/NVIDIA-NeMo/RL/tree/5e012b45e8206bc293c4882abe5c205e5c6e2d09)（2026-11-06） · 本地源码根目录 `/home/fredkeira/projects/NeMo-RL`

入口有两个条件：数据平面开启，并且实现选择 `transfer_queue`。factory 创建 `TQDataPlaneClient`；driver 用 bootstrap 模式建服务，worker 用连接模式接已有服务。同一抽象也支持进程内后端，因此要从 factory 的选择一路核对到适配器。[nemo_rl/data_plane/factory.py:33](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/factory.py#L33) · [nemo_rl/data_plane/factory.py:168](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/factory.py#L168) · [nemo_rl/data_plane/adapters/transfer_queue.py:730](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L730) · [pyproject.toml:104](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/pyproject.toml#L104)

| 阶段 | 真实调用与数据 |
| --- | --- |
| 同步 GRPO 生成 | driver 经 Ray 调 `rollout_actor.rollout_to_tq.remote`。生成 actor 组装训练 payload，按 prompt 与采样序号生成 sample ID，调用 `kv_first_write` 写入；返回 meta、少量 driver 侧数据与指标。[nemo_rl/algorithms/grpo_sync.py:773](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/grpo_sync.py#L773) · [nemo_rl/experience/sync_rollout_actor.py:400](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/experience/sync_rollout_actor.py#L400) |
| 真正写入和读取 | `TQDataPlaneClient.put_samples` 把字段和键交给 `tq.kv_batch_put`。指定 ID 读取走 `get_samples → tq.kv_batch_get`；按就绪状态领取则由 `claim_meta` 调 `client.get_meta` 并还原 keys，支持空返回或有超时的轮询。[nemo_rl/data_plane/adapters/transfer_queue.py:1268](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1268) · [nemo_rl/data_plane/adapters/transfer_queue.py:1297](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1297) · [nemo_rl/data_plane/adapters/transfer_queue.py:1137](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1137) |
| 消费与清理 | policy 先根据 meta 计算 logprob 等字段，再调用 `train_from_meta`。worker mixin 依据传来的 meta 或 ID 读取指定列；读与清理是独立 API。`clear_samples` 最终调用 `kv_clear`。[nemo_rl/algorithms/grpo_sync.py:952](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/grpo_sync.py#L952) · [nemo_rl/algorithms/grpo_sync.py:1072](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/grpo_sync.py#L1072) · [nemo_rl/data_plane/worker_mixin.py:449](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/worker_mixin.py#L449) · [nemo_rl/data_plane/adapters/transfer_queue.py:1335](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1335) |
| 单控制器和恢复 | 单控制器分支用 `TQReplayBuffer.commit_finalized` 纳入已完成 group，并显式管理训练 claim。数据平面另有 checkpoint 保存、加载及关闭入口。旧 async collector 的 `replay_buffer.add.remote` 是另一层接口，单见这个名称不足以确认后端。[nemo_rl/algorithms/single_controller.py:1810](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller.py#L1810) · [nemo_rl/algorithms/single_controller.py:3177](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller.py#L3177) · [nemo_rl/data_plane/adapters/transfer_queue.py:1348](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1348) · [nemo_rl/algorithms/async_utils/trajectory_collector.py:1773](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/async_utils/trajectory_collector.py#L1773) |

还要注意 `call_data_plane(client, "方法名", ...)` 的间接调用。按字符串分派的读、写、清理同样有消费方，下方索引保留具体方法名。旧矩阵的 PR 锚点涉及 async utils 重构，当前直接接入的依据是上面的 factory、生产者和适配器。[nemo_rl/data_plane/async_utils.py:23](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/async_utils.py#L23) · [历史 PR #2448](https://github.com/NVIDIA-NeMo/RL/pull/2448)

## 源码调用位置

按文件展开可查调用者与行号。同一函数中的每个行号都链接到本页固定的提交。方法作为回调传入或交给执行器时单列。直接接入的框架收录数据平面 API 与框架适配入口，其他框架收录上文所述对应路径的交接调用。

<details>
<summary>nemo_rl/algorithms/async_utils/replay_buffer.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `TQReplayBuffer.commit` | `call_data_plane / put_samples` [L1267](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/async_utils/replay_buffer.py#L1267) |
| `TQReplayBuffer.clear_staging_keys` | `call_data_plane / clear_samples` [L1371](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/async_utils/replay_buffer.py#L1371) |
| `TQReplayBuffer._remove_groups_unlocked` | `call_data_plane / clear_samples` [L1631](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/async_utils/replay_buffer.py#L1631) |
| `TQReplayBuffer._clear_samples_unlocked` | `call_data_plane / clear_samples` [L1999](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/async_utils/replay_buffer.py#L1999) |

</details>

<details>
<summary>nemo_rl/algorithms/grpo_sync.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `validate_sync` | `rollout_actor.rollout_to_tq.remote` [L318](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/grpo_sync.py#L318) |
| `grpo_train_sync` | `rollout_actor.rollout_to_tq.remote` [L773](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/grpo_sync.py#L773)<br>`policy.train_from_meta` [L1072](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/grpo_sync.py#L1072) |

</details>

<details>
<summary>nemo_rl/algorithms/opd.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `TQTeacherLogprobCoordinator._enrich_sync` | `read_columns` [L460](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/opd.py#L460)<br>`write_columns` [L486](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/opd.py#L486)<br>`self._dp_client.clear_samples` [L504](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/opd.py#L504), [L516](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/opd.py#L516) |

</details>

<details>
<summary>nemo_rl/algorithms/single_controller.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `SingleControllerActor.__init__` | `self._dp_client.load_checkpoint〔方法引用〕` [L420](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller.py#L420) |
| `SingleControllerActor._validate_replay_inventory` | `call_data_plane / list_sample_ids` [L1434](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller.py#L1434) |
| `SingleControllerActor._validate_rollout_recovery_inventory` | `self._call_dp / list_sample_ids` [L1479](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller.py#L1479)<br>`self._call_dp / clear_samples` [L1493](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller.py#L1493) |
| `SingleControllerActor._call_dp` | `call_data_plane / 动态方法` [L1552](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller.py#L1552) |
| `SingleControllerActor._save_data_plane_checkpoint` | `call_data_plane / save_checkpoint` [L1623](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller.py#L1623) |
| `SingleControllerActor._cleanup_known_finalization_request_unlocked` | `self._call_dp / clear_samples` [L1669](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller.py#L1669), [L1686](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller.py#L1686) |
| `SingleControllerActor._cleanup_consumed_metas_unlocked` | `self._call_dp / clear_samples` [L1883](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller.py#L1883) |
| `SingleControllerActor._value_train_epochs` | `self._value.train_from_meta〔方法引用〕` [L5146](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller.py#L5146) |
| `SingleControllerActor._advantage_stage` | `call_data_plane / get_samples` [L5175](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller.py#L5175)<br>`self._call_dp / put_samples` [L5361](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller.py#L5361) |

</details>

<details>
<summary>nemo_rl/algorithms/single_controller_utils/setup.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `_register_single_controller_partitions` | `dp_client.register_partition` [L338](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller_utils/setup.py#L338), [L355](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller_utils/setup.py#L355) |
| `setup_single_controller` | `build_data_plane_client` [L1909](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller_utils/setup.py#L1909)<br>`TQReplayBuffer` [L1975](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/single_controller_utils/setup.py#L1975) |

</details>

<details>
<summary>nemo_rl/data/energon/sft_worker.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `SFTMegatronPolicyWorker.commit_sft_batch` | `self._require_dp_client().clear_samples` [L204](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data/energon/sft_worker.py#L204) |

</details>

<details>
<summary>nemo_rl/data_plane/adapters/tq_mooncake_checkpoint.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `configure_checkpoint_workers` | `tq.get_client` [L1416](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/tq_mooncake_checkpoint.py#L1416) |

</details>

<details>
<summary>nemo_rl/data_plane/adapters/transfer_queue.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `_patch_mooncake_staging_buffers._get_tensors_thread_worker` | `get_nbytes` [L553](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L553)<br>`split_by_bytes` [L557](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L557)<br>`_aligned_offsets` [L560](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L560) |
| `_patch_mooncake_staging_buffers._put_tensors_thread_worker` | `split_by_bytes` [L581](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L581)<br>`_aligned_offsets` [L583](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L583) |
| `_connect_existing` | `tq.init` [L730](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L730) |
| `_init_tq` | `tq.init` [L840](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L840) |
| `TQDataPlaneClient.register_partition` | `tq.kv_batch_put` [L1107](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1107)<br>`tq.kv_clear` [L1113](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1113) |
| `TQDataPlaneClient.claim_meta` | `tq.get_client` [L1130](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1130)<br>`client.get_meta` [L1137](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1137)<br>`client.kv_retrieve_keys` [L1161](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1161) |
| `TQDataPlaneClient.get_data` | `self.get_samples` [L1196](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1196) |
| `TQDataPlaneClient.check_consumption_status` | `tq.get_client` [L1202](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1202)<br>`client.check_consumption_status` [L1204](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1204) |
| `TQDataPlaneClient.put_samples` | `tq.get_client` [L1256](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1256)<br>`tq.kv_batch_put` [L1268](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1268) |
| `TQDataPlaneClient.get_samples` | `tq.kv_batch_get` [L1297](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1297) |
| `TQDataPlaneClient.list_sample_ids` | `tq.kv_list` [L1307](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1307) |
| `TQDataPlaneClient.clear_samples` | `tq.kv_list` [L1318](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1318)<br>`tq.kv_clear` [L1335](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1335) |
| `TQDataPlaneClient.save_checkpoint` | `tq.save_checkpoint` [L1348](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1348) |
| `TQDataPlaneClient.load_checkpoint` | `tq.load_checkpoint` [L1370](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1370) |
| `TQDataPlaneClient.close` | `tq.close` [L1378](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/adapters/transfer_queue.py#L1378) |

</details>

<details>
<summary>nemo_rl/data_plane/column_io.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `read_columns` | `dp_client.get_samples` [L112](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/column_io.py#L112) |
| `write_columns` | `dp_client.put_samples` [L156](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/column_io.py#L156) |
| `kv_first_write` | `dp_client.put_samples` [L238](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/column_io.py#L238) |

</details>

<details>
<summary>nemo_rl/data_plane/driver_mixin.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `TQDriverMixin.read_from_dataplane` | `read_columns` [L134](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/driver_mixin.py#L134) |
| `TQDriverMixin.write_to_dataplane` | `write_columns` [L143](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/driver_mixin.py#L143) |

</details>

<details>
<summary>nemo_rl/data_plane/factory.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `build_data_plane_client` | `TQDataPlaneClient` [L172](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/factory.py#L172) |

</details>

<details>
<summary>nemo_rl/data_plane/observability.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `MetricsDataPlaneClient._release_cleared_samples` | `self._inner.list_sample_ids` [L1496](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/observability.py#L1496) |
| `MetricsDataPlaneClient.register_partition` | `self._inner.register_partition` [L1859](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/observability.py#L1859) |
| `MetricsDataPlaneClient.claim_meta` | `self._run / claim_meta` [L1880](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/observability.py#L1880)<br>`self._inner.claim_meta` [L1883](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/observability.py#L1883) |
| `MetricsDataPlaneClient.get_data` | `self._inner.get_data` [L1902](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/observability.py#L1902) |
| `MetricsDataPlaneClient.check_consumption_status` | `self._inner.check_consumption_status` [L1914](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/observability.py#L1914) |
| `MetricsDataPlaneClient.put_samples` | `self._inner.put_samples` [L1934](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/observability.py#L1934) |
| `MetricsDataPlaneClient.get_samples.read` | `self._inner.get_samples` [L1958](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/observability.py#L1958) |
| `MetricsDataPlaneClient.list_sample_ids` | `self._run / list_sample_ids` [L1983](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/observability.py#L1983)<br>`self._inner.list_sample_ids` [L1986](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/observability.py#L1986) |
| `MetricsDataPlaneClient.clear_samples` | `self._inner.clear_samples` [L1996](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/observability.py#L1996) |
| `MetricsDataPlaneClient.save_checkpoint` | `self._inner.save_checkpoint` [L2011](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/observability.py#L2011) |
| `MetricsDataPlaneClient.load_checkpoint` | `self._inner.load_checkpoint` [L2021](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/observability.py#L2021) |
| `MetricsDataPlaneClient.close` | `self._inner.close` [L2028](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/observability.py#L2028) |

</details>

<details>
<summary>nemo_rl/data_plane/tq_token_sink.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `TQStagingStore.put` | `_call_dp / put_samples` [L337](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/tq_token_sink.py#L337) |
| `TQStagingStore.get` | `_call_dp / get_samples` [L347](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/tq_token_sink.py#L347) |
| `TQStagingStore.clear` | `_call_dp / clear_samples` [L358](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/tq_token_sink.py#L358) |

</details>

<details>
<summary>nemo_rl/data_plane/worker_mixin.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `TQWorkerMixin.setup_data_plane` | `build_data_plane_client` [L329](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/worker_mixin.py#L329) |
| `TQWorkerMixin._fetch` | `dp_client.get_data` [L449](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/worker_mixin.py#L449), [L490](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/worker_mixin.py#L490)<br>`dp_client.get_samples` [L454](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/worker_mixin.py#L454), [L495](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/worker_mixin.py#L495) |
| `TQWorkerMixin._fetch_route_fragments` | `self._require_dp_client().get_samples` [L528](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/worker_mixin.py#L528) |
| `TQWorkerMixin._write_back_stage_local` | `write_columns` [L828](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/worker_mixin.py#L828) |
| `TQWorkerMixin._write_back` | `write_columns` [L850](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/data_plane/worker_mixin.py#L850) |

</details>

<details>
<summary>nemo_rl/experience/rollout_reassembler.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `RolloutReassembler.finalize_group` | `self._call_dp / put_samples` [L784](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/experience/rollout_reassembler.py#L784) |

</details>

<details>
<summary>nemo_rl/experience/rollout_reassembler_actor.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `RolloutReassemblerActor.__init__` | `build_data_plane_client` [L130](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/experience/rollout_reassembler_actor.py#L130) |

</details>

<details>
<summary>nemo_rl/experience/sync_rollout_actor.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `SyncRolloutActor.__init__` | `build_data_plane_client` [L141](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/experience/sync_rollout_actor.py#L141) |
| `SyncRolloutActor.rollout_to_tq` | `kv_first_write` [L400](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/experience/sync_rollout_actor.py#L400) |
| `SyncRolloutActor.shutdown` | `self._dp_client.close` [L431](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/experience/sync_rollout_actor.py#L431) |

</details>

<details>
<summary>nemo_rl/models/generation/megatron/megatron_worker.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `MegatronGenerationMixin.setup_token_capture` | `build_data_plane_client` [L996](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/models/generation/megatron/megatron_worker.py#L996) |

</details>

<details>
<summary>nemo_rl/models/generation/vllm/vllm_worker_async.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `VllmAsyncGenerationWorkerImpl.setup_token_capture` | `build_data_plane_client` [L552](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/models/generation/vllm/vllm_worker_async.py#L552) |

</details>

<details>
<summary>nemo_rl/models/policy/tq_policy.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `TQPolicy.__init__` | `build_data_plane_client` [L157](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/models/policy/tq_policy.py#L157) |
| `TQPolicy.load_data_plane_checkpoint` | `self.dp_client.load_checkpoint` [L198](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/models/policy/tq_policy.py#L198) |
| `TQPolicy.shutdown` | `self.dp_client.close` [L203](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/models/policy/tq_policy.py#L203) |
| `TQPolicy.prepare_step` | `self.dp_client.register_partition` [L224](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/models/policy/tq_policy.py#L224) |
| `TQPolicy.prepare_val_partition` | `self.dp_client.register_partition` [L247](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/models/policy/tq_policy.py#L247) |
| `TQPolicy.discard_samples` | `self.dp_client.clear_samples` [L267](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/models/policy/tq_policy.py#L267) |

</details>

<details>
<summary>nemo_rl/models/value/tq_value.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `TQValue.__init__` | `build_data_plane_client` [L77](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/models/value/tq_value.py#L77) |
| `TQValue.shutdown` | `self.dp_client.close` [L89](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/models/value/tq_value.py#L89) |

</details>
