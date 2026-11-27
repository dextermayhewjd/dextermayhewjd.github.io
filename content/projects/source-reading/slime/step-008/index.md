---
title: "008 · Harness 启动 CLI 与等待返回"
weight: 9
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

- **整体目标**：理解 Coding Agent / Coding RL 的运行流程。
- **本步问题**：已就绪的沙箱与任务参数怎样变成一次 CLI 运行，执行结果怎样返回调用方？
- **阅读范围**：沿 Claude Code 的正常路径，接清运行上下文、CLI 配置、启动命令与环境变量、执行和等待；HTTP 接收留在 Step 009。

### 2. 指挥官函数

- **整体位置**：Step 007 已准备好工作区和题目；现在从 [_generate:287](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L283-L298) 的 `await harness.run(...)` 进入运行阶段。
- **本步指挥官**：[BaseHarness.run:81–104](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/common.py#L81-L104)。本轮采用的 `ClaudeCodeHarness` 继承这个方法，具体配置与启动由自身实现。
- **选择理由**：它串联用户准备、上下文、配置和启动等待，能够从同一个入口跟住参数传递及返回结果。

### 3. 给出真正干活的核心骨架

#### 3.1 继承整体骨架，定位第 4 项

沿用 `evaluation=False` 的正常路径。以下为教学裁剪：省略多数参数、检查、日志、追踪、超时和失败包装，保留真实顺序及沙箱使用边界。

```python
adapter.open_session(...)  # 1. Step 005：登记会话
async with boot_agent_sandbox(...) as sb:  # 2. Step 006：沙箱与 CLI 就绪
    baseline = await swe.prepare_workspace(...)  # 3. Step 007：准备工作区，保存初始基准
    agent_exit_code = await harness.run(...)  # 4. 本步：启动 CLI，等待执行结果
    # CLI 运行期间，通过 HTTP 进入 Adapter 的模型请求流程
    agent_metrics = await harness.collect_metrics(...)  # Step 002：收集统计
    diff_text = await swe.git_diff(...)  # 5. 用 baseline 提取补丁

reward, applied_cleanly = await swe.run_evaluation(...)  # 6. Step 003：独立评测
samples = await adapter.finish_session(...)  # 7. Step 004：导出样本
...  # 返回前的结果处理及最终会话清理
return samples
```

本步在 `agent_exit_code` 交回 `_generate:287` 处停止。统计、补丁提取、评测和样本导出只保留位置。

#### 3.2 接住已有输入，展开本地编排

- **执行环境**：`sb` 和 `workdir=md["workdir"]` 来自前面的准备；本轮沿用已就绪的 Sunabako 沙箱。`baseline` 保留在外层供后续比较，没有传入 Harness。
- **模型请求的去向**：`adapter_url` 和 `session_id` 来自前序服务与会话登记，和 `workdir` 一起收进本地 `HarnessContext`。
- **任务与预算**：调用方传入 `prompt=swe.SWE_PROMPT` 和 `time_budget_sec=CONFIG.agent_time_budget_sec`。默认提示要求 CLI 读取题目文件；预算交给下层等待逻辑。

完整实参见 [_generate:287–294](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L287-L294)。下面是 `BaseHarness.run` 的四项主体，调用参数按 scope 约定省略：

```python
await _sandbox.ensure_agent_user(...)  # 97：复用账号与目录准备
ctx = HarnessContext(...)  # 98–102：收拢本地运行上下文
await self.write_config(...)  # 103：准备 CLI 所需的配置文件
return await self.launch_and_wait(...)  # 104：启动、等待并交回结果
```

本例的 `self.write_config` 进入 `ClaudeCodeHarness:57–84`；`self.launch_and_wait` 进入 `86–109`。先接清 `ctx → 配置文件` 与 `prompt / ctx → cmd / env`，再跟住 `run_agent → exec_and_wait` 的执行与等待。`ctx` 是本地对象，命令和环境变量供执行沙箱中的 CLI 使用。

#### 3.3 阅读导航与停止位置

先定位 `run` 的四项主体，重点进入决定启动命令与请求地址的 `launch_and_wait`；输入不清楚时回查对应前置，再返回主线。按函数分轮接续，每轮最多向下追两层。

| 阅读位置与入口 | 看清什么 | 返回或继续位置 |
| --- | --- | --- |
| 入口 [BaseHarness.run](#card-baseharness-run) | 跟随沙箱、工作目录、会话编号与请求地址。 | 按①–④准备并运行 CLI。 |
| ① [ensure_agent_user · 准备运行账号](#card-ensure_agent_user) | 复用已有账号，按后端处理目录并配置 Git。[本版源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/sandbox.py#L409-L420) | 回到 `run:98` 创建运行上下文。 |
| ② [HarnessContext · 收拢运行参数](#card-harnesscontext) | 将工作目录、会话编号与服务地址保存在同一个本地对象中。 | 在 `103–104` 将上下文传给配置与启动方法。 |
| ③ [write_config · 配置 CLI 与事件钩子](#card-claudecodeharness-write_config) | 写入钩子脚本和 CLI 设置。 | 配置就绪后回到 `run:104`。 |
| ④ [launch_and_wait · 组装命令与环境](#card-claudecodeharness-launch_and_wait) | 将任务提示、请求地址和编号交给 CLI，安排 PID 和等待。 | 在 `109` 进入执行器。 |
| ④.1 [run_agent · 交给沙箱执行](#card-run_agent) | 准备输出目录，以 `agent` 身份委托下层执行。 | 下层完成后仅取出退出码。 |
| ④.2 [exec_and_wait · 后台启动](#card-exec_and_wait) | 写入启动脚本，清理旧状态并启动进程。 | 在 `156` 开始等待完成文件。 |
| ④.3 [轮询完成文件并取得退出状态](#card-exec-marker) | 每五秒读完成文件，预算耗尽时返回超时码。[源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/sandbox.py#L79-L96) | 退出状态经 `run_agent` 和 Harness 交回 `_generate:287`。 |
| 运行期间 [BaseAdapter._run_turn · 处理模型请求](#card-baseadapter-_run_turn) | CLI 可以在任务结束前向 Adapter 发送多次请求。 | 每次响应回到 CLI，Harness 继续等待整项任务。 |

**等待期间的交互**：CLI 可以多次经 HTTP 请求 Adapter，模型回复回到 CLI 后继续任务。接收路由与请求处理由 [Step 009](/projects/source-reading/slime/step-009/)接续，本步只保留地址、会话标识及发生时机。

**停止条件**：能串起“已有环境与参数 → 配置 → 命令和环境变量 → 启动与等待 → 执行结果返回”。正常完成时得到 CLI 退出码；等待预算耗尽也可能返回超时码，不能据此认定所有后台活动已停止。完整恢复、SDK 传输和 CLI 工具内部实现继续按需深入。

### 版本说明

- **主线可复用**：`BaseHarness.run`、`run_agent`、`exec_and_wait` 的函数体与 `2f231865` 相同；调用者已使用当前 `harness` 实例，并接回 `baseline` 和统计收集。
- **需要校准的实现**：`write_config` 增加 hook 配置；`launch_and_wait` 增加统计、PID 与等待包装；`_await_done_marker` 从执行 Shell 查询改为 `sb.read_file`。因此 `exec_and_wait` 本体未变不等于它依赖的等待行为也未变。

{{< step-reading-panes overviewCalls="_generate" stage="4. 本步" tables="0" flow="slime/topics/01-coding-agent-rl/steps/step-008-harness-communication" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-baseharness-run"><code>BaseHarness.run</code></summary>

[`slime/agent/harness/common.py`](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/harness/common.py#L81-L104)

**使用场合**　`generate` 已取得可用的执行沙箱、准备好工作区并登记会话，现在通过选中的 Harness 启动 Agent。当前对象是 `ClaudeCodeHarness`，它继承本方法。

**具体内容**　确认运行用户，组合 `workdir`、`session_id` 与 `adapter_url` 为 `HarnessContext`；调用具体实现写 CLI 配置，再交出上下文、提示和时间预算，等待并返回 CLI 的退出码。

**本场景的输入与输出**

沿用 Step 6 的 auth0-python 工作目录；编号、地址和时间预算采用教学构造，不代表实际部署值。假定该 `sid` 已登记、地址可达，CLI 最终正常退出，未运行真实沙箱。

**输入：已有对象与五项运行参数。**

```python
# self：ClaudeCodeHarness；sb：已就绪的本地 E2BSandbox 对象
workdir = "/workspace/auth0-python"
session_id = "sid-demo"
adapter_url = "http://adapter-host:18001"
time_budget_sec = 300
prompt = swe.SWE_PROMPT
```

`prompt` 使用源码的任务提示：要求 CLI 读取当前目录的 `PROBLEM_STATEMENT.md`、修改源文件并验证，最后输出总结退出。具体题目已在远端文件中；函数接到的 `sb` 是访问该环境的本地对象。

**输出：CLI 的退出码；以下 0 是教学场景的假定结果。**

```python
agent_exit_code = 0  # int；不包含模型回复文本、token 或代码 diff
```

- 用户准备与 CLI 配置写入作用于原来的远端沙箱，随后具体实现启动 CLI。
- 模型回复在 CLI 运行期间经 HTTP 交给 CLI；本方法不会直接收到每轮回复作为自己的返回值。
- CLI 整体结束后，本方法把退出码交给 `generate:205`；下一行主业务操作是 213 行的 `swe.git_diff`。非零退出码也可能返回；异常则向外传播。

**1. 运行参数 → 共同上下文（97–102）**

```python
await _sandbox.ensure_agent_user(sb, workdir)
ctx = HarnessContext(
    workdir=workdir,
    session_id=session_id,
    adapter_url=adapter_url,
)
```

- **复用已有环境**：`ensure_agent_user` 接到同一个 `sb` 和工作目录，正常返回后继续；这里没有申请另一个沙箱。
- **组合传参材料**：`ctx` 保存工作目录、会话编号和 Adapter 地址；`model_label` 使用类定义的默认值 `"slime-actor"`。
- **保留其他实参**：`sb`、`prompt` 和 `time_budget_sec` 不在 `ctx` 中，后面仍作为独立参数交给启动方法。创建 `ctx` 本身不发送网络请求。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| ensure_agent_user（本步调取）：用户和目录准备 | 正常返回 `None` 后组合 `ctx`，继续 103 行 |
| HarnessContext 类卡片：构造与四个字段 | 得到本地 `ctx` 对象，继续 103 行，将它与 `sb` 交给 `write_config` |

**2. 上下文与提示 → 具体 CLI 运行 → 退出码（103–104）**

```python
await self.write_config(sb, ctx)
return await self.launch_and_wait(sb, ctx, prompt, time_budget_sec)
```

- **调用具体配置实现**：当前进入 `ClaudeCodeHarness.write_config`，通过沙箱接口写入 Claude 的初始化与权限确认配置；正常返回后才启动 CLI。
- **交给具体启动实现**：`ClaudeCodeHarness.launch_and_wait` 把 `prompt` 放进命令，把地址与会话编号放进环境变量，再委派实际启动和等待。这些内部实现见子卡。
- **等待整次运行**：104 行在下层返回退出码后直接交回调用方；期间 CLI 与 Adapter 的交互独立发生。`run` 没有普通函数调用直接跳到 `_run_turn`。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| ClaudeCodeHarness.write_config：将初始化配置写入远端文件 | 返回 `None`，继续本函数 104 行 |
| ClaudeCodeHarness.launch_and_wait：命令、环境变量与启动等待 | 接住退出码，直接返回 `generate:205` |

</details>

<details>
<summary id="card-ensure_agent_user"><code>ensure_agent_user</code></summary>

本步沿用 Sunabako 后端。`ensure_agent_user` 仍会准备账号和 Git 设置，`emulates_root` 为真时跳过目录归属修改。[本步源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/sandbox.py#L409-L420)

**早期 E2B 场景**

[`slime/agent/sandbox.py`](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/sandbox.py#L390-L399)

**使用场合**　`generate` 已取得沙箱并完成工作区准备，现在进入 `BaseHarness.run`。它在第 97 行再次调用本函数，确认后续 CLI 运行需要的用户、目录归属与 Git 设置；Step 6 的 `prepare_workspace` 也使用同一函数。

**具体内容**　把 `workdir` 拼入一条组合命令，通过 `sb.exec` 以 `root` 身份执行，确保 Linux 用户 `agent` 存在，设置目录归属和 Git 安全目录配置。正常返回 `None`。

**本场景的输入与输出**

承接 BaseHarness.run 的输入示例：执行沙箱、CLI 与任务工作区已就绪，`/workspace/auth0-python` 已存在。以下变化按正常路径推导，未在真实远端执行；Step 6 的旧场景仍可从页首长期快照回查。

**输入：已有沙箱对象与工作目录。**

```python
# sb：boot_agent_sandbox 交出的 E2BSandbox 对象
workdir = "/workspace/auth0-python"
await _sandbox.ensure_agent_user(sb, workdir)
```

本次调用处的 `_sandbox` 是 `sandbox.py` 模块的别名；Step 6 将同一模块称为 `agent_sandbox`。`agent` 则是沙箱操作系统里的用户名。

| 名称 | 在本次调用中的含义 |
| --- | --- |
| `Sandbox` | 参数类型所约定的沙箱接口；本函数只需要其中的 `exec` 能力 |
| `sb` | 已有的本地 `E2BSandbox` 对象，通过它操作此前创建的远端沙箱 |
| `sb.exec(...)` | 本例进入 `E2BSandbox.exec`，把命令提交到对应的远端沙箱执行 |

对象与远端的关系可回查 E2BSandbox 类卡片；这里沿用已有对象。

**输出：返回 `None`，准备效果留在远端沙箱。**

**源码与上述结果的对应关系（390–399）：**

**使用场合**　`_grade_scaleswe` 已取得评测环境对象 `ev`，在应用补丁、执行测试前，先准备执行用户和工作目录权限。

**具体内容**　将 `workdir` 拼入一条组合命令，通过传入对象的 `exec` 以 root 身份执行，确保 `agent` 用户存在，设置目录归属和 Git 安全目录配置。成功后返回 `None`。

**本场景的输入与输出**

承接 E2BSandbox.__aenter__ 的教学场景，假定镜像中的 `/workspace/repo` 已存在。以下环境变化按成功路径推导，未在真实远端执行。

**输入：已有沙箱对象与工作目录。**

```python
# ev：上一张卡片返回的 E2BSandbox 对象；传入后由形参 sb 引用。
workdir = "/workspace/repo"
```

**参数 `sb: Sandbox` 中的协议关系：**

| 名称 | 在本次调用中的含义 |
| --- | --- |
| `Sandbox` | 约定沙箱应提供的接口，包括 `exec`、文件读写、进入和退出等；本函数只使用其中的 `exec` |
| `sb` | 引用传入的 `ev`；本例实际对象的类型仍为 `E2BSandbox` |
| `sb.exec(...)` | 调用该对象提供的方法，本例执行 `E2BSandbox.exec` |

- `sb: Sandbox` 表达对参数能力的要求；进入本函数时直接使用已有对象。`Sandbox.exec` 的协议声明用于说明接口，具体执行体在 `E2BSandbox.exec` 中。
- 调用处的 `agent_sandbox` 是 `sandbox.py` 模块的别名，用于定位这里的 `ensure_agent_user` 函数。

**成功后的输出与环境变化：**

**本函数怎样使用 `exec`（第 390–399 行）：**

</details>

<details>
<summary id="card-claudecodeharness-launch_and_wait"><code>ClaudeCodeHarness.launch_and_wait</code></summary>

[`slime/agent/harness/claude_code.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/claude_code.py#L86-L109)

**使用场合**　`BaseHarness.run` 已准备好账号和 `ctx`，前一步也写好 CLI 配置，现在把任务交给当前 Claude Code Harness 启动。

**具体内容**　从提示与上下文组装 `cmd/env`，给命令加上统计初始化、CLI PID 和等待包装，再委派 `run_agent` 执行，等待并返回结果。

**本场景的输入与输出**

沿用 Step 002 的教学参数，继续操作已经准备好的 `sb`。目录、编号和地址用于说明字段关系，未启动真实 CLI；与前面 auth0-python 的题目数据分开。

```python
ctx = HarnessContext(
    workdir="/workspace/repo",
    session_id="sid-demo",
    adapter_url="http://adapter-host:18001",
)  # model_label 默认是 "slime-actor"
prompt = swe.SWE_PROMPT
time_budget_sec = 300
```

`sb` 提供执行环境，`ctx` 保存目录与连接信息，`prompt` 是任务提示，`time_budget_sec` 是等待预算。当前例子不设置额外命令参数或环境覆盖。

本函数交回一个整数执行结果；正常完成时是 CLI 退出码，下层等待预算耗尽时也可能返回超时码。`cmd` 和 `env` 是中间材料：前者说明启动什么，后者把 Adapter 地址、会话编号等交给 CLI。它们在这里组装，经下层执行后才产生文件与进程变化。

**先看整体图：本地准备、沙箱运行、模型服务怎样接起来**

双线框是 `launch_and_wait` 自身的职责；其余框帮助解释输入最终在哪里使用、结果从哪里回来。图中的模型往返发生在 CLI 运行期间。

```text
╔══════════════════════════════════════════════════════════════════════════════════════════════╗
║ A. 本函数直接职责：Slime / Python 中的 launch_and_wait（86–109）                             ║
╠══════════════════════════════════════════════════════════════════════════════════════════════╣
║ 输入：sb、ctx、prompt、time_budget_sec                                                       ║
║ ① prompt → cmd；ctx 的地址、会话编号、模型标签 → env                                         ║
║ ② 给 cmd 加入：统计清零 → 后台启动 CLI → 保存 PID → wait                                     ║
║ ③ await run_agent(sb, start_cmd=cmd, env=env, ...)                                           ║
║ 等待返回整数结果，再交给 BaseHarness.run                                                     ║
║ 这里组装的是字符串和字典；命令的效果在下层执行时产生                                         ║
╚══════════════════════════════════════════════════════════════════════════════════════════════╝
                   │                                                 ▲
                   │ 下交 cmd / env 等材料                           │ 上返 exit_code
                   ▼                                                 │
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ B. 同一 Slime 进程中的下层：run_agent → exec_and_wait                                        │
├──────────────────────────────────────────────────────────────────────────────────────────────┤
│ 准备 .harness 输出目录，将命令写成启动脚本                                                   │
│ 通过 sb 启动脚本，读取完成文件，取得执行结果                                                 │
│ exec_and_wait 返回 (exit_code, output)，run_agent 只交回 exit_code                           │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
                   │                                                 ▲
                   │ 通过 sb 提交并启动                              │ 读取完成文件
                   ▼                                                 │
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ C. 执行沙箱：启动脚本与独立的 Claude Code CLI                                                │
├──────────────────────────────────────────────────────────────────────────────────────────────┤
│ 实际执行 cmd：清零 compaction.json → 启动 CLI → 写 cli.pid → wait                            │
│ CLI 读取题目和 env；需要模型回复时发出 HTTP 请求                                             │
│ CLI 接收回复后继续工具操作、修改工作区，可能发起下一轮请求                                   │
│ 压缩由 CLI 完成；hook 记录次数，触限时按 PID 发送停止信号                                    │
│ CLI 结束 → wait 返回 → 外层启动脚本写入完成文件                                              │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
                   │                                                 ▲
                   │ HTTP 请求                                       │ 模型回复
                   ▼                                                 │
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ D. 模型请求路径：已有 Adapter 与 SGLang 服务                                                 │
├──────────────────────────────────────────────────────────────────────────────────────────────┤
│ POST /v1/messages → Adapter 按会话编号找到配置 → SGLang 推理                                 │
│ 推理结果 → Adapter 组装协议回复 → 返回给 CLI                                                 │
│ 本区域说明协作关系，请求处理的实现属于其他函数                                               │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

下面三个阶段对应双线框中的①②③。先看本函数怎样组装与委派；遇到下层问题再沿图回查。

<strong id="card-launch-command" tabindex="-1">1. 把 prompt 和 ctx 变成 cmd、env（87–99）</strong>

```python
cmd = f"/usr/local/bin/claude -p {shlex.quote(prompt)} {self.launch_flags}"
extra = os.environ.get(self.extra_args_env, "").strip()
if extra:
    cmd = f"{cmd} {extra}"
env = {
    "ANTHROPIC_BASE_URL": ctx.adapter_url,
    "ANTHROPIC_AUTH_TOKEN": ctx.session_id,
    "ANTHROPIC_MODEL": ctx.model_label,
    **self.static_env,
}
extra_envs = os.environ.get(self.extra_envs_env, "").strip()
if extra_envs:
    env.update(json.loads(extra_envs))
```

- `prompt` 放进 `claude -p` 命令；`self.launch_flags` 提供运行开关。`shlex.quote` 保留提示作为一个命令参数。
- `ctx.adapter_url`、`ctx.session_id` 和 `ctx.model_label` 进入三个 `ANTHROPIC_*` 字段；CLI 后续读取这些环境变量，再向 Adapter 发送模型请求。
- 两个可选配置分别追加命令参数、覆盖环境变量；本例不触发它们。此时已经有启动材料，CLI 仍未在这一段 Python 赋值中启动。

<strong id="card-launch-wait" tabindex="-1">2. 给启动命令加上统计、PID 和等待（100–108）</strong>

这一段继续修改 `cmd` 字符串。等它在沙箱中执行时，顺序才是：清零统计 → 用 `&` 启动 CLI → 用 `$!` 取该进程 PID → 写入文件 → `wait` 等待这个子进程。

| 运行中使用的文件 | 在这里安排的作用 |
| --- | --- |
| `.harness/compaction.json` | 启动前写入零值，之后由已注册的 hook 更新压缩计数 |
| `.harness/cli.pid` | 记录这次 CLI 的进程编号，供压缩触限时定位停止对象 |

**PID 是当前进程的系统编号。** 它回答“正在运行的是哪个进程”，与软件版本和 Git 快照无关。`wait` 等待这个子进程结束，外层启动脚本随后才能继续记录退出状态。

**3. 交给 run_agent，等待并返回执行结果（109）**

```python
return await run_agent(sb, workdir=ctx.workdir, start_cmd=cmd, env=env, time_budget_sec=time_budget_sec)
```

`sb`、工作目录、完整命令、环境变量和预算一起交给下层。`run_agent` 先准备输出目录，`exec_and_wait` 再写启动脚本、启动并读取完成文件；两者在同一个 Slime 进程中编排沙箱操作。

等待期间，CLI 可以反复请求模型、执行工具和修改工作区。等下层取得结果，本函数将整数原样返回 `BaseHarness.run:104`，再回到 `_generate:287` 的 `agent_exit_code`。

| 需要继续查看时 | 读完回到哪里 |
| --- | --- |
| [run_agent 的当前源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/common.py#L111-L126) · 本步已有卡片 | 返回本函数的 109 行，随后交回 `run:104` |
| [exec_and_wait 与完成标记](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/sandbox.py#L79-L162) · 本步已有卡片 | 结果先交回 `run_agent:115`，再逐层返回 |

</details>

<details>
<summary id="card-harnesscontext"><code>HarnessContext</code></summary>

[`slime/agent/harness/common.py`](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/harness/common.py#L42-L54)

**使用场合**　`BaseHarness.run` 已接到沙箱和运行参数，完成用户准备后，将后续配置与启动所需的共同信息组合起来。当前采用 `ClaudeCodeHarness`。

**具体内容**　`HarnessContext(...)` 创建一个本地对象，保存 `workdir`、`session_id`、`adapter_url`，并使用默认的 `model_label="slime-actor"`。调用方将对象命名为 `ctx`，传给后面的配置与启动方法。

**本场景的输入与输出**

沿用 BaseHarness.run 的输入示例：工作目录为 `/workspace/auth0-python`，编号与地址是教学构造值。以下只验证本地对象的构造，不请求该地址。

**输入：三个已有的字符串参数。**

```python
ctx = HarnessContext(
    workdir="/workspace/auth0-python",
    session_id="sid-demo",
    adapter_url="http://adapter-host:18001",
)
```

**输出：一个 HarnessContext 实例，由局部变量 ctx 引用。**

| 对象中的字段 | 本例读取结果 | 在当前 Claude Code 场景中的用途 |
| --- | --- | --- |
| `ctx.workdir` | `"/workspace/auth0-python"` | 后续交给 `run_agent`，指定命令的工作目录 |
| `ctx.session_id` | `"sid-demo"` | 后续放入 `ANTHROPIC_AUTH_TOKEN`，携带已有的会话编号 |
| `ctx.adapter_url` | `"http://adapter-host:18001"` | 后续放入 `ANTHROPIC_BASE_URL`，指定 CLI 请求的 Adapter 地址 |
| `ctx.model_label` | `"slime-actor"` | 后续放入 `ANTHROPIC_MODEL`；是传给 CLI 的模型名称标签 |

**类定义怎样对应这个结果（42–54）**

仅省略源码中的说明文字，完整字段如下：

```python
@dataclass(frozen=True)
class HarnessContext:
    workdir: str
    session_id: str
    adapter_url: str
    model_label: str = "slime-actor"
```

- **类与实例**：`HarnessContext` 是类名；`HarnessContext(...)` 创建一个实例；`ctx` 是引用这个实例的局部变量名，后续通过 `ctx.workdir` 等属性取值。
- **构造与默认值**：`@dataclass` 生成初始化方法，本类没有另一个手写的 `__init__` 要追。调用处传入前三项，第四项使用默认值。
- **冻结字段**：`frozen=True` 防止创建后用普通赋值意外改写字段；例如 `ctx.session_id = "another-session"` 会抛出 `FrozenInstanceError`。语言依据见补充参考。
- **本步数据边界**：`ctx` 保存已有的编号与地址；这次构造不会申请沙箱、登记新会话或发起 HTTP 请求。`sb`、`prompt`、`time_budget_sec` 仍由 `run` 作为独立参数传下去。

**构造后交给谁（103–104）**

- `self.write_config(sb, ctx)` 收到这个对象。当前 `ClaudeCodeHarness.write_config:44–55` 的函数体没有读取 `ctx`，只向沙箱写入 CLI 初始化配置；不能仅凭参数表就认为它使用了全部字段。
- `self.launch_and_wait(sb, ctx, prompt, time_budget_sec)` 继续接收同一个对象。当前实现的 62–65 行读取编号、地址和模型标签，放进 `env`；71 行读取工作目录并交给 `run_agent`。这里先知道字段去向，实际启动留在对应函数中展开。
- `model_label` 不负责加载或切换模型。类说明明确指出：它是 CLI 使用的名称标签，Slime Adapter 服务的是上游 SGLang 已加载的模型。

读完返回 BaseHarness.run 的 **103 行**，下一处是 `write_config(sb, ctx)`。

</details>

<details>
<summary id="card-claudecodeharness-write_config"><code>ClaudeCodeHarness.write_config</code></summary>

本步的 `18868a79` 使用 `ctx.workdir` 组装钩子目录，将脚本放入沙箱，并把 `PreCompact`、`PostCompact` 的处理命令写入 CLI 设置。事件发生时由 CLI 执行脚本。[本步源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/claude_code.py#L57-L84) · [本版配置示例](/projects/source-reading/slime/step-002/#card-claudecodeharness-write_config)

**早期版本的两项配置**

[`slime/agent/harness/claude_code.py`](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/harness/claude_code.py#L44-L55)

**具体内容**　把“已完成首次引导”和“已接受绕过权限确认模式”两项状态转成 JSON，嵌入一条 shell 命令，通过 `sb.exec` 写进远端的两个配置文件，并设置归属为 `agent`。正常返回 `None`；当前实现没有读取 `ctx`。

**本场景的输入与输出**

**输入：已有沙箱 `sb` 和本次运行上下文 `ctx`。**

```python
# self：ClaudeCodeHarness
# sb：已安装 CLI、完成用户准备的 E2BSandbox 本地操作对象
# ctx：上一段创建的 HarnessContext；此实现接收它，但不读取字段
await self.write_config(sb, ctx)
```

`ctx` 沿用上一张类卡片的实例。这次写入的配置是函数内固定的两项，不从 `ctx` 的地址、编号或目录生成。

**输出：正常返回 `None`，配置写入效果留在远端沙箱。**

下面展示正常执行后的预期内容，JSON 为便于阅读换行；没有实际写入远端：

```json
{
  "hasCompletedOnboarding": true,
  "bypassPermissionsModeAccepted": true
}
```

- 相同 JSON 写入 `/home/agent/.claude.json` 和 `/home/agent/.claude/settings.json`；命令直接写入这些文件，不合并旧 JSON。
- 按源码的配置意图，第一项记录首次引导已完成，第二项记录已接受绕过权限确认模式。
- `/home/agent/.claude` 及其内容、`/home/agent/.claude.json` 的属主和属组设为 `agent:agent`，供随后以 `agent` 身份运行的 CLI 使用。

**本地配置 → 远端文件（44–55）**

以下保留完整执行语句，仅省略函数的说明字符串：

```python
async def write_config(self, sb: Sandbox, ctx: HarnessContext) -> None:
    settings = json.dumps({"hasCompletedOnboarding": True, "bypassPermissionsModeAccepted": True})
    await sb.exec(
        "mkdir -p /home/agent/.claude && "
        f"echo {shlex.quote(settings)} "
        "| tee /home/agent/.claude.json /home/agent/.claude/settings.json > /dev/null && "
        "chown -R agent:agent /home/agent/.claude /home/agent/.claude.json",
        user="root",
        check=True,
        timeout=60,
    )
```

- **组织内容**：`json.dumps` 在 Slime 一侧生成 JSON 字符串；`shlex.quote` 将它作为一个完整的 shell 参数嵌入命令。
- **提交命令**：`sb.exec` 将包含 JSON 的命令提交到已有沙箱，以 `root` 身份执行。这里传的是写入命令及其中的配置文本，未把整个 `ctx` 对象发送给 CLI。
- **写入文件**：先创建 `.claude` 目录，再由 `echo ... | tee ...` 将相同文本写进两个文件；`> /dev/null` 丢弃 `tee` 额外输出到标准输出的内容，不影响文件写入。
- **准备归属**：随后 `chown` 设置文件归属。`check=True` 要求检查执行结果，`timeout=60` 是命令的超时参数；失败会向调用方传播异常。
- **返回主线**：本函数没有保存 `exec` 的返回结果，正常结束返回 `None`；回到 `run:104`，随后才调用 `launch_and_wait`。

“无需人工确认”在这里指预先写入这两项状态。后续启动命令另外带有 `-p`、任务 `prompt` 和 `--permission-mode bypassPermissions`；任务提示仍由程序提供。因此，本函数只是自动运行所需的配置准备，不能单凭它推断整次任务无需其他条件即可完成。

</details>

<details>
<summary id="card-run_agent"><code>run_agent</code></summary>

[`slime/agent/harness/common.py`](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/harness/common.py#L107-L122)

**使用场合**　具体 Harness（如 `ClaudeCodeHarness.launch_and_wait`）已把特定提示词和环境变量组装为 `start_cmd` 与 `env`，现在调用公共函数 `run_agent` 负责在沙箱中真正拉起 Agent 并等待其执行结束。

**具体内容**　在沙箱的工作目录下用 `root` 权限创建元数据目录 `.harness` 并修改归属为 `agent:agent`；随后以 `agent` 用户身份委派 `exec_and_wait`，将输出流重定向至 `trajectory.jsonl`，脱机运行并等待其结束，直接返回整数退出码。

**本场景的输入与输出**

接住 ClaudeCodeHarness.launch_and_wait 组装好的材料：工作目录为 auth0-python，命令与环境为构造值，假定沙箱已就绪、最终执行成功返回退出码 0。没有运行真实命令。

**输入：沙箱对象、工作目录、启动命令、环境变量字典与超时预算。**

```python
# sb：原来的 E2BSandbox 对象
workdir = "/workspace/auth0-python"
start_cmd = "/usr/local/bin/claude -p '请阅读并解决题目...' --permission-mode bypassPermissions"
env = {
    "ANTHROPIC_BASE_URL": "http://adapter-host:18001",
    "ANTHROPIC_AUTH_TOKEN": "sid-demo",
    "ANTHROPIC_MODEL": "slime-actor",
}
time_budget_sec = 300
```

**输出：返回 `int` 退出码；教学场景假定为 0。**

```python
exit_code = 0  # int；表示远端 Agent CLI 整体运行的进程退出码
```

**1. 准备元数据目录并赋权（109–110）**

```python
meta_dir = f"{workdir}/.harness"
await sb.exec(f"mkdir -p {meta_dir} && chown agent:agent {meta_dir}", user="root", check=True, timeout=30)
```

- **统一元数据归档路径**：在具体题目的工作目录下创建 `.harness` 隐藏目录，用于隔离存放本次 Agent 运行的轨迹日志（`trajectory.jsonl`）。
- **特权准备与权限切换**：使用 `user="root"` 确保目录创建成功，并通过 `chown agent:agent` 将该目录的所有权移交给普通用户 `agent`，为接下来以非特权用户运行 CLI 提供写入权限。

**2. 降权委派 exec_and_wait 脱机执行并返回退出码（111–122）**

```python
exit_code, _ = await exec_and_wait(
    sb,
    cmd=start_cmd,
    user="agent",
    env=env,
    workdir=workdir,
    out_file=f"{meta_dir}/trajectory.jsonl",
    time_budget_sec=time_budget_sec,
    tag="run",
    want_output=False,
)
return exit_code
```

- **降权执行**：指定 `user="agent"`，不以 root 身份运行商业 Agent CLI，符合沙箱安全规范。
- **输出重定向与脱机运行**：将命令标准输出与错误重定向到 `meta_dir/trajectory.jsonl`，设置标签 `tag="run"`。`want_output=False` 表明主流程不需要在 Python 内存中完整缓冲命令行的大段字符串输出，只关注进程结束状态。
- **挂起等待整次运行**：`await exec_and_wait` 会在沙箱中通过后台脱机进程运行 `cmd` 并轮询退出标记，直到 CLI 结束或超时。本函数接住 `exit_code` 原样返回给父函数。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| exec_and_wait，82–145：脱机脚本生成、后台启动与完成标记轮询 | 取得 `(exit_code, _)`，接住退出码并直接返回调用方 |

</details>

<details>
<summary id="card-exec_and_wait"><code>exec_and_wait</code></summary>

[`slime/agent/sandbox.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/sandbox.py#L99-L162)

**使用场合（通用长任务基础设施）**　`exec_and_wait` 是 Slime 沙箱底层（`sandbox.py`）提供的**通用脱机长任务执行基础设施**，其职责远超出单个 `run_agent`：
   - **工具安装阶段（Step 5）**：`install_npm_cli` 委托它在沙箱安装 Node/CLI，指定 `want_output=True` 捕获安装日志，配合外层重试循环；
   - **Agent 运行阶段（Step 7 当前场景）**：`run_agent` 委托它以 `user="agent"` 运行外部 CLI，重定向输出到 `trajectory.jsonl`，设置 `want_output=False` 防止内存膨胀；
   - **其他耗时任务**：未来评测、环境构建等任何无法承受 HTTP/2 网关长连接超时断开的重量级任务。

**具体内容**　- 生成带退出码捕获的 shell 启动脚本（`launcher_body = ... echo $? > {done_file}`）；
   - 执行短 RPC 清理旧状态，使用 `setsid bash {launcher} ... &` 完全脱机后台拉起；
   - 启动 `_await_done_marker` 循环，每隔 5 秒通过 `sb.read_file` 读取完成文件；文件缺失或内容为空时继续等待，直到读到退出码或超时；
   - 支持 `want_output` 控制输出全量返回还是通过 `tail -c 512` 仅截取尾部错误，返回 `(exit_code, output)` 二元组。

**本场景的输入与输出**

接住 run_agent 的启动参数：以 `agent` 用户身份运行 Claude Code CLI，并将输出定向到 `.harness/trajectory.jsonl`。

**输入：沙箱对象、待执行命令、超时预算、标签、用户、环境变量、工作目录与输出文件。**

```python
# sb: E2BSandbox 对象
cmd = "/usr/local/bin/claude -p '...' --permission-mode bypassPermissions"
time_budget_sec = 300
tag = "run"
user = "agent"
env = {"ANTHROPIC_BASE_URL": "http://adapter:18001", "ANTHROPIC_AUTH_TOKEN": "sid-demo"}
workdir = "/workspace/auth0-python"
out_file = "/workspace/auth0-python/.harness/trajectory.jsonl"
want_output = False
```

**输出：退出码与输出字符串的二元组 `tuple[int, str]`。**

```python
exit_code = 0  # int
output = ""    # str (因 want_output=False 且 exit_code==0，返回空串避免内存膨胀)
```

**架构与执行流程**

<strong id="card-exec-launcher" tabindex="-1">1. 组装 launcher 脚本与清理旧状态（124–145）</strong>

- **脚本捕获退出码**：`launcher_body` 结尾追加 `echo $? > {done_file}`，确保被执行进程退出时其退出状态一定落盘。
- **清理隔离**：先清理上一次 invocation 留存的锁和标记，避免复用旧的残留状态。

**2. 脱机执行与幂等防护（146–155）**

```python
await sb.exec(
    f"chmod +x {launcher}; "
    f"mkdir {lock_dir} 2>/dev/null || exit 0; "
    f"setsid bash {launcher} < /dev/null > {out_file} 2>&1 &",
    user=user,
    env=env,
    timeout=30,
    check=True,
    idempotent=True,
)
```

- **`setsid` 脱钩**：创建新的会话，断开进程与原控制终端的所有联系；
- **重定向守护**：`< /dev/null > {out_file} 2>&1 &` 将标准输入脱钩、输出打到轨迹文件并置入后台；
- **启动与等待分开**：该 RPC 负责触发后台启动，返回后主机中的 Slime 仍会读取完成文件，等待结果或达到预算；“脱机”不表示主机已退出整个流程。

<strong id="card-exec-marker" tabindex="-1">3. 轮询完成文件（156；_await_done_marker:79–96）</strong>

```python
async def _await_done_marker(sb: Sandbox, done_file: str, *, user: str, time_budget_sec: int) -> int:
    deadline = time.time() + time_budget_sec
    while time.time() < deadline:
        await asyncio.sleep(5)
        try:
            out = await sb.read_file(done_file, user=user)
        except FileNotFoundError:
            continue
        if (out or "").strip():
            return int(out.strip())
    return EXIT_TIME_BUDGET_EXCEEDED  # -1
```

- **读取结果**：文件缺失时捕获 `FileNotFoundError`，内容为空也继续等待；读到非空文本后转成整数退出码。到达等待期限时返回 `-1`。
- **读取的作用与边界**：用短文件读取持续检查完成状态，源码也将这些读取用于后端保活。其他读取异常仍可向上传播；超时返回没有在此停止后台进程。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| run_agent，111–126：上层调用入口（本步） | 拿到 `exit_code`，返回给上游 `launch_and_wait` |
| install_npm_cli，82–100：上层调用入口（Step 5） | 拿到 `(exit_code, last_log)`，判断重试或进入下一步 |

</details>

<details>
<summary id="card-baseadapter-_run_turn"><code>BaseAdapter._run_turn</code></summary>

[`slime/agent/adapters/common.py`](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/adapters/common.py#L318-L393)

**使用场合**　Claude CLI 已发出一次模型请求，Anthropic Adapter 的 HTTP 路由把它交给继承自 `BaseAdapter` 的 `_run_turn`。这里处理本次请求并维护本轮轨迹；外层 Harness 仍在等待 CLI 整体结束。

**具体内容**　把一个 `request` 关联到会话，组织消息转换、模板编码、模型生成和输出解析；把同一轮结果分别交给 HTTP 响应与轨迹记录，并维护本次请求的在途登记。转换和协议组装由具体 Adapter 实现，模型调用、解析及树的写入由各自的子函数完成。

**本场景的输入与输出**

本函数接收的是 aiohttp 的 `request`。请求到达前已登记路由；请求到达后，aiohttp 根据方法与路径把 `request` 传进来，第 325 行才由 `await request.json()` 得到 `body`。下面用 `body = {...}` 展示请求内容，不表示调用方直接传入了这个字典。来路见接收入口说明。

教学构造，沿用正常、非流式、纯文本场景：下游本次生成“你好。”并正常结束。会话允许继续生成，所需服务已就绪；没有实际运行 CLI 或模型，具体 token ID、logprob 和计数未取得。

**输入**：显式参数是 aiohttp 提供的 `request`，携带下面的请求头与 JSON 正文。`self` 在本场景中是已配置 tokenizer、模型服务地址和轨迹管理器的 `AnthropicAdapter`，本例会话已存在。

```python
# Input：POST /v1/messages 的请求内容
headers = {"Authorization": "Bearer sid-demo"}
body = {
    "model": "slime-actor",
    "system": "你是代码助手。",
    "messages": [{"role": "user", "content": "只回答：你好。"}],
    "tools": [],
    "max_tokens": 128,
    "stream": False,
}
```

本例请求头未要求 `text/event-stream`，正文的 `stream` 为 `False`，因此使用普通响应分支。

**输出与状态变化**：函数返回值只有 `response`，轨迹与请求登记保存在对象状态中。

| 结果 | 本场景的具体内容 | 交到哪里 |
| --- | --- | --- |
| 返回值 `response` | `aiohttp.web.Response`，状态 `200`；JSON 正文中 `content = [{"type": "text", "text": "你好。"}]`，`stop_reason = "end_turn"`，`usage` 保存输入、输出 token 数 | 返回给 aiohttp，由它向 CLI 发送普通响应 |
| 本轮轨迹 | 输入为 `translated`，回复消息为 `{"role": "assistant", "content": "你好。"}`，另有 `turn` 保存 token ID、生成 token 的 logprob、结束原因及解析标记 | `manager.record_turn` 写入该 `sid` 的消息树 |
| 请求登记 | 处理期间登记当前 Task，进入处理主体后的退出移除它 | 更新 `self.inflight[sid]`，保留已存的轨迹 |

**函数内部怎样完成这次处理**

下面三段共同解释一次 `_run_turn` 调用，统一按“代码块 → 分条逻辑说明 → 子函数跳转表”阅读。代码摘自 `common.py`，保留顺序与所示调用的实参；`...` 标出省略的检查、登记、异常或调试代码，各段不是独立可运行程序。已清楚子函数职责时继续读本页；需要实现细节时从段下链接进入，读完回到该段。子卡保留各自的工具调用样例，本页始终使用“你好。”场景。

**1. 请求内容 → 模型输入（325–342）**

```python
body = await request.json()                              # 325：取得请求正文
self._preprocess_body(body)
sid = self._session_id(request, body)                     # 327：归属哪个会话
...  # 检查会话；取 tok = self.tokenizer 与会话 s；登记当前请求
translated, tools_schema = self._translate(body)          # 341：统一消息和工具定义
prompt_ids = _render_token_ids(                          # 342：套模板并编码
    translated, tok, tools=tools_schema, add_generation_prompt=True
)
```

- **`request` → `body`：读取并预处理正文。** 从 HTTP 请求取得 JSON，按当前 Adapter 的协议预处理后交给后续转换。
- **`sid` → 会话 `s`：确定请求归属。** 取得会话标识后，检查会话并准备 tokenizer、会话配置与请求登记；`s` 在下一段生成时使用。
- **`body` → `translated`、`tools_schema`：转换消息和工具定义。** 两份结果一起交给模板编码。
- **`translated`、`tools_schema` 与 `tok` → `prompt_ids`：准备模型输入。** 套用模板，得到模型接收的 `list[int]`。
- **保留中间数据：供后续解析与记录。** `translated` 还要用于记录输入，`tools_schema` 还要用于解析输出中的工具调用；编码后并没有丢弃它们。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| _translate：消息历史和工具定义怎样转换 | 接住 `translated`、`tools_schema`，交给模板编码 |
| _render_token_ids：模板如何接收两份数据 | 接住 `prompt_ids`，进入下面的模型生成 |

**2. 模型生成记录 → 可交付的回复材料（344–354）**

```python
turn = await call_sglang_generate(prompt_ids, s, body, adapter=self, session_id=sid)  # 344
raw_output = tok.decode(turn.output_ids, skip_special_tokens=False) if turn.output_ids else ""
parsed = parse_model_output(                            # 347–352：拆出文本、思考和工具调用
    raw_output,
    tools_schema=tools_schema,
    tool_parser_name=self.tool_parser,
    reasoning_parser_name=self.reasoning_parser,
)
reply = self._build_reply(parsed, turn.finish_reason, translated, tools_schema)       # 353
turn = dataclasses.replace(turn, ill_formed=parsed.ill_formed)                         # 354
```

- **`turn`：保存生成事实。** 包含 `prompt_ids`、`output_ids`、`output_log_probs`、`finish_reason` 和 `ill_formed`。
- **`turn.output_ids` → `raw_output`：解码。** 将输出 token 还原为字符串，供下一步解析。
- **`raw_output` → `parsed`：解析。** 得到可以组织回复的结构化内容；本例文本是“你好。”，没有工具调用。
- **`parsed` → `reply`：组装回复材料。** 提供协议材料 `wire` 与内部消息 `manager_message`，供下一段分别用于响应和记录。
- **`parsed.ill_formed` → 更新后的 `turn`：补齐格式标记。** `dataclasses.replace` 创建新的 `TurnRecord`，只替换 `ill_formed`，其余字段保留；本例值仍为 `False`。更新后的 `turn` 留给后面的轨迹记录。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| call_sglang_generate：请求模型并形成 `TurnRecord` | 用 `turn.output_ids` 解码，其余生成数据继续保留 |
| tok.decode：token 如何还原为字符串 | 将 `raw_output` 交给解析器 |
| parse_model_output：字符串如何拆成结构化内容 | 将 `parsed` 交给回复组装，并读取格式标记 |
| _build_reply：解析结果如何适配当前协议 | 接住 `reply`，进入响应与轨迹记录 |

**3. 同一轮结果 → 协议响应与内部轨迹（356–393）**

```python
response = await self._respond(request, body, reply, in_tok, out_tok, stream)  # 363
...  # 省略响应断开/取消的处理，以及正常路径上的调试回调（376–382）
self.manager.record_turn(                               # 384–390：保存同一轮的内部材料
    sid,
    turn=turn,
    prompt_messages=translated,
    response_message=reply.manager_message,
    metadata={"sid": sid},
)
return response                                         # 391：返回前仍会执行 finally 清理
```

- **响应前准备：得到 `in_tok`、`out_tok` 与 `stream`。** 第 356–357 行先计算 `len(prompt_ids)`、`len(turn.output_ids)`，再结合正文 `stream` 和请求头 `Accept` 决定响应模式，本例为 `False`。对应源码与参数用途仍见 _respond 的输入说明。
- **`reply` → `response`：组织协议响应。** `_respond` 使用 `reply.wire`、token 数和响应模式构造响应；本例普通分支返回响应对象，流式分支在内部写出事件。`turn` 本身不作为 `_respond` 的实参。
- **`translated`、`reply.manager_message` 与 `turn` → manager：保存轨迹。** 正常路径在 `_respond` 返回后，经过调试回调，再将输入消息、内部回复与 token 记录交给 `record_turn`。`response` 不作为树节点传入。
- **`response` → aiohttp：返回本次响应。** 普通分支由 aiohttp 在 handler 返回后发送；前面取得响应对象不能证明 CLI 已收到它。
- **异常退出：后续记录不会执行。** 若在响应处因断开或取消退出，就不会执行后面的 `record_turn`。
- **离开处理主体：清理请求登记。** 正常返回前或异常退出时执行 `finally`，移除当前请求的在途登记；具体状态变化见下方折叠说明。

| 需要展开时进入 | 本次交接及返回后的位置 |
| --- | --- |
| _respond：协议材料怎样形成 HTTP 响应 | 内部读取 `reply.wire`，结合 token 数与模式返回 `response`；正常返回后继续记录轨迹 |
| TrajectoryManager.record_turn：材料怎样写入消息树 | 接收 `translated`、`reply.manager_message` 和 `turn`，更新 manager，返回 `None`；随后返回上面已取得的 `response` |

**本函数的边界**：

- **共同流程**：负责组织一次请求、传递中间结果、响应后记录与退出清理。
- **协议实现**：`self._translate`、`self._build_reply`、`self._respond` 等钩子使用当前具体 Adapter 的实现；本例始终是同一个 `AnthropicAdapter`。
- **函数之外**：工具执行、CLI 决定是否继续，以及整次会话的评估与导出由外部流程负责。

本步读哪些函数由 scope定位；本页及相关函数读完后，用 task flow回顾本 scope 内的整体配合。

</details>

{{< reading-card-navigation >}}
