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

## 2026-12-09 · 按 `#3 / #5 / #12` 范本先行改写 `§0` 图一与图二

- 经用户确认，先行仅更新 [transfer-queue-mechanism.md](transfer-queue-mechanism.md#L7-L54) 的 `§0` 图一（补入 `capacity=64 → 淘汰 20 组剩 44 组` 具体数字与两个 `✘` 死锁坑）和图二（补入 `64×8×4096` 量级锚点与列式格子对比），`§1–§4` 暂未改动。状态保持 `draft` / `☐`。
- 随后应用户要求尝试按“竖线左侧纯 ASCII 泳道 + 原生列式表 + 移出 5 段 Python 代码到切口”对全篇做了实验性改写；用户对比后明确反馈“还是切换回原来的，我觉得原来的那个图好很多”。
- 已完整回退该次实验性改写：恢复 [transfer-queue-mechanism.md](transfer-queue-mechanism.md) 至仅更新 `§0` 图一与图二方框版的版本（保留原 `§1–§4` 完整调用图与源码），恢复 [README.md](README.md) 并移除临时新建的切口文件。状态保持 `draft` / `☐`。

### 理解追问 · 图一：`Condition.wait()` 挂起（落点 B）vs 派发前卡水位不发新题（落点 A）

- **用户表述与疑问**：理解异步并发 rollout 不限流会撑爆训练侧内存，也记得 `Condition.wait()` 大概是满仓时生产端挂起；但不清楚 `Condition.wait()` 到底是“生产端挂起”还是“暂时不发送”，以及这两种结构实际长什么样。
- **核心区分（对照本地固定提交 Miles `fully_async_rollout.py:176-193` 与 Slime `fully_async_rollout.py:202-223`）**：
  - **落点 B（Miles）= 入队口协程挂起**：`_worker_loop` 在单循环里 `发新题 → 等题完 → await self._output.put()`；满 64 组时停在 `await self._cond.wait()` 让出事件循环（回不到循环顶部，顺带停发新题），消费端可照常进来取批或淘汰并 `notify_all()` 唤醒。
  - **落点 A（Slime）= 发题前卡水位暂停派发**：任务完成通过同步 `done_callback` 塞进队列，同步回调不能 `await`，若用阻塞有界 `queue.Queue.put()` 会冻死整个事件循环；因此 `output_queue` 故意无界不拦入队，改由 `_loop` 在 `output_queue.qsize() < max_concurrent` 处卡水位“暂时不发新题”。
- **经用户确认落盘**：将 [transfer-queue-mechanism.md](transfer-queue-mechanism.md#L11-L78) 的**图一**替换为「落点 A（发题口卡水位）vs 落点 B（入队口 `while True` + `await Condition.wait()`）」上下对照组合图，并在图一下方补入默认折叠的 `<details>` 30 秒 `asyncio.Condition`（`wait` / `notify_all` / 协程挂起 vs 线程阻塞）速查小教学；图二、图三与 `§1–§4` 保持不动。状态维持 `draft` / `☐`。
- **用户复述与轻校准**：
  - 用户表述（语音转写）：进临界区先拿 `condition` 锁；超上限就 `wait` 交出锁和事件循环；消费端 `len >= 64` 就 `break` 取走并唤醒等待方，总之不能写出死锁。
  - 校准两点：① 消费端喊 `notify_all()` 有**两处**，不只是 `break` 取走 64 组之后，`_drop_stale` 淘汰 20 组剩 44 组（没能 `break`、自己马上要 `wait()`）之前也必须先 `notify_all()`，否则双边睡死；② `Condition` 的唤醒方法是 `notify_all()`（`set()` 是 `Event` 的方法）。图一已基本过关，待继续看图二及后续章节。

### 理解追问 · 图二：跨进程传的是“样本答卷”还是“模型权重”，路线 A 与 B 到底传什么？

- **用户疑问**：不清楚按 DP 切分传的是 token 还是 model 本身，也不清楚路线 A 与路线 B 各自传什么，询问有无更好解法及更直观图示。
- **澄清与更新**：明确此处传的是 64 组训练样本答卷（非模型权重），DP=8 下每张卡只算 `1/8` 份答卷；路线 A/B 的 RPC 都只传极轻句柄（`StoreObjectRef[dp_rank]` 横切整行拉 vs `KVBatchMeta` 外部列式表按列拉+原位补列），物理层进一步优化是换 RDMA / NIXL 零拷贝底座（归 Domain 04）。经用户确认，已将 [transfer-queue-mechanism.md](transfer-queue-mechanism.md#L79-L120) 的**图二**替换为“二维样本答卷大表 + 路线 A / 路线 B”版本，状态维持 `draft` / `☐`。
- **用户追问与核心打通**：
  - 用户准确指出“算 Advantage 时应该还是需要 `old_log_probs` / `rm_scores` / `loss_mask`”，疑惑路线 B 究竟少搬了什么，以及 Rollout 传给训练端的具体内容是 input 还是 output。
  - 澄清两点：① Rollout 传给 Training 的是整条轨迹样本（`input_ids` 同时拼着题目 prompt 和模型回答 output 的 token，外加 `loss_mask`、`rm_scores`、`old_log_probs`）；② 算 Advantage 确实要拉 `rm_scores / mask / old_log_probs` 这些轻数字列，路线 B 真正省掉的是**单机 Driver 主控进程在过滤（DAPO）和算 Advantage（纯数学公式、不跑神经网络）时，根本不必把最重的 `input_ids`（以及多模态图像/视频）拉进主控内存**——最重的列直接留到最后一步由 8 张 GPU 各自并行拉取自己的 `1/8` 份。
- **用户进阶洞见与确认**：
  - 用户自主推导出两点关键认知：① **路线 A 与路线 B 可以叠加**（`verl` 路线 B 在 Driver 竖切按列读之后，派发给 8 张 GPU 时同样通过 `BatchData.chunk` 按 DP 横切，即 `路线 B = 横切 + 竖切`）；② **DAPO 过滤与 Driver 算 Advantage 拉哪些列取决于所选 RL 算法**（GRPO/DAPO 无 Critic 只需组内 `rm_scores` + `loss_mask`，经典 PPO 需补拉 `values` / KL 项，但无论哪种算法算 Advantage 都不跑模型前向、都不需要搬 `input_ids`，因此列式接口 `select_fields` 能解耦具体 RL 算法与数据底座）。状态仍维持 `draft` / `☐`（待用户确认是否收口勾选）。
- **用户总结与精修**：
  - 用户表述：TransferQueue 在传输时不一次性打包传出所有组，而是把每一份行和对应内容分别传出。
  - 精修锚点：准确说法是**样本大表存共享库（ObjectStore / TransferQueue），RPC 压根不传大数据、只传极轻句柄（`StoreObjectRef` / `KVBatchMeta`）**；由各阶段按列、各 DP 卡按行各自按需直拉，最后全阶段用完再清理。状态保持 `draft` / `☐`。
- **文档收束定位（经用户确认）**：讨论明确 `#8` 三家实现本质解决同一套问题、`§0` 已承载核心原理，故不再重写 `§1–§3`；在 [transfer-queue-mechanism.md](transfer-queue-mechanism.md#L5-L19) 顶部补入无表格版「🧠 脑内常驻口袋卡（4 个核心卡点 + 4 条排障指向 + 不用背清单）」，并在 `§0` 图三下方（`§1` 之前）补入“不读源码时的 3 条框架落地补充”与“按框架查字典区”分工提示。
- **用户确认收口（`☑ 已读`）**：用户总结“TransferQueue 就是为了防止打爆内存和网卡，在需要传输的内容上做一系列减负”，并明确确认勾上 `☑ 已读`。已同步更新 [current-reading-list.md](../../current-reading-list.md#reading-8) 与 [README.md](README.md)（写作状态仍保持 `draft` 与已读状态解耦）。
