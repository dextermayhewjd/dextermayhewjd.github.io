# D02-2 · #7 长尾中断续跑（Partial Rollout / APRIL / Abort）

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-partial_rollout_abort) · [阅读清单 #7](../current-reading-list.md#reading-7)

## 1. 最基本原理（白板层）

几十条任务里总有极少数超长尾（比如要写 30 轮代码），若死等它整条跑完才更新权重，其他卡全程空转；如果直接一刀砍掉重来，前面算过的 token 又全白费。**Partial Rollout（长尾中断续跑）**允许调度器主动暂停慢任务，把已经生成的安全前缀或部分轮次结果存回队列；等新一轮权重更新或空闲窗口到来时，再从断点接下去跑完。

## 2. 一张最小白板图

```text
Task 1..63 (快，已跑完) ──► 触发权重更新 / 本步窗口结束
Task 64    (慢，跑到第 3 轮) ──[主动 Pause/Abort]──► 保存已有前缀/部分结果 ──► 归还队列
                                                                                   │
下一窗口新 worker 领回 Task 64 + 断点状态 ──► 从第 4 轮继续跑完（不用从第 1 轮重算）
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **保存粒度决定续跑成色**：归还时保存“已采出的 token 前缀 + 工具结果”才能沿原 TITO 轨迹续接；如果只归还了原始 prompt，重来等于丢掉全部中间算力。
2. **跨权重版本的 `per-token version` 归属**：第 1–3 轮由 `v7` 生成、第 4–6 轮由 `v8` 续跑，同一条样本内部不同 token 来自不同策略版本，训练算重要度比与 `staleness` 必须逐段/逐 token 标清。
3. **被中断瞬间工具副作用的一致性**：如果暂停指令到达时，外部沙箱刚把文件改写却还没把结果登记回状态，下一任 worker 续跑时必须能识别或避免重复执行同一副作用操作。

## 4. 已知锚点与证据边界

- **本地地图与实现**：[八大暗礁地图](../mechanisms/README.md) · [TransferQueue 任务领取与重试](../mechanisms/transfer-queue/implementations/task-leases-and-retry.md)
- **代表框架与 PR 线索**：`slime` [#2](https://github.com/THUDM/slime/pull/2) · `miles` [#190](https://github.com/radixark/miles/pull/190) · `verl` [#5253](https://github.com/verl-project/verl/pull/5253) · `areal` [#1091](https://github.com/areal-project/AReaL/pull/1091) · `nemo-rl` [#3839](https://github.com/NVIDIA-NeMo/RL/pull/3839) · `skyrl` [#2673](https://github.com/skyrl-project/SkyRL/pull/2673) · `relax` [#839](https://github.com/redai-studio/Relax/pull/839)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
