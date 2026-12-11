"""坑 1：await 剪刀缝撕开的“关门-入队”竞态（源自 verl vllm_async_server.py）。

直接运行：
    python3 00-repo-reading/topics/post-training-infra/asyncio-pitfalls/01_await_race_gate.py
"""

import asyncio


class FakeInferenceServer:
    def __init__(self, *, use_admitting_counter: bool):
        self.use_admitting_counter = use_admitting_counter
        self.submission_paused = False
        self.admitting = 0
        self.engine_paused = False
        self.engine_queue: list[str] = []
        self.snuck_in_after_pause: list[str] = []

    async def _engine_add_request(self, req_id: str) -> None:
        # 模拟跨进程 IPC 发往 vLLM EngineCore 的耗时：这个 await 就是“门缝”！
        await asyncio.sleep(0.05)
        if self.engine_paused:
            self.snuck_in_after_pause.append(req_id)
        self.engine_queue.append(req_id)

    async def handle_request(self, req_id: str) -> None:
        if self.submission_paused:
            return

        # 关键铁律：从检查 submission_paused 到 admitting += 1 之间绝不插 await（原子执行！）
        if self.use_admitting_counter:
            self.admitting += 1

        try:
            await self._engine_add_request(req_id)
        finally:
            # add_request 一返回（已进引擎有序队列）立刻 -1，绝不等吐出第 1 个 token
            if self.use_admitting_counter:
                self.admitting -= 1

    async def pause_for_weight_sync(self) -> None:
        # 1. 先关走廊大门，拦住所有新请求
        self.submission_paused = True

        # 2. 修复版：必须等门缝里已经过闸门但还没进引擎的请求全部落地
        if self.use_admitting_counter:
            while self.admitting > 0:
                await asyncio.sleep(0.01)

        # 3. 此时才安全清场、暂停引擎
        self.engine_paused = True
        self.engine_queue.clear()


async def run_case(title: str, *, use_admitting_counter: bool) -> None:
    srv = FakeInferenceServer(use_admitting_counter=use_admitting_counter)
    req_task = asyncio.create_task(srv.handle_request("req-A"))

    # 等 10ms：req-A 已经通过走廊检查，正卡在 await _engine_add_request 的门缝里
    await asyncio.sleep(0.01)
    sync_task = asyncio.create_task(srv.pause_for_weight_sync())

    await asyncio.gather(req_task, sync_task)
    if srv.snuck_in_after_pause:
        print(f"[{title}] 💥 翻车！暂停清场后仍有请求偷溜进引擎: {srv.snuck_in_after_pause}")
    else:
        print(f"[{title}] ✅ 通过！门缝排空后再暂停，偷溜请求 = {srv.snuck_in_after_pause}")


async def main() -> None:
    await run_case("无 _admitting 计数（复现竞态）", use_admitting_counter=False)
    await run_case("有 _admitting 门缝锁（verl 正解）", use_admitting_counter=True)


if __name__ == "__main__":
    asyncio.run(main())
