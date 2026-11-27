# Scope 3.2 格式参考 · 组件泳道、双调用树与函数卡

适用于一次调用跨越进程或后台任务，读者需要同时辨认“哪些组件正在工作”和“返回值由哪一层接住”的步骤。下例保留 Dressage Step 006 于 2026-11-26 确认的三段终端图。其他步骤按真实参与方、调用边界和现有阅读编号取舍。[本例完整 Scope](../../../../00-repo-reading/repositories/dressage/topics/01-native-agent-rollout/steps/step-006-agent-execution/01-scope.md#reading-navigation)

## 3.2 的呈现顺序

1. **第一屏放泳道图。** 在 3.2 标题下直接放默认可见的 `text` 代码块。横向每列是一个组件，纵向跟随同一项任务，箭头旁标明实际交付的消息、状态或数据。泳道用于看同时推进的工作。
2. **接着放调用树。** 同一调用栈沿缩进下钻；另行调度的后台任务另起一棵树。左侧写真实函数名，保留关键 `await`，必要职责作为行尾短注释。每个关键返回值单独写在 `←` 行，注明接收方以及它下一步做什么。
3. **用标记连接两棵树。** 本例用 `★` 标“客户端提交后，后台从这里开始”，用 `◆` 标“服务端保存后，客户端从这里读回”。方括号沿用已有阅读表的编号；同一函数的进入和返回可以对应不同阅读位置。
4. **树后放局部说明与阅读表。** 只补解释交接所需的数据关系，如模型输入、生成记录和 CLI 响应各去何处。阅读表负责把编号接到函数卡的具体段落，并写明读完回到哪里。

## 认可样例

### 3.2 开头 · 同一个 turn 的跨组件泳道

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

### 客户端调用树 · 提交题目，等待同一个 turn 的结果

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

### 服务端调用树 · 后台运行 Agent，将结果保存到 TurnRecord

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

图后可用一句话接回当前阅读问题：CLI 收到本轮响应后可以继续调用工具；Proxy 保存生成的 token ID，下一轮满足 TITO 接续条件时可复用历史前缀。具体编码与失败回退留给对应函数卡。

## 网页怎样复用这份骨架

| 位置 | 呈现与交互 |
| --- | --- |
| 左栏 Scope | 保留完整 Scope 和展开层级选择。本例默认展示 3.2，泳道图在开头直接可见。 |
| 中栏 Task Flow | 从同一份网页 Scope 3.2 取客户端树和服务端树。逐字保留函数名、缩进、空行、返回箭头、阅读编号与跨树标记，在文本上增加卡片链接。 |
| 右栏 short-term memory | 点击已读函数打开对应卡；收起后，焦点回到原先点击的函数。树内短名或同名函数要结合调用者映射到已有卡片，例如本例的 HTTP 路由 `api.sessions.send_message` 与 `ClaudeCodeAdapter.send_message`。 |

本例在网页 Scope 里用 `scope-trees:start` 和 `scope-trees:end` 标出中栏复用范围，函数短名的卡片目标保存在页面配置里。[网页正文](../../../../content/projects/source-reading/dressage/step-006/index.md) · [卡片映射](../../../../content/projects/source-reading/dressage/step-006/reader.yaml)

复核时沿 `★` 找后台入口，再沿 `◆` 找保存位置与读取位置。随后对照左、中两栏的双树，点一个跨 HTTP 的函数和一个同名函数，确认打开正确卡片并能回到原处。简单的同步调用链可以直接使用单树。
