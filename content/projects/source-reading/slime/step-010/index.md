---
title: "010 · 生成接入与奖励归属"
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

- **整体目标**：理解自定义 Agent 怎样接入 Slime 的生成与评分流程。
- **本步问题**：框架怎样通过共享 `state` 控制一次生成，接住结果，并决定后续评分？
- **阅读范围**：先跟一个新 `Sample`，沿 Coding Agent 返回样本列表的路径读通，保留生成准入、中止检查、名额释放和评分责任的边界。

### 2. 指挥官函数

- **本步入口**：[sglang_rollout.py::generate_and_rm](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L289-L380)，组织受控生成、资源释放、样本后处理与评分。
- **调用者**：`generate_and_rm_group:425` 为每个待生成 Sample 创建本函数的任务；本步只定位这一交接。
- **已读下游**：`examples/coding_agent_rl/generate.py::generate → _generate`，负责一次 Coding Agent 任务；此次从框架调用侧接回它。

### 3. 给出真正干活的核心骨架

#### 3.1 整体位置：回到 Coding Agent 的调用方

```text
generate_and_rm_group
  └─ 创建任务：generate_and_rm(...)              ← 本步指挥官
       └─ 选中并等待：Coding Agent generate(...)
            └─ _generate(...)                  ← 前一主题的单题主线
```

- **进入**：`generate_and_rm_group` 将一份待生成的 `Sample` 交给本函数。
- **返回**：Coding Agent 交回样本列表，本函数先释放生成名额，再完成后处理与奖励检查，把结果交回 `generate_and_rm_group`。

#### 3.2 核心骨架：共享状态 → 受控生成 → 结果处理 → 评分交付

```python
# 1. 共享状态与输入上下文
state = GenerateState(args)
queue_input = copy.copy(sample)  # 316：生成前，浅拷贝输入，供后面继承上下文
if hasattr(sample, "_queue_lease") or hasattr(sample, "_queue_receipt"):
    queue_input.queue_generation_requests = ...  # 318–325：旧记录 + 本次生成请求

# 2. 受控生成：获取名额、分批放行、检查中止
await state.semaphore.acquire()
try:
    await state.generation_pacer.wait()
    if state.aborted:
        sample.status = Sample.Status.ABORTED
        return sample

    with state.dp_rank_context() as _:
        generate_func = load_function(...)  # 本例用自定义生成器；无自定义时用 generate
        if ...:  # 自定义生成器的签名包含 evaluation
            generate_call = generate_func(..., evaluation=evaluation)
        else:
            generate_call = generate_func(...)

        if getattr(generate_func, "abort_mode", None) == "request":
            sample = await _run_request_abortable_generate(state, sample, generate_call)
        else:
            sample = await _run_server_abort_generate(state, generate_call)
finally:
    state.semaphore.release()

# 3. 结果处理：保持任务归属，运行样本后处理
sample = inherit_queue_context(queue_input, sample)
sample = await apply_rollout_sample_hooks(..., sample)
sample = inherit_queue_context(queue_input, sample)

# 4. 评分与交付：只给缺失奖励的结果补分
if args.group_rm:  # 当前：是否把评分留到调用者收齐整组后
    return sample

samples = sample  # 当前阅读路径：生成器返回列表
if any(sample.status == Sample.Status.ABORTED for sample in samples):
    return samples

samples_need_reward = [sample for sample in samples if sample.reward is None]
rewards = await batched_async_rm(..., samples_need_reward)  # 当前：进入批量评分分派
for sample, reward in zip(samples_need_reward, rewards, strict=False):
    sample.reward = reward
return samples
```

- **共享控制**：`state` 通常复用进程内缓存的同一对象；`semaphore` 管生成名额，`generation_pacer` 分批放行，`aborted` 决定此时是否继续生成。
- **资源边界**：名额覆盖启动等待和生成，由 `finally` 归还；hook 与评分在释放之后执行。
- **数据交接**：第一部分先保存 `queue_input`，第二部分的 `sample = await ...` 接住生成结果，第三部分再从同一个 `queue_input` 向结果继承上下文；后续按配置、状态与缺失奖励决定交付方式。

#### 第一部分补读：queue_input 何时创建，后面交给谁

创建位置是 [generate_and_rm:316–325](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L316-L325)：**已取得 state，还没有申请 semaphore 名额，更没有调用生成器**。

```text
进入函数的 sample（待生成输入）
    ├─ copy.copy(sample) → queue_input（保留输入的上下文）
    │    └─ 输入有 lease 或 receipt 时：追加本次生成请求记录
    │
    └─ 交给生成器 → sample = await ...（此时 sample 可以指向新的结果列表）
                        ↓
       inherit_queue_context(queue_input, sample)  ← 353：给生成结果继承上下文
                        ↓ hook 可能再次替换结果
       inherit_queue_context(queue_input, sample)  ← 355：仍从同一份输入继承
```

- `queue_input` 是本函数内创建的局部对象；`copy.copy` 是浅拷贝，不是把输入放进队列，也不会申请新的队列任务。它保留输入当时已有的属性，但其中的嵌套可变对象仍可能共享，不能理解为完全冻结的历史快照。
- 只有输入带 `_queue_lease` 或 `_queue_receipt` 时，才在 `queue_input` 上记录本次的采样参数、生成函数路径和输入索引；已有请求历史也保留。具体字典内容暂时省略。
- 普通输入同样会创建 `queue_input`；输入没有的队列字段，不会因这次浅拷贝而出现，后面继承时会跳过。

当前从 `353` 回查这里，接清来源后回到 [inherit_queue_context 函数卡](#card-inherit_queue_context)。六字段的具体来源仍见字段参考，不在 scope 中展开完整队列协议。

#### 3.3 with 主体的分支：选择生成器、准备调用、选择等待方式

分支写在 **generate_and_rm 的 `with state.dp_rank_context()` 主体**中。dp_rank_context 自身只管理 rank 计数；下列两种等待分支都处于同一个 DP 计数上下文内。

| 位置 | 判断及分支 | 当前 Coding Agent 路径 |
| --- | --- | --- |
| 338–339：选生成器 | 优先 sample.generate_function_path，再用 args.custom_generate_function_path；无自定义路径时用默认 generate | 使用全局路径加载 Coding Agent generate |
| 341–344：准备调用 | 自定义函数签名含 evaluation 时传该关键字，否则只传前三项实参 | 传 evaluation=False，得到 generate_call |
| 346–349：选等待方式 | abort_mode == request 时用 _run_request_abortable_generate；否则用 _run_server_abort_generate | else：进入本轮函数卡 |

两次条件判断按顺序执行：先决定怎样传参，再决定怎样等待。前一项不是 `if evaluation`：检查的是自定义函数是否声明 `evaluation` 参数；即使当前值为 False，也可以走传入该参数的分支。

- **本轮展开**：[_run_server_abort_generate](#card-_run_server_abort_generate)，看计数登记、等待结果与退出减回。进入时 generate_call 已存在，先按本例 Coding Agent 的协程对象理解。
- **保留另一支的位置**：[_run_request_abortable_generate:258–274](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L258-L274)，本轮不展开取消协议，也不建其卡片。
- **返回主线**：本轮方法先执行自身 finally 减回 active_server_generations，再返回 `349`；正常情况下离开 DP 上下文减回 rank 计数，随后 `351` 归还生成名额，`353` 继续结果处理。

#### 3.4 沿骨架阅读：先看控制范围，再看范围内的调用

进入下面的导航前，先短回顾 [Sample 类卡](#card-sample)，再看 [GenerateState 类卡](#card-generatestate)：一份任务数据怎样使用共享运行状态。两个对象的整体定位继续作为讲解参考。

| 骨架位置 | 本轮看清什么 | 源码入口与返回位置 |
| --- | --- | --- |
| [① 状态与输入上下文](#card-generatestate) | 一份输入 Sample 使用哪些共享状态；queue_input 何时保存 | [306–325 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L306-L325)。取到 state 后复制输入，再申请生成名额 |
| [② 取得名额与分批放行](#card-semaphore-acquire) | semaphore 控制并发量，[AsyncPacer.wait](#card-asyncpacer-wait) 控制放行节奏，随后检查中止 | [329–335 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L329-L335)。获准后进入 [DP rank 上下文](#card-generatestate-dp_rank_context) |
| [② 选择函数与传参](#card-single-generator) | 样本上的路径优先，自定义函数的签名决定是否传 evaluation | [337–344 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L337-L344)。生成调用对象随后交给等待分支 |
| [② 等待结果与释放名额](#card-_run_server_abort_generate) | 本例等待 Coding Agent，退出时减回计数并归还名额 | [346–351 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L346-L351)。另一种按请求中止的路径见 3.3，正常返回后进入结果处理 |
| [③ 继承上下文与执行 hook](#card-inherit_queue_context) | 先继承输入任务上下文，执行 [apply_rollout_sample_hooks](#card-apply_rollout_sample_hooks)，再对可能替换的结果继承一次 | [353–355 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L353-L355)。后续评分接收最后一次继承的结果 |
| [④ 决定奖励归属并交付](#card-single-rewards) | group_rm 将补分留给组级。当前列表路径保留已有分数，把缺分成员交给 [batched_async_rm](#card-batched_async_rm) | [358–380 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L358-L380)。ABORTED 提前返回，正常结果配对写回，再由组级调用方收齐 |

此前第三部分导航：生成器的 list[Sample] → `353` 继承输入任务上下文 → `354` 进入 apply_rollout_sample_hooks → 先看 paths 是否为空，再看列表递归与单个 Sample 的 hook 链 → `355` 再次继承上下文 → `358` 判断评分责任。当时先展开 inherit_queue_context，iter_samples 只按遍历接口理解；hook 的 `_apply_to_sample` 作为其下一层辅助，不自动深入业务 hook 或完整队列协议。

此前在 inherit_queue_context 内先补 source 上字段的来路：六字段来源、用途与继承规则。这只为理解当前拷贝服务，不预设已经读完各个队列模块。

进入第三部分时，`sample` 是接收返回值的变量名，当前内容为 list[Sample]；`queue_input` 是第一部分保存的输入快照。无配置 hook 时中间步骤原样返回；配置存在时，hook 可以更新或替换单个 Sample，因此保留前后两次上下文继承。

具体输入输出与逐段说明见 [generate_and_rm 函数卡片](#card-generate_and_rm)。**停止位置**：能说明任务怎样受控生成、何时释放名额，以及结果怎样完成后处理和评分交付；状态内部算法、队列协议与评分器实现按后续问题展开。

### 版本说明

- 源码固定为 `18868a79b0b083a093798a94ed0f8cb4f71b9c14`；本步卡片使用这一版本。

{{< step-reading-panes tables="1" >}}

## 短期记忆（Short-term memory）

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

<strong id="card-single-generator" tabindex="-1">1. 选中函数，准备异步调用（338–344）</strong>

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

<strong id="card-single-rewards" tabindex="-1">4. 按结果决定是否补奖励（357–380）</strong>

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
<summary id="card-_run_server_abort_generate"><code>_run_server_abort_generate</code></summary>

[`slime/rollout/sglang_rollout.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L277-L285)

**使用场合**　生成函数已经选定，调用已产生可等待的 generate_call。生成函数没有声明 `abort_mode == "request"` 时，由本方法接手等待；当前 Coding Agent 走这一支。

**具体内容**　增加共享的 active_server_generations 计数，等待已有 generate_call，原样交回其结果；无论正常、异常还是取消退出，都在 finally 中减回计数。

**本场景的输入与输出**

**输入**：

- `state`：共享 GenerateState，本方法使用其整数计数 active_server_generations；初始值由 reset 设为 0，但进入本次调用时可能已有其他活跃生成。
- `generate_call`：前面的 `generate_func(...)` 已经产生的可等待对象。当前场景为 Coding Agent generate 的协程对象，不是函数名、导入路径或 Sample。

**输出**：正常完成时，原样返回 generate_call 的结果；当前 Coding Agent 场景是 `list[Sample]`，通用接口允许 `Sample | list[Sample]`。函数不补奖励、不改结果形状，未取得真实生成结果的具体内容。

完整方法：

```python
async def _run_server_abort_generate(
    state: GenerateState,
    generate_call: Awaitable[Sample | list[Sample]],
) -> Sample | list[Sample]:
    state.active_server_generations += 1
    try:
        return await generate_call
    finally:
        state.active_server_generations -= 1
```

| 阶段 | 本方法直接做什么 | 后续关系 |
| --- | --- | --- |
| 进入 | active_server_generations 加一 | 登记本次活跃等待 |
| 等待 | await generate_call | 由实际生成器执行任务 |
| 退出 | finally 将同一计数减一 | 正常结果继续返回；异常或取消继续向外传播 |

`return await` 得到结果后仍先执行 finally，再把结果交回调用者。本方法是普通 async 函数，不使用 @contextmanager；这里的 try/finally 同样用于保证退出时清理登记。

**名字中的 abort 对应哪里**

真正的 `abort:454–463` 查看这个计数：非零时进入服务端中止流程，取得 worker 地址并调用 abort_servers_until_idle。本轮只定位计数的使用方，不展开远端中止实现。

本函数没有检查 `state.aborted`，也没有在内部把异常转换为 ABORTED 样本；另一支 `_run_request_abortable_generate` 则登记可取消 Task 并处理相应取消情况。两支的选择属于父函数。

**与前面两种控制的区别**

| 控制 | 保存的内容 | 作用范围 |
| --- | --- | --- |
| semaphore | 可用生成名额 | 包括 pacer 等待及后续生成；父函数 finally 归还 |
| dp_counts[rank] | 每个 DP rank 的当前登记数 | with 上下文的进入与退出 |
| active_server_generations | 当前采用服务端中止方式的活跃生成数 | 本包装函数等待 generate_call 的期间 |

**局部验证**

2026-10-26，Python 3.12.3 从真实源码 AST 提取原函数，用简短协程和占位结果检查包装行为，未构造模型或修改原方法：

```text
Success: during=1, after=0, same result object=True
Failure: during=1, after=0, ValueError propagated
Cancellation: during=1, after=0, CancelledError propagated
```

验证了计数归还与结果/异常透传；不是实际 Coding Agent、模型或服务端中止运行。

</details>

<details>
<summary id="card-inherit_queue_context"><code>inherit_queue_context</code></summary>

[`slime/data/transport.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/data/transport.py#L207-L230)

**使用场合**　队列交出一份任务后，生成器或 hook 可能创建新的 Sample 来保存回答。新对象可能没有原任务的队列凭据，后续就无法按原凭据登记这份结果。

**具体内容**　遍历输出中的 Sample，将源对象里存在的六种队列字段按规则深拷贝到输出；已有任务身份冲突时抛错。返回原来的 output。

**本场景的输入与输出**

**输入**：source 对应生成前保存的 queue_input；output 对应当前生成结果，当前 Coding Agent 路径为 list[Sample]。第二次调用时，output 是 hook 处理后的结果。

**输出**：返回同一个 output 对象。函数修改其中的 Sample 字段，不新建结果列表，也不覆盖 response、tokens、reward 等生成内容。

**先补输入对象是怎样得到这些字段的**

当前最大的前置缺口是“Sample 类没有字段，source 为什么会有”。现在先看字段附加的运行时阶段：QueueReader.get_samples 在返回任务前给实例写入领取凭据等字段，generate_and_rm 再给 queue_input 追加请求记录。只有 source 已有的值才会被本函数继承。此前把继承方法归为 QueueDataSource.get_samples 的说法，现精确为 QueueReader 定义、QueueDataSource 继承使用。

**先看一份结果前后发生了什么**

这里的 queue 是任务队列，context 是随这份队列任务携带的信息；inherit 指把这些信息传给结果，不是 Python 的类继承。先只观察 `_queue_lease` 这一项，它保存的是任务领取凭据。

下面用“任务 A / 凭据 A”代称真实凭据，只展示职责，不伪造完整 Lease 或实际运行值：

| 对象 | 调用前 | 调用后 |
| --- | --- | --- |
| `queue_input`：原输入快照 | 题目 A，以及队列发放的凭据 A | 仍保存原信息 |
| `output` 里的新 Sample | 生成出来的回答/轨迹，尚无凭据 A | 回答/轨迹不变，补上凭据 A |

```text
原输入 queue_input：题目 A + 凭据 A
新结果 output：     回答/轨迹
                         ↓ inherit_queue_context
新结果 output：     回答/轨迹 + 凭据 A
```

**它解决的是“这份新结果按哪份已领取任务的凭据交回去”，不解决“怎样生成或修改回答”。** 如果一次生成返回两个新 Sample，两者都可以继承同一原任务的信息。

这个用途有真实上下游：队列读取处 `queue_data_source.py:1095` 给输入 Sample 写入 `_queue_lease`；后面的 `pack_rollout_group:239–248` 从结果中读取这份凭据，用它调用 `controller.complete` 提交结果。凭据不只是题目编号，还关系到这次任务领取；本轮暂不展开其内部字段。

生成器若新建对象，这些动态附加字段不会仅凭“它也是 Sample”就自动存在。函数因此显式复制列出的字段。反过来，原输入没有队列字段时，它就没有这些信息可继承，相关循环会跳过。

**1. 先看它处理哪些字段**

| 字段 | 本轮先按什么职责理解 | 已有字段怎么处理 |
| --- | --- | --- |
| `_queue_lease`、`_queue_receipt` | 队列任务身份与回执 | 输出已存在且不同于 source 时抛错；否则从 source 深拷贝 |
| `queue_generation_requests` | 该任务记录的生成请求信息 | source 存在时，用其深拷贝更新输出 |
| `_queue_source_positions` | 依赖的已有队列结果记录位置，来自任务 metadata | 仅输出缺少时补入 |
| `_queue_original_input` | 最初任务输入的存储引用，恢复重新生成时可以加载 | 仅输出缺少时补入 |
| `_queue_resume_origin` | 当前只确认兼容透传/归档清理；未找到实际写入处，具体用途待查 | 仅输出缺少时补入 |

这些是允许继承的附加字段名单，不是每个 Sample 一开始都具备的六个属性。所有规则先检查 source 是否有字段；没有就跳过。queue_input 是输入的浅拷贝，因此接住了上游已经附加的字段；generate_and_rm 还会在这个快照上追加生成请求记录。

**读取与写入要区分**：getattr(source, name) 从源对象读取字段值，setattr(sample, name, copy.deepcopy(value)) 将值的副本写到输出 Sample。源里存在不等于无条件覆盖：身份字段先检查冲突，其余字段也分强制更新和仅缺失时补入。

逐项写入位置、用途和使用方见六字段来源参考。其中 _queue_resume_origin 之前仅按名称概括为“恢复来源”过于肯定，现已明确标为实际来源待查；queue_generation_requests 是记录，不是执行任务的队列。

**2. 按字段规则继承，保留输出本身**

真实方法：

```python
def inherit_queue_context(source, output):
    """Carry the input authorization across hooks that construct new trajectories."""
    import copy

    from slime.rollout.base_types import iter_samples

    fields = (
        "_queue_lease",
        "_queue_receipt",
        "_queue_source_positions",
        "_queue_resume_origin",
        "_queue_original_input",
        "queue_generation_requests",
    )
    for sample in iter_samples(output):
        for name in fields:
            if not hasattr(source, name):
                continue
            value = getattr(source, name)
            if name in {"_queue_lease", "_queue_receipt"} and getattr(sample, name, value) != value:
                raise ValueError("A generation hook returned a different queue task authorization")
            if name in {"_queue_lease", "_queue_receipt", "queue_generation_requests"} or not hasattr(sample, name):
                setattr(sample, name, copy.deepcopy(value))
    return output
```

`iter_samples` 在这里只按接口理解：遍历单个 Sample 或嵌套列表中的 Sample 叶子，不改变列表形状。每个叶子使用同一个 source 继承字段。

深拷贝意味着输出得到独立的字段副本；例如修改输出的请求记录列表，不会顺带修改源对象的那份列表。身份不同会报错，而不是强行将另一份任务的结果归到当前任务。

**字段不存在，是否说明出错**

这里先问的是 **source 是否有字段**，随后才决定怎样处理 output 中的 Sample：

| 条件 | 本函数的行为 |
| --- | --- |
| source 没有这个字段 | 直接跳过，不报错，也不生成字段值 |
| source 有，输出 Sample 没有 | 从 source 深拷贝到输出 Sample |
| 两边都有 | 按字段规则保留或复制；lease/receipt 值冲突才抛错 |

“逐渐加上去”可以描述整条流程中不同阶段附加信息，但本函数只转交 source 已有的值，不负责产生六项业务信息。六项不是每份 Sample 在每个阶段都必须有：例如新领取任务时写入 lease，并移除旧 receipt；此时没有 receipt 是正常状态。

只有先确认“这条实际路径在这个阶段必须有某字段”，缺失才构成需要回查上游的线索。不能仅凭六项中缺了一项就断言程序出错。当前未取得实际运行对象，以上是固定源码的条件规则。

**为什么它属于正常流程：先完成交接，再阻止身份冲突**

生成器或 hook 返回新 Sample 是被允许的正常行为，新对象未必携带队列字段。因此本函数在正常路径上需要把原输入已有的上下文补到结果里；只检查而不复制，不能完成这次交接。

| 原输入 | 新结果原先携带 | 本函数行为 |
| --- | --- | --- |
| 凭据 A | 没有凭据 | 复制 A，属于正常补全 |
| 凭据 A | 相同的凭据 A | 允许继续，按规则复制 |
| 凭据 A | 不同的凭据 B | 抛 ValueError，阻止带着冲突身份继续 |

此处的 A/B 只是凭据的示意值。报错说明生成器或 hook 交回的身份与当前输入冲突，具体责任需按发生在 353 还是 355 以及上游代码定位，不能仅从报错断言一定是 hook。它核对的是字段身份，不检查回答内容是否真的解答了原题，也不负责完成服务器端提交或授权验证。

正常骨架保留此函数的理由是上下文传递属于结果交接必需的工作；内部的冲突检查与这次传递相邻，保护该交接。读取骨架时先记“生成结果 → 补回输入上下文”，再按需展开检查。

**3. 为什么 hook 前后各执行一次**

```text
queue_input（原任务上下文）
   ├─ 第一次 → 生成器交回的 Sample
   └─ 第二次 → hook 处理后最终保留的 Sample
```

生成器可能新建对象，第一次保证进入 hook 前有任务上下文；hook 又可能返回替换对象，所以第二次重新检查并继承。两次都使用同一个 queue_input。

第一次返回后，父函数到 354 调用 hook；第二次返回后，到 358 判断评分责任。这里和后续内容修改属于同一个后处理阶段，但职责不同。

**局部验证**

2026-10-26，使用固定源码的真实 Sample 类、iter_samples 和本函数，在隔离命名空间验证；仅注入模块入口满足内部导入，未连接队列服务：

```text
No queue fields: same output, no queue identity added
Nested output: identities inherited, source fields deep-copied, existing non-identity field preserved
Conflicting task identity: ValueError
Replacement Sample: same task receipt restored, generated response preserved
```

验证数据是本地构造，task_id、位置和生成请求字段不代表真实作业。未验证队列提交、回执确认或模型训练。

</details>

<details>
<summary id="card-apply_rollout_sample_hooks"><code>apply_rollout_sample_hooks</code></summary>

[`slime/rollout/sample_hooks.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sample_hooks.py#L52-L64)

**使用场合**　生成器已经返回结果，DP 上下文和 semaphore 的生成使用期已结束。框架在判断是否补奖励前，执行用户配置的样本后处理 hook。

**具体内容**　读取 hook 路径。没有配置则原样返回输入；有配置时，对单个 Sample 执行 hook 链，对列表逐项递归处理，接住修改或替换后的 Sample。

**本场景的输入与输出**

**输入**：

- `args`：读取 `rollout_sample_hook_path`，由可重复的 `--rollout-sample-hook-path` 配置为路径列表，默认空列表。
- `value`：当前 Coding Agent 正常生成返回的 `list[Sample]`。调用处变量仍叫 sample，但已经可能是列表；通用接口还接受单个 Sample 和嵌套列表。
- `kwargs`：父函数传入 `evaluation=False`；配置 hook 时还补入当前 rollout_id，优先使用任务上下文中的值，否则使用模块默认值。rollout 上下文机制本轮只定位来源。

示例启动脚本没有显式配置样本 hook；按默认配置理解本场景时，paths 为空，直接返回同一个 value。本轮没有取得实际运行参数，不据此断言任何正在运行的作业都没有 hook。

**输出**：

| 条件 | 输出与对象关系 |
| --- | --- |
| 没有配置 hook | 原样返回 value，同一对象 |
| 配置 hook，输入单个 Sample | 返回 hook 链处理后选定的 Sample，可能是原对象，也可能是替换对象 |
| 配置 hook，输入列表 | 按原嵌套结构生成结果列表；叶子由单样本处理决定 |

不在这里选择评分器或执行框架补奖励。hook 自身的具体业务行为由配置函数决定，不能从这个入口推断它一定计算 reward 或修改某个字段。

**1. 决定是否处理，以及按何种形状处理**

真实入口：

```python
async def apply_rollout_sample_hooks(args, value, **kwargs):
    """Apply user hooks; the owning queue publication persists replay tensors."""

    paths = getattr(args, "rollout_sample_hook_path", None) or []
    if not paths:
        return value
    rollout_id = _task_rollout_id.get()
    kwargs.setdefault("rollout_id", rollout_id if rollout_id is not None else _current_rollout_id)
    if isinstance(value, Sample):
        return await _apply_to_sample(args, value, paths, **kwargs)
    if isinstance(value, list):
        return [await apply_rollout_sample_hooks(args, item, **kwargs) for item in value]
    raise TypeError(f"Rollout sample hooks expected Sample or list, got {type(value).__name__}.")
```

- 先看 paths：无配置时连后面的遍历都不做。
- 当前返回列表时，逐项递归到单个 Sample；此处按列表顺序 await，不新建一批并发 Task。
- 后面的每个 hook 接收一个 Sample，不是把整个列表作为一个参数交给单样本 hook。

**2. 对一个 Sample 顺序应用 hook**

`_apply_to_sample:37–49` 是本轮必要的下一层，先在本卡保留交接，不另建卡：

```python
for path in paths:
    hook = load_function(path)
    result = hook(args, sample, **_accepted_kwargs(hook, kwargs))
    if inspect.isawaitable(result):
        result = await result
    if result is not None:
        if not isinstance(result, Sample):
            raise TypeError(...)
        sample = result
return sample
```

这是教学裁剪，省略错误消息文本。hook 可同步，也可返回可等待对象；需要等待时才 await。`_accepted_kwargs` 只传入 hook 支持的关键字参数，接受 **kwargs 的 hook 则保留全部。

| hook 返回 | 链中的后续行为 |
| --- | --- |
| None | 继续使用当前 Sample；hook 已在原地做的修改仍然保留 |
| 一个 Sample | 用该对象接着执行下一个 hook |
| 其他类型 | 抛出 TypeError，不把错误结果交给后续评分 |

**3. 接回两次任务上下文继承**

inherit_queue_context 从生成前保留的输入中继承队列身份等字段。它按输出中的各个 Sample 操作，返回同一个输出容器，不把生成内容整体换回旧输入。

第一次继承覆盖生成器新建 Sample 的情况，第二次覆盖 hook 又替换 Sample 的情况。没有这些队列字段的普通输入不会凭空得到队列身份；完整队列协议和字段约束本轮暂不展开。

第二次继承完成后，父函数到 `358` 判断 group_rm，之后才检查是否需要补奖励。

**局部验证与边界**

2026-10-26，从固定源码原样提取 Sample 类、load_function、sample_hooks 模块及已有测试中的三个 hook，放在隔离命名空间执行。省去 NumPy/PyTorch 等未使用的模块导入；原方法体不改，未加载完整 Slime 运行环境。

```text
Unconfigured hooks: original Sample object returned
Configured sync + async hooks: nested shape preserved, metadata updated, unsupported kwargs filtered
Invalid hook result: TypeError propagated
```

配置实验采用已有测试场景的 evaluation=True 和 rollout_id=7，与正文当前正常训练参数不同。它用于核对接口行为，不是本次真实生成结果，也未运行模型、队列发布或训练。

</details>

<details>
<summary id="card-asyncpacer-wait"><code>AsyncPacer.wait</code></summary>

[`slime/utils/async_utils.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/utils/async_utils.py#L24-L31)

**使用场合**　当前生成任务已经取得一个并发名额，但大量任务同时往下执行会带来集中调度压力，因此先经过共享 pacer 分批放行。

**具体内容**　取得当前事件循环，为这次调用创建 Future 并加入等待队列；若尚未安排放行，就登记 `_release` 回调；当前任务等待自己的 Future。回调每次取出至多 64 个队列项，将其中未完成的 Future 设为完成，有剩余则稍后继续。

**本场景的输入与输出**

**输入**：隐式 `self` 是 `state.generation_pacer`，由 `GenerateState.__init__:98` 创建的 `AsyncPacer()`。没有显式参数，不接收 Sample。当前任务已取得 semaphore 名额，等待期间仍持有它。

| pacer 字段 | 保存什么 |
| --- | --- |
| `pending` | `deque`，每项是一次 wait 调用创建的 Future；不是 Sample 或 Task 列表 |
| `scheduled` | 是否已经安排了放行回调链；初始为 False，不是手动暂停开关 |

**输出**：正常返回 `None`；本函数没有显式 return。原来的生成任务继续执行 `state.aborted` 检查，Sample 在本方法里不改变。中间产生的 Future 用于等待通知，并不作为返回对象交给父函数。

**1. 登记当前调用，并等待通知（24–31）**

下面是完整的 wait 方法：

```python
async def wait(self):
    loop = asyncio.get_running_loop()
    future = loop.create_future()
    self.pending.append(future)
    if not self.scheduled:
        self.scheduled = True
        loop.call_soon(self._release)
    await future
```

- 每次调用创建自己的 Future，加入同一个 pacer 的队尾。
- 当前没有放行安排时，设置 `scheduled = True`，用 `call_soon` 请事件循环稍后调用 `_release`。这里没有同步执行 `_release()`，也没有创建新的生成 Task。
- 后续调用看到 `scheduled` 已为 True，只登记自己的 Future，不重复启动回调链。
- `await future` 等到这份 Future 完成；挂起的是当前生成任务，事件循环仍可执行回调和其他任务。

**2. 回调完成 Future，使等待者能够继续（33–42）**

`_release` 由事件循环调用，不是 wait 用普通函数调用直接进入。这里按本方法的必要辅助说明，暂不单独建卡。

```python
def _release(self):
    for _ in range(min(64, len(self.pending))):
        future = self.pending.popleft()
        if not future.done():
            future.set_result(None)
    if self.pending:
        asyncio.get_running_loop().call_later(0.001, self._release)
    else:
        self.scheduled = False
```

- 一次回调最多取出 64 个队列项；正常未取消的场景下，对应至多 64 个等待者被放行。
- `future.set_result(None)` 将 Future 设为完成，等待它的任务随后有机会恢复。它不直接执行这份任务后面的生成代码。
- 队列仍有等待项时，设置约 1 毫秒延迟的下一次回调；实际执行时刻取决于事件循环调度，不保证精确间隔。
- 队列清空时，`scheduled` 恢复 False，后续新调用可以再次启动回调链。

**`AsyncPacer._release` 完成等待凭据；`Semaphore.release` 归还并发名额。它们操作的对象不同。**

**3. 回到原来的生成任务**

```text
当前任务：wait → 建 Future、入队 → await Future ───────→ 返回 None → aborted 检查
事件循环：                  call_soon → _release → set_result(None)
```

生成任务恢复后仍持有先前取得的 semaphore 名额。后续批次不检查上一批是否已生成完；因此“每批 64 个”不是“最多同时生成 64 个”。并发数量上限仍由外层 semaphore 控制。

**入队时机、共享队列与批次大小**

`create_future()`、`pending.append(future)` 与安排回调的代码之间没有 await。当前任务运行到 wait 后，先连续创建 Future、立即入队，再走到 `await future` 交还控制；不会先等事件循环检查 pending、批准入队。这里的 pending 是 AsyncPacer 自己的 deque，不是事件循环的内部队列。

多个调用者能在一起排队，是因为同一进程内的生成任务通常取得同一个 GenerateState，并使用其中同一个 generation_pacer。调用者陆续执行 wait，就把各自的 Future 加到同一队列。样本本身仍由各自的生成任务持有。

上游已有一组输入 group；当前所选的新 Sample 路径由 `generate_and_rm_group:417–427` 为各个样本创建 Task，最后用 gather 等待结果：

```python
# 教学裁剪：省略已完成列表、采样参数与其他准备
for idx, sample in enumerate(group):
    tasks[idx] = asyncio.create_task(generate_and_rm(...))
results = await asyncio.gather(*tasks.values())
```

这一处只补来源关系，不展开上游调度。group 是调用方已传来的样本集合；pacer 的一批是当时已在 pending 中的一部分 Future，两者不必一一对应，也不保证同组任务一起开始。

| 数量问题 | 谁决定 |
| --- | --- |
| 同时有多少任务占用生成名额 | semaphore 初始化的容量，等待 pacer 时也占名额 |
| 一次回调取出多少等待项 | `min(64, len(self.pending))`，不等队列凑满 64 |
| 输入组里有多少 Sample | 上游传入的 group；不是 loop 临时把样本合成组 |

例如回调执行时只有 3 个正常等待项，就处理这 3 个；有 100 个，则这次最多处理 64 个，其余安排后续回调。它让任务分批有机会继续，不承诺任务在同一物理时刻执行，也不把多个样本合成一次模型请求。

**局部运行证据**

2026-10-26，从固定本地源码原样提取 AsyncPacer 类，在 Python 3.12.3 中运行 130 个 wait 调用；仅在子类回调外记录每批队列减少量，不改原实现。每个任务离开 pacer 后等待同一个尚未打开的 Event，以观察前批任务未完成时后批能否继续。

```text
Release batches: [64, 64, 2]
wait() returned None: 130 tasks
Tasks still awaiting downstream gate: 130
Pending: 0 ; scheduled: False
```

这是本地控制流程实验，不含真实生成、网络、SGLang 或沙箱；130 是实验设置，不是当前 Slime 并发配置。它验证正常批次与后续任务仍在运行的关系，不是性能测试或实际延迟保证。

</details>

<details>
<summary id="card-semaphore-acquire"><code>Semaphore.acquire</code></summary>

[`Lib/asyncio/locks.py`](https://github.com/python/cpython/blob/v3.12.3/Lib/asyncio/locks.py#L363-L397)

**使用场合**　当前 `generate_and_rm` 已带着一份待处理的 Sample 运行，在真正生成前向共享的 `state.semaphore` 申请一个名额。

**具体内容**　可以立即取得名额时，扣减可用计数并返回 `True`；暂时不能取得时，登记等待并挂起当前任务，取得名额后返回 `True`。它没有 Sample 参数，不从数据队列取任务，也不执行模型生成。

**本场景的输入与输出**

**输入**：隐式的 `self` 是 `state.semaphore`，调用时没有其他实参。当前任务与 Sample 已经存在；`sample` 不传进此方法。

对象来自 Slime 的 `GenerateState.__init__:95–97`：

```python
self.semaphore = asyncio.Semaphore(
    concurrency if concurrency is not None else args.sglang_server_concurrency * get_rollout_num_engines(args)
)
```

这里的初始值确定生成名额数量；当前实际配置值未取得，不填假设数值。单例与配置细节回查 GenerateState 类卡。

**输出与副作用**：成功完成 `await` 后返回 `True`，当前任务取得一个名额。Slime 调用处没有接收这个布尔值，继续执行 pacer 等待。此方法不返回 Sample、回答或 reward，也不负责释放已经取得的名额。

**两条正常路径**

| 进入时 | 方法怎样处理 | 成功后回到哪里 |
| --- | --- | --- |
| 可以立即取得名额 | 扣减可用计数，返回 `True` | 父函数进入 `try`，执行 `pacer.wait()` |
| 暂时不能取得名额 | 将一个 Future 登记到等待队列，`await` 它；被唤醒并取得名额后返回 `True` | 同一个任务、同一份输入，继续相同位置 |

CPython 3.12.3 的 `locked()` 同时考虑计数和已有等待者，不能把立即取得的条件简化为只检查 `_value > 0`。第一遍先看下面几处真实语句；这是教学裁剪，省略等待队列初始化、移除登记、唤醒后续等待者及取消处理。

```python
if not self.locked():
    self._value -= 1
    return True

# 暂时不能取得：登记当前等待
fut = self._get_loop().create_future()
self._waiters.append(fut)

# 原实现有 try/finally 和取消处理包围这行
await fut

# 原实现还会按情况唤醒后续等待者
return True
```

等待期间，挂起的是当前任务，事件循环可以运行其他任务。另一个任务释放名额时，标准库会安排等待者继续；`release()` 与等待者恢复不是同一行代码同步完成。

**读完回到父函数**

成功取得后才进入外层 `try`。名额覆盖 pacer 等待和生成，父函数退出这一段时在 `finally` 里归还；后面的 hook 和评分在释放之后执行。如果在取得名额前被取消，不会进入这个 `try`；内部取消后的计数修复留待后续。

**局部运行证据**

2026-10-26，使用本地 Python 3.12.3、`asyncio.Semaphore(1)` 与两个任务验证：A 先取得唯一名额，B 等待，A 释放后 B 取得并归还。实验用 Event 确认 B 已进入等待，不依赖固定睡眠时间。输出为：

```text
A acquired: True; locked: True
B waiting: True
B acquired after A released: True
All permits returned: True
```

这是标准库的最小实验，数字 `1` 是实验设置；没有构造 Slime `GenerateState`，也没有运行真实生成、沙箱或训练。

</details>

<details>
<summary id="card-generatestate-dp_rank_context"><code>GenerateState.dp_rank_context</code></summary>

[`slime/rollout/sglang_rollout.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L123-L133)

**使用场合**　当前任务已取得生成名额、通过 pacer，且没有中止，随后调用这个方法取得上下文管理器，在 `with` 的范围内执行生成。

**具体内容**　从在途计数最少的 DP rank 中随机选一个，增加其计数并记录编号；交给 with 主体使用，退出时减少该 rank 的计数。

**本场景的输入与输出**

本方法用 `@contextmanager` 包装，调用时得到上下文管理器；进入时 `yield` 交出 rank 编号。调用方用 `_` 接住它，本方法本身不生成 Sample。

**与 HarnessContext 的区别**

| 名称 | 是什么 | 怎么使用 |
| --- | --- | --- |
| HarnessContext | 保存工作目录、会话编号、Adapter 地址等信息的数据类 | 创建 `ctx`，传给其他方法读取字段 |
| `GenerateState.dp_rank_context` | 定义在 GenerateState 上的方法；调用后得到上下文管理器 | `with` 进入时登记计数，离开时归还计数 |

这里的 `context` 指“一段代码执行期间的上下文管理”，与保存运行参数的 `HarnessContext` 用途不同。类卡保存 `dp_counts` 等字段的含义，本方法卡保存对这些字段的一次操作；父函数 generate_and_rm保留四处控制语句之间的顺序。

`with state.dp_rank_context() as _:` 中，右侧调用产生上下文管理器，`_` 收到的是进入时 `yield` 交出的整数 rank，而非一个 HarnessContext 式的参数对象。

**进入与退出怎样改变计数**

教学构造：假定 `state.dp_counts = [2, 0, 1]`，期间没有其他任务修改计数。

| 时机 | 本例中的变化 |
| --- | --- |
| 进入 | rank 1 的计数最少，选中它；`dp_counts` 变为 `[2, 1, 1]`，`dp_rank = 1` |
| 使用期 | `yield 1`，随后运行 with 主体中的生成代码 |
| 退出 | `finally` 将 rank 1 的计数减一，回到 `[2, 0, 1]`；`dp_rank` 没有恢复为旧值 |

真实方法：

```python
@contextmanager
def dp_rank_context(self):
    candidates = [i for i, count in enumerate(self.dp_counts) if count == min(self.dp_counts)]
    dp_rank = int(np.random.choice(candidates))
    self.dp_counts[dp_rank] += 1
    self.dp_rank = dp_rank
    try:
        yield dp_rank
    finally:
        self.dp_counts[dp_rank] -= 1
        assert self.dp_counts[dp_rank] >= 0
```

最小计数并列时随机选一个。这里确认的是 rank 的选择与计数管理；当前调用处没有直接把这个编号传给模型服务，不能仅据此断定实际请求已路由到对应实例。

**统计什么，进入与退出有什么区别**

`dp_counts[i]` 保存 rank i 当前登记的、尚未退出上下文的生成数量；它不是“系统一共有几个 DP rank”，也不是累计完成的任务数。选择规则是先取计数最小的候选，候选不止一个时随机选一个，不按 0、1、2 的固定次序轮流分配。

本方法用 contextmanager 将同一次使用分成前后两段，不是在进入和退出时分别把整个方法执行一遍：

```text
进入 with
  → 执行 yield 之前：选 rank，计数 +1，记录编号
  → yield dp_rank：将编号交给 as 后的变量
  → 执行调用方 with 内的生成代码
离开 with
  → 从 yield 处恢复，执行 finally：同一 rank 的计数 -1
```

| 时机 | 本方法的操作 | 表示什么 |
| --- | --- | --- |
| 进入 | 选定 rank，并给它 +1 | 本次生成开始占用该 rank 的一份登记 |
| with 内 | 本次登记仍存在，其他调用可以看到增加后的计数 | 本次生成尚未退出上下文 |
| 退出 | 不重新选择 rank，给先前选定的 rank -1 | 本次登记结束 |

把减一放进 finally，使 with 主体正常完成或因异常退出时都执行这项清理。没有减一，已经结束的生成会继续留在计数里，后续选择看到的占用就会失真。这里清理的是 dp_counts 中的登记；self.dp_rank 不在退出时恢复，真实请求路由仍是另一项未展开的问题。

**yield 的分段与 try/finally 的职责**

通用机制已单列为 @contextmanager 参考：可单独回查对象区别、进入/使用/退出时序及清理边界。本卡继续保留 DP 场景中的加一与减一。

这里利用的是生成器可以暂停和继续执行的能力。生成器也是迭代器；contextmanager 包装它，使进入 with 时运行到 yield，离开 with 时再恢复执行。

分界点是 yield，不是把原函数自动拆成 try 与 finally。这个方法的 try/finally 本来就写在源码中：try 围住 yield，finally 保证离开时执行计数减一，包括 with 主体抛出异常的情况。正常离开时恢复 yield 之后的代码，异常离开时在 yield 处送入异常，都会经过本例的 finally。

因此，这里的两个关系分别是：“生成器的暂停与恢复”接到“with 的进入与退出”；“显式 try/finally”保证退出清理。首次进入时的选 rank 和加一甚至位于 try 之前，不能把进入简单等同于执行 try。

</details>

<details>
<summary id="card-sample"><code>Sample</code></summary>

`slime/utils/types.py`

**对象职责**

一份任务与生成结果的数据记录：进入生成前携带输入与状态，生成后记录回答、token 和奖励等信息。

本步的 `sample` 由调用者传入；同一次生成也可能交回多个新的 Sample。它们的执行由共享 GenerateState 控制。

**本步先看的字段**

这里只列当前阅读需要的字段，完整定义见文末源码。

| 字段 | 含义 | 本步用法 |
| --- | --- | --- |
| `prompt` | 任务输入文本或消息列表 | 交给选中的生成实现 |
| `metadata` | 任务相关的业务信息字典 | 由具体生成实现读取；沿用 Coding Agent 的题目信息 |
| `status` | 当前状态，默认 `PENDING` | 已完成结果可提前返回；中止时标为 `ABORTED` |
| `generate_function_path` | 本样本指定的生成函数路径，可为 `None` | 优先于全局生成配置 |
| `response_length` | 已记录的响应 token 数 | 部分续跑时用于处理已有响应的 mask |
| `response`、`tokens` | 回答文本与 token 序列 | 生成实现返回的结果数据；具体填充方式由该实现负责 |
| `reward` | 奖励值或字典；`None` 表示尚未提供奖励 | 非组评分路径只补 `None`，`0.0` 也是已有分数 |
| `loss_mask`、`rollout_log_probs` | 训练位置标记与生成时的 logprob | 接回前一主题的样本导出；本轮暂不展开其内部结构 |

**回到当前函数**

在 generate_and_rm 入口，`sample` 是一个 Sample 对象。等待生成返回后，同名变量可能接住 `list[Sample]`；后面的 `samples = sample` 是给这个列表取另一个变量名。

**类名 `Sample`、一个实例 `sample`、实例列表 `samples` 要分开看。**

本轮进入第三部分：生成结果列表交给 apply_rollout_sample_hooks 逐项处理。hook 可以原地更新单个 Sample，也可以返回替换对象；因此同名 sample 不能仅凭名字判断始终是入口处那个对象。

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
<summary id="card-harnesscontext"><code>HarnessContext</code></summary>

[`slime/agent/harness/common.py`](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/harness/common.py#L42-L54)

**使用场合**　`BaseHarness.run` 已接到沙箱和运行参数，完成用户准备后，将后续配置与启动所需的共同信息组合起来。当前采用 `ClaudeCodeHarness`。

**具体内容**　`HarnessContext(...)` 创建一个本地对象，保存 `workdir`、`session_id`、`adapter_url`，并使用默认的 `model_label="slime-actor"`。调用方将对象命名为 `ctx`，传给后面的配置与启动方法。

**本场景的输入与输出**

沿用 BaseHarness.run 的输入示例：工作目录为 `/workspace/auth0-python`，编号与地址是教学构造值。以下只验证本地对象的构造，不请求该地址。

**输入：三个已有的字符串参数。**

```python
ctx = HarnessContext(
    workdir="/workspace/auth0-python",
    session_id="sid-demo",
    adapter_url="http://adapter-host:18001",
)
```

**输出：一个 HarnessContext 实例，由局部变量 ctx 引用。**

| 对象中的字段 | 本例读取结果 | 在当前 Claude Code 场景中的用途 |
| --- | --- | --- |
| `ctx.workdir` | `"/workspace/auth0-python"` | 后续交给 `run_agent`，指定命令的工作目录 |
| `ctx.session_id` | `"sid-demo"` | 后续放入 `ANTHROPIC_AUTH_TOKEN`，携带已有的会话编号 |
| `ctx.adapter_url` | `"http://adapter-host:18001"` | 后续放入 `ANTHROPIC_BASE_URL`，指定 CLI 请求的 Adapter 地址 |
| `ctx.model_label` | `"slime-actor"` | 后续放入 `ANTHROPIC_MODEL`；是传给 CLI 的模型名称标签 |

**类定义怎样对应这个结果（42–54）**

仅省略源码中的说明文字，完整字段如下：

```python
@dataclass(frozen=True)
class HarnessContext:
    workdir: str
    session_id: str
    adapter_url: str
    model_label: str = "slime-actor"
```

- **类与实例**：`HarnessContext` 是类名；`HarnessContext(...)` 创建一个实例；`ctx` 是引用这个实例的局部变量名，后续通过 `ctx.workdir` 等属性取值。
- **构造与默认值**：`@dataclass` 生成初始化方法，本类没有另一个手写的 `__init__` 要追。调用处传入前三项，第四项使用默认值。
- **冻结字段**：`frozen=True` 防止创建后用普通赋值意外改写字段；例如 `ctx.session_id = "another-session"` 会抛出 `FrozenInstanceError`。语言依据见补充参考。
- **本步数据边界**：`ctx` 保存已有的编号与地址；这次构造不会申请沙箱、登记新会话或发起 HTTP 请求。`sb`、`prompt`、`time_budget_sec` 仍由 `run` 作为独立参数传下去。

**构造后交给谁（103–104）**

- `self.write_config(sb, ctx)` 收到这个对象。当前 `ClaudeCodeHarness.write_config:44–55` 的函数体没有读取 `ctx`，只向沙箱写入 CLI 初始化配置；不能仅凭参数表就认为它使用了全部字段。
- `self.launch_and_wait(sb, ctx, prompt, time_budget_sec)` 继续接收同一个对象。当前实现的 62–65 行读取编号、地址和模型标签，放进 `env`；71 行读取工作目录并交给 `run_agent`。这里先知道字段去向，实际启动留在对应函数中展开。
- `model_label` 不负责加载或切换模型。类说明明确指出：它是 CLI 使用的名称标签，Slime Adapter 服务的是上游 SGLang 已加载的模型。

读完返回 BaseHarness.run 的 **103 行**，下一处是 `write_config(sb, ctx)`。

</details>

{{< reading-card-navigation >}}
