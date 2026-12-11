"""坑 4：CancelledError 继承自 BaseException，且 finally 里异步清理不加 shield 会被二次取消腰斩留孤儿
（源自 Harbor Trial._finalize 与 AReaL RouteClient）。

直接运行：
    python3 00-repo-reading/topics/post-training-infra/asyncio-pitfalls/04_cancel_shield_cleanup.py
"""

import asyncio


async def run_case(title: str, *, protect_with_shield: bool) -> None:
    remote_sandbox_destroyed = False
    cleanup_task: asyncio.Task[None] | None = None

    async def destroy_remote_sandbox() -> None:
        nonlocal remote_sandbox_destroyed
        # 模拟向远端 OpenSandbox Server 发 DELETE 请求并等待确认
        await asyncio.sleep(0.06)
        remote_sandbox_destroyed = True

    async def worker() -> None:
        nonlocal cleanup_task
        try:
            await asyncio.sleep(1.0)  # 正在跑 Agent 任务
        except Exception:
            # 顺便验证：CancelledError 继承自 BaseException，这里根本抓不到！
            print("  (这行永远不会被打印，因为 except Exception 抓不住 CancelledError)")
        finally:
            if protect_with_shield:
                # ✔ 正解：用独立 Task + asyncio.shield 护住远端删箱，防二次取消掐断
                cleanup_task = asyncio.create_task(destroy_remote_sandbox())
                await asyncio.shield(cleanup_task)
            else:
                # ✘ 坑：直接 await，若清理途中再被 cancel 一次，远端删箱半路腰斩！
                await destroy_remote_sandbox()

    task = asyncio.create_task(worker())
    await asyncio.sleep(0.02)

    # 第 1 次取消（例如任务总超时）→ worker 进入 finally 开始销毁远端沙箱
    task.cancel()
    await asyncio.sleep(0.02)

    # 第 2 次取消（例如整个 Job 紧急关闭 / Ctrl+C 级联取消）→ 撞上正在执行中的 finally！
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass

    # 若用了 shield，外部等待虽提前退出，但被护住的后台 cleanup_task 会坚持跑完
    if cleanup_task is not None:
        await cleanup_task

    if remote_sandbox_destroyed:
        print(f"[{title}] ✅ 通过！虽遭二次取消，shield 仍护住远端删箱彻底完成（零孤儿容器）")
    else:
        print(f"[{title}] 💥 翻车！finally 里的删箱被二次取消半路腰斩，集群留下孤儿沙箱！")


async def main() -> None:
    await run_case("finally 直接 await 清理（遭二次取消腰斩）", protect_with_shield=False)
    await run_case("finally 套 asyncio.shield 护住清理（正解）", protect_with_shield=True)


if __name__ == "__main__":
    asyncio.run(main())
