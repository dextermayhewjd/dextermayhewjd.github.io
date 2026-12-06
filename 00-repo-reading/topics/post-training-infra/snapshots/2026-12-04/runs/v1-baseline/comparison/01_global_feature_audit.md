> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../config/ranking_policy.json) · 元信息：[run_meta.md](../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../README.md)

# Stage 1 全局特征工程审计报告

- **耗时**: 87.91s | **框架数**: 9

## 一、各仓库基础特征覆盖总览

| 框架 | 总 PR | 核心非噪音 PR (%) | Review 覆盖率 | Rename追踪后存活率 | 显式 RFC PR | 竞标组 PR | 墓地候选 PR |
| :--- | --: | --: | --: | --: | --: | --: | --: |
| `verl` | 5985 | 4009 (67.0%) | 80.1% | 59.5% | 93 | 466 | 154 |
| `slime` | 2031 | 1377 (67.8%) | 15.2% | 65.0% | 2 | 52 | 52 |
| `miles` | 4783 | 3306 (69.1%) | 84.2% | 92.9% | 23 | 892 | 71 |
| `areal` | 1583 | 1123 (70.9%) | 76.1% | 89.3% | 25 | 108 | 38 |
| `roll` | 284 | 142 (50.0%) | 8.8% | 74.3% | 5 | 7 | 5 |
| `skyrl` | 2364 | 1843 (78.0%) | 87.1% | 60.3% | 23 | 110 | 61 |
| `relax` | 698 | 482 (69.1%) | 85.4% | 98.3% | 33 | 157 | 7 |
| `nemo-rl` | 4269 | 2584 (60.5%) | 66.4% | 92.2% | 6 | 261 | 63 |
| `prime-rl` | 4520 | 3559 (78.7%) | 67.1% | 63.7% | 5 | 93 | 102 |

## 二、Domain 探针命中矩阵（核查是否存在领域词表盲区）

| Domain | `verl` | `slime` | `miles` | `areal` | `roll` | `skyrl` | `relax` | `nemo-rl` | `prime-rl` | 合计 |
| :--- | --: | --: | --: | --: | --: | --: | --: | --: | --: | --: |
| `01-rollout-and-trajectory` (Rollout 与轨迹样本构建) | 3801 | 849 | 2174 | 517 | 70 | 524 | 382 | 1027 | 1109 | **10453** |
| `02-async-scheduling-and-buffer` (异步调度、缓冲与长尾治理) | 2850 | 221 | 720 | 300 | 43 | 503 | 223 | 1041 | 592 | **6493** |
| `03-training-and-consistency` (训练打包与训推一致性) | 1914 | 273 | 836 | 382 | 36 | 449 | 201 | 1726 | 819 | **6636** |
| `04-weight-sync-and-low-precision` (权重同步与低精度闭环) | 880 | 278 | 1143 | 163 | 20 | 571 | 164 | 855 | 748 | **4822** |
| `05-engine-and-resource-abstraction` (执行引擎、资源拓扑与服务化) | 4222 | 691 | 2153 | 641 | 71 | 1623 | 446 | 2505 | 1501 | **13853** |
| `06-multimodal-and-omni` (多模态与全模态扩展（VLM / Omni）) | 492 | 96 | 177 | 192 | 26 | 107 | 201 | 318 | 380 | **1989** |
| `07-observability-and-resilience` (千卡稳定性、容错与可观测性) | 258 | 100 | 332 | 64 | 5 | 76 | 100 | 235 | 261 | **1431** |

## 三、20 个关键概念跨仓精准命中矩阵（`primary_concepts`：标题/标签/核心路径）

| 概念 | 归属 Domain | `verl` | `slime` | `miles` | `areal` | `roll` | `skyrl` | `relax` | `nemo-rl` | `prime-rl` | 命中仓数 |
| :--- | :--- | --: | --: | --: | --: | --: | --: | --: | --: | --: | --: |
| `server_mode_rollout` (Server Mode / 独立推理服务化) | `01` | 418 | 8 | 113 | 65 | 1 | 1 | 4 | 0 | 2 | **8/9** |
| `tito_token_continuity` (TITO / Token 级连续轨迹) | `01` | 30 | 7 | 83 | 0 | 0 | 18 | 0 | 2 | 6 | **6/9** |
| `prefix_cache_session_affinity` (Prefix Cache 与会话亲和路由) | `01` | 6 | 5 | 6 | 5 | 0 | 6 | 2 | 3 | 8 | **8/9** |
| `agent_sandbox_harness` (外部 Agent Harness / 沙箱 / 工具环境) | `01` | 51 | 25 | 185 | 33 | 4 | 90 | 3 | 21 | 31 | **9/9** |
| `speculative_decoding_rollout` (Rollout 投机解码 / MTP 加速) | `01` | 49 | 38 | 36 | 12 | 1 | 28 | 23 | 43 | 7 | **9/9** |
| `fully_async_and_staleness` (全异步解耦与 Staleness 控流) | `02` | 256 | 25 | 116 | 10 | 0 | 113 | 4 | 12 | 14 | **8/9** |
| `partial_rollout_abort` (长尾中断续跑（Partial Rollout / APRIL / Abort）) | `02` | 15 | 18 | 8 | 2 | 0 | 2 | 1 | 4 | 0 | **7/9** |
| `transfer_queue_buffer` (独立异步缓冲队列（TransferQueue / ReplayBuffer）) | `02` | 97 | 6 | 6 | 0 | 0 | 28 | 3 | 155 | 4 | **7/9** |
| `sequence_packing_varlen` (Remove Padding / 变长序列打包) | `03` | 44 | 5 | 8 | 9 | 8 | 10 | 0 | 40 | 12 | **8/9** |
| `moe_routing_replay_r2_r3` (MoE 路由重放（R2 / R3）) | `03` | 18 | 21 | 41 | 3 | 0 | 22 | 4 | 12 | 7 | **8/9** |
| `train_infer_mismatch_tis_top` (训推分布对齐（Mismatch / TIS / MIS / TOP）) | `03` | 19 | 3 | 1 | 3 | 0 | 2 | 0 | 5 | 1 | **7/9** |
| `on_policy_distillation_opd` (On-Policy Distillation（OPD）) | `03` | 40 | 27 | 44 | 7 | 1 | 19 | 36 | 36 | 33 | **9/9** |
| `delta_incremental_weight_sync` (增量/差分权重同步（Delta / DTE / DCS）) | `04` | 14 | 14 | 21 | 3 | 0 | 3 | 2 | 0 | 1 | **7/9** |
| `nixl_ipc_p2p_weight_sync` (NIXL / CUDA IPC / P2P 零拷贝权重传输) | `04` | 146 | 9 | 81 | 3 | 2 | 41 | 12 | 47 | 81 | **9/9** |
| `fp8_fp4_qat_low_precision` (FP8 / NVFP4 / QAT 训推低精度闭环) | `04` | 87 | 35 | 78 | 8 | 1 | 40 | 6 | 117 | 86 | **9/9** |
| `lora_online_serving_rl` (LoRA 在线发布 / Multi-LoRA RL) | `04` | 20 | 0 | 158 | 6 | 1 | 46 | 3 | 2 | 18 | **8/9** |
| `fsdp2_torchtitan_backend` (FSDP2 / TorchTitan / DTensor 现代 PyTorch 后端) | `05` | 136 | 7 | 80 | 5 | 8 | 12 | 0 | 144 | 13 | **8/9** |
| `tinker_training_service_api` (Tinker API / 训练服务化接口) | `05` | 4 | 0 | 65 | 38 | 0 | 447 | 0 | 0 | 0 | **4/9** |
| `multimodal_vlm_omni_rl` (VLM / Omni 全模态 RL 训练闭环) | `06` | 281 | 64 | 43 | 62 | 20 | 38 | 38 | 152 | 97 | **9/9** |
| `straggler_fault_tolerance` (Straggler 诊断与弹性容错恢复) | `07` | 4 | 9 | 40 | 0 | 0 | 2 | 6 | 22 | 0 | **6/9** |
