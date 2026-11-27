---
title: "012 · 多组生成任务怎样持续运行"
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

**本步选择本地 AsyncRolloutWorker 分支。** _get_worker 在数据源没有 reader_config 时选择它；存在 reader_config 时选择 DistributedRollout。当前 Coding Agent 示例脚本默认 ROLLOUT_DATA_TRANSPORT=straw，默认走后一支；这里是已确认的本地调度实现阅读，不冒充该脚本默认运行轨迹。 分布式分支使用 Ray actor 及 actor 内部的 asyncio 生成池，见本步边界核对。

### 2. 指挥官函数与最小前置

- 入口：[AsyncRolloutWorker._loop:178–243](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L178-L243)，负责后台持续调度；本轮重点 179–231。
- 前置：worker 已创建，data_buffer、output_queue、self.concurrency 与共享 GenerateState 已就绪；_thread_main 用 asyncio.run 运行本协程。
- 已读子调用：[generate_and_rm_group](#card-generate_and_rm_group)。这里的一个 Task 对应一整组，它内部才创建逐 Sample 的任务。
- 当前对象接口和 data_buffer 的最短来路见[类卡](#card-asyncrolloutworker)，本次调用前提与并发额度在[父卡输入](#card-asyncrolloutworker-_loop)。线程启动、分布式实现与完整回调先只定位。

### 3. 完整骨架与阅读导航

#### 3.1 整体位置

```text
generate_rollout_fully_async
    → _get_worker（选择或复用 worker）
        → 本地 AsyncRolloutWorker.start
            → 后台线程 _thread_main → asyncio.run(self._loop())【本步】
                → 创建组级 Task → generate_and_rm_group【前一步】
                → 完成回调 → output_queue【后续展开】
    → 本地 _generate_rollout_async → get_completed_groups【另一侧消费，后续展开】
```

后台生产与上层消费是配合运行的两条路径，_loop 不会为每个训练 rollout 返回一个结果列表。上游已有 worker 时复用它。分支依据见 [_get_worker:58–79](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L58-L79)，公开入口见 [381–389](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L381-L389)。

#### 3.2 完整核心骨架：初始化 → 回收 → 补充 → 发布与等待

下面保留真实调用顺序和必要条件，四段在同一个连续代码块内。教学裁剪仅折叠 try/except 与日志、以及退出外层循环后的等待收尾；保留 t.result 的正常读取与 error 分支，参数保留组级交接所需部分。

```python
# ① 准备本次后台循环的局部状态
active_tasks: set[asyncio.Task] = set()
max_concurrent = self.concurrency
gid_counter = 0

while self.running:
    # ② 回收已完成的组任务
    if active_tasks:
        done = {t for t in active_tasks if t.done()}
        for t in done:
            t.result()
        active_tasks -= done
        if done:
            await asyncio.sleep(0)

    # ③ 检查容量并补充新组
    while (
        len(active_tasks) < max_concurrent
        and self.output_queue.qsize() < max_concurrent
        and self.running
        and not self.paused
    ):
        groups = self.data_buffer.get_samples(1)
        if not groups:
            break
        for group in groups:
            gid = gid_counter
            gid_counter += 1
            task = asyncio.create_task(
                generate_and_rm_group(
                    self.args, group,
                    sampling_params=self.state.sampling_params.copy(),
                    evaluation=False,
                )
            )
            task.add_done_callback(self._make_done_cb(gid, group))
            active_tasks.add(task)

    # ④ 发布状态并让出执行机会
    with self.condition:
        self.active = len(active_tasks)
        self.admission_paused = self.paused
        self.condition.notify_all()
    if self.error is not None:
        raise self.error
    await asyncio.sleep(self.poll_interval)
```

正常路径中，t.result 的值在这里没有赋给业务变量；成功结果交付由已注册的完成回调承担。折叠的异常处理会记录或传播错误，不能把教学省略理解成源码不处理异常。

#### 3.3 怎么读、读到哪里

先快速看①，**从③的补充任务进入**，因为它直接调用前一步的组级函数；再回看②怎样回收名额，最后看④怎样让其他任务继续。下面编号仍对应源码执行位置，不表示改变执行顺序。

| 骨架位置 | 看清什么 | 回查与返回 |
| --- | --- | --- |
| [① 局部状态](#card-loop-state) | active_tasks 存组级 Task，容量按组计数，gid 在本次循环中递增 | 并发组数的计算见 [worker 类卡](#card-asyncrolloutworker)，再进入③ |
| [③ 接纳与创建](#card-loop-admit) | 同时检查在途组数和完成队列积压，再取组、创建并登记 Task | [generate_and_rm_group](#card-generate_and_rm_group) 接到一组输入。回到②看完成的任务如何腾出位置 |
| [② 回收完成任务](#card-loop-reap) | 从 active_tasks 移除已结束项，t.result 检查状态，完成回调交付结果 | 回到③重新检查能否补组，补充结束后进入④ |
| [④ 发布与等待](#card-loop-publish) | 更新其他线程可见的状态，通知等待者，然后让出执行机会 | 等待间隔结束后从②继续下一轮 |

**本轮停止点**：能用一组开始、另一组完成的例子说明“回收 → 看容量与积压 → 取组并启动 → 等待下一轮”。_make_done_cb 的重试、get_completed_groups 的消费细节、关闭时的完整取消，以及分布式 worker 留到后续问题；已有评分表继续复用。

本页对应本地 worker 分支的固定源码 `18868a79b0b083a093798a94ed0f8cb4f71b9c14`。

{{< step-reading-panes tables="0" >}}

## 短期记忆（Short-term memory）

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

<strong id="card-loop-state" tabindex="-1">① 准备局部状态（179–181）：本循环记住哪些组任务？</strong>

```python
active_tasks: set[asyncio.Task] = set()           # [1a]
max_concurrent = self.concurrency               # [1b]
gid_counter = 0                                # [1c]
```

- **[1a] 空集合起步**：登记的是 Task 对象，每个 Task 对应一次 generate_and_rm_group；完成项在②真正移除前仍属于此集合。
- **[1b] 取得组阈值**：后续用它分别检查集合大小和完成队列长度。组内 Sample 生成名额仍受已有 semaphore 控制。
- **[1c] 准备组标识**：每启动一个组就增加 gid，供完成回调关联结果；它是本循环的局部计数，不是 Sample.index。

**交接**：外层 while self.running 开始重复②③④；首次 active_tasks 为空，可先进入③理解核心动作。

<strong id="card-loop-reap" tabindex="-1">② 回收完成任务（185–197）：完成以后怎样允许再补一组？</strong>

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

<strong id="card-loop-admit" tabindex="-1">③ 接纳与启动新组（198–223）：还有位置，为什么也可能不接任务？</strong>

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

<strong id="card-loop-publish" tabindex="-1">④ 发布状态并等待（225–231）：其他任务什么时候获得执行机会？</strong>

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
<summary id="card-generate_and_rm_group"><code>generate_and_rm_group</code></summary>

[`slime/rollout/sglang_rollout.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L388-L439)

**使用场合**　调度者拿到一组 Sample，要为其中待生成的成员分别启动生成，并取得完整的一组结果。本例继续 Coding Agent，evaluation=False、group_rm=False。

**具体内容**　取得共享状态，准备会话标识，为非列表成员创建任务；等待全部任务结果，按原组位置写回；开启组级评分时由本层负责评分，最后返回 group。已有分段列表先校验再保留。

**本场景的输入与输出**

**输入**：调用者已经提供 group。本函数不负责把一个提示复制成多个输入。本例用两个新 Sample 的 group=[s0, s1] 观察交接；sampling_params 是该组的公共采样配置，evaluation=False、group_rm=False。两个成员不含已有分段列表，也未开启确定性采样。对象标签和数量为教学构造，不代表真实运行数据。

**输出**：返回一份新的外层 group 列表。每个原位置被该任务的返回结果替换；Coding Agent 可使每个位置成为一个 Sample 列表，因此结果可以是 list[list[Sample]]。本函数没有把内层列表展开为一条平坦列表。输入 Sample 的 session_id 可在准备阶段被补充。

下面沿用同一个教学输入 `group=[s0, s1]`，先取两个成员的 `session_id=None`。四段都按“入口与问题 → 对应源码 → 标记说明 → 下一交接”阅读，编号只标注在学习摘录中。

主线代码采用与 scope 完整骨架相同的教学裁剪：①折叠旧分段列表的完整校验，②折叠确定性 seed 覆盖，④折叠 trace 包装；保留实际调用、返回形状与业务分支。

**① 准备成员（398–415）：为什么这里也设置 session_id？**

**入口**：已有 group 和公共 sampling_params。先看本层怎样补编号，再对照 Coding Agent 怎样接住它。

```python
state = GenerateState(args)                         # [1a]
if state.aborted:
    return group

for sample in group:
    if isinstance(sample, list):                    # [1b]
        continue
    if sample.session_id is None:                  # [1c]
        sample.session_id = str(uuid.uuid4())
```

- **[1a] 取得共享状态**：沿用上一层的 GenerateState；若已中止，直接交回输入 group。此分支尚未创建新外层列表。
- **[1b] 保留已有分段结果**：完整源码先验证列表非空、各段已完成或截断，且非组评分时已有 reward，再跳过。本段折叠了校验，`continue` 不能理解为无条件接受任意列表。
- **[1c] 给缺少编号的成员补 UUID**：已有编号保持原值。这里写入 Sample 字段，Adapter 的会话登记发生在后续生成器内部。

对照 Coding Agent 的 `_session_id:438–440`，下面是其中的“已有编号”分支：

```python
if sample.session_id:                              # [1d]
    return sample.session_id
```

- **[1d] 生成器复用已有编号**：通常直接返回 [1c] 补好的 UUID。只有没有有效编号时，才继续尝试 `cagent-题号-索引` 或随机后缀；随后 `_generate` 保存编号并交给 `open_session` 登记。

**按需回查**：GenerateState保留状态背景；_session_id保留完整编号规则。回到本层后进入②。

**交接**：新成员带着会话编号留在原位置，供②逐个创建任务；本例仍是 `group=[s0, s1]`。

**② 创建任务（417–425）：每个任务拿到哪些输入？**

**入口**：①处理后的 group，以及调用者提供的采样设置。要看清 Sample、参数副本与原组下标怎样一起交给任务。

```python
tasks = {}
for idx, sample in enumerate(group):                # [2a]
    if isinstance(sample, list):
        continue
    current_sampling_params = sampling_params.copy()  # [2b]
    tasks[idx] = asyncio.create_task(               # [2c]
        generate_and_rm(args, sample, current_sampling_params, evaluation=evaluation)
    )
```

- **[2a] 保留原组位置**：idx 是当前成员在 group 中的下标。已经保留的分段列表跳过；tasks 只登记本次需要启动的任务。
- **[2b] 分配参数副本**：sampling_params 已包含 temperature、top_p、max_new_tokens 等设置。本层为每个任务复制一个字典，顶层键可分别修改；嵌套值仍共享引用。省略的确定性采样分支会在这份副本中写入 sampling_seed，通用生成实现也会按当前 Sample 调整 max_new_tokens。
- **[2c] 创建并保存 Task**：把当前 Sample 和参数副本交给 generate_and_rm，保存 `idx → Task`。这里创建的是任务，返回结果要到③再接收。真正进入生成的名额和节奏仍由子函数的 semaphore、pacer 控制。

**按需回查**：generate_and_rm的输入输出与单任务控制；理解交接后返回③，不需要在这里重读整条生成链。

**交接**：本例得到 `tasks={0: T0, 1: T1}`，两个任务均已创建；③统一等待并收集返回值。

**③ 汇总结果（427–430）：任务做完后，怎样得到最终的 group？**

**本段目标**：等本次创建的任务返回，把各位置的输入成员替换为对应的生成结果。

**入口**：沿用两个成员的教学例子。`group=[s0, s1]`，②已创建 `tasks={0: T0, 1: T1}`。T0 负责 s0，返回值记为 r0；T1 负责 s1，返回值记为 r1。r0、r1 表示返回值，不表示一定新建了两个 Sample；每份返回值也可能是 Sample 列表。

```python
results = await asyncio.gather(*tasks.values())       # [3a]
group = list(group)                                  # [3b]
for idx, result in zip(tasks, results, strict=True):  # [3c]
    group[idx] = result
```

- **[3a] 从任务取得结果**：`tasks.values()` 按顺序取出 T0、T1，`*` 将它们分别作为实参传给 gather，也就是等待 `asyncio.gather(T0, T1)`。成功后得到 `results=[r0, r1]`；T1 即使先完成，r1 仍对应第二个传入的任务。
- **[3b] 新建一个外层列表**：`list(group)` 先复制出一份 `[s0, s1]`，左侧赋值再让本函数中的 group 指向这份新列表。调用者原来持有的外层列表仍存在；这一行尚未把 s0、s1 换成结果，也没有复制 Sample 本身。
- **[3c] 用原下标放回结果**：这里直接遍历字典 tasks，取出的是它的键 `0、1`。所以 zip 将 `0` 与 r0 配对、`1` 与 r1 配对；两次循环依次执行 `group[0]=r0`、`group[1]=r1`。`strict=True` 检查两边数量是否相同。

把这四行执行前后的数据放在一起看：

| 执行到哪里 | results | 本函数中的 group |
| --- | --- | --- |
| 进入本段 | 尚未取得 | 原列表 `[s0, s1]` |
| [3a] 等待结束 | `[r0, r1]` | 仍是原列表 `[s0, s1]` |
| [3b] 复制并赋值 | `[r0, r1]` | **新列表** `[s0, s1]` |
| [3c] 第一次循环：idx=0 | `[r0, r1]` | 新列表 `[r0, s1]` |
| [3c] 第二次循环：idx=1 | `[r0, r1]` | 新列表 `[r0, r1]` |

**为什么不直接用 results？** 全部成员都创建任务时，两者最后的元素确实可能相同。但前面也允许保留已完成的分段列表，那些位置不会创建任务，因而不会出现在 results 中。以下是单独的保留路径对照，只观察位置关系：

```text
原 group： [s0, 已完成的分段列表, s2]
tasks：    {0: T0, 2: T2}
results：  [r0, r2]
最终 group：[r0, 已完成的分段列表, r2]
```

按原 idx 回填才能保留中间那份旧结果。复制外层也只影响容器：此前的 session_id 赋值、生成过程仍可能修改原 Sample 对象，见浅拷贝参考。

**交接**：④接到的是最终 group，而非 tasks 或仅包含本次新结果的 results。每个位置的返回值保持原形状；若 r0、r1 各是分段列表，结果就是嵌套列表。

**④ 评分交付（432–439）：同一个 group_rm 决定在哪一层补分？**

**入口**：③收齐的 group。两层读取的是同一个 args.group_rm，先对照本轮所走的分支。

| 开关与路径 | 单任务 generate_and_rm | 外层 generate_and_rm_group |
| --- | --- | --- |
| **▶ False · 当前** | **对正常结果补缺失奖励，保留已有奖励** | **跳过组级评分 → [4d] 返回 group** |
| True · 对照 | 经 [4e] 在自身补分前直接返回 | 收齐整组后，未中止时 → [4b] 评分 → [4c] 写回 |

表中的 False 和 True 是两种配置路径。下面先定位组级条件，再回查单任务的提前返回。

```python
if not state.aborted and args.group_rm:              # [4a]
    rewards = await batched_async_rm(args, group)    # [4b]
    for sample, reward in zip(group, rewards, strict=False):  # [4c]
        sample.reward = reward
return group                                        # [4d]
```

- **[4a] 选择评分责任**：未中止且 group_rm=True 才进入；当前教学路径 False，跳到 [4d]。要结合下面单任务函数的提前返回一起理解。
- **[4b] 把整组交给评分入口**：自定义整组评分函数可使用组内信息；batched_async_rm 的默认分支仍逐项调用 async_rm。
- **[4c] 写回分数**：将返回的 rewards 对应写到各成员。这里没有按 reward 是否为空筛选，循环按成员为 Sample 使用；True 与当前 Coding Agent 嵌套结果的组合尚未验证。
- **[4d] 交付整组**：把处理后的 group 返回调用者，由已注册的完成回调接收。

对照单任务 `generate_and_rm:357–359` 的评分入口前分支：

```python
if args.group_rm:                                   # [4e]
    return sample
```

- **[4e] 把框架补分留给组级**：True 时先从单任务函数返回；False 时才继续该函数自己的补分逻辑。这与 [4a] 配合，决定框架在哪一层补分。

开关控制的是框架补分。Coding Agent 内部还会自行评测并将 reward 交给 finish_session：当前 False 路径保留这些分数；若改为 True，插件评测不会因此关闭，而组级也不筛选缺分，不能无条件保证不重复评分。

**按需回查**：batched_async_rm的两条调用路径；返回本层 [4c] 写回、[4d] 交付。

**交接**：本轮到返回 group 为止。完成队列、继续取任务与背压属于后续调度问题。

</details>

<details>
<summary id="card-generatestate"><code>GenerateState</code></summary>

`slime/rollout/sglang_rollout.py`

**对象职责**

保存生成过程共用的运行状态与依赖。本步的 `state` 由 `GenerateState(args)` 取得；通过 `SingletonMeta` 缓存，后续调用通常复用当前进程内的同一个实例。

**多份 Sample 使用同一套生成控制状态。** 这里先看它怎样影响 `generate_and_rm`。

**本步先看的字段**

| 字段 | 含义 | 本步用法 |
| --- | --- | --- |
| `semaphore` | 生成阶段的并发名额 | acquire 取得，`finally` 中 `release()` 归还 |
| `generation_pacer` | `AsyncPacer` 对象，分批唤醒等待者 | wait 登记等待并由回调分批放行 |
| `aborted` | 是否已要求中止，重置时为 `False` | 生成前检查；为真时返回 ABORTED 结果 |
| `dp_counts`、`dp_rank` | 各 DP rank 的在途计数，以及最近选中的 rank | dp_rank_context进入时计数加一，退出时减一 |
| `cancellable_tasks` | 可由中止流程取消的任务集合 | 请求级取消包装器登记、移除当前任务 |
| `active_server_generations` | 使用服务端中止方式的活跃生成数 | 当前 Coding Agent 使用的 _run_server_abort_generate 在等待前后加减 |

**回到当前函数**

在 generate_and_rm 中，名额覆盖启动等待和生成；释放之后才执行 hook 与评分。`generation_pacer` 负责分批启动，不能理解为手动暂停开关。

先看懂“同一对象上的名额、节奏、标记和计数”，再逐项进入对应方法。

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
