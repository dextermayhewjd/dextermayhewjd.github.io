# NeMo-RL · 将任务行提交给 NeMo Gym，按行标识收回结果

[返回 #1 专题导航](../README.md) · 固定版本 `v0.8.0` · [5e012b45e820](https://github.com/NVIDIA-NeMo/RL/tree/5e012b45e8206bc293c4882abe5c205e5c6e2d09)

沿配置为 NeMo Gym 的 rollout 路径读一条输入行。NeMo-RL 将行交给独立的 Gym actor，actor 再委托 Gym 运行示例；工具环境的选择由具体任务和 Agent 引用决定。

| 观察位置 | 调用与数据交接 | 固定提交源码 |
| --- | --- | --- |
| 外层提交 | RolloutManager 记录 pending 行的索引，以 streaming 方式分发 `nemo_gym_env.run_rollouts`。每取得一个 result ref，按 `rowidx` 找回输入位置并核对有效范围。 | [rollout_manager.py · L1156–1174](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/experience/rollout_manager.py#L1156-L1174) |
| 执行端 | `NemoGym._stream_rollouts` 检查服务与 tokenizer 已就绪，调用 `rch.run_examples(examples, head_server_config)`。Gym 在此把 task source 解析为 `agent_ref`，适配器检查每行的 Agent 身份。 | [nemo_gym.py · L849–857](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/environments/nemo_gym.py#L849-L857) · [nemo_gym.py · L868–882](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/environments/nemo_gym.py#L868-L882) |
| 结果与失败 | actor 等待具体任务，遇到已识别的 Gym 错误时转换后抛出。正常结果按 token capture 配置走 receipt 或常规转换，再携带 `_rowidx`、已解析的 `agent_ref`、`nemo_rl_result` 与 `timing_metrics` 交回。 | [nemo_gym.py · L882–916](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/environments/nemo_gym.py#L882-L916) · [nemo_gym.py · L944–952](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/environments/nemo_gym.py#L944-L952) |
| 消费边界 | 返回顺序是任务完成顺序。调用者靠行标识匹配原任务；批次汇总耗时随最后一条结果返回，其余条目该字段可为空。 | [nemo_gym.py · L805–814](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/environments/nemo_gym.py#L805-L814) |

### 哪次结束会释放哪一层资源？

| 对象 | 时机与清理归属 | 固定提交源码 |
| --- | --- | --- |
| 一次 `run_rollouts` 调用的结果流 | 外层异步生成器在正常耗尽、异常或关闭进入 `finally` 时，对内部生成器执行 `await inner.aclose()`。这次调用作用于当前结果流。 | [结果流的 finally](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/environments/nemo_gym.py#L832-L841) |
| Gym 服务 | `NemoGym.shutdown()` 先取出 RunHelper 并清空 `self.rh`，再调 `rh.shutdown()` 停服务，避免重复调用非幂等的关闭操作；`finally` 收尾 telemetry。 | [Gym 服务关闭](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/environments/nemo_gym.py#L1414-L1429) |
| 分片的 Ray actors 与 placement group | `NemoGymShardSet.shutdown` 请求各环境在时限内关闭。遇到异常会记录错误并继续；默认 `force_kill=True` 时，还会尝试逐个 `ray.kill`，最后释放已持有的 placement group。 | [分片资源的关闭与兜底](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/environments/nemo_gym.py#L1806-L1836) |

**证据边界。** 该适配器能定位到受托的 Gym Agent，以及它交回哪条任务结果。具体模型工具由哪个 Gym 服务、进程或沙箱执行，需用解析出的 `agent_ref` 和该服务的配置继续追。

**原仓验证入口。** [L0 Gym 环境经 NeMo-RL rollout 的用例 · L561–573](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/tests/unit/environments/test_nemo_gym_rollout.py#L561-L573)。本次为静态核查。
