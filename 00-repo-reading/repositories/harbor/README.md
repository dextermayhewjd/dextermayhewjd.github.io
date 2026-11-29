# Harbor 源码阅读 · 从一次 Job 到最终结果

## 从哪里开始？

从 `harbor run` 启动一次普通评测。用户给出任务、Agent、环境和运行参数后，Harbor 怎样组织这些尝试？一次 Trial 怎样执行、验证和收尾？最后用户拿到怎样的 Job 结果？

先从 Job 看全程，再选一个 Trial 展开。后续用 OpenSandbox 作为具体 Environment 后端，跟踪创建、命令执行和释放。

## 项目架构 · 整批评测怎样展开成单次尝试，又怎样收回结果？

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

## 整体位置 · 一次运行从哪里出去，又回到哪里？

```text
harbor run
  → JobConfig → Job.create(config) → Job.run()
      │
      ├─ 运行本批 Trial
      │    ├─ Trial A
      │    │    ├─ 准备 Environment，交给 Agent
      │    │    │    └─ Environment.start()
      │    │    ├─ Agent 执行任务，使用 Environment.exec(...)
      │    │    ├─ 验证、收尾
      │    │    └─ TrialResult
      │    └─ 其他 Trial → 各自的 TrialResult
      │
      └─ 汇总 Trial 结果 → JobResult
```

本图跟随启用验证的普通运行。`Job` 组织整批评测，`Trial` 表示其中的一次尝试。H01 先看分发与返回；H02–H04 打开 Trial A；H05 回到 Job 汇总结果。

## Harbor 阅读步骤

| 步骤 | 本步要弄清什么 | 停在哪里 |
| --- | --- | --- |
| [H01 · 一个 Harbor Job 怎样跑完？](topics/01-trial-sandbox-backend/steps/step-001-job-lifecycle/README.md) | CLI 怎样创建 Job？任务、尝试次数和并发配置分别怎样影响 Trial 的组织与执行？ | 在总图上指出分发 Trial 和汇总结果的位置。 |
| [H02 · Trial 怎样连接 Agent 与 Environment？](topics/01-trial-sandbox-backend/steps/step-002-agent-environment/README.md) | 选定一份 Trial，怎样准备 Environment，并把同一对象交给 Agent？ | `agent.setup(environment=...)` 收到已启动的环境。 |
| [H03 · Environment.start() 怎样取得沙箱？](topics/01-trial-sandbox-backend/steps/step-003-opensandbox-start/README.md) | 展开 H02 的启动调用，跟踪 OpenSandbox 适配器的创建请求、就绪检查与句柄保存。 | Harbor 能使用本次沙箱。 |
| [H04 · 一条 pwd 怎样取回输出？](topics/01-trial-sandbox-backend/steps/step-004-opensandbox-exec/README.md) | 跟踪 `Environment.exec()` 发送的命令、执行端点和返回结果。 | 输出回到 Trial 一侧。 |
| H05 · Trial 结束后，Job 怎样拿到最终结果？ | 跟踪验证结果、环境释放和 TrialResult，回到 Job 看多份结果怎样汇总。 | 得到这次运行的 JobResult。 |

<a id="current-reading"></a>

**当前接续：H04 第一版试读。** 沿 H03 章末的 `[+] Environment.exec(...)` 进入，跟踪一次命令的请求与返回。[进入 H04](topics/01-trial-sandbox-backend/steps/step-004-opensandbox-exec/README.md)

**跨项目阅读顺序：** Harbor H03（取得句柄）→ H04（通过句柄发送一次命令）→ OpenSandbox O01（服务端创建工作负载）→ O02（解析执行端点）。在 O02 看到 Pod IP、Service DNS 或 Ingress 时，回查 Kubernetes，对照 `pods/exec` 与 `execd` 的请求路径。之后回 Harbor H05 补释放与回收，再进入 O03 核算控制面压力。

**源码版本。** 本地 checkout 位于 `/home/fredkeira/projects/harbor`。H02 及下面的定位链接依据提交 `500af91374dcc43b59fac54cf90295646617b14d`。后续正式阅读版本待确认，再按该版本核对函数和行号。[CLI 创建 Job](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/cli/jobs.py#L2404) · [Job.run](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/job.py#L1095)

## 后续交接 · OpenSandbox 服务端

| 后续步骤 | 从 Harbor 接过什么问题 |
| --- | --- |
| O01 · 创建 Kubernetes 工作负载 | H03 发出创建请求后，哪个 provider 创建资源、怎样等待就绪？ |
| O02 · 解析端点并执行命令 | H04 的命令发往哪里？直连和 Server Proxy 各产生哪些请求？ |
| O03 · 并发 Trial 对控制面的压力 | 汇总 H03–H05 的创建、探测、执行和回收操作，判断哪些到达 kube-apiserver、频率受什么影响。 |

相关资料：[Kubernetes 六个单元](../kubernetes/topics/01-agent-sandbox-pod/scope.md) · [Agent Sandbox 项目入口](../agent-sandbox/README.md) · [Dressage 与 Harbor 的接口记录](../dressage/references/harbor-sandbox-interface-map.md)
