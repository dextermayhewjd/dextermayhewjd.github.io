# 外部 Agent Harness / 沙箱 / 工具环境 · 阅读导航

[机制主文（草稿）](agent-sandbox-harness-mechanism.md) · [直达三道开关总图](implementations/README.md) · [交流历史](flow.md) · [返回机制对照](../README.md) · [Domain 01 第 1 项](../../README.md#mechanism-agent_sandbox_harness) · [阅读清单 #1](../../current-reading-list.md#reading-1)

**核心问题。** 给定一项任务和一个模型访问入口，rollout 怎样选定执行者、推进一次交互，并取回这次运行的结果？

**观察点。** 沿用两轮案例 `call → 工具执行 → 结果 4`。在每个固定版本中找出谁拥有循环，哪一层能看见工具调用与观察，以及任务结束时交回的是代码 diff、评分、逐轮数据还是 episode 记录。`4` 是教学案例的单轮结果；查看一次完整 Trial 时，要另外定位外层调用者实际消费的字段。[已有两轮场景](../../scenarios/trajectory-management/README.md#harness-and-tools)

**停止位置。** 追到执行结果交回 rollout，标出环境或工具的所有者及可核对的清理入口。跨 SDK、CLI 或服务时，报告明确源码追到的边界。下一轮 token 怎样续接，可回到 [TITO 的第二轮输入精读](../tito-token-continuity/README.md)；怎样将结果判为成功或失败，另见[自动化评估](../../current-reading-list.md#reading-14)。

## 今天从哪里读？

| 带着什么问题进来 | 主入口 | 里面有什么 |
| :--- | :--- | :--- |
| **第一次读：怎么跑起来？** | [机制主文：工具返回以后，谁推进下一轮？](agent-sandbox-harness-mechanism.md) | 用 Slime 与 verl 的两张泳道图追同一个工具结果，再沿函数树定位 CLI 启动与远端沙箱调用。 |
| **已读过 / 要做设计取舍** | [直达三道开关总图](implementations/README.md) | 3 开关选项图 · 3 仓组合表 · 折叠十仓速查 · 排障三问与 [分水岭一](implementations/loop-control-and-model-routing.md) · [分水岭二](implementations/sandbox-scope-and-lifecycle.md) · [分水岭三](implementations/rollout-results-and-trace-delivery.md) |

<a id="reports-index"></a>

## 按固定版本查源码

| 固定版本报告 | 源码版本 | 入口归属 | 在本路径可见的交付 |
| --- | --- | --- | --- |
| [Slime](reports/slime.md) | [540ea919e45b](https://github.com/THUDM/slime/tree/540ea919e45b8b929198abce008a103be9cfc779) | Coding Agent 示例 · Claude CLI | 工具结果随下一轮请求回流。rollout 读取退出码和工作区 diff，评分后交回 samples。 |
| [verl](reports/verl.md) | [1d367a4f459a](https://github.com/verl-project/verl/tree/1d367a4f459a43768f76312c0d3430a99ec46b8c) | 框架实验模块 · ToolAgentLoop | 一轮得到 ToolResponse，终止时构造 AgentLoopOutput。 |
| [Miles](reports/miles.md) | `v0.2.0` · [8e419cc739fb](https://github.com/radixark/miles/tree/8e419cc739fb09b5f21085aeacc7f6fd951084e1) | 实验集成 · 自定义 Agent 函数 | TrialResult 映射成 reward、exit_status、agent_metrics 与 trial_dir。 |
| [SkyRL](reports/skyrl.md) | `skyrl-v0.5.0` · [87d196532420](https://github.com/skyrl-project/SkyRL/tree/87d1965324200dcfa73f57f1e58de86514f14172) | 核心集成模块 · HarborGenerator | HarborTrajectoryOutput 携带 rollout_details、reward、轮数及停止原因。 |
| [AReaL](reports/areal.md) | [298412a40f5b](https://github.com/areal-project/AReaL/tree/298412a40f5b84ae6b2042987e81777e6dd0f284) | 训练 workflow 示例；v2 Agent Service | 训练示例导出带 reward 的 interactions；服务端还可交回 AgentResponse 与事件。 |
| [ROLL](reports/roll.md) | `v0.4.0` · [581046abce14](https://github.com/alibaba/ROLL/tree/581046abce143e643221f8e292895c46a3b20112) | Agentic SWE 示例 · RockTBNativeEnv | 每次 step 交回 observation、reward、terminated、truncated 和 info。 |
| [Relax](reports/relax.md) | `v0.2.0` · [7ab2134bee3a](https://github.com/redai-studio/Relax/tree/7ab2134bee3a77158c29de82017bd2cd11dd75ac) | Agentic 进程管理 + ReTool 示例 | 一次工具回包进入 messages；episode 元数据经 RELAX_OUTPUT_JSON 交付。 |
| [NeMo-RL](reports/nemo-rl.md) | `v0.8.0` · [5e012b45e820](https://github.com/NVIDIA-NeMo/RL/tree/5e012b45e8206bc293c4882abe5c205e5c6e2d09) | 框架环境适配器 · NemoGym | 按完成顺序交回 rowidx、agent_ref、处理后的结果及批次耗时。 |
| [Prime-RL](reports/prime-rl.md) | `v0.12.0` · [0c846e03b025](https://github.com/PrimeIntellect-ai/prime-rl/tree/0c846e03b025a65b3c9a62a439f547a48ecc938a) | 框架 EnvWorker + verifiers 依赖 | 执行中可回调 trace delta；完成时返回 episode head，可附完整 record。 |

**九仓之外的执行层。** [Harbor 报告](reports/harbor.md) 分别定位 v0.25.0 的执行契约、Miles 示例采用的分支和 SkyRL 锁定的 v0.14.0。两仓共用 Trial 这一层，两份报告分别保留调用方的配置与返回字段。 Slime 和 Dressage 共同提供前述两轮教学场景，Dressage 的逐轮轨迹证据保存在[场景报告](../../scenarios/trajectory-management/reports/dressage.md)。

本批报告来自固定提交的静态源码核查。每份报告提供可点击的代码位置及原仓测试或示例入口。本轮没有启动外部 Agent、沙箱或分布式训练，也没有把材料建成计为个人已读。
