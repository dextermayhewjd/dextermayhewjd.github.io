> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 多样性重排审计报告：`nemo-rl` (`NVIDIA-NeMo/RL`)

- **目标清单数**: 45 | **实际入选**: 45
- **重排变动度**: 捞上来 **22** 条，挤下去 **22** 条

## 1. Domain × 时间切片覆盖热力图

| Domain | `T1_early` | `T2_mid` | `T3_recent` | 合计 |
| :--- | --: | --: | --: | --: |
| `01-rollout-and-trajectory` (Rollout 与轨迹样本构建) | 0 | 1 | 9 | **10** |
| `02-async-scheduling-and-buffer` (异步调度、缓冲与长尾治理) | 1 | 0 | 8 | **9** |
| `03-training-and-consistency` (训练打包与训推一致性) | 4 | 5 | 22 | **31** |
| `04-weight-sync-and-low-precision` (权重同步与低精度闭环) | 0 | 1 | 10 | **11** |
| `05-engine-and-resource-abstraction` (执行引擎、资源拓扑与服务化) | 4 | 5 | 29 | **38** |
| `06-multimodal-and-omni` (多模态与全模态扩展（VLM / Omni）) | 2 | 0 | 4 | **6** |
| `07-observability-and-resilience` (千卡稳定性、容错与可观测性) | 1 | 0 | 3 | **4** |

## 2. 【边界变动】被重排规则捞上来的 PR（Top 10）

- `#2530` (原排 #49, score=0.7347, reason=`phaseD_top_arch_score`) — feat: PPO with MCore
- `#794` (原排 #51, score=0.7310, reason=`phaseC_time_floor:T1_early`) — feat: Create DTensorPolicyWorkerV2 to integrate nemo-automodel apis
- `#2420` (原排 #58, score=0.7208, reason=`phaseD_top_arch_score`) — feat(generation): add TensorRT-LLM rollout backend
- `#3266` (原排 #64, score=0.7113, reason=`phaseD_top_arch_score`) — feat(sc): setup + entrypoint
- `#3932` (原排 #66, score=0.7086, reason=`phaseD_top_arch_score`) — perf(sequence-packing): use CPU sequence boundaries
- `#4801` (原排 #67, score=0.7054, reason=`phaseD_top_arch_score`) — feat(megatron): dynamo switch and per-role engine layouts
- `#4979` (原排 #79, score=0.6875, reason=`phaseD_top_arch_score`) — feat(dynamo): serve NeMo-Gym through the Dynamo frontend
- `#3773` (原排 #81, score=0.6852, reason=`phaseD_top_arch_score`) — feat(sc): support PPO in single controller
- `#5115` (原排 #82, score=0.6851, reason=`phaseD_top_arch_score`) — feat(dynamo)!: Dynamo 1.8 nightly, high session cap, frontends across nodes
- `#4124` (原排 #86, score=0.6844, reason=`phaseD_top_arch_score`) — feat(cc): reconstruct training segments from ordinary rollout history

## 3. 【边界变动】被重排去重/配额挤下去的高分 PR（Top 10）

- `#2608` (原排 #3, score=0.8885, concepts=`nixl_ipc_p2p_weight_sync`) — feat: add checkpoint-engine refit interface and integrate NIXL
- `#4472` (原排 #12, score=0.8096, concepts=`multimodal_vlm_omni_rl`) — feat(vlm): support Super video RL data and model loading
- `#3480` (原排 #13, score=0.8034, concepts=`transfer_queue_buffer`) — feat(sc): recover replay buffer from native TQ checkpoints
- `#3837` (原排 #14, score=0.8018, concepts=`transfer_queue_buffer`) — feat(sc): gate-authoritative token capture via an external TransferQueue sink
- `#4191` (原排 #19, score=0.7944, concepts=`multimodal_vlm_omni_rl`) — feat(capture): capture vLLM VLM media alongside token deltas
- `#3898` (原排 #20, score=0.7937, concepts=`transfer_queue_buffer,nixl_ipc_p2p_weight_sync`) — feat(data-plane): add Mooncake storage checkpoints
- `#2957` (原排 #24, score=0.7778, concepts=`transfer_queue_buffer,multimodal_vlm_omni_rl`) — feat(vlm): route VLM GRPO through TQ trainer when data_plane.enabled
- `#3345` (原排 #25, score=0.7773, concepts=`multimodal_vlm_omni_rl`) — feat(mpo): add Nemotron Omni Nano and Super training
- `#4959` (原排 #26, score=0.7717, concepts=`transfer_queue_buffer`) — feat(ppo): privileged value on the SingleController
- `#3527` (原排 #28, score=0.7675, concepts=`transfer_queue_buffer,multimodal_vlm_omni_rl`) — feat(grpo): deduplicate multimodal payloads
