---
title: "013 · 完成结果的入队与领取"
weight: 14
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

接上 Step 012 的 Task 注册点，弄清三个时刻：**准备并注册回调 → 任务结束后回调入队 → 消费方调用方法取组**。本步先追踪一组正常完成的结果，保留组编号与结果的对应关系。

**本轮状态：2026-10-26 首轮范围已收束。** 四步的阅读入口和已讨论内容保留在下方；后台入队、上层领取及过滤收集的交接见任务链路总结。具体机制的理解与未知按各函数卡原样保留。

继续沿用本地 AsyncRolloutWorker；生成成功、返回 list，结果中没有 ABORTED/PENDING。本轮不展开异常、取消、中止重试与输入快照复制的内部机制。get_completed_groups 的 queue.Empty 是正常的“已经没有可取结果”停止条件，必须保留。父卡已保留正常入队与交回重试的分支关系；prepare_retry_group 以输入输出为界，复制、分段会话和重试调度内部留白。

### 2. 入口与最小前置

- 从已读 [_loop 的注册行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L222) 进入本步；[_loop 背景卡](#card-asyncrolloutworker-_loop)保留完整旧骨架。
- 两个主读方法是 [_make_done_cb](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L246-L275) 和 [get_completed_groups](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L147-L161)。前者创建回调，返回的 _cb 组织完成处理；后者由消费方另行调用。它们不是彼此直接调用的上下级函数。
- **领取方法的直接调用方是 _generate_rollout_async**：它先取得同一个 worker，再于 [312 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L306-L321) 调用 worker.get_completed_groups(...)。本步已确认用[父函数卡](#card-_generate_rollout_async)保存整体骨架，重点展开 306–336 行的接收、过滤与收集；其他部分只认职责与接口。
- 最小已有数据：gid 是 _loop 的局部组编号；group 是创建该 Task 时的输入组；self.output_queue 是同一个 worker 的完成结果队列。Task 的正常返回值来自已读 generate_and_rm_group。
- [worker 类卡](#card-asyncrolloutworker)仅用于认出对象接口。输入源 data_buffer 与完成队列 output_queue 分开；Sample 字段、线程协调和队列内部继续留白。

### 3. 核心骨架与阅读导航

#### 3.1 整体位置：回调入队与上层领取

**本步 scope 框定的是“完成结果入队 → 上层领取并收集”这段交接。两个 worker 方法是 AsyncRolloutWorker._make_done_cb 和 AsyncRolloutWorker.get_completed_groups。** 后者的直接调用方 _generate_rollout_async 已建立父函数卡：整体保留准备、收集与交付骨架，本轮重点读接收、过滤与收集。

行号来自 `slime/rollout/fully_async_rollout.py`（固定版本 `18868a79`）。图内只标当前需要的“调用 → 定义 → 返回后接续”位置，其余来源放在下方折叠区。

```text
generate_rollout_fully_async（本地 worker 分支）
│
├─ _get_worker：取得 worker，首次创建时启动后台
│   └─ 后台 AsyncRolloutWorker._loop【Step 012 背景】
│       ├─ 创建 Task → generate_and_rm_group
│       ├─ _make_done_cb → 返回 _cb → 登记到 Task【已讨论】
│       └─ Task 结束后：事件循环调用 _cb(done_task)【已讨论，记在父卡】
│           └─ 将 (gid, result) 放入 worker.output_queue
│
└─ run(_generate_rollout_async(...))
    └─ _generate_rollout_async【本轮已展开收集阶段】
        ├─ _get_worker → 取得同一个 worker
        ├─ worker.get_completed_groups(limit=...)  # 调用 312 → 定义 147【已讨论】
        │   ├─ 从 worker.output_queue 取出组记录
        │   └─ 返回 completed 列表
        └─ 接住组记录 → 过滤 → 加入 collected      # 返回后接续：314【本轮展开】
```

本轮从 get_completed_groups **返回 _generate_rollout_async 的调用处**，沿组记录看接收与去向。_cb 负责入队，领取方法由上层主动调用；两侧使用同一个 worker 的 output_queue，运行可以交错进行。领取开始时队列为空，可以直接返回 []。

| 函数 | 本步阅读深度 |
| --- | --- |
| AsyncRolloutWorker._loop | 已读背景；只回看创建 Task 和登记回调的位置 |
| AsyncRolloutWorker._make_done_cb（含内部 _cb） | 已讨论创建并返回回调、完成后的结果处理；共用父卡，重试内部按已有黑箱边界 |
| **AsyncRolloutWorker.get_completed_groups** | **已讨论：完整方法 147–161 行；返回上层继续看组记录的去向** |
| [_generate_rollout_async 父卡](#card-_generate_rollout_async) | 本轮重点：306–336 行的接收、过滤、保留或丢弃及无结果时等待；准备与最终交付只保留骨架，子函数内部留白 |

外层 generate_rollout_fully_async 与 _get_worker 在图中用于定位入口及对象来路，不在这里展开完整实现。

#### 3.2 完整核心骨架

下面把同文件的定义与调用片段放在一个代码块中供定位，**不是可自顶向下执行的独立脚本**。先保留正常完成路径；回调工厂的输入备份、回调的失败分支暂省略，原文见完整源码。保留 gid、group、result、limit，因为它们正是本步要追踪的交接。

```python
# 第一步的调用处：_loop:222，先得到回调函数，再登记它
task.add_done_callback(self._make_done_cb(gid, group))

# 第一步、第二步：_make_done_cb:246–275，创建回调与完成后的处理
def _make_done_cb(self, gid, input_group):
    # 省略 retry_group 的准备，只跟随正常完成路径
    def _cb(done_task):
        # 第二步：Task 结束后执行这段回调
        result = done_task.result()
        self.output_queue.put((gid, result))
    # 第一步：创建阶段返回回调函数
    return _cb

# 第三步：get_completed_groups:147–161，消费方调用时最多取 limit 组
def get_completed_groups(self, limit=None):
    completed = []
    while limit is None or len(completed) < limit:
        try:
            completed.append(self.output_queue.get_nowait())
        except queue.Empty:
            break
    return completed

# 第四步：回到 _generate_rollout_async，父卡进一步展开收集阶段
async def _generate_rollout_async(args, rollout_id, data_buffer):
    worker = _get_worker(args, data_buffer)
    target = args.rollout_batch_size
    collected = []
    # 省略 worker.resume、过滤器准备、日志与统计
    while len(collected) < target:
        for _gid, group in worker.get_completed_groups(limit=target - len(collected)):
            verdict = call_dynamic_filter(...)
            if verdict.keep:
                collected.append(group)
        # 省略本轮无结果时的等待与状态处理
    # 省略最终结果整理与返回
```

第四步展示调用方的局部上下文，选择本地非 straw 的正常接收路径。阅读第三步时先定位这里的调用，再进入 get_completed_groups，读完沿返回值回到调用处；[父函数卡](#card-_generate_rollout_async)继续展开接收、判定、保留或丢弃及等待；不要求逐项深入全函数的依赖。过滤仍由消费方决定；“取走一组”不保证“最终保留一组”。骨架省略的等待、丢弃处理和最终整理不作为可运行实现。

#### 3.3 每次读哪一段、读到什么程度

先接回与本步直接相关的**阅读推进顺序**。下面的“第一步、第二步……”是 Step 013 内部的阅读顺序，与上方代码旁的标记对应；实际源码调用关系看 3.1。

```text
Step 010 · generate_and_rm                    单次生成与奖励
   ↓
Step 011 · generate_and_rm_group              组内并发与汇总
   ↓
Step 012 · AsyncRolloutWorker._loop           持续取组、创建与登记 Task
   ↓
Step 013 · 完成结果的交付
   ↓
第一步 · _make_done_cb：创建并返回回调        已讨论
   ↓
第二步 · 内部 _cb：任务结束后处理结果        已讨论；与第一步共用父卡
   ↓
第三步 · get_completed_groups：领取完成结果  已讨论
   ↓
第四步 · 回到 _generate_rollout_async        已讨论：父卡的接收、过滤与收集
   └─ 已回查 call_dynamic_filter             返回 verdict.keep 的分支
```

前序范围：[Step 010](/projects/source-reading/slime/step-010/) · [Step 011](/projects/source-reading/slime/step-011/) · [Step 012](/projects/source-reading/slime/step-012/)。这条线用于接续阅读，不代表各步骤已全部掌握；实时接续仍见唯一路线。

**本步局部导航：**

| 阅读顺序与入口 | 本段看清什么 | 读完接回哪里 |
| --- | --- | --- |
| [① 创建与登记回调](#card-callback-registration) | _make_done_cb 交出 _cb 函数，登记时任务可以仍在运行 | 回到 _loop 的第 222 行，查看登记位置 |
| [② 任务结束后执行回调](#card-callback-execution) | 正常结果以 (gid, result) 入队；中止或待处理的样本进入[重试分支](#card-callback-retry) | 完成队列保存结果，之后由消费方主动领取 |
| [③ 限量领取组记录](#card-asyncrolloutworker-get_completed_groups) | get_completed_groups 每次移出一个队首记录，达到 limit 或遇空就返回 | 回到 _generate_rollout_async 第 312 行，逐条接收组记录 |
| [④ 接收、过滤与累计](#card-collector-receive) | 取到的组计入 drained，保留的组才计入 collected | 每次判定来自 [call_dynamic_filter](#card-call_dynamic_filter)，收够 target 后离开循环 |
| [④ 内部回查过滤判定](#card-call_dynamic_filter) | 读取已有奖励统计、调用配置的 fn 并统一返回类型 | 回到父函数，按 verdict.keep 决定保留或丢弃 |
| [⑤ 本批整理与交付](#card-collector-finish) | 收够的组和统计交给 finalize_rollout_groups | 按传输模式与过滤配置，交回 output 或 output.samples |

本轮已按以下停止位置收束，详见05 的收束与边界。

**停止位置**：能区分 _make_done_cb 返回的函数、_cb 的入队副作用、get_completed_groups 返回的组记录，以及父函数如何筛选并累计 collected；收够后认出最终整理的交付接口。_cb 留在父函数卡中；不为 put、append、result 或每个局部语句单独建卡。

{{< step-reading-panes tables="1" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-asyncrolloutworker-_make_done_cb"><code>AsyncRolloutWorker._make_done_cb</code></summary>

[`slime/rollout/fully_async_rollout.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L246-L275)

**使用场合**　_loop 刚为一组输入创建 Task，需要安排它结束时怎样交付结果。Task 结束后，生成结果仍需送入 output_queue，才能由上层取组；本函数为这次任务准备对应的完成处理函数。

**具体内容**　外层接收 gid 与 input_group，准备重试背景并返回内层函数 _cb。任务结束后，事件循环调用这个 _cb；本轮正常路径读取结果，再把 (gid, result) 放进同一个 worker 的 output_queue。

**本场景的输入与输出**

**教学构造，静态推导**：gid=7，input_group 有两个输入 Sample；组级生成正常返回 result_group。用对象名表示样本，不展开已有 Sample 字段。结果可能包含生成器返回的分段列表，本方法正常入队时保留其结构，不负责压平。

| 阶段/对象 | 输入 | 返回值或副作用 |
| --- | --- | --- |
| 创建并返回回调：_make_done_cb | self、gid=7、input_group | 返回一个 _cb 函数；此时尚未因这个任务写入结果队列 |
| 任务结束后执行回调：_cb | asyncio 传入已结束的 done_task，其正常返回值为 result_group | output_queue 新增 (7, result_group)；_cb 返回 None |

gid 来自 _loop 的局部计数，不是 Sample.index。input_group 在实际外层函数中用于准备重试背景；它不是稍后从 done_task 取出的结果。

**整体小骨架：创建并返回回调 → 任务结束后执行回调**

这是 _make_done_cb 自身的完整处理骨架，供先连起整体流程。教学剪枝：省略类型注解、Task 取消/异常、返回类型检查，以及重试提交的异常包装；保留重试输入、两个业务去向和 return _cb。具体复制与 helper 内部暂时留白。

```python
def _make_done_cb(self, gid, input_group):
    # 创建阶段：准备重试输入
    retry_group = [sample if isinstance(sample, list) else copy.deepcopy(sample) for sample in input_group]

    def _cb(done_task):
        # 执行阶段（Task 已结束）：取结果；异常与类型检查暂时折叠
        result = done_task.result()

        if any(s.status in (Sample.Status.ABORTED, Sample.Status.PENDING) for s in iter_samples(result)):
            self.data_buffer.add_samples([prepare_retry_group(retry_group, result)])
            return

        self.output_queue.put((gid, result))

    # 创建阶段：交出函数，供调用方登记
    return _cb
```

- **创建并返回回调**：准备 retry_group，定义 _cb，最后 return _cb；调用方用 task.add_done_callback(...) 登记这个函数。
- **任务结束后执行回调**：_cb 接到 done_task，读取 result；有 ABORTED/PENDING 时交回 data_buffer 后返回，否则写入 output_queue。

两阶段对应两次函数调用：_loop 先调用 _make_done_cb，事件循环在 Task 结束后调用 _cb。return _cb 属于第一阶段，内层函数体属于第二阶段；两者之间没有固定的等待时长。下面的①与②沿用这两个阶段。骨架形成过程 · 阶段名称澄清。

<strong id="card-callback-registration" tabindex="-1">① 创建并返回回调：_make_done_cb</strong>

本段看外层返回什么、调用方怎样登记它；初次观察过程。

以下保留外层真实结构，仅用省略号折叠内层函数体。retry_group 的复制先知道用途，不展开机制。

```python
def _make_done_cb(self, gid: int, input_group: list[Sample]):
    retry_group = [sample if isinstance(sample, list) else copy.deepcopy(sample) for sample in input_group]  # [1a]

    def _cb(done_task: asyncio.Task) -> None:
        ...

    return _cb  # [1b]
```

- **[1a]** 为可能的重试保留输入背景；正常结果的交付先不使用这一分支。
- **[1b]** 交出 _cb 函数本身，没有写成 _cb(...)，因此这里没有调用内层函数。

把调用处等价拆开阅读（新增 callback 仅是教学变量，原代码是一行）：

```python
callback = self._make_done_cb(gid, group)
task.add_done_callback(callback)
```

第一次调用准备函数，第二次调用登记函数。_cb 后续由事件循环调用；即使 Task 在登记时已经结束，回调也通过调度执行，不是这行代码直接调用 _cb。

<strong id="card-callback-execution" tabindex="-1">② 任务结束后执行回调：_cb</strong>

教学裁剪：仅保留内层正常路径，省略异常、类型检查与 ABORTED/PENDING 分支。前提是组级生成成功返回 list，成员没有待处理或中止状态。

```python
def _cb(done_task: asyncio.Task) -> None:
    result = done_task.result()                 # [2a]
    self.output_queue.put((gid, result))        # [2b]
```

- **[2a]** done_task 是 asyncio 传入的原 Task；这里读它已经产生的返回值，不再启动生成，也不需要再 await。失败状态如何读取留给之后的分支。
- **[2b]** 以 (gid, result) 为一个队列元素交出整组结果；稍后由 get_completed_groups 领取。

_loop 从 active_tasks 移除完成 Task 与这里保存业务结果是两件事。回调不直接调用消费方法，也不在这里重新评分。

**output_queue 的来路**：它在 AsyncRolloutWorker.__init__:102 中创建，是当前 worker 持有的 queue.Queue；当前 _cb 通过 self 使用这个已有对象。类卡中的最小来源。

<strong id="card-callback-retry" tabindex="-1">按当前追问补充：正常结果与重试结果的去向。</strong> 以下是实际分支的节选，省略重试提交的异常包装；先只看条件与去向，不展开 prepare_retry_group 内部。

```python
if any(s.status in (Sample.Status.ABORTED, Sample.Status.PENDING) for s in iter_samples(result)):
    self.data_buffer.add_samples([prepare_retry_group(retry_group, result)])
    return

self.output_queue.put((gid, result))
```

- 返回的 Sample 中有 ABORTED/PENDING：prepare_retry_group 整理可重试的组，add_samples 把它交回输入源，return 结束本次回调。
- 返回的 Sample 没有这两种状态：走原来的正常路径，结果进入 output_queue。
- 判断对象是返回的 Sample 状态；Task 已经返回结果也可能走重试分支。重试 helper 的输入输出在此定位；异常、取消与保存输入的复制细节继续留白。

</details>

<details>
<summary id="card-asyncrolloutworker-get_completed_groups"><code>AsyncRolloutWorker.get_completed_groups</code></summary>

[`slime/rollout/fully_async_rollout.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L147-L161)

**使用场合**　_generate_rollout_async 正在凑本次需要的组，向本地 worker 领取已经进入 output_queue 的结果。

**具体内容**　连续从队列移出回调写入的 (gid, group)，放入本次返回列表；达到 limit 或遇到空队列就返回。

**本场景的输入与输出**

**教学构造，静态推导**：接上 _make_done_cb 的例子，编号 7 和 8 的组都已入队；本次只剩一组名额，因此 limit=1。下表中的列表用于表示队列内容，真实字段是标准库 queue.Queue。

| 项目 | 内容 |
| --- | --- |
| 调用前队列 | [(7, result_group_7), (8, result_group_8)] |
| 本次参数 | limit=1 |
| 返回值 | [(7, result_group_7)] |
| 调用后队列 | [(8, result_group_8)] |

这里的 1 按组计数，result_group_7 里可以有多个 Sample。领取会从队列移除元素，不只是查看。返回列表仍保留 gid；样本结构保持原样。

在没有新结果入队的同一例子里，如果改为 limit=3，也只返回这两组；队列一开始就空则返回 []。**limit 是上限，不是必须等到的数量。**

**连续源码：取到上限，或者没有可取结果**

以下为原方法的执行体，仅省略签名注解与文档字符串，添加对应标记。

```python
def get_completed_groups(self, limit=None):
    completed = []
    while limit is None or len(completed) < limit:       # [1]
        try:
            completed.append(self.output_queue.get_nowait())  # [2]
        except queue.Empty:                            # [3]
            break
    return completed                                   # [4]
```

- **[1]** limit 限定本次最多取几组。None 表示没有这个数量上限，循环在碰到空队列时停止；这不是并发队列的一次固定快照。
- **[2]** 取出并移除一个元素，再追加到本次返回列表。领取顺序是入队顺序，不在这里按 gid 排序，也不保证等于任务创建顺序。
- **[3]** 没有立即可取的元素，就停止本次领取。队列一开始就空时返回 []；空队列不是生成失败。
- **[4]** 把已经取到的组记录交回调用方，不强求凑满 limit。该方法本身不是 async，也不等待后续生成。

**回到调用方**：_generate_rollout_async 解包得到 _gid 和 group，再判断过滤结果、决定是否放入 collected。队列已经取走与最终是否保留是两个时刻；过滤器本步只定位，不展开。

</details>

<details>
<summary id="card-_generate_rollout_async"><code>_generate_rollout_async</code></summary>

[`slime/rollout/fully_async_rollout.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L278-L378)

**使用场合**　外层 generate_rollout_fully_async 选择本地 AsyncRolloutWorker 后，通过 run 执行本协程；后台持续生成，本函数负责收集本次 rollout 所需的一批结果。

**具体内容**　取得并恢复 worker，设定目标组数；反复领取已完成的组，调用过滤接口，保留合格组、处理丢弃组；收够后把 collected 交给最终整理，再向外层返回本批结果。

**本场景的输入与输出**

沿用本步的本地、非 straw 路径。以下为**教学构造与静态推导**：假设配置了有效的动态过滤函数，该函数只作保留判定、不修改样本；未配置批次过滤 hook。具体过滤规则与后台生成过程先留白，例子不是一次真实运行。

| 输入或已有对象 | 本例内容 |
| --- | --- |
| args.rollout_batch_size | 2，即 target=2 个组，不是 2 个 Sample |
| args.dynamic_sampling_filter_path | 一个有效的已配置函数路径，由 load_function 得到 dynamic_filter |
| args.rollout_sample_filter_path | None；本例不执行批次过滤 hook |
| args.rollout_data_transport | 沿用已选定的非 straw 传输路径 |
| rollout_id | 12，本次 rollout 的编号 |
| data_buffer | 当前输入源；_get_worker 从中取得同一个本地 worker |
| worker.output_queue | 按入队顺序存着 (7, G7)、(8, G8)、(9, G9)；G7 等表示组，每组可有多个 Sample |
| 本例过滤判定 | G7 保留，G8 丢弃，G9 保留 |

为展示最终返回，另假设各组的首个样本 index 分别为 7、8、9，且没有队列凭证副作用需要展示。这个 index 与 gid 是两项独立数据，本例恰取相同数值。

**输出**：最终整理获得包含 G7、G9 的结果。由于本例启用了动态过滤，父函数返回 RolloutFnTrainOutput 对象，其中 samples 为整理后的组列表，metrics 为统计信息；字段结构来自源码，具体统计值未运行获取。

```text
output.samples = [G7, G9]
output.metrics = 本次收集与过滤的统计信息
```

返回前，G8 已交给丢弃处理，三条记录都已从完成队列移出。最终整理的排序、凭证处理等内部实现当前只保留接口。

<strong id="card-collector-prepare" tabindex="-1">① 准备：先认出进入循环时已有的数据（282–301）</strong>

```python
worker = _get_worker(args, data_buffer)
worker.resume()
target = args.rollout_batch_size
collected = []
dynamic_filter = (
    load_function(args.dynamic_sampling_filter_path)
    if getattr(args, "dynamic_sampling_filter_path", None) is not None
    else None
)
```

这是函数内的节选，省略日志、统计器和计时变量。这里先认出 worker、目标组数、收集列表和过滤函数；worker 的创建与恢复机制不在本卡继续下钻。

<strong id="card-collector-receive" tabindex="-1">② 接收、过滤与收集：当前重点（306–336）</strong>

下面是本地、非 straw 路径的教学裁剪：保留真实调用和控制流，省略 worker.error 检查、日志、统计更新及 straw 发布分支。变量来自上面的准备阶段；这是异步函数内的代码片段，不是独立运行脚本。

```python
while len(collected) < target:                         # [1] 保留的组还不够
    drained = 0
    for _gid, group in worker.get_completed_groups(    # [2] 只领还缺的数量
        limit=target - len(collected)
    ):
        drained += 1
        verdict = call_dynamic_filter(dynamic_filter, args, group)  # [3]
        if verdict.keep:
            collected.append(group)                   # [4] 本组被保留
            continue

        await asyncio.to_thread(                      # 本组被丢弃
            discard_rollout_group,
            group,
            args,
            verdict.reason or "dynamic_filter",
            controller=getattr(data_buffer, "controller", None),
        )

    if not drained:                                   # [5] 本轮一组也没取到
        await asyncio.sleep(0.05)
```

- **[1] 看被保留的数量。** len(collected) 达到 target 后结束这段循环；单次领取返回 [] 不会结束整个 rollout。
- **[2] 接收的是 (gid, group) 记录。** getter 已把这些记录从 output_queue 移出；for 将记录解包，当前过滤使用 group，_gid 不参与这里的保留判定。
- **[3] 过滤返回判定。** call_dynamic_filter 接收过滤函数、args 和当前组，交回 verdict；当前分支读取 keep，丢弃时使用 reason。
- **[4] 只有保留分支会扩大 collected。** continue 结束当前组的处理，转到下一条记录；拒绝的组交给 discard_rollout_group，具体清理保持黑箱。
- **[5] drained 表示这轮取到几组。** 它每取一组就增加，包括后来被丢弃的组。只有 drained 为 0 才在这里等待 0.05 秒；如果全被拒绝但确实取到了组，本轮不会因这项条件而等待。

同一例子的变化：

| 位置 | 本轮领取上限／判定 | collected | 完成队列剩余 |
| --- | --- | --- | --- |
| 进入循环 | target=2，当前缺 2 组 | [] | G7、G8、G9 |
| 第一次领取 | limit=2，取出 G7、G8；drained 最终为 2 | [] | G9 |
| 处理 G7 | keep=True | [G7] | G9 |
| 处理 G8 | keep=False，交给丢弃处理 | [G7] | G9 |
| 下一轮领取并处理 G9 | limit=1，keep=True | [G7, G9] | 空 |
| 再检查循环条件 | len(collected)==target，结束收集 | [G7, G9] | 空 |

表中“第一次领取”表示 getter 已返回两条记录，drained 随 for 遍历逐条增加；它不是提前一次加二。例子用于连起两种计数：**drained 统计取到的组；len(collected) 统计保留的组。**

**call_dynamic_filter 的交接**：内部三段机制已放入独立子卡，这里保留父函数需要的接口。

| 交接 | 本轮只记什么 |
| --- | --- |
| 输入 | dynamic_filter、args、当前 group |
| 输出 | DynamicFilterOutput；keep 决定是否保留，reason 可说明丢弃原因 |
| 没配置动态过滤函数 | dynamic_filter 为 None，这层默认给出 keep=True |
| 需要展开时 | 子卡说明奖励统计、调用规则与输出适配；具体 fn 策略和统计器内部仍留白 |

这里的 reward 代码是在**读取已有奖励并记录过滤前的总和、数量**；真正的过滤调用是 `fn(args, samples, **kwargs)`。推导式构造 rewards 列表，不等于重新评分。三段源码及语法依据见过滤与奖励统计的最小说明。

| 需要进入哪里 | 看清后回到哪里 |
| --- | --- |
| get_completed_groups 既有卡片 | 回到 [2]，逐项解包 getter 返回的记录 |
| call_dynamic_filter 子卡，当前回查三段机制 | 回到 [3] 的 verdict，再看 [4] 的保留或丢弃分支 |
| [discard_rollout_group 的调用处](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L324-L330)，内部留白 | 清理调用正常结束后继续处理下一组，或回到 while 继续领取 |

<strong id="card-collector-finish" tabindex="-1">③ 收够后的整理与返回：当前只认接口（360–378）</strong>

- collected 与统计信息交给 finalize_rollout_groups；本例没有批次过滤 hook，调用通过 asyncio.to_thread 执行。若配置了该 hook，源码直接在当前调用线程中执行最终整理，具体原因和内部实现留待后续。
- [finalize_rollout_groups](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/base_types.py#L52-L95)交回 RolloutFnTrainOutput。准备最终结果的代码与本卡②中的逐组动态判定是两处不同接口。
- 父函数根据模式选择返回值：启用任一种过滤或使用 straw 时返回 output 对象；未启用过滤且为非 straw 时返回 output.samples。本例属于前一种。

真实返回语句：

```python
return output if filters_enabled or args.rollout_data_transport == "straw" else output.samples
```

</details>

<details>
<summary id="card-call_dynamic_filter"><code>call_dynamic_filter</code></summary>

[`slime/rollout/filter_hub/base_types.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/filter_hub/base_types.py#L30-L46)

**使用场合**　父函数已经取到一个完成的 group，需要调用配置的过滤器，得到可供分支判断的统一结果。

**具体内容**　按条件保存过滤前的奖励总和与数量，调用 fn，再把结果统一为 DynamicFilterOutput 并附上统计。是否加入 collected 由父函数决定。

**本场景的输入与输出**

**教学构造，静态推导**：沿用父卡中会被丢弃的 G8。假设这一组有两个普通 Sample，已有奖励都是 0.0；加载好的 fn 本次返回布尔值 False。这里只指定其返回结果，具体业务规则仍留白。

| 输入 | 本例内容 |
| --- | --- |
| fn | 父函数加载的过滤函数；本次返回 False |
| args.reward_key | None，直接读取 Sample.reward |
| args.rollout_sample_filter_path | None；本例因为 fn 非空而进入统计分支 |
| samples | G8，由两个 Sample 组成，两者 reward 均为 0.0 |
| kwargs | 空；当前父函数没有传额外关键字参数 |

**返回值**：

```python
DynamicFilterOutput(
    keep=False,
    reason=None,
    keep_when_insufficient=False,
    raw_reward_stats=(0.0, 2),
)
```

其中 keep 来自 fn 的布尔返回值，raw_reward_stats 是调用 fn 前读取的奖励总和与数量。reason 和 keep_when_insufficient 沿用类的默认值；后者属于其他调用路径可能使用的策略字段，本步父函数只直接检查 keep。

**对应函数：完整执行体与三段标记**

以下保留原函数的签名、逻辑和原注释，只增加①②③中文标记；不是重新实现的过滤函数。

```python
def call_dynamic_filter(fn, args, samples, **kwargs):
    # ① 保存过滤前的已有奖励统计
    reward_stats = None
    if fn is not None or getattr(args, "rollout_sample_filter_path", None) is not None:
        # Context-window segments share one outcome; count the terminal reward
        # once per trajectory, before a custom filter can mutate it.
        trajectories = [sample[-1] if isinstance(sample, list) else sample for sample in samples]
        if all(sample.reward is not None for sample in trajectories):
            rewards = [sample.get_reward_value(args) for sample in trajectories]
            reward_stats = (float(sum(rewards)), len(rewards))

    # ② 调用配置的过滤函数；没有配置则默认保留
    output = fn(args, samples, **kwargs) if fn is not None else True

    # ③ 统一返回类型，再附上统计
    # compatibility for legacy version
    if not isinstance(output, DynamicFilterOutput):
        output = DynamicFilterOutput(keep=output)

    return replace(output, raw_reward_stats=reward_stats)
```

- **① 统计已有奖励。** 有 fn 或批次过滤 hook 时才尝试统计。samples 的某个元素若是分段列表，就取最后一段作为该轨迹的统计对象；普通 Sample 直接使用。所有对象都有 reward 才计算总和与数量，否则保留 None。
- **② 调用实际规则。** 有 fn 就把同一份 samples、args 和额外参数交给它；没有 fn 则得到 True。fn 可以读取或修改样本，所以统计先于它执行。这里不规定所有过滤器都按同一种“数据质量”标准筛选。
- **③ 统一返回。** 已是 DynamicFilterOutput 时保留其字段；旧式布尔结果被装入 keep。最后 replace 创建一个新结果对象，保留其他字段并设置 raw_reward_stats；如果 fn 自带同名统计，这里也会用步骤①的值覆盖。

本例的数据变化：

```text
已有 reward：0.0、0.0
    → reward_stats = (0.0, 2)
    → fn(...) 返回 False
    → 统一为 keep=False 的判定，附上统计
    → 返回父函数，进入丢弃分支
```

**两个容易混淆的边界**

| 情况 | 本函数的行为 |
| --- | --- |
| 没有 fn，也没有批次过滤 hook | 默认 keep=True，raw_reward_stats=None |
| 没有 fn，但有批次过滤 hook | 仍默认 keep=True；可先统计已有奖励，hook 本身稍后才执行 |
| fn 返回 DynamicFilterOutput | 保留 keep、reason 等字段，附上当前统计 |
| 任一统计对象缺少 reward | raw_reward_stats=None；这项检查本身不会替代 fn 作保留决定 |

[Sample.get_reward_value:270–271](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/utils/types.py#L270-L271)只是读取已有 reward 或其中指定的键。因此构造 rewards 列表是收集已有分数，不是计算新的奖励。推导式与生成器表达式的补充解释见已有参考。

</details>

<details>
<summary id="card-asyncrolloutworker-_loop"><code>AsyncRolloutWorker._loop</code></summary>

[`slime/rollout/fully_async_rollout.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L178-L243)

**使用场合**　本地 worker 已创建，需要持续从数据源启动一组组生成，服务多次上层 rollout 调用。本步选择 AsyncRolloutWorker；数据源带 reader_config 的分布式分支不是本方法。

**具体内容**　维护组级 Task 集合，回收完成项，在在途数量和完成结果积压允许时补充新组；发布状态并让出执行机会。回调承担结果入队，本协程长期运行，正常退出返回 None。

**本场景的输入与输出**

**输入**：显式参数只有 self。先用 AsyncRolloutWorker 类卡认出当前使用的对象接口；完整字段和内部实现按需回查。

| 已有字段 | 来路与当前用途 |
| --- | --- |
| self.data_buffer | 上层传入的输入源；本轮只使用 get_samples(1) 取得组列表，见最短来路 |
| self.concurrency | 构造器按组计算的接纳阈值，不直接等于逐 Sample 的 semaphore 容量 |
| self.output_queue | 构造器创建的标准库 queue.Queue；保存完成组，构造时未设硬容量 |
| self.state | 已有 GenerateState，本层取 sampling_params 副本 |
| self.running / self.paused | 外层继续运行、内层允许接纳的控制状态 |
| self.condition / self.active / self.admission_paused | 对外报告任务数量与暂停状态；线程配合暂作黑箱 |
| self.error / self.poll_interval | 错误传播标记与循环等待间隔；正常场景 error=None |

**教学场景**：worker 已构造，self.concurrency=2，未暂停，完成队列最初为空；数据源可提供组 A、B、C。这里的 2 是构造后的组阈值，不是项目默认配置。先只看正常完成，不运行真实生成器。

**输出与副作用**：本方法不会 return 一批 Sample。运行中创建组级 Task、注册回调、维护局部 active_tasks，并更新共享状态快照；完成回调另行写入 output_queue。running=False 后进入源码收尾，协程正常结束时返回 None。

**① 准备局部状态（179–181）：本循环记住哪些组任务？**

```python
active_tasks: set[asyncio.Task] = set()           # [1a]
max_concurrent = self.concurrency               # [1b]
gid_counter = 0                                # [1c]
```

- **[1a] 空集合起步**：登记的是 Task 对象，每个 Task 对应一次 generate_and_rm_group；完成项在②真正移除前仍属于此集合。
- **[1b] 取得组阈值**：后续用它分别检查集合大小和完成队列长度。组内 Sample 生成名额仍受已有 semaphore 控制。
- **[1c] 准备组标识**：每启动一个组就增加 gid，供完成回调关联结果；它是本循环的局部计数，不是 Sample.index。

**交接**：外层 while self.running 开始重复②③④；首次 active_tasks 为空，可先进入③理解核心动作。

**② 回收完成任务（185–197）：完成以后怎样允许再补一组？**

以下正常路径折叠了 t.result 周围的异常记录；真实源码会记录异常，不把它当成没有错误分支。

```python
if active_tasks:
    done = {t for t in active_tasks if t.done()}  # [2a]
    for t in done:
        t.result()                              # [2b]
    active_tasks -= done                        # [2c]
    if done:
        await asyncio.sleep(0)                  # [2d]
```

- **[2a] 找到已经结束的 Task**：这里只检查完成状态，不等待尚未完成的组。
- **[2b] 读取结束状态**：正常返回值未赋给业务变量；结果交付已由回调负责，完整源码也在这里观察异常并记录。
- **[2c] 从登记集合移除**：比如原有 {TA, TB}，TA 完成并被移除后留下 {TB}，③看到的数量便从 2 变为 1。这里移除的是本循环的 Task 登记，不是把生成结果丢弃；结果交付由完成回调和队列承担。
- **[2d] 给已排队的回调执行机会**：本轮检查得到的 done 集合非空时，完成回收后才执行 sleep(0)。这会把控制权交还事件循环，让其他就绪任务/回调有机会运行；不是直接将控制权交给下面的 while。当前 _loop 恢复以后，才继续③。它是让出执行机会，不是为某个任务设置“可以睡眠”的状态；重试内容留给回调阅读。

**交接**：更新后的 active_tasks 进入③；是否还接新组，要同时看完成结果队列。

**③ 接纳与启动新组（198–223）：还有位置，为什么也可能不接任务？**

```python
while (                                         # [3a]
    len(active_tasks) < max_concurrent
    and self.output_queue.qsize() < max_concurrent
    and self.running
    and not self.paused
):
    groups = self.data_buffer.get_samples(1)      # [3b]
    if not groups:
        break
    for group in groups:
        gid = gid_counter                       # [3c]
        gid_counter += 1
        task = asyncio.create_task(
            generate_and_rm_group(
                self.args, group,
                sampling_params=self.state.sampling_params.copy(),
                evaluation=False,
            )
        )
        task.add_done_callback(self._make_done_cb(gid, group))  # [3d]
        active_tasks.add(task)
```

- **[3a] 同时看两个数量和控制状态**：集合未满、完成队列未积压到阈值、仍运行且未暂停，才继续补充。active_tasks 统计已登记的组任务，output_queue 统计待消费结果；不是同一个计数。这里的 qsize 门槛是接纳控制，队列本身未设置硬容量。
- **[3b] 从数据源取组列表**：参数 1 表示请求一组，接口仍返回列表，因此下面还有 for group。取不到时只退出本次补充的内层循环，worker 仍在外层循环中运行。
- **[3c] 为该组创建 Task**：分配 gid，把 group 与参数副本交给前一步的 generate_and_rm_group。本层的一个 Task 内部可以有多个逐 Sample 的生成任务。
- **[3d] 登记完成处理与活跃任务**：_make_done_cb(gid, group) 先返回一个回调，add_done_callback 注册它；不是在这一行等待组结果。create_task 已安排任务执行，但不会自动修改 active_tasks。最后的 add 才把 Task 放入本循环的集合，供后续计数与回收。gid 是组标识，任务的创建发生在 create_task 调用处。

只观察 Task 登记：假设组阈值是 2，队列没有积压、未暂停，已经登记了 TA，现在准备创建 TB。

| 执行到哪里 | active_tasks 的内容 | len(active_tasks) |
| --- | --- | --- |
| 创建 TB 之前 | `{TA}` | 1 |
| `task = asyncio.create_task(...)`，TB 已被安排执行 | 仍是 `{TA}` | 仍是 1 |
| `active_tasks.add(task)`，把 TB 登记进去 | `{TA, TB}` | 2 |

add 之后再检查接纳条件，`2 < 2` 为 False，便停止补充。这张集合若没有登记新 Task，就不能真实反映已接纳的组数；后面也无法通过它找到该 Task 来回收。

除了组任务集合，还要看完成队列：即便 active_tasks 已是 0，只要 output_queue.qsize() 已到 2，本例仍暂缓接纳。get_samples(1) 请求的是一组，可能含多个 Sample。实际队列可能因已有任务继续完成而超过阈值，不能把它当成 maxsize=2 的硬容量；暂停也只阻止新接纳，不由这个 while 自动取消已有 Task。

**按需回查**：组级函数卡接住 group 并返回结果；[_make_done_cb:246–275](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L246-L275)本轮只读“返回回调”的接口，内部后续展开。

**交接**：不再满足接纳条件或本次没有输入时，进入④更新状态和等待。

**④ 发布状态并等待（225–231）：其他任务什么时候获得执行机会？**

```python
with self.condition:                            # [4a]
    self.active = len(active_tasks)
    self.admission_paused = self.paused
    self.condition.notify_all()
if self.error is not None:                       # [4b]
    raise self.error
await asyncio.sleep(self.poll_interval)          # [4c]
```

- **[4a] 对外报告状态**：报告当前登记的组任务数和暂停状态。当前先把它视为已提供的控制接口；pause 的等待条件与 Condition 协议留在按需参考，不妨碍先跟随正常循环。
- **[4b] 检查已记录的错误**：正常例子跳过。若其他路径记录了 error，本层抛出并由外层处理；完整失败传播按后续问题展开。
- **[4c] 让出执行机会并等待下次检查**：构造器中 poll_interval=0.01，表示这轮处理后先异步等待约 10 毫秒，再有机会检查下一轮。await 会挂起当前 _loop 协程，让同一事件循环里的组任务和回调运行；不会把整个事件循环一起停住，也不是每个生成任务的超时。避免无事可做时不停空转，同时保留后续轮询的机会。

把③和④放回同一段执行时间中，可以这样观察（教学顺序，任务何时真正完成取决于运行）：

```text
_loop 创建 TB → 把 TB 加入 active_tasks → 发布当前数量
    → await sleep(0.01)：_loop 暂时挂起，组任务/回调有机会执行
    → _loop 被调度继续：回到②，检查并移除已完成项
    → 回到③：再检查是否能接下一组
```

等待结束时，组任务可以仍未完成；②只回收实际已完成的 Task。已有名额、结果队列与暂停条件共同决定是否接新组。

**本轮能追踪的变化**：已有组完成 → ②移除登记 → ③重新检查名额和结果积压 → 允许时接新组。回调如何入队、消费方如何取走，本轮先使用其接口效果。

**读完返回**：本方法持续循环，正常运行没有逐组返回；完成结果走回调与队列。关闭后的 asyncio.wait(timeout=30)、完整回调/消费逻辑及分布式对应关系仍是后续边界。

</details>

<details>
<summary id="card-asyncrolloutworker"><code>AsyncRolloutWorker</code></summary>

[`slime/rollout/fully_async_rollout.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L82-L275)

**对象职责**

把它先理解为一个持续工作的本地生成 worker：**从输入源拿组，启动生成，把完成结果交出去。** _loop 方法卡记录这个过程；本卡只帮助认出它持有什么。

```text
data_buffer（输入源） → worker 内的组任务 → output_queue（完成结果）
```

Sample 在此只是组里的输入对象；其字段和轨迹结构沿用已有记录，当前不展开。

</details>

{{< reading-card-navigation >}}
