# D01-3 · #2 Prefix Cache 与会话亲和路由

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-prefix_cache_session_affinity) · [阅读清单 #2](../current-reading-list.md#reading-2)

## 1. 最基本原理（白板层）

多轮 Agent 对话每进一轮，往往只是末尾多出几十个工具输出 token，前面的系统提示与前几轮历史动辄数万 token 完全没变。如果每轮请求被负载均衡随机打到另一台空白机器，整段前缀又要重算一遍 prefill。**会话亲和路由**通过 `session_id` 把同一会话的后续请求尽量送回持有该前缀 KV Cache 的推理实例，直接跳过重复 prefill。

## 2. 一张最小白板图

```text
第 1 轮（32K 前缀）──► Worker A（计算并缓存 32K KV）
第 2 轮（32K + 工具输出 "4"）：
  ├─ 随机打到 Worker B ──► 空白机重算 32K prefill（算力浪费，首字极慢）
  └─ 粘性路由回 Worker A ─► 命中 32K Radix/Prefix Cache，只算末尾新后缀
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **排队等待 vs 换机重算的代价比**：Worker A 有缓存但队列已排满，Worker B 空闲但要重算 prefill——路由器必须动态比较等待时间与重算开销，避免热节点挤爆。
2. **实例退出或 KV 驱逐后的局部恢复**：当保有缓存的节点下线、热重启或淘汰旧前缀时，新实例只能依赖客户端/代理保留的可重放历史重建，能复用多少取决于残余前缀长度。
3. **与 TITO 的强依赖耦合**：推理引擎的 Prefix/Radix Cache 按 **token ID 前缀**匹配；只要上一轮历史因为文本重分词多缩或少改了 1 个 ID，整段 KV 缓存从分叉点立即 miss。

## 4. 已知锚点与证据边界

- **本地检索与地图**：[跨仓集体核心机制盘点](../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [八大暗礁地图](../mechanisms/README.md)
- **代表框架与 PR 线索**：`verl` [#3395](https://github.com/verl-project/verl/pull/3395) · `areal` [#421](https://github.com/areal-project/AReaL/pull/421) · `slime` [#1318](https://github.com/THUDM/slime/pull/1318) · `prime-rl` [#1650](https://github.com/PrimeIntellect-ai/prime-rl/pull/1650) · `miles` [#960](https://github.com/radixark/miles/pull/960) · `skyrl` [#1791](https://github.com/skyrl-project/SkyRL/pull/1791) / [#1824](https://github.com/skyrl-project/SkyRL/pull/1824) · `nemo-rl` [#2843](https://github.com/NVIDIA-NeMo/RL/pull/2843)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
