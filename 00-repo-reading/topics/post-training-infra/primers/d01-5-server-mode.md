# D01-5 · #4 Server Mode / 独立推理服务化

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-server_mode_rollout) · [阅读清单 #4](../current-reading-list.md#reading-4)

## 1. 最基本原理（白板层）

早期的同步批处理（colocated batch）模式，一个 batch 里所有样本必须等最慢那条生成完才能放行。多轮 Agent 每个任务跑的轮数和工具耗时差几十倍，硬塞进同一批会白白空转大量 GPU。**Server Mode** 把 SGLang / vLLM 抽成常驻独立的 HTTP / OpenAI 兼容服务进程：各个 Agent 协程按需发单条异步请求，谁先跑完谁进下一轮，彻底解耦推理实例与外层调度循环。

## 2. 一张最小白板图

```text
多条异步 Agent 协程（各跑各的轮次与工具等待）
  ├─ Task A (快, 2 轮) ──HTTP /generate──┐
  ├─ Task B (等沙箱 20s) ─────────────────┼──► 常驻推理服务（SGLang / vLLM Server + Router）
  └─ Task C (慢, 10 轮) ──HTTP /generate──┘         ▲ 连续批处理自动拼批，互不死等
                                                   │
  训练侧控制面（暂停接新 / abort 在途 / 切新权重 / 恢复服务）
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **常驻服务的热更新（Weight Refit）控制面**：推理引擎一直在接 HTTP 请求，训练端发来新权重前怎么通知服务“暂停接新、排空或中止在途请求、切换显存权重再恢复”——一旦次序失调就会版本混用甚至死锁。
2. **超时与取消的端到端传播**：外层 Python `asyncio.Task` 因为超时被 cancel 了，如果只断掉本地 HTTP 连接而没有把 `abort` 指令真正送到远端推理服务，服务端 GPU 仍会白白把长请求算完。
3. **会话级标识串联**：Server Mode 把整批打散成了成千上万条单轮 HTTP 请求，必须靠清晰的 `session_id / request_id` 把分散请求归回同一个任务，才能承接后续的 Prefix Cache 亲和路由与自适应限流。

## 4. 已知锚点与证据边界

- **本地检索底稿**：[跨仓集体核心机制盘点](../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [共性 vs 分叉报告 §二](../snapshots/2026-12-04/runs/v1-baseline/comparison/05_convergence_vs_divergence.md)
- **代表框架与 PR 线索**：`verl` [#1138](https://github.com/verl-project/verl/pull/1138) · `prime-rl` [#1164](https://github.com/PrimeIntellect-ai/prime-rl/pull/1164) · `slime` [#802](https://github.com/THUDM/slime/pull/802) · `areal` [#829](https://github.com/areal-project/AReaL/pull/829) · `miles` [#899](https://github.com/radixark/miles/pull/899)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
