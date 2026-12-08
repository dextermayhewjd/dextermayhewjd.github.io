# Post-Training Infra · 跨框架总导航页

> **唯一日常入口**：平时只需打开这一页，即可按 `01`–`07` Domain 查看 9 个主流后训练 RL 框架的能力矩阵、点击溯源至对应推荐版本或定向检索，或一键跳入长期精读笔记（所有子文档顶部均有 `[← 返回 Post-Training Infra 导航页]` 一键回跳）。
>
> **当前激活底座**：抓取周期 [`2026-12-04`](snapshots/2026-12-04/crawl_summary.md)（9 仓 / 26,517 PR） · 推荐版本 [`v1-baseline`](snapshots/2026-12-04/runs/v1-baseline/run_meta.md)  
> **快捷直达**：[当前阅读清单](current-reading-list.md) · [跨周期抓取总账](snapshots/README.md) · [本周期推荐版本](snapshots/2026-12-04/runs/README.md) · [定向检索总表](snapshots/2026-12-04/searches/README.md) · [PR 锚点库](snapshots/2026-12-04/anchors/README.md) · [八大暗礁地图](mechanisms/README.md) · [端到端场景](scenarios/README.md) · [单仓深读库](frameworks/README.md) · [决策日志](flow.md)

---

## 一、按 `01`–`07` Domain 分类的核心机制总表

> **符号口径**：`✅` = 已合入主线（`MERGED`，对齐 `v1-baseline` 扩散矩阵精准口径）；`🚧` = 检索到 `OPEN` / RFC 进展；`—` = 当前底座未检出主线合入。  
> **来源口径（底座 · 检索）**：左侧为所基于的抓取周期与推荐算法版本，右侧为关联的最新定向检索；同一概念在多次检索中出现时，主表只保留最新一次并标 `(×N)`，新检索主稿顶部链回旧稿，完整时间线见第三部分汇总表。  
> **三列入口分工（维度划分）**：`来源（底座 · 检索）` 保留维度二底座与跨机制联立调研；`PR 锚点` 链向维度一单概念页（按工程子方向聚类的具体 PR/Issue，见 [anchors/](snapshots/2026-12-04/anchors/README.md)）；`精读` 仅保留已建的维度三长期源码专题，未建专题者保持 `—`。  
> **维护约定**：序号在每个 Domain 内按表中行序从 1 排起。每行锚点使用 [domains.json](funnel_config/domains.json) 中固定的机制 ID，展示名称可以补充场景。覆盖、三维度入口与 `reading_topic` 路径在本表统一校验。改表后可在仓库根目录运行 `python3 -m unittest discover -s tests -p 'test_post_training_reading_list.py'` 核对关联。

### Domain 01 · Rollout 与轨迹样本构建

| 序号 | 功能 / 机制 | 覆盖 | `verl` | `slime` | `miles` | `areal` | `roll` | `skyrl` | `relax` | `nemo-rl` | `prime-rl` | 来源（底座 · 检索） | PR 锚点 | 精读 |
| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :--- |
| 1 | <a name="mechanism-agent_sandbox_harness"></a>外部 Agent Harness / 沙箱 / 工具环境 | **9/9** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（4 方向）](snapshots/2026-12-04/anchors/agent_sandbox_harness.md) | [Agent Harness · 固定版本采证](mechanisms/agent-sandbox-harness/README.md) |
| 2 | <a name="mechanism-speculative_decoding_rollout"></a>Rollout 投机解码 / MTP 加速 | **8/9** | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（4 方向）](snapshots/2026-12-04/anchors/speculative_decoding_rollout.md) | — |
| 3 | <a name="mechanism-prefix_cache_session_affinity"></a>Prefix Cache 与会话亲和路由 | **7/9** | ✅ | ✅ | ✅ | ✅ | — | ✅ | — | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/prefix_cache_session_affinity.md) | — |
| 4 | <a name="mechanism-tito_token_continuity"></a>TITO / Token 级连续轨迹 | **5/9** | ✅ | ✅ | ✅ | — | — | ✅ | — | — | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/tito_token_continuity.md) | [TITO 原子专题](mechanisms/tito-token-continuity/README.md) · [两轮场景 §2.2](scenarios/trajectory-management/trajectory-management-mechanism.md#match-second-request) |
| 5 | <a name="mechanism-server_mode_rollout"></a>Server Mode / 独立推理服务化 | **5/9** | ✅ | ✅ | ✅ | ✅ | — | — | — | — | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（4 方向）](snapshots/2026-12-04/anchors/server_mode_rollout.md) | [Server Mode 草稿](mechanisms/server-mode-rollout/README.md) |
| 6 | <a name="mechanism-sandbox_orchestration_governance"></a>沙箱编排、限流与排障（Harbor/E2B/Daytona/ROCK + 健康监控/基建失败丢弃） | **8/9** | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 评估/复现/沙箱](snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) | [PR 锚点（4 方向）](snapshots/2026-12-04/anchors/sandbox_orchestration_governance.md) | [沙箱编排草稿](mechanisms/sandbox-orchestration-governance/README.md) |
| 7 | <a name="mechanism-pd_disaggregation_and_routing"></a>推理路由演进：PD 分离 / Dynamo / 自适应并发 | **4/9** | — | — | — | — | — | ✅ | ✅ | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盲区聚类](snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md) | [PR 锚点（4 方向）](snapshots/2026-12-04/anchors/pd_disaggregation_and_routing.md) | — |
| 8 | <a name="mechanism-env_state_compaction_and_tool_fault_tolerance"></a>多轮环境状态、上下文压缩/溢出与工具容错 | **6✅+1🚧** | ✅ | 🚧 | ✅ | ✅ | — | ✅ | — | ✅ | ✅ | [12-04/raw](snapshots/2026-12-04/crawl_summary.md) · [12-07 WeLM 专项](snapshots/2026-12-04/searches/2026-12-07-welm-rl-infra-targets.md) | [PR 锚点（4 方向）](snapshots/2026-12-04/anchors/env_state_compaction_and_tool_fault_tolerance.md) | — |

### Domain 02 · 异步调度、缓冲与长尾治理

| 序号 | 功能 / 机制 | 覆盖 | `verl` | `slime` | `miles` | `areal` | `roll` | `skyrl` | `relax` | `nemo-rl` | `prime-rl` | 来源（底座 · 检索） | PR 锚点 | 精读 |
| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :--- |
| 1 | <a name="mechanism-fully_async_and_staleness"></a>全异步解耦与 Staleness 控流 | **8/9** | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/fully_async_and_staleness.md) | [Staleness 控流草稿](mechanisms/fully-async-and-staleness/README.md) |
| 2 | <a name="mechanism-partial_rollout_abort"></a>长尾中断续跑（Partial Rollout / APRIL / Abort） | **7/9** | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | — | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（4 方向）](snapshots/2026-12-04/anchors/partial_rollout_abort.md) | [中断续跑草稿](mechanisms/partial-rollout-abort/README.md) |
| 3 | <a name="mechanism-transfer_queue_buffer"></a>独立异步缓冲队列（TransferQueue / ReplayBuffer） | **6/9** | ✅ | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | — | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · — | [PR 锚点（4 方向）](snapshots/2026-12-04/anchors/transfer_queue_buffer.md) | [Transfer Queue 草稿](mechanisms/transfer-queue/README.md) |

### Domain 03 · 训练打包与训推一致性

| 序号 | 功能 / 机制 | 覆盖 | `verl` | `slime` | `miles` | `areal` | `roll` | `skyrl` | `relax` | `nemo-rl` | `prime-rl` | 来源（底座 · 检索） | PR 锚点 | 精读 |
| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :--- |
| 1 | <a name="mechanism-sequence_packing_varlen"></a>Remove Padding / 变长序列打包 | **8/9** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/sequence_packing_varlen.md) | — |
| 2 | <a name="mechanism-on_policy_distillation_opd"></a>On-Policy Distillation（OPD） | **8/9** | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/on_policy_distillation_opd.md) | — |
| 3 | <a name="mechanism-moe_routing_replay_r2_r3"></a>MoE 路由重放（R2 / R3） | **7/9** | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | — | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/moe_routing_replay_r2_r3.md) | — |
| 4 | <a name="mechanism-train_infer_mismatch_tis_top"></a>训推分布对齐（Mismatch / TIS / MIS / TOP） | **5/9** | ✅ | ✅ | — | ✅ | — | ✅ | — | ✅ | — | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/train_infer_mismatch_tis_top.md) | — |
| 5 | <a name="mechanism-fused_rl_kernels"></a>RL 专用融合 Kernel（Fused Logprob / MoE Overlap / NVFP4） | **5✅+1🚧** | ✅ | 🚧 | ✅ | — | — | ✅ | — | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 MegaKernel](snapshots/2026-12-04/searches/2026-12-04-mega-kernel-and-fused-ops.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/fused_rl_kernels.md) | — |
| 6 | <a name="mechanism-score_centering_and_sampling_replay"></a>Score Centering + Bounded Sampling-Support Replay | **5/9** | — | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | — | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盲区聚类](snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/score_centering_and_sampling_replay.md) | — |
| 7 | <a name="mechanism-shared_prefix_tree_training"></a>Shared-Prefix Packing / Tree Training（共享前缀树状训练） | **1✅+1🚧** | 🚧 | — | — | ✅ | — | — | — | — | — | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盲区聚类](snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md) | [PR 锚点（2 方向）](snapshots/2026-12-04/anchors/shared_prefix_tree_training.md) | — |
| 8 | <a name="mechanism-long_context_cp_and_chunked_loss"></a>长序列并行与显存治理（CP / Ulysses / Chunked Logprobs / Dynamic Batch） | **9/9** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [12-04/raw](snapshots/2026-12-04/crawl_summary.md) · [12-07 WeLM 专项](snapshots/2026-12-04/searches/2026-12-07-welm-rl-infra-targets.md) | [PR 锚点（4 方向）](snapshots/2026-12-04/anchors/long_context_cp_and_chunked_loss.md) | — |

### Domain 04 · 权重同步与低精度闭环

| 序号 | 功能 / 机制 | 覆盖 | `verl` | `slime` | `miles` | `areal` | `roll` | `skyrl` | `relax` | `nemo-rl` | `prime-rl` | 来源（底座 · 检索） | PR 锚点 | 精读 |
| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :--- |
| 1 | <a name="mechanism-nixl_ipc_p2p_weight_sync"></a>NIXL / CUDA IPC / P2P 零拷贝权重传输 | **8/9** | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · — | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/nixl_ipc_p2p_weight_sync.md) | — |
| 2 | <a name="mechanism-fp8_fp4_qat_low_precision"></a>FP8 / NVFP4 / QAT 训推低精度闭环 | **8/9** | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/fp8_fp4_qat_low_precision.md) | — |
| 3 | <a name="mechanism-lora_online_serving_rl"></a>LoRA 在线发布 / Multi-LoRA RL | **7/9** | ✅ | — | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/lora_online_serving_rl.md) | — |
| 4 | <a name="mechanism-delta_incremental_weight_sync"></a>增量/差分权重同步（Delta / DTE / DCS） | **5/9** | ✅ | ✅ | ✅ | ✅ | — | ✅ | — | — | — | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · — | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/delta_incremental_weight_sync.md) | [Delta Weight Sync 精读](mechanisms/delta-weight-sync/README.md) |

### Domain 05 · 执行引擎、资源拓扑与服务化

| 序号 | 功能 / 机制 | 覆盖 | `verl` | `slime` | `miles` | `areal` | `roll` | `skyrl` | `relax` | `nemo-rl` | `prime-rl` | 来源（底座 · 检索） | PR 锚点 | 精读 |
| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :--- |
| 1 | <a name="mechanism-fsdp2_torchtitan_backend"></a>FSDP2 / TorchTitan / DTensor 现代 PyTorch 后端 | **8/9** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（4 方向）](snapshots/2026-12-04/anchors/fsdp2_torchtitan_backend.md) | — |
| 2 | <a name="mechanism-tinker_training_service_api"></a>Tinker API / 训练服务化接口 | **4/9** | ✅ | — | ✅ | ✅ | — | ✅ | — | — | — | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/tinker_training_service_api.md) | — |
| 3 | <a name="mechanism-offload_and_colocation_scheduling"></a>CPU / Disk Offload、训推共卡调度与 GPU 性能剖析 | **8✅+1🚧** | ✅ | ✅ | ✅ | ✅ | 🚧 | ✅ | ✅ | ✅ | ✅ | [12-04/raw](snapshots/2026-12-04/crawl_summary.md) · [12-07 WeLM 专项 (×2)](snapshots/2026-12-04/searches/2026-12-07-welm-rl-infra-targets.md) | [PR 锚点（4 方向）](snapshots/2026-12-04/anchors/offload_and_colocation_scheduling.md) | — |
| 4 | <a name="mechanism-megatron_bridge_unified_adapter"></a>Megatron-Bridge 统一桥接 + QSA / Chunked Loss | **4/9** | ✅ | — | — | — | — | ✅ | ✅ | ✅ | — | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盲区聚类](snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/megatron_bridge_unified_adapter.md) | — |

### Domain 06 · 多模态与全模态扩展（VLM / Omni）

| 序号 | 功能 / 机制 | 覆盖 | `verl` | `slime` | `miles` | `areal` | `roll` | `skyrl` | `relax` | `nemo-rl` | `prime-rl` | 来源（底座 · 检索） | PR 锚点 | 精读 |
| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :--- |
| 1 | <a name="mechanism-multimodal_vlm_omni_rl"></a>VLM / Omni 全模态 RL 训练闭环 | **9/9** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/multimodal_vlm_omni_rl.md) | — |

### Domain 07 · 千卡稳定性、容错与可观测性

| 序号 | 功能 / 机制 | 覆盖 | `verl` | `slime` | `miles` | `areal` | `roll` | `skyrl` | `relax` | `nemo-rl` | `prime-rl` | 来源（底座 · 检索） | PR 锚点 | 精读 |
| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :--- |
| 1 | <a name="mechanism-straggler_fault_tolerance"></a>Straggler 诊断与弹性容错恢复 | **5/9** | ✅ | ✅ | ✅ | — | — | — | ✅ | ✅ | — | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/straggler_fault_tolerance.md) | [Straggler 容错草稿](mechanisms/straggler-fault-tolerance/README.md) |
| 2 | <a name="mechanism-repro_and_observability_trace"></a>实验复现与全链路 Trace / 可观测性（Replay / Batch-Invariant / OTel / Dashboard） | **8/9** | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 评估/复现/沙箱](snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/repro_and_observability_trace.md) | [Trace 与复现草稿](mechanisms/repro-and-observability-trace/README.md) |
| 3 | <a name="mechanism-automated_eval_and_judge"></a>自动化评估体系（异步 Eval Fleet / Eval CLI / Verifier & Judge） | **6✅+1🚧** | — | ✅ | ✅ | — | ✅ | ✅ | ✅ | 🚧 | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 评估/复现/沙箱](snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/automated_eval_and_judge.md) | [自动化评估草稿](mechanisms/automated-eval-and-judge/README.md) |
| 4 | <a name="mechanism-inflight_rollout_recovery"></a>In-Flight Rollout Checkpoint / Rollback & 前缀恢复 | **4/9** | — | ✅ | — | — | — | — | ✅ | ✅ | ✅ | [12-04/v1](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) · [12-04 盲区聚类](snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md) | [PR 锚点（3 方向）](snapshots/2026-12-04/anchors/inflight_rollout_recovery.md) | [In-Flight 恢复草稿](mechanisms/inflight-rollout-recovery/README.md) |

---

## 二、抓取周期与推荐算法版本导航

> 每次重抓框架新建一个 `snapshots/YYYY-MM-DD/`；同一抓取周期内改配置/改算法重跑，新建独立 `runs/<版本号>/`（永不覆盖，完整保留当时的配置、跨仓报表与 9 仓单子）。

| 抓取周期 | 抓取底座 | 推荐版本 | 引擎 Commit & 生成时间 | 核心报表与人工核查入口 |
| :--- | :--- | :--- | :--- | :--- |
| **`2026-12-04`** | [验收报告](snapshots/2026-12-04/crawl_summary.md) · [仓库清单](snapshots/2026-12-04/repos_manifest.json) | [`v1-baseline`](snapshots/2026-12-04/runs/v1-baseline/run_meta.md) | `694bd541` · `2026-12-04 19:22:29 +0800` | [扩散矩阵](snapshots/2026-12-04/runs/v1-baseline/comparison/05_diffusion_matrix.md) · [共性/分叉/墓地](snapshots/2026-12-04/runs/v1-baseline/comparison/05_convergence_vs_divergence.md) · [全局转化](snapshots/2026-12-04/runs/v1-baseline/comparison/05_global_funnel_audit.md) · [人工抽检](snapshots/2026-12-04/runs/v1-baseline/spot_check.md) |

- 跨周期对比总账：[snapshots/README.md](snapshots/README.md) · 本周期版本对比：[snapshots/2026-12-04/runs/README.md](snapshots/2026-12-04/runs/README.md)

---

## 三、跨周期定向检索与词表盲区汇总

| 日期 | 所属抓取周期 | 检索对象 | 检索主题 | 结论一句话 | 独立主稿 | 原始记录 | 漏斗覆盖状态 |
| :--- | :---: | :---: | :--- | :--- | :--- | :--- | :---: |
| 2026-12-04 | `2026-12-04` | `runs/v1-baseline` | 除 Weight / Delta / Transfer 外集体核心机制 | 9/9 为 Agent 沙箱与 VLM；8/9 为 OPD(67d)、FP8/QAT(91d)、全异步、Packing、MTP、FSDP2 | [跨仓集体机制盘点](snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) | [原始记录](snapshots/2026-12-04/searches/raw/2026-12-04-cross-framework-convergence.md) | 已收录（17/20 项） |
| 2026-12-04 | `2026-12-04` | `runs/v1-baseline` | Mega Kernel 与 RL 专用融合 Kernel | 整网 Mega Kernel 0/9；RL 专用融合 Kernel（Logprob/MoE Overlap/NVFP4）已在 5✅+1🚧 仓落地 | [Mega Kernel 与融合算子](snapshots/2026-12-04/searches/2026-12-04-mega-kernel-and-fused-ops.md) | [原始记录](snapshots/2026-12-04/searches/raw/2026-12-04-mega-kernel-and-fused-ops.md) | **未覆盖（待补探针）** |
| 2026-12-04 | `2026-12-04` | `runs/v1-baseline` | 自动化评估、实验复现与 Trace、沙箱编排排障 | 评估 6✅+1🚧；复现/Trace 8/9；沙箱治理 8/9（K8s 编排普遍剥离外部） | [评估 / 复现 / 沙箱](snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) | [原始记录](snapshots/2026-12-04/searches/raw/2026-12-04-eval-repro-sandbox.md) | **未覆盖（3 项待补探针）** |
| 2026-12-04 | `2026-12-04` | `runs/v1-baseline` | 词表外高分 PR 盲区聚类（136 条） | 自动浮现 7 个隐藏热点簇（最高 5/9）并暴露 3 类噪音/正则缺陷 | [盲区聚类发现](snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md) | [原始记录](snapshots/2026-12-04/searches/raw/2026-12-04-unlabeled-cluster-discovery.md) | **未覆盖（6 项待补探针）** |
| 2026-12-07 | `2026-12-04` | 全量 `raw/prs.jsonl` | 长序列 CP/显存、训推共卡/Offload/Profiler、上下文压缩与工具容错 | 全量扫描证实长序列 9/9、共卡/Offload/Profiler 8✅+1🚧、压缩/溢出/工具容错 6✅+1🚧 | [WeLM 专项检索](snapshots/2026-12-04/searches/2026-12-07-welm-rl-infra-targets.md) | [原始记录](snapshots/2026-12-04/searches/raw/2026-12-07-welm-rl-infra-targets.md) | 已补入 `domains.json`（待 `v2` 重算） |

---

## 四、目录结构速查

- [README.md](README.md)：当前页面，唯一日常总导航入口。
- [current-reading-list.md](current-reading-list.md)：**当前阅读清单**（按岗位筛选机制，记录阅读深度、观察重点与个人进度）。
- [mechanisms/](mechanisms/README.md)：**横向长期知识库**（1 机制 × 9 框架，不随重抓作废）。
- [frameworks/](frameworks/README.md)：**纵向长期底稿库**（1 框架 × 长期画像与核心 PR/RFC 深读）。
- [snapshots/](snapshots/README.md)：**不可变抓取与版本层**（`YYYY-MM-DD/{crawl_summary.md, repos_manifest.json, raw/, runs/<ver>/, searches/, anchors/}`）。
- [snapshots/2026-12-04/anchors/](snapshots/2026-12-04/anchors/README.md)：**概念级 PR 锚点库**（`1 机制 = 1 页`，按工程子方向聚类具体 PR/Issue，与跨机制 `searches/` 和长期 `mechanisms/` 分层并存）。
- [funnel_config/](funnel_config/domains.json)：工作区默认配置模板（每次跑新版自动完整复制到当次 `runs/<ver>/config/`）。
- [flow.md](flow.md)：全局历史决策日志。
