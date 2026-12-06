# Harbor · Trial 如何把任务、环境和结果上下文交给 Agent

[返回 #1 专题导航](../README.md) · 固定版本 `v0.25.0` · [fdba28fc411e](https://github.com/harbor-framework/harbor/tree/fdba28fc411e47e8765420a1a063b4918fce3def)

Harbor 是 Miles 和 SkyRL 在所查路径中调用的执行层，单列在九仓之外。先用已选基准 v0.25.0 阅读一个普通 single-step Trial，再按调用方的依赖切换到对应版本。

| 观察位置 | 调用与数据交接 | 固定提交源码 |
| --- | --- | --- |
| 选择任务与执行者 | `Trial.create(config)` 载入 task 并检查配置；普通运行据 Agent 和 environment 配置分别实例化执行者及其运行环境。 | [trial.py · L469–478](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L469-L478) · [trial.py · L1332–1340](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1332-L1340) · [trial.py · L1464–1470](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1464-L1470) |
| 准备 | `Trial.run` 先 `_prepare`，普通运行继续 `_run`。环境启动后执行 `agent.setup(environment=...)`。在 single-step 路径，调用方将任务交给 `_run_agent_phase`。 | [trial.py · L601–610](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L601-L610) · [trial.py · L1853–1859](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1853-L1859) · [trial.py · L1880–1891](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1880-L1891) · [single_step.py · L72–84](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/single_step.py#L72-L84) |
| 最小运行契约 | 普通启动分支选中 `running_agent.run`，将 `instruction`、`self.agent_environment` 和 `target.agent_result` 上下文交给它，并以 timeout 约束等待。超时映射为 `AgentTimeoutError`。 | [trial.py · L752–780](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L752-L780) |
| 验证、收尾与返回 | 验证步骤等待 `verifier.verify()`。Trial 进入最终清理并返回 `self.result`；环境停止时按 `config.environment.delete` 决定删除选项。single-step 的 separate verifier 模式在验证前停止 Agent 环境，shared 模式在验证后停止。 | [SingleStepTrial._run · L37–54](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/single_step.py#L37-L54) · [trial.py · L970–981](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L970-L981) · [trial.py · L617–631](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L617-L631) · [trial.py · L2039–2051](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L2039-L2051) |

**证据边界。** Trial 的公共接口可确认谁把环境交给 Agent、谁等待验证、谁收尾。单轮工具返回值如何写入后续模型请求，需继续读该 Trial 实际实例化的 Agent 类。下游调用者的依赖版本分别列在下方。

**原仓验证入口。** [single-step 普通运行与 install-only 分支 · L151–190](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/tests/unit/test_single_step_trial.py#L151-L190)。本次为静态核查。

## 回到调用方实际选择的依赖

<a id="miles-fork"></a>

### Miles · harbor-miles-v0.20.0 分支

Miles 示例 README 指定这个分支，代码注释另给出 `53a6e92a` 作为 Agent 连接绑定的移植基准。这里固定到该提交进行对照，实际安装的分支 tip 可能不同。普通 Trial 将 instruction、environment 和结果上下文传给 Agent，随后调用 verifier 并按环境配置收尾。[Miles 的版本与结果映射](miles.md) · [移植基准说明](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L113-L117) · [执行 Agent · L464–473](https://github.com/harbor-framework/harbor/blob/53a6e92a2793633cc23d79992b52457ef85459de/src/harbor/trial/trial.py#L464-L473) · [等待 verifier · L551–556](https://github.com/harbor-framework/harbor/blob/53a6e92a2793633cc23d79992b52457ef85459de/src/harbor/trial/trial.py#L551-L556) · [停止环境 · L1211–1217](https://github.com/harbor-framework/harbor/blob/53a6e92a2793633cc23d79992b52457ef85459de/src/harbor/trial/trial.py#L1211-L1217)。

<a id="skyrl-version"></a>

### SkyRL · Harbor v0.14.0

SkyRL 的 Harbor extra 锁定到 `0.14.0`。这个 release 的普通 Trial 同样调用 `agent.run(instruction, environment, context)`，结果先写到该 Trial 的 Agent 上下文；回到 SkyRL 后由 generator 分别读取 rollout details 和 verifier reward。[SkyRL 的生成器报告](skyrl.md) · [执行 Agent · L379–388](https://github.com/harbor-framework/harbor/blob/e841b9c84aada01697f661ab3e02402d471fa4d4/src/harbor/trial/trial.py#L379-L388) · [等待 verifier · L459–464](https://github.com/harbor-framework/harbor/blob/e841b9c84aada01697f661ab3e02402d471fa4d4/src/harbor/trial/trial.py#L459-L464) · [停止环境 · L1024–1030](https://github.com/harbor-framework/harbor/blob/e841b9c84aada01697f661ab3e02402d471fa4d4/src/harbor/trial/trial.py#L1024-L1030)。
