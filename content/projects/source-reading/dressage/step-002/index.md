---
title: "002 · 客户端与预热结果怎样取得"
weight: 3
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 本步目标

**准备好任务身份之后，怎样取得 Proxy 客户端，并判断本次是否已经有对应的预热环境？**

本步把“领取结果”和“判断结果”一起看，保证知道接下来走哪条路径。预热调度器怎样预测或安排任务不在本步展开。

### 2. 入口与场景

编排入口：[generate:182–204](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L182)。先短读 [get_proxy_client](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/runtime.py#L43)，再看 [claim_prewarm](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/prewarm/store.py#L217) 的调用与返回。

输入已有 session_id、env_args 与局部标记。分别观察“返回 handle”和“返回 None”两个正常分支；不把函数名中的 claim 当成必然立即成功。

| 需要分清的对象 | 本步用途 |
| --- | --- |
| proxy_client | 访问 Dressage Proxy 的客户端对象，不是在这里启动 Proxy 服务 |
| handle | PrewarmHandle，携带已有 paddock、state、env_args；不要与 provider 返回的 SandboxLease 混为一谈 |
| None | 当前没有可交接的预热结果，需要走未命中后的初始化路径 |

### 3. 上层位置与本步阅读

#### 3.1 沿用 generate 主线：标出 Step 002 的范围

1. **Step 001：准备运行材料。** 确定会话与任务身份，整理环境、Agent 和采样配置及前后置命令计划，并设置局部变量初值；尚未取得本次要使用的环境。具体函数见[前一步导航](/projects/source-reading/dressage/step-001/)。
2. **Step 002（当前）：取得客户端与预热结果。** 获取 Proxy 客户端，按 session_id 领取预热结果，再判断复用已有环境还是进入后续初始化。

**预热的上游位置**：外层异步 worker 可在派发 sample 前启动预热；本步的 generate 负责按会话 ID 领取。整体关系见 [Step 000 · 3.1 的预热上游补充](/projects/source-reading/dressage/step-000/)，当前只回查来路，不展开完整调度策略。

直接沿用 [Step 000 的 3.2 骨架](/projects/source-reading/dressage/step-000/)，保持相同的主要调用和粒度，标明前一步与本步的交接。这里用未命中路径定位整体流程；本步仍要辨认命中和未命中两种结果，具体分支及 handle 字段放在 3.2。

```python
# 教学裁剪：预热未命中的正常路径。
# Step 001：准备任务身份、配置与局部状态。
session_id = ensure_blackbox_session_id(...)       # 执行会话标识
instance_id = _instance_id(...)
env_args = paddock_env_args_from_metadata(...)
initialized = False
paddock = None
try:
    # Step 001：此处省略命令计划、后端选项和采样种子的准备。
    # Step 002 从这里开始。
    proxy_client = get_proxy_client()             # Step 002：取得 Proxy 客户端
    handle = await claim_prewarm(...)              # Step 002：领取预热结果
    # Step 002 到此结束；下面沿预热未命中路径继续。
    ...  # 进入未命中分支，更新 session_id。
    paddock = get_paddock_from_env(...)
    state = await maybe_await(paddock.init(...))
    initialized = True

    await maybe_await(paddock.register_agent(...))  # 注册 Agent
    await execute_blackbox_cmds_for_stage(...)     # 执行 Agent 运行前的命令
    register_session_context = getattr(proxy_client, "register_session_context", None)
    if callable(register_session_context):
        await maybe_await(register_session_context(...))

    call_payload = await maybe_await(paddock.call_agent(...))  # 调用 Agent 执行任务
    agent_response = agent_response_text(call_payload)

    await execute_blackbox_cmds_for_stage(...)     # 执行 Agent 运行后的命令
    await proxy_client.finalize_session(...)
    trajectory_payload = await proxy_client.read_trajectory(...)
    segments = trajectory_payload.get("data") or []
    result = multi_segment.expand_segments_to_samples(...)
    return result                                 # 执行 finally 后才真正返回
finally:
    if initialized and paddock is not None:
        schedule_terminate_paddock(...)            # 安排环境回收
```

这是预热未命中的正常路径示意，不是完整实现。预热命中时会复用已有 paddock/state；模型请求发生在等待 call_agent 期间；finally 安排的回收可能晚于函数返回完成。

#### 3.2 本步内部顺序：先取客户端，再领结果并分支

```python
proxy_client = get_proxy_client()                 # [1] 取得客户端对象
...  # 读取预热请求标记并开始计时。
handle = await claim_prewarm(session_id)           # [2] 尝试领取预热结果
...  # 记录等待耗时。
if handle is not None:                           # [3] 使用领取结果
    paddock = handle.paddock
    state = handle.state
    env_args = handle.env_args
    initialized = True
    ...  # 记录命中指标和日志。
else:
    ...  # 未命中时进入 Step 003，本步不展开。
```

| 阅读位置 | 对应卡片 | 读到哪里停 |
| --- | --- | --- |
| 1. 取得后续使用的 Proxy 客户端 | [get_proxy_client](#card-get_proxy_client) | 找到创建或复用客户端的位置。这里还没有发起模型请求。 |
| 2. 按会话 ID 领取预热结果 | [claim_prewarm](#card-claim_prewarm) → [PrewarmStore.claim](#card-prewarmstore-claim) | 跟到取记录和等待初始化的位置。没有记录时返回 None，初始化成功时返回 handle。 |
| ↳ 按需回查：record.task 谁创建的？ | [PrewarmStore.start](#card-prewarmstore-start) | 找到创建任务并按会话登记的两行，然后回到 claim 的 await record.task。运行时 start 发生在领取之前。 |
| 3. 回到 generate，看命中与未命中 | [generate](#card-generate) · [PrewarmHandle](#card-prewarmhandle) | 命中时接手 paddock、state 和 env_args。未命中时进入 Step 003 选择 Paddock。 |

**按需回查预热来路**：generate 只领取，预热由外层异步 worker 经 PrewarmScheduler 提前启动。为什么同一个 session_id 能查到记录，见 [claim 卡的上游交接说明](#card-prewarmstore-claim)；本步不展开完整预取调度策略。

**停止位置**：得到 ProxyClient，并能解释两条后续路径。claim 内部失败/取消先保留其结果与责任边界，预热任务如何批量创建、资源预算和调度策略以后再看。

1. 命中：已有 paddock/state，实际执行接到 [Step 005 注册准备](/projects/source-reading/dressage/step-005/)。
2. 未命中：进入 [Step 003 Paddock 准备](/projects/source-reading/dressage/step-003/)，随后才调用 Step 004 的 init。

{{< step-reading-panes stage="proxy_client = get_proxy_client" tables="1" section="2" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-generate"><code>generate</code></summary>

[`dressage/rollout/generate/blackbox_dispatch.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L116)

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
<summary id="card-get_proxy_client"><code>get_proxy_client</code></summary>

[`dressage/rollout/generate/runtime.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/runtime.py#L43)

**使用场合**　generate 完成任务身份与配置准备后，取得后续会话操作和轨迹读取所需的客户端。

**具体内容**　先检查模块缓存；没有客户端时，按需导入 ProxyClient，使用 proxy_url() 创建并缓存；已有则直接返回。

**本场景的输入与输出**

输出：一个 ProxyClient 对象，同时存入 _PROXY_CLIENT；类名保存在模块变量 ProxyClient。再次调用时，若缓存未重置，返回同一对象。不是每个 session_id 各创建一个客户端；多个进程各有自己的模块状态。

完整函数：

```python
def get_proxy_client() -> ProxyClientType:
    global _PROXY_CLIENT, ProxyClient
    if _PROXY_CLIENT is None:
        if ProxyClient is None:
            from dressage.proxy.proxy_client import ProxyClient as ProxyClientClass

            ProxyClient = ProxyClientClass

        _PROXY_CLIENT = ProxyClient(proxy_url())
    return _PROXY_CLIENT

```

1. **先查对象缓存**：_PROXY_CLIENT 初始为 None。已有对象时跳过整个创建分支。
2. **需要时取得类**：ProxyClient 初始是可注入的模块变量；为 None 时才导入真实类并保存。类与客户端对象是两项不同的缓存。
3. **创建客户端**：proxy_url() 优先取 DRESSAGE_PROXY_URL；否则用 PROXY_PUBLIC_HOST 或 master_addr()，配合 proxy_port() 组装地址。ProxyClient 构造过程保存地址并创建 httpx.AsyncClient，没有在此发出 HTTP 请求。
4. **返回给 generate**：局部变量 proxy_client 接住同一个对象，稍后用于会话登记、收尾、读取轨迹等操作。下一处是 claim_prewarm(session_id)，它不是该客户端的方法，两项操作分别取得服务访问工具与预热结果。

与上一阶段区分：backend_options["proxy"] 是模型请求代理的配置字典；这里得到的是访问 Dressage Proxy 服务的客户端对象。

**客户端在整条流程里做什么**

1. Dressage Proxy 服务处在模型请求链上，提供模型请求转发和轨迹收集等能力。
2. 当前 proxy_client 是 generate 访问该服务的 HTTP 客户端。在本路径中，它用于 register_session_context、finalize_session、read_trajectory 等会话与轨迹操作；轨迹来自服务端，不是客户端自己通过拿到对象就自动收集。
3. Agent 运行时的模型请求经 BlackboxServer 一侧的模型请求代理发往 Dressage Proxy；不能把该通路理解为每次都调用这里的局部 proxy_client 变量。
4. 紧随其后的 claim_prewarm 使用预热 store，独立于此 HTTP 客户端。客户端管理会话/取轨迹，handle 则交接预热环境资料。

**补充：客户端、代理服务与会话登记**

1. get_proxy_client 创建或复用的是 generate 一侧的出站 HTTP 客户端，不监听接收 Claude/Codex 请求的端口，也不是为每个 Paddock 创建一个代理。
2. Agent 发出的模型请求走 BlackboxServer 的模型请求代理，再到 Dressage Proxy。这里的客户端让 generate 访问 Dressage Proxy 的会话与轨迹接口。
3. register_session_context(session_id) 的请求正文只有会话编号，不上传对话 messages。当前版本服务端把它交给 engine_rebalancer：功能启用时，在 sessions 中为该编号建立 SessionRoutingState；未启用则不执行登记。
4. 因此这里的 context 是服务端的会话路由状态，不是完整聊天上下文。它放在 Dressage Proxy，是因为推理请求路由由该服务管理；后续实际消息随模型请求传入。路由和缓存调度的内部算法不在本步展开。

依据：proxy_client.py:95–105；proxy/server.py:2896–2904；proxy/rebalancing/scheduler.py:1999–2007。此调用位于 generate 后续注册阶段，不发生在 get_proxy_client 创建对象时。

</details>

<details>
<summary id="card-claim_prewarm"><code>claim_prewarm</code></summary>

[`dressage/rollout/prewarm/store.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/prewarm/store.py#L217)

**使用场合**　generate 已取得 Proxy 客户端，现在尝试领取当前会话对应的预热环境。

**具体内容**　将 session_id 交给模块默认 PrewarmStore 的 claim，等待并原样返回结果。

**本场景的输入与输出**

输入：当前执行会话的 session_id。输出：PrewarmHandle 或 None；取消会传播 CancelledError。

```python
async def claim_prewarm(session_id: str) -> PrewarmHandle | None:
    """Claim a prewarm from the default store for active rollout use."""
    return await _DEFAULT_STORE.claim(session_id)

```

_DEFAULT_STORE 是 store.py 模块中建立的 PrewarmStore 对象。下一处进入 PrewarmStore.claim；返回 handle 时使用已有环境资料，返回 None 时由 generate 进入未命中后的初始化路径。

</details>

<details>
<summary id="card-prewarmstore-claim"><code>PrewarmStore.claim</code></summary>

[`dressage/rollout/prewarm/store.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/prewarm/store.py#L115)

**使用场合**　generate 通过 claim_prewarm，按当前 session_id 领取提前准备的环境。

**具体内容**　取走预热记录，等待其中的初始化 Task，成功后返回 PrewarmHandle。

**本场景的输入与输出**

**输入**：session_id="bbs-demo"；同一个 store 中已有对应 record，里面保存 paddock、env_args 和初始化 Task。

**输出**：Task 成功后返回 handle，含 session_id、group_id、paddock、state 和 env_args。无记录或普通初始化异常返回 None；取消则安排清理并继续抛出取消异常。

**完整源码**

```python
async def claim(self, session_id: str | None) -> PrewarmHandle | None:
    """Atomically transfer one ready prewarm to active rollout ownership."""
    if session_id is None:
        return None
    record = self._take(session_id)
    if record is None:
        return None
    try:
        state = await record.task
    except asyncio.CancelledError:
        self._schedule_dispose(record)
        raise
    except Exception as exc:
        logger.warning(
            "sandbox prewarm failed for session_id=%s: %s; "
            "falling back to inline init",
            session_id,
            exception_summary(exc),
        )
        return None
    return PrewarmHandle(
        session_id=record.session_id,
        group_id=record.group_id,
        paddock=record.paddock,
        state=state,
        env_args=copy.deepcopy(record.env_args),
    )
```

**按三个动作读**

1. **取记录**：_take 从 _records 取出并移除对应项，同时更新组索引。取出的是 Python 记录，不是 Pod 或容器。
2. **等结果**：await record.task 等待 start 已经创建的初始化 Task，取得它返回的 state；已完成就直接取结果，不会再启动一次初始化。
3. **交资料**：把 state 与原记录的身份、paddock、环境参数一起放入 PrewarmHandle 返回；env_args 在这里做深拷贝。

**返回调用者**：generate 有 handle 就取出环境资料继续注册；得到 None 则走按需初始化路径。普通异常返回 None 不等于这里已经完成所有底层资源清理。

**需要时回查**

| 问题 | 去哪里看 |
| --- | --- |
| record.task 在哪里创建、存入？ | PrewarmStore.start：第 99 行创建 Task，第 100–106 行写入记录；看完回到本卡的 await |
| 谁在 generate 之前启动预热？ | Step 000 的上游关系；原有详细追踪 |
| 初始化根据什么判断环境可用？ | BlackboxAgentPaddock.init：provider 返回、取得服务端点、默认执行健康检查，再返回 state |
| handle 如何在 generate 中使用？ | 调用者的环境取得段 |

</details>

<details>
<summary id="card-prewarmhandle"><code>PrewarmHandle</code></summary>

[`dressage/rollout/prewarm/store.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/prewarm/store.py#L46)

**使用场合**　领取端等待预热初始化成功后，把已有环境的使用资料交给 generate。

**具体内容**　保存会话与组编号、Paddock 操作对象、初始化返回的 state 和环境参数。

**本场景的输入与输出**

完整定义：

```python
@dataclass(frozen=True, slots=True)
class PrewarmHandle:
    """A ready sandbox whose ownership has transferred to rollout dispatch."""

    session_id: str
    group_id: int
    paddock: Any
    state: Any
    env_args: dict[str, Any]
```

| 字段 | 从哪里来、供什么用 |
| --- | --- |
| session_id | 原预热记录的执行会话编号，也是本次查找的键 |
| group_id | 原预热记录的分组编号，用于组归属/清理与日志；不是沙箱 ID |
| paddock | 启动预热时使用的操作对象，后续用来注册、调用 Agent 与终止环境 |
| state | 等待预热 Task 得到的初始化结果；当前黑盒路径是 SandboxState，包含访问地址、沙箱 ID 等 |
| env_args | 原预热参数的深拷贝；generate 命中后使用这一份参数 |

例如为 session_id="bbs-demo" 预热时，store 保存初始化 Task 及其 Paddock。领取同一编号，等待成功得到 state 后，返回携带上述五项的对象；这只是教学情境，未创建实际环境。

1. 领取按 session_id 精确匹配预热记录，不是按镜像随便取一个空闲环境。
2. 此时 state 表示预热初始化已正常返回，不代表 Agent 已注册或题目已执行。
3. 命中后 generate 将 initialized 设为 True，后续继续注册；finally 依据这个标记安排环境回收。
4. provider.create 返回的 SandboxLease 位于更底层，由 Paddock 管理；PrewarmHandle 是预热存储层交给 rollout 的记录，二者不能混用。

**读完返回**：PrewarmStore.claim 查看这份记录何时构造，再回 generate 使用返回字段。

</details>

<details>
<summary id="card-prewarmstore-start"><code>PrewarmStore.start</code></summary>

[`dressage/rollout/prewarm/store.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/prewarm/store.py#L78)

**使用场合**　在任务进入 blackbox_dispatch.generate 之前，预热调度器要求为某份 sample 提前初始化环境。当前只回查记录怎样产生，不展开整个调度器。

**具体内容**　确保会话 ID，拒绝重复记录，复制环境参数，创建执行 paddock.init 的异步 Task，将它与身份/配置存入 _PrewarmRecord，并登记组索引。

**本场景的输入与输出**

教学场景：一份 sample 已带 session_id="bbs-demo"，metadata 可提供 env_type；group_id=2，已有 paddock 对象，env_args 是该环境所需参数。store 中尚无该 ID。

- 返回："bbs-demo"。此返回只说明已创建并登记初始化任务，不表示环境已准备好。
- 状态变化：sample.session_id 得到确认；self._records["bbs-demo"] 保存记录，记录的 task 字段指向下面创建的 Task；self._group_sessions[2] 包含 "bbs-demo"。
- 若该 ID 已在记录中：返回 None，不重复创建 Task。

**完整函数：先定义工作，再调度和登记**

```python
def start(
    self,
    sample: Any,
    *,
    group_id: int,
    paddock: Any,
    env_args: dict[str, Any],
) -> str | None:
    """Start and own one sandbox prewarm, or reject a duplicate session."""
    session_id = ensure_blackbox_session_id(sample)
    if session_id in self._records:
        return None
    metadata = getattr(sample, "metadata", None)
    env_type = metadata.get("env_type") if isinstance(metadata, dict) else None
    owned_env_args = copy.deepcopy(env_args)

    async def _initialize() -> Any:
        return await maybe_await(
            paddock.init(session_id, env_type, owned_env_args)
        )

    task = asyncio.create_task(_initialize(), name=f"prewarm:{session_id}")
    self._records[session_id] = _PrewarmRecord(
        session_id=session_id,
        group_id=group_id,
        paddock=paddock,
        env_args=owned_env_args,
        task=task,
    )
    self._group_sessions.setdefault(group_id, set()).add(session_id)
    logger.debug(
        "sandbox prewarm started for session_id=%s group_id=%d",
        session_id,
        group_id,
    )
    return session_id
```

1. **87–92 行：准备任务身份与参数。** env_type 来自 metadata，owned_env_args 是输入参数的深拷贝。
2. **94–97 行：定义内部协程 _initialize。** 这只是定义待执行的工作；它的工作是调用并等待 paddock.init，最终返回初始化结果 state。
3. **99 行：创建 Task。** 调用 _initialize() 得到协程对象，再由 asyncio.create_task 调度运行。start 自身没有在这里等待它完成。
4. **100–106 行：将同一个 Task 存入记录。** 左边 self._records[session_id] 是存放位置；右边 task=task 把刚创建的对象放入 _PrewarmRecord.task。
5. **107–113 行：登记组归属并返回 ID。** 初始化随后由事件循环推进；远端完成条件由 paddock.init 和 provider 负责。

**返回 claim：读的是同一条记录和同一个 Task**

下面分别来自同文件 _take 与 claim，是跨函数对照，不是一段原始连续代码：

```python
# _take：取出 start 之前登记的记录
record = self._records.pop(session_id, None)

# claim：在 record 存在时，等待其 Task 的结果
state = await record.task
```

record.task 与 start 中的局部变量 task 指向同一个 Task。_initialize 正常返回 state 后，等待方取得该结果，随后构造 PrewarmHandle。当前回查到这条数据交接即可；不用先通读整个 rollout worker。

</details>

{{< reading-card-navigation >}}
