# 01 · Dressage Step 012：从运行配置到 Task 与 Agent 对象

[主题入口](../../README.md) · [项目进度](../../../../README.md) · [前一范围](../step-011-harbor-trial-lifecycle/05-task-flow.md) · [下一范围](../step-013-harbor-kubernetes-environment/01-scope.md)

> 状态：2026-11-13，按用户要求收束首轮创建主线阅读，停在环境创建入口。完整交接见 [本步总结](05-task-flow.md)；Harbor 依据 v0.25.0 发布版静态核对，没有运行任务、安装、模型或集群验证。

## 1. 阅读目标

**沿创建路径看清：运行安排怎样组成 TrialConfig，题目怎样读入，怎样创建选定的 Agent 对象。读到环境入口就交给 Step 013。**

## 2. 指挥官、入口条件与边界

1. **入口**：[JobPlan.build_trial_configs:140](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/job_plan.py#L140)；随后沿已读队列进入 [Trial.create:469](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L469)。本步不是重新通读 Job.run。
2. **已有输入**：JobConfig、任务来源列表；普通单步任务、user_agent=None。用 hello-world 一题、一个 Agent、一次尝试作为静态例子。
3. **停止位置**：知道 TrialConfig.task 指向哪份题目，Task 提供哪些文件与配置，Agent 对象按什么配置创建；在 Trial.__init__ 即将调用 _init_agent_environment 时交给 Step 013。
4. **不在本步展开**：实际启动环境、Agent.setup/install/run、Verifier.verify。可以指出其配置位置，但不提前阅读后期执行内部；这些是后续消费位置。

## 3. 整体位置与本步阅读

<a id="whole-flow"></a>

### 3.1 本步在 Harbor 接入主线中的位置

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

<a id="reading-navigation"></a>

### 3.2 本步骨架与阅读顺序

<a id="reading-start"></a>

沿 Step 010 的 `_run_partition` 进入。A 树读「创建 Job、保存尝试配置、交给队列」，B 树只跟其中一个队列任务，读「取题目、创建 Agent、交回 Trial」。左列编号对应下方阅读表，缩进表示实际调用归属。Harbor 侧按 v0.25.0 的普通单步路径核对，Dressage 的调用现场沿用 Step 010。

<!-- scope-trees:start -->

**A · Job 怎样生成并派发尝试配置**

```text
阅读位置        	调用树                                                      	交接说明
　　　　　　　　	_run_partition
　　　　　　　　	├─ job = await _CREATE_JOB(job_config)
[1] 创建 Job    	│  └─ _default_create_job → await Job.create(...)
[2] 初始化 Job  	│     ├─ job = cls(...) → Job.__init__                      	# 题目来源与创建材料随 config 传入
[3] 选择普通分支	│     │  ├─ self._init_trial_configs()
[4] 接回配置列表	│     │  │  └─ self._trial_configs = self._build_standard_trial_configs()
[5] 组合尝试    	│     │  │     └─ return JobPlan.build_trial_configs(...)   	# 每轮尝试为每组「题目 × Agent」生成一份 TrialConfig
　　　　　　　　	│     │  └─ … → self._init_remaining_trial_configs()        	# Job 准备待运行的配置与队列
[6] 返回 Job    	│     └─ return job                                         	# 回到 _run_partition 的创建调用
[7] 准备运行    	├─ … → await plugin.on_job_start(job)
[8] 运行 Job    	└─ result = await job.run()                                 	# 此时才开始调度待运行配置
[9] 队列交接    	   └─ await self._run_trials_with_queue(...)
　　　　　　　　	      ├─ coros = self._trial_queue.submit_batch(self._remaining_trial_configs)
　　　　　　　　	      ├─ async with asyncio.TaskGroup() as tg
　　　　　　　　	      │  └─ tasks = [tg.create_task(coro) for coro in coros]	# ★ 跟入其中一个队列协程，见 B 树
　　　　　　　　	      └─ return [t.result() for t in tasks]                 	# 等整批完成后才收集结果；详见 Step 011
```

- **A 树交出了什么**　`Job.create` 先把 Job 还给 Dressage。等 Dressage 调用 `job.run()`，队列才接到待运行的配置。
- **★ 跟入哪个 Task**　选一个 `asyncio.Task`，沿 `_run_trial` 进入 `_execute_trial_with_retries`。
- **B 树从哪里开始**　队列执行 `await Trial.create(trial_config)`。这份配置指向 `hello-world` 题目目录，并指定 `claude-code`。

**B · 一份 TrialConfig 怎样变成题目和 Agent 对象**

```text
阅读位置           	调用树                                                                 	交接说明
　　　　　　　　　 	TrialQueue._run_trial → _execute_trial_with_retries
[10] 创建一次尝试  	├─ trial = await Trial.create(trial_config)                            	# 普通单步题目，source_trial=None
[11] 读入题目      	│  ├─ task, task_download_result = await cls._load_task(config)
　　　　　　　　　 	│  │  ├─ task_id = config.task.get_task_id()
　　　　　　　　　 	│  │  ├─ download_result = (await client.download_tasks(...)).results[0]
　　　　　　　　　 	│  │  └─ return Task(task_dir=download_result.path, …), download_result	# 普通单步从目录读取 task.toml 和 instruction.md
[12] 初始化 Trial  	│  ├─ trial = SingleStepTrial(...) → SingleStepTrial.__init__          	# task.has_steps 为假
　　　　　　　　　 	│  │  ├─ super().__init__(...) → Trial.__init__                        	# 保存 config、task 与取得材料的记录
[12.1] 创建主 Agent	│  │  │  ├─ self._init_agent()
　　　　　　　　　 	│  │  │  │  └─ self.agent = AgentFactory.create_agent_from_config(...) 	# 按 config.agent 创建对象，再设置 session_id 和 context_id
　　　　　　　　　 	│  │  │  ├─ self._init_user_agent()                                    	# 本例 user_agent=None
[13] 环境入口      	│  │  │  └─ self._init_agent_environment()                             	# 本步在入口停读，内部见 Step 013
　　　　　　　　　 	│  │  └─ self._are_artifacts_collected = False                         	# 基类其余初始化完成后回到子类
　　　　　　　　　 	│  ├─ await trial._create_bridge()                                     	# 本例没有模拟用户，直接返回
　　　　　　　　　 	│  └─ return trial                                                     	# 构造完成的 Trial 交回队列
　　　　　　　　　 	├─ self._setup_hooks(trial)
　　　　　　　　　 	└─ result = await trial.run()                                          	# 后续执行沿用 Step 011
```

- **题目来自哪里**　`config.task` 给出来源，`_load_task` 交回 Harbor 的题目对象 `Task` 和材料取得记录。前面 A 树中的 `asyncio.Task` 负责调度协程。
- **评测在这里做什么**　`config.verifier.disable` 决定构造题目时是否检查评测材料。运行测试并给分发生在后续的 Verifier 阶段。
- **读到哪里停**　看到 `self.agent` 已创建，再定位 `_init_agent_environment()` 即可。初始化完成后，队列拿到 Trial，挂接回调，再调用 `trial.run()`。

<!-- scope-trees:end -->

<a id="reading-sequence"></a>

| 阅读顺序与入口 | 从哪里进入 | 读到哪里停、返回哪里 |
| --- | --- | --- |
| 1. Job.create | [本步函数卡](02-short-term-memory/functions/harbor/job.py/Job.create.md) | 从创建主干读到 job = cls(...)；进入第 2 张 Job.__init__ 卡；初始化结束后才回到当前构造调用。 |
| 2. Job.__init__ | [本步函数卡](02-short-term-memory/functions/harbor/job.py/Job.__init__.md) | 从保存创建材料读到 self._init_trial_configs()；进入第 3 张 _init_trial_configs 卡；返回后继续目录、记录和队列初始化。 |
| 3. Job._init_trial_configs | [本步函数卡](02-short-term-memory/functions/harbor/job.py/Job._init_trial_configs.md) | 读普通分支：右侧 _build_standard_trial_configs() 调用；进入第 4 张 _build_standard_trial_configs 卡；列表回来后，当前函数才赋值 self._trial_configs。 |
| 4. Job._build_standard_trial_configs · 补齐入口 | [本步函数卡](02-short-term-memory/functions/harbor/job.py/Job._build_standard_trial_configs.md) | 读完整短方法：从 Job 取三项数据并转交；进入第 5 张 JobPlan.build_trial_configs 卡；列表回来后本方法原样 return 给第 3 张。 |
| 5. JobPlan.build_trial_configs | [本步函数卡](02-short-term-memory/functions/harbor/job_plan.py/JobPlan.build_trial_configs.md) | 读组合逻辑 · 看具体 TrialConfig 例子；先返回第 4 张的 return → 第 3 张保存列表 → 第 2 张完成初始化。 |
| 6. 回到 Job.create，取得 Job | [本步函数卡](02-short-term-memory/functions/harbor/job.py/Job.create.md) | 回看 Job.create 的 return job；回到 Step 010 的创建调用，让 job 接住对象，接着找第 7 项运行位置。 |
| <a id="job-to-trial-route"></a>7. 回到 _run_partition · 回看 | [Step 010 · _run_partition 函数卡](../step-010-harbor-rollout-entry/02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/_run_partition.md) | 回看 Step 010 第 3 段：只定位 result = await job.run()；进入第 8 项 Job.run 的队列等待位置。 |
| 8. Job.run · 回看 | [本步函数卡](02-short-term-memory/functions/harbor/job.py/Job.run.md) | 回看第 2 段：await self._run_trials_with_queue(...)；进入第 9 项：协程到 Task 的执行交接。 |
| 9. 队列内的 Task · 已回看 | [本步函数卡](02-short-term-memory/functions/harbor/job.py/Job._run_trials_with_queue.md) | 回看第 [2] 段：coro 对应 _run_trial，create_task 创建任务，组退出时等待；从 Trial.create 调用处返回本步第 10 张创建卡。 |
| 10. Trial.create · 已接回构造处 | [本步函数卡](02-short-term-memory/functions/harbor/trial/trial.py/Trial.create.md) | 恢复调用来路 → 读取得题目并构造 Trial 的主干；从 task, task_download_result = await cls._load_task(config) 进入第 11 张卡。 |
| 11. Trial._load_task · 已讨论 | [本步函数卡](02-short-term-memory/functions/harbor/trial/trial.py/Trial._load_task.md) | 看来源标识、材料目录与两个返回项；返回第 10 项的 task.has_steps 与具体 Trial 构造。 |
| 12. SingleStepTrial 初始化 · 已接清主干 | [SingleStepTrial.__init__](02-short-term-memory/functions/harbor/trial/single_step.py/SingleStepTrial.__init__.md) → [Trial.__init__](02-short-term-memory/functions/harbor/trial/trial.py/Trial.__init__.md) | 从 Trial.create 的构造处进入：单步约束 → 基类保存材料、准备身份与共用组件 → 返回子类设置产物收集标记；从 _init_agent 进入第 12.1 项，环境入口交给第 13 项。 |
| 12.1. Trial._init_agent · 已读创建主干 | [本步函数卡](02-short-term-memory/functions/harbor/trial/trial.py/Trial._init_agent.md) | 看附加参数准备 → 工厂创建并保存 self.agent → 设置 session/context 身份；工厂内部暂作接口，读完返回 Trial.__init__ 的 _init_user_agent，再到第 13 项。 |
| <a id="current-reading"></a>13. 到达环境入口 · 本轮停止处 | [调用方 Trial.__init__ 卡片](02-short-term-memory/functions/harbor/trial/trial.py/Trial.__init__.md) | 已定位 _init_agent_environment 调用；本步到此停止，环境对象创建内部与实际启动交给 Step 013，尚未展开。 |

2026-11-12 补齐第 4 张卡与第 5 项显式入口，原来 4A–4C 的回看改为连续编号 7–9，避免“第几项”和字母编号混淆。已有 Trial.create 记录保留，导航修补不重置已读记录；后面尚未阅读的函数不提前建卡。

**最小前置**：回看 JobPlan 卡的配置例子：区分任务来源与题目文件配置。两类 TaskConfig 的源码出处留在卡片中，本节不直接跳到网络源码。

**本步留下什么**：能从一份 TrialConfig 指出“题目从哪里来、Agent 选谁、环境和验证要求从哪里取得”。安装、执行和评分代码不是完成此目标的前提。

**本轮收束**：创建主线与已表达的认识见 [05-task-flow.md](05-task-flow.md)。后续建议沿 Trial.__init__ 的 _init_agent_environment 进入 Step 013；该步尚未开始，实际进入时再继承与补卡。


<details>
<summary>源码版本、历史与验证边界</summary>

- Harbor 使用发布提交 fdba28fc411e47e8765420a1a063b4918fce3def（v0.25.0），本轮按本地 git show 定位相关符号；本地 main 与发布标签有差异，不混用。
- Dressage 源码仍为 3e3142fe8ea07e4504c3b20a936a4c201a3de44c，依赖和运行时门禁仍限定 Harbor 0.18。本文建立接口阅读路线，不表示已经完成升级；具体适配与验证见既有兼容性记录。
- 既有 Agent Sandbox 与 slime_api_data_collecting 的能力按原记录和当前实际分支核对；已有代码、接口声明与真实运行证据分别登记。
- [调整前 scope](references/history/2026-11-12-before-call-order-scope.md)完整保留。本次只改 scope 与导航，不将未读函数提前建卡或标为掌握。

</details>
