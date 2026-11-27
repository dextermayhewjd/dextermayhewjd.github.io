# 01 · Dressage Step 014：准备并运行 Agent，接清运行中的模型请求

[主题入口](../../README.md) · [项目进度](../../../../README.md) · [前一范围](../step-013-harbor-kubernetes-environment/01-scope.md) · [后续结果范围](../step-015-harbor-results-and-samples/01-scope.md)

> 2026-11-14：按用户确认收窄深入范围。已讨论 Harbor Agent 执行与 Dressage 配置/路由登记；剩余主读为路由激活、Gateway 请求分派与响应出口。公共 Proxy 内部另列补读，不改旧步骤编号或完成状态。当前已进入第三部分的 HTTP 主卡，先看 token 查表；没有真实请求/模型/集群验证。

> **2026-11-17 回访入口：为厂商 API 接入恢复调用位置。** 下文“当前接续/当前收束”保留原阅读时点。此次先看 3.1 的 `Agent == HTTP ==> Gateway`，再看 3.2 第三部分的第 4 项 `_GatewayASGI._handle_http`，只恢复“请求从哪里来、交给谁”。具体模型请求的公共实现已记录在 Step 006，不重建一套函数卡：沿 3.3 转到 [Step 006 第 9.2b 项](../../../01-native-agent-rollout/steps/step-006-agent-execution/01-scope.md#model-request-reading)及其中的 [pipeline 函数卡](../../../01-native-agent-rollout/steps/step-006-agent-execution/02-short-term-memory/functions/dressage/proxy/server.py/create_app._chat_completions_pipeline.md)。本轮先定位消息输入、模型调用与结果消费，判断最小修改边界；不重读原生 dispatch，也未开始代码改造。实现约束见[API 评测方案](../../../../references/slime-api-evaluation-integration.md)。

## 1. 阅读目标

**看清 Harbor 管理的 Agent 怎样接入 Dressage 的模型请求通道：配置地址与身份、登记并激活路由、把请求交给对应 Proxy，再沿本次请求返回响应。**

保留完整链路作定位，深入阅读停在 Gateway 与 RolloutLLMProxy 的交接。RolloutLLMProxy 的协议转换、Dressage Proxy 的生成/记录及 SGLang 合同属于两条路线共享的补读范围，不继续平铺加入本步。

## 2. 指挥官、已有背景与停止位置

1. **Harbor 执行背景已讨论**：Trial._setup_agent → BaseInstalledAgent.setup，以及 _run_agent → _run_agent_phase → ClaudeCode.run；现有卡片按需回看，不重新遍历安装、模板和所有 Agent 分支。
2. **Dressage 运行前准备已讨论**：on_job_start 注入 AgentConfig，_on_start 经租约/Runtime 建立 token 与 Trial/Proxy 的绑定；runtime.call 的线程细节暂缓。
3. **当前待接的主线**：准备结束后的 AGENT_START 激活本轮路由；CLI 发请求后，Gateway 按 token 查表、交给 Proxy，并保留响应出口。只沿普通 Claude Code 路径，无 user-agent、load/resume。
4. **首轮停止位置**：能说明 CLI 使用哪个地址、请求属于哪次尝试、Gateway 交给哪个 Proxy、响应怎样回到同一 HTTP 请求。Agent 执行结束后只接回既有收尾位置，日志/产物/评测交给 Step 015。

## 3. 整体位置与本步阅读

<a id="whole-flow"></a>

### 3.1 本步在 Harbor 接入主线中的位置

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

<a id="reading-navigation"></a>

### 3.2 本步骨架与阅读顺序

<a id="routing-reading-purpose"></a>

①–⑥ 从上到下表示执行时刻。下方三组函数卡沿用已有阅读编号。

<!-- scope-trees:start -->

普通单步任务，沿用 Claude Code、无 user-agent、无 load/resume 的正常路径。树枝表示调用层级，⇒ 表示事件回调，HTTP 箭头表示 CLI 运行期间的一次请求与响应。

```text
执行时刻       	调用树                                                                       	执行与交接
               	_run_partition
① Job 运行前   	├─ DressageHarborPlugin.on_job_start(job)                                    	取得 Gateway 地址与租约，登记生命周期回调。
               	│  └─ _inject_agent_routing(...)                                             	将地址和 trial token 引用写进 Agent 配置。
               	└─ result = await job.run()                                                  	Dressage 等待整个 Job。下面跟入队列中的一次尝试。
               	   └─ … → Trial.run

② Trial 开始   	      ├─ _emit(START)
               	      │  ⇒ DressageHarborPlugin._on_start(event)
               	      │     └─ GatewayLease.register(spec)
               	      │        └─ GatewayRuntime.call(...)
               	      │           └─ GatewayRuntime._register(spec)                          	在网关循环创建 Proxy，写入 _routes[digest]。
               	      │  ← record.handle 接住 AttemptHandle                                  	路由进入 READY。回调返回 Trial.run。

③ 准备 Agent   	      ├─ Trial._prepare
               	      │  └─ … → with_default_user(...)                                       	接 Step 013，此时环境已启动并完成准备。
               	      │     └─ Trial._setup_agent()
               	      │        └─ … → BaseInstalledAgent.setup(...)                          	在环境中准备安装目录，在 Harbor 本地准备日志目录。
               	      │           ├─ await self.install(environment)                         	本例进入 ClaudeCode.install，复用或安装 CLI。
               	      │           └─ 按需探测并记录 CLI 版本
               	      │  ← _prepare 返回 Trial.run                                           	准备结束，开始执行题目。

④ 开始执行     	      └─ SingleStepTrial._run
               	         ├─ SingleStepTrial._run_agent()
               	         │  ├─ Trial._run_agent_phase(...)
               	         │  │  ├─ _emit(AGENT_START)
               	         │  │  │  ⇒ DressageHarborPlugin._on_agent_start(event)
               	         │  │  │     └─ AttemptHandle.open_turn(turn_id)                     	激活②登记的路由，回到执行阶段。

⑤ CLI 运行期间 	         │  │  ├─ await ClaudeCode.run(...)                                  	将题目交给 CLI，Harbor 等待它完成。
               	         │  │  │   CLI ──HTTP──▶ _GatewayASGI.__call__
               	         │  │  │                 └─ _GatewayASGI._handle_http(...)
               	         │  │  │                    ├─ binding = runtime._routes.get(digest) 	从请求头取 token，按摘要查到②登记的绑定。
               	         │  │  │                    └─ binding.proxy.app(..., tracked_send)  	交给这次尝试的 Proxy。
               	         │  │  │   CLI ◀──响应── 本次 HTTP 请求的 send                       	CLI 继续做题，可以再次请求模型；Harbor 仍在等待。

⑥ CLI 完成后   	         │  │  └─ finally → _emit(AGENT_END)                                 	正常路径上，ClaudeCode.run 已返回，执行阶段记录结束时间。
               	         │  │     ⇒ plugin._on_agent_end → _quiesce(record)                  	收尾本轮路由，返回 _run_agent。
               	         │  └─ finally → await _sync_agent_output(...)                       	同步输出，返回 SingleStepTrial._run。
               	         └─ await _upload_agent_logs()                                       	接 Step 015 的日志、产物与评测。
```

<!-- scope-trees:end -->

<a id="reading-part-1"></a>

#### 第一部分：Harbor 的 Agent 准备与执行 · 保留已有背景

先恢复“怎样运行到 Claude CLI”。配置来源和 START 路由登记接第二部分；执行期间的激活和 HTTP 请求接第三部分。本段保留原 1–2.2 的入口，按需要回看。

| 阅读顺序与入口 | 从哪里进入 | 读到哪里停、返回哪里 |
| --- | --- | --- |
| 1. 准备包装 · 已讨论 | [Trial._prepare](02-short-term-memory/functions/harbor/trial/trial.py/Trial._prepare.md#prepare-agent-call) → [Trial._setup_agent](02-short-term-memory/functions/harbor/trial/trial.py/Trial._setup_agent.md#setup-agent-mainline) | 环境交给 Agent.setup，设置准备超时并记录信息 |
| 1.1. Agent 共同准备 · 用途已讨论 | [BaseInstalledAgent.setup](02-short-term-memory/functions/harbor/agents/installed/base.py/BaseInstalledAgent.setup.md#installed-agent-setup-mainline) | 准备目录、委派 install、按需记录版本；具体 install 内部暂缓 |
| 2 前置. 接回执行阶段 · 已回看 | [Trial.run 的 _run 调用](02-short-term-memory/functions/harbor/trial/trial.py/Trial.run.md#run-call) → [SingleStepTrial._run 的第一项执行](02-short-term-memory/functions/harbor/trial/single_step.py/SingleStepTrial._run.md#single-step-run-mainline) | 只接清 _prepare 返回后如何来到 _run_agent，不重读整段生命周期 |
| 2. 单步任务启动 Agent 执行 · 已讨论 | [SingleStepTrial._run_agent](02-short-term-memory/functions/harbor/trial/single_step.py/SingleStepTrial._run_agent.md#run-agent-mainline) | 看 instruction/target/timeout/user/load 的交接，正常返回后先同步输出，再继续 _run 的日志上传 |
| 2.1. 共用执行过程 · 主干已展示 | [Trial._run_agent_phase](02-short-term-memory/functions/harbor/trial/trial.py/Trial._run_agent_phase.md#run-agent-phase-mainline) | 看开始记录、三个参数交接与结束回调；返回外层 _run_agent，同步输出 |
| 2.2. 具体 Agent 执行 · 主干已讨论 | [ClaudeCode.run](02-short-term-memory/functions/harbor/agents/installed/claude_code.py/ClaudeCode.run.md#claude-run-mainline) | 看题目如何进入 CLI、日志写到哪里；随后返回执行阶段与输出同步，模型请求路径另追 |

<a id="reading-part-2"></a>

#### 第二部分：Dressage 的配置与路由登记 · 保留已有回查

为了知道第一部分的 CLI 地址和路由从哪里来，回查 Job 运行前的配置，以及某次 Trial START 时的登记。这里保留原 3–3.4 的入口；GatewayRuntime.call 的调度细节仍按需，不恢复为默认必读。

| 阅读顺序与入口 | 从哪里进入 | 读到哪里停、返回哪里 |
| --- | --- | --- |
| 3. 运行前路由准备 · 用途已讨论 | [on_job_start](02-short-term-memory/functions/dressage/integrations/harbor/plugin.py/DressageHarborPlugin.on_job_start.md#job-start-mainline) | 取得网关、注入待运行配置、登记回调；返回后才调用 job.run |
| 3.1. 地址与 token 注入 · 按需回查 | [_inject_agent_routing](02-short-term-memory/functions/dressage/integrations/harbor/plugin.py/_inject_agent_routing.md#inject-routing-mainline) | 修改 AgentConfig，返回 on_job_start 的配置循环 |
| 3.2. token 与 Trial/Proxy 绑定 · 已接到登记调用 | [DressageHarborPlugin._on_start](02-short-term-memory/functions/dressage/integrations/harbor/plugin.py/DressageHarborPlugin._on_start.md#trial-start-mainline) | 从 START 事件接真实 trial_id 与已有 token，登记路由并保存 handle；返回事件分发后进入 _prepare |
| 3.3. 租约上的路由登记 · 委派已展示 | [GatewayLease.register](02-short-term-memory/functions/dressage/integrations/harbor/gateway.py/GatewayLease.register.md#lease-register-mainline) | 检查租约、委派 Runtime，再将 AttemptHandle 交回 _on_start |
| 3.3.1. 网关循环中的执行 · 机制回查 | [GatewayRuntime.call](02-short-term-memory/functions/dressage/integrations/harbor/gateway.py/GatewayRuntime.call.md#runtime-call-mainline) | 看操作投递与结果返回，业务登记由 _register 完成；取消细节暂缓 |
| 3.4. Runtime 实际登记 · 已有卡片 | [GatewayRuntime._register](02-short-term-memory/functions/dressage/integrations/harbor/gateway.py/GatewayRuntime._register.md#runtime-register-mainline) | 看 Proxy 与 Trial 资料怎样放入 _routes；返回 handle，供后续操作与请求查表 |

已有卡片保留原话和未解问题，不代表每个内部实现都已掌握。需要恢复背景时在这一部分回看，接清后返回第三部分。

<a id="reading-part-3"></a>

#### 第三部分：路由激活与请求分派 · 当前接续

承接前两部分已有的 Agent、Gateway、路由 binding 和 handle；下表定位⑤的一次请求，以及⑥的执行阶段返回。

<a id="current-reading"></a>

> **当前回到：[Trial._run_agent_phase 的结束段](02-short-term-memory/functions/harbor/trial/trial.py/Trial._run_agent_phase.md#run-agent-phase-finish)**，对应第 5 项。只接清正常执行结束与返回，不重读 AGENT_START、Agent 选择和所有环境包装。
>
> **时机**：一次 HTTP 响应并不代表 Agent 已结束；等整个 ClaudeCode.run 正常返回，再记录 finished_at、触发 AGENT_END。结束回调只认本轮请求收尾的用途。
>
> **返回哪里**：外层 _run_agent 在 finally 同步输出，再回到 SingleStepTrial._run 的日志上传；详细日志、产物与评测由 Step 015 接续。
>
> **本步收束边界**：不再新增一批辅助函数。接清这段后可整理接入主线的首轮总结；公共 Proxy 的请求生成主线已于 2026-11-16 补读并按用户要求收束，记录与响应转换内部保留按需回查；真实运行验证仍待进行。

<a id="reading-sequence"></a>

| 优先级与入口 | 函数定位/已有卡片 | 本轮问题与停止位置 |
| --- | --- | --- |
| **3.5 主卡：激活本轮交互** | [DressageHarborPlugin._on_agent_start](02-short-term-memory/functions/dressage/integrations/harbor/plugin.py/DressageHarborPlugin._on_agent_start.md#agent-start-mainline) | 从已有 record/handle 得到 turn_id，调用 open_turn 并进入 ACTIVE；返回 _run_agent_phase，随后才运行 Agent |
| **3.5.1 已展开的短回查** | [AttemptHandle.open_turn](02-short-term-memory/functions/dressage/integrations/harbor/gateway.py/AttemptHandle.open_turn.md#open-turn-mainline) | 本轮补看完整短函数，接清已有 Proxy 与 turn_id、ACTIVE；返回 _on_agent_start，不重读 runtime.call |
| **4 主干已讨论：接收与分派 HTTP 请求** | [_GatewayASGI._handle_http](02-short-term-memory/functions/dressage/integrations/harbor/gateway.py/_GatewayASGI._handle_http.md#gateway-http-route) | 请求头 token → 查 binding → 委派 proxy.app → 使用原请求 send 返回；检查/容量/超时先认用途 |
| **5 当前收束：接回已有执行主线** | [Trial._run_agent_phase 结束段](02-short-term-memory/functions/harbor/trial/trial.py/Trial._run_agent_phase.md#run-agent-phase-finish) → [SingleStepTrial._run_agent](02-short-term-memory/functions/harbor/trial/single_step.py/SingleStepTrial._run_agent.md#run-agent-mainline) → [SingleStepTrial._run](02-short-term-memory/functions/harbor/trial/single_step.py/SingleStepTrial._run.md#single-step-run-mainline) | 只回看结束回调与输出同步的交接，不新开一轮全生命周期阅读；详细结果处理在 Step 015 |

当前已建立 3.5、按需展开的 3.5.1 和第 4 项卡；现在回到第 5 项接清返回，不据此认定所有机制已掌握。其余未进入的辅助函数不提前建卡。上表两张主卡均属于 Dressage；当前不追加 Harbor 专属实现的默认必读项。

### 3.3 公共 Proxy 补读与本步边界

2026-11-16：已补读请求转发、pipeline 与生成控制器/客户端的正常交接。用户确认为理解本步 Gateway 与 Proxy 的关系已足够；下列条目保留职责与按需定位，不再作为返回 Harbor 主线前必须逐函数展开的清单。

两条路线都复用 RolloutLLMProxy 和 Dressage Proxy。下列内容另列一个共享补读范围，补的是 Topic 01 在 Agent 执行与轨迹收尾之间暂缓的请求/记录链；不重写 Step 006/007 的历史状态。

| 后续共同问题 | 候选源码入口；当前不展开 |
| --- | --- |
| Claude 请求怎样转换并转发，响应怎样转换回来 | RolloutLLMProxy._handle_proxy 及选定的 Anthropic 响应分支 |
| 模型请求怎样生成并记录一步交互 | Dressage Proxy 的 chat_completions / _chat_completions_pipeline；仅追正常生成和记录交接 |
| 默认后端的输入输出合同是什么 | SGLangRouterClient.generate；messages 到 token 的衔接、返回值与记录归属 |

这一补读只追一条正常请求，不通读整个 Proxy。按 2026-11-14 用户确认，入口直接放在 [Topic 01 · Step 006 的原调用位置](../../../01-native-agent-rollout/steps/step-006-agent-execution/01-scope.md#model-request-reading)：send_message → _run_claude_turn 的进程启动段 → 跨 HTTP 进入 Proxy；未读函数实际展开时再建卡，不新增 Step 018。接续为：本步接入边界收束 → Step 006 的公共 Proxy 补读 → Step 015 结果与评测。

**仍按需回查**：_safe、钩子容器、runtime.call 的跨线程/取消、全部网络策略和错误分支。取消/失败路径属于 Step 016；K8s 具体后端与环境合同遗留项仍在 Step 013/Agent Sandbox 专题。

**阅读与验证分开**：本步读通接入合同后可收束首轮阅读，但真实请求、trial/session 归属和响应的运行证据仍单列待办；不能据读过代码声称 Harbor 0.25 与当前 Dressage 已兼容运行。

<details>
<summary>源码版本、历史与验证边界</summary>

- Harbor 使用 v0.25.0 发布提交 fdba28fc411e47e8765420a1a063b4918fce3def；不混用领先该标签的本地 main。
- Dressage 使用 3e3142fe8ea07e4504c3b20a936a4c201a3de44c，原依赖与运行时门禁仍约束 Harbor 0.18，组合运行尚未验证。
- [分为三部分前的 scope](references/history/2026-11-14-before-three-part-reading-navigation.md)保留当时排版；[本次收窄前的完整 scope](references/history/2026-11-14-before-narrowing-agent-routing-scope.md)保留原阅读清单与历史位置；[更早的整体结构](references/history/2026-11-12-before-call-order-scope.md)继续保留。
- Topic 01 曾明确暂缓模型 API 采集内部，见 [Step 007 形成过程](../../../01-native-agent-rollout/steps/step-007-proxy-finalization-and-trajectory/04-flow.md)。后续补读不等于否定此前按范围完成的首轮阅读。
- 本次仅调整范围与导航；既有函数卡和 03 的 98 份继承记录保持，不提前创建未读卡。

</details>
