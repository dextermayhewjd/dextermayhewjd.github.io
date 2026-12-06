> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 多样性重排审计报告：`areal` (`areal-project/AReaL`)

- **目标清单数**: 45 | **实际入选**: 45
- **重排变动度**: 捞上来 **14** 条，挤下去 **14** 条

## 1. Domain × 时间切片覆盖热力图

| Domain | `T1_early` | `T2_mid` | `T3_recent` | 合计 |
| :--- | --: | --: | --: | --: |
| `01-rollout-and-trajectory` (Rollout 与轨迹样本构建) | 0 | 2 | 11 | **13** |
| `02-async-scheduling-and-buffer` (异步调度、缓冲与长尾治理) | 2 | 3 | 7 | **12** |
| `03-training-and-consistency` (训练打包与训推一致性) | 1 | 6 | 7 | **14** |
| `04-weight-sync-and-low-precision` (权重同步与低精度闭环) | 1 | 4 | 2 | **7** |
| `05-engine-and-resource-abstraction` (执行引擎、资源拓扑与服务化) | 2 | 12 | 7 | **21** |
| `06-multimodal-and-omni` (多模态与全模态扩展（VLM / Omni）) | 1 | 1 | 3 | **5** |
| `07-observability-and-resilience` (千卡稳定性、容错与可观测性) | 0 | 4 | 0 | **4** |

## 2. 【边界变动】被重排规则捞上来的 PR（Top 10）

- `#884` (原排 #56, score=0.6385, reason=`phaseD_top_arch_score`) — feat: correct routed_experts from sglang(trick of routing_replay)
- `#1923` (原排 #58, score=0.6359, reason=`phaseD_top_arch_score`) — fix: stabilize colocated MTP weight recovery and backend routing
- `#445` (原排 #59, score=0.6327, reason=`phaseD_top_arch_score`) — refactor: merge duplicate codes in SGLang/vLLM engines
- `#1563` (原排 #60, score=0.6323, reason=`phaseD_top_arch_score`) — fix(rollout): train safely on incomplete groups
- `#351` (原排 #62, score=0.6290, reason=`phaseC_time_floor:T1_early`) — feat: support NPU and vLLM
- `#804` (原排 #66, score=0.6187, reason=`phaseD_top_arch_score`) — [Feature] Tree training support (Megatron Engine) for agentic RL training
- `#1310` (原排 #67, score=0.6186, reason=`phaseD_top_arch_score`) — feat(awex): add colocated CUDA IPC weight transfer
- `#925` (原排 #71, score=0.6183, reason=`phaseD_top_arch_score`) — refactor(utils): reorganize domain-specific utils into natural homes
- `#154` (原排 #73, score=0.6179, reason=`phaseC_time_floor:T1_early`) — Refactor stage #1: AReaL-lite
- `#1120` (原排 #75, score=0.6132, reason=`phaseD_top_arch_score`) — feat(infra): add distributed data loading service

## 3. 【边界变动】被重排去重/配额挤下去的高分 PR（Top 10）

- `#829` (原排 #5, score=0.8056, concepts=`server_mode_rollout`) — refactor(openai): modularize proxy architecture and add inline mode
- `#1751` (原排 #12, score=0.7383, concepts=`server_mode_rollout`) — feat(models): support Qwen Flash Next vision and chunked training
- `#1797` (原排 #14, score=0.7289, concepts=`server_mode_rollout`) — feat(trainer): add score centering for off-policy RL
- `#817` (原排 #18, score=0.7049, concepts=`multimodal_vlm_omni_rl`) — feat(archon): add Context Parallelism (Ulysses SP) support
- `#470` (原排 #19, score=0.6961, concepts=`agent_sandbox_harness`) — [FEAT] integrates openai-agents
- `#1265` (原排 #22, score=0.6839, concepts=`server_mode_rollout`) — refactor(service): rename service controllers and unify service controller configs
- `#771` (原排 #24, score=0.6794, concepts=`agent_sandbox_harness`) — feat: improve logging
- `#248` (原排 #29, score=0.6704, concepts=`agent_sandbox_harness`) — feat: support openai-compatible rollout and add an unittest for prepare_mb_list
- `#557` (原排 #35, score=0.6623, concepts=`multimodal_vlm_omni_rl`) — [FEAT] Add Qwen3-VL model support for fsdp
- `#1643` (原排 #37, score=0.6615, concepts=`server_mode_rollout,multimodal_vlm_omni_rl`) — feat(vllm): support exact multimodal proxy rollouts
