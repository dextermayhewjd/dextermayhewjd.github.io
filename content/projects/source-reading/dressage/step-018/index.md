---
title: "018 · Harbor 怎样取得并使用 Agent Sandbox"
weight: 19
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

跟随一个 Trial，看谁选择环境、谁保存本次沙箱的句柄、谁决定停止时机，以及谁实际释放 Claim。最后能指出哪些操作已有实现，哪些需要适配，哪些行为需要实测。Harbor 源码基线为 v0.25.0（fdba28fc）；停止调用另已核对 Dressage 锁定的 Harbor v0.18.0。具体沙箱实现取自上游 PR #2125 的 c00d77bd，三者的组合运行仍待验证。

### 2. 入口与前情

| 之前读到哪里 | Step 018 从那里接什么 |
|---|---|
| [Step 010 · Dressage 发起 Harbor Job](/projects/source-reading/dressage/step-010/) | 取本轮 Job 的环境配置，接到 Harbor 工厂选类。 |
| [Step 013 · 启动交接](/projects/source-reading/dressage/step-013/#card-trial-_start_agent_environment) · [Step 013 · 环境停止接口](/projects/source-reading/dressage/step-013/) | 读 BaseEnvironment.stop 的 delete 参数，回本步看具体实现。 |
| [Step 015 · 正常评测](/projects/source-reading/dressage/step-015/) | 看 verifier 是否还需要原环境，回本步看停止委派。 |
| [Step 016 · 取消后的共同收尾](/projects/source-reading/dressage/step-016/) | 看 _finalize 为什么再次调用停止入口，回本步看适配器如何处理句柄。 |

### 3. 核心骨架

#### 3.1 整体位置

读图时看两种标记。**Step 编号**标在关键函数旁，说明在哪一步读过这项职责；**方括号编号**对应本步 3.2 阅读表。连续几行属于同一段时合并标注，换到另一步才重新标。

```python
Slime rollout hook → Dressage generate_rollout_harbor_sync（API 评估也可从 Job 进入）
  → _run_harbor_rollout → _run_round → _run_partition              Step 010 · Dressage 发起 Job
    → _temporary_job_config → _CREATE_JOB → plugin.on_job_start → Harbor Job.run
      → TrialQueue → 创建 Trial                                    Step 012 · 配置变成 Trial
        → _init_agent_environment        Step 013 · Trial 取得环境对象
          → create_environment_from_config                         [1] 选择环境类
            → 外部类分支：import_class → 构造实例交回 Trial             [1.1] 类从哪里来
      → Trial.run                                                  Step 011 · 正常生命周期
        → _prepare → _start_agent_environment → environment.start   Step 013 → 本步 [2] · 等待环境就绪
          → 适配器创建 Claim，保存 _sandbox，按 Pod 名绑定 _transport [3.1] 句柄来路
        ├─ try：SingleStepTrial._run()                             Step 011 · 单次 Trial 的执行顺序
        │   ├─ _run_agent()                                        Step 014 · Harbor 委派 Agent 执行
        │   │   └─ OracleAgent.run()                               [3] 本步冒烟用例的参考解法
        │   ├─ _upload_agent_logs()                                Step 015 · 日志与产物
        │   ├─ _collect_artifacts(...)
        │   ├─ _stop_agent_environment()     仅 SEPARATE：评测前停
        │   ├─ _run_verifier()               两种模式都在这里评测   Step 015 · 评测
        │   └─ _stop_agent_environment()     仅 SHARED：评测后停   Step 011 · 正常路径的停止时机
        │       └─ AgentSandboxEnvironment.stop(delete)            Step 018 [3.2] · 未标记停止时，按 delete 处理 Claim
        ├─ except：SingleStepTrial._recover_outputs()              Step 016 · 取消或失败后恢复
        │   ├─ _sync_agent_output(...)
        │   ├─ _collect_artifacts(...)
        │   └─ _stop_agent_environment()
        └─ finally：Trial._finalize()                              Step 016 · 共同收尾
            ├─ try 中 _close_bridge()，其 finally 中 _stop_agent_environment()
            ├─ 设置 finished_at，写 result.json
            └─ _emit(TrialEvent.END) → Dressage 插件收尾
    ← JobResult → plugin.on_job_end → 结果转换                      Step 015 · Job 结果转 Sample

[4] 验证位置：沿同一次 Trial 对照命令结果、产物和停止后的集群资源状态（待实测）。
```

**当前沿 SHARED 分支读。** `_collect_artifacts`、`_stop_agent_environment` 和 `_run_verifier` 都由 `SingleStepTrial._run` 直接调用。树中同一缩进表示同一调用者，上下顺序表示先后；两处 stop 各有模式条件，一次正常 Trial 只走其中一处。图按 Harbor v0.25.0 裁剪；Dressage 锁定的 v0.18.0 也有这两个停止位置，该版的 `_finalize` 直接调用停止方法。正常路径 v0.25.0 · [正常路径 v0.18.0](https://github.com/harbor-framework/harbor/blob/v0.18.0/src/harbor/trial/single_step.py#L38-L55) · [共同收尾 v0.18.0](https://github.com/harbor-framework/harbor/blob/v0.18.0/src/harbor/trial/trial.py#L386-L390)

**图中在 SHARED 处展开一次，其他停止位置也调用同一个 Harbor 方法。** Harbor 的停止方法检查标记后，通过 `Trial.agent_environment` 委派给后端实例的 `stop(delete)`。该实例用 `_sandbox` 找到本次领取。Dressage 插件在 END 关闭的是模型访问路由。

#### 3.2 阅读顺序与入口

**本轮源码读到 [3.2] 即可收束。** SDK 用 Claim 名和 namespace 提交删除请求；[4] 留待核对同一次 Trial 的 reward 以及 Claim、Pod 的实际状态。想回查 Harbor 调用时机，可用上方“入口与前情”中的旧步骤链接。

| 阅读顺序与问题 | 从哪里进入 | 读到哪里停、返回哪里 |
|---|---|---|
| [1] 回看 · 配置怎样选出具体的环境对象？ | [EnvironmentFactory.create_environment_from_config 函数卡](#card-environmentfactory-create_environment_from_config) | 顺着 import_path 看加载类、调用构造器和返回实例。回到 Trial，区分取得 Python 对象与等待沙箱可用。v0.25.0 的外部类入口要求关闭 stream 模式。 |
| [1.1] 下钻 · 配置字符串怎样变成类？ | [import_class 函数卡](#card-import_class) | 按名字导入模块、取出对象、检查它是类。读完接工厂卡 ②.2 的 return，看到实例交回 Trial，再进第 2 项。 |
| [2] 已定位 · Trial 调用 start 后等什么？ | [Trial._start_agent_environment 函数卡](#card-trial-_start_agent_environment) | 读到已有实例的 start 正常完成，返回 Trial._prepare。具体后端怎样保存领取结果见 [3.1]。 |
| [3.1] 已讨论正常路径 · 创建 Claim 后，句柄和 Pod 通道存在哪里？ | [AgentSandboxEnvironment.start 函数卡](#card-agentsandboxenvironment-start) | 在 Agent 运行前看 start 的两处赋值：_sandbox 保存领取结果，_transport 绑定 Pod。读完接 [3] 的上传和执行。 |
| [3] 冒烟测试 · 为什么先用 oracle 跑一道题？ | [OracleAgent.run 函数卡](#card-oracleagent-run) | 用已知参考解法验证接入链路：启动 → 上传 → 执行 → 评分。本卡只读上传和执行。执行通道来自 [3.1]，评测与释放接 [3.2]。 |
| [3.2] 已读到删除请求 · 后端 stop 怎样用已有句柄保留或释放本次 Claim？ | [AgentSandboxEnvironment.stop 函数卡](#card-agentsandboxenvironment-stop) → [AsyncSandbox.terminate 函数卡](#card-asyncsandbox-terminate) · [② Kubernetes 删除入口](#card-asyncsandbox-terminate) | 从 start 留下的句柄读到 terminate()。能指出哪一行清空本地字段、哪一行请求删除本次 Claim，就回到 [4] 的验证位置。 |
| [4] 哪里还需要适配或验证？ | 既有接入研究 | 对照一个固定任务的命令结果、产物回收和停止语义，标明源码已有支持、版本差异与待实测行为，再决定代码改动。 |

**本轮怎么取舍**：已讨论 [3.1] 的 `_sandbox → get_pod_name() → _transport`。然后用已读的 [3] 对上这个 Pod，评分只回顾 [Step 015 的 Verifier.verify](/projects/source-reading/dressage/step-015/#card-verifier-verify) 如何交出 reward。到 [3.2] 重点读后端怎样取回同一个句柄并 terminate；Harbor 启动包装已在 Step 013 看过，取消与 finally 已在 Step 016 看过，出现对应疑问时再回查。读通到 stop 算本轮源码主线收束。[4] 的运行证据要在 Agent Sandbox 后端单独取得：同一 Trial 有评测结果，且删除模式下该 Trial 的 Claim 和绑定的 Pod 已消失；预热池保有其他 Pod 属正常供给行为。

**从 [3] 回看真实模型 Trial**：2026-11-17 已运行的 hello-world 使用 Harbor 0.18.0、Docker、Claude Code 和 MiniMax。打开同一次 Trial 的轨迹：step 1 给出创建 hello.txt 的指令，step 2 的 Write 工具调用给出目标路径与内容。随后读评分文件，值为 1。这个基线来自 Harbor Job 入口；Agent Sandbox 后端与 Slime 发起路径的实测另行核对。

{{< step-reading-panes stage="[1] 选择环境类" tables="1" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-environmentfactory-create_environment_from_config"><code>EnvironmentFactory.create_environment_from_config</code></summary>

`harbor/environments/factory.py`

**三个输入怎么分工**

| 工厂收到什么 | 它回答什么问题 | 以 Agent Sandbox 为例 |
|---|---|---|
| `config` | 这次 Trial 选哪个后端？ | 把 `import_path` 指向 Agent Sandbox 后端类。工厂看这一项决定实例化谁。 |
| `environment_dir` | 题目的环境材料放在哪里？ | 一个目录路径，里面可能有题目提供的 Dockerfile 等文件。 |
| `task_env_config` | 这道题声明了哪些环境要求？ | 例如需要多少 CPU、多少内存。这是配置数据。 |

**输出**：成功时返回一个具体后端的 Python 实例，Trial 把它存到 `self.agent_environment`。本函数随后结束；启动环境发生在稍后的 `start()` 调用。

其余输入随构造调用传下去：`environment_name`、`session_id`、`trial_paths` 标明环境和运行上下文，`logger` 与额外关键字参数提供日志和后端选项。

**使用场合**　Trial 初始化 Agent 环境，手里已有运行配置和题目环境材料。

**具体内容**　工厂整理构造参数，按配置选择外部类或内置类型，返回具体后端实例。

**本场景的输入与输出**

**先认清条件各自决定什么**

前两个独立的 `if` 分别看 CPU、内存的 enforcement policy。哪项显式设成非 `AUTO`，工厂就把哪项策略写入构造参数。两项可以同时生效，随后都走到第 407 行选类。

**当前路径：从调用另一个函数，到 Trial 接住返回值**

假设配置给出 `"k8s_agent_sandbox_harbor:AgentSandboxEnvironment"`，有效的 `stream=False`。下面三个代码块分别标出所在函数；注释注明裁剪处。

**① 在 `EnvironmentFactory.create_environment_from_config` 中，委托另一个工厂方法构造实例。**

```python
return cls.create_environment_from_import_path(  # 先执行这个方法，再把它的结果返回给 Trial
    config.import_path,
    environment_dir=environment_dir,
    task_env_config=task_env_config,
    # 其余参数省略
)
```

**② 进入 `EnvironmentFactory.create_environment_from_import_path`，看清两个表达式各自产生什么。**

```python
environment_class = import_class(import_path, label="environment")  # 返回类：AgentSandboxEnvironment
return environment_class(                                          # 调用这个类，返回本次 Trial 的实例
    environment_dir=environment_dir,
    environment_name=environment_name,
    session_id=session_id,
    trial_paths=trial_paths,
    task_env_config=task_env_config,
    logger=logger,
    **kwargs,
)
```

**②.1** 调用 `import_class` 得到类对象。字符串如何变成类，进入 import_class 函数卡。

**②.2 回到工厂的 `return environment_class(...)`**

读第二行时看括号：`environment_class` 是上一步找到的类；`environment_class(...)` 是调用这个类所得的实例。② 把实例交回 ①，① 的 `return` 直接传回同一个实例。

**③ 回到 `Trial._init_agent_environment`，看谁保存了这个实例。**

```python
self.agent_environment = EnvironmentFactory.create_environment_from_config(...)  # 实参见上方调用代码
```

此时 Trial 持有具体后端对象。稍后的启动阶段才会对这个对象调用 `start(...)`。

**两条成功路径都标注为 `-> BaseEnvironment`，实际交回哪个对象？**

| 后端入口 | 怎样选出类 | `return environment_class(...)` 的结果 |
|---|---|---|
| 外部类：`create_environment_from_import_path` | `import_class(import_path, ...)` | 示例配置成功时，得到一个 `AgentSandboxEnvironment` 实例 |
| 内置类型：`create_environment` | `_load_environment_class(type)` | 选择 Docker 时，得到一个 `DockerEnvironment` 实例 |

`-> BaseEnvironment` 表达调用方可以按共同的环境接口使用返回对象。源码中 `class DockerEnvironment(BaseEnvironment)` 给出了具体的继承例子。[内置后端构造](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/factory.py#L251-L254)

</details>

<details>
<summary id="card-import_class"><code>import_class</code></summary>

`harbor/utils/import_path.py`

**使用场合**　Trial 配置给出外部后端的导入路径，工厂需要找到可以调用的类。

**具体内容**　`import_symbol` 按模块名和属性名取出一个对象；`import_class` 检查它是类，原样交回工厂。

**本场景的输入与输出**

**① 进入 import_symbol。** 用同一个示例值沿正常路径看三行源码：

```python
# 输入：import_path = "k8s_agent_sandbox_harbor:AgentSandboxEnvironment"
module_path, symbol_name = import_path.split(":", 1)
# module_path = "k8s_agent_sandbox_harbor"
# symbol_name = "AgentSandboxEnvironment"

module = importlib.import_module(module_path)  # 得到可访问其属性的模块对象
return getattr(module, symbol_name)            # 相当于取 module.AgentSandboxEnvironment
```

**② 返回 import_class。** 下方是当前路径的源码节选。本例中 `symbol_name` 是字符串，`symbol` 是用这个名字查到的类对象。

```python
symbol = import_symbol(import_path)   # 接住上面 getattr 的返回值
if not isinstance(symbol, type):
    raise TypeError(f"Imported {label} '{import_path}' must be a class")
# 工厂未传 base，本例跳过可选的子类检查
return symbol                         # 输出：AgentSandboxEnvironment 这个类
```

返回工厂卡 ②.2。工厂在下一行调用 `environment_class(...)`，才构造本次 Trial 的实例。

**可运行的小样例**：用 Python 自带的 Counter 调用同一份 Harbor 函数。本地已验证下面两步的结果。

```python
from collections import Counter
from harbor.utils.import_path import import_class

cls = import_class("collections:Counter")
print(cls is Counter)  # True：拿到的正是模块里已有的类
print(cls("aba"))      # Counter({'a': 2, 'b': 1})：到这一行才创建实例
```

</details>

<details>
<summary id="card-trial-_start_agent_environment"><code>Trial._start_agent_environment</code></summary>

`harbor/trial/trial.py`

**使用场合**　Trial 已取得后端实例，准备阶段需要启动它。

**具体内容**　传入 force_build，按已配置的时限等待；启动超时时向上报告环境启动超时。

**本场景的输入与输出**

**① Harbor 调用谁，等多久？**

```python
async def _start_agent_environment(self) -> None:
    try:
        await asyncio.wait_for(
            self.agent_environment.start(  # 对工厂刚交回的实例调用具体后端的 start
                force_build=self.config.environment.force_build
            ),
            timeout=self._environment_build_timeout_sec,  # Harbor 限定等待时间
        )
    except asyncio.TimeoutError as exc:
        raise EnvironmentStartTimeoutError(
            f"Environment start timed out after {self._environment_build_timeout_sec} seconds"
        ) from exc
```

**② 在这句 await 里，Agent Sandbox 要做到什么？**

沿用官方示例「What runs where」的左右布局，裁剪到 `regex-log` 的一次启动。左栏是 Harbor 所在的运行进程，右栏是 Kubernetes 集群中的真实资源。[查看官方完整图](https://github.com/kubernetes-sigs/agent-sandbox/blob/main/examples/harbor-terminal-bench/README.md#what-runs-where)

```text
Harbor 运行进程                         Kubernetes 集群 / harbor namespace
──────────────────────────────────     ────────────────────────────────────
Trial 持有 AgentSandboxEnvironment      按题目的 Pod 规格复用
  └─ await environment.start(...)        SandboxTemplate   regex-log 镜像，1 CPU / 2 GiB
       │                                 SandboxWarmPool   预热副本数为 0 或 N
       │
       ├─ 为本次 Trial 申请环境 ──────→  SandboxClaim      每次 Trial 各有一个
       │                                   └─ Sandbox
       │                                        └─ Pod     这次任务的容器
       │
       └─ start 返回，Trial 继续 ←─────  Claim Ready，且容器已能接受 exec
```

**读图时分清两种归属**：同一道题再跑一次，规格相同就能复用上方的模板和池；下方是新 Trial 自己的 Claim。池里有匹配的预热 Pod 时可以直接绑定，预热副本数为零时按需创建。两条路最后都回到左栏同一个等待位置。[官方单次 Trial 示例](https://github.com/kubernetes-sigs/agent-sandbox/blob/main/examples/harbor-terminal-bench/README.md#how-one-trial-works)

**③ 等待结束，控制权交回哪里？**

正常路径返回 `None`。上层在 `finally` 里记录结束时间，随后 `Trial._prepare` 继续 Harbor 自己的健康检查。若等待超时，上层同样记录结束时间，启动异常继续向上传递。此处没有观察到后端资源的清理结果。

</details>

<details>
<summary id="card-agentsandboxenvironment-start"><code>AgentSandboxEnvironment.start</code></summary>

[`clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py`](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L261-L321)

**使用场合**　Harbor 工厂已经构造这个 Environment 实例。现在 Trial 要它为一道题准备可执行命令的环境。

**具体内容**　复用预构建镜像，确保对应模板与池存在，领取沙箱并绑定 Pod，等执行通道就绪，再准备 Harbor 需要的目录和环境文件。

**本场景的输入与输出**

以官方 `regex-log` 为例：任务提供镜像与资源规格（1 CPU、2 GiB）；环境实例已有本次 Trial 的 `session_id` 和后端配置。进入前 `_sandbox`、`_transport` 均为 `None`。下图框内是适配器直接维护的状态。

```text
Harbor Trial 等待 start()
    ↓
╔═ AgentSandboxEnvironment 实例 ═══════════════════╗
║ _pool       匹配任务规格的池名                   ║
║ _sandbox    SDK 返回的本次领取句柄               ║
║ _transport  已绑定 namespace、Pod 和容器的通道   ║
╚═════════════════════════════════════════════════╝
    ↕ SDK 与 Kubernetes API
集群中：本次 Trial 的 SandboxClaim → Sandbox → Pod
```

**① 先确定镜像引用，再确保集群里有匹配的模板和池**

以 `regex-log` 为例，镜像指定容器用哪套文件和软件启动；1 CPU、2 GiB 是任务要求的运行规格。准备这个规格与取得本次 Trial 的沙箱是两个时刻。

```python
# 创建 Environment 对象时，_validate_definition 已调用 ImageResolver.resolve：
# 先读 task.toml 的 docker_image；缺省时用题目标识查 image_map。
# 进入 start：
del force_build                      # 使用预构建镜像
assert self._image is not None       # 已确定要用哪个镜像；此处只检查引用有值
opts = self._options                 # 本次后端配置，如 namespace、就绪超时
clients = await _clients.get_clients(opts)  # 取得与集群和沙箱 SDK 通信的客户端
```

这里检查到的是镜像引用。仓库里的镜像是否可拉取、节点是否已缓存它，仍需在实际启动时验证。[镜像解析源码](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/images.py#L75-L89)

```python
self._pool = await clients.templates.ensure(     # 返回规格匹配的池名；预热数量可以是 0
    image=self._image, resources=self._resources(),  # 将任务要求整理成 CPU / 内存等请求与上限
    # 省略工作目录与环境标识
)
```

`SandboxTemplate` 描述要启动什么样的 Pod；`SandboxWarmPool` 指定这种规格预先保留几个沙箱。`ensure` 先按规格算名字，命中本地记录就返回；否则向集群提交创建请求，同名对象已存在（HTTP 409）就复用。**拿到池名时，即使预热副本数是 0，池也可以存在。** 此时尚未给本次 Trial 领取 Pod。[ensure 源码](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/templates.py#L221-L252)

**② 从池里领取本次 Trial 的沙箱，保存 SDK 句柄**

正常路径节选。构造 `claim_name` 时使用模板前缀和本次 `session_id`；创建请求同时指定 namespace。这个名字在请求发出前就已知，而 `_sandbox` 到请求成功返回时才有值。[Claim 名的来源](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L241-L243) · [领取与保存](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L267-L289)

```python
t1 = time.monotonic()                                # 从领取开始计时，供后面的 remaining 使用
self._sandbox = await clients.sandbox_client.create_sandbox(  # 用 Claim 申请本次环境
    self._pool, namespace=opts.namespace,            # 池名，以及这些对象所在的集群命名空间
    sandbox_ready_timeout=opts.ready_timeout_s,      # 等待领取就绪的时限
    claim_name=self.claim_name,                      # 请求发出前已知的 Claim 名；Pod 名在领取后查
    shutdown_after_seconds=opts.claim_ttl_s or None, # 配置了 TTL 时，指定领取后的自动关闭期限
    # 省略 labels 与 pod_annotations
)                                                    # 输出：保存在实例上的 SDK 句柄
```

如果这次 `create_sandbox` 抛出异常，适配器会用已知的 Claim 名和 namespace 尝试删除，再传播原异常。这个分支说明了为什么发请求前就要确定领取标识。

**③ 从句柄取得 Pod 名，把命令和文件传输固定到这个目标**

```python
pod = await self._sandbox.get_pod_name()            # 从这次领取找到实际的 Pod
self._transport = PodExecTransport(                # 保存面向指定 Pod / 容器的命令与传输通道
    api_factory=clients.core_v1_factory, pod=pod, namespace=opts.namespace,
    container=CONTAINER, executor=clients.executor, logger=self.logger,
    max_output_bytes=opts.max_output_bytes, slots=clients.exec_slots,
)
remaining = max(30.0, opts.ready_timeout_s - (time.monotonic() - t1))  # 给 exec 探测的预算
await self._transport.wait_ready(remaining)         # 检查这个目标能否接受 exec
```

**remaining 算给谁用？** `t1` 记在选好池、即将调用 `create_sandbox` 的时刻。Claim 领取、查 Pod 名和建立 transport 已花掉一部分时间；随后要用这条通道探测容器能否实际接收 exec。以 `ready_timeout_s=120` 秒为例（教学假设），前面耗时 45 秒，探测预算是 75 秒；耗时 110 秒，按 30 秒下限给探测 30 秒。探测成功立即继续。这个局部预算仍受 Harbor 外层启动超时约束。[PodExecTransport.wait_ready](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/transport/podexec.py#L241-L272)

</details>

<details>
<summary id="card-oracleagent-run"><code>OracleAgent.run</code></summary>

[`harbor/agents/oracle.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/agents/oracle.py#L83-L159)

**使用场合**　环境已就绪，Harbor 选了 oracle agent，用题目自带的参考解法完成任务。

**具体内容**　找到本题的解法目录与脚本，上传选中的文件，执行脚本并记录执行信息。

**本场景的输入与输出**

**① file_filter 从 solution/ 筛出要上传的解法文件**

```python
solution_dir, solve_path = self._resolve_solution_paths()  # 本例：solution/ 与 solution/solve.sh
# 此前已检查 solve_path 存在
self._task.file_filter.require_included(solve_path)   # 若 .harborignore 排除了必需脚本则报错
selection = self._task.file_filter.select(solution_dir)  # ① 筛文件：得到上传清单
```

**② upload_dir 把选中的文件传到容器的 /solution**

```python
with selected_directory(selection) as source_dir:
    await environment.upload_dir(                # ② 上传：从 Harbor 侧复制到容器
        source_dir=source_dir,                   # Harbor 侧选中的参考解法文件
        target_dir=str(env_paths.solution_dir),  # Linux 容器内：/solution
    )
```

读到这里，容器里已经有 `/solution/solve.sh`。接下来构建命令时要用这个**容器内路径**。

**③ exec 在同一容器运行 solve.sh，Oracle 检查退出码**

```python
command = build_execution_command(
    container_solve_path,                 # 本例：/solution/solve.sh
    stdout_path=container_oracle_log_path,
    task_os=task_os,
)
# 中间按需 chmod，并准备超时和环境变量
with environment.scoped_exec_env(solution_env):
    result = await environment.exec(       # ③ 执行：在同一环境运行解法，取得命令结果
        command=command,                  # 执行参考解法的这一次 exec
        env={"DEBIAN_FRONTEND": "noninteractive"},
        timeout_sec=timeout_sec,
    )
```

**读到 `result` 就抓住了本步的交接。** 它是这次命令执行的结果，由 oracle 检查 `result.return_code`，非零时写入 `exit-code.txt`。`OracleAgent.run` 自身正常返回 `None`；题目评分随后由 verifier 完成。

例如，脚本正常退出却写错了目标文件，`result.return_code` 可以是 0，后续测试仍可能失败。

**为什么筛 solution？** 进入 OracleAgent.run 时 Trial 已经选好题目。`select(solution_dir)` 只选择这道题随附的参考解法文件，供 oracle 执行。若要判断评测是否隔离，回到 SingleStepTrial._run_verifier 看 shared / separate 分支。独立评测环境接收已收集的任务产物；Slime 的 SWE-bench 示例则传模型生成的 patch 到新沙箱，应用后再跑评测脚本。在 SWE-bench 路径中，第二个沙箱应用提交的 patch、运行评测方准备的 eval.sh，再按报告的 resolved 字段给分。脚本可以承担测试职责；判断它是在做题还是在评分，要看谁提供脚本、它检查什么，以及评分器采信哪个结果。

</details>

<details>
<summary id="card-agentsandboxenvironment-stop"><code>AgentSandboxEnvironment.stop</code></summary>

[`clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py`](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L323-L349)

**使用场合**　沿用 `regex-log` 的共享环境例子。verifier 已用完 Pod，Harbor 进入 `_stop_agent_environment()`。

**具体内容**　后端放下执行通道，取回本次领取的句柄，按配置保留或请求删除这份 Claim。

**本场景的输入与输出**

**① 句柄在哪里？② 哪一行决定保留？③ 哪一行请求删除？**

先走一次默认路径：`start` 成功，`self._sandbox` 有值，Harbor 传入 `delete=True`。下面保留源码的判断顺序，省略日志、重试和异常处理。

```python
async def stop(self, delete: bool) -> None:
    # ① 放下执行通道，把本次领取的旧句柄留在局部变量 sandbox
    self._transport = None
    sandbox, self._sandbox = self._sandbox, None

    # ② 两种提前结束：没有句柄可处理，或者配置要求保留现场
    if sandbox is None:
        return
    if not delete:
        return                                 # 源码先记录 Claim 名和 namespace

    # ③ 有句柄且 delete=True：通过 SDK 请求删除这一份 Claim
    await asyncio.shield(sandbox.terminate())  # 原源码在重试循环的 try 内执行
    return
```

**把这个例子代入代码。** ① 执行完，`self._sandbox` 已清空，但局部变量 `sandbox` 仍握着原句柄。因此第一个 `if` 跳过；传入的是 `True`，第二个 `if` 也跳过。执行到③，SDK 才收到删除本次 Claim 的请求。共享预热池继续供其他 Trial 使用。

**如果想保留现场，只改一个输入。** 同一次领取传入 `delete=False`，①照常发生，②在 `if not delete` 处返回。实例字段同样清空，集群中的 Claim 这次被保留。这也解释了为什么只看 `self._sandbox is None` 无法判断沙箱是否已释放。

**③ 下钻。** AsyncSandbox.terminate 函数卡。 在 SDK 的 `AsyncSandbox.terminate` 里，`await self.k8s_helper.delete_sandbox_claim(self.claim_name, self.namespace)` 用句柄上的名字和命名空间定位本次 Claim。删除调用成功后才清空 `claim_name`，失败则留下名字供重试。这里等到 Kubernetes 删除请求返回；对应 Pod 何时消失还要观察集群。[terminate 第 272–297 行](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/python/agentic-sandbox-client/k8s_agent_sandbox/async_sandbox.py#L272-L297) · [提交删除请求](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/python/agentic-sandbox-client/k8s_agent_sandbox/async_k8s_helper.py#L417-L439)

**返回 Harbor** 时，正常返回值是 `None`。Harbor 设置停止标记，之后 `_finalize` 再走到停止入口时会先检查它。Step 016 · 为什么再次调用停止

</details>

<details>
<summary id="card-asyncsandbox-terminate"><code>AsyncSandbox.terminate</code></summary>

[`clients/python/agentic-sandbox-client/k8s_agent_sandbox/async_sandbox.py`](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/python/agentic-sandbox-client/k8s_agent_sandbox/async_sandbox.py#L272-L297)

**使用场合**　Harbor 后端拿到了句柄，且本次 `delete=True`，于是请 SDK 终止这次领取。

**具体内容**　先关闭客户端连接。句柄上仍有 Claim 名字时，向 Kubernetes 请求删除它，随后通知客户端停止跟踪并清空名字。

**本场景的输入与输出**

以同一个 Trial 为例。假设句柄的 `namespace="research"`、`claim_name="trial-a"`，这两个值只用来说明去向。方法无需外部再传名字。以下保留完整执行语句，中文注释对应三个动作。

```python
async def terminate(self) -> None:
    # ① 关闭 SDK 在客户端这一侧的连接
    await self.close_connection()

    if not self.claim_name:
        return  # 例如上次已成功删除，再调用时在这里结束

    # ② 当前步骤：请求删除 research 命名空间里的 trial-a 这份 Claim
    await self.k8s_helper.delete_sandbox_claim(self.claim_name, self.namespace)

    # ③ 清理 Python 客户端的跟踪记录，此处的三个动作都在本地
    if self._on_terminated is not None:
        self._on_terminated(self)   # 把本句柄交给已登记的回调，名字仍可作为查找键
        self._on_terminated = None  # 放下回调引用
    self.claim_name = None          # 再次 terminate 时跳过删除请求
```

**② 从 SDK 到 Kubernetes，删除请求在哪一行发出？**

```python
# ② AsyncSandbox.terminate → AsyncK8sHelper.delete_sandbox_claim → Kubernetes API
# async_k8s_helper.py 第 427–434 行：请求删除本次 Trial 的 SandboxClaim
await self.custom_objects_api.delete_namespaced_custom_object(
    group=CLAIM_API_GROUP,
    version=CLAIM_API_VERSION,
    namespace=namespace,       # 在哪里找：本例为 "research"
    plural=CLAIM_PLURAL_NAME,  # 哪类对象：SandboxClaim 的复数资源名
    name=name,                 # 具体哪份：本例为 "trial-a"
    **delete_kwargs,
)

# SDK 返回路径：删除请求返回 → 回到 terminate 的③ → 客户端注销句柄
# 集群回收路径：SandboxClaim → Sandbox → Pod（按归属回收，Pod 消失时间从集群观察）
```

**为什么最后才清名字？** ② 如果抛出删除异常，执行就停在那里，`claim_name` 仍是 `"trial-a"`，外层可以再试。② 正常返回后才走③，下次再调用时就跳过删除。helper 将 HTTP 404 视为目标已不存在，按成功处理。[删除请求及 404 分支](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/python/agentic-sandbox-client/k8s_agent_sandbox/async_k8s_helper.py#L417-L439)

</details>

{{< reading-card-navigation >}}
