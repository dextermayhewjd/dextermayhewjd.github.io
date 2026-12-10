# Straggler 诊断与弹性容错恢复 · 阅读交流记录

[专题导航](README.md) · [机制主文](straggler-fault-tolerance-mechanism.md) · [上层决策日志](../../flow.md)

## 2026-12-08 · 阶段 2 收束机制分诊确认与落地 `#14 v6` 范式 3 文件草稿

**分诊与立项边界记录**

- 作为阶段 2 批量异步主干的收官篇（`10. #12 Straggler 诊断与弹性容错恢复`，`concept_id: straggler_fault_tolerance`），沿用刚通过验收的 `#4 Server Mode` 与 `#14 自动化评估（v6）` 3 文件轻量范式独立建夹，不预建 `implementations/` 与 `reports/`。
- 严格对齐 `anchors/straggler_fault_tolerance.md` 全部 3 个工程子方向完成三层分诊（经用户确认）：
  - **核心主战场（双核联动：诊断归因 → 隔离自愈）**：**子方向 3（Per-Rank Straggler 低开销剖析与慢卡归因）** + **子方向 1（Rollout 推理引擎探活防抖、Router 摘除、按 Pool 局部重建与权重同步栅栏隔离）**；
  - **地基 / 默认层（前提简写）**：`--use-fault-tolerance` 参数直读（`relax #828/#829`、`miles #3476`）、SGLang `/health_generate` 探针端点，以及 **子方向 2 中的周期性保底 Checkpoint 留存（`nemo-rl #3157` `ft_save_period`）与 OOM 现场快照（`verl #7770`）**（作为局部隔离兜不住时的全局重启退路）；
  - **外溢前沿 / 历史试错层（显式留白）**：**子方向 2 中的 Trainer 重启保留在线推理服务（`slime #2444`、`miles #2647/#2893`）与亚秒级动态 NCCL re-rendezvous（`verl #7910 [OPEN]` / `#8492 [CLOSED]`）**，以及子方向 1/3 中尚在 `[OPEN]` 的跨仓方案（`verl #8856`、`skyrl #2835`、`nemo-rl #3187/#3944`、`relax #378/#423` 外部平台上报）；折叠区保留 `miles #2497`（EvalFleet 撤除原生 FT 改走 `#14` `EvalSkip`）一条架构反证。
- 本轮产出（严格限定本目录 3 文件，共享外层索引由主代理统一同步）：
  - 新建 [README.md](README.md)：核心问题、三条硬不变量、观察点、停止位置、固定版本证据表（`Relax` `135f5db249` + `Miles` `c8ccfc541a` 双主锚点，附 `Slime` `8ec3d9edd9` 轻对照）与分诊留白边界；
  - 新建 [straggler-fault-tolerance-mechanism.md](straggler-fault-tolerance-mechanism.md)（v1 草稿）：沿含 `task-42` 的 `v10 → v11` 批次贯通 `§0` 开篇三图（慢点 4 路分流 + DP 快慢倒挂与 `PendingWeights` 栅栏时间轴 + 框架三列坐标表）→ `§1` `Relax` 短超时 Gloo 收集与 5 类慢因剥离（步骤 `①–②`）→ `§2` `Miles` `ActiveAndEpoch` 防抖探活、按 `inference_engine` 池自愈与准入栅栏（步骤 `③–⑤`）→ `§3` `Miles` `v11` 换权跨 rank 共识隔离与失败出口表（步骤 `⑥`）→ `§4` 代码核对清单（`#code-check`）与上下游职责衔接；
  - 新建本记录 [flow.md](flow.md)。
- 当前状态：`draft`，待用户审阅开篇图稿、交互带读与闭卷验收。


## 2026-12-08 · 扶正首发仓 `Slime` 演进主线并补入 `verl` 慢副本避让与无同步 OOM 快照辅助对照

- 按用户对齐 `Slime / verl` 的要求，将 `Slime`（`8ec3d9edd9` `RolloutHealthMonitor._check_lock` 与外部缓存 `engine_urls` 摘路由置空槽位）直接串入 `§2` 正文主线，并在 `§3` 补入 `verl`（`4f35088dd0`）已合入的 `least-inflight / _rejecting` 慢副本避让重路由与 `#7770` `synchronize=False` OOM 多步显存快照（同时标明实例级在线容错 `#8856` 与动态 NCCL `#7910` 仍在 `OPEN`）。状态保持 `draft` / `☐`。


## 2026-12-09 · 带读起步与重构图一（按真实执行循环分流 + 独立 4 行交接表）

- 用户进入 `#12` 精读起步阶段，反馈初次阅读图一时对 `Router 队列`、推理侧与训练侧整体流向尚不熟悉，且单图同时塞入流程、判据与专题编号反而不易理解原理。
- 讨论核对真实请求流向：单道题（`task-42`）在 `v10` 批次内循环执行 `发给 Router 排队 → 推理机 cell-2 生成回复 → 拿代码去沙箱容器跑测试 → 回 Router 下一轮`，整批交卷攒齐样本后才送进训练卡集群算梯度并更新到 `v11`。
- 经用户确认，按“图管原理与现象对比、图下 4 行表管详细判据与跨专题跳转”重构 [straggler-fault-tolerance-mechanism.md](straggler-fault-tolerance-mechanism.md#L11-L36) 中的图一（保留现象对比、去掉左边框跳号数字、不新增图）。
- 围绕原图二展开带读时，用户追问了三处核心机制：`bwd` 的定义与在训练步中的位置、Relax 如何通过接管 Megatron 计时器打点采集 `bwd` / `dp_grad_sync`、以及为何能排除 GPU 真慢而锁死为主机 CPU 迟到（`fwd` 正常 + `bwd+sync` 异常偏短的两步排除法，并纠正了“等 sync 最久的是受害者而非真凶”的反直觉点）。
- 经用户确认，留在 `§0 机制简单介绍` 内将原图二拆为两张独立原理图（图二：`0s–12s` 训练侧 GPU 真慢 vs CPU 迟到；图三：推理侧 `cell-2'` 与 `StatePendingWeights` 栅栏），原图三/四/五顺延为图四/五/六，并同步更新 [README.md](README.md#L21)。
- 用户进一步反馈原主文 `§1–§3` 粘贴了过多代码与关键实现细节、反而看不清“机制怎样解决问题”，提出对齐 [repro-and-observability-trace](../repro-and-observability-trace/README.md) 的两层拆分范式。经用户确认完成重构：
  - **第 1 层主文**（[straggler-fault-tolerance-mechanism.md](straggler-fault-tolerance-mechanism.md)）：移走 `§1–§3` 主干里的全部 Python 代码块，每节改为“朴素做法为何翻车 → 首读三件事 + 机制图（补齐 §3 图七） → 按编号讲清机制与演进对照”，并在各节末尾导流到源码切口；
  - **第 2 层源码切口**（`implementations/` 内部生长 2 篇，不动外层 1:1 目录）：新建 [per-rank-straggler-attribution.md](implementations/per-rank-straggler-attribution.md) 与 [rollout-isolation-and-weight-barrier.md](implementations/rollout-isolation-and-weight-barrier.md)，全部源码均按本地固定提交核对（Relax `135f5db249`、Slime `8ec3d9edd9`、Miles `c8ccfc541a`、verl `4f35088dd0`）；
  - 同步更新 [README.md](README.md) 的两层阅读入口与分诊边界说明。
- 随后围绕 `§1 Relax` 展开整节终端画图带读，经用户确认，保留前两个“朴素想法”引导与切口一导流，将原单张图五与重复对照表替换为 **三幕图（图五-1 记账与短超时 NaN 交卷 → 图五-2 同工种留一法 5 类决策树 → 图五-3 连中 3 窗告警与自关闭保险丝）**，不改动下游图六/图七编号。
- 接着按同样方式将 `§2 Slime → Miles` 与 `§3 Miles 换权结算` 在终端拆幕展示并经用户确认落盘：`§2` 替换为 **图六-1（epoch 代次锁防误杀）/ 图六-2（仅扫推理池与外存地址先摘后杀）/ 图六-3（`StatePendingWeights` 准入栅栏）**，`§3` 替换为 **图七-1（跨全训练 rank 对齐坏名单防死锁）/ 图七-2（`workers_hash` 快照锁双线结算与全军覆没退路）**。
- 用户随后用自己的话完整复述了图六第二、三幕（核对 `workers_hash` 变化 → 外存旧地址先摘 Router 再销毁旧机 → 新机初始化后按是否在线 RL 停在 `StatePendingWeights` 零流量挡门 → `v10` 由健康机跑完）；校准两处细节：① 换掉的是推理机实例 `cell-2 → cell-2'` 而非 Router 本身，② 开门放行是在 `cell-2'` 收齐 `v11` 新权重后的 `end_update_weights` 结算点。经用户确认，进一步将主文 **图六-3** 升级为竖向状态机闭环图（压缩宽度防折行），并将 `needs_offload` 显存恢复、单启动探针在飞与冻结模型瞬时经过 `PendingWeights` 等源码细节补入 [切口二 §3.2](implementations/rollout-isolation-and-weight-barrier.md)。
- 随后按同款三列竖向流图重绘 **图七-1**（换权前拍快照 + 跨全训练 rank `all_gather_object` 对齐坏名单防死锁）与 **图七-2**（`end_update_weights` 核对 `workers_hash` 防误杀并发新机 + 摘坏放新双线结算 + 全军覆没回退 Checkpoint），经用户确认落盘。
- 复核三处源码细节并精准修正：① `图五-3` 与 [切口一 §2.2](implementations/per-rank-straggler-attribution.md) 修正为“任意卡超 `HealthConfig` 阈值（近 10 窗错 3 次或连降级 3 窗）把 `HEALTH_DISABLE` 随本卡小账 `health` 字段一起 `all_gather` 传出，全员在同一窗口齐步关闭”；② `图六-3` 将冻结模型分支的“直接进 `StateServing`”微调为“随即进 `StateServing`”（瞬时经过 `StatePendingWeights` 的代码细节保留在切口二）。
- **第 1 轮闭卷 3 问记录**：
  - **已掌握**：① 训练侧 `3s` 的 rank 2 反而是真凶（别人都在陪等它）；② 推理侧探活带 `epoch`、卸载/换权切代次后跨代探针丢弃防误杀、同代次失败才算真故障；
  - **需补齐 / 校准的 3 处**：① 区分 GPU 慢与 CPU 迟到漏查 `fwd`；② 漏答新机器不能立刻接单的原因（手里是 `v0` 旧底模，会污染 `v10` 批次）；③ 换权题两处混在一起——不能单卡跳过是因为会引发**多卡集合死锁**（需全员 `all_gather` 对齐坏名单），核对 `workers_hash` 快照是为了**防误杀换权中途并发换出的新机器**（与“外存地址防死机摘不到路由”不是同一件事）。
- 当前状态：用户确认补齐上述 3 处后已掌握主干机制，明确两篇 `implementations/` 源码切口作为按需查阅字典即可；已于 2026-12-09 在 [current-reading-list.md](../../current-reading-list.md#reading-12) 将 `#12` 标为 `☑ 已读`，专题文档状态保持 `draft`。
- 补充：经用户确认，在 [straggler-fault-tolerance-mechanism.md](straggler-fault-tolerance-mechanism.md#L5-L21) `§0` 之上补入同款「脑内常驻口袋卡」（3 条红线 + 4 行故障地图 + 不用背边界），供复习与排障一屏速查。
