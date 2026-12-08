# 长尾中断续跑 · 主动暂停慢任务时保存什么，跨版本续写怎样接回训练？

[专题导航](README.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/partial_rollout_abort.md) · [检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [阅读记录](flow.md) · [阅读清单 #7](../../current-reading-list.md#reading-7)

## 0. 机制简单介绍

紧接 [#4 Server Mode](../server-mode-rollout/README.md) 的同一条多轮修代码任务 `task-42`：它在策略 `v7` 下已完成第 1 轮工具调用，改写了沙箱里的 `solution.py` 并把测试输出拼回上下文；现在正处于**第 2 轮长生成**（单轮预算 `2048` token，已采出 `600` token）。此时本步其余快任务已凑齐训练 batch（或异步权重发布窗口 `v7 → v8` 到来），调度器**主动向推理引擎发出暂停/中止**。

### 先看两件事：沙箱活没活决定存什么，跨版拼起来后哪三处容易错账？

#### 图一 · 同样在 `600 / 2048` token 被主动中断，沙箱会话的存活态决定三条续跑路

```text
task-42 在第 2 轮已采出 600 token 时收到主动 Pause / Abort（v7 → v8）
  │
  ├─ 路径 A · 外部 Agent 沙箱仍存活（Slime OpenAIAdapter / verl ToolAgentLoop）：
  │    代理/客户端不断开与沙箱的连接 ──► 原地把 600 token 拼进请求前缀，等 v8 就绪后继续补完剩余 1448 token
  │    ──► 沙箱内第 1 轮改好的 solution.py 原封不动，第 1 轮工具零重跑
  │
  ├─ 路径 B · 无外挂会话的平铺生成样本（Slime sglang_rollout 批切步）：
  │    保留 Sample 上已采出的 600 token + logprobs（标 ABORTED）──► 回流数据源队列，下一轮由 v8 领回续写
  │
  └─ 路径 C · 多轮脚本会话已随取消关闭（Slime fully_async 中断的 fan-out 分支）：
       旧沙箱已销毁，半截分段无法凭空重开现场 ──► 丢弃该分支半成品，退回生成前保存的 original 输入重跑（仅保留同组已完结 sibling）
```

**先顺着路径 A 和路径 C 的差别看清楚：**能不能接着那 `600` 个 token 往下跑，不取决于队列有没有把对象存下来（见既有局部记录 [任务领取与重试](../transfer-queue/implementations/task-leases-and-retry.md)），而取决于**承载第 1 轮工具副作用的沙箱会话还在不在**。沙箱活着，就在代理环内原地续写；沙箱关了，硬拿半截 token 续写只会撞上空环境，必须整条分支退回原始输入。

#### 图二 · 前 `600` token 来自 `v7`、后 `1448` token 来自 `v8`，拼接尺上盯住三处对齐

```text
同一轮回复（总预算 2048） = [ Prompt + Turn 1 工具结果 ] + [ v7 已采前缀 (600) ] + [ v8 续写后缀 (1448) ]
                                                           │                     │
  ① 剩余预算扣减：续写发给引擎的输入已变长，必须显式传 max_new_tokens = 2048 - 600 = 1448（防吞掉未用完的 prompt 预算）
  ② MoE R3 路由：前 600 个位置锁死 v7 采样时真实走过的专家行；v8 重做 prefill 后只切取并追加末尾 1448 行新路由
  ③ 跨版梯度分叉：
       ├─ 路线甲（Slime 旧段置零）：loss_mask = [0]*600 + [1]*1448  ──► v7 前缀只当无梯度条件上下文，仅训 v8 后缀
       └─ 路线乙（verl / SkyRL 全段入训）：保留逐位置真实 rollout_log_probs（前 600 记 v7、后 1448 记 v8）+ 重要性采样校正
```

#### 图三 · 本篇核对的三个框架各在哪一层？

下面把两个主锚点与一个共卡轻对照放在同一张表里，先分清**谁发暂停指令、半截前缀驻留在哪、跨版本一致靠什么守住**。后文 `§1–§3` 依次展开。

```text
              ① 暂停触发与引擎闸门            ② 续跑载体与工具副作用边界        ③ 跨版本预算 / R3 / 梯度对齐
              ────────────────────────        ──────────────────────────        ──────────────────────────────────
Slime         换权调 pause_generation；       外部沙箱：call_sglang_generate    max_new_tokens -= response_length；
（多载体分流  批切步调 abort_servers_         环内不断连续写；平铺样本：回流    routed_experts_start_len 锁历史路由；
 + 旧段置零） until_idle 排空在途请求         data_source；死会话：退回原输入   mask_offpolicy 置零旧段 loss_mask

verl          vLLMHttpServer 关准入闸门       FullyAsyncLLMServerClient 在      钉死 original_max_tokens 防超发(#7207)；
（客户端透明  pause_generation(mode="abort",  客户端 while 循环内透明拼接       只切 routed_experts[-len(new):]；
 拼前缀）     clear_cache=...) 清旧版 KV      prompt_ids + final_output.tokens  汇总 min/max_global_steps + 逐段 logprob

SkyRL         训推共卡每步凑够 mini_batch     请求冻结驻留引擎内部，可选把      恢复后从断点继续；强制断言使用
（共卡冻结    调 sleep_with_frozen_requests   KV 卸载至主机内存或清 KV 重算     rollout_is / dppo 等采样 logprob 损失
 轻对照）     暂停生成并腾出共享 GPU 给训练
```

---

## 1. Slime · 沙箱还活着还是已经关了？三种续跑载体与副作用边界

接着图三第一行。在 `Slime` 中，“主动中断后往哪存、怎么续”不是单一路径，而是严格按**是否存在外部有状态沙箱会话**拆成两套执行环。[Slime 8ec3d9edd9](https://github.com/THUDM/slime/tree/8ec3d9edd9d19ac08e989770dad502f9e3d4db89)

**图四 · 外部 Agent 代理环内原地续写（上）与内部批级回流队列（下）的正常路径（步骤 ①–⑥）**

```text
【上路：外部 Agent 沙箱存活 —— OpenAIAdapter.call_sglang_generate】
Agent CLI & 沙箱（solution.py 已改）       OpenAIAdapter (call_sglang_generate)           SGLangEngine (v7 → v8)
   │                                                │                                              │
   ├── ① 发起第 2 轮 HTTP 请求（连接保持打开）────►│ captured = Sample(tokens=prompt_ids)         │
   │                                                ├── ② POST /generate (max_new_tokens=2048) ───►│ v7 解码出 600 token
   │                                                │                                              │ 换权触发 pause_generation
   │                                                │◄─ ③ 返回 600 token + finish_reason="abort" ──┤
   │                                                ├─ ④ 见 finish=="abort" 且 partial_rollout=True│
   │                                                │    追加 600 token 至 captured.tokens         │ v8 权重发布完成并恢复生成
   │                                                ├── ⑤ 重发 POST /generate (input=captured,     │
   │                                                │      max_new=1448, routed_experts_start_len)►│ v8 接着补完后 1448 token
   │◄─ ⑥ 拼成完整第 2 轮 TurnRecord 一次性回包 ────┤◄─ 返回 finish_reason="stop" ─────────────────┤

【下路：无外挂沙箱的平铺批生成 —— sglang_rollout】
   切步收齐 target_data_size ─► abort() 扇出排空 ─► 收集 status==ABORTED 且 response_length>0 的组（盖 start_rollout_id）
   ─► data_source.add_samples(aborted_samples) 回流缓冲区 ─► 下一轮 rollout 领回同一 Sample 扣减剩余预算续写
```

按编号核对三处决定行为的源码边界：

1. **步骤 ③–⑤：代理层吃掉引擎 `abort`，外部沙箱全程无感。** 换权重触发 `engine.pause_generation(mode="abort")` 时，SGLang 提前结束本次请求并返回 `finish_reason.type == "abort"`。`call_sglang_generate` 只要确认开启了 `partial_rollout` 且尚未达到 `max_new_tokens`，就不跳出 `while` 循环，而是把刚拿到的 `600` 个 token 追加进 `captured.tokens`，带上 `routed_experts_start_len` 锁住历史路由长度，原地发下一次 `/generate`。对沙箱里的 Agent 而言，第 2 轮 HTTP 调用只是稍微慢了一点，第 1 轮已写入的 `solution.py` 根本不会被重跑。[common.py · L580–594 & L659–680](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/common.py#L580-L680)

```python
# slime/agent/adapters/common.py · L580–593 & L659–666
while captured.response_length < max_new_tokens:
    payload = {
        "rid": rid, "input_ids": captured.tokens,
        "sampling_params": {**sp, "max_new_tokens": max_new_tokens - captured.response_length},
        "return_logprob": True, **request_options,
    }
    if request_options.get("return_routed_experts") and captured.response_length:
        start = captured.get_rollout_routed_experts_length()
        if start != len(captured.tokens) - 1:
            raise ValueError("R3 continuation must preserve every historical routing row")
        payload["routed_experts_start_len"] = start
    ...
    captured.append_response_tokens(adapter.rollout_args, tokens=output_ids, log_probs=output_log_probs, meta_info=meta)
    if finish != "abort" or not partial_rollout:
        break
```

2. **下路批级回流 vs 死会话分支回退：绝不拿已关闭会话的半截分段硬续。** 平铺单序列样本没有外挂沙箱，`sglang_rollout.abort()` 只挑出 `status == ABORTED and response_length > 0` 的组打上 `start_rollout_id` 交回 `data_source.add_samples`（[sglang_rollout.py · L476–489, L790–791](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/sglang_rollout.py#L476-L489)）。但在 `fully_async_rollout` 中，若自定义多轮生成器产出的分段列表（`list[Sample]`）因中止而退出了外部会话，完成回调调 `prepare_retry_group` 会**把含 `ABORTED/PENDING` 的整条多轮分支替换回生成前深拷贝的 `original` 输入**，同时保留同组里已经跑完的 sibling 不重算。[fully_async_rollout.py · L246–270](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/fully_async_rollout.py#L246-L270) · [base_types.py · L107–121](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/base_types.py#L107-L121)

```python
# slime/rollout/base_types.py · L107–121
def prepare_retry_group(inputs, results):
    """Keep finished trajectories; restart interrupted fan-outs from their inputs.
    Segments from a closed agent session cannot resume generation on their own.
    Flat partial responses remain valid inputs to generators that resume tokens.
    """
    return [
        (
            original
            if isinstance(result, list)
            and any(sample.status in (Sample.Status.ABORTED, Sample.Status.PENDING) for sample in iter_samples(result))
            else result
        )
        for original, result in zip(inputs, results, strict=True)
    ]
```

**失败与回退出口：按图四的步骤编号核对载体去向与工具副作用**

| 步骤 / 分支 | 触发条件 | 框架动作 | 载体状态与工具副作用结果 |
| :--- | :--- | :--- | :--- |
| 上路 ④–⑤ | 引擎仍处于换权暂停队列中，续写请求立刻被 `abort` 且 `output_ids` 为空 | 进入 `partial_rollout_backoff` `await asyncio.sleep(0.1)` 后继续循环 | 避免在权重发布窗口内空转打爆引擎；沙箱连接继续保活 |
| 上路 ①–⑤ | Agent 客户端自身超时或协程收到 `CancelledError` | `except` 块调 `_abort_sglang_request` 扇出释放 `rid`，随后在 `finally` 调 `drop_session` | 属于会话终态退出而非跨版续跑；按退出分支落 `0` 分或标 `ABORTED` 剔除 |
| 下路 `abort()` | 被中止的平铺样本尚未吐出任何 token（`response_length == 0`） | `abort()` 过滤跳过该组，不作为 partial 样本回流记账 | 无已付出解码算力可复用，避免空壳半成品污染 `start_rollout_id` |
| 多轮 Python 脚本 | `retool` / `tau-bench` / `search-r1` 等在单函数内手写工具循环且未持久化环境 | 入口直接 `assert not args.partial_rollout` 拒绝启动 | 显式阻断“重进函数把工具再跑一遍”的隐式重复副作用 |
| `fully_async` 回调 | 组内样本 A（多轮 `list[Sample]`）被 `ABORTED`，同组样本 B 已 `COMPLETED` | `prepare_retry_group` 将 A 还原为 `original` 输入，保留 B 的完整输出与奖励 | 下次调度只重跑 A（新开干净会话），B 在 `generate_and_rm_group` 中直接跳过不重算 |

<details>
<summary>展开看流式 SSE 请求级取消与早期 PartialRolloutFn 回退教训</summary>

1. **SSE 流式请求级取消（`abort_mode = "request"`）的元数据边界**：`sglang_streaming_rollout.py:48-183` 每收到一个 SSE chunk 就实时写入 `sample`，切步 `abort()` 时直接 `task.cancel()` 掐断流连接，无需等待 `/abort_request` 返回已采文本。但该文件头部显式提醒：SGLang 只在**最后一个终态 chunk** 附带 `top_p` 支撑集与 `routed_experts`，因此开启采样支撑集重放（`#20`）或 MoE R3（`#19`）时必须走服务端 `abort` 以拿到终态元数据。
2. **`slime #172 → #186`（`d0712a50`）次日回退的反证教训**：早期 `#172` 曾尝试复制整份 `sglang_rollout_legacy.py` 并在外层包一套独立的 `PartialRolloutFn` 抽象，结果把半成品回收与主 `Sample` / `DataSource` 缓冲队列割裂成两套平行状态机，次日即在 `#186` 被完整回退，最终收敛为统一的 `(output, aborted_samples) → data_source.add_samples` 契约。

</details>

---

## 2. verl · 客户端透明拼前缀续写时，剩余预算与 MoE 路由怎样防越界？

接着图三第二行。在 `verl` 的异步架构中，内嵌 `AsyncLLM` 的 `vLLMHttpServer` 副本在换权重时调用 `abort_all_requests()`：先关上准入闸门（新来的请求在 `_park_until_admitted` 挂起），再调 `self.engine.pause_generation(mode="abort", clear_cache=clear_cache)` 中止全部在途请求并清空旧版前缀 KV 缓存（含挂接的 Mooncake 等外部 KV 存储，防止新权重读到旧权重的 KV 状态）。上游 `ToolAgentLoop` 无需感知这次中断——底层的 `FullyAsyncLLMServerClient.generate` 会在 `while True` 循环里收到 `stop_reason="aborted"`，等待 1 秒后用 `prompt_ids + final_output.token_ids` 自动续写。[verl 4f35088dd0](https://github.com/verl-project/verl/tree/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e)

**图五 · 从 `vLLMHttpServer` 换权中止到 `FullyAsyncLLMServerClient` 透明续写闭环**

```text
ToolAgentLoop (task-42 第 2 轮，仍持有工具环境实例)
  └─ FullyAsyncLLMServerClient.generate(prompt_ids=[P(300)], sampling_params={})
       ├─ 入口补齐：original_max_tokens = configured_response_length (2048)，拷贝独立 sampling_params
       └─ while True:
            ├─ 第 1 次 super().generate(prompt_ids=[P(300)], max_tokens=2048)
            │    └─ v7 采出 600 token 后撞上换权 pause_generation(mode="abort", clear_cache=True)
            │       返回 TokenOutput(token_ids=[T1..T600], stop_reason="aborted", global_steps=7)
            ├─ 合并输出：final_output 攒下 600 token、log_probs 与 v7 的 routed_experts；min_global_steps = 7
            ├─ 扣减预算：sampling_params["max_tokens"] = 2048 - 600 = 1448；sleep(1) 等新权重开闸
            ├─ 第 2 次 super().generate(prompt_ids=[P(300) + T1..T600], max_tokens=1448)
            │    └─ v8 重新 prefill 900 token 并续写完剩余 1448 token，返回 stop_reason="stop", global_steps=8
            └─ 增量切路由：仅取 output.routed_experts[-1448:] 拼在 v7 路由之后；max_global_steps = 8 → 返回完整单轮输出
```

把这段循环拆开，能看到两个极易在生产中踩中的隐蔽缺陷：

1. **为什么漏钉 `original_max_tokens` 会白白超发最慢的尾部 token（`#7207`）？** `verl` 的 Agent Loop 默认不在 `sampling_params` 里塞 `max_tokens`，而是依赖服务端默认公式 `min(response_length, prompt_length + response_length - len(input_ids))`。第 1 次发车时 `input_ids` 只有 `300` 个真 prompt，算出来是 `2048` 没问题；但第 2 次续写发过去的是 `300 + 600 = 900` 个 token——服务端无法区分其中 `600` 个其实是已生成的回复，误把这 `600` 个 token 从**最大允许的 prompt 额度（例如 `2048`）**里扣掉，结果给续写放行了 `2048 + 2048 - 900 = 3148`（再与 `2048` 取小得 `2048`）而非 `1448`！整轮实际吐出 `2648` 个最耗显存带宽的长序列尾部 token，最后又在 Agent Loop 里被 `[:2048]` 一刀切掉。`#7207` 在客户端入口显式将空缺的 `original_max_tokens` 钉死为 `response_length`，才让续写预算扣减真正生效。[llm_server.py · L265–276 & L347–363](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/llm_server.py#L265-L363)

```python
# verl/workers/rollout/llm_server.py · L271–275 & L347–361
if original_max_tokens is None:
    response_length = self._configured_response_length()
    if response_length is not None:
        limit_key = "max_tokens"
        original_max_tokens = response_length
        sampling_params[limit_key] = response_length
...
if original_max_tokens is not None:
    sampling_params[limit_key] = original_max_tokens - len(final_output.token_ids)
    if len(final_output.token_ids) >= original_max_tokens:
        final_output.stop_reason = "length"
        break
should_retry = True
if hasattr(self.config, "async_training") and not self.config.async_training.partial_rollout:
    should_retry = False
if output.stop_reason not in ("aborted", "abort") or not should_retry:
    break
```

2. **`v8` 重做 Prefill 时，MoE R3 专家路由必须只切新生成的尾巴（`#6029/#6046/#7158`）。** 因为换权重时 `clear_cache=True` 清掉了 `v7` 的 KV 缓存，`v8` 接手 `[P(300) + T1..T600]` 时会用新路由器权重对前 `900` 个 token 重新走一遍门控。如果直接拿第 2 次返回的 `output.routed_experts` 覆盖 `final_output.routed_experts`，前 `600` 个由 `v7` 采出的 token 就被偷换成了 `v8` 的专家索引。客户端只截取末尾 `-len(output.token_ids):` 追加到历史数组后，保证每一段 token 绑定各自采样时刻的真实路由。[llm_server.py · L307–315](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/llm_server.py#L307-L315)

```python
# verl/workers/rollout/llm_server.py · L307–315
# On partial rollout resume the model version may differ, so keep
# existing routing and only append routing for newly generated tokens.
if output.routed_experts is not None and len(output.token_ids) > 0:
    if final_output.routed_experts is None:
        final_output.routed_experts = output.routed_experts
    else:
        final_output.routed_experts = np.concatenate(
            [final_output.routed_experts, output.routed_experts[-len(output.token_ids) :]]
        )
```

<details>
<summary>展开看 SkyRL 训推共卡冻结（sleep_with_frozen_requests）与 KV 缓存去留取舍</summary>

当集群规模较小、推理引擎与训练器共享同一批 GPU（`colocate_all=true`）时，`SkyRL` 的 `PartialRolloutRayPPOTrainer`（[partial_rollout_trainer.py · L35–39, L149–156](https://github.com/skyrl-project/SkyRL/blob/0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95/skyrl/train/partial_rollout_trainer.py#L35-L156)）保持 `num_parallel_generation_workers` 个组在途，每凑齐 `policy_mini_batch_size` 个完成组就调 `sleep_with_frozen_requests(offload_kv=...)`：在途请求不退回外部队列，而是冻结在引擎内部，腾出 GPU 跑完训练并同步完新权重后再原地唤醒续跑。其中 `clear_kv_cache_on_weight_sync` 显式暴露了工程权衡：设为 `false` 时把旧 KV 卸载到主机内存，恢复最快但后半段注意力读的是旧权重的 KV 状态；设为 `true` 时丢弃旧 KV，靠引擎重置前缀缓存触发新权重重新 prefill。同时 SkyRL 提醒开启 `sticky_least_loaded` 路由，避免一致性哈希把长尾续跑请求全部堆死在同一台引擎上耗尽 KV。

</details>

---

## 3. 跨版本（`v7 + v8`）拼成一条样本后，训练端怎么算梯度？

回到图二的 `③ 跨版梯度分叉`。现在 `task-42` 的第 2 轮终于跑完了：前 `600` 个 token 由 `v7` 采样产生，后 `1448` 个 token 由 `v8` 采样产生，训练器此时正准备用这批数据更新 `v8 → v9`。同一条序列里混着两代策略的动作，开源框架分化出两条明确的自洽路线：

1. **路线甲 · 旧段置零屏蔽（Slime `--mask-offpolicy-in-partial-rollout`，`#1445`）：** 下一轮 `generate_and_rm` 领回半成品样本时，只要发现 `sample.response_length > 0`，在发起续写前先把已有响应区间的 `sample.loss_mask` 全部刷成 `0`；随后 `v8` 续写出的新 token 经 `Sample.append_response_tokens(..., trainable=True)` 追加 `[1] * len(tokens)`。这样 `v7` 的 `600` 个 token 在训练前向里只充当无梯度的上下文条件，反向传播只对 `v8` 新采出的 `1448` 个 on-policy token 求导。[sglang_rollout.py · L295–298](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/sglang_rollout.py#L295-L298) · [types.py · L370–376](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/utils/types.py#L370-L376)

```python
# slime/rollout/sglang_rollout.py · L295–297
if args.partial_rollout and args.mask_offpolicy_in_partial_rollout and sample.response_length > 0:
    sample.loss_mask = [0] * sample.response_length

# slime/utils/types.py · L370–375（续写返回后追加新一段 mask = 1）
if tokens:
    self.tokens += tokens
    self.response_length += len(tokens)
    if self.loss_mask is None:
        self.loss_mask = [1] * previous_response_length
    self.loss_mask += [1 if trainable else 0] * len(tokens)
```

2. **路线乙 · 逐位置保留采样 `logprob` + 重要性采样全段入训（verl / SkyRL）：** 不屏蔽 `v7` 前缀，让全部 `2048` 个响应 token 都参与梯度计算。前提是**绝对不能在训练侧拿单一参考快照去“重算整条序列的 `old_log_probs`”**——因为没有任何一版单一权重同时生成了前半截和后半截！每个位置必须携带采样当刻引擎原位记下的 `rollout_log_probs`（前 `600` 个对应 $\pi_{v7}$，后 `1448` 个对应 $\pi_{v8}$），配合 `rollout_is` / `dppo` / TIS 等重要性比率损失修正分布偏移（`SkyRL` 在 `FullyAsyncRayPPOTrainer` 启动时对此做硬断言，见 [fully_async_trainer.py · L391–397](https://github.com/skyrl-project/SkyRL/blob/0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95/skyrl/train/fully_async_trainer.py#L391-L397)）；`verl` 同时上报 `trajectory_spans = max_global_steps - min_global_steps + 1`（本例为 `8 - 7 + 1 = 2` 版）与 `trajectory_staleness` 监控跨版跨度（[trainer_base.py · L1947–1957](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/trainer_base.py#L1947-L1957)）。

| 对照维度 | 路线甲：旧段置零屏蔽（Slime `mask_offpolicy_in_partial_rollout`） | 路线乙：逐段采样 `logprob` 全段入训（verl / SkyRL / Slime 默认不置零） |
| :--- | :--- | :--- |
| **`task-42` 第 2 轮 `loss_mask`** | `[0] * 600`（`v7` 段）`+ [1] * 1448`（`v8` 段） | `[1] * 2048`（除工具输出外的模型采样段全保留） |
| **对损失函数的硬约束** | 受训段全由最新权重生成，兼容依赖单一 on-policy 假设的常规损失 | **必须**使用基于 `rollout_log_probs` 的重要性校正损失（接 `#9 TIS/MIS`） |
| **样本效率 vs 梯度方差** | 丢弃前 `600` token 的梯度信号（跨多步反复被切时有效 token 缩水），但无旧版偏移方差 | `100%` 复用长尾全部解码算力，但跨越多代版本（`trajectory_spans` 大）时重要性权重方差升高 |

---

## 4. 代码核对清单（二次对照用）<a id="code-check"></a>

`§0–§3` 已经讲完机制。本节用来在拿到真实日志或 PR 时做代码级对照。固定版本：Slime `8ec3d9edd9`、verl `4f35088dd0`、SkyRL `0c1a0f02cd`、AReaL `112f6643fc`。

| 白板错觉 | 你需要记住的一句话 | 遇到时去哪查 |
| :--- | :--- | :--- |
| 开个 `partial_rollout=True`，任何多轮工具脚本中断后都能自动接着跑 | 沙箱会话若已随协程取消关闭，半截分段拼不回工具现场；只有代理层保活外部沙箱不断连才能原地续写，死会话分支必须退回原始输入 | Slime 代理环内续写 `call_sglang_generate`（[common.py · L580–680](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/common.py#L580-L680)）vs 死会话回退 `prepare_retry_group`（[base_types.py · L107–121](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/base_types.py#L107-L121)）及手写多轮断言（[generate_with_retool.py · L217](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/examples/retool/generate_with_retool.py#L217)） |
| 续写只要把 `prompt_ids + 已采前缀` 扔回引擎，服务端默认长度限制会兜底 | 服务端默认 `prompt_len + resp_len - len(input_ids)` 会把已采前缀扣在未用完的 prompt 预算上，超发最慢的尾部 token；必须在客户端钉死并扣减累计响应预算 | verl `#7207` `original_max_tokens - len(final_output.token_ids)`（[llm_server.py · L265–276, L347–353](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/llm_server.py#L265-L353)）<br>Slime `sampling_params["max_new_tokens"] -= sample.response_length`（[sglang_rollout.py · L172](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/sglang_rollout.py#L172)） |
| `v8` 续写重做 Prefill 时，顺便用 `v8` 返回的整段 MoE 专家路由更省事 | `v8` prefill `v7` 前缀选出的专家已偏离 `v7` 采样真实路径，直接覆盖会破坏 R3 路由重放；只能保留旧段路由并追加新生成区间 | Slime `routed_experts_start_len` 严格校验（[sglang_rollout.py · L190–200](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/sglang_rollout.py#L190-L200) · [types.py · L440–481](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/utils/types.py#L440-L481)）<br>verl `output.routed_experts[-len(output.token_ids):]`（[llm_server.py · L309–315](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/llm_server.py#L309-L315)） |
| 看到 PR 标题写 `support partial rollout groups`（如 `AReaL #1721`）就是在做中断续跑 | “Partial Group”在部分框架指同组个别 session 失败时允许**残缺 GRPO 组**归一化入训，压根没有跨步保存和续写前缀 | AReaL `drop_incomplete_group` / `min_usable_group_size`（[workflow.py · L306–346](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/v2/inference_service/controller/workflow.py#L306-L346)） |

### 上下游衔接（接回 `#4`、`#8`，交接 `#6`、`#9/#19` 与镜像篇 `#17`）

| 机制交接 | 交付给谁 / 从谁取数 | 下一步该去哪里查？ |
| :--- | :--- | :--- |
| **`#4 Server Mode` / `#8 缓冲队列` → `#7 长尾中断续跑`** | `#4` 独立服务在换权窗口返回 `finish_reason="abort"`；`#8` 数据源缓冲与租约层接收回流的 `aborted_samples` 或 `prepare_retry_group` 归还组 | [Server Mode 专题](../server-mode-rollout/README.md) · [局部记录：任务领取与重试](../transfer-queue/implementations/task-leases-and-retry.md) |
| **`#7 长尾中断续跑` → `#6 全异步与 Staleness`** | 跨多步续跑拉长了样本年龄（`start_rollout_id` / `min_global_steps`），由批级陈旧度策略（`max_staleness` / `stale_group_policy`）决定等待或丢弃 | [阅读清单 #6（全异步解耦与 Staleness 控流）](../../current-reading-list.md#reading-6) |
| **`#7 长尾中断续跑` → `#9 训推分布对齐` / `#19 MoE R3`** | 路线乙携带的跨版逐位置 `rollout_log_probs` 交 `#9` 做重要性比率修正；分段拼接好的 `routed_experts` 交 `#19` 在变长打包后重放 | [阅读清单 #9](../../current-reading-list.md#reading-9) · [阅读清单 #19](../../current-reading-list.md#reading-19) |
| **`#7 主动暂停续跑` ↔ `#17 意外崩溃恢复`（镜像对照）** | 本篇是调度器在进程与沙箱存活时**有计划主动暂停**；若 Worker / Pod 在同一时刻**意外崩溃掉线**，磁盘留下了什么、工具半途崩溃怎样防重，转入 `#17` | [阅读清单 #17（In-Flight Rollout Checkpoint & 前缀恢复）](../../current-reading-list.md#reading-17) |

<details>
<summary>展开看核心源码文件行号速查表与跨仓 PR 线索</summary>

| 仓库（固定提交） | 关键入口函数 | 源码文件与行号 |
| :--- | :--- | :--- |
| **Slime** `8ec3d9edd9` | `generate` / `generate_and_rm` / `abort` / `generate_rollout` | [sglang_rollout.py:158-256](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/sglang_rollout.py#L158-L256) · [sglang_rollout.py:289-380](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/sglang_rollout.py#L289-L380) · [sglang_rollout.py:442-489](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/sglang_rollout.py#L442-L489) · [sglang_rollout.py:789-792](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/sglang_rollout.py#L789-L792) |
| **Slime** `8ec3d9edd9` | `call_sglang_generate` / `generate_streaming` | [common.py:524-700](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/agent/adapters/common.py#L524-L700) · [sglang_streaming_rollout.py:48-183](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/sglang_streaming_rollout.py#L48-L183) |
| **Slime** `8ec3d9edd9` | `AsyncRolloutWorker._make_done_cb` / `prepare_retry_group` / `Sample.append_response_tokens` | [fully_async_rollout.py:246-275](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/fully_async_rollout.py#L246-L275) · [base_types.py:107-121](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/base_types.py#L107-L121) · [types.py:277-503](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/utils/types.py#L277-L503) |
| **verl** `4f35088dd0` | `vLLMHttpServer.abort_all_requests` / `resume_generation` / `_park_until_admitted` | [vllm_async_server.py:824-837](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/vllm/vllm_async_server.py#L824-L837) · [vllm_async_server.py:1322-1385](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/vllm/vllm_async_server.py#L1322-L1385) |
| **verl** `4f35088dd0` | `FullyAsyncLLMServerClient.generate` / `trajectory_spans` 指标 | [llm_server.py:230-370](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/llm_server.py#L230-L370) · [trainer_base.py:1943-1965](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/trainer_base.py#L1943-L1965) |
| **SkyRL** `0c1a0f02cd` | `PartialRolloutRayPPOTrainer._before_training_step` / rollout-logprob 损失断言 | [partial_rollout_trainer.py:86-161](https://github.com/skyrl-project/SkyRL/blob/0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95/skyrl/train/partial_rollout_trainer.py#L86-L161) · [fully_async_trainer.py:387-398](https://github.com/skyrl-project/SkyRL/blob/0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95/skyrl/train/fully_async_trainer.py#L387-L398) |
| **AReaL** `112f6643fc` | 残缺组导出守卫（`#1721` 伪友核查） | [workflow.py:306-346](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/v2/inference_service/controller/workflow.py#L306-L346) |

跨仓 PR 线索索引（全量聚类见维度一 [PR 锚点页](../../snapshots/2026-12-04/anchors/partial_rollout_abort.md)，扩散脉络见 [2026-12-04 跨仓盘点](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)）：
- **1. 引擎侧暂停 / 中止与权重切换协调（地基前提层）**：`slime` [#2](https://github.com/THUDM/slime/pull/2) / [#217](https://github.com/THUDM/slime/pull/217) / [#811](https://github.com/THUDM/slime/pull/811) / [#814](https://github.com/THUDM/slime/pull/814) / [#1632](https://github.com/THUDM/slime/pull/1632) / [#1949](https://github.com/THUDM/slime/pull/1949) · `verl` [#5253](https://github.com/verl-project/verl/pull/5253) · `areal` [#1091](https://github.com/areal-project/AReaL/pull/1091) · `miles` [#190](https://github.com/radixark/miles/pull/190) / [#924](https://github.com/radixark/miles/pull/924) / [#3075](https://github.com/radixark/miles/pull/3075) / [#3375](https://github.com/radixark/miles/pull/3375) · `nemo-rl` [#3839](https://github.com/NVIDIA-NeMo/RL/pull/3839)
- **2. 跨步续跑队列、陈旧度门控与剩余预算（核心主战场上半场）**：`verl` [#6090](https://github.com/verl-project/verl/pull/6090) / [#6882](https://github.com/verl-project/verl/pull/6882) / [#7207](https://github.com/verl-project/verl/pull/7207) · `skyrl` [#579](https://github.com/skyrl-project/SkyRL/pull/579) / [#2670](https://github.com/skyrl-project/SkyRL/pull/2670) / [#2673](https://github.com/skyrl-project/SkyRL/pull/2673) · `miles` [#3381](https://github.com/radixark/miles/pull/3381) · `relax` [#839](https://github.com/redai-studio/Relax/pull/839) · `areal` [#1721](https://github.com/areal-project/AReaL/pull/1721)（注：实为残缺 GRPO 组入训）
- **3. 跨版本续跑后的训练一致性：Loss Mask / MoE R3（核心主战场下半场 + 未合入线索）**：`slime` [#1445](https://github.com/THUDM/slime/pull/1445) · `verl` [#6029](https://github.com/verl-project/verl/pull/6029) / [#6046](https://github.com/verl-project/verl/pull/6046) / [#7158](https://github.com/verl-project/verl/pull/7158) / [#8701](https://github.com/verl-project/verl/pull/8701) [OPEN] · `miles` [#4972](https://github.com/radixark/miles/pull/4972) [OPEN] / [#4736](https://github.com/radixark/miles/pull/4736) [OPEN]
- **4. 典型架构试错与未合入方案（显式留白 + 反证教训）**：`slime` [#172](https://github.com/THUDM/slime/pull/172) → [#186](https://github.com/THUDM/slime/pull/186) (Revert，反证教训见 `§1` 折叠区) · `nemo-rl` [#3506](https://github.com/NVIDIA-NeMo/RL/pull/3506) / [#3507](https://github.com/NVIDIA-NeMo/RL/pull/3507) / [#3508](https://github.com/NVIDIA-NeMo/RL/pull/3508) [CLOSED，后演化为 `#17` 的 `#4500` Turn-Level 快照] · `slime` [#1781](https://github.com/THUDM/slime/pull/1781) [OPEN] · `verl` [#4349](https://github.com/verl-project/verl/pull/4349) [OPEN]

</details>

**证据边界。** 本篇源码摘录、行号、调用链与机制说明均依据本地固定提交 Slime `8ec3d9edd9d19ac08e989770dad502f9e3d4db89`（及历史回退提交 `d0712a50bb4fb32ad89f0e9271619dbf17ec5572`）、verl `4f35088dd0e9ff4b914a42db3f6b1ba05e07628e`、SkyRL `0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95` 与 AReaL `112f6643fcbcaabea0af3c28983488f277a758a8` 的静态源码核查；`miles`、`relax`、`nemo-rl` 等其余框架的引擎暂停参数传递以及处于 `[OPEN]` / `[CLOSED]` 状态的未合入 PR 仅保留分类索引，未在本篇展开静态源码深挖或启动多机训练实测。
