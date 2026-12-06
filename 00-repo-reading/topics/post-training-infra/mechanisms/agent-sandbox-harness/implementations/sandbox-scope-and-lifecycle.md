# 分水岭二 · 沙箱框住的是一次工具调用，还是整个任务工作区？

[专题导航](../README.md) · [上一道：循环控制权](loop-control-and-model-routing.md) · [下一道：结果交付](rollout-results-and-trace-delivery.md)

## 1. 一句话核心矛盾

工具已返回 `4`，下一轮还没开始。此时有两种做法：

- **沙箱只隔离“单次工具执行”**：Agent 留在框架这边保存消息历史，每次把一段代码交给远端工具服务，取回 stdout / stderr。边界清晰，但多轮之间要共享的文件和状态必须由接口显式提供。
- **沙箱框住“整个 Agent 与工作区”**。以 Slime 的 SWE 任务为例，rollout 启动一次 Claude CLI。同一次运行中，CLI 可以多次请求模型、修改和测试同一份代码。CLI 退出后，rollout 趁工作区还在取出 diff，再释放沙箱。

---

## 2. 一张图看懂「沙箱框住了谁、寿命有多长」

```text
【路线 A · 工具级沙箱（以 verl SandboxTool 为例；Relax 同属工具服务但清理不同）】
  ┌─ RL 框架 / Agent 进程 ──┐   一次一段代码   ┌─ 远端工具服务 ──────┐
  │ 保存多轮 messages       ├──── RPC ────────►│ 执行 → stdout       │
  │ verl: create / release  │◄─── 输出 ────────┤ （容器寿命归服务端） │
  └─────────────────────────┘                  └─────────────────────┘
  寿命关键点：release 释放的是客户端工具对象，不等于远端容器已销毁

【路线 B · 工作区级沙箱（以 Slime SWE 正常路径为例；Harbor / ROLL 见下表）】
  ┌─ RL 框架 ─────────────────┐  启动并等待   ┌─ 任务沙箱（工作区内）────────┐
  │ rollout                   ├──────────────►│ Agent CLI ◄──► 多轮改代码测试│
  │   ├─ CLI 退出：先取 diff! │◄── git diff ──┤ （同一次运行复用同一份仓库） │
  │   └─ 最后离开上下文删箱   ├── __aexit__ ─►│ 销毁容器                     │
  │ Adapter（沙箱外）         │               └──────────────────────────────┘
  │   └─ 按会话记录模型轨迹   │  （独立于工作区寿命，关箱后仍可导出训练样本）
  └───────────────────────────┘
```

> Slime 关闭沙箱前要取 diff，因为待评分的代码改动还在工作区里。已经记入 Adapter 侧的模型轨迹有独立的寿命，关闭工作区后仍可用于生成训练样本。[Slime 的任务调用与收尾](../agent-sandbox-harness-mechanism.md)

---

## 3. 因果权衡与「按资源找清理负责人」

| 沙箱边界 | 换来什么 | 需要承担什么 | 代表路径 |
| :--- | :--- | :--- | :--- |
| **工具级：只隔离一次执行** | 能单独限定一次执行的输入、耗时、返回字段；失败时有请求边界可查 | 仅看到一次 RPC，无法判断后端是否每次新建容器、保留哪些状态 | verl（教程 `SandboxTool`）、Relax（ReTool） |
| **工作区级：Agent 与仓库同住** | 下一轮能直接看到上一轮改过的文件，适合反复修改与验证 | 沙箱在等待期间持续占资源；超时与退出要协调终止、取产物、回收的顺序 | Slime、Harbor Trial、ROLL（ROCK） |

“工具调用完成”不能证明“环境已经回收”。下面按“哪个对象、在什么时刻、由谁清理”逐项列出：

| 框架 | 对象与时刻 | 谁清理 |
| :--- | :--- | :--- |
| **Slime** | CLI 退出后，先收集 metrics 并取 `swe.git_diff`，再离开建箱上下文 | `boot_agent_sandbox` 的上下文调 `sb.__aexit__`；提前销毁会拿不到评分用的 diff |
| **verl** | 每次工具调用结束 | `ToolAgentLoop` 在 `finally` 调 `BaseTool.release(instance_id)`，释放的是工具实例；教程 `SandboxTool` 经 `sandbox_fusion_url` 调远端服务，容器寿命归服务端 |
| **Relax** | 一个 episode 结束；整个作业退出 | runner 终止并回收 Agent 子进程组；`run_episode` 的 `finally` 调 `client.close()`，此版本方法体为 `pass`；自建工具服务由训练入口的 `tool_service()` 上下文收尾，显式传入的外部服务走 `nullcontext`，归其所有者 |
| **Miles → Harbor** | 等待超时 | Miles 取消等待并交回 `TimeLimitExceeded`；对照的 Harbor fork 提交中，`Trial.run` 在 `finally` 调 `_finalize`，停止环境按配置的删除选项执行，停止操作受 `asyncio.shield` 保护 |
| **SkyRL → Harbor** | 每次 Trial 尝试结束 | SkyRL 在 `finally` 关闭本次模型 session；环境由 Harbor Trial 停止，删除行为取决于配置 |
| **ROLL** | 一次 `step` 返回 | `step` 返回不代表环境结束；普通非 debug 路径由 `RockTBNativeEnv.close()` 调 `stop_sandbox()` |
| **AReaL / NeMo-RL / Prime-RL** | 会话关闭、结果流结束、slot 释放 | 各自只回收 SDK 会话、本次结果流或请求到 slot 的本地关联；外层服务或沙箱的生命周期另查（详见各报告） |

### 两个立刻用得上的判断

1. **选型先问：下一轮必须读到什么？** 只需要上一次工具的返回值，就按工具请求的输入输出核查隔离边界；必须读到先前改过的仓库，就要追跨轮工作区的身份与寿命。
2. **排查泄漏时，别把“看到 `finally: close()`”当作“远端沙箱已销毁”。** 按五类对象逐层核对：单次请求、客户端工具对象、模型 session、Agent 进程、沙箱容器或服务，每层各有负责人和日志。

---

## 4. 源码核查入口与证据边界

<details>
<summary>展开固定提交源码索引与证据边界（核对代码时查这里）</summary>

- **Slime**：[取产物与清理的位置](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L281-L305) · [Slime 报告](../reports/slime.md)
- **Slime 的沙箱外状态**。[Session 的字段与轨迹归属](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/adapters/common.py#L46-L57) · [模型请求、回包和逐轮记录](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/adapters/common.py#L415-L473) · [rollout 将 reward 传给 Adapter](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L325-L339) · [finish_session 导出样本](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/adapters/common.py#L314-L345)
- **verl**：[工具分派与 release](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L476-L496) · [教程工具的 HTTP 请求](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/examples/tutorial/agent_loop_get_started/sandbox.py#L28-L45) · [返回工具观察](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/examples/tutorial/agent_loop_get_started/sandbox.py#L51-L69) · [verl 报告](../reports/verl.md)
- **Relax**：[Relax 报告](../reports/relax.md)
- **Miles / SkyRL → Harbor**：[Miles 报告](../reports/miles.md) · [SkyRL 报告](../reports/skyrl.md) · [Harbor 的 Miles 分支](../reports/harbor.md#miles-fork) · [Harbor 的 SkyRL 版本](../reports/harbor.md#skyrl-version)
- **ROLL**：[ROLL 报告](../reports/roll.md)
- **AReaL / NeMo-RL / Prime-RL**：[AReaL 报告](../reports/areal.md) · [NeMo-RL 报告](../reports/nemo-rl.md) · [Prime-RL 报告](../reports/prime-rl.md)
- **证据边界**：以上均为固定提交的静态核查。远端容器是否复用、何时销毁，要沿所配置的服务端另行核对；各框架的清理描述只针对所列配方。

</details>
