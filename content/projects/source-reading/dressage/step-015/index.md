---
title: "015 · 收集产物、执行评测并交付最终结果"
weight: 16
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

**用同一次尝试接清产物、评测结果、模型轨迹和最终选用结果；需要训练时再核对 Sample 的数据合同。**

### 2. 指挥官、入口条件与边界

1. **主线入口**：[SingleStepTrial._run:41–54](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/single_step.py#L41) 接住 Agent 执行之后的阶段；核心问题从题目 tests 与 [Verifier.verify:198](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/verifier/verifier.py#L198) 的评分交接开始。
2. **已有输入**：题目与验证规则、已执行 Agent、相关输出与 attempt/session 标识。先沿 shared 评测、正常成功路径；separate 的环境差别只回查 Step 013 的合同。
3. **后续交接**：回到 Trial._finalize 的 END，再由插件提交轨迹 bundle；整个 Job 返回后，_run_partition 选择最终尝试并转换 Sample。这两段不能画成同一直接调用。
4. **停止位置**：同一任务、物理尝试、评分、轨迹和 bundle 能对应起来；分清保存、最终选用、trainable 和实际返回训练入口。已有 Step 007/008/010 的通用 finalize/read、分段转换和 manifest 职责不重新逐函数读。

### 3. 整体位置与本步阅读

#### 3.1 本步在 Harbor 接入主线中的位置

沿用前几步的公共调用树。左栏 ★ 标出本步阅读位置。从 Agent 执行后的日志与产物进入，经过评测和 Trial 的 END 回调，再跟到 Job 返回、插件收尾和样本转换。整组验收与最终选用发生在 `_run_partition` 中，见 3.2 的第 6、6.1 项。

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



#### 3.2 本步骨架与阅读顺序

普通单步任务，采用共享 Verifier，`defer_final_selection=True`。下图为正常路径的教学裁剪，`⇒` 表示 Harbor 发出的事件进入 Dressage 回调。

**首次阅读顺序**　[1] → [2] → [3a–3e] → [4] → [5] → [6] → [6.1]

**本步阅读入口**　[6.1] `HarborArtifactStore.write_job_manifest`。从 [6] 的组检查跟入，读清 `final_keys` 如何决定最终选用，再返回 `_run_partition`。

{{< reading-scope-handoffs "dressage/topics/02-harbor-integration/steps/step-015-harbor-results-and-samples" >}}

| 阅读顺序与入口 | 从哪里进入 | 读到哪里停、返回哪里 |
| --- | --- | --- |
| 1. 【Harbor】日志与产物 · 已读主干 | [Trial._upload_agent_logs](#card-trial-_upload_agent_logs) → [SingleStepTrial._collect_artifacts](#card-singlesteptrial-_collect_artifacts)；轨迹来路 reference | 回忆日志上传与产物收集的区别；轨迹来源按需回查。返回 [SingleStepTrial._run](#card-singlesteptrial-_run)，接评测，不重读底层传输。 |
| 2. 【Harbor】评测 · 已读主干 | [SingleStepTrial._run_verifier](#card-singlesteptrial-_run_verifier) → [Verifier.verify](#card-verifier-verify) · [接 Step 018 的后端 stop](/projects/source-reading/dressage/step-018/) | 经共享评测分支与超时包装进入 verify，接清测试脚本 → 奖励文件 → VerifierResult。结果写回后，沿 _run 返回 Trial.run 的 finally。 |
| 3a. 【Harbor】Trial._finalize · 已回查 | [Trial._finalize 函数卡](#card-trial-_finalize) | 找到收尾时的 END 事件；它会调用提前登记的回调，接到 3b。 |
| 3b. 【Dressage】_on_end · 已读主干 | [DressageHarborPlugin._on_end 函数卡](#card-dressageharborplugin-_on_end) | 看清创建或复用 finalize_task，并用 shield 等待；这个 Task 执行 3c。 |
| 3c. 【Dressage】_finalize_attempt · 已读主干 | [DressageHarborPlugin._finalize_attempt 函数卡](#card-dressageharborplugin-_finalize_attempt) | 委托提交结果 → 登记 bundle → 最后关闭本次路由。在委托处进入 3d，返回后继续 record.bundle = bundle。 |
| 3d. 【Dressage】commit_attempt · 已讨论主干 | **[HarborArtifactStore.commit_attempt 函数卡](#card-harborartifactstore-commit_attempt)** | 按 Trial 身份查找提交 Task → 创建或复用 → 等待并返回 bundle。先读清这一层，再到 3e 看返回的包装了什么。 |
| 3e. 【Dressage】结果包构造 · 已讨论局部 | **[HarborArtifactStore._commit_attempt_once 函数卡](#card-harborartifactstore-_commit_attempt_once)** | 只选读 _commit_attempt_once 中身份、Harbor 评分、Proxy segments 怎样组成 bundle，以及 trainable 的含义；不精读整个长函数。随后返回 3c，接清结果登记与关闭。 |
| 4. 【Dressage】Job 返回后的收尾 · 已讨论 | **[DressageHarborPlugin.on_job_end 函数卡](#card-dressageharborplugin-on_job_end)**；[返回 _run_partition](/projects/source-reading/dressage/step-010/#card-_run_partition) | 当前 defer_final_selection=True：on_job_end 跳过清单写入，调用 aclose 后返回外层。外层取结果、转换并检查组，再汇总 selected_keys 写清单；本轮先读清 on_job_end 的分支与返回。 |
| 5. 【Dressage】bundle 转 Sample · 已讨论 | **[_bundle_samples 函数卡](#card-_bundle_samples)**；[当前子函数与具体示例](#card-expand_segments_to_samples) | 先接清 get_result 取回已有 bundle，再看展开 segments、补来源字段和奖励、返回 Sample 列表；返回 _run_partition 的 outcome.samples.extend(converted)，组检查随后接续。 |
| 6. 【Dressage】归组与检查 · 已讨论，等待子调用返回 | [_run_partition 本步函数卡](#card-_run_partition) | Sample 归组、轨迹数量与版本检查已讨论；带着成功组的 selected_keys 进入 6.1，返回后接按原顺序返回各组 outcome。 |
| **6.1. 【Dressage】write_job_manifest · 当前，已确认范围** | [HarborArtifactStore.write_job_manifest 函数卡](#card-harborartifactstore-write_job_manifest) | 看 final_keys 如何更新 bundle.superseded、未选中时的 trainable=False，以及 manifest 如何记录最终选择；辨明 committed 的用途后停止，不下钻底层文件写入。返回 _run_partition:875–878 的组结果返回处。 |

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

**3e. 结果包的数据交接**

```text
Trial / session 身份 ────────────────────┐
Harbor 的评分 ──────────────────────────┼→ bundle → 返回 _finalize_attempt 登记
Proxy 的模型交互记录 ───────────────────┘
```

具体代码、字段示例和 trainable 判断见上表第二列的函数卡。本轮只选读 `_commit_attempt_once` 的这部分，保存与恢复暂不展开。

**本步局部验证**：用同一个试次的 ID 对齐执行日志、Verifier 奖励和 Proxy 轨迹，确认 bundle 保存后能被最终尝试选择。需要训练时再验证实际训练字段；API-only 成功不能替代 trainable bundle 合同。

**保留边界**：逐步读取、存储与删除轨迹有真实顺序；不能把“读到数据”当成“已持久化”。但原子写文件、全部异常恢复和归一化算法不列为本步默认下钻对象。

**读后接续**：正常结果交接清楚后，在 [Step 016](/projects/source-reading/dressage/step-016/)选一条异常路径回看；它是另一种执行情景，不是成功返回后的下一条业务调用。

#### 2026-11-16：日志与产物阅读重点澄清

用户指出 Proxy 已采集 token、采样与概率资料，但 Harbor 仍有日志上传和产物收集，需要知道各自到底处理什么。此前“仅认传输职责”不足以回答这个问题，调整为先厘清来源、具体内容、传输方向与用途，再进入评分。已确认首张新增短期卡为 Trial._upload_agent_logs，并核对完整函数；_collect_artifacts 接续，尚未展开，也不将模型轨迹、CLI 事件日志与任务文件视为互斥无重叠的格式分类。

{{< step-reading-panes stage="_collect_artifacts" scopeColumns="true" readingPositions="true" tables="0" aliases="plugin.on_job_end=DressageHarborPlugin.on_job_end,artifact_store.write_job_manifest=HarborArtifactStore.write_job_manifest,_collect_artifacts=SingleStepTrial._collect_artifacts,_run_verifier=SingleStepTrial._run_verifier,_finalize=Trial._finalize,plugin._on_end=DressageHarborPlugin._on_end" scopeHandoffs="dressage/topics/02-harbor-integration/steps/step-015-harbor-results-and-samples" >}}

## 短期记忆（Short-term memory）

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
| 前序：SingleStepTrial._run_agent | 题目怎样交给 Agent 执行；返回第 41 行，继续日志与产物 |
| Trial._upload_agent_logs | 本地已有的日志怎样同步回环境；返回 `_run` 第 41 行之后，继续第 44 行的产物收集 |
| SingleStepTrial._collect_artifacts | 收集哪些文件、保存到哪里、留下什么；返回第 44–46 行调用之后，按模式停止环境，再到第 51 行评测 |
| 当前：SingleStepTrial._run_verifier | 怎样选择评测环境并写回结果；返回第 53 行，继续环境停止分支 |

</details>

<details>
<summary id="card-trial-_upload_agent_logs"><code>Trial._upload_agent_logs</code></summary>

`harbor/trial/trial.py`

**使用场合**　Agent 已结束，Harbor 已尝试取回日志并在宿主机整理；继续收集产物和评测前，把本地日志同步回环境。

**具体内容**　选择本地与环境的日志目录，委派上传；挂载共享时跳过。有 user_agent 时再处理该角色的目录。

**本场景的输入与输出**

**1. 先看同一任务留下的四份数据**

统一例子：**把 `/app/calc.py` 中的 `return a - b` 修复为 `return a + b`，然后运行 `pytest -q`。** 假设测试输出为 `1 passed`，Agent 最后回复“修复完成”。

| 数据 | 具体长什么样 | 谁产生或整理 | 当前函数是否上传 |
| --- | --- | --- | --- |
| Proxy 模型交互记录 | 请求/返回及 StepRecord，含消息、token、logprob | Dressage Proxy 的 _record_step_atomically 委派记录；结构为 StepRecord | 不读取这份存储 |
| Agent 原始日志 | agent/claude-code.txt、agent/sessions/ 下的 JSONL | 外部 Claude Code CLI 产生；Harbor run 配置会话目录、启动 CLI 并 tee 输出 | 本地 agent/ 内已有的文件会随目录上传 |
| Agent 结构化轨迹 | agent/trajectory.json，含步骤、工具调用和工具结果 | Harbor 的 convert_trajectory 转换，populate_context_post_run 写文件 | 同上，文件存在才有得上传 |
| 任务产物 | artifacts/app/calc.py 等实际文件，以及 manifest.json | 文件由任务执行产生；后续 ArtifactHandler.download_artifacts 按配置收集 | 不在当前上传范围 |

**先区分传输方向**：当前 upload logs 是宿主机 → Agent 环境；下一步 collect artifacts 是从环境收集回宿主机（挂载时可能已共享），并不是继续上传。后续若使用独立评测环境，还可能再把产物送过去，那是另一段操作。

**原始日志与结构化轨迹是同一段执行的两种呈现。** Proxy 的记录观察模型请求；Agent 轨迹组织整个执行中的消息、工具调用及返回。内容可能重叠，但数据来源与用途不同。下面按需展开实物样例。

**B / C：原生日志与统一轨迹。** 本地 `agent/` 中可能同时有 CLI 的 `claude-code.txt`、`sessions/` 和 Harbor 整理出的 `trajectory.json`。当前函数同步这些已有文件，不负责生成它们。

完整的文件交接图、原生 JSONL 与转换后数据样例见：Claude Code 的执行记录如何变成 Harbor 轨迹。

**2. 回到当前函数：只上传本地日志目录**

前面的 A、D 用于区分背景。当前函数读取的是 B、C 所在的 **`<trial_dir>/agent/`**：

```text
_run_agent 的收尾
  → _sync_agent_output：取回日志，按需转换轨迹并填执行摘要

当前 _upload_agent_logs
  → <trial_dir>/agent/ ──同步目录──→ 环境 /logs/agent/

之后才是 _collect_artifacts 与 _run_verifier
```

完整函数如下：

```python
async def _upload_agent_logs(self) -> None:
    """Upload locally-generated agent logs back to non-mounted environments."""
    await self._upload_role_logs(
        source_dir=self.paths.agent_dir,
        target_dir=self.agent_env_paths.agent_dir,
    )
    if self.user_agent is not None:
        await self._upload_role_logs(
            source_dir=self.paths.user_agent_dir,
            target_dir=self.agent_env_paths.user_agent_dir,
        )
```

- 普通场景 user_agent 为 None，只处理 agent 目录；可选模拟用户 Agent 有独立目录。
- 辅助方法 `_upload_role_logs` 判断对应目录已挂载共享时直接返回，否则调用环境的 upload_dir。
- 上传普通异常会在辅助方法记日志，不重新抛出；因此返回本身不能证明复制一定成功。

**3. 返回什么：None，文件变化才是效果**

```python
value = await self._upload_agent_logs()  # 为说明返回值而加的接收变量
# value is None
```

真实调用方不接这个返回值，直接继续产物收集。当前函数不会返回日志列表、轨迹对象、reward 或 Sample；它的结果是一次目录同步的副作用。**看清这一点即可返回父函数，不必在此继续展开所有日志解析器。**

</details>

<details>
<summary id="card-singlesteptrial-_collect_artifacts"><code>SingleStepTrial._collect_artifacts</code></summary>

`harbor/trial/single_step.py`

**使用场合**　Agent 已执行，日志已尝试同步回环境；在评测之前收集本次任务的文件产物。恢复输出路径也会调用它。

**具体内容**　检查本次是否已收集，委派父类的分阶段收集方法，正常返回后设置收集标记。

**本场景的输入与输出**

**1. 带着什么进入**

对象已有 `self.agent_environment`、`self.paths.artifacts_dir`、收集配置和 `_artifact_handler`；不接收 Sample，也不接收 Proxy trajectory。

| 输入 | 本轮代表场景 |
| --- | --- |
| `self._are_artifacts_collected` | 初始为 False |
| `self.paths.artifacts_dir` | `<trial_dir>/artifacts` |
| 收集配置 | 假设 task 的 `artifacts` 包含 `/app/calc.py`；Trial 配置也可补充条目 |
| `stop_main_before_sidecars` | SHARED 传 False；SEPARATE 传 True，控制辅助服务采集前是否尝试停主服务 |

这里只先跟主服务中的文件。该布尔值不是“不收集/收集”的开关，也不是直接决定整个环境何时停止。

**2. 本函数的完整小骨架**

保留真实函数体，只增加解释注释：

```python
async def _collect_artifacts(
    self, *, stop_main_before_sidecars: bool = False
) -> None:
    if self._are_artifacts_collected:
        return  # 本次已经收集过，避免再次执行。

    await self._collect_artifacts_phased(
        artifacts_dir=self.paths.artifacts_dir,  # 本地输出目录。
        stop_main_before_sidecars=stop_main_before_sidecars,
    )
    self._are_artifacts_collected = True  # 委派正常返回后设置。
```

这三段分别是：**避免重复 → 等待收集 → 标记已执行**。标记为 True 不代表每个文件均成功取得：下游采用尽力收集，并在 manifest 中记录结果；若异常直接向上抛出，则不会执行最后这次赋值。

**3. 委派到底收集什么**

下面都是 **Harbor** 内部，作为本函数的必要背景，不分别新建卡片：

```text
SingleStepTrial._collect_artifacts
  → Trial._collect_artifacts_phased
      → 执行主服务的 collect hooks（有配置时）
      → ArtifactHandler.download_artifacts
          → 收集约定目录及配置路径，写 manifest
      → 若有辅助服务，再按配置处理辅助服务的产物
  ← 正常返回后：_are_artifacts_collected = True
```

收集集合来自任务配置与 Trial 配置的 artifacts；当前单步调用不额外传 step_artifacts。下游还会加入约定发布目录：Linux 场景是 `/logs/artifacts/`。所以**没有显式填写 `/app/calc.py`，不等于会自动发现并保存这个改动文件**；可显式配置，也可把要保留的内容放进约定目录。

**collect hook 与文件收集分工不同**：这里不是必须靠 post hook 上传文件。Harbor 先运行配置中的 collect hooks（如导出一份数据快照），再由 `download_artifacts` 收集已有文件。没有 hook 时仍可收集配置中的文件。修改后的代码、报告或快照都可以是产物，不限于代码，也不自动提取 Git diff。依据：hooks 的来源与执行。

| 按需查看真实子函数 | 带着什么问题进入、读完回哪里 |
| --- | --- |
| Trial._collect_artifacts_phased:1623 | 主服务与辅助服务如何分阶段；返回当前函数的标记赋值 |
| ArtifactHandler.download_artifacts:140 | 配置路径如何落到本地文件及 manifest；返回分阶段收集。传输后端暂不展开 |

**4. 同一个 calc.py 例子：调用前后留下什么**

假设配置包含 `/app/calc.py`，不改 destination，文件存在且收集成功：

```text
调用前：Agent 环境                         调用后：Harbor 本地
/app/calc.py                              <trial_dir>/artifacts/app/calc.py
  def add(a, b):                            def add(a, b):
      return a + b                              return a + b

/logs/artifacts/                          <trial_dir>/artifacts/logs/artifacts/
  （约定发布目录）                         （该目录存在且成功取得时）
                                         <trial_dir>/artifacts/manifest.json
```

这是保存文件内容，不是生成 Git diff。目录已正确挂载时可以直接使用共享文件，无需再下载同一份。

**当前函数正常返回 None**；新增内容是本地文件、manifest 及对象上的标记。下游 download_artifacts 虽有 manifest 返回值，当前这层并不把它返回给 `_run`。

返回父函数后，在 SEPARATE 模式先停止 Agent 环境，然后调用 `_run_verifier`；SHARED 模式先评测，再停止环境。产物收集本身不说明答案正确，评分是下一项职责。

</details>

<details>
<summary id="card-singlesteptrial-_run_verifier"><code>SingleStepTrial._run_verifier</code></summary>

`harbor/trial/single_step.py`

**使用场合**　Agent 执行、日志与产物收集之后，父函数安排本次尝试的评测；SEPARATE 模式下父函数已先停止 Agent 环境。

**具体内容**　检查评测开关，记录开始事件与时间，选择共享或独立评测环境，把下游返回值写入本次结果，最后补结束时间。

**本场景的输入与输出**

**1. 接住什么，交回什么**

本函数只有 self，没有新传入 Sample 或 reward。对象已经持有题目、评测配置、环境、产物目录和 self.result。

| 已有信息 | 当前用途 |
| --- | --- |
| `self.config.verifier.disable` | 是否直接跳过本次评测 |
| `self.task.config` | 解析共享/独立评测模式，并取得运行用户 |
| `self._verifier_timeout_sec` | 传给下游的评测超时限制 |
| `self.paths.artifacts_dir` | 独立环境分支使用的已收集产物目录 |
| `self.result` | 存放评测时间与 VerifierResult |

**正常返回 None**。评分结果不是当前函数的返回值，而是写在 `self.result.verifier_result` 上；外层 Trial.run 最终返回整份 TrialResult。

**2. 核心骨架：先看三个分支**

教学裁剪：省略事件与计时、用户与超时参数；真实代码见下一节。

```python
if self.config.verifier.disable:
    return

if mode == VerifierEnvironmentMode.SEPARATE:
    self.result.verifier_result = await self._run_separate_verifier(...)
else:
    self.result.verifier_result = await self._run_shared_verifier(...)
```

| 分支 | 在哪里运行 | 如何取得待评测内容 |
| --- | --- | --- |
| disable=True | 不执行 | 此函数不新建评测时间、不触发开始事件、不写入新评分 |
| SHARED | 原 Agent 环境 | 环境中仍有 Agent 执行后的文件；不是必须从本地产物重新恢复 |
| SEPARATE | 独立评测环境 | 下游把已收集产物上传到评测环境，再执行评测 |

两条执行分支都返回 VerifierResult，写入同一个字段。不是先共享评测，再独立评测，也不是评分两次。

**3. 完整函数：结果与时间分开记录**

以下保留真实函数体，只增加注释。

```python
async def _run_verifier(self) -> None:
    if self.config.verifier.disable:
        return

    await self._emit(TrialEvent.VERIFICATION_START)
    self.result.verifier = TimingInfo(started_at=self._now())
    mode = resolve_task_verifier_mode(self.task.config)
    user = self.task.config.verifier.user
    try:
        if mode == VerifierEnvironmentMode.SEPARATE:
            self.result.verifier_result = await self._run_separate_verifier(
                key="trial",
                timeout_sec=self._verifier_timeout_sec,
                artifacts_dir=self.paths.artifacts_dir,
                user=user,
            )
        else:
            self.result.verifier_result = await self._run_shared_verifier(
                timeout_sec=self._verifier_timeout_sec,
                user=user,
            )
    finally:
        self.result.verifier.finished_at = self._now()
```

- `self.result.verifier`：时间记录，表示这次评测何时开始、何时结束。
- `self.result.verifier_result`：实际评测结果，包含 rewards。
- 进入 try 后，即使下游评测抛出异常，也会补结束时间；本函数没有捕获并吞掉该异常。await 未正常返回时，该次赋值不会完成，不能把有结束时间当成有评分。

**4. 最小数据变化**

假设此前两字段均为 None，评测开启，SHARED 分支正常返回 `VerifierResult(rewards={"reward": 1.0})`。下面是构造的对象字段示意，不是实测输出；reward 名称及数值取决于实际评测。

```text
调用前 self.result                    调用后 self.result
verifier = None                       verifier = TimingInfo(
                                          started_at=开始时间,
                                          finished_at=结束时间)
verifier_result = None                verifier_result = VerifierResult(
                                          rewards={"reward": 1.0})

_run_verifier() 的返回值：None
```

这里没有展示“1.0 怎样算出来”。那是后续 Verifier 运行题目检查、读取评分结果的内容，不由本函数推算，也不能从 Agent 自己打印的“修复完成”推出。

**5. 读到哪里停、回到哪里**

| 按需查看真实子函数 | 带着什么问题进入、读完回哪里 |
| --- | --- |
| Trial._run_shared_verifier:982 | 本轮代表路径：如何把原环境交给 Verifier；返回本函数的 verifier_result 赋值处 |
| Trial._run_separate_verifier:1013 | 按需：如何在独立环境恢复产物并评测；同样返回赋值处，当前不展开环境生命周期 |

当前先停在“下游返回 VerifierResult”。返回 `_run` 的第 51 行调用之后，SHARED 模式停止 Agent 环境；随后 `_run` 返回 Trial.run，继续外层收尾。当前不新建下游函数卡。

**本轮继续：**已建立 Verifier.verify 函数卡，沿上面共享分支及超时包装进入，查看测试脚本如何提供评分。它不是本函数的直接子调用。

</details>

<details>
<summary id="card-verifier-verify"><code>Verifier.verify</code></summary>

`harbor/verifier/verifier.py`

**使用场合**　上层已选好环境、构造 Verifier，现在需要执行题目的评测并返回评分。

**具体内容**　找到并部署测试脚本，清掉旧奖励，执行测试，取得评测输出目录，解析奖励文件，返回 VerifierResult。

**本场景的输入与输出**

**1. 带着什么来到这里**

self 已持有 task、environment、trial_paths 和评测环境变量等配置。SHARED 路径下，Agent 产生的文件还在原环境中，不需要把本地产物重新复制回去才能评测。

本卡改用仓库自带的最小任务 `examples/tasks/hello-world-multiple-solutions`。它比前面的 calc.py 教学例子更便于直接对照真实脚本，不表示两个例子是同一次运行。

| 已有输入 | 本例用途 |
| --- | --- |
| 题目的 `tests/test.sh` | 规定如何检查 `hello.txt` 并写奖励 |
| 环境中的 `/logs/artifacts/hello.txt` | Agent 应产生的成果，测试脚本读取它 |
| `self.trial_paths.verifier_dir` | 本地 `<trial_dir>/verifier/`，保存评测日志和奖励文件 |

输出是 **VerifierResult 对象**，例如 `VerifierResult(rewards={"reward": 1.0})`；同时留下评测文件。与上层 `_run_verifier` 返回 None 不同，这个函数确实返回评分对象。

**2. 准备：找测试、清旧奖励、上传测试目录**

下面是原实现的主干节选；省略文件筛选、异常包装和平台路径细节。upload_dir 位于原实现对筛选目录的循环中，不能把片段当作完整可运行函数。

```python
test_source_dirs, tests_source_dir, host_test_path = self._resolve_tests()
await self._remove_reward_files()

# 普通路径中，将筛选后的测试目录上传至环境；原码在循环内：
await self.environment.upload_dir(
    source_dir=source_dir,
    target_dir=str(env_paths.tests_dir),
)
```

本例本地的 `tests/test.sh` 会放到环境的 `/tests/test.sh`。清旧奖励是为了避免本次没有生成评分，却读到上次留下的 reward。若使用已包含测试的评测镜像，上传会跳过；本轮不展开该分支。

**3. 执行：评分规则在题目的脚本里**

主干节选：原码还会合并环境变量、计算输出路径，并在需要时 chmod。

```python
command = build_execution_command(
    test_script_path,
    stdout_path=test_stdout_path,
    task_os=self.environment.os,
)
await self.environment.exec(
    command=command,
    env=env,
)
```

**真正的评分规则**来自下列完整官方仓库示例 tests/test.sh：

```bash
#!/bin/bash

if [ "$(cat /logs/artifacts/hello.txt 2>/dev/null)" = "Hello, world!" ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
```

这里脚本检查文件内容，并自己决定写 1 还是 0。Verifier 不负责理解“Hello, world!”为什么算正确。换一道题可以使用不同检查命令，最终仍按约定输出奖励。

```text
Agent 留下 hello.txt
        ↓ 测试脚本读取
内容符合预期 → reward.txt 写 1
内容不符/缺失 → reward.txt 写 0
```

“得到 0 分”和“没生成奖励文件”不是同一种结果。脚本打印成功、命令执行结束，也不等于已提供符合约定的评分。

**4. 取回并解析：奖励文件变成返回对象**

非挂载且未配置日志筛选的普通路径节选：

```python
await self.environment.download_dir(
    source_dir=str(env_paths.verifier_dir),
    target_dir=self.trial_paths.verifier_dir,
)
```

如果该目录已经挂载，直接访问共享文件；配置了日志筛选时走 filtered 下载，并保护奖励文件不被过滤掉。

原实现的奖励选择与返回（异常文本省略）：

```python
if self.trial_paths.reward_json_path.exists():
    rewards = self._parse_reward_json()
elif self.trial_paths.reward_text_path.exists():
    rewards = self._parse_reward_text()
else:
    raise RewardFileNotFoundError(...)

return VerifierResult(rewards=rewards)
```

| 文件形式 | 文件内容示例 | 解析结果 |
| --- | --- | --- |
| `reward.txt` | `1` | `{"reward": 1.0}` |
| `reward.json` | `{"correctness": 1, "quality": 0.8}` | 对应名称到数值的字典 |

上表 JSON 是字段形式的教学示例，不是该 hello-world 脚本写出的文件。两种文件同时存在时优先读取 JSON；缺少奖励文件报错，空文件或非法奖励也不能当作正常评分。

**5. 同一次成功评测的数据流**

按上述官方脚本静态推演，假设 hello.txt 内容正确；这不是实测记录：

```text
环境 /logs/artifacts/hello.txt
  Hello, world!
        ↓ /tests/test.sh 执行检查
环境 /logs/verifier/reward.txt
  1
        ↓ 下载或挂载访问
本地 <trial_dir>/verifier/reward.txt
  1
        ↓ _parse_reward_text()
{"reward": 1.0}
        ↓ Verifier.verify 返回
VerifierResult(rewards={"reward": 1.0})
        ↓ 沿调用链回到 SingleStepTrial._run_verifier
self.result.verifier_result = 这个返回对象
```

读取到这里即可回上层：评分对象已经有来源。测试目录筛选、平台命令、超时和具体环境传输本轮保持接口级理解，不逐个建立辅助函数卡。

</details>

<details>
<summary id="card-dressageharborplugin-_on_end"><code>DressageHarborPlugin._on_end</code></summary>

`dressage/integrations/harbor/plugin.py`

**使用场合**　Harbor 的单次 Trial 进入收尾并发出 END 事件，调用提前登记的 Dressage 插件回调。不是整个 Job 返回后的 on_job_end。

**具体内容**　按事件身份找到尝试记录；若尚无收尾 Task 就创建一个；随后用 shield 等待同一个 Task。

**本场景的输入与输出**

**先分清登记和执行：同一条回调如何接起来**

1. **运行前登记**：Dressage 的 on_job_start 调用 `job.on_trial_ended(self._safe(self._on_end, "END"))`。传入的是回调，不是在这里执行 _on_end。Harbor 将它登记到 END 对应的回调中。
2. **运行到结束位置**：Harbor 的 Trial._finalize 调用 `await self._emit(TrialEvent.END)`。
3. **Harbor 真正调用回调**：_emit 创建带 result 的事件，然后执行 `for hook in self._hooks[event]: await hook(hook_event)`，经 _safe 包装进入 Dressage 的 _on_end。
4. **Dressage 安排收尾**：_require_record 查询已有尝试记录；create_task 调度 _finalize_attempt；最后等待收尾 Task。

这是显式的“登记 → 到达事件位置 → 遍历调用”流程，不是 Python 自动监控一个名叫 on_end 的函数。END 说的是这次 Trial，不是整个 Job。

依据：Harbor Job.on_trial_ended、Trial._emit。

**1. 事件不是只有一个 reward**

Harbor 的 `_emit` 构造事件时带上当前 config、result、task_name 等信息。当前正常路径中，result 已包含前面写入的 verifier_result。取消或失败也可能到 END，不能把 END 等同于成功或高分。

下面只列相关字段，是对象示意，不是完整构造代码：

```text
event（Harbor TrialHookEvent）
├─ trial_name                    由 config 导出
├─ trial_id                      由 result.id 导出
└─ result                        Harbor TrialResult
   └─ verifier_result
      └─ rewards                 例如 {"reward": 1.0}

self._attempts[(trial_name, str(trial_id))]
└─ record（Dressage AttemptRecord）
   ├─ session_id / instance_id   对应 Proxy 会话等身份
   ├─ finalize_task              尚未创建时为 None
   └─ bundle                     后续收尾得到的结果
```

`_require_record` 使用事件的 trial_name、trial_id 查询已有记录，不在这里创建 AttemptRecord；找不到会报错。Harbor 的结果与 Dressage 的会话身份由此接到同一次尝试。

**本轮小回查：_require_record 为什么叫 require？**

```python
def _require_record(self, event: Any) -> AttemptRecord:
    record = self._record_for_event(event)  # 用事件中的 Trial 身份查询已有记录。
    if record is None:
        trial_name, trial_id = _event_key(event)
        raise KeyError(f"unknown Harbor attempt {trial_name}/{trial_id}")
    return record
```

其中 `_record_for_event` 只是 `self._attempts.get(_event_key(event))`；`_event_key` 返回字符串形式的 `(trial_name, trial_id)`。例如事件身份为 `("task-A", "id-123")`，就取回 `_attempts` 中同一键下的 AttemptRecord（名称与 ID 为示意值）。这份记录先前在 START 的 `_on_start` 创建并存入，此时并不新建、复制或更新它。

require 表达的是“这里必须有对应记录”：找到就返回，找不到就抛 KeyError，而不是继续拿 None 收尾。查到后，_on_end 才能使用其 finalize_task，并把同一 record 传给 _finalize_attempt。这里只需保留查询与存在性检查，不另建辅助函数卡。

**2. 完整函数：定位 → 创建或复用 → 等待**

保留真实函数体，增加注释：

```python
async def _on_end(self, event: Any) -> None:
    record = self._require_record(event)  # 找到这次 Trial 对应的记录。
    if record.finalize_task is None:
        record.finalize_task = asyncio.create_task(
            self._finalize_attempt(record, event),
            name=f"harbor-end-{record.trial_id}",
        )
    await asyncio.shield(record.finalize_task)
```

- 首次进入：创建 Task 并立即把引用保存在 record 上。
- 同一记录再次进入：复用已有 Task，不另启动一份提交。
- `await` 表明当前回调会等待，而不是创建后立即返回。
- `shield` 防止等待回调被取消时，取消沿此等待传播给收尾 Task；它不保证 Task 一定成功，也不阻止该 Task 被其他地方直接取消。Task 的错误仍可能传到等待者，外面的 `_safe` 包装如何处理本轮不展开。

**create_task 和 shield 的区别**：create_task 已把 _finalize_attempt 调度为可独立推进的任务；shield 负责随后等待时的取消传播边界，不负责启动它。

```text
正常：_on_end 等待 ──────────→ 收尾 Task 完成 → _on_end 返回
取消：_on_end 的等待被取消   收尾 Task 仍可继续
                             （不会因这次等待者取消而被连带取消）
```

shield 不会让 _on_end 忽略取消一直等下去，也不保证收尾永不失败。这里希望保存结果和关闭资源的工作不因回调等待者被取消就一同中断；后续任务管理仍由插件负责。

**正常返回 None**。即使收尾 Task 返回 bundle，这里也没有 `return await ...`，不会直接把 bundle 返回给 Harbor。

**3. 下游收尾只认识交接，不展开全部实现**

| 当前入口 | 实际负责的内容 |
| --- | --- |
| `_on_end` | 查询记录、确保复用同一个收尾 Task、等待 |
| `_finalize_attempt` | 接住 record 与 event，组织提交并做最终关闭 |
| `commit_attempt` 及其下游 | 取得 Proxy 轨迹，结合尝试结果进行校验和保存 |

正常、非取消路径下，`_finalize_attempt` 将 `event.result` 连同 record 的 trial/session 身份传入 `commit_attempt`。成功得到 bundle 后，会设置 `record.bundle`，并放入插件 `_results[(trial_name, trial_id)]`；finally 尝试关闭本次路由等资源，关闭失败还可能撤下或作废结果。因此不能仅凭 Task 被创建，就认为结果已保存或可用于训练。

取消路径不会照常生成训练 bundle，当前只标明边界。**这里读取的是 Dressage Proxy 轨迹，不是前面 Harbor 生成的 agent/trajectory.json。**

| 按需查看真实子函数 | 带着什么问题进入、读完回哪里 |
| --- | --- |
| _require_record:894 | 如何按 Trial 身份找到记录；返回当前第一行，本文已解释到查询层 |
| _finalize_attempt 函数卡 | 当前继续：评分、Proxy 轨迹和保存结果如何接上；它在 Task 内运行，完成后解除当前等待 |

当前先读到“一个尝试对应一个被复用的收尾 Task”。不要把 Task 调度、结果持久化和整个 Job 返回混为一步。

**4. 当前场景的状态变化**

```text
进入前                         正常完成收尾后（提交及关闭成功）
record.finalize_task = None     record.finalize_task = 已完成的 Task
record.bundle 尚无结果          record.bundle = 本次 bundle
                               插件 _results 中可按 Trial 身份查到它

_on_end 的返回值：None
```

第二、三行变化是下游 _finalize_attempt 的副作用，不是 _on_end 直接赋值。此图为静态推演，未运行真实回调或存储。

</details>

<details>
<summary id="card-dressageharborplugin-_finalize_attempt"><code>DressageHarborPlugin._finalize_attempt</code></summary>

`dressage/integrations/harbor/plugin.py`

**使用场合**　Harbor 发出单次 Trial 的 END 后，Dressage 的 _on_end 创建收尾 Task；该 Task 实际执行本函数。

**具体内容**　处理提交前状态，把尝试身份与 Harbor 结果交给提交层，登记返回 bundle，并在 finally 关闭本次路由；关闭失败时撤下可查询结果并尝试作废 bundle。

**本场景的输入与输出**

**1. 两份输入怎样接起来**

| 输入 | 来自哪里 | 当前用途 |
| --- | --- | --- |
| `record: AttemptRecord` | Dressage 已保存的本次尝试记录 | 提供 trial/session/instance 身份、状态、失败记录与路由句柄 |
| `event` | Harbor END 事件 | 提供 `event.result`（含评测结果）及用于定位本次目录的配置 |

`event.result` 不是只有 reward，record 也不是 Sample。提交时把两份信息交给同一个 commit_attempt，才能关联这次 Harbor 尝试与其 Proxy 会话。

正常非取消、提交及关闭成功时返回 **HarborTrajectoryBundle**，并更新 `record.bundle`、插件 `_results`。取消路径返回 None；异常可以向上传播。调用者 _on_end 不把这个返回值继续返回给 Harbor。

**2. 核心骨架：先看正常路径**

Agent 已执行完，Harbor 已形成结果。这里接着做“提交 → 登记 → 关闭”。

教学裁剪：展开本轮重要的真实参数，暂省略版本与策略参数、前置状态分支及关闭失败处理；不是可直接运行的完整调用，完整原函数在末尾。

```python
try:
    record.phase = AttemptPhase.FINALIZING
    trial_dir = _trial_dir(event)  # 从 Harbor 事件定位这次尝试的本地目录。

    # ① 委托提交：关联这次尝试、Harbor 结果和 Proxy 会话，取得结果包。
    bundle = await self._artifact_store.commit_attempt(
        proxy_client=self._proxy_client,  # 提交层通过它向 Proxy 取得记录。

        # 这份结果属于哪个作业、哪次尝试？
        job_id=self._job_id or "unknown",
        trial_name=record.trial_name,
        trial_id=record.trial_id,
        attempt_ordinal=record.attempt_ordinal,  # 尝试序号。

        # 需要关联哪份 Proxy 会话？
        session_id=record.session_id,
        instance_id=record.instance_id,

        # Harbor 给出了什么结果？本次还有哪些失败/取消状态？
        trial_result=getattr(event, "result", None),  # 含前面获得的评测结果。
        failures=record.failures,
        cancelled=record.cancel_requested,
        trial_dir=trial_dir,  # 用于检查 bundle 不能写入此目录；不是把产物文件传进去。
        # 暂省略 expected_weight_version、routing_guarantee、
        # task_network_class、label；来源见下一节与完整原函数。
    )

    # ② 登记：两个位置指向同一个结果包，方便后续查询。
    record.bundle = bundle
    self._results[(record.trial_name, record.trial_id)] = bundle
    return bundle  # 先执行 finally，再完成返回。
finally:
    # ③ 关闭：结束本次模型访问通道。
    closed = await self._close_attempt(record)
    if closed:
        self._rotate_slot_after_end(record)
    # 关闭失败分支见第 5 节。
```

**① 可以读成：**“请根据这次任务的身份、Harbor 给出的结果，以及对应的 Proxy 会话完成提交；完成后，把结果包交给我。”bundle 先理解为这次尝试整理后的结果包。具体读取与保存由 commit_attempt 完成。

**② 可以读成：**“在当前尝试上挂好结果，同时让插件以后能按 Trial 身份查到它。”这里不是生成两份结果。

**③ 可以读成：**“无论前面的提交顺利与否，最后都尝试关闭这次路由。”

```text
_on_end 创建的 Task 开始执行
  → 提交前整理状态
  → commit_attempt：交出身份 + Harbor 结果，取得 bundle
  → 把 bundle 记在 record 和插件查询表中
  → finally：关闭本次路由
  → Task 完成，_on_end 的等待才结束
```

`return bundle` 不会跳过 finally：关闭逻辑先执行，再完成本次返回。

**3. 提交前与提交时：交出去的是什么**

开头的真实业务分支必须保留：

```python
if record.phase is AttemptPhase.ACTIVE:
    await self._quiesce(record)
if record.cancel_requested:
    return None
if record.phase is not AttemptPhase.BROKEN:
    record.phase = AttemptPhase.FINALIZING
```

- 若路由还处于 ACTIVE，先委派 quiesce 收束；内部如何等待请求暂不展开。
- 若这次已取消，跳过结果提交，但仍会进入 finally 关闭。
- BROKEN 不会被改写为 FINALIZING；这里也没有因此直接跳过 commit_attempt。不能把所有失败状态都看成取消分支。

提交层接收的关键字段如下，全部出自真实调用；完整参数在折叠源码中：

| 传入字段 | 值的来源 |
| --- | --- |
| `job_id` | 插件的作业 ID，缺失时传 "unknown" |
| `trial_name`, `trial_id`, `attempt_ordinal` | record：这是哪次尝试及其序号 |
| `session_id`, `instance_id` | record：关联哪份 Proxy 会话 |
| `trial_result` | `getattr(event, "result", None)`：Harbor 执行及评测结果 |
| `failures`, `cancelled` | record：当前失败与取消状态 |
| `trial_dir` | `_trial_dir(event)`：本次目录；提交层用来检查 bundle 保存路径位于其外，不用它打包产物 |
| `proxy_client` | 插件持有的客户端：由提交层向 Proxy 取资料 |
| `expected_weight_version` | 优先 record 的版本，否则读取插件 training 配置，供下游校验 |
| `routing_guarantee` | 插件 security 配置，默认 "configure_only" |
| `task_network_class` | record 的任务网络类别 |
| `label` | 当前传 None |

这些参数不全是待保存数据：proxy_client 是操作工具，版本与路由策略是下游判断的条件。当前把 commit_attempt 理解为“提交这次结果并取得 bundle”。bundle 不是直接等于 event.result，也不是 Harbor 的 agent/trajectory.json；内部的轨迹读取、校验和保存下一层再看。

**这里是否包含实际产物文件？** 没有把它们装入 bundle。需要区分两个位置：

```text
Harbor 收集的任务文件：<trial_dir>/artifacts/app/calc.py 等
    来源：前面的 _collect_artifacts

Dressage 的 HarborTrajectoryBundle：身份、评分、Proxy segments、状态等
    来源：当前 commit_attempt
```

`trial_result=event.result` 提供 Harbor 结果信息，提交层从中提取评分、任务/Agent 信息、时间及失败信息；它不是代码文件的内容。`proxy_client` 用于取得 Proxy 模型轨迹，可能包含模型交互文本，但这不等于归档整个产物目录。

源码中 `trial_dir` 在磁盘保存路径上交给 `_ensure_outside_trial_dir(output_path, trial_dir)`，防止 bundle 保存到 Harbor 的 Trial 目录内；不表示读取或复制该目录。这里的 ArtifactStore “artifact” 指它保存的结果包，与 Harbor collect_artifacts 的任务文件不是同一对象。

依据：bundle 构造及保存路径检查、目录检查实现。此前“这次尝试的结果包”是职责概括，不应理解成包含所有运行产物文件的压缩包。

本轮已补充 结果包字段、来源与 trainable 判断。这里只选读数据交接，不表示已精读 commit_attempt 内部。

**4. 提交返回后：在哪里找到结果**

```python
record.bundle = bundle
self._results[(record.trial_name, record.trial_id)] = bundle
return bundle
```

这是两个内存登记位置，不是这里又执行两次落盘：

```text
record.bundle ───────────────────┐
                                ├→ 同一个 bundle
self._results[(名称, Trial ID)] ─┘
```

record 保留本次尝试的结果，插件查询表供之后按 Trial 身份查找。真正保存由前面的提交层负责；这里先不展开 bundle 的全部字段。

**5. finally：结束的是 Dressage 本次路由**

```python
closed = await self._close_attempt(record)
if closed:
    self._rotate_slot_after_end(record)
else:
    self._results.pop((record.trial_name, record.trial_id), None)
    # 如果已有 bundle，再尝试 invalidate_bundle。
```

这里关闭的是 record.handle 所代表的路由/尝试句柄，**不是再运行一次 Harbor 的容器停止流程**。

| 关闭结果 | 后续处理 |
| --- | --- |
| 成功 | record 进入 CLOSED；调用凭据槽位轮换逻辑，有对应槽位时更新它 |
| 失败 | 从插件结果表移除这次结果；若已有 bundle，尝试将其作废 |

关闭失败分支没有直接写 `return None`，也没有清空 record.bundle。因此不能只看 Task 返回了 bundle 就判断结果可用；它可能已从查询表撤下或被作废。作废失败会记录 warning，完整治理本轮不展开。

**6. 读完回哪里**

| 按需查看真实子函数 | 进入的问题与返回位置 |
| --- | --- |
| commit_attempt 函数卡 | 下一层候选：身份、评分与 Proxy 轨迹如何提交；返回第 4 节登记 bundle |
| _close_attempt:853 | 当前只知道关闭本次句柄并报告成功/失败；返回 finally 的分支 |

当前先能说明“提交 → 登记 → 关闭”即可，返回 _on_end 的 shield 等待处。取消、作废与凭据轮换只保留边界，不追加必读函数卡。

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

**最后一行不是“自动跳到 Dressage”。** Harbor 的 `_emit` 明确完成“组装事件 → 找回调 → 调用并等待”：

```python
# Harbor: Trial._emit 的真实函数体；此时 event = TrialEvent.END。
hook_event = TrialHookEvent(
    event=event,
    task_name=self.task.name,
    config=self.config,
    result=self.result,      # 带上刚才执行和评测得到的同一个 TrialResult。
    lock=self._trial_lock,
)
for hook in self._hooks[event]:  # 取出为 END 登记的回调。
    await hook(hook_event)       # 调用回调，并等待它返回。
```

`TrialEvent.END` 是选择哪组回调的事件类型；`hook_event` 才是传给回调的具体事件对象。`_emit` 没有写死 Dressage 的函数名。此前 Dressage 登记了 `_safe(_on_end, "END")`，所以遍历 END 的回调时才会调用到它；没有登记它，就不会凭空运行它。

```text
Harbor Trial.run 的 finally
  → Trial._finalize
      → 关闭 bridge、处理环境停止
      → 补结束时间、写 result.json
      → _emit(TrialEvent.END)
          → 组装带 result 的事件
          → 调用已登记的回调
              → Dressage _on_end（经过 _safe 包装）
                  → 收尾 Task 执行 _finalize_attempt
```

当前先看懂 Harbor 这几步，再回到 Dressage _on_end 函数卡。`_finalize` 是 Harbor 收尾，`_finalize_attempt` 是 Dressage 的收尾任务，两者靠 END 回调连接，不是同名重写关系。这里按正常路径展示，清理抛出异常时不保证继续发出 END。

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

本轮回查停在 _emit 如何调用已登记回调，不重新展开全部清理；随后返回本步的 Dressage _on_end。

</details>

<details>
<summary id="card-harborartifactstore-commit_attempt"><code>HarborArtifactStore.commit_attempt</code></summary>

`dressage/integrations/harbor/artifacts.py`

**使用场合**　_finalize_attempt 已接到 Harbor 的结果，带着本次身份和 Proxy 客户端调用这里，等待提交后的 bundle。

**具体内容**　用 Trial 名称与 ID 查提交任务；已有则复用，没有则创建 _commit_attempt_once 的 Task 并保存；通过 shield 等待并返回其结果。

**本场景的输入与输出**

**① 按这次尝试的身份查找提交任务**

```python
key = (str(trial_name), str(trial_id))
task = self._commit_tasks.get(key)
```

可以读成：

_trial name_ 相同不代表同一次实际尝试，重试可能生成新的 trial_id，所以这里使用两者组成键。`self._commit_tasks` 保存的是 **Task**，不是 bundle；不要与插件 `_results` 的结果查询表混淆。

**② 没有就创建，有就直接复用**

下面是实际代码的教学裁剪，只将内部参数列表写成 `...`；完整转发在文末。

```python
if task is None:
    task = asyncio.create_task(
        self._commit_attempt_once(...),
        name=f"harbor-artifact-{trial_id}",
    )
    self._commit_tasks[key] = task
```

可以读成：

这只是当前 Store 对象内的任务复用，不代表这一层已经实现跨进程、跨重启的全部幂等保障。同一键再次调用也不会在这里比较新参数或自动重建失败 Task；不能把复用理解成“每次重新提交一次”。

**③ 等待提交任务，并把 bundle 返回**

```python
return await asyncio.shield(task)
```

可以读成：

正常返回值是 **HarborTrajectoryBundle**。与 _on_end 的区别是：这里有 `return`，会将 Task 的结果交还给 _finalize_attempt。

```text
_finalize_attempt 的收尾 Task
  → await commit_attempt(...)
      → 创建或复用另一个提交 Task
          → _commit_attempt_once(...) 生成 bundle
      ← return await shield(task) 返回 bundle
  → record.bundle = bundle
  → 插件查询表登记 bundle
  → finally 关闭本次路由
```

这两个 Task 负责不同范围：外层组织整次收尾，内层组织结果提交。shield 不保证任务一定成功；下游异常可向上传播，等待者取消时也不保证等待者能拿到返回值。

**本函数的输入与输出，收束起来看**

- 输入：同一次尝试的身份、Harbor 结果、Proxy 客户端及提交条件。
- 副作用：首次调用为该键创建并登记提交 Task。
- 正常输出：下游 Task 返回的同一个 bundle，不在此重新构造。
- 读完回到：_finalize_attempt 中的 `bundle = await ...`，接着登记结果。

| 按需继续 | 从哪里进入 | 读到哪里停 |
| --- | --- | --- |
| 结果包怎样构造 | scope 3.2 的数据交接；实际子函数 _commit_attempt_once:307 | 只看身份、评分与 segments 的汇合及 trainable 条件；完整存储/恢复暂不展开 |

</details>

<details>
<summary id="card-harborartifactstore-_commit_attempt_once"><code>HarborArtifactStore._commit_attempt_once</code></summary>

`dressage/integrations/harbor/artifacts.py`

**使用场合**　Harbor 已给出这次 Trial 的执行与评测结果，插件委托 Store 提交这次尝试。`commit_attempt` 创建的提交 Task 执行本函数。

**具体内容**　结束 Proxy 会话并取得记录，提取 Harbor 评分、检查结果，构造 bundle；按 Store 模式保存，尝试清理 Proxy 中的记录，登记并返回 bundle。

**本场景的输入与输出**

进入时已经有：`trial_result`（Harbor 的结果）、Trial/session 等身份、`proxy_client`，以及取消状态、已有失败和版本/策略要求。`trial_dir` 用于检查保存位置，不代表本函数会读取并打包该目录下的全部文件。

正常返回：一个 `HarborTrajectoryBundle`；Store 还会登记它，磁盘模式会写结果文件。发生提交错误时可能抛异常，不能假定一定返回成功结果。

**① 先看结果包装了什么：445–472 行**

教学节选：保留本轮三类数据和训练检查结果，省略其他必需参数，不能独立执行。

```python
bundle = HarborTrajectoryBundle(
    trial_id=trial_id,                 # 身份：哪次 Trial？
    session_id=session_id,             # 对应哪个 Proxy 会话？
    instance_id=instance_id,           # 对应哪个会话实例？
    rewards=rewards,                   # Harbor 给出的评分字典
    reward_key=self.reward_key,        # 选哪个评分项？
    reward=rewards.get(self.reward_key),
    segments=segments,                 # Proxy 给出的模型交互记录
    trainable_token_count=token_count, # 检查时统计的可训练 token 数
    failures=_deduplicate_failures(failures),
    warnings=warnings,
    trainable=False,                   # 初始值；下一段再判断
    ...
)
```

**bundle 在这里是一个结果对象，不是把日志、代码文件压缩成一个包。** Harbor 的文件产物仍有自己的收集与保存位置。

**② 再向上对应两路数据的来源：391–443 行**

下面按源码先后摘取关键语句；中间的保护条件、镜像写入与失败处理省略。

```python
trajectory_payload = await proxy_client.read_trajectory(
    trajectory_id=session_id,
    instance_id=instance_id,
    drain=False,
)
segments = _payload_segments(trajectory_payload)

rewards = _extract_rewards(trial_result)
failures.extend(_harbor_result_failures(trial_result))
validation_failures, warnings, token_count, versions = validate_attempt(...)
failures.extend(validation_failures)
```

- `segments`：来自 Proxy 返回值的 `data` 列表，保留其中的字典记录；这里不读取 Harbor 的 `agent/trajectory.json`。
- `rewards`：当前单步场景来自 `trial_result.verifier_result.rewards`。辅助函数也兼容从多步结果中倒序找评分，本轮不展开。
- `validate_attempt`：检查评分、模型记录及相关版本/身份要求，返回失败、提示、token 数和版本。本轮只认输入输出。

静态字段示例，不是运行结果，也不是完整可通过验证的输入：

```text
输入 / 来源                                bundle 中的字段
trial_id = "trial-A"                    → trial_id = "trial-A"
session_id = "session-A"                → session_id = "session-A"
Harbor rewards = {"reward": 1.0}         → rewards = {"reward": 1.0}
Store reward_key = "reward"              → reward_key = "reward", reward = 1.0
Proxy payload["data"] 中的字典记录        → segments = [这些模型记录]
```

**③ 最后看能否用于训练：473–478 行**

这是源码中的完整条件：

```python
bundle.trainable = (
    not cancelled
    and checkpoint is FinalizationCheckpoint.TRAJECTORY_SNAPSHOTTED
    and not any(failure.fatal for failure in bundle.failures)
    and token_count > 0
)
```

四项都成立才为 True：没有取消、已经取得轨迹快照、没有致命失败、有可训练 token。**有 bundle 不等于可训练；合法的 0 分也不等于不可训练。** `trainable` 也不代表已经被后续选入训练批次。

**本轮读到这里停。** 后面的保存与清理只保留交接：按模式保存 → 尝试 `drain=True` 清理 Proxy 记录 → 登记到 Store 的 `_bundles` → `return bundle`。具体实现暂不下钻。

返回路线：本函数返回 → `commit_attempt` 的等待得到 bundle → `_finalize_attempt` 执行：

```python
record.bundle = bundle
self._results[(record.trial_name, record.trial_id)] = bundle
```

</details>

<details>
<summary id="card-dressageharborplugin-on_job_end"><code>DressageHarborPlugin.on_job_end</code></summary>

`dressage/integrations/harbor/plugin.py`

**使用场合**　外层 `_run_partition` 等待 `job.run()` 返回 JobResult 后，显式调用本函数。它不是单次 Trial 的 END 回调 `_on_end`。

**具体内容**　从 JobResult 提取最终 Trial 身份；有 Store 且未推迟选择时，委托写结果清单；最后调用 `aclose()` 收尾。

**本场景的输入与输出**

**先记住用途：整个 Job 已结束，通知插件“可以处理最终结果登记，并收尾你持有的运行资源了”。** 它不是再生成结果的函数。

- **传入**：Harbor 返回的 `JobResult`，里面有各个 Trial 的结果与身份。
- **完成的事情**：按配置决定是否委托登记最终结果，然后调用 `aclose()` 收尾。
- **返回**：正常返回 `None`；调用者继续使用原来的 JobResult 和之前保存的 bundle。

**把这一个函数连起来看**

教学裁剪：保留真实取值、分支和 finally，只省略清单调用的路由统计参数。省略号处不是完整可运行调用。

```python
# ① 从 Job 的结果中整理“最终有哪些 Trial 身份”。
final_keys = {
    (str(getattr(result, "trial_name")), str(getattr(result, "id")))
    for result in (getattr(job_result, "trial_results", None) or [])
}
try:
    # ② 如果由本层负责最终登记，就把这些身份交给 Store。
    if self._artifact_store is not None and not self._defer_final_selection:
        await self._artifact_store.write_job_manifest(
            job_result,
            final_keys=sorted(final_keys),
            ...
        )
finally:
    # ③ 最后收尾插件运行资源。
    await self.aclose()
```

**① 拿身份，是为了后面的结果登记。** 例如结果里有 `trial_name="task-A"`、`id="attempt-2"`，就得到 `("task-A", "attempt-2")`。它能对应到 Store 中此前保存的那次尝试的 bundle。这里不重新提取 token、不重新评分，也不按最高分挑尝试。

**② 登记，是告诉 Store“最终采用哪些尝试”。** `write_job_manifest` 根据这些身份更新结果选用状态并形成 Job 级清单；具体文件写入暂不展开。但当前 rollout 把这个动作推迟给外层，所以这段不执行。

**③ 收尾，是释放运行时占用。** `aclose()` 委托清理逻辑处理尚在收尾的任务、尝试路由、Job 凭据、Gateway 租约及插件自己持有的 Proxy 客户端。这里调用清理，不等于删除已保存的结果。等待限时、后台清理等细节本轮不展开。

**当前路径实际走了什么？**

`_run_partition` 创建插件时传入了 `defer_final_selection=True`（rollout.py:729）：

```text
① 提取 final_keys
      ↓
② 跳过 write_job_manifest     ← final_keys 在本函数这条路径中没有继续使用
      ↓
③ await self.aclose()         ← 当前路径的主要实际工作
      ↓
返回 None，回到 _run_partition
```

**为什么推迟？** 外层还要取得 bundle、转换 Sample，并检查整组结果是否满足要求。完成这些后，才汇总成功组的 `selected_keys`，调用 Store 登记最终结果（rollout.py:853–873）。所以不能把 Job 返回的 Trial 名单直接当成最终可采用的训练结果名单。

| 使用方式 | 在 on_job_end 中做什么 |
| --- | --- |
| 有 Store，`defer_final_selection=False` | 按 JobResult 的身份委托登记，再收尾 |
| **当前 rollout：`defer_final_selection=True`** | **先收尾；最终登记交给返回后的外层流程** |

读到这里即可返回 `_run_partition`。本轮需要保留的是：**Job 的执行结束了，插件资源可以收尾；结果的检查与选用还可以继续。**

</details>

<details>
<summary id="card-_bundle_samples"><code>_bundle_samples</code></summary>

`dressage/integrations/harbor/rollout.py`

**使用场合**　`_run_partition` 在 Job 返回、插件收尾之后，按 Trial 名称与最终尝试 ID 取回 bundle，需要将其转换成 Sample 列表。

**具体内容**　拒绝不可训练的 bundle；委托展开模型记录；检查指定奖励是有限数值；给各个 Sample 添加 Harbor 来源信息，将完整奖励字典放到最后一个 Sample；返回列表。

**本场景的输入与输出**

**带着什么进来？** `template` 是外层为该 Trial 保留的原始样本模板；`bundle` 是已提交的尝试结果；`args` 继续传给展开函数；`reward_key` 指定需要检查的评分项，例如 `"reward"`。

**得到什么？** 正常返回 `expanded`，即转换后的 Sample 列表。它不是重新调用模型，也不重新运行评测。不可训练的 bundle 或不合格的指定奖励会抛错，由外层处理组失败。

**① 模型记录先展开成 Sample**

前置条件是 `bundle.trainable` 为 True。满足后执行：

```python
expanded = expand_segments_to_samples(
    template,
    list(bundle.segments),
    args=args,
    session_id=bundle.session_id,
    instance_id=bundle.instance_id,
)
```

这里委托已有的转换函数处理 segments，得到 `expanded`。此前 Step 008 已涉及此转换；需要内部代码时再进入子函数卡。

**② 每个 Sample 补上来源，最后一个接最终奖励**

教学裁剪：保留代表性 metadata，省略其他来源字段和奖励合法性检查。

```python
rewards = dict(bundle.rewards)
# 源码检查 rewards[reward_key] 的值：必须是有限数值，且不能是 bool。
for index, sample in enumerate(expanded):
    metadata = _metadata(sample)
    metadata.update({
        "harbor_job_id": bundle.job_id,
        "harbor_trial_name": bundle.trial_name,
        "harbor_trial_id": bundle.trial_id,
        "harbor_rewards": rewards,
        "harbor_reward_key": reward_key,
        # 其余字段包括任务、Agent、路由、尝试序号、权重版本和实例身份。
    })
    sample.reward = (
        rewards if index == len(expanded) - 1 else {reward_key: 0.0}
    )
return expanded
```

两类字段用途不同：**metadata 记录结果来自哪次执行；sample.reward 是分配给这个 Sample 的奖励。** 每个 Sample 的 metadata 都能保留完整评分，但其 sample.reward 不一定相同。

静态示例：假设展开后有 3 个 Sample，且 `bundle.rewards={"reward": 1.0}`、`reward_key="reward"`：

```text
展开后              本函数补写的 sample.reward
Sample 0        →   {"reward": 0.0}
Sample 1        →   {"reward": 0.0}
Sample 2        →   {"reward": 1.0}   ← 最后一个接到最终奖励
```

这不是又评分三次，也不是把 1 分平均拆开；函数把已有的最终奖励字典放在最后一个 Sample 上。此例只演示奖励赋值，不承诺任意三个输入 segment 都必然产生三个 Sample。

**③ 返回外层，继续组检查**

`return expanded` 后，外层用 `outcome.samples.extend(converted)` 将结果加入对应组。后续还会检查组内轨迹数量，以及配置要求下的权重版本一致性，再登记成功组的最终结果；**本函数转换成功不等于整组已经选用**。

本轮停在返回 Sample 列表，组检查接下来再看，不在本卡展开。

</details>

<details>
<summary id="card-expand_segments_to_samples"><code>expand_segments_to_samples</code></summary>

[`dressage/rollout/multi_segment.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/multi_segment.py#L118)

**使用场合**　当前 Harbor 路径由 `_bundle_samples` 将 bundle.segments 和原始模板交进来；此前原生 generate 路径也使用本函数。两条路径均逐段生成 Sample，但后续奖励处理不同。

**具体内容**　确定身份信息，按段编号排序；每段深拷贝一份模板，委派填写训练字段，补原轨迹归属并设置非末段奖励，最后返回 Sample 列表。

**本场景的输入与输出**

**Step 015：先用一个 segment 看清一个 Sample**

以下是按固定版本源码推导的静态示例，不是实际运行输出。token ID 是示意数值，不声称它们是下方中文的真实编码。只展示相关字段；不截断、不启用 routing replay、不提供版本数组。

**输入模板**：原始题目还在，生成字段尚未填写。

```python
# Sample 对象的字段视图，不是完整构造代码
index = 7
prompt = "计算 1+1"
metadata = {}
reward = None
```

**输入 segment**：模型生成已经结束，Proxy 已经记录好了 tokens、mask 和 logprobs。

```python
segments = [{
    "uid": "seg-0",
    "segment_index": 0,
    "tokens":         [101, 102, 201, 202],
    "full_loss_mask": [  0,   0,   1,   1],
    "full_logprobs":  [0.0, 0.0, -0.3, -0.1],
    "messages": [{"role": "assistant", "content": "答案是2"}],
    "extra_info": {},
    "finish_reason": "stop",
}]
# 调用时 session_id="session-A", instance_id="instance-A"
```

**输出**：列表内有一个新的 Sample；原模板不被这些写入修改。

```python
# expanded[0] 的相关字段视图；metadata 只节选关键项
index = 7
prompt = "计算 1+1"
rollout_id = 7
tokens = [101, 102, 201, 202]
response = "答案是2"
response_length = 2
loss_mask = [1, 1]
rollout_log_probs = [-0.3, -0.1]
reward = None
metadata = {
    "session_id": "session-A",
    "instance_id": "instance-A",
    "parent_traj_id": "session-A",
    "segment_index": 0,
    "segment_count": 1,
    # 另有 messages、proxy_extra_info、selected_segment_index、all_segment_uids
}
# 状态被设为 COMPLETED（具体表示随 Sample 类型而定）。
```

关键变化对应源码：

1. **复制模板**：`copy.deepcopy(template_sample)` 保留题目和 index；当前函数设置 `rollout_id=template_sample.index`。
2. **填写生成数据**：`write_sample_from_segment` 找到 full_loss_mask 中第一个 1 的位置，本例为 2。因此 response_length 是 `4-2=2`，mask 和 logprobs 从这里取到末尾；tokens 仍保留完整序列。一般情况下 response_length 不等于 mask 中 1 的数量。
3. **记录归属**：当前函数填入 parent_traj_id、segment_index，再把副本放进返回列表。response 文本由下游取 messages 中最后一条 assistant 内容，并非在这里解码 tokens。

**在同一例子上增加第二个 segment**

若再传入一个编号为 1 的有效 segment，就会再复制一份模板，用第二段的数据填写。每段对应一个 Sample；本函数不负责切分原始轨迹。

| 返回对象 | rollout_id | parent_traj_id | segment_index | 刚返回本函数时的 reward |
| --- | --- | --- | --- | --- |
| expanded[0] | 7 | session-A | 0 | 0.0 |
| expanded[1] | 7 | session-A | 1 | None（模板原值） |

**返回当前 Harbor 调用方后还有一步**：若 `bundle.rewards={"reward": 1.0}`，`_bundle_samples` 将上面的奖励改写为 `{"reward": 0.0}` 和 `{"reward": 1.0}`，并补 Harbor 来源字段。不要把这一层的临时奖励当成最终输出。

**此前 Step 008 的原生 generate 场景（保留）**

输入：template_sample 是原任务的 Sample 模板；segments 是 Proxy 返回的轨迹段字典列表；args 是配置；agent_response 是此前 Agent 调用结果整理出的字符串，不能预设它一定是纯净最终回答；session_id/instance_id 指定本次会话和任务。

正常输出：按 segment_index 排序的 Sample 列表，一段对应一份。模板被深拷贝，本函数的字段写入落在各份副本上。无段或重复段编号时抛 ValueError，当前只保留这两个影响输入合同的边界，不展开失败处理链。

**1. 准备身份与段顺序（153–171）**

```python
# 当前 generate 显式传了这两个 ID；否则才从模板中回退读取。
sid = session_id if session_id is not None else getattr(template_sample, "session_id", None)
template_metadata = getattr(template_sample, "metadata", None)
if instance_id is not None:
    iid = instance_id
elif isinstance(template_metadata, dict):
    iid = template_metadata.get("instance_id")
else:
    iid = None

# 让后面的逐段处理顺序稳定。
sorted_segments = sorted(segments, key=lambda s: int(s.get("segment_index", 0)))
seg_indices = [int(s.get("segment_index", 0)) for s in sorted_segments]
if len(set(seg_indices)) != len(seg_indices):
    raise ValueError(f"duplicate segment_index in segments: {seg_indices}")
last_idx = len(sorted_segments) - 1

# 各份新 Sample 将共享这个 rollout_id，取自原模板的 index。
rollout_id = getattr(template_sample, "index", None)
```

上述为原函数节选；导入与空列表检查见文末。当前先记住：按段编号排序，每段使用同一份任务/会话归属信息。rollout_id 和 session_id 的取值来源不同，不把它们当作同一个字段。

**2. 每段复制一份模板，再委派填入段数据（173–185）**

```python
out: list[Any] = []
for i, segment in enumerate(sorted_segments):
    sample = copy.deepcopy(template_sample)  # 为当前这一段准备独立副本。
    sample.rollout_id = rollout_id

    write_sample_from_segment(
        sample,                         # 要填写的副本。
        args=args,
        segment=segment,                # 当前这一段的数据。
        all_segments=sorted_segments,
        session_id=sid,
        instance_id=iid,
        agent_response=agent_response,
    )
```

template_sample 是 generate 传来的原任务 sample，通常已经带有题目和任务信息，并非专门新建的一份空模板。每段先复制这份对象，再把段的数据写进副本。write_sample_from_segment 是修改传入的 sample；调用处没有另接一个新返回值。本轮已进入 write_sample_from_segment 函数卡，先看 tokens、mask、logprob 的写入。

两段的形状示意：同一 template_sample 分别复制成 sample_A、sample_B，再分别写入段 A 和段 B。不是把两段全部塞进同一个 Sample，也不是把段字典直接改名为 Sample。

**3. 返回段循环：归属、奖励字段与收集（186–192）**

```python
    sample.metadata["parent_traj_id"] = sid  # 同一条原始轨迹的 Sample 共享归属。
    sample.metadata["segment_index"] = int(segment.get("segment_index", 0))  # 当前段号。
    if i != last_idx:
        sample.reward = 0.0  # 当前语句只给非末段设置 0。
    out.append(sample)
return out
```

这些语句发生在 write_sample_from_segment 返回之后。此时仍使用刚才那份已填写的 sample，依次补归属、调整奖励字段、追加到 out。

1. parent_traj_id 保存原始轨迹 ID；一个任务产生多段，不能仅因形成多个 Sample 就把它们当作多次独立答题。
2. segment_index 保存每份 Sample 的段位置；共同 rollout_id 已在本轮循环开头设置。
3. 非末段 reward 设为 0.0，末段在这里不被改写。常见模板 reward=None 时，末段保留 None，供后续奖励流程处理；这不是本函数已经评测出“前面几段做错了”。完整奖励计算/传播算法当前不下钻。
4. 每轮 out.append(sample) 收下该段的副本；全部完成后 return out，generate 的 result 接住列表。

两段正常例子，假设模板 index=7、reward=None，会话 ID 为 run-a：

| 返回样本 | rollout_id | parent_traj_id | segment_index | 当前 reward |
| --- | --- | --- | --- | --- |
| Sample A | 7 | run-a | 0 | 0.0 |
| Sample B | 7 | run-a | 1 | None |

这是静态数据形状示意，不是两次任务的评测结果。如果模板已有 reward，末段保留的就是该值，不能无条件声称末段一定是 None。

下一处返回 generate 的 result 赋值处，确认其为 Sample 列表；外层 return 交回之前仍需执行 finally，属于 Step 009 的后续范围。

| 下一处 | 读完返回 |
| --- | --- |
| write_sample_from_segment（artifacts/samples.py:291） | 回到当前段循环，接着 parent_traj_id 与 segment_index 的写入 |
| 本函数 return out | generate 的 result 接住列表；外层 finally 尚未执行 |

</details>

<details>
<summary id="card-_run_partition"><code>_run_partition</code></summary>

[`dressage/integrations/harbor/rollout.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/rollout.py#L675)

**使用场合**　需要为当前分区中的工作创建并运行 Harbor Job，再将结果归回原工作组。

**具体内容**　为分区创建临时 Harbor Job，建立 Trial 与模板的对应关系并挂接 Dressage 插件；运行 Job 后取出最终结果与轨迹 bundle，转换 Sample，按原组返回。

**本场景的输入与输出**

**Step 015 当前接续：Sample 转好后，整组能不能采用？**

源码位置：rollout.py:809–879。`outcome` 是原工作组的结果容器；多个 Trial 的转换结果可能归入同一组。以下代码为正常路径教学节选，省略错误文本及路由统计参数。

**① 收下每次尝试的结果，归入原来的组。**

```python
outcome.bundles.append(bundle)
outcome.final_keys.append((bundle.trial_name, bundle.trial_id))
converted = _bundle_samples(...)           # 刚刚读过的适配层
outcome.samples.extend(converted)          # 把返回的各份 Sample 加进组列表
outcome.versions = tuple(
    dict.fromkeys((*outcome.versions, *bundle.observed_weight_versions))
)
```

同一组保存三类内容：可训练的 Sample、对应尝试的身份，以及出现过的权重版本。`final_keys` 此时只是组内收集到的身份；后面组失败时，不会进入最终 selected_keys。

**② 检查整组：轨迹数量齐不齐，版本是否满足配置。**

```python
expected_attempts = len(partition[0].templates)
for item in partition:
    outcome = outcomes_by_position[item.position]
    if outcome.succeeded:
        parents = {
            _metadata(sample).get("parent_traj_id")
            for sample in outcome.samples or []
        }
        if len(parents) != expected_attempts:
            outcome.error = HarborRolloutError(...)  # 轨迹数量不符
            outcome.samples = None
        elif (
            config.training.require_single_weight_version
            and len(outcome.versions) != 1
        ):
            outcome.error = HarborRolloutError(...)  # 要求单版本但不满足
            outcome.samples = None
```

这里 `outcome.succeeded` 实际只检查 `error is None and samples is not None`，不是另一个昂贵的验证函数。前面转换已失败的组不再做这段检查。预期数量由源码取当前 partition 第一组的模板数，不是直接比较 Sample 个数。

为什么要用 parent_traj_id？**一次尝试可展开为多份 Sample，不能把 Sample 数量当成尝试数量。**

```text
假设本组预期 2 次尝试：
尝试 A → Sample A0、A1 → parent_traj_id 都为 A
尝试 B → Sample B0    → parent_traj_id 为 B

共有 3 份 Sample，但 parents = {A, B}，表示 2 条轨迹，数量符合预期。
```

这是静态示意。版本条件另行检查：开启单版本要求时，本组收集到的版本必须恰好只有一个。未开启时跳过这一条。

**③ 只登记通过检查的组，然后按原组顺序返回。**

```python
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
await artifact_store.write_job_manifest(
    result, final_keys=selected_keys, state=manifest_state, ...
)
# 源码随后补 routing_tasks，再返回：
return [outcomes_by_position[item.position] for item in partition]
```

这里接上 on_job_end 推迟的最终登记。返回列表仍保留各组结果位置：成功组带 Sample，失败组带 error，不是只返回成功 Sample 的扁平列表。后续重试不在本轮展开。

以下保留本函数的历史全程记录；本轮不从头重读。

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

<details>
<summary id="card-harborartifactstore-write_job_manifest"><code>HarborArtifactStore.write_job_manifest</code></summary>

[`dressage/integrations/harbor/artifacts.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/artifacts.py#L537)

**使用场合**　各次尝试的 bundle 已保存，外层已经转换 Sample 并检查整组；现在传入成功组的尝试身份，登记最终选择。

**具体内容**　更新本 Job 各 bundle 的选用状态，组织最终结果索引；磁盘模式下写 bundle、最终指针和 manifest，最后标记该轮登记完成。

**本场景的输入与输出**

**先接调用方的数据流**：下面属于 `_run_partition`；直到 `await` 才进入当前函数。组检查修改 outcome，随后计算名单和状态，最后交给 Store 登记。

```python
# 进入这里时：
# outcome.samples    = 这组转换好的 Sample
# outcome.final_keys = 这些结果对应的 (trial_name, trial_id)
# ArtifactStore      = 已保存各次尝试的 bundle

# 1. 检查整组；不通过就设置 error，并将 samples 置为 None。
#    检查轨迹数量与配置要求的权重版本；具体语句省略。

# 2. 从成功组中提取身份，得到“采用名单”；此处不修改 Store。
selected_keys = [
    key
    for outcome in outcomes_by_position.values()
    if outcome.succeeded
    for key in outcome.final_keys
]
# 例：A 成功、B 失败 → 这里只留下 A 的尝试身份。

manifest_state = (
    "completed"
    if all(outcome.succeeded for outcome in outcomes_by_position.values())
    else "partial"
)
# 同一个例子 → "partial"；不是根据 reward 高低判断。

# 3. 进入当前函数：把决定交给 Store，更新 bundle 的选用状态。
await artifact_store.write_job_manifest(
    result,                     # JobResult：指明哪份 Job。
    final_keys=selected_keys,    # 采用哪些尝试；内容没变，只是参数名不同。
    state=manifest_state,       # 所有组成功，还是部分失败。
    # 路由统计参数省略。
)

# 4. 回到调用方：成功组和失败组都按原位置返回。
#    原码在返回前还补充路由摘要，这里省略。
return [outcomes_by_position[item.position] for item in partition]
```

以上是正常路径的源码裁剪，A/B 为教学示意。`outcome.succeeded` 判断的是 `error is None and samples is not None`。名单计算不会删掉失败组，也不会把名单本身变成 Sample。

**返回边界**：磁盘模式返回 manifest 的 Path，内存模式返回 None；找不到 Job 身份也返回 None。当前调用方不接收这个返回值，继续返回的是原来的各组 outcome。选中的 bundle 保留原 trainable 值；未选中的标为 superseded，并设 trainable=False，不删除已有结果。

</details>

{{< reading-card-navigation >}}
