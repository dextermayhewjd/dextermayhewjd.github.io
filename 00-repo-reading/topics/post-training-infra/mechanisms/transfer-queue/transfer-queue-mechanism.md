# TransferQueue / DataBuffer · 完成组满了谁在哪一步等，跨进程训练怎样按分片或按列取数？

[专题导航](README.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/transfer_queue_buffer.md) · [扩散矩阵底座](../../snapshots/2026-12-04/runs/v1-baseline/comparison/05_diffusion_matrix.md) · [阅读记录](flow.md) · [阅读清单 #8](../../current-reading-list.md#reading-8)

## 0. 机制简单介绍

含多轮任务 `task-42` 的一个 prompt group（共 `n=8` 条轨迹，已在 `#6` 确认策略版本未超限）刚跑完生成与打分，现在进入异步缓冲层，等待 Trainer 凑齐全局 batch（如 `64` 组）送往各训练进程。把生成与训练拆进不同进程甚至不同节点后，先看清两件事：**消费赶不上生产时，反压落在哪一步才不会撑爆内存或冻死事件循环**，以及**训练侧多角色、多 DP rank 跨进程取数时，怎样避免把百万 token 大张量整包搬来搬去**。

### 先看两件事：反压落在哪一步，跨进程传整包还是传句柄？

#### 图一 · 含 `task-42` 的完成组进入缓冲层：两种反压落点与双路唤醒

```text
数据源 Prompt ──► [落点 A：派发前看积压/水位闸门] ──► 在途 Rollout 生成与打分（含 task-42 组）
                  (Slime qsize 闸门 / verl 水位)        │
                                                        ▼
                                            [落点 B：入队写满时协程挂起] (Miles Condition.wait)
                                                        │
                                                        ▼
                                            有界完成组缓冲 / 分区共享表
                                             ├─ ① Trainer 正常取走一批 ──┐
                                             └─ ② 淘汰旧组腾出空槽位 ────┴─► 必须同时唤醒上游等待方
```

两处细节最容易踩坑：一是如果完成入队跑在事件循环线程的同步 `done_callback` 里，直接塞有界阻塞队列会把整个事件循环冻死，连在途生成都停摆（因此必须改用落点 A，或像落点 B 那样在独立异步协程里 `await Condition.wait()`）；二是落点 B 下如果缓冲区被陈旧组占满，消费端淘汰旧组后即使还没凑够一轮 batch，也必须立刻 `notify_all()` 唤醒生产者补货，否则双边死锁。

#### 图二 · 从缓冲区到多训练进程：按 DP 分片传对象引用 vs 按行键传 `KVBatchMeta` 窄列读写

```text
路线 A · 对象存储分片引用（Miles / Slime）
  缓冲层选出 64 组 ─► 转训练字典并按 DP 切分 ─► ObjectStore.put (Ray / Mooncake)
       ─► RPC 只传轻量 StoreObjectRef[dp_rank] ─► 各训练 rank 只拉本分片 ─► Critic+Actor 跑完统一 remove

路线 B · 外部列式共享存储（verl + transfer_queue）
  Worker 写轨迹列 (input_ids / loss_mask / rm_scores...) ─► 选组先清 prompt 标记键，返回轻量 KVBatchMeta(keys)
       ├─ Advantage 阶段（Driver）：select_fields 只拉 rm_scores / log_probs 等标量与一维列，原位回写 advantages
       ├─ Ref / Critic / Actor（各 WorkerGroup）：@tqbridge 按 DP 切 BatchMeta 拉取所需列，算完原位补列
       └─ 本步训练与指标读取全部结束后：第二次 kv_clear 删除轨迹行（保证 checkpoint 只存未训样本）
```

#### 图三 · 三个框架各在哪一层？

下面把本篇核对的三个框架放在同一张表里，先分清**反压挡在哪一步、跨进程传什么句柄、底层内存何时释放**。后文 `§1–§3` 依次展开三行。

```text
              ① 反压落点与唤醒原语            ② 跨进程交付句柄与读取粒度         ③ 释放时机（防重采与防早删）
              ─────────────────────────       ───────────────────────────        ──────────────────────────────────
Miles         DefaultDataBuffer.put           RolloutExecutor 旁路线程           _take 从列表删除防重采；
（有界缓冲 +  满时 await _cond.wait()；       store.put（Ray / Mooncake）        Critic 与 Actor 全部训完后
 分片引用）   _take 与 _drop_stale 双唤醒     默认传每 DP rank 的 StoreObjectRef remove_rollout_data_refs 显式释放

verl          StreamingDataloaderAsync        外部列式 transfer_queue            两段式 kv_clear：选组时先清
（列式共享表  _refill_to_watermark 控在途     RPC 只传 KVBatchMeta / BatchMeta   {uid} 与 session 标记键防重采；
 + 行键按列） 水位与 max_outstanding_groups   各阶段 select_fields 按列读与补列  步末存盘前再清轨迹行释放内存

Slime         AsyncRolloutWorker._loop        BatchBuilder.split_by_dp           get_nowait 弹出即离开完成队列
（派发闸门    output_queue 故意无界防卡回调； 按 DP rank 打包 Box(ray.put)       （超出本轮缺口的组留在队列保热）；
 轻对照）     提交前卡 qsize < max_concurrent 各训练 rank 解包各自第 dp_rank 份  训练完成后调 training_completed
```

---

## 1. Miles · 有界 `DefaultDataBuffer` 满队怎样挂起与唤醒，DP 分片引用何时释放？

接着图三第一行。`Miles` 在 `--fully-async` 模式下把样本流转拆成前后两段：前半段由 `DefaultDataBuffer` 在内存中管有界排队、反压和选组；后半段由 `RolloutExecutor` 把选出的组转成训练分片写入 `ObjectStore`（默认 Ray，可选 Mooncake），只把轻量引用发给训练 Actor。[Miles c8ccfc541a](https://github.com/radixark/miles/tree/c8ccfc541a95695edd2c9863e051357763064baa)

**图四 · 从 `_worker_loop` 完成组入队到训练 rank 解包释放的正常路径（步骤 ①–⑥）**

```text
_worker_loop (Producer)            DefaultDataBuffer (_cond)         RolloutExecutor / train_async       TrainRayActor (dp_rank)
   │                                          │                                   │                                │
   ├── ① task-42 组完成，await put(entry) ───►│ _preput_filter 过关               │                                │
   │     [若 len >= _capacity 则 wait() 挂起] │ append 入列并 notify_all()        │                                │
   │                                          │                                   │                                │
   │                                          │◄── ② _drain 调 get(num_groups) ───┤                                │
   │◄─ 腾出槽位后 notify_all() 唤醒阻塞写入 ──┤    _drop_stale 后切片并 del 条目  │                                │
   │                                          │                                   ├─ ③ convert 转训练字典          │
   │                                          │                                   │    split_train_data_by_dp      │
   │                                          │                                   │    to_thread(store.put) 产引用 │
   │                                          │                                   ├── ④ 传 RolloutDataPack(refs) ─►│
   │                                          │                                   │                                ├─ ⑤ store.get(refs[dp_rank])
   │                                          │                                   │                                │    解包本 rank 分片跑前反向
   │                                          │                                   ├─ ⑥ Critic/Actor 跑完后         │
   │                                          │                                   │    remove_rollout_data_refs()  │
   │                                          │                                   │    executor.release(rollout_id)│
```

按编号盯住两处关键设计：

1. **步骤 ① 与 ② 的双路 `notify_all()` 闭环（防满仓陈旧死锁）。** 缓冲区容量设为 `int(capacity_factor * rollout_batch_size)`（因子须 `>= 1.0`，否则单次 `get` 永远凑不够整批）。生产协程写满时在 `self._cond.wait()` 挂起；消费端 `_take` 不仅在正常切走 `num_groups` 删除切片后调用 `notify_all()`，**在 `_drop_stale` 剔除过期组腾出空位时也必须调用 `notify_all()`**——否则一旦满仓样本恰好因版本推进在步骤 ② 被部分或全部淘汰、剩余不足 `num_groups`，消费端会继续 `wait()` 等新组，而生产端却还傻等消费端取完才唤醒，瞬间双边死锁。[fully_async_data_buffer.py · L198–206 & L268–294](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/rollout/fully_async_data_buffer.py#L198-L294)

```python
# miles/rollout/fully_async_data_buffer.py · L198–206, L268–270 & L291–293
async def put(self, input: DataBufferInput) -> None:
    if not self._preput_filter(input):
        return
    async with self._cond:
        while len(self._buffer) >= self._capacity:
            await self._cond.wait()
        self._buffer.append(input)
        self._cond.notify_all()
...
# _take 取走组后唤醒阻塞在满缓冲上的生产者：
entries = self._buffer[:num_groups]
del self._buffer[:num_groups]
self._cond.notify_all()  # wake producers blocked on a full buffer
...
# _drop_stale 淘汰旧组腾出空间时同样必须唤醒生产者（此时 _take 可能还未凑够 num_groups）：
if len(kept) != len(self._buffer):
    self._buffer = kept
    self._cond.notify_all()
```

2. **步骤 ③ 旁路线程 `store.put` 不卡异步生产，步骤 ⑥ 等末位训练角色跑完才释放引用。** `RolloutExecutor.get` 与后台生成共享事件循环，大字典序列化写入 Ray / Mooncake 若直接同步跑会卡住异步采样，因此显式包进 `await asyncio.to_thread(...)`；默认先按 DP 切好再逐份 `store.put`，让步骤 ⑤ 的每个 `dp_rank` 只拉取 `rollout_data_ref[dp_rank]`。到步骤 ⑥ 时，若开启了 Critic，同一份 `rollout_data_curr_ref` 会先后喂给 `critic_model.train` 和 `actor_model.train`，必须等两者都返回后才调 `remove_rollout_data_refs` 与 `rollout_executor.release` 回收对象存储。[rollout_executor.py · L263–278](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/rollout_executor.py#L263-L278) · [train_async.py · L121–134](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/train_async.py#L121-L134)

```python
# miles/ray/rollout/rollout_executor.py · L263–273
# Off the loop: the fully-async producer keeps generating on it.
if self.args.delay_split_train_data_by_dp:
    data_ref = await asyncio.to_thread(store.put, value=train_data, value_spec=ROLLOUT_DATA_VALUE_SPEC)
else:
    shards = split_train_data_by_dp(self.args, train_data, self._train_parallel_configs_of_model_id[trainer_model_id])
    data_ref = await asyncio.to_thread(
        lambda: [store.put(value=shard, value_spec=ROLLOUT_DATA_VALUE_SPEC) for shard in shards]
    )
return RolloutDataPack(sample_indices=sample_indices, data_ref=data_ref)
```

**阻塞与异常出口：按图四的步骤编号核对缓冲槽位与对象存储状态**

| 步骤 | 触发场景 | 缓冲层 / 对象存储动作 | 槽位与内存结果 |
| :--- | :--- | :--- | :--- |
| ① | 组含 `ABORTED`、缺 `reward` 或未过动态采样过滤 | `_preput_filter` 直接拦截返回 `False`（`ABORTED` 交 `unused_handler` 丢弃或回 `_retry_buffer`，交接 `#7`） | 不进入 `_buffer`，不占容量槽位 |
| ① | `len(self._buffer) >= self._capacity`（训练消费慢） | 生产协程在 `self._cond.wait()` 循环挂起 | 限制已完成样本驻留内存上限，直到步骤 ② 腾出空位 |
| ② | 缓冲区内部分组超出 `max_weight_staleness`（交接 `#6`），或长时间无新组完成 | `_drop_stale` 移除旧组并立刻 `_cond.notify_all()`；超时打 `No completed rollout groups` 告警后继续等待 | 腾出的槽位即刻允许新组写入，不发生满仓死锁 |
| ⑤ | 训练 rank 在 `process_rollout_data` 物化或分片转换中途抛异常 | `except BaseException` 立即执行 `get_result.__exit__(...)`（`miles/utils/data.py:348-351`） | 当场释放本次 `store.get` 缓冲区，避免容错重试每次泄漏一份分片 |
| ⑥ | 开启 Critic 与 Actor 双阶段训练 | 先回收 Critic 输出引用 `remove_train_output_refs`，等 Actor 也训完再 `remove_rollout_data_refs` + `release` | 防止 Critic 刚结束就删掉 Actor 还要读的 rollout 分片 |

<details>
<summary>展开看提前分片 vs 延迟分片（delay_split_train_data_by_dp）与 Mooncake 副本重试</summary>

1. **为什么默认提前按 DP 分片，什么时候改用 `delay_split_train_data_by_dp`？** 默认分支在 `RolloutExecutor` 侧先 `split_train_data_by_dp` 产 `dp_size` 个独立引用，每个训练 rank 只拉自己的 `1/dp_size` 数据，跨网反序列化最省；开启 `--delay-split-train-data-by-dp` 时则整批只 `store.put` 一次，由各 rank 拉取整批后再本地切出 `raw[dp_rank]`（`miles/utils/data.py:324-343`），用于配合样本归属见证检查（`witness_info`）。
2. **`RayObjectStore` 与 `MooncakeObjectStore` 的释放差异**：Ray 后端在 `ray < 2.59` 下调用内部 `_ray_free` 手动释放固定引用；Mooncake 后端通过 `MooncakeBundleTransfer` 做分布式内存传输，并在节点掉线窗口（`_TRANSFER_RETRY_SECONDS = 120.0`）对写入与多副本读取自动重试（`miles/utils/object_store.py:156-229`）。

</details>

---

## 2. verl · 外部列式 `transfer_queue` 下，为什么传 `KVBatchMeta` 按列读写并分两次清理？

接着图三第二行。在包含 Rollout、DAPO 过滤、Old Logprob、Ref Policy、Critic、Advantage 与 Actor 更新的完整 PPO/GRPO 流水线里，不同角色分布在不同进程组，**每个阶段其实只关心整条轨迹的少数几列**（例如优势计算只需要一维 `rm_scores` 和几列 `log_probs`，根本不需要搬运庞大的 `input_ids`、`position_ids` 或多模态特征）。`verl`（V1 架构，同步与异步统一启用）引入外部列式共享存储 `transfer_queue`，把每批数据跨进程传输的载荷压成一份只含分区名与行键列表的 **`KVBatchMeta`**。[verl 4f35088dd0](https://github.com/verl-project/verl/tree/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e)

**图五 · 从 `AgentLoopWorkerTQ` 三层键写入到按列拉取/补列与两段式 `kv_clear`**

```text
AgentLoopWorkerTQ (Producer)            transfer_queue ("train" 分区)           StreamingDataloader / PPOTrainer & WorkerGroups
  ├─ _run_prompt 标 {uid}: running ────────► [标记键] {uid}, {uid}_{sid}           │
  ├─ 各并发 session 后处理：               │                                     │
  │   async_kv_batch_put 写轨迹行 ─────────► [轨迹列] {uid}_{sid}_{i}:             ├─ 轮询 tq.kv_list()（只拉 tag，零张量拷贝）
  │   (input_ids / loss_mask / rm_scores)  │   input_ids | rm_scores | ...       ├─ [DAPO] select_fields=["rm_scores"] 单列判方差
  └─ _settle_session_tasks 等全组落定后    │                                     ├─ 选组 _materialize_batch：
      标 {uid}: finished ──────────────────►                                     │   ★ 第一次 kv_clear：删 {uid} 与 {uid}_{sid}
                                                                                 │   返回轻量 KVBatchMeta(keys=[轨迹键...])
                                                                                 ├─ Old/Ref/Critic/Adv 各阶段按需读列并原位补列：
                                             + old_log_probs | ref_log_prob ◄────┤   (@tqbridge 按 DP 切 BatchMeta / select_fields)
                                             + values | advantages | returns ◄───┤
                                                                                 └─ Actor 训完且 _fetch_metric_data 读完指标列后：
                                             [释放该批全部轨迹行] ◄────────────────  ★ 第二次 kv_clear(keys=batch.keys)（存盘前）
```

对比 `§1` 的 Miles，这里有两处极具代表性的列式共享存储设计：

1. **三层键栅栏与两段式 `kv_clear`（既防并发重采，又防早删与存盘膨胀）。** 同一题 `uid` 会并发跑 `n` 个 `session`，`AgentLoopWorkerTQ._run_prompt` 必须先 `await _settle_session_tasks(tasks)` 等全部子协程写完轨迹行，才把 `{uid}` 翻成 `PROMPT_FINISHED`（防下游采走半截组，也防淘汰清理后还有慢兄弟协程晚到写入）。到消费侧，清理被严格拆成两次：**选组瞬间**在 `_materialize_batch` 里先清掉 `{uid}` 和 `{uid}_{sid}` 标记键，让下次异步轮询不再看到这组；**轨迹数据键 `{uid}_{sid}_{i}`** 则一直留到 `PPOTrainer._fit` 完成 Actor 更新和 `_fetch_metric_data` 之后、`_save_checkpoint()` 之前才做第二次 `tq.kv_clear`——既保证各 WorkerGroup 期间随时能读列补列，又保证 `tq.save_checkpoint` 只持久化尚未训练的在途/待训样本。[agent_loop_tq.py · L185–198](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/agent_loop_tq.py#L185-L198) · [streaming_dataloader.py · L715–737](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/streaming_dataloader.py#L715-L737) · [trainer_base.py · L500–514](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/trainer_base.py#L500-L514)

```python
# verl/trainer/ppo/v1/streaming_dataloader.py · L719–737（第一次清理：选组即删标记键，返回轨迹键句柄）
# Trajectory keys are cleared by the trainer after training; prompt & session markers are cleared here.
tq.kv_clear(partition_id=partition_id, keys=[*selected_prompt_uids, *session_keys])
...
return KVBatchMeta(partition_id=partition_id, keys=keys, tags=tags)

# verl/trainer/ppo/v1/trainer_base.py · L500–506（第二次清理：训练与指标读取全结束后、checkpoint 前删轨迹行）
# Read everything later stages need, then release the trained batch so checkpoints of the
# TransferQueue only hold untrained data.
metric_data = self._fetch_metric_data(batch)
...
tq.kv_clear(keys=batch.keys, partition_id=batch.partition_id)
```

2. **RPC 只传 `KVBatchMeta`，Driver 按 `select_fields` 窄列读写，Worker 经 `@tqbridge` 自动解包回写。** 在 Driver 上，像 `_compute_advantage` 这样的阶段只用 `select_fields` 拉取分数与对数概率等窄列，算完再把 `advantages`、`returns` 原位 `kv_batch_put` 回同一批 `batch.keys`；而在发往 `actor_rollout_wg`、`ref_policy_wg`、`critic_wg` 时，分发层 `BatchData.chunk` 先把 `KVBatchMeta` 切成各 DP 分片的 `BatchMeta`，由 Worker 方法外层的 `@tqbridge` 装饰器调用 `tq_client.async_get_data(meta)` 拉取真张量，并在返回 `TensorDict` 时由采集 rank 自动调用 `tq_client.async_put` 把新算出的列写回共享表。[trainer_base.py · L1704–1764](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/trainer_base.py#L1704-L1764) · [transferqueue_utils.py · L178–221 & L366–491](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/utils/misc/transferqueue_utils.py#L178-L491)

```python
# verl/trainer/ppo/v1/trainer_base.py · L1704–1710 & L1761–1765
def _compute_advantage(self, batch: KVBatchMeta, metrics: dict) -> KVBatchMeta:
    fields = ["uid", "response_mask", "rm_scores", "rollout_log_probs", "old_log_probs", "ref_log_prob"]
    if self.use_critic:
        fields.append("values")
    data = tq.kv_batch_get(keys=batch.keys, partition_id=batch.partition_id, select_fields=fields)
    ...
    output = TensorDict(output, batch_size=len(batch))
    batch = tq.kv_batch_put(keys=batch.keys, partition_id=batch.partition_id, fields=output)
    return batch
```

而在异步反压上，`verl` 的 `StreamingDataloaderAsync` 没有在 Worker 写 `tq` 时阻塞，而是把反压放在后台协调器的 `_refill_to_watermark`（`streaming_dataloader.py:1141-1166`）：同时卡住**在途未完成会话水位**（`watermark_sessions`）与 `separate_async` 下的**未消费总组数上限**（`max_outstanding_groups`，含在途与已完待训组），超限时暂停向 `AgentLoopManagerTQ` 派发新 prompt。

---

## 3. Slime 轻量对照 · 为什么本地 `output_queue` 故意设成无界，把反压前移到派发闸门？

对比 `§1` 的 Miles 和 `§2` 的 `verl`，就能看清为什么“反压该放在入队还是放在派发”不能脱离并发模型硬套。

在 `Miles` 中，调 `await self._output.put(entry)` 的是独立协程 `_worker_loop`，挂起在 `asyncio.Condition` 上不会妨碍其他正在生成的 `asyncio.Task`。但 `Slime` 本地 `AsyncRolloutWorker` 把完成入队写在了 `task.add_done_callback`（同步回调 `_cb`）里——回调直接运行在事件循环线程上！**如果此时给同步 `queue.Queue` 设 `maxsize` 并在写满时阻塞 `put()`，整个事件循环线程就会当场卡死，连其余正在生成的 HTTP 请求都无法推进。**

因此 `Slime` 明确把 `self.output_queue = queue.Queue()` 设为**无界**，而把反压前移到主循环 `_loop` 接纳新 prompt 的闸门 `self.output_queue.qsize() < max_concurrent`：一旦待消费完成组攒满一池，就停止从数据源拉新题，已在途的任务仍能无阻塞跑完落盘（内存中最多驻留 `2 * max_concurrent` 组）；消费侧 `_generate_rollout_async` 每次只按缺口 `limit=target - len(collected)` 领取，多余完成组留在队列为下一步“保热”（keep warm），选好的组再由 `BatchBuilder.split_by_dp` 按 rank 打包成 `Box(ray.put(value))` 送交训练端。[fully_async_rollout.py · L97–103, L199–208 & L312](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/fully_async_rollout.py#L97-L312)

```python
# slime/rollout/fully_async_rollout.py · L97–102 & L202–208
# Unbounded on purpose: put() runs inside the event-loop thread (task
# done-callback), so a bounded queue that fills up would block the loop
# and freeze every in-flight generation. Backpressure lives in _loop() instead...
self.output_queue: queue.Queue[tuple[int, list[Sample]]] = queue.Queue()
...
while (
    len(active_tasks) < max_concurrent
    and self.output_queue.qsize() < max_concurrent
    and self.running and not self.paused
):
    groups = self.data_buffer.get_samples(1)
```

| 路线 | 反压挡在哪一步？ | 待训大张量存在哪里？ | 训练进程跨 RPC 收到什么？ | 何时真正释放内存？ |
| :--- | :--- | :--- | :--- | :--- |
| **Miles** | 入队时：`DefaultDataBuffer.put` 满容量 `await _cond.wait()`（辅以可选 staleness 准入） | 选组前在 `DataBuffer` 内存列表，选组后入 `ObjectStore`（Ray / Mooncake） | `RolloutDataPack`，默认含每个 DP rank 专属的 `StoreObjectRef` | `_take` 删列表项；Critic 与 Actor 全部跑完后调 `remove_rollout_data_refs` |
| **verl** | 派发前：`StreamingDataloaderAsync` 卡 `watermark_sessions` 与 `max_outstanding_groups` | 外部列式 `transfer_queue` 的 `"train"` 分区 | `KVBatchMeta`（过 `BatchData.chunk` 切成各 DP 的 `BatchMeta`），按列拉取与回写 | 选组时先 `kv_clear` 删 prompt/session 标记键；步末存盘前再 `kv_clear` 删轨迹行 |
| **Slime** | 派发前：`output_queue` 故意无界防冻死回调，`_loop` 卡 `qsize() < max_concurrent` | 选组前在本地 `output_queue`（`straw` 模式走共享存储），选组后 `ray.put` | `list[Box(ObjectRef)]`，各训练 rank 取 `rollout_data_ref[dp_rank]` | `get_nowait` 弹出完成队列；训练步结束后调 `RolloutManager.training_completed` |

---

## 4. 代码核对清单（二次对照用）<a id="code-check"></a>

`§0–§3` 已经讲完机制。本节用来在拿到真实日志或 PR 时做代码级对照。固定版本：Miles `c8ccfc541a`、verl `4f35088dd0`、Slime `8ec3d9edd9`。

| 白板错觉 | 你需要记住的一句话 | 遇到时去哪查 |
| :--- | :--- | :--- |
| 异步缓冲就是加一个有界 `Queue(maxsize=N)`，在哪儿 `put` 都一样 | 在事件循环线程的同步 `done_callback` 里对有界同步队列做阻塞 `put` 会冻死所有在途请求；入队挂起必须用异步 `Condition.wait()`（且淘汰旧组也得 `notify_all`），否则必须把反压前移到派发闸门 | Slime 无界 `output_queue` + `_loop` 闸门（[fully_async_rollout.py · L97–102, L202–207](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/fully_async_rollout.py#L97-L207)）<br>Miles `put / _take / _drop_stale`（[fully_async_data_buffer.py · L198–206, L268–294](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/rollout/fully_async_data_buffer.py#L198-L294)） |
| 队列凑够一个 batch 后，把整个 Tensor 字典直接通过 RPC 广播给训练 Worker 最简单 | 百万 token 级大轨迹整包过 RPC 会打爆主控序列化与内存；要么按 DP 切成 `StoreObjectRef` 让各 rank 只取第 `dp_rank` 份，要么只传 `KVBatchMeta` 按 `select_fields` 拉所需窄列 | Miles `RolloutExecutor.get` & `process_rollout_data`（[rollout_executor.py · L264–273](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/rollout_executor.py#L264-L273) · [data.py · L339–343](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/data.py#L339-L343)）<br>verl `BatchData.chunk` & `_compute_advantage`（[protocol.py · L1243–1250](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/protocol.py#L1243-L1250) · [trainer_base.py · L1704–1710](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/trainer_base.py#L1704-L1710)） |
| 调度器 `sample()` 选出这批样本时，就能顺手把底层存储里的数据删干净了 | 选组瞬间只能摘除候选标记键（防异步轮询重复采样）；底层轨迹列或 `ObjectStore` 分片必须留到 Critic、Actor 与指标读取全部结束后才能清理 | verl 两段式 `tq.kv_clear`（[streaming_dataloader.py · L719–726](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/streaming_dataloader.py#L719-L726) · [trainer_base.py · L500–506](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/trainer_base.py#L500-L506)）<br>Miles `remove_rollout_data_refs`（[train_async.py · L121–133](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/train_async.py#L121-L133)） |
| 一题多采（GRPO `n` 条轨迹）只要子协程各自写进存储，下游看到轨迹就能直接采样 | 同一 `uid` 下的并发 session 必须全部 settle 后才能把组状态标为 `PROMPT_FINISHED`，否则会采走残缺组，或在淘汰清理后被慢兄弟协程写出孤儿脏行 | verl `_settle_session_tasks` 栅栏（[agent_loop_tq.py · L185–198](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/agent_loop_tq.py#L185-L198)） |

### 上下游衔接（接回 `#4/#14`，分清 `#6`、`#7`，交接 `#9/#19/#20`）

| 机制交接 | 交付给谁 / 从谁取数 | 下一步该去哪里查？ |
| :--- | :--- | :--- |
| **`#4 Server Mode` / `#14 自动化评估` → `#8 异步缓冲队列`** | 独立推理服务带回采样 `token_ids`、`logprobs` 与策略版本，经 Verifier / RM 算出 `reward` 后，整组写入 `DataBuffer` 或 `transfer_queue` | [Server Mode 专题](../server-mode-rollout/README.md) · [自动化评估专题](../automated-eval-and-judge/README.md) |
| **`#8 异步缓冲队列` ↔ `#6 全异步与 Staleness`** | 本篇只管槽位满时的反压与唤醒；取数时怎样按 `current_version` 计算 `lag`、超阈值走 `drop` 还是 `wait`，归 `#6` | [阅读清单 #6（全异步解耦与 Staleness 控流）](../../current-reading-list.md#reading-6) |
| **`#8 异步缓冲队列` ↔ `#7 长尾中断续跑`** | 已完成组进本篇缓冲层等组批；未完成慢任务被中断或淘汰回收时，保留半截前缀还是只把 `prompt_group` 塞回 `_retry_buffer` 重跑，归 `#7` | [阅读清单 #7（长尾中断续跑 Partial Rollout）](../../current-reading-list.md#reading-7) |
| **`#8 异步缓冲队列` → `#9 TIS` / `#19 R3` / `#20 采样重放`** | 列式存储或分片字典按需挂载 `rollout_is_weights`、`routed_experts` 与 `topk_log_probs` 等扩展列，供训练端对齐分布与路由 | [阅读清单 #9](../../current-reading-list.md#reading-9) · [阅读清单 #19](../../current-reading-list.md#reading-19) · [阅读清单 #20](../../current-reading-list.md#reading-20) |

<details>
<summary>展开看核心源码文件行号速查表与跨仓 PR 线索</summary>

| 仓库（固定提交） | 关键入口函数 | 源码文件与行号 |
| :--- | :--- | :--- |
| **Miles** `c8ccfc541a` | `DefaultDataBuffer.put` / `_take` / `_drop_stale` / `admits` | [fully_async_data_buffer.py:168-335](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/rollout/fully_async_data_buffer.py#L168-L335) |
| **Miles** `c8ccfc541a` | `FullyAsyncRolloutFn._worker_loop` / `_drain` | [fully_async_rollout.py:176-276](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/rollout/fully_async_rollout.py#L176-L276) |
| **Miles** `c8ccfc541a` | `RolloutExecutor.get` / `release` · `RayObjectStore` / `MooncakeObjectStore` | [rollout_executor.py:234-290](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/rollout_executor.py#L234-L290) · [object_store.py:146-235](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/object_store.py#L146-L235) |
| **Miles** `c8ccfc541a` | `process_rollout_data` / `remove_rollout_data_refs` / `train_async` | [data.py:311-384](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/data.py#L311-L384) · [train_async.py:121-134](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/train_async.py#L121-L134) |
| **verl** `4f35088dd0` | `tq_schema` 三层键协议 · `AgentLoopWorkerTQ._run_prompt` / `_agent_loop_postprocess` | [tq_schema.py:14-77](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/tq_schema.py#L14-L77) · [agent_loop_tq.py:113-280](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/agent_loop_tq.py#L113-L280) |
| **verl** `4f35088dd0` | `StreamingDataloader._sync_metadata_from_transfer_queue` / `_materialize_batch` / `_refill_to_watermark` | [streaming_dataloader.py:543-738](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/streaming_dataloader.py#L543-L738) · [streaming_dataloader.py:1141-1184](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/streaming_dataloader.py#L1141-L1184) |
| **verl** `4f35088dd0` | `PPOTrainer._fit` / `_step_once` / 按列计算与写回（`old_log_prob` / `ref` / `values` / `advantage`） | [trainer_base.py:500-514](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/trainer_base.py#L500-L514) · [trainer_base.py:612-663](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/trainer_base.py#L612-L663) · [trainer_base.py:1595-1879](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/trainer/ppo/v1/trainer_base.py#L1595-L1879) |
| **verl** `4f35088dd0` | `BatchData.chunk` · `tqbridge` / `_async_meta_to_realdata` / `_async_update_meta_with_output` | [protocol.py:1232-1283](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/protocol.py#L1232-L1283) · [transferqueue_utils.py:178-222](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/utils/misc/transferqueue_utils.py#L178-L222) · [transferqueue_utils.py:366-498](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/utils/misc/transferqueue_utils.py#L366-L498) |
| **Slime** `8ec3d9edd9` | `AsyncRolloutWorker._loop` / `_make_done_cb` / `_generate_rollout_async` · `BatchBuilder.split_by_dp` | [fully_async_rollout.py:97-337](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/rollout/fully_async_rollout.py#L97-L337) · [batch_builder.py:505-530](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/data/batch_builder.py#L505-L530) · [data.py:303-341](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/utils/data.py#L303-L341) |

跨仓 PR 线索索引（全量聚类见维度一 [PR 锚点页](../../snapshots/2026-12-04/anchors/transfer_queue_buffer.md)，矩阵覆盖见 [2026-12-04 扩散矩阵](../../snapshots/2026-12-04/runs/v1-baseline/comparison/05_diffusion_matrix.md)）：
- **1. `TransferQueue` 流式队列与列式共享存储（本篇双核主战场之一）**：`verl` [#3649](https://github.com/verl-project/verl/pull/3649) / [#5401](https://github.com/verl-project/verl/pull/5401) / [#6710](https://github.com/verl-project/verl/pull/6710) / [#8578](https://github.com/verl-project/verl/pull/8578) [OPEN] · `nemo-rl` [#2439](https://github.com/NVIDIA-NeMo/RL/pull/2439) / [#2448](https://github.com/NVIDIA-NeMo/RL/pull/2448) · `relax` [#286](https://github.com/redai-studio/Relax/pull/286) / [#814](https://github.com/redai-studio/Relax/pull/814)
- **2. `RDMA / NIXL` 高速数据面分片传输（显式留白 · 底层零拷贝原语对接 Domain 04）**：`relax` [#256](https://github.com/redai-studio/Relax/pull/256) · `nemo-rl` [#4539](https://github.com/NVIDIA-NeMo/RL/pull/4539)
- **3. `Rollout Buffer / DataBuffer` 反压唤醒与动态批交付（本篇双核主战场之二）**：`slime` [#86](https://github.com/THUDM/slime/pull/86) / [#87](https://github.com/THUDM/slime/pull/87) / [#110](https://github.com/THUDM/slime/pull/110) / [#328](https://github.com/THUDM/slime/pull/328) · `miles` [#3476](https://github.com/radixark/miles/pull/3476) / [#3575](https://github.com/radixark/miles/pull/3575) / [#5061](https://github.com/radixark/miles/pull/5061) [OPEN]
- **4. 队列承载 `R3 / TIS` 载荷与 `ReplayBuffer` 内存边界试错（显式留白 + 反证教训）**：`skyrl` [#145](https://github.com/skyrl-project/SkyRL/pull/145) / [#1273](https://github.com/skyrl-project/SkyRL/pull/1273) / [#1908](https://github.com/skyrl-project/SkyRL/pull/1908) / [#2235](https://github.com/skyrl-project/SkyRL/pull/2235)（分流至 `#9` / `#19`） · `prime-rl` [#1284](https://github.com/PrimeIntellect-ai/prime-rl/pull/1284) / [#2332](https://github.com/PrimeIntellect-ai/prime-rl/pull/2332) / [#2796](https://github.com/PrimeIntellect-ai/prime-rl/pull/2796) / [#2941](https://github.com/PrimeIntellect-ai/prime-rl/pull/2941) [全部 `CLOSED`]（反证教训：在主控进程内手搓带历史重查的有界经验回放池易引发多轮轨迹内存膨胀与跨步生命周期耦合，主流实现最终收敛为“轻量有界完成组缓冲 + `ObjectStore` 分片引用”或“独立列式 `transfer_queue` 按需读列与即训即清”）

</details>

**证据边界。** 本篇源码摘录、行号、调用链与机制对照均依据本机固定提交 Miles `c8ccfc541a95695edd2c9863e051357763064baa`、verl `4f35088dd0e9ff4b914a42db3f6b1ba05e07628e` 与 Slime `8ec3d9edd9d19ac08e989770dad502f9e3d4db89` 的静态源码核查（早期九仓固定版本快照保留在专题 `README.md` 底部折叠区供按仓回查）；显式留白的 RDMA / NIXL 数据面吞吐、Mooncake 节点故障切换实测以及队列所载 R3 / TIS / 采样支持集算法细节未在本篇展开。
