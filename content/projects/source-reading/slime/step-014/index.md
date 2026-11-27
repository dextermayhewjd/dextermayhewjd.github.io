---
title: "014 · Trace 的工具总览与使用路线"
weight: 15
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

**先知道官方提供哪些用法、它们怎样配合，再进入对应短期记录看代码与数据变化。** 本页保留整体位置、接口分类、核心骨架、阅读入口与停止位置；每个工具的调用示例、输入输出和具体行为统一放在 02。

本步仍以一次 agent_run 的 trace_span 为主例。其他入口按使用问题选择，不要求依次调用全部工具，也不要求逐层读完所有内部实现。先看模块用途，再按下面的入口进入。

### 2. 官方工具与本步入口

- **业务位置**：[generate.py:286–296](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L286-L296)，围住已有的 Agent 运行。
- **组织追踪的入口**：[trace_span:345–425](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L345-L425)，负责阶段开始、交出对象、结束与上下文恢复。
- **范围**：官方四个业务入口、已核对的组合工具及收集出口。内部 helper 只在需要解释行为时回查；业务执行和存储系统内部继续保持黑箱。

#### 2.1 完整清单：先分使用角色，再进入短期记录

examples · 四个具体数据案例与下表卡片互相链接；scope 继续只保留总览和入口。

[官方指南](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/docs/zh/developer_guide/trace.md)明确介绍 trace_span、trace_event、trace_function、bind_trace，并展示 SGLang 属性组合。无下划线仅是命名形式，不能据此把所有函数和方法都当成推荐的业务 API。版本与调用核对证据保留。

| 使用角色 | 工具 | 一句话用途 | 具体说明放在哪里 |
| --- | --- | --- | --- |
| 官方业务入口 | trace_span | 为一段执行记录开始与结束 | [函数卡](#card-trace_span) · [四环节用法](#card-trace-span-agent-run) |
| 官方业务入口，未找到外部调用 | trace_event | 记录一个瞬间；当前仅有文档说明 | [函数卡](#card-trace_event) |
| 官方业务入口 | trace_function | 把整个函数调用记为一个阶段 | [函数卡](#card-trace_function) |
| 官方业务入口 | bind_trace | 为已有 Sample 准备追踪句柄 | [函数卡](#card-bind_trace) · [会话中的使用方式](#card-bind-trace) |
| 官方组合工具 | build_sglang_meta_trace_attrs | 整理模型元信息，交给 span.update | [函数卡及组合用法](#card-build_sglang_meta_trace_attrs) |
| 业务属性接口 | span.set / span.update | 给当前阶段补充属性 | [阶段对象卡](#card-tracespancontext) |
| 集成组合 | bind_trace_carrier | 从普通字典取得追踪句柄 | [配套说明](#card-bind_trace) · [后续请求中的使用](#card-bind-trace) |
| 集成组合 | export_trace / import_trace | 传递身份与父阶段，绑定接收侧容器 | [配套说明](#card-bind_trace) · [会话交接中的作用](#card-bind-trace) |
| 当前未见调用 | trace_next_attempt | 标记新的尝试，不负责运行重试 | [源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L428-L448) · 原能力示例；不建本轮必读卡 |
| 框架内部收尾 | build_end_attrs / finalize | 取出结束属性、保存结束事件引用 | [类卡回查](#card-tracespancontext) · [父函数收尾](#card-trace_span) |

这张表覆盖本版本 9 个无下划线函数和相关对象方法；完整清单不等于九个并列使用步骤。具体产物与“使用前 → 调用 → 使用后”保存在右侧记录。

#### 2.2 组合关系只在这里定位

```text
trace_function          → 内部用 trace_span 包住整个函数
trace_span 的 as span   → 业务可用 set / update 补属性
SGLang meta_info        → build_sglang_meta_trace_attrs → span.update
Adapter 上下文交接      → bind_trace → export_trace → import_trace
trace_span 退出         → 内部取属性、写结束、finalize、恢复上下文
```

这些行表示各自的配合关系，不是一条必须顺序执行的流水线。具体代码与数据变化从上表进入。

### 3. 核心骨架与阅读导航

#### 3.1 整体位置：给已有业务增加观察点

```text
generate → _generate：一份 Coding Agent 任务
├─ 准备会话、沙箱与工作区                  既有背景
├─ agent_run：执行 Agent CLI              本步主例
│  ├─ ① 进入 with：出现开始记录，得到 span
│  ├─ ② harness.run：得到业务返回值
│  ├─ ③ span.set：补充阶段属性
│  └─ ④ 离开 with：出现结束记录，恢复上下文
└─ 提取改动、评测、整理样本                返回业务主线
```

#### 3.2 调用方的最小骨架

保留本次关注的实参，省略 run / collect_metrics 的参数；注释编号是使用环节。完整输入、返回值及四个时刻的状态见[案例 A](#card-trace-span-agent-run)。

```python
with trace_span(base_sample, "agent_run", record_error=False) as span:  # ①：286
    agent_exit_code = await harness.run(...)                         # ②：287–294
    span.set("exit_code", agent_exit_code)                           # ③：295

agent_metrics = await harness.collect_metrics(...)                  # ④退出后：296
```

退出由 with 自动驱动。record_error=False 只影响自动附加的异常信息，不能理解成吞掉异常或省略结束记录；具体对照留在短期记录。

#### 3.3 从哪里读、读完返回哪里

先从 trace_span 卡的用途与最终事件进入，再沿案例 A 的①–④看同一组数据怎样变化。表中是使用顺序；旧内部编号另外折叠保留。

| 阅读环节与入口 | 本环只解决什么 | 读完返回 |
| --- | --- | --- |
| ① [进入 agent_run](#card-trace-enter) | 看 [trace_span](#card-trace_span) 怎样为输入样本记下开始事件并交出 span。 | 回到同一案例，执行 Agent。 |
| ② [等待 Agent 退出](#card-trace-run) | 区分 CLI 交回的退出码与此时已有的事件。 | 回到 with 块，读取退出码。 |
| ③ [给阶段补退出码](#card-trace-attrs) | 看业务调用 [span.set](#card-trace-span-attrs) 后，退出码暂时存在哪里。 | 回到 with 块末尾。 |
| ④ [结束阶段并恢复上下文](#card-trace-exit) | 看结束事件的属性与开始事件怎样配对。 | 回到 generate.py 第 296 行收集运行统计。 |

需要瞬时事件、函数级阶段或模型元信息时，再从 2.1 选择对应卡片。各卡单列“使用方法”：先给 trace_utils.py 外的真实业务调用、目的及结果，再按需补教学数据；未找到实际调用时如实标注。

#### 3.4 Trace 收集在哪里：只保留整体交接

```text
trace_utils → 目标 carrier["events"]（Sample 对应 sample.trace）
  ├─ rollout debug dump → save_debug_rollout_data → .pt
  └─ Coding Agent generate 的 finally → SWE_TRACE_DIR → JSONL

.pt / JSONL → trace_timeline_viewer → 时间线文件
```

两条保存路径各有启用条件和保存时机。独立 carrier 不会自动汇入文件；export/import 也不搬运 events。配置、记录结构与查看命令统一见辅助参考：Trace 的保存与查看。

#### 3.5 回查与停止位置

对所选工具能说明“何时用、怎么调用、返回或改变什么、记录在哪里、下一步谁接住”就回到业务主线。只有具体变化解释不通时，再下钻相关机制。不会因为清单完整就把所有 helper 变成本轮必读项。

{{< step-reading-panes tables="1" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-trace_span"><code>trace_span</code></summary>

[`slime/observability/trace_utils.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L345-L425)

**使用场合**　_generate 正在执行 Agent CLI，用 trace_span 给 harness.run 这一阶段留下结构化记录。

**具体内容**　使用 base_sample 关联的 trace 数据，进入时追加开始事件，交出一个 TraceSpanContext 供块内补充属性，正常退出时追加结束事件并恢复先前上下文。业务结果仍由 harness.run 给出。

**使用方法：Slime 中的真实调用**

**具体数据案例**：退出码 0 怎样进入 agent_run 的结束事件，含 input.json、expected.json 与隔离核对结果。

**这里在做什么**：Coding Agent 已准备好沙箱和工作区，接下来运行 Agent CLI。这里给这次运行留下开始时间、结束时间和退出码，让后续查看记录的人能够定位 Agent 执行阶段的耗时与结果。

**真实调用位置**：[_generate，generate.py:286–296](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L286-L296)。以下是该处连续源码，保留真实实参：

```python
with trace_span(base_sample, "agent_run", record_error=False) as span:
    agent_exit_code = await harness.run(
        sb,
        workdir=md["workdir"],
        session_id=session_id,
        adapter_url=adapter_url,
        time_budget_sec=CONFIG.agent_time_budget_sec,
        prompt=swe.SWE_PROMPT,
    )
    span.set("exit_code", agent_exit_code)
agent_metrics = await harness.collect_metrics(sb, workdir=md["workdir"])
```

**输入从哪里来**：base_sample 是本次 rollout 的任务样本；sb 是刚启动的沙箱；harness 是所选 Agent 的执行器；session_id 和 adapter_url 把 CLI 接回本次会话。trace_span 使用的是这份 base_sample。

**调用后得到什么**：

| 层次 | 使用前 | 正常完成后的结果 |
| --- | --- | --- |
| 业务结果 | 这次 Agent 尚未运行完 | harness.run 返回 agent_exit_code；随后继续 collect_metrics |
| Trace 记录 | 没有本次 agent_run 的开始/结束配对 | base_sample.trace["events"] 新增本次 span_start/span_end，二者 span_id 相同 |
| 结束属性 | 本阶段还没有退出码 | span_end 的 attrs["exit_code"] 等于刚才的 agent_exit_code |

**结果用在哪里**：外层 generate 在 SWE_TRACE_DIR 启用时把 base_sample.trace 写入 JSONL，后续查看器据此展示 agent_run 时间区间与属性。保存过程见Trace 的保存与查看。这里得到的 span 是阶段操作对象，不是业务样本的替代返回值。

record_error=False 是此调用的真实参数；发生 Python 异常时，结束记录不自动附加异常类型和消息，原异常仍会继续传播。

本节以固定源码 18868a79 的外部业务调用为依据；结果是正常路径的静态推导，未取得本轮真实 Agent/模型运行日志。调用证据 · 本轮补充。

**本场景的输入与输出**

[官方指南](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/docs/zh/developer_guide/trace.md)将它用于一段代码的持续时间记录；需要覆盖整个函数时，可选trace_function。业务取得 as span 后使用 set/update，退出由 with 自动驱动，无需手动调用 finalize。

本轮选择一个正常执行的 agent_run 阶段；harness.run 的内部继续使用已有业务理解。下面的退出码、时间戳和编号是**教学构造**，没有运行真实 CLI。

**先看最终多出的记录**

输入是 base_sample 和阶段名 agent_run。主要副作用是向 base_sample.trace["events"] 追加事件。以下只节选本阶段新增的两条，其他字段和已有记录省略：

```python
[
    {"type": "span_start", "name": "agent_run", "span_id": "A", "ts": 10.0},
    {"type": "span_end", "name": "agent_run", "span_id": "A", "ts": 12.0,
     "attrs": {"exit_code": 0}},
]
```

A 是同一次阶段执行的编号；开始、结束用它配对，时间戳可用于计算该阶段经过的时间。业务结果仍是 harness.run 交回的 agent_exit_code。

**本次输入与阅读方式**

```python
with trace_span(base_sample, "agent_run", record_error=False) as span:
    ...
```

| 位置 | 当前含义 |
| --- | --- |
| base_sample | 本次任务的 Sample；本场景的追踪数据在它关联的 trace 字典中 |
| "agent_run" | 当前阶段名，用于辨认记录的是哪段业务 |
| attrs | 当前没有传，默认 None |
| record_error=False | 出错时不自动附加异常类型与消息；它不改变正常开始/结束记录的用途 |
| as span | 接住 trace_span 在 yield 处交出的 TraceSpanContext，用于给当前阶段设置属性 |

**打开两个位置对照：generate.py:286–296 与 trace_utils.py:345–425。** 先沿下面四段走一次；进入辅助函数只看本段需要的交接，看清后返回。这里是固定源码的正常路径推演，未实际执行 Agent。

```text
generate.py:286    调用 trace_span(...) 得到管理器，再进入 with
                                      ↓
trace_utils.py     ① 关联记录位置 → ② 写开始，运行到 yield（398）
                                                    ↓
generate.py       ③ as span 接住对象 → harness.run → span.set（295）
                                      ↓ 离开 with
trace_utils.py     ④ 从 yield 恢复 → 写结束（414）→ 恢复上下文
                                      ↓
generate.py:296    继续收集业务运行统计
```

**① 进入 with：启动函数体，找到记录位置**

入口是 generate.py:286 的 with。**调用 trace_span(...) 先得到上下文管理器；进入 with 才推动函数体运行到 yield。** 具体由管理器的 __enter__ 启动这个生成器，正常退出时由 __exit__ 继续推进。本轮只需要这条驱动关系，contextlib 内部的完整实现留在文末依据中。

以下节选 trace_utils.py:353–366，省略类型标注、检查和用于嵌套关系的变量：

```python
handles = _coerce_handles(target)
timestamp = time.time()
span_records = []
```

- **已有数据**：target 是传进来的 base_sample，name 是 "agent_run"。
- **这段改变什么**：取得指向追踪数据的 handles，记下开始时间，准备空的 span_records。当前单个 Sample 对应一个 handle。
- **本层拿到什么**：_coerce_handles 返回句柄列表，供下一段逐个写记录。它怎样取得句柄，沿下面的入口进入子卡。
- **接下来**：仍在 trace_span 内，走到 369 行的循环。此时尚未执行 with 块里的 harness.run。

**回查入口：取得 handles 的下一层**

本层先保留这次交接：**传入 base_sample → 得到 [handle] → 回到 trace_span:362。** 输入整理的内部调用放在下一层卡片。

| 需要继续理解什么 | 进入哪里 | 读完返回哪里 |
| --- | --- | --- |
| Sample 怎样被整理成句柄列表 | _coerce_handles | 本卡 353 的赋值处；接着执行 362 的时间准备 |

完整层级图放在 scope。沿子卡逐层进入，子调用返回后先回到其直接调用者。

**② 写开始、保存配对，并登记当前阶段**

本段保存开始阶段的关键代码和局部状态。先看案例 A 的四个时刻；需要解释某项变化时，再回到下面相应位置。

已从 _coerce_handles 接回 handles。当前 Sample 路径可看作 handles = [handle_A]。下面 timestamp、S1 和简化事件均用于说明状态；S1 是教学编号，不是真实运行结果。

以下保留 trace_utils.py:362–384 的准备变量与两套上下文登记；只省略父编号查找和异常包装。四行准备代码属于本段骨架，需与后面的使用放在一起看：

```python
timestamp = time.time()
stack_before = _TRACE_STACK.get()
handle_stack_before = _TRACE_HANDLE_STACK.get()
span_records: list[tuple[TraceHandle, str]] = []
new_entries: list[tuple[str, str]] = []

for handle in handles:
    span_id = _new_span_id()
    _append_event(
        handle, kind="span_start", name=name,
        timestamp=timestamp, span_id=span_id, attrs=attrs,
    )
    span_records.append((handle, span_id))
    new_entries.append((handle.trace_id, span_id))

token = _TRACE_STACK.set(stack_before + tuple(new_entries))
handle_token = _TRACE_HANDLE_STACK.set(handle_stack_before + (tuple(handles),))
```

**进入前的四行：读取旧上下文，准备本次记录**

这里先区分对象的归属：**_TRACE_STACK、_TRACE_HANDLE_STACK 是 trace_utils.py 在模块级创建的两个 ContextVar 对象；两个 before 和两个列表是这一次 trace_span 调用里的局部变量。** _coerce_handles 负责返回目标句柄，不负责创建或维护这两套栈。

两个 ContextVar 通过 get 交出当前执行上下文的值。它们的对象定义与数据形状分别放在两份独立说明中；本卡继续解释本次怎样读取、追加和恢复。

| 变量 | 此时保存什么 | 后面怎样使用 |
| --- | --- | --- |
| stack_before | 从 _TRACE_STACK 读出的旧值；元素为 (trace_id, span_id) | 查找已有父阶段；与 new_entries 拼出新的编号栈 |
| handle_stack_before | 从 _TRACE_HANDLE_STACK 读出的旧值；每层为一组句柄 | 加上本次 handles，组成新的句柄上下文 |
| span_records | 本次新建的空列表 | 循环中存 (handle, span_id)，结束时据此写 span_end |
| new_entries | 本次新建的空列表 | 循环中存 (trace_id, span_id)，进入当前编号栈 |

阅读这部分时，先看编号栈的结构与用途，再看句柄栈为什么按组保存，然后回到上表。前两行 get() 读取已有上下文，不会新增事件，也不会弹出旧状态；后两行 [] 创建的是本次调用自己的列表。

**读取旧值与恢复旧值要区分**：stack_before、handle_stack_before 用于构造进入后的新状态；set(...) 返回的 token、handle_token 才是 finally 中 reset(...) 使用的恢复凭证。源码不是把 before 变量直接传给 reset。

ContextVar 保存当前执行上下文的绑定；trace_span 显式调用 set/reset，with 驱动这段进入与退出。`旧元组 + 本次条目` 形成新值，旧元组仍保留。关于 class/with 作用域、元组复制与效率的本次澄清，集中放在编号栈说明，本卡保留这次调用的交接。

```text
读取旧上下文（两个 before）
    → 准备本次数据（两个空列表）
    → set 登记本次上下文，拿到两个 token
    → 执行 with 内业务
    → finally 用两个 token 恢复旧上下文
```

**阅读编号 3 · 本阶段与父阶段编号**

当前位于 for handle in handles 内，每次处理一个句柄。源码 370–371 行：

```python
span_id = _new_span_id()  # 给本次阶段生成新编号
parent_span_id = handle.parent_span_id or _get_current_parent_span_id(
    handle.trace_id, stack=stack_before
)
```

| 名字 | 在这里表示什么 |
| --- | --- |
| handle.trace_id | 这条追踪本身的编号，例如 T1，来自已有句柄 |
| span_id | 本次新阶段的编号，例如 S1，由 _new_span_id 生成 |
| parent_span_id | 本次阶段所属的上层阶段编号，例如 S0 |

第一行的 _new_span_id 在 136–137 行返回 uuid.uuid4().hex；本轮只需知道它产生一个新的字符串编号，不展开 UUID 的算法。

第二行优先使用 handle.parent_span_id 中已有的非空父编号；没有时，用 _get_current_parent_span_id 从 stack_before 尾部往前查找同一 trace_id 的阶段，找到就返回其编号，没找到返回 None。这里读取的是进入当前阶段之前的栈，所以查找结果是之前已有的阶段。

假设当前句柄的 trace_id 是 T1，parent_span_id 为 None，stack_before 是 (("T1", "S0"),)，新生成编号用 S1 表示：

```text
追踪 T1
└─ 已有外层阶段 S0
   └─ 本次阶段 S1

span_id = S1
parent_span_id = S0
```

这些是说明关系的教学编号。读完本项，带着两个编号进入阅读编号 4：_append_event，将它们写入开始事件。

后续步骤仍按 scope 固定编号衔接：第 4 项写事件；第 5 项保存下面的配对和上下文条目；第 6 项登记两套上下文。

| 时刻 | 数据变化 |
| --- | --- |
| 循环前 | handles = [handle_A]；span_records = [] |
| 写开始事件后 | handle_A.carrier["events"] 多一条 span_start，使用 span_id="S1" |
| 保存配对后 | span_records = [(handle_A, "S1")]；handles 仍是 [handle_A] |
| 准备上下文条目后 | 若 handle_A.trace_id 为 "T1"，new_entries = [("T1", "S1")] |

这四份数据都围绕同一个阶段，但消费者不同：

```text
handles         [handle_A]          给当前循环：本次操作哪些目标
trace["events"]  [..., span_start]   给后续追踪读取：真正留下的事件
span_records    [(handle_A, "S1")]  给结束记录：到哪里写、沿用哪个编号
new_entries     [("T1", "S1")]     给上下文栈：本条追踪当前处在哪个阶段
```

span_records 是本次 trace_span 使用的配对列表，不是事件列表，也没有把 handles 整体搬进去。若 handles 有多个句柄，就逐个写开始事件，并分别保存各自的 (handle, span_id)。

**为什么要留这份配对**：退出时 _record_span_end:507 会执行 for handle, span_id in span_records，拿回同一个写入目标和编号，再写 span_end，和开始事件配成一对。当前还没有执行这一步。

**new_entries 为什么只存编号**：它用于识别上下文关系。循环后 _TRACE_STACK.set(...) 登记当前的 (trace_id, span_id)；内部阶段需要自动确定父阶段时，_get_current_parent_span_id:630–639 从栈中查找同一 trace_id 的最近阶段。退出时 reset(token) 恢复之前的栈。当前先接清“追加编号 → 登记到栈 → 内部阶段可查父编号”这条关系，ContextVar 的完整机制留待需要时展开。

把本次句柄记作 h、原外层句柄记作 h_outer：上面的 set 将两套上下文分别从旧值切到包含本阶段的新值。

| 当前上下文 | 进入前 | 登记 S1 后 |
| --- | --- | --- |
| _TRACE_STACK | (("T1", "S0"),) | (("T1", "S0"), ("T1", "S1")) |
| _TRACE_HANDLE_STACK | ((h_outer,),) | ((h_outer,), (h,)) |

两个 set 返回 token 和 handle_token，退出时用它们恢复旧绑定。上下文恢复不会删除已追加到 h.carrier["events"] 的记录；span_records=[(h, "S1")] 仍是本次结束时使用的配对。

**这部分记录放在哪里**

当前进入 _append_event 时，带入的 handle、name、timestamp、span_id 都由本段准备。读完先返回 381 保存配对，再到 382 保存上下文条目。保持这条返回路线，不把几个局部列表各自拆成新模块。

**旧内部编号 7：构造操作对象并 yield（属于使用环节①）**

完成上下文登记后，原码构造供业务使用的对象：

```python
span_context = TraceSpanContext(
    target=handles[0] if len(handles) == 1 else handles,
    handles=handles,
    span_records=span_records,
    start_ts=timestamp,
)

# 原码在 try 内执行：
yield span_context
```

span_context 是本次阶段的操作对象：关联已有句柄、配对信息与开始时间，并准备空的 end_attrs。它没有重新创建句柄或复制事件。yield 将同一个对象交给 as span，函数体暂停，返回 generate.py:287 执行业务。

构造时，`target` 指向单个目标或目标列表，`handles` 始终保存句柄列表，`span_records` 记录句柄与阶段编号的配对，`start_ts` 保存刚才取得的开始时间。四个字段见 [TraceSpanContext 类卡](#card-tracespancontext)。

**③ 在调用处执行业务：给同一个对象补属性**

当前回到 generate.py:287–295，仅省略 harness.run 的参数：

```python
agent_exit_code = await harness.run(...)
span.set("exit_code", agent_exit_code)
```

- **已有数据**：span 就是刚才交出的 span_context，两处名称指向同一个对象。
- **这段改变什么**：harness.run 给出业务退出码；span.set 将它暂存在该对象的 end_attrs 中。本例假设得到 {"exit_code": 0}。
- **此时的记录**：本阶段已经有 span_start，尚无 span_end；trace_span 仍停在 yield。set:79 的核心写入是 self.end_attrs[key] = value。
- **接下来**：with 块执行结束，Python 调用上下文管理器的退出方法，推动 trace_span 从 yield 处恢复。

本轮 set 的实现与 end_attrs 的变化见 TraceSpanContext 类卡。当前 end_events 为空，同步方法直接返回；已有结束事件时的同步分支在类卡保留边界说明。

**④ 正常退出 with：恢复函数体，写结束并收尾**

本轮优先对照同一阶段的事件增长。原码中的嵌套表达式按实际求值顺序可展开为下面三步（教学展开，源码未修改）：

```python
end_attrs = span_context.build_end_attrs()
end_events = _record_span_end(span_records, name=name, attrs=end_attrs)
span_context.finalize(end_events)
```

build_end_attrs 只是复制已有属性；_record_span_end 才向 carrier 的事件列表追加结束事件；finalize 保存这些结束事件的引用并标记关闭。异常不是通过检查 TraceSpanContext 发现的，而是从 with 内传出后被此函数捕获；当前调用的 record_error=False 不自动追加异常类型和消息，原异常仍继续抛出。

下面保留 trace_utils.py:397–425 的控制结构，只展开本轮正常退出；省略各记录操作周围的日志与内部异常保护。这里再次出现 yield，是为了看清恢复后接到哪个分支，并非运行了第二次 yield。

```python
try:
    yield span_context
except BaseException:
    ...  # 原码处理异常结束并重新抛出；本轮不展开
    raise
else:
    span_context.finalize(
        _record_span_end(
            span_records,
            name=name,
            attrs=span_context.build_end_attrs(),
        )
    )
finally:
    _TRACE_STACK.reset(token)
    _TRACE_HANDLE_STACK.reset(handle_token)
```

- **已有数据**：span_records 保存记录位置和编号；span_context.end_attrs 已由调用处补入退出码。
- **为什么进入 else**：本轮 with 块正常结束，恢复后的 try 没有抛出异常，接着执行 else。不是在运行到 yield 的当时就写结束。
- **这段改变什么**：build_end_attrs 取出结束属性；_record_span_end 复用 (handle, span_id)，追加 span_end；finalize 保存这些结束事件并标记当前 span 已关闭。最后用进入时保存的 token 恢复之前的追踪上下文。
- **接下来**：管理器退出完成，回到 generate.py:296 的 collect_metrics。

**异常对照：错误信息由谁加入**

trace_span:399–411 捕获的是 with 内传出的异常。先用 build_end_attrs 取得属性浅拷贝，再按 record_error 决定是否向这份局部副本添加 error_type/error_message；不是从 TraceSpanContext 中检查出错误。

| record_error | 结束事件 | 控制流 |
| --- | --- | --- |
| False，当前 agent_run | 仍尝试写 span_end；不自动附加异常类型和消息 | 原异常继续抛出，finally 恢复上下文 |
| True，对照路径 | 尝试给 span_end 的 attrs 加入 error_type/error_message | 同样重新抛出并恢复上下文 |

这些自动异常字段不因修改局部副本而写回 span.end_attrs。若 harness.run 抛出，后面的 span.set("exit_code", ...) 不会执行，不能预设结束事件仍有 exit_code=0。业务退出码、Python 异常和是否记录异常字段分别判断。本轮归并来源

**对应旧内部编号 10，属于使用环节④**：阶段记录完成后，finally 中的两个 reset 分别使用 token、handle_token 恢复进入前的上下文；管理器退出后，调用方才继续第 296 行。此时本阶段的开始、结束事件都已写入。

想核对结束配对，只看 [_record_span_end:499–518](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L499-L518) 的 for handle, span_id in span_records，以及 kind="span_end"；看清后回到 414，继续看 finally。

</details>

<details>
<summary id="card-trace-span-agent-run"><code>trace-span-agent-run</code></summary>

**这段业务在做什么**

Coding Agent 已有沙箱和会话，接下来运行 CLI。Trace 记录这次运行的起止时间，再把进程退出码附在结束记录上；业务随后继续收集运行统计。

真实位置：[examples/coding_agent_rl/generate.py:286–296](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L286-L296)。下面保留真实名称与交接；省略的业务参数/代码不参与本例观察。

```python
with trace_span(base_sample, "agent_run", record_error=False) as span:
    agent_exit_code = await harness.run(...)
    span.set("exit_code", agent_exit_code)
agent_metrics = await harness.collect_metrics(...)
```

**放入这一组具体数据**

以下节选 input.json，trace 在这里仅展示编号；已有事件完整保留在数据文件中。

```json
{
  "base_sample": {
    "index": 7,
    "group_index": 2,
    "prompt": "修复仓库中失败的单元测试。",
    "trace": {
      "trace_id": "T1"
    }
  },
  "active_context": {
    "trace_id": "T1",
    "span_id": "S0"
  },
  "fixed_observation": {
    "span_id": "S1",
    "start_ts": 10.0,
    "end_ts": 12.0
  },
  "assumed_agent_exit_code": 0
}
```

完整 input.json 还包含进入前的 trace 和观察环境。sample/base_sample 是业务样本的字段节选；active_context、fixed_observation 与 assumed_* 是例子控制信息，不是 Sample 的新字段，也不是业务函数的新增参数。

**同一组数据怎样变化**

下面沿用 input.json 的 T1/S0/S1、固定时间和退出码 0。只观察本例的 agent_run；业务替身没有另外写入子阶段事件。

<strong id="card-trace-enter" tabindex="-1">① 进入</strong>：执行 `with trace_span(base_sample, "agent_run", record_error=False) as span:`。

| 观察对象或字段 | 进入前 | 进入后 |
| --- | --- | --- |
| sample.trace["events"] | 1 条 S0 开始事件 | 保留原事件，新增 S1 的 span_start，父编号为 S0 |
| 当前阶段 | S0 | S1 |
| 业务取得的 span | 尚未取得 | end_attrs={}、closed=False |

<strong id="card-trace-run" tabindex="-1">② 业务</strong>：执行 `agent_exit_code = await harness.run(...)`。

| 观察对象或字段 | 调用前 | 调用后 |
| --- | --- | --- |
| agent_exit_code | 尚未赋值 | 0，由本例的业务替身返回 |
| span.end_attrs | {} | {}；退出码尚未写入 |
| S1 的结束事件 | 尚未出现 | 尚未出现 |

<strong id="card-trace-attrs" tabindex="-1">③ 属性</strong>：执行 `span.set("exit_code", agent_exit_code)`。

| 观察对象或字段 | 调用前 | 调用后 |
| --- | --- | --- |
| span.end_attrs | {} | {"exit_code": 0} |
| sample.trace["events"] | S0、S1 的开始事件 | 仍是这两条；本次 set 没有追加事件 |

<strong id="card-trace-exit" tabindex="-1">④ 退出</strong>：离开 with，再继续 `agent_metrics = await harness.collect_metrics(...)`。

| 观察对象或字段 | 离开 with 前 | 离开 with 后 |
| --- | --- | --- |
| S1 的结束事件 | 尚未出现 | 新增 span_end，attrs={"exit_code": 0} |
| span.closed | False | True |
| 当前阶段 | S1 | 恢复为 S0 |

异常路径的区别见 trace_span 卡。

**最终新增的两条记录**

下面是 expected.json 的结果摘录与观察摘要；新增事件仍保存在原 sample.trace["events"] 中。

```json
{
  "new_events": [
    {
      "type": "span_start",
      "name": "agent_run",
      "ts": 10.0,
      "trace_id": "T1",
      "sample_id": 7,
      "group_id": 2,
      "attempt": 0,
      "span_id": "S1",
      "parent_span_id": "S0"
    },
    {
      "type": "span_end",
      "name": "agent_run",
      "ts": 12.0,
      "trace_id": "T1",
      "sample_id": 7,
      "group_id": 2,
      "attempt": 0,
      "span_id": "S1",
      "attrs": {
        "exit_code": 0
      }
    }
  ],
  "span_end_attrs": {
    "exit_code": 0
  }
}
```

本次 S1 持续 2 秒，结束事件的 exit_code 为 0。原 S0 开始记录保留，退出时活动上下文恢复到 S0；本例停在 agent_run 退出后，外层 coding_rollout 尚未结束。业务结果仍是退出码 0，Trace 本身不会生成修复代码。

完整 expected.json 保存结束快照；展示对象属性时使用 JSON 表示，Python 对象是否共享同一字典另用 identity 断言表达。JSON 里的相同内容不表示运行时复制了容器。

**验证边界与回到主线**

核对时执行原 trace_span/set 和原业务 with 语句，harness.run 由预设返回 0 的替身提供；没有启动 CLI、沙箱或 collect_metrics。外层已开始、内层正常完成是本例的固定路径。

验证方式与结果统一见核对记录。保存位置继续见Trace 收集过程；这份案例的 expected.json 是教学快照，不是 Slime 自动保存的 rollout 文件。

</details>

<details>
<summary id="card-trace_event"><code>trace_event</code></summary>

[`slime/observability/trace_utils.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L326-L341)

**使用场合**　需要留下某个瞬间，例如工具已经开始执行；不需要测量这一调用区间的持续时间。

**具体内容**　把目标规范成句柄，将一个带名字、时间和可选属性的 event 追加到每个目标的 carrier。

**使用方法：Slime 中的真实调用**

**检索结果：当前没有可展示的真实外部业务调用。** 在固定版本中，排除 trace_utils.py 后，对仓库 Python 与 Markdown 搜索 trace_event，找到的是中英文官方指南的接口说明，没有外部 Python 调用点；因此也没有可据此展示的业务运行结果。

本节记录固定源码 18868a79 的外部调用检索结果；没有找到实际调用，所以不填写真实业务结果。调用证据 · 本轮补充。

**本场景的输入与输出**

暂无真实业务场景的输入输出；只有接口说明和教学构造，不能标为本次真实使用结果。

</details>

<details>
<summary id="card-trace_function"><code>trace_function</code></summary>

[`slime/observability/trace_utils.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L451-L496)

**使用场合**　整个函数调用都应对应一个阶段；本仓库 generate_and_rm 按 sample 打点，generate_and_rm_group 按 group 打点。

**具体内容**　装饰器产生包装函数，在每次调用时解析目标，再用 trace_span 包住原同步或异步函数；保留业务返回值。

**使用方法：Slime 中的真实调用**

**具体数据案例**：已完成样本及 reward=1.0 的真实返回分支，含 input.json、expected.json 与隔离核对结果。

**这里在做什么**：组级 rollout 把每个样本交给 generate_and_rm，等待生成和可能的评分。装饰器为这个完整函数调用记录一个阶段，方便将整体耗时与其内部等待、生成、评分阶段联系起来。

**真实声明**：[sglang_rollout.py:288–294](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L288-L294)。仅省略注解和函数体：

```python
@trace_function("generate_and_rm", target="sample")
async def generate_and_rm(args, sample, sampling_params, evaluation=False):
    ...
```

**谁实际调用它**：同文件 generate_and_rm_group 的 [425–430 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L425-L430)。下列保留提交、等待与回填，省略循环外壳及参数准备：

```python
tasks[idx] = asyncio.create_task(generate_and_rm(args, sample, current_sampling_params, evaluation=evaluation))
results = await asyncio.gather(*tasks.values())
group = list(group)
for idx, result in zip(tasks, results, strict=True):
    group[idx] = result
```

**输入与结果**：target="sample" 指被调函数的参数名。开始执行包装函数时，用该参数确定记录目标；正常完成后，目标的事件列表有一对名为 generate_and_rm、span_id 相同的开始/结束记录。与此同时，业务返回的 Sample 或 list[Sample] 仍经 gather 进入 results，再写回 group[idx]。

**重要边界**：装饰器记录的是传入的目标，不会因为业务返回了新 Sample 就自动改换记录目标。当前调用未提供 attrs_getter，因此业务 reward 不会自动变成事件属性。此处使用 record_error 的默认 True，与 agent_run 主例的 False 不同。

如果需要观察函数内部某段，源码已经在 admission wait、pause wait 和 reward 等局部使用 trace_span；函数级和局部阶段可以同时存在。

本节以固定源码 18868a79 的外部业务调用为依据；结果是正常路径的静态推导，未取得本轮真实 Agent/模型运行日志。调用证据 · 本轮补充。

**本场景的输入与输出**

上面的真实调用有两份不同产物：业务的 Sample 或列表交还 generate_and_rm_group；Trace 的开始/结束事件保留在输入目标的 carrier。本轮没有取得真实样本内容、时间戳或 reward 数值，不使用一个构造分数代替该调用的结果。

</details>

<details>
<summary id="card-bind_trace"><code>bind_trace</code></summary>

[`slime/observability/trace_utils.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L238-L254)

**使用场合**　官方指南用于在传递 Sample 给 helper 或任务前准备追踪句柄；本步内部调用则是 _coerce_handles 识别出 Sample 后取得这个句柄。

**具体内容**　委托 _ensure_trace_carrier 准备追踪字典，将返回值赋给 sample.trace；再创建 carrier 指向该字典的 TraceHandle。

**使用方法：Slime 中的真实调用**

**官网的基础定位**：在 sample 交给其他 helper 或任务之前准备好追踪容器。官方 Trace 指南将 bind_trace 单独列为入口，没有要求与 export_trace/import_trace 固定搭配。

```python
# 基础绑定：可独立使用，返回可用的 TraceHandle
handle = bind_trace(sample)
```

这行的实际输入与输出左右对照放在案例 README 中：输入是 Sample，返回是完整六字段的 TraceHandle，两者共享同一个追踪字典。本次单独调用的结果已保存，未混入后续 export/import 或 span 的效果。

按实现，这一步已经完成 sample.trace 的准备并返回 TraceHandle。仓库测试还直接使用 `Session(sampling_defaults={"max_new_tokens": budget}, trace=bind_trace(sample))`，没有经过 export/import；见 [test_sampler_replay.py:353–359](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_sampler_replay.py#L353-L359)。这是测试调用证据，与下面的业务组合场景区分。

**当前业务案例：Coding Agent 会话的组合使用**

**先看真实的使用方式**：让 Adapter 会话接上样本的 Trace。同一份记录的前后结构图和连续代码，说明 bind_trace 怎样参与“共享记录、带上父阶段、交给会话”；具体函数作用与代码放在一起，完整 JSON 按需查看。

**这里在做什么**：为即将建立的 Adapter 会话接上当前任务的 Trace。这样 Agent CLI 后续发来的模型请求，可以在 Adapter 侧继续向本次任务的记录里写事件。

**真实调用位置**：[_generate，generate.py:270–279](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L270-L279)。以下保留 session 与 trace 的真实实参，省略其他会话配置，并加说明注释：

```python
# Coding Agent 的组合场景：export/import 额外携带当前父阶段
# 它们不是每次调用 bind_trace 都必须接上的步骤
adapter.open_session(
    session_id,
    trace=import_trace(export_trace(bind_trace(base_sample)), base_sample.trace),
)
```

**调用前**：沿外层 generate 的正常入口，229 行已经进入 coding_rollout，因此 base_sample 通常已经有 trace 和外层开始事件。这里的 bind_trace 会复用该容器，不应把真实场景说成“一定从空 events 开始”。

**调用后的交接**：

```text
bind_trace(base_sample)
    → 返回 h，h.carrier 与 base_sample.trace 是同一字典
export_trace(h)
    → 返回身份与当前父阶段的 payload，不含 events
import_trace(payload, base_sample.trace)
    → 返回给 Adapter 使用的句柄，仍指向同一容器
adapter.open_session(...)
    → 会话保存该句柄：adapter.store[session_id].trace
```

**本函数直接产生的结果**是 h，既有事件保留，没有新增事件；**整段组合的结果**是 Adapter 会话关联到当前任务的 Trace。会话字段的真实写入见 [BaseAdapter.open_session:275–292](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L275-L292)，后续使用见 [_run_turn:412–423](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L412-L423)。具体数据见案例 C；下方保留三个配套工具的交接边界。 后续 span 已另做实际执行：绑定本身新增 0 条，agent_model_turn 和 agent_tokenize 共新增 4 条。

本节以固定源码 18868a79 的外部业务调用为依据；结果是正常路径的静态推导，未取得本轮真实 Agent/模型运行日志。调用证据 · 本轮补充。

**配套组合：身份怎样传递，事件仍放在哪里**

这些接口放在同一真实会话调用里理解，不另增必读函数卡。下面先后解释导出、导入，再看 Adapter 后续怎样取到写入目标。

**export_trace(h)** 返回 version、trace_id、sample_id、group_id、attempt、parent_span_id 六项元数据；不包含 events，也不新增事件。它说明“属于哪条追踪、接在哪个阶段下”。[源码 289–308](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L289-L308)。

**import_trace(payload, base_sample.trace)** 返回接收侧句柄。本次显式传入原字典，所以仍共享事件容器；调用本身不复制历史事件。若换成新的接收字典，行为如下（接口边界示意，不是另一处业务调用）：

```python
received_trace = {}
received_handle = import_trace(payload, received_trace)
```

received_trace 获得追踪身份与空 events，received_handle 带有传入的父阶段编号。此后对这个句柄写的事件只进入 received_trace，不会自动汇回原样本；省略接收字典时也会新建容器。[源码 311–323](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L311-L323)。

**bind_trace_carrier(s.trace.carrier)** 从会话已有的普通字典取得句柄。Adapter 的真实后续使用如下，裁剪自 [_run_turn:412–423](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L412-L423)，省略 tokenize 的具体实参：

```python
with trace_span(s.trace, "agent_model_turn", record_error=False) if s.trace else nullcontext():
    target = bind_trace_carrier(s.trace.carrier) if s.trace else None
    with trace_span(target, "agent_tokenize", record_error=False) if target else nullcontext():
        translated, tools_schema = self._translate(body)
        prompt_ids = _session_prompt_ids(...)
    turn = await call_sglang_generate(prompt_ids, s, body, adapter=self, session_id=sid)
```

target.carrier 仍是该会话的原容器，随后阶段事件写入它。独立使用时，这个函数也可准备空字典；但不会自动把字典挂到某个 Sample，也不写文件。[绑定源码 257–286](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L257-L286)。

**本场景的输入与输出**

**已有调用链：返回 _coerce_handles**

输入：sample 是 _coerce_handles 传来的 base_sample，使用其 trace、index、group_index。

输出：本函数返回一个 TraceHandle。正常路径中，handle.carrier 与 sample.trace 指向同一个字典；返回列表是上一层 _coerce_handles 的工作。

**这次要收窄的理解**：传进来的 Sample 已经存在。本函数准备或复用的是它的 sample.trace 字典，再创建一个 TraceHandle；它没有创建新的 Sample。_coerce_handles 负责类型分派与列表遍历，bind_trace 负责其中 Sample 这一条路的追踪绑定。

**本函数的两段处理**

以下是 240–251 行的正常路径，省略外围异常处理：

```python
sample.trace = _ensure_trace_carrier(
    getattr(sample, "trace", None),
    sample_id=sample.index,
    group_id=sample.group_index,
)
return TraceHandle(
    trace_id=sample.trace["trace_id"],
    carrier=sample.trace,
    sample_id=sample.trace.get("sample_id"),
    group_id=sample.trace.get("group_id"),
    attempt=int(sample.trace.get("attempt", 0)),
)
```

1. **准备已有 Sample 的 trace 字段**：getattr(sample, "trace", None) 取得原有字典或 None；先执行等号右边的 _ensure_trace_carrier，再将其返回值赋给 sample.trace。已有字典会复用并补齐字段；没有时创建字典。具体字段准备若仍不清楚，进入下一层卡片，读完回到本卡的赋值处。
2. **创建句柄**：从准备好的字典读取标识字段，将整个字典作为 carrier 交给 TraceHandle。

```text
sample.trace ────┐
                ├── 同一份追踪字典
handle.carrier ──┘        └─ events
```

**返回上一层**：_coerce_handles:621接到这个 handle，再将它装进 [handle] 返回。

</details>

<details>
<summary id="card-bind-trace"><code>bind-trace</code></summary>

**先看接好之后有什么不同**

```text
调用前                              调用后

base_sample.trace ──► D             base_sample.trace ────────────┐
                                    session-9.trace.carrier ──────┴──► D
session-9 尚未建立                  session-9.trace.parent_span_id = "C0"

D：同一份追踪字典，trace_id="T3"，events 中已有 C0 的开始事件
```

调用后，会话保存了一个 `TraceHandle`：它的 `carrier` 指向原来的字典 D，它的 `parent_span_id` 记住 `C0`。样本和会话由此能访问同一份记录。

**这次建立联系没有新增事件。** D 中仍是原来的那一条；后续执行 `trace_span` 时才会继续追加。

**使用代码：取出 Trace，交给会话**

真实调用位于 [generate.py:270–279](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L270-L279)。原码将三个函数嵌套在 `trace=` 中；这里按相同求值顺序展开，增加中间变量和说明注释，省略模板配置。**下面是这个会话场景的组合用法，不是 bind_trace 的固定调用步骤。**

```python
# 基础绑定：到这里已经得到可用的追踪句柄
bound_handle = bind_trace(base_sample)

# 本会话场景的额外交接：通过 export/import 带上当前父阶段 C0
exported_context = export_trace(bound_handle)
session_trace = import_trace(exported_context, base_sample.trace)

# 会话保存句柄，供后面的请求使用
adapter.open_session(
    session_id,
    trace=session_trace,
    sampling_defaults=sampling_params,
    max_context_tokens=state.max_context_len,
)
```

<strong id="card-trace-bind-sample" tabindex="-1">先看 <code>bind_trace(base_sample)</code>。</strong> 它返回 `bound_handle`，其中 `carrier` 指向 `base_sample.trace`。本例的字典已经存在，所以直接复用；返回的句柄本身是新对象，此时 `parent_span_id=None`。

<strong id="card-trace-export" tabindex="-1"><code>export_trace</code> 把当前身份与父阶段取出来。</strong> 它返回一个小字典，包含 `trace_id="T3"`、`parent_span_id="C0"` 等信息。这里的 C0 来自调用时的活动上下文；字典里没有 events。

<strong id="card-trace-import" tabindex="-1"><code>import_trace</code> 将这份身份信息和记录容器放回一个句柄。</strong> 第二个实参明确传入原来的 `base_sample.trace`，所以新得到的 `session_trace` 仍指向 D，同时携带 `parent_span_id="C0"`。

最后，`open_session` 把这个句柄保存到 `adapter.store["session-9"].trace`。它返回 `None`；后续要取用的是会话中的字段。

这组调用完成了两件相互配合的事：**保留对同一份记录的访问，同时把“当前父阶段 C0”明确带过去。** 后面的 HTTP 请求由 Adapter 的事件循环处理，源码选择显式传递这份上下文，供请求处理代码从会话中取得。

**后续请求怎样留下实际记录**

Adapter 收到 session-9 的请求后，从 self.store 找到会话 s。下面是 [_run_turn:412–423](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L412-L423) 的实际源码块：

```python
with trace_span(s.trace, "agent_model_turn", record_error=False) if s.trace else nullcontext():
    target = bind_trace_carrier(s.trace.carrier) if s.trace else None
    with trace_span(target, "agent_tokenize", record_error=False) if target else nullcontext():
        translated, tools_schema = self._translate(body)
        prompt_ids = _session_prompt_ids(
            translated,
            tok,
            tools=tools_schema,
            session=s,
        )

    turn = await call_sglang_generate(prompt_ids, s, body, adapter=self, session_id=sid)
```

**这一次真实执行后，events 从 1 条变成 5 条**

本次实际调用了原 trace_utils 实现和上面的完整源码块。起点沿用 input.json 中已经存在的 T3/C0；新增 span_id 和时间戳由原函数现场生成，没有替换成固定值。翻译请求、token 化和模型请求三个业务依赖使用替身，因此这是 **真实 Trace 执行 + 业务替身** 的结果。

绑定完成时，sample.trace["events"] 中只有原来的 C0 开始事件。执行这段代码后，原事件保留，又追加了以下四条。为便于配对，下面只展示关键字段，并把实际 UUID 缩写为前八位：

```text
span_start  agent_model_turn  span_id=bc1ac40e…  parent_span_id=C0
span_start  agent_tokenize    span_id=924a8eed…  parent_span_id=bc1ac40e…
span_end    agent_tokenize    span_id=924a8eed…
span_end    agent_model_turn  span_id=bc1ac40e…
```

**agent_model_turn 自己留下两条记录，内部的 agent_tokenize 又留下两条。** bind_trace_carrier 只是取得写入目标，这里的新事件由两次 trace_span 的进入和退出产生。

完整输出保存在 agent-model-turn-actual.json：after_binding 是绑定后的 trace，after_agent_model_turn 是这段代码执行后的 trace，new_events 是本次新增的四条。查看 after_agent_model_turn.events 就能看到完整的五条事件、原始 UUID 和时间戳。

这次还让请求在空的 Trace 上下文中运行：agent_model_turn 仍从 Session.trace 找到父阶段 C0；agent_tokenize 再接到当前 agent_model_turn 下面。退出后，活动上下文恢复为空，已经写入 sample.trace 的事件保留下来。

之前 expected.json 的 new_event_count=0 只针对会话绑定阶段；本次实际运行记录中的 new_event_count=4 针对后续两个 span。两份结果的停止位置不同。保存出口继续见 Trace 的保存与查看。

</details>

<details>
<summary id="card-build_sglang_meta_trace_attrs"><code>build_sglang_meta_trace_attrs</code></summary>

[`slime/observability/trace_utils.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L140-L158)

**使用场合**　SGLang 请求返回 output["meta_info"] 后，把其中适合追踪的元信息交给当前 span。

**具体内容**　选取相关字段、整理 finish_reason 和请求编号；存在 PD 时延数据时另外构造子阶段描述。它本身不写事件。

**使用方法：Slime 中的真实调用**

**具体数据案例**：具体服务器响应怎样变成开始/结束属性，含 input.json、expected.json 与隔离核对结果。

**这里在做什么**：向 SGLang 请求生成后，把服务器返回的 token 数、结束原因、请求编号等元信息附在这次生成阶段上，方便查看这次请求的规模和结果。它服务于记录，不生成模型回答。

**真实调用位置**：[slime/rollout/sglang_rollout.py::generate，219–230](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L219-L230)。只省略 post 的请求参数，保留阶段名、开始属性及后续组合：

```python
with trace_span(sample, "sglang_generate", attrs={"max_new_tokens": sampling_params["max_new_tokens"]}) as span:
    output = await post(...)
    span.update(build_sglang_meta_trace_attrs(output["meta_info"]))
```

**真实输入**：output 来自这一次 post 响应，helper 接收其中的 output["meta_info"]；不是由 trace_utils 自己构造元信息。

| 时刻 | 业务数据 | Trace 中的结果 |
| --- | --- | --- |
| 进入 with | 已有 sample、请求参数 | 新增 sglang_generate 开始事件，带 max_new_tokens |
| post 返回 | 得到 output，其中包含 meta_info 与生成文本 | 开始事件仍在，本阶段尚未结束 |
| helper 返回并交给 update | output 保留；helper 产出整理后的 attrs | 普通属性进入 span.end_attrs；若存在子阶段描述，由 update 展开 |
| 正常离开 with | 继续处理 output | 新增结束事件，其中 attrs 带本次响应提供的相关元信息 |

**后续用途**：生成文本和 token/logprob 继续交给 [sample.append_response_tokens，240–255](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L240-L255)，最后返回 sample。Trace 中的元信息供时间线详情查看。记录元信息与填充训练样本是两个不同动作。

具体 token 数、请求编号及时间戳依赖真实响应；没有响应的字段不会凭空产生。下面保留一份明确标注的教学 meta，仅用于核对字段映射。

本节以固定源码 18868a79 的外部业务调用为依据；结果是正常路径的静态推导，未取得本轮真实 Agent/模型运行日志。调用证据 · 本轮补充。

**本场景的输入与输出**

先隔离观察属性整理，再接回上面的真实组合。meta 的值为教学构造，没有执行模型请求。

```python
from slime.observability.trace_utils import build_sglang_meta_trace_attrs

meta = {
    "prompt_tokens": 12,
    "completion_tokens": 7,
    "finish_reason": {"type": "stop"},
    "id": "req-1",
    "unused": 99,
}
attrs = build_sglang_meta_trace_attrs(meta)
```

使用后返回：

```python
{
    "prompt_tokens": 12,
    "completion_tokens": 7,
    "finish_reason": "stop",
    "sglang_request_id": "req-1",
}
```

- **使用前后**：只整理输入中的相关信息，不因此给任何 sample 追加事件；不是把所有 meta 字段原样复制。
- **留下在哪里**：返回的 attrs。通常在已有 span 内调用 span.update(attrs)，让普通属性进入该阶段的结束记录。
- **有 PD 时延时**：返回值还可能包含 _trace_children 子阶段描述；span.update 会将它转换为实际的子事件，单独调用本工具仍只是返回描述。
- [源码 140–210](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L140-L210)。

**返回后谁接住**

1. 本函数返回上述 attrs，此刻 sample 的事件并未因本函数而变化。
2. span.update接住它：普通属性进入 span.end_attrs。
3. 离开 with 后，trace_span 将普通属性放进该阶段的 span_end；若带 _trace_children，update 在调用时另外展开子事件。

因此单独调用这个 helper 既不会开始阶段，也不会保存一份 Trace 文件。

</details>

<details>
<summary id="card-_coerce_handles"><code>_coerce_handles</code></summary>

[`slime/observability/trace_utils.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L616-L627)

**使用场合**　trace_span 接到 target 后，需要统一得到可操作的追踪句柄列表。

**具体内容**　先适配 target，再按类型处理；已有 TraceHandle 包成列表，Sample 委托 bind_trace，列表逐项递归并汇总，其他结果返回空列表。

**本场景的输入与输出**

**返回值的数据结构：handles 里面是什么**

下面对应当前 **Sample → bind_trace → [handle]** 的正常路径，只展示理解本次交接所需的字段：

```text
handles：列表
└─ handle：TraceHandle
   ├─ trace_id：追踪编号
   └─ carrier ──→ sample.trace：追踪字典
                    └─ events：事件列表
```

handles 是本函数交回的列表；handle 是其中一个元素。当前路径中，handle.carrier 与 sample.trace 指向同一份字典，因此后续向 handle.carrier["events"] 追加事件，就会写入这份样本的追踪记录。TraceHandle 的其他字段在本图中省略。

若输入已经是 TraceHandle，carrier 由该句柄自身携带，不要求它一定关联某个当前可见的 Sample；列表输入则可能得到多个这样的句柄。

**先区分输入本身的形态**

| 手里已有的东西 | 实参示意 | 为什么需要这条路 | 返回形式 |
| --- | --- | --- | --- |
| 一个 TraceHandle | handle_b | 前面已经准备好句柄，可直接复用 | [handle_b] |
| 一个 Sample | sample_a | 业务调用方持有样本，需要从样本取得句柄 | [handle_a] |
| 一组目标 | [sample_a, handle_b] | 调用方把多个目标一起交来，需要逐个整理 | [handle_a, handle_b] |

**三种类型不是三个必须依次执行的阶段。** 每次看当前传入什么，选择对应分支；列表分支内部会对各元素再次调用本函数。三条路最终都返回 list[TraceHandle]，因此 trace_span 后面可以统一写 for handle in handles。

**① 已有 TraceHandle：直接使用**

真实使用例：Adapter 的 Session.trace 类型是 TraceHandle；common.py:412 将它传给 trace_span。这说明调用方可能已经持有句柄，而不是只有 Sample。

本分支源码（618–619）：

```python
if isinstance(target, TraceHandle):
    return [target]
```

输入是 handle_b，输出是 [handle_b]：新建外层列表，里面仍是原来的句柄。本分支不再调用 bind_trace。

**② 手里是 Sample：先取得句柄，再装进列表【当前 agent_run】**

真实使用例：generate.py:286 把 base_sample 传给 trace_span，它随后作为 target 进入本函数。

本分支源码（620–621）：

```python
if isinstance(target, Sample):
    return [bind_trace(target)]
```

调用与返回按这个顺序发生：

```text
sample_a
   → bind_trace(sample_a)
   → 得到 handle_a
   → 构造 [handle_a]
   → 返回列表
```

这里 Sample 是业务对象，TraceHandle 是供追踪代码使用的对象。bind_trace 创建的句柄通过 carrier 关联 sample_a.trace；具体绑定过程在 bind_trace 卡。本层只需接住一个句柄，再把它放进列表。

**③ 手里是一组目标：逐项整理，再合并**

这是源码明确支持的接口形态。下面的混合列表是教学构造，不声称当前 agent_run 或已检查的调用现场实际使用它。

输入示意：

```python
[sample_a, handle_b]
```

本分支源码（622–626）：

```python
if isinstance(target, list):
    handles = []
    for item in target:
        handles.extend(_coerce_handles(item))
    return handles
```

| 当前元素 | 再次调用本函数时走哪里 | 该次调用返回 | 合并后的 handles |
| --- | --- | --- | --- |
| sample_a | Sample 分支，绑定得到 handle_a | [handle_a] | [handle_a] |
| handle_b | TraceHandle 分支，复用它 | [handle_b] | [handle_a, handle_b] |

_coerce_handles(item) 表示把同一套规则用于一个元素。extend 将返回列表里的各个元素加入 handles，所以最终得到一层句柄列表，而不是 [[handle_a], [handle_b]]。

如果输入是 [sample_a, sample_b]，就逐个通过 Sample 分支取得两个句柄。输入列表也可以为空，结果就是 []；嵌套列表会继续用同一规则处理。本轮先用上面两个元素的例子理解这一层循环。

**三条路为什么要统一返回列表**

后面的 trace_span 使用的是同一种代码形态：

```python
for handle in handles:
    _append_event(..., kind="span_start")
```

一个目标对应一个列表元素，多个目标对应多个列表元素；调用方不必再次区分最初拿来的是句柄、样本还是列表。

三个分支之前仍有 target = _adapt_trace_target(target)。当前 Sample 和 TraceHandle 都原样返回；其他适配用途见适配函数卡。如果适配后的对象不匹配三个分支，本函数末尾返回 []。

**回到实际场景**：本次 base_sample 选中②。得到 [handle] 后，返回 trace_span:353 完成 handles 的赋值，继续 362 行准备时间。本函数还没有写入这个阶段的开始事件。

</details>

<details>
<summary id="card-_adapt_trace_target"><code>_adapt_trace_target</code></summary>

[`slime/observability/trace_utils.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L739-L751)

**使用场合**　_coerce_handles 判断输入类型前，先调用它适配可能不同的输入形式。

**具体内容**　Sample 和 TraceHandle 原样返回；列表逐项适配；识别出的包装对象取 generation 或 prompt_sample；None 和未匹配的对象按源码返回。它不保证所有输出都是有效追踪目标。

**本场景的输入与输出**

输入：_coerce_handles 中的 target 是先前传入的 base_sample，类型为 Sample。进入本函数后，这个实参由形参 value 接住。

输出：同一个 Sample 对象；本分支没有创建句柄、修改样本或追加事件。

**当前只读 740–743 行**

以下是函数开头的源码节选，后面其他输入分支暂不展开：

```python
def _adapt_trace_target(value):
    if value is None:
        return None
    if isinstance(value, (Sample, TraceHandle)):
        return value
```

- value 是本次的 Sample，所以 value is None 为 False，继续向下。
- isinstance(value, (Sample, TraceHandle)) 检查是否属于这两种类型之一。当前属于 Sample，条件为 True。
- 执行 return value，把传进来的原对象返回；本次不会继续执行函数后面的列表和包装对象分支。

```text
_coerce_handles 的 target（Sample）
    → _adapt_trace_target 的 value（同一个对象）
    → return value
    → _coerce_handles 的 target（仍是同一个 Sample）
```

**返回位置**：_coerce_handles:617 完成赋值，随后进入 618 的类型判断；Sample 会跳过 TraceHandle 分支，再匹配 620 的 Sample 分支。当前先接清这个返回关系，bind_trace 的执行留在下一小段。

</details>

<details>
<summary id="card-_ensure_trace_carrier"><code>_ensure_trace_carrier</code></summary>

[`slime/observability/trace_utils.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L213-L235)

**使用场合**　bind_trace 要给 sample.trace 赋值，需要先得到字段齐备的追踪字典。

**具体内容**　输入为 None 时创建字典，否则复用原字典；补齐字段并返回。已有 events 列表会保留。

**本场景的输入与输出**

| 输入 | 本次来源 |
| --- | --- |
| carrier | sample 原有的 trace；取不到时为 None |
| sample_id、group_id | sample.index、sample.group_index |
| trace_id、attempt | 调用方未显式传入，使用默认值 None、0 |

输出：准备好的字典。输入字典不为 None 时返回同一对象；输入为 None 时返回新字典。调用方随后将它赋给 sample.trace。

**本函数怎样准备字典**

以下保留本函数体（221–235），参数定义见源码入口：

```python
if carrier is None:
    carrier = {}
carrier.setdefault("version", TRACE_VERSION)
carrier.setdefault("trace_id", trace_id or _new_trace_id())
carrier.setdefault("events", [])
if sample_id is not None:
    carrier["sample_id"] = sample_id
else:
    carrier.setdefault("sample_id", None)
if group_id is not None:
    carrier["group_id"] = group_id
else:
    carrier.setdefault("group_id", None)
carrier["attempt"] = int(carrier.get("attempt", attempt))
return carrier
```

- version、trace_id、events 缺失时补入；已有值保留。events 已存在时不会被重置为空列表。
- 传入非 None 的 sample_id、group_id 时更新对应字段；否则保留旧值或补 None。
- attempt 取已有值或默认值，并转换为 int。

**返回上一层**：bind_trace 的赋值处接住 carrier，然后创建 TraceHandle。本函数的工作到 return carrier 就结束。

</details>

<details>
<summary id="card-_append_event"><code>_append_event</code></summary>

[`slime/observability/trace_utils.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L587-L613)

**使用场合**　trace_span 已经确定记录目标与阶段编号，需要实际写入一条开始事件；同一个工具也供结束事件等调用使用。

**具体内容**　把调用方提供的类型、名称、时间、阶段编号等信息和 handle 携带的身份信息组装成字典，追加到 carrier["events"]，再返回这个字典。

**本场景的输入与输出**

本轮只跟随 agent_run 的开始事件。下列 T1、S1、S0、10.0 为教学值，与 trace_span 卡 一致；实际编号与时间由运行时产生，未运行真实 Agent。

**先分清数据层级**：TraceHandle 结构卡列全六个声明字段及 carrier/event 的结构。这里的 type 是 event 字典的键；本函数不向 handle 增加字段。

| 输入 | 本场景的含义 |
| --- | --- |
| handle | 已从 handles 中取出的一个 TraceHandle；carrier 指向本次写入的追踪字典 |
| kind、name、timestamp | "span_start"、"agent_run"、开始时间 |
| span_id | 上层已生成的本阶段编号 S1 |
| parent_span_id | 上层确定的父阶段编号；示例取 S0，无父阶段时可以为 None |
| attrs | 调用方提供的附加属性；当前 agent_run 调用未传，默认为 None |

输出有两部分：**向 handle.carrier["events"] 追加一条字典**，并且 **return 这个 event 字典**。当前 trace_span 开始记录处没有变量接收返回值，依靠的是列表已经被追加这一副作用。

**① 组装基本字段**

源码 597–605：

```python
event = {
    "type": kind,
    "name": name,
    "ts": timestamp,
    "trace_id": handle.trace_id,
    "sample_id": handle.sample_id,
    "group_id": handle.group_id,
    "attempt": int(handle.carrier.get("attempt", handle.attempt)),
}
```

类型、名称、时间由调用方给出；trace_id 等身份信息从 handle 取得。这一段先在本函数里创建字典，还没写进事件列表。

**② 补充可选字段，再实际写入**

源码 606–613：

```python
if span_id is not None:
    event["span_id"] = span_id
if parent_span_id is not None:
    event["parent_span_id"] = parent_span_id
if attrs:
    event["attrs"] = dict(attrs)
handle.carrier["events"].append(event)
return event
```

当前调用提供了 span_id，所以会写入 S1；父阶段编号存在时也写入。attrs 为 None 时没有 attrs 字段。最后两行才把字典放入目标列表，并交回调用者。

本次输出事件的完整字段（attrs 为 None，未加入）：

```python
{
    "type": "span_start",
    "name": "agent_run",
    "ts": 10.0,
    "trace_id": "T1",
    "sample_id": 7,
    "group_id": 2,
    "attempt": 0,
    "span_id": "S1",
    "parent_span_id": "S0",
}
```

**读完返回**：trace_span:381 接着把 (handle, span_id) 存入 span_records。那一行保存的是供退出配对的信息，event 已在本函数中写进事件列表。

</details>

<details>
<summary id="card-tracehandle"><code>TraceHandle</code></summary>

[`slime/observability/trace_utils.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L58-L65)

**对象职责**

TraceHandle 把**追踪身份**和**追踪数据字典的引用**放在一起，供记录函数找到该向哪里写、写的是谁。

当前跟随的是 Sample 入口：bind_trace 创建 h，令 h.carrier 与 base_sample.trace 指向同一个字典。另有从独立字典绑定的入口，因此“carrier 一定属于 Sample”不是所有场景的限制。

**回到当前执行：到底改了哪一处**

_append_event 先创建 event，实际写入只有这一行：

```python
handle.carrier["events"].append(event)  # trace_utils.py:612
```

```text
追加前：h → 同一个 carrier → events = [已有事件……]
追加后：h → 同一个 carrier → events = [已有事件……, E1]
```

本次调用中，h 的六个字段没有增减，carrier 与 events 也没有换成新对象；新创建的 event 被追加到现有列表。返回值就是追加的这个字典，但 trace_span 在开始记录处没有接收它。

try 后面另写的 span_records、new_entries 都是 trace_span 的局部列表，不是 handle 的字段。它们分别保存 (h, S1) 与 (T1, S1)；TraceSpanContext 则是后续才构造的另一种对象。具体执行仍回到 trace_span 的事件与配对记录。

读这段结构时固定检查三个问题：**当前变量指向哪一层；这行修改哪一层；哪些对象仍是原来的对象。** 不需要为每个字典键另建一张卡。

</details>

<details>
<summary id="card-tracespancontext"><code>TraceSpanContext</code></summary>

[`slime/observability/trace_utils.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L68-L111)

**对象职责**

当前先用同一阶段的完整数据案例观察事件怎样逐步形成，再回本卡查对象字段。这里不再作为必须逐层读完的前置。

**TraceSpanContext 是一次 span 的操作对象：关联本次阶段的信息，并让业务代码为结束事件补充属性。**

在当前正常路径中，trace_span 创建它，通过 yield 交给调用处的 as span。调用方操作的 span 与 trace_span 保存的 span_context 是同一个对象。

| 对象 | 当前先记住的职责 |
| --- | --- |
| TraceHandle | 标识记录目标，并指向保存事件的 carrier |
| TraceSpanContext | 关联这一次阶段，暂存业务补充的结束属性 |
| trace_span 函数 | 组织进入、交出对象、写结束事件及恢复上下文 |

业务只需调用 span.set("exit_code", 0)，无需自己查句柄、生成事件或处理阶段退出。TraceSpanContext 类没有 __enter__ / __exit__；当前 with 的进入退出由外层 @contextmanager 装饰的 trace_span 组织。

<strong id="card-trace-span-attrs" tabindex="-1">使用方法：业务拿到 span 后做什么</strong>

具体数据见 set：退出码样例与 update：模型元信息样例。

| 方法 | trace_utils.py 外的真实调用 | 当时在做什么 | 留下的结果 |
| --- | --- | --- | --- |
| set | [Coding Agent generate.py:295](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L286-L296) | Agent 运行结束，把返回的退出码交给本阶段 | end_attrs 增加 exit_code，退出 with 后出现在结束事件 |
| update | [SGLang generate:230](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L219-L230) | 模型请求返回，把整理后的响应元信息交给本阶段 | 普通属性进入 end_attrs，退出时写入结束事件；子阶段描述另展开 |

```python
span.set("exit_code", agent_exit_code)
```

```python
span.update(build_sglang_meta_trace_attrs(output["meta_info"]))
```

两行来自两个不同业务场景，不能当作同一次调用连续执行。完整上下文和前后结果分别见 trace_span 用法与元信息组合用法。下面的构造与内部收尾继续用于解释这些行为，不充当外部使用案例。

</details>

<details>
<summary id="card-sglang-meta-update"><code>sglang-meta-update</code></summary>

**这段业务在做什么**

SGLang 请求返回文本和 meta_info 后，先把适合追踪的元信息整理出来，再附到本次生成阶段。模型文本后续仍由原业务代码写回训练样本。

真实位置：[slime/rollout/sglang_rollout.py:219–230](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L219-L230)；[后续样本更新：240–255](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L240-L255)。下面保留真实名称与交接；省略的业务参数/代码不参与本例观察。

```python
with trace_span(sample, "sglang_generate", attrs={"max_new_tokens": sampling_params["max_new_tokens"]}) as span:
    output = await post(...)
    span.update(build_sglang_meta_trace_attrs(output["meta_info"]))
```

**放入这一组具体数据**

以下节选 input.json，trace 在这里仅展示编号；已有事件完整保留在数据文件中。

```json
{
  "sample": {
    "index": 10,
    "group_index": 3,
    "prompt": "计算 1 + 1。",
    "trace": {
      "trace_id": "T4"
    }
  },
  "sampling_params": {
    "max_new_tokens": 16
  },
  "assumed_server_response": {
    "text": "2",
    "meta_info": {
      "prompt_tokens": 12,
      "completion_tokens": 1,
      "cached_tokens": 0,
      "e2e_latency": 0.2,
      "finish_reason": {
        "type": "stop"
      },
      "id": "req-10",
      "unused": 99
    }
  },
  "active_context": {
    "trace_id": "T4",
    "span_id": "F0"
  },
  "fixed_observation": {
    "span_id": "S4",
    "start_ts": 40.0,
    "end_ts": 40.2
  }
}
```

完整 input.json 还包含进入前的 trace 和观察环境。sample/base_sample 是业务样本的字段节选；active_context、fixed_observation 与 assumed_* 是例子控制信息，不是 Sample 的新字段，也不是业务函数的新增参数。

**调用之后得到什么**

原调用把整理与更新写在同一行。为对照两个函数的效果，下面用教学变量 metadata_attrs 接住中间返回值。

**① build_sglang_meta_trace_attrs：原始元信息 → 追踪属性**

```python
metadata_attrs = build_sglang_meta_trace_attrs(output["meta_info"])
```

| 对应字段 | 调用前：output["meta_info"] | 调用后：metadata_attrs |
| --- | --- | --- |
| token 数与耗时 | prompt_tokens=12、completion_tokens=1、cached_tokens=0、e2e_latency=0.2 | 保留这些字段和值 |
| finish_reason | {"type": "stop"} | "stop" |
| 请求编号 | id="req-10" | sglang_request_id="req-10" |
| unused | 99 | 不包含该字段 |

本函数返回新的属性字典，原 output 仍保持原值。它还没有把这些值写进 span。

<strong id="card-trace-sglang-update" tabindex="-1">② span.update：把返回的属性交给本阶段</strong>

```python
span.update(metadata_attrs)
```

| 观察对象或字段 | update 前 | update 后 |
| --- | --- | --- |
| span.end_attrs | {} | 上一步的六项属性 |
| span.closed | False | False；业务仍在 with 内 |
| S4 的结束事件 | 尚未出现 | 尚未出现；此刻只更新阶段对象 |

**③ 离开 with：把属性写进结束事件**

| 观察对象或字段 | 离开 with 前 | 离开 with 后 |
| --- | --- | --- |
| S4 的结束事件 | 尚未出现 | 新增 span_end，attrs 带上这六项属性 |
| span.closed | False | True |
| S4 的开始事件 attrs | {"max_new_tokens": 16} | 保留原值；不会自动并入结束属性 |

下面是 expected.json 的结果摘录与观察摘要；新增事件仍保存在原 sample.trace["events"] 中。

```json
{
  "metadata_attrs": {
    "prompt_tokens": 12,
    "completion_tokens": 1,
    "cached_tokens": 0,
    "e2e_latency": 0.2,
    "finish_reason": "stop",
    "sglang_request_id": "req-10"
  },
  "span_start_attrs": {
    "max_new_tokens": 16
  },
  "span_end_attrs": {
    "prompt_tokens": 12,
    "completion_tokens": 1,
    "cached_tokens": 0,
    "e2e_latency": 0.2,
    "finish_reason": "stop",
    "sglang_request_id": "req-10"
  }
}
```

finish_reason 从 {"type":"stop"} 变成 "stop"；id 改用 sglang_request_id 记录；unused 不保留。update 后这些普通属性先在 span.end_attrs，离开 with 后进入 S4 的结束事件。max_new_tokens 属于开始事件属性，不会自动合并到结束属性中。原 output 仍保持原值。

完整 expected.json 保存结束快照；展示对象属性时使用 JSON 表示，Python 对象是否共享同一字典另用 identity 断言表达。JSON 里的相同内容不表示运行时复制了容器。

**验证边界与回到主线**

核对原业务 with、原元信息工具与 update。post 替身返回 input.json 的具体响应，不访问模型服务；固定时钟给出 40.0/40.2。没有执行随后 append_response_tokens；样本的 response 字段不在本例终点更新。本例没有 PD 子阶段数据。

验证方式与结果统一见核对记录。保存位置继续见Trace 收集过程；这份案例的 expected.json 是教学快照，不是 Slime 自动保存的 rollout 文件。

</details>

<details>
<summary id="card-trace-function-generate-and-rm"><code>trace-function-generate-and-rm</code></summary>

**这段业务在做什么**

generate_and_rm_group 将样本交给 generate_and_rm。这个例子选用源码已有的“样本已完成，已有 response 和 reward，直接返回”路径，只观察装饰器给整个函数调用留下什么。

真实位置：[声明及真实提前返回分支：sglang_rollout.py:288–304](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L288-L304)；[组内提交及回填：425–430](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/sglang_rollout.py#L425-L430)。下面保留真实名称与交接；省略的业务参数/代码不参与本例观察。

```python
@trace_function("generate_and_rm", target="sample")
async def generate_and_rm(args, sample, sampling_params, evaluation=False):
    # 省略前面的 partial_rollout 分支；本例该开关为 False
    if sample.status == Sample.Status.COMPLETED or sample.status == Sample.Status.TRUNCATED:
        assert sample.response is not None
        if not args.group_rm:
            assert sample.reward is not None
        return sample
    # 后续生成和评分分支本例不会进入
```

**放入这一组具体数据**

以下节选 input.json，trace 在这里仅展示编号；已有事件完整保留在数据文件中。

```json
{
  "sample": {
    "index": 8,
    "group_index": 2,
    "prompt": "计算 1 + 1。",
    "trace": {
      "trace_id": "T2"
    },
    "status": "completed",
    "response": "2",
    "reward": 1.0
  },
  "args": {
    "partial_rollout": false,
    "group_rm": false
  },
  "sampling_params": {
    "temperature": 0.8,
    "max_new_tokens": 16
  },
  "evaluation": false,
  "active_context": {
    "trace_id": "T2",
    "span_id": "G0"
  },
  "fixed_observation": {
    "span_id": "F1",
    "start_ts": 20.0,
    "end_ts": 20.01
  }
}
```

完整 input.json 还包含进入前的 trace 和观察环境。sample/base_sample 是业务样本的字段节选；active_context、fixed_observation 与 assumed_* 是例子控制信息，不是 Sample 的新字段，也不是业务函数的新增参数。

**调用之后得到什么**

<strong id="card-trace-function-result" tabindex="-1">trace_function 包住的调用：业务结果与 Trace 分别看</strong>

下面 result 是用于观察返回值的教学变量；被调用的仍是原来的装饰后函数：

```python
result = await generate_and_rm(args, sample, sampling_params, evaluation=False)
```

| 观察对象或字段 | 调用前 | 调用后 |
| --- | --- | --- |
| sample 的业务字段 | status="completed"、response="2"、reward=1.0 | 同样的值；本分支直接返回 |
| result | 尚未赋值 | 原 sample，result is sample 为 True |
| sample.trace["events"] | 已有 G0 开始事件 | 保留原事件，新增 F1 的 span_start 与 span_end |
| 当前阶段 | G0 | 函数执行期间进入 F1，返回后恢复 G0 |

下方 JSON 展示这次调用留下的具体事件；10 毫秒是本例的固定时钟结果。

下面是 expected.json 的结果摘录与观察摘要；新增事件仍保存在原 sample.trace["events"] 中。

```json
{
  "returned_sample": {
    "index": 8,
    "group_index": 2,
    "status": "completed",
    "response": "2",
    "reward": 1.0
  },
  "same_object": true,
  "new_events": [
    {
      "type": "span_start",
      "name": "generate_and_rm",
      "ts": 20.0,
      "trace_id": "T2",
      "sample_id": 8,
      "group_id": 2,
      "attempt": 0,
      "span_id": "F1",
      "parent_span_id": "G0"
    },
    {
      "type": "span_end",
      "name": "generate_and_rm",
      "ts": 20.01,
      "trace_id": "T2",
      "sample_id": 8,
      "group_id": 2,
      "attempt": 0,
      "span_id": "F1"
    }
  ]
}
```

返回值仍是原样本，response="2"、reward=1.0 都保留。额外多出 F1 的一对函数阶段事件；reward 没有自动进入事件 attrs。本分支没有再次生成或评分，也不会出现对应子阶段。组级调用方可像原来一样把返回样本写回 group[idx]。

完整 expected.json 保存结束快照；展示对象属性时使用 JSON 表示，Python 对象是否共享同一字典另用 identity 断言表达。JSON 里的相同内容不表示运行时复制了容器。

**验证边界与回到主线**

核对时加载原 generate_and_rm 函数及原装饰器，输入使其走真实的 299–304 行提前返回分支；函数体没有改成演示用 score()。没有运行其他生成、评分或组级调度分支。10 毫秒来自固定时钟，仅用于展示配对，不是性能测量。

验证方式与结果统一见核对记录。保存位置继续见Trace 收集过程；这份案例的 expected.json 是教学快照，不是 Slime 自动保存的 rollout 文件。

</details>

{{< reading-card-navigation >}}
