> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../../config/ranking_policy.json) · 元信息：[run_meta.md](../../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../../README.md)

# Stage 4 多样性重排审计报告：`roll` (`alibaba/ROLL`)

- **目标清单数**: 35 | **实际入选**: 35
- **重排变动度**: 捞上来 **4** 条，挤下去 **4** 条

## 1. Domain × 时间切片覆盖热力图

| Domain | `T1_early` | `T2_mid` | `T3_recent` | 合计 |
| :--- | --: | --: | --: | --: |
| `01-rollout-and-trajectory` (Rollout 与轨迹样本构建) | 4 | 4 | 0 | **8** |
| `02-async-scheduling-and-buffer` (异步调度、缓冲与长尾治理) | 3 | 4 | 0 | **7** |
| `03-training-and-consistency` (训练打包与训推一致性) | 0 | 5 | 1 | **6** |
| `04-weight-sync-and-low-precision` (权重同步与低精度闭环) | 0 | 1 | 0 | **1** |
| `05-engine-and-resource-abstraction` (执行引擎、资源拓扑与服务化) | 5 | 4 | 4 | **13** |
| `06-multimodal-and-omni` (多模态与全模态扩展（VLM / Omni）) | 1 | 1 | 2 | **4** |
| `07-observability-and-resilience` (千卡稳定性、容错与可观测性) | 0 | 0 | 0 | **0** |

## 2. 【边界变动】被重排规则捞上来的 PR（Top 10）

- `#349` (原排 #58, score=0.3479, reason=`phaseD_top_arch_score`) — fix: address resource leaks and code quality issues
- `#426` (原排 #59, score=0.3247, reason=`phaseD_top_arch_score`) — ROLL with Atropos environments
- `#188` (原排 #60, score=0.3128, reason=`phaseD_top_arch_score`) — [fix] skip _align_special_tokens during training.
- `#413` (原排 #64, score=0.2917, reason=`phaseD_top_arch_score`) — docs(architecture): add English ROLL deep-dive guides

## 3. 【边界变动】被重排去重/配额挤下去的高分 PR（Top 10）

- `#530` (原排 #13, score=0.5764, concepts=`fsdp2_torchtitan_backend`) — feat(xpu): enable Ulysses context parallel on XPU
- `#473` (原排 #23, score=0.5069, concepts=`multimodal_vlm_omni_rl`) — feat(mcore-adapter): support rope_parameters for Transformers v5+ compatibility
- `#231` (原排 #45, score=0.4120, concepts=`multimodal_vlm_omni_rl`) — (fix): Fix the position_ids issue for qwen_vl when uses megatron
- `#170` (原排 #50, score=0.4050, concepts=`multimodal_vlm_omni_rl`) — (Fix) When running the qwen2.5-vl-7B-rlvr script, the log information lacks metrics s
