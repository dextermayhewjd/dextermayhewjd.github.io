---
title: "001 · 沿 _run_turn 读清一次模型请求"
weight: 2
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
- **本步问题**：Claude Code 发来的一次模型请求，怎样在 Adapter 中完成模型调用、把回复交回 CLI，并留下本轮轨迹？
- **阅读范围**：以 Claude Code / Anthropic 分支为场景，先看一次正常请求从接收到返回的过程。

### 2. 指挥官函数

- **整体位置**：`examples/coding_agent_rl/generate.py` 中的 `generate → _generate` 编排整次任务；本步发生在 CLI 运行期间，由 CLI 通过 HTTP 请求 Adapter。
- **本步指挥官**：[BaseAdapter._run_turn](#card-baseadapter-_run_turn)，源码位于 [slime/agent/adapters/common.py:387–475](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L387-L475)。
- **选择理由**：它串联输入转换、模型生成、HTTP 响应与轨迹记录，可以沿它读清一次请求的处理过程。

### 3. 给出真正干活的核心骨架

#### 3.1 继承 Step 0：保留七项核心骨架

下面原样继承 [Step 0 的核心骨架](/projects/source-reading/slime/step-000/)，用于定位本步。**当前只展开第 4 项，其余各项保留整体位置。**

这是 `evaluation=False` 正常路径的教学裁剪，保留函数名、执行顺序与返回值，调用参数通常用 `...` 省略，`git_diff` 保留本次校准涉及的 `baseline`。配置、检查、执行追踪、日志、异常、附加元数据和最终清理暂时折叠；这不是可直接运行的完整代码。

```python
# examples/coding_agent_rl/generate.py · _generate
adapter.open_session(...)                              # 1. 登记本次会话；Step 5
async with boot_agent_sandbox(...) as sb:                # 2. 启动执行沙箱；Step 6
    baseline = await swe.prepare_workspace(...)         # 3. 准备工作区并取得初始 Git 树；Step 7
    agent_exit_code = await harness.run(...)             # 4. 运行 CLI 并等待结束；Step 8
    # 等待期间：CLI --HTTP--> Step 9 接收与路由 --> Step 1 模型处理与回复
    agent_metrics = await harness.collect_metrics(...) # Step 2：读取运行统计，供后续标记截断等状态
    diff_text = await swe.git_diff(sb, ..., baseline)     # 5. 相对初始状态取得本次改动；Step 2

reward, applied_cleanly = await swe.run_evaluation(...)  # 6. 独立评测；Step 3
samples = await adapter.finish_session(...)              # 7. 导出本次会话的样本；Step 4
...  # 附加结果与截断状态；最终还需会话清理
return samples
```

#### 3.2 从第 4 项找到本步：Harness → CLI → Adapter

下面是面包屑导航，HTTP 箭头表示跨进程请求；不是 Harness 对 `_run_turn` 的直接函数调用。`harness/`、`adapters/` 路径均相对于 `slime/agent/`。

```text
_generate 的第 4 项：await harness.run(...)           # examples/coding_agent_rl/generate.py:287–294
└─ BaseHarness.run 启动并等待外部 CLI                  # harness/common.py:81
   └─ CLI 运行期间 ── HTTP POST /v1/messages ──→ Adapter
      └─ 路由绑定 self._run_turn                      # adapters/anthropic.py:49
         └─ BaseAdapter._run_turn(request)            # adapters/common.py:387，本步逐段读
```

**回到核心骨架：** 一次 HTTP 响应先回到 CLI；只有 CLI 整体退出，第 4 项才取得 `agent_exit_code`，随后读取 `collect_metrics`，再进入第 5 项 `swe.git_diff(...)`。

#### 3.3 `_run_turn` 的正常处理顺序

以下是教学裁剪：保留真实函数名与顺序；参数通常用 `...` 省略，前置门禁、计时、调试回调和异常处理暂时折叠。`_translate` 保留 `body`，便于接回已有输入输出记录。本次为看清追踪与业务的关系，保留两层 `trace_span` 的阶段名与包围范围；追踪目标用 `...` 代指，省略目标绑定以及未启用追踪时的 `nullcontext` 分支。

```python
body = await request.json()                              # 1. 读取请求
self._preprocess_body(body)
sid = self._session_id(request, body)
...  # 检查会话，取得 Session，登记当前请求
try:
    with trace_span(..., "agent_model_turn", record_error=False):  # 追踪输入处理与模型生成
        with trace_span(..., "agent_tokenize", record_error=False):  # 其中的转换与编码阶段
            translated, tools_schema = self._translate(body)  # 2. 转换消息与工具定义
            prompt_ids = _session_prompt_ids(...)             # 3. 组织模型输入，可复用历史原始 token
        turn = await call_sglang_generate(...)                # 4. 获取本轮生成记录
    raw_output = tok.decode(...) if turn.output_ids else ""
    parsed = parse_model_output(...)                    # 5. 解析文本和工具调用
    reply = self._build_reply(...)                       #    组织协议回复
    ...  # 更新解析状态，统计 token，判断是否流式
    response = await self._respond(...)                  # 6. 构造或写出 HTTP 响应
    self.manager.record_turn(...)                       # 7. 记录本轮轨迹
    s.prompt_prefixes.append(PromptPrefix(...))          #    保存本轮前缀，供后续请求接续
    return response
finally:
    self.inflight.get(sid, set()).discard(task)           # 返回或异常离开前清理登记
```

**这里对 `trace_span` 先理解三点即可：**

- **作用**：为包围的执行阶段记录开始、结束、层级关系及附加信息，供后续诊断使用。
- **包围范围**：`agent_tokenize` 包住消息转换与输入编码；`agent_model_turn` 再包含模型生成。后面的解码、响应与 manager 记录位于这两层追踪范围之外。
- **交出什么**：业务调用仍交出 `prompt_ids` 和 `turn`，追踪另外留下执行记录；这些记录与训练使用的 `TurnRecord` 分工不同。

骨架先交代“为什么出现、包住哪里、留下什么”，足够对应回 [common.py:410–425](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L410-L425)。记录格式、上下文传递和导出留给后续 Trace 专题。

#### 3.4 每次读哪一段，读到什么程度

下面按这一轮的**观察与回看顺序**列到请求结束。先读转换、输入准备和模型生成，第 4 项再回看包围它们的 `trace_span`，随后继续解码到收尾。真实执行与嵌套仍以上方 3.3 为准：追踪并非在模型生成后才开始执行。

入口已取好 `body`、`sid` 和会话 `s`，不清楚时回查 `common.py:394–407`，不作为这轮重新展开的第一项。表中的编号是阅读观察点；函数内的参数准备和收尾仍留在 `_run_turn` 中，不另建函数卡片。

先用图定位，再用下表打开对应卡片；两者使用同一组编号。这条路线由本轮已发生的观察与追问整理，后续复习可按当前缺口进入回查分支。

```text
从 _run_turn 的输入转换进入
│
├─ 1. _translate → translated ＋ tools_schema
├─ 2. _session_prompt_ids → prompt_ids
│     └─ 编码过程不清楚时：_render_token_ids → apply_chat_template
│        读完返回第 2 项，看候选检查与拼接／回退
├─ 3. call_sglang_generate → turn
│
├─ 4. 回看 trace_span：前面三个调用怎样被追踪包围
│     └─ 这是阅读时回看；看清包围范围后回到业务主线
│
├─ 5. tok.decode → raw_output
├─ 6. parse_model_output → parsed
├─ 7. _build_reply → reply.wire ＋ reply.manager_message
├─ 8. 留在 _run_turn：回填格式标记，准备计数与响应模式
│
├─ 9. _respond → response
│     ├─ 普通响应：需要时回查 _render_response → json_response
│     └─ 流式响应：需要时回查 _render_stream
│        看清本次采用的分支后，返回第 10 项
├─ 10. record_turn → 会话树中的消息与生成记录
├─ 11. 保存 PromptPrefix → 后续同一会话请求的前缀候选
│      └─ 接回第 2 项的读取用途，本次请求继续向下
└─ 12. 留在 _run_turn：返回 response，退出前清理请求登记
```

图中第 4 项的回看与第 11 项的用途关联都属于阅读导航。实际执行顺序及追踪嵌套见 3.3，阅读后的数据交接总结见 task flow。

{{< slime-turn-tree >}}

<div data-reading-outline></div>

| 阅读次序与卡片入口 | 调用处与源码入口 | 本处看清什么就停 | 读完接到哪里 |
| --- | --- | --- | --- |
| 1. [_translate](#card-baseadapter-_translate) | `common.py:415` → `anthropic.py:58–61、81–143` | 请求怎样分成 `translated` 与 `tools_schema`；多个工具结果如何按调用顺序整理 | 用这两份数据进入第 2 项 |
| 2. [_session_prompt_ids](#card-_session_prompt_ids)，内部回看 [_render_token_ids](#card-_render_token_ids) | `common.py:416–421` → [93–136](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L93-L136)；模板编码在 `73–90` | 普通编码怎样得到；历史候选怎样通过检查后拼接，全部不合格时怎样回退 | 接住 `prompt_ids`，到 `423` 请求模型；候选的保存来源留到第 11 项 |
| 3. [call_sglang_generate](#card-call_sglang_generate) | `common.py:423` → [524–700](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L524-L700) | 输入怎样发送，最终 `TurnRecord` 带回哪些生成数据；续生成分支按已有卡片回查 | 接住 `turn`；先回看第 4 项追踪，再使用 `turn.output_ids` |
| 4. 回看 [trace_span](#card-trace_span) | `common.py:412、414` → [trace_utils.py:345–425](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L345-L425) | 已有 TraceHandle 怎样记录被包围阶段的事件；区分追踪记录与业务返回值 | 回到 `common.py:425`；完整传播与导出留给后续专题 |
| 5. 唤起 [tok.decode](#card-pretrainedtokenizerbase-decode) 的已有认识 | `common.py:425` → tokenizer 的 `decode` | `turn.output_ids` 怎样还原为 `raw_output` 字符串；此调用保留特殊 token | 将 `raw_output` 交给 `426–431` 的解析器 |
| 6. [parse_model_output](#card-parse_model_output) | `common.py:426–431` → `parsing.py:25–56` | 字符串怎样拆成文本、思考、工具调用描述与格式标记 | 接住 `parsed`，到 `432` 组装回复 |
| 7. [_build_reply](#card-baseadapter-_build_reply) | `common.py:432` → `anthropic.py:63–69` | `parsed` 怎样变成 Reply；区分 `wire` 与 `manager_message` 的用途 | 保留 `reply`，继续 `433–436` 的准备语句 |
| 8. 留在 [`_run_turn`：标记回填与响应参数准备](#card-baseadapter-_run_turn-prep) | [common.py:433–436](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L433-L436) | 将格式标记补回 `turn`，取得 `in_tok`、`out_tok` 与 `stream`；参数用途可回看 [_respond 的输入说明](#card-baseadapter-_respond) | 到 `442`，把 `reply`、计数和模式交给 `_respond` |
| 9. [_respond](#card-baseadapter-_respond) | `common.py:442` → `anthropic.py:71–75` | 普通分支怎样返回响应对象，流式分支怎样写出事件；看清发送时机的区别 | 接住 `response`；正常路径经过调试回调后，到 `463–469` 记录轨迹 |
| 10. [TrajectoryManager.record_turn](#card-trajectorymanager-record_turn) | `common.py:463–469` → `trajectory.py:381–403` | `translated`、`reply.manager_message` 与 `turn` 怎样交给会话消息树；区分轨迹记录与路径搜索 | 返回 `_run_turn:470`，继续保存输入接续所需的候选 |
| 11. [PromptPrefix 类卡片](#card-promptprefix)与追加动作 | `common.py:470–472` → 类定义 `38–42` | 一份候选保存哪三个字段，怎样加入 `s.prompt_prefixes`；接回第 2 项的读取用途 | 本次继续 `473` 返回响应；后续同一会话请求才检查这些候选 |
| 12. 留在 `_run_turn`：返回与清理 | [common.py:473–475](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L473-L475)；回查 [inflight 说明](#card-baseadapter-_run_turn) | 正常返回前先清理当前请求的任务登记；已保存的轨迹与前缀继续保留 | 本次请求处理到此收束，回到 `_run_turn` 整体模型 |

<div data-aux-outline></div>

| 回查位置 | 辅助函数 | 看清后返回哪里 |
| --- | --- | --- |
| 第 2 项的 `_render_token_ids` 内部 | [apply_chat_template](#card-pretrainedtokenizerbase-apply_chat_template) | 取得编码结果后返回 `_render_token_ids`，再回到 `_session_prompt_ids` 的检查 |
| 第 9 项的普通响应分支 | [_render_response](#card-_render_response) | 把正文字典交给 `json_response` |
| 第 9 项的普通响应分支 | [json_response](#card-json_response) | 响应对象经 `_respond` 返回 `_run_turn` |
| 第 9 项的流式响应分支 | [_render_stream](#card-_render_stream) | 写出事件后，响应对象经 `_respond` 返回 `_run_turn` |

本轮仍以这次模型请求为边界。上游 `BaseHarness.run` 只用于恢复来路；三个 Anthropic 引用文件从共同卡片定位实现，不增加独立阅读阶段。各卡片继续按自身标注的版本使用；`_run_turn` 整卡与 task flow 已按新版执行顺序校准。

本轮以能连接上述输入输出、区分协议响应与轨迹记录，并说明最后清理什么为停止条件。CLI 的工具执行循环、线程启动、SGLang 内部及轨迹树完整算法不作为本步收束的前提；已读函数的内部解释与未知保留在各卡片，函数出现在骨架中不等于已读懂其全部实现。

当前接续统一见阅读路线。正常路径的收束说明见 task flow 的阅读边界；不在本文件另存一份实时进度。

### 版本说明

- **源码基准**：`18868a79b0b083a093798a94ed0f8cb4f71b9c14`；本页骨架与行号按此版本校准。
- **已校准材料**：`02` 的 `_run_turn`、`_translate` 共同记录与 Anthropic 引用入口、`_render_token_ids`、`call_sglang_generate`、`parse_model_output`、`_build_reply`、`_respond`、`TrajectoryManager.record_turn` 已校准，并新增 `_session_prompt_ids`、`trace_span` 卡片。
- **总结与历史版本**：task flow已按同版源码更新，原总结单独保留。
- **使用边界**：其余卡片保留各自标注的版本证据，不能把旧卡正文直接当作新版实现。本次变化对照单独列出需要重新阅读的关系。

## 短期记忆（Short-term memory）

<details>
<summary id="card-baseadapter-_run_turn"><code>BaseAdapter._run_turn</code></summary>
<span id="card-baseadapter-_run_turn-prep" tabindex="-1"></span>


[`slime/agent/adapters/common.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L387-L475)

**使用场合**　Claude CLI 已发出一次模型请求，Anthropic Adapter 的 HTTP 路由把它交给继承自 `BaseAdapter` 的 `_run_turn`。这里处理本次请求并维护本轮轨迹；外层 Harness 仍在等待 CLI 整体结束。

**具体内容**　把一个 `request` 关联到会话，组织消息转换、模型输入准备、模型生成和输出解析；把同一轮结果交给 HTTP 响应与轨迹记录，保存后续请求可检查的前缀候选，并维护本次请求的在途登记。转换和协议组装由具体 Adapter 实现，输入准备、模型调用、解析及树的写入由各自的子函数完成。

**本场景的输入与输出**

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

本例会话的 `s.prompt_prefixes` 初始为空，`s.apply_chat_template_kwargs = {}`，所以本轮使用普通模板编码；设 `s.trace = None`，本例不写阶段追踪。下面的源码仍保留启用追踪时的真实包围关系。

**输出与状态变化**：函数返回值只有 `response`，轨迹、前缀候选与请求登记保存在对象状态中。

| 结果 | 本场景的具体内容 | 交到哪里 |
| --- | --- | --- |
| 返回值 `response` | `aiohttp.web.Response`，状态 `200`；JSON 正文中 `content = [{"type": "text", "text": "你好。"}]`，`stop_reason = "end_turn"`，`usage` 保存输入、输出 token 数 | 返回给 aiohttp，由它向 CLI 发送普通响应 |
| 本轮轨迹 | 输入为 `translated`，回复消息为 `{"role": "assistant", "content": "你好。"}`，另有 `turn` 保存 token ID、生成 token 的 logprob、结束原因及解析标记 | `manager.record_turn` 写入该 `sid` 的消息树 |
| 前缀候选 | `PromptPrefix` 保存本轮输入历史加回复、工具定义与 `turn`；本例列表从空变为一项 | 追加到 `s.prompt_prefixes`，由后续请求的 `_session_prompt_ids` 检查 |
| 阶段追踪（启用时） | 本例 `s.trace = None`，没有阶段事件；启用后，记录输入准备与模型生成阶段的开始、结束等信息 | 写入已有 trace 的事件记录，与生成轨迹分开 |
| 请求登记 | 处理期间登记当前 Task，进入处理主体后的退出移除它 | 更新 `self.inflight[sid]`，保留已存的轨迹 |

**函数内部怎样完成这次处理**

下面三段按源码的实际执行顺序解释一次 `_run_turn` 调用，统一按“代码块 → 分条逻辑说明 → 子函数跳转表”阅读。代码摘自 `common.py`，保留顺序、追踪嵌套与所示调用的实参；`...` 标出省略的检查、登记、异常或调试代码，各段不是独立可运行程序。已清楚子函数职责时继续读本页；需要实现细节时从段下链接进入，读完回到该段。子卡保留各自的工具调用样例，本页始终使用“你好。”场景。

scope 3.4 把 `trace_span` 放在模型生成之后回看，是学习时的观察顺序。本页保留它在执行时包住输入准备与模型生成的关系，因此将这两部分放在同一段。

**1. 请求内容 → 模型输入与生成记录（394–423）**

```python
body = await request.json()                              # 394：取得请求正文
self._preprocess_body(body)
sid = self._session_id(request, body)                     # 396：归属哪个会话
...  # 检查会话；取 tok = self.tokenizer 与会话 s；登记当前请求
with trace_span(s.trace, "agent_model_turn", record_error=False) if s.trace else nullcontext():  # 412
    target = bind_trace_carrier(s.trace.carrier) if s.trace else None
    with trace_span(target, "agent_tokenize", record_error=False) if target else nullcontext():  # 414
        translated, tools_schema = self._translate(body)  # 415：统一消息和工具定义
        prompt_ids = _session_prompt_ids(                # 416–421：准备模型输入
            translated,
            tok,
            tools=tools_schema,
            session=s,
        )
    turn = await call_sglang_generate(prompt_ids, s, body, adapter=self, session_id=sid)  # 423
```

- **`request` → `body`：读取并预处理正文。** 从 HTTP 请求取得 JSON，按当前 Adapter 的协议预处理后交给后续转换。
- **`sid` → 会话 `s`：确定请求归属。** 取得会话标识后，检查会话并准备 tokenizer、会话状态与请求登记；同一个 `s` 供输入准备和模型生成使用。
- **`trace_span`：包住阶段，而不改变业务结果的接收位置。** 启用追踪时，内层覆盖转换与输入准备，外层再包含模型生成；到下一段解码前已退出这两层。本例未启用，使用 `nullcontext()` 经过相同的业务代码。
- **`body` → `translated`、`tools_schema`：转换消息和工具定义。** 两份结果一起交给 `_session_prompt_ids`。
- **`translated`、`tools_schema`、`tok` 与 `s` → `prompt_ids`：准备模型输入。** `_session_prompt_ids` 内部调用 `_render_token_ids`，并检查已有候选是否可复用；本例没有候选，使用普通编码得到模型接收的 `list[int]`。
- **`prompt_ids` → `turn`：取得本轮生成记录。** `call_sglang_generate` 返回输入、输出 token、输出 logprob、结束原因等数据；本页重点使用 `turn.output_ids`，其余生成数据继续保留。
- **保留中间数据：供后续解析与记录。** `translated` 还要用于记录输入，`tools_schema` 还要用于解析输出中的工具调用；编码后并没有丢弃它们。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| _translate：消息历史和工具定义怎样转换 | 接住 `translated`、`tools_schema`，交给输入准备 |
| _session_prompt_ids：怎样编码、检查候选与回退 | 接住 `prompt_ids`，交给模型生成；内部编码细节从该卡进入 `_render_token_ids` |
| call_sglang_generate：请求模型并形成 `TurnRecord` | 接住 `turn`，退出外层追踪后使用 `turn.output_ids` 解码 |
| trace_span：阶段怎样留下追踪记录 | 回到上述包围位置；`prompt_ids` 与 `turn` 仍由业务调用返回 |

**2. 生成记录 → 回复材料与响应参数（425–436）**

```python
raw_output = tok.decode(turn.output_ids, skip_special_tokens=False) if turn.output_ids else ""  # 425
parsed = parse_model_output(                            # 426–431：拆出文本、思考和工具调用
    raw_output,
    tools_schema=tools_schema,
    tool_parser_name=self.tool_parser,
    reasoning_parser_name=self.reasoning_parser,
)
reply = self._build_reply(parsed, turn.finish_reason, translated, tools_schema)       # 432
turn = dataclasses.replace(turn, ill_formed=parsed.ill_formed)                         # 433
in_tok, out_tok = len(prompt_ids), len(turn.output_ids)                                # 435
stream = body.get("stream") is True or "text/event-stream" in request.headers.get("Accept", "")  # 436
```

- **`turn.output_ids` → `raw_output`：解码。** 将输出 token 还原为字符串，供下一步解析。
- **`raw_output` → `parsed`：解析。** 得到可以组织回复的结构化内容；本例文本是“你好。”，没有工具调用。
- **`parsed` → `reply`：组装回复材料。** 提供协议材料 `wire` 与内部消息 `manager_message`，供下一段分别用于响应和记录。
- **`parsed.ill_formed` → 更新后的 `turn`：补齐格式标记。** `dataclasses.replace` 创建新的 `TurnRecord`，只替换 `ill_formed`，其余字段保留；本例值仍为 `False`。更新后的 `turn` 留给后面的轨迹记录与前缀保存。
- **输入、输出 token → `in_tok`、`out_tok`：统计数量。** 计数交给响应组装；`turn` 中的原始 token 列表继续保留。
- **正文与请求头 → `stream`：确定响应模式。** 本例为 `False`。计数与模式的详细输入说明仍见 _respond 卡片。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| tok.decode：token 如何还原为字符串 | 将 `raw_output` 交给解析器 |
| parse_model_output：字符串如何拆成结构化内容 | 将 `parsed` 交给回复组装，并读取格式标记 |
| _build_reply：解析结果如何适配当前协议 | 接住 `reply`，补回格式标记并准备计数与响应模式 |

**3. 同一轮结果 → 响应、轨迹与前缀候选，再收尾（438–475）**

```python
response = await self._respond(request, body, reply, in_tok, out_tok, stream)  # 442
...  # 省略响应断开/取消的处理，以及正常路径上的调试回调（455–461）
self.manager.record_turn(                               # 463–469：保存同一轮的内部材料
    sid,
    turn=turn,
    prompt_messages=translated,
    response_message=reply.manager_message,
    metadata={"sid": sid},
)
s.prompt_prefixes.append(                               # 470–472：保存后续可检查的候选
    PromptPrefix(copy.deepcopy(translated + [reply.manager_message]), copy.deepcopy(tools_schema), turn)
)
return response                                         # 473：返回前仍会执行 finally 清理
```

- **`reply` → `response`：组织协议响应。** `_respond` 使用 `reply.wire`、token 数和响应模式构造响应；本例普通分支返回响应对象，流式分支在内部写出事件。`turn` 本身不作为 `_respond` 的实参。
- **`translated`、`reply.manager_message` 与 `turn` → manager：保存轨迹。** 正常路径在 `_respond` 返回后，经过调试回调，再将输入消息、内部回复与 token 记录交给 `record_turn`。`response` 不作为树节点传入。
- **本轮材料 → `s.prompt_prefixes`：保存候选。** 将输入历史加本轮回复、工具定义复制到新的 `PromptPrefix`，其中 `turn` 保留当前生成记录对象的引用。本例从空列表变成一项，供后续请求检查能否复用原始 token；这里不提前作出复用决定。
- **`response` → aiohttp：返回本次响应。** 普通分支由 aiohttp 在 handler 返回后发送；前面取得响应对象不能证明 CLI 已收到它。
- **异常退出：后续记录不会执行。** 若在响应处因断开或取消退出，就不会执行后面的 `record_turn` 与前缀追加。
- **离开处理主体：清理请求登记。** 正常返回前或异常退出时执行 `finally`，移除当前请求的在途登记；具体状态变化见下方折叠说明。

| 需要展开时进入 | 本次交接及返回后的位置 |
| --- | --- |
| _respond：协议材料怎样形成 HTTP 响应 | 内部读取 `reply.wire`，结合 token 数与模式返回 `response`；正常返回后继续记录轨迹 |
| TrajectoryManager.record_turn：材料怎样写入消息树 | 接收 `translated`、`reply.manager_message` 和 `turn`，更新 manager，返回 `None`；随后追加前缀候选 |
| PromptPrefix 类卡片：候选对象保存什么 | 构造并加入 `s.prompt_prefixes` 后，继续返回已经取得的 `response` |

**本函数的边界**：

- **共同流程**：负责组织一次请求、传递中间结果、构造响应后的轨迹与前缀保存，以及退出清理。
- **协议实现**：`self._translate`、`self._build_reply`、`self._respond` 等钩子使用当前具体 Adapter 的实现；本例始终是同一个 `AnthropicAdapter`。
- **函数之外**：工具执行、CLI 决定是否继续，以及整次会话的评估与导出由外部流程负责。

本步读哪些函数由 scope定位；原 task flow仍保留旧版整体配合，新版总结尚待单独整理。

</details>

<details>
<summary id="card-baseadapter-_translate"><code>BaseAdapter._translate</code></summary>

[`slime/agent/adapters/common.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L254)

**使用场合**　`_run_turn` 收到模型请求 `body` 后，在渲染 prompt 之前调用 `_translate`，把不同协议的请求接入共同的渲染流程。

**具体内容**　`body.system` 和 `body.messages` 整理为 `translated`，本例包括系统指令、用户文本、助手文本、历史工具调用和工具结果；`body.tools` 单独整理为 `tools_schema`，描述可用工具及其参数。工具定义中的 `name`、`description` 放到 `function` 下，`input_schema` 放到 `function.parameters`，外层加上 `type: "function"`。`BaseAdapter` 规定共同接口，具体转换由相应 Adapter 实现，本例采用 Anthropic Adapter。

**本场景的输入与输出**

教学缩减：从完整例子保留系统指令、普通文本、一次已有的工具调用及其结果，以及可用工具定义。场景是工具已返回文件内容，现在将这段历史交给模型继续概括；本次转换不会执行工具。

输入：

```python
body = {
    "system": [{"type": "text", "text": "你是代码助手。"}],
    "messages": [
        {"role": "user", "content": [{"type": "text", "text": "读取 README.md 并概括内容。"}]},
        {
            "role": "assistant",
            "content": [
                {"type": "text", "text": "我先读取文件。"},
                {"type": "tool_use", "id": "toolu_demo", "name": "read_file", "input": {"path": "README.md"}}
            ]
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": "toolu_demo",
                    "content": [{"type": "text", "text": "# Demo\n这是一个学习项目。"}]
                },
                {"type": "text", "text": "请用一句话概括。"}
            ]
        }
    ],
    "tools": [
        {
            "name": "read_file",
            "description": "读取文件",
            "input_schema": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"]
            }
        }
    ]
}
```

输出，实际返回 `(translated, tools_schema)`：

```python
translated = [
    {"role": "system", "content": "你是代码助手。"},
    {"role": "user", "content": "读取 README.md 并概括内容。"},
    {
        "role": "assistant",
        "content": "我先读取文件。",
        "tool_calls": [
            {"type": "function", "function": {"name": "read_file", "arguments": {"path": "README.md"}}}
        ]
    },
    {"role": "tool", "content": "# Demo\n这是一个学习项目。"},
    {"role": "user", "content": "请用一句话概括。"}
]
tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取文件",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"]
            }
        }
    }
]
```

字段层级要分开看：本例的 `body.system` 是顶层系统指令；消息的 `role` 表示发言角色；`content` 内的 `type` 表示内容块类型，例如 `text`、`tool_use`、`tool_result`。转换后，系统指令成为 `role: system` 的消息，`tool_use` 进入助手消息的 `tool_calls`，`tool_result` 成为 `role: tool` 的消息；同一条输入中的工具结果和后续用户文本会分成两条输出消息。

`tools_schema` 描述可用工具；`tool_calls` 记录历史中的具体调用；`role: tool` 的消息记录工具结果。当前输出仍不带工具调用的 `id` 和 `tool_use_id`，`arguments` 保持字典；新版在去掉 ID 之前，会借助它们恢复可对应的工具结果顺序。

**新版补充：多个工具结果的顺序**

上面的单工具样例已经用新旧版本分别验证，输出相同；两路输出的职责与字段结构不变。新增差异出现在多个工具结果按不同顺序返回时。

**输入节选**：此前助手按 `toolu_a`、`toolu_b` 的顺序调用 `read_file`，分别读取 `A.py`、`B.py`。随后这条用户消息的 `content` 却按相反顺序带回结果：

```python
[
    {"type": "tool_result", "tool_use_id": "toolu_b", "content": "B 的内容"},
    {"type": "tool_result", "tool_use_id": "toolu_a", "content": "A 的内容"},
]
```

**新版输出节选**：`translated` 中对应的两条消息恢复为调用顺序；`tools_schema` 不变。

```python
[
    {"role": "tool", "content": "A 的内容"},
    {"role": "tool", "content": "B 的内容"},
]
```

旧版这里保持 `B → A`。新版对一组待输出的工具结果，在 ID 都能对应已知调用时按调用顺序整理；有无法匹配的 ID 时保留这一组的原顺序。普通文本等内容划分结果组，不会将整段对话重新排序。实现注释给出的动机是：模板可能按位置关联工具结果，因此在丢弃协议 ID 前先恢复对应顺序。

这仍然是转换已有历史，不会执行 `read_file`。完整教学输入与新旧输出见局部验证记录。

</details>

<details>
<summary id="card-anthropicadapter-_translate"><code>AnthropicAdapter._translate</code></summary>

[`slime/agent/adapters/anthropic.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/anthropic.py#L58)

把 Anthropic 请求转换为内部消息格式。本步的完整输入输出见同页 BaseAdapter._translate。

</details>

<details>
<summary id="card-_session_prompt_ids"><code>_session_prompt_ids</code></summary>

[`slime/agent/adapters/common.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L93-L136)

**使用场合**　`BaseAdapter._run_turn` 已取得 `translated`、`tools_schema` 和当前会话 `s`，现在需要准备本轮交给模型的 `prompt_ids`。

**具体内容**　先调用 `_render_token_ids` 得到普通编码结果，再逐个检查 `s.prompt_prefixes` 保存的历史材料。客户端传回的消息可能省略旧思考或重新整理工具参数，重新编码未必还原原始 token；如果找到可确认的历史前缀，就保留该轮真实的输入、输出 token，接上新内容。某个候选不合格就继续检查下一个；全部不合格才返回普通编码结果。

**本场景的输入与输出**

**详细理解：前缀检查、anchor 与普通编码回退**

：逐个检查 session.prompt_prefixes，判断能否复用某份历史来拼接。

需要调整的是：中间这些是同一个候选必须依次通过的检查，anchor 也在其中。

```text
取一个 prefix
    ↓
历史匹配、生成状态、歧义检查
    ├─ 不通过 → 检查下一个 prefix
    └─ 通过
         ↓
       计算这个候选的 anchor，检查前缀与拼接切口
         ├─ 不通过 → 检查下一个 prefix
         └─ 通过 → 拼接并返回
```

anchor 是把当前候选覆盖的那段消息重新编码得到的 token 列表，用来核对能否可靠地拼接。即使前面的历史匹配了，也必须经过这一步，才能拼接；它不是失败后寻找的另一份历史。

如果所有候选都不合格，直接返回 rendered。 它在函数开头就已经算好了：

```text
本次请求的全部 messages + tools
             ↓ 套模板、编码
          rendered
```

所以，最后并没有固定的“摘要＋工具结果”策略：

- 当前消息本来包含摘要和工具结果，就一起编码。
- 当前消息没有摘要，这个函数也不会生成摘要。
- 返回的是供后续模型使用的 token ID 列表，不是模型新生成的答案。

**为什么要保留原始 token？** 客户端传回的可见消息可能省略模型的思考，或重新组织工具参数。确认是同一段历史后，复用当时的原始 token，可以避免仅凭可见消息重新编码造成的差异。

**一个完整场景的输入与输出**

沿用 BaseAdapter._translate 的“读取 README 并概括”场景。下面保留它的全部消息和工具定义；为观察返回值，局部验证选用已下载的 `Qwen/Qwen3.6-35B-A3B` tokenizer，未运行模型生成。

**输入：**

```python
translated = [
    {"role": "system", "content": "你是代码助手。"},
    {"role": "user", "content": "读取 README.md 并概括内容。"},
    {
        "role": "assistant",
        "content": "我先读取文件。",
        "tool_calls": [
            {"type": "function", "function": {"name": "read_file", "arguments": {"path": "README.md"}}}
        ]
    },
    {"role": "tool", "content": "# Demo\n这是一个学习项目。"},
    {"role": "user", "content": "请用一句话概括。"}
]
tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取文件",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"]
            }
        }
    }
]
s = Session()  # 本例尚无本地保存的历史前缀，模板附加参数为 {}
# tok：已加载的本地 Qwen tokenizer；实际调用中来自 self.tokenizer
prompt_ids = _session_prompt_ids(translated, tok, tools=tools_schema, session=s)
```

- `translated`、`tools_schema`：当前请求的完整消息与工具定义，分别传入 `messages`、`tools`。
- `tok`：提供聊天模板、编码、解码与特殊 token 信息。
- `s`：本函数读取 `apply_chat_template_kwargs` 和 `prompt_prefixes`；不读取整个轨迹树。

**本例的 Session 信息**

本例 `s = Session()`，`s.prompt_prefixes` 为空。有历史记录时，其中每项是一个 PromptPrefix 实例，保存以下材料：

| 保存字段 | 在本例中的含义 |
| --- | --- |
| `prefix.messages` | 上轮输入消息加上轮助手回复，例如 `translated[:3]` |
| `prefix.tools` | 上轮使用的 `tools_schema` |
| `prefix.turn` | 上轮生成记录，包含真实的 `prompt_ids`、`output_ids`、`finish_reason` 等 |

这些材料在本轮 `_respond` 与 `manager.record_turn` 正常返回后，由 `_run_turn:470–472` 保存；本函数只读取。这里的 `messages` 用来匹配当前历史，`turn` 提供要保留的原始 token，两者并非同一份数据。

**这些候选怎样写入？** 相对旧版 `2f231865`，下面是 `18868a79` 新增在 `_run_turn` 中的保存语句，并非 `_session_prompt_ids` 内部的操作：

```python
s.prompt_prefixes.append(
    PromptPrefix(copy.deepcopy(translated + [reply.manager_message]), copy.deepcopy(tools_schema), turn)
)
```

`PromptPrefix` 的三个位置参数依次是 `messages`、`tools`、`turn`：

- `messages`：本轮输入的全部消息，加上本轮 assistant 回复；保存为下一次比较历史的候选。
- `tools`：本轮的工具定义；后续还要检查工具定义是否一致。
- `turn`：本轮生成记录，提供原始 `prompt_ids` 和 `output_ids` 等数据。

消息与工具定义通过 `deepcopy` 保存独立副本，后续改动原字典不会改写这里的候选；`turn` 在这句中没有复制，仍引用本轮同一个对象。`append` 只追加候选，不在这里筛选是否能复用，也不会当场拼接下一次输入。

本轮保存后，后续同一会话的 `_session_prompt_ids` 才会读取这个列表，按前面的条件逐项检查；全部不合格仍返回普通编码结果。与之相邻的 `manager.record_turn` 把消息和生成记录接入轨迹树，供后续整理样本；这里的列表服务于后续模型输入的准备。

**输出：**

```python
prompt_ids: list[int]  # 本函数返回的模型输入，随后交给 call_sglang_generate
```

| 情形 | 返回的 token ID 列表 |
| --- | --- |
| 没有合格候选；本例的 `s.prompt_prefixes` 为空 | `rendered`，即本次完整消息与工具定义的普通编码结果 |
| 存在通过全部检查的候选 | `turn.prompt_ids + turn.output_ids + rendered[end + 1:]` |

本例走第一条路径。第二条只有在历史候选与模板边界等检查全部通过时才发生。两条路径返回后，都由 `_run_turn:423` 将 `prompt_ids` 交给 `call_sglang_generate`。具体 token 数量与模板参数实验见下方验证记录。

**两处 _render_token_ids 各自做什么**

| 调用位置 | 交给模板的消息 | `add_generation_prompt` | 结果用在哪里 |
| --- | --- | --- | --- |
| 103 行 | 当前全部 `messages` | `True`，使用默认值 | 得到 `rendered`：既是没有合格候选时的完整返回值，也提供接续时的新后缀 |
| 127–129 行 | 当前候选覆盖的 `messages[:depth]` | `False`，明确传入 | 得到 `anchor`：只用于检查历史前缀和定位切口，不直接作为最终返回值 |

两次调用都带上同一份 `tools` 和会话模板参数，并以 `tokenize=True` 得到 token ID。需要展开模板编码本身时，进入 _render_token_ids 卡片，读完返回这里继续。

</details>

<details>
<summary id="card-promptprefix"><code>PromptPrefix</code></summary>

[`slime/agent/adapters/common.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L38-L42)

**使用场合**　`_run_turn` 已得到本轮回复和生成记录，在 `_respond` 与 `manager.record_turn` 正常返回后，把本轮材料保存到当前会话，供后续请求准备模型输入时取用。

**具体内容**　用三个字段保存一份候选：`messages` 是本轮输入历史加本轮 assistant 回复，`tools` 是本轮工具定义，`turn` 是本轮生成记录。`_run_turn` 创建实例并加入 `s.prompt_prefixes`；`_session_prompt_ids` 读取这些实例。

**本场景的输入与输出**

源码中的类只定义三个字段（38–42）：

```python
@dataclasses.dataclass
class PromptPrefix:
    messages: list[dict]
    tools: list[dict] | None
    turn: TurnRecord
```

沿用“读取 README.md 并概括”的场景，观察其中请求读取文件的这一轮：输入只有 system 与 user 消息，模型已返回 `read_file` 工具调用描述。这里只观察保存材料；以下为教学构造，未实际调用模型，具体 token ID 和 logprob 未取得。

**输入（构造前已有的材料）**：

```python
translated = [
    {"role": "system", "content": "你是代码助手。"},
    {"role": "user", "content": "读取 README.md 并概括内容。"},
]
tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取文件",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    }
]

# 已有 reply.manager_message 的值：
{
    "role": "assistant",
    "content": "我先读取文件。",
    "tool_calls": [
        {"type": "function", "function": {"name": "read_file", "arguments": {"path": "README.md"}}}
    ],
}
# turn：本轮已有的 TurnRecord，保存 prompt_ids、output_ids、
# output_log_probs、finish_reason 等字段；此处不重新生成或转换它。
```

**输出（`PromptPrefix(...)` 构造出的实例）**：用 `prefix` 指代新实例，便于展示；源码将它直接交给 `append`，没有这个局部赋值。

```text
prefix → PromptPrefix 实例
         ├─ messages = [上述 system 消息, user 消息, assistant 工具调用消息]
         ├─ tools    = [上述 read_file 工具定义]
         └─ turn     = 本轮已有的 TurnRecord 对象
```

- **`messages` 保存完整历史加回复**：本例有三条消息。这轮保存的材料包含 `read_file` 调用描述，没有 tool 结果消息；保存动作不会执行工具或添加执行结果。
- **消息与工具定义保存副本**：调用方先执行 `copy.deepcopy`，再传给构造器；复制动作不在 `PromptPrefix` 类内部。`tools` 字段也允许为 `None`，保存调用方实际传入的内容。
- **`turn` 保留同一对象**：这里没有复制它。后续检查通过时，读取其中原始 `prompt_ids`、`output_ids` 来准备接续输入。

**调用方的状态变化**：假设本例是会话中第一份候选，执行上面的保存代码后：

```text
s.prompt_prefixes：[] → [prefix]
```

已有其他候选时，追加在它们后面。实例构造得到的是 `PromptPrefix`；外层 `_run_turn` 随后继续返回原先取得的 HTTP `response`。

后续请求在 _session_prompt_ids 中检查这些候选，再决定复用 token 或返回普通编码。本卡保存对象的含义与构造结果，检查和拼接规则继续由该函数卡片解释。

读完回到 _run_turn 的新版保存入口，继续看保存候选后如何返回本轮响应。

</details>

<details>
<summary id="card-_render_token_ids"><code>_render_token_ids</code></summary>

[`slime/agent/adapters/common.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L73-L90)

**使用场合**　`BaseAdapter._run_turn` 已通过 `_translate` 得到消息历史与工具定义，当前先进入 _session_prompt_ids，由它调用本函数进行普通模板编码。它是 `common.py` 中的模块函数；当前场景先以 `rendered` 接住结果，再由上层决定最终的 `prompt_ids`。

**具体内容**　`translated` 作为 `messages`、`tok` 作为 `tokenizer`、`tools_schema` 作为 `tools` 传入。内部以 `tokenize=True` 调用 `apply_chat_template`，默认传递 `add_generation_prompt=True`，同时将会话的 `apply_chat_template_kwargs` 展开交给模板；取得结果后，若包含 `input_ids` 字段便取出该字段，否则使用原结果，最后统一转为列表返回。

**本场景的输入与输出**

沿用 BaseAdapter._translate 的教学缩减场景：工具已经返回文件内容，现在将消息历史和可用工具定义交给模型继续概括。以下直接接住该记录的两份输出；原请求由 `AnthropicAdapter._translate` 具体转换。

输入：

```python
translated = [
    {"role": "system", "content": "你是代码助手。"},
    {"role": "user", "content": "读取 README.md 并概括内容。"},
    {
        "role": "assistant",
        "content": "我先读取文件。",
        "tool_calls": [
            {"type": "function", "function": {"name": "read_file", "arguments": {"path": "README.md"}}}
        ]
    },
    {"role": "tool", "content": "# Demo\n这是一个学习项目。"},
    {"role": "user", "content": "请用一句话概括。"}
]
tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取文件",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"]
            }
        }
    }
]
tok = self.tokenizer  # 调用方使用的模型 tokenizer，具体实例尚未核对
add_generation_prompt = True
apply_chat_template_kwargs = {}  # 本例没有额外模板选项；实际由 session 传入
```

输出约定（具体值取决于模型 tokenizer 与模板参数）：

```python
rendered: list[int]  # 当前调用处对本函数返回列表的命名
```

本函数只返回一份 token ID 列表。当前先返回 `_session_prompt_ids:103`；后者确定最终的 `prompt_ids`，再由 `_run_turn:423` 交给 `call_sglang_generate`。本轮用已下载的 Qwen tokenizer 对相同场景做了局部验证，普通编码结果为 337 个 token，详见 _session_prompt_ids 的输入输出；这不代表已核对线上服务实际加载的 tokenizer。

`add_generation_prompt=True` 请求模板为下一条助手回复准备开头，具体效果由模板决定。`_session_prompt_ids` 检查历史前缀时还会以 `add_generation_prompt=False` 调用本函数，此时不额外请求下一条助手回复的开头。本函数始终只负责渲染与编码，不选择历史前缀。其中“套模板与编码”的简短记录见 PreTrainedTokenizerBase.apply_chat_template。

**编码函数自身的分支：统一返回形态**

上层的“选哪份历史、在哪里拼接”见 _session_prompt_ids 的分支图。本函数的 `73–90` 行只负责传递模板参数、编码，再将结果统一成列表：

```text
messages + tools + 模板参数
            ↓
tokenizer.apply_chat_template(..., tokenize=True) → enc
            ↓
enc 可取项，而且包含 "input_ids"？                  89 行
├─ 是 → ids = enc["input_ids"]   从结构化结果中取出 ID
└─ 否 → ids = enc                直接使用返回的 ID 序列
            ↓
return list(ids)                                    90 行
```

这两个分支处理的是 tokenizer 返回值的形态，最后都交出 `list[int]`。`add_generation_prompt=True / False` 则是传给模板的参数，决定是否请求补上下一条助手回复的开头；两种参数都会编码。当前上层两处调用怎样取值，见 ①完整编码与⑤前缀编码。

</details>

<details>
<summary id="card-pretrainedtokenizerbase-apply_chat_template"><code>PreTrainedTokenizerBase.apply_chat_template</code></summary>

[`src/transformers/tokenization_utils_base.py`](https://github.com/huggingface/transformers/blob/v4.57.1/src/transformers/tokenization_utils_base.py#L1546-L1721)

**使用场合**　`_translate` 已整理好消息历史和工具定义，`_render_token_ids` 调用本方法，把它们准备成模型输入。

**具体内容**　`messages` 接住 `translated`，包括系统指令、普通消息、历史工具调用和结果；`tools` 接住 `tools_schema`，描述可用工具。方法按 tokenizer 的聊天模板组织这些内容，再因 `tokenize=True` 编码成 token ID；`add_generation_prompt=True` 请求模板准备下一条助手消息的开头，具体效果由模板决定。

**本场景的输入与输出**

沿用 BaseAdapter._translate 的场景：文件已经读取，消息历史与工具定义已转换好，现在准备让模型继续概括。下面直接接住它的两份输出，保留真实调用中的工具信息和 `tokenize=True`。

输入：

```python
messages = [
    {"role": "system", "content": "你是代码助手。"},
    {"role": "user", "content": "读取 README.md 并概括内容。"},
    {
        "role": "assistant",
        "content": "我先读取文件。",
        "tool_calls": [
            {"type": "function", "function": {"name": "read_file", "arguments": {"path": "README.md"}}}
        ]
    },
    {"role": "tool", "content": "# Demo\n这是一个学习项目。"},
    {"role": "user", "content": "请用一句话概括。"}
]
tools = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取文件",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"]
            }
        }
    }
]
tokenize = True
add_generation_prompt = True
```

输出约定（当前参考版本、单组对话、默认不返回张量或字典）：

```python
enc: list[int]  # 消息与工具信息按模板组织、编码后的 token ID
```

这是已核对的返回类型，具体整数值尚未取得：需要确定实际模型的 tokenizer、词表与模板后才能运行填写。`enc` 交回 `_render_token_ids` 统一为列表，随后由 `_run_turn` 用 `prompt_ids` 接住；此处不以另一个模板或 `tokenize=False` 的字符串代替当前输出。

</details>

<details>
<summary id="card-call_sglang_generate"><code>call_sglang_generate</code></summary>

[`slime/agent/adapters/common.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L524-L700)

**使用场合**　`_run_turn` 已取得 `_session_prompt_ids` 返回的 `prompt_ids`，需要向模型服务请求本轮生成，并取得结果供后续解码与记录。

**具体内容**　将 `prompt_ids` 放入请求的 `input_ids`，将会话默认值、请求参数和剩余上下文预算整理成 `sampling_params`，通过 HTTP POST 请求 SGLang。每次响应先校验，再把生成编号、对应 logprob 和附加资料累计到 `captured`；符合中断续生成条件时继续请求，收束时连同原输入编号构成一份 `TurnRecord`。下面仍用同一组数值展示正常路径，再补充续生成分支。

**本场景的输入与输出**

仍沿用上一步的场景：读 README 后请模型继续概括。为看清本函数里的数据变化，本例**假定**上一步返回 `[101, 102, 103]`，模型服务返回 `[701, 702]`。这些是教学占位编号，不是实际 tokenizer 对 README 场景的编码，也不指定它们解码成哪句话。下面的正常返回路径及续生成例子已用当前原函数配合本地 HTTP 测试服务核对；没有运行真实模型。

**① 输入：调用这个函数时带进来什么。**

```python
prompt_ids = [101, 102, 103]  # 假定为 _session_prompt_ids 的输出
s = Session(
    sampling_defaults={"max_new_tokens": 8, "temperature": 0.7},
    max_context_tokens=6,
)
body = {  # 当前请求的生成参数节选；原请求还保留上游的 system/messages/tools
    "max_tokens": 5,
    "temperature": 0.2,
}
sid = "demo-session"

# self 沿用当前 AnthropicAdapter，列出影响本例请求的配置；日志配置省略。
self.sglang_url = "http://127.0.0.1:30000"  # 示例地址，验证时替换为本地 HTTP 测试服务地址
self.max_token_keys = ("max_tokens",)
self.stop_keys = ("stop_sequences",)
self.rollout_args = SimpleNamespace(partial_rollout=False)  # 本例的最小配置对象
```

调用处的 `s / self / sid` 分别对应函数内的 `session / adapter / session_id`。

本例未开启 score centering、路由重放或推测解码，也未另设服务端上下文上限；这些缺省项采用源码的默认分支。`SimpleNamespace` 仅用于构造这组教学配置。

本例的参数变化可以直接算出来：

```text
最多生成多少：会话默认 8，当前请求 5 → 先取 min(8, 5) = 5
上下文还剩多少：上限 6，输入有 3 个 token → 剩余 3
最终生成上限：min(5, 3) = 3
温度：会话默认 0.7，被当前请求的 0.2 覆盖
```

**② 函数内部发出的请求：这些输入怎样变成 HTTP 数据。**

```text
POST http://127.0.0.1:30000/generate
X-SMG-Routing-Key: demo-session
```

请求 JSON：

```json
{
  "rid": "00000000000000000000000000000001",
  "input_ids": [101, 102, 103],
  "sampling_params": {
    "skip_special_tokens": false,
    "spaces_between_special_tokens": false,
    "no_stop_trim": true,
    "max_new_tokens": 3,
    "temperature": 0.2
  },
  "return_logprob": true
}
```

这里的 `rid` 在真实代码中由 `uuid.uuid4().hex` 生成，保存本例记录时将随机值规范为固定序号，便于对照。`input_ids` 原样接住输入编号；`sampling_params` 是刚才算出的设置；`return_logprob: true` 要求响应带回生成 token 的 logprob。客户端另设 `ClientTimeout(total=None, sock_read=900)`，这项等待设置不放进请求 JSON。

**③ 模拟服务响应：函数拿到了什么。**

下面是替身返回的 JSON，采用仓库测试服务的字段形状；只展示本函数读取的字段。`data = await r.json(content_type=None)` 接住它：

```json
{
  "meta_info": {
    "output_token_logprobs": [
      [-0.2, 701],
      [-0.5, 702]
    ],
    "finish_reason": {
      "type": "stop"
    }
  }
}
```

每一项的第一个值是 logprob，第二个值是 token 编号。以下节选只展示取值；新版还会校验字段存在、数量、编号和数值合法性，检查通过后才累计：

```python
meta = data.get("meta_info") or {}
output_token_logprobs = meta.get("output_token_logprobs") or []
output_ids = [x[1] for x in output_token_logprobs]             # [701, 702]
output_log_probs = [float(x[0]) for x in output_token_logprobs] # [-0.2, -0.5]
finish = (meta.get("finish_reason") or {}).get("type", "stop") or "stop"  # "stop"
```

于是 `701` 对应 `-0.2`，`702` 对应 `-0.5`；取编号与取 logprob 时都保留同一顺序。

**这里记录的是实际生成 token 的对数概率（logprob）。** 第一个生成位置输出 `701`，保存它的 `-0.2`；第二个生成位置输出 `702`，保存它的 `-0.5`。这两个数属于前后两个生成位置，不是同一个位置的两个候选 token 的概率。`output_log_probs` 不保存每个生成位置整个词表的概率分布；`-0.2` 和 `-0.5` 也不是普通概率值。新版可选的 `replay` 能另外携带 top-p 候选编号、相关概率或 top-k 概率等资料，不能再把“只保存生成 token 的 logprob”当成整个 `TurnRecord` 的全部内容。

**④ 输出：本函数返回什么对象。**

```python
TurnRecord(
    prompt_ids=[101, 102, 103],  # 原输入编号保留下来
    output_ids=[701, 702],      # 从响应中提取的新生成编号
    finish_reason="stop",
    output_log_probs=[-0.2, -0.5],
    ill_formed=False,          # TurnRecord 定义中的默认值
    replay=None,              # 本例没有请求或返回训练重放资料
    weight_versions=[],       # 本例响应没有 weight_version
    spec_info=Sample.SpecInfo(),
    prefix_cache_info=Sample.PrefixCacheInfo(),
)
```

调用处的 `turn` 接住这个对象。虽然允许最多生成 3 个 token，本次模拟响应在生成 2 个后以 `stop` 结束；上限并不要求一定生成满。后续 `_run_turn` 使用 `turn.output_ids` 解码，`turn.prompt_ids` 则保留这一轮原本送入模型的内容。

本例两个统计对象的字段均为 `0`：响应未提供缓存统计，配置也未开启推测解码。这是此处教学响应的结果，不代表真实服务的统计值总是零。

**⑤ 新增分支：中断后怎样继续同一轮。**

`captured = Sample(tokens=list(prompt_ids))` 是本次函数调用的临时累计容器，最初只有原输入，`response_length=0`。它与 `_session_prompt_ids` 读取的跨轮历史用途不同；最终返回的仍是 `TurnRecord`。

```text
发送 /generate 请求
    ↓
校验返回的数据 → 追加到 captured → 查看结束原因
    ├─ 不是 abort → 结束累计，打包 TurnRecord
    └─ 是 abort
         ├─ 未开启 partial_rollout → 打包，保留 abort
         └─ 已开启 partial_rollout
              ├─ 本轮额度已用完 → 改为 length，打包
              └─ 还有额度 → 用“原输入 + 已生成部分”再发请求
                            只申请剩余额度，每次生成新的 rid
```

保持上述输入与总额度 `3`，只把 `partial_rollout` 改为 `True`，并让测试服务分两次返回：

| 交接 | 输入或返回的数据 | 本地累计结果 |
| --- | --- | --- |
| 第一次请求 | `input_ids=[101,102,103]`，最多生成 `3` 个 | 初始 `captured.tokens=[101,102,103]` |
| 第一次返回 | `[701]`，logprob `[-0.2]`，结束原因 `abort` | `captured.tokens=[101,102,103,701]`，已生成 `1` 个 |
| 第二次请求 | `input_ids=[101,102,103,701]`，最多再生成 `2` 个 | 原输入和已生成部分一起作为续生成条件 |
| 第二次返回 | `[702]`，logprob `[-0.5]`，结束原因 `stop` | 累计输出 `[701,702]`，最终返回与上面的正常例子相同的 `TurnRecord` |

这里的 `abort` 是有效响应体内的结束原因。HTTP 错误或响应校验失败会抛出异常，不会按这个分支自动重试。若有效上下文已耗尽，函数在发请求前直接返回空输出、结束原因 `length`。

需要继续细读时，可从 `574–588` 的 **`captured → payload`** 开始：看清最初放入什么、每次发出什么。再接 `609–663` 的请求与追加、`664–677` 的继续条件、`687–700` 的最终切片。`537–568` 的配置和额度先保留上面的输入输出关系，遇到相应疑问再下钻。

</details>

<details>
<summary id="card-trace_span"><code>trace_span</code></summary>

[`slime/observability/trace_utils.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L345-L425)

**使用场合**　`_run_turn` 执行消息转换、输入编码和模型生成时，用 `trace_span` 标记这些阶段。阅读时回头解释这个包装；实际执行时，记录从进入相应 `with` 块就开始。

**具体内容**　接收要写入的追踪目标 `target`、阶段名 `name`、可选属性 `attrs` 和异常详情开关 `record_error`。进入时追加开始事件，退出时追加结束事件，并维护嵌套阶段的父子关系。本场景的事件保存在 `s.trace.carrier["events"]`。

**本场景的输入与输出**

**① 输入：给哪份记录、哪个阶段添加追踪。**

`s` 是当前会话的 `Session`；它的 `trace` 字段保存一个 `TraceHandle` 对象。这个对象指向 `carrier` 字典，字典里的 `events` 是保存事件的列表。图中只列本轮需要的字段：

```text
s                                      # Session 对象
└─ trace                               # TraceHandle 对象
   └─ carrier                          # dict：一份追踪的数据
      ├─ trace_id = "demo-trace"        # 这份追踪的标识
      └─ events = []                   # list：每个元素是一条事件 dict
```

因此，`s.trace.carrier["events"]` 就是沿这条路径取到**那个待追加的列表**。`carrier` 是字段名；在当前场景，它保存的是本地 Python 字典。图中使用新建追踪的局部示例，真实会话的列表可能已有其他事件；本函数继续追加，不清空原记录。

可以把这套功能理解为结构化的执行日志。本场景的 `TraceHandle` 已保存在 `s.trace`，`trace_span` 使用它向 `carrier["events"]` 追加事件。`trace_id` 标记事件属于哪份追踪，实际写入位置由对象中的 `carrier` 引用提供；`span_id` 则配对某一段执行的开始与结束。当前记录先保存在内存列表中，打印或导出由后续机制处理。

| 输入 | 本场景的值与作用 |
| --- | --- |
| `target` | `s.trace`，告诉函数事件写到哪份追踪记录 |
| `name` | `"agent_model_turn"`，标识被观察的业务阶段 |
| `attrs` | 未传入，默认 `None`；本次外层调用没有额外属性 |
| `record_error` | `False`，不自动把异常类型和消息加入结束事件；异常仍继续抛出 |

**② 处理与输出：同一段执行怎样留下开始和结束。**

沿用上面的局部输入，初始列表是 `[]`。先把当前外层 span 的三段处理与源码对应起来；块内的其他 span 可以另行追加事件，此处暂不展开。

| 时机 | 本函数中的实际位置 | 当前这段追踪发生什么 |
| --- | --- | --- |
| **进入 `with`** | `trace_span:362–384`，调用 `_append_event(..., kind="span_start", ...)` | 取得时间、分配本次编号，向原列表追加开始事件 |
| **执行 `with` 主体** | `trace_span:398`，`yield span_context` | 本函数暂停，由调用处执行转换、编码和模型请求 |
| **正常离开 `with`** | `trace_span:412–425`，调用 `_record_span_end(...)` 并恢复上下文 | 沿用本次编号追加结束事件，完成当前追踪 |

因此，输出首先表现为原列表新增了记录。下面只展示本次外层 `agent_model_turn` 的两条事件，内层事件及公共元数据暂时省略；编号 `A` 和时间 `10.0 / 12.0` 是教学替换值：

```python
[
    {"type": "span_start", "name": "agent_model_turn", "span_id": "A", "ts": 10.0},
    {"type": "span_end",   "name": "agent_model_turn", "span_id": "A", "ts": 12.0},
]
```

- `type` 区分开始与结束，`name` 标出阶段名称。
- 同一个阶段可以执行多次，`span_id` 用来区分具体哪一次，并把它的开始和结束配对。
- `ts` 是时间戳，后续可以据两者之差计算耗时。

实际写入最终落到 `_append_event` 的这一句：

```python
handle.carrier["events"].append(event)
```

当前外层场景的 `handle` 就是传入的 `s.trace`，`event` 是刚组好的事件字典。这句位于 `_append_event:612`；该辅助函数承担具体写入，`trace_span` 负责安排开始和结束时机。

| 分清三种结果 | 本场景中对应什么 |
| --- | --- |
| **函数调用的返回值** | 上下文管理器，供 `with` 使用 |
| **对原对象的修改** | `s.trace.carrier["events"]` 增加事件；这才是要观察的数据变化 |
| **块内的业务结果** | `prompt_ids`、`turn` 仍由各业务函数产生，不是 `trace_span` 的返回值 |

**③ 本轮需要读到哪一层。**

本轮读清三件事即可：**记录写到哪里、进入与退出分别追加什么、函数返回值与原对象变化有什么区别**。父子阶段先知道用途，具体实现按需继续。

</details>

<details>
<summary id="card-pretrainedtokenizerbase-decode"><code>PreTrainedTokenizerBase.decode</code></summary>

[`src/transformers/tokenization_utils_base.py`](https://github.com/huggingface/transformers/blob/v4.57.1/src/transformers/tokenization_utils_base.py#L3894-L3929)

**使用场合**　`_run_turn` 已拿到模型生成的 `turn.output_ids`，需要得到文本，供后续 `parse_model_output` 解析。

**具体内容**　使用当前 tokenizer 将生成的 token 编号序列解码为字符串，由 `raw_output` 接住。调用中的 `skip_special_tokens=False` 要求保留特殊 token。

**本场景的输入与输出**

仍沿用上一份生成记录中“读 README 后请模型继续概括”的场景。本轮已找到本地 `Qwen/Qwen3.6-35B-A3B` tokenizer，下面用真实编解码结果替换此前的占位编号。

为了单独观察 `decode`，先用同一 tokenizer 编码演示句“这是一个学习项目。”，再附上结束 token，得到下面的输入。**句子是教学构造，编号和解码结果是本地实际运行所得；没有运行模型生成。** 上一份生成记录中的 `[701, 702]` 仍是其独立结构示例的占位值。

输入：

```python
token_ids = [109455, 96472, 96618, 1710, 248046]  # 在调用处作为 turn.output_ids
skip_special_tokens = False
```

输出（`raw_output` 的实际字符串）：

```text
这是一个学习项目。<|im_end|>
```

末尾的 `248046` 对应特殊 token `<|im_end|>`。同一组编号只改变解码参数，结果如下：

| 调用参数 | 实际返回的字符串 |
| --- | --- |
| `skip_special_tokens=False`（Slime 当前调用） | `这是一个学习项目。<|im_end|>` |
| `skip_special_tokens=True`（对照观察） | `这是一个学习项目。` |

本次调用只读取 `turn.output_ids`，不需要 `output_log_probs` 参与解码。编号的含义由具体 tokenizer 决定，不能把本例编号直接套到其他词表上。

若 `turn.output_ids` 为空，调用方直接设置 `raw_output = ""`，不调用 `decode`。得到的文本接着交给 `parse_model_output`；解析内部留待下一处阅读。

</details>

<details>
<summary id="card-parse_model_output"><code>parse_model_output</code></summary>

[`slime/agent/parsing.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/parsing.py#L25-L56)

**使用场合**　`_run_turn` 已把本轮生成的 token ID 解码成 `raw_output`，需要区分其中的思考文本、正文与工具调用，供下一步 `_build_reply` 组织响应。

**具体内容**　先按 `reasoning_parser_name` 分离思考文本，再将剩余文本交给 `parse_tool_uses`，结合 `tools_schema` 和 `tool_parser_name` 提取工具名称与参数。最后返回 `ParsedModelOutput`，包含 `reasoning`、`text`、`tool_uses` 和 `ill_formed` 四项。

**本场景的输入与输出**

沿用“读取 README.md 并概括”的任务，以及上一步的本地 Qwen tokenizer。为看清工具调用分支，下面观察这个任务**尚需读取文件的一轮**；末尾再接回上一步已有的纯文本输出。

**① 输入：一段原始文本、工具定义、两个解析器名称。**

```python
raw_output = """<think>需要先读取 README.md。</think>
我先读取文件。
<tool_call>
<function=read_file>
<parameter=path>README.md</parameter>
</function>
</tool_call><|im_end|>"""

tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取文件",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    }
]
tool_parser_name = "qwen3_coder"
reasoning_parser_name = "qwen3"
```

| 输入 | 在本例中的作用 |
| --- | --- |
| `raw_output` | 提供实际要拆分的内容；此时标签和参数都还在一个字符串中 |
| `reasoning_parser_name` | 选择识别 `<think>…</think>` 等思考边界的规则 |
| `tool_parser_name` | 选择识别 `<tool_call>`、`<function=…>`、`<parameter=…>` 的规则 |
| `tools_schema` | 提供工具定义；本例让解析器知道 `read_file` 的 `path` 参数是字符串 |

**② 先分离思考文本，剩余内容继续往下传。**

`parsing.py:38–48` 先令 `reasoning = ""`、`body_text = raw_output`，再调用 SGLang 的 `ReasoningParser(...).parse_non_stream(raw_output)`。本例得到：

```python
reasoning = "需要先读取 README.md。"
body_text = """
我先读取文件。
<tool_call>
<function=read_file>
<parameter=path>README.md</parameter>
</function>
</tool_call><|im_end|>"""
```

`body_text` 开头保留换行；其中仍有正文和工具调用。接下来的工具解析处理这个剩余字符串，不再处理已经分离出的 `reasoning`。

**③ 再提取工具调用：先得到 JSON 参数字符串，再转成字典。**

`parsing.py:50` 调用同文件的 `parse_tool_uses`。其 `:67–76` 将 `tools_schema` 包装成 SGLang 的 `Tool` / `Function` 对象，并选择 `FunctionCallParser(..., tool_call_parser="qwen3_coder")`。检测到 `<tool_call>` 后，解析器在本例交出：

```python
body_text = "\n我先读取文件。\n"
calls = [
    ToolCallItem(
        tool_index=0,
        name="read_file",
        parameters='{"path": "README.md"}',
    )
]
```

这里的 `parameters` 仍是 **JSON 字符串**。Slime 随后执行 `json.loads(c.parameters or "{}")`，再整理为自己的结构（`:79–85`）：

```python
args = {"path": "README.md"}
tool_uses = [
    {"name": "read_file", "input": {"path": "README.md"}}
]
ill_formed = False
```

这一步的 `input` 是准备传给工具的参数；这里还没有文件内容，也没有工具执行结果。SGLang 中间结果的 `tool_index` 不会写入这个 `tool_uses`。

**④ 返回：将三类内容和状态装进同一个对象。**

`parsing.py:51–56` 对剩余正文调用 `.strip()` 去除两端空白，并返回：

```python
ParsedModelOutput(
    reasoning="需要先读取 README.md。",
    text="我先读取文件。",
    tool_uses=[
        {"name": "read_file", "input": {"path": "README.md"}}
    ],
    ill_formed=False,
)
```

这就是本函数完整的返回值。`reasoning`、`text` 和 `tool_uses` 可以同时非空；它们还没有包装成 Anthropic 或 OpenAI 的协议消息，调用方下一步把 `parsed` 交给 `_build_reply`。

`ill_formed=False` 表示本路径没有触发对应的解析错误标记，不代表工具已经执行成功，也不保证通过了完整 JSON Schema 校验。当前代码在工具参数无法 `json.loads` 时保留 `{"_raw_arguments": ...}` 并设为 `True`。

**⑤ 接回上一步：原始输出只有正文时，另外两项为空。**

保持同一份工具定义和解析器名称，只把输入换成上一步实际解码得到的字符串：

```python
raw_output = "这是一个学习项目。<|im_end|>"
```

本次局部运行得到：

```python
ParsedModelOutput(
    reasoning="",
    text="这是一个学习项目。<|im_end|>",
    tool_uses=[],
    ill_formed=False,
)
```

即使传入了 `tools_schema`，原文没有工具调用，也不会凭空产生 `tool_uses`。这里的 `<|im_end|>` 仍保留在正文中：本函数不会统一删除所有特殊标记，`.strip()` 只去两端空白。上面的工具分支中，Qwen 工具解析器取第一个 `<tool_call>` 前的文字作为正文，不能据那个例子推断纯文本分支也会删掉结束标记。

</details>

<details>
<summary id="card-baseadapter-_build_reply"><code>BaseAdapter._build_reply</code></summary>

[`slime/agent/adapters/common.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L258-L260)

**使用场合**　`_run_turn` 已完成本轮模型生成、解码和解析，现在要把 `parsed` 整理成协议回复材料和内部记录用的消息。当前 `self` 是 `AnthropicAdapter`，执行的是它覆盖的 `_build_reply`；基类只声明接口。

**具体内容**　读取 `parsed.reasoning`、`parsed.text`、`parsed.tool_uses` 和 `raw_finish`，构造 `Reply(manager_message, finish_reason, wire)`。本例的 `wire` 是 Anthropic 内容块与停止原因组成的二元组；`manager_message` 是统一格式的 assistant 消息。`translated` 和 `tools_schema` 随共同接口传入，但本实现没有读取它们。

**本场景的输入与输出**

以下是构造输入的局部运行结果。没有运行模型或执行文件工具；工具调用 ID 由源码中的随机函数实际生成，每次运行会不同。

**① 输入：保留调用处传入的四项数据。**

```python
parsed = ParsedModelOutput(
    reasoning="需要先读取 README.md。",
    text="我先读取文件。",
    tool_uses=[
        {"name": "read_file", "input": {"path": "README.md"}}
    ],
    ill_formed=False,
)
raw_finish = "stop"

# 本轮尚未执行读取；这里只保留系统指令和用户请求。
translated = [
    {"role": "system", "content": "你是代码助手。"},
    {"role": "user", "content": "读取 README.md 并概括内容。"},
]
tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取文件",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    }
]
```

`translated` 和 `tools_schema` 在这份实现中不参与组装。`parsed.ill_formed` 也不写入 `Reply`，调用者稍后在 `common.py:433` 将它写回 `TurnRecord`。

**② 内部先组装内容，再包装成 `Reply`。**

`AnthropicAdapter._build_reply` 的实际函数体只有下面这段：

```python
blocks, stop_reason, manager_message = _build_reply_parts(parsed, raw_finish)
return Reply(
    manager_message=manager_message,
    finish_reason=manager_finish_reason(parsed.tool_uses, raw_finish),
    wire=(blocks, stop_reason),
)
```

其中 `_build_reply_parts`（`anthropic.py:170–209`）对同一份内容分别组装两种格式：

| 输入内容 | 协议内容 `blocks` | 内部消息 `manager_message` |
| --- | --- | --- |
| `parsed.reasoning` | `{"type": "thinking", "thinking": ...}` | `reasoning_content` 字段 |
| `parsed.text` | `{"type": "text", "text": ...}` | `content` 字段 |
| `parsed.tool_uses` 中的每项 | `type: "tool_use"`，保留 `name`、`input`，新增随机 `id` | `tool_calls` 列表，工具名放入 `function.name`，参数放入 `function.arguments` |

思考文本和正文非空时才添加对应内容块；内部消息始终有 `role: "assistant"` 和 `content`。本例三类内容都存在，所以 `blocks` 按思考、正文、工具调用的顺序放入三项。

**③ 输出：完整的 `Reply`，包含三个字段。**

```python
reply = Reply(
    manager_message={
        "role": "assistant",
        "content": "我先读取文件。",
        "reasoning_content": "需要先读取 README.md。",
        "tool_calls": [
            {
                "type": "function",
                "function": {
                    "name": "read_file",
                    "arguments": {"path": "README.md"},
                },
            }
        ],
    },
    finish_reason="tool_calls",
    wire=(
        [
            {"type": "thinking", "thinking": "需要先读取 README.md。"},
            {"type": "text", "text": "我先读取文件。"},
            {
                "type": "tool_use",
                "id": "toolu_1b7e0addea0582cf",
                "name": "read_file",
                "input": {"path": "README.md"},
            },
        ],
        "tool_use",
    ),
)
```

`reply.wire` 当前是 `(blocks, stop_reason)`，还不是完整的 HTTP 响应 JSON。后面的 `_respond` 才根据流式模式继续封装。`reply.manager_message` 随后作为 `response_message` 传入 `manager.record_turn`，具体记录过程留到对应函数展开。新版调用方还在 `common.py:470–472` 将它与 `translated` 一起复制进 `s.prompt_prefixes`，供后续输入接续；这是调用方新增的用途，本函数仍返回相同的三个字段。

工具调用 ID 只放进协议内容；内部 `tool_calls` 没有这个 ID，`arguments` 保持字典。这样，CLI 后续把这条 assistant 消息作为历史传回时，经 `_translate` 转换出的工具调用可以与内部保存的表示按字典内容匹配。

本例同时出现三个名称：`raw_finish="stop"` 是模型生成端的结束原因；协议的 `stop_reason="tool_use"` 表示回复中有工具调用；`reply.finish_reason="tool_calls"` 使用内部命名。它们描述同一轮的不同接口，不是三次生成。

**④ 对照：没有工具调用时怎样返回？**

如果改用上一张卡片的纯文本输出，其他参数保持不变：

```python
parsed = ParsedModelOutput(
    reasoning="",
    text="这是一个学习项目。<|im_end|>",
    tool_uses=[],
    ill_formed=False,
)
```

完整返回值为：

```python
reply = Reply(
    manager_message={"role": "assistant", "content": "这是一个学习项目。<|im_end|>"},
    finish_reason="stop",
    wire=([{"type": "text", "text": "这是一个学习项目。<|im_end|>"}], "end_turn"),
)
```

这里继续保留 `parsed.text` 中的结束标记，组装阶段没有额外清洗正文。

停止原因的规则可以单独对照：

| 条件 | `wire` 中的 `stop_reason` | `reply.finish_reason` |
| --- | --- | --- |
| 有工具调用，包括 `raw_finish="length"` 时 | `"tool_use"` | `"tool_calls"` |
| 无工具调用，`raw_finish="length"` | `"max_tokens"` | `"length"` |
| 无工具调用，`raw_finish="stop"` | `"end_turn"` | `"stop"` |
| 无工具调用，其他结束原因 | `"end_turn"` | 保留 `raw_finish`，为空时用 `"stop"` |

若思考、正文和工具调用都为空，`blocks` 会补一个 `{"type": "text", "text": ""}`；内部消息仍为 `{"role": "assistant", "content": ""}`。

</details>

<details>
<summary id="card-baseadapter-_respond"><code>BaseAdapter._respond</code></summary>

[`slime/agent/adapters/common.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L262-L271)

**使用场合**　CLI 向 Adapter 发出 `POST /v1/messages`；`_run_turn` 已完成模型生成、解析和 `_build_reply`，现在要回应这次请求。

**具体内容**　从 `reply.wire` 取出内容块和停止原因，根据 `stream` 选择普通 JSON 或 SSE，返回对应的 aiohttp 响应对象。两条路径都不读取 `reply.manager_message` 或 `reply.finish_reason`。

**本场景的输入与输出**

沿用 BaseAdapter._build_reply 的完整返回值：这轮已经生成思考文本、正文和读取 `README.md` 的工具调用。下面先观察普通 JSON，再对照流式发送同一份内容。

**输入。** `request` 是这次 POST 的 `web.Request`，普通例子的请求头为 `Accept: application/json`。其余实参如下；这里只展开 `reply.wire`，完整 `Reply` 在页末。

```python
body = {"model": "slime-actor", "stream": False}
in_tok = 100
out_tok = 40
stream = False

# reply.wire 的值（其余字段见完整输入）：
(
    [
        {"type": "thinking", "thinking": "需要先读取 README.md。"},
        {"type": "text", "text": "我先读取文件。"},
        {"type": "tool_use", "id": "toolu_1b7e0addea0582cf", "name": "read_file", "input": {"path": "README.md"}},
    ],
    "tool_use",
)
```

`100/40` 是原局部实验的构造计数，不是 tokenizer 实测值。`_respond` 接收这两个数量，不接收 `prompt_ids` 或整个 `turn`。

**输出：`response` 是什么？** `response` 是 `_run_turn` 中接住 `_respond` 返回值的变量。本例普通分支中，它是一个 `aiohttp.web.Response` 对象，保存这次 HTTP 回复的**状态码、响应头和响应正文**；模型文字和工具调用位于正文 JSON 的 `content` 中。大写 `Response` 是类名，小写 `response` 是这次返回对象的变量名。

**输入里的数据，哪些保留到了输出？** 下面对应普通分支；右侧字段都在 `json.loads(response.text)` 得到的响应正文字典里。

| 输入中使用的值 | 响应正文中的字段 | 本例输出 |
| --- | --- | --- |
| `body.get("model", "slime-actor")` | `model` | `"slime-actor"` |
| `reply.wire[0]` | `content` | 上述思考、正文和工具调用三个内容块 |
| `reply.wire[1]` | `stop_reason` | `"tool_use"` |
| `in_tok` | `usage.input_tokens` | `100` |
| `out_tok` | `usage.output_tokens` | `40` |

**`response` 大概长什么样？** 下面是普通分支的结构示意，不是对象的实际打印结果。`body` 实际保存 bytes，这里将其中的 JSON 解码展开，省略消息 ID、角色等字段；沿用上方同一份内容和构造计数。

```text
response：web.Response
├─ status：200
├─ headers：{"Content-Type": "application/json; charset=utf-8"}
└─ body：JSON 编码后的 bytes，解码后主要内容为：
   {
     "model": "slime-actor",
     "content": [
       {"type": "thinking", "thinking": "需要先读取 README.md。"},
       {"type": "text", "text": "我先读取文件。"},
       {"type": "tool_use", "id": "toolu_1b7e0addea0582cf", "name": "read_file", "input": {"path": "README.md"}}
     ],
     "stop_reason": "tool_use",
     "usage": {"input_tokens": 100, "output_tokens": 40}
   }
```

当前可以先理解到：**把已有的回复内容、停止原因和用量组织成客户端能读取的 HTTP 响应。** 认出这三类信息，并知道普通分支的 `response` 会返回给 aiohttp 发送，就能接回调用方。完整协议字段、编码细节和 SSE 事件顺序可以在修改响应或排查客户端问题时再查对应子卡；这次示意只代表普通 JSON 分支。

这里的输入 `body` 是 CLI 发来的请求字典，输出的 `response.body` 是新组装的响应正文字节。普通分支从 `body` 只取模型名，原请求的 `messages`、`tools` 等字段不会整体复制到响应。`stream` 用来选择分支；`request` 在普通分支不读取，流式分支用它准备响应连接。它们不作为同名的正文字段返回。

响应还补入新生成的 `id`，以及 `type="message"`、`role="assistant"`、`stop_sequence=None`。流式分支把内容和计数放进 SSE 事件；本版本的流式 `model` 固定为 `"slime-actor"`，具体字段位置见 _render_stream。

以下对照两条分支的返回值与发送状态：

| 本次模式 | 返回对象 | 对应内容与返回时的状态 |
| --- | --- | --- |
| `stream=False` | `web.Response` | 状态 `200`，JSON UTF-8；正文 `content` 保留上述三块，`stop_reason="tool_use"`，`model="slime-actor"`，`usage` 为 `100/40`；此时尚未发送 |
| 对照：改为 `stream=True` | `web.StreamResponse` | 状态 `200`，`text/event-stream`；同样的三块内容及停止原因、计数已经按 SSE 事件写出 |

**内部导航。** 每次只走普通或流式中的一条分支；需要看实现时打开树下的对应记录。

```text
_respond
│
├─ 从 reply.wire 取出内容块和停止原因
│
├─ 普通响应：stream=False
│  ├─ _render_response ①
│  │  └─ 新建字典，填入 content、stop_reason、model、usage 等字段
│  └─ web.json_response ②
│     ├─ json.dumps：把字典转成 JSON 字符串
│     └─ Response：
│        设置状态码和响应头
│        把字符串编码成 bytes，保存为响应正文
│
└─ 流式响应：stream=True
   └─ _render_stream ③
      建立响应 → 把内容块组织成事件 → 逐个写出事件
```

① _render_response：材料 → 正文字典 · ② web.json_response：字典 → 响应对象 · ③ _render_stream：材料 → SSE 事件与响应对象

**返回哪里。** 对象回到 `_run_turn:442` 的 `response`。随后执行调试回调和轨迹记录，并在 `:470–472` 保存本轮前缀，再于 `:473` 返回给 aiohttp；普通分支此后才发送响应。接回 _run_turn 的后续处理。流式事件虽已写出，也不等于客户端业务代码已消费。

</details>

<details>
<summary id="card-_render_response"><code>_render_response</code></summary>

[`slime/agent/adapters/anthropic.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/anthropic.py#L221-L231)

**使用场合**　`_respond` 已从 `reply.wire` 取出内容块和停止原因，且本次选择普通 JSON 响应。

**具体内容**　将 `body` 的模型名、内容块、停止原因和两个计数组成字典，补上随机消息 ID、消息类型、角色与 `stop_sequence`。

**本场景的输入与输出**

沿用父卡同一份读取 `README.md` 的例子。`blocks` 与 `stop_reason` 是父函数拆出的 `reply.wire` 两项，计数 `100/40` 为原局部实验的构造值。

**输入：**

```python
body = {"model": "slime-actor", "stream": False}
blocks = [
    {"type": "thinking", "thinking": "需要先读取 README.md。"},
    {"type": "text", "text": "我先读取文件。"},
    {"type": "tool_use", "id": "toolu_1b7e0addea0582cf", "name": "read_file", "input": {"path": "README.md"}},
]
stop_reason = "tool_use"
in_tok = 100
out_tok = 40
```

**输出：Python 字典。** 下面是原局部响应对应的字典表示；消息 ID 沿用此前样例，实际每次调用随机生成，`content` 原样引用传入的 `blocks`。

```python
{
    "id": "msg_e7863bcc215ae1ab9224d74a",
    "type": "message",
    "role": "assistant",
    "model": "slime-actor",
    "content": [
        {"type": "thinking", "thinking": "需要先读取 README.md。"},
        {"type": "text", "text": "我先读取文件。"},
        {"type": "tool_use", "id": "toolu_1b7e0addea0582cf", "name": "read_file", "input": {"path": "README.md"}},
    ],
    "stop_reason": "tool_use",
    "stop_sequence": None,
    "usage": {"input_tokens": 100, "output_tokens": 40},
}
```

**实现：输入怎样进入这些字段。**

此时传入的值已经齐全：`body` 提供模型名，`blocks` 提供三个内容块，`stop_reason="tool_use"`，两个 token 计数是 `100` 和 `40`。以下是 `anthropic.py:221–231` 的实际实现，补了阅读注释：

```python
def _render_response(body: dict, blocks: list[dict], stop_reason: str, in_tok: int, out_tok: int) -> dict:
    return {
        "id": f"msg_{secrets.token_hex(12)}",
        "type": "message",
        "role": "assistant",
        "model": body.get("model", "slime-actor"),
        "content": blocks,              # 直接使用刚取出的三个内容块
        "stop_reason": stop_reason,     # 本例是 "tool_use"
        "stop_sequence": None,
        "usage": {"input_tokens": in_tok, "output_tokens": out_tok},
    }
```

返回值是一个 **Python 字典**。本例的 `content` 已放入三块内容，`usage` 已填入 `100/40`，同时补齐消息 ID、角色、模型名和停止信息；这一步还没有创建 HTTP 响应对象。

返回 `_respond:75` 后，这份字典立即成为 web.json_response 的输入。需要恢复整个分支时，回到父函数调用树。

</details>

<details>
<summary id="card-json_response"><code>json_response</code></summary>

`aiohttp/web_response.py`

**使用场合**　Anthropic `_respond` 选择普通响应，已将回复内容整理为 Python 字典。

**具体内容**　通过 `json.dumps` 将字典序列化为 JSON 字符串，再创建 `Response`；本次采用状态 `200`、JSON 类型和 UTF-8 编码。

**本场景的输入与输出**

沿用 `_render_response` 的输出，消息 ID 和工具调用 ID 保留原样；构造计数仍为 `100/40`。这里的 `data` 是传入本函数的形参。

**输入：**

```python
data = {
    "id": "msg_e7863bcc215ae1ab9224d74a",
    "type": "message",
    "role": "assistant",
    "model": "slime-actor",
    "content": [
        {"type": "thinking", "thinking": "需要先读取 README.md。"},
        {"type": "text", "text": "我先读取文件。"},
        {"type": "tool_use", "id": "toolu_1b7e0addea0582cf", "name": "read_file", "input": {"path": "README.md"}},
    ],
    "stop_reason": "tool_use",
    "stop_sequence": None,
    "usage": {"input_tokens": 100, "output_tokens": 40},
}
```

**输出：一个 `web.Response` 对象。** 以下是原局部运行的观察摘要；正文与输入字典对应，完整客户端 JSON 在页末。

```text
status: 200
Content-Type: application/json; charset=utf-8
body: 保存 JSON 文本的 UTF-8 bytes
prepared: False
```

对象中的 JSON 正文保留输入字段，Python `None` 序列化为 JSON `null`。本函数不会重新生成消息 ID，也不改变工具调用内容。

**实现：字典怎样成为响应对象。**

当前在 `_respond` 的普通分支里，内层 `_render_response` 已经返回字典。进入 aiohttp 后，这个字典由形参 `data` 接住。以下摘自本地 `web_response.py:848–856`，只保留当前路径：

```python
text = dumps(data)
return Response(
    text=text,
    body=body,
    status=status,
    reason=reason,
    headers=headers,
    content_type=content_type,
)
```

这里 `dumps` 的默认值就是 `json.dumps`：第一行把整份 Python 字典变成 **JSON 字符串 `text`**，其中 `None` 写成 `null`。接下来把字符串交给 `Response` 构造器；本次 `body=None`，`status=200`，`content_type="application/json"`，这些是 `json_response` 的默认参数。

**`Response` 构造器怎样保存这份文本？** 当前没有额外指定响应头或字符编码，执行 `web_response.py:666–669` 的路径：

```python
if charset is None:
    charset = "utf-8"
real_headers[hdrs.CONTENT_TYPE] = content_type + "; charset=" + charset
body = text.encode(charset)
```

于是得到 `Content-Type: application/json; charset=utf-8`，JSON 字符串编码成 **正文 bytes**，随后保存到响应对象的 `body`。该对象还保存状态码和响应头。`Response(...)` 返回这个对象，`json_response` 将它返回给 `_respond`，再由 `_respond` 返回给 `_run_turn`。

这一小段实际发生的变化是：**Python 字典 → JSON 字符串 → 响应对象中保存的正文字节**。到这里尚未写到网络；普通响应何时发送，接回父函数的返回位置。这次只展开当前路径，构造器的其他输入形式与异常分支保留在库源码中。

返回时仍在 `_respond:75`；其 `return` 将同一个对象交回 `_run_turn:363`。完整返回关系见父卡。

</details>

<details>
<summary id="card-_render_stream"><code>_render_stream</code></summary>

[`slime/agent/adapters/anthropic.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/anthropic.py#L234-L297)

**使用场合**　`_respond` 已获得完整回复材料，且本次 `stream=True`，需要以 SSE 格式回应已有 HTTP 请求。

**具体内容**　创建并准备 `web.StreamResponse`，依次写出消息开始、每个内容块的开始/内容/结束、停止信息和消息结束事件，最后返回这个响应对象。

**本场景的输入与输出**

与父卡普通分支使用同一份回复、同样的构造计数 `100/40`；这里观察选择流式后的路径。`request` 是同一次 POST 的 `web.Request`，`body` 和 `stream` 不再作为参数传进本函数。

**输入：**

```python
blocks = [
    {"type": "thinking", "thinking": "需要先读取 README.md。"},
    {"type": "text", "text": "我先读取文件。"},
    {"type": "tool_use", "id": "toolu_1b7e0addea0582cf", "name": "read_file", "input": {"path": "README.md"}},
]
stop_reason = "tool_use"
in_tok = 100
out_tok = 40
```

**输出与副作用：** 返回已准备的 `web.StreamResponse`；状态 `200`，`Content-Type: text/event-stream`。本例的 12 个 SSE 事件已按以下顺序写出：

```text
message_start
content_block_start → content_block_delta → content_block_stop   # index=0，thinking
content_block_start → content_block_delta → content_block_stop   # index=1，text
content_block_start → content_block_delta → content_block_stop   # index=2，tool_use
message_delta
message_stop
```

| 事件中的内容 | 本例实际发送的数据 |
| --- | --- |
| `message_start` | 消息外层信息；`content=[]`，`output_tokens=0`，停止原因暂为 `null` |
| `thinking_delta` | `thinking: "需要先读取 README.md。"` |
| `text_delta` | `text: "我先读取文件。"` |
| `input_json_delta` | `partial_json: '{"path": "README.md"}'`，参数在这个事件里是 JSON 字符串 |
| `message_delta` | `stop_reason: "tool_use"`，用量更新为输入 `100`、输出 `40` |
| `message_stop` | 本条消息结束 |

**实现怎样接起来。** 源码中三个连续阶段各负责一件事：

| 源码位置 | 实际行为 | 进入下一段时已有的结果 |
| --- | --- | --- |
| `anthropic.py:238–261` | 创建响应，`await out.prepare(request)`，写出 `message_start` | HTTP 响应已准备，消息外层信息已写出 |
| `:263–285` | 按块类型生成 `start` 和 `delta`，每块依次写 start、delta、stop | 三个内容块依次写出，共 9 个事件 |
| `:287–297` | 写出停止原因、最终计数和 `message_stop`，`return out` | 返回已写出这些事件的同一个响应对象 |

当前实现每个内容块写一个完整的 delta。这里的“流式”描述 HTTP 发送格式；`_respond` 接到的已经是完整 `reply`，没有一边调用 SGLang 生成新 token、一边转发它们。全部 12 个事件的内容放在下方折叠区。

流式分支返回时，事件已在 `_render_stream` 内写出，返回值仍是同一个 `web.StreamResponse` 对象。写入成功也不能证明客户端业务代码已经消费了这些事件。

`_respond` 返回后继续执行 `common.py:455–469` 的调试回调和轨迹记录，再于 `:470–472` 保存本轮前缀，最后由 `_run_turn` 返回响应对象。回到父卡的返回位置，本轮不继续展开轨迹记录内部。

</details>

<details>
<summary id="card-trajectorymanager-record_turn"><code>TrajectoryManager.record_turn</code></summary>

[`slime/agent/trajectory.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L381-L403)

**使用场合**　`_run_turn` 已取得 `_respond` 返回的响应对象，并执行调试回调，现在把本轮生成留在轨迹管理器中，随后由调用方保存前缀并返回 HTTP 响应。`self.manager` 是 Adapter 初始化时创建的 `TrajectoryManager`，内部按 `sid` 区分会话。

**具体内容**　用输入消息在该会话的消息树中找到位置，补上尚未记录的消息，再接入本轮 assistant 节点。节点保存内部回复消息、`TurnRecord`、元数据和轮次编号；会话计数随之增加。

**本场景的输入与输出**

**输入。** `prompt_messages` 接收 `translated`，`response_message` 接收 `reply.manager_message`；后者是内部 assistant 消息，和 HTTP 的 `response` 对象分开。以下按被调用函数的参数名列出数据：

```python
sid = "demo-session"
prompt_messages = [
    {"role": "system", "content": "你是代码助手。"},
    {"role": "user", "content": "读取 README.md 并概括内容。"},
]
response_message = {
    "role": "assistant",
    "content": "我先读取文件。",
    "reasoning_content": "需要先读取 README.md。",
    "tool_calls": [
        {
            "type": "function",
            "function": {"name": "read_file", "arguments": {"path": "README.md"}},
        }
    ],
}
turn = TurnRecord(
    prompt_ids=[101] * 100,
    output_ids=[701] * 40,
    finish_reason="stop",
    output_log_probs=[-0.2] * 40,
    ill_formed=False,
)
metadata = {"sid": sid}
```

消息沿用前卡；为验证存储，这里单独构造 100 个输入编号、40 个输出编号及对应 logprob，与前卡的 `100/40` 数量一致。重复的 `101`、`701` 和 `-0.2` 都是占位值，不能据此推断文本的真实编码或生成概率。实际调用传入的是生成阶段已有、又由 `_run_turn` 补过 `ill_formed` 的 `turn`。新版还包含 `replay`、`weight_versions`、`spec_info`、`prefix_cache_info`，上例省略的这些字段使用各自默认值；本函数不重新计算它们，挂入的是整份 `turn`。

**输出：返回值为 `None`，变化保存在 manager 中。** 本例使用新建的 `TrajectoryManager(fork_threshold_tokens=0)`，与新版 Coding Agent 未设置合并环境变量时的配置一致；调用前 `_trees` 和 `_turn_count` 都为空。调用后，可把它的状态画成下面这样（对象关系示意，不是实际打印格式）：

```text
manager._trees["demo-session"]        # 此会话的根节点
└─ system：你是代码助手。              # message = prompt_messages[0]
   └─ user：读取 README.md 并概括内容。 # message = prompt_messages[1]
      └─ assistant
         ├─ message = response_message
         ├─ turn = turn              # 保存上面整份 TurnRecord
         ├─ metadata = {"sid": "demo-session"}
         ├─ turn_index = 1
         └─ response_trained = False

manager._turn_count = {"demo-session": 1}
返回值：None
```

**节点与轮次。** 树主要按消息建节点，一次调用可能补入多个输入消息节点，再新增本轮 assistant 节点。`system` 和 `user` 节点保存输入消息，`turn` 为 `None`；本轮新生成的 assistant 节点同时保存回复消息和整份 `turn`。因此，`turn.prompt_ids`、`output_ids`、`output_log_probs`、`finish_reason`、`ill_formed` 都随这份记录保留。本版本直接保存传入的消息和 `turn` 对象，元数据另建字典；上述四个新增字段也随同一份 `turn` 保留。

**内部怎样得到这个结果？** 下面摘录 `trajectory.py:398–403`，增加阅读注释；输入检查见折叠来源。

```python
# 取出该 sid 的根节点；没有时新建
root = self._trees.setdefault(sid, MessageNode())

# 找到输入历史与已有树匹配到哪里
node, depth = self._find_mount_point(root, prompt_messages)
# 检查是否需要合并被改写的旧 assistant 消息；本例没有旧消息
node, depth = self._try_merge_assistant_rewrite(sid, node, prompt_messages, depth)
# 将剩余输入消息逐条接入；本例接入 system 和 user
node = self._mount_prompt_messages(node, prompt_messages[depth:])
# 接入本轮 assistant，挂上 turn，并更新编号和会话计数
self._attach_assistant_leaf(sid, node, turn=turn, response_message=response_message, metadata=metadata)
```

本例一开始只有根节点，找到的 `depth=0`，所以整段输入消息都需要接入。最后一步把计数从 0 加到 1，并把 1 写入新 assistant 节点的 `turn_index`。

**已有历史时。** `_find_mount_point` 按消息角色和完整字典内容匹配已有路径；如果下一轮原样带回此前历史，就复用已有节点，再补入工具结果等新消息。未匹配的部分通常从最后匹配的位置接出新分支，仍属于同一 `sid` 的树；该 `sid` 尚无树时，则先新建它的根节点。匹配依据是消息内容，token 编号保存在 `turn` 中。显式开启合并后，特殊的短 assistant 历史改写可能触发合并，改写旧节点并清除它原来的 `turn`；这里仅标出这条分支，具体条件尚未逐步展开。

**新版场景中的默认值。** `TrajectoryManager()` 自身的默认阈值仍是 1024；变化发生在 Coding Agent 配置：未设置 `SLIME_FORK_MERGE_MAX_RESPONSE_TOKENS` 时，旧版传入 `None`，新版明确传入 `0`。因此当前默认跳过这项特殊合并，改写后的历史按未匹配消息接出分支，原有生成记录保留；共同历史的正常匹配与复用继续工作。

① 每次原样带回已有历史，再追加新内容，就沿一条链增长。下方箭头左边是 `prompt_messages`，右边是本轮 `response_message`：

```text
第 1 次：[S, U]         → A1
第 2 次：[S, U, A1, T1] → A2

得到：S → U → A1 → T1 → A2
```

② 回到同一段历史再次生成，新回答会接在同一个位置，形成兄弟节点：

```text
第 1 次：[S, U] → A1
第 2 次：[S, U] → A1′

得到：S → U
          ├─ A1
          └─ A1′
```

第二次没有把 `A1` 放入输入历史，所以接入位置仍是 `U`，而不是 `A1` 后面。你提出的“固定输入生成不同输出”就是这个场景，但需要在同一个 `sid` 下记录；不同 `sid` 会分别保存自己的树。

完整输入相同不是分叉的必要条件。例如，同一 `sid` 中先记录 `[S, U, A1, T1]`，随后又记录 `[S, U, A1, T1′]`，两个不同工具结果会成为 `A1` 下的两个分支。系统消息或用户历史的变化也能形成分支。关键是本次从树的哪个位置接入，以及那里是否已经有另一条后续；不能仅根据模型输出有没有变化来判断。

这说明代码支持哪些情况，不代表实际 CLI 经常分叉。若请求始终原样延续同一条历史，就保持单链；它仍然可以用树来存储。

**这棵树会挑成功率高的路径继续、剪掉错误路径吗？** 这是可以在路径记录之上增加的搜索策略。当前 `TrajectoryManager` 的职责和它之间还隔着两部分：

| 能力 | 当前实现 |
| --- | --- |
| 保存收到过的消息与生成路径，复用共同历史 | `record_turn` 已实现；树只包含实际传入的记录，不覆盖所有可能路径 |
| 评价各条路径的正确性或预期成功率 | 当前 manager 没有这项判断；token 的 `output_log_probs` 也不等于任务成功率 |
| 根据评价选择哪条继续生成、哪条停止扩展 | 当前 manager 没有这项调度；需要另有选择和停止规则，并实际发起后续生成 |

因此，要实现你的设想，需要把“生成候选 → 评价路径 → 选择继续或停止 → 再生成”接成循环。评价和选择规则决定是否值得继续探索；保存成树本身不会完成这些判断。这里的“剪枝”可以只是停止继续扩展某条路径，失败记录仍可保留用于分析或训练。

已有的 `_try_merge_assistant_rewrite` 在显式开启合并后，会在特定的历史改写情况下清除旧 `turn`，依据是节点结构和回复长度等条件，服务于训练记录的整理，没有判断哪条路径做错了。当前训练路径的 `reward` 来自任务结束后的评估，`get_trajectory` 将传入的同一个奖励赋给该次导出的各个样本；这也不是生成途中逐分支评分和剪枝。这里只核对职责边界，尚不展开样本导出实现。

**返回哪里。** 回到 `_run_turn:463–469` 的调用处；调用方接着在 `:470–472` 保存本轮 `PromptPrefix`，于 `:473` 执行 `return response`，离开时执行其 `finally`。父函数的已有整体模型见 _run_turn 卡片。本函数保存的是 Python 内存中的消息树，训练 `Sample` 由后续 `get_trajectory` 另行整理。

</details>

<details>
<summary id="card-baseharness-run"><code>BaseHarness.run</code></summary>

`slime/agent/harness/common.py`

`generate` 已准备工作区和会话，调用选中的 Harness 运行 Agent，收到退出码后继续收集代码改动。以下省略调用参数，保留实际接收返回值的方式：

```python
agent_exit_code = await HARNESS_CLS().run(...)
diff_text = await swe.git_diff(...)
```

**Input → Output**

教学构造，假设沙箱和工作区已存在，CLI 正常结束；以下返回值用于说明接口，未实际运行 Agent。

```python
# Input
# sb 已由调用方准备，是已有的 Sandbox 实例
workdir = "/workspace/repo"
session_id = "sid-demo"
adapter_url = "http://adapter-host:18001"
time_budget_sec = 300
prompt = "读取工作区中的任务并修复代码"

# Output：假设本次 CLI 以退出码 0 正常结束
agent_exit_code = 0
```

副作用：确保运行用户、构造上下文、写入配置，并由具体 Harness 启动和等待 CLI。CLI 运行期间可以向 Adapter 发送模型请求；每次请求的 HTTP 响应是 `_run_turn` 的产物，`run` 自身返回的是 CLI 退出码。

</details>

<details>
<summary id="card-anthropicadapter-_build_reply"><code>AnthropicAdapter._build_reply</code></summary>

[`slime/agent/adapters/anthropic.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/anthropic.py#L63-L69)

将生成结果组装为 Anthropic 回复的内容与元数据。本步的完整输入输出见同页 BaseAdapter._build_reply。

</details>

<details>
<summary id="card-anthropicadapter-_respond"><code>AnthropicAdapter._respond</code></summary>

[`slime/agent/adapters/anthropic.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/anthropic.py#L71-L75)

根据请求的流式设置交付 JSON 或 SSE 响应。本步的完整输入输出见同页 BaseAdapter._respond。

</details>

{{< reading-card-navigation >}}
