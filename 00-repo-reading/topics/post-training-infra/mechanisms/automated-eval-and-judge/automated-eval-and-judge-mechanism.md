# 自动化评估 · 一道题怎样评分，一批分数属于哪版模型？

[专题导航](README.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/automated_eval_and_judge.md) · [检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) · [阅读记录](flow.md) · [阅读清单 #14](../../current-reading-list.md#reading-14)

## 0. 机制简单介绍

训练推进到 `v10` 时，系统启动一批代码任务评测。先挑其中一道题，看 Agent 交出的文件改动怎样变成一个有效分数；再拉远一点，看这一批题跑完时，训练已经推进到了哪里。

### 先看两件事：单题分数什么时候算数，整批分数记到哪一版？

#### 图一 · 一道题交出补丁后，怎样得到一个有效分数？

```text
Agent 交出补丁（或任务中途中断）
      │
      ├─ 容器/沙箱未就绪或 OOM ───────────────► 跳过评分，进重试队列（基建故障）
      │
      └─ 进入 Verifier 运行测试并读取结果
            ├─ 测试完成，断言通过 ───────────► 有效 1 分
            ├─ 测试完成，断言失败（含耗尽预算）► 有效 0 分（仍是有效测量）
            └─ 评分器超时或结果文件无效 ─────► 本次评分无效（不冒充 0 分）
```

**先顺着中间分支看清楚：**断言失败的 `0` 分（甚至时间预算耗尽后仍跑出的低分）依然是一次有效测量。单看分数数字本身不够，系统必须能把“模型真没做好”与“评分器超时/崩溃”或“沙箱基建故障”硬分开。

#### 图二 · 训练已到 `v12`，刚回来的分数该记到哪里？

```text
时间        触发评测(前台导快照)                        结果返回
                 │                                         │
训练       v10 ──┴────────── v11 ───────────────────────── v12
                 │
                 └─ v10 快照 ─► 并发加载并回读校验全部评测引擎 == v10
                                  ├─ 全部一致 ─► 跑整批题 ─► 分数记到 v10（lag = 2 步）
                                  └─ 有引擎版本不齐/失活 ──► 记为 skipped，绝不填 0 分
```

图二重点看两个位置：
1. **看评测引擎的版本。** 所有评测引擎都必须通过 `v10` 的加载与回读校验才放行；只要有一台引擎停在旧版本，整批聚合分数就会混入不同模型的表现。
2. **看结果返回时的训练进度。** 整批题跑的是 `v10` 快照，这份分数仍然只描述 `v10`。它相对当前训练进度 `v12` 滞后了 2 步，这是**观测延迟**（`eval/lag_steps`）——它不等于模型错了，也不同于 `#6 Staleness` 里过旧训练样本会带来的 Off-Policy 分布漂移。

#### 图三 · 三个框架各在哪一层？

图一、图二只说明一个分数怎样算数、记到哪版。下面把本篇三个框架放在同一张表里，先分清**谁在生成回答、谁在打分、谁在管控有效性与版本**。后文每一节只展开其中一行。

```text
              ① 生成回答             ② 打分（产出 reward）          ③ 管控（有效性 / 限流 / 版本）
              ───────────────        ─────────────────────        ───────────────────────────
Harbor        _run_agent             Verifier.verify()            Trial + ErrorPolicy
              固定的 Agent            跑 tests/test.sh             TrialResult.reward_valid
                                     → reward.txt / json          判这次分数算不算数

verl          rollout 引擎           RewardLoopWorker             RateLimitedRewardManager
              训练中的策略            规则 / DisRM / GenRM         RPM·TPM·并发·超时
                                     → reward_score               超时记 0.0 + extra_info

Miles 评测    EvalFleet 引擎         rm_hub.async_rm              EvalDispatcher + _pin_fleet
              被训练模型的            规则 / remote_rm /           导出快照、版本回读校验、
              v10 快照副本            --custom-rm-path             记到 v10、skipped 归因
                                     → sample.reward
```

三个框架都有「② 打分」。Miles 多出来的是第 ① 列和第 ③ 列：评测用的是哪一版权重，成绩记到哪一版。

---

## 1. Harbor · 一道代码题的分数从哪里来，什么时候算数？

接着图一，也就是图三里 Harbor 一行的「② 打分」与「③ 管控」两列。Agent 已经改完 `solution.py`。这道题的作者在 `tests/test.sh` 里定了评分规则：测试全部通过给 1 分，有断言失败给 0 分。把 `upload_dir()` 显式画出来，就能一眼分清**两次上传各自送的是什么**：`SEPARATE` 分支把 Agent 提交的 `solution.py` 送进独立验证沙箱；`Verifier.verify()` 则按需把题目作者提供的测试文件送进所选沙箱。[Harbor v0.25.0](https://github.com/harbor-framework/harbor/tree/fdba28fc411e47e8765420a1a063b4918fce3def)

**图四 · 从 `Trial.run()` 跟到 `VerifierResult`（含 `SHARED` / `SEPARATE` 与两次上传）**

```text
Trial.run()
├─ _prepare()
├─ SingleStepTrial._run()
│  ├─ _run_agent()                          Agent 改完 solution.py
│  ├─ _collect_artifacts()                  收集任务指定的制品
│  ├─ [SEPARATE] _stop_agent_environment()
│  ├─ _run_verifier()
│  │  ├─ SHARED   → _run_shared_verifier()    在原 Agent 沙箱评分
│  │  └─ SEPARATE → _run_separate_verifier()  新建验证沙箱，上传 solution.py，评分后关闭
│  │
│  │  所选分支 → _verify_with_timeout() → Verifier.verify()
│  │    ├─ await self._remove_reward_files()
│  │    ├─ if not self._skip_tests_upload:
│  │    │      await self.environment.upload_dir(
│  │    │          source_dir=source_dir,                # 本地选中的测试文件目录
│  │    │          target_dir=str(env_paths.tests_dir),  # 当前沙箱里的测试目录
│  │    │      )
│  │    ├─ await self.environment.exec(command=command, env=env)
│  │    │      本例：tests/test.sh 检查 solution.py，全部通过后写 1 到 reward.txt
│  │    └─ 读回分数 → VerifierResult(rewards={"reward": 1})
│  │  所选分支返回 → 写入 self.result.verifier_result
│  └─ [SHARED] _stop_agent_environment()
├─ _finalize()
└─ return self.result                       Job 收到本次 TrialResult
```

到这里，**任务脚本给出了多少分**已经清楚了。还剩一个问题：**这次测量可以计入评测吗？** Harbor 把这个判断放在结果对象的 `reward_valid` 属性上。[TrialResult.reward_valid · L123–128](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/models/trial/result.py#L123-L128)

```python
@property
def reward_valid(self) -> bool:
    if self.verifier_result is None or not self.verifier_result.rewards:
        return False
    return all(
        exception.policy.reward_valid for exception in self._recorded_exceptions()
    )
```

| 同一道题的两次运行 | Harbor 拿到了什么？ | `reward_valid` |
| --- | --- | --- |
| 测试跑完，断言失败，脚本写出 `0`，全程无异常 | `{"reward": 0.0}`，字典里有一笔成绩 | `True`，这道题得 0 分 |
| 评分脚本中断，既没写 `reward.txt`，也没写 `reward.json` | Verifier 读不到奖励文件，本次没有评分结果 | `False`，这次没有有效成绩 |

读代码时看两处就够了：

- `not self.verifier_result.rewards` 检查的是**奖励字典是否为空**。`{"reward": 0.0}` 有一个条目，所以这个 `0` 能通过第一关。
- `all(...)` 检查的是**本次 Trial 记录的异常是否都允许计分**。即使脚本写出了数字，仍要过这一关。

<details>
<summary>展开看完整 ErrorPolicy 异常归因表与奖励解析守卫</summary>

- **奖励解析异常**（[verifier.py · L250–310](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/verifier/verifier.py#L250-L310)）：优先 `_parse_reward_json()`，否则 `_parse_reward_text()`；缺文件抛 `RewardFileNotFoundError`，空文件抛 `RewardFileEmptyError`，非数值或 `NaN`/`Infinity`（经 `math.isfinite` 拦截）抛 `VerifierOutputParseError`。
- **完整 `ErrorPolicy` 归因表**（[error_policy.py · L14–138](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/models/trial/error_policy.py#L14-L138)）：

| `FailureCause` | 典型异常 | 是否进 Verifier（`grade`） | 是否重跑（`retry`） | `policy.reward_valid` | 工程含义 |
| :--- | :--- | :---: | :---: | :---: | :--- |
| 无异常（正常跑完） | — | 是 | 否 | `True`（整体有效） | 拿到多少分就是多少分（包括断言失败 0 分） |
| `AGENT_EXHAUSTED_BUDGET` | `AgentTimeoutError`、`ContextWindowExceededError` | **是** | **否** | **`True`** | 预算内没收尾仍属能力边界测量，允许保留有效分 |
| `AGENT_REFUSED_TASK` | `AgentSafetyRefusalError`、`ContentPolicyViolationError` | **是** | **否** | **`True`** | 安全拒答行为测量，不重跑 |
| `VERIFIER_FAILED` | `VerifierTimeoutError`、`RewardFileNotFoundError`、`VerifierOutputParseError` | 已尝试 | **否** | **`False`** | 评分器自身崩溃或超时，分数留档但**无效** |
| `SANDBOX_FAILED` | `EnvironmentStartTimeoutError`、`SandboxLikelyOutOfMemoryError`、`AddTestsDirError` | **否** | **是** | **`False`** | 沙箱基建故障，跳过评分直接进重试队列 |
| `MODEL_PROVIDER_FAILED` | `ApiRateLimitError` / `Timeout`（vs `AuthenticationError`） | 瞬态可评 / 鉴权不评 | 瞬态重试 / 鉴权不重 | **`False`** | 推理服务接口异常，不计入能力评估 |
| `UNCLASSIFIED` | `NonZeroAgentExitCodeError` 及未登记异常 | **是** | **是** | **`False`** | 先跑评分保留现场排障，但标记无效并允许重试 |

*(注：`FailureCause` 枚举全集还包含 `HARBOR_FAILED` 与 `CANCELLED`，二者均为 `grade=False, retry=False, reward_valid=False`。)*

</details>

---

## 2. verl · 换成模型 Judge，一份回答怎样变成分数？

上一节，Harbor 把 `solution.py` 交给测试脚本。这一节换一个场景：Agent 已经答完一道题，verl 把**题目和回答**交给模型评分。这条路径可以直接调用模型服务，无需再启动测试沙箱。

| 谁来评 | 怎样得到分数 |
| --- | --- |
| **DisRM · Discriminative Reward Model，判别式奖励模型** | 输入题目和回答，模型直接给出数值评分。 |
| **GenRM · Generative Reward Model，生成式奖励模型** | 模型先生成评判输出，再由自定义评分函数按约定解析出分数。 |

**图五 · 从一份回答，跟到评分结果**

下图展开一种具体配置：自定义评分函数调用 GenRM，并选用 `RateLimitedRewardManager` 管理请求。[verl 评分分派](https://github.com/verl-project/verl/blob/e5a627cf55c94d85406556854c2c1a22db4ff5e7/verl/experimental/reward_loop/reward_loop.py#L145-L155) · [GenRM 自定义评分函数示例](https://github.com/verl-project/verl/blob/e5a627cf55c94d85406556854c2c1a22db4ff5e7/docs/advance/reward_loop.rst#L209-L250)

```text
RewardLoopWorker.compute_score(data)
├─ DisRM → compute_score_disrm(...)
│          └─ 调用模型服务，取出分数 → {"reward_score": rm_score}
│
└─ 自定义 GenRM 评分函数 + RateLimitedRewardManager
   └─ run_single(data)
      ├─ decode(valid_response_ids)                得到 Agent 的回答 response_str
      ├─ _rpm_limiter.acquire(1.0)                 若启用，占 1 次请求额度
      ├─ _tpm_limiter.acquire(estimated_tokens)    若启用，按预估 token 数占用额度
      └─ 在超时限制内调用 _compute_reward(...)
           输入：solution_str=response_str、ground_truth 等
           ├─ 评分函数返回数值 0.0 → reward_score=0.0，reward_extra_info 含 acc=0.0
           └─ 等待评分超时         → reward_score=0.0，reward_extra_info 另含 timeout=True
```

- **看两次 `acquire()`。** RPM 是每分钟请求数，TPM 是每分钟 token 数。假设一次评分预计使用 2,000 个 token，两个限流器都启用时，它占 1 次请求额度和 2,000 个 token 的预算。等额度可用、取得并发名额后，才调用评分函数。[限流与评分调用](https://github.com/verl-project/verl/blob/e5a627cf55c94d85406556854c2c1a22db4ff5e7/verl/experimental/reward_loop/reward_manager/limited.py#L418-L438)
- **看最后两个 `0.0`。** `run_single()` 返回 `reward_score` 和 `reward_extra_info`。第一笔分数来自评分函数，第二笔由管理器在超时时填入。下游可以通过 `reward_extra_info` 里的 `timeout` 或 `error` 识别评分失败。[返回值与异常处理](https://github.com/verl-project/verl/blob/e5a627cf55c94d85406556854c2c1a22db4ff5e7/verl/experimental/reward_loop/reward_manager/limited.py#L440-L469)

**这个 reward 接下来去哪？** 本节只讲左边「怎么打分」。奖励来源和优化算法是两个互相独立的维度：

```text
奖励来源（怎么打分）                       优化算法（怎么用分数）
规则 · Harbor 测试 · DisRM · GenRM         PPO：critic + GAE
                                           GRPO：组内相对优势
                                           DPO：离线偏好对，不在线打分
  └────────── 任意搭配 ──────────┘
```

在训练里，这个 reward 会继续算优势和 loss；在评测里，同一个数只求均值和 pass rate。

<details>
<summary>展开看并发上限、HTTP 重试与其他评分配置</summary>

- **并发上限。** `run_single()` 取得 RPM、TPM 额度后进入 `async with self._semaphore`，再用 `asyncio.wait_for(..., timeout=self.timeout)` 等待单次评分。[并发与超时](https://github.com/verl-project/verl/blob/e5a627cf55c94d85406556854c2c1a22db4ff5e7/verl/experimental/reward_loop/reward_manager/limited.py#L420-L438)
- **HTTP 重试。** DisRM 分支的 `compute_score_disrm()` 调用 worker 的 `_post_request()`，向 vLLM 的 `/classify` 或 SGLang 的 `/v1/embeddings` 发送请求。这个方法遇到 HTTP 4xx 会直接抛错，5xx 可退避重试。GenRM 的请求和输出解析由配置的自定义评分函数实现。[DisRM 请求与取分](https://github.com/verl-project/verl/blob/e5a627cf55c94d85406556854c2c1a22db4ff5e7/verl/experimental/reward_loop/reward_loop.py#L231-L270) · [重试逻辑](https://github.com/verl-project/verl/blob/e5a627cf55c94d85406556854c2c1a22db4ff5e7/verl/experimental/reward_loop/reward_loop.py#L157-L196)
- **其他评分配置。** 未配置自定义评分函数且未启用奖励模型时，worker 也会交给配置的 `reward_manager.run_single(data)`，可以在这条路径上使用规则评分。[分派条件](https://github.com/verl-project/verl/blob/e5a627cf55c94d85406556854c2c1a22db4ff5e7/verl/experimental/reward_loop/reward_loop.py#L145-L155)

</details>

---

## 3. Miles · 训练已到 `v12`，为什么这批成绩仍记在 `v10`？

§1、§2 看一道题怎样评分。这一节沿着 §0 图二的同一份 `v10` 快照，看训练期间谁发起整批评测、成绩归哪一版。先画正常路径，失败出口放在图后的表里。

**图六 · 训练提交快照，独立 EvalFleet 在后台评测（正常路径）**

```text
训练主循环（train_async）                          评测后台（EvalFleet 一侧）
──────────────────────────                        ──────────────────────────
① v10 到评测间隔
   EvalDispatcher.dispatch(10)
② _export(10) → hf_dir 快照      ▲ 占用训练侧
③ ensure_future(eval(...)) ──────────────────────► ④ _eval_checkpoint(10)
   dispatch 返回                                       └─ _pin_fleet：加载 v10、回读版本、1-token 探针
   训练继续 v11 → v12                               ⑤ eval_generate_rollout
                                                       └─ generate_and_rm → rm_hub.async_rm → reward
                                                    ⑥ log_eval_rollout_data(10, ...)
                                                       成绩记在 v10，eval/lag_steps = 12 - 10 = 2
```

按编号读图：

- **看 ②：快照由训练侧导出。** 开了 `offload_train` 时，导出前后要 onload / offload actor，这一步会短暂占用训练。[调度与导出](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/eval_dispatch.py#L27-L101)
- **看 ④：跑题前先核对版本。** Router 会把题目分发给不同引擎。Miles 回读每台引擎的 `get_weight_version()`，全部为 `v10` 后，再用一次 1-token 请求确认 Router 就绪。[加载、回读与探针](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/eval_fleet.py#L87-L143)
- **看 ⑤：reward 在这里产生。** 评测函数对每条样本调用 `generate_and_rm(evaluation=True)`，其中 `rm_hub.async_rm` 按配置走规则、`remote_rm` 或 `--custom-rm-path`，把结果写进 `sample.reward`。`EvalFleet` 本身只交付权重，不打分。[评测入口](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/rollout/inference_rollout/inference_rollout_eval.py#L45) · [打分分派](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/rollout/rm_hub/__init__.py#L42-L85)
- **看 ⑥：按提交时的版本记分。** `log_eval_rollout_data` 沿用提交时的 `rollout_id=10`。本例返回时训练已推进到 `12`，另记 `eval/lag_steps`。[评测结果归档](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/rollout_executor.py#L268-L286)

**图七 · 同样是 reward，训练路径和评测路径去向不同**

```text
训练 rollout                                  评测（Miles EvalFleet）
────────────                                  ───────────────────────
训练引擎（最新权重）                           评测引擎（v10 快照）
   ↓ generate_and_rm                             ↓ generate_and_rm(evaluation=True)
   ↓ rm_hub.async_rm → reward                    ↓ rm_hub.async_rm → reward     ← 同一套打分
   ↓ custom_reward_post_process                  ↓ log_eval_rollout_data
   ↓ convert_samples_to_train_data               ↓ 均值 / pass rate → 指标
   ↓ 优势 → loss → 梯度
   梯度 ✔                                        梯度 ✗
```

评测样本不经过 `convert_samples_to_train_data`，所以不进梯度。但它并非与训练无关：导出快照占用训练侧（②）、队满时训练等待（见下表 ①）、`--ci-test` 下跳过会抛错，专卡评测还占用 `--eval-num-gpus`。Slime 的 `eval_rollout_single_dataset` 同样走 `generate_and_rm(evaluation=True)`，并关闭 `use_score_centering`，差别是在训练用的 rollout 引擎上同步执行。

**失败出口：按图六的步骤编号，每个出口都记为 `eval/skipped_{reason}`，不填 0 分**

| 步骤 | 出口 | 记录 | 对训练的影响 |
| :--- | :--- | :--- | :--- |
| ① | 在途数已满，策略为 `skip` 且非强制 | `busy` | 无。策略不是 `skip` 时，训练会等最老的评测结束 |
| ② | HF 导出失败 | `export_failed` | 无 |
| ④ 开头 | 快照目录不完整（未通过 `is_complete_hf_export`） | `ckpt_missing` | 无 |
| ④ pin | 控制面 RPC 不可达或超时 | `controller_unreachable` | 无 |
| ④ pin | 引擎版本不齐（默认最多试两次） | `pin_violation` | 无 |
| ④ pin | Router 1-token 探针失败 | `unhealthy` | 无 |
| 后台任意步 | 后台 Task 抛异常 | `crashed` | 无 |

所有出口都经 `report_eval_skip` 在原 `rollout_id` 下记录。启用 `--ci-test` 时，它会抛出 `RuntimeError`，训练随之中断。[跳过记录与异常处理](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/rollout_executor.py#L255-L293)

<details>
<summary>展开看评测锁、快照回收与三种部署形态</summary>

1. **三种评测部署形态（共用 `RolloutExecutor.eval` 入口）**：
   - **共享引擎阻塞模式**（`not eval_uses_snapshots`，`eval_dispatch.py:29-31`）：直接在训练 rollout 引擎上 `await`，简单但阻塞训练步。
   - **内置独立 `EvalFleet`**（`--eval-num-gpus`，`eval_fleet.py:72-143`）：专卡专引擎，由 `InferenceControllerEvalFleet` 管理并行权重加载、回读校验与 Router 探针。
   - **外部黑盒契约 `CheckpointEvalFn`**（[checkpoint_eval.py · L59–85](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/rollout/checkpoint_eval.py#L59-L85) · [external_eval_fn.py · L42–123](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/examples/infra_features/fully_async/external_eval_fn.py#L42-L123)）：外部脚本或服务只接收完整快照目录 `checkpoint_dir`，通过 `evaluate_checkpoint` 交回 `RolloutFnEvalOutput`（参考实现 `ExternalSglangEvalFn` 同样遵守回读 `weight_version` 的 pin 纪律）。

2. **评测锁**：`_eval_checkpoint()` 持有 `_eval_lock` 直到本批评测结束，防止另一批任务中途把同一评测集群切到别的版本。

3. **快照回收**：`_settle()` 在 `finally` 中调用 `_retire(exported_dir)`。只有调度器自己导出的快照进入回收列表，超过 `eval_keep_snapshots` 才删除最老的一份。

</details>

---

## 4. 代码核对清单（二次对照用）<a id="code-check"></a>

§0–§3 已经讲完机制。本节用来在拿到真实日志或 PR 时做代码级对照。固定版本：Harbor `fdba28fc`、verl `e5a627cf`、Miles `cf91d625b3`。

| 白板错觉 | 你需要记住的一句话 | 遇到时去哪查 |
| :--- | :--- | :--- |
| 拿到 `0.0` 就算测成了 | `0.0` 可能是真的答错，也可能是超时兜底或缺失值折成零。要看有效性标记 | Harbor `TrialResult.reward_valid`（[result.py · L123–128](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/models/trial/result.py#L123-L128)）<br>verl `reward_extra_info` 的 `timeout` / `error`（[limited.py · L440–469](https://github.com/verl-project/verl/blob/e5a627cf55c94d85406556854c2c1a22db4ff5e7/verl/experimental/reward_loop/reward_manager/limited.py#L440-L469)）<br>Miles `eval/*-none_reward_ratio`（[metrics.py · L24–44](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/metrics.py#L24-L44)） |
| 异步结果回来就记到当前步 | 成绩属于提交快照时的那一版，不属于返回时的训练步 | `eval/lag_steps`；`log_eval_rollout_data` 用提交时的 `rollout_id`（[rollout_executor.py · L268–286](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/rollout_executor.py#L268-L286)） |
| 发出加载请求就能直接开跑 | 要回读每台引擎的版本，否则会混出半新半旧的分数 | `_pin_fleet` 回读 `get_weight_version()` 加 1-token 探针；`pin_violation`（[eval_fleet.py · L87–143](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/eval_fleet.py#L87-L143)） |
| 后台评测独立，所以和训练无关 | 数据不进梯度，但会占用训练侧资源，在 CI 下还可能中断训练 | `_export`、`eval_max_in_flight`、`report_eval_skip`（[eval_dispatch.py · L27–101](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/eval_dispatch.py#L27-L101)） |
| Miles 评测只管快照，不产生 reward | 评测同样有 reward，只是进指标，不进梯度 | `eval_rollout_single_dataset`（[inference_rollout_eval.py · L45](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/rollout/inference_rollout/inference_rollout_eval.py#L45)）、`async_rm`（[rm_hub · L42–85](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/rollout/rm_hub/__init__.py#L42-L85)） |

另外，评测曲线上缺一个点：不是 0 分，而是被跳过，看 `eval/skipped_{reason}`，对照 §3 失败出口表。

### 上下游衔接（接回 `#1`、`#13`、`#5`）

| 机制交接 | 交付给谁 / 从谁取数 | 下一步该去哪里查？ |
| :--- | :--- | :--- |
| **`#1 Harness` → `#14 评估`** | Harness 交付工作区 / `artifacts` / 轨迹与退出信息；Verifier 接手打分，或 RL 训练端直接拿 `reward` | [Agent Harness 机制主文](../agent-sandbox-harness/agent-sandbox-harness-mechanism.md) |
| **`#14 评估` → `#13 Trace/复现`** | 低分或 `eval/skipped_*` 出现时，必须靠 `trial_uri`、`weight_version`、`test-stdout.txt` 与轨迹回查 | [阅读清单 #13（Trace 与实验复现）](../../current-reading-list.md#reading-13) |
| **`#14 评估` → `#5 沙箱排障`** | `SANDBOX_FAILED`（如 `EnvironmentStartTimeoutError`、`AddTestsDirError`）直接交给沙箱健康检查、限流与重建逻辑 | [阅读清单 #5（沙箱编排与排障）](../../current-reading-list.md#reading-5) |

<details>
<summary>展开看核心源码文件行号速查表与跨仓 PR 线索</summary>

| 仓库（固定提交） | 关键入口函数 | 源码文件与行号 |
| :--- | :--- | :--- |
| **Harbor** `fdba28fc` | `Trial.run` / `SingleStepTrial._run` / `_run_verifier` | [trial.py:601](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L601) · [single_step.py:37-110](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/single_step.py#L37-L110) |
| **Harbor** `fdba28fc` | `Verifier.verify` / `TrialResult.reward_valid` / `ErrorPolicy` | [verifier.py:198](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/verifier/verifier.py#L198) · [result.py:123](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/models/trial/result.py#L123) · [error_policy.py:14](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/models/trial/error_policy.py#L14) |
| **verl** `e5a627cf` | `RewardLoopWorker.compute_score` | [reward_loop.py:145-270](https://github.com/verl-project/verl/blob/e5a627cf55c94d85406556854c2c1a22db4ff5e7/verl/experimental/reward_loop/reward_loop.py#L145-L270) |
| **verl** `e5a627cf` | `RateLimitedRewardManager.run_single` | [limited.py:398-469](https://github.com/verl-project/verl/blob/e5a627cf55c94d85406556854c2c1a22db4ff5e7/verl/experimental/reward_loop/reward_manager/limited.py#L398-L469) |
| **Miles** `cf91d625b3` | `EvalDispatcher.dispatch` / `_export` / `_settle` / `_retire` | [train_async.py:54-151](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/train_async.py#L54-L151) · [eval_dispatch.py:27-101](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/eval_dispatch.py#L27-L101) |
| **Miles** `cf91d625b3` | `RolloutExecutor._eval_checkpoint` / `report_eval_skip` | [rollout_executor.py:255-293](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/rollout_executor.py#L255-L293) |
| **Miles** `cf91d625b3` | `InferenceControllerEvalFleet._pin_fleet` / `_wait_router_ready` | [eval_fleet.py:58-143](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/eval_fleet.py#L58-L143) |
| **Miles** `cf91d625b3` | `eval_rollout_single_dataset` / `generate_and_rm` / `async_rm` | [inference_rollout_eval.py:45](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/rollout/inference_rollout/inference_rollout_eval.py#L45) · [inference_rollout_common.py:60-139](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/rollout/inference_rollout/inference_rollout_common.py#L60-L139) · [rm_hub/__init__.py:42-85](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/rollout/rm_hub/__init__.py#L42-L85) |

跨仓 PR 线索索引（全量聚类见维度一 [PR 锚点页](../../snapshots/2026-12-04/anchors/automated_eval_and_judge.md)，检索脉络见 [2026-12-04 检索主稿](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md#L12-L18)）：
- **1. 全异步独立 / 旁路评测（主战场宏观面）**：`miles` [#1740](https://github.com/radixark/miles/pull/1740) · `prime-rl` [#2247](https://github.com/PrimeIntellect-ai/prime-rl/pull/2247) / [#4210](https://github.com/PrimeIntellect-ai/prime-rl/pull/4210) · `skyrl` [#1929](https://github.com/skyrl-project/SkyRL/pull/1929) · `slime` [#2428](https://github.com/THUDM/slime/pull/2428) [OPEN]
- **2. 评分协议（Verifier）与 LLM-as-Judge 集群（主战场微观面）**：`slime` [#2161](https://github.com/THUDM/slime/pull/2161) · `roll` [#364](https://github.com/alibaba/ROLL/pull/364) · `prime-rl` [#4375](https://github.com/PrimeIntellect-ai/prime-rl/pull/4375) · `relax` [#258](https://github.com/redai-studio/Relax/pull/258) · `nemo-rl` Issue [#5482](https://github.com/NVIDIA-NeMo/RL/issues/5482) [OPEN] · `verl` [#4922](https://github.com/verl-project/verl/pull/4922) [CLOSED]
- **3. 统一 Eval CLI、Step-Wise Eval 与 Eval-Only 模式（本轮显式留白 · 外围入口）**：`skyrl` [#171](https://github.com/skyrl-project/SkyRL/pull/171) / [#2174](https://github.com/skyrl-project/SkyRL/pull/2174) · `prime-rl` [#724](https://github.com/PrimeIntellect-ai/prime-rl/pull/724) / [#3471](https://github.com/PrimeIntellect-ai/prime-rl/pull/3471) · `relax` [#633](https://github.com/redai-studio/Relax/pull/633) · `slime` [#2296](https://github.com/THUDM/slime/pull/2296) / [#2109](https://github.com/THUDM/slime/pull/2109) [CLOSED] · `miles` [#75](https://github.com/radixark/miles/pull/75)

</details>

**证据边界。** 本篇源码摘录、异常表、行号与机制说明均依据本地固定提交 Harbor `v0.25.0`（`fdba28fc411e47e8765420a1a063b4918fce3def`）、Miles `cf91d625b3074f480b31ddcfd6604298407899f3` 及 verl `e5a627cf55c94d85406556854c2c1a22db4ff5e7` 的静态源码核查；`slime`、`roll`、`prime-rl`、`skyrl`、`relax`、`nemo-rl` 等其余框架以及本轮显式留白的统一 Eval CLI 入口仅作待核对 PR 线索，未展开静态源码核查或启动实机集群与容器评测。对照 Slime 评测路径时引用的是本地 `slime` HEAD `8ec3d9ed`（`slime/rollout/sglang_rollout.py`），未固定到此前阅读版本；Miles 默认评分所用的 `rm_hub` 各 reward 实现未逐个核对。
