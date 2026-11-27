---
title: "014 · 准备并运行 Agent，接清运行中的模型请求"
weight: 15
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

**看清 Harbor 管理的 Agent 怎样接入 Dressage 的模型请求通道：配置地址与身份、登记并激活路由、把请求交给对应 Proxy，再沿本次请求返回响应。**

保留完整链路作定位，深入阅读停在 Gateway 与 RolloutLLMProxy 的交接。RolloutLLMProxy 的协议转换、Dressage Proxy 的生成/记录及 SGLang 合同属于两条路线共享的补读范围，不继续平铺加入本步。

### 2. 指挥官、已有背景与停止位置

1. **Harbor 执行背景已讨论**：Trial._setup_agent → BaseInstalledAgent.setup，以及 _run_agent → _run_agent_phase → ClaudeCode.run；现有卡片按需回看，不重新遍历安装、模板和所有 Agent 分支。
2. **Dressage 运行前准备已讨论**：on_job_start 注入 AgentConfig，_on_start 经租约/Runtime 建立 token 与 Trial/Proxy 的绑定；runtime.call 的线程细节暂缓。
3. **当前待接的主线**：准备结束后的 AGENT_START 激活本轮路由；CLI 发请求后，Gateway 按 token 查表、交给 Proxy，并保留响应出口。只沿普通 Claude Code 路径，无 user-agent、load/resume。
4. **首轮停止位置**：能说明 CLI 使用哪个地址、请求属于哪次尝试、Gateway 交给哪个 Proxy、响应怎样回到同一 HTTP 请求。Agent 执行结束后只接回既有收尾位置，日志/产物/评测交给 Step 015。

### 3. 整体位置与本步阅读

#### 3.1 本步在 Harbor 接入主线中的位置

沿用 Step 010、012、013 的公共调用树。先在 `on_job_start` 回查路由配置，再从 Step 013 接入 `Agent.setup`。本步重点是 `_run_agent`：Harbor 等待 CLI 执行期间，模型请求经 Gateway 找到本次 Trial 的 Proxy。HTTP 往返在 3.2 的⑤展开，公共 Proxy 内部见 3.3。

```text
阅读位置  	阶段　　              	调用树                                              	公共交接说明
          	Slime 发起 rollout　　	generate_rollout_harbor_sync                     	# Slime 从配置的入口发起一批任务。
          	Dressage 组织批次     	├─ _run_harbor_rollout                           	# 组织整批工作，接回各轮结果，恢复样本组顺序。
          	　　　　              	│  ├─ _run_round → _run_partition                	# 按运行配置分区，每个分区运行一个 Harbor Job。
★ 前置回查	　　　　              	│  │  ├─ await plugin.on_job_start(job)          	# Job 运行前，插件挂接路由与生命周期回调。
          	Harbor 执行任务       	│  │  ├─ result = await job.run()                	# Dressage 在这里等待该分区的 JobResult。
          	　　　　              	│  │  │  ├─ _run_trials_with_queue               	# 将待运行配置交给队列，等待各次尝试的结果。
          	　　　　              	│  │  │  │  └─ … → Trial.run                     	# 以下展开其中一次尝试。
          	　　　　              	│  │  │  │     ├─ _prepare
          	　　　　              	│  │  │  │     │  ├─ … → Environment.start
★ 准备    	　　　　              	│  │  │  │     │  └─ … → Agent.setup
          	　　　　              	│  │  │  │     ├─ _run
★ 执行    	　　　　              	│  │  │  │     │  ├─ _run_agent                  	# Agent 执行期间，经 Gateway 和 Dressage Proxy 请求模型。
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

①–⑥ 从上到下表示执行时刻。下方三组函数卡沿用已有阅读编号。

{{< reading-scope-handoffs "dressage/topics/02-harbor-integration/steps/step-014-model-routing-and-api-contract" >}}

#### 第一部分：Harbor 的 Agent 准备与执行 · 保留已有背景

先恢复“怎样运行到 Claude CLI”。配置来源和 START 路由登记接第二部分；执行期间的激活和 HTTP 请求接第三部分。本段保留原 1–2.2 的入口，按需要回看。

| 阅读顺序与入口 | 从哪里进入 | 读到哪里停、返回哪里 |
| --- | --- | --- |
| 1. 准备包装 · 已讨论 | [Trial._prepare](#card-trial-_prepare) → [Trial._setup_agent](#card-trial-_setup_agent) | 环境交给 Agent.setup，设置准备超时并记录信息 |
| 1.1. Agent 共同准备 · 用途已讨论 | [BaseInstalledAgent.setup](#card-baseinstalledagent-setup) | 准备目录、委派 install、按需记录版本；具体 install 内部暂缓 |
| 2 前置. 接回执行阶段 · 已回看 | [Trial.run 的 _run 调用](#card-trial-run) → [SingleStepTrial._run 的第一项执行](#card-singlesteptrial-_run) | 只接清 _prepare 返回后如何来到 _run_agent，不重读整段生命周期 |
| 2. 单步任务启动 Agent 执行 · 已讨论 | [SingleStepTrial._run_agent](#card-singlesteptrial-_run_agent) | 看 instruction/target/timeout/user/load 的交接，正常返回后先同步输出，再继续 _run 的日志上传 |
| 2.1. 共用执行过程 · 主干已展示 | [Trial._run_agent_phase](#card-trial-_run_agent_phase) | 看开始记录、三个参数交接与结束回调；返回外层 _run_agent，同步输出 |
| 2.2. 具体 Agent 执行 · 主干已讨论 | [ClaudeCode.run](#card-claudecode-run) | 看题目如何进入 CLI、日志写到哪里；随后返回执行阶段与输出同步，模型请求路径另追 |

#### 第二部分：Dressage 的配置与路由登记 · 保留已有回查

为了知道第一部分的 CLI 地址和路由从哪里来，回查 Job 运行前的配置，以及某次 Trial START 时的登记。这里保留原 3–3.4 的入口；GatewayRuntime.call 的调度细节仍按需，不恢复为默认必读。

| 阅读顺序与入口 | 从哪里进入 | 读到哪里停、返回哪里 |
| --- | --- | --- |
| 3. 运行前路由准备 · 用途已讨论 | [on_job_start](#card-dressageharborplugin-on_job_start) | 取得网关、注入待运行配置、登记回调；返回后才调用 job.run |
| 3.1. 地址与 token 注入 · 按需回查 | [_inject_agent_routing](#card-_inject_agent_routing) | 修改 AgentConfig，返回 on_job_start 的配置循环 |
| 3.2. token 与 Trial/Proxy 绑定 · 已接到登记调用 | [DressageHarborPlugin._on_start](#card-dressageharborplugin-_on_start) | 从 START 事件接真实 trial_id 与已有 token，登记路由并保存 handle；返回事件分发后进入 _prepare |
| 3.3. 租约上的路由登记 · 委派已展示 | [GatewayLease.register](#card-gatewaylease-register) | 检查租约、委派 Runtime，再将 AttemptHandle 交回 _on_start |
| 3.3.1. 网关循环中的执行 · 机制回查 | [GatewayRuntime.call](#card-gatewayruntime-call) | 看操作投递与结果返回，业务登记由 _register 完成；取消细节暂缓 |
| 3.4. Runtime 实际登记 · 已有卡片 | [GatewayRuntime._register](#card-gatewayruntime-_register) | 看 Proxy 与 Trial 资料怎样放入 _routes；返回 handle，供后续操作与请求查表 |

#### 第三部分：路由激活与请求分派 · 当前接续

承接前两部分已有的 Agent、Gateway、路由 binding 和 handle；下表定位⑤的一次请求，以及⑥的执行阶段返回。

| 优先级与入口 | 函数定位/已有卡片 | 本轮问题与停止位置 |
| --- | --- | --- |
| **3.5 主卡：激活本轮交互** | [DressageHarborPlugin._on_agent_start](#card-dressageharborplugin-_on_agent_start) | 从已有 record/handle 得到 turn_id，调用 open_turn 并进入 ACTIVE；返回 _run_agent_phase，随后才运行 Agent |
| **3.5.1 已展开的短回查** | [AttemptHandle.open_turn](#card-attempthandle-open_turn) | 本轮补看完整短函数，接清已有 Proxy 与 turn_id、ACTIVE；返回 _on_agent_start，不重读 runtime.call |
| **4 主干已讨论：接收与分派 HTTP 请求** | [_GatewayASGI._handle_http](#card-_gatewayasgi-_handle_http) | 请求头 token → 查 binding → 委派 proxy.app → 使用原请求 send 返回；检查/容量/超时先认用途 |
| **5 当前收束：接回已有执行主线** | [Trial._run_agent_phase 结束段](#card-trial-_run_agent_phase) → [SingleStepTrial._run_agent](#card-singlesteptrial-_run_agent) → [SingleStepTrial._run](#card-singlesteptrial-_run) | 只回看结束回调与输出同步的交接，不新开一轮全生命周期阅读；详细结果处理在 Step 015 |

#### 3.3 公共 Proxy 补读与本步边界

两条路线都复用 RolloutLLMProxy 和 Dressage Proxy。下列内容另列一个共享补读范围，补的是 Topic 01 在 Agent 执行与轨迹收尾之间暂缓的请求/记录链；不重写 Step 006/007 的历史状态。

| 后续共同问题 | 候选源码入口；当前不展开 |
| --- | --- |
| Claude 请求怎样转换并转发，响应怎样转换回来 | RolloutLLMProxy._handle_proxy 及选定的 Anthropic 响应分支 |
| 模型请求怎样生成并记录一步交互 | Dressage Proxy 的 chat_completions / _chat_completions_pipeline；仅追正常生成和记录交接 |
| 默认后端的输入输出合同是什么 | SGLangRouterClient.generate；messages 到 token 的衔接、返回值与记录归属 |

**仍按需回查**：_safe、钩子容器、runtime.call 的跨线程/取消、全部网络策略和错误分支。取消/失败路径属于 Step 016；K8s 具体后端与环境合同遗留项仍在 Step 013/Agent Sandbox 专题。

**阅读与验证分开**：本步读通接入合同后可收束首轮阅读，但真实请求、trial/session 归属和响应的运行证据仍单列待办；不能据读过代码声称 Harbor 0.25 与当前 Dressage 已兼容运行。

{{< step-reading-panes stage="_run_agent" scopeColumns="true" readingPositions="true" aliases="plugin.on_job_start=DressageHarborPlugin.on_job_start,Agent.setup=BaseInstalledAgent.setup,_run_agent=SingleStepTrial._run_agent" tables="0,1,2" scopeHandoffs="dressage/topics/02-harbor-integration/steps/step-014-model-routing-and-api-contract" >}}

## 短期记忆（Short-term memory）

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
| 当前：Trial._setup_agent | 委派选定 Agent 的 setup；返回 _prepare 的用户上下文，接着执行 finally 和信息记录 |

技能上传的用途已讨论，当前回到默认用户上下文；下一处建议进入 _setup_agent，按既有分工属于 Step 014。准备阶段整体返回后，执行细分仍可回查 SingleStepTrial._run；该阶段前序主干，收尾见 Trial._finalize。这些执行与收尾操作不属于 _prepare 函数体，也不是当前要跳转的入口。

**Step 013 的交接记录（历史）**

技能上传用途已讨论，当前回到 `_prepare:649` 的 `with_default_user(...)`：临时设置环境操作的默认用户，退出后恢复。本例 user_agent=None，随后执行 `_setup_agent()`；这是 Step 014 的建议入口，尚未开始该步。_prepare 最后还会记录 stream 访问资料与 Agent 信息，当前只认用途。

**Step 014 的当前交接**

环境与技能准备完成后，当前 user_agent=None，进入 Trial._setup_agent。它正常返回后，退出默认用户上下文，继续 _write_stream_handle 与 agent_info 记录，再由 _prepare 返回 Trial.run。本轮只展开 _setup_agent。

</details>

<details>
<summary id="card-trial-_setup_agent"><code>Trial._setup_agent</code></summary>

[`harbor/trial/trial.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1880)

**使用场合**　环境已准备好，需要让已选 Agent 完成自身运行准备。

**具体内容**　给准备期间的环境命令补入变量，限时等待 Agent.setup，并记录准备耗时与日志。

**本场景的输入与输出**

已有 `self.agent`（选定的 Agent）和 `self.agent_environment`（前一步准备的同一个环境）。本函数无额外参数；正常返回 None，并更新 `self.result.agent_setup` 的开始/结束时间。

正常路径裁剪：先看实际委派，外围日志、计时与超时异常转换在下方完整源码中保留。

```python
# 准备期间，环境执行的命令临时带上 Agent 的附加环境变量。
with self.agent_environment.scoped_exec_env(self.agent.extra_env):
    await asyncio.wait_for(
        self.agent.setup(environment=self.agent_environment),  # 具体准备由这个 Agent 完成。
        timeout=self._agent_setup_timeout_sec,                 # 限制准备阶段的等待时间。
    )
```

返回 Trial._prepare 后退出默认用户上下文，再记录 stream 访问资料与 Agent 信息。此处尚未调用 Agent.run；实际准备步骤进入 BaseInstalledAgent.setup 查看。

</details>

<details>
<summary id="card-baseinstalledagent-setup"><code>BaseInstalledAgent.setup</code></summary>

[`harbor/agents/installed/base.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/agents/installed/base.py#L1126)

**使用场合**　Trial 把已准备的环境交给选定的 Agent。本轮沿用此前 claude-code 示例。

**具体内容**　准备环境中的安装目录和本地日志目录，委派具体安装，并按需查询版本。

**本场景的输入与输出**

`ClaudeCode` 继承 `BaseInstalledAgent`，没有重写 setup，所以调用来到这里；函数中的 `self` 仍是那个 ClaudeCode 实例。输入 `environment` 是上层传来的同一个环境。正常返回 None，产生目录/安装等副作用，并可能更新 `self._version`。

主干节选：异常转换与版本探测折叠保留。

```python
async def setup(self, environment: BaseEnvironment) -> None:
    # 在目标环境里确保 /installed-agent 目录存在，以 root 执行。
    await environment.exec(
        command="[ -d /installed-agent ] || mkdir -p /installed-agent",
        user="root",
    )

    # 在运行 Harbor 的本地准备日志目录；不是上面的环境目录。
    setup_dir = self.logs_dir / "setup"
    setup_dir.mkdir(parents=True, exist_ok=True)

    await self.install(environment)  # 本例委派 ClaudeCode.install；内部下一层再读。
    # 原码随后：若尚无版本记录，尝试查询版本并保存到 self._version。
```

正常结束后返回 Trial._setup_agent 的等待处，再由它补结束时间、返回 Trial._prepare。本轮先停在具体 install 的调用边界。

</details>

<details>
<summary id="card-trial-run"><code>Trial.run</code></summary>

[`harbor/trial/trial.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L601)

**使用场合**　Dressage 已创建 Harbor Job 并挂接插件；Job 通过其调度器运行一次 Trial。这里研究其中一份任务与一个 Agent 的尝试。

**具体内容**　建立结果记录、发出开始事件；准备环境与 Agent，委派具体工作；进入 finally 收尾，正常走到末尾时返回 TrialResult。

**本场景的输入与输出**

本步按 Harbor 0.25 的有效 Trial 对象理解；Dressage 前序调用方提供整体背景，跨版本运行尚未验证。

输入承载在 self 中：Trial 已持有本次 config、task、agent 和环境对象。当前不是直接传入一份 Slime Sample；输出为记录本次尝试的 TrialResult。结果对象在执行期间逐步填写，不能把返回 TrialResult 自动等同于任务答对。

**本轮先看这条正常主干：记录开始 → 准备 → 执行 → 收尾 → 返回**

以下节选省略 except 恢复分支，原函数保留在文末；注释只标关键阶段。

```python
self._init_result()
await self._emit(TrialEvent.START)  # [1] 建立结果记录，通知一次尝试开始。
try:
    await self._prepare()          # [2] 准备环境和 Agent。
    if not self.config.install_only:
        await self._run()          # [3] 执行任务；普通路径还会进行评测。
finally:
    try:
        await self._finalize()     # [4] 收尾、保存结果、发出结束事件。
    finally:
        try:
            self._scrub_jobs_dir() # 对落盘文本中的敏感值脱敏；本轮只定位。
        finally:
            self._close_logger_handler()
return self.result                 # [5] 交回这一次尝试的 TrialResult。
```

- **[1] 记录开始**：初始化的是本次 TrialResult，随后通知已挂接的开始回调；它与整份 JobResult 不同。
- **[2] 准备**：安排环境启动、环境检查和 Agent 准备，尚未在这里执行解题主流程。
- **[3] 执行**：本轮 install_only=False，所以进入 _run；普通单步实现组织 Agent 执行、产物收集与评测。
- **[4] 收尾**：进入 finally 执行收尾；落盘文本脱敏与日志关闭的嵌套 finally 本轮先保留位置。
- **[5] 返回**：正常走到末尾时返回 self.result。队列接住后判断是否重试；最终 TrialResult 才成为外层 Task 的结果。

本轮选择普通 SingleStepTrial：使用基类 Trial.run，self._run 对应 SingleStepTrial._run。single-step 指任务没有单独配置多个工作步骤，不表示 Agent 只能调用一次模型。

| 本函数中的入口 | 先知道它做什么 | 后续回到哪里 |
| --- | --- | --- |
| _prepare 函数卡 | 准备运行环境、检查环境并准备 Agent | 回到 install_only 判断和 _run 调用 |
| SingleStepTrial._run 函数卡 | 普通实现组织 Agent、产物及 Verifier | 返回 run，进入 finally |
| _finalize 函数卡 | 关闭 bridge、停止环境、写入结束时间/结果文件、发出 END | 回到嵌套 finally 清理目录和日志，再返回 self.result |

环境停止并非只在 _finalize：SingleStepTrial._run 会按评测模式在评测前后停止环境；这里先保留位置，后续读具体执行体时再展开。

</details>

<details>
<summary id="card-singlesteptrial-_run"><code>SingleStepTrial._run</code></summary>

[`harbor/trial/single_step.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/single_step.py#L37)

**使用场合**　_prepare 已准备好环境与 Agent，Trial.run 现在调用 self._run，执行本次任务尝试。

**具体内容**　运行 Agent，将日志按需传回环境、收集产物，进行评测，并按评测模式安排 Agent 环境停止。

**本场景的输入与输出**

**为什么从 Trial.run 来到这个类？**

本轮任务没有配置多个工作步骤，Trial.create 选用 SingleStepTrial。它继承 Trial.run，并实现自己的 _run；因此父函数里的 self._run() 会执行这里的代码。**run 管整次尝试的生命周期，_run 管准备完成后的执行阶段。** single-step 不限制 Agent 内部调用模型或工具的次数。

调用时 self 已持有题目、Agent、运行环境与本次结果记录；不再传入另一份题目。正常返回 None，执行与评测信息写入现有 self.result，产物写入本次尝试的产物目录；最后返回 TrialResult 的仍是外层 Trial.run。

**执行主干：解释直接放在代码旁边**

下面保留本函数完整执行语句，只调整注释；子函数的超时、失败与清理实现暂不展开。

```python
async def _run(self) -> None:
    # SHARED：沿用 Agent 环境评测；SEPARATE：在独立环境评测。
    mode = resolve_task_verifier_mode(self.task.config)

    await self._run_agent()          # 调用并等待 Agent 执行，不是在此定义方法。
    await self._upload_agent_logs()  # 按需把本地 Agent 日志传回运行环境。

    # 收集任务产物，供后续评测与记录使用。
    # SEPARATE 若需采集辅助服务产物，会先尝试停止主服务再采集。
    await self._collect_artifacts(
        stop_main_before_sidecars=(mode == VerifierEnvironmentMode.SEPARATE)
    )

    # 独立环境评测：Agent 环境已用完，可以先停止。
    if mode == VerifierEnvironmentMode.SEPARATE:
        await self._stop_agent_environment()

    await self._run_verifier()       # 执行评测，写入 self.result.verifier_result。
                                    # 若配置禁用评测，子函数直接返回。

    # 共用环境评测：评测还要用原环境，所以评测后再停止。
    if mode == VerifierEnvironmentMode.SHARED:
        await self._stop_agent_environment()
    # 正常返回 None，回到 Trial.run 的 finally。
```

这里先抓住 **Agent 执行 → 日志与产物 → 评测**。环境停止分别放在评测前或后，是因为评测是否还需要原环境；停止不自动等于删除资源，具体保留/删除由环境配置决定。

| 按需查看真实子函数 | 带着什么问题进入、读完回哪里 |
| --- | --- |
| 当前：SingleStepTrial._run_agent | 题目怎样交给 Agent 执行；返回第 41 行，继续日志与产物 |
| [_run_verifier:88](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/single_step.py#L88) | 怎样选择评测环境并写回结果；返回第 53 行，继续环境停止分支 |

Step 011 时只读本函数的组织顺序；Step 014 现已为当前 _run_agent 建卡，其他子函数仍按需进入。正常返回后接回 Trial.run 的 finally，完成后续收尾和最终结果返回。

</details>

<details>
<summary id="card-singlesteptrial-_run_agent"><code>SingleStepTrial._run_agent</code></summary>

[`harbor/trial/single_step.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/single_step.py#L74)

**使用场合**　准备阶段正常结束，install_only=False，开始一次普通单步任务的 Agent 执行。

**具体内容**　将题目、结果对象和执行参数交给 _run_agent_phase；处理指定的执行失败，最后同步 Agent 输出。

**本场景的输入与输出**

**忘记从哪里开始时**：TrialConfig 是一次尝试的配置；TrialQueue 先用 `Trial.create(trial_config)` 创建 Trial，再调用 `await trial.run()`。先回看 Trial.run 的 _prepare → _run，再看 SingleStepTrial._run 的第一项 _run_agent，就回到当前函数。具体 Agent.run 还在更下一层。

Agent、环境和 self.result 已存在；题目在 self.task.instruction 中。本轮普通运行，无待载入轨迹。方法正常返回 None，执行信息沿同一个结果对象保存，并通过最后的同步步骤补充。

完整函数，仅添加就地注释：

```python
async def _run_agent(self) -> None:
    try:  # 当前函数委派下一层执行。
        await self._run_agent_phase(
            target=self.result,               # 本次尝试已有的结果对象。
            instruction=self.task.instruction, # 交给 Agent 的题目内容。
            timeout_sec=self._agent_timeout_sec, # Agent 执行阶段的超时。
            user=self.task.config.agent.user,
            load=self._load_trajectory is not None, # 当前普通运行，为 False。
        )
    except (AgentTimeoutError, NonZeroAgentExitCodeError) as exc:
        self._record_exception(exc)  # 记录这两类执行失败。
    finally:
        await self._sync_agent_output(self.result)  # 正常或异常后都尝试取回日志、补充 AgentContext。
```

`_run_agent` 与 `_run_agent_phase` 是两个函数：当前函数用 try 委派执行、用 except 记录指定失败、用 finally 同步输出。这里还没有直接调用具体 Agent.run；下一层是 Trial._run_agent_phase。它正常返回后，先完成本函数的输出同步，再回到 SingleStepTrial._run 继续日志上传。

</details>

<details>
<summary id="card-trial-_run_agent_phase"><code>Trial._run_agent_phase</code></summary>

[`harbor/trial/trial.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L700)

**使用场合**　单步任务已把题目、结果对象和执行要求交过来，需要组织一次 Agent 执行。

**具体内容**　创建执行记录，安排执行期间的环境与同步，限时调用 Agent，最后记录结束并触发回调。

**本场景的输入与输出**

沿用普通单步任务：`target` 是现有 TrialResult，`instruction` 是题目文本，`timeout_sec/user` 是执行要求；`step_cfg=None`、`resume=False`、`load=False`、`self.user_agent=None`。Agent 和环境都已存在。

**1. 建立本次执行记录**

```python
# AGENT_START 是事件类型；_emit 依次等待对应回调，为执行前的接入工作留入口。
await self._emit(TrialEvent.AGENT_START)  # 此处通知生命周期；下面的 run 才接收题目执行。
target.agent_result = AgentContext()     # 供 Agent 填写执行信息的记录对象。
target.agent_execution = TimingInfo(started_at=self._now())

running_agent = self.agent               # 本轮使用已选定的主 Agent。
exec_env = self.agent.extra_env          # 执行期间叠加给环境命令的变量。
```

这个事件的 Dressage 处理入口见 _on_agent_start。

`_emit` 把任务名、config、result、lock 等组成事件交给已登记的 hook；instruction/environment/context 的执行交接在下面的 run。现有 Dressage 的对应回调用 open_turn 为本轮交互准备 turn，跨版本组合仍未运行验证。

**2. 把题目、环境与记录交给 Agent · 当前重点**

正常分支节选：默认用户、网络策略、命令变量、日志与 sync_trajectory 的包裹代码在下方完整源码中保留；load/resume/user-agent 分支本轮不走。

```python
run = running_agent.run  # 本轮普通执行；这里只取得方法，还没有运行。

await asyncio.wait_for(
    run(
        instruction=instruction,            # 题目：要完成什么。
        environment=self.agent_environment, # 环境：在哪里执行命令、读写文件。
        context=target.agent_result,        # 执行信息容器；本例由后续日志解析补充。
    ),
    timeout=timeout_sec,                     # 限制本次 Agent 执行的等待时间。
)
```

Agent.run 的接口返回 None，AgentContext 用于承载执行信息。本例 ClaudeCode.run 不在函数体内直接填写 context，外层输出同步会尝试从日志补充。本函数没有用 `result = await run(...)` 接另一份结果。

**3. 执行段结束，回到调用方**

以下位于执行段的 finally；当前没有 user-agent bridge，省略对应关闭分支。

```python
target.agent_execution.finished_at = self._now()
await self._emit(TrialEvent.AGENT_END)  # 调用已登记的结束回调。
```

一次模型 HTTP 响应返回后，CLI 可能继续调用工具或模型；要等整个 ClaudeCode.run 结束，才到这里的正常结束路径。AGENT_START 已经在运行前读过，本轮从等待 run 完成的位置接回即可。

AGENT_END 登记的 Dressage._on_agent_end 在正常路径中委派 _quiesce：停止本轮接收新请求，等待在途请求收尾、清掉当前 turn，让路由回到 READY。本轮只认这项收尾职责，不继续拆回调或调度内部。

本函数正常返回 None；外层 SingleStepTrial._run_agent 随后在自己的 finally 中执行 `_sync_agent_output(self.result)`。两层 finally 各有职责：这里记录执行结束，外层同步输出。

随后回到 SingleStepTrial._run，下一行是 `_upload_agent_logs()`，再到产物与评测，属于 Step 015。当前 Step 014 的接入首轮只需把这段返回接清；公共 Proxy 内部仍按共享补读单独安排。

</details>

<details>
<summary id="card-claudecode-run"><code>ClaudeCode.run</code></summary>

[`harbor/agents/installed/claude_code.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/agents/installed/claude_code.py#L2120)

**使用场合**　上层已选中 ClaudeCode，传入题目、可用环境和执行记录。

**具体内容**　准备配置与目录，把题目送入 Claude CLI，等待执行并将输出写入环境日志。

**本场景的输入与输出**

输入仍是同一份题目、环境与 AgentContext；本轮普通执行，`self._resume=False`、`self._load=False`。装饰器先调用 render_instruction 处理题目模板，当前不展开模板机制。

**1. 启动前已有的配置**

源码 2125–2192 准备 `env`（认证、模型、会话目录）、`setup_command`（建目录并按需注册 skills/memory/MCP）和 CLI flags，再在环境中执行准备命令。下面只保留交接；具体拼接见折叠源码。

```python
await self.exec_as_agent(environment, command=setup_command, env=env)
await self._upload_base_settings(environment)  # 接着上传本次需要的基础设置。
```

**请求目的地从哪里来 · 当前回查**

在更早的 运行 Job 之前，plugin.on_job_start 调用 _inject_agent_routing 修改每份 Agent 配置。Anthropic 分支节选如下，模型覆盖等细节暂略：

```python
env.update({
    "ANTHROPIC_API_KEY": token_template,    # Gateway 用这个路由身份区分不同尝试。
    "ANTHROPIC_AUTH_TOKEN": token_template,
    "ANTHROPIC_BASE_URL": advertise_url,   # 把模型请求的目的地设为 Gateway 地址。
})
agent.env = env  # 这里改的是 Agent 配置；随后由 Harbor 的 Agent 用于 CLI 执行。
```

```text
Claude CLI --HTTP--> Gateway --进程内分派--> 对应的 RolloutLLMProxy.app
```

Gateway 从请求头取路由 token，找到预先登记的 binding，再调用 binding.proxy.app。这个 proxy 在尝试开始时注册、在 AGENT_START 时激活；HTTP 是通信方式，目的地和分派由上述配置与代码决定。这里不是 Gateway 再通过 HTTP 请求另一个 RolloutLLMProxy 服务。

已进入 _inject_agent_routing 函数卡，接清地址/token 写入配置，以及 Harbor 创建 Agent 时怎样解析；Gateway 的接收与分派仍待后续。

**2. 题目进入 CLI，输出写入日志**

源码 2201–2220，保留实际命令拼接，只补关键注释。

```python
# 题目先放入一个临时命名的环境变量，shell 再通过 stdin 交给 Claude。
instruction_shell_var = f"claude_code_instruction_{uuid.uuid4().hex}"
instruction_env_var = instruction_shell_var.upper()
run_env = {**env, instruction_env_var: instruction}

await self.exec_as_agent(
    environment,
    command=(
        'export PATH="$HOME/.local/bin:$PATH"; '
        f'{instruction_shell_var}="${instruction_env_var}"; '
        f"unset {instruction_env_var}; "
        f'printf "%s" "${instruction_shell_var}" | '
        f"claude --verbose --output-format=stream-json "
        f"{settings_flag}"
        f"{extra_flags}"
        f"{resume_flag}"  # 本轮普通执行，不带 continue/resume。
        f"--print 2>&1 | tee "  # 合并标准错误；保存文件并保留标准输出流。
        f"{(self.environment_logs_dir / 'claude-code.txt').as_posix()}"
    ),
    env=run_env,
)
```

`--print` 采用非交互执行，`--output-format=stream-json` 让 CLI 输出流式 JSON；日志文件在目标环境中。是否把输出继续展示到本地控制台，由环境执行层决定。

**3. 正常返回与执行记录**

本函数正常返回 None，输出先保存在环境里的 `claude-code.txt` 及会话目录中；这里的函数体没有直接写入 `context`。后续外层 _run_agent 的输出同步在记录为空时，会尝试解析日志、构建轨迹并补充 AgentContext。不能把“接口收到了 context”理解为本方法已经填好它。

可选自定义 settings 的清理在本函数 finally 中；当前只认收尾用途。正常结束后回到执行阶段，再走结束记录与回调。

</details>

<details>
<summary id="card-_inject_agent_routing"><code>_inject_agent_routing</code></summary>

[`dressage/integrations/harbor/plugin.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/plugin.py#L1031)

**使用场合**　Job 执行前，Dressage 插件给 Harbor 各次尝试配置模型请求的目的地与路由身份。

**具体内容**　按协议修改 AgentConfig.env，按需覆盖模型名，并更新允许访问的主机名单。

**本场景的输入与输出**

当前沿用 Claude Code 的 Anthropic 路径。`agent` 是配置对象，`config` 是 Dressage 集成配置；`env_name` 是上方保存 token 的变量名，`advertise_url` 是要提供给 Agent 的 Gateway 地址。函数正常返回 None，就地更新配置。

下面保留地址与令牌注入主干；省略 OpenAI 分支、模型覆盖和主机名单处理，完整函数在下方。

```python
env = dict(getattr(agent, "env", {}) or {})
advertise_url = advertise_url.rstrip("/")
token_template = "${" + env_name + "}"  # 保存变量引用，稍后由 Harbor 解析出真实 token。
protocol = _agent_protocol(agent, config)

if protocol in {"anthropic", "both"}:
    env.update({
        "ANTHROPIC_API_KEY": token_template,    # Gateway 识别本次尝试的路由身份。
        "ANTHROPIC_AUTH_TOKEN": token_template,
        "ANTHROPIC_BASE_URL": advertise_url,   # CLI 的模型请求发到这个 Gateway 地址。
    })
agent.env = env  # 此处尚未启动 CLI，也未创建网络连接。
```

**Harbor 如何接住这份配置**

```python
# Harbor AgentFactory.create_agent_from_config 中的真实语句：
extra_env = resolve_env_vars(config.env)  # 把 ${变量名} 解析成之前保存的令牌。
# 随后通过 extra_env=extra_env 创建具体 Agent。
```

后续进入执行阶段与 ClaudeCode.run，这些配置被用于 CLI 的命令环境与模型连接。这里回查的是运行前配置，读完再接回 CLI 发请求的位置。

**收集边界**：CLI 必须实际使用这个地址，且所在环境能访问 Gateway。Proxy 能处理和记录经过它的模型请求/响应，其中可以包含提交给模型的消息和工具结果；未发送的内部状态、本地文件或绕过代理的请求不会因此被自动收集。

</details>

<details>
<summary id="card-dressageharborplugin-on_job_start"><code>DressageHarborPlugin.on_job_start</code></summary>

[`dressage/integrations/harbor/plugin.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/plugin.py#L261)

**使用场合**　Harbor Job 与插件对象已经创建，Job 尚未开始执行。

**具体内容**　取得 Gateway，为各份 TrialConfig 注入路由配置，保存关联资料，再登记生命周期回调。

**本场景的输入与输出**

输入是已创建的 Harbor Job；其待运行 TrialConfig 尚可修改。插件已有集成配置和 trial_bindings。正常返回 None，但 Job 的 Agent 配置与回调登记已更新，插件保存了 Gateway 租约和各 trial 的 slot 资料。

以下按正常路径保留三段交接。重复/恢复检查、网络审计、身份计算和失败清理折叠，未删除源码中的这些行为。

**1. 取出待执行配置，取得 Gateway**

```python
self._job_id = str(getattr(job, "id"))
self._compat = self._compat or _load_compat()
pending = list(_pending_trial_configs(self._compat, job))  # 已有的待运行 TrialConfig。

# 原码在此先检查配置和任务网络要求。
runtime = self._runtime or _default_gateway_runtime()
self._runtime = runtime
self._lease = await _maybe_await(runtime.acquire(self.config))
registry = runtime.secret_slots
gateway_url = _gateway_public_url(self.config, self._lease)  # 给 Agent 使用的地址。
```

**2. 给每份配置注入地址与身份**

```python
for trial_config in pending:
    trial_name = str(getattr(trial_config, "trial_name"))
    original_agent = getattr(trial_config, "agent")
    agent = _deep_copy_model(original_agent)  # 修改配置副本，不是在这里创建运行中的 Agent。

    # 原码还计算并发分组、实例身份和网络审计信息。
    slot_id = f"{self._job_id}:{trial_name}"
    env_name = "DRESSAGE_HARBOR_ROUTE_" + hashlib.sha256(
        slot_id.encode()
    ).hexdigest()[:24].upper()
    token = registry.create(job_id=self._job_id, slot_id=slot_id, env_name=env_name)
    token = registry.current(slot_id)
    os.environ[env_name] = token             # 保存本次路由凭证。
    _inject_agent_routing(agent, self.config, env_name, gateway_url)
    trial_config.agent = agent              # 写回，供后续 Harbor 创建 Agent。
    # 原码将 slot_id/env_name/实例身份等保存到 self._slots[trial_name]。
```

上面调用的 _inject_agent_routing 写入 BASE_URL 和 token 引用；它返回后继续处理下一份配置。这一段准备 slot，具体尝试的 route/Proxy 在后面的 START 回调中登记。

**3. 登记回调，返回 Job 调用方**

```python
self._ensure_artifact_dependencies()
# 以下是在登记函数；不是现在执行这些回调。
job.on_trial_started(self._safe(self._on_start, "START"))          # 以后登记尝试路由。
job.on_agent_started(self._safe(self._on_agent_start, "AGENT_START")) # 以后打开本轮 turn。
job.on_agent_ended(self._safe(self._on_agent_end, "AGENT_END"))
job.on_verification_started(
    self._safe(self._on_verification_start, "VERIFICATION_START")
)
job.on_trial_cancelled(self._safe(self._on_cancel, "CANCEL"))
job.on_trial_ended(self._safe(self._on_end, "END"))
self._started = True
```

正常返回 _run_partition，下一行是 `await job.run()`。之后各 Trial 运行到对应事件，才触发刚登记的回调；需要继续追具体 Trial 路由时，再回查已登记的 _on_start；仅解释配置改写时，读完本段即可回到 ClaudeCode.run。

</details>

<details>
<summary id="card-dressageharborplugin-_on_start"><code>DressageHarborPlugin._on_start</code></summary>

[`dressage/integrations/harbor/plugin.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/plugin.py#L639)

**使用场合**　Harbor 的 Trial 发出 START，调用此前挂上的 Dressage 回调；此时尚未进入 _prepare。

**具体内容**　Dressage 取得这次 Trial 的身份，将它与已有 token、对应 Proxy 的路由关联起来，保存后续操作这条路由的对象。

**本场景的输入与输出**

输入 `event` 提供本次 `trial_name/trial_id`；`self` 是 Dressage 插件，已有 on_job_start 保存的 `_slots`、Gateway 租约和 token 注册表。这里的 START 指完整 Trial 的开始，不是内部某个工作步骤，也不是稍后的 AGENT_START。

首次成功登记路径节选：省略重复检查、记录的附加字段和失败分支；完整源码折叠保留。先分清上面的钩子回调与路由登记，再沿数据变化读下面的主干。

```python
trial_name, trial_id = _event_key(event)    # 从 START 事件读身份，不在这里生成新 ID。
slot = self._slots.get(trial_name)           # 按名称接上 on_job_start 先前保存的资料。
registry = self._runtime.secret_slots
token = registry.current(slot.slot_id)      # 取出当前路由 token。

# 原码在这里创建 AttemptRecord，变量为 record，
# 并存入 self._attempts[(trial_name, trial_id)]；session_id 使用 trial_id。

spec = self._make_route_spec(
    trial_name=trial_name,
    trial_id=trial_id,                      # 这一次实际尝试的身份。
    instance_id=slot.instance_id,
    token=token,                            # 与 CLI 将携带的路由身份对应。
    expected_version=slot.expected_weight_version,
)
record.handle = await self._lease.register(spec)  # 向 Dressage 网关登记路由，保存操作对象。
record.phase = AttemptPhase.READY
```

**输出是状态变化，正常返回 None**：插件保存本次 AttemptRecord，以及注册返回的 handle。READY 表示这里的路由准备已完成；稍后的 AGENT_START 回调 才打开 turn、激活执行。返回 _emit(START) 后，Trial 继续 `_prepare()`。

当前先看清 `trial_id + 已有 token → RouteSpec → register → record.handle`；从 GatewayLease.register 继续看委派，实际业务可直接接 GatewayRuntime._register，看如何建立 token 到 Proxy 的表；调度机制按已有职责理解。

</details>

<details>
<summary id="card-gatewaylease-register"><code>GatewayLease.register</code></summary>

[`dressage/integrations/harbor/gateway.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/gateway.py#L389)

**使用场合**　_on_start 已准备好本次 Trial 的路由资料 spec，要通过已有租约提交登记。

**具体内容**　检查租约是否释放，将登记操作交给 Runtime 执行，原样交回结果。

**本场景的输入与输出**

`self` 是 on_job_start 通过 runtime.acquire 取得的 GatewayLease，持有 Runtime 的引用；`spec` 是上一层准备的 RouteSpec，带有本次尝试身份、token 和路由配置。正常返回 `AttemptHandle`，由 `_on_start` 存到 `record.handle`。

完整函数，仅调整换行、补充注释：

```python
async def register(self, spec: RouteSpec) -> AttemptHandle:
    if self._released:
        raise GatewayError("gateway lease is already released")

    return await self._runtime.call(
        lambda: self._runtime._register(spec)  # 把这次登记操作交给 Runtime 调度。
    )
```

`lambda` 将“执行 _register(spec)”这个操作交给本次 `runtime.call`；后者在 Gateway 所属事件循环执行它，并等待结果。当前进入 GatewayRuntime.call 看执行位置与结果返回；实际登记业务现从 GatewayRuntime._register 继续。

返回 _on_start 后，调用方保存 handle、标记 READY，再返回 Trial 的 START 事件分发。

</details>

<details>
<summary id="card-gatewayruntime-call"><code>GatewayRuntime.call</code></summary>

[`dressage/integrations/harbor/gateway.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/gateway.py#L506)

**使用场合**　GatewayRuntime 管理自己的后台线程和事件循环；租约调用方可能处在另一个循环，需要把登记操作交过去执行。

**具体内容**　若已在网关循环，直接 await 操作；否则投递到网关循环，用 Future 把结果或错误传回。

**本场景的输入与输出**

`runtime` 是 GatewayRuntime 对象，`call` 是项目定义的异步方法。输入 operation 是上面的无参函数；调用 `operation()` 得到 _register(spec) 的协程，再等待或安排它执行。正常返回该操作的结果，本次就是 AttemptHandle，最终存入 _on_start 的 record.handle。

**1. 先确认该在哪里执行**

```python
loop = self._loop  # 网关后台线程中已经运行的事件循环。
# 原码先检查这个循环是否仍在运行。
current_loop = asyncio.get_running_loop()
if current_loop is loop:
    return await operation()  # 已经在正确循环，直接执行并交回结果。
```

**2. 不在同一循环：交过去执行，再等结果**

下面是成功路径裁剪，省略取消、错误传递和状态竞态保护；完整实现折叠保留。

```python
result: concurrent.futures.Future[Any] = concurrent.futures.Future()

def submit() -> None:  # 这个回调将在网关循环里执行。
    task = loop.create_task(operation())  # 本例实际运行 _register(spec)。

    def completed(done: asyncio.Task[Any]) -> None:
        result.set_result(done.result())  # 将登记返回的 handle 放入结果对象。

    task.add_done_callback(completed)

loop.call_soon_threadsafe(submit)          # 把 submit 投递到网关循环。
return await asyncio.wrap_future(result)  # 调用方异步等结果，再交回 register。
```

这里安排的是本次操作执行，不是登记一个以后由 TrialEvent 触发的生命周期钩子。本轮先接清“在哪执行、结果怎样回来”，实际登记业务进入 GatewayRuntime._register；调度失败与取消细节暂不展开。

</details>

<details>
<summary id="card-gatewayruntime-_register"><code>GatewayRuntime._register</code></summary>

[`dressage/integrations/harbor/gateway.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/gateway.py#L594)

**使用场合**　已有 Gateway，收到某次 Trial 的身份、token 与代理配置，需要为它建立请求处理入口。

**具体内容**　创建对应 Proxy，把绑定记录放进路由表，进入应用生命周期，再返回操作对象。

**本场景的输入与输出**

`spec` 是 _on_start 准备的 RouteSpec，包含本次 Trial 身份、token 和上游配置。`self` 是已经运行的 GatewayRuntime。本函数新增 `_routes` 中的一条记录，正常返回 `AttemptHandle`，最终交回 _on_start 的 record.handle。

正常路径节选：容量、重复 token 检查与失败清理折叠保留。先关注创建 Proxy、保存路由表、交回操作对象三个动作。

```python
digest = _token_digest(spec.token)  # 用 token 的摘要作为查找键。
proxy = self._create_proxy(spec)    # 默认创建这次尝试对应的 RolloutLLMProxy。

lifespan_factory = getattr(
    getattr(proxy.app, "router", None), "lifespan_context", None
)
lifespan = lifespan_factory(proxy.app)
binding = _RouteBinding(
    spec=spec,                     # 保存 Trial 身份与代理配置。
    token_digest=digest,
    proxy=proxy,                   # 保存本次请求应交给的 Proxy 对象。
    lifespan=lifespan,
    semaphore=asyncio.Semaphore(
        self.config.gateway.limits.max_inflight_per_route
    ),
)
self._routes[digest] = binding      # 核心：在 Gateway 的路由表中保存这个对应关系。

await lifespan.__aenter__()         # 初始化 Proxy 应用的运行资源。
binding.state = AttemptState.READY
return AttemptHandle(self, binding) # 给调用方一个操作这条路由的对象。
```

`binding` 把 Trial 资料和 Proxy 放在一起；`handle` 供插件以后操作这条绑定。路由先为 READY，后续 AGENT_START 的 open_turn 再激活它。

**两种返回分开看**：当前登记函数返回的是 AttemptHandle，供 _on_start 保存；binding 留在 Gateway 路由表里。之后模型请求的 HTTP 响应沿本次请求自带的 send 返回 CLI，不依靠这里保存 Sandbox 回传地址。

**这张表以后用在哪里**

Gateway 收到请求时，会从请求头取 token，然后查刚才保存的表。以下仅定位消费位置，不在本轮展开 HTTP 处理函数：

```python
# _GatewayASGI._handle_http:886–887
digest = _token_digest(token)
binding = runtime._routes.get(digest)
# 验证与处理后，调用 binding.proxy.app(...) 处理该请求。
```

**钩子负责何时触发，当前函数负责建立什么关系。** 理解这里时，只需先知道 Harbor 的 START 会调用已经登记的 Dressage._on_start(event)；不用重读钩子存储、事件分发与跨循环调度内部。

</details>

<details>
<summary id="card-dressageharborplugin-_on_agent_start"><code>DressageHarborPlugin._on_agent_start</code></summary>

[`dressage/integrations/harbor/plugin.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/plugin.py#L694)

**使用场合**　Trial 已完成环境与 Agent 准备，即将开始 Agent 执行；Harbor 触发此前登记的 Dressage 回调。

**具体内容**　取回已登记的尝试，生成 turn_id，通过已有 handle 打开本轮交互，然后更新轮次和状态。

**本场景的输入与输出**

输入 event 用于找回同一次尝试的记录。已有 `record.trial_id`、`record.handle` 和 READY 路由；`turn_sequence` 初始为 0。正常返回 None，产生本轮 turn，并使对应路由和插件记录进入 ACTIVE。

完整函数，仅添加就地注释：

```python
async def _on_agent_start(self, event: Any) -> None:
    record = self._require_record(event)  # 按事件里的 trial_name/trial_id 查已有记录。
    if record.phase is AttemptPhase.ACTIVE:
        return  # 已激活，重复通知直接返回。
    if record.phase is not AttemptPhase.READY or record.handle is None:
        raise RuntimeError(
            f"AGENT_START is invalid while attempt is {record.phase.value}"
        )
    turn_id = f"{record.trial_id}:{record.turn_sequence}"  # 生成本轮编号，不用它查找 Proxy。
    await record.handle.open_turn(turn_id)  # handle 已关联 Proxy，把本轮编号交给它并激活路由。
    record.turn_sequence += 1  # 为下一轮交互准备序号。
    record.phase = AttemptPhase.ACTIVE  # 插件侧同步标记正在执行。
```

当前的查找关系是 `event 的 (trial_name, trial_id) → record → record.handle → binding.proxy`。`turn_id` 是交给这个已关联 Proxy 的本轮编号；这里不按 turn_id 重新查找 Proxy。

`record.phase` 是插件保存的尝试状态；Gateway 的 `binding.state` 在 open_turn 内部变为 ACTIVE。这些是已有内存对象的状态变化，不等于本函数已将轨迹持久化。此前只短核对上述关系；本轮按追问进入 AttemptHandle.open_turn 的短卡，调度机制仍不重复展开。

回调正常返回 _run_agent_phase，该函数继续建立执行记录、设置运行条件，再调用 ClaudeCode.run。新建的 turn_id 用于关联这一轮执行中的模型请求，不是每发一次 HTTP 就在这里生成一个新编号。

</details>

<details>
<summary id="card-attempthandle-open_turn"><code>AttemptHandle.open_turn</code></summary>

[`dressage/integrations/harbor/gateway.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/gateway.py#L292)

**使用场合**　调用方已生成 turn_id，当前 handle 已绑定本次 Trial 的 Proxy，路由为 READY。

**具体内容**　检查绑定状态，让 Proxy 接入本轮 turn，再把 Gateway 侧路由标为 ACTIVE。

**本场景的输入与输出**

`self` 就是现有 record.handle，内部已有 `_binding`；`turn_id` 来自上一层，当前没有传 backend_session_id，采用默认 None。正常返回 None，Proxy 保存本轮标识，Gateway 的 binding.state 进入 ACTIVE。

完整短函数，只补就地注释：

```python
async def open_turn(
    self, turn_id: str, backend_session_id: str | None = None
) -> None:
    async def operation() -> None:  # 先定义要交给网关循环执行的一组操作。
        binding = self._binding  # handle 已持有路由绑定，不按 turn_id 重新查找。
        if binding.state != AttemptState.READY:
            raise RouteStateError(
                f"cannot open turn for {self.trial_id}: route is {binding.state.value}"
            )
        # 让已关联的 Proxy 记录本轮交互标识。
        await binding.proxy.open_turn(
            turn_id, backend_session_id=backend_session_id
        )
        binding.state = AttemptState.ACTIVE  # 网关路由进入可接收请求的状态。

    await self._runtime.call(operation)  # 在网关所属循环执行上述操作。
```

`operation` 把检查、设置 turn 和更新状态放成一个可调用的操作。它定义在函数内，可直接使用这次的 self、turn_id、backend_session_id；定义时还没执行，下面的 runtime.call(operation) 才调用并等待它。这样符合 call 接收无参操作的接口，本轮不继续展开线程细节。

这里的 `binding.state` 属于 Gateway；返回后，调用方才更新插件的 `record.phase`。`runtime.call` 复用前序职责，不再次展开线程/取消机制。Proxy 内部怎样管理整轮模型请求留在公共补读，本轮只确认它接收 turn_id。

读完回到 _on_agent_start 的 await 之后，随后回调结束，Harbor 才继续 Agent 执行；下一张主卡仍是 Gateway 的 HTTP 接收与分派。

</details>

<details>
<summary id="card-_gatewayasgi-_handle_http"><code>_GatewayASGI._handle_http</code></summary>

[`dressage/integrations/harbor/gateway.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/gateway.py#L864)

**使用场合**　已登记并激活路由，Claude CLI 的一次模型请求现在到达 Gateway。

**具体内容**　从请求头识别路由，按配置处理请求内容与头部，交给对应 Proxy，并沿原请求返回响应。

**本场景的输入与输出**

沿用 Claude CLI 的普通模型请求，token 已配置并有对应 ACTIVE 路由。这里已经跨过 HTTP 边界：输入由 Web 服务器交入，不是 _on_agent_start 直接调用本函数。正常返回 None，HTTP 响应内容经 send 发出。

**1. 从请求头找到已有路由 · 当前先读**

正常请求节选：协议路径、token 缺失/冲突、未知与过期路由检查在完整源码中保留；这里先看凭证有效且路由已登记的情况。

```python
runtime = self._runtime
headers = list(scope.get("headers", []))
token, conflict = _extract_route_token(headers)  # 从请求头读取路由 token。
digest = _token_digest(token)
binding = runtime._routes.get(digest)            # 查前面 _register 建好的表。

if binding.state != AttemptState.ACTIVE:
    await _send_json(send, 409, {"error": "route_not_active"})
    return  # 对应前一步：路由还没有激活，就不能继续处理请求。
```

**2. 准备交给 Proxy 的请求**

下面接住已有 binding；并发容量与请求体大小的失败分支暂略。

```python
body = await _read_body(
    receive, runtime.config.gateway.limits.request_body_max_bytes
)
request_sequence = binding.request_sequence
binding.request_sequence += 1
rewritten_body = _rewrite_payload(body, binding.spec, request_sequence)  # 按配置处理模型/采样参数。
rewritten_scope = dict(scope)
rewritten_scope["headers"] = _rewrite_agent_headers(
    headers, len(rewritten_body)  # 移除 Agent 凭证头，更新请求体长度。
)
delegated_receive = _BufferedReceive(rewritten_body, receive)  # 让 Proxy 读到处理后的请求体。
tracked_send = _ActivitySend(send)                           # 保留本次请求的响应出口。
```

**3. 在进程内调用 Proxy，响应回到 CLI**

```python
await _dispatch_with_idle_timeout(
    binding.proxy.app(rewritten_scope, delegated_receive, tracked_send),
    tracked_send,
    timeout=runtime.config.gateway.limits.sse_idle_timeout_sec,  # 等待响应活动的空闲上限。
)
```

这是进程内的 ASGI 委派。Proxy 返回的响应消息经 tracked_send 调用原 send，回到正在等待这一请求的 CLI；本函数不另保存 Sandbox 回传地址。原实现最后在 finally 归还本次请求占用的并发名额。

一次 HTTP 响应返回后，CLI 还可以继续工具调用或发下一次模型请求；只有 Agent 执行结束，才接回外层 ClaudeCode.run。公共 Proxy 内部的协议转换与上游生成按既定补读范围另看。

**本轮只需接清四步**：按 token 查 binding → 整理请求 → 进程内委派 Proxy.app → 经原 send 返回响应。idle timeout 监测“多久没有响应活动”，不是整个 Agent 的总执行时限；长时间无响应活动会中断这次代理处理。路径/凭证/状态/大小/容量检查先认保护用途，不再逐个下钻辅助函数。

请求整形先记住：body 可按配置调整模型和采样参数，headers 会清理 Agent 凭证并更新长度；协议转换与真正的上游 HTTP 请求由公共 Proxy 负责。

</details>

{{< reading-card-navigation >}}
