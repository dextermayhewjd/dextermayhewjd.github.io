# 05 · 任务链路：一次黑盒任务怎样交回训练样本

> Slime 交入一份待执行的 `sample`。Dressage 准备环境并调用 Agent。Agent 执行期间，Proxy 记录模型交互；调用结束后，Dressage 取回答、读轨迹、构造训练样本，再把列表交回 Slime。

[本步范围](01-scope.md) · [步骤入口](README.md) · [函数记录](02-short-term-memory/overview.md) · [阅读过程](04-flow.md#generate-first-function-card)

## 1. 本步在任务中的位置

Slime 的 rollout 通过配置的生成入口调用 `blackbox_dispatch.generate`。本步跟随训练路径（`evaluation=False`），预热未命中，Agent 正常返回，Proxy 中有可用的轨迹分段。进入函数时已经有题目和运行参数，执行环境随后取得。

## 2. 程序怎样完成六段交接

圈号对应 Scope 3.2 的六段。行号均指向本步版本的 `blackbox_dispatch.py`。④ 下方的 HTTP 链路表示等待期间的跨进程活动。图中省略通用等待包装、日志与异常分支。

```text
blackbox_dispatch.generate(args, sample, sampling_params, …)          116
│
├─ ① ensure_blackbox_session_id(sample)；_instance_id(sample)         138–139
│  → session_id 标识本次会话；instance_id 标识任务实例
├─ paddock_env_args_from_metadata(...)                                149–152
│  → env_args：创建环境时传入的参数
│
├─ ② get_proxy_client()                                              182
│  → proxy_client：后面用它收尾会话、读取轨迹
├─ await claim_prewarm(session_id)                                    185
│  └─ 本次未命中：更新 session_id                                     207–213
│     ├─ get_paddock_from_env(...)                                    221
│     │  → paddock：用于准备环境和调用 Agent 的对象
│     └─ paddock.init(session_id, …, env_args)                        222–229
│        → state：注册和调用 Agent 时使用的环境状态
│
├─ ③ paddock.register_agent(state, …)                                 232–241
│  → 将 Agent 类型、会话身份与 Proxy 地址交入注册
├─ await execute_blackbox_cmds_for_stage(...)                         242–249
│  → 执行已配置的 before_agent 命令
├─ register_session_context(session_id)（客户端提供该接口时）          250–255
│  → 向 Proxy 登记本次会话
│
├─ ④ paddock.call_agent(...)                                          259–260
│  ├─ 等待期间：Agent → BlackboxServer 模型代理 → Dressage Proxy → SGLang
│  │  → 模型响应沿原路返回；Dressage Proxy 在交互期间记录轨迹
│  └─ 调用完成 → call_payload 回到 generate
├─ agent_response_text(call_payload)                                  285
│  → agent_response：本次 Agent 调用的回答文本
│
├─ ⑤ await execute_blackbox_cmds_for_stage(...)                       293–300
│  → 执行已配置的 after_agent 命令
├─ await proxy_client.finalize_session(...)                           301–304
│  → 完成本次 Proxy 会话的收尾
├─ await proxy_client.read_trajectory(...)                            305–309
│  → trajectory_payload：按 session_id 和 instance_id 读回已记录的轨迹
├─ trajectory_payload.get("data") or []                               322
│  → segments：交给样本转换的轨迹分段
├─ multi_segment.expand_segments_to_samples(...)                      324–331
│  → 原 sample、segments、agent_response 等输入 → result：训练样本列表
│
└─ ⑥ return result；交回调用方前进入 finally                          349 → 389
   └─ schedule_terminate_paddock(...)（环境已初始化时）                407–412
      → 安排后台回收；finally 结束后 Slime 收到 result，环境可稍后释放
```

图中的六段都可以回到同一张 [generate 函数卡](02-short-term-memory/functions/dressage/rollout/generate/blackbox_dispatch.py/generate.md) 核对。先看第 4 段如何接住回答，再看第 5 段如何从 Proxy 读回轨迹。

## 3. 回答和轨迹分别交给谁

| 材料 | 什么时候产生或取得 | 下一次交接 |
| --- | --- | --- |
| 回答文本 `agent_response` | ④ 的 Agent 调用完成后，从 `call_payload` 提取 | ⑤ 随原任务传给样本转换函数 |
| 轨迹分段 `segments` | ④ 的模型交互留下记录；⑤ 在会话收尾后用 `read_trajectory` 读回 | ⑤ 作为分段数据传给同一个转换函数 |
| 训练样本 `result` | ⑤ 由 `expand_segments_to_samples` 构造 | ⑥ 安排回收后，Slime 收到 `list[Sample]`，继续后续奖励和训练数据处理 |

## 4. 本步收束与下一次交接

读到能够从同一次 Agent 执行分别追出回答文本和 Proxy 轨迹，再指出二者在哪里汇入样本构造即可。预热如何启动、各环境后端怎样创建资源、轨迹如何切段以及 Slime 怎样更新权重，均留给对应专题。

沿原生 rollout 主线继续时，[Step 001 的 Scope](../step-001-task-identity-and-parameters/01-scope.md) 放大图中①，追踪输入任务怎样提供后续使用的身份和参数。

<details>
<summary>源码、形成依据与验证范围</summary>

本图按本步 Scope 和函数卡所用的 Dressage 提交 `3e3142f` 整理，依据为正常路径的静态调用与数据交接。行号指向 [blackbox_dispatch.generate](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L116-L412)。

</details>
