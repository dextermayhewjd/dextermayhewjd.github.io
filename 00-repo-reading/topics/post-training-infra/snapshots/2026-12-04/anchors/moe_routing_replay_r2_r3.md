> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md)

# PR 锚点 · MoE 路由重放（R2 / R3）（`moe_routing_replay_r2_r3`）

- **所属 Domain**：`Domain 03 · 训练打包与训推一致性` · **跨仓覆盖**：`7/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/moe_routing_replay_r2_r3.json](raw/moe_routing_replay_r2_r3.json)
- **扩散基准**：Originator = `slime`（2025-09-26 [#387](https://github.com/THUDM/slime/pull/387)） · 1st→4th 扩散时滞 `156d` · 全量 `01_features` 主命中共 **128 条 PR**（`04_shortlist` 主命中 16 条，7/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. R3（Rollout Routing Replay）与 R2 边界区分** | `slime` [#387](https://github.com/THUDM/slime/pull/387)、[#715](https://github.com/THUDM/slime/pull/715)、[#2262](https://github.com/THUDM/slime/pull/2262)<br>`verl` [#4973](https://github.com/verl-project/verl/pull/4973)、[#7805](https://github.com/verl-project/verl/pull/7805)、[#5298](https://github.com/verl-project/verl/pull/5298)<br>`miles` [#486](https://github.com/radixark/miles/pull/486)、[#575](https://github.com/radixark/miles/pull/575)<br>`areal` [#884](https://github.com/areal-project/AReaL/pull/884)、[#1496](https://github.com/areal-project/AReaL/pull/1496)<br>`skyrl` [#1273](https://github.com/skyrl-project/SkyRL/pull/1273)<br>`nemo-rl` [#2915](https://github.com/NVIDIA-NeMo/RL/pull/2915)、[#4458](https://github.com/NVIDIA-NeMo/RL/pull/4458) | MERGED | 明确区分 R2（训练端前向自记路由）与 R3（直接重放推理端 SGLang/vLLM 采样的 `routed_experts`）；打通多轮 Agent、DeepEP、Automodel 与 NPU 路径 |
| **2. 打包对齐、传输压缩与内存优化** | `skyrl` [#1908](https://github.com/skyrl-project/SkyRL/pull/1908)、[#1909](https://github.com/skyrl-project/SkyRL/pull/1909)、[#2235](https://github.com/skyrl-project/SkyRL/pull/2235)<br>`relax` [#495](https://github.com/redai-studio/Relax/pull/495)、[#518](https://github.com/redai-studio/Relax/pull/518)、[#761](https://github.com/redai-studio/Relax/pull/761)<br>`nemo-rl` [#3292](https://github.com/NVIDIA-NeMo/RL/pull/3292)、[#4057](https://github.com/NVIDIA-NeMo/RL/pull/4057)<br>`verl` [#7106](https://github.com/verl-project/verl/pull/7106) → [#7786](https://github.com/verl-project/verl/pull/7786) (Revert)<br>`areal` [#1808](https://github.com/areal-project/AReaL/pull/1808) [OPEN] | MERGED<br>Revert<br>OPEN | 消除 JSON 序列化瓶颈，改用 packed arrays 与 `cu_seqlens` 传递及打包专家索引（修复 THD 打包回退与 R3 内存膨胀），支持 PD+R3 组合 |
| **3. 与 MTP / vLLM 新格式 / 评估对齐及架构试错** | `prime-rl` [#2487](https://github.com/PrimeIntellect-ai/prime-rl/pull/2487)；[#1661](https://github.com/PrimeIntellect-ai/prime-rl/pull/1661) / [#2647](https://github.com/PrimeIntellect-ai/prime-rl/pull/2647) / [#3509](https://github.com/PrimeIntellect-ai/prime-rl/pull/3509) [CLOSED]<br>`skyrl` [#2758](https://github.com/skyrl-project/SkyRL/pull/2758)、[#2762](https://github.com/skyrl-project/SkyRL/pull/2762)<br>`miles` [#3171](https://github.com/radixark/miles/pull/3171)、[#4703](https://github.com/radixark/miles/pull/4703) | MERGED<br>CLOSED | 适配 vLLM 新 `routed_experts` 格式；将 R3 接入 TorchTitan/TPU 训练；Prime-RL 早期 delta replay 与 Total Router Recall 未合入 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [独立异步缓冲队列](transfer_queue_buffer.md)**：`skyrl` [#1273](https://github.com/skyrl-project/SkyRL/pull/1273)、[#2235](https://github.com/skyrl-project/SkyRL/pull/2235)（`routed_experts` 如何随队列/样本打包并跟着 `cu_seqlens` 传到训练端）。
- **交叉 [Rollout 投机解码 / MTP 加速](speculative_decoding_rollout.md)**：`skyrl` [#2758](https://github.com/skyrl-project/SkyRL/pull/2758)、`miles` [#619](https://github.com/radixark/miles/pull/619)（MTP 层与主模型 MoE R3 的跳过与并行兼容）。
- **交叉 [长尾中断续跑（Partial Rollout / Abort）](partial_rollout_abort.md)**：`verl` [#8701](https://github.com/verl-project/verl/pull/8701) [OPEN]（跨权重更新继续跑完时维持 R3 专家路由一致）。
- **交叉 [训推分布对齐（Mismatch / TIS / MIS / TOP）](train_infer_mismatch_tis_top.md)**：路由重放从算子离散分支层面消除了训推专家翻转引发的大部分概率偏移。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（7/9 仓合入）；目前尚未建立 `mechanisms/` 精读专题，对应阅读清单位置 17（`#19`）。
- 推荐从 `verl #4973`（澄清 R2 vs R3 数据来源）与 `skyrl #2235`（`cu_seqlens` 打包后专家索引跟随）切入。
