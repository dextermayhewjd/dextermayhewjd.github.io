# D05-2 · #11 Tinker API / 训练服务化接口

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-tinker_training_service_api) · [阅读清单 #11](../current-reading-list.md#reading-11)

## 1. 最基本原理（白板层）

算法研究员想尝试一种新的多轮 Agent RL 算法或自定义奖励时，不想每次都自己去改 Ray Worker、Megatron 调度和 NCCL 同步代码。**Tinker API（训练服务化接口）**把底层的分布式训练与推理集群封装成一套干净的远程抽象原语（类似 `sample` 采样、`forward_backward` 算梯度、`optim_step` 更新权重、`save_weights_for_sampler` 发布策略），让前端研究脚本像写单机 Python 一样自由编排复杂训练循环。

## 2. 一张最小白板图

```text
上层研究员 / 新 Agent RL 范式（单机控制脚本）
   │  只调用标准化远程原语：sample() / forward_backward() / optim_step() / publish()
   ▼
Tinker 风格训练服务边界（屏蔽 Ray / FSDP / Megatron / 权重同步细节）
   ▼
后端多机千卡推理池 + 训练池 + 队列调度
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **接口抽象粒度与状态透明度权衡**：既要屏蔽底层分布式拓扑，又必须向调用方暴露足够的版本 ID、`logprob`、失败归因和 `loss_mask` 语义，否则一进异步/长尾调优就成黑盒无法排障。
2. **多实验多租户共享服务的调度隔离**：同一套常驻训练服务同时接收多个算法实验的采样/前反向请求时，需要严格的显存配额、队列公平性与局部故障隔离。
3. **高频异步 Future 编排与大轨迹跨网开销**：原语化拆解后，每次请求都在网络边界来回传轨迹张量与版本引用，需要高效异步 Future 流水线掩盖 RPC 延迟。

## 4. 已知锚点与证据边界

- **本地报告与底稿**：[共性 vs 分叉报告 §二](../snapshots/2026-12-04/runs/v1-baseline/comparison/05_convergence_vs_divergence.md) · [跨仓集体核心机制盘点](../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)
- **代表框架与 PR 线索**：`skyrl` [#388](https://github.com/skyrl-project/SkyRL/pull/388) · `verl` [#4371](https://github.com/verl-project/verl/pull/4371) · `areal` [#1169](https://github.com/areal-project/AReaL/pull/1169) · `miles` [#3210](https://github.com/radixark/miles/pull/3210)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
