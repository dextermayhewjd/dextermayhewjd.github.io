> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [联立调研：无标签热点聚类](../searches/2026-12-04-unlabeled-cluster-discovery.md)

# PR 锚点 · CPU / Disk Optimizer Offload & 训推共享 GPU 协调（`offload_and_colocation_scheduling`）

- **所属 Domain**：`Domain 05 · 执行引擎、资源拓扑与服务化` · **跨仓覆盖**：`4/9`（`v1-baseline` 主表盲区聚类口径）
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/offload_and_colocation_scheduling.json](raw/offload_and_colocation_scheduling.json)
- **检索口径**：属 `v1-baseline` 词表盲区 Cluster 2/3 相关演进，源自 [2026-12-04-unlabeled-cluster-discovery.md](../searches/2026-12-04-unlabeled-cluster-discovery.md)（共引用 8 条检索记录，`04_shortlist` 命中 4 条）及全量 `01_features` 标题正则补充命中（46 条 PR）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. 训推同址（Colocated）GPU 所有权协调、部分 KV 卸载与内存归还** | `verl` [#4280](https://github.com/verl-project/verl/pull/4280)、[#6818](https://github.com/verl-project/verl/pull/6818)、[#8602](https://github.com/verl-project/verl/pull/8602) [OPEN]<br>`slime` [#357](https://github.com/THUDM/slime/pull/357)、[#2590](https://github.com/THUDM/slime/pull/2590)<br>`areal` [#1500](https://github.com/areal-project/AReaL/pull/1500)、[#1932](https://github.com/areal-project/AReaL/pull/1932) [OPEN]<br>`skyrl` [#161](https://github.com/skyrl-project/SkyRL/pull/161)、[#2670](https://github.com/skyrl-project/SkyRL/pull/2670)、[#2709](https://github.com/skyrl-project/SkyRL/pull/2709) [OPEN]<br>`relax` [#626](https://github.com/redai-studio/Relax/pull/626)、[#677](https://github.com/redai-studio/Relax/pull/677) [OPEN]、[#729](https://github.com/redai-studio/Relax/pull/729) [OPEN]<br>`miles` [#4521](https://github.com/radixark/miles/pull/4521) [OPEN]、[#5038](https://github.com/radixark/miles/pull/5038) [OPEN] | MERGED<br>OPEN | 协调同卡/同节点下训练、推理与 RM 的共享 GPU 切换与物理 GPU UUID 配对；支持同址部分 KV offload、流式反向与 rollout 重叠，以及同址故障后单独退役死掉的推理 actor |
| **2. CPU / Pinned Memory / Disk Optimizer State 分级卸载** | `skyrl` [#385](https://github.com/skyrl-project/SkyRL/pull/385)、[#1550](https://github.com/skyrl-project/SkyRL/pull/1550)、[#1958](https://github.com/skyrl-project/SkyRL/pull/1958)、[#2115](https://github.com/skyrl-project/SkyRL/pull/2115)、[#2490](https://github.com/skyrl-project/SkyRL/pull/2490)<br>`verl` [#1638](https://github.com/verl-project/verl/pull/1638)、[#4870](https://github.com/verl-project/verl/pull/4870)、[#6635](https://github.com/verl-project/verl/pull/6635)、[#8286](https://github.com/verl-project/verl/pull/8286)、[#5651](https://github.com/verl-project/verl/pull/5651) [OPEN]、[#7804](https://github.com/verl-project/verl/pull/7804) [OPEN]<br>`areal` [#1555](https://github.com/areal-project/AReaL/pull/1555)、[#1613](https://github.com/areal-project/AReaL/pull/1613)、[#1743](https://github.com/areal-project/AReaL/pull/1743) [OPEN]<br>`nemo-rl` [#1159](https://github.com/NVIDIA-NeMo/RL/pull/1159)、[#1404](https://github.com/NVIDIA-NeMo/RL/pull/1404)、[#2239](https://github.com/NVIDIA-NeMo/RL/pull/2239)、[#5411](https://github.com/NVIDIA-NeMo/RL/pull/5411)、[#2248](https://github.com/NVIDIA-NeMo/RL/pull/2248) [OPEN]、[#5311](https://github.com/NVIDIA-NeMo/RL/pull/5311) [OPEN]<br>`prime-rl` [#2154](https://github.com/PrimeIntellect-ai/prime-rl/pull/2154)、[#3303](https://github.com/PrimeIntellect-ai/prime-rl/pull/3303)、[#3552](https://github.com/PrimeIntellect-ai/prime-rl/pull/3552)、[#4135](https://github.com/PrimeIntellect-ai/prime-rl/pull/4135)、[#4512](https://github.com/PrimeIntellect-ai/prime-rl/pull/4512)、[#4154](https://github.com/PrimeIntellect-ai/prime-rl/pull/4154) [OPEN] | MERGED<br>OPEN | 独立控制模型权重与优化器状态 offload（支持 `optimizer_offload_to_disk` 与可复用 Pinned CPU Buffer）；兼容 HybridDeviceOptimizer、Megatron EP>1、AdamW/Muon 分块更新，并在权重同步期间严守 offload 状态一致 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [Server Mode / 独立推理服务化](server_mode_rollout.md)**：`verl` [#4280](https://github.com/verl-project/verl/pull/4280)、[#8602](https://github.com/verl-project/verl/pull/8602) [OPEN]（同址多进程分离模式与推理部分 KV offload 的显存协调）。
- **交叉 [全异步解耦与 Staleness 控流](fully_async_and_staleness.md)** & **[长尾中断续跑](partial_rollout_abort.md)**：`skyrl` [#2670](https://github.com/skyrl-project/SkyRL/pull/2670)（同址资源下借用全异步架构做 colocated partial rollout）。
- **交叉 [增量/差分权重同步](delta_incremental_weight_sync.md)** & **[NIXL / CUDA IPC / P2P](nixl_ipc_p2p_weight_sync.md)**：`prime-rl` [#4135](https://github.com/PrimeIntellect-ai/prime-rl/pull/4135)（在全 offload 优化器步后无需完整快照直接产出稀疏增量）、`relax` [#626](https://github.com/redai-studio/Relax/pull/626)（直连 GPU 源同步权重并与 Actor 备份重叠）。

---

## 三、底座口径与阅读衔接

- 本项原属 `v1-baseline` 词表盲区（主表按聚类证据计 `slime / areal / skyrl / relax` 4/9 落地，同时全量 `01_features` 正则在 `verl / miles / nemo-rl / prime-rl / roll` 也捕获了大量 Optimizer Offload PR），已写入 `domains.json` 供后续 `v2` 重跑获取完整扩散基准。
- 暂未列入当前岗位重点清单，可与 [NIXL / CUDA IPC 权重传输](nixl_ipc_p2p_weight_sync.md) 配合了解同址显存释放与权重切换重叠设计。
