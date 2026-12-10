# 切口一 · 训练侧慢卡剖析与归因：怎样不拖死主循环、又把 5 类慢因拆干净？

[专题导航](../README.md) · [先看机制概览](../straggler-fault-tolerance-mechanism.md) · [下一刀：推理隔离自愈与换权栅栏](rollout-isolation-and-weight-barrier.md) · [PR 锚点](../../../snapshots/2026-12-04/anchors/straggler_fault_tolerance.md)

## 1. 一句话核心矛盾

千卡训练里只要开了数据并行（DP）或梯度重叠归约（`--overlap-grad-reduce`），所有卡都会在集合通信结束那一刻被拉平；而剖析器本身又需要汇总每张卡的耗时，**既不能把剖析汇总挂在默认长超时通信组上拖死主训练，也不能靠简单排序把无辜陪等的卡当成真凶**。

| 问题切面 | 最朴素做法为什么翻车 | 本篇核对的实现解法 |
| :--- | :--- | :--- |
| **怎么拿到每张卡的分段耗时** | 自己到处手写 `torch.cuda.synchronize()` 计时，严重破坏流水线重叠 | **Relax `135f5db249`**：直接接管 Megatron 既有计时点，挂轻量级 CUDA Event 秒表（`megatron_adapter.py`） |
| **怎么把全员指标汇总到主卡** | 共用默认 Gloo 组（超时常设几十分钟）；某卡报错就跳过 `all_gather` | **Relax `135f5db249`**：单建短超时 Gloo 组；本地构造失败也发全 `NaN` 走完集合通信，绝不死锁（`collectives.py`） |
| **怎么拆出 5 类慢因不冤枉好人** | 按单步总耗时从大到小排序，把最长的当坏卡 | **Relax `135f5db249`**：同 PP Stage 留一法中位数/MAD，先查 `fwd/self`、再靠更短的 `bwd+sync` 反推 `late_arrival`，并单列 `upstream_wait`（`detector.py`） |
| **突发 OOM 时怎么留显存现场** | 在 OOM 异常处理里调 `torch.cuda.synchronize()` 同步后再导出快照 | **verl `4f35088dd0`（`#7770`）**：显式传 `synchronize=False` 直接导出最近窗口的分配器历史快照，免碰已报错的 CUDA 流 |

---

## 2. Relax 源码拆解：从 Megatron 打点、短超时汇总到 5 类慢因剥离

固定提交：[Relax `135f5db249`](https://github.com/redai-studio/Relax/tree/135f5db249afd9a7a82cab864695c2ef0caabcac)。

### 2.1 第一段：怎么零侵入拿到每张卡的 `fwd` / `bwd` / `dp_grad_sync`？

Megatron 训练主循环本来就在各阶段埋好了 `forward-compute`、`backward-compute`、`all-grads-sync`、`optimizer-*` 等计时钩子。Relax 在 [megatron_adapter.py · L26–57](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/megatron_adapter.py#L26-L57) 直接把这些原生计时器名字映射到统一的分段桶里，再交给 `StragglerTimers` 在计算流上记录轻量级 CUDA Event：

```python
# relax/utils/straggler/megatron_adapter.py · L37–57（裁剪）
MEGATRON_TIMER_SEGMENTS: Mapping[str, str] = {
    "forward-compute": "fwd",
    "backward-compute": "bwd",
    "forward-recv": "pp_recv",
    "backward-recv": "pp_recv",
    "forward-send": "pp_send",
    "backward-send": "pp_send",
    **dict.fromkeys(GRAD_SYNC_TIMERS, "dp_grad_sync"),   # all-grads-sync 等梯度同步段
    "params-all-gather": "dp_param_gather",
    "optimizer-copy-to-main-grad": "optim",
    "optimizer-inner-step": "optim",
    ...
}
```

> 关键点：训练态（`train`）与只跑前向的 log-prob 态（`forward_only`）通过 `phase_timers()` 分桶隔离（`L104–113`），避免推理打分的前向耗时污染训练步统计。

### 2.2 第二段：为什么必须单建短超时 Gloo 组，且出错要发全 `NaN`？

默认 Gloo 组与权重同步共用 `--distributed-timeout-minutes`（常达数十分钟），而慢卡剖析窗口每次只传 `world × 312B` 的 CPU 浮点向量（毫秒级）。[collectives.py · L24–63](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/collectives.py#L24-L63) 守住两条硬约束：

```python
# relax/utils/straggler/collectives.py · L35–37 & L53–63
def init_straggler_gather_group(timeout_s: float) -> None:
    global _GATHER_GROUP
    if _GATHER_GROUP is None:
        _GATHER_GROUP = dist.new_group(backend="gloo", timeout=timedelta(seconds=timeout_s))

def gloo_all_gather(values: list[float]) -> list[list[float]]:
    group = get_straggler_gather_group()
    error = None
    try:
        local = torch.tensor(values, dtype=torch.float64)
    except Exception as exc:
        # 哪怕本地构造失败，也先发全 NaN 陪全员走完本次 all_gather，绝不让同组卡死在集合通信上
        error, local = exc, torch.full((len(values),), float("nan"), dtype=torch.float64)
    gathered = [torch.empty_like(local) for _ in range(dist.get_world_size(group))]
    dist.all_gather(gathered, local, group=group)
    if error is not None:
        raise error
    return [row.tolist() for row in gathered]
```

看两处防反噬设计：
1. **独立短超时组**：哪怕某个 rank 异常失联，剖析汇总也会在秒级超时退出，不会把整场训练拖进几十分钟的默认分布式超时。
2. **先发 `NaN` 走完集合再在本地报错**：所有 rank 必须在同一逻辑步一起进 `all_gather`；若某一卡跳过，其他卡会当场死等。发全 `NaN` 占位后，收表的主卡发现含 `NaN` 就把该窗口标为 `uncertain` 跳过；当任意一张卡触发保险丝阈值（默认 `HealthConfig`：近 `error_windows=10` 窗内异常达 `max_errors=3` 次，或连续 `max_degraded_windows=3` 窗降级，见 [health.py · L6–10 & L36–48](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/core/health.py#L6-L48)），该卡会把 `HEALTH_DISABLE` 写进自己那行窗口小账的 `health` 字段随常规 `all_gather` 传出，全员看到同一张汇总表后在**同一个窗口齐步关闭剖析器**（[collector.py · L225–260](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/core/collector.py#L225-L260)），**绝不向训练主循环抛异常**。

### 2.3 第三段：怎样用“两步排除法 + 留一法中位数”拆出 5 类慢因？

分析只在**同计算等价组（相同 PP Stage / 同 DP 同步组）**内做留一法（leave-one-out：剔除自身后求其余伙伴的中位数与 MAD），避免不同流水线阶段的天然计算量差异干扰判定。[detector.py · L390–417 & L600–651](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/analysis/detector.py#L390-L651)：

```python
# 1) 反推主机迟到：同 (pp, tp) 同步组内，用“伙伴中位数 - 自己”算出迟到时长（detector.py · L393–408）
sync_ms = w.col("dp_grad_sync")
bwd_sync_ms = w.col("bwd") + sync_ms
for idx in _sync_groups(meta):
    if idx.shape[0] < 2 or not np.all(sync_ms[idx] > _EPS):
        continue
    _, z, peer_bwd_sync = _relative_and_z(bwd_sync_ms[idx])
    late.ms[idx] = np.maximum(peer_bwd_sync - bwd_sync_ms[idx], 0.0)   # 自己越短，说明进场越晚
    late.peer_idle[idx] = late.ms[idx] + sync_ms[idx]
    late.rel[idx] = late.ms[idx] / np.maximum(late.peer_idle[idx], _EPS)
    late.z[idx] = np.maximum(-z, 0.0)

# 2) 两步排除法定罪：先判断自身 GPU 计算是否偏慢，排除后再落到 late_arrival（detector.py · L618–651 裁剪）
if self_candidate:
    # 自身 fwd 或 self_ms 明显高于同 Stage 伙伴
    if peers.rel_tok[i] >= config.rel_threshold and rel_ktok < config.rel_threshold:
        reason = "data_imbalance"     # token 明显多，但每千 token 耗时正常
    elif w.self_ms[i] > _EPS and gc_ms / w.self_ms[i] >= config.gc_ratio_threshold:
        reason = "cpu_bound"          # Python GC 占比 >= 5%
    else:
        reason = "slow_device"        # 同等 token 下单卡真慢（硬件降频/故障）
else:
    # 自身 GPU fwd 正常，但 bwd+sync 比伙伴短了一大截 -> 锁死主机侧迟到
    reason = "late_arrival"
```

此外，对于仅 `pp_recv` 等待偏高、自身计算正常的卡，分析器会单列为 **`upstream_wait`** 并记入独立计数器 `state.waiting`，明确提示顺着上游 PP 邻居找真凶，不记作本卡前科。窗口闭合后，`report_straggler_window` 将分段均值写入 `Timer().records`，随 `TimelineTraceAdapter.dump()` 落盘为 `timeline_step_10.json` 供 Perfetto 直接查看（[relax_integration.py · L150–159](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/relax_integration.py#L150-L159) · [timeline_trace.py · L65–95](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/metrics/timeline_trace.py#L65-L95)）。

---

## 3. verl 辅助对照：训练侧 OOM 时为什么必须 `synchronize=False`？

固定提交：[verl `4f35088dd0`](https://github.com/verl-project/verl/tree/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e)（`#7770`）。

单卡因长序列峰值突发 OOM 时，CUDA 设备流往往已经处于错误态。若在异常处理里按常规习惯调 `torch.cuda.synchronize()`，不仅会二次报错丢掉现场，还可能引发跨卡死锁。`verl` 的 [torch_memory_profile.py · L136–142](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/utils/profiler/torch_memory_profile.py#L136-L142) 显式关闭设备同步，直接把滑动窗口里的分配器历史快照倒出来：

```python
# verl/utils/profiler/torch_memory_profile.py · L136–142
try:
    # Do not synchronize here: an OOM may have left the device stream in an error state.
    self.sampler.dump_memory_snapshot(
        out_dir=out_dir, tag="torch_memory_oom", sub_dir=sub_dir, synchronize=False
    )
except Exception as exc:
    logger.warning("[torch_memory] failed to dump %s OOM snapshot: %s", self._device_name.upper(), exc)
```

这与 Relax 的“观测绝不反噬主干”守的是同一条工程底线：**诊断工具的唯一职责是低开销留证与归因，任何时候都不能把原本还能优雅退出或恢复的训练现场拖进死锁**。
