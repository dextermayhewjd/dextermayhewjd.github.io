---
title: "011 · 一组生成任务怎样组织和交付"
weight: 12
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

- **本步问题**：一个 group 怎样拆成多个生成任务，怎样收齐结果并保持原来的对应关系？
- **选定路径**：新输入 group、Coding Agent、evaluation=False、group_rm=False；先走正常路径，再按问题补失败与重试。

### 2. 指挥官函数

- 入口：[generate_and_rm_group:388–439](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L388-L439)。
- 调用者：[AsyncRolloutWorker._loop:214–223](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L214-L223)；本步只定位，不展开持续调度。
- 已读下游：[generate_and_rm](#card-generate_and_rm)，负责单次生成控制、后处理和奖励归属。

### 3. 核心骨架与统一阅读导航

#### 3.1 整体位置

```text
AsyncRolloutWorker._loop（以后展开）
    → generate_and_rm_group（本步：一组任务）
        → 多个 generate_and_rm（前一步：各自生成与评分）
    ← 收回一组结果
    → 完成回调与结果队列（以后展开）
```

#### 3.2 完整核心骨架：在同一流程中划分四段

从调用者提供的 group 开始，到返回这一组结果结束；①—④直接标在同一个函数体内。group 和 sampling_params 进入本函数时已经存在，本函数不负责从一个提示复制出多个输入。

以下是教学裁剪：采用新输入 group、evaluation=False、group_rm=False；保留关键业务分支，折叠旧分段列表的完整校验、确定性 seed 覆盖与 trace 包装。参数保留到能看清本步数据交接的程度。

```python
# ① 准备成员（398–415）：取得共享状态，补齐新成员的会话标识
state = GenerateState(args)
if state.aborted:
    return group

for sample in group:
    if isinstance(sample, list):
        continue  # 完整源码先校验旧分段结果，再保留它
    if sample.session_id is None:
        sample.session_id = str(uuid.uuid4())

# ② 创建任务（417–425）：待生成成员 → {原组下标: Task}
tasks = {}
for idx, sample in enumerate(group):
    if isinstance(sample, list):
        continue  # 旧分段结果不再生成，仍占据原位置
    current_sampling_params = sampling_params.copy()
    # 本例未开启确定性采样，省略 seed 覆盖
    tasks[idx] = asyncio.create_task(
        generate_and_rm(args, sample, current_sampling_params, evaluation=evaluation)
    )

# ③ 汇总结果（427–430）：等待 Task，按原组下标放回结果
results = await asyncio.gather(*tasks.values())  # 结果顺序对应传入的 Task 顺序
group = list(group)  # 复制外层容器，内层 Sample 列表不展开
for idx, result in zip(tasks, results, strict=True):
    group[idx] = result

# ④ 评分交付（432–439）：按配置补组级评分，再返回整组
if not state.aborted and args.group_rm:
    rewards = await batched_async_rm(args, group)
    for sample, reward in zip(group, rewards, strict=False):
        sample.reward = reward
return group
```

②委派给前一步读过的 generate_and_rm；③接回它返回的 Sample 或 Sample 列表；④将整组交回上层调用者。本例 group_rm=False，跳过组级评分。

#### 3.3 对照骨架阅读

下面的编号对应上方代码中的四处注释；读每段时，只看清它接住什么、交出什么。

| 骨架分段 | 源码与数据交接 | 本段看清什么就停 | 按需回查 |
| --- | --- | --- | --- |
| [① 准备成员](#card-group-prepare) | [398–415](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L398-L415) · 已有 group → 新成员补齐 session_id | 这里准备对象，还没有创建生成 Task；旧分段列表保留位置 | [GenerateState](#card-generatestate)；旧结果校验见下方折叠区 |
| [② 创建任务](#card-group-tasks) | [417–425](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L417-L425) · 待生成成员 → tasks[idx] | 每个成员怎样对应一个 Task；为什么保留 idx、逐份复制参数 | [generate_and_rm](#card-generate_and_rm) 的输入输出；返回③接收结果 |
| [③ 汇总结果](#card-group-collect) | [427–430](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L427-L430) · tasks → results → 按 idx 写回 group | 完成先后不同，结果为什么仍对应原位置；内层结果形状怎样保留 | [本函数卡](#card-generate_and_rm_group)；返回④判断评分责任 |
| [④ 评分交付](#card-group-reward) | [432–439](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L432-L439) · 收齐的 group → 按配置评分 → 返回调用者 | 本层何时评分，最后将什么交回上层 | [batched_async_rm](#card-batched_async_rm) 的接口；返回本层写回 reward、交付整组 |

#### 3.4 停止位置与后置问题

能说明“成员怎样变成 Task、结果为何仍对应原位置、返回的 group 形状是什么”即可结束这轮。组级评分写回直接访问成员的 sample.reward；本例走 group_rm=False，不预设 True 与嵌套列表的组合已可用。gather 的完整异常/取消、重试恢复、seed 和 group_rm 与嵌套列表的组合按实际问题再看。上游创建 group、跨组并发、背压和完成队列不在本轮展开。

本页按固定源码 `18868a79b0b083a093798a94ed0f8cb4f71b9c14` 展示组内的调用与返回关系。

{{< step-reading-panes tables="0" >}}

## 短期记忆（Short-term memory）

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

<strong id="card-group-prepare" tabindex="-1">① 准备成员（398–415）：为什么这里也设置 session_id？</strong>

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

<strong id="card-group-tasks" tabindex="-1">② 创建任务（417–425）：每个任务拿到哪些输入？</strong>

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

<strong id="card-group-collect" tabindex="-1">③ 汇总结果（427–430）：任务做完后，怎样得到最终的 group？</strong>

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

<strong id="card-group-reward" tabindex="-1">④ 评分交付（432–439）：同一个 group_rm 决定在哪一层补分？</strong>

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
<summary id="card-generate_and_rm"><code>generate_and_rm</code></summary>

[`slime/rollout/sglang_rollout.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L289-L380)

**使用场合**　框架要为一个新任务生成结果时，由 `generate_and_rm_group` 创建本函数的任务。本场景使用此前读过的 Coding Agent 生成实现。

**具体内容**　取得共享 GenerateState，控制生成的准入、启动节奏和中止检查；选择生成函数，通过异步包装器等待它返回，归还生成名额后继承任务上下文并执行样本 hook，再按结果形状、状态及评分配置决定是否补奖励。

**本场景的输入与输出**

教学缩减：跟随一个新 Coding Agent 任务，`evaluation=False`、`group_rm=False`，没有额外样本 hook 改写结果；服务和并发许可可用。以下用到的字段是完整对象的节选，没有运行真实任务。

**输入**：一个待生成的 `Sample`、框架配置 `args`、本次 `sampling_params`。单样本路径为空，所以沿全局配置选中 Coding Agent。

```python
# 关键输入字段，省略其他配置与业务字段
sample.generate_function_path = None
sample.status = Sample.Status.PENDING
sample.reward = None
args.custom_generate_function_path = "examples.coding_agent_rl.generate.generate"
args.group_rm = False
evaluation = False
# sampling_params 是调用者交入的本次采样参数字典
```

**输出**：正常训练时沿用 Coding Agent 返回的 `list[Sample]`，交回 `generate_and_rm_group`。每项已有 token 等训练数据和 reward；具体列表长度与数值取决于本次轨迹，未取得实际值。这里不执行训练。

**生成前：共享 state 与名额范围（306–351）**

`GenerateState(args)` 通常取回当前进程中已缓存的同一个对象。这里先取得 semaphore 名额，再经 pacer 分批放行，检查是否已经 aborted；只有允许继续时才进入下面的生成调用。

`try/finally` 保证已取得的名额在退出生成段时归还；hook 与 RM 在释放之后运行。`generation_pacer` 是平滑启动的 AsyncPacer，不是手动暂停开关。DP 上下文以及两类生成包装还维护执行期间的计数或登记。

```python
await state.semaphore.acquire()       # 给当前已传入的任务取得生成名额
try:
    await state.generation_pacer.wait()  # 按批次放行等待者
    if state.aborted:                 # 共享中止标记是 bool
        sample.status = Sample.Status.ABORTED
        return sample
    with state.dp_rank_context() as _:
        ...  # 选择并执行生成函数
finally:
    state.semaphore.release()
```

- **名额**：任务已带着当前 sample 进入本函数；`acquire()` 等待可用名额，不负责取出下一个样本。按本轮指定，进入 asyncio.Semaphore.acquire 卡片，读完返回 `332` 行的 pacer 等待。
- **节奏**：pacer 每批最多放行 64 个等待者；有剩余时安排下一批，不等前一批生成完成。进入 AsyncPacer.wait 看登记 Future 与回调放行，正常返回 None 后接回本函数 `333` 行的中止检查。名额限制与启动节奏分别由两者负责。
- **中止**：`aborted` 是 `True/False`，不是样本集合。为真时给当前 sample 标记 ABORTED 并返回，仍会经过外层 finally。`pendings` 才记录已提交的组任务，其元素是 Task。
- **进入生成**：dp_rank_context选择计数最少的 rank，在 with 使用期内增加计数，退出时减回。

完整控制骨架与字段作用见state 与执行结构。下面三段继续展开生成与结果处理的局部路径。

**1. 选中函数，准备异步调用（338–344）**

```python
custom_func_path = sample.generate_function_path or args.custom_generate_function_path
generate_func = load_function(custom_func_path) if custom_func_path is not None else generate

if custom_func_path is not None and "evaluation" in inspect.signature(generate_func).parameters:
    generate_call = generate_func(args, sample, sampling_params, evaluation=evaluation)
else:
    generate_call = generate_func(args, sample, sampling_params)
```

- `custom_func_path` 是导入路径字符串；单样本指定值优先，否则采用全局值。
- `generate_func` 是装载得到的函数对象。本场景指向 `examples.coding_agent_rl.generate.generate`，它声明了 `evaluation` 参数，因此走第一条调用分支。
- 这里判断的是自定义函数是否声明 `evaluation` 参数，不是判断 `evaluation` 是否为 True。本例 `evaluation=False` 仍走第一支；传参选择之后，两条路径都会继续判断 `abort_mode`。
- `generate_call` 是这次调用创建的协程对象；得到它还没有取得生成结果，下一段才交给包装器等待。
- 如果没有自定义路径，则用同文件的默认 `generate`。这里不重读默认生成内部。

**2. 等待并接住返回值（346–351）**

```python
if getattr(generate_func, "abort_mode", None) == "request":
    sample = await _run_request_abortable_generate(state, sample, generate_call)
else:
    sample = await _run_server_abort_generate(state, generate_call)
# 外围 finally 在源码 350–351 释放 semaphore
```

- 本场景的 Coding Agent `generate` 没有设置 `abort_mode="request"`，走第二条等待入口。当前进入 _run_server_abort_generate：活跃计数加一，等待已有 generate_call，finally 减一后交回结果；另一支的取消处理未展开。
- `sample` 在函数入口是单个输入对象，这次赋值后可以是生成器返回的列表。同名变量不保证始终是同一对象或同一形状。
- 接下来传递任务上下文、执行 hook，再传递上下文；后面的评分检查使用的是这时的结果。队列字段与 hook 实现暂按接口保留。

**3. 结果后处理：生成后的 sample 交给谁（353–355）**

当前 Coding Agent 已交回 list[Sample]；这里的变量虽然仍叫 sample，内容可以是列表。退出 DP 上下文、归还 semaphore 名额后，进入下面三行：

```python
sample = inherit_queue_context(queue_input, sample)
sample = await apply_rollout_sample_hooks(args, sample, evaluation=evaluation)
sample = inherit_queue_context(queue_input, sample)
```

- `queue_input` 是生成前保留的输入快照；第一行进入 inherit_queue_context，让生成器返回的 Sample 继承原任务的队列身份等上下文，不会把结果内容整体改回输入。
- 中间进入 apply_rollout_sample_hooks。无配置就原样返回；有配置则逐个 Sample 按顺序执行 hook，接住原地修改或替换对象。
- hook 也可能返回新 Sample，因此最后再继承一次任务上下文。后面的评分判断接收这一轮处理后的结果。

**4. 按结果决定是否补奖励（357–380）**

**先只读一条：返回列表，只给缺少奖励的 Sample 补分**

**入口条件**：生成和 hook 已结束，`group_rm=False`，返回的是 Sample 列表，且没有成员处于 ABORTED。下面是原分支的教学裁剪，省略上述分支判断和追踪包装。

```python
samples = sample
samples_need_reward = [sample for sample in samples if sample.reward is None]
rewards = await batched_async_rm(args, samples_need_reward)
for sample, reward in zip(samples_need_reward, rewards, strict=False):
    sample.reward = reward
return samples
```

| 看什么 | 本分支的最小记录 |
| --- | --- |
| 输入 | 生成后的一组 Sample，部分可能已有 reward |
| 动作 | 筛选缺奖励的成员 → 取得对应奖励列表 → 逐个写回 |
| 输出 | 原来的完整 Sample 列表，缺少的 reward 已补入 |
| 本轮子函数 | batched_async_rm 的分派与返回；具体算分仍留白 |

示意输入 `[A(reward=None), B(reward=0.0)]`，筛选后只把 A 交给评分入口。**假设**返回 `[1.0]`，则写回后仍返回 `[A(reward=1.0), B(reward=0.0)]`。名称和数值仅为解释分支的构造例子，不是本次实际运行；也不代表正常 Coding Agent 必然缺分。

这几行仍属于 generate_and_rm 的内部阶段，放在本父函数卡，不另建“reward 区域”或“group_rm”函数卡。实际算分算法继续留白。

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
<summary id="card-batched_async_rm"><code>batched_async_rm</code></summary>

[`slime/rollout/rm_hub/__init__.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/rm_hub/__init__.py#L99-L110)

**使用场合**　生成结果需要补分时，父函数把筛选后的 Sample 列表交来；本场景仍是 group_rm=False、列表返回、无 ABORTED。

**具体内容**　有全局自定义评分路径时，把整个列表交给该函数；否则逐个调用 async_rm，并等待收集奖励列表。本函数不显式给 sample.reward 赋值。

**本场景的输入与输出**

**输入**：args 提供 custom_rm_path；samples 接收父函数的 samples_need_reward。当前调用没有额外 kwargs，本函数允许继续把它们传给评分函数。group_rm 已由父函数处理，此处不再判断。

**输出**：默认路径返回按输入顺序排列的奖励列表；自定义路径直接返回自定义函数的结果，要求它遵守批量评分接口。父函数负责把奖励与原来的缺分成员配对写回。

下面是完整函数，保留真实名称与参数：

```python
async def batched_async_rm(
    args,
    samples: list[Sample],
    **kwargs,
) -> list[int | float]:
    if args.custom_rm_path is not None:
        # Ensure the custom reward function is implemented in batch mode
        rm_function = load_function(args.custom_rm_path)
        return await rm_function(args, samples, **kwargs)
    tasks = [async_rm(args, sample, **kwargs) for sample in samples]
    rewards = await asyncio.gather(*tasks)
    return rewards
```

- **有 custom_rm_path（104–107）**：加载评分函数，整个 samples 列表传入一次，等待并直接返回结果。自定义函数需要支持批量输入；这里没有逐项调用或重新排序。
- **没有 custom_rm_path（108–110）**：每个 sample 创建一次 async_rm 调用。tasks 这个变量此时存的是协程对象；gather 调度并等待它们，成功时按传入顺序交回结果，完成先后不改变配对关系。

教学示意：samples=[A, B]。即使 B 先完成，只要走默认路径，返回列表仍是 [A 的奖励, B 的奖励]。这里不假设具体分数，也不表示实际运行过评分器。

**本轮校准：自定义函数与 rm_type 不是完全互斥的两类**

load_function 加载的是 Python 评分函数，不等于加载神经网络奖励模型。自定义函数可以调用模型，也可以执行规则或测试，具体由函数实现决定。

依据 async_rm:55–72 的入口优先级，完整独立调用还支持全局 args.custom_rm_path。沿当前批量默认分支进入时，该全局路径已知为 None，所以不会命中。rm_type 优先取 sample.metadata 中的值，再取 args.rm_type；本轮只校准选择关系，不展开各算法。

因此，“自行设置奖励方式 / 选择框架提供的评分方式”是可用的第一层理解；需要保留的补充是：逐样本的 async_rm 也能选择该样本的自定义评分函数。

**读完返回**：本函数 return rewards → 父函数 368 接住 rewards → 369–370 配对写回 → 371 返回完整 samples。

</details>

<details>
<summary id="card-_session_id"><code>_session_id</code></summary>

[`examples/coding_agent_rl/generate.py`](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/examples/coding_agent_rl/generate.py#L308-L313)

**使用场合**　`generate` 已从 `md` 取得题目编号 `instance_id`，在调用 `open_session` 登记配置前，需要为本次 Agent 执行取得一个 `session_id`。

**具体内容**　优先返回样本已有的非空编号；没有旧编号时，若两个样本索引都不是 `None`，用题目编号与索引拼接；否则用题目编号与随机串拼接。返回字符串，本函数不修改 Sample，也不登记 Session 配置。

**本场景的输入与输出**

沿用 base_sample 参考中的源码测试例子：题目编号为 `demo-1`，两个索引均为 `0`，原先没有执行编号。下面只展示本函数实际读取的字段，Sample 中的其他内容仍然存在。

**输入**：函数中的 `sample` 对应调用方的 `base_sample`；`instance_id` 是另一个实参。

```text
sample → base_sample（Sample 对象）
    session_id = None
    index = 0
    group_index = 0

instance_id = "demo-1"
```

**输出**：返回一个字符串。

```python
"cagent-demo-1-0-0"
```

- 其中 `demo-1` 来自题目编号，后面两个 `0` 分别来自 `sample.index` 与 `sample.group_index`。
- 本函数返回时尚未修改 `sample.session_id`；外面的赋值语句随后才将返回值写回 `base_sample.session_id`，并保存为局部变量 `session_id`。
- `metadata` 和 `prompt` 不参与本函数的拼接。题目编号已经在调用前从 `md["instance_id"]` 取出，再作为单独参数传入。

**实际规则：依次选择一种返回方式（308–313）**

```python
def _session_id(sample: Sample, instance_id: str) -> str:
    if sample.session_id:
        return sample.session_id
    if sample.index is not None and sample.group_index is not None:
        return f"cagent-{instance_id}-{sample.index}-{sample.group_index}"
    return f"cagent-{instance_id}-{secrets.token_hex(8)}"
```

1. **已有非空编号**：直接返回，例如 `"saved-id"`；不再把它与题目编号或索引拼起来。
2. **没有旧编号，且两个索引齐全**：返回 `cagent-{instance_id}-{index}-{group_index}`，本例就是 `"cagent-demo-1-0-0"`。判断的是是否为 `None`，所以索引 `0` 可以使用。
3. **没有旧编号，且至少一个索引缺失**：返回题目编号加随机串，例如 `cagent-demo-1-<16位十六进制随机串>`。这里是形状示意；`secrets.token_hex(8)` 的具体结果不固定。

相同题目编号与索引会拼出相同字符串，本函数不检查 Adapter 中是否已登记该编号。返回后接到 BaseAdapter.open_session，由那里处理配置登记和重复编号。

</details>

{{< reading-card-navigation >}}
