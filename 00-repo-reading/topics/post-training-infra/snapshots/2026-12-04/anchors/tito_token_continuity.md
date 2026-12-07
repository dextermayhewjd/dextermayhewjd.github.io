> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [精读专题](../../../mechanisms/tito-token-continuity/README.md)

# PR 锚点 · TITO / Token 级连续轨迹（`tito_token_continuity`）

- **所属 Domain**：`Domain 01 · Rollout 与轨迹样本构建` · **跨仓覆盖**：`5/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/tito_token_continuity.json](raw/tito_token_continuity.json)
- **扩散基准**：Originator = `slime`（2025-08-04 [#133](https://github.com/THUDM/slime/pull/133)） · 1st→4th 扩散时滞 `185d` · 全量 `01_features` 主命中共 **146 条 PR**（`04_shortlist` 入选 11 条，5/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. 核心 TITO 引擎集成与默认为真** | `slime` [#133](https://github.com/THUDM/slime/pull/133)、[#191](https://github.com/THUDM/slime/pull/191)、[#242](https://github.com/THUDM/slime/pull/242)<br>`verl` [#2759](https://github.com/verl-project/verl/pull/2759)、[#6779](https://github.com/verl-project/verl/pull/6779)<br>`skyrl` [#152](https://github.com/skyrl-project/SkyRL/pull/152)、[#260](https://github.com/skyrl-project/SkyRL/pull/260)<br>`miles` [#502](https://github.com/radixark/miles/pull/502)、[#784](https://github.com/radixark/miles/pull/784)<br>`prime-rl` [#1847](https://github.com/PrimeIntellect-ai/prime-rl/pull/1847)、[#1851](https://github.com/PrimeIntellect-ai/prime-rl/pull/1851) | MERGED | 接入 SGLang `/generate` 与 HTTP `/completion` 原生 token-in/token-out 路径；默认启用多轮连续 token 轨迹替代文本重编码 |
| **2. 黑盒 CLI 历史匹配、模板校验与分叉保护** | `slime` [#2005](https://github.com/THUDM/slime/pull/2005)、[#1359](https://github.com/THUDM/slime/pull/1359)、[#2467](https://github.com/THUDM/slime/pull/2467) [OPEN]<br>`verl` [#8463](https://github.com/verl-project/verl/pull/8463)<br>`miles` [#4747](https://github.com/radixark/miles/pull/4747)<br>`skyrl` [#233](https://github.com/skyrl-project/SkyRL/pull/233)、[#438](https://github.com/skyrl-project/SkyRL/pull/438)<br>`nemo-rl` [#5128](https://github.com/NVIDIA-NeMo/RL/pull/5128) [OPEN]、[#5442](https://github.com/NVIDIA-NeMo/RL/pull/5442) [OPEN] | MERGED<br>OPEN | 核对连续 token 合并与 chat template 一致性；按模型家族强制延续角色约束与 TITO verifier 拆分；支持外部代理缓存历史复用与增量分词 |
| **3. 多模态连续 Token、边界长度与预分词优化** | `verl` [#6804](https://github.com/verl-project/verl/pull/6804)<br>`miles` [#4272](https://github.com/radixark/miles/pull/4272)、[#4633](https://github.com/radixark/miles/pull/4633)<br>`prime-rl` [#1843](https://github.com/PrimeIntellect-ai/prime-rl/pull/1843)、[#1938](https://github.com/PrimeIntellect-ai/prime-rl/pull/1938)、[#2053](https://github.com/PrimeIntellect-ai/prime-rl/pull/2053)<br>`skyrl` [#1927](https://github.com/skyrl-project/SkyRL/pull/1927)、[#1961](https://github.com/skyrl-project/SkyRL/pull/1961)<br>`prime-rl` [#2446](https://github.com/PrimeIntellect-ai/prime-rl/pull/2446) [CLOSED] | MERGED<br>CLOSED | 在 token 空间直接构造 VLM / 视频多模态输入；在调用 TITO 端点前校验 prompt 长度以计算 `max_tokens`；预分词数据与 mmap 落盘 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [VLM / Omni 全模态 RL 训练闭环](multimodal_vlm_omni_rl.md)**：`verl` [#6804](https://github.com/verl-project/verl/pull/6804)（多模态 Continuous Token）、`miles` [#4610](https://github.com/radixark/miles/pull/4610) / [#4633](https://github.com/radixark/miles/pull/4633)（Qwen3.5 视频 RL 后台重建 token 空间输入）。
- **交叉 [外部 Agent Harness / 沙箱 / 工具环境](agent_sandbox_harness.md)**：`miles` [#502](https://github.com/radixark/miles/pull/502)、`slime` [#2005](https://github.com/THUDM/slime/pull/2005)（黑盒 CLI 接入下由 Adapter/Proxy 保住连续前缀）。
- **交叉 [FP8 / NVFP4 / QAT 训推低精度闭环](fp8_fp4_qat_low_precision.md)**：`verl` [#7224](https://github.com/verl-project/verl/pull/7224)、`miles` [#2791](https://github.com/radixark/miles/pull/2791)（FP8 Qwen3.6 TITO 验证）。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（5/9 仓合入），已落地精读专题 [mechanisms/tito-token-continuity/README.md](../../../mechanisms/tito-token-continuity/README.md) 与完整两轮场景 [scenarios/trajectory-management](../../../scenarios/trajectory-management/README.md)（重点核对了 Slime `18868a79` `_session_prompt_ids` 与 Dressage `3e3142fe`）。
- 如需对比框架内连续 token 演进（不经过黑盒文本代理），优先核对 `verl` [#6779](https://github.com/verl-project/verl/pull/6779) 与 [#8463](https://github.com/verl-project/verl/pull/8463)。
