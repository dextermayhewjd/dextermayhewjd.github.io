> **自动生成产物** · 版本：`v1-baseline` · 生成时间：`2026-12-04 19:22:29 +0800` · 数据底座：`snapshots/2026-12-04` · 配置：[config/](../config/ranking_policy.json) · 元信息：[run_meta.md](../run_meta.md) · [← 返回 Post-Training Infra 导航页](../../../../../README.md)

# Stage 5 跨框架共性收敛 vs 特异性分叉与架构墓地综合报告

## 一、强共性收敛机制（≥6/9 框架已合入核心实现，行业必然趋势）

### `agent_sandbox_harness` · 外部 Agent Harness / 沙箱 / 工具环境（9/9 仓，1st→4th 扩散时滞：189d）
- **跨仓吸收时间线**：`verl` ([#233](https://github.com/verl-project/verl/pull/233), 2025-02-10, 21 PRs) → `skyrl` ([#80](https://github.com/skyrl-project/SkyRL/pull/80), 2025-07-14, 26 PRs) → `nemo-rl` ([#843](https://github.com/NVIDIA-NeMo/RL/pull/843), 2025-08-05, 5 PRs) → `areal` ([#248](https://github.com/areal-project/AReaL/pull/248), 2025-08-19, 20 PRs) → `prime-rl` ([#885](https://github.com/PrimeIntellect-ai/prime-rl/pull/885), 2025-09-11, 14 PRs) → `roll` ([#216](https://github.com/alibaba/ROLL/pull/216), 2025-11-05, 3 PRs) → `miles` ([#492](https://github.com/radixark/miles/pull/492), 2026-01-22, 56 PRs) → `slime` ([#1956](https://github.com/THUDM/slime/pull/1956), 2026-05-27, 5 PRs) → `relax` ([#493](https://github.com/redai-studio/Relax/pull/493), 2026-10-28, 1 PRs)

### `multimodal_vlm_omni_rl` · VLM / Omni 全模态 RL 训练闭环（9/9 仓，1st→4th 扩散时滞：209d）
- **跨仓吸收时间线**：`verl` ([#109](https://github.com/verl-project/verl/pull/109), 2025-01-18, 119 PRs) → `roll` ([#28](https://github.com/alibaba/ROLL/pull/28), 2025-06-13, 11 PRs) → `areal` ([#188](https://github.com/areal-project/AReaL/pull/188), 2025-07-28, 47 PRs) → `nemo-rl` ([#929](https://github.com/NVIDIA-NeMo/RL/pull/929), 2025-08-15, 59 PRs) → `slime` ([#335](https://github.com/THUDM/slime/pull/335), 2025-09-17, 22 PRs) → `skyrl` ([#340](https://github.com/skyrl-project/SkyRL/pull/340), 2025-10-07, 20 PRs) → `miles` ([#426](https://github.com/radixark/miles/pull/426), 2026-01-13, 12 PRs) → `prime-rl` ([#1680](https://github.com/PrimeIntellect-ai/prime-rl/pull/1680), 2026-01-30, 43 PRs) → `relax` ([#426](https://github.com/redai-studio/Relax/pull/426), 2026-10-11, 11 PRs)

### `fp8_fp4_qat_low_precision` · FP8 / NVFP4 / QAT 训推低精度闭环（8/9 仓，1st→4th 扩散时滞：91d）
- **跨仓吸收时间线**：`skyrl` ([#169](https://github.com/skyrl-project/SkyRL/pull/169), 2025-08-20, 21 PRs) → `nemo-rl` ([#543](https://github.com/NVIDIA-NeMo/RL/pull/543), 2025-08-22, 54 PRs) → `slime` ([#561](https://github.com/THUDM/slime/pull/561), 2025-10-23, 9 PRs) → `verl` ([#3519](https://github.com/verl-project/verl/pull/3519), 2025-11-20, 37 PRs) → `areal` ([#758](https://github.com/areal-project/AReaL/pull/758), 2025-12-31, 6 PRs) → `miles` ([#383](https://github.com/radixark/miles/pull/383), 2026-01-03, 20 PRs) → `prime-rl` ([#1909](https://github.com/PrimeIntellect-ai/prime-rl/pull/1909), 2026-02-28, 21 PRs) → `relax` ([#57](https://github.com/redai-studio/Relax/pull/57), 2026-07-09, 3 PRs)

### `fsdp2_torchtitan_backend` · FSDP2 / TorchTitan / DTensor 现代 PyTorch 后端（8/9 仓，1st→4th 扩散时滞：160d）
- **跨仓吸收时间线**：`verl` ([#1026](https://github.com/verl-project/verl/pull/1026), 2025-05-02, 60 PRs) → `nemo-rl` ([#289](https://github.com/NVIDIA-NeMo/RL/pull/289), 2025-05-02, 70 PRs) → `prime-rl` ([#433](https://github.com/PrimeIntellect-ai/prime-rl/pull/433), 2025-06-20, 5 PRs) → `slime` ([#448](https://github.com/THUDM/slime/pull/448), 2025-10-10, 7 PRs) → `miles` ([#8](https://github.com/radixark/miles/pull/8), 2025-10-10, 29 PRs) → `areal` ([#799](https://github.com/areal-project/AReaL/pull/799), 2026-01-07, 3 PRs) → `roll` ([#353](https://github.com/alibaba/ROLL/pull/353), 2026-03-10, 1 PRs) → `skyrl` ([#1331](https://github.com/skyrl-project/SkyRL/pull/1331), 2026-03-27, 3 PRs)

### `fully_async_and_staleness` · 全异步解耦与 Staleness 控流（8/9 仓，1st→4th 扩散时滞：144d）
- **跨仓吸收时间线**：`areal` ([#52](https://github.com/areal-project/AReaL/pull/52), 2025-05-28, 5 PRs) → `verl` ([#1769](https://github.com/verl-project/verl/pull/1769), 2025-06-06, 98 PRs) → `nemo-rl` ([#1098](https://github.com/NVIDIA-NeMo/RL/pull/1098), 2025-09-22, 6 PRs) → `slime` ([#519](https://github.com/THUDM/slime/pull/519), 2025-10-20, 11 PRs) → `skyrl` ([#537](https://github.com/skyrl-project/SkyRL/pull/537), 2025-10-25, 65 PRs) → `prime-rl` ([#1677](https://github.com/PrimeIntellect-ai/prime-rl/pull/1677), 2026-01-28, 5 PRs) → `miles` ([#958](https://github.com/radixark/miles/pull/958), 2026-04-09, 51 PRs) → `relax` ([#612](https://github.com/redai-studio/Relax/pull/612), 2026-11-10, 2 PRs)

### `nixl_ipc_p2p_weight_sync` · NIXL / CUDA IPC / P2P 零拷贝权重传输（8/9 仓，1st→4th 扩散时滞：145d）
- **跨仓吸收时间线**：`skyrl` ([#635](https://github.com/skyrl-project/SkyRL/pull/635), 2025-11-07, 24 PRs) → `verl` ([#4795](https://github.com/verl-project/verl/pull/4795), 2026-01-06, 46 PRs) → `slime` ([#1731](https://github.com/THUDM/slime/pull/1731), 2026-03-17, 2 PRs) → `miles` ([#781](https://github.com/radixark/miles/pull/781), 2026-04-01, 38 PRs) → `areal` ([#1310](https://github.com/areal-project/AReaL/pull/1310), 2026-05-20, 1 PRs) → `prime-rl` ([#2883](https://github.com/PrimeIntellect-ai/prime-rl/pull/2883), 2026-06-26, 25 PRs) → `nemo-rl` ([#2608](https://github.com/NVIDIA-NeMo/RL/pull/2608), 2026-07-21, 25 PRs) → `relax` ([#465](https://github.com/redai-studio/Relax/pull/465), 2026-10-26, 1 PRs)

### `on_policy_distillation_opd` · On-Policy Distillation（OPD）（8/9 仓，1st→4th 扩散时滞：67d）
- **跨仓吸收时间线**：`nemo-rl` ([#1006](https://github.com/NVIDIA-NeMo/RL/pull/1006), 2025-09-29, 20 PRs) → `skyrl` ([#585](https://github.com/skyrl-project/SkyRL/pull/585), 2025-11-06, 5 PRs) → `slime` ([#673](https://github.com/THUDM/slime/pull/673), 2025-11-12, 6 PRs) → `verl` ([#3975](https://github.com/verl-project/verl/pull/3975), 2025-12-06, 12 PRs) → `prime-rl` ([#1458](https://github.com/PrimeIntellect-ai/prime-rl/pull/1458), 2025-12-31, 14 PRs) → `areal` ([#964](https://github.com/areal-project/AReaL/pull/964), 2026-03-06, 3 PRs) → `miles` ([#993](https://github.com/radixark/miles/pull/993), 2026-06-05, 10 PRs) → `relax` ([#257](https://github.com/redai-studio/Relax/pull/257), 2026-10-04, 11 PRs)

### `sequence_packing_varlen` · Remove Padding / 变长序列打包（8/9 仓，1st→4th 扩散时滞：231d）
- **跨仓吸收时间线**：`verl` ([#118](https://github.com/verl-project/verl/pull/118), 2025-01-21, 20 PRs) → `prime-rl` ([#185](https://github.com/PrimeIntellect-ai/prime-rl/pull/185), 2025-04-12, 5 PRs) → `nemo-rl` ([#381](https://github.com/NVIDIA-NeMo/RL/pull/381), 2025-05-15, 20 PRs) → `skyrl` ([#274](https://github.com/skyrl-project/SkyRL/pull/274), 2025-09-10, 6 PRs) → `miles` ([#221](https://github.com/radixark/miles/pull/221), 2025-11-22, 4 PRs) → `slime` ([#890](https://github.com/THUDM/slime/pull/890), 2025-11-24, 2 PRs) → `roll` ([#295](https://github.com/alibaba/ROLL/pull/295), 2025-12-16, 4 PRs) → `areal` ([#786](https://github.com/areal-project/AReaL/pull/786), 2026-01-04, 4 PRs)

### `speculative_decoding_rollout` · Rollout 投机解码 / MTP 加速（8/9 仓，1st→4th 扩散时滞：182d）
- **跨仓吸收时间线**：`slime` ([#204](https://github.com/THUDM/slime/pull/204), 2025-08-20, 13 PRs) → `verl` ([#4936](https://github.com/verl-project/verl/pull/4936), 2026-01-19, 19 PRs) → `nemo-rl` ([#1785](https://github.com/NVIDIA-NeMo/RL/pull/1785), 2026-02-06, 24 PRs) → `miles` ([#619](https://github.com/radixark/miles/pull/619), 2026-02-19, 14 PRs) → `areal` ([#1403](https://github.com/areal-project/AReaL/pull/1403), 2026-06-23, 6 PRs) → `skyrl` ([#1832](https://github.com/skyrl-project/SkyRL/pull/1832), 2026-07-16, 9 PRs) → `relax` ([#148](https://github.com/redai-studio/Relax/pull/148), 2026-07-28, 9 PRs) → `prime-rl` ([#4466](https://github.com/PrimeIntellect-ai/prime-rl/pull/4466), 2026-11-12, 3 PRs)

### `lora_online_serving_rl` · LoRA 在线发布 / Multi-LoRA RL（7/9 仓，1st→4th 扩散时滞：91d）
- **跨仓吸收时间线**：`skyrl` ([#389](https://github.com/skyrl-project/SkyRL/pull/389), 2025-10-05, 18 PRs) → `prime-rl` ([#1073](https://github.com/PrimeIntellect-ai/prime-rl/pull/1073), 2025-10-08, 9 PRs) → `verl` ([#3523](https://github.com/verl-project/verl/pull/3523), 2025-10-28, 6 PRs) → `areal` ([#735](https://github.com/areal-project/AReaL/pull/735), 2026-01-05, 4 PRs) → `miles` ([#896](https://github.com/radixark/miles/pull/896), 2026-04-22, 53 PRs) → `nemo-rl` ([#4234](https://github.com/NVIDIA-NeMo/RL/pull/4234), 2026-09-23, 1 PRs) → `relax` ([#476](https://github.com/redai-studio/Relax/pull/476), 2026-11-16, 1 PRs)

### `moe_routing_replay_r2_r3` · MoE 路由重放（R2 / R3）（7/9 仓，1st→4th 扩散时滞：156d）
- **跨仓吸收时间线**：`slime` ([#387](https://github.com/THUDM/slime/pull/387), 2025-09-26, 12 PRs) → `miles` ([#486](https://github.com/radixark/miles/pull/486), 2026-01-23, 21 PRs) → `verl` ([#4973](https://github.com/verl-project/verl/pull/4973), 2026-01-27, 9 PRs) → `areal` ([#884](https://github.com/areal-project/AReaL/pull/884), 2026-03-02, 2 PRs) → `skyrl` ([#1273](https://github.com/skyrl-project/SkyRL/pull/1273), 2026-03-14, 10 PRs) → `nemo-rl` ([#2915](https://github.com/NVIDIA-NeMo/RL/pull/2915), 2026-07-01, 7 PRs) → `relax` ([#350](https://github.com/redai-studio/Relax/pull/350), 2026-09-22, 3 PRs)

### `partial_rollout_abort` · 长尾中断续跑（Partial Rollout / APRIL / Abort）（7/9 仓，1st→4th 扩散时滞：270d）
- **跨仓吸收时间线**：`slime` ([#2](https://github.com/THUDM/slime/pull/2), 2025-06-30, 8 PRs) → `miles` ([#190](https://github.com/radixark/miles/pull/190), 2025-11-18, 4 PRs) → `verl` ([#5253](https://github.com/verl-project/verl/pull/5253), 2026-02-10, 7 PRs) → `areal` ([#1091](https://github.com/areal-project/AReaL/pull/1091), 2026-03-27, 2 PRs) → `nemo-rl` ([#3839](https://github.com/NVIDIA-NeMo/RL/pull/3839), 2026-08-28, 1 PRs) → `skyrl` ([#2673](https://github.com/skyrl-project/SkyRL/pull/2673), 2026-11-11, 2 PRs) → `relax` ([#839](https://github.com/redai-studio/Relax/pull/839), 2026-11-29, 1 PRs)

### `prefix_cache_session_affinity` · Prefix Cache 与会话亲和路由（7/9 仓，1st→4th 扩散时滞：136d）
- **跨仓吸收时间线**：`verl` ([#3395](https://github.com/verl-project/verl/pull/3395), 2025-09-09, 3 PRs) → `areal` ([#421](https://github.com/areal-project/AReaL/pull/421), 2025-10-09, 4 PRs) → `slime` ([#1318](https://github.com/THUDM/slime/pull/1318), 2026-01-04, 1 PRs) → `prime-rl` ([#1650](https://github.com/PrimeIntellect-ai/prime-rl/pull/1650), 2026-01-24, 5 PRs) → `miles` ([#960](https://github.com/radixark/miles/pull/960), 2026-04-14, 3 PRs) → `skyrl` ([#1824](https://github.com/skyrl-project/SkyRL/pull/1824), 2026-06-24, 1 PRs) → `nemo-rl` ([#2843](https://github.com/NVIDIA-NeMo/RL/pull/2843), 2026-11-26, 1 PRs)

### `transfer_queue_buffer` · 独立异步缓冲队列（TransferQueue / ReplayBuffer）（6/9 仓，1st→4th 扩散时滞：294d）
- **跨仓吸收时间线**：`slime` ([#86](https://github.com/THUDM/slime/pull/86), 2025-07-21, 2 PRs) → `skyrl` ([#145](https://github.com/skyrl-project/SkyRL/pull/145), 2025-08-15, 12 PRs) → `verl` ([#3649](https://github.com/verl-project/verl/pull/3649), 2025-10-21, 47 PRs) → `nemo-rl` ([#2448](https://github.com/NVIDIA-NeMo/RL/pull/2448), 2026-05-12, 70 PRs) → `relax` ([#286](https://github.com/redai-studio/Relax/pull/286), 2026-08-26, 3 PRs) → `miles` ([#3476](https://github.com/radixark/miles/pull/3476), 2026-10-24, 2 PRs)


## 二、局部先行 / 分叉探索机制（<6/9 框架核心合入，需区分超前创新 vs 私有定制）

### `delta_incremental_weight_sync` · 增量/差分权重同步（Delta / DTE / DCS）（5/9 仓）
- **落地现状**：`slime` ([#1806](https://github.com/THUDM/slime/pull/1806), 2026-05-26, 10 PRs) → `miles` ([#1235](https://github.com/radixark/miles/pull/1235), 2026-07-09, 7 PRs) → `verl` ([#6974](https://github.com/verl-project/verl/pull/6974), 2026-07-16, 7 PRs) → `skyrl` ([#1935](https://github.com/skyrl-project/SkyRL/pull/1935), 2026-07-29, 2 PRs) → `areal` ([#1623](https://github.com/areal-project/AReaL/pull/1623), 2026-08-22, 1 PRs)

### `server_mode_rollout` · Server Mode / 独立推理服务化（5/9 仓）
- **落地现状**：`verl` ([#1138](https://github.com/verl-project/verl/pull/1138), 2025-04-25, 203 PRs) → `prime-rl` ([#1164](https://github.com/PrimeIntellect-ai/prime-rl/pull/1164), 2025-10-27, 2 PRs) → `slime` ([#802](https://github.com/THUDM/slime/pull/802), 2025-11-17, 4 PRs) → `areal` ([#829](https://github.com/areal-project/AReaL/pull/829), 2026-01-15, 44 PRs) → `miles` ([#899](https://github.com/radixark/miles/pull/899), 2026-05-31, 81 PRs)

### `straggler_fault_tolerance` · Straggler 诊断与弹性容错恢复（5/9 仓）
- **落地现状**：`slime` ([#405](https://github.com/THUDM/slime/pull/405), 2025-09-30, 6 PRs) → `miles` ([#100](https://github.com/radixark/miles/pull/100), 2025-10-26, 19 PRs) → `nemo-rl` ([#3157](https://github.com/NVIDIA-NeMo/RL/pull/3157), 2026-07-14, 4 PRs) → `verl` ([#7770](https://github.com/verl-project/verl/pull/7770), 2026-09-08, 1 PRs) → `relax` ([#363](https://github.com/redai-studio/Relax/pull/363), 2026-11-13, 3 PRs)

### `tito_token_continuity` · TITO / Token 级连续轨迹（5/9 仓）
- **落地现状**：`slime` ([#133](https://github.com/THUDM/slime/pull/133), 2025-08-04, 3 PRs) → `skyrl` ([#152](https://github.com/skyrl-project/SkyRL/pull/152), 2025-08-22, 6 PRs) → `verl` ([#2759](https://github.com/verl-project/verl/pull/2759), 2025-09-14, 11 PRs) → `miles` ([#502](https://github.com/radixark/miles/pull/502), 2026-02-05, 47 PRs) → `prime-rl` ([#1847](https://github.com/PrimeIntellect-ai/prime-rl/pull/1847), 2026-02-22, 4 PRs)

### `train_infer_mismatch_tis_top` · 训推分布对齐（Mismatch / TIS / MIS / TOP）（5/9 仓）
- **落地现状**：`skyrl` ([#145](https://github.com/skyrl-project/SkyRL/pull/145), 2025-08-15, 2 PRs) → `verl` ([#2953](https://github.com/verl-project/verl/pull/2953), 2025-08-26, 8 PRs) → `nemo-rl` ([#1348](https://github.com/NVIDIA-NeMo/RL/pull/1348), 2025-10-21, 4 PRs) → `slime` ([#690](https://github.com/THUDM/slime/pull/690), 2025-11-18, 2 PRs) → `areal` ([#930](https://github.com/areal-project/AReaL/pull/930), 2026-03-03, 1 PRs)

### `tinker_training_service_api` · Tinker API / 训练服务化接口（4/9 仓）
- **落地现状**：`skyrl` ([#388](https://github.com/skyrl-project/SkyRL/pull/388), 2025-10-04, 276 PRs) → `verl` ([#4371](https://github.com/verl-project/verl/pull/4371), 2025-12-02, 3 PRs) → `areal` ([#1169](https://github.com/areal-project/AReaL/pull/1169), 2026-04-14, 23 PRs) → `miles` ([#3210](https://github.com/radixark/miles/pull/3210), 2026-09-11, 23 PRs)


## 三、跨框架「架构墓地」精选（被淘汰 / 回滚 / 大规模移除的旧路径）

### `verl`（共 200 条墓地候选，Top 5 已合入淘汰/重构）
- [#883](https://github.com/verl-project/verl/pull/883) (2025-04-02, `-1494/+296`, `revert_title,deprecation_or_removal_title,mass_deletion`) — revert: "Use Mcore GPTModel"
- [#5525](https://github.com/verl-project/verl/pull/5525) (2026-03-09, `-937/+28`, `revert_title,deprecation_or_removal_title,mass_deletion`) — Revert "[rollout] feat: Fix partial load problem, Add vlm support for trtllm rollout"
- [#7173](https://github.com/verl-project/verl/pull/7173) (2026-07-28, `-598/+92`, `revert_title,deprecation_or_removal_title,mass_deletion`) — Revert "[megatron] fix: Qwen3.5 LoRA & MTP support (with Megatron-Bridge) (#5599)"
- [#2176](https://github.com/verl-project/verl/pull/2176) (2025-06-24, `-466/+42`, `revert_title,deprecation_or_removal_title,mass_deletion`) — [model] fix: Revert "[model] feat: Add MiniCPM-o 2.6 support"
- [#7786](https://github.com/verl-project/verl/pull/7786) (2026-09-08, `-448/+38`, `revert_title,deprecation_or_removal_title,mass_deletion`) — Revert "[megatron] fix: preserve R2 router replay for THD-packed batches"

### `slime`（共 73 条墓地候选，Top 5 已合入淘汰/重构）
- [#186](https://github.com/THUDM/slime/pull/186) (2025-08-14, `-474/+39`, `revert_title,deprecation_or_removal_title,mass_deletion`) — Revert "Implement PartialRolloutFn abstraction for clean partial rollout"
- [#1442](https://github.com/THUDM/slime/pull/1442) (2026-01-17, `-1420/+1664`, `revert_title,deprecation_or_removal_title`) — [revert] revert the parallel state change
- [#2013](https://github.com/THUDM/slime/pull/2013) (2026-06-04, `-255/+176`, `revert_title,deprecation_or_removal_title`) — Revert "rename rollout_ids to group_ids"
- [#2391](https://github.com/THUDM/slime/pull/2391) (2026-09-18, `-322/+48`, `deprecation_or_removal_title,mass_deletion`) — refactor: remove legacy async training entrypoint
- [#1441](https://github.com/THUDM/slime/pull/1441) (2026-01-17, `-96/+97`, `revert_title,deprecation_or_removal_title`) — Revert "[style] minor: remove subclass"

### `miles`（共 75 条墓地候选，Top 5 已合入淘汰/重构）
- [#507](https://github.com/radixark/miles/pull/507) (2026-01-23, `-6230/+54`, `revert_title,deprecation_or_removal_title,mass_deletion`) — Revert "Enable experimental rollout flag for CI tests"
- [#1658](https://github.com/radixark/miles/pull/1658) (2026-07-15, `-1259/+30`, `revert_title,deprecation_or_removal_title,mass_deletion`) — (1/N) Revert "(4/7) feat(session): multi-process session-server data plane (routing +
- [#2824](https://github.com/radixark/miles/pull/2824) (2026-09-04, `-743/+24`, `revert_title,deprecation_or_removal_title,mass_deletion`) — Temporarily revert PR 1313
- [#4142](https://github.com/radixark/miles/pull/4142) (2026-10-16, `-390/+18`, `revert_title,deprecation_or_removal_title,mass_deletion`) — Revert "feat(optimizer): cap the host page cache of NVMe-streamed optimizer state"
- [#370](https://github.com/radixark/miles/pull/370) (2025-12-29, `-330/+62`, `revert_title,deprecation_or_removal_title,mass_deletion`) — Revert "[Feat] Lora FSDP RL training - #326 and add CI/CD tests (#351)"

### `areal`（共 45 条墓地候选，Top 5 已合入淘汰/重构）
- [#390](https://github.com/areal-project/AReaL/pull/390) (2025-09-26, `-609/+16`, `revert_title,deprecation_or_removal_title,mass_deletion`) — Revert "Lora Feature"
- [#880](https://github.com/areal-project/AReaL/pull/880) (2026-02-04, `-60582/+8`, `deprecation_or_removal_title,mass_deletion`) — refactor: streamline CLI usage and remove unused files
- [#806](https://github.com/areal-project/AReaL/pull/806) (2026-01-07, `-56418/+44`, `deprecation_or_removal_title,mass_deletion`) — chore: remove legacy code, config, and documentation
- [#1467](https://github.com/areal-project/AReaL/pull/1467) (2026-07-02, `-2570/+0`, `deprecation_or_removal_title,mass_deletion`) — chore(swe): remove unused SWE SFT dataset loader
- [#323](https://github.com/areal-project/AReaL/pull/323) (2025-09-14, `-83/+143`, `revert_title,deprecation_or_removal_title`) — fix: revert the order of evaluation and recover in entrypoints, fix all unit-tests

### `roll`（共 5 条墓地候选，Top 5 已合入淘汰/重构）
- [#70](https://github.com/alibaba/ROLL/pull/70) (2025-06-30, `-2373/+389`, `revert_title,deprecation_or_removal_title,mass_deletion`) — Revert "translate comment to English and add copyright signature"
- [#137](https://github.com/alibaba/ROLL/pull/137) (2025-08-12, `-11/+2731`, `low_survival_dead_code`) — [Hardware]Add support of 0.5B, 7B and 30B models on AMD GPUs.
- [#356](https://github.com/alibaba/ROLL/pull/356) (2026-02-13, `-1317/+9`, `mass_deletion`) — (fix): fix train_infer_is_weight  KeyError for rlvr_vlm_pipeline and remove rlvr_math
- [#19](https://github.com/alibaba/ROLL/pull/19) (2025-06-09, `-0/+1`, `deprecation_or_removal_title`) — add: replace special token <|im_end>| in response

### `skyrl`（共 113 条墓地候选，Top 5 已合入淘汰/重构）
- [#1678](https://github.com/skyrl-project/SkyRL/pull/1678) (2026-05-16, `-1309/+32`, `revert_title,deprecation_or_removal_title,mass_deletion`) — Revert "[lora][tinker] Add pause and resume for multi-tenant lora "
- [#706](https://github.com/skyrl-project/SkyRL/pull/706) (2025-11-25, `-298/+608`, `revert_title,deprecation_or_removal_title,low_survival_dead_code`) — Revert "[skyrl-train][step-wise] 1/N - Support step-wise training with `step_wise_tra
- [#1537](https://github.com/skyrl-project/SkyRL/pull/1537) (2026-04-20, `-805/+27`, `revert_title,deprecation_or_removal_title,mass_deletion`) — Revert "[train][step-wise] Add prefix-aware merging for step-wise training"
- [#1138](https://github.com/skyrl-project/SkyRL/pull/1138) (2026-02-16, `-77350/+4`, `deprecation_or_removal_title,mass_deletion`) — [1/N] Remove `skyrl` folder on main
- [#1136](https://github.com/skyrl-project/SkyRL/pull/1136) (2026-02-16, `-77346/+0`, `deprecation_or_removal_title,mass_deletion`) — 1/N Remove `skyrl` folder

### `relax`（共 7 条墓地候选，Top 5 已合入淘汰/重构）
- [#747](https://github.com/redai-studio/Relax/pull/747) (2026-11-23, `-912/+13`, `revert_title,deprecation_or_removal_title,mass_deletion`) — Revert "feat(sft): add Muon optimizer support"
- [#805](https://github.com/redai-studio/Relax/pull/805) (2026-11-26, `-1772/+769`, `deprecation_or_removal_title`) — refactor(rollout)!: replace SlimeRouter with native routing
- [#296](https://github.com/redai-studio/Relax/pull/296) (2026-09-03, `-108/+108`, `deprecation_or_removal_title`) — chore: migrate references from `redai-infra` to `redai-studio`

### `nemo-rl`（共 58 条墓地候选，Top 5 已合入淘汰/重构）
- [#5302](https://github.com/NVIDIA-NeMo/RL/pull/5302) (2026-11-19, `-1374/+330`, `revert_title,deprecation_or_removal_title,mass_deletion`) — revert: undo the 21 data-plane commits pushed to main by mistake
- [#973](https://github.com/NVIDIA-NeMo/RL/pull/973) (2025-08-25, `-604/+35`, `revert_title,deprecation_or_removal_title,mass_deletion`) — revert: "feat: GSPO"
- [#4198](https://github.com/NVIDIA-NeMo/RL/pull/4198) (2026-09-23, `-3646/+235`, `deprecation_or_removal_title,mass_deletion`) — refactor(dtensor): remove the DTensor v1 policy worker
- [#475](https://github.com/NVIDIA-NeMo/RL/pull/475) (2025-06-04, `-112/+33`, `revert_title,deprecation_or_removal_title`) — fix: Revert "Merge remote-tracking branch 'origin/main' into sahilj/parall…
- [#2658](https://github.com/NVIDIA-NeMo/RL/pull/2658) (2026-06-01, `-94/+6`, `revert_title,deprecation_or_removal_title`) — revert: Discard weight when finish generation in the main loop (#2495)

### `prime-rl`（共 188 条墓地候选，Top 5 已合入淘汰/重构）
- [#623](https://github.com/PrimeIntellect-ai/prime-rl/pull/623) (2025-07-22, `-702/+43`, `revert_title,deprecation_or_removal_title,mass_deletion`) — Revert "Wordle + misc. envs in registry, test script, multi-turn vLLM logprobs, verif
- [#1709](https://github.com/PrimeIntellect-ai/prime-rl/pull/1709) (2026-02-02, `-387/+13`, `revert_title,deprecation_or_removal_title,mass_deletion`) — Revert "Single cat dataset"
- [#579](https://github.com/PrimeIntellect-ai/prime-rl/pull/579) (2025-07-13, `-2662/+0`, `deprecation_or_removal_title,mass_deletion`) — Deprecate genesys
- [#3767](https://github.com/PrimeIntellect-ai/prime-rl/pull/3767) (2026-10-04, `-1487/+7`, `deprecation_or_removal_title,mass_deletion`) — chore: remove Kubernetes deployment path (Helm chart, trainer metrics server)
- [#2426](https://github.com/PrimeIntellect-ai/prime-rl/pull/2426) (2026-05-06, `-513/+485`, `revert_title,deprecation_or_removal_title`) — Revert "chore: bump vllm 0.20.1 + migrate cu128 → cu130 (#2403)"

