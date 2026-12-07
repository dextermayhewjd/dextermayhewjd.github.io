> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md)

# PR 锚点 · LoRA 在线发布 / Multi-LoRA RL（`lora_online_serving_rl`）

- **所属 Domain**：`Domain 04 · 权重同步与低精度闭环` · **跨仓覆盖**：`7/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/lora_online_serving_rl.json](raw/lora_online_serving_rl.json)
- **扩散基准**：Originator = `skyrl`（2025-10-05 [#389](https://github.com/skyrl-project/SkyRL/pull/389)） · 1st→4th 扩散时滞 `91d` · 全量 `01_features` 主命中共 **254 条 PR**（`04_shortlist` 主命中 14 条，7/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. Multi-LoRA 并发训练与单 Base Model 共享服务** | `skyrl` [#389](https://github.com/skyrl-project/SkyRL/pull/389)、[#1579](https://github.com/skyrl-project/SkyRL/pull/1579)、[#1621](https://github.com/skyrl-project/SkyRL/pull/1621)<br>`prime-rl` [#1433](https://github.com/PrimeIntellect-ai/prime-rl/pull/1433)、[#3356](https://github.com/PrimeIntellect-ai/prime-rl/pull/3356)<br>`nemo-rl` [#4234](https://github.com/NVIDIA-NeMo/RL/pull/4234)<br>`roll` [#378](https://github.com/alibaba/ROLL/pull/378) [OPEN] | MERGED<br>OPEN | 在 MLP / MoE 专家层支持多套 LoRA adapter 并存与共享；一个 Base Model 上并发服务多实验 adapter 并对接 Tinker / RLix 控制面 |
| **2. Adapter 仅增量同步（内存 IPC / PEFT 磁盘导出）** | `verl` [#3523](https://github.com/verl-project/verl/pull/3523)、[#4632](https://github.com/verl-project/verl/pull/4632)、[#5769](https://github.com/verl-project/verl/pull/5769)、[#7327](https://github.com/verl-project/verl/pull/7327)<br>`skyrl` [#2179](https://github.com/skyrl-project/SkyRL/pull/2179)、[#2305](https://github.com/skyrl-project/SkyRL/pull/2305)<br>`miles` [#896](https://github.com/radixark/miles/pull/896)、[#1559](https://github.com/radixark/miles/pull/1559)、[#3318](https://github.com/radixark/miles/pull/3318)、[#4608](https://github.com/radixark/miles/pull/4608)、[#4614](https://github.com/radixark/miles/pull/4614)<br>`areal` [#304](https://github.com/areal-project/AReaL/pull/304)、[#735](https://github.com/areal-project/AReaL/pull/735)、[#1123](https://github.com/areal-project/AReaL/pull/1123)、[#1450](https://github.com/areal-project/AReaL/pull/1450)、[#1579](https://github.com/areal-project/AReaL/pull/1579)<br>`nemo-rl` [#2173](https://github.com/NVIDIA-NeMo/RL/pull/2173)；`prime-rl` [#1073](https://github.com/PrimeIntellect-ai/prime-rl/pull/1073) | MERGED | 通过 `TensorLoRARequest` / `lora.sync_mode=memory` 只传小体积 adapter（免合入底模与全量 refit）；统一 PEFT 标准键名与 Megatron-Bridge adapter slots |
| **3. 不可变版本发布、会话绑定与安全回收** | `relax` [#476](https://github.com/redai-studio/Relax/pull/476)、[#377](https://github.com/redai-studio/Relax/pull/377) [OPEN]、[#382](https://github.com/redai-studio/Relax/pull/382) [OPEN]、[#255](https://github.com/redai-studio/Relax/pull/255) [OPEN] | MERGED<br>OPEN | 为常驻多轮会话发布不可变 adapter 版本并做 Session Pinning，等旧会话全部退出后再安全回收旧版显存 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [Tinker API / 训练服务化接口](tinker_training_service_api.md)**：共享 61 条核心 PR（高度耦合！），如 `skyrl` [#1621](https://github.com/skyrl-project/SkyRL/pull/1621)（Multi-LoRA + Tinker）、`miles` [#3318](https://github.com/radixark/miles/pull/3318)（面向多租户/多实验的服务化接口底座就是 Multi-LoRA）。
- **交叉 [Prefix Cache 与会话亲和路由](prefix_cache_session_affinity.md)**：`skyrl` [#2439](https://github.com/skyrl-project/SkyRL/pull/2439) [OPEN]（按 adapter 加载次数对前缀缓存加盐）。
- **交叉 [全异步解耦与 Staleness 控流](fully_async_and_staleness.md)**：`miles` [#3198](https://github.com/radixark/miles/pull/3198)、[#1717](https://github.com/radixark/miles/pull/1717)（异步推进下多版本 adapter 生命周期协调）。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（7/9 仓合入，扩散仅 91 天）；目前尚未建立 `mechanisms/` 精读专题，对应阅读清单位置 18（`#10`）。
- 对本岗位而言，除 `verl #4632`（`TensorLoRARequest` 仅同步 adapter）外，最该精读的是第 3 子方向的 **`relax #476`（不可变发布、会话绑定与安全回收）**。
