---
title: "005 · 登记本次 Agent 执行的会话配置"
weight: 6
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
- **本步问题**：一次 Agent 执行开始前，会话配置怎样按 `sid` 登记到对应的 Adapter，供模型请求与样本导出使用？

### 2. 指挥官函数

- **整体编排**：`examples/coding_agent_rl/generate.py::_generate` 在启动执行沙箱前准备 Adapter、执行编号与会话配置；本步回到这段准备过程。
- **核心入口**：[BaseAdapter.open_session:275–292](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L275-L292)，由 [_generate:270–279](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L270-L279) 调用。
- **选择理由**：Step 001 已看到运行时取用配置，Step 004 已看到结束时取走配置；这里补齐同一份配置最初的创建与登记。

### 3. 给出真正干活的核心骨架

#### 3.1 继承整体骨架，定位第 1 项

沿用前几步的 `evaluation=False` 正常路径。以下为教学裁剪：省略参数、配置、检查、追踪、日志、超时与失败包装，保留业务调用及其顺序；`baseline` 与运行统计接回 Step 002。

```python
adapter.open_session(...)  # 1. 本步：登记会话配置
async with boot_agent_sandbox(...) as sb:  # 2. 启动执行沙箱
    baseline = await swe.prepare_workspace(...)  # 3. 准备工作区，取得初始快照
    agent_exit_code = await harness.run(...)  # 4. 运行 CLI，等待结束
    # CLI 运行期间，通过 HTTP 进入 Step 001 并逐轮记录轨迹
    agent_metrics = await harness.collect_metrics(...)  # Step 002：读取运行统计
    diff_text = await swe.git_diff(...)  # 5. Step 002：提取代码补丁

reward, applied_cleanly = await swe.run_evaluation(...)  # 6. Step 003：独立评测
samples = await adapter.finish_session(...)  # 7. Step 004：导出训练样本
...  # 检查空结果，附加退出信息与截断状态；最终还有会话清理
return samples
```

本步展开第 1 项。执行时，登记先于模型请求与样本导出；阅读时从已读的取用与取出回查登记。`evaluation=True` 也需要登记会话，但会在评测后提前返回，不经过上图的训练样本导出。

#### 3.2 从调用现场认清 Adapter 与编号

先看 [_generate:256–279](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L256-L279)。本轮将服务对象作为必要前置，按“`state` 是谁 → 它提供哪个 Adapter → 在该 Adapter 上登记”阅读。下图按执行顺序裁剪，保留题目信息到执行编号的来源，省略前置检查。

```text
_generate [generate.py:254]
├─ state = _AdapterService(...) [256] → 取得可复用的服务状态
│  └─ 首次初始化：_AdapterService.__init__ [168–182]
│     → 准备共用依赖，建立默认 Agent 的端点
├─ agent_name = agent_name_for(...) [257] → 确定本次使用的 Agent
├─ adapter, adapter_url, _ = state.endpoint(agent_name) [259]
│  └─ _AdapterService.endpoint [184–222] → 取用或创建该 Agent 的 Adapter
├─ md = swe.get_metadata(base_sample, protocol) [261] → 复用已读的题目信息整理逻辑
├─ instance_id = md["instance_id"] [262] → 取得题目编号
├─ session_id = base_sample.session_id = _session_id(...) [269]
│  └─ _session_id [438–443] → 沿用编号，或根据索引、随机串生成编号
└─ adapter.open_session(...) [270–279]
   └─ BaseAdapter.open_session [adapters/common.py:275–292]
```

`state` 是变量名，引用 `_AdapterService` 实例；服务对象保存共用依赖，并用 `_endpoints` 缓存各 Agent 的 `(adapter, adapter_url, app_handle)`。首次创建会初始化，后续可复用已有服务；单例内部机制暂不展开。

沿用 `claude_code → AnthropicAdapter` 示例。`state.endpoint(agent_name)` 交回本次使用的对象与地址；进入 `open_session` 后，`self` 指向其中的 Adapter，`session_id` 对应形参 `sid`。`adapter_url` 留给后续 Harness 使用，不是 `open_session` 的参数。

**已读前置，本步复用**：`md` 的整体含义和 Scaleswe 整理分支已在 Step 003 阅读，见[已有函数记录](/projects/source-reading/slime/step-003/#card-_metadata_scaleswe)。本步只接清 `md["instance_id"] → _session_id → open_session` 的输入关系；图中保留真实调用，元数据整理实现不列为本步新增阅读内容。需要唤起字段背景时回查前序记录，原有缺失值与回退规则仍保留为未知。

登记参数来自采样参数、服务的上下文长度、合并后的模板选项与当前任务的 trace。其他名称背景可回查输入参考目录；旧版示例继续保留其原始来源。

#### 3.3 登记骨架与阅读导航

以下从 [open_session:284–292](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L284-L292)裁剪，只保留新 `sid` 的正常登记；重复编号会抛出 `ValueError`，不会覆盖已有配置。

```python
self.store[sid] = Session(...)  # 创建配置对象，登记到这个 Adapter
# 隐式返回 None；配置留在 store[sid] 中
```

当前先恢复服务对象的模型，再取得 Adapter，最后进入登记；编号规则只作必要回顾。已有初始化卡片已讨论过 `state` 与 Adapter 的关系，可直接用来唤起旧认识，但新版职责拆分与行号以固定源码为准。

| 阅读位置与入口 | 看清什么 | 返回或继续位置 |
| --- | --- | --- |
| ① [_AdapterService · 取得服务对象](#card-_adapterservice) | 服务对象保存共用依赖和按 Agent 缓存的端点。 | 首次创建时进入初始化，已有实例可直接复用。 |
| ①.1 [__init__ · 准备默认端点](#card-_adapterservice-__init__) | 加载 tokenizer，准备模型地址，再调用 `self.endpoint`。 | 默认 Adapter、地址和句柄保存在服务对象上。 |
| ② [endpoint · 选择本次 Adapter](#card-_adapterservice-endpoint) | 按 Agent 类型取出已有端点，首次使用该类型时创建。 | 回到 `_generate:259` 取得本次 Adapter 与地址。 |
| ②.1 [run_app_in_thread · 启动监听](#card-run_app_in_thread) | 首次创建端点时，等后台监听就绪再交回实际端口。 | 回到 `endpoint:210` 组成访问地址。 |
| ③ [_session_id · 取得执行编号](#card-_session_id) | 从已有编号、样本索引或随机串得到本次执行编号。 | `_generate:269` 将同一字符串保存到样本与局部变量。 |
| ④ [open_session · 登记会话](#card-baseadapter-open_session) | 检查编号，将本次配置登记到对应 Adapter。 | `store[sid]` 保存配置，登记完成后准备沙箱。 |
| ④.1 [Session · 登记的对象](#card-session) | 按编号找到本次请求与后续导出所用的配置。 | 回到 `open_session:287–292` 的创建与写入。 |

**停止条件**：能接清“服务对象 → 已监听的 Adapter → 哪次执行的编号 → 登记后的配置”，并连回 `_run_turn` 的取用与 [finish_session](/projects/source-reading/slime/step-004/#card-baseadapter-finish_session)的取出。HTTP 请求分派、服务停止回收、trace 内部处理、模板与前缀算法留待按需展开；后面的沙箱与工作区准备只保留整体位置。

### 版本说明

- **源码基准**：`18868a79b0b083a093798a94ed0f8cb4f71b9c14`；本页入口、整体骨架、局部导航与行号已按此版本核对，见本轮记录。
- **主要变化**：调用处使用 `state.endpoint(agent_name)` 取得 Adapter；`open_session` 新增模板选项与 trace 参数，Session 从两项字段增加为五项。`_session_id` 的函数 AST 与旧版相同，仅更新定位。

{{< step-reading-panes overviewCalls="_generate" stage="1. 本步" tables="0" flow="slime/topics/01-coding-agent-rl/steps/step-005-agent-preparation" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-_adapterservice-__init__"><code>_AdapterService.__init__</code></summary>

[`examples/coding_agent_rl/generate.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L168-L182)

**使用场合**　`_generate` 通过 `_AdapterService(args)` 取得服务对象；这里只看当前进程首次创建时的初始化。

**具体内容**　保存配置，加载 tokenizer，准备长度、解析器与 SGLang 地址，建立端点缓存，再调用 `endpoint` 准备默认 Agent 的服务。

**本场景的输入与输出**

对 `__init__`，这里重点看**传入的配置，最后变成了对象中的哪些字段**。`__init__` 自身返回 `None`；`state = _AdapterService(args)` 得到初始化后的服务对象。

本轮只看准备共用依赖的 169–174 行。下面保留原语句，补上紧邻注释；这里的 `self` 就是初始化完成后由 `state` 引用的服务对象。

```python
self.args = args  # 保存整份输入配置，供后续使用

# 模型路径 → 加载后的 tokenizer 对象
self.tokenizer = load_tokenizer(args.hf_checkpoint, trust_remote_code=True)

# 读取上下文长度并转为整数；未配置或为空时使用 0
self.max_context_len = int(getattr(args, "rollout_max_context_len", 0) or 0)

# 保存工具解析器的名称；未配置或为空时使用 None
self.tool_parser = getattr(args, "sglang_tool_call_parser", None) or None

# 保存思考解析器的名称；未配置或为空时使用 None
self.reasoning_parser = getattr(args, "sglang_reasoning_parser", None) or None

# 模型服务的主机与端口 → URL 字符串
self.sglang_url = f"http://{args.sglang_router_ip}:{args.sglang_router_port}"
```

函数后半段还会初始化 `_endpoints`，委托 endpoint 准备默认端点，并保存 `adapter`、`adapter_url`、`app_handle`。这里先保留这个交接位置，具体过程接下来单独读。

</details>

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

**进入与返回**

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
<summary id="card-_adapterservice-endpoint"><code>_AdapterService.endpoint</code></summary>

[`examples/coding_agent_rl/generate.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L184-L222)

**使用场合**　初始化默认 Agent 的服务，或 `_generate` 根据本次 `agent_name` 取得对应 Adapter。

**具体内容**　优先返回缓存；未缓存时创建 Adapter、启动它的 HTTP 应用、组成对外地址，缓存并返回三元组。

**本场景的输入与输出**

静态构造例：`agent_name="claude_code"`，`self._endpoints={}`，服务共用依赖已经准备好；假设绑定 `0.0.0.0:18001` 成功，对外主机配置为 `192.0.2.10`。

**输入**：服务对象与 Agent 名称；`tokenizer`、模型服务地址和配置等从 `self` 取得。

**输出**：`(A, "http://192.0.2.10:18001", H)`。`A` 是新建的 AnthropicAdapter，`H` 是后台服务的 AppHandle。同时保存 `self._endpoints["claude_code"]`。这些值是源码推导，未启动真实服务。

已有端点会直接复用。下面重点看首次创建时的三段职责；这里的 `self` 一直是 `_AdapterService` 实例，局部变量 `adapter` 指向新构造的 Adapter 对象。

<strong id="card-adapter-selection" tabindex="-1">1. 用服务对象已有的依赖构造 Adapter（187–195）</strong>

```python
_, adapter_cls = _AGENTS[agent_name]  # 选出当前 Agent 对应的 Adapter 类
adapter = adapter_cls(  # 把服务对象中已准备的依赖交给新 Adapter
    tokenizer=self.tokenizer,
    sglang_url=self.sglang_url,
    tool_parser=self.tool_parser,
    reasoning_parser=self.reasoning_parser,
    fork_threshold_tokens=CONFIG.fork_merge_threshold,
    rollout_args=self.args,
)
```

- `_AGENTS` 将 `claude_code` 对应到 AnthropicAdapter，`codex` 对应到 ResponsesAdapter。
- `adapter` 已是 Python 对象，拥有 `app`；此时尚未经过下面的 HTTP 监听启动。

**2. 启动这个 Adapter 的 HTTP 服务，取得句柄（200–209）**

`run_app_in_thread` 在当前 Python 进程内启动后台线程，让 `adapter.app` 监听 HTTP 请求；收到请求后，由 Adapter 注册的逻辑处理消息。`app_handle` 是返回的服务句柄，保存线程、事件循环、runner 和实际监听端口。

**端口在调用参数处看。** 下面是阅读用调用节选：

```python
app_handle = run_app_in_thread(
    adapter.app,
    host=CONFIG.adapter_bind_host,  # HTTP 服务的监听绑定地址
    port=CONFIG.adapter_port if not self._endpoints else 0,  # 请求监听的端口
    # 阅读节选：这里省略 thread_name 和 runner_kwargs
)
```

`port` 指定这个 HTTP 服务的监听入口。第一份端点使用配置的端口；后续新建端点传入 `0`，由系统分配可用端口。正常启动后，`app_handle.port` 保存实际监听端口。

<strong id="card-adapter-address" tabindex="-1">3. 整理访问地址，保存并交回三项结果（210–222）</strong>

**IP 在取得对外主机地址的语句处看。**

```python
# 自动取得当前节点 IP，或直接采用已配置的对外主机
public_host = get_current_node_ip() if CONFIG.adapter_public_host == "auto" else CONFIG.adapter_public_host
```

node 可以先理解为运行 Adapter 服务的计算节点，node IP 是它的网络地址。配置为 `"auto"` 时取得当前节点 IP；显式配置时直接使用该对外主机地址。

**最后只看两者怎样组合。** `public_host` 来自上面，`app_handle.port` 来自前一段启动结果：

```python
adapter_url = f"http://{public_host}:{app_handle.port}"  # 对外主机 + 实际端口 → 访问地址
# 省略日志
self._endpoints[agent_name] = (adapter, adapter_url, app_handle)  # 保存，供以后复用
return self._endpoints[agent_name]  # Adapter 对象、访问地址、服务句柄
```

例如 `public_host="192.0.2.10"`、`app_handle.port=18001` 时，得到 `http://192.0.2.10:18001`。这是示意值；URL 随后交给 Harness，供沙箱中的 CLI 访问。若调用者是 `__init__`，返回的三元组先保存为默认字段；若是 `_generate`，则解包为本次任务的局部变量。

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

**3. HTTP 线程建立监听，交出资源并继续运行（65–85）**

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

<details>
<summary id="card-_session_id"><code>_session_id</code></summary>

[`examples/coding_agent_rl/generate.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L438-L443)

**使用场合**　`_generate` 已从 `md` 取得题目编号 `instance_id`，在调用 `open_session` 登记配置前，需要为本次 Agent 执行取得一个 `session_id`。

**具体内容**　优先返回样本已有的非空编号；没有旧编号时，若两个样本索引都不是 `None`，用题目编号与索引拼接；否则用题目编号与随机串拼接。返回字符串，本函数不修改 Sample，也不登记 Session 配置。

**本场景的输入与输出**

沿用 base_sample 参考中的源码测试例子：题目编号为 `demo-1`，两个索引均为 `0`，原先没有执行编号。下面只展示本函数实际读取的字段，Sample 中的其他内容仍然存在。

**输入**：函数中的 `sample` 对应调用方的 `base_sample`；`instance_id` 是另一个实参。

```text
sample → base_sample（Sample 对象）
    session_id = None
    index = 0
    group_index = 0

instance_id = "demo-1"
```

**输出**：返回一个字符串。

```python
"cagent-demo-1-0-0"
```

- 其中 `demo-1` 来自题目编号，后面两个 `0` 分别来自 `sample.index` 与 `sample.group_index`。
- 本函数返回时尚未修改 `sample.session_id`；外面的赋值语句随后才将返回值写回 `base_sample.session_id`，并保存为局部变量 `session_id`。
- `metadata` 和 `prompt` 不参与本函数的拼接。题目编号已经在调用前从 `md["instance_id"]` 取出，再作为单独参数传入。

**实际规则：依次选择一种返回方式（438–443）**

```python
def _session_id(sample: Sample, instance_id: str) -> str:
    if sample.session_id:  # 优先沿用已有编号
        return sample.session_id
    if sample.index is not None and sample.group_index is not None:  # 两个索引都有值，0 也可用
        return f"cagent-{instance_id}-{sample.index}-{sample.group_index}"
    return f"cagent-{instance_id}-{secrets.token_hex(8)}"  # 缺少索引时补随机后缀
```

1. **已有非空编号**：直接返回，例如 `"saved-id"`；不再把它与题目编号或索引拼起来。
2. **没有旧编号，且两个索引齐全**：返回 `cagent-{instance_id}-{index}-{group_index}`，本例就是 `"cagent-demo-1-0-0"`。判断的是是否为 `None`，所以索引 `0` 可以使用。
3. **没有旧编号，且至少一个索引缺失**：返回题目编号加随机串，例如 `cagent-demo-1-<16位十六进制随机串>`。这里是形状示意；`secrets.token_hex(8)` 的具体结果不固定。

相同题目编号与索引会拼出相同字符串，本函数不检查 Adapter 中是否已登记该编号。返回后接到 BaseAdapter.open_session，由那里处理配置登记和重复编号。

</details>

<details>
<summary id="card-baseadapter-open_session"><code>BaseAdapter.open_session</code></summary>

[`slime/agent/adapters/common.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L275-L292)

**使用场合**　`_generate` 已取得 Adapter 和本次执行编号，在运行 Agent 之前登记会话状态。

**具体内容**　检查重复 sid，整理传入配置，创建 Session 并保存到 `self.store[sid]`；正常返回 `None`。

**本场景的输入与输出**

接住 _session_id 的例子：`instance_id="demo-1"`，两个索引为 0，得到 `sid="cagent-demo-1-0-0"`。下面采用无追踪引用、空模板附加选项的教学构造，只验证登记效果；实际调用的输入由上面的调用方提供。

**输入与调用前状态**：

```python
sid = "cagent-demo-1-0-0"
sampling_defaults = {"temperature": 0.7, "top_p": 0.9}
max_context_tokens = 4096
apply_chat_template_kwargs = {}
trace = None
self.store = {}  # 仅表示本例调用前的状态；本函数不会重置整个 store
```

**返回值**：`None`。**保存结果**：`self.store[sid]` 是新建的 Session，其字段为：

```python
Session(
    sampling_defaults={"temperature": 0.7, "top_p": 0.9},
    max_context_tokens=4096,
    apply_chat_template_kwargs={},
    prompt_prefixes=[],
    trace=None,
)
```

`prompt_prefixes` 由 Session 的默认工厂建立，本函数没有传入它。字段定义见 Session 类卡。sid 是字典的键，不是 Session 的字段；题目描述、镜像和工作目录仍由 `base_sample` / `md` 承载。

**用现成编号创建并登记 Session（284–292）**

```python
"""Register a fresh per-sid Session; sids must be unique."""
if sid in self.store:  # 防止覆盖已登记的同名会话
    raise ValueError(f"session_id {sid!r} already exists; sids must be unique per agent run")
self.store[sid] = Session(  # 新建会话状态，用现成的 sid 关联
    sampling_defaults=dict(sampling_defaults or {}),
    max_context_tokens=int(max_context_tokens or 0),
    apply_chat_template_kwargs=dict(apply_chat_template_kwargs or {}),
    trace=trace,
)
```

- 同一个 sid 已存在时抛出 `ValueError`，原记录保留。
- 两个 `dict(...)` 各创建一份顶层字典，长度转为整数；trace 引用直接保存。
- 先由 `Session(...)` 创建对象，再赋给 `self.store[sid]`。本例完成后，用同一个 sid 能取回这份状态。
- HTTP 服务已经由前面的 endpoint 准备好；此处完成当前进程内的状态登记。

**这份状态随后由谁使用**

| 位置 | 与本步的交接 |
| --- | --- |
| [_run_turn:405–413](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L405-L413) | 按 sid 取得 Session，供本次模型请求使用；具体配置消费不在这里展开 |
| finish_session | 会话结束时取出并移除 Session，将长度配置交给轨迹导出 |

本方法结束后返回 `_generate`，随后进入执行沙箱的准备。本轮在登记后的对象状态处停下。

</details>

<details>
<summary id="card-session"><code>Session</code></summary>

[`slime/agent/adapters/common.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L46-L57)

**对象职责**

一个 Session 保存一次 Agent 执行的局部状态：采样和模板配置、上下文长度、提示词前缀记录，以及追踪引用。Adapter 用 `store[sid]` 把它关联到执行编号；Session 自身没有 sid 字段。

**字段总览**

当前版本共五项字段。下表只展开本次创建时怎样得到它们。

| 字段 | 含义 | 本轮展开的用法 |
| --- | --- | --- |
| `sampling_defaults` | 会话的默认采样参数；默认独立空字典 | open_session 用 `dict(...)` 复制传入字典后保存 |
| `max_context_tokens` | 会话上下文长度配置；默认 0 | open_session 整理为整数；finish_session 后续读取它 |
| `apply_chat_template_kwargs` | 生成提示词时使用的模板附加选项；默认独立空字典 | open_session 用 `dict(...)` 复制后保存 |
| `prompt_prefixes` | 本会话已记录的提示词前缀信息，元素为 PromptPrefix；默认独立空列表 | open_session 不传此字段，初始化为 `[]`；后续记录与匹配流程按需回查 |
| `trace` | 本会话的 TraceHandle 引用或 None | open_session 直接保存传入引用；追踪内部不在这里展开 |

原始字段声明：

```python
@dataclasses.dataclass
class Session:
    sampling_defaults: dict = dataclasses.field(default_factory=dict)
    max_context_tokens: int = 0
    apply_chat_template_kwargs: dict = dataclasses.field(default_factory=dict)
    prompt_prefixes: list[PromptPrefix] = dataclasses.field(default_factory=list)
    trace: TraceHandle | None = None
```

只省略源码类说明文字。默认工厂在未传该字段时创建新的字典或列表；open_session 中显式的字典复制由调用者完成，不是 dataclass 自动复制全部参数。

</details>

{{< reading-card-navigation >}}
