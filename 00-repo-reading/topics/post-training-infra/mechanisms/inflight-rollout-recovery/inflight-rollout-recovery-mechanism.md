# In-Flight Rollout 恢复 · Worker 或作业中途意外崩溃，磁盘留下了什么，重启从哪一级安全恢复？

[专题导航](README.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/inflight_rollout_recovery.md) · [检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md) · [阅读记录](flow.md) · [阅读清单 #17](../../current-reading-list.md#reading-17)

## 0. 机制简单介绍

沿用 [#7 长尾中断续跑](../../current-reading-list.md#reading-7) 的同一道修代码任务 `task-42`：策略 `v7` 下它刚跑完第 1 轮工具调用，在沙箱里改写了 `solution.py`；现在正处于**第 2 轮长推理（已吐出 `600/2048` 枚 token）或第 2 次工具调用途中**。在 `#7` 里，调度器是**计划内主动暂停**——Worker 进程与临时沙箱都还活着，`solution.py` 的改动和半截 token 都在内存里；而在本篇 `#17` 里，**Worker、推理实例或整作业突然 OOM / 掉机崩溃，内存态与未拍快照的临时容器瞬间清零**。此时必须先看清两件事：**崩溃瞬间磁盘上究竟留下了哪几层一致边界**，以及**为什么撞上危险窗时绝不能盲目接着跑半截调用**。

### 先看两件事：崩溃后磁盘上有什么，盲目续跑会坏在哪里？

#### 图一 · `#7` 主动暂停 vs `#17` 意外崩溃：内存灭失后，只剩越过磁盘原子提交线的三层快照

```text
task-42（策略 v7）：Turn 1 已改写 solution.py ──► Turn 2 正在解码第 600/2048 枚 token（或刚发出第 2 次工具请求）
  │
  ├─ [#7 计划内主动暂停]  进程与沙箱仍存活：引擎排空在途请求，内存直接保留 token 前缀，原沙箱保留 solution.py
  │
  └─ [#17 意外崩溃退出]   进程 RAM、vLLM 显存槽位、未拍快照的临时容器瞬间灭失！重启只能凭磁盘上已封口的 3 层边界恢复：
       ├─ 边界 A（批级联合提交线）：committed_{id}.json + 重放 pin ──► 保住已送 Trainer 但尚未随模型落盘的整批样本
       ├─ 边界 B（轮次/沙箱快照线）：gym_checkpoint.json / .restore ──► 保住已停靠在 Turn 1 边界的对话与沙箱文件状态
       └─ 边界 C（在途前缀切分块）：GenerationCutRow 分块落盘 ──► 保住 Turn 2 最近一次切分点的 token + topk + MoE 路由
```

凡是崩溃瞬间还没越过对应原子提交（`commit` / `os.replace`）线的半截内存数据，恢复时一律视为**从未发生或状态污染**，必须向后退回最近一层封口边界。

#### 图二 · 崩溃撞上两个危险窗：为什么半截工具调用与裸 token 前缀绝不能盲目续跑？

```text
Worker / 实例在 Turn 2 中途突然崩溃
  │
  ├─ 危险窗 A（工具侧 · 已改外部状态、回包尚未登记进快照）：
  │    Turn 2 工具已向环境发出写文件/库请求并生效，但 Worker 在收到回包并写入 commit 前崩溃
  │    ──► 盲目续跑这半步 = 同一非幂等工具被执行两次，或模型历史缺回包、与脏沙箱真实状态分裂
  │    ──► 正解：仅在 prepare 安全边界停稳的实例进 instances；未停靠一律归入 restarts（或回滚原始输入）换新环境重跑，并递增 attempt/epoch 隔离旧实例
  │
  └─ 危险窗 B（模型侧 · 只把已吐出的 600 枚裸 token 拼回 prompt 续写剩余 1448 枚）：
       恢复后前缀成了新请求的 prompt ─► vLLM 只在输出侧匹配 stop/bad_words、带 seed 会重置随机流，且丢了 top-k/MoE 路由，还会把 600 枚生成错记进 prompt_tokens
       ──► 正解：命中 stop / 多 token bad_words / seed 时自动 mark_uncuttable 降级回上一 turn；可切分时连带拼接 top-k 与路由张量，并把 600 枚从 prompt_tokens 拨回 completion_tokens
```

#### 图三 · 三个框架各在哪一层？

下面把本篇核对的三个框架放在同一张表里，先分清**崩溃保住的最细粒度、工具危险窗靠什么兜底、旧实例脏写入靠什么隔离**。后文 `§1–§3` 依次展开。

```text
               ① 持久化边界与恢复粒度              ② 工具副作用与未封口状态处理          ③ 代际隔离与账本闭环
               ──────────────────────────────     ─────────────────────────────────    ───────────────────────────────────
Slime          批级联合清单 committed_{id}.json   Trainer 单挂：ServingCluster 存活直   checkpoint_committed 最后才释放旧批次 pin；
（联合提交 +    + Straw 队列快照；整作业崩溃回退    接重放已采批次；整作业崩：rewind 剥   reset_journal 原子换空 WAL 递增 epoch +
 Straw 回滚）  到未成批任务的原始 prompt 输入      离全部半截生成态，还原原始输入重采     _retired_readers 拒收旧 reader 迟到提交

NeMo-RL        prompt_group → sibling → turn      Gym prepare 停靠边界才入 instances；  恢复安装 attempt+1，跨 Actor 任一失败即
（四级标尺 +    → prefix 四级恢复标尺；周期落盘     未停靠或 restart_only 强制归 restarts _discard_restore 全员废除；前缀拼齐 topk/
 前缀恢复）     gym_checkpoint.json 与前缀分块      从头重开；不可切采样自动降级回 turn    MoE 路由并回拨 completion_tokens 账本

Prime-RL       Orchestrator fork 写 open_work     _save_and_write 冻结沙箱 VM 导出      孤儿 VM 快照即时 PrimeBackend.discard；
（VM 快照轻注） + 环境侧 <episode_id>.restore      .restore 保住 Turn 1 的 solution.py； progress.pt 最后原子落盘作完成标志
                                                  写快照失败自动退化为 restart 从头跑
```

> **注（`verl` 的真实边界）**：`verl`（`4f35088dd0`）在总表中本项为 `—`（早期提案 [#4872](https://github.com/verl-project/verl/pull/4872) 已 `CLOSED` 未合入）——它目前只保存训练侧模型/优化器 checkpoint（另有 `#13` 的调试期 `RolloutTqSkip` 离线缓存），不持久化崩溃前的多轮环境快照或解码半途前缀，进程重启后未落定的在途轨迹一律丢弃重采。

---

## 1. Slime · 联合提交栅栏与 Straw 原地回滚：Trainer 单挂怎样免重采，整作业崩溃怎样干净回退？

接着图三第一行。在异步或队列解耦架构下，崩溃先分两种爆炸半径：**只是训练侧（Trainer）崩了而推理/队列侧还活着**，还是**整个作业连队列一起挂了**。`Slime` 用一套联合提交栅栏和 Straw `QueueController.rewind()` 分别兜住这两种现场。[Slime 8ec3d9edd9](https://github.com/THUDM/slime/tree/8ec3d9edd9d19ac08e989770dad502f9e3d4db89)

**图四 · Slime 联合提交栅栏与两类崩溃恢复路径（步骤 ①–⑥）**

```text
[周期保存边界 rollout_id]
Trainer (actor / critic)                 Driver (checkpoint.py)                  RolloutManager / Straw QueueController
   │                                               │                                                │
   │◄─ ① save_model(force_sync=True) ──────────────┤ 强制等异步权重/优化器/RNG 全部刷盘               │
   │                                               ├── ② rollout_manager.save.remote(id) ──────────►│ 落盘 queue_state_{id}.json
   │                                               │                                                │ 与 builder_state_{id}.json
   │                                               ├─ ③ commit_checkpoint 逐文件 fsync + 算 SHA-256  │
   │                                               │    写出 rollout/committed_{id}.json 联合清单    │
   │                                               ├── ④ 最后调 checkpoint_committed.remote(id) ───►│ release_batches(through=id)
   │                                               │                                                │ 此时才解除 <=id 的重放批次 pin
═══╪═══════════════════════════════════════════════╪════════════════════════════════════════════════╪═══════════════════════════════
   ├─ ⑤ [故障分支 A：仅 Trainer 在 id+1 崩溃，ServingCluster 存活]                                    │
   │    新 Trainer 从 committed_{id}.json 恢复权重 ◄── RolloutManager 仍 pin 着 id+1 的 ReplayBatch（raw+converted），直接重放免重跑 task-42
   │
   └─ ⑥ [故障分支 B：整作业崩溃，从 committed_{id}.json 冷启动]
        QueueController.rewind() 读出快照内未成批任务的原始输入（剥离全部半截生成态）──► reset_journal 递增 WAL epoch ──► discard_future 删 >id 残留索引
```

按编号盯住两处决定数据不丢不脏的硬顺序：

1. **步骤 ①–④ 的重放释放栅栏绝不能提前。** 一批包含 `task-42` 的样本哪怕已经被 Trainer 领走算完了梯度，只要还没走完步骤 ① 同步模型写盘和步骤 ③ 带 SHA-256 的 `committed_{rollout_id}.json` 联合清单，步骤 ④ 的 `checkpoint_committed` 就不会触发。一旦中途崩溃，旧边界和 `RolloutManager` 里通过 `store.retain("trainer-recovery:...")` 钉住的 `ReplayBatch` 原封不动，Trainer 重启后无需重新采样或重跑奖励钩子即可重放。[checkpoint.py · L51–73](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/data/checkpoint.py#L51-L73) · [training_recovery.py · L431–455](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/ray/training_recovery.py#L431-L455)

```python
# slime/data/checkpoint.py · L54–72
force_sync = straw_checkpoint or recoverable or args.release_train or rollout_id == args.num_rollout - 1
...
if actor_trains:
    actor_model.save_model(rollout_id, force_sync=force_sync)
...
ray.get(rollout_manager.save.remote(rollout_id))
if straw_checkpoint:
    weight_version = ray.get(rollout_manager.get_weight_version.remote())
    commit_checkpoint(args, rollout_id, model_args=model_args, weight_version=weight_version)
if actor_trains and recoverable:
    # Notify recovery last. Any model, rollout, or joint-commit failure above
    # must leave the previous boundary and its replay batches intact.
    ray.get(rollout_manager.checkpoint_committed.remote(rollout_id))
```

2. **步骤 ⑥ 整作业回滚为什么规定“半截生成输出一律不留”，还要换空 WAL 并拉黑旧 reader？** 因为 Straw 队列只持久化任务分发账本，不持有外部沙箱快照：整作业崩掉时，未成批的 `task-42` 可能正停在任意半截工具步。`QueueController.rewind()` 先校验快照创建时 `inflight == False`，再调 `regeneration_groups` / `fresh_samples` 只提取原始 `prompt` 与固定 ID、彻底剥离已生成字段；随后 `reset_journal` 用原子 `os.replace` 安装空 WAL 重新打开协调器，**生成新 `epoch` 一次性废除旧租约**，配合 `recover_reader_results` 先把死掉的 `reader_id` 加入 `self._retired_readers` 再回收结果，彻底堵死旧 Worker 迟到 RPC 污染新队列。[queue_data_source.py · L306–340 & L591–615](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/data/queue_data_source.py#L306-L340) · [rewind.py · L28–114](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/data/rewind.py#L28-L114)

```python
# slime/data/queue_data_source.py · L306–316 & L595–598
if pending.get("inflight", True):
    raise ValueError("Checkpoint has unfinished generation tasks")
...
# Read inputs before resetting the journal; no generated outputs survive.
groups = [value["input_ref"].load() for value in pending["tasks"]]
...
groups = regeneration_groups(groups, producer, cursor, shuffle=self.args.rollout_shuffle)

# recover_reader_results 内部：先立隔离栅栏，再回收已接受回执
self._retired_readers.add(reader_id)
accepted = self.queue.retire_worker(reader_id)
```

**失败与降级出口：按图四的步骤编号核对重放池与队列状态**

| 步骤 | 触发场景 | 协调器 / 队列动作 | 数据与恢复结果 |
| :--- | :--- | :--- | :--- |
| ①–③ | 模型异步写盘抛错、缺少优化器/RNG 文件，或落盘中途进程被杀未写出 `committed_{id}.json` | `_select_checkpoint` 忽略无 `committed_*.json` 的残缺目录，回退到更早的已提交步 | 步骤 ④ 未执行，上一版重放批次 pin 完整保留，绝不读到半截权重 |
| ③ | 重启校验 `_read_checkpoint` 发现 `queue_state` 或 `builder_state` 字节大小 / SHA-256 不匹配 | `allow_missing_rollout=True` 下标记 `rollout_valid=False`，将恢复计划降级为 `mode="empty"` | 模型照常从该步加载，队列降级为空队列并按 `global_dataset_state_dict` 游标续读 |
| ⑤ | 仅 Trainer 或 `RolloutManager` 刚交接完批次、尚未写本地恢复日志就崩溃 | 重启后 `reconcile_checkpoint` 与 `reconcile_collection` 向存活 `QueueController` 核对已接受回执 | 找回传输途中的 `raw` / `converted` 批次引用，不丢样本也不重复采样 |
| ⑥ | 整作业崩溃回滚到 `step`，但磁盘上残留了崩溃前写出的 `step+1` 队列快照或调试索引 | `rewind()` 末尾调用 `discard_future(args, store, ckpt_step)` 释放存储 owner 并 `unlink` 超前标记 | 防止恢复后推进到 `step+1` 时撞上旧 `committed_{step+1}.json` 不可变冲突 |

---

## 2. NeMo-RL（上）· Gym 多轮快照协调：工具副作用危险窗怎样靠 `prepare → commit → restore` 守住？

`Slime` 整作业崩溃时会把未成批的 `task-42` 退回原始 prompt 重跑；但如果 `task-42` 是一个要跑十几轮编译测试的重型软件工程任务，每次崩溃都把第 1 轮已跑完的 `solution.py` 归零就太贵了。`NeMo-RL` 通过 `GymCheckpointCoordinator` 驱动分布在多个 Ray Actor 上的独立 Gym 环境做**轮次级（Turn-Level）一致快照**，正面解决“工具正在改外部状态时怎么拍快照、部分 Actor 恢复失败怎么防脏状态”这两个难题。[NeMo-RL cd0e68a18d](https://github.com/NVIDIA-NeMo/RL/tree/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba)

**图五 · `GymCheckpointCoordinator` 跨 Actor 周期快照与原子恢复（步骤 ①–⑥）**

```text
RL Driver / Coordinator                                        各独立 NeMo-Gym Actor 分片 (instance_0 .. instance_k)
   │                                                                      │
   ├── ① prepare(ckpt_id, deadline_ts) ──────────────────────────────────►│ 等待在途工具步与模型步停靠到轮次安全边界（Park）
   │◄─ ② 汇总各分片停靠结果：                                              │ - task-42 已在 Turn 1 封口停稳 ─► 可导出
   │     - 已停稳可捕获 ─► 归入 instances                                  │ - 某任务正处于 restart_only 服务或未封口 ─► 报入 restarts
   │     - 未能捕获     ─► 归入 restarts（与 instances 严格互斥）           │ - 若超时仍未停齐 ─► 抛 GymCheckpointNotReady 放弃本次快照
   ├── ③ commit(ckpt_id, root, instances, restarts) ─────────────────────►│ 各 Actor 导出停稳状态摘要与 staging_keys
   │     校验拓扑一致后，tmp + os.replace 原子落盘 gym_checkpoint.json     │
═══╪══════════════════════════════════════════════════════════════════════╪═══════════════════════════════════════════════════════
   ├── ④ [崩溃重启] restore(restore_id, root, manifest) ─────────────────►│ 仅恢复 manifest.instances，安装新尝试号 attempt + 1
   │     ├─ ⑤ [任一 Actor 超时或报错抛 GymCheckpointOperationError]        │
   │     │    ──► 立即调 _discard_restore：向全体 Actor 下发 retire_restored(attempt + 1) 并 resume，严禁半恢复残局继续运行
   │     └─ ⑥ [全员恢复成功] instances 从 Turn 2 续跑；manifest.restarts 名单留空不恢复，退回任务起点重开干净环境从 Turn 1 重跑
```

把 `task-42` 代入图五，看它怎样封死工具危险窗：

1. **快照只收“停稳在轮次边界”的样本，且 `instances` 与 `restarts` 严禁重叠。** `prepare` 给足 `prepare_timeout_s`（默认 `300s`）等在途工具步收尾停靠；如果某个环境服务不支持快照（默认 `restart_only`）或无法捕获，它名下的在途样本会被显式记入 `GymCheckpointManifest.restarts`（`__post_init__` 强校验 `set(restarts) & set(instances[id]) == ∅`）。崩溃发生在两次快照之间时，Turn 2 刚发出的半截工具调用根本没进上一份 `gym_checkpoint.json`：有 Turn 1 快照的 `task-42` 精确回退到 Turn 1 干净状态并换用 `attempt + 1`；连 Turn 1 快照都没有或落入 `restarts` 的任务则彻底丢弃旧环境从头重开，绝不在状态不明的半截工具现场原地重试。[gym_checkpoint_coordinator.py · L115–175 & L384–514](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/environments/gym_checkpoint_coordinator.py#L115-L175)

2. **跨 Actor 恢复要么全成、要么全废（`_discard_restore`）。** 单个 Gym 部署能保证自身恢复原子性，但多 Actor 并发 `restore` 时，可能 `instance_0` 已经装好了 `task-42` 的 `attempt + 1`，而 `instance_1` 网络超时或校验失败。由于超时属于结果不确定（远端可能实际已生效），协调器捕获 `GymCheckpointOperationError` 后立即向**全体** Actor 广播 `retire_restored` 废除刚生成的 `next_attempt()`，再重新打开环境，绝不让集群带着一半恢复、一半失联的分裂状态跑下去。[gym_checkpoint_coordinator.py · L567–636](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/environments/gym_checkpoint_coordinator.py#L567-L636)

```python
# nemo_rl/environments/gym_checkpoint_coordinator.py · L168–174 & L605–613
continued = set(restarts) & set(self.instances[instance_id])
if continued:
    raise ValueError(f"Gym checkpoint instance {instance_id!r} both continues and restarts {sorted(continued)!r}")
...
except GymCheckpointOperationError as error:
    # Gym makes one deployment's restore atomic. RL must extend that
    # guarantee across independent Gym actors. Retire replacement
    # attempts on every actor before reopening them...
    await self._discard_restore(restore_id, manifest, error)
    raise
```

<details>
<summary>展开看 Prime-RL 折叠轻对照：外部容器沙箱怎样用 VM 内存快照 `.restore` 保住第 1 轮已改写的 `solution.py`？</summary>

如果 `task-42` 的工具不是跑在进程内字典状态，而是跑在真实隔离容器/微虚拟机里改写了磁盘上的 `solution.py`，光存 Python 对象就不够了。`Prime-RL`（[1d67a81c95](https://github.com/PrimeIntellect-ai/prime-rl/tree/1d67a81c959d197d376b9567b54de4ddc6288ac6)）在两层做了配合：
1. **Orchestrator 零拷贝 `fork` 写盘**：`CheckpointManager.fork_writer`（[ckpt.py · L104–137 & L274–284](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/orchestrator/ckpt.py#L104-L137)）先 `gc.freeze()` 防止引用计数写时复制，再 `os.fork()` 由子进程把未发货样本与在途任务写成 `open_work.pkl`（按 `count_open_work` 拆成已完待发 `in_queue`、有恢复点 `restorable` 与无恢复点 `restart`），最后才原子重命名 `progress.pt`。
2. **环境 Worker 冻结 VM 快照并清孤儿**：`EnvWorker._save_and_write`（[env/worker.py · L381–441](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/env/worker.py#L381-L441)）调用 `save_all(hold=True)` 冻结运行中沙箱 VM（包含第 1 轮已落盘的 `solution.py` 文件系统），写出 `<episode_id>.restore`；若某个 `.restore` 落盘失败，立即将其从 `saved` 剔除退化为重启重跑，同时当场调用 `PrimeBackend.discard(orphans)` 删掉未被任何有效恢复点引用的孤儿 VM 快照防存储泄漏。

</details>

---

## 3. NeMo-RL（下）· 四级恢复标尺与在途前缀续接：第 2 轮刚吐出 600 枚 token 就崩溃怎么接？

有了 `§2` 的 Turn 1 环境快照，假如 `task-42` 在第 2 轮长思考链推理中已经解码了 `600/2048` 枚 token 时推理实例突然崩溃，这 `600` 枚已算出的 token 还能不能保住？`NeMo-RL` 在 `RecoveryTargetLevel` 中定义了从粗到细的**四级恢复标尺**（[rollout_recovery.py · L288–319](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/experience/rollout_recovery.py#L288-L319)）：

- **`prompt_group`（最粗）**：同一道题的一组 GRPO 兄弟样本只要有一条未完成，整组全部作废重采；
- **`sibling`（默认）**：保住同组已封口（`SEALED`）的兄弟样本，仅把崩溃未完的 `task-42` 从 Turn 1 重跑；
- **`turn`**：依赖 `§2` 的 Gym 快照恢复 Turn 1 环境与历史，仅丢弃第 2 轮在途的 `600` 枚 token，重新发起第 2 轮模型调用；
- **`prefix`（最细）**：在 `turn` 基础上，由 `PrefixRecovery` 周期性把 vLLM 正在解码的增量切块（`GenerationCutRow`）落盘；重启后直接带着这 `600` 枚前缀只解码剩余 `2048 - 600 = 1448` 枚后缀。

要把 `600` 枚在途 token 安全接回 vLLM 而不破坏训练分布一致性，源码严守三道关卡：

1. **不可切分采样约束自动降级回 `turn`。** 恢复时，已保存的 `600` 枚前缀是拼进新请求的 `prompt` 喂给 vLLM 的。但 vLLM 的 `stop` 字符串和多 token `bad_words` **只在本次新生成的输出侧匹配**——一旦停止词恰好横跨第 `600` 与第 `601` 枚 token 切分边界就会漏检；而请求级随机种子 `seed`（`SamplingType.RANDOM_SEED`）会在新请求入队时重新初始化生成器、重复抽取前缀用过的随机数。因此 `PrefixRecovery.on_sampling_params` 在请求开始时就调用 `_generation_cut_blockers` 检查这三项：命中任一项即调用 `state.mark_uncuttable(reason)` 放弃切分，崩溃后自动降级回上一 `turn` 边界重采（切分点若恰停在多字节 UTF-8 字符半中间导致尾部解码出 `\ufffd`，`_ends_inside_character` 同样拒绝半字符切分）。[recovery.py · L163–173 & L243–265](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/models/generation/prefix_recovery/recovery.py#L243-L265) · [restore.py · L67–94](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/models/generation/prefix_recovery/restore.py#L67-L94)

```python
# nemo_rl/models/generation/prefix_recovery/recovery.py · L254–259
blockers = _generation_cut_blockers(sampling_params, self._parts.tokenizer)
if not blockers:
    return
reason = f"{', '.join(blockers)} do not carry across a generation cut"
state.mark_uncuttable(reason)
```

2. **连带拼齐采样支撑集与 MoE 路由，并把 `600` 枚前缀从 `prompt_tokens` 拨回 `completion_tokens`。** 训练侧做重要性采样、Score Centering 或 MoE R3 路由重放时，光有 `600` 枚 `token_ids` 无法对齐分布：恢复阶段必须通过 `_join_chunk_sampler_topk` 与 `_join_chunk_routes` 逐块校验长度和摘要，拼出前缀完整的 top-k `(ids, logprobs)` 与专家路由张量（若持久化前缀恰好已达 `finish_reason` 或 `max_tokens`，则用 `_RestoredPrefixTerminal` 直接短路返回，不再进引擎解码）。最后，由于 vLLM 把塞进输入的 `600` 枚恢复前缀算进了 `usage.prompt_tokens`，收尾函数 `_count_restored_prefix_as_completion` 必须原地把这 `600` 枚扣回 `usage.completion_tokens`，并截断 `cached_tokens`，确保跨轮累计 token 账本与未崩溃调用分毫不差。[recovery.py · L134–160](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/models/generation/prefix_recovery/recovery.py#L134-L160) · [restore.py · L121–152](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/models/generation/prefix_recovery/restore.py#L121-L152)

```python
# nemo_rl/models/generation/prefix_recovery/restore.py · L141–149
prompt_tokens = usage.prompt_tokens - restored_token_count
completion_tokens = usage.completion_tokens + restored_token_count
usage.prompt_tokens = prompt_tokens
usage.completion_tokens = completion_tokens
usage.total_tokens = prompt_tokens + completion_tokens
details = getattr(usage, "prompt_tokens_details", None)
if details is not None and details.cached_tokens is not None:
    details.cached_tokens = min(details.cached_tokens, prompt_tokens)
```

| 框架路线 | 崩溃保留的最细状态 | 未确认工具副作用如何处理？ | 旧实例 / 半恢复脏状态如何隔离？ |
| :--- | :--- | :--- | :--- |
| **Slime** | Trainer 单挂保住整批 `ReplayBatch`；整作业崩退回未成批原始 `prompt` | `rewind()` 剥离全部半截生成态，绝不续跑无沙箱快照的残缺轮次 | `reset_journal` 原子换空 WAL 递增 `epoch` + `_retired_readers` 拉黑旧 reader |
| **NeMo-RL** | 四级标尺最细至在途 `prefix`（含 `sampler_topk` + MoE `routed_experts`） | `prepare` 未停稳或 `restart_only` 强制归入 `restarts` 从头重开环境 | 恢复启用 `attempt + 1`；跨 Actor 任一失败调 `_discard_restore` 全员废除新 attempt |
| **Prime-RL** | 已完待发队列 `in_queue` + 冻结沙箱文件系统的 `<episode_id>.restore` | `.restore` 未写成或不可续样本自动归入 `restart` 重跑整条任务 | `progress.pt` 最后原子落盘；无引用孤儿 VM 快照当场 `PrimeBackend.discard` |

---

## 4. 代码核对清单（二次对照用）<a id="code-check"></a>

`§0–§3` 已经讲完机制。本节用来在拿到崩溃恢复日志或 PR 时做代码级对照。固定版本：Slime `8ec3d9edd9`、NeMo-RL `cd0e68a18d`、Prime-RL `1d67a81c95`。

| 白板错觉 | 你需要记住的一句话 | 遇到时去哪查 |
| :--- | :--- | :--- |
| `#17` 和 `#7` 差不多，进程崩了重启把半截轨迹接着往下跑就行 | `#7` 主动暂停时进程与沙箱仍驻留内存；`#17` 崩溃后内存尽失，只能认磁盘上越过原子 `commit` 线的快照，未越线半截状态必须回滚或重采 | Slime `QueueController.rewind`（[queue_data_source.py · L306–316](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/data/queue_data_source.py#L306-L316)）<br>NeMo-RL `GymCheckpointManifest`（[gym_checkpoint_coordinator.py · L115–175](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/environments/gym_checkpoint_coordinator.py#L115-L175)） |
| 工具调用途中 Worker 掉线，重启后顺着刚才那步工具再调一次即可 | “工具已改外部状态、结果未落进快照”时重试会造成重复副作用；未在 `prepare` 安全停靠必须归入 `restarts` 重开环境，跨 Actor 恢复部分失败须全员 `_discard_restore` | NeMo-RL `prepare / restore / _discard_restore`（[gym_checkpoint_coordinator.py · L384–410, L581–636](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/environments/gym_checkpoint_coordinator.py#L581-L636)）<br>Prime-RL `_save_and_write`（[env/worker.py · L381–441](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/env/worker.py#L381-L441)） |
| 在途 token 前缀恢复只要定期把 `token_ids` 存盘、重启拼回 prompt 续写 | 裸拼 token 会漏检跨切点 `stop` 词、重置 `seed` 随机流、丢失 `sampler_topk` 与 MoE 路由，还会把前缀错记进 `prompt_tokens`；遇阻塞项须降级回 `turn`，可切分须拼齐张量并回拨 `usage` | NeMo-RL `_generation_cut_blockers` & `_count_restored_prefix_as_completion`（[restore.py · L67–94, L121–152](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/models/generation/prefix_recovery/restore.py#L67-L152)）<br>NeMo-RL `_join_chunk_sampler_topk`（[recovery.py · L134–160](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/models/generation/prefix_recovery/recovery.py#L134-L160)） |
| 样本一旦送达 Trainer 算完当前 step，队列和缓冲里的重放数据就能立刻删了 | 内存算完一步不等于崩溃可恢复；必须等模型同步写盘并发布带 SHA-256 的联合清单后，最后通知释放重放 pin，整作业回滚还须换 WAL `epoch` 隔离旧 reader | Slime `save_checkpoint / commit_checkpoint`（[checkpoint.py · L54–142](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/data/checkpoint.py#L54-L142)）<br>Slime `checkpoint_committed`（[training_recovery.py · L431–455](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/ray/training_recovery.py#L431-L455)） · `reset_journal`（[rewind.py · L96–114](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/data/rewind.py#L96-L114)） |

### 上下游衔接（接回 `#7`、`#5`、`#8`，交接 `#12`、`#19/#20`）

| 机制交接 | 交付给谁 / 从谁取数 | 下一步该去哪里查？ |
| :--- | :--- | :--- |
| **`#7 长尾中断续跑` → `#17 崩溃恢复`** | `#7` 处理换权窗口**计划内主动暂停**（内存与沙箱存活）；一旦暂停前或续跑中发生进程/节点**意外崩溃**，转交本篇按磁盘提交线恢复或回滚 | [阅读清单 #7（长尾中断续跑 Partial Rollout）](../../current-reading-list.md#reading-7) |
| **`#5 沙箱编排` / `#8 异步缓冲队列` → `#17 崩溃恢复`** | 沙箱层提供容器生命周期与 VM 快照原语（如 `.restore`），异步队列提供 WAL 租约与重放存储 pin，供本篇联合提交与回滚调用 | [阅读清单 #5](../../current-reading-list.md#reading-5) · [阅读清单 #8](../../current-reading-list.md#reading-8) |
| **`#17 崩溃恢复` → `#12 Straggler 与弹性容错`** | 单实例卡死或节点掉线被 `#12` 健康探测摘除并拉起替补 Worker 后，替补实例按本篇 `restore` / `rewind` 与 Fencing 协议接管未完工作 | [阅读清单 #12（Straggler 诊断与弹性容错恢复）](../../current-reading-list.md#reading-12) |
| **`#17 崩溃恢复` → `#19 MoE 路由重放` / `#20 采样支持集重放`** | `PrefixRecovery` 跨切点拼接完整的 `routed_experts` 与 `sampler_topk` 张量，交付下游训练前向按原采样支撑集和专家路径重算概率 | [阅读清单 #19](../../current-reading-list.md#reading-19) · [阅读清单 #20](../../current-reading-list.md#reading-20) |

<details>
<summary>展开看核心源码文件行号速查表与跨仓 PR 线索</summary>

| 仓库（固定提交） | 关键入口函数 / 类 | 源码文件与行号 |
| :--- | :--- | :--- |
| **Slime** `8ec3d9edd9` | `save_checkpoint` / `commit_checkpoint` / `_read_checkpoint` | [checkpoint.py:39-181](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/data/checkpoint.py#L39-L181) |
| **Slime** `8ec3d9edd9` | `QueueController.rewind` / `recover_reader_results` | [queue_data_source.py:286-370](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/data/queue_data_source.py#L286-L370) · [queue_data_source.py:591-627](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/data/queue_data_source.py#L591-L627) |
| **Slime** `8ec3d9edd9` | `fresh_samples` / `regeneration_groups` / `reset_journal` / `discard_future` | [rewind.py:28-158](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/data/rewind.py#L28-L158) |
| **Slime** `8ec3d9edd9` | `TrainingRecovery.reconcile_checkpoint` / `checkpoint_committed` / `release_batches` | [training_recovery.py:296-341](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/ray/training_recovery.py#L296-L341) · [training_recovery.py:431-455](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/ray/training_recovery.py#L431-L455) |
| **NeMo-RL** `cd0e68a18d` | `GymCheckpointManifest` / `GymCheckpointCoordinator.prepare` / `commit` / `restore` / `_discard_restore` | [gym_checkpoint_coordinator.py:115-187](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/environments/gym_checkpoint_coordinator.py#L115-L187) · [gym_checkpoint_coordinator.py:384-410](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/environments/gym_checkpoint_coordinator.py#L384-L410) · [gym_checkpoint_coordinator.py:455-514](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/environments/gym_checkpoint_coordinator.py#L455-L514) · [gym_checkpoint_coordinator.py:581-636](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/environments/gym_checkpoint_coordinator.py#L581-L636) |
| **NeMo-RL** `cd0e68a18d` | `RecoveryTargetLevel` / `RolloutRecoveryConfig` | [rollout_recovery.py:288-319](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/experience/rollout_recovery.py#L288-L319) · [config.py:840-870](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/algorithms/single_controller_utils/config.py#L840-L870) |
| **NeMo-RL** `cd0e68a18d` | `_join_chunk_sampler_topk` / `PrefixRecovery.on_sampling_params` / `_join_chunk_routes` | [recovery.py:134-173](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/models/generation/prefix_recovery/recovery.py#L134-L173) · [recovery.py:243-265](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/models/generation/prefix_recovery/recovery.py#L243-L265) · [routes.py:219-265](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/models/generation/prefix_recovery/routes.py#L219-L265) |
| **NeMo-RL** `cd0e68a18d` | `_generation_cut_blockers` / `_count_restored_prefix_as_completion` | [restore.py:67-94](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/models/generation/prefix_recovery/restore.py#L67-L94) · [restore.py:121-152](https://github.com/NVIDIA-NeMo/RL/blob/cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba/nemo_rl/models/generation/prefix_recovery/restore.py#L121-L152) |
| **Prime-RL** `1d67a81c95` | `CheckpointManager.fork_writer` / `count_open_work` / `EnvWorker._save_and_write` | [ckpt.py:104-137](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/orchestrator/ckpt.py#L104-L137) · [ckpt.py:274-284](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/orchestrator/ckpt.py#L274-L284) · [env/worker.py:381-441](https://github.com/PrimeIntellect-ai/prime-rl/blob/1d67a81c959d197d376b9567b54de4ddc6288ac6/src/prime_rl/env/worker.py#L381-L441) |

跨仓 PR 线索索引（全量聚类见维度一 [PR 锚点页](../../snapshots/2026-12-04/anchors/inflight_rollout_recovery.md)，盲区聚类来源见 [2026-12-04 无标签热点聚类](../../snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md)）：
- **1. 在途生成前缀（Token / 多模态 / 路由）持久化与局部恢复（本篇核心主战场之一）**：`nemo-rl` [#3263](https://github.com/NVIDIA-NeMo/RL/pull/3263) / [#4506](https://github.com/NVIDIA-NeMo/RL/pull/4506) / [#4583](https://github.com/NVIDIA-NeMo/RL/pull/4583) / [#4612](https://github.com/NVIDIA-NeMo/RL/pull/4612) · `relax` [#461](https://github.com/redai-studio/Relax/pull/461) / [#705](https://github.com/redai-studio/Relax/pull/705) · `verl` [#4872](https://github.com/verl-project/verl/pull/4872) [CLOSED]（多模态前缀分流至 Domain 06 VLM，路由与采样支撑集训练端消费交接 `#19` / `#20`）
- **2. Gym Turn-Level 快照、Straw Rollback 与 Live Box 续跑（本篇核心主战场之二）**：`slime` [#2427](https://github.com/THUDM/slime/pull/2427) / [#2482](https://github.com/THUDM/slime/pull/2482) · `nemo-rl` [#4500](https://github.com/NVIDIA-NeMo/RL/pull/4500) / [#3507](https://github.com/NVIDIA-NeMo/RL/pull/3507) [CLOSED] / [#4265](https://github.com/NVIDIA-NeMo/RL/pull/4265) [CLOSED] · `prime-rl` [#4456](https://github.com/PrimeIntellect-ai/prime-rl/pull/4456) / [#4348](https://github.com/PrimeIntellect-ai/prime-rl/pull/4348) [OPEN] · `areal` [#234](https://github.com/areal-project/AReaL/pull/234) / [#2047](https://github.com/areal-project/AReaL/pull/2047)
- **3. 已发货 Rollout 保留栅栏与在途并发上限控制（保留栅栏归本篇地基，并发上限与换权暂停分流至 `#8` / `#6` / `#15`）**：`prime-rl` [#1802](https://github.com/PrimeIntellect-ai/prime-rl/pull/1802) / [#2530](https://github.com/PrimeIntellect-ai/prime-rl/pull/2530) / [#2533](https://github.com/PrimeIntellect-ai/prime-rl/pull/2533) / [#3151](https://github.com/PrimeIntellect-ai/prime-rl/pull/3151) / [#4297](https://github.com/PrimeIntellect-ai/prime-rl/pull/4297) · `areal` [#1588](https://github.com/areal-project/AReaL/pull/1588) [CLOSED]

</details>

**证据边界。** 本篇源码摘录、行号、恢复状态机与机制说明均依据本地固定提交 Slime `8ec3d9edd9d19ac08e989770dad502f9e3d4db89`、NeMo-RL `cd0e68a18de8f8eb0efdf0d56a51f3a3d72faeba` 与 Prime-RL `1d67a81c959d197d376b9567b54de4ddc6288ac6` 的静态源码核查；`relax`、`areal`、`verl` 等其余仓库的同类在途恢复 PR 以及显式留白的多模态生成前缀恢复、在途并发封顶与多机注入崩溃实测仅保留分类索引，未在本篇展开静态源码核查或上机压测。
