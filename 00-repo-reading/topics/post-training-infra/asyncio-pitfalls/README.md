# Python `asyncio` 实战避坑实验室（从 RL Infra 源码提炼）

[← 返回 Post-Training Infra 导航页](../README.md) · [阅读清单](../current-reading-list.md) · [系统设计推演笔记](../system-design-notes.md)

> **定位说明**：本目录不是从零讲语法的教科书（系统课程见 [Python 异步与并发课程规划](../../../../python-async-reference/curriculum.md)），而是专门收拢在精读 `verl`、`Slime`、`Miles`、`Harbor`、`AReaL` 源码时**反复撞见的 4 类高危 `asyncio` 真实工程坑**。每条坑都配有 **1 份零依赖本地可跑脚本**，直接运行就能亲眼看到**先翻车 → 加 2 行修好变绿**。

---

## 一、核心心法：把「电影脑」切成「剪刀切块脑」

写异步最容易头晕的原因，是试图在脑子里同时模拟两个协程在每毫秒来回横跳。大厂工程师用的是更机械的 **剪刀切块法**：

1. **所有协程都在同一条单线程里轮流跑**（不是多线程抢 CPU），没有操作系统级线程切换。
2. **拿剪刀在每个 `await` 处把函数剪断**：
   - 两道 `await` 之间**不含 `await` 的同步代码块 = 绝对原子的铁板**（执行完前谁也插不进来）；
   - **全天下唯一可能出并发事故的位置，只有每个 `await` 那一道“剪刀缝”**。
3. **只盯着每道剪刀缝机械问 2 个问题**：
   - *缝里如果别的协程改了共享状态（如突然关门换权、淘汰队列），我醒来接着跑会出事吗？*
   - *缝里如果外层突然砸来一个 `CancelledError`，我前面占的计数、锁或远端沙箱会漏吗？*

### 通用最小实现模板：分布式后端「关门 → 排空 → 清场」（Gate → Drain → Teardown）

工作协程与管理协程在同进程单线程里共享同一块内存上的 `closed` 与 `in_flight`——`verl` 换权暂停、K8s Pod 优雅停机（`SIGTERM`）、数据库连接池关闭、坏推理机摘除全都是这同一套骨架：

```python
async def worker():
    if self.closed:                 # 关门检查：新请求挡在门外（挂起或拒单）
        return reject_or_wait()
    self.in_flight += 1             # ★ 绝不插 await！原子登记“我在途/门缝里”
    try:
        await do_handoff_or_work()  # 跨 await 的异步交接或业务执行
    finally:                        # ★ 无论成功、抛错还是被取消，必归还计数
        self.in_flight -= 1

async def shutdown_or_pause():
    self.closed = True              # 第 1 步【关门 Gate】：封口，确保 in_flight 只减不增
    while self.in_flight > 0:       # 第 2 步【排空 Drain】：等关门前已入缝的任务全部落定
        await asyncio.sleep(0.01)   # （生产中常配 Event/Condition + 超时上限）
    await teardown_or_pause()       # 第 3 步【清场 Teardown】：0 新进 + 0 在途，安全清场
```

### 写/审 `asyncio` 代码的 4 条机械检查单
1. **检查与占位同铁板**：`if not closed` 到 `in_flight += 1` 之间绝不插 `await`。
2. **占坑必配 `try/finally`（远程清理套 `shield`）**：计数/锁/沙箱必在 `finally` 归还，异步远端清理套 `asyncio.shield`（注意 `CancelledError` 继承自 `BaseException`，`except Exception` 抓不住）。
3. **事件循环零阻塞**：同步回调/主线程绝不做阻塞 `put()` 或大对象序列化（改无界队列 + 前置闸门，或扔 `asyncio.to_thread`）。
4. **条件等待必用 `while` + 全路径唤醒**：`Condition.wait()` 必写 `while`，凡让条件变宽松的路径（正常消费 + 淘汰旧样本 + 关闭停机）全部 `notify_all()`。

---

## 二、4 大真实 RL Infra 异步坑（均可在本地直接 `python3` 运行验证）

- **坑 1 · `await` 剪刀缝撕开竞态（源自 [#4 verl 准入闸门](../mechanisms/server-mode-rollout/server-mode-rollout-mechanism.md#L197-L252)）**
  - **死因**：查完“大门没关”后去 `await engine.add_request()`，在 `await` 缝里换权协程切进来直接关门并喊 `pause_generation()`，1ms 后在途请求才落地引擎，完美躲过暂停。
  - **正解**：**关门 + 门缝计数排空**——查门通过后**不插 `await` 原子 `_admitting += 1`**，`add_request()` 返回立刻 `-1`；换权方先关门再 `while _admitting > 0` 等门缝清零。
  - **运行验证**：`python3 00-repo-reading/topics/post-training-infra/asyncio-pitfalls/01_await_race_gate.py`

- **坑 2 · 同步回调 / 事件循环线程里做阻塞操作（源自 [#8 Slime 无界队列](../mechanisms/transfer-queue/transfer-queue-mechanism.md#L13-L36)）**
  - **死因**：在跑在事件循环主线程里的同步 `done_callback`（没有 `await`）中，对满仓的有界同步 `queue.Queue` 做阻塞 `put()`（或在循环里直接同步序列化几百 MB 大对象），会卡死**整条事件循环线程**，连别的在途 HTTP 任务全员冻死。
  - **正解**：回调入队改用**无界队列**、把反压前移到发题前的 `qsize()` 闸门；大块同步序列化/IO 交给 `await asyncio.to_thread(...)`。
  - **运行验证**：`python3 00-repo-reading/topics/post-training-infra/asyncio-pitfalls/02_sync_callback_freeze.py`

- **坑 3 · `asyncio.Condition` 漏唤醒双边死锁（源自 [#8 Miles DataBuffer](../mechanisms/transfer-queue/transfer-queue-mechanism.md#L38-L77)）**
  - **死因**：仓库满仓时生产者睡在 `await cond.wait()`；消费者进来淘汰了一批过期旧样本（腾出空位，但剩余数量仍不够凑满整批），如果淘汰后忘了 `notify_all()` 就自己也去 `await cond.wait()`，两边同时睡死永久死锁。
  - **正解**：`wait()` 永远配 **`while`**（防虚假唤醒/空位被抢）；**凡是让条件变宽松的路径（正常取批 + 淘汰旧样本 + 关闭）都必须立刻 `notify_all()`**。
  - **运行验证**：`python3 00-repo-reading/topics/post-training-infra/asyncio-pitfalls/03_condition_drop_deadlock.py`

- **坑 4 · `CancelledError` 吞异常 & `finally` 清理被二次取消腰斩（源自 [#5 沙箱编排](../mechanisms/sandbox-orchestration-governance/sandbox-orchestration-governance-mechanism.md) & [#4 AReaL](../mechanisms/server-mode-rollout/server-mode-rollout-mechanism.md)）**
  - **死因**：Python 3.8+ 中 `CancelledError` 继承自 `BaseException`（普通 `except Exception` 抓不住）；更隐蔽的是任务取消后进入 `finally: await destroy_sandbox()`，若清理过程中再遭二次取消，远端删箱半路腰斩，集群留下一堆孤儿容器。
  - **正解**：清理资源放进 `finally`；关键异步收尾用 **`asyncio.shield(...)`** 护住底层清理任务不被二次取消掐断（并如实向上重抛 `CancelledError`）。
  - **运行验证**：`python3 00-repo-reading/topics/post-training-infra/asyncio-pitfalls/04_cancel_shield_cleanup.py`

---

## 三、面试高频手写母题（25 行记牢：限并发 + 单任务超时 + 取消不漏资源）

```python
import asyncio

async def run_batch(items, max_concurrency=8, timeout=10.0):
    sem = asyncio.Semaphore(max_concurrency)

    async def run_one(item):
        async with sem:                          # ① 并发上限闸门
            sb = None
            try:
                sb = await create_sandbox(item)  # 若入账前失败，由 create_sandbox 内部回滚
                return await asyncio.wait_for(exec_task(sb, item), timeout=timeout)  # ② 单任务超时
            except asyncio.TimeoutError:
                return {"item": item, "status": "timeout"}
            finally:
                if sb is not None:               # ③ 无论成功/超时/外层取消，必清远端资源
                    cleanup = asyncio.create_task(destroy_sandbox(sb))
                    try:
                        await asyncio.shield(cleanup)  # 防二次取消腰斩清理
                    except asyncio.CancelledError:
                        raise

    return await asyncio.gather(*(run_one(x) for x in items), return_exceptions=True)
```

> **如何扩展本目录**：后续在读 `#6 Staleness`、`#7 中断续跑`、`#17 崩溃恢复` 或写实战代码时，每再遇到一个新的异步真坑，直接按 `05_*.py` 顺序往本目录追加并在上面补一条索引即可。
