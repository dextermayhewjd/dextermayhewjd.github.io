> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 多样性重排审计报告：`slime` (`THUDM/slime`)

- **目标清单数**: 45 | **实际入选**: 45
- **重排变动度**: 捞上来 **9** 条，挤下去 **9** 条

## 1. Domain × 时间切片覆盖热力图

| Domain | `T1_early` | `T2_mid` | `T3_recent` | 合计 |
| :--- | --: | --: | --: | --: |
| `01-rollout-and-trajectory` (Rollout 与轨迹样本构建) | 14 | 7 | 18 | **39** |
| `02-async-scheduling-and-buffer` (异步调度、缓冲与长尾治理) | 2 | 0 | 6 | **8** |
| `03-training-and-consistency` (训练打包与训推一致性) | 4 | 2 | 3 | **9** |
| `04-weight-sync-and-low-precision` (权重同步与低精度闭环) | 6 | 1 | 8 | **15** |
| `05-engine-and-resource-abstraction` (执行引擎、资源拓扑与服务化) | 8 | 3 | 7 | **18** |
| `06-multimodal-and-omni` (多模态与全模态扩展（VLM / Omni）) | 2 | 2 | 0 | **4** |
| `07-observability-and-resilience` (千卡稳定性、容错与可观测性) | 1 | 1 | 8 | **10** |

## 2. 【边界变动】被重排规则捞上来的 PR（Top 10）

- `#2457` (原排 #67, score=0.5592, reason=`phaseA_cold_start_frontier`) — Add sunabako agent E2E and align top-p score centering
- `#2482` (原排 #69, score=0.5553, reason=`phaseD_top_arch_score`) — Rewind Straw checkpoints in place with dataset cursor fallback
- `#2405` (原排 #70, score=0.5550, reason=`phaseD_top_arch_score`) — [slime] Support score centering
- `#1856` (原排 #73, score=0.5489, reason=`phaseD_top_arch_score`) — refactor/ppo
- `#357` (原排 #74, score=0.5486, reason=`phaseD_top_arch_score`) — [FSDP] optimize: fix FSDP memory overhead
- `#2432` (原排 #75, score=0.5473, reason=`phaseD_top_arch_score`) — Remove obsolete Straw queue limits
- `#1956` (原排 #76, score=0.5462, reason=`phaseD_top_arch_score`) — Add slime/agent/ and move sandbox impl inside
- `#1390` (原排 #78, score=0.5440, reason=`phaseD_top_arch_score`) — [refactor] refactor int4 qat code
- `#76` (原排 #79, score=0.5435, reason=`phaseD_top_arch_score`) — refactor: extract a TrainRayActor base class

## 3. 【边界变动】被重排去重/配额挤下去的高分 PR（Top 10）

- `#2016` (原排 #10, score=0.7254, concepts=`fully_async_and_staleness`) — Fully support --rollout-external-engine-addrs
- `#387` (原排 #33, score=0.6461, concepts=`moe_routing_replay_r2_r3`) — [feat] add --use-routing-replay
- `#2407` (原排 #40, score=0.6147, concepts=`fully_async_and_staleness`) — Remove obsolete rollout global dataset flag
- `#2220` (原排 #48, score=0.5964, concepts=`delta_incremental_weight_sync`) — Optimize update weight
- `#1123` (原排 #51, score=0.5880, concepts=`multimodal_vlm_omni_rl`) — Megatron VLM Support (1/N)
- `#2181` (原排 #59, score=0.5716, concepts=`delta_incremental_weight_sync`) — [3/n] Disaggregated rollout: engine-side /pull_weights
- `#1745` (原排 #60, score=0.5712, concepts=`multimodal_vlm_omni_rl`) — feat: GLM4V multimodal support improvements
- `#1806` (原排 #62, score=0.5699, concepts=`delta_incremental_weight_sync`) — [1/n] Disaggregated rollout: delta weight sync (disk + NCCL transports)
- `#2426` (原排 #63, score=0.5659, concepts=`fully_async_and_staleness`) — Remove buffer in QueueDataSource and some cleanup for readability
