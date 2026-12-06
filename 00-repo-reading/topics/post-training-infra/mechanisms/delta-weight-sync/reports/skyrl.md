# SkyRL · 发布版本化 checkpoint 并通知 vLLM

[专题导航](../README.md) · [机制正文](../delta-weight-sync-mechanism.md) · 固定提交 `skyrl-v0.5.0` · [87d196532420](https://github.com/skyrl-project/SkyRL/tree/87d1965324200dcfa73f57f1e58de86514f14172)

各 trainer rank 都参与 source 的 gather，rank 0 负责发布。DeltaCheckpointPublisher 产出 delta files；trainer 驱动消费方 fetch 对应版本。receive_weights 验证目标版本已经 ready，再迭代本地张量并调用模型 loader。

| 交接位置 | 固定版本源码 |
| --- | --- |
| 训练端发布 | [skyrl/backends/skyrl_train/weight_sync/delta/trainer.py:125](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/backends/skyrl_train/weight_sync/delta/trainer.py#L125) |
| 通知推理端取货 | [skyrl/backends/skyrl_train/weight_sync/delta/trainer.py:172](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/backends/skyrl_train/weight_sync/delta/trainer.py#L172) |
| 验证版本并重载 | [skyrl/backends/skyrl_train/weight_sync/delta/engine.py:137](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/backends/skyrl_train/weight_sync/delta/engine.py#L137) |

## 2026-12-04 调研记录

原调查记录首次合入日期为 2026-07-29，路线为「模块化 Delta Sync + 多 Worker 后台上传」。跟踪的问题包括上传 I/O 成为新瓶颈，需多线程后台流水化。

RFC [`#1903`](https://github.com/skyrl-project/SkyRL/issues/1903) → Merged: [`#1935`](https://github.com/skyrl-project/SkyRL/pull/1935)、[`#2834`](https://github.com/skyrl-project/SkyRL/pull/2834)（32 publish workers 后台上传）
