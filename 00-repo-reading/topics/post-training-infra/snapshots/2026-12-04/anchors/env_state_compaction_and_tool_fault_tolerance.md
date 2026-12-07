> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [联立调研：WeLM 专项检索](../searches/2026-12-07-welm-rl-infra-targets.md)

# PR 锚点 · 多轮环境状态、上下文压缩/溢出与工具容错（`env_state_compaction_and_tool_fault_tolerance`）

- **所属 Domain**：`Domain 01 · Rollout 与轨迹样本构建` · **跨仓覆盖**：`6✅+1🚧`（全量 26,517 PR 定向检索口径）
- **数据底座**：`snapshots/2026-12-04` / 全量 `frameworks/*/raw/prs.jsonl` · **原始证据记录**：[raw/2026-12-07-welm-rl-infra-targets.md](../searches/raw/2026-12-07-welm-rl-infra-targets.md)
- **检索口径**：源自 [2026-12-07-welm-rl-infra-targets.md](../searches/2026-12-07-welm-rl-infra-targets.md)（T3 专项扫描，`verl / miles / areal / skyrl / nemo-rl / prime-rl` 6 仓已有 `MERGED` 落地，`slime` 1 仓 `OPEN` 推进，已补入 `domains.json` 供后续 `v2` 重算扩散基准）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. Context Compaction（上下文压缩）与分支轨迹训练** | `miles` [#2125](https://github.com/radixark/miles/pull/2125)、[#2710](https://github.com/radixark/miles/pull/2710)、[#2741](https://github.com/radixark/miles/pull/2741)<br>`prime-rl` [#3478](https://github.com/PrimeIntellect-ai/prime-rl/pull/3478)<br>`nemo-rl` [#3642](https://github.com/NVIDIA-NeMo/RL/pull/3642) [OPEN]、[#3910](https://github.com/NVIDIA-NeMo/RL/pull/3910) [OPEN] | MERGED<br>OPEN | 支持长程多轮 Agent 摘要压缩后的 `always-branch` 会话状态、compaction-aware 指标、压缩后物理轨迹分段训练，以及剔除被拒绝的压缩分支 |
| **2. Context Overflow 400 识别与 Overlong Filtering 截断治理** | `areal` [#1930](https://github.com/areal-project/AReaL/pull/1930)、[#1973](https://github.com/areal-project/AReaL/pull/1973)<br>`verl` [#2063](https://github.com/verl-project/verl/pull/2063)、[#6595](https://github.com/verl-project/verl/pull/6595)<br>`skyrl` [#111](https://github.com/skyrl-project/SkyRL/pull/111)、[#1157](https://github.com/skyrl-project/SkyRL/pull/1157)、[#1319](https://github.com/skyrl-project/SkyRL/pull/1319)<br>`nemo-rl` [#724](https://github.com/NVIDIA-NeMo/RL/pull/724)、[#2686](https://github.com/NVIDIA-NeMo/RL/pull/2686)、[#3844](https://github.com/NVIDIA-NeMo/RL/pull/3844)、[#4384](https://github.com/NVIDIA-NeMo/RL/pull/4384) | MERGED | 精准识别 SGLang/vLLM 文本与多模态 context overflow HTTP 400；按 `stop_reason` 而非 EOS token 执行 DAPO/GRPO/Harbor overlong filtering，避免截断样本污染梯度 |
| **3. Tool Parser 安全、并发稳定性与畸形调用降级/惩罚** | `verl` [#3705](https://github.com/verl-project/verl/pull/3705)、[#6406](https://github.com/verl-project/verl/pull/6406)、[#6542](https://github.com/verl-project/verl/pull/6542)<br>`areal` [#696](https://github.com/areal-project/AReaL/pull/696)、[#1691](https://github.com/areal-project/AReaL/pull/1691) [OPEN]<br>`miles` [#4516](https://github.com/radixark/miles/pull/4516) [OPEN]<br>`prime-rl` [#1837](https://github.com/PrimeIntellect-ai/prime-rl/pull/1837)、[#1844](https://github.com/PrimeIntellect-ai/prime-rl/pull/1844)、[#1882](https://github.com/PrimeIntellect-ai/prime-rl/pull/1882)<br>`nemo-rl` [#2656](https://github.com/NVIDIA-NeMo/RL/pull/2656) | MERGED<br>OPEN | 修复 tool parser 任意代码执行漏洞与高并发线程安全崩溃；启动期自动识别模型族 parser；对畸形工具调用支持安全回退或显式施加负奖励惩罚 |
| **4. 环境自定义状态列、重试提交幂等性与断点状态恢复** | `areal` [#1994](https://github.com/areal-project/AReaL/pull/1994)<br>`skyrl` [#2035](https://github.com/skyrl-project/SkyRL/pull/2035)、[#2010](https://github.com/skyrl-project/SkyRL/pull/2010) [OPEN]<br>`prime-rl` [#2589](https://github.com/PrimeIntellect-ai/prime-rl/pull/2589)<br>`verl` [#5725](https://github.com/verl-project/verl/pull/5725)<br>`slime` [#1857](https://github.com/THUDM/slime/pull/1857) [OPEN] | MERGED<br>OPEN | 保障分布式超时重试时在途 rollout 提交与训练请求幂等；通过 per-env `state_columns` 透传环境自定义状态字段，并支持续训时的选择性状态恢复 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [TITO / Token 级连续轨迹](tito_token_continuity.md)**：`miles` [#2125](https://github.com/radixark/miles/pull/2125) / [#4516](https://github.com/radixark/miles/pull/4516) [OPEN]（上下文压缩打断 token 前缀后如何切分物理轨迹，以及 TITO 模式下向引擎透传模型族 tool/reasoning parser）。
- **交叉 [沙箱编排、限流与排障](sandbox_orchestration_governance.md)** & **[自动化评估体系](automated_eval_and_judge.md)**：`nemo-rl` [#2656](https://github.com/NVIDIA-NeMo/RL/pull/2656)、`areal` [#1973](https://github.com/areal-project/AReaL/pull/1973)（区分“模型输出畸形工具调用/溢出”与“沙箱或网络基建异常”的责任归因边界）。
- **交叉 [In-Flight Rollout Checkpoint / Rollback](inflight_rollout_recovery.md)**：`areal` [#1994](https://github.com/areal-project/AReaL/pull/1994)、`skyrl` [#2035](https://github.com/skyrl-project/SkyRL/pull/2035)（恢复与重试路径上的幂等防重）。

---

## 三、底座口径与阅读衔接

- 本项原属 `v1-baseline` 词表盲区，经 2026-12-07 全量 `raw/prs.jsonl` 扫描确认为 **6✅+1🚧**，已正式收录至 `domains.json` 与 `README.md` 总表。
- 暂未列入原主线 [current-reading-list.md](../../../current-reading-list.md)；作为 WXG WeLM RL Infra 增量项收录在 [reading-list-welm-rl-infra.md](../../../reading-list-welm-rl-infra.md)。
