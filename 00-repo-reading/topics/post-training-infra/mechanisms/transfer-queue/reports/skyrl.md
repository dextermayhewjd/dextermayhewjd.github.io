# SkyRL · fully-async trainer 的 generation group 队列

[专题导航](../README.md) · [机制正文](../transfer-queue-mechanism.md) · 源码版本 `skyrl-v0.5.0` · [87d196532420](https://github.com/skyrl-project/SkyRL/tree/87d1965324200dcfa73f57f1e58de86514f14172)（2026-11-16） · 本地源码根目录 `/home/fredkeira/projects/SkyRL`

当前 checkout 的生产代码中，fully-async trainer 使用有界 `asyncio.Queue[GeneratedOutputGroup]`。在示例入口选用 `FullyAsyncRayPPOTrainer` 后，每个 epoch 建立队列和生成任务。[examples/train/fully_async/main_fully_async.py:27](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/examples/train/fully_async/main_fully_async.py#L27) · [skyrl/train/fully_async_trainer.py:517](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L517)

- **写。** 生成 worker 先取得 admission slot，完成一个 prompt 组后 `put_nowait(GeneratedOutputGroup(...))`。容量与 mini-batch 和 staleness 预算关联；按实现预期，接纳控制应提前限制在途量，实际触发 QueueFull 会抛出断言。[skyrl/train/fully_async_trainer.py:345](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L345) · [skyrl/train/fully_async_trainer.py:983](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L983) · [skyrl/train/fully_async_trainer.py:1002](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L1002)
- **读。** batch 收集逻辑等待 `generation_output_group_buffer.get()`；另一分支同时观察生成是否结束，防止最后一批数据凑不齐时一直等待。这里交接的是已生成的 group。[skyrl/train/fully_async_trainer.py:808](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L808) · [skyrl/train/fully_async_trainer.py:877](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L877)
- **区分同仓 ReplayBuffer。** `NaiveReplayBuffer` 文件明确标注该缓冲工具暂未使用；训练 worker 从同一模块导入的是 `Experience` 类型。旧矩阵的 #145 涉及截断重要性采样。未在框架源码中找到外部 `transfer_queue` 的生产调用。[skyrl/train/dataset/replay_buffer.py:5](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/dataset/replay_buffer.py#L5) · [skyrl/train/dataset/replay_buffer.py:333](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/dataset/replay_buffer.py#L333) · [skyrl/backends/skyrl_train/workers/worker.py:78](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/backends/skyrl_train/workers/worker.py#L78) · [历史 PR #145](https://github.com/skyrl-project/SkyRL/pull/145)

## 源码调用位置

按文件展开可查调用者与行号。同一函数中的每个行号都链接到本页固定的提交。方法作为回调传入或交给执行器时单列。直接接入的框架收录数据平面 API 与框架适配入口，其他框架收录上文所述对应路径的交接调用。

<details>
<summary>skyrl/train/fully_async_trainer.py</summary>

| 调用者 | 调用信息（源码行） |
| --- | --- |
| `FullyAsyncRayPPOTrainer.train` | `self._run_generate_for_a_group_loop` [L524](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L524)<br>`generation_output_group_buffer.qsize` [L547](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L547), [L732](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L732), [L733](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L733) |
| `FullyAsyncRayPPOTrainer._drain_next_group` | `buffer.get` [L808](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L808) |
| `FullyAsyncRayPPOTrainer._collect_generation_mini_batch` | `generation_output_group_buffer.qsize` [L871](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L871), [L879](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L879), [L890](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L890)<br>`generation_output_group_buffer.get` [L877](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L877)<br>`self._drain_next_group` [L882](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L882) |
| `FullyAsyncRayPPOTrainer._run_generate_for_a_group_loop` | `self._staleness_manager.acquire_submission_slot` [L983](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L983)<br>`generation_output_group_buffer.put_nowait` [L1002](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/train/fully_async_trainer.py#L1002) |

</details>
