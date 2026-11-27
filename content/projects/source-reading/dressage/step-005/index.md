---
title: "005 · 已有环境怎样完成 Agent 注册准备"
weight: 6
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 本步目标

**环境已经取得后，为什么还要调用 register_agent，这次调用如何让服务端完成 Agent 运行准备？**

本步仍属于 generate 的注册准备段。旧短期卡已清空，不把 Paddock 和 Client 层当成已理解；先从调用现场建立输入、接收者与后续用途，再逐层进入实现。

### 2. 当前入口与边界

**先打开 generate:232–241 的注册调用，再进入 BlackboxAgentPaddock.register_agent。** 本轮不直接从 BlackboxServer.register 开始。

固定一个教学场景：init 已返回 state，已有可访问的 BlackboxServer，采用 Claude Code 首次注册。Agent 程序由运行环境提供是场景前提；安装位置保留为后续按需回查，不混入每个参数的解释。

先前的 state、lease、Paddock 只是可回顾背景，不要求读者一次记住所有字段。当前先回答：谁发起调用、手里已有何物、交给谁、调用结束后往哪里走。

### 3. 上层背景与本步阅读

#### 3.1 回到 generate：本步位于注册与执行前准备

本步与 init 是 generate 中的同级环节，因此继续使用 generate 作上层背景，而不把上一轮 init 内部的流程当作注册的父流程。下面继承同一份正常路径骨架，只标 Step 范围；本步内部编号从 3.2 开始。

```python
# Teaching skeleton: normal path, no prewarmed handle.
session_id = ensure_blackbox_session_id(...)
instance_id = _instance_id(...)
env_args = paddock_env_args_from_metadata(...)
initialized = False
paddock = None
try:
    proxy_client = get_proxy_client()
    handle = await claim_prewarm(...)
    ...  # Select the miss branch and renew session_id.
    paddock = get_paddock_from_env(...)
    state = await maybe_await(paddock.init(...))    # Step 004: environment preparation
    initialized = True

    # Step 005: Agent registration and pre-call preparation
    await maybe_await(paddock.register_agent(...))
    await execute_blackbox_cmds_for_stage(...)     # before_agent
    register_session_context = getattr(proxy_client, "register_session_context", None)
    if callable(register_session_context):
        await maybe_await(register_session_context(...))

    # End Step 005: call_agent belongs to the next execution scope
    call_payload = await maybe_await(paddock.call_agent(...))
    agent_response = agent_response_text(call_payload)

    await execute_blackbox_cmds_for_stage(...)
    await proxy_client.finalize_session(...)
    trajectory_payload = await proxy_client.read_trajectory(...)
    segments = trajectory_payload.get("data") or []
    result = multi_segment.expand_segments_to_samples(...)
    return result                                 # returned after finally
finally:
    if initialized and paddock is not None:
        schedule_terminate_paddock(...)
```

教学裁剪省略参数、会话标志及部分错误处理。Agent 运行期间的模型请求和后续回收仍在整体流程中，但不属于本步的注册准备。完整行为返回各自源码核对。

#### 3.2 本步调用骨架与阅读导航

本次从 [2.1 _execute_blackbox_cmd](#card-_execute_blackbox_cmd) 返回 [2] 的命令循环，再回到 generate。**最后停靠 [3] ProxyClient.register_session_context**，对应 generate:250–255 的调用处；[2.1] 内部的 paddock.execute_cmd 仍按接口交接理解。

[generate:232 的调用处](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L232) → **[BlackboxAgentPaddock.register_agent](#card-blackboxagentpaddock-register_agent)（本轮起点 [1]）**。

先在下面的 generate 片段定位 [1]，再进入 Paddock 方法。编号用于把调用位置与下方入口对应起来，不代表这些函数已经读过。

**本步在 generate 中的连续片段：**

```python
# 教学裁剪：保留注册及其后的实际调用顺序，省略参数。
await maybe_await(paddock.register_agent(...))       # [1] Agent 注册
await execute_blackbox_cmds_for_stage(...)          # [2] 执行前置命令
register_session_context = getattr(
    proxy_client, "register_session_context", None
)
if callable(register_session_context):
    context_owned = True
    await maybe_await(register_session_context(...)) # [3] Proxy 会话登记
# 本步停在后面的 call_agent 之前。
```

**从 [1] 进入 Paddock.register_agent：**

```python
# Paddock.register_agent:165–182，参数省略；self 是 Paddock 对象。
state = self._resolve_state(...)
lease = self._leases.get(state.trajectory_id)
endpoint = self._endpoint_for_state(...)
router = _validate_public_proxy_url(...)
blackbox_type = normalize_blackbox_type(...)
return await self._client.register_agent(...)       # [1.1] 交给客户端
```

此处 self._client 是 BlackboxServerClient。客户端发出的请求跨 HTTP 到达服务端；这段关系用调用图表示，不把服务端伪装成客户端内部的普通 Python 调用。具体 Agent 下钻固定以 Claude Code 为例。

```text
[1] BlackboxAgentPaddock.register_agent
  -> [1.1] BlackboxServerClient.register_agent
       -> [1.1.1] BlackboxServerClient._post_agent_with_retry
       == HTTP POST /v1/rollout/register ==>
          [1.2] register_rollout
            -> [1.3] BlackboxServer.register
                 -> [1.3.1] ClaudeCodeAdapter.initialize
                 <-
            <-
       <== HTTP response ==
  <- response dict
  -> generate continues at [2]
```

**编号对应的函数入口与返回位置：**

| 编号 | 源码入口 | 从哪里进入 | 返回后接哪里 |
| --- | --- | --- | --- |
| 1 | [BlackboxAgentPaddock.register_agent](#card-blackboxagentpaddock-register_agent) | generate:232 的注册调用 | generate:242 的 [2] |
| 1.1 | [BlackboxServerClient.register_agent](#card-blackboxserverclient-register_agent) | Paddock.register_agent:170 的 self._client 调用 | Paddock.register_agent 的 return |
| 1.1.1 | [BlackboxServerClient._post_agent_with_retry](#card-blackboxserverclient-_post_agent_with_retry) | 客户端 register_agent:88 | 返回 HTTP 响应，由 register_agent:95 解析 |
| 1.2 | [register_rollout](#card-register_rollout) | HTTP /v1/rollout/register 路由 | HTTP 回复返回 [1.1] |
| 1.3 | [BlackboxServer.register](#card-blackboxserver-register) | register_rollout:22 的 server.register 调用 | register_rollout 接收响应 |
| 1.3.1 | [ClaudeCodeAdapter.initialize](#card-claudecodeadapter-initialize) | server.register 中的 adapter.initialize 调用；仅列 Claude Code 分支 | 回到 server.register 保存绑定并继续处理 |
| 2 | [execute_blackbox_cmds_for_stage](#card-execute_blackbox_cmds_for_stage) | generate:242，stage 为 before_agent | generate:250 |
| 2.1 | [_execute_blackbox_cmd](#card-_execute_blackbox_cmd) | [2] 的 for 循环，传入其中一条 command | 返回 [2]，继续下一条命令 |
| **3 · 本步停止位置** | [ProxyClient.register_session_context](#card-proxyclient-register_session_context) | generate:255，仅接口存在时调用 | generate，随后将进入 call_agent |

Paddock 内遇到具体卡点时，再从相应调用处回查 [_resolve_state](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/paddock.py#L299) 或 [_endpoint_for_state](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/paddock.py#L311)，看完返回原语句之后；它们不另构成强制阅读清单。

**返回方向**：具体初始化返回服务端；服务端响应通过 HTTP 回到客户端；客户端的字典结果返回 Paddock，再回到 generate 的 [2]。这里描述的是一条注册调用链，不是多次独立注册。

**当前边界**：上方保留从 [1] 开始的完整调用链；本次从 initialize 返回后接续 [2]、[3]。服务端仍选首次成功注册路径；重绑定、重试、安装部署等只在必要时回查。每次展开保留原调用位置，结束后回到主链。本步最终停在 call_agent 之前。

当前 [1]、[1.1]、[1.1.1]、[1.2]、[1.3]、[1.3.1]、[2]、[2.1]、[3] 已链接实际接触后建立的函数卡；其余辅助入口仍链接固定版本源码。不会因图中出现函数名就提前建卡或标记掌握。

{{< step-reading-panes stage="Step 005: Agent registration" tables="0" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-blackboxagentpaddock-register_agent"><code>BlackboxAgentPaddock.register_agent</code></summary>

[`dressage/paddock/blackbox/paddock.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L232)

**使用场合**　generate 已取得环境和 state，接下来调用这个 Paddock 方法发起注册。

**具体内容**　从 state 找到环境入口，整理注册参数，交给 BlackboxServerClient；把客户端回复返回上层。

**本场景的输入与输出**

**整个函数的输入**：已有 state、任务/会话 ID、Agent 类型、后端选项与代理地址。本次未传的 router_api_path 默认 /v1，system_prompt_file 默认 None。self 是持有环境记录及 BlackboxServerClient 的 Paddock 实例。

**整个函数的输出**：客户端返回的注册响应字典；generate 只等待此调用正常完成，随后进入前置命令。本函数不返回新的 state，也不再次调用 provider.create。

**完整函数：当前先看 [1]**

执行语句来自源码，仅添加中文阅读注释。[2] 已补充地址方向的说明，Agent 类型整理及 [3] 客户端内部仍保留后续位置。

```python
async def register_agent(
    self,
    state: SandboxState | str,
    *,
    instance_id: str,
    session_id: str,
    router_url: str | None = None,
    blackbox_type: str = DEFAULT_BLACKBOX_TYPE,
    backend_options: Any = None,
    router_api_path: str = "/v1",
    system_prompt_file: str | None = None,
) -> dict[str, Any]:
    # [1] 当前展开：从 state 找到环境入口。
    state = self._resolve_state(state)
    lease = self._leases.get(state.trajectory_id)
    # endpoint.url：当前 sandbox 内的 BlackboxServer 地址，注册请求发给它。
    endpoint = self._endpoint_for_state(state, lease)
    # [2] 选择模型代理的上游地址，并整理 Agent 类型。
    # router_url：调用方这次指定的 Dressage Proxy 地址；它不是 sandbox 地址。
    # self._proxy_public_url：Paddock 构造时保存的默认 Proxy 地址。
    # 优先用 router_url，未传或为空时才用默认值；public 表示应从沙箱可访问。
    # 此处只检查 URL 格式等条件，不创建代理，也不发请求验证连通性。
    router = _validate_public_proxy_url(router_url or self._proxy_public_url)
    blackbox_type = normalize_blackbox_type(blackbox_type)
    # [3] 后续位置：把入口与注册参数交给客户端，返回它的回复。
    return await self._client.register_agent(
        endpoint,
        trajectory_id=state.trajectory_id,
        instance_id=instance_id,
        session_id=session_id,
        # 作为注册正文中的配置传给 sandbox，告诉它后续模型请求的上游地址。
        router_url=router,
        blackbox_type=blackbox_type,
        backend_options=merge_backend_options(blackbox_type, backend_options),
        server_config=_server_config_for_provider(self._provider.name, blackbox_type),
        router_api_path=router_api_path,
        system_prompt_file=system_prompt_file,
        sandbox_id=state.sandbox_id,
    )
```

**[1] 找到请求入口（165–167 行）**

1. 解析 state，按 trajectory_id 找回 Paddock 保存的 lease。
2. 优先取 lease 的 blackbox endpoint；没有时，用 state.sandbox_url 和空 headers 构造入口。

按需查看 [_resolve_state](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/paddock.py#L299)、[_endpoint_for_state](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/paddock.py#L311)；取得 endpoint 后回到 168 行。

**[2] 选出模型代理地址（168 行）**

1. **endpoint.url**：注册请求发往的沙箱服务地址。
2. **router**：优先用传入的 router_url，否则用构造时保存的 self._proxy_public_url。它指向 Dressage Proxy，作为配置告诉沙箱“后续模型请求去哪里”。

此处只检查地址格式等条件，不发送网络请求；随后继续整理 Agent 类型并交给客户端。

</details>

<details>
<summary id="card-blackboxserverclient-register_agent"><code>BlackboxServerClient.register_agent</code></summary>

[`dressage/paddock/blackbox/client.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/client.py#L60)

**使用场合**　Paddock 已找到 endpoint，准备好身份和 Agent 配置，调用客户端把信息发出去。

**具体内容**　组装 payload，补可选字段，发送注册请求并等待回复，返回解析后的响应字典。

**本场景的输入与输出**

**输入**：endpoint（目标 URL 与请求头）、trajectory_id、instance_id、session_id、router_url、blackbox_type、backend_options、server_config。当前父函数未另指定时，router_api_path 为 /v1，system_prompt_file 为 None，sandbox_id 来自 state。

**输出**：response.json() 得到的注册响应字典，原样交回 Paddock；再上层的 generate 只等待调用正常结束，没有另存此字典。这里不会返回新 sandbox 或新 state。

**完整函数（中文注释对应三个动作）**

```python
async def register_agent(
    self,
    endpoint: SandboxEndpoint,
    *,
    trajectory_id: str,
    instance_id: str,
    session_id: str,
    router_url: str,
    blackbox_type: str,
    backend_options: Any,
    server_config: dict[str, Any],
    router_api_path: str = "/v1",
    system_prompt_file: str | None = None,
    sandbox_id: str | None = None,
) -> dict[str, Any]:
    # [1] 将传入的注册参数装成要发送的字典。
    payload = {
        "blackbox_type": blackbox_type,
        "router": router_url,  # 模型代理地址是正文中的配置，不是本次请求目标。
        "router_api_path": router_api_path,
        "bound_instance_id": instance_id,
        "bound_session_id": session_id,
        "backend_options": backend_options,
        "server_config": server_config,
    }
    # 两个可选字段：满足条件时才加入正文。
    if sandbox_id:
        payload["bound_sandbox_id"] = sandbox_id
    if system_prompt_file is not None:
        payload["system_prompt_file"] = system_prompt_file
    # [2] 向 endpoint.url 对应的沙箱服务发送 POST，并等待回复。
    response = await self._post_agent_with_retry(
        endpoint,
        "/v1/rollout/register",
        json=payload,  # HTTP 请求正文；发送时编码成 JSON。
        operation="register_agent",
        trajectory_id=trajectory_id,
    )
    # [3] response 是收到的回复，解析正文后交回 Paddock。
    return response.json()
```

**当前只抓住这三点**

1. payload 是 Python 字典形式的请求内容；JSON 中的 bound_session_id 来自传入的 session_id，没有在这里新建编号。
2. POST 目标由 endpoint.url 和 /v1/rollout/register 组成，携带 endpoint.headers。正文中的 router 是给对方的模型代理配置；trajectory_id 另交给请求辅助函数，不是此 payload 的字段。
3. await 等待回复；response.json() 解析收到的正文。请求重试策略和服务端初始化暂不在这里展开。

**怎样从发送端找到接收端**

跨 HTTP 的阅读依据是“请求方法 + URL 路径”，不是 Python 直接调用或文件名相似。

1. 本函数传给 _post_agent_with_retry 的 path 是 /v1/rollout/register。
2. _post_agent_with_retry 将 endpoint.url 与 path 拼接；[post_json_with_retry](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/common/http_retry.py#L55) 实际执行 client.post(...)，所以请求是 POST /v1/rollout/register。
3. 在服务端搜索同一路径，找到 [api/rollout.py:18](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/api/rollout.py#L18) 的 @router.post("/v1/rollout/register", ...)，其处理函数就是 register_rollout。
4. [app.py:117](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/app.py#L117) 用 app.include_router(rollout_router) 挂载这组路由，没有另加路径前缀；api/__init__.py 将 rollout.py 的 router 导出为 rollout_router。

因此下一入口是 register_rollout，它内部才直接调用 server.register(payload)。operation="register_agent" 不是路由选择依据。这里仅核对源码中的收发映射，没有实际发送网络请求。

</details>

<details>
<summary id="card-blackboxserverclient-_post_agent_with_retry"><code>BlackboxServerClient._post_agent_with_retry</code></summary>

[`dressage/paddock/blackbox/client.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/client.py#L330)

**使用场合**　register_agent 已准备好注册正文 payload，委派本函数发送。

**具体内容**　组合请求地址、正文、请求头与重试设置，交给 post_json_with_retry；等待并返回 HTTP 响应对象。

**本场景的输入与输出**

全文只跟随这一次注册请求：endpoint.url="https://sandbox-a.example/"、endpoint.headers={}、path="/v1/rollout/register"。json 接收调用者已组装的 payload；operation="register_agent"、trajectory_id="run-a" 随同传给下层作请求上下文。

| 在这次调用中的位置 | 具体是什么 |
| --- | --- |
| 要发送的正文 | json 参数中的 payload 字典；本函数不改写其业务字段 |
| 拼接出的目标 | **POST https://sandbox-a.example/v1/rollout/register** |
| 接手网络操作的函数 | post_json_with_retry；真正的 client.post(...) 在它内部 |
| 本函数的输出 | 下层返回的同一个 **httpx.Response 对象** |
| 回到 register_agent | 调用者执行 response.json()，才得到解析后的正文，例如注册响应字典 |

地址和 ID 是教学值，未发送真实请求；不编造响应内容。失败会按下层规则重试或抛出，不保证每次都有正常响应。

**完整源码与就地说明**

```python
async def _post_agent_with_retry(
    self,
    endpoint: SandboxEndpoint,
    path: str,
    *,
    json: dict[str, Any],
    operation: str,
    trajectory_id: str,
) -> httpx.Response:
    # 读取尝试次数、等待时间等设置，随后一起传给下层。
    max_attempts, initial_delay, max_delay, jitter_fraction = self._retry_config()
    # 下层负责发送 POST 和按规则重试；本函数等待并原样返回 HTTP Response。
    return await post_json_with_retry(
        self._client,  # 已有的 httpx.AsyncClient。
        f"{endpoint.url.rstrip('/')}{path}",  # 服务地址去尾斜杠，再接接口路径。
        json=json,  # 调用方的 payload，交给 HTTP 客户端编码成 JSON 正文。
        operation=operation,
        trajectory_id=trajectory_id,
        max_attempts=max_attempts,
        initial_delay=initial_delay,
        max_delay=max_delay,
        jitter_fraction=jitter_fraction,
        log_prefix="blackbox server",
        logger=logger,
        headers=endpoint.headers,  # 使用该服务入口附带的请求头。
    )
```

**下一跳怎样确定：从发送路径找到接收函数**

下面按实际定位过程读。第一段是调用节选，省略号表示其余参数省略；完整调用仍保留在本卡上方。

1. **先看调用时传了什么路径。**

   ```python
   response = await self._post_agent_with_retry(
       endpoint,
       "/v1/rollout/register",
       ...
   )
   ```

这就确定了要查找的接口路径。

2. **进入辅助函数，确认实际发送方式。**

   本函数用 `f"{endpoint.url.rstrip('/')}{path}"` 拼出完整 URL，下层 [post_json_with_retry](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/common/http_retry.py#L55) 实际执行：

   ```python
   response = await client.post(url, json=json, headers=headers)
   ```

所以接下来要找的是：**谁处理 POST /v1/rollout/register？**

3. **在服务端搜索相同的方法和路径。**

   搜索该路径，就能找到 register_rollout 函数卡 的接收函数：

   ```python
   @router.post("/v1/rollout/register", response_model=RegisterResponse)
   async def register_rollout(request: Request, payload: RegisterRequest) -> RegisterResponse:
       server = request.app.state.server
       async with server.request_scope():
           response, _ = await server.register(payload)
       response.request_id = request.state.request_id
       return response
   ```

POST 与路径都匹配，处理函数就是 register_rollout。[app.py:117](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/app.py#L117) 还通过 `app.include_router(rollout_router)` 将这组路由挂载到应用，没有另加路径前缀。

这是源码阅读的定位顺序。程序运行时，服务端处理发生在客户端 await 等待期间，不是在客户端收到回复后才开始。

</details>

<details>
<summary id="card-register_rollout"><code>register_rollout</code></summary>

[`blackbox_server/api/rollout.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/api/rollout.py#L18)

**使用场合**　客户端的 POST /v1/rollout/register 到达 BlackboxServer 应用，FastAPI 选中这个路由函数。

**具体内容**　取得现有服务对象，将解析后的注册正文交给 server.register，补齐请求编号后返回响应。

**本场景的输入与输出**

| 输入 | 当前含义 |
| --- | --- |
| request: Request | FastAPI 的 HTTP 请求对象，可取得应用中的 server 和本次 request_id |
| payload: RegisterRequest | 从 JSON 正文解析的注册数据，含 blackbox_type、router、bound_session_id 等 |

沿用一个注册场景：payload 中 blackbox_type="claude_code"、bound_session_id="run-a"、bound_instance_id="question-1"、router="http://proxy.example:8800"；其余字段按调用者提供的配置及模型默认值处理。地址和 ID 是教学示意，未发出真实请求。

**输出**：server.register 返回的 RegisterResponse，路由给它补上本次 HTTP request_id，再交给 FastAPI 序列化。它不是客户端的 httpx.Response；HTTP 回复到客户端后，客户端才得到那个网络响应对象。

**完整函数（仅增加中文注释）**

```python
@router.post("/v1/rollout/register", response_model=RegisterResponse)
async def register_rollout(request: Request, payload: RegisterRequest) -> RegisterResponse:
    # 取得应用启动时已经创建的 BlackboxServer 对象。
    server = request.app.state.server
    # 记录这次 HTTP 请求正在处理，退出时撤销计数。
    async with server.request_scope():
        # 实际注册交给 server.register；第二项是本路由不使用的复用标记。
        response, _ = await server.register(payload)
    # 补上本次 HTTP 请求编号，不是 rollout 的 session_id。
    response.request_id = request.state.request_id
    # FastAPI 会把这个响应对象转换为 HTTP 响应正文。
    return response
```

request.app.state 和 request.state 是 Web 框架的上下文容器，均不是之前的 SandboxState。server 在应用创建时放入 app.state；request_id 由请求中间件生成。request_scope 只维护在途请求计数，本轮不展开其内部。

**下一处：沿 server.register(payload) 下钻**

**下一函数是 BlackboxServer.register:241。** 先读首次注册成功的路径，观察它怎样选择适配器、安排初始化并生成响应；读到 adapter.initialize 再决定如何进入具体 Agent 实现，不同时展开全部辅助函数。

服务端返回 (RegisterResponse, bool)，第二项表示是否复用了相同注册绑定，当前路由用 _ 忽略它。结果回来后继续本函数的 request_id 赋值和 return，最后回到客户端。

</details>

<details>
<summary id="card-blackboxserver-register"><code>BlackboxServer.register</code></summary>

[`blackbox_server/core/server.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/core/server.py#L241)

**使用场合**　HTTP 路由收到注册正文，解析成 RegisterRequest，交给这个已有的 BlackboxServer 对象处理。

**具体内容**　选出 Agent 适配器，准备运行绑定并等待适配器初始化，建立会话记录、设为 READY，返回注册响应。另有重复注册、重绑定和失败分支。

**本场景的输入与输出**

只看首次成功注册：服务端已经启动，所选 Agent 程序已由部署提供，还没有旧绑定。以下是教学输入，不是实际网络请求：

```python
request = RegisterRequest(
    blackbox_type="claude_code",
    router="http://proxy.example:8800",
    bound_session_id="run-a",
    bound_instance_id="question-1",
    bound_sandbox_id="sandbox-a",
    backend_options={},
)
```

**返回**：(RegisterResponse, False)。False 表示本次没有直接复用已有的相同注册。response 中有 READY 状态、绑定资料、能力及生效配置；request_id 先为空，由外层路由补入 HTTP 请求编号。

| 首次注册前 | 正常完成后 |
| --- | --- |
| 没有本次 Agent 适配器 | self._adapter 保存已初始化的 ClaudeCodeAdapter |
| 没有本次运行绑定 | self._binding_context 保存运行目录、会话/任务标识及配置等资料 |
| 没有 run-a 的会话记录 | SessionStore 中建立对应的活动会话 |
| 服务端为 IDLE | 经 INITIALIZING 变成 READY，并启动监测 |

**先看正常路径的三个动作**

下面是按原执行顺序摘出的核心语句，各段不是完整函数；参数 ... 表示省略。配置解析、能力检查、锁及异常包装在末尾完整源码中保留，本轮不展开。

**1. 选定负责本次 Agent 的适配器。**

```python
adapter = create_adapter(request.blackbox_type)  # 按类型选适配器；本例得到 ClaudeCodeAdapter。
capabilities = await adapter.capabilities()      # 取得它支持的能力，供后续检查和响应使用。
```

这里选择的是 Agent 适配器，不是创建沙箱的 provider。

**2. 建立运行资料，并等待适配器初始化。**

```python
self._state = ServerState.INITIALIZING             # 标记服务端正在进行注册初始化。
self._binding_request_fingerprint = fingerprint   # 保存本次配置指纹，用于辨认重复注册。
new_binding_context: BindingContext | None = None # 先留空，后面接住本次运行资料。
# 进入原函数的 try 块，以下保留其正常路径。
await self._teardown_current_binding(reset_sessions=reset_sessions) # 清理旧绑定；本例没有旧绑定。
new_binding_context = self._build_binding_context(...) # 准备运行目录及本次身份、地址和配置。
self._adapter = adapter                          # 把选出的适配器设为当前服务使用的适配器。
await self._adapter.initialize(new_binding_context) # 将资料交给适配器，等待具体运行准备完成。
```

Claude Code 的 initialize 会准备目录、模型请求代理和配置文件，并检查程序可用；不是安装 CLI 或开始解题。

这里的结果类型叫 **BindingContext**，构造它的函数叫 _build_binding_context。它包含 binding（本次身份、运行目录、代理地址、后端选项等）和 effective_config（生效的服务端配置），交给 adapter.initialize 使用；它不是模型的聊天历史。

**3. 从 initialize 返回：保存结果，准备会话，再返回 READY。**

```python
self._binding_context = new_binding_context     # 保存初始化成功的本次运行绑定。
self._capabilities = capabilities               # 保存适配器能力说明。
self._effective_config = effective_config       # 保存本次实际生效的服务端配置。
await self._ensure_bound_session_initialized()  # 按绑定的会话 ID 建立或取得会话记录。
self._state = ServerState.READY                 # 标记准备就绪，可以接收后续任务消息。
self._start_monitoring()                        # 启动后端健康状态监测。
return self._build_register_response(), False   # 返回注册结果；False 表示本次不是直接复用。
```

READY 表示注册准备成功；本函数尚未提交题目的 messages。

这里 self 已回到 BlackboxServer。前三个赋值让服务端保存本次配置；会话准备按绑定的 session_id 建立或取得 SessionContext。返回的 False 表示本次不是直接复用旧注册，不表示失败。响应经 register_rollout、HTTP 客户端和 Paddock 返回 generate；generate 不保存这份返回字典，而是继续执行 before_agent。

**下一处与返回位置**

| 需要进入哪里 | 为什么在这里进入 | 返回哪里 |
| --- | --- | --- |
| ClaudeCodeAdapter.initialize:291 | 看清目录、代理和配置具体怎样被准备出来 | 回到本函数保存 _binding_context 的语句 |
| [_build_binding_context:1280](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/core/server.py#L1280)，仅按需回查 | 如果不清楚运行资料里有什么 | 回到 adapter.initialize 的入参 |

initialize 已经单独接触，本轮沿第 3 段返回 generate。下一处是 execute_blackbox_cmds_for_stage，只展开 before_agent；辅助函数继续按需回查。

</details>

<details>
<summary id="card-claudecodeadapter-initialize"><code>ClaudeCodeAdapter.initialize</code></summary>

[`blackbox_server/adapters/claude_code.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/adapters/claude_code.py#L291)

**使用场合**　BlackboxServer 选中 Claude Code，传入已构造的 BindingContext。

**具体内容**　读取配置，准备目录和提示文件，启动本地代理，写配置并检查程序。

**沿代码看输入怎样被使用、准备结果留在哪里**

保留完整函数，只增加阅读注释。先看首次成功初始化的路径：服务已启动，Claude 程序已安装，输入是 BindingContext；不需要先记住示例 ID 或具体目录值。

```python
async def initialize(self, binding_context: BindingContext) -> None:
    # 保留服务端传来的本次运行资料，后续操作还会使用。
    self._binding_context = binding_context
    # 从输入资料中取出后端选项，解析成 Claude Code 配置。
    options = self._parse_options(binding_context.binding.backend_options)
    _validate_claude_code_runtime_options(options)  # 不允许的配置在这里报错。
    self._options = options  # 保存给后续写配置、启动 Claude 时使用。

    # 从输入资料中取得本次文件的根目录；Path 本身不创建目录。
    runtime_dir = Path(binding_context.binding.runtime_dir)
    self._prepare_runtime_dirs(runtime_dir)  # 实际准备配置、日志、临时文件等子目录。
    # 有系统提示配置时准备相应文件；没有时得到 None。
    system_prompt_path = self._prepare_system_prompt(binding_context, options)

    # 使用 context 的上游地址、会话标识等启动沙箱内代理，并等待它可访问。
    # 启动的是本地 RolloutLLMProxy；外部 Dressage Proxy 需已由部署提供。
    await self._start_proxy(binding_context, options)
    assert self._proxy_port is not None  # 辅助方法已保存实际监听端口。

    # 确定本次 Claude 配置文件的路径，再建立配置转换器。
    settings_path = runtime_dir / "home" / ".claude" / "settings.json"
    self._compiler = ClaudeCodeConfigCompiler(
        options=options,
        settings_path=settings_path,
        system_prompt_path=system_prompt_path,
    )
    # 真正把权限、压缩等配置写入磁盘；不是安装 Agent 程序。
    settings_path.write_text(
        json.dumps(self._compiler.build_settings(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 另写一个路径记录文件，内容是 settings.json 的文件路径。
    run_dir = runtime_dir / "run"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "claude_code.settings").write_text(
        str(settings_path), encoding="utf-8"
    )

    # 找到本次使用的 Claude 程序；找不到就清理并报错，不会自动安装。
    executable = options.resolved_executable()
    if self._resolve_executable(executable) is None:
        await self.shutdown()
        raise BackendProcessError(
            f"claude code binary not found. Set CLAUDE_CODE_BIN or install Claude Code. ({executable})"
        )

    # 正常走到这里，隐式返回 None；结果已保存在对象、文件和代理服务中。
    # 返回 BlackboxServer.register，继续保存绑定、建立会话并设置 READY。
```

**读完返回**：BlackboxServer.register 中 await initialize 之后的语句。此时尚未提交题目消息，也尚未完成整个注册流程。

</details>

<details>
<summary id="card-execute_blackbox_cmds_for_stage"><code>execute_blackbox_cmds_for_stage</code></summary>

[`dressage/paddock/blackbox/execute_hooks.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/execute_hooks.py#L77)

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

**使用场合**　当前位于 Agent 开始处理题目之前。外层从 before_agent 计划中取出一条 BlackboxExecuteCmd，连同已有的 paddock/state、会话 ID 和 metadata 传进来。这里执行的是配置中指定的准备或检查动作。

**具体内容**　取出 command.cmd，通过 Paddock 把命令交给沙箱内的 BlackboxServer 执行；接住结果或异常，写入 metadata；必须成功的命令失败时中止后续流程。例如配置了 `mkdir -p /tmp/task-input`，就是在沙箱里创建这个目录。此命令只是用途示意，实际内容取自本次命令计划。

**本场景的输入与输出：沿正常路径读三步**

当前是 before_agent。paddock/state 指向已经准备好的环境，command 是解析计划时得到的一条命令记录，不是整个计划。它携带 cmd、timeout、required 等信息。

正常返回值是 **None**；命令的结果保存在传入的 metadata 中。下面三段是原函数正常路径节选；完整函数与异常分支保留在后面。

**1. 发出这一条命令，等待结果（161–173）**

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

这次调用的去向是：

1. 当前 paddock 是 BlackboxAgentPaddock，局部变量 execute_cmd 指向它的 execute_cmd 方法。
2. Paddock 根据 state 找到已有沙箱的 endpoint，交给 BlackboxServerClient。
3. 客户端向该沙箱的 `POST /v1/sessions/{session_id}/execute_cmd` 发送命令，接收服务端回复。本函数等待这次调用返回，再处理 cmd_result。

因此，命令执行目标在沙箱里；本函数本身承担调用与结果处理。客户端请求依据见 [BlackboxServerClient.execute_cmd:236](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/client.py#L236)。

`cmd_result` 是该接口返回的命令结果。即使请求正常返回，命令仍可能具有非零退出码或超时标记；第 3 步才据此决定是否中止。

**2. 整理结果，并追加到本次 metadata（203–212）**

```python
# 保留结果字段，并按配置整理/截断 stdout、stderr。
result_summary = _execute_cmd_result_summary(cmd_result, stdout_limit=command.stdout_limit)
record = {
    "stage": command.stage,
    "name": command.name,
    "cmd": command.cmd,
    "timeout": command.timeout,
    "required": command.required,
    "cmd_result": result_summary,
}
# 没有列表就建一个，再把本条记录追加进去；不覆盖之前的命令记录。
metadata.setdefault("execute_cmds", []).append(record)
```

记录把“执行了什么”和“返回了什么”放在一起。后面即使命令被判为必须中止的失败，这条记录也已经追加。

**3. 判断失败是否应阻止后续流程（214–219）**

```python
if command.required and _execute_cmd_failed(result_summary):
    raise RuntimeError(
        "required execute_cmd failed: "
        f"name={command.name} returncode={result_summary.get('returncode')} "
        f"timed_out={result_summary.get('timed_out')}"
    )
# 没有抛出异常就隐式返回 None，外层继续下一条命令。
```

这里用到的失败谓词只有一行：

```python
return result.get("returncode") != 0 or result.get("timed_out") is True
```

1. required=True 且失败：记录后抛异常，外层循环停止。
2. required=False：结果保留，但不会因为非零退出码或超时标记而在此抛异常。
3. 正常成功：返回外层循环，继续下一条；本阶段全部完成后回到 generate:250。

**返回与按需回查**

| 位置 | 本轮边界 |
| --- | --- |
| [BlackboxAgentPaddock.execute_cmd:203](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/paddock.py#L203) | 先确认它将已有 state 对应到 endpoint，再委派客户端；不继续展开完整 HTTP/进程链 |
| [_execute_cmd_result_summary:222](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/execute_hooks.py#L222) | 按结果整理工具理解，不另建卡 |
| 返回外层循环 | 本条返回 None 后执行下一条；全部结束才返回 generate |

</details>

<details>
<summary id="card-proxyclient-register_session_context"><code>ProxyClient.register_session_context</code></summary>

`dressage/proxy/proxy_client.py`

**使用场合**　generate 已注册 Agent 并完成 before_agent，准备开始执行任务。

**具体内容**　POST session_id，检查 HTTP 成功状态，返回解析后的 JSON。

</details>

{{< reading-card-navigation >}}
