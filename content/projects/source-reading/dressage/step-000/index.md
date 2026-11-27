---
title: "000 · 一次黑盒任务怎样交回训练样本"
weight: 1
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

**给定一份 sample，Dressage 怎样准备环境、调用 Agent、取得训练轨迹，并把它转换成 Sample 列表交回 Slime？**

1. 主攻 blackbox_dispatch.generate，先建立单次黑盒 rollout 的交接闭环。
2. 分清 Agent 的回答文本与 Proxy 保存的训练轨迹，两者来自同一次执行，但承担不同职责。
3. 读到能够定位输入、环境、调用、轨迹、样本和回收安排即可。TITO、各后端、奖励归一化与训练更新的内部机制留到后续。

### 2. 入口、场景与边界

**第一处打开 [generate 的短期函数卡](#card-generate)，对照 [blackbox_dispatch.generate，116–412 行](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L116)。** 它把输入任务、Paddock、Proxy 与样本转换接起来，是本次任务的编排入口。

本轮沿既有 scope 选定的正常路径：evaluation=False、claim_prewarm 未返回环境、Agent 调用正常完成、轨迹分段可用。先使用默认黑盒 Paddock 的接口；provider 由配置选择，暂不展开 E2B 或 local_bwrap 的内部实现。题目输入与所需服务配置已提供，沙箱由本次 init 取得，不假定进入 generate 时就已可用。

| 进入时需要知道 | 本步先理解到哪里 |
| --- | --- |
| sample | 一份待执行任务，携带 prompt、metadata 及相关字段；不是已经完成的训练轨迹 |
| args、sampling_params | 运行与采样设置，第一遍不逐项展开配置 |
| paddock | 提供环境生命周期和 Agent 交互操作的对象；通过 provider 取得环境，不把它等同于 Kubernetes 调度器 |
| state | paddock.init 返回的环境访问状态，随后交给 register_agent 和 call_agent |
| proxy_client | 访问模型请求代理的客户端；Proxy 负责转发与记录，地址由配置提供，不保证位于本机 |
| result | 正常路径返回的 list[Sample]；任务奖励与训练字段还有后续 hook 处理 |

本步保持 generate 的整体阅读深度。环境准备的具体机制进入 [Step 004（原 001）](/projects/source-reading/dressage/step-004/)，不继续扩大本步范围。此前在本目录展开过的 init 记录已移入 references/history；正式短期记录归 Step 001。

### 3. 整体位置与阅读导航

#### 3.1 完整主线：Agent 执行期间产生轨迹，完成后交回样本

下面展示调用和跨进程交互，不是一段可执行源码。**[3] 在 [2] 等待 call_agent 期间发生；[5] 是 [2] 在 finally 中安排的后台清理。** 它们不是 generate 依次直接调用的普通子函数。

```text
[1] Slime rollout
      -> configured custom generate hook

[2] blackbox_dispatch.generate                 # Step 000: overall handoff
      -> proxy_client = get_proxy_client()
      -> claim_prewarm(...)                    # selected path: no handle
      -> paddock = get_paddock_from_env(...)
      -> state = await paddock.init(...)
      -> await paddock.register_agent(...)
      -> before_agent commands                 # only if configured
      -> register session context with Proxy   # when supported
      -> call_payload = await paddock.call_agent(...)
           -- model requests during execution --> [3]
      -> agent_response = agent_response_text(call_payload)
      -> after_agent commands                  # only if configured
      -> await proxy_client.finalize_session(...)
      -> trajectory_payload = await proxy_client.read_trajectory(...)
      -> segments = trajectory_payload.get("data") or []
      -> result = multi_segment.expand_segments_to_samples(...)
      -> finally: schedule_terminate_paddock(...) --> [5]
      -> return result --> [4]

[3] Agent runtime + model service
      Agent -- HTTP --> BlackboxServer LLM proxy --> Dressage Proxy --> SGLang
      Agent <-- response -- BlackboxServer LLM proxy <-- Dressage Proxy <-- SGLang
      Dressage Proxy -> records token/trajectory data

[4] Slime receives list[Sample]
      -> downstream reward and train-data hooks
      -> training                              # later scope

[5] background lifecycle task
      -> terminate or release the environment
      -> may finish after generate has returned
```

1. **进入任务**：Slime 通过配置的生成入口交入 sample。
2. **组织一次黑盒执行**：generate 取得环境和会话状态，调用 Agent，再收集回答与轨迹并转换样本。
3. **执行期间的模型交互**：Agent 的模型请求经过代理到推理服务，训练所需记录在这一过程中产生；不用等 generate 返回才开始记录。
4. **交回训练链路**：正常返回 Sample 列表，奖励后处理与训练数据转换继续由后续配置的 hook 承接。
5. **安排环境回收**：finally 中安排后台清理；安排完成与远端环境已经释放是两个时刻。

**本步在 [2]，需要看清它与 [1]、[3]、[4]、[5] 的交接。** call_agent 返回表示这次 Agent 调用结束，不据此断定整个 Agent 进程或沙箱已经退出。

**补充 [1] 的可选上游：谁在进入 generate 前启动预热？**

原图用 Slime rollout 概括了上游。启用预热的 Dressage 异步 worker 会先安排预热，再派发此前取得的任务组；下面补出这段关系，省略中间包装调用。初始化任务可以与其他 rollout 重叠，派发任务不要求它已经完成。

```text
Dressage async rollout worker
  |-- PrewarmScheduler.do_prefetch(...)
  |      -> start_prewarm(...) -> PrewarmStore.start(...)
  |          -> task: paddock.init(...)
  |          -> _records[session_id] = record
  |
  `-- PrewarmScheduler.pop_next_group(...) -> _run_group(...)
         -> Slime generation hooks -> blackbox_dispatch.generate(...)
             -> claim_prewarm(session_id) -> await record.task -> handle
```

1. **提前准备**：调度器取得未来的任务组，为 sample 确定会话 ID，启动环境初始化并登记记录。
2. **随后派发**：同一组 sample 进入生成流程，保留用于匹配的会话 ID。
3. **在 generate 中接手**：按该 ID 查记录，必要时等待初始化；没有记录则走原图中的未命中路径。

这是可选路径，不是每次 generate 调用都会先预热。当前标准调度器在 e2b 后端且预热开关开启时使用这条路径。**Step 000 这里只补整体位置；当前 Step 002 从领取端回查它，不新增调度器精读步骤。** 具体调用点与 ID 如何对上，见 [Step 002 的预热来源说明](/projects/source-reading/dressage/step-002/#card-prewarmstore-claim)。

两条结果通道先保持分开：

| 来源 | 返回到 generate 的内容 | 下一次交接 |
| --- | --- | --- |
| paddock.call_agent | call_payload → agent_response，回答文本 | 与 sample 一起参与样本构造和日志 |
| proxy_client.read_trajectory | trajectory_payload → segments，轨迹分段 | 交给 expand_segments_to_samples 生成训练样本 |

#### 3.2 本步内部阅读顺序：沿 generate 看完整交接

**本步问题**：任务进来后，环境、Agent、Proxy 与 Sample 转换怎样接起来？

**主读入口**：[blackbox_dispatch.generate](#card-generate)。下面 1–6 是本步内部阅读顺序，与原 generate 卡的六段对应；不是六个 Step，也不表示六个子函数已经精读。

```python
# Teaching skeleton: normal path, no prewarmed handle.
session_id = ensure_blackbox_session_id(...)       # [1] task identity
instance_id = _instance_id(...)
env_args = paddock_env_args_from_metadata(...)
initialized = False
paddock = None
try:
    proxy_client = get_proxy_client()
    handle = await claim_prewarm(...)              # [2] environment
    ...  # Select the miss branch and renew session_id.
    paddock = get_paddock_from_env(...)
    state = await maybe_await(paddock.init(...))
    initialized = True

    await maybe_await(paddock.register_agent(...))  # [3] registration
    await execute_blackbox_cmds_for_stage(...)     # before_agent
    register_session_context = getattr(proxy_client, "register_session_context", None)
    if callable(register_session_context):
        await maybe_await(register_session_context(...))

    call_payload = await maybe_await(paddock.call_agent(...))  # [4] execution
    agent_response = agent_response_text(call_payload)

    await execute_blackbox_cmds_for_stage(...)     # [5] after_agent
    await proxy_client.finalize_session(...)
    trajectory_payload = await proxy_client.read_trajectory(...)
    segments = trajectory_payload.get("data") or []
    result = multi_segment.expand_segments_to_samples(...)
    return result                                 # returned after finally
finally:
    if initialized and paddock is not None:
        schedule_terminate_paddock(...)            # [6] cleanup scheduling
```

这是导航骨架：参数按 scope 的写法省略，正常分支被提取；省略会话 ID 更新细节、日志、失败包装与未完成会话清理。完整实现和实际参数仍在函数卡与固定版本源码中。

| 本步内部顺序 | 看 generate 的哪一部分 | 本步理解到哪里即可 |
| --- | --- | --- |
| 1. 任务信息 | 126–180 行，身份与环境参数 | 知道 session_id、instance_id、env_args 来自哪里，分别交给谁 |
| 2. 环境取得 | 182–229 行，预热命中/未命中 | 知道两条路径最终提供 paddock 与 state；init 内部留给环境准备问题 |
| 3. 注册准备 | 232–255 行 | 知道环境、身份、Agent 类型和 Proxy 地址怎样交入注册，以及前置操作的位置 |
| 4. Agent 执行 | 256–291 行 | 知道任务消息交给 call_agent，call_payload 接住结果；模型请求发生在等待期间 |
| 5. 轨迹与样本 | 293–349 行 | 分清回答与轨迹，知道 segments 怎样交给转换入口、result 交回谁 |
| 6. 退出安排 | 389–412 行 | 知道何时安排回收，区分安排完成与实际释放完成 |

**本步停止条件**：能沿以上六个交接说明一次任务的去向，就具备从全景选择下一处深入问题的基础。预热算法、provider 创建、Agent 后端、轨迹分段算法都不因出现在图上而自动成为本步必读。

{{< step-reading-panes stage="[2] blackbox_dispatch.generate" tables="2" section="2" >}}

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

下面六段对应同一个 generate 调用。代码按原执行顺序节选，省略处用 `...` 标记；统一减少外层缩进，保留所示调用的实参。各段不是独立可运行程序。第一遍沿本页读交接，子函数只保留源码入口，尚不另建卡片。

**1. 从 sample 取出会话、任务与环境配置（126–180）**

```python
metadata = getattr(sample, "metadata", None)
if not isinstance(metadata, dict):
    metadata = {}
    sample.metadata = metadata
...  # Clear previous error markers and initialize execute_cmds.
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
...  # Initialize lifecycle flags; enter the main try.
```

1. metadata 是本次任务携带的配置与记录字典，函数会直接更新它。
2. session_id 用来贯穿环境、Agent 会话和 Proxy 轨迹；instance_id 用来标识题目实例。两者不要混成同一个标识。
3. env_args 从 metadata 整理而来，下一段交给环境初始化。这一段还没有取得环境。
4. 主 try 开始后还会解析前后置命令、准备 backend_options，并在提供 sampling_seed 时补入代理配置。首轮只保留这些数据接下来用于注册和执行的关系。

| 需要回查时进入 | 读完返回哪里 |
| --- | --- |
| [paddock_env_args_from_metadata](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/runtime.py#L203) | 带着 env_args 回到下面的 paddock.init 调用 |

**2. 领取预热环境；本场景未命中，再调用 init（182–229）**

```python
proxy_client = get_proxy_client()
...  # Read prewarm_requested and start wait-time measurement.
handle = await claim_prewarm(session_id)
...  # Measure prewarm_wait.
if handle is not None:
    paddock = handle.paddock
    state = handle.state
    env_args = handle.env_args
    initialized = True
    ...  # Hit metrics and logs.
else:
    ...  # Miss metrics; renew session_id and update sample/metadata.
    paddock = get_paddock_from_env(allow_whitebox_mode=False)
    state = await maybe_await(
        paddock.init(
            session_id,
            metadata.get("env_type"),
            env_args,
        )
    )
    initialized = True
```

1. proxy_client 是访问 Proxy 服务的客户端，随后用于会话收尾和读取轨迹。
2. claim_prewarm 用 session_id 领取预热结果。命中时直接取得 paddock、state 和 env_args。
3. 本场景走 else：先更新会话标识，再取得 Paddock 对象，调用 init 得到 state。确定性会话标识会加上 `-miss`；其他情况清空后重新生成，后续调用都使用更新后的标识。
4. Paddock 是环境操作与交互协调对象；state 是初始化返回的访问状态，下一段注册 Agent 时还要带上它。
5. initialized=True 表示 init 已正常返回，供退出时判断是否安排回收。这里还没有执行题目。

| 需要回查时进入 | 读完返回哪里 |
| --- | --- |
| [get_paddock_from_env](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/runtime.py#L165) | 回到 222 行，用取得的 paddock 调用 init |
| BlackboxAgentPaddock.init：Step 004（原 001） 展开 | 接住 state，继续下面的 register_agent |

**3. 为环境配置 Agent，并登记执行所需的会话（232–255）**

```python
await maybe_await(
    paddock.register_agent(
        state,
        instance_id=instance_id,
        session_id=session_id,
        router_url=proxy_url(),
        blackbox_type=blackbox_type,
        backend_options=backend_options,
    )
)
await execute_blackbox_cmds_for_stage(
    paddock,
    state,
    metadata,
    schedule=execute_cmd_schedule,
    session_id=session_id,
    stage="before_agent",
)
register_session_context = getattr(
    proxy_client, "register_session_context", None
)
if callable(register_session_context):
    context_owned = True
    await maybe_await(register_session_context(session_id))
```

1. register_agent 接收前一段的 state，同时带入题目、会话、Agent 类型、后端设置和 Proxy 地址，为随后调用 Agent 准备会话。
2. before_agent 命令属于可配置的前置操作，没有配置时可以为空；实际解题调用在下一段。
3. Proxy 客户端支持 register_session_context 时，先设置 context_owned，再登记会话。这个标志使退出路径能够清理尚未正常收尾的上下文。
4. 到这里，环境状态、Agent 会话和代理上下文已经接好，下一步才把 sample.prompt 交入 Agent。

| 需要回查时进入 | 读完返回哪里 |
| --- | --- |
| [BlackboxAgentPaddock.register_agent](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/paddock.py#L153) | 回到前置命令及 Proxy 会话登记，随后进入 call_agent |

**4. 调用 Agent，等待本次执行，取得回答文本（256–291）**

```python
call_payload: Any = None
call_succeeded = False
try:
    call_payload = await maybe_await(
        paddock.call_agent(
            state,
            session_id=session_id,
            messages=_chat_messages_from_prompt(sample.prompt),
            metadata={"source": "dressage", **metadata},
        )
    )
    call_succeeded = True
except Exception as exc:
    ...  # Harvest selected early-stop cases or raise the failure.

if call_succeeded:
    agent_response = agent_response_text(call_payload)
    ...  # Check for failure encoded in the returned payload.
```

1. sample.prompt 整理为 messages，连同 state、session_id 和 metadata 交给 call_agent。
2. await 等待本次 Agent 调用完成。Agent 的多轮模型与工具交互发生在这段等待期间，generate 不在本页逐轮组织这些动作。
3. Agent 发出的模型请求经过代理；Proxy 在执行期间记录轨迹。下图只是职责边界，不是额外的源码调用列表。

   ```text
   ╔════════════════════════════════════════════════════╗
   ║ generate: await paddock.call_agent(...)             ║
   ║           -> call_payload -> agent_response         ║
   ╚════════════════════════════════════════════════════╝
          | delegated execution while awaiting
          v
   Agent <-> BlackboxServer LLM proxy <-> Dressage Proxy <-> SGLang
                                              |
                                              v
                                        trajectory data
   ```

4. 正常返回后，agent_response_text 从 call_payload 提取回答。此时尚未读取 Proxy 中的训练轨迹。
5. call_agent 返回说明这次调用结束，不等同于整个 Agent 进程退出或环境已释放。

| 需要回查时进入 | 读完返回哪里 |
| --- | --- |
| [BlackboxAgentPaddock.call_agent](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/paddock.py#L184) | 回到 259 行接住 call_payload，继续提取回答和下面的轨迹收集 |

**5. 收尾会话，读取轨迹，再转换并交回 Sample（293–349）**

```python
await execute_blackbox_cmds_for_stage(
    paddock,
    state,
    metadata,
    schedule=execute_cmd_schedule,
    session_id=session_id,
    stage="after_agent",
)
await proxy_client.finalize_session(
    session_id, instance_id=instance_id, label=getattr(sample, "label", None)
)
context_owned = False
trajectory_payload = await proxy_client.read_trajectory(
    trajectory_id=session_id,
    instance_id=instance_id,
    drain=True,
)
...  # Write optional trajectory artifacts; log write failures.
segments = trajectory_payload.get("data") or []
base_metadata_for_logs = dict(metadata)
result = multi_segment.expand_segments_to_samples(
    sample,
    segments,
    args=args,
    agent_response=agent_response,
    session_id=session_id,
    instance_id=instance_id,
)
...  # Write optional sample artifacts; log write failures.
return result
```

1. 先执行 after_agent 后置命令；它和第 3 段的前置命令位于 Agent 调用两侧。
2. finalize_session 请求 Proxy 收尾本会话。成功后将 context_owned=False，正常退出时无需再丢弃未完成的上下文。
3. read_trajectory 按本次 session_id 与 instance_id 读取轨迹；本次调用保留 drain=True。
4. 从 trajectory_payload 的 data 字段取出 segments。这一份数据来自 Proxy，不是把回答文本直接当成轨迹。
5. expand_segments_to_samples 接收原 sample、segments 和 agent_response 等信息，得到 result。分段样本会保留共同的原轨迹归属；本轮只读输入输出，分段算法与奖励广播留待后续。
6. return result 走正常返回路径；Python 会先执行下面的 finally，然后才把结果交回 Slime。Slime 仍可能为需要 reward 的样本调用评分路径；不是到这里就完成训练更新。

| 需要回查时进入 | 读完返回哪里 |
| --- | --- |
| [ProxyClient.finalize_session](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/proxy_client.py#L64) / [read_trajectory](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/proxy_client.py#L115) | 回到 305 行接住 trajectory_payload，提取 segments |
| [expand_segments_to_samples](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/multi_segment.py#L118) | 回到 324 行接住 result，沿返回路径进入 finally |

**6. 退出时安排环境回收（389–412）**

```python
finally:
    ...  # Preserve the active cancellation error.
    try:
        if context_owned:
            try:
                await _discard_session_context(
                    proxy_client,
                    session_id=session_id,
                    metadata=metadata,
                )
            except asyncio.CancelledError:
                if original_cancelled_error is None:
                    raise
    finally:
        if initialized and paddock is not None:
            schedule_terminate_paddock(
                paddock,
                session_id=session_id,
                env_args=env_args,
            )
```

1. 本场景 finalize_session 已成功，context_owned=False，因此跳过上下文丢弃操作。
2. 初始化已成功且 paddock 存在，调用 schedule_terminate_paddock 安排后台清理。
3. 本函数没有在这里 await 远端环境清理完成；返回 Sample 和资源实际释放可以发生在不同时刻。
4. 读完回到 Slime 的 custom_generate_func 调用处，接住 Sample 列表，再继续外层处理。

| 需要回查时进入 | 读完返回哪里 |
| --- | --- |
| [schedule_terminate_paddock](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/lifecycle.py#L175) | 返回 generate 的 finally，随后完成本次返回 |

</details>

{{< reading-card-navigation >}}
