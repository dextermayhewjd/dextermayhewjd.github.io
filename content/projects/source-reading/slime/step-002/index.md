---
title: "002 · CLI 结束后，收集运行统计与代码补丁"
weight: 3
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
- **本步问题**：CLI 结束后，怎样从执行沙箱中取得运行统计与代码补丁，并把两份结果交回主流程？
- **阅读范围**：以 Claude Code 为场景，按 `collect_metrics → git_diff` 阅读，到两份结果交回 `_generate` 为止；输入来源不清楚时再回查。

### 2. 指挥官函数

- **整体位置**：CLI 已结束，执行沙箱仍处于使用期；主流程在这里收集结果，随后进入独立评测。
- **本步指挥官**：`examples/coding_agent_rl/generate.py` 中的 `_generate`，重点看 [296–298 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L296-L298)对 `harness.collect_metrics` 和 `swe.git_diff` 的调用。
- **选择理由**：它依次组织两项读取，接住 `agent_metrics` 与 `diff_text`，再将结果交给后续处理。

### 3. 给出真正干活的核心骨架

#### 3.1 继承整体骨架，标出本步位置

以下继承 [Step 0 的整体骨架](/projects/source-reading/slime/step-000/)，是 `evaluation=False` 正常路径的教学裁剪。参数通常省略；`baseline` 与本步输入交接直接相关，因此保留。配置、入口检查、trace、异常与失败包装暂时折叠，源码中仍存在。

```python
adapter.open_session(...)                              # 登记会话
async with boot_agent_sandbox(...) as sb:                # 进入执行沙箱的使用期
    baseline = await swe.prepare_workspace(...)         # 准备工作区，取得初始 Git 树
    agent_exit_code = await harness.run(...)             # 运行 CLI，等待它结束
    # CLI 运行期间，通过 HTTP 进入 Step 1 的 _run_turn；单轮返回不等于 CLI 结束
    agent_metrics = await harness.collect_metrics(...) # 本步先读：取得运行统计
    diff_text = await swe.git_diff(sb, ..., baseline)     # 本步再读：提取代码补丁

reward, applied_cleanly = await swe.run_evaluation(...)  # 后一步：独立评测
samples = await adapter.finish_session(...)              # 轨迹与奖励交成样本
...  # 附加运行信息、处理截断状态；最终还有会话清理
return samples
```

两个读取动作都在退出执行沙箱之前完成。取得统计与补丁后，主流程离开该上下文，再进入评测；本步不展开沙箱退出内部。

#### 3.2 先对准调用对象与输入来路

| 已有材料 | 在哪里形成 | 本步先需要知道什么 |
| --- | --- | --- |
| `harness` | `generate.py:257–258` 按当前样本选取实现 | 本例是 `ClaudeCodeHarness`，因此读它的 `collect_metrics` |
| `sb`、`workdir` | 执行沙箱与本题元数据 | 两个函数都操作刚刚运行 CLI 的同一个工作区 |
| `.harness/compaction.json` | CLI 启动时初始化，运行期间由压缩 hook 更新 | `collect_metrics` 读取的统计文件；字段含义和写入来路随该函数补清 |
| `baseline` | `prepare_workspace` 在 `swe.py:209` 返回 `_repository_tree` 的结果 | CLI 开始前的工作区快照标识；与结束时的快照比较 |

文件来路参考：[Claude Code 启动初始化](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/claude_code.py#L98-L109)、[压缩 hook 配置](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/claude_code.py#L57-L75)、[工作区准备的返回](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L187-L209)。这几处先恢复输入来源，不要求一次读完调用者。

#### 3.3 局部调用骨架

下图的两个主分支按源码先后顺序执行；缩进表示各函数内部调用，不表示同时运行。每个调用完成后返回 `_generate`，再走下一行。

```text
_generate                                             generate.py:296–298
├─ 296：await harness.collect_metrics(...)
│  └─ ClaudeCodeHarness.collect_metrics                 harness/claude_code.py:111–120
│     ├─ sb.read_file(...)                             读取统计文件
│     └─ 空内容返回 {}；否则解析 JSON 并整理字段           返回 agent_metrics
│
└─ 298：await swe.git_diff(...)
   └─ git_diff                                         examples/coding_agent_rl/swe.py:265–272
      ├─ _repository_tree(...)                         取得结束时的工作区快照
      └─ sb.exec(...)                                  对比 baseline 与当前快照
                                                       返回 diff_text
```

`agent_metrics` 不传入 `git_diff`：两个调用共用沙箱，但分别形成不同的结果。后面 `diff_text` 传给评测，统计则进入样本元数据，其触限字段还参与截断状态判断。

#### 3.4 每次读哪一段，读到什么程度

①和⑤指向同一次 `collect_metrics` 调用。①先认识读取者，②–④回查统计文件的写入过程，⑤带着文件来路返回读取者，⑥再看补丁。中栏沿实际发生时间排列，并保留这些圈号供左右对照。

这张图根据本轮已经展开的问题整理，供阅读和复习时导航；箭头表示回查、返回和继续。统计来源已清楚时，可从①直接接⑥；②–④用于补齐这项输入。`claude_code.py` 中的三个方法都属于 `ClaudeCodeHarness`；它与 `compaction.py` 位于 `slime/agent/harness/`，`swe.py` 位于 `examples/coding_agent_rl/`。

```text
① 进入 collect_metrics                         claude_code.py:111–120
   要看清：已有统计文件 → agent_metrics
   疑问：这份文件是谁写好的？
    ↓ 回查写入者
② 阅读 run_hook                                compaction.py:23–68
   要看清：一次事件 → 读取旧统计、修改并写回
   疑问：谁把事件接到这个脚本？
    ↓ 回查配置
③ 阅读 write_config                            claude_code.py:57–84
   要看清：放置脚本，注册 PreCompact / PostCompact
    ↓ 补齐另一项前置：统计的初始值在哪里写入？
④ 阅读 launch_and_wait 的初始化片段            claude_code.py:103–109
   要看清：启动命令执行时，先写入零值，再启动 CLI
    ↓ 带着输入来路返回
⑤ 回到 collect_metrics                         claude_code.py:111–120
   把“初始化 → 事件更新 → 最后读取”连起来
    ↓ 继续主线，查看下一份结果
⑥ 阅读 git_diff                                swe.py:265–272
   要看清：baseline 与 current 两份工作区快照 → diff_text
   _repository_tree 暂按“取得快照标识”的接口使用
```

| 顺序与源码入口 | 本次要弄清什么 | 读完回到哪里 |
| --- | --- | --- |
| **①⑤ [ClaudeCodeHarness.collect_metrics，111–120 行](#card-claudecodeharness-collect_metrics)** | 从哪个文件读取什么内容，怎样变成三个统计字段，空内容返回什么；用文件内容与返回字典对照 | 输入来路不清楚时走②–④，再回到⑤；`_generate:296` 接住 `agent_metrics` 后继续⑥ |
| **② [run_hook，23–68 行](#card-run_hook)** | 一次事件怎样读取旧统计、选择更新字段并写回；触限停止先保留职责边界 | 继续③，补清事件处理怎样被配置 |
| **③ [ClaudeCodeHarness.write_config，57–84 行](#card-claudecodeharness-write_config)** | 重点看脚本复制、两个事件注册到同一命令、传入统计目录与上限 | 继续④，补齐统计文件的初始状态 |
| **④ [ClaudeCodeHarness.launch_and_wait，103–109 行](#card-claudecodeharness-launch_and_wait)** | 只展开本轮需要的初始化片段：先组装命令，沙箱执行时才写入零值并启动 CLI | 返回⑤，将准备、事件更新与最终读取接起来 |
| **⑥ [swe.git_diff，265–272 行](#card-git_diff)** | `baseline` 与 `current` 分别代表哪份状态，执行什么比较，返回的补丁是什么样子；不要把 `agent_metrics` 或模型回复当作它的输入 | `_generate:298` 接住 `diff_text`，再看两份结果的交接 |
| ⑥ 内部按需进入：[swe._repository_tree，241–262 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L241-L262) | 本轮先用“工作区状态 → 快照标识”的接口；需要解释具体文件为何进入补丁时，再看临时索引。Git 底层对象存储不作为前置 | `git_diff:267–272` 比较两份快照并返回 |
| **两份结果的交接**：[generate.py:301–349](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L301-L349) | 在调用处指出补丁交给评测、统计交给样本记录与状态处理；明确谁产生 reward | 到 `run_evaluation` 的入口停住，后一步再展开评分 |

从①开始，按当前缺口选择是否回查。`read_file`、`exec` 先按沙箱接口理解输入输出；出现具体通信疑问时再调取已有记录。这份导航随本轮已确认的问题补全，不表示开始时就已知全部分支，也不把列出函数视为已经掌握。字段整理、局部变量和每条 Git 命令不自动拆成独立函数卡。

**停止条件**：能够连续说明“CLI 结束 → 读取统计 → 提取补丁 → 两份结果交回主流程”，并分别指出输入、输出和下游消费者。阅读后的串联与保留问题见 task flow。

### 版本说明

- **源码基准**：`18868a79b0b083a093798a94ed0f8cb4f71b9c14`。

{{< step-reading-panes overviewCalls="_generate" stage="本步先读" tables="1" aliases="collect_metrics=ClaudeCodeHarness.collect_metrics,swe.git_diff=git_diff" flow="slime/topics/01-coding-agent-rl/steps/step-002-agent-results" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-claudecodeharness-collect_metrics"><code>ClaudeCodeHarness.collect_metrics</code></summary>

[`slime/agent/harness/claude_code.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/claude_code.py#L111-L120)

**使用场合**　`_generate` 等待 `harness.run` 返回后，在执行沙箱还可访问时收集运行统计。本例的 `harness` 是 `ClaudeCodeHarness`；实际进入本方法，`BaseHarness.collect_metrics` 默认返回空字典的实现不参与这次读取。

**具体内容**　读取工作区下 `.harness/compaction.json`，把已有的上下文压缩统计整理为 `compact_count`、`compact_attempts`、`compact_limit_reached` 三个整数字段，返回给调用方的 `agent_metrics`。本函数只读取和整理，统计的累加发生在 CLI 运行期间。

**本场景的输入与输出**

输入是 CLI 运行期间已更新的 `.harness/compaction.json`；本函数从读取现有文件开始。统计何时初始化、由谁更新，见压缩统计的产生与收集机制。

**当前调用的输入与输出**

教学构造：`self` 是已选定的 `ClaudeCodeHarness`，`sb` 连接到刚运行完 CLI 的沙箱。本例记录两次已放行且已完成的压缩；随后再次请求压缩时触及次数上限。以下文件内容与返回值经过局部函数验证，没有运行真实 CLI 或远端沙箱。

输入：

```python
workdir = "/workspace/repo"

# sb.read_file("/workspace/repo/.harness/compaction.json") 返回的字符串
contents = '{"attempts": 2, "count": 2, "limit_reached": true}'
```

输出，完整返回字典：

```python
agent_metrics = {
    "compact_count": 2,
    "compact_attempts": 2,
    "compact_limit_reached": 1,
}
```

| 返回字段 | 从文件取哪项 | 当前源码中的含义 |
| --- | --- | --- |
| `compact_count` | `count` | 收到 `PostCompact` 事件的次数，即已记录的压缩完成次数 |
| `compact_attempts` | `attempts` | 已放行的 `PreCompact` 尝试次数；触限被拦截的那一次不增加计数 |
| `compact_limit_reached` | `limit_reached` | 是否曾因次数上限阻止继续压缩；`False/True` 转成 `0/1`。次数刚好等于上限时，不一定已标记触限 |

**函数内部怎样完成这次转换**

下面保留完整函数体，对应源码 111–120 行：

```python
async def collect_metrics(self, sb: Sandbox, *, workdir: str) -> dict[str, int | float]:
    contents = await sb.read_file(f"{workdir}/.harness/compaction.json")
    if not contents.strip():
        return {}
    state = json.loads(contents)
    return {
        "compact_count": int(state.get("count", 0)),
        "compact_attempts": int(state.get("attempts", 0)),
        "compact_limit_reached": int(state.get("limit_reached", False)),
    }
```

- **112 行，读字符串**：`workdir` 决定文件位置，`sb.read_file` 从沙箱读取内容。这里先按“给路径，得到文本”理解该接口。
- **113–114 行，处理空内容**：文本为空或只有空白，直接返回 `{}`。
- **115 行，解析 JSON**：`json.loads` 将字符串变成 `state` 字典；它没有新增一次压缩记录。
- **116–120 行，整理返回字段**：取出三项已有值，换成对外字段名并转成整数。文件缺少某个字段时使用默认值；文件内容为 `"{}"` 时会返回三个零，与空文本直接返回空字典不同。

返回后，`_generate:296` 接住 `agent_metrics`，下一行业务调用再去提取补丁。本结果不传入 `git_diff`；它在后面的 `finish_session(extra_metadata=...)` 中进入样本元数据，触限字段还参与 `Sample.Status.TRUNCATED` 的设置。

</details>

<details>
<summary id="card-run_hook"><code>run_hook</code></summary>

[`slime/agent/harness/compaction.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/compaction.py#L23-L68)

**使用场合**　Claude CLI 运行期间发生压缩事件，按配置启动沙箱内的脚本（源码 `compaction.py` 被复制为 `/tmp/slime-claude-compaction.py`）。脚本从 stdin 读取事件，再调用其中的 `run_hook`。本函数运行在沙箱内，直接读写该沙箱的统计文件。

**具体内容**　接收 `event`、统计目录 `directory`、次数上限 `limit` 和停止方式 `stop_mode`，读取并更新 `compaction.json`。普通事件完成后返回 `0`；如果本次压缩请求触及上限，先保存触限标记，再按停止方式通知 CLI 停止。它记录压缩事件并执行预算控制，不负责生成压缩摘要。

**本场景的输入与输出**

本例观察第一次被放行的 `PreCompact`。教学设定次数上限为 `2`，沿用 Claude 场景实际使用的默认 `stop_mode="signal"`；本次未触限，因此不发送信号。文件的零值初始化、hook 注册与最终读取之间的关系，见压缩统计的产生与收集机制。

**输入**

```python
event = "PreCompact"
directory = "/workspace/repo/.harness"
limit = 2
stop_mode = "signal"
```

调用前，`directory/compaction.json` 的内容：

```json
{"attempts": 0, "count": 0, "limit_reached": false}
```

**输出与文件变化**

函数返回整数 `0`，脚本入口把它用作退出码。本次没有标准输出；更新后的文件内容为：

```json
{"attempts": 1, "count": 0, "limit_reached": false}
```

此时只记录了“放行一次压缩尝试”。以后收到 `PostCompact`，另一次调用才把 `count` 加到 `1`。上面的两次普通事件已用原函数和本地临时文件验证；没有运行真实 CLI 或远端沙箱。

**这一次怎样把文件写好**

23–36 行先检查停止方式、准备目录、打开并锁住文件，读取 JSON 成为本次的 `state`，补上缺失字段的零值。37–49 行的连续片段决定修改哪项并写回：

```python
stop = event == "PreCompact" and limit >= 0 and state["attempts"] >= limit
if stop:
    state["limit_reached"] = True
elif event == "PreCompact":
    state["attempts"] += 1
elif event == "PostCompact":
    state["count"] += 1
else:
    raise ValueError(f"Unexpected compaction hook: {event}")
stream.seek(0)
json.dump(state, stream)
stream.truncate()
stream.flush()
```

- **选择分支**：本例旧 `attempts=0 < limit=2`，因此 `stop=False`；进入 `PreCompact` 分支，只把 `attempts` 加一。
- **写回文件**：`seek(0)` 回到文件开头，`json.dump` 把更新后的字典写成 JSON；`truncate` 去掉可能残留的旧尾部，`flush` 刷出写入缓冲。这里覆盖的是累计状态，不是追加一条事件日志。
- **结束这次调用**：本例不进入 50–67 行的触限处理，最后返回 `0`。下一次调用重新读取文件，因此能接着这次结果累计；`state` 本身只是本次调用的局部变量。

**另外两种事件结果**

| 事件与条件 | 对旧状态做什么 | 随后怎样结束 |
| --- | --- | --- |
| `PostCompact` | `count += 1`，其余字段保留 | 写回文件，返回 `0` |
| `PreCompact` 且 `limit >= 0`、旧 `attempts >= limit` | 只设置 `limit_reached=True`，不增加 `attempts` | 写回文件后进入停止处理 |

`limit=-1` 表示不启用次数上限；次数刚到上限时不会立即设置触限标记，要等下一次 `PreCompact` 被阻止。

触限处理保留完整职责边界，内部暂不展开：默认 `signal` 模式读取 `cli.pid`，验证对应进程的祖先关系后发送 `SIGTERM`，成功后返回 `2`；`json` 模式输出 `{"continue": false, "stopReason": "Compaction budget reached"}` 并返回 `0`。停止不是通过向 `collect_metrics` 返回一个字典实现的。

读完回到 collect_metrics 函数卡片：它在 CLI 结束后读取这个文件，整理成 `agent_metrics`。那张卡采用两次压缩后再次触限的例子，比本页的第一次事件更晚，不是本次返回时的文件状态。

</details>

<details>
<summary id="card-claudecodeharness-write_config"><code>ClaudeCodeHarness.write_config</code></summary>

[`slime/agent/harness/claude_code.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/claude_code.py#L57-L84)

**使用场合**　CLI 已安装；`BaseHarness.run` 已准备用户和 `ctx`，本次 CLI 尚未启动，先调用本方法准备 Claude Code 的配置。

**具体内容**　保留原有的两项自动运行确认状态；新增读取压缩次数上限、把 `compaction.py` 复制到沙箱、为 `PreCompact` 与 `PostCompact` 配置脚本命令。最后把完整 JSON 写入沙箱中的两个配置文件并设置归属，正常返回 `None`。新版会读取 `ctx.workdir`。

**本场景的输入与输出**

教学场景沿用本步 `run_hook` 的 `/workspace/repo` 与上限 `2`。`self` 是 `ClaudeCodeHarness`，`sb` 连接已经准备好的沙箱；`ctx` 是本次 `HarnessContext`，此函数只读取其 `workdir`。

**输入**

```python
ctx.workdir  # "/workspace/repo"
os.environ["SLIME_AGENT_CC_MAX_COMPACTIONS"]  # "2"，本例设置
```

环境变量未设置时上限为 `-1`，表示不启用次数限制；小于 `-1` 时在写入之前抛出 `ValueError`。

**输出与副作用**

正常返回 `None`。以下是提交的文件操作与预期结果，已验证生成的参数，没有实际写入远端：

| 沙箱里的文件 | 内容 |
| --- | --- |
| `/tmp/slime-claude-compaction.py` | 本地同目录 `compaction.py` 的源码副本 |
| `/home/agent/.claude.json` | 下方完整配置 JSON |
| `/home/agent/.claude/settings.json` | 同一份 JSON；这两个配置文件及 `.claude` 目录设置为 `agent:agent` |

```json
{
  "hasCompletedOnboarding": true,
  "bypassPermissionsModeAccepted": true,
  "hooks": {
    "PreCompact": [{"hooks": [{"type": "command", "command": "python3 /tmp/slime-claude-compaction.py /workspace/repo/.harness 2", "timeout": 10}]}],
    "PostCompact": [{"hooks": [{"type": "command", "command": "python3 /tmp/slime-claude-compaction.py /workspace/repo/.harness 2", "timeout": 10}]}]
  }
}
```

配置写入会覆盖这两个 JSON 文件，不与旧配置合并。此时还没有由本方法创建 `.harness/compaction.json`，也没有执行 `run_hook`。

**这一步怎样完成准备（59–84）**

下面是函数体的连续源码，省略说明字符串：

```python
limit = int(os.environ.get(self.max_compactions_env, "-1"))
if limit < -1:
    raise ValueError(f"{self.max_compactions_env} must be -1 or nonnegative")
directory = f"{ctx.workdir}/.harness"
hook_path = "/tmp/slime-claude-compaction.py"
await sb.write_file(hook_path, Path(__file__).with_name("compaction.py"))
command = f"python3 {hook_path} {shlex.quote(directory)} {limit}"
settings = json.dumps(
    {
        "hasCompletedOnboarding": True,
        "bypassPermissionsModeAccepted": True,
        "hooks": {
            event: [{"hooks": [{"type": "command", "command": command, "timeout": 10}]}]
            for event in ("PreCompact", "PostCompact")
        },
    }
)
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

- **确定输入**：读取上限；`ctx.workdir` 决定统计目录是 `/workspace/repo/.harness`。
- **放置脚本**：`Path(__file__).with_name("compaction.py")` 指向宿主机上与 `claude_code.py` 同目录的文件；`sb.write_file` 将其内容写到沙箱的 `hook_path`。这里复制脚本，没有执行脚本。
- **注册命令**：`hooks` 以两个事件名称为键，分别放入同一个命令。命令传目录和上限；具体事件名由 CLI 的 hook 输入提供，脚本入口从 stdin 读取后传给 run_hook。因此共用脚本和命令，传入的事件名仍不同。
- **写好配置**：`settings` 先是宿主机内存中的字符串，`sb.exec` 再让沙箱执行 `echo … | tee …`，写入两个文件。随后 `chown` 设置归属；`check=True` 要求检查执行结果，失败会传播异常。
- **返回主线**：正常返回 `None`，`BaseHarness.run` 接着调用 launch_and_wait，在那里组装初始化统计并启动 CLI 的命令。

三步之间的联系见机制参考；当前卡片只展开配置准备。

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
<summary id="card-claudecodeharness-launch_and_wait"><code>ClaudeCodeHarness.launch_and_wait</code></summary>

[`slime/agent/harness/claude_code.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/claude_code.py#L86-L109)

**使用场合**　`BaseHarness.run` 已通过 write_config 写好脚本与配置，随后调用本函数启动 CLI 并等待退出。

**具体内容**　把任务提示和运行上下文组织成 `cmd` 与 `env`，应用可选覆盖；新版在命令中加入统计清零、启动 CLI、保存子进程 PID 和等待。将材料交给 `run_agent`，最终返回它取得的整数退出码。

**本场景的输入与输出**

**输入**

`self` 是 `ClaudeCodeHarness`，`sb` 与前一张卡是同一个沙箱；脚本和配置已写好。教学场景的目录与 `run_hook` 卡片一致，提示使用源码的默认 `SWE_PROMPT`，没有额外参数或环境变量覆盖。

```python
ctx = HarnessContext(
    workdir="/workspace/repo",
    session_id="sid-demo",
    adapter_url="http://adapter-host:18001",
)  # model_label 默认是 "slime-actor"
prompt = swe.SWE_PROMPT
time_budget_sec = 300
```

**返回值与中间材料**

正常返回 `int` 退出码。本地验证用 `run_agent` 记录器返回 `0`，本函数原样返回 `0`；这不代表实际 CLI 成功运行。

`cmd` 与 `env` 是交给下层的材料，不是返回值。`env` 包含 `ANTHROPIC_BASE_URL`、`ANTHROPIC_AUTH_TOKEN`、`ANTHROPIC_MODEL` 及三个类级固定开关；完整值和默认提示见页末验证记录。可选的 `SLIME_AGENT_CC_EXTRA_ARGS` 和 `SLIME_AGENT_CC_EXTRA_ENVS` 分别追加命令参数、覆盖环境字段，本例均未设置。

```text
╔════════ 本函数：宿主机 Python（86–109）════════╗
║ ctx + prompt → cmd、env                      ║
║ cmd 加入：清零 → 启动 CLI → 记 PID → 等待     ║
║ await run_agent(..., start_cmd=cmd, env=env)  ║
║ 接住退出码并返回                             ║
╚════════════════════╤═════════════════════════╝
                     │ 下层负责执行
                     ▼
    沙箱：准备 .harness → 执行命令 → 等待 CLI 结束
           文件写入、CLI 进程和 hook 都在这里运行
```

**1. 保留已有的命令与环境准备（87–99）**

`prompt` 进入 `claude -p` 命令；`ctx` 的地址、编号和模型标签进入三个 `ANTHROPIC_*` 环境变量。固定参数来自类定义，额外配置可以追加或覆盖。本轮不重讲网络请求和多轮工具执行；这些是启动后 CLI 的行为，旧记录完整保留在页末。

**2. 本轮重点：把统计清零放在启动之前（100–109）**

下面保留这段连续源码：

- **定位文件**：仍使用 `ctx.workdir`，因此统计路径与前一步注册命令带给 hook 的目录相同。
- **先写零值**：命令中的 `printf … > …/compaction.json` 会创建或覆盖文件，写入 `attempts=0、count=0、limit_reached=false`。这是 CLI 启动前的初始状态，返回时文件可能已被 hook 更新。
- **再启动 CLI**：`{cmd} &` 使用此前组装的 CLI 命令在后台启动；下一行 `$!` 取得它的 PID 并保存到 `cli.pid`。这个 PID 供触限停止逻辑使用，具体停止机制本轮留白。
- **继续等待**：`wait "$slime_cli_pid"` 等待这个子进程；`run_agent` 负责将整条命令交给沙箱的执行与等待流程，本函数接住最终退出码返回。
- **区分准备与执行**：100–108 行只在宿主机拼接字符串。109 行委派后，下层先准备 `.harness` 目录，再在沙箱执行命令；不是拼接字符串时已经清零文件。

这里与 `run_hook` 衔接的是同一份文件：启动前写初值，事件到来时再读取并更新。跨阶段顺序见机制参考。

**使用场合**　`BaseHarness.run` 已确认用户、组合运行上下文并写好 CLI 配置，现在调用当前 Claude Code 实现启动任务。

**具体内容**　把任务提示与 CLI 开关组合成命令，把 Adapter 地址、会话标识和模型标签放入环境变量；应用可选的额外配置，交给 `run_agent` 执行并等待，返回同一个退出码。

**本场景的输入与输出**

接住 BaseHarness.run 的同一个教学场景：write_config 已完成配置准备，工作目录沿用 auth0-python，编号、地址和预算为构造值；假定没有额外参数或环境覆盖，CLI 最终退出码为 0。没有运行真实命令。

**跨边界流转与职责边界标注**

本函数自身只有 15 行（`claude_code.py:57–71`），**不包含任何 HTTP 服务或推理转发代码**。但要看懂为什么要把 `ctx` 组装成特定的 `env` 字典，需要结合下游协同背景。下图中**双线框 `╔══╗` 内是本函数真正负责的源码范围**，双线框外是下游模块与前序组件（Step 1）的协同效应：

```text
+---------------------------------------------------------------------------------------------------------+
|  本地宿主机 (Host Machine - Python 进程: Slime)                                                          |
|                                                                                                         |
|  ╔══════════════════ 【本函数直接职责：ClaudeCodeHarness.launch_and_wait (57–71 行)】 ═════════════════╗ |
|  ║                                                                                                     ║ |
|  ║   1. 接收输入:                                                                                      ║ |
|  ║     ├── prompt: "请阅读并解决题目..." ────────┐                                                     ║ |
|  ║     └── ctx: HarnessContext                   │                                                     ║ |
|  ║           ├── adapter_url: "http://adapter" ──┼─────────────┐                                       ║ |
|  ║           └── session_id:  "sid-demo"       ──┼───────┐     │                                       ║ |
|  ║                                               │       │     │                                       ║ |
|  ║   2. 组装启动材料 (58–70 行):                 │       │     │                                       ║ |
|  ║     ├── cmd: "/usr/local/bin/claude -p ..." ◄─┘ (将 prompt 拼入命令)                                ║ |
|  ║     └── env 字典:                             │       │     │                                       ║ |
|  ║           ├── ANTHROPIC_BASE_URL:  "http..." ◄────────┼─────┘ (把 adapter_url 设为请求基址)         ║ |
|  ║           └── ANTHROPIC_AUTH_TOKEN: "sid..." ◄────────┘ (把 session_id 设为请求令牌)                ║ |
|  ║                                                                                                     ║ |
|  ║   3. 委派执行并等待退出码 (71 行):                                                                  ║ |
|  ║     return await run_agent(sb, start_cmd=cmd, env=env, ...) ◄─── 传入组装好的 cmd 与 env            ║ |
|  ║       │                                                      ▲                                      ║ |
|  ╚═══════│══════════════════════════════════════════════════════│══════════════════════════════════════╝ |
|          │ (以下交由下层 run_agent / exec_and_wait 处理)        │ 拿到整数 exit_code 返回父函数 run()    |
+----------│------------------------------------------------------│---------------------------------------+
           │                                                      │
           │ 1. sb.exec(cmd, env=env)                             │ 4. 退出码 (exit_code)
           │    (跨网络将环境变量注入容器并启动 CLI)              │    (进程结束回传)
           v                                                      │
+-----------------------------------------------------------------│---------------------------------------+
|  【下游协同背景 1：远端独立沙箱容器】(非本函数代码，解释为何要组装 env) │                                |
|                                                                 │                                       |
|   OS 进程环境: 注入了 ANTHROPIC_BASE_URL 与 ANTHROPIC_AUTH_TOKEN│                                       |
|                                                                 │                                       |
|   ┌─────────────────────────────────────────────────────────────│────────────────────────────┐          |
|   │  Claude Code CLI (独立运行的外部程序, Node.js)              │                            │          |
|   │                                                             │                            │          |
|   │  2. 读取系统环境变量:                                       │                            │          |
|   │     发现自身网络目标已被重定向到 Adapter (偷梁换柱)         │                            │          |
|   │                                                             │                            │          |
|   │  3. 执行题目任务与多轮模型交互:                             │                            │          |
|   │     读取工作区题目 ──> 发起模型请求 (HTTP) ─────────────────┼───────┐                    │          |
|   │     接收工具指令   <── 收到回复并修改代码 / 跑测试 ◄────────┼───────┼──────────┐         │          |
|   │                                                             │       │          │         │          |
|   │  4. 任务结束 / 超时退出:                                    │       │          │         │          |
|   │     产生进程退出码 (例如 0) ────────────────────────────────┘       │          │         │          |
|   └─────────────────────────────────────────────────────────────────────│──────────│─────────┘          |
+-------------------------------------------------------------------------│----------│--------------------+
                                                                          │          │
                                                   HTTP POST /v1/messages │          │ HTTP 流式回复
                                                   (Header 带 session_id) │          │ (模型生成 Token)
                                                                          v          │
+------------------------------------------------------------------------------------│--------------------+
|  【下游协同背景 2：后端服务层】(Step 1  Adapter 与 SGLang，非本函数代码)     │                    |
|                                                                                    │                    |
|   Slime Adapter (HTTP :18001)  ───────────── 转发模型推理请求 ───────────────────> │  SGLang (:30000)   |
|   (按 session_id 提取会话与配置，转换格式) <────── 返回推理生成结果 ───────────────┴  (大模型实际推理)  |
+---------------------------------------------------------------------------------------------------------+
```

| 层次 / 物理位置 | 是否属于本函数代码 | 承载介质与实体 | 具体内容与职责 |
| :--- | :--- | :--- | :--- |
| **1. 本地接收输入** | **是（57 行）** | Python 进程内存 (`ctx`, `prompt`) | 接收 `workdir`、`session_id`、`adapter_url` 与题目提示 |
| **2. 本地组装材料** | **是（58–70 行）** | 命令字符串与字典 (`cmd`, `env`) | `cmd`：拼入 `-p prompt` 与权限开关<br>`env`：将 `adapter_url` 映射为 `ANTHROPIC_BASE_URL` |
| **3. 委派并挂起等待** | **是（71 行）** | 调用 `await run_agent(...)` | 把材料交给下层启动函数，挂起等待并最终返回整数退出码 |
| **4. 跨越沙箱边界** | 否（下层 `run_agent`） | 沙箱 SDK (`sb.exec(..., env=env)`) | 将本地字典作为进程环境变量注入远端容器操作系统 |
| **5. 远端沙箱容器** | 否（外部 `claude` CLI） | 独立 CLI 程序 (Node/二进制) | 自动读取环境变量，将模型请求发往 Adapter 而非官方公网 |
| **6. 后端服务处理** | 否（Step 1） | Slime Adapter & SGLang | Adapter 接收 HTTP 请求、转换格式并转发给 SGLang 推理 |

**输入：`sb`、`ctx`、`prompt` 与 `time_budget_sec`（均位于本地宿主机 Python 内存）。**

```python
# sb：原来的 E2BSandbox 对象；self：ClaudeCodeHarness
ctx = HarnessContext(
    workdir="/workspace/auth0-python",
    session_id="sid-demo",
    adapter_url="http://adapter-host:18001",
)  # model_label 默认是 "slime-actor"
prompt = swe.SWE_PROMPT
time_budget_sec = 300
```

**输出：返回 `int` 退出码（表示远端独立进程的执行结果）；教学场景假定为 0。**

```python
agent_exit_code = 0
```

`cmd` 和 `env` 是交给子函数的中间材料，并非本函数返回值。下层会使用它们启动远端 CLI；取得退出码后，本方法把它交回 `BaseHarness.run:104`，再返回 `generate:205`。

**1. 提示与运行上下文 → 本地命令与环境变量字典（58–70）**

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

- **提示进入命令**：`shlex.quote(prompt)` 将提示作为一个 shell 参数，放在 `claude -p` 后。`prompt` 沿用 `swe.SWE_PROMPT`，要求读取当前目录的题目文件并解决问题；`-p` 指定非交互方式。`self.launch_flags` 加上 `--permission-mode bypassPermissions`、`--output-format stream-json` 等开关。此处仍在本地构造字符串，CLI 尚未启动。
- **地址进入环境**：本例 `ANTHROPIC_BASE_URL` 为 `http://adapter-host:18001`，供 CLI 确定模型 API 的目标。`env` 此时只是本地字典；随后经沙箱接口，成为远端 CLI 进程可读取的环境变量。模型服务的 `sglang_url` 保存在 Adapter，不从这里交给 CLI。
- **会话与标签分别传递**：`ANTHROPIC_AUTH_TOKEN` 为 `sid-demo`，用于请求头中的会话关联；`ANTHROPIC_MODEL` 为 `slime-actor`，是 CLI 使用的模型标签。固定行为开关从 `self.static_env` 合入。
- **额外配置可能改变结果**：`SLIME_AGENT_CC_EXTRA_ARGS` 可追加命令参数，`SLIME_AGENT_CC_EXTRA_ENVS` 可覆盖环境字段，包括地址或会话标识。本例未提供它们，所以保留上面的对应关系。

本例得到的完整 `env` 如下。前三项承接刚读过的 `ctx`，后三项来自类的固定设置，当前只需知道它们一起传给进程：

```python
env = {
    "ANTHROPIC_BASE_URL": "http://adapter-host:18001",
    "ANTHROPIC_AUTH_TOKEN": "sid-demo",
    "ANTHROPIC_MODEL": "slime-actor",
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
    "CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS": "1",
    "CLAUDE_CODE_ATTRIBUTION_HEADER": "0",
}
```

**2. 启动材料 → 跨沙箱边界交给 run_agent 并等待进程退出码（71）**

下面只调整原行排版，实参保持不变：

```python
return await run_agent(
    sb,
    workdir=ctx.workdir,
    start_cmd=cmd,
    env=env,
    time_budget_sec=time_budget_sec,
)
```

- **交给同一个沙箱**：`sb` 指定操作哪个远端环境；`workdir` 指定启动工作目录。题目文件已经在目录中，`prompt` 要求 CLI 读取它。
- **传递命令与环境**：`launch_and_wait` 自身没有直接调用 `sb.exec`，而是把 `cmd`、`env`、工作目录和时间预算一起交给 `run_agent`。后者继续委派 `exec_and_wait` 写启动脚本，并通过 `sb.exec(..., env=env)` 启动；E2B 实现把环境字典作为 `envs` 交给 SDK。这里先保留交接，脚本与等待标记留在下一层展开。
- **等待的对象是整次 CLI 运行**：启动后 CLI 可根据环境变量请求 Adapter，模型回复先回 CLI；只有下层取得整次运行的退出码，本函数才正常返回该整数。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| run_agent，107–122：启动材料怎样交给等待流程 | 接住 `exit_code`，直接返回父函数；下层继续通过 exec_and_wait 脱机执行并轮询 |

</details>

<details>
<summary id="card-git_diff"><code>git_diff</code></summary>

[`examples/coding_agent_rl/swe.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L265-L272)

**使用场合**　`_generate` 已等待 CLI 结束并收集运行统计，执行沙箱仍可访问。现在要把 Agent 运行期间的工作区变化提取出来，交给后续独立评测。

**具体内容**　接收沙箱 `sb`、仓库路径 `workdir`、运行前的 Git 树标识 `baseline`；取得结束时的树标识 `current`，在沙箱中执行两份快照的 Git 比较。排除题目文件与 `.harness`，返回补丁字符串 `diff_text`。

**本场景的输入与输出**

**输入：执行沙箱、仓库路径和运行前快照**

`sb` 是刚运行完 CLI 的沙箱操作对象。以下是教学场景；树标识和补丁来自本地真实 Git 验证，展示时将临时仓库路径写为 `/workspace/repo`。没有运行真实 Agent 或远端沙箱。

```python
workdir = "/workspace/repo"
baseline = "843995093bd53493edd1141a8eb6fdaab4ff9234"
```

`baseline` 是一个指向 Git 树对象的字符串，用来找到开始前保存的文件状态。它由 `prepare_workspace:209` 调用 `_repository_tree` 后返回，保存在调用方；不是完整文件内容，也不是本函数重新选择的 `HEAD`。

- `_repository_tree` 将当前工作区中纳入记录的文件状态保存成 Git 树，并返回标识；这份快照能找到目录、文件及其对应内容，不只是文件名清单。
- 这里比较的是两份快照的最终内容差异，不是逐条查看 `baseline` 之后的提交记录。Agent 没有执行 `git add` 或 `git commit`，已保存到工作区的改动也能被记录。Git 命令通过 `sb.exec` 在沙箱中的仓库执行。

运行前，`baseline` 对应的 `source.py`：

```python
# image setup
result = 0
```

CLI 结束后，当前工作区里的 `source.py`：

```python
# image setup
result = 42
```

`# image setup` 在准备阶段就已存在，不应作为本次 Agent 新增内容。

即使 CLI 只把 `result = 42` 保存进文件而没有提交，下面的补丁仍能包含这处改动。

**输出：一份补丁字符串**

本例内部取得：

```python
current = "93f569ad263d3cc61637dfa2ed87a5737ebc09b2"
```

`baseline` 和 `current` 是同一类标识。函数返回的 `diff_text` 则是以下文本，完整保留本地验证输出：

```diff
diff --git a/source.py b/source.py
index 7fe73d4..f130532 100644
--- a/source.py
+++ b/source.py
@@ -1,2 +1,2 @@
 # image setup
-result = 0
+result = 42
```

- `-` 标记旧行，`+` 标记新行；没有前缀改动标记的 `# image setup` 只是上下文。
- 本例还修改了 `PROBLEM_STATEMENT.md` 并写入 `.harness/compaction.json`，二者均未进入补丁。
- 没有需要输出的差异时返回空字符串 `""`。
- 快照辅助函数会生成 Git 对象，保留已有 `HEAD` 和真实索引；这里不修改业务文件、不提交改动，也不应用这份补丁。

**函数内部：取快照 → 比较 → 返回**

下面保留完整函数：

```python
async def git_diff(sb: Sandbox, workdir: str, baseline: str) -> str:
    current = await _repository_tree(sb, workdir)
    cmd = (
        f"cd {shlex.quote(workdir)} && git diff --binary {shlex.quote(baseline)} {shlex.quote(current)}"
        " -- . ':(top,exclude)PROBLEM_STATEMENT.md' ':(top,exclude).harness'"
    )
    _, out, _ = await sb.exec(cmd, user="agent", timeout=120, check=True)
    return out
```

- **266 行，取得结束时状态**：把 `sb` 和 `workdir` 交给 `_repository_tree`，接回 `current`。本轮先使用其接口：当前工作区 → Git 树标识，内部临时索引细节留待需要时展开。
- **267–270 行，构造比较命令**：进入仓库目录，按 `baseline → current` 的方向提取差异。`-- .` 指定当前目录范围，两个排除项过滤根目录下的题目文件与 `.harness`。`--binary` 让二进制文件的改动也能输出为 Git 可应用的补丁；返回值仍是字符串，本例只有文本改动。
- **271 行，在沙箱执行**：`sb.exec` 使用 `agent` 用户运行命令，超时为 120 秒并检查失败。返回的三项是退出码、标准输出、标准错误；这里只接住标准输出 `out`。
- **272 行，返回补丁**：`out` 直接交回调用方的 `diff_text`，不是一个补丁文件路径。`_generate:301–303` 随后把它作为 `diff_text=` 传给 `swe.run_evaluation`。

| 需要进一步展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| [_repository_tree，241–262 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L241-L262)：当前文件怎样成为可比较的树对象 | 把返回标识作为 `current`，继续比较命令 |

`agent_metrics` 与 `diff_text` 是两份不同结果；本函数不读取压缩统计。执行失败或快照无效时异常向外传播，本函数没有自己的异常兜底。

</details>

{{< reading-card-navigation >}}
