# 分水岭三 · 执行器刚返回，模型轨迹在哪里取？

[专题导航](../README.md) · [上一道：沙箱隔离范围](sandbox-scope-and-lifecycle.md)

## 1. 一句话核心矛盾

修代码任务刚跑完，你是调用方，想知道**第二轮模型具体生成了哪些 token**（用于训练）。打开刚才等到的函数返回值，里面一定找得到吗？

| 调用方刚刚等完什么？ | 手里现在有什么？ | 去哪里找第二轮的生成记录？ |
| :--- | :--- | :--- |
| **A · Slime 等完 `harness.run()`** | 一个 CLI 退出码（外层随后再从工作区取 `git diff` 拿分数） | **去 Adapter 的会话记录里取。** 跑任务时各轮模型请求已过 Adapter，最后 `finish_session` 拼成 `samples`。 |
| **B · SkyRL 等完 Harbor `trial.run()`** | 一个 `TrialResult`（含验证结果和 Agent 运行结果） | **直接从刚返回的对象里取。** 成功路径读取 `agent_result.rollout_details` 里的 `completion_token_ids`。 |

核心取舍就在这里：**做 RL 训练最终都要拿到“轨迹 + 分数”**，但执行器出口要么走**双通道分头收**（出口只交结果/元数据，轨迹走代理会话另取），要么走**单通道打包带回**（一个返回值直接交齐逐轮 token，缺字段有分也判失败）。至于**多早交到上层**，是另一个独立的时间维度。

---

## 2. 一张图看懂「轨迹走哪条路」与「多早交给上层」

### 主问题：执行器返回时，轨迹在哪里取？

```text
【路线 A · 两条路分头收（以 Slime 为例；Miles 的 Harbor 适配出口同理）】
  ┌─ 路 1：模型代理 / 会话通道（Adapter / session_url）──┐
  │  CLI 每轮模型请求经过这里 ──► 记下各轮生成轨迹       │──┐
  └──────────────────────────────────────────────────────┘  ├──► finish_session
  ┌─ 路 2：执行器返回出口（harness.run / TrialResult）───┐  │    拼成 samples
  │  任务结束 ──► 只交回 exit_code / git diff / reward   │──┘    （轨迹 + 分数）
  └──────────────────────────────────────────────────────┘
  注：Miles 的 harbor_agent_function.run 注入 session_url，但自身返回值只交付
      reward / exit_status / eval_report / agent_metrics / trial_dir（不含逐轮 token）。

【路线 B · 一条路打包带回（verl · SkyRL → Harbor）】
  ┌─ verl：ToolAgentLoop.run() ──────────────────────────┐
  │  循环就在框架内 ──► 结束直接交回 AgentLoopOutput     │
  │                     （prompt/response IDs + mask）   │
  └──────────────────────────────────────────────────────┘
  ┌─ SkyRL：HarborGenerator 等待 trial.run() ────────────┐
  │  同一个 TrialResult ──► 取 verifier reward           │
  │                     ──► 强校验 rollout_details 非空  │
  │                         且含 completion_token_ids    │
  │                     ──► 展开成逐 LLM turn 训练条目   │
  │                         （终局总分填末轮：[0, 0, 1]）│
  └──────────────────────────────────────────────────────┘
```

> **别把分水岭一和三混在一起**：分水岭一看「谁能改下一轮决策」，分水岭三看「这个调用的返回对象交付了哪些字段」——所以 SkyRL 虽把循环外包给 Harbor，依然能走路线 B 从返回值直接取回逐轮记录。

### Miles 和 SkyRL 各从 Harbor 的 TrialResult 取什么？

```text
Miles                              SkyRL
TrialResult                        TrialResult
  verifier_result                    verifier_result.rewards["reward"]
  exception / timings                agent_result.rollout_details
          |                          agent_result.metadata["n_episodes"]
          v                                     |
trial_result_to_metadata                        v
  reward, exit_status                  HarborTrajectoryOutput
  eval_report, agent_metrics                    |
  + trial_dir                                   v
                                       one entry per LLM turn
```

Miles 示例使用 `harbor-miles-v0.20.0` 分支，报告按绑定代码注明的移植基准 `53a6e92a` 对照；SkyRL 的可选依赖锁定 Harbor `v0.14.0`。回查 Agent 的运行与环境收尾时，应跟随调用方实际选用的版本。[Miles 对应的 Harbor 分支](../reports/harbor.md#miles-fork) · [SkyRL 对应的 Harbor 版本](../reports/harbor.md#skyrl-version)

### 独立时间维：多早交给上层？（同时跑 A、B、C 三道题，A 已完、B 在第 2 轮）

```text
  做完一题交一题（Slime / verl / Miles / SkyRL）
    ──► 最简单；Adapter 虽已在记 B，但要等整题收尾、reward 就绪才交 samples

  一批里谁先完先交（NeMo-RL → NeMo Gym）          ← 解决「批量吞吐」
    ──► A 做完就先交 A 的完整任务结果（靠 rowidx 对回 A），不等 B、C

  一题没完就推事件（Prime-RL → verifiers）        ← 解决「在线监控与排障」
    ──► B 还没结束，worker 就通过 on_trace 带 request_id 发 trace delta（用量/报错），
        B 结束后另交 episode head（按需附完整 record）
```

> **记下某一轮、把这一轮的事件发给上层、返回最终训练样本，可以发生在三个不同时刻。**

---

## 3. 全局因果权衡与实战排障

| 维度 | 方案 | 换来什么 | 需要承担什么 | 代表路径 |
| :--- | :--- | :--- | :--- | :--- |
| **数据出口** | **路线 A · 双通道分头收** | 执行器接口极轻，易对接只吐退出码/diff/目录的外部 CLI 或适配函数 | 轨迹与分数分两条路，收尾须靠 `session_id` 严密对齐；单看执行器返回值重构不出逐轮 token | Slime（`harness.run` + Adapter）、Miles（`harbor_agent_function.run`） |
| **数据出口** | **路线 B · 单通道打包交** | 一个出口交齐训练所需字段，训练端拿到即可按轮展开 | 执行层与训练侧强耦合在 token 字段契约上；有分缺 token 也会判失败或重试 | verl（`AgentLoopOutput`）、SkyRL（`HarborTrajectoryOutput`）、AReaL workflow（`interactions`） |
| **交付时机** | **按完成行流式交** | 快题不等慢题，提升批量并发吞吐 | 到达顺序 ≠ 输入顺序，须靠 `rowidx` 归位；批次汇总耗时随末条返回 | NeMo-RL → NeMo Gym |
| **交付时机** | **题中流式推事件** | 不必等超时就能在线观察进展、用量与报错 | 需环境暴露回调（如 `on_trace`）并由 worker 转发，区分中途事件与终态完成 | Prime-RL（`trace delta` + `episode head`）、AReaL Agent Service（emitter） |

### 两个立刻用得上的判断

1. **别把“展开逐轮训练条目”误当成“给每一步单独算分”。** 三轮“读文件 → 改代码 → 跑测试”拿总分 `1`：Slime 把整题总分写进该轨迹导出的每个 Sample；SkyRL 展开三条记录后按规则填入 `[0, 0, 1]`（关键修改哪怕在第 2 轮，分数仍写末轮）。这只是终局分数在训练数据里的存放方式，单凭它无法判断各步贡献。
2. **遇到“已有 reward 分数，训练却没收到样本”，按通道查第一断点：**
   - **路线 A（Slime / Miles）**：退出码、diff、samples 分别来自内外不同函数——查代理会话是否按同一 `session_id` 录到生成、`finish_session` 是否收尾；
   - **路线 B（SkyRL / verl）**：直接查返回对象本身（如 SkyRL 的 `rollout_details` 是否非空、首项有无 `completion_token_ids`）；
   - **流式接口**：先分清收到的一条消息是**整道题完成（NeMo-RL）**还是**单题中途进展（Prime-RL）**。

---

## 4. 源码核查入口与证据边界

<details>
<summary>展开固定提交源码索引与证据边界（核对代码时查这里）</summary>

- **Slime**：[调用方与内外函数](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L281-L336) · [样本与奖励约定](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/trajectory.py#L405-L420) · [Slime 报告](../reports/slime.md)
- **verl**：[输出构造](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L182-L209) · [verl 报告](../reports/verl.md)
- **Miles / SkyRL → Harbor**：[Miles 元数据映射](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L423-L465) · [Miles 适配函数出口](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L495-L513) · [SkyRL 读取 TrialResult](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L420-L436) · [SkyRL 逐轮展开与奖励赋值](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L144-L169) · [Miles 报告](../reports/miles.md) · [SkyRL 报告](../reports/skyrl.md) · [Harbor 执行层报告](../reports/harbor.md)
- **流式交付**：[NeMo-RL 报告](../reports/nemo-rl.md) · [Prime-RL 报告](../reports/prime-rl.md) · [AReaL 报告](../reports/areal.md)
- **其余路径**：[ROLL 报告](../reports/roll.md) · [Relax 报告](../reports/relax.md)
- **证据边界**：以上均为固定提交的静态核查。Miles 在该适配函数之外如何组装训练样本，需核对那一层的源码；Slime、verl 等默认路径之外也可以通过扩展转发中途事件。

</details>
