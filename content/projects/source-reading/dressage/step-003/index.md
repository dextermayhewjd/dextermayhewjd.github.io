---
title: "003 · 预热未命中后怎样准备 Paddock"
weight: 4
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 本步目标

**claim_prewarm 没有交回环境时，怎样更新本次执行身份，并取得负责初始化环境的 Paddock 对象？**

本步只走未命中分支，结束在调用 init 之前；已经读过的环境创建与 state 返回在 Step 004 回顾，不重复展开。

### 2. 入口与场景

编排入口：[generate:204–221](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L204)。先沿当前分支看 ID 更新，再主读 [get_paddock_from_env:165](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/runtime.py#L165)。

入口条件：handle is None；此前已有 sample、metadata、session_id、deterministic_session_id 和 env_args。本次 get_paddock_from_env 的 allow_whitebox_mode=False，未显式传 mode；白盒路径和所有自定义后端不作本轮通读。

| 本步区分 | 当前含义 |
| --- | --- |
| 更新后的 session_id | 接下来传给 init 及注册调用的会话身份；instance_id 并未因此重建 |
| Paddock 对象 | 实际创建或复用的 Python 实例，可以调用 init/register_agent 等方法；不是类名或配置草图，也不等于已经创建的沙箱 |
| init 的返回 state | 本步还未取得；下一步执行初始化后才返回 |

### 3. 上层位置与本步阅读

#### 3.1 沿用 generate 主线：标出 Step 003 的范围

直接沿用 [Step 000 的 3.2 骨架](/projects/source-reading/dressage/step-000/)，保持相同的主要调用和粒度，仅标出本步“未命中后的身份与对象准备”的位置。本步的 ID 更新与 Paddock 选择在 3.2 展开；结束位置是调用 init 之前。

```python
# Teaching skeleton: normal path, no prewarmed handle.
session_id = ensure_blackbox_session_id(...)       # task identity
instance_id = _instance_id(...)
env_args = paddock_env_args_from_metadata(...)
initialized = False
paddock = None
try:
    proxy_client = get_proxy_client()
    handle = await claim_prewarm(...)              # environment
    ...  # Step 003：预热未命中，更新 session_id
    paddock = get_paddock_from_env(...)            # Step 003：取得 Paddock 对象
    # End Step 003: initialization itself belongs to Step 004.
    state = await maybe_await(paddock.init(...))
    initialized = True

    await maybe_await(paddock.register_agent(...))  # registration
    await execute_blackbox_cmds_for_stage(...)     # before_agent
    register_session_context = getattr(proxy_client, "register_session_context", None)
    if callable(register_session_context):
        await maybe_await(register_session_context(...))

    call_payload = await maybe_await(paddock.call_agent(...))  # execution
    agent_response = agent_response_text(call_payload)

    await execute_blackbox_cmds_for_stage(...)     # after_agent
    await proxy_client.finalize_session(...)
    trajectory_payload = await proxy_client.read_trajectory(...)
    segments = trajectory_payload.get("data") or []
    result = multi_segment.expand_segments_to_samples(...)
    return result                                 # returned after finally
finally:
    if initialized and paddock is not None:
        schedule_terminate_paddock(...)            # cleanup scheduling
```

这是预热未命中的正常路径示意，不是完整实现。预热命中时会复用已有 paddock/state；模型请求发生在等待 call_agent 期间；finally 安排的回收可能晚于函数返回完成。

**阅读 3.2 前：预热记录从哪里来，什么时候需要重新初始化？**

1. **谁提前准备**：启用预热时，外层 rollout worker 通过 Scheduler 调用 PrewarmStore.start，提前安排 paddock.init；具体环境由 provider 创建或取得。
2. **Store 保存什么**：按 session_id 保存初始化 Task、Paddock 和环境参数。记录先建立，初始化可以仍在进行；它不是一张只存“已就绪环境”的表。
3. **generate 怎样接手**：使用同一会话 ID 调用 claim。有记录就等待已有 Task，成功后取得 handle，继续使用已有环境。
4. **回退怎样发生**：没有记录或初始化普通失败，claim 才返回 None；本步随后换用新 ID、取得 Paddock，再交给 init。旧预热的资源清理由对应生命周期流程负责。

| 领取时的情况 | 接下来做什么 |
| --- | --- |
| 有记录，初始化仍在进行 | 等待原 Task，不因为慢就另外创建 |
| 有记录，初始化已成功 | 取得 handle，继续注册 Agent |
| 无记录，或初始化发生普通异常 | 返回 None，进入 Step 003 的未命中分支 |

取消会传播异常，不属于上表的普通 miss。确定性 ID 加 -miss，普通 ID 则重新生成 UUID；**新 ID 用于区分尝试，-miss 本身不是清理指令，当前源码未发现按该后缀执行特殊清理的分支。**

整体位置见 [Step 000 的预热上游关系](/projects/source-reading/dressage/step-000/)；具体记录与等待见 [Step 002 的 claim 卡](/projects/source-reading/dressage/step-002/#card-prewarmstore-claim)。失败、清理与身份区分的详细说明见本步参考。

#### 3.2 本步内部顺序：更新身份，取得对象，接到 init

以下为未命中分支的节选，保留决定 ID 的实际判断，省略指标与日志。

```python
# Inside the handle-is-None branch:
previous_session_id = session_id                 # [1] renew attempt identity
if isinstance(deterministic_session_id, str):
    session_id = f"{previous_session_id}-miss"
    sample.session_id = session_id
else:
    sample.session_id = None
    session_id = ensure_blackbox_session_id(sample)
metadata["session_id"] = session_id

paddock = get_paddock_from_env(allow_whitebox_mode=False)  # [2] obtain Paddock
# [3] Stop here: the next call is paddock.init(...), already read in Step 004.
```

| 本步顺序 | 入口 | 读到哪里停 |
| --- | --- | --- |
| 1. 更新会话身份（已补片段） | [generate：未命中后更新 ID](#card-generate) | 区分确定性 ID 加 -miss 与清空后重新取得 ID，确认 sample/metadata 写回与后续实参一致 |
| 2. 取得操作对象（已展开） | [get_paddock_from_env](#card-get_paddock_from_env) | 看清已有对象复用、模式/自定义类选择及工厂返回；不把构造 Paddock 当成创建沙箱 |
| 2.1 下钻工厂（已展开） | [create_paddock_from_env](#card-create_paddock_from_env) | 自定义类优先；否则按 blackbox/whitebox 创建实例。返回第 2 项，继续缓存和返回，不展开各类全部方法 |
| 3. 准备下一次交接（已说明） | [generate:221–228](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L221) | 更新后的 session_id、env_type、env_args 将交给同一个 Paddock 的 init；停止于调用边界 |

**停止位置**：已经取得 Paddock 对象，能说清将哪些参数交给 init；不能在此声称已经得到运行环境或 state。

**下一阅读位置**：[Step 004：环境初始化](/projects/source-reading/dressage/step-004/)。这是原先已经读过的 Step 001，保留已有类卡、函数卡和收束状态，主要回顾这次交接。

{{< step-reading-panes stage="预热未命中，更新 session_id" tables="2" section="2" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-get_paddock_from_env"><code>get_paddock_from_env</code></summary>

[`dressage/rollout/generate/runtime.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/runtime.py#L165)

**使用场合**　generate 没领到预热 handle，更新会话 ID 后，需要取得一个可执行环境初始化与 Agent 操作的 Paddock 对象。

**具体内容**　优先返回缓存对象；没有缓存时读取配置、检查模式，再委托工厂创建并缓存对象。

**本场景的输入与输出**

**输入**：当前调用 allow_whitebox_mode=False，未传 mode（即 None）；假设 _PADDOCK 为空、未设置自定义类、采用 blackbox 模式，且 provider 与 Proxy 地址等必要配置有效。这是正常路径教学场景，未实际创建对象。

**输出**：工厂创建的 BlackboxAgentPaddock 实例，同时赋给模块变量 _PADDOCK。下次调用若该缓存仍存在，直接返回同一个对象。该函数不接收 session_id，也不在这里为当前会话创建沙箱。

**缓存从哪里来（同文件第 25–26 行）**

定义在函数外的模块顶部，首次加载模块时为空：

```python
_PADDOCK = None
_PADDOCK_BY_MODE: dict[tuple[str, str], Any] = {}
```

字典由下面完整函数的 `_PADDOCK_BY_MODE[cache_key] = paddock`（第 195 行）填入对象，具体变化见两次调用的例子。

**完整函数（补充中文阅读注释，执行代码不变）**

当前调用没有传 mode，因此参数 **mode=None**；读取配置后，局部变量 **paddock_mode="blackbox"**。两者用途不同：前者决定缓存分支，后者参与选择具体实现。

```python
def get_paddock_from_env(
    *, allow_whitebox_mode: bool, mode: str | None = None
) -> Any:
    global _PADDOCK
    # [1] 已有对象就直接复用；这一检查优先于后面的模式分支。
    if _PADDOCK is not None:
        return _PADDOCK

    # [2] 没有缓存时读取配置；通常未指定自定义类，模式为 blackbox。
    paddock_class_path = os.environ.get("DRESSAGE_PADDOCK_CLASS")
    paddock_mode = (
        mode or os.environ.get("DRESSAGE_PADDOCK_MODE") or "blackbox"
    ).strip().lower()
    # 当前调用不允许按普通 whitebox 配置创建对象。
    if not paddock_class_path and not allow_whitebox_mode and paddock_mode == "whitebox":
        raise ValueError(
            "blackbox_dispatch does not support whitebox mode; set "
            "DRESSAGE_PADDOCK_MODE=blackbox for this rollout hook, or use "
            "the Paddock API for whitebox tool execution"
        )

    from dressage.paddock import factory as paddock_factory

    # [3] 当前 generate 没传 mode，因此首次创建走这个分支。
    if mode is None:
        # 默认黑盒配置下，工厂创建 BlackboxAgentPaddock 实例并缓存。
        _PADDOCK = paddock_factory.create_paddock_from_env()
        paddock = _PADDOCK
    else:
        # 其他调用显式传 mode 时：按“自定义类路径 + 模式”分别缓存。
        # 当前 generate 不走这里；没有自定义类时，元组第一项是空字符串。
        cache_key = (paddock_class_path or "", paddock_mode)
        paddock = _PADDOCK_BY_MODE.get(cache_key)
        if paddock is None:
            paddock = paddock_factory.create_paddock_from_env(mode=paddock_mode)
            _PADDOCK_BY_MODE[cache_key] = paddock
    if paddock_class_path:
        logger.info("initialized paddock class override: %s", paddock_class_path)
    else:
        logger.info("initialized paddock from mode/provider env: %s", type(paddock).__name__)
    # [4] 返回操作对象；本次环境的 state 由后续 paddock.init 产生。
    return paddock
```

**当前默认路径与缓存**

1. **第一次调用，_PADDOCK 为空**：读取配置，因 mode=None 进入上面的 [3]；默认黑盒配置下创建 BlackboxAgentPaddock，并存入 _PADDOCK。
2. **后续调用，_PADDOCK 已有值**：直接从 [1] 返回同一个实例，不再反复创建 provider、客户端及管理字典。
3. **复用的是操作对象**：Paddock 可以按不同 trajectory_id 管理不同环境。复用它不表示不同任务共享同一个沙箱；这也不是 PrewarmStore 中预热环境的缓存。

**例子：显式 mode 的两次调用，字典里有什么**

这是补充场景，调用方式来自 whitebox_agent.py:210；主线 generate 未传 mode，不走这个分支。假设模块刚加载，_PADDOCK=None、_PADDOCK_BY_MODE={}，没有配置 DRESSAGE_PADDOCK_CLASS，其他构造条件有效，两次调用之间不改缓存或配置。

```python
# 第一次：空字典查不到，工厂创建对象并写入缓存。
paddock_1 = get_paddock_from_env(
    allow_whitebox_mode=True, mode="whitebox"
)

# 第二次：相同的键已经存在，直接返回缓存对象。
paddock_2 = get_paddock_from_env(
    allow_whitebox_mode=True, mode="whitebox"
)

paddock_2 is paddock_1  # True：是同一个实例。
```

下面用 paddock_1 表示第一次返回的 WhiteboxToolPaddock 实例。表中是符号化的状态示意，不是 Python 实际打印的对象文本。

| 时刻 | _PADDOCK_BY_MODE 的内容 | 返回什么 |
| --- | --- | --- |
| 调用前 | `{}` | 尚未调用 |
| 第一次调用后 | `{("", "whitebox"): paddock_1}` | 刚创建的 paddock_1 |
| 第二次调用后 | `{("", "whitebox"): paddock_1}` | 仍是 paddock_1，paddock_2 指向它 |

和完整函数对照：

1. **组成键（191 行）**：cache_key=(paddock_class_path or "", paddock_mode)，本例是 ("", "whitebox")。第一项是自定义类路径，未配置时为空字符串；第二项是模式。
2. **查找（192 行）**：第一次得到 None，第二次得到已有对象。
3. **创建并写入（194–195 行）**：只有第一次执行；字典是在这里填入对象的，不是在 Paddock.__init__ 中填入。

这一分支只写 _PADDOCK_BY_MODE，所以上例中的 _PADDOCK 一直为 None。显式传 "blackbox" 时会用另一键 ("", "blackbox")；不是按 session_id 缓存环境。以上为静态推导，没有实际运行工厂或创建环境。

**补充例子：blackbox 也可以显式指定**

继续上面的教学场景，_PADDOCK 仍为 None、没有自定义类，其他构造条件有效：

```python
paddock_black = get_paddock_from_env(
    allow_whitebox_mode=False, mode="blackbox"
)

_PADDOCK_BY_MODE[("", "blackbox")] is paddock_black  # True
```

这次创建 BlackboxAgentPaddock，并存入 ("", "blackbox")；前面 ("", "whitebox") 对应的对象仍保留。再调用相同 blackbox 参数就复用 paddock_black。此例是显式 mode 分支的静态示意；当前 generate 的真实调用没有传 mode，走 _PADDOCK 默认缓存路径。

**Claude Code / Codex 在哪一层选择？** 两者都可由 BlackboxAgentPaddock 对接，区别在后续注册参数：

| 配置 | 含义 |
| --- | --- |
| paddock_mode="blackbox" | 创建支持注册、调用 Agent 的 Paddock |
| blackbox_type="claude_code" | 注册时选择 ClaudeCodeAdapter |
| blackbox_type="codex" | 注册时选择 CodexAdapter |

若这里说 Anthropic 指 Claude Code，实际后端键是 claude_code；当前后端工厂没有名为 anthropic 的分支。blackbox_type 不进入此处的 cache_key，也不是在这里选择模型 API 协议。注册调用位于 generate:233 起，适配器选择见 blackbox_server/adapters/factory.py 的 create_adapter；本轮只定位层次，不展开注册实现。

**当前下钻**：create_paddock_from_env 已独立建卡。看清模式如何选类并返回实例，再回到本函数的缓存与 return；不自动展开所有类和 provider。

**paddock_mode 决定哪种交互方式**

| 模式 | 上层怎样使用 | 默认工厂创建什么 |
| --- | --- | --- |
| blackbox | 注册并调用一个 Agent，由 Agent 组织模型与工具交互 | BlackboxAgentPaddock |
| whitebox | 上层自己组织执行流程，通过 tool_call 逐次调用环境工具 | WhiteboxToolPaddock |

paddock_mode 不是训练/推理模式，也不是模型名称。它选择 Paddock 提供的交互接口；blackbox_type 则进一步选择黑盒里的 Agent 后端，如 claude_code、codex、opencode。blackbox 不表示无法记录轨迹，模型请求仍可以经过 Proxy。

当前 blackbox_dispatch 使用黑盒交互，注册 Agent 后再 call_agent；因此本次获取对象时传 allow_whitebox_mode=False。先理解黑盒路径即可，白盒只作区别，不新增另一条阅读主线。

**返回的 Paddock 究竟是什么**

当前黑盒实现是一个操作协调对象，把下面几项放在一起，向 generate 提供 init、register_agent、call_agent、terminate 等方法。

| 成员 | 负责什么 |
| --- | --- |
| _provider | 提供环境创建/取得、释放等能力；具体环境在调用 init 时取得 |
| _client | BlackboxServerClient，调用环境里统一的 BlackboxServer 接口，不是在这里选择 Anthropic/Codex 通信协议 |
| _proxy_public_url | 供后续注册使用的 Dressage Proxy 目标地址，要求沙箱可访问；不是每个沙箱自身的地址，也不是任意网络请求都必须使用的地址 |
| _leases、_states | 以 trajectory_id 保存该 Paddock 实例管理的环境记录与访问资料 |

Claude Code/Codex 等 Agent 后端由后续 register_agent 的 blackbox_type 参数指定，再交给 BlackboxServer 选择适配器。创建 BlackboxAgentPaddock 并不等于已经选择并启动某个具体 Agent。

paddock 是“怎么操作”的对象；state 是“这一次操作哪个环境”的资料。Paddock 协调操作，但模型请求不是每次都经由这个 Python 对象转发。缓存复用 Paddock 也不代表所有任务共用一个沙箱或绑定同一种 Agent。

</details>

<details>
<summary id="card-generate"><code>generate</code></summary>

[`dressage/rollout/generate/blackbox_dispatch.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L116)

**使用场合**　Slime 要为一份 sample 执行自定义生成时，通过配置加载这个函数。它接入的是一次黑盒 Agent 任务；Agent 内部可以有多轮模型与工具交互。

**具体内容**　根据 sample 的任务信息取得环境，注册并调用 Agent，从调用结果提取回答，再从 Proxy 收集训练轨迹，将轨迹分段转换成 Sample 列表交回 Slime。退出时安排环境回收；预热、失败和取消有各自分支。

**本场景的输入与输出**

沿用 scope 的正常路径：evaluation=False，没有领取到预热 handle，Agent 调用正常完成，Proxy 返回可转换的非空轨迹分段。provider 由配置选择，不假定一定创建 Kubernetes Pod。以下为静态源码说明，未运行任务，未取得实际 session ID、回答或 token 数值。

**输入**：

| 参数 | 本场景携带什么 | 在函数中交给哪里 |
| --- | --- | --- |
| sample | prompt、metadata，以及 index、label 等相关任务字段 | prompt 交给 Agent；metadata 提供环境与后端设置；原 sample 作为分段样本的模板 |
| args | 本次运行设置 | 用于准备 backend_options，并交给样本转换函数 |
| sampling_params | 采样参数字典 | 本函数显式读取 sampling_seed（如果提供），用于后端代理配置；其他字段不在这里逐项展开 |
| evaluation | 本场景为 False | True 会在主 try 之前抛出 ValueError；本函数不承接评估模式 |

**输出与状态变化**：

| 结果 | 本场景的内容 | 去向 |
| --- | --- | --- |
| 返回值 result | list[Sample]；转换函数按轨迹分段构造样本，携带 token、mask、logprob 及归属信息等训练材料 | 返回到 Slime 的自定义生成调用处，后续再进行评分、奖励处理与训练数据交接 |
| 输入 sample 的状态 | metadata 会被清理和更新；本次选定的预热未命中路径还会更新 session_id | 供当前执行、样本构造和失败追踪使用 |
| 环境生命周期 | 正常取得环境后，finally 安排后台终止或释放 | 安排完成时，远端资源可能尚未释放 |

**两条结果不能合并理解**：

1. call_payload → agent_response：Agent 给出的回答文本。
2. trajectory_payload → segments → result：Proxy 保存的轨迹经过转换后成为训练样本。

例如一次任务产生两段有效轨迹，转换入口可返回两个 Sample；它们仍属于同一条原始任务轨迹。这里的“两个”是说明返回形状的假设，不是一次运行结果，也不能直接当成两次独立答题。

**Step 003：预热未命中后，换用新初始化的会话标识（207–214）**

**为什么这里再处理 ID**：最初的 session_id 用来领取预热记录。handle 为 None 后，接下来会另行初始化环境；这段让后续初始化与先前的预热尝试使用不同的会话标识。任务本身没换，instance_id 不在这里修改。

本段输入是已有的 session_id、sample、metadata 和前面从 metadata 读取的 deterministic_session_id；只在 handle is None 的分支执行。连续源码如下，去掉外层缩进：

```python
previous_session_id = session_id
if isinstance(deterministic_session_id, str):
    session_id = f"{previous_session_id}-miss"
    sample.session_id = session_id
else:
    sample.session_id = None
    session_id = ensure_blackbox_session_id(sample)
metadata["session_id"] = session_id
```

1. **确定性 ID**：原会话标识后追加 -miss，并同步到 sample.session_id。例如原来为 "bbs-task7-retry-2"，现在为 "bbs-task7-retry-2-miss"。
2. **普通 ID**：先把 sample.session_id 清空，再调用 ensure_blackbox_session_id。因为没有确定性 ID 且旧属性已清空，函数才会生成新 UUID；不清空就会复用旧 ID。函数内部同时写回 sample.session_id。
3. **同步记录**：metadata["session_id"] 保存新值。此后局部变量、sample 属性与 metadata 中的会话标识一致，init、注册和轨迹操作继续使用新标识。

**离开本段**：接着取得 Paddock，将更新后的 session_id、metadata 中的 env_type 和已有 env_args 交给 paddock.init。get_paddock_from_env 只负责返回操作对象；实际初始化是随后单独调用的方法。

**预热没完成会不会误判 miss？** 不会仅因未完成就回退：记录在 start 时已经登记，claim 找到记录后等待已有 Task。新 ID 只区分真正回退后的新尝试，不代替旧环境清理。去重、正常调度顺序与晚到资源的处理边界见预热进行中与 miss 的区别。

这段不是重新寻找预热，也不是重新抽取题目。它只调整未命中后这次初始化所用的会话身份；命中预热时不会执行。

源码证据：blackbox_dispatch.py:207–228；已有测试 test_blackbox_dispatch_prewarm_miss_uses_new_session_id 与 test_blackbox_dispatch_uses_deterministic_retry_miss_and_sampling_seed 核对这两条路径。本轮只阅读测试断言，没有运行完整测试或环境。

**函数内部怎样完成这次处理**

下面六段对应同一个 generate 调用。本步展开第 1 段；第 2–6 段保留 Step 000 的整体背景并折叠。代码节选保持实际顺序，已有子函数链接本步卡片，片段不是独立运行入口。

**1. 本步：准备身份、环境参数与执行配置（126–180）**

这一段的产物是局部变量和更新后的 metadata，不是 generate 的最终返回值；整个函数仍在后面返回训练样本。本段不创建沙箱、不执行命令、不调用模型。

**1.1 身份与环境参数（126–152）**

先确保 sample.metadata 是字典，清除上一次的错误标记并初始化 execute_cmds 记录。下面连续摘录主要数据交接：

```python
deterministic_session_id = metadata.get("dressage_deterministic_session_id")
session_id = ensure_blackbox_session_id(sample)
instance_id = _instance_id(sample)
metadata["session_id"] = session_id
metadata["instance_id"] = instance_id
blackbox_type = normalize_blackbox_type(
    metadata.get("blackbox_type") or DEFAULT_BLACKBOX_TYPE
)

extra_env_args = None
if "blackbox_type" in metadata or blackbox_type != DEFAULT_BLACKBOX_TYPE:
    extra_env_args = {"blackbox_type": blackbox_type}
env_args = paddock_env_args_from_metadata(
    metadata,
    extra_env_args=extra_env_args,
)
```

1. 两个 ID 函数返回的值由 generate 写回 metadata。session_id 关联执行会话，instance_id 关联任务实例。
2. 规范化 blackbox_type。若任务显式提供类型或得到非默认类型，generate 将其装入 extra_env_args；这个条件属于调用者。
3. 环境参数函数从 metadata 筛选配置，并合入 extra_env_args，返回 env_args。下游环境初始化会使用它；预热命中时则采用 handle 中的参数。

| 子函数卡 | 返回后继续做什么 |
| --- | --- |
| ensure_blackbox_session_id、instance_id | 写回 metadata 的两个 ID 字段 |
| normalize_blackbox_type | 按条件准备 extra_env_args |
| paddock_env_args_from_metadata | 接住 env_args，继续准备局部状态 |

**1.2 局部状态初值（153–159）**

```python
paddock = None
state = None
initialized = False
proxy_client = None
context_owned = False
original_cancelled_error = None
agent_response = ""
```

1. paddock、state、proxy_client：尚未取得对应的操作对象、环境访问资料和客户端，先置为 None。
2. initialized、context_owned：分别记录环境初始化完成情况和本次调用是否承担 Proxy 会话上下文的清理责任，初始均为 False。
3. original_cancelled_error：留待记录取消异常。agent_response：留待保存 Agent 回答文本。

这里只给本次调用设初值，不创建对象。后续在实际赋值和清理处继续理解；当前不要求预先展开完整生命周期。

**1.3 准备命令计划与后端选项（160–168）**

```python
try:
    execute_cmd_schedule = parse_blackbox_execute_cmds(
        metadata.get("blackbox_execute_cmds")
    )
    backend_options = _backend_options_for_register(
        args=args,
        metadata=metadata,
        blackbox_type=blackbox_type,
    )
    ...  # The same try continues with sampling configuration below.
```

1. execute_cmd_schedule 接住按 before_agent、after_agent 分类的命令计划，后续交给执行 hook。
2. backend_options 接住按 Agent 类型与本次覆盖项合并的选项，下面的种子分支还可能补充它，随后传给 register_agent。

| 子函数卡 | 返回后继续做什么 |
| --- | --- |
| parse_blackbox_execute_cmds | 保存计划，继续准备后端选项 |
| _backend_options_for_register | 接住选项，进入下面的种子分支 |

**1.4 当前片段：补充采样配置（169–181）**

**进入前**：已有 sampling_params、metadata 和上一函数返回的 backend_options。本段处在上面的同一个 try 内；为便于阅读，下面统一去掉 try 内缩进，连续源码没有省略分支。

```python
sampling_seed = sampling_params.get("sampling_seed")
if sampling_seed is not None:
    metadata["rollout_sampling_seed"] = int(sampling_seed)
    if isinstance(backend_options, dict):
        backend_options = dict(backend_options)
        proxy_options = backend_options.get("proxy")
        if not isinstance(proxy_options, dict):
            proxy_options = {}
        backend_options["proxy"] = {
            **proxy_options,
            "sampling_mode": "force",
            "sampling_seed_base": int(sampling_seed),
        }
```

1. **取种子**：读取 sampling_params 中的 sampling_seed。没有值或值为 None 时，整段跳过；0 也会进入处理。
2. **记到任务记录**：有值就转为整数，写入 metadata["rollout_sampling_seed"]。这里没有设置 Python 全局随机种子。
3. **补后端配置**：只有 backend_options 为字典时才继续。复制外层字典，取出 proxy 子配置；它不是字典则按空字典处理。
4. **保留其他选项并覆盖种子字段**：新 proxy 字典先展开原选项，再写 sampling_mode="force" 和 sampling_seed_base。因此这两个同名字段采用本段设置的值。

**执行前后示例**（教学构造，backend_options 仅列出相关字段）：

```python
# Before
sampling_params = {"sampling_seed": 42}
metadata = {"instance_id": "task-7"}
backend_options = {"proxy": {"default_temperature": 0.7}}

# After
metadata = {"instance_id": "task-7", "rollout_sampling_seed": 42}
backend_options = {
    "proxy": {
        "default_temperature": 0.7,
        "sampling_mode": "force",
        "sampling_seed_base": 42,
    }
}
```

metadata 被原地更新；backend_options 局部变量指向新字典，其 proxy 也换成新字典。原后端选项字典及其原 proxy 字典不会被这段原地修改。若 backend_options 不是字典，仅记录 metadata，不注入 proxy 选项。

**这里的 proxy 是什么**：backend_options["proxy"] 是配置字典，不是 get_proxy_client 返回的客户端。它经 Agent 注册交给 BlackboxServer 一侧的模型请求代理，影响转发给推理服务的请求参数。

| 字段 | 当前只需理解的含义 |
| --- | --- |
| default_temperature | 请求缺少 temperature 时补入的默认温度；前面示例的 0.7 是教学取值，不是统一固定默认值。默认配置可从 args.rollout_temperature 取得，任务配置可以覆盖 |
| sampling_mode="force" | 对已配置的采样覆盖项，采用代理的设置，即使请求已经提供相应值；它不表示将所有参数都强制重设 |
| sampling_seed_base | 种子基数；该代理用基数加内部请求序号形成 seed，而不是让每条请求都使用相同 seed |

本片段明确设置 mode 和种子基数，没有设置 sampling_temperature。因此原请求已有温度时，default_temperature 并不会仅因 force 模式而覆盖它。这里是 rollout 内模型推理请求的采样控制，不是训练优化器参数。

字段语义静态核对：blackbox_server/proxy/rollout_llm_proxy.py:537–558、blackbox_server/core/models.py 的 ProxyOptions；本轮只核对配置用途，没有展开代理实现或执行推理。

**离开片段**：后面执行 get_proxy_client（Step 002）。带种子的 backend_options 稍后交给 paddock.register_agent；force 和 seed_base 的字段语义见上方，完整请求处理留待 Proxy 阅读。本段不会发起模型请求，也不保证整条 Agent 轨迹完全可复现。

本步只到上述准备阶段。下面保留完整任务的已有模型，供需要时回查。

</details>

<details>
<summary id="card-create_paddock_from_env"><code>create_paddock_from_env</code></summary>

[`dressage/paddock/factory.py`](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/factory.py#L23)

**使用场合**　get_paddock_from_env 没有取得缓存对象时，委托本函数创建一个 Paddock 实例。

**具体内容**　优先使用配置的自定义类；否则按 blackbox/whitebox 模式实例化对应类；未知模式抛异常。

**本场景的输入与输出**

**输入**：没有传 mode；假设未配置 DRESSAGE_PADDOCK_CLASS，DRESSAGE_PADDOCK_MODE 也未配置，其他对象构造所需配置有效。

**输出**：一个新建的 BlackboxAgentPaddock 对象。paddock_mode() 提供默认 "blackbox"；类调用会执行对象构造过程，但本函数没有调用异步的 init 方法，不返回 SandboxState。

**完整函数（增加中文注释，执行代码不变）**

```python
def create_paddock_from_env(*, mode: str | None = None) -> Paddock:
    """Create the configured paddock.

    ``DRESSAGE_PADDOCK_CLASS`` remains the explicit advanced override.  The
    default path is controlled by ``DRESSAGE_PADDOCK_MODE`` and
    ``DRESSAGE_SANDBOX_PROVIDER``.
    """

    # [1] 显式配置自定义类时，优先创建它。
    class_path = os.environ.get("DRESSAGE_PADDOCK_CLASS")
    if class_path:
        return load_object(class_path)()

    # [2] 否则取得模式：函数参数优先，其次环境配置，最后使用配置默认值。
    mode = (
        mode or os.environ.get("DRESSAGE_PADDOCK_MODE") or paddock_mode()
    ).strip().lower()
    # [3] 当前默认路径：黑盒 Agent 操作对象。
    if mode == "blackbox":
        from dressage.paddock.blackbox.paddock import BlackboxAgentPaddock

        return BlackboxAgentPaddock()
    # 另一种模式：白盒工具操作对象，本轮只辨认分支。
    if mode == "whitebox":
        from dressage.paddock.whitebox.paddock import WhiteboxToolPaddock

        return WhiteboxToolPaddock()
    # [4] 未识别的模式直接报错。
    expected = "|".join(sorted(_PUBLIC_MODES))
    raise ValueError(f"unsupported DRESSAGE_PADDOCK_MODE={mode!r}; expected {expected}")
```

**按顺序看选择过程**

1. **有自定义类配置**：load_object(class_path) 加载配置指向的对象，紧接着的 () 调用它；正常约定是配置 Paddock 类，返回其实例。这条路径优先，不再走下面的模式选择。
2. **没有自定义类**：读取 mode 参数，缺省时取环境配置或 paddock_mode() 的默认值，再去空白、转小写。这里 paddock_mode() 是配置模块中的函数。
3. **按模式创建**：blackbox 返回 BlackboxAgentPaddock()；whitebox 返回 WhiteboxToolPaddock()。这两行创建的是实例，不是返回类名字符串。
4. **返回外层**：get_paddock_from_env 将实例保存到缓存，再返回 generate；后者用这个对象调用 init。这个工厂本身没有 cache_key，也不保存缓存。

在无自定义类的正常默认路径中，可概括为：未传 mode → 默认 blackbox → 创建 BlackboxAgentPaddock → 返回外层缓存。本轮读到这里即可，不自动进入该类的全部方法。

</details>

{{< reading-card-navigation >}}
