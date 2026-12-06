# NeMo-RL · 远端 vLLM sparse refit

[专题导航](../README.md) · [机制正文](../delta-weight-sync-mechanism.md) · 固定提交 `v0.8.0` · [5e012b45e820](https://github.com/NVIDIA-NeMo/RL/tree/5e012b45e8206bc293c4882abe5c205e5c6e2d09)

在 GRPO 的远端 sparse refit 路径中，VllmRemoteSparseWeightSynchronizer 要求 policy workers 发送稀疏 payload，再驱动接收端应用。完成后通知训练侧提交结果。若此前接收端可能已局部应用而基线尚未提交，代码阻止盲目重放 XOR。

| 交接位置 | 固定版本源码 |
| --- | --- |
| GRPO 配置分支 | [nemo_rl/algorithms/grpo.py:1608](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/algorithms/grpo.py#L1608) |
| 发送、核验与提交 | [nemo_rl/weight_sync/vllm_remote_sparse_weight_synchronizer.py:109](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/weight_sync/vllm_remote_sparse_weight_synchronizer.py#L109) |
| 训练 worker | [nemo_rl/models/policy/workers/megatron_policy_worker.py:3138](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/models/policy/workers/megatron_policy_worker.py#L3138) |
| 推理端提交已暂存的 payload | [nemo_rl/models/generation/vllm/vllm_sparse_refit.py:268](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/models/generation/vllm/vllm_sparse_refit.py#L268) |

## 2026-12-04 调研记录

原调查记录首次合入日期为 2026-07-19，路线为「集合通信差分压缩 + 跨集群稀疏无损编码」。跟踪的问题包括跨集群进一步压榨压缩比与 bit-exact 约束。

Merged: [`#2444`](https://github.com/NVIDIA-NeMo/RL/pull/2444)（`delta-compressed collective refit`, S3/ZMQ）<br>Open RFC: [`#4724`](https://github.com/NVIDIA-NeMo/RL/issues/4724)（旧值条件编码 bit-exact 压缩）
