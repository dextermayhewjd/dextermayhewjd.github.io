# Straggler 诊断与弹性容错 · 一批实验突然变慢或卡死，怎样揪出真凶而不拖垮全局？

[专题导航](README.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/straggler_fault_tolerance.md) · [检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [阅读记录](flow.md) · [阅读清单 #12](../../current-reading-list.md#reading-12)

## 0. 机制简单介绍

作为阶段 2 批量异步主干的收束篇，继续跟住包含多轮代码任务 `task-42` 的 `v10`（`rollout_id=10`）批次：平时 40 秒跑完的一步突然拖到 300 秒，紧接着推理池里的 `cell-2` 彻底失联。动手限流或杀节点前，先看清两件事：**凭时间线把“慢”分流到哪四条处置路径**，以及**为什么集合通信里耗时最短的区间反而可能是真凶、新拉起的推理实例绝不能立刻挂回 Router**。

### 先看两件事：慢点怎样四路分流，揪凶与换血各守哪道栅栏？

#### 图一 · 含 `task-42` 的 `v10` 批次突然变慢，先沿时间线拆成四路去向

```text
v10 批次（含 task-42）整体耗时飙升
  │
  ├─ 1. 慢在排队积压：引擎单 token 解码正常，请求堵在准入信号量或 Router 队列
  │     ──► 不杀节点：交异步队列反压（#8）与自适应并发 / 亲和路由调优（#15 / #2）
  │
  ├─ 2. 慢在单题长尾或沙箱：同实例别的题秒回，唯独 task-42 生成超长或卡在容器测试
  │     ──► 不摘引擎：长生成交主动中断续跑（#7），容器卡死/OOM 交沙箱超时回收（#5）
  │
  ├─ 3. 慢在推理实例失联：落到 cell-2 的请求成批超时，/health_generate 连续失败
  │     ──► 本篇下半场（§2–§3 Miles）：Router 摘除 cell-2 → 按池重建 → 卡住权重栅栏（在途单题交 #17）
  │
  └─ 4. 慢在训练侧某张卡：样本已齐，训练步耗时暴涨且同通信组 rank 看起来一起变慢
        ──► 本篇上半场（§1 Relax）：按同 PP Stage 留一法拆出 5 类慢因，区分调数据、查主机还是隔离坏卡
```

图一先把职责切干净：只有当慢因落到第 `3`、`4` 分支（实例/rank 级退化或失联）时，才轮到 `#12` 的慢卡剖析与节点容错出手；前两路若误当坏节点杀掉，只会白丢在途算力并加剧积压。

#### 图二 · 集合通信的“快慢倒挂”假象，与替换实例的 `PendingWeights` 准入栅栏

```text
【上半场 · DP 梯度同步的陪等假象】
  正常 rank 0/1： [── bwd 正常跑完 ──][──── 等在 dp_grad_sync ────]│◄─ 集合通信同一时刻结束
  主机卡顿 rank 2：[主机 GIL/GC 迟到 ]        [── bwd ──][sync 极短]│   rank 2 的 bwd+sync 反而更短！

【下半场 · cell-2 失联替换与 Router 准入栅栏】
  v10 采样期：cell-2 探活连续失败 ─► 从 Router 摘除并按池重建 cell-2'
                                        │
                                        ▼ 启动探针通过，但手握初始旧权重
                                  停在 StatePendingWeights（挡在 Router 外，严禁接单）
                                        │
  v11 换权期：start_update_weights ─────┴─► 收齐 v11 权重 ─► mark_weights_ready ─► 挂回 Router 进 StateServing
```

盯住图二两处反直觉边界：
1. **看上半场的结束竖线。** 同组所有 rank 的 `bwd + dp_grad_sync` 都在集合通信完成那一刻同时结束。谁在主机侧（数据加载、GC、阻塞 I/O）耽搁了进场，谁留给 `bwd + dp_grad_sync` 的时长就**更短**，而早到的同组伙伴全被拖在通信里空等。
2. **看下半场的 `StatePendingWeights`。** 重启后的 `cell-2'` 虽然进程健康，但权重还是启动时的底模；一旦提前注册进 Router，线上就会混出半批 `v0`、半批 `v10/v11` 的脏轨迹。

#### 图三 · 各框架分别守哪一环？

```text
               ① 信号采集与防干扰                 ② 根因剥离 / 防误杀判定              ③ 局部隔离、自愈与换权栅栏
               ──────────────────────────        ────────────────────────────        ──────────────────────────────────
Relax          计算流 Event 分段打点              同 PP Stage 留一法中位数/MAD         输出告警 + timeline_step_10.json
（训练侧慢卡    独立短超时 Gloo 组汇总窗口         拆 slow_device / data_imbalance     丢事件标 uncertain，连错自动关剖析器
 诊断主锚点）   坏 rank 发 NaN 占位防集合失步      cpu_bound / late_arrival / 陪等      绝不向训练主循环抛异常

Slime→Miles    Slime 并发 ray.wait 探引擎；       Slime pause() 持 _check_lock 互斥；  Slime 外存 engine_urls 摘路由置空槽；
（推理侧隔离    Miles SimpleHealthChecker 调      Miles ActivenessTracker 跨 Offload/  Miles 按推理池自愈、新 cell 卡
 自愈主锚点）   /health_generate + 换权哈希快照   换权代次直接 probe_discarded          StatePendingWeights + 跨 rank 共识摘除

verl           Router 统计 _inflight_requests     OOM 时 synchronize=False 免死锁     新会话选最少在途副本避让慢实例；已移除
（路由避让与    + torch_memory 滑窗记录分配历史    不触碰已报错的 CUDA 设备流           副本自动清粘性缓存，_rejecting 拒单重路由
 OOM 辅助对照）                                                                       （完整实例级在线 FT #8856 仍在 OPEN）
```

后文 `§1` 展开 `Relax`（9 仓唯一合入的训练侧集合通信慢卡归因器，步骤 `①–②`），`§2–§3` 沿着 `Slime → Miles` 展开推理实例隔离自愈闭环（步骤 `③–⑥`）并对照 `verl` 的已合入诊断与避让边界。

---

## 1. Relax · 集合通信里“全员陪等”，怎样从时间线揪出慢卡真凶？

打开图三第一行。`v10` 的样本已经送进 Megatron 训练侧，整步耗时却翻了几倍。如果开启 `--overlap-grad-reduce`，反向传播与梯度归约重叠，同 DP 组每张卡的 `bwd` 都会陪慢卡等在一起，连 `self_ms`（`fwd + bwd + optim`）都会被拉平。`Relax` 在 `actor` 角色上安装低开销常驻剖析器，用两步把“真凶”和“陪等受害者”拆开。[Relax 135f5db249](https://github.com/redai-studio/Relax/tree/135f5db249afd9a7a82cab864695c2ef0caabcac)

**图四 · 从计算流分段打点到 5 类慢因判定与时间线落盘（步骤 ①–②）**

```text
所有训练 Rank（Megatron Actor）                            Primary Rank 后台分析线程（WindowAnalyzer）
──────────────────────────────────                        ──────────────────────────────────────────
① 每步记录计算流 Event 与主机指标                           ② analyze_window(table, meta, config, state)
   fwd / bwd / optim / dp_grad_sync / pp_recv / gc / tokens    ├─ 先查 dropped / unread / 缺 token ──► 标 uncertain（打断连续计数）
   每满 report_interval 步调 rollout_end(10)：                  ├─ 按相同 PP Stage 分组算留一法（leave-one-out）中位数与 MAD
   └─ 走专用短超时 Gloo 组 gloo_all_gather(world × 312B) ────►  ├─ 剥离两类信号 + 排除 PP/EP 陪等受害者（单列 upstream_wait）
      （本地构造失败先填全 NaN 走完集合通信，防死锁）             ├─ 连续命中 persist_windows=3 窗 ──► 定罪 4 类真凶并打告警日志
                                                               └─ report_straggler_window ──► 注入 timeline_bars 落 timeline_step_10.json
```

顺着图四盯住两处决定归因准确性的核心代码：

1. **为什么专用 Gloo 组不能省（步骤 ①）？** 默认 Gloo 组与权重同步共用长超时（`--distributed-timeout-minutes`，常达数十分钟）。慢卡窗口每次只汇总几百字节 CPU 向量，`init_straggler_gather_group` 单独建短超时 Gloo 组；若某 rank 本地构造张量出错，先发全 `NaN` 陪大家走完本次 `all_gather` 再在本地记错，绝不让各 rank 卡在不同集合通信上。[collectives.py · L24–63](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/collectives.py#L24-L63)

```python
# relax/utils/straggler/collectives.py · L36–37 & L55–60
if _GATHER_GROUP is None:
    _GATHER_GROUP = dist.new_group(backend="gloo", timeout=timedelta(seconds=timeout_s))
...
try:
    local = torch.tensor(values, dtype=torch.float64)
except Exception as exc:
    error, local = exc, torch.full((len(values),), float("nan"), dtype=torch.float64)
gathered = [torch.empty_like(local) for _ in range(dist.get_world_size(group))]
dist.all_gather(gathered, local, group=group)
```

2. **怎样在“全员被拉平”时拆出 4 类真凶与 1 类陪等（步骤 ②）？** `analyze_window` 只在同一 PP Stage 内部做留一法（剔除自身后的同级中位数）对比：哪怕 `bwd` 因梯度重叠通信被拉平，`fwd` 没有 DP 集合通信，真慢卡仍会在 `fwd` 露头；而主机侧卡顿（`late_arrival`）则靠**比同组中位数显著更短的 `bwd + dp_grad_sync`**（或 EP 组内更短的 `fwd`）反推迟到时长；拿到计算慢候选后，再核对 token 数与每千 token 耗时（`ms/ktok`）、GC 占比，精确落到具体根因。[detector.py · L390–417 & L600–651](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/analysis/detector.py#L390-L651)

```python
# relax/utils/straggler/analysis/detector.py · L404–408 & L628–633
_, z, peer_bwd_sync = _relative_and_z(bwd_sync_ms[idx])
late.ms[idx] = np.maximum(peer_bwd_sync - bwd_sync_ms[idx], 0.0)
late.peer_idle[idx] = late.ms[idx] + sync_ms[idx]
late.rel[idx] = late.ms[idx] / np.maximum(late.peer_idle[idx], _EPS)
late.z[idx] = np.maximum(-z, 0.0)
...
if peers.rel_tok[i] >= config.rel_threshold and rel_ktok < config.rel_threshold:
    reason = "data_imbalance"
elif w.self_ms[i] > _EPS and gc_ms / w.self_ms[i] >= config.gc_ratio_threshold:
    reason = "cpu_bound"
else:
    reason = "slow_device"
```

| `detector.py` 判定结果 | 关键观测组合信号 | 该怎么处置？ |
| :--- | :--- | :--- |
| `data_imbalance` | `fwd/self` 耗时高，且分配 `tokens` 显著偏多，但 `ms/ktok` 正常 | 调动态批打包或变长负载均衡（交接 `#18`），机器没坏 |
| `cpu_bound` | 计算区间显著拉长，且 Python `gc_ms / self_ms >= 5%` | 排查主机侧 GC 抖动或对象堆积 |
| `late_arrival` | 自身 GPU `fwd` 正常，但 `bwd + dp_grad_sync` 显著**短于**同组（别人都在等它进场） | 排查主机侧数据拉取、GIL 锁争用或阻塞 I/O |
| `slow_device` | 同等 token 下 `ms/ktok` 持续 3 窗飙高，排除 GC 与迟到（TP 同组全亮时会显式提示整组连坐） | 硬件降频/故障，标记节点隔离并在必要时从保底 ckpt 重排 |
| `upstream_wait` | 自身计算正常，仅 `pp_recv` 等待显著高于同 Stage 健康卡（计数单独放 `state.waiting`） | 上游流水线气泡受害者，**顺着 PP 邻居找真凶，绝不记作本卡前科** |

窗口闭合后，`report_straggler_window` 把各 rank 的分段平均耗时拼成与墙钟对齐的 `TimelineEvent` 条写入 `Timer().records`，随 `TimelineTraceAdapter.dump()` 输出到 `timeline_step_10.json`，打开 Perfetto 就能直接看到全 rank 并排的慢段位置。[relax_integration.py · L150–159](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/relax_integration.py#L150-L159) · [timeline_trace.py · L65–95](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/metrics/timeline_trace.py#L65-L95)

---

## 2. Slime → Miles · 推理实例 `cell-2` 失联，控制面怎样防抖探活、摘除并按 Pool 重建？

切回图一第 `3` 路：这次训练卡没慢，而是 `v10` 采样中途推理实例 `cell-2` 卡死失联，落到它头上的请求（含 `task-42`）迟迟不回。

首发仓 **`Slime`（`8ec3d9edd9`）** 先立下了三条基础铁律：`RolloutHealthMonitor.pause()` 在卸载显存前必须拿 `self._check_lock` 等在途探针跑完（[health_monitor.py · L83–90](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/utils/health_monitor.py#L83-L90)），`ServerGroup.retire_engine` 从 Actor 外部预存的 `self.engine_urls` 拿地址先调 `unregister_worker` 摘除 `sgl-router` 路由再 `ray.kill` 置 `None` 空槽，且**不在采样中途裸拉空引擎接单**，而是等下次 `Actor.update_weights` 前统一重拉灌权（[engine_group.py · L106–137](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/backends/sglang_utils/engine_group.py#L106-L137)）。同源演进仓 **`Miles`（`c8ccfc541a`）** 则进一步把这套逻辑抽象成异步 `ServerCell` 六态机（`Uninitialized → Initializing → PendingWeights → Serving → Errored → Disposed`），允许后台立即重建实例但用 `StatePendingWeights` 栅栏挡在 Router 门外。[Miles c8ccfc541a](https://github.com/radixark/miles/tree/c8ccfc541a95695edd2c9863e051357763064baa)

**图五 · `cell-2` 探活失联、按 Pool 局部自愈与 `StatePendingWeights` 准入栅栏（步骤 ③–⑤）**

```text
ServerCell (cell-2) / SimpleHealthChecker            _MiniFTController (127.0.0.1 API)           InferenceController / SGLang Router
─────────────────────────────────────────            ─────────────────────────────────           ───────────────────────────────────
③ active 期间周期调 /health_generate                   │                                           │
   核对 ActiveAndEpoch 未跨代（否则 probe_discarded）  │                                           │
   连续失败 >= failure_threshold ──► Healthy=False ───►├── ④ GET /api/v1/cells 扫出 UNHEALTHY       │
                                                       │     （#3561 仅限 inference_engine 池类别）  │
                                                       │     PATCH suspend=True ─► sleep ─► False ─► _reconcile 发现 workers_hash 改变：
                                                       │                                             ├─ remove_cell(旧 cell-2)
                                                       │                                             │   └─ _unregister_from_router 摘除路由
                                                       │                                             └─ add_cell(新 cell-2') → Initializing
                                                       │                                                 └─ ⑤ _tick_when_initializing 探针通过
                                                       │                                                      update_weights=True ──► 停在
                                                       │                                                      StatePendingWeights（不注册 Router！）
```

读图五重点核对两道护栏：

1. **为什么探活必须绑定 `ActiveAndEpoch`（步骤 ③）？** 共卡部署在 `_offload` 卸载显存或 `start_update_weights` 准备换权时，都会调 `bump_active(False)` 递增代次（`epoch + 1`），等到 `prepare_rollout` 恢复时再 `bump_active(True)` 并重新武装 `first_wait` 宽限期。如果一发在途 `/health_generate` 探针刚撞上卸载显存而报错返回，只要比对发现 `epoch` 已变，就记为 `probe_discarded` 直接丢弃，绝不把正在卸载或换权的健康实例误判为死亡。[health_checker.py · L90–101 & L180–211](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/ft_utils/health_checker.py#L90-L211)

```python
# miles/utils/ft_utils/health_checker.py · L203–210
if active:
    success = await self._run_probe()
    active_and_epoch_now = self._get_activeness()
    if not active_and_epoch_now.active or active_and_epoch_now.epoch != active_and_epoch.epoch:
        log_structured(logger.info, tag="ft", op="health", phase="probe_discarded", name=self._name)
    else:
        self._publish_result(success=success)
```

2. **按 Pool 精确止损与 `StatePendingWeights` 准入栅栏（步骤 ④–⑤）。** API Server 注册 Rollout 容错处理器时显式限定 `category=POOL_CATEGORY_INFERENCE_ENGINE`（`#3561`，避免误挂起 Router、独立评测池或训练池）；`_MiniFTController` 对 `cell-2` 执行 `suspend → resume` 使底层分配出带新 `workers_hash` 的 `cell-2'`。`InferenceController._reconcile` 经 `apply_cell_observation` 先把旧 `cell-2` 从 Router 注销销毁，再初始化 `cell-2'`——而在 `_tick_when_initializing` 末尾，只要 `self.meta.update_weights` 为真（非冻结模型），**会跳过 `_register_with_router`，只把状态推进到 `StatePendingWeights`**，静候下一轮权重同步。[api_server/server.py · L71–85](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/ft_utils/api_server/server.py#L71-L85) · [server_cell.py · L232–248](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/server_cell.py#L232-L248)

```python
# miles/ray/rollout/server_cell.py · L241–247
if serve_without_weight_update:
    await self._register_with_router(addr_info=addr_info)

self._change_state("mark_pending_weights", StateInitializing, StatePendingWeights(addr_info=addr_info))

if serve_without_weight_update:
    self._mark_serving()
```

---

## 3. Miles · `v11` 权重同步撞上坏实例或新实例待命，栅栏怎样隔离与放行？

`v10` 存活实例跑完批次并完成梯度更新，系统进入 `v11` 权重同步（**步骤 ⑥**）。此时场上同时存在两种特殊角色：刚重建完等在 `StatePendingWeights` 的 `cell-2'`，以及可能在传权重半路突然卡死的另一台 `cell-3`。

1. **换权前拍快照、换权中跨全训练 Rank 对齐坏实例（`#3447`）。** `start_update_weights` 先暂停探活、等所有非错误 Cell 进入 `PendingWeights` 或 `Serving`（含 `cell-2'`），并拍下 `snapshot_cell_id_to_hashes` 代次快照。传输期间，每台 Cell 由 `_RolloutCellUpdater` 包裹超时守卫：一旦 `cell-3` 超时或报错，在启用 `"weight_update" in args.ft_components` 时将其本地标错并短路后续请求；紧接着所有训练 rank 调 `_mark_cells_errored_on_any_rank` 走 Gloo `all_gather_object` 取并集——**哪怕只有 1 个发送 rank 写 `cell-3` 失败，全体训练 rank 也会一致将其标为 `errored`**，保证多 rank 集合步调绝不死锁。[rollout_cell_updater.py · L25–50](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/backends/training_utils/weight_update/rollout_cell_updater.py#L25-L50) · [updater.py · L240–251](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/backends/training_utils/weight_update/updater.py#L240-L251)

```python
# miles/backends/training_utils/weight_update/updater.py · L240–250
def _mark_cells_errored_on_any_rank(cell_updaters: Sequence[_RolloutCellUpdater]) -> set[str]:
    group = get_gloo_group()
    errored_cell_ids_per_rank: list[list[str] | None] = [None] * dist.get_world_size(group=group)
    dist.all_gather_object(errored_cell_ids_per_rank, [u.cell_id for u in cell_updaters if u.is_errored], group=group)
    errored_cell_ids = {cell_id for cell_ids in errored_cell_ids_per_rank for cell_id in cell_ids}
    for cell_updater in cell_updaters:
        if cell_updater.cell_id in errored_cell_ids and not cell_updater.is_errored:
            cell_updater.mark_errored(RuntimeError(f"another trainer rank failed to update cell {cell_updater.cell_id}"))
```

2. **`end_update_weights` 代次栅栏结算：一边摘坏实例，一边放新实例进 Router。** 训练端交回 `WeightUpdateOutput(weight_version=11, failed_cell_ids=("cell-3",))`，控制面核对 `workers_hash` 与快照一致后同时完成两件事：对失败的 `cell-3` 调 `mark_errored()`（立刻 `_unregister_from_router()` 摘除路由并标 `Healthy=False`，交下一轮 `_MiniFTController` 自愈）；对成功收齐 `v11` 权重且处于 `StatePendingWeights` 的 `cell-2'` 调 `mark_weights_ready()`（执行 `_register_with_router` 正式挂回 Router 进入 `StateServing`）。[inference_controller.py · L256–286](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/inference_controller.py#L256-L286) · [server_cell.py · L268–293](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/server_cell.py#L268-L293)

```python
# miles/ray/rollout/inference_controller.py · L275–285
cells = [
    (cell_id, cell)
    for srv in self.servers.values()
    for cell_id, cell in srv.all_server_cells.items()
    if cell_id in snapshot_cell_id_to_hashes and snapshot_cell_id_to_hashes[cell_id] == cell.meta.workers_hash
]
failed_cells, updated_cells = partition(cells, lambda kv: kv[0] not in failed_cell_ids)
await asyncio.gather(*[cell.mark_errored() for _, cell in failed_cells])
await asyncio.gather(*[cell.mark_weights_ready() for _, cell in updated_cells if cell.is_pending_weights])
```

**失败与降级出口：按步骤 ①–⑥ 核对剖析器与集群行为**

| 步骤 | 触发场景 | 剖析器 / 控制面动作 | 对整场训练的影响 |
| :--- | :--- | :--- | :--- |
| ①–② | 队列满丢事件、无同 Stage 伙伴、缺 token 计数，或剖析器自身连续报错 | 单窗标 `uncertain`（如 `dropped_events` / `missing_tokens`）并清空连续计数；超阈值发 `HEALTH_DISABLE` 全员关剖析 | **零中断**：不伪造慢卡告警，`rollout_end` 永不向训练循环抛错 |
| ④–⑤ | `_MiniFTController._heal` 调 `suspend/resume` 失败，或新实例初始化超 `1800s` | `_heal` 进入指数退避 `min(5 * 2^n, 300)` 秒；超时标 `StartupDeadlineExceeded` 等待下轮重愈 | 其余健康推理 Cell 继续接单，不阻塞在途采样 |
| ⑥ 传输 | 未在 `--ft-components` 启用 `weight_update`；或 `failed_cell_ids` 覆盖了**全部**目标 Cell | 前者 `_RolloutCellUpdater.mark_errored` 原样上抛（`#3447`）；后者 `TrainGroup` 抛 `NonRetryableError` | 局部容错兜不住（无任何实例收齐新权重），终止本轮并回退保底 Checkpoint 全局重启 |
| ⑥ 结算 | 换权期间某 Cell 已被 `_reconcile` 并发重拉，`workers_hash` 与拍快照时不同 | `end_update_weights` 哈希过滤自动跳过该 Cell | 防误杀：不会把刚换上的新实例错标成上一轮的 `StateErrored` |

### `verl` 辅助对照：慢副本最少在途避让、无同步 OOM 显存快照与未合入边界

在 `verl`（`4f35088dd0`）中，完整的推理实例在线替换（`#8856`）与亚秒级动态 NCCL 重建（`#7910`）目前仍处于 `[OPEN]` 推进态，但主线已合入两处高频实用的减震与排障原语：
1. **推理侧最少在途（least-inflight）动态避让与下线重路由**：`GlobalRequestLoadBalancer.acquire_server` 对新会话默认挑选 `min(_inflight_requests.values())` 的最闲副本（某台实例变慢积压时新流量自动绕开）；若粘性绑定的旧 `server_id` 已被移出活跃池，当场清理陈旧映射重新选主（[router.py · L180–204](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/router.py#L180-L204)），配合下线副本 `_park_until_admitted` 在 `self._rejecting` 时直接返回 `stop_reason="aborted"` 通知客户端重路由（[vllm_async_server.py · L1381–1390](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/vllm/vllm_async_server.py#L1381-L1390)）。
2. **训练侧 OOM 无同步显存历史快照（`#7770`）**：单卡因长序列峰值突发 OOM 时，CUDA 设备流往往已处于错误态，此时若在异常处理里调 `torch.cuda.synchronize()` 会二次报错甚至触发跨卡死锁；`verl` 的 `torch_memory_profile.py` 显式传入 `synchronize=False` 直接导出最近窗口的分配器历史快照（[torch_memory_profile.py · L137–141](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/utils/profiler/torch_memory_profile.py#L137-L141)）。

<details>
<summary>展开看 Miles #2497 EvalFleet 撤除原生 FT 的边界反证</summary>

**不是所有池都该套在线自愈**：`miles` 早期曾给独立评测池 `EvalFleet` 也挂上同一套容错，后在 [#2497](https://github.com/radixark/miles/pull/2497) 主动移除——旁路评测不阻塞训练主循环，引擎失活时直接按 `#14` 的 `_pin_fleet` 探针失败记一笔 `eval/skipped_unhealthy` 即可，强套在线自愈状态机反而引入跨版本 pin 竞态。

</details>

---

## 4. 代码核对清单（二次对照用）<a id="code-check"></a>

`§0–§3` 已经讲完机制。本节用来在拿到真实日志或 PR 时做代码级对照。固定版本：Relax `135f5db249`、Slime `8ec3d9edd9`、Miles `c8ccfc541a`、verl `4f35088dd0`。

| 白板错觉 | 你需要记住的一句话 | 遇到时去哪查 |
| :--- | :--- | :--- |
| 把各 rank 单步耗时排个序，耗时最长的就是慢卡 | 梯度重叠归约会把同组陪等卡一起拉平；主机侧卡顿（`late_arrival`）因进场晚、集合通信结束齐，其 `bwd + dp_grad_sync` 反而显著更短 | Relax `_stage_peers`、`_late_arrival` 与 `_culprit`（[detector.py · L345–417, L600–651](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/analysis/detector.py#L345-L651)） |
| 后台起个定时线程轮询 `/health`，不通就杀掉推理引擎重启 | 共卡 Offload 与换权窗口引擎本就不响应生成探针；不加 `ActiveAndEpoch` 跨代丢弃（`probe_discarded`）与连续阈值防抖，每次换权都会集体误杀健康引擎 | Miles `ActivenessTracker` 与 `SimpleHealthChecker._loop`（[health_checker.py · L90–101, L179–245](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/ft_utils/health_checker.py#L90-L245)） |
| 故障推理引擎重启跑通健康检查后，立刻挂回 Router 就能恢复吞吐 | 刚重启的实例手握初始底模权重，直接进 Router 会混出跨版本脏样本；必须挡在 `StatePendingWeights` 等下一次换权成功才 `mark_weights_ready` 注册接单 | Miles `ServerCell._tick_when_initializing` 与 `mark_weights_ready`（[server_cell.py · L232–248, L268–272](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/server_cell.py#L232-L272)） |
| 换权时某台推理实例超时，负责发它的那个训练 rank 自己 catch 跳过即可 | 多 rank 换权含集合栅栏与会话收尾，单 rank 私自跳过会让其余 rank 死等；必须 Gloo `all_gather_object` 全员对齐 `failed_cell_ids`，再按 `workers_hash` 代次锁统一摘除 | Miles `_mark_cells_errored_on_any_rank`（[updater.py · L240–251](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/backends/training_utils/weight_update/updater.py#L240-L251)）· `end_update_weights`（[inference_controller.py · L256–286](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/inference_controller.py#L256-L286)） |

### 上下游衔接（收束阶段 2：切清 `#4`、`#5`、`#7/#17`、`#13`、`#14` 与 `#2/#15`）

| 机制交接 | 交付给谁 / 从谁取数 | 下一步该去哪里查？ |
| :--- | :--- | :--- |
| **`#13 Trace` / `#4 Server Mode` → `#12 诊断分流`** | 单请求双层 ID 超时取消与 `sample.trace` 阶段耗时帮本篇在图一先排除“单题调用慢”，定位到特定 `cell-2` 或训练窗口异常 | [Trace 与复现专题](../repro-and-observability-trace/README.md) · [Server Mode 专题](../server-mode-rollout/README.md) |
| **`#12` 图一分流 → `#5 沙箱排障` / `#14 自动化评估`** | 查出慢在容器创建/OOM 交 `#5` 超时回收与 `ErrorPolicy` 硬隔离；旁路 `EvalFleet` 引擎失活不走在线 FT，直接交 `#14` 记 `eval/skipped_unhealthy` | [沙箱编排与排障](../sandbox-orchestration-governance/README.md) · [自动化评估专题](../automated-eval-and-judge/README.md) |
| **`#12 cell-2 摘除` → `#7 主动中断` / `#17 前缀恢复`** | 本篇负责把坏 `cell-2` 摘出 Router 并重拉 `cell-2'`；原先跑在 `cell-2` 上的半截 `task-42` 轨迹与工具副作用恢复由 `#17`（对照 `#7` 主动暂停）接手 | [阅读清单 #7](../../current-reading-list.md#reading-7) · [阅读清单 #17（In-Flight 前缀恢复）](../../current-reading-list.md#reading-17) |
| **`#12` 图一排队分支 → `#8 缓冲反压` / `#2` / `#15`** | 查出引擎健康但慢在排队或重复 Prefill 时，按需回读缓冲队列反压、粘性路由缓存权衡与自适应并发限流 | [阅读清单 #8](../../current-reading-list.md#reading-8) · [阅读清单 #2](../../current-reading-list.md#reading-2) · [阅读清单 #15](../../current-reading-list.md#reading-15) |

<details>
<summary>展开看核心源码文件行号速查表与跨仓 PR 线索</summary>

| 仓库（固定提交） | 关键入口函数 | 源码文件与行号 |
| :--- | :--- | :--- |
| **Relax** `135f5db249` | `init_straggler_gather_group` / `gloo_all_gather` | [collectives.py:24-63](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/collectives.py#L24-L63) |
| **Relax** `135f5db249` | `install_straggler_profiler` / `StragglerProfiler.rollout_end` / `report_straggler_window` | [relax_integration.py:150-159](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/relax_integration.py#L150-L159) · [relax_integration.py:220-337](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/relax_integration.py#L220-L337) |
| **Relax** `135f5db249` | `StragglerCollector.end_step` / `WindowAnalyzer` / `timeline_bars` | [collector.py:203-260](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/core/collector.py#L203-L260) · [report.py:104-163](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/analysis/report.py#L104-L163) · [timeline_trace.py:65-95](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/metrics/timeline_trace.py#L65-L95) |
| **Relax** `135f5db249` | `_stage_peers` / `_late_arrival` / `_culprit` / `analyze_window` | [detector.py:345-417](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/analysis/detector.py#L345-L417) · [detector.py:600-651](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/analysis/detector.py#L600-L651) · [detector.py:796-949](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/analysis/detector.py#L796-L949) |
| **Miles** `c8ccfc541a` | `ActivenessTracker` / `SimpleHealthChecker._loop` / `_publish_result` | [health_checker.py:90-101](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/ft_utils/health_checker.py#L90-L101) · [health_checker.py:179-270](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/ft_utils/health_checker.py#L179-L270) |
| **Miles** `c8ccfc541a` | `start_api_server` / `_MiniFTController._poll_and_heal` / `apply_cell_observation` | [api_server/server.py:48-86](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/ft_utils/api_server/server.py#L48-L86) · [mini_ft_controller.py:169-237](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/ft_utils/mini_ft_controller.py#L169-L237) · [worker_provider/utils.py:16-31](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/workers/worker_provider/utils.py#L16-L31) |
| **Miles** `c8ccfc541a` | `ServerCell._tick_when_initializing` / `mark_weights_ready` / `mark_errored` | [cell_state.py:10-35](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/cell_state.py#L10-L35) · [server_cell.py:214-323](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/server_cell.py#L214-L323) |
| **Miles** `c8ccfc541a` | `InferenceController.start_update_weights` / `end_update_weights` / `_reconcile` | [inference_controller.py:214-286](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/inference_controller.py#L214-L286) · [inference_controller.py:432-455](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/inference_controller.py#L432-L455) |
| **Miles** `c8ccfc541a` | `_RolloutCellUpdater.mark_errored` / `_mark_cells_errored_on_any_rank` | [rollout_cell_updater.py:25-50](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/backends/training_utils/weight_update/rollout_cell_updater.py#L25-L50) · [updater.py:240-251](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/backends/training_utils/weight_update/updater.py#L240-L251) · [train/group.py:429-439](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/train/group.py#L429-L439) |
| **Slime** `8ec3d9edd9` | `RolloutHealthMonitor.pause` / `retire_engine` / `recover` | [health_monitor.py:83-90, 137-181](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/utils/health_monitor.py#L83-L181) · [engine_group.py:93-137, 362-404](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/backends/sglang_utils/engine_group.py#L93-L404) · [actor.py:633-675](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/backends/megatron_utils/actor.py#L633-L675) |
| **verl** `4f35088dd0` | `GlobalRequestLoadBalancer.acquire_server` / `dump_memory_snapshot`（`#7770`） | [router.py:180-204](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/router.py#L180-L204) · [vllm_async_server.py:1381-1390](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/vllm/vllm_async_server.py#L1381-L1390) · [torch_memory_profile.py:137-170](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/utils/profiler/torch_memory_profile.py#L137-L170) |

跨仓 PR 线索索引（严格对齐维度一 [PR 锚点页](../../snapshots/2026-12-04/anchors/straggler_fault_tolerance.md) 3 个工程子方向，扩散脉络见 [2026-12-04 跨仓盘点](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)）：
- **1. Rollout 推理引擎与 Router 故障隔离、在线替换（核心主战场 · 下半场主核）**：`miles` [#100](https://github.com/radixark/miles/pull/100) / [#485](https://github.com/radixark/miles/pull/485) / [#723](https://github.com/radixark/miles/pull/723) / [#1388](https://github.com/radixark/miles/pull/1388) / [#3447](https://github.com/radixark/miles/pull/3447) / [#3561](https://github.com/radixark/miles/pull/3561) · `slime` [#405](https://github.com/THUDM/slime/pull/405) / [#497](https://github.com/THUDM/slime/pull/497) / [#600](https://github.com/THUDM/slime/pull/600) / [#622](https://github.com/THUDM/slime/pull/622) / [#1215](https://github.com/THUDM/slime/pull/1215) / [#1222](https://github.com/THUDM/slime/pull/1222) · `nemo-rl` [#3613](https://github.com/NVIDIA-NeMo/RL/pull/3613)；待合入/试错留白：`verl` [#8856](https://github.com/verl-project/verl/pull/8856) [OPEN] · `skyrl` [#2835](https://github.com/skyrl-project/SkyRL/pull/2835) [OPEN] / [#127](https://github.com/skyrl-project/SkyRL/pull/127) [CLOSED] · `nemo-rl` [#3187](https://github.com/NVIDIA-NeMo/RL/pull/3187) [OPEN] / [#3944](https://github.com/NVIDIA-NeMo/RL/pull/3944) [OPEN] · `slime` [#1480](https://github.com/THUDM/slime/pull/1480) [OPEN]
- **2. Trainer 重启保留服务、动态 NCCL 重建与保底检查点（地基退路简写 + 外溢前沿显式留白）**：地基保底退路 `nemo-rl` [#3157](https://github.com/NVIDIA-NeMo/RL/pull/3157)（`ft_save_period`）· `verl` [#7770](https://github.com/verl-project/verl/pull/7770)（OOM 显存快照）；外溢留白 `slime` [#2444](https://github.com/THUDM/slime/pull/2444) · `miles` [#2647](https://github.com/radixark/miles/pull/2647) / [#2893](https://github.com/radixark/miles/pull/2893) · `verl` [#7910](https://github.com/verl-project/verl/pull/7910) [OPEN]（亚秒级动态 NCCL 重建）/ [#8492](https://github.com/verl-project/verl/pull/8492) [CLOSED]；架构反证 `miles` [#2497](https://github.com/radixark/miles/pull/2497)（EvalFleet 撤除原生 FT 改走 `EvalSkip`）
- **3. Per-Rank Straggler 低开销剖析与慢卡上报（核心主战场 · 上半场辅核）**：`relax` [#363](https://github.com/redai-studio/Relax/pull/363) / [#828](https://github.com/redai-studio/Relax/pull/828) / [#829](https://github.com/redai-studio/Relax/pull/829)；外部平台上报留白 `relax` [#378](https://github.com/redai-studio/Relax/pull/378) [OPEN] / [#423](https://github.com/redai-studio/Relax/pull/423) [OPEN]

</details>

**证据边界。** 本篇源码摘录、状态机、行号与机制说明均依据本地固定提交 Relax `135f5db249afd9a7a82cab864695c2ef0caabcac`、Slime `8ec3d9edd9d19ac08e989770dad502f9e3d4db89`、Miles `c8ccfc541a95695edd2c9863e051357763064baa` 与 verl `4f35088dd0e9ff4b914a42db3f6b1ba05e07628e` 的静态源码核查；`nemo-rl`、`skyrl` 等其余框架的同类容错 PR，以及本轮显式留白的 Trainer 重启保留推理服务、尚处 `[OPEN]` 的 `verl #8856 / #7910` 亚秒级动态 NCCL 重建与外部管控平台上报仅保留分类索引，未在本篇展开静态源码核查或启动多机故障注入实测。
