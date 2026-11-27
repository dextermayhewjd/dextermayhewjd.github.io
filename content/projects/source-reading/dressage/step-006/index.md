---
title: "006 · 题目怎样交给 Agent，结果怎样返回"
weight: 7
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

**看清一次 call_agent 怎样使用已有环境与会话，把题目消息交给 Agent，并将结果交回 generate。**

1. 先区分发送题目、服务端接受任务、最终执行完成这几个时刻。
2. 追踪 messages → 客户端请求 → 服务端执行 → call_payload 的交接。
3. 回到 generate，定位 agent_response 怎样由 call_payload 得到。
4. 2026-11-14 新增补读：在 CLI 运行期间追一条模型请求的协议转换、生成、单步记录与响应回程，入口仍在第 9 项内部。

这一步继续原生 blackbox generate 的收尾，不切换到 Harbor，也不重读前一步的安装、注册与前置命令。

### 2. 当前入口与停止位置

从 [generate:259](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L259) 的调用进入 **BlackboxAgentPaddock.call_agent**。本步以 generate 的执行段组织主线，call_agent 是第一处具体入口。

前一步已经给出 paddock、state、session_id，完成 Agent 注册、before_agent 与 Proxy 会话登记。sample.prompt 仍是本次题目的来源。

选择首次调用、正常成功返回的路径，Agent 以 Claude Code 为例。客户端默认 `DRESSAGE_BLACKBOX_AGENT_CALL_MODE=async`，先提交再查询完成结果；sync 分支先只作定位。

**停止在 generate:283–291 的成功结果处理，进入 after_agent:293 之前。** 这里取得的是调用结果，不是最终训练 Sample。后续失败分类、轨迹收尾与资源释放保留位置，按实际问题再展开。

原首轮已按当时范围收束，交接关系见任务链路总结；下面保留旧路径与停止位置。2026-11-14 的模型请求补读是新增范围，目前未完成，未知继续留在对应记录中。

### 3. 整体位置与本步阅读

#### 3.1 本步在 generate 中的位置

下面是正常路径的教学骨架，保留完整主线。省略配置、异常包装和检查；环境部分只示意预热未命中路径。编号只标正式 Step 范围，不把本步内部阅读顺序混进来。

```python
session_id = ensure_blackbox_session_id(...)
instance_id = _instance_id(...)
env_args = paddock_env_args_from_metadata(...)
initialized = False
paddock = None
try:
    proxy_client = get_proxy_client(...)
    handle = await claim_prewarm(...)
    ...  # 此图选择未命中路径；省略身份更新等处理。
    paddock = get_paddock_from_env(...)
    state = await maybe_await(paddock.init(...))
    initialized = True

    # Step 005：注册和执行前准备，首轮已收束。
    await maybe_await(paddock.register_agent(...))
    await execute_blackbox_cmds_for_stage(...)  # before_agent
    register_session_context = getattr(proxy_client, "register_session_context", None)
    if callable(register_session_context):
        context_owned = True
        await maybe_await(register_session_context(...))

    # Step 006：当前，把题目交给 Agent，等待并取得结果。
    call_payload = await maybe_await(paddock.call_agent(...))
    agent_response = agent_response_text(call_payload)
    ...  # 检查结构化失败；Step 006 到此结束

    # 后续：执行后处理、导出轨迹和构造 Sample。
    await execute_blackbox_cmds_for_stage(...)  # after_agent
    await proxy_client.finalize_session(...)
    trajectory_payload = await proxy_client.read_trajectory(...)
    segments = trajectory_payload.get("data") or []
    result = multi_segment.expand_segments_to_samples(...)
    return result
finally:
    if initialized and paddock is not None:
        schedule_terminate_paddock(...)
```

模型请求发生在 Agent 执行期间；后面的 read_trajectory 是取回记录。本步先定位这项关系，不在此展开 Proxy 的全部轨迹实现。

#### 3.2 本步调用骨架与阅读顺序

```text
Dressage 客户端         沙箱服务端 / 后台任务                Claude CLI              Dressage Proxy / SGLang
        │                          │                              │                            │
        ├── POST 题目 ────────────▶│ 登记 turn                    │                            │
        │◀── HTTP 202 ─────────────┤                              │                            │
        │                          ├── 启动并等待 ───────────────▶│                            │
        ├── GET 状态 ─────────────▶│                              ├── messages/tools ─────────▶│
        │◀── inflight ─────────────┤                              │                            │ 生成并记录 ID
        │                          │                              │◀── text/tool_calls ────────┤
        │                          │                              │ 可执行工具并再次请求       │
        │                          │◀── CLI 退出、收集结果 ───────┤                            │
        │                          │ 保存 TurnRecord              │                            │
        ├── GET 状态 ─────────────▶│                              │                            │
        │◀── committed + 结果 ─────┤                              │                            │
        ▼
  generate 接住 call_payload
```

**2026-11-14 补读接续**：保留原首轮记录，从第 8 项 [send_message 的 CLI Task 调用](#card-claudecodeadapter-send_message)进入第 9 项；在 [_run_claude_turn 第 2 段后](#card-claudecodeadapter-_run_claude_turn)跨 HTTP 进入 9.1–9.2。当前已讨论 _handle_proxy 的转换/归属主干；2026-11-15 已定位实际发送语句，当前进入 9.2b 的 _chat_completions_pipeline，先看请求内容与 session/turn 归属，后续阶段待逐段展开。

本轮选一个**有效的 Anthropic 请求、stream=True、正常生成成功**的阅读场景；这是选定分支，不是已抓取到真实 CLI 请求。只追一次请求的去程、单步记录和响应回程，不通读全部协议、抢占、版本恢复或上下文重写算法。

<!-- scope-trees:start -->

**客户端调用树 · 提交题目，等待同一个 turn 的结果**

方括号对应下方阅读表。沿缩进进入函数，沿 `←` 找到接收返回值的调用者。`★` 连接后台任务的启动点，`◆` 连接结果的保存与读取。

```text
generate
└─ [1] await BlackboxAgentPaddock.call_agent(...)       # 用已有 state 定位沙箱
   └─ [2] await BlackboxServerClient.call_agent(...)    # 确定 turn_id
      │
      ├─ [3] _post_agent_with_retry(...)
      │  └─ POST messages ──▶ [4] api.sessions.send_message
      │                       └─ [5] BlackboxServer.submit_turn
      │                          ├─ 登记 turn，安排 _run_turn(...) ──▶ ★
      │                          └─ ← submission，交回 HTTP 路由
      │  ← [6] HTTP 202，客户端 call_agent 接住 submit_response
      │
      └─ [13–14] _poll_turn(...)                        # 按同一 session_id、turn_id 查询
         ├─ [15] _get_turn_with_retry(...) ──GET──▶ 查询 turn
         │  ← [16] queued / inflight：继续查询
         │  ← [16] committed：读到后台已保存的结果 ◆
         └─ [17] _committed_call_payload(...)
            ← 结果字典，交回 _poll_turn
         ← call_payload，交回 BlackboxServerClient.call_agent
      ← call_payload，交回 BlackboxAgentPaddock.call_agent
   ← [18] call_payload，交回 generate

generate 继续：agent_response_text(call_payload) → failure_from_payload_state(...)
```

**服务端调用树 · 后台运行 Agent，将结果保存到 TurnRecord**

```text
★ [7] BlackboxServer._run_turn(...)
└─ [8] await ClaudeCodeAdapter.send_message(...)
   └─ [9] 创建并等待 _run_claude_turn(...) 的 Task
      ├─ create_subprocess_exec(...)                    # 启动 Claude CLI
      │
      │  CLI 运行期间，每次模型请求独立往返：
      │  CLI ──HTTP──▶ [9.1] _proxy → [9.2] _handle_proxy
      │                 └─ [9.2a] _stream_anthropic_messages_proxy
      │                    └─ HTTP ──▶ [9.2b] chat_completions
      │                                 └─ _chat_completions_pipeline
      │                                    ├─ [9.2b.1] _build_prompt_tokens(...)
      │                                    │  ← prompt_payload["input_ids"] 交给生成调用
      │                                    └─ [9.2c] generate_preemptible(...)
      │                                       └─ [9.2c.1] _generate_with_optional_request_id
      │                                          └─ [9.2c.2] SGLangRouterClient.generate
      │                                       ← router_response，交回 Proxy 流水线
      │
      │  [9.2d] Proxy 保存本轮生成的 token ID 和对应 logprob
      │  CLI ◀── [9.2e] 文本或 tool_calls 沿代理链返回
      │  若 CLI 执行了工具，可携工具结果再次从 [9.1] 发起请求
      │
      └─ [9.3] 收集 CLI stdout，等待进程退出            # 可与模型请求交错
         ← outputs、trace_events、usage，交回 send_message 的等待器
   ← [10–11] AdapterResponse，交回 _run_turn

[12] _run_turn 将 AdapterResponse 保存到 TurnRecord，标记 COMMITTED ◆
     后台 Task 返回 None。客户端在上树 [16] 通过后续 GET 取得结果。
```

**一次模型请求结束后，哪些数据进入下一轮？**

- **[9.2b.1] Token In**　首轮完整编码。后续轮次满足接续条件时，`_tokenize_rendered_suffix` 只编码新增后缀，`merge_tokens` 将增量接到历史 ID 后，形成新的 `input_ids`。
- **[9.2d] Token Out**　Proxy 保存本轮生成的 ID 和对应 logprob；保存的 ID 可成为后续轮次的历史前缀。
- **[9.2e] CLI 响应**　CLI 收到文本或结构化工具调用，据此继续执行；工具结果随下一次模型请求进入 [9.2b.1]。

<!-- scope-trees:end -->

<details>
<summary>源码对照：generate 的调用参数与 Paddock 的委派</summary>

**先看调用处已有的材料。** 以下来自 generate 的正常成功路径，省略中间的异常分支：

```python
call_payload = await maybe_await(
    paddock.call_agent(                            # 本步第一处入口
        state,                                    # 前一步交回的环境访问资料
        session_id=session_id,                    # 本次会话
        messages=_chat_messages_from_prompt(sample.prompt),  # 题目整理成消息
        metadata={"source": "dressage", **metadata},
    )
)
call_succeeded = True

if call_succeeded:
    agent_response = agent_response_text(call_payload)  # 返回后的结果整理
    ...  # 原函数还检查结构化失败状态。
```

**从 paddock.call_agent 进入 Paddock。**

```python
state = self._resolve_state(state)                  # 使用已有 state
return await self._client.call_agent(               # 委派给客户端
    self._endpoint_for_state(state, self._leases.get(state.trajectory_id)),
    trajectory_id=state.trajectory_id,
    session_id=session_id,
    messages=messages,
    metadata=metadata,
    turn_id=turn_id,
)
```

</details>

`async` 指这里的提交协议，不表示 Python 调用方发出任务就结束。外层 await call_agent 仍要等待客户端返回调用结果。

**上方图表达执行关系，下表数字只表示阅读顺序。** 数字不表示调用深度，也不表示并发代码的运行先后。进入、返回、跨 HTTP 和切换后台任务的关系写在“从哪里进入”一列；同一函数在不同位置出现时，分别列为阅读步骤，通过函数名和链接对应源码。

| 阅读顺序与入口 | 从哪里进入 | 读到哪里停、返回哪里 |
| --- | --- | --- |
| 1. BlackboxAgentPaddock.call_agent | generate:259；[本步函数卡](#card-blackboxagentpaddock-call_agent) | 看清 state/endpoint、messages 和返回字典；下一行进入客户端 call_agent |
| 2. BlackboxServerClient.call_agent | 直接调用：Paddock.call_agent 的委派；[本步函数卡](#card-blackboxserverclient-call_agent) | 看清先提交、再查询两个动作；从 _post_agent_with_retry 调用处进入下一行，提交后的代码留待切回客户端时续读 |
| 3. BlackboxServerClient._post_agent_with_retry | call_agent:117；[本步调取的函数卡](#card-blackboxserverclient-_post_agent_with_retry) | 对齐 messages 路径、请求正文和 HTTP 响应；下一行沿 HTTP 请求找到服务端接收函数 |
| 4. api.sessions.send_message | 跨 HTTP：POST messages 对应的 [api.sessions.send_message 函数卡](#card-send_message) | request_scope 的请求计数作最小前置，随后进入 submit_turn |
| 5. BlackboxServer.submit_turn | 路由委派的 [BlackboxServer.submit_turn 函数卡](#card-blackboxserver-submit_turn) | 先看首次提交如何登记、创建 Task 和返回，再回到路由的 submission；重复/冲突保留必要边界 |
| 6. 返回客户端：提交回复 | 路由根据 submission 返回 HTTP 202；_post_agent_with_retry 将响应交回 [客户端 call_agent](#card-blackboxserverclient-call_agent) | 确认提交链在此收到回复，不需要等待 Agent 做完。记住客户端下一行要读 submit_response；为弄清结果来源，阅读先切到下面的后台链 |
| 7. 切到后台：BlackboxServer._run_turn | 切到后台 Task：submit_turn 创建的任务运行 [BlackboxServer._run_turn](#card-blackboxserver-_run_turn) | 看第 1 段标记执行中，第 2 段调用适配器；从 send_message 调用处进入下一行 |
| 8. ClaudeCodeAdapter.send_message | 直接调用：_run_turn 委派给 [ClaudeCodeAdapter.send_message](#card-claudecodeadapter-send_message) | 取题目、准备会话；到第 3 段创建 CLI Task 时进入下一行 |
| 9. ClaudeCodeAdapter._run_claude_turn：先到启动位置 | 从 [send_message 的 Task 调用](#card-claudecodeadapter-send_message) 进入 [_run_claude_turn 第 1–2 段](#card-claudecodeadapter-_run_claude_turn) | 接清参数、代理地址和进程启动；从第 2 段后的补读入口进入 9.1，输出收集与最终返回在 9.3 接回 |
| 9.1. 跨 HTTP：Proxy 接收入口 · 补读定位 | 从 [_run_claude_turn 的 CLI 运行位置](#card-claudecodeadapter-_run_claude_turn) 切到 [_build_app 内的 _proxy](#card-rolloutllmproxy-_build_app-_proxy)；当前已建卡 | 看接收函数如何委派 _handle_proxy；这是外部 CLI 发出的请求，不是 Python 直接子调用 |
| 9.2. RolloutLLMProxy._handle_proxy · 已讨论主干 | [_handle_proxy 函数卡](#card-rolloutllmproxy-_handle_proxy)，由上一行 HTTP 入口委派 | 先确认 Anthropic → OpenAI 请求转换与直接上游；在第 3 段进入下面的发送路径，不能直接跳过上游生成回到 9.3 |
| 9.2a. 转发出口 · 只认发送职责 | 从 [_handle_proxy 第 3 段](#card-rolloutllmproxy-_handle_proxy) 进入 [_stream_anthropic_messages_proxy 发送段](#card-rolloutllmproxy-_stream_anthropic_messages_proxy)； 其下一层 _send_stream_request:1445 尚未建卡 |接到 9.2b 的外部 Proxy 处理主线 |
| 9.2b. 上游接收与处理主线 · 已讨论主干 | [chat_completions 接收入口](#card-create_app-chat_completions)（[响应模式对照](#card-create_app-chat_completions)）→ [_chat_completions_pipeline 完整主线](#card-create_app-_chat_completions_pipeline) | 沿同一次模型请求读：9.2b.1 准备输入 ID → 9.2c 推理 → 9.2d 保存输出 ID → 9.2e 响应交回 CLI。 |
| 9.2b.1. Token In · 构造本轮输入 | [_build_prompt_tokens 函数卡](#card-create_app-_build_prompt_tokens)；按需进入 [_tokenize_rendered_suffix](#card-qwen35titotokenizer-_tokenize_rendered_suffix) | 首轮完整编码。后续可接续时只编码新增后缀，由 `merge_tokens` 拼上历史 ID。带着 `input_ids` 进入 9.2c。 |
| 9.2c. GenerationController.generate_preemptible · 正常主干已讨论 | [本步父函数卡](#card-generationcontroller-generate_preemptible) | 已讨论登记、后端调用、累计和返回；现在从第 2 段进入下面两层委派，暂停与抢占恢复暂缓 |
| 9.2c.1. _generate_with_optional_request_id · 调用实参，兼容细节按需回查 | generate_preemptible 第 2 段调用处；[本步函数卡](#card-generationcontroller-_generate_with_optional_request_id) | 看输入参数怎样交给客户端、request_id 等参数怎样兼容；完整源码已核对并补入卡片，理解反馈待继续；不把建卡当作掌握 |
| 9.2c.2. SGLangRouterClient.generate · 本层阅读收束 | _generate_with_optional_request_id 委派；[本步函数卡](#card-sglangrouterclient-generate) | 从请求组装读到 HTTP 发送与结果返回；_coerce_response 先只认转换职责。读完经辅助方法返回控制器的 response，再接回 9.2d |
| 9.2d. Token Out · 接回并记录本轮生成 | 回到 [pipeline 本步函数卡](#card-create_app-_chat_completions_pipeline) 第 5 段；调用位置 :2479，_record_step_atomically 定义 :1137 | 沿 `router_response.output_ids` 看本轮生成的 ID 和对应 logprob 怎样进入 StepRecord。响应在 9.2e 回 CLI；下一轮的历史前缀接回 9.2b.1 |
| 9.2e. 回本地 Proxy：响应交回 CLI · 先保留交接 | 回 [_stream_anthropic_messages_proxy 的响应段](#card-rolloutllmproxy-_stream_anthropic_messages_proxy)，再回 _handle_proxy / _proxy | 接上游响应流，读选定 Anthropic 响应转换与返回；流式 Response 的数据由生成器后续发送，不把返回响应对象当成流已读完。响应回 CLI 后再进入 9.3 |
| 9.3. 返回 _run_claude_turn：输出与结果 | 接回 [第 3 段](#card-claudecodeadapter-_run_claude_turn)与[第 4 段](#card-claudecodeadapter-_run_claude_turn) | 继续理解读取 stdout、等待退出和整理三项结果，再回第 10 项 send_message。实际读取与 CLI 请求可交错，本行表示阅读返回 |
| 10. 返回 send_message：适配器收尾 | 从 CLI 返回 [ClaudeCodeAdapter.send_message 第 3 段下半部分](#card-claudecodeadapter-send_message) | await 接住三项结果 → 第 4 段代理收尾、组织 AdapterResponse → finally 完成后返回下一行的 _run_turn 第 2 段末尾 |
| 11. 返回 _run_turn：接住结果 | 从 send_message 回到 [BlackboxServer._run_turn 的 await 赋值处](#card-blackboxserver-_run_turn) | adapter_response 接住返回对象，outcome 暂存成功结果；沿正常路径继续同一函数的第 3 段，即下一行 |
| 12. 继续 _run_turn：保存与收尾 | 接着读 [BlackboxServer._run_turn 第 3 段](#card-blackboxserver-_run_turn)，从 async with session_lock 开始 | 锁内取得 record、保存结果并标记 COMMITTED → 锁外 Event 通知 → 确认仍是当前 Task 后移除活跃登记。后台链在这里结束，不把结果返回最初的 POST |
| 13. 切回客户端 call_agent：提交之后 | 回到 [BlackboxServerClient.call_agent](#card-blackboxserverclient-call_agent) 的 submit_data = submit_response.json() | 接回前面记住的提交回复位置，读取重复提交标记，再调用下一行的 _poll_turn。这是阅读切换，不是 _run_turn 调用客户端 |
| 14. BlackboxServerClient._poll_turn | 直接调用：[BlackboxServerClient._poll_turn](#card-blackboxserverclient-_poll_turn)；从上一行客户端 call_agent 的委派进入 | 准备同一次调用的查询地址；从循环里的 _get_turn_with_retry 进入下一行 |
| 15. BlackboxServerClient._get_turn_with_retry | 直接调用：从 _poll_turn 的 GET 查询进入[本函数卡](#card-blackboxserverclient-_get_turn_with_retry) | 补上重试配置，委派公共 GET 函数，返回 HTTP 响应；区分请求失败重试与 Agent 未完成后继续轮询，然后返回下一行 |
| 16. 返回 _poll_turn：读取状态 | 从 GET 方法返回 [_poll_turn 的 response.json()](#card-blackboxserverclient-_poll_turn) | 读取 status；未完成继续查询，失败报错。当前沿 committed 成功分支进入下一行 |
| 17. BlackboxServerClient._committed_call_payload | 直接调用：_poll_turn 成功分支进入[本函数卡](#card-blackboxserverclient-_committed_call_payload) | 从查询回复中选取标识、输出、后端和用量字段，加上重复提交标记；返回结果字典 |
| 18. 返回 _poll_turn 与 call_agent | 回到 [_poll_turn 成功分支的 return](#card-blackboxserverclient-_poll_turn) | 轮询结束，结果经客户端 call_agent、Paddock.call_agent 返回；generate 的 call_payload 接住字典 |
| **19. 回到 generate：本步停止位置** | 返回 [generate 本步卡的调用结果段](#card-generate)，对应源码 283–291 行 | call_payload 已接住结果；看 agent_response_text 的实际取值及结构化失败检查。当前返回结构会转成整个字典的字符串；读到 after_agent 之前停 |

**第 9 项内部的补读主线**（阅读次序，不是每一行都直接调用下一行）：

```text
_handle_proxy：转换请求
  → 9.2a 本地 Proxy 的 HTTP 发送点
  == HTTP ==> 9.2b Dressage Proxy 接收、准备本次生成
                → 9.2c generate_preemptible：正常主干已讨论
                    → 9.2c.1 _generate_with_optional_request_id：实参与交接已讨论
                        → 9.2c.2 SGLangRouterClient.generate：本层阅读收束
                            == HTTP POST /generate ==> 模型后端
                        ← 客户端整理的生成结果
                    ← 回控制器累计并整理结果
                ← 9.2d 接生成结果，记录一步交互并组织响应（本轮只认职责）
  <== 响应 == 9.2e 本地 Proxy 转成 Anthropic 响应，交回 CLI
  → 9.3 阅读回到 _run_claude_turn 的输出收集与退出
```

流式请求中，响应头或心跳可能在模型生成完成前到达；上图按模型结果的去程和回程组织阅读，不承诺所有动作按图串行阻塞。

补读展开前的 scope保留原表；原第 10–19 项及首轮记录不重新编号。

返回同一函数的不同段落会占用新的阅读序号，但仍链接原函数卡，不新增一份函数。后台 Task 的结束与客户端 HTTP 回复属于不同的交接。

{{< step-reading-panes stage="Step 006：当前" tables="0" scopeTrees="true" section="2" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-blackboxagentpaddock-call_agent"><code>BlackboxAgentPaddock.call_agent</code></summary>

[`dressage/paddock/blackbox/paddock.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/blackbox/paddock.py#L184)

**使用场合**　generate 已完成注册、前置命令和 Proxy 会话登记，现在把题目消息交给 Agent。

**具体内容**　确定已有 state，找到对应沙箱服务的入口，把会话标识、题目消息等交给客户端，等待并返回结果。

**本场景的输入与输出：沿完整函数看交接**

下面保留完整函数，只加注释。self 是已有的 BlackboxAgentPaddock；当前调用传入 SandboxState 对象，turn_id 未显式提供。

```python
async def call_agent(
    self,
    state: SandboxState | str,
    *,
    session_id: str,
    messages: list[dict[str, Any]],
    metadata: dict[str, Any] | None = None,
    turn_id: str | None = None,
) -> dict[str, Any]:
    # 取得已保存的环境访问资料，不新建环境。
    state = self._resolve_state(state)
    # 找到沙箱内 Agent 服务的入口，交给客户端发送并等待。
    return await self._client.call_agent(
        self._endpoint_for_state(state, self._leases.get(state.trajectory_id)),
        trajectory_id=state.trajectory_id,  # 找回本次环境所用的关联标识。
        session_id=session_id,             # 当前执行会话。
        messages=messages,                 # 本次题目消息。
        metadata=metadata,                 # 随调用传入的附加资料。
        turn_id=turn_id,                    # 当前未提供，交给客户端处理。
    )
```

1. **交给谁：** endpoint 指向沙箱内的 BlackboxServer，不是外部 Dressage Proxy。
2. **执行在哪里发生：** 本函数只组织交接；客户端通过服务端触发 Agent 执行。
3. **交回什么：** 返回客户端的结果字典，generate 用 call_payload 接住。本函数没有创建 Sample，也没有在这里计算奖励。

客户端默认先异步提交，再查询到最终结果。因此外层 await 不会因为收到了“任务已接受”就自动返回成功结果。具体提交与查询是下一处阅读内容。

**下一处：** BlackboxServerClient.call_agent 函数卡。看清怎样构造请求和等待；返回后沿当前 return 回到 generate:267，再进入成功结果处理。

</details>

<details>
<summary id="card-blackboxserverclient-call_agent"><code>BlackboxServerClient.call_agent</code></summary>

`dressage/paddock/blackbox/client.py`

**使用场合**　Paddock 已找到沙箱服务的 endpoint，把题目 messages、会话 ID 和附加资料交给这个客户端。

**具体内容**　准备本次调用的 turn_id，提交消息；默认 async 模式下继续等待服务端执行完成，再返回结果字典。

**本场景的输入与输出：沿完整函数看提交和等待**

本轮沿用 Claude Code 已注册的正常场景：endpoint 指向沙箱内 BlackboxServer，messages 来自题目，turn_id 未显式提供，环境变量未覆盖默认的 async 模式。这里的 self 是 BlackboxServerClient，不是 Paddock。

以下保留完整函数，只添加中文注释；输入怎样使用、结果怎样返回直接放在对应语句旁。

```python
async def call_agent(
    self,
    endpoint: SandboxEndpoint,
    *,
    trajectory_id: str,
    session_id: str,
    messages: list[dict[str, Any]],
    metadata: dict[str, Any] | None = None,
    turn_id: str | None = None,
) -> dict[str, Any]:
    """Submit an agent turn asynchronously and poll until it settles.

    A stable ``turn_id`` is generated once (when the caller does not supply
    one) and reused across the whole submit retry cycle, making the submit
    POST idempotent: a retried submit re-attaches to the same server-side
    turn instead of starting a second execution.
    """
    # [1] 为这次提交准备编号；下面的提交重试继续使用同一个编号。
    if turn_id is None:
        turn_id = f"turn-{uuid4().hex}"
    call_mode = self._resolve_call_mode()  # 当前默认得到 "async"。

    # [2] 向沙箱内 BlackboxServer 提交题目消息。
    submit_response = await self._post_agent_with_retry(
        endpoint,
        f"/v1/sessions/{session_id}/messages",
        json={
            "turn_id": turn_id,            # 本次 Agent 调用的编号。
            "mode": call_mode,            # 决定提交后怎样等待结果。
            "messages": messages,         # 真正提交的题目消息。
            "metadata": metadata or {},
        },
        operation="call_agent",           # 提供给请求辅助层的操作名称。
        trajectory_id=trajectory_id,
    )
    if call_mode == "sync":
        # sync 模式：服务端让这次 HTTP 请求等待到执行结束。
        # 当前选择的 async 路径不进入这个分支。
        return submit_response.json()

    # [3] async 模式：提交回复不是最终答案，还要查询这次调用的结果。
    submit_data = submit_response.json()
    idempotent_replay = bool(submit_data.get("idempotent_replay", False))
    return await self._poll_turn(
        endpoint,
        trajectory_id=trajectory_id,
        session_id=session_id,
        turn_id=turn_id,                    # 查询同一个会话下的同一次调用。
        idempotent_replay=idempotent_replay,
    )  # 等到最终结果后，才将字典交回上层；失败可能抛异常。
```

**1. turn_id 标识哪件事**

session_id 对应已有会话，turn_id 对应该会话中这一次提交的 Agent 调用。一次 Agent 调用内部可能多次请求模型，不能把 turn_id 直接理解为每次模型推理请求的编号。

同一次提交的重试保留相同 turn_id，供服务端识别重复请求。重新调用本函数且仍未提供 turn_id，则会生成新的编号；它不是全局自动识别所有重复任务的机制。

**2. 提交回复和最终结果有什么区别**

1. 默认 async 模式下，服务端返回 HTTP 202，表示它接受了这次提交；Agent 可能还在运行。
2. _poll_turn 继续按 session_id 与 turn_id 查询。未完成时等待，成功提交结果时返回字典，终止失败状态则报错。
3. Paddock 原样返回这个字典，generate 将它保存为 call_payload；不是把最初的 202 回复当作答案。

**从服务端后台链读回来时，接在 submit_data = submit_response.json()。** _post_agent_with_retry 收到提交的 HTTP 响应就返回；后台 _run_turn 的完成不是它的等待条件。此前深入服务端是为了理解结果怎样产生，读完后切回本函数，再进入 _poll_turn 看结果怎样被领取。

因此，这里的 **async 不表示调用方发出任务就立即结束**。外层仍然在 await 本函数，等待的是最终调用结果。

正常返回字典中可以包含 outputs、backend、usage、会话与调用标识等字段，具体由下层结果构造。它还不是奖励或训练 Sample；如何从中得到 agent_response 属于返回 generate 后的下一段。

**3. 接下来从哪里继续**

| 位置 | 先读什么、在哪里停 |
| --- | --- |
| _post_agent_with_retry 函数卡 | 当前先进入这一直接调用：对齐 messages 路径、正文及 HTTP 响应，再找服务端接收路由 |
| api.sessions.send_message 函数卡 | 想看服务端为何返回 202 时，进入匹配路由，定位 submit_turn 即可 |
| _poll_turn 函数卡 | 已沿服务端执行链返回，本轮从这里看查询、等待与状态判断；完成后返回本函数 |
| 返回 Paddock.call_agent | 沿 return 返回 generate:267，继续成功结果处理 |

当前先读清本函数的三个动作，不提前为表中所有下游函数建卡。

</details>

<details>
<summary id="card-blackboxserverclient-_post_agent_with_retry"><code>BlackboxServerClient._post_agent_with_retry</code></summary>

`dressage/paddock/blackbox/client.py`

**使用场合**　call_agent 已准备好调用编号、题目消息和提交模式，现在将它们发送给沙箱内的 BlackboxServer。

**具体内容**　拼接请求地址，传入正文、请求头及重试配置，委派公共 POST 函数发送并等待回复。

**本场景的输入与输出：沿完整函数看交接**

当前仍选默认 async 模式。endpoint 是沙箱服务入口；path 是本次会话的 messages 路径；json 是上面已经组装的字典。本函数没有重新生成 turn_id，也不改写题目内容。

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
    # [1] 取得尝试次数、初始等待、最大等待和随机抖动配置。
    max_attempts, initial_delay, max_delay, jitter_fraction = self._retry_config()
    # [2] 把地址、正文、请求头和配置交给公共 POST 函数。
    return await post_json_with_retry(
        self._client,
        f"{endpoint.url.rstrip('/')}{path}",  # 沙箱服务地址 + 本次 messages 路径。
        json=json,                           # turn_id、mode、messages、metadata。
        operation=operation,                 # 本次操作名称为 call_agent。
        trajectory_id=trajectory_id,         # 给下层日志等上下文使用。
        max_attempts=max_attempts,
        initial_delay=initial_delay,
        max_delay=max_delay,
        jitter_fraction=jitter_fraction,
        log_prefix="blackbox server",
        logger=logger,
        headers=endpoint.headers,
    )  # [3] 正常返回同一个 httpx.Response；失败可能继续抛出异常。
```

下层真正发请求的语句是：

```python
response = await client.post(url, json=json, headers=headers)
```

因此，这里等待并交回的是 **HTTP 响应对象**。按当前默认 async 路径，正常的提交回复是 202，表示请求已被接受；它不等于 Agent 的最终答案。call_agent 之后还会调用 `_poll_turn` 等待执行结果。

重试的具体动作在 post_json_with_retry 中执行，只针对配置允许的失败；不能理解为所有异常都会无限重试。本次不展开完整退避算法。

**从本次发送定位接收端**

1. **看路径：** 本次是 `/v1/sessions/{session_id}/messages`，与前一步注册使用的 `/v1/rollout/register` 不同。
2. **看 HTTP 方法：** 下层调用 client.post，所以找同路径的 POST 路由。
3. **找到接收函数：** api.sessions.send_message 函数卡。

```python
# 服务端对应的路由定位；这里只展示声明，不是完整处理函数。
@router.post("/v1/sessions/{session_id}/messages")
async def send_message(session_id: str, request: Request, payload: MessageRequest):
    ...
```

这是下一处阅读入口。运行时，服务端在客户端 await 等待期间处理请求；不是客户端收到回复后才执行接收函数。

**读完返回：** call_agent 的 submit_response。当前路径会解析提交回复，然后进入 `_poll_turn`。服务端接收函数现已单独建卡；后台执行仍保留源码导航。

本步问题、未知与依据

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
<summary id="card-send_message"><code>send_message</code></summary>

`blackbox_server/api/sessions.py`

**使用场合**　客户端向 `/v1/sessions/{session_id}/messages` 发送 POST。FastAPI 匹配这条路由，将请求交到本函数。

**具体内容**　取出已有的 BlackboxServer；当前 async 分支检查 turn_id，调用 submit_turn，再把提交记录组织成 HTTP 202 回复。

**本场景的输入与输出：沿完整函数看交接**

下面保留完整函数，只添加注释。session_id 来自 URL；request 是 HTTP 请求对象；payload 是正文解析得到的 MessageRequest，包含 mode、turn_id、messages 等字段。

```python
@router.post("/v1/sessions/{session_id}/messages")  # 匹配客户端发来的 POST。
async def send_message(session_id: str, request: Request, payload: MessageRequest):
    # 取得应用启动时已有的服务对象，不在这里新建沙箱或 Agent。
    server = request.app.state.server
    if payload.mode == "async":  # 当前默认走这个分支。
        # 异步提交需要编号，客户端后续才能查询同一次调用。
        if payload.turn_id is None:
            raise ApiError(
                400,
                "request_error",
                "turn_id is required for async submissions.",
                details={"session_id": session_id},
            )
        # 统计当前在处理的 HTTP 请求；不会在这里等待 Agent 全部执行结束。
        async with server.request_scope():
            submission = await server.submit_turn(session_id, payload)

        # 把提交记录组织成回复，保留会话、调用编号和当前状态。
        response = TurnSubmitResponse(
            request_id=request.state.request_id,  # 当前 HTTP 请求编号。
            session_id=session_id,
            instance_id=submission.instance_id,
            turn_id=submission.turn_id,
            status=submission.status,
            idempotent_replay=submission.idempotent_replay,
        )
        # 返回“已接受/已识别这次提交”，不是返回最终答案。
        return JSONResponse(status_code=202, content=response.model_dump(mode="json"))

    # sync 模式走下面的等待路径；本轮先不展开。
    # 这个 server.send_message 是服务对象方法，与当前路由函数不同。
    async with server.request_scope():
        response = await server.send_message(session_id, payload)
    response.request_id = request.state.request_id
    return response
```

**1. 先分清 request_scope 与 submit_turn**

```python
async with server.request_scope():  # 管理这个请求处理区段的进入和离开。
    submission = await server.submit_turn(session_id, payload)  # 提交 Agent 任务。
```

执行顺序是：

1. 进入 request_scope，把正在处理的请求数加一。
2. 执行里面的 submit_turn，取得提交记录。
3. 离开 request_scope，在 finally 中把请求数减一；为零时发出“已无在途请求”的信号。

request_scope 的完整实现很短，作为理解外层包装的前置保留在这里：

```python
@asynccontextmanager
async def request_scope(self) -> AsyncIterator[None]:
    async with self._request_counter_lock:  # 只保护计数变更。
        self._active_requests += 1
        self._no_inflight_requests.clear()
    try:
        yield  # 这里执行调用方 async with 块里的 submit_turn。
    finally:
        async with self._request_counter_lock:
            self._active_requests -= 1
            if self._active_requests == 0:
                self._no_inflight_requests.set()
```

计数锁没有一直包住 Agent 的执行。这个计数用于服务关闭等请求管理，不能当作正在运行的 Agent 数量。submit_turn 返回后，后台任务可以继续运行，而本次请求处理区段已经退出。

来源：[BlackboxServer.request_scope:140](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/core/server.py#L140)。本轮只作前置解释，不扩展为完整服务关闭流程。

**2. submit_turn 返回什么**

它返回一份提交记录，说明识别了哪个 turn、当前状态是什么、是否复用了已有提交。本轮先把它视为“安排执行后给出的记录”；真正的后台执行由下层负责。

`await server.submit_turn(...)` 等待的是这个提交过程，不是等待 Claude 完整解题。首次正常提交会安排后台任务；重复提交则可能复用已有记录，状态由 submission 提供。

**3. HTTP 202 怎样回到客户端**

1. 这里构造 JSONResponse，把 TurnSubmitResponse 编码成 JSON 正文。
2. 客户端的 HTTP 调用收到 `httpx.Response`，由 `_post_agent_with_retry` 交回 call_agent 的 submit_response。
3. call_agent 解析正文，然后进入 `_poll_turn` 查询最终结果。

因此，服务端的 JSONResponse 与客户端的 httpx.Response 是同一次 HTTP 交接两端的对象；都不能在当前 async 提交阶段直接理解成 Agent 答案。

**4. 下一处看哪里**

**下一处是 BlackboxServer.submit_turn 函数卡**，先看它怎样记录并安排这次调用，再回到本函数的 submission。当前 async 路径不进入下方的 server.send_message 同步分支。

本函数负责接收、委派和回复；此处还没有展开实际启动 Claude CLI 的实现。

</details>

<details>
<summary id="card-blackboxserver-submit_turn"><code>BlackboxServer.submit_turn</code></summary>

`blackbox_server/core/server.py`

**使用场合**　HTTP 路由收到题目消息，在 request_scope 中调用本函数。

**具体内容**　检查会话与提交是否可用，识别重复调用；首次提交时保存记录、创建后台 Task，返回提交信息。

**本场景的输入与输出：先看首次正常提交**

先用一次题目请求理解它：客户端已经说“请让 Agent 处理这段题目”。submit_turn 接住这份请求，检查能否接收，记录题目并安排后台处理，再告诉调用方“这次提交的编号和状态是什么”。它返回的不是题目的答案。

这里会出现四份不同的东西：

1. **TurnRecord**：留在服务端，记住题目、调用编号和当前状态。
2. **asyncio.Task**：留在服务端，让 _run_turn 在后台推进 Agent 执行。
3. **asyncio.Event**：给查询这次调用的人一个通知，告诉它可以结束等待、再读取状态和结果。
4. **TurnSubmission**：返回给路由，随后组成 HTTP 202 回复，告诉客户端本次提交已被接收。

当前假设注册已完成、会话可用、没有相同 turn，也没有另一个正在执行的 turn。下面是正常路径节选，省略检查和异常包装；完整函数保留在文末。

**1. 找到会话，检查能不能提交**

1. 确认服务已 Ready，消息格式与绑定的 session_id 符合要求。
2. 取得注册阶段已经保存的 session 及它的锁。
3. 在会话锁内检查状态、次数、重复编号和其他正在执行的调用。

核心的数据来路是：

```python
bound_session_id = self._require_bound_session_match(session_id)
session = await self._session_store.get(bound_session_id)
session_lock = await self._session_store.get_lock(bound_session_id)

# 以下编号与指纹处理位于原函数的会话锁内。
effective_turn_id = self._resolve_turn_id(session, request.turn_id)
request_fingerprint = message_request_fingerprint(request.messages)
existing = session.turn_ledger.get(effective_turn_id)
```

这里的会话锁用于同一会话的提交协调，不是外层 request_scope 的请求计数锁。

**2. 登记这次调用，创建后台 Task**

```python
now = utcnow()
session.turn_ledger[effective_turn_id] = TurnRecord(
    turn_id=effective_turn_id,
    request_fingerprint=request_fingerprint,
    status=TurnStatus.QUEUED,             # 当前先记为排队/已提交。
    request_messages=request.messages,   # 保存本次题目消息。
    created_at=now,
    updated_at=now,
)
# 给本次调用保留一个完成通知对象。
self._turn_events[(bound_session_id, effective_turn_id)] = asyncio.Event()
# 交给事件循环调度，不需要等以后有人 await task 才开始。
task = asyncio.create_task(
    self._run_turn(bound_session_id, effective_turn_id, request)
)
self._active_turn_tasks[bound_session_id] = task  # 保存 Task，供后续管理。
```

本函数安排的是 `_run_turn`。真正调用 Agent 适配器发生在该后台协程中；不是返回 HTTP 202 之后，客户端才重新发出一条启动命令。

**2.1 Task、Event 与调用记录为什么分开**

| 对象 | 负责什么 | 本仓库怎样使用 |
| --- | --- | --- |
| `asyncio.Task` | 后台执行的句柄，供查询是否结束、请求取消等操作使用 | `_active_turn_tasks[session_id]` 保存正在执行的任务；取消接口可以找到它并调用 task.cancel() |
| `asyncio.Event` | 通知等待者停止等待，再去读取当前结果 | `_turn_events[(session_id, turn_id)]` 对应一次调用；查询接口等待它，执行或取消逻辑设置它 |
| `TurnRecord` | 保存业务状态、题目消息、结果或错误 | `session.turn_ledger[turn_id]` 是查询实际结果的位置；Event 本身不保存答案 |

**create_task 会安排运行；await task 是等待它结束。** 事件循环调度到这个 Task 时，后台函数就可以继续执行，不需要等另一个地方显式 await task 才启动。

**2.2 为什么查询结果时不直接等执行 Task**

设想 Agent 还在解题，而一次 HTTP 查询最多只想等待一段时间。查询超时应当返回当前状态，让客户端之后继续查询；不应该因此把 Agent 一起取消。

当前 [get_turn](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/core/server.py#L737) 等的是 Event：

```python
# get_turn 的实际等待片段：超时只结束本次通知等待。
with contextlib.suppress(asyncio.TimeoutError):
    await asyncio.wait_for(event.wait(), timeout=clamped)
# 后面再次读取 turn_ledger 中的 record，组织当前状态和结果。
```

执行端 [_run_turn](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/core/server.py#L704) 在 finally 中设置 Event，并按当前任务身份清理 `_active_turn_tasks`。显式取消时，另一处代码会对真正的执行 Task 调用 cancel。

1. **Task 负责执行和执行生命周期。** 保存它是为了能管理这次运行，不是用它保存题目答案。
2. **Event 负责通知。** 多个查询可以等同一个通知；一次查询超时或取消不会经这个等待直接取消执行 Task。
3. **Record 负责结果。** 被唤醒后还要检查状态，Event 被设置不表示一定成功，也可能对应失败或取消。

这不是 Python 强制必须使用两个对象；也可以设计基于 Task 的等待，但要另行处理超时/取消的传播。本实现通过 Event 把查询等待和执行控制分开。本轮读懂这个分工即可，不必继续展开完整状态机。

**Event 可以先理解为一个“带等待能力的开关”。** 初始是关闭状态；调用 event.wait() 的协程等着；event.set() 将其打开，等待者便可以继续，之后的 wait() 也能直接通过。它不是启动或暂停执行 Task 的开关，也不存放题目答案。本例用它表示“可以结束等待，再检查调用记录”。

**3. 返回提交记录**

```python
return TurnSubmission(
    turn_id=effective_turn_id,
    status=TurnStatus.QUEUED,
    idempotent_replay=False,              # 本次新建，未复用旧提交。
    instance_id=self._response_instance_id(),
)
```

路由将这份记录赋给 submission，再构建 HTTP 202 回复。记录说明“提交了哪次调用”，不含 Agent 最终答案；客户端后续按同一个 turn_id 查询执行结果。

**必须保留的重复与冲突边界**

1. **相同 turn_id、相同消息指纹**：返回已有调用的记录，不再创建一个后台 Task。
2. **相同 turn_id、不同消息指纹**：报冲突，不能把另一个请求当作原调用。
3. **不同 turn_id，但当前会话已有活跃调用**：报冲突，不能在同一个会话里同时提交另一个活跃 turn。

上述判断均由实际代码完成，不能只凭客户端复用 turn_id 就假定去重已生效。

</details>

<details>
<summary id="card-blackboxserver-_run_turn"><code>BlackboxServer._run_turn</code></summary>

`blackbox_server/core/server.py`

**使用场合**　submit_turn 已记录题目、准备 Event，并创建运行本函数的后台 Task。

**具体内容**　将调用标记为执行中，把题目交给已注册的 Agent 适配器；保存结果或错误，最后设置 Event 并移除自己的活跃 Task 登记。它不只是记录运行，而是负责推进这次执行和收尾。

**本场景的输入与输出：沿正常路径读三段**

输入沿用已有的 session_id、turn_id 和 MessageRequest。request.messages 是题目消息，self._adapter 是注册阶段已经准备好的适配器；本例为 ClaudeCodeAdapter。

**本函数正常返回 None。** 结果保存在会话记录中，Event 只负责通知。以下片段按真实执行顺序摘取；完整函数和失败分支在文末保留。

**1. 找到调用记录，标记为执行中（585–596）**

```python
session = await self._session_store.get(session_id)
session_lock = await self._session_store.get_lock(session_id)
# 原函数从这里进入外层 try；finally 会处理通知和 Task 登记清理。
if session is None or session_lock is None:
    return

async with session_lock:
    record = session.turn_ledger.get(turn_id)
    if record is None or record.status != TurnStatus.QUEUED:
        return  # 只接手仍处于 QUEUED 的本次调用。
    record.status = TurnStatus.INFLIGHT  # 从已提交，变成正在执行。
    record.updated_at = utcnow()
```

这里继续使用 submit_turn 建立的 TurnRecord，没有重新创建一个业务任务。离开这个 with 后会话锁已释放，不会持有它等待整次 Agent 执行。

**2. 把题目交给 Agent 适配器，等待结果（598–611）**

第 1 段把已有记录从 QUEUED 改为 INFLIGHT；这里把题目交给具体 Agent。此前从这里进入适配器；回看时只需对上末尾的 adapter_response 和 outcome，再进入第 3 段。

**从适配器返回时的阅读入口：** 下面 await 正常完成后，adapter_response 接住 send_message 返回的对象，outcome 暂存这份成功结果。随后跳到第 3 段的成功分支，先不逐项阅读中间的异常分类。

```python
turn_context = TurnContext(
    turn_id=turn_id,                                  # 本次调用的编号。
    request_fingerprint=record.request_fingerprint,   # 本次请求的识别资料。
    metadata=request.metadata,
    deadline_seconds=self._effective_config.backend_timeout,
)

# 正常成功路径；原函数会另外处理取消、超时和后端异常。
adapter_response = await self._wait_for_backend_call_excluding_pause(
    self._adapter.send_message(session, turn_context, request.messages),
    timeout=self._effective_config.backend_timeout,
)
outcome = ("commit", adapter_response, None)  # 暂存成功结果，准备写入记录。
```

1. TurnContext 把本次调用的编号、附加资料和执行预算交给适配器。
2. `self._adapter.send_message(...)` 生成执行协程，由外层等待辅助函数调度并等待；该辅助函数还处理暂停与超时预算，本轮先按接口理解。
3. 适配器负责具体 Agent 的执行，成功后交回 adapter_response。当前 _run_turn 本身没有直接启动 CLI 子进程。

这里的 send_message 是注册时选中的 Agent 适配器方法，不是此前 HTTP 路由的同名函数。当前场景对应 ClaudeCodeAdapter.send_message。外层 `_wait_for_backend_call_excluding_pause` 管调度等待与预算，内层适配器管 Agent 执行；想追踪具体 Agent 行为时，下一处优先进入适配器，等待外壳先保留职责与返回关系。

这个对象来自 Step 005：register 中 `create_adapter(request.blackbox_type)` 在本例返回 ClaudeCodeAdapter，随后保存为 `self._adapter`。因此上面的方法调用会进入 claude_code.py；对象来路与 self 的变化已补在子卡开头。

**3. 保存结果，再设置 Event 通知等待者（675–710）**

下面是成功提交分支节选：

```python
async with session_lock:
    record = session.turn_ledger.get(turn_id)
    if record is None or record.status != TurnStatus.INFLIGHT:
        return  # 期间若已被取消/中止，不再把它覆盖为成功。
    if outcome[0] == "commit":
        adapter_response = outcome[1]
        session.backend_session_id = adapter_response.backend_session_id
        session.conversation_history.extend(request.messages)
        session.conversation_history.extend(adapter_response.outputs)
        session.trace_events.extend(adapter_response.trace_events)
        session.turn_count += 1
        session.updated_at = utcnow()
        record.status = TurnStatus.COMMITTED  # 本次结果已提交。
        record.response = adapter_response   # 真正的结果保存在这里。
        record.updated_at = utcnow()
```

随后进入外层 finally。以下是 finally 的完整内容：

```python
event = self._turn_events.get((session_id, turn_id))
if event is not None:
    event.set()  # 打开通知开关，让等待者继续检查记录。
current = asyncio.current_task()
if self._active_turn_tasks.get(session_id) is current:
    self._active_turn_tasks.pop(session_id, None)  # 只移除自己的活跃登记。
```

1. **锁内取记录并保存结果。** session_id 和 turn_id 已经存在；session.turn_ledger.get(turn_id) 取得本次调用的 TurnRecord。成功分支更新会话历史，将 AdapterResponse 存入 record.response，并标记 COMMITTED。这里不是生成新的 session_id；保存的 backend_session_id 来自适配器返回值。
2. **锁外取得 Event 并发出通知。** self._turn_events.get((session_id, turn_id)) 找到本次调用的通知对象，event.set() 唤醒等待者。Event 不携带答案，也不表示一定成功；失败或取消路径也会走到通知。
3. **最后移除自己的活跃登记。** asyncio.current_task() 取得正在执行本函数的 Task；先用 get(session_id) 确认表中仍是它，再 pop 移除该项，避免误删后续任务的登记。本次 TurnRecord 和结果仍保留；pop 不是取消 Task 或销毁沙箱。

这正好接回上一段的分工：**Task 管执行，Event 管通知，TurnRecord 保存状态和结果。** 查询端通过 get_turn 读取记录，再由客户端的 _poll_turn 把结果交回 call_agent。

</details>

<details>
<summary id="card-claudecodeadapter-send_message"><code>ClaudeCodeAdapter.send_message</code></summary>

`blackbox_server/adapters/claude_code.py`

**使用场合**　服务端后台 _run_turn 已经拿到题目，将本次调用交给注册时选中的 ClaudeCodeAdapter。

**具体内容**　取出用户消息，确定新建还是续接 Claude 会话，标记代理请求归属，组织 CLI 运行并返回整理好的结果。

**本场景的输入与输出：按四个动作阅读**

输入是已有会话资料、这次 turn 的资料和题目消息。当前正常路径只允许一条非空的 user 消息。正常输出是 AdapterResponse；它会交给 _run_turn 写入调用记录，不是直接返回 Slime Sample。

下面是原函数的正常路径节选。检查与失败分支的完整源码保留在文末；各片段不能当作彼此独立的完整函数运行。

**1. 取出这次题目**

```python
message = new_messages[0]  # 此前已检查只有一条消息。
# 随后检查 message.role 是 user，message.content 非空。
```

本次真正交给 CLI 的题目文本是 message.content。健康、消息数量和格式检查先按入口条件理解，不要求逐个进入辅助函数。

**2. 准备 Claude 会话和本次请求归属**

```python
had_backend_session = session_context.backend_session_id is not None
backend_session_id = (
    session_context.backend_session_id or self._stable_backend_session_id()
)
session_state = ClaudeCodeSessionState(
    backend_session_id=backend_session_id,
    resume=had_backend_session,  # 有已有 Claude 会话则准备续接。
)

if self._proxy is not None:
    await self._proxy.open_turn(
        turn_context.turn_id, backend_session_id=backend_session_id
    )
```

1. backend_session_id 用于 Claude 后端会话；不把它与外部 session_id、当前 turn_id 当作同一字段。
2. resume 表明本次是否续接已有 Claude 会话。
3. self._proxy 是 initialize 时已经准备的本地 RolloutLLMProxy。open_turn 标记当前调用归属，不是在这里重新启动外部 Dressage Proxy。

**3. 启动并等待本次 CLI 运行**

首轮已经走过的阅读路径保留如下；本次从同一个调用处进入子卡补读模型请求：

1. 此前先整体说明 send_message 的各段职责；第 1、2 段负责取题目和准备会话，并不表示其中每个辅助函数都已深入阅读。
2. 随后从第 3 段上半部分的 self._run_claude_turn 调用进入子函数，展开了 CLI 启动、stdout 收集和结果返回。
3. 首轮随后回到第 3 段下半部分：正常路径中，等待器将 Task 的结果交给 outputs、trace_events、usage，再继续第 4 段。

**从这里进入 _run_claude_turn 第 1–2 段**：先接启动参数与进程，再沿该卡的模型请求补读入口跨 HTTP 进入 Proxy。读完仍沿原返回路径回来。

```python
# 下钻位置对应上方链接；create_task 安排这个协程执行。
task = asyncio.create_task(
    self._run_claude_turn(
        user_text=message.content,
        turn_context=turn_context,
        session_state=session_state,
    )
)

# 整次 CLI 运行完成后，在这一行接住 Task 的三项结果。
# 等待器还处理代理报告的步数限制；本轮先不进入其内部。
# 运行期间的模型请求，在 _run_claude_turn 的进程启动段接读。
outputs, trace_events, usage = await self._await_backend_task_or_proxy_max_steps(
    task,
    session_context=session_context,
    proxy=self._proxy,
)
```

首轮在这里对上“下层返回三项结果 → 这一行接住 → 第 4 段使用”。上面的先后是阅读顺序；实际运行时，Task 的执行与这里的等待是配合进行的。

模型请求发生在 CLI 运行期间。就地进入 _run_claude_turn 的进程启动与模型请求补读；本等待器只负责 CLI Task 的结果或步数限制通知，具体 HTTP 路径在子卡接读。整次 CLI 运行结束后，回到这里接住三项结果，再继续第 4 段。

**4. 等代理请求收尾，返回结果并清除本次绑定**

上一段 await 正常返回后，outputs、trace_events、usage 已经取得。现在继续同一个 send_message，先看下面 drain_turn 的用途，再看这三项结果怎样放进 AdapterResponse；本轮先不进入代理与等待器的内部实现。

```python
if self._proxy is not None:
    await self._proxy.drain_turn(
        timeout=self._remaining_timeout(
                deadline, operation="wait for rollout proxy drain"
        )
    )
    await self._raise_if_proxy_context_overflow()
    await self._raise_if_proxy_rollout_invalidated()

session_context.backend_session_id = backend_session_id
success = True
return AdapterResponse(
    outputs=outputs,
    trace_events=trace_events,
    usage=usage,
    backend_session_id=backend_session_id,
)
```

1. drain_turn 等待本次在途代理请求收尾，并检查代理报告的失败。
2. 保存 Claude 会话编号，供后续调用续接。
3. 返回 outputs、trace_events、usage 与后端会话编号，交给 _run_turn 保存。
4. return 真正交回之前仍会执行 finally：再次处理代理请求收尾，随后 clear_turn 清除本次代理绑定。不是在这里销毁整个沙箱。

这些 CLI 输出整理结果，与之后从 Dressage Proxy 读取的训练轨迹不是同一份返回值；此处不继续展开训练数据转换。

</details>

<details>
<summary id="card-claudecodeadapter-_run_claude_turn"><code>ClaudeCodeAdapter._run_claude_turn</code></summary>

`blackbox_server/adapters/claude_code.py`

**使用场合**　上层已经选好 Claude 后端会话、取出题目文本，将本函数作为后台 Task 运行。

**具体内容**　准备工作目录与日志，组成 CLI 参数和环境，启动进程，读取输出、等待退出，再整理结果。

**本场景的输入与输出：按四个动作阅读**

当前仍是已完成 initialize 的 ClaudeCodeAdapter。此前保存的 binding、options 和 compiler 在这里实际使用；这里不再创建 Pod 或安装 Claude。

代码由沙箱内 BlackboxServer 的适配器执行，所以它启动的是该沙箱中的 Claude 子进程。Claude 如何进行多轮推理与工具决策，属于运行起来的 CLI 内部逻辑。

以下是正常路径节选，检查和错误分支在完整源码中保留。

**1. 取得工作目录、日志和启动材料（543–554）**

```python
runtime_dir = Path(self._binding_context.binding.runtime_dir)
logs_dir = runtime_dir / "logs"
workspace_dir = Path(
    self._options.working_directory or runtime_dir / "workspace"
)
if self._stdout_handle is None:
    self._stdout_handle = open(logs_dir / "claude_code.stdout.log", "ab")
if self._stderr_handle is None:
    self._stderr_handle = open(logs_dir / "claude_code.stderr.log", "ab")

args = self._compiler.build_cli_args(user_text, session_state)  # 生成参数列表。
env = self._compiler.build_env(self._proxy_port, runtime_dir)  # 生成进程环境变量。
```

1. 工作目录优先使用显式配置，没有则使用本次 runtime 下的 workspace。
2. 两个日志文件用来保留 Claude 的标准输出和标准错误。
3. 参数生成器将 user_text 放在 `-p` 后，还会带上 stream-json、模型、settings，以及新会话或 resume 参数。
4. 环境变量包含本次配置目录和 `ANTHROPIC_BASE_URL`，后者指向沙箱内已经启动的本地模型代理。不是在这里重新选择或启动外部 Proxy。

当前只需知道两个生成器产生什么，不逐个阅读所有参数。

参数中的 `--output-format stream-json` 要求 CLI 输出结构化事件；模型请求仍经过配置的代理。

**2. 真正启动 Claude 进程（556–573）**

```python
process = await asyncio.create_subprocess_exec(
    *args,                         # 程序路径及参数；题目已包含在参数中。
    cwd=str(workspace_dir),         # Claude 在这个工作目录中运行。
    env=env,                       # 使用本次准备好的环境变量。
    stdout=asyncio.subprocess.PIPE, # Python 从管道读取标准输出。
    stderr=self._stderr_handle,     # 标准错误直接写入日志文件。
    limit=_CLAUDE_CODE_STDOUT_STREAM_LIMIT,
    start_new_session=True,         # 操作系统进程会话，不是聊天 session_id。
)
self._process = process
self._process_group_id = process.pid
(runtime_dir / "run" / "claude_code.pid").write_text(
    str(process.pid), encoding="utf-8"
)
```

**这个 await 已启动 Claude CLI 子进程，并返回 Python 的进程管理对象 process，不表示 Claude 已经做完题目。** 后面用 process.stdout 读输出、用 process.wait() 等待这个子进程退出，不是又创建了第二个 CLI 进程。

self._process 和 PID 用于后续管理进程；limit 是读取流的缓冲限制，不能理解为整次输出最多只能有这么多内容。

**运行期间的模型请求 · 2026-11-14 补读入口**

从 send_message 第 3 段的调用处 来到这里：上面第 1 段已给出 ANTHROPIC_BASE_URL，第 2 段已启动 Claude CLI。现在沿这个进程的模型 HTTP 请求，切换到 Proxy 接收端。

```text
send_message: create_task(_run_claude_turn(...))  # 安排 Python 协程，不发送模型 HTTP。
  ├─ send_message：_await_backend_task_or_proxy_max_steps 等待执行结果或步数限制
  └─ _run_claude_turn: create_subprocess_exec(...)  # 启动外部 Claude CLI 进程。
       └─ Claude CLI 内部的网络客户端发出模型 HTTP 请求
            → [9.1] RolloutLLMProxy._build_app 内的 _proxy
            → [9.2] RolloutLLMProxy._handle_proxy
            ← 模型响应返回 CLI，CLI 可以继续工作
```

这里是**跨 HTTP 的阅读切换**，不是本函数直接调用 Proxy，也不是等待器里藏着发送代码。CLI 请求与本函数读取 stdout 可以交错进行；本段放在第 2、3 段之间表达阅读次序，不增加实际程序的先后依赖。

| 对应 scope 3.2 的入口 | 从哪里进入、读完回哪里 |
| --- | --- |
| 9.1 HTTP 接收：_build_app 内的 _proxy | 当前补读入口：CLI 直接请求已有本地代理，接收函数委派到 _handle_proxy；本轮不经过 Harbor Gateway |
| 9.2 请求处理：RolloutLLMProxy._handle_proxy | 已讨论请求转换与归属主干；接着按 scope 的 9.2a–9.2e 追发送、上游生成、单步记录和响应回程，再回本卡 |
| 9.3 返回当前卡：第 3 段读取输出 → 第 4 段整理结果 | 模型响应先回 CLI；继续读本协程怎样收集输出、等进程退出，再把三项结果交回 send_message |

本补读也承接 Step 014 留出的公共 Proxy 内容。Topic 01 原生路线与 Harbor 路线复用同一套代理实现；这里只保留一份后续解释，不新增 Step 018，也不改写旧首轮完成记录。

管道原理和可运行小例子见Python 怎样读取 CLI 的标准输出；读完回到下面第 3 段。

**3. 持续读取输出，再等待进程退出（575–594）**

这里读的是 Claude CLI 的结构化事件流，包括过程与结果事件。具体 JSON 例子、与模型 API 的区别见两条输出通道说明。

```python
events: list[dict[str, Any]] = []
assert process.stdout is not None
try:
    async for raw_line in process.stdout:
        self._stdout_handle.write(raw_line)
        self._stdout_handle.flush()
        line = raw_line.decode("utf-8", errors="replace").strip()  # 字节转文字，不是模型 token 解码。
        if not line:
            continue
        try:
            event = json.loads(line)  # 这里是 CLI 输出事件，不是 asyncio.Event。
        except json.JSONDecodeError:
            event = {"type": "stdout", "text": line}
        if isinstance(event, dict):
            events.append(event)
    returncode = await process.wait()  # 确认进程退出，取得退出码。
finally:
    if self._process is process:
        self._process = None
        self._process_group_id = None
```

1. 输出每来一行，先写日志，再尝试解析成 JSON 事件。
2. 非 JSON 文本包装成普通 stdout 事件；空行跳过。
3. 输出流结束后，继续等待进程退出。这里才取得 returncode。
4. finally 清除当前进程引用；清除引用本身不是终止进程操作，完整取消机制仍在外层按需查看。

这里的 decode 只做 bytes → str，json.loads 再把 JSON 文本转成字典；逐步例子已单独保存。

**4. 检查退出状态，整理结果返回（596–607）**

```python
if returncode != 0:
    # 原函数取 stdout/stderr 尾部及已有事件，组织错误后抛出。
    ...

return convert_claude_code_stream_events(turn_context.turn_id, events)
```

返回三项：

1. **outputs**：从 CLI 事件整理出的消息。
2. **trace_events**：带当前 turn_id 的事件记录。
3. **usage**：从事件中统计的 token、步骤和工具等用量信息。

退出码为 0 后，事件转换仍会检查 CLI 是否报告错误、是否存在可用输出，因此不能只凭进程退出码认定整个结果一定有效。具体事件转换先按此合同理解，不在本轮展开所有解析规则。

**区分当前函数与模型请求采集**

本函数处理 CLI 的启动和输出；模型 API 仍由 Proxy 处理和记录。需要回查 stdout 内容、Slime 对应位置或下一处观察入口时，看CLI 输出与模型 API。

</details>

<details>
<summary id="card-blackboxserverclient-_poll_turn"><code>BlackboxServerClient._poll_turn</code></summary>

`dressage/paddock/blackbox/client.py`

**使用场合**　客户端 call_agent 已提交题目，并收到 async 模式的提交回复。服务端可能仍在执行，需要继续查询结果。

**具体内容**　按会话和调用编号向 BlackboxServer 查询状态，未完成则继续查询，完成则返回结果，失败则抛异常。

**本场景的输入与输出：沿完整函数看三处**

输入沿用提交时的沙箱入口、会话 ID 和调用 ID。成功时返回调用结果字典，交回 call_agent，再经 Paddock 返回 generate 的 call_payload。下面保留完整函数，只添加中文注释。

```python
async def _poll_turn(
    self,
    endpoint: SandboxEndpoint,  # 沙箱内 BlackboxServer 的 URL 和请求 headers。
    *,
    trajectory_id: str,         # 传给请求辅助层，用于关联请求记录。
    session_id: str,            # 查哪个会话。
    turn_id: str,               # 查该会话中的哪次 Agent 调用。
    idempotent_replay: bool,    # 提交回复中的重复提交标记，带入最终结果。
) -> dict[str, Any]:
    # [1] 准备等待配置和查询地址，沿用已经提交的调用编号。
    poll_wait = _env_float(
        "DRESSAGE_BLACKBOX_AGENT_POLL_WAIT_SEC", 30.0, min_value=0.0
    )
    total_timeout = _env_float(
        "DRESSAGE_BLACKBOX_AGENT_POLL_TOTAL_TIMEOUT_SEC", 0.0, min_value=0.0
    )
    deadline = time.monotonic() + total_timeout if total_timeout > 0 else None
    url = f"{endpoint.url.rstrip('/')}/v1/sessions/{session_id}/turns/{turn_id}"
    while True:
        if deadline is not None and time.monotonic() >= deadline:
            raise TimeoutError(
                f"blackbox turn poll exceeded total timeout for "
                f"session_id={session_id} turn_id={turn_id}"
            )

        # [2] 发 GET 查询；wait 告诉服务端本次可以等待多久再回复。
        response = await self._get_turn_with_retry(
            url,
            params={"wait": poll_wait},
            operation="poll_turn",
            trajectory_id=trajectory_id,
            headers=endpoint.headers,
        )
        data = response.json()
        status = str(data.get("status") or "")

        # [3] 按状态决定：返回结果、报错，或继续下一次查询。
        if status == _TURN_COMMITTED:
            return self._committed_call_payload(data, idempotent_replay=idempotent_replay)
        if status in _TURN_ERROR_STATES:
            self._raise_turn_error(data, url)
        # queued / inflight (or unknown transient) -> keep polling.
        # 注意：具体的字符串 "unknown" 属于上面的失败状态，已经报错。
```

**1. 地址决定查询哪一次执行**

endpoint 指向沙箱内 BlackboxServer；session_id 与 turn_id 选中已有的调用记录。本函数发送 GET 查询，不会重新提交题目或再启动一次 Claude。

**2. 发出查询，等待这次 HTTP 回复**

这里进入 _get_turn_with_retry 函数卡，看查询怎样交给公共 HTTP 层。该方法正常返回后，从下面的正文解析继续。

默认传 wait=30。服务端若发现调用还在进行，可以等完成通知或等待到期再回复；调用提前完成时可以提前回复。客户端 await 的是这次 HTTP 查询，不是远端 Python Task；wait 也不是客户端固定睡眠间隔。

这接回前面见过的 Event：服务端 _run_turn 保存结果后设置完成通知，服务端 get_turn 可以等待该通知；客户端通过 HTTP 取得状态与结果。Event 本身没有跨网络传过来。

查询返回后，回到这里读取正文与状态，再进入第 3 段判断：

```python
data = response.json()
status = str(data.get("status") or "")
```

**3. 状态决定下一步动作**

| 服务端返回的 status | 本函数做什么 |
| --- | --- |
| queued / inflight | 尚未结束，进入下一轮查询 |
| committed | 结果已保存，整理结果字典并 return |
| failed / unknown / cancelled | 终止失败状态，抛出异常 |

成功分支进入 _committed_call_payload 函数卡；它整理好结果字典后，这里的 return 直接结束 _poll_turn。

当前实现对其他未识别的状态也继续循环；它们与具体失败状态字符串 unknown 要分开。这里的 status 是本次 Agent 调用的状态，不是 Pod 的运行状态。

</details>

<details>
<summary id="card-blackboxserverclient-_get_turn_with_retry"><code>BlackboxServerClient._get_turn_with_retry</code></summary>

`dressage/paddock/blackbox/client.py`

**使用场合**　_poll_turn 已经用沙箱地址、session_id 和 turn_id 拼好 URL，现在要发送一次状态查询。

**具体内容**　读取重试设置，将 URL、查询参数和请求头交给公共 GET 函数，等待并原样返回 HTTP 响应。

**本场景的输入与输出：沿完整函数看交接**

输入 URL 指向沙箱内 BlackboxServer 的 `/v1/sessions/{session_id}/turns/{turn_id}`。params 携带本次服务端等待参数；headers 沿用沙箱入口的请求头。输出是同一个 httpx.Response 对象，调用方再从中读取状态和结果。

以下保留完整函数，只添加中文注释：

```python
async def _get_turn_with_retry(
    self,
    url: str,                      # _poll_turn 已拼好的完整查询地址。
    *,
    params: dict[str, Any],         # 当前是 {"wait": poll_wait}。
    operation: str,                # 当前是 "poll_turn"，用于请求日志。
    trajectory_id: str,            # 日志中的关联标识。
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    # [1] 取得尝试次数、初始等待、基础退避上限和随机抖动设置。
    max_attempts, initial_delay, max_delay, jitter_fraction = self._retry_config()
    # [2] 真正的 GET 和重试循环在公共函数中。
    return await get_json_with_retry(
        self._client,
        url,
        params=params,
        operation=operation,
        trajectory_id=trajectory_id,
        max_attempts=max_attempts,
        initial_delay=initial_delay,
        max_delay=max_delay,
        jitter_fraction=jitter_fraction,
        log_prefix="blackbox server",
        logger=logger,
        headers=headers,
    )  # [3] 正常取得 HTTP 回复后交回 _poll_turn；失败可能抛出异常。
```

下层 get_json_with_retry 中，真正发请求的是：

```python
response = await client.get(url, params=params, headers=headers)
```

**两种“再试一次”要分开**

| 发生什么 | 谁负责下一步 |
| --- | --- |
| 请求遇到允许重试的连接/超时异常，或默认可重试的 HTTP 503 | get_json_with_retry 按次数和等待设置重试 GET |
| 请求成功，正文中的调用状态仍是 queued / inflight | 本函数返回 Response，外层 _poll_turn 解析后继续下一次查询 |
| 请求成功，正文中的调用状态是 committed | 本函数同样返回 Response，外层 _poll_turn 整理并返回调用结果 |

所以，HTTP 请求成功不等于 Agent 已经做完题目。本函数不检查正文中的任务状态，也不重新提交题目。

与之前 _post_agent_with_retry 的区别很小：之前发送 POST 正文，这次使用已拼好的 URL 发送 GET 查询参数；两者都补上重试配置，再返回 HTTP 响应。

</details>

<details>
<summary id="card-blackboxserverclient-_committed_call_payload"><code>BlackboxServerClient._committed_call_payload</code></summary>

`dressage/paddock/blackbox/client.py`

**使用场合**　_poll_turn 已解析查询回复，并确认 status 是 committed，调用结果已由服务端保存。

**具体内容**　从回复字典中选出调用标识、输出和用量等字段，加上提交阶段取得的重复提交标记，返回新的字典。这样异步查询得到的结果沿用原同步接口的返回结构。

**本场景的输入与输出：直接看完整函数**

data 是本次 GET 回复经 response.json() 得到的字典。idempotent_replay 来自此前的提交回复。下面仅增加中文注释；返回的整个字典就是本函数的输出。

这里的 data 是执行后的服务端回复，不是 generate 最初传入的 metadata 配置。会话与任务编号用于标识本次调用；outputs 保存实际输出，usage 保存用量，不能把整份结果都理解成预先确定的任务资料。

```python
@staticmethod
def _committed_call_payload(
    data: dict[str, Any],
    *,
    idempotent_replay: bool,
) -> dict[str, Any]:
    """Assemble a payload matching the legacy synchronous ``/messages`` body."""
    return {
        "request_id": data.get("request_id", ""),  # 请求标识，缺少时用空字符串。
        "session_id": data.get("session_id"),      # 当前会话。
        "instance_id": data.get("instance_id"),    # 任务实例。
        "turn_id": data.get("turn_id"),            # 本次 Agent 调用。
        "state": data.get("state"),                # 服务端会话状态。
        "idempotent_replay": idempotent_replay,     # 从提交阶段带来的重复提交标记。
        "outputs": data.get("outputs") or [],      # Agent 输出消息；缺少或为空时用空列表。
        "backend": data.get("backend"),            # 后端类型与后端会话等资料。
        "usage": data.get("usage"),                # 本次调用的用量资料。
    }
```

这里先记住三件事：

1. **只是选字段并整理字典。** 不发请求、不运行 Agent，也不把 outputs 自动提取成一段回答文字。
2. **不把所有查询字段原样返回。** 例如 status、error、时间戳没有放进结果字典；成功状态已经由外层检查。
3. **state 与 status 是不同字段。** state 是服务端会话状态，status 是本次调用状态；这里的 state 也不是前面 Paddock 返回的 SandboxState 环境访问资料。

</details>

<details>
<summary id="card-generate"><code>generate</code></summary>

`dressage/rollout/generate/blackbox_dispatch.py`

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
<summary id="card-rolloutllmproxy-_build_app-_proxy"><code>RolloutLLMProxy._build_app._proxy</code></summary>

[`blackbox_server/proxy/rollout_llm_proxy.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/proxy/rollout_llm_proxy.py#L403)

**使用场合**　Claude CLI 按 ANTHROPIC_BASE_URL 请求已启动的本地 Proxy；本轮是 Topic 01 原生路线，不经过 Harbor 集成的 Gateway。

**具体内容**　FastAPI 根据路由找到这个接收函数，把请求和路径交给 _handle_proxy，再交回它产生的响应。

**本场景的输入与输出**

例如 CLI 发出 `POST /v1/messages`，`request` 是这次 HTTP 请求对象，`path` 为 `v1/messages`。这里返回下游生成的 Response（也可能是 StreamingResponse），由 Web 框架经原 HTTP 请求返回 CLI。

完整路由与处理函数：

```python
@app.api_route(
    "/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"],
)
async def _proxy(request: Request, path: str) -> Response:
    return await self._handle_proxy(request, path)
```

`_proxy` 定义在 _build_app 内，沿用该 Proxy 实例的 self；它只委派，不在这两行里完成协议转换或模型生成。下一处是 _handle_proxy 函数卡，先从协议识别与请求转换读起。

响应先回到 CLI，CLI 可以继续工作；整次进程退出后，才回到 _run_claude_turn 的结果整理。

</details>

<details>
<summary id="card-rolloutllmproxy-_handle_proxy"><code>RolloutLLMProxy._handle_proxy</code></summary>

[`blackbox_server/proxy/rollout_llm_proxy.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/proxy/rollout_llm_proxy.py#L421)

**使用场合**　Claude CLI 已向本地 Proxy 发出模型请求；当前沿有效的 Anthropic Messages 请求阅读。

**具体内容**　将 Claude 的 Anthropic 请求转换成 OpenAI Chat Completions 请求，交给配置的上游 Dressage Proxy，并按 Anthropic 协议组织返回。

**本场景的输入与输出**

输入为一次 `POST /v1/messages` 的 request 与 path，正文是有效 JSON 对象。当前 Proxy 已绑定 session/instance，Adapter 已打开本轮 turn；上游地址也已在初始化时配置。返回 Response 或 StreamingResponse，经 HTTP 回到 CLI；不直接返回 AdapterResponse 或训练 Sample。

下面按同一 Anthropic 场景分三段，保留实际变量和调用。其他协议、日志、策略细节与失败处理见折叠源码；两种响应模式按请求体的 stream 字段分支，不能从 CLI 的 stdout 格式 stream-json 推断它。

**1. 识别 Claude 请求，选择上游并转换格式**

选定 Anthropic 分支的节选，初始化和 JSON 失败处理暂略：

```python
is_chat = self._is_chat_completion(request.method, path)
is_anthropic = self._is_anthropic_messages(request.method, path)  # 本例 POST /v1/messages 命中。
is_responses = self._is_openai_responses(request.method, path)
is_model_request = is_chat or is_anthropic or is_responses
upstream_url = (
    self._openai_chat_completions_upstream_url()  # 本链路中是 Dressage Proxy 的 chat/completions 地址。
    if is_anthropic or is_responses
    else self._join_upstream(path, request.url.query)
)

body_bytes = await request.body()
parsed_body = json.loads(body_bytes)
# 当前有效 JSON + Anthropic 分支：
original_anthropic_request = dict(parsed_body)
body_json = self._anthropic_messages_to_openai_chat_completion(
    original_anthropic_request
)  # 转换 JSON 协议字段；本行不执行模型推理。
original_stream = bool(original_anthropic_request.get("stream", False))
is_streaming = original_stream
```

`upstream_url` 的实际值由 upstream_origin/router_api_path 拼出；本场景指向上图的直接上游 Dressage Proxy。

**2. 接上当前 turn，整理上游正文和请求头**

```python
snapshot = await self._enter_chat_request() if is_model_request else None
turn_id = snapshot.turn_id if snapshot else None  # 接上已经打开的交互轮次。
# 原码检查步数上限；正常继续时可按配置调整 model/采样参数，并整理 stream_options。
original_request = original_anthropic_request  # 当前协议分支的原始正文。
if body_json != original_request:
    body_bytes = json.dumps(body_json, ensure_ascii=False).encode("utf-8")

headers = self._build_upstream_headers(
    request.headers,
    is_chat=is_model_request,
    is_anthropic=is_anthropic,
    turn_id=turn_id,
)  # 带上绑定的 session/instance 与本轮 turn 等上游归属信息。
```

原码还保存请求/工具摘要；这里先认请求归属和转发材料。模型交互如何写入上游 Session/StepRecord，后续接到 Dressage Proxy 时再读。

**3. 选择转发方法，取得适合 Claude 的响应**

**接下来按 scope 的 9.2a–9.2e 读**：先从下面流式分支进入 _stream_anthropic_messages_proxy，走到 HTTP 发送点，再跨到 Dressage Proxy 的生成/记录路径，最后回来读响应转换。当前选 stream=True，不同时展开普通响应分支。

```python
if is_anthropic and is_streaming:
    return await self._stream_anthropic_messages_proxy(
        upstream_url, body_bytes, headers, snapshot
    )  # 返回流式响应对象，流数据由其生成器继续提供。

if is_anthropic:
    return await self._plain_anthropic_messages_proxy(
        request.method, upstream_url, body_bytes, headers, snapshot
    )  # 普通响应路径。
```

这里第 605 行的 `return await self._stream_anthropic_messages_proxy(...)` 会先执行转发；经其第 1176 行调用 _send_stream_request，在第 1456 行 client.send 真正发出 HTTP。上层 _handle_proxy 此时尚未返回。

返回上层 _proxy 后，由 Web 框架把响应发回原请求的 CLI。一次模型响应结束后，CLI 可能继续调用工具/模型；整次 CLI 结束才接回 _run_claude_turn 的结果整理。

| 后续按需进入的真实函数 | 返回当前函数的位置 |
| --- | --- |
| _anthropic_messages_to_openai_chat_completion | 第 1 段 body_json 接住转换后的字典；内部字段转换未展开 |
| _enter_chat_request / _build_upstream_headers | 第 2 段接住 snapshot/headers，继续准备转发材料；内部暂缓 |
| _stream_anthropic_messages_proxy / _plain_anthropic_messages_proxy（未展开） | 第 3 段得到 Response，再原样返回 _proxy；具体发送与响应转换后续按选定分支读 |

本轮仅建立本函数主干；只有实际进入的流式转发函数已建卡，其余辅助函数不预建，也不一次深入全部协议和策略。

</details>

<details>
<summary id="card-rolloutllmproxy-_stream_anthropic_messages_proxy"><code>RolloutLLMProxy._stream_anthropic_messages_proxy</code></summary>

[`blackbox_server/proxy/rollout_llm_proxy.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/proxy/rollout_llm_proxy.py#L1167)

**使用场合**　_handle_proxy 已把 Claude 请求转为 OpenAI 格式，并确定本次请求的 stream=True。

**具体内容**　发送上游请求，检查响应，再将 OpenAI 响应流转成 Anthropic 事件流；流结束时关闭上游响应并结束请求标记。

**本场景的输入与输出**

| 传入值 | 上一层已经准备好的内容 |
| --- | --- |
| url | 上游 Dressage Proxy 的 chat/completions 地址，由运行配置确定 |
| body | OpenAI Chat Completions 格式的 JSON 字节正文 |
| headers | 已整理的上游请求头，包含 session/instance/turn 等关联信息 |
| snapshot | 当前交互轮次的快照，用于错误与请求收尾；不作为另一个模型正文发送 |

正常返回 StreamingResponse，通过上层 HTTP 入口交回 CLI；错误路径可返回错误 Response。返回响应对象不表示已经把整个响应流发送完。

**1. 发送已经准备好的请求 · 当前**

发送段节选，异常时的请求标记清理见完整源码。

```python
assert self._client is not None  # Proxy 已有可用的 HTTP 客户端。
upstream_response = await self._send_stream_request(url, body, headers)
# 得到上游 HTTP 响应对象，响应体随后读取；并不表示模型已经生成完毕。
```

**真正发送 HTTP 的位置**在 _send_stream_request:1455–1456。这里直接摘出两句，先不展开其余辅助语句：

```python
request = self._client.build_request("POST", url, content=body, headers=request_headers)
return await self._client.send(request, stream=True)  # 向上面的 url 发出请求，取得流式响应对象。
```

调用链是 `_handle_proxy:605 → 本函数:1176 → _send_stream_request:1456`。此时上层 _handle_proxy 仍在等待转发函数，不是已经返回后才发请求。接着从这个发送点跨 HTTP 进入 外部 Dressage Proxy.chat_completions，再于回程继续下面的响应处理。

**2. 上游响应回来后继续的位置 · 待回程阅读**

| 位置 | 该段做什么 |
| --- | --- |
| 1182–1246 | 检查状态、读取初始响应内容，处理保活前缀和错误响应 |
| 1250–1266 | _forward 从上游读取并转换 Anthropic 事件，StreamingResponse 将其提供给 CLI；最后释放响应与请求标记 |

这两段保留为 scope 9.2e 的回程入口，本轮先不逐段展开。

</details>

<details>
<summary id="card-create_app-chat_completions"><code>create_app.chat_completions</code></summary>

[`dressage/proxy/server.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L2588)

**使用场合**　本地 Proxy 已发出 OpenAI 格式的请求，外部 Dressage Proxy 现在接到它。

**具体内容**　验证访问、解析 JSON，将处理交给生成流水线；流式请求可在等待期间发送心跳，随后交付响应。

**本场景的输入与输出**

输入 request 中包含本地 Proxy 转换后的 OpenAI JSON 正文和关联请求头。返回流水线的响应，或带心跳的 StreamingResponse；响应交回本地 RolloutLLMProxy，再由它转换成 Anthropic 协议给 CLI。

**1. 接收正文 · 当前**

```python
_check_auth(request)
body = await request.json()               # 读取已转换好的 OpenAI 格式 JSON。
stream = bool(body.get("stream", False))  # 读取本次请求是否要求流式响应。
```

**2. 两种响应模式、三种等待组合**

`pipeline` 是生成处理函数，`stream` 是响应模式。当前入口收到的正文已经是 OpenAI Chat Completions 格式；下面比较的是同一协议下的两种响应模式，以及心跳配置造成的三种等待组合。

| 正常请求条件 | 等待处理的方式 | 最终正常响应 |
| --- | --- | --- |
| stream=False | 直接 await 同一个 pipeline | JSONResponse，一份完整结果 |
| stream=True，心跳间隔不大于 0 | 直接 await 同一个 pipeline | StreamingResponse，SSE 事件流 |
| stream=True，启用心跳 | 在 Task 中执行同一个 pipeline；若等待超过心跳间隔，则先按需发心跳 | 生成完成后转交 pipeline 的 SSE 响应流 |

表中的 JSON/SSE 内容由下游 pipeline 末尾组织；本函数决定怎样等待它，以及是否在等待期间包装心跳。

```python
# 非流式，或者流式但未启用心跳：直接等待同一个处理函数。
if not stream or stream_heartbeat_interval_seconds <= 0:
    return await _chat_completions_pipeline(request, body)

# 流式且启用心跳：让流水线执行，外层负责等待及心跳。
task = asyncio.create_task(_chat_completions_pipeline(request, body))
# 后续等待/心跳细节见折叠源码；不在入口函数里展开生成算法。
```

两种响应都经过“准备输入 → 模型生成 → 记录本次交互”。当前默认 /generate 路径先得到生成结果，pipeline 尾部再用 _pseudo_stream_chunks 组织 SSE；等待时的心跳不携带模型答案，不能当成 SGLang 正在逐 token 输出。此处只对比正常路径，具体逐段阅读继续选择 stream=True。

两条等待路径都交给 `_chat_completions_pipeline:1939`。当前进入 _chat_completions_pipeline 函数卡，先看完整六段主线，再按需要回到具体段落；本轮不拆心跳 Task 或取消辅助函数。

</details>

<details>
<summary id="card-create_app-_chat_completions_pipeline"><code>create_app._chat_completions_pipeline</code></summary>

[`dressage/proxy/server.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L1939)

**使用场合**　外部 Dressage Proxy 已收到一份 OpenAI 格式请求，需要生成这次回复，并留下可供后续轨迹整理使用的交互记录。

**具体内容**　找会话与轮次，依据历史构建输入 token，调用模型，解析输出，写入 StepRecord，最后组织 OpenAI 响应。

**本场景的输入与输出**

**先固定一条完整路径**

本卡沿 **stream=True、TITO、会话首条有效请求、显式 turn_id** 的正常成功路径阅读；假定输入空间足够、无抢占或版本冲突。以下是源码阅读场景，未实际运行模型。

**输入**：request 中的身份，以及 body 中的 messages、model、tools 和生成参数；所用服务端组件已由 create_app 准备好。

**正常输出有两部分**：会话中的 StepRecord，以及返回给上层的 StreamingResponse。此处还没有执行会话 finalize、拼接整条最终轨迹或生成训练 Sample。

| 阶段 | 主要产物 | 跳转 |
| --- | --- | --- |
| 1. 接住请求与归属 | session、effective_turn_id | 进入 |
| 2. 准备模型输入 | route、input_ids、sampling_params | 进入 |
| 3. 请求模型 | router_response | 进入 |
| 4. 整理生成结果 | content、reasoning_content、tool_calls、full_messages | 进入 |
| 5. 记录本次交互 | 原始 token/概率、快照、TITO 拼接材料、StepRecord | 进入 |
| 6. 组织并返回响应 | OpenAI 格式的 SSE 响应对象 | 进入 |

以下为**源码裁剪**：保留主要调用和关键实参，省略处用注释标明，不是可直接运行的替代实现。第 2–5 段都在第 1 段的锁内；为便于阅读不重复缩进。完整参数与辅助处理可按需回查。

**1. 确定请求属于哪个会话、哪一轮（1946–1979）**

**本段要解决的问题**：这次请求属于谁的历史、哪一轮交互？先确定归属，后面才能使用正确的历史并把结果记到对应轮次；同会话请求也要依次更新这些状态。

```python
messages = body.get("messages", [])
tools = body.get("tools")
# 同处读取 model、stream 和 usage 选项。
session_id, instance_id, turn_id = _runtime_ids_from_request(request, body)
session, _ = session_manager.get_or_create_session(
    session_id, messages, instance_id=instance_id
)
session_id = session.session_id

async with session.request_lock:  # 同会话请求串行处理，不是去重。
    instance_id = instance_id or session.instance_id
    effective_turn_id = session_manager.resolve_turn_id(
        session_id=session_id, requested_turn_id=turn_id
    )  # 校验并采用显式 turn_id；同一 turn 可以有多次模型请求。
    # 第 2–5 段接着在此执行。
```

**2. 将消息历史变成模型输入（1981–2180）**

**本段要解决的问题**：模型需要 token 和采样参数，收到的却是 messages：怎样结合会话历史，准备这次真正送给模型的输入？

```python
normalized_request_messages = mask_builder.normalize_template_messages(messages)
route = _select_route(
    session=session,
    normalized_request_messages=normalized_request_messages,
    # 省略 tools 及其 hash 实参。
)  # 选择上下文历史路径；首请求创建新路径，不是选择网络地址。

prompt_payload = _build_prompt_tokens(  # 独立函数卡：create_app._build_prompt_tokens.md（scope 9.2b.1）；消息 → token
    session=session,
    route=route,
    normalized_request_messages=normalized_request_messages,
    tools=tools,
    # 省略历史分段边界实参；本场景无分段。
)
input_ids = prompt_payload["input_ids"]
sampling_params = _build_sampling_params(body, max_output_tokens, rollout_temperature)
# 原码随后按剩余上下文空间调整生成预算，并检查版本等条件。
```

交给下一段的是 **input_ids + sampling_params**；prompt_payload 还保留上下文增量，供第 5 段记录。

**当前回查**：进入 _build_prompt_tokens 函数卡，沿首请求分支定位文字转 token 的实际调用。读完返回本段，带着 `input_ids` 继续第 3 段。

**3. 把输入交给模型，接回生成结果（2182–2311）**

**本段要解决的问题**：输入已经准备好，应交给哪个推理执行位置，怎样拿回生成结果并结算本次租约？

```python
routing_lease = await engine_rebalancer.acquire(
    session_id=session_id, input_ids=input_ids,
    # 省略版本及已登记上下文要求。
)  # 这次选择推理执行位置，与上段的历史 route 不同。

router_response = await generation_controller.generate_preemptible(
    input_ids=input_ids,
    sampling_params=sampling_params,
    session_id=session_id,
    instance_id=instance_id,
    turn_id=effective_turn_id,
    worker_url=routing_lease.worker_url,
    # 省略 routing_key、版本、epoch、logprob 和窗口参数。
)
await _settle_routing_lease(
    engine_rebalancer.complete(
        routing_lease, committed_tokens=list(router_response.all_token_ids)
    )
)  # 生成成功后结算租约。
```

router_response 带回文本、token、logprob 等。进入 generate_preemptible：正常生成的四段交接，读完回到这里结算租约；控制器经客户端发送 /generate。

**4. 从模型结果中解析正文和工具调用（2313–2389）**

**本段要解决的问题**：模型返回的是原始生成结果，客户端需要的是正文、推理内容和工具调用：怎样整理回复，同时保留记录所需的原始 token 和概率？

```python
raw_text = router_response.text  # 第 3 段已拿到结果；这里取出生成文本，不再请求生成
response_token_ids = router_response.output_ids  # 生成内容的 token IDs，不是 request/session ID
response_logprobs = router_response.output_token_logprobs  # 生成 token 的对数概率，供后续记录
# 同处整理版本、token 用量与结束原因，原始 token/logprob 留给记录。

reasoning_result = await proxy_reasoning_parser.parse(raw_text, routing_key=session_id)
# 从生成文本中分离推理内容；这里解析的是文本，不是 token IDs 或 logprob。
reasoning_content = reasoning_result.reasoning_content  # 单独保留推理内容
content, tool_calls = await proxy_tool_call_parser.parse(
    reasoning_result.text, tools, routing_key=session_id  # 从剩余文本解析正文与工具调用描述
)
content = _strip_public_stop_markers(content)  # 清理对外正文中的停止标记
if tool_calls:
    finish_reason = "tool_calls"  # 这里只整理调用描述，工具由 Agent 执行。

full_messages = messages + [  # 原对话追加这次 assistant 回复，得到更新后的消息列表
    _assistant_message(content, tool_calls, reasoning_content=reasoning_content)
]
```

现在得到两份材料：**解析后的内容用于回复客户端，原始 token 和概率用于记录**。第 4 段只做整理；第 5 段保存记录，第 6 段才组织并返回响应。切换为厂商 API 时，需要核对其是否已提供结构化正文和工具调用，不能默认继续照搬原始文本解析路径。

**5. 保存这一次交互（2390–2531）**

**本段要解决的问题**：除了回复客户端，还要为后续请求和轨迹整理保留这次生成的数据：怎样把输入、输出及其归属保存成一步交互记录？

```python
# 原码先准备 recorded_*；无输出溢出时保留第 4 段的原始生成资料。
# 同时准备消息快照与版本字段，供下面两个调用使用。
snapshot_token_ids = list(input_ids) + list(recorded_response_token_ids)
concat_payload = _build_concat_step_payload(
    context_delta_ids=prompt_payload["context_delta_ids"],
    response_token_ids=recorded_response_token_ids,
    response_logprobs=recorded_response_logprobs,
    # 省略版本与增量分词状态实参。
)  # TITO：保存本次新增的上下文与生成贡献，供后续拼接轨迹。

await _record_step_atomically(
    session,
    session_id=session_id,
    turn_id=effective_turn_id,
    prompt_token_ids=input_ids,
    response_token_ids=recorded_response_token_ids,
    response_logprobs=recorded_response_logprobs,
    messages=full_messages,
    **concat_payload,
    step_id=session.next_step_id(),
    lineage_id=route.lineage_id,
    # 省略请求消息、快照、版本、边界与诊断实参。
)
```

会话里新增一个 StepRecord；整条轨迹和训练 Sample 留给后续收尾链整理。

**6. 离开会话锁，返回响应（2557–2573）**

**本段要解决的问题**：生成和记录已经完成，怎样把整理好的回复按客户端要求的流式协议交回去？

```python
response_id = f"chatcmpl-{uuid.uuid4().hex[:12]}"
return StreamingResponse(
    _pseudo_stream_chunks(
        response_id, model, content, reasoning_content, tool_calls,
        finish_reason, prompt_tokens, public_completion_tokens, include_usage,
    ),
    media_type="text/event-stream",
    headers=_SSE_RESPONSE_HEADERS,
)  # 将已经生成的结果组织成 SSE，不是后端实时逐 token 生成。
```

返回 chat_completions，由 HTTP 响应交回本地 RolloutLLMProxy，再转为 Anthropic 响应给 CLI。返回响应对象时，响应体不一定已全部发送。

</details>

<details>
<summary id="card-create_app-_build_prompt_tokens"><code>create_app._build_prompt_tokens</code></summary>

`dressage/proxy/server.py`

**使用场合**　pipeline 已得到规范化消息、工具定义及历史 route，需要构建这次推理的 token 输入。

**具体内容**　根据模式和历史条件选择完整分词或 TITO 历史 token 合并，并返回输入 token 与记录所需的附加字段。

**本场景的输入与输出**

**场景**：沿用父卡的 TITO 模式、会话首条有效请求，没有可复用的 base_step。输入为 `session`、`route`、`lineage_segment_boundary_before`、`normalized_request_messages` 和 `tools`。

**① 选中完整分词分支**

```python
# 源码裁剪：保留首请求的选择条件和返回；后续 TITO 分支未展开。
base_step = (
    None
    if route.base_step_id is None
    else session.steps_by_id.get(route.base_step_id)
)
if (
    token_build_mode != "tito"
    or base_step is None                 # 当前首请求命中这里
    or lineage_segment_boundary_before
):
    input_ids = _full_prompt_token_ids(
        normalized_request_messages=normalized_request_messages,
        tools=tools,
    )
    return {
        "input_ids": input_ids,          # 真正交给生成调用的整数 token IDs
        "context_delta_ids": list(input_ids),  # 本分支把整份输入作为上下文增量
        "used_tito_for_prompt": False,
        "tito_incremental_tokenization_failed": False,
    }
```

**② 定位实际 tokenizer 调用**

```text
_full_prompt_token_ids                           # server.py:1653
  → mask_builder.tokenize_messages               # prompt_assistant_mask.py:166
      → _apply_chat_template(..., tokenize=True)
          → self._tokenizer.apply_chat_template  # :145
  ← list[int]
```

`tokenize=True` 要求按对话模板处理消息并完成分词；工具定义也作为输入传入。这里先认清委派关系，不逐层深入模板与 tokenizer 算法。

**③ 带着结果返回父函数**

```python
# 回到 _chat_completions_pipeline：这句取结果，不做分词。
input_ids = prompt_payload["input_ids"]
# 随后生成阶段把 input_ids 交给 generate_preemptible。
```

**接入边界**：MiniMax 消息接口的候选分支在父函数仍保留 messages/tools、尚未进入 token 构建路径时；不是把本函数输出的整数直接当成消息发送。初始化与结果记录兼容性仍待处理，这里没有实现 API 适配。

**正常 TITO 接续的两步交接**　`_tokenize_rendered_suffix` 比较两次模板渲染得到的文本，只编码新增后缀。随后 `merge_tokens` 把新增消息和生成提示的 ID 接到已有前缀 ID 后面；`_build_prompt_tokens` 将拼接结果作为本轮 `input_ids` 返回。历史 ID 无需重新解码和编码。

后续轮次怎样只编码工具结果和模板后缀？[打开 `_tokenize_rendered_suffix` 函数卡](#card-qwen35titotokenizer-_tokenize_rendered_suffix)。

**源码在第 1692 行结束的是完整分词的提前返回。** 如果三个条件都为假，执行会越过这个 `return`。第 1694–1700 行检查 TITO tokenizer 是否已初始化并选择历史前缀，第 1702 行才调用 `merge_tokens`。是否进入这条路径取决于模式、历史步骤和分段边界。

<details>
<summary>第二轮请求怎样复用历史 token？拼接失败怎么办？</summary>

假设第一轮 Agent 请求模型调用工具，第二轮工具把“文件不存在”追加到消息历史。首轮已经用 tokenizer 将完整输入编码成 ID。第二轮若启用 TITO、能找到历史步骤且当前没有新的 lineage 分段边界，就进入 `merge_tokens`。

下面是第 1701–1723 行的控制流摘录，省略日志和返回字段：

```python
try:
    merged_tokens = tito_tokenizer.merge_tokens(
        old_messages=base_step.normalized_messages_snapshot,
        new_messages=normalized_request_messages,
        pretokenized_token_ids=prefix_tokens,
        tools=tools,
    )
except Exception:
    input_ids = _full_prompt_token_ids(
        normalized_request_messages=normalized_request_messages,
        tools=tools,
    )
    ...  # 此处返回完整编码的结果，并标记增量合并失败。
# 成功时，下面的 return 使用 merged_tokens。
```

1. **接续历史。** 调用者传入旧消息快照、当前消息、已保存的前缀 token ID 和工具定义。Qwen 的增量实现检查消息是否仅追加了允许的角色，再按模板编码新增的用户消息或工具结果，以及下一轮生成提示。保留的前缀 ID 与新增 ID 拼成 `input_ids`；复用旧 ID 无需先将它们 decode 成文字。[增量编码与拼接](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/tito/tito_tokenizer.py#L159-L213)
2. **识别无法拼接的情况。** 一个具体检查是分别渲染追加前后的模板文本。若追加后的文本没有完整保留原文本作为开头，就无法通过截取末尾得到新增内容，函数会抛出 `ValueError`。这是源码中的一种触发条件，本例没有实际触发异常。[模板后缀检查](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/tito/tito_tokenizer.py#L112-L135)
3. **回到本轮推理。** 如果 `merge_tokens` 抛出异常，`_build_prompt_tokens` 改用当前完整消息重新编码。成功后返回新的 `input_ids`，并置 `used_tito_for_prompt=False`、`tito_incremental_tokenization_failed=True`。第一轮同样走完整编码，但失败标记为 `False`，因为首轮没有尝试拼接。[输入构建与回退](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L1665-L1732)

**交给 Step 007 的信息。** 父函数看到失败标记且存在历史步骤时，把分段边界记在当前步之前。本轮继续用完整编码得到的输入请求推理；会话收尾时，Proxy 再按已记录的边界组织轨迹。[边界标记](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L2088-L2107)

</details>

</details>

<details>
<summary id="card-qwen35titotokenizer-_tokenize_rendered_suffix"><code>Qwen35TITOTokenizer._tokenize_rendered_suffix</code></summary>

**使用场合**　TITO 增量路径需要取得新增工具消息、用户消息或下一轮生成提示的 token ID。

**具体内容**　用同一聊天模板渲染两份字符串，检查第一份是否是第二份的前缀。检查通过后只切取并编码后缀；检查失败则抛出 `ValueError`。

**正常 TITO 接续的两步交接**

1. **`_tokenize_rendered_suffix` 编码新增后缀。** 先分别渲染追加前后的消息，确认旧文本仍是新文本的前缀，再截取并编码多出来的部分。处理工具结果时，后缀包括结果文字及模板添加的角色标记、分隔符。历史 token ID 无需先 decode 再 encode。
2. **`merge_tokens` 拼接本轮输入。** 它保留已有前缀 ID，接上新增消息和下一轮生成提示的 ID，返回模型本轮使用的完整输入。

**调用现场与输入输出**　以 Qwen3.5 收到工具结果“文件不存在”为例。`_tokenize_tool_segment` 提供用于渲染的占位 system 和 assistant 消息作为 `base_messages`，把新增工具消息放进 `appended_messages`，两次渲染都使用同一份 `tools`。`_render_messages` 使用 `tokenize=False` 生成模板文本；这一步的输入是消息，没有对历史 ID 调用 decode。

```python
def _tokenize_rendered_suffix(
    self,
    base_messages: list[dict[str, Any]],
    appended_messages: list[dict[str, Any]],
    *,
    tools: list[dict[str, Any]] | None = None,
    add_generation_prompt: bool = False,
) -> list[int]:
    rendered_without = self._render_messages(
        base_messages,
        add_generation_prompt=False,
        tools=tools,
    )
    rendered_with = self._render_messages(
        base_messages + appended_messages,
        add_generation_prompt=add_generation_prompt,
        tools=tools,
    )
    if not rendered_with.startswith(rendered_without):
        roles = [message.get("role") for message in appended_messages]
        if not roles:
            roles = ["generation_prompt"]
        raise ValueError(f"rendered suffix diff failed for {roles}")
    return self._encode_text(rendered_with[len(rendered_without) :])
```

**返回到哪里**　返回的 `list[int]` 对应新增工具结果及模板为这段消息渲染出的角色标记、分隔符等。`tokenize_additional_non_assistant` 还会单独调用本函数一次，传入完整新消息作为基底、空追加列表和 `add_generation_prompt=True`，取得生成提示的增量。最后由 `merge_tokens` 接续已有前缀 ID；Qwen 在特定结束标记后还会补换行 ID。[工具消息与生成提示的调用](<https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/tito/tito_tokenizer.py#L137-L190>) · [历史 ID 的拼接](<https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/tito/tito_tokenizer.py#L192-L213>)

</details>

<details>
<summary id="card-generationcontroller-generate_preemptible"><code>GenerationController.generate_preemptible</code></summary>

[`dressage/proxy/generation_controller.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/generation_controller.py#L159)

**使用场合**　pipeline 已准备输入 token、采样参数和推理位置，需要取得一次生成结果。

**具体内容**　登记正在执行的请求，调用后端，积累生成片段，撤销活跃登记，返回统一结果；被抢占时可按配置续接。

**本场景的输入与输出**

```text
_chat_completions_pipeline
└─ GenerationController.generate_preemptible  ← 当前阅读
   │  管理一次生成：登记请求、收集结果、必要时续接
   │
   └─ _generate_with_optional_request_id
      │  根据客户端支持的参数，委派生成
      │
      └─ SGLangRouterClient.generate
         │  组装请求，解析后端响应
         │
         └─ HTTP POST /generate
            SGLang 执行模型生成
```

**结果怎样接回来**：SGLang 响应经客户端整理后交回当前函数；当前函数汇总为 `PreemptibleGenerateResult`，由 pipeline 的 `router_response` 接住。下面四段展开当前函数自身的处理。

继续 pipeline 的 **TITO、正常成功路径**：无暂停、抢占、溢出或版本冲突；`logprob_start_len=-1`，不要求输入 token 的 logprob。这里只核对源码，未运行模型。

- **输入**：input_ids、sampling_params、session/instance/turn 身份和 worker_url。
- **返回**：PreemptibleGenerateResult，包括文本、输出 token、logprob、版本与结束原因，由 pipeline 的 router_response 接住。
- **副作用**：请求执行期间进入 self._active，收集结果后移除；本函数不写 Session 的 StepRecord。

</details>

<details>
<summary id="card-generationcontroller-_generate_with_optional_request_id"><code>GenerationController._generate_with_optional_request_id</code></summary>

[`dressage/proxy/generation_controller.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/generation_controller.py#L675)

**使用场合**　`generate_preemptible` 已准备本次输入、采样参数并登记活跃请求，现在需要调用生成客户端。

**具体内容**　检查 `self._sglang_client.generate` 的参数签名，按支持情况传递 `request_id`、`logprob_start_len` 和 `worker_url`，等待并返回客户端结果。

**本场景的输入与输出**

**1. 带着一次已经准备好的生成请求进入**

父函数已经准备好输入、采样参数并登记了请求。现在交给本函数的任务是：**把这次生成所需的信息，按客户端支持的接口传下去，等待结果返回。**

先将实参理解成三组，不必逐个孤立记忆：

| 这组信息回答什么问题 | 实参 | 谁用、怎么用 |
| --- | --- | --- |
| **生成什么，怎样生成和返回？** | `input_ids + generated_ids`、`chunk_sampling_params`、`chunk_logprob_start_len` | 推理 Engine 使用输入 token、采样设置和概率返回选项 |
| **这次请求送到哪里？** | `worker_url`、`routing_key` | 客户端用 URL 选择目标地址；经过 Router 时，路由 key 供支持它的策略关联请求 |
| **怎样认出这一次请求？** | `active.request_id` | Dressage 用它登记活跃请求；后端收到同一编号 `rid`，可用于按编号终止 |

对应回真实调用位置（父函数摘录，旁注按三组整理）：

```python
response = await self._generate_with_optional_request_id(
    list(input_ids) + list(generated_ids),     # 生成内容：输入 + 已生成前缀
    chunk_sampling_params,                   # 生成设置：采样与剩余额度
    routing_key=routing_key,                 # 路由关联：本路径来自 session_id
    worker_url=worker_url,                   # 目标地址：本路径来自 routing_lease
    request_id=active.request_id,            # 请求标识：父函数已经创建并登记
    logprob_start_len=chunk_logprob_start_len, # 返回选项：是否需要输入概率
)
```

**两个标识只需先分清这一点**：同一会话可以使用相同的 `routing_key`，但每次后端生成有各自的 `request_id`。

```text
同一会话的两次请求（教学示意）：
              路由关联         本次请求
第一次        sess-A           request-1
第二次        sess-A           request-2
```

**用一个例子理解 routing_key**

**`routing_key` 就是交给路由器的一个“分组标识”。路由器可以据此，把相关请求送到同一个推理 worker。**

先假设有两个 worker（教学示意，非真实运行记录）：

```text
                  SGLang Router
                 /             \
             worker 1        worker 2
```

同一个 Agent 会多次请求模型：

```text
第一次：读取题目，让模型决定做什么
第二次：工具执行完，把结果交给模型
第三次：继续请求模型
```

这些请求属于同一会话。Dressage 因而使用相同的标识：

```python
routing_key = session_id   # 例如 "session-A"
```

路由器采用这里讨论的一致性哈希策略时，可以得到这样的分配：

```text
session-A 的第一次请求 ──→ worker 1
session-A 的第二次请求 ──→ worker 1
session-A 的第三次请求 ──→ worker 1
```

为什么希望这样？因为后续请求往往带着前面的对话内容。worker 1 可能已经缓存了这些内容的部分计算结果，再交给它有助于复用 KV cache 前缀。

因此，三者的区别是：

| 信息 | 表达什么 |
| --- | --- |
| `routing_key = "session-A"` | 这些请求属于同一组，请路由器按策略分配 |
| `worker_url = "http://worker-1:8000"` | 这次直接发到这个地址 |
| `request_id = "request-123"` | 这是某一次具体请求 |

**关键是：`routing_key` 自己没有写“worker 1”。是路由器拿这个 key，结合路由策略决定 worker。** 当前客户端如果已经得到 `worker_url`，就直接向该地址发送，不需要再靠这个 key 选择目标。上图只说明经过 Router 的相应策略，不表示所有配置下都固定命中同一个 worker。

沿用正常首次生成场景：`generated_ids` 为空，输入就是原始 prompt token；`chunk_logprob_start_len=-1`，不要求输入 logprob。以上是静态源码说明，没有执行真实模型请求。

**读到这里就可以进入第 2 部分**：这些信息已经存在，本函数接下来检查客户端能接受哪些选项，再委派调用。

**2. 本次要看清的委派**

以下是依据既有记录整理的调用关系，不是函数体伪装成的源码：

```text
generate_preemptible：准备并登记请求
  → _generate_with_optional_request_id       ← 本卡
      → self._sglang_client.generate
          → HTTP POST /generate             客户端负责发送
          ← 后端响应
      ← SGLangResponse                      客户端整理结果
  ← response                                回到父函数
```

**核心骨架：取得客户端方法 → 检查参数签名 → 组装支持的选项 → 等待并返回。**

| 条件 | 本函数做什么 |
| --- | --- |
| 签名读取抛出 TypeError 或 ValueError | 只带 input_ids、sampling_params 和 routing_key 调用客户端并返回 |
| 客户端接受 `**kwargs`，或显式声明对应参数 | 将 request_id、logprob_start_len 分别加入 kwargs |
| worker_url 非 None，并且客户端接受它 | 额外加入 worker_url |

`routing_key` 始终放入调用参数；本函数没有判断客户端是否接受它。`request_id` 在本方法入口是必传的字符串，optional 指的是向下游传递时进行兼容判断，不能理解为“这里没有编号才省略”。

`inspect.signature` 检查方法接受哪些参数；`VAR_KEYWORD` 对应 `**kwargs`。如果客户端支持这类任意关键字参数，就允许传入这些选项。这里没有捕获客户端生成过程中的异常，也没有实现重试。

**3. 返回什么、读完回哪里**

依据父卡已有交接记录，当前 SGLang 客户端路径返回 `SGLangResponse`，由父函数的 `response` 接住；尚无真实输出值。

- 接回文本、输出 token、概率等生成资料。
- 父函数第 3 段继续整理生成片段、累计结果并结束活跃登记。
- 父函数第 4 段才组织 `PreemptibleGenerateResult` 返回 pipeline；不要将这两个层级的返回对象混在一起。

下一处是 `SGLangRouterClient.generate` 的请求与响应交接，读完再沿此链返回。本卡先不展开抢占、重试或底层推理。

</details>

<details>
<summary id="card-sglangrouterclient-generate"><code>SGLangRouterClient.generate</code></summary>

[`dressage/proxy/sglang_client.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/sglang_client.py#L176)

**使用场合**　生成控制器已准备本次请求，辅助方法完成参数兼容后调用当前客户端。

**具体内容**　把参数组装成 HTTP 正文和请求头，选择目标地址，发送 /generate，检查响应并转换为 SGLangResponse。

**本场景的输入与输出**

承接当前正常首次生成：输入为 prompt token、采样参数、routing_key、request_id、worker_url 及 logprob_start_len=-1；未显式传入的 return_logprob 使用默认 True。客户端还可能依据实例配置要求返回专家路由资料。

```text
生成控制器 → 参数兼容辅助方法 → 当前客户端
                                 → HTTP POST /generate
                                 ← 后端 JSON
                             ← SGLangResponse
控制器接住 response，继续累计并整理结果
```

**1. 把生成内容与返回选项放入正文**

```python
payload = {
    "input_ids": input_ids,
    "sampling_params": sampling_params,
    "return_logprob": return_logprob,
    "logprob_start_len": logprob_start_len,
    "return_text_in_logprobs": True,
}
```

输入和采样参数来自上游，当前函数负责装入请求。原码还根据 return_routed_experts 或实例配置添加同名选项。

**2. 放入请求编号与路由请求头**

```python
if request_id:
    payload["rid"] = request_id
headers = {}
if routing_key:
    headers["X-SMG-Routing-Key"] = routing_key
```

rid 标识本次生成；路由 key 进入请求头，供相应路由策略使用。二者用途不同，概念图保留在调用方函数卡。

**3. 选择目标并等待 HTTP 响应**

```python
target_url = (worker_url or self._router_url).rstrip("/")
response = await self._client.post(
    f"{target_url}/generate", json=payload, headers=headers
)
```

有 worker_url 就优先使用它，否则用初始化时的 router_url。这里的 response 是 HTTP 响应对象，还不是 SGLangResponse。

**4. 检查并转换结果，返回调用方**

```python
response.raise_for_status()
data = response.json()
return self._coerce_response(
    data,
    input_ids=input_ids,
    expect_input_logprobs=bool(return_logprob and logprob_start_len == 0),
)
```

先检查 HTTP 状态，再解析 JSON，由 _coerce_response 整理成 SGLangResponse。本场景 expect_input_logprobs 为 False。返回对象经辅助方法交回控制器，包括文本、token 和概率等生成资料；不是最终的 PreemptibleGenerateResult，也不是 StepRecord。

读到返回即可；_coerce_response 的内部字段解析先不展开。HTTP 失败或 JSON 解析失败不会在此自动变成成功结果。

</details>

{{< reading-card-navigation >}}
