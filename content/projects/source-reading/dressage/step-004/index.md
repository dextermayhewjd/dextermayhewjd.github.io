---
title: "004 · 环境需求怎样变成可使用的 state"
weight: 5
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 本步目标：环境需求怎样变成可使用的 state

承接 Step 003：未命中后的会话 ID 与 Paddock 操作对象已准备好。init 已在原步骤读过，本次只回顾输入到输出的交接：**已有 session_id、环境类型和环境参数，Paddock 怎样取得环境，并把访问资料 state 返回给 generate？**

1. **输入变成需求**：session_id、env_type、env_args 怎样组成 spec。
2. **需求换成环境资料**：provider 返回 lease，取得 endpoint，并按配置检查健康。
3. **资料交回上层**：保存 lease/state，返回 state 给 generate，再接到 register_agent。

本次能把这三项接起来即可，不重读全部辅助函数。具体 provider、类字段与取消处理按疑问回查；Agent 注册是下一处新内容，当前不展开。

### 2. 主读入口与必要背景

主读函数：[BlackboxAgentPaddock.init](#card-blackboxagentpaddock-init)。沿用本步已有短期卡，不重新生成；早期讨论来源与编号历史保留。

入口场景是 generate 未领取到预热环境，进入 init 的正常路径；Paddock 对象与 provider 已由配置准备。原阅读已覆盖 provider 的共同约定，local_bwrap 仅作数据交接例子，本次不用重走其实现。Kubernetes 后端需要另外实现，没有实际运行。这里读的是 64 行的业务方法 init；35 行的 __init__ 只在需要辨认对象字段时回查。

| 进入本步时已有 | 本步先怎样理解 |
| --- | --- |
| session_id | Step 003 未命中分支更新后的执行身份；作为 init 的 traj_id 参数传入 |
| env_type、env_args | 环境需求；具体资源由配置的 provider 提供 |
| paddock | 持有 provider 和服务客户端的操作对象，不等同于实际沙箱 |
| state | init 将返回的访问资料；调用方随后用它注册 Agent |

### 3. 上层背景与本步阅读

#### 3.1 承接上一轮的 generate 骨架：本步在环境准备处

1. **Step 003 已准备**：更新后的会话 ID，以及可调用 init 的 Paddock 对象。
2. **Step 004 本次回顾**：把环境参数交给 init，取得并保存环境资料，返回 state。
3. **Step 005 下一候选**：使用同一份 state 注册 Agent；本次只定位交接，不展开注册实现。

下面沿用上一轮 generate 的完整正常路径骨架，仅更换阅读标注。**3.1 中只标 Step 004 所处的范围，不再出现上一轮的内部阅读编号，也不展开 init 内部。**

```python
# 教学裁剪：预热未命中的正常路径。
session_id = ensure_blackbox_session_id(...)
instance_id = _instance_id(...)
env_args = paddock_env_args_from_metadata(...)
initialized = False
paddock = None
try:
    proxy_client = get_proxy_client()
    handle = await claim_prewarm(...)
    ...  # 进入未命中分支并更新会话 ID，前一步已说明。
    paddock = get_paddock_from_env(...)
    state = await maybe_await(paddock.init(...))    # Step 004：回顾环境初始化
    initialized = True

    await maybe_await(paddock.register_agent(...))
    await execute_blackbox_cmds_for_stage(...)     # 执行 Agent 运行前的命令
    register_session_context = getattr(proxy_client, "register_session_context", None)
    if callable(register_session_context):
        await maybe_await(register_session_context(...))

    call_payload = await maybe_await(paddock.call_agent(...))
    agent_response = agent_response_text(call_payload)

    await execute_blackbox_cmds_for_stage(...)
    await proxy_client.finalize_session(...)
    trajectory_payload = await proxy_client.read_trajectory(...)
    segments = trajectory_payload.get("data") or []
    result = multi_segment.expand_segments_to_samples(...)
    return result                                 # 执行 finally 后才真正返回
finally:
    if initialized and paddock is not None:
        schedule_terminate_paddock(...)
```

这是教学裁剪，保留所选正常路径与回收位置，省略参数、日志、失败包装和未完成会话的清理。Agent 的模型请求与 Proxy 记录仍发生在等待 call_agent 期间，跨进程细节可回到最外层全图查看。finally 安排后台回收，不保证远端清理已在函数返回前完成。

从这张图可以直接定位三件事：

1. init 的输入已经由 generate 准备好，本步进入的是环境未命中的路径。
2. init 返回 state；generate 随后将 initialized 设为 True，再进入 register_agent。
3. Agent 执行、轨迹读取、样本转换和退出安排仍在图中，但本轮不展开这些部分。

#### 3.2 本次回顾顺序：沿已有 init 卡接回 state

**原步骤已按共同接口与正常路径收束，见任务交接总结。本次先回顾下面的 1、2、3 三个主阶段；2.1–2.3 和类卡仅在有具体疑问时打开。** 不把已有材料重新变成必读清单，终点仍是 init 返回 state 给 generate。

**从这里才开始本步内部的 1、2、3。** 三个编号对应同一个 init 方法中的处理阶段，不是三个新函数，也不是三个新 Step。

```python
# 教学裁剪：正常初始化路径，省略异常处理。
env_args = {**(env_args or {}), **kwargs}           # [1] 整理环境需求
spec = SandboxSpec(...)

create_task = asyncio.create_task(                # [2] 取得环境
    self._provider.create(spec),                 # [2.1] provider 接口约定
    name=f"sandbox-create:{traj_id}",
)
lease = await asyncio.shield(create_task)
endpoint = lease.endpoints.get("blackbox")
if endpoint is None:
    endpoint = await self._provider.get_public_url(...)  # [2.2] 缺少入口时才调用
    lease.endpoints["blackbox"] = endpoint
endpoint = endpoint.normalized()             # [2.3] 整理入口并检查健康
if self._wait_health:
    await self._client.health(endpoint)

state = SandboxState(...)                        # [3] 保存并返回资料
# self 是当前 BlackboxAgentPaddock 实例；这两个实例字典由 __init__ 创建
self._leases[traj_id] = lease  # 只写入/更新本次 traj_id 的 lease，保留其他键
self._states[traj_id] = state  # 同一 traj_id 对应本次 state，可与其他轨迹并存
return state  # 交回本次结果；两个字典仍由这个 Paddock 对象持有
```

**对象归属**：一次 init 调用只处理一个 traj_id；同一个 BlackboxAgentPaddock 实例可被复用，多次 init 可以登记多个不同的 traj_id。这两个字典属于实例，不是所有实例共享的类变量。字段创建与复用依据见 [init 卡的记录归属说明](#card-blackboxagentpaddock-init)。

同样是正常路径的教学骨架；两处异常清理被省略，缺少地址时回查 provider 的分支及健康检查条件仍保留。具体实参和完整语句在 init 函数卡中查看。

| 本步内部顺序 | 进入哪段源码 | 当前要理解的关系 | 结果交给哪里 |
| --- | --- | --- | --- |
| 1. 整理环境需求（回顾） | [init 71–85 行：卡片第 1 段](#card-blackboxagentpaddock-init) | traj_id、env_type、env_args 怎样组成 spec，服务端口需求写在哪里 | spec 交给 provider.create |
| 2. 取得环境与服务入口（回顾） | [init 86–116 行：卡片第 2 段](#card-blackboxagentpaddock-init) | lease 是什么、endpoint 从哪里来、何时检查健康 | 环境记录与服务地址交给 state 构造 |
| 2.1 create 的共同约定（按需） | [create 方法卡](#card-sandboxprovider-create)；[接口总览](#card-sandboxprovider)；[SandboxProvider 源码](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/sandbox/provider.py#L15) | 创建请求、资源记录、服务入口、就绪与失败清理怎样交接 | 回到 init 接收 lease，继续 endpoint 与 state |
| 2.2 get_public_url（按需回查条件分支） | [get_public_url 方法卡](#card-sandboxprovider-get_public_url) | 已有 lease、端口和服务名怎样交回 Endpoint；为何已有入口时跳过调用 | 回到 init 回填入口，再整理与检查健康 |
| 2.3 入口整理与健康检查（按需） | [init 114–116 行](#card-blackboxagentpaddock-init)；[health 函数卡](#card-blackboxserverclient-health) | normalized 不发请求；按开关访问 /health；正常结束才继续 | 回到第 3 段构造 state |
| 3. 保存资料并交付（回顾） | [init 117–151 行：卡片第 3 段](#card-blackboxagentpaddock-init) | 单次 init 返回一个 state；同一 Paddock 实例按 traj_id 保存多份 lease/state | state 返回 generate，随后用于注册 Agent |

第一段涉及的数据类型可在 [SandboxSpec](#card-sandboxspec) 与 [SandboxServiceSpec](#card-sandboxservicespec) 两张类卡中回查。看清字段后返回 init 第 1 段；它们是本步的辅助入口，不新增阅读阶段。

2.1 与 2.2 是第 2 段内的 provider 接口阅读；2.3 回到调用方继续处理，均不代表新增 Step。local_bwrap create已移到 references，只取数据交接，不追踪管理器和槽位池内部。

第二段涉及 [SandboxLease 与 endpoint](#card-sandboxlease)；第三段返回 [SandboxState](#card-sandboxstate)。本轮关于 shield 的疑问见 [init 的取消分支](#card-blackboxagentpaddock-init)，不改变三段主线。

**停止位置**：能把“环境需求 → 环境及服务入口 → state → generate”连起来，并区分 Paddock 操作对象、实际环境和返回的访问资料。代码中的每个调用不自动成为必读子函数。

**读完返回**：[generate 的环境取得段](#card-generate)，接住 state 并设置 initialized=True；然后回到[注册段](#card-generate)。下一处新内容见 [Step 005：注册准备](/projects/source-reading/dressage/step-005/)，首读 BlackboxAgentPaddock.register_agent；不会因本次更新 scope 自动开始其源码阅读。

{{< step-reading-panes stage="state = await maybe_await(paddock.init" tables="1" flow="dressage/topics/01-native-agent-rollout/steps/step-004-paddock-environment-preparation" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-blackboxserverclient-health"><code>BlackboxServerClient.health</code></summary>

[`dressage/paddock/blackbox/client.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/client.py#L49)

**使用场合**　init 已取得 endpoint，且 _wait_health=True。

**具体内容**　带请求头访问该服务的 /health，等待响应，检查 HTTP 状态，返回响应内容。

**本场景的输入与输出**

| 内容 | 本场景含义 |
| --- | --- |
| 输入 endpoint | 已有的服务 URL 和 headers；不是创建沙箱的请求 |
| 请求 | GET 到 endpoint.url 去掉尾部斜杠后的 /health 路径，携带 endpoint.headers |
| 正常返回 | 响应解析后的 JSON；不能解析为 JSON 时返回文字摘要字典。init 不使用返回内容，只等待调用正常结束 |
| 失败 | 网络或 HTTP 错误向外抛出；init 不继续正常构造 state，而是进入异常清理 |

完整短函数：

```python
async def health(self, endpoint: SandboxEndpoint) -> dict[str, Any]:
    response = await self._client.get(
        f"{endpoint.url.rstrip('/')}/health",
        headers=endpoint.headers,
    )
    response.raise_for_status()
    try:
        return response.json()
    except ValueError:
        return {"ok": True, "text": response.text}
```

1. await 等待请求完成，不是只发出请求就继续。
2. raise_for_status 检查 HTTP 状态；代码没有额外校验 JSON 中的 ok 等业务字段，也没有轮询重试。
3. 成功后回到 init 的 state 构造段。_wait_health=False 时，调用方直接跳过本方法。

</details>

<details>
<summary id="card-sandboxprovider-get_public_url"><code>SandboxProvider.get_public_url</code></summary>

[`dressage/sandbox/provider.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/sandbox/provider.py#L26)

**使用场合**　create 已返回 lease，但 init 没有从 lease.endpoints 中取得 blackbox 入口，需要向同一个 provider 补取服务地址。

**具体内容**　输入已有 lease、服务端口和可选服务名，约定返回 SandboxEndpoint。后端如何查询、暴露或转发该入口属于具体实现，本页只读共同交接。

**本场景的输入与输出**

**1. 完整接口声明**

```python
async def get_public_url(
    self,
    lease: SandboxLease,
    *,
    port: int,
    service_name: str | None = None,
) -> SandboxEndpoint:
    """Return a public endpoint for a service/port in the sandbox."""
```

这是 Protocol 方法声明，不能从这个方法体读到 Kubernetes、E2B 或本地网络的实现。

**2. 输入：已有环境与目标服务**

| 参数 | 本次实参 | 用途 |
| --- | --- | --- |
| self | Paddock 持有的具体 provider 实例 | 找到提供这个环境的后端 |
| lease | 上一次 create 返回的 SandboxLease | 指向已有环境，保留资源标识和后端操作资料 |
| port | spec.services[0].port | 此次黑盒服务需求指定的端口 |
| service_name | "blackbox" | 指明要取得哪项服务的入口；协议允许省略为 None，但当前调用显式传入 |

SandboxLease 是一份环境记录，包含身份、能力、后端资料以及可能已经存在的 endpoints；SandboxEndpoint 则只描述其中一项服务的访问方式。

**3. 输出：该服务的访问入口**

| 返回对象的字段 | 本次用途 |
| --- | --- |
| endpoint.url | 供调用方访问本次沙箱的 blackbox 服务；不是创建沙箱的管理 API |
| endpoint.headers | 访问入口时可能需要的认证或转发请求头，可为空字典 |

方法名称中的 public 不要求地址一定能从互联网匿名访问，也不要求它直接等于 Pod IP。连接方式和可达范围由后端实现及部署网络决定。

**4. 返回之后由谁继续处理**

1. **调用方回填入口**：lease.endpoints["blackbox"] = endpoint 是 init 中的语句，不能仅凭接口声明推定所有实现会自行回填。
2. **调用方整理对象**：endpoint.normalized() 整理 URL 尾部斜杠并复制 headers，没有发起健康请求。
3. **调用方检查服务**：启用 _wait_health 时，再由 BlackboxServerClient 请求 /health。取得 URL 和服务健康是两件事。
4. **调用方构造 state**：随后使用 endpoint.url 与 lease 的标识构造 SandboxState，交回 generate。

如果 lease 一开始已经带着 blackbox 入口，就跳过 get_public_url，但仍会走后面的整理与可选健康检查。本方法使用已有 lease，不负责重新申请一个不同的沙箱；入口如何形成可能涉及查询或网络配置，不能假定所有实现都是纯读操作。

**读完返回**：init 第 2 段，先看入口回填、normalized 和条件健康检查，再到 state 构造段。

</details>

<details>
<summary id="card-sandboxprovider-create"><code>SandboxProvider.create</code></summary>

[`dressage/sandbox/provider.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/sandbox/provider.py#L20)

**使用场合**　Paddock.init 已经整理好环境需求 spec，需要让所选环境后端取得本次沙箱。

**具体内容**　共同接口接收 SandboxSpec，约定返回 SandboxLease。实际后端完成资源创建或领取，并把资源身份、服务入口等资料整理为 lease；不同后端的具体流程和字段支持范围需要核对。

**本场景的输入与输出**

当前沿用 init 的黑盒环境请求场景：spec 已填入本次身份、环境参数和 blackbox 服务需求；本页以调用侧代码作为主例，保持后端中立；local_bwrap 的字段映射留在参考中，不选择或实现 Kubernetes 后端。

**1. 完整接口声明**

```python
async def create(self, spec: SandboxSpec) -> SandboxLease:
    """Create or acquire a sandbox lease for one trajectory."""
```

声明只给出了方法形状和用途，没有一个所有后端共用的创建函数体。下面说明的是怎样使用及核对这个约定，不是虚构的内部调用顺序。

**2. 输入：需要什么环境**

| 输入 | 本次来自哪里 | 当前理解到哪里 |
| --- | --- | --- |
| self | 已选定的具体 provider 实例 | 使用自己的配置和客户端管理环境 |
| spec.trajectory_id | init 的 traj_id，来自本次 session_id | 给环境请求和返回记录提供关联身份 |
| spec.env_type、spec.env_args | 当前任务的环境需求 | 由具体后端解释；不能假定每个后端支持全部参数 |
| spec.services | 本次包含 blackbox 的服务描述 | 告诉后端上层希望访问哪些服务 |
| spec.timeout_sec、spec.metadata、spec.env | 超时、附加说明和环境变量配置 | 字段含义见 SandboxSpec；具体支持与落实由后端确定 |

**3. 输出：取得了什么环境**

| 返回记录 | 上层用它做什么 |
| --- | --- |
| lease.trajectory_id、provider、sandbox_id | 关联本次执行、后端和资源标识；sandbox_id 的具体含义由后端定义 |
| lease.endpoints | 按服务名获取访问入口，当前关注 blackbox |
| lease.capabilities | 识别后端报告的命令、文件和地址能力 |
| lease.metadata、lease.raw | 保留后续管理所需的后端资料 |

这些是 SandboxLease 的数据结构，不意味着每个可选字段都必然有值。init 已经为缺少现成服务入口保留 get_public_url 分支。

create 还会在环境后端产生创建或领取资源的副作用；返回 lease 后，这些资源仍需要被使用和最终释放。

**4. 正常返回后，init 还要做什么**

1. 接住 lease，尝试读取 lease.endpoints 中的 blackbox 入口。
2. 没有入口时，通过 provider.get_public_url 补齐。
3. 按配置执行服务健康检查。
4. 从环境身份和服务地址构造 SandboxState，返回给 generate。

因此 create 正常返回不单独证明题目初始化完成、业务请求可用，或某个 Kubernetes Pod 已 Ready。当前代码把部分检查放在后续 init 中；其他就绪要求必须结合具体后端及使用场景核对。

**5. 失败和取消时的责任**

1. 没有收到 lease，不等于后端一定没有分配资源。例如本地等待取消时，远端请求可能仍在执行。
2. 调用方使用 shield 并安排后台接手，是为了有机会取得晚到结果再清理；具体实现见 init 的取消说明。
3. 后端自身如何处理部分创建失败、重复请求和释放，需要读实现验证。Protocol 的返回注解不提供这些保证。

后端内部怎样整理字段，仅在需要时回查 local_bwrap 的完整参考。当前主例使用上方的 Paddock 调用代码，不把具体后端实现作为接口的使用方式。

**本轮停止位置**：能说明 spec 是请求、lease 是资源记录、后续 init 还要处理入口与就绪，并知道失败后资源仍需明确归属。然后回到 init 第 2 段，继续看入口读取；不进入完整 local_bwrap 调度。

</details>

<details>
<summary id="card-sandboxprovider"><code>SandboxProvider</code></summary>

[`dressage/sandbox/provider.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/sandbox/provider.py#L15)

**接口职责**

SandboxProvider 规定环境后端需要提供的生命周期及基础操作。Paddock 面向这些接口调用具体 provider，得到资源记录和访问入口，再组织 Agent 交互。

Protocol 中的声明没有实现环境创建。创建或领取资源时实际运行的是传给 Paddock 的具体对象的方法。当前仓库公开提供 local_bwrap 和 e2b；Kubernetes 后端仍需另外实现与接入。

这里的“满足协议”是结构化接口匹配：具体类不必显式继承 SandboxProvider，但需要提供约定的 name 属性、方法及兼容的调用签名和返回类型。方法名齐全不等于实际行为一定正确，资源创建、就绪和清理仍须由实现兑现。Protocol 本身不会自动实现这些操作。

**接口总览**

name 是后端名称属性。其余六项是操作接口，本轮重点看前三项：

| 接口 | 输入 → 返回 | 本轮关注点 |
| --- | --- | --- |
| create | SandboxSpec → SandboxLease | 接收环境需求，创建或领取资源，交付可供后续识别和操作的记录 |
| get_public_url | lease、port、可选 service_name → SandboxEndpoint | 返回服务 URL 和必要 headers；入口不必等于 Pod IP 或公网地址 |
| terminate | lease 或其关联标识 → 结果字典 | 结束本次资源使用；具体后端可以销毁资源，也可以归还并重置池中环境 |
| run_command | lease、command 与执行选项 → CommandResult | 在环境中执行命令；本轮只定位用途 |
| read_file | lease、path 与编码选项 → str 或 bytes | 从环境读取文件；本轮不展开 |
| write_file | lease、path、content 与写入选项 → 结果字典 | 向环境写入文件；本轮不展开 |

源码节选，保留 name 与三个生命周期方法的完整声明，其余操作在上表定位：

```python
@runtime_checkable
class SandboxProvider(Protocol):
    """Provider-neutral sandbox capability surface."""

    name: str

    async def create(self, spec: SandboxSpec) -> SandboxLease:
        """Create or acquire a sandbox lease for one trajectory."""

    async def terminate(self, lease: SandboxLease | str) -> dict[str, Any]:
        """Terminate or release a sandbox lease."""

    async def get_public_url(
        self,
        lease: SandboxLease,
        *,
        port: int,
        service_name: str | None = None,
    ) -> SandboxEndpoint:
        """Return a public endpoint for a service/port in the sandbox."""
```

**接口签名之外，还要核对四件事：**

1. **支持哪些需求。** 每个 provider 实际消费哪些 spec 字段，需要核对实现；统一数据类型不保证所有可选配置在每个后端都生效。
2. **返回时准备到什么程度。** create 返回 lease 不自动证明服务已健康、题目已初始化。当前 Paddock 随后还会取得入口，并按配置请求 /health。
3. **怎样访问同一个环境。** lease 保存资源身份与管理资料，endpoint 提供访问方式；访问目标是沙箱服务，不是创建资源的管理 API。URL 可以经过代理或网关。
4. **失败后谁继续负责。** 没有正常收到 lease，不代表资源一定没有创建；调用方和后端需要明确取消、部分失败及释放责任。当前调用方的 shield 与后台接手见 init 说明。

具体实现可能不满足全部理想条件。上述是阅读和对接时要核对的行为，不是仅凭 Protocol 就能保证的事实。

</details>

<details>
<summary id="card-blackboxagentpaddock-init"><code>BlackboxAgentPaddock.init</code></summary>

[`dressage/paddock/blackbox/paddock.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/paddock.py#L64)

**使用场合**　generate 没有领取到预热环境，已整理环境参数并更新 session_id，调用当前黑盒 Paddock 的 init 取得本次环境访问状态。

**具体内容**　整理 SandboxSpec，交给 provider 创建或取得环境；取得 blackbox 服务地址，按配置检查健康；构造 SandboxState，保存本次环境记录并返回。

**本场景的输入与输出**

本页沿用 generate 的预热未命中、正常初始化场景。本轮重点是 provider 的共同输入输出与生命周期约定；local_bwrap 只作数据交接示例，管理器内部与 E2B 路径不展开。没有实际启动环境，以下字段关系来自源码，未取得真实地址或 sandbox_id。

先区分两个名称：创建 Paddock 对象时，Python 调用的是 **__init__**，它准备 provider、BlackboxServerClient、配置及记录字典；这里读的 **init** 是随后准备某次环境时显式调用的方法。Paddock 对象可以被复用，它的记录字典可以保存不同 traj_id 的条目。

**输入怎样接到这里：**

| 调用方已有内容 | init 内的名称 | 本轮用途 |
| --- | --- | --- |
| session_id | traj_id | 给本次环境需求和记录提供归属标识；只是参数名变了，不在这里生成另一套 ID |
| metadata.get("env_type") | env_type | 环境类型提示，具体含义由 provider 处理 |
| env_args | env_args | 环境设置，包括可选的 blackbox_port、sandbox_timeout_sec 等；其他 provider 参数继续传入 spec |
| 没有额外关键字参数 | kwargs={} | 本次没有额外覆盖；函数仍支持将 kwargs 合并到环境参数 |
| 已取得的 paddock 对象 | self | 持有 provider、BlackboxServerClient、默认端口、健康检查开关与环境记录 |

**正常输出与副作用：**

| 内容 | 来自哪里 | 接下来怎样使用 |
| --- | --- | --- |
| state.trajectory_id | 传入的 traj_id，也就是本次 session_id | 关联本次环境及 Paddock 内部记录 |
| state.sandbox_url | blackbox 服务的 endpoint.url | 后续注册和调用 Agent 时定位服务 |
| state.sandbox_id | provider 返回的 lease.sandbox_id | 保存实际环境标识，类型允许为 None |
| state.raw_register_response | 本函数整理的 provider、环境及地址摘要 | 辅助保存环境来源；虽然字段名含 register，此时尚未执行 register_agent |
| self._leases[traj_id] | provider 返回的完整 lease | 保留环境管理及后续操作需要的资料 |
| self._states[traj_id] | 本次构造的 state | 保留 Paddock 的访问状态记录；同一个 state 对象也返回给 generate |

**正常路径的三段代码**

下面连续保留本函数正常路径的实际语句，统一减少外层缩进；省略两处异常处理，用 `...` 标出。不是独立可运行程序。先读各段的数据变化，provider 内部与取消机制本轮不下钻。

**1. 环境参数 → spec：写清这次需要什么（71–85）**

```python
env_args = {**(env_args or {}), **kwargs}
spec = SandboxSpec(
    trajectory_id=traj_id,
    env_type=env_type,
    env_args=env_args,
    services=(
        SandboxServiceSpec(
            name="blackbox",
            port=int(env_args.get("blackbox_port") or self._blackbox_port),
            health_path="/health",
        ),
    ),
    timeout_sec=env_args.get("sandbox_timeout_sec"),
    metadata={"paddock_mode": "blackbox"},
)
```

1. 第一行创建一份合并后的参数字典；kwargs 中的同名项会覆盖 env_args。本次调用没有额外 kwargs。
2. spec 把本次身份、环境类型和环境参数集中交给 provider。
3. services 声明本次需要访问名为 blackbox 的服务，并给出端口与健康检查路径；创建 SandboxServiceSpec 对象本身还没有启动服务。

**本段结束**：已有一份环境需求 spec，下一段才将它交给 provider。

这两个数据类的字段、默认值和对象含义已单独放入本步类卡：

| 从这里进入 | 看清后返回哪里 |
| --- | --- |
| SandboxSpec：整个环境请求，包含 services | 回到上面的构造语句，接住 spec，继续 provider.create |
| SandboxServiceSpec：一项服务的名称、端口和健康检查路径 | 回到 SandboxSpec 的 services 参数 |

1. 本函数负责把任务信息填写进这些数据对象；构造对象时尚未创建环境。
2. 字段的含义在类卡中回查；本页继续跟随 spec 怎样交给 provider，以及结果怎样返回。

**2. spec → lease 与 endpoint：取得环境及服务入口（86–116）**

**本段重点：provider 的共同约定。** 先看下面的 self._provider.create(spec) 怎样交回 lease，再继续 endpoint；local_bwrap 实现只用于对照数据来源。

```python
create_task = asyncio.create_task(
    self._provider.create(spec),
    name=f"sandbox-create:{traj_id}",
)
...  # Enter try; the cancellation branch is omitted.
lease = await asyncio.shield(create_task)
...  # Enter the next try after acquiring the lease.
endpoint = lease.endpoints.get("blackbox")
if endpoint is None:
    endpoint = await self._provider.get_public_url(
        lease,
        port=spec.services[0].port,
        service_name="blackbox",
    )
    lease.endpoints["blackbox"] = endpoint
endpoint = endpoint.normalized()
if self._wait_health:
    await self._client.health(endpoint)
```

1. 创建 Task 执行 provider.create(spec)，随后 await 等待结果，接住 lease。lease 是 provider 交回的环境管理记录，含 provider 名称、环境标识、服务入口等。
2. 优先使用 lease 已有的 blackbox 地址；缺少时调用 get_public_url 获取，并写回 lease。这里保留这个必要分支，避免误以为返回 lease 就一定已有地址。

**port/service_name 是查询条件，endpoint 是返回的访问资料。** 例如询问“blackbox 服务的 31000 端口怎么访问”，provider 返回的是 SandboxEndpoint(url=..., headers=...)；服务名是 lease.endpoints 的键，不是 Endpoint 自身的字段。实际 URL 可以经过网关映射，不一定直接显示原来的端口。

**当前返回处：入口整理与健康检查（114–116 行）。** 上方代码的两条入口路径已经汇合，此时手里都有 endpoint。

1. endpoint.normalized() 返回一个格式整理后的新 Endpoint：去掉 URL 尾部的斜杠，并复制 headers。它不发送网络请求，也不改变所指向的服务。 例如教学地址 "http://sandbox.example:31000/" 整理为 "http://sandbox.example:31000"；没有查询网络或检查可达性。
2. _wait_health 为 True 时，await self._client.health(endpoint) 发起健康检查；False 时跳过。这是一次带 endpoint.headers 的 GET /health，请求成功后才继续构造 state；此方法内部没有轮询直到健康的循环。
3. 这里的 self._client 是 BlackboxServerClient，访问沙箱中的 BlackboxServer，与 generate 中访问 Dressage Proxy 的 proxy_client 分工不同。init 不接收并处理其响应内容，只等待该调用正常结束；网络或 HTTP 错误交给外层异常处理。

完整短代码、请求结果与失败去向见 BlackboxServerClient.health 函数卡。读完返回本段，继续构造 state。

源码定位：[normalized](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/sandbox/types.py#L50)、[BlackboxServerClient.health](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/client.py#L49)。normalized 继续作为本段的简短说明

**本段结束**：已有 lease 和 endpoint；启用健康检查时，本次健康请求也已成功。池管理器的内部创建与分配暂不展开。

本段最重要的是不要混淆正在执行的工作与完成后拿到的结果：

| 名称 | 本地对象的含义 | 从哪里得到 |
| --- | --- | --- |
| create_task | 执行 provider.create(spec) 的 asyncio Task | asyncio.create_task 返回 |
| lease | 已创建或已领取环境的记录 SandboxLease | 创建任务正常完成后的返回值 |
| endpoint | 本次 blackbox 服务的 URL 与 headers | lease.endpoints 中取出，或由 provider.get_public_url 补齐 |

具体字段见 SandboxLease 类卡及其中的 SandboxEndpoint 说明。URL 用来访问沙箱的 blackbox 服务，可能通过网关转发；它不是创建环境时调用的 provider 管理接口。

**为什么这里需要 shield：外层停止等待后，创建工作仍需要有人接手。**

1. 正常路径中，await asyncio.shield(create_task) 等待创建任务完成，并把它的返回值赋给 lease；shield 不改变返回类型。
2. 如果 init 的调用方被取消，当前 await 仍会抛出 CancelledError，但这次取消不会通过 shield 自动取消 create_task。
3. 远端可能已收到创建请求，取消本地等待不一定撤销远端创建。保留 create_task，才能在创建完成后取得 lease 并尝试释放对应环境。
4. 所以下面的 except 安排独立清理任务接手，再把取消继续抛给调用方。不是让已经取消的 rollout 继续执行 Agent。

对应 92–104 行的异常分支，接在上面的 shield 等待之后：

```python
except asyncio.CancelledError:
    # The create request may still complete; transfer cleanup ownership.
    schedule_lifecycle_task(
        terminate_when_provider_create_finishes(
            self._provider,
            create_task,
            trajectory_id=traj_id,
        ),
        name=f"sandbox-create-cleanup:{traj_id}",
    )
    raise
```

[terminate_when_provider_create_finishes](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/lifecycle.py#L115) 继续等待 create_task；成功取得 lease 后，调用 provider 的释放流程。shield 本身不会清理资源，也不保证任务绝对不会被其他原因取消；创建失败时也不会凭空产生 lease。

**前一接口：SandboxProvider.create。** 读清 spec → lease 后回到本段继续服务入口处理。

**入口缺失时继续：SandboxProvider.get_public_url。** 此分支复用已有 lease，取得 endpoint 后回填到 lease，再继续健康检查。

**共同约定集中在 SandboxProvider 接口卡。** 当前从这里理解 create、get_public_url、terminate 的输入输出、就绪程度与失败清理责任；字段分别回查已有数据类卡。

1. 本函数将 spec 交给具体 provider.create，接到 lease。
2. 本函数从 lease 取得服务入口，必要时调用 get_public_url，再按配置检查健康。
3. 本函数随后构造 state 返回；使用结束时，由生命周期清理路径触发资源释放。

| 需要回查 | 读完返回哪里 |
| --- | --- |
| SandboxProvider 接口卡 | 回到本段的 lease 与 endpoint 交接 |
| local_bwrap 完整例子：references | 仅对照后端字段怎样映射到 lease，不继续深入池管理器 |
| [BlackboxServerClient.health](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/client.py#L49) | 健康请求正常返回后，继续构造 state |

**3. lease 与 endpoint → state：保存资料，返回 generate（117–151）**

```python
state = SandboxState(
    trajectory_id=traj_id,
    sandbox_url=endpoint.url,
    sandbox_id=lease.sandbox_id,
    raw_register_response={
        "provider": lease.provider,
        "sandbox_id": lease.sandbox_id,
        "metadata": lease.metadata,
        "endpoints": {
            name: endpoint.url
            for name, endpoint in lease.endpoints.items()
        },
    },
)
...  # Omit cleanup on a post-create failure.
self._leases[traj_id] = lease
self._states[traj_id] = state
return state
```

1. 把轨迹归属、服务 URL、环境标识和来源摘要整理成 state；构造这个数据对象不执行题目。
2. Paddock 用 traj_id 分别保存完整 lease 和 state，供后续方法使用。这里是登记本次条目，不清空其他任务的记录。
3. 返回同一个 state 给 generate。调用方接住它、设 initialized=True，接着将 state 传入 register_agent。

**_leases 和 _states 属于哪个对象，为什么可以有多个 traj_id？**

它们是 BlackboxAgentPaddock 的实例属性。源码在该类的 __init__ 中为每个新对象创建两个字典：

```python
self._leases: dict[str, SandboxLease] = {}
self._states: dict[str, SandboxState] = {}
```

1. __init__ 初始化 Paddock 对象自己的这两个字典；业务方法 init(traj_id, ...) 准备某次轨迹的环境。每次调用 init 不会自动创建新的 Paddock 对象，也不会重新清空这两个字典。
2. 同一个实例可以接到多次 init，分别使用不同 traj_id；一次只写本次键，其他键保留。字典保存的是该对象当前持有的环境记录，不是一条轨迹里的多个交互轮次，也不是整个集群的全局历史表。
3. get_paddock_from_env 的常规路径会缓存 Paddock 对象，后续调用可以返回同一个实例。该缓存和字典位于相应 Python 进程中，不意味着所有进程或所有 Paddock 实例共享一份状态。
4. 后续 register_agent 用 state.trajectory_id 找回 lease；terminate 按 traj_id 从这两个字典移除对应记录，再调用 provider 释放环境。这里的字段也不同于某个 provider 实现中自己的同名 _leases。

源码依据：[字段创建，61–62 行](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/paddock.py#L61)、[Paddock 获取与缓存](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/runtime.py#L165)、[后续按标识查找](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/paddock.py#L165)、[按标识移除](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/paddock.py#L278)。本轮只据此解释记录归属，不展开完整注册和释放流程。

本次返回类型的字段与去向见 SandboxState 类卡。Paddock 同时保存 lease 和 state，供不同层次的操作使用。

**读完返回**：generate 的环境取得段 → 注册段。到这里本轮的正常路径闭合。

</details>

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
| BlackboxAgentPaddock.init：本轮进入 | 接住 state，继续下面的 register_agent |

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

<details>
<summary id="card-sandboxspec"><code>SandboxSpec</code></summary>

[`dressage/sandbox/types.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/sandbox/types.py#L27)

**对象职责**

SandboxSpec 保存一次创建或取得沙箱的请求，包括执行归属、环境配置和需要访问的服务。init 构造实例并赋给 spec，再把它交给 provider.create。

**字段总览**

下表沿用当前 init 调用场景；具体运行时值没有取得。

| 字段 | 默认值 | 本次 init 怎样填写、表示什么 |
| --- | --- | --- |
| trajectory_id | 必填 | traj_id，来自 generate 传入的 session_id，是本次执行/轨迹的关联标识；不是轨迹内容本身，也不只是收集信息时才使用 |
| env_type | None | 传入的 env_type，作为环境类型提示交给 provider |
| env_args | 新空字典 | 本次传入 init 合并后的环境参数；具体配置由 provider 解释 |
| services | 空元组 | 本次填入一个 SandboxServiceSpec，描述 blackbox 服务的端口和健康检查路径 |
| timeout_sec | None | env_args.get("sandbox_timeout_sec")，提供沙箱超时配置 |
| metadata | 新空字典 | 本次填写 {"paddock_mode": "blackbox"}，标记 Paddock 的工作模式；用途由使用方约定，不是把整个任务 metadata 或轨迹复制进来 |
| env | 新空字典 | 环境变量配置；本次 init 未传此项，保留默认空字典 |

完整类定义：

```python
@dataclass(frozen=True)
class SandboxSpec:
    """Sandbox creation request shared by local and remote providers."""

    trajectory_id: str
    env_type: str | None = None
    env_args: dict[str, Any] = field(default_factory=dict)
    services: tuple[SandboxServiceSpec, ...] = ()
    timeout_sec: float | None = None
    metadata: dict[str, str] = field(default_factory=dict)
    env: dict[str, str] = field(default_factory=dict)
```

1. 默认值说明的是“未传该参数时”；本次显式传入的 env_args、services 和 metadata 使用调用方提供的值。
2. services 中每个元素是服务需求描述，不是已运行的服务对象。本次元组只有一个元素，也仍然只描述一次沙箱请求。

</details>

<details>
<summary id="card-sandboxservicespec"><code>SandboxServiceSpec</code></summary>

[`dressage/sandbox/types.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/sandbox/types.py#L18)

**对象职责**

SandboxServiceSpec 描述沙箱中预期可访问的一项服务。当前 init 用它描述 blackbox 服务，再将实例放进外层 SandboxSpec.services 元组。

1. 它描述“沙箱中哪一项服务需要可访问”，当前为 blackbox 服务；不是在这里选择 E2B 或 local_bwrap，provider 已由 Paddock 的配置确定。
2. 这里保存 name、port、health_path，尚没有实际 URL。创建后 provider 返回的 endpoint 才携带 URL 和可能需要的请求头。
3. 当前使用方向是 Paddock 的客户端访问沙箱中的 BlackboxServer；不将它解释为一份“沙箱内部访问其他服务”的网络配置。

**字段总览**

| 字段 | 默认值 | 当前 init 场景 |
| --- | --- | --- |
| name | 必填 | "blackbox"，这项服务的名字；后续 init 按同名键查找 lease.endpoints 中的入口 |
| port | 必填 | int(env_args.get("blackbox_port") or self._blackbox_port)，优先使用本次参数中的有效端口，否则使用 Paddock 的默认端口 |
| health_path | "/health" | 本次显式填 "/health"，作为服务健康检查路径的需求信息 |

完整类定义：

```python
@dataclass(frozen=True)
class SandboxServiceSpec:
    """A service expected to be reachable inside a sandbox."""

    name: str
    port: int
    health_path: str = "/health"
```

</details>

<details>
<summary id="card-sandboxlease"><code>SandboxLease</code></summary>

[`dressage/sandbox/types.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/sandbox/types.py#L55)

**对象职责**

SandboxLease 是 provider 交回的沙箱环境记录。它让调用方知道本次取得了哪个环境、有哪些服务入口和能力，并保留后续操作或释放资源需要的 provider 资料。

变量 create_task 保存执行 provider.create(spec) 的 Task；正常等待结束后，lease 接住该调用返回的 SandboxLease。shield 只影响取消传播，不改变返回值类型。

**先用一次实际环境分配来理解**

假设 spec 表达“需要一种指定镜像/模板的环境”。provider 接收请求后，实际创建或分配了一个环境，编号为 sandbox-42。它返回的 lease 描述的是这次分配的结果，而不仅是重复返回镜像配置。

教学示意（不是实际运行输出）：

```python
lease.sandbox_id  # "sandbox-42"
lease.endpoints["blackbox"].url  # "https://sandbox-42.example"
```

1. **访问这个环境**：init 从 lease 取服务入口，继续健康检查与 state 整理。create 返回不代表所有后续健康/任务准备已完成。
2. **记住这次分配**：Paddock 将完整 lease 保存在自己的 _leases[traj_id]，后面仍能找到它。
3. **释放这个环境**：Paddock 最终把 lease 传给 provider.terminate(lease)，provider 根据其中的标识或自己保存的对应关系释放资源。

因此 spec 是“申请什么”，lease 是“实际分给了哪个环境，以及怎样管理它”。lease 自身是数据记录，不会自动执行命令或释放环境，也不是实体沙箱。

**字段总览**

| 字段 | 默认值 | 本轮先理解的用途 |
| --- | --- | --- |
| trajectory_id | 必填 | 关联本次执行 |
| provider | 必填 | provider 名称字符串，例如 e2b 或 local_bwrap；不是 provider 对象或服务 URL |
| sandbox_id | None | provider 给出的环境或租用标识，便于后续操作 |
| endpoints | 新空字典 | 服务名 → SandboxEndpoint；当前 init 查找其中的 blackbox |
| capabilities | 新空集合 | provider 报告的能力，例如 command、file、public_url |
| metadata | 新空字典 | provider 补充的环境资料；不同于创建请求中固定的 paddock_mode 字段 |
| raw | None | provider 相关的原始对象或返回数据，供具体后端后续操作使用 |

字段声明原文，省略本类的 endpoint 辅助方法：

```python
@dataclass
class SandboxLease:
    """Provider-neutral sandbox lease returned from ``SandboxProvider.create``."""

    trajectory_id: str
    provider: str
    sandbox_id: str | None = None
    endpoints: dict[str, SandboxEndpoint] = field(default_factory=dict)
    capabilities: set[SandboxCapability] = field(default_factory=set)
    metadata: dict[str, Any] = field(default_factory=dict)
    raw: Any | None = None
```

init 当前直接调用 lease.endpoints.get("blackbox")，没有调用 lease.endpoint(...)；因此本轮只看字段与交接。

**2.1 SandboxEndpoint：记录怎样访问某项服务**

字段声明原文，省略 normalized 方法：

```python
@dataclass(frozen=True)
class SandboxEndpoint:
    """Public endpoint for a sandbox service.

    ``headers`` travels with the endpoint because remote providers may expose a
    URL that requires authentication or provider-specific forwarding headers.
    """

    url: str
    headers: dict[str, str] = field(default_factory=dict)
```

1. url 是沙箱所提供服务的访问入口。当前 blackbox 入口用于健康检查、Agent 注册与交互，不是 provider 的“创建沙箱”管理接口。
2. headers 保存访问该入口可能需要的认证或转发请求头；它与 url 一起使用。
3. URL 可以经过 provider 的网关或代理，不必直接等于沙箱 IP；判断的是请求最终访问哪项服务，而不是域名看起来属于谁。
4. normalized 只整理 URL 尾部斜杠并复制 headers。这里不展开网络部署。

本轮已进入返回它的 LocalBwrapSandboxProvider.create；可在那里对照 payload 与 lease 的字段映射，再回本卡查看字段。

</details>

<details>
<summary id="card-sandboxstate"><code>SandboxState</code></summary>

[`dressage/paddock/blackbox/common/state.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/common/state.py#L10)

**一句话理解**

**SandboxState 是 Paddock 从 lease 中摘取、重新组织的资料，加上本次执行 ID，返回给 generate 继续使用。** 它没有创建新环境，也不记录 Ready/Running 状态。

**与 SandboxLease 的字段对照**

```python
@dataclass
class SandboxState:
    trajectory_id: str
    sandbox_url: str
    sandbox_id: str | None = None
    raw_register_response: dict[str, Any] = field(default_factory=dict)
```

| lease 中的信息 | state 中的位置 | 怎样处理 |
| --- | --- | --- |
| trajectory_id | trajectory_id | 实际取 init 的参数 traj_id；正常路径中标识同一次执行 |
| sandbox_id | sandbox_id；摘要中的 sandbox_id | 同一环境 ID，保存两处 |
| provider | raw_register_response["provider"] | 放入摘要 |
| endpoints["blackbox"].url | sandbox_url | 取黑盒入口，去掉 URL 尾部斜杠 |
| 所有 endpoints | raw_register_response["endpoints"] | 重新组成“服务名 → URL 字符串”，不保留完整 Endpoint 对象 |
| metadata | raw_register_response["metadata"] | 直接引用原字典，没有深拷贝 |
| endpoint.headers | 无 | 不带入 state |
| capabilities | 无 | 不带入 state |
| raw（后端原始对象） | 无 | 不带入 state |

缺少 blackbox 入口时，init 会先向 provider 取得并写入 lease，再进行上面的整理。**因此 state 是取字段、提取 URL、调整布局后的结果，不是 lease 的完整复制。**

raw_register_response 是这里组装的来源摘要，不是 Agent 注册响应；此时还没有执行注册。

</details>

{{< reading-card-navigation >}}
