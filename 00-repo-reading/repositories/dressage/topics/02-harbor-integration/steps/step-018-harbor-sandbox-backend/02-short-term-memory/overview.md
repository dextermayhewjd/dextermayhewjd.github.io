# Step 018 · 函数索引

| 函数 | 阅读位置 |
|---|---|
| [EnvironmentFactory.create_environment_from_config](functions/harbor/environments/factory.py/EnvironmentFactory.create_environment_from_config.md) | Harbor v0.25.0；当前看外部类的选择与返回 |
| [import_class](functions/harbor/utils/import_path.py/import_class.md) | 配置字符串 → 类对象；返回工厂构造实例 |
| [Trial._start_agent_environment](functions/harbor/trial/trial.py/Trial._start_agent_environment.md) | Step 013 调取；本轮沿 Agent Sandbox 示例理解启动完成条件 |
| [AgentSandboxEnvironment.start](functions/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py/AgentSandboxEnvironment.start.md) | [3.1] 取得沙箱句柄并绑定 Pod 通道，供操作与回收使用 |
| [OracleAgent.run](functions/harbor/agents/oracle.py/OracleAgent.run.md) | [3] regex-log 官方用例；看上传目标与执行命令使用的环境 |
| [AgentSandboxEnvironment.stop](functions/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py/AgentSandboxEnvironment.stop.md) | [3.2] 取回 start 保存的句柄，按 delete 保留或释放本次 Claim |
| [AsyncSandbox.terminate](functions/clients/python/agentic-sandbox-client/k8s_agent_sandbox/async_sandbox.py/AsyncSandbox.terminate.md) | [3.2] 从 stop 的③下钻，沿 Claim 名字追到 SDK 删除请求并返回 |
