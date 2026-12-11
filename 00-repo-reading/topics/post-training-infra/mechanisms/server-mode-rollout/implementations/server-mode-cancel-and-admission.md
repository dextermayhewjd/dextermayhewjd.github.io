# 源码切口 · 远端取消穿透、先刷回包与准入闸门实现

[专题导航](../README.md) · [先看机制概览](../server-mode-rollout-mechanism.md) · [PR 锚点](../../../snapshots/2026-12-04/anchors/server_mode_rollout.md)

## 1. 一句话核心矛盾

推理引擎变成常驻独立服务后，调用方取消或断连并不会自动释放远端 GPU 槽位，且引擎回包与轨迹写入之间存在竞态窗口。本切口收拢主文 `§1–§3` 移出的三家固定提交源码（Slime `8ec3d9edd9`、verl `4f35088dd0`、AReaL `112f6643fc`），按需核对具体行号与实现。

| 路线 | 谁持有引擎句柄？ | 取消 / 断连怎么处置远端？ | 策略版本从哪带回？ |
| :--- | :--- | :--- | :--- |
| **Slime `8ec3d9edd9`** | 独立 `SGLangEngine` 进程，前挂 `sgl-router` | 先 `_respond` 刷回包再 `record_turn`；中断时查 `/workers` 并发扇出 `POST /abort_request` | 引擎响应 `meta_info["weight_version"]` 追加进 `Sample` |
| **verl `4f35088dd0`** | `vLLMHttpServer` 同进程直持 `AsyncLLM` | `add_request` 返回即减 `_admitting`；`CancelledError` 同进程直调 `engine.abort` | 服务端内存态 `self.global_steps` 写入 `TokenOutput` |
| **AReaL `112f6643fc`** | 远端推理池，经 `/route` 发放 `LeaseResponse` | `asyncio.shield` 护租约；无法证明远端已停时拒扣租约并 `fail_pool` | 发车租约 `lease.weight_version` 原位绑定返回 |

---

## 2. Slime · 先刷 HTTP 回包再记轨迹，断连时查 `/workers` 并发扇出 `abort`

固定提交：[Slime `8ec3d9edd9`](https://github.com/THUDM/slime/tree/8ec3d9edd9d19ac08e989770dad502f9e3d4db89)。

### 2.1 先刷 `_respond`，确认未断连再 `record_turn`（防幽灵轮次）

[common.py · L438–469](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/common.py#L438-L469)：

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

### 2.2 跨无状态 `sgl-router` 追杀孤儿槽位：查 `/workers` 并发扇出

网关只连着前置 `sgl-router`，并不知道本次 `rid` 被分给了哪台 worker，因此先向 Router 查 `GET /workers` 拿到全部存活后端，再并发扇出 `POST /abort_request`（直连单引擎返回 `404` 时退化直发）。[common.py · L680–734](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/common.py#L680-L734)：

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

> **批级 Rollout 补充**：Slime 内部批生成非流式路径采用服务器级排空（对每台 worker 调 `/abort_request` `{"abort_all": true}`）；SSE 流式路径（`sglang_streaming_rollout.py:125-183`）将 `abort_mode` 设为 `"request"`，只取消在途单个 Python Task，不误伤同实例其他流。此外，`ServerGroup.retire_engine`（[engine_group.py · L106–137](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/backends/sglang_utils/engine_group.py#L106-L137)）把 `engine_urls` 缓存在 Actor 外部，保证死机也能先摘路由再 `ray.kill`。

---

## 3. verl · `add_request` 立刻放准入计数 + 同进程直调 `engine.abort`

固定提交：[verl `4f35088dd0`](https://github.com/verl-project/verl/tree/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e)。

`vLLMHttpServer` 在同一进程内持有 `self.engine`（`AsyncLLM`）：先经 `_park_until_admitted` 判定副本状态（下线拒单 / 换权挂起 / 正常营业则 `self._admitting += 1` 锁住门缝）；随后只要 `add_request()` 返回，请求已进入引擎有序输入队列、能被后续 `pause_generation()` 覆盖，因此**立刻执行 `self._admitting -= 1`**（不等第 1 个 token，彻底避免高并发排队时换权卡死 5–15s）；协程取消时直接拿 `queue.request_id` 调 `self.engine.abort`，并在 `finally` 中兜底归还尚未释放的 `_admitting` 计数。[vllm_async_server.py · L1381–1459](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/vllm/vllm_async_server.py#L1381-L1459)：

```python
# verl/workers/rollout/vllm/vllm_async_server.py · L1381–1396（准入闸门三路判定）
while self._submission_paused:
    if self._rejecting:
        return TokenOutput(token_ids=[], stop_reason="aborted", extra_fields={"global_steps": self.global_steps})
    await self._resume_event.wait()
self._admitting += 1
return None

# verl/workers/rollout/vllm/vllm_async_server.py · L1424–1459（入队即减计数 + 同进程 abort + finally 兜底）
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
finally:
    if not admitted:
        self._admitting -= 1
    if queue is not None:
        queue.close()
```

正常返回时将内存态 `self.global_steps` 写入 `TokenOutput.extra_fields`，供 `LLMServerClient` 汇总多轮 `min_global_steps / max_global_steps`（[llm_server.py · L150–164](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/llm_server.py#L150-L164)）。

---

## 4. AReaL · 无法证明远端停机时拒扣租约并 `fail_pool`（Fail-Closed）

固定提交：[AReaL `112f6643fc`](https://github.com/areal-project/AReaL/tree/112f6643fcbcaabea0af3c28983488f277a758a8)。

[client.py · L235–239 & L318–338](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/v2/inference_service/router/client.py#L235-L338)：用 `asyncio.shield(task)` 护住租约收尾；遇到超时、断连或 `5xx` 无法证明远端 SGLang 已停时，绝不释放租约计数，直接封闭该池防显存竞态：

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
