> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 多样性重排审计报告：`skyrl` (`skyrl-project/SkyRL`)

- **目标清单数**: 45 | **实际入选**: 45
- **重排变动度**: 捞上来 **16** 条，挤下去 **16** 条

## 1. Domain × 时间切片覆盖热力图

| Domain | `T1_early` | `T2_mid` | `T3_recent` | 合计 |
| :--- | --: | --: | --: | --: |
| `01-rollout-and-trajectory` (Rollout 与轨迹样本构建) | 1 | 2 | 5 | **8** |
| `02-async-scheduling-and-buffer` (异步调度、缓冲与长尾治理) | 2 | 6 | 5 | **13** |
| `03-training-and-consistency` (训练打包与训推一致性) | 1 | 4 | 6 | **11** |
| `04-weight-sync-and-low-precision` (权重同步与低精度闭环) | 0 | 2 | 11 | **13** |
| `05-engine-and-resource-abstraction` (执行引擎、资源拓扑与服务化) | 5 | 10 | 21 | **36** |
| `06-multimodal-and-omni` (多模态与全模态扩展（VLM / Omni）) | 0 | 2 | 1 | **3** |
| `07-observability-and-resilience` (千卡稳定性、容错与可观测性) | 1 | 0 | 2 | **3** |

## 2. 【边界变动】被重排规则捞上来的 PR（Top 10）

- `#260` (原排 #59, score=0.6509, reason=`phaseC_time_floor:T1_early`) — [Generator][HTTP] Support /completion endpoint for token-in-token-out
- `#849` (原排 #60, score=0.6508, reason=`phaseD_top_arch_score`) — [skyrl-train] Refactor TIS to use more comprehensive off policy correction config
- `#1467` (原排 #61, score=0.6505, reason=`phaseD_top_arch_score`) — [feat][train] Add prefill-decode disaggregation support and refactor vLLMRouter
- `#2357` (原排 #62, score=0.6495, reason=`phaseB_domain_floor:06`) — [megatron][vlm] Allow sequence packing for VLMs incl. Qwen3.5-VL (CP=1)
- `#388` (原排 #71, score=0.6397, reason=`phaseC_time_floor:T1_early`) — Add tx to the SkyRL repository
- `#2190` (原排 #73, score=0.6369, reason=`phaseB_domain_floor:07`) — [feat][tinker] Enable torch profiling on a running Tinker server
- `#2513` (原排 #84, score=0.6296, reason=`phaseD_top_arch_score`) — [megatron][vllm] Qwen3.8-Flash-Next (qwen4_exp) support: Megatron bridge, QSA sparse 
- `#2311` (原排 #87, score=0.6276, reason=`phaseD_top_arch_score`) — feat(opd): Support Launching Teacher Models
- `#2237` (原排 #93, score=0.6230, reason=`phaseD_top_arch_score`) — feat(sample-support): capture the sampler's bounded support and trace it across turns
- `#2567` (原排 #108, score=0.6106, reason=`phaseD_top_arch_score`) — [megatron] DeepSeek-V4.1-Flash (text only) model support

## 3. 【边界变动】被重排去重/配额挤下去的高分 PR（Top 10）

- `#2685` (原排 #17, score=0.7430, concepts=`fp8_fp4_qat_low_precision`) — [megatron] Fused sm_100 NVFP4 round-trip kernels for expert_nvfp4
- `#2072` (原排 #19, score=0.7371, concepts=`fp8_fp4_qat_low_precision,multimodal_vlm_omni_rl`) — FP8 RL MXFP8 Weight Sync
- `#2757` (原排 #20, score=0.7359, concepts=`fp8_fp4_qat_low_precision`) — [megatron] KV cache QAT for absorbed-MLA (DSA) attention, with 4/6 and stochastic rou
- `#2347` (原排 #22, score=0.7204, concepts=`fp8_fp4_qat_low_precision`) — [megatron] GLM-5.3 (glm_moe_dsa) with FP8 TP8 vLLM rollouts: LoRA and full-FT DAPO re
- `#2699` (原排 #23, score=0.7200, concepts=`fully_async_and_staleness`) — [skyrl-train] Store a generated group's payloads in the Ray object store
- `#2340` (原排 #28, score=0.7167, concepts=`transfer_queue_buffer`) — [skyrl-train] Normalize RL losses once per optimizer step, independent of microbatch 
- `#1636` (原排 #30, score=0.7133, concepts=`fully_async_and_staleness`) — [feat] Add prometheus logging to new inference, add vllm metrics to wandb 
- `#176` (原排 #33, score=0.7066, concepts=`fp8_fp4_qat_low_precision`) — [FlashRL N/N] Support Int-8 Rollouts
- `#2484` (原排 #34, score=0.7030, concepts=`fully_async_and_staleness`) — [skyrl-train] Score centering over the recorded sample support
- `#1296` (原排 #36, score=0.7001, concepts=`fully_async_and_staleness`) — [BREAKING][skyrl-train] Implement loss reduction via advantage normalization and fix 
