# H01 · 一个 Harbor Job 怎样跑完？

[项目架构与阅读路线](../../../../README.md) · [本步交流记录](flow.md)

<details open>
<summary><strong>导言 · 为什么总共跑 24 次，同时最多跑几次？</strong></summary>

从一次全新启动的普通评测开始。用户选了任务 A、B，三个 Agent，每个“任务 × Agent”搭配尝试四次，并发度设为 2。假设启用验证，24 次都正常完成。跟着这份配置看三个交接：CLI 交出什么，Job 怎样组织 24 次尝试，最后调用方拿回什么。

</details>

<details open>
<summary><strong>项目架构 · 整批评测怎样展开成单次尝试，又怎样收回结果？</strong></summary>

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
<summary><strong>整体位置 · Harbor 一次评测的五个阅读步骤</strong></summary>

```text
harbor run
  → JobConfig
  → Harbor Job                                         H01 / 共 5 步  ← 当前
      │  组织整批评测：安排多少次 Trial、同时运行几次、怎样收回结果
      │
      ├─ 选其中一次 Trial，沿它的执行过程往下读
      │    │
      │    ├─ Trial 准备 Environment，再交给 Agent      H02 · 环境怎样交给 Agent？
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
| **H01 · 本章** | 从 CLI 进入 Job，跟到 JobResult | 总共几份 TrialConfig？同时能运行几份？结果交回哪里？ |
| [H02 · 准备一次 Trial](../step-002-agent-environment/README.md) | 打开 Trial A 的准备阶段 | 谁启动环境、检查健康状态，再把环境交给 Agent？ |
| H03 · 取得沙箱 | 放大 H02 里的 Environment.start() | 选择 OpenSandbox 时，创建请求发给谁，何时可以使用沙箱？ |
| H04 · 执行命令 | 跟进已就绪环境中的一次 exec() | 一条 pwd 怎样送达执行端，输出怎样回到 Trial？ |
| H05 · 验证与收尾 | 沿 TrialResult 回到外层 Job | 验证结果、环境释放和整批汇总怎样接起来？ |

</details>

**章首图 · 一份 JobConfig 怎样变成一次整批评测？**

```text
        Harbor CLI               Job / JobPlan                 TrialQueue / Trial
            |                          |                               |
 [1]        |-- JobConfig ------------>|                               |
 [2]        |                          | build TrialConfig x 24        |
 [3]        |                          |-- submit_batch(configs) ----->|
            |                          |                               | [+] run one Trial
 [4]        |                          |<-- TrialResult x 24 ----------|
 [5]        |<-- JobResult ------------|                               |
```

<details open>
<summary><strong>读图说明 · Task、Trial、Job 各指什么？</strong></summary>

图中 `[2]` 发生在 Job 创建的准备阶段；`[3]–[5]` 跟随 CLI 调用 `Job.run()` 后的执行路径。`[+]` 暂时收起单次尝试的内部流程。

读图时先认三个词：

- **Task** 是一道题。本例有 A 和 B 两道。
- **Trial** 是某个 Agent 对某道题的一次尝试。Oracle 第一次做 A 和第二次做 A，是两次 Trial。
- **Job** 组织整批评测。本例的 24 次 Trial 都属于同一个 Job。

</details>

<details open>
<summary><strong>1. Harbor CLI → Job.create · 这份 JobConfig 规定了什么？　[1]</strong></summary>

下面展示决定数量的 JobConfig 字段；任务路径为教学示例，模型与凭据等运行配置省略。

```yaml
tasks:
  - path: ./tasks/A
  - path: ./tasks/B
agents:
  - name: oracle
  - name: openhands
  - name: claude-code
n_attempts: 4
n_concurrent_trials: 2
```

CLI 把这份配置交给 `Job.create(config)`。任务和 Agent 已经指定，下一步是把各次尝试列出来。[CLI 创建 Job](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/cli/jobs.py#L2404)

</details>

## 2. JobPlan → TrialQueue · 24 份尝试配置怎样进入执行？　[2]–[4]

<details open>
<summary><strong>2.1 JobPlan · 为什么每个 Task × Agent 搭配会生成 4 份 TrialConfig？　[2]</strong></summary>

从配置往下看。同一轮里先取 A，分别搭配三个 Agent；再取 B，搭配同样三个 Agent。每个编号代表新生成的一份 TrialConfig。

**归属：** 下面四轮都属于同一个 Job。每个编号是一份 `TrialConfig`，指定一个 Agent 对一道题的一次尝试。

```text
JobConfig
  tasks:
    - path: ./tasks/A
    - path: ./tasks/B
  agents:
    - name: oracle
    - name: openhands
    - name: claude-code
  n_attempts: 4
  n_concurrent_trials: 2

┌─ 同一个 Job：4 轮 × 每轮 6 份 = 24 份 TrialConfig
│
│  第 1 轮
│    ├─ 取 Task A：【oracle → #01，openhands → #02】，claude-code → #03
│    └─ 取 Task B：oracle → #04，openhands → #05，claude-code → #06
│
│  第 2 轮
│    ├─ 取 Task A：oracle → #07，openhands → #08，claude-code → #09
│    └─ 取 Task B：oracle → #10，openhands → #11，claude-code → #12
│
│  第 3 轮
│    ├─ 取 Task A：oracle → #13，openhands → #14，claude-code → #15
│    └─ 取 Task B：oracle → #16，openhands → #17，claude-code → #18
│
│  第 4 轮
│    ├─ 取 Task A：oracle → #19，openhands → #20，claude-code → #21
│    └─ 取 Task B：oracle → #22，openhands → #23，claude-code → #24
└─

【 】Concurrent Trials：假设队列已放行 #01 和 #02，此刻正在运行这两个 Trial。
```

**并发：** 假设 #01 和 #02 先取得名额，它们都来自第 1 轮，却已经占满 `n_concurrent_trials: 2` 的两个名额。任意一个结束，队列就可以放行下一份。

- **看一轮：** 2 道题各交给 3 个 Agent，每轮生成 6 份配置。
- **固定看 A + oracle：** 第 1、2、3、4 轮分别生成 #01、#07、#13、#19。这就是 `n_attempts: 4` 的含义。
- **看整个 Job：** 6 种搭配 × 每种尝试 4 次 = **24 份 TrialConfig**。编号表示配置生成顺序。

</details>

<details open>
<summary><strong>2.2 TrialQueue · 24 份配置一起提交，为什么同时最多运行 2 个 Trial？　[3]–[4]</strong></summary>

**回到章首图。** 从 `[3]` 提交 24 份 TrialConfig，到 `[4]` 收回 24 份 TrialResult，中间的 `[+]` 怎样做到同时最多运行两个 Trial？

```text
[3] Job 接住 2.1 生成的 24 份 TrialConfig
     │
     ├─ Job 调用 TrialQueue.submit_batch(configs)
     │    └─ 返回 24 个协程，每份配置对应一个
     │
     ├─ Job 用 TaskGroup.create_task() 调度每个协程
     │
     ├─ TrialQueue._run_trial()：先取得 Semaphore(2) 的一个名额
     │    ├─ #01 已取得 → Trial.create(config) → trial.run() → TrialResult
     │    ├─ #02 已取得 → Trial.create(config) → trial.run() → TrialResult
     │    └─ 其余等待；任一名额释放，下一份即可进入
     │
     └─ Job 等待 TaskGroup 结束，再按提交顺序收集结果
[4]       → 24 份 TrialResult 回到 Job
```

图中假设 #01、#02 先取得名额，沿用 2.1 的快照。在本例的正常路径里，每份配置取得名额后才创建并运行 Trial。等整批结果回到 `[4]`，就可以收起这张图，继续读 `[5]` 的 JobResult 汇总。

| 队列设置 | 提交的配置 | 同时运行上限 |
| --- | ---: | ---: |
| 主例：n_concurrent_trials = 2 | 24 份 | 2 个 Trial |
| 只把 n_concurrent_trials 改为 3 | 24 份 | 3 个 Trial |

</details>

<details open>
<summary>源码回查 · 在哪里分别核对总数和并发度？</summary>

- [JobPlan 展开配置](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/job_plan.py#L141)：三个循环分别遍历尝试次数、任务和 Agent。
- [Job 创建 TrialQueue](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/job.py#L139) 与 [队列的并发许可](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/trial/queue.py#L45)：决定同一时刻可执行的数量。
- [批量提交并等待](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/job.py#L1323) 与 [创建并运行单次 Trial](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/trial/queue.py#L179)：从配置进入图中被收起的尝试。

</details>

<details open>
<summary><strong>3. Job.run() → CLI · 24 份 TrialResult 怎样汇总成一个 JobResult？　[4]–[5]</strong></summary>

```text
#01  → TrialResult ──┐
#02  → TrialResult ──┤
 ...                 ├──→ Job 汇总 24 份结果 → 一个 JobResult
#24  → TrialResult ──┘
```

沿 `[4]`，一次 `trial.run()` 返回一份 `TrialResult`。24 次正常完成后，Job 收回 24 份结果。源码还会合并恢复运行时已有的结果，本例是新 Job，已有结果为空。

沿 `[5]`，Job 根据合并后的结果计算整批统计，将统计和结果列表填入同一份 `JobResult` 后返回。拿到它可以分别查看：

| 想知道什么？ | 返回对象中看哪里？ |
| --- | --- |
| 本次 Job 里各次尝试的具体结果 | `job_result.trial_results`，本例有 24 项 |
| 整批运行的汇总统计 | `job_result.stats` |
| 整批何时结束 | `job_result.finished_at` |

这里描述内存中返回给调用方的对象。本地快照写 Job 级结果文件时传入了 `exclude_trial_results=True`。[收回并合并结果](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/job.py#L1178) · [填入统计、写文件并返回](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/job.py#L1220)

</details>

<details open>
<summary><strong>H01 章末全图 · 从 JobConfig 到 JobResult</strong></summary>

```text
        Harbor CLI               Job / JobPlan                 TrialQueue / Trial
            |                          |                               |
 [1]        |-- JobConfig ------------>|                               |
 [2]        |                          | build TrialConfig x 24        |
 [3]        |                          |-- submit_batch(configs) ----->|
            |                          |                               | [+] run one Trial
 [4]        |                          |<-- TrialResult x 24 ----------|
 [5]        |<-- JobResult ------------|                               |
```

**接到 H02。** 图中的两个 24 分别对应配置和结果：24 份配置按并发上限 2 执行，最终交回 24 份尝试结果。下一章打开 `[+]`，只选任务 A 的一次尝试，追踪它怎样准备 Environment，再把同一个环境交给 Agent。

源码静态核对基于本地快照 `500af913`；24 次尝试是教学示例，正式选读的发行版仍待确认。

</details>
