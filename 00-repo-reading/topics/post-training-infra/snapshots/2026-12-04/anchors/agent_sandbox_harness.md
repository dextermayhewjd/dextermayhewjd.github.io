> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [精读专题](../../../mechanisms/agent-sandbox-harness/README.md)

# PR 锚点 · 外部 Agent Harness / 沙箱 / 工具环境（`agent_sandbox_harness`）

- **所属 Domain**：`Domain 01 · Rollout 与轨迹样本构建` · **跨仓覆盖**：`9/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/agent_sandbox_harness.json](raw/agent_sandbox_harness.json)
- **扩散基准**：Originator = `verl`（2025-02-10 [#233](https://github.com/verl-project/verl/pull/233)） · 1st→4th 扩散时滞 `189d` · 全量 `01_features` 主命中共 **443 条 PR**（`04_shortlist` 入选 22 条，9/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. 可插拔 Harness 与多轮 Tool / Agent 循环** | `slime` [#2005](https://github.com/THUDM/slime/pull/2005)、[#1923](https://github.com/THUDM/slime/pull/1923)<br>`verl` [#1037](https://github.com/verl-project/verl/pull/1037)、[#1831](https://github.com/verl-project/verl/pull/1831)、[#1948](https://github.com/verl-project/verl/pull/1948)<br>`areal` [#248](https://github.com/areal-project/AReaL/pull/248)、[#1703](https://github.com/areal-project/AReaL/pull/1703)<br>`prime-rl` [#885](https://github.com/PrimeIntellect-ai/prime-rl/pull/885)、[#2436](https://github.com/PrimeIntellect-ai/prime-rl/pull/2436) | MERGED | 抽离 turn-node TrajectoryManager 与可插拔 Harness 层；SGLang 异步多轮工具调用、OpenAI tool calling schema 与 MCP 工具集成；暴露 `preserve_*_thinking` 渲染控制 |
| **2. Harbor / ROCK / Sandbox 外部执行环境接入** | `verl` [#233](https://github.com/verl-project/verl/pull/233)、[#1429](https://github.com/verl-project/verl/pull/1429)、[#1525](https://github.com/verl-project/verl/pull/1525)<br>`slime` [#1956](https://github.com/THUDM/slime/pull/1956)、[#1958](https://github.com/THUDM/slime/pull/1958)<br>`skyrl` [#80](https://github.com/skyrl-project/SkyRL/pull/80)、[#222](https://github.com/skyrl-project/SkyRL/pull/222)、[#923](https://github.com/skyrl-project/SkyRL/pull/923)、[#1542](https://github.com/skyrl-project/SkyRL/pull/1542)、[#2741](https://github.com/skyrl-project/SkyRL/pull/2741)<br>`roll` [#216](https://github.com/alibaba/ROLL/pull/216)、[#384](https://github.com/alibaba/ROLL/pull/384)、[#251](https://github.com/alibaba/ROLL/pull/251)<br>`relax` [#414](https://github.com/redai-studio/Relax/pull/414)、[#891](https://github.com/redai-studio/Relax/pull/891) [OPEN] | MERGED<br>OPEN | 独立 `slime/agent/` 沙箱模块；SkyRL 上游接入 Harbor 并演进到 step-wise 训练与独立 `skyrl/integration`；ROLL 接入 ROCK 原生环境与 MCP 客户端 |
| **3. 协议健壮性、并发锁修复与越界约束** | `slime` [#2161](https://github.com/THUDM/slime/pull/2161)、[#2239](https://github.com/THUDM/slime/pull/2239)、[#1427](https://github.com/THUDM/slime/pull/1427)<br>`nemo-rl` [#3103](https://github.com/NVIDIA-NeMo/RL/pull/3103)、[#2656](https://github.com/NVIDIA-NeMo/RL/pull/2656)、[#3765](https://github.com/NVIDIA-NeMo/RL/pull/3765)<br>`verl` [#2105](https://github.com/verl-project/verl/pull/2105)<br>`miles` [#2851](https://github.com/radixark/miles/pull/2851) | MERGED | 环境可选评分协议与沙箱 RPC 鲁棒性；清理 `exec_and_wait` 并发锁与沙箱端口竞争；惩罚非法 tool call / malformed thinking 并允许集群外 Agent 跨主机访问会话服务 |
| **4. 环境池化与长程 Agentic 全异步扩展** | `slime` [#2474](https://github.com/THUDM/slime/pull/2474)<br>`prime-rl` [#4375](https://github.com/PrimeIntellect-ai/prime-rl/pull/4375)、[#4456](https://github.com/PrimeIntellect-ai/prime-rl/pull/4456)<br>`roll` [#522](https://github.com/alibaba/ROLL/pull/522) [OPEN] | MERGED<br>OPEN | 128K 长上下文全异步 coding-agent RL；内化 `prime_rl.env` 环境服务与在途内存快照；Runta 等新沙箱后端探索 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [沙箱编排、限流与排障](sandbox_orchestration_governance.md)**：`miles` [#4264](https://github.com/radixark/miles/pull/4264)（output store 引用回收）、[#4150](https://github.com/radixark/miles/pull/4150)（轻量沙箱健康监控），与外部环境接入层共同构成“执行器接入 × 集群稳态治理”联立面（见 [评估/复现/沙箱调研](../searches/2026-12-04-eval-repro-sandbox.md)）。
- **交叉 [全异步解耦与 Staleness 控流](fully_async_and_staleness.md)**：`slime` [#2474](https://github.com/THUDM/slime/pull/2474)（128K 全异步 coding-agent RL）、`miles` [#4264](https://github.com/radixark/miles/pull/4264)（异步消费完毕再释放产物）。
- **交叉 [TITO / Token 级连续轨迹](tito_token_continuity.md)**：`verl` [#6779](https://github.com/verl-project/verl/pull/6779)（Agentic Rollout Continuous Token）、`miles` [#502](https://github.com/radixark/miles/pull/502)（OAI TITO v1）、`slime` [#2005](https://github.com/THUDM/slime/pull/2005)（Turn-node 树与适配器连续 token）。
- **交叉 [实验复现与全链路 Trace / 可观测性](repro_and_observability_trace.md)**：`verl` [#2345](https://github.com/verl-project/verl/pull/2345)（Weave 追踪 rollout 与工具调用）、`miles` [#4550](https://github.com/radixark/miles/pull/4550) / [#4571](https://github.com/radixark/miles/pull/4571)。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念，9/9 框架全量合入，且已落地长期精读专题 [mechanisms/agent-sandbox-harness/README.md](../../../mechanisms/agent-sandbox-harness/README.md)（已完成 `#1` 固定版本采证、三道分水岭与双泳道主文）。
- 涉及容器限流、E2B/Daytona/ROCK 后端运维与基建失败过滤时，直接配合 [沙箱编排、限流与排障](sandbox_orchestration_governance.md) 阅读。
