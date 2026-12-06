# Relax · 框架启动 ReTool 进程，任务脚本推进工具循环

[返回 #1 专题导航](../README.md) · 固定版本 `v0.2.0` · [7ab2134bee3a](https://github.com/redai-studio/Relax/tree/7ab2134bee3a77158c29de82017bd2cd11dd75ac)

从 ReTool 配方分别观察两处：框架怎样启动配置的 Agent 程序，以及该程序怎样取得工具观察并继续请求模型。这里选择启用工具的运行分支。

| 观察位置 | 调用与数据交接 | 固定提交源码 |
| --- | --- | --- |
| 配方与启动 | 配方把 Agent 命令设置为 Python 模块 `examples.retool_agentic.agent`，传入 `--agent-command`。runner 按请求中的 `command`、`cwd` 和 `env` 启动子进程；stdout/stderr 进入本次运行的日志。 | [run-qwen25-7B-grpo-8xgpu.sh · L40–52](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/scripts/run-qwen25-7B-grpo-8xgpu.sh#L40-L52) · [ipc.py · L1042–1061](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/agentic/runner/ipc.py#L1042-L1061) |
| 模型和执行环境 | 示例从 `RELAX_INPUT_JSON` 读取任务，通过 `RELAX_BASE_URL` 和 `RELAX_SESSION_ID` 构造模型 client。开启工具时，以 `SANDBOX_FUSION_URL` 创建 `SandboxClient` 并传给 `run_episode`。 | [agent.py · L164–181](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/agent.py#L164-L181) |
| 得到单轮观察 | `run_episode` 调 `complete(request)` 拿模型文本。`feedback_for_turn` 解析新代码，`await client.execute(code)` 获取反馈；非法调用与工具服务异常分别处理。反馈被转成观察文本，在预算允许时追加到 messages。 | [agent.py · L96–105](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/agent.py#L96-L105) · [protocol.py · L80–96](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/protocol.py#L80-L96) · [agent.py · L151–161](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/agent.py#L151-L161) |
| 交付整次运行 | `run_episode` 返回 metadata。`main` 将输出写入临时文件，再通过 `os.replace` 发布到 `RELAX_OUTPUT_JSON`。这份任务输出与单轮工具 stdout 的作用不同。 | [agent.py · L156–161](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/agent.py#L156-L161) · [agent.py · L175–186](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/agent.py#L175-L186) |

### 一次 episode 结束与整个作业退出

| 对象 | 时机与清理归属 | 固定提交源码 |
| --- | --- | --- |
| Agent 子进程及后代 | 活跃执行时间预算耗尽时，runner 的 `_expire_timeout` 请求终止进程。显式 `terminate_and_join` 请求终止并等待任务退出；supervisor 收割后代，对仍存活的进程逐级发送终止信号。 | [时限触发](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/agentic/runner/ipc.py#L554-L562) · [终止并等待](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/agentic/runner/ipc.py#L418-L439) · [后代进程回收](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/agentic/runner/ipc.py#L994-L1025) |
| ReTool 的 `SandboxClient` | 有 client 时，`run_episode` 在 `finally` 中调用 `client.close()`。此版本的方法体只有 `pass`，所以走到这行时没有发出销毁沙箱或停止服务的请求。 | [episode 的 finally](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/agent.py#L156-L161) · [client.close 的实现](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/sandbox.py#L82-L88) |
| 工具服务 | 自建服务由示例训练入口持有，随作业退出其 `tool_service()` 上下文并按所选 backend 收尾。显式传入 `SANDBOX_FUSION_URL` 时走 `nullcontext`，该外部服务保留给其所有者管理。 | [自建与外部服务的选择](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/train.py#L20-L43) · [backend 上下文](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/tool_service.py#L102-L112) |

**证据边界。** 进程由 Relax 管理，这个配方中的工具选择和消息回填由示例持有。`SandboxClient.execute` 是服务调用入口，后端隔离策略要沿所配置服务另行核查。

**原仓验证入口。** [Agent 进程的 HTTP 契约及基础设施错误 · L234–257](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/tests/cpu/examples/retool_agentic/test_integration.py#L234-L257)。本次为静态核查。
