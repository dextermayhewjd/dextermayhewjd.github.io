# 外部 Agent Harness / 沙箱 / 工具环境 · 设计取舍总图

[专题导航](../README.md) · [还没看过具体代码？先读工作原理](../agent-sandbox-harness-mechanism.md) · [机制对照](../../README.md) · [阅读清单 #1](../../../current-reading-list.md#reading-1)

给定一道任务和模型入口，设计任何 RL 框架的 Agent 执行层，本质上都是在拨动下面 **3 个互相独立的开关**。

---

## 1. 一图看懂：设计 Agent Harness 只需做 3 个选择题

```text
                ┌──────────────────────────────────────────────┐
                │  目标：给定一道任务 + 模型入口，跑完交回结果  │
                └───────────────────────┬──────────────────────┘
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ 【开关 1 · 谁驱动多轮循环？】（拿到工具结果 "4" 后，谁决定发下一轮？）         │
│                                                                              │
│  [A] RL 框架自己跑循环                  ──► verl (ToolAgentLoop)             │
│  [B] 外部 CLI/脚本/SDK 跑循环 + 接入口  ──► Slime · Relax · AReaL            │
│  [C] 沙箱 CLI + 反向传球包成 env.step   ──► ROLL (anti_call_llm)             │
│  [D] 整次委托外部执行层（内层可再套 B） ──► Miles/SkyRL→Harbor               │
│                                            NeMo-RL→Gym · Prime-RL→verifiers  │
└───────────────────────────────────────┬──────────────────────────────────────┘
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ 【开关 2 · 沙箱框住什么？何时清理？】（下一轮还要不要读改过的文件？）          │
│                                                                              │
│  [A] 工具级沙箱（只跑单次代码 RPC）     ──► verl 教程 · Relax ReTool         │
│      └─ 清理：每次调用完释工具对象/客户端（≠ 远端容器已销毁）                 │
│                                                                              │
│  [B] 工作区级沙箱（Agent + 仓库同住）   ──► Slime · Harbor · ROLL (ROCK)     │
│      └─ 清理：须先取工作区产物（如 Slime 先取 diff），最后再删容器            │
└───────────────────────────────────────┬──────────────────────────────────────┘
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ 【开关 3 · 轨迹从哪取？多早交回 rollout？】（执行器返回时）                    │
│                                                                              │
│  ▸ 轨迹出口（怎么拿到各轮 token）：                                           │
│    [A] 执行器只交结果/目录，轨迹去代理会话另取 ──► Slime（Miles 适配函数只交  │
│                                                    任务元数据与 trial_dir，   │
│                                                    不含逐轮 token）           │
│    [B] 执行器返回对象直接自带逐轮 token        ──► verl · SkyRL              │
│                                                                              │
│  ▸ 交付时机（与上面自由组合）：                                               │
│    [T1] 题完一次交（常规）          ──► Slime · verl · Miles · SkyRL         │
│    [T2] 谁先完先交（提批量吞吐）    ──► NeMo-RL（按完成行流式 + rowidx）     │
│    [T3] 题中推事件（在线监控排障）  ──► Prime-RL（on_trace 发 trace delta）  │
└───────────────────────────────────────┬──────────────────────────────────────┘
                                        ▼
                ┌──────────────────────────────────────────────┐
                │  交付：任务结果 + 模型轨迹 ──► 交回 rollout   │
                └──────────────────────────────────────────────┘
```

```text
运行时只记住两个不同的“返回”：
  rollout ──任务──► Agent 循环 ◄──(tool call / 观察 "4"：单轮返回，任务继续)──► 工具 / 工作区
                        ├── 运行中：事件 / delta ┄┄► 调用方（Prime-RL 等）
                        └── 停止：执行结果 ────────► rollout（任务返回，再按开关 3 取轨迹）
```

---

## 2. 三个代表组合：Slime、verl、SkyRL

| 框架（固定版本） | 开关组合 | ① 谁驱动循环 | ② 沙箱与清理时机 | ③ 执行器返回与轨迹出口 |
| :--- | :---: | :--- | :--- | :--- |
| **[Slime](../reports/slime.md)** (`540ea919`) | `1B + 2B + 3A/T1` | 沙箱内 Claude CLI 自己发起下一轮请求 | 工作区级：CLI 退出 → 先取 `git diff` → 离箱 `__aexit__` 删环境（模型轨迹在沙箱外 Adapter 独立存活） | `harness.run()` 返回退出码；评估 diff 得 reward 后，从 Adapter 会话取轨迹拼出 `samples` |
| **[verl](../reports/verl.md)** (`1d367a4f`) | `1A + 2A + 3B/T1` | 框架内 `ToolAgentLoop` 调工具并写回 `role="tool"` | 工具级（教程 `SandboxTool`）：`finally` 释放客户端工具对象，远端容器寿命归 `sandbox_fusion_url` 服务端 | `run()` 结束直接返回含 prompt/response IDs 和 mask 的 `AgentLoopOutput` |
| **[SkyRL](../reports/skyrl.md) → [Harbor](../reports/harbor.md#skyrl-version)** (`87d19653`) | `1D + 2B + 3B/T1` | 外包给 Harbor `Trial.run()` 托管所选 Agent | 工作区级：SkyRL `finally` 关自身模型 session；Harbor 在 Trial 内按配置停止环境 | 从 `TrialResult.agent_result.rollout_details` 直接取逐轮 token，并按 `[0, 0, 1]` 展开为逐 turn 训练条目 |

> **为什么一定要看第三行 SkyRL？** 它直接证明 3 道开关彼此独立——即使像 SkyRL 这样把整个循环与沙箱都外包给 Harbor，依然可以从执行器返回对象里直接拿回逐轮训练 token，不必受限于单一路径。

---

## 3. 九仓与 Harbor 全景速查

<details>
<summary>展开九仓 + Harbor 固定版本全景对照（10 份报告入口）</summary>

| 仓库（固定版本） | 开关 1 · 循环与接入 | 开关 2 · 沙箱与清理归属 | 开关 3 · 返回字段与交付时机 |
| :--- | :--- | :--- | :--- |
| **[Slime](../reports/slime.md)** (`540ea919`) | 外部 Claude CLI + `AnthropicAdapter` | 工作区级：先取 `git_diff`，再 `sb.__aexit__` | 双通道：出口交退出码/diff，Adapter `finish_session` 交 `samples`（T1 题完交） |
| **[verl](../reports/verl.md)** (`1d367a4f`) | 框架内 `ToolAgentLoop` | 工具级：`finally` 调 `BaseTool.release`；远端容器归服务端 | 单通道：直接交 `AgentLoopOutput`（T1 题完交） |
| **[Miles](../reports/miles.md)** (`8e419cc7`) | 委托 Harbor `Trial`（内层可配 CLI 代理） | 工作区级：Miles 超时映射 `TimeLimitExceeded`；Harbor fork `finally._finalize()` 停环境（受 `asyncio.shield` 保护） | `harbor_agent_function.run` 返回 `reward / exit_status / eval_report / agent_metrics / trial_dir`，不含逐轮 token（T1 题完交） |
| **[SkyRL](../reports/skyrl.md)** (`87d19653`) | 委托 Harbor `Trial`（锁定 `v0.14.0`） | 工作区级：SkyRL `finally` 关模型 session；Harbor 停环境 | 单通道：强校验 `rollout_details` 含 `completion_token_ids` 并展开末轮计分 `[0,0,1]`（T1 题完交） |
| **[Relax](../reports/relax.md)** (`7ab2134b`) | runner 子进程 + 仓内透明 ReTool 脚本 | 工具级：runner 管子进程组；`client.close()` 为空实现 `pass`；自建服务由外层 `tool_service()` 收尾，外部服务走 `nullcontext` | 元数据发布到 `RELAX_OUTPUT_JSON`，工具回包在脚本内入 messages（T1 题完交） |
| **[AReaL](../reports/areal.md)** (`298412a4`) | OpenAI SDK `model_provider` / v2 Agent Service | 显式关闭或异常/shutdown 回收 Claude SDK client（Daytona 属另一配置路径） | workflow 导带奖励 `interactions` / Service 发事件与摘要（T1 / 运行中事件） |
| **[ROLL](../reports/roll.md)** (`581046ab`) | `RockTBNativeEnv` + `anti_call_llm` 控制反转 | 工作区级 ROCK 沙箱：非 debug 路径在 `close()` 调 `stop_sandbox()` | 每次 `step` 交 observation / reward / terminated / truncated / info（逐轮 step） |
| **[NeMo-RL](../reports/nemo-rl.md)** (`5e012b45`) | `RolloutManager` 委托 `NeMo Gym` actor | 流结束关异步生成器；停整组 Gym 服务走 `shutdown()` | 返回任务行结果（`rowidx` 归位，末条附批次耗时）（T2 按完成行流式交） |
| **[Prime-RL](../reports/prime-rl.md)** (`0c846e03`) | `EnvWorker` 委托 `verifiers` (`run_slot`) | `finally` 释本地 `request_id → slot` 映射；远端沙箱看具体 verifiers 环境 | 结束交 `episode head`（可附完整 `record`）（T3 题中推 `trace delta`） |
| **[Harbor](../reports/harbor.md)** (`v0.25.0` 等) | 九仓外受托执行层：`Trial.run()` 调所选 Agent | 持有 `Environment`，`finally` 按 `config.environment.delete` 停止 | 统一返回 `TrialResult`，由 Miles / SkyRL 按各自需求读取不同字段（T1 题完交） |

</details>

---

## 4. 排障三问与下钻入口

1. **发出 `call` 后迟迟没有下一轮？** 先按开关 1 定位断点——`verl` 查 `_call_tool` 与状态机终止条件；`Slime` 查 Adapter 回包与 CLI 下一轮 HTTP 请求；`ROLL` 查 `anti_call_llm` 与 `fetch_agent_request`。[详细对照 → 分水岭一](loop-control-and-model-routing.md)
2. **看到 `close / release / finish_session`，究竟关了哪个对象？** 工具请求、客户端工具实例（如 Relax 空 `close()`）、模型 session、Agent 进程、沙箱容器/服务各有寿命与负责人；工作区级沙箱关箱前必须先取产物。[详细对照 → 分水岭二](sandbox-scope-and-lifecycle.md)
3. **已有 `reward` 分数，训练却没拿到样本？** 先分清通道——双通道查代理会话收尾（Slime），单通道查返回对象 token 字段（SkyRL `completion_token_ids`），流式查收到的是“整行完成”还是“中途进展”。[详细对照 → 分水岭三](rollout-results-and-trace-delivery.md)

- **相邻专题衔接**：[两轮教学场景](../../../scenarios/trajectory-management/README.md#harness-and-tools) · [TITO 连续轨迹](../../tito-token-continuity/README.md) · [自动化评估](../../../current-reading-list.md#reading-14) · [Transfer Queue 缓冲交付](../../transfer-queue/README.md)
- **证据边界**：本总图所有归类均来自上述 10 份报告所列固定提交的静态源码核查；同一框架不同入口或版本可能切换开关组合。
