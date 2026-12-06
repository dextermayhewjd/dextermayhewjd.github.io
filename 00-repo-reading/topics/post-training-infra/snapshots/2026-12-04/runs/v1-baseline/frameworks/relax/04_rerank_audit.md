> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 多样性重排审计报告：`relax` (`redai-studio/Relax`)

- **目标清单数**: 35 | **实际入选**: 35
- **重排变动度**: 捞上来 **8** 条，挤下去 **8** 条

## 1. Domain × 时间切片覆盖热力图

| Domain | `T1_early` | `T2_mid` | `T3_recent` | 合计 |
| :--- | --: | --: | --: | --: |
| `01-rollout-and-trajectory` (Rollout 与轨迹样本构建) | 5 | 5 | 12 | **22** |
| `02-async-scheduling-and-buffer` (异步调度、缓冲与长尾治理) | 0 | 0 | 3 | **3** |
| `03-training-and-consistency` (训练打包与训推一致性) | 4 | 4 | 5 | **13** |
| `04-weight-sync-and-low-precision` (权重同步与低精度闭环) | 1 | 2 | 9 | **12** |
| `05-engine-and-resource-abstraction` (执行引擎、资源拓扑与服务化) | 6 | 6 | 23 | **35** |
| `06-multimodal-and-omni` (多模态与全模态扩展（VLM / Omni）) | 0 | 1 | 4 | **5** |
| `07-observability-and-resilience` (千卡稳定性、容错与可观测性) | 0 | 0 | 4 | **4** |

## 2. 【边界变动】被重排规则捞上来的 PR（Top 10）

- `#377` (原排 #82, score=0.5661, reason=`phaseC_time_floor:T2_mid`) — 【No.7】feat(lora): implement immutable adapter publication and session pinnin
- `#279` (原排 #90, score=0.5455, reason=`phaseC_time_floor:T1_early`) — feat(replay): add deterministic trajectory replay
- `#370` (原排 #101, score=0.5334, reason=`phaseC_time_floor:T2_mid`) — 【No.4】GenRM 弹性扩缩容与自动伸缩
- `#350` (原排 #115, score=0.5234, reason=`phaseC_time_floor:T2_mid`) — refactor(device): optimize `device.py` code structure
- `#205` (原排 #116, score=0.5222, reason=`phaseC_time_floor:T1_early`) — 【NO.28】实现 RLOO advantage estimator
- `#274` (原排 #120, score=0.5191, reason=`phaseC_time_floor:T1_early`) — feat(opd): [Task.39] EOPD cross-architecture distillation (arXiv:2603.07079)
- `#148` (原排 #144, score=0.4872, reason=`phaseC_time_floor:T1_early`) — fix(convert): reconcile HF export index and supplement missing MTP
- `#202` (原排 #163, score=0.4678, reason=`phaseC_time_floor:T1_early`) — feat(rl): implement REINFORCE++ variants with global normalization

## 3. 【边界变动】被重排去重/配额挤下去的高分 PR（Top 10）

- `#684` (原排 #9, score=0.8188, concepts=`multimodal_vlm_omni_rl`) — 【No.1 4/4】perf(weight-sync): reuse source shards and reduce verification work
- `#804` (原排 #14, score=0.7487, concepts=`multimodal_vlm_omni_rl`) — fix: harden rollout and multimodal lifecycles
- `#568` (原排 #20, score=0.7245, concepts=`multimodal_vlm_omni_rl`) — 【No.1】feat(weight-sync): add versioned FULL checkpoint export
- `#892` (原排 #44, score=0.6374, concepts=`multimodal_vlm_omni_rl`) — feat(sft): support Qwen4-35B-A3B multimodal training with Megatron Bridge
- `#710` (原排 #57, score=0.6204, concepts=`fully_async_and_staleness`) — 【No.13 4/N】refactor(args): read fully_async / sft_chunked_logits directly instead of 
- `#484` (原排 #66, score=0.5925, concepts=`-`) — 【No.12 2/3】feat(fault-events): observe local recovery and export OTel logs
- `#637` (原排 #71, score=0.5789, concepts=`multimodal_vlm_omni_rl`) — perf(qwen38): add the 128-H800 multimodal SFT recipe
- `#814` (原排 #72, score=0.5788, concepts=`transfer_queue_buffer`) — perf(sft): overlap TransferQueue reads and step cleanup
