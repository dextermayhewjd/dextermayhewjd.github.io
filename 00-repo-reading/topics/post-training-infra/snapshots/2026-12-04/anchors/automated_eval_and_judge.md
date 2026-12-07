> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [精读草稿（双锚点方案）](../../../mechanisms/automated-eval-and-judge/README.md) · [联立调研：评估/复现/沙箱](../searches/2026-12-04-eval-repro-sandbox.md)

# PR 锚点 · 自动化评估体系（异步 Eval Fleet / Eval CLI / Verifier & Judge）（`automated_eval_and_judge`）

- **所属 Domain**：`Domain 07 · 千卡稳定性、容错与可观测性` · **跨仓覆盖**：`6✅+1🚧`（`v1-baseline` 词表盲区检索口径）
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/automated_eval_and_judge.json](raw/automated_eval_and_judge.json)
- **检索口径**：属 `v1-baseline` 词表盲区重点方向，源自 [2026-12-04-eval-repro-sandbox.md](../searches/2026-12-04-eval-repro-sandbox.md)（共引用 12 条 PR/Issue，`04_shortlist` 命中 4 条）及全量 `01_features` 标题正则补充命中（26 条 PR）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR / Issue | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. 全异步训练期独立/旁路评测（Eval Fleet / Pause-the-World / 外部服务）** | `miles` [#1740](https://github.com/radixark/miles/pull/1740)、[#2497](https://github.com/radixark/miles/pull/2497)、[#2614](https://github.com/radixark/miles/pull/2614)、[#3024](https://github.com/radixark/miles/pull/3024)、[#3566](https://github.com/radixark/miles/pull/3566)<br>`prime-rl` [#2247](https://github.com/PrimeIntellect-ai/prime-rl/pull/2247)、[#4210](https://github.com/PrimeIntellect-ai/prime-rl/pull/4210)<br>`skyrl` [#1929](https://github.com/skyrl-project/SkyRL/pull/1929)<br>`slime` [#2428](https://github.com/THUDM/slime/pull/2428) [OPEN] | MERGED<br>OPEN | 在全异步训练中提供独立 `eval fleet` 旁路评测、暂停全局训练切换或外部推理服务三种模式；分离 eval/train client 类型，并在同异步步号上对齐评测指标，不阻塞 replay 与权重推进 |
| **2. 评分协议（Verifier）、Env 服务与 LLM-as-Judge 集群** | `slime` [#2161](https://github.com/THUDM/slime/pull/2161)<br>`roll` [#364](https://github.com/alibaba/ROLL/pull/364)<br>`prime-rl` [#4375](https://github.com/PrimeIntellect-ai/prime-rl/pull/4375)<br>`relax` [#258](https://github.com/redai-studio/Relax/pull/258)<br>`nemo-rl` Issue [#5482](https://github.com/NVIDIA-NeMo/RL/issues/5482) [OPEN]<br>`verl` [#4922](https://github.com/verl-project/verl/pull/4922) [CLOSED] | MERGED<br>Issue<br>CLOSED | 支持按环境选择的评分协议（grading protocol）与独立 Reward Model Cluster 执行 LLM-as-Judge；将 `verifiers` 环境服务抽象内化进 `prime_rl.env` |
| **3. 统一 Eval CLI、Step-Wise Eval 与独立 Eval-Only 模式** | `skyrl` [#171](https://github.com/skyrl-project/SkyRL/pull/171)、[#1318](https://github.com/skyrl-project/SkyRL/pull/1318)、[#2174](https://github.com/skyrl-project/SkyRL/pull/2174)、[#2466](https://github.com/skyrl-project/SkyRL/pull/2466)、[#1871](https://github.com/skyrl-project/SkyRL/pull/1871) [OPEN]<br>`prime-rl` [#724](https://github.com/PrimeIntellect-ai/prime-rl/pull/724)、[#3471](https://github.com/PrimeIntellect-ai/prime-rl/pull/3471)<br>`relax` [#633](https://github.com/redai-studio/Relax/pull/633)<br>`slime` [#2296](https://github.com/THUDM/slime/pull/2296)、[#2109](https://github.com/THUDM/slime/pull/2109) [CLOSED]<br>`miles` [#75](https://github.com/radixark/miles/pull/75)、[#2685](https://github.com/radixark/miles/pull/2685) [OPEN] | MERGED<br>OPEN<br>CLOSED | 收口 `EvalOnlyEntrypoint` 与 `--num-rollout 0` 模式（跳过优化器/调度器初始化），统一 Step-Wise 与非 Step-Wise 评测函数及基准测试套件 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [全异步解耦与 Staleness 控流](fully_async_and_staleness.md)**：`miles` [#1740](https://github.com/radixark/miles/pull/1740)、`skyrl` [#1929](https://github.com/skyrl-project/SkyRL/pull/1929)、`slime` [#2428](https://github.com/THUDM/slime/pull/2428) [OPEN]（全异步场景下的评测资源切分、步数对齐与轨迹延续）。
- **交叉 [沙箱编排、限流与排障](sandbox_orchestration_governance.md)** & **[外部 Agent Harness](agent_sandbox_harness.md)**：`slime` [#2161](https://github.com/THUDM/slime/pull/2161)、`prime-rl` [#4375](https://github.com/PrimeIntellect-ai/prime-rl/pull/4375)（沙箱产物回传到 Verifier 评分、RPC 鲁棒性与环境服务抽象）。
- **交叉 [Server Mode / 独立推理服务化](server_mode_rollout.md)**：`miles` [#1740](https://github.com/radixark/miles/pull/1740)、[#2497](https://github.com/radixark/miles/pull/2497)（Eval Fleet 沿进程边界切分并关闭常规训练侧容错）。

---

## 三、底座口径与阅读衔接

- 本项原属 `v1-baseline` 词表盲区（已写入 `domains.json` 待后续 `v2` 重跑），当前已建立**双锚点精读草稿** [mechanisms/automated-eval-and-judge/README.md](../../../mechanisms/automated-eval-and-judge/README.md)（Harbor + Miles EvalFleet）。
- 对应阅读清单位置 02（`#14`），状态保持 `draft` / `☐ 未读`，待后续带读审图与闭卷验收。
