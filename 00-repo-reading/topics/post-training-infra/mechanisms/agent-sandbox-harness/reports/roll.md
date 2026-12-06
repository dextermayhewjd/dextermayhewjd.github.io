# ROLL · ROCK 沙箱中的 Agent 与训练环境逐轮交接

[返回 #1 专题导航](../README.md) · 固定版本 `v0.4.0` · [581046abce14](https://github.com/alibaba/ROLL/tree/581046abce143e643221f8e292895c46a3b20112)

从 `agent_rollout_rock_swe.yaml` 选中的 `rock_tb_native_env` 进入。框架这一侧收到模型输出 action 后要送回沙箱，获取 Agent 的下一次请求，才能决定是否继续这一轮 episode。

| 观察位置 | 调用与数据交接 | 固定提交源码 |
| --- | --- | --- |
| 从任务创建现场 | `reset(seed)` 从 dataset 取行，读取 task ID、prompt 和沙箱镜像。示例由 agentic rollout pipeline 脚本启用 ROCK 配置。 | [run_agentic_rollout_pipeline_rock_swe.sh · L4–6](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/examples/agentic_demo/run_agentic_rollout_pipeline_rock_swe.sh#L4-L6) · [agent_rollout_rock_swe.yaml · L146–151](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/examples/agentic_demo/agent_rollout_rock_swe.yaml#L146-L151) · [rock_tb_native_env.py · L218–239](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/env/sandbox/rock_tb_native_env.py#L218-L239) |
| 启动与首轮模型请求 | `reset_agent_status` 启动配置的 Agent，调用 `fetch_agent_request` 取首个 payload，再解析 messages 和 tools。`SandboxManagerV2.start_agent` 等模型服务 ready 后将 prompt 交给 `agent_manager`；该管理器示例默认配置中可见 `iflow-cli`。 | [rock_tb_native_env.py · L472–506](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/env/sandbox/rock_tb_native_env.py#L472-L506) · [sandbox_manager_v2.py · L38–43](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/env/rock/sandbox_manager_v2.py#L38-L43) · [sandbox_manager_v2.py · L321–337](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/env/rock/sandbox_manager_v2.py#L321-L337) |
| 逐轮交接 | `step(action)` 将模型返回值封装为 `response_payload`，携带 session step 调 `fetch_agent_request`。后者经 `anti_call_llm` 与沙箱端交接，框架解析新的请求或 `SESSION_END`；交互失败会留下 failure mode。 | [sandbox_manager_v2.py · L311–318](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/env/rock/sandbox_manager_v2.py#L311-L318) · [rock_tb_native_env.py · L291–318](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/env/sandbox/rock_tb_native_env.py#L291-L318) |
| 交付与收尾 | `step` 将观察、奖励、终止/截断标志和 info 返回上层。环境另有调用沙箱测试并读取结果的入口，`close` 在普通非 debug 路径停止沙箱。 | [rock_tb_native_env.py · L342–365](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/env/sandbox/rock_tb_native_env.py#L342-L365) · [rock_tb_native_env.py · L522–530](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/env/sandbox/rock_tb_native_env.py#L522-L530) |

**证据边界。** 这一源码路径证明 ROLL 能在逐轮交换处接收请求和回送模型结果。某条命令怎样由沙箱内具体 Agent 执行，要继续核对该 Agent；同仓名为 `sandbox_tool_runner.py` 的 TODO 文件不能充当此处的调用证据。

**原仓验证入口。** [文件内的手工 step 示例（非自动化测试） · L587–603](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/env/sandbox/rock_tb_native_env.py#L587-L603)。本次为静态核查。
