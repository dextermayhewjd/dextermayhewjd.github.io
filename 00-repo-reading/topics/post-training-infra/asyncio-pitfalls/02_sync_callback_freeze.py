"""坑 2：在事件循环线程的同步 done_callback 里对满仓有界 queue.Queue 阻塞 put()，冻死整个事件循环
（源自 Slime fully_async_rollout.py）。

直接运行：
    python3 00-repo-reading/topics/post-training-infra/asyncio-pitfalls/02_sync_callback_freeze.py
"""

import asyncio
import queue


async def run_case(title: str, *, bounded_in_callback: bool) -> None:
    # 注意：queue.Queue 是同步线程队列，没有 await！
    output_q: queue.Queue[str] = queue.Queue(maxsize=1 if bounded_in_callback else 0)
    output_q.put("old-item")  # 预先塞满容量=1 的队列

    heartbeat_ticks = 0
    stop_heartbeat = False
    callback_blocked_error = False

    async def other_http_request() -> None:
        """代表同一事件循环里正在跑的其他健康 HTTP / 推理任务。"""
        nonlocal heartbeat_ticks
        while not stop_heartbeat:
            heartbeat_ticks += 1
            await asyncio.sleep(0.05)

    def sync_done_callback(task: asyncio.Task[str]) -> None:
        nonlocal callback_blocked_error
        item = task.result()
        try:
            # 这里加 timeout=0.35 只是为了脚本不永久卡死；真实代码若不加 timeout 会永久死锁！
            output_q.put(item, timeout=0.35)
        except queue.Full:
            callback_blocked_error = True

    async def fast_rollout() -> str:
        await asyncio.sleep(0.02)
        return "new-item"

    hb_task = asyncio.create_task(other_http_request())

    if bounded_in_callback:
        # ✘ 错误做法：不限派发，且同步回调往满仓有界同步队列里阻塞 put
        t = asyncio.create_task(fast_rollout())
        t.add_done_callback(sync_done_callback)
        await t
        await asyncio.sleep(0.01)  # 触发同步回调执行
    else:
        # ✔ Slime 正解：output_queue 故意无界（回调绝不阻塞），反压前移到派发闸门
        if output_q.qsize() >= 1:
            # 模拟等待消费端先取走（期间事件循环完全流畅运转，其他任务照常推进）
            await asyncio.sleep(0.12)
            output_q.get_nowait()
        t = asyncio.create_task(fast_rollout())
        t.add_done_callback(sync_done_callback)
        await t
        await asyncio.sleep(0.25)

    stop_heartbeat = True
    await hb_task

    if callback_blocked_error:
        print(
            f"[{title}] 💥 翻车！同步 put 冻死事件循环 350ms 后超时失败，"
            f"期间其他协程心跳仅跳动 {heartbeat_ticks} 次（若无 timeout 则永久死锁）"
        )
    else:
        print(
            f"[{title}] ✅ 通过！无界队列 + 发题前 qsize 闸门零阻塞，"
            f"其他协程心跳流畅跳动 {heartbeat_ticks} 次，队列元素 = {output_q.qsize()}"
        )


async def main() -> None:
    await run_case("同步回调塞有界队列（冻死事件循环）", bounded_in_callback=True)
    await run_case("无界队列 + 派发前闸门（Slime 正解）", bounded_in_callback=False)


if __name__ == "__main__":
    asyncio.run(main())
