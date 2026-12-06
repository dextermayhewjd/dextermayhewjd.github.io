> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回本周期检索总表](README.md)

# 2026-12-04 · 除 Weight / Delta / Transfer 外跨仓集体核心机制盘点

- **检索日期**：2026-12-04
- **数据底座**：`snapshots/2026-12-04`（9 仓 / 26,517 PR）
- **检索对象**：`runs/v1-baseline`（[comparison/](../runs/v1-baseline/comparison/05_diffusion_matrix.md)）+ [mechanisms/README.md](../../../mechanisms/README.md)
- **原始记录**：[raw/2026-12-04-cross-framework-convergence.md](raw/2026-12-04-cross-framework-convergence.md)

---

## 一、检索目的

在已经梳理过 **Delta Weight Sync**（`5/9` 核心合入）、**NIXL/IPC/P2P 权重传输**（`8/9` 核心合入）和 **TransferQueue 异步缓冲队列**（`6/9` 核心合入）之后，盘点 9 个后训练 RL 框架在集体层面还收敛了哪些核心机制，以及各自的扩散速度与个体分叉。

---

## 二、归类整理后的主稿结论

### 1. 第一梯队（9/9 与 8/9 强收敛：行业标配）

| 机制 | `domains.json` 键 | 核心合入仓数 | 1st→4th 扩散时滞 | 核心工程问题 |
| :--- | :--- | :---: | --: | :--- |
| 外部 Agent Harness / 沙箱 | `agent_sandbox_harness` | **9/9** | 189d | 多轮工具调用、黑盒 Agent 与沙箱隔离 |
| VLM / Omni 全模态 RL 闭环 | `multimodal_vlm_omni_rl` | **9/9** | 209d | 动态分辨率多图打包、M-RoPE 与图像占位符对齐 |
| FP8 / NVFP4 / QAT 训推低精度闭环 | `fp8_fp4_qat_low_precision` | **8/9**（9/9 命中） | 91d | 训练端导出量化表示、推理端原样加载，防隐性分布漂移 |
| On-Policy Distillation（OPD） | `on_policy_distillation_opd` | **8/9**（9/9 命中） | **67d** | 教师模型旁路逐 token 给 logprob 监督，缓解 0/1 稀疏奖励 |
| 全异步解耦与 Staleness 控流 | `fully_async_and_staleness` | **8/9** | 144d | 解耦训推阻塞，`max_staleness` 控 Off-Policy 陈旧度 |
| Remove Padding / 变长序列打包 | `sequence_packing_varlen` | **8/9** | 231d | 配合 Ulysses/Ring-Attn CP 与 `cu_seqlens` 提升长上下文吞吐 |
| Rollout 投机解码 / MTP 加速 | `speculative_decoding_rollout` | **8/9**（9/9 命中） | 182d | 压缩 RL 中占比最高的 Rollout 生成延迟 |
| FSDP2 / TorchTitan / DTensor 后端 | `fsdp2_torchtitan_backend` | **8/9** | 160d | 向 PyTorch 原生分布式抽象收敛 |

### 2. 第二梯队（7/9 强收敛：深水区稳态与复用）

- **MoE 路由重放（R2/R3）**（`moe_routing_replay_r2_r3`，7/9 核心合入 / 8/9 命中，156d）：记录推理端 MoE Top-K 路由供训练端重放；常配合 **训推分布对齐 TIS/MIS/TOP**（`train_infer_mismatch_tis_top`，5/9 核心合入 / 7/9 命中）。
- **长尾中断续跑**（`partial_rollout_abort`，7/9 核心合入，270d）：中断保存前缀/KV，换新权重后带 per-token version 续跑。
- **Prefix Cache 与会话亲和路由**（`prefix_cache_session_affinity`，7/9 核心合入 / 8/9 命中，136d）：多轮会话绑定同一推理实例复用 KV Cache。
- **LoRA 在线发布 / Multi-LoRA RL**（`lora_online_serving_rl`，7/9 核心合入 / 8/9 命中，91d）：会话绑定 + 引用计数安全回收。

### 3. 第三梯队（5–6/9 关键底座与个体分叉）

- **TITO / Token 级轨迹连续性**（`tito_token_continuity`，5/9 核心合入 / 6/9 命中）：多轮直接保留 token IDs 与 logprobs，避免 decode→re-encode 导致 BPE/标签漂移。
- **Server Mode 独立推理服务化**（`server_mode_rollout`，5/9 核心合入 / 8/9 命中）。
- **Straggler 诊断与弹性容错**（`straggler_fault_tolerance`，5/9 核心合入 / 6/9 命中）。
- **Tinker API 训练服务化接口**（`tinker_training_service_api`，4/9 核心合入，显著分叉于 `skyrl`/`miles`/`areal`/`verl`）。

---

## 三、对漏斗的反馈

1. 以上 20 项均属于 `domains.json` 预设词表内的收敛统计；
2. 词表外的高产域（尤其是 `05-engine-and-resource-abstraction` 的 13,853 次命中和 `07-observability-and-resilience` 的 1,431 次命中）仍存在大量未建探针的候选机制，需结合“无概念高分 PR 聚类”继续扩表。
