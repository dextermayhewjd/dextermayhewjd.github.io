---
title: "015 · 自定义 generate 的接口约定与接入验证"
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

**Goal：如果换成自己写的 Agent 生成函数，能说明框架怎样调用它、它应交回什么，以及怎样用一个最小测试检查接入是否正确。**

本步把已读的 Coding Agent generate（具体实现）与 generate_and_rm（框架调用方）接起来，从中提炼可复用的接入约定。前者提供一个真实案例，后者给出实际调用与结果处理的要求；最后用最小实现及测试核对两边是否配合。

完成时应能拿出三项具体结果：输入与调用方式的说明、返回数据及双方职责的说明、覆盖正常返回和一个错误／失败情形的验证证据。Sample 字段、评分分支和辅助函数都围绕这三项按需阅读。

前提：先看一个尚未完成的单 Sample，设置自定义生成路径，`evaluation=False`、`group_rm=False`，无额外结果改写 hook。准入成功，业务环境作为已有条件。评估参数仍保留在接口中；其他配置分支按需要对照。

### 2. 找到指挥官函数

**调用方锚点是 generate_and_rm**：它选择生成函数、构造调用、等待结果，再处理 hook 和奖励。**接入方对照是 coding_agent_rl.generate**：这是已经读过的真实 Agent 入口，正常路径把内层 `_generate` 的样本列表交回。

本步重点是两者交接的接口。`load_function`、Trace、准入与中止包装先保留用途；最后的测试用于验证实际行为，不是新的运行时组件。源码版本为 `18868a79b0b083a093798a94ed0f8cb4f71b9c14`。

### 3. 核心骨架与阅读导航

#### 3.1 整体位置

以下沿已读本地 worker 路径定位；不将其冒充 straw 默认分布式执行体。框架实际执行关系与本步阅读顺序分别展示。

```text
AsyncRolloutWorker._loop                       # 已读：持续调度
  ├─ 创建 generate_and_rm_group 的 Task
  │    ├─ 为组内 Sample 创建 generate_and_rm 的任务
  │    │    ├─ 准入、pacer、中止检查、DP 上下文
  │    │    ├─ 选择并调用自定义 generate         # 本步接口入口：338–344
  │    │    │    └─ coding_agent_rl.generate    # 真实接入方：225
  │    │    │         └─ _generate → 样本列表   # 已读 Agent 主线
  │    │    ├─ 等待返回、归还准入名额
  │    │    ├─ 继承上下文、应用样本 hook
  │    │    └─ group_rm=False 时按条件补奖励并返回
  │    └─ 汇总组结果；group_rm=True 时在组级评分
  └─ 登记完成回调 → output_queue → 获取完成结果   # 已读：group handoff
```

具体策略的内部模型/工具循环可由外部 CLI 推进；它们不由本步的调用适配代码逐次驱动。

#### 3.2 本步局部骨架

下面是 `generate_and_rm:338–349` 的真实代码片段。它位于 DP 上下文内，执行后离开生成阶段，再接已读的样本处理和奖励判断。

```python
custom_func_path = sample.generate_function_path or args.custom_generate_function_path
generate_func = load_function(custom_func_path) if custom_func_path is not None else generate

if custom_func_path is not None and "evaluation" in inspect.signature(generate_func).parameters:
    generate_call = generate_func(args, sample, sampling_params, evaluation=evaluation)
else:
    generate_call = generate_func(args, sample, sampling_params)

if getattr(generate_func, "abort_mode", None) == "request":
    sample = await _run_request_abortable_generate(state, sample, generate_call)
else:
    sample = await _run_server_abort_generate(state, generate_call)
```

本步对照的 Coding Agent 声明了 `evaluation`，没有设置 `abort_mode="request"`，因此先走第一条传参分支和第二条等待分支。两项判断的用途不同；包装器内部沿用已有记录，暂不重新下钻。

#### 3.3 固定阅读顺序

| 阅读位置与入口 | 看清什么 | 回到哪里 |
| --- | --- | --- |
| ① [框架怎样调用 generate](#card-contract-call) | 配置路径如何成为函数对象，哪些参数传给实现。 | 在 [_run_server_abort_generate](#card-_run_server_abort_generate) 等待本次调用。 |
| ② [实现怎样交回样本](#card-contract-return) | 一次 Agent 任务如何从会话导出 [Sample](#card-sample) 列表。 | 回到[调用方的状态与奖励判断](#card-contract-rewards)。 |
| ③ [怎样验证接入](#card-test_custom_generate_function_path_supports_user_override) | 测试先核对参数名，再通过框架运行[测试生成函数](#card-contract-custom-generate)。 | 看[结果断言](#card-contract-assertions)覆盖单个 Sample 的哪些字段。 |

第二步内部按“够用的字段结构 → 字段从哪里来、回到父函数后怎样使用 → 按需补查完整定义”推进。类卡保存字段含义，函数卡保存写入和读取的过程；训练消费只先定位用途，后续再进入 BatchBuilder。不单独为 Sample 开新 step，也不预先逐项讲解全部字段。

此前提出的 finish_session 末尾只作为返回字段不清楚时的回查入口，不是进入验证前必须展开的新单元。后续围绕最小 custom_generate 与调用测试理解接入；其中的固定 token、文本和分数是测试替身数据，不能当成完整 Agent 实现或一般训练样本构造规则。

注意：现有测试对形参名称和单个 Sample 返回的断言，比真实 Coding Agent 入口更窄。第三步需要核对这个差别，不能把测试文件当成覆盖所有合法接入形式的规范；本轮尚未运行它。

第三步中的“错误情形”指接入约定出错，不自动等同于主动中止。回看 [_run_server_abort_generate](#card-_run_server_abort_generate) 是为了定位等待和错误传播；其名字包含 abort，但正常生成也会进入。真正的 abort 入口目前只作区别定位，完整取消、服务端停止与收尾不在本轮展开。

下一处建议接回既定主线的 BatchBuilder.convert，回答“生成后的 Sample 怎样成为训练数据”；本轮只定位候选，不创建新 step 或预填函数认识。Trace、完整训练、队列持久化、全部 reward 类型与分布式恢复不在本步展开。

{{< step-reading-panes tables="0" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-generate_and_rm"><code>generate_and_rm</code></summary>

[`slime/rollout/sglang_rollout.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L289-L380)

**使用场合**　框架要为一个新任务生成结果时，由 `generate_and_rm_group` 创建本函数的任务。本场景使用此前读过的 Coding Agent 生成实现。

**具体内容**　取得共享 GenerateState，控制生成的准入、启动节奏和中止检查；选择生成函数，通过异步包装器等待它返回，归还生成名额后继承任务上下文并执行样本 hook，再按结果形状、状态及评分配置决定是否补奖励。

**本场景的输入与输出**

<strong id="card-contract-call" tabindex="-1">Step 015：先对齐调用方与接收方</strong>

本轮只沿自定义 Coding Agent 路径，输入是单个尚未完成的 Sample，`evaluation=False`、`group_rm=False`。准入与运行环境作为已有前提；生成内容尚未实际运行。

```python
# sglang_rollout.py:338–344，真实片段
custom_func_path = sample.generate_function_path or args.custom_generate_function_path
generate_func = load_function(custom_func_path) if custom_func_path is not None else generate

if custom_func_path is not None and "evaluation" in inspect.signature(generate_func).parameters:
    generate_call = generate_func(args, sample, sampling_params, evaluation=evaluation)
else:
    generate_call = generate_func(args, sample, sampling_params)
```

本例沿全局路径选中 `examples.coding_agent_rl.generate.generate`，接收方真实签名是：

```python
async def generate(args, base_sample: Sample, sampling_params: dict[str, Any], evaluation: bool = False):
```

对照时先看三个位置实参：`args → args`、`sample → base_sample`、`sampling_params → sampling_params`。调用方与接收方的局部变量名可以不同；第二个位置传入的仍是同一份基础 Sample。这里没有因为变量改名就新建对象。

`evaluation` 判断的是接收方是否显式声明这个参数，本例声明了，所以即使值为 False 仍以关键字传入。完整输入对照保存在接收方卡片。

这一小段的交付物是协程对象 `generate_call`，不是生成后的样本。本例接下来走 349 行：

```python
sample = await _run_server_abort_generate(state, generate_call)
```

该包装器沿用前序行为：等待 `generate_call` 并把结果交回；本例等待后 `sample` 可成为 Coding Agent 返回的列表。然后回到 353 行继承上下文、应用 hook 与判断奖励。返回字段及验证留到本步第二、第三段；旧完整模型在下方保留。本轮回看包装器与 abort 名字的区别。

**满足签名之后，还需要满足什么**

| 边界 | 本调用方的要求 | 源码位置 |
| --- | --- | --- |
| 能调用 | 接住三个位置实参；若声明并接收 evaluation，则按该关键字传入 | 338–344 |
| 能等待 | 本次调用产生可等待对象，通常用 async def 实现 | 349；包装器 283 的 `await generate_call` |
| 结果能继续处理 | 等待后得到本路径支持的 Sample 或 Sample 列表；正常训练结果的内容和状态还需满足对应下游要求 | 353–380，以及后续训练交接 |

前三个参数是位置传递，名称不要求与调用方的变量相同；顺序和实际接收能力需要匹配。`evaluation=evaluation` 是关键字传递，按名称匹配。奖励归属沿用前序分支：生成函数已有 reward 时可保留，没有时是否补分由后续状态与 group_rm 等条件决定，不能把“generate 必须自己算 reward”列为统一要求。

本步第三段选读的测试还精确检查前三个形参名称，且其返回断言面向单个 Sample。这是该测试的覆盖形式，不能推翻真实 Coding Agent 使用 base_sample、返回列表的调用事实；验证时需单独核对这项差别。

<strong id="card-contract-rewards" tabindex="-1">第二步的接收端：优先追踪 status 和 reward</strong>

本轮沿用 `evaluation=False`、`group_rm=False`、无额外结果改写 hook 的场景。输入已经是 Coding Agent 返回的 `list[Sample]`，前面的上下文继承与 hook 已执行。这里关注的是 **Sample.status**，共享运行对象 **GenerateState** 沿用此前理解。

**先区分两个字段：** status 描述样本的执行状态；reward 保存评估分数。正常完成的样本也可以得 `0.0` 分，不能把零分等同于中止。字段结构见 Sample 类卡。

下面是 sglang_rollout.py:361–371 的局部教学裁剪：已选定列表分支，省略 Trace 包装，保留实际判断、评分与回填顺序。

```python
samples = sample

# ① 先读状态：列表中只要有一个中止样本，就返回整个列表
if any(sample.status == Sample.Status.ABORTED for sample in samples):
    return samples

# ② 再读奖励：只筛出尚未提供分数的对象
samples_need_reward = [sample for sample in samples if sample.reward is None]
rewards = await batched_async_rm(args, samples_need_reward)  # 为 reward 为 None 的样本补分

# ③ 将分数写回这些对象，再交回完整列表
for sample, reward in zip(samples_need_reward, rewards, strict=False):
    sample.reward = reward
return samples
```

- **① 状态分支**：返回的是本次 generate 的整个结果列表，不是只略过那个 ABORTED 样本。此时不会进入下面的补分段。这一段只读取 status，没有把它改成 COMPLETED；判断也并非“只接受 COMPLETED”。
- **② 奖励分支**：缺失的判断是 `is None`。`0.0`、其他已有数值或奖励字典均不会因分值低而进入待评分列表。
- **③ 回填**：待评分列表中的项仍是原来的 Sample 对象；写入它们的 reward 后，完整 samples 列表看到的是更新后的同一批对象。status 不因写入奖励而改变。

**前后数据对照。** 以下构造一个混合奖励列表，展示同一父函数可以处理的情况；它不是本次 Coding Agent 的真实输出。假设评分器按顺序返回对应分数，`r2` 表示它为第三项给出的值。

| 样本 | 进入本段：status / reward | 是否送去补分 | 离开本段：status / reward |
| --- | --- | --- | --- |
| s0 | COMPLETED / 1.0 | 否 | COMPLETED / 1.0 |
| s1 | COMPLETED / 0.0 | 否 | COMPLETED / 0.0 |
| s2 | COMPLETED / None | 是 | COMPLETED / r2 |

**接回当前 Coding Agent 的字段来源。** 正常、非空、无截断路径中，_SampleBuilder.to_sample:336 创建结果时写入 COMPLETED；_generate:301 取得评估分数，经 finish_session 传递，由 get_trajectory:437–438 写入每份结果的 reward。因此这条正常路径返回时已经带分，父函数保留这些分数，不把这些样本再次送去补分。这里只回查字段写入点，未展开轨迹算法。

有两个边界仍按源码保留：`group_rm=True` 在本段之前返回，交外层组级评分；若列表中所有项已有 reward，`samples_need_reward` 为空，但源码仍会调用 `batched_async_rm(args, [])`，不能说这次函数调用完全不存在。后者的空列表行为由奖励实现决定，当前不展开。

</details>

<details>
<summary id="card-generate"><code>generate</code></summary>

`examples/coding_agent_rl/generate.py`

**使用场合**　`generate_and_rm` 通过配置路径选中这个函数，为一个输入 Sample 执行 Coding Agent 任务。

**具体内容**　接收配置、基础 Sample、采样参数和评估标志；调用内层 `_generate`，正常返回其样本列表。入口还包裹 Trace，并在配置输出目录时记录摘要；这些观测细节本步不展开。

**本场景的输入与输出**

本轮先对齐输入。以下是配置与对象的字段节选，未启动真实任务，未构造完整运行环境。

```python
# 调用方已有的数据（教学构造，仅观察参数交接）
sample = Sample(index=0, prompt="修复给定仓库中的问题")
sampling_params = {"temperature": 0.3}
evaluation = False
args.custom_generate_function_path = "examples.coding_agent_rl.generate.generate"
```

真实接收方签名：

```python
async def generate(args, base_sample: Sample, sampling_params: dict[str, Any], evaluation: bool = False):
```

| 调用方传入 | 接收方参数 | 本次交接 |
| --- | --- | --- |
| 第一个位置的 args | args | 配置对象 |
| 第二个位置的 sample | base_sample | 同一个基础 Sample 引用，改名没有复制对象 |
| 第三个位置的 sampling_params | sampling_params | 本次采样参数字典 |
| evaluation=evaluation | evaluation | 关键字参数，本例值为 False |

**本次调用先得到**：协程对象 `generate_call`。这是调用的中间结果，尚未得到生成后的 Sample。

**等待结束后的正常返回**：内层 `_generate` 交回的 `list[Sample]`。实际列表长度、token、reward 等取决于任务；本轮没有执行，不填造具体输出。第二步从下面的返回来源开始，再核对父函数如何使用结果。

用于定位正常返回的教学裁剪，省略 Trace 和 finally 中的可选摘要写入：

```python
# generate.py:230–231；位于真实函数内部
samples = await _generate(args, base_sample, sampling_params, evaluation)
return samples
```

<strong id="card-contract-return" tabindex="-1">第二步：先找到返回值的来源</strong>

本轮接续的问题是：**这个实现交回的 samples 从哪里来，为什么一个输入 Sample 能返回列表？** 选择 `evaluation=False`、轨迹非空、无异常/截断的正常训练路径。

下面是内层 `_generate` 的局部教学裁剪，保留返回数据相关的真实调用。前面的 Agent 执行、补丁提取，以及中间的 Trace、日志、附加 metadata、状态分支和 finally 清理均未在片段中展开；它们在源码中仍存在。

```python
# _generate:301，Agent 任务的评估结果
reward, applied_cleanly = await swe.run_evaluation(...)

# _generate:326，把这次会话的轨迹交成 Sample 列表
samples = await adapter.finish_session(
    session_id,
    base_sample=base_sample,
    reward=float(reward),
    extra_metadata=...,
)

# _generate:367，补完 metadata / 状态后返回
return samples
```

输入与输出先只追踪这三项：

| 已有数据 | 此处的用途 |
| --- | --- |
| session_id 对应的已记录轨迹 | 提供这次 Agent 执行产生的内容 |
| base_sample | 提供原任务的信息，供导出结果沿用 |
| reward | 提供刚才评估得到的分数 |

它们经 `finish_session` 整理后得到 `list[Sample]`。这是一个输入任务导出的训练样本列表，并非外层 worker 一次领取的整个 prompt group。具体条数由轨迹与分段决定，本轮没有运行，不给假定数量。

```text
_generate:326 取得 samples
  → _generate:367 返回
  → generate:230 接住，231 返回
  → generate_and_rm:349 接住，继续样本后处理
```

`finish_session` 内部的轨迹整理已有阅读基础，本轮先按输入输出作为黑箱，暂不重读消息树和分段算法。接下来先用 Sample 类卡的字段视图观察列表中的一份返回样本，再沿 父函数读取 status、reward 的位置追踪用途。完整字段不先逐项展开；核对当前返回约定后，再进入第三步的测试验证。

读完回到 generate_and_rm 的接收点，源码 349 后接 353 的样本后处理。内层失败返回、完整字段和评估差异尚未在本步展开。

**本轮补充：参数对齐只是调用入口。** 还需让调用产生可等待对象，并在等待后交回下游可处理的样本内容。实际 Coding Agent 使用 async def，正常返回样本列表；后续将从这两行的返回结果进入样本约定。完整边界说明见调用方卡片。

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
<summary id="card-test_custom_generate_function_path_supports_user_override"><code>test_custom_generate_function_path_supports_user_override</code></summary>

`tests/plugin_contracts/test_plugin_generate_contracts.py`

**使用场合**　检查一个通过函数路径接入的自定义 generate，能否被框架调用并交回具备基本字段的单个 Sample。本轮使用文件自带的默认测试实现。

**具体内容**　取得生成函数路径，检查此测试要求的参数名称，再经真实 generate_and_rm 执行，最后断言返回对象及几项字段。运行状态由 fixture 换成轻量替身，生成结果由小函数写死。

**本场景的输入与输出**

**场景前提**：没有设置 `SLIME_CONTRACT_CUSTOM_GENERATE_FUNCTION_PATH`，因此选择自带的 `REFERENCE_CUSTOM_GENERATE_PATH`；`group_rm=False`、`evaluation=False`，没有额外结果改写 hook。pytest 在执行测试体前，通过 `patch_generate_state` 将模块里的 GenerateState 替换为 FakeGenerateState。

**输入**：路径指向 `plugin_contracts.test_plugin_generate_contracts.custom_generate`；框架接收 `Sample(index=0, prompt="prompt")`、由 make_args 构造的最小配置及 `sampling_params={"temperature": 0.3}`。fixture 是测试准备入口，不是传给生成函数的业务参数。

**输出**：测试函数自身成功时隐式返回 None；要观察的是中间变量 result，它在当前默认路径中接住单个 Sample。以下是根据源码得到的预期，不是本轮真实运行输出。

| 字段 | 输入 Sample | 预期 result |
| --- | --- | --- |
| index / prompt | 0 / "prompt" | 0 / "prompt" |
| tokens | [] | [11, 12, 13] |
| response | "" | "generated" |
| response_length | 0 | 3 |
| reward | None | 0.25 |
| status | PENDING | COMPLETED |

返回值中的字段先看 Sample 类卡。本轮没有启动真实 Agent、模型或训练。

<strong id="card-contract-custom-generate" tabindex="-1">① 用一个最小生成函数准备可预期结果（74–80）</strong>

```python
async def custom_generate(args, sample: Sample, sampling_params: dict):
    sample.tokens = [11, 12, 13]
    sample.response = "generated"
    sample.response_length = len(sample.tokens)
    sample.reward = 0.25
    sample.status = Sample.Status.COMPLETED
    return sample
```

- 它接住三个位置参数，原地填充传入的 Sample，并返回同一个对象。args 和 sampling_params 在这个替身中没有实际用于生成。
- 数值和文本是写死的测试数据，目的是让调用结果可预期。这里没有 tokenizer 或模型调用，不能据此推断这三个 token 会解码为 "generated"，也不能把 `response_length = len(tokens)` 推广为所有真实训练样本的规则。
- 它没有声明 evaluation，框架实际调用它时只传三个位置参数。它已经提供 reward，因此在这条单 Sample 路径中不会触发缺失奖励的补分。

<strong id="card-contract-run-test" tabindex="-1">② 经由框架执行这个函数（148–162）</strong>

下面是本轮选读测试的真实函数体：

```python
def test_custom_generate_function_path_supports_user_override(patch_generate_state):
    custom_generate_path = get_contract_path(
        "CUSTOM_GENERATE_FUNCTION_PATH",
        REFERENCE_CUSTOM_GENERATE_PATH,
    )
    assert_custom_generate_signature_matches_expected(load_function(custom_generate_path))
    result = asyncio.run(
        generate_and_rm(
            make_args(custom_generate_function_path=custom_generate_path),
            Sample(index=0, prompt="prompt"),
            sampling_params={"temperature": 0.3},
            evaluation=False,
        )
    )
    assert_sample_contract(result)
```

按测试体的执行顺序看三处交接：

1. **路径与签名**：get_contract_path 读取对应环境变量，没有配置时使用默认路径；load_function 取出函数对象。随后的断言要求前三个形参名称正好是 args、sample、sampling_params。
2. **执行与接收**：asyncio.run 执行 generate_and_rm 返回的协程；框架选择配置里的生成函数、等待它完成，并接着处理结果。最终返回值进入 result。这样一条测试包含了框架调用生成实现的过程。
3. **检查结果**：assert_sample_contract 检查 result，而不是再次执行生成。断言不成立会让测试失败。

```text
测试函数
  ├─ 取得路径 → load_function → 检查签名
  ├─ asyncio.run(generate_and_rm(...))
  │    └─ 框架调用 custom_generate → 接回 Sample → 返回
  └─ assert_sample_contract(result)
```

回到框架内部时，复用 generate_and_rm 的调用约定。FakeGenerateState、make_args、install_stubs 先作为测试准备：提供轻量状态、最小参数和部分依赖替身；本轮不展开其完整实现。

<strong id="card-contract-assertions" tabindex="-1">③ 断言究竟覆盖什么（93–103）</strong>

返回值断言的真实代码：

```python
def assert_sample_contract(sample: Sample) -> None:
    assert isinstance(sample, Sample)
    assert isinstance(sample.tokens, list)
    assert isinstance(sample.response, str)
    assert isinstance(sample.response_length, int)
    assert sample.reward is not None
```

它检查“单个 Sample、token 列表、响应文本、整数长度、奖励存在”。它没有断言 status、具体 token/分数、token 元素类型或长度对齐，也没有验证实际模型生成和训练是否正确。上方数据表的具体值是由默认生成替身赋值推导出来的，不是这些断言逐项验证的结果。

**“合格”在这里应限定为通过当前辅助函数的基本检查。** 例如其他检查项均满足时，即便 tokens 是空列表、response_length 是 100，这个辅助函数也没有长度关系断言去拒绝它。因此满足这五项不能保证数据内容合理或可以直接用于训练。通过整个测试还需要签名断言通过，并且中间的 generate_and_rm 调用正常结束。

签名断言比较的是前三个形参的名称和顺序，未单独检查参数总数、参数种类或是否以 async def 声明；中间的真实调用会进一步暴露调用或等待错误。实际框架按位置传这三个参数。Coding Agent 使用 base_sample 且返回列表，不能直接用这个测试的名称和单对象断言去定义所有合法接入形式。需要时应让测试场景和断言匹配实际实现。

本轮先读这一个正常路径测试。同文件中默认生成、每样本路径优先、group_rm 列表返回的测试只作后续定位；一个错误／失败情形的实际验证仍未完成。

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

**Step 015：接口错误与主动中止先分开**

本包装器在正常生成时也会执行，并不以已经发生 abort 为进入条件。

| 情况 | 本包装器的行为 | 本轮边界 |
| --- | --- | --- |
| generate_call 正常完成 | 取得结果，finally 减回计数，再返回 | 回看已有正常模型 |
| 将普通 def 返回的非可等待对象误传进来 | await 处产生 TypeError，finally 减回计数，错误向外传播 | 此前建议的接口错误反例；尚未运行 |
| 外部主动要求停止生成 | 本函数只提供活跃计数；中止动作由其他入口发起 | 真正 abort 流程目前只定位，不在本轮展开 |

这里没有捕获普通错误、没有设置 state.aborted，也没有把错误结果自动转换为 Sample.Status.ABORTED。错误继续向外传播时，父函数自身的 finally 仍负责归还 semaphore。因而“经过名字含 abort 的包装器”和“正在处理一次主动中止”不能等同。

**名字中的 abort 对应哪里**

从父函数的分派条件和计数使用处看，可以把名字读成 `run [server-abort] generate`：为采用服务端中止方式的生成提供执行包装。这里的 server-abort 标明它所属的中止策略，不表示进入本函数时已经发生中止。这是依据当前源码使用关系的解释，不是对作者命名历史的考证。

`active_server_generations` 只保存这类活跃生成的数量，不保存具体任务或样本的身份。进入加一，退出减一；减一发生在 finally 中，所以正常取得结果、抛异常或被取消时都会执行。

真正的 `abort:454–463` 查看这个计数：非零时进入服务端中止流程，取得 worker 地址并调用 abort_servers_until_idle。本轮只定位计数的使用方，不展开远端中止实现。

```python
# abort() 内的局部骨架；省略 worker 地址获取
if state.active_server_generations:
    await abort_servers_until_idle(urls)
```

**可能的后续分支：外部主动调用 `abort(...)` 时，才会进行下面的判断。**

| 当时的计数 | abort 中的处理 |
| --- | --- |
| 非零：还有这类活跃生成 | 获取 worker 地址，调用 `abort_servers_until_idle(urls)`，进入服务端中止流程 |
| 为零：没有这类活跃生成 | 跳过这一段服务端中止逻辑；abort 的其他处理仍按自身流程执行 |

这不是每次生成结束后的必经“第二步”，计数非零本身也不会自动触发中止。没有外部中止请求时，当前包装器继续等待生成，退出时减回计数。这里只记录可能的交接，服务端具体怎样停止仍作为黑箱。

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

{{< reading-card-navigation >}}
