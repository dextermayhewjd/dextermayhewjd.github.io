# C07 · 主 Agent 的 Gateway 路由

## 从旧 integration 看 C07 改了哪一步

在升级前的随仓 Job 中，`name: claude-code` 选择执行任务的客户端，`model_name: Qwen/Qwen3.5-4B` 选择它要调用的模型。部署方在 Dressage profile 中配置远程沙箱可达的 `gateway.advertise_url`。同一份 Job 可以运行多次，每次尝试使用的路由凭证由 Dressage 在运行时分配。[原 Job](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/examples/harbor/harbor_job_configs/terminal-bench-2-e2b.yaml#L14-L17) · [原插件准备 Trial 副本和凭证](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/plugin.py#L348-L385)

**原流程。** Dressage 把客户端应使用的地址和 Trial 凭证引用写入 Agent 副本的环境。Harbor 用副本构造并启动客户端，由客户端发出模型请求。Job 作者可以配置并发、工具权限和生成参数；模型服务地址和模型 API key 留给 Dressage 注入。[原注入函数](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/plugin.py#L1031-L1064)

**C07a 新增的交接。** Harbor 0.26 会分别解析顶层 `base_url` 和 `model_api_key_name`。对支持显式设置的连接，Dressage 在 Trial 副本上将这两个字段指向同一次尝试，然后核对 Harbor 实际解析出的地址和 key。Job 作者继续省略这两个字段。用户通过客户端原生配置另选推理服务或凭证的情形见 07b、07c 的支持限制。[0.18 与 0.26 对照](../../../../investigations/07-agent-routing/README.md#evidence) · [07a 修复决策](07a-claude-base-url.md)

| 文档 | 解决的问题 | 状态 |
| --- | --- | --- |
| [07a · Gateway 地址与 Trial 凭证](07a-claude-base-url.md) | Dressage 接管连接时，客户端最终取得的地址和凭证是否属于同一条 Trial 路由？ | 公共绑定已提交为 `73347a1`。Terminus-2 的 OpenAI Chat 基础地址修复已在本地提交为 `e0a2a04`。 |
| [07b · Claude Code 的 settings](07b-claude-settings.md) | Claude 原生 settings 怎样影响已注入的路由？ | 已验证原生地址能覆盖启动环境；保留调查与历史实验 |
| [07c · Codex 的活动 profile](07c-codex-profile.md) | Codex 最终会使用哪个 provider？ | 已验证活动 profile 的优先级；保留调查与历史实验 |

C06（`a1087bb`）之后，个人分支先提交 bwrap 回环修复（`b589289`），再提交 07a（`73347a1`）。07a 卡片记录 Codex 的修前失败、公共连接的配对方法和验收边界。

07b 和 07c 的旧拒绝方案保存在 `backup/c07-before-review`。相关评审和提交顺序见 [C06 评审表](../06-harbor-version.md#post-commit-review) 和 [PR-001 提交顺序](../../README.md#review-order)。

## C07 支持边界与合入条件

这次升级保留 CLI rollout 和 Slime training 中**主 Agent** 的模型请求路由。用户在 Harbor Job 里选 harness、模型、生成参数和工具权限。部署方在 Dressage 配置 Gateway；每次尝试的凭证由 Dressage 提供。写 Job 时可以省去原生 settings、TOML 和 `AgentConfig.env` 中的服务地址及认证字段。Harbor 支持某种原生格式，或允许指定 `agent_protocol_overrides`，本身不足以证明客户端会使用这条路由。

**沿用 C05 的决定。** C05a 在 Dressage 管理的沙箱里建日志目录。C05b 已复现空挂载故障，但用户挂载的目录是否允许初始化需要另行约定，通用修复还改变了其他合法挂载的行为，因此暂缓。C07 也有同一条界线：Dressage 可以设置自己负责的地址和凭证；若改写会替用户选择模型条目、合并生成参数或改变认证后端，就需要用户消除歧义。[C05a / C05b 决策](../05-log-directories/README.md#sandbox-log-dirs) · [C05b 对照用例](../05-log-directories/05b-mounted-output-directories.md)

当前合入标准是复现 Dressage 管理的路由在 Harbor 启动流程中何处失效。用户只选模型、harness 和支持的协议时，系统应生成客户端所需的地址，并使用该次尝试的凭证。独立指定推理端点、provider 凭证或认证后端的原生配置超出支持范围；客户端可能在公共连接检查后读取这些字段。只含权限或生成参数的原生设置可以继续使用。

`e0a2a04` 只修 Terminus-2 在 `both` 模式显式使用 OpenAI Chat 的基础地址。顶层和 `kwargs` 两种写法均已验证到本机 HTTP 接收端。OpenCode V2 作为新增客户端兼容另行评审，Bedrock、Vertex 的误拒属于独立缺陷，Foundry 策略暂缓。[Terminus-2 修前与修后对照](07a-claude-base-url.md#pending-client-routing) · [预检范围](07b-claude-settings.md)

Harbor 0.26.0 默认集成套件在 `e0a2a04` 提交前复验为 177 项通过、8 项未选中。此前的 182 项通过属于同时包含 OpenCode V2 和预检修改的工作树。每条评审发现写明基线、最小输入、实际消费端、预期与实际行为。原生配置另选服务的已知现象归入对应调查卡；如果改动使原有行为退化，或新增凭证暴露、误拒等风险，仍按实际影响报告。将配置断言、真实 HTTP 请求和完整 Trial 的证据分别标明。

另用真实 Claude Code 2.1.293、Qwen Code 0.28.4 和 Codex 0.142.5 在隔离回环网络中检查标准启动流程。Claude 分别省略 settings 和只传工具权限，两次均到达 `/a/v1/messages`；Qwen 到达 `/a/v1/chat/completions`，Codex 到达 `/a/v1/responses`。每次请求的认证均匹配对应 Trial 的合成凭证。此项验证使用本地测试 Gateway。

**默认 Agent 路由的正式 CLI 复验。** 此前使用当时的工作树、Harbor 0.26.0 和随仓示例中的 `name: claude-code`、`model_name: Qwen/Qwen3.5-4B`。Agent 仅填写这两个字段，Dressage profile 保持 `agent_protocol_overrides: {}`，Harbor 保留默认凭证预检。执行 `harbor run --config job.yaml --plugin dressage --yes`，使用真实 bwrap、Claude Code、Dressage Gateway、Proxy 和 verifier，推理后端与 tokenizer 使用本地测试实现。1 个 Trial 成功，0 个异常，0 次重试。Proxy 收到 `POST /v1/chat/completions` 并返回 200，奖励为 1，轨迹含 4 个可训练 token。Harbor result、最终 manifest 和轨迹 bundle 的 Trial ID 均为 `d4ce5c21-1d36-4ee4-bd65-10390535ed78`。该结果覆盖默认 Agent 路由的本地 rollout；E2B 部署和 GPU 训练另行验收。

### 八个 harness 的本地 CLI 对照

同一道算术题使用 Harbor 0.26.0 正式 CLI、bwrap 和固定回答的本地推理后端。保留 Harbor 凭证预检，Job 中省略用户端点、模型凭证和客户端原生配置。Claude Code、Codex 和 Qwen Coder 使用默认协议。其他五个 harness 在 Dressage profile 中声明协议。验收检查模型请求、verifier 奖励、最终 manifest 和轨迹的 Trial ID。

| Harness 与输入 | 本次结果 |
| --- | --- |
| Claude Code、Codex，模型均为 `Qwen/Qwen3.5-4B` | 两个 Trial 都在 Proxy 收到 HTTP 200，reward 为 1，各有 4 个可训练 token，manifest、Harbor result 和 bundle 指向同一 Trial。 |
| Qwen Coder、OpenCode、MiMo，模型为 `Qwen/Qwen3.5-4B`；OpenCode V2 使用内置 Anthropic 模型 | Harbor 安装客户端时需要外网，受限沙箱报 `NetworkConnectionError`。四个 Trial 均未发出模型请求。预装 Qwen Coder 与 OpenCode 的客户端请求另有回环验收。 |
| OpenClaw，`Qwen/Qwen3.5-4B` + `openai` | Dressage 在启动前发现最终连接与本次路由不匹配。同一协议换成 `openai/gpt-4.1` 后离线连接校验通过，该输入的完整 Trial 待验。 |
| Terminus-2，`openai/gpt-4.1` + `openai` | Harbor 在 Dressage 注入 Trial 凭证之前要求模型 API key，Job 未进入执行阶段。 |

此前用三个源码版本和同一组 Agent 输入对照最终连接。默认 Claude、Codex 在 `b589289`（07a 前）、`73347a1` 和当时的实验工作树均得到正确地址及 Trial 凭证。07a 将 Codex 显式顶层旧连接改为本次路由，并将 Qwen 在 `both` 下的 OpenAI 基础地址从根路径修为 `/v1`。当时的 88 项定向路由用例覆盖了 OpenCode V2 和顶层显式格式的 Terminus-2。当前 Terminus-2 的两种写法与回环请求结果见 [07a](07a-claude-base-url.md#pending-client-routing)。

以下折叠记录保存 07b、07c 及 Qwen 原生路由自动改写的历史实验。实验中的清理、逐字段告警、settings 快照和 227 项测试结果属于收窄前的草稿。

<details>
<summary>展开收窄前的原生路由调查与验收</summary>

**本轮六条评审的验收结果。** 当时的实验工作树实现了以下六条。以 Harbor 0.26.0 运行默认集成套件，227 项通过，8 项按标记排除。新增的 28 个参数化用例覆盖拒绝输入和相邻的合法配置。下表中的拒绝发生在客户端启动前。

| 评审输入 | 本轮决策及验收 |
| --- | --- |
| Qwen v5 的 `modelProviders.openai.models` | 仅当选中的嵌套 OpenAI 模型显式写了 `baseUrl` 或 `envKey` 时拒绝，提示移除覆盖。活动模型只有生成参数、旧地址只在非活动模型中时，保留原配置。 |
| Qwen 同协议、同 ID、不同地址的多个活动候选 | 改写平铺条目会合并不同的注册项时，提示只保留目标条目。同 ID 但请求协议不同，或原本就用同一个地址时允许启动。 |
| Claude 启用 Foundry | settings、Trial 环境和宿主环境中的启用值按 Claude 的布尔开关处理，报错给出字段名。 |
| Claude 显式关闭替代后端 | `"0"`、`"false"` 放行。凭证字段单独检查，凭证字符串 `"false"` 仍按已设置的凭证处理。 |
| Codex 活动 provider 配置 `experimental_bearer_token` | 启动前提示移除该字段，由 Dressage 提供 Trial 凭证。错误信息只给字段名。 |
| 唯一冲突来自 `AgentConfig.env.OPENAI_BASE_URL` | 注入前比对旧地址。验证该字段出现在本 Trial 的汇总 warning，客户端继续使用 Gateway。 |

另用真实 Qwen Code 0.28.4 和 Codex 0.142.5 在隔离回环网络中验证允许启动的输入。Qwen 的 v5 活动条目省略路由覆盖，另一个模型保留旧地址和凭证变量；两次请求均到达测试 Gateway 的 `/a/v1/chat/completions`。Codex 的环境地址冲突被覆盖，请求到达 `/a/v1/responses`。服务端逐次核对了 Trial 测试凭证。此次验收未启动 GPU 训练。

可从静态配置判定的错误应尽早报告。当前集成的准备入口是 `on_job_start()`。若要承诺 GPU 申请前完成预检，需另从训练入口验证资源申请的先后顺序。新增 harness 或原生格式时，先给出真实客户端的请求路径、Trial 认证匹配结果，以及模型选择和用户参数保留的证据，再扩大支持范围。

## 同一条 Trial 路由如何交给不同 Agent

部署配置提供 Gateway 地址，也可以让 Dressage 在运行时取得地址。每个 Trial 从 Dressage 获得自己的凭证，重试时使用该次尝试的有效凭证引用。调用方只提供一次路由决定。Claude settings、Codex profile 等卡片分别保存客户端证据，卡片数量不决定配置次数或提交数。

**当时的实验实现。** `on_job_start()` 为每个待执行 Trial 分配凭证槽，在独立的 Agent 副本上调用一次 `_prepare_trial_agent_routing(agent, trial_name, env_name, gateway_url)`。全部副本通过启动检查后统一写回 Job。

1. 文件形式的 Claude、Codex 或 Qwen 原生配置先读取一次。本轮绑定与启动都使用已捕获的输入。
2. 通用 `_inject_agent_routing()` 写入运行环境与 Trial 凭证引用，核对 Harbor 解析的连接，并返回客户端实际应使用的基础地址。
3. 按原生格式修正可覆盖该连接的字段。Claude 清理 settings 环境，Codex 让冲突的活动 profile 继承有效 provider，Qwen 将匹配模型条目的地址和凭证变量与命令行对齐。文件输入写入 Job 私有快照，工具权限和其他模型、非活动 profile 保留。其他 harness 复用同一绑定与已支持的 provider 生成逻辑。
4. Dressage 合并本次 Trial 的配置冲突，只记录 Trial 与被接管的字段名。完成的 Agent 副本交给 Harbor 启动。

**本地验收。** Harbor 0.26.0 默认集成套件为 193 项通过、8 项按标记排除。新增 6 项回归在修前均失败、修后通过。另用测试 Job 和 Gateway 租约，在隔离回环网络上运行真实客户端，服务端逐次核对请求路径和认证值。测试后端返回固定响应，未运行 GPU 训练。

| 客户端 | 冲突输入 | 实际请求 |
| --- | --- | --- |
| Claude Code 2.1.293 | 内联或文件 settings 设置备用地址和凭证 | `POST /a/v1/messages`，认证匹配 Trial |
| Qwen Code 0.28.4 | 匹配模型的 provider 设置备用 `baseUrl` 与已赋值的 `envKey` | `POST /a/v1/chat/completions`，认证匹配 Trial |
| Codex 0.118.0 | 旧式活动 profile 显式选择另一个 provider | `POST /a/v1/responses`，认证匹配 Trial |
| Codex 0.142.5（Dressage 镜像固定版本） | 顶层自定义 provider 配置备用地址 | `POST /a/v1/responses`，认证匹配 Trial |

Codex 0.142.5 收到旧式 `profile = "prod"` 文件时，客户端在发送模型请求前报告不再支持这个格式。这份输入的实际 profile 验收使用 0.118.0，0.142.5 使用其可接受的 provider 格式。路由修正保留用户选择的原生配置格式。

## Harbor 0.26 各 Agent 的执行路径核对

Dressage 的路由约定适用于每个由插件接管的主 Agent。默认协议映射包括 Claude Code、Codex 和 Qwen Coder，其他 harness 通过 `agent_protocol_overrides` 显式选择协议。07a 核对公共连接；客户端还可能读取原生配置或使用独立传输实现。07b 的三个 `ANTHROPIC_*` 字段属于 Claude settings 的处理范围。

以下按实际消费端核对修后工作树。A 代表本地 Gateway，B 代表同一服务的另一基础路径。启动配置和传输对象的结果只覆盖对应输入；实际 HTTP 请求见上表。

| Agent | 最终会消费哪份输入 | 当前观察与验收边界 |
| --- | --- | --- |
| Claude Code | 启动环境与 `claude --settings` | 07b 修后已有真实 HTTP 验收。冲突 settings 被清理，请求到了 A，认证值属于本次 Trial。[07b](07b-claude-settings.md) |
| Codex | 生成的 TOML 和活动 profile 选中的 provider | 修前顶层为 A、活动 profile 指向 B。修后旧式活动 profile 继承顶层 A，其他 profile 保留。[07c](07c-codex-profile.md) |
| Qwen Coder | `~/.qwen/settings.json`，以及命令行的 `--openai-base-url`、`--openai-api-key` | 修前命令行指向 A，选中的模型条目保留 B。修后两处指向同一地址，条目使用 `OPENAI_API_KEY` 获取 Trial 凭证。0.28.4 客户端的实际请求已验。[Harbor 启动命令](https://github.com/harbor-framework/harbor/blob/3cb627394b95d3ae605f31e0d694edf508cf4b7b/src/harbor/agents/installed/qwen_code.py#L743-L759) |
| OpenCode、MiMo | 生成配置中被选中 provider 的 `options.baseURL` 与 `options.apiKey` | 测试的 OpenAI provider 中，旧地址和旧凭证被 A 的 `/v1` 和 Trial 凭证环境变量引用替代。OpenCode 的 Anthropic 客户端另有两个真实请求用例。[07a 验收](07a-claude-base-url.md) |
| OpenClaw | 合成的 `openclaw.json` 中活动 provider 的 `baseUrl` 与 `apiKey` | 测试的 OpenAI 条目最终是 A 的 `/v1` 和 Trial 凭证的环境变量引用。证据截至生成文件。[Harbor 生成 provider 配置](https://github.com/harbor-framework/harbor/blob/3cb627394b95d3ae605f31e0d694edf508cf4b7b/src/harbor/agents/installed/openclaw.py#L737-L750) |
| OpenCode V2 | V2 原生 `providers.<name>.settings` 和 `package` | 在选中的 Anthropic adapter 上复用 Harbor 的原生 provider 转换与 SDK 判断，生成的基础地址已是 A 的 `/v1`，旧凭证值已移除。证据截至生成配置。[V2 provider 转换](https://github.com/harbor-framework/harbor/blob/3cb627394b95d3ae605f31e0d694edf508cf4b7b/src/harbor/agents/installed/opencode_v2.py#L265-L290) |
| Terminus-2 | LiteLLM 传输对象及所选 provider | 普通 `openai/gpt-4.1` 用例传入 LiteLLM 的 `api_base` 是 A 的 `/v1`。`anthropic/…` 模型显式选择 OpenAI Chat 格式和 `both` 时也得到 A 的 `/v1`。证据截至传输对象构造，原生 Replicate 忽略 `api_base` 的限制仍在。[Terminus-2 构造传输](https://github.com/harbor-framework/harbor/blob/3cb627394b95d3ae605f31e0d694edf508cf4b7b/src/harbor/agents/terminus_2/terminus_2.py#L464-L494) |

NeMo 自有工作流 YAML 的执行和凭证处理另有已知限制，目前列为不支持。上述结论仅适用于列出的实现与输入，自定义 Agent 可通过导入路径接入，需按该实现追到最终请求。[NeMo 评审记录](07a-claude-base-url.md)

</details>
