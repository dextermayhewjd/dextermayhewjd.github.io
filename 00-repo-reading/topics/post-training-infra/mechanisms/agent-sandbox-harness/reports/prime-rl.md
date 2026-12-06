# Prime-RL · EnvWorker 把任务 slot 交给 verifiers 执行

[返回 #1 专题导航](../README.md) · 固定版本 `v0.12.0` · [0c846e03b025](https://github.com/PrimeIntellect-ai/prime-rl/tree/0c846e03b025a65b3c9a62a439f547a48ecc938a)

一次 `RunRequest` 包含 task data、模型 client 和 sampling 配置。原仓以 gitlink 固定 `deps/verifiers` 到 `e2d2103f2f8a8552d6e1f60ffa9ff95f0fe78a35`；本页停在 Prime-RL 调用该依赖和接回 episode 的位置。

| 观察位置 | 调用与数据交接 | 固定提交源码 |
| --- | --- | --- |
| 运行请求 | client 构造 `RunRequest`，以 `request_id` 标识这次执行，并传入 `on_delta`。`record`、`live` 和恢复位置是不同选项。 | [client.py · L248–275](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/env/client.py#L248-L275) |
| 选择环境与 slot | `EnvWorker` 按 config 调 `load_environment`，取得环境的 task 类型。`_run` 重建 task、构造 `ModelContext`；普通路径从 `env.slots(task)` 取得一个 slot，恢复路径用已有 episode ID 和恢复点构造 `RunSlot`。 | [worker.py · L234–245](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/env/worker.py#L234-L245) · [worker.py · L317–328](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/env/worker.py#L317-L328) |
| 执行与逐步观察 | worker 将 slot 挂在请求 ID 下，在 `DeltaStreamer` 范围内调用 `env.run_slot(slot, ctx, gate, on_trace=streamer.watch)`。gate 限制在途 episode，流式回调传出 trace 变化。 | [worker.py · L329–342](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/env/worker.py#L329-L342) |
| 结束 | `finally` 释放请求到 slot 的本地关联。`RunResponse` 返回序列化的 episode head；请求指定 `record` 时还写入整份 episode 记录及其索引。 | [worker.py · L358–370](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/env/worker.py#L358-L370) |

**证据边界。** `run_slot` 的执行者是配置加载的 verifiers 环境。当前调用点能确认请求、trace 与最终 episode 的交接；沙箱 provider 和工具副作用的处理，需要继续查看被选中的环境与依赖版本。

**原仓验证入口。** [交错请求的 delta 与最终响应顺序 · L79–113](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/tests/unit/env/test_env_client.py#L79-L113)。本次为静态核查。

依赖入口可回查[固定版本的 verifiers](https://github.com/PrimeIntellect-ai/verifiers/tree/e2d2103f2f8a8552d6e1f60ffa9ff95f0fe78a35)。
