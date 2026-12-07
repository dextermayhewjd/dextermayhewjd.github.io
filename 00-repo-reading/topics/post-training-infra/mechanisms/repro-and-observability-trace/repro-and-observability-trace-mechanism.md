# 实验复现与全链路 Trace · 一条低分样本怎样查清现场，又怎样确定性重演？

[专题导航](README.md) · [检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) · [阅读记录](flow.md) · [阅读清单 #13](../../current-reading-list.md#reading-13)

## 0. 机制简单介绍

紧接 `#14 自动化评估`：昨天 `v10` 评测或训练跑出一条异常 `0` 分样本。今天一早打开日志，昨晚并发的几千个协程早已散场，必须连着答两件事：**先靠全链路 Trace 还原这条样本昨晚经历过什么，再在不看“重跑一次凑巧变好”的情况下，确定性重演当时的现场并定位责任归属。**

### 先看两件事：并发下怎么串出一条现场，重演时为什么不能直接再跑一遍？

#### 图一 · 几十条协程并发交错，怎样把同一道题的请求、工具与评分串成一条线？

```text
同一事件循环并发跑样本 A、B（各自交替发起推理 / 工具 / 评分）：

  协程 A ── ContextVar 绑定 A 的 trace_id / session_id
               └─ 推理(t1) ──► 工具(t2) ──► 推理(t3) ──► 评分(t4)  ─► 按 span_id/阶段 收进样本 A 的线

  协程 B ── ContextVar 绑定 B 的 trace_id / session_id
               └─ 推理(t1) ──────────► 工具(t2) ──► 评分(t3)       ─► 收进样本 B 的线（绝不串进 A）
```

如果把 `trace_id` 放进全局变量，并发协程一让出执行权（`await`），A 的工具调用就会错记到 B 的名下。Python 异步代码用 **`ContextVar`** 把上下文绑在当前协程栈上，才能在交错执行中精准拼回同一条时间线。

#### 图二 · 为什么“把昨天的题再跑一遍”往往复现不出昨天的错？

```text
昨晚现场：  提示 P ──► 推理(温度>0 / 批大小变化 / ULP浮点差异) ──► 采出异常轨迹 O_bad ──► 训/评炸了

今天排障常见三种做法：
  ├─ 裸重跑一遍题：  提示 P ──► 今天凑巧采出正常 O_ok  ──► 故障“消失”，白忙一场
  ├─ 离线回放录盘：  直接读取昨晚保存的 [.pt 快照] ──► 跳过推理采样，直接重跑训练/评分 ──► 拆清“采坏”还是“训坏”
  └─ 注入校验重放：  先重跑新采样 O_new，核对 prompt 完全一致且 response 吻合率 > 阈值 ─► 再换入昨晚录盘件继续训练
```

图二划出复现的第一道分水岭：**排查“训练/评分代码”是否出 bug，靠离线跳过采样直接回放录盘；排查“推理采样”是否飘了，必须用录盘对照甚至底层的确定性/支持集重放。**

---

## 1. 全链路 Trace 的三种落点：Slime vs AReaL vs verl

同样靠 `ContextVar` 防协程串台，三家来自漏斗检索的固定提交选了三种完全不同的“数据落点”：

```text
                统一入口：ContextVar 绑住当前异步协程身份
                                  │
       ┌──────────────────────────┼──────────────────────────┐
       ▼                          ▼                          ▼
Slime (#2298 · 内嵌载体)     AReaL (#539/#591 · 阶段账本)   verl (#2345 · 外部观测平台)
sample.trace 随样本走         SessionTracer 写本地 JSONL    @rollout_trace_op 装饰方法
  ├─ span_start / span_end     ├─ generate / toolcall        ├─ 抓函数入参 + 返回值
  ├─ 嵌 SGLang PD 细分耗时      │  / reward 三阶段计时       ├─ 可选 token2text 解码
  └─ 挂 attempt 重试编号        └─ 满阈值批量 fsync 落盘      └─ 发 Weave / MLflow / Trackio
```

在 **Slime**（`18868a79`）里，`bind_trace(sample)` 直接在 `Sample` 对象上挂了一张可随轨迹序列化传递的字典载体 `sample.trace`（[trace_utils.py · L238–254](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L238-L254) · [\_append\_event · L587–613](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/trace_utils.py#L587-L613)）：

```python
# sample.trace 内嵌事件结构（每个 Span 开始/结束都附带完整归属与层级指针）
{
    "type": "span_start", "name": "sglang_generate", "ts": 17650...,
    "trace_id": "...", "sample_id": 12, "group_id": 3, "attempt": 1,
    "span_id": "...", "parent_span_id": "...",
    "attrs": {"queue_time": 0.04, "cached_tokens": 512, ...},
}
```

| 路线对比 | **Slime `#2298`（`Sample` 内嵌 Span）** | **AReaL `#539/#591`（`SessionTracer`）** | **verl `#2345`（`rollout_trace` 外部平台）** |
| :--- | :--- | :--- | :--- |
| **核心目的** | 让 Trace 跟着 `Sample` 穿过推理/重试/导出不丢 | 快速按会话统计 `generate`/`toolcall`/`reward` 耗时瓶颈 | 在 Weave / MLflow / Trackio 可视化检索每轮文本与工具调用 |
| **过边界怎么传？** | `export_trace` / `import_trace` 透传 `trace_id` 与 `parent_span_id` | 仅记录当前进程生命周期，`SessionRecord` 刷盘后释放内存 | 靠外部平台 SDK 与 `_trace_attributes` 上下文标签关联 |
| **性能与故障代价** | 载体轻量，全程吞掉自身异常只打 debug，不拖死主流程 | 批量达阈值才写磁盘（带 `os.fsync` 和失败回滚），几乎不抖动 | 若全量开启 `token2text` 解码和远程上传开销大，需靠采样率限流 |

<details>
<summary>展开看 Slime / AReaL / verl 三家 Trace 核心实现细节</summary>

1. **Slime（`18868a79` · `slime/observability/trace_utils.py`）**：
   - 双 `ContextVar` 栈（`_TRACE_STACK`、`_TRACE_HANDLE_STACK`，L47–54）支撑同进程多级嵌套 `trace_span()`（L345–425）；若块内抛异常且 `record_error=True`，自动在 `end_attrs` 补写 `error_type` 与 `error_message` 再重置 token。
   - `build_sglang_meta_trace_attrs()` 与 `_build_sglang_pd_trace_children()`（L140–210）自动提取 `queue_time`、`cached_tokens`、`e2e_latency`、`decode_throughput` 以及 PD 分离下的 Prefill/Decode 子段树。
   - `trace_next_attempt()`（L428–448）专门递增 `attempt` 并记下 `attempt_start`，把“第 1 次失败、第 2 次重试成功”留在同一份 `sample.trace` 里。
2. **AReaL（`ba237a1b` · `areal/utils/perf_tracer.py`）**：
   - `_current_task_id` / `_current_session_id`（L30–34）随协程自动传播；`atrace_session_phase()`（L871–920）按 `SessionTraceEvent`（`GENERATE/REWARD/TOOLCALL` 的 `START`/`END` 与 `FINALIZED`，L247–296）记录 `PhaseSpan`。未绑定 `session_id` 时直接返回 `_NullContext()` 零开销。
   - `SessionTracer.flush()`（L1069–1118）达到 `_flush_threshold` 后批量追加写入 JSONL 并 `os.fsync()`；若写盘抛 `OSError`，立即把未落盘的 `SessionRecord` 塞回 `_records` 与 `_ready`，防止账本丢失。
3. **verl（`e5a627cf` · `verl/utils/rollout_trace.py`）**：
   - `RolloutTraceConfig`（L31–129）统一切换 `weave`、`mlflow`（启用 `enable_async_logging`）与 `trackio`，并用 `max_samples_per_step_per_worker` 限制每步采样条数。
   - `rollout_trace_attr(..., trace=False)`（L133–198）通过 `_trace_enabled.set(False)` 在采样窗口外直接短路；`@rollout_trace_op`（L364–471）用 `inspect.signature` 绑定入参，开启 `enable_token2text` 时异步解码 `response_ids` 后上报，异常时先记平台再原样 `raise`。

</details>

---

## 2. 现场录盘与分层消费（Miles `#1654` + `debug_data.py`）

光有内存 Span 不够——如果为了看一条样本的对话文字或 token `loss_mask`，看板每次都要反序列化几 GB 的 `torch.save` `.pt` 文件，事后排障就会慢到无法使用。[Miles `cf91d625b3`](https://github.com/radixark/miles/tree/cf91d625b3074f480b31ddcfd6604298407899f3) 的 `save_debug_rollout_data()` 一次把现场拆成三份各司其职的产物（[debug_data.py · L14–133](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L14-L133)）：

```text
save_debug_rollout_data(samples, rollout_id)
  ├─ 1. JSONL 对话 sidecar  ──► save_debug_trajectory_data() 写可见消息与 prompt
  │     └─ 写完立刻执行 sample.metadata.pop("messages", None)（给第 3 份 .pt 瘦身）
  │     └─ 用全量索引计数 sample_occurrence（防部分样本无对话时看板索引错位）
  │
  ├─ 2. Parquet 列式看板列  ──► save_dashboard_columns()（Polars，row_group_size=8，.tmp 原子替换）
  │     └─ 只存 sample_index / response_length / tokens / loss_mask / rollout_log_probs
  │     └─ 供 miles/dashboard/ 按行点读 token 与 mask，绝不全量加载 .pt
  │
  └─ 3. PyTorch .pt 快照    ──► torch.save() 保存完整 Sample 对象（用于离线确定性回放与 CI 注入）
```

---

## 3. 三层复现闭环与非确定性边界（Miles `rollout_executor.py` / `debug_data.py`）

拿到录盘后，Miles 在 `RolloutExecutor._get_rollout_data()`（[rollout_executor.py · L295–325](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/rollout_executor.py#L295-L325)）与 `RolloutDataInjectionUtil`（[debug_data.py · L152–211](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L152-L211)）提供了两级复现闸门，再配合推理侧的确定性边界：

```text
要复现什么？
  ├─ A. 只验证训练 / 评分下游（--load-debug-rollout-data）
  │      └─ 直接调 load_debug_rollout_data() 读取昨晚 .pt ──► 完全跳过推理引擎采样
  │         （一刀切开：同样数据重跑训练还炸 ＝ 训练/loss bug；没炸 ＝ 问题出在采样现场）
  │
  ├─ B. CI 回归：既要测当前推理权重没飘，又要后半程对齐（--ci-inject-rollout-data-path）
  │      └─ 先正常跑一遍在线采样 generated ──► 载入录盘 injected
  │         ├─ 逐条断言 prompt_tokens 严格相等
  │         ├─ 核算 response token 平均吻合率 > min_match_ratio（容忍 ULP 浮点微漂，拦住权重发散）
  │         └─ 校验通过后，把 injected 替换交给下游训练，确保从这一步起轨迹完全对齐
  │
  └─ C. 推理端自身想对齐（如 Eval 确定性开关 + 底层边界）
         ├─ 推理侧：sglang_enable_deterministic_inference 配固定 sampling_seed（rollout_seed + j）
         └─ 底层边界（不在本篇展开）：批不变性前向（verl #8026）、采样支持集重放（#20）、MoE 路由重放（#19）
```

<details>
<summary>展开看 Miles 离线回放与 CI 注入校验核心源码裁剪</summary>

```python
# 1. miles/ray/rollout/rollout_executor.py:296-323（两条复现分支）
if self.args.load_debug_rollout_data is not None:
    data, metadata = load_debug_rollout_data(self.args, rollout_id=rollout_id)
else:
    data = ...  # 正常在线 rollout + postprocess_rollout_data
    if RolloutDataInjectionUtil.should_inject(self.args, rollout_id):
        generated_data = data
        data, metadata = RolloutDataInjectionUtil.load(self.args, rollout_id=rollout_id)
        RolloutDataInjectionUtil.assert_matches_generated(
            self.args, generated=generated_data, injected=data, rollout_id=rollout_id
        )

# 2. miles/ray/rollout/debug_data.py:176-193（容忍 ULP 微漂、拦截权重真发散）
for index, (generated_sample, injected_sample) in enumerate(zip(generated, injected, strict=True)):
    assert cls._prompt_tokens(generated_sample) == cls._prompt_tokens(injected_sample)
    ratios.append(cls._response_token_match_ratio(generated_sample, injected_sample))
mean_ratio = sum(ratios) / len(ratios)
assert mean_ratio > min_match_ratio
```

</details>

---

## 4. 白板错觉 vs 生产现实 & 源码入口

| 白板错觉 | 生产现实（为什么会出事故） | 固定版本里的硬处理 |
| :--- | :--- | :--- |
| **加个全局 `trace_id` 就能串起全链路** | `asyncio` 并发下多道题交替 `await`，全局/线程变量必然把 A 样本的工具 Span 记到 B 头上 | 三家全用 `ContextVar`（Slime 双栈、AReaL `session_id`、verl `_trace_attributes`）隔离并发协程 |
| **把 Trace 和大轨迹全塞进一份 `.pt` 文件** | 看一眼单题对话和 `loss_mask` 要反序列化整步数 GB `.pt`，排障工具卡死 | Miles 拆出 JSONL 对话 sidecar（立刻从 `.pt` 弹出 `messages`）+ Polars 列式 `.parquet` 供看板点读 |
| **固定随机种子再跑一次就能 100% 复现** | 并发批大小变化、CUDA 融合算子 ULP 舍入会让第 10 个 token 起整段分叉 | Miles 用 `load_debug_rollout_data` 隔离下游、用 `RolloutDataInjectionUtil` 设阈值容忍 ULP；更底层依赖批不变性与路由/支持集重放 |

### 上下游衔接

| 机制交接 | 交付给谁 / 从谁取数 | 下一步该去哪里查？ |
| :--- | :--- | :--- |
| **`#14 评估` → `#13 Trace/复现`** | 从 `eval/skipped_*` 或异常 `0` 分沿 `sample_index`、`trace_id` 与录盘 `.pt` 反查昨晚现场 | [自动化评估体系专题](../automated-eval-and-judge/README.md) |
| **`#13 Trace/复现` → `#5 沙箱排障`** | Trace 标出耗时或异常卡在工具/沙箱阶段时，转查容器创建限流、健康检查与回收 | [阅读清单 #5（沙箱编排与排障）](../../current-reading-list.md#reading-5) |
| **`#13 轨迹级` → `#9/#19/#20 数值级`** | 录盘回放确认问题在模型概率/算子非确定性时，下钻到分布对齐、MoE 路由与采样支持集重放 | [#9 训推对齐](../../current-reading-list.md#reading-9) · [#19 MoE 重放](../../current-reading-list.md#reading-19) · [#20 支持集重放](../../current-reading-list.md#reading-20) |

<details>
<summary>展开看四仓固定版本函数调用树与漏斗 Section 二跨仓 PR 线索边界</summary>

```text
Slime (18868a79 · #2298) · Sample 内嵌 Span
bind_trace(sample)                                # slime/observability/trace_utils.py:238
  ├─ trace_span(target, name)                     # 维护双 ContextVar 栈，异常写 error_type/message (L345)
  ├─ build_sglang_meta_trace_attrs(meta)          # 展开 queue_time / cached_tokens / PD 子段 (L140)
  ├─ trace_next_attempt(target)                   # 递增 attempt 并记录 attempt_start (L428)
  └─ export_trace() / import_trace()              # 跨边界透传 trace_id 与 parent_span_id (L289, L311)

AReaL (ba237a1b · #539/#591) · 会话阶段时间线
SessionTracer.register_session(task_id)           # areal/utils/perf_tracer.py:993
  └─ atrace_session_phase("generate"|"toolcall"|"reward")  # ContextVar 绑定 session_id (L871)
       └─ record_event() -> flush()               # 满阈值 JSONL + fsync；写失败回滚 _records (L1050, L1069)

verl (e5a627cf · #2345) · 外部可观测平台
RolloutTraceConfig.init(backend=...)              # verl/utils/rollout_trace.py:71 (weave/mlflow/trackio)
  └─ with rollout_trace_attr(sample_index, step): # 绑定标签或按 trace=False 采样跳过 (L133)
       └─ @rollout_trace_op                       # 抓取入参出参、可选 token2text 解码上报 (L364)

Miles (cf91d625b3 · #1654 + debug_data.py) · 一式三份录盘与复现闸门
RolloutExecutor._get_rollout_data()               # miles/ray/rollout/rollout_executor.py:295
  ├─ load_debug_rollout_data()                    # debug_data.py:105（离线跳过采样直接回放）
  ├─ save_debug_rollout_data()                    # debug_data.py:117（写 JSONL sidecar + Parquet + .pt）
  └─ RolloutDataInjectionUtil.assert_matches_generated()  # debug_data.py:167（prompt 相等 + response 阈值注入）
```

**漏斗 Section 二 PR 核对边界说明**（来自 [2026-12-04 检索主稿](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md#L21-L36)）：
- **已归口其他清单项（本篇只划边界）**：`miles` [#3354](https://github.com/radixark/miles/pull/3354)（采样支持集重放 → 归属 `#20`）、`verl` [#5986](https://github.com/verl-project/verl/pull/5986)（`precision_debugger` 数值排查 → 归属 `#9`）、`miles` [#1405](https://github.com/radixark/miles/pull/1405)（核对源码实为 Megatron 权重 witness 容错校验，后迁入 FT 目录）。
- **本机未拉取或未 clone 的待查 PR 线索**：`verl` [#8026](https://github.com/verl-project/verl/pull/8026)（批不变性前向，晚于本机提交）、`miles` [#4550](https://github.com/radixark/miles/pull/4550) / [#4571](https://github.com/radixark/miles/pull/4571) / [#1030](https://github.com/radixark/miles/pull/1030)、`areal` [#1360](https://github.com/areal-project/AReaL/pull/1360)、`slime` [#2472](https://github.com/THUDM/slime/pull/2472)、`relax` [#279](https://github.com/redai-studio/Relax/pull/279) / [#761](https://github.com/redai-studio/Relax/pull/761) / [#555](https://github.com/redai-studio/Relax/pull/555) / [#484](https://github.com/redai-studio/Relax/pull/484)、`skyrl` [#2237](https://github.com/skyrl-project/SkyRL/pull/2237) / [#1636](https://github.com/skyrl-project/SkyRL/pull/1636)、`prime-rl` [#4466](https://github.com/PrimeIntellect-ai/prime-rl/pull/4466)、`nemo-rl` [#5410](https://github.com/NVIDIA-NeMo/RL/pull/5410) / [#1534](https://github.com/NVIDIA-NeMo/RL/pull/1534)。

</details>

**证据边界。** 本篇代码结构、字段与行号均依据本地固定提交 Slime `18868a79b0b083a093798a94ed0f8cb4f71b9c14`、AReaL `ba237a1b21703417541c2f107adb923d8ca1f504`、verl `e5a627cf55c94d85406556854c2c1a22db4ff5e7` 及 Miles `cf91d625b3074f480b31ddcfd6604298407899f3` 的静态源码核查；本机未启动外部观测后端或 GPU 回放，其余框架与晚于本地提交的 PR 仅保留为线索索引。
