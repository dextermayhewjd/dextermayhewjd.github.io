# Miles · rollout worker 把一次 SWE 任务委托给 Harbor Trial

[返回 #1 专题导航](../README.md) · 固定版本 `v0.2.0` · [8e419cc739fb](https://github.com/radixark/miles/tree/8e419cc739fb09b5f21085aeacc7f6fd951084e1)

从 `examples/experimental/harbor` 配方进入。该配方将 `harbor_agent_function.run` 配置为自定义 Agent 函数，在 rollout worker 进程内等待一次 Trial。

| 观察位置 | 调用与数据交接 | 固定提交源码 |
| --- | --- | --- |
| 挂载入口 | 启动参数通过 `--custom-agent-function-path` 指向 `harbor_agent_function.run`。示例文档指定 `harbor-miles-v0.20.0` 分支及其截断策略。 | [launch_common.py · L40–46](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/launch_common.py#L40-L46) · [README.md · L23–31](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/README.md#L23-L31) |
| 把样本变成 Trial 配置 | `build_trial_config(metadata, session_url, request_kwargs)` 读取任务目录，选择 Agent 绑定，用 session URL 和采样参数生成 Agent kwargs。`TrialConfig` 分别接收 task、agent 和 environment。Claude Code 的绑定会生成 Anthropic 服务入口。 | [harbor_agent_function.py · L341–379](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L341-L379) · [harbor_agent_function.py · L173–183](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L173-L183) |
| 执行边界 | `run` 从 `base_url` 构造会话 URL，调用 `Trial.create(config)` 后通过 `asyncio.wait_for(trial.run(), ...)` 等待整次执行。进入 Harbor 后，具体 Agent 与运行环境由 Trial 配置决定。 | [harbor_agent_function.py · L475–505](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L475-L505) |
| 收回结果 | `trial_result_to_metadata` 读取 verifier rewards 并映射 `exit_status`。正常返回附带 `trial.paths.trial_dir`；等待超时产生 `TimeLimitExceeded`，执行异常走 `AgentError`。配置构造发生在这段异常映射之前。 | [harbor_agent_function.py · L399–429](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L399-L429) · [harbor_agent_function.py · L493–513](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L493-L513) |

### 等待超时后，谁停止 Trial 环境？

Miles 在 `Trial.create(config)` 返回后对 `trial.run()` 设置时限。时限到达时，`asyncio.wait_for` 取消正在等待的 Trial 协程；Miles 捕获 `TimeoutError`，交回零奖励与 `TimeLimitExceeded`。[Miles 的时限与结果映射](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L495-L508)

在本报告对照的 Harbor fork 提交 `53a6e92a` 中，`Trial.run` 捕获取消，记录异常并回收输出，随后在 `finally` 调用 `_finalize`。停止环境由 Harbor 的 `_stop_agent_environment` 处理，`stop(delete=...)` 使用 Trial 的环境删除配置，停止操作本身受 `asyncio.shield` 保护。回查超时任务时，Miles 的状态字段说明调用方怎样计分，Harbor 的清理日志才是环境停止异常的观察点。[取消与 finally](https://github.com/harbor-framework/harbor/blob/53a6e92a2793633cc23d79992b52457ef85459de/src/harbor/trial/trial.py#L350-L374) · [最终收尾](https://github.com/harbor-framework/harbor/blob/53a6e92a2793633cc23d79992b52457ef85459de/src/harbor/trial/trial.py#L392-L396) · [停止环境与异常处理](https://github.com/harbor-framework/harbor/blob/53a6e92a2793633cc23d79992b52457ef85459de/src/harbor/trial/trial.py#L1208-L1227)

**证据边界。** Miles 在这个调用点观察整次任务的判定和元数据。单个工具结果如何进入下一次模型请求，由 Trial 所选 Agent 完成；仅凭 `result.reward` 无法定位工具的执行位置。

**原仓验证入口。** [使用 fake Harbor 核对 verdict 与 trial_dir · L322–341](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/tests/fast/examples/experimental/harbor/test_harbor_agent_function.py#L322-L341)。本次为静态核查。

进入受托执行端时看 [Harbor 的 Miles 分支](harbor.md#miles-fork)。
