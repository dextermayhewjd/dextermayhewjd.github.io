# C07b · Claude Code 的 settings 能否覆盖 Trial 路由？

**本次支持范围**　用户可以省略 Claude settings，也可以只设置工具权限。这两种输入均已用真实客户端验证，请求到达 Dressage Gateway。模型端点和凭证由 Dressage 提供，settings 中应省略相应字段。

**讨论后的提交决策。** Bedrock、Vertex 的关闭值被旧预检当成启用，作为独立缺陷保留处理依据。新增 Foundry 预检暂缓，AWS 凭证继续沿用原策略。本轮 Terminus-2 路由修复只涉及模型请求的基础地址。用户在原生 settings 中另选端点、凭证或认证后端时，自动清理或改写 JSON 超出本轮支持范围。下文的 settings 覆盖实验证明了这条限制。

**为什么留这张卡？** 同一测试中，若在 settings 再填另一个地址，Claude 实际会向该地址发请求。因此这种独立路由超出本次支持范围。第③节保留请求对照，第④、⑤节记录曾尝试过的自动清理方案。[C07 支持边界](README.md)

## ① 上游约定 · Claude 同时收到启动环境和 settings 文件

Harbor 把 `agent.kwargs.config` 作为原生 settings。用户可以传内联 JSON 或本地 JSON 文件。Harbor 的 `ClaudeCode._upload_base_settings()` 把它上传到沙箱，再通过 `claude --settings` 交给客户端。

## ② 修前表现 · C07a 校验通过后，Claude 仍请求 settings 指定的地址

第一个 Trial 配置正常，第二个在 `settings.env.ANTHROPIC_BASE_URL` 填了另一地址。C07a 校验通过；修前回归在调用 Gateway 的 `acquire()` 时失败。评审还观察到 Harbor 把另一地址交给了 CLI。早期回归观察到启动配置。后续的本地 HTTP 对照在同一测试服务上核实了 Claude 实际使用的基础路径，见第③节。

## ③ 原因定位 · 原探测检查了启动环境，遗漏了单独上传的 JSON

`model_connection` 指向 Gateway，只能说明 Harbor 解析出的连接正确。Claude 随后还能从 settings 读取同名环境变量。这解释了普通 settings 与额外指定服务地址的 settings 为什么需要分别验收。

### Harbor 0.26 的执行顺序与实际请求（2026-11-23）

在 Dressage `73347a1` 上用测试 Job 和 Gateway 租约调用真实插件的 `on_job_start()`，再使用 Harbor 0.26.0 的 `AgentFactory` 和 `ClaudeCode.run()`。本地执行适配器落盘 Harbor 生成的 settings，并执行 Harbor 生成的启动命令。Claude Code 2.1.293 在仅有回环网络的 bwrap 环境里请求返回固定回答的 HTTP 服务。以下 A 和 B 是同一主机、同一端口上的两个基础路径 `/a` 和 `/b`。本次观测的是请求路径。

1. **Dressage 准备路由。** 正式入口 `_run_partition()` 创建 Job，等待 `plugin.on_job_start(job)` 返回，再进入 `job.run()`。插件在 Trial 的 Agent 配置副本上注入 Gateway 地址 A 和本次凭证。C07a 核对 Harbor 解析出的模型连接，此时即使 `kwargs.config` 里写了 B，这项检查仍可以通过。
2. **Harbor 构造 Claude Agent。** `AgentFactory` 创建 Agent 时，`_load_base_settings()` 取得内联 JSON，或读取用户给出的文件路径。解析结果保存在这个 Agent 的 `_base_settings` 里。文件输入的读取发生在构造阶段。[Agent 构造](https://github.com/harbor-framework/harbor/blob/3cb627394b95d3ae605f31e0d694edf508cf4b7b/src/harbor/agents/installed/claude_code.py#L321) · [读取与上传](https://github.com/harbor-framework/harbor/blob/3cb627394b95d3ae605f31e0d694edf508cf4b7b/src/harbor/agents/installed/claude_code.py#L542-L574)
3. **Harbor 启动 Claude。** `ClaudeCode.run()` 准备含 A 的启动环境。有原生配置时，Harbor 将本次 Agent 已读的 settings 上传到沙箱，再启动 `claude --settings <沙箱文件>`。如果已读内容里写了 B，进程环境传入 A，settings 文件同时传入 B。[命令与上传顺序](https://github.com/harbor-framework/harbor/blob/3cb627394b95d3ae605f31e0d694edf508cf4b7b/src/harbor/agents/installed/claude_code.py#L2163-L2201)
4. **Claude 发出模型请求。** 在上述版本和输入下，服务端的 HTTP 记录显示，省略 settings 或只配工具权限时，请求到 A。内联或文件 settings 显式填写 B 时，请求到 B。内联用例从注入到发请求都没有文件改动。

| 输入或操作 | 启动环境 | 上传的 settings 中的 URL | 实际模型请求 |
| --- | --- | --- | --- |
| 省略 settings | A | 无文件 | `POST /a/v1/messages` |
| settings 只含权限 | A | 无此字段 | `POST /a/v1/messages` |
| 内联 settings 填 A | A | A | `POST /a/v1/messages` |
| 内联 settings 填 B | A | B | `POST /b/v1/messages` |
| 文件起初填 B，Agent 构造后、上传前将源文件改成 A | A | B | `POST /b/v1/messages` |
| 为同一 Trial 配置重新构造 Agent，源文件此时为 A | A | A | `POST /a/v1/messages` |

内联冲突用例全程没有改文件，Claude 仍选择了 settings 中的 B。当时实验中的副本清理针对这一重复定义。文件用例还观察到同一 Agent 使用已读内容，重新构造 Agent 才读到修改后的内容。后续实验曾使用 Job 级私有副本复用先前检查过的输入。这里手动重建了 Agent，尚未触发 Harbor 队列重试；凭证字段的客户端优先级也需单独验收。

<details>
<summary>历史实验：自动清理 Claude settings 及其回归结果</summary>

## ④ 修复决策 · 由 Dressage 注入地址和凭证，在 Claude settings 副本里移除重复定义

**实施位置。** 沿用 C07a 的 `DressageHarborPlugin.on_job_start()` 和 `_inject_agent_routing()`。07b 只处理 Claude Code 的 `agent.kwargs.config`。URL 和凭证继续由 C07a 在 Trial 副本上绑定，Harbor 继续使用原有的 JSON 上传和 `--settings` 启动流程。

1. **绑定本次路由。** 在 `on_job_start()` 中取得 Gateway 租约，为每个 Trial 的 Agent 建立独立副本并分配凭证槽。`_inject_agent_routing()` 先绑定并核对生效的地址和当前凭证。此时 Claude 尚未启动。
2. **清理 settings 并判断告警。** 公共入口 `_prepare_trial_agent_routing()` 在写回 Trial 配置前处理副本。内联字典已随 Agent 深拷贝，文件输入在绑定前已读取一次。在副本的 `env` 中移除三个路由字段，保留其他变量和工具权限。先前已取得的实际地址用于比较，只忽略两边末尾的斜杠。凭证按字段是否出现决定告警。
3. **将处理后的配置交给 Harbor。** 内联输入交付处理后的字典。文件输入写入 Job 私有快照，将快照路径写入 Trial 的 Agent 副本。沿用 C07a 先准备全部副本、通过启动检查后统一写回 Job 的顺序。用户原字典和源文件保留原值。冲突只告警，Job 继续。
4. **启动、重试与清理。** Harbor 构造 Agent 时读取处理后的 settings。重新构造 Agent 时继续使用该 Job 中同一份处理后的内容，当前尝试的凭证由 Dressage 注入。Job 关闭或插件启动中途失败时清理本轮私有快照，启动失败后待执行配置仍可重新挂载。

| settings 中出现什么 | 处理与告警 |
| --- | --- |
| 三个字段都省略 | 照常启动，无需告警。 |
| URL 与本次 Gateway 一致 | 删除副本里的重复定义，无需告警。动态分配的地址在取得 Gateway 租约后比较。 |
| URL 与本次 Gateway 不同 | 删除副本里的地址，记录 warning，继续启动。 |
| 出现 API key、auth token 或两者同时出现 | 删除副本中出现的凭证字段，记录 warning，继续使用 Dressage 为该 Trial 注入的凭证。 |

同一 Trial 的冲突合并为一条 warning，只记录 Trial 标识和被忽略的字段名。告警不含原地址、凭证值或完整 settings。JSON 读取或解析失败、Gateway 申请失败等启动错误继续按原路径处理。

这样，旧 settings 里的路由值不会让整批 rollout 在启动时失败。Slime 中已分配的训练 GPU 仍可能等待样本；本次决策针对配置冲突导致整批样本无法生成的问题，GPU 等待时间尚未测量。

## ⑤ 回归验证 · 核对实际交给 Claude 的两份输入

**2026-11-23 修后验收。** 当时的实验工作树在 Harbor 0.26.0 上运行 `test_claude_settings_leave_trial_routing_to_dressage`。分别使用内联和文件输入，覆盖普通设置、同值 URL、不同 URL、单独 API key、单独 auth token、三项一起出现共 12 例。修前 1 例通过、11 例失败，修后 12 例通过。用例检查了其他设置及源文件的保留、文件快照清理、模拟凭证轮换后的 Agent 配置、每个 Trial 的告警次数，以及告警只含字段名。当时仅含 Claude 修复的套件为 187 项通过，8 项按标记排除。统一入口的最终套件为 193 项通过、8 项排除。[C07 统一流程与客户端验收](README.md)

**实际 HTTP 请求。** 使用第③节的本地服务和真实 Claude Code 2.1.293；给显式 URL 的 settings 同时加入两个合成凭证覆盖。六组输入（省略 settings、普通 settings、内联同址、内联异址、文件异址、修改源文件后重建 Agent）均实际访问 `POST /a/v1/messages`。服务端核对每次请求携带的认证值，六组均匹配对应 Trial 的凭证。修前相同的 URL 冲突会到 B。本次测试使用测试 Job 和本地租约，手动重建 Agent，未触发 Harbor 队列重试或运行 GPU 训练。

**已有证据。** 在 C07a 分支上，曾把 5 个 Claude Trial 放进同一个测试 Job，截取 Harbor 准备执行的命令环境和上传的 JSON。省略 settings 或只配权限时，URL 只出现一次。settings 显式填地址时出现两次，同值一次、异值两次（分别为内联和文件输入）。该实验验证到启动参数生成。下面两组用例是备份工作树对旧方案的验证，其中“冲突即拒绝”的断言需要随新决策替换。

| 用例 | 从哪里判断通过？ |
|---|---|
| 三个变量各设一次冲突，分别使用内联和文件输入（6 例） | 第二个 Trial 导致整 Job 提前拒绝，Gateway 尚未申请，已分配凭证为零。 |
| 工具权限和匹配的公布地址，分别使用内联和文件输入（2 例） | Harbor 准备上传的 JSON 保留原设置。校验后改动源文件不影响待上传内容；关闭 Job 后原文件仍在，私有副本已清理。 |

测试入口在 Dressage 的 `tests/integrations/harbor/test_execution.py`，分别是 `test_claude_settings_conflict_precedes_gateway_allocation` 和 `test_claude_uploads_checked_settings`。[Harbor 上传原生 settings](https://github.com/harbor-framework/harbor/blob/3cb627394b95d3ae605f31e0d694edf508cf4b7b/src/harbor/agents/installed/claude_code.py#L542-L574) · [返回 C07 总览](README.md)

</details>
