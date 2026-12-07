> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回跨周期抓取总账](../../README.md)

# 本周期（`2026-12-04`）定向检索记录与统计总表（Searches）

> **数据底座绑定**：本目录下所有检索均锁定在 `snapshots/2026-12-04/` 底座上，且每份检索主稿顶行显式注明具体检索对象（`runs/<ver>` / `raw/` / `live-github`）。
> **落盘触发规则**：经用户确认的每次跨仓定向检索，均在此保留两层产物：
> 1. **原始检索记录**（[raw/](raw/)）：保留当次执行的命令、正则/查询条件、数据源版本与原始命中片段；
> 2. **独立成稿**（本目录下 `YYYY-MM-DD-<topic>.md`）：保留按该次检索结果归类整理后的结构化回答（含锚点 PR 与漏斗盲区反馈）；
> 3. **总表统计**（本页）：汇总历次检索的覆盖范围、数据底座、命中仓数与是否已被 `funnel_config/domains.json` 收录。

---

## 一、历次定向检索总表

| 日期 | 检索主题 | 数据底座版本 | 检索方式摘要 | 命中仓数 | 是否已被 20 概念收录 | 独立成稿 | 原始记录 |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| 2026-12-04 | 除 Weight / Delta / Transfer 外跨仓集体核心机制盘点 | `comparison/` + `01_global_feature_audit` (26,517 PR / 9 仓) | 汇总 Stage 1 命中矩阵、Stage 5 扩散时滞与收敛/分叉报表 | **9/9** | 已收录（17/20 项） | [2026-12-04-cross-framework-convergence.md](2026-12-04-cross-framework-convergence.md) | [raw/2026-12-04-cross-framework-convergence.md](raw/2026-12-04-cross-framework-convergence.md) |
| 2026-12-04 | Mega Kernel 与 RL 专用融合 Kernel 调研 | `runs/v1-baseline/frameworks/*/`（385 条主线 + 审计抽检表，不含未入库 `raw/`） | `rg` 正则双轮检索：`mega[-_ ]?kernel\|megakernel\|mirage\|mpk` 与 `kernel\|triton\|cudagraph\|cutlass\|tilelang\|fused` | Mega Kernel **0/9**<br>Fused/专用 Kernel **6/9** | **未收录**（漏斗词表盲区） | [2026-12-04-mega-kernel-and-fused-ops.md](2026-12-04-mega-kernel-and-fused-ops.md) | [raw/2026-12-04-mega-kernel-and-fused-ops.md](raw/2026-12-04-mega-kernel-and-fused-ops.md) |
| 2026-12-04 | 自动化评估、实验复现与 Trace、沙箱编排排障调研 | `runs/v1-baseline/frameworks/*/`（385 条主线 + 审计抽检表，不含未入库 `raw/`） | Python 三主题正则扫描 + `rg` 集群/云沙箱定向检索 | 评估 **6✅+1🚧**<br>复现/Trace **8/9**<br>沙箱治理 **8/9** | **未收录**（3 项新盲区） | [2026-12-04-eval-repro-sandbox.md](2026-12-04-eval-repro-sandbox.md) | [raw/2026-12-04-eval-repro-sandbox.md](raw/2026-12-04-eval-repro-sandbox.md) |
| 2026-12-04 | 136 条无标签高分 PR 无监督聚类发现 | `runs/v1-baseline/frameworks/*/04_shortlist.jsonl`（385 条中 136 条无主概念） | 跨仓词元文档频率（`repos >= 2`）无监督聚类 + 噪音/正则自检 | **7 个新热点簇**（最高 5/9 仓） | **未收录**（批量发现新盲区 + 3 类算法缺陷） | [2026-12-04-unlabeled-cluster-discovery.md](2026-12-04-unlabeled-cluster-discovery.md) | [raw/2026-12-04-unlabeled-cluster-discovery.md](raw/2026-12-04-unlabeled-cluster-discovery.md) |
| 2026-12-07 | 微信 WXG WeLM RL Infra 定向盲区检索（长序列 / 共卡 Offload 与 Profiler / 环境状态与上下文压缩） | 全量 `frameworks/*/raw/prs.jsonl`（9 仓 / 26,517 PR） | 两轮去噪正则扫描（T1 长序列 CP/Chunked Loss、T2 共卡/Offload/IPC/Profiler、T3 上下文压缩/溢出/Tool Parser/幂等） | T1 **9/9**<br>T2 **8✅+1🚧**<br>T3 **6✅+1🚧** | **已补入 `domains.json`**（待 `v2` 重算） | [2026-12-07-welm-rl-infra-targets.md](2026-12-07-welm-rl-infra-targets.md) | [raw/2026-12-07-welm-rl-infra-targets.md](raw/2026-12-07-welm-rl-infra-targets.md) |

---

## 二、累计发现的漏斗词表盲区（待反哺 `domains.json`）

| 候选机制 / 概念 | 首次发现检索 | 已观测框架 | 建议归属 Domain | 状态 |
| :--- | :--- | :--- | :--- | :--- |
| Fused Linear Cross-Entropy / Logprob Kernel（TileLang / Triton） | [Mega Kernel 与融合算子检索](2026-12-04-mega-kernel-and-fused-ops.md) | `verl`, `miles`, `slime`, `nemo-rl`, `skyrl` | `03-training-and-consistency` | 待补充探针 |
| MoE Overlap / 确定性 Attention / NVFP4 专用 Kernel | [Mega Kernel 与融合算子检索](2026-12-04-mega-kernel-and-fused-ops.md) | `prime-rl`, `skyrl`, `miles` | `05-engine-and-resource-abstraction` / `04` | 待补充探针 |
| 自动化评估体系（Async Eval Fleet / Eval CLI / Verifier & Judge） | [评估 / 复现 / 沙箱调研](2026-12-04-eval-repro-sandbox.md) | `miles`, `prime-rl`, `skyrl`, `relax`, `slime`, `roll`, `nemo-rl`(Issue) | `07-observability-and-resilience` / `01` | 待补充探针 |
| 实验复现与全链路 Trace / 可观测性（Deterministic Replay / Batch-Invariant / OTel / Dashboard） | [评估 / 复现 / 沙箱调研](2026-12-04-eval-repro-sandbox.md) | `verl`, `slime`, `miles`, `areal`, `skyrl`, `relax`, `nemo-rl`, `prime-rl` | `07-observability-and-resilience` / `03` | 待补充探针 |
| 沙箱编排、限流与排障（Concurrency Rate Limit / Health Monitor / Infra-Failure Discard / Turn Recovery） | [评估 / 复现 / 沙箱调研](2026-12-04-eval-repro-sandbox.md) | `miles`, `skyrl`, `slime`, `areal`, `roll`, `prime-rl`, `nemo-rl`, `relax` | `01-rollout-and-trajectory` / `07` | 待补充探针 |
| Score Centering + Bounded Sampling-Support Replay | [无标签高分 PR 聚类](2026-12-04-unlabeled-cluster-discovery.md) | `nemo-rl`, `slime`, `relax`, `miles`, `skyrl` | `03-training-and-consistency` | 待补充探针 |
| In-Flight Rollout Checkpoint / Rollback & 前缀恢复 | [无标签高分 PR 聚类](2026-12-04-unlabeled-cluster-discovery.md) | `prime-rl`, `nemo-rl`, `slime`, `relax` | `07-observability-and-resilience` | 待补充探针 |
| Shared-Prefix Packing / Tree Training | [无标签高分 PR 聚类](2026-12-04-unlabeled-cluster-discovery.md) | `verl`, `areal` | `03-training-and-consistency` | 待补充探针 |
| CPU / Disk Offload、训推共卡调度与 GPU 性能剖析 | [无标签高分 PR 聚类](2026-12-04-unlabeled-cluster-discovery.md) · [WeLM 专项检索](2026-12-07-welm-rl-infra-targets.md) | `verl`, `slime`, `miles`, `areal`, `skyrl`, `relax`, `nemo-rl`, `prime-rl`, `roll`(OPEN) | `05-engine-and-resource-abstraction` | 已更新探针与总表（待 `v2` 重跑） |
| PD 分离 / 推理路由演进与自适应并发控制 | [无标签高分 PR 聚类](2026-12-04-unlabeled-cluster-discovery.md) | `skyrl`, `nemo-rl`, `prime-rl`, `relax` | `01-rollout-and-trajectory` / `05` | 待补充探针 |
| Megatron-Bridge 统一桥接 | [无标签高分 PR 聚类](2026-12-04-unlabeled-cluster-discovery.md) | `verl`, `skyrl`, `nemo-rl` | `04-weight-sync-and-low-precision` / `05` | 待补充探针 |
| 长序列并行与显存治理（CP / Ulysses / Chunked Logprobs / Dynamic Batch） | [WeLM 专项检索](2026-12-07-welm-rl-infra-targets.md) | 全 9 仓 | `03-training-and-consistency` | 已补探针并入总表（待 `v2` 重跑） |
| 多轮环境状态、上下文压缩/溢出与工具容错 | [WeLM 专项检索](2026-12-07-welm-rl-infra-targets.md) | `verl`, `miles`, `areal`, `skyrl`, `nemo-rl`, `prime-rl`, `slime`(OPEN) | `01-rollout-and-trajectory` | 已补探针并入总表（待 `v2` 重跑） |
