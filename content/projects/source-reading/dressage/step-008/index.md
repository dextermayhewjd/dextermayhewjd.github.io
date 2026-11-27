---
title: "008 · 轨迹段怎样成为 Sample 列表"
weight: 9
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

**把上一阶段取得的轨迹段接成 Sample 列表，保留执行归属与训练字段的对应关系。**

1. 区分一条原始任务轨迹、轨迹中的多个段和返回的多个 Sample。
2. 对上一份人工小样本，看 token、mask、logprob 和 response_length 怎样进入 Sample。
3. 定位各段归属和奖励锚点，不把分段直接当作多次独立答题。

### 2. 指挥官、入口与停止位置

外层入口是 [generate:322–331](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L322)，本步主要编排函数为 [expand_segments_to_samples](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/multi_segment.py#L118)。进入时应已有 trajectory_payload、原始 sample 模板、args、agent_response 和会话/任务标识。

选一条含两个有效段的轨迹作为后续带读样例；这里仅约定样例形状，不预填真实运行值。样本构造从空轨迹/重复段索引的检查处保留必要边界。

**停止在 generate:331：result 接住 Sample 列表。** 后面的样本日志仅作定位；349 行的 return 真正交出结果前还要走 finally，其责任由 Step 009 处理。本步不训练模型、不计算完整 RL loss。

### 3. 整体位置与本步阅读

#### 3.1 本步在原生任务中的位置

下面是正常路径的教学骨架，省略参数、日志和大部分失败包装。它保留整个原生任务的位置；Step 编号表示阅读范围，不表示并发执行顺序。

```python
session_id = ensure_blackbox_session_id(...)
instance_id = _instance_id(...)
env_args = paddock_env_args_from_metadata(...)
initialized = False
paddock = None
try:
    proxy_client = get_proxy_client(...)
    handle = await claim_prewarm(...)
    ...  # 此图选择预热未命中路径，身份更新等细节折叠。
    paddock = get_paddock_from_env(...)
    state = await maybe_await(paddock.init(...))
    initialized = True

    await maybe_await(paddock.register_agent(...))
    await execute_blackbox_cmds_for_stage(...)  # before_agent
    ...  # 按接口能力登记 Proxy 会话，记录 context_owned。
    call_payload = await maybe_await(paddock.call_agent(...))
    agent_response = agent_response_text(call_payload)
    ...  # Step 006：执行结果的结构化失败检查。

    # Step 007：执行后置命令，给 Proxy 会话收尾并取得轨迹。
    await execute_blackbox_cmds_for_stage(...)  # after_agent
    await proxy_client.finalize_session(...)
    context_owned = False
    trajectory_payload = await proxy_client.read_trajectory(...)

    # Step 008（本步）：从轨迹中取段，形成 Sample 列表。
    segments = trajectory_payload.get("data") or []
    result = multi_segment.expand_segments_to_samples(...)
    return result  # return 交回调用方之前仍要执行 finally。
finally:
    # Step 009：处理尚未释放的会话责任，并安排环境回收。
    try:
        if context_owned:
            await _discard_session_context(...)
    finally:
        if initialized and paddock is not None:
            schedule_terminate_paddock(...)
```

普通失败和取消的分支在 Step 009 单独定位；此图不是可直接执行的完整函数。

#### 3.2 本步调用骨架与阅读顺序

**每个轨迹段生成一份独立的 Sample。** 例如，两段轨迹会让循环执行两轮，两份 Sample 最后一起交回 `generate`。

```text
blackbox_dispatch.generate
├─ ① 从 trajectory_payload 取出 segments
├─ ② expand_segments_to_samples(...) 将这些段转换为 Sample 列表
│  ├─ 按 segment_index 排序
│  ├─ 对每个 segment 重复
│  │  ├─ sample = copy.deepcopy(template_sample)  取得本段副本
│  │  ├─ ③ write_sample_from_segment(...)         填写这份副本
│  │  └─ ④ out.append(sample)                     补好归属，收下同一份副本
│  └─ return out                                  交回整批列表
└─ ⑤ result 接住列表，本步结束
```

| 阅读位置 · 函数卡 | 在源码里看什么 |
| --- | --- |
| ① [generate · 322–331 行](#card-generate-take-segments) | 看原任务 `sample` 和从 Step 007 回复中取出的 `segments` 怎样一起传给②。 |
| ② [expand_segments_to_samples · 153–175 行](#card-expand-prepare-segments) | 看 `segment_index` 决定处理顺序，以及每轮复制模板后怎样设置 `rollout_id`。 |
| ③ [write_sample_from_segment · 291–418 行](#card-write_sample_from_segment) | 看 `tokens` 保留整段序列，mask 和 logprob 按 `response_start` 切片。读到 `return sample` 就回到④。 |
| ④ [expand_segments_to_samples · 185–192 行](#card-expand-collect-sample) | 在 `out.append` 前找到 `parent_traj_id`、`segment_index` 和非末段奖励置零的条件。 |
| ⑤ [generate · 324–331 行](#card-generate-receive-result) | 停在 `result` 接住列表。外层的 `return result` 和 `finally` 在 Step 009 展开。 |

本轮只选当前配置的一条数组构建路径。TransferQueue、不同 token 版本、复杂截断和完整奖励归一化先保留位置；若当前样例涉及截断，则必须同时核对各数组长度，不能只看 tokens。

{{< step-reading-panes stage="Step 008（本步）" tables="0" section="2" caption="Task flow · 执行与交接" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-generate"><code>generate</code></summary>

`dressage/rollout/generate/blackbox_dispatch.py`

**使用场合**　Step 007 已取得 Proxy 读取回复 trajectory_payload，现在需要将其中的轨迹段交给样本转换函数。

**具体内容**　整个 generate 组织一份任务的执行并最终返回样本；本步片段先从回复字典取 data，再把段列表、原 sample 和任务信息交给 expand_segments_to_samples，由 result 接住 Sample 列表。

**本场景的输入与输出**

<strong id="card-generate-take-segments" tabindex="-1">1. 取出段列表——当前只看这里与下一次交接</strong>

```python
segments = trajectory_payload.get("data") or []
```

trajectory_payload 是上一阶段的整个 HTTP 回复字典；data 才是轨迹段列表。这里没有重新切段或拼 token，只是取出列表。data 缺失、为 None 或空列表时，该表达式得到空列表；后续怎样处理空列表留到转换函数再看。它不是对任意数据类型的校验。

静态形状示意，不是可运行的完整训练数据：

```python
trajectory_payload = {"success": True, "data": [segment_a, segment_b], ...}
# 取出后：
segments = [segment_a, segment_b]
```

**2. 交给谁——已接续转换入口**

调用 expand_segments_to_samples 时，segments 提供轨迹段数据，sample 提供原任务样本模板；args、agent_response、会话与任务标识也一并传入。result 将接住转换结果。本轮已接续 expand_segments_to_samples 准备与复制段；具体字段写入和奖励处理仍待继续。

整个 generate 最终返回样本列表前仍执行 finally；本步当前这句赋值不代表生成样本或清理已经完成。

<strong id="card-generate-receive-result" tabindex="-1">3. 返回 generate：本步终点</strong>

expand_segments_to_samples 的 return out 回到上面的 result 赋值处。此时 result 是 Sample 列表，原始 sample 仍是模板。后续源码先记录样本日志，再 return result；finally 在结果真正交给外部调用者前仍会执行，留给 Step 009。

**使用场合**　整个 generate 组织一次任务，交回训练样本。本轮从 Agent 调用正常结束后继续。

**具体内容**　本步执行配置好的后置命令，请 Proxy 给会话收尾，再读取轨迹；轨迹转 Sample 与最终资源清理留在后续范围。

**本场景的输入与输出**

进入时仍持有 paddock、state、metadata、命令计划、Proxy 客户端和会话/任务标识。本步的最终交接物是 trajectory_payload；它不是此前的 CLI 调用结果，也还不是 Sample 列表。整个 generate 的历史输入输出模型保存在文末。

**1. 先回顾 after_agent：同一个命令执行函数**

```python
await execute_blackbox_cmds_for_stage(
    paddock,
    state,
    metadata,
    schedule=execute_cmd_schedule,
    session_id=session_id,
    stage="after_agent",  # 这次取 Agent 执行后的命令。
)
```

1. 从已有计划中取 after_agent 命令，逐条执行；没有配置就直接继续。
2. 它不会再次运行 Agent，具体动作由配置决定。
3. 正常返回后，下一行进入 ProxyClient.finalize_session。

本步调取的阶段执行卡保留完整函数与前序说明，不重复下钻所有命令辅助函数。

**2. 当前：向 Proxy 发送会话收尾请求**

```python
await proxy_client.finalize_session(
    session_id,
    instance_id=instance_id,
    label=getattr(sample, "label", None),
)
```

请求发往 Dressage Proxy。Agent 执行期间的模型交互已由 Proxy 记录，此处通知它收尾；请求正文没有重新发送题目或 CLI 输出。本轮进入 ProxyClient.finalize_session 函数卡。

调用正常返回后，generate 才继续更新 context_owned，再读取轨迹。这里没有用变量接住 finalize 的响应字典；轨迹正文将在下一次调用取得。

**3. 返回后读取轨迹：当前入口**

```python
context_owned = False
trajectory_payload = await proxy_client.read_trajectory(
    trajectory_id=session_id,
    instance_id=instance_id,
    drain=True,
)
```

context_owned=False 表示正常收尾后不再承担该上下文的清理责任。本轮进入 ProxyClient.read_trajectory 函数卡，接清请求与返回字典；Sample 转换仍留在 Step 008。

**使用场合**　为一份任务组织黑盒 Agent 执行，并向训练流程交回样本。本轮已跟随环境准备和调用，现在从调用结果处返回。

**具体内容**　整个函数取得环境、注册并调用 Agent、读取 Proxy 轨迹、转换训练样本并安排清理。当前只看调用返回后的字符串整理和结构化失败检查。

**本场景的输入与输出**

整个 generate 的输入与最终样本输出保留在下方前序记录。本段入口已有包含调用标识、outputs、backend、usage 等字段的 call_payload；正常离开本段时得到字符串 agent_response，并通过结构化失败状态检查。这还不是 generate 的最终返回。

**1. 接住结果后，执行成功路径（283–291）**

以下是本段完整源码，仅添加注释：

```python
if call_succeeded:
    agent_response = agent_response_text(call_payload)  # 将调用结果整理成字符串。
    if agent_failure := failure_from_payload_state(
        call_payload,
        agent_response=agent_response,
    ):  # 若回复的结构化状态表示失败，记录后抛出。
        record_agent_failure_metadata(metadata, agent_failure)
        raise agent_failure
```

**2. 字符串实际上怎么取**

下面是本轮按需核对的小辅助函数全文；不为它另开新的阅读路线：

```python
def agent_response_text(payload: Any) -> str:
    if isinstance(payload, dict):
        for key in ("response", "content", "message", "text", "output"):
            if key in payload and payload[key] is not None:
                return str(payload[key])
    return "" if payload is None else str(payload)
```

1. 按顺序寻找这五个顶层字段，找到第一个非 None 值就转成字符串返回。
2. 当前 _committed_call_payload 返回的是复数 outputs，没有上述五个字段，所以沿这条路径会得到 str(call_payload)，即整个字典的字符串形式。
3. 因此不能把这行理解为已经提取了 outputs 中的最终回答。这是当前固定版本的行为，不在本轮修改源码。

**为什么查多个 key？** 它们是候选返回字段名，不是多轮执行。这个共用函数接受几种字典形状，按优先顺序取一个值；Agent 此次执行结束后，仍需要把已有结果整理给上层使用。下面是格式示意，不是两次真实 Agent 运行：

```python
{"text": "done"}      # 文字放在 text 中。
{"response": "done"}  # 文字放在 response 中。
```

两种输入都会得到字符串 "done"。这说明函数允许不同字段名，不表示每个后端各对应一个 key，也不表示当前结果必须包含五个字段。当前路径明确返回 outputs，因此仍按上文走整个字典字符串化。调用已结束与返回格式是否统一是两个不同问题。

**call_agent 返回的是完整结果还是片段？** 当前成功路径会等待本次 Agent 调用完成，才返回这次调用约定的结果字典；不是逐个把 stdout 片段交给 generate。agent_response_text 读取这一个已经拿到的对象，不拼接流式片段。这里已经结束的是 Agent 调用；如果 rollout 指整个 blackbox_dispatch.generate，它还没有结束，后面仍有 after_agent、读取 Proxy 轨迹和转换 Sample。

**3. 检查状态后，停在本步边界**

failure_from_payload_state 检查回复中的结构化状态；识别到失败时，上面两行记录失败资料并抛异常。这里不是评估答案正确性，也不是计算奖励。详细错误分类暂不展开。

**使用场合**　Slime 要为一份 sample 执行自定义生成时，通过配置加载这个函数。它接入的是一次黑盒 Agent 任务；Agent 内部可以有多轮模型与工具交互。

**具体内容**　根据 sample 的任务信息取得环境，注册并调用 Agent，从调用结果提取回答，再从 Proxy 收集训练轨迹，将轨迹分段转换成 Sample 列表交回 Slime。退出时安排环境回收；预热、失败和取消有各自分支。

**本场景的输入与输出**

沿用 scope 的正常路径：evaluation=False，没有领取到预热 handle，Agent 调用正常完成，Proxy 返回可转换的非空轨迹分段。provider 由配置选择，不假定一定创建 Kubernetes Pod。以下为静态源码说明，未运行任务，未取得实际 session ID、回答或 token 数值。

**输入**：

| 参数 | 本场景携带什么 | 在函数中交给哪里 |
| --- | --- | --- |
| sample | prompt、metadata，以及 index、label 等相关任务字段 | prompt 交给 Agent；metadata 提供环境与后端设置；原 sample 作为分段样本的模板 |
| args | 本次运行设置 | 用于准备 backend_options，并交给样本转换函数 |
| sampling_params | 采样参数字典 | 本函数显式读取 sampling_seed（如果提供），用于后端代理配置；其他字段不在这里逐项展开 |
| evaluation | 本场景为 False | True 会在主 try 之前抛出 ValueError；本函数不承接评估模式 |

**输出与状态变化**：

| 结果 | 本场景的内容 | 去向 |
| --- | --- | --- |
| 返回值 result | list[Sample]；转换函数按轨迹分段构造样本，携带 token、mask、logprob 及归属信息等训练材料 | 返回到 Slime 的自定义生成调用处，后续再进行评分、奖励处理与训练数据交接 |
| 输入 sample 的状态 | metadata 会被清理和更新；本次选定的预热未命中路径还会更新 session_id | 供当前执行、样本构造和失败追踪使用 |
| 环境生命周期 | 正常取得环境后，finally 安排后台终止或释放 | 安排完成时，远端资源可能尚未释放 |

**两条结果不能合并理解**：

1. call_payload → agent_response：Agent 给出的回答文本。
2. trajectory_payload → segments → result：Proxy 保存的轨迹经过转换后成为训练样本。

例如一次任务产生两段有效轨迹，转换入口可返回两个 Sample；它们仍属于同一条原始任务轨迹。这里的“两个”是说明返回形状的假设，不是一次运行结果，也不能直接当成两次独立答题。

**Step 003：预热未命中后，换用新初始化的会话标识（207–214）**

**为什么这里再处理 ID**：最初的 session_id 用来领取预热记录。handle 为 None 后，接下来会另行初始化环境；这段让后续初始化与先前的预热尝试使用不同的会话标识。任务本身没换，instance_id 不在这里修改。

本段输入是已有的 session_id、sample、metadata 和前面从 metadata 读取的 deterministic_session_id；只在 handle is None 的分支执行。连续源码如下，去掉外层缩进：

```python
previous_session_id = session_id
if isinstance(deterministic_session_id, str):
    session_id = f"{previous_session_id}-miss"
    sample.session_id = session_id
else:
    sample.session_id = None
    session_id = ensure_blackbox_session_id(sample)
metadata["session_id"] = session_id
```

1. **确定性 ID**：原会话标识后追加 -miss，并同步到 sample.session_id。例如原来为 "bbs-task7-retry-2"，现在为 "bbs-task7-retry-2-miss"。
2. **普通 ID**：先把 sample.session_id 清空，再调用 ensure_blackbox_session_id。因为没有确定性 ID 且旧属性已清空，函数才会生成新 UUID；不清空就会复用旧 ID。函数内部同时写回 sample.session_id。
3. **同步记录**：metadata["session_id"] 保存新值。此后局部变量、sample 属性与 metadata 中的会话标识一致，init、注册和轨迹操作继续使用新标识。

**离开本段**：接着取得 Paddock，将更新后的 session_id、metadata 中的 env_type 和已有 env_args 交给 paddock.init。get_paddock_from_env 只负责返回操作对象；实际初始化是随后单独调用的方法。

**预热没完成会不会误判 miss？** 不会仅因未完成就回退：记录在 start 时已经登记，claim 找到记录后等待已有 Task。新 ID 只区分真正回退后的新尝试，不代替旧环境清理。去重、正常调度顺序与晚到资源的处理边界见预热进行中与 miss 的区别。

这段不是重新寻找预热，也不是重新抽取题目。它只调整未命中后这次初始化所用的会话身份；命中预热时不会执行。

源码证据：blackbox_dispatch.py:207–228；已有测试 test_blackbox_dispatch_prewarm_miss_uses_new_session_id 与 test_blackbox_dispatch_uses_deterministic_retry_miss_and_sampling_seed 核对这两条路径。本轮只阅读测试断言，没有运行完整测试或环境。

**函数内部怎样完成这次处理**

下面六段对应同一个 generate 调用。本步展开第 1 段；第 2–6 段保留 Step 000 的整体背景并折叠。代码节选保持实际顺序，已有子函数链接本步卡片，片段不是独立运行入口。

**1. 本步：准备身份、环境参数与执行配置（126–180）**

这一段的产物是局部变量和更新后的 metadata，不是 generate 的最终返回值；整个函数仍在后面返回训练样本。本段不创建沙箱、不执行命令、不调用模型。

**1.1 身份与环境参数（126–152）**

先确保 sample.metadata 是字典，清除上一次的错误标记并初始化 execute_cmds 记录。下面连续摘录主要数据交接：

```python
deterministic_session_id = metadata.get("dressage_deterministic_session_id")
session_id = ensure_blackbox_session_id(sample)
instance_id = _instance_id(sample)
metadata["session_id"] = session_id
metadata["instance_id"] = instance_id
blackbox_type = normalize_blackbox_type(
    metadata.get("blackbox_type") or DEFAULT_BLACKBOX_TYPE
)

extra_env_args = None
if "blackbox_type" in metadata or blackbox_type != DEFAULT_BLACKBOX_TYPE:
    extra_env_args = {"blackbox_type": blackbox_type}
env_args = paddock_env_args_from_metadata(
    metadata,
    extra_env_args=extra_env_args,
)
```

1. 两个 ID 函数返回的值由 generate 写回 metadata。session_id 关联执行会话，instance_id 关联任务实例。
2. 规范化 blackbox_type。若任务显式提供类型或得到非默认类型，generate 将其装入 extra_env_args；这个条件属于调用者。
3. 环境参数函数从 metadata 筛选配置，并合入 extra_env_args，返回 env_args。下游环境初始化会使用它；预热命中时则采用 handle 中的参数。

| 子函数卡 | 返回后继续做什么 |
| --- | --- |
| ensure_blackbox_session_id、instance_id | 写回 metadata 的两个 ID 字段 |
| normalize_blackbox_type | 按条件准备 extra_env_args |
| paddock_env_args_from_metadata | 接住 env_args，继续准备局部状态 |

**1.2 局部状态初值（153–159）**

```python
paddock = None
state = None
initialized = False
proxy_client = None
context_owned = False
original_cancelled_error = None
agent_response = ""
```

1. paddock、state、proxy_client：尚未取得对应的操作对象、环境访问资料和客户端，先置为 None。
2. initialized、context_owned：分别记录环境初始化完成情况和本次调用是否承担 Proxy 会话上下文的清理责任，初始均为 False。
3. original_cancelled_error：留待记录取消异常。agent_response：留待保存 Agent 回答文本。

这里只给本次调用设初值，不创建对象。后续在实际赋值和清理处继续理解；当前不要求预先展开完整生命周期。

**1.3 准备命令计划与后端选项（160–168）**

```python
try:
    execute_cmd_schedule = parse_blackbox_execute_cmds(
        metadata.get("blackbox_execute_cmds")
    )
    backend_options = _backend_options_for_register(
        args=args,
        metadata=metadata,
        blackbox_type=blackbox_type,
    )
    ...  # The same try continues with sampling configuration below.
```

1. execute_cmd_schedule 接住按 before_agent、after_agent 分类的命令计划，后续交给执行 hook。
2. backend_options 接住按 Agent 类型与本次覆盖项合并的选项，下面的种子分支还可能补充它，随后传给 register_agent。

| 子函数卡 | 返回后继续做什么 |
| --- | --- |
| parse_blackbox_execute_cmds | 保存计划，继续准备后端选项 |
| _backend_options_for_register | 接住选项，进入下面的种子分支 |

**1.4 当前片段：补充采样配置（169–181）**

**进入前**：已有 sampling_params、metadata 和上一函数返回的 backend_options。本段处在上面的同一个 try 内；为便于阅读，下面统一去掉 try 内缩进，连续源码没有省略分支。

```python
sampling_seed = sampling_params.get("sampling_seed")
if sampling_seed is not None:
    metadata["rollout_sampling_seed"] = int(sampling_seed)
    if isinstance(backend_options, dict):
        backend_options = dict(backend_options)
        proxy_options = backend_options.get("proxy")
        if not isinstance(proxy_options, dict):
            proxy_options = {}
        backend_options["proxy"] = {
            **proxy_options,
            "sampling_mode": "force",
            "sampling_seed_base": int(sampling_seed),
        }
```

1. **取种子**：读取 sampling_params 中的 sampling_seed。没有值或值为 None 时，整段跳过；0 也会进入处理。
2. **记到任务记录**：有值就转为整数，写入 metadata["rollout_sampling_seed"]。这里没有设置 Python 全局随机种子。
3. **补后端配置**：只有 backend_options 为字典时才继续。复制外层字典，取出 proxy 子配置；它不是字典则按空字典处理。
4. **保留其他选项并覆盖种子字段**：新 proxy 字典先展开原选项，再写 sampling_mode="force" 和 sampling_seed_base。因此这两个同名字段采用本段设置的值。

**执行前后示例**（教学构造，backend_options 仅列出相关字段）：

```python
# Before
sampling_params = {"sampling_seed": 42}
metadata = {"instance_id": "task-7"}
backend_options = {"proxy": {"default_temperature": 0.7}}

# After
metadata = {"instance_id": "task-7", "rollout_sampling_seed": 42}
backend_options = {
    "proxy": {
        "default_temperature": 0.7,
        "sampling_mode": "force",
        "sampling_seed_base": 42,
    }
}
```

metadata 被原地更新；backend_options 局部变量指向新字典，其 proxy 也换成新字典。原后端选项字典及其原 proxy 字典不会被这段原地修改。若 backend_options 不是字典，仅记录 metadata，不注入 proxy 选项。

**这里的 proxy 是什么**：backend_options["proxy"] 是配置字典，不是 get_proxy_client 返回的客户端。它经 Agent 注册交给 BlackboxServer 一侧的模型请求代理，影响转发给推理服务的请求参数。

| 字段 | 当前只需理解的含义 |
| --- | --- |
| default_temperature | 请求缺少 temperature 时补入的默认温度；前面示例的 0.7 是教学取值，不是统一固定默认值。默认配置可从 args.rollout_temperature 取得，任务配置可以覆盖 |
| sampling_mode="force" | 对已配置的采样覆盖项，采用代理的设置，即使请求已经提供相应值；它不表示将所有参数都强制重设 |
| sampling_seed_base | 种子基数；该代理用基数加内部请求序号形成 seed，而不是让每条请求都使用相同 seed |

本片段明确设置 mode 和种子基数，没有设置 sampling_temperature。因此原请求已有温度时，default_temperature 并不会仅因 force 模式而覆盖它。这里是 rollout 内模型推理请求的采样控制，不是训练优化器参数。

字段语义静态核对：blackbox_server/proxy/rollout_llm_proxy.py:537–558、blackbox_server/core/models.py 的 ProxyOptions；本轮只核对配置用途，没有展开代理实现或执行推理。

**离开片段**：后面执行 get_proxy_client（Step 002）。带种子的 backend_options 稍后交给 paddock.register_agent；force 和 seed_base 的字段语义见上方，完整请求处理留待 Proxy 阅读。本段不会发起模型请求，也不保证整条 Agent 轨迹完全可复现。

本步只到上述准备阶段。下面保留完整任务的已有模型，供需要时回查。

</details>

<details>
<summary id="card-expand_segments_to_samples"><code>expand_segments_to_samples</code></summary>

[`dressage/rollout/multi_segment.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/multi_segment.py#L118)

**使用场合**　generate 已从 trajectory_payload.data 取得轨迹段，将它们和原任务 sample 一起传进来。

**具体内容**　确定身份信息，按段编号排序；每段深拷贝一份模板，委派填写训练字段，补原轨迹归属并设置非末段奖励，最后返回 Sample 列表。

**本场景的输入与输出**

输入：template_sample 是原任务的 Sample 模板；segments 是 Proxy 返回的轨迹段字典列表；args 是配置；agent_response 是此前 Agent 调用结果整理出的字符串，不能预设它一定是纯净最终回答；session_id/instance_id 指定本次会话和任务。

正常输出：按 segment_index 排序的 Sample 列表，一段对应一份。模板被深拷贝，本函数的字段写入落在各份副本上。无段或重复段编号时抛 ValueError，当前只保留这两个影响输入合同的边界，不展开失败处理链。

<strong id="card-expand-prepare-segments" tabindex="-1">1. 准备身份与段顺序（153–171）</strong>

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

<strong id="card-expand-collect-sample" tabindex="-1">3. 返回段循环：归属、奖励字段与收集（186–192）</strong>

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
<summary id="card-write_sample_from_segment"><code>write_sample_from_segment</code></summary>

[`dressage/rollout/artifacts/samples.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/artifacts/samples.py#L291)

**使用场合**　外层已为当前轨迹段 deepcopy 原任务模板，把这份 sample 副本和一个 segment 传进来。

**具体内容**　取得并按需截断轨迹数组，确定响应区间，写入 Sample 的训练字段；随后补文本、元数据、可选传输/专家路由资料与状态，返回同一个 sample。

**本场景的输入与输出**

输入：可修改的 Sample 副本、当前段字典、全部段列表，以及配置 args、会话/任务标识和回答回退文本。all_segments 用于段数等元数据，不表示把所有段的 token 合到这个 sample。

输出：修改并返回传入的同一个 sample。外层没有接它的返回值，因为副本已经原地写好；最后由外层收集 Sample 列表。

**先认清它负责的交接**

```python
# 上一层负责复制模板、遍历每段。
sample = copy.deepcopy(template_sample)
write_sample_from_segment(sample, ...)  # 当前函数负责填写这份副本。
# 返回上一层后才补 parent_traj_id、segment_index、奖励并收集列表。
```

从工程实现看，这个函数是 **轨迹段格式到 Sample 格式的适配边界**。它不止改字段名字，还改变数组的表示方式。读完应能回答：哪些 token 被保留、响应区间从哪里开始、哪些位置算 loss、文本/来源/状态从哪里来。

**整个函数的四段主干与阅读深度**

| 顺序 | 源码位置 | 输入 → 本段产物 | 本轮怎样读 |
| --- | --- | --- | --- |
| 1. 准备一致的整段数组 | 301–323 | segment → tokens、mask、logprob、可选版本；应用长度和版本策略 | 理解校验和策略的作用；不逐行追完各辅助函数 |
| 2. 写入训练表示 | 325–350 | 整段数组 → 完整 tokens、响应区间长度、后缀 mask/logprob | 当前最核心，必须用同一例子对齐位置与长度 |
| 3. 写入可读文本与来源 | 352–382 | messages、身份与分段信息 → response、metadata | 必须接清文本和数组是两路数据，以及本段属于谁 |
| 4. 补可选数据，设置状态并返回 | 383–418 | 可选传输/专家数据、finish_reason → 附加字段、status、同一个 sample | 可选部分先按触发条件理解；状态依据和返回对象必须明确 |

不是每个 if 都要展开，但它如果改变训练数据的含义，就必须知道何时触发、改变了什么。下面先把正常路径连起来，再回看策略边界。

**一份能接回源码的正常路径骨架**

教学裁剪：选择无长度裁剪、无版本屏蔽、logprob 为内存列表、不使用专家路由回放的场景。配置不明时不能据此断言真实运行走这条路。省略的检查、元数据清理与可选分支均在下文定位，并在文末保留完整源码。

```python
# 1. 取得并检查整段数据；当前场景无需长度裁剪和版本屏蔽。
tokens, full_loss_mask, full_logprobs, full_versions = _segment_arrays(segment)
train_full_loss_mask = full_loss_mask

# 2. 找到响应区间，写入 Sample 的训练字段。
response_start = next(
    (idx for idx, value in enumerate(full_loss_mask) if value == 1),
    len(tokens),
)
response_length = len(tokens) - response_start
sample.tokens = tokens
sample.response_length = response_length
sample.loss_mask = train_full_loss_mask[response_start:]
sample.rollout_log_probs = full_logprobs[response_start:]  # 此处仅示意内存列表分支。
# 原代码随后校验后缀数组长度，避免位置错配。

# 3. 另行取得回答文本，并写入来源资料。
messages = segment.get("messages") or []
sample.response = _last_assistant_content(messages, fallback=agent_response)
sample.metadata["session_id"] = session_id
sample.metadata["instance_id"] = instance_id
sample.metadata["messages"] = messages
sample.metadata["proxy_extra_info"] = segment.get("extra_info") or {}
# 原代码在这里清理模板遗留的版本/partial 状态，再按本段信息重建。
sample.metadata["segment_count"] = len(all_segments)
sample.metadata["selected_segment_index"] = segment.get("segment_index", 0)
sample.metadata["all_segment_uids"] = [
    item.get("uid") for item in all_segments if item.get("uid") is not None
]
# 原代码在这里登记本地裁剪、传输引用与专家路由等可选资料。

# 4. 根据段的结束原因设置状态，返回同一个对象。
finish_reason = str(segment.get("finish_reason") or "stop")
set_status(sample, "TRUNCATED" if finish_reason == "length" else "COMPLETED")
return sample
```

**第 2 段为什么是核心：整段数组变成响应后缀表示**

下面是贯穿本卡的人工例子。无长度裁剪、无版本、未开启专家回放；数字只是 token ID 示意，文本例子不声称与这些人工 ID 对应真实 tokenizer 编码。

```python
# segment 中已有的整段数据：20、40 为模型输出，30 为后续上下文。
tokens =         [10,  11,   20,  30,   40]
full_loss_mask = [ 0,   0,    1,   0,    1]
full_logprobs =  [0.0, 0.0, -0.2, 0.0, -0.3]

# 第一个 1 在索引 2，因此响应区间是 [20, 30, 40]。
sample.tokens = [10, 11, 20, 30, 40]
sample.response_length = 3
sample.loss_mask = [1, 0, 1]
sample.rollout_log_probs = [-0.2, 0.0, -0.3]
```

1. tokens 保留整段，包括最初的输入上下文。不是只保留回答 token。
2. response_length 是从第一个输出位置到末尾的区间长度；其中可以夹着工具结果等上下文。
3. loss_mask 和内存形式的 rollout_log_probs 对齐这个后缀，因此两者长度都应等于 response_length。
4. mask 中 1 的数量才表示选中的输出位置数量。本例是 2，和 response_length=3 不同。
5. response_start 用原 full_loss_mask 定位；版本屏蔽可以改变 train_full_loss_mask，但不重新挪动响应起点。

**第 3 段要接清两件事：文本来源与任务归属**

**messages 会不会很长？前面的五个 ID 只是小示例**

会。messages 可以包含多次模型交互的历史，工具输出也可能很长；前面的 [10,11,20,30,40] 只是演示切片的五个手工 token ID，不代表真实任务只有五个 token，更不是五条消息的编号。

当前 TITO 构建器取该段最后一个 StepRecord 的 messages_snapshot 作为 record["messages"]。记录时的 full_messages 是这次模型请求的 messages 加上新生成的 assistant 消息（proxy/server.py:2383）；因此在正常续接场景，它能包含此前历史。若发生上下文压缩或改写，则是当前可见历史，不能保证包含这次任务从头到尾所有原始消息。

例如一次 Agent 执行中有两次模型调用：第一次请求读取文件，工具返回文件内容，第二次模型据此回答。下面是消息形状的教学构造，省略 system 和工具定义，不对应前面人工 ID 的真实编码：

```python
messages = [
    {"role": "user", "content": "README 中的项目名是什么？"},
    {
        "role": "assistant",
        "content": None,
        "tool_calls": [{
            "id": "call-1",
            "type": "function",
            "function": {"name": "read_file", "arguments": '{"path":"README.md"}'},
        }],
    },
    {"role": "tool", "tool_call_id": "call-1", "content": "# DemoProject"},
    {"role": "assistant", "content": "项目名是 DemoProject。"},
]
```

这里有两次模型生成，所以有两条 StepRecord；不代表有两个 Agent turn。若两条在同一 lineage 且没有分段边界，可以组合成一个 segment，再由本函数写成一个 Sample。消息条数、模型调用次数、轨迹段数与 Sample 数量是不同层级。

对应的 token 序列按区块理解即可（示意省略模板边界 token 的具体分配，不是可执行代码）：

```text
tokens: [input context] [assistant tool call] [tool result + context] [assistant answer]
mask:   [0 ... 0]       [1 ... 1]            [0 ... 0]                [1 ... 1]
```

从第一个 assistant 输出开始的后缀，同时包含工具调用、后续上下文和最终回答；response_length 是这个后缀的总长度，loss_mask 中的 0/1 区分位置。

回到当前函数，两个字段各自保存不同信息：

```python
sample.metadata["messages"] = messages  # 这段的消息快照，可能包含多轮历史。
sample.response = _last_assistant_content(messages, fallback=agent_response)
# 本例 response 为“项目名是 DemoProject。”，并非整段消息或整个训练后缀。
```

本函数即使按 token_cap 裁剪 tokens，也不会同步裁剪 messages 或重新生成 response 文本；不能用文本长度推断训练数组长度。

- **回答文本**：_last_assistant_content 从 messages 末尾向前找 role=assistant 且 content 非 None 的消息，返回 str(content)；找不到才用 agent_response。它不在这里解码 sample.tokens，所以不要假定文本恰好覆盖训练后缀，结构化 content 也可能被字符串化。
- **来源记录**：写入 session_id、instance_id、消息、Proxy 的 extra_info、段总数和当前段编号等。all_segments 只提供整体分段资料，不把其他段的 token 合入此 sample。
- **避免沿用模板旧状态**：先删除一组旧版本与 partial-rollout 相关键，再按当前段重建相关内容。无需背键名，但要知道模板副本的旧信息不能冒充当前段信息。

此处的 selected_segment_index/segment_count 和外层稍后写的 parent_traj_id/segment_index 不是同一处赋值。先看当前函数写什么，返回后再接外层职责。

**第 4 段读到哪里停：状态来源与原地返回**

先知道可选传输/专家回放字段的用途，详细表示按下表触发条件回查。最后沿 finish_reason → set_status → return sample 接清返回。

本函数状态只按 finish_reason 判断：等于 "length" 请求设置 TRUNCATED，否则请求设置 COMPLETED。**前面因 token_cap 裁剪数据，只会在这里写 metadata["truncated"]=True，不会自动使这个状态判断变成 TRUNCATED。** 这是源码中的两个独立维度，不额外推断它们等价。

返回的就是传入的 sample 副本。外层没有接 return 值也能继续使用已修改的对象，然后补轨迹归属、处理奖励并 out.append(sample)。本函数不计算奖励。

**可选分支：现在要知道影响，何时再深入**

| 分支与位置 | 影响 | 当前阅读边界 |
| --- | --- | --- |
| _segment_arrays:227；调用在 301 | 取出/规范化数据，要求 tokens 非空且数组长度对应 | 知道合同；暂不背错误分支 |
| token_cap:302–319 | 超过 max_tokens_per_gpu × 上下文并行大小时，截取前缀；内存数组同步裁剪 | 必须知道会影响数据；当前例子不触发，实际启用时复核裁剪后位置 |
| 版本屏蔽:321–323；来源重建:358–375 | 有版本且开启相应策略时，只保留最后输出版本的训练位置等 | 必须区分 full_loss_mask 与 train_full_loss_mask；辅助算法按需回查 |
| TransferQueue:334–337、383–404 | logprob 若是 layout，Sample 上暂写 None，布局放入 metadata 供后续取得 | 不是 logprob 丢失，也不是普通列表切片路径；当前不展开传输 |
| 专家路由:386–414 | 提供 MoE 路由回放数据；启用回放但缺少资料会报错 | 使用该功能才进一步展开 |

**本函数读完的判据与返回位置**

能说明“完整 tokens、响应区间、训练 mask/logprob 的对应”“文本与元数据来源”“两种截断含义和原地返回”，就已抓住正常路径主干；不要求逐个下钻所有 helper。

当前仍在这张卡内，先用数组例子对齐第 2 段，再顺序读第 3、4 段。最后返回 expand_segments_to_samples 的 parent_traj_id/segment_index/reward 语句，而不是跳过外层直接回到 generate。

</details>

{{< reading-card-navigation >}}
