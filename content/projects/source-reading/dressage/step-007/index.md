---
title: "007 · Agent 执行后怎样取得 Proxy 轨迹"
weight: 8
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

**接住已经结束的 Agent 调用，弄清后置命令、Proxy 会话收尾和轨迹读取怎样依次交接。**

1. 区分 Agent 的 call_payload 与 Proxy 保存的 trajectory_payload。
2. 看清两个 Proxy HTTP 请求各自交出什么，以及 session_id 如何关联它们。
3. 知道 drain=True 影响哪份记录，不将它理解为重新运行 Agent。

### 2. 指挥官、入口与停止位置

指挥官仍是 [blackbox_dispatch.generate:293–309](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L293)。先从 after_agent 的调用位置接续；命令执行机制复用 Step 005，首个新的主要入口是 [ProxyClient.finalize_session](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/proxy_client.py#L64)。

进入时应已有 Paddock、state、会话/任务标识、命令计划，以及 Step 006 交回的调用结果。这里描述入口条件，不表示已经完成本步阅读。

**停止在 generate:309：trajectory_payload 已取得，尚未进入轨迹日志与 Sample 转换。** 本轮选成功调用、正常会话收尾和按 trajectory_id 读取的路径。服务端 session 缺失、空轨迹及收尾失败只定位出口；完整恢复留到 Step 009。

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

    # Step 007（本步）：执行后置命令，给 Proxy 会话收尾并取得轨迹。
    await execute_blackbox_cmds_for_stage(...)  # after_agent
    await proxy_client.finalize_session(...)
    context_owned = False
    trajectory_payload = await proxy_client.read_trajectory(...)

    # Step 008：从轨迹中取段，形成 Sample 列表。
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

```text
Dressage generate                  沙箱 BlackboxServer              Dressage Proxy
       │                                  │                               │
       ├── 执行 after_agent 命令 ────────▶│ 运行 shell                    │
       │◀── 命令结果 ─────────────────────┤                               │
       │    hook 将摘要写入 sample.metadata；有下一条命令就继续           │
       │                                  │                               │
       ├── POST /session/finalize ───────────────────────────────────────▶│
       │                                  │           用已有 StepRecord 分段、构造并发布轨迹
       │◀── 收尾摘要 ─────────────────────────────────────────────────────┤
       │    context_owned = False         │                               │
       ├── POST /trajectory/read，drain=True ────────────────────────────▶│
       │◀── 完整回复，其中 data 为轨迹段列表 ─────────────────────────────┤
       ▼
trajectory_payload 接住回复；Step 007 到此结束
```

**调用骨架 · 从 Agent 执行结束到取回轨迹**

以下跟随正常路径。方括号沿用下方阅读表的编号；`←` 标出调用结果回到哪一层，`◆` 连接轨迹存储的写入与读取。

```text
generate                                                blackbox_dispatch.py:293–309
├─ [1] await execute_blackbox_cmds_for_stage(..., stage="after_agent")
│      有配置时逐条执行，将每条命令的摘要写入 sample.metadata["execute_cmds"]
```

<details>
<summary>[2–11] 一条后置命令怎样进入沙箱，结果又怎样回到 hook？</summary>

```text
│  [2] _execute_blackbox_cmd(...)                         # 当前这一条命令
│  └─ [3] BlackboxAgentPaddock.execute_cmd(...)           # 用已有 state 定位沙箱
│     └─ [4] BlackboxServerClient.execute_cmd(...)
│        └─ HTTP POST /v1/sessions/{session_id}/execute_cmd
│           ──▶ [5] api.sessions.execute_cmd
│               └─ [6] BlackboxServer.execute_cmd(...)
│                  └─ [7] execute_shell_command(...)
│                         ← ExecuteCmdResult：输出、退出码和超时标记
│                  [8] 用 result 构造 ExecuteCmdResponse，交回路由
│               [9] 路由补 request_id，经 HTTP 返回响应
│        ◀── 客户端检查 HTTP 状态，解析 response.json()
│     ← [10] 结果字典经 Paddock 返回，_execute_blackbox_cmd 用 cmd_result 接住
│  [11] 整理当前命令的摘要，追加到 metadata["execute_cmds"]
│       ← 回到阶段循环，继续处理下一条命令
```

回查这次往返时，从 [_execute_blackbox_cmd](#card-_execute_blackbox_cmd) 进入 [BlackboxServerClient.execute_cmd](#card-blackboxserverclient-execute_cmd)，沿 HTTP 到 [api.sessions.execute_cmd](#card-execute_cmd)，再看 [execute_shell_command](#card-execute_shell_command) 的返回。客户端取得 HTTP 响应后，hook 还会检查必需命令的执行结果。

</details>

```text
│  ← [12] 全部命令处理完，回到 generate；没有配置命令时直接继续
│
├─ [13] await ProxyClient.finalize_session(...)
│  └─ HTTP → [14] create_app.finalize_session
│     │  输入 [15–16]：已有 Session，其中 steps 保存 Step 006 留下的 StepRecord
│     ├─ [17] _split_session_into_lineage_segments(session)
│     │       ← 按 lineage 归属和边界分好的段，交回 finalize_session
│     ├─ [18] 对每段调用 _build_tito_lineage_segment_record(...)
│     │       ← 含 token、logprob、loss mask 与归属信息的段记录，加入 records
│     └─ [19] trajectory_store.write_many(records)        ◆ 写入轨迹存储
│             然后移除活跃会话并清理其模型路由上下文
│  ← 收尾摘要经 ProxyClient 返回；generate 继续执行
│
├─ [20] context_owned = False                            # 会话上下文已正常收尾
│
└─ [21] trajectory_payload = await proxy_client.read_trajectory(..., drain=True)
   └─ HTTP → [22] create_app.trajectory_read
      └─ trajectory_store.pop_trajectory(...)             ◆ 取出并移除匹配的记录
         ← data：轨迹段列表
   ← [23] 完整读取回复回到 generate，由 trajectory_payload 接住
```

读 TITO 这条线时，先看输入 [Session](#card-session) 中的 [StepRecord](#card-steprecord)，再从 [_split_session_into_lineage_segments](#card-_split_session_into_lineage_segments) 跟到 [_build_tito_lineage_segment_record](#card-create_app-_build_tito_lineage_segment_record)。这两张类卡分别解释会话和单次模型生成记录；实际调用与返回从 [17] 开始。读到 [23] 时，`trajectory_payload["data"]` 是轨迹段列表，Step 008 才将各段转换为 Sample。

<details>
<summary>源码对照：generate 的三次调用与读取参数</summary>

```python
await execute_blackbox_cmds_for_stage(..., stage="after_agent")
await proxy_client.finalize_session(...)
context_owned = False  # 记录本次会话上下文的清理责任变化。
trajectory_payload = await proxy_client.read_trajectory(
    trajectory_id=session_id,
    instance_id=instance_id,
    drain=True,
)
```

</details>

**本步已首轮收束：** 从服务端 trajectory_read 回复，经客户端 response.json() 返回 generate 的 trajectory_payload。当前复习入口为 任务链路总结；下面保留实际读过的路径，pop_trajectory 内部仍未逐段阅读。

**停止位置与下一步边界：** generate:305–309 接住整个回复字典，其中 data 是轨迹段列表。转换成 Slime Sample 属于 Step 008，尚未展开。

**上方图表达执行关系，下表数字只表示阅读顺序。** 返回同一函数的不同位置单列一行，仍使用原函数卡；源码导航或候选入口不表示已经阅读。

| 阅读顺序与入口 | 从哪里进入 | 读到哪里停、返回哪里 |
| --- | --- | --- |
| 1. after_agent 阶段命令执行 | [generate:293 的本步片段](#card-generate) → [execute_blackbox_cmds_for_stage](#card-execute_blackbox_cmds_for_stage) | 看 stage 怎样选择命令；从循环中的 await 进入下一行 |
| 2. _execute_blackbox_cmd：发送一条命令 | 外层传入一个 command → [本函数第 1 段](#card-_execute_blackbox_cmd) | getattr 取得当前 Paddock 的方法；从 execute_cmd 调用处进入下一行，记住返回值由 cmd_result 接住 |
| 3. BlackboxAgentPaddock.execute_cmd | 直接调用：[本步函数卡](#card-blackboxagentpaddock-execute_cmd) | 解析 state、查找 lease/endpoint，再委派客户端；下一行进入客户端 |
| 4. BlackboxServerClient.execute_cmd | Paddock 的委派 → [本步函数卡](#card-blackboxserverclient-execute_cmd) | 看请求正文和 POST 地址；本轮沿 HTTP 进入下一行的服务端路由，返回后再接 HTTP 检查与 JSON 解析 |
| 5. api.sessions.execute_cmd | 跨 HTTP：客户端 POST → [服务端路由卡](#card-execute_cmd) | 取得 server，在 request_scope 内委派执行；从调用处进入下一行 |
| 6. BlackboxServer.execute_cmd | 路由的 await → [本步函数卡](#card-blackboxserver-execute_cmd) | 会话检查后，从锁内 execute_shell_command 进入下一行；记住返回值由 result 接住 |
| 7. execute_shell_command：结果返回段 | BlackboxServer.execute_cmd 的委派 → [本函数卡](#card-execute_shell_command) | 已看启动、等待和结果返回；移除进程登记、解码输出并构造 ExecuteCmdResult，返回下一行调用方的 result |
| 8. 返回 BlackboxServer.execute_cmd | shell 函数返回 ExecuteCmdResult → result 接住 | 更新会话时间，展开 result 字段构造 ExecuteCmdResponse，退出会话锁，再返回下一行的路由 |
| 9. 返回服务端路由，再跨 HTTP 返回客户端 | 路由的 response 接住结果，补 request_id 并返回；客户端 post 接住 HTTP 响应 | 回到客户端 execute_cmd 的 raise_for_status 与 response.json()；接着才逐层返回 Paddock 和上层 hook |
| 10. 返回 Paddock，再返回上层 hook | 客户端返回字典 → Paddock 的 return await → [_execute_blackbox_cmd 的 cmd_result](#card-_execute_blackbox_cmd) | 接清命令结果到达哪个变量；Paddock 不追加 metadata，也不决定 required 失败策略 |
| 11. 返回 _execute_blackbox_cmd：记录结果 | 返回已有[函数卡：整理结果并记录](#card-_execute_blackbox_cmd) | 结果记录已回看；用户选择首轮略过 required 失败分支，按正常路径返回，不重读中间返回层 |
| 12. 返回阶段循环，再返回 generate | 单条处理正常返回 → execute_blackbox_cmds_for_stage 的 for 循环 | 下一条命令才开始；全部处理结束后回到 generate:301，必需命令失败时则中止正常路径 |
| 13. ProxyClient.finalize_session | generate:301 → [本步函数卡](#card-proxyclient-finalize_session) | 看会话标识和可选资料怎样发往 Dressage Proxy，响应为收尾摘要；generate 未保存该字典，正常返回后到 context_owned。若要解释收尾内部，再进入下一行服务端 |
| 14. Proxy 服务端 finalize_session | 跨 HTTP：[本步函数卡](#card-create_app-finalize_session) | 已简读收尾编排；在分段调用处暂时回查输入，按下方顺序看 StepRecord、Session，再返回分段和构建；API 采集链暂不展开，完成后回到发布和回复 |
| 15. 回查数据：StepRecord | 从 finalize 的 session.steps → [本步类卡](#card-steprecord) | 已接触一条模型生成记录的格式；字段详见类卡，随后用 Session 接清这些记录的归属，不重读 API 采集链 |
| 16. 回查分段输入：Session | 从分段函数参数回查 [Session 类卡](#card-session) | 先在类卡中看 get_session 如何按 ID 查回原对象，再看 Session 的 steps、lineages 和归属关系；看清输入后回到下一行分段函数 |
| 17. _split_session_into_lineage_segments | 从类卡回到 finalize 的分段调用 → [本步函数卡](#card-_split_session_into_lineage_segments) | 按路径筛选 StepRecord，再按边界保存各段；局部 flush_segment 就地理解，返回 lineage_segments 后再看下一行构建器 |
| 18. _build_tito_lineage_segment_record：结果组装段 | 分段函数返回 finalize 的循环 → [本步函数卡](#card-create_app-_build_tito_lineage_segment_record) | 接着看 extra_info、logprob 对齐和 record 字典；返回 finalize 的 records.append，版本及专家路由细节暂略 |
| 19. 返回 Proxy 服务端 finalize_session 第 3–4 段 | 构建器返回 records.append → [第 14 项同一张服务端卡：第 3 段起](#card-create_app-finalize_session) | 本批 records 齐备后 write_many 发布；结束活跃会话、清理上下文、回复摘要，经客户端返回下一行 generate。timeline 视图和 store 内部先按接口理解 |
| 20. 返回 generate 的 context_owned | generate:304 | 说明标记为何在 finalize 正常返回后更新；不将该赋值理解为删除沙箱 |
| 21. ProxyClient.read_trajectory | generate:305 → [本步函数卡](#card-proxyclient-read_trajectory) | 看当前 trajectory_id=session_id、instance_id、drain=True 怎样组成请求，返回整个字典给 trajectory_payload；按需进入下一行路由确认读取/移除 |
| 22. Proxy 服务端 trajectory_read | 客户端 POST /trajectory/read → [本步函数卡](#card-create_app-trajectory_read) | 解析轨迹 ID 和 drain，当前委派 pop_trajectory 取出并移除；回复 data 等字段后，经客户端返回下一行 generate。存储方法先按合同理解 |
| **23. 返回 generate · 本步停止位置** | 客户端将正文返回给 trajectory_payload | 定位 data、success、drained 等本次返回字段；到 309 行停，下一个范围才处理 segments |

本步不展开全部 TITO/上下文压缩、模型协议或轨迹落盘格式。只有记录来路阻碍本次交接时，才回查一层必要函数。

{{< step-reading-panes stage="Step 007（本步）" tables="0" flow="dressage/topics/01-native-agent-rollout/steps/step-007-proxy-finalization-and-trajectory" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-generate"><code>generate</code></summary>

`dressage/rollout/generate/blackbox_dispatch.py`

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
<summary id="card-execute_blackbox_cmds_for_stage"><code>execute_blackbox_cmds_for_stage</code></summary>

`dressage/paddock/blackbox/execute_hooks.py`

**使用场合**　本次 Agent 已经返回，generate 调用该函数执行 after_agent 阶段。

**具体内容**　检查阶段名，取得该阶段的命令，逐条 await 执行；下层保留执行结果并处理 required 失败。

**本场景的输入与输出**

输入是前面已准备的命令计划与同一个沙箱访问资料。当前阶段名改为 after_agent；具体命令取决于配置，函数不会自行决定安装或收集什么。正常隐式返回 None，随后 generate 进入 finalize_session。

调用方传入 stage="after_agent"；schedule.get(stage, ()) 就从计划中取这一组命令。没有配置该阶段时得到空元组，不进入循环。返回后外层才处理下一条。

完整函数如下，仅增加注释：

```python
async def execute_blackbox_cmds_for_stage(
    paddock: Any,
    state: Any,
    metadata: dict[str, Any],
    *,
    schedule: BlackboxExecuteCmdSchedule,
    session_id: str,
    stage: str,
) -> None:
    if stage not in _ALLOWED_STAGE_SET:
        raise ValueError(f"unsupported execute_cmd stage: {stage}")

    for command in schedule.get(stage, ()):  # 当前取 after_agent；没有就不进入循环。
        await _execute_blackbox_cmd(
            paddock,
            state,
            metadata,
            session_id=session_id,
            command=command,
        )
```

required 命令失败时，下层会抛异常，正常路径不会进入后面的 finalize；可选失败则记录后继续。前序已有执行辅助函数的说明，本轮只回顾调用阶段，不重新展开内部。

**使用场合**　generate 已完成 Agent 注册，调用本函数执行 before_agent。Agent 返回后也会以 after_agent 调用同一函数。

**具体内容**　检查阶段名，在 schedule 中取出命令，逐条 await 执行辅助函数。

**沿代码看本次执行**

以下是完整函数，只添加说明。输入沿用本次任务已经取得的 paddock/state、会话 ID、metadata 和解析后的命令计划；当前 stage 为 before_agent。

当前位置需要区分：注册成功说明 BlackboxServer 已准备好运行所选 Agent 的配置，具体题目还要等后面的 call_agent(messages=...) 才提交。CLI 的安装由此前环境准备负责；这里执行的是已配置的前置命令。

```python
async def execute_blackbox_cmds_for_stage(
    paddock: Any,
    state: Any,
    metadata: dict[str, Any],
    *,
    schedule: BlackboxExecuteCmdSchedule,
    session_id: str,
    stage: str,
) -> None:
    # 当前支持 before_agent 和 after_agent；名字不合法则报错。
    if stage not in _ALLOWED_STAGE_SET:
        raise ValueError(f"unsupported execute_cmd stage: {stage}")

    # 本次只取 before_agent；没有命令就直接结束。
    for command in schedule.get(stage, ()):
        # 一条完成后再执行下一条，不在这里并行派发。
        await _execute_blackbox_cmd(
            paddock,
            state,
            metadata,
            session_id=session_id,
            command=command,
        )
    # 正常隐式返回 None；执行记录由下层追加到 metadata。
```

下层调用现有 `paddock.execute_cmd`，在本次沙箱内执行命令，并把输出/错误摘要追加到 `metadata["execute_cmds"]`。例如命令计划要求创建任务文件，此处才会真正执行；本函数不自行决定需要安装哪些依赖。

必须成功的命令失败时，下层抛出异常，后续流程不会继续到 Agent 执行；可选命令失败则保留记录并继续。这是已有辅助函数的行为，不是上面 for 循环自动具有的规则。

**本次返回位置：** generate:250，取得 `proxy_client.register_session_context`。当前函数返回 None，调用方不接收新的环境对象。

**下一小段读哪些辅助函数**

| 入口 | 当前建议深度 |
| --- | --- |
| _execute_blackbox_cmd | 当前下钻：向已有沙箱发命令、记录结果、按 required 判断是否中止 |
| `_execute_cmd_result_summary`、`_execute_cmd_failed` | 随调用看用途即可：整理输出摘要，以及依据退出码和超时判断失败 |
| `_empty_schedule`、`_parse_command` | 属于此前解析计划阶段，不是本次执行阶段要顺序重读的函数 |
| 文本截断、异常摘要、JSON 转换辅助函数 | 先按格式整理工具理解，不继续下钻 |

</details>

<details>
<summary id="card-_execute_blackbox_cmd"><code>_execute_blackbox_cmd</code></summary>

`dressage/paddock/blackbox/execute_hooks.py`

**使用场合**　当前位于 Agent 调用返回之后。外层从 after_agent 计划中取出一条 BlackboxExecuteCmd，连同已有的 paddock/state、会话 ID 和 metadata 传进来。这里执行的是配置中指定的后置动作。

**具体内容**　取出 command.cmd，通过 Paddock 把命令交给沙箱内的 BlackboxServer 执行；接住结果或异常，写入 metadata；必须成功的命令失败时中止后续流程。例如配置了 `mkdir -p /tmp/task-input`，就是在沙箱里创建这个目录。此命令只是用途示意，实际内容取自本次命令计划。

**本场景的输入与输出：沿正常路径读三步**

当前是 after_agent。paddock/state 指向已经准备好的环境，command 是解析计划时得到的一条命令记录，不是整个计划。它携带 cmd、timeout、required 等信息。

正常返回值是 **None**；命令的结果保存在传入的 metadata 中。下面三段是原函数正常路径节选；完整函数与异常分支保留在后面。

**1. 发出这一条命令，等待结果（161–173）**

这里没有根据 command 重新选择执行实现。getattr 只是从当前 paddock 对象上取得 execute_cmd，保存到同名局部变量；找不到则返回 None，随后报错。当前对象是 BlackboxAgentPaddock，实际取得的是它的 execute_cmd 方法。换一个 command 只改变传入的命令内容，不会因此换掉这个方法。

外层 _execute_blackbox_cmd 负责一条配置命令的调用、记录与失败处理；BlackboxAgentPaddock.execute_cmd 负责依据 state 找到已有沙箱入口，再委派客户端执行。两者是上下层分工，不是两种命令计划。

```python
# execute_cmd 是局部变量，指向当前 paddock.execute_cmd 这个绑定方法。
# 它将指定命令交给已有沙箱执行，不调用 Claude/Codex 来决定操作。
execute_cmd = getattr(paddock, "execute_cmd", None)
if execute_cmd is None:
    raise TypeError(f"{type(paddock).__name__} does not implement execute_cmd")

# 原函数在 try 中执行以下调用。
cmd_result = await maybe_await(
    execute_cmd(
        state,                         # 在哪个已有环境执行。
        session_id=session_id,         # 属于本次哪个会话。
        cmd=command.cmd,               # 真正要执行的命令字符串。
        timeout=command.timeout,       # 这条命令的超时参数。
    )
)
```

本轮单独阅读：BlackboxAgentPaddock.execute_cmd 函数卡。读完回到这里接住 cmd_result。

这次调用的去向是：

1. 当前 paddock 是 BlackboxAgentPaddock，局部变量 execute_cmd 指向它的 execute_cmd 方法。
2. Paddock 根据 state 找到已有沙箱的 endpoint，交给 BlackboxServerClient。
3. 客户端向该沙箱的 `POST /v1/sessions/{session_id}/execute_cmd` 发送命令，接收服务端回复。本函数等待这次调用返回，再处理 cmd_result。

因此，命令执行目标在沙箱里；本函数本身承担调用与结果处理。客户端请求依据见 [BlackboxServerClient.execute_cmd:236](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/client.py#L236)。

**这里由谁执行命令？** 当前路径最终使用沙箱内的 /bin/sh，不根据 Agent 类型选择 Claude 或 Codex。服务端 execute_cmd 委派给 execute_shell_command，启动处的关键参数为：

```python
proc = await asyncio.create_subprocess_exec(
    "/bin/sh",
    "-lc",
    cmd,
    # 此处省略 cwd、env、输出管道等参数。
)
```

command.cmd 是事先配置的命令字符串；例如仓库测试的 after_agent 命令是 "echo after"。Shell 解析并执行这条命令，不需要模型把自然语言翻译成脚本。命令可以调用某个脚本，也可以只是单条 shell 操作；只有配置本身显式写了 claude/codex 命令，才会由 Shell 启动对应程序。

call_agent 是把题目交给已选 Agent；execute_cmd 是把明确的命令交给环境。源码依据：[服务端委派](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/core/server.py#L867)、[execute_shell_command](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/core/command.py#L21)、[测试配置示意](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/tests/test_blackbox_dispatch.py#L593)。本轮只据此澄清执行者，没有继续展开这些函数的内部机制或运行命令。

`cmd_result` 是该接口返回的命令结果。即使请求正常返回，命令仍可能具有非零退出码或超时标记；第 3 步才据此决定是否中止。

**2. 整理结果，并追加到本次 metadata（203–212）**

**当前阅读位置：已回到 `_execute_blackbox_cmd`，`cmd_result` 接住了下层返回的命令结果。**

```python
# 1. 整理结果：转成可记录的形式，并按配置限制 stdout/stderr 长度。
result_summary = _execute_cmd_result_summary(cmd_result, stdout_limit=command.stdout_limit)

# 2. 把“执行了什么命令”和“执行结果”放进同一条记录。
record = {
    "stage": command.stage,
    "name": command.name,
    "cmd": command.cmd,
    "timeout": command.timeout,
    "required": command.required,
    "cmd_result": result_summary,  # 此处保存的是整理后的结果。
}

# 3. 没有列表就建一个，再追加本条记录；不会覆盖之前的命令记录。
metadata.setdefault("execute_cmds", []).append(record)
```

`result_summary` 是整理后的结果字典，不是模型生成的文字摘要。`record` 再加上命令与阶段信息，成为 `metadata["execute_cmds"]` 列表中的一项。

到这里已经完成记录。下一段仍在本函数里：根据 `required` 和执行结果判断是否中止后续流程；先记录，再判断。

**返回与按需回查**

| 位置 | 本轮边界 |
| --- | --- |
| [BlackboxAgentPaddock.execute_cmd:203](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/paddock.py#L203) | 先确认它将已有 state 对应到 endpoint，再委派客户端；不继续展开完整 HTTP/进程链 |
| [_execute_cmd_result_summary:222](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/execute_hooks.py#L222) | 按结果整理工具理解，不另建卡 |
| 返回外层循环 | 本条返回 None 后执行下一条；全部结束才返回 generate |

</details>

<details>
<summary id="card-blackboxagentpaddock-execute_cmd"><code>BlackboxAgentPaddock.execute_cmd</code></summary>

[`dressage/paddock/blackbox/paddock.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/paddock.py#L203)

**使用场合**　当前 after_agent 阶段已经取出一条配置命令，需要在已有沙箱中执行。

**具体内容**　解析 state，利用保存的 lease 找到服务入口，把 session_id、cmd 和 timeout 交给客户端；等待并原样返回结果字典。

**本场景的输入与输出**

输入是已有环境的 state、本次 session_id、一条命令字符串和超时参数。例如 `cmd="echo after"`；不是题目文本，也不是整个 schedule。

下面保留完整函数，只添加中文注释：

```python
async def execute_cmd(
    self,
    state: SandboxState | str,
    *,
    session_id: str,
    cmd: str,
    timeout: float | None = None,
) -> dict[str, Any]:
    # 接受已有 state；如果传入标识字符串，则查回保存的 state。
    state = self._resolve_state(state)
    # 找到已有沙箱的服务入口，再交给客户端发送命令。
    # await 等待结果，return 原样交回上层的 cmd_result。
    return await self._client.execute_cmd(
        self._endpoint_for_state(state, self._leases.get(state.trajectory_id)),
        session_id=session_id,
        cmd=cmd,
        timeout=timeout,
    )
```

这里只需分清三件事：

1. **在哪执行**：state → lease → endpoint，定位已有沙箱内的 BlackboxServer。
2. **执行什么**：cmd 原样传下去；客户端发送到 `POST /v1/sessions/{session_id}/execute_cmd`。
3. **交回什么**：结果字典，包含 stdout、stderr、returncode、timed_out，以及命令、耗时、时间和请求/会话标识等信息。当前方法不整理这些字段，也不追加 metadata。

下游执行者已核对为 `/bin/sh -lc cmd`。例如 `echo after` 由 shell 执行；只有命令本身显式调用 claude/codex，才会启动这些程序。这不是按 Agent 类型自动选择执行器，也没有自然语言转脚本步骤。

读完返回 _execute_blackbox_cmd：此时拿到了 cmd_result。怎样记录结果、判断失败，留在调用方逐段阅读。

</details>

<details>
<summary id="card-blackboxserverclient-execute_cmd"><code>BlackboxServerClient.execute_cmd</code></summary>

[`dressage/paddock/blackbox/client.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/client.py#L236)

**使用场合**　Paddock 已根据 state 找到 endpoint，需要把 after_agent 的一条命令发送到该沙箱。

**具体内容**　检查并整理 cmd/timeout 为请求正文，向指定会话的 execute_cmd 接口发送 POST；检查 HTTP 状态，将响应正文解析为字典返回。

**本场景的输入与输出**

下面是完整函数，仅添加中文注释；当前只读三个动作。

```python
async def execute_cmd(
    self,
    endpoint: SandboxEndpoint,
    *,
    session_id: str,
    cmd: str,
    timeout: float | None = None,
) -> dict[str, Any]:
    # 1. 检查并整理命令与超时；payload 就是将要发送的请求正文。
    payload = build_execute_cmd_payload(cmd=cmd, timeout=timeout)
    # 2. 把命令发往当前沙箱内服务的指定会话，并等待 HTTP 回复。
    response = await self._client.post(
        f"{endpoint.url.rstrip('/')}/v1/sessions/{session_id}/execute_cmd",
        json=payload,
        headers=endpoint.headers,
    )
    # 3. 检查 HTTP 状态，再将回复正文解析为字典返回。
    response.raise_for_status()
    return response.json()
```

1. **整理正文**：辅助函数检查命令是非空单行字符串，去掉首尾空白；timeout 必须是正数或 None。这里仅生成 `{"cmd": ..., "timeout": ...}`，不生成脚本、不执行命令。辅助函数先按这项职责理解，不另下钻。
2. **发送请求**：endpoint.url 定位沙箱内的 BlackboxServer；session_id 放进 URL 路径，标识该服务中的会话；endpoint.headers 随请求带上。地址不是 Dressage Proxy 的模型地址。
3. **交回结果**：response 是 HTTP 响应对象，response.json() 才是交回上层的字典。HTTP 错误会抛出；正常收到回复仍需查看 returncode/timed_out 才知道命令是否成功。

**这里的 `_client.post` 要下钻吗？** `BlackboxServerClient.__init__`（client.py:44）接受外部传入的 `httpx.AsyncClient`，否则自行创建。这里的 `_client.post` 是 HTTPX 库的异步 HTTP 方法；当前只需知道它把 json 正文和 headers 发往 URL，等待并返回 HTTP 响应，无需追入 HTTPX 的连接池和网络传输实现。

若接下来的问题是“沙箱收到命令后怎么执行”，建议沿 POST 路径找到 `blackbox_server/api/sessions.py:80` 的 `execute_cmd` 路由。它是跨 HTTP 的接收入口，不是 `_client.post` 在本地直接调用的 Python 函数。此处仅推荐，尚未开始服务端函数阅读。

用一组教学值对齐发送内容（未实际发送）：

```python
# 输入：endpoint.url="https://sandbox-a.example/"
#       session_id="run-a", cmd="echo after", timeout=30
# POST https://sandbox-a.example/v1/sessions/run-a/execute_cmd
payload = {"cmd": "echo after", "timeout": 30.0}
# 请求头取自 endpoint.headers。
```

输出是服务端返回的 JSON 字典。契约字段包括：cmd、stdout、stderr、returncode、timed_out、duration_seconds、started_at、finished_at，以及 request_id、session_id、instance_id。这里不编造实际输出、时间或标识值。

```python
# 返回关系示意，并非连续可执行代码。
BlackboxServerClient.execute_cmd  # response.json() 返回结果字典
  -> BlackboxAgentPaddock.execute_cmd  # 原样返回
  -> _execute_blackbox_cmd  # cmd_result 接住字典
# 下一段才整理记录与判断 required 命令是否失败。
```

这个接口的服务端等待 shell 命令结果后回复；当前方法没有 Step 006 中的先提交、再轮询 turn 的逻辑，也没有调用 _post_agent_with_retry。

</details>

<details>
<summary id="card-execute_cmd"><code>execute_cmd</code></summary>

[`blackbox_server/api/sessions.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/api/sessions.py#L80)

**使用场合**　客户端向沙箱的 POST /v1/sessions/{session_id}/execute_cmd 发来一条命令。

**具体内容**　取得应用中的 server，在 request_scope 内调用其 execute_cmd；等待返回，补上 request_id，交回响应对象。

**本场景的输入与输出**

输入：URL 中的 session_id、HTTP 请求对象 request，以及正文解析得到的 ExecuteCmdRequest（payload）。payload 携带 cmd 和 timeout；request 用来取得应用中的 server 与本次 request_id。

完整函数，仅增加中文注释：

```python
@router.post("/v1/sessions/{session_id}/execute_cmd", response_model=ExecuteCmdResponse)
async def execute_cmd(session_id: str, request: Request, payload: ExecuteCmdRequest) -> ExecuteCmdResponse:
    # 1. 取得应用启动时保存的服务端对象，不在这里新建沙箱。
    server = request.app.state.server
    # 2. 进入请求生命周期管理，交给真正的命令执行逻辑并等待结果。
    async with server.request_scope():
        response = await server.execute_cmd(session_id, payload)
    # 3. 补上这次 HTTP 请求的标识，返回结果。
    response.request_id = request.state.request_id
    return response
```

输出：ExecuteCmdResponse 对象，由 Web 框架序列化为 HTTP 响应。客户端随后检查状态并调用 response.json()，获得命令结果字典。

当前只需识别两个同名函数：

request_scope 是服务端请求生命周期管理，先复用已有认识；它不是命令执行器。

本轮已接续 BlackboxServer.execute_cmd 函数卡。若继续下钻，返回时须接回这里的 response 赋值，再补 request_id、返回 HTTP，最后回到客户端。

</details>

<details>
<summary id="card-blackboxserver-execute_cmd"><code>BlackboxServer.execute_cmd</code></summary>

[`blackbox_server/core/server.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/core/server.py#L815)

**使用场合**　沙箱内 HTTP 路由已收到命令请求，传入 session_id 与 ExecuteCmdRequest。当前场景是 Agent 调用结束后的 after_agent 命令。

**具体内容**　检查服务端状态、命令和会话绑定，找到会话及其锁；在锁内确认允许执行，等待 shell 命令结果；更新会话时间并封装响应。

**本场景的输入与输出**

这里的参数 request 就是路由传来的 payload：一个 ExecuteCmdRequest 对象，包含 cmd 和 timeout；它不是路由中的 HTTP Request 对象。输入示例为 session_id="run-a"、cmd="echo after"、timeout=30；仅示意，未实际执行。

输出是 ExecuteCmdResponse，包含命令、stdout/stderr、退出码、超时标记、耗时与起止时间，以及 session_id、instance_id、request_id。当前 request_id 暂置空，回到路由后才填入本次 HTTP 请求标识。

**1. 找到会话，确认可以执行（815–864）**

正常路径教学节选；错误响应的完整写法见文末。

```python
self._ensure_state_ready_for_messages()  # 检查服务端是否处于可处理请求的状态。
self._validate_identifier("session_id", session_id)
cmd, timeout = self._validate_execute_cmd_request(request)  # 提取命令与实际超时。

assert self._binding_context is not None
bound_session_id = self._require_bound_session_match(session_id)  # 必须匹配已绑定会话。
# 原代码在绑定缺失时抛错。
session = await self._session_store.get(bound_session_id)  # 找到会话记录。
session_lock = await self._session_store.get_lock(bound_session_id)  # 找到该会话的锁。
# 原代码在会话或锁不存在时抛错。

async with session_lock:
    ...  # 检查会话状态与活跃 turn；执行和结果封装也都在这个锁内。
```

- timeout 未提供时，使用服务端 execute_cmd_timeout 配置。这里已经得到后续执行使用的具体值。
- 锁内拒绝 ABORTED 会话、通常拒绝 DESYNCED 会话，并拒绝存在活跃 turn 的会话，避免在不允许的阶段执行命令。
- DESYNCED 有专门允许后置收集命令的例外，不能概括为一律拒绝；具体失败类型暂不展开。
- 锁从检查持续持有到命令执行和响应构造结束，不是检查完立即释放。只对使用同一锁的代码提供互斥。

**2. 执行指定命令并等待结果（866–873）**

以下代码位于上面的 session_lock 内，并由 try/except 包裹：

```python
result = await execute_shell_command(
    cmd,  # 已经写好的 shell 命令。
    timeout=timeout,
    # 启动后保存进程对象，使服务端能够找到正在运行的命令进程。
    on_process_start=lambda proc: self._set_active_cmd_process(session_id, proc),
    # 结束时移除这份活跃进程登记。
    on_process_end=lambda proc: self._clear_active_cmd_process(session_id, proc),
)
```

execute_shell_command 才负责启动 `/bin/sh -lc cmd`、收集输出和等待退出。本轮继续进入 execute_shell_command 启动段，后续等待和收集仍未展开。两个回调管理的是进程登记，不是 Agent 的 Task/Event 或训练轨迹。

**3. 封装结果，交回路由（880–887）**

```python
session.updated_at = utcnow()  # 更新会话最后活动时间。
return ExecuteCmdResponse(
    request_id="",  # 路由稍后填写。
    session_id=session_id,
    instance_id=self._response_instance_id(),
    **result.model_dump(),  # 展开命令结果字段，放入响应对象。
)
```

return 退出 async with，释放会话锁；路由的 response 接住对象，补 request_id，再返回 HTTP。这里不写 rollout 的 metadata，也不处理上层 required 配置。

| 位置 | 本轮边界与返回位置 |
| --- | --- |
| execute_shell_command | 本轮只知道启动 shell、等待并返回结果；若继续读它，读完回到 result 赋值处 |
| 服务端路由 | 本方法结束后回到 response 赋值处，继续补 request_id 并回复客户端 |

</details>

<details>
<summary id="card-execute_shell_command"><code>execute_shell_command</code></summary>

[`blackbox_server/core/command.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/core/command.py#L21)

**使用场合**　服务端已经检查会话并持有 session_lock，现在需要真正执行 cmd。

**具体内容**　启动 shell 进程，通过管道收集输出、等待结束并处理超时，最后返回 ExecuteCmdResult。进程启动和结束时调用传入的登记回调。

**本场景的输入与输出**

输入为已检查的 cmd、具体 timeout 和两个进程登记回调。当前调用方未传 cwd/env，沿用默认 None；不能凭这里假定自动切到任务 workspace。命令在运行 BlackboxServer 的环境中启动。

正常返回 ExecuteCmdResult：cmd、stdout、stderr、returncode、timed_out、duration_seconds、started_at、finished_at。这里只返回命令结果，session_id 等字段由调用方补入 ExecuteCmdResponse。

**1. 启动 shell 进程**

原函数进程启动段，添加中文注释；外层计时和异常包装见完整源码。

```python
proc = await asyncio.create_subprocess_exec(
    "/bin/sh",  # 启动 shell 程序。
    "-lc",      # -c 让 shell 执行后面的命令字符串；-l 使用登录 shell 模式。
    cmd,        # 例如 "echo after"，由 shell 解析并执行。
    cwd=None if cwd is None else str(cwd),
    env=None if env is None else dict(env),
    stdout=asyncio.subprocess.PIPE,  # 把标准输出接到管道，后续由 Python 读取。
    stderr=asyncio.subprocess.PIPE,  # 标准错误单独接到管道。
    start_new_session=True,  # 新建操作系统进程会话，便于后续按进程组清理。
)
```

- 这个 await 完成时，取得的是进程对象 proc，不是命令的最终结果。命令可能还在执行，后面仍需等待和收集输出。
- /bin/sh 执行配置命令，不自动选 Claude/Codex。cmd 可以调用脚本，也可以直接是 shell 命令。
- PIPE 让 Python 可以读取输出，不是默认把输出直接打印到用户终端。
- start_new_session 是操作系统进程会话，与业务 session_id 不是同一个概念。
- 当前 cwd/env 为 None，子进程继承服务进程的工作目录和环境；shell 自身的启动行为仍可能进一步影响环境。

**2. 收集输出、限时等待，超时后终止进程并收完输出**

启动后先调用 on_process_start(proc) 登记进程。随后出现的 Task 是 Python 中收集输出的任务，不是重新启动一个 shell 进程。

```python
timed_out = False
# 安排收集标准输出/标准错误，并等待进程退出。
communicate_task = asyncio.create_task(proc.communicate())
try:
    try:
        # 给这次等待设置时限；保护里面的收集任务不被本次超时取消。
        stdout_bytes, stderr_bytes = await asyncio.wait_for(
            asyncio.shield(communicate_task),
            timeout=timeout,
        )
    except asyncio.TimeoutError:
        timed_out = True
        # 超时不等于进程已经退出，必须显式终止命令进程组。
        await terminate_process_group(proc)
        # 收集任务还在；等待它收完剩余输出和进程退出。
        stdout_bytes, stderr_bytes = await communicate_task
finally:
    if on_process_end is not None:
        on_process_end(proc)  # 移除活跃进程登记，本身不是杀进程操作。
```

| 代码 | 在本场景解决什么 |
| --- | --- |
| proc.communicate() | 持续读取两路输出，并等待子进程结束；最终交出两个 bytes 值 |
| create_task(...) | 把收集协程安排为独立的 Python Task，后面仍能拿同一个 Task 等待结果 |
| wait_for(..., timeout) | 限制这次等待的时长；等不到就走 TimeoutError 分支 |
| shield(communicate_task) | 隔开外层等待取消对收集任务的传播，保留超时后继续收尾的能力 |

正常路径，例如时限 30 秒、命令 2 秒完成：收集任务交回两路输出，wait_for 正常返回，不进入超时分支。

超时路径，例如 30 秒仍未完成：wait_for 超时，外层收到 TimeoutError；shield 使 communicate_task 不因这次超时被取消。随后显式终止进程组，再 await 同一个收集任务，取得命令截至终止时留下的输出。

为什么不能把 shield 理解成“保护命令继续运行”：保护对象是 Python 的收集 Task。代码仍主动终止了超时命令。没有 shield 时，wait_for 超时会取消所等待的收集 Task，后面就无法靠同一个 Task 正常取得结果。取消 Python Task 本身也不等于杀掉操作系统子进程。

timeout 是这次等待的时限，终止与收尾还可能继续耗时，不是整个函数严格的墙钟上限。这里解释正常完成和本地超时；外部取消抛出的 CancelledError 不属于这个 TimeoutError 分支，不能据此宣称所有取消都完成相同回收。

**3. 移除进程登记，整理返回值——当前展开**

输出取得后，先退出前面的 try/finally。当前调用方传来的回调会移除服务端保存的活跃命令进程登记：

```python
finally:
    if on_process_end is not None:
        on_process_end(proc)
```

回调在异常退出时也会执行；移除登记本身不等于终止进程。下面的返回段只在流程正常走到这里时执行（包括已处理完的本地超时）。

```python
return ExecuteCmdResult(
    cmd=cmd,  # 执行的是哪条命令。
    stdout=stdout_bytes.decode("utf-8", errors="replace"),  # 输出字节变成文本。
    stderr=stderr_bytes.decode("utf-8", errors="replace"),  # 错误输出也变成文本。
    returncode=proc.returncode,  # 进程退出码。
    timed_out=timed_out,  # 是否走过本地超时处理。
    duration_seconds=perf_counter() - started,  # 包括收尾在内的耗时。
    started_at=started_at,
    finished_at=utcnow(),
)
```

这里不再执行命令，也不评判是否应该终止 rollout，只把执行事实组成结果对象。errors="replace" 让无法按 UTF-8 解码的字节显示为替代字符。

结果交给 BlackboxServer.execute_cmd 的 result：

```python
result = await execute_shell_command(...)  # 接住 ExecuteCmdResult。
# 随后更新会话时间，用结果字段组成 ExecuteCmdResponse。
```

ExecuteCmdResult 保存命令执行事实；调用方的 ExecuteCmdResponse 在此基础上增加会话、任务实例及请求标识字段，交给 HTTP 路由。下一处阅读从调用方的 result 赋值处接续，不跳回创建子进程。

</details>

<details>
<summary id="card-proxyclient-finalize_session"><code>ProxyClient.finalize_session</code></summary>

`dressage/proxy/proxy_client.py`

**使用场合**　Agent 调用与配置的 after_agent 命令已正常结束，generate 要求 Dressage Proxy 收尾本次会话。

**具体内容**　组装会话标识和可选任务资料，发送 POST /session/finalize，检查 HTTP 状态并返回响应字典。

**本场景的输入与输出：沿完整函数看三处**

**当前位置：generate:301 → 本函数；读完接回 generate:304。**

输入沿用当前 session_id、任务实例 instance_id 和 sample 的可选 label。请求发送到外部 Dressage Proxy；模型交互已经在 Agent 运行期间记录，本次正文不重新上传 CLI 输出或整份对话。

```python
async def finalize_session(
    self,
    session_id: str,
    *,
    instance_id: str | None = None,
    label: Any | None = None,
) -> dict:
    # [1] 告诉 Proxy 要处理哪个会话；可选资料有值才传。
    payload: dict[str, Any] = {"session_id": session_id}
    if instance_id is not None:
        payload["instance_id"] = instance_id
    if label is not None:
        payload["label"] = label

    # [2] 发给 Dressage Proxy 的收尾接口，等待 HTTP 回复。
    response = await self._client.post(
        f"{self._proxy_url}/session/finalize",
        json=payload,
        headers=self._headers(),
    )
    # [3] HTTP 错误会抛出；正常时解析并返回响应正文。
    response.raise_for_status()
    return response.json()
```

1. **session_id 选择会话。** instance_id 用于任务关联；label 是可选标注资料，传入它不表示本函数在计算奖励。
2. **客户端只负责请求。** 真正整理并发布轨迹的是 Proxy 服务端对应的处理函数。
3. **返回的是收尾响应。** 服务端正常响应含 success、trajectory_id、num_steps、num_segments 等摘要；完整轨迹正文由后面的 read_trajectory 取得。generate 在此没有保存这个响应字典。

**读完返回哪里**

该请求正常完成后返回 generate，继续 context_owned = False，再到 read_trajectory。本次 finalize 不负责删除 Pod 或终止 Paddock；资源回收仍由外层生命周期处理。

</details>

<details>
<summary id="card-create_app-finalize_session"><code>create_app.finalize_session</code></summary>

[`dressage/proxy/server.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L2751)

**使用场合**　Agent 与后置命令结束，generate 经客户端请求 Proxy 收尾指定会话。

**具体内容**　取得此前记录的 session，在会话锁内构建轨迹记录并发布；移除活跃会话、缓存收尾响应，清理模型路由上下文与可选 hook 状态，返回摘要。

**本场景的输入与输出**

输入正文包括 session_id，以及可选 instance_id、label。实际模型交互数据来自 Proxy 已有 session.steps；没有从本次 HTTP 正文重新上传完整对话或 CLI 输出。

正常返回 finalization_result：含 success、session_id、trajectory_id、instance_id、finalization_id、步数/轮数/分段数和构建模式信息。完整轨迹写到 trajectory_store，随后由 read_trajectory 获取；本次回复是摘要。

**为什么 generate 没有直接调用“采集”？**

采集确实发生在 generate 运行期间，主要在它等待 paddock.call_agent 返回时。generate 编排任务；Agent 在沙箱中运行；Dressage Proxy 作为独立 HTTP 服务处理模型请求，采集代码位于 Proxy 的请求处理路径中，并非 generate 的直接子调用。

此前 generate:233 注册 Agent 时传入 router_url=proxy_url()，下游据此配置模型请求去向。注册本身不是采集；它准备了请求能经过 Proxy 的路径。执行期间 Agent 的模型调用经沙箱内代理进入 Dressage Proxy，再转向模型后端，响应处理中记录 step。

```python
# 运行关系示意，箭头不是同一进程中的直接 Python 调用。
generate
  -> paddock.call_agent(...)  # generate 等待 Agent 完成
       # Agent 执行期间，每次模型调用走另一条 HTTP 路径：
       Agent -> 沙箱内代理 -> Dressage Proxy -> 模型后端
       # Proxy 在模型响应处理路径中调用 _record_step_atomically，记录 step。
  <- call_payload
  -> proxy_client.finalize_session(...)  # 整理此前记录的数据
  -> proxy_client.read_trajectory(...)   # 取回已发布轨迹
```

此前阅读主要沿“控制 Agent 并取回结果”的链路，模型请求与采集链只说明了职责，没有展开。这是阅读覆盖尚未补齐，不是 generate 期间没有发生采集。记录入口为 server.py:1939 的 _chat_completions_pipeline，其中 2479 行调用 _record_step_atomically；当前仅定位，不视为读完整个请求处理管线。

**回查 call_agent：已有代理衔接，但采集实现在外部 Proxy**

- Paddock.call_agent（paddock.py:184）转交客户端；客户端 call_agent（client.py:97）提交消息并轮询结果，没有直接调用记录 step 的函数。
- 下游 ClaudeCodeAdapter.send_message（claude_code.py:355）调用本地 RolloutLLMProxy.open_turn，标记当前 turn；CLI 运行后在 384 行 drain_turn，等待在途代理请求收尾。
- Claude 环境中的 ANTHROPIC_BASE_URL 指向本地代理（claude_code.py:221），本地代理构造时接收上游 Proxy 地址和绑定标识（:624）；转发头带 X-Session-Id（rollout_llm_proxy.py:358 等）。
- 外部 Dressage Proxy 在 _chat_completions_pipeline 中调用 _record_step_atomically（server.py:2479），才是本次记录 step 的位置。

Step 006 的 ClaudeCodeAdapter.send_message 卡片已保存 open_turn/drain_turn/clear_turn，并明确当时未进入代理内部。因此缺少的是从本地代理到外部记录的这一段深入阅读，不是此前完全未接触 Proxy；旧步骤保持当时快照。

**先接清：API 已经记录了，为什么还要 build？**

**采集发生在模型 API 调用期间；finalize 使用已采集的数据，分段并构造成统一的轨迹记录。** 不是结束时才去拦截 API，也不是从 CLI stdout 还原轨迹。

```python
# 执行期间：每次模型交互取得结果后，记录一个 step。
# server.py:2479，经 _record_step_atomically / _record_step 交给 SessionManager。
await _record_step_atomically(session, ...)  # 消息、token IDs、logprobs、分支信息等。
# session_manager.py:561，保存到这次会话中。
session.steps.append(step)

# 收尾期间：finalize_session 读取已有 session.steps。
# 下面只示意 tito 分支的 lineage 部分，省略 timeline 记录与其他处理。
lineage_segments = _split_session_into_lineage_segments(session)
for segment_index, segment in enumerate(lineage_segments):
    records.append(_build_tito_lineage_segment_record(...))
trajectory_store.write_many(records)
```

例如一次任务有多次模型 API 调用，会留下多个 step。训练消费侧需要明确：哪些 token 属于同一段、各 token 的 logprob 是什么、哪些位置参与 loss，以及这段属于哪个任务/轨迹。请求期间已有部分 token/拼接信息，finalize 按构建模式组织为统一记录；不是这里凭空产生 logprob 或第一次完成所有加工。

**真正 build 的位置**都在 dressage/proxy/server.py：

- `_build_tito_lineage_segment_record:1509`：将同一分段中各 step 已记录的 concat_token_ids、concat_response_mask 等组合，构造 tokens、full_logprobs、full_loss_mask 与标识信息；检查数组长度关系。
- `_build_step_snapshot_record:1401`：从该段末尾 step 的 token 快照及响应 logprob 构造记录，区分 prompt 和 response 的 mask。
- `finalize_session:2797` 附近：根据 token_build_mode 选择分段和构建路径；TITO 模式同时建立 lineage 和 timeline 视图；随后 write_many 发布。

当前先看清数据流：**模型 API → step → session.steps → 分段/构建 records → trajectory_store → 后续 read_trajectory。** 分段不保证整次任务只有一条记录，发生上下文改写或分支时尤其需要保留关系。

上述构建函数本轮只用来定位数据变化，不另建卡或自动深入算法；不是所有辅助函数都必须逐个读完。

**本轮范围收敛：先看 StepRecord，再看怎样组成轨迹**

用户明确同意暂不展开 API 采集链，当前缺口是 step 格式与最终组合方式。这里的 step 指一次模型生成记录 StepRecord，不是阅读目录的 Step 007，也不是一整次 Agent 任务。

| 要认识的数据 | StepRecord 中的字段示例 | 先回答什么 |
| --- | --- | --- |
| 本次交互 | prompt_token_ids、response_token_ids、response_logprobs、messages_snapshot | 模型看到了什么、生成了什么、留下了哪些数据 |
| 拼接材料 | concat_token_ids、concat_response_mask、concat_response_logprobs | TITO 构建器实际拿哪些已准备的数据来拼接 |
| 归属与边界 | step_id、turn_id、lineage_id、lineage_segment_boundary_before | 哪些 step 可以放在同一个分段，哪里需要断开 |

本步类卡：StepRecord，源码入口为 session_manager.py:95。不是现在背完其全部字段；版本、路由专家和性能字段先保留定位。

组合路线需按模式区分：TITO 路径先由 _split_session_into_lineage_segments（server.py:670）按 lineage 与边界组成若干 segment，然后 _build_tito_lineage_segment_record（:1509）在每个 segment 内拼接 concat_token_ids 和 concat_response_mask，并处理对应 logprob。不能把各次完整 prompt + response 不加区分地连接；后续请求通常携带旧历史，拼接材料在记录阶段已经准备。

Timeline 路径由 _split_session_into_timeline_segments（:709）每个 step 组成一段，再由 _build_step_snapshot_record（:1401）构建快照。TITO 模式还同时发布 timeline 视图，不能概括为无论配置怎样都把所有 step 合成一条。

**1. 找到之前记录的会话**

按 session_id 查缓存的收尾结果；已收尾且缓存仍有效时直接回复，避免重复发布。首次正常请求取得 session，然后在 session.request_lock 内再检查并进行后续处理。鉴权、缺失或空会话等失败分支首轮折叠。

**2. 将会话整理成轨迹记录**

```python
# 正常路径教学裁剪：省略调用参数、循环与检查，保留模式分支。
records = []
if token_build_mode == "tito":
    lineage_segments = _split_session_into_lineage_segments(session)
    timeline_segments = _split_session_into_timeline_segments(session)
    ...  # 遍历分段，分别用 _build_tito_lineage_segment_record 和
         # _build_step_snapshot_record 构建记录，追加到 records。
else:
    timeline_segments = _split_session_into_timeline_segments(session)
    ...  # 遍历分段，用 _build_step_snapshot_record 追加记录。
```

当前只需知道：会话里积累的模型交互会被整理成一批 records，而不是简单把原 session 原样返回。模式在 Proxy 启动时配置，本次请求不选择模式。TITO 与 snapshot 的分段/构建内部留待相关问题，不在此下钻。

**3. 从构建器返回，发布轨迹，再结束活跃会话**

**当前返回位置：** `_build_tito_lineage_segment_record` 返回的一个 record 已由 `records.append(...)` 收下。finalize 会处理剩余的 lineage 段；TITO 模式还会构建 timeline 视图，此处沿用职责定位，不重复进入该构建器。随后给记录加 finalization 标记、组织回复摘要。

等本批 records 都准备好，才走到下面几行。保留真实执行顺序，省略记录标记、摘要字典与一致性检查：

```python
trajectory_store.write_many(records)  # 先发布完整的一批轨迹记录。
finalized = session_manager.finalize_session(
    session_id,
    result=finalization_result,       # 移除活跃会话，并缓存收尾摘要。
)
await engine_rebalancer.finalize_session(session_id)  # 移除该会话的模型路由上下文。
```

write_many 先把字典转换为 TrajectorySegment，校验这一批记录，再发布到 store。当前默认 TrajectoryStore 使用内存索引 `_by_trajectory` 和 `_by_instance`，不能把此处 write 理解成已经持久化到磁盘；传输引用模式的底层数据位置不在本轮展开。此处只看存储接口职责，不逐个进入它的辅助函数。

这个先后顺序重要：轨迹发布完成后，才从活跃会话表移除 session；轨迹仍保留在另一份存储中供后续读取。这里不是销毁 sandbox，也没有在本函数计算奖励或生成 Slime Sample。

**4. 回复摘要，返回客户端**

锁外如有 tool_call_hook_chain，则清掉该会话对应的 hook 状态，最后 return finalization_result。客户端解析该回复，返回 generate；generate 没有保存摘要字典，而是继续 context_owned = False，再调用 read_trajectory。

本轮接清发布和回复。读完返回 ProxyClient.finalize_session 的 response.json()，然后回到 generate:304 的 context_owned 赋值处；之后才进入 read_trajectory，不把收尾摘要当作完整轨迹。

</details>

<details>
<summary id="card-steprecord"><code>StepRecord</code></summary>

[`dressage/proxy/session_manager.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/session_manager.py#L95)

**一句话理解**

这里的 step 不是阅读步骤，也不是完整的一次 Agent 任务。一次 Agent 执行通常可能多次调用模型，对应多个 StepRecord；turn_id 与 step_id 也不必一一对应。

它是 dataclass，用于装数据；类声明本身不执行采集、分段或拼接。SessionManager.record_step 创建记录，再追加到 session.steps。此处只确认来源，不展开整条 API 采集链。

**先找回来源：不是把 session 传入 StepRecord**

真实创建处是 `SessionManager.record_step`（session_manager.py:491）。它先按 session_id 找到 session，再将这次模型交互的数据构造成 StepRecord，最后放入该 session：

```python
# 来自 record_step 的教学节选，省略其他字段与检查。
session = self._sessions.get(session_id)
step = StepRecord(
    turn_id=turn_id,
    request_messages=request_messages,
    prompt_token_ids=prompt_token_ids,
    response_token_ids=response_token_ids,
    # ... 其余本次模型交互和拼接数据。
)
session.steps.append(step)
```

关系是 **session 包含多条 StepRecord**。StepRecord 的构造参数是一组字段，不是一个 session；后面的分段函数才会接收整个 session 并遍历 session.steps。

**turn、step、lineage 先怎么区分**

- turn_id：当前是哪一次交给 Agent 执行的 turn，不是 Agent 的名字或身份。一轮 Agent 执行可能调用模型多次。
- step_id：Proxy 中一次模型生成记录的编号。当前代码以 session 级计数器产生 step-000001 等，不是每个 Agent turn 从头计数，也不是每次工具操作都单独生成一条。
- lineage_id：本次记录属于哪条历史续接路径；已有历史继续与从旧位置分支需要区分。当前先理解归属，不展开路由算法。
- lineage_segment_boundary_before：同一路径中，是否需要在本条之前切一个新段；不是“是否 compact”的专门标记。当前赋值代码中包括工具定义变化、TITO 路由渲染失败、增量 token 化失败等原因（server.py:2074–2107）。

**先看三组字段**

以下是原类字段的教学节选，按用途重排，非完整可实例化定义。完整原定义保留在文末。

**2.1 这次模型看到了什么、生成了什么**

```python
prompt_token_ids: list[int]                    # 本次模型输入的 token IDs。
response_token_ids: list[int]                  # 本次模型生成的 token IDs。
response_logprobs: list[float] | TQFieldRef     # 本次输出对应的 logprob 数据或传输引用。
messages_snapshot: list[dict]                 # 保存到这一步的消息快照。
raw_response_text: str                        # 本次记录的响应文本。
```

先按内存中的列表理解 logprob；TQFieldRef 是另一种传输表示，当前不展开。消息快照与 token 数据不是同一份东西：前者保留对话结构，后者供后续训练数据构建使用。

**2.2 这一条记录为轨迹拼接提供什么**

```python
concat_token_ids: list[int] = field(default_factory=list)
concat_response_logprobs: list[float] | TQFieldRef = field(default_factory=list)
concat_response_mask: list[int] = field(default_factory=list)
```

这三项在正常内存路径按位置对应：

- concat_token_ids：这一条要贡献给轨迹段的 token。
- concat_response_mask：哪些位置是本次模型输出；上下文位置为 0，输出位置为 1。
- concat_response_logprobs：对应位置的 logprob；构建时上下文位置填 0.0，输出位置放模型输出的 logprob。

**concat 并不等于只保存回答，也不等于每次重复放入完整 prompt。** 在普通 TITO 连续追加路径中，它保存新增上下文加本次输出；段首或新分支可能需要完整上下文。这里的材料已经在请求处理期间准备，finalize 才按段组装。

**2.3 这条记录属于哪里，能否和前面接起来**

```python
turn_id: str                                  # 所属 Agent turn。
step_id: str = ""                             # 本次模型生成记录的标识。
lineage_id: str = ""                          # 属于哪条历史续接/分支路径。
lineage_segment_boundary_before: bool = False # 本条前面是否需要开始一个新段。
```

下一处的 lineage 分段函数使用 lineage_id 分组，再根据 boundary 标记切段；不会把整个 session 中所有 step 无条件拼成一段。

</details>

<details>
<summary id="card-session"><code>Session</code></summary>

[`dressage/proxy/session_manager.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/session_manager.py#L157)

**一句话理解**

这是 Dressage Proxy 的 Session，不是沙箱访问资料 SandboxState，也不是 BlackboxServer 的会话类型。`session_id` 只是编号；`session` 是按编号找到的整个对象。

**先接回调用处：get_session 到底返回什么**

在 finalize 中，先按会话编号取回对象：

```python
session = session_manager.get_session(session_id)
```

`SessionManager.get_session` 的完整实现很短（session_manager.py:583），这里只作为理解 Session 来源的辅助方法展开，不另建函数卡：

```python
def get_session(self, session_id: str) -> Session | None:
    with self._lock:  # 保护查表这一步；退出后不会继续持有这把锁。
        return self._sessions.get(session_id)
```

`self` 是 SessionManager 对象，其 `_sessions` 字段类型为 `dict[str, Session]`。键是 session_id，值是已存在的 Session 对象。这个方法不创建、不重新收集，也不复制会话；找到就返回原对象，找不到返回 None。finalize 在找不到时返回 404，找到后另用 session.request_lock 管理后续操作。

因此这里连续理解为：**session_id → 管理器查表 → Session 对象 → 查看下方字段 → 交给分段函数。**

**当前先看四个字段**

原类字段节选，省略了不影响当前分段问题的状态、索引、锁和计数器。

```python
@dataclass
class Session:
    session_id: str       # 这是哪次执行会话。
    instance_id: str      # 属于哪道题/哪个任务实例。
    steps: list[StepRecord] = field(default_factory=list)
    # 上面保存这次会话中积累的每次模型生成记录。
    lineages: dict[str, Lineage] = field(default_factory=dict)
    # 上面保存各条历史路径的说明，键为 lineage_id。
```

`steps` 存实际交互记录，`lineages` 存路径信息。它们通过 **step.lineage_id == lineage.id** 对应，不是把 StepRecord 列表存进 Lineage。

当前涉及的 Lineage 很短，先就地理解，不单独展开新类卡：

```python
@dataclass
class Lineage:
    id: str                         # 路径编号。
    index: int                      # 路径顺序，分段函数按它排序。
    latest_step_id: str | None       # 这条路径最新的模型记录编号。
    branch_from_step_id: str | None = None  # 如有分支，从哪个旧 step 分出。
```

路径信息由前面的请求处理建立。当前分段函数使用已有归属，不重新推断每条交互属于哪条路径。

**用同一份对象说明 steps 与 lineages**

下面是对象关系示意，不是完整构造代码，A/B 仅为便于阅读的代号：

```text
session
  session_id = run-1
  instance_id = task-1
  steps = [step-1(A), step-2(A), step-3(B)]
  lineages = {A: Lineage-A, B: Lineage-B}
```

如果 B 从 step-1 分支，Lineage-B 的 branch_from_step_id 会保存 step-1 的编号；原 step-1 仍保留自己的 A 归属。分段函数不会在筛选时自动把 A 的祖先记录复制到 B；分支如何准备上下文属于后续拼接材料的问题。

先取 Lineage-A，用它的 id 筛选 steps，就得到 step-1、step-2；再取 Lineage-B，得到 step-3。之后才在每组内部根据 lineage_segment_boundary_before 切段。

**Session 从哪里来，分段函数怎么用**

模型请求到达 Proxy 时，按 session_id 取得或创建 Session；每次记录时将新 StepRecord 追加到 session.steps。到 finalize，先取得这份已有 Session，再交给分段函数：

```python
# finalize_session 的数据交接节选。
session = session_manager.get_session(session_id)
# ... 会话检查与加锁。
lineage_segments = _split_session_into_lineage_segments(session)
```

这一次输入的确是整个 Session。分段函数开头实际使用它的两份数据：

```python
sorted_lineages = sorted(session.lineages.values(), key=lambda item: item.index)
for lineage in sorted_lineages:
    lineage_steps = [
        step for step in session.steps if step.lineage_id == lineage.id
    ]
```

当前先看懂：**按路径逐组取出该路径的模型记录**。函数后面如何切段与返回 segments，留在分段函数本身阅读；此处不展开循环和 flush_segment 的完整实现。

读完返回 `_split_session_into_lineage_segments` 的开头（server.py:670）。这是本轮下一处函数入口，不重新读 API 采集或 Session 的全部管理方法。

</details>

<details>
<summary id="card-_split_session_into_lineage_segments"><code>_split_session_into_lineage_segments</code></summary>

[`dressage/proxy/server.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L670)

**使用场合**　Proxy 收尾时已经取得 Session，TITO 路径需要先确定哪些模型交互记录属于同一个轨迹段。

**具体内容**　按 Lineage.index 顺序遍历路径，从 session.steps 筛选该路径的记录；遇到本条之前的分段标记，就保存旧段、从本条开始新段。返回每段的 steps、路径信息和切分原因。

**本场景的输入与输出**

输入是已有 Session，主要读取 session.lineages、session.steps 和各 StepRecord 的归属/边界字段。输出为 list[dict]；每个字典表示一段，包含 steps、segment_reason、segment_reasons、turn_ids、lineage_id、lineage_index、branch_from_step_id。steps 中保留原 StepRecord 对象的引用，不复制或修改 token 数据。

**1. 按历史路径取出记录（671–678）**

```python
segments: list[dict[str, Any]] = []
# 只对路径排序；不是把每个 step 按编号重新排序。
sorted_lineages = sorted(session.lineages.values(), key=lambda item: item.index)
for lineage in sorted_lineages:
    # 保留 session.steps 中的相对顺序，筛出当前路径的记录。
    lineage_steps = [
        step for step in session.steps if step.lineage_id == lineage.id
    ]
    current_steps: list[StepRecord] = []  # 正在积累的这一段。
    current_segment_reasons: list[str] = ["initial"]
    # ... 后续在这个 for 循环内部处理当前路径。
```

例如当前处理路径 A，就只取 step.lineage_id 等于 A 的记录；A 处理完再处理下一条路径。Lineage 已由前面的请求处理建立，本函数只使用它。

**2. 遇到边界，保存旧段，再把当前 step 放进新段（698–705）**

```python
for step in lineage_steps:
    if step.lineage_segment_boundary_before and current_steps:
        flush_segment()  # 保存前面积累的旧段，并换一个空列表。
        current_segment_reasons = list(
            step.lineage_segment_reasons_before or ["initial"]
        )
    current_steps.append(step)  # 有边界时，这条 step 是新段的第一条。
flush_segment()  # 这条路径遍历完，把最后一段也保存起来。
```

flush_segment 是下面完整代码里的局部函数，不需要另开卡。它把 current_steps 与路径/原因资料一起 append 到 segments，再令 current_steps = []。这不是清空已保存的列表；旧列表仍由刚保存的段引用。

`and current_steps` 避免在当前段还是空的时候切出空段。首段原因初始为 initial，不能把它误解成一定会复制第一条 step 上的所有原因标记。

**3. 用三个记录看一次切分**

静态教学例子，A 为一条已存在的路径，三条记录顺序为 s1、s2、s3；仅 s3 的 boundary_before 为 True：

```text
lineage A:  s1  ->  s2  |  s3
segments:  [s1, s2]     [s3]
```

结果是两段，s3 属于第二段。两段的 lineage_id 相同，但 segment_reasons 可以不同。此时段内仍是 StepRecord 列表，不是拼好的 tokens。

如果有路径 B，它独立处理，不与 A 的最后一段合并；分支来源编号被保存在 branch_from_step_id 中，函数不因此复制祖先记录。

**4. 返回哪里**

return segments → finalize 的 lineage_segments。下一处才是 `_build_tito_lineage_segment_record`：把一段 steps 的 concat 数据组织成轨迹记录。后续已按主线进入本步构建器函数卡，先只看 token/mask 拼接。

</details>

<details>
<summary id="card-create_app-_build_tito_lineage_segment_record"><code>create_app._build_tito_lineage_segment_record</code></summary>

[`dressage/proxy/server.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L1509)

**使用场合**　finalize 的 TITO 分支已得到 lineage_segments，正在遍历其中一段。输入 segment 包含刚才归好组的 StepRecord 列表。

**具体内容**　按段内顺序拼接 concat token、mask 和可选版本信息，汇总对应 logprob、计数与状态，再加入段和轨迹标识，返回一个记录字典。

**本场景的输入与输出**

输入为一段 segment、整个会话 session（用于历史改写等上下文信息）、轨迹和任务标识、段序号/段数与可选 label。核心原料在 segment["steps"]，不是重新发起模型请求。

输出为一个 record 字典，包含 tokens、full_logprobs、full_loss_mask、aligned_response_length，以及轨迹/任务/段标识、messages、tools、finish_reason、extra_info 等；可按配置包含版本与专家路由字段。不是 Step 008 的 Slime Sample，也不是最终全部 records。

**1. 拿出一段，拼接 token 和 mask（1520–1548）**

```python
steps = segment["steps"]              # 只取当前这一段的模型记录。
base_step = steps[-1]                  # 本段最后一条，不是第一条。
turn_ids = segment["turn_ids"]
messages = base_step.messages_snapshot # 记录的消息快照取自最后一步。
tools = base_step.tools

tokens: list[int] = []
step_logprobs = [step.concat_response_logprobs for step in steps]
response_mask: list[int] = []
# 原代码还初始化版本、计数和错误标记，见文末。

for step in steps:
    tokens.extend(step.concat_token_ids)             # 顺序接上本条的 token。
    response_mask.extend(step.concat_response_mask)  # 对应的 mask 同顺序接上。
    # 原代码还拼接可选版本、累加计数、合并无效标记。
```

以上为连续流程的教学裁剪，不可据此认为原函数只有这些字段。extend 是把列表中的元素接到末尾；输入 step 的数组没有在这里被改写。

复用 StepRecord 类卡的静态示例：两条 step 在同一分段，正常复用前缀，不含分支和 tokenizer 特殊边界。

```python
# 输入两份已经准备好的拼接材料。
# step1: concat_token_ids = [10, 11, 20]
#        concat_response_mask = [0, 0, 1]
# step2: concat_token_ids = [30, 40]
#        concat_response_mask = [0, 1]

# 经过上面的 extend 循环：
tokens = [10, 11, 20, 30, 40]
response_mask = [0, 0, 1, 0, 1]
```

第二次请求的完整输入可能已有 [10, 11, 20, 30]，但 concat 材料只贡献 [30, 40]，因此不会在此重复放入历史。前缀复用与边界判断已在前面完成，这个循环不负责重新去重。

0 表示上下文位置，1 表示模型输出位置；先记住 mask 与 tokens 对应即可。最终训练消费的处理留在 Step 008。

**2. 保留这段的来源与处理信息（1550–1591）**

接着构造 extra_info，主要保留这段包含哪些 step/turn、属于哪条 lineage、切段原因及计数。版本选项、无效标记、请求耗时和 hook 元数据仍保留在完整源码中，先知道它们补充来源和状态即可，不逐个下钻。

**3. 把 logprob 接到同一条 token 序列上（1593–1610）**

```python
# step_logprobs 是前面收集的每个 step.concat_response_logprobs。
response_logprobs = build_concatenated_logprobs(
    step_logprobs,
    [len(step.concat_token_ids) for step in steps],
    token_count=len(tokens),
)
# 随后检查 tokens 与 response_mask 的长度；启用版本记录时也检查版本长度。
```

当前以内存列表路径理解：辅助函数顺序拼接各份 logprob，并检查总长度与 tokens 一致；不重新调用模型计算概率。TransferQueue 引用路径返回描述数据排列的 layout，本轮不展开，不把所有配置都描述为直接返回列表。

延续同一静态教学例子：

```python
# 两个 step 已保存的 concat logprob：
step_logprobs = [[0.0, 0.0, -0.2], [0.0, -0.3]]
# 拼接后的三份数据按位置对应：
tokens =            [10,  11,   20,  30,   40]
response_mask =     [0,    0,    1,   0,    1]
response_logprobs = [0.0, 0.0, -0.2, 0.0, -0.3]
```

上下文位置的 0.0 是准备 concat 材料时放入的占位，不意味着对应 token 的真实概率为 1。`response_mask` 标出模型输出位置，不能只根据 logprob 数值判断哪些位置参与后续处理。

**4. 将数据与归属信息组成 record，返回调用方（1612–1638）**

下面保留完整 record 字典，只添加中文注释：

```python
record = {
    "uid": str(uuid.uuid4()),
    "trajectory_id": trajectory_id,       # 哪条任务轨迹。
    "turn_id": turn_ids[-1],              # 顶层取本段最后一个 turn；完整列表在 extra_info。
    "instance_id": instance_id,
    "segment_index": segment_index,       # 当前第几段。
    "segment_count": segment_count,
    "messages": messages,                 # 前面取自本段最后一个 step 的快照。
    "tools": tools,
    "tokens": tokens,                     # 拼好的 token 序列。
    "full_logprobs": response_logprobs,    # 对应的 logprob 数据。
    "full_loss_mask": response_mask,      # 对应的输出位置标记。
    "aligned_response_length": sum(response_mask),
    "label": label,
    "finish_reason": base_step.finish_reason,
    "extra_info": extra_info,             # 来源、分段原因、计数和状态等。
}
# 原函数后面还按配置加入版本/专家路由字段。
# 最后：return record
```

`aligned_response_length` 是 mask 中输出位置的数量，不是整条 tokens 的长度；本例为 2。这里返回的是一段的轨迹字典，还不是 Slime Sample。

返回后，finalize 的 `records.append(...)` 收下这份字典，继续处理下一段。等所需记录都构造好，finalize 才调用 trajectory_store.write_many(records)；当前构建函数不负责存储。

</details>

<details>
<summary id="card-proxyclient-read_trajectory"><code>ProxyClient.read_trajectory</code></summary>

[`dressage/proxy/proxy_client.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/proxy_client.py#L115)

**使用场合**　finalize_session 已将轨迹准备好，generate 更新 context_owned 后，请 Proxy 交回本次轨迹。

**具体内容**　将查询标识、可选视图/批量参数和 drain 组成正文，向 Dressage Proxy 发送 POST，检查 HTTP 状态并返回 JSON 字典。当前走指定 trajectory_id 的单条轨迹路径。

**本场景的输入与输出**

**1. 当前参数是什么**

| 参数 | 当前传入 | 用途 |
| --- | --- | --- |
| trajectory_id | session_id | 指定本次轨迹；前面的 finalize 就使用 session.session_id 作为 trajectory_id |
| instance_id | 当前任务实例 ID | 限定记录所属的任务，不是 sandbox ID |
| drain | True | 服务端取出后移除匹配记录，避免已完成轨迹一直占用 Proxy 内存 |
| session_id / max_groups / segment_view | 本次未传 | 分别是兼容查询标识、批量参数和视图选择；当前不展开其他查询路径 |

方法默认 drain=False，但 generate 明确传了 True，因此当前不能按“读完仍保留原记录”理解。

**为什么读取轨迹要发 HTTP POST？**

不是把请求发给 client，而是通过 client 把请求发给 Proxy 服务端。`ProxyClient` 在 rollout 一侧负责通信；`self._client` 是 HTTPX 客户端；`self._proxy_url` 指向运行 Dressage Proxy 的服务。轨迹在服务端的 trajectory_store，客户端不直接持有那份内存对象，即使部署在同一台机器上也按该接口通信。

```text
rollout / generate
    -> ProxyClient.read_trajectory
    -> HTTPX POST /trajectory/read
    -> Dressage Proxy: trajectory_read
    -> trajectory_store
    <- JSON response with data
    <- trajectory_payload
```

请求正文是“读取条件”，不是重新上传轨迹：本次包含 trajectory_id、instance_id 和 drain=True。服务端按条件查找已存数据，将轨迹段放进响应的 data 返回。

POST 不代表每个接口都只能新建数据；本仓库将这个带 JSON 条件的操作定义为 POST /trajectory/read。它还支持取出后移除记录，本次 drain=True 就有这个副作用，所以也不是纯粹的只读查询。具体方法名由接口约定决定，代码并没有表示所有轨迹读取都必须用 POST。

**2. 完整函数：构造正文、发送请求、返回字典**

原函数仅添加中文注释：

```python
async def read_trajectory(
    self,
    *,
    trajectory_id: str | None = None,
    session_id: str | None = None,
    instance_id: str | None = None,
    max_groups: int | None = None,
    segment_view: str | None = None,
    drain: bool = False,
) -> dict:
    payload: dict[str, Any] = {
        "drain": drain,  # 当前为 True，要求领取后移除匹配记录。
    }
    # 可选项仅在有值时写入正文；当前写入 trajectory_id 和 instance_id。
    if trajectory_id is not None:
        payload["trajectory_id"] = trajectory_id
    if session_id is not None:
        payload["session_id"] = session_id
    if instance_id is not None:
        payload["instance_id"] = instance_id
    if max_groups is not None:
        payload["max_groups"] = max_groups
    if segment_view is not None:
        payload["segment_view"] = segment_view

    # 发送到 Dressage Proxy，不是沙箱内的 BlackboxServer。
    response = await self._client.post(
        f"{self._proxy_url}/trajectory/read",
        json=payload,
        headers=self._headers(),
    )
    response.raise_for_status()  # HTTP 错误在这里抛出。
    return response.json()      # 整个回复字典交给 trajectory_payload。
```

**3. 返回什么，以及 drain 的边界**

指定轨迹的服务端响应有五个字段：success、mode、data、meta_info、drained。其中 mode 为 "trajectory"，data 是轨迹段字典的列表，success 为 bool(data)，meta_info 是存储统计，drained 反映请求的 drain 值。客户端没有只取 data，也没有在 success=False 时主动抛错；HTTP 成功不保证 data 非空。

每个 data 元素带有 tokens、full_logprobs、full_loss_mask、aligned_response_length 和轨迹/段标识等，来自前面构建并存储的轨迹。当前返回值尚不是 Sample。

TITO 模式本次未指定 segment_view，默认选择 lineage 视图。drain=True 的服务端 pop 按 trajectory_id 与可选 instance_id 匹配并移除记录；返回结果再选择视图，因此移除范围可能包含未返回的 timeline 视图。它不是只删除返回的 lineage 列表，也不销毁沙箱或取消任务。这里仅核对接口语义，存储实现不逐段展开。

</details>

<details>
<summary id="card-create_app-trajectory_read"><code>create_app.trajectory_read</code></summary>

[`dressage/proxy/server.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L2923)

**使用场合**　客户端请求取回 finalize 已发布的轨迹，当前传入 trajectory_id、instance_id 和 drain=True。

**具体内容**　解析读取条件，按是否指定轨迹选择路径；在指定轨迹路径中，根据 drain 调用取出并移除或只读取的存储方法，最后将数据和状态封装为回复。

**本场景的输入与输出**

**1. 接收读取条件**

```python
body = await request.json()
trajectory_id = _trajectory_id_from_body(body)  # 优先 trajectory_id，兼容 session_id。
instance_id = body.get("instance_id")
drain = bool(body.get("drain", False))          # 本次为 True。
segment_view = body.get("segment_view")        # 本次未指定。
```

这一步就是知道：要哪条轨迹、属于哪个任务、取出后是否移除。

本次 trajectory_id 的值来自 generate 中的 session_id，它对应之前 finalize 的轨迹编号。instance_id 限定任务，segment_view 由存储层选择默认视图。鉴权及视图合法性检查见完整源码，先不逐项展开。

**2. 读取已发布的轨迹**

当前 trajectory_id 已指定且 drain=True，实际调用的是 pop_trajectory。它取回已保存的轨迹段，不再构建轨迹。

原函数在 `if trajectory_id` 分支里的完整读取表达式：

```python
data = (
    trajectory_store.pop_trajectory(
        trajectory_id,
        instance_id=instance_id,
        segment_view=segment_view,
    )
    if drain  # 当前走这里：取出并移除匹配的记录。
    else trajectory_store.read_trajectory(
        trajectory_id,
        instance_id=instance_id,
        segment_view=segment_view,
    )
)
```

pop_trajectory 的当前合同：按轨迹 ID 和可选任务 ID 匹配；选取返回视图；移除匹配记录；把返回段按 segment_index、timestamp 排序并转成字典。找不到则返回空列表。当前默认 TITO 返回 lineage 视图，但移除范围包含匹配轨迹的其他视图。

**阅读深度说明：** 当前实际展开的是客户端 read_trajectory 与本服务端路由；下游 pop_trajectory 只核对了职责，尚未逐段阅读。它负责按索引查找、筛选视图、同步移除记录、排序并序列化；如果要解释“具体如何取出并移除”，应从 trajectory_store.py:367 的这个方法继续，而不能把本路由的说明算作已经读完存储层。

这次先把存储方法作为一个动作理解，不单独建卡或深入索引维护。无 trajectory_id 时的 read_batch 属于其他入口，本轮不读。

**3. 回复客户端，沿原调用返回**

```python
return {
    "success": bool(data),               # 列表非空才为 True。
    "mode": "trajectory",               # 本次是按轨迹编号读取。
    "data": data,                        # 核心：轨迹段字典列表。
    "meta_info": trajectory_store.stats(),  # 存储统计。
    "drained": drain,                    # 反映请求的 drain 标志。
}
```

`drained=True` 不保证找到了数据；比如 data=[] 时 success=False，drained 仍可以是 True。HTTP 返回成功与轨迹非空是不同判断。

客户端接到这个回复，通过 response.json() 解析成整个字典，最终由 generate 的 trajectory_payload 接住；其中 data 才是轨迹段列表。`data` 里的 tokens、full_logprobs、full_loss_mask 等仍是轨迹字段，转换为 Sample 属于 Step 008。

当前请求包含移除操作，不能假定重复请求还能取得同一份数据。本轮不扩大为通信失败恢复专题。

</details>

{{< reading-card-navigation >}}
