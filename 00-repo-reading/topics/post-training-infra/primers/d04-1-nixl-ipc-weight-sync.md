# D04-1 · NIXL / CUDA IPC / P2P 零拷贝权重传输

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-nixl_ipc_p2p_weight_sync)

## 1. 最基本原理（白板层）

千亿参数 MoE 模型每次 RL 更新都要把几十上百 GB 权重从训练集群交给推理集群。走磁盘保存再加载动辄耗时几十秒到数分钟，走 CPU 内存中转也会打满 PCIe 带宽。**NIXL / CUDA IPC / P2P 零拷贝权重传输**直接在 GPU 显存之间建高速通道：同机卡走 CUDA IPC 共享显存指针、跨机卡走 RDMA / NVLink / Mooncake 点对点直传，跳过磁盘和主机内存搬运，把同步耗时压到秒级甚至亚秒级。

## 2. 一张最小白板图

```text
传统同步：  训练 GPU ──► CPU 内存 / 共享磁盘 ──► 推理 GPU（慢、占磁盘与主机带宽）

零拷贝直传：训练 GPU（Megatron/FSDP2 分片）
                 ├── 同机共置：CUDA IPC 显存句柄零拷贝 ──► 推理 GPU（SGLang/vLLM TP）
                 └── 跨机分离：NIXL / NCCL / RDMA P2P  ──► 推理 GPU
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **训推异构并行拓扑的在线重排（Resharding）**：训练侧按 PP+TP+EP+DP 切得零碎，推理侧通常只需要纯 TP 或更大 EP；必须在传输前后按分桶（bucket）做在线聚合再切分，同时防显存峰值爆炸 OOM。
2. **多网络拓扑回退与通道容错**：需要无缝适配同机 NVLink/IPC 与跨机 RoCE/IB/TCP 传输，且某条 RDMA 链路抖动或引擎重建时能干净挂起与重建通信组。
3. **常驻服务热切显存指针防读写竞态**：推理实例如果还有在途请求在读旧显存，直接原地覆盖或释放 IPC 句柄会立刻引发计算错误甚至段错误，必须与推理请求排空窗口精确同步。

## 4. 已知锚点与证据边界

- **本地报告**：[共性 vs 分叉报告 §一](../snapshots/2026-12-04/runs/v1-baseline/comparison/05_convergence_vs_divergence.md)
- **代表框架与 PR 线索**：`skyrl` [#635](https://github.com/skyrl-project/SkyRL/pull/635) · `verl` [#4795](https://github.com/verl-project/verl/pull/4795) · `slime` [#1731](https://github.com/THUDM/slime/pull/1731) · `miles` [#781](https://github.com/radixark/miles/pull/781) · `areal` [#1310](https://github.com/areal-project/AReaL/pull/1310) · `prime-rl` [#2883](https://github.com/PrimeIntellect-ai/prime-rl/pull/2883) · `nemo-rl` [#2608](https://github.com/NVIDIA-NeMo/RL/pull/2608) · `relax` [#465](https://github.com/redai-studio/Relax/pull/465)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
