# D05-3 · CPU / Disk Optimizer Offload & 训推共享 GPU 协调

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-offload_and_colocation_scheduling)

## 1. 最基本原理（白板层）

当显卡总量不够拆成“独立训练组 + 独立推理组”时，训推只能共享同一批 GPU（Colocation）。训练时的优化器状态（Adam m/v）和梯度动辄吃掉几倍模型显存，推理时长上下文 KV Cache 又需要大量空闲显存。**Offload 与共置协调**采用“时间切片轮流住”：轮到推理时先把训练权重/优化器腾挪（Offload）到 CPU 内存或 NVMe 磁盘并休眠训练显存，等生成完再搬回 GPU 继续更新。

## 2. 一张最小白板图

```text
同一批 GPU 显存按时间片交替让给两拨人住：
  [Rollout 阶段]  训练优化器/参数 ──Offload──► CPU RAM / NVMe   ｜ GPU 腾满显存给 SGLang/vLLM KV Cache
  [训练更新阶段]  推理权重/KV 休眠释放显存 ◄──Reload 回 GPU      ｜ 训练状态搬回 GPU 跑前反向 + Adam
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **巨量状态反复搬运的耗时与主机内存爆炸**：上百 GB 优化器频繁 GPU ↔ CPU/NVMe 迁移极易拖慢步耗时；若向 NVMe 流式写盘时不限制宿主机 Page Cache，很快把节点物理内存吃光触发整机 OOM。
2. **PyTorch 显存分配器与推理引擎唤醒的碎片冲突**：训练侧 `empty_cache()` 交还后，推理引擎 `wake_up` 分配大块 KV Cache 仍可能因虚拟地址碎片或残留张量报错，需要精确同步显存句柄与休眠顺序。
3. **动态借卡与弹性切分训推拓扑**：先进框架不止做“全卡共置切换”，还能在训练空闲或部分卡跑异步推理时临时把 GPU “借”给另一侧（borrow GPU）并重配拓扑。

## 4. 已知锚点与证据边界

- **本地检索底稿**：[无标签聚类发现主稿 §一](../snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md)
- **代表框架与 PR 线索**：`areal` [#1613](https://github.com/areal-project/AReaL/pull/1613) / [#1500](https://github.com/areal-project/AReaL/pull/1500) / [#1555](https://github.com/areal-project/AReaL/pull/1555) · `skyrl` [#2490](https://github.com/skyrl-project/SkyRL/pull/2490) · `relax` [#677](https://github.com/redai-studio/Relax/pull/677) / [#626](https://github.com/redai-studio/Relax/pull/626) · `slime` [#357](https://github.com/THUDM/slime/pull/357)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
