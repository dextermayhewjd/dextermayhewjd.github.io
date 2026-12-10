# 独立异步缓冲队列（TransferQueue / ReplayBuffer）· 阅读导航

[机制主文（草稿）](transfer-queue-mechanism.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/transfer_queue_buffer.md) · [阅读记录](flow.md) · [扩散矩阵底座](../../snapshots/2026-12-04/runs/v1-baseline/comparison/05_diffusion_matrix.md) · [L1 白板卡](../../primers/d02-3-transfer-queue.md) · [返回机制对照](../README.md) · [Domain 02 第 3 项](../../README.md#mechanism-transfer_queue_buffer) · [阅读清单 #8](../../current-reading-list.md#reading-8)

**核心问题。** Rollout 按 prompt group 零散完成轨迹，而训练端按全局大 batch 跨多进程（多个 DP rank 以及 Actor / Critic / Ref 等角色）消费样本。当两边速率不匹配且轨迹张量庞大时：缓冲区写满了，上游究竟在“入队时”还是“派发新题前”等待，消费或淘汰后由谁唤醒谁（防死锁与事件循环冻结）？跨进程送往训练端的是整包 Tensor、按 DP 切好的对象存储引用，还是轻量行键 `KVBatchMeta` 按列拉取？同一批样本被多个训练阶段依次读完后，又在哪个确切时刻释放内存？

**三条硬不变量。**

1. **有界反压与成对唤醒（防 OOM、死锁与事件循环冻结）**：缓冲积压必须受容量或水位约束；绝不能在事件循环线程的同步完成回调里对有界同步队列做阻塞 `put`，且入队挂起后不仅正常取批要唤醒生产者，淘汰陈旧组腾出槽位时也必须唤醒。
2. **控制面选组与数据面大张量搬运解耦（防跨进程全量拷贝）**：选组与过滤只扫轻量元数据或单列指标；跨进程要么把样本按 DP 分片存入 `ObjectStore` 传引用（`StoreObjectRef`），要么存入列式 `transfer_queue` 传行键（`KVBatchMeta`）由各组件按 `select_fields` 窄列读取并原位补列。
3. **选组摘牌与末位消费者回收分离（防重复采样与早删报错）**：样本一旦被某轮训练选中，必须立即摘除候选标记防重采；但底层对象引用或轨迹行，必须等 Critic、Actor 与指标采集等最后一个消费者全部读完后再清理。

**观察点。** 沿含 `task-42` 的已完成 prompt group（共 `n=8` 条轨迹，已在 `#6` 确认版本未超限）进入缓冲层等待组批消费看三件事：`Miles` 怎样在 `DefaultDataBuffer` 上用 `asyncio.Condition` 实现满队挂起、取批与淘汰双路 `notify_all` 唤醒，再经 `RolloutExecutor` 旁路写入 `ObjectStore` 交付 DP 分片引用并在步末释放；`verl` 怎样把三层键写入外部列式 `transfer_queue`，在选组时先清 prompt/session 标记键返回轻量 `KVBatchMeta`，让各阶段按列读写并在步末清轨迹键；以及 `Slime` 本地 `AsyncRolloutWorker` 为何故意把 `output_queue` 设成无界，转而在提交新任务前用 `qsize` 闸门施加反压。

**停止位置。** 追到能按图四与图五的步骤讲清：满队时生产方停在哪一行、谁唤醒它、训练 rank 跨进程拿到的是 `StoreObjectRef` 还是 `KVBatchMeta`、以及选组摘牌与底层数据释放为何分两次执行。样本 `lag=3` 算不算太旧交接 [#6 全异步解耦与 Staleness 控流](../../current-reading-list.md#reading-6)，未完成慢任务中断后领回前缀还是原始 prompt 交接 [#7 长尾中断续跑](../../current-reading-list.md#reading-7)。

## 今天从哪里读？

| 带着什么问题进来 | 主入口 | 里面有什么 |
| :--- | :--- | :--- |
| **精读空间反压、唤醒闭环与跨进程按分片/按列取数（推荐起点）** | [机制主文：完成组满了谁在哪一步等，跨进程训练怎样按分片或按列取数？](transfer-queue-mechanism.md) | §0 开篇三图（两种反压落点 + 按分片引用 vs 按列 `KVBatchMeta` + 三框架分工表） · §1 Miles 有界 `DefaultDataBuffer` 正常路径（步骤 ①–⑥）与阻塞/异常出口表 · §2 `verl` 列式 `transfer_queue` 按列补列与两段式 `kv_clear` · §3 `Slime` 提交前闸门反压轻对照 |
| **以后拿日志或 PR 做代码级对照（供 agent 查找）** | [主文 §4 代码核对清单](transfer-queue-mechanism.md#code-check) | 四条白板错觉各自要记住的一句话，以及遇到时去哪个函数、字段、行号查 |
| **先扫九仓 PR 聚类与扩散底座** | [PR 锚点页（4 方向聚类）](../../snapshots/2026-12-04/anchors/transfer_queue_buffer.md) · [2026-12-04 扩散矩阵](../../snapshots/2026-12-04/runs/v1-baseline/comparison/05_diffusion_matrix.md) | 流式队列与列式共享存储、RDMA/NIXL 高速数据面、Rollout Buffer 反压消费、队列承载 R3/TIS 与 ReplayBuffer 试错 |

## 已核对的固定版本证据

| 锚点仓库 | 源码版本 | 角色定位 | 本篇核对的核心实现 |
| :--- | :--- | :--- | :--- |
| **Miles** | [c8ccfc541a](https://github.com/radixark/miles/tree/c8ccfc541a95695edd2c9863e051357763064baa) | 有界 `DataBuffer` + `ObjectStore` 分片引用主锚点 | `DefaultDataBuffer.put` 满队 `self._cond.wait()`；`_take` 取组与 `_drop_stale` 淘汰双路 `notify_all()`；`RolloutExecutor.get` 经 `asyncio.to_thread(store.put)` 产 DP 分片引用；`train_async` 步末 `remove_rollout_data_refs` |
| **verl** | [4f35088dd0](https://github.com/verl-project/verl/tree/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e) | 外部列式 `transfer_queue` + `KVBatchMeta` 主锚点 | `AgentLoopWorkerTQ` 写三层键与轨迹列并在全组落定后标 `finished`；`StreamingDataloader._materialize_batch` 先清 prompt/session 键返回 `KVBatchMeta`；Driver `select_fields` 与 Worker `@tqbridge` 按列读写；`PPOTrainer._fit` 步末清轨迹键 |
| **Slime** | [8ec3d9edd9](https://github.com/THUDM/slime/tree/8ec3d9edd9d19ac08e989770dad502f9e3d4db89) | 提交前闸门反压 + DP 分片 `ray.put` 轻量对照 | `AsyncRolloutWorker` 同步 `done_callback` 写无界 `output_queue` 防冻死事件循环，由 `_loop` 的 `output_queue.qsize() < max_concurrent` 在接纳新题前限流；`BatchBuilder.split_by_dp` 按 rank 交付 `Box(ray.put)` |

> **分诊与轻量边界**：本专题遵循「横向机制 4 步轻量 Workflow」，聚焦 **PR 锚点页子方向 3（Rollout Buffer / DataBuffer 有界反压、唤醒与 DP 分片引用交付）+ 子方向 1（外部 `transfer_queue` 列式共享存储、按需读列/补列与两段式清理）** 双核主战场，以 `Miles + verl` 双主锚点并附 `Slime` 轻对照重写核心导读与主文。其余方向与相邻机制显式切分如下：
>
> - **与 `#6` / `#7` 的零重叠切分**：本篇只讲“空间反压、唤醒位置与跨进程按列/按分片搬运”；样本 `lag` 阈值判定与 `drop / wait` 陈旧度策略归 [#6 全异步解耦与 Staleness 控流](../../current-reading-list.md#reading-6)，未完成慢任务主动中断后保存前缀还是回收 `prompt_group` 归 [#7 长尾中断续跑](../../current-reading-list.md#reading-7)。
> - **子方向 2（RDMA / NIXL 高速数据面分片传输）**：本篇仅核对到 `ObjectStore`（Ray / Mooncake）与 `transfer_queue` 的读写释放边界；底层 RDMA / NIXL 零拷贝传输原语与权重同步共用，归 Domain 04 [NIXL / CUDA IPC 锚点](../../snapshots/2026-12-04/anchors/nixl_ipc_p2p_weight_sync.md) 及 [#21 增量权重同步](../delta-weight-sync/README.md) 延伸线。
> - **子方向 4（队列承载 R3 / TIS 载荷与历史 ReplayBuffer 试错）**：随队列传递的 TIS 权重、R3 `routed_experts` 与采样支持集分别归 [#9 训推分布对齐](../../current-reading-list.md#reading-9)、[#19 MoE 路由重放](../../current-reading-list.md#reading-19) 与 [#20 采样支持集重放](../../current-reading-list.md#reading-20)；`prime-rl` 四条未合入 `CLOSED` ReplayBuffer PR（`#1284/#2332/#2796/#2941`）仅在主文末尾折叠区提炼一条边界反证。
>
> 当前文档写作状态仍为 `draft`；个人阅读记录已于 2026-12-09 经顶部口袋卡 + `§0`（含 3 条框架落地补充）带读确认勾为 `☑ 已读`（`§1–§3` 留作按框架查字典区）。

<details>
<summary>展开查看历史四类局部实现与九仓固定版本采证报告（供按仓回查，首读无需点开）</summary>

- **历史四类局部实现对照**：[完成组怎样等待组批](implementations/completed-group-buffering.md) · [训练组件怎样按行键、meta 和字段读取](implementations/partitioned-sample-storage.md) · [生产端整批发布，还是按训练 rank 切分](implementations/training-shard-transfer.md) · [任务中断后，怎样接续或重新生成](implementations/task-leases-and-retry.md)
- **九仓早期固定版本采证报告**：[verl](reports/verl.md) · [Slime](reports/slime.md) · [Miles](reports/miles.md) · [Relax](reports/relax.md) · [NeMo-RL](reports/nemo-rl.md) · [ROLL](reports/roll.md) · [SkyRL](reports/skyrl.md) · [AReaL](reports/areal.md) · [Prime-RL](reports/prime-rl.md)

</details>
