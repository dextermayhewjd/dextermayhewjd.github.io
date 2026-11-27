# C07c · Codex 活动 profile 会选择哪个 provider？

**本次支持范围**　用户选 Codex 和模型，Dressage 提供本次尝试的 Gateway 地址和凭证。省略原生路由配置的 Codex 已完成正式 CLI Trial。07a 中的文件快照供 Job 内重试复用同一份 TOML。

**讨论后的提交决策。** 本轮保留活动 profile 优先级的调查证据。用户主动用 profile 另选 provider 时，由 Job 作者移除独立路由配置。自动改写 profile 的实验保留在本卡，当前待提交的 Dressage 差异没有 Codex TOML 修改。

**为什么留这张卡？** 在接受旧式 profile 的 Codex 0.118.0 上，用户可通过活动 profile 另选 provider，这会改变客户端最终读取的连接。将该 provider 自动改回 Gateway 超出本次支持范围。第④、⑤节保留当时的实验及版本限制。[C07 支持边界](README.md)

## ① 上游约定 · Harbor 配置顶层 provider，Codex 读取活动 profile

Harbor 将 Gateway 地址写给顶层选中的原生 provider；找不到对应的原生条目时，它会配置内置 OpenAI provider。Codex 读取最终 TOML 时，当前活动 profile 的 `model_provider` 优先于顶层值。

## ② 修前表现 · 顶层选了 openai，活动 profile 却选了 alternate

配置里有 `profile = "prod"`，并在 `profiles.prod.model_provider` 写了 `alternate`。修前，插件通过校验并尝试申请 Gateway；Harbor 准备上传的 TOML 中仍保留活动 profile 的选择。该配置可以让客户端选择另一个 provider，实际模型请求去向未做 CLI 端到端实测。

## ③ 原因定位 · 原来的断言停在顶层连接，没有问哪个 profile 生效

`Codex._build_effective_config()` 给顶层 provider 配置 Gateway，也保留用户的 profiles。若只看 `model_connection` 或顶层地址，便会遗漏 Codex 对活动 profile 的最后一次选择。未启用的 profile 不参与这次选择。

<details>
<summary>历史实验：自动调整 Codex 活动 profile 及其回归结果</summary>

## ④ 修复决策 · 只比较活动 profile 与 Harbor 配置 Gateway 的 provider

活动 profile 省略 provider，或显式选中同一个 provider，可以继续启动。它选择另一个 provider 时，在 Trial 副本中移除活动 profile 的 `model_provider`，记录 warning，令 Codex 继承 Harbor 实际配置的顶层 provider。未启用的 provider、非活动 profile 和其他推理选项保留。文件输入复用公共入口的 Job 私有快照。

## ⑤ 回归验证 · 从待上传 TOML 找到生效的 provider 和密钥来源

备份工作树的提前拒绝方案用内联配置和本地 TOML 各跑 5 种组合。两种冲突方向均验证第一个合法 Trial 也未分配凭证；三个正常组合覆盖继承顶层、显式选择相同的 OpenAI provider 和相同的自定义 provider。成功用例核对最终 TOML 中选中的地址与 Harbor 为该 provider 提供的 Trial 凭证，并确认未启用的 profile 保留。文件用例同时覆盖校验后源文件发生变化。

测试入口是 Dressage 的 `tests/integrations/harbor/test_execution.py::test_codex_active_profile_uses_gateway_provider`。TOML 和凭证变量经过实测，客户端的选择顺序来自源码。[Harbor 合成最终 TOML](https://github.com/harbor-framework/harbor/blob/3cb627394b95d3ae605f31e0d694edf508cf4b7b/src/harbor/agents/installed/codex.py#L1987-L2011) · [Codex 选择活动 provider](https://github.com/openai/codex/blob/rust-v0.118.0/codex-rs/core/src/config/mod.rs#L2113-L2125) · [返回 C07 总览](README.md)

**统一入口修后实测。** Codex 0.118.0 加载旧式活动 profile 的文件格式时，在本地服务实际访问 `/a/v1/responses`，认证值与当前 Trial 一致。Dressage Dockerfile 固定的 0.142.5 已拒绝旧式 `profile = "prod"`；用该版本可接受的顶层自定义 provider 也访问了正确的 Responses 路径，并用上 Trial 凭证。两种客户端输入和源码版本分别保留。[公共流程与验收](README.md)

</details>
