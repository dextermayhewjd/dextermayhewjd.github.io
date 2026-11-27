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
