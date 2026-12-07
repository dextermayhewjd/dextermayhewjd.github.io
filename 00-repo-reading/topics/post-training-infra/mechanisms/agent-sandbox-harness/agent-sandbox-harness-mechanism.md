# Agent Harness · 工具返回以后，谁推进下一轮？

[专题导航](README.md) · [设计取舍总图](implementations/README.md)

假设模型要求执行 `print(2 + 2)`，工具输出 `4`。**沿着这个 `4` 看：谁收到它，谁把它交给模型，谁决定再跑一轮？** 等整项任务结束，再看外层调用方拿到了什么。Slime 和 verl 都能跑通这件事，关键交接发生在不同的位置。

## 0. 机制简单介绍

**模型提出工具调用后，谁安排执行、接回结果，并用它推进下一轮模型调用？**

假设模型要求运行 `print(2 + 2)`。工具执行代码后得到 `4`，但模型要等到下一轮请求带回这个结果，才能据此继续回答。Slime 的 Coding Agent 示例由沙箱内的 Claude CLI 推进对话；verl 的 SandboxTool 示例把代码送到远端沙箱执行，由框架侧的 ToolAgentLoop 推进对话。

### 先看两件事：一次工具调用怎样返回，返回以后谁推进对话？

#### 图一 · 谁把代码交给工具执行，执行结果回到谁手里？

```text
Slime · 沙箱内
  Claude CLI  ── 调用工具执行 print(2 + 2) ──► 工具
  Claude CLI  ◄────────── 工具结果 "4" ───────┘

verl · 框架侧                                    远端沙箱
  SandboxTool ── HTTP 请求：print(2 + 2) ──────► 执行代码，打印 4
  SandboxTool ◄── HTTP 响应：stdout 字段为 "4" ─┘
       └─ 将 "4" 包成 ToolResponse(text="4")
```

顺着上面的箭头看代码送到哪里，再顺着下面的箭头看结果回到谁手里。Slime 的工具把 `4` 交回沙箱内的 CLI。verl 的远端沙箱把程序打印的文字放进响应的 `stdout` 字段，框架侧的 SandboxTool 取出 `"4"`，包装成 ToolResponse。到这里，两边都完成了一次工具调用。

#### 图二 · 接到这个 `4` 以后，谁发起下一轮模型请求？

```text
Slime   Claude CLI 手里的 "4"
          └─ CLI 写入 tool_result ──► 发出下一轮请求 ──► Adapter → SGLang

verl    SandboxTool 交出的 ToolResponse(text="4")
          └─ ToolAgentLoop 追加 role="tool" 消息 ──► 发出下一轮请求 ──► 模型服务
```

接着图一的终点读。Slime 中，收到工具结果和发起下一轮请求的是同一个 Claude CLI。verl 中间多一次交接：SandboxTool 交出结果，ToolAgentLoop 把它写进对话，再请求模型。带着这个区别进入 §1 和 §2 的完整泳道图，就能看清内部循环正在推进时，外层 rollout 或 worker 在等谁返回。

<a id="slime-walkthrough"></a>

## 1. Slime：rollout 等一次 CLI，CLI 在沙箱里推进多轮

在 Slime 的 Coding Agent 示例里，rollout 准备任务工作区，通过 Harness 在沙箱里启动 Claude CLI。CLI 的模型请求发往沙箱外的 Adapter，由 Adapter 调 SGLang 并按会话记录生成。图中 `4` 是单轮工具观察，`diff_text` 是整项修代码任务留下的文件改动。

```text
rollout / _generate          task sandbox: CLI + workspace       Adapter / SGLang
        |                                  |                            |
        |-- open_session(sid) ----------------------------------------->|
        |-- prepare_workspace() ---------->|                            |
        |-- harness.run(sb, ...) --------->| start Claude CLI           |
        |                                  |                            |
        |   awaiting CLI exit              |-- messages --------------->|
        |                                  |<-- reply: tool_use --------|
        |                                  |   tool returns "4" to CLI  |
        |                                  |-- messages + tool_result ->|
        |                                  |<-- next model reply -------|
        |<-- agent_exit_code --------------| CLI exits                  |
        |-- swe.git_diff(sb, ...) -------->| workspace still exists     |
        |<-- diff_text --------------------|                            |
        |   leave sandbox context          x                            |
        |                                                               |
        |   evaluate(diff_text) -> reward                               |
        |-- finish_session(sid, reward) ------------------------------->|
        |<-- samples ---------------------------------------------------|
```

**看左边的等待。** `await harness.run(...)` 还没返回时，CLI 已经可以拿到 `4`，把它放进下一轮请求，再问模型。等 `harness.run()` 真正返回，rollout 收到的是 **CLI 退出码**。

**看中间的 `x`。** CLI 退出后，rollout 仍需要工作区来取 diff。取完补丁才退出沙箱上下文、触发清理。图中最下面的 `samples` 来自沙箱外的 Adapter 会话，此时工作区可以已经释放。[Slime 的执行与收尾](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L281-L336)

<details>
<summary>CLI 已经退出，为什么还能取 diff？展开看源码缩进</summary>

下面裁剪了正常训练路径，省略追踪、指标和部分参数，保留沙箱上下文的作用域。

```python
async with boot_agent_sandbox(...) as sb:
    baseline = await swe.prepare_workspace(sb, md["workdir"], md)
    agent_exit_code = await harness.run(sb, ...)
    diff_text = await swe.git_diff(sb, md["workdir"], baseline)

reward, applied_cleanly = await swe.run_evaluation(
    md, diff_text=diff_text, timeout_sec=CONFIG.eval_timeout_sec, trace=base_sample
)
samples = await adapter.finish_session(session_id, base_sample=base_sample, reward=float(reward))
```

`git_diff` 需要 `sb`，所以位于块内。评估器需要的是已取出的 `diff_text`，所以可以在块外运行。

</details>

## 2. verl：Loop 在框架里，一段代码被送到远端沙箱

上一张图站在中间的是沙箱里的 Claude CLI。这一张站在中间的是框架侧的 `ToolAgentLoop`。在 verl 的 `SandboxTool` 教程配方里，它**向左请求模型，向右提交待执行代码**。外层 worker 等待整段 `agent_loop.run()` 完成。

```text
Model server             framework: ToolAgentLoop + SandboxTool        Remote sandbox
     |                                   |                                   |
     |<-- generate(prompt_ids, ...) -----|                                   |
     |--- output with tool call -------->|                                   |
     |                                   | extract_tool_calls(...)           |
     |                                   | _call_tool -> SandboxTool.execute |
     |                                   |                                   |
     |                                   |-- POST sandbox_fusion_url ------->|
     |                                   |   {"code": "print(2 + 2)"}        | execute
     |                                   |<-- stdout: "4", stderr: "" -------|
     |                                   |                                   |
     |                                   | build ToolResponse(text="4")      |
     |                                   | release(instance_id)              |
     |                                   | append role="tool" message        |
     |<-- generate(updated input) -------|                                   |
     |--- next model output ------------>|                                   |
     |                                   |                                   |
     |                     loop ends: AgentLoopOutput -> worker              |
```

**把两张图中 `4` 后面的第一步对齐。** Slime 的 CLI 收到工具观察，带着它发出下一次 HTTP 请求。verl 的 `SandboxTool` 收到远端输出，将它包装成 `ToolResponse`；框架里的 Loop 把文本追加为 `role="tool"` 消息，再进入下一轮生成。[远端代码执行与输出](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/examples/tutorial/agent_loop_get_started/sandbox.py#L28-L45) · [工具消息回填](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L343-L352)

**再看这张图里的 `release`。** 这里释放的是本次调用创建的 `BaseTool` 实例。Loop 可以继续生成，远端容器的寿命由沙箱服务管理。等整个 Loop 结束，worker 才拿到包含 prompt IDs、response IDs 和 mask 的 `AgentLoopOutput`。[工具实例收尾](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L476-L496) · [最终输出构造](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L182-L209)

## 3. 从两根关键箭头进入源码

**Slime 的 `harness.run()` 怎样真的把 CLI 启动起来？** 沿这条调用链可以找到启动命令、给 CLI 注入的模型入口，以及退出码返回的位置。

```text
_generate()
  -> BaseHarness.run(sb, ...)
     -> ClaudeCodeHarness.launch_and_wait(...)
        |  sets ANTHROPIC_BASE_URL and ANTHROPIC_AUTH_TOKEN
        -> run_agent(...)
           -> exec_and_wait(...) -> exit_code
```

[Harness 公共启动流程](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/harness/common.py#L91-L126) · [Claude CLI 的环境变量与启动命令](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/harness/claude_code.py#L86-L109)

**verl 的 `tool.execute()` 在哪一行跨进远端沙箱？** `_call_tool` 找到工具，`SandboxTool.execute` 取出并处理代码，真正发出 HTTP 请求的是 `code_interpreter` 中的 `session.post`。

```text
ToolAgentLoop.run()
  -> _handle_processing_tools_state()
     -> _call_tool(...)
        -> SandboxTool.execute(instance_id, parameters, ...)
           -> code_interpreter(code)
              -> session.post(self.config.get("sandbox_fusion_url"),
                              json={"code": code})
```

[Loop 分派工具调用](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L310-L321) · [SandboxTool 执行与回包](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/examples/tutorial/agent_loop_get_started/sandbox.py#L28-L69)

**换到陌生框架时，先找两个接收者：工具观察交给谁，整项任务的结果又交给谁。** 找到这两处，再打开外层返回对象，看轨迹在哪里取。SkyRL 就给出了第三种组合：它让 Harbor 执行整次 Trial，却能直接从 `TrialResult.agent_result.rollout_details` 读取逐轮记录。[SkyRL 的实际返回字段](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L420-L436) · [继续比较架构取舍](implementations/README.md)

以上调用关系依据 Slime `540ea919` 和 verl `1d367a4f` 的静态源码；`print(2 + 2) → 4` 用于对齐两张图的观察位置。
