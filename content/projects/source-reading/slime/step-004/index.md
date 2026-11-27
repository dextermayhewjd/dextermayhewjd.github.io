---
title: "004 · 从会话轨迹到 Sample 列表"
weight: 5
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

- **整体目标**：理解 Coding Agent / Coding RL 的运行流程。
- **本步问题**：已有会话轨迹怎样结合评测得到的 `reward` 和基础样本 `base_sample`，导出交回主流程的 `Sample` 列表？
- **阅读范围**：沿 `evaluation=False` 路径，从 `finish_session` 进入，读清会话收尾、轨迹导出和文本补全，到样本列表返回为止。

### 2. 指挥官函数

- **整体位置**：Step 003 返回评测结果后，`_generate` 进入样本导出阶段，将已有轨迹、奖励和基础样本接起来。
- **本步指挥官**：[BaseAdapter.finish_session](#card-baseadapter-finish_session)，新版源码位于 [slime/agent/adapters/common.py:314–345](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L314-L345)；调用位置为 [generate.py:326–336](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L326-L336)。
- **选择理由**：它先收尾会话，再委托轨迹导出，最后补齐样本文本并返回列表，串联了本步需要理解的完整交接。

### 3. 给出真正干活的核心骨架

#### 3.1 继承整体骨架，定位第 7 项

沿用 Step 0 的 `evaluation=False` 正常路径。以下为教学裁剪：省略大部分参数、配置、检查、追踪、日志与异常包装，保留核心调用及其顺序；`baseline` 保留以接回 Step 002 的补丁来源。

```python
adapter.open_session(...)                               # 1. 登记会话
async with boot_agent_sandbox(...) as sb:                # 2. 启动执行沙箱
    baseline = await swe.prepare_workspace(...)         # 3. 准备工作区，取得初始快照
    agent_exit_code = await harness.run(...)             # 4. 运行 CLI，等待结束
    # CLI 运行期间，通过 HTTP 进入 Step 001 并逐轮记录轨迹
    agent_metrics = await harness.collect_metrics(...) # Step 002：读取运行统计
    diff_text = await swe.git_diff(sb, ..., baseline)     # 5. Step 002：提取代码补丁

reward, applied_cleanly = await swe.run_evaluation(...)  # 6. Step 003：独立评测
samples = await adapter.finish_session(...)              # 7. 本步：导出训练样本
...  # 检查空结果，附加退出信息与截断状态；最终还有会话清理
return samples
```

本步进入第 7 项，此时执行沙箱已退出，评测也已返回。`evaluation=True` 会在此前返回评估结果，不进入这次样本导出。

#### 3.2 本步接住什么

- **已有轨迹**：Step 001 通过 `manager.record_turn` 留下逐轮记录，保存在 manager 中；调用处的 `session_id` 传入后名为 `sid`，用于找到本次会话。
- **基础字段与奖励**：`base_sample` 提供编号、prompt 等任务基础字段，`reward` 来自 Step 003；轨迹仍从 manager 中取得。
- **附加信息**：Step 002 的 `agent_metrics` 随 `extra_metadata` 传入，与任务标识等信息一起用于样本记录。

实际调用见 [generate.py:326–336](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L326-L336)。

#### 3.3 局部骨架与阅读导航

以下从 [finish_session:330–345](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L330-L345)裁剪：参数与长度上限的读取细节省略，保留处理顺序和解码条件。

```python
await self.shutdown_session(...)                 # 330：关闭入口，处理未结束的请求
session = self.store.pop(...)                    # 331：取出并移除会话配置
max_sample_tokens = ...                          # 332：取得样本长度上限
samples = self.manager.get_trajectory(...)        # 333–339：导出样本列表
for s in samples:                                # 340–344：补上样本文本
    rlen = int(s.response_length or 0)
    s.response = self.tokenizer.decode(...) if rlen and s.tokens else ""
return samples                                   # 345：交回 _generate
```

| 阅读位置与入口 | 看清什么 | 返回或继续位置 |
| --- | --- | --- |
| 入口 [BaseAdapter.finish_session](#card-baseadapter-finish_session) | 会话标识、奖励与基础样本在哪里汇合。[源码 314–345 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L314-L345) | 依次看①–⑤ |
| ① [shutdown_session · 会话收尾](#card-baseadapter-shutdown_session) | 关闭会话入口，等待并处理未结束的请求。[源码 294–312 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L294-L312) | 回到 `finish_session:331` 取配置 |
| ② [store.pop · 取会话配置](#card-finish-config) | 取走会话配置，得到导出所需的长度上限。[源码 331–332 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L331-L332) | 到 `333` 委托导出 |
| ③ [get_trajectory · 导出轨迹](#card-trajectorymanager-get_trajectory) | 按 `sid` 取轨迹路径、委托组装、赋奖励并返回样本。[源码 405–442 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L405-L442) | 回到 `finish_session:340` 接住列表 |
| ④ [s.response · 补响应文本](#card-finish-response) | 按 `response_length` 解码样本尾部 token，写入 `response`。[源码 340–344 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L340-L344) | 到 `345` 返回列表 |
| ⑤ [return samples · 交回列表](#card-finish-samples) | 查看教学样例中返回的 `Sample` 字段。[源码 345 行](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L345) | 外层从 `_generate:337` 继续处理 |

**停止条件**：能接清“会话收尾 → 配置取出 → 轨迹与奖励交成样本 → 补文本 → 返回列表”。跨循环提交、`_chain_to_samples`、分段、mask 算法及训练端消费留待按需深入；外层的空结果检查、状态处理和最终清理先保留位置。实际接续以唯一路线为准。

### 版本说明

- **源码基准**：`18868a79b0b083a093798a94ed0f8cb4f71b9c14`；本页入口、整体骨架、局部骨架与导航行号已按此版本校准，见本轮核对。
- **历史版本**：旧版 scope保留 `2f2318653f6f794dddd321eff7c9d4b7b174643f` 下的原文与来源。
- **本轮校准**：三张主流程卡片与 task flow 已按 `18868a79` 对齐。历史实验与数值样例保留原依据；内层组装算法及附加字段的完整行为未在本轮展开。

{{< step-reading-panes overviewCalls="_generate" stage="7. 本步" tables="0"
    flow="slime/topics/01-coding-agent-rl/steps/step-004-trajectory-to-samples"
    aliases="self.shutdown_session=BaseAdapter.shutdown_session,self.manager.get_trajectory=TrajectoryManager.get_trajectory,self.store.pop=card-finish-config,root.leaves=card-node-path,routing_leaf.path_from_root=card-node-path,self._chain_to_samples=card-trajectory-path,samples.extend=card-trajectory-path,s.reward=card-trajectory-reward,s.response=card-finish-response,self.tokenizer.decode=card-finish-response,samples=card-finish-samples" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-baseadapter-finish_session"><code>BaseAdapter.finish_session</code></summary>

[`slime/agent/adapters/common.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L314-L345)

**使用场合**　Coding Agent 已结束，`_generate` 已拿到评测奖励。在 `evaluation=False` 路径中，调用本函数把该会话已有的生成轨迹交成训练样本。

**具体内容**　先关闭会话入口并处理未结束的请求，取出会话的长度配置；把 `sid`、`base_sample`、`reward`、额外 metadata 与长度上限交给 `manager.get_trajectory`。拿到样本列表后，逐个解码样本尾部，补上 `response` 再返回。具体的 token、mask 与 logprob 组装由 manager 完成。

**本场景的输入与输出**

下面保留 2026-10-21 的最小教学构造，字段值属于历史示例；本轮只对照当前源码解释主流程，没有重新运行完整导出。新版另带权重版本、统计、追踪和可选 replay 字段，此处仍按基本字段节选阅读。

教学构造：同一会话只有一轮“修复加法函数。”，已记录假设回复“已修复。”，评测奖励取 `1.0`。沿用前序的 Anthropic Adapter 场景，执行的是共同继承的本方法。本例没有在途请求、分叉或长度截断；它用于观察导出数据，不代表真实修复成功的任务。

**输入**：显式参数如下。`wait_timeout` 使用默认的 `5.0` 秒；它传给会话收尾，不是模型生成的超时参数。

```python
sid = "sid-demo"
base_sample = Sample(index=7, group_index=0, prompt="修复加法函数。", session_id=sid)
reward = 1.0
extra_metadata = {"grading_solved": True, "instance_id": "demo-1"}
```

还需要 `self` 中已经存在的状态：`self.store[sid].max_context_tokens = 4096`；`self.manager` 已通过 `record_turn` 保存本例的消息与下面这份生成记录。**轨迹不是从 `base_sample` 中取出的。**

```python
prompt_ids = [248045, 846, 198, 103833, 135998, 103733, 1710,
              248046, 198, 248045, 74455, 198, 248068, 198]
turn = TurnRecord(
    prompt_ids=prompt_ids,
    output_ids=[96221, 103833, 1710, 248046],
    output_log_probs=[-0.1, -0.2, -0.3, -0.4],
    finish_reason="stop",
    ill_formed=False,
)
```

token ID 来自本地 tokenizer 对构造文本的实际编码；logprob 是构造值。完整的消息输入与复核边界见折叠来源。

<strong id="card-finish-samples" tabindex="-1">输出样例</strong>　本例返回 `[s]`，下面列出这个 `Sample` 的部分字段。

```python
s.index = 7
s.group_index = 0
s.rollout_id = 7
s.prompt = "修复加法函数。"
s.tokens = prompt_ids + [96221, 103833, 1710, 248046]  # 共 18 个 token
s.response_length = 4
s.loss_mask = [1, 1, 1, 1]
s.rollout_log_probs = [-0.1, -0.2, -0.3, -0.4]
s.reward = 1.0
s.response = "已修复。<|im_end|>"
s.status = Sample.Status.COMPLETED
s.metadata = {
    "grading_solved": True, "instance_id": "demo-1",
    "truncated": False, "use_tool": False, "ill_formed": False,
}
```

- `tokens` 包括初始 prompt 和后面的 response 区；本例的 `loss_mask`、`rollout_log_probs` 对齐后面 4 个 token。每个导出样本获得传入的完整 `reward`。
- 输出是新建的样本；`base_sample` 没有被原地填满，也不是所有字段都原样复制。例如本路径输出的 `s.session_id` 仍为默认 `None`；样本身份字段和 metadata 的具体组装由 manager 负责。
- 导出后，该 `sid` 的会话配置与 manager 轨迹被移除，`sid` 保留在关闭集合中；本例再次调用返回 `[]`。外层 `generate` 会处理空结果，并在非空样本上另补 `agent_exit_code`。

**函数内部怎样完成这次导出**

<strong id="card-finish-config" tabindex="-1">1. 会话标识 → 收尾后的长度配置（330–332）</strong>

```python
await self.shutdown_session(sid, wait_timeout=wait_timeout)
session = self.store.pop(sid, None)
max_sample_tokens = int(getattr(session, "max_context_tokens", 0) or 0) if session is not None else 0
```

- **`sid` → 收尾**：`shutdown_session` 标记关闭并处理已登记的请求 Task；本例没有在途请求，可直接返回。等待、超时取消与跨循环交接已展开到独立函数卡片，那里的有任务示例用于补看本例未经过的分支。
- **为什么在导出前做**：进行中的 `_run_turn` 可能还会调用 `record_turn` 写入轨迹。先处理这些请求，再进入下面的配置移除和轨迹导出，才能在正常收尾路径中完成交接。`shutdown_session` 自身不移除 `store` 中的配置或 manager 中的轨迹树。
- **`store` → `session`**：`self.store.pop(sid, None)` 移除 `sid` 对应的字典条目，同时把原来的 `Session` 对象返回给局部变量 `session`。这个对象含 `sampling_defaults` 与 `max_context_tokens`，没有逐轮轨迹；对象仍可经 `session` 读取，移除登记不等于立刻销毁对象。若条目不存在，则得到 `None`。
- **`session` → `max_sample_tokens`**：本例得到 `4096`，用于下一段限制导出样本的 token 总长度。缺少会话或未配置时传 `0`，表示不在此处施加该长度上限。

这里与后续的轨迹移除是两件事：

| 操作 | 操作之后，本例的数据在哪里 |
| --- | --- |
| 本段 `self.store.pop(sid, None)` | 配置对象由 `session` 接住；轨迹树仍在 `self.manager` 中 |
| 后续 `get_trajectory` 内的 `_trees.pop(sid, None)` | 已导出的数据由 `samples` 接住；manager 移除该会话整棵树的登记 |

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| [shutdown_session · 关闭入口、处理在途请求](#card-baseadapter-shutdown_session) | 收尾返回后，在本段读取 `session` 与长度上限，再进入轨迹导出 |

**2. 已有轨迹与任务结果 → Sample 列表（333–339）**

```python
samples = self.manager.get_trajectory(
    sid,
    base_sample=base_sample,
    reward=reward,
    extra_metadata=extra_metadata,
    max_sample_tokens=max_sample_tokens,
)
```

- **找到已有记录**：`sid` 定位 manager 中的会话树；此前的 `record_turn` 已经提供消息与生成事实。
- **合入任务信息**：`base_sample` 提供基础字段，`reward` 是评测分数，`extra_metadata` 携带评分和任务标识。
- **接住 `samples`**：manager 负责组织 token、mask、logprob 等字段并消费轨迹。本例得到一个样本，此时 `response` 还等下一段填入；实际会话可能导出零个、一个或多个样本。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| [get_trajectory · 路径遍历与样本导出](#card-trajectorymanager-get_trajectory) | 接住 `samples`，使用各自的 `tokens` 与 `response_length` 补文本 |

<strong id="card-finish-response" tabindex="-1">3. 样本尾部 token → 文本 response 并返回（340–345）</strong>

```python
for s in samples:
    rlen = int(s.response_length or 0)
    s.response = (
        self.tokenizer.decode(s.tokens[-rlen:], skip_special_tokens=False) if rlen and s.tokens else ""
    )
return samples
```

- **确定解码范围**：本例 `rlen=4`，因此只取 `tokens` 最后 4 个编号，不把开头 14 个 prompt token 一起解码。
- **补上字符串**：得到 `"已修复。<|im_end|>"`，其中结束标记因 `skip_special_tokens=False` 被保留。没有可解码的 response 区时填空字符串。
- **交回同一列表**：这段只补 `response`；token、mask、logprob 和奖励已经由上一段得到。
- **保留多轮边界**：多轮样本的 response 区可能还包含工具结果等上下文，不能一概当成“最后一条助手回复”；哪些位置用于训练由 `loss_mask` 区分，具体组装留给 manager 的阅读。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| 此前的 tok.decode | 复用编号到字符串的职责；本次输入是样本尾部，结果写入 `s.response` |

</details>

<details>
<summary id="card-baseadapter-shutdown_session"><code>BaseAdapter.shutdown_session</code></summary>

[`slime/agent/adapters/common.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L294-L312)

**使用场合**　`finish_session` 导出轨迹前，先处理仍可能写入轨迹的请求。

**具体内容**　标记会话关闭，取出当前 `sid` 的未完成 Task，在这些 Task 所属的循环中等待和取消。

**本场景的输入与输出**

- **已有条件**：`sid="sid-demo"`，`wait_timeout=5.0`；`inflight[sid]` 中仍有一个未结束的请求 Task。字段含义统一见 BaseAdapter 类卡片，执行编号的含义见 sid 说明。
- **正常结果**：返回 `None`；`closed` 留下关闭标记，当前 sid 的任务登记被取走，所取出的请求 Task 已结束。会话配置与轨迹仍保留，交给调用方继续处理。

**状态变化与跨循环交接**

当前调用场景中，A 是调用方循环，B 是 Adapter HTTP 服务的循环，二者位于同一进程的不同线程。双线框内均为本函数的直接职责，包含内部协程 `_drain`；框外的 HTTP 请求 Task 是已经运行的协同对象。

图中编号对应下方三段源码：第 2 段先在 A 中定义，经第 3 段提交后才在 B 中执行。无任务时从第 1 段直接返回。

```text
╔ shutdown_session: direct code ═══════════════════════╗
║ Loop A / caller                                      ║
║ [1] closed.add(sid); pop/filter inflight[sid]        ║
║     no unfinished tasks -> return None               ║
║ [2] define _drain()                                  ║
║ [3] run_coroutine_threadsafe(_drain(), loop)         ║
║     await wrap_future(...)  (caller suspended)       ║
║                      |                               ║
║                      v                               ║
║ Loop B / Adapter HTTP                                ║
║ [2] _drain body: wait(tasks, timeout)                ║
║     if pending: cancel -> gather                     ║
║                      |                               ║
║                      | completion                    ║
║                      v                               ║
║ Loop A / caller                                      ║
║ [3] resume -> return None                            ║
╚══════════════════════════════════════════════════════╝
Background: existing HTTP request Tasks on loop B
```

**1. 在 A 中标记关闭、取出任务（296–299）**

```python
self.closed.add(sid)
tasks = [t for t in self.inflight.pop(sid, ()) if not t.done()]
if not tasks:
    return
```

- 关闭的是已有会话的新请求入口；`_run_turn:397–399` 检查标记并返回 `503`。
- `pop` 移除当前 `sid` 的登记，未完成的 Task 由 `tasks` 接住并继续运行；其他会话的登记保留。

**2. 在 A 中定义收尾，提交后由 B 执行（301–306）**

```python
async def _drain() -> None:
    _, pending = await asyncio.wait(tasks, timeout=wait_timeout)
    for task in pending:
        task.cancel()
    if pending:
        await asyncio.gather(*pending, return_exceptions=True)
```

- `_drain` 捕获前面的 `tasks`；定义时尚未等待或取消它们，也不重新启动请求。
- 在 B 执行时，`wait` 先等待任务全部结束或时间到达，再交回 `done`、`pending`；随后取消仍 pending 的 Task，并用 `gather` 等它们结束。这里没有接收或使用 `gather` 返回的结果列表。

**3. 在 A 中提交并等待完成（308–312）**

```python
loop = tasks[0].get_loop()
try:
    await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(_drain(), loop))
except Exception:
    self.logger.exception("[%s] sid=%s shutdown drain failed", self.log_prefix, sid)
```

- 同一 Adapter 的这些请求 Task 均属于 B，因此 `tasks[0]` 只是用来取得共同的循环。`_drain` 仍处理前面捕获的整份 `tasks` 列表，范围限定为当前 `sid`。
- `run_coroutine_threadsafe(_drain(), loop)` 把新建的收尾协程提交给 B 执行，返回的 Future 跟踪它的完成；`wrap_future` 让 A 可以 `await` 这个完成状态。
- **时间边界**：`wait_timeout` 只限制 `asyncio.wait`；后续取消与清理没有另设超时。
- **结果边界**：正常收尾后返回 `None`；捕获 `Exception` 并记录日志后也会返回 `None`，所以该返回值不保证收尾成功。

正常返回后，接回 [finish_session:331–332](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L331-L332) 的配置读取，再进入轨迹导出；父函数旧卡片保留原解释。

</details>

<details>
<summary id="card-baseadapter"><code>BaseAdapter</code></summary>

`slime/agent/adapters/common.py`

**对象职责**

一个 Adapter 实例处理多个 `sid` 的模型请求，管理其会话状态与轨迹；协议细节由子类补充。

**本轮关注：** `closed`、`inflight`；收尾后再接 `store`、`manager`。

**字段总览**

13 个实例字段与 4 个类级配置。“—”表示本卡尚未归纳该字段的具体用法，后续在同一行补充。

**2.1 会话与轨迹：实例字段**

| 字段 | 含义 | 已展开的用法 |
| --- | --- | --- |
| `store` | `sid → Session` 配置表；初始 `{}` | finish_session取出配置，读取导出长度上限 |
| `inflight` | `sid → set[Task]` 当前请求登记表；初始 `{}` | `_run_turn`登记请求、退出时移除；shutdown_session按 `sid` 取出并筛选未完成任务 |
| `closed` | 已关闭的 `sid` 集合，用于拒绝新请求；初始 `set()` | [`_run_turn` 入口](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L397-L399)检查；shutdown_session添加关闭标记 |
| `manager` | 新建的 `TrajectoryManager` 对象，保存轨迹并导出样本 | finish_session委托 get_trajectory按 sid 导出轨迹、赋奖励并移除记录 |
| `max_turns_per_sid` | 单个会话的轮数上限；默认 `None` 表示不启用 | — |
| `_sid_turn_count` | 按 `sid` 记录已计数轮数，供上限检查；初始 `{}` | — |

**2.2 请求处理：实例字段**

| 字段 | 含义 | 已展开的用法 |
| --- | --- | --- |
| `app` | 初始化中创建的 HTTP 应用，承载路由 | — |
| `tokenizer` | 传入的编解码对象，负责消息与 token 的转换 | finish_session解码样本响应区，补上 response |
| `sglang_url` | 传入的模型服务地址配置 | — |
| `tool_parser` | 工具调用解析器名称；默认 `None` | — |
| `reasoning_parser` | 思考内容解析器名称；默认 `None` | — |
| `rollout_args` | 生成配置，如续生成、重放选项；默认 `None` | — |
| `debug_callback` | 可选的调试回调；默认 `None` | — |

**2.3 类级默认配置：子类可覆盖**

| 字段 | 含义 | 已展开的用法 |
| --- | --- | --- |
| `logger` | 日志对象；默认 `logging.getLogger(__name__)` | — |
| `log_prefix` | 日志标识；默认 `"adapter"` | — |
| `max_token_keys` | 请求中长度限制的候选键名；默认 `()` | — |
| `stop_keys` | 请求中停止序列的候选键名；默认 `()` | — |

`manager: Any` 只是类型注解，不另算一个字段。`sid`、`tasks`、`pending`、`loop` 是方法参数或局部变量。

</details>

<details>
<summary id="card-trajectorymanager-get_trajectory"><code>TrajectoryManager.get_trajectory</code></summary>

[`slime/agent/trajectory.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L405-L442)

**使用场合**　`finish_session` 已收尾并取好长度上限，现在导出已有轨迹。

**具体内容**　按 sid 取树，将叶子路径交给组装函数，汇总样本、赋奖励并移除本会话记录。

**本场景的输入与输出**

沿用原卡片的单轮、无分叉教学场景。以下先看交接，完整 token 和字段值在后面的数值例子中保留。

| 观察什么 | 本例的内容 |
| --- | --- |
| 会话与已有状态 | `sid="sid-demo"`，manager 已保存下图及该 sid 的轮次计数 |
| 导出参数 | `base_sample` 提供基础字段；`reward=1.0`；另有 `extra_metadata` 和 `max_sample_tokens=4096` |
| 返回值 | `[s]`：一个已赋奖励的 Sample；响应文本仍待父函数解码 |
| 状态变化 | 移除该 sid 的树和轮次计数，其他会话保留 |

```text
self._trees["sid-demo"]
└─ root
   └─ user_node
      └─ assistant_node  (turn)
```

`user_node` 保存用户消息；`assistant_node` 还带本轮生成记录。下面三段始终使用这棵树。

**1. 用 sid 取树（422–424）**

```python
root = self._trees.get(sid)
if root is None:
    return []
```

- 本例取得图中的 `root`，后续从它遍历整棵树。
- 找不到该 sid 时直接返回 `[]`；已有树来自 manager 的记录。

<strong id="card-trajectory-path" tabindex="-1">2. 取得路径，汇总样本（426–435）</strong>

```python
samples: list[Sample] = []
for routing_leaf in root.leaves():
    if routing_leaf.is_root:
        continue
    chain = routing_leaf.path_from_root()
    samples.extend(
        self._chain_to_samples(
            chain, base_sample=base_sample, extra_metadata=extra_metadata, max_sample_tokens=max_sample_tokens
        )
    )
```

- **找终点**：本例 `root.leaves()` 只给出 `assistant_node`。若只剩占位根，则被 `is_root` 跳过。
- **得到路径**：`path_from_root()` 返回 `[user_node, assistant_node]`，其中是节点，不含占位根。
- **交给组装函数**：`_chain_to_samples(...)` 把该路径交成样本；沿用本例结果 `[s]`，此时奖励尚为 `0.0`。
- **汇入总列表**：`extend` 把样本对象放入 `samples`；本例得到 `[s]`，没有把节点或 token 数组直接拼入结果列表。

| 需要时进入 | 返回后继续什么 |
| --- | --- |
| [MessageNode · 根、叶子与路径](#card-node-path) | 得到 `chain`，继续 `431` 的样本组装与汇总 |
| [_chain_to_samples 源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L577-L600) | 接回样本列表，随后到 `437` 赋奖励；内部算法后续再读 |

一般情况下，不同路径可以共享节点，一条路径也可能产生零个或多个样本；本例只用一条路径看清交接。

<strong id="card-trajectory-reward" tabindex="-1">3. 赋奖励、移除记录并返回（437–442）</strong>

```python
for s in samples:
    s.reward = reward

self._trees.pop(sid, None)
self._turn_count.pop(sid, None)
return samples
```

- 本例 `s.reward` 从 `0.0` 变为 `1.0`；若有多个样本，每个都得到传入的完整奖励。
- 移除的是当前 `sid` 对应的整棵树登记及计数，不是单独移除一个叶子；已返回的样本数据仍然保留。
- 返回 `samples`。接下来由 [finish_session:340–345](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L340-L345)解码响应区，补 `s.response`。

</details>

<details>
<summary id="card-trajectorymanager"><code>TrajectoryManager</code></summary>

`slime/agent/trajectory.py`

**对象职责**

按 `sid` 管理多棵消息树，接收逐轮记录，并在导出时把消息路径交给组装逻辑，汇总为 `Sample` 列表。

它由 BaseAdapter 持有；树中的节点是 MessageNode。

**字段总览**

三个实例字段。“—”表示本卡尚未归纳具体用法。

| 字段 | 含义 | 已展开的用法 |
| --- | --- | --- |
| `_trees` | `sid → MessageNode` 根节点；初始 `{}` | [record_turn](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L398-L403)取得或建立根节点；get_trajectory取树，正常导出后移除 |
| `_turn_count` | `sid → 已记录的生成轮次`；初始 `{}` | get_trajectory正常导出后移除该 sid 的计数 |
| `_fork_threshold` | 改写合并与样本组装使用的阈值；未指定时为 `1024` | — |

</details>

<details>
<summary id="card-messagenode"><code>MessageNode</code></summary>

`slime/agent/trajectory.py`

**对象职责**

消息树中的一个节点，保存一条消息、父子关系，以及可能存在的模型生成记录。它由 TrajectoryManager 组织成每个 `sid` 的树。

本轮重点是节点怎样连成路径，读完返回 `get_trajectory`。

**字段总览**

八个实例字段。“—”表示本卡尚未归纳具体用法。

| 字段 | 含义 | 已展开的用法 |
| --- | --- | --- |
| `role` | 消息角色，如 user、assistant；默认 `None` | 下方例子用于区分节点角色 |
| `message` | 消息字典；默认 `None` | 下方例子保存各节点的消息内容 |
| `metadata` | 节点附加信息字典；默认 `{}` | — |
| `parent` | 父节点；根节点为 `None` | `is_root` 判断根；`path_from_root()` 沿它向上回溯 |
| `children` | 子节点列表；初始 `[]` | `add_child()` 连接节点；`leaves()` 沿子节点寻找叶子 |
| `turn` | `TurnRecord` 生成记录，包含 token、logprob、结束原因等；初始 `None` | [组装入口](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L577-L600)读取带生成记录的节点；本轮先定位其职责 |
| `turn_index` | 生成轮次序号；尚未赋值时为 `None` | — |
| `response_trained` | 是否已为该节点分配过训练信号的组装标记；初始 `False` | — |

`role="assistant"` 不自动意味着 `turn` 已有生成记录。`response_trained` 是组装时的标记，不表示模型参数已经训练更新。

<strong id="card-node-path" tabindex="-1">根、叶子与路径</strong>

下面仅构造节点关系，没有调用模型，也没有填入 `TurnRecord`：

```python
root = MessageNode()
user = root.add_child(MessageNode(role="user", message={"role": "user", "content": "fix"}))
a = user.add_child(MessageNode(role="assistant", message={"role": "assistant", "content": "A"}))
b = user.add_child(MessageNode(role="assistant", message={"role": "assistant", "content": "B"}))
```

```text
root
└─ user
   ├─ a
   └─ b
```

| 方法或属性 | 在这个例子中的结果 | 源码 |
| --- | --- | --- |
| `root.is_root` | `True`，因为 `parent is None` | [100–102](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L100-L102) |
| `root.leaves()` | 迭代得到节点 `a`、`b` | [119–124](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L119-L124) |
| `a.path_from_root()` | 返回节点列表 `[user, a]`，不含占位根 | [109–117](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L109-L117) |

树只有根节点时，`leaves()` 会给出根本身；`get_trajectory` 用 `is_root` 跳过它。这里得到的路径仍是一组节点，之后才交给组装函数生成样本。

读完返回 get_trajectory 的路径遍历。

</details>

{{< reading-card-navigation >}}
