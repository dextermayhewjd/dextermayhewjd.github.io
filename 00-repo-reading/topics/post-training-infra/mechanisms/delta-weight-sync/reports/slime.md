# Slime · 磁盘发布并在推理端重载

[专题导航](../README.md) · [机制正文](../delta-weight-sync-mechanism.md) · 固定提交 [540ea919e45b](https://github.com/THUDM/slime/tree/540ea919e45b8b929198abce008a103be9cfc779)

create_weight_updater 在 delta 模式下要求 disk transport 且训练与推理分离。UpdateWeightFromDiskDelta 选择全量播种或后续差分发布；每个张量按字节进行 XOR 或 overwrite 编码，再压缩。推理 engine 先 pull_weights 更新主机本地 checkpoint，再从磁盘重载。

| 交接位置 | 固定版本源码 |
| --- | --- |
| 选择实现 | [slime/backends/megatron_utils/update_weight/__init__.py:22](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/backends/megatron_utils/update_weight/__init__.py#L22) |
| 建立基线或发布增量 | [slime/backends/megatron_utils/update_weight/update_weight_from_disk_delta.py:111](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/backends/megatron_utils/update_weight/update_weight_from_disk_delta.py#L111) |
| 差分编码 | [slime/backends/megatron_utils/update_weight/update_weight_from_disk_delta.py:251](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/backends/megatron_utils/update_weight/update_weight_from_disk_delta.py#L251) |
| 更新推理端 | [slime/backends/megatron_utils/update_weight/update_weight_from_disk_delta.py:204](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/backends/megatron_utils/update_weight/update_weight_from_disk_delta.py#L204) |

## 2026-12-04 调研记录

原调查记录首次合入日期为 2026-05-26，路线为「Disk + NCCL 双通道（首创源头）」。跟踪的问题包括[`#2104`](https://github.com/THUDM/slime/issues/2104) apply 失败被静默吞错导致版本漂移；[`#2209`](https://github.com/THUDM/slime/issues/2209) 122B MoE NCCL delta 出 NaN。

Merged: [`#1806`](https://github.com/THUDM/slime/pull/1806)（1/n）、[`#2089`](https://github.com/THUDM/slime/pull/2089)（disk-level）、[`#2442`](https://github.com/THUDM/slime/pull/2442)（shard index）
