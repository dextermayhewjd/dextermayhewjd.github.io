> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [精读草稿（Slime + verl）](../../../mechanisms/server-mode-rollout/README.md)

# PR 锚点 · Server Mode / 独立推理服务化（`server_mode_rollout`）

- **所属 Domain**：`Domain 01 · Rollout 与轨迹样本构建` · **跨仓覆盖**：`5/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/server_mode_rollout.json](raw/server_mode_rollout.json)
- **扩散基准**：Originator = `verl`（2025-04-25 [#1138](https://github.com/verl-project/verl/pull/1138)） · 1st→4th 扩散时滞 `264d` · 全量 `01_features` 主命中共 **612 条 PR**（`04_shortlist` 主命中 16 条，5/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. 独立 Async Server / Router 常驻架构** | `verl` [#1138](https://github.com/verl-project/verl/pull/1138)<br>`slime` [#802](https://github.com/THUDM/slime/pull/802)、[#1605](https://github.com/THUDM/slime/pull/1605)、[#1606](https://github.com/THUDM/slime/pull/1606)<br>`miles` [#899](https://github.com/radixark/miles/pull/899)、[#2051](https://github.com/radixark/miles/pull/2051)、[#2330](https://github.com/radixark/miles/pull/2330)<br>`areal` [#829](https://github.com/areal-project/AReaL/pull/829)<br>`skyrl` [#894](https://github.com/skyrl-project/SkyRL/pull/894) | MERGED | 将推理引擎抽离为独立 `RolloutServerGroup` / `AsyncLLM` / 代理模式（支持 inline 与独立服务双形态），并通过 `RayWorkerManager` 托管 Router 与外部服务化入口 |
| **2. 独立服务下的权重 Refit 与异步 Eval** | `verl` [#8395](https://github.com/verl-project/verl/pull/8395)、[#8780](https://github.com/verl-project/verl/pull/8780)、[#4632](https://github.com/verl-project/verl/pull/4632)<br>`miles` [#1740](https://github.com/radixark/miles/pull/1740) | MERGED | 独立推理服务不再依赖训练端 Monkey-patch，转由 vLLM reload 生命周期或 `sharded_nixl` / `TensorLoRARequest` 完成无全收集 refit；支持向独立 Eval 集群异步派发评测 |
| **3. 服务化承载多模态 / OPD / 采样重放协议** | `miles` [#3354](https://github.com/radixark/miles/pull/3354)、[#4035](https://github.com/radixark/miles/pull/4035)、[#4272](https://github.com/radixark/miles/pull/4272)<br>`areal` [#1496](https://github.com/areal-project/AReaL/pull/1496)、[#1592](https://github.com/areal-project/AReaL/pull/1592)、[#1774](https://github.com/areal-project/AReaL/pull/1774)<br>`verl` [#6051](https://github.com/verl-project/verl/pull/6051)、[#8010](https://github.com/verl-project/verl/pull/8010)<br>`relax` [#279](https://github.com/redai-studio/Relax/pull/279) | MERGED | 服务接口同时承载多教师 OPD、R3 路由载荷、采样支撑集元信息、确定性轨迹重放与 score centering 请求字段 |
| **4. 统一推理服务演进与架构试错** | `relax` [#381](https://github.com/redai-studio/Relax/pull/381) [OPEN]、[#368](https://github.com/redai-studio/Relax/pull/368) / [#428](https://github.com/redai-studio/Relax/pull/428) / [#735](https://github.com/redai-studio/Relax/pull/735) [CLOSED]<br>`roll` [#315](https://github.com/alibaba/ROLL/pull/315) [CLOSED]<br>`prime-rl` [#1164](https://github.com/PrimeIntellect-ai/prime-rl/pull/1164) → [#1187](https://github.com/PrimeIntellect-ai/prime-rl/pull/1187) (Revert) | OPEN<br>CLOSED<br>Revert | Relax 推进 Unified Inference Service（含 GenRM 弹性与生命周期恢复）；Prime-RL 早期 import-time 猴补丁服务化方案被 Revert |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [全异步解耦与 Staleness 控流](fully_async_and_staleness.md)**：`miles` [#1740](https://github.com/radixark/miles/pull/1740)、`verl` [#2981](https://github.com/verl-project/verl/pull/2981)（独立常驻推理服务是全异步生成与训练解耦的前置底座）。
- **交叉 [NIXL / CUDA IPC / P2P 零拷贝权重传输](nixl_ipc_p2p_weight_sync.md)**：`verl` [#8395](https://github.com/verl-project/verl/pull/8395)、[#8780](https://github.com/verl-project/verl/pull/8780)（服务化后如何跨进程高效换权重）。
- **交叉 [推理路由演进：PD 分离 / Dynamo / 自适应并发](pd_disaggregation_and_routing.md)**：`verl` [#6243](https://github.com/verl-project/verl/pull/6243)（Server Mode 进一步向 PD 分离与外置 Router/Dynamo 演进）。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（5/9 仓合入，但仅 `hits01` 就达 612 条，是全异步与 Agent 服务化的核心骨架）；现已建立精读草稿 [Server Mode / 独立推理服务化](../../../mechanisms/server-mode-rollout/README.md)，对应阅读清单位置 05（`#4 Server Mode`）。
