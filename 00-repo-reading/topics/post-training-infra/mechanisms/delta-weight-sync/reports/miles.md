# Miles · 从 HF 基线编码每个 bucket

[专题导航](../README.md) · [机制正文](../delta-weight-sync-mechanism.md) · 固定提交 `v0.2.0` · [8e419cc739fb](https://github.com/radixark/miles/tree/8e419cc739fb09b5f21085aeacc7f6fd951084e1)

UpdateWeightFromDiskDelta.begin_sync 首次以 HF checkpoint 为基线。send_bucket 将张量转换成连续字节并提交给差分压缩池；finalize 发布版本文件并要求 engine pull/reload。消费端从自己的本地 checkpoint 重载。

| 交接位置 | 固定版本源码 |
| --- | --- |
| 传输协议选择 | [miles/backends/training_utils/weight_update/protocol.py:80](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/training_utils/weight_update/protocol.py#L80) |
| 建立基线与逐桶编码 | [miles/backends/training_utils/weight_update/protocols/delta.py:127](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/training_utils/weight_update/protocols/delta.py#L127) |
| 发布与重载 | [miles/backends/training_utils/weight_update/protocols/delta.py:160](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/training_utils/weight_update/protocols/delta.py#L160) |
| 接收端请求 | [miles/backends/sglang_utils/sglang_api_client.py:381](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/miles/backends/sglang_utils/sglang_api_client.py#L381) |

## 2026-12-04 调研记录

原调查记录首次合入日期为 2026-07-09，路线为「Disk-Delta 生产加固 + S3 / GPU-Delta（18 标题 PR）」。跟踪的问题包括CPU diff 池打满宿主机、`fsync` 延迟、checkpoint resume 错拿旧 delta、非规范字节排布。

Merged: [`#1235`](https://github.com/radixark/miles/pull/1235)、[`#1643`](https://github.com/radixark/miles/pull/1643)（freshness）、[`#2500`](https://github.com/radixark/miles/pull/2500)（跨 rank baseline）、[`#2692`](https://github.com/radixark/miles/pull/2692)（layout 校验）、[`#3425`](https://github.com/radixark/miles/pull/3425)（resume 拦截）<br>Open: [`#3711`](https://github.com/radixark/miles/pull/3711)（NVFP4）、[`#3886`](https://github.com/radixark/miles/pull/3886)（S3）、[`#3894`](https://github.com/radixark/miles/pull/3894)（gpu-delta）、[`#4436`](https://github.com/radixark/miles/pull/4436)/[`#4821`](https://github.com/radixark/miles/pull/4821)/[`#4822`](https://github.com/radixark/miles/pull/4822)
