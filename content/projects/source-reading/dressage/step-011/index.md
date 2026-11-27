---
title: "011 · 看清一次 Harbor Trial 的准备、执行和结束"
weight: 12
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

**能说明 Harbor 怎样组织一次任务尝试，以及结果怎样交回 Dressage；为后续定位环境适配接口建立上下文。**

本步读到模块职责和数据交接即可，不以通读队列、回调或所有辅助函数为目标。

### 2. 指挥官、入口条件与边界

1. **指挥官与入口**：先看 [Job.run:1082](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L1082) 怎样组织 Trial，再进入 [Trial.run](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L601) 看一次尝试的编排。Step 010 的 Job 负责批量组织，Trial 负责一次具体尝试。
2. **进入前已有**：Step 010 已读 Dressage 创建 Job、挂接插件和调用 job.run 的意图。当前直接研究 Harbor 0.25 中一份有效 TrialConfig 的普通单步路径（install_only=False、无 user-agent bridge）。Dressage 源码仍锁定 0.18，跨版本运行兼容性尚未验证；该调用方背景不代表三方已经接通。
3. **停止位置**：能沿 _prepare → _run → _finalize 说明环境/Agent 准备、任务执行/评测与收尾；能接清 TrialResult 经队列与 Job 汇总为 JobResult，回到 _run_partition。只需识别插件在运行前登记、在生命周期位置被调用，不要求逐个回调函数读完。
4. **本轮暂缓**：具体 Agent/Verifier 实现、环境后端、队列重试、_safe 异常包装和完整回调链。仅当要修改接入或定位具体故障时回查；这些暂缓项不阻止本步主线收束。

### 3. 整体位置与本步阅读

#### 3.1 本步在 Harbor 接入主线中的位置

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

#### 3.2 本步骨架与阅读顺序

**本步入口与已读来路：** [Job.run 本步函数卡](#card-job-run)；[Harbor Job.run:1082](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L1082)，确认它经 [_run_trials_with_queue:1229](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L1229) 提交并等待 Trial，最后汇总 JobResult；队列内部暂时只定位。随后接回 [Trial.run 已有函数卡](#card-trial-run)。上游的 [_run_round](/projects/source-reading/dressage/step-010/#card-_run_round) 和 [_run_partition](/projects/source-reading/dressage/step-010/#card-_run_partition) 属于 Step 010，在此只保留导航。

两棵树共用下表的阅读编号。[0.1] 是 Job 的队列入口，[5] 标出 Trial 的 END 回调，[6] 分别标出一次尝试与整份 Job 的返回。回调内部的 5A–5C 保存在下方折叠区。

{{< reading-scope-handoffs "dressage/topics/02-harbor-integration/steps/step-011-harbor-trial-lifecycle" >}}

| 阅读顺序与入口 | 从哪里进入 | 读到哪里停、返回哪里 |
| --- | --- | --- |
| 0. Job.run · 已看主干 | [本步 Job.run 函数卡](#card-job-run) · [源码 :1082](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L1082) | 建立 JobResult → 等待 _run_trials_with_queue → 汇总返回；不展开 UI、恢复和全部指标；第二段的下钻入口是 0.1。 |
| 0.1. _run_trials_with_queue · 已看主干 | [本步函数卡](#card-job-_run_trials_with_queue) · [源码 :1229](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L1229) | 重点看 1309–1314 行：提交配置 → TaskGroup 等待 → 返回结果列表；读完回接 Job.run:1165。随后沿队列定位到 Trial.run，先不逐个展开队列包装。 |
| 1. Trial.run · 已看正常主干（v0.25.0） | [本步函数卡](#card-trial-run) | 接清 _prepare → _run → finally 中 _finalize；本轮按正常生命周期阅读。 |
| 2. Trial._prepare · 已看主干 | [本步函数卡](#card-trial-_prepare) · [Trial._prepare:641](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L641) | 识别 Environment 和 Agent 的准备归属，返回 Trial.run。 |
| 3. SingleStepTrial._run · 已看主干 | [本步函数卡](#card-singlesteptrial-_run) · [SingleStepTrial._run:37](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/single_step.py#L37) | 定位 _run_agent → 产物收集 → _run_verifier；认清环境停止与评测模式有关，再返回 Trial.run。 |
| 4. Trial._finalize · 已看主干 | [本步函数卡](#card-trial-_finalize) · [Trial._finalize:660](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L660) | 找到环境收尾、结果记录与 END；回到 run 的嵌套 finally 完成目录和日志清理，再返回 TrialResult。 |
| 5. 回调职责 · 只认交接 | 已读 _finalize 的 END 调用；具体来源见下方按需回查 | 知道运行前登记函数、运行到事件位置调用函数；result 是传入数据。与整个 Job 返回后的 on_job_end 分开，不要求逐函数展开。 |
| 6. 接清正常返回 · 收束回看 | [Job.run 的汇总返回](#card-job-run) → [_run_partition 第 3 段](/projects/source-reading/dressage/step-010/#card-_run_partition) | TrialResult 经队列 Task 交回 Job，Job 汇总为 JobResult；_run_partition 接住后才调用 on_job_end(result)。与第 5 项的单次 Trial 回调分开；结果归组沿用 Step 010。 |

**本步收束检查**：准备/执行/收尾各由谁组织；环境在哪些阶段被使用；单次 TrialResult 与整份 JobResult 分别回到哪里。能接清这三项即可收束首轮阅读，未展开的细节继续留白。

<details>
<summary>第 5 项：仅在需要修改或排查回调时展开（原 5A–5C）</summary>

下面保留此前已定位的源码，不作为当前必须依次完成的阅读清单，也不预建函数卡。

| 按需入口 | 从哪里进入 | 回查范围 |
| --- | --- | --- |
| 5A. 登记回调 | [on_job_start 登记段:407–414](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/plugin.py#L407)；从 [Step 010 的调用现场](/projects/source-reading/dressage/step-010/#card-_run_partition)回查 | 只追包装后的 _on_end 如何存入队列的 END 列表；明确此时保存函数而非调用。停在登记完成，接 5B；不通读插件配置与路由准备。 |
| 5B. 挂到具体 Trial | [TrialQueue._setup_hooks:112](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/queue.py#L112)，来自队列 [201–203 行](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/queue.py#L201) | 看 122–124 行怎样把队列回调挂到刚创建的 Trial；确认发生在 trial.run 前，接 5C。并发控制钩子只定位。 |
| 5C. 触发并调用 | 从 _finalize 的 END 调用进入 [Trial._emit:590](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L590) | 事件类型选回调列表，当前 result 装入事件；跟到 wrapper 调用 [_on_end:742](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/plugin.py#L742) 即停。接收方内部不展开；沿原路返回后接第 6 项。 |

**第 5 项的最小回查**：登记经过 [Job.on_trial_ended / add_hook](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L230)、[TrialQueue.add_hook:50](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/queue.py#L50)，挂接落在 [Trial.add_hook:552](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L552)；只需确认“转交、append 到事件列表”。[_safe:604–637](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/plugin.py#L604) 只看“返回 wrapper”和“wrapper 内 await callback(event)”，异常处理暂缓。

</details>

本轮进入 Trial.run 前，最后一个计划单独阅读的函数是 **0.1 _run_trials_with_queue**。中间的队列包装只定位：见 [TrialQueue:194–260](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/queue.py#L194)。这是一项阅读边界，不表示实际代码没有中间调用；以后若并发或重试成为具体问题，再回查。

最小边界：Agent 执行结果、Verifier 分数和 Trial 成败不是同一个概念；取消事件与最终 END 也不能互相替代。上图为正常路径教学裁剪，省略检查、日志和异常恢复；环境可能在 _run 中先停止，不把 _finalize 当作唯一停止位置。

**读后接续**：先进入 [Step 012：任务、Agent 与评测的替换位置](/projects/source-reading/dressage/step-012/)，用一个例子看清题目/环境要求、Agent 选择与评分规则的边界；再到 [Step 013](/projects/source-reading/dressage/step-013/)对照环境接口和现有 Agent Sandbox 适配器。不重复通读本步已知的安装/执行流程。正式开始 Step 012 时先按 Harbor v0.25.0 校准其旧版 scope；本次只收束 Step 011。

{{< step-reading-panes stage="result = await job.run()" scopeColumns="true" tables="0" scopeHandoffs="dressage/topics/02-harbor-integration/steps/step-011-harbor-trial-lifecycle" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-job-run"><code>Job.run</code></summary>

[`harbor/job.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L1082)

**使用场合**　Job 已经创建，任务和 Trial 计划已准备，现在需要执行待运行的尝试，并取得整份 Job 的结果。

**具体内容**　建立 JobResult，等待队列执行 Trial，再汇总各次尝试的结果、奖励相关统计和结束状态，返回 JobResult。

**本场景的输入与输出**

**从调用方带进来的上下文**

**带着一个问题进入：已经准备好一份 Job，它怎样把待运行的 Trial 执行完，再交回一份结果？**

- **输入**：通过 self 使用已经保存的配置与 Trial 计划；`run()` 没有额外业务实参。`self._remaining_trial_configs` 表示尚待运行的尝试，`self._existing_trial_results` 保存已有结果；首次运行通常没有已有结果。
- **输出**：正常返回 `JobResult`，其中有 `trial_results`、`stats` 和时间等状态。调用方以 `result` 接住，再调用 `plugin.on_job_end(result)`；后续才继续结果匹配和 Sample 转换。
- **副作用**：写配置、运行状态和结果文件，组织 Trial 执行。返回了结果不意味着所有题都答对。

下面按真实源码顺序分三段。代码为教学裁剪，省略 UI、配置落盘细节、遥测、异常和具体指标算法；`...` 表示省略，不能独立运行。

**1. 建立整份 Job 的结果记录（1085–1109 行）**

```python
# 准备汇总容器，记录 Job 身份、时间、尝试总数和初始统计。
self._job_result = JobResult(
    id=self._id,
    started_at=started_at,
    updated_at=started_at,
    n_total_trials=len(self._trial_configs),
    stats=JobStats.from_trial_results(...),
)
# 中间还有配置与运行状态写入，此处省略。
self._write_job_result(exclude_trial_results=True)
```

此时建立的是结果记录，还没有通过本函数下面的队列调用执行剩余 Trial。已有结果会参与初始统计；本轮不展开恢复运行。

**2. 交给队列运行，等待各个 Trial 的结果（1114–1163 行）**

```python
# 进度展示准备省略；quiet 与非 quiet 两条分支都调用这个方法。
trial_results = await self._run_trials_with_queue(...)
```

这一步是本函数的核心交接：下游使用待运行的 Trial 配置提交工作，等待完成后返回 `list[TrialResult]`。这里拿到的是尝试结果列表，还不是最终的 JobResult。

| 按需查看真实子函数 | 具体看什么 | 返回本函数的位置 |
| --- | --- | --- |
| _run_trials_with_queue 函数卡 | 找到 submit_batch、等待任务和结果列表；事件 UI 暂不展开 | `trial_results` 接住列表，继续 1165 行合并结果 |

本次已展开 _run_trials_with_queue，更深的队列包装仍只定位。读清队列交接后，再沿 scope 进入 Trial.run，不能把它画成 Job.run 的直接调用。

**3. 汇总结果，返回调用方（1165–1216 行）**

```python
# 合并已有结果和本次取得的结果；首次运行通常只有后者。
combined_trial_results = self._existing_trial_results + trial_results

# 中间按 Agent、模型与数据集组织奖励，并计算统计和指标；算法暂略。
final_stats = JobStats.from_trial_results(...)
# 此处还会补入各项 metrics 与 pass_at_k，省略具体循环。

# 把明细与统计装回整份 Job 的结果。
self._job_result.stats = final_stats
self._job_result.trial_results = combined_trial_results
finished_at = datetime.now()
self._job_result.finished_at = finished_at
self._refresh_job_progress(updated_at=finished_at)
self._write_job_result(exclude_trial_results=True)

# 遥测省略；离开函数时还会通过 finally 关闭日志处理器。
return self._job_result
```

`exclude_trial_results=True` 作用于这里写出的结果文件，不表示返回对象没有明细：上面已经把 `combined_trial_results` 赋给返回对象的 `trial_results`。

读到这里返回 _run_partition：先完成 `plugin.on_job_end(result)`，再进入已有的结果整理。**Job.run 本身不负责把结果变成 Slime Sample。**

</details>

<details>
<summary id="card-job-_run_trials_with_queue"><code>Job._run_trials_with_queue</code></summary>

[`harbor/job.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L1229)

**使用场合**　Job.run 已建立整份 Job 的结果记录，现在需要执行剩余的 Trial，并等待它们的结果。

**具体内容**　注册进度回调，取得每次尝试的执行协程，用 TaskGroup 安排运行并等待，最后按提交顺序返回结果列表。

**本场景的输入与输出**

**调用前已有什么，返回后交出什么？**

- **工作**：`self._remaining_trial_configs` 是待运行的 TrialConfig 列表；`self._trial_queue` 是组织执行的 TrialQueue 对象。二者在 Job 创建时已准备好，两处 self 都是当前 Job。
- **显示**：三个实参依次是总体进度对象、其中的进度条目编号、各个运行中 Trial 的进度对象。第二个在函数内叫 loading_progress_task，并非 asyncio.Task；quiet 分支不传第三个参数。
- **结果**：返回 `list[TrialResult]`，由 Job.run 的 trial_results 接住；填写整份 JobResult 和计算统计是返回后的工作。

**先看骨架，再按同一编号往下读**

本轮保留正常执行路径，前面的显示回调只知道职责即可。图中 [2] 的子分支，是 Task 开始运行后发生的工作。

```text
_run_trials_with_queue
│
├─ [1] 取得待执行的协程 coros
│    └─ submit_batch → submit
│         └─ 返回 _run_trial(...) 的协程
│
├─ [2] 创建 Task，并由 TaskGroup 等待完成
│    └─ 每个 Task 运行 _run_trial
│         ├─ 等待并发额度
│         └─ _execute_trial_with_retries
│              ├─ Trial.create：创建一次尝试
│              ├─ _setup_hooks：挂接回调
│              └─ Trial.run：执行并返回 TrialResult
│
└─ [3] 读取各个 Task 的结果，交回 Job.run
```

**[1] 取得协程，[2] 才安排执行它的函数体。** 所以 _run_trial 在图中有两个位置；Trial 的创建和运行都属于 [2]，发生在 [3] 返回之前。

**[1] 提交配置，取得协程（job.py:1309）**

```python
coros = self._trial_queue.submit_batch(self._remaining_trial_configs)
```

**TrialQueue 的名称怎么理解？** 它是 Harbor 自定义的执行组织对象，不是 asyncio.Queue 那种通过 put/get 存取任务的容器。这里 submit_batch 根据配置返回协程，由外面的 TaskGroup 安排运行；内部用 Semaphore 控制并发，并处理 Trial 创建、回调挂接与重试。可以先把它理解为“Trial 的执行管理器”。

**每份待运行的 TrialConfig 对应一个协程。** 这些协程组成 coros 列表，等待 [2] 安排运行；此时还没有在协程内部创建或运行 Trial。

**[1] submit_batch / submit 怎样得到 coros？**

queue.py:244–260，按调用顺序节选；只省略类型和文档。这里 self 是 TrialQueue。

```python
def submit_batch(self, configs):
    self._validate_agent_concurrency(configs)
    return [self.submit(config) for config in configs]

def submit(self, trial_config):
    self._validate_agent_concurrency([trial_config])
    return self._run_trial(trial_config)
```

_run_trial 是 async 方法，调用它先得到协程对象。每份配置对应一个协程，列表返回本函数的 coros；**读完回到 [2]，还没有进入 Trial.run。**

**[2] 运行协程，等待各次尝试完成（job.py:1311–1312）**

```python
async with asyncio.TaskGroup() as tg:
    tasks = [tg.create_task(coro) for coro in coros]
```

**每个协程创建一个 Task 来运行；TaskGroup 等它们都完成，才正常退出这个 async with。** 各个 Task 可以先后结束，并不要求同时结束。例如 A 先完成、B 仍在运行，就继续等 B；正常退出后才能进入 [3]。

Task 运行队列代码，内部才创建 Trial 并调用 Trial.run；实际同时运行多少个 Trial，仍受队列并发额度限制。

**当前要找的 Trial.run 就在这一阶段内部。** 若只看本函数，可以继续 [3]；若想看一次尝试如何执行，从本阶段进入下方代码，再打开 Trial.run 卡。

**[2] Task 内部怎样创建并运行 Trial？**

queue.py:239–242 和 194–206，按调用顺序节选。只展示正常路径的返回，失败重试分支暂略；下面是两个独立方法，不是父函数中紧接着执行的语句。

```python
async def _run_trial(self, trial_config):
    async with self._semaphore:
        return await self._execute_trial_with_retries(trial_config)

async def _execute_trial_with_retries(self, trial_config):
    from harbor.trial.trial import Trial

    for attempt in range(self._retry_config.max_retries + 1):
        trial = await Trial.create(trial_config)
        self._setup_hooks(trial)
        result = await trial.run()

        if result.exception_info is None:
            return result
        # 后续失败判断、重试与最终抛错未展示。
```

在 `result = await trial.run()` 处进入 Trial.run 函数卡。返回的 TrialResult 沿 _execute_trial_with_retries → _run_trial 交回对应 Task；所有 Task 正常完成后，回到本函数 [3]。

**[3] 读取结果列表，返回 Job.run（job.py:1314）**

```python
return [t.result() for t in tasks]
```

**对每个已完成的 Task 调用 t.result()，取得它返回的 TrialResult，再组成结果列表。** 等待已经在 [2] 完成，这里只取值。列表按 tasks 的顺序排列：A、B 两个尝试即使 B 先完成，也按 A、B 的提交顺序交回。

本函数结束，返回 Job.run 的队列调用处，再执行 1165 行的结果合并。这时才回到整份 Job 的汇总；本函数不负责填写 JobResult 或转换 Sample。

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
    await self.agent_environment.run_healthcheck()  # 检查环境状态。
    await self._upload_injected_skills()           # 配置了注入 skills 才上传文件。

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
| [_setup_agent_environment:1845](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1845) | 进入环境启动流程；返回 _prepare:647，继续健康检查与 skills 上传 |
| [_setup_agent:1880](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1880) | 委派选定 Agent 的 setup；返回 _prepare 的用户上下文，接着执行 finally 和信息记录 |

准备内部暂缓下钻。返回父函数后，执行细分见 SingleStepTrial._run；该阶段前序主干，下一处候选是 [Trial._finalize:660](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L660)。这些执行与收尾操作不属于 _prepare 函数体。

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
| [_run_agent:74](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/single_step.py#L74) | 题目怎样交给 Agent 执行；返回第 41 行，继续日志与产物 |
| [_run_verifier:88](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/single_step.py#L88) | 怎样选择评测环境并写回结果；返回第 53 行，继续环境停止分支 |

本轮只读本函数的组织顺序；上述子函数暂不建卡。正常返回后接回 Trial.run 的 finally，完成后续收尾和最终结果返回。

</details>

<details>
<summary id="card-trial-_finalize"><code>Trial._finalize</code></summary>

[`harbor/trial/trial.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L660)

**使用场合**　Trial.run 进入 finally，调用本函数为这次尝试收尾；本轮从 _run 执行与评测正常结束的位置接入。

**具体内容**　关闭 bridge、处理 Agent 环境停止，补结束时间、将当前结果写入文件，再执行 END 事件回调。

**本场景的输入与输出**

**从 _run 回到收尾时，已经有什么？**

self.result 已保存这次执行与评测的信息，产物已在前面的执行阶段收集；Agent 环境也可能已经处理过停止。本函数继续使用同一个 Trial 对象和结果记录。

这里不重新执行任务、计算奖励或创建新的结果对象。它更新结束时间并写文件，正常返回 None；**返回 TrialResult 的仍是外层 Trial.run。**

**收尾主干：解释直接跟着代码读**

以下保留完整函数执行语句，只添加注释：

```python
async def _finalize(self) -> None:
    try:
        await self._close_bridge()  # 关闭可选 bridge；本轮没有 bridge，直接跳过。
    finally:
        # 检查已停止标记；未标记时调用环境 stop，已有标记就跳过。
        await self._stop_agent_environment()

    self.result.finished_at = self._now()  # 给现有结果补上结束时间。
    self.paths.result_path.write_text(
        self.result.model_dump_json(indent=4)
    )  # 将本次 TrialResult 写成 JSON 文件。

    # 带上当前 Trial 的配置与结果，依次等待已登记的 END 回调执行。
    await self._emit(TrialEvent.END)
    # 正常返回 None，交回 Trial.run 的 finally。
```

前面 _run 已经调用过环境停止，这里通过标记避免重复操作；如果此前没有走到停止位置，收尾阶段仍会尝试停止。**END 表示尝试结束，不表示答对题或获得正奖励。**

_emit(END) 把当前 Trial 的配置和结果交给已登记的 END 回调，并依次等待回调返回。注册与跨库交接另见 scope 第 5 项的函数入口。

**返回后：还有哪些工作属于 Trial.run？**

下面是父函数在 finally 内部及其后续的真实代码片段（623–631 行）：

```python
try:
    await self._finalize()         # 当前函数正常完成后，从这里继续。
finally:
    try:
        self._scrub_jobs_dir()     # 对落盘文本中的敏感值脱敏。
    finally:
        self._close_logger_handler()  # 关闭日志处理器。

return self.result                # 正常路径下，外层才返回 TrialResult。
```

| 需要回查的入口 | 先知道什么、回来哪里 |
| --- | --- |
| [_stop_agent_environment:2039](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L2039) | 检查标记、委派环境 stop；回到 _finalize 补结束时间 |
| [_emit:590](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L590) | 构造 TrialHookEvent 并 await 对应回调；返回后本函数结束 |

本卡先停在 _finalize 的收尾与返回；跨函数注册和调用关系沿 scope 第 5 项逐函数展开。

</details>

<details>
<summary id="card-_run_partition"><code>_run_partition</code></summary>

[`dressage/integrations/harbor/rollout.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/rollout.py#L675)

**使用场合**　需要为当前分区中的工作创建并运行 Harbor Job，再将结果归回原工作组。

**具体内容**　为分区创建临时 Harbor Job，建立 Trial 与模板的对应关系并挂接 Dressage 插件；运行 Job 后取出最终结果与轨迹 bundle，转换 Sample，按原组返回。

**本场景的输入与输出**

| 交接 | 当前函数关心的内容 |
| --- | --- |
| 输入 | `partition`：这次需要执行的工作组；以及已有的 Job 配置和运行条件。 |
| 最终输出 | `list[_GroupOutcome]`：按本区原顺序，每个工作组对应一份结果，包含 Sample 或失败信息。 |

**用已有配置把这份工作组织成 Harbor Job，运行后将结果整理回各个工作组。** `job` 是第 1 段产生的执行对象，`result` 是 Job 运行后的中间结果；它们都不是本函数最终返回的组结果列表。

**本函数内部：每段产生什么，交给下一段什么**

```python
_run_partition
  # [1] 创建执行对象；job 是本段产物。
  source_job_config + partition → job_config → job

  # [2] 建立结果归属关系，并准备插件。
  job + partition → templates、bindings
  bindings + runtime + artifact_store → plugin

  # [3] 接入插件、运行 Job，取得中间结果。
  await plugin.on_job_start(job)
  result = await job.run()
  await plugin.on_job_end(result)

  # [4] 将执行结果和轨迹整理回原工作组。
  result + 插件保存的轨迹 → 各组 outcome
  # 写入 manifest；交回组结果前，finally 中关闭插件。
```

| 阶段 | 源码位置 | 本段产物及去向 |
| --- | --- | --- |
| 1. 创建 Job | 687–704 | `job` → 下一段绑定 Trial 与模板 |
| 2. 准备插件 | 705–730 | `templates`、`bindings`、`plugin` → 执行与结果归组 |
| 3. 运行 Job | 759–762 | `result`（JobResult）→ 下一段查最终 Trial 结果 |
| 4. 整理结果与收尾 | 764–900 | 各组 `_GroupOutcome` → 本函数最终返回 |

**1. 创建 Job**

**这里有两个配置对象和一个执行对象。** `source_job_config` 与 `job_config` 都保存“怎样运行”的安排；`job` 是根据安排创建、负责组织运行的 Harbor 对象。不是同一个对象先后换了三个名字。

先用同一份静态例子区分三者：假设原配置定义了 A、B、C 三个任务，使用 Claude；本次取得的 partition 只含 A、C 两项工作，每项有两份尝试模板。这里只展示区别，不是完整配置或真实运行输出。

| 变量 | 在当前 Harbor 路径中是什么 | 同一个例子中，它表示什么 |
| --- | --- | --- |
| `source_job_config` | 数据源已经保存的原始 `JobConfig` 对象；本行只是取出引用 | 原来定义的 A、B、C、Claude、环境等整套执行配置 |
| `job_config` | `_temporary_job_config` 生成的另一份 `JobConfig` 对象 | 这次只运行 A、C，使用对应的 Claude 配置，每项尝试 2 次；并发数等也按本次分区设置 |
| `job` | `_CREATE_JOB` 创建的 `Harbor Job` 执行对象 | 按上面这份本次配置，准备组织 A、C 的尝试；随后可以调用 `job.run()` |

因此前两者的区别是**配置适用的范围和具体值**；第三者与前两者的区别是**对象的职责**。配置对象保存安排，Job 对象负责按安排组织执行。原来的 `source_job_config` 不会被这里原地改写。

**原始配置从哪里来？** 数据源初始化时已通过 `_load_job_config(...)` 保存到 `data_source.job_config`，见 HarborDataSource.__init__ 的配置加载处。当前训练分支取它，评估分支则取 `data_source.eval_job_config`。

下面是源码 687–704 行的连续代码，保留训练/评估分支和检查；注释对应上表三种角色。

```python
# 1. 取一个引用：source_job_config 指向数据源已经保存的配置对象。
source_job_config = (
    getattr(data_source, "eval_job_config", None)
    if evaluation
    else getattr(data_source, "job_config", None)
)
if source_job_config is None:
    raise HarborRolloutError("Harbor data source has no job configuration")
# 2. 创建新配置对象：以原配置为基础，改成当前 partition 的运行安排。
run_id = str(getattr(data_source, "run_id", "harbor"))
job_config = _temporary_job_config(
    source_job_config=source_job_config,
    partition=partition,
    config=config,
    run_id=run_id,
    rollout_id=rollout_id,
    retry_round=retry_round,
)
_validate_temporary_job_task_sources(job_config)
# 3. 创建执行对象：job 是 Harbor Job，后面调用 job.run() 才开始执行。
job = await _CREATE_JOB(job_config)
```

当前实际链条是：**引用已有配置 → 创建本分区的新配置 → 按新配置创建 Job**。默认 `_CREATE_JOB` 经 `_default_create_job` 调用 Harbor 的 `Job.create(job_config)`；“本次配置”不表示 Agent 必须在本机运行。

**本段结束时只有 Job 创建完成，还没有调用 `job.run()`。** 下一段拿着这个 `job` 和原来的 `partition`，建立 Trial 与模板的对应关系并准备插件；`job` 也不是整个 `_run_partition` 函数最终返回的组结果列表。

**2. 准备插件**

**进入本段时已有 `job` 和 `partition`。现在需要解决：将来每个 Trial 的结果属于哪个原始模板，以及由谁配合 Harbor 保存这些结果。**

源码 705–730 行的节选，保留 Trial 绑定与插件参数，省略产物存储的详细配置；完整原函数在文末。

当前已从 _assign_partition_trials 函数卡 回到 `templates, bindings = ...`。本轮继续下面第 2 项：读取 `reward_key`，创建 `HarborArtifactStore(...)` 存储对象。

```python
# 1. 给 Job 中的 Trial 建立模板对应表与任务身份绑定。
templates, bindings = _assign_partition_trials(
    job,
    partition,
    rollout_id=rollout_id,
    retry_round=retry_round,
    expected_weight_version=expected_weight_version,
)

# 2. 创建产物存储对象：供插件保存每次尝试的轨迹 bundle、身份与相关信息。
# 这里只创建管理对象；实际产物在后续运行和收尾时保存。
reward_key = str(config.training.reward_key)
artifact_store = HarborArtifactStore(...)

# 3. 将身份绑定、Gateway runtime 和产物存储交给插件。
plugin = _PLUGIN_FACTORY(
    config=config,
    gateway_runtime=runtime,
    artifact_store=artifact_store,
    trial_bindings=bindings,
    defer_final_selection=True,
)
```

| 本段得到的对象 | 记住它的用途 |
| --- | --- |
| `templates` | 按 `trial_name` 找到原来的 Sample 模板，留给本函数第 4 段转换结果。 |
| `bindings` | 按 `trial_name` 记录 `instance_id`、`attempt_ordinal` 和期望权重版本，交给插件识别任务与尝试。 |
| `artifact_store` | 后续保存轨迹与产物记录的存储对象。 |
| `plugin` | 默认是 `DressageHarborPlugin`，让 Dressage 的模型路由与结果采集配合 Harbor 的执行生命周期。 |

`artifact_store` 在构造时保存根目录、run_id、奖励字段与存储规则，并初始化提交任务和结果的记录容器；这里尚未保存本次 Trial 的轨迹。第 3 项会把这个对象交给插件，供后续使用。

`reward_key` 是后续奖励字典中的字段名，不是奖励算法。例如评测结果为 `{"accuracy": 0.8}`，配置 `reward_key="accuracy"` 就表示读取其中的 accuracy；本段还没有计算出 0.8。`run_id` 标记这些产物所属的运行，不描述任务怎样执行。

创建 `plugin` 时，是把各有职责的对象和资料交给它使用：`trial_bindings` 提供身份对应，`gateway_runtime` 管模型请求的路由运行环境，`artifact_store` 负责产物保存。它们不是合并成一份执行结果；下一段 `on_job_start(job)` 才把插件接到具体 Job 的生命周期上。

可以把前两个对象理解为“查模板的表”和“查任务身份的表”：它们使用同一个 `trial_name` 关联，服务于后面的不同处理。`bindings` 当前没有 session_id 字段，不把这里误记成已完成会话登记。

**本段只是准备这些对象。** 当前还没有调用 `plugin.on_job_start(job)` 挂接生命周期回调，也没有调用 `job.run()`。下一段才把已经准备的插件接到 Job 上并开始运行；本段不进入插件内部或 Trial 执行。

**3. 运行 Job**

```python
await plugin.on_job_start(job)     # 在运行前接入插件配置与生命周期回调。
result = await job.run()           # Harbor 调度多个 Trial，等待 Job 结果。
await plugin.on_job_end(result)    # Job 返回后，完成插件的 Job 级收尾。
```

运行期间，各 Trial 到相应阶段才触发插件回调。这里的 `result` 是 `JobResult`，包含最终 Trial 结果；轨迹 bundle 由后面通过插件取回。

**两种交接分开看：** Trial 的 END 会在 `await job.run()` 尚未返回时调用已登记的 `_on_end`；只有整份 Job 返回后，当前函数才继续调用 `on_job_end(result)`。前者是运行期间的回调，后者是本函数下一条语句。此处保留调用现场，插件注册和具体回调实现按各自函数进入，不在本卡展开。

一个静态例子：本区有两组，每组两份模板，就会安排四个逻辑 Trial；Harbor 还可能按其配置重试。一个 Job 不等于一道题，一个 Trial 也不等于一次模型调用。

| 后续观察点 | 进入方式 | 返回本函数的位置 |
| --- | --- | --- |
| Job.run 函数卡 | 从 `await job.run()` 进入，再经队列与 Task 运行各个 Trial | 所有相关 Trial 执行结束并由 Job 汇总后，`result` 接住 JobResult，再进入 `plugin.on_job_end(result)` |

**4. 整理结果与收尾 · 当前**

**进入本段时已有 JobResult、原工作分区和模板对应表。这里把各 Trial 的结果与轨迹接回原工作组，生成各组 outcome，再记录并返回。**

下面参照第 2 段的粒度，按实际顺序看三个动作。代码是正常路径的阅读骨架：省略索引构建的内部语句、缺失/失败处理、附加字段累计及校验细节；完整源码保留在文末。

```python
# 1. 准备对应关系：Trial 的结果、所属工作，以及各工作组的结果容器。
by_trial = {
    str(item.trial_name): item for item in (result.trial_results or [])
}
outcomes_by_position = {
    item.position: _GroupOutcome(work=item, samples=[]) for item in partition
}
trial_to_work: dict[str, _GroupWork] = {}
# 原代码接着按模板对象查找所属工作，填入 trial_to_work；此处省略该循环。

# 2. 逐个 Trial 取回结果与轨迹，转换 Sample 并归回原工作组。
for trial_name, template in templates.items():
    work = trial_to_work[trial_name]
    outcome = outcomes_by_position[work.position]
    final_result = by_trial.get(trial_name)
    bundle = plugin.get_result(trial_name, str(final_result.id))
    converted = _bundle_samples(
        template=template,
        bundle=bundle,
        args=args,
        reward_key=reward_key,
    )
    outcome.samples.extend(converted)
    # 原代码同时累计 bundles、final_keys 和 versions。

# 3. 检查组结果是否完整、满足配置要求；不是重新判题。
# 原代码检查每组不同 parent_traj_id 的数量是否等于预期尝试数，
# 并在要求单一权重版本时，检查 outcome.versions 是否只有一个版本。
# 不满足就记录 error，并将该组 samples 设为 None；检查语句此处省略。

# 只把结果处理成功的组，其最终尝试身份列入选用清单。
selected_keys = [
    key
    for outcome in outcomes_by_position.values()
    if outcome.succeeded
    for key in outcome.final_keys
]
manifest_state = (
    "completed"
    if all(outcome.succeeded for outcome in outcomes_by_position.values())
    else "partial"
)
# artifact_store 管理前面各次尝试的轨迹 bundle、身份与相关信息。
# 此处记录最终选用结果：采用哪些尝试、产物在哪里、Job 是完整还是部分完成。
# 同时更新产物的选用标记；调用参数与后续路由摘要语句省略。
await artifact_store.write_job_manifest(...)

# 成功组和失败组都返回；每组仍在原位置，失败原因留给上层处理。
return [outcomes_by_position[item.position] for item in partition]
```

这里的“成功”是 `error is None and samples is not None`，不是奖励大于零。比如一组预期两次尝试，就检查是否得到两条不同的父轨迹；一条轨迹拆成多个 Sample，不算多次尝试。`write_job_manifest` 在磁盘模式写出选用索引和完成状态，也会把未选用的尝试产物标为 superseded、不可训练；详细文件写入机制暂不展开。

| 本段使用的对象 | 记住它的用途 |
| --- | --- |
| `by_trial` | 按 Trial 名称找到 Job 返回的执行结果 |
| `outcomes_by_position` | 按原工作位置保存组结果，接收转换后的 Sample |
| `trial_to_work` | 按 Trial 名称找到它所属的原工作组 |
| `bundle` → `converted` | 插件保存的轨迹结果，结合原模板转换成 Sample 列表 |

**本段最终交回的是各组 `_GroupOutcome` 列表，不是 JobResult 本身。** 外层 `_run_round` 收集各分区结果，再由批次父函数处理完成组与后续工作。离开本函数的 try 时，finally 还会执行插件关闭。

**读完本函数，接回上游**：组结果列表交回 _run_round 汇总；额度归还由它的内部包装负责，本卡不重复展开。

</details>

{{< reading-card-navigation >}}
