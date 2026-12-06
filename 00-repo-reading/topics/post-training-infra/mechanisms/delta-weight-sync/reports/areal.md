# AReaL · AWEX 分离部署的 DTE 发送与接收

[专题导航](../README.md) · [机制正文](../delta-weight-sync-mechanism.md) · 固定提交 [298412a40f5b](https://github.com/areal-project/AReaL/tree/298412a40f5b84ae6b2042987e81777e6dd0f284)

DTERuntimeConfig 同时检查 separation_weight_update 和 delta_transfer，开启后创建 DTE tracker。Megatron adapter 根据 watermark、版本和 AdamW 检测结果构造变化 mask；无法可靠构造时回到 FULL。正常增量路径由发送和接收 adapter 执行匹配的交换。

| 交接位置 | 固定版本源码 |
| --- | --- |
| 配置和可选依赖 | [areal/v2/weight_update/awex/delta_config.py:136](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/v2/weight_update/awex/delta_config.py#L136) |
| 选择变化 mask 或 FULL | [areal/v2/weight_update/awex/megatron_adapter.py:329](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/v2/weight_update/awex/megatron_adapter.py#L329) |
| 发送端 | [areal/v2/weight_update/awex/megatron_adapter.py:396](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/v2/weight_update/awex/megatron_adapter.py#L396) |
| SGLang 接收端 | [areal/v2/weight_update/awex/sglang_adapter.py:507](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/v2/weight_update/awex/sglang_adapter.py#L507) |

## 2026-12-04 调研记录

原调查记录首次合入日期为 2026-08-22，路线为「AWEX / DTE（Delta Transfer Engine）」。跟踪的问题包括同机/解耦传输双形态协同。

Merged: [`#1623`](https://github.com/areal-project/AReaL/pull/1623)（AdamW delta transfer）<br>Open: [`#1587`](https://github.com/areal-project/AReaL/pull/1587)（v2 DTE）、[`#1233`](https://github.com/areal-project/AReaL/pull/1233)（LoRA disk incremental）
