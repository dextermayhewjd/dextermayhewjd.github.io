# H02 · Trial 怎样把已启动的 Environment 交给 Agent？

[回到 Harbor 阅读路线](../../../../README.md) · [本步交流记录](flow.md)

从 Harbor Job 跟进其中一次普通 Trial：Agent 要在一个沙箱里做题，谁选环境、谁等它启动、谁把它交给 Agent？本步读到 Agent 收到环境为止。

## 0. 读前定位 · H02 在 Harbor 的五步路线中在哪里？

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
<summary><strong>整体位置 · 从 H01 的队列进入 #01 的准备阶段</strong></summary>

```text
harbor run
  → JobConfig
  → Harbor Job                                         H01 · 上一章
      │  组织整批评测：安排多少次 Trial、同时运行几次、怎样收回结果
      │
      ├─ 选中 #01：Oracle 第一次做 Task A
      │    │
      │    ├─ Trial 准备 Environment，再交给 Agent      H02 / 共 5 步  ← 当前
      │    │    └─ 打开 Environment.start()             H03 · 怎样取得可用沙箱？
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
| **H02 · 本章** | 打开 #01 的准备阶段 | 谁启动环境、检查健康状态，再把环境交给 Agent？ |
| H03 · 取得沙箱 | 放大 H02 里的 Environment.start() | 选择 OpenSandbox 时，创建请求发给谁，何时可以使用沙箱？ |
| H04 · 执行命令 | 跟进已就绪环境中的一次 exec() | 一条 pwd 怎样送达执行端，输出怎样回到 Trial？ |
| H05 · 验证与收尾 | 沿 TrialResult 回到外层 Job | 验证结果、环境释放和整批汇总怎样接起来？ |

H01 跟到队列放行一次尝试。H02 从 #01 的 `trial.run()` 进入准备阶段，跟到 `agent.setup(environment=self.agent_environment)`。H03 再放大这段准备流程中的 `Environment.start()`。

</details>

## 1. 章首 · 接回 H01：队列放行 #01 后，接下来发生什么？

```text
        Harbor CLI               Job / JobPlan                 TrialQueue / Trial
            |                          |                               |
 [1]        |-- JobConfig ------------>|                               |
 [2]        |                          | build TrialConfig x 24        |
 [3]        |                          |-- submit_batch(configs) ----->|
            |                          |                               | [+] run one Trial  ← 本章展开 #01 的准备阶段
 [4]        |                          |<-- TrialResult x 24 ----------|
 [5]        |<-- JobResult ------------|                               |
```

`#01` 是 Oracle 第一次做 Task A。队列取得并发许可后，使用这一份配置创建 Trial，再调用 `trial.run()`。H02 进入其中的准备阶段，读到 Oracle 收到 Environment 为止；图中 `[4]` 的结果收集还在后面。

## 2. 章中 · 打开 #01 的准备阶段：Oracle 开始做题前，Trial 做了什么？

<details open>
<summary><strong>2.1 TrialQueue → Trial.create · #01 带着哪份配置进入 Trial？</strong></summary>

从章首图的 `[3]` 接到 `[+]`。这份 TrialConfig 指定任务 A、Oracle 和本次环境配置。沿着工厂创建的两个对象往下读。[取得许可后创建并运行 Trial](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/trial/queue.py#L179)

| Trial 持有的对象 | 根据什么创建 | 在本步做什么 |
| --- | --- | --- |
| `self.agent` | `AgentFactory.create_agent_from_config(...)` | 本例选定 Oracle；准备阶段把环境传入它的 setup。 |
| `self.agent_environment` | `EnvironmentFactory.create_environment_from_config(...)` | 提供本次 Trial 的环境接口。本专题后续跟 OpenSandbox 适配器。 |

创建 Python 环境对象和创建远端沙箱发生在不同位置。先看工厂把对象保存到哪个属性，再进准备阶段找 `start()`。[Agent 工厂](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/trial/trial.py#L1360) · [环境工厂](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/trial/trial.py#L1492)

</details>

<details open>
<summary><strong>2.2 Trial.run → Trial._prepare · 环境怎样启动，又怎样交给 Oracle？</strong></summary>

```text
trial.run()
  └─ await self._prepare()                             ← H02 本次展开
       ├─ await self._setup_agent_environment()
       │    └─ await self._start_agent_environment()
       │         └─ await self.agent_environment.start(...)  [+] H03 从这里展开
       ├─ await self.agent_environment.run_healthcheck()
       ├─ await self._upload_injected_skills()          有配置且有目标目录时上传
       └─ await self._setup_agent()
            └─ await self.agent.setup(environment=self.agent_environment)
```

**从哪个对象出发，又把哪个对象交给 Agent？** 对照 `start(...)` 和最后的 `setup(...)`：Trial 等待 `self.agent_environment` 启动，完成健康检查及按需注入后，把同一个环境对象交给 Oracle。当前源码中 `OracleAgent.setup()` 接受该参数后直接返回。接下来 `Trial.run()` 才进入实际执行阶段。

图中展开本例的单 Agent 正常路径，折叠了能力检查、用户上下文和超时包装。[Trial.run](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/trial/trial.py#L608) · [准备流程](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/trial/trial.py#L648) · [启动环境](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/trial/trial.py#L1884) · [注入 skills](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/trial/trial.py#L1846) · [交给 Agent](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/trial/trial.py#L1914) · [Oracle 的 setup](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/agents/oracle.py#L55)

</details>

## 3. 章末 · 把 #01 的准备过程放回整个 Job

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

**`_prepare()` 返回时，Oracle 已收到准备好的 Environment；`#01` 还要执行任务、验证和收尾，随后才交回自己的 `TrialResult`。**
