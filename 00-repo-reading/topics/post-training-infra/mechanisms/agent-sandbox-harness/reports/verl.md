# verl · ToolAgentLoop 把工具返回值追加到下一轮消息

[返回 #1 专题导航](../README.md) · 固定版本 [1d367a4f459a](https://github.com/verl-project/verl/tree/1d367a4f459a43768f76312c0d3430a99ec46b8c)

沿注册名 `tool_agent` 读一个带工具的 prompt。模型生成、工具分派和下一轮消息追加都能在这个 loop 中定位。

| 观察位置 | 调用与数据交接 | 固定提交源码 |
| --- | --- | --- |
| 选择与调用 | worker 用 `agent_name` 查注册表，从配置创建 loop，等待 `agent_loop.run(sampling_params, **kwargs)`。`ToolAgentLoop` 的注册名是 `tool_agent`。 | [agent_loop.py · L695–711](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/agent_loop.py#L695-L711) · [tool_agent_loop.py · L101–104](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L101-L104) |
| 推进一次生成 | `run` 按 `PENDING / GENERATING / PROCESSING_TOOLS` 状态推进。生成阶段调 `server_manager.generate`；解析出的工具调用进入处理阶段，受每轮并行调用上限约束。 | [tool_agent_loop.py · L169–180](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L169-L180) · [tool_agent_loop.py · L310–321](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L310-L321) |
| 执行工具 | 函数型工具直接 `await tool.call(tool_args)`。有生命周期的 `BaseTool` 则 `create → execute`，在 `finally` 中按已创建的实例调用 `release`；执行异常可以转换成带错误文本的工具反馈。 | [tool_agent_loop.py · L476–496](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L476-L496) |
| 观察与最终输出 | 文本工具反馈进入 `role="tool"` 消息；图像或视频反馈走相应的内容组织分支。循环终止后构造 `AgentLoopOutput`，其中含 prompt IDs、response IDs、response mask 与轮数。 | [tool_agent_loop.py · L325–354](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L325-L354) · [tool_agent_loop.py · L182–209](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L182-L209) |

**证据边界。** 这里能看到循环归属和工具实例的释放。具体工具是否调用外部容器或远端服务，取决于注册的工具实现。旧矩阵使用的奖励验证沙箱 PR 属于另一个观察点。

**原仓验证入口。** [工具异常变成何种反馈 · L145–154](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/tests/experimental/agent_loop/test_call_tool_on_cpu.py#L145-L154)。本次为静态核查。
