> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [联立调研：无标签热点聚类](../searches/2026-12-04-unlabeled-cluster-discovery.md)

# PR 锚点 · Shared-Prefix Packing / Tree Training（`shared_prefix_tree_training`）

- **所属 Domain**：`Domain 03 · 训练打包与训推一致性` · **跨仓覆盖**：`1✅+1🚧`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/shared_prefix_tree_training.json](raw/shared_prefix_tree_training.json)
- **检索口径**：属 `v1-baseline` 词表盲区 Cluster 3，源自 [2026-12-04-unlabeled-cluster-discovery.md](../searches/2026-12-04-unlabeled-cluster-discovery.md)（2 条核心聚类锚点）及全量 `01_features` 标题正则补充命中（14 条 PR）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. FSDP / Megatron / Archon 树状训练与树注意力** | `areal` [#804](https://github.com/areal-project/AReaL/pull/804)、[#837](https://github.com/areal-project/AReaL/pull/837)、[#872](https://github.com/areal-project/AReaL/pull/872)、[#889](https://github.com/areal-project/AReaL/pull/889)、[#912](https://github.com/areal-project/AReaL/pull/912)、[#1135](https://github.com/areal-project/AReaL/pull/1135) | MERGED | 将同源多分支 Agent 轨迹按公共前缀组织成树，通过懒构造 Tree Attention Mask 合并公共前缀的前反向计算（覆盖 Megatron、FSDP 与 Archon 引擎） |
| **2. Trie 前缀树状打包布局（实验进行中）** | `verl` [#8300](https://github.com/verl-project/verl/pull/8300) [OPEN]<br>`miles` [#5021](https://github.com/radixark/miles/pull/5021) [OPEN]<br>`prime-rl` [#2405](https://github.com/PrimeIntellect-ai/prime-rl/pull/2405) [CLOSED] | OPEN<br>CLOSED | FSDP 共享前缀打包与 prefix-trie 打包布局（避免 GRPO / 多轮分支训练端重复算长公共前缀）；Prime-RL 早期 SFT 树训练消融实验（未合入） |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [Remove Padding / 变长序列打包](sequence_packing_varlen.md)**：`areal` [#912](https://github.com/areal-project/AReaL/pull/912)、[#1767](https://github.com/areal-project/AReaL/pull/1767) [OPEN]（Tree Packing 是普通 Varlen Packing 在共享树状分叉轨迹上的进一步去冗余）。

---

## 三、底座口径与阅读衔接

- 本项属 `v1-baseline` 新兴早期机制（Cluster 3，目前仅 AReaL 完整合入主线，verl 与 miles 在 `OPEN` 推进中），暂未进入 21 项岗位优先阅读清单；与多轮 Agent 分支采样高度相关。
