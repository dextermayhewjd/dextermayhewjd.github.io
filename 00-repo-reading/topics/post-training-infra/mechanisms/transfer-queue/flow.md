# 独立异步缓冲队列（TransferQueue / ReplayBuffer）· 阅读交流记录

[专题导航](README.md) · [机制主文](transfer-queue-mechanism.md) · [上层决策日志](../../flow.md)

## 2026-12-08 · 按阶段 2 轻量单篇范式（`#14 v6` / `#4 Server Mode`）从头重写导航与机制主文

**用户**

> 我在想的是，我们是否先需要开启多个 agent，批量将这里的阶段二全部按照目前的这个自动化评估（而非 ripple and observability trace）的部分延展下去批量读完？
> 我觉得合适，那么现在就并行派出 Agent A 到 D 吧。
> 你打算具体做什么？然后我觉得，新建五个机制，不是每个单独建立了吗？我觉得应该是每个单独建立吧，对吧？还说其中有一个已经目前建立过了，但我觉得那个 transfer queue 主要我自己其实也没有看。其实你可以再从头完整写一遍，觉得也没有什么问题。

**分诊与重写边界记录**

- 按用户明确指示，将阶段 2 的 `07. #8 独立异步缓冲队列（TransferQueue / ReplayBuffer）`（`transfer_queue_buffer`）导航与机制主文按 `#14 v6` / `#4 Server Mode` 的单篇轻量精读范式从头完整重写；同时不破坏既有 `implementations/*.md`（4 篇）与 `reports/*.md`（9 篇）历史采证资产，统一收拢至 `README.md` 底部折叠块供按仓回查。
- 对齐 `anchors/transfer_queue_buffer.md` 4 个工程子方向完成三层分诊，并与相邻 `#6` / `#7` 做零重叠切分：
  - **双核主战场**：子方向 3（`Miles` 有界 `DefaultDataBuffer` 的 `asyncio.Condition` 满队挂起、取批与淘汰双路 `notify_all()` 唤醒及 `ObjectStore` DP 分片引用交付释放，附 `Slime` 同步回调下无界 `output_queue` + 派发前 `qsize` 闸门轻对照）+ 子方向 1（`verl` V1 外部列式 `transfer_queue` 三层键栅栏、`KVBatchMeta` 跨进程窄列读取/原位补列与选组/步末两段式 `tq.kv_clear`）；
  - **与 `#6` / `#7` 边界切分**：本篇只讲空间反压、唤醒位置与跨进程按分片/按列搬运；样本 `lag` 算不算太旧及 `drop / wait` 阈值策略交接 `#6`，未完成慢任务中断后领回前缀还是 `prompt_group` 交接 `#7`；
  - **显式留白**：子方向 2（RDMA / NIXL 高速数据面零拷贝原语对接 Domain 04）与子方向 4（队列所载 TIS / R3 / 采样支持集列分流至 `#9` / `#19` / `#20`，并在折叠区提炼 `prime-rl #1284/#2332/#2796/#2941` 四条 `CLOSED` ReplayBuffer PR 的内存膨胀反证）。
- 本机固定 commit 源码重核（修正早期 `verl 1d367a4f459a` 已演进的模块位置）：
  - **Miles** `c8ccfc541a95695edd2c9863e051357763064baa`（`fully_async_data_buffer.py`、`fully_async_rollout.py`、`rollout_executor.py`、`utils/data.py`、`utils/object_store.py`、`train_async.py`）；
  - **verl** `4f35088dd0e9ff4b914a42db3f6b1ba05e07628e`（原 `replay_buffer.py` 已整合进 `verl/trainer/ppo/v1/streaming_dataloader.py` 与 `tq_schema.py`，桥接层位于 `verl/utils/misc/transferqueue_utils.py`）；
  - **Slime** `8ec3d9edd9d19ac08e989770dad502f9e3d4db89`（`fully_async_rollout.py`、`batch_builder.py`、`utils/data.py`）。
- 当前状态：保持 `draft` 与阅读清单 `☐` 未读，待用户审阅图稿、交互带读与闭卷验收。
