> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 多样性重排审计报告：`miles` (`radixark/miles`)

- **目标清单数**: 45 | **实际入选**: 45
- **重排变动度**: 捞上来 **14** 条，挤下去 **14** 条

## 1. Domain × 时间切片覆盖热力图

| Domain | `T1_early` | `T2_mid` | `T3_recent` | 合计 |
| :--- | --: | --: | --: | --: |
| `01-rollout-and-trajectory` (Rollout 与轨迹样本构建) | 5 | 6 | 20 | **31** |
| `02-async-scheduling-and-buffer` (异步调度、缓冲与长尾治理) | 0 | 0 | 5 | **5** |
| `03-training-and-consistency` (训练打包与训推一致性) | 2 | 2 | 6 | **10** |
| `04-weight-sync-and-low-precision` (权重同步与低精度闭环) | 3 | 3 | 16 | **22** |
| `05-engine-and-resource-abstraction` (执行引擎、资源拓扑与服务化) | 6 | 3 | 15 | **24** |
| `06-multimodal-and-omni` (多模态与全模态扩展（VLM / Omni）) | 1 | 1 | 1 | **3** |
| `07-observability-and-resilience` (千卡稳定性、容错与可观测性) | 0 | 1 | 2 | **3** |

## 2. 【边界变动】被重排规则捞上来的 PR（Top 10）

- `#426` (原排 #56, score=0.7422, reason=`phaseB_domain_floor:06`) — [squashed] Support VLM Multi-turn Training with Megatron, Support INT4 training, bug 
- `#3741` (原排 #59, score=0.7359, reason=`phaseD_top_arch_score`) — perf(loss): fused Triton log-prob + entropy op (--log-probs-backend fused)
- `#5130` (原排 #63, score=0.7318, reason=`phaseD_top_arch_score`) — Bump sglang to v1.0.0
- `#4035` (原排 #66, score=0.7264, reason=`phaseD_top_arch_score`) — Decode both R3 payload formats, keep narrow rows, fetch only new rows per turn
- `#784` (原排 #67, score=0.7206, reason=`phaseC_time_floor:T2_mid`) — [rollout] (4.3/N) Integrate TITO main logic into generations and fix uts.
- `#3476` (原排 #69, score=0.7203, reason=`phaseB_domain_floor:07`) — Declare Miles argument categories with explicit Arg metadata
- `#3354` (原排 #70, score=0.7197, reason=`phaseD_top_arch_score`) — [Sampling Replay] Bounded sampling-support replay
- `#2030` (原排 #80, score=0.7087, reason=`phaseB_domain_floor:07`) — [async] async data buffer: unified filters and better observability
- `#623` (原排 #82, score=0.7069, reason=`phaseD_top_arch_score`) — [feat] glm-4.7-flash support with r3+mtp ci
- `#1792` (原排 #87, score=0.7035, reason=`phaseD_top_arch_score`) — Native LoRA for raw mode (miles/backends/megatron_utils/lora/native)

## 3. 【边界变动】被重排去重/配额挤下去的高分 PR（Top 10）

- `#1469` (原排 #5, score=0.8703, concepts=`fsdp2_torchtitan_backend`) — [fsdp] fsdp backend fix
- `#4589` (原排 #15, score=0.8213, concepts=`fsdp2_torchtitan_backend`) — [TPU] Weight sync over ICI for a trainer and engine sharing one slice (--update-weigh
- `#4703` (原排 #18, score=0.8119, concepts=`moe_routing_replay_r2_r3,fsdp2_torchtitan_backend`) — TPU: train Qwen3.5 / Qwen3.6 / Qwen3.8 with torchtitan, with a launcher and TPU CI
- `#4724` (原排 #23, score=0.8012, concepts=`fsdp2_torchtitan_backend`) — TPU trainer: compile the first step while the engine starts (--compile-warmup)
- `#2851` (原排 #24, score=0.7996, concepts=`agent_sandbox_harness`) — Let agents outside the cluster reach session servers on more than one host
- `#3995` (原排 #27, score=0.7972, concepts=`fsdp2_torchtitan_backend`) — torchtitan: full-parameter GLM-5.3-Flash on 4×8 H200 with CPU offload and NVMe-backed
- `#4150` (原排 #30, score=0.7929, concepts=`agent_sandbox_harness`) — dashboard: lightweight sandbox health monitor
- `#810` (原排 #38, score=0.7673, concepts=`agent_sandbox_harness`) — [rollout] (5/N) Decouple session server out of miles router
- `#4613` (原排 #41, score=0.7644, concepts=`fully_async_and_staleness`) — Add --rollout-data-reset-on-load to resume a run with different training datasets
- `#2841` (原排 #43, score=0.7606, concepts=`lora_online_serving_rl,tinker_training_service_api`) — [multi-lora v2 2/7] Per-batch loss selection and Tinker losses
