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
