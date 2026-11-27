---
title: "012 · 从运行配置到 Task 与 Agent 对象"
weight: 13
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

**沿创建路径看清：运行安排怎样组成 TrialConfig，题目怎样读入，怎样创建选定的 Agent 对象。读到环境入口就交给 Step 013。**

### 2. 指挥官、入口条件与边界

1. **入口**：[JobPlan.build_trial_configs:140](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job_plan.py#L140)；随后沿已读队列进入 [Trial.create:469](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L469)。本步不是重新通读 Job.run。
2. **已有输入**：JobConfig、任务来源列表；普通单步任务、user_agent=None。用 hello-world 一题、一个 Agent、一次尝试作为静态例子。
3. **停止位置**：知道 TrialConfig.task 指向哪份题目，Task 提供哪些文件与配置，Agent 对象按什么配置创建；在 Trial.__init__ 即将调用 _init_agent_environment 时交给 Step 013。
4. **不在本步展开**：实际启动环境、Agent.setup/install/run、Verifier.verify。可以指出其配置位置，但不提前阅读后期执行内部；这些是后续消费位置。

### 3. 整体位置与本步阅读

#### 3.1 本步在 Harbor 接入主线中的位置

沿用 Step 011 的训练主线。上一步从 `result = await job.run()` 跟到整份 `JobResult` 返回；本步沿同一棵调用树回查 ★ A、★ B 两处，分别对应 3.2 的 A 树和 B 树。只做 API 评估时，也可以从 Harbor Job 进入。

```text
阅读位置  	阶段　　              	调用树                                              	公共交接说明
          	Slime 发起 rollout　　	generate_rollout_harbor_sync                     	# Slime 从配置的入口发起一批任务。
          	Dressage 组织批次     	├─ _run_harbor_rollout                           	# 组织整批工作，接回各轮结果，恢复样本组顺序。
★ A       	　　　　              	│  ├─ _run_round → _run_partition                	# 按运行配置分区，每个分区运行一个 Harbor Job。
          	　　　　              	│  │  ├─ await plugin.on_job_start(job)          	# Job 运行前，插件挂接路由与生命周期回调。
          	Harbor 执行任务       	│  │  ├─ result = await job.run()                	# Dressage 在这里等待该分区的 JobResult。
★ B       	　　　　              	│  │  │  ├─ _run_trials_with_queue               	# 将待运行配置交给队列，等待各次尝试的结果。
          	　　　　              	│  │  │  │  └─ … → Trial.run                     	# 以下展开其中一次尝试。
          	　　　　              	│  │  │  │     ├─ _prepare
          	　　　　              	│  │  │  │     │  ├─ … → Environment.start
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

- **A · 创建 Job 时**　在 `_run_partition` 看每份尝试配置怎样准备好，对应 3.2 的 A 树。
- **B · 运行 Job 时**　在 `_run_trials_with_queue` 跟入一次尝试，看队列怎样在 `trial.run()` 之前取得题目和 Agent 对象，对应 3.2 的 B 树。

#### 3.2 本步骨架与阅读顺序

沿 Step 010 的 `_run_partition` 进入。A 树读「创建 Job、保存尝试配置、交给队列」，B 树只跟其中一个队列任务，读「取题目、创建 Agent、交回 Trial」。左列编号对应下方阅读表，缩进表示实际调用归属。Harbor 侧按 v0.25.0 的普通单步路径核对，Dressage 的调用现场沿用 Step 010。

{{< reading-scope-handoffs "dressage/topics/02-harbor-integration/steps/step-012-task-agent-verifier" >}}

| 阅读顺序与入口 | 从哪里进入 | 读到哪里停、返回哪里 |
| --- | --- | --- |
| 1. Job.create | [本步函数卡](#card-job-create) | 从创建主干读到 job = cls(...)；进入第 2 张 Job.__init__ 卡；初始化结束后才回到当前构造调用。 |
| 2. Job.__init__ | [本步函数卡](#card-job-__init__) | 从保存创建材料读到 self._init_trial_configs()；进入第 3 张 _init_trial_configs 卡；返回后继续目录、记录和队列初始化。 |
| 3. Job._init_trial_configs | [本步函数卡](#card-job-_init_trial_configs) | 读普通分支：右侧 _build_standard_trial_configs() 调用；进入第 4 张 _build_standard_trial_configs 卡；列表回来后，当前函数才赋值 self._trial_configs。 |
| 4. Job._build_standard_trial_configs · 补齐入口 | [本步函数卡](#card-job-_build_standard_trial_configs) | 读完整短方法：从 Job 取三项数据并转交；进入第 5 张 JobPlan.build_trial_configs 卡；列表回来后本方法原样 return 给第 3 张。 |
| 5. JobPlan.build_trial_configs | [本步函数卡](#card-jobplan-build_trial_configs) | 读组合逻辑 · 看具体 TrialConfig 例子；先返回第 4 张的 return → 第 3 张保存列表 → 第 2 张完成初始化。 |
| 6. 回到 Job.create，取得 Job | [本步函数卡](#card-job-create) | 回看 Job.create 的 return job；回到 Step 010 的创建调用，让 job 接住对象，接着找第 7 项运行位置。 |
| 7. 回到 _run_partition · 回看 | [Step 010 · _run_partition 函数卡](/projects/source-reading/dressage/step-010/#card-_run_partition) | 回看 Step 010 第 3 段：只定位 result = await job.run()；进入第 8 项 Job.run 的队列等待位置。 |
| 8. Job.run · 回看 | [本步函数卡](#card-job-run) | 回看第 2 段：await self._run_trials_with_queue(...)；进入第 9 项：协程到 Task 的执行交接。 |
| 9. 队列内的 Task · 已回看 | [本步函数卡](#card-job-_run_trials_with_queue) | 回看第 [2] 段：coro 对应 _run_trial，create_task 创建任务，组退出时等待；从 Trial.create 调用处返回本步第 10 张创建卡。 |
| 10. Trial.create · 已接回构造处 | [本步函数卡](#card-trial-create) | 恢复调用来路 → 读取得题目并构造 Trial 的主干；从 task, task_download_result = await cls._load_task(config) 进入第 11 张卡。 |
| 11. Trial._load_task · 已讨论 | [本步函数卡](#card-trial-_load_task) | 看来源标识、材料目录与两个返回项；返回第 10 项的 task.has_steps 与具体 Trial 构造。 |
| 12. SingleStepTrial 初始化 · 已接清主干 | [SingleStepTrial.__init__](#card-singlesteptrial-__init__) → [Trial.__init__](#card-trial-__init__) | 从 Trial.create 的构造处进入：单步约束 → 基类保存材料、准备身份与共用组件 → 返回子类设置产物收集标记；从 _init_agent 进入第 12.1 项，环境入口交给第 13 项。 |
| 12.1. Trial._init_agent · 已读创建主干 | [本步函数卡](#card-trial-_init_agent) | 看附加参数准备 → 工厂创建并保存 self.agent → 设置 session/context 身份；工厂内部暂作接口，读完返回 Trial.__init__ 的 _init_user_agent，再到第 13 项。 |
| 13. 到达环境入口 · 本轮停止处 | [调用方 Trial.__init__ 卡片](#card-trial-__init__) | 已定位 _init_agent_environment 调用；本步到此停止，环境对象创建内部与实际启动交给 Step 013，尚未展开。 |

2026-11-12 补齐第 4 张卡与第 5 项显式入口，原来 4A–4C 的回看改为连续编号 7–9，避免“第几项”和字母编号混淆。已有 Trial.create 记录保留，导航修补不重置已读记录；后面尚未阅读的函数不提前建卡。

**最小前置**：回看 JobPlan 卡的配置例子：区分任务来源与题目文件配置。两类 TaskConfig 的源码出处留在卡片中，本节不直接跳到网络源码。

**本步留下什么**：能从一份 TrialConfig 指出“题目从哪里来、Agent 选谁、环境和验证要求从哪里取得”。安装、执行和评分代码不是完成此目标的前提。

**本轮收束**：创建主线与已表达的认识见 05-task-flow.md。后续建议沿 Trial.__init__ 的 _init_agent_environment 进入 Step 013；该步尚未开始，实际进入时再继承与补卡。

{{< step-reading-panes stage="_run_round → _run_partition" scopeColumns="true" readingPositions="true" tables="0" scopeHandoffs="dressage/topics/02-harbor-integration/steps/step-012-task-agent-verifier" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-job-run"><code>Job.run</code></summary>

[`harbor/job.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L1082)

**使用场合**　Job 已经创建，任务和 Trial 计划已准备，现在需要执行待运行的尝试，并取得整份 Job 的结果。

**具体内容**　建立 JobResult，等待队列执行 Trial，再汇总各次尝试的结果、奖励相关统计和结束状态，返回 JobResult。

**本场景的输入与输出**

当前接续：你刚看过 Job.__init__ 保存配置、生成 _trial_configs、准备 _remaining_trial_configs 与 _trial_queue。Job 创建完成后，_run_partition 在 result = await job.run() 处调用本方法；因此这里的 self 就是那份已经初始化好的 Job。

本次只恢复“建立 JobResult → 等待 Trial 结果 → 汇总返回”三段。具体队列执行、Trial 生命周期的已有记录继续复用，不要求重新下钻全部实现。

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

此时已经进入 Job.run，建立的是结果记录，还没有通过本函数下面的队列调用执行剩余 Trial。因此“运行前创建 JobResult”在这里应理解为“在 Job.run 内部、执行剩余尝试之前创建”。已有结果会参与初始统计；本轮不展开恢复运行。

**2. 交给队列运行，等待各个 Trial 的结果（1114–1163 行）**

```python
# 进度展示准备省略；quiet 与非 quiet 两条分支都调用这个方法。
trial_results = await self._run_trials_with_queue(...)
```

这一步是本函数的核心交接：下游使用待运行的 Trial 配置提交工作，等待完成后返回 `list[TrialResult]`。这里拿到的是尝试结果列表，还不是最终的 JobResult。

| 按需查看真实子函数 | 具体看什么 | 返回本函数的位置 |
| --- | --- | --- |
| _run_trials_with_queue 函数卡 | 找到 submit_batch、等待任务和结果列表；第 [2] 段补清协程到 Task 的交接 | `trial_results` 接住列表，继续 1165 行合并结果 |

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

**为什么这里可以用 +？** 两边都是 list[TrialResult]：self._existing_trial_results 是此前已有的结果列表，trial_results 是本次队列执行返回的结果列表。它们可以包含零个、一个或多个结果；能使用 + 的依据是两边都是列表，而不是结果必须很多。

```python
# 结构示意：a、b、c 各代表一个 TrialResult，不是真实任务运行产物。
self._existing_trial_results = [a]
trial_results = [b, c]
combined_trial_results = self._existing_trial_results + trial_results
# 得到新列表 [a, b, c]；两边原列表不变。
```

这里把结果记录首尾拼接，不对奖励求和，也不合并单个 TrialResult 的字段。首次运行时，已有列表通常为 []，所以 [] + trial_results 仍得到包含本次各项结果的新列表。

随后统计与指标写入 self._job_result.stats，合并后的明细写入 self._job_result.trial_results，再补结束时间并返回 self._job_result。Job 持有这份结果对象；本轮所说的“填写回 Job”具体对应上述结果字段。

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

前面的 _validate_agent_concurrency 检查 Agent 并发池的配置一致性，并按需准备池内信号量；它不在此等待空闲名额。实际运行中的 Trial 总并发额度，在下方 _run_trial 的 async with self._semaphore 处取得。本例先沿未额外配置 Agent 并发池的普通路径阅读。

**[2] 运行协程，等待各次尝试完成（job.py:1311–1312）**

```python
async with asyncio.TaskGroup() as tg:
    tasks = [tg.create_task(coro) for coro in coros]  # 立即取得 Task 并组成列表。
    # 到这里已有 tasks；各 Task 不需要先完成，才能放进这个列表。
# 正常退出 async with 前，TaskGroup 等待组内所有任务完成。
```

**coro 并不是一份还要再查找函数的配置；它已经是 _run_trial(trial_config) 创建的协程对象。** 所以 create_task 不需要额外指定 _run_trial 的名字：交给它的对象已经对应这个方法、当前队列实例和那份配置。两处代码接起来是：

```text
submit(trial_config)
  → self._run_trial(trial_config) 创建协程对象 coro，函数体尚未执行
  → tg.create_task(coro) 返回 Task，并安排这个协程运行
  → Task 被事件循环驱动，开始执行 _run_trial 的函数体
  → 到 async with self._semaphore 等待/取得额度
  → await _execute_trial_with_retries(...)，创建并运行 Trial
  → 返回 TrialResult，这个 Task 完成
```

文档下面的 async def _run_trial 是被驱动的函数定义，不是 Job 函数顺着文本位置跳过去执行。create_task 返回的 Task 就是当前工作的任务对象；结果在后续完成时才可读取。tasks 保存这些 Task，最后的 [t.result() for t in tasks] 才另建结果列表。

也可以直接 await 一个协程；这里需要批量并发推进，所以先为各个协程创建 Task，再由 TaskGroup 统一等待。TaskGroup 组织创建与等待，semaphore 决定多少个 Trial 能进入受限执行区。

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
        # 失败结果是否重试、是否直接返回的分支暂略。
```

_setup_hooks 将队列已有回调登记到这次新建的 Trial，供 Trial 在对应生命周期事件发生时调用；挂接本身不执行题目。上层的进度与状态更新由此接到 Trial 的运行事件。另有可选的 Agent 并发池 hooks，本轮只知道其职责，不展开 permit 实现。

在 `result = await trial.run()` 处进入 Trial.run 函数卡。返回的 TrialResult 沿 _execute_trial_with_retries → _run_trial 交回对应 Task；所有 Task 正常完成后，回到本函数 [3]。

本轮读清调度关系后，按当前 Step 012 的目标回到 Trial.create：配置怎样变成 Trial。其中尚未展开的下一处候选是 _load_task，解决题目来源怎样变成 Task 对象；不要求先把 semaphore、hooks 与重试各开一张新卡。

**[3] 读取结果列表，返回 Job.run（job.py:1314）**

```python
return [t.result() for t in tasks]
```

**对每个已完成的 Task 调用 t.result()，取得它返回的 TrialResult，再组成结果列表。** 等待已经在 [2] 完成，这里只取值。列表按 tasks 的顺序排列：A、B 两个尝试即使 B 先完成，也按 A、B 的提交顺序交回。

本函数结束，返回 Job.run 的队列调用处，再执行 1165 行的结果合并。这时才回到整份 Job 的汇总；本函数不负责填写 JobResult 或转换 Sample。

</details>

<details>
<summary id="card-job-create"><code>Job.create</code></summary>

[`harbor/job.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L171)

**使用场合**　_run_partition 已经生成本分区的 job_config，现在需要拿到一个可以交给后续代码使用的 Job 对象。

**具体内容**　解析/检查配置，取得任务、指标与本地任务材料，再构造 Job；初始化完成后返回该对象。

**本场景的输入与输出**

**先分清 Job、cls 和 job**

调用前已经存在的是 **Job 类和 config 配置**，不是本次要创建的 job 实例。`@classmethod` 允许通过类调用方法；本次写 `Job.create(config)`，Python 就把 Job 类传给 cls。 **起作用的是 @classmethod，cls 只是约定的参数名；普通实例方法不会因为把 self 改名为 cls 就变成类方法。**

**创建代码：在哪里才产生实例？**

以下保留类声明、方法声明和普通创建路径；省略类的其他方法、diff/source_jobs 分支及构造后的包数据集通知。调用当前方法不是再次执行类定义；类声明在这里是为了展示该方法属于谁。

```python
class Job:
    @classmethod  # 本次由 Job.create(...) 调用，所以 cls 指向 Job 类。
    async def create(cls, config: JobConfig) -> "Job":
        # 先准备创建材料。这几行还没有创建本次的 Job 实例。
        cls._resolve_agent_skills(config)
        if not config.source_jobs:
            cls._preflight_agents(config, config.agents)
        task_configs = await cls._resolve_task_configs(config)
        EnvironmentFactory.validate_resource_policies(config.environment)
        metrics, datasets = await cls._resolve_metrics(config, task_configs)
        task_download_results = await cls._cache_tasks(task_configs)
        source_job_dirs = None  # 当前只看普通路径。

        # 这里才构造实例：本次 cls(...) 就是在调用 Job(...)。
        # 构造过程中进入 Job.__init__；初始化完成后才赋给这里的 job。
        job = cls(
            config,
            _task_configs=task_configs,
            _metrics=metrics,
            _task_download_results=task_download_results,
            _source_job_dirs=source_job_dirs,
        )

        # 原代码在这里还有可选的包数据集通知，本轮省略。
        return job  # 交回这个实例，不是在这里运行 job.run()。
```

返回到 _default_create_job，再返回 _run_partition 后，最外层的 `job = await _CREATE_JOB(job_config)` 才取得同一个实例。随后调用方继续绑定模板、准备插件、运行 Job。

输入为 JobConfig，输出为初始化完成的 Job；任务解析与缓存可能执行文件/下载操作，但这里尚未执行 Trial 的解题流程。

**下一处只从 cls(...) 进入 Job.__init__**

之前的 JobPlan.build_trial_configs 是 Job.__init__ 内部生成尝试配置时使用的下游函数。**先看清初始化，再沿它的真实调用进入配置组装，不直接跨过去。**

| 当前代码位置 | 进入哪里、回来继续什么 |
| --- | --- |
| job = cls(...) | Job.__init__ 函数卡：接收上面的创建材料，完成初始化；回来后继续可选通知与 return job |
| 初始化内部的配置组装 | 已有 JobPlan.build_trial_configs 卡：只在读到 _init_trial_configs 的委派时进入 |
| return job | 回到 Step 010 的创建调用，外层变量接住对象后继续 |

</details>

<details>
<summary id="card-job-__init__"><code>Job.__init__</code></summary>

[`harbor/job.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L77)

**使用场合**　Job.create 已解析好任务、指标与任务材料，执行 cls(...) 构造 Job，进入这里初始化新实例。

**具体内容**　保存材料，生成每次尝试的配置，建立记录与待运行列表，创建 TrialQueue 并登记 Job 自己的状态回调。

**本场景的输入与输出**

**沿用创建时已经准备好的材料**

config 是整份 JobConfig，_task_configs 是任务来源列表，_metrics 是指标对象，_task_download_results 记录任务材料的取得结果；普通新建路径中 _source_job_dirs 为 None。这里不重新加载所有输入。

**__init__ 正常隐式返回 None，但外层 cls(...) 表达式得到的是完成初始化的 Job 实例。** 字段变化保存在 self 上。此时尚未运行任何 Trial，也还没有生成本次 JobResult；Job.run 才开始组织执行。

**初始化主干：解释直接跟着代码读**

下面按源码顺序节选主要语句；省略必需参数检查、旧结果读取/ID/锁初始化、日志字段默认值和特殊作业分支。完整函数保留在文末。当前按新的普通 Job 理解，不把节选当成独立可运行代码。

```python
# 保存 Job.create 传来的材料，后续方法都从 self 取用。
self.config = config  # 保存传入对象的引用，不自动复制配置。
self._task_configs = _task_configs
self._task_download_results = _task_download_results
self._metrics = _metrics

# 生成“每一次尝试怎样运行”的配置，写入 self._trial_configs。
# 普通路径内部：_build_standard_trial_configs -> JobPlan.build_trial_configs。
self._init_trial_configs()

# 建立本 Job 的记录目录和日志；此处创建的是本地目录，不是运行沙箱。
self.job_dir.mkdir(parents=True, exist_ok=True)
self._init_logger()

# 准备已有结果、任务缓存与进度记录；首次运行没有旧结果要恢复。
self._maybe_init_existing_job()
self._seed_hub_source_trial_caches()
self._init_progress_tracking()

# 从完整计划中确定剩余工作；新 Job 没有已完成记录，通常全部待运行。
self._init_remaining_trial_configs()  # 写入 self._remaining_trial_configs。
self._live_rewards = self._existing_rewards.copy()

# 创建执行管理对象；此时不提交协程、不创建执行 Trial 的 Task。
self._trial_queue = TrialQueue(
    n_concurrent=self.config.n_concurrent_trials,
    retry_config=self.config.retry,
)

# 给队列登记 Job 自己的状态回调；只是保存函数，尚未执行回调。
self._trial_queue.add_hook(TrialEvent.START, self._on_trial_started)
self._trial_queue.add_hook(TrialEvent.CANCEL, self._on_trial_cancelled)
self._trial_queue.add_hook(TrialEvent.END, self._on_trial_completed)
# 正常走完后回到 Job.create 的 cls(...) 调用处。
```

**实例与配置引用分开看**：这里每次成功构造得到不同的 Job 实例；但 self.config = config 直接保存引用。如果两个实例收到同一个 config 对象，它们的 config 仍可能指向同一对象。实例独立不等于所有输入数据都被深拷贝。

现在可以接回前面读过的队列函数：它使用的 **_remaining_trial_configs 和 _trial_queue 就是在这次初始化中准备好的**。这里登记的是 Job 自身的状态处理；Dressage 插件的回调由后面的 plugin.on_job_start(job) 另外登记。

| 到达哪一行 | 按需进入哪里 | 读完回来做什么 |
| --- | --- | --- |
| self._init_trial_configs() | 当前函数卡，需要时再进入下游 JobPlan | 配置列表写入 self._trial_configs，回到 __init__ 继续记录与队列准备 |
| self._init_remaining_trial_configs() | [源码:395–425](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L395) | 当前只确认生成待运行列表；恢复记录的比较细节暂缓 |
| __init__ 正常结束 | 回到 Job.create | cls(...) 得到此实例；后续可选通知完成后，由 create 返回 job 给 _run_partition |

本次先把初始化主干接清；下一处先读 Job._init_trial_configs，再按实际调用进入下游配置组装，不为每个日志和记录方法另开一张卡。

</details>

<details>
<summary id="card-job-_init_trial_configs"><code>Job._init_trial_configs</code></summary>

[`harbor/job.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L448)

**使用场合**　Job.__init__ 已保存配置和任务材料，现在要初始化 self._trial_configs。

**具体内容**　根据 Job 类型选择配置生成方法，将返回的列表保存到当前 Job。

**本场景的输入与输出**

不额外传入参数，使用 self.config 和对象已有材料；正常返回 None，生成的列表保存在 self._trial_configs。它不运行 Trial，也不是直接返回列表给 __init__。

**完整函数：先看普通路径怎样保存配置**

```python
def _init_trial_configs(self):
    if self.config.is_regrade:  # 重评类型走自己的配置生成方式；本轮略过。
        self._trial_configs = self._build_regrade_trial_configs()
        return

    if self.config.is_diff:     # 差异任务走另一种生成方式；本轮略过。
        self._trial_configs = self._build_diff_trial_configs()
        return

    # 本轮普通任务走这里：调用生成方法，接住列表，保存到当前 Job。
    self._trial_configs = self._build_standard_trial_configs()
```

**当前先看最后一行的调用与赋值。** 具体怎样组合题目、Agent 和次数，是下游做的事；不能把两个函数当成同一个函数。

下一层进入 _build_standard_trial_configs 函数卡，再由它进入 JobPlan。列表返回到当前函数后，才完成 self._trial_configs 的赋值；随后本方法正常返回 None，回到 Job.__init__ 继续初始化。

</details>

<details>
<summary id="card-job-_build_standard_trial_configs"><code>Job._build_standard_trial_configs</code></summary>

[`harbor/job.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job.py#L459)

**使用场合**　_init_trial_configs 判断当前是普通 Job，调用本方法生成尝试配置。

**具体内容**　从当前 Job 取出三项已有数据，传给 JobPlan.build_trial_configs，把返回列表原样交回。

**本场景的输入与输出**

下面保留完整方法，只补注释：

```python
def _build_standard_trial_configs(self) -> list[TrialConfig]:
    return JobPlan.build_trial_configs(
        self.config,         # Job.__init__ 已保存的整份运行配置。
        self._task_configs,  # 已解析好的题目来源列表。
        job_id=self._id,     # 当前 Job 的身份。
    )                        # 直接把 list[TrialConfig] 返回给上层。
```

本方法不创建新的 Job，也不自己保存 self._trial_configs。具体组合在下一张 JobPlan 卡；读完先返回本方法的 return，再回到_init_trial_configs 的赋值处。

</details>

<details>
<summary id="card-jobplan-build_trial_configs"><code>JobPlan.build_trial_configs</code></summary>

[`harbor/job_plan.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job_plan.py#L140)

**使用场合**　创建普通 Job 时，已经知道要跑哪些任务、使用哪些 Agent，需要列出每一次尝试的运行配置。

**具体内容**　按尝试次数、任务、Agent 三层组合创建 TrialConfig，继承环境与评测等运行参数，返回配置列表。

**本场景的输入与输出**

**从上一张 _build_standard_trial_configs 卡接进来**

Job.__init__ 已保存材料，_init_trial_configs 已选择普通分支；上一张卡现在执行下面的 return，将三项资料交给本函数。返回后仍按这两个调用层次交回：

```python
# 上一张 _build_standard_trial_configs 卡里的这一行，调用当前函数。
return JobPlan.build_trial_configs(
    self.config, self._task_configs, job_id=self._id
)
```

因此传进来的是 **整份运行配置、题目来源列表、Job ID**。返回的是 **list[TrialConfig]**；这次调用没有创建可执行的 Trial 对象，也没有开始做题。

**组装主干：注释跟着代码读**

JobPlan 内的原方法节选，省略目录、超时和额外指令等继承字段，保留签名与组合顺序。`@staticmethod` 表示调用时不自动传入 self 或 cls，这三个参数由调用方明确提供。

```python
@staticmethod
def build_trial_configs(
    config: JobConfig,
    task_configs: Sequence[TaskConfig],
    *,
    job_id: UUID,
) -> list[TrialConfig]:
    return [
        TrialConfig(
            task=task_config,                # 本次尝试做哪道题。
            agent=agent_config,              # 由哪个 Agent 做。
            environment=config.environment,  # 运行后端的配置。
            verifier=config.verifier,        # 运行时评测选项。
            job_id=job_id,                    # 属于哪份 Job。
            # 其他从 config 继承的字段省略。
        )
        for _ in range(config.n_attempts)    # 每种组合尝试几次。
        for task_config in task_configs      # 遍历题目来源。
        for agent_config in config.agents    # 遍历选择的 Agent 配置。
    ]
```

**静态例子：实际会组成什么样的 TrialConfig？**

选用仓库的 hello-world 题目：要求创建 hello.txt，内容为 Hello, world!。下面是按真实模型字段构造的输入示意，省略 import；model_name 是示意值，不是本次实际调用的模型。没有执行 Harbor 或模型请求。

```python
# 题目来源列表：指向题目目录，不把 instruction 和测试脚本直接塞在这里。
task_configs = [TaskConfig(path=Path("examples/tasks/hello-world"))]

config = JobConfig(
    job_name="hello-demo",
    jobs_dir=Path("jobs"),
    n_attempts=1,                         # 本题与所选 Agent 的组合尝试一次。
    tasks=task_configs,
    agents=[AgentConfig(
        name="claude-code",
        model_name="anthropic/example-model",
    )],
    environment=EnvironmentConfig(type="docker"),
    verifier=VerifierConfig(disable=False), # 启用评测；判定规则仍在题目 tests/ 中。
)
job_id = UUID("00000000-0000-4000-8000-000000000001")

trial_configs = JobPlan.build_trial_configs(
    config, task_configs, job_id=job_id
)
```

**静态推导的返回值是一份长度为 1 的列表，里面是一项 TrialConfig 对象。** 为便于看字段，下方用 JSON 展示第一项的内容节选；实际返回的不是字典，未列出的字段沿用原模型默认值。

```json
{
  "trial_name": "hello-world__<随机7字符>",
  "task": {
    "path": "examples/tasks/hello-world"
  },
  "agent": {
    "name": "claude-code",
    "model_name": "anthropic/example-model"
  },
  "environment": {
    "type": "docker",
    "force_build": false,
    "delete": true
  },
  "verifier": {
    "disable": false
  },
  "trials_dir": "jobs/hello-demo",
  "install_only": false,
  "job_id": "00000000-0000-4000-8000-000000000001"
}
```

这一项的意思就是：**使用选定的 Claude Code 配置，在 Docker 后端准备这道题并启用评测；本次尝试归属于这个 Job，记录目录位于 jobs/hello-demo 下。** 它仍是执行安排，没有运行输出或奖励。

trial_name 的随机后缀由 TrialConfig 初始化时自动生成，上面只写占位符。若只把 n_attempts 改为 2，列表就会包含两项，任务/Agent 等安排相同，各自生成尝试名称。这是配置列表的生成顺序，不保证后面按这个顺序串行执行。

这里的 task_config 来自 models/trial/config.py，是题目来源引用（例如目录路径）。实际题目描述与判定规则仍在题目文件里；verifier 是本次运行的评测选项，不是把整个测试脚本塞进这份对象。

**返回后，继续 Job 初始化**

```python
# 回到 _init_trial_configs 的赋值处，得到完整的尝试配置列表。
self._trial_configs = self._build_standard_trial_configs()
# 再回到 Job.__init__，继续目录/记录、待运行配置与队列初始化。
```

回到 Job.__init__ 函数卡。等整个初始化完成后，Job.create 才返回 Job；之后 Job.run 和队列才使用这些配置创建并运行 Trial。任务文件的读取继续按 scope 后面的 Trial.create 入口进行，本次不跳过去。

</details>

<details>
<summary id="card-trial-create"><code>Trial.create</code></summary>

[`harbor/trial/trial.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L469)

**使用场合**　Job 已安排某份 TrialConfig 运行，队列需要先得到这一次尝试的 Trial 对象，再挂回调并调用 run。

**具体内容**　按配置取得题目，检查配置组合；选择单步、多步或重评实现，构造对象并返回。

**本场景的输入与输出**

**从 Job.create 怎样来到这里？**

先回到 Step 010 的 _run_partition。下面是同一个函数内的先后位置，省略模板绑定和插件构造代码：

```python
job = await _CREATE_JOB(job_config)  # Job.create 返回：已拿到 Job，配置也已准备。
# 中间绑定模板并创建 plugin，省略。
await plugin.on_job_start(job)
result = await job.run()            # 运行期间，由队列逐次创建 Trial。
await plugin.on_job_end(result)
```

`Job.create` 返回后，程序回到调用方，直到上面的 job.run() 才进入队列执行。`Job.run → _run_trials_with_queue` 创建 Task，Task 运行 `TrialQueue._run_trial → _execute_trial_with_retries`，最后到上方的 `await Trial.create(trial_config)`。

**接住上一部分的那份 TrialConfig**

沿用前面的静态例子：config.task.path 指向 examples/tasks/hello-world，config.agent 指定 Claude Code，config.environment 指定 Docker。配置里保存的是任务来源；本函数需要先据此取得 Task 对象及任务材料信息。

**正常返回一个具体 Trial 子类的实例，本例是 SingleStepTrial。** 它已经初始化，持有本次 config、读取出的 task、自己的尝试身份及 Agent/Environment 对象；这不表示已经启动运行环境或执行题目。结果 TrialResult 是后面 trial.run 才交出的。

**从配置到 Trial：说明直接跟着代码读**

以下为普通路径节选，保留类方法签名与单步/多步选择；省略配置警告和 source_trial 非空的重评分支。cls 在本次 Trial.create 调用中指向 Trial 类。

```python
@classmethod
async def create(cls, config: TrialConfig) -> "Trial":
    # 本轮 source_trial=None：解析配置里的 skills 来源，不在此安装 Agent。
    cls._resolve_agent_skills(config)

    # 按 config.task 的来源取得材料，并读取为 Task 对象。
    task, task_download_result = await cls._load_task(config)
    # 原代码在这里检查配置组合并记录警告；重评分支也在此处，本轮省略。

    if task.has_steps:  # task.toml 的 steps 非空，使用多步 Trial。
        from harbor.trial.multi_step import MultiStepTrial

        trial = MultiStepTrial(
            config,
            _task=task,
            _task_download_result=task_download_result,
        )
    else:               # hello-world 没有多步定义，本轮走这里。
        from harbor.trial.single_step import SingleStepTrial

        trial = SingleStepTrial(
            config,     # 原来的尝试配置：Agent、环境、评测等运行安排。
            _task=task,  # 刚刚读取的题目对象。
            _task_download_result=task_download_result,
        )               # 构造时进入 SingleStepTrial.__init__，再到 Trial.__init__。

    await trial._create_bridge()  # 本轮 user_agent=None，内部直接返回。
    return trial                  # 交回队列，再挂 hooks、执行 trial.run。
```

这里根据题目的工作步骤选择 Trial 类型，**不是根据 Claude/Codex 选择类型，也不是按尝试次数选择类型**。Agent 的具体对象由构造器内部根据 config.agent 初始化。

实际判断是 `bool(task.config.steps)`：显式定义了非空 steps 就走 MultiStepTrial；并不要求步骤数量大于 1，也不按模型调用次数划分。普通 SingleStepTrial 的 Agent 仍可以多轮调用模型和工具。

**_create_bridge 本轮不用下钻。** user_agent 是可选的“模拟用户 Agent”：通过 bridge 与执行题目的主 Agent 交互，不是指正在使用系统的人，也不是 config.agent 的另一个名字。

Bridge 的职责是连接模拟用户 Agent 与目标 Agent；当前普通任务直接把 instruction 交给主 Agent，不启用该交互模式。此处的 None 表示功能未配置，不表示主 Agent 不存在或安装失败。

| 当前读到哪里 | 下一层入口 | 返回后继续哪里 |
| --- | --- | --- |
| task, task_download_result = await cls._load_task(config) | 进入 Trial._load_task 函数卡 | 接住 Task 与材料记录，再根据 task.has_steps 选择实现 |
| trial = SingleStepTrial(...) | SingleStepTrial.__init__ 卡片 → Trial.__init__ 卡片 | 初始化完成后回到当前赋值处，再经过 _create_bridge 和 return trial |
| return trial | [队列:201–203](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/queue.py#L201) | 接住对象、挂回调，再调用已有的 Trial.run |

本轮先接清这条创建路径。需要知道题目文件怎样变成 Task 时，下一处看 _load_task；不在本卡提前展开 Agent 初始化或环境启动。

**当前从本函数这行进入 Trial._load_task 函数卡：**

```python
task, task_download_result = await cls._load_task(config)
```

**从题目加载返回：现在创建这次尝试**

_load_task 已把 Task 与 TaskDownloadResult 交回本函数。沿 hello-world 的 task.has_steps=False 分支，下一处是上方的 SingleStepTrial(config, _task=task, _task_download_result=task_download_result)。它将原来的运行安排、读好的题目与材料记录一起交给构造器，形成这次尝试的对象。对象创建完成后，才返回队列挂 hooks 并调用 trial.run。

</details>

<details>
<summary id="card-trial-_load_task"><code>Trial._load_task</code></summary>

[`harbor/trial/trial.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L532)

**使用场合**　Trial.create 已拿到一份 TrialConfig，需要先取得题目，才能按题目内容创建具体 Trial。

**具体内容**　把题目来源配置转成 task_id，交给 TaskClient 取得材料目录，再从该目录构造 Task；将 Task 与材料取得记录一起返回。

**本场景的输入与输出**

**从父函数带着什么进来？**

这里的 Task 是 Harbor 的题目对象，保存题目配置、instruction 和文件位置，与前面负责调度协程的 asyncio.Task 区分。

沿用 hello-world 的静态场景，只列本函数读取的输入字段；题目根目录是占位路径，未在本机运行：

```text
config: TrialConfig
├─ task: 题目来源配置
│  ├─ path: <Harbor源码目录>/examples/tasks/hello-world
│  ├─ git_url / name: None，使用本地题目来源
│  ├─ overwrite: False
│  └─ download_dir: None
├─ extra_instruction_paths: []
├─ extra_instructions: []
└─ verifier.disable: False
```

这里 config.task 的 TaskConfig 描述“从哪里取得题目”；返回 task.config 则是从题目目录的 task.toml 解析出的内容。两者处于不同阶段，不能只因都叫 config 就当成同一份对象。

**核心代码：取得标识 → 取得目录 → 构造并返回**

下面保留原函数签名、所有实参和两个返回项，只增加旁注；这是源码阅读片段，需要 Harbor 依赖和题目文件，不能独立运行。

```python
@staticmethod
async def _load_task(config: TrialConfig) -> tuple[Task, TaskDownloadResult]:
    client = TaskClient()
    task_id = config.task.get_task_id()  # [1] 将来源配置转成客户端使用的题目标识。
    download_result = (
        await client.download_tasks(
            task_ids=[task_id],         # [2] 此处只请求一份题目，客户端接口接收列表。
            overwrite=config.task.overwrite,
            output_dir=config.task.download_dir,
        )
    ).results[0]                       # 从批量结果中取出这份题目的材料记录。
    return (
        Task(
            task_dir=download_result.path,  # [3] 从取得的本地目录构造题目对象。
            extra_instruction_paths=config.extra_instruction_paths,
            extra_instructions=config.extra_instructions,
            disable_verification=config.verifier.disable,
        ),
        download_result,               # 材料记录原样保留，作为第二个返回项。
    )
```

1. **取得标识**：本例 path 指向本地题目，get_task_id 得到 LocalTaskId。它只是材料定位信息，此时还不是读取后的 Task。
2. **取得目录**：TaskClient 负责按来源取得材料；本函数只使用返回记录的 path。download_tasks 是统一接口名，不据此断定每次都会从网络重新下载。具体来源适配与缓存策略暂不展开。
3. **构造题目**：Task 使用这个目录读取 task.toml；普通单步题目还读取 instruction.md。附加 instruction 的文件和文本继续传入，disable_verification 控制构造时是否跳过主机侧评测材料检查，不是在这里执行评分。

**为什么加载题目还要传 verifier.disable？**

题目材料除了给 Agent 的 instruction，也可以包含供后续评测使用的测试脚本。Task 构造时要按本次运行是否启用评测，决定是否检查这些材料。_load_task 把运行配置里的开关传进去：

```python
# _load_task 传入 Task(...) 的参数：
disable_verification=config.verifier.disable

# Task.__init__ 内的真实条件与调用：
if not disable_verification:
    self._validate_tests(self.config, self.paths, file_filter=self.file_filter)
```

- `verifier.disable=False`：本次需要评测，加载时检查所需评测材料；普通单步、未内置测试的路径会查找适合评测环境操作系统的测试脚本，缺少时提前报错。
- `verifier.disable=True`：在这个构造位置跳过 `_validate_tests`；其他配置读取和路径检查仍会进行。

当前只检查材料，实际执行评测在后面的 Trial 运行阶段。这个参数让题目加载遵循同一份评测安排。当前函数还要记住两项输出：读取好的 Task，以及材料取得记录 TaskDownloadResult；不必为了读懂它继续展开所有下载后端。

**返回什么，父函数接着做什么？**

沿用官方 hello-world 文件，以下是**静态字段示意**，不是本次函数调用的真实输出。材料目录用“客户端返回的本地目录”表示，不虚构下载日志或缓存结果。

```text
返回二元组 (Task, TaskDownloadResult)
├─ task: Task
│  ├─ name: "harbor/hello-world"
│  ├─ instruction: 'Create a file called hello.txt with "Hello, world!" as the content.'
│  ├─ config: 从 task.toml 解析的题目配置
│  └─ has_steps: False
└─ task_download_result: TaskDownloadResult
   └─ path: 客户端返回的题目材料本地目录
```

父函数左边的 task 和 task_download_result 分别接住两项。随后 task.has_steps 决定 Trial 类型；本例进入 SingleStepTrial(config, _task=task, _task_download_result=task_download_result)，把两份结果都传给构造器。

**读到这里返回 Trial.create。** 此时只是取得题目和创建题目对象，还没有运行题目指令；Agent/Environment 对象创建与后面的 trial.run 按父函数主线继续。

</details>

<details>
<summary id="card-singlesteptrial-__init__"><code>SingleStepTrial.__init__</code></summary>

[`harbor/trial/single_step.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/single_step.py#L20)

**使用场合**　Trial.create 已取得题目，普通单步分支需要创建 SingleStepTrial 对象。

**具体内容**　检查题目没有非空 steps，原样转交三份材料给基类初始化，再将产物收集标记设为 False。

**本场景的输入与输出**

**带着什么进入？**

沿用 hello-world 静态例子：config 是此前组成的 TrialConfig，指定主 Agent 与运行环境，user_agent=None；task 已由 _load_task 读取，has_steps=False；task_download_result 保存材料取得记录。当前要把这些已有材料组织成一次尝试对象。

**真实初始化代码**

以下保留本方法完整签名与语句，只增加阅读注释；依赖 Harbor，并非独立运行例子。

```python
def __init__(
    self,
    config: TrialConfig,
    *,
    _task: Task | None = None,
    _task_download_result: TaskDownloadResult,
):
    if _task is not None and _task.has_steps:
        raise ValueError("SingleStepTrial requires a task without [[steps]].")
    super().__init__(                     # [1] 当前实例交给 Trial.__init__ 初始化。
        config,
        _task=_task,
        _task_download_result=_task_download_result,
    )
    self._are_artifacts_collected = False  # [2] 返回后，补上本类的产物收集状态。
```

- hello-world 不触发前面的检查错误，进入 super().__init__；三份输入原样转交，并未重新加载题目。
- 这里的基类是 Trial；基类初始化仍是在准备同一个 SingleStepTrial 实例，没有另外创建一个 Trial 对象。
- 基类初始化正常完成后，才设置 _are_artifacts_collected=False。这个标记供后面的产物收集方法避免重复收集，初始化时只设初值。

| 当前入口 | 需要展开时进入哪里 | 返回后继续哪里 |
| --- | --- | --- |
| super().__init__(...) | Trial.__init__ | 回到本方法设置 _are_artifacts_collected=False |
| 本方法正常结束 | Trial.create | SingleStepTrial(...) 调用交出初始化后的实例，由 trial 接住，随后经过 _create_bridge 和 return trial |

**输出与副作用**

__init__ 没有业务返回值；外层类调用 SingleStepTrial(...) 得到初始化后的实例。静态状态示意：

```text
trial: SingleStepTrial
├─ config                         ← 传入的运行安排
├─ task                           ← 刚读取的同一个题目对象
├─ _task_download_result          ← 同一份材料取得记录
├─ 本次身份、目录与共用依赖       ← Trial.__init__ 准备
└─ _are_artifacts_collected: False ← 本方法最后设置
```

基类构造包含本地目录、记录和运行组件的准备。实际执行题目由队列后面的 await trial.run() 启动；本轮不重读 Step 011 已讨论的完整运行生命周期。

</details>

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
        self._init_agent_environment()  # 读到此处停，内部交给 Step 013。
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
| self._init_agent_environment() | 环境对象如何创建与启动 | Step 012 在入口停止，Step 013 接续 |
| 本方法结束 | 共用准备交回单步子类 | 回到 SingleStepTrial.__init__ 设置 _are_artifacts_collected=False |

</details>

<details>
<summary id="card-trial-_init_agent"><code>Trial._init_agent</code></summary>

[`harbor/trial/trial.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py)

**使用场合**　Trial 已保存运行安排和题目，准备日志、路径及超时等依赖，现在需要创建本次使用的主 Agent 对象。

**具体内容**　组合附加参数，将 config.agent 交给 AgentFactory，保存返回的对象，再设置会话和尝试身份、检查轨迹加载支持。

**本场景的输入与输出**

**带着哪些已准备好的数据进入？**

沿用 hello-world 静态例子。config 是 TrialConfig，task 是已经读好的题目；父构造器还准备了本次路径、身份、logger、超时和 skills 相关状态。当前问题是：运行安排里的 Agent 选择怎样变成 self.agent？

```text
self.config.agent
├─ name: claude-code
└─ model_name: anthropic/example-model   # 示意模型名，无真实调用
self.config.trial_name                  # 此次尝试的名称
self.task                               # hello-world 题目对象
self.paths.agent_dir                    # 本次 Agent 日志的目录位置
self.logger                             # 本次日志对象
self._id                                # 父构造器生成的尝试 UUID
```

为了先看正常创建路径，本例另假定没有附加 MCP、skills 或待加载轨迹；这些是假定的输入条件，不代表所有题目的默认状态。实际函数也支持这些可选能力，位置见下方表格与完整源码。

**核心骨架：准备参数 → 创建对象 → 设置身份**

以下是教学裁剪：保留真实方法签名、工厂实参、赋值与身份设置。省略附加参数的条件分支及末尾的轨迹支持检查；原函数没有删除这些逻辑。

```python
def _init_agent(self) -> None:
    extra_kwargs: dict[str, Any] = {}
    # 原码在这里按 Oracle / MCP / skills / 已有轨迹补充附加参数。

    self.agent = AgentFactory.create_agent_from_config(
        self.config.agent,             # [1] 运行安排里选定的 Agent 与模型配置。
        logs_dir=self.paths.agent_dir, # 本次 Agent 的日志位置。
        logger=self.logger,
        **extra_kwargs,
    )                                  # [2] 工厂返回的对象保存到当前 Trial。
    self.agent.session_id = f"{self.config.trial_name}__agent"
    self.agent.context_id = self._id     # [3] 关联这次尝试的身份。
    # 原码最后调用 _validate_load_trajectory_support()，此处省略。
```

1. **准备参数**：extra_kwargs 保存按需增加的构造参数。工厂同时收到主要的 config.agent 和这些附加项。本轮先认识来源，不下钻所有 helper。
2. **创建对象**：右侧工厂返回 Agent 对象，左侧 self.agent 保存它。本例选择名为 claude-code 的实现；具体类如何查找、构造参数怎样展开，仍在工厂内部，尚未精读。task.instruction 后面在执行阶段使用，本方法的核心创建调用没有将它作为 instruction 参数传入。
3. **设置身份**：session_id 按 trial_name 拼成带 __agent 后缀的会话名；context_id 使用当前 Trial 的 UUID。它们都写在创建出的 Agent 对象上。

**原码中其余部分各负责什么？**

| 位置 | 条件与作用 | 本轮阅读深度 |
| --- | --- | --- |
| Oracle 分支 | 为该 Agent 准备 task_dir、trial_paths 和 agent_timeout_sec | 当前 claude-code 场景不进入，只认分支 |
| merge_mcp_servers | 合并题目环境与本次 Agent 配置里的 MCP 定义，非空时传入 | 按参数准备看待，合并规则暂留白 |
| skills_dir | 父构造器准备的有效 skills 目录非空时传入 | 暂不追踪技能解析与安装 |
| _resolve_load_trajectory | 确定待加载的已有轨迹，存在时追加 load_trajectory 参数 | 本例假定没有待加载轨迹；解析内部不展开 |
| _validate_load_trajectory_support | 创建后检查轨迹加载支持等条件 | 本轮不展开检查与延迟报错分支 |

**留下什么，返回哪里？**

本方法正常返回 None；主要结果是更新当前 Trial 的状态。静态示意：

```text
self: SingleStepTrial
└─ agent: 工厂创建的主 Agent 对象
   ├─ session_id: <本次 trial_name>__agent
   └─ context_id: 与 self._id 相同的 UUID
```

返回 Trial.__init__ 后继续 _init_user_agent；本例 user_agent=None，然后到 _init_agent_environment 的环境入口。这里先建立 Agent 对象；Agent 的安装、执行和模型请求沿后续生命周期继续。本轮没有实际调用这些方法。

**对象创建与环境内安装的时间顺序**

当前 _init_agent 创建 Python 侧的 Agent 对象并保存配置、关联身份。它不代表目标容器里的 Agent CLI 已经安装完成。后面的环境准备由运行生命周期组织：

```text
Trial.__init__
  → _init_agent                    创建 Agent 对象（当前）
  → _init_agent_environment        创建环境对象的入口

后面队列调用 trial.run()
  → _prepare
      → _setup_agent_environment   启动并准备运行环境
      → _setup_agent
          → agent.setup(environment=...)  在环境中准备 Agent
```

上图按真实调用分段示意；初始化与 run 是不同阶段。对于当前关注的已安装型 CLI Agent，需要的安装或复用检查在其 setup 路径处理；镜像也可能预装 CLI，所以不能从当前对象初始化推断环境里一定有或一定没有它。具体安装实现仍按 Step 011 已有材料回查，不另建 helper 卡。

</details>

{{< reading-card-navigation >}}
