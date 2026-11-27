---
title: "009 · generate 返回与取消时谁回收资源"
weight: 10
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

**把原生 generate 的正常返回、普通失败和取消出口与清理责任接起来，收束单任务闭环。**

1. 区分正常 result、普通失败的 ABORTED sample 和继续向外传播的取消。
2. 用 context_owned、initialized、paddock 判断哪些清理仍由当前调用负责。
3. 区分安排回收、后台 RPC 仍在进行和实际资源已释放。

### 2. 指挥官、入口与停止位置

**停止在能够列清返回物和清理所有者，并说明后台释放任务怎样被跟踪。** 不把调用 schedule_terminate_paddock 当作已证明远端环境被删除；真实回收状态要靠后续运行证据。本步结束只表示原生路线阅读范围收束。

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

    # Step 008：从轨迹中取段，形成 Sample 列表。
    segments = trajectory_payload.get("data") or []
    result = multi_segment.expand_segments_to_samples(...)
    return result  # return 交回调用方之前仍要执行 finally。
finally:
    # Step 009（本步）：处理尚未释放的会话责任，并安排环境回收。
    try:
        if context_owned:
            await _discard_session_context(...)
    finally:
        if initialized and paddock is not None:
            schedule_terminate_paddock(...)
```

普通失败和取消的分支在 Step 009 单独定位；此图不是可直接执行的完整函数。

#### 3.2 本步调用骨架与阅读顺序

本轮正常主线已读至第 **7** 项并首轮收束，复习见 05-task-flow。以下保留原阅读导航；具体 Paddock/provider 释放与集中 drain 未深入。

图中编号与阅读表一一对应：按 **1 → 2 → 3 → 4 → 5 → 6 → 7** 阅读，缩进用于看清调用归属。第 6 项挂在创建它的第 3 项下，第 7 项挂在注册它的第 4 项下。

```python
[1] generate：进入 finally
├─ [2] schedule_terminate_paddock(...)  # 传入回收协程与任务名称。
│  └─ [3] schedule_lifecycle_task(...)  # awaitable 接收第 2 项传入的协程。
│     ├─ asyncio.create_task(awaitable, name=name)
│     │  └─ [6] [后台执行] terminate_paddock_best_effort(...)
│     │       # 这是上面创建的 Task 所执行的函数；发起释放并限时等待。
│     │       └─ _call_paddock_terminate(...)  # 释放接口，本轮不再下潜。
│     └─ [4] track_lifecycle_task(...)  # 保存第 3 项创建的 Task。
│          └─ task.add_done_callback(_discard_lifecycle_task)
│               └─ [7] [完成后触发] _discard_lifecycle_task(...)
│                    # 第 6 项所在 Task 完成后，移除登记、处理结果。
└─ [5] 回到 generate  # 第 2 项返回、finally 正常结束，交回 Sample 列表。
```

| 阅读顺序与入口 | 从哪里进入 | 读完接到哪里 |
| --- | --- | --- |
| 1. generate：finally | [generate 卡](#card-generate)，源码 :407–412 | 从回收调用进入第 2 项 |
| 2. schedule_terminate_paddock | [本函数卡](#card-schedule_terminate_paddock)，lifecycle.py:175 | 将 terminate_paddock_best_effort(...) 产生的协程传给第 3 项的 awaitable 参数 |
| 3. schedule_lifecycle_task | [本函数卡](#card-schedule_lifecycle_task)，lifecycle.py:166 | 创建 Task 后，进入第 4 项登记 |
| 4. track_lifecycle_task | [本函数卡](#card-track_lifecycle_task)，lifecycle.py:149 | 沿调用返回第 3 → 2 项，再接回第 5 项 generate |
| 5. 回到 generate | [generate 卡的正常返回段](#card-generate-return) | 确认 finally 正常结束后交回 result；阅读转到已创建 Task 的执行体，即第 6 项 |
| 6. terminate_paddock_best_effort | [本函数卡](#card-terminate_paddock_best_effort)，lifecycle.py:49 | 从第 3 项的 create_task 切入执行体；看释放等待，本任务完成后触发第 7 项 |
| **7. _discard_lifecycle_task · 本轮停止位置** | [track 卡的完成回调段](#card-discard-lifecycle-task)，lifecycle.py:227 | 看登记收束；本轮正常主线到此停止 |

第 5 → 6 项是切换阅读对象，不表示后台执行必须等到 generate 返回才开始。

{{< step-reading-panes stage="Step 009（本步）" tables="0" flow="dressage/topics/01-native-agent-rollout/steps/step-009-rollout-cleanup" flowColumns="true" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-generate"><code>generate</code></summary>

`dressage/rollout/generate/blackbox_dispatch.py`

**使用场合**　前一步已经得到 Sample 列表 result，generate 准备把结果交回外部调用者。

**具体内容**　generate 整体编排任务、轨迹和样本；本步接出口与 finally，按责任标记处理会话上下文并安排 Paddock 清理。

**本场景的输入与输出**

输入仍是本函数此前持有的 result、context_owned、initialized、paddock 等状态；这不是新函数参数。当前正常路径中，finalize 已完成，所以 context_owned=False；已有环境初始化成功，initialized=True，paddock 非 None。

正常返回输出仍为同一个 Sample 列表 result。finally 的回收安排不代表远端环境已经被实际删除。

<strong id="card-generate-return" tabindex="-1">1. 当前只看正常 return 为什么接到 finally</strong>

下面是正常路径教学裁剪：省略样本日志、所有 except 分支和嵌套取消保护；完整出口源码留待逐段展开。

```python
try:
    ...  # result 已经由前一步构建好。
    return result  # 先准备返回值，退出之前仍要执行 finally。
finally:
    try:
        if context_owned:
            await _discard_session_context(...)
    finally:
        if initialized and paddock is not None:
            schedule_terminate_paddock(...)
```

当前成功路径：context_owned=False，跳过会话上下文清理；initialized=True 且有 paddock，进入安排环境回收的调用。本轮已进入 schedule_terminate_paddock 函数卡，先区分安排任务与等待实际释放；跟踪和后台执行体随后逐段看。

这一步先理解 Python 的交接：`return result` 不绕过 finally。若收尾代码另有异常，可能影响返回；当前只讨论正常收尾的路径，不宣称所有情况下都会返回原结果。

**2. 后续入口，暂不逐个展开**

先继续本函数 finally 的责任判断，再看 schedule_terminate_paddock；普通失败与取消出口按 scope 后续接清。当前不为这些尚未展开的 helper 建卡。

**使用场合**　Step 007 已取得 Proxy 读取回复 trajectory_payload，现在需要将其中的轨迹段交给样本转换函数。

**具体内容**　整个 generate 组织一份任务的执行并最终返回样本；本步片段先从回复字典取 data，再把段列表、原 sample 和任务信息交给 expand_segments_to_samples，由 result 接住 Sample 列表。

**本场景的输入与输出**

**1. 取出段列表——当前只看这里与下一次交接**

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

**3. 返回 generate：本步终点**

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
<summary id="card-schedule_terminate_paddock"><code>schedule_terminate_paddock</code></summary>

[`dressage/paddock/lifecycle.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/lifecycle.py#L175)

**使用场合**　generate 正常完成任务与 Proxy 收尾，准备返回 Sample 列表；环境已初始化，需要安排回收。

**具体内容**　把 Paddock、会话 ID 和环境参数副本交给 terminate_paddock_best_effort，形成待运行的协程，再交由 schedule_lifecycle_task 调度和跟踪。

**本场景的输入与输出**

**为什么现在先看它，而不是 discard_session_context**

当前是已成功执行 Proxy finalize 的正常路径：context_owned=False，所以不会进入 `_discard_session_context`。该 helper 处理尚由本调用负责的 Proxy 会话上下文，与释放沙箱不同；失败或取消发生在此前时，再回查这条分支。

initialized=True 且 paddock 非 None，因而当前路径实际进入本函数。输入仍是本次执行使用的 Paddock、session_id 和 env_args，不是新建一个环境。

**完整函数：组装回收任务并提交**

```python
def schedule_terminate_paddock(
    paddock: Any,
    *,
    session_id: str,
    env_args: dict[str, Any],
) -> None:
    schedule_lifecycle_task(
        # 这是 async 函数调用，先产生协程对象，随后交给调度器执行。
        terminate_paddock_best_effort(
            paddock,
            session_id=session_id,
            env_args=dict(env_args),  # 浅拷贝参数字典，供后台任务使用。
        ),
        name=f"paddock-terminate:{session_id}",
    )
```

schedule_lifecycle_task 内部使用 asyncio.create_task，并把创建的 Task 交给 track_lifecycle_task 登记。本函数没有 await，也不把 Task 返回给调用者；正常返回 None。下层 schedule_lifecycle_task 返回的是 Task，只是本函数没有接住它；不要把 None 标到下层函数。实际回收结果不在此时交付，任务可能仍在进行。

读完本函数后有两条不同的线：

- **generate 的正常返回线**：这次安排完成，finally 正常结束，Sample 列表交给外部调用者。
- **后台回收线**：继续执行 terminate_paddock_best_effort，最终委派 Paddock 的 terminate。调度、跟踪和等待边界后续按问题逐段看。

本轮已进入 schedule_lifecycle_task 与 track_lifecycle_task，弄清 Task 的创建、保存和完成回调。本轮已接续 terminate_paddock_best_effort，先看实际释放与限时等待；不扩大到所有取消分支。

</details>

<details>
<summary id="card-schedule_lifecycle_task"><code>schedule_lifecycle_task</code></summary>

[`dressage/paddock/lifecycle.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/lifecycle.py#L166)

**使用场合**　上层已经提供 `terminate_paddock_best_effort(...)` 产生的协程对象，希望回收在后台进行。

**具体内容**　用 asyncio.create_task 创建并命名 Task，立刻交给 track_lifecycle_task 保存和登记完成回调，返回这个 Task。

**本场景的输入与输出**

输入是待执行的回收协程对象和任务名称；不是已经释放的环境，也不是环境的返回结果。正常输出是新创建的 asyncio.Task。

**图中的 cleanup_coro 是什么：** 只是为拆解嵌套表达式而补出的临时变量名，源码没有这个名字。它表示 terminate_paddock_best_effort(...) 返回的协程对象；本函数用参数 awaitable 接住该对象，不是再调用一个名为 cleanup_coro 的函数。

**与后续执行图的连接：** 本次 awaitable 正是 terminate_paddock_best_effort(...) 产生的协程。create_task(awaitable) 返回的这个 Task 之后执行的就是该协程体；执行图里的“外层 task”与本函数创建、交给 track 的 task 是同一个对象。

完整函数，仅增加注释：

```python
def schedule_lifecycle_task(
    awaitable: Awaitable[Any],
    *,
    name: str,
) -> asyncio.Task[Any]:
    """Create and strongly track one background lifecycle operation."""
    # 先创建 Task，再把同一个 Task 交给 track 登记，最后返回它。
    return track_lifecycle_task(asyncio.create_task(awaitable, name=name))
```

阅读时可把最后一行等价展开为两步（局部变量 task 是教学展开，原函数没有这个赋值）：

```python
task = asyncio.create_task(awaitable, name=name)
return track_lifecycle_task(task)
```

这是普通同步函数调用的嵌套：先执行 create_task，再调用 track，最后返回。track 没有再包一层后台任务；name 用于给创建的 Task 命名，不决定它的执行逻辑。

create_task 将协程安排到当前运行的事件循环，后续不必靠调用方再 await 才开始执行。这里的后台不是新建一个操作系统进程或线程；本函数不等待回收工作结束。

为什么还要 track：上层 schedule_terminate_paddock 没有保存这个返回 Task，所以共享登记负责保留引用，供完成后的移除和需要时的集中等待。登记不能让任务在事件循环或进程已经关闭后继续运行。

读完进入 track_lifecycle_task，看同一个 Task 被存在哪里；返回本函数后，Task 被交回 schedule_terminate_paddock，而后者正常返回 None 给 generate。

</details>

<details>
<summary id="card-track_lifecycle_task"><code>track_lifecycle_task</code></summary>

[`dressage/paddock/lifecycle.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/lifecycle.py#L149)

**使用场合**　schedule_lifecycle_task 刚创建了回收 Task，需要保留它以免上层不保存句柄后失去集中管理入口。其他已有生命周期任务也可交给此函数登记。

**具体内容**　按 Task 所属的事件循环找出任务集合，加入该 Task，注册完成回调，再返回同一个 Task。

**本场景的输入与输出**

输入是已经创建的 Task；返回的还是它，没有复制、没有重新创建第二个 Task。副作用是登记表增加引用、Task 增加一个完成回调。

**先看登记表保存在哪里**

```python
# lifecycle.py 模块级变量，不属于某个 Paddock 实例。
_LIFECYCLE_TASKS: dict[
    asyncio.AbstractEventLoop,
    set[asyncio.Task[Any]],
] = {}
```

这份表是“事件循环 → 该循环的生命周期 Task 集合”，不是“session_id → sandbox”。集合是普通 set，不是 asyncio.TaskGroup；lifecycle 只是这类资源清理工作的命名。任务知道自己属于哪个 loop，使用 task.get_loop() 就能找到对应集合。

**完整函数：存起来，登记完成回调，再交回**

```python
def track_lifecycle_task(task: asyncio.Task[Any]) -> asyncio.Task[Any]:
    """Keep a background cleanup task alive until completion or shutdown."""
    tasks = _LIFECYCLE_TASKS.setdefault(task.get_loop(), set())
    # 没有这个 loop 的集合时就建立；tasks 指向表中保存的那个集合。
    tasks.add(task)  # 保存已有 Task 的强引用。
    task.add_done_callback(_discard_lifecycle_task)  # 等 Task 完成后再调用。
    return task  # 原对象返回，没有创建新的工作。
```

1. setdefault 确保该事件循环有任务集合；add 保存引用。
2. add_done_callback 只登记回调，此时不执行 _discard_lifecycle_task。Task 成功、异常或取消而结束，都会触发其完成回调。
3. _discard_lifecycle_task 的职责是移除该 Task（集合为空时再移除 loop 条目），读取结果并按源码处理异常；这里删除的是登记，不是再次删除沙箱。本轮先知道职责，不另开回调函数卡。

这不是轮询 Task 的状态，也不是重新启动回收。业务回收已经由上层 create_task 安排，track 负责的是对象引用与完成后的收束。

读完返回 schedule_lifecycle_task，再回到 schedule_terminate_paddock。至此可解释“任务已安排并被跟踪”；实际环境是否释放，还要看后台执行体。

<strong id="card-discard-lifecycle-task" tabindex="-1">完成回调：从登记集合移除已结束的 Task</strong>

2026-11-09 接回已登记的 `_discard_lifecycle_task`，只看收束职责，不另开卡。此时 Task 已经结束，回调不是主动终止它。

```python
# _discard_lifecycle_task 的登记清理部分，lifecycle.py:228–233。
loop = task.get_loop()
tasks = _LIFECYCLE_TASKS.get(loop)
if tasks is not None:
    tasks.discard(task)  # 从普通 set 中移除这个 Task；不存在也不报错。
    if not tasks:
        _LIFECYCLE_TASKS.pop(loop, None)  # 集合空了，删掉 loop 对应的表项。
```

随后执行 `task.result()` 读取已完成任务的结果，不需要再等待：成功时不保留返回值；取消则忽略；普通异常记日志。不会再次运行任务，也不会关闭事件循环或再次释放沙箱。

至此主线是：create_task 创建 → track 保存引用并登记回调 → 后台任务执行 → done 回调移除引用、处理结果。超时后另行登记的 release_task 也在它自己完成时按同样规则收束，不会因为外层 Task 完成而被一并移除。

</details>

<details>
<summary id="card-terminate_paddock_best_effort"><code>terminate_paddock_best_effort</code></summary>

[`dressage/paddock/lifecycle.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/lifecycle.py#L49)

**使用场合**　generate 已经安排了后台回收，本函数在那个被跟踪的外层 Task 中开始运行。

**具体内容**　取得等待时限，为真正调用 Paddock 创建 release_task，受保护地限时等待；若等待超时或本任务被取消，把 release_task 交给生命周期登记继续管理。普通调用错误只记录日志。

**本场景的输入与输出**

输入是本次 Paddock、session_id 和环境参数。session_id 在这里用于定位对应环境；不是再次请求 Proxy finalize。正常返回 None；对外最重要的是已发起释放，以及必要时留下持续被跟踪的内层任务。取消分支继续抛出 CancelledError，不伪装正常返回。

**1. 两个 Task 分别做什么**

上层按源码直接传入回收协程，省略参数后是：

```python
schedule_lifecycle_task(
    terminate_paddock_best_effort(...),
    name=f"paddock-terminate:{session_id}",
)
```

进入 schedule_lifecycle_task 后，参数 awaitable 接住这个协程对象。该函数实际执行：

```python
return track_lifecycle_task(asyncio.create_task(awaitable, name=name))
```

因此这里创建的 Task 开始执行时，会进入当前函数体；当前函数内随后创建 release_task。此前图中的 cleanup_coro 是辅助说明的变量名，源码并无该名字，本轮已恢复原调用形状。参见 scope 阅读导航第 2–6 项。

- **外层 Task**：前面 schedule_lifecycle_task 创建，已经由 track_lifecycle_task 保存；执行本函数，负责等待与交接。
- **内层 release_task**：本函数现在创建，负责真正调用释放接口。将实际调用单独放进 Task，外层停止等待时仍能留下它。

不是再次回收两遍，也不是从已有集合取出另一个旧 Task；这里只有一次新的 _call_paddock_terminate 调用。

**2. 先看三行主干**

以下为原函数主体节选，省略后面的 except 分支：

```python
timeout = terminate_timeout_sec()  # 默认等待 30 秒，可通过环境变量配置。
release_task = asyncio.create_task(
    _call_paddock_terminate(paddock, session_id, env_args)
)
await asyncio.wait_for(asyncio.shield(release_task), timeout=timeout)
```

**时间顺序校准：不是先等 30 秒再创建任务。** `terminate_timeout_sec()` 只读取并返回一个数值，不做 sleep；接着立即 create_task 安排释放，最后 wait_for 才开始等待。释放调用若 2 秒完成，就在约 2 秒时结束等待，不必等满 30 秒。

为什么要等待：释放通常包含异步调用，需要观察它是否完成或报错；当前是外层清理 Task 在等待，不是让已经返回的 generate 再等待一次。设时限则避免这个外层清理 Task 无限等下去；超时后继续保留内层释放工作。

1. create_task 安排实际释放调用，无需等外层再次 await 才创建这个任务。
2. wait_for 限制的是本函数的等待时长。
3. shield 隔开外层等待的取消传播，让它不因这次等待超时而自动取消 release_task；它不阻止别人直接取消内层任务。

例如等待时限 30 秒：释放调用 5 秒正常结束，本函数就结束；30 秒后仍未完成，则外层停止等待，把尚未结束的 release_task 留给登记机制。例子是行为说明，未真实执行。

**3. 等待结束后，任务交给谁**

| 情况 | 本函数的动作 | release_task 的去向 |
| --- | --- | --- |
| 释放调用正常返回 | 等待完成，本函数返回 None | 已完成；外层任务也完成，按已有回调清理外层登记 |
| 等待超时 | 记录日志，track_lifecycle_task(release_task)，本函数返回 None | 仍可运行，成为单独被跟踪的生命周期任务 |
| 本函数所在 Task 被取消 | track_lifecycle_task(release_task)，再抛出取消 | 不因外层等待被取消而被放弃；完成后由登记回调收束 |
| 释放调用抛普通异常 | 记录失败日志，本函数结束 | 失败结果已被接住；这里没有重试循环 |

超时/取消分支复用前面读过的 track_lifecycle_task。外层 Task 结束后被移除登记，内层任务若尚未完成，则由自己的登记继续保留。

这与前面的 shell 命令超时有所不同：execute_shell_command 的超时分支会主动终止命令进程组；这里超时后不主动取消释放请求，而是让它继续。

<strong id="card-paddock-terminate-call" tabindex="-1">4. 调用 Paddock 的释放接口</strong>

下一跳 `_call_paddock_terminate`（lifecycle.py:216）很短，只作调用适配；就地理解即可，不单独开卡：

```python
async def _call_paddock_terminate(
    paddock: Any,
    session_id: str,
    env_args: dict[str, Any],
) -> Any:
    terminate = paddock.terminate
    if inspect.iscoroutinefunction(terminate):
        return await terminate(session_id, env_args)  # 异步实现：直接等待。
    return await maybe_await(await asyncio.to_thread(terminate, session_id, env_args))
    # 同步实现：放到线程执行；返回值若可等待，再等待它。
```

当前 BlackboxAgentPaddock.terminate 是 async def，因此走直接 await 分支。这里没有额外的沙箱删除算法，实际环境交接发生在 Paddock 的 terminate 中。

正常释放返回后，本函数的等待完成；返回不是把结果重新交给已返回的 generate。它结束的是自己的外层后台 Task，由已注册的完成回调处理结果和登记。

**引用归属补充：** 正常路径中 release_task 由外层等待，并未单独加入 _LIFECYCLE_TASKS；等待超时或取消时才调用 track_lifecycle_task(release_task)。外层与内层的登记在各自结束时分别移除。

</details>

{{< reading-card-navigation >}}
