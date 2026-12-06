> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 多样性重排审计报告：`prime-rl` (`PrimeIntellect-ai/prime-rl`)

- **目标清单数**: 45 | **实际入选**: 45
- **重排变动度**: 捞上来 **13** 条，挤下去 **13** 条

## 1. Domain × 时间切片覆盖热力图

| Domain | `T1_early` | `T2_mid` | `T3_recent` | 合计 |
| :--- | --: | --: | --: | --: |
| `01-rollout-and-trajectory` (Rollout 与轨迹样本构建) | 1 | 3 | 7 | **11** |
| `02-async-scheduling-and-buffer` (异步调度、缓冲与长尾治理) | 0 | 4 | 5 | **9** |
| `03-training-and-consistency` (训练打包与训推一致性) | 1 | 2 | 7 | **10** |
| `04-weight-sync-and-low-precision` (权重同步与低精度闭环) | 0 | 2 | 9 | **11** |
| `05-engine-and-resource-abstraction` (执行引擎、资源拓扑与服务化) | 3 | 2 | 13 | **18** |
| `06-multimodal-and-omni` (多模态与全模态扩展（VLM / Omni）) | 1 | 1 | 3 | **5** |
| `07-observability-and-resilience` (千卡稳定性、容错与可观测性) | 0 | 1 | 4 | **5** |

## 2. 【边界变动】被重排规则捞上来的 PR（Top 10）

- `#3840` (原排 #73, score=0.6175, reason=`phaseD_top_arch_score`) — refactor: MFU as torchtitan computes it; relative packing cost
- `#4297` (原排 #74, score=0.6174, reason=`phaseD_top_arch_score`) — feat(transport): retain shipped rollouts until a trainer checkpoint covers them
- `#2053` (原排 #123, score=0.5762, reason=`phaseC_time_floor:T2_mid`) — SFT distillation: bug fixes, VLM support, and pretokenization optimization
- `#2436` (原排 #166, score=0.5499, reason=`phaseB_domain_floor:07`) — feat(renderer): expose preserve_*_thinking flags in RendererConfig
- `#1299` (原排 #172, score=0.5451, reason=`phaseC_time_floor:T2_mid`) — Decouple weight checkpointing and broadcasting
- `#650` (原排 #200, score=0.5304, reason=`phaseC_time_floor:T1_early`) — [feat] expert parallel trainer
- `#185` (原排 #201, score=0.5304, reason=`phaseC_time_floor:T1_early`) — sequence packing 
- `#649` (原排 #202, score=0.5304, reason=`phaseC_time_floor:T1_early`) — Reorganize environments into standalone modules
- `#1859` (原排 #206, score=0.5287, reason=`phaseC_time_floor:T2_mid`) — unify rl and sft slurm entrypoints to enable single-node slurm deployments
- `#2278` (原排 #245, score=0.5147, reason=`phaseB_domain_floor:07`) — feat: per-model client-side renderers for RL rollouts (+ /v1/generate)

## 3. 【边界变动】被重排去重/配额挤下去的高分 PR（Top 10）

- `#3261` (原排 #4, score=0.7894, concepts=`on_policy_distillation_opd`) — feat(orchestrator): add composable curricula
- `#4747` (原排 #14, score=0.7215, concepts=`on_policy_distillation_opd`) — feat(env): a per-replica sample server holds the samples and scores them
- `#3434` (原排 #21, score=0.7015, concepts=`multimodal_vlm_omni_rl`) — feat(models): add native Qwen3.8 Flash Next
- `#4181` (原排 #30, score=0.6722, concepts=`multimodal_vlm_omni_rl`) — feat(models): add native Muse Glimmer text training
- `#4072` (原排 #39, score=0.6558, concepts=`multimodal_vlm_omni_rl`) — feat(models): GLM-5.3 Flash text model (glm5_next)
- `#4684` (原排 #40, score=0.6543, concepts=`nixl_ipc_p2p_weight_sync`) — feat(inference): spill idle turns' KV from decode to a Mooncake store under bidirecti
- `#4484` (原排 #41, score=0.6543, concepts=`nixl_ipc_p2p_weight_sync`) — feat(eplb): place experts from the trainer's routing counts at weight updates
- `#3916` (原排 #43, score=0.6509, concepts=`multimodal_vlm_omni_rl`) — Add Qwen 3-8 flash multimodal support
- `#3788` (原排 #45, score=0.6487, concepts=`nixl_ipc_p2p_weight_sync`) — refactor(configs): define the weight-broadcast config once
- `#3060` (原排 #65, score=0.6235, concepts=`nixl_ipc_p2p_weight_sync`) — feat(weight-transfer): add NIXL + ModelExpress synchronization
