> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [联立调研：无标签热点聚类](../searches/2026-12-04-unlabeled-cluster-discovery.md)

# PR 锚点 · Megatron-Bridge 统一桥接 + QSA / Chunked Loss（`megatron_bridge_unified_adapter`）

- **所属 Domain**：`Domain 05 · 执行引擎、资源拓扑与服务化` · **跨仓覆盖**：`4/9`（`v1-baseline` 主表盲区聚类口径）
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/megatron_bridge_unified_adapter.json](raw/megatron_bridge_unified_adapter.json)
- **检索口径**：属 `v1-baseline` 词表盲区热点，源自 [2026-12-04-unlabeled-cluster-discovery.md](../searches/2026-12-04-unlabeled-cluster-discovery.md)（共引用 5 条检索记录，`04_shortlist` 命中 5 条）及全量 `01_features` 标题正则补充命中（281 条 PR）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. Megatron-Bridge 统一替换 Legacy mBridge 与插件化加载** | `verl` [#3359](https://github.com/verl-project/verl/pull/3359)、[#4063](https://github.com/verl-project/verl/pull/4063)、[#4528](https://github.com/verl-project/verl/pull/4528)、[#4584](https://github.com/verl-project/verl/pull/4584)、[#6335](https://github.com/verl-project/verl/pull/6335)、[#6951](https://github.com/verl-project/verl/pull/6951)、[#8051](https://github.com/verl-project/verl/pull/8051)<br>`slime` [#939](https://github.com/THUDM/slime/pull/939)、[#1166](https://github.com/THUDM/slime/pull/1166)、[#1184](https://github.com/THUDM/slime/pull/1184)、[#1884](https://github.com/THUDM/slime/pull/1884)、[#2251](https://github.com/THUDM/slime/pull/2251)<br>`miles` [#223](https://github.com/radixark/miles/pull/223)、[#2872](https://github.com/radixark/miles/pull/2872)、[#3291](https://github.com/radixark/miles/pull/3291)、[#3897](https://github.com/radixark/miles/pull/3897)、[#4562](https://github.com/radixark/miles/pull/4562)<br>`areal` [#341](https://github.com/areal-project/AReaL/pull/341)、[#1056](https://github.com/areal-project/AReaL/pull/1056)、[#1107](https://github.com/areal-project/AReaL/pull/1107)、[#1258](https://github.com/areal-project/AReaL/pull/1258)<br>`skyrl` [#1412](https://github.com/skyrl-project/SkyRL/pull/1412)、[#2470](https://github.com/skyrl-project/SkyRL/pull/2470)、[#2558](https://github.com/skyrl-project/SkyRL/pull/2558)、[#2734](https://github.com/skyrl-project/SkyRL/pull/2734)、[#2849](https://github.com/skyrl-project/SkyRL/pull/2849)<br>`nemo-rl` [#905](https://github.com/NVIDIA-NeMo/RL/pull/905)、[#2039](https://github.com/NVIDIA-NeMo/RL/pull/2039)、[#2329](https://github.com/NVIDIA-NeMo/RL/pull/2329)、[#5005](https://github.com/NVIDIA-NeMo/RL/pull/5005) | MERGED | 从手写 `config_mapping` / Legacy `mbridge` 迁移到官方 `Megatron-Bridge`（部分仓库并存 `mbridge` 内化演进如 `slime #2251`），通过 `AutoBridge` 延迟加载插件并对齐并行与 HF 检查点互转 |
| **2. 新架构桥接、PEFT/LoRA 与 TP/EP 权重参数映射** | `verl` [#5599](https://github.com/verl-project/verl/pull/5599)（→ [#7173](https://github.com/verl-project/verl/pull/7173) Revert）、[#7181](https://github.com/verl-project/verl/pull/7181)<br>`slime` [#1179](https://github.com/THUDM/slime/pull/1179)、[#1289](https://github.com/THUDM/slime/pull/1289)、[#1290](https://github.com/THUDM/slime/pull/1290)、[#1624](https://github.com/THUDM/slime/pull/1624)、[#1738](https://github.com/THUDM/slime/pull/1738)<br>`miles` [#1175](https://github.com/radixark/miles/pull/1175)、[#4579](https://github.com/radixark/miles/pull/4579)、[#4623](https://github.com/radixark/miles/pull/4623)、[#4794](https://github.com/radixark/miles/pull/4794)、[#4891](https://github.com/radixark/miles/pull/4891)<br>`areal` [#1123](https://github.com/areal-project/AReaL/pull/1123)、[#1300](https://github.com/areal-project/AReaL/pull/1300)、[#1384](https://github.com/areal-project/AReaL/pull/1384)、[#1372](https://github.com/areal-project/AReaL/pull/1372) [OPEN]、[#1373](https://github.com/areal-project/AReaL/pull/1373) [OPEN]<br>`skyrl` [#1214](https://github.com/skyrl-project/SkyRL/pull/1214)、[#2271](https://github.com/skyrl-project/SkyRL/pull/2271)、[#2619](https://github.com/skyrl-project/SkyRL/pull/2619)、[#2795](https://github.com/skyrl-project/SkyRL/pull/2795)<br>`relax` [#892](https://github.com/redai-studio/Relax/pull/892) | MERGED<br>OPEN | 统一 Qwen3.5/3.8/Qwen4/GLM/Nemotron-H/VLM 与 MTP 层的桥接映射；支持 Megatron-Bridge PEFT/LoRA、量化格式权重同步与 `TP+EP/Hybrid-Mamba` 差分参数映射 |
| **3. QSA 稀疏注意力、CuTe/CP 与 Chunked Linear CE Loss** | `skyrl` [#2513](https://github.com/skyrl-project/SkyRL/pull/2513)<br>`relax` [#691](https://github.com/redai-studio/Relax/pull/691)<br>`nemo-rl` [#2036](https://github.com/NVIDIA-NeMo/RL/pull/2036)、[#2188](https://github.com/NVIDIA-NeMo/RL/pull/2188) | MERGED | 围绕 Qwen 稀疏注意力（QSA）结合 Megatron-Bridge、CuTe 算子与 Context Parallelism；并从 hidden states 计算 chunked linear CE loss 与 YaRN RoPE 缩放 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [VLM / Omni 全模态 RL 训练闭环](multimodal_vlm_omni_rl.md)**：`relax` [#892](https://github.com/redai-studio/Relax/pull/892)、`slime` [#1290](https://github.com/THUDM/slime/pull/1290)、`verl` [#6443](https://github.com/verl-project/verl/pull/6443)/[#6504](https://github.com/verl-project/verl/pull/6504)（通过 Megatron-Bridge 桥接多模态大模型前向与启动）。
- **交叉 [Rollout 投机解码 / MTP 加速](speculative_decoding_rollout.md)**：`verl` [#5323](https://github.com/verl-project/verl/pull/5323)、[#5599](https://github.com/verl-project/verl/pull/5599)、`miles` [#4794](https://github.com/radixark/miles/pull/4794)、[#4891](https://github.com/radixark/miles/pull/4891)（DeepSeek/DSA 布局的 MTP 层权重名映射）。
- **交叉 [增量/差分权重同步](delta_incremental_weight_sync.md)** & **[LoRA 在线发布](lora_online_serving_rl.md)**：`verl` [#7181](https://github.com/verl-project/verl/pull/7181)（`delta_sharded` 直接建立在 Megatron-Bridge 参数映射之上）、`areal` [#1123](https://github.com/areal-project/AReaL/pull/1123)。

---

## 三、底座口径与阅读衔接

- 本项属 `v1-baseline` 词表盲区（主表按聚类实证记 `4/9`：`verl / skyrl / relax / nemo-rl`，`01_features` 正则在 `slime / miles / areal` 同样检出密集桥接 PR），已纳入 `domains.json` 待后续 `v2` 全量重跑刷新覆盖矩阵。
- 暂未列入当前岗位优先清单；阅读 Megatron 到 HF/vLLM 参数名与并行拓扑映射时，可优先从 `verl #4063/#7181` 与 `miles #4891/#4623` 切入。
