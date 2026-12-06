# D07-4 · #17 In-Flight Rollout Checkpoint / Rollback & 前缀恢复

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-inflight_rollout_recovery) · [阅读清单 #17](../current-reading-list.md#reading-17)

## 1. 最基本原理（白板层）

不同于 `#7` 调度器按计划主动暂停慢任务，**In-Flight Checkpoint / Rollback** 对付的是 **worker 进程或 Pod 在长程任务跑到一半时意外崩溃/被抢占**。如果没有在途检查点，几十分钟跑出 15 轮工具交互的长轨迹会瞬间归零。通过在关键轮次持久化在途队列、已生成前缀与路由快照，新拉起的 worker 重启后可以从最近一致的断点接着跑（或干净回滚未落盘的半步），避免一切从头再来。

## 2. 一张最小白板图

```text
Worker A 运行长程任务：Turn 1 → Turn 2 → (落盘在途前缀/状态快照) → Turn 3 执行中突然 Pod OOM/崩溃
                                              │
                                              ▼ 新 Worker B 启动恢复
                       读取快照回到 Turn 2 安全边界 ──► 核对工具副作用 ──► 继续 Turn 3（不从 Turn 1 重跑）
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **工具“已执行却未落盘结果”的幂等与防重边界**：Worker 在拿到工具回包、还没写进快照的毫秒间崩溃，重启恢复时必须判断刚才那次工具调用到底有没有实际改过数据库或文件系统，防重复副作用。
2. **持久化粒度在恢复收益与 I/O 压力间权衡**：每吐 1 个 token 就落盘会把存储 IO 打爆，只在每轮工具结束或批窗口落点持久化又得处理半轮回滚边界。
3. **跨重启后的策略版本对齐与回滚一致性**：Worker 重拉期间全局训练步可能已经前进了好几版，恢复出来的旧前缀必须带上当时版本号决定续跑还是截断回滚。

## 4. 已知锚点与证据边界

- **本地检索底稿**：[无标签聚类发现主稿 §一](../snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md)
- **代表框架与 PR 线索**：`prime-rl` [#4456](https://github.com/PrimeIntellect-ai/prime-rl/pull/4456) / [#4297](https://github.com/PrimeIntellect-ai/prime-rl/pull/4297) · `nemo-rl` [#4506](https://github.com/NVIDIA-NeMo/RL/pull/4506) / [#4612](https://github.com/NVIDIA-NeMo/RL/pull/4612) · `slime` [#2427](https://github.com/THUDM/slime/pull/2427) / [#2482](https://github.com/THUDM/slime/pull/2482) · `relax` [#705](https://github.com/redai-studio/Relax/pull/705) / [#461](https://github.com/redai-studio/Relax/pull/461)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
