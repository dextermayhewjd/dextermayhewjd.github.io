> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回本周期检索总表](README.md)

# 2026-12-04 · Mega Kernel 与 RL 专用融合 Kernel 调研

- **检索日期**：2026-12-04
- **数据底座**：`snapshots/2026-12-04`
- **检索对象**：`runs/v1-baseline`（9 仓共 385 条 `04_shortlist` + `01~04` 审计抽检表；本地无全量 `raw/prs.jsonl`）
- **原始记录**：[raw/2026-12-04-mega-kernel-and-fused-ops.md](raw/2026-12-04-mega-kernel-and-fused-ops.md)

---

## 一、检索结论摘要

1. **严格意义上的 `Mega Kernel` / `Mirage` / `MPK`（整层/跨层持久化超级 CUDA Kernel）**：在当前 9 仓 `filtered/` 产物中 **0 命中**。通用整层级 Mega Kernel 与 CUDA Graph 主要下沉在底层推理引擎（`SGLang` / `vLLM` / `TRT-LLM`）与训练底座（`Megatron-Core` / `TorchTitan`）。
2. **RL 框架自研/集成的专用融合 Kernel**：在 **6/9 框架**（`verl`、`miles`、`slime`、`prime-rl`、`skyrl`、`nemo-rl`）的 `filtered/` 中已有明确落地，集中在三类底座不覆盖或 RL 必炸的场景：

| 类别 | 代表框架与 PR | 状态 | 解决的核心痛点 |
| :--- | :--- | :---: | :--- |
| **Fused Linear Cross-Entropy / Logprob + Entropy** | `verl` [#8654](https://github.com/verl-project/verl/pull/8654) (TileLang)、[#8096](https://github.com/verl-project/verl/pull/8096)<br>`miles` [#3741](https://github.com/radixark/miles/pull/3741) (Triton)<br>`nemo-rl` [#5514](https://github.com/NVIDIA-NeMo/RL/pull/5514)<br>`slime` [#2383](https://github.com/THUDM/slime/pull/2383) | MERGED<br>MERGED<br>MERGED<br>OPEN | 避免 RL 算 logprob/entropy/KL 时物化 `[B, S, V]` 完整词表 logits 导致 OOM |
| **MoE Overlap & SM100 NVFP4 Kernel** | `prime-rl` [#3651](https://github.com/PrimeIntellect-ai/prime-rl/pull/3651)、[#3120](https://github.com/PrimeIntellect-ai/prime-rl/pull/3120)<br>`skyrl` [#2685](https://github.com/skyrl-project/SkyRL/pull/2685) | MERGED / CLOSED<br>MERGED | MoE 通信-计算重叠集成；Blackwell SM100 NVFP4 往返融合（防训推数值偏移） |
| **独立 Kernel 层 / 确定性 Attention / 梯度累积融合** | `miles` [#3606](https://github.com/radixark/miles/pull/3606)、[#3607](https://github.com/radixark/miles/pull/3607)、[#4026](https://github.com/radixark/miles/pull/4026)、[#3597](https://github.com/radixark/miles/pull/3597)<br>`skyrl` [#691](https://github.com/skyrl-project/SkyRL/pull/691) | MERGED / OPEN<br>MERGED | 独立 `miles/kernels` 模块、确定性 DSA Top-K/GDN（对齐训推）、前反向融合梯度累积 |

---

## 二、对漏斗的反馈（盲区发现）

- `domains.json` 当前的 20 个概念中**没有**为 `fused_logprob_kernel` / `custom_rl_kernels` 设置独立探针；
- 但这批 PR 依靠 `cross_module_fanout`、`log_churn` 和 `arch_score` 自动冲进了 `04_shortlist.md` 和 `02_recall_audit.md`，证明漏斗的结构信号有效，同时说明应在 P1 扩表时评估是否把「RL 融合算子 / 确定性 Kernel」加入 `domains.json`。
