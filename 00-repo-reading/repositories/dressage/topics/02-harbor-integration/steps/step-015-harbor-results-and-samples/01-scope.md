# 01 · Dressage Step 015：收集产物、执行评测并交付最终结果

[主题入口](../../README.md) · [项目进度](../../../../README.md) · [前一范围](../step-014-model-routing-and-api-contract/01-scope.md) · [下一范围](../step-016-cancellation-and-retries/01-scope.md)

> 状态：本步已推进到 _run_partition 的结果归组与检查。当前接续以 3.2 和项目进度为准；未运行任务、模型或集群验证。

## 1. 阅读目标

**用同一次尝试接清产物、评测结果、模型轨迹和最终选用结果；需要训练时再核对 Sample 的数据合同。**

## 2. 指挥官、入口条件与边界

1. **主线入口**：[SingleStepTrial._run:41–54](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/single_step.py#L41) 接住 Agent 执行之后的阶段；核心问题从题目 tests 与 [Verifier.verify:198](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/verifier/verifier.py#L198) 的评分交接开始。
2. **已有输入**：题目与验证规则、已执行 Agent、相关输出与 attempt/session 标识。先沿 shared 评测、正常成功路径；separate 的环境差别只回查 Step 013 的合同。
3. **后续交接**：回到 Trial._finalize 的 END，再由插件提交轨迹 bundle；整个 Job 返回后，_run_partition 选择最终尝试并转换 Sample。这两段不能画成同一直接调用。
4. **停止位置**：同一任务、物理尝试、评分、轨迹和 bundle 能对应起来；分清保存、最终选用、trainable 和实际返回训练入口。已有 Step 007/008/010 的通用 finalize/read、分段转换和 manifest 职责不重新逐函数读。

## 3. 整体位置与本步阅读

<a id="whole-flow"></a>

### 3.1 本步在 Harbor 接入主线中的位置

沿用前几步的公共调用树。左栏 ★ 标出本步阅读位置。从 Agent 执行后的日志与产物进入，经过评测和 Trial 的 END 回调，再跟到 Job 返回、插件收尾和样本转换。整组验收与最终选用发生在 `_run_partition` 中，见 [3.2 的第 6、6.1 项](#reading-navigation)。

```text
阅读位置  	阶段　　              	调用树                                              	公共交接说明
　　　　　	Slime 发起 rollout　　	generate_rollout_harbor_sync                     	# Slime 从配置的入口发起一批任务。
　　　　　	Dressage 组织批次     	├─ _run_harbor_rollout                           	# 组织整批工作，接回各轮结果，恢复样本组顺序。
　　　　　	　　　　              	│  ├─ _run_round → _run_partition                	# 按运行配置分区，每个分区运行一个 Harbor Job。
　　　　　	　　　　              	│  │  ├─ await plugin.on_job_start(job)          	# Job 运行前，插件挂接路由与生命周期回调。
　　　　　	Harbor 执行任务       	│  │  ├─ result = await job.run()                	# Dressage 在这里等待该分区的 JobResult。
　　　　　	　　　　              	│  │  │  ├─ _run_trials_with_queue               	# 将待运行配置交给队列，等待各次尝试的结果。
　　　　　	　　　　              	│  │  │  │  └─ … → Trial.run                     	# 以下展开其中一次尝试。
　　　　　	　　　　              	│  │  │  │     ├─ _prepare
　　　　　	　　　　              	│  │  │  │     │  ├─ … → Environment.start
　　　　　	　　　　              	│  │  │  │     │  └─ … → Agent.setup
　　　　　	　　　　              	│  │  │  │     ├─ _run
　　　　　	　　　　              	│  │  │  │     │  ├─ _run_agent                  	# Agent 执行期间，经 Gateway 和 Dressage Proxy 请求模型。
★ 收集    	　　　　              	│  │  │  │     │  ├─ _collect_artifacts
★ 评分    	　　　　              	│  │  │  │     │  └─ _run_verifier
★ 收尾    	　　　　              	│  │  │  │     └─ finally → _finalize            	# 收尾并保存本次尝试的结果。
★ 提交    	　　　　              	│  │  │  │                  END ⇒ plugin._on_end 	# 插件收到一次 Trial 的结束事件。
★ 返回    	　　　　              	│  │  │  └─ return self._job_result              	# Job 汇总 TrialResult，将 JobResult 交回 _run_partition。
★ 作业收尾	Dressage 交回样本     	│  │  ├─ await plugin.on_job_end(result)         	# job.run() 已返回，插件收到整个 Job 的结果。
★ 转样本  	　　　　              	│  │  └─ … → _bundle_samples(...)                	# 将尝试的轨迹转换为训练样本。
　　　　　	　　　　              	│  └─ return ordered, metrics                    	# 排好序的样本组与指标交回批量入口。
　　　　　	　　　　              	└─ return RolloutFnTrainOutput(...)              	# Slime 接回整批样本组与指标。
```

<a id="reading-navigation"></a>

### 3.2 本步骨架与阅读顺序

普通单步任务，采用共享 Verifier，`defer_final_selection=True`。下图为正常路径的教学裁剪，`⇒` 表示 Harbor 发出的事件进入 Dressage 回调。

**首次阅读顺序**　[1] → [2] → [3a–3e] → [4] → [5] → [6] → [6.1]

**本步阅读入口**　[6.1] `HarborArtifactStore.write_job_manifest`。从 [6] 的组检查跟入，读清 `final_keys` 如何决定最终选用，再返回 `_run_partition`。

<!-- scope-trees:start -->

```text
一次 Trial 内
──────────────────────────────────────────────────────────────────────────────────
  　　　　　　　	_run_partition
  　　　　　　　	├─ result = await job.run()
  　　　　　　　	│ 	└─ … → Trial.run
  　　　　　　　	│ 	  	│
1 收集产物　　　	│ 	  	├─ SingleStepTrial._run
  　　　　　　　	│ 	  	│ 	├─ [1] Trial._upload_agent_logs                        					按需同步 Agent 日志目录。
  　　　　　　　	│ 	  	│ 	├─     SingleStepTrial._collect_artifacts              					收集题目配置的产物。
  　　　　　　　	│ 	  	│ 	│
2 取得评分　　　	│ 	  	│ 	└─ [2] SingleStepTrial._run_verifier
  　　　　　　　	│ 	  	│ 	  	└─ _run_shared_verifier → … → Verifier.verify
  　　　　　　　	│ 	  	│ 	  	  	← VerifierResult                                       			评分写回本次 Trial。
  　　　　　　　	│ 	  	│
3 保存本次结果包	│ 	  	└─ finally → [3a] Trial._finalize                 Harbor 保存 TrialResult，发出 END。
  　　　　　　　	│ 	  	  	⇒ [3b] DressageHarborPlugin._on_end            Dressage 接到事件，等待本次收尾。
  　　　　　　　	│ 	  	  	  	└─ [3c] DressageHarborPlugin._finalize_attempt
  　　　　　　　	│ 	  	  	  	  	├─ [3d] HarborArtifactStore.commit_attempt
  　　　　　　　	│ 	  	  	  	  	│ 	└─ [3e] HarborArtifactStore._commit_attempt_once
  　　　　　　　	│ 	  	  	  	  	│ 	  	→ HarborTrajectoryBundle                               	尝试身份 + Harbor 评分 + Proxy segments。
  　　　　　　　	│ 	  	  	  	  	│                                                      			先读取轨迹，提交 bundle，再尝试清理轨迹。
  　　　　　　　	│ 	  	  	  	  	│ 	← bundle                                               		经 [3d] 返回 [3c]。
  　　　　　　　	│ 	  	  	  	  	└─ record.bundle = bundle                              			登记结果，随后收尾路由与凭据。
  　　　　　　　	│
  　　　　　　　	│ 	← JobResult                                            							各次 TrialResult 经队列汇总，job.run() 返回。
整个 Job 返回后 · 继续执行同一个 _run_partition
──────────────────────────────────────────────────────────────────────────────────
4 作业收尾　　　	├─ [4] await plugin.on_job_end(result)                 								当前配置推迟最终选择，先释放资源。
  　　　　　　　	│
5 转成样本　　　	├─ for trial_name, template in templates.items()
  　　　　　　　	│ 	├─ final_result = by_trial.get(trial_name)             							找到 Harbor 为此模板返回的最终尝试。
  　　　　　　　	│ 	├─ bundle = plugin.get_result(…)                       							按名称和尝试 ID 取回③保存的 bundle。
  　　　　　　　	│ 	├─ [5] _bundle_samples(...)
  　　　　　　　	│ 	│ 	└─ expand_segments_to_samples(...)                     						按段展开，一次尝试可产生多个 Sample。
  　　　　　　　	│ 	└─ outcome.samples.extend(converted)                   							样本归回对应任务组。
  　　　　　　　	│
6 整组验收　　　	├─ [6] for item in partition                           								检查轨迹数量，按配置检查权重版本。
  　　　　　　　	├─ selected_keys = […]                                 								汇总通过组检查的尝试。
  　　　　　　　	├─ [6.1] await artifact_store.write_job_manifest(...)  								登记最终采用哪些尝试。
  　　　　　　　	└─ return […]                                          								按原分区顺序交回各组结果。
```

**① 和 ③ 的轨迹来路**

```text
① 的日志来路   Claude Code CLI 写会话 JSONL → Harbor 读取并整理 → agent/trajectory.json
③ 的轨迹来路   模型请求 → Dressage Proxy 记录 token / logprob → read_trajectory → bundle
```

<!-- scope-trees:end -->

① 接手时，Harbor 已尝试整理 CLI 的执行记录。③ 按本次尝试的会话身份向 Proxy 取回模型交互数据。[Claude Code 日志整理与数据示例](references/claude-code-trajectory.md)

<a id="reading-sequence"></a>

| 阅读顺序与入口 | 从哪里进入 | 读到哪里停、返回哪里 |
| --- | --- | --- |
| 1. 【Harbor】日志与产物 · 已读主干 | [Trial._upload_agent_logs](02-short-term-memory/functions/harbor/trial/trial.py/Trial._upload_agent_logs.md) → [SingleStepTrial._collect_artifacts](02-short-term-memory/functions/harbor/trial/single_step.py/SingleStepTrial._collect_artifacts.md)；[轨迹来路 reference](references/claude-code-trajectory.md) | 回忆日志上传与产物收集的区别；轨迹来源按需回查。返回 [SingleStepTrial._run](02-short-term-memory/functions/harbor/trial/single_step.py/SingleStepTrial._run.md)，接评测，不重读底层传输。 |
| 2. 【Harbor】评测 · 已读主干 | <a id="verifier-entry"></a>[SingleStepTrial._run_verifier](02-short-term-memory/functions/harbor/trial/single_step.py/SingleStepTrial._run_verifier.md) → [Verifier.verify](02-short-term-memory/functions/harbor/verifier/verifier.py/Verifier.verify.md) · [接 Step 018 的后端 stop](../step-018-harbor-sandbox-backend/01-scope.md#backend-stop) | 经共享评测分支与超时包装进入 verify，接清测试脚本 → 奖励文件 → VerifierResult。结果写回后，沿 _run 返回 Trial.run 的 finally。 |
| 3a. 【Harbor】Trial._finalize · 已回查 | [Trial._finalize 函数卡](02-short-term-memory/functions/harbor/trial/trial.py/Trial._finalize.md) | 找到收尾时的 END 事件；它会调用提前登记的回调，接到 3b。 |
| 3b. 【Dressage】_on_end · 已读主干 | [DressageHarborPlugin._on_end 函数卡](02-short-term-memory/functions/dressage/integrations/harbor/plugin.py/DressageHarborPlugin._on_end.md) | 看清创建或复用 finalize_task，并用 shield 等待；这个 Task 执行 3c。 |
| 3c. 【Dressage】_finalize_attempt · 已读主干 | [DressageHarborPlugin._finalize_attempt 函数卡](02-short-term-memory/functions/dressage/integrations/harbor/plugin.py/DressageHarborPlugin._finalize_attempt.md) | 委托提交结果 → 登记 bundle → 最后关闭本次路由。在委托处进入 3d，返回后继续 record.bundle = bundle。 |
| 3d. 【Dressage】commit_attempt · 已讨论主干 | **[HarborArtifactStore.commit_attempt 函数卡](02-short-term-memory/functions/dressage/integrations/harbor/artifacts.py/HarborArtifactStore.commit_attempt.md)** | 按 Trial 身份查找提交 Task → 创建或复用 → 等待并返回 bundle。先读清这一层，再到 3e 看返回的包装了什么。 |
| 3e. 【Dressage】结果包构造 · 已讨论局部 | **[HarborArtifactStore._commit_attempt_once 函数卡](02-short-term-memory/functions/dressage/integrations/harbor/artifacts.py/HarborArtifactStore._commit_attempt_once.md)** | 只选读 _commit_attempt_once 中身份、Harbor 评分、Proxy segments 怎样组成 bundle，以及 trainable 的含义；不精读整个长函数。随后返回 3c，接清结果登记与关闭。 |
| 4. 【Dressage】Job 返回后的收尾 · 已讨论 | **[DressageHarborPlugin.on_job_end 函数卡](02-short-term-memory/functions/dressage/integrations/harbor/plugin.py/DressageHarborPlugin.on_job_end.md)**；[返回 _run_partition](../step-010-harbor-rollout-entry/02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/_run_partition.md) | 当前 defer_final_selection=True：on_job_end 跳过清单写入，调用 aclose 后返回外层。外层取结果、转换并检查组，再汇总 selected_keys 写清单；本轮先读清 on_job_end 的分支与返回。 |
| 5. 【Dressage】bundle 转 Sample · 已讨论 | **[_bundle_samples 函数卡](02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/_bundle_samples.md)**；[当前子函数与具体示例](02-short-term-memory/functions/dressage/rollout/multi_segment.py/expand_segments_to_samples.md) | 先接清 get_result 取回已有 bundle，再看展开 segments、补来源字段和奖励、返回 Sample 列表；返回 _run_partition 的 outcome.samples.extend(converted)，组检查随后接续。 |
| 6. 【Dressage】归组与检查 · 已讨论，等待子调用返回 | [_run_partition 本步函数卡](02-short-term-memory/functions/dressage/integrations/harbor/rollout.py/_run_partition.md) | Sample 归组、轨迹数量与版本检查已讨论；带着成功组的 selected_keys 进入 6.1，返回后接按原顺序返回各组 outcome。 |
| <a id="current-reading"></a>**6.1. 【Dressage】write_job_manifest · 当前，已确认范围** | [HarborArtifactStore.write_job_manifest 函数卡](02-short-term-memory/functions/dressage/integrations/harbor/artifacts.py/HarborArtifactStore.write_job_manifest.md) | 看 final_keys 如何更新 bundle.superseded、未选中时的 trainable=False，以及 manifest 如何记录最终选择；辨明 committed 的用途后停止，不下钻底层文件写入。返回 _run_partition:875–878 的组结果返回处。 |

**6.1 的核心问题：保存成功，不代表最终采用。** 一次尝试的 bundle 可以已经保存，但其所属组仍可能因轨迹数量不足或版本不符合要求而失败。

```text
保存各次尝试的 bundle
    ↓
转换 Sample，检查整组
    ↓
write_job_manifest：登记最终采用的尝试，并更新未采用结果的状态
    ↓
返回各组结果（成功组或带错误的失败组）
```

这一步区分三件事：结果是否保存、数据是否满足训练要求、最终是否采用。选中不会在这里自动将 trainable 改成 True；未选中会标记 superseded，并将 trainable 设为 False。本轮函数卡已建立，阅读状态仍为待逐段核对，不标记读完。


<a id="bundle-handoff"></a>

**3e. 结果包的数据交接**

```text
Trial / session 身份 ────────────────────┐
Harbor 的评分 ──────────────────────────┼→ bundle → 返回 _finalize_attempt 登记
Proxy 的模型交互记录 ───────────────────┘
```

具体代码、字段示例和 trainable 判断见上表第二列的函数卡。本轮只选读 `_commit_attempt_once` 的这部分，保存与恢复暂不展开。

**本步局部验证**：用同一个试次的 ID 对齐执行日志、Verifier 奖励和 Proxy 轨迹，确认 bundle 保存后能被最终尝试选择。需要训练时再验证实际训练字段；API-only 成功不能替代 trainable bundle 合同。

**保留边界**：逐步读取、存储与删除轨迹有真实顺序；不能把“读到数据”当成“已持久化”。但原子写文件、全部异常恢复和归一化算法不列为本步默认下钻对象。

**读后接续**：正常结果交接清楚后，在 [Step 016](../step-016-cancellation-and-retries/01-scope.md)选一条异常路径回看；它是另一种执行情景，不是成功返回后的下一条业务调用。

<details>
<summary>源码版本、历史与验证边界</summary>

- Harbor 使用发布提交 fdba28fc411e47e8765420a1a063b4918fce3def（v0.25.0），本轮按本地源码定位相关符号；2026-11-16 核对本地 HEAD 与发布标签一致，旧环境的 main 差异保留在项目历史记录。
- Dressage 源码仍为 3e3142fe8ea07e4504c3b20a936a4c201a3de44c，依赖和运行时门禁仍限定 Harbor 0.18。本文建立接口阅读路线，不表示已经完成升级；具体适配与验证见既有兼容性记录。
- 既有 Agent Sandbox 与 slime_api_data_collecting 的能力按原记录和当前实际分支核对；已有代码、接口声明与真实运行证据分别登记。
- [调整前 scope](references/history/2026-11-12-before-call-order-scope.md)完整保留。本次只改 scope 与导航，不将未读函数提前建卡或标为掌握。

</details>


### 2026-11-16：日志与产物阅读重点澄清

用户指出 Proxy 已采集 token、采样与概率资料，但 Harbor 仍有日志上传和产物收集，需要知道各自到底处理什么。此前“仅认传输职责”不足以回答这个问题，调整为先厘清来源、具体内容、传输方向与用途，再进入评分。已确认首张新增短期卡为 Trial._upload_agent_logs，并核对完整函数；_collect_artifacts 接续，尚未展开，也不将模型轨迹、CLI 事件日志与任务文件视为互斥无重叠的格式分类。
