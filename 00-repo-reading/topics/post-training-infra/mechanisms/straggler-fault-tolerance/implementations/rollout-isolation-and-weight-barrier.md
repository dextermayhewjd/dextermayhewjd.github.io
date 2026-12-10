# 切口二 · 推理侧隔离自愈与换权栅栏：怎样防误杀、挡旧权重并跨 Rank 对齐摘除？

[专题导航](../README.md) · [先看机制概览](../straggler-fault-tolerance-mechanism.md) · [上一刀：训练侧慢卡归因](per-rank-straggler-attribution.md) · [PR 锚点](../../../snapshots/2026-12-04/anchors/straggler_fault_tolerance.md)

## 1. 一句话核心矛盾

推理实例 `cell-2` 失联后，控制面必须做到局部止损而不拖垮整场千卡实验；但推理引擎既会在共卡卸载（Offload）与换权时**合法失联**，刚重启的新实例又只手握**初始底模权重（`v0`）**，且多卡权重同步包含分布式栅栏——**探活没防抖会集体误杀、重启立刻接单会污染样本、换权失败单 rank 自己跳过会全员死锁**。

| 设计演进问题 | **Slime `8ec3d9edd9`（首发基线）** | **Miles `c8ccfc541a`（状态机演进）** | **verl `4f35088dd0`（已合入避让对照）** |
| :--- | :--- | :--- | :--- |
| **防 Offload / 换权误杀** | `pause()` 抢 `_check_lock` 等在途探针跑完再卸载 | `ActivenessTracker` 递增 `epoch`，跨代在途探针记 `probe_discarded` 直接丢弃 | —（完整实例级在线 FT `#8856` 仍在 `[OPEN]`） |
| **坏实例摘除与重建时机** | 用 Actor 外预存的 `engine_urls` 先摘 Router、再 `ray.kill` 置 `None` 空槽；等下次换权前统一重拉 | `_MiniFTController` 按 `inference_engine` 池触发 `suspend → resume` 立刻后台重建，旧 `cell-2` 先注销 Router 再销毁 | 新会话选 `min(_inflight_requests)` 避让慢副本；移除实例时清粘性缓存，`_rejecting` 返 `aborted` 重路由 |
| **防旧权重接单（准入栅栏）** | 不在采样中途裸拉空引擎接单，天然避开 | 新实例初始化完跳过注册 Router，卡在 `StatePendingWeights` 等下一轮换权放行 | — |
| **换权中途再挂一台怎么办** | — | Gloo `all_gather_object` 汇总全员 `failed_cell_ids`，按 `workers_hash` 代次锁统一摘除 | — |

---

## 2. Slime 基线源码：三条不可破坏的容错铁律

固定提交：[Slime `8ec3d9edd9`](https://github.com/THUDM/slime/tree/8ec3d9edd9d19ac08e989770dad502f9e3d4db89)。

### 2.1 `pause()` 必须等在途探针收尾，才能卸载显存

[health_monitor.py · L83–96](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/utils/health_monitor.py#L83-L96)：

```python
# slime/utils/health_monitor.py · L83–96
def pause(self, *, timeout=None) -> None:
    """Pause health checking. Called when engines are offloaded."""
    self._pause_event.set()
    # Finish an in-flight check before weights or memory ownership change.
    if not self._check_lock.acquire(timeout=self._check_timeout if timeout is None else timeout):
        raise TimeoutError("Health check did not finish before pause deadline")
    self._check_lock.release()

def resume(self) -> None:
    """Resume health checking. Called when engines are onloaded."""
    self._need_first_wait = True  # 恢复后重新给宽限期，不立刻探活
    self._pause_event.clear()
```

### 2.2 坏实例已死，怎么摘路由？地址必须存在 Actor 外部

如果把地址存在 Ray Actor 内部，引擎进程一崩你就连它的 URL 都问不出来。Slime 在 [engine_group.py · L95 & L106–136](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/backends/sglang_utils/engine_group.py#L95-L136) 把 `engine_urls` 缓存在控制面对象上，摘除时**先注销 Router 路由，再 `ray.kill` 并置 `None` 空槽**（共卡模式还要确认旧 server 真正退出释放显存，否则不交出 GPU 所有权）：

```python
# slime/backends/sglang_utils/engine_group.py · L106–136（裁剪）
def retire_engine(self, engine_id, *, timeout):
    first = engine_id * self.nodes_per_engine
    if self.worker_type != "encoder":
        unregister_worker(router_url, self.engine_urls[first], timeout=timeout)  # 先摘路由
    engines = self.all_engines[first : first + self.nodes_per_engine]
    shutdowns = [engine.shutdown.remote() for engine in engines if engine is not None]
    try:
        if shutdowns:
            ray.wait(shutdowns, num_returns=len(shutdowns), timeout=timeout)     # 共卡时额外确认退出
    finally:
        for engine in engines:
            if engine is not None:
                ray.kill(engine, no_restart=True)
        # 置空槽位，不中途裸拉空权重引擎接单；等下次 update_weights 前统一 recover 重拉灌权
        self.all_engines[first : first + self.nodes_per_engine] = [None] * self.nodes_per_engine
```

---

## 3. Miles 演进源码：异步代次防抖、六态机准入栅栏与换权跨 Rank 共识

固定提交：[Miles `c8ccfc541a`](https://github.com/radixark/miles/tree/c8ccfc541a95695edd2c9863e051357763064baa)。

### 3.1 第一道护栏：`ActiveAndEpoch` 跨代丢弃在途探针（步骤 ③）

Slime 的 `_check_lock` 是同步阻塞等在途探针结束；Miles 在异步事件循环里升级成无锁代次比对（[health_checker.py · L85–101 & L180–211](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/ft_utils/health_checker.py#L85-L211)）。每次 Offload 或换权调用 `bump_active(False)` 时 `epoch + 1`，探针返回时核对 `epoch`——**只要跨代了，不管成败一律 `probe_discarded` 丢弃**：

```python
# miles/utils/ft_utils/health_checker.py · L90–101 & L203–210
class ActivenessTracker:
    def bump_active(self, active: bool) -> None:
        if active == self._state.active:
            return
        self._state = ActiveAndEpoch(active=active, epoch=self._state.epoch + 1)

# SimpleHealthChecker._loop
if active:
    success = await self._run_probe()
    active_and_epoch_now = self._get_activeness()
    if not active_and_epoch_now.active or active_and_epoch_now.epoch != active_and_epoch.epoch:
        log_structured(logger.info, tag="ft", op="health", phase="probe_discarded", name=self._name)
    else:
        self._publish_result(success=success)
```

### 3.2 第二道护栏：按 Pool 隔离与 `StatePendingWeights` 准入栅栏（步骤 ④–⑤）

- **按 Pool 精确止损（`#3561`）**：API Server 注册容错处理器时显式限定 `category=POOL_CATEGORY_INFERENCE_ENGINE`（[api_server/server.py · L71–85](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/ft_utils/api_server/server.py#L71-L85)），避免误挂起 Router、独立评测池或训练池。
- **准入栅栏**：`_MiniFTController` 对不健康的 `cell-2` 发起 `suspend → resume` 触发底层重建出带新 `workers_hash` 的 `cell-2'`。初始化探针通过后，只要是需要同步权重的在线模型（`serve_without_weight_update == False`），[server_cell.py · L232–248 & L268–272](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/server_cell.py#L232-L272) **跳过 `_register_with_router`，把实例停在 `StatePendingWeights`**：

```python
# miles/ray/rollout/server_cell.py · L232, L241–247 & L268–271
serve_without_weight_update: bool = not self.meta.update_weights or self.args.debug_rollout_only
...
if serve_without_weight_update:
    await self._register_with_router(addr_info=addr_info)

self._change_state("mark_pending_weights", StateInitializing, StatePendingWeights(addr_info=addr_info))

if serve_without_weight_update:
    self._mark_serving()

# 直到下一轮换权成功收齐最新权重，才真正挂回 Router 接单：
async def mark_weights_ready(self) -> None:
    assert isinstance(self._state, StatePendingWeights), f"{self._state=}"
    await self._register_with_router(addr_info=self._state.addr_info)
    self._mark_serving()
```

看三处主文省略的源码细节（[server_cell.py · L230–266](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/server_cell.py#L230-L266)）：
1. **单启动探针在飞**：`_probe_startup_health` 通过 `self._startup_probe` 保证同一时刻只允许一个 `/health_generate` 启动探针在飞，避免重复打爆正在启动的引擎；
2. **共卡显存恢复**：在 `needs_offload` 场景下进入态迁移前需先调 `resume_memory_occupation(tags=[GPU_MEMORY_TYPE_WEIGHTS])` 恢复权重显存槽位；
3. **冻结模型也瞬时经过 `StatePendingWeights`**：`serve_without_weight_update=True` 时代码会先 `_register_with_router`，再切到 `StatePendingWeights` 后紧接着调 `_mark_serving()` 进入 `StateServing`，保持状态机转移路径统一。

### 3.3 第三道护栏：换权中途跨全训练 Rank 对齐坏实例 + `workers_hash` 代次锁（步骤 ⑥）

`v11` 换权期间，哪怕只有 1 个训练 rank 给 `cell-3` 传权重超时，也不能单卡私自跳过——必须全体训练 rank 经 Gloo `all_gather_object` 取并集统一标错（[updater.py · L240–251](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/backends/training_utils/weight_update/updater.py#L240-L251)）；随后控制面在 `end_update_weights` 里按换权前拍下的 `snapshot_cell_id_to_hashes` 核对代次，**一边摘除失败的 `cell-3`，一边放行等在栅栏外的 `cell-2'`**（[inference_controller.py · L275–285](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/inference_controller.py#L275-L285)）：

```python
# 1) 全体训练 rank 对齐坏实例并集（updater.py · L240–251）
def _mark_cells_errored_on_any_rank(cell_updaters: Sequence[_RolloutCellUpdater]) -> set[str]:
    group = get_gloo_group()
    errored_cell_ids_per_rank: list[list[str] | None] = [None] * dist.get_world_size(group=group)
    dist.all_gather_object(errored_cell_ids_per_rank, [u.cell_id for u in cell_updaters if u.is_errored], group=group)
    errored_cell_ids = {cell_id for cell_ids in errored_cell_ids_per_rank for cell_id in cell_ids}
    for cell_updater in cell_updaters:
        if cell_updater.cell_id in errored_cell_ids and not cell_updater.is_errored:
            cell_updater.mark_errored(RuntimeError(f"another trainer rank failed to update cell {cell_updater.cell_id}"))
    return errored_cell_ids

# 2) 控制面按 workers_hash 代次锁结算（inference_controller.py · L275–283）
cells = [
    (cell_id, cell)
    for srv in self.servers.values()
    for cell_id, cell in srv.all_server_cells.items()
    if cell_id in snapshot_cell_id_to_hashes and snapshot_cell_id_to_hashes[cell_id] == cell.meta.workers_hash
]
failed_cells, updated_cells = partition(cells, lambda kv: kv[0] not in failed_cell_ids)
await asyncio.gather(*[cell.mark_errored() for _, cell in failed_cells])
await asyncio.gather(*[cell.mark_weights_ready() for _, cell in updated_cells if cell.is_pending_weights])
```

看 `workers_hash` 代次锁的用意：如果换权期间某台坏实例已经被后台并发重拉成了一台新实例，它的 `workers_hash` 与换权前拍的快照不同，过滤条件会自动跳过它，**绝不会把刚换好的新机器错标成上一轮的 `StateErrored`**。

---

## 4. verl 路由避让对照 & Miles `#2497` 架构反证

### 4.1 verl：最少在途（least-inflight）动态避让与失效粘性清理

固定提交：[verl `4f35088dd0`](https://github.com/verl-project/verl/tree/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e)。在完整实例级在线替换（`#8856`）合入前，`verl` 主线通过路由层减震降低慢副本影响（[router.py · L180–204](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/router.py#L180-L204)）：

```python
# verl/workers/rollout/router.py · L180–204（裁剪）
if request_id in self._request_id_to_server:
    server_id = self._request_id_to_server[request_id]
    if server_id in self._inflight_requests:       # 仍在活跃池 -> 复用粘性路由
        self._inflight_requests[server_id] += 1
        return server_id, self._servers[server_id]
    del self._request_id_to_server[request_id]     # 已被移出活跃池 -> 清掉陈旧绑定重选

min_count = min(self._inflight_requests.values())  # 选当前在途请求最少的副本，自动绕开变慢实例
candidates = [sid for sid, count in self._inflight_requests.items() if count == min_count]
server_id = random.choice(candidates)
```

配合下线副本在 `self._rejecting` 时返回 `stop_reason="aborted"`（[vllm_async_server.py · L1381–1390](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/vllm/vllm_async_server.py#L1381-L1390)），通知客户端立刻重路由。

### 4.2 Miles `#2497` 架构反证：不是所有池都该套在线自愈

`miles` 早期曾给独立评测池 `EvalFleet` 也挂上同一套在线容错状态机，后在 [#2497](https://github.com/radixark/miles/pull/2497) 主动撤除——旁路评测并不阻塞训练主循环，引擎失活时直接按 `#14 自动化评估` 的 `_pin_fleet` 探针失败记一笔 `eval/skipped_unhealthy` 即可，强套在线自愈状态机反而引入跨版本 pin 竞态。
