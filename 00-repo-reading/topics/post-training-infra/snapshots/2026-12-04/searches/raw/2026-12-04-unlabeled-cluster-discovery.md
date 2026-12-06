> [← 返回 Post-Training Infra 导航页](../../../../README.md) · [← 返回检索主稿](../2026-12-04-unlabeled-cluster-discovery.md)

# 原始检索记录 · 2026-12-04 136 条无标签高分 PR 无监督聚类发现

- **数据底座**：`snapshots/2026-12-04`
- **检索对象**：`runs/v1-baseline/frameworks/*/04_shortlist.jsonl`（全量 385 条精读榜中，筛出 `primary_concepts == []` 共 **136 条 / 35.3%**）

## 一、执行的无监督探测方法

1. 读取 9 仓全部 `04_shortlist.jsonl`，过滤出 `primary_concepts` 为空的 136 条 PR（`areal` 17、`miles` 7、`nemo-rl` 22、`prime-rl` 25、`relax` 20、`roll` 20、`skyrl` 6、`slime` 11、`verl` 8）。
2. 对标题做小写词元提取（`[a-z][a-z0-9_-]{2,}`），剔除通用工程停用词后，按**跨仓文档频率（命中仓数 `repos >= 2`）**排序输出。

## 二、跨仓高频无监督词元摘录（`repos >= 2`）

- 4 仓命中：`loss` (7 PRs), `lora` (4), `qwen3` (4), `replay` (4)
- 3 仓命中：`checkpoint` (5), `centering` (4), `memory` (4), `npu` (4), `score` (4), `agentic` (3), `env` (3), `native` (3), `recipes` (3), `sampler` (3), `sampling` (3)
- 2 仓命中：`bounded` (2), `bridge` (2), `capture` (2), `hidden` (2), `log-prob` (2), `mcore` (2), `observability` (2), `overlap` (2), `qsa` (2), `session` (2), `states` (2), `swe` (2), `weights` (2)

## 三、原始命中锚点摘录

- **Score Centering + Bounded Sampling-Support Replay**：`nemo-rl #4818` [MERGED]; `slime #2405`, `#2457` [MERGED]; `relax #440` [MERGED]; `miles #3354` [MERGED]; `skyrl #2237` [MERGED]
- **In-Flight Rollout Checkpoint / Rollback & 前缀恢复**：`prime-rl #4456`, `#4297` [MERGED]; `nemo-rl #4506`, `#4612` [MERGED]; `slime #2427`, `#2482` [MERGED]; `relax #705`, `#461` [MERGED]
- **Shared-Prefix Packing / Tree Training**：`verl #8300` [OPEN]; `areal #804` [MERGED]
- **CPU / Disk Optimizer Offload & 共享 GPU 协调**：`areal #1613`, `#1500`, `#1555` [MERGED]; `skyrl #2490` [MERGED]; `relax #677`, `#729` [OPEN], `#626` [MERGED]; `slime #357` [MERGED]
- **PD 分离 / Dynamo / 自适应并发 / 原生路由**：`skyrl #1467` [MERGED]; `nemo-rl #4905`, `#4979`, `#5115`, `#2420` [MERGED]; `prime-rl #4403`, `#4273`, `#4015` [MERGED]; `relax #805` [MERGED]
- **跨词表蒸馏 & Hidden-State 传输**：`verl #8827` [OPEN]; `nemo-rl #2508` [MERGED]
- **Megatron-Bridge + QSA / Chunked Loss**：`verl #4063` [MERGED]; `skyrl #2513` [MERGED]; `nemo-rl #2188`, `#2036` [MERGED]; `relax #691` [MERGED]
- **噪音漏网 & 词表正则偏窄样本**：`roll #68`, `#70`, `#413`; `slime #1329`; `areal #304`, `miles #1792`, `relax #377`
