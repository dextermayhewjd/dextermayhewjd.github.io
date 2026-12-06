> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回本周期检索总表](README.md)

# 2026-12-04 · 自动化评估、实验复现与 Trace、沙箱编排排障调研

- **检索日期**：2026-12-04
- **数据底座**：`snapshots/2026-12-04`
- **检索对象**：`runs/v1-baseline`（9 仓共 385 条 `04_shortlist` + `01~04` 审计抽检表；本地无全量 `raw/prs.jsonl`）
- **原始记录**：[raw/2026-12-04-eval-repro-sandbox.md](raw/2026-12-04-eval-repro-sandbox.md)

---

## 一、自动化评估体系（Eval / Benchmark / Verifier / Judge）— 6✅+1🚧

| 方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **全异步训练期独立/旁路评估** | `miles` [#1740](https://github.com/radixark/miles/pull/1740)<br>`prime-rl` [#4210](https://github.com/PrimeIntellect-ai/prime-rl/pull/4210)、[#3471](https://github.com/PrimeIntellect-ai/prime-rl/pull/3471)、[#724](https://github.com/PrimeIntellect-ai/prime-rl/pull/724)<br>`skyrl` [#171](https://github.com/skyrl-project/SkyRL/pull/171)、[#2174](https://github.com/skyrl-project/SkyRL/pull/2174)<br>`relax` [#633](https://github.com/redai-studio/Relax/pull/633)、[#258](https://github.com/redai-studio/Relax/pull/258) | MERGED | 异步评估三模式（独立集群 / 暂停全局 / 外部服务）；独立 Eval 采样与 CLI 收口；Step-wise 评估统一 |
| **评分协议、Verifier 与 Judge 集群** | `slime` [#2161](https://github.com/THUDM/slime/pull/2161)<br>`roll` [#364](https://github.com/alibaba/ROLL/pull/364)<br>`prime-rl` [#4375](https://github.com/PrimeIntellect-ai/prime-rl/pull/4375)<br>`nemo-rl` Issue [#5482](https://github.com/NVIDIA-NeMo/RL/issues/5482) | MERGED<br>MERGED<br>MERGED<br>Issue | 可插拔环境评分协议；LLM-as-Judge 独立 Reward 集群；`verifiers` 抽象内化 |

---

## 二、实验复现与全链路 Trace / 可观测性 — 8/9 仓

1. **实验可复现性（确定性轨迹重放 / 批不变性 / 采样支撑重放）**
   - `relax`：[#279](https://github.com/redai-studio/Relax/pull/279)（`deterministic trajectory replay`）、[#761](https://github.com/redai-studio/Relax/pull/761)（`router & multimodal replay manager`）
   - `verl`：[#8026](https://github.com/verl-project/verl/pull/8026)（`batch-invariant actor forward and sampler log-prob formula`）
   - `miles`：[#3354](https://github.com/radixark/miles/pull/3354)（`Bounded sampling-support replay`）、[#1030](https://github.com/radixark/miles/pull/1030) [OPEN]（`rollout-data replay`）、[#1405](https://github.com/radixark/miles/pull/1405)（`Trace witness ids`）
   - `skyrl`：[#2237](https://github.com/skyrl-project/SkyRL/pull/2237)（`capture bounded support and trace across turns`）
   - `prime-rl`：[#4466](https://github.com/PrimeIntellect-ai/prime-rl/pull/4466)（`sampling replay under speculative decoding`）；`slime` [#2472](https://github.com/THUDM/slime/pull/2472) [OPEN]（`FP8-experts deterministic`）
2. **全链路 Trace、OTel 遥测与观测面板**
   - `verl`：[#2345](https://github.com/verl-project/verl/pull/2345)（`weave` 追踪 rollout 与 tool calls）、[#5986](https://github.com/verl-project/verl/pull/5986)（`precision_debugger`）
   - `areal`：[#539](https://github.com/areal-project/AReaL/pull/539) & [#591](https://github.com/areal-project/AReaL/pull/591)（`session-centric tracing APIs`）、[#1360](https://github.com/areal-project/AReaL/pull/1360) [OPEN]（`trackio`）
   - `relax`：[#555](https://github.com/redai-studio/Relax/pull/555)（`trajectory & training observability`）、[#484](https://github.com/redai-studio/Relax/pull/484)（`local recovery + export OTel logs`）
   - `miles`：[#4550](https://github.com/radixark/miles/pull/4550) & [#4571](https://github.com/radixark/miles/pull/4571) & [#1654](https://github.com/radixark/miles/pull/1654)（`observer plugin + built-in dashboard`）
   - `nemo-rl`：[#5410](https://github.com/NVIDIA-NeMo/RL/pull/5410)（`telemetry`）、[#1534](https://github.com/NVIDIA-NeMo/RL/pull/1534)（`per-worker active/idle timeline`）
   - `skyrl`：[#1636](https://github.com/skyrl-project/SkyRL/pull/1636)（`prometheus logging`）；`slime` [#2298](https://github.com/THUDM/slime/pull/2298)（`observability subfolder`）

---

## 三、沙箱编排、限流与排障 — 8/9 仓（含 Kubernetes 分工真相）

1. **RL 框架侧重度投入的沙箱治理能力**
   - **Harbor + 云/独立沙箱后端**：`miles`（Issue [#2804](https://github.com/radixark/miles/issues/2804)、[#2805](https://github.com/radixark/miles/pull/2805)/[#2806](https://github.com/radixark/miles/pull/2806)/[#2876](https://github.com/radixark/miles/pull/2876) Harbor + E2B）、`skyrl`（[#923](https://github.com/skyrl-project/SkyRL/pull/923) Harbor）、`relax`（[#891](https://github.com/redai-studio/Relax/pull/891) [OPEN] Harbor）、`areal`（[#1231](https://github.com/areal-project/AReaL/pull/1231) Daytona）、`roll`（[#384](https://github.com/alibaba/ROLL/pull/384)/[#251](https://github.com/alibaba/ROLL/pull/251) ROCK、[#522](https://github.com/alibaba/ROLL/pull/522) [OPEN] Runta）、`slime`（[#1956](https://github.com/THUDM/slime/pull/1956) `slime/agent` sandbox）、`prime-rl`（[#4375](https://github.com/PrimeIntellect-ai/prime-rl/pull/4375)/[#4381](https://github.com/PrimeIntellect-ai/prime-rl/pull/4381) `env worker pools`）。
   - **限流、健康监控、基建故障过滤与细粒度恢复**：
     - `skyrl` [#1074](https://github.com/skyrl-project/SkyRL/pull/1074)（`[Harbor] Add rate limit for trials/sec and max concurrency`）
     - `miles` [#4150](https://github.com/radixark/miles/pull/4150)（`lightweight sandbox health monitor`）、[#3617](https://github.com/radixark/miles/pull/3617) [OPEN]（`discard infrastructure-only failures`）、[#260](https://github.com/radixark/miles/pull/260)（`background health check`）、[#4264](https://github.com/radixark/miles/pull/4264)（`output store` 回收）
     - `slime` [#2161](https://github.com/THUDM/slime/pull/2161)（`sandbox RPC robustness`）、[#405](https://github.com/THUDM/slime/pull/405)/[#1222](https://github.com/THUDM/slime/pull/1222)（rollout 容错与 CI）
     - `nemo-rl` [#4500](https://github.com/NVIDIA-NeMo/RL/pull/4500)（`Gym turn-level rollout recovery`）；`relax` [#705](https://github.com/redai-studio/Relax/pull/705)（`local recovery for Rollout and ActorFwd`）
2. **Kubernetes 编排的分工真相**
   - 9 个开源 RL 训练仓普遍**不自己内嵌 K8s Pod/Helm 沙箱编排**，而是将容器调度剥离到外部沙箱层或集群抽象层：`prime-rl` [#3767](https://github.com/PrimeIntellect-ai/prime-rl/pull/3767) [MERGED] 主动移除了仓内 Kubernetes/Helm 部署路径，`miles` [#4906](https://github.com/radixark/miles/pull/4906) [OPEN] 强调按集群能力抽象而非硬编码判断 Kubernetes（仅 `prime-rl` [#4916](https://github.com/PrimeIntellect-ai/prime-rl/pull/4916) [OPEN] 涉及 Kubernetes Mooncake 部署）。

---

## 四、与漏斗推荐算法的关系及盲区反馈

1. **受益于已有漏斗算法**：本次命中条目的绝大部分并不在 `domains.json` 的 20 个预设概念内，能够从 26,517 条 PR 中被 68.9:1 压缩保留进 `v1-baseline` 精选/审计层，依赖的是 Stage 2–4 的 **R1–R4 纯结构/存活/共识信号**。
2. **尚未回流算法全量重跑**：本次扫描基于 `v1-baseline` 精选/审计层，未覆盖全量 `raw/prs.jsonl`；因此表格中未命中框架仅表示“精选层未浮出”，需在后续将这 3 项补入 `funnel_config/domains.json` 并重跑 `v2` 以拿到全量扩散时滞与 Originator。
