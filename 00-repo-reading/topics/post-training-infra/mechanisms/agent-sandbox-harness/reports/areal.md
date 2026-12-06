# AReaL · 训练 workflow 接 SDK，Agent Service 接可插拔 Agent

[返回 #1 专题导航](../README.md) · 固定版本 [298412a40f5b](https://github.com/areal-project/AReaL/tree/298412a40f5b84ae6b2042987e81777e6dd0f284)

同一仓库有两个可以分别跟通的入口。训练示例将 Agent SDK 接进 rollout；Agent Service 的 worker 则接受单次运行请求，调用配置指定的 Agent 类。

| 观察位置 | 调用与数据交接 | 固定提交源码 |
| --- | --- | --- |
| 训练示例接收任务 | `trainer.train` 配置 `OpenAIAgentWorkflow`。`arun_episode` 从训练引擎构造 `ArealOpenAI` 并交给 `run_agent`，输入包括最后一条消息和用于评分的目标。 | [train_agents.py · L88–102](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/examples/openai_agents/train_agents.py#L88-L102) · [train_agents.py · L135–140](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/examples/openai_agents/train_agents.py#L135-L140) |
| SDK 负责推进循环 | `OpenAIAgentWrapper` 按配置导入 builder 和评分函数，组装 Agent，把 `ArealOpenAI` 放入 SDK 的 model provider。`OpenAIRunner.run` 返回后，示例用 `result.final_output` 计算 reward，再通过 client 导出逐条 interactions。 | [train_agents.py · L27–47](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/examples/openai_agents/train_agents.py#L27-L47) · [train_agents.py · L93–102](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/examples/openai_agents/train_agents.py#L93-L102) |
| 服务路径选择执行者 | 服务示例指定 `examples.agent_service.agent.ClaudeAgent`。worker 按 `agent_cls_path` 加载类，接到 `/run` 后将结构化请求和 emitter 交给 `agent.run`，归一化工具事件；Agent 异常走错误响应。 | [run_agent_service.py · L96–101](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/examples/agent_service/run_agent_service.py#L96-L101) · [app.py · L64–76](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/v2/agent_service/worker/app.py#L64-L76) · [app.py · L113–136](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/v2/agent_service/worker/app.py#L113-L136) |
| Claude SDK 交付事件 | 示例按 `session_key` 复用 `ClaudeSDKClient`，将消息交给 `client.query`。收到文本块时推送 delta，收到 `ToolUseBlock` 时报告工具名和参数，最后返回摘要及工具调用元数据。 | [agent.py · L80–92](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/examples/agent_service/agent.py#L80-L92) · [agent.py · L101–138](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/examples/agent_service/agent.py#L101-L138) |

### 哪一轮关闭 Claude SDK 会话？

成功的 `/run` 可以将 client 留在按 `session_key` 索引的缓存里供下一轮使用。三条路径会触发清理：显式请求 `/session/{session_key}/close` 时，worker 调 Agent 的关闭钩子；示例的 SDK 查询或收集回复抛出异常时，Agent 关闭该 key 并重新抛出；worker shutdown 时，钩子遍历仍缓存的会话并逐个关闭。`ClaudeAgent.close_session` 先从缓存移除 client，再调 `__aexit__`，失败时记录警告。[worker 的两个关闭钩子](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/v2/agent_service/worker/app.py#L82-L93) · [单会话与批量关闭](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/examples/agent_service/agent.py#L88-L99) · [运行异常分支](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/examples/agent_service/agent.py#L132-L139)

若某个配方另行采用 `DaytonaRunner`，由该 runner 的 `_aclose` 按 sandbox ID 调用 `delete`，再在 `finally` 中关闭 Daytona client。上文两条 Agent 接入路径只能证明各自的执行与 SDK 会话行为，Daytona 删除操作的归属需按配置单独核对。[DaytonaRunner 的沙箱删除入口](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/infra/sandbox/runner.py#L328-L354)

**证据边界。** SDK 和服务端事件各有边界。worker 看得到调用事件，单凭事件无法确定工具具体在哪个容器执行。仓内另有 DaytonaRunner，其出现不足以证明这两个配方在默认运行时都使用 Daytona。

**原仓验证入口。** [worker 的工具事件与 Agent 失败响应 · L156–178](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/tests/v2/agent_service/test_agent_worker.py#L156-L178)。本次为静态核查。
