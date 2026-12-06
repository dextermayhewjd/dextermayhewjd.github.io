> [← 返回 Post-Training Infra 导航页](../../../../README.md) · [← 返回检索主稿](../2026-12-04-cross-framework-convergence.md)

# 原始检索记录 · 2026-12-04 Cross-Framework Convergence

- **数据底座**：`snapshots/2026-12-04` · **检索对象**：`runs/v1-baseline`
- **数据源**：
  - [01_global_feature_audit.md](../../runs/v1-baseline/comparison/01_global_feature_audit.md)
  - [05_convergence_vs_divergence.md](../../runs/v1-baseline/comparison/05_convergence_vs_divergence.md)
  - [05_diffusion_matrix.md](../../runs/v1-baseline/comparison/05_diffusion_matrix.md)
  - [README.md（八大核心暗礁地图）](../../../../mechanisms/README.md)
- **检索方法**：直接读取 Stage 1 / Stage 5 跨仓聚合表，按“核心合入仓数（≥6/9 强收敛 vs <6/9 局部/分叉）”与“1st→4th 扩散时滞”进行归类。
- **原始关键计数摘录**：
  - 9/9 核心合入：`agent_sandbox_harness` (189d)、`multimodal_vlm_omni_rl` (209d)
  - 8/9 核心合入：`fp8_fp4_qat_low_precision` (91d)、`fsdp2_torchtitan_backend` (160d)、`fully_async_and_staleness` (144d)、`nixl_ipc_p2p_weight_sync` (145d)、`on_policy_distillation_opd` (67d)、`sequence_packing_varlen` (231d)、`speculative_decoding_rollout` (182d)
  - 7/9 核心合入：`lora_online_serving_rl` (91d)、`moe_routing_replay_r2_r3` (156d)、`partial_rollout_abort` (270d)、`prefix_cache_session_affinity` (136d)
  - 6/9 核心合入：`transfer_queue_buffer` (294d)
  - <6/9 局部/分叉：`delta_incremental_weight_sync` (5/9)、`server_mode_rollout` (5/9)、`straggler_fault_tolerance` (5/9)、`tito_token_continuity` (5/9)、`train_infer_mismatch_tis_top` (5/9)、`tinker_training_service_api` (4/9)
