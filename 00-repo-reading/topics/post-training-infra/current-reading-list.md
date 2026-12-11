> [← 返回 Post-Training Infra 导航页](README.md)

# Current Reading List · Post-Training Infra

> **目标岗位**：Research 场景 Agent 强化学习框架工程师（模型/工具调用封装、上下文与轨迹、异步并发与长尾治理、沙箱与集群稳定性、全链路 Trace/复现与自动化评估）  
> **筛选口径** 取两方岗位阅读建议的并集：任一方建议作为 P0 或 P1 阅读的机制均从[机制总表](README.md)纳入，共 21 项。其中双方共同建议 P0 10 项、P1 5 项，双方都建议读但深度有分歧 2 项，单方推荐 4 项。
> **使用方式** 点机制名称查看总表对应行的覆盖、证据和精读入口，点「优先阅读入口」进入本轮观察点。编号与勾选随该机制保留，移动 Domain 或更新材料时沿用原记录。
> **进度图例**　☑ 已读（已确认读过对应材料）　·　☐ 尚未确认已读。

---

## 一、按 Domain 归类的岗位阅读机制

### Domain 01 · Rollout 与轨迹样本构建（6 项）

| 进度 | # | 机制 | 阅读深度 | 本岗位重点看什么 | 优先阅读入口 |
| :-: | :-: | :--- | :-: | :--- | :--- |
| ☑ 已读 | 1 | [外部 Agent Harness / 沙箱 / 工具环境](README.md#mechanism-agent_sandbox_harness) | P0 | 框架与外部 Agent / Coding CLI / 工具环境的解耦与适配接口，如何复用执行与轨迹采集逻辑 | <a name="reading-1"></a>[Agent Harness · 固定版本采证](mechanisms/agent-sandbox-harness/README.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [PR 锚点](snapshots/2026-12-04/anchors/agent_sandbox_harness.md) |
| ☐ | 2 | [Prefix Cache 与会话亲和路由](README.md#mechanism-prefix_cache_session_affinity) | 深度有分歧 | 多轮 Agent 会话粘性路由（Sticky Session）与前缀缓存命中，降低高并发多轮延迟与重复 Prefill；换实例时区分可恢复的对话历史与需要重算的 KV 缓存 | <a name="reading-2"></a>[12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [PR 锚点](snapshots/2026-12-04/anchors/prefix_cache_session_affinity.md) |
| ☑ 已读 | 3 | [TITO / Token 级连续轨迹](README.md#mechanism-tito_token_continuity) | P0 | 多轮交互保留原始采样 token ID 与 loss mask，避免二次分词（retokenization）导致的训练错位 | <a name="reading-3"></a>[TITO · 第二轮输入精读](mechanisms/tito-token-continuity/README.md) · [完整两轮场景](scenarios/trajectory-management/README.md) · [PR 锚点](snapshots/2026-12-04/anchors/tito_token_continuity.md) |
| ☐ | 4 | [Server Mode / 独立推理服务化](README.md#mechanism-server_mode_rollout) | P0 | 将推理引擎封装为独立 HTTP / OpenAI 兼容服务，沿一次模型调用核对请求与任务如何关联，超时或取消怎样传到远端 | <a name="reading-4"></a>[Server Mode · 双锚点精读](mechanisms/server-mode-rollout/README.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [PR 锚点](snapshots/2026-12-04/anchors/server_mode_rollout.md) |
| ☑ 已读 | 5 | [沙箱编排、限流与排障（Harbor/E2B/Daytona/ROCK + 健康监控/基建失败丢弃）](README.md#mechanism-sandbox_orchestration_governance) | P0 | 沙箱创建限流、超时回收、健康监控，以及把基建/容器故障与 Agent 任务失败严格区分（防指标与训练失真） | <a name="reading-5"></a>[评估/复现/沙箱检索主稿](snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) · [PR 锚点](snapshots/2026-12-04/anchors/sandbox_orchestration_governance.md) · [沙箱编排 · 双锚点精读](mechanisms/sandbox-orchestration-governance/README.md) |
| ☐ | 15 | [推理路由演进：PD 分离 / Dynamo / 自适应并发](README.md#mechanism-pd_disaggregation_and_routing) | P1 | 重点看自适应并发。推理服务积压时，调度器观察什么信号、怎样收紧在途请求上限、何时恢复接纳？PD 分离与 Dynamo 先了解职责。 | <a name="reading-15"></a>[盲区聚类主稿](snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md) · [Prime-RL #4403](https://github.com/PrimeIntellect-ai/prime-rl/pull/4403) · [PR 锚点](snapshots/2026-12-04/anchors/pd_disaggregation_and_routing.md) |

### Domain 02 · 异步调度、缓冲与长尾治理（3 项，全选）

| 进度 | # | 机制 | 阅读深度 | 本岗位重点看什么 | 优先阅读入口 |
| :-: | :-: | :--- | :-: | :--- | :--- |
| ☐ | 6 | [全异步解耦与 Staleness 控流](README.md#mechanism-fully_async_and_staleness) | P0 | Rollout 与训练解耦后的并发限流、版本陈旧度（staleness）控制与权重更新窗口协调 | <a name="reading-6"></a>[Staleness 控流 · 双锚点精读](mechanisms/fully-async-and-staleness/README.md) · [暗礁地图](mechanisms/README.md) · [PR 锚点](snapshots/2026-12-04/anchors/fully_async_and_staleness.md) |
| ☐ | 7 | [长尾中断续跑（Partial Rollout / APRIL / Abort）](README.md#mechanism-partial_rollout_abort) | P0 | 多轮慢任务中断、状态保留、跨步续跑及工具副作用一致性（避免重复执行或状态断裂） | <a name="reading-7"></a>[中断续跑 · 双锚点精读](mechanisms/partial-rollout-abort/README.md) · [任务领取与重试](mechanisms/transfer-queue/implementations/task-leases-and-retry.md) · [PR 锚点](snapshots/2026-12-04/anchors/partial_rollout_abort.md) |
| ☑ 已读 | 8 | [独立异步缓冲队列（TransferQueue / ReplayBuffer）](README.md#mechanism-transfer_queue_buffer) | 深度有分歧 | 生产/消费速率不匹配时的有界缓冲、反压位置、唤醒机制与轨迹数据流转 | <a name="reading-8"></a>[TransferQueue · 双锚点精读](mechanisms/transfer-queue/README.md) · [机制正文](mechanisms/transfer-queue/transfer-queue-mechanism.md) · [PR 锚点](snapshots/2026-12-04/anchors/transfer_queue_buffer.md) |

### Domain 03 · 训练打包与训推一致性（5 项）

| 进度 | # | 机制 | 阅读深度 | 本岗位重点看什么 | 优先阅读入口 |
| :-: | :-: | :--- | :-: | :--- | :--- |
| ☐ | 9 | [训推分布对齐（Mismatch / TIS / MIS / TOP）](README.md#mechanism-train_infer_mismatch_tis_top) | P1 | 推理侧采样 logprob 与训练侧前向 logprob 偏移的检测与行为一致性治理（重链路排查而非纯公式推导） | <a name="reading-9"></a>[暗礁地图](mechanisms/README.md) · [PR 锚点](snapshots/2026-12-04/anchors/train_infer_mismatch_tis_top.md) |
| ☐ | 16 | [On-Policy Distillation（OPD）](README.md#mechanism-on_policy_distillation_opd) | P1 | 沿一条学生策略实际采样的轨迹，追到教师在哪一步对生成 token 打分、logprob 怎样与该位置对齐，以及训练端怎样取得监督信号。 | <a name="reading-16"></a>[机制地图](mechanisms/README.md) · [跨仓盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [PR 锚点](snapshots/2026-12-04/anchors/on_policy_distillation_opd.md) |
| ☐ | 18 | [Remove Padding / 变长序列打包](README.md#mechanism-sequence_packing_varlen) | 单方推荐 | 跟两条长度不同的 Agent 轨迹拼进同一个 batch。看训练端怎样保留 attention 边界，以及工具结果对应的 `loss_mask` 如何跟随原样本。 | <a name="reading-18"></a>[机制对照](mechanisms/README.md) · [跨仓盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [PR 锚点](snapshots/2026-12-04/anchors/sequence_packing_varlen.md) |
| ☐ | 19 | [MoE 路由重放（R2 / R3）](README.md#mechanism-moe_routing_replay_r2_r3) | 单方推荐 | 区分 R2 使用训练引擎记录的路由、R3 使用 rollout 记录的路由。追一枚 token 在样本重排后，专家索引怎样仍与它对应。 | <a name="reading-19"></a>[机制对照](mechanisms/README.md) · [verl #4973：R2 的路由来源](https://github.com/verl-project/verl/pull/4973) · [PR 锚点](snapshots/2026-12-04/anchors/moe_routing_replay_r2_r3.md) |
| ☐ | 20 | [Score Centering + Bounded Sampling-Support Replay](README.md#mechanism-score_centering_and_sampling_replay) | 单方推荐 | 看 top-k / top-p 截断后，rollout 怎样记录当时允许采样的 token 集合，训练端怎样在同一候选集合上重算概率。再查得分中心化在哪一步作用于训练信号。 | <a name="reading-20"></a>[采样支持集重放与得分中心化检索稿](snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md) · [PR 锚点](snapshots/2026-12-04/anchors/score_centering_and_sampling_replay.md) |

### Domain 04 · 权重同步与低精度闭环（2 项）

| 进度 | # | 机制 | 阅读深度 | 本岗位重点看什么 | 优先阅读入口 |
| :-: | :-: | :--- | :-: | :--- | :--- |
| ☐ | 10 | [LoRA 在线发布 / Multi-LoRA RL](README.md#mechanism-lora_online_serving_rl) | P1 | 重点看多策略 / 多实验并行时的 LoRA adapter 热切换、版本路由与多轮会话绑定 | <a name="reading-10"></a>[暗礁地图](mechanisms/README.md) · [PR 锚点](snapshots/2026-12-04/anchors/lora_online_serving_rl.md) |
| ☐ | 21 | [增量/差分权重同步（Delta / DTE / DCS）](README.md#mechanism-delta_incremental_weight_sync) | 单方推荐 | 跟一次策略发布，核对推理端的基线版本、接收增量和切换 GPU 权重的时机。如果只有部分 rank 完成更新，框架怎样判断能否继续增量同步？ | <a name="reading-21"></a>[Delta Weight Sync 正文](mechanisms/delta-weight-sync/delta-weight-sync-mechanism.md) · [逐仓实现](mechanisms/delta-weight-sync/README.md) · [PR 锚点](snapshots/2026-12-04/anchors/delta_incremental_weight_sync.md) |

### Domain 05 · 执行引擎、资源拓扑与服务化（1 项）

| 进度 | # | 机制 | 阅读深度 | 本岗位重点看什么 | 优先阅读入口 |
| :-: | :-: | :--- | :-: | :--- | :--- |
| ☐ | 11 | [Tinker API / 训练服务化接口](README.md#mechanism-tinker_training_service_api) | P1 | 面向算法团队暴露的抽象训练/采样 API 边界，理解如何降低新 Agent 范式的接入成本 | <a name="reading-11"></a>[共性 vs 分叉](snapshots/2026-12-04/runs/v1-baseline/comparison/05_convergence_vs_divergence.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [PR 锚点](snapshots/2026-12-04/anchors/tinker_training_service_api.md) |

### Domain 07 · 千卡稳定性、容错与可观测性（4 项）

| 进度 | # | 机制 | 阅读深度 | 本岗位重点看什么 | 优先阅读入口 |
| :-: | :-: | :--- | :-: | :--- | :--- |
| ☑ 已读 | 12 | [Straggler 诊断与弹性容错恢复](README.md#mechanism-straggler_fault_tolerance) | P0 | 慢节点/卡死 worker 识别、请求迁移、超时隔离与局部故障不拖垮整批实验 | <a name="reading-12"></a>[Straggler 容错 · 双锚点精读](mechanisms/straggler-fault-tolerance/README.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [PR 锚点](snapshots/2026-12-04/anchors/straggler_fault_tolerance.md) |
| ☑ 已读 | 13 | [实验复现与全链路 Trace / 可观测性（Replay / Batch-Invariant / OTel / Dashboard）](README.md#mechanism-repro_and_observability_trace) | P0 | 轨迹 Replay、随机性与批不变性控制、OpenTelemetry / 结构化 Trace 与监控看板 | <a name="reading-13"></a>[Trace 与复现 · 多锚点精读](mechanisms/repro-and-observability-trace/README.md) · [评估/复现/沙箱检索主稿](snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) · [PR 锚点](snapshots/2026-12-04/anchors/repro_and_observability_trace.md) |
| ☑ 已读 | 14 | [自动化评估体系（异步 Eval Fleet / Eval CLI / Verifier & Judge）](README.md#mechanism-automated_eval_and_judge) | P0 | 沿一次工具任务看 Verifier / Judge 接收哪些产物、怎样返回分数。核对异步评测与 Eval CLI 如何分别记录任务答错、工具超时和评分器异常 | <a name="reading-14"></a>[自动化评估 · 双锚点精读](mechanisms/automated-eval-and-judge/README.md) · [评估/复现/沙箱检索主稿](snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) · [PR 锚点](snapshots/2026-12-04/anchors/automated_eval_and_judge.md) |
| ☐ | 17 | [In-Flight Rollout Checkpoint / Rollback & 前缀恢复](README.md#mechanism-inflight_rollout_recovery) | P0 | 追一次 worker 或 Pod 在任务中途退出：哪些任务状态和前缀已持久化，重启后从哪里恢复？特别核对工具已执行、结果尚未登记时，框架怎样识别重复调用风险。与 #7 的主动中断续跑对照。 | <a name="reading-17"></a>[In-Flight 恢复 · 双锚点精读](mechanisms/inflight-rollout-recovery/README.md) · [盲区聚类主稿](snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md) · [PR 锚点](snapshots/2026-12-04/anchors/inflight_rollout_recovery.md) |

---

## 二、表外两项硬性基础补充（两方共同提醒）

- [ ] **Python `asyncio` 与并发工程**：任务取消、超时、信号量/队列反压、异常传播与资源清理 → [Python 异步与并发完整课程规划](../../../python-async-reference/curriculum.md) · [RL Infra 实战异步避坑实验室](asyncio-pitfalls/README.md)
- [ ] **Kubernetes 与容器集群排障**：Pod 调度与生命周期、镜像/网络/资源配额与 OOM 排障（开源 RL 框架普遍将 K8s 编排剥离到外部沙箱层） → [OpenSandbox 阅读入口](../../repositories/opensandbox/README.md) · [Kubernetes 专题入口](../../repositories/kubernetes/README.md)

---

## 三、推荐阅读顺序

`00–20` 表示阅读位置，`#` 表示上方 Domain 主表的固定编号。点击编号可以查看岗位重点与阅读材料。**[#14 自动化评估体系](mechanisms/automated-eval-and-judge/README.md)、[#13 实验复现与全链路 Trace](mechanisms/repro-and-observability-trace/README.md)（2026-12-08）与 [#12 Straggler 诊断与弹性容错恢复](mechanisms/straggler-fault-tolerance/README.md)、[#5 沙箱编排、限流与排障](mechanisms/sandbox-orchestration-governance/README.md)、[#8 独立异步缓冲队列（TransferQueue / ReplayBuffer）](mechanisms/transfer-queue/README.md)（2026-12-09）均已经确认勾为已读，文档状态仍为 `draft`。阶段 2 其余 4 项（[#4](mechanisms/server-mode-rollout/README.md)、[#6](mechanisms/fully-async-and-staleness/README.md)、[#7](mechanisms/partial-rollout-abort/README.md)、[#17](mechanisms/inflight-rollout-recovery/README.md)）草稿均已就绪，待逐篇审图、带读与验收，均保持未读。**

### 阶段 0 · 已读起点：多轮交互怎样形成训练轨迹

**00. [#3 TITO / Token 级连续轨迹](#reading-3)**　[D01 · P0 · ☑ 已读]<br>
└─ 沿用已读的 `call → 工具返回 4 → done`。本轮从 [TITO 专题](mechanisms/tito-token-continuity/README.md) 回看第二轮如何复用真实采样的 token IDs。

### 阶段 1 · 单次 Agent 实验：执行 → 评分 → 复查 → 排障

**01. [#1 外部 Agent Harness / 沙箱 / 工具环境](#reading-1)**　[D01 · P0 · ☑ 已读]<br>
└─ 模型返回 `call` 后，谁执行工具，执行发生在哪里，结果 `4` 怎样回到任务？读到能画清 Harness、Adapter 和工具执行环境的交接即可。

**02. [#14 自动化评估体系（Eval / Verifier / Judge）](#reading-14)**　[D07 · P0 · ☑ 已读 · 双锚点精读 · 文档仍为 draft]<br>
└─ 沿同一任务追到 [Harbor + Miles 双锚点精读](mechanisms/automated-eval-and-judge/README.md)：Verifier 收到什么产物、怎样用 ErrorPolicy 硬隔离无效分数，以及异步旁路 EvalFleet 如何不阻塞训练？

**03. [#13 实验复现与全链路 Trace / 可观测性](#reading-13)**　[D07 · P0 · ☑ 已读 · 四仓精读 · 文档仍为 draft]<br>
└─ 沿 [Slime/AReaL/verl/Miles 精读](mechanisms/repro-and-observability-trace/README.md) 跟完一条可执行路径：一次 `await post(...)` 前后，`sample.trace` 多了哪两条记录？如果第二天要把同一批样本交给训练，又该读回什么？三仓对照与确定性细节可以后看。

**04. [#5 沙箱编排、限流与排障](#reading-5)**　[D01 · P0 · ☑ 已读 · 双锚点精读 · 文档仍为 draft]<br>
└─ 沿 [Harbor + OpenSandbox 双锚点精读](mechanisms/sandbox-orchestration-governance/README.md) 跟住一份沙箱：谁限流、凭什么判断就绪、几层超时怎样归类、删除请求发出后谁真正回收、谁兜底？

### 阶段 2 · 批量 Agent 实验：服务接入 → 异步与队列 → 中断与恢复 → 慢任务与路由调优

**05. [#4 Server Mode / 独立推理服务化](#reading-4)**　[D01 · P0 · **当前草稿** · 双锚点精读]<br>
└─ 沿 [Slime + verl 双锚点精读](mechanisms/server-mode-rollout/README.md) 跟一次 `task-42` 发往独立推理服务的请求：会话 ID 与单轮 `rid` 怎样拆分，超时或断连怎样向远端发 `abort` 并防幽灵轮次，实际策略版本 `v7` 又从哪带回？

**06. [#6 全异步解耦与 Staleness 控流](#reading-6)**　[D02 · P0 · **当前草稿** · 多锚点精读]<br>
└─ 沿 [AReaL + Slime/Miles + verl 精读](mechanisms/fully-async-and-staleness/README.md) 追同一个 `v7 → v10`（`lag=3`）场景：提交前怎样算准容量预算少做过期无用功，消费端拿到 `v7` 样本时怎样在 `drop`（淘汰/重采）与 `wait`（等老慢组完结）之间取舍？

**07. [#8 独立异步缓冲队列（TransferQueue / ReplayBuffer）](#reading-8)**　[D02 · 深度有分歧 · ☑ 已读 · 双锚点精读 · 文档仍为 draft]<br>
└─ 沿 [Miles + verl 双锚点精读](mechanisms/transfer-queue/README.md)（附 Slime 对照）专看空间反压与搬运：缓冲区写满时生产协程在哪一步挂起、由哪两路事件唤醒？训练端拿到的是 DP 分片引用还是按列读取的 `KVBatchMeta`？

**08. [#7 长尾中断续跑（Partial Rollout / Abort）](#reading-7)**　[D02 · P0 · **当前草稿** · 双锚点精读]<br>
└─ 沿 [Slime + verl 双锚点精读](mechanisms/partial-rollout-abort/README.md) 看 `v7 → v8` 主动暂停 `task-42`：沙箱还活着时怎样不断连原地续写前缀（防第 1 轮工具重跑），续跑怎样扣减剩余 token 预算并对齐跨版本 `loss_mask` / MoE R3 路由？

**09. [#17 In-Flight Rollout Checkpoint / Rollback 与前缀恢复](#reading-17)**　[D07 · P0 · **当前草稿** · 双锚点精读]<br>
└─ 紧接 `#7`，沿 [Slime + NeMo-RL 双锚点精读](mechanisms/inflight-rollout-recovery/README.md) 把同一刻换成 **worker 或作业意外崩溃**：Straw 回滚为何剥离全部半成品，Gym Turn/Prefix 四级恢复又怎样对“工具已执行、结果未进快照”做 Fail-Closed？

**10. [#12 Straggler 诊断与弹性容错恢复](#reading-12)**　[D07 · P0 · ☑ 已读 · 四仓精读 · 文档仍为 draft]<br>
└─ 沿 [Relax + Slime/Miles + verl 精读](mechanisms/straggler-fault-tolerance/README.md) 收束批量主干：集合通信“全员陪等”下怎样揪出慢卡真凶，推理实例失联或变慢时又怎样避让、防抖探活摘除并用 `StatePendingWeights` 权重栅栏安全自愈？

**以下 `#2`、`#15` 为按需回读的路由与吞吐调优；时间紧时，读完 `#12` 可直接进入阶段 3 的 `#9`。**

**11. [#2 Prefix Cache 与会话亲和路由](#reading-2)**　[D01 · 深度有分歧]<br>
└─ 当 `#12` 查出请求慢在重复 prefill 时回读：多轮请求留在原实例可以复用多少 KV？原实例过载时，比较继续排队和换实例重新 prefill 的代价。

**12. [#15 推理路由演进 / 自适应并发](#reading-15)**　[D01 · P1]<br>
└─ 当 `#12` 查出服务积压、在途请求过多时回读（**本轮只读自适应并发**）：框架根据什么信号收紧在途请求上限，又何时恢复接纳？

### 阶段 3 · 训练侧交接：沿同一枚 token 查位置、概率与监督

**13. [#9 训推分布对齐（Mismatch / TIS / MIS / TOP）](#reading-9)**　[D03 · P1]<br>
└─ 紧接已读的 TITO，先沿**单条样本**拿一枚实际采样的 token 核对：rollout 记录的 logprob 和训练端重算的 logprob，对应的是同一个位置、上下文、mask 和策略版本吗？再追同一版本下的后端数值差异。

**读完 `#9` 即完成轨迹到训练的最小交接；时间紧可直接进入阶段 4 的 `#10`。完成阶段 4 后，再按 `#18` → `#16` → `#20` → `#19` 回补。**

**14. [#18 Remove Padding / 变长序列打包](#reading-18)**　[D03 · 单方推荐]<br>
└─ 把问题具体到“两条变长轨迹拼进同一个 batch 以后，这枚 token 还对得上吗”：确认 attention 边界和工具 token 的 `loss_mask` 仍然对准各自的样本。

**15. [#16 On-Policy Distillation（OPD）](#reading-16)**　[D03 · P1]<br>
└─ 学生实际生成一条轨迹后，教师在哪一步提供监督？返回结果怎样对应到同一序列的同一个位置？

**16. [#20 Score Centering + 采样支持集重放](#reading-20)**　[D03 · 单方推荐]<br>
└─ 追踪 top-k / top-p 截断后允许采样的候选集合，看训练端怎样利用它重算概率，以及得分中心化作用于哪一段训练信号。

**17. [#19 MoE 路由重放（R2 / R3）](#reading-19)**　[D03 · 单方推荐]<br>
└─ 以 verl 为例，区分 R2 的训练端路由和 R3 的 rollout 路由，再看打包后专家索引怎样跟随原 token。

### 阶段 4 · 策略发布：会话版本 → 权重切换 → 对外训练接口

**18. [#10 LoRA 在线发布 / Multi-LoRA RL](#reading-10)**　[D04 · P1]<br>
└─ 会话使用 v3 adapter 开始，中途发布 v4。下一轮用哪一版？谁还持有 v3，何时可以回收？

**19. [#21 增量 / 差分权重同步（Delta Weight Sync）](#reading-21)**　[D04 · 单方推荐 · 已有精读材料]<br>
└─ 区分差分已发布、主机 checkpoint 已重建、推理 GPU 已切换三个时刻。部分 rank 更新失败时，确认各自还能从哪份基线恢复（首读守住上述三时刻与基线恢复边界即可，不必深陷逐仓实现）。

**20. [#11 Tinker API / 训练服务化接口](#reading-11)**　[D05 · P1 · **基本确定不读**]<br>
└─ 最后回到算法团队的视角：提交训练工作后，接口怎样交回结果、版本与失败信息？用前面读过的实际链路判断哪些状态应向调用方公开。（2026-12-10 用户确认：本项基本确定不读；偏底层训练引擎、通信与特定算法 `#10 / #16 / #18 / #19 / #20 / #21` 暂缓保留，后续有空按需回看。）

### 两条全程并行的基础线

- **Python asyncio 与并发工程**：随 **#4、#8、#7、#15** 看远端取消、队列唤醒、任务中断和在途上限。
- **Kubernetes 与容器排障**：随 **#5、#17、#12** 看 Pod 生命周期、持久化恢复、节点故障与隔离。
