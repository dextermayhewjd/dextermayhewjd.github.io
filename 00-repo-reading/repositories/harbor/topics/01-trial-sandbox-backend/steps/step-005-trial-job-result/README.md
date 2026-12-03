# H05 · 一条命令执行完后，这次 Trial 怎样收尾，整批 Job 怎样取得结果？

[Harbor 阅读路线](../../../../README.md) · [回看 H04](../step-004-opensandbox-exec/README.md) · [本步交流记录](flow.md)

H04 的 `pwd` 把输出和退出码交回 Oracle。现在继续跟 Task A 的第 #01 次尝试：谁验证任务结果？H03 保存的沙箱句柄何时释放？这一份结果又怎样回到整批评测？

## 0. 读前定位 · 从一条命令回到整批 Job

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
<summary><strong>整体位置 · 沿 #01 的 TrialResult 返回外层 Job</strong></summary>

```text
harbor run
  → JobConfig
  → Harbor Job                                         H01 · 整批评测
      │  组织整批评测：安排多少次 Trial、同时运行几次、怎样收回结果
      │
      ├─ 选中 #01：Oracle 第一次做 Task A
      │    │
      │    ├─ Trial 准备 Environment，再交给 Agent      H02 · 准备 Trial
      │    │    └─ 打开 Environment.start()             H03 · 取得句柄
      │    │
      │    ├─ Agent 通过 Environment.exec() 执行命令    H04 · 执行命令
      │    │
      │    └─ Verifier 检查结果，Trial 收尾             H05 / 共 5 步  ← 当前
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
| [H03 · 取得句柄](../step-003-opensandbox-start/README.md) | 放大 H02 里的 Environment.start() | 选择 OpenSandbox 时，创建请求发给谁，何时可以使用沙箱？ |
| [H04 · 上一步](../step-004-opensandbox-exec/README.md) | 跟进已就绪环境中的一次 exec() | 一条 pwd 怎样送达执行端，输出怎样回到 Trial？ |
| **H05 · 本章** | 沿 TrialResult 回到外层 Job | 验证结果、环境释放和整批汇总怎样接起来？ |

从 H04 接回 #01，沿验证与收尾读到 CLI 取得 JobResult。

</details>

## 1. 章首 · 接住 H04 留下的“验证与收尾”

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

从 #01 的 `agent.run(...)` 返回处往下读，展开上图的“验证与收尾”。本章单步任务在 `task.toml` 的 `[verifier]` 下显式设置 `environment_mode = "separate"`。图中的 Agent env 和 Verifier env 是两个 OpenSandboxEnvironment 实例，各自持有自己的 SDK 沙箱句柄。

## 2. 章中 · 谁验证这次尝试，谁释放沙箱？

```text
Trial #01                 Agent env             Verifier env          Verifier          OpenSandbox SDK      | 注释
|-- collect artifacts --->|                     |                     |                 |                    | 2.1 从 Agent 环境收集制品
|<-- artifacts -----------|                     |                     |                 |                    | 制品保存在 Trial 目录
|-- stop(delete=...) ---->|                     |                     |                 |                    | 收尾 H03 启动的 Agent 环境
|                         |-- self._sandbox.kill() ------------------------------------>|                    | delete=True 时终止 Agent 沙箱
|                         |-- self._sandbox.close() ----------------------------------->|                    | 关闭 Agent 的 SDK 句柄
|                         | self._sandbox=None  |                     |                 |                    | 清空 Agent 环境的句柄引用
|                         |                     |                     |                 |                    |
|-- start() ----------------------------------->|                     |                 |                    | 启动独立验证环境
|                         |                     |-- Sandbox.create(...) --------------->|                    | 为 Verifier 申请另一份沙箱
|                         |                     |<-- sandbox ---------------------------|                    | 就绪后保存验证环境自己的句柄
|-- upload artifacts -------------------------->|                     |                 |                    | 2.1 将本地制品上传到独立验证环境
|-- run verifier ---------------------------------------------------->|                 |                    | 2.2 任务脚本检查制品，按规则写出奖励
|<-- VerifierResult --------------------------------------------------|                 |                    | Harbor 读取奖励文件，取得本次评分
|-- stop(delete=...) -------------------------->|                     |                 |                    | 退出验证环境上下文
|                         |                     |-- self._sandbox.kill() -------------->|                    | delete=True 时终止验证沙箱
|                         |                     |-- self._sandbox.close() ------------->|                    | 关闭 Verifier 的 SDK 句柄
|                         |                     | self._sandbox=None  |                 |                    | 清空验证环境的句柄引用
|                         |                     |                     |                 |                    |
| set verifier_result     |                     |                     |                 |                    | 外层调用返回后，评分写入 TrialResult
| _finalize()             |                     |                     |                 |                    | 保存结果文件，发出 END
| return self.result      |                     |                     |                 |                    | 接到 2.3：#01 交回 TrialResult，Job 收集各次结果
```

### 2.1 制品怎样从 Agent 沙箱进入验证沙箱？

假设 Task A 要求提交一份程序。任务可以收集多个文件或目录。下面的名称和路径用于示意，沿着其中的 `solution.py` 读一遍：

```text
Trial #01
├── Agent 沙箱 · 产生制品
│   ├── solution.py       本例要验证的程序
│   ├── output.json       可选：程序生成的输出
│   └── reports/          可选：一组报告
├── Trial 本地目录 · 保管制品
│   └── artifacts_dir/    收集配置选中的文件；随后可以停止 Agent 环境
└── 独立验证沙箱 · 消费制品
    └── 制品目录          Harbor 上传选中的文件，评分脚本可以读取 solution.py
```

源码中，`artifacts_dir` 指向已经收集好的本地制品，`target_env` 是新启动的验证环境。两者在这次调用里接起来：

```python
await self._artifact_handler.upload_artifacts(
    target_env,
    artifacts_dir=artifacts_dir,
    source_artifacts_dir=self.agent_env_paths.artifacts_dir,
    target_artifacts_dir=env_paths.artifacts_dir,
    artifacts=artifacts,
)
```

到这里，验证环境已经能读取本次提交的程序。下一步才按题目的规则判分。[收集与停止顺序](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/trial/single_step.py#L38) · [上传制品](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/trial/trial.py#L1062)

### 2.2 一份制品怎样变成一次 Trial 的评分？

打开主图的 `run verifier`。假设 Task A 的作者规定：测试全部通过给 1 分，否则给 0 分。本例只跟 #01，假设它通过了全部测试。

```text
Harbor Verifier          tests/test.sh            reward.txt          | 注释
|-- run ---------------->|                        |                   | 在独立验证环境中运行任务脚本
|                        |-- write 1 ------------>|                   | 脚本测试 solution.py，写出本次得分
|<-- read 1 --------------------------------------|                   | Harbor 读取奖励文件
|  VerifierResult(rewards={"reward": 1})          |                   | 返回本次评分
```

任务脚本也可以用 `reward.json` 写入具名奖励。Harbor 内置 Verifier 优先读取 `reward.json`，其次读取 `reward.txt`；两者都缺失会报错。[奖励文件的读取与返回](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/verifier/verifier.py#L299)

得到评分后，Harbor 退出独立验证环境，调用第二次 `stop()`。清理结束，外层赋值才完成（参数省略）：

```python
self.result.verifier_result = await self._run_separate_verifier(...)
```

`_finalize()` 再把 #01 的完整记录保存到 Trial 的 `result.json`，发出 END。此时 Job 能拿到这次尝试的 `TrialResult`，其中已经有奖励 1。[验证环境收尾](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/trial/trial.py#L1145) · [Trial 保存结果](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/trial/trial.py#L667)

### 2.3 多份 TrialResult 怎样算出 JobResult.stats？

沿 H01 的 [4] 回到外层。Job 把恢复运行时已有的结果和本轮队列返回的结果合并。列表中的每一项都是一次尝试的记录，包含任务名、Agent 信息、验证结果及已记录的异常等。

```python
combined_trial_results = self._existing_trial_results + trial_results
final_stats = JobStats.from_trial_results(
    combined_trial_results,
    n_total_trials=len(self._trial_configs),
    n_retries=self._n_retries,
)
```

| 统计项 | 数据从哪里来？ |
| --- | --- |
| 执行进度 | 收到的 TrialResult 计入完成数。Job 维护计划总数、运行数和重试数，并据此计算等待数。 |
| 评测表现 | 按 Agent、模型和数据集归组。配置的指标读取同组有效奖励；pass_at_k 还按任务名识别同一道题的多次尝试。 |
| 错误分布 | 读取 Trial 记录的异常，按异常类型归集对应的 Trial 名称。 |
| 模型用量 | 单步任务从 agent_result 读取已记录的输入、缓存、输出 token 和费用，再跨 Trial 求和。 |

**以 pass@2 为例。** 同一评测组里，Task A 三次有效尝试的奖励分别是 1、0、0。从三次里选两次，共有三种组合，其中两种包含成功尝试，所以这道题的 pass@2 是 2/3。这个 Harbor 版本要求同组有效尝试各有一个二值奖励，并有足够的尝试次数；例如奖励 0.8 可以参与适用的均值指标，但该组不会生成 pass_at_k。[按任务计算 pass_at_k](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/utils/pass_at_k.py#L7)

Job 补齐配置指标和 pass_at_k 后，将整批统计与逐次明细一并交回调用方：

```python
self._job_result.stats = final_stats
self._job_result.trial_results = combined_trial_results
```

[Job 汇总代码](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/job.py#L1178) · [逐次统计的数据来源](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/models/job/result.py#L125)

<details open>
<summary><strong>2.4 章中收束 · #01 的制品和评分怎样回到整批 Job？</strong></summary>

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
            |                          |                               |       await environment.exec(command=...)                 | H04 用 pwd 代入 command
            |                          |                               |         self._sandbox.commands.run(...)                   | 沿用 H03 的句柄
            |                          |                               |         POST /command -> execd                            |
            |                          |                               |         Execution -> ExecResult                           | 输出与退出码交回 Oracle
            |                          |                               |     await self._collect_artifacts(...)                    | 2.1 制品从 Agent 沙箱收回 Trial 目录
            |                          |                               |     await self._stop_agent_environment()                  | 停止 Agent 环境
            |                          |                               |     self.result.verifier_result =                         | 2.2 右侧调用返回后，评分写入 #01
            |                          |                               |       await self._run_separate_verifier(...)              | 展开独立验证的正常路径
            |                          |                               |         start target_env; upload_artifacts(...)           | 启动验证环境，将制品传入新沙箱
            |                          |                               |         test.sh -> reward file -> VerifierResult          | 脚本写奖励，Harbor 读取评分
            |                          |                               |         stop target_env                                   | 退出验证上下文，关闭验证环境
            |                          |                               |   self._finalize()                                        | 保存本次 result.json 并发出 END
            |                          |                               |   return self.result                                      | 交回 #01 的 TrialResult
 [4]        |                          |<-- TrialResult x 24 ----------|                                                           | Job 收齐各次尝试的结果
            |                          | combined_trial_results        |                                                           | 2.3 合并已有结果与本轮结果
            |                          | final_stats                   |                                                           | 汇总统计并计算评测指标
 [5]        |<-- JobResult ------------|                               |                                                           | CLI 拿到整批统计和各次明细
```

沿 §2.1 跟制品，沿 §2.2 跟评分，到 [4] 换回 Job 的视角。§2.3 的汇总发生在 [4] 收齐 TrialResult 和 [5] 返回 JobResult 之间。

</details>

## 3. 章末累计图 · 从 JobConfig 到 JobResult

```text
        Harbor CLI               Job / JobPlan                 TrialQueue / Trial                                                  | 注释
            |                          |                               |                                                           |
 [1]        |-- JobConfig ------------>|                               |                                                           |
 [2]        |                          | build TrialConfig x 24        |                                                           |
 [3]        |                          |-- submit_batch(configs) ----->|                                                           |
            |                          |                               | _prepare()                                                | H02–H03：准备 Agent 环境，保存句柄
            |                          |                               | environment.exec(...) -> ExecResult                       | H04：命令结果交回 Agent
            |                          |                               | collect artifacts -> stop Agent env                       | H05：先保存制品，再停止 Agent 环境
            |                          |                               | separate verifier -> verifier_result                      | 上传制品、评分并收尾
            |                          |                               | _finalize() -> return self.result                         | 保存并交回本次 TrialResult
 [4]        |                          |<-- TrialResult x 24 ----------|                                                           | 回到整批 Job
            |                          | combined results -> stats     |                                                           | 合并 Trial 记录，算出整批统计
 [5]        |<-- JobResult ------------|                               |                                                           | 完成本轮 Harbor 路线
```

H04 的 ExecResult 交给 Agent，H05 的 TrialResult 交给 Job，最后 JobResult 交给 CLI。接下来从 Python 调用方看 OpenSandbox 怎样创建、使用和释放同一份沙箱。要追踪 H03 的请求怎样成为 Kubernetes 工作负载，可回看旧 O01。 [OpenSandbox 新首页](../../../../../opensandbox/README.md) · [旧 O01 · 创建工作负载](../../../../../opensandbox/Old%20Policy/topics/01-sandbox-lifecycle/steps/step-001-create-workload/README.md)

源码版本：Harbor `500af913`。本图是静态源码走读，24 次尝试沿用前章的教学配置。
