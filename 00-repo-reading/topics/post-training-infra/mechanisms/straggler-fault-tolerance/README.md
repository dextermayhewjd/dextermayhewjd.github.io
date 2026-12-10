# Straggler 诊断与弹性容错恢复 · 阅读导航

[机制主文（草稿）](straggler-fault-tolerance-mechanism.md) · [切口一：训练慢卡归因源码](implementations/per-rank-straggler-attribution.md) · [切口二：推理自愈与换权栅栏源码](implementations/rollout-isolation-and-weight-barrier.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/straggler_fault_tolerance.md) · [阅读记录](flow.md) · [跨框架检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [L1 白板卡](../../primers/d07-1-straggler-fault-tolerance.md) · [返回机制对照](../README.md) · [Domain 07 第 1 项](../../README.md#mechanism-straggler_fault_tolerance) · [阅读清单 #12](../../current-reading-list.md#reading-12)

**核心问题。** 千卡级异步 Agent RL 运行到策略 `v10` 时，包含 `task-42` 的整批实验耗时突然飙升，或某台推理实例卡死失联：系统怎样在集合通信与路由“全员陪等”的表象下，依据时间线与每 rank 分段指标分清“慢在排队、单题/沙箱、推理实例失联还是训练卡拖后腿”，再由控制面将坏推理实例从 Router 摘除、按池局部重建并守住权重同步栅栏，避免一台坏节点拖垮整场千卡实验？

**三条硬不变量。**

1. 陪等不等于真凶，观测绝不反噬主干：必须在同计算等价组内拆开“设备真慢、数据不均、主机迟到与上游陪等”；剖析汇总走独立短超时通信组，丢事件或异常只标 `uncertain` 或自关闭，绝不中断训练。
2. 未对齐权重的新实例绝不接单：故障推理实例必须先从 Router 摘除再销毁重建；替换实例通过启动探针后必须挡在 `StatePendingWeights` 栅栏外，收齐最新策略权重前严禁挂入在线流量。
3. 探活与换权代次互斥、跨 Rank 故障共识：Offload 与权重更新窗口须带代次（Epoch）暂停探活并丢弃跨代在途探针防误杀；换权中途单实例失联时，全体训练 rank 须对齐同一份 `failed_cell_ids` 协同跳过并按 `workers_hash` 代次锁摘除，仅在目标全军覆没时才回退保底 Checkpoint。

**观察点。** 沿阶段 2 收束微案例（含 `task-42` 的 `v10` 批次耗时骤增、随后推理 `cell-2` 失联并推进到 `v11` 换权）看上下半场两件事：上半场看 `Relax`（9 仓唯一合入在线集合通信慢卡剖析器）怎样通过独立短超时 Gloo 组收集每步分段耗时、用同 PP Stage 留一法中位数拆出 5 类慢因并落盘 `timeline_step_10.json`；下半场顺着首发仓 `Slime`（`RolloutHealthMonitor._check_lock` Offload 锁 + 外部存 `engine_urls` 摘路由置空槽位）到同源仓 `Miles` 的演进，看 `SimpleHealthChecker` 代次防抖、按 `inference_engine` 池局部重建、`StatePendingWeights` 准入栅栏与 `v11` 换权跨全训练 rank 对齐摘除，最后辅以 `verl` 已合入的 `least-inflight` 慢副本避让与 `#7770` 无同步 OOM 多步显存快照。

**停止位置。** 追到能按主文步骤 `①–⑥` 讲清：5 类慢卡判定信号各自看哪项对比、`probe_discarded` 挡住哪类误杀、替换实例停在哪个状态等权重，以及换权中途坏实例怎样跨 rank 对齐摘除。容器创建限流与回收已在 [沙箱编排与排障](../sandbox-orchestration-governance/README.md) 读过，单请求远端取消见 [Server Mode 专题](../server-mode-rollout/README.md)，单样本跨协程留证见 [Trace 与复现专题](../repro-and-observability-trace/README.md)，掉线节点上的单条在途轨迹前缀恢复见 [阅读清单 #17](../../current-reading-list.md#reading-17)，Pod 驱逐与节点生命周期见 [Kubernetes 专题](../../../../repositories/kubernetes/README.md)。

## 今天从哪里读？

| 带着什么问题进来 | 主入口 | 里面有什么 |
| :--- | :--- | :--- |
| **精读慢点四路分流、慢卡归因与推理自愈栅栏（第 1 层概览 · 推荐起点）** | [机制主文：一批实验突然变慢或卡死，怎样揪出真凶而不拖垮全局？](straggler-fault-tolerance-mechanism.md) | §0 开篇四图（真实执行循环四路分流 + 训练侧快慢倒挂 `0s–12s` 对照 + 推理侧 `PendingWeights` 栅栏 + 四仓分工坐标） · §1 `Relax` 慢卡剖析机制（图五） · §2 `Slime → Miles` 探活防误杀与准入栅栏机制（图六） · §3 `Miles` 换权跨 rank 共识结算（图七）与 `verl` 辅助对照 · §4 代码核对清单 |
| **定点打穿源码切口（第 2 层实感 · 源码与跨仓实现对照）** | [切口一：训练侧慢卡归因](implementations/per-rank-straggler-attribution.md) · [切口二：推理自愈与换权栅栏](implementations/rollout-isolation-and-weight-barrier.md) | 切口一：`Relax` Megatron 计时器接管、短超时 Gloo 组 `NaN` 占位、`detector.py` 留一法源码与 `verl #7770` 无同步 OOM 快照；切口二：`Slime` 锁防抖与外存路由摘除、`Miles` `ActivenessTracker` / `StatePendingWeights` / 跨 rank 换权共识源码与 `verl` 路由避让对照 |
| **以后拿日志或 PR 做代码级对照（供 agent 查找）** | [主文 §4 代码核对清单](straggler-fault-tolerance-mechanism.md#code-check) | 四条白板错觉各自要记住的一句话，以及遇到时去哪个函数、字段、行号查 |
| **先扫九仓 PR 聚类与检索线索** | [PR 锚点页（3 方向聚类）](../../snapshots/2026-12-04/anchors/straggler_fault_tolerance.md) · [2026-12-04 跨仓盘点](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | Rollout 推理引擎与 Router 隔离替换、Trainer 重启保服务与动态 NCCL 重建、Per-Rank Straggler 低开销剖析 |

## 已核对的固定版本证据

| 锚点仓库 | 源码版本 | 角色定位 | 本篇核对的核心实现 |
| :--- | :--- | :--- | :--- |
| **Relax** | [135f5db249](https://github.com/redai-studio/Relax/tree/135f5db249afd9a7a82cab864695c2ef0caabcac) | 上半场 · Per-Rank 慢卡剖析归因主锚点 | `init_straggler_gather_group` 独立短超时 Gloo 组与 `NaN` 防失步收集；`analyze_window` 同 PP Stage 留一法中位数剥离 `slow_device` / `data_imbalance` / `cpu_bound` / `late_arrival` / `upstream_wait` 与 `uncertain`；`timeline_bars` 写回 `timeline_step` |
| **Slime / Miles** | [8ec3d9edd9](https://github.com/THUDM/slime/tree/8ec3d9edd9d19ac08e989770dad502f9e3d4db89) · [c8ccfc541a](https://github.com/radixark/miles/tree/c8ccfc541a95695edd2c9863e051357763064baa) | 下半场 · Rollout 隔离自愈与换权栅栏主锚点（`Slime → Miles` 同源演进） | `Slime`（首发仓）提供 `RolloutHealthMonitor` Offload 互斥锁、Actor 外存 `engine_urls` 注销 Router 与置空槽位换权前重拉；`Miles` 升级为 `ActivenessTracker` 跨代 `probe_discarded`、按 `inference_engine` 池自愈、`StatePendingWeights` 栅栏与跨 rank 共识摘除 |
| **verl** | [4f35088dd0](https://github.com/verl-project/verl/tree/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e) | 慢副本路由避让 + OOM 无同步显存快照辅助对照 | `GlobalRequestLoadBalancer` 按 `min(_inflight_requests)` 避让变慢副本并在实例移除时清粘性缓存，`vLLMHttpServer._rejecting` 返回 `aborted` 重路由；`torch_memory_profile`（`#7770`）以 `synchronize=False` 导出多步显存快照（实例级 FT `#8856` 仍在 `OPEN`） |

> **分诊与轻量边界**：本专题遵循「横向机制 4 步轻量 Workflow」并按需进入二阶内部生长：以 **PR 锚点页子方向 3（Per-Rank Straggler 低开销剖析归因）+ 子方向 1（Rollout 推理引擎探活摘除、按 Pool 自愈与权重同步栅栏隔离）** 组成“诊断 → 隔离恢复”双核主战场，主文专注机制原理与图示，源码拆解下沉到同目录 `implementations/` 的 **2 篇设计切口**（不另建九仓 `reports/`）。其余方向边界如下：
>
> - **地基前提（简写不深挖）**：`--use-fault-tolerance` 参数声明（`relax #828/#829`、`miles #3476`）、SGLang `/health_generate` 探针端点，以及 **子方向 2 中的周期性保底 Checkpoint 保留与 OOM 现场快照**（`nemo-rl #3157` `ft_save_period`、`verl #7770` 无同步分配器快照，作为局部隔离失败时的全局重启退路）。
> - **外溢前沿与历史试错（显式留白）**：**子方向 2 中的 Trainer 重启保留在线推理服务与亚秒级动态 NCCL 重建**（`slime #2444`、`miles #2647/#2893`、`verl #7910 [OPEN]` / `#8492 [CLOSED]`），以及子方向 1/3 中尚在 `[OPEN]` 的跨仓探索（`verl #8856`、`skyrl #2835`、`nemo-rl #3187/#3944`、`relax #378/#423` 外部平台上报）留在 [PR 锚点页](../../snapshots/2026-12-04/anchors/straggler_fault_tolerance.md) 跟踪；折叠区仅提炼 `miles #2497`（EvalFleet 撤除原生 FT 改走 `#14` `EvalSkip`）一条架构反证。
>
> 当前文档状态为 `draft`；已于 2026-12-09 经用户确认完成首轮收口并记为 `☑ 已读`（`implementations/` 两篇源码切口按需备查；闭卷校准点留存 [flow.md](flow.md)）。
