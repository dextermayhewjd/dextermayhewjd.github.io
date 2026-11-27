# C08 · 让默认训练请求的 seed 落在 Proxy 接受的范围内

**本笔决策**　Dressage Gateway 先算「本次尝试的基值 + 生成请求序号」。结果在有符号 64 位范围内就原样传给 Proxy，只有越界时才回绕。每条路由的第一笔生成使用序号 `0`，后续生成依次递增。

本地分支 `compat/harbor-0.26` 已提交 C08，提交号为 `06d4c24`。修前版本为 `e0a2a04`，原版 Dressage 对照为 `3e3142f`，Harbor 为 `0.26.0`。提交前已通过合法 seed 的定向复评和默认训练配置的重试验收。

## ① 上游约定 · 默认训练配置由 Dressage 给每个模型请求填 seed

C07 跟的是 Agent 把请求发到哪个地址。C08 从这笔请求抵达 Gateway 后接着看。随仓 `training-bwrap.yaml` 选择 `mode: force` 和 `seed_policy: per_attempt_request`。插件为一次物理尝试算一个基值，Gateway 加上这条路由的请求序号，把结果作为采样用的整数 `seed` 发给 Proxy。Proxy 接受有符号 64 位整数，再把它作为 `sampling_seed` 交给推理后端。[随仓训练配置](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/examples/harbor/dressage_profiles/training-bwrap.yaml#L63-L67) · [Proxy 的参数约定](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L522-L530)

## ② 修前表现 · 同一份训练配置，换一次尝试就可能在生成前收到 HTTP 400

先前从 Slime rollout 入口运行随仓 seed 策略，两次物理尝试都在模型生成前收到 HTTP 400。先固定 Harbor `0.26.0`，分别在 Dressage `3e3142f` 和 `e0a2a04` 上调用路由生成、请求改写和 Proxy 校验函数。固定 `instance_id=readiness-task` 和请求序号 `1`（路由从 `0` 计数），只换物理 `trial_id`。[训练入口实测](../validation.md#entrypoint-experiments)

| 固定 trial ID | Gateway 写入的 `seed` | 两份工作树中 Proxy 的实际结果 |
| --- | ---: | --- |
| `00000000-0000-4000-8000-000000000000` | `1597775339045622846` | 接受，得到同值的 `sampling_seed` |
| `00000000-0000-4000-8000-000000000005` | `9719496736507004718` | 拒绝，抛出 `ValueError: seed must be a signed 64-bit integer` |

**第一笔模型请求就会失败吗？** 把同一条路由的请求序号设为 `0`。对于末尾为 `005` 的 trial，Gateway 此时已经写入 `9719496736507004717`。将改写后的请求 POST 到各版本进程内 Proxy 的 `/v1/chat/completions`，用仓库测试替身记录推理后端收到几次生成调用。

| Dressage / Harbor | Proxy 响应 | 测试推理后端的实际观察 |
| --- | --- | --- |
| `8fbc5a8` / `0.18.0`（Proxy 增加 seed 校验前） | HTTP 200 | 生成 1 次，收到的采样参数中没有 `sampling_seed` |
| `3e3142f` / `0.18.0`（升级基线） | HTTP 400 | 生成 0 次，Proxy 返回 `seed must be a signed 64-bit integer` |
| `e0a2a04` / `0.26.0`（C08 修前） | HTTP 400 | 生成 0 次，Proxy 返回相同错误 |

用末尾为 `000` 的 trial 做对照。首个请求的 seed 为 `1597775339045622845`。升级基线和当前分支都返回 HTTP 200，后端各收到一次生成调用，`sampling_seed` 与请求值相同。

## ③ 原因定位 · 基值可能已经过大，合法的基值加上序号也可能越界

跟着表中末尾为 `005` 的请求走两步。

1. 插件的 `_make_route_spec()` 对实例 ID 和 trial ID 计算哈希，把前 8 个字节读为**无符号**整数。哈希这 64 位的最高位为 1 时，基值就已经大于 Proxy 接受的上限 `9223372036854775807`。本例的基值 `9719496736507004717` 就落在这个区间。[基值的生成位置](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/plugin.py#L935-L938)
2. Gateway 的 `_rewrite_payload()` 把基值加上请求序号 `1`，直接写入 `payload["seed"]`。于是 Proxy 看到的就是表中的 `9719496736507004718`。[Gateway 写入最终值的位置](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/integrations/harbor/gateway.py#L1095-L1100)

另做了一次边界实验。把路由基值手动设成合法上限，再加序号 `1`，Gateway 写出 `9223372036854775808`，两份工作树的 Proxy 都拒绝了它。这解释了为什么修复应落在 Gateway 相加之后。

**为什么早期版本能跑？** Dressage 在 `0382bc2` 加入 Harbor 集成时就按上述方式生成基值。早期 Proxy 组装采样参数时会跳过请求里的 seed。直到 `da6797a`，Proxy 才开始读取、校验并转发它。升级基线已包含这项校验，这轮随仓训练实验又恰好生成了两个超出上限的基值。[最初的基值生成](https://github.com/Accio-Lab/Dressage/blob/0382bc27a45723b157aa4a2847a5184f72e24760/dressage/integrations/harbor/plugin.py#L935-L938) · [早期 Proxy 的采样参数](https://github.com/Accio-Lab/Dressage/blob/8fbc5a8399be247d703eceee29d6d1fa328235bc/dressage/proxy/server.py#L438-L465) · [加入 seed 校验的提交](https://github.com/Accio-Lab/Dressage/blob/da6797a4e3f4f2f29a2e3676ed6eeceff6555669/dressage/proxy/server.py#L523-L530)

## ④ 修复决策 · Gateway 只对越界的最终 seed 取余

在 `_rewrite_payload()` 的 seed 生成分支中，先把请求序号加到基值上，再按 Proxy 的范围判断。

```diff
-            payload["seed"] = spec.sampling_seed_base + request_sequence
+            seed = spec.sampling_seed_base + request_sequence
+            if not -(2**63) <= seed < 2**63:
+                seed %= 2**63
+            payload["seed"] = seed
```

例如，手动注册路由时给出基值 `-1`，第一笔生成就传 `-1`。表中原先合法的正值仍是 `1597775339045622846`，越界的值会得到 `496124699652228910`，「上限加一」会回到 `0`。

对有基值的 `fill_missing` 路由，Agent 显式给出的合法 seed 在三种协议中都能传到 Proxy。另有一项既有限制：只配置 `sampling.mode=fill_missing` 时，策略默认为 `agent`，路由没有基值。此时显式传入 `-7`，Chat Completions 保留该值，Anthropic Messages 和 OpenAI Responses 的转换会省略该字段。修前提交 `e0a2a04` 和本地修复上的实测结果相同。

**为什么还要改协议转发？** 真实请求接着进入 `RolloutLLMProxy`。它在 `force` 模式下也会用基值和自己的计数器生成 seed。只改 Gateway 的请求体时，三种协议在最终接收端都重现了「上限加一」。因此对于由 Gateway 生成 seed 的路由，默认转发器只接收已算好的值。Chat Completions 直接转发。Anthropic Messages 和 OpenAI Responses 会重新构造 Chat 请求，Dressage 的 `GatewaySeedProxy` 在这两处转换时复制已有的 `seed` 字段。两种转换沿用已安装的 `dressage-blackbox-server==1.1.0`。[转发器计算 seed 的位置](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/proxy/rollout_llm_proxy.py#L536-L552)

## ⑤ 回归验证 · 先验 Proxy 收到的参数，再验默认训练配置能交回样本

已有 Proxy 测试把指定的 seed 直接 POST 到 `/v1/chat/completions`，验证合法边界会交给推理后端、非法值会得到 HTTP 400。C08 的回归需要从插件生成路由开始，才能测到 Gateway 实际写入的数值。[已有 Proxy 边界测试](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/tests/test_proxy.py#L57-L92)

- [x] **定向回归。** 两个固定 ID 和「上限加一」在修前 1 过 2 败，修后 3 项通过。只修 Gateway 时，三种协议的真实转发用例都在接收端失败。补上转发之后，三个接收端用例都依次收到上限值和 `0`。
- [x] **P2 · 查询模型列表后的第一笔生成。** 在 `force` 模式下固定基值为 `100`，开启 `security.allow_model_listing`。修前直接生成两次得到 `[100, 101]`，先查一次 `GET /v1/models` 则得到 `[101, 102]`。修后 Gateway 只在三个生成端点推进序号，两组实测均为 `[100, 101]`，列表查询返回 HTTP 200。
- [x] **P2 · 保留合法的负 seed。** 原草稿对所有结果取余，`-1` 变成上限，有符号 64 位下限变成 `0`。改成先相加、只对越界结果取余后，五个边界用例从 2 过 3 败变为全部通过。定向复评将三种协议实际转发的请求交给 `_build_sampling_params()`。三条路径的 `sampling_seed` 均保留 `-1`、有符号 64 位上下限以及有基值的 `fill_missing` 请求显式提供的 `-7`。上限加一得到 `0`，下限减一再加一得到下限。此次复评止于 Proxy 构建采样参数。Harbor 集成套件 189 项通过，8 项按默认标记排除。
- [x] **训练入口验收。** 在 `e0a2a04` 加本地 C08 改动上运行 Slime `call_rollout_fn`，保留随仓 `per_attempt_request`。首次尝试被标为 superseded，Harbor 重试一次。第二次的原始基值为 `13534852268837150563`，测试推理端实际收到 `4311480231982374755`。Harbor JobResult、verifier 奖励 `1`、Dressage manifest 和 Slime 的唯一 Sample 都指向第二次尝试 `f5ddb6e1-fc99-4363-9ae7-1af6eb484ffb`。样本中的 4 个训练 token 与第二次轨迹逐项相同。推理后端和 tokenizer 使用本地测试实现。

## 证据索引

已从本地改动构建 Dressage wheel，搭配安装版 `dressage-blackbox-server==1.1.0` 验证有基值的路由在三种协议下都能强制设置 seed、补齐缺省 seed 和保留显式 seed，9 组通过。原有 Proxy 的 6 个有符号整数边界用例也通过。全仓 pytest 在收集阶段遇到两处阻塞，`test_mopd_metrics.py` 缺少 `megatron`，`test_reward_registry.py` 导入的 `get_reward_context` 在当前基线不存在。

两次 HTTP 400 和改用 Agent seed 后的重试结果保存在[Slime 入口实验](../validation.md#entrypoint-experiments)。修后提交号、默认策略的运行结果和最终 trial ID 登记在[本地 bwrap 收尾验收](../validation.md#local-bwrap-closeout)。
