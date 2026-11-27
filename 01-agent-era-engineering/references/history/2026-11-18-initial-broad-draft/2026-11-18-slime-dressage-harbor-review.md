# 实战复盘：看 Slime × Dressage × Harbor 时，我们在思考什么、哪里该守、哪里该放？

[返回归档入口](README.md) · [返回专题入口](../../../README.md) · [20/80 核心判别尺](01-non-outsourceable-core.md) · [冷启动协作法](02-cold-start-collaboration.md)

记录日期：2026-11-18。

本文结合当前正在推进的三个核心仓库（[Slime](../../../../slime_photo/code-reading/repo-reading-route.md)、[Dressage](../../../../00-repo-reading/repositories/dressage/README.md)、Harbor）以及独立改造仓库（[MiniMax × Harbor 实施记录](../../../../00-repo-reading/repositories/dressage/implementation/minimax-harbor/README.md)），回答两个具体问题：

1. 对照“死守建模权与证伪权”，我们前期的拆解和改造哪些做对了，哪些耗错了心力？
2. 面对这三个仓库组成的架构，剥掉那 80% 不必细抠的样板与循环后，真正必须装在自己脑子里的 20% 架构模型到底是什么？

---

## 一、前期拆解与改造的真实复盘

| 环节 | 已经做对、真正锻炼了工程判断力的地方 | 曾经耗错心力或过度外包的地方 | 后续调整方式 |
| --- | --- | --- | --- |
| **`agent-api-integration` 契约与适配**<br>（[doc-004](../../../../00-repo-reading/repositories/dressage/implementation/minimax-harbor/backlog/docs/doc-004%20-%20消息-API-Adapter-接口约定与测试案例.md)） | 1. **冷启动借力合理**：让 Agent 先梳理出 `GenerationRequest / GenerationResult` 草案，守住了“绝不伪造 `output_ids / logprobs / weight_version`”的真伪边界。<br>2. **关键架构纠偏**：在 8.2 砍掉冗余嵌套校验、在 8.4–8.5 要求将主干三步与防御检查分层、在 8.7 指出不能一刀切拒绝 `stop / tool_choice` 而丢失 Agent 控制意图。 | 早期 `bridge` 生成时主流程与防御检查混杂，且百余项测试边界大多由 Agent 先行枚举，人处于事后审阅位置。 | 继续保留“Agent 拟契约草案”，增加前置的**逐字段存在性审讯**与**由人先钦点 3 个破坏场景**。 |
| **`Slime` 与 `Harbor` 源码拆解**<br>（如 [Step 016 过程记录](../../../../00-repo-reading/repositories/dressage/topics/02-harbor-integration/steps/step-016-cancellation-and-retries/04-flow.md)、[Trial._finalize 卡](../../../../00-repo-reading/repositories/dressage/topics/02-harbor-integration/steps/step-016-cancellation-and-retries/02-short-term-memory/functions/harbor/trial/trial.py/Trial._finalize.md)） | 宏观路线收敛果断：在 Slime 及时停掉 Megatron backend 深挖；在 Dressage × Harbor 清晰分清了原生 `BlackboxServer` 与 `Harbor Trial` 两条路线的归属差异。 | 1. **预制菜效应**：常由 Agent 先把 `[1]–[6]` 编号、核心问题和代码切片全盘喂出，缺少看源码前的“30 秒风险盲猜”。<br>2. **排版内耗**：花了较多轮次讨论函数卡的折叠层级、标题措辞与行旁注释排版（属于 80% 展示胶水），还为 `_scrub_jobs_dir` 等机械收尾单独建卡。 | 80% 机械辅助函数（脱敏循环、日志句柄关闭、参数拼装）不再单独深挖建卡；卡片排版完全交由模板自动处理，精力只投向下方四大不变量。 |

---

## 二、三仓联合架构：剥离 80% 胶水后，脑子里必须留下的 20%

看 `Slime`、`Dressage`、`Harbor` 三个仓库时，不需要记住每个文件有多少辅助函数，只需要在脑子里死死钉住 **“一张控制权地图 + 四次数据形态跃迁 + 四条系统不变量”**。

### 2.1 一张控制权地图：三个仓库各自“拥有”什么？

```text
[Slime] 拥有：RL 训练轮次、样本批次账本（BatchBuilder）与训练/生成权重同步闸门
   │
   │ 批量 rollout hook（generate_rollout_harbor_sync）
   ▼
[Dressage 集成层 + Proxy] 拥有：模型路由凭证、多轮会话账本（SessionManager）与轨迹结算（Plugin）
   │                                           ▲
   │ 创建并启动 Harbor Job                      │ 运行期旁路 HTTP 请求（携带 trial/session 凭证）
   ▼                                           │
[Harbor] 拥有：并发队列（TrialQueue）、单题状态机（Trial.run）、环境契约（BaseEnvironment）与评测器（Verifier）
   │
   └── 在 BaseEnvironment 子类沙箱内运行黑盒 Agent CLI（如 Claude Code / Codex）——由 CLI 自己跑多轮工具循环
```

**看这张图必须想透的 3 个架构决策（为什么非得这么拆）**：

1. **为什么模型请求走旁路（Agent CLI → Dressage Gateway），而不走 Harbor 返回值？**
   - 黑盒 Agent CLI 在沙箱容器内独立跑多轮“思考 → 调工具 → 看结果 → 再调模型”循环；Harbor 只负责启动该进程并在结束后跑测试脚本打分，看不见中间每一轮对话。Dressage 必须靠 **HTTP 网关拦截 + 插件生命周期事件（`START / CANCEL / END`）**，在旁路把离散的 HTTP 请求缝合回同一次 Trial 的完整轨迹。
2. **为什么 Harbor 路线接 Slime 的“批量 rollout 钩子”，而不接“单样本 custom-generate 钩子”？**
   - Harbor 的 `Job + TrialQueue` 本身就是一套完整的并发与重试调度器。如果硬塞进 Slime 的单样本异步 worker 里，两套并发队列互相套娃，限流、取消与重试职责就会打架。
3. **换底座时，切口分别在哪里？**
   - **换模型（本地 SGLang → 国内厂商 MiniMax API）**：切口在 `Dressage Proxy` 进入本地分词之前（`message_backend`），绝不去动 Harbor 的 Trial 编排或 Session 归属锁。
   - **换沙箱（本地 Docker/bwrap → K8s Agent Sandbox）**：切口在 Harbor 的 [`BaseEnvironment` 七类操作接口](../../../../00-repo-reading/repositories/dressage/references/harbor-sandbox-interface-map.md)，绝不去改 `Trial.run` 或 `Verifier`。

---

### 2.2 四次数据形态跃迁（哪里最容易发生“静默污染”）

一条任务在三仓之间流动时，数据形态变了四次。每次跨界时，重点看**什么字段不能丢、什么字段绝不能造假**：

| 阶段 | 核心数据结构 | 必懂的边界与防污染问题 |
| --- | --- | --- |
| **① 题目与环境定义** | Harbor `Task / TrialConfig` | 题目要求什么环境能力（单容器、网络、CPU/内存、超时）？当前沙箱后端不支持时能否在启动前诚实拒绝？ |
| **② 单轮模型交互** | `GenerationRequest` ↔ `GenerationResult` | 为什么必须原样保留 `assistant_message` 和原始 `tool_calls` 参数字符串（哪怕模型吐出截断的坏 JSON 也交由工具层报错，不在网关层静默丢弃工具调用）？ |
| **③ 会话轨迹与结算** | `SessionManager` 记录 ↔ `AttemptRecord` | 同一个 `session_id` 的多轮回合如何严格保序？收到 `CANCEL` 时如何标记 `poisoned`，防止半截轨迹在 `END` 时被正常提交？ |
| **④ 评测结果 / 训练样本** | Harbor `TrialResult` ↔ Slime `Sample` | **纯 API 评测模式**：没有可信的采样 `tokens / logprobs / weight_version`，必须显式置空并关闭 `require_trainable_tokens`，只消费消息历史与 Verifier 奖励；**RL 训练模式**：必须核对 `loss_mask` 与模型版本的严格对齐。 |

---

### 2.3 四条跨仓系统不变量（每次审代码与做测试的标尺）

无论后续看 Step 013（K8s Agent Sandbox）还是推进 MH-004 / MH-007，每次只用这四把尺子去验证：

1. **归属不串台**：并发跑多个 Trial 时，模型请求、轨迹记录、评测分数和容器句柄是否 100% 绑定在同一身份键上？
2. **脏结果不入库**：超时、取消、环境异常中断的尝试，可以留下调试日志和 `result.json`，但绝不能混入成功评测集合或可训练 Sample 批次。
3. **本地标记不冒充远端释放**：Python 对象里标了 `stopped = True` 或退出了 `finally`，不代表远端 K8s 的 `SandboxClaim / Pod` 已经销毁；必须明确远端回收机制与残留检查方法。
4. **不支持即显式失败（Fail-Loud）**：未验证或不支持的采样控制参数、环境挂载或网络要求，一律显式报错，绝不静默降级假装正常跑完。
