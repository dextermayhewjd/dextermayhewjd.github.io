# Server Mode · 一次请求发往独立推理服务，怎样绑定任务，取消怎样传到远端？

[专题导航](README.md) · [源码切口：取消穿透与准入闸门](implementations/server-mode-cancel-and-admission.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/server_mode_rollout.md) · [检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [阅读记录](flow.md) · [阅读清单 #4](../../current-reading-list.md#reading-4)

> **🧠 脑内常驻口袋卡（只记下面 3 条红线 + 4 行故障地图，其余头字段、超时与行号用时查下文）**
>
> **3 条红线**：
> 1. **双层 ID 必须拆开**：会话级 `session_id` 管多轮粘性路由（复用第 1 轮 KV 缓存）与轨迹归集；单轮 `rid` 每轮新铸，管引擎本次生成槽位——混用会槽位冲突，全换会丢前缀缓存。
> 2. **取消必须穿透到远端 + 先刷回包再记轨迹**：客户端超时/断连不会自动停掉后端 GPU 解码，必须凭单轮 `rid` 显式发 `abort`（跨 Router 扇出 `/abort_request`、同进程直调 `engine.abort`，或无法确认停机时租约 Fail-Closed）；必须先确认 HTTP 回包刷写成功再 `record_turn`，严防写入客户端从未收到的“幽灵轮次”。
> 3. **对外标准 OpenAI 协议，对内原位截留三项训练元数据**：对外给 Agent 返回标准文本与 `tool_calls`，对内必须随响应原位带回真实采样 `output_ids`、`logprobs` 和实际执行本轮的策略版本号（`weight_version` / `global_steps`）。
>
> | 线上出什么事 | 脑子里立刻指向哪 | 细节翻哪 |
> | :--- | :--- | :---: |
> | 多轮 KV 命中暴跌或引擎槽位冲突 | 查双层 ID：`session_id` 有没有保持粘性、单轮 `rid` 有没有每轮新铸 | `§0 / §1` |
> | 客户端超时后 GPU 还在白跑（孤儿生成） | 查取消穿透：跨 Router 有没有查 `/workers` 扇出 `abort`，或同进程直调 `engine.abort` | `§1 / §2` |
> | 训练轨迹多出一轮 Agent 没收到的回复 | 查顺序：是不是先 `record_turn` 后 `_respond` 刷回包（写进了幽灵轮次） | `§1` |
> | 换权卡顿 5–15s / 断连后显存竞态 | 查准入闸门是否在 `add_request` 即放行（verl）；跨网无法确认停机是否拒扣租约（AReaL） | `§2 / §3` |
>
> *明确不用背*：`X-SMG-Routing-Key`、`sock_read=900s`、`499` 状态码、`_park_until_admitted`、`EXECUTION_UNCERTAIN` 等具体字段与行号。

## 0. 机制简单介绍

训练推进到策略 `v7` 时，多轮修代码任务 `task-42` 刚在沙箱里跑完第 1 轮测试，现在向常驻的独立推理服务发起**第 2 轮模型请求**。把推理引擎从训练循环里的同步批函数抽成独立服务后，先看清两件事：**一次请求靠哪两个 ID 对齐身份并带回训练字段**，以及**调用方中途超时或断连时，怎样防止远端留孤儿算力、本地留幽灵轨迹**。

### 先看两件事：内外各传什么，断连不管会坏在哪里？

#### 图一 · 对外是标准 OpenAI 请求，对内去程拆两层 ID、回程内外分流

```text
【去程 · 外部标准请求进来，适配层拆出两层 ID】
  Agent CLI (task-42 第 2 轮)
    │  发标准 OpenAI 请求：messages / tools + 会话身份 sid = "task-42"
    ▼
  服务适配层 / Client（承上启下的“翻译官”）
    ├─ 会话 ID：session_id = "task-42"（多轮不变）──► 交给 Router：粘性路由回原机，复用第 1 轮 KV 缓存
    └─ 单轮 ID：rid = "9f3a..."      （每轮新铸）──► 交给推理引擎：定位本次解码槽位，防重试/并发冲突
          │
          ▼
  常驻推理引擎（当前加载策略 v7）──► 完成第 2 轮解码，返回完整结果给适配层

【回程 · 适配层把引擎返回一拆为二（内外分流）】
  服务适配层收到引擎完整返回后，拆成两条去向：
    ├─ 对外 ──► 回给 Agent CLI：标准 OpenAI 文本 / tool_calls（Agent 完全不感知 RL 细节）
    └─ 对内 ──► 截留进训练轨迹：真实采样 output_ids + 逐位置 logprobs + 实际版本 weight_version="v7"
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

接着图三第一行。外部 Agent CLI 拿着临时令牌 `Bearer task-42` 调 `OpenAIAdapter`，网关后面隔着独立 `sgl-router`，再往后是多台 `SGLangEngine` HTTP 实例（[Slime 8ec3d9edd9](https://github.com/THUDM/slime/tree/8ec3d9edd9d19ac08e989770dad502f9e3d4db89)）。这里有两个朴素想法会翻车：
- **✘ 朴素想法 1：引擎一返回生成结果，先写进训练轨迹再回给 Agent** → 生成期间客户端若已超时断开，轨迹里会凭空多出一轮 Agent 从未见过的“幽灵轮次”，下一轮上下文直接错位；
- **✘ 朴素想法 2：客户端超时时只断本地 HTTP 连接** → 无状态 Router 不会穿透断连，后端 GPU 继续空跑到 `max_new_tokens`，留下白占显存的孤儿算力。

**图四-1 · 第一幕：正常走通一次请求，为什么必须“先刷 HTTP 回包，再记训练轨迹”？（步骤 ①–⑥）**

```text
阶段                  发生了什么                                       说明
──────────────────    ─────────────────────────────────────────────    ──────────────────────
1. 收到第 2 轮请求    Agent 带 Bearer "task-42" 调 /v1/chat/completions
       │              ① 认领会话 sid="task-42"，查未关闭/未超轮次      会话 ID 多轮不变
       │              ② 新铸单轮 rid="9f3a..."                         每轮新铸，防槽位冲突
       ▼
2. 转发给后端推理     带头 X-SMG-Routing-Key="task-42" 发给 sgl-router 粘性路由，复用第 1 轮 KV
       │              Router 转给某台 SGLangEngine，在策略 v7 下解码
       ▼
3. 拿回双份结果       引擎返回：output_ids + logprobs + weight_ver=v7  对内留齐三项训练元数据
       │              网关拼好标准 OpenAI JSON/SSE 回复                对外保持标准协议
       ▼
4. 先刷回包给 Agent   await _respond() 把回复真正写入 HTTP 连接
       ├── ✘ 写入报错（ConnectionResetError：客户端早已超时断开！）
       │     ──► 直接返回 499，跳过下一步 record_turn()！              绝不写进“幽灵轮次”！
       └── ✔ 刷写成功（客户端确实收到了这一轮回复）
               │
               ▼
5. 落入训练轨迹       manager.record_turn("task-42", ...)              轨迹与 Agent 视角一致
```

**图四-2 · 第二幕：生成中途超时/断连，为什么必须查 `/workers` 并发扇出 `abort`？**

```text
Agent / 会话超时器 ──► 取消本地请求（CancelledError / TimeoutError）
  │
  ▼  核心困境：网关只连着前置 sgl-router，根本不知道 rid="9f3a" 被 Router 派给了哪台 worker！
  │
  ├─ ✘ 朴素做法：只断掉本地 HTTP 连接
  │     ──► 无状态 Router 不会穿透断连，后端 GPU 继续空跑到 max_new_tokens（孤儿算力！）
  │
  └─ ✔ Slime 做法：_abort_sglang_request(sglang_url, rid)
        1. 先向 Router 查 GET /workers，拿到全部存活后端 worker 地址列表
           （若返回 404 说明是直连单引擎，直接向该地址发 abort）
        2. 并发向所有 worker 扇出 POST /abort_request {"rid": "9f3a"}：
             • worker-0（没跑这个 rid）──► 空操作返回
             • worker-1（正在跑 9f3a！）──► 立刻中止解码、释放 KV 与显存槽位 ✔
             • worker-2（没跑这个 rid）──► 空操作返回
```

**失败与取消出口：按步骤核对远端槽位与轨迹状态**

| 阶段 | 触发场景 | 网关 / 引擎动作 | 轨迹与算力结果 |
| :--- | :--- | :--- | :--- |
| 1. 接入 | 会话已 `shutdown_session` 关闭，或达最大轮次上限 | 直接返回 `503 session closed` 或轮次封顶响应 | 未创建 `rid`，不触达推理引擎，不写新轮次 |
| 1. 拼输入 | `len(prompt_ids) >= context_limit`（输入撑满窗口） | 短路返回空 `output_ids`、`finish_reason="length"` | 不发远端 `/generate`，避免触发引擎 `400` 报错 |
| 2–3. 生成 | 会话总超时取消在途任务，或读取超时/断连 | 捕获异常后查 `/workers` 扇出 `{"rid": rid}` | 远端引擎立即释放 KV 槽位；异常上抛，跳过 `record_turn` |
| 3. 换权 | 换权窗口服务端主动中止（`finish_reason == "abort"`） | 开启 `partial_rollout` 保留前缀续写（交 `#7`）；否则中止 | 已生成片段记录各自 `weight_version` |
| 4. 刷回包 | 引擎已返回，但 `_respond` 刷回包时客户端已断连 | 捕获 `ConnectionResetError` 返回 `499` | 跳过第 5 步 `record_turn`，拒收客户端未收到的幽灵轮次 |

> 想直接看 `_respond` 防幽灵轮次、`_abort_sglang_request` 扇出与批级排空源码，见 [源码切口：取消穿透与准入闸门](implementations/server-mode-cancel-and-admission.md#2-slime--先刷-http-回包再记轨迹断连时查-workers-并发扇出-abort)。

---

## 2. verl · 内嵌 `AsyncLLM` 双模副本下，协程取消怎样直通引擎调度核？

接着图三第二行。如果 Agent 循环就跑在集群内部的协程里（如 `verl` 的 `ToolAgentLoop`），再走跨进程 HTTP 序列化和 Router 扇出就不划算了。`verl` 把每个推理副本做成 `vLLMHttpServer` Ray Actor，**在同一个进程里直接持有 `self.engine`（`AsyncLLM`）**（[verl 4f35088dd0](https://github.com/verl-project/verl/tree/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e)），对外暴露 HTTP、对内直走 Ray RPC。

**图五-1 · 第一幕：同进程直持引擎后，取消为什么不用跨网扇出？**

```text
阶段                  发生了什么                                       说明
──────────────────    ─────────────────────────────────────────────    ──────────────────────
1. 粘性选定副本       LLMServerClient 按 session_id="task-42"          多轮落回同一台推理副本
       │              经负载均衡器选中同一台 vLLMHttpServer 副本       尽量复用前缀 KV 缓存
       ▼
2. 新铸单轮 ID        默认新铸 _vllm_request_id（每轮不同）            防并发/重试槽位冲突
       │              经 Ray RPC 调该副本的 generate()                 同集群内走 RPC，免序列化
       ▼
3. 过准入闸门进引擎   _park_until_admitted() ──► engine.add_request()  换权闭闸挂起，下线拒单
       │              循环 await queue.get() 等生成结束
       ├── ✔ 正常完成 ──► 返回 TokenOutput + global_steps=v7           直接盖内存态版本号
       └── ✘ 协程被取消（CancelledError）
             ──► 同进程直调 self.engine.abort(queue.request_id)        无需查 /workers 扇出！
                                                                       毫秒级直达引擎调度核 ✔
```

**图五-2 · 第二幕：为什么准入计数在 `add_request` 返回就减 1，不等第 1 个 token？**

```text
场景：并发请求数 > max_num_seqs，新请求进了引擎但排在 vLLM WAITING 队列；此时训练端触发换权！

✘ 早期错误做法（等引擎吐出第 1 个 token 才算“已准入”）：
  换权想调 pause_generation / abort_all_requests()
    └─► 必须先等所有“准入中（_admitting > 0）”的请求落定
    └─► 可排在 WAITING 队列里的请求迟迟没吐第 1 个 token，_admitting 降不到 0！
    └─► 结果：换权窗口白白卡死 5–15 秒！

✔ verl 正解（add_request 返回瞬间立刻 self._admitting -= 1）：
  一旦 add_request() 返回 ──► 请求已在引擎有序输入队列内 ──► 后续 pause_generation 必能覆盖它！
  立刻释放准入计数 ──► 换权窗口零等待秒切 ✔
```

> 想直接看 `vllm_async_server.py` 准入计数与同进程 `engine.abort` 源码，见 [源码切口 §3](implementations/server-mode-cancel-and-admission.md#3-verl--add_request-立刻放准入计数--同进程直调-engineabort)。

---

## 3. AReaL 轻量对照 · 网络异常无法证明远端已停时，为什么不能退还租约？

`verl` 能同进程直调 `engine.abort`，`Slime` 会尽力扇出 `/abort_request`，但如果在跨网络 HTTP 模式下，**连生成连接本身都遇到超时 / `5xx`，调用方其实无法证明远端 SGLang 真的停下来了**。`AReaL` 的 `RouteClient` 给出了第三种保守（Fail-Closed）解法：

**图六 · 跨网超时或 `5xx` 无法证明远端停机时，为什么绝不能退还租约？**

```text
阶段                  发生了什么                                       说明
──────────────────    ─────────────────────────────────────────────    ──────────────────────
1. 申领带版本租约     向 /route 申请 Lease（绑定 weight_version=v7）   发车前与换权/卸载互斥
       │              用 asyncio.shield(task) 护住内部执行协程         防外层 cancel 掐断收尾
       ▼
2. 发 HTTP 请求推理   向远端 SGLang 池发起生成
       ├── ✔ 正常返回 ──► release(lease) 归还租约，返回 (result, v7)   确认远端跑完，安全扣减
       └── ✘ HTTP 超时 / 断连 / 5xx / 响应损坏
             ├─ ✘ 若贸然归还租约：换权/卸载以为“在途请求已清零”
             │    ──► 远端 SGLang 其实还在跑！直接撞上显存与状态竞态！
             └─ ✔ AReaL 保守兜底（Fail-Closed）：
                  ① 绝不扣减该租约计数！
                  ② 调 fail_pool(session) 封闭该池 + 抛 EXECUTION_UNCERTAIN
```

| 路线 | 谁持有引擎句柄？ | 取消 / 超时如何处理远端槽位？ | 权重版本从哪来？ |
| :--- | :--- | :--- | :--- |
| **verl** | `vLLMHttpServer` 同进程直持 `AsyncLLM` | 捕获 `CancelledError` 同进程直调 `engine.abort(queue.request_id)` | 服务端内存态 `self.global_steps` 写入 `TokenOutput` |
| **Slime** | 独立 `SGLangEngine` 进程，前挂 `sgl-router` | 查 Router `/workers` 后向全体后端并发扇出 `POST /abort_request` | 引擎响应 `meta_info["weight_version"]` 追加进 `Sample` |
| **AReaL** | 远端推理池，经 `/route` 发放 `LeaseResponse` | `asyncio.shield` 护租约；无法确认远端已停时拒扣租约并 `fail_pool` | 发车租约 `lease.weight_version` 原位绑定本次返回 |

> 想直接看 AReaL `RouteClient` `fail_pool` 源码，见 [源码切口 §4](implementations/server-mode-cancel-and-admission.md#4-areal--无法证明远端停机时拒扣租约并-fail_poolfail-closed)。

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
