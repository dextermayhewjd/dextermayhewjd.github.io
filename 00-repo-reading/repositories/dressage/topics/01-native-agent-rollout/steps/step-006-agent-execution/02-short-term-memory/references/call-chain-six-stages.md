# Step 006 调用链备选 A · 从提交题目到取回执行结果

2026-11-26 保存讨论稿，用于与按调用层级或返回关系组织的方案比较。[当前 Scope](../../01-scope.md) · [当前 Task Flow](../../05-task-flow.md)

## 总图

```text
blackbox_dispatch.generate
└─ await paddock.call_agent(...)                  外层等待整次 Agent 执行
   └─ BlackboxAgentPaddock.call_agent
      └─ BlackboxServerClient.call_agent           确定 turn_id

① 客户端提交题目，服务端安排后台任务
   _post_agent_with_retry ── HTTP POST messages ──▶ api.sessions.send_message
                                                    └─ BlackboxServer.submit_turn
                                                       ├─ 登记本次 turn
                                                       └─ create_task(_run_turn(...)) → ③
                          ◀── HTTP 202 ────────── 服务端接受提交
   客户端取得提交回执，进入②。③已被安排，与②可以同时推进。

② 客户端等结果                                ③ 服务端运行 Agent
   BlackboxServerClient._poll_turn              BlackboxServer._run_turn
   └─ _get_turn_with_retry                      └─ ClaudeCodeAdapter.send_message
      └─ GET 同一 session_id、turn_id               └─ _run_claude_turn
         ├─ queued / inflight → 继续查询               ├─ 启动 Claude CLI
         └─ committed → ⑥                             └─ 收集 stdout，等待 CLI 退出
                                                         CLI 运行期间可以多次进入④

④ Agent 发起一次模型请求
   Claude CLI ──HTTP──▶ 沙箱内 RolloutLLMProxy ──HTTP──▶ Dressage Proxy
                                                        └─ _chat_completions_pipeline
                                                           ├─ 准备本轮 input_ids
                                                           ├─ 请求 SGLang 推理
                                                           └─ 接回并记录生成结果
   Claude CLI ◀──────── 文本或结构化 tool_calls ◀──────── 代理响应
   ├─ 若需工具：执行工具，携工具结果再次进入④
   └─ CLI 完成任务并退出 → ⑤

⑤ 服务端保存整次执行结果
   _run_claude_turn → outputs、trace_events、usage
   ClaudeCodeAdapter.send_message → AdapterResponse
   BlackboxServer._run_turn → 保存到 TurnRecord，标记 COMMITTED，通知等待者
   后台函数返回 None。客户端通过后续 GET 读取已保存结果。

⑥ 客户端取回结果
   _poll_turn 查到 committed → _committed_call_payload 整理结果字典
   → 经 BlackboxServerClient 和 Paddock 返回
   → generate 的 call_payload 接住 → agent_response_text → 检查结构化失败
```

## 从④进入一次模型请求

```text
[9.2b] _chat_completions_pipeline 收到 messages / tools
├─ [9.2b.1] Token In · _build_prompt_tokens(...)
│    首轮完整编码。后续可接续时复用已有前缀 ID，编码新增消息和生成提示。
│    ← prompt_payload["input_ids"]
├─ [9.2c] generate_preemptible(..., input_ids=...) → SGLang
│    ← router_response，其中 output_ids 是本轮实际生成的 token ID
└─ 生成结果的去向
   ├─ [9.2d] 记录输出 ID 和对应 logprob；后续可接续时复用历史 ID
   └─ [9.2e] 文本或 tool_calls 沿代理链交回 CLI → 回到总图④
```

## 拟放置位置与检查点

3.1 保留 generate 等待 call_agent 的入口。3.2 用总图串联客户端与服务端，把局部图接在④；阅读表沿用既有函数编号和卡片。检查时分别定位①题目已收到、④一次模型生成完成、⑤整次 Agent 执行完成、⑥ generate 已拿到结果。
