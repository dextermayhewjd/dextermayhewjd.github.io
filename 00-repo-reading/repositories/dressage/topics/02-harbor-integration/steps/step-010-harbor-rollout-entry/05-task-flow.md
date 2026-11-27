# 05 · Step 010：从批量 rollout 入口定位 Harbor 执行

> 最终收束（2026-11-11）：用户确认 Step 010 主线结束。首次总结之后，又补读了数据源配置/spec 来源、模板组到工作项、按指纹分区、Job 配置与插件交接、结果归组、重试及批次返回；记录见[函数索引](02-short-term-memory/overview.md)。最终得到 Sample 组与 metrics，训练路径由外层包装交回 Slime。第 2 节调用树对应 Scope 3.2，第 4 节保留首次收束时的阅读边界。全部异常与内部算法仍未通读，未运行集群或训练实验。

> Slime 反复发起批次请求；Dressage 数据源提供 Harbor 任务模板，批次函数组织执行与结果检查；下游创建 Harbor Job、挂接插件，最终将样本组与指标交回外层。

[本步 scope](01-scope.md) · [函数记录](02-short-term-memory/overview.md) · [形成过程](04-flow.md#transition-step011)

## 1. 本步位置

当前路径是 Slime 的批量 rollout hook，不是此前原生单任务 blackbox_dispatch.generate。任务来源由 Harbor JobConfig 指定，通过 Dressage HarborDataSource 取得本批模板组。

## 2. 已读主干与下游交接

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

①–⑧ 对应 [Scope 3.2 的阅读顺序](01-scope.md#reading-sequence)。⑤ 在分区内等待 Harbor Job 返回，⑥ 回到批次循环接收各组结果，⑧ 由外层入口把样本组和指标交回 Slime。

进入：[批量入口卡](02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/generate_rollout_harbor_sync.md)；[批次父函数卡](02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/_run_harbor_rollout.md)。

## 3. 本步结果与边界

ordered 保留 Sample 组结构，metrics 保存统计。训练返回由外层包装为 RolloutFnTrainOutput；evaluation 分支使用相应评估返回。有效组不等于高分组，权重版本检查不等于更新模型权重。

Slime 外层决定何时发起下一批；本函数内部的 pending 管理本批重试或替换后的工作，不能把两种循环混为一谈。

## 4. 本轮收束与下一步

2026-11-10 用户要求折叠第 3 段并开始 Step 011。本轮在批次父流程与 Job/插件最小交接层次收束，以下留作按需回查：Gateway 内部、数据源细节、容量调度、_run_partition 的完整结果合并与失败处理。未运行训练、Job 或集群。

下一步从 Harbor 的 Trial.run 看一次任务尝试。它位于 Job 的调度之下，不是 _run_round 函数体内的一个代码分段。

<details>
<summary>源码与验证</summary>

Dressage 固定版本 3e3142fe8ea07e4504c3b20a936a4c201a3de44c；rollout.py:1026–1277、675 起、903 起。Slime 批次循环按子模块 aaf5c209 核对；Harbor 采用 0.18.0 固定提交 527d50deb63a5d279e8c20593c18a2cbc7f61f9e。均为静态阅读，不作端到端兼容验证结论。

</details>
