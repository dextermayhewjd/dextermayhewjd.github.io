> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 多样性重排审计报告：`verl` (`verl-project/verl`)

- **目标清单数**: 45 | **实际入选**: 45
- **重排变动度**: 捞上来 **16** 条，挤下去 **16** 条

## 1. Domain × 时间切片覆盖热力图

| Domain | `T1_early` | `T2_mid` | `T3_recent` | 合计 |
| :--- | --: | --: | --: | --: |
| `01-rollout-and-trajectory` (Rollout 与轨迹样本构建) | 3 | 7 | 21 | **31** |
| `02-async-scheduling-and-buffer` (异步调度、缓冲与长尾治理) | 2 | 3 | 6 | **11** |
| `03-training-and-consistency` (训练打包与训推一致性) | 4 | 7 | 17 | **28** |
| `04-weight-sync-and-low-precision` (权重同步与低精度闭环) | 0 | 3 | 7 | **10** |
| `05-engine-and-resource-abstraction` (执行引擎、资源拓扑与服务化) | 4 | 8 | 22 | **34** |
| `06-multimodal-and-omni` (多模态与全模态扩展（VLM / Omni）) | 0 | 0 | 5 | **5** |
| `07-observability-and-resilience` (千卡稳定性、容错与可观测性) | 1 | 1 | 1 | **3** |

## 2. 【边界变动】被重排规则捞上来的 PR（Top 10）

- `#4063` (原排 #59, score=0.7235, reason=`phaseD_top_arch_score`) — [megatron] feat: Integrate Megatron-Bridge and support LoRA/PEFT
- `#8026` (原排 #60, score=0.7229, reason=`phaseD_top_arch_score`) — [fsdp, trainer, cfg, doc, tests] feat: batch-invariant actor forward and sampler log-
- `#8578` (原排 #66, score=0.7179, reason=`phaseD_top_arch_score`) — [trainer, rollout] feat: share prompt preprocessing and TransferQueue storage across 
- `#4320` (原排 #68, score=0.7171, reason=`phaseB_domain_floor:07`) — [perf] feat: verl profiler system support Agent Loop scenario and integrate torch.pro
- `#7181` (原排 #72, score=0.7138, reason=`phaseD_top_arch_score`) — [megatron] feat: delta_sharded on Megatron-Bridge param mappings (TP+EP, hybrid-Mamba
- `#1037` (原排 #74, score=0.7120, reason=`phaseC_time_floor:T1_early`) — [sglang] feat: Add SGLang async multi-turn rollout with tool support
- `#4981` (原排 #75, score=0.7117, reason=`phaseD_top_arch_score`) — [megatron] feat: Support MTP training in SFT 
- `#1769` (原排 #79, score=0.7090, reason=`phaseC_time_floor:T1_early`) — [rollout] feat: ChatScheduler requests sglang fully async
- `#8827` (原排 #91, score=0.6979, reason=`phaseD_top_arch_score`) — [trainer, rollout, vllm] feat: transfer teacher hidden states for KL 
- `#8983` (原排 #93, score=0.6956, reason=`phaseD_top_arch_score`) — [BREAKING][algo, fsdp, megatron, cfg, doc] feat: score centering for the bypass PPO-c

## 3. 【边界变动】被重排去重/配额挤下去的高分 PR（Top 10）

- `#1138` (原排 #9, score=0.8596, concepts=`server_mode_rollout`) — [rollout] feat: introduce vLLM AsyncLLM to support multi-turn rollout
- `#9000` (原排 #14, score=0.8210, concepts=`server_mode_rollout,nixl_ipc_p2p_weight_sync`) — [fsdp, vllm, ckpt] feat: add Mooncake sparse weight resharding
- `#386` (原排 #22, score=0.7889, concepts=`multimodal_vlm_omni_rl`) — [feat] Initial support for VLMs, add Qwen2.5VL GRPO example
- `#2981` (原排 #23, score=0.7882, concepts=`server_mode_rollout,fully_async_and_staleness`) — [trainer, recipe] feat: fully async training recipe
- `#3496` (原排 #26, score=0.7805, concepts=`multimodal_vlm_omni_rl`) — [model] fix: refactor qwen2vl patches & support no-image input for fsdp
- `#6097` (原排 #28, score=0.7746, concepts=`fully_async_and_staleness`) — [tool, rollout] feat: Use SkipManager to uniformly manage the skipping schemes.
- `#6067` (原排 #31, score=0.7688, concepts=`fully_async_and_staleness`) — [BREAKING] [misc] refactor: deprecate workers, migrate to engines
- `#8323` (原排 #32, score=0.7687, concepts=`server_mode_rollout,nixl_ipc_p2p_weight_sync`) — [rollout, vllm, sglang, trtllm, cfg] feat: salt external KV caches by weight version 
- `#2124` (原排 #33, score=0.7680, concepts=`server_mode_rollout`) — [rollout] feat: add agent loop
- `#8978` (原排 #36, score=0.7630, concepts=`nixl_ipc_p2p_weight_sync`) — [BREAKING][worker, rollout, trainer, training_utils, tool, reward] refactor: reorgani
