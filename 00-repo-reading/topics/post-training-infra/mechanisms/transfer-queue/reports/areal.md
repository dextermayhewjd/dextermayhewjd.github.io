# AReaL · 工作流结果从后台任务交给训练批次

[专题导航](../README.md) · [机制正文](../transfer-queue-mechanism.md) · 源码版本 [298412a40f5b](https://github.com/areal-project/AReaL/tree/298412a40f5b84ae6b2042987e81777e6dd0f284)（2026-10-09） · 本地源码根目录 `/home/fredkeira/projects/AReaL`

本版本可定位的对应路径是 `WorkflowExecutor → BatchTaskDispatcher → AsyncTaskRunner`。runner 有两条有界队列：输入队列放待执行任务，输出队列放带时间信息的 `TimedResult`。框架生产源码未找到外部 `transfer_queue` 调用。[areal/infra/async_task_runner.py:193](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L193) · [areal/infra/async_task_runner.py:196](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L196)

1. dispatcher 调 runner 提交，runner 将任务 `put_nowait` 到输入队列。队列已满时报告 `TaskQueueFullError`，dispatcher 可以把输入放回待提交列表并等待。后台循环从输入队列取任务。[areal/infra/workflow_executor.py:451](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L451) · [areal/infra/workflow_executor.py:457](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L457) · [areal/infra/async_task_runner.py:541](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L541) · [areal/infra/async_task_runner.py:424](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L424)
2. 执行结束后，runner 把 `TimedResult` 放进输出队列。`BatchTaskDispatcher._fetch_loop` 调 `runner.wait` 领取、按 task ID 登记，再通知等待方。输出队列满有显式异常处理。[areal/infra/async_task_runner.py:376](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L376) · [areal/infra/async_task_runner.py:397](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L397) · [areal/infra/async_task_runner.py:618](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L618) · [areal/infra/workflow_executor.py:487](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L487)
3. 对训练端，`WorkflowExecutor.prepare_batch` 通过 `active_submit_and_wait` 收集需要的结果。历史博客以 replay buffer 描述样本等待训练的关系，本页行号对应当前工作流实现。[areal/infra/workflow_executor.py:1680](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L1680) · [blog/AReaL_v0_3.md:105](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/blog/AReaL_v0_3.md#L105)

## 源码调用位置

按文件展开可查调用者与行号。同一函数中的每个行号都链接到本页固定的提交。方法作为回调传入或交给执行器时单列。直接接入的框架收录数据平面 API 与框架适配入口，其他框架收录上文所述对应路径的交接调用。

<details>
<summary>areal/engine/fsdp_engine.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `FSDPEngine.prepare_batch` | `self.rollout_coordinator.prepare_batch` [L640](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/engine/fsdp_engine.py#L640) |

</details>

<details>
<summary>areal/engine/megatron_engine.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `MegatronEngine.prepare_batch` | `self.rollout_coordinator.prepare_batch` [L1185](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/engine/megatron_engine.py#L1185) |

</details>

<details>
<summary>areal/experimental/engine/archon_engine.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `ArchonEngine.prepare_batch` | `self.rollout_coordinator.prepare_batch` [L748](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/experimental/engine/archon_engine.py#L748) |

</details>

<details>
<summary>areal/infra/async_task_runner.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `AsyncTaskRunner._run_async_loop` | `self.output_queue.put_nowait` [L376](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L376) |
| `AsyncTaskRunner._drain_pending_inputs` | `self.input_queue.get_nowait` [L424](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L424) |
| `AsyncTaskRunner._wait_for_new_tasks` | `self.input_queue.qsize` [L468](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L468), [L471](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L471) |
| `AsyncTaskRunner.submit` | `self.input_queue.put_nowait` [L541](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L541) |
| `AsyncTaskRunner.wait` | `self.output_queue.get` [L618](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L618) |
| `AsyncTaskRunner.get_queue_sizes` | `self.input_queue.qsize` [L654](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L654)<br>`self.output_queue.qsize` [L654](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L654) |
| `AsyncTaskRunner.get_input_queue_size` | `self.input_queue.qsize` [L664](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L664) |
| `AsyncTaskRunner.get_output_queue_size` | `self.output_queue.qsize` [L674](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/async_task_runner.py#L674) |

</details>

<details>
<summary>areal/infra/controller/train_controller.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `TrainController.prepare_batch` | `self.rollout.prepare_batch` [L857](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/controller/train_controller.py#L857) |

</details>

<details>
<summary>areal/infra/dist_rollout.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `DistRolloutCoordinator.prepare_batch._prepare_until_dispatchable` | `self.rollout_engine.prepare_batch` [L385](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/dist_rollout.py#L385) |

</details>

<details>
<summary>areal/infra/workflow_executor.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `BatchTaskDispatcher._has_runner_capacity` | `self.runner.get_input_queue_size` [L411](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L411) |
| `BatchTaskDispatcher._commit_loop` | `self.runner.submit` [L451](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L451)<br>`self._pending_inputs.appendleft` [L457](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L457) |
| `BatchTaskDispatcher._fetch_loop` | `self.runner.get_output_queue_size` [L482](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L482)<br>`self.runner.wait` [L487](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L487) |
| `BatchTaskDispatcher._get_next_task_for_submission` | `self._pending_inputs.popleft` [L525](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L525) |
| `BatchTaskDispatcher.submit_task_input` | `self._pending_inputs.append` [L617](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L617) |
| `BatchTaskDispatcher.active_submit_and_wait` | `self.runner.get_input_queue_size` [L801](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L801) |
| `WorkflowExecutor.submit` | `self.dispatcher.submit_task_input` [L1521](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L1521) |
| `WorkflowExecutor.wait` | `self.dispatcher.wait_results` [L1537](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L1537) |
| `WorkflowExecutor.wait_for_task` | `self.dispatcher.wait_for_task` [L1572](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L1572) |
| `WorkflowExecutor._wait_for_task_result` | `self.dispatcher.wait_for_task` [L1583](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L1583) |
| `WorkflowExecutor.prepare_batch` | `self.dispatcher.active_submit_and_wait` [L1680](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/workflow_executor.py#L1680) |

</details>

<details>
<summary>areal/trainer/rl_trainer.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `_collect_trainable_rollout_batch` | `prepare_batch` [L118](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/trainer/rl_trainer.py#L118) |
| `PPOTrainer.train` | `self.actor.prepare_batch〔方法引用〕` [L952](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/trainer/rl_trainer.py#L952) |

</details>

<details>
<summary>areal/v2/training_service/controller/controller.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `GatewayTrainController.prepare_batch` | `self.rollout.prepare_batch` [L1181](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/v2/training_service/controller/controller.py#L1181) |

</details>
