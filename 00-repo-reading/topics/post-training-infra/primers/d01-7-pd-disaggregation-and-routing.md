# D01-7 · #15 推理路由演进：PD 分离 / Dynamo / 自适应并发

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-pd_disaggregation_and_routing) · [阅读清单 #15](../current-reading-list.md#reading-15)

## 1. 最基本原理（白板层）

一次推理包含算力密集的 Prefill（吃尽长提示计算 KV）和显存带宽密集的 Decode（逐 token 生成），混跑在同一实例会互相打架、抖动极高；同时 Agent 并发开太大又会瞬间打满 KV Cache 引发排队雪崩。**PD 分离**把 Prefill 和 Decode 拆给独立实例池做 KV 接力，**自适应并发**则盯住延迟与排队信号动态收紧/放开在途上限，稳住系统吞吐拐点。

## 2. 一张最小白板图

```text
            请求到达 ──► [自适应并发门控: 观察排队/KV 积压 → 收紧或放行]
                              │
                              ▼
             [Prefill 池 (高算力)] ──KV 接力──► [Decode 池 (高带宽逐字吐)]
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **自适应并发信号滞后与震荡**：观测指标通常滞后于实际队列积压，且多轮 Agent 一旦接纳，后续几轮持续膨胀 KV 占用——限流算法（AIMD / 令牌桶 / 队列水位）一旦调不好会在“吃不满卡”与“爆 KV 抢占”间剧烈震荡。
2. **PD 跨实例低延迟 KV 搬运与动态配比**：Prefill 算完几十 K 上下文的 KV 必须通过 RDMA/NIXL 极快交给 Decode 实例，且随提示/生成长度比变化动态调整 P/D 卡数配比。
3. **与 Prefix Cache 及热切权重的协同**：PD 分离和自适应限流必须同会话亲和路由以及权重热更新暂停窗口联动，防止刚迁过 KV 就被迫中止重算。

## 4. 已知锚点与证据边界

- **本地检索底稿**：[无标签聚类发现主稿 §一](../snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md)
- **代表框架与 PR 线索**：`prime-rl` [#4403](https://github.com/PrimeIntellect-ai/prime-rl/pull/4403) / [#4273](https://github.com/PrimeIntellect-ai/prime-rl/pull/4273) / [#4015](https://github.com/PrimeIntellect-ai/prime-rl/pull/4015) · `skyrl` [#1467](https://github.com/skyrl-project/SkyRL/pull/1467) · `nemo-rl` [#4905](https://github.com/NVIDIA-NeMo/RL/pull/4905) / [#4979](https://github.com/NVIDIA-NeMo/RL/pull/4979) · `relax` [#805](https://github.com/redai-studio/Relax/pull/805)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
