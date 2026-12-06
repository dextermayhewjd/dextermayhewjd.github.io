# D04-3 · #10 LoRA 在线发布 / Multi-LoRA RL

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-lora_online_serving_rl) · [阅读清单 #10](../current-reading-list.md#reading-10)

## 1. 最基本原理（白板层）

全量更新一次大参数基座要搬动上百 GB；如果训练端只训轻量级低秩旁路 **LoRA Adapter**，底座模型在推理端冻结常驻，每步只需要推送几十 MB 的新 LoRA 版本即可瞬间热切换上线。同一台推理服务还能同时挂载多份不同的 LoRA（Multi-LoRA），让多套实验或多策略共享同一个底座显存并发采样。

## 2. 一张最小白板图

```text
常驻显存的冻结 Base Model（不动）
   ├── 会话 1 (第 8 轮) ──► 仍绑定 LoRA v3（直到本次长任务彻底结束才释放引用）
   └── 会话 2 (新开始)  ──► 路由指向刚发布的 LoRA v4（几十 MB 轻量同步上线）
                                 ▲ 必须等最后一个 v3 使用者退出后才安全卸载 v3
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **多轮长会话中途发新版的版本绑定**：会话第 1 轮用 `v3` 起步，第 10 轮服务发布了 `v4`——第 11 轮到底继续锁死 `v3` 保整条轨迹策略一致，还是允许热切 `v4` 并分头标记 `per-turn` 版本？
2. **多版本并存的引用计数安全回收（类似 RCU）**：旧版 `v3` 虽然不再接新会话，但还在服务已发起的多轮长会话；若调度器误以为权重已更新就提前卸载 `v3`，在途请求会直接报错崩溃；若永远不卸又很快打满 adapter 显存池。
3. **高并发 Multi-LoRA 混批算子性能折损**：同一 batch 里十几个请求对应十几种 LoRA，传统分段矩阵乘法会明显拉低 decode 吞吐，且需要和推理引擎的动态加载/缓存置换协同。

## 4. 已知锚点与证据边界

- **本地地图与底稿**：[八大暗礁地图](../mechanisms/README.md) · [跨仓集体核心机制盘点](../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)
- **代表框架与 PR 线索**：`skyrl` [#389](https://github.com/skyrl-project/SkyRL/pull/389) · `prime-rl` [#1073](https://github.com/PrimeIntellect-ai/prime-rl/pull/1073) · `verl` [#3523](https://github.com/verl-project/verl/pull/3523) / [#4632](https://github.com/verl-project/verl/pull/4632) / [#8805](https://github.com/verl-project/verl/pull/8805) · `miles` [#896](https://github.com/radixark/miles/pull/896) · `relax` [#476](https://github.com/redai-studio/Relax/pull/476)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
