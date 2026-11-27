# Agent RL 基础设施走到了哪里

2026-11-24。问题起于 Dressage 对 Harbor 0.26.0 的适配。要判断下一步是否投入 Agent Sandbox，可以沿一组训练样本的来路看三件事：任务在哪里执行，哪些动作得到训练信号，训练端花了多久等到这组数据。

## 沿一组样本看已有能力和缺口

| 环节 | 社区或框架已有的能力 | 我们手里的证据 | 下一项值得回答的问题 |
| --- | --- | --- | --- |
| 任务计划与环境供给 | Harbor 能展开 Trial 计划并委派给环境后端。Kubernetes SIG Agent Sandbox 提供 `SandboxTemplate`、`SandboxClaim` 和 `SandboxWarmPool`。Dressage 原生预热还能按未来的 sample/session 提前发起初始化。[预热机制对照](../../agent-sandbox/references/dressage-prewarm-comparison.md) · [Kubernetes SIG 示例](https://agent-sandbox.sigs.k8s.io/docs/use-cases/examples/warmpool-quickstart/) | bwrap 已跑通。Kubernetes 侧已读 Pod 就绪与状态写回，Harbor 侧已追到外部适配器请求删除 Claim。[Agent Sandbox 阅读位置](../../agent-sandbox/README.md#current-reading) · [Harbor Step 018](../topics/02-harbor-integration/steps/step-018-harbor-sandbox-backend/01-scope.md) | 在真实集群里，同一次 Trial 能否领到可用环境、执行命令、带回产物并释放资源？ |
| Agent 执行、评测与重试 | Harbor 执行 Agent、调用 verifier、选择尝试结果。Dressage 路由模型请求，把轨迹、奖励和样本关联到这次尝试。 | 在 `06d4c24` 上，真实 Claude Code 经 Gateway 和 Proxy 完成 bwrap 单题，正常时 reward 为 1 且提交一份 bundle，取消时提交零份。Slime 重试实验中只返回第二次尝试的 4 个训练 token。模型回答与 tokenizer 用本地测试实现。[适配验收记录](../implementation/harbor-026-upgrade/prs/001-harbor-026-compatibility/validation.md) | 换执行后端时，哪些结果仍能对上同一个 Trial？可以直接复用这道题和已有验收条件。 |
| 轨迹变成训练样本 | Dressage 可以把一次尝试的轨迹拆成多个 `Sample`。Slime 整理训练字段并按数据并行分发。Agent Lightning 报告过同一类问题：按样本数平均损失时，拆段多的 rollout 可能获得更大权重。[Slime Step 016](../../slime/topics/02-rollout-reward/steps/step-016-sample-to-train-data/README.md) · [Agent Lightning 实验](https://www.microsoft.com/en-us/research/blog/agent-lightning-v1-0-a-3500-line-lightweight-agentic-rl-framework-for-training-agents-with-real-harnesses/) | 已追到训练字段和分发，也实际收到过与获选尝试一致的样本。此次迁移验收止于 Slime 返回样本。 | 同一条轨迹保持 token、奖励和同组其他轨迹不变，只改变切段方式，有效 token、组内优势和损失中的相对权重会怎样变化？这项对照可从 CPU 上的转换与归一化开始。 |
| 推理排队与整组等待 | Slime 能把 SGLang 返回的请求排队时间和端到端时延按 rollout step 聚合，训练侧另有 reward、loss 等指标。Dressage Proxy 也能读取响应里可选的 `queue_time` 和 `e2e_latency`。[Slime 可观测性](https://thudm.github.io/slime/advanced/observability.html) · [Dressage Proxy](https://github.com/dextermayhewjd/Dressage-contrib/blob/06d4c24d50d396a79975f05bd613ea74dcc717fe/dressage/proxy/server.py#L2524) | 本地验收能辨认 Trial、尝试、请求和最终样本。固定推理回答的耗时不能代表真实服务排队，验收也没有记录真实训练进程开始取这组数据的时间。 | 晚到的样本在等环境、等模型、执行工具还是等 verifier？它的延迟是否真的推迟了整组交付？ |
| 训练更新与样本新鲜度 | Slime 的主循环衔接生成、训练和权重更新。AReaL 提供采样与训练并行、限制策略版本落后的机制。Microsoft AI 的系统报告还区分了一条轨迹执行期间、等同组样本期间以及排队进入 learner 期间的版本变化。[Slime Step 017](../../slime/topics/04-training-data-updates/steps/step-017-generation-training-loop/README.md) · [AReaL 异步训练](https://github.com/areal-project/AReaL/blob/main/docs/en/algorithms/async.md) · [Microsoft AI 实践](https://microsoft.ai/news/rl-infrastructure-at-microsoft-ai/) | 已沿源码读到一轮训练完成及生成侧权重更新。Dressage 样本带有观察到的权重版本。本轮适配没有运行 GPU 优化器。[样本元数据](https://github.com/dextermayhewjd/Dressage-contrib/blob/06d4c24d50d396a79975f05bd613ea74dcc717fe/dressage/integrations/harbor/rollout.py#L656) | 真实 learner 等数据多久？采样用的策略与消费样本时的策略差几次更新？缩短交付时间是否也减少版本差？ |

## Agent Sandbox 已走到哪一步

Harbor 0.26.0 的 ACK 后端包含 OpenKruise 的 `SandboxClaim` 路径。Kubernetes SIG Agent Sandbox 用自己的 API 组。本项目 Step 018 读的是 SIG 仓库 PR #2125 中固定在 `c00d77bd` 的外部 `AgentSandboxEnvironment`，Harbor 调用方当时按 0.25.0 阅读。本次查询时 #2125 页面仍标为 Open。这个区分决定了实验起点：已有实现可用来做兼容验证，Harbor 0.26.0 与该适配器在我们的集群任务上还缺一份运行结果。[Harbor 0.26.0 ACK 实现](https://github.com/harbor-framework/harbor/blob/v0.26.0/src/harbor/environments/ack.py#L2296) · [外部适配器 PR](https://github.com/kubernetes-sigs/agent-sandbox/pull/2125) · [已读调用路径与版本](../topics/02-harbor-integration/steps/step-018-harbor-sandbox-backend/01-scope.md)

`JobPlan` 知道后面有哪些 Trial，WarmPool 维持某种模板的备用环境。两者之间还有一个决定：给哪个模板预留多少环境，什么时候让具体 Trial 领取。命中预热池能缩短领取时间，只有被缩短的等待原先挡住了整组交付，训练端才有机会更早拿到样本。[SIG 预热池示例](https://agent-sandbox.sigs.k8s.io/docs/use-cases/examples/warmpool-quickstart/) · [Dressage 的按任务预热](../../agent-sandbox/references/dressage-prewarm-comparison.md)

## 用什么证据判断瓶颈

例如同组有八个 rollout，其中七个提前拿到沙箱，最后一个仍在等模型回复。若训练必须等齐八个，整组交付时间由最后一个决定。反过来，如果最后一个一直在等环境，预热就有可能改变交付时间。两种情况在只看“平均沙箱启动时间”的 dashboard 上很难分辨。这是诊断示例，尚无本项目实测能断言哪种情况占主导。

| 想判断的瓶颈 | 最小可观察证据 | 由它决定的投入 |
| --- | --- | --- |
| 环境冷启动拖慢整组 | 同一任务集、镜像、并发度与推理设置下，比较无备用实例和有备用实例两组。从请求环境记到首次命令成功，再比较整组可交付时间、热命中及备用实例占用。 | 关键组也提前就绪时，继续研究池容量、模板匹配或 `JobPlan` 前瞻。 |
| 模型服务或少数长任务拖尾 | 按组、Trial、attempt 串起环境就绪、模型请求与排队、工具执行、评测完成和组可交付时间，找出最后完成的样本。 | 请求排队占主导时查推理服务。若时间集中在某段工具执行或 verifier，则检查相应阶段。 |
| 训练端缺数据或拿到过旧数据 | 同时记 learner 已能取下一批的时刻、实际取到可用批次的时刻、采样版本和消费版本。按训练模式排除本就安排给其他工作的时间。 | 有实际等数或样本过旧的证据后，再比较批次组织、采样与训练重叠方式、权重发布节奏。 |

## 按剩余工作量排优先级

**首先查一批样本在哪里等。** Dressage 的 Harbor 同步入口按整批返回。每轮并行执行的分区先汇总，按配置处理失败组的重试或替补，最后把各组样本一起交给 Slime。这给出了一个具体的等待位置；它在代表性工作负载上花多少时间仍需测量。现有 Harbor 指标已有组数、组重试和替补次数，原生异步 rollout 还实现了策略版本差指标。两条入口的运行证据分别核对。[Harbor 分区汇总](https://github.com/dextermayhewjd/Dressage-contrib/blob/06d4c24d50d396a79975f05bd613ea74dcc717fe/dressage/integrations/harbor/rollout.py#L974) · [整批交付](https://github.com/dextermayhewjd/Dressage-contrib/blob/06d4c24d50d396a79975f05bd613ea74dcc717fe/dressage/integrations/harbor/rollout.py#L1257) · [原生异步版本差指标](https://github.com/dextermayhewjd/Dressage-contrib/blob/06d4c24d50d396a79975f05bd613ea74dcc717fe/dressage/rollout/staleness.py#L196)

最小实验是一批两个组，同时启动，让其中一组在模型回复前出现可控延迟。记下各组最后一次有效尝试结束、整个 rollout 返回 Slime 的时间，和无延迟基线对照。这能量出快组完成后多久才交付，也能检查我们能否从记录定位慢组。真实负载的主要耗时和 learner 的 GPU 等待须另取运行证据。

**其次补训练端的一次交接。** Dressage 已有用例覆盖多段奖励广播、按 prompt 计算归一化分母和无效样本掩码。剩余问题是正在使用的训练配置怎样在 loss 中消费这些字段，以及权重更新后怎样反馈到生成侧。[多段奖励测试](https://github.com/dextermayhewjd/Dressage-contrib/blob/06d4c24d50d396a79975f05bd613ea74dcc717fe/tests/test_reward_post_process_multi_segment.py#L158) · [归一化测试](https://github.com/dextermayhewjd/Dressage-contrib/blob/06d4c24d50d396a79975f05bd613ea74dcc717fe/tests/test_convert_samples_multi_segment.py#L302)

**Agent Sandbox 有明确的验收边界。** 有可用集群时，沿 Step 018 固定一题和适配器版本，验证申请、首次命令成功、产物、reward 和结束后的资源状态。Oracle 可先验证环境合同，再按需要换回已有 bwrap 对照的 Claude 单题。若批次时间线显示环境准备明显推迟交付，再投入 WarmPool 容量和 `JobPlan` 前瞻。这份排序针对本项目的剩余工作，沙箱多租户运营和 Megatron 的大规模训练优化各有独立的工作范围。
