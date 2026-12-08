# 实验复现与全链路 Trace · 一道 0 分题怎样找回昨晚现场，又怎样切开是谁坏了？

[专题导航](README.md) · [切口一：跨边界 Trace](implementations/cross-boundary-trace-propagation.md) · [切口二：落盘与双阀门](implementations/tiered-rollout-dump-and-replay.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/repro_and_observability_trace.md) · [检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) · [阅读记录](flow.md) · [阅读清单 #13](../../current-reading-list.md#reading-13)

## 0. 机制简单介绍

紧接 `#14 自动化评估`：昨晚 `v10`（`rollout_id=10`）跑完一批修代码任务，其中第 `#12` 号题（`sample_index=12`）拿到了一笔**有效 `0.0` 分**（或触发了一次训练异常）。今天早上打开日志，昨晚并发跑题的几百个协程早已结束。先追着这道 `#12` 题看它昨晚散在各层的动作怎样串回同一条线；再看今早排障时，为什么不能直接把原题重跑一遍。

### 先看两件事：并发下怎么防串台，重演时为什么不能直接再跑一遍？

#### 图一 · 并发跑 `#12` 和 `#13` 两道题，为什么全局变量会串台？

```text
时间轴          t1 (#12 启动)        t2 (#12 await，#13 插队)       t3 (#12 醒来进评分)
               ─────────────────    ───────────────────────────    ──────────────────────────
协程 #12       跑题 #12 ──────────► await harness.run() 挂起 ────► 醒来记 evaluation 耗时
协程 #13                            跑题 #13 ─► sglang_generate

全局变量(错觉)  cur_id = 12          cur_id 被改成 13               读 cur_id == 13  ✘ 串进 #13
ContextVar     ctx[#12] = 12        ctx[#13] = 13 (各绑协程帧)     读 ctx[#12] == 12 ✔ 归回 #12
```

盯住中间 `t2`：协程 `#12` 一旦 `await` 让出事件循环，`#13` 就会插进来运行。把 `trace_id` 放在全局变量里，`#12` 醒来后的评分耗时就会错记到 `#13` 头上；用 Python **`ContextVar`** 把上下文绑在各自的 asyncio 任务（Task）上。任务被挂起、别的任务插进来时，各任务读到的仍是自己的值；任务跑完，这份上下文就随任务结束。

#### 图二 · 昨晚 `#12` 题得了 `0.0` 分，今早为什么不能直接重跑一遍？

```text
昨晚现场 (v10)   题 #12 ──► [在线采样] (当时 batch + 浮点归约) ─► 采出 O_bad ─► [训/评] ─► 0.0 分或炸

今早排障三条路：
  ✘ 裸重跑原题   题 #12 ──► [在线采样] (batch 差 1 条/ULP 微差) ► 采出 O_ok  ─► 故障消失，白跑一趟
  ① 离线短路回放  (跳过采样) ─────────► 直接读 [rollout_10.pt] ──────────────► [训/评] ─► 切开谁坏了
  ② 在线对账注入  题 #12 ──► [在线采样] 得 O_new ─► 与录盘核对吻合率 > 阈值 ──► 换回录盘进 [训/评]
```

即使固定了随机种子，在线推理引擎的动态批处理（Continuous Batching）只要拼进同批的并发请求差 1 条，CUDA 浮点归约的 1 ULP 微差就会让第几个 token 起整段分叉。**想查下游（训练/评分）代码有没有修好，必须走 ① 跳过采样直接喂昨晚录盘；想在 CI 里查上游推理权重有没有改飘，才走 ② 在线重采并与录盘对账。**

**什么叫“注入”？** 阀门 ② 里，今早重新采样的 `#12` 结果叫 `generated_data`，昨晚录盘叫 `injected`。先核对两者够不够像（prompt token 逐条全等，response 吻合率均值高于阈值）。通过后，把今早生成的数据扔掉，**把昨晚录盘替换进去**交给训练或评分，这个“替换”就是注入。这样做有两个用意：一是在线真跑一遍，确认推理没被改坏；二是后续训练步的输入与昨晚完全一致，微小浮点差异不会在多步训练里滚雪球。

#### 图三 · 四个框架各在哪一环？

把本篇涉及的四个固定版本放进同一张生命周期表，先分清**谁在做在线留证、谁在做分层落盘、谁在做回放阀门**。后文每一节只打开其中一列。

```text
              ① 在线留现场（防串台记过程）       ② 分层落盘（快看 vs 全存）     ③ 事后重演（阀门切责）
              ─────────────────────────         ─────────────────────────     ───────────────────────
Slime         bind_trace + trace_span           (.pt 录盘与 Miles 同源，       (离线回放与 Miles 同源，
              Span 写进 sample.trace 随样本走    本篇 §2 以 Miles 展开)         本篇 §3 以 Miles 展开)

AReaL         SessionTracer + ContextVar        满阈值批量刷本地 .jsonl        —
              记 generate/toolcall/reward 耗时

verl          rollout_trace_attr                按采样率发 Weave / MLflow      —
              + @rollout_trace_op 抓入参出参

Miles         — (重心放在落盘与回放闭环)         save_debug_rollout_data       _get_rollout_data 双阀门
                                                拆 .jsonl / .parquet / .pt    离线短路 + CI 对账注入
```

Slime、AReaL、verl 都在解第 `①` 列（只是把采集到的 Trace 存去了不同地方）；Miles 重点把第 `②` 列和第 `③` 列打通成闭环。

---

## 1. Slime · 跨协程与跨 HTTP 请求，怎样收进同一份 `sample.trace`？

打开图三第 `①` 列的 Slime 一行，直接复用 `#1 Agent Harness` 里你已经读过的修代码主线（`_generate` 启动沙箱内的 CLI，CLI 发 HTTP 请求给沙箱外的 `BaseAdapter`）。沿着第 `#12` 号题的 `base_sample`，看外层阶段和内层多轮模型请求怎样写进同一个字典。[Slime `18868a79` · generate.py](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L269-L332) · [common.py](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L410-L424)

首读图四只看三件事，其余先放过：

1. 左列 `open_session(... trace=...)`：这里把 trace 载体交给会话，是跨 HTTP 的唯一桥。
2. 右列 `trace_span("agent_model_turn")`：请求回到协程内部后，自动挂父子 Span。
3. 末行 `finish_session`：整条时间线跟着 `sample.trace` 返回。

**图四 · 在 `#1` 修代码泳道上追踪 `base_sample.trace`（正常路径）**

```text
_generate (generate.py)                BaseAdapter (common.py)                | 注释
───────────────────────                ───────────────────────                | ────────────────────────
① bind_trace(base_sample)                                                     | 建 sample.trace["events"]
  export_trace -> import_trace                                                |
  open_session(sid, trace=...) ──────► s.trace -> base_sample.trace           | 显式跨过 HTTP 循环边界
                                                                              |
② trace_span("workspace_prepare")                                             | 外层阶段直接写入 events
  trace_span("agent_run")                                                     |
    await harness.run()  --HTTP(sid)-► ③ trace_span(s.trace,                  | 按 sid 找回同一份载体
                                           "agent_model_turn")                |
                                           ├─ trace_span("agent_tokenize")    | 协程内靠 ContextVar 挂父子
                                           └─ trace_span("sglang_generate")   | 记排队/缓存/PD 子段耗时
  trace_span("patch_extract")                                                 |
                                                                              |
④ trace_span("evaluation")                                                    | 写入 reward=0.0 等属性
                                                                              |
⑤ finish_session(sid, base_sample) ──► sample.trace = base_sample.trace       | 完整时间线随 Sample 返回
```

按编号读图，重点分清两处边界：

- **看 ① 与 ③：`ContextVar` 管协程内，显式会话绑定管跨 HTTP。** 沙箱里的 CLI 通过 HTTP 调 `BaseAdapter` 时，HTTP handler 跑在 Adapter 自己的请求上下文里，`_generate` 的 `ContextVar` 跨不过去。因此 ① 在 `open_session` 时显式把 `base_sample.trace` 绑给会话 `s.trace`；等请求进了 ③ 的 `_run_turn` 协程内部，双 `ContextVar` 栈（`_TRACE_STACK`）再接手，自动把 `agent_tokenize` 和 `sglang_generate` 挂成 `agent_model_turn` 的子段。[trace_utils.py · L238–325](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L238-L325) · [common.py · L594–612](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L594-L612)
- **看 ②、④、⑤：所有事件落进同一个 `sample.trace`。** 无论外层起沙箱、评分，还是内层多轮调 SGLang，追加的都是同一份 `events` 列表；`TrajectoryManager` 导出训练样本时执行 `sample.trace = base_sample.trace`，就算样本被重试或切段，现场记录也跟着样本一起走。[trajectory.py · L342–344](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L342-L344)

```python
# sample.trace["events"] 中的一条 Span 记录（_append_event · trace_utils.py:587-613）
{
    "type": "span_start", "name": "sglang_generate", "ts": 17650...,
    "trace_id": "...", "sample_id": 12, "group_id": 3, "attempt": 1,
    "span_id": "...", "parent_span_id": "...",   # 由 ContextVar 栈自动串起父子层级
    "attrs": {"input_tokens": 1024, "queue_time": 0.04, "cached_tokens": 512},
}
```

**同样在图三第 `①` 列，另外两家把 Trace 存去了哪里？** 三家都用 `ContextVar` 防同进程协程串台，差别只在“采集完写去哪”：

| 路线对比 | **Slime `#2298`（`Sample` 内嵌载体）** | **AReaL `#539/#591`（`SessionTracer`）** | **verl `#2345`（`rollout_trace` 外部平台）** |
| :--- | :--- | :--- | :--- |
| **存去哪里** | 直接挂在 `sample.trace` 字典上随样本流转 | 进程内聚合后批量刷入本地 `.jsonl` 耗时账本 | 发往 Weave / MLflow / Trackio 远端看板 |
| **最擅长查什么** | 单条异常样本穿过重试、SGLang PD 与导出的完整经历 | 低开销统计整批 `generate` / `toolcall` / `reward` 阶段慢在哪 | 在网页端可视化检索单轮解码文本与工具入参出参 |
| **防反噬保护** | 内部异常全部吞掉只打 debug，绝不拖死训练主流程 | 攒满阈值才批量写盘 + `os.fsync`，写失败回滚内存队列 | `max_samples_per_step_per_worker` 按步采样短路，防全量解码打爆开销 |

> 想直接看 `_TRACE_STACK` 压栈/出栈、`open_session` 跨 HTTP 接力源码、完整 `#12` 事件 JSON 标本以及 verl `@rollout_trace_op` 抽样短路实现，见 [切口一：跨边界 Trace 接力](implementations/cross-boundary-trace-propagation.md)。

<details>
<summary>展开看 Slime / AReaL / verl 三家 Trace 核心实现细节</summary>

1. **Slime（`18868a79` · `slime/observability/trace_utils.py`）**：
   - 双 `ContextVar` 栈（`_TRACE_STACK`、`_TRACE_HANDLE_STACK`，L47–54）支撑同协程多级嵌套 `trace_span()`（L345–425）；若块内抛异常且 `record_error=True`，自动在 `end_attrs` 补写 `error_type` 与 `error_message` 后在 `finally` 重置 token。
   - `build_sglang_meta_trace_attrs()` 与 `_build_sglang_pd_trace_children()`（L140–210）从 SGLang 返回元数据中自动拆出 `queue_time`、`cached_tokens`、`e2e_latency` 以及 PD 分离下的 Prefill / Decode 子段。
   - `trace_next_attempt()`（L428–448）递增 `attempt` 并记下 `attempt_start`，把“第 1 次失败、第 2 次重试成功”留在同一份 `sample.trace` 里。
2. **AReaL（`ba237a1b` · `areal/utils/perf_tracer.py`）**：
   - `_current_task_id` / `_current_session_id`（L30–34）随协程传播；`atrace_session_phase()`（L871–920）按 `GENERATE` / `TOOLCALL` / `REWARD` 记录阶段起止。未绑定 `session_id` 时直接返回 `_NullContext()` 零开销。
   - `SessionTracer.flush()`（L1069–1118）达阈值后批量追加写 JSONL 并 `os.fsync()`；若抛 `OSError`，立即将未落盘的 `SessionRecord` 塞回 `_records` 与 `_ready` 防丢账。
3. **verl（`e5a627cf` · `verl/utils/rollout_trace.py`）**：
   - `RolloutTraceConfig`（L31–129）统一对接 `weave`、`mlflow`（支持 `enable_async_logging`）与 `trackio`。
   - `rollout_trace_attr(..., trace=False)`（L133–198）通过 `_trace_enabled.set(False)` 在采样窗口外直接短路；`@rollout_trace_op`（L364–471）用 `inspect.signature` 抓取入参，开启 `enable_token2text` 时异步解码 `response_ids` 后上报，异常时先记平台再原样 `raise`。

</details>

---

## 2. Miles · 同一条 `#12` `Sample` 落盘时，为什么要一拆三？

进到图三第 `②` 列。`rollout_id=10` 跑完后，为什么不能只调一次 `torch.save()` 把所有东西塞进单个 `.pt` 文件？因为整步 `.pt` 动辄几 GB——如果今早为了看一眼 `#12` 题聊了什么、或者在看板上查某几个 token 的 `loss_mask`，每次都要反序列化几 GB 的 PyTorch 快照，排障工具当场就会卡死。

Miles `cf91d625b3` 在 `save_debug_rollout_data()` 里按**事后谁来读**，一次把内存中的 `Sample` 拆成三份产物。[debug_data.py · L117–134](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L117-L134)

**图五 · 从内存 `Sample (#12)` 扇出三份各司其职的落盘文件**

```text
Sample (#12, reward=0.0)             save_debug_rollout_data(id=10)        今早排障谁来读？
────────────────────────             ──────────────────────────────        ──────────────────────────
┌─ metadata["messages"] ───────────► ① save_debug_trajectory_data()
│  (多轮原始对话文本)                   ├─ 写 rollout_10.jsonl ──────────► 人眼查 #12 对话与工具返回
│                                       └─ 立刻 pop("messages")            (从内存剥离，给 ③ .pt 瘦身)
│
├─ tokens / loss_mask ─────────────► ② save_dashboard_columns()
│  / rollout_log_probs                  └─ 写 rollout_10.parquet ────────► 看板按行点读 token 与 mask
│                                                                          (免加载整步数 GB 的 .pt)
│
└─ 瘦身后的 Sample.to_dict() ──────► ③ torch.save()
   (训练与回放所需全部张量)             └─ 写 rollout_10.pt ─────────────► §3 机器回放 / CI 注入加载
```

先别按“文本 / token / logprob”理解这三份，它们按**今早谁来读**划分：

| 文件 | 里面有 | 谁读 |
| :--- | :--- | :--- |
| `.jsonl` | 原始对话文本 `messages` | 人眼 |
| `.parquet` | `tokens`、`loss_mask`、`rollout_log_probs` 等 6 列 | 看板点读单条样本 |
| `.pt` | `Sample` 全量字段（已去掉 `messages`） | 回放阀门喂回管线 |

`tokens` 在 `.parquet` 和 `.pt` 里各有一份：前者是方便快速查看的列式副本，后者是回放时的完整数据。

按编号看三步配合：

- **看 ① 的 `pop("messages")`（一举两得）。** 多轮 Agent 的原始对话字符串体积大，且下游训练根本不用文本。写完轻量 `.jsonl` sidecar 后立刻从 `sample.metadata` 弹出 `messages`，人眼排障有了纯文本文件，后面第 ③ 份 `.pt` 也跟着瘦了身。[debug_data.py · L86–103](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L86-L103)
- **看 ② 的列式镜像。** `rollout_10.parquet` 只抽 6 列（`sample_index`、长度、`tokens`、`loss_mask`、`rollout_log_probs`），供内置 Dashboard 秒级点读单条样本的逐 token 着色视图，完全不碰 `.pt`。[debug_data.py · L47–84](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L47-L84)
- **看 ③ 的完整快照。** `rollout_10.pt` 保留 `Sample.to_dict()` 的全部训练字段，专门留给下一节的回放阀门喂回管线。

<details>
<summary>展开看 sample_occurrence 全量编号与 Parquet 原子落盘细节</summary>

- **为什么 `.jsonl` 要记 `sample_occurrence`？** `trajectory_rows()`（[debug_data.py · L14–41](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L14-L41)）只为带 `metadata["messages"]` 的样本写行，但 `sample_occurrence` 是在**全量 `samples` 列表**上计数的。这样即使同 `sample_index` 的前一条分叉叶子没记对话，看板仍能按统一序号对齐到同一条样本，不会串行。
- **为什么 `.parquet` 用小行组与 `.tmp` 替换？** `save_dashboard_columns()` 以 `row_group_size=8` 写入临时文件 `rollout_10.tmp`，写完再 `tmp.replace(path)` 原子改名——既让看板点读单行时只需解压 8 行所在的小块，又防止看板读到写了一半的残缺文件。

</details>

---

## 3. Miles · 两道复现阀门怎样切开“采坏了”与“训/评坏了”？

拿到 `§2` 落盘的 `rollout_10.pt` 后，进入图三第 `③` 列。Miles 在 `RolloutExecutor._get_rollout_data()` 入口处装了两道复现阀门，把图二里的两条重演路径直接嵌进了数据获取主干。[rollout_executor.py · L295–325](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/rollout_executor.py#L295-L325)

**图六 · `RolloutExecutor._get_rollout_data(rollout_id=10)` 的两道复现阀门**

```text
                   RolloutExecutor._get_rollout_data(rollout_id=10)
                 ┌────────────────────────────────────────────────────┐
  [昨晚录盘]     │ 阀门 ①：开了 --load-debug-rollout-data ？          │
  rollout_10.pt ─┼── 是 ─► load_debug_rollout_data() ─────────────────┼─┐
       │         │         (跳过在线采样，原样喂回昨晚的 #12 样本)    │ │
       │         │   否                                               │ │
       │         │   ▼                                                │ │
  [题目批次] ────┼─► generate_rollout() ─► postprocess_rollout_data() │ │
                 │   (跑在线采样，得今早的 generated_data)            │ ├──► data 进 [训练 / 评分]
                 │   │                                                │ │
                 │   ▼                                                │ │
                 │ 阀门 ②：开了 --ci-inject-rollout-data-path ？      │ │
                 │   ├─ 否 ─► 直接交出 generated_data ────────────────┼─┤
       └─────────┼──►└─ 是 ─► RolloutDataInjectionUtil                │ │
                 │              ├─ 验 _prompt_tokens 逐条全等         │ │
                 │              ├─ 验 _response_token_match_ratio     │ │
                 │              └─ 通过后换回录盘 injected 作 data ───┼─┘
                 └────────────────────────────────────────────────────┘
```

按阀门看两步怎么切开责任：

- **拧开阀门 ①（专查下游）。** 函数在第一行直接读取 `rollout_10.pt` 返回，`generate_rollout()` 根本不执行。昨晚的 `#12` 样本原封不动进下游：如果训练/评分照样报错或算歪，100% 是下游代码的 bug；如果一切正常，说明问题出在昨晚的在线采样现场。
- **拧开阀门 ②（CI 防推理权重飘移 + 稳住后续步）。** 在线采样照跑得到 `generated_data`，随后 `RolloutDataInjectionUtil.assert_matches_generated()` 与基线录盘 `injected` 对两笔账：① 每条样本的 `_prompt_tokens` 必须逐位严格相等（确保配对没乱）；② `_response_token_match_ratio` 整批均值必须大于 `min_match_ratio`（容忍 CUDA ULP 级微漂，但若引擎权重真改坏了就当场断言拦截）。**校验一过，立刻用录盘 `injected` 顶替 `generated_data` 交给下游**，防止本步微小的 ULP 差异在后续训练步里滚雪球放大。[debug_data.py · L152–211](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L152-L211)

**排障选路表：遇到具体症状时该走哪条路？**

| 你手头的排障目标 | 走哪条路径 | 能确认什么 / 边界在哪 |
| :--- | :--- | :--- |
| **改了 loss、`loss_mask` 或评分后处理，想验证修好没有** | **阀门 ①**（`--load-debug-rollout-data`） | 彻底排除推理引擎非确定性干扰，单测验证下游逻辑 |
| **夜间 CI 回归：既怕改坏推理采样，又要多步训练指标对齐** | **阀门 ②**（`--ci-inject-rollout-data-path`） | 在线采样真跑一遍做吻合率门禁，过关后换回录盘锁住后续步输入 |
| **已确认问题就在推理概率、MoE 路由翻转或训推 logprob 偏移** | **超出轨迹级录盘** → 转入算子与数值级重放 | 推理侧开 `sglang_enable_deterministic_inference` + 固定 `sampling_seed`；底层交接给 `#9`（训推对齐）、`#19`（MoE 路由重放）、`#20`（采样支持集重放） |

> 想直接看三份落盘文件的字段切片、阀门 ①/② 完整源码剖析，以及 **verl `#8026` 批不变（Batch-Invariant）前向** 对照，见 [切口二：分层落盘与复现路线](implementations/tiered-rollout-dump-and-replay.md)。

<details>
<summary>展开看 Miles 离线回放与 CI 注入校验核心源码裁剪</summary>

```python
# 1. miles/ray/rollout/rollout_executor.py:296-323（对应图六阀门 ① 与阀门 ②）
if self.args.load_debug_rollout_data is not None:
    data, metadata = load_debug_rollout_data(self.args, rollout_id=rollout_id)
else:
    data = ...  # generate_rollout() + postprocess_rollout_data()
    if RolloutDataInjectionUtil.should_inject(self.args, rollout_id):
        generated_data = data
        data, metadata = RolloutDataInjectionUtil.load(self.args, rollout_id=rollout_id)
        RolloutDataInjectionUtil.assert_matches_generated(
            self.args, generated=generated_data, injected=data, rollout_id=rollout_id
        )

# 2. miles/ray/rollout/debug_data.py:176-193（prompt 全等 + response 吻合率均值门禁）
for index, (generated_sample, injected_sample) in enumerate(zip(generated, injected, strict=True)):
    assert cls._prompt_tokens(generated_sample) == cls._prompt_tokens(injected_sample)
    ratios.append(cls._response_token_match_ratio(generated_sample, injected_sample))
mean_ratio = sum(ratios) / len(ratios)
assert mean_ratio > min_match_ratio
```

</details>

---

## 4. 代码核对清单（二次对照用）<a id="code-check"></a>

§0–§3 已经讲完机制主线。本节供以后拿真实日志、线上故障或新 PR 做代码级核对。固定版本：Slime `18868a79`、AReaL `ba237a1b`、verl `e5a627cf`、Miles `cf91d625b3`。

| 白板错觉 | 你需要记住的一句话 | 遇到时去哪查 |
| :--- | :--- | :--- |
| 加个全局 `trace_id` 就能串起全链路 | `asyncio` 并发下多道题交替 `await`，全局变量必串台，同协程栈内必须靠 `ContextVar` 绑定 | Slime `_TRACE_STACK`（[trace_utils.py · L47–54](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L47-L54)）<br>AReaL `_current_session_id`（[perf_tracer.py · L30–34](https://github.com/areal-project/AReaL/blob/ba237a1b21703417541c2f107adb923d8ca1f504/areal/utils/perf_tracer.py#L30-L34)）<br>verl `_trace_attributes`（[rollout_trace.py · L133–198](https://github.com/verl-project/verl/blob/e5a627cf55c94d85406556854c2c1a22db4ff5e7/verl/utils/rollout_trace.py#L133-L198)） |
| 用了 `ContextVar` 就能自动穿过沙箱 CLI 请求 | HTTP 请求进 Adapter 是新上下文，`ContextVar` 跨不过去，必须靠 `session_id` 显式传递载体 | Slime `open_session(..., trace=import_trace(export_trace(...)))`（[generate.py · L270–273](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L270-L273) · [common.py · L410–414](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L410-L414)） |
| 把对话、指标和张量全塞进一份 `.pt` 最省事 | 查单题对话或 `loss_mask` 会被迫反序列化数 GB `.pt` 卡死看板，必须按消费方一拆三并剥离长文本 | Miles `save_debug_rollout_data`（[debug_data.py · L117–134](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L117-L134)）、`pop("messages")`（[L102](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L102)） |
| 固定随机种子再跑一遍就能复现昨晚的错 | 并发 batch 拼法与浮点 ULP 差异仍会导致生成分叉；查下游靠跳过采样喂 `.pt`，查上游靠吻合率阈值对账 | Miles `_get_rollout_data`（[rollout_executor.py · L295–325](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/rollout_executor.py#L295-L325)）、`RolloutDataInjectionUtil`（[debug_data.py · L167–194](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L167-L194)） |

### 上下游衔接（接回 `#14`、`#5`、`#9/#19/#20`）

| 机制交接 | 交付给谁 / 从谁取数 | 下一步该去哪里查？ |
| :--- | :--- | :--- |
| **`#14 评估` → `#13 Trace/复现`** | 从有效异常低分或 `eval/skipped_*` 出发，沿 `sample_index`、`sample.trace` 与录盘三件套反查昨晚现场 | [自动化评估体系专题](../automated-eval-and-judge/README.md) |
| **`#13 Trace/复现` → `#5 沙箱排障`** | Trace 显示耗时或报错卡在 `sandbox_create` / 工具容器阶段时，转查沙箱限流、探活与基建故障剔除 | [阅读清单 #5（沙箱编排与排障）](../../current-reading-list.md#reading-5) |
| **`#13 轨迹级` → `#9/#19/#20 数值级`** | 阀门 ① 排除下游 bug、确认根因在推理前向概率或路由漂移时，下钻到算子与采样集合级重放 | [#9 训推对齐](../../current-reading-list.md#reading-9) · [#19 MoE 重放](../../current-reading-list.md#reading-19) · [#20 支持集重放](../../current-reading-list.md#reading-20) |

<details>
<summary>展开看核心源码文件行号速查表与跨仓 PR 线索</summary>

| 仓库（固定提交） | 关键入口函数 | 源码文件与行号 |
| :--- | :--- | :--- |
| **Slime** `18868a79` | `_generate`（`open_session` 传载体 + 外层 5 段 `trace_span`） | [examples/coding_agent_rl/generate.py:269-332](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L269-L332) |
| **Slime** `18868a79` | `BaseAdapter`（`agent_model_turn` / `sglang_generate`）与导出保留 `sample.trace` | [common.py:410-424](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L410-L424) · [common.py:594-612](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L594-L612) · [trajectory.py:342-344](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L342-L344) |
| **Slime** `18868a79` | `bind_trace` / `export_trace` / `import_trace` / `trace_span` / `trace_next_attempt` | [trace_utils.py:238-448](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L238-L448) |
| **AReaL** `ba237a1b` | `SessionTracer.register_session` / `atrace_session_phase` / `flush` | [perf_tracer.py:871-920](https://github.com/areal-project/AReaL/blob/ba237a1b21703417541c2f107adb923d8ca1f504/areal/utils/perf_tracer.py#L871-L920) · [perf_tracer.py:993-1118](https://github.com/areal-project/AReaL/blob/ba237a1b21703417541c2f107adb923d8ca1f504/areal/utils/perf_tracer.py#L993-L1118) |
| **verl** `e5a627cf` | `RolloutTraceConfig.init` / `rollout_trace_attr` / `@rollout_trace_op` | [rollout_trace.py:71-198](https://github.com/verl-project/verl/blob/e5a627cf55c94d85406556854c2c1a22db4ff5e7/verl/utils/rollout_trace.py#L71-L198) · [rollout_trace.py:364-471](https://github.com/verl-project/verl/blob/e5a627cf55c94d85406556854c2c1a22db4ff5e7/verl/utils/rollout_trace.py#L364-L471) |
| **Miles** `cf91d625b3` | `save_debug_rollout_data` / `save_debug_trajectory_data` / `save_dashboard_columns` | [debug_data.py:47-134](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L47-L134) |
| **Miles** `cf91d625b3` | `RolloutExecutor._get_rollout_data` / `load_debug_rollout_data` / `RolloutDataInjectionUtil` | [rollout_executor.py:295-325](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/rollout_executor.py#L295-L325) · [debug_data.py:105-115](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L105-L115) · [debug_data.py:152-211](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L152-L211) |

跨仓 PR 线索索引（全量聚类见维度一 [PR 锚点页](../../snapshots/2026-12-04/anchors/repro_and_observability_trace.md)，检索脉络见 [2026-12-04 检索主稿 §二](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md#L21-L36)）：
- **1. 确定性 Rollout、批不变性与轨迹重放（本篇展开轨迹级回放/注入，[切口二](implementations/tiered-rollout-dump-and-replay.md) 附 verl `#8026` 批不变前向对照；其余算子与采样支持集重放交接 `#9/#19/#20`）**：`miles` `debug_data.py` / [#3354](https://github.com/radixark/miles/pull/3354)（→ 归口 `#20`） / [#1405](https://github.com/radixark/miles/pull/1405)（核对源码实为 Megatron 权重 witness 容错校验） / [#1030](https://github.com/radixark/miles/pull/1030) [OPEN] · `verl` [#8026](https://github.com/verl-project/verl/pull/8026)（本机 commit `2b4ed682` 已核对） / [#7808](https://github.com/verl-project/verl/pull/7808) / [#8521](https://github.com/verl-project/verl/pull/8521) · `relax` [#279](https://github.com/redai-studio/Relax/pull/279) / [#761](https://github.com/redai-studio/Relax/pull/761) · `slime` [#361](https://github.com/THUDM/slime/pull/361) / [#2472](https://github.com/THUDM/slime/pull/2472) [OPEN] · `skyrl` [#2237](https://github.com/skyrl-project/SkyRL/pull/2237) · `prime-rl` [#4466](https://github.com/PrimeIntellect-ai/prime-rl/pull/4466)
- **2. `ContextVar` / Session-Centric Rollout Trace（核心主战场在线面）**：`slime` [#2298](https://github.com/THUDM/slime/pull/2298) / [#1776](https://github.com/THUDM/slime/pull/1776) · `areal` [#539](https://github.com/areal-project/AReaL/pull/539) / [#591](https://github.com/areal-project/AReaL/pull/591) / [#1360](https://github.com/areal-project/AReaL/pull/1360) [OPEN] · `verl` [#2345](https://github.com/verl-project/verl/pull/2345) / [#2440](https://github.com/verl-project/verl/pull/2440) / [#6048](https://github.com/verl-project/verl/pull/6048)
- **3. 分层录盘、Dashboard、OTel 遥测与精度调试器（本篇展开 Miles 分层录盘；集群级 OTel / Prometheus / Observer 插件作为外围观测层留白）**：`miles` [#1654](https://github.com/radixark/miles/pull/1654) / [#4550](https://github.com/radixark/miles/pull/4550) / [#4571](https://github.com/radixark/miles/pull/4571) · `relax` [#484](https://github.com/redai-studio/Relax/pull/484) / [#555](https://github.com/redai-studio/Relax/pull/555) · `nemo-rl` [#1534](https://github.com/NVIDIA-NeMo/RL/pull/1534) / [#5410](https://github.com/NVIDIA-NeMo/RL/pull/5410) · `skyrl` [#1636](https://github.com/skyrl-project/SkyRL/pull/1636) · `verl` [#5986](https://github.com/verl-project/verl/pull/5986)（`precision_debugger` → 归口 `#9`）

</details>

**证据边界。** 本篇源码调用关系、字段与行号均依据本地固定提交 Slime `18868a79b0b083a093798a94ed0f8cb4f71b9c14`、Miles `cf91d625b3074f480b31ddcfd6604298407899f3`、AReaL `ba237a1b21703417541c2f107adb923d8ca1f504` 及 verl `e5a627cf55c94d85406556854c2c1a22db4ff5e7`（切口二另核对 verl `#8026` commit `2b4ed6826a39205838d0ca004bdd942334dbe4b6`）的静态源码核查；本机未启动外部观测后端（Weave/MLflow）或 GPU 回放，其余框架与集群级 OTel 接入仅保留为线索索引。
