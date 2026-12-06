# 分水岭一 · 工具返回 4 之后，谁来发起下一轮？

[专题导航](../README.md) · [下一道：沙箱隔离范围](sandbox-scope-and-lifecycle.md)

## 1. 一句话核心矛盾

- **沿用外部 Agent 自带的循环（如 Claude CLI）**：工具返回 `4` 后，由 CLI 自己决定要不要再问模型、问什么。RL 框架能看到发来的请求，但“下一步怎么走”的规则在 CLI 手里。
- **让每一轮决策经过框架自己的循环（如 verl 的 `ToolAgentLoop`）**：框架解析工具调用、执行工具、把 `4` 写回消息，再决定是否继续生成。要限制工具并发、转换错误、改停止条件，都在这个 Python 状态机里改。

各框架在 `#1` 上的不同做法，都是围绕“**这一步归谁决定**”长出来的。

---

## 2. 一张图看懂「循环住在哪、控制权怎么接回来」

有两个尺度，可以同时出现：**单轮模型请求怎样往返**（A、B1、B2），以及**整项任务交给谁运行**（B3）。Miles 就是例子：外层等待 Harbor 的 `trial.run()`，内层又给 Claude Code 配置模型服务入口。

```text
【路线 A · 循环在 RL 框架内（verl）】
  ┌─ RL 框架进程（ToolAgentLoop）────────────────────────┐
  │  生成 ──► 解析 tool_call ──► 调工具 ──► 拿回 "4"     │
  │   ▲                                          │       │
  │   └───────────── 拼入 messages，继续生成 ◄───┘       │
  └──────────────────────────────────────────────────────┘

【路线 B · 循环在外部进程 / SDK（框架不直接改写每轮决策）】
  ── 尺度 1：单轮请求怎样往返？ ──

  (B1) 代理转发（以 Slime 为例；Miles 内层同类）
    ┌─ 沙箱 / 子进程 ───────┐               ┌─ RL 框架 ────────┐
    │ Agent CLI（自持循环） ├───首轮请求───►│ Adapter 代理转发 ├──► SGLang
    │  │                    │◄──tool_use────┤ （记录生成）     │
    │  └─ 执行工具得 "4" ───┼─带 "4" 续发──►│ 收到下一轮请求   ├──► SGLang
    └───────────────────────┘               └──────────────────┘

  (B2) 反向传球 / 控制反转（ROLL + ROCK）
    ┌─ RL 框架（gym step）──┐               ┌─ ROCK 沙箱 ──────┐
    │ step(action)          ├──anti_call───►│ Agent CLI 跑工具 │
    │ 拿回下一轮请求        │◄─fetch_req────┤ 停住吐出下次请求 │
    └───────────────────────┘               └──────────────────┘

  ── 尺度 2：整项任务交给谁运行？（内层可再套 B1）──

  (B3) 委托独立执行层（Miles/SkyRL→Harbor · NeMo-RL→Gym · Prime-RL→verifiers）
    ┌─ RL 框架 ─────────────┐               ┌─ 外部执行层 ─────┐
    │ await trial.run()     ├───提交任务───►│ 按配置跑完循环   │
    │ 收事件 / 最终结果     │◄──delta/结果──┤ （内层可再套 B1）│
    └───────────────────────┘               └──────────────────┘
```

> B1 图中画的是 Slime 的代理转发路径。同类“外部推进循环”还包含两种具体接入方式：**Relax** 在子进程内用仓内 ReTool 脚本调用 `RELAX_BASE_URL`；**AReaL** 训练示例把 `ArealOpenAI` 交给 SDK 的 `model_provider`，由 `OpenAIRunner.run()` 推进循环，Agent Service 则由 worker 接收运行事件。

### verl 的工具观察怎样进入下一轮？

```text
GENERATING          server_manager.generate(...)
                        |
                    extract_tool_calls(...)
                        |
PROCESSING_TOOLS    _call_tool(call) -> ToolResponse(text="4")
                        |
                    add_messages -> agent_data.messages
                        |
GENERATING          generate again -> done
                        |
TERMINATED          AgentLoopOutput -> worker
```

图中的 `4` 是文本工具观察，`done` 表示模型结束回答。loop 将观察写入 `role="tool"` 消息并更新对话；长度预算允许时才回到生成状态。[工具消息构造](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L343-L352) · [回填与下一状态](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L383-L411)

---

## 3. 因果权衡：选了哪一侧，就要承担什么？

| 路线 | 换来什么 | 需要承担什么 | 代表路径（固定提交） |
| :--- | :--- | :--- | :--- |
| **A · 框架内建循环** | 每一轮的并发限制、错误转文本、截断终止都在 Python 状态机里，工程师可直接改 | tool schema、parser、上下文更新、工具生命周期与停止条件都要自己维护 | **verl**（`ToolAgentLoop`） |
| **B1 · 外部循环 + 模型入口接入** | 直接沿用 CLI、脚本或 SDK 自带的循环与工具协议，行为贴近真实产品 | 要维护模型接入层（代理转发、SDK provider 或进程通信）；外部 CLI 内部怎么调工具需看其自身日志 | **Slime**（Adapter 代理）、**Relax**（ReTool 子进程）、**AReaL**（SDK provider / Service） |
| **B2 · 外部循环 + 控制反转** | 沙箱里的 Agent 能接进传统 RL 的 `reset / step(action)` 管线 | 沙箱端要支持停住并回吐下次请求，多一套步进状态要对齐 | **ROLL**（`RockTBNativeEnv` + ROCK） |
| **B3 · 整次任务委托** | 外层提交整项任务，把启环境、装 Agent 与跑循环交给执行层；外层按接口收事件或最终结果，并清理自己持有的资源（如 SkyRL 关模型 session） | 排障要跨两层仓库与版本；训练需要的字段与事件时机要在交付契约里提前对齐 | **Miles / SkyRL → Harbor**、**NeMo-RL → Gym**、**Prime-RL → verifiers** |

### 两个立刻用得上的判断

1. **别把“独立子进程”等同于“看不见循环”（看 Relax）。** Relax 的 runner 启动独立子进程，外壳像 Slime；但子进程里的 ReTool `run_episode` 在仓内可读，工具调用和消息回填都能逐行看。**判断“谁能改下一轮”，要看持有这段决策的代码，进程位置只告诉你去哪里观察。**
2. **同样是“`call` 之后迟迟没有下一轮”，第一处要查的位置不同。**
   - **verl**：`_call_tool` 是否结束、工具消息是否追加、状态机是否因长度上限提前 `TERMINATED`。
   - **Slime**：Adapter 的首轮回复是否写回 CLI、CLI 是否还活着、带 `tool_result` 的下一次请求是否抵达 Adapter。
   - **ROLL**：`anti_call_llm` 送入的 session step 是否正确，`fetch_agent_request` 返回的是新请求、`SESSION_END` 还是失败标记。

---

## 4. 源码核查入口与证据边界

<details>
<summary>展开固定提交源码索引与证据边界（核对代码时查这里）</summary>

- **路线 A**：[verl 报告](../reports/verl.md)（`1d367a4f` · `ToolAgentLoop` 状态机与 `_call_tool`）
- **路线 B1**：[Slime 报告](../reports/slime.md)（`540ea919` · `ClaudeCodeHarness` 与 `AnthropicAdapter`）· [AReaL 报告](../reports/areal.md)（`298412a4` · OpenAI SDK 与 v2 Agent Service）· [Relax 报告](../reports/relax.md)（`7ab2134b` · runner 子进程与 ReTool 脚本）
- **路线 B2**：[ROLL 报告](../reports/roll.md)（`581046ab` · `RockTBNativeEnv.step` 与 `anti_call_llm`）
- **路线 B3**：[Harbor 报告](../reports/harbor.md) · [Miles 报告](../reports/miles.md) · [SkyRL 报告](../reports/skyrl.md) · [NeMo-RL 报告](../reports/nemo-rl.md) · [Prime-RL 报告](../reports/prime-rl.md)
- **证据边界**：以上分类只针对各报告所列的固定提交与选定配方，不代表该框架只能走其中一侧。路线可以嵌套，例如 Harbor Trial 内部仍可运行 B1 类的外部 CLI。

</details>
