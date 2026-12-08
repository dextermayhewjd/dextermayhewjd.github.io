# Server Mode · 一次请求发往独立推理服务，怎样绑定任务，取消怎样传到远端？

[专题导航](README.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/server_mode_rollout.md) · [检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [阅读记录](flow.md) · [阅读清单 #4](../../current-reading-list.md#reading-4)

## 0. 机制简单介绍

训练推进到策略 `v7` 时，多轮修代码任务 `task-42` 刚在沙箱里跑完第 1 轮测试，现在向常驻的独立推理服务发起**第 2 轮模型请求**。把推理引擎从训练循环里的同步批函数抽成独立服务后，先看清两件事：**一次请求靠哪两个 ID 对齐身份并带回训练字段**，以及**调用方中途超时或断连时，怎样防止远端留孤儿算力、本地留幽灵轨迹**。

### 先看两件事：内外各传什么，断连不管会坏在哪里？

#### 图一 · 对外是标准 OpenAI 请求，对内要拆两层 ID 并带回三项训练元数据

```text
Agent CLI / Worker（执行 task-42 第 2 轮）
  │  对外请求：messages / tools + 会话身份 sid = "task-42"
  ▼
服务适配层 / Client（OpenAIAdapter 或 LLMServerClient）
  ├─ 会话 ID   session_id = "task-42" ──► 交给 Router / LB 做粘性路由，尽量命中第 1 轮 KV 缓存
  └─ 单轮 ID   rid = "9f3a..."（每轮新铸）► 交给推理引擎定位本次 prefill/decode 槽位（slot）
        │
        ▼
常驻推理引擎副本（当前加载策略 v7）
  ├─ 对外回给 Agent：标准 OpenAI JSON / SSE 文本与 tool_calls
  └─ 对内留给训练轨迹：真实采样 output_ids + 逐位置 logprobs + 实际执行版本 weight_version = "v7"
```

两层 ID 不能合二为一：多轮共用同一个引擎 `rid` 会在并发或重试时发生请求槽位冲突；反过来每轮连会话 ID 都换掉，Router 就无法把第 2 轮送回存着第 1 轮前缀缓存的那台实例，适配层也拼不回同一条多轮轨迹。

#### 图二 · 调用方在第 2 轮生成中途超时或断连，只断本地 `await` 会留下两类脏现场

```text
调用方（Agent / 会话超时器）中途断开或 cancel()
  │
  ├─ 脏现场 A（引擎侧 · 孤儿生成）：
  │    无状态 HTTP 请求不会自动停掉后端 GPU 解码 ─► 引擎槽位继续空跑到 max_new_tokens，白占 KV 与算力
  │    ──► 正解：捕获异常后凭单轮 rid 显式向远端引擎发 abort
  │
  └─ 脏现场 B（轨迹侧 · 幽灵轮次）：
       引擎刚好生成完，先写进训练轨迹再回写 HTTP，结果客户端早已断连没收到这轮回复
       ──► 正解：必须先成功 flush 回包给客户端，确认未断连后再 record_turn 记入轨迹
```

#### 图三 · 三个框架各在哪一层？

下面把本篇核对的三个框架放在同一张表里，先分清**双层 ID 在哪拆、路由经过谁、取消靠什么停掉远端并带回版本号**。后文 `§1–§3` 依次展开三行。

```text
              ① 双层 ID 与协议入口         ② 路由与引擎准入               ③ 取消穿透与版本回传
              ─────────────────────        ───────────────────────        ──────────────────────────────────
Slime         OpenAIAdapter                独立 sgl-router 进程           _abort_sglang_request 查 /workers
（跨进程纯    Bearer "task-42" → sid       X-SMG-Routing-Key 粘性转发     并发扇出 POST /abort_request；
 HTTP）       每轮新铸 rid = uuid4         → 后端 SGLangEngine HTTP       先 _respond 再 record_turn；回传 meta 版本

verl          LLMServerClient              GlobalRequestLoadBalancer      vLLMHttpServer 同进程持 self.engine
（内嵌引擎    request_id="task-42" 作      sticky session 分配副本；      CancelledError 直调 engine.abort；
 双模副本）   session_id；每轮新铸 vllm id _park_until_admitted 准入闸门  TokenOutput.extra_fields 带回 global_steps

AReaL         OpenAI Proxy / RouteClient   /route 分配带版本的 Lease      asyncio.shield 护住租约；超时无法证明
（租约护栏    session_id + 单次            发车前与 pause/close 互斥      引擎已停时拒扣租约并 fail_pool 封闭池；
 轻对照）     request_id（仅 HTTP 重试复用）                              发车锁死 lease.weight_version
```

---

## 1. Slime · 纯 HTTP 网关与独立 Router 下，一次请求怎样走通并追杀孤儿槽位？

接着图三第一行。外部 Agent CLI 拿着临时令牌 `Bearer task-42` 调 `OpenAIAdapter` 的 `/v1/chat/completions`，网关后面隔着一层独立的 `sgl-router`，再往后才是多台 `SGLangEngine` HTTP 实例。[Slime 8ec3d9edd9](https://github.com/THUDM/slime/tree/8ec3d9edd9d19ac08e989770dad502f9e3d4db89)

**图四 · 从 `OpenAIAdapter` 到后端 `SGLangEngine` 的正常路径（步骤 ①–⑥）**

```text
Agent CLI                                OpenAIAdapter (BaseAdapter)                     sgl-router / SGLangEngine (v7)
   │                                                │                                                  │
   ├── ① POST /v1/chat/completions ────────────────►│ _request_session_id → sid="task-42"              │
   │     Authorization: Bearer task-42              │ 过 self.closed 与轮次上限守卫；登记 inflight[sid] │
   │                                                │                                                  │
   │                                                ├─ ② _session_prompt_ids 复用上轮 token 拼好输入    │
   │                                                │    头带 X-SMG-Routing-Key: task-42               │
   │                                                │    体带 rid = uuid4().hex + return_logprob=True  │
   │                                                │                                                  │
   │                                                ├── ③ POST /generate ─────────────────────────────►│ 按 Routing-Key 粘性转发
   │                                                │                                                  │ SGLang 在 v7 下解码采样
   │                                                │◄─ ④ 返回 output_ids + logprobs + weight_version ─┤ meta_info["weight_version"]
   │                                                │    写入 Sample.weight_versions，组装 reply       │
   │                                                │                                                  │
   │◄─ ⑤ await self._respond(...) 刷写 HTTP 回包 ───┤                                                  │
   │                                                ├─ ⑥ 回包成功后再 manager.record_turn("task-42")   │
   │                                                │    finally 从 inflight[sid] 移除当前协程         │
```

按编号盯住两处关键设计：

1. **步骤 ⑤ 与 ⑥ 的顺序不能反。** 如果先 `record_turn` 再写 HTTP 响应，一旦 Agent 在漫长的生成期间已经超时断开，`self._respond` 就会抛 `ConnectionResetError`——此时轨迹里多出一轮 Agent 从未见过的回复，下一轮上下文直接错位。[common.py · L438–469](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/common.py#L438-L469)

```python
# slime/agent/adapters/common.py · L438–469
# Flush the response before recording the trajectory: a client that
# disconnected during generation makes _respond raise here, and we
# must not record a turn the client never received.
try:
    response = await self._respond(request, body, reply, in_tok, out_tok, stream)
except (ConnectionResetError, asyncio.CancelledError) as e:
    if isinstance(e, asyncio.CancelledError):
        raise
    return web.Response(status=499, text="client disconnected")
...
self.manager.record_turn(sid, turn=turn, prompt_messages=translated, response_message=reply.manager_message, ...)
```

2. **步骤 ③–④ 中途取消时，为什么不能只往 `sglang_url` 发一次 `/abort_request`？** 因为 `sglang_url` 指向的是前置 `sgl-router`，网关并不知道这次 `rid` 刚才被 Router 分给了哪台后端 worker。`_abort_sglang_request` 先向 Router 查 `GET /workers` 拿到全部存活后端地址（若返回 `404` 说明直连单引擎，则退化直发），再并发向所有 worker 扇出 `POST /abort_request`（`{"rid": rid}`），命中的那台引擎释放 KV 槽位，其余空操作返回。[common.py · L680–734](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/common.py#L680-L734)

```python
# slime/agent/adapters/common.py · L680–686 & L716–733
except (asyncio.CancelledError, aiohttp.ClientError, asyncio.TimeoutError) as e:
    # free the sglang slot eagerly on client cancel/timeout, else the
    # orphaned generation keeps occupying KV until its own length cap
    if rid is not None:
        await _abort_sglang_request(sglang_url, rid, logger)
    raise
...
# _abort_sglang_request 内部：先查 Router 下挂的全部 worker，再并发扇出 abort
async with session.get(f"{sglang_url}/workers") as response:
    if response.status == 404:
        await abort_worker(sglang_url)
        return
    payload = await response.json()
...
await asyncio.gather(*(abort_worker(url) for url in worker_urls))
```

**失败与取消出口：按图四的步骤编号核对远端槽位与轨迹状态**

| 步骤 | 触发场景 | 网关 / 引擎动作 | 轨迹与算力结果 |
| :--- | :--- | :--- | :--- |
| ① | 会话已调用 `shutdown_session` 关闭，或已达最大轮次上限 | 直接返回 HTTP `503 session closed` 或轮次封顶响应 | 未创建 `rid`，不触达推理引擎，不写新轮次 |
| ② | `len(prompt_ids) >= context_limit`（输入已撑满上下文窗口） | 短路返回空 `output_ids`、`finish_reason="length"` | 不发远端 `/generate`，避免触发引擎 `400` 报错 |
| ③–④ | 会话总超时触发 `shutdown_session` 取消在途 `inflight` 任务，或 `sock_read=900s` 超时/网络断连 | 捕获异常后调 `_abort_sglang_request` 扇出 `{"rid": rid}` | 远端引擎立即释放该 `rid` 的 KV 槽位；异常上抛，跳过 `record_turn` |
| ④ | 权重更新窗口服务端主动中止在途生成（返回 `finish_reason == "abort"`） | 开启 `partial_rollout` 时保留已采前缀循环续写（交接 `#7`）；未开启则以 `abort` 结束 | 已生成片段记录各自 `meta_info["weight_version"]` |
| ⑤ | 引擎已返回生成结果，但 `_respond` 刷回包时客户端已断开连接 | 捕获 `ConnectionResetError` 返回 `499 client disconnected` | 跳过步骤 ⑥ `record_turn`，拒收客户端未收到的幽灵轮次 |

<details>
<summary>展开看批级 Rollout 的两种中止粒度与坏实例路由摘除</summary>

1. **内部批级 `sglang_rollout` 的 `"server"` 排空 vs 流式 `"request"` 取消**：除了面向外部 CLI 的 `OpenAIAdapter`，Slime 内部批生成在切步调用 `abort()` 时，普通非流式路径采用服务器级排空（查 `/workers` 后对每台 worker 调 `/abort_request` `{"abort_all": true}`）；而 SSE 流式路径（`sglang_streaming_rollout.py:125-183`）将 `abort_mode` 设为 `"request"`，直接取消在途 Python Task，由断开的流连接配合单 `rid` 清理，不误伤同实例上的其他并发流。
2. **Router 注册地址保存在 Actor 外部**：`ServerGroup.retire_engine`（[engine_group.py · L106–137](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/backends/sglang_utils/engine_group.py#L106-L137)）将每台引擎的 `self.engine_urls` 存在控制面而非引擎 Actor 内部——这样即使引擎进程卡死失联，控制面仍能先拿缓存的 URL 调 `unregister_worker` 把它从 `sgl-router` 摘除，再执行 `ray.kill`（接 `#12` 弹性容错）。

</details>

---

## 2. verl · 内嵌 `AsyncLLM` 双模副本下，协程取消怎样直通引擎调度核？

接着图三第二行。如果 Agent 循环就跑在集群内部的协程里（如 `verl` 的 `ToolAgentLoop`），再走一层跨进程 HTTP 序列化和 Router 扇出就不划算了。`verl` 的做法是把每个推理副本做成 `vLLMHttpServer` Ray Actor：它**在同一个进程里直接持有 vLLM 的 `self.engine`（`AsyncLLM`）**，对外既启动 FastAPI/Uvicorn 提供 OpenAI HTTP 接口，对内又直接暴露 `generate.remote` Ray RPC。[verl 4f35088dd0](https://github.com/verl-project/verl/tree/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e)

**图五 · `LLMServerClient` 到 `vLLMHttpServer` 的粘性调用、准入闸门与同进程取消**

```text
ToolAgentLoop (task-42)
  └─ LLMServerClient.generate(request_id="task-42", prompt_ids=...)
       ├─ _acquire_server("task-42") ──► GlobalRequestLoadBalancer 按 sticky session 选定同一台 server_id
       ├─ server.generate.remote(
       │      request_id = _vllm_request_id("task-42"),   # 默认每轮新铸 uuid4().hex（full_determinism 下透传）
       │      session_id = "task-42", ...
       │  )
       │    └─ vLLMHttpServer.generate()
       │         ├─ _park_until_admitted()                # 换权关闭闸门时挂起等待（或下线时直接拒单返回 aborted）
       │         ├─ _generate_admitted()
       │         │    ├─ queue = await self.engine.add_request(request_id, ...)
       │         │    ├─ self._admitting -= 1             # 已进引擎有序输入队列，后续 pause_generation 必能覆盖它
       │         │    ├─ 循环 await queue.get() 取完输出
       │         │    └─ [若协程取消或抛错] ──► await self.engine.abort(queue.request_id, internal=True)
       │         └─ 返回 TokenOutput(token_ids, log_probs, extra_fields={"global_steps": self.global_steps})
       └─ finally: _release_server(server_id, request_id="task-42")
```

对比 `§1` 的 Slime，这里有两处值得对照的工程细节：

1. **准入屏障在 `add_request` 返回瞬间就释放，不等第一个 token。** 早期如果等引擎吐出第 1 个 token 才算“已准入”，当并发请求数大于 `max_num_seqs`、大量请求排在 vLLM `WAITING` 队列时，换权重调用的 `abort_all_requests()` 会被卡住 5–15 秒。只要 `add_request()` 返回，该请求就已进入引擎输入队列、能被后续 `pause_generation()` 覆盖，因此立刻执行 `self._admitting -= 1`。[vllm_async_server.py · L1409–1455](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/vllm/vllm_async_server.py#L1409-L1455)

```python
# verl/workers/rollout/vllm/vllm_async_server.py · L1424–1454
try:
    queue = await self.engine.add_request(
        request_id, prompt, sampling_params, lora_request=lora_request,
        priority=priority, data_parallel_rank=data_parallel_rank,
    )
    # Landed in the engine: a pause from here on covers this request.
    admitted = True
    self._admitting -= 1
    while not finished:
        output = queue.get_nowait() or await queue.get()
        finished = output.finished
        ...
except (asyncio.CancelledError, Exception) as e:
    if queue is not None and not isinstance(e, EngineDeadError):
        await self.engine.abort(queue.request_id, internal=True)
    raise
```

2. **同进程直调 `engine.abort(queue.request_id)`，且版本号直接盖内存态 `self.global_steps`。** 因为没有中间无状态 HTTP Router 隔断，上游 Ray 任务取消或客户端断连触发 `CancelledError` 时，`except` 块直接拿收集器里的内部 ID `queue.request_id` 调 `self.engine.abort` 摘除调度槽位；正常返回时则在 `TokenOutput.extra_fields` 原位写入 `{"global_steps": self.global_steps}`（如 `v7`），由 `LLMServerClient` 汇总出多轮轨迹的 `min_global_steps / max_global_steps` 交给下游陈旧度检查。[llm_server.py · L150–164](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/llm_server.py#L150-L164)

---

## 3. AReaL 轻量对照 · 网络异常无法证明远端已停时，为什么不能退还租约？

`verl` 能同进程直调 `engine.abort`，`Slime` 会尽力扇出 `/abort_request`，但如果在跨网络 HTTP 模式下，**连 `/abort_request` 或生成连接本身都遇到超时 / `5xx`，调用方其实无法证明远端 SGLang 真的停下来了**——此时如果贸然把该实例的并发租约（Lease）扣减归还，或者在准备换权重/卸载显存时误以为“在途请求已清零”，就会撞上显存与状态竞态。

`AReaL` 的 `RouteClient` 给出了第三种保守（Fail-Closed）解法：先向路由器 `/route` 申请一张带当前 `weight_version` 的租约，并用 `asyncio.shield(task)` 护住内部执行协程，防止外层调用方一 `cancel()` 就把租约收尾逻辑直接掐断；一旦生成过程抛出超时、断连或 `5xx` 等**无法确认远端引擎已停止**的异常，**绝不扣减租约计数**，而是直接调用 `fail_pool` 封闭该池并抛出 `EXECUTION_UNCERTAIN`。[client.py · L235–239 & L318–338](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/v2/inference_service/router/client.py#L235-L338)

```python
# areal/v2/inference_service/router/client.py · L328–338
await self.release(session, lease, outcome)
return result, lease.weight_version
...
except BaseException as exc:
    # A timeout/disconnect/5xx or an unparseable response cannot
    # establish that SGLang has stopped. Do not decrement its lease.
    await self.fail_pool(session)
    if isinstance(exc, asyncio.CancelledError):
        raise
    raise RoutingError("EXECUTION_UNCERTAIN") from exc
```

| 路线 | 谁持有引擎句柄？ | 取消 / 超时如何处理远端槽位？ | 权重版本从哪来？ |
| :--- | :--- | :--- | :--- |
| **verl** | `vLLMHttpServer` 同进程直持 `AsyncLLM` | 捕获 `CancelledError` 同进程直调 `engine.abort(queue.request_id)` | 服务端内存态 `self.global_steps` 写入 `TokenOutput` |
| **Slime** | 独立 `SGLangEngine` 进程，前挂 `sgl-router` | 查 Router `/workers` 后向全体后端并发扇出 `POST /abort_request` | 引擎响应 `meta_info["weight_version"]` 追加进 `Sample` |
| **AReaL** | 远端推理池，经 `/route` 发放 `LeaseResponse` | `asyncio.shield` 护租约；无法确认远端已停时拒扣租约并 `fail_pool` | 发车租约 `lease.weight_version` 原位绑定本次返回 |

---

## 4. 代码核对清单（二次对照用）<a id="code-check"></a>

`§0–§3` 已经讲完机制。本节用来在拿到真实日志或 PR 时做代码级对照。固定版本：Slime `8ec3d9edd9`、verl `4f35088dd0`、AReaL `112f6643fc`。

| 白板错觉 | 你需要记住的一句话 | 遇到时去哪查 |
| :--- | :--- | :--- |
| 套一层标准 OpenAI 接口返回文本就能做 RL 服务化 | 标准文本回复丢了采样 token 边界与策略版本；服务层必须对内原位截留 `output_ids`、`logprobs` 和执行该轮的策略版本 | Slime `TurnRecord` 与 `Sample._apply_meta_info`（[common.py · L691–700](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/common.py#L691-L700) · [types.py · L493–503](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/utils/types.py#L493-L503)）<br>verl `TokenOutput.extra_fields["global_steps"]`（[vllm_async_server.py · L824–847](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/vllm/vllm_async_server.py#L824-L847)） |
| 客户端 `wait_for` 超时或断开连接，远端 GPU 生成就自动停了 | 非流式 HTTP 断连不会自动穿透无状态 Router 停掉引擎；必须凭单轮 `rid` 扇出 `abort`、同进程调 `engine.abort`，或做租约 Fail-Closed | Slime `_abort_sglang_request`（[common.py · L680–734](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/common.py#L680-L734)）<br>verl `_generate_admitted`（[vllm_async_server.py · L1445–1454](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/vllm/vllm_async_server.py#L1445-L1454)）<br>AReaL `RouteClient._execute`（[client.py · L332–338](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/v2/inference_service/router/client.py#L332-L338)） |
| 一个 `task_id` 从头传到底就行，不必拆会话 ID 和单轮请求 ID | 会话 ID 管多轮粘性路由与轨迹归集，单轮 `rid` 管引擎单次生成 slot；混用会引起引擎请求冲突，全换则会丢前缀缓存亲和 | Slime `X-SMG-Routing-Key` vs `rid = uuid4().hex`（[common.py · L572–584](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/common.py#L572-L584)）<br>verl `session_id` vs `_vllm_request_id`（[llm_server.py · L90–96, L150–159](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/llm_server.py#L90-L159)） |
| 引擎生成一返回就先记入轨迹，再把响应回给 Agent | 生成期间客户端若已断连，先记轨迹会留下客户端从未收到的幽灵轮次；必须先确认 `_respond` 刷写成功再 `record_turn` | Slime `BaseAdapter._run_turn` `499 client disconnected` 分支（[common.py · L438–469](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/common.py#L438-L469)） |

### 上下游衔接（接回 `#1`、`#3`，交接 `#6`、`#7`、`#2/#15`）

| 机制交接 | 交付给谁 / 从谁取数 | 下一步该去哪里查？ |
| :--- | :--- | :--- |
| **`#1 Harness` / `#3 TITO` → `#4 Server Mode`** | Harness 启动的 Agent 发起多轮请求；适配层按 `#3 TITO` 校验前缀连续性拼出 `prompt_ids`，再交本篇双层 ID 发往独立推理服务 | [Agent Harness 专题](../agent-sandbox-harness/README.md) · [TITO 专题](../tito-token-continuity/README.md) |
| **`#4 Server Mode` → `#6 全异步与 Staleness`** | 服务随每次生成盖上的 `weight_version` / `global_steps`（如 `v7`），交给下游异步缓冲区与训练端在 `v10` 判断样本是否过期 | [阅读清单 #6（全异步解耦与 Staleness 控流）](../../current-reading-list.md#reading-6) |
| **`#4 Server Mode` → `#7 长尾中断续跑`** | 换权重窗口触发服务端主动暂停/中止（返回 `finish_reason="abort"` 或 `stop_reason="aborted"`）时，半截前缀如何跨步续写 | [阅读清单 #7（长尾中断续跑 Partial Rollout）](../../current-reading-list.md#reading-7) |
| **`#4 Server Mode` → `#2 亲和路由` / `#15 自适应并发`** | 粘性目标实例排队过长时如何权衡等待与重算 Prefill，以及服务积压时如何动态收紧在途并发上限 | [阅读清单 #2](../../current-reading-list.md#reading-2) · [阅读清单 #15](../../current-reading-list.md#reading-15) |

<details>
<summary>展开看核心源码文件行号速查表与跨仓 PR 线索</summary>

| 仓库（固定提交） | 关键入口函数 | 源码文件与行号 |
| :--- | :--- | :--- |
| **Slime** `8ec3d9edd9` | `OpenAIAdapter` / `_request_session_id` | [openai.py:39-75](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/openai.py#L39-L75) · [openai.py:288-291](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/openai.py#L288-L291) |
| **Slime** `8ec3d9edd9` | `BaseAdapter.shutdown_session` / `_run_turn` | [common.py:294-313](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/common.py#L294-L313) · [common.py:387-476](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/common.py#L387-L476) |
| **Slime** `8ec3d9edd9` | `call_sglang_generate` / `_abort_sglang_request` | [common.py:524-740](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/common.py#L524-L740) |
| **Slime** `8ec3d9edd9` | `_start_router` / `ServerGroup.retire_engine` / `Sample._apply_meta_info` | [deployment.py:18-62](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/backends/sglang_utils/deployment.py#L18-L62) · [engine_group.py:106-137](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/backends/sglang_utils/engine_group.py#L106-L137) · [types.py:493-503](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/utils/types.py#L493-L503) |
| **verl** `4f35088dd0` | `LLMServerClient._vllm_request_id` / `generate` | [llm_server.py:90-170](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/llm_server.py#L90-L170) |
| **verl** `4f35088dd0` | `GlobalRequestLoadBalancer.acquire_server` | [router.py:170-206](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/router.py#L170-L206) |
| **verl** `4f35088dd0` | `vLLMHttpServer.generate` / `_park_until_admitted` / `_generate_admitted` | [vllm_async_server.py:638-652](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/vllm/vllm_async_server.py#L638-L652) · [vllm_async_server.py:784-847](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/vllm/vllm_async_server.py#L784-L847) · [vllm_async_server.py:1374-1460](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/vllm/vllm_async_server.py#L1374-L1460) |
| **AReaL** `112f6643fc` | `RouteClient.execute` / `_execute` | [client.py:216-338](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/v2/inference_service/router/client.py#L216-L338) |

跨仓 PR 线索索引（全量聚类见维度一 [PR 锚点页](../../snapshots/2026-12-04/anchors/server_mode_rollout.md)，扩散脉络见 [2026-12-04 跨仓盘点](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)）：
- **1. 独立 Async Server / Router 常驻架构（本篇核心主战场）**：`verl` [#1138](https://github.com/verl-project/verl/pull/1138) · `slime` [#802](https://github.com/THUDM/slime/pull/802) / [#1605](https://github.com/THUDM/slime/pull/1605) / [#1606](https://github.com/THUDM/slime/pull/1606) · `miles` [#899](https://github.com/radixark/miles/pull/899) / [#2051](https://github.com/radixark/miles/pull/2051) / [#2330](https://github.com/radixark/miles/pull/2330) · `areal` [#829](https://github.com/areal-project/AReaL/pull/829) · `skyrl` [#894](https://github.com/skyrl-project/SkyRL/pull/894)
- **2. 独立服务下的权重 Refit 与异步 Eval（地基前提 · 跨进程更新与评测分流至 `#21` / `#14`）**：`verl` [#8395](https://github.com/verl-project/verl/pull/8395) / [#8780](https://github.com/verl-project/verl/pull/8780) / [#4632](https://github.com/verl-project/verl/pull/4632) · `miles` [#1740](https://github.com/radixark/miles/pull/1740)
- **3. 服务化承载多模态 / OPD / 采样重放协议（显式留白 · 分流至 `#16` / `#19` / `#20` / VLM）**：`miles` [#3354](https://github.com/radixark/miles/pull/3354) / [#4035](https://github.com/radixark/miles/pull/4035) / [#4272](https://github.com/radixark/miles/pull/4272) · `areal` [#1496](https://github.com/areal-project/AReaL/pull/1496) / [#1592](https://github.com/areal-project/AReaL/pull/1592) / [#1774](https://github.com/areal-project/AReaL/pull/1774) · `verl` [#6051](https://github.com/verl-project/verl/pull/6051) / [#8010](https://github.com/verl-project/verl/pull/8010) · `relax` [#279](https://github.com/redai-studio/Relax/pull/279)
- **4. 统一推理服务演进与架构试错（显式留白 + 反证教训）**：`relax` [#381](https://github.com/redai-studio/Relax/pull/381) [OPEN] / [#368](https://github.com/redai-studio/Relax/pull/368) [CLOSED] · `roll` [#315](https://github.com/alibaba/ROLL/pull/315) [CLOSED] · `prime-rl` [#1164](https://github.com/PrimeIntellect-ai/prime-rl/pull/1164) → [#1187](https://github.com/PrimeIntellect-ai/prime-rl/pull/1187) (Revert，反证教训：服务化须基于引擎公开的 `AsyncLLM` / HTTP 生命周期契约，靠 import-time 猴补丁与强制进程 `fork` 拼凑多 API Server 难以维护，次日即被回退)

</details>

**证据边界。** 本篇源码摘录、行号、调用链与机制说明均依据本地固定提交 Slime `8ec3d9edd9d19ac08e989770dad502f9e3d4db89`、verl `4f35088dd0e9ff4b914a42db3f6b1ba05e07628e` 与 AReaL `112f6643fcbcaabea0af3c28983488f277a758a8`（及 Prime-RL 回退提交 `4bc31117f`）的静态源码核查；`miles`、`skyrl`、`relax`、`roll` 等其余框架的同类服务化 PR 以及显式留白的跨进程权重传输、OPD/采样重放载荷、PD 分离与自适应并发仅保留分类索引，未在本篇展开静态源码核查或启动多机实测。
