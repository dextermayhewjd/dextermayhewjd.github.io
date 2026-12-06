# SkyRL · HarborGenerator 从 Trial 同时取出轨迹与评分

[返回 #1 专题导航](../README.md) · 固定版本 `skyrl-v0.5.0` · [87d196532420](https://github.com/skyrl-project/SkyRL/tree/87d1965324200dcfa73f57f1e58de86514f14172)

示例训练入口创建 `HarborGenerator`。SkyRL 的 Harbor 可选依赖明确固定为 `harbor[daytona,modal]==0.14.0`，该依赖版本是追执行端源码的起点。

| 观察位置 | 调用与数据交接 | 固定提交源码 |
| --- | --- | --- |
| 启用与限流 | 示例的生成器构造入口返回 `HarborGenerator`。单轨迹 `_harbor_agent_loop` 每次尝试创建独立会话，并复制 Trial 配置模板。 | [main_harbor.py · L53–61](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/examples/train_integrations/harbor/entrypoints/main_harbor.py#L53-L61) · [pyproject.toml · L248–250](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/pyproject.toml#L248-L250) |
| 提交一次任务 | 将 prompt 作为 task path，并把新的 `session_id` 交给 Agent kwargs。经 `TrialConfig.model_validate` 和 `Trial.create` 建 Trial，在 `_rate_limiter` 中 `await trial.run()`。 | [harbor_generator.py · L385–404](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L385-L404) |
| 分别读取两类字段 | 成功路径从 `verifier_result.rewards["reward"]` 取任务分数，从 `agent_result.rollout_details` 取模型各轮记录，从 metadata 读取轮数。缺少 verifier 结果或 rollout details 时会走重试或失败处理。 | [harbor_generator.py · L412–440](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L412-L440) |
| 结束会话、交回 rollout | 每次尝试的 `finally` 调 `finish_session`。成功时返回 `HarborTrajectoryOutput`；后续 `build_step_wise_generator_output` 将轨迹展开为逐 LLM 轮次的结果。 | [harbor_generator.py · L441–467](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L441-L467) · [harbor_generator.py · L64–74](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L64-L74) |

**证据边界。** 在 SkyRL 一侧能确认任务提交、会话收尾、评分和逐轮数据消费。实际 Agent 怎样调用工具，需要按传入的 Harbor task 和 Agent 配置核查。该路径与 Miles 示例共用 Trial 接口，但依赖版本和交回的字段不同。

**原仓验证入口。** [FakeTrial 模拟启动超时后重试 · L103–127](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/tests/integrations/harbor/test_trial_metrics.py#L103-L127)。本次为静态核查。

Harbor 侧的实际调用见 [Harbor v0.14.0 对照](harbor.md#skyrl-version)。
