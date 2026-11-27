---
title: "013 · 创建并启动 Environment，对齐 Agent Sandbox 能力"
weight: 14
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

**先看清 Harbor 如何取得和启动环境对象，再认清执行命令、文件传输与停止的接口要求；用这些合同继续理解 Agent 执行主线。**

目标仍是接入 Agent Sandbox。本轮只确定调用方需要环境提供什么能力，具体适配与性能机制留到实施时核对。

### 2. 指挥官、入口条件与边界

1. **入口**：接 Step 012 的 [Trial._init_agent_environment:1453](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1453)。这里创建本地 Environment 对象；实际启动在 Trial.run 的 _prepare 内，二者分开阅读。
2. **已有输入**：接住 Step 012 的运行配置、Task 与 Agent 对象；此前 hello-world / Docker 仅用于解释共同参数。后续实现阅读以 K8s / kubernetes-sigs/agent-sandbox 为目标，先看 BaseEnvironment 合同，再核对现有 UpstreamK8sSandbox 与 Harbor 的适配接缝；DockerEnvironment.start 不列为必读，不预设现有 K8s 类已直接接入 Harbor。
3. **首轮阅读停止位置**：能说明对象创建与实际启动的区别，认清 start/exec/upload/download/stop 的参数、方向和返回；沿 _prepare 的健康检查接清 exec 的调用，skills 上传和默认用户先认用途，再进入 Step 014 的 Agent.setup。未读完这些接口前，不把首轮标为结束。
4. **实施待办**：具体 Agent Sandbox Environment、接口映射、冷创建/文件/命令/回收验证尚未完成。后续接入时回访；WarmPool/Claim、ACK/GKE 设计和性能优化不作为本轮接口阅读前置。

### 3. 整体位置与本步阅读

#### 3.1 本步在 Harbor 接入主线中的位置

沿用 Step 010、012 的公共调用树。★ 标出本步的准备流程及后端启动位置。环境对象的来路接 Step 012，Agent 准备交给 Step 014。

```text
阅读位置  	阶段　　              	调用树                                              	公共交接说明
          	Slime 发起 rollout　　	generate_rollout_harbor_sync                     	# Slime 从配置的入口发起一批任务。
          	Dressage 组织批次     	├─ _run_harbor_rollout                           	# 组织整批工作，接回各轮结果，恢复样本组顺序。
          	　　　　              	│  ├─ _run_round → _run_partition                	# 按运行配置分区，每个分区运行一个 Harbor Job。
          	　　　　              	│  │  ├─ await plugin.on_job_start(job)          	# Job 运行前，插件挂接路由与生命周期回调。
          	Harbor 执行任务       	│  │  ├─ result = await job.run()                	# Dressage 在这里等待该分区的 JobResult。
          	　　　　              	│  │  │  ├─ _run_trials_with_queue               	# 将待运行配置交给队列，等待各次尝试的结果。
          	　　　　              	│  │  │  │  └─ … → Trial.run                     	# 以下展开其中一次尝试。
★         	　　　　              	│  │  │  │     ├─ _prepare
★         	　　　　              	│  │  │  │     │  ├─ … → Environment.start
          	　　　　              	│  │  │  │     │  └─ … → Agent.setup
          	　　　　              	│  │  │  │     ├─ _run
          	　　　　              	│  │  │  │     │  ├─ _run_agent                  	# Agent 执行期间，经 Gateway 和 Dressage Proxy 请求模型。
          	　　　　              	│  │  │  │     │  ├─ _collect_artifacts
          	　　　　              	│  │  │  │     │  └─ _run_verifier
          	　　　　              	│  │  │  │     └─ finally → _finalize            	# 收尾并保存本次尝试的结果。
          	　　　　              	│  │  │  │                  END ⇒ plugin._on_end 	# 插件收到一次 Trial 的结束事件。
          	　　　　              	│  │  │  └─ return self._job_result              	# Job 汇总 TrialResult，将 JobResult 交回 _run_partition。
          	Dressage 交回样本     	│  │  ├─ await plugin.on_job_end(result)         	# job.run() 已返回，插件收到整个 Job 的结果。
          	　　　　              	│  │  └─ … → _bundle_samples(...)                	# 将尝试的轨迹转换为训练样本。
          	　　　　              	│  └─ return ordered, metrics                    	# 排好序的样本组与指标交回批量入口。
          	　　　　              	└─ return RolloutFnTrainOutput(...)              	# Slime 接回整批样本组与指标。
```

#### 3.2 本步骨架与阅读顺序

**当前范围：只看调用合同，暂缓具体后端。** start 接口已读，剩余六个运行方法已按确认范围建卡，仍待逐项接清。下面只链接本地函数卡，卡片建立不代表阅读完成。

**阅读导航随实际问题更新。** 左栏顺读四个动作，中栏的函数编号对应下方阅读表，右栏说明该动作的结果或执行条件。逐段带读时更新当前函数、停留位置、回查入口和返回位置，不按卡片清单一次读完。已讨论内容与待读内容分别标明。

{{< reading-scope-handoffs "dressage/topics/02-harbor-integration/steps/step-013-harbor-kubernetes-environment" >}}

| 阅读位置 | 本地函数卡或待建入口 | 本轮看清什么、返回哪里 |
| --- | --- | --- |
| 1. 环境对象创建 · 已讨论 | [Trial._init_agent_environment](#card-trial-_init_agent_environment) · [调用方 Trial.__init__](#card-trial-__init__) | 已知配置与题目要求怎样交给工厂，保存到 self.agent_environment；对象存在不等于环境已经启动。 |
| 2. 启动包装 · 已讨论 | [Trial._setup_agent_environment](#card-trial-_setup_agent_environment) · [调用方 _prepare](#card-trial-_prepare) | 启动事件、计时与委派；后续 _prepare 的健康检查、skills、默认用户只认用途。 |
| 2.1. 启动调用与超时 · 已讨论 | [Trial._start_agent_environment](#card-trial-_start_agent_environment) | 已知 force_build 怎样传给具体对象、wait_for 等待和超时转换；不下钻后端启动。 |
| 3. 启动接口 · 已讨论 | [BaseEnvironment.start](#card-baseenvironment-start) | start 定义已认清；返回启动包装，再回到 _prepare，继续健康检查。 |
| 3A.0. 健康检查 · 用途已讨论 | 从 [Trial._prepare 的调用入口](#card-trial-_prepare) 进入 [BaseEnvironment.run_healthcheck](#card-baseenvironment-run_healthcheck) | HTTP 示例的就绪检查用途已讨论；循环与 exec 细节按需回查，正常返回 _prepare 后继续 3B.0。 |
| 3A. 命令执行 · 按需回查 | [BaseEnvironment.exec（含 ExecResult）](#card-baseenvironment-exec)；卡已建，待讨论 | 看 command/cwd/env/timeout_sec/user，输出 return_code/stdout/stderr；从 _prepare 的健康检查调用回查，读完返回该调用方，后端实现暂缓。 |
| 3B.0. 技能上传 · 用途已讨论 | [Trial._upload_injected_skills](#card-trial-_upload_injected_skills) | 先看 source 与目标目录的对应，再按需进入 upload_dir；返回 _prepare 后继续默认用户与 Agent 准备 |
| 3B. 文件与目录传输 · 待讨论 | [upload_file](#card-baseenvironment-upload_file) · [upload_dir](#card-baseenvironment-upload_dir) · [download_file](#card-baseenvironment-download_file) · [download_dir](#card-baseenvironment-download_dir)；四卡已建，按一组方向合同阅读 | 区分本地路径与环境路径，明确上传/下载方向；每卡保留真实消费场景，不把四个方法当作 _prepare 中连续执行的步骤。 |
| 3C. 停止与删除 · 待讨论 | [BaseEnvironment.stop](#card-baseenvironment-stop)；卡已建；[已读 Trial 收尾位置](/projects/source-reading/dressage/step-011/#card-trial-_finalize) · [接 Step 018 的后端 stop](/projects/source-reading/dressage/step-018/) | 看 delete 的含义与谁在何时调用 stop，读完返回 _stop_agent_environment 和 _finalize；资源是否释放留给实测，不是在 _prepare 中停止环境。 |
| 4. 实现与验证 · 实施待办 | 尚未进入具体 Agent Sandbox Environment；不预建实现卡 | 适配类缺口、冷创建、文件/命令/回收验证继续保留。可以待后续正常主线读清后回访，不能据接口阅读声称已接入。 |

**本轮按当前调用逐段展开。** run_healthcheck 的用途已讨论，重试细节按需回查。技能上传用途已讨论，当前回到 with_default_user，先认其临时设置默认用户的用途；_setup_agent 是 Step 014 的入口；本例 user_agent=None，相关 user-agent/bridge 分支暂略。_write_stream_handle 只认辅助记录，不另开机制专题。

**其他声明先知用途**：type、_validate_definition 和 capabilities/resource_capabilities 在实际适配时再核对具体要求，不把基类全部工具方法都加入本轮必读。

**首轮停止标准**：上述七个运行操作（start、exec、四个文件方法、stop）的输入输出和调用位置已能解释，再带着“环境满足这些接口”的阅读假设进入 Step 014。当前已从 3B.0 返回 _prepare，运行接口卡片虽已建立，尚未逐项完成阅读；实现和运行验证也未完成。

**读后接续**：回到 _prepare 的 _setup_agent，随后看 Step 014 的 Agent.setup/run。具体后端、预热与性能比较在实际接入或故障需要时回查。

{{< step-reading-panes stage="_prepare" scopeColumns="true" readingPositions="true" tables="0" scopeHandoffs="dressage/topics/02-harbor-integration/steps/step-013-harbor-kubernetes-environment" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-trial-__init__"><code>Trial.__init__</code></summary>

[`harbor/trial/trial.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L164)

**使用场合**　具体 Trial 子类已经接到题目与配置，需要准备一次尝试共用的身份、记录、状态和组件。

**具体内容**　保存输入，准备目录与 lock 记录，初始化状态，再组织日志、超时、Agent、可选模拟用户、环境和产物处理组件的初始化及网络配置检查。

**本场景的输入与输出**

**从哪里来，带着什么？**

Trial.create 的单步分支调用 SingleStepTrial(...)，其初始化转入这里。self 仍是正在初始化的 SingleStepTrial 实例；config、 hello-world Task 与材料记录原样进入。返回后继续子类的 _are_artifacts_collected=False，再回 Trial.create。

**快速回忆：这里的 config 和 task 装什么？**

沿用前面同一份 hello-world 静态例子，只列当前需要的字段，未执行模型或构造器：

```text
config: TrialConfig                     # 这一次尝试怎样安排？
├─ task.path: examples/tasks/hello-world # 题目从哪里来
├─ agent.name: claude-code              # 由哪个 Agent 做
├─ agent.model_name: anthropic/example-model  # 示意模型名
├─ environment.type: docker            # 用什么运行环境
├─ verifier.disable: False             # 这次启用评测
└─ trials_dir / trial_name             # 本次记录放在哪里

task: Task                             # 按来源读出来的题目是什么？
├─ instruction: 创建 hello.txt，写入 "Hello, world!"  # 中文概述原指令
├─ config: 从这道题的 task.toml 解析出的定义
├─ paths: 这道题的 instruction、environment、tests 等材料位置
└─ has_steps: False
```

config 由前面的 JobPlan 组合，task 由刚读过的 _load_task 取得。config.task 保存题目来源；task 是读取后的题目对象。task.config 是题目定义，与整个 TrialConfig 的运行安排分工不同。

当前构造器把二者放到同一次尝试上，随后创建组件：例如 Agent 创建入口会使用运行安排，后面的执行阶段会使用题目 instruction。这里的路径分两种：task.paths 指向题目材料；self.paths 指向这次尝试自己的记录目录。

**result 目前只设初值**：self._result = None；后面的 Trial.run 才调用 _init_result。此处还没有得到执行结果。当前主干可保留为“保存题目与运行安排 → 准备本次身份、记录位置和状态 → 初始化组件”。

**核心骨架：保存材料 → 准备本次状态 → 组织组件创建**

以下是正常路径的教学裁剪：保留真实签名、关键赋值与调用顺序；省略缺失 Task 的检查、skills/环境路径准备及部分内部状态字段。各 helper 暂按职责看待，不继续全部下钻。

```python
def __init__(
    self,
    config: TrialConfig,
    *,
    _task: Task | None = None,
    _task_download_result: TaskDownloadResult,
):
    # [1] 保存材料，分配这次尝试的身份。
    self.config = config
    self.job_id = config.job_id
    self._id = uuid4()
    self.task = _task
    self._task_download_result = _task_download_result

    # [2] 准备记录位置；这部分会创建本地目录并写 lock 记录。
    self.paths = TrialPaths(trial_dir=(config.trials_dir / config.trial_name))
    self.paths.mkdir()
    self._trial_lock = self._write_trial_lock()
    # 原码还准备环境路径、skills、hooks 和清理状态，本段省略。
    self._result: TrialResult | None = None

    # [3] 组织共用组件初始化。当前只读到环境创建入口。
    try:
        self._init_logger()
        self._init_timeouts()
        self._init_agent()              # 当前子卡：按配置创建主 Agent 对象。
        self._init_user_agent()
        self._init_agent_environment()  # 本步从这里进入环境创建函数卡。
        self._init_artifact_handler()    # 后续位置，只定位。
        self._validate_network_policy_modes()
    except BaseException:
        self._close_logger_handler()
        raise
```

1. **保存材料**：task 直接接住已经加载的对象；job_id 表示所属 Job，_id 是此尝试自己的 UUID。Task 身份与一次尝试的身份用途不同。
2. **准备本次状态**：本地目录按 trials_dir / trial_name 确定，lock 使用运行配置及材料记录等信息生成。_result 初始为 None，后面 Trial.run 才调用 _init_result；当前尚无执行结果。
3. **组织组件创建**：本轮先知道 Agent 和 Environment 对象由这些入口准备。_init_agent 已在独立函数卡展开创建接缝；具体工厂选择仍留在下游；本例 user_agent=None，可选模拟用户分支不展开。环境初始化内部交给 Step 013。

完整初始化正常结束后，对象持有 config、task、材料记录、身份与路径，以及 Agent/Environment 等共用依赖；随后子类补充自己的标记。这里的描述是源码推导的正常路径状态，没有真实运行值。构造器有创建本地目录和写记录的副作用；环境实际启动、Agent 执行与评测在后续生命周期中发生。

| 阅读位置 | 后续问题 | 返回与边界 |
| --- | --- | --- |
| self._init_agent() | 进入 Trial._init_agent 卡片看配置到对象的交接 | 返回后继续本构造器的 _init_user_agent；具体工厂内部暂不展开 |
| self._init_agent_environment() | 本步环境创建卡 | 返回后继续产物组件初始化和检查，再返回 SingleStepTrial.__init__ |
| 本方法结束 | 共用准备交回单步子类 | 回到 SingleStepTrial.__init__ 设置 _are_artifacts_collected=False |

**Step 013 接续：从已有构造现场进入环境创建**

</details>

<details>
<summary id="card-trial-_init_agent_environment"><code>Trial._init_agent_environment</code></summary>

[`harbor/trial/trial.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py)

**使用场合**　Trial 已取得题目、保存本次运行安排并创建主 Agent 对象，现在需要准备后续执行使用的环境对象。

**具体内容**　准备本地产物挂载目录与网络策略，将运行后端配置、题目的环境定义、记录位置和会话信息交给 EnvironmentFactory，保存返回的对象并设置 context_id；按需调整本地权限。

**本场景的输入与输出**

**从父函数带着什么进来？**

Step 012 已区分 config（本次运行安排）、task（读取后的题目）与 agent（工厂创建的对象）。当前仍处在同一个 SingleStepTrial 实例的基类初始化里，尚未调用 trial.run。

本轮先沿用 hello-world 和 Docker 作为共同入口的静态例子，读清对象创建；后面的后端合同与 Agent Sandbox 对齐继续按本步 scope 推进，不把 Docker 示例当作 K8s 已接通。

| 已有材料 | 当前调用怎样使用 |
| --- | --- |
| self.config.environment | 本次运行后端配置；例子中 type 为 docker |
| self.task.config.environment | 从题目 task.toml 读出的环境要求，整体交给工厂 |
| self.task.paths.environment_dir | 这道题的 environment/ 材料目录 |
| self.task.short_name | 环境命名使用的任务短名 |
| self.config.trial_name / self._id | 本次尝试的名称与 UUID |
| self.paths / self.logger | 本次尝试的记录路径与日志对象 |
| 挂载和网络策略输入 | 原函数还传入显式/自动挂载及阶段策略，本轮先按接口保留 |

**三类输入共同描述一个环境**

它们不是三个分别创建的环境：运行配置决定“用哪种后端”，材料目录提供“用来构建或配置环境的文件”，题目环境定义说明“这道题声明的资源与运行要求”。三者一起用于创建同一个环境对象。

| 当前参数 | hello-world 场景中的具体含义 |
| --- | --- |
| config=self.config.environment | 本次选择 Docker 后端来管理运行环境 |
| environment_dir=self.task.paths.environment_dir | 题目的 environment/ 目录；其中 Dockerfile 使用 ubuntu:24.04，并设置工作目录 /app |
| task_env_config=self.task.config.environment | 从 task.toml 的 [environment] 读取声明的要求；本例 cpus=1、memory_mb=2048、gpus=0 |

题目 [environment] 的真实字段节选：

```toml
[environment]
cpus = 1
memory_mb = 2048
gpus = 0
```

这些是题目声明的规格，不是当前机器已经提供的资源或已启动容器的测量结果。当前工厂接收这些输入并返回 Environment 对象；它并不是再生成一份配置。运行配置如何覆盖题目声明、各后端怎样落实资源规格，留到确有需要时查看工厂和具体后端。

**核心代码：配置交给工厂，返回对象存到 Trial**

以下为教学裁剪，保留真实签名、核心实参、赋值与身份设置。网络策略组装、工厂调用中的 logger/挂载/策略参数和末尾的权限分支暂时折叠，完整源码在文末；不能用这段裁剪代码替代原实现运行。

```python
def _init_agent_environment(self) -> None:
    self._prepare_artifact_mount_dirs()  # 准备宿主机上的产物目录。
    # 原码在这里计算各阶段的网络策略。

    # 下面三类输入共同描述同一个环境。
    self.agent_environment = EnvironmentFactory.create_environment_from_config(
        config=self.config.environment,              # 用什么后端？本例选择 Docker。
        environment_dir=self.task.paths.environment_dir,  # 构建材料在哪里？本例目录含 Dockerfile，使用 Ubuntu 24.04。
        environment_name=self.task.short_name,
        session_id=f"{self.config.trial_name}__env",  # 本次环境的会话名。
        trial_paths=self.paths,
        task_env_config=self.task.config.environment, # 题目要求什么规格？本例 1 CPU、2048 MB 内存、0 GPU，来自 task.toml。
        # 原调用还传 logger、mounts、auto_mounts 和网络策略，暂时折叠。
    )                                                # 返回环境对象，保存到当前 Trial；实际启动留到后面的 start。
    self.agent_environment.context_id = self._id
    # 原码随后按 auto_mounting 调整本地记录与产物目录权限。
```

1. **交出两类配置**：config.environment 描述本次使用的运行后端，task.config.environment 描述题目的环境要求；environment_dir 把题目提供的构建等材料位置一并交出。具体怎样选择实现、处理参数，由工厂负责，当前不展开它内部所有后端。
2. **保存对象**：工厂结果写入 self.agent_environment。本方法正常返回 None，主要结果是当前 Trial 上多了环境对象。
3. **关联本次尝试**：session_id 使用 trial_name 加 __env 后缀；context_id 使用父构造器生成的同一个 UUID，和前面的 Agent 对象关联到同一次尝试。

**调用后留下什么？**

以下是静态状态示意，没有运行构造器或创建容器：

```text
self: SingleStepTrial
├─ config / task / agent       已有运行安排、题目和 Agent 对象
└─ agent_environment           工厂返回的 Environment 对象
   └─ context_id               与 self._id 相同的尝试 UUID

传入工厂的 session_id：<本次 trial_name>__env
本地副作用：准备产物目录；auto_mounting 分支还会调整相关目录权限
```

当前方法里没有调用环境 start。它返回 Trial.__init__ 后，基类继续初始化产物处理组件并作检查；之后依次返回 SingleStepTrial.__init__ 与 Trial.create。队列接住 trial、挂 hooks，再调用 trial.run，才会沿 _prepare → _setup_agent_environment → _start_agent_environment 调用环境 start。这里只定位后续交接，启动函数尚未在本轮展开。

**暂时折叠的代码各负责什么？**

| 位置 | 先保留的职责 | 按什么问题再展开 |
| --- | --- | --- |
| _prepare_artifact_mount_dirs | 创建本地将用于产物挂载的目录 | 文件收集或目录权限有问题时 |
| steps 与 plans | 按题目步骤准备网络策略，覆盖不同运行阶段；重评有专门分支 | 解释联网、Agent/Verifier 网络切换或后端能力时 |
| mounts / auto_mounts | 把显式挂载与框架准备的挂载资料交给后端 | 对照后端文件、日志与挂载合同时 |
| auto_mounting 分支 | 按后端行为调整宿主机相关目录权限 | 后端挂载或权限验证时 |

</details>

<details>
<summary id="card-trial-_prepare"><code>Trial._prepare</code></summary>

[`harbor/trial/trial.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L641)

**使用场合**　Trial.run 已初始化本次结果并发出 START，需要先把运行环境和 Agent 准备好，再进入任务执行。

**具体内容**　检查准备前提，启动环境、做健康检查并按需上传 skills；准备选定的 Agent，最后记录流访问资料和 Agent 信息。

**本场景的输入与输出**

**从 Trial.run 带进来的上下文**

Trial、Agent 和环境对象已经创建，self.result 已初始化。这里实际准备运行环境；正常返回 None，随后 Trial.run 继续决定是否执行 _run。

**准备主干：解释直接跟着代码读**

普通场景节选：user_agent=None，省略对应的两个分支；其他执行顺序与 finally 保留。

```python
# 检查前提：已有错误就抛出，并确认 Agent 支持当前要求。
if self._task_trajectory_error is not None:
    raise self._task_trajectory_error
self._validate_agent_capabilities()

# 实际启动运行环境，不只是检查配置。
await self._setup_agent_environment()
try:
    await self.agent_environment.run_healthcheck()  # 健康检查正常返回。
    await self._upload_injected_skills()           # 已讨论：上传配置的技能目录。

    # Agent 已选定；按配置的用户调用它的 setup。
    # Claude/Codex 会检查已有 CLI，不满足版本要求时在环境中安装。
    with self.agent_environment.with_default_user(self.task.config.agent.user):
        await self._setup_agent()
finally:
    # 若启用了环境 stream，保存访问资料用于排查。
    self._write_stream_handle()

self.result.agent_info = self.agent.to_agent_info()  # 记录准备后的 Agent 信息。
# 正常返回 None；回到 Trial.run 后才进入任务执行。
```

| 按需查看真实子函数 | 本轮先知道什么、返回哪里 |
| --- | --- |
| 本步 _setup_agent_environment 卡片 | 进入环境启动流程；返回 _prepare:647，继续健康检查与 skills 上传 |
| BaseEnvironment.run_healthcheck | self.agent_environment 已启动；当前沿 while True 看检查执行、结果与退出。正常返回 _prepare:648，继续 _upload_injected_skills |
| Trial._upload_injected_skills | 健康检查已正常返回；把本地技能目录放入环境，返回后进入默认用户上下文与 _setup_agent |
| [_setup_agent:1880](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1880) | 委派选定 Agent 的 setup；返回 _prepare 的用户上下文，接着执行 finally 和信息记录 |

技能上传的用途已讨论，当前回到默认用户上下文；下一处建议进入 _setup_agent，按既有分工属于 Step 014。准备阶段整体返回后，执行细分仍可回查 SingleStepTrial._run；该阶段前序主干，收尾见 Trial._finalize。这些执行与收尾操作不属于 _prepare 函数体，也不是当前要跳转的入口。

**Step 013 的当前交接**

技能上传用途已讨论，当前回到 `_prepare:649` 的 `with_default_user(...)`：临时设置环境操作的默认用户，退出后恢复。本例 user_agent=None，随后执行 `_setup_agent()`；这是 Step 014 的建议入口，尚未开始该步。_prepare 最后还会记录 stream 访问资料与 Agent 信息，当前只认用途。

</details>

<details>
<summary id="card-trial-_setup_agent_environment"><code>Trial._setup_agent_environment</code></summary>

[`harbor/trial/trial.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py)

**使用场合**　环境对象已经创建，Trial 已进入 run 的准备阶段，需要启动运行环境并记录这段过程。

**具体内容**　发出 ENVIRONMENT_START 事件，建立环境准备的计时记录，等待下层启动；进入 try 后，无论启动正常返回还是抛出异常，退出时都记录结束时间。

**本场景的输入与输出**

**从对象创建走到运行准备**

沿用前面的 hello-world / Docker 静态场景。上一个函数已经设置 self.agent_environment，但尚未执行环境 start。构造流程完成后，队列调用 trial.run()，后者先 _init_result()，再进入 _prepare()，由它调用当前方法。

```text
已有的输入状态：
self.agent_environment  ← 构造时创建好的 Environment 对象
self.result             ← Trial.run 已初始化的本次结果对象
self._hooks             ← 已登记的生命周期回调
```

这里的 self.result 与构造器中 _result=None 的时刻不同：现在已经进入运行阶段，有对象可供写入准备过程的计时信息。

**完整方法：通知 → 计时并等待 → 记录结束**

下面保留原方法的全部语句，只增加旁注；不是独立运行示例。

```python
async def _setup_agent_environment(self) -> None:
    await self._emit(TrialEvent.ENVIRONMENT_START)  # [1] 通知已登记的回调：开始环境准备。
    self.result.environment_setup = TimingInfo(started_at=self._now())  # [2] 记录开始时间。
    try:
        await self._start_agent_environment()     # [3] 委派并等待启动，本层不实现具体后端。
    finally:
        self.result.environment_setup.finished_at = self._now()  # [4] 记录这次启动尝试结束的时间。
```

- **事件通知**：_emit 按当前事件调用已登记的回调；这里先知道通知位置，不重复展开 hooks 的存储与触发机制。
- **结果记录**：environment_setup 保存 TimingInfo；它记录这段准备过程，不重新创建整个 TrialResult。
- **等待启动**：await 的下层入口是 _start_agent_environment。具体的环境 start 调用与超时包装已在下层函数卡接续。
- **结束时间**：finally 记录启动尝试何时结束。即使下层启动报错，这里也会写结束时间，然后异常继续向上传播；有 finished_at 不等于启动成功。若前面的事件通知就抛错，则尚未进入这段计时与 try/finally。

**留下什么，返回哪里？**

以下只是正常完成路径的字段示意，t0/t1 没有真实运行数值：

```text
self.result.environment_setup: TimingInfo
├─ started_at: t0
└─ finished_at: t1

正常返回：None
执行影响：已等待下层启动完成；self.agent_environment 仍是同一个环境对象
```

正常返回 _prepare 后，下一行才做 run_healthcheck，随后上传配置的 skills 并准备 Agent。健康检查与 Agent.setup 不在当前方法内。启动异常则不会沿这条正常路径继续，具体失败记录与清理由上层已有生命周期处理。

**继续下钻时：**从上面 await self._start_agent_environment() 进入当前子函数卡，返回本层 finally 写结束时间，再回 _prepare 的健康检查。

</details>

<details>
<summary id="card-trial-_start_agent_environment"><code>Trial._start_agent_environment</code></summary>

[`harbor/trial/trial.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py)

**使用场合**　上层已经发出环境启动事件、记录开始时间，现在要等待已有环境对象启动。

**具体内容**　将 force_build 传给环境 start，用已计算的超时值等待；遇到 asyncio.TimeoutError 时转换为 EnvironmentStartTimeoutError 并向上传递。

**本场景的输入与输出**

**带着什么进入？**

完整来路为 Trial.run → _prepare → _setup_agent_environment → 当前函数。self.agent_environment 是初始化阶段已创建的同一个环境对象，当前调用它的 start；不用重新创建对象。上层已准备了环境启动的事件通知和计时记录。

本轮继续沿用 Docker 场景。为了直观看参数，下面假设 force_build=False、已计算的启动超时为 600 秒；这是静态输入示意，没有真实启动。

```text
self.agent_environment                   已选定后端的 Environment 对象
self.config.environment.force_build      False（示例设置）
self._environment_build_timeout_sec       600（示例设置）
```

超时值由前面的初始化准备，本函数直接使用；force_build 对具体后端构建行为的影响由其 start 实现决定，这里只看原样传参。

**完整代码：调用 start → 等待 → 转换超时异常**

保留原方法的全部语句，仅加旁注：

```python
async def _start_agent_environment(self) -> None:
    try:
        await asyncio.wait_for(
            self.agent_environment.start(        # [1] 调用已有环境对象的启动接口。
                force_build=self.config.environment.force_build
            ),
            timeout=self._environment_build_timeout_sec,  # [2] 使用已准备好的超时值。
        )
    except asyncio.TimeoutError as exc:
        raise EnvironmentStartTimeoutError(      # [3] 转成“环境启动超时”，向上报告。
            f"Environment start timed out after {self._environment_build_timeout_sec} seconds"
        ) from exc
```

- **启动的实际入口**：是 self.agent_environment.start(...)。wait_for 驱动并等待它；具体如何构建、创建和启动环境，由该对象对应的后端实现负责。
- **时间边界**：timeout 使用已有字段值；该值不是在本函数里重新计算的。本层只转换超时异常，没有执行资源清理；远端资源的处理需沿具体后端与上层清理路径核对。
- **错误交接**：捕获 asyncio.TimeoutError，抛出包含超时值的 EnvironmentStartTimeoutError；from exc 保留原始异常关系。其他未匹配的异常继续向上传播。

**完成后交回什么？**

| 情况 | 当前函数的结果 | 返回上层后 |
| --- | --- | --- |
| 环境 start 正常完成 | 返回 None | 上层 finally 写结束时间，随后 _prepare 继续 run_healthcheck |
| 捕获到 asyncio.TimeoutError | 抛出 EnvironmentStartTimeoutError | 上层 finally 仍写结束时间，异常继续向上传递 |
| 其他异常 | 当前方法不处理，继续传播 | 交给上层生命周期处理 |

本函数不返回新的环境对象，也不在这里安装 Agent。正常路径留下的是同一环境对象的启动副作用；后续健康检查仍是独立一步。当前阅读只到 start 接口，尚未展开具体 Docker/K8s 后端，也没有实际调用环境。

</details>

<details>
<summary id="card-baseenvironment-start"><code>BaseEnvironment.start</code></summary>

[`harbor/environments/base.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/base.py)

**使用场合**　框架调用选定环境对象的 start，需要各后端提供共同的启动接口。

**具体内容**　以抽象方法声明异步 start，接收 force_build，约定启动环境并可强制构建，正常返回类型为 None；这里没有具体后端操作。

**本场景的输入与输出**

**为什么从调用处回查这个定义？**

前面前序到 self.agent_environment.start(...)。当前查看 BaseEnvironment，是为了确定目标 K8s 适配需要提供什么接口。实际执行时调用具体对象实现的 start；并非先运行这个抽象方法，再由它调用 K8s。

**完整接口声明**

下面是当前方法的全部源码，只增加两行中文注释：

```python
@abstractmethod                         # 由具体后端实现这个接口。
async def start(self, force_build: bool) -> None:
    """Starts the environment and optionally forces a build."""
    # 接收是否强制构建的标志；启动逻辑由后端提供。
```

| 内容 | 这里明确了什么 |
| --- | --- |
| self | 要启动的那个后端环境对象 |
| force_build: bool | 调用方传入是否强制构建的标志；具体如何落实取决于后端能力与实现 |
| async def | 调用方可以异步等待启动方法完成 |
| -> None | 接口约定正常完成时不返回另一份环境对象 |

这里没有写创建 Pod、等待 Ready、使用哪张镜像或如何处理 Claim 的代码，也没有定义这些条件具体如何判断。不能从这几行直接断言某个 K8s 适配已经具备这些能力。

**返回后由谁继续？**

具体后端的 start 正常结束后，返回 Trial._start_agent_environment，再回到上层计时包装；随后 _prepare 继续健康检查与 Agent 准备。若抛出异常，则沿已有异常路径传播。当前只核对接口，尚未进入或运行具体后端。

</details>

<details>
<summary id="card-baseenvironment-run_healthcheck"><code>BaseEnvironment.run_healthcheck</code></summary>

[`harbor/environments/base.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/base.py#L1560)

**使用场合**　环境启动后、Agent 准备前。

**具体内容**　执行配置中的检查命令，以退出码决定通过或重试。

**本场景的输入与输出**

教学裁剪：省略日志、计时和失败处理的具体语句，完整循环保留在下方；此片段用于阅读，不能直接替换实现。注释采用仓库 `hello-healthcheck` 的真实配置作为静态示例，未实际运行。

```python
async def run_healthcheck(
    self, healthcheck: HealthcheckConfig | None = None
) -> None:
    # self 是 Trial 持有的环境；本次未传 healthcheck，取任务环境配置。
    hc = (
        healthcheck if healthcheck is not None else self.task_env_config.healthcheck
    )
    if hc is None:
        return  # 没配置就跳过，回到 Trial._prepare。

    while True:
        # 本例 command="curl -sf http://localhost:8080/"，timeout_sec=5：
        # 在目标环境内检查本地 HTTP 服务；其他任务可配置不同命令。
        result = await self.exec(hc.command, timeout_sec=int(hc.timeout_sec))
        if result.return_code == 0:
            return  # 以退出码判定通过，不看 stdout 文本；正常返回 None。

        # 失败处理（具体语句见下方）：等待后重试；宽限期内不计失败，
        # 之后计数达到阈值就抛 HealthcheckError，退出本函数。
```

需要下钻时看 exec / ExecResult，随后回到 `result.return_code`；本函数正常返回后，接回上面的 `_upload_injected_skills()`。

</details>

<details>
<summary id="card-trial-_upload_injected_skills"><code>Trial._upload_injected_skills</code></summary>

[`harbor/trial/trial.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1818)

**使用场合**　健康检查正常返回，准备把配置的技能目录交给 Agent 使用。

**具体内容**　确定每个技能的目标目录，清理后上传，并在非 Windows 环境补充访问权限。

**本场景的输入与输出**

初始化时已保存 `_injected_skills` 与 `_effective_skills_dir`。本函数直接读取它们；每个 skill 的 `name` 用于命名目标子目录，`source` 是本地源目录。正常返回 None，新增内容保存在环境目录中。

下面保留完整函数，仅添加阶段注释；当前先看目录准备与上传，权限细节按需回查。

```python
async def _upload_injected_skills(self) -> None:
    # 没有待注入技能或目标目录就跳过。
    if not self._injected_skills:
        return
    effective_skills_dir = self._effective_skills_dir
    if effective_skills_dir is None:
        return

    # 每个技能占一个同名子目录，上传前清理目标。
    skills_root = PurePosixPath(effective_skills_dir)
    target_dirs = [skills_root / skill.name for skill in self._injected_skills]
    await self.agent_environment.empty_dirs(target_dirs, chmod=False)

    # 把每个 skill.source 本地目录传到对应的环境目录。
    for skill, target_dir in zip(self._injected_skills, target_dirs, strict=True):
        await self.agent_environment.upload_dir(
            source_dir=skill.source,
            target_dir=target_dir.as_posix(),
        )

    # 非 Windows：补充读取权限和目录访问所需权限。
    if self.task.config.environment.os != TaskOS.WINDOWS:
        chmod_targets = " ".join(
            quote_shell_arg(target_dir, self.task.config.environment.os)
            for target_dir in target_dirs
        )
        await self.agent_environment.exec(
            f"chmod -R a+rX {chmod_targets}",
            user="root",
        )
```

| 按需进入 | 读完回来哪里 |
| --- | --- |
| BaseEnvironment.upload_dir | 回到 for 循环，继续下一份技能；最后处理权限并返回 _prepare |

</details>

<details>
<summary id="card-baseenvironment-exec"><code>BaseEnvironment.exec</code></summary>

[`harbor/environments/base.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/base.py#L1359)

**使用场合**　环境已启动，健康检查、Agent 准备/运行或 Verifier 需要在其中执行命令。本卡先沿_prepare 的健康检查调用回查接口。

**具体内容**　接收 command、cwd、env、timeout_sec、user，异步取得 ExecResult；三个结果字段为 stdout、stderr、return_code。基类只声明接口，命令执行由实际环境对象实现。

**本场景的输入与输出**

输入已有启动后的环境对象和健康检查配置；没有创建新环境，也没有切换具体后端。当前只对照接口，未调用命令。

**接口与输入**

下面为固定版本的完整抽象方法声明。实际调用选定后端对象的方法；不会先由这段声明转发到后端。

```python
@abstractmethod
async def exec(
    self,
    command: str,
    cwd: str | None = None,
    env: dict[str, str] | None = None,
    timeout_sec: int | None = None,
    user: str | int | None = None,
) -> ExecResult:
    """
    Executes a command in the environment.

    Args:
        command: The command to execute.
        cwd: The working directory in which to execute the command.
        env: The environment  variables to set.
        timeout_sec: The timeout in seconds.
        user: Username or UID to run the command as. None falls back to
            ``self.default_user``; if that is also None the environment's
            container default (typically root) is used.
    """
```

| 输入 | 当前调用现场与接口要求 |
| --- | --- |
| self | 已启动的具体环境对象；这里从基类定义回查其共同要求 |
| command: str | hc.command，即健康检查命令；其他调用方可传安装、Agent 或验证命令 |
| cwd: str 或 None | 当前调用未传；接口允许指定环境内的工作目录 |
| env: dict[str, str] 或 None | 当前调用未传；接口允许给命令传环境变量 |
| timeout_sec: int 或 None | 当前传 int(hc.timeout_sec)，单位为秒 |
| user: str、int 或 None | 当前未显式传；None 先使用 self.default_user，再回落到容器默认用户 |

**输出与返回位置**

```python
class ExecResult(BaseModel):
    stdout: str | None = None
    stderr: str | None = None
    return_code: int
```

这是源码中的结果结构，并非一次运行所得的输出。调用方接住 `result`，健康检查直接读取 `return_code`；其他调用方也可读取两个输出字段。stdout/stderr 是命令的输出内容，是否再打印由调用方决定；它们本身不是模型 API 请求记录。

具体后端返回 ExecResult → run_healthcheck 检查退出码 → 检查通过后回到 _prepare，继续 _upload_injected_skills。Agent.setup 的另一处调用也使用同一接口，但本卡不展开安装流程。

</details>

<details>
<summary id="card-baseenvironment-upload_file"><code>BaseEnvironment.upload_file</code></summary>

[`harbor/environments/base.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/base.py#L1124)

**使用场合**　Agent 准备等阶段需要把 Harbor 本地已生成的单个文件放入环境；当前用 BaseInstalledAgent._upload_config_text 的真实调用辨认方向。

**具体内容**　接收本地 source_path 和环境内 target_path，等待单个文件上传。这里是抽象声明，不包含传输协议或权限处理实现。

**本场景的输入与输出**

这里回查“单个文件”的合同，不表示 _prepare 直接调用 upload_file；示例中的 content、filename、remote_path 由 Agent 配置准备提供。

**接口与输入**

下面为固定版本的完整抽象方法声明。实际调用选定后端对象的方法；不会先由这段声明转发到后端。

```python
@abstractmethod
async def upload_file(self, source_path: Path | str, target_path: str):
    """
    Adds a local file to the environment.

    Args:
        source_path: The path to the source local file.
        target_path: The path to which to copy the file.
    """
```

| 输入 | 当前调用现场与接口要求 |
| --- | --- |
| self / environment | 选定且已启动的环境对象 |
| source_path: Path 或 str | local_path；运行 Harbor 的机器上的文件路径 |
| target_path: str | remote_path；目标环境内的文件路径 |

**输出与返回位置**

副作用：目标环境路径获得文件内容。接口没有标注返回类型，上层仅 await，不接收文件内容或一个结果对象；未取得真实传输结果。

返回 _upload_config_text；其后按需处理文件归属和权限，再完成 Agent 配置准备。本轮不展开该 helper，也不把它列成新的必读卡。

</details>

<details>
<summary id="card-baseenvironment-upload_dir"><code>BaseEnvironment.upload_dir</code></summary>

[`harbor/environments/base.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/base.py#L1134)

**使用场合**　_prepare 已完成环境启动，配置了注入 skills 时，需要把本地 skill 目录送入环境。

**具体内容**　接收本地 source_dir 与环境内 target_dir，等待目录上传；基类不实现实际传输。

**本场景的输入与输出**

来自准备主线的条件动作：没有注入 skills 就不走这次上传。上传目录不等于已经安装或运行 Agent。

**接口与输入**

下面为固定版本的完整抽象方法声明。实际调用选定后端对象的方法；不会先由这段声明转发到后端。

```python
@abstractmethod
async def upload_dir(self, source_dir: Path | str, target_dir: str):
    """
    Adds a local directory to the environment.

    Args:
        source_dir: The path to the source local directory.
        target_dir: The path to which to copy the directory.
    """
```

| 输入 | 当前调用现场与接口要求 |
| --- | --- |
| self | 已启动的 self.agent_environment |
| source_dir: Path 或 str | skill.source；本地已有的 skill 目录 |
| target_dir: str | target_dir.as_posix()；环境内对应的 skill 目录 |

**输出与返回位置**

副作用：本地目录内容传入环境目录。接口没有标注返回类型，上层仅 await，随后使用环境路径；未取得真实传输结果。

返回 _upload_injected_skills 的循环，继续下一份 skill；上传后按需调整读取权限，再返回 _prepare，进入默认用户上下文与 _setup_agent。

</details>

<details>
<summary id="card-baseenvironment-download_file"><code>BaseEnvironment.download_file</code></summary>

[`harbor/environments/base.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/base.py#L1144)

**使用场合**　需要把环境中的单个文件取回运行 Harbor 的机器。当前以基类下载辅助流程中的真实调用说明合同，不新增该辅助流程的深读范围。

**具体内容**　接收环境内 source_path 和本地 target_path，等待文件下载；基类只声明单文件传输接口。

**本场景的输入与输出**

这是接口回查示例，不是_prepare 之后必然紧接着运行的语句。已有输入为环境归档路径与本地临时路径；无需在此展开它们的构造算法。

**接口与输入**

下面为固定版本的完整抽象方法声明。实际调用选定后端对象的方法；不会先由这段声明转发到后端。

```python
@abstractmethod
async def download_file(self, source_path: str, target_path: Path | str):
    """
    Downloads a file from the environment to the local machine.

    Args:
        source_path: The path to the source file in the environment.
        target_path: The local path to which to copy the file.
    """
```

| 输入 | 当前调用现场与接口要求 |
| --- | --- |
| self | 执行下载的具体环境对象 |
| source_path: str | env_tar_path；源文件在环境里 |
| target_path: Path 或 str | host_tar_path；目标文件在 Harbor 本地 |

**输出与返回位置**

副作用：源文件被下载到本地 target_path。接口没有标注返回类型；调用方 await 后从本地文件继续处理，不从返回值取得字节内容。未取得真实下载文件。

在本例返回 download_dir_filtered，后续读取并解包已落到本地的归档。这里用于辨认单文件合同，不表示 _prepare 会执行下载；后续具体 Agent/产物流程也可使用此接口。

</details>

<details>
<summary id="card-baseenvironment-download_dir"><code>BaseEnvironment.download_dir</code></summary>

[`harbor/environments/base.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/base.py#L1154)

**使用场合**　Agent 执行后收集日志/产物时，需要把环境目录取回本地。本例选择未挂载、没有日志筛选条件的分支。

**具体内容**　接收环境内 source_dir 与本地 target_dir；源码说明会覆盖目标目录中已存在的文件，具体下载由后端实现。

**本场景的输入与输出**

本次从执行/产物主线回查接口；不是 _prepare 中的操作。调用前已有环境日志目录和本地 Trial 日志目录。

**接口与输入**

下面为固定版本的完整抽象方法声明。实际调用选定后端对象的方法；不会先由这段声明转发到后端。

```python
@abstractmethod
async def download_dir(self, source_dir: str, target_dir: Path | str):
    """
    Downloads a directory from the environment to the local machine. This overwrites
    existing files in the target directory.

    Args:
        source_dir: The path to the source directory in the environment.
        target_dir: The local path to which to copy the directory.
    """
```

| 输入 | 当前调用现场与接口要求 |
| --- | --- |
| self | 已用于本次执行的 self.agent_environment |
| source_dir: str | source_dir.as_posix()；日志源目录在环境里 |
| target_dir: Path 或 str | target_dir；接收日志的本地目录 |

**输出与返回位置**

副作用：目录内容回到本地 target_dir；源码明确已有同名文件会被覆盖。接口没有标注返回类型，上层仅 await；本轮未下载任何目录。

返回 _download_role_logs，再交回日志收集调用方。这里只完成文件交付；文件如何成为轨迹、Sample 或 reward 由后续各组件负责。挂载路径可能跳过下载，有筛选条件则走过滤辅助方法。

</details>

<details>
<summary id="card-baseenvironment-stop"><code>BaseEnvironment.stop</code></summary>

[`harbor/environments/base.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/base.py#L1112)

**使用场合**　执行或收尾阶段需要停止 Agent 环境；当前从 Trial._finalize 回查 _stop_agent_environment 的委派。

**具体内容**　接收 delete，约定停止环境并可选删除；基类没有资源操作代码，也没有标注返回类型。

**本场景的输入与输出**

这里已经离开准备阶段；沿收尾调用回查接口。shield 是上层等待包装，不是 stop 抽象接口本身的资源实现，本轮不展开取消机制。

**接口与输入**

下面为固定版本的完整抽象方法声明。实际调用选定后端对象的方法；不会先由这段声明转发到后端。

```python
@abstractmethod
async def stop(self, delete: bool):
    """Stops the environment and optionally deletes it."""
```

| 输入 | 当前调用现场与接口要求 |
| --- | --- |
| self | 本次 Trial 使用的具体环境对象 |
| delete: bool | 来自 self.config.environment.delete；控制停止时是否同时要求删除环境 |

**输出与返回位置**

副作用合同：停止环境，按 delete 请求可选删除。接口未标注返回类型，调用方只等待并更新自己的标记，不接收 TrialResult。delete=False 的保留/重用细节由后端决定；未验证任何资源已经释放。

本例返回 _stop_agent_environment，再回到 _finalize 补结束时间、写结果和发 END。环境也可能已在执行阶段停止，已有标记时 helper 会跳过；无需重新阅读整个 Trial.run。

</details>

{{< reading-card-navigation >}}
