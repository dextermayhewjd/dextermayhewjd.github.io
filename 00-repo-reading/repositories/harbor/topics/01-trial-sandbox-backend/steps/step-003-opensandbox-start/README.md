# H03 · OpenSandboxEnvironment.start() 怎样为本次 Trial 取得可用沙箱？

[Harbor 阅读路线](../../../../README.md) · [上一步 H02](../step-002-agent-environment/README.md) · [本步交流记录](flow.md)

<details open>
<summary><strong>导言 · #01 已经有 Environment，它要用的沙箱从哪里来？</strong></summary>

沿用 Oracle 第一次做 Task A 的 #01，这次选择 OpenSandbox 后端。进入 start() 时，Harbor 已持有本地适配器。它要向配置的服务申请运行环境、等待执行端就绪，并记下能访问这个沙箱的句柄。

</details>

## 0. 读前定位 · H03 在 Harbor 的五步路线中在哪里？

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
<summary><strong>整体位置 · 进入 #01 的 Environment.start()</strong></summary>

```text
harbor run
  → JobConfig
  → Harbor Job                                         H01 · 上一章
      │  组织整批评测：安排多少次 Trial、同时运行几次、怎样收回结果
      │
      ├─ 选中 #01：Oracle 第一次做 Task A
      │    │
      │    ├─ Trial 准备 Environment，再交给 Agent      H02 · 上一步
      │    │    └─ 打开 Environment.start()             H03 / 共 5 步  ← 当前
      │    │
      │    ├─ Agent 通过 Environment.exec() 执行命令    H04 · 命令和输出怎样往返？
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
| H01 · 上一章 | 从 CLI 进入 Job，跟到 JobResult | 总共几份 TrialConfig？同时能运行几份？结果交回哪里？ |
| [H02 · 上一步](../step-002-agent-environment/README.md) | 打开 #01 的准备阶段 | 谁启动环境、检查健康状态，再把环境交给 Agent？ |
| **H03 · 本章** | 放大 H02 里的 Environment.start() | 选择 OpenSandbox 时，创建请求发给谁，何时可以使用沙箱？ |
| H04 · 执行命令 | 跟进已就绪环境中的一次 exec() | 一条 pwd 怎样送达执行端，输出怎样回到 Trial？ |
| H05 · 验证与收尾 | 沿 TrialResult 回到外层 Job | 验证结果、环境释放和整批汇总怎样接起来？ |

H02 已经走过准备流程。本章回到其中的启动调用，跟到适配器保存沙箱句柄、完成环境初始化并返回给等待它的 Trial。

</details>

## 1. 章首 · 原样接回 H02 的累计图

```text
        Harbor CLI               Job / JobPlan                 TrialQueue / Trial                                         | 注释
            |                          |                               |                                                  |
 [1]        |-- JobConfig ------------>|                               |                                                  |
 [2]        |                          | build TrialConfig x 24        |                                                  |
 [3]        |                          |-- submit_batch(configs) ----->|                                                  |
            |                          |                               | trial.run()                                      | #01：Oracle 第一次做 Task A
            |                          |                               |   self._prepare()                                |
            |                          |                               |     self.agent_environment.start(...) [+]        | H03 从这里展开
            |                          |                               |     self.agent_environment.run_healthcheck()     |
            |                          |                               |     self._upload_injected_skills()               |
            |                          |                               |     self.agent.setup(environment=...)            |
            |                          |                               |   _prepare() returns                             | H02 到这里结束
            |                          |                               |   ...                                            |
            |                          |                               |   return self.result                             |
 [4]        |                          |<-- TrialResult x 24 ----------|                                                  |
 [5]        |<-- JobResult ------------|                               |                                                  |
```

看 `self.agent_environment.start(...) [+]`。外层 Trial 正等待这次调用返回；下面三节沿同一个 #01 追踪请求、就绪与保存。

## 2. 章中 · 打开 OpenSandboxEnvironment.start()

**章中主干图 · 展开 #01 的一次 start()**

```text
                         Harbor process                                  || Remote                      | 注释
Trial #01       OpenSandboxEnvironment        Python SDK                 || OpenSandbox Server          |
    |                    |                         |                     ||             |               |
    |-- start() -------->|                         |                     ||             |               |
    |                    | _create_sandbox(sdk)    |                     ||             |               |
    |                    |-- Sandbox.create(...) ->|                     ||             |               | 2.1 申请沙箱，参数见下表
    |                    |                         |-- POST /sandboxes ---------------->|               |
    |                    |                         |<-- response.id --------------------|               | 服务端返回沙箱 ID
    |                    |                         |                     ||             |               |
    |                    |                         |-- get_sandbox_endpoint(id, ...) -->|               |
    |                    |                         |<-- execd_endpoint -----------------|               | 按 ID 查到这份沙箱的执行服务地址
    |                    |                         |                     ||             |               |
    |                    |                         | Sandbox(...)        ||             |               |
    |                    |<-- sandbox -------------|                     ||             |               | 局部变量 sandbox 接住句柄
    |                    |                         |                     ||             |               |
    |                    | _wait_until_ready(sandbox) [+]                ||             |               | 2.2 默认用句柄等待就绪
    |                    | return sandbox          |                     ||             |               |
    |                    |                         |                     ||             |               |
    |                    | self._sandbox = sandbox |                     ||             |               | 2.3 调用方 start() 保存同一个句柄
    |                    | prepare directories/files                     ||             |               |
    |<-- start() returns-|                         |                     ||             |               | 返回 None，回到 H02 的 Trial._prepare()
```

<details open>
<summary><strong>2.1 Harbor → OpenSandbox Server · 申请什么，向谁申请？</strong></summary>

```python
sandbox = await sdk["Sandbox"].create(...)
```

右边发起创建请求，左边的 `sandbox` 接住 SDK 返回的本地句柄。`...` 中本节关心三个参数：

| 问题 | Harbor 传入什么？ | 谁用它做什么？ |
| --- | --- | --- |
| **向谁申请？** | `connection_config` | SDK 按 `domain` 连接 OpenSandbox Server。未显式配置 `domain` 时，Harbor 读取 `OPENSANDBOX_DOMAIN`。 |
| **申请什么？** | 镜像、`resource` | Server 根据请求中的镜像和资源规格创建沙箱。 |
| **属于哪次会话？** | `metadata["session_id"]` | Harbor 给本次申请附上会话标识。Server 返回的 `response.id` 则标识实际创建的沙箱。 |

SDK 用 `domain` 找到 Server，创建后根据返回的沙箱 ID 查询 `execd_endpoint`。**2.1 拿到句柄，2.2 接着用它判断执行端是否就绪。** [连接配置](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L239) · [Harbor 请求创建](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L403) · [SDK 取得 ID 并绑定端点](https://github.com/opensandbox-group/OpenSandbox/blob/a4f445319d4c60894c031fe15e5f4ff829abc750/sdks/sandbox/python/src/opensandbox/sandbox.py#L720) · [HTTP 请求路径](https://github.com/opensandbox-group/OpenSandbox/blob/a4f445319d4c60894c031fe15e5f4ff829abc750/sdks/sandbox/python/src/opensandbox/api/lifecycle/api/sandboxes/post_sandboxes.py#L38)

</details>

<details open>
<summary><strong>2.2 _wait_until_ready() · 拿到句柄后，Harbor 在等什么？</strong></summary>

```python
# _create_sandbox() 中
await self._wait_until_ready(sandbox)

# _wait_until_ready() 内部
healthy = await sandbox.is_healthy()
```

1. **为什么等？** 已经知道 `execd_endpoint`，还要确认这个地址上的执行服务能响应。
2. **等到什么时候？** 默认路径下，`healthy` 为 `True` 就结束等待。暂未就绪则稍后再探测；若沙箱已失败、已终止或等待超时，则报错。

**接到 2.3：** 内层 `_wait_until_ready()` 结束等待，外层 `_create_sandbox()` 执行 `return sandbox`。

<details open>
<summary>源码回查 · 等待间隔与失败清理</summary>

- 默认每隔 2 秒再次检查，受就绪超时约束。[默认间隔](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L75) · [轮询](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L459)
- 等待失败或取消时，Harbor 会尽力清理已经创建的沙箱，再传播异常。[失败清理](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L429)

</details>

</details>

<details open>
<summary><strong>2.3 start() · 谁接住这个句柄，为什么要保存它？</strong></summary>

```python
self._sandbox = await self._create_sandbox(sdk)
```

3. **保存句柄。** 等号右边包含 2.1 的创建和 2.2 的就绪等待。它返回后，左边的 `self._sandbox` 接住同一个 SDK 对象。[保存句柄](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L518)
4. **使用句柄。** Harbor 随即用 `self._sandbox.files.create_directories(...)` 准备目录。`start()` 完成初始化后返回，H04 再通过同一对象的 `self._sandbox.commands` 执行命令。[目录与文件初始化](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L533)

</details>

<details open>
<summary><strong>2.4 章中收束 · start() 怎样返回，Trial 接下来还做什么？</strong></summary>

```text
        Harbor CLI               Job / JobPlan                 TrialQueue / Trial                                         | 注释
            |                          |                               |                                                  |
 [1]        |-- JobConfig ------------>|                               |                                                  |
 [2]        |                          | build TrialConfig x 24        |                                                  |
 [3]        |                          |-- submit_batch(configs) ----->|                                                  |
            |                          |                               | trial.run()                                      | H01：跟进 #01
            |                          |                               |   self._prepare()                                | H02：Trial 准备阶段
            |                          |                               |     self.agent_environment.start(...)            | H03：打开启动调用
            |                          |                               |       _create_sandbox(sdk)                       |
            |                          |                               |         sandbox = await Sandbox.create(...)      | H03 §2.1：取得 SDK 句柄
            |                          |                               |         await _wait_until_ready(sandbox)         | H03 §2.2：默认探测执行端
            |                          |                               |         return sandbox                           |
            |                          |                               |       self._sandbox = sandbox                    | H03 §2.3：保存同一个句柄
            |                          |                               |       ...                                        | 目录、权限、任务环境文件见 §2.3 源码入口
            |                          |                               |     start() returns                              | 返回 H02 §2.2
            |                          |                               |     self.agent_environment.run_healthcheck()     |
            |                          |                               |     self._upload_injected_skills()               |
            |                          |                               |     self.agent.setup(environment=...)            |
            |                          |                               |   _prepare() returns                             | Trial 准备完成
            |                          |                               |   ...                                            |
            |                          |                               |   return self.result                             |
 [4]        |                          |<-- TrialResult x 24 ----------|                                                  |
 [5]        |<-- JobResult ------------|                               |                                                  |
```

回看本章主干图：2.1 取得句柄，2.2 检查就绪，2.3 保存同一个句柄。`start()` 完成其余初始化后返回，接下来的环境检查、按需注入 skills 和 Agent setup 回到 [H02 的准备流程](../step-002-agent-environment/README.md)。

</details>

## 3. 章末继承图 · 已准备好的 Environment 怎样接到下一条命令？

将沙箱启动与就绪收起，保留两处交接：Trial 在 setup 和 run 阶段传入同一个 Environment。图中的 agent.run 概括普通单 Agent 路径，#01 实际选中 Oracle。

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

- **回看外层 Job。** `[1]–[5]` 的配置展开、队列放行和结果汇总见 [H01](../step-001-job-lifecycle/README.md)。
- **回看准备阶段。** Trial 怎样交付 Environment 见 H02 §2.2；沙箱怎样创建、就绪和保存见本章 §2.1–2.3。2.4 将两层接回同一张图。
- **接到 H04。** 章首原样继承上图，只打开任务阶段的 `[+] environment.exec(command=...)`，沿一次 `pwd` 追踪请求与输出。验证、收尾和返回整批结果留给 H05。

源码静态核对使用 Harbor `500af913` 和 OpenSandbox SDK `a4f445319` 两份本地快照。本例未启动远端沙箱。
