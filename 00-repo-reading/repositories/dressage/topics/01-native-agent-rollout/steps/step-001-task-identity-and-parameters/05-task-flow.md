# 05 · 任务链路：从一份 sample 准备会话身份与运行参数

> Slime 交入任务后，`blackbox_dispatch.generate` 先确定会话和任务实例的身份，再准备环境、命令和注册参数。这些值留在当前调用中，供后面的环境领取、Agent 注册与执行使用。

[本步范围](01-scope.md) · [函数记录](02-short-term-memory/overview.md) · [阅读过程](04-flow.md)

## 1. 本步在任务中的位置

这是 Step 000 执行图中的任务准备阶段。本步沿训练路径进入 `generate`，读到获取 Proxy 客户端之前。此时只有任务数据和配置，执行环境尚待取得。

## 2. 调用与数据交接

下列行号是调用在 `blackbox_dispatch.py` 中的位置。圈号沿用 Scope 3.2 的六个阅读位置。

```text
blackbox_dispatch.generate(args, sample, sampling_params, …)          116
├─ 准备 sample.metadata，清除旧错误字段，初始化命令记录               126–137
├─ ① ensure_blackbox_session_id(sample)                              138
│  → 按会话身份规则复用或生成 ID，写回 sample.session_id
├─ ② _instance_id(sample)                                            139
│  → 优先取 metadata 中的实例 ID，其次取 group_index，否则生成 UUID
├─ ③ 把两个返回值写入 metadata                                       140–141
│  → session_id 用于匹配会话，instance_id 标识任务实例
├─ ④ normalize_blackbox_type(...)                                    142–144
│  → 得到本次 Agent 类型；显式指定类型或使用非默认类型时准备覆盖参数
├─ paddock_env_args_from_metadata(metadata, …)                        146–152
│  → 从 metadata 选取环境字段，再合入覆盖参数，得到 env_args
├─ ⑤ 设置局部状态初值                                               153–159
│  → paddock、state、proxy_client 尚为空；initialized、context_owned 为 False
└─ ⑥ 进入 try，准备后续调用的配置
   ├─ parse_blackbox_execute_cmds(...)                                161–163
   │  → execute_cmd_schedule：供后续执行阶段读取的命令计划
   ├─ _backend_options_for_register(...)                              164–168
   │  → backend_options：随后传给 Agent 注册的后端选项
   └─ sampling_params 提供 sampling_seed 时                           169–181
      → 在 metadata 记录种子；若后端选项为字典，复制并设置 Proxy 的采样参数
```

## 3. 准备好的材料交给谁

| 材料 | 下游用途 |
| --- | --- |
| 会话 ID、实例 ID | 下一段用会话 ID 尝试领取预热环境；注册时使用两个身份。当前会话 ID 在预热未命中分支还可能更新。 |
| 环境参数、后端选项 | 未命中时将环境参数交给 Paddock 初始化；随后注册 Agent 时传入后端选项。 |
| 命令计划 | 在 Agent 执行前后按对应阶段消费。这里解析计划，命令在后续阶段执行。 |

## 4. 本步收束与下一次交接

这些准备动作没有单独的返回值交给 Slime。第 182 行仍在同一次 `generate` 调用里，接下来才获取 Proxy 客户端并尝试领取环境。下一段见 [Step 002 Scope](../step-002-proxy-client-and-prewarm-claim/01-scope.md)。

<details>
<summary>源码、形成依据与验证范围</summary>

本图按 Dressage 提交 `3e3142f` 的 [generate 调用处](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L126-L182) 和本步已有函数卡静态整理。`_instance_id` 是调用处对 `instance_id` 的别名。

</details>
