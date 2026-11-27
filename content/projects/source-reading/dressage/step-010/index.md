---
title: "010 · 找到 Slime 与 Harbor 的批量交接入口"
weight: 11
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

**看清一批任务怎样从 Slime 交给 Dressage，再由 Dressage 创建并运行 Harbor Job。**

### 2. 指挥官、入口条件与边界

1. **指挥官与入口**：[generate_rollout_harbor_sync](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/rollout.py#L1257) 是外层入口；内部以 _run_harbor_rollout 组织批次，_run_round 负责本轮分区和调度，_run_partition 组织一次 Harbor Job。
2. **进入前已有**：已有原生 generate 的整体背景。当前只选 evaluation=False、配置有效的一批任务，输入包括 args、rollout_id、HarborDataSource；不把单条 Sample 回调误作整批入口。 数据源的配置、spec 与运行指纹来源作为本步前置回查，入口见下方 3.2。
3. **停止位置**：接清 pending → 分区 → Job/插件 → 各组 outcomes → Sample 组与 metrics。job.run 内部的 Trial 生命周期交给 Step 011；结果字段的详细转换留到 Step 015。
4. **本轮不展开**：不重读 Slime 训练主循环，不展开所有批次重试、数据源持久化或权重校验规则。

### 3. 整体位置与本步阅读

#### 3.1 本步在 Harbor 接入主线中的位置

沿用 Step 011 的整体调用树。★ 标出本步阅读位置，编号对应 3.2。同一行的 ③、⑥、⑦ 分别定位批次准备、接回结果和恢复顺序。

<p data-scope-entry>进入前　<a href="https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/examples/harbor/run_harbor_training_qwen3.5_4b.sh#L67">① 选择训练入口</a>。训练脚本用 <code>--rollout-function-path</code> 选定下方的批量入口。</p>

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

#### 3.2 本步骨架与阅读顺序

**当前接续：** 2026-11-11 已接清父函数第 5、6 段，回到第 8 项批次出口：ordered 与 metrics 返回外层训练包装。本轮主线可收束，未把所有辅助实现和异常分支列为已读。

**前置回查：** [HarborDataSource.__init__ 函数卡](#card-harbordatasource-__init__)。数据源在进入 rollout 前已创建，读清配置与规格来源后回到父函数第 1 段；具体说明集中在函数卡。

下图为教学裁剪，编号对应下方阅读表。缩进表示调用归属；第 6、7 项是子调用返回后，父函数继续执行的部分。

{{< reading-scope-handoffs "dressage/topics/02-harbor-integration/steps/step-010-harbor-rollout-entry" >}}

| 阅读顺序与入口 | 从哪里进入 | 读到哪里停、返回哪里 |
| --- | --- | --- |
| 前置：数据源与规格来源 | [HarborDataSource.__init__](#card-harbordatasource-__init__) | 看 __init__ 的两份配置、_build_registry 的 spec/指纹和 _spec_by_id；返回第 3 项父函数读取 integration_config 的位置。 |
| ① 选择入口 | [训练脚本](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/examples/harbor/run_harbor_training_qwen3.5_4b.sh#L67) | 定位第 67 行的 --rollout-function-path，然后看②的入口。 |
| ② 进入批量入口 | [等待本批返回](#card-harbor-batch-call) | 看 run(...) 调用 _run_harbor_rollout，进入③；外层的返回留到⑧。 |
| ③ 进入批次父函数 | [准备运行条件与模板组](#card-harbor-batch-prepare) | 读第 1–2 段，从配置与 Gateway 到 source_groups、work；在 while pending 中转到④。 |
| ④ 进入本轮调度 | [按运行配置分区](#card-harbor-round-partition) | 从 _partition_work(pending) 进入本轮分区，选其中一个分区跟到⑤。 |
| ⑤ 跟入其中一个分区 | [创建 Job](#card-harbor-partition-create) | 从创建 Job 读到挂接插件、等待 job.run() 与分区返回；整轮 outcomes 回到⑥。 |
| ⑥ 回到③，接回本轮结果 | [接回结果，形成下一轮名单](#card-harbor-batch-receive) | 从 await _run_round(...) 返回之后继续，看 completed 和 next_pending 如何更新。 |
| ⑦ 仍在③，恢复顺序并验收 | [恢复原顺序，检查可训练结果](#card-harbor-batch-order) | 从第 4 段的 ordered 读到第 6 段返回 ordered, metrics，回到外层⑧。 |
| ⑧ 回到②，交回 Slime | [包装训练输出](#card-harbor-batch-return) | 定位 return RolloutFnTrainOutput(...)，Slime 接收本批样本组和指标。 |

最小边界：_run_harbor_rollout 要求 HarborDataSource 处于 training 模式，并校验 Proxy 能力。不能把 API-only Job 的成功当成训练 hook 已经兼容。

**读后接续**：本步补读后接回 [Step 011 的 Trial.run](/projects/source-reading/dressage/step-011/)。保留此前初读事实，不重复开启一个新步骤。

{{< step-reading-panes stage="generate_rollout_harbor_sync" tables="0" scopeColumns="true" readingPositions="true" scopeHandoffs="dressage/topics/02-harbor-integration/steps/step-010-harbor-rollout-entry" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-generate_rollout_harbor_sync"><code>generate_rollout_harbor_sync</code></summary>

[`dressage/integrations/harbor/rollout.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/rollout.py#L1257)

**使用场合**　训练脚本将本函数配置为 rollout-function-path，由它组织本轮 Harbor rollout 批次。

**具体内容**　把参数和数据源交给异步 _run_harbor_rollout，等待 groups、metrics；根据 evaluation 和运行环境，返回训练输出、评估输出或兼容的裸 groups。

**本场景的输入与输出**

**1. 先区分新旧入口的层级**

此前 blackbox_dispatch.generate 用作单次任务的 custom-generate-function；当前示例用 rollout-function-path 指向本函数，接管的是一轮批量 rollout。它不是要求每个 Harbor Trial 再跑一遍旧的 Paddock/BlackboxServer generate。

| 输入 | 当前先理解成什么 |
| --- | --- |
| args | 本轮训练/rollout 配置 |
| rollout_id | 当前批次轮次编号 |
| data_buffer | 外层传来的数据源对象；传到 _run_harbor_rollout 后形参叫 data_source，当前要求 HarborDataSource training 模式 |
| evaluation | 本轮先选 False，走训练返回分支 |

完整函数，只添加中文注释：

```python
def generate_rollout_harbor_sync(
    args: Any,
    rollout_id: int,
    data_buffer: Any,
    evaluation: bool = False,
) -> Any:
    """Run one strict Harbor rollout batch and return slime's public output."""

    # 交给异步批次流程；run 等它完成，接住两份结果。
    groups, metrics = run(
        _run_harbor_rollout(
            args,
            rollout_id,
            data_buffer,
            evaluation=evaluation,
        )
    )
    if evaluation:
        return _eval_output(groups, metrics)  # 评估路径本轮仅定位。
    if RolloutFnTrainOutput is None:
        return groups  # 兼容返回，不当作完整训练集成已验证。
    return RolloutFnTrainOutput(samples=groups, metrics=metrics)
```

**2. 本轮只看一次交接**

<strong id="card-harbor-batch-call" tabindex="-1">② 调用批次父函数，等待本批返回</strong>

```python
groups, metrics = run(_run_harbor_rollout(...))
```

<strong id="card-harbor-batch-return" tabindex="-1">⑧ 接住 groups、metrics，包装训练输出</strong>

```python
return RolloutFnTrainOutput(samples=groups, metrics=metrics)
```

groups 是 Sample 分组列表，metrics 是统计指标。单组如何组织、多段如何归组，后续按批次组织与结果转换入口看；当前不把每组直接等同于单个 Sample。

run 正常由 slime.utils.async_utils 导入；缺少相关导入时本文件定义 asyncio.run 兼容实现。这里先按“同步等待异步工作返回”理解，不重读已知异步工具内部。

本函数自己没有创建 Sandbox/Job，也不直接填 tokens；具体批次动作从 _run_harbor_rollout 展开。读到当前两个返回值与返回包装清楚即可，本轮已接续 _run_harbor_rollout 的取组段。

**外层批次与任务来源：放回入口层理解**

| 层次 | 负责什么 |
| --- | --- |
| Slime train 外层循环 | 按 rollout_id 反复调用 rollout hook，每次请求一批结果 |
| Dressage HarborDataSource | 读取 Harbor JobConfig，组织其任务/Agent 规格并按游标提供模板组 |
| _run_harbor_rollout | 组织当前这一批工作，处理各组结果与后续重试 |
| Harbor Job/Trial | 执行具体任务、Agent 和评测 |

```python
# Dressage 固定子模块 Slime aaf5c209 的 train.py:49–53，节选。
for rollout_id in range(args.start_rollout_id, args.num_rollout):
    # ... 可选评估。
    rollout_data_ref = ray.get(rollout_manager.generate.remote(rollout_id))
    # ... 本批训练、权重更新，再继续下一批。
```

Slime 控制何时要下一批，不因此成为题目来源；任务来自 Harbor JobConfig 指定的任务集/本地任务。管理器保留同一个 HarborDataSource，其 get_samples 推进游标，按配置打乱并在耗尽后循环。num_rollout 控制外层 rollout 轮数，rollout_batch_size 控制每批训练取组目标。

每次进入 _run_harbor_rollout 都重新建立本批 pending/completed/final_errors；内部 execution_round/group_retry 不改变本批 rollout_id。

来源：[Slime train.py:49](https://github.com/THUDM/slime/blob/aaf5c2092b01219fa0d5c2d323741d409086ca32/train.py#L49)、[RolloutManager hook 调用:647](https://github.com/THUDM/slime/blob/aaf5c2092b01219fa0d5c2d323741d409086ca32/slime/ray/rollout.py#L647)、HarborDataSource.get_samples:277 与 _next_training_spec:467。这里保留之前回查所得背景，不新增 Slime 阅读步骤。

</details>

<details>
<summary id="card-_run_harbor_rollout"><code>_run_harbor_rollout</code></summary>

[`dressage/integrations/harbor/rollout.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/rollout.py#L1026)

**使用场合**　同步入口将配置、当前 rollout_id 和数据源交进来，要求完成本轮批量执行。当前选择 evaluation=False。

**具体内容**　检查配置与 Proxy 能力、准备 Gateway 运行环境；从数据源取组并解析为工作项；组织执行轮次及失败策略；按原位置收拢 Sample 组，检查可训练性和权重版本，返回组列表与统计。

**本场景的输入与输出**

**输入**：args 提供本轮配置，rollout_id 标识批次，data_source 是上层传来的 data_buffer，当前具有有效的 Harbor training 配置；本次沿 evaluation=False 读取训练组。

**输出**：正常返回 `(ordered, metrics)`。ordered 是按原始工作位置排列的 Sample 组列表，metrics 是整批统计；外层接到 groups、metrics 后再包装返回。没有工作项时可返回空组与摘要，合同不满足或失败策略要求中止时可抛错。

**本函数的局部骨架**

下面的 [1]–[6] 只对应本卡内部段落，不是六个新函数或六张卡。重试与替换都发生在 [3] 的批次循环里。

```python
_run_harbor_rollout
├─ [1] 准备运行条件
│    ├─ _read_proxy_capabilities(...)
│    └─ _ensure_root_gateway_lease(...)
├─ [2] 取组并解析工作
│    ├─ data_source.get_samples(target)
│    └─ _resolve_work(data_source, source_groups)
├─ [3] 执行轮次并处理各组结果
│    ├─ pending = list(work)
│    └─ while pending
│         ├─ await _run_round(...)  # 子函数返回 outcomes 后仍回到本段。
│         ├─ 更新 completed / final_errors / next_pending
│         └─ 按策略重试或替换，再决定是否继续循环
├─ [4] 按原位置收拢结果，检查可训练组
├─ [5] 检查权重版本，登记批次状态
└─ [6] 汇总 metrics，返回 ordered, metrics
```

**卡内阅读导航**

| 段落 | 源码范围 | 本段交接 | 读完接哪里 |
| --- | --- | --- | --- |
| 1. 准备运行条件 | 1033–1048 | 配置 → Proxy 能力、期望版本、Gateway runtime | 第 2 段取组 |
| 2. 取组与工作整理 | 1050–1071 | target → source_groups → work | 第 3 段初始化 pending |
| 3. 执行与结果处理 | 1073–1164 | pending → outcomes → completed / 后续工作 | 循环结束后第 4 段 |
| 4. 恢复顺序与有效性检查 | 1165–1178 | completed → ordered、live_groups | 第 5 段版本检查 |
| 5. 版本与批次状态 | 1180–1198 | ordered 中的版本 → 校验、数据源状态 | 第 6 段统计 |
| 6. 指标与返回 | 1200–1224 | ordered → metrics；返回二元组 | 外层 groups、metrics 赋值处 |

<strong id="card-harbor-batch-prepare" tabindex="-1">③ 准备运行条件</strong>

```python
capabilities = await _read_proxy_capabilities(config)
_validate_proxy_capabilities(args, config, capabilities)
# 省略期望权重版本的计算。
runtime, _root_lease = await _ensure_root_gateway_lease(config)
```

**2. 取得本轮任务组，再整理成工作项**

```python
# 训练路径。省略批量大小检查和空批次分支。
source_groups = data_source.get_samples(target)
work = _resolve_work(data_source, source_groups)
pending = list(work)
```

**3. 执行轮次，收集结果并处理仍未成功的组**

<strong id="card-harbor-batch-receive" tabindex="-1">⑥ 接回结果，形成下一轮名单</strong>

`outcomes = await _run_round(...)` 已返回。父函数逐组检查结果，成功组按原位置保存在 `completed`，还可重试的工作项进入下一轮。以下节选省略路由检查、错误登记和计数。

```python
next_pending: list[_GroupWork] = []
for outcome in outcomes:
    if outcome.succeeded:
        completed[outcome.work.position] = outcome.samples or []
    else:
        # 省略错误登记。
        if group_retry < max_retries:
            next_pending.append(outcome.work)
pending = next_pending
```

**重试耗尽后的去向**

| 条件/策略 | 父函数接下来做什么 |
| --- | --- |
| 没有失败组，或不走 replace，或 evaluation=True | 退出批次执行循环，继续结果处理 |
| 训练分支 replace 且预算允许 | 再取新组，保留失败位置，加入 pending 继续执行 |
| 替换预算耗尽 | 抛错中止批次 |
| 仍有错误且策略要求 abort_batch，或评估路径配置为 replace | 抛错中止批次 |
| 其余允许保留失败的情况 | 用 _failed_group 填入对应结果位置，再进入第 4 段 |

重试继续执行原组；替换向数据源取得新组。详细条件、计数和错误文本保留在文末完整函数中。到这里才从当前批次的执行循环接到第 4 段，不重新展开整个 Slime 训练循环。

<strong id="card-harbor-batch-order" tabindex="-1">⑦ 恢复原顺序，检查可训练结果</strong>

```python
ordered = [completed[position] for position in range(len(work))]
live_groups = sum(1 for group in ordered if _group_has_trainable_tokens(group))
live_ratio = live_groups / len(ordered)
```

分区完成的先后可能不同。这一步按输入工作项的位置恢复各组顺序，再检查可训练组比例。

**5. 检查权重版本，登记批次状态**

启用单一权重版本约束时，检查本批保留样本是否恰好对应一个版本。训练时，若数据源提供 `record_batch_state`，则登记批次状态。

**6. 汇总指标，返回样本组与统计**

```python
flat = [sample for group in ordered for sample in group]
metrics: dict[str, Any] = compute_multi_segment_metrics(flat)
# 省略奖励统计和 Harbor 批次指标的追加。
return ordered, metrics
```

外层 `generate_rollout_harbor_sync` 接住这两个返回值，继续⑧。

</details>

<details>
<summary id="card-_run_round"><code>_run_round</code></summary>

[`dressage/integrations/harbor/rollout.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/rollout.py#L903)

**使用场合**　`_run_harbor_rollout` 已经准备好本轮 `pending`，需要把这些工作交给 Harbor 执行。

**具体内容**　按运行配置分区，计算每区所需路由额度；在额度允许时运行各区，等待结果并合并成一份列表。

**本场景的输入与输出**

**从父函数带进来的上下文**

| 进入时带着的问题 | 当前答案 |
| --- | --- |
| 正在做什么？ | 执行当前批次中的一轮工作。 |
| 工作在哪里？ | `pending`，里面是一组组待执行的工作。 |
| 调用后要拿到什么？ | `outcomes`，每个工作组对应的结果或错误。 |
| 谁决定是否再跑？ | 父函数 `_run_harbor_rollout`。 |

**round 是批次内部的执行轮次，不是 Agent 的一轮对话。** 第一次的 `pending` 来自全部 `work`；之后可能是待重试组，或按失败策略选出的替换工作。

父函数源码阅读节选（1050–1131 行）：省略取组、循环、其他参数及失败处理，不作为可独立运行的代码。

```python
# 父函数已取得 source_groups，先整理这批工作。
work = _resolve_work(data_source, source_groups)
pending = list(work)
execution_round = 0

# 进入本批次的执行循环后，把这一轮工作交出去。
outcomes = await _run_round(
    pending=pending,
    retry_round=execution_round,
    # 其余参数省略。
)
execution_round += 1

# 后面仍由父函数检查 outcomes：
# 成功组存入 completed；仍允许重试的组放入 next_pending。
```

**带着这一个问题进入本函数：已经给你一份 pending，你怎样把这些工作执行一遍，再交回一份 outcomes？**

<strong id="card-harbor-round-partition" tabindex="-1">④ 先看工作怎样分区（915 行）</strong>

**输入**：`pending` 是本轮待执行的 `_GroupWork` 列表。每项已经带着模板和 `spec`；本次把它传给 `_partition_work`，函数内部接收参数的名字是 `work`。

```python
partitions = _partition_work(pending)
```

运行指纹在创建 `HarborDataSource` 时写入，早于 `_run_harbor_rollout`：`HarborDataSource.__init__` 调用 [_build_registry（data_source.py:184）](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/data_source.py#L184)，后者在 [694 行](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/data_source.py#L694) 根据 Agent 配置生成 `runtime_fp`，在 [718 行](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/data_source.py#L718) 赋给 `HarborPromptSpec.runtime_fingerprint`。随后 `_resolve_work` 按 spec_id 查回这份 spec，放入 `_GroupWork.spec`；当前才从 `item.spec` 读取。

这份运行指纹根据 Agent 配置计算，用来判断哪些工作可以放进同一个临时 Job；同指纹不代表同一道题。所有有效工作都会按各自指纹归组，不是仅挑选“有指纹”的工作来运行；缺失指纹会报错。

**实际处理**：读取每项的 `item.spec.runtime_fingerprint`，把指纹相同的原工作对象放到同一个列表。下面是辅助函数的完整源码（rollout.py:413–422），在调用处读清即可，不另开卡片：

```python
def _partition_work(work: Sequence[_GroupWork]) -> list[list[_GroupWork]]:
    partitions: dict[str, list[_GroupWork]] = {}
    for item in work:
        fingerprint = str(getattr(item.spec, "runtime_fingerprint", ""))
        if not fingerprint:
            raise HarborRolloutError(
                f"Harbor spec {item.spec_id!r} has no runtime fingerprint"
            )
        partitions.setdefault(fingerprint, []).append(item)
    return list(partitions.values())
```

`setdefault(fingerprint, [])` 取得这个指纹对应的列表，没有则先建立空列表；`append(item)` 把当前工作放进去。函数内部的 `partitions` 是按指纹查找的字典，最后 `list(partitions.values())` 取出各组列表，作为返回值。

**输出**：`list[list[_GroupWork]]`。下面是数据形状示意，A、B、C 代表已有工作对象；假设 A/C 的运行指纹相同，B 不同：

```python
# 调用前：一份待执行工作列表。
pending = [A, B, C]

# 调用后：这些工作按指纹组成两组。
partitions = [[A, C], [B]]
```

A、B、C 仍是原来的工作对象，模板和 spec 都保留着；本函数不修改原 pending，也不在这里创建 Job。`partitions` 是所有分组，其中一个 `partition` 可以是 `[A, C]`。这里的分组不是 Kubernetes 分区或 Pod。

回到 `_run_round` 后，接着为各分区计算额度，并安排调用 `_run_partition`。本段读到“原工作按指纹归组”就够了。

**2. 找到工作交给谁执行（943–972 行）**

**这里的 `demand` 是当前分区需要预留的 Gateway 活跃路由额度，按该 Job 最多同时运行多少个 Trial 来计算。** 它不是 GPU 数量，也不是模型 API 调用次数或每秒请求数；同一个 Trial 运行期间可以多次请求模型。

例如，本区有 6 个 Trial、`max_active_routes=4`，则 `demand=4`。调度包装先等到 4 个额度可用，再进入 `_run_partition`；Job 配置中的 `n_concurrent_trials` 也被设为 4，并非丢弃另外两个 Trial。

先看内部包装的正常路径。下列节选省略类型标注、其他参数和异常包装；额度准备放在后面的折叠区，完整原函数保留在文末。

```python
async def run_partition(partition, demand):
    await limiter.acquire(demand)  # 等本区所需的路由额度可用。
    try:
        return await _run_partition(
            partition=partition,
            # 其余参数省略。
        )
    finally:
        await limiter.release(demand)  # 结束后归还额度。
```

- 内部 `run_partition` 负责额度和错误包装；带下划线的顶层 `_run_partition` 负责创建并运行 Job，返回该分区的组结果列表。
- **读到 `class RouteCapacity` 或 `async def run_partition`，是在建立类或函数定义；方法和协程体还没有因此运行。** 这里先认识包装，下面的 `gather` 才安排各分区协程执行。

需要展开 Job 时进入 _run_partition 函数卡。读完返回这里：先归还额度，结果交给下面的 `gather` 收集。

**3. 安排执行、收齐结果并返回（974–980 行）**

```python
# 为各分区创建协程，由 gather 安排执行并等待结果。
nested = await asyncio.gather(
    *(
        run_partition(partition, demand)
        for partition, demand in zip(partitions, demands)
    )
)
# 每区返回一份组结果列表；这里合成一份列表。
return [outcome for partition in nested for outcome in partition]
```

各协程开始后会先等待自己的额度，所以不代表所有 Job 都能同时运行。延续前面的静态例子：两个分区各自返回列表，展平后得到 `[A结果, C结果, B结果]`。

**接回父函数：outcomes 接住了什么？**

返回的是这轮各组的执行结果。父函数从 `execution_round += 1` 继续，逐组检查：成功的存入 `completed`；失败的记录错误，仍允许重试的放入 `next_pending`。随后由父函数决定继续、替换或结束，并在整批收束时恢复原始组顺序。

因此先沿这条数据线读通即可：

```text
pending → partitions → nested → outcomes
```

| 阅读交接 | 进入与返回位置 |
| --- | --- |
| 分区具体怎样运行 | 进入 _run_partition，返回内部包装，再由 gather 收齐 |
| 本轮结果接下来怎样用 | 返回 父函数第 3 段 的 outcomes 赋值之后 |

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

<strong id="card-harbor-partition-create" tabindex="-1">⑤ 创建 Job</strong>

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

<details>
<summary id="card-_assign_partition_trials"><code>_assign_partition_trials</code></summary>

[`dressage/integrations/harbor/rollout.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/rollout.py#L581)

**使用场合**　父函数已用当前 `partition` 创建 Harbor `job`，现在需要把 Job 计划中的每个 Trial 对回原始模板和任务身份。

**具体内容**　给 Trial 指定名称并取得计划；按任务序号找到工作、按尝试序号找到模板，建立 `templates`、`bindings` 两个字典。

**本场景的输入与输出**

**进入时**，Job 已有要执行的任务与尝试安排；`partition` 仍保留原始工作及 Sample 模板。这里连接这两份信息，不执行 Trial。

| 输入 | 此处用来做什么 |
| --- | --- |
| `job` | 取得其中的 Trial 计划，并为 Trial 配置设置名称 |
| `partition` | 按计划中的序号找回原工作、组内模板和任务身份 |
| `rollout_id`、`retry_round` | 参与生成 Trial 名称，区分批次和执行轮次 |
| `expected_weight_version` | 写入绑定，告诉插件期望的权重版本；可以为 None |

**这里的 template 就是之前 get_samples 创建的 Sample 对象，在此用作结果转换的基础；它不是一种新对象类型。** `templates` 只新建查找字典，不重新创建这些 Sample。`bindings` 是查询字典：键为 Trial 名称，值为一条新建的 `TrialBinding` 身份记录，记录 instance_id、attempt_ordinal 和 expected_weight_version，交给插件使用。

**输出为二元组 `(templates, bindings)`，两个元素都是字典**，使用同一个 `trial_name` 作为键。`templates` 指向已有 Sample 模板，不是新生成的训练结果；`bindings` 保存 `TrialBinding`。本函数还会通过辅助调用更新 Job 中的 Trial 名称。

**先沿这一段连续主线读**

正常路径节选：暂时省略名称回调 `name` 的实现及越界检查；它们完整保留在文末。`plan` 中每个 `entry` 是一条计划记录，不是执行结果。

```python
# 1. 给 Job 中的 Trial 指定名称，取得带名称的执行计划。
plan = assign_trial_names(job, name)
templates: dict[str, Any] = {}
bindings: dict[str, TrialBinding] = {}

for entry in plan:
    # 2. 先找到哪项工作，再找到这项工作中哪次尝试的模板。
    item = partition[entry.task_index]
    templates[entry.trial_name] = item.templates[entry.attempt_index]

    # 3. 用同一个 Trial 名称，记住任务身份和尝试序号。
    bindings[entry.trial_name] = TrialBinding(
        instance_id=item.instance_id,
        attempt_ordinal=entry.attempt_index,
        expected_weight_version=expected_weight_version,
    )

return templates, bindings
```

这里最关键的是两个索引：

- `entry.task_index`：这是 partition 中的哪项工作？
- `entry.attempt_index`：这是该工作中的第几次尝试，对应哪个模板？

**用已有的 A、B 例子跟一条记录**

静态示意：partition 中第 0 项是题目 A 的工作，第 1 项是题目 B 的工作，每题有一份模板。先观察 Job 计划中 B 的那条记录：`task_index=1`、`attempt_index=0`。

| 源码动作 | 本例发生什么 |
| --- | --- |
| `item = partition[1]` | 找到题目 B 的工作记录 |
| `item.templates[0]` | 取出 B 的第一份原始 Sample 模板 |
| `templates[entry.trial_name] = ...` | 将 B 的 Trial 名称关联到这份模板 |
| `bindings[entry.trial_name] = TrialBinding(...)` | 将同一名称关联到 B 的 instance_id、尝试序号 0 和期望版本 |

A 的计划记录也按同样方式处理。最终两个字典均包含 A、B 的条目。Trial 名称由代码生成，这里不假定名称就是字符串 A 或 B；序号从 0 开始。

**返回父函数时停在哪里**

回到 _run_partition 的接收位置，两个局部变量已得到值：

- `templates` 暂存在父函数中，等 Job 执行结束后，与轨迹 bundle 一起用于 Sample 转换。
- `bindings` 随后通过 `trial_bindings=bindings` 交给插件。

**本次读到这两个字典建立完成就停。** 父函数下一项是 `reward_key` 和 `HarborArtifactStore(...)`；此处尚未执行 Job，也没有新的模型输出。

</details>

<details>
<summary id="card-harbordatasource-get_samples"><code>HarborDataSource.get_samples</code></summary>

[`dressage/integrations/harbor/data_source.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/data_source.py#L277)

**使用场合**　`_run_harbor_rollout` 已有数据源，按 `target` 请求本批训练模板组，当前 `evaluation=False`。

**具体内容**　反复选择任务与 Agent 规格，生成该组的身份，委派 `_sample_group` 创建模板；推进训练游标和编号，返回这些组。

**本场景的输入与输出**

**进入时**：数据源已持有任务与 Agent 的规格、每组尝试数和训练游标。本函数创建模板组，尚未执行任务。

- 输入 `num_samples` 在这里指**组数**；组内模板数取自 `self.n_samples_per_prompt`，是另一个数量。
- 返回 `list[list[Sample]]`：外层每项是一组，内层每项是一份尝试模板。
- 副作用：取规格时推进训练游标；每生成一组，更新 `sample_group_index` 与 `sample_index`。不更新评估游标。

**看清一组怎样生成，再看外层怎样收集**

以下为函数体节选，保留实际调用和编号更新；`_next_training_spec` 的选择顺序与 `_instance_id` 的生成算法按需回查。

```python
count = _nonnegative_count(num_samples)
groups: list[list[Sample]] = []
for _ in range(count):
    # 为这一组选择规格、组编号和任务实例身份。
    spec = self._next_training_spec()
    group_index = self.sample_group_index
    instance_id = _instance_id(self.run_id, "train", group_index, spec.spec_id)
    group = self._sample_group(
        spec,
        n_attempts=self.n_samples_per_prompt,
        group_index=group_index,
        first_sample_index=self.sample_index,
        instance_id=instance_id,
    )
    # 收入本批，同时为下一组推进编号。
    self.sample_group_index += 1
    self.sample_index += len(group)
    groups.append(group)
return groups
```

静态例子：请求 2 组，每组 2 次尝试；假设本次依次选到规格 A、B，初始组编号为 10，Sample 编号为 20。

| 返回位置 | 对应规格 | Sample.group_index | Sample.index | metadata 中的 harbor_attempt_slot |
| --- | --- | --- | --- | --- |
| groups[0][0] | A | 10 | 20 | 0 |
| groups[0][1] | A | 10 | 21 | 1 |
| groups[1][0] | B | 11 | 22 | 0 |
| groups[1][1] | B | 11 | 23 | 1 |

`self.sample_index` 是给后续 Sample 分配编号的计数器：每收下一组便增加 `len(group)`。各字段的区别见 _sample_group：group 与三个编号。

返回的是 2 组、合计 4 份模板。数据源的 `sample_group_index` 变为 12，`sample_index` 变为 24。同组模板对应同一规格和 instance_id；实例 ID 由源码生成，此处省略具体字符串。

| 需要看清什么 | 进入哪里 | 读完回到哪里 |
| --- | --- | --- |
| 一份 Sample 和一个 group 的实际内容 | _sample_group | 回到 `group = ...`，接编号更新和 `groups.append(group)` |
| 模板组接下来怎样使用 | 父函数第 2 段 | `source_groups` 接住结果，检查组数，然后进入 _resolve_work |

本轮读到返回的数据形状与编号变化即可；不下钻规格轮换、shuffle 或恢复游标机制。

</details>

<details>
<summary id="card-harbordatasource-_sample_group"><code>HarborDataSource._sample_group</code></summary>

[`dressage/integrations/harbor/data_source.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/data_source.py#L478)

**使用场合**　`get_samples` 已为一组选择规格、编号和 instance_id，现在需要创建组内各次尝试的模板。

**具体内容**　按 `n_attempts` 循环创建 Sample，写入组/样本编号、任务 URI 和关联身份，收集为一个列表返回。

**本场景的输入与输出**

**输入已经由调用方给定**：`spec` 是一份 `HarborPromptSpec`，对应任务与 Agent 配置；本函数只读取其中的 ID 和任务 URI。`n_attempts` 决定组内模板数量，`group_index` 和 `instance_id` 在组内共用，`first_sample_index` 提供 Sample 编号起点。训练调用省略 `descending_indices`，使用默认 `False`。

**输出**：一组 `list[Sample]`，长度为 `n_attempts`。这里不调用模型、不构建轨迹；返回的 Sample 是后续执行和转换要用的模板。本函数不推进数据源游标，编号推进在调用者中完成。

**先看每次循环实际写了什么**

训练正常路径节选：这里只展示默认递增编号；原函数还支持 descending_indices=True 的递减编号，见文末完整源码。

```python
group: list[Sample] = []
for attempt_slot in range(n_attempts):
    index = first_sample_index + attempt_slot
    group.append(
        Sample(
            group_index=group_index,
            index=index,
            prompt=spec.task_uri,
            metadata={
                "harbor_spec_id": spec.spec_id,
                "harbor_task_id": spec.task_id,
                "harbor_agent_id": spec.agent_id,
                "harbor_attempt_slot": attempt_slot,
                "harbor_instance_id": instance_id,
            },
        )
    )
return group
```

关键是：`prompt` 此时保存任务 URI，**不是在这里拼接完整题面或生成回答**。metadata 让后续流程找回任务规格、实例与第几次尝试。

**group 与三个编号怎样区分**

当前训练路径中，一个 group 为同一任务、同一 Agent 规格准备多次尝试；不是把同一题型的不同题目放在一起。 同组的 Sample.index 不同不表示规格不同；不同 group 也未必是不同题目，可能对应同一题的其他 Agent 配置或再次取样。

- `group_index`：这份模板属于哪一组，同组模板共用。
- `Sample.index`：这份 Sample 模板的编号；调用方推进编号后，可跨组继续递增，不是组内题号。
- `metadata["harbor_attempt_slot"]`：本组的第几次尝试，从 0 开始。

**一组两份模板的实际形状**

延续 get_samples 的 A 组：`n_attempts=2`、`group_index=10`、`first_sample_index=20`、`descending_indices=False`。下表是返回对象的字段投影；A 的 ID/URI 和 instance_id 是调用方已提供的相同值，不代表这里重新生成。

| 字段 | group[0] | group[1] |
| --- | --- | --- |
| group_index | 10 | 10 |
| index | 20 | 21 |
| prompt | spec.task_uri | 同左 |
| metadata["harbor_spec_id"] | spec.spec_id | 同左 |
| metadata["harbor_task_id"] | spec.task_id | 同左 |
| metadata["harbor_agent_id"] | spec.agent_id | 同左 |
| metadata["harbor_attempt_slot"] | 0 | 1 |
| metadata["harbor_instance_id"] | instance_id | 同左 |

**两份模板的任务来源相同，尝试槽位和 Sample 编号不同。** 它们是两个 Sample 对象，收集在一个 group 中。

读完返回 get_samples 的 `group = self._sample_group(...)`。调用者推进编号，将 group 加入 groups；最后由 `_run_harbor_rollout` 接收整批 `source_groups`。

</details>

<details>
<summary id="card-_resolve_work"><code>_resolve_work</code></summary>

[`dressage/integrations/harbor/rollout.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/rollout.py#L361)

**使用场合**　父函数已从数据源取得 `source_groups` 并检查组数，现在将模板组整理成执行工作项。

**具体内容**　检查组内规格、尝试槽位、组号和实例身份的一致性；用 spec_id 找回数据源中的完整规格，将模板、规格和身份包装成 `_GroupWork`。

**本场景的输入与输出**

**输入**：`groups` 就是调用方的 `source_groups`，结构为 `list[list[Sample]]`；`data_source` 已按 spec_id 登记了任务与 Agent 规格，可通过 `resolve_spec` 找回。

**输出**：`list[_GroupWork]`，一组模板对应一个工作项。`templates=list(group)` 新建列表，但列表中的 Sample 仍是原对象；这里没有执行任务或生成新的回答。

**此处需要补齐的 data_source 知识只有一项：它还保存着 `spec_id → HarborPromptSpec` 的查询表。** `resolve_spec(spec_id)` 从 `self._spec_by_id` 查回已有规格，找不到会报错。get_samples 负责给出模板组；本函数再次使用同一个数据源，是为了根据模板中的 ID 找回完整规格。这里不读取 integration_config 或 job_config，也不重新加载配置文件。

**看一组模板怎样成为一项工作**

正常路径节选，省略检查失败时的报错正文；完整检查保留在文末。

```python
work: list[_GroupWork] = []
for position, group in enumerate(groups):
    # 从已有模板读出规格 ID、组号和任务实例身份。
    first_meta = _metadata(group[0])
    spec_id = str(first_meta.get("harbor_spec_id") or "")
    group_indices = {getattr(sample, "group_index", None) for sample in group}
    instance_ids = {
        str(_metadata(sample).get("harbor_instance_id") or "")
        for sample in group
    }
    # spec 向 data_source 查回；其余资料来自 group 或当前遍历。
    resolver = getattr(data_source, "resolve_spec", None)
    spec = resolver(spec_id)
    work.append(
        _GroupWork(
            position=position,
            templates=list(group),
            spec=spec,
            spec_id=spec_id,
            group_index=int(next(iter(group_indices))),
            instance_id=next(iter(instance_ids)),
        )
    )
return work
```

`spec` 是数据源原先登记的 `HarborPromptSpec`，含 task_config、agent_config 和用于后续分区的 runtime_fingerprint。Sample 中只带关联 ID；这里通过 ID 找回完整配置对象，避免把模板误认为已包含全部执行配置。

**延续两组、每组两份模板的例子**

| 输出字段 | 本函数从哪里取得 | work[0] | work[1] |
| --- | --- | --- | --- |
| position | enumerate(groups) 的当前位置 | 0 | 1 |
| templates | 当前 group 中的原 Sample 对象 | A 的两份原 Sample 模板 | B 的两份原 Sample 模板 |
| spec | data_source.resolve_spec(spec_id) | 数据源登记的 A 规格 | 数据源登记的 B 规格 |
| spec_id | group[0].metadata["harbor_spec_id"]，并检查组内一致 | A 模板中的 harbor_spec_id | B 模板中的 harbor_spec_id |
| group_index | 当前组各 Sample 的 group_index，检查一致后取值 | 10 | 11 |
| instance_id | 当前组各 Sample 的 metadata["harbor_instance_id"]，检查一致后取值 | A 模板共用的实例 ID | B 模板共用的实例 ID |

`position` 是本批列表中的位置，`group_index` 是数据源提供的组编号，二者在本例分别为 0/10、1/11，不能混用。

本次最重要的交接是：**原来的模板没有消失，仍能通过 `item.templates` 取得。** 下游将 work 放进 pending、按配置分为 partition；后来 `_assign_partition_trials` 仍会读到这些模板。

读完返回 父函数第 2 段 的 `work = ...`，随后进入第 3 段 `pending = list(work)`。本轮不继续追配置注册器。

</details>

<details>
<summary id="card-harbordatasource-__init__"><code>HarborDataSource.__init__</code></summary>

[`dressage/integrations/harbor/data_source.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/data_source.py#L123)

**使用场合**　外层创建 HarborDataSource，供后续多次 rollout 调用使用；当前是在阅读已存在的 data_source 时回查其来源。

**具体内容**　加载接入与 Job 配置，组织训练及可选评估规格，建立 ID 查询表；还保存采样参数、运行标识、游标和恢复时使用的摘要。本轮只重点看配置、spec 与查询表。

**本场景的输入与输出**

**输入**：外层传入 `args`，构造方法从参数或环境变量取得配置来源。当前沿训练数据源、已有有效配置的正常路径阅读，配置来源优先级与每项验证暂不展开。

**先分清名称**：`HarborDataSource` 是类；`data_source` 是指向实例的变量；`__init__` 是创建实例时执行的初始化方法。它把配置、规格与游标等写入 `self`。

```python
# 构造语法示意，不是 _run_harbor_rollout 中新增的一行。
data_source = HarborDataSource(args)
```

**结果**：上面的类调用得到初始化后的对象，赋给 `data_source`；`__init__` 方法本身返回 `None`。这里不返回 Sample 组，也不创建 Harbor Job 来执行任务。

下面是对象状态示意，只列当前需要的字段，不是真实运行打印。假设配置解析后得到 A、B 两份训练规格，且没有单独配置评估源：

```text
data_source（HarborDataSource 实例）
  ├─ integration_config：已加载的接入配置
  ├─ job_config：已加载的 Harbor 执行配置
  ├─ _specs：(A规格, B规格)
  ├─ _spec_by_id：{A的spec_id: A规格, B的spec_id: B规格}
  ├─ sample_group_index：0
  └─ sample_index：0
```

先看清这个结果，再回到下面第 2 项 `_build_registry`，只追问“A/B 这些规格怎样从任务与 Agent 配置产生，指纹在哪里写入”。无需先展开全部加载器。

**本轮先看数据源已准备的配置与规格**

`data_source` 是已创建的 `HarborDataSource` 对象。下面是它在进入 rollout **之前**完成的初始化节选，不是 `_run_harbor_rollout` 在这里执行的代码；其中的 `self` 就是后来传入的数据源对象。

```python
# 1. 保存两份用途不同的配置。
self.integration_config = _load_integration_config(integration_source)
self.job_config = _load_job_config(job_source, job_config_type)

# 2. 从任务和 Agent 配置建立规格记录。
tasks = _resolve_tasks(self.job_config)
self._specs = _build_registry(
    tasks=tasks,
    agents=getattr(self.job_config, "agents", None),
    integration_fingerprint=self.integration_fingerprint,
    scope="train",
)

# 3. 保存按 spec_id 查询规格的表；评估规格的准备在此省略。
self._spec_by_id = {
    spec.spec_id: spec for spec in (*self._specs, *self._eval_specs)
}
```

这里只回查三个问题，不必通读整个类：

| 看哪里 | 当前要弄清什么 | 读到哪里停 |
| --- | --- | --- |
| [HarborDataSource.__init__:123](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/data_source.py#L123)，重点 142、182–189 行 | `integration_config` 管接入条件，`job_config` 描述 Harbor 执行安排；初始化由后者取得任务和 Agent 配置 | 看清两份配置和 `_build_registry` 调用，不展开配置加载器 |
| [_build_registry:665](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/data_source.py#L665)，重点 684–718 行 | 为任务与 Agent 组合建立 `HarborPromptSpec`；按 Agent 配置计算 `runtime_fp`，写入 `runtime_fingerprint` | 看清 spec 的 `task_config`、`agent_config`、`spec_id` 和运行指纹；不展开所有摘要、脱敏算法 |
| [__init__:214](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/data_source.py#L214) 与 [resolve_spec:269](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/data_source.py#L269) | `_spec_by_id` 保存对应表，`resolve_spec(spec_id)` 查回已有 spec | 看清“保存 → 按 ID 取回”，返回本段读取配置的位置 |

这些准备接到已经读过的流程：`get_samples` 选择已有 spec，`_sample_group` 把 spec_id 等标识写入模板；`_resolve_work` 再查回完整 spec；最后 `_partition_work` 使用它的运行指纹分组。

**回到父卡**：`config = getattr(data_source, "integration_config", None)` 只是取出已保存的接入配置。源码初始化片段之间还包含模式检查、采样参数、评估规格和游标设置，本次按当前问题省略。

**初始化结果后来在哪里使用**

| 已保存的内容 | 后续使用位置 |
| --- | --- |
| `integration_config` | `_run_harbor_rollout` 第 1 段读取，得到局部 `config` |
| `job_config` | `_run_partition` 生成临时 Job 配置时使用 |
| `_specs`、采样数量与游标 | get_samples 选择规格并取得模板组 |
| `_spec_by_id` | _resolve_work 通过 resolve_spec 查回完整规格 |
| spec 中的 `runtime_fingerprint` | _run_round 按 Agent 运行身份将工作分区 |

其中 `_build_registry` 是被调用的辅助函数：运行指纹实际在它内部计算并写入 `HarborPromptSpec`，不是构造方法在外面逐字段补写。本轮回查上述三个源码入口即可，完整实现保留在下方。

</details>

{{< reading-card-navigation >}}
