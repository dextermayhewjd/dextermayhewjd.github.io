---
title: "边界隔离与重试 · Fake Adapter & Retry"
description: "用内存 Fake 实现隔离慢速不稳定的外部服务，并只对瞬时错误执行有界重试。"
weight: 40
hideMeta: true
ShowToc: true
pythonVersion: "3.12"
---

[总览](../../) / [Python 工程高频补充](../)

## 1. 与已学内容的连接与问题

> **与已学内容的连接**
>
> **复用的旧知识：** 在[适配器](../../structural/adapter/)里，我们用一层薄接口把外部服务包装起来；在[策略](../../behavioral/strategy/)里，我们把变化的行为当作可替换参数传给调用流程。
>
> **本页新增的问题：** 真实项目接入 LLM API、云端沙箱或数据库时，接口经常遇到两种截然不同的失败：一类是临时网络抖动/限流（503，重试可能成功），另一类是参数非法/鉴权失败（400，重试多少次都不会成功）。怎样在不访问真实外网、不靠 `time.sleep` 硬等的前提下，写一个既能覆盖重试恢复、又能覆盖快速失败的本地确定性测试？

**运行前先观察：** 同样设置了 `max_attempts=3`，为什么 `flaky` 调用了 2 次后成功，而 `bad_input` 在第 1 次失败后就立刻抛出了异常？

## 2. Python 3.12 完整示例

复制下面代码保存为 `.py` 文件，使用 Python 3.12 运行。示例只使用标准库。[下载完整示例](example.py)。

```python
"""
Fake Adapter & Retry - Python 3.12+ Example: Test Double & Bounded Retry
"""
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol


class TransientGatewayError(Exception):
    pass


class InvalidPromptError(Exception):
    pass


class CompletionGateway(Protocol):
    def complete(self, prompt: str) -> str: ...


@dataclass
class FakeGateway:
    # 用可控内存序列替代远端 API，确定性地测试重试与失败分支。
    scripted: list[str | Exception]
    calls: list[str] = field(default_factory=list)

    def complete(self, prompt: str) -> str:
        self.calls.append(prompt)
        outcome = self.scripted.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def call_with_retry[T](op: Callable[[], T], max_attempts: int = 3) -> T:
    for attempt in range(1, max_attempts + 1):
        try:
            return op()
        except TransientGatewayError:
            # 只对声明为可恢复的瞬时异常重试；参数错误等非瞬时异常直接向外抛出。
            if attempt == max_attempts:
                raise
    raise AssertionError("unreachable")


if __name__ == "__main__":
    flaky = FakeGateway([TransientGatewayError("503 busy"), "summary: ok"])
    result = call_with_retry(lambda: flaky.complete("summarize"), max_attempts=3)
    print(f"recovered: {result}, attempts={len(flaky.calls)}")

    bad_input = FakeGateway([InvalidPromptError("empty prompt"), "unused"])
    try:
        call_with_retry(lambda: bad_input.complete(""), max_attempts=3)
    except InvalidPromptError as exc:
        print(f"fast-failed: {exc}, attempts={len(bad_input.calls)}")
```

运行输出：

```text
recovered: summary: ok, attempts=2
fast-failed: empty prompt, attempts=1
```

## 3. 沿执行过程看清变化

1. **瞬时失败后的第二次恢复**
   1. `flaky` 按脚本依次准备了 `[TransientGatewayError("503 busy"), "summary: ok"]`。
   2. 第 1 轮循环 `attempt = 1`：`op()` 调用 `flaky.complete("summarize")`，记录第 1 次调用并抛出 `TransientGatewayError`。
   3. `except TransientGatewayError:` 接住异常，此时 `attempt (1) < max_attempts (3)`，不重抛，直接进入第 2 轮。
   4. 第 2 轮 `attempt = 2`：取出 `"summary: ok"` 并直接 `return`，因此 `len(flaky.calls)` 停在 `2`。
2. **不可重试异常的立即中止**
   1. `bad_input` 第一个脚本元素是 `InvalidPromptError("empty prompt")`。
   2. 第 1 轮 `op()` 抛出 `InvalidPromptError`，它**不是** `TransientGatewayError` 的子类，因此 `except TransientGatewayError:` 不会捕获它，异常直接穿透 `call_with_retry` 来到外层。
   3. 第二个元素 `"unused"` 从未被消费，`len(bad_input.calls)` 为 `1`。
3. **Fake 与 Mock 的职责区别**
   1. `FakeGateway` 是满足 `CompletionGateway` 协议、真正可运行的状态对象（维护 `calls` 历史和按序响应），测试的是“业务与重试契约”而非某个第三方 HTTP 库内部的私有调用路径。

## 4. 带走的原子结论与使用边界

1. **先分异常再谈重试**：重试逻辑严禁无差别 `except Exception:`；把输入校验错、权限错也放进重试只会拖慢失败反馈甚至加重下游故障。
2. **有界次数 + 幂等性前提**：重试必须有上限（如 `max_attempts`）；对于非幂等写请求（如扣款、创建重复任务），必须配合幂等键或改由外层补偿，不能盲目重试。
3. **生产网络重试需要退避与抖动**：本例为了零延迟演示省略了等待时间；真实网络调用应采用指数退避加随机抖动（Exponential Backoff + Jitter），避免所有客户端在同一毫秒同时重打下游引发雪崩。

**自查问题：**
- 如果把 `flaky` 改成 `[TransientGatewayError("503"), TransientGatewayError("503"), TransientGatewayError("503")]`，`call_with_retry(..., max_attempts=3)` 会返回 `None` 还是抛出第 3 次异常？
- 为什么这里用 `FakeGateway` 而不是直接 `unittest.mock.patch` 底层 `requests.post`？如果以后把底层客户端从 `requests` 换成 `httpx`，哪种测试更不容易碎？

## 5. 按需阅读：变体与本地框架位置

<details id="retry-tenacity-backoff">
<summary>生产写法：使用 tenacity 做条件重试与指数退避</summary>

在生产项目里，通常不需要自己手写带 `sleep` 的循环，而是用 `tenacity` 把停止条件、退避策略和异常白名单声明清楚：

```python
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

@retry(
    retry=retry_if_exception_type(TransientGatewayError),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def request_completion(prompt: str) -> str:
    ...
```

这里 `reraise=True` 保证次数耗尽后抛出原始异常本身，而不是包成库自带的 `RetryError`。

</details>

<details id="retry-framework-refs">
<summary>本地框架位置：Harbor 云端环境中的有界指数退避重试</summary>

- `harbor/environments/gke.py` 在 `_build_and_push_image`、`upload_file`、`download_file` 等远端操作上统一使用 `@retry(stop=stop_after_attempt(...), wait=wait_exponential(...), reraise=True)` 隔离集群网络波动。
- `harbor/environments/e2b.py` 与 `harbor/environments/langsmith.py` 同样把文件传输和云端沙箱创建收拢在带有界指数退避的适配器方法内。

</details>
