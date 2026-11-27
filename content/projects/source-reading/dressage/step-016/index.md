---
title: "016 · 回看一次取消或失败，核对清理与结果归属"
weight: 17
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

**在已经走通的正常主线上选一次可控取消，观察异常怎样传播，环境、路由和产物怎样收尾。**

### 2. 指挥官、入口条件与边界

1. **入口**：回到 [Trial.run:601](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L601) 的运行中阶段及 CancelledError 分支；先选一项 Trial 运行期间取消其 Job 调用的情景，不同时展开所有超时和重试。
2. **已有输入**：正常环境、Agent 执行及结果路径已能定位；Step 013 的基本 stop/超时合同已有验证或明确待验证项，Step 015 已知训练与评测结果边界。
3. **停止位置**：能区分取消请求、调用栈退出、后台清理完成和远端资源释放；核对被取消尝试是否被错误选作可训练结果。
4. **额外分支**：如要验证重试，另选一种返回 TrialResult.exception_info 的普通执行失败。外部取消重新抛出，不画成进入队列重试循环的必然下一步。

### 3. 整体位置与本步阅读

#### 3.1 本步在 Harbor 接入主线中的位置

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

#### 3.2 一次外部取消怎样完成收尾并继续传播

<a id="current-reading"></a>
**本轮阅读已收束。** 本步沿普通单步 Trial，结果已初始化、START 已通知、环境已准备。假设 Agent 执行期间收到一次外部取消，后续清理正常完成。已核对源码，实际运行与远端资源释放仍待验证。

**阅读顺序**　[1] 记录取消 → [2] 通知插件 → [3] 恢复输出 → [4] 重抛 → [5] END 收尾 → [6a] 文件脱敏 → [6b] 关闭日志 → 取消向上传播。图中 `⇒` 表示事件进入已登记的插件回调。

左栏标阅读位置，中栏跟调用与返回，右栏看结果交给谁。

{{< reading-scope-handoffs "dressage/topics/02-harbor-integration/steps/step-016-cancellation-and-retries" >}}

| 阅读顺序与入口 | 函数卡定位 | 本轮看清什么、返回哪里 |
| --- | --- | --- |
| **[1] 记录取消原因 · 已讨论** | [Trial._record_exception 函数卡](#card-trial-_record_exception) | 看 exc 怎样变成 exception_info，并写入 traceback 文件；已有记录则保留。读完返回 Trial.run 的 [2]，不继续下钻格式化。 |
| **[2] 通知取消回调 · 已讨论** | [DressageHarborPlugin._on_cancel 函数卡](#card-dressageharborplugin-_on_cancel) | 只追 _on_cancel 的取消标记及必要 quiesce，返回 [3]；不扩展通用分发机制。 |
| **[3] 关闭桥接、恢复输出 · 已讨论主干** | [Trial.run：[3] 两个清理调用](#card-trial-run-cancel-recover) | 无 bridge 时关闭调用直接返回；单步恢复包括输出同步、产物收集和停止环境。正常完成后接 [4]，不下钻传输实现。 |
| **[4] 继续传播取消 · 已讨论** | [Trial.run：[4] raise](#card-trial-run-cancel-reraise) | 重抛前进入 finally 的 [5]，不走正常返回。 |
| **[5] 主要收尾与 END · 已讨论主干** | [Trial._finalize 本步函数卡](#card-trial-_finalize) · [接 Step 018 的后端 stop](/projects/source-reading/dressage/step-018/) | 接清停止环境、END 与插件取消分支；跳过训练 bundle 提交，仍尝试关闭，然后接 [6]。 |
| **[6a] 脱敏结果文件 · 已讨论** | [Trial._scrub_jobs_dir 函数卡](#card-trial-_scrub_jobs_dir) | 看清已知敏感值从配置收集、当前 Trial 文本文件如何被替换；文件保留。返回 Trial.run 的内层 finally，接 6b。 |
| **[6b] 关闭本次日志 handler · 已讨论** | [Trial._close_logger_handler 函数卡](#card-trial-_close_logger_handler) | 看 removeHandler → close → 清空引用；返回 Trial.run，清理正常完成后取消继续传播。 |

编号是同一条取消路径的观察点；[2]、[5] 内部经已登记回调连接 Dressage 插件。骨架表示教学裁剪，不保证所有清理调用都成功；清理异常可能改变最终传播的异常。

**停止位置**：能说明“取消被接住后仍会向上传播、最终清理由谁承担、取消尝试为何不进入正常训练 bundle 提交”。到这里即可转向实践；不要求读完所有关闭函数。再次取消或清理异常可能改变结果，源码存在 finally 不等于已证明远端资源释放成功。

{{< step-reading-panes stage="… → Trial.run" scopeColumns="true" readingPositions="true" tables="0" aliases="self._record_exception=Trial._record_exception,self._finalize=Trial._finalize,_finalize=Trial._finalize,self._scrub_jobs_dir=Trial._scrub_jobs_dir,self._close_logger_handler=Trial._close_logger_handler,self._close_bridge=card-trial-run-cancel-recover,self._recover_outputs=card-trial-run-cancel-recover,raise=card-trial-run-cancel-reraise" scopeHandoffs="dressage/topics/02-harbor-integration/steps/step-016-cancellation-and-retries" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-trial-run"><code>Trial.run</code></summary>

[`harbor/trial/trial.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L601)

**使用场合**　Dressage 已创建 Harbor Job 并挂接插件；Job 通过其调度器运行一次 Trial。这里研究其中一份任务与一个 Agent 的尝试。

**具体内容**　建立结果记录、准备与执行、最终收尾；正常到达末尾时返回 TrialResult，本步取消路径则记录异常、通知回调，经 finally 后继续传播取消。

**本场景的输入与输出**

**Step 016 当前：收到取消后，怎样收尾并继续传播？**

**进入时**：Trial 已持有 config、task、agent 和环境对象，回调已登记；假设在 `_run()` 中收到一次取消。当前只看清理正常完成的路径，Harbor v0.25.0 与 Dressage 的跨版本运行仍未验证。

**交出什么**：本次结果记录会被更新；清理正常完成后向上抛出 CancelledError，调用者不会在这条路径接到正常返回的 TrialResult。

下面与 scope 3.2 使用同一份骨架、同一套 [1]–[6] 编号；这里是源码裁剪，不是完整实现。

```python
# 已完成结果初始化和 START 通知；本轮省略普通 Exception 分支与日志。
try:
    await self._prepare()
    if not self.config.install_only:
        await self._run()               # 假设在这里收到一次取消。
except asyncio.CancelledError as exc:
    self._record_exception(exc)         # [1] 记录取消原因。
    await self._emit(TrialEvent.CANCEL)  # [2] 通知取消回调。
    await self._close_bridge()          # [3] 关闭桥接、恢复已有输出。
    await self._recover_outputs()       # 单步实现还会收集产物并停止环境。
    raise                              # [4] 继续传播，但先经过 finally。
finally:
    try:
        await self._finalize()          # [5] 主要收尾与 END 通知。
    finally:
        try:
            self._scrub_jobs_dir()      # [6] 尝试脱敏，随后关闭日志。
        finally:
            self._close_logger_handler()
# 原函数末尾还有 return self.result；取消路径不走这个正常返回。
```

**[1] 记录取消原因 · 已讨论**：进入 Trial._record_exception 函数卡，看捕获的 exc 怎样写进结果对象和异常文本文件；已有异常则保留。返回后接 [2]，当前调用不负责清理或重抛。

**[2] 通知取消回调 · 已讨论**：进入 DressageHarborPlugin._on_cancel。`_emit(CANCEL)` 依次等待已登记回调。Dressage 的 `_on_cancel` 标记取消并按需 quiesce，不在这里完成最终提交和关闭；回调结束后回到 [3]。不展开通用事件分发或网关内部。

<strong id="card-trial-run-cancel-recover" tabindex="-1">[3] 关闭桥接、恢复输出 · 已讨论主干</strong>：执行已被取消，接下来尽量保留已经产生的输出，再收尾环境；不是重新运行 Agent 或恢复解题。

```python
await self._close_bridge()
await self._recover_outputs()
```

**先处理可选的 bridge。** Harbor 的 BaseBridge 用协议连接 user agent 与目标 agent，不是这里的 Dressage Gateway/Proxy。启用且已开始 setup 时，关闭流程会在 bridge ready 的条件下尝试导出交互轨迹，再执行 teardown。当前选择没有 user-agent bridge 的普通 SingleStepTrial，所以 `_close_bridge` 直接返回，不下钻其清理 Task。

**再进入 SingleStepTrial._recover_outputs。** 三句源码顺序不变（single_step.py:57–60）：

```python
await self._sync_agent_output(self.result)  # 取回日志，并补本次 Agent 结果信息。
await self._collect_artifacts(stop_main_before_sidecars=False)  # 收集已产出的任务文件。
await self._stop_agent_environment()       # 委托后端停止环境，按配置决定删除。
```

| 动作 | 具体保留或改变什么 |
| --- | --- |
| `_sync_agent_output(self.result)` | 调用日志下载；需要时由 Agent 补充结果上下文，model_usage 缺失时尝试从 trajectory.json 加载。配置 user agent/bridge 时还有对应补充。不是重新请求模型，也不是这里读取 Proxy 的训练 segments。 |
| `_collect_artifacts(...)` | 收集约定目录及配置指定的任务文件，例如代码修改、报告等。只收集存在且符合配置的产物，不保证所有工作区修改都自动带回；已经收集则跳过。 |
| `_stop_agent_environment()` | 将执行环境的停止/删除工作交给实际 Environment 后端。日志与产物的恢复安排在它之前，以免先关闭环境而无法取回。 |

**两层分工：Trial 决定何时收尾，Environment 后端负责具体怎样停止。**

```text
Trial._stop_agent_environment()
    → 检查停止标记、组织 shield 等待和异常处理
    → self.agent_environment.stop(delete=...)
         → 实际后端执行停止/删除请求
```

以后接 Agent Sandbox，需要在 Environment 的 `stop()` 实现中映射具体沙箱资源清理；不是另写一个后端 `_stop_agent_environment()`。

停止环境的核心委派（trial.py:2039 起，省略状态判断和异常处理）：

```python
await asyncio.shield(
    self.agent_environment.stop(delete=self.config.environment.delete)
)
```

`delete` 是停止时是否删除环境的请求；具体支持与效果由后端决定，不能把这句直接等同于“已经删除 Kubernetes Pod”。`shield` 用于避免等待者的取消直接连带取消这次 stop 操作。停止方法还记录 `_is_agent_environment_stopped`，后续 `_finalize` 再调用时可跳过重复操作；但取消或异常分支也会设置标记，因此标记不能证明远端资源释放成功。

**一句话串起来：有桥接先收尾桥接 → 尽量取回日志/结果信息和文件产物 → 停止执行环境。** 三步正常完成后，回到 [4] 的 raise，再进入 [5] 的 finally；这些恢复语句顺序执行，不保证某一步出错后其余恢复步骤仍全部执行，外层 finally 仍负责后续收尾。

来源：BaseBridge（bridges/base.py:11）；Trial._create_bridge:526、_sync_agent_output:1167、_cleanup_bridge:1950、_close_bridge:2007、_stop_agent_environment:2039。均为 Harbor v0.25.0 静态核对，未运行取消或资源回收实验。

<strong id="card-trial-run-cancel-reraise" tabindex="-1">[4] 继续传播取消</strong>：裸 `raise` 重新抛出当前异常，但离开函数前先执行 [5]、[6]；不会直接跳过清理。

本步独立入口：Trial._finalize 函数卡，读完返回这里继续外层清理。

**[5] 主要收尾与 END**：`_finalize` 正常收尾时停止环境、保存结果并发出 END；插件的 `_finalize_attempt` 在取消分支跳过训练 bundle 提交，但仍进入其 finally 关闭尝试。随后接 [6]。

**[6] 最后处理两件事：文件脱敏、关闭本次日志输出**

```python
try:
    await self._finalize()
finally:
    try:
        self._scrub_jobs_dir()         # 处理已保存文件中的已知敏感值
    finally:
        self._close_logger_handler()  # 移除并关闭本 Trial 的文件日志 handler
```

具体方法现在分别记录在独立卡中，按调用顺序阅读：

| 当前调用 | 函数卡 | 返回位置 |
| --- | --- | --- |
| 6a. 脱敏本地结果文件 | Trial._scrub_jobs_dir | 回到内层 finally，继续 6b |
| 6b. 关闭本次日志 handler | Trial._close_logger_handler | 回到 Trial.run；清理正常完成后继续传播取消 |

两者都正常完成时，本次取消继续向上传播，不走末尾 return self.result。清理异常可能改变最终传播的异常；未进行实际运行验证。

</details>

<details>
<summary id="card-trial-_record_exception"><code>Trial._record_exception</code></summary>

[`harbor/trial/trial.py`](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L669)

**使用场合**　Trial.run 已捕获 CancelledError，在通知插件前留下这次取消的诊断资料。

**具体内容**　已有异常记录就直接返回；否则填写 TrialResult 的异常字段，并向异常文本文件写入 traceback。

**本场景的输入与输出**

**带着什么进入？** `exc` 是父函数捕获的取消异常；`self.result` 是这次 Trial 已有的结果对象。本例假设它的 `exception_info` 还没有填写。

**要解决的问题**：任务被取消了，怎样留下一份可以查到类型、原因和调用栈的记录？

下面保留全部业务语句，仅省略已有异常时的 debug 日志：

```python
def _record_exception(self, exc: BaseException) -> None:
    if self.result.exception_info is not None:
        # 已有第一份异常记录，不覆盖，也不重写下面的异常文件。
        return

    self.result.exception_info = ExceptionInfo.from_exception(exc)
    # 修改内存中的结果对象：异常类型、消息、traceback、发生时间。

    self.paths.exception_message_path.write_text(traceback.format_exc())
    # 把当前 except 上下文的 traceback 写入这次 Trial 的异常文本文件。
```

**发生了什么变化？** 假设传入的是无附加消息的 `CancelledError()`，静态示意如下：

```text
调用前：self.result.exception_info = None
调用后：self.result.exception_info
          exception_type      = "CancelledError"
          exception_message   = ""
          exception_traceback = 当前异常的 traceback 文本
          occurred_at         = 记录时的 UTC 时间

同时：exception_message_path 指向的文件写入 traceback 文本。
返回：None；父函数继续执行 _emit(CANCEL)。
```

这里没有返回一个新 TrialResult，而是修改已有对象；完整结果文件由后续收尾保存。它也不发出取消、不清理环境、不执行 raise。`traceback.format_exc()` 读取的是当前正在处理的异常上下文，本例正处于父函数的 except 中。

</details>

<details>
<summary id="card-dressageharborplugin-_on_cancel"><code>DressageHarborPlugin._on_cancel</code></summary>

[`dressage/integrations/harbor/plugin.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/plugin.py#L731)

**使用场合**　Harbor 已捕获取消并记录异常，现在通知此前登记的 Dressage 插件。

**具体内容**　找到这次尝试的记录，标记取消和异常状态；如果模型交互仍活跃，等待路由静止。

**本场景的输入与输出**

**输入**：event 携带被取消 Trial 的身份等信息；插件已有对应 AttemptRecord。它与上一步 Harbor 的 TrialResult 是不同对象。

**本段要解决的问题**：Harbor 已知道取消了，怎样让 Dressage 后续的模型路由和结果提交也知道？

下面保留全部业务语句，只改写末尾解释注释：

```python
async def _on_cancel(self, event: Any) -> None:
    record = self._record_for_event(event)  # 找到对应尝试的已有记录。
    if record is None:
        return
    record.cancel_requested = True        # END 收尾将据此跳过正常 bundle 提交。
    record.poisoned = True                 # 标记这次尝试处于异常状态。
    if record.phase is AttemptPhase.ACTIVE:
        await self._quiesce(record)        # 模型交互仍活跃时，让路由进入静止流程。
    # 此处不 finalize/read/close/rotate；最终清理由后面的 END 负责。
```

**前后变化**（教学场景：找到记录，原先两个标记均为 False）：

```text
record.cancel_requested: False → True
record.poisoned:         False → True
活跃的模型路由：         调用 _quiesce 并等待其处理
返回：                   None
```

回到 Trial.run 后，继续 `_close_bridge()`、`_recover_outputs()` 和 `raise`。后面的 finally 发出 END 时，`_finalize_attempt` 看到 cancel_requested，跳过训练 bundle 提交，但仍执行关闭尝试的 finally。

这里不是重新发送 Task.cancel，也不表示沙箱已删除。`_quiesce` 的排空细节暂不展开，实际资源状态需运行验证。

</details>

<details>
<summary id="card-trial-_finalize"><code>Trial._finalize</code></summary>

`harbor/trial/trial.py`

**① 再次安排环境收尾：为什么不是重复停止？**

前面的输出恢复可能中途失败，尚未走到停止环境；所以共同收尾入口仍要安排停止。若此前已设置停止标记，`_stop_agent_environment` 会直接返回，避免重复委派后端。

当前无 bridge，`_close_bridge` 直接返回。外层 `finally` 让桥接关闭发生异常时，仍尝试停止环境。

**② 保存结果：与 recover_outputs 收集输出有什么不同？**

这里不重新下载日志或收集任务文件，而是把**已经存在的 `self.result`** 补上结束时间，写成结果 JSON。本次取消信息此前已由 `_record_exception` 记录在其中。

```text
_recover_outputs：从执行环境尽量收回已有日志、文件产物
_finalize：给现有 TrialResult 补结束时间，并写入 result.json
```

两者使用的是同一次 Trial；这里没有重新执行 Agent 或重新评测。写入 Harbor 的结果文件，也不等于提交了可训练的 Dressage bundle。

**③ 通知结束：为什么保存结果后还要发 END？**

保存文件让结果留下来；`_emit(TrialEvent.END)` 则让**提前登记的其他组件执行自己的收尾**。它组装带有当前结果的事件，并逐个等待回调完成。

**END 只表示尝试结束，不表示成功。** 本次插件此前已收到 CANCEL；进入相应取消路径时，不会因收到 END 就正常提交训练 bundle。

</details>

<details>
<summary id="card-trial-_scrub_jobs_dir"><code>Trial._scrub_jobs_dir</code></summary>

`harbor/trial/trial.py`

**① 处理什么：文件留下，敏感值替换**

它从 Agent、Verifier 的环境配置及明确指定的凭据中收集待替换值，再扫描 **self.paths.trial_dir，即当前 Trial 的目录**；不是删除整个 jobs 目录。文本内容经 scrub_file_text 处理，发生变化才写回。

静态示例，下面的值为虚构字符串：

```text
已识别的敏感值：demo-secret-abc
原文件：Authorization: Bearer demo-secret-abc
处理后：Authorization: Bearer [REDACTED]
```

文件和其他内容继续保留。没有收集到敏感值则直接返回；这是基于已收集值的替换，不保证自动识别文件中一切未知敏感信息。

**② 核心动作：找敏感值 → 扫描文件 → 有变化才写回**

教学裁剪：下面只保留扫描后的核心语句，敏感值收集、文件探测和异常分支已省略。

```python
ordered_secrets = sorted(secrets, key=len, reverse=True)
# 在 self.paths.trial_dir.rglob("*") 的循环内，筛选可处理文件之后：
text = path.read_text()
scrubbed = scrub_file_text(path, text, ordered_secrets)
if scrubbed != text:
    path.write_text(scrubbed)
```

敏感值按长度降序处理，避免先替换短片段而影响更长值的匹配。副作用是更新部分本地文本文件，不创建新的 TrialResult，也不删除结果目录。

**③ 读完回哪里？**

回到 Trial.run 第[6]段的内层 finally，继续 Trial._close_logger_handler。即使当前脱敏方法抛错，调用方也会尝试关闭日志处理器。

</details>

<details>
<summary id="card-trial-_close_logger_handler"><code>Trial._close_logger_handler</code></summary>

`harbor/trial/trial.py`

**① 怎样停止本 Trial 的文件日志输出？**

**这里收尾的是本 Trial 的 FileHandler，不是分析、修改或删除日志内容。** 它此前由 `_init_logger` 创建，负责把日志写入本次日志文件。

源码全文（trial.py:1225–1231），仅增加注释：

```python
def _close_logger_handler(self) -> None:
    if self._log_handler is None:                 # 没有 handler：无需关闭；重复调用也可返回
        return

    self.logger.removeHandler(self._log_handler) # 卸下这个输出渠道；不关闭 logger 或其他 handler
    self._log_handler.close()                    # 关闭文件写入资源；已有日志文件仍保留
    self._log_handler = None                     # 清空本 Trial 保存的引用
```

**② 读完回哪里？**

返回 Trial.run。当前取消且清理正常完成的路径，到这里已完成最后一项清理，原 CancelledError 随后继续向上传播，不走末尾 `return self.result`。

若清理抛出新异常，最终传播的异常可能改变；不能用 finally 的存在推断每项清理一定成功。

</details>

{{< reading-card-navigation >}}
