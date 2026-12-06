> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回本周期检索总表](README.md)

# 2026-12-04 · 136 条无标签高分 PR 无监督聚类发现

- **检索日期**：2026-12-04
- **数据底座**：`snapshots/2026-12-04`
- **检索对象**：`runs/v1-baseline`（全部 385 条 `04_shortlist.jsonl` 中未命中 20 个预设概念的 **136 条 / 35.3%**）
- **原始记录**：[raw/2026-12-04-unlabeled-cluster-discovery.md](raw/2026-12-04-unlabeled-cluster-discovery.md)

---

## 一、无监督聚类自动浮现的 7 个隐藏跨仓热点

| # | 发现的主题簇 | 跨仓覆盖 | 代表实证锚点 PR | 建议归属 Domain |
| :-: | :--- | :---: | :--- | :---: |
| **1** | **Score Centering + Bounded Sampling-Support Replay**（截断采样支撑集重放与得分中心化） | **5/9** | `nemo-rl` [#4818](https://github.com/NVIDIA-NeMo/RL/pull/4818)、`slime` [#2405](https://github.com/THUDM/slime/pull/2405)/[#2457](https://github.com/THUDM/slime/pull/2457)、`relax` [#440](https://github.com/redai-studio/Relax/pull/440)、`miles` [#3354](https://github.com/radixark/miles/pull/3354)、`skyrl` [#2237](https://github.com/skyrl-project/SkyRL/pull/2237) | `03` |
| **2** | **In-Flight Rollout Checkpoint / Rollback & 前缀恢复**（在途队列、生成前缀与路由快照回滚） | **4/9** | `prime-rl` [#4456](https://github.com/PrimeIntellect-ai/prime-rl/pull/4456)/[#4297](https://github.com/PrimeIntellect-ai/prime-rl/pull/4297)、`nemo-rl` [#4506](https://github.com/NVIDIA-NeMo/RL/pull/4506)/[#4612](https://github.com/NVIDIA-NeMo/RL/pull/4612)、`slime` [#2427](https://github.com/THUDM/slime/pull/2427)/[#2482](https://github.com/THUDM/slime/pull/2482)、`relax` [#705](https://github.com/redai-studio/Relax/pull/705)/[#461](https://github.com/redai-studio/Relax/pull/461) | `07` |
| **3** | **Shared-Prefix Packing / Tree Training**（共享前缀树状打包训练） | **2/9** | `verl` [#8300](https://github.com/verl-project/verl/pull/8300) [OPEN]、`areal` [#804](https://github.com/areal-project/AReaL/pull/804) | `03` |
| **4** | **CPU / Disk Optimizer Offload & 训推共享 GPU 协调** | **4/9** | `areal` [#1613](https://github.com/areal-project/AReaL/pull/1613)/[#1500](https://github.com/areal-project/AReaL/pull/1500)/[#1555](https://github.com/areal-project/AReaL/pull/1555)、`skyrl` [#2490](https://github.com/skyrl-project/SkyRL/pull/2490)、`relax` [#677](https://github.com/redai-studio/Relax/pull/677)/[#729](https://github.com/redai-studio/Relax/pull/729) [OPEN]/[#626](https://github.com/redai-studio/Relax/pull/626)、`slime` [#357](https://github.com/THUDM/slime/pull/357) | `05` |
| **5** | **推理路由演进：PD 分离 / Dynamo / 自适应并发控制** | **4/9** | `skyrl` [#1467](https://github.com/skyrl-project/SkyRL/pull/1467)、`nemo-rl` [#4905](https://github.com/NVIDIA-NeMo/RL/pull/4905)/[#4979](https://github.com/NVIDIA-NeMo/RL/pull/4979)/[#5115](https://github.com/NVIDIA-NeMo/RL/pull/5115)/[#2420](https://github.com/NVIDIA-NeMo/RL/pull/2420)、`prime-rl` [#4403](https://github.com/PrimeIntellect-ai/prime-rl/pull/4403)/[#4273](https://github.com/PrimeIntellect-ai/prime-rl/pull/4273)/[#4015](https://github.com/PrimeIntellect-ai/prime-rl/pull/4015)、`relax` [#805](https://github.com/redai-studio/Relax/pull/805) | `01` / `05` |
| **6** | **下一代在线蒸馏：跨词表 & Hidden-State 传输** | **2/9** | `verl` [#8827](https://github.com/verl-project/verl/pull/8827) [OPEN]、`nemo-rl` [#2508](https://github.com/NVIDIA-NeMo/RL/pull/2508) | `03` |
| **7** | **Megatron-Bridge 统一桥接 + QSA 稀疏注意力 / Chunked Loss** | **4/9** | `verl` [#4063](https://github.com/verl-project/verl/pull/4063)、`skyrl` [#2513](https://github.com/skyrl-project/SkyRL/pull/2513)、`nemo-rl` [#2188](https://github.com/NVIDIA-NeMo/RL/pull/2188)/[#2036](https://github.com/NVIDIA-NeMo/RL/pull/2036)、`relax` [#691](https://github.com/redai-studio/Relax/pull/691) | `04` / `05` |

---

## 二、同时暴露出的 3 类推荐算法自检问题（用于反哺 `v2`）

1. **`noise_rules.json` 噪音漏网**：`roll #68`（`translate comment to English`）、`roll #70`（其 Revert）、`roll #413`（纯架构文档）、`slime #1329`（`code sync`）混进了精读榜。
2. **`domains.json` 既有概念正则偏窄**：`areal #304`（`Lora Feature`）、`miles #1792`（`Native LoRA`）、`relax #377`（`immutable adapter publication`）实质属于 `lora_online_serving_rl`，但因标题未覆盖全正则而落入无标签池。
3. **新模型/异构硬件适配占槽**：Qwen3.5/3.8、DeepSeek-V4.1、NPU/AMD 适配占用了可观的无标签名额，建议在 Stage 4 重排中增设单类适配槽位上限。
