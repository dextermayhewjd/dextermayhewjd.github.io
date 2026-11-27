---
title: "016 · Sample 怎样成为训练数据"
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

**跟着同一份生成结果，说明 Sample 的字段怎样进入 `train_data`，以及奖励和 mask 为什么还需要处理。** 前一步讨论“生成函数应该交回什么”，这一步接着看这些数据的使用方。

首轮直接选择默认转换、非空且已经展开的 `list[Sample]`。第一个构造例子关闭奖励归一化，只观察字段对应；之后按阅读编号回查奖励分支。只需沿用 [Sample 的已有字段记录](#card-sample)，无需先重读完整类或重新学习 await。

停止位置：能解释 `tokens`、`response_length`、奖励、`loss_mask` 和生成时 log-prob 的交接；本步观察 `split_by_dp`，接清完整字典到各 DP rank 数据引用的变化。本轮补充 `build_dp_schedule` 的固定小例子，说明四项返回值如何产生与使用。动态装箱与负载均衡、训练 loss、优化器、并行通信、straw 存储或 Trace 内部仍不展开。

### 2. 找到指挥官函数

本步直接阅读 `slime/data/batch_builder.py` 中的 BatchBuilder.convert:256，关注 Sample 怎样变成训练数据。`RolloutManager` 位于 `slime/ray/rollout.py`，是它的调用方；此前的 Manager 回查保留为背景，本轮从 convert 继续。

转换后的交接入口为同一文件的 [BatchBuilder.split_by_dp:445](#card-batchbuilder-split_by_dp)。两者由调用方先后调用；本轮只沿 object-store 路径简读 DP 数据分配与返回，不回头展开 Manager。

输入来路：`_get_rollout_data` 取得配置的 rollout 函数返回的数据，在 567–568 行将嵌套列表展开，再返回给 `_generate`。因此本轮看到的是一组 Sample；不把 `convert` 的联合类型注解误读成默认实现会自动展开任意嵌套输入。

### 3. 核心骨架与阅读导航

#### 3.1 整体位置：前面各 Step 在哪里接到本步

**此前围绕“产生并收集 Sample”展开，Step 016 接着看“把收集到的 Sample 整理成训练数据”。** 图旁的 Step 标注用于回看对应记录，执行关系仍按调用、后台运行和结果交接表示。

为接上此前的 worker 阅读，图中展开配置为 `generate_rollout_fully_async` 且选择本地 worker 的路径。其他 rollout 配置也会把结果交回 Manager，但不一定经过这里的本地 worker。

```text
RolloutManager.generate → RolloutManager._generate     # 外层 317 → 调用 328 → 定义 335
  ├─ _get_rollout_data
  │    ├─ call_rollout_fn → generate_rollout_fully_async
  │    │    │
  │    │    ├─ 后台生成：AsyncRolloutWorker._loop       # Step 012：持续调度
  │    │    │    ├─ Task → generate_and_rm_group        # Step 011：组织一组任务
  │    │    │    │    └─ generate_and_rm                # Step 010：单任务控制与补分
  │    │    │    │         └─ 选择并等待自定义 generate  # Step 015：接入约定
  │    │    │    │              └─ Coding Agent 实现    # 主题 01 · Step 000–009
  │    │    │    └─ 登记 _make_done_cb 返回的 _cb
  │    │    │         └─ 任务完成后入 output_queue      # Step 013：完成结果入队
  │    │    │
  │    │    └─ 上层收集：_generate_rollout_async        # Step 013：领取、过滤、收集
  │    │         ├─ get_completed_groups ← output_queue
  │    │         └─ call_dynamic_filter → collected → 返回本批结果
  │    │
  │    └─ 展开嵌套结果 → list[Sample]                  # rollout.py:567–570，本步衔接
  ├─ batch_builder.begin → 准备／复用转换计划           # 当前 raw_ref=None，返回 None
  ├─ batch_builder.convert(data)                       # Step 016：字段整理，调用处 385
  │    └─ train_data 字典
  └─ batch_builder.split_by_dp(data)                    # Step 016【本轮简读】调用处 390
       └─ 每个 DP rank 的数据与调度引用
```

后台生成与上层收集通过同一个 `output_queue` 交接，可以交错运行。Step 015 回看的是 Step 010 中调用自定义生成函数的同一位置；它补充实现者的接口视角，没有增加一道运行阶段。

| 图中的位置 | 回看哪一步 | 接给后面的内容 |
| --- | --- | --- |
| 具体 Coding Agent 实现 | 主题 01 · Step 000–009 | 一份任务怎样运行 Agent、评测并导出 Sample；需要实现细节时回查 |
| 单任务生成控制与奖励判断 | [Step 010](/projects/source-reading/slime/step-010/) | 生成及后处理后的 Sample 或 Sample 列表，返回组级函数 |
| 一组任务的组织与结果汇总 | [Step 011](/projects/source-reading/slime/step-011/) | 组级结果；group_rm 决定是否在这一层评分 |
| 持续发起并管理组任务 | [Step 012](/projects/source-reading/slime/step-012/) | 运行中的组级 Task，以及后续完成回调的注册 |
| 完成回调 → 队列 → 领取、过滤和收集 | [Step 013](/projects/source-reading/slime/step-013/) | 通过筛选并收集到本批的结果，沿 rollout 返回给 Manager |
| 自定义 generate 的接入位置 | [Step 015](/projects/source-reading/slime/step-015/) | 接收什么参数、交回什么结果、如何由框架接住；与 Step 010 的调用位置相连 |
| Sample → train_data | Step 016 · 本步阅读入口 | 对齐的字段列表、奖励、mask 等数据，接给后续 DP 分配 |

Step 014 的 Trace 属于执行过程中的追踪能力，继续暂缓；本图不把它列为 Sample 交付链上的独立阶段。`begin` 只回看 raw_ref=None 的短分支。split_by_dp 简读字段选择与返回，调度函数用固定配置补清索引；复杂分配算法、持久化计划和传输实现继续作为边界。

#### 3.2 本步局部骨架

#### 数据转换：BatchBuilder.convert

教学裁剪，按真实执行顺序保留默认路径的主要动作；省略编号补齐细节、检查、mask 聚合细节和可选扩展字段。下面的省略号只表示代码已折叠，不是新增接口。

```python
def convert(self, samples):
    if self.custom_convert_samples_to_train_data_func is not None:
        return self.custom_convert_samples_to_train_data_func(...)  # 260–261：替换整个转换

    raw_rewards, rewards = self._post_process_rewards(samples)     # 263：奖励后处理
    rollout_ids = ...                                             # 268–276：整理 rollout 归属编号

    train_data = {                                                # 278–288：按字段汇总
        "tokens": [sample.tokens for sample in samples],
        "response_lengths": [sample.response_length for sample in samples],
        "rewards": rewards,
        "raw_reward": raw_rewards,
        "truncated": [1 if sample.status == Sample.Status.TRUNCATED else 0 for sample in samples],
        "sample_indices": [sample.index for sample in samples],
        "rollout_ids": rollout_ids,
    }

    loss_masks = []
    for sample in samples:                                        # 292–304：整理响应段的 mask
        if sample.loss_mask is None:
            sample.loss_mask = [1] * sample.response_length
        if sample.remove_sample:
            sample.loss_mask = [0] * sample.response_length
        loss_masks.append(sample.loss_mask)
    train_data["loss_masks"] = loss_masks
    train_data["rollout_mask_sums"] = ...                          # 316–321：按 rollout 汇总 mask

    if samples[0].rollout_log_probs is not None:                    # 335–337：保留生成时 log-prob
        train_data["rollout_log_probs"] = [sample.rollout_log_probs for sample in samples]

    ...                                                          # 可选 metadata、R3/SC、多模态等字段
    return train_data                                            # 443
```

骨架属于 **BatchBuilder.convert**；开头的 `custom_convert_samples_to_train_data_func` 是可选的替换函数。配置了它，就调用并直接返回；没有配置才继续执行下面的默认转换。本轮沿默认分支，使用已有的 [convert 父函数卡](#card-batchbuilder-convert)，不为尚未选定实现的替换入口另建卡。

这里的奖励后处理消费已经产生的评分，不能直接等同于再调用一次 reward model。沿默认分支阅读时，可先看 [263 行的短路径输入输出](#card-batchbuilder-convert)，接上后面的字段组装；完整归一化等规则仍在第三个阅读入口按需展开。

#### 转换后的交接：BatchBuilder.split_by_dp

本轮沿 object-store 路径。下面是教学裁剪：省略 straw / nixl 分支、完整 fields 与 schedule 字段、调度实参；真实字段与例子见 [split_by_dp 方法卡](#card-batchbuilder-split_by_dp)。

```python
def split_by_dp(self, data):
    total_lengths = data.get("total_lengths")
    if total_lengths is None:
        total_lengths = [len(tokens) for tokens in data["tokens"]]
    data["total_lengths"] = total_lengths
    partitions, micro_batch_indices, num_microbatches, global_batch_sizes = build_dp_schedule(...)  # 457：四项安排
    fields = ...                                  # 464–485：按样本分片的字段清单
    result = []
    for rank, partition in enumerate(partitions):  # 498：逐个准备 rank 的数据
        schedule = ...                            # 499–504：该 rank 的处理安排
        value = {key: [data[key][index] for index in partition] for key in fields if key in data}
        value.update({key: data[key] for key in ("raw_reward", "total_lengths") if key in data})
        value.update(schedule)
        tensorize_rollout_data_for_training(value) # 523：整理训练字段的张量类型
        result.append(Box(ray.put(value)))        # 527：保存数据，返回引用
    return result                                 # 530：每个 rank 一项
```

骨架按实际执行顺序排列。阅读时，先看 [520 行对应的实际数据前后](#card-batchbuilder-split_by_dp)，明确各 rank 得到哪些 tokens 和 reward；457 行的子调用单独保存在 [build_dp_schedule 函数卡](#card-build_dp_schedule)，包含配置准备、输入输出与调度主干。调度函数返回后接回 498–523 行选择字段、附上安排，最后确认包装引用的交付；动态装箱、负载均衡和传输实现继续保留黑箱。

#### 3.3 固定阅读顺序

**阅读顺序先看结构变化，再补必要机制；实际执行顺序仍以上面的骨架为准。** 编号保留，不因当前停在哪里而删除此前入口。

| 阅读位置与入口 | 看清什么 | 回到哪里 |
| --- | --- | --- |
| ① [把 Sample 组装成字段字典](#card-convert-fields) | 同一批样本的 token、奖励、编号怎样保持一一对应。 | 回到 convert 第 292 行。 |
| ② [整理响应段的 loss_mask](#card-convert-masks) | 按响应长度补齐、检查或清零，再按 rollout 汇总。 | 回到 train_data 中的 loss_masks 与 rollout_mask_sums。 |
| ③ [处理已有奖励](#card-batchbuilder-_post_process_rewards) | 对照第 263 行调用前后的原始奖励与训练用奖励。 | 回到字段字典的 raw_reward、rewards。 |
| ④ [携带生成信息并返回](#card-convert-return) | 看 rollout_log_probs 的来源和 train_data 的返回位置。 | 回到 [RolloutManager._generate](#card-rolloutmanager-_generate) 第 385–390 行。 |
| ⑤ [给各 DP rank 交付数据](#card-batchbuilder-split_by_dp) | [调度函数](#card-build_dp_schedule)给出索引，父函数按索引取字段、附上微批安排。 | 查看[每个 rank 收到的包装引用](#card-split-refs)。 |

连续语句按各自父函数的阶段组织。奖励后处理、split_by_dp 和本轮询问的 build_dp_schedule 已按独立问题建立方法卡；其余辅助调用先保留接口，不继续拆卡。调度子卡属于第五个阅读入口，不另开 Step。源码入口不代表已经全部读过。

{{< step-reading-panes tables="1" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-batchbuilder-convert"><code>BatchBuilder.convert</code></summary>

`slime/data/batch_builder.py`

**使用场合**　`RolloutManager._generate` 已拿到生成、评分和收集后的结果，准备交给训练。默认路径的嵌套结果已由 `_get_rollout_data` 展开，本函数接收非空的 Sample 列表。

**具体内容**　默认转换先处理已有奖励、整理 rollout 编号，再按字段汇总 Sample；补齐或处理 loss_mask，按配置携带生成时 log-prob 等数据，返回 `train_data`。配置自定义转换时，直接委派给替换函数。默认路径会修改缺少 mask 或标记移除的 Sample 的 loss_mask。

**本场景的输入与输出**

**构造一个小输入，隔离执行固定源码的原方法。** 本例没有配置转换或奖励后处理 hook，设置 `rewards_normalization=False`，已有标量奖励直接用于本例的两份奖励输出；SC、top-p 扩展与 routing replay 关闭。token ID 是示意数字，没有调用模型或 tokenizer。

输入：

```python
sample = Sample(
    index=7,
    rollout_id=7,
    tokens=[101, 102, 201, 202],
    response_length=2,
    reward=0.75,
    status=Sample.Status.COMPLETED,
)
samples = [sample]
# 其余字段使用 Sample 默认值，例如 loss_mask=None、metadata={}。
```

`convert(samples)` 返回值节选：

```python
{
    "tokens": [[101, 102, 201, 202]],
    "response_lengths": [2],
    "rewards": [0.75],
    "raw_reward": [0.75],
    "loss_masks": [[1, 1]],
}
```

这是同一次局部运行的输出；完整字典还带有 truncated、sample_indices、rollout_ids、rollout_mask_sums 和 source_names，见下方证据。返回字典之外，原对象的 `sample.loss_mask` 从 None 变为 `[1, 1]`，`sample.reward` 仍为 0.75。

<strong id="card-convert-custom" tabindex="-1">入口分支：convert 与自定义转换函数</strong>

`convert` 是当前真实方法名；`custom_convert_samples_to_train_data_func` 是构建器持有的可选函数对象。后者在构造时由配置路径加载（42–46 行），不是 convert 的另一个名称。

这里的配置属于当前 BatchBuilder：它根据 `args.custom_convert_samples_to_train_data_path` 加载转换函数，将整批 `samples` 传入。输入中的每份 Sample 不因此自带一个转换函数；此前生成阶段可读取 `sample.generate_function_path` 的规则，不能直接套到这个转换入口。

```python
if self.custom_convert_samples_to_train_data_func is not None:
    return self.custom_convert_samples_to_train_data_func(self.args, samples)
```

| 是否配置自定义转换 | 走哪条路 |
| --- | --- |
| 已配置 | 把 args 和 samples 交给自定义函数，立即返回它的结果 |
| 未配置，本轮例子 | 继续执行 convert 中的奖励后处理、字段组装、mask 等默认逻辑 |

本卡记录 convert 的完整入口与默认转换主线。自定义函数先作为替换分支保留；以后选定具体实现并需要阅读其行为时，再为那个真实函数单独建卡。

默认路径中的 `_post_process_rewards` 只返回原始奖励与处理后的奖励；算法及归一化配置在这里影响奖励数值。后面的 `convert` 才把这些奖励与 tokens、response_length、mask 等组装为 train_data。两层职责需要分开看。

**本函数内的阶段位置**

**默认转换的第一个动作：把已有 reward 接成两项返回值**

未配置自定义转换时，执行 263 行：

```python
raw_rewards, rewards = self._post_process_rewards(samples)
```

沿用本页同一个 Sample：`sample.reward=0.75`，没有自定义奖励后处理，`reward_key=None`、`rewards_normalization=False`。此时 `_post_process_rewards` 执行的核心是下面两行（211、254 行；裁剪掉本例不进入的分支）：

```python
raw_rewards = [sample.get_reward_value(self.args) for sample in samples]
return raw_rewards, raw_rewards
```

`get_reward_value` 在本例直接取 sample.reward；若 reward 是字典且配置了 reward_key，则按该 key 选出分数。返回后，convert 接住：

```text
samples[0].reward = 0.75
          ↓ 提取已有分数
raw_rewards = [0.75]     → train_data["raw_reward"]
rewards     = [0.75]     → train_data["rewards"]
```

两项返回值的职责不同：raw_rewards 保存提取出来的原始分数，rewards 保存经过所选后处理的训练用分数。本分支不做归一化，因此两个返回位置指向同一个列表；没有再次调用 reward model，也没有改写 sample.reward。各算法的处理条件、组内统计与输出对照已单独放在 _post_process_rewards 方法卡，读完回到本段的两项返回值，再继续 train_data 组装。

随后 265–266 行检查两份奖励的长度与 samples 数量一致。268–276 行准备 rollout_ids；本例已有 sample.rollout_id=7，得到 `[7]`，先不展开缺失编号的补齐循环。现在输入样本、两项奖励和编号已经准备好，继续看下面的 train_data 组装。

<strong id="card-convert-fields" tabindex="-1">第一观察点：从对象里的字段，到字典里的字段列表</strong>

入口已有 `samples=[sample]`；本例前面的奖励处理返回 `raw_rewards=[0.75]`、`rewards=[0.75]`，编号整理得到 `rollout_ids=[7]`。下面是 278–288 行 的源码节选，仅省略两行说明性注释：

```python
train_data = {
    "tokens": [sample.tokens for sample in samples],
    "response_lengths": [sample.response_length for sample in samples],
    "rewards": rewards,
    "raw_reward": raw_rewards,
    "truncated": [1 if sample.status == Sample.Status.TRUNCATED else 0 for sample in samples],
    "sample_indices": [sample.index for sample in samples],
    "rollout_ids": rollout_ids,
}
```

先只对齐同一个位置：

```text
输入：samples[0]                        输出：train_data
  .tokens = [101,102,201,202]       →    ["tokens"][0] = [101,102,201,202]
  .response_length = 2             →    ["response_lengths"][0] = 2
  .reward = 0.75                   →    ["rewards"][0] = 0.75  （本例未归一化）
```

- 每个字段列表按 `samples` 的顺序组织；相同下标对应同一份输入样本。若有多份 Sample，同一字段就会有多项。
- `tokens` 本来就是一个列表，所以汇总后多了一层外层列表；`response_length` 本来是一个整数，所以汇总后是整数列表。本例的完整 token 序列长度为 4，响应段长度为 2，不把二者当成同一个量。
- 本段汇总没有深拷贝 token 内容；局部执行中 `train_data["tokens"][0] is sample.tokens` 为 True。这里也没有重新分词或重新生成回复。

**从奖励子卡返回：两份 Sample 怎样拼成字段字典**

这次回到同一 Step 中的父函数 convert。沿用奖励子卡的同组两次 rollout，补上 token、长度和状态，观察 263 行接住奖励后，278–288 行如何使用它们。以下是**另一个构造例子的静态推导**，与前面 reward=0.75、关闭归一化的实际运行例子分开。

本例没有自定义转换或奖励后处理；reward_key=None，算法为 grpo，开启 rewards_normalization，关闭 grpo_std_normalization。输入如下，token ID 仍为示意数字：

```python
samples = [
    Sample(
        group_index=0, index=100, rollout_id=10,
        tokens=[101, 201, 202], response_length=2,
        reward=1.0, status=Sample.Status.COMPLETED,
    ),
    Sample(
        group_index=0, index=101, rollout_id=20,
        tokens=[101, 301, 302, 303], response_length=3,
        reward=3.0, status=Sample.Status.COMPLETED,
    ),
]
```

1. **263–266：接住两项奖励并检查数量。** 按子卡已解释的去均值分支，raw_rewards=[1.0, 3.0]，rewards=[-1.0, 1.0]；两个列表都必须与 samples 等长。
2. **268–276：准备每份 Sample 的 rollout 编号。** 优先取 rollout_id，缺失时取 index；两者都缺失时，才为输出列表补不冲突的临时编号。本例直接得到 rollout_ids=[10, 20]，不会把它们改成 sample 的 index，也不在这里重新分组评分。
3. **278–288：执行上面的字段拼装代码。** tokens、response_length、index 从各 Sample 按顺序收集；两项奖励使用刚才接住的列表；状态转换为是否截断的 0/1 标记。

此时的中间字典是：

```python
train_data = {
    "tokens": [[101, 201, 202], [101, 301, 302, 303]],
    "response_lengths": [2, 3],
    "rewards": [-1.0, 1.0],
    "raw_reward": [1.0, 3.0],
    "truncated": [0, 0],
    "sample_indices": [100, 101],
    "rollout_ids": [10, 20],
}
```

**对应关系由同一个下标维持**：每个列表的第 0 项都属于 samples[0]，第 1 项都属于 samples[1]。例如 `["tokens"][1]`、`["rewards"][1]` 和 `["rollout_ids"][1]` 对应第二份 Sample；不要按 reward 大小排序这些列表。truncated 仅在原状态为 Sample.Status.TRUNCATED 时取 1，本例两个状态均为 COMPLETED，因此都是 0。

这段代码完成“按 Sample 存放 → 按字段收集”的结构变化。它没有把 token 拉平成一条序列、补齐到相同长度或转换成 Tensor；上面的两个 token 列表仍可具有不同长度。group_index 已供奖励后处理使用，这个基础字典直接携带的是 sample_indices 与 rollout_ids。

这还不是 convert 的最终返回值：下一段从源码 292 行继续补充 loss_masks，并在 321 行放入 rollout_mask_sums。下面只展开每份 Sample 的 mask，后续条件字段先保留用途；不为这些连续语句另建函数卡。

<strong id="card-convert-masks" tabindex="-1">响应段的 loss_mask：补齐、检查、屏蔽、收集</strong>

入口已有 samples 与基础 train_data。**mask 的每个位置对应一个响应 token，长度必须等于 response_length。** 它不按完整 tokens 的长度或 response 字符串的字符数来构造。0/1 掩码中，1 表示该位置参与 loss，0 表示屏蔽该位置。

下面节选 292–304 行，仅压缩断行、移除断言的错误消息和原注释，保留实际处理顺序：

```python
loss_masks = []
for sample in samples:
    if sample.loss_mask is None:
        sample.loss_mask = [1] * sample.response_length

    assert len(sample.loss_mask) == sample.response_length

    if sample.remove_sample:
        sample.loss_mask = [0] * sample.response_length

    loss_masks.append(sample.loss_mask)
train_data["loss_masks"] = loss_masks
```

- **没有 mask 才补全 1**；已有合法 mask 时保留，例如 `[1, 0, 1]`。
- **长度必须与响应 token 数相同**。检查在 remove_sample 处理之前，长度不符会触发断言。
- **remove_sample 为 True 时改成全 0**。这里仍保留 Sample、tokens 和 reward，只屏蔽它的响应 loss；不会从 samples 列表删除对象。
- **收集回字典**。原 Sample 的 loss_mask 可能被修改，最后每份 mask 按原样本顺序进入 train_data["loss_masks"]。

承接前面的两份 Sample：response_length 分别是 2 和 3，原 loss_mask 都是 None、remove_sample 都是 False，静态推导得到：

```python
samples[0].loss_mask == [1, 1]
samples[1].loss_mask == [1, 1, 1]
train_data["loss_masks"] == [[1, 1], [1, 1, 1]]
```

若单独把第二份样本设为 remove_sample=True，它的 mask 就变为 `[0, 0, 0]`，token 内容不变。这是对前面构造例子的分支推导，不是新增运行结果。

**后面的条件分支先按用途看**

| 后续位置 | 本轮保留的认识 |
| --- | --- |
| 316–321：rollout_mask_sums | 按 rollout_id 汇总所属 Sample 的 mask 总和，再把各自 rollout 的总和带给每份 Sample；具体 loss 归约先留白 |
| 335–337：rollout_log_probs | 把已有的生成时 logprob 随训练数据带走，具体策略修正留给训练侧 |
| 其余条件字段，直到 443 返回 | 元数据可能覆盖原始奖励或补充信息；算法、路由、多模态等配置决定需要附带的字段。先知道职责与触发条件，不逐个展开内部机制 |

<strong id="card-convert-return" tabindex="-1">收尾：带走已有生成信息，把字典交回调用方</strong>

在 335–337 行，生成时记录的 logprob 被携带到训练数据里，本段不重新计算概率：

```python
if samples[0].rollout_log_probs is not None:
    train_data["rollout_log_probs"] = [sample.rollout_log_probs for sample in samples]
```

其他条件字段按上面的用途表保留，443 行返回 train_data。随后由调用方继续交接；下面摘取 RolloutManager._generate 的正常路径，省略 straw 发布与恢复记录分支：

```python
data = self.batch_builder.convert(data)       # 385：接回字段字典
return self.batch_builder.split_by_dp(data)   # 390：分配到训练 DP rank
```

</details>

<details>
<summary id="card-batchbuilder-split_by_dp"><code>BatchBuilder.split_by_dp</code></summary>

`slime/data/batch_builder.py`

**使用场合**　convert 返回的是全体样本的一份训练字段字典，而数据并行训练需要明确每个副本使用哪些样本、分成哪些小批次计算。split_by_dp 负责准备各个 DP rank 能使用的数据与安排。DP 是 Data Parallel（数据并行）；rank 是数据并行编号，不直接等同于一台机器或一张 GPU。训练并行配置已设置到 BatchBuilder。

**具体内容**　① 调用 build_dp_schedule 制定每个 rank 的样本分工和小批次安排；② 按计划选择 tokens、reward、mask 等配套字段；③ 附上安排、准备张量或存储视图，返回包装好的数据引用。长度和批次配置用于第一项决策；本函数组织这三项交接，具体分组与分配策略由调度函数实现。

**本场景的输入与输出**

**收尾位置：把刚才的 A–H 分配计划变成可交付的数据**

```text
已有训练字段 data + 刚算好的索引计划
  → ① 按 partition 取配套字段         520–521
  → ② 附上本 rank 的安排，准备张量     499–504、522–523
  → ③ 发布并返回两份数据引用           527–530
```

这次例子的输入仍是 A–H、每份完整长度 4、每个微批 2 份样本；为展示实际字段选择，给每份样本补充下面这些构造值。每行 tokens 的前两项表示输入，后两项表示响应，因此 loss_mask 的长度为 2。这里只展示当前要观察的字段。

```python
data["tokens"] = [
    [101, 201, 301, 401],  # A
    [101, 202, 302, 402],  # B
    [101, 203, 303, 403],  # C
    [101, 204, 304, 404],  # D
    [101, 205, 305, 405],  # E
    [101, 206, 306, 406],  # F
    [101, 207, 307, 407],  # G
    [101, 208, 308, 408],  # H
]
data["rewards"] = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]
data["response_lengths"] = [2] * 8
data["loss_masks"] = [[1, 1] for _ in range(8)]
```

已有的计划不变：

```python
partitions = [[0, 1, 4, 5], [2, 3, 6, 7]]
micro_batch_indices = [[[0, 1], [2, 3]], [[0, 1], [2, 3]]]
num_microbatches = [2]
global_batch_sizes = [8]
```

<strong id="card-split-fields" tabindex="-1">① 同一组位置取出 tokens、reward、mask</strong>

在 `for rank, partition in enumerate(partitions)` 的每一轮，源码 520–521 执行：

```python
value = {key: [data[key][index] for index in partition] for key in fields if key in data}
value.update({key: data[key] for key in ("raw_reward", "total_lengths") if key in data})
```

fields 是此前准备的按样本选择的字段清单。每个字段使用同一个 partition，所以一份样本的 tokens、reward、mask 一起交给同一 rank。放大 rank 0 的结果，下面是张量化前的字段节选：

```python
value["tokens"] = [
    [101, 201, 301, 401],  # A
    [101, 202, 302, 402],  # B
    [101, 205, 305, 405],  # E
    [101, 206, 306, 406],  # F
]
value["rewards"] = [1.0, 2.0, 5.0, 6.0]
value["loss_masks"] = [[1, 1], [1, 1], [1, 1], [1, 1]]
```

| 这一轮 | 使用的 partition | 取出的样本 | 取出的 rewards |
| --- | --- | --- | --- |
| rank 0 | [0,1,4,5] | A、B、E、F | [1.0,2.0,5.0,6.0] |
| rank 1 | [2,3,6,7] | C、D、G、H | [3.0,4.0,7.0,8.0] |

raw_reward 和 total_lengths 有单独用途：它们保留全局数组，供全局统计及负载指标使用。其余列入 fields 的字段按 partition 选取；原 data 中的样本并未被删除。

<strong id="card-split-tensors" tabindex="-1">② 附上本 rank 的微批安排，再整理字段类型</strong>

**所在函数：BatchBuilder.split_by_dp。** ①②③都是它内部的处理阶段；本段的附加与类型整理对应 522–523 行入口。这里添加函数引用，是为了标明当前仍在父函数中。

循环开始时已经为本 rank 建好 schedule（499–504）；取完字段后将它附到 value 并整理张量（522–523）：

```python
schedule = {
    "partition": partition,
    "global_batch_sizes": global_batch_sizes,
    "num_microbatches": num_microbatches,
    "micro_batch_indices": micro_batch_indices[rank],
}
# 中间的字段选择见①。
value.update(schedule)
tensorize_rollout_data_for_training(value)
```

以 rank 0 为例，value 中现在既有 A、B、E、F 的字段，也有下面的安排：

```python
{
    "partition": [0, 1, 4, 5],
    "micro_batch_indices": [[0, 1], [2, 3]],
    "num_microbatches": [2],
    "global_batch_sizes": [8],
}
```

这里的 `[[0,1],[2,3]]` 正好作用于局部样本顺序 `[A,B,E,F]`：先算 A、B，再算 E、F。后两项计数仍按训练步排列，所以两份 rank 数据都携带 [2] 与 [8]。

tensorize_rollout_data_for_training 原地整理字段类型。例如每条 tokens 变成 CPU 上的整数 Tensor，loss_masks 也转换为整数 Tensor；rewards 在这个函数中仍是数值列表。**样本顺序和刚才的微批索引保持对应**，这里开始具备训练端接收所需的数据形式。

<strong id="card-split-refs" tabindex="-1">③ 返回两个 DP 副本各自的数据引用</strong>

**所在函数：BatchBuilder.split_by_dp。** 最外层的 result 是一个 list，里面的每一项是一个 Box；Box 里面保存 ObjectRef，ObjectRef 指向已经准备好的 value。

默认路径在每轮末尾发布该 rank 的 value；循环结束后返回列表：

```python
result.append(Box(ray.put(value)))
# 全部 rank 处理结束后：
return result
```

为了看清执行顺序，把上面一行等价展开成三个动作；下面变量名是讲解时引入的，源码保持上面的单行写法：

```python
data_ref = ray.put(value)     # 先存放数据，得到 ObjectRef
boxed_ref = Box(data_ref)     # 再用 Box 保存这个引用
result.append(boxed_ref)      # 最后向 list 追加这一项
```

Ray 在这里提供数据存储与跨进程传递能力。[ray.put 的官方说明](https://docs.ray.io/en/latest/ray-core/api/doc/ray.put.html)明确：它接收一个对象，将其放入对象存储，返回该对象的引用。**引用用于后续取到数据，实际 value 保存在对象存储中。**

Box 的本地实现只是把传入对象保存在 `_inner`，并提供 `inner` 属性读取它。因此这里先调用 Ray，再构造 Box；Box 的构造函数没有调用 Ray。

```text
result：list
├─ 第 0 项：Box
│   └─ inner：ObjectRef → DP rank 0 的 value
│                         样本 A、B、E、F + 配套字段 + 微批安排
└─ 第 1 项：Box
    └─ inner：ObjectRef → DP rank 1 的 value
                          样本 C、D、G、H + 配套字段 + 微批安排
```

**把“这个节点的数据”理解为“这个 DP rank 分到的数据”更准确。** DP rank 与物理节点、GPU 的对应关系由训练部署决定。当前每项引用关联该 rank 分到的样本及其训练字段和安排；一个 list 收集两个 rank 的两项包装引用。这里展示的是源码关系，未实际调用 Ray 获取引用编号。

到这里，当前数据准备链已接起来：

```text
Sample 列表
  → convert：整理成全体训练字段
  → build_dp_schedule：计算样本与微批的索引计划
  → split_by_dp：按计划准备各 rank 数据并交回引用
```

<strong id="card-split-lengths" tabindex="-1">① 准备分配表：完整长度 → 调度函数（453–463）</strong>

```python
total_lengths = data.get("total_lengths")
if total_lengths is None:
    total_lengths = [len(tokens) for tokens in data["tokens"]]
data["total_lengths"] = total_lengths
partitions, micro_batch_indices, num_microbatches, global_batch_sizes = build_dp_schedule(
    self.args,
    self.train_parallel_config,
    total_lengths,
    global_batch_size=self.args.global_batch_size,
    rollout_indices=data["rollout_ids"],
)
```

- 本例完整 token 长度是 `[3, 4]`，它包括每份样本的输入与响应部分，和 response_lengths 的 `[2, 3]` 不同。这里保存长度列表，没有求和成 7；data 会新增 total_lengths 字段。
- build_dp_schedule 根据长度、并行与批次配置、rollout 归属，给出样本和小批次的安排。初读时保留为黑箱；已有两份样本的具体调度例子。
- partitions 决定每个 rank 取哪些**输入位置**；micro_batch_indices 决定 rank 内怎样组成 micro-batch；另外两项保存各训练步的小批次数和全局批次大小。

初读时为了看清下一段如何取字段，假设调度函数给出下面这个合法安排。本轮已在两个 rank、global_batch_size=2、micro_batch_size=1、关闭动态分批与负载均衡的配置下，隔离运行调度函数得到相同结果；完整配置与实际输出可回查。这不表示任意配置都会得到相同安排，也不表示已运行完整 split_by_dp。

```python
partitions = [[0], [1]]
micro_batch_indices = [[[0]], [[0]]]
num_microbatches = [1]
global_batch_sizes = [2]
```

第 0 个 rank 取输入位置 0，第 1 个 rank 取输入位置 1。`partition` 里的 0、1 是列表位置，不是 sample_indices 的 100、101，也不是 rollout_ids 的 10、20。每个 rank 分到一份样本，所以各自 micro-batch 中的本地下标都是 0。

**② 按同一组下标取字段：每个 rank 得到什么（497–523）**

下面摘取 object-store 路径；fields 是源码 464–485 的分片字段列表，包含 tokens、response_lengths、rewards、loss_masks、sample_indices、rollout_ids 等，完整清单先不背诵。

```python
for rank, partition in enumerate(partitions):
    schedule = {
        "partition": partition,
        "global_batch_sizes": global_batch_sizes,
        "num_microbatches": num_microbatches,
        "micro_batch_indices": micro_batch_indices[rank],
    }
    value = {key: [data[key][index] for index in partition] for key in fields if key in data}
    value.update({key: data[key] for key in ("raw_reward", "total_lengths") if key in data})
    value.update(schedule)
    tensorize_rollout_data_for_training(value)
```

**2026-10-29 带读：跟踪一次循环。** 本例的 partitions 是 `[[0], [1]]`。循环第一轮得到 `rank=0, partition=[0]`；第二轮得到 `rank=1, partition=[1]`。rank 表示这份数据准备给谁；partition 列出要从完整 data 中取哪些样本位置；value 是本轮新建的数据字典。

只看第二轮，并把取值表达式中的变量代入：

```python
# 原 data 仍然包含两份样本。这里是原表达式的代入说明。
data["tokens"][1]   # [101, 301, 302, 303]
data["rewards"][1]  # 1.0

# 列表推导仍返回列表，因此本轮 value 的字段节选为：
{
    "tokens": [[101, 301, 302, 303]],
    "rewards": [1.0],
}
```

这轮取得第二份样本的配套字段，原 data 中的样本没有因此被删除。随后附上本 rank 的小批次安排，整理张量类型并保存引用。下一轮或返回的位置都由同一个父函数控制；此处不进入调度算法或训练内部。

下面将两轮并排，列出张量化前的字段节选：

| 字段 | rank 0 的 value | rank 1 的 value |
| --- | --- | --- |
| sample_indices | `[100]` | `[101]` |
| tokens | `[[101, 201, 202]]` | `[[101, 301, 302, 303]]` |
| response_lengths | `[2]` | `[3]` |
| rewards | `[-1.0]` | `[1.0]` |
| loss_masks | `[[1, 1]]` | `[[1, 1, 1]]` |
| rollout_ids | `[10]` | `[20]` |
| rollout_mask_sums | `[2]` | `[3]` |
| partition | `[0]` | `[1]` |
| micro_batch_indices | `[[0]]` | `[[0]]` |

这里有一个明确的例外：**raw_reward 和 total_lengths 保留全局数组**，所以两个 rank 都携带 `[1.0, 3.0]` 和 `[3, 4]`，用于全局奖励统计与负载指标。它们不按 partition 切短。两个 rank 也都携带 global_batch_sizes=[2]、num_microbatches=[1]；其余已存在的分片字段继续按同一下标选择。

随后 tensorize_rollout_data_for_training 原地整理 value：例如 tokens 的每条序列成为 CPU Tensor，loss_masks 也转为 Tensor，rollout_mask_sums 转为浮点 Tensor；rewards 仍是对应的数值列表。本轮只认识这项类型变化，不展开张量化内部。

**③ 返回：每个 rank 一份数据引用（527–530）**

源码在进入上述循环前准备 result=[]，每个 rank 的 value 准备好后执行：

```python
result.append(Box(ray.put(value)))
# 全部 rank 处理完后：
return result
```

ray.put 将数据放进对象存储并返回 ObjectRef，Box 包住该引用。下面是**形状示意**，ref_rank0 / ref_rank1 不是实际运行取得的编号：

```text
result
├─ [0] Box → .inner: ObjectRef → rank 0 的数据与 schedule
└─ [1] Box → .inner: ObjectRef → rank 1 的数据与 schedule
```

因此本例返回列表有两项；每项不是一份 Sample，也不是直接返回普通字典。它交回调用方，后续由训练流程使用。此处没有开始训练或同步梯度。

</details>

<details>
<summary id="card-build_dp_schedule"><code>build_dp_schedule</code></summary>

`slime/utils/dp_schedule.py`

**使用场合**　split_by_dp 已有完整训练字段，现在需要知道每个 DP rank 分到哪些样本，以及本地怎样按小批次处理。train_parallel_config 已由训练端提供；本函数使用现成的并行配置排数据。

**具体内容**　按 rollout 归属组织训练步；每步先组成 micro-batch（小批次），满足数量对齐要求后分给各 rank；返回四项索引与数量信息。相同 rollout 的片段归入同一训练步，但不保证落在同一 rank。

**本场景的输入与输出**

这里要解决的是：**八份样本已经准备好，怎样安排两个 DP rank 各自处理哪些微批？** 函数收到的是长度、rollout 归属和配置；它返回索引计划。实际 tokens、reward、mask 留在调用方，之后由 split_by_dp 按计划取出。

**核心骨架：跟着同一批 A–H 走一遍**

```text
调用方已有 A–H 的训练字段
    ↓ 只传入长度、rollout ID 和训练配置
① 算约束         → 本例总微批数须为 4 的倍数         112–125
② 选本训练步样本 → 本例选择 A–H                      130–150
③ 组微批         → M0=[A,B]、M1=[C,D]、M2=[E,F]、M3=[G,H]  158–185
④ 分微批给 rank  → rank 0 得 M0/M2；rank 1 得 M1/M3  187–198
⑤ 写成索引计划   → 整批位置 + rank 内位置 + 数量      202–209
    ↓
调用方 split_by_dp 按计划取出实际训练字段
```

下面每段先放源码，再显示这段产生的数据。③–⑤位于②的训练步循环内部，节选时去掉一层缩进；当前只跟随静态分批、关闭负载均衡的路径。

**输入：样本名字用于对照，函数实际收到长度和编号**

```text
样本名字（用于说明）： A  B  C  D  E  F  G  H
在整批数据中的位置：  0  1  2  3  4  5  6  7
rollout_indices：     0  1  2  3  4  5  6  7
完整 token 长度：     4  4  4  4  4  4  4  4
```

本例一个 rollout 对应一个样本，rollout ID 恰好与位置相同；ID 表示归属，位置用来取列表里的数据，两者职责不同。

| 输入配置 | 本例取值与用途 |
| --- | --- |
| global_batch_size | 8：这个训练步使用八个 rollout |
| micro_batch_size | 2：一个微批放两份样本 |
| use_dynamic_batch_size / balance_data / balance_by_flops | 都为 False：按样本数分批，微批轮流分给 rank |
| dp_size / cp_size / vpp_size / microbatch_group_size_per_vp_stage | 2 / 1 / 2 / 2：沿用前面 VPP 与 mb_group 的例子 |

把最终计划翻成样本名字，应当读成：rank 0 先处理 A、B，再处理 E、F；rank 1 先处理 C、D，再处理 G、H。**下面跟踪代码怎样得到这张表。**

**① 先算后面分批要满足的约束（112–125）**

```python
dp_size = train_parallel_config["dp_size"]
cp_size = train_parallel_config["cp_size"]
vpp_size = train_parallel_config["vpp_size"]
mb_group = train_parallel_config["microbatch_group_size_per_vp_stage"]

max_per_bin = None
if args.use_dynamic_batch_size:
    assert args.max_tokens_per_gpu is not None
    max_per_bin = args.max_tokens_per_gpu * cp_size

align_to = dp_size * (mb_group if vpp_size > 1 else 1)
```

- 本例静态分批，所以 max_per_bin=None，不使用动态 token 预算。
- align_to=2×2=4，表示**总微批数须为 4 的倍数**：两个 rank 各自分到的微批数才能是 2 的倍数。
- 此时还没有微批，只算出约束。vpp_size 在这里判断是否大于 1，数值本身不参与乘法；PP 的实际执行由训练端负责。

**② 确定这个训练步处理哪些样本（130–150）**

下面省略容器初始化和检查，保留归属及取样关系：

```python
rollout_id_to_samples: dict[int, list[int]] = {}
for sample_pos, rid in enumerate(rollout_indices):
    rollout_id_to_samples.setdefault(rid, []).append(sample_pos)
rollout_ids = list(rollout_id_to_samples.keys())
num_steps = len(rollout_ids) // global_batch_size

for step_i in range(num_steps):
    step_rollouts = rollout_ids[step_i * global_batch_size : (step_i + 1) * global_batch_size]
    sample_indices = [pos for rid in step_rollouts for pos in rollout_id_to_samples[rid]]
    step_lengths = [total_lengths[i] for i in sample_indices]
    global_batch_sizes.append(global_batch_size)
```

这段执行后，本例只有一个训练步：

```text
num_steps = 1
sample_indices = [0,1,2,3,4,5,6,7]  → 选中 A–H
step_lengths = [4,4,4,4,4,4,4,4]
global_batch_sizes = [8]
```

sample_indices 保存**本训练步要用的样本在整批数据中的位置**；下一段按这些样本组微批。多个样本共用一个 rollout ID 时，这个映射会把它们放入同一个训练步，本例暂不展开那条情况。

<strong id="card-schedule-pack" tabindex="-1">③ 先把样本组成微批，再检查微批数量（158–185）</strong>

```python
step_mbs = _pack_step_into_mbs(
    step_lengths,
    args=args,
    use_dynamic_batch_size=args.use_dynamic_batch_size,
    max_per_bin=max_per_bin,
    micro_batch_size=getattr(args, "micro_batch_size", None),
    balance_by_flops=args.balance_by_flops,
)
target_K = max(((len(step_mbs) + align_to - 1) // align_to) * align_to, align_to)
```

本例走辅助函数的静态分支：每两份样本组成一个微批，得到：

```text
step_mbs = [[0,1], [2,3], [4,5], [6,7]]
微批编号：    0      1      2      3
样本名字：   A,B    C,D    E,F    G,H
```

列表内的数字是 sample_indices 中的位置。target_K 把微批数向上对齐到①要求的倍数；本例已经有四个微批，target_K=4，所以后面的调整分支不进入。数量不满足时，动态分支尝试拆分，静态分支报错；此处只继续本例正常路径。

**④ 把微批编号分给两个 rank（187–198）**

```python
K = len(step_mbs)
num_mbs_per_rank = K // dp_size
num_microbatches.append(num_mbs_per_rank)
# 节选 balance_data=False 的分支：
rank_mbs_idx = [list(range(r, K, dp_size)) for r in range(dp_size)]
```

本例 K=4，每个 rank 两个微批；range 从 rank 的编号开始，每隔 2 取一个：

```text
rank_mbs_idx = [[0,2], [1,3]]
                ↓      ↓
rank 0：微批 0、2 → M0=[A,B]、M2=[E,F]
rank 1：微批 1、3 → M1=[C,D]、M3=[G,H]
```

**这里的 `[0,2]` 是微批编号，不能直接当作样本 A、C 的位置。** 必须再通过 step_mbs 查出这两个微批包含哪些样本。

**⑤ 将微批安排写成样本位置（202–207）**

partitions 和 micro_batch_indices 开始时都是 `[[], []]`，分别准备接住两个 rank 的结果。源码逐个微批写入：

```python
for r in range(dp_size):
    for mbs_idx in rank_mbs_idx[r]:
        mbs_locals = step_mbs[mbs_idx]
        local_start = len(partitions[r])
        partitions[r].extend(sample_indices[i] for i in mbs_locals)
        micro_batch_indices[r].append(list(range(local_start, local_start + len(mbs_locals))))
```

只放大 rank 0 的两次循环：

| 正在处理 | 从微批中取到的位置 | partitions[0] 写完后 | 本次追加到 micro_batch_indices[0] |
| --- | --- | --- | --- |
| M0，也就是 A、B | [0,1] | [0,1] | [0,1]：放在本 rank 的前两个位置 |
| M2，也就是 E、F | [4,5] | [0,1,4,5] | [2,3]：接在本 rank 已有数据后面 |

E、F 在整批数据里位于 4、5；进入 rank 0 的列表 `[A,B,E,F]` 后，位于 2、3。因此需要保存**整批位置**与 **rank 内位置**两套编号。rank 1 用同样的代码得到 `[C,D,G,H]` 的安排。

**返回：四项数据分别解决什么问题（209）**

训练步循环结束后，真正的返回语句只有这一行：

```python
return partitions, micro_batch_indices, num_microbatches, global_batch_sizes
```

下面是**本例返回值的展示**，四个位置依次对应上面的名字：

```python
(
    [[0, 1, 4, 5], [2, 3, 6, 7]],           # partitions
    [[[0, 1], [2, 3]], [[0, 1], [2, 3]]],   # micro_batch_indices
    [2],                                   # num_microbatches
    [8],                                   # global_batch_sizes
)
```

| 返回项 | 最外层列表按什么排列 | 本例怎样读 |
| --- | --- | --- |
| partitions | DP rank | rank 0 从整批取 0、1、4、5；rank 1 取 2、3、6、7 |
| micro_batch_indices | DP rank | 每个 rank 都先算自己列表的 0、1，再算 2、3 |
| num_microbatches | 训练步 | [2]：当前这一个训练步，每个 rank 都算两个微批 |
| global_batch_sizes | 训练步 | [8]：当前这一个训练步，全局共使用八个 rollout |

**这里的“两路”来自 DP。** DP 的两个副本分担不同样本；PP 划分模型层，让同一份样本经过不同阶段，不能再把这些阶段当成新增样本计数。

micro_batch_indices 表示在各自 partitions 中怎样按本地位置分批，这个理解是对的。代码顺序则是先组微批、分配微批，最后同时写出 partitions 与本地微批索引，并非拿到 partitions 后重新执行一次分批。

把本例的数量放在同一张图里：

```text
一个训练步：全局八个 rollout，本例就是 A–H 八份样本
├─ DP rank 0：四份样本 [A,B,E,F]
│  ├─ 第一个微批 [A,B]：两份样本
│  └─ 第二个微批 [E,F]：两份样本
└─ DP rank 1：四份样本 [C,D,G,H]
   ├─ 第一个微批 [C,D]：两份样本
   └─ 第二个微批 [G,H]：两份样本
```

- **micro_batch_size=2**：每个微批里有两份样本，是大小。
- **num_microbatches=[2]**：这个训练步每个 DP rank 有两个微批，是数量；两个 rank 合计四个微批。
- **global_batch_sizes=[8]**：这个训练步全局有八个 rollout，本例一份 rollout 对应一份样本。它记录的是这一批有多大，不是有八个 batch，也不是把 DP、PP、微批数量加起来。

因此本例可核算为 `2 个 DP rank × 每 rank 2 个微批 × 每微批 2 份样本 = 8 份样本`。这只适用于当前固定微批大小、每 rollout 一份样本的例子；有多片段 rollout 时，全局 rollout 数与训练样本数不能直接等同。

**[2] 与 [8] 都只有一项，是因为这次 schedule 只安排了一个训练步。** 一次调用可以安排多个完整训练步，那时这两份列表各自按训练步记录一个值；前两份列表的最外层仍按 DP rank 排列。

**build_dp_schedule 的工作到“写好这张索引计划”结束。** 更准确地说，它为每个 DP 副本安排样本和微批；一个副本可以由多张 GPU 共同运行，因此返回列表的每项不能直接解释成一张物理 GPU 的数据。

**当前问题：组小批次和分给 rank 分别决定什么**

| 决策 | 本实现的依据 | 源码 |
| --- | --- | --- |
| 哪些样本组成一个 micro-batch | 静态路径按 micro_batch_size 个样本切；动态且 balance_by_flops=False 时按 token 总预算 first-fit 装箱 | dp_schedule.py:55–79；seqlen_balancing.py:159–177 |
| 已组成的小批次分给哪个 DP rank | balance_data=False 时轮流分配；开启时按预计 FLOPs 尝试均衡负载 | dp_schedule.py:187–198 |

因此“长度相近”不是这里组 batch 的必要条件。各 rank 在同一个训练步得到相同**数量的小批次**，也不意味着得到完全相同数量的 token。调度先组小批次，再分给 rank；split_by_dp 根据结果选择实际字段并交付。

针对长度误解的四样本小例子单独保留在本轮讨论中；下方继续沿用原有两样本主例，不混用两次配置。动态 FLOPs 分批分支、超长单样本和复杂对齐留待按需回查；token 预算不是所有路径都保证的显存上限。

**输入：接着前一张卡的两份样本**

| 在整批数据中的位置 | rollout ID | 完整 token 长度 |
| --- | --- | --- |
| 0 | 10 | 3 |
| 1 | 20 | 4 |

本函数只需要长度与归属，不接收实际的 tokens、reward 或 mask。为看清分配，明确选择**固定大小的小批次、关闭负载均衡**；不将它当作所有作业的默认配置。

```python
from types import SimpleNamespace

args = SimpleNamespace(
    use_dynamic_batch_size=False,
    micro_batch_size=1,       # 一个小批次放一份样本
    balance_by_flops=False,
    balance_data=False,
)
train_parallel_config = {
    "dp_size": 2,             # 两个 DP rank
    "cp_size": 1,
    "vpp_size": 1,
    "microbatch_group_size_per_vp_stage": 1,
}
total_lengths = [3, 4]
global_batch_size = 2         # 一个训练步使用两个不同的 rollout
rollout_indices = [10, 20]
```

**输出：四项一起返回**

以下是上述固定配置下，隔离执行真实函数体得到的结果；完整输入与输出见运行记录。

```python
partitions = [[0], [1]]
micro_batch_indices = [[[0]], [[0]]]
num_microbatches = [1]
global_batch_sizes = [2]
```

| 返回项 | 本例怎样读 | split_by_dp 怎样使用 |
| --- | --- | --- |
| partitions | rank 0 取整批位置 0；rank 1 取整批位置 1 | 按这些位置取 tokens、rewards、loss_masks 等字段 |
| micro_batch_indices | 每个 rank 都只有一个小批次，其中包含本 rank 的位置 0 | 各取 `micro_batch_indices[rank]`，随该 rank 的数据交付 |
| num_microbatches | 这里只有一个训练步；该步每个 rank 都处理 1 个小批次 | 把同一份数量列表附到各 rank 的数据上 |
| global_batch_sizes | 这个训练步一共使用 2 个 rollout | 同样附到各 rank 的数据上；不是“每个 rank 有 2 份” |

**为什么 rank 1 的两处下标不同？** 它从整批数据的位置 1 取回一份样本；取回后，这份样本在自己的列表里位于 0。所以它的 partition 是 `[1]`，本地小批次是 `[[0]]`。

**① 按 rollout 组织一个训练步（130–150）**

下面是主干节选，省略检查、结果列表初始化和本段不涉及的语句。

```python
rollout_id_to_samples = {}
for sample_pos, rid in enumerate(rollout_indices):
    rollout_id_to_samples.setdefault(rid, []).append(sample_pos)
rollout_ids = list(rollout_id_to_samples.keys())
num_steps = len(rollout_ids) // global_batch_size
for step_i in range(num_steps):
    step_rollouts = rollout_ids[step_i * global_batch_size : (step_i + 1) * global_batch_size]
    sample_indices = [pos for rid in step_rollouts for pos in rollout_id_to_samples[rid]]
    step_lengths = [total_lengths[i] for i in sample_indices]
```

本例得到 `{10: [0], 20: [1]}`，只需一个训练步，使用位置 `[0, 1]`，长度为 `[3, 4]`。这里的训练步是模型更新流程的分批单位，不是阅读记录的 Step 编号。

**② 先组成小批次，再分给 rank（158–198）**

```python
step_mbs = _pack_step_into_mbs(
    step_lengths,
    args=args,
    use_dynamic_batch_size=args.use_dynamic_batch_size,
    max_per_bin=max_per_bin,
    micro_batch_size=getattr(args, "micro_batch_size", None),
    balance_by_flops=args.balance_by_flops,
)
# 此处经过小批次数量对齐检查；本例已有两个，无需改变。
K = len(step_mbs)
num_mbs_per_rank = K // dp_size
num_microbatches.append(num_mbs_per_rank)
# 本例 balance_data=False，摘取该分支：
rank_mbs_idx = [list(range(r, K, dp_size)) for r in range(dp_size)]
```

本例每个小批次装一份样本，得到 `step_mbs=[[0],[1]]`。两个小批次正好分给两个 rank：rank 0 分到第一个，rank 1 分到第二个。`rank_mbs_idx=[[0],[1]]` 此时表示**小批次编号**；随后还要转换为样本位置。

**③ 写成分配表，返回父函数（202–209）**

```python
for r in range(dp_size):
    for mbs_idx in rank_mbs_idx[r]:
        mbs_locals = step_mbs[mbs_idx]
        local_start = len(partitions[r])
        partitions[r].extend(sample_indices[i] for i in mbs_locals)
        micro_batch_indices[r].append(list(range(local_start, local_start + len(mbs_locals))))
return partitions, micro_batch_indices, num_microbatches, global_batch_sizes
```

partitions 保存整批位置；micro_batch_indices 从本 rank 已有数据的末尾继续编号。于是得到上面的四项结果。返回 split_by_dp:498–523，它才执行字段选择并附上安排：

```python
value = {key: [data[key][index] for index in partition] for key in fields if key in data}
```

因此 rank 0 取回第一份样本的 tokens、reward、mask；rank 1 取回第二份对应字段。小批次安排随数据保留，实际训练在后续消费方发生。

</details>

<details>
<summary id="card-batchbuilder-_post_process_rewards"><code>BatchBuilder._post_process_rewards</code></summary>

`slime/data/batch_builder.py`

**使用场合**　convert 已进入默认转换路径，拿到带有 reward 的 Sample 列表，在组装 train_data 前准备原始奖励与训练用奖励。

**具体内容**　先允许自定义后处理接管；否则提取已有分数。指定算法且启用 rewards_normalization 时，按独立 rollout 的结果计算 prompt 组内统计，再把处理后的分数对应回每份 Sample；其他情况直接返回原始分数。

**本场景的输入与输出**

构造一个 prompt 组中的两次不同 rollout，已有评分分别为 1 和 3。以下为静态推导，非本轮 PyTorch 执行输出；数值公式同时对照已有 test_grouped_rewards.py 中的预期值。

```python
samples = [
    Sample(group_index=0, rollout_id=10, index=100, reward=1.0),
    Sample(group_index=0, rollout_id=20, index=101, reward=3.0),
]
# custom_reward_post_process_func=None，reward_key=None
```

**算法与开关改变哪份返回值**

所有表中情形的 `raw_rewards` 都为 `[1.0, 3.0]`；变化的是第二项 `rewards`。

| 条件 | 处理方式 | 返回的 rewards |
| --- | --- | --- |
| rewards_normalization=False，任意算法 | 直接使用原分数 | `[1.0, 3.0]` |
| 算法不在源码列出的四种中 | 直接使用原分数 | `[1.0, 3.0]` |
| grpo / gspo / cispo，开启 rewards_normalization，关闭 grpo_std_normalization | 每个分数减去所在组均值 | `[-1.0, 1.0]` |
| grpo / gspo / cispo，两个开关均开启 | 去均值，再除以组内标准差加 1e-6 | 约 `[-0.7071, 0.7071]` |
| reinforce_plus_plus_baseline，开启 rewards_normalization | 只去均值，不进入标准差分支 | `[-1.0, 1.0]` |

本例均值为 2，去均值后为 `[-1, 1]`，默认样本标准差为 `sqrt(2)`。所以标准化结果是 `[-1, 1] / (sqrt(2) + 1e-6)`。PyTorch std 文档说明默认 correction=1；本仓库测试 62–64 行也使用相同分母。

精确算法名是 `reinforce_plus_plus_baseline`；不能将它泛化为所有 REINFORCE++ 模式。GRPO、GSPO、CISPO 在这个函数中共用同一分支，它们的完整训练算法差异不由此函数实现。

**把源码顺序翻译成五个动作**

1. **208–209：允许自定义后处理接管。** 有函数就传入 args、整批 samples 并直接返回，下面的内置规则全部跳过。
2. **211：取出已有分数。** 调用 sample.get_reward_value(args)；reward_key 为空时取整个 reward，否则从 reward 字典选择该 key。内置路径不在这里调用 reward model，也不写回 Sample.reward。
3. **212–241：判断是否需要组内处理，并准备统计单位。** 算法在四种名单内且开启 rewards_normalization 才进入。先把同一次 rollout 的多份 Sample 合并成一份结果，再根据 group_index 分组。
4. **242–251：计算处理后的分数。** 每组先去均值；GRPO / GSPO / CISPO 且开启 grpo_std_normalization、组内独立 rollout 多于一个时，再除以标准差加 1e-6。
5. **252 或 254：按输入顺序交回两项奖励。** 归一化路径用 sample_rollouts 把各 rollout 的结果映射回每份 Sample；未进入归一化则返回 raw_rewards, raw_rewards。

核心数值计算是下面两段源码；第二段只有满足上述标准化条件时才执行：

```python
centered = rewards[positions] - rewards[positions].mean()
# 满足标准化条件时：
centered = centered / (centered.std() + 1e-6)
```

**group、rollout 和 index 为什么都出现**

| 字段／变量 | 在这里的作用 |
| --- | --- |
| group_index | 哪些 rollout 属于同一个 prompt 组，在组内计算均值和标准差 |
| rollout_id | 哪些 Sample 来自同一次 rollout，统计时只计一次 |
| index | 缺少 rollout_id 时作为回退标识；两者都缺少时按输入位置区分 |
| sample_rollouts | 每份输入 Sample 对应哪个去重后的 rollout，用于恢复输出顺序和数量 |

例如第一条 rollout 拆出两份 Sample，第二条拆出一份，仍取同组原分数 1 与 3：

```text
输入 samples 的归属：  rollout 10, rollout 10, rollout 20
raw_rewards：          [1,          1,          3]
统计时使用的分数：     [1, 3]       → 均值 2
只去均值后的 rewards：[-1,         -1,          1]
```

这避免把拆成更多 Sample 的 rollout 在组内统计中重复计权。最终返回值仍是两个与原 samples 等长、同顺序的列表，不返回一份 index 表，也不会把重复片段从原 samples 中删除。

**当前需要注意的边界**

- **单个独立 rollout 的组**：开启归一化时去均值结果为 0，并跳过标准差除法。组内分数全部相同时，也会得到全 0。
- **标识一致性**：在归一化分支中，group_index 必须全部提供或全部不提供；同一个 rollout 的片段必须具有相同的 group_index 和结果分数，否则报错。
- **旧输入兼容**：全部缺少 group_index 时，若独立 rollout 数等于 n_samples_per_prompt × rollout_batch_size，按原顺序每 n_samples_per_prompt 个组成一组；否则将它们放在同一组处理。
- **返回交接**：回到 convert:263，raw_rewards 写入初始 raw_reward 字段，rewards 写入 rewards 字段。convert 后续还可能用 metadata.raw_reward 覆盖 raw_reward，那是父函数的后续行为。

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
<summary id="card-rolloutmanager-_generate"><code>RolloutManager._generate</code></summary>

`slime/ray/rollout.py`

**使用场合**　外层 `RolloutManager.generate` 开始一轮 rollout，登记本轮编号后调用 `_generate`。这一层承接整个批次，具体 Agent 的 generate 由配置的 rollout 路径在内部调用。

**具体内容**　正常路径取得 Sample 列表，经过构建器的准备／复用判断，转换为训练字段，再分配给训练侧；恢复已有结果和只生成调试模式有提前返回分支。本轮选择无恢复、object-store、debug_rollout_only=False、raw_ref=None，先接通正常数据流。

**本场景的输入与输出**

构造阅读场景：调用方传入本轮 `rollout_id=0` 及已经取得的 `start_time`，Manager 已有数据源和构建器。选择无恢复、object-store、非 debug_rollout_only；`batch_builder.raw_ref=None`。这里静态跟踪接口，没有运行整个 Manager。

```text
输入：本轮编号、起始时间，以及 Manager 已有的运行组件
  │
  ├─ _get_rollout_data → (data, metrics)
  │                      data 是已展开的 list[Sample]
  ├─ begin(data, ...) → None
  ├─ convert(data) → train_data 字典
  └─ split_by_dp(train_data) → 每个 DP 分片对应一个包装后的 Ray 引用

返回：split_by_dp 的结果列表；由外层 generate 接住并返回
```

中间 Sample → 字段字典的具体数值沿用 convert 卡片的小例子。最终返回形式在 split_by_dp:497–530 定位为列表，object-store 路径向其中追加 `Box(ray.put(value))`；本轮没有生成真实 Ray 引用，也不展开分片算法。

**① 先看正常路径怎样把三种数据接起来**

以下裁剪自 355、380–390 行，省略恢复、日志、调试退出与 straw 发布，保留真实的 begin 返回判断：

```python
data, metrics = self._get_rollout_data(rollout_id=rollout_id)

cached = self.batch_builder.begin(
    data, replay=self.recovery is not None and rollout_id in self.recovery.batches
)
if cached is not None:
    return cached

data = self.batch_builder.convert(data)
return self.batch_builder.split_by_dp(data)
```

- 第一行的 `data` 是 Sample 列表；它来自此前生成、评分、收集链的返回结果。
- `begin` 返回非 None 时，调用方直接返回该结果；当前选择的分支返回 None，继续执行 `convert`。
- 385 行把同名变量 `data` 重新赋值成训练字段字典。390 行再分配数据并返回，所以 `_generate` 的最终返回值与 `convert` 的中间字典要分开看。

<strong id="card-manager-begin" tabindex="-1">② begin 先看当前短分支</strong>

BatchBuilder.begin:48–53的当前分支：

```python
if self.raw_ref is None:
    self.batch_id = None
    self._plan = None
    return None
```

当前没有持久化原始批次引用，清空相关计划状态后返回 None。回到 `_generate` 的 383 行，提前返回条件不成立，于是执行 385 行的 `convert`。这足以解释当前交接。

`begin` 完整职责还包括：有 raw_ref 时保存／核对选择与转换计划，已存在 ready 结果时调用 split_by_dp 返回可用结果。因此它不只是检查普通内存缓存，也不是启动生成任务。相关持久化分支先保留用途，后续需要恢复或复用语义时再展开。

**③ 回到 convert，再接后续分配**

| 在哪里继续 | 本轮需要的关系 | 返回位置 |
| --- | --- | --- |
| BatchBuilder.convert | 同一份 Sample 怎样变成训练字段 | 回到 `_generate:385`，data 接住字典 |
| split_by_dp:445 | 当前只定位分配和返回封装 | `_generate:390` 直接返回其结果，外层 generate:328 接住 |

</details>

{{< reading-card-navigation >}}
