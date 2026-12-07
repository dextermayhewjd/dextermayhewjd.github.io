> [← 返回 Post-Training Infra 导航页](../../../README.md) · [定向检索总表](../searches/README.md) · [长期精读总览](../../../mechanisms/README.md)

# Post-Training Infra · 概念级 PR 锚点库（`snapshots/2026-12-04`）

本目录按 **`domains.json` 的 32 个机制 ID（`01`–`07` Domain）** 为每个概念维护一份独立的跨框架 PR 锚点页（1 机制 = 1 文件），从 `2026-12-04` / `v1-baseline` 底座与多轮定向检索中提炼具体 **PR / Issue**，并按**工程子方向**聚类呈现。

---

## 一、三维度分层约定（Anchor / Search / Mechanism）

| 维度 | 目录位置 | 职责边界 | 本周期状态 |
| :--- | :--- | :--- | :---: |
| **维度一 · PR 锚点** | [`snapshots/2026-12-04/anchors/`](README.md)（本目录） | **1 概念 = 1 锚点页**，列出按工程子方向聚类的 PR/Issue、扩散基准或盲区来源，以及跨机制交叉点；随抓取周期沉淀 | **32 / 32 完备** |
| **维度二 · 跨机制联立调研** | [`snapshots/2026-12-04/searches/`](../searches/README.md) | 对跨机制组合问题（评估 + 复现 + 沙箱编排、Mega Kernel、无标签聚类、跨仓集体收敛、长序列/共卡/上下文压缩）做横向调研 | 5 篇主稿独立保留 |
| **维度三 · 长期源码精读** | [`mechanisms/`](../../../mechanisms/README.md) | 跨版本沉淀的机制心智模型、固定版本源码调用链与闭卷验收笔记；不与单周期 PR 清单混写 | 6 专题已建（4 已定稿 + 2 草稿） |

> **原始证据池**：所有 30 页引用到的 PR/Issue 编号、状态与仓库链接，均经本地抽取脚本从各仓全量 `raw/*.jsonl`、`runs/v1-baseline/` 及 `searches/*.md` 抽取并冻结在 `raw/<concept_id>.json`。

---

## 二、按 `01`–`07` Domain 分类的 PR 锚点索引（32 项）

### Domain 01 · Rollout 与轨迹样本构建（8 项）

| # | 机制（PR 锚点页） | 覆盖 | 底座 / 检索来源 | 子方向数 | 长期精读状态 |
| :-: | :--- | :---: | :--- | :-: | :--- |
| 1 | [外部 Agent Harness / 沙箱 / 工具环境](agent_sandbox_harness.md) | `9/9` | `v1-baseline` 扩散基准（189d） | 4 | [Agent Harness · 固定版本采证](../../../mechanisms/agent-sandbox-harness/README.md) |
| 2 | [Rollout 投机解码 / MTP 加速](speculative_decoding_rollout.md) | `8/9` | `v1-baseline` 扩散基准（182d） | 4 | — |
| 3 | [Prefix Cache 与会话亲和路由](prefix_cache_session_affinity.md) | `7/9` | `v1-baseline` 扩散基准（136d） | 3 | — |
| 4 | [TITO / Token 级连续轨迹](tito_token_continuity.md) | `5/9` | `v1-baseline` 扩散基准（185d） | 3 | [TITO 原子专题](../../../mechanisms/tito-token-continuity/README.md) |
| 5 | [Server Mode / 独立推理服务化](server_mode_rollout.md) | `5/9` | `v1-baseline` 扩散基准（264d） | 4 | — |
| 6 | [沙箱编排、限流与排障（Harbor/E2B/Daytona/ROCK）](sandbox_orchestration_governance.md) | `8/9` | [评估/复现/沙箱](../searches/2026-12-04-eval-repro-sandbox.md)（盲区） | 4 | — |
| 7 | [推理路由演进：PD 分离 / Dynamo / 自适应并发](pd_disaggregation_and_routing.md) | `4/9` | [无标签热点聚类](../searches/2026-12-04-unlabeled-cluster-discovery.md)（盲区） | 4 | — |
| 8 | [多轮环境状态、上下文压缩/溢出与工具容错](env_state_compaction_and_tool_fault_tolerance.md) | `6✅+1🚧` | [WeLM 专项检索](../searches/2026-12-07-welm-rl-infra-targets.md)（全量 raw） | 4 | — |

### Domain 02 · 异步调度、缓冲与长尾治理（3 项）

| # | 机制（PR 锚点页） | 覆盖 | 底座 / 检索来源 | 子方向数 | 长期精读状态 |
| :-: | :--- | :---: | :--- | :-: | :--- |
| 1 | [全异步解耦与 Staleness 控流](fully_async_and_staleness.md) | `8/9` | `v1-baseline` 扩散基准（144d） | 3 | — |
| 2 | [长尾中断续跑（Partial Rollout / APRIL / Abort）](partial_rollout_abort.md) | `7/9` | `v1-baseline` 扩散基准（270d） | 4 | — |
| 3 | [独立异步缓冲队列（TransferQueue / ReplayBuffer）](transfer_queue_buffer.md) | `6/9` | `v1-baseline` 扩散基准（294d） | 4 | [Transfer Queue 精读](../../../mechanisms/transfer-queue/README.md) |

### Domain 03 · 训练打包与训推一致性（8 项）

| # | 机制（PR 锚点页） | 覆盖 | 底座 / 检索来源 | 子方向数 | 长期精读状态 |
| :-: | :--- | :---: | :--- | :-: | :--- |
| 1 | [Remove Padding / 变长序列打包](sequence_packing_varlen.md) | `8/9` | `v1-baseline` 扩散基准（231d） | 3 | — |
| 2 | [On-Policy Distillation（OPD）](on_policy_distillation_opd.md) | `8/9` | `v1-baseline` 扩散基准（67d） | 3 | — |
| 3 | [MoE 路由重放（R2 / R3）](moe_routing_replay_r2_r3.md) | `7/9` | `v1-baseline` 扩散基准（156d） | 3 | — |
| 4 | [训推分布对齐（Mismatch / TIS / MIS / TOP）](train_infer_mismatch_tis_top.md) | `5/9` | `v1-baseline` 扩散基准（95d） | 3 | — |
| 5 | [RL 专用融合 Kernel（Fused Logprob / MoE Overlap / NVFP4）](fused_rl_kernels.md) | `5✅+1🚧` | [Mega Kernel 与融合算子](../searches/2026-12-04-mega-kernel-and-fused-ops.md)（盲区） | 3 | — |
| 6 | [Score Centering + Bounded Sampling-Support Replay](score_centering_and_sampling_replay.md) | `5/9` | [无标签热点聚类](../searches/2026-12-04-unlabeled-cluster-discovery.md)（盲区） | 3 | — |
| 7 | [Shared-Prefix Packing / Tree Training（共享前缀树状训练）](shared_prefix_tree_training.md) | `1✅+1🚧` | [无标签热点聚类](../searches/2026-12-04-unlabeled-cluster-discovery.md)（盲区） | 2 | — |
| 8 | [长序列并行与显存治理（CP / Ulysses / Chunked Logprobs / Dynamic Batch）](long_context_cp_and_chunked_loss.md) | `9/9` | [WeLM 专项检索](../searches/2026-12-07-welm-rl-infra-targets.md)（全量 raw） | 4 | — |

### Domain 04 · 权重同步与低精度闭环（4 项）

| # | 机制（PR 锚点页） | 覆盖 | 底座 / 检索来源 | 子方向数 | 长期精读状态 |
| :-: | :--- | :---: | :--- | :-: | :--- |
| 1 | [NIXL / CUDA IPC / P2P 零拷贝权重传输](nixl_ipc_p2p_weight_sync.md) | `8/9` | `v1-baseline` 扩散基准（145d） | 3 | — |
| 2 | [FP8 / NVFP4 / QAT 训推低精度闭环](fp8_fp4_qat_low_precision.md) | `8/9` | `v1-baseline` 扩散基准（91d） | 3 | — |
| 3 | [LoRA 在线发布 / Multi-LoRA RL](lora_online_serving_rl.md) | `7/9` | `v1-baseline` 扩散基准（91d） | 3 | — |
| 4 | [增量/差分权重同步（Delta / DTE / DCS）](delta_incremental_weight_sync.md) | `5/9` | `v1-baseline` 扩散基准（64d） | 3 | [Delta Weight Sync 精读](../../../mechanisms/delta-weight-sync/README.md) |

### Domain 05 · 执行引擎、资源拓扑与服务化（4 项）

| # | 机制（PR 锚点页） | 覆盖 | 底座 / 检索来源 | 子方向数 | 长期精读状态 |
| :-: | :--- | :---: | :--- | :-: | :--- |
| 1 | [FSDP2 / TorchTitan / DTensor 现代 PyTorch 后端](fsdp2_torchtitan_backend.md) | `8/9` | `v1-baseline` 扩散基准（160d） | 4 | — |
| 2 | [Tinker API / 训练服务化接口](tinker_training_service_api.md) | `4/9` | `v1-baseline` 扩散基准（342d） | 3 | — |
| 3 | [CPU / Disk Offload、训推共卡调度与 GPU 性能剖析](offload_and_colocation_scheduling.md) | `8✅+1🚧` | [WeLM 专项检索](../searches/2026-12-07-welm-rl-infra-targets.md)（全量 raw 复核） | 4 | — |
| 4 | [Megatron-Bridge 统一桥接 + QSA / Chunked Loss](megatron_bridge_unified_adapter.md) | `4/9` | [无标签热点聚类](../searches/2026-12-04-unlabeled-cluster-discovery.md)（盲区） | 3 | — |

### Domain 06 · 多模态与全模态扩展（VLM / Omni）（1 项）

| # | 机制（PR 锚点页） | 覆盖 | 底座 / 检索来源 | 子方向数 | 长期精读状态 |
| :-: | :--- | :---: | :--- | :-: | :--- |
| 1 | [VLM / Omni 全模态 RL 训练闭环](multimodal_vlm_omni_rl.md) | `9/9` | `v1-baseline` 扩散基准（209d） | 3 | — |

### Domain 07 · 千卡稳定性、容错与可观测性（4 项）

| # | 机制（PR 锚点页） | 覆盖 | 底座 / 检索来源 | 子方向数 | 长期精读状态 |
| :-: | :--- | :---: | :--- | :-: | :--- |
| 1 | [Straggler 诊断与弹性容错恢复](straggler_fault_tolerance.md) | `5/9` | `v1-baseline` 扩散基准（343d） | 3 | — |
| 2 | [实验复现与全链路 Trace / 可观测性](repro_and_observability_trace.md) | `8/9` | [评估/复现/沙箱](../searches/2026-12-04-eval-repro-sandbox.md)（盲区） | 3 | [Trace 与复现草稿](../../../mechanisms/repro-and-observability-trace/README.md) |
| 3 | [自动化评估体系（异步 Eval Fleet / Eval CLI / Verifier & Judge）](automated_eval_and_judge.md) | `6✅+1🚧` | [评估/复现/沙箱](../searches/2026-12-04-eval-repro-sandbox.md)（盲区） | 3 | [自动化评估草稿](../../../mechanisms/automated-eval-and-judge/README.md) |
| 4 | [In-Flight Rollout Checkpoint / Rollback & 前缀恢复](inflight_rollout_recovery.md) | `4/9` | [无标签热点聚类](../searches/2026-12-04-unlabeled-cluster-discovery.md)（盲区） | 3 | — |
