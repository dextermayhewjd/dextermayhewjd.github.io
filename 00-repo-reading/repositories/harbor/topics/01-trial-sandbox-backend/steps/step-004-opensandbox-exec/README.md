# H04 · 一条 pwd 怎样从 Harbor 送进沙箱，再把输出带回来？

[Harbor 阅读路线](../../../../README.md) · [回看 H03](../step-003-opensandbox-start/README.md) · [本步交流记录](flow.md)

<details open>
<summary><strong>导言 · 沙箱已经就绪，下一条请求发给谁？</strong></summary>

继续跟着 #01。H03 在适配器里保存了 `self._sandbox`。用 `pwd` 举例追踪一次前台命令；它是教学输入，Oracle 实际执行的命令取决于任务。

</details>

## 0. 读前定位 · H04 在 Harbor 的五步路线中在哪里？

<details open>
<summary><strong>项目架构 · 整批 Job 怎样展开成单次 Trial？</strong></summary>

```text
整批评测 · Job

  评测配置 JobConfig                  任务 Task / Dataset
  选哪些 Agent、试几次、并发多少       提供题目、环境材料和验证材料
             └──────────────┬──────────────┘
                            ↓
                      Job 创建执行计划
                            ↓
                 多份 TrialConfig 交给 TrialQueue
                            ↓
                  按并发限制运行各次 Trial ──────┐
                            ↑                   │ 放大其中一次
                            │                   ↓
                            │           一次尝试 · Trial
                            │
                            │           准备 Environment
                            │                 ↓
                            │           Agent 接收题目指令
                            │           在 Environment 中执行任务
                            │                 ↓
                            │           Verifier 按任务规则验证
                            │                 ↓
                            └────────── TrialResult
                            ↓
                 Job 汇总各次结果与评测指标
                            ↓
                         JobResult
```

同一道题可以重复执行，每次尝试各自交回一份 `TrialResult`。本专题从 H03 起选用 OpenSandbox 作为具体 Environment 后端。

</details>

<details open>
<summary><strong>整体位置 · 跟随 #01 的一次 Environment.exec()</strong></summary>

```text
harbor run
  → JobConfig
  → Harbor Job                                         H01 · 整批评测
      │  组织整批评测：安排多少次 Trial、同时运行几次、怎样收回结果
      │
      ├─ 选中 #01：Oracle 第一次做 Task A
      │    │
      │    ├─ Trial 准备 Environment，再交给 Agent      H02 · 准备 Trial
      │    │    └─ 打开 Environment.start()             H03 · 上一步
      │    │
      │    ├─ Agent 通过 Environment.exec() 执行命令    H04 / 共 5 步  ← 当前
      │    │
      │    └─ Verifier 检查结果，Trial 收尾             H05 · 怎样形成 TrialResult？
      │             │
      │             └─ TrialResult ──┐
      ├─ 其余 Trial 的结果 ──────────┤
      │                             ↓
      └─ Job 汇总整批结果 → JobResult                   H05 · 回到外层 Job
```

| 阅读步骤 | 从全程图的哪里进入？ | 本步要回答什么？ |
| --- | --- | --- |
| H01 · 整批评测 | 从 CLI 进入 Job，跟到 JobResult | 总共几份 TrialConfig？同时能运行几份？结果交回哪里？ |
| [H02 · 准备 Trial](../step-002-agent-environment/README.md) | 打开 #01 的准备阶段 | 谁启动环境、检查健康状态，再把环境交给 Agent？ |
| [H03 · 上一步](../step-003-opensandbox-start/README.md) | 放大 H02 里的 Environment.start() | 选择 OpenSandbox 时，创建请求发给谁，何时可以使用沙箱？ |
| **H04 · 本章** | 跟进已就绪环境中的一次 exec() | 一条 pwd 怎样送达执行端，输出怎样回到 Trial？ |
| H05 · 验证与收尾 | 沿 TrialResult 回到外层 Job | 验证结果、环境释放和整批汇总怎样接起来？ |

从 H03 保存的句柄接续，本章打开任务执行阶段的一次命令调用，停在调用方拿回 ExecResult。

</details>

## 1. 章首 · 从 H03 继承图的任务执行阶段进入

```text
        Harbor CLI               Job / JobPlan                 TrialQueue / Trial                                                  | 注释
            |                          |                               |                                                           |
 [1]        |-- JobConfig ------------>|                               |                                                           |
 [2]        |                          | build TrialConfig x 24        |                                                           |
 [3]        |                          |-- submit_batch(configs) ----->|                                                           |
            |                          |                               | trial.run()                                               | #01：H02 已从配置创建 Oracle 和 Environment
            |                          |                               |   self._prepare()                                         |
            |                          |                               |     ...                                                   | H02–H03：启动环境、保存句柄、检查并按需注入 skills
            |                          |                               |     self.agent.setup(environment=self.agent_environment)  | Oracle 收到环境，本例直接返回
            |                          |                               |   self._run()                                             |
            |                          |                               |     ...                                                   |
            |                          |                               |     agent.run(environment=self.agent_environment, ...)    | Trial 再把同一个环境传给 Oracle
            |                          |                               |       ...                                                 |
            |                          |                               |       await environment.exec(command=...) [+]             | H04 从这里展开一次命令
            |                          |                               |   ...                                                     | H05：验证与收尾
            |                          |                               |   return self.result                                      |
 [4]        |                          |<-- TrialResult x 24 ----------|                                                           |
 [5]        |<-- JobResult ------------|                               |                                                           |
```

打开 `[+] environment.exec(command=...)`。H03 为初始化日志目录也用过 exec；这里追踪已经就绪后的一次任务操作。

## 2. 章中 · 展开一次 exec 调用

章首图里，Trial 把 `self.agent_environment` 传给 Agent 的 `run()`。现在打开里面的 `await environment.exec(command=...)`：左侧是发起命令的 Agent，中间是 H03 已经保存沙箱句柄的 Environment。

一次命令按配置走 A 或 B。两条路径都在沙箱内的 `execd` 执行，最后把同一次命令的结果交还 Agent。

```text
Agent           OpenSandboxEnvironment     OpenSandbox SDK          OpenSandbox Server Proxy     execd
|               |                          |                        |                            |
|-- exec(pwd) ->|                          |                        |                            |  2.1 Agent 发起一次命令
|               |-- commands.run(pwd) ---->|                        |                            |  通过 H03 保存的 self._sandbox 发起调用
|               |                          |  build command URL     |                            |  2.2 用已有执行端点拼出 /command
|               |                          |                        |                            |
|               |                          |-- POST /command ----------------------------------->|  A 直连：execd 执行 pwd
|               |                          |<-- stream events -----------------------------------|  响应流直接返回 SDK
|               |                          |                        |                            |
|               |                          |-- POST --------------->|-- forward ---------------->|  B 经代理：execd 执行 pwd
|               |                          |<-- stream events ------|<-- stream events ----------|  响应流经 Proxy 返回 SDK
|               |                          |                        |                            |
|               |<-- Execution ------------|                        |                            |  SDK 整理响应事件
|<-- ExecResult-|                          |                        |                            |  2.3 Harbor 将输出和退出码交回 Agent
```

<details open>
<summary><strong>2.1 Environment.exec → commands.run · 请求里带什么？</strong></summary>

```python
execution = await self._sandbox.commands.run(
    command,
    opts=self._build_run_command_opts(sdk, cwd, env, timeout_sec, user),
)
```

- **接哪个对象？** `self._sandbox` 是 H03 保存的句柄；如果它为空，适配器在发送命令前报错。
- **发什么？** 本例的 `command` 是 `pwd`，选项可以指定工作目录、环境变量、超时和用户。[Harbor 前台执行入口](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L698)

</details>

<details open>
<summary><strong>2.2 SDK → execd · 这次请求经过 kube-apiserver 吗？</strong></summary>

```python
url = self._get_execd_url(self.RUN_COMMAND_PATH)
```

```text
           OpenSandbox SDK          Server Proxy             execd
A 直连     |-- POST /command ------------------------------->|  请求体携带 pwd
           |<-- stream events -------------------------------|  SDK 读取执行事件

B 经代理   |-- POST --------------->|-- forward ------------>|  代理转发同一条命令
           |<-- stream events ------|<-- stream events ------|  响应流经代理返回
```

`/command` 是执行接口的路径，`pwd` 是请求体里的命令。SDK 从这次 POST 的响应流读取执行事件。[构造地址](https://github.com/opensandbox-group/OpenSandbox/blob/a4f445319d4c60894c031fe15e5f4ff829abc750/sdks/sandbox/python/src/opensandbox/adapters/command_adapter.py#L236) · [读取响应流](https://github.com/opensandbox-group/OpenSandbox/blob/a4f445319d4c60894c031fe15e5f4ff829abc750/sdks/sandbox/python/src/opensandbox/adapters/command_adapter.py#L179)

直连时无需建立 Kubernetes 的 `pods/exec` 会话。代理寻找后端地址的路径见 [OpenSandbox 旧 O02 · 端点解析](../../../../../opensandbox/Old%20Policy/topics/01-sandbox-lifecycle/steps/step-002-execd-endpoint/README.md)。

</details>

<details open>
<summary><strong>2.3 Execution → ExecResult · 调用方拿到什么？</strong></summary>

```python
return ExecResult(
    stdout="".join(message.text for message in execution.logs.stdout),
    stderr="".join(message.text for message in execution.logs.stderr),
    return_code=return_code,
)
```

- **输出。** SDK 交回 `Execution`，Harbor 分别拼接 stdout 和 stderr。若当前目录是 `/workspace` 且命令成功，教学示例的 stdout 为 `"/workspace\n"`。
- **退出码。** 优先使用 `execution.exit_code`。缺少退出码时，有 SDK 执行错误则取 1，否则取 0。结果归属这一次命令，整次 Trial 后续才形成 TrialResult。[结果转换](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L726)

</details>

## 3. 章末 · 把命令结果交回 #01

```text
        Harbor CLI               Job / JobPlan                 TrialQueue / Trial                                                  | 注释
            |                          |                               |                                                           |
 [1]        |-- JobConfig ------------>|                               |                                                           |
 [2]        |                          | build TrialConfig x 24        |                                                           |
 [3]        |                          |-- submit_batch(configs) ----->|                                                           |
            |                          |                               | trial.run()                                               | #01：H02 已从配置创建 Oracle 和 Environment
            |                          |                               |   self._prepare()                                         |
            |                          |                               |     ...                                                   | H02–H03：启动环境、保存句柄、检查并按需注入 skills
            |                          |                               |     self.agent.setup(environment=self.agent_environment)  | Oracle 收到环境，本例直接返回
            |                          |                               |   self._run()                                             |
            |                          |                               |     ...                                                   |
            |                          |                               |     agent.run(environment=self.agent_environment, ...)    | Trial 再把同一个环境传给 Oracle
            |                          |                               |       ...                                                 |
            |                          |                               |       await environment.exec(command=...)                 | 本章用 pwd 代入 command
            |                          |                               |         self._sandbox.commands.run(...)                   | 沿用 H03 的句柄
            |                          |                               |         POST /command -> execd                            |
            |                          |                               |         Execution -> ExecResult                           | 输出与退出码交回 Oracle
            |                          |                               |   ...                                                     | H05：验证与收尾
            |                          |                               |   return self.result                                      |
 [4]        |                          |<-- TrialResult x 24 ----------|                                                           |
 [5]        |<-- JobResult ------------|                               |                                                           |
```

**阅读接续。** Harbor H05 接着看验证、清理和 TrialResult。需要对照后端时，可以沿 H03 的创建请求读旧 O01，再沿本章的 `POST /command` 读旧 O02。 [OpenSandbox 跨项目案例](../../../../../opensandbox/Old%20Policy/README.md)

本章静态核对 Harbor `500af913` 与 OpenSandbox SDK `a4f445319`，未运行实际沙箱。
