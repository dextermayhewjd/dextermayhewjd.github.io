# 01 · Dressage Step 016：回看一次取消或失败，核对清理与结果归属

[主题入口](../../README.md) · [项目进度](../../../../README.md) · [前一范围](../step-015-harbor-results-and-samples/01-scope.md) · [下一范围](../step-017-integration-validation/01-scope.md)

> 状态：2026-11-17，本轮单次取消且清理正常完成的源码阅读已收束；未运行验证。普通失败重试、再次取消与清理异常仍按需回查，不新增必读辅助函数。

## 1. 阅读目标

**在已经走通的正常主线上选一次可控取消，观察异常怎样传播，环境、路由和产物怎样收尾。**

## 2. 指挥官、入口条件与边界

1. **入口**：回到 [Trial.run:601](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L601) 的运行中阶段及 CancelledError 分支；先选一项 Trial 运行期间取消其 Job 调用的情景，不同时展开所有超时和重试。
2. **已有输入**：正常环境、Agent 执行及结果路径已能定位；Step 013 的基本 stop/超时合同已有验证或明确待验证项，Step 015 已知训练与评测结果边界。
3. **停止位置**：能区分取消请求、调用栈退出、后台清理完成和远端资源释放；核对被取消尝试是否被错误选作可训练结果。
4. **额外分支**：如要验证重试，另选一种返回 TrialResult.exception_info 的普通执行失败。外部取消重新抛出，不画成进入队列重试循环的必然下一步。

## 3. 整体位置与本步阅读

<a id="whole-flow"></a>

### 3.1 本步在 Harbor 接入主线中的位置

沿用 Step 015 的公共调用树。★ 标出本步的五个观察位置。场景是 Agent 运行期间外部取消 Job；右栏保留正常路径的交接说明，以便对照本次取消从哪里离开主线。

```text
阅读位置  	阶段　　              	调用树                                              	公共交接说明
　　　　　	Slime 发起 rollout　　	generate_rollout_harbor_sync                     	# Slime 从配置的入口发起一批任务。
　　　　　	Dressage 组织批次     	├─ _run_harbor_rollout                           	# 组织整批工作，接回各轮结果，恢复样本组顺序。
　　　　　	　　　　              	│  ├─ _run_round → _run_partition                	# 按运行配置分区，每个分区运行一个 Harbor Job。
　　　　　	　　　　              	│  │  ├─ await plugin.on_job_start(job)          	# Job 运行前，插件挂接路由与生命周期回调。
★ 取消 Job	Harbor 执行任务       	│  │  ├─ result = await job.run()                	# Dressage 在这里等待该分区的 JobResult。
　　　　　	　　　　              	│  │  │  ├─ _run_trials_with_queue               	# 将待运行配置交给队列，等待各次尝试的结果。
★ 接住取消	　　　　              	│  │  │  │  └─ … → Trial.run                     	# 以下展开其中一次尝试。
　　　　　	　　　　              	│  │  │  │     ├─ _prepare
　　　　　	　　　　              	│  │  │  │     │  ├─ … → Environment.start
　　　　　	　　　　              	│  │  │  │     │  └─ … → Agent.setup
　　　　　	　　　　              	│  │  │  │     ├─ _run
★ 中断点  	　　　　              	│  │  │  │     │  ├─ _run_agent                  	# Agent 执行期间，经 Gateway 和 Dressage Proxy 请求模型。
　　　　　	　　　　              	│  │  │  │     │  ├─ _collect_artifacts
　　　　　	　　　　              	│  │  │  │     │  └─ _run_verifier
★ 收尾    	　　　　              	│  │  │  │     └─ finally → _finalize            	# 收尾并保存本次尝试的结果。
★ END     	　　　　              	│  │  │  │                  END ⇒ plugin._on_end 	# 插件收到一次 Trial 的结束事件。
　　　　　	　　　　              	│  │  │  └─ return self._job_result              	# Job 汇总 TrialResult，将 JobResult 交回 _run_partition。
　　　　　	Dressage 交回样本     	│  │  ├─ await plugin.on_job_end(result)         	# job.run() 已返回，插件收到整个 Job 的结果。
　　　　　	　　　　              	│  │  └─ … → _bundle_samples(...)                	# 将尝试的轨迹转换为训练样本。
　　　　　	　　　　              	│  └─ return ordered, metrics                    	# 排好序的样本组与指标交回批量入口。
　　　　　	　　　　              	└─ return RolloutFnTrainOutput(...)              	# Slime 接回整批样本组与指标。
```

**本步顺序**　`Trial.run` 的 `except` [1–4] → `_finalize` 与 END [5] → 回到 `Trial.run` 的 `finally` [6a–6b] → `CancelledError` 向上传播。

<a id="reading-navigation"></a>

### 3.2 一次外部取消怎样完成收尾并继续传播

<a id="current-reading"></a>
**本轮阅读已收束。** 本步沿普通单步 Trial，结果已初始化、START 已通知、环境已准备。假设 Agent 执行期间收到一次外部取消，后续清理正常完成。已核对源码，实际运行与远端资源释放仍待验证。

**阅读顺序**　[1] 记录取消 → [2] 通知插件 → [3] 恢复输出 → [4] 重抛 → [5] END 收尾 → [6a] 文件脱敏 → [6b] 关闭日志 → 取消向上传播。图中 `⇒` 表示事件进入已登记的插件回调。

左栏标阅读位置，中栏跟调用与返回，右栏看结果交给谁。

<!-- scope-trees:start -->

```text
     　　　　	Trial.run                                  					一次 Trial 的指挥官。
     运行中　	├─ try → await self._run()                 					Agent 执行期间，CancelledError 沿调用栈回到这里。
     　　　　	│
     接住取消	├─ except asyncio.CancelledError as exc    					进入同一次 Trial 的取消分支。
[1]  记录原因	│ 	├─ self._record_exception(exc)             				首次记录 exception_info，并写出 traceback。
[2]  通知插件	│ 	├─ await self._emit(TrialEvent.CANCEL)     				Harbor 等待已登记的取消回调。
     　　　　	│ 	│ 	⇒ DressageHarborPlugin._on_cancel          			标记 cancel_requested、poisoned；处于 ACTIVE 时调用 _quiesce。
     　　　　	│ 	│ 	←                                          			回调完成，回到 Trial.run 的 [3]。
[3]  恢复输出	│ 	├─ await self._close_bridge()              				没有 bridge 时直接返回。
     　　　　	│ 	├─ await self._recover_outputs()           				单步实现依次同步 Agent 输出、收集产物、尝试停止环境。
[4]  重抛　　	│ 	└─ raise                                   				原异常待传播，离开 Trial.run 前先执行下方 finally。
     　　　　	│
     共同收尾	└─ finally
[5]  结束尝试	  	├─ try → await self._finalize()            				关闭 bridge、检查环境停止状态、写入本次 TrialResult。
     　　　　	  	│ 	└─ await self._emit(TrialEvent.END)        			结果文件写入之后通知插件。
     　　　　	  	│ 	  	⇒ DressageHarborPlugin._on_end             		等待本次收尾 Task。
     　　　　	  	│ 	  	  	└─ _finalize_attempt(...)                  	已标记取消：跳过训练 bundle 提交，仍执行路由清理。
     　　　　	  	│ 	←                                          			END 回调和 _finalize 完成，回到 Trial.run。
     　　　　	  	└─ finally                                 				回到 Trial.run，完成本地文件与日志收尾。
[6a] 文件脱敏	  	  	├─ try → self._scrub_jobs_dir()            			尝试替换本次 Trial 文本文件里的已知敏感值。
[6b] 关闭日志	  	  	└─ finally → self._close_logger_handler()  			移除并关闭本次日志 handler。
     离开函数	↑ CancelledError                           					回到等待 trial.run() 的调用方。
```

Harbor 在 [5] 写入含异常信息的 TrialResult，Dressage 根据 [2] 留下的取消标记跳过训练 bundle 提交。完成 [6b] 后，等待 `trial.run()` 的调用方收到原来的 `CancelledError`。

<!-- scope-trees:end -->

<a id="reading-sequence"></a>

| 阅读顺序与入口 | 函数卡定位 | 本轮看清什么、返回哪里 |
| --- | --- | --- |
| **[1] 记录取消原因 · 已讨论** | [Trial._record_exception 函数卡](02-short-term-memory/functions/harbor/trial/trial.py/Trial._record_exception.md) | 看 exc 怎样变成 exception_info，并写入 traceback 文件；已有记录则保留。读完返回 Trial.run 的 [2]，不继续下钻格式化。 |
| **[2] 通知取消回调 · 已讨论** | [DressageHarborPlugin._on_cancel 函数卡](02-short-term-memory/functions/dressage/integrations/harbor/plugin.py/DressageHarborPlugin._on_cancel.md) | 只追 _on_cancel 的取消标记及必要 quiesce，返回 [3]；不扩展通用分发机制。 |
| **[3] 关闭桥接、恢复输出 · 已讨论主干** | [Trial.run：[3] 两个清理调用](02-short-term-memory/functions/harbor/trial/trial.py/Trial.run.md#cancel-recover) | 无 bridge 时关闭调用直接返回；单步恢复包括输出同步、产物收集和停止环境。正常完成后接 [4]，不下钻传输实现。 |
| **[4] 继续传播取消 · 已讨论** | [Trial.run：[4] raise](02-short-term-memory/functions/harbor/trial/trial.py/Trial.run.md#cancel-reraise) | 重抛前进入 finally 的 [5]，不走正常返回。 |
| **[5] 主要收尾与 END · 已讨论主干** | <a id="trial-finalize"></a>[Trial._finalize 本步函数卡](02-short-term-memory/functions/harbor/trial/trial.py/Trial._finalize.md) · [接 Step 018 的后端 stop](../step-018-harbor-sandbox-backend/01-scope.md#backend-stop) | 接清停止环境、END 与插件取消分支；跳过训练 bundle 提交，仍尝试关闭，然后接 [6]。 |
| **[6a] 脱敏结果文件 · 已讨论** | [Trial._scrub_jobs_dir 函数卡](02-short-term-memory/functions/harbor/trial/trial.py/Trial._scrub_jobs_dir.md) | 看清已知敏感值从配置收集、当前 Trial 文本文件如何被替换；文件保留。返回 Trial.run 的内层 finally，接 6b。 |
| **[6b] 关闭本次日志 handler · 已讨论** | [Trial._close_logger_handler 函数卡](02-short-term-memory/functions/harbor/trial/trial.py/Trial._close_logger_handler.md) | 看 removeHandler → close → 清空引用；返回 Trial.run，清理正常完成后取消继续传播。 |

编号是同一条取消路径的观察点；[2]、[5] 内部经已登记回调连接 Dressage 插件。骨架表示教学裁剪，不保证所有清理调用都成功；清理异常可能改变最终传播的异常。

**停止位置**：能说明“取消被接住后仍会向上传播、最终清理由谁承担、取消尝试为何不进入正常训练 bundle 提交”。到这里即可转向实践；不要求读完所有关闭函数。再次取消或清理异常可能改变结果，源码存在 finally 不等于已证明远端资源释放成功。

<details>
<summary>后续按需：普通失败重试与实际取消验证</summary>

- **普通失败重试是另一种情景**：`TrialQueue._execute_trial_with_retries`（Harbor `queue.py:194`）检查返回结果的 exception_info 与策略，必要时创建新尝试；本轮外部取消不自动进入这条重试路径。
- **实际验证留到接入时**：参考 [环境合同](../step-013-harbor-kubernetes-environment/01-scope.md)、[结果合同](../step-015-harbor-results-and-samples/01-scope.md)，运行一条正常任务作对照，再取消一次，观察进程/环境、路由和最终结果。没有运行条件时明确留作待验，不以更多源码分支代替验证。
- **接续 [Step 017](../step-017-integration-validation/01-scope.md)**：在可运行的接入中检验上述清理责任与结果边界；遇到实际失败，再回到对应实现。

</details>

<details>
<summary>源码版本、历史与验证边界</summary>

- Harbor 使用发布提交 fdba28fc411e47e8765420a1a063b4918fce3def（v0.25.0），本轮按本地 git show 定位相关符号；本地 main 与发布标签有差异，不混用。
- Dressage 源码仍为 3e3142fe8ea07e4504c3b20a936a4c201a3de44c，依赖和运行时门禁仍限定 Harbor 0.18。本文建立接口阅读路线，不表示已经完成升级；具体适配与验证见既有兼容性记录。
- 既有 Agent Sandbox 与 slime_api_data_collecting 的能力按原记录和当前实际分支核对；已有代码、接口声明与真实运行证据分别登记。
- [调整前 scope](references/history/2026-11-12-before-call-order-scope.md)完整保留。本次只改 scope 与导航，不将未读函数提前建卡或标为掌握。

</details>
