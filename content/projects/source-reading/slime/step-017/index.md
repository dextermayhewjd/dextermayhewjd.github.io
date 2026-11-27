---
title: "017 · 生成数据怎样进入训练并更新生成侧权重"
weight: 18
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

<div data-step-map aria-label="一轮训练的调用路线">
<p><strong>一轮 rollout</strong> · train.py</p>
<ol>
<li><strong>交付数据与训练</strong><ul>
<li><a href="#card-train-generate">1b · 接收本轮训练数据引用</a><ul>
<li><a href="/projects/source-reading/slime/step-016/#card-rolloutmanager-_generate">进入 manager · 数据从哪里来</a></li>
<li><a href="#card-batchbuilder-split_by_dp">5c · 各 DP rank 得到什么</a></li>
</ul></li>
<li><a href="#card-train-consume">1c · 交付同一批引用并等待训练</a><ul><li><a href="#card-raytraingroup-async_train">进入 async_train · 区分任务引用和数据引用</a></li></ul></li>
</ul></li>
<li><strong>登记完成</strong><ul><li><a href="#card-train-completed">71 行 · 通知本批已消费</a><ul><li><a href="#card-rolloutmanager-training_completed">进入 manager · 完成登记</a></li></ul></li></ul></li>
<li><strong>发布权重</strong><ul><li><a href="#card-train-publish">1d · 暂停、同步、按需恢复</a><ul>
<li><a href="#card-rolloutmanager-pause_rollout_admission">暂停接纳新任务</a></li>
<li><a href="#card-raytraingroup-update_weights">向生成侧发布新权重</a></li>
<li><a href="#card-rolloutmanager-resume_rollout_admission">按原状态恢复接纳</a></li>
<li><a href="#card-asyncrolloutworker-_loop">回查 · 后台生成在哪里等</a></li>
</ul></li></ul></li>
<li><strong>周期评估</strong><ul><li><a href="#card-train-evaluate">98–99 行 · 检查本轮评估条件</a><ul><li><a href="#card-rolloutmanager-eval">进入 manager · 执行评估</a></li></ul></li></ul></li>
</ol>
</div>

### 1. 阅读目标

从前一步的训练数据引用出发，看清“拿到引用 → 提交训练并等待 → 通知完成 → 更新生成侧权重”的一轮编排。train 父函数卡保存调用顺序与等待边界；async_train 卡记录提交与返回，training_completed 卡记录完成通知，当前 update_weights 卡接续生成侧权重更新。评估只看它放在何处。

**第一步来路，按需回查：把 train.py:51 与 67 行 连起来读。** 先确认数据引用从哪里来、交给谁；需要看提交机制时，再进入 RayTrainGroup.async_train:148，只看本例 external_data=None 的普通分支，随后返回 67 行理解等待。

停止位置：能够沿一个外层 rollout_id 说明这一轮交付什么、等待什么，以及下一轮生成怎样接上。此处的外层 rollout_id 表示循环轮次，与数据内部每份样本的 rollout 归属不能混用。

本步在 综合审查中对应剩余 A 单元：只读直接交接。training_completed 在默认路径中的短委派及不适用分支带过；update_weights 先读训练组接口，不进入权重传输实现。完成后转向已读 worker 的中断行为验证，不继续追加基础课程。

### 2. 找到指挥官函数

入口是 train.py::train:13，由 main:110 调用。它串起生成、训练和下一轮生成需要的控制；本步不用它的文件位置替代调用关系。

进入循环前，16 行通过 create_training_models 得到 actor_model 与可选 critic_model。当前 actor_model 是 RayTrainGroup；rollout_manager 是传入的远程 RolloutManager 句柄。创建资源的内部细节先保留为前置。

### 3. 给出真正干活的核心骨架

#### 3.1 整体位置

```text
main：取得本轮训练所需资源
└─ train                                      ← 本步指挥官
   ├─ 启动准备：建训练组、推送初始权重、通知 training_ready
   └─ 每个 rollout_id 的循环
      ├─ RolloutManager.generate
      │  └─ 已读生成 / 评分 / 收集 → convert → split_by_dp  [Step 016]
      │                                                  ↓ 数据引用列表
      ├─ actor_model.async_train                         [① 训练并等待]
      ├─ rollout_manager.training_completed                [② 完成登记]
      ├─ 暂停生成接纳 → update_weights → 有下一轮时恢复接纳  [③ 权重交接]
      └─ 满足周期条件时 eval，再进入下一轮
```

#### 3.2 核心骨架与精读入口

教学裁剪：选 use_critic=False、默认 object-store 传输的正常训练路径；保留启动权重交接及必要业务条件，参数通常省略，①保留当前交接需要的实参。配置检查、资源卸载、checkpoint 与外层清理折叠；源码仍完整保留这些行为。

```python
actor_model, critic_model = create_training_models(...)             # 16：训练组
actor_model.update_weights()                                       # 22：启动时推送权重
ray.get(rollout_manager.training_ready.remote())                    # 25：准备完成
for rollout_id in range(...):                                      # 47：逐轮组织
    rollout_data_ref = ray.get(rollout_manager.generate.remote(...)) # 51：接住数据引用
    ray.get(actor_model.async_train(rollout_id, rollout_data_ref))   # 67：① 提交训练并等待
    ray.get(rollout_manager.training_completed.remote(...))         # 71：② 完成通知
    was_paused = ray.get(rollout_manager.pause_rollout_admission.remote()) # 88：③a 暂停接纳
    actor_model.update_weights()                                   # 89：③b 发布权重给生成侧
    if rollout_id + 1 < args.num_rollout:                            # 92：还有下一轮
        ray.get(rollout_manager.resume_rollout_admission.remote(...))# 93：③c 按原状态恢复接纳
    if should_run_periodic_action(...):                            # 98：周期评估
        ray.get(rollout_manager.eval.remote(...))                    # 99：④ 周期评估
```

上述 67 行来自无 critic 分支；使用 critic 时会先取得 value_refs 并在需要时交给 actor 训练。eval-only 与训练前评估不在当前路径，先保留用途，不把裁剪看成源码不存在这些分支。

#### 3.2.1 这张总体卡需要看懂哪些内容

**整张卡的目标**：沿一轮外层 rollout_id，说清数据从哪里来、交给谁训练、在哪里等待，以及训练结果怎样让后续生成用上。它是主流程卡，不要求把每个被调用函数内部全部展开。

| 骨架位置 | 本步要能说明的关系 | 阅读深度 |
| --- | --- | --- |
| 16–25：启动准备 | create_training_models 得到训练组；22 行把载入的模型权重先交给生成侧；training_ready 通知管理器训练侧已准备好，有恢复暂停记录时按原状态恢复后台 | 先知道对象、作用和顺序；不展开资源分配与恢复实现 |
| 47：外层循环 | rollout_id 标识这一轮生成/训练迭代；不把它等同于一个样本编号或一次内部优化器 step | 知道这一轮包住哪些动作 |
| 51：接住生成数据 | 上游生成、评分、整理和分片后，交回训练数据引用；rollout_data_ref 是后续训练的输入 | 接回 Step 016 的已有数据模型 |
| 67：提交训练并等待 | async_train 通过 worker 句柄提交 train.remote，返回结果引用列表；外层 ray.get 等这些调用正常完成后再继续 | 本步核心交接；区分数据引用、任务结果引用与实际返回值 |
| 71：完成登记 | 本批训练已结束，通知数据侧登记已消费；有对应批次时更新消费进度、移除未完成登记，不是停止所有生成任务 | 本步核心交接；知道通知链及状态变化即可 |
| 88–93：同步并继续生成 | 暂停新任务接纳 → 将训练后的权重同步给生成侧 → 若还有下一轮，按暂停前状态决定是否恢复 | 本步核心交接；区分暂停、同步与恢复，不展开全部传输器 |
| 98–99：周期评估 | 按配置周期执行评估；在所示正常路径中，它位于本轮权重同步之后 | 先知道何时调用、使用什么阶段的模型；不重读评测内部 |

**两次同名 update_weights 的区别是调用时机**：22 行位于循环前，发布启动时已载入的权重；89 行位于本轮训练之后，发布训练得到的新权重。两处的接收目标都是生成侧，不能把函数名理解为再次执行训练。

**③ 先进入 [pause_rollout_admission 卡片](#card-rolloutmanager-pause_rollout_admission)，再回 [update_weights 卡片](#card-raytraingroup-update_weights)。** 88 行先暂停后台 rollout 的新任务接纳，89 行进入权重更新；was_paused 保存的是暂停前状态，供后面的恢复条件使用。暂停不等于终止全部在途请求。完整三行组合见 [train 父卡](#card-train)。

随后使用 [resume_rollout_admission 卡片](#card-rolloutmanager-resume_rollout_admission)，只接清外层还有下一轮、方法内原先未暂停以及后台恢复接纳权限三项关系。恢复不等于已经生成完下一批。

**② 的职责回顾卡片：[RolloutManager.training_completed](#card-rolloutmanager-training_completed)。** 它的直接动作是把完成通知转交给 BatchBuilder：

```python
# slime/ray/rollout.py:430–431
self.batch_builder.training_completed(rollout_id)
```

当前 batch_id=None，BatchBuilder 直接结束；存在批次记录时才校验轮次并通知 controller。具体分支留在函数卡中，读完回到 train.py:71。这里把训练结束后的收尾与下一处权重更新分开。

有批次登记时，队列侧的 `finish_batch` 接收完成通知并更新批次记录。默认路径的 `batch_id=None`，在 BatchBuilder 处直接返回。[完成登记的分支](#card-rolloutmanager-training_completed)

#### 3.3 阅读顺序与返回位置

| 阅读位置与入口 | 看清什么 | 回到哪里 |
| --- | --- | --- |
| ① [把数据引用交给训练组](#card-raytraingroup-async_train) | 训练组逐个提交 worker 任务，交回任务结果引用；父函数在[第 67 行等待](#card-train-consume)。 | 等待返回后，到第 71 行。 |
| ② [登记本批训练完成](#card-rolloutmanager-training_completed) | 本轮编号交给 BatchBuilder，已有批次登记时通知控制器。 | 回到 [train 的完成通知](#card-train-completed)。 |
| ③ [暂停、发布权重、恢复](#card-train-publish) | [暂停新任务接纳](#card-rolloutmanager-pause_rollout_admission)，[发布权重](#card-raytraingroup-update_weights)，有下一轮时[按原状态恢复](#card-rolloutmanager-resume_rollout_admission)。 | 回到第 98 行评估条件。 |
| ④ [查看周期评估](#card-train-evaluate) | 条件成立时进入 [RolloutManager.eval](#card-rolloutmanager-eval)，查看结果和指标的去向。 | 继续下一轮 rollout 或退出 train。 |

第一步需要提醒输入来路时，回看本步调取的 [split_by_dp 收尾](#card-batchbuilder-split_by_dp)。训练提交接口目前只核对 RayTrainGroup.async_train:148 的返回合同；worker 如何取数与计算先留在边界外。

#### 3.4 按需回查：worker 的权重交接（非必读）

**整体位置**：train.py:89 → RayTrainGroup.update_weights:181 → MegatronTrainRayActor.update_weights:629。前一层已经把调用交给训练 worker；这一层只需确认它如何找到生成引擎，以及谁实际承接同步工作。

**当前职责问题**：训练后的参数怎样交到生成侧？输入是 worker 已有的模型、rollout_manager 和 weight_updater；结果是完成本次同步委派。本函数正常返回 None，调用方的 ray.get 等待它完成。

下面从固定版本方法中作教学裁剪，继续沿直接同步路径（例如 full + nccl）说明，不套用全量磁盘先写文件、后由训练组 reload 的路径。假定已有可用生成引擎，offload_train=False，无需故障恢复；因此 reconnect_rollout_engines 为 False，从条件中折叠。保留真实返回项与函数名，connect 的参数按导航约定省略；暂时折叠日志、统计、健康恢复、跨 rank 屏障和显存管理。它是阅读骨架，不是独立可运行实现。

```python
(
    rollout_engines,
    rollout_engine_lock,
    num_new_engines,
    engine_gpu_counts,
    engine_gpu_offsets,
    engine_parallel_configs,
) = ray.get(self.rollout_manager.get_updatable_engines_and_lock.remote())

if num_new_engines > 0:  # 当前配置不需重连；原条件还有 or reconnect_rollout_engines
    self.weight_updater.connect_rollout_engines(...)

self.weight_updater.update_weights()
```

| 观察处 | 只需要弄清什么 | 到哪里就停 |
| --- | --- | --- |
| actor.py:640–647 | 向管理器取得生成引擎、锁和配置；rollout_engines 是接收权重的一侧 | 不继续展开管理器内部和 GPU 布局算法 |
| actor.py:661–674 | 有新引擎或需要重连时，让 updater 连接到这些对象；原条件不是每轮无条件建连接 | 知道 updater 接到哪些对象，连接、屏障内部留白 |
| actor.py:676–678 | worker 委派 updater 完成本轮权重更新 | 不进入 tensor、distributed、disk 等具体 updater |

**本函数停止点**：能够沿“训练 worker → 取得生成引擎 → 按需连接 → 委派同步”定位实际代码，就返回 RayTrainGroup 的等待处，再回 train.py:92–93。读到这里的目的不是重写 updater，也不将每个辅助方法都设为必须理解。

**Step 017 的停止点**：把数据引用、训练提交与等待、完成通知、权重同步、按条件恢复生成、周期评估的位置接成一轮。复习现有配置与输入输出即可，不把本步延长为完整 Megatron 学习。

{{< step-reading-panes tables="1" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-rolloutmanager-eval"><code>RolloutManager.eval</code></summary>

[`slime/ray/rollout.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/ray/rollout.py#L392)

**使用场合**　按配置的间隔检查当前模型表现，形成可记录、可比较的评估结果。

**具体内容**　以 evaluation=True 调用已经配置好的评估生成实现，取得评估数据和指标；必要时整理共享生成服务的状态，再按配置保存调试数据并记录评估结果。正常结束返回 None。

**本场景的输入与输出**

**3.1 输入与中间结果**

| 项目 | 内容与用途 |
| --- | --- |
| rollout_id | 标识本次评估所属的训练轮次 |
| self.eval_generate_rollout、args、data_source | 已配置的评估实现、参数和数据源 |
| result.data | 评估数据；供保存和记录使用 |
| result.metrics | 评估实现提供的可选指标；交给日志函数 |

call_rollout_fn 在 evaluation=True 时统一接收 RolloutFnEvalOutput；评估实现返回字典时，包装为其 data 字段。这里只核对接口，不展开每种数据集的内部结构。

**3.2 最终输出与副作用**

- **返回值**：正常返回 None；debug_train_only 分支也直接返回 None。
- **主要结果**：记录评估结果，按配置保存调试数据；使用 serving 时整理共享服务并更新本地服务器句柄。
- **运行证据**：以上来自静态源码，本轮没有实际评估分数、文件产物或模型运行结果。

**3.3 返回主循环**

回到 train.py:99，外层等待结束；当前循环体随后结束。还有下一轮就继续生成和训练，没有下一轮则离开 train。当前只需知道评估在本轮权重同步之后的位置。

</details>

<details>
<summary id="card-rolloutmanager-resume_rollout_admission"><code>RolloutManager.resume_rollout_admission</code></summary>

[`slime/ray/rollout.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/ray/rollout.py#L156)

**使用场合**　权重同步期间曾暂停新任务接纳。同步完成后，如果后面还需要生成，而且后台原本没有暂停，就恢复其接纳权限。

**具体内容**　接收前面 pause_rollout_admission 返回的 was_paused。仅当它为 False，才找到已登记的 fully_async 后台，调用其 resume；为 True 时直接结束，保留原来的暂停状态。

**本场景的输入与输出**

**3.1 输入来自哪里**

was_paused 来自前面 pause_rollout_admission 的返回值。True 可能表示原先已暂停，也可能是没有 fully_async 后台时的“无需恢复”标记；False 表示本次暂停前原先未暂停。

**3.2 正常结果**

以下表格的前提是主循环还有下一轮，已经调用本方法；无下一轮时，外层直接跳过该调用。

| 传入值 | 本方法动作 | 接纳状态 | 返回 |
| --- | --- | --- | --- |
| was_paused=False | 调用后台 resume | paused 改为 False，允许再次尝试接新任务 | None |
| was_paused=True | 不调用后台 | 保留原状态；无后台时也不做查找 | None |

这是固定源码推导，没有运行真实恢复操作。外层最后一轮不调用、方法内原先已暂停不恢复，是两层独立判断。

**3.3 读到哪里返回主线**

能区分“有没有下一轮”“暂停前是否已经暂停”“恢复接纳不等于一批生成完成”即可。随后回到 train.py:93，再按既定范围只定位 98–99 行的周期评估。

</details>

<details>
<summary id="card-rolloutmanager-pause_rollout_admission"><code>RolloutManager.pause_rollout_admission</code></summary>

[`slime/ray/rollout.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/ray/rollout.py#L151)

**使用场合**　主循环准备发布新权重，需要先让生成后台暂时不再领取、启动新的 rollout 任务。

**具体内容**　查找 data_source 中登记为 fully_async 的后台对象；有对象时调用 pause(drain=False)，返回它原先的暂停状态。没有对象时返回 True，让后续恢复接口跳过它。下面的状态读写示例沿用 Step 012 读过的本地 AsyncRolloutWorker，分布式实现保留在来源中对照。

**本场景的输入与输出**

**3.1 输入：已有的后台对象及其暂停状态**

没有显式业务参数。管理器用已有的 data_source 找后台；本调用不接收 rollout_id、样本或训练数据。主例选择本地 worker 存在、正在运行且没有异常的情况。

**3.2 返回值：区分当前状态与原状态**

| 调用前 | 暂停接口正常处理后 | 返回给 was_paused | 对后续恢复的意义 |
| --- | --- | --- | --- |
| 后台存在，原先未暂停 | 不再补充新生成任务 | False | 同步后可按外层条件恢复 |
| 后台存在，原先已暂停 | 保持暂停 | True | 保留原来的暂停状态 |
| 后台不存在 | 没有 pause 操作 | True | 跳过恢复；不是说曾有一个已暂停后台 |

三个名字分别表示：paused 是控制请求；admission_paused 是后台报告的确认状态；was_paused 是交回主循环的原状态。

**3.3 一个具体变化与当前边界**

假设暂停前 A、B 正在生成，C、D 尚未启动。暂停接口正常完成后，后台不再新启动 C、D；A、B 仍可能在运行。若原先未暂停，当前 paused 已是 True，但返回的 was_paused 是 False。

这是一份源码推导的教学场景，未运行真实生成。作用是权重同步前协调新增工作，不表示后台进程已退出、GPU 已释放或所有在途任务都已结束。

</details>

<details>
<summary id="card-asyncrolloutworker-_loop"><code>AsyncRolloutWorker._loop</code></summary>

[`slime/rollout/fully_async_rollout.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L178-L243)

**使用场合**　本地 worker 已创建，需要持续从数据源启动一组组生成，服务多次上层 rollout 调用。本步选择 AsyncRolloutWorker；数据源带 reader_config 的分布式分支不是本方法。

**具体内容**　维护组级 Task 集合，回收完成项，在在途数量和完成结果积压允许时补充新组；发布状态并让出执行机会。回调承担结果入队，本协程长期运行，正常退出返回 None。

**本场景的输入与输出**

**输入**：显式参数只有 self。先用 AsyncRolloutWorker 类卡认出当前使用的对象接口；完整字段和内部实现按需回查。

| 已有字段 | 来路与当前用途 |
| --- | --- |
| self.data_buffer | 上层传入的输入源；本轮只使用 get_samples(1) 取得组列表，见最短来路 |
| self.concurrency | 构造器按组计算的接纳阈值，不直接等于逐 Sample 的 semaphore 容量 |
| self.output_queue | 构造器创建的标准库 queue.Queue；保存完成组，构造时未设硬容量 |
| self.state | 已有 GenerateState，本层取 sampling_params 副本 |
| self.running / self.paused | 外层继续运行、内层允许接纳的控制状态 |
| self.condition / self.active / self.admission_paused | 对外报告任务数量与暂停状态；线程配合暂作黑箱 |
| self.error / self.poll_interval | 错误传播标记与循环等待间隔；正常场景 error=None |

**教学场景**：worker 已构造，self.concurrency=2，未暂停，完成队列最初为空；数据源可提供组 A、B、C。这里的 2 是构造后的组阈值，不是项目默认配置。先只看正常完成，不运行真实生成器。

**输出与副作用**：本方法不会 return 一批 Sample。运行中创建组级 Task、注册回调、维护局部 active_tasks，并更新共享状态快照；完成回调另行写入 output_queue。running=False 后进入源码收尾，协程正常结束时返回 None。

**① 准备局部状态（179–181）：本循环记住哪些组任务？**

```python
active_tasks: set[asyncio.Task] = set()           # [1a]
max_concurrent = self.concurrency               # [1b]
gid_counter = 0                                # [1c]
```

- **[1a] 空集合起步**：登记的是 Task 对象，每个 Task 对应一次 generate_and_rm_group；完成项在②真正移除前仍属于此集合。
- **[1b] 取得组阈值**：后续用它分别检查集合大小和完成队列长度。组内 Sample 生成名额仍受已有 semaphore 控制。
- **[1c] 准备组标识**：每启动一个组就增加 gid，供完成回调关联结果；它是本循环的局部计数，不是 Sample.index。

**交接**：外层 while self.running 开始重复②③④；首次 active_tasks 为空，可先进入③理解核心动作。

**② 回收完成任务（185–197）：完成以后怎样允许再补一组？**

以下正常路径折叠了 t.result 周围的异常记录；真实源码会记录异常，不把它当成没有错误分支。

```python
if active_tasks:
    done = {t for t in active_tasks if t.done()}  # [2a]
    for t in done:
        t.result()                              # [2b]
    active_tasks -= done                        # [2c]
    if done:
        await asyncio.sleep(0)                  # [2d]
```

- **[2a] 找到已经结束的 Task**：这里只检查完成状态，不等待尚未完成的组。
- **[2b] 读取结束状态**：正常返回值未赋给业务变量；结果交付已由回调负责，完整源码也在这里观察异常并记录。
- **[2c] 从登记集合移除**：比如原有 {TA, TB}，TA 完成并被移除后留下 {TB}，③看到的数量便从 2 变为 1。这里移除的是本循环的 Task 登记，不是把生成结果丢弃；结果交付由完成回调和队列承担。
- **[2d] 给已排队的回调执行机会**：本轮检查得到的 done 集合非空时，完成回收后才执行 sleep(0)。这会把控制权交还事件循环，让其他就绪任务/回调有机会运行；不是直接将控制权交给下面的 while。当前 _loop 恢复以后，才继续③。它是让出执行机会，不是为某个任务设置“可以睡眠”的状态；重试内容留给回调阅读。

**交接**：更新后的 active_tasks 进入③；是否还接新组，要同时看完成结果队列。

**③ 接纳与启动新组（198–223）：还有位置，为什么也可能不接任务？**

```python
while (                                         # [3a]
    len(active_tasks) < max_concurrent
    and self.output_queue.qsize() < max_concurrent
    and self.running
    and not self.paused
):
    groups = self.data_buffer.get_samples(1)      # [3b]
    if not groups:
        break
    for group in groups:
        gid = gid_counter                       # [3c]
        gid_counter += 1
        task = asyncio.create_task(
            generate_and_rm_group(
                self.args, group,
                sampling_params=self.state.sampling_params.copy(),
                evaluation=False,
            )
        )
        task.add_done_callback(self._make_done_cb(gid, group))  # [3d]
        active_tasks.add(task)
```

- **[3a] 同时看两个数量和控制状态**：集合未满、完成队列未积压到阈值、仍运行且未暂停，才继续补充。active_tasks 统计已登记的组任务，output_queue 统计待消费结果；不是同一个计数。这里的 qsize 门槛是接纳控制，队列本身未设置硬容量。
- **[3b] 从数据源取组列表**：参数 1 表示请求一组，接口仍返回列表，因此下面还有 for group。取不到时只退出本次补充的内层循环，worker 仍在外层循环中运行。
- **[3c] 为该组创建 Task**：分配 gid，把 group 与参数副本交给前一步的 generate_and_rm_group。本层的一个 Task 内部可以有多个逐 Sample 的生成任务。
- **[3d] 登记完成处理与活跃任务**：_make_done_cb(gid, group) 先返回一个回调，add_done_callback 注册它；不是在这一行等待组结果。create_task 已安排任务执行，但不会自动修改 active_tasks。最后的 add 才把 Task 放入本循环的集合，供后续计数与回收。gid 是组标识，任务的创建发生在 create_task 调用处。

只观察 Task 登记：假设组阈值是 2，队列没有积压、未暂停，已经登记了 TA，现在准备创建 TB。

| 执行到哪里 | active_tasks 的内容 | len(active_tasks) |
| --- | --- | --- |
| 创建 TB 之前 | `{TA}` | 1 |
| `task = asyncio.create_task(...)`，TB 已被安排执行 | 仍是 `{TA}` | 仍是 1 |
| `active_tasks.add(task)`，把 TB 登记进去 | `{TA, TB}` | 2 |

add 之后再检查接纳条件，`2 < 2` 为 False，便停止补充。这张集合若没有登记新 Task，就不能真实反映已接纳的组数；后面也无法通过它找到该 Task 来回收。

除了组任务集合，还要看完成队列：即便 active_tasks 已是 0，只要 output_queue.qsize() 已到 2，本例仍暂缓接纳。get_samples(1) 请求的是一组，可能含多个 Sample。实际队列可能因已有任务继续完成而超过阈值，不能把它当成 maxsize=2 的硬容量；暂停也只阻止新接纳，不由这个 while 自动取消已有 Task。

**按需回查**：组级函数卡接住 group 并返回结果；[_make_done_cb:246–275](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/rollout/fully_async_rollout.py#L246-L275)本轮只读“返回回调”的接口，内部后续展开。

**交接**：不再满足接纳条件或本次没有输入时，进入④更新状态和等待。

**④ 发布状态并等待（225–231）：其他任务什么时候获得执行机会？**

```python
with self.condition:                            # [4a]
    self.active = len(active_tasks)
    self.admission_paused = self.paused
    self.condition.notify_all()
if self.error is not None:                       # [4b]
    raise self.error
await asyncio.sleep(self.poll_interval)          # [4c]
```

- **[4a] 对外报告状态**：报告当前登记的组任务数和暂停状态。当前先把它视为已提供的控制接口；pause 的等待条件与 Condition 协议留在按需参考，不妨碍先跟随正常循环。
- **[4b] 检查已记录的错误**：正常例子跳过。若其他路径记录了 error，本层抛出并由外层处理；完整失败传播按后续问题展开。
- **[4c] 让出执行机会并等待下次检查**：构造器中 poll_interval=0.01，表示这轮处理后先异步等待约 10 毫秒，再有机会检查下一轮。await 会挂起当前 _loop 协程，让同一事件循环里的组任务和回调运行；不会把整个事件循环一起停住，也不是每个生成任务的超时。避免无事可做时不停空转，同时保留后续轮询的机会。

把③和④放回同一段执行时间中，可以这样观察（教学顺序，任务何时真正完成取决于运行）：

```text
_loop 创建 TB → 把 TB 加入 active_tasks → 发布当前数量
    → await sleep(0.01)：_loop 暂时挂起，组任务/回调有机会执行
    → _loop 被调度继续：回到②，检查并移除已完成项
    → 回到③：再检查是否能接下一组
```

等待结束时，组任务可以仍未完成；②只回收实际已完成的 Task。已有名额、结果队列与暂停条件共同决定是否接新组。

**本轮能追踪的变化**：已有组完成 → ②移除登记 → ③重新检查名额和结果积压 → 允许时接新组。回调如何入队、消费方如何取走，本轮先使用其接口效果。

**读完返回**：本方法持续循环，正常运行没有逐组返回；完成结果走回调与队列。关闭后的 asyncio.wait(timeout=30)、完整回调/消费逻辑及分布式对应关系仍是后续边界。

</details>

<details>
<summary id="card-raytraingroup-update_weights"><code>RayTrainGroup.update_weights</code></summary>

[`slime/ray/actor_group.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/ray/actor_group.py#L178)

**使用场合**　训练侧已经得到本轮的新参数，生成侧需要接收这些参数，后续生成才能使用本轮训练结果。

**具体内容**　训练组遍历自己持有的训练 worker 句柄，提交每个 worker 的 update_weights 远程调用，并在本方法内部用 ray.get 等待。worker 通过已配置的 weight_updater 发布参数，生成引擎是接收方。

**本场景的输入与输出**

**3.1 输入与输出：已有模型参数，不是训练数据引用**

- **输入**：没有显式业务参数；训练组持有 worker 句柄和发布配置，worker 已持有训练后的模型参数。
- **正常输出**：None。主例返回前已等待各 worker 的更新调用结束。
- **主要副作用**：在上述可更新引擎存在、正常同步的前提下，生成侧安装本轮新权重。
- **失败边界**：远程调用失败可能使 ray.get 抛错；不能把异常返回当作所有引擎均已更新，也不能据此推断其他调用已取消。

**3.2 用同一个例子区分训练与发布**

v0/v1 是教学标记，表示训练前后两份参数，未运行真实模型：

| 时点 | 训练侧 | 生成侧 |
| --- | --- | --- |
| async_train 之前 | v0 | v0 |
| 本轮训练完成，尚未发布 | 已得到 v1 | 尚未因训练计算而自动得到 v1 |
| 本例 update_weights 正常完成 | 持有 v1 | 已接收 v1，供后续生成使用 |

| 接口 | 向调用者返回什么 | 谁等待远程工作 |
| --- | --- | --- |
| async_train | 训练调用的结果引用列表 | train.py 外层的 ray.get |
| update_weights（本例） | None | update_weights 内部的 ray.get |

**3.3 按需对照：全量磁盘发布是另一条分支**

</details>

<details>
<summary id="card-rolloutmanager-training_completed"><code>RolloutManager.training_completed</code></summary>

[`slime/ray/rollout.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/ray/rollout.py#L430)

**使用场合**　训练完成后，让数据管理侧更新本轮数据的消费状态，知道哪些批次已处理、哪些仍等待完成登记。

**具体内容**　RolloutManager 转交 `rollout_id`；BatchBuilder 检查是否有登记批次、轮次是否匹配；有批次时委派 Controller 更新消费进度、移除该批未完成登记并保存状态。没有登记批次时直接结束。

**本场景的输入与输出**

**3.1 输入：哪一轮，以及管理侧已有的批次记录**

| 输入或已有状态 | 作用 |
| --- | --- |
| `rollout_id` | 已经训练完成的本轮编号 |
| `BatchBuilder.rollout_id` | 管理侧保存的轮次，用于有批次时核对 |
| `BatchBuilder.batch_id` | 本轮需要收尾的批次编号；也可能为 None |
| Controller 的训练消费状态 | 有批次时，记录消费进度与仍待完成登记的批次引用 |

**3.2 输出：返回 None，按入口状态决定是否更新登记**

| 调用前的情况 | 本次结果 |
| --- | --- |
| **原有主例：batch_id=None** | 正常返回 None，不调用 Controller，也不更新批次登记 |
| 有 batch_id，轮次一致，批次存在且 ready | 完成该批消费登记，正常返回 None |
| 有 batch_id，但轮次不符 | 抛出 ValueError，不执行该批完成登记 |
| Controller 找不到批次或批次尚未 ready | 抛出 ValueError，不走正常完成返回 |

**一组具体变化（教学构造，未运行）**：第 7 轮训练完成，通知编号与管理侧保存编号均为 7；batch_id 指向已就绪的 A，原来待完成登记为 `[ref_A, ref_B]`。完成登记后变为 `[ref_B]`，并保存消费进度。其他仍在生成的任务不因这一调用被取消。

这里的 ready 指批次准备/转换结果已经就绪；训练完成由调用前的等待保证。消费游标能否连续前移取决于已处理位置，不把它简化为每次加一。

**3.3 等待与逐层返回**

有登记批次时，返回链为 **Controller → BatchBuilder → RolloutManager → train.py:71 的 ray.get**。只有这些调用正常结束后，主循环才执行下一行。无登记批次时从 BatchBuilder 直接返回，不进入 Controller。

</details>

<details>
<summary id="card-raytraingroup-async_train"><code>RayTrainGroup.async_train</code></summary>

`slime/ray/actor_group.py`

**使用场合**　driver 的 train 已取得本轮训练数据引用，通过本地 `actor_model`（一个 RayTrainGroup 对象）把本轮工作交给训练 worker。主线为 use_critic=False、external_data=None

**具体内容**　遍历 `self._actor_handlers`，为每个 worker 提交一次 `actor.train.remote(...)`。external_data 为列表时，先核对与 worker 数量相等，再按位置将每项 ed 交给对应 worker；否则给所有 worker 传入同一个 external_data。两条分支都把每次提交返回的 Ray `ObjectRef` 收集成一个 Python 列表，等待由调用方负责。

**本场景的输入与输出**

沿用 Step 016 的数据交付场景：Sample 已经整理成训练字段，按 DP 分配后进入 Ray 对象存储。下面说明结构，不是真实训练输出。

| 输入或已有状态 | 当前内容 |
| --- | --- |
| rollout_id | 当前外层循环的轮次编号 |
| rollout_data_ref | `list[Box]`；各 Box 的 inner 是一个 DP 分片训练数据的 ObjectRef |
| external_data | 主线为 None；对照分支是按 worker 顺序排列的额外输入列表 |
| self._actor_handlers | 本地持有的远程 worker 句柄列表；当前默认实现为 MegatronTrainRayActor。句柄让本地能够向相应 worker 提交调用 |

**输出**：一个 Python 列表，元素为 Ray `ObjectRef`，每个训练 worker 的一次调用对应一项。当前 actor 训练路径中，各任务正常完成后的实际结果为 None；本函数本身返回这些引用，不等待训练全部结束。DP 数据分片数与 worker 数量不要求相等。

**当前精读的核心骨架（163–166）**

教学裁剪：保留真实签名与普通分支；省略 docstring 和 external_data 为列表时的分支。本例 external_data=None。

```python
def async_train(self, rollout_id, rollout_data_ref, external_data=None):
    return [
        actor.train.remote(rollout_id, rollout_data_ref, external_data=external_data)
        for actor in self._actor_handlers
    ]
```

1. **for 遍历 worker 句柄**：每次迭代向一个 worker 提交本轮训练任务。
2. **remote 传入训练材料**：每个调用都收到本轮编号与整个数据引用列表。worker 怎样选取所属 DP 数据留在后端实现，不在本段重新切分 Sample。
3. **return 交回任务结果引用列表**：每次 remote 提交返回一项 ObjectRef，列表推导式收集它们，交给调用方。

**按需对照上面的分支：for actor, ed 与返回列表（157–162）**

主线传入 None 时跳过它；两条路最终都给各 worker 提交训练任务，区别在额外输入如何交付。

```python
if isinstance(external_data, list):
    assert len(external_data) == len(self._actor_handlers)
    return [
        actor.train.remote(rollout_id, rollout_data_ref, external_data=ed)
        for actor, ed in zip(self._actor_handlers, external_data, strict=False)
    ]
```

**先看数量检查。** if 判断是否为 list；assert 检查额外输入项数是否与 worker 数量一致。这里要求“每个 worker 一项额外输入”，不是要求样本数或 DP 分片数等于 worker 数。assert 只核对数量，输入顺序是否与 worker 对应仍由调用方保证。

**2026-10-30 回顾：这里有两份不同的列表。** `external_data` 为列表时，每个训练 worker 需要一项额外输入，所以检查它与 `_actor_handlers` 等长，再用 zip 配对。此前的 `rollout_data_ref` 则是按 DP rank 组织的 Box 列表；每个 worker 都收到整个引用列表，怎样取得所属数据由下层负责。这个 assert 没有读取 `rollout_data_ref`，因此不能解释成“Box 数必须等于 handler 数”。本步无 critic 的主线传入 external_data=None，不进入这项数量检查；有 critic 时可在 train.py:61–63 看到 value_refs 作为额外输入传入。

**再看 zip 与解包。** 用两组位置符号说明，下面的 worker0 / worker1 代表句柄，extra0 / extra1 代表额外输入；不是实际运行的数据。

```text
self._actor_handlers = [worker0, worker1]
external_data        = [extra0,  extra1]

zip 按位置给出：       (worker0, extra0), (worker1, extra1)
for actor, ed：        actor=worker0, ed=extra0
                      actor=worker1, ed=extra1
```

每次循环拿到一对，再分别赋给 actor 与 ed。因此，本轮提交可以表示为：worker0 收到 extra0，worker1 收到 extra1；两者还都会收到 rollout_id 与 rollout_data_ref。zip 不依据 ID 查找或重新排序。strict=False 的 zip 会在较短的一侧结束，前面的 assert 用于先拦住长度不等的情况。

**两项公共输入相同，为何还用 zip？** 每次调用除了 rollout_id、rollout_data_ref，还有第三项 `external_data=ed`。zip 配对的是 worker 句柄与这一项额外输入；它不负责配对两项公共输入，也不从 rollout_data_ref 中选 DP 分片。下面两个调用正是这个配对的效果，worker0 / worker1 表示已有的远程句柄：

```python
ref0 = worker0.train.remote(rollout_id, rollout_data_ref, external_data=extra0)
ref1 = worker1.train.remote(rollout_id, rollout_data_ref, external_data=extra1)
```

**最后区分循环取出的元组与放进列表的元素。** zip 产生 `(actor, ed)` 元组，for 把每对拆到两个变量中。列表推导式放入结果的是 for 前面的表达式：这里是 `actor.train.remote(...)` 的返回值。可以把两部分对应起来看：

```python
return [
    actor.train.remote(rollout_id, rollout_data_ref, external_data=ed)  # 放进结果列表
    for actor, ed in zip(self._actor_handlers, external_data, strict=False)  # 本轮取谁
]
```

方括号 `[...]` 是列表推导式：构造列表时就调用 remote 提交任务，并将每次返回的任务结果引用放入列表。可在教学上展开成下面的普通 for 循环；refs 是解释用变量，原源码用的是列表推导式。

```python
refs = []
for actor, ed in zip(self._actor_handlers, external_data, strict=False):
    ref = actor.train.remote(rollout_id, rollout_data_ref, external_data=ed)
    refs.append(ref)
return refs
```

所以返回类型是普通 list，内容形如 `[任务结果引用0, 任务结果引用1]`。这些任务已经提交，但不保证已经执行完；列表中没有保存稍后才调用的函数。圆括号形式 `(表达式 for ...)` 才是生成器表达式；本段返回的不是 generator 对象。

**两条分支的差异是额外输入怎样分配；返回结构相同。** 以下假设两名 worker，rollout_id 与 rollout_data_ref 都作为共同输入传入。

| external_data 的形式 | worker0 收到的额外输入 | worker1 收到的额外输入 | 本次返回 |
| --- | --- | --- | --- |
| 列表 `[extra0, extra1]` | extra0 | extra1 | 两次 train.remote 返回的任务结果引用列表 |
| 非列表，例如 None 或字典 X | 同一个值：None 或 X | 同一个值：None 或 X | 两次 train.remote 返回的任务结果引用列表 |

每次调用产生各自的任务引用；两分支具有相同的返回类型，不表示不同调用返回相同引用对象。worker 数量为 N 时，正常返回列表有 N 项，列表元素都是该次提交返回的引用，不是 `(actor, ed)` 元组。外层 ray.get 再等待这些任务的实际结果。

在当前主线 external_data=None 时，下面的普通分支只遍历 actor，并给每个 worker 传入 None。需要额外输入的调用点可在 train.py:61–63定位：critic 提交后得到 value_refs，作为列表传入 actor 训练。本轮只解释配对，不展开 critic 如何计算。

**局部验证范围**：从固定源码提取原 async_train 方法，搭配只记录调用的 remote 替身，核对了列表配对、None 分支及长度不等三种情况。前两种情况在返回前已记录两次提交，返回类型均为 list；长度不等时报 AssertionError，提交记录为空。具体输出见 局部验证记录。其中 mock-ObjectRef 是替身字符串，不是真实 Ray 对象；没有运行训练。

当前默认后端的选择在 actor_group.py:105，执行入口为 MegatronTrainRayActor.train:400。这里只定位；不进入取数、模型计算或优化器内部。

**引用列表怎样被使用，读完返回哪里**

**2026-10-30 回顾：“调用返回的结果放入 list”中的调用，是 train.remote。** `.remote()` 提交远端 train 执行，并返回代表这次调用结果的 ObjectRef。列表推导式直接保存这个返回对象；取得引用不需要等远端 train 完成，引用对应的值可能尚未就绪。

下面将一次真实接口调用写开作教学说明；ref、value 是解释用局部变量，没有执行 Ray：

```python
ref = actor.train.remote(rollout_id, rollout_data_ref)
value = ray.get(ref)
```

第一行取得 ObjectRef；第二行等待并读取远端 train 的实际返回值。当前策略模型的正常路径调用 train_actor 后将 result 设为 None，再 return result，因此 value 为 None。训练的主要效果保存在模型参数中，不通过这里返回模型。async_train 收集多个 ref，外层 ray.get 一起等这些调用完成。

这里的 actor 变量保存的是**本地持有的远程 worker 句柄**。调用 `actor.train.remote(...)` 向对应 worker 提交一次 train 调用；训练在 worker 进程执行，本地得到一个 ObjectRef，用来等待或取得这次调用的结果。已有 worker 句柄的创建与保存见 actor_group.py:118–134，本轮只核对这一关系，不展开资源创建。

前面的“任务列表”是简称，精确说法是**远程训练调用的结果引用列表**。例如提交上面的两次调用后，返回 `[ref0, ref1]`；每项是一个 ObjectRef 对象，列表既不保存 worker 对象本身，也不保存训练代码或 Sample。拿到引用只表示有了这次调用的结果入口，不表示训练已经完成。

回到 train.py:67 的外层 ray.get。为显示交接，下例把原本一行调用在教学上拆成两句；train_refs 是说明用变量，原源码没有给中间值命名。

```python
train_refs = actor_model.async_train(rollout_id, rollout_data_ref)
ray.get(train_refs)
```

第一句返回任务引用，第二句等待。正常路径中等待成功后，主循环继续到 71 行的完成通知。任务失败可能抛出异常，此处不据此推断其他任务的清理行为。

以当前两名 actor worker 为例，`ray.get([ref0, ref1])` 等待两次训练调用的结果。当前 actor 训练路径正常返回 None，因此取回的值为 `[None, None]`；实际训练发生在 worker 内部。这里保存引用的作用是让主循环能够等本轮训练结束，并不需要返回模型本身。

**当前需要补哪一小块前置**

| 待补关系 | 这一段需要能区分什么 |
| --- | --- |
| 异步结果对象与结果值 | 工作本身、用于等待/取得结果的对象、工作最终返回的值。拿到结果对象与工作执行结束是两件事 |
| 远程句柄与 worker 实例 | 本地 actor 变量持有句柄；目标 worker 在另一进程，remote 提交其方法调用。对象位置和实际执行位置需要一起考虑 |

建议先局部回查 20.3：Future 与结果值，再按需要看 20.4：等待他处交付结果。这里借用的是“通过一个对象等待和取得结果”的共同思路；Ray ObjectRef 不是 asyncio.Future，具体操作仍按各自 API。

当前只确定前置缺口的候选与最小回查位置

</details>

<details>
<summary id="card-train"><code>train</code></summary>

`train.py`

**使用场合**　生成与训练资源已准备好，由 driver 组织多轮 rollout 和训练。rollout_manager 是生成侧远程句柄，actor_model 是 create_training_models 返回的策略模型训练组。

**具体内容**　启动时准备训练组并推送权重；每轮取得训练数据引用，提交并等待训练，通知生成侧本轮完成，再组织权重更新和后续生成。评估按周期安排，资源与 checkpoint 分支负责各自的运行管理。

**本场景的输入与输出**

**整张卡要看懂什么**：按 scope 的总体骨架学习目标，核心是接清 51 行数据输入、67 行训练与等待、71 行消费登记、88–93 行权重同步与恢复；启动和评估先保留作用与位置。下面的分段解释均服务于这一轮主线。

本轮沿 use_critic=False、默认 object-store 传输的正常路径。输入是 args、资源布局 pgs、rollout_manager、每 epoch 的轮次数和 restore_plan；循环开始前训练组已由 16 行创建。先只观察一个外层 rollout_id，生成侧的工作复用前序链路。

整个 train 没有显式返回值，正常结束返回 None。它的主要结果是完成若干轮训练和生成侧权重交接；当前前三段已展开到直接接口，周期评估仍只定位。

**第一段：数据引用从生成侧交给训练侧（51 → 67）**

**先观察 67 行的训练调用，51 行说明它的输入来源。** 本段围绕三个问题：传进去的是什么，训练组将工作交给谁，外层等待什么。需要看内部时，只沿 async_train 的直接提交接口展开，再回到当前两行。

真实语句节选。两行之间省略资源卸载与重建分支，并选中 use_critic=False 分支；后一行之后继续到 71 行的完成通知。

```python
rollout_data_ref = ray.get(rollout_manager.generate.remote(rollout_id))
# 当前无 critic，省略其他配置分支。
ray.get(actor_model.async_train(rollout_id, rollout_data_ref))
```

**进入这里时**，上一阶段的 split_by_dp 会返回按 DP rank 组织的引用列表。沿用 A–H 的结构说明如下；ObjectRef 不是本次真实运行取得的编号。

```text
rollout_data_ref：list
├─ Box.inner → 数据的 ObjectRef → DP rank 0：A、B、E、F 及字段、微批安排
└─ Box.inner → 数据的 ObjectRef → DP rank 1：C、D、G、H 及字段、微批安排
```

- <span tabindex="-1" id="card-train-generate"></span>**51 行：接住生成调用的返回值。** generate.remote 提交远程方法；外层 ray.get 等它返回，得到上述 list。里面指向各 rank 数据的引用仍保存在 Box 中。
- <span tabindex="-1" id="card-train-consume"></span>**67 行：把同一个列表传给训练组。** 本地 RayTrainGroup.async_train 为训练 worker 提交 train.remote 调用，返回这些远程训练任务的引用列表。名字含 async，但这个接口是普通 def，当前不是 asyncio 协程调用。
- **67 行的外层 ray.get：等待训练任务结束。** 当前 actor 路径中，单个 worker 任务正常结束后返回 None；本行等待这一组任务完成，但没有保存对应结果列表，而是随后进入 training_completed 通知。怎样完成训练留给 worker，当前先看清交接。

**当前精读交给哪张卡，读完回到哪里**

**先读 RayTrainGroup.async_train 独立函数卡。** 它接住 rollout_data_ref，给各 worker 提交训练任务，并返回任务结果引用列表；内部核心骨架与输入输出保存在该卡。

回到本函数 67 行后，由外层 `ray.get(...)` 等待这些任务。正常路径中等待成功，再进入 71 行完成通知。原有完整展开保存在 拆卡前快照，本函数继续负责说明数据来路、等待和后续交接。

**2026-10-30 回顾：async_train 返回，不等于整行已经执行完。** 内层先提交调用、交回结果引用列表；外层 ray.get 再等待列表里所有引用对应的训练调用正常完成，才允许主循环继续到完成通知。部分 worker 已结束、仍有其他 worker 在训练时，正常路径继续等待。

下面把原来的嵌套调用拆开作教学说明，refs 是解释用变量，原源码没有这一赋值：

```python
refs = actor_model.async_train(rollout_id, rollout_data_ref)  # 提交训练，取得结果引用列表
ray.get(refs)  # 等待列表内所有训练调用正常完成
ray.get(rollout_manager.training_completed.remote(rollout_id))  # 随后通知本轮完成，并等通知处理完
```

这里等待的是实际远程调用的完成，不是只等引用对象生成。当前 actor 的正常结果为 None，仍然必须等它的训练调用执行结束才能取得这个 None。若远程调用失败，ray.get 可能抛异常，不会按正常成功路径继续发送完成通知。

| 在这段中出现的引用 | 指向什么 | 本层如何使用 |
| --- | --- | --- |
| rollout_data_ref 内部的数据 ObjectRef | 各 DP rank 的训练数据与安排 | 传给训练组，供训练侧取用 |
| async_train 返回的任务 ObjectRef 列表 | 各训练 worker 的运行结果 | 用 ray.get 等待全部完成 |

前一份列表按 DP rank 组织；后一份列表按训练 worker 组织。一个 DP 副本可能跨多个 worker，所以不能凭本例有两个数据分片就断言只提交两个训练任务。

**这段走完后**：训练调用已经结束，可以继续到 71 行通知生成侧本轮完成。此时还没有走到 89 行的生成侧权重更新。

| 需要回查时进入 | 看清什么后返回 |
| --- | --- |
| split_by_dp 收尾 | 看清 Box 包裹的数据引用后，回到 51 行接收这个列表 |
| async_train 函数卡 | 只核对提交 worker 调用及返回任务引用，回到 67 行的 ray.get |

<span tabindex="-1" id="card-train-completed"></span>**第二段：训练结束后通知管理侧（71）**

**先分清主循环中的两个独立调用：**

| 调用位置 | 调用链 | 真正改变什么 |
| --- | --- | --- |
| 71 行 `training_completed(rollout_id)` | RolloutManager → BatchBuilder → 有批次时调用 controller.finish_batch | 更新这批训练数据的消费进度，移除其未完成登记并保存 |
| 88 行 `pause_rollout_admission()` | RolloutManager → 已注册的后台 worker / 调度器的 pause | 暂停领取和启动新的生成任务 |

同一个 RolloutManager 提供这两个入口，但它们操作不同对象。controller.finish_batch 完成后返回，不决定停止 rollout；主循环随后在 88 行另行发起暂停。71 行的外层 ray.get 等的是登记调用完成，不是只等消息发送出去。若没有登记批次，则 71 行通知直接正常返回。

上一行已经等待本轮训练成功结束，现在向管理器提交完成通知，并等通知处理完：

```python
ray.get(rollout_manager.training_completed.remote(rollout_id))
```

具体方法见 **RolloutManager.training_completed 函数卡**。它转交给 BatchBuilder；当前默认路径的 batch_id=None，所以直接结束。存在批次记录时才核对轮次并通知 controller.finish_batch，让需要批次管理的数据路径收尾。

本行返回值在正常路径中为 None，调用方不保存它。这里完成的是通知处理；后面的 checkpoint、生成侧权重更新仍有各自的位置。

<span tabindex="-1" id="card-train-publish"></span>**第三段：先暂停接纳，再更新权重，按需恢复（88–93）**

**从暂停接口返回后，进入 89 行的 RayTrainGroup.update_weights**，只看同步调用的提交与内部等待。需要回顾暂停时使用 pause_rollout_admission 卡片，父卡继续保留完整组合。

**当前回看：训练与同步改变的是两处参数。** 67 行的 async_train 和外层 ray.get 已完成训练侧的参数更新；89 行再把这份训练结果同步给生成侧。先看两次调用的区别，不要把后者理解为训练完成后才开始计算训练侧的新权重。

这里区分执行顺序与精读重点。执行时先进入 pause_rollout_admission；阅读时先把这一步的接口含义说清，再重点进入 update_weights。

```python
was_paused = ray.get(rollout_manager.pause_rollout_admission.remote())  # 88：暂停新任务接纳
actor_model.update_weights()                                        # 89：更新权重并等待
if rollout_id + 1 < args.num_rollout:                                 # 92：还有下一轮
    ray.get(rollout_manager.resume_rollout_admission.remote(was_paused)) # 93：按原状态恢复
```

- **暂停范围**：管理器找到已注册的 fully_async consumer，调用 pause(drain=False)，停止后台调度的新任务接纳；此处不会直接取消全部在途生成，也不表示将整个模型 HTTP 服务关掉。没有对应 consumer 时返回 True，没有额外暂停动作。
- **was_paused 是原状态**：记录调用前是否已暂停，不是暂停是否成功。后面只有原先未暂停时才恢复；原来暂停的 producer 保持原状态。
- **精读中间调用**：RayTrainGroup.update_weights 卡片 解释提交更新与内部等待。更新的通信机制留在下层。本轮训练计算已由 67 行等待结束；当前是把新权重同步给生成侧，训练 worker 仍参与同步，主循环尚未进入下一轮训练。
- **恢复的条件**：外层有下一轮才调用 resume；管理器再依据 was_paused 决定是否真正恢复。最后一轮不为新的训练 rollout 恢复接纳。

pause 的粒度与原状态返回依据是 rollout.py:151–158、AsyncRolloutWorker.pause:114–122 及分布式 producer 的 pause:209–226；本轮只核对接口，不重新阅读 worker 全部调度。

**下一个观察点是上面 92–93 行的恢复接纳。** 从 update_weights 卡回来后，只需对照“还有没有下一轮”和“was_paused 记录的原状态”。必要时回查 resume_rollout_admission:156–158，不继续展开整个 worker 调度。

现在单独使用 RolloutManager.resume_rollout_admission 卡片：先读外层是否还有下一轮，再看方法是否应该恢复原状态，最后只核对后台将 paused 设为 False 的效果。

**2026-10-30 回看：这里恢复的是什么**

“接纳”指后台 rollout producer 继续领取、启动新的生成任务。它与前面的 training_completed 分属两项管理：后者登记已经训练完的批次；这里控制接下来是否还允许新任务进入生成流程。

先看用途：本轮 async_train 已在训练侧算出新参数；update_weights将它们同步给生成引擎。同步前暂停新任务接纳，同步后再按条件放开，让后续生成可以使用更新后的参数。暂停新接纳不表示所有已有任务都被取消，恢复也不是重新训练、重启服务或重跑旧任务。

两个条件分在两层：

1. train.py:92 检查还存在下一轮，才调用恢复接口；最后一轮无需再为下一轮接入任务。
2. RolloutManager.resume_rollout_admission 检查 was_paused。它保存的是这次暂停之前的状态；原先未暂停才调用 producer.resume，原先已暂停则保持原状态。

| 暂停前 | 同步时 | 同步后还有下一轮 |
| --- | --- | --- |
| 可以接新任务，was_paused=False | 暂停接新任务 | 恢复接新任务 |
| 已经暂停，was_paused=True | 保持暂停 | 保持原来的暂停 |

<span tabindex="-1" id="card-train-evaluate"></span>**第四段：按条件评估，随后进入下一轮（98–99，仅定位）**

本方法的评估职责已单独整理在 RolloutManager.eval 短期记忆。父卡保留触发条件和主循环交接，子卡说明评估调用及结果去向。

本轮训练后的权重已同步，恢复接纳也已经按条件处理。主循环最后检查是否到达评估时点：

```python
if should_run_periodic_action(rollout_id, args.eval_interval, num_rollout_per_epoch):  # 判断是否到评估时点
    ray.get(rollout_manager.eval.remote(rollout_id))  # 提交评估，并等本次评估处理完成
```

这里只需接清三件事：

1. **什么时候评估**：eval_interval=None 时关闭这个周期评估；启用后，按 rollout_id+1 达到指定间隔或 epoch 边界时触发。这里只定位判断规则，不另展开调度工具。
2. **交给谁处理**：RolloutManager.eval 在正常路径中以 evaluation=True 调用评估生成实现，整理并记录评估结果；本处观察训练后模型的表现，不调用训练组做新的梯度训练。
3. **之后去哪里**：本次评估处理完成，或条件不满足跳过评估后，当前 for 循环体结束；还有下一轮就回到生成入口，所有轮次结束则离开 train。

源码依据：misc.py:119–140 的周期判断；rollout.py:392–412 的 eval 入口。当前只定位正常调用及返回位置，不进入评估数据集、评分和日志的内部实现，也没有运行评估。完整主线仍见 scope。

</details>

<details>
<summary id="card-batchbuilder-split_by_dp"><code>BatchBuilder.split_by_dp</code></summary>

`slime/data/batch_builder.py`

**使用场合**　convert 返回的是全体样本的一份训练字段字典，而数据并行训练需要明确每个副本使用哪些样本、分成哪些小批次计算。split_by_dp 负责准备各个 DP rank 能使用的数据与安排。DP 是 Data Parallel（数据并行）；rank 是数据并行编号，不直接等同于一台机器或一张 GPU。训练并行配置已设置到 BatchBuilder。

**具体内容**　① 调用 build_dp_schedule 制定每个 rank 的样本分工和小批次安排；② 按计划选择 tokens、reward、mask 等配套字段；③ 附上安排、准备张量或存储视图，返回包装好的数据引用。长度和批次配置用于第一项决策；本函数组织这三项交接，具体分组与分配策略由调度函数实现。

**本场景的输入与输出**

**收尾位置：把刚才的 A–H 分配计划变成可交付的数据**

```text
已有训练字段 data + 刚算好的索引计划
  → ① 按 partition 取配套字段         520–521
  → ② 附上本 rank 的安排，准备张量     499–504、522–523
  → ③ 发布并返回两份数据引用           527–530
```

这次例子的输入仍是 A–H、每份完整长度 4、每个微批 2 份样本；为展示实际字段选择，给每份样本补充下面这些构造值。每行 tokens 的前两项表示输入，后两项表示响应，因此 loss_mask 的长度为 2。这里只展示当前要观察的字段。

```python
data["tokens"] = [
    [101, 201, 301, 401],  # A
    [101, 202, 302, 402],  # B
    [101, 203, 303, 403],  # C
    [101, 204, 304, 404],  # D
    [101, 205, 305, 405],  # E
    [101, 206, 306, 406],  # F
    [101, 207, 307, 407],  # G
    [101, 208, 308, 408],  # H
]
data["rewards"] = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]
data["response_lengths"] = [2] * 8
data["loss_masks"] = [[1, 1] for _ in range(8)]
```

已有的计划不变：

```python
partitions = [[0, 1, 4, 5], [2, 3, 6, 7]]
micro_batch_indices = [[[0, 1], [2, 3]], [[0, 1], [2, 3]]]
num_microbatches = [2]
global_batch_sizes = [8]
```

**① 同一组位置取出 tokens、reward、mask**

在 `for rank, partition in enumerate(partitions)` 的每一轮，源码 520–521 执行：

```python
value = {key: [data[key][index] for index in partition] for key in fields if key in data}
value.update({key: data[key] for key in ("raw_reward", "total_lengths") if key in data})
```

fields 是此前准备的按样本选择的字段清单。每个字段使用同一个 partition，所以一份样本的 tokens、reward、mask 一起交给同一 rank。放大 rank 0 的结果，下面是张量化前的字段节选：

```python
value["tokens"] = [
    [101, 201, 301, 401],  # A
    [101, 202, 302, 402],  # B
    [101, 205, 305, 405],  # E
    [101, 206, 306, 406],  # F
]
value["rewards"] = [1.0, 2.0, 5.0, 6.0]
value["loss_masks"] = [[1, 1], [1, 1], [1, 1], [1, 1]]
```

| 这一轮 | 使用的 partition | 取出的样本 | 取出的 rewards |
| --- | --- | --- | --- |
| rank 0 | [0,1,4,5] | A、B、E、F | [1.0,2.0,5.0,6.0] |
| rank 1 | [2,3,6,7] | C、D、G、H | [3.0,4.0,7.0,8.0] |

raw_reward 和 total_lengths 有单独用途：它们保留全局数组，供全局统计及负载指标使用。其余列入 fields 的字段按 partition 选取；原 data 中的样本并未被删除。

**② 附上本 rank 的微批安排，再整理字段类型**

**所在函数：BatchBuilder.split_by_dp。** ①②③都是它内部的处理阶段；本段的附加与类型整理对应 522–523 行入口。这里添加函数引用，是为了标明当前仍在父函数中。

循环开始时已经为本 rank 建好 schedule（499–504）；取完字段后将它附到 value 并整理张量（522–523）：

```python
schedule = {
    "partition": partition,
    "global_batch_sizes": global_batch_sizes,
    "num_microbatches": num_microbatches,
    "micro_batch_indices": micro_batch_indices[rank],
}
# 中间的字段选择见①。
value.update(schedule)
tensorize_rollout_data_for_training(value)
```

以 rank 0 为例，value 中现在既有 A、B、E、F 的字段，也有下面的安排：

```python
{
    "partition": [0, 1, 4, 5],
    "micro_batch_indices": [[0, 1], [2, 3]],
    "num_microbatches": [2],
    "global_batch_sizes": [8],
}
```

这里的 `[[0,1],[2,3]]` 正好作用于局部样本顺序 `[A,B,E,F]`：先算 A、B，再算 E、F。后两项计数仍按训练步排列，所以两份 rank 数据都携带 [2] 与 [8]。

tensorize_rollout_data_for_training 原地整理字段类型。例如每条 tokens 变成 CPU 上的整数 Tensor，loss_masks 也转换为整数 Tensor；rewards 在这个函数中仍是数值列表。**样本顺序和刚才的微批索引保持对应**，这里开始具备训练端接收所需的数据形式。

**③ 返回两个 DP 副本各自的数据引用**

**所在函数：BatchBuilder.split_by_dp。** 最外层的 result 是一个 list，里面的每一项是一个 Box；Box 里面保存 ObjectRef，ObjectRef 指向已经准备好的 value。

默认路径在每轮末尾发布该 rank 的 value；循环结束后返回列表：

```python
result.append(Box(ray.put(value)))
# 全部 rank 处理结束后：
return result
```

为了看清执行顺序，把上面一行等价展开成三个动作；下面变量名是讲解时引入的，源码保持上面的单行写法：

```python
data_ref = ray.put(value)     # 先存放数据，得到 ObjectRef
boxed_ref = Box(data_ref)     # 再用 Box 保存这个引用
result.append(boxed_ref)      # 最后向 list 追加这一项
```

Ray 在这里提供数据存储与跨进程传递能力。[ray.put 的官方说明](https://docs.ray.io/en/latest/ray-core/api/doc/ray.put.html)明确：它接收一个对象，将其放入对象存储，返回该对象的引用。**引用用于后续取到数据，实际 value 保存在对象存储中。**

Box 的本地实现只是把传入对象保存在 `_inner`，并提供 `inner` 属性读取它。因此这里先调用 Ray，再构造 Box；Box 的构造函数没有调用 Ray。

```text
result：list
├─ 第 0 项：Box
│   └─ inner：ObjectRef → DP rank 0 的 value
│                         样本 A、B、E、F + 配套字段 + 微批安排
└─ 第 1 项：Box
    └─ inner：ObjectRef → DP rank 1 的 value
                          样本 C、D、G、H + 配套字段 + 微批安排
```

**把“这个节点的数据”理解为“这个 DP rank 分到的数据”更准确。** DP rank 与物理节点、GPU 的对应关系由训练部署决定。当前每项引用关联该 rank 分到的样本及其训练字段和安排；一个 list 收集两个 rank 的两项包装引用。这里展示的是源码关系，未实际调用 Ray 获取引用编号。

到这里，当前数据准备链已接起来：

```text
Sample 列表
  → convert：整理成全体训练字段
  → build_dp_schedule：计算样本与微批的索引计划
  → split_by_dp：按计划准备各 rank 数据并交回引用
```

**① 准备分配表：完整长度 → 调度函数（453–463）**

```python
total_lengths = data.get("total_lengths")
if total_lengths is None:
    total_lengths = [len(tokens) for tokens in data["tokens"]]
data["total_lengths"] = total_lengths
partitions, micro_batch_indices, num_microbatches, global_batch_sizes = build_dp_schedule(
    self.args,
    self.train_parallel_config,
    total_lengths,
    global_batch_size=self.args.global_batch_size,
    rollout_indices=data["rollout_ids"],
)
```

- 本例完整 token 长度是 `[3, 4]`，它包括每份样本的输入与响应部分，和 response_lengths 的 `[2, 3]` 不同。这里保存长度列表，没有求和成 7；data 会新增 total_lengths 字段。
- build_dp_schedule 根据长度、并行与批次配置、rollout 归属，给出样本和小批次的安排。初读时保留为黑箱；已有两份样本的具体调度例子。
- partitions 决定每个 rank 取哪些**输入位置**；micro_batch_indices 决定 rank 内怎样组成 micro-batch；另外两项保存各训练步的小批次数和全局批次大小。

初读时为了看清下一段如何取字段，假设调度函数给出下面这个合法安排。本轮已在两个 rank、global_batch_size=2、micro_batch_size=1、关闭动态分批与负载均衡的配置下，隔离运行调度函数得到相同结果；完整配置与实际输出可回查。这不表示任意配置都会得到相同安排，也不表示已运行完整 split_by_dp。

```python
partitions = [[0], [1]]
micro_batch_indices = [[[0]], [[0]]]
num_microbatches = [1]
global_batch_sizes = [2]
```

第 0 个 rank 取输入位置 0，第 1 个 rank 取输入位置 1。`partition` 里的 0、1 是列表位置，不是 sample_indices 的 100、101，也不是 rollout_ids 的 10、20。每个 rank 分到一份样本，所以各自 micro-batch 中的本地下标都是 0。

**② 按同一组下标取字段：每个 rank 得到什么（497–523）**

下面摘取 object-store 路径；fields 是源码 464–485 的分片字段列表，包含 tokens、response_lengths、rewards、loss_masks、sample_indices、rollout_ids 等，完整清单先不背诵。

```python
for rank, partition in enumerate(partitions):
    schedule = {
        "partition": partition,
        "global_batch_sizes": global_batch_sizes,
        "num_microbatches": num_microbatches,
        "micro_batch_indices": micro_batch_indices[rank],
    }
    value = {key: [data[key][index] for index in partition] for key in fields if key in data}
    value.update({key: data[key] for key in ("raw_reward", "total_lengths") if key in data})
    value.update(schedule)
    tensorize_rollout_data_for_training(value)
```

**2026-10-29 带读：跟踪一次循环。** 本例的 partitions 是 `[[0], [1]]`。循环第一轮得到 `rank=0, partition=[0]`；第二轮得到 `rank=1, partition=[1]`。rank 表示这份数据准备给谁；partition 列出要从完整 data 中取哪些样本位置；value 是本轮新建的数据字典。

只看第二轮，并把取值表达式中的变量代入：

```python
# 原 data 仍然包含两份样本。这里是原表达式的代入说明。
data["tokens"][1]   # [101, 301, 302, 303]
data["rewards"][1]  # 1.0

# 列表推导仍返回列表，因此本轮 value 的字段节选为：
{
    "tokens": [[101, 301, 302, 303]],
    "rewards": [1.0],
}
```

这轮取得第二份样本的配套字段，原 data 中的样本没有因此被删除。随后附上本 rank 的小批次安排，整理张量类型并保存引用。下一轮或返回的位置都由同一个父函数控制；此处不进入调度算法或训练内部。

下面将两轮并排，列出张量化前的字段节选：

| 字段 | rank 0 的 value | rank 1 的 value |
| --- | --- | --- |
| sample_indices | `[100]` | `[101]` |
| tokens | `[[101, 201, 202]]` | `[[101, 301, 302, 303]]` |
| response_lengths | `[2]` | `[3]` |
| rewards | `[-1.0]` | `[1.0]` |
| loss_masks | `[[1, 1]]` | `[[1, 1, 1]]` |
| rollout_ids | `[10]` | `[20]` |
| rollout_mask_sums | `[2]` | `[3]` |
| partition | `[0]` | `[1]` |
| micro_batch_indices | `[[0]]` | `[[0]]` |

这里有一个明确的例外：**raw_reward 和 total_lengths 保留全局数组**，所以两个 rank 都携带 `[1.0, 3.0]` 和 `[3, 4]`，用于全局奖励统计与负载指标。它们不按 partition 切短。两个 rank 也都携带 global_batch_sizes=[2]、num_microbatches=[1]；其余已存在的分片字段继续按同一下标选择。

随后 tensorize_rollout_data_for_training 原地整理 value：例如 tokens 的每条序列成为 CPU Tensor，loss_masks 也转为 Tensor，rollout_mask_sums 转为浮点 Tensor；rewards 仍是对应的数值列表。本轮只认识这项类型变化，不展开张量化内部。

**③ 返回：每个 rank 一份数据引用（527–530）**

源码在进入上述循环前准备 result=[]，每个 rank 的 value 准备好后执行：

```python
result.append(Box(ray.put(value)))
# 全部 rank 处理完后：
return result
```

ray.put 将数据放进对象存储并返回 ObjectRef，Box 包住该引用。下面是**形状示意**，ref_rank0 / ref_rank1 不是实际运行取得的编号：

```text
result
├─ [0] Box → .inner: ObjectRef → rank 0 的数据与 schedule
└─ [1] Box → .inner: ObjectRef → rank 1 的数据与 schedule
```

因此本例返回列表有两项；每项不是一份 Sample，也不是直接返回普通字典。它交回调用方，后续由训练流程使用。此处没有开始训练或同步梯度。

[返回 1c · 训练侧怎样消费这些引用](#card-train-consume)

</details>

{{< reading-card-navigation >}}
