# 01 · Dressage Step 013：创建并启动 Environment，对齐 Agent Sandbox 能力

[主题入口](../../README.md) · [项目进度](../../../../README.md) · [前一步总结](../step-012-task-agent-verifier/05-task-flow.md) · [下一范围](../step-014-model-routing-and-api-contract/01-scope.md)

> 状态：2026-11-13，按用户明确的范围先读环境接口，不进入具体后端。对象创建、启动包装与 BaseEnvironment.start 已讨论；exec、文件传输、stop 的六张方法卡已按用户要求建立，尚待逐项讨论。Agent Sandbox 实现与运行验证保留为待办，本步尚未完成。

> **2026-11-17 回访**：Step 016 的清理主线之后，用户要求先核对环境接口及现成接入例子。见[沙箱接口对照与阅读入口](../../../../references/harbor-sandbox-interface-map.md)。下方旧导航保留当时阅读位置；本轮不将旧卡片状态升级为已掌握，也未开始接入实验。

> **同日补充目标**：用户进一步要求理解 DSec 所代表的系统问题，以及题目环境怎样经预热池、Claim 和 Kubernetes 交给 `Environment.start()`。本轮系统图见[沙箱供给与预热](../../../../references/sandbox-supply-prewarm-and-kubernetes.md)；先建立这一交接模型，具体函数入口为后续建议。

> **2026-11-17 运行前提与组合判断**：用户要求从 Slime 出发，在无本地 GPU 的条件下调用国内厂商 LLM API，先完成任务执行与评测。独立记录见[Slime 起点的 API 评测方案](../../../../references/slime-api-evaluation-integration.md)。下方历史骨架保留原调用语境；新的无 GPU 入口与 API 适配尚待核对，不能将原训练路径视为已支持该方案。

## 1. 阅读目标

**先看清 Harbor 如何取得和启动环境对象，再认清执行命令、文件传输与停止的接口要求；用这些合同继续理解 Agent 执行主线。**

目标仍是接入 Agent Sandbox。本轮只确定调用方需要环境提供什么能力，具体适配与性能机制留到实施时核对。

## 2. 指挥官、入口条件与边界

1. **入口**：接 Step 012 的 [Trial._init_agent_environment:1453](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1453)。这里创建本地 Environment 对象；实际启动在 Trial.run 的 _prepare 内，二者分开阅读。
2. **已有输入**：接住 Step 012 的运行配置、Task 与 Agent 对象；此前 hello-world / Docker 仅用于解释共同参数。后续实现阅读以 K8s / kubernetes-sigs/agent-sandbox 为目标，先看 BaseEnvironment 合同，再核对现有 UpstreamK8sSandbox 与 Harbor 的适配接缝；DockerEnvironment.start 不列为必读，不预设现有 K8s 类已直接接入 Harbor。
3. **首轮阅读停止位置**：能说明对象创建与实际启动的区别，认清 start/exec/upload/download/stop 的参数、方向和返回；沿 _prepare 的健康检查接清 exec 的调用，skills 上传和默认用户先认用途，再进入 Step 014 的 Agent.setup。未读完这些接口前，不把首轮标为结束。
4. **实施待办**：具体 Agent Sandbox Environment、接口映射、冷创建/文件/命令/回收验证尚未完成。后续接入时回访；WarmPool/Claim、ACK/GKE 设计和性能优化不作为本轮接口阅读前置。

## 3. 整体位置与本步阅读

<a id="whole-flow"></a>

### 3.1 本步在 Harbor 接入主线中的位置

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

<a id="reading-navigation"></a>

### 3.2 本步骨架与阅读顺序

**当前范围：只看调用合同，暂缓具体后端。** start 接口已读，剩余六个运行方法已按确认范围建卡，仍待逐项接清。下面只链接本地函数卡，卡片建立不代表阅读完成。

**阅读导航随实际问题更新。** 左栏顺读四个动作，中栏的函数编号对应下方阅读表，右栏说明该动作的结果或执行条件。逐段带读时更新当前函数、停留位置、回查入口和返回位置，不按卡片清单一次读完。已讨论内容与待读内容分别标明。

<a id="current-reading"></a>

> **当前函数：[Trial._prepare](02-short-term-memory/functions/harbor/trial/trial.py/Trial._prepare.md#prepare-agent-call)**，停在技能上传返回后的第 649 行。
>
> **已接清什么**：健康检查的用途、把本地技能目录放入环境；具体传输后端与其余接口仍有待回查。
>
> **下一处建议**：先认清 `with_default_user(...)` 临时设置默认用户，再沿当前 user_agent=None 分支进入 `Trial._setup_agent:1880`。该函数属于 Step 014，尚未开始该步。
>
> **本步边界**：未逐项阅读的运行接口和实际适配验证仍保留，推荐下一入口不等于 Step 013 全部完成。其余接口可否在后续真实消费位置回查，作为后续安排建议。

<!-- scope-trees:start -->

**接 Step 012 · 环境对象从哪里来**

```text
[1] 创建对象 	Trial.__init__ → self._init_agent_environment()
             	└─ self.agent_environment = EnvironmentFactory.create_environment_from_config(...) 	# Trial 保存工厂返回的环境对象，供 _prepare 启动。
```

**本步主树 · Trial 怎样准备环境并交给 Agent**

```text
本步动作   	调用骨架                                                      	结果或条件
           	Trial._prepare
启动环境   	├─ [2] await self._setup_agent_environment()
           	│  └─ [2.1] await self._start_agent_environment()
           	│     └─ await asyncio.wait_for(...)
           	│        └─ [3] self.agent_environment.start(force_build=...) 	# 启动 [1] 保存的环境，完成后回到 _prepare。

检查就绪   	├─ [3A.0] await self.agent_environment.run_healthcheck()
           	│  └─ [3A] result = await self.exec(hc.command, ...)          	# 有检查配置时执行命令，返回码为 0 即通过。

上传技能   	├─ [3B.0] await self._upload_injected_skills()
           	│  └─ … → [3B] await self.agent_environment.upload_dir(...)   	# 有注入技能且目标目录已确定时，逐个上传。

交给 Agent 	└─ with self.agent_environment.with_default_user(...)
           	   └─ await self._setup_agent()                               	# 本例 user_agent=None，接 Step 014 的 Agent 准备。
```

**本步接口回查 · 文件传输与环境回收**

```text
[3B] 本地 → 环境 	upload_file(...)、upload_dir(...)                          	# 技能上传使用 upload_dir。
     环境 → 本地 	download_file(...)、download_dir(...)
[3C] 正常停止    	SingleStepTrial._run → … → self._stop_agent_environment()  	# separate 模式在 verifier 前停止，shared 模式在 verifier 后停止。
     最终清理    	Trial.run 的 finally → _finalize → _stop_agent_environment 	# 已标记停止时直接返回，否则调用下方接口。
     停止接口    	self.agent_environment.stop(delete=...)                    	# 按环境配置传入 delete。
```

<!-- scope-trees:end -->

<a id="reading-sequence"></a>

| 阅读位置 | 本地函数卡或待建入口 | 本轮看清什么、返回哪里 |
| --- | --- | --- |
| 1. 环境对象创建 · 已讨论 | [Trial._init_agent_environment](02-short-term-memory/functions/harbor/trial/trial.py/Trial._init_agent_environment.md) · [调用方 Trial.__init__](02-short-term-memory/functions/harbor/trial/trial.py/Trial.__init__.md) | 已知配置与题目要求怎样交给工厂，保存到 self.agent_environment；对象存在不等于环境已经启动。 |
| 2. 启动包装 · 已讨论 | [Trial._setup_agent_environment](02-short-term-memory/functions/harbor/trial/trial.py/Trial._setup_agent_environment.md) · [调用方 _prepare](02-short-term-memory/functions/harbor/trial/trial.py/Trial._prepare.md) | 启动事件、计时与委派；后续 _prepare 的健康检查、skills、默认用户只认用途。 |
| 2.1. 启动调用与超时 · 已讨论 | [Trial._start_agent_environment](02-short-term-memory/functions/harbor/trial/trial.py/Trial._start_agent_environment.md) | 已知 force_build 怎样传给具体对象、wait_for 等待和超时转换；不下钻后端启动。 |
| 3. 启动接口 · 已讨论 | [BaseEnvironment.start](02-short-term-memory/functions/harbor/environments/base.py/BaseEnvironment.start.md) | start 定义已认清；返回启动包装，再回到 _prepare，继续健康检查。 |
| 3A.0. 健康检查 · 用途已讨论 | 从 [Trial._prepare 的调用入口](02-short-term-memory/functions/harbor/trial/trial.py/Trial._prepare.md#prepare-healthcheck-call) 进入 [BaseEnvironment.run_healthcheck](02-short-term-memory/functions/harbor/environments/base.py/BaseEnvironment.run_healthcheck.md#healthcheck-loop) | HTTP 示例的就绪检查用途已讨论；循环与 exec 细节按需回查，正常返回 _prepare 后继续 3B.0。 |
| 3A. 命令执行 · 按需回查 | [BaseEnvironment.exec（含 ExecResult）](02-short-term-memory/functions/harbor/environments/base.py/BaseEnvironment.exec.md)；卡已建，待讨论 | 看 command/cwd/env/timeout_sec/user，输出 return_code/stdout/stderr；从 _prepare 的健康检查调用回查，读完返回该调用方，后端实现暂缓。 |
| 3B.0. 技能上传 · 用途已讨论 | [Trial._upload_injected_skills](02-short-term-memory/functions/harbor/trial/trial.py/Trial._upload_injected_skills.md#upload-skills-mainline) | 先看 source 与目标目录的对应，再按需进入 upload_dir；返回 _prepare 后继续默认用户与 Agent 准备 |
| 3B. 文件与目录传输 · 待讨论 | [upload_file](02-short-term-memory/functions/harbor/environments/base.py/BaseEnvironment.upload_file.md) · [upload_dir](02-short-term-memory/functions/harbor/environments/base.py/BaseEnvironment.upload_dir.md) · [download_file](02-short-term-memory/functions/harbor/environments/base.py/BaseEnvironment.download_file.md) · [download_dir](02-short-term-memory/functions/harbor/environments/base.py/BaseEnvironment.download_dir.md)；四卡已建，按一组方向合同阅读 | 区分本地路径与环境路径，明确上传/下载方向；每卡保留真实消费场景，不把四个方法当作 _prepare 中连续执行的步骤。 |
| 3C. 停止与删除 · 待讨论 | <a id="environment-stop-contract"></a>[BaseEnvironment.stop](02-short-term-memory/functions/harbor/environments/base.py/BaseEnvironment.stop.md)；卡已建；[已读 Trial 收尾位置](../step-011-harbor-trial-lifecycle/02-short-term-memory/functions/harbor/trial/trial.py/Trial._finalize.md) · [接 Step 018 的后端 stop](../step-018-harbor-sandbox-backend/01-scope.md#backend-stop) | 看 delete 的含义与谁在何时调用 stop，读完返回 _stop_agent_environment 和 _finalize；资源是否释放留给实测，不是在 _prepare 中停止环境。 |
| 4. 实现与验证 · 实施待办 | 尚未进入具体 Agent Sandbox Environment；不预建实现卡 | 适配类缺口、冷创建、文件/命令/回收验证继续保留。可以待后续正常主线读清后回访，不能据接口阅读声称已接入。 |

**本轮按当前调用逐段展开。** run_healthcheck 的用途已讨论，重试细节按需回查。技能上传用途已讨论，当前回到 with_default_user，先认其临时设置默认用户的用途；_setup_agent 是 Step 014 的入口；本例 user_agent=None，相关 user-agent/bridge 分支暂略。_write_stream_handle 只认辅助记录，不另开机制专题。

**其他声明先知用途**：type、_validate_definition 和 capabilities/resource_capabilities 在实际适配时再核对具体要求，不把基类全部工具方法都加入本轮必读。

**首轮停止标准**：上述七个运行操作（start、exec、四个文件方法、stop）的输入输出和调用位置已能解释，再带着“环境满足这些接口”的阅读假设进入 Step 014。当前已从 3B.0 返回 _prepare，运行接口卡片虽已建立，尚未逐项完成阅读；实现和运行验证也未完成。

**读后接续**：回到 _prepare 的 _setup_agent，随后看 Step 014 的 Agent.setup/run。具体后端、预热与性能比较在实际接入或故障需要时回查。

<details>
<summary>源码版本、历史与验证边界</summary>

- Harbor 使用发布提交 fdba28fc411e47e8765420a1a063b4918fce3def（v0.25.0）。2026-11-13 本轮已再次核对本地 /home/fredkeira/projects/harbor，使用 git show v0.25.0 读取固定源码；main 领先发布标签 123 个提交，不混用。
- Dressage 源码仍为 3e3142fe8ea07e4504c3b20a936a4c201a3de44c，依赖和运行时门禁仍限定 Harbor 0.18。本文建立接口阅读路线，不表示已经完成升级；具体适配与验证见既有兼容性记录。
- 既有 Agent Sandbox 与 slime_api_data_collecting 的能力按原记录和当前实际分支核对；已有代码、接口声明与真实运行证据分别登记。
- [调整前 scope](references/history/2026-11-12-before-call-order-scope.md)完整保留。11-13 仅为实际进入的环境创建函数建卡，并调取调用方；其余未读函数仍只定位。

</details>
