# 01 · Dressage Step 011：看清一次 Harbor Trial 的准备、执行和结束

[主题入口](../../README.md) · [项目进度](../../../../README.md) · [整体规划](../../../../references/topics-and-step-scopes-after-step006.md) · [前一范围](../step-010-harbor-rollout-entry/01-scope.md) · [后一范围](../step-012-task-agent-verifier/01-scope.md)

> 状态：2026-11-12 按用户请求收束首轮阅读，见 [任务链路总结](05-task-flow.md)。Harbor v0.25.0 的 Job/Trial 生命周期与正常结果返回已整理；回调和具体后端内部仍按需回查，没有进行运行验证。

## 1. 阅读目标

**能说明 Harbor 怎样组织一次任务尝试，以及结果怎样交回 Dressage；为后续定位环境适配接口建立上下文。**

本步读到模块职责和数据交接即可，不以通读队列、回调或所有辅助函数为目标。

## 2. 指挥官、入口条件与边界

1. **指挥官与入口**：先看 [Job.run:1082](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L1082) 怎样组织 Trial，再进入 [Trial.run](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L601) 看一次尝试的编排。Step 010 的 Job 负责批量组织，Trial 负责一次具体尝试。
2. **进入前已有**：Step 010 已读 Dressage 创建 Job、挂接插件和调用 job.run 的意图。当前直接研究 Harbor 0.25 中一份有效 TrialConfig 的普通单步路径（install_only=False、无 user-agent bridge）。Dressage 源码仍锁定 0.18，跨版本运行兼容性尚未验证；该调用方背景不代表三方已经接通。
3. **停止位置**：能沿 _prepare → _run → _finalize 说明环境/Agent 准备、任务执行/评测与收尾；能接清 TrialResult 经队列与 Job 汇总为 JobResult，回到 _run_partition。只需识别插件在运行前登记、在生命周期位置被调用，不要求逐个回调函数读完。
4. **本轮暂缓**：具体 Agent/Verifier 实现、环境后端、队列重试、_safe 异常包装和完整回调链。仅当要修改接入或定位具体故障时回查；这些暂缓项不阻止本步主线收束。

## 3. 整体位置与本步阅读

<a id="whole-flow"></a>

### 3.1 本步在 Harbor 接入主线中的位置

下图沿一次训练批次的正常路径展开。Harbor 生命周期按 v0.25.0 核对，Dressage 提供调用方背景，跨版本接入仍待验证。只做 API 评估时，可以直接从 Harbor Job 进入。

```text
阶段　　              	调用树                                            	交接说明
Slime 发起 rollout　　	generate_rollout_harbor_sync                      	# 训练路线的 rollout hook
Dressage 组织批次     	├─ _run_harbor_rollout
　　　　              	│  ├─ _run_round → _run_partition                 	# 每个分区运行一个 Harbor Job
　　　　              	│  │  ├─ await plugin.on_job_start(job)           	# 运行前挂接路由与回调
Harbor 执行任务       	│  │  ├─ result = await job.run()                 	# 本步入口
　　　　              	│  │  │  ├─ _run_trials_with_queue                	# 交给 TrialQueue，等待各次尝试
　　　　              	│  │  │  │  └─ … → Trial.run                      	# 以下展开其中一次
　　　　              	│  │  │  │     ├─ _prepare
　　　　              	│  │  │  │     │  ├─ … → Environment.start        	# K8s 适配 → Agent Sandbox → Pod（待验证）
　　　　              	│  │  │  │     │  └─ … → Agent.setup
　　　　              	│  │  │  │     ├─ _run
　　　　              	│  │  │  │     │  ├─ _run_agent                   	# 执行期间，Agent 经 Gateway、Dressage Proxy 请求模型
　　　　              	│  │  │  │     │  ├─ _collect_artifacts
　　　　              	│  │  │  │     │  └─ _run_verifier                	# Agent 环境的停止时机取决于评测模式
　　　　              	│  │  │  │     └─ finally → _finalize             	# 清理环境，保存本次结果
　　　　              	│  │  │  │                  END ⇒ plugin._on_end  	# 一次 Trial 的结束事件
　　　　              	│  │  │  └─ return self._job_result               	# 由 Job 汇总 TrialResult，交回 _run_partition
Dressage 交回样本     	│  │  ├─ await plugin.on_job_end(result)          	# 此时插件收到整份 JobResult
　　　　              	│  │  └─ … → _bundle_samples(...)                 	# 将本次尝试的轨迹转换为样本
　　　　              	│  └─ return ordered, metrics                     	# 整批样本组和指标回到训练入口
　　　　              	└─ return RolloutFnTrainOutput(...)               	# Slime 接收这一批结果
```

<a id="reading-navigation"></a>

### 3.2 本步骨架与阅读顺序

**本步入口与已读来路：** [Job.run 本步函数卡](02-short-term-memory/functions/harbor/job.py/Job.run.md#job-mainline)；[Harbor Job.run:1082](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L1082)，确认它经 [_run_trials_with_queue:1229](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L1229) 提交并等待 Trial，最后汇总 JobResult；队列内部暂时只定位。随后接回 [Trial.run 已有函数卡](02-short-term-memory/functions/harbor/trial/trial.py/Trial.run.md#normal-lifecycle)。上游的 [_run_round](../step-010-harbor-rollout-entry/02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/_run_round.md#round-mainline) 和 [_run_partition](../step-010-harbor-rollout-entry/02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/_run_partition.md#partition-mainline) 属于 Step 010，在此只保留导航。

两棵树共用下表的阅读编号。[0.1] 是 Job 的队列入口，[5] 标出 Trial 的 END 回调，[6] 分别标出一次尝试与整份 Job 的返回。回调内部的 5A–5C 保存在下方折叠区。

<!-- scope-trees:start -->

**A · Job 怎样调度并等待 Trial**

```text
阅读位置　　          	调用树                                                   	交接说明

[0] Job 接手　　　　  	Job.run
　　　　　　          	├─ self._job_result = JobResult(...)

[0.1] 提交并等待　    	├─ trial_results = await self._run_trials_with_queue(...)
　　　　　　          	│  ├─ coros = self._trial_queue.submit_batch(...)        	# 每份待运行配置得到一个协程
　　　　　　          	│  ├─ async with asyncio.TaskGroup() as tg
　　　　　　          	│  │  └─ tasks = [tg.create_task(coro) for coro in coros]	# 每个协程创建一个 Task，见 B 树 ★
　　　　　　          	│  └─ return [t.result() for t in tasks]                 	# 离开 TaskGroup 时已等完，按提交顺序读取结果

[6] 汇总并交回　      	├─ combined_trial_results = … + trial_results            	# 合并已有结果与本批返回的 TrialResult
　　　　　　          	└─ return self._job_result                               	# _run_partition 接住整份 JobResult
```

★ 从 A 树的 `tg.create_task(coro)` 跟入其中一个 Task。队列沿 `_run_trial → _execute_trial_with_retries` 创建 Trial、挂接 hooks，再 `await trial.run()`。B 树展开其中一次正常尝试。[队列进入 Trial 的位置](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/queue.py#L194)

**B · 一次 Trial 怎样完成并返回**

```text
阅读位置　　          	调用树                                                   	交接说明

[1] 进入一次尝试      	Trial.run

[2] 准备环境与 Agent　	├─ await self._prepare()
　　　　　　          	│  ├─ await self._setup_agent_environment()              	# 在这里启动本次 Agent 环境
　　　　　　          	│  ├─ await self.agent_environment.run_healthcheck()
　　　　　　          	│  └─ … → await self._setup_agent()                      	# 在准备好的环境中调用 agent.setup(...)

[3] 执行与评测　      	├─ await self._run()                                     	# 普通单步路径进入 SingleStepTrial._run
　　　　　　          	│  ├─ await self._run_agent()
　　　　　　          	│  ├─ await self._upload_agent_logs()
　　　　　　          	│  ├─ await self._collect_artifacts(...)
　　　　　　          	│  ├─ await self._stop_agent_environment()               	# 仅 separate 模式，评测前停止 Agent 环境
　　　　　　          	│  ├─ await self._run_verifier()
　　　　　　          	│  └─ await self._stop_agent_environment()               	# 仅 shared 模式，评测后停止 Agent 环境

[4] 收尾　　　　      	├─ finally
　　　　　　          	│  ├─ await self._finalize()
　　　　　　          	│  │  ├─ … → await self._stop_agent_environment()
　　　　　　          	│  │  ├─ self.paths.result_path.write_text(...)          	# 先将本次 TrialResult 写入文件
[5] 通知插件　　      	│  │  └─ await self._emit(TrialEvent.END)                	# 触发运行前登记的回调，转交 plugin._on_end
　　　　　　          	│  └─ 嵌套 finally                                       	# 回到 Trial.run 继续清理
　　　　　　          	│     ├─ self._scrub_jobs_dir()
　　　　　　          	│     └─ self._close_logger_handler()

[6] 交回一次结果      	└─ return self.result                                    	# TrialResult 经队列交回 A 树中对应的 Task
```

**从 B 的 [6] 回到 A 的 [6]。** 单次 `TrialResult` 经队列交回对应 Task。Job 收齐结果，返回整份 `JobResult`，Dressage 的 `_run_partition` 接住后才调用 `plugin.on_job_end(result)`。[Dressage 接回结果的位置](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/rollout.py#L760)

<!-- scope-trees:end -->

<a id="reading-sequence"></a>

| 阅读顺序与入口 | 从哪里进入 | 读到哪里停、返回哪里 |
| --- | --- | --- |
| 0. Job.run · 已看主干 | [本步 Job.run 函数卡](02-short-term-memory/functions/harbor/job.py/Job.run.md#job-mainline) · [源码 :1082](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L1082) | 建立 JobResult → 等待 _run_trials_with_queue → 汇总返回；不展开 UI、恢复和全部指标；第二段的下钻入口是 0.1。 |
| 0.1. _run_trials_with_queue · 已看主干 | [本步函数卡](02-short-term-memory/functions/harbor/job.py/Job._run_trials_with_queue.md#queue-mainline) · [源码 :1229](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L1229) | 重点看 1309–1314 行：提交配置 → TaskGroup 等待 → 返回结果列表；读完回接 Job.run:1165。随后沿队列定位到 Trial.run，先不逐个展开队列包装。 |
| 1. Trial.run · 已看正常主干（v0.25.0） | [本步函数卡](02-short-term-memory/functions/harbor/trial/trial.py/Trial.run.md#normal-lifecycle) | 接清 _prepare → _run → finally 中 _finalize；本轮按正常生命周期阅读。 |
| 2. Trial._prepare · 已看主干 | [本步函数卡](02-short-term-memory/functions/harbor/trial/trial.py/Trial._prepare.md#prepare-mainline) · [Trial._prepare:641](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L641) | 识别 Environment 和 Agent 的准备归属，返回 Trial.run。 |
| 3. SingleStepTrial._run · 已看主干 | [本步函数卡](02-short-term-memory/functions/harbor/trial/single_step.py/SingleStepTrial._run.md#single-step-run-mainline) · [SingleStepTrial._run:37](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/single_step.py#L37) | 定位 _run_agent → 产物收集 → _run_verifier；认清环境停止与评测模式有关，再返回 Trial.run。 |
| 4. Trial._finalize · 已看主干 | [本步函数卡](02-short-term-memory/functions/harbor/trial/trial.py/Trial._finalize.md#finalize-mainline) · [Trial._finalize:660](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L660) | 找到环境收尾、结果记录与 END；回到 run 的嵌套 finally 完成目录和日志清理，再返回 TrialResult。 |
| <a id="end-hook-registration"></a>5. 回调职责 · 只认交接 | 已读 _finalize 的 END 调用；具体来源见下方按需回查 | 知道运行前登记函数、运行到事件位置调用函数；result 是传入数据。与整个 Job 返回后的 on_job_end 分开，不要求逐函数展开。 |
| <a id="current-reading"></a>6. 接清正常返回 · 收束回看 | [Job.run 的汇总返回](02-short-term-memory/functions/harbor/job.py/Job.run.md#job-mainline) → [_run_partition 第 3 段](../step-010-harbor-rollout-entry/02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/_run_partition.md#run-job) | TrialResult 经队列 Task 交回 Job，Job 汇总为 JobResult；_run_partition 接住后才调用 on_job_end(result)。与第 5 项的单次 Trial 回调分开；结果归组沿用 Step 010。 |

**本步收束检查**：准备/执行/收尾各由谁组织；环境在哪些阶段被使用；单次 TrialResult 与整份 JobResult 分别回到哪里。能接清这三项即可收束首轮阅读，未展开的细节继续留白。

<details>
<summary>第 5 项：仅在需要修改或排查回调时展开（原 5A–5C）</summary>

下面保留此前已定位的源码，不作为当前必须依次完成的阅读清单，也不预建函数卡。

| 按需入口 | 从哪里进入 | 回查范围 |
| --- | --- | --- |
| 5A. 登记回调 | [on_job_start 登记段:407–414](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/plugin.py#L407)；从 [Step 010 的调用现场](../step-010-harbor-rollout-entry/02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/_run_partition.md#run-job)回查 | 只追包装后的 _on_end 如何存入队列的 END 列表；明确此时保存函数而非调用。停在登记完成，接 5B；不通读插件配置与路由准备。 |
| 5B. 挂到具体 Trial | [TrialQueue._setup_hooks:112](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/queue.py#L112)，来自队列 [201–203 行](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/queue.py#L201) | 看 122–124 行怎样把队列回调挂到刚创建的 Trial；确认发生在 trial.run 前，接 5C。并发控制钩子只定位。 |
| 5C. 触发并调用 | 从 _finalize 的 END 调用进入 [Trial._emit:590](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L590) | 事件类型选回调列表，当前 result 装入事件；跟到 wrapper 调用 [_on_end:742](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/plugin.py#L742) 即停。接收方内部不展开；沿原路返回后接第 6 项。 |

**第 5 项的最小回查**：登记经过 [Job.on_trial_ended / add_hook](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L230)、[TrialQueue.add_hook:50](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/queue.py#L50)，挂接落在 [Trial.add_hook:552](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L552)；只需确认“转交、append 到事件列表”。[_safe:604–637](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/plugin.py#L604) 只看“返回 wrapper”和“wrapper 内 await callback(event)”，异常处理暂缓。

</details>

本轮进入 Trial.run 前，最后一个计划单独阅读的函数是 **0.1 _run_trials_with_queue**。中间的队列包装只定位：见 [TrialQueue:194–260](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/queue.py#L194)。这是一项阅读边界，不表示实际代码没有中间调用；以后若并发或重试成为具体问题，再回查。

最小边界：Agent 执行结果、Verifier 分数和 Trial 成败不是同一个概念；取消事件与最终 END 也不能互相替代。上图为正常路径教学裁剪，省略检查、日志和异常恢复；环境可能在 _run 中先停止，不把 _finalize 当作唯一停止位置。

**读后接续**：先进入 [Step 012：任务、Agent 与评测的替换位置](../step-012-task-agent-verifier/01-scope.md)，用一个例子看清题目/环境要求、Agent 选择与评分规则的边界；再到 [Step 013](../step-013-harbor-kubernetes-environment/01-scope.md)对照环境接口和现有 Agent Sandbox 适配器。不重复通读本步已知的安装/执行流程。正式开始 Step 012 时先按 Harbor v0.25.0 校准其旧版 scope；本次只收束 Step 011。

<details>
<summary>源码版本与准备状态</summary>

- Dressage 固定提交：3e3142fe8ea07e4504c3b20a936a4c201a3de44c；本轮通过本地源码定位入口、调用与返回边界。
- Harbor 当前阅读版本：v0.25.0 / fdba28fc411e47e8765420a1a063b4918fce3def。通过本地 /home/fredkeira/projects/harbor 的 git show 读取发布标签，未切换本地 main；main 不等于此发布版。
- [切换前的 0.18 scope 与记录](references/history/2026-11-11-harbor-018-before-025/01-scope.md)保留历史；03 继承快照不改写。Step 012–017 现有 scope 仍有旧版证据，实际进入时按目标版本核对，不预先宣称已全部迁移。
- 现有项目参考 /home/fredkeira/projects/slime_api_data_collecting，登记提交 151db30d1f4533773948695f4033ebe4353521d8；接口匹配以实际分支行为为准。
- [适配研究与版本差异](../../../../references/agent-sandbox-harbor-integration-research.md)保留来源。相关外部文档示例不自动证明当前版本可导入或可运行。
- _run_round、_run_partition 卡片已归回 Step 010；本步已有 Job、队列与 Trial 生命周期的函数记录。第 5 项仅保留按需源码导航，单独函数卡随实际需要再建。未执行 Harbor、模型、Kubernetes 或训练实验，不将卡片建立视为掌握或验证完成。

</details>
