# D07-1 · #12 Straggler 诊断与弹性容错恢复

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-straggler_fault_tolerance) · [阅读清单 #12](../current-reading-list.md#reading-12)

## 1. 最基本原理（白板层）

千卡集群长期跑 RL 实验时，哪怕 999 张卡都健步如飞，只要 1 个节点降频、卡死或网络丢包，就会通过集合通信和同步点拖垮整批实验；或者少数超时/故障 worker 直接拉死整份训练作业。**Straggler 诊断与弹性容错**一方面对每个 rank、每段任务阶段（排队 / 推理 / 工具 / 前向）打点画像找出慢源，另一方面支持局部拉黑坏节点、迁移在途请求或就地热恢复引擎，防止单点故障打穿千卡训练。

## 2. 一张最小白板图

```text
整批步耗时飙升 ──► 沿同时间线拆阶段 + 比节点：
  ├─ 同节点所有任务都慢 / 降频 ──► 判定【坏节点】──► 隔离踢出 + 在途任务迁移给健康池
  └─ 只有单条长任务工具在等   ──► 判定【业务长尾】──► GPU 照常接别单，不误杀健康节点
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **区分“大任务正常慢”与“硬件/网络真坏”**：多轮 Agent 等待外部沙箱时 GPU 本来就空闲，必须交叉比对“同节点其他任务”与“其他节点同类任务”，避免误隔离健康节点或放任降频卡拖死集群。
2. **局部热恢复而不整群重拉**：推理 worker 或个别训练 rank 挂掉后，如何只重启/剔除局部进程并重建局部通信组，保住内存队列和其余千张卡进度不重从 Checkpoint 启动。
3. **迁移在途多轮任务前的状态核查**：把卡死机器上的在途任务迁走重跑前，必须核对哪些轮次已保存、外部工具是否已改过状态，衔接局部恢复与 In-Flight Recovery。

## 4. 已知锚点与证据边界

- **本地地图与底稿**：[八大暗礁地图](../mechanisms/README.md) · [跨仓集体核心机制盘点](../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)
- **代表框架与 PR 线索**：`slime` [#405](https://github.com/THUDM/slime/pull/405) · `miles` [#100](https://github.com/radixark/miles/pull/100) · `nemo-rl` [#3157](https://github.com/NVIDIA-NeMo/RL/pull/3157) · `verl` [#7770](https://github.com/verl-project/verl/pull/7770) · `relax` [#363](https://github.com/redai-studio/Relax/pull/363) / [#455](https://github.com/redai-studio/Relax/pull/455) / [#705](https://github.com/redai-studio/Relax/pull/705)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
