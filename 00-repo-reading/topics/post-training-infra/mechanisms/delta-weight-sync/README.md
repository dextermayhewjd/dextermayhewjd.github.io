# Delta Weight Sync · 阅读导航

[返回机制总览](../README.md) · [机制正文：从基线权重到下一版 rollout 策略](delta-weight-sync-mechanism.md)

沿同一次策略发布，看训练端怎样确定变化、传输层搬哪些数据、推理端应用到哪份基线上。原调查于 2026-12-04 把六仓合入与两仓提案合计为八仓跟踪范围；下表按本机能定位的实现分别标注 checkout、实验分支与证据缺口。

| 框架报告 | 报告使用的版本 | 实现入口 |
| --- | --- | --- |
| [Slime](reports/slime.md) | 固定提交 · [540ea919e45b](https://github.com/THUDM/slime/tree/540ea919e45b8b929198abce008a103be9cfc779) | 磁盘发布并在推理端重载 |
| [Miles](reports/miles.md) | 固定提交 · `v0.2.0` · [8e419cc739fb](https://github.com/radixark/miles/tree/8e419cc739fb09b5f21085aeacc7f6fd951084e1) | 从 HF 基线编码每个 bucket |
| [verl](reports/verl.md) | 固定提交 · [1d367a4f459a](https://github.com/verl-project/verl/tree/1d367a4f459a43768f76312c0d3430a99ec46b8c) | delta_sharded 通过 NCCL 交付变化位置与新值 |
| [NeMo-RL](reports/nemo-rl.md) | 固定提交 · `v0.8.0` · [5e012b45e820](https://github.com/NVIDIA-NeMo/RL/tree/5e012b45e8206bc293c4882abe5c205e5c6e2d09) | 远端 vLLM sparse refit |
| [SkyRL](reports/skyrl.md) | 固定提交 · `skyrl-v0.5.0` · [87d196532420](https://github.com/skyrl-project/SkyRL/tree/87d1965324200dcfa73f57f1e58de86514f14172) | 发布版本化 checkpoint 并通知 vLLM |
| [AReaL](reports/areal.md) | 固定提交 · [298412a40f5b](https://github.com/areal-project/AReaL/tree/298412a40f5b84ae6b2042987e81777e6dd0f284) | AWEX 分离部署的 DTE 发送与接收 |
| [Relax](reports/relax.md) | 实验分支 · [1a6f1ab8622c](https://github.com/redai-studio/Relax/tree/1a6f1ab8622c567fb12450e8d3b956acb1a86e91) | 实验分支的 Megatron exporter 与 SGLang loader |
| [Prime-RL](reports/prime-rl.md) | 实验分支 · [7db9e05895dc](https://github.com/PrimeIntellect-ai/prime-rl/tree/7db9e05895dc0ddb023ab9dcc26e44373698245a) | 实验分支的共享文件系统 sparse patch |
| [ROLL](reports/roll.md) | 核查范围 · `v0.4.0` · [581046abce14](https://github.com/alibaba/ROLL/tree/581046abce143e643221f8e292895c46a3b20112) | 当前核对到的 SGLang 权重更新接口 |

[Relax 的历史复现计划](reports/relax.md#原调研提出的复现路线)
