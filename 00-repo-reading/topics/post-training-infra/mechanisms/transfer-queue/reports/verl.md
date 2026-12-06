# verl · 一条轨迹怎样经 TransferQueue 进入 PPO 训练

[专题导航](../README.md) · [机制正文](../transfer-queue-mechanism.md) · 源码版本 [1d367a4f459a](https://github.com/verl-project/verl/tree/1d367a4f459a43768f76312c0d3430a99ec46b8c)（2026-10-10） · 本地源码根目录 `/home/fredkeira/projects/verl`

PPO v1 在 driver 上启动 TransferQueue，Agent worker 写轨迹，trainer 选择可训练的 prompt 组，训练 worker 按元数据读字段。源码配置默认 `trainer.use_v1: true`、`trainer_mode: sync`。所以在这个版本里，同步 PPO 也走这条数据路径。[verl/trainer/config/ppo_trainer.yaml:232](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/config/ppo_trainer.yaml#L232) · [verl/trainer/main_ppo.py:183](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/main_ppo.py#L183)

## 顺着一个 prompt 读

| 交接 | 调用者、数据与下一站 |
| --- | --- |
| 建立数据服务 | `TaskRunnerV1.run` 强制开启 `config.transfer_queue.enable`，用 `tq.init(config.transfer_queue)` 启动，再创建 trainer 和 AgentLoopManager。退出走 `finally` 关闭。默认 manager 可由配置替换。[verl/trainer/main_ppo.py:120](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/main_ppo.py#L120) · [verl/trainer/main_ppo.py:143](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/main_ppo.py#L143) |
| 提交 prompt | `PPOTrainer._submit_batch_to_rollout` 先以 prompt UID 在 `train` 分区登记，再把 batch 交给 manager。`AgentLoopManagerTQ.generate_sequences` 切分输入并调用 `worker.generate_sequences.remote(chunk)`。这里跨 Ray RPC，worker 在自己的进程连接 TQ。[verl/trainer/ppo/v1/trainer_base.py:1496](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1496) · [verl/trainer/ppo/v1/agent_loop_tq.py:56](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/agent_loop_tq.py#L56) · [verl/trainer/ppo/v1/agent_loop_tq.py:257](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/agent_loop_tq.py#L257) |
| 写完成的轨迹 | `AgentLoopWorkerTQ._run_prompt` 给 prompt 写 `running` 状态并启动各 session。后处理按 `{uid}_{session_id}_{index}` 为每份输出建键，批量写 `input_ids`、`position_ids`、`loss_mask` 等字段和版本标签。训练与验证分别写入 `train`、`val` 分区。[verl/trainer/ppo/v1/agent_loop_tq.py:113](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/agent_loop_tq.py#L113) · [verl/trainer/ppo/v1/agent_loop_tq.py:196](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/agent_loop_tq.py#L196) · [verl/trainer/ppo/v1/agent_loop_tq.py:225](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/agent_loop_tq.py#L225) |
| 确认组可用 | 同一 prompt 下的 session 全部结束后，worker 才把 prompt 标成 `finished` 或 `failure`。`ReplayBuffer` 通过 `tq.kv_list()` 同步这些元数据；trainer 通过 `sample` 选择组。异步模式使用 `ReplayBufferAsync`，额外考虑陈旧度。[verl/trainer/ppo/v1/agent_loop_tq.py:137](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/agent_loop_tq.py#L137) · [verl/trainer/ppo/v1/replay_buffer.py:210](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/replay_buffer.py#L210) · [verl/trainer/ppo/v1/trainer_base.py:153](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L153) · [verl/trainer/ppo/v1/trainer_base.py:567](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L567) |
| 取数、补列、清理 | `_materialize_batch` 先清掉已选的 **prompt 键**，返回带 **轨迹键** 的 `KVBatchMeta`。worker 桥接层按 meta 拉取 TensorDict，计算结果可写回同一批数据；trainer 完成该步后再清轨迹键。选组与删除轨迹各发生一次，有不同的键和时机。[verl/trainer/ppo/v1/replay_buffer.py:397](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/replay_buffer.py#L397) · [verl/utils/transferqueue_utils.py:170](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L170) · [verl/utils/transferqueue_utils.py:197](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L197) · [verl/trainer/ppo/v1/trainer_base.py:511](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L511) |

**消费端暂时跟不上时。** 正常完成的轨迹保留在分区中等待选组。分离式异步 trainer 查看可采样组数并等待目标数量，失败或过旧的组进入淘汰路径。这是 trainer 的调度与 TQ 的数据存储之间的交接；从这些调用无法推定 TQ 自身容量满时的行为。[verl/trainer/ppo/v1/trainer_separate_async.py:258](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_separate_async.py#L258) · [verl/trainer/ppo/v1/trainer_separate_async.py:291](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_separate_async.py#L291) · [verl/trainer/ppo/v1/replay_buffer.py:345](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/replay_buffer.py#L345)

**其他生产调用。** 验证、奖励、old/ref logprob、values、advantage、指标采集都可能读写该分区的字段。保存和恢复还涉及 TQ checkpoint；重发在途 prompt 时会先处理旧轨迹键和状态标签。下方按函数区分这些用途。[verl/trainer/ppo/v1/trainer_base.py:906](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L906) · [verl/trainer/ppo/v1/trainer_base.py:934](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L934) · [verl/trainer/ppo/v1/trainer_base.py:1005](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1005)

**版本线索。** 扩散矩阵的 verl #3649 是 TransferQueue 集成的历史入口。当前 checkout 的通用 requirements 指定 TransferQueue 0.1.11，流程与行号按本页提交。[requirements.txt:28](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/requirements.txt#L28) · [历史 PR #3649](https://github.com/verl-project/verl/pull/3649)

## 源码调用位置

按文件展开可查调用者与行号。同一函数中的每个行号都链接到本页固定的提交。方法作为回调传入或交给执行器时单列。直接接入的框架收录数据平面 API 与框架适配入口，其他框架收录上文所述对应路径的交接调用。

<details>
<summary>verl/protocol.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `BatchData.chunk` | `kv_batch_meta2batch_meta` [L1284](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/protocol.py#L1284) |
| `BatchData.concat` | `batch_meta2kv_batch_meta` [L1316](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/protocol.py#L1316) |

</details>

<details>
<summary>verl/single_controller/base/decorator.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `register.decorator` | `tqbridge` [L425](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/single_controller/base/decorator.py#L425) |

</details>

<details>
<summary>verl/trainer/main_ppo.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `TaskRunnerV1.run` | `tq.init` [L149](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/main_ppo.py#L149)<br>`tq.close` [L163](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/main_ppo.py#L163) |

</details>

<details>
<summary>verl/trainer/ppo/metric_utils.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `get_metric_data_with_optional_routed_experts` | `kv_batch_get` [L299](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/metric_utils.py#L299), [L303](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/metric_utils.py#L303), [L309](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/metric_utils.py#L309) |

</details>

<details>
<summary>verl/trainer/ppo/padding_utils.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `upsample_batch_to_divisible_size` | `tq.kv_batch_get` [L179](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/padding_utils.py#L179)<br>`tq.kv_batch_put` [L203](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/padding_utils.py#L203)<br>`KVBatchMeta` [L216](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/padding_utils.py#L216) |

</details>

<details>
<summary>verl/trainer/ppo/v1/agent_loop_tq.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `AgentLoopWorkerTQ.__init__` | `tq.init` [L56](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/agent_loop_tq.py#L56) |
| `AgentLoopWorkerTQ._run_prompt` | `tq.async_kv_put` [L113](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/agent_loop_tq.py#L113), [L146](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/agent_loop_tq.py#L146), [L151](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/agent_loop_tq.py#L151) |
| `AgentLoopWorkerTQ._agent_loop_postprocess` | `tq.async_kv_batch_put` [L225](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/agent_loop_tq.py#L225) |
| `AgentLoopManagerTQ.generate_sequences` | `worker.generate_sequences.remote` [L257](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/agent_loop_tq.py#L257) |

</details>

<details>
<summary>verl/trainer/ppo/v1/replay_buffer.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `ReplayBuffer._sync_metadata_from_transfer_queue` | `tq.kv_list` [L210](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/replay_buffer.py#L210) |
| `ReplayBuffer._clear_groups` | `tq.kv_clear` [L247](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/replay_buffer.py#L247) |
| `ReplayBuffer._dapo_filtered_keys` | `tq.kv_batch_get` [L283](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/replay_buffer.py#L283) |
| `ReplayBuffer._materialize_batch` | `tq.kv_clear` [L397](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/replay_buffer.py#L397)<br>`KVBatchMeta` [L406](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/replay_buffer.py#L406) |

</details>

<details>
<summary>verl/trainer/ppo/v1/trainer_base.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `_count_tq_prompt_groups` | `tq.kv_list` [L107](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L107) |
| `PPOTrainer.fit` | `tq.kv_clear` [L511](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L511) |
| `PPOTrainer.step` | `KVBatchMeta` [L560](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L560) |
| `PPOTrainer._step_once` | `self.replay_buffer.sample` [L567](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L567) |
| `PPOTrainer._load_checkpoint` | `tq.load_checkpoint` [L906](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L906) |
| `PPOTrainer._reissue_inflight_prompts` | `tq.kv_list` [L914](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L914)<br>`tq.kv_batch_get` [L926](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L926)<br>`tq.kv_clear` [L934](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L934)<br>`tq.kv_batch_put` [L939](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L939)<br>`self.agent_loop_manager.generate_sequences` [L940](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L940) |
| `PPOTrainer._save_checkpoint` | `tq.save_checkpoint` [L1005](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1005) |
| `PPOTrainer._validate` | `tq.kv_batch_put` [L1072](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1072)<br>`self.agent_loop_manager.generate_sequences` [L1073](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1073)<br>`self.replay_buffer.sample` [L1076](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1076)<br>`tq.kv_batch_get` [L1107](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1107), [L1116](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1116)<br>`tq.kv_clear` [L1159](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1159) |
| `PPOTrainer._log_rollout_data` | `tq.kv_batch_get` [L1301](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1301) |
| `PPOTrainer._submit_batch_to_rollout` | `tq.kv_batch_put` [L1500](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1500), [L1509](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1509)<br>`self.agent_loop_manager.generate_sequences` [L1511](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1511) |
| `PPOTrainer._compute_reward_colocate` | `tq.kv_batch_get` [L1535](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1535)<br>`tq.kv_batch_put` [L1575](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1575) |
| `PPOTrainer._compute_old_log_prob` | `tq.kv_batch_get` [L1643](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1643), [L1664](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1664)<br>`tq.kv_batch_put` [L1647](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1647), [L1669](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1669) |
| `PPOTrainer._compute_ref_log_prob` | `tq.kv_batch_get` [L1713](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1713)<br>`tq.kv_batch_put` [L1717](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1717) |
| `PPOTrainer._compute_values` | `tq.kv_batch_get` [L1735](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1735)<br>`tq.kv_batch_put` [L1739](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1739) |
| `PPOTrainer._compute_advantage` | `tq.kv_batch_get` [L1746](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1746)<br>`tq.kv_batch_put` [L1800](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1800) |
| `PPOTrainer._compute_metrics` | `tq.kv_batch_get〔方法引用〕` [L1894](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1894)<br>`tq.kv_batch_get` [L1908](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_base.py#L1908) |

</details>

<details>
<summary>verl/trainer/ppo/v1/trainer_separate_async.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `PPOTrainerSeparateAsync.on_step_begin` | `self.replay_buffer.get_sampleable_count` [L258](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_separate_async.py#L258) |
| `PPOTrainerSeparateAsync.on_sample_begin` | `self.replay_buffer.get_sampleable_count` [L272](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_separate_async.py#L272) |
| `PPOTrainerSeparateAsync._wait_for_sampleable_and_switch` | `self.replay_buffer.wait_for_sampleable` [L291](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_separate_async.py#L291) |
| `PPOTrainerSeparateAsync.on_step_end` | `self.replay_buffer.get_sampleable_count` [L352](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/trainer/ppo/v1/trainer_separate_async.py#L352) |

</details>

<details>
<summary>verl/utils/skip/rollout_skip.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `RolloutTqSkip.prepare_data` | `tq.kv_batch_get` [L321](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/skip/rollout_skip.py#L321) |
| `RolloutTqSkip.load_dump_data` | `tq.kv_batch_put` [L443](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/skip/rollout_skip.py#L443), [L452](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/skip/rollout_skip.py#L452) |

</details>

<details>
<summary>verl/utils/tracking.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `RLInsightLogger.register_transfer_queue_metrics` | `tq.get_metrics_endpoint` [L434](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/tracking.py#L434) |

</details>

<details>
<summary>verl/utils/transferqueue_utils.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `_async_meta_to_realdata` | `async_kv_batch_meta2batch_meta` [L162](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L162)<br>`tq.get_client` [L169](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L169)<br>`tq_client.async_get_data` [L170](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L170) |
| `_async_update_meta_with_output` | `tq.get_client` [L196](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L196)<br>`tq_client.async_put` [L197](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L197) |
| `_postprocess_common` | `BatchMeta` [L293](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L293) |
| `async_kv_batch_meta2batch_meta` | `tq.init` [L305](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L305)<br>`tq.get_client` [L307](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L307)<br>`tq_client.async_kv_retrieve_meta` [L308](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L308) |
| `async_batch_meta2kv_batch_meta` | `tq.init` [L326](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L326)<br>`tq.get_client` [L328](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L328)<br>`tq_client.async_kv_retrieve_keys` [L331](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L331)<br>`KVBatchMeta` [L333](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L333) |
| `tqbridge.decorator.inner` | `tq.init` [L382](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L382)<br>`kv_batch_meta2batch_meta` [L388](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L388)<br>`_meta_to_realdata` [L390](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L390), [L392](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L392)<br>`_update_meta_with_output` [L414](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L414)<br>`batch_meta2kv_batch_meta` [L416](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L416) |
| `tqbridge.decorator.async_inner` | `tq.init` [L429](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L429)<br>`async_kv_batch_meta2batch_meta` [L435](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L435)<br>`_async_meta_to_realdata` [L439](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L439), [L443](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L443)<br>`_async_update_meta_with_output` [L466](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L466)<br>`async_batch_meta2kv_batch_meta` [L468](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/transferqueue_utils.py#L468) |

</details>
