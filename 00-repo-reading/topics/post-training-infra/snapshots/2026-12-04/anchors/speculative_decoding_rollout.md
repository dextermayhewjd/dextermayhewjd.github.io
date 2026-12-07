> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md)

# PR 锚点 · Rollout 投机解码 / MTP 加速（`speculative_decoding_rollout`）

- **所属 Domain**：`Domain 01 · Rollout 与轨迹样本构建` · **跨仓覆盖**：`8/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/speculative_decoding_rollout.json](raw/speculative_decoding_rollout.json)
- **扩散基准**：Originator = `slime`（2025-08-20 [#204](https://github.com/THUDM/slime/pull/204)） · 1st→4th 扩散时滞 `182d` · 全量 `01_features` 主命中共 **237 条 PR**（`04_shortlist` 入选 18 条，8/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. MTP 联合训练、独立 LR 与 Loss 对齐** | `slime` [#640](https://github.com/THUDM/slime/pull/640)、[#655](https://github.com/THUDM/slime/pull/655)<br>`verl` [#4936](https://github.com/verl-project/verl/pull/4936)、[#4981](https://github.com/verl-project/verl/pull/4981)、[#6432](https://github.com/verl-project/verl/pull/6432)、[#5599](https://github.com/verl-project/verl/pull/5599)<br>`areal` [#1403](https://github.com/areal-project/AReaL/pull/1403)、[#1659](https://github.com/areal-project/AReaL/pull/1659)<br>`skyrl` [#1832](https://github.com/skyrl-project/SkyRL/pull/1832)、[#2758](https://github.com/skyrl-project/SkyRL/pull/2758)、[#2759](https://github.com/skyrl-project/SkyRL/pull/2759)<br>`roll` [#480](https://github.com/alibaba/ROLL/pull/480) [OPEN] | MERGED<br>OPEN | 在 Megatron/RL 中训练 MTP 头；支持 CP/PP 与融合 LM head 下硬标签 draft loss 及独立 `trainer.mtp.lr`；对齐 MTP loss 与 rollout 指标 |
| **2. 在线 Draft 权重热更新（Live Draft Swap）** | `slime` [#204](https://github.com/THUDM/slime/pull/204)<br>`miles` [#4043](https://github.com/radixark/miles/pull/4043)、[#1512](https://github.com/radixark/miles/pull/1512)<br>`areal` [#1923](https://github.com/areal-project/AReaL/pull/1923)<br>`skyrl` [#2194](https://github.com/skyrl-project/SkyRL/pull/2194)、[#2762](https://github.com/skyrl-project/SkyRL/pull/2762)<br>`prime-rl` [#4466](https://github.com/PrimeIntellect-ai/prime-rl/pull/4466)、[#4795](https://github.com/PrimeIntellect-ai/prime-rl/pull/4795)<br>`relax` [#148](https://github.com/redai-studio/Relax/pull/148) | MERGED | SGLang 无 MTP 时用独立 draft model；仅在训练 MTP 时同步并校验 draft 权重；通过 vLLM / sharded_rdt / ModelExpress 实时热换 drafter；补齐 HF 导出缺失的 MTP 权重 |
| **3. Eagle3 / 独立 Draft 共训与模型适配** | `nemo-rl` [#1785](https://github.com/NVIDIA-NeMo/RL/pull/1785)、[#2078](https://github.com/NVIDIA-NeMo/RL/pull/2078)、[#3960](https://github.com/NVIDIA-NeMo/RL/pull/3960)、[#3494](https://github.com/NVIDIA-NeMo/RL/pull/3494)<br>`slime` [#128](https://github.com/THUDM/slime/pull/128) | MERGED | 支持 Eagle3 在线投机解码、Automodel draft 共训及 Omni VLM 在 CP 下的 MTP GRPO |
| **4. 投机解码与 MoE 路由重放 / 采样重放兼容** | `miles` [#619](https://github.com/radixark/miles/pull/619)、[#623](https://github.com/radixark/miles/pull/623)、[#2598](https://github.com/radixark/miles/pull/2598)<br>`prime-rl` [#4466](https://github.com/PrimeIntellect-ai/prime-rl/pull/4466) | MERGED | MTP 层绕过 MoE R3 路由重放；修复投机解码统计计数器聚合；支持投机解码下的 sampling replay（采样支撑集/接受概率一致性） |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [Server Mode / 独立推理服务化](server_mode_rollout.md)**：`verl` [#6432](https://github.com/verl-project/verl/pull/6432)（MTP loss 与 rollout 指标对齐）、[#4936](https://github.com/verl-project/verl/pull/4936)。
- **交叉 [Megatron-Bridge 统一桥接](megatron_bridge_unified_adapter.md)**：`verl` [#5599](https://github.com/verl-project/verl/pull/5599)（Qwen3.5 LoRA & MTP via Megatron-Bridge）、`skyrl` [#2758](https://github.com/skyrl-project/SkyRL/pull/2758)。
- **交叉 [MoE 路由重放（R2 / R3）](moe_routing_replay_r2_r3.md)**：`miles` [#619](https://github.com/radixark/miles/pull/619)（MTP 层跳过 R3 路由重放）、[#623](https://github.com/radixark/miles/pull/623)。
- **交叉 [推理路由演进：PD 分离 / Dynamo / 自适应并发](pd_disaggregation_and_routing.md)**：`prime-rl` [#4795](https://github.com/PrimeIntellect-ai/prime-rl/pull/4795)（ModelExpress 服务化投机解码与 live draft swap）。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（8/9 仓合入）；目前尚未建立 `mechanisms/` 精读专题，后续按需精读时可重点核对 **MTP 权重热更新（`skyrl #2762` / `miles #4043`）** 与 **投机解码和 MoE R3 / Sampling Replay 的边界（`miles #619` / `prime-rl #4466`）**。
