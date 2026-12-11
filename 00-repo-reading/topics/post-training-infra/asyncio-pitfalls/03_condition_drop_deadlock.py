"""坑 3：asyncio.Condition 满仓淘汰旧样本后漏调 notify_all()，导致生产/消费双边永久死锁
（源自 Miles fully_async_data_buffer.py）。

直接运行：
    python3 00-repo-reading/topics/post-training-infra/asyncio-pitfalls/03_condition_drop_deadlock.py
"""

import asyncio


class MiniDataBuffer:
    def __init__(self, *, capacity: int, notify_on_drop: bool):
        self.capacity = capacity
        self.notify_on_drop = notify_on_drop
        self.cond = asyncio.Condition()
        # 初始塞满 4 组，其中前 2 组是过期旧样本（version=1），后 2 组是新样本（version=5）
        self.buf: list[tuple[str, int]] = [("g1", 1), ("g2", 1), ("g3", 5), ("g4", 5)]

    async def put(self, item: tuple[str, int]) -> None:
        async with self.cond:
            while len(self.buf) >= self.capacity:
                await self.cond.wait()  # 满仓！交锁挂起，等消费端喊醒
            self.buf.append(item)
            self.cond.notify_all()  # 放入新组后，唤醒等凑满的消费端

    async def get(self, *, num_groups: int, min_version: int) -> list[tuple[str, int]]:
        async with self.cond:
            while True:
                # 先淘汰过期旧样本
                kept = [x for x in self.buf if x[1] >= min_version]
                if len(kept) != len(self.buf):
                    self.buf = kept
                    if self.notify_on_drop:
                        # ★ 修复关键：哪怕剩 2 组还不够凑满 4 组，腾出空位必须立刻唤醒生产者！
                        self.cond.notify_all()

                if len(self.buf) >= num_groups:
                    break
                await self.cond.wait()  # 还不够 4 组，消费端自己也交锁睡着

            batch = self.buf[:num_groups]
            del self.buf[:num_groups]
            self.cond.notify_all()
            return batch


async def run_case(title: str, *, notify_on_drop: bool) -> None:
    db = MiniDataBuffer(capacity=4, notify_on_drop=notify_on_drop)

    async def producer() -> None:
        await db.put(("g5", 5))
        await db.put(("g6", 5))

    async def consumer() -> list[tuple[str, int]]:
        await asyncio.sleep(0.02)  # 让生产者先撞上满仓睡进 wait()
        return await db.get(num_groups=4, min_version=5)

    try:
        _, batch = await asyncio.wait_for(asyncio.gather(producer(), consumer()), timeout=0.35)
        print(f"[{title}] ✅ 通过！淘汰后唤醒补货，顺利凑齐 {len(batch)} 组: {[x[0] for x in batch]}")
    except asyncio.TimeoutError:
        print(
            f"[{title}] 💥 翻车！双边永久死锁：淘汰 2 组后剩 {len(db.buf)} 组，"
            f"生产者在等唤醒、消费者在等凑满 4 组！"
        )


async def main() -> None:
    await run_case("淘汰旧样本漏调 notify_all（复现死锁）", notify_on_drop=False)
    await run_case("淘汰与取批双路 notify_all（Miles 正解）", notify_on_drop=True)


if __name__ == "__main__":
    asyncio.run(main())
