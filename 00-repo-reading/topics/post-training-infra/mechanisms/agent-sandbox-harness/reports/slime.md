# Slime · 沙箱里启动 Claude CLI，退出后从工作区取 diff

[返回 #1 专题导航](../README.md) · 固定版本 [540ea919e45b](https://github.com/THUDM/slime/tree/540ea919e45b8b929198abce008a103be9cfc779)

从 SWE 样本的任务镜像、工作目录和 Agent 名称开始。这份报告看 Claude Code 路径中谁持有沙箱、谁提供模型入口，以及 rollout 在 CLI 退出后读取什么。

| 观察位置 | 调用与数据交接 | 固定提交源码 |
| --- | --- | --- |
| 选择执行者 | `_generate` 按样本选择 `_AGENTS[agent_name]` 的 Harness 类，从 Adapter 服务取得 `adapter_url`，在 `session_id` 上打开会话。缺镜像或工作目录的样本提前结束。 | [generate.py · L254–271](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L254-L271) |
| 建箱与启动 | `boot_agent_sandbox` 创建环境并安装指定 CLI。默认 provider 为 Sunabako，设置为 `e2b` 时选用 E2B。rollout 在 `async with` 范围中准备工作区，将 `sb`、会话 ID、模型入口和 prompt 交给 `harness.run`。 | [generate.py · L281–295](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L281-L295) · [建箱、安装与失败清理 · L121–139](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L121-L139) · [sandbox.py · L8–16](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/sandbox.py#L8-L16) |
| 运行的位置 | `ClaudeCodeHarness.launch_and_wait` 给 CLI 设置 `ANTHROPIC_BASE_URL` 和会话标识；`run_agent(sb, ...)` 在沙箱的工作目录启动 Agent，等待并返回退出码。 | [claude_code.py · L86–109](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/harness/claude_code.py#L86-L109) · [common.py · L111–126](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/harness/common.py#L111-L126) |
| 单轮交付 | 模型生成经过 Adapter。CLI 传来的下一轮 Anthropic 请求若含 `tool_result`，翻译层按工具调用 ID 整理结果并生成 `role="tool"` 消息。`4` 是两轮教学案例的工具观察，Slime 的这段代码可见它进入下一轮请求。 | [anthropic.py · L81–110](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/adapters/anthropic.py#L81-L110) |
| 任务交付与释放 | CLI 退出后 rollout 先收集 metrics，再用 `swe.git_diff(sb, workdir, baseline)` 取补丁。退出建箱上下文时调用 `sb.__aexit__`，后续评估消费 `diff_text`。 | [generate.py · L295–307](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L295-L307) · [generate.py · L157–165](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L157-L165) |
| 训练路径的返回值 | SWE 评估得到 reward 后，正常训练路径调用 `adapter.finish_session(session_id, base_sample=..., reward=...)`，最终返回 `samples`。工作区 diff 是评估输入，退出码记录执行情况，样本列表才是这条训练路径交回的结果。 | [会话收尾 · L325–341](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L325-L341) · [返回样本 · L358–367](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L358-L367) |

```text
boot_agent_sandbox -> harness.run(sb, ...) -> agent_exit_code
                            |
                      Claude CLI <-> Adapter
                            |
                    workspace changes
                            v
swe.git_diff -> diff_text -> swe.run_evaluation -> reward
                                                    |
                                  finish_session <--+
                                        |
                                      samples
```

**证据边界。** 可确认 CLI 的启动位置和 Adapter 接收工具结果的边界。Claude CLI 自身怎样调度某个具体工具，仍需该工具或 CLI 的执行记录。CLI 退出码、工作区 diff 和单轮观察分别由不同调用读取。

**原仓验证入口。** [启动环境与命令 · L215–247](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/tests/test_agent/test_harness.py#L215-L247)。本次为静态核查。

两轮场景采用较早的 `18868a79`，可对照[Slime 轨迹报告](../../../scenarios/trajectory-management/reports/slime.md)。
