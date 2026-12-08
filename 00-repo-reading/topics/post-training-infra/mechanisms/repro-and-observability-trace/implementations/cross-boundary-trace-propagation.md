# 切口一 · 并发与跨边界 Trace：同协程靠 `ContextVar`，跨 HTTP 靠什么接力？

[专题导航](../README.md) · [先看概览图](../repro-and-observability-trace-mechanism.md) · [下一刀：分层落盘与双阀门](tiered-rollout-dump-and-replay.md) · [PR 锚点](../../../snapshots/2026-12-04/anchors/repro_and_observability_trace.md)

## 1. 一句话核心矛盾

同进程高并发跑 `#12` 和 `#13` 两道修代码题时，Python 的 `ContextVar` 可以防止协程在 `await` 处串台。但一旦架构像 `#1 Agent Harness` 的 Slime 那样，**沙箱里的外部 CLI 通过 HTTP 请求打到框架外的 `BaseAdapter`**，HTTP handler 跑在另一套请求上下文里——原本绑在 rollout 协程上的 `ContextVar` **瞬间变成空的**。

| 框架与 `#1` 的循环位置 | `ContextVar` 能不能一路通到底？ | 怎么把多轮模型/工具调用串回 `#12` 题？ |
| :--- | :---: | :--- |
| **Slime `18868a79`**（循环在沙箱 CLI 进程，HTTP 调 `BaseAdapter`） | **不能**（过 HTTP 就断） | 先在 `open_session(sid, trace=...)` 把 `base_sample.trace` 显式寄存在会话表；HTTP 进来按 `sid` 认领后，再在 handler 协程内重启 `ContextVar` 栈 |
| **verl `e5a627cf`**（循环在框架内 `ToolAgentLoop` 协程） | **能**（全程在同一协程树内） | 入口套一层 `with rollout_trace_attr(..., trace=...)` 绑 `ContextVar` 与抽样开关，内层 `ToolAgentLoop.run` / `ToolParser` 直接贴 `@rollout_trace_op` |

---

## 2. Slime 源码拆解：从 `_generate` 跨过 HTTP 写进同一份 `sample.trace`

### 2.1 第一段：同协程内双 `ContextVar` 栈怎样自动挂父子 Span？

在 [slime/observability/trace_utils.py · L47–54, L345–392](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L345-L392) 里，`trace_span` 是一个 `@contextmanager`：`yield` 之前在 `with` 进入时执行，`yield` 之后在 `with` 退出时执行。每个 `with trace_span(target, name):` 因此干三件事——**读栈顶找爹 → 往载体追加 `span_start` → 压栈，退出时 `reset(token)` 出栈**：

```python
# slime/observability/trace_utils.py (18868a79 裁剪，省略异常吞掉逻辑、空 handles 分支与 _TRACE_HANDLE_STACK)
_TRACE_STACK: contextvars.ContextVar[tuple[tuple[str, str], ...]] = contextvars.ContextVar(
    "slime_trace_stack", default=()
)

@contextmanager
def trace_span(target, name, *, attrs=None, record_error=True):
    handles = _coerce_handles(target)          # Sample / TraceHandle / list → handles 列表

    # ── 进入 with 时执行（yield 之前）──
    stack_before = _TRACE_STACK.get()
    span_records, new_entries = [], []
    for handle in handles:                     # 一个 span 可同时写进多个样本的载体
        span_id = _new_span_id()
        parent_span_id = handle.parent_span_id or _get_current_parent_span_id(
            handle.trace_id, stack=stack_before
        )
        _append_event(handle, kind="span_start", name=name,
                      span_id=span_id, parent_span_id=parent_span_id, attrs=attrs)
        span_records.append((handle, span_id))
        new_entries.append((handle.trace_id, span_id))

    token = _TRACE_STACK.set(stack_before + tuple(new_entries))   # 一次性压入所有新 span
    try:
        yield span_context                     # ← with 块里的代码在这里运行
    finally:
        # ── 退出 with 时执行（正常或异常都会走到这里）──
        _record_span_end(span_records, name=name, attrs=...)
        _TRACE_STACK.reset(token)
```

> `with` 为什么能挂住进入和退出，见本节末尾的折叠块。

看两处关键设计：
1. **为什么存的是 `(trace_id, span_id)` 不可变元组而不是 `list`？** `asyncio` 派生子任务时会浅拷贝 `ContextVar` 引用；如果存可变 `list`，子协程 `append` 会污染父协程。用不可变 `tuple` + `.set(stack_before + ...)` + `finally: reset(token)`，并发协程互不干扰。
2. **为什么 `_get_current_parent_span_id` 按 `trace_id` 倒序找？** 同一事件循环上即使有多个 handle 交错嵌套，也只会认回**同一个 `trace_id`** 最近的父 span。

<details>
<summary>补充 · 为什么 <code>with trace_span(...)</code> 能在“进入”和“退出”时自动压栈、出栈？</summary>

`trace_span` 是被 `@contextmanager` 装饰的生成器函数，`yield` 把函数切成两半（教学裁剪，合并简化了上面的细节）：

```python
@contextmanager
def trace_span(target, name, ...):
    stack_before = _TRACE_STACK.get()                       # yield 之前：进入 with 时执行
    token = _TRACE_STACK.set(stack_before + new_entries)    # 压栈
    try:
        yield span_context                                  # with 块里的代码在这里运行
    finally:
        _TRACE_STACK.reset(token)                           # yield 之后：退出 with 时执行，出栈
```

| 时刻 | 执行的部分 | 对 `_TRACE_STACK` 的作用 |
| --- | --- | --- |
| `with` 进入 | `yield` 之前 | `get()` 读到外层栈，`set()` 压入新 span |
| `with` 块内部 | 调用方自己的代码 | 嵌套的 `trace_span` 在这里 `get()`，栈顶就是刚压入的 span |
| `with` 退出（正常或异常） | `yield` 之后，`finally` | `reset(token)` 还原成 `stack_before` |

要点：
- 这是**同步** `with`，不是协程专用；写在 `async def` 里、块中有 `await` 也成立，因为 `ContextVar` 按 asyncio Task 隔离。
- 异常时 `except BaseException` 先记录 `span_end` 再 `raise`，最后仍走 `finally`，栈不会残留。
- 栈是不可变 tuple，每次新建再 `set`，所以 `reset(token)` 能整体还原。

原理课：[21 · yield 暂停](/projects/python-async-concurrency/21-yield-pause/)、[21 · 资源生命周期](/projects/python-async-concurrency/21-resource-lifecycle/)；`set`/`reset` 的 token 见 [24.2](/projects/python-async-concurrency/24-contextvar-reset/)。

</details>

### 2.2 第二段：跨 HTTP 边界怎么接力？（`open_session` → `_run_turn`）

`_TRACE_STACK` 只在同一个协程上下文里有效。Adapter 的 HTTP handler 跑在 adapter 自己的事件循环里，看不到 rollout 协程的栈，源码注释也写明：*carry the rollout trace explicitly rather than relying on contextvars*。所以先把 carrier 存进 `adapter.store`，handler 里再按 `session_id` 取回并重建栈。入口在 [examples/coding_agent_rl/generate.py · L269–295](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L269-L295) 与 [slime/agent/adapters/common.py · L405–424](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L405-L424)。

**① 发请求前：rollout 侧把 carrier 存进 store**

```python
# examples/coding_agent_rl/generate.py:269-273
session_id = base_sample.session_id = _session_id(base_sample, instance_id)
adapter.open_session(
    session_id,
    trace=import_trace(export_trace(bind_trace(base_sample)), base_sample.trace),
    ...
)
# 随后外层进入 trace_span(base_sample, "agent_run") 并 await harness.run(...)
```

`bind_trace(base_sample)` 在 `base_sample.trace` 上建好 `{"trace_id": ..., "events": []}`；`import_trace(...)` 返回的 `TraceHandle` 其 `.carrier` **仍指向同一份字典**，存入 `adapter.store[session_id].trace`。

**② HTTP 进来：逐行看代码与数据**

> 教学裁剪：`s = self.store["sess-12"]` 裁剪自 `common.py:405` 的 `self.store.setdefault(sid, Session())`；省略 `record_error=False` 与 `if s.trace else nullcontext()` 守卫。`sp-N` 与 §2.3 的真实标本编号一致。

```text
代码（保持源码缩进）                                            数据状态（执行完该步后）
──────────────────────────────────────────────────────────────────────────────────────────────────────────────
s = self.store["sess-12"]                           # ①       carrier A = {"trace_id":"trace-12","events":[...]}   ← 已含 agent_run sp-1
                                                              s.trace   = Handle(trace-12, →A, parent=None)
                                                              STACK     = ()   ← 新 HTTP 协程，初始栈为空；sp-1 在 A 里，不在这个栈里

with trace_span(s.trace, "agent_model_turn"):       # ② 进入    STACK = (t12·sp-6)
                                                              A.events += span_start agent_model_turn
                                                                          sp-6, parent=None

    target = bind_trace_carrier(s.trace.carrier)    # ③       STACK、events 都不变
                                                              target = Handle(trace-12, →A, parent=None)

    with trace_span(target, "agent_tokenize"):      # ④ 进入    STACK = (t12·sp-6, t12·sp-7)
                                                              A.events += span_start agent_tokenize
                                                                          sp-7, parent=sp-6   ← 从栈顶找到

        translated, tools_schema = self._translate(body)
        prompt_ids = _session_prompt_ids(...)       # ⑤       STACK、events 都不变

                                                    # ⑥ 退出    reset → STACK = (t12·sp-6)
                                                              A.events += span_end sp-7

    turn = await call_sglang_generate(...)          # ⑦       内部开合 sglang_generate (sp-9, parent=sp-6)

                                                    # ⑧ 退出    reset → STACK = ()
                                                              A.events += span_end sp-6
──────────────────────────────────────────────────────────────────────────────────────────────────────────────
对象关系：
  s.trace ─┐
           ├──► carrier A {"trace_id":"trace-12","events":[...]}   ← 事件只写这一份
  target  ─┘     两个 Handle 不同对象，carrier 是同一份字典
```

读图要点：
1. **新建 handle 不新建 carrier。** `bind_trace_carrier` 只给已有字典套一个 `parent_span_id=None` 的 handle（[trace_utils.py · L257](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L257)），所以事件始终写进同一份 `sample.trace`。
2. **父 span 由栈决定。** handle 的 `parent_span_id` 为空时，`_get_current_parent_span_id` 在 `_TRACE_STACK` 里按 `trace_id` 倒序找，`sp-7`、`sp-9` 因此挂到 `sp-6`。同样的 `bind_trace_carrier` 写法在 `call_sglang_generate`（[common.py · L594–612](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L594-L612)）里再出现一次。
3. **`sp-6` 的父是 `null`。** `sp-1`（`agent_run`）已写在 A 里，但它压的是 rollout 协程的栈；handler 的栈是 `()`，找不到它。（这是对代码的推断，源码未明说。）
4. **导出时原样带走。** 任务收尾 `TrajectoryManager` 导出训练 `Sample`（即使 TITO 切段拆成多条）时执行 `sample.trace = base_sample.trace`（[trajectory.py · L342–344](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L342-L344)）。

### 2.3 一条真实 `#12` 样本的 `sample.trace["events"]` 标本

跑完第 `#12` 号修代码题（同时并发跑着 `#13` 题，占用 `sp-2..5` 与 `sp-8`）后，`sample.trace["events"]` 里的 `span_start` 骨架如下——**`#13` 的任何 Span 都不会混进来**：

```json
[
  {"type": "span_start", "name": "agent_run",        "sample_id": 12, "attempt": 0, "span_id": "sp-1",  "parent_span_id": null},
  {"type": "span_start", "name": "agent_model_turn", "sample_id": 12, "attempt": 0, "span_id": "sp-6",  "parent_span_id": null},
  {"type": "span_start", "name": "agent_tokenize",   "sample_id": 12, "attempt": 0, "span_id": "sp-7",  "parent_span_id": "sp-6"},
  {"type": "span_start", "name": "sglang_generate",  "sample_id": 12, "attempt": 0, "span_id": "sp-9",  "parent_span_id": "sp-6",
   "attrs": {"input_tokens": 1024, "queue_time": 0.04, "cached_tokens": 512, "http_status": 200}},
  {"type": "span_start", "name": "evaluation",       "sample_id": 12, "attempt": 0, "span_id": "sp-10", "parent_span_id": null,
   "attrs": {"reward": 0.0, "applied_cleanly": true}}
]
```

> **留意一个小细节**：因为 `open_session` 发生在进入 `with trace_span(base_sample, "agent_run")` 之前，所以 `sp-6 (agent_model_turn)` 的 `parent_span_id` 是 `null`（它和 `agent_run` 共享同一个 `trace_id` 与 `sample_id=12` 载体）；而进入 `agent_model_turn` 之后，同一 HTTP 协程内的 `sp-7` 与 `sp-9` 都通过 `_TRACE_STACK` 自动挂到了 `sp-6` 下面。如果样本重试，`trace_next_attempt()` 会把 `attempt` 递增为 `1` 继续写入同一份载体。

---

## 3. verl 对照：进程内白盒循环怎么做抽样短路？

在 `verl` 里，多轮循环跑在框架自己的 `ToolAgentLoop.run()` 协程内，没有“黑盒 CLI 跨 HTTP 回调代理”这道墙。它的工程重心不在“跨进程传载体”，而在**未抽中的样本怎样做到零额外开销**，避免全量上报和 `token2text` 解码把远端 Weave/MLflow 平台和本机 CPU 打爆。

机制建立在两个 `ContextVar` 上，和 Slime 的 `_TRACE_STACK` 是同一类东西：一个负责写，一个负责读。外层入口在 [agent_loop.py · L791](file:///home/hongshi/projects/verl/verl/experimental/agent_loop/agent_loop.py#L791)。

```python
# verl/utils/logger/rollout_trace.py（本地检出 4f35088d 裁剪：以 weave 为例，
# 省略 mlflow/trackio 分支、backend is None 放行、inspect 取入参与 functools.wraps）
_trace_enabled: ContextVar[bool] = ContextVar("_trace_enabled", default=True)           # L27
_trace_attributes: ContextVar[dict | None] = ContextVar("_trace_attributes", default=None)  # L28

@contextlib.contextmanager
def rollout_trace_attr(sample_index=None, step=None, ..., trace: bool = True):  # L132
    if backend is not None and not trace:           # 已配后端、未被抽中：只关开关
        tok = _trace_enabled.set(False)
        try: yield
        finally: _trace_enabled.reset(tok)
        return
    attrs = {"sample_index": sample_index, "step": step, ...}
    tok = _trace_attributes.set(attrs)              # 被抽中：写入样本标签
    try: yield                                      # weave 分支还会 with weave.attributes(attrs)
    finally: _trace_attributes.reset(tok)

def rollout_trace_op(func):                         # L364；贴在 ToolAgentLoop.run 等方法头上
    async def async_wrapper(self, *args, **kwargs):
        if not _trace_enabled.get():                # ① 读开关：False 则零开销直调原函数
            return await func(self, *args, **kwargs)
        attrs = _current_trace_attributes()         # ② 读标签（weave 读其 SDK 的 call_context，其余读 _trace_attributes）
        call = tracer.create_call(op=func.__qualname__, inputs=..., attributes=attrs)
        result = await func(self, *args, **kwargs)  # ③ 跑原本的 ToolAgentLoop.run
        tracer.finish_call(call, output=result)     # ④ 结果（可选 token2text 解码）发往后端
        return result
    return async_wrapper
```

和 Slime 的区别：Slime 的 `trace_span` 一个函数既管上下文又写事件，落进 `sample.trace["events"]`；verl 把“带标签”（`with`）和“记录一次调用”（装饰器）拆开，落到外部后端，不写进样本。

**为什么一个用 `with`，一个用装饰器：**

| 要管的是 | 形式 | verl 里的对应 |
| --- | --- | --- |
| 一段范围，进入时设置、退出时必须还原 | `with`（context manager） | `rollout_trace_attr`：圈出“一道题”的整个处理过程 |
| 对某个函数的每次调用做同一件事 | 装饰器 | `rollout_trace_op`：每次调用被装饰的方法时登记一次 |

两者配合：`with` 先把标签设好，装饰器在函数每次被调用时去读它。判断依据是记录单位（范围还是调用），不是对象“单个与否”。

### 跑一道题时，两个 ContextVar 怎么变？

缩进表示调用嵌套：`with` 是外层，`run` 在它里面；`async_wrapper` 是 `@rollout_trace_op` 替换 `run` 后实际执行的函数，所以它的前后半段缩在 `run` 的调用位置里。

```text
代码（保持缩进，#12 题 trace=True）               谁在起作用            _trace_enabled _trace_attributes       后端动作
──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
（进入前，模块默认）                              —                     True        None                    —
with rollout_trace_attr(12, step=10):             ① with：写标签        True        {sample_index:12,...}   —
    await agent_loop.run(sampling_params)         ② 调用，换成替身      True        {sample_index:12,...}   —
        # async_wrapper 前半段                    ② 装饰器：读开关与标签 读到 True   读出 {sample_index:12}  create_call(...)
        result = await func(self, ...)            ③ 原 run 函数体       True        {sample_index:12,...}   —
        # async_wrapper 后半段                    ④ 装饰器：登记结果    True        {sample_index:12,...}   finish_call(out)
# with 块结束，finally: reset                     ⑤ with：还原          True        None                    —
```

未抽中的 #13 题（`trace=False`）：① 只把 `_trace_enabled` 改成 `False`，② 第一行读到 `False` 直接跳去 ③ 跑原函数返回，`create_call` 和 `finish_call` 都不发生。

<details>
<summary>补充 · <code>@rollout_trace_op</code> 怎样在定义类时把 <code>run</code> 换成 <code>async_wrapper</code>？</summary>

调用处只有一行 `@rollout_trace_op`，方法体里没有监控代码。关键是分清两个时刻：

```python
class ToolAgentLoop:
    @rollout_trace_op            # 定义类时执行一次，等价于 run = rollout_trace_op(run)
    async def run(self, sampling_params): ...

# 此后 ToolAgentLoop.run 这个名字指向 async_wrapper（原 run 存在其闭包变量 func 里）
await agent_loop.run(sp)         # 每次调用实际进入 async_wrapper，在 await func(...) 前后各包一层
```

装饰器基础见本仓 [21 · 装饰器](/projects/python-async-concurrency/21-decorators/)。

</details>

<details>
<summary>前提与裁剪说明</summary>

- 上面的代码只画了 weave 主线；`_trace_enabled.set(False)` 只在“已配后端且 `trace=False`”时执行，`_trace_attributes.set` 只在配了后端且有 attributes 时执行。未配后端时，`async_wrapper` 因 `backend is None` 同样直接放行，结果相同，原因不同。
- `_current_trace_attributes()`（L309）：weave 后端读 weave 自己的 `call_context.call_attributes`，其他后端读 `_trace_attributes`。
- 本地检出里有 14 处 `@rollout_trace_op`，分布在 `tool_agent_loop.py`、`tool_parser.py`、`base_tool.py`、`single_turn_agent_loop.py`、`llm_server.py` 5 个文件。贴装饰器后这些方法体内不用塞监控代码，外层用一次 `with rollout_trace_attr(...)` 即可。
- `sample_index=12/13` 为教学数据，与 §2.3 的样本编号对齐。

</details>

### Slime 与 verl：记录的取舍

| | Slime（`trace_span`） | verl（`rollout_trace_attr` + `rollout_trace_op`） |
| --- | --- | --- |
| `ContextVar` 里放什么 | span 栈 `(trace_id, span_id)` | 样本标签 `{sample_index, step, ...}` 与“是否抽中”开关 |
| 记录单位 | 任意一段代码（调用处手写 `with`） | 被装饰的函数调用（定义处贴 `@`） |
| 记录什么 | 时间戳和父子关系（`span_start` / `span_end`） | 函数名、入参、输出、异常、标签（耗时由后端算） |
| 落到哪里 | 样本自己的 `sample.trace["events"]` | 外部后端（weave / mlflow / trackio） |

两边都靠 `ContextVar` 在进入和退出时携带上下文，差别只在记录单位和记录内容。

> 表中 verl 的“耗时由后端算”和“记录什么”来自对 `rollout_trace_op` 三个分支的阅读：verl 自己的代码里没有手写计时。

> **AReaL 简注**：`AReaL`（`ba237a1b` · [perf_tracer.py · L871–920, L1069–1118](https://github.com/areal-project/AReaL/blob/ba237a1b21703417541c2f107adb923d8ca1f504/areal/utils/perf_tracer.py#L871-L920)）同样走进程内 `ContextVar`（`_current_session_id`），但不抓文本、不发远端平台，只按 `GENERATE / TOOLCALL / REWARD` 三阶段记时间戳，攒满 `_flush_threshold` 才批量 `os.fsync` 写本地 JSONL（遇 `OSError` 将记录塞回内存队列防丢账）。

---

**证据边界。** 本页源码切片与行号均核对自本地固定提交 Slime `18868a79b0b083a093798a94ed0f8cb4f71b9c14`、verl `e5a627cf55c94d85406556854c2c1a22db4ff5e7`（§3 的 verl 代码为本地检出 `4f35088d` 重新核对，两版差异未逐行比较） 与 AReaL `ba237a1b21703417541c2f107adb923d8ca1f504`；§2.3 中的 `#12` JSON 标本为按 `trace_utils.py` 真实字段格式构造的教学展示数据，用于对齐跨边界父子 Span 关系。
