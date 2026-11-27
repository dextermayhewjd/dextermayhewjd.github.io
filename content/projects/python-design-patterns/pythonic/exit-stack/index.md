---
title: "上下文与动态资源栈 · Context Manager & ExitStack"
description: "把准备与清理绑定到作用域；资源数量在运行期决定时，用 ExitStack 按逆序安全收尾。"
weight: 20
hideMeta: true
ShowToc: true
pythonVersion: "3.12"
---

[总览](../../) / [Python 工程高频补充](../)

## 1. 与已学内容的连接与问题

> **与已学内容的连接**
>
> **复用的旧知识：** 在[21.1 · try/finally：分清准备、使用和关闭](/projects/python-async-concurrency/21-resource-lifecycle/)中，我们用 `try/finally` 和 `with` 把单个资源的准备、使用与退出清理绑定到同一个作用域。
>
> **本页新增的问题：** 固定数量的资源可以写成 `with open_a() as a, open_b() as b:`；但如果一次任务要打开的沙箱、连接或临时目录数量在运行期才传进来（可能是 2 个，也可能是 20 个），甚至第 2 个初始化失败了，怎样确保第 1 个已启动的资源依然按后进先出（LIFO）顺序安全关闭，而不把清理逻辑写成一团手动列表和 `try/finally`？

**运行前先观察：** 第二轮 `failing mid-batch` 启动 `bad-node` 报错时，`db` 的 `cleanup db` 是在外层 `except` 之前还是之后打印？`skipped` 会不会被启动？

## 2. Python 3.12 完整示例

复制下面代码保存为 `.py` 文件，使用 Python 3.12 运行。示例只使用标准库。[下载完整示例](example.py)。

```python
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
```

运行输出：

```text
=== normal batch ===
boot db
boot worker
running: ['sbx:db', 'sbx:worker']
cleanup worker
cleanup db
=== failing mid-batch ===
boot db
boot bad-node
cleanup db
caught -> failed: bad-node
```

## 3. 沿执行过程看清变化

1. **逐个压栈进入（`enter_context`）**
   1. `with ExitStack() as stack:` 创建一个空的退出回调栈。
   2. `stack.enter_context(open_sandbox("db", False))` 执行生成器到 `yield "sbx:db"`，拿回会话字符串，并把 `db` 对应的 `__exit__` 压到栈顶。
   3. 随后进入 `worker`，栈里从底到顶依次存着 `[db 的清理, worker 的清理]`。
2. **正常离开 `with` 块（逆序收尾）**
   1. `print("running: ...")` 完成后，离开 `with ExitStack()` 作用域。
   2. `ExitStack` 按**后进先出**顺序弹出回调：先 `cleanup worker`，再 `cleanup db`，保证依赖底层资源的后启服务先关闭。
3. **中途启动失败时的局部回滚**
   1. 第二轮里，`db` 成功越过 `yield` 并已压栈；接着 `bad-node` 在 `yield` 之前就抛出了 `RuntimeError`。
   2. 列表推导立即中断，`skipped` 根本没有机会启动；异常沿着 `with ExitStack()` 向外传播时，`stack.__exit__` 会被触发，先把栈中唯一已成功的 `db` 清理掉（打印 `cleanup db`），最后才把原始 `RuntimeError` 交给外层 `except`。

## 4. 带走的原子结论与使用边界

1. **动态数量的 `with` 容器**：`ExitStack` 把编译期写死的嵌套 `with` 变成了运行期可动态 `enter_context(...)` 的作用域栈，清理顺序始终与进入顺序相反。
2. **只有完成进入的资源才会入栈**：如果 `open_sandbox` 在 `yield` 之前抛错，`bad-node` 的 `finally` 不会执行；若资源在到达 `yield` 前就已经分配了部分句柄，必须由它自己在抛出前就地清理。
3. **不吞异常**：`ExitStack` 清理已入栈资源后，除非某层清理显式返回真值抑制异常，否则原始异常会继续向外抛出。

**自查问题：**
- 如果把 `open_sandbox` 里的 `if fail_on_boot:` 改到 `try: yield ...` 之后（即资源已启动，但在使用阶段失败），`cleanup bad-node` 会不会打印？顺序在 `cleanup db` 之前还是之后？
- 如果只打开固定 2 个文件，有必要专门引入 `ExitStack` 吗？

## 5. 按需阅读：变体与本地框架位置

<details id="exit-stack-async">
<summary>变体：协程场景的 AsyncExitStack</summary>

当资源需要 `async with` 准备和关闭（例如异步 HTTP 客户端、SSH 隧道或云端沙箱），把 `ExitStack` 换成 `contextlib.AsyncExitStack`，用 `await stack.enter_async_context(...)` 与 `stack.push_async_callback(...)`：

```python
from contextlib import AsyncExitStack

async def run_async_session() -> None:
    async with AsyncExitStack() as stack:
        # 这里的清理函数会在离开 async with 时被 await，且同样按 LIFO 逆序执行。
        stack.push_async_callback(close_tunnel)
```

延伸对照可查看站内 [21.4 · asynccontextmanager](/projects/python-async-concurrency/21-async-contextmanager/)。

</details>

<details id="exit-stack-framework-refs">
<summary>本地框架位置：Harbor 里的连接与流式资源管理</summary>

- `harbor/environments/sbx/cloud/client.py` 中的 `Clients` 在 `__init__` 里持有 `self.stack = AsyncExitStack()`，把认证凭证刷新与底层网络连接的生命周期统一挂到栈上，在 `close()` 时一次逆序收口。
- `harbor/viewer/stream.py` 中的 `StreamConnection` 用 `self._resources = contextlib.AsyncExitStack()` 托管子进程与 SSH 通道，确保启动中途失败或外部关闭连接时不留孤儿进程。

</details>
