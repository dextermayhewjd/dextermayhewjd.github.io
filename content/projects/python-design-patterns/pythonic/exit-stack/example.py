"""
Context Manager & ExitStack - Python 3.12+ Example: Dynamic LIFO Cleanup
"""
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager


@contextmanager
def open_sandbox(name: str, fail_on_boot: bool = False) -> Iterator[str]:
    print(f"boot {name}")
    # 若在 yield 之前失败，当前资源未入栈；已入栈的前序资源仍由 ExitStack 逆序关闭。
    if fail_on_boot:
        raise RuntimeError(f"failed: {name}")
    try:
        yield f"sbx:{name}"
    finally:
        # 只要执行跨过 yield，正常退出或中途异常都会执行这里的清理。
        print(f"cleanup {name}")


def run_batch(specs: list[tuple[str, bool]]) -> None:
    with ExitStack() as stack:
        # 按运行期传入列表的长度逐个进入上下文，并压入同一个清理栈。
        sessions = [stack.enter_context(open_sandbox(name, fail)) for name, fail in specs]
        print(f"running: {sessions}")


if __name__ == "__main__":
    print("=== normal batch ===")
    run_batch([("db", False), ("worker", False)])

    print("=== failing mid-batch ===")
    try:
        run_batch([("db", False), ("bad-node", True), ("skipped", False)])
    except RuntimeError as exc:
        print(f"caught -> {exc}")
