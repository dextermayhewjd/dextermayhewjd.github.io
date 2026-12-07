> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md)

# PR 锚点 · On-Policy Distillation（OPD）（`on_policy_distillation_opd`）

- **所属 Domain**：`Domain 03 · 训练打包与训推一致性` · **跨仓覆盖**：`8/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/on_policy_distillation_opd.json](raw/on_policy_distillation_opd.json)
- **扩散基准**：Originator = `nemo-rl`（2025-09-29 [#1006](https://github.com/NVIDIA-NeMo/RL/pull/1006)） · 1st→4th 扩散时滞 **67d**（全榜最快） · 全量 `01_features` 主命中共 **243 条 PR**（`04_shortlist` 主命中 23 条，8/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. 单/多后端 OPD 算法与异步配方落地** | `nemo-rl` [#1006](https://github.com/NVIDIA-NeMo/RL/pull/1006)<br>`verl` [#3975](https://github.com/verl-project/verl/pull/3975)、[#5041](https://github.com/verl-project/verl/pull/5041)<br>`slime` [#673](https://github.com/THUDM/slime/pull/673)、[#1538](https://github.com/THUDM/slime/pull/1538)、[#2085](https://github.com/THUDM/slime/pull/2085)、[#2254](https://github.com/THUDM/slime/pull/2254)<br>`miles` [#993](https://github.com/radixark/miles/pull/993)、[#994](https://github.com/radixark/miles/pull/994)<br>`areal` [#964](https://github.com/areal-project/AReaL/pull/964)、[#1376](https://github.com/areal-project/AReaL/pull/1376)、[#1838](https://github.com/areal-project/AReaL/pull/1838)<br>`skyrl` [#585](https://github.com/skyrl-project/SkyRL/pull/585)、[#2256](https://github.com/skyrl-project/SkyRL/pull/2256)、[#2311](https://github.com/skyrl-project/SkyRL/pull/2311)<br>`prime-rl` [#1458](https://github.com/PrimeIntellect-ai/prime-rl/pull/1458)、[#2546](https://github.com/PrimeIntellect-ai/prime-rl/pull/2546)、[#2746](https://github.com/PrimeIntellect-ai/prime-rl/pull/2746) | MERGED | 实时采样学生轨迹并向教师模型取逐 token logprob 监督；将 OPD 从优势估计器解耦为独立模式，支持异步 1/2-step off-policy 蒸馏与 rollout 温度一致打分 |
| **2. 多教师（MOPD）与多模态视觉教师** | `verl` [#6051](https://github.com/verl-project/verl/pull/6051)<br>`nemo-rl` [#3978](https://github.com/NVIDIA-NeMo/RL/pull/3978)、[#4045](https://github.com/NVIDIA-NeMo/RL/pull/4045)、[#4554](https://github.com/NVIDIA-NeMo/RL/pull/4554)<br>`relax` [#437](https://github.com/redai-studio/Relax/pull/437)、[#569](https://github.com/redai-studio/Relax/pull/569)<br>`areal` [#1592](https://github.com/areal-project/AReaL/pull/1592) | MERGED | 支援多教师 checkpoint、全词表监督以及视觉学生联合文本+视觉教师（MOPD）；教师响应追踪与 SGLang 原生图像处理 |
| **3. 跨词表 / 前缀重放与尾部 Top-K 蒸馏优化** | `verl` [#7855](https://github.com/verl-project/verl/pull/7855)、[#8654](https://github.com/verl-project/verl/pull/8654)<br>`miles` [#3741](https://github.com/radixark/miles/pull/3741)、[#3372](https://github.com/radixark/miles/pull/3372)<br>`relax` [#274](https://github.com/redai-studio/Relax/pull/274) [OPEN]<br>`areal` [#1452](https://github.com/areal-project/AReaL/pull/1452) [OPEN]、[#1745](https://github.com/areal-project/AReaL/pull/1745) [OPEN] | MERGED<br>OPEN | 尾部感知 Top-K KL 与融合线性交叉熵降低词表显存；隔离教师推理 Radix Cache；探索跨词表/跨架构蒸馏（EOPD）与前缀重放 OPD |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [VLM / Omni 全模态 RL 训练闭环](multimodal_vlm_omni_rl.md)**：`nemo-rl` [#4429](https://github.com/NVIDIA-NeMo/RL/pull/4429)、`verl` [#8654](https://github.com/verl-project/verl/pull/8654)（全模态任务下教师与学生的融合蒸馏算子）。
- **交叉 [独立异步缓冲队列](transfer_queue_buffer.md)**：`nemo-rl` [#4045](https://github.com/NVIDIA-NeMo/RL/pull/4045)（多教师全词表 logits 通过队列/数据面协调传递）。
- **交叉 [Prefix Cache 与会话亲和路由](prefix_cache_session_affinity.md)**：`miles` [#3372](https://github.com/radixark/miles/pull/3372)、`skyrl` [#2311](https://github.com/skyrl-project/SkyRL/pull/2311)（拉起教师服务并隔离不同调用的 prefix cache）。
- **交叉 [RL 专用融合 Kernel](fused_rl_kernels.md)**：`verl` [#8654](https://github.com/verl-project/verl/pull/8654)、`miles` [#3741](https://github.com/radixark/miles/pull/3741)（OPD 需要取全词表或 Top-K KL，倒逼 logprob 融合 Kernel 落地）。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（8/9 仓合入，扩散速度 67 天位列全榜第一）；目前尚未建立 `mechanisms/` 精读专题，对应阅读清单位置 15（`#16`）。
- 建议从 `miles #993`（解耦 OPD 与优势估计器）和 `slime #2085`（按 rollout 温度给教师 logprob 打分）切入，弄清学生采样位置与教师监督信号如何严格对齐。
