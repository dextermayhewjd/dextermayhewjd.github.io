# verl · delta_sharded 通过 NCCL 交付变化位置与新值

[专题导航](../README.md) · [机制正文](../delta-weight-sync-mechanism.md) · 固定提交 [1d367a4f459a](https://github.com/verl-project/verl/tree/1d367a4f459a43768f76312c0d3430a99ec46b8c)

DeltaShardedCheckpointEngine 注册为 delta_sharded。首轮传完整 seed；后续各训练 rank 对本地 shard 进行差分，导出 HF 坐标的变化项，引擎聚合成 flush 后发送。SGLang 的 apply_delta 读 spec 并校验 checksum，再走 dense 或稀疏加载；vLLM 有独立接收实现。

| 交接位置 | 固定版本源码 |
| --- | --- |
| 后端注册和输入契约 | [verl/checkpoint_engine/delta_checkpoint_engine.py:222](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/checkpoint_engine/delta_checkpoint_engine.py#L222) |
| 发送权重 | [verl/checkpoint_engine/delta_checkpoint_engine.py:569](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/checkpoint_engine/delta_checkpoint_engine.py#L569) |
| SGLang 解码和应用 | [verl/workers/rollout/sglang_rollout/delta_loader.py:61](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/workers/rollout/sglang_rollout/delta_loader.py#L61) |
| vLLM 引擎注册 | [verl/workers/rollout/vllm_rollout/delta_weight_transfer.py:335](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/workers/rollout/vllm_rollout/delta_weight_transfer.py#L335) |

## 2026-12-04 调研记录

原调查记录首次合入日期为 2026-07-16，路线为「`delta_sharded`（NCCL 分片增量 + 全后端适配，17 标题 PR）」。跟踪的问题包括[`#8903`](https://github.com/verl-project/verl/issues/8903) `non_blocking` D2H 缺 CUDA stream 同步；[`#7777`](https://github.com/verl-project/verl/pull/7777) steady sync hang；早期 Rank-0 全量汇总版被淘汰。

Merged: [`#6974`](https://github.com/verl-project/verl/pull/6974)（首版）→ [`#7144`](https://github.com/verl-project/verl/pull/7144)（FSDP）、[`#7085`](https://github.com/verl-project/verl/pull/7085)（VeOmni EP）、[`#7181`](https://github.com/verl-project/verl/pull/7181)（Megatron TP+EP）、[`#7223`](https://github.com/verl-project/verl/pull/7223)（PP/VPP）、[`#7324`](https://github.com/verl-project/verl/pull/7324)（TorchTitan）、[`#7227`](https://github.com/verl-project/verl/pull/7227)（vLLM）<br>Tracking: [`#7060`](https://github.com/verl-project/verl/issues/7060)
