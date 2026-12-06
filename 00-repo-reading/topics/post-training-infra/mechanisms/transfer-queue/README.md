# Transfer Queue · 阅读导航

[返回机制总览](../README.md) · [机制正文：从已完成的 group 到训练 batch](transfer-queue-mechanism.md)

## 按实现方式阅读

| 读什么 | 对照框架 |
| --- | --- |
| [完成组怎样等待组批](implementations/completed-group-buffering.md) | Slime、Miles、SkyRL |
| [训练组件怎样按行键、meta 和字段读取](implementations/partitioned-sample-storage.md) | verl、Relax、NeMo-RL、ROLL |
| [生产端整批发布，还是按训练 rank 切分](implementations/training-shard-transfer.md) | Slime、Miles |
| [任务中断后，怎样接续或重新生成](implementations/task-leases-and-retry.md) | Slime、Miles |

## 九仓结果与调用入口

“矩阵”沿用 2026-12-04 的 TransferQueue / ReplayBuffer 联合检索。按下面的固定版本核查，四仓有外部 `transfer_queue` 的生产调用。[检索矩阵](../../snapshots/2026-12-04/runs/v1-baseline/comparison/05_diffusion_matrix.md)

| 框架报告 | 源码版本 | 矩阵 | 实现与启用条件 |
| --- | --- | --- | --- |
| [verl](reports/verl.md) | [1d367a4f459a](https://github.com/verl-project/verl/tree/1d367a4f459a43768f76312c0d3430a99ec46b8c) | 命中 | **直接调用**。PPO v1 默认启用，覆盖 sync、colocate_async、separate_async 模式 |
| [Slime](reports/slime.md) | [540ea919e45b](https://github.com/THUDM/slime/tree/540ea919e45b8b929198abce008a103be9cfc779) | 命中 | 本地 fully-async 完成队列；启用 straw 时有分布式领取和归还；默认训练传输为 Ray object store |
| [Miles](reports/miles.md) | `v0.2.0` · [8e419cc739fb](https://github.com/radixark/miles/tree/8e419cc739fb09b5f21085aeacc7f6fd951084e1) | 命中 | `--fully-async` 使用自建 DataBuffer；训练 payload 的对象存储默认 Ray，可选 Mooncake |
| [Relax](reports/relax.md) | `v0.2.0` · [7ab2134bee3a](https://github.com/redai-studio/Relax/tree/7ab2134bee3a77158c29de82017bd2cd11dd75ac) | 命中 | **直接调用**。Controller 初始化，组件 attach；Agent rollout、训练、SFT 都有调用 |
| [NeMo-RL](reports/nemo-rl.md) | `v0.8.0` · [5e012b45e820](https://github.com/NVIDIA-NeMo/RL/tree/5e012b45e8206bc293c4882abe5c205e5c6e2d09) | 命中 | **直接调用**。`data_plane.enabled` 开启且 `impl=transfer_queue`，同步训练与单控制器均有接入 |
| [ROLL](reports/roll.md) | `v0.4.0` · [581046abce14](https://github.com/alibaba/ROLL/tree/581046abce143e643221f8e292895c46a3b20112) | 空白 | **直接调用**。本版本 transfer backend 默认 TransferQueue，可配置为 null |
| [SkyRL](reports/skyrl.md) | `skyrl-v0.5.0` · [87d196532420](https://github.com/skyrl-project/SkyRL/tree/87d1965324200dcfa73f57f1e58de86514f14172) | 命中 | fully-async trainer 使用 asyncio.Queue；同仓另有 NaiveReplayBuffer 工具类 |
| [AReaL](reports/areal.md) | [298412a40f5b](https://github.com/areal-project/AReaL/tree/298412a40f5b84ae6b2042987e81777e6dd0f284) | 空白 | WorkflowExecutor 的异步 runner 有输入和结果队列 |
| [Prime-RL](reports/prime-rl.md) | `v0.11.1.dev149`、`v0.12.0` · [0c846e03b025](https://github.com/PrimeIntellect-ai/prime-rl/tree/0c846e03b025a65b3c9a62a439f547a48ecc938a) | 空白 | TrainSink 累积 episode，ZMQ 接口传训练 step |
