> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md)

# PR 锚点 · Tinker API / 训练服务化接口（`tinker_training_service_api`）

- **所属 Domain**：`Domain 05 · 执行引擎、资源拓扑与服务化` · **跨仓覆盖**：`4/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/tinker_training_service_api.json](raw/tinker_training_service_api.json)
- **扩散基准**：Originator = `skyrl`（2025-10-04 [#388](https://github.com/skyrl-project/SkyRL/pull/388)） · 1st→4th 扩散时滞 `342d` · 全量 `01_features` 主命中共 **554 条 PR**（`04_shortlist` 主命中 14 条，4/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. Gateway 协议面、TrainingWorker 原语与服务化控制器** | `skyrl` [#388](https://github.com/skyrl-project/SkyRL/pull/388)、[#1068](https://github.com/skyrl-project/SkyRL/pull/1068)、[#1135](https://github.com/skyrl-project/SkyRL/pull/1135)、[#1139](https://github.com/skyrl-project/SkyRL/pull/1139)、[#1140](https://github.com/skyrl-project/SkyRL/pull/1140)、[#1187](https://github.com/skyrl-project/SkyRL/pull/1187)<br>`verl` [#4371](https://github.com/verl-project/verl/pull/4371)、[#6717](https://github.com/verl-project/verl/pull/6717)、[#7109](https://github.com/verl-project/verl/pull/7109)、[#7454](https://github.com/verl-project/verl/pull/7454)<br>`areal` [#1169](https://github.com/areal-project/AReaL/pull/1169)、[#1315](https://github.com/areal-project/AReaL/pull/1315)、[#1363](https://github.com/areal-project/AReaL/pull/1363)<br>`miles` [#2841](https://github.com/radixark/miles/pull/2841)、[#2844](https://github.com/radixark/miles/pull/2844)、[#2845](https://github.com/radixark/miles/pull/2845) | MERGED | 向上游算法团队暴露 `forward_backward / optim_step / sample / save_weights` 等标准化 RPC 原语，并将 Gateway 与底层 Controller / Worker 解耦为微服务 |
| **2. Multi-LoRA Slot 绑定、模型结构适配与外置权重生命周期** | `miles` [#3198](https://github.com/radixark/miles/pull/3198)、[#3210](https://github.com/radixark/miles/pull/3210)、[#3318](https://github.com/radixark/miles/pull/3318)、[#3899](https://github.com/radixark/miles/pull/3899)、[#3905](https://github.com/radixark/miles/pull/3905)、[#4608](https://github.com/radixark/miles/pull/4608)、[#4625](https://github.com/radixark/miles/pull/4625)、[#4762](https://github.com/radixark/miles/pull/4762) [OPEN]、[#4764](https://github.com/radixark/miles/pull/4764) [OPEN]<br>`skyrl` [#1621](https://github.com/skyrl-project/SkyRL/pull/1621)、[#2464](https://github.com/skyrl-project/SkyRL/pull/2464) | MERGED<br>OPEN | 在单服务底座上用 Multi-LoRA 承接多租户 / 多实验（含输出层与 shared-outer MoE LoRA）；支持外部下载权重、Checkpoint TTL 自动过期与 slot 清理 |
| **3. 服务侧权重同步、多模态 Sampling 与运行时观测** | `skyrl` [#539](https://github.com/skyrl-project/SkyRL/pull/539)、[#1464](https://github.com/skyrl-project/SkyRL/pull/1464)、[#1484](https://github.com/skyrl-project/SkyRL/pull/1484)、[#2190](https://github.com/skyrl-project/SkyRL/pull/2190)<br>`areal` [#1214](https://github.com/areal-project/AReaL/pull/1214)、[#1310](https://github.com/areal-project/AReaL/pull/1310)、[#1516](https://github.com/areal-project/AReaL/pull/1516)、[#1622](https://github.com/areal-project/AReaL/pull/1622)、[#1721](https://github.com/areal-project/AReaL/pull/1721)、[#1903](https://github.com/areal-project/AReaL/pull/1903) | MERGED | 为运行中的 Tinker 服务开启 torch profiling、AWEX CUDA IPC 权重切换、多模态 `ModelInputChunks` 采样及 Arena/Partial Rollout 流控 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [LoRA 在线发布 / Multi-LoRA RL](lora_online_serving_rl.md)**：共享 **61 条 PR**（`miles #2841/#2845/#3318/#4608`、`skyrl #1621/#2464`），Multi-LoRA 是 Tinker 多实验共享底座服务的核心承载形态。
- **交叉 [VLM / Omni 全模态 RL 训练闭环](multimodal_vlm_omni_rl.md)**：共享 7 条 PR（`skyrl` [#1464](https://github.com/skyrl-project/SkyRL/pull/1464)、[#1484](https://github.com/skyrl-project/SkyRL/pull/1484) 把多模态渲染与采样纳入 Tinker 协议）。
- **交叉 [外部 Agent Harness / 沙箱 / 工具环境](agent_sandbox_harness.md)**：`miles` [#3684](https://github.com/radixark/miles/pull/3684)（基于官方 capture 的 Tinker + Harbor Agentic 配方）。
- **交叉 [FSDP2 / TorchTitan / DTensor 现代 PyTorch 后端](fsdp2_torchtitan_backend.md)**：`miles` [#4625](https://github.com/radixark/miles/pull/4625)、[#4764](https://github.com/radixark/miles/pull/4764) [OPEN]、`verl` [#6717](https://github.com/verl-project/verl/pull/6717)（将 TorchTitan / FSDP2 执行后端封装为 Tinker 原语与 Gateway）。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（4/9 仓合入：`skyrl`、`verl`、`areal`、`miles`），暂未建独立 `mechanisms/` 精读专题。
- 对应阅读清单位置 20（`#11`），建议放在阶段 4 收官阅读：用前面读通的异步采样、权重同步、Multi-LoRA 与故障恢复链路，反推 `skyrl #388`、`verl #6717` 与 `miles #2844/#2845/#4625` 应向算法调用方暴露或隐藏哪些状态与 TTL/错误边界。
