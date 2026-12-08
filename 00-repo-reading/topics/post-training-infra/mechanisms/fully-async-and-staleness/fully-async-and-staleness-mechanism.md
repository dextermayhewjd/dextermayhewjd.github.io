# 全异步与 Staleness 控流 · v7 生成的样本到 v10 才领，凭什么判断还能不能训？

[专题导航](README.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/fully_async_and_staleness.md) · [检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [阅读记录](flow.md) · [阅读清单 #6](../../current-reading-list.md#reading-6)

## 0. 机制简单介绍

紧接上一篇 [Server Mode](../server-mode-rollout/README.md)，多轮修代码任务 `task-42`（及其所在的 prompt group）在策略 `v7` 下启动生成。全异步解耦后，训练主循环不再原地干等慢任务；等 `task-42` 跑完多轮工具测试进入完成缓冲区、轮到训练端来领取时，Trainer 已经连续更新到 `v10`（版本差 `lag = 10 - 7 = 3`，设容忍上限 `max_staleness = 2`）。先看清两件事：**系统在哪两道关卡拦住过旧样本**，以及**版本差是在哪两段攒出来的、换权重窗口为什么要推迟预取**。

### 先看两件事：两道版本关卡拦在哪，版本差从哪两段攒出来？

#### 图一 · `task-42` 从派单到入训的两道版本关卡（有界满队反压与物理搬运留给 `#8`）

```text
数据源待发任务（拟发 task-42）
  │
  ▼  关卡 A · 提交前预算门控（StalenessManager.get_capacity / DataBuffer.admits）
  ├─ 已接纳 + 在途 >= (max_staleness + current_version + 1) × batch_size ──► 暂缓派单（防白烧必废算力）
  └─ 预算有余量 ──► 放行生成，引擎为每段采样 token 盖上真实 weight_version（如 "7"）
                       │
                       ▼  进入异步完成缓冲区（物理队满谁挂起、谁唤醒归 #8 TransferQueue）
                       │
                       ▼  关卡 B · 消费前版本清扫（Trainer 已到 v10，允许窗口 [v8, v10]）
                       ├─ lag <= 2 ──► 过版本合法性断言（禁 "default" 占位符）──► 送入训练（分片归 #8）
                       └─ lag = 10 - 7 = 3 > 2（超限！）
                             ├─ drop / retry 路线（Miles / verl "drop"）：整组淘汰（或重置 prompt 回流用 v10 重生）
                             ├─ wait 路线（verl "wait"）：发现老步骤慢组将超阈值时，暂停本步组批等它跑完，不让它过期
                             └─ Token / KV 细分（Prime-RL 折叠注）：仅掩掉旧 token loss，或开 strict 按首发 KV 淘汰
```

只设关卡 B 不设关卡 A，推理集群会在训练变慢时疯狂超发 `v7` 任务，等到了 `v10` 全数作废；反过来只设关卡 A 不设关卡 B，个别在沙箱里卡了半小时的长尾慢任务被后续快任务超车后，仍会顶着 `v7` 混进 `v10` 的梯度。

#### 图二 · 训练从 `v7` 推进到 `v10`：`lag` 拆成哪两段，换权窗口为什么要推迟抽样？

```text
训练步与权重版本    v7（派发 task-42）     v8（热更新）          v9             v10（刷入新权重并抽样）
                    │                     │                    │               │
task-42 生命周期    ├── Turn 1 (v7) ──────┼── Turn 2 (v8?) ────┤ 完成入缓冲     ├─► 被 _drain 领取核验
                    └─────────── in_flight lag ────────────────┴─ in_queue lag ┘
                                                                               ▲
                                           换权窗口协调：即将升 v10 时必须 defer_next_drain，
                                           等 update_weights + set_weight_version(10) 完成后再抽样！
```

盯住图二里的两处时间边界：
1. **陈旧度按权重发布次数计，不按秒数计，且要分清 `in_flight` 与 `in_queue`。** 同样等 20 秒，训练没发新权重时 `lag = 0`，连发三次就是 `lag = 3`。若 `in_flight` 高说明单任务生成/工具太慢（该查 `#7/#12`），若 `in_queue` 高说明缓冲区积压过深（该收紧准入预算）。注意把这里的训练样本 `lag` 与 [#14 自动化评估](../automated-eval-and-judge/README.md) 的 `eval/lag_steps` 区分开：评测跑的是锁死在 `v10` 的快照，晚两步回来只是观测延迟；训练样本 `lag = 3` 则是拿 `v7` 的旧行为分布去更 `v10` 的梯度，超限会直接引发 Off-Policy 训崩。
2. **即将换权时不能提前用旧版本号预取下一批。** 如果训练在 `v9` 步末尾一边准备刷入 `v10` 权重、一边提前以 `current_version = 9` 把缓冲区里的 `v7` 样本抽出来（当时算 `9 - 7 = 2 <= 2` 放行），等真正喂给刚刚升到 `v10` 的 Actor 时，这批 `lag = 3` 的越界样本就绕过了关卡 B。

#### 图三 · 三条路线各在哪一层？

下面把本篇核对的框架放在同一张表里，对齐各自在**入口预算、换权窗口、出口核验策略**上的分工。后文 `§1–§3` 依次展开三行。

```text
              ① 提交前准入预算                   ② 权重切换窗口协调                ③ 消费前核验与处置策略
              ──────────────────────────        ─────────────────────────        ──────────────────────────────────
AReaL         StalenessManager.get_capacity     pause / pause_generation         预算在入口封顶总量；rejected 不占配额
（源头预算    min(并发余量, 版本预算余量)        update_weights → set_version     （AWEX 共卡换权时 abort_all_requests）
  首发主锚点）含 DP 整除缩放与恢复 accepted 校准

Slime→Miles   Slime 靠 prefetch 并发控流；       train_async 置 defer_next_drain   Slime 靠 pop_oldest 先消费老组 + 记指标；
（双端闭环    Miles 补齐 DefaultDataBuffer       update_weights 后显式发布         Miles 补齐 _drop_stale 按 oldest_lag 拦截
  主锚点）    .admits(buffer + in_flight)        set_weight_version(v10)          交 drop/retry，并加双断言拦 "default" 版本

verl          _refill_to_watermark 同时卡        异步协调环按当前 global_steps     max_off_policy_strategy 二选一：
（双策略辅助  watermark_sessions 与              统一推进轮询、淘汰与水位补货      "drop" 超阈值 kv_clear 淘汰；"wait" 等老慢组
  对照）      max_outstanding_groups                                              跑完；按 [min,max]_global_steps 记双界陈旧度
```

---

## 1. AReaL · 怎样在提交前算准预算，不超发注定过期的 `v7` 任务？

接着图三第一行。`AReaL` 把陈旧度预算从具体的工作流执行器（`WorkflowExecutor`）和异步协程池（`AsyncTaskRunner`）里彻底剥离出来，单独做成线程安全的 `StalenessManager`：前台 `submit()` 只管把任务放进 `_pending_inputs`（记 `enqueued += 1`），后台生产线程 `_commit_loop` 每次真正往引擎派单前，都必须先过 `staleness_manager.get_capacity() > 0` 这道闸门。[AReaL 112f6643fc](https://github.com/areal-project/AReaL/tree/112f6643fcbcaabea0af3c28983488f277a758a8)

**图四 · `BatchTaskDispatcher` 与 `StalenessManager` 的入口门控及两处容量校准**

```text
WorkflowExecutor.submit(task-42)
  └─ 压入 _pending_inputs ──► on_rollout_enqueued() [enqueued += 1]
        │
        ▼  后台 _commit_loop → _get_next_task_for_submission()
  检查：not runner.paused.is_set()  AND  staleness_manager.get_capacity() > 0 ？
        ├─ 否（预算已满或换权暂停）──► _input_cv.wait() 原地挂起，不向推理引擎发请求
        └─ 是 ──► runner.submit(task-42) ──► on_rollout_submitted() [enqueued -= 1, running += 1]
                    │
                    ├─ 生成通过过滤 ──► on_rollout_accepted() [running -= 1, accepted += 1]（占 1 个有效名额）
                    └─ 生成被拒/过滤 ─► on_rollout_rejected() [running -= 1, rejected += 1]（自动腾出预算槽位）
```

打开 `get_capacity()`，全部门控逻辑浓缩在 14 行算术里：[staleness_manager.py · L100–113](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/infra/staleness_manager.py#L100-L113)

```python
# areal/infra/staleness_manager.py · L100–113
current_version = self.version_provider.get_version()
max_concurrent_rollouts = max(1, self.max_concurrent_rollouts)
concurrency_capacity = max_concurrent_rollouts - self.rollout_stat.running

ofp = self.max_staleness
sample_cnt = self.rollout_stat.accepted + self.rollout_stat.running
consumer_bs = max(1, self.consumer_batch_size)
staleness_capacity = (ofp + current_version + 1) * consumer_bs - sample_cnt

capacity = min(concurrency_capacity, staleness_capacity)
return capacity
```

拿 `current_version = 7`、`ofp (max_staleness) = 2`、`consumer_bs = 32` 代入核对三件事：

1. **为什么累计上限是 `(2 + 7 + 1) × 32 = 320`？** 从 `v0` 训练到完成 `v7` 更新，Trainer 恰好已经消费了 `7 × 32 = 224` 条有效样本；此时除了本轮 `v7 → v8` 正在凑的 `1` 个 batch（32 条），最多只允许再超前储备 `ofp = 2` 个 batch（64 条），总计 `224 + 96 = 320` 条。注意 `sample_cnt` 只算 `accepted + running` 而不加 `rejected`——被动态过滤拒掉的样本不消耗训练步，腾出的名额会立即唤醒 `_commit_loop` 补发新任务。
2. **多 DP rank 扩容时必须整除 `dp_world_size`。** 在 SPMD 模式下，每个训练 DP rank 各自持有一个 `WorkflowExecutor` 实例。`WorkflowExecutor.initialize()` 初始化 `StalenessManager` 时，必须把全局配置的 `max_concurrent_rollouts` 和 `consumer_batch_size` 先除以 `dp_world_size`（[workflow_executor.py · L1246–1263](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/infra/workflow_executor.py#L1246-L1263)）；否则 8 个 DP rank 各自按全局 `consumer_bs` 放行，集群总在途预算会直接虚高 8 倍。
3. **断点恢复跳到 `v10` 时，必须先把 `accepted` 校准到 `10 × consumer_bs`。** 假设实验在 `v10` 重启恢复，`version_provider.get_version()` 直接返回 `10`，但新进程里 `rollout_stat.accepted` 初始是 `0`！如果不做补偿，`staleness_capacity` 会瞬间算出 `(2 + 10 + 1) × 32 - 0 = 416`（正常应为 `(2 + 1) × 32 = 96`），一下子涌入 13 个 batch 的同版请求，后续陈旧度彻底失控。因此 `RLTrainer` 恢复时显式调用 `on_version_recovered(recovery_version)` 补齐历史基数：[staleness_manager.py · L129–131](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/infra/staleness_manager.py#L129-L131) · [rl_trainer.py · L627–635](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/trainer/rl_trainer.py#L627-L635)

```python
# areal/infra/staleness_manager.py · L129–131
with self.lock:
    consumer_bs = max(1, self.consumer_batch_size)
    self.rollout_stat.accepted = version * consumer_bs
```

---

## 2. Slime → Miles · `task-42`（`v7`）遇上 `v10` 训练步：正常路径 ①–⑥ 与丢弃/回收出口

源头预算能管住平均流速，但挡不住单条长尾：假设 `task-42` 在 `v7` 合法准入后卡在慢沙箱里，被后面 `v8`、`v9` 的快任务一路超车；等它终于做完进缓冲区时，Trainer 已经升到了 `v10`。

这里正好能看清 **`Slime` → `Miles` 的同源演进脉络**：`Slime`（`8ec3d9edd9`）已经搭好了后台 `AsyncRolloutWorker` 预取环，提供 `--buffer-sort-by-staleness`（`data_source.py:196` 用 `pop_oldest` 优先把老样本消费掉以压低积压年龄）并用 `sample_staleness` 计算 `current_weight_version - min(numeric_versions)` 输出监控（[staleness.py · L10–29](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/utils/staleness.py#L10-L29)），**但尚未在出队时对超限老组做硬拦截**；`Miles`（`c8ccfc541a`）则在同一套 `FullyAsyncRolloutFn` 骨架上，把**入口准入、换权窗口推迟抽样、出口按最老片段硬清扫、版本合法性双断言**补成了完整闭环（有界 `Condition` 满队挂起与 `ObjectStore` DP 分片搬运见 [#8 TransferQueue](../transfer-queue/README.md)）。[Miles c8ccfc541a](https://github.com/radixark/miles/tree/c8ccfc541a95695edd2c9863e051357763064baa)

**图五 · Miles 全异步版本门控、换权窗口协调与消费清扫正常路径（步骤 ①–⑥）**

```text
训练编排 (train_async / RolloutExecutor)          异步生成与缓冲 (FullyAsyncRolloutFn / DefaultDataBuffer)
───────────────────────────────────────          ──────────────────────────────────────────────────────
                                                  ① _worker_loop 调 _output.admits(in_flight)
                                                     窗口未满 ─► 提交 task-42 至 SGLang（当前服务权重 v7）
                                                  ② 生成完成，样本带 WeightVersionSpan(version="7")
                                                     _output.put(entry) 过静态预过滤（非 ABORTED / 有分 / 过动态过滤）入缓冲
③ 到达换权步（weight_update_due = True）
   置 defer_next_drain = True，暂不提前发 get()
④ update_weights 刷入 v10 权重
   ──► rollout_executor.set_weight_version(10)
   ──► 此刻才发起下一轮 rollout_executor.get() ──► ⑤ _drain 调 _output.get(current_version=10, num_groups=bs)
                                                     └─ _take 先跑 _drop_stale(10)：
                                                        算 group_staleness = 10 - oldest_version(7) = 3 > 2 ──► 拦截 task-42！
                                                        挑够 num_groups 个 lag <= 2 的合规组返回，记 avg_staleness / version_span
⑥ assert_weight_version_is_published
   assert_samples_weight_version_sane（禁 "default" 与缺 prefill 版本）
   ──► 转训练张量交 ObjectStore 分片（接 #8）
```

按图五编号核对三处核心代码：

1. **步骤 ③–④：换权前必须 `defer_next_drain`，换权后必须 `set_weight_version`。** 在分离部署的全异步循环中，`train_async` 原本会在当前步训练开始前就提前 `eager_create_task` 预取下一步的数据；唯独在 `weight_update_due` 为真时，显式把预取推迟到 `update_weights`（内部调用 `rollout_executor.set_weight_version(output.weight_version)`）完成之后，确保步骤 ⑤ 传入的 `current_version` 已经是 `10` 而非 `9`。[train_async.py · L99–120 & L167–175](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/train_async.py#L99-L175) · [placement_group.py · L448–450](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/placement_group.py#L448-L450)

2. **步骤 ⑤：为什么 `put` 检静态错、`get` 才检 `staleness`，且取组内最老 span？** 样本是否 `ABORTED` 或缺 reward 在生成完那一刻就已注定，所以 `_preput_filter` 在 `put()` 时当场拦掉；而陈旧度取决于**何时被训练端取走**，必须在 `_take()` 拿到 `current_version=10` 时调用 `_drop_stale(10)`。其中 `group_staleness` 遍历组内所有样本的 `all_weight_version_spans` 取最小值 `oldest_version`，只要组内最老的一段 token 落后超过 `max_weight_staleness`，整组即被移出并交给 `_unused_handler_fn`：[fully_async_data_buffer.py · L278–293](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/rollout/fully_async_data_buffer.py#L278-L293) · [common_filters.py · L46–68 & L118–119](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/rollout/filter_hub/common_filters.py#L46-L119)

```python
# miles/rollout/fully_async_data_buffer.py · L278–293
def _drop_stale(self, current_version: int | None) -> None:
    limit = self._args.max_weight_staleness
    kept: list[DataBufferInput] = []
    for entry in self._buffer:
        staleness = group_staleness(entry.group, current_version)
        if limit is None or staleness is None or staleness <= limit:
            kept.append(entry)
        else:
            logger.info(f"Filtered stale group ({staleness=} > max={limit})")
            self._metric_stale_groups += 1
            record_dropped_samples([entry.prompt_group, entry.group])
            self._unused_handler_fn(entry.prompt_group, UnusedReason.STALE)
```

3. **步骤 ⑥：防“控流静默失效”的双道硬断言。** 注意上面代码里 `if limit is None or staleness is None` 会放行——万一编排脚本漏调了 `set_weight_version`，或者某台外部 SGLang 实例根本没收到过权重更新、一直吐出默认占位符 `"default"`，`_drop_stale` 岂不是被静默绕过？Miles 在 `weight_version.py` 里用两道硬断言堵死了这个洞：超过 `max(3, update_weights_interval + 1)` 步未发布版本即崩，样本中出现 `"default"` 或非纯数字版本也立即崩：[weight_version.py · L22–31 & L57–67](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/weight_version.py#L22-L67)

```python
# miles/utils/weight_version.py · L26–30 & L58–63
assert rollouts_since_publish <= max_rollouts_without_published_weight_version(args), (
    f"the rollout executor served {rollouts_since_publish} rollouts without anyone calling "
    f"set_weight_version, so its notion of the served weight version is frozen while training advances; "
    f"weight staleness accounting is silently disabled. ..."
)
...
assert span.version != SGLANG_DEFAULT_WEIGHT_VERSION, (
    f"sample index={sample.index} tokens [{span.abs_start}, {span.abs_end}) {what} "
    f"weight version {SGLANG_DEFAULT_WEIGHT_VERSION!r}, the sglang placeholder for an engine whose "
    f"weights were never updated; ..."
)
```

**失败与丢弃出口：按图五的步骤编号核对每类拦截的去向**

| 步骤 | 触发条件 | 拦截位置与记账指标 | 样本处置（`drop` vs `retry`）与对训练影响 |
| :--- | :--- | :--- | :--- |
| ① | 开启 `--async-submit-within-staleness` 且 `len(_buffer) + in_flight >= window × bs` | `DefaultDataBuffer.admits` 返回 `False` | 生产循环挂起在 `_wait_for_admission`，暂缓拉新 prompt；已在途任务继续跑完 |
| ② `put` | 组内任一样本状态为 `Sample.Status.ABORTED`（如环境收集超时） | `_preput_filter` → `aborted_groups_filtered += 1` | 交 `_unused_handler_fn(..., ABORTED)`：`drop` 直接丢弃；`retry` 调 `reset_for_retry()` 压入 `_retry_buffer` |
| ② `put` | 组内缺 reward，或未通过 `--dynamic-sampling-filter-path`（如组内零方差） | `_preput_filter` → `MetricGatherer` 记 `missing_reward` / `dynamic_filter` | **一律直接丢弃**，不进 `_retry_buffer`（坏题或全对题重跑易死循环） |
| ④ | 连续超过 `max(3, update_weights_interval + 1)` 次 rollout 未调 `set_weight_version` | `assert_weight_version_is_published` | 抛 `AssertionError` 中断训练，拒绝在版本冻结态下假装控流 |
| ⑤ `get` | `group_staleness = 10 - 7 = 3 > max_weight_staleness(2)` | `_drop_stale` → `stale_groups_filtered += 1` | 交 `_unused_handler_fn(..., STALE)`：`drop` 丢弃并记审计日志；`retry` 重置 `prompt_group` 入 `_retry_buffer`，下次提交优先 `popleft` 用 `v10` 重生 |
| ⑥ | 样本含 SGLang `"default"` 占位符、非数字版本，或开启开关却缺 `prefill_spans` | `assert_samples_weight_version_sane` | 抛 `AssertionError` 中断训练，防止未同步引擎或未知外部权重混入梯度 |

<details>
<summary>展开看 FIFO vs Random 抽样与断点恢复时的 RESTORED 分支</summary>

1. **`fifo` 与 `random` 抽样对 `admits()` 窗口的差异**（[fully_async_data_buffer.py · L263–269, L327–335](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/rollout/fully_async_data_buffer.py#L263-L335)）：在 `fifo` 模式下，每次 `get()` 按完成先后顺序取走一个 batch，配合 `admits()` 的 `(max_weight_staleness + int(_get_pending)) * rollout_batch_size` 窗口，进缓冲的组在正常情况下最多经历 `max_weight_staleness` 次换权就会被消费；而 `random` 随机抽样可能让某组运气不好留在列表里更久，直到 `_drop_stale` 将它清走。
2. **恢复态 `UnusedReason.RESTORED`**（[fully_async_data_buffer.py · L48–49, L318–326](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/rollout/fully_async_data_buffer.py#L318-L326)）：当启用外部 `output_store`（如 Mooncake）且进程重启导致内存对象引用失效时，`load_state_dict` 识别出 `regenerated_on_restore` 的已保存组，不塞回 `_buffer`，而是直接走 `UnusedReason.RESTORED` 交给 `drop` 或 `retry` 重新生成。

</details>

---

## 3. verl 辅助对照 · 遇到慢组只能丢弃吗？`drop` vs `wait` 双策略与双界陈旧度

在 `§2` 里，超限的 `task-42` 要么直接扔掉（浪费算力），要么回炉用 `v10` 重采。但如果某类稀缺难题本身就跑得慢，一直 `drop` 会导致训练集里永远只剩简单快题（样本分布偏斜）——这时能不能让训练端在慢组快要超限时**主动等它一脚**？

`verl` 的 `StreamingDataloaderAsync`（下一篇 [#8 TransferQueue](../transfer-queue/README.md) 也会继续跟它的列式拉取）把这两种取舍做成了显式配对的 `max_off_policy_strategy`（`"drop"` 或 `"wait"`），并在源头用 `max_outstanding_groups` 兜底总在途组数：[streaming_dataloader.py · L1095–1152](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/streaming_dataloader.py#L1095-L1152)

```python
# verl/trainer/ppo/v1/streaming_dataloader.py · L1095–1121
def _stale_terminal_keys(self, global_steps: int, partition_id: str) -> set[str]:
    if partition_id == "val" or self.max_off_policy_threshold is None or self.max_off_policy_strategy != "drop":
        return set()
    prompt_steps = self.prompt_global_steps[partition_id]
    return {
        uid for uid in self.finished_keys[partition_id]
        if global_steps - prompt_steps[uid] + 1 > self.max_off_policy_threshold
    }
...
def _has_enough_samples(self, global_steps: int, partition_id: str, batch_size: int, sampleable_keys: set[str]) -> bool:
    if self.max_off_policy_threshold is not None and self.max_off_policy_strategy == "wait":
        for key in self.pending_keys[partition_id] | self.running_keys[partition_id]:
            if (global_steps - self.prompt_global_steps[partition_id][key] + 1) >= self.max_off_policy_threshold:
                return False
    return len(sampleable_keys) >= batch_size
```

对照这两段函数，一眼就能看清 `verl` 的三处设计：
1. **`"drop"` 策略保吞吐**：只淘汰已经跑完（`finished_keys`）但跨步数 `global_steps - prompt_steps[uid] + 1 > max_off_policy_threshold` 的过期组，调 `_clear_groups` 从 `TransferQueue` 清理并记入 `training/off_policy/evicted_samples`。
2. **`"wait"` 策略防难题饥饿**：即使缓冲区里已经凑够了 `batch_size` 个快题，只要检查发现 `pending_keys | running_keys` 里还有哪道在途老题已经卡在阈值边缘（`>= max_off_policy_threshold`），`_has_enough_samples` 就直接返回 `False`，**卡住 Trainer 不让它跨进下一步**，等这道慢题落袋消费后再推进版本——代价是退化回半同步等待，好处是绝不因为慢而系统性丢掉长程难题。
3. **跨版本多轮轨迹同时记录乐观下界与最坏上界**：`AgentLoopWorkerTQ` 为每条多轮轨迹打上首轮版本 `min_global_steps` 与末轮版本 `max_global_steps`（如 Turn 1 `v7` → Turn 2 `v8`）；训练侧 `trainer_base.py` 同时算出 `trajectory_staleness = (global_steps - 1) - max_global_steps`（乐观下界）与 `trajectory_staleness_worst = (global_steps - 1) - min_global_steps`（最坏上界，对齐 Miles 的 `oldest_lag`）。[trainer_base.py · L1950–1968](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/trainer_base.py#L1950-L1968)

<details>
<summary>展开看跨版本样本的更细切法：Prime-RL Token 级掩码 vs strict_staleness KV 界限</summary>

如果 `task-42` 是 Turn 1 `v7` → Turn 2 `v8` 的半新半旧样本，除了整组 `drop / wait`，`Prime-RL`（`1d67a81c95`）还提供了 Token 级与 KV 级两档切分：
- **默认 Token 级局部掩码**（[payload.py · L768–776](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/transports/payload.py#L768-L776)）：`build_sample` 仅将 `< min_version` 的旧 `v7` token 置 `mask[stale] = False` 并清零 loss 权重，保留合法的 `v8` token 继续训练（类似 `#7` 中 Slime 的 `mask_offpolicy_in_partial_rollout`）。
- **`strict_staleness = True` KV 硬界限与 pause 前退订**（[train_sink.py · L325–359](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/orchestrator/train_sink.py#L325-L359) · [watcher.py · L100–113](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/orchestrator/watcher.py#L100-L113)）：因第 2 轮 `v8` 解码仍 attend 第 1 轮 `v7` 留下的陈旧 Prefix KV Cache，开启 `strict_staleness` 后直接按派发首发版本整条淘汰，并在暂停推理引擎**之前**先调 `on_version_pending -> drop_stale_groups` 取消在途过期组（防止暂停态发 abort 与 vLLM NIXL KV 传输清理竞态崩溃）。

</details>

| 框架与模式 | 源头控流抓手 | `task-42`（`v7`）遇上 `v10`（阈值 `2`）的处置 | 核心适用取舍 |
| :--- | :--- | :--- | :--- |
| **AReaL** | `StalenessManager.get_capacity` 公式 | 从源头限制 `accepted + running` 不超预算（共卡换权时 `abort` 未完请求） | 源头省算力，代数边界最清晰 |
| **Slime → Miles** | `Slime` 预取并发 + `pop_oldest`；`Miles` `admits` | `Miles` `_drop_stale` 按组内 `oldest_lag = 3 > 2` 整组 `drop` 或回 `_retry_buffer` 重跑 | 双端闭环 + 双断言防静默失效 |
| **verl（`drop` / `wait`）** | `watermark_sessions` + `max_outstanding_groups` | `"drop"` 调 `_clear_groups` 淘汰完成组；`"wait"` 在老慢组将超限时暂停组批等它完结 | 可在“保异步吞吐”与“防慢难题饥饿”间切换 |

---

## 4. 代码核对清单（二次对照用）<a id="code-check"></a>

`§0–§3` 已经讲完机制。本节用来在拿到真实日志或 PR 时做代码级对照。固定版本：AReaL `112f6643fc`、Miles `c8ccfc541a`、Slime `8ec3d9edd9`、verl `4f35088dd0`（折叠对照 Prime-RL `1d67a81c95`）。

| 白板错觉 | 你需要记住的一句话 | 遇到时去哪查 |
| :--- | :--- | :--- |
| 两份样本都在队列里等了 10 秒，所以陈旧度一样 | RL 的陈旧度只看期间跨过了几次权重发布，且要拆开生成中变旧（`in_flight`）与排队变旧（`in_queue`）才能定位该治慢任务还是缩队列 | Miles `group_staleness`（[common_filters.py · L38–68, L118](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/rollout/filter_hub/common_filters.py#L38-L119)）<br>Prime-RL `rollout_staleness`（[utils.py · L55–90](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/orchestrator/utils.py#L55-L90)） |
| 只要消费端按 `max_staleness` 丢弃就行，提交端不用限制 | 入口不控预算会让推理卡白跑注定作废的任务；且多 DP 未缩放或断点恢复未校准 `accepted` 基数，会让预算公式瞬间爆开 | AReaL `get_capacity` / `on_version_recovered`（[staleness_manager.py · L79–132](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/infra/staleness_manager.py#L79-L132) · [workflow_executor.py · L1246–1263](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/infra/workflow_executor.py#L1246-L1263)）<br>Miles `DefaultDataBuffer.admits`（[fully_async_data_buffer.py · L327–335](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/rollout/fully_async_data_buffer.py#L327-L335)） |
| 换权重时消费端照常提前预取，忘了更新驱动侧版本号也只是少打条日志 | 换权前不 `defer_next_drain` 会拿旧标尺漏放越界样本；漏调 `set_weight_version` 或混入 SGLang `"default"` 占位符会让陈旧度检查静默失效 | Miles `defer_next_drain`（[train_async.py · L104–120, L167–175](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/train_async.py#L104-L175)）<br>Miles 双版本断言（[weight_version.py · L22–67](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/weight_version.py#L22-L67)） |
| 跨版本多轮样本把旧版本 token 的 `loss_mask` 置 0，就等价于新策略样本 | 后半段新版本 token 仍 attend 前半段旧模型算出的 Prefix KV Cache；要求严格 KV 一致时必须开启 `strict_staleness` 按首发版本淘汰 | Prime-RL `build_sample` vs `TrainSink._drop_stale`（[payload.py · L768–776](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/transports/payload.py#L768-L776) · [train_sink.py · L325–359](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/orchestrator/train_sink.py#L325-L359)） |
| 换权重时先把推理引擎 pause 住，再顺手 abort 掉已过期的在途请求 | 引擎暂停态下发 abort 会与刚完成的 NIXL KV 传输清理发生竞态触发调度器断言崩溃，必须在 pause 引擎前先退订过期组 | Prime-RL `WeightWatcher` → `on_version_pending`（[watcher.py · L100–113](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/orchestrator/watcher.py#L100-L113) · [dispatcher.py · L476–515](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/orchestrator/dispatcher.py#L476-L515)） |

### 上下游衔接（接回 `#4`、`#14`，交接 `#8`、`#7`、`#9`）

| 机制交接 | 交付给谁 / 从谁取数 | 下一步该去哪里查？ |
| :--- | :--- | :--- |
| **`#4 Server Mode` → `#6 全异步与 Staleness`** | 独立推理服务在每次返回 `output_ids` 时原位盖上实际执行该轮的 `weight_version`（如 `v7`），作为本篇计算 `lag` 的唯一凭证 | [Server Mode 专题](../server-mode-rollout/README.md) |
| **`#6 全异步与 Staleness` ↔ `#8 独立异步缓冲队列`** | 本篇只决定“准不准派单、`lag=3` 放不放行”；完成组存在哪、有界队满谁在 `Condition` 等待/谁唤醒、列式按需读列与 DP 分片搬运归 `#8` | [Transfer Queue 专题](../transfer-queue/README.md) |
| **`#6 全异步与 Staleness` → `#7 长尾中断续跑`** | 慢任务在换权窗口被主动暂停或触发 `partial_rollout` 跨步续写时，保存的是 token 前缀还是原始 prompt，以及如何防重复执行工具副作用 | [长尾中断续跑专题](../partial-rollout-abort/README.md) |
| **`#6 全异步与 Staleness` → `#9 训推分布对齐` / `#14 评估`** | 通过 `lag <= max_staleness` 放行的样本仍带轻微 Off-Policy 偏移，交 `#9` 做 TIS/MIS 重要性采样校正；旁路快照的 `eval/lag_steps` 观测延迟对照 `#14` | [阅读清单 #9（训推分布对齐）](../../current-reading-list.md#reading-9) · [自动化评估专题](../automated-eval-and-judge/README.md) |

<details>
<summary>展开看核心源码文件行号速查表与跨仓 PR 线索</summary>

| 仓库（固定提交） | 关键入口函数 | 源码文件与行号 |
| :--- | :--- | :--- |
| **AReaL** `112f6643fc` | `StalenessManager.get_pending_limit` / `get_capacity` / `on_version_recovered` | [staleness_manager.py:69-132](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/infra/staleness_manager.py#L69-L132) |
| **AReaL** `112f6643fc` | `BatchTaskDispatcher._get_next_task_for_submission` / `WorkflowExecutor.initialize` | [workflow_executor.py:540-553](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/infra/workflow_executor.py#L540-L553) · [workflow_executor.py:1246-1263](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/infra/workflow_executor.py#L1246-L1263) |
| **AReaL** `112f6643fc` | `RLTrainer` 恢复同步与 `_update_weights_and_publish_version` | [rl_trainer.py:627-635](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/trainer/rl_trainer.py#L627-L635) · [rl_trainer.py:699-719](https://github.com/areal-project/AReaL/blob/112f6643fcbcaabea0af3c28983488f277a758a8/areal/trainer/rl_trainer.py#L699-L719) |
| **Miles** `c8ccfc541a` | `train`（`defer_next_drain`） / `update_weights` / `RolloutExecutor.set_weight_version` | [train_async.py:99-120, 167-175](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/train_async.py#L99-L175) · [placement_group.py:407-450](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/placement_group.py#L407-L450) · [rollout_executor.py:425-441, 546-555](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/rollout_executor.py#L425-L555) |
| **Miles** `c8ccfc541a` | `FullyAsyncRolloutFn._worker_loop` / `_drain` / `_recycle` / `_drop_unused` | [fully_async_rollout.py:176-202](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/rollout/fully_async_rollout.py#L176-L202) · [fully_async_rollout.py:225-286](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/rollout/fully_async_rollout.py#L225-L286) |
| **Miles** `c8ccfc541a` | `DefaultDataBuffer.admits` / `_take` / `_drop_stale` / `group_staleness` | [fully_async_data_buffer.py:198-335](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/rollout/fully_async_data_buffer.py#L198-L335) · [common_filters.py:22-68, 118-119](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/rollout/filter_hub/common_filters.py#L22-L119) |
| **Miles** `c8ccfc541a` | `assert_weight_version_is_published` / `assert_samples_weight_version_sane` | [weight_version.py:18-67](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/weight_version.py#L18-L67) |
| **Slime** `8ec3d9edd9` | `RolloutDataSourceWithBuffer`（`pop_oldest`） / `sample_staleness` | [data_source.py:191-199](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/data/data_source.py#L191-L199) · [staleness.py:10-29](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/utils/staleness.py#L10-L29) |
| **verl** `4f35088dd0` | `StreamingDataloaderAsync._stale_terminal_keys` / `_has_enough_samples` / `_refill_to_watermark` | [streaming_dataloader.py:1084-1152](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/streaming_dataloader.py#L1084-L1152) · [trainer_base.py:1950-1968](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/trainer_base.py#L1950-L1968) |
| **Prime-RL** `1d67a81c95` | `min_fresh_version` / `rollout_staleness` / `TrainSink._drop_stale` / `build_sample` | [utils.py:49-90](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/orchestrator/utils.py#L49-L90) · [train_sink.py:313-367](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/orchestrator/train_sink.py#L313-L367) · [payload.py:767-776](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/transports/payload.py#L767-L776) |
| **Prime-RL** `1d67a81c95` | `WeightWatcher` 暂停前回调与 `Dispatcher.on_version_pending` / `drop_stale_groups` | [watcher.py:100-127](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/orchestrator/watcher.py#L100-L127) · [dispatcher.py:476-521](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/orchestrator/dispatcher.py#L476-L521) |

跨仓 PR 线索索引（全量聚类见维度一 [PR 锚点页](../../snapshots/2026-12-04/anchors/fully_async_and_staleness.md)，扩散脉络见 [2026-12-04 跨仓盘点](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)）：
- **1. 异步调度框架与 Trainer 抽象解耦（地基前提 · 物理队列与分片传输分流至 `#8`）**：`areal` [#52](https://github.com/areal-project/AReaL/pull/52) / [#444](https://github.com/areal-project/AReaL/pull/444) · `verl` [#1769](https://github.com/verl-project/verl/pull/1769) / [#6710](https://github.com/verl-project/verl/pull/6710) / [#8625](https://github.com/verl-project/verl/pull/8625) · `slime` [#519](https://github.com/THUDM/slime/pull/519) / [#2410](https://github.com/THUDM/slime/pull/2410) / [#2474](https://github.com/THUDM/slime/pull/2474) · `skyrl` [#537](https://github.com/skyrl-project/SkyRL/pull/537) / [#579](https://github.com/skyrl-project/SkyRL/pull/579) · `nemo-rl` [#1098](https://github.com/NVIDIA-NeMo/RL/pull/1098) / [#3266](https://github.com/NVIDIA-NeMo/RL/pull/3266) / [#3773](https://github.com/NVIDIA-NeMo/RL/pull/3773)
- **2. Staleness 版本控流、丢弃窗口与严格 KV 界限（本篇核心主战场）**：`miles` [#958](https://github.com/radixark/miles/pull/958) / [#2030](https://github.com/radixark/miles/pull/2030) · `areal` [#1345](https://github.com/areal-project/AReaL/pull/1345) / [#1471](https://github.com/areal-project/AReaL/pull/1471) · `prime-rl` [#1677](https://github.com/PrimeIntellect-ai/prime-rl/pull/1677) / [#3313](https://github.com/PrimeIntellect-ai/prime-rl/pull/3313) / [#4253](https://github.com/PrimeIntellect-ai/prime-rl/pull/4253) / [#4836](https://github.com/PrimeIntellect-ai/prime-rl/pull/4836) / [#4935](https://github.com/PrimeIntellect-ai/prime-rl/pull/4935) [OPEN] / [#4719](https://github.com/PrimeIntellect-ai/prime-rl/pull/4719) [OPEN] · `nemo-rl` [#2458](https://github.com/NVIDIA-NeMo/RL/pull/2458) / [#3582](https://github.com/NVIDIA-NeMo/RL/pull/3582)
- **3. 全异步下的指标对齐、权重快照与旁路评估（显式留白 · 分流至 `#14` / `#8` / `#9`）**：`miles` [#1740](https://github.com/radixark/miles/pull/1740) / [#3198](https://github.com/radixark/miles/pull/3198) / [#4264](https://github.com/radixark/miles/pull/4264) / [#4267](https://github.com/radixark/miles/pull/4267) · `prime-rl` [#4295](https://github.com/PrimeIntellect-ai/prime-rl/pull/4295) / [#4743](https://github.com/PrimeIntellect-ai/prime-rl/pull/4743) · `relax` [#612](https://github.com/redai-studio/Relax/pull/612) · `skyrl` [#849](https://github.com/skyrl-project/SkyRL/pull/849)

</details>

**证据边界。** 本篇源码摘录、预算公式、行号与机制说明均依据本地固定提交 AReaL `112f6643fcbcaabea0af3c28983488f277a758a8`、Miles `c8ccfc541a95695edd2c9863e051357763064baa`、Slime `8ec3d9edd9d19ac08e989770dad502f9e3d4db89`、verl `4f35088dd0e9ff4b914a42db3f6b1ba05e07628e`（及折叠对照 Prime-RL `1d67a81c959d197d376b9567b54de4ddc6288ac6`）的静态源码核查；`skyrl`、`nemo-rl`、`relax` 等其余框架的全异步 PR 以及显式分流至 `#8`（物理队列反压与跨进程分片传输）、`#9`（按 staleness 分桶的 KL 监控与 TIS 重要性校正）和 `#14`（异步旁路 `EvalFleet`）的子方向仅保留分类索引，未在本篇展开静态源码核查或启动多机训练实测。
