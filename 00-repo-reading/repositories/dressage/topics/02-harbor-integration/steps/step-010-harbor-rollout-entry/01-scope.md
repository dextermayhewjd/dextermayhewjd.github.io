# 01 · Dressage Step 010：找到 Slime 与 Harbor 的批量交接入口

[主题入口](../../README.md) · [项目进度](../../../../README.md) · [整体规划](../../../../references/topics-and-step-scopes-after-step006.md) · [前一范围](../../../01-native-agent-rollout/steps/step-009-rollout-cleanup/01-scope.md) · [后一范围](../step-011-harbor-trial-lifecycle/01-scope.md)

> 状态：2026-11-11 用户确认本步主线阅读结束。数据源、分区、Job/插件与结果返回的必要交接已补读；未将全部辅助函数、异常或运行验证计为完成。接续 Step 011 已有 Trial.run 入口。

## 1. 阅读目标

**看清一批任务怎样从 Slime 交给 Dressage，再由 Dressage 创建并运行 Harbor Job。**

## 2. 指挥官、入口条件与边界

1. **指挥官与入口**：[generate_rollout_harbor_sync](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/rollout.py#L1257) 是外层入口；内部以 _run_harbor_rollout 组织批次，_run_round 负责本轮分区和调度，_run_partition 组织一次 Harbor Job。
2. **进入前已有**：已有原生 generate 的整体背景。当前只选 evaluation=False、配置有效的一批任务，输入包括 args、rollout_id、HarborDataSource；不把单条 Sample 回调误作整批入口。 数据源的配置、spec 与运行指纹来源作为本步前置回查，入口见下方 3.2。
3. **停止位置**：接清 pending → 分区 → Job/插件 → 各组 outcomes → Sample 组与 metrics。job.run 内部的 Trial 生命周期交给 Step 011；结果字段的详细转换留到 Step 015。
4. **本轮不展开**：不重读 Slime 训练主循环，不展开所有批次重试、数据源持久化或权重校验规则。

## 3. 整体位置与本步阅读

<a id="whole-flow"></a>

### 3.1 本步在 Harbor 接入主线中的位置

沿用 Step 011 的整体调用树。★ 标出本步阅读位置，编号对应 3.2。同一行的 ③、⑥、⑦ 分别定位批次准备、接回结果和恢复顺序。

**进入前**　① [选择训练入口](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/examples/harbor/run_harbor_training_qwen3.5_4b.sh#L67)。训练脚本用 `--rollout-function-path` 选定下方的批量入口。

```text
阅读位置  	阶段　　              	调用树                                              	公共交接说明
★ ②       	Slime 发起 rollout　　	generate_rollout_harbor_sync                     	# Slime 从配置的入口发起一批任务。
★ ③ ⑥ ⑦   	Dressage 组织批次     	├─ _run_harbor_rollout                           	# 组织整批工作，接回各轮结果，恢复样本组顺序。
★ ④ ⑤     	　　　　              	│  ├─ _run_round → _run_partition                	# 按运行配置分区，每个分区运行一个 Harbor Job。
          	　　　　              	│  │  ├─ await plugin.on_job_start(job)          	# Job 运行前，插件挂接路由与生命周期回调。
★ ⑤       	Harbor 执行任务       	│  │  ├─ result = await job.run()                	# Dressage 在这里等待该分区的 JobResult。
          	　　　　              	│  │  │  ├─ _run_trials_with_queue               	# 将待运行配置交给队列，等待各次尝试的结果。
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
★ ⑤       	Dressage 交回样本     	│  │  ├─ await plugin.on_job_end(result)         	# job.run() 已返回，插件收到整个 Job 的结果。
          	　　　　              	│  │  └─ … → _bundle_samples(...)                	# 将尝试的轨迹转换为训练样本。
★ ⑦       	　　　　              	│  └─ return ordered, metrics                    	# 排好序的样本组与指标交回批量入口。
★ ⑧       	　　　　              	└─ return RolloutFnTrainOutput(...)              	# Slime 接回整批样本组与指标。
```

010 的 Dressage 调用方按固定提交 `3e3142f` 阅读，依赖 Harbor `0.18.0`。图中 `job.run()` 内部沿用 011 在 Harbor `0.25.0` 上核对的生命周期节点。

<a id="reading-navigation"></a>

### 3.2 本步骨架与阅读顺序

**当前接续：** 2026-11-11 已接清父函数第 5、6 段，回到第 8 项批次出口：ordered 与 metrics 返回外层训练包装。本轮主线可收束，未把所有辅助实现和异常分支列为已读。

**前置回查：** [HarborDataSource.__init__ 函数卡](02-short-term-memory/functions/dressage/integrations/harbor/data_source.py/HarborDataSource.__init__.md#data-source-precondition)。数据源在进入 rollout 前已创建，读清配置与规格来源后回到父函数第 1 段；具体说明集中在函数卡。

下图为教学裁剪，编号对应下方阅读表。缩进表示调用归属；第 6、7 项是子调用返回后，父函数继续执行的部分。

<!-- scope-trees:start -->

```text
阅读位置               	调用骨架                                                             	交接说明

① 选择入口             	--rollout-function-path                                              	# 训练脚本选定下方的批量入口

② 进入批量入口         	generate_rollout_harbor_sync
③ 进入批次父函数       	├─ groups, metrics = run(_run_harbor_rollout(...))
　　　　　　　　　　　 	│  ├─ … → _read_proxy_capabilities(...)                              	# 检查 Proxy 能力，随后取得 Gateway runtime
　　　　　　　　　　　 	│  ├─ source_groups = data_source.get_samples(target)                	# 取得本批的 Sample 模板组
　　　　　　　　　　　 	│  ├─ work = _resolve_work(data_source, source_groups)               	# 把模板组对到可运行的工作项
　　　　　　　　　　　 	│  ├─ pending = list(work)
　　　　　　　　　　　 	│  ├─ while pending
④ 进入本轮调度         	│  │  ├─ outcomes = await _run_round(...)
　　　　　　　　　　　 	│  │  │  ├─ partitions = _partition_work(pending)
　　　　　　　　　　　 	│  │  │  ├─ nested = await asyncio.gather(...)                       	# 等本轮各分区完成
⑤ 跟入其中一个分区     	│  │  │  │  └─ run_partition(...) → _run_partition(...)
　　　　　　　　　　　 	│  │  │  │     ├─ job = await _CREATE_JOB(job_config)
　　　　　　　　　　　 	│  │  │  │     ├─ templates, bindings = _assign_partition_trials(...)
　　　　　　　　　　　 	│  │  │  │     ├─ plugin = _PLUGIN_FACTORY(...)
　　　　　　　　　　　 	│  │  │  │     ├─ await plugin.on_job_start(job)
　　　　　　　　　　　 	│  │  │  │     ├─ result = await job.run()                           	# ← 从此行可进入 Step 011
　　　　　　　　　　　 	│  │  │  │     ├─ await plugin.on_job_end(result)
　　　　　　　　　　　 	│  │  │  │     └─ … → return 本分区的组结果                          	# 已按分区内原位置归组
　　　　　　　　　　　 	│  │  │  └─ return 展平后的 outcomes                                 	# 各分区结果合为本轮的一份列表
⑥ 回到③，接回本轮结果  	│  │  └─ outcomes → completed / next_pending                         	# 成功组按位置保存，可重试组留在本批
　　　　　　　　　　　 	│  ├─ …                                                              	# 处理失败组
⑦ 仍在③，恢复顺序并验收	│  ├─ ordered = [completed[position] …]                              	# 恢复输入顺序，检查批次并汇总指标
　　　　　　　　　　　 	│  └─ return ordered, metrics                                        	# 回到外层入口，赋给 groups 和 metrics
⑧ 回到②，交回 Slime    	└─ return RolloutFnTrainOutput(samples=groups,
　　　　　　　　　　　 	                               metrics=metrics)
```

③ 按需回查模板来源：`HarborDataSource.__init__` 准备数据源配置，`HarborDataSource.get_samples` 通过 `HarborDataSource._sample_group` 组装模板组。

<!-- scope-trees:end -->

<a id="reading-sequence"></a>

| 阅读顺序与入口 | 从哪里进入 | 读到哪里停、返回哪里 |
| --- | --- | --- |
| 前置：数据源与规格来源 | [HarborDataSource.__init__](02-short-term-memory/functions/dressage/integrations/harbor/data_source.py/HarborDataSource.__init__.md#data-source-precondition) | 看 __init__ 的两份配置、_build_registry 的 spec/指纹和 _spec_by_id；返回第 3 项父函数读取 integration_config 的位置。 |
| ① 选择入口 | [训练脚本](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/examples/harbor/run_harbor_training_qwen3.5_4b.sh#L67) | 定位第 67 行的 --rollout-function-path，然后看②的入口。 |
| ② 进入批量入口 | [等待本批返回](02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/generate_rollout_harbor_sync.md#batch-call) | 看 run(...) 调用 _run_harbor_rollout，进入③；外层的返回留到⑧。 |
| ③ 进入批次父函数 | [准备运行条件与模板组](02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/_run_harbor_rollout.md#prepare-runtime) | 读第 1–2 段，从配置与 Gateway 到 source_groups、work；在 while pending 中转到④。 |
| ④ 进入本轮调度 | [按运行配置分区](02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/_run_round.md#partition-pending) | 从 _partition_work(pending) 进入本轮分区，选其中一个分区跟到⑤。 |
| ⑤ 跟入其中一个分区 | [创建 Job](02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/_run_partition.md#create-job) | 从创建 Job 读到挂接插件、等待 job.run() 与分区返回；整轮 outcomes 回到⑥。 |
| ⑥ 回到③，接回本轮结果 | [接回结果，形成下一轮名单](02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/_run_harbor_rollout.md#receive-outcomes) | 从 await _run_round(...) 返回之后继续，看 completed 和 next_pending 如何更新。 |
| ⑦ 仍在③，恢复顺序并验收 | [恢复原顺序，检查可训练结果](02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/_run_harbor_rollout.md#restore-order) | 从第 4 段的 ordered 读到第 6 段返回 ordered, metrics，回到外层⑧。 |
| <a id="current-reading"></a>⑧ 回到②，交回 Slime | [包装训练输出](02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/generate_rollout_harbor_sync.md#batch-return) | 定位 return RolloutFnTrainOutput(...)，Slime 接收本批样本组和指标。 |

最小边界：_run_harbor_rollout 要求 HarborDataSource 处于 training 模式，并校验 Proxy 能力。不能把 API-only Job 的成功当成训练 hook 已经兼容。

**读后接续**：本步补读后接回 [Step 011 的 Trial.run](../step-011-harbor-trial-lifecycle/01-scope.md#reading-navigation)。保留此前初读事实，不重复开启一个新步骤。

<details>
<summary>源码版本与准备状态</summary>

- Dressage 固定提交：3e3142fe8ea07e4504c3b20a936a4c201a3de44c；本轮通过本地源码定位入口、调用与返回边界。
- Harbor 使用 0.18.0 / 527d50deb63a5d279e8c20593c18a2cbc7f61f9e；沿用[前次固定版本证据](../../../../references/agent-sandbox-harbor-integration-evidence.json)。本轮未找到此前临时 Harbor 源码，也未重新下载，正式逐函数阅读时先恢复并核对该版本。
- 现有项目参考 /home/fredkeira/projects/slime_api_data_collecting，登记提交 151db30d1f4533773948695f4033ebe4353521d8；接口匹配以实际分支行为为准。
- [适配研究与版本差异](../../../../references/agent-sandbox-harbor-integration-research.md)保留来源。相关外部文档示例不自动证明当前版本可导入或可运行。
- 本步已开始外层入口的静态阅读。未执行 Harbor、模型、Kubernetes 或训练实验，批次/Job 内部不视为已读。

</details>
