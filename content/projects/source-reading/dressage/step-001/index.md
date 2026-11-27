---
title: "001 · 任务身份与参数怎样准备"
weight: 2
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 本步目标

**generate 收到一份 sample 后，怎样得到本次执行的身份、环境参数和后续调用要用的配置？**

这一步对应 Step 000 第 1 段。重点是数据来路和去向，不是 UUID、配置系统或每个日志字段的实现。

### 2. 入口与场景

编排入口：[blackbox_dispatch.generate:126–180](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L126)。首个需要单独短读的函数是 [ensure_blackbox_session_id](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/prewarm/store.py#L22)，随后沿同一条数据准备路径继续。

输入是已有 sample、args、sampling_params，采用 evaluation=False 的训练生成场景。只假定 sample 已由上层交入，不假定已经有可用环境。

| 本步已有/准备的数据 | 当前需要辨认 |
| --- | --- |
| sample.metadata | 任务与环境配置的来路，也会写回部分本次执行记录 |
| session_id / instance_id | 执行会话与题目实例的身份，后续用来关联环境、Agent 和轨迹 |
| env_args / blackbox_type | 环境参数与 Agent 类型，不把类型选择等同于已经启动环境 |
| initialized / paddock 等局部变量 | 为之后的运行和清理准备初值，不属于 Paddock 的实例字典 |

### 3. 上层位置与本步阅读

#### 3.1 沿用 generate 主线：标出 Step 001 的范围

直接沿用 [Step 000 的 3.2 骨架](/projects/source-reading/dressage/step-000/)，保持相同的主要调用和粒度，仅标出本步“任务身份与参数准备”的位置。本步的 metadata、Agent 参数及后续配置细项在 3.2 展开，上层图只保留原骨架的定位粒度。

```python
# Teaching skeleton: normal path, no prewarmed handle.
session_id = ensure_blackbox_session_id(...)       # Step 001: identity and parameters
instance_id = _instance_id(...)
env_args = paddock_env_args_from_metadata(...)
initialized = False
paddock = None
try:
    # End Step 001: detailed parameter preparation is shown in 3.2.
    proxy_client = get_proxy_client()
    handle = await claim_prewarm(...)              # environment
    ...  # Select the miss branch and renew session_id.
    paddock = get_paddock_from_env(...)
    state = await maybe_await(paddock.init(...))
    initialized = True

    await maybe_await(paddock.register_agent(...))  # registration
    await execute_blackbox_cmds_for_stage(...)     # before_agent
    register_session_context = getattr(proxy_client, "register_session_context", None)
    if callable(register_session_context):
        await maybe_await(register_session_context(...))

    call_payload = await maybe_await(paddock.call_agent(...))  # execution
    agent_response = agent_response_text(call_payload)

    await execute_blackbox_cmds_for_stage(...)     # after_agent
    await proxy_client.finalize_session(...)
    trajectory_payload = await proxy_client.read_trajectory(...)
    segments = trajectory_payload.get("data") or []
    result = multi_segment.expand_segments_to_samples(...)
    return result                                 # returned after finally
finally:
    if initialized and paddock is not None:
        schedule_terminate_paddock(...)            # cleanup scheduling
```

这是预热未命中的正常路径示意，不是完整实现。预热命中时会复用已有 paddock/state；模型请求发生在等待 call_agent 期间；finally 安排的回收可能晚于函数返回完成。

#### 3.2 本步内部顺序：从 sample 到待使用的运行材料

以下按源码顺序裁剪；为了追踪输入，身份与 metadata 操作保留少量实际参数，其余调用参数省略。

```python
metadata = getattr(sample, "metadata", None)
...  # Normalize metadata, clear errors, initialize execute_cmds.
deterministic_session_id = metadata.get("dressage_deterministic_session_id")
session_id = ensure_blackbox_session_id(sample)    # [1] identities
instance_id = _instance_id(sample)
metadata["session_id"] = session_id
metadata["instance_id"] = instance_id

blackbox_type = normalize_blackbox_type(...)       # [2] environment/Agent parameters
...  # Set extra_env_args when a blackbox_type override is needed.
env_args = paddock_env_args_from_metadata(...)

paddock = None                                    # [3] local lifecycle state
state = None
initialized = False
proxy_client = None
context_owned = False
original_cancelled_error = None
agent_response = ""

# At the beginning of the main try:
execute_cmd_schedule = parse_blackbox_execute_cmds(...)  # [4] later execution settings
backend_options = _backend_options_for_register(...)
...  # Optional sampling_seed handling.
# Stop before get_proxy_client().
```

| 本步顺序与阅读位置 | 对应上方骨架阶段 | 读什么 | 读到哪里停 |
| --- | --- | --- | --- |
| 1. 会话 ID（已展开） | [1] identities | [ensure_blackbox_session_id](#card-ensure_blackbox_session_id) | 看清 ID 的优先来源、复用或生成，以及写回 sample.session_id |
| 2. 任务实例 ID（已展开） | [1] identities | [instance_id，调用别名 _instance_id](#card-instance_id) | 看清 metadata.instance_id、group_index、UUID 的取值顺序，以及它与 session_id 的用途区别 |
| 3. 返回 generate（已说明交接） | [1] identities | [generate:140–141](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L140) | 看清两个返回值怎样写入 metadata，收拢身份准备这一段 |
| 4. 环境与 Agent 参数（已展开） | [2] | [normalize_blackbox_type](#card-normalize_blackbox_type)；[generate:142–152](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L142)；[paddock_env_args_from_metadata](#card-paddock_env_args_from_metadata) | 知道 env_args 怎样从 metadata 取出，blackbox_type 为什么参与当前环境参数 |
| 5. 局部状态初值（已补职责说明） | [3] | [generate：局部状态初值](#card-generate) | 分清占位对象、初始化完成标记和上下文归属标记；不为赋值单独建步骤 |
| 6. 后续调用的配置（已展开） | [4] | [generate:161–180](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L161) | [命令计划](#card-parse_blackbox_execute_cmds)供执行 hook 使用，[后端选项](#card-_backend_options_for_register)供注册使用；[采样种子片段](#card-generate)属于 generate，不是独立函数 |

**继续前的概念对照**：

1. **session_id**：标识哪一次执行会话，用来关联该次运行的请求与轨迹。
2. **instance_id**：标识哪个任务实例；它不是沙箱资源编号。
3. **sandbox_id**：标识实际的沙箱资源，由 provider 返回，当前参数准备阶段还没有取得。
4. **env_args**：描述环境配置，包括镜像、超时、命令和附加参数；此处整理配置，尚未创建环境。

同一道题执行两次，可以具有相同的 instance_id、不同的 session_id，并使用不同的沙箱；具体关联依赖上游提供的标识。本轮先读第 6 项，再补第 5 项的职责说明；原代码执行顺序保持不变。

**停止位置**：进入 get_proxy_client 之前，能列出本次身份、环境参数、运行配置和几个生命周期标记。它们是运行材料，不是已经创建好的沙箱或 Agent。

**下一阅读位置**：[Step 002：客户端与预热领取](/projects/source-reading/dressage/step-002/)。

{{< step-reading-panes stage="Step 001: identity" tables="1" section="2" >}}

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
<summary id="card-ensure_blackbox_session_id"><code>ensure_blackbox_session_id</code></summary>

[`dressage/rollout/prewarm/store.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/prewarm/store.py#L22)

**使用场合**　generate 准备任务身份时，为当前 sample 确定 blackbox 会话 ID，后续用于预热领取等关联。

**具体内容**　优先取 metadata 中的确定性 ID，并按重试计数添加后缀；否则复用 sample.session_id，缺失时生成 UUID。统一字符串与 bbs- 前缀，写回 sample 并返回。

**本场景的输入与输出**

教学输入：sample.metadata 为 {"dressage_deterministic_session_id": "task-7", "dressage_retry_count": 2}，sample.session_id 原为 "old"。

输出：返回 "bbs-task-7-retry-2"，并令 sample.session_id 等于同一字符串。确定性 ID 优先于旧属性。metadata["session_id"] 由调用者随后写入，不是本函数写入。

完整函数源码：

```python
def ensure_blackbox_session_id(sample: Any) -> str:
    """Ensure *sample* has a ``bbs-`` prefixed session ID and return it."""
    metadata = getattr(sample, "metadata", None)
    deterministic_session_id = (
        metadata.get("dressage_deterministic_session_id")
        if isinstance(metadata, dict)
        else None
    )
    if isinstance(deterministic_session_id, str):
        retry_count = int(metadata.get("dressage_retry_count", 0))
        session_id = deterministic_session_id
        if retry_count:
            session_id = f"{session_id}-retry-{retry_count}"
    else:
        session_id = getattr(sample, "session_id", None)
        if session_id is None:
            session_id = str(uuid.uuid4())
    session_id = str(session_id)
    if not session_id.startswith("bbs-"):
        session_id = f"bbs-{session_id}"
    sample.session_id = session_id
    return session_id

```

按执行顺序读：

1. 取 sample.metadata；只有它是 dict 时才查询 dressage_deterministic_session_id。
2. 该值为字符串时，以它为基础。读取 dressage_retry_count，默认 0；非零时追加 -retry-N。此分支不会优先采用已有 sample.session_id。
3. 否则读取 sample.session_id；仅在它为 None 时生成 UUID。已有非 None 的值会保留，再转成字符串。
4. 将结果转为字符串；尚无 bbs- 前缀时才添加，避免重复加前缀。
5. 写回 sample.session_id，再返回同一个值，供 generate 的局部变量接住。

补充静态例子：无确定性 ID 且 sample.session_id 为 "abc" 时得到 "bbs-abc"；已有 "bbs-abc" 时保持不变；两处都无可用 ID 时得到 "bbs-<新 UUID>"。同样的确定性 ID 与重试计数会重建相同编号，不会不断追加重试后缀。

读完返回 generate:139，下一处是 _instance_id(sample)。两个 ID 的关系留到下一函数再核对，不在这里提前展开。

</details>

<details>
<summary id="card-instance_id"><code>instance_id</code></summary>

[`dressage/rollout/artifacts/samples.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/artifacts/samples.py#L42)

**使用场合**　generate 确定 session_id 后，取得本次运行关联的题目/任务实例标识。

**具体内容**　优先返回 metadata.instance_id；否则用 sample.group_index；再没有则生成 UUID，最终返回字符串。本函数不写回 sample。

**本场景的输入与输出**

教学输入：sample.metadata = {"instance_id": "repo__issue-17"}，sample.group_index = 3。

输出：字符串 "repo__issue-17"。若 metadata 无 instance_id，则返回 "3"；两处均为 None/缺失时返回新 UUID 的字符串。这些是静态推导，未实际执行训练。

完整函数：

```python
def instance_id(sample: Any) -> str:
    metadata = getattr(sample, "metadata", None)
    metadata = metadata if isinstance(metadata, dict) else {}
    value = metadata.get("instance_id")
    if value is not None:
        return str(value)
    group_index = getattr(sample, "group_index", None)
    return str(group_index if group_index is not None else uuid.uuid4())

```

1. 读取 metadata；它不是字典时，本函数用局部空字典查询，不修改 sample.metadata。
2. metadata 中 instance_id 非 None 时，转为字符串返回。
3. 否则读取 group_index；非 None 就用它，否则新建 UUID，再返回字符串。0 也可以是有效 group_index。
4. 返回 generate 后，调用者才将两个 ID 写入 metadata。

同一道题的多次执行可以关联相同 instance_id 和不同 session_id，但本函数不会自行验证这种对应；实际是否稳定取决于上游字段。尤其 UUID 兜底本身不能识别两份 sample 是否同题。

</details>

<details>
<summary id="card-normalize_blackbox_type"><code>normalize_blackbox_type</code></summary>

[`dressage/paddock/blackbox/common/defaults.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/common/defaults.py#L102)

**使用场合**　generate 从 metadata 取得 Agent 后端类型后，先统一名称，再准备环境参数及后端配置。

**具体内容**　转为字符串、去掉首尾空白、转为小写；输入为假值或清理后为空时，采用默认类型 opencode。

**本场景的输入与输出**

输入：metadata["blackbox_type"] 为 " Claude_Code "，调用时传入该字符串。

返回："claude_code"，由 generate 的局部变量 blackbox_type 接住；本函数不修改 metadata。

完整函数源码：

```python
def normalize_blackbox_type(blackbox_type: Any) -> str:
    """Return the canonical registry key for a blackbox backend."""
    value = str(blackbox_type or DEFAULT_BLACKBOX_TYPE).strip().lower()
    return value or DEFAULT_BLACKBOX_TYPE
```

1. 先用 or 处理假值输入。DEFAULT_BLACKBOX_TYPE 当前是 "opencode"；此调用方也已做一次默认值处理。
2. str、strip、lower 依次完成字符串转换、去首尾空白和转小写。
3. 清理后为空则再次回退到默认值。例如 "   " 起初不是空字符串，strip 后才为空，因此返回 "opencode"。

其他静态例子：None 和 "" 得到 "opencode"；" Unknown " 得到 "unknown"，说明它不验证类型是否存在。

**读完返回 generate:146–152**：调用者在 metadata 显式含 blackbox_type 或结果不是默认类型时，把规范化后的名称放入 extra_env_args。本例得到 {"blackbox_type": "claude_code"}，再交给 paddock_env_args_from_metadata 合入环境参数。若未指定且结果为默认类型，extra_env_args 保持 None；显式指定 "opencode" 仍会加入该键。这些判断属于调用者，不是 normalize 的内部行为。

</details>

<details>
<summary id="card-paddock_env_args_from_metadata"><code>paddock_env_args_from_metadata</code></summary>

[`dressage/rollout/generate/runtime.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/runtime.py#L203)

**使用场合**　generate 准备好身份信息和 Agent 类型后，从 sample.metadata 中整理之后交给 Paddock 的环境参数。

**具体内容**　从固定四个字段中取出 metadata 实际具有的字段，创建 env_args 字典；再合入 extra_env_args，重名时以后者为准；返回字典。

**本场景的输入与输出**

**调用前的交接**

调用者 generate 先通过 normalize_blackbox_type 取得统一格式的类型名称，再按条件放入 extra_env_args。本函数接收这份补充字典并合入 env_args；名称规范化的完整源码与解释见独立函数卡。

**1. 先看本函数关心的 metadata**

metadata 来自 sample.metadata。generate 之前已确保它是字典，清理部分错误记录并写入两个 ID。它不只保存环境配置；本轮不需要穷举所有键。

| 直接筛选的键 | 当前理解到的用途 |
| --- | --- |
| sandbox_timeout_sec | 沙箱超时配置；Paddock.init 会传入 SandboxSpec.timeout_sec |
| sandbox_image | 环境镜像或模板的选择信息；具体含义取决于 provider |
| sandbox_cmd | 交给后端处理的沙箱命令配置；这里不执行命令 |
| sandbox_extra_params | 后端附加参数；支持哪些键由具体 provider 决定 |

例如 E2B 会读取镜像/模板、命令和附加参数；不能由本函数的透传推断所有 provider 都支持相同字段。session_id、instance_id、execute_cmds 等不在这四项中。

**2. 输入与输出对照**

教学示例：采用未显式指定 blackbox_type、规范化后仍为默认类型的调用分支，因此 extra_env_args 为 None。镜像字符串只是示意，不代表验证过的可用环境。

输入：

```python
metadata = {
    "session_id": "bbs-demo",
    "instance_id": "task-7",
    "sandbox_image": "example-template",
    "sandbox_timeout_sec": 300,
    "execute_cmds": [],
}
extra_env_args = None
```

返回：

```python
env_args = {
    "sandbox_timeout_sec": 300,
    "sandbox_image": "example-template",
}
```

metadata 本身没有被这个函数改写；缺失的 sandbox_cmd 和 sandbox_extra_params 不会被补成默认值。

**3. 完整函数和字段列表**

下面两段均来自 runtime.py，中间无关代码省略。

```python
_PADDOCK_ENV_ARG_KEYS = (
    "sandbox_timeout_sec",
    "sandbox_image",
    "sandbox_cmd",
    "sandbox_extra_params",
)

def paddock_env_args_from_metadata(
    metadata: dict[str, Any],
    *,
    extra_env_args: dict[str, Any] | None = None,
) -> dict[str, Any]:
    env_args = {key: metadata[key] for key in _PADDOCK_ENV_ARG_KEYS if key in metadata}
    if extra_env_args:
        env_args.update(extra_env_args)
    return env_args
```

1. 按固定键列表筛选，存在的键才加入新字典；判断的是键存在，所以值为 None 时也会取出。
2. extra_env_args 非空时合入新字典。它可以新增列表外的键，也可以覆盖同名值；例如额外传入 sandbox_timeout_sec=600 会覆盖原来的 300。这是辅助函数的通用行为，当前 generate 的补充字段是 blackbox_type。
3. 返回 env_args。这里只新建外层字典，嵌套字典等值仍引用原对象，不是深拷贝；也不校验镜像是否可用或参数是否合法。

**4. 返回主线**

返回 generate:149，由局部变量 env_args 接住。沿预热未命中的路径，后面传给 paddock.init(traj_id=session_id, env_args=env_args)，再由 Paddock 构造 SandboxSpec；预热命中时会改用 handle.env_args。这里仅定位交接，不展开预热与 provider。

</details>

<details>
<summary id="card-parse_blackbox_execute_cmds"><code>parse_blackbox_execute_cmds</code></summary>

[`dressage/paddock/blackbox/execute_hooks.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/execute_hooks.py#L45)

**使用场合**　generate 的主 try 开头，读取 metadata.blackbox_execute_cmds。

**具体内容**　校验阶段和命令配置，按 before_agent、after_agent 整理成命令对象元组；未配置时返回两组空元组。

**本场景的输入与输出**

教学输入：

```python
value = {
    "before_agent": [
        {"name": "prepare", "cmd": "mkdir -p /tmp/task-output", "required": True, "timeout": 30}
    ],
    "after_agent": [],
}
```

返回结构：字典有 before_agent、after_agent 两个键。前者是包含一个 BlackboxExecuteCmd 的元组，后者是空元组。命令对象保存 stage、name、cmd、timeout、required、stdout_limit；本例 stdout_limit 缺省为 None。不是退出码、stdout 或运行结果。

完整解析函数：

```python
def parse_blackbox_execute_cmds(value: Any) -> BlackboxExecuteCmdSchedule:
    if value is None:
        return _empty_schedule()
    if not isinstance(value, dict):
        raise ValueError(
            "metadata.blackbox_execute_cmds must be a dict with before_agent "
            "and after_agent command lists"
        )

    unknown_stages = sorted(
        str(stage) for stage in value if stage not in _ALLOWED_STAGE_SET
    )
    if unknown_stages:
        raise ValueError(
            "metadata.blackbox_execute_cmds contains unsupported stage(s): "
            + ", ".join(unknown_stages)
        )

    schedule: BlackboxExecuteCmdSchedule = {}
    for stage in EXECUTE_CMD_STAGES:
        raw_commands = value.get(stage, [])
        if not isinstance(raw_commands, list):
            raise ValueError(
                f"metadata.blackbox_execute_cmds.{stage} must be a list"
            )
        schedule[stage] = tuple(
            _parse_command(stage, index, raw_command)
            for index, raw_command in enumerate(raw_commands)
        )
    return schedule

```

1. 未配置（None）时，_empty_schedule 返回两个阶段的空元组。
2. 校验外层是字典、键是支持的阶段；每个阶段必须是列表。
3. 逐条交给 _parse_command 校验并构造命令对象，保持列表顺序，转换为元组。
4. 返回计划。缺少某个阶段相当于该阶段无命令；非法配置会抛 ValueError，而非默默跳过。

_parse_command 本轮只需要知道：name、cmd、required 必填，timeout、stdout_limit 可选；required 必须是布尔值。具体命令执行留到执行层，不为该辅助函数另建卡。

返回 generate 后，计划会分别以 stage="before_agent" 和 stage="after_agent" 交给 execute_blackbox_cmds_for_stage。注意它使用 metadata.blackbox_execute_cmds，区别于 env_args 中交给沙箱后端的 sandbox_cmd。

</details>

<details>
<summary id="card-_backend_options_for_register"><code>_backend_options_for_register</code></summary>

[`dressage/rollout/generate/blackbox_dispatch.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L61)

**使用场合**　命令计划之后，为本次 Agent 注册准备 backend_options。

**具体内容**　从 metadata 取 backend_options，委托 merge_backend_options 结合 Agent 类型、默认配置及 args 合并。

**本场景的输入与输出**

完整函数：

```python
def _backend_options_for_register(
    *,
    args: Any,
    metadata: dict[str, Any],
    blackbox_type: str,
) -> Any:
    backend_options = metadata.get("backend_options")
    return merge_backend_options(blackbox_type, backend_options, args=args)

```

1. metadata.backend_options 是调用者提供的覆盖选项。
2. blackbox_type 决定采用哪种 Agent 后端默认值；args 在适用条件下参与动态默认值，例如模型上下文/输出限制、温度等。
3. merge_backend_options 将用户字典覆盖到默认值上，嵌套字典递归合并，不修改原输入。若用户值非 None 且非字典，会原样返回，不能假设该函数永远返回字典。
4. 返回 generate，之后可补入采样种子，再通过 paddock.register_agent(..., backend_options=backend_options) 传下去。

**为什么同一个选项会有不同的值**

以 Claude Code 为例：

1. **框架提供通用默认值。** 源码中默认最多运行 20 轮：

   ```python
   {"max_turns": 20}
   ```

2. **本次任务有不同要求。** 假设只希望最多运行 8 轮，就提供：

   ```python
   metadata["backend_options"] = {"max_turns": 8}
   ```

3. **合并后，本次任务采用 8。** 其他未指定的配置沿用默认值，公共默认配置仍为 20。

这就是正常的配置覆盖：同一个选项，默认值与本次指定值不同。backend_options 还可以包含模型、权限、上下文压缩等配置，具体字段取决于 Agent 后端。

本轮只理解配置来源和覆盖关系。merge_backend_options 位于 paddock/blackbox/common/defaults.py:186；不展开每种 Agent 的全部默认字段。

</details>

{{< reading-card-navigation >}}
