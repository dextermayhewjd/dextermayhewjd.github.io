---
title: "009 · 沙箱中的 CLI 怎样经 Adapter 请求 SGLang"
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

- **整体目标**：理解 Coding Agent / Coding RL 的运行流程。
- **本步问题**：CLI 怎样经 Adapter 请求 SGLang，并收到模型回复？
- **阅读范围**：沿 Claude Code / Anthropic 的正常路径，接清地址交付、请求接入、模型往返。

### 2. 指挥官函数

- **整体位置**：本步发生在 `_generate` 等待 `harness.run(...)` 的期间。
- **请求处理入口**：[BaseAdapter._run_turn](/projects/source-reading/slime/step-001/#card-baseadapter-_run_turn) 组织一次请求的输入、生成与回复。
- **必要回查**：`_AdapterService.endpoint` 负责取得 Adapter 与服务地址；从它的构造和启动调用，找回请求入口的来路。

### 3. 给出真正干活的核心骨架

#### 3.1 整体骨架：本步发生在哪里

以下为 `evaluation=False` 正常路径的教学裁剪，省略多数参数、检查、日志、追踪及异常包装。

```python
state = _AdapterService(...)  # Step 005：准备服务依赖
adapter, adapter_url, _ = state.endpoint(...)  # 取得端点
adapter.open_session(...)  # Step 005：登记会话
async with boot_agent_sandbox(...) as sb:  # Step 006：沙箱与 CLI 就绪
    baseline = await swe.prepare_workspace(...)  # Step 007：准备工作区
    agent_exit_code = await harness.run(...)  # Step 008：启动与等待
    # 本步：等待期间，CLI 经 Adapter 请求模型
    agent_metrics = await harness.collect_metrics(...)  # Step 002：统计
    diff_text = await swe.git_diff(...)  # Step 002：提取改动

reward, applied_cleanly = await swe.run_evaluation(...)  # Step 003：评测
samples = await adapter.finish_session(...)  # Step 004：导出样本
...  # 结果处理及最终会话清理
return samples
```

- **本步位置**：模型请求发生在 `harness.run(...)` 等待 CLI 的期间，可以重复多次。
- **先后关系**：服务在 CLI 启动前准备好；步骤编号表示阅读顺序。

#### 3.2 局部关系：本步接清哪几次交接

```mermaid
sequenceDiagram
    participant H as Harness
    participant C as 沙箱 CLI
    participant A as Adapter
    participant S as SGLang
    H->>C: ① 启动并交付 Adapter 地址
    C->>A: ② POST /v1/messages
    A->>S: ③ POST /generate
    S-->>A: 生成结果
    A-->>C: 协议回复
```

- **地址分工**：CLI 使用 `adapter_url`，Adapter 使用 `sglang_url`。
- **阅读顺序**：先看①地址交付，再看②服务接入，最后接回③模型往返。

#### 3.3 分段阅读：先跟调用，再归纳要点

**① 地址怎样交给 CLI？简要回看 [launch_and_wait](#card-claudecodeharness-launch_and_wait)。**

```text
launch_and_wait:92  ctx.adapter_url → env["ANTHROPIC_BASE_URL"]
  → run_agent(env=env)
  → exec_and_wait(env=env)
  → sb.exec(env=env)
```

- **关键交接**：地址先进入 Python 字典，再作为环境参数交给沙箱进程；CLI 由此取得请求目标。
- **阅读深度**：本段只追 `env`，命令组装、PID 和等待机制按需回看卡片。
- **返回与继续**：到 CLI 获得地址处停止，转到②，回查对应服务怎样准备好并接收请求。

**② 请求怎样进入 Adapter？按构造、启动、请求到达三个时机展开。**

**构造时：从 [endpoint:188](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L184-L209) 进入，登记完成后返回。**

```text
_AdapterService.endpoint                         generate.py:184
├─ 188: adapter = adapter_cls(...)
│  └─ BaseAdapter.__init__                       adapters/common.py:204
│     ├─ 224: self.app = web.Application(...)
│     └─ 240: self._register_routes(self.app)
│        └─ AnthropicAdapter._register_routes    adapters/anthropic.py:48
└─ 200: app_handle = run_app_in_thread(adapter.app, ...)
```

- **关键关系**：Claude 分支选中 AnthropicAdapter；它继承 `BaseAdapter.__init__`，而 `self` 仍是 AnthropicAdapter 实例，所以调用子类的注册方法。
- **得到的结果**：`app` 中登记好 `POST /v1/messages → self._run_turn`。具体语句与原解释见[路由卡](#card-anthropicadapter-_register_routes)。
- **返回与继续**：第 `188` 行构造调用完成后，才继续第 `200` 行启动服务。

**启动时：把同一个 app 交给服务，接好请求回调。**

```python
# run_app_in_thread 的后台 _run：aiohttp_threaded.py:69–72
runner = web.AppRunner(app, **(runner_kwargs or {}))
loop.run_until_complete(runner.setup())
site = web.TCPSite(runner, host, port)
loop.run_until_complete(site.start())
```

- **关键连接**：传入的仍是 `adapter.app`；`setup()` 在库内部创建保存 `app._handle` 的 Server，`start()` 将它接到监听端口。
- **返回与继续**：调用方取得 `AppHandle`，`endpoint` 继续组成访问地址；后台保持运行，之后才接收 CLI 请求。
- **按需回查**：两层回调的保存和调用位置见 [run_app_in_thread 第 3 段](#card-run_app_in_thread)。

**请求到达后：调用应用入口，匹配路由，再进入 Adapter。**

```python
# aiohttp Application._handle 的正常路径节选
match_info = await self._router.resolve(request)
handler = match_info.handler
return await handler(request)
```

- **关键交接**：网络层调用先前保存的 `app._handle`；匹配 `POST /v1/messages` 后，`handler` 就是绑定当前 Adapter 的 `_run_turn`。
- **边界**：其他路径使用各自的处理器；未登记路径返回 404。框架源码与版本见服务端衔接说明。
- **返回与继续**：进入 `_run_turn:394` 取得 `body`，再沿已读处理走到 `423` 的模型调用，接回③。

**③ Adapter 怎样完成模型往返？接回 [call_sglang_generate](/projects/source-reading/slime/step-001/#card-call_sglang_generate)。**

```text
BaseAdapter._run_turn                            adapters/common.py
├─ 423: turn = await call_sglang_generate(...)
│  └─ 610: HTTP POST <sglang_url>/generate
└─ 425 起: 解析生成结果 → 组织回复 → await self._respond(...)
```

- **关键交接**：Adapter 使用自己的 `sglang_url` 发出第二次 HTTP 请求，得到 `turn` 后回到 `_run_turn`。
- **阅读深度**：只接清生成结果与协议回复；输入转换、token 预算、续生成和轨迹算法按需回查已有记录。
- **收束位置**：回复交回 CLI 后结束本步通信主线；单次模型请求完成时，Harness 通常仍在等待整个 CLI 任务结束。

| 阅读位置与入口 | 看清什么 | 返回或继续位置 |
| --- | --- | --- |
| ① [launch_and_wait · 将地址交给 CLI](#card-cli-address) | 把 `adapter_url` 写入 `ANTHROPIC_BASE_URL`，沿执行链传给沙箱进程。 | 从这个地址回查服务端的准备过程。 |
| ② [_AdapterService · 取得本次访问地址](#card-service-endpoint) | 端点缓存未命中时创建 Adapter 并启动监听。 | 创建 Adapter 时先登记路由。 |
| ②.1 [__init__ · 初始化默认端点](#card-_adapterservice-__init__) | 首次创建服务时准备模型配置，随后启动默认 Agent 的服务端点。 | 在构造 Adapter 时登记路由。 |
| ②.2 [_register_routes · 登记两条 POST 路由](#card-anthropicadapter-_register_routes) | 消息路径与计数路径绑定不同处理函数。 | 构造返回后，在 `endpoint:200` 启动 HTTP 服务。 |
| ②.3 [run_app_in_thread · 启动监听](#card-run_app_in_thread) | 启动后台线程，用实际监听端口组成对外地址。 | 后台继续运行，等待 CLI 请求。 |
| ②.4 [收到请求后匹配路由](#card-http-dispatch) | aiohttp 收到请求后匹配方法与路径，再调用选中的 handler。 | 消息请求进入 `BaseAdapter._run_turn`。 |
| ③ [_run_turn · 向模型请求生成](#card-http-generate) | 读取请求正文、取用会话配置、编码并请求 SGLang。 | 模型结果回到 Adapter，开始组织本次回复。 |
| ③.1 [回复 CLI 并留下本轮轨迹](#card-http-reply) | 选择普通或流式响应，随后记录轨迹并结束本次请求。 | CLI 继续执行，Harness 仍在等待整项任务。 |

### 版本说明

- **Slime**：`18868a79b0b083a093798a94ed0f8cb4f71b9c14`。具体函数、文件与行号由各段链接定位。
- **框架参考**：`app._handle` 的内部关系来自已有 aiohttp `v3.12.15` 说明，未核验为实际运行环境版本。

{{< step-reading-panes overviewCalls="_generate" stage="本步：等待期间" tables="0" flow="slime/topics/01-coding-agent-rl/steps/step-009-adapter-request-entry" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-_adapterservice"><code>_AdapterService</code></summary>

`examples/coding_agent_rl/generate.py`

**对象职责**

`state` 引用这个服务对象。它保存共用依赖，并按 Agent 类型管理 Adapter、访问地址和 HTTP 服务句柄；每次执行的 Session 由具体 Adapter 保存。

**本轮关注：** 先认清 `state`，再沿 `__init__ → endpoint → run_app_in_thread` 看清服务怎样就绪。首次创建后，由 `SingletonMeta` 复用已有实例；单例内部暂不展开。

**字段总览**

本类初始化建立 10 个实例字段；以下用法由助手按本轮源码整理。

| 字段 | 含义 | 本轮展开的用法 |
| --- | --- | --- |
| `args` | 原始配置对象 | `endpoint` 将它作为 `rollout_args` 传给 Adapter |
| `tokenizer` | 加载后的 tokenizer 对象 | 各 Adapter 复用它进行编解码 |
| `max_context_len` | 上下文长度配置；缺省为 0 | `_generate` 将它交给 `open_session` |
| `tool_parser` | 工具调用解析器名称或 `None` | 构造 Adapter 时传入 |
| `reasoning_parser` | 思考内容解析器名称或 `None` | 构造 Adapter 时传入 |
| `sglang_url` | 模型服务地址 | Adapter 用它请求模型生成 |
| `_endpoints` | `agent_name → (adapter, adapter_url, app_handle)` | `endpoint` 查找、创建并缓存；初始为 `{}` |
| `adapter` | 默认 Agent 对应的 Adapter | `__init__` 接住默认端点；本次执行另按 `agent_name` 选择 |
| `adapter_url` | 默认 Adapter 的对外访问地址 | 与默认 Adapter 一起保存；CLI 使用对应端点的地址 |
| `app_handle` | 默认 Adapter 的 HTTP 服务句柄 | 与默认 Adapter 一起保存，包含线程、循环、runner 和监听地址 |

`agent_name`、`adapter_cls` 和 `public_host` 是方法内的参数或局部变量，不是额外字段。`adapter_url` 与 `sglang_url` 指向不同服务。

<strong id="card-service-endpoint" tabindex="-1">进入与返回</strong>

```python
state = _AdapterService(args)
agent_name = agent_name_for(base_sample)
adapter, adapter_url, _ = state.endpoint(agent_name)
adapter.open_session(...)
```

类调用取得服务对象；`__init__` 自身返回 `None`。`endpoint` 返回三元组，调用方分别取得本次 Adapter 与地址；`open_session` 的 `self` 是这个 Adapter。

方法入口：初始化 → 取得端点 → 后台启动 HTTP。Adapter 自身的字段见已有 BaseAdapter 类卡。

</details>

<details>
<summary id="card-_adapterservice-__init__"><code>_AdapterService.__init__</code></summary>

本步的 `18868a79` 在首次创建服务时准备共用依赖和端点缓存，再委托 `endpoint` 创建默认端点。任务另按 Agent 名称选择并复用服务。[本步源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L168-L188)

**早期版本的服务构造示例**

[`examples/coding_agent_rl/generate.py`](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/examples/coding_agent_rl/generate.py#L138-L179)

**使用场合**　`generate` 调用 `_AdapterService(args)` 取得服务状态。当前看该类在当前进程首次初始化的情况；随后 `generate` 通过 `state.adapter` 登记会话和导出样本，运行中的 CLI 模型请求也由这个 Adapter 处理。

**具体内容**　读取模型与服务配置，加载 tokenizer，准备长度、解析器名称和 SGLang 地址；创建具体 Adapter，启动它的 HTTP 应用，保存服务句柄与对外地址。方法返回 `None`，准备结果保存在服务对象的属性中。

**本场景的输入与输出**

教学构造：沿当前 Claude Code / `AnthropicAdapter` 路径，假设 tokenizer 加载和 HTTP 服务启动成功。下列路径、IP 与端口用于展示字段关系，不是本轮真实运行配置；输出按源码静态推导。

**输入**：`args` 是携带配置属性的对象；本方法还读取模块中已选定的 `ADAPTER_CLS` 和 `CONFIG`。`self` 是正在初始化的服务对象。相关字段如下：

```text
args 的相关属性：
    hf_checkpoint = "/models/example-model"
    rollout_max_context_len = 4096
    sglang_router_ip = "127.0.0.1"
    sglang_router_port = 30000
    sglang_tool_call_parser = None
    sglang_reasoning_parser = None

模块中已选定的值：
    ADAPTER_CLS = AnthropicAdapter
    CONFIG.adapter_public_host = "192.0.2.10"
    CONFIG.adapter_bind_host = "0.0.0.0"
    CONFIG.adapter_port = 18001
    CONFIG.fork_merge_threshold = None
```

**输出与副作用**：`__init__` 本身返回 `None`。类调用完成后，`generate` 取得服务对象并命名为 `state`；此时已经启动 Adapter 的 HTTP 服务。下面只展示与当前交接相关的属性，假定服务成功监听指定端口：

```text
state：_AdapterService 对象
├─ tokenizer → 加载得到的 tokenizer 对象 T
├─ max_context_len = 4096
├─ tool_parser = None
├─ reasoning_parser = None
├─ adapter → AnthropicAdapter 对象
│  ├─ tokenizer → 同一个对象 T
│  ├─ sglang_url = "http://127.0.0.1:30000"
│  └─ store = {}                     # 此时尚未调用 open_session
├─ app_handle → AppHandle，port = 18001；其余字段省略
└─ adapter_url = "http://192.0.2.10:18001"
```

- `state` 和 `state.adapter` 是两个对象：前者保存服务准备结果，后者负责会话和模型请求等行为。
- 两个地址有不同用途：Adapter 用 `sglang_url` 请求模型；后续 Harness 把 `adapter_url` 交给 CLI，让 CLI 请求 Adapter。
- 本方法中尚未登记任何 `sid`；后续 open_session 才向这个 Adapter 的 `store` 添加本次执行的配置。

**整体处理位置**

| 源码范围 | 本函数的处理 | 本轮深度 |
| --- | --- | --- |
| 139–149 | 加载 tokenizer、准备长度与解析器名称、拼出模型服务地址；检查对外主机地址 | 知道给下一段准备了哪些值；加载机制暂不展开 |
| 150–156 | 创建具体 Adapter，保存到服务对象的 `adapter` 属性 | **本轮展开**：创建什么、接收哪些已有值、结果保存在哪里 |
| 161–179 | 启动 Adapter 的 HTTP 应用，保存句柄和对外地址，记录日志 | 保留输出与副作用；线程和网络内部暂不展开 |

**本轮展开：已有配置 → 服务对象持有的 Adapter（150–156）**

```python
self.adapter = ADAPTER_CLS(
    tokenizer=self.tokenizer,
    sglang_url=sglang_url,
    tool_parser=self.tool_parser,
    reasoning_parser=self.reasoning_parser,
    fork_threshold_tokens=CONFIG.fork_merge_threshold,
)
```

- `ADAPTER_CLS` 在本场景是 `AnthropicAdapter`，由文件开头的 `_AGENTS` 根据 `SWE_AGENT` 选定。
- 进入这段时，tokenizer、SGLang 地址和解析器名称已经由前段准备好；这里把这些值交给 Adapter，并传入配置中的轨迹分叉合并阈值。传入的是已加载的 tokenizer 对象、模型服务的地址字符串，以及解析器名称（或 `None`）。
- `ADAPTER_CLS(...)` 创建具体 Adapter 实例；赋值将它保存在当前服务对象的 `adapter` 属性中。这里的 `self` 是服务对象，调用方随后通过 `state.adapter` 取得同一个 Adapter。
- 这些依赖为后续处理请求提供条件：用 tokenizer 编码和解码、按 SGLang 地址请求生成、根据解析器名称解释输出。本段没有启动 SGLang 模型服务；Adapter 构造时还会准备会话容器、轨迹管理器和 HTTP 应用，内部暂不展开。
- 本段结束后，本方法继续用 `self.adapter.app` 启动 HTTP 服务。等整个初始化完成，才回到 `generate` 执行后续准备；进入 `open_session` 时，该方法的 `self` 才指向 Adapter。

若没有配置 `CONFIG.adapter_public_host`，源码在创建 Adapter 前抛出 `RuntimeError`；本页输入选择了配置齐备的正常路径。

</details>

<details>
<summary id="card-baseadapter-_run_turn"><code>BaseAdapter._run_turn</code></summary>

<strong id="card-http-generate" tabindex="-1">本版的请求正文与模型调用</strong>

`request.json()` 读出消息，当前 Adapter 从请求中取得会话编号并找到对应配置。消息和工具经 `self._translate` 转换，`_session_prompt_ids` 得到输入 token。`call_sglang_generate` 使用 Adapter 的模型地址向 `/generate` 发起独立请求，模型结果先回到 Adapter。[请求与输入](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L394-L423) · [模型 HTTP 调用](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L610-L624)

<strong id="card-http-reply" tabindex="-1">本版的协议响应与轨迹记录</strong>

Adapter 解码输出、解析结果，并用 `_build_reply` 生成 CLI 协议材料和内部消息。`_respond` 按请求选择普通 JSON 或流式响应。这个调用成功返回后，Adapter 登记本轮轨迹，保存会话前缀，再把响应对象交给 aiohttp。沙箱中的 CLI 可以继续任务。[解码、解析与响应](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L425-L442) · [两种响应格式](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/anthropic.py#L71-L75) · [记录轨迹与返回](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L463-L475)

**早期版本的一轮请求示例**

[`slime/agent/adapters/common.py`](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/adapters/common.py#L318-L393)

**使用场合**　Claude CLI 已发出一次模型请求，Anthropic Adapter 的 HTTP 路由把它交给继承自 `BaseAdapter` 的 `_run_turn`。这里处理本次请求并维护本轮轨迹；外层 Harness 仍在等待 CLI 整体结束。

**具体内容**　把一个 `request` 关联到会话，组织消息转换、模板编码、模型生成和输出解析；把同一轮结果分别交给 HTTP 响应与轨迹记录，并维护本次请求的在途登记。转换和协议组装由具体 Adapter 实现，模型调用、解析及树的写入由各自的子函数完成。

**本场景的输入与输出**

本函数接收的是 aiohttp 的 `request`。请求到达前已登记路由；请求到达后，aiohttp 根据方法与路径把 `request` 传进来，第 325 行才由 `await request.json()` 得到 `body`。下面用 `body = {...}` 展示请求内容，不表示调用方直接传入了这个字典。来路见接收入口说明。

教学构造，沿用正常、非流式、纯文本场景：下游本次生成“你好。”并正常结束。会话允许继续生成，所需服务已就绪；没有实际运行 CLI 或模型，具体 token ID、logprob 和计数未取得。

**输入**：显式参数是 aiohttp 提供的 `request`，携带下面的请求头与 JSON 正文。`self` 在本场景中是已配置 tokenizer、模型服务地址和轨迹管理器的 `AnthropicAdapter`，本例会话已存在。

```python
# Input：POST /v1/messages 的请求内容
headers = {"Authorization": "Bearer sid-demo"}
body = {
    "model": "slime-actor",
    "system": "你是代码助手。",
    "messages": [{"role": "user", "content": "只回答：你好。"}],
    "tools": [],
    "max_tokens": 128,
    "stream": False,
}
```

本例请求头未要求 `text/event-stream`，正文的 `stream` 为 `False`，因此使用普通响应分支。

**输出与状态变化**：函数返回值只有 `response`，轨迹与请求登记保存在对象状态中。

| 结果 | 本场景的具体内容 | 交到哪里 |
| --- | --- | --- |
| 返回值 `response` | `aiohttp.web.Response`，状态 `200`；JSON 正文中 `content = [{"type": "text", "text": "你好。"}]`，`stop_reason = "end_turn"`，`usage` 保存输入、输出 token 数 | 返回给 aiohttp，由它向 CLI 发送普通响应 |
| 本轮轨迹 | 输入为 `translated`，回复消息为 `{"role": "assistant", "content": "你好。"}`，另有 `turn` 保存 token ID、生成 token 的 logprob、结束原因及解析标记 | `manager.record_turn` 写入该 `sid` 的消息树 |
| 请求登记 | 处理期间登记当前 Task，进入处理主体后的退出移除它 | 更新 `self.inflight[sid]`，保留已存的轨迹 |

**函数内部怎样完成这次处理**

下面三段共同解释一次 `_run_turn` 调用，统一按“代码块 → 分条逻辑说明 → 子函数跳转表”阅读。代码摘自 `common.py`，保留顺序与所示调用的实参；`...` 标出省略的检查、登记、异常或调试代码，各段不是独立可运行程序。已清楚子函数职责时继续读本页；需要实现细节时从段下链接进入，读完回到该段。子卡保留各自的工具调用样例，本页始终使用“你好。”场景。

**1. 请求内容 → 模型输入（325–342）**

```python
body = await request.json()                              # 325：取得请求正文
self._preprocess_body(body)
sid = self._session_id(request, body)                     # 327：归属哪个会话
...  # 检查会话；取 tok = self.tokenizer 与会话 s；登记当前请求
translated, tools_schema = self._translate(body)          # 341：统一消息和工具定义
prompt_ids = _render_token_ids(                          # 342：套模板并编码
    translated, tok, tools=tools_schema, add_generation_prompt=True
)
```

- **`request` → `body`：读取并预处理正文。** 从 HTTP 请求取得 JSON，按当前 Adapter 的协议预处理后交给后续转换。
- **`sid` → 会话 `s`：确定请求归属。** 取得会话标识后，检查会话并准备 tokenizer、会话配置与请求登记；`s` 在下一段生成时使用。
- **`body` → `translated`、`tools_schema`：转换消息和工具定义。** 两份结果一起交给模板编码。
- **`translated`、`tools_schema` 与 `tok` → `prompt_ids`：准备模型输入。** 套用模板，得到模型接收的 `list[int]`。
- **保留中间数据：供后续解析与记录。** `translated` 还要用于记录输入，`tools_schema` 还要用于解析输出中的工具调用；编码后并没有丢弃它们。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| _translate：消息历史和工具定义怎样转换 | 接住 `translated`、`tools_schema`，交给模板编码 |
| _render_token_ids：模板如何接收两份数据 | 接住 `prompt_ids`，进入下面的模型生成 |

**2. 模型生成记录 → 可交付的回复材料（344–354）**

```python
turn = await call_sglang_generate(prompt_ids, s, body, adapter=self, session_id=sid)  # 344
raw_output = tok.decode(turn.output_ids, skip_special_tokens=False) if turn.output_ids else ""
parsed = parse_model_output(                            # 347–352：拆出文本、思考和工具调用
    raw_output,
    tools_schema=tools_schema,
    tool_parser_name=self.tool_parser,
    reasoning_parser_name=self.reasoning_parser,
)
reply = self._build_reply(parsed, turn.finish_reason, translated, tools_schema)       # 353
turn = dataclasses.replace(turn, ill_formed=parsed.ill_formed)                         # 354
```

- **`turn`：保存生成事实。** 包含 `prompt_ids`、`output_ids`、`output_log_probs`、`finish_reason` 和 `ill_formed`。
- **`turn.output_ids` → `raw_output`：解码。** 将输出 token 还原为字符串，供下一步解析。
- **`raw_output` → `parsed`：解析。** 得到可以组织回复的结构化内容；本例文本是“你好。”，没有工具调用。
- **`parsed` → `reply`：组装回复材料。** 提供协议材料 `wire` 与内部消息 `manager_message`，供下一段分别用于响应和记录。
- **`parsed.ill_formed` → 更新后的 `turn`：补齐格式标记。** `dataclasses.replace` 创建新的 `TurnRecord`，只替换 `ill_formed`，其余字段保留；本例值仍为 `False`。更新后的 `turn` 留给后面的轨迹记录。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| call_sglang_generate：请求模型并形成 `TurnRecord` | 用 `turn.output_ids` 解码，其余生成数据继续保留 |
| tok.decode：token 如何还原为字符串 | 将 `raw_output` 交给解析器 |
| parse_model_output：字符串如何拆成结构化内容 | 将 `parsed` 交给回复组装，并读取格式标记 |
| _build_reply：解析结果如何适配当前协议 | 接住 `reply`，进入响应与轨迹记录 |

**3. 同一轮结果 → 协议响应与内部轨迹（356–393）**

```python
response = await self._respond(request, body, reply, in_tok, out_tok, stream)  # 363
...  # 省略响应断开/取消的处理，以及正常路径上的调试回调（376–382）
self.manager.record_turn(                               # 384–390：保存同一轮的内部材料
    sid,
    turn=turn,
    prompt_messages=translated,
    response_message=reply.manager_message,
    metadata={"sid": sid},
)
return response                                         # 391：返回前仍会执行 finally 清理
```

- **响应前准备：得到 `in_tok`、`out_tok` 与 `stream`。** 第 356–357 行先计算 `len(prompt_ids)`、`len(turn.output_ids)`，再结合正文 `stream` 和请求头 `Accept` 决定响应模式，本例为 `False`。对应源码与参数用途仍见 _respond 的输入说明。
- **`reply` → `response`：组织协议响应。** `_respond` 使用 `reply.wire`、token 数和响应模式构造响应；本例普通分支返回响应对象，流式分支在内部写出事件。`turn` 本身不作为 `_respond` 的实参。
- **`translated`、`reply.manager_message` 与 `turn` → manager：保存轨迹。** 正常路径在 `_respond` 返回后，经过调试回调，再将输入消息、内部回复与 token 记录交给 `record_turn`。`response` 不作为树节点传入。
- **`response` → aiohttp：返回本次响应。** 普通分支由 aiohttp 在 handler 返回后发送；前面取得响应对象不能证明 CLI 已收到它。
- **异常退出：后续记录不会执行。** 若在响应处因断开或取消退出，就不会执行后面的 `record_turn`。
- **离开处理主体：清理请求登记。** 正常返回前或异常退出时执行 `finally`，移除当前请求的在途登记；具体状态变化见下方折叠说明。

| 需要展开时进入 | 本次交接及返回后的位置 |
| --- | --- |
| _respond：协议材料怎样形成 HTTP 响应 | 内部读取 `reply.wire`，结合 token 数与模式返回 `response`；正常返回后继续记录轨迹 |
| TrajectoryManager.record_turn：材料怎样写入消息树 | 接收 `translated`、`reply.manager_message` 和 `turn`，更新 manager，返回 `None`；随后返回上面已取得的 `response` |

**本函数的边界**：

- **共同流程**：负责组织一次请求、传递中间结果、响应后记录与退出清理。
- **协议实现**：`self._translate`、`self._build_reply`、`self._respond` 等钩子使用当前具体 Adapter 的实现；本例始终是同一个 `AnthropicAdapter`。
- **函数之外**：工具执行、CLI 决定是否继续，以及整次会话的评估与导出由外部流程负责。

本步读哪些函数由 scope定位；本页及相关函数读完后，用 task flow回顾本 scope 内的整体配合。

</details>

<details>
<summary id="card-claudecodeharness-launch_and_wait"><code>ClaudeCodeHarness.launch_and_wait</code></summary>

[`slime/agent/harness/claude_code.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/claude_code.py#L86-L109)

**使用场合**　`BaseHarness.run` 已准备好账号和 `ctx`，前一步也写好 CLI 配置，现在把任务交给当前 Claude Code Harness 启动。

**具体内容**　从提示与上下文组装 `cmd/env`，给命令加上统计初始化、CLI PID 和等待包装，再委派 `run_agent` 执行，等待并返回结果。

**本场景的输入与输出**

沿用 Step 002 的教学参数，继续操作已经准备好的 `sb`。目录、编号和地址用于说明字段关系，未启动真实 CLI；与前面 auth0-python 的题目数据分开。

```python
ctx = HarnessContext(
    workdir="/workspace/repo",
    session_id="sid-demo",
    adapter_url="http://adapter-host:18001",
)  # model_label 默认是 "slime-actor"
prompt = swe.SWE_PROMPT
time_budget_sec = 300
```

`sb` 提供执行环境，`ctx` 保存目录与连接信息，`prompt` 是任务提示，`time_budget_sec` 是等待预算。当前例子不设置额外命令参数或环境覆盖。

本函数交回一个整数执行结果；正常完成时是 CLI 退出码，下层等待预算耗尽时也可能返回超时码。`cmd` 和 `env` 是中间材料：前者说明启动什么，后者把 Adapter 地址、会话编号等交给 CLI。它们在这里组装，经下层执行后才产生文件与进程变化。

**先看整体图：本地准备、沙箱运行、模型服务怎样接起来**

双线框是 `launch_and_wait` 自身的职责；其余框帮助解释输入最终在哪里使用、结果从哪里回来。图中的模型往返发生在 CLI 运行期间。

```text
╔══════════════════════════════════════════════════════════════════════════════════════════════╗
║ A. 本函数直接职责：Slime / Python 中的 launch_and_wait（86–109）                             ║
╠══════════════════════════════════════════════════════════════════════════════════════════════╣
║ 输入：sb、ctx、prompt、time_budget_sec                                                       ║
║ ① prompt → cmd；ctx 的地址、会话编号、模型标签 → env                                         ║
║ ② 给 cmd 加入：统计清零 → 后台启动 CLI → 保存 PID → wait                                     ║
║ ③ await run_agent(sb, start_cmd=cmd, env=env, ...)                                           ║
║ 等待返回整数结果，再交给 BaseHarness.run                                                     ║
║ 这里组装的是字符串和字典；命令的效果在下层执行时产生                                         ║
╚══════════════════════════════════════════════════════════════════════════════════════════════╝
                   │                                                 ▲
                   │ 下交 cmd / env 等材料                           │ 上返 exit_code
                   ▼                                                 │
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ B. 同一 Slime 进程中的下层：run_agent → exec_and_wait                                        │
├──────────────────────────────────────────────────────────────────────────────────────────────┤
│ 准备 .harness 输出目录，将命令写成启动脚本                                                   │
│ 通过 sb 启动脚本，读取完成文件，取得执行结果                                                 │
│ exec_and_wait 返回 (exit_code, output)，run_agent 只交回 exit_code                           │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
                   │                                                 ▲
                   │ 通过 sb 提交并启动                              │ 读取完成文件
                   ▼                                                 │
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ C. 执行沙箱：启动脚本与独立的 Claude Code CLI                                                │
├──────────────────────────────────────────────────────────────────────────────────────────────┤
│ 实际执行 cmd：清零 compaction.json → 启动 CLI → 写 cli.pid → wait                            │
│ CLI 读取题目和 env；需要模型回复时发出 HTTP 请求                                             │
│ CLI 接收回复后继续工具操作、修改工作区，可能发起下一轮请求                                   │
│ 压缩由 CLI 完成；hook 记录次数，触限时按 PID 发送停止信号                                    │
│ CLI 结束 → wait 返回 → 外层启动脚本写入完成文件                                              │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
                   │                                                 ▲
                   │ HTTP 请求                                       │ 模型回复
                   ▼                                                 │
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ D. 模型请求路径：已有 Adapter 与 SGLang 服务                                                 │
├──────────────────────────────────────────────────────────────────────────────────────────────┤
│ POST /v1/messages → Adapter 按会话编号找到配置 → SGLang 推理                                 │
│ 推理结果 → Adapter 组装协议回复 → 返回给 CLI                                                 │
│ 本区域说明协作关系，请求处理的实现属于其他函数                                               │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

下面三个阶段对应双线框中的①②③。先看本函数怎样组装与委派；遇到下层问题再沿图回查。

<strong id="card-cli-address" tabindex="-1">1. 把 prompt 和 ctx 变成 cmd、env（87–99）</strong>

```python
cmd = f"/usr/local/bin/claude -p {shlex.quote(prompt)} {self.launch_flags}"
extra = os.environ.get(self.extra_args_env, "").strip()
if extra:
    cmd = f"{cmd} {extra}"
env = {
    "ANTHROPIC_BASE_URL": ctx.adapter_url,
    "ANTHROPIC_AUTH_TOKEN": ctx.session_id,
    "ANTHROPIC_MODEL": ctx.model_label,
    **self.static_env,
}
extra_envs = os.environ.get(self.extra_envs_env, "").strip()
if extra_envs:
    env.update(json.loads(extra_envs))
```

- `prompt` 放进 `claude -p` 命令；`self.launch_flags` 提供运行开关。`shlex.quote` 保留提示作为一个命令参数。
- `ctx.adapter_url`、`ctx.session_id` 和 `ctx.model_label` 进入三个 `ANTHROPIC_*` 字段；CLI 后续读取这些环境变量，再向 Adapter 发送模型请求。
- 两个可选配置分别追加命令参数、覆盖环境变量；本例不触发它们。此时已经有启动材料，CLI 仍未在这一段 Python 赋值中启动。

**2. 给启动命令加上统计、PID 和等待（100–108）**

这一段继续修改 `cmd` 字符串。等它在沙箱中执行时，顺序才是：清零统计 → 用 `&` 启动 CLI → 用 `$!` 取该进程 PID → 写入文件 → `wait` 等待这个子进程。

| 运行中使用的文件 | 在这里安排的作用 |
| --- | --- |
| `.harness/compaction.json` | 启动前写入零值，之后由已注册的 hook 更新压缩计数 |
| `.harness/cli.pid` | 记录这次 CLI 的进程编号，供压缩触限时定位停止对象 |

**PID 是当前进程的系统编号。** 它回答“正在运行的是哪个进程”，与软件版本和 Git 快照无关。`wait` 等待这个子进程结束，外层启动脚本随后才能继续记录退出状态。

**3. 交给 run_agent，等待并返回执行结果（109）**

```python
return await run_agent(sb, workdir=ctx.workdir, start_cmd=cmd, env=env, time_budget_sec=time_budget_sec)
```

`sb`、工作目录、完整命令、环境变量和预算一起交给下层。`run_agent` 先准备输出目录，`exec_and_wait` 再写启动脚本、启动并读取完成文件；两者在同一个 Slime 进程中编排沙箱操作。

等待期间，CLI 可以反复请求模型、执行工具和修改工作区。等下层取得结果，本函数将整数原样返回 `BaseHarness.run:104`，再回到 `_generate:287` 的 `agent_exit_code`。

| 需要继续查看时 | 读完回到哪里 |
| --- | --- |
| [run_agent 的当前源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/common.py#L111-L126) · 本步已有卡片 | 返回本函数的 109 行，随后交回 `run:104` |
| [exec_and_wait 与完成标记](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/sandbox.py#L79-L162) · 本步已有卡片 | 结果先交回 `run_agent:115`，再逐层返回 |

</details>

<details>
<summary id="card-anthropicadapter-_register_routes"><code>AnthropicAdapter._register_routes</code></summary>

[`slime/agent/adapters/anthropic.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/anthropic.py#L48-L50)

**使用场合**　创建 AnthropicAdapter 时，继承的 `BaseAdapter.__init__` 已建立 HTTP 应用，现在调用本方法登记协议路由。

**具体内容**　给 `app` 登记两条 POST 路径及其处理函数，返回 `None`；请求实际到达后，由 aiohttp 调用对应处理器。

**本场景的输入与输出**

**输入**：当前 AnthropicAdapter 对象与它已经创建的 `app`。以下为方法完整主体：

```python
app.router.add_post("/v1/messages", self._run_turn)
app.router.add_post("/v1/messages/count_tokens", _count_tokens)
```

**输出**：函数返回 `None`；`app` 中增加以下路由。这里只核对静态登记关系，没有启动真实服务。

| 请求方法与路径 | 对应处理函数 |
| --- | --- |
| `POST /v1/messages` | `self._run_turn`，继承自 BaseAdapter |
| `POST /v1/messages/count_tokens` | `_count_tokens` |

本步只沿第一条请求路径。`self._run_turn` 在这里作为处理函数传入；等 Claude Code 请求 `<adapter_url>/v1/messages`，aiohttp 才将请求交给它。随后 `_run_turn:394` 的 `await request.json()` 读取正文，接回前序模型处理卡片。

**发送端怎样确定路径**：Harness 将基础地址放入 `ANTHROPIC_BASE_URL`，Claude Code 的 Messages 客户端按接口约定发送请求；本函数负责登记接收规则。当前 Codex 配对使用另一条 `/v1/responses` 路径，见归档中保留的发送端与完整 URL。这里没有展开外部 CLI 的内部 HTTP 调用。

</details>

<details>
<summary id="card-run_app_in_thread"><code>run_app_in_thread</code></summary>

[`slime/agent/aiohttp_threaded.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/aiohttp_threaded.py#L46-L98)

**使用场合**　`endpoint` 已创建 Adapter，准备运行其 HTTP 应用，让沙箱中的 CLI 能向它发送请求。

**具体内容**　在后台线程中准备事件循环和 HTTP 监听；调用线程等待启动结果，成功后取得 AppHandle，后台继续运行。

**本场景的输入与输出**

沿用 endpoint 的首次创建场景：当前为 `claude_code`，输入应用是已经登记了路由的 `adapter.app`。假设监听地址为 `0.0.0.0`、请求端口为 `18001`，并在默认等待上限 `15.0` 秒内成功启动；这些值用于静态说明，没有运行实际 Adapter 服务。

**输入**：`app`、`host`、`port`、`thread_name`、`start_timeout_sec` 和 `runner_kwargs`。其中线程名是 `claude_code-adapter`，运行选项沿用上面调用中的取消配置和日志类。

**正常输出**：一个 AppHandle，保存本次服务的运行资源：

| 字段 | 本例返回的内容 |
| --- | --- |
| `host` | `"0.0.0.0"`，监听绑定地址；对外访问主机随后由 endpoint 确定 |
| `port` | `18001`，本例成功监听的实际端口 |
| `thread` | 执行 `_run` 的后台线程对象 |
| `loop` | 在该线程中创建并继续运行的事件循环 |
| `runner` | 管理这个 aiohttp 应用运行与清理的 AppRunner |

**持续状态**：函数返回后，后台线程继续处理 HTTP 请求。调用方拿到句柄后回到 `endpoint:210`，随后读取 `app_handle.port` 组成访问地址；`AppHandle.stop()` 的关闭过程另行阅读。

**先看两个线程怎样交接**

框内是本函数及其嵌套函数 `_run` 的代码职责。下面按执行关系讲解：源码先定义 `_run`，到 `thread.start()` 才由新线程执行它的函数体。第 2 段的等待与第 3 段的启动工作分属两个线程；图示采用启动成功的路径。

```text
╔═══════════════════════════════════════════════════════════════════════╗
║ run_app_in_thread: direct startup code                                ║
║ Caller thread                       HTTP thread                       ║
║ [1] create Event / boxes                                              ║
║ [2] thread.start() ----------------> [3] _run()                       ║
║     started.wait()                       loop / runner / site.start() ║
║                    <------------------- started.set()                 ║
║ [4] return AppHandle                    loop.run_forever()            ║
╚═══════════════════════════════════════════════════════════════════════╝
```

路由已经由 Adapter 配好，例如 `POST /v1/messages` 对应 `_run_turn`。本函数运行该应用；具体消息处理属于之后到达的请求。

**1. 调用线程准备通知与结果容器（61–63）**

```python
started = threading.Event()  # 启动结果的通知，初始未触发
err_box: list[BaseException] = []  # 后台出错时，在这里留下异常
box: dict[str, Any] = {}  # 后台成功时，在这里留下运行资源
```

- 两个线程共享这些对象：`started` 传递通知，`box` 传回成功结果，`err_box` 传回异常。
- 此时只是建立交接所需的对象，HTTP 监听尚未启动。

**2. 启动线程，调用方等待启动结果（87–89）**

```python
thread = threading.Thread(target=_run, name=thread_name, daemon=True)  # 指定新线程要执行的函数
thread.start()  # 启动后，由新线程执行 _run
started.wait(timeout=start_timeout_sec)  # 调用线程等待通知，最多等给定秒数
```

- `_run` 是上面已经定义好的普通函数。`target=_run` 将它交给线程对象，`start()` 触发新线程执行。
- `started.wait(...)` 等待的是启动结果通知。与此同时，HTTP 线程执行下面第 3 段；通知若先到，等待可直接返回。

<strong id="card-http-thread-start" tabindex="-1">3. HTTP 线程建立监听，交出资源并继续运行（65–85）</strong>

```python
def _run() -> None:
    loop = asyncio.new_event_loop()  # 在 HTTP 线程中创建事件循环
    asyncio.set_event_loop(loop)  # 设为本线程的当前循环
    try:
        runner = web.AppRunner(app, **(runner_kwargs or {}))  # 用已有应用及配置准备运行管理对象
        loop.run_until_complete(runner.setup())  # 完成应用的启动准备
        site = web.TCPSite(runner, host, port)  # 指定 HTTP 监听地址与端口
        loop.run_until_complete(site.start())  # 建立监听
        actual_port = port  # 随后从实际 socket 读取端口
        for sock in site._server.sockets:  # type: ignore[attr-defined]
            actual_port = sock.getsockname()[1]
            break
        box["loop"] = loop  # 把运行资源放入共享结果字典
        box["runner"] = runner
        box["port"] = actual_port
        started.set()  # 通知调用线程：结果已准备好
        loop.run_forever()  # 后台继续运行，处理后续请求
    except BaseException as e:  # pragma: no cover
        err_box.append(e)  # 失败时保存异常
        started.set()  # 失败也通知调用线程，结束其等待
        raise
```

- **准备与监听**：`AppRunner` 接住已有 `app`；`TCPSite` 接住监听地址和端口。完成 `site.start()` 后，本例的 HTTP 监听已经建立。
- **交出结果**：从 socket 取得实际端口，将 `loop`、`runner`、`port` 写入 `box`，再调用 `started.set()`。请求端口为 `0` 时，同样从这里取得系统分配的实际端口。
- **持续工作或报告失败**：成功时进入 `loop.run_forever()`，服务继续接收请求；异常时保存错误，也发出通知，让调用方能结束等待并读取异常。因此收到通知后还需要下面的错误检查。

<strong id="card-http-aiohttp" tabindex="-1">这里最关键的连接：创建服务时，已经指定了“收到请求后调用谁”。</strong>

`AppRunner(app)` 接住的是带有路由的应用。`runner.setup()` 继续在 aiohttp 内部创建 Server，把这个应用的 `app._handle` 保存为请求回调；`site.start()` 再把这个 Server 交给事件循环监听。下面节选自 aiohttp v3.12.15。[建立应用回调](https://github.com/aio-libs/aiohttp/blob/v3.12.15/aiohttp/web_app.py#L419-L447) · [启动监听](https://github.com/aio-libs/aiohttp/blob/v3.12.15/aiohttp/web_runner.py#L116-L129)

```python
# Application._make_handler：这里 self 是 app
return Server(self._handle, request_factory=self._make_request, loop=self._loop, **kwargs)

# TCPSite.start：server 来自 runner，参数中的处理逻辑与地址一起交给事件循环
server = self._runner.server
self._server = await loop.create_server(
    server, self._host, self._port,
    # 省略 ssl、backlog 等参数
)
```

<strong id="card-http-dispatch" tabindex="-1">请求到达后，两层回调怎样交接</strong>

aiohttp v3.12.15 的 `RequestHandler._handle_request` 调用保存的应用入口。`Application._handle` 先用 `self._router.resolve(request)` 查路由，再执行匹配的 `handler(request)`。消息请求匹配 `POST /v1/messages` 时，才进入该 Adapter 的 `_run_turn`。[调用应用回调](https://github.com/aio-libs/aiohttp/blob/v3.12.15/aiohttp/web_protocol.py#L500-L514) · [匹配并调用处理函数](https://github.com/aio-libs/aiohttp/blob/v3.12.15/aiohttp/web_app.py#L527-L569)

| 保存在哪里 | 保存的是谁 | 请求到达后做什么 |
| --- | --- | --- |
| aiohttp 的 Server / RequestHandler | `app._handle` | 网络层把解析后的 request 交给这个应用 |
| 这个 app 的路由器 | 当前 Adapter 的 `self._run_turn`，连同 `POST /v1/messages` | 应用匹配方法与路径后，才调用该 Adapter 方法 |

路由中的 `self._run_turn` 是**绑定到当前 Adapter 实例的方法**，所以调用它时已经知道该使用哪个 Adapter。事件循环负责调度网络事件；以上保存的回调决定事件到来后执行什么。其他路径使用其他 handler，未登记的路径返回 404，不能理解为任何请求都会进入 `_run_turn`。

库内部真正执行回调的是 `RequestHandler._handle_request` 的 `await request_handler(request)`；此处保存的 `request_handler` 就是 `app._handle`。随后应用查路由，再执行 `await handler(request)`。完整的保存与调用位置见两层回调的源码证据。这些行为发生在服务启动后的请求处理期，不是本函数逐个直接调用业务方法。

**4. 调用线程检查结果，返回 AppHandle（90–98）**

```python
if err_box:
    raise err_box[0]  # 后台报告失败时，向调用方抛出
return AppHandle(  # 成功路径：把运行资源组装为句柄
    host=host,
    port=int(box["port"]),
    thread=thread,
    loop=box["loop"],
    runner=box["runner"],
)
```

- 正常路径从 `box` 取出刚才后台建立的资源，加上线程对象和绑定地址，形成 AppHandle。
- 返回句柄后，外层继续 endpoint 的地址组装。HTTP 线程仍在运行，双方在通知之后各自继续。

</details>

{{< reading-card-navigation >}}
