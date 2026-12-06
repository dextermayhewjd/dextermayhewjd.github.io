# 后训练框架的轨迹管理 · 从模型请求到训练样本

[专题导航](README.md) · [Slime 实现](reports/slime.md) · [Dressage 实现](reports/dressage.md)

```text
├─ 1. 全程总览
│  ├─ 1.1 Slime · 两次请求和样本交付
│  └─ 1.2 Dressage · 两次请求和样本交付
└─ 2. 局部放大
   ├─ 2.1 放大 A、B · 第一轮谁转发，谁记录结果？
   │  ├─ Slime 首轮泳道
   │  ├─ Dressage 首轮泳道
   │  └─ 共同方案与实现差异 · 请求适配、生成采集、历史查找
   ├─ 2.2 放大 C · 第二轮如何接回第一轮？
   │  ├─ Slime 续接泳道
   │  ├─ Dressage 续接泳道
   │  └─ 换成摘要 · 两个框架各自怎样分段
   └─ 2.3 放大 D · 两轮怎样成为一份训练样本？
      ├─ Slime 导出泳道
      ├─ Dressage 导出泳道
      ├─ 样本结果 · 哪些 token 参与训练
      ├─ 补充 · 共享前缀、交错请求和分段奖励
      └─ 源码版本与测试用例
```

同一个 Claude CLI 发两次请求。模型先生成工具调用 `call`，CLI 执行工具得到 `4`，随后模型生成 `done`。图中时间向下，实线表示 HTTP，点线表示进程内调用或读写，`●` 表示泳道内的动作。两边均画普通 JSON 成功路径，Dressage 采用 TITO 模式。

## 1. 全程总览

<details class="trajectory-group" open>
<summary>展开 / 收起本组内容</summary>

<a id="slime-overview"></a>

### 1.1 Slime · 两次请求和样本交付

<details class="trajectory-section" open>
<summary>展开 / 收起本章内容</summary>

Claude CLI 的 `ANTHROPIC_BASE_URL` 指向 rollout 侧的 `AnthropicAdapter`。在 **B** 的两行里，同一份 `call` 被挂进 Manager 的树，也被 Adapter 留作下一轮的前缀。[本地 Step 009](../../../../repositories/slime/topics/01-coding-agent-rl/steps/step-009-adapter-request-entry/README.md) · [CLI 环境][slime-cli] · [Adapter 启动][slime-endpoint]

```text
   Claude CLI       AnthropicAdapter        SGLang Router    TrajectoryManager      rollout  | 注释
        ● base URL          │                     │                  │                 │     | Slime Harness 启动 Claude CLI，给它 Adapter 地址和 sid
A       │─── /v1/messages ──▶                     │                  │                 │     | 第一轮输入 P，发给 Harness 配置的地址
        │                   │───── /generate ─────▶                  │                 │     | Adapter 转换消息，编码 P，发送 input_ids
        │                   ◀─── IDs + logprobs ──│                  │                 │     | 模型生成 call，Adapter 构造 JSON 回复
B       │                   │·············· record_turn ·············▶                 │     | 写入 TurnRecord #1，挂在本会话的 call 节点
        │                   ● prompt_prefixes     │                  │                 │     | Adapter 缓存 [P, call]、tools 和第一轮 token
        ◀─────── call ──────│                     │                  │                 │     | aiohttp 返回 Anthropic 回复
        ● tool → 4          │                     │                  │                 │     | CLI 执行工具，得到 4

C       │─── /v1/messages ──▶                     │                  │                 │     | 第二轮输入 [P, call, 4]，沿用 sid
        │                   ● _session_prompt_ids │                  │                 │     | 查 Adapter 前缀缓存，复用第一轮真实 token
        │                   │───── /generate ─────▶                  │                 │     | 发送第二轮 input_ids
        │                   ◀─── IDs + logprobs ──│                  │                 │     | 模型生成 done，Adapter 构造 JSON 回复
        │                   │·············· record_turn ·············▶                 │     | 沿消息树找到 call，挂上工具结果 4 和 TurnRecord #2
        │                   ● prompt_prefixes     │                  │                 │     | 更新前缀缓存
        ◀─────── done ──────│                     │                  │                 │     | CLI 收到第二轮回复，本次任务结束

D       │                   ◀····················· finish_session ·····················│     | rollout 交入 sid、base_sample 和任务奖励
        │                   │············ get_trajectory ············▶                 │     | Manager 沿树叶检查 token 连续性，构造样本
        │                   ◀············· list[Sample] ·············│                 │     | Manager 填 reward，消费这棵会话树
        │                   │······················ list[Sample] ······················▶     | Adapter 补出 response 文本，rollout 拿到一份 Sample
```

</details>

<a id="dressage-overview"></a>

### 1.2 Dressage · 两次请求和样本交付

<details class="trajectory-section" open>
<summary>展开 / 收起本章内容</summary>

Dressage 把 CLI 的 `ANTHROPIC_BASE_URL` 设为容器内的回环地址，第一跳交给 `RolloutLLMProxy`。沿 **B、C、D** 看箭头终点，前两处读写外部 Proxy 管理的活动会话，收尾才把段交给 `TrajectoryStore`。图中 SGLang 合并表示 Router 和推理 worker。Dressage 配有指定的 `worker_url` 时可以向该 worker 发送生成请求。[本地 Step 006](../../../../repositories/dressage/topics/01-native-agent-rollout/steps/step-006-agent-execution/01-scope.md#model-request-route) · [CLI 回环地址][dressage-cli] · [SGLang HTTP 客户端][dressage-http]

```text
   Claude CLI     RolloutLLMProxy   Dressage Proxy     SGLang    SessionManager  TrajectoryStore  rollout  | 注释
        ● base URL       │                 │              │             │               │            │     | Dressage 先启动本地代理，再给 Claude CLI 它的回环地址
A       │─ /v1/messages ─▶                 │              │             │               │            │     | 第一轮输入 P，发给容器内的回环地址
        │                │── OpenAI chat ──▶              │             │               │            │     | 转成 POST /v1/chat/completions，附会话标识
        │                │                 │···· session.prefix_tree ···▶               │            │     | Proxy 执行 _select_route，首轮无历史，创建 lineage
        │                │                 │── /generate ─▶             │               │            │     | Proxy 编码 P，发送 input_ids
        │                │                 ◀─ IDs + logp ─│             │               │            │     | 模型生成 call，并返回逐 token 的 logprob
B       │                │                 │········ record_step ·······▶               │            │     | 写入 StepRecord #1，索引它的 [P, call] 快照
        │                ◀── OpenAI reply ─│              │             │               │            │     | 外部 Proxy 返回 Chat Completions 回复
        ◀───── call ─────│                 │              │             │               │            │     | 本地代理转回 Anthropic 回复
        ● tool → 4       │                 │              │             │               │            │     | CLI 执行工具，得到 4

C       │─ /v1/messages ─▶                 │              │             │               │            │     | 第二轮输入 [P, call, 4]，沿用会话
        │                │── OpenAI chat ──▶              │             │               │            │     | 本地代理转发第二轮
        │                │                 │···· session.prefix_tree ···▶               │            │     | Proxy 执行 _select_route，用前缀查索引，选中 step #1
        │                │                 ●              │             │               │            │     | _build_prompt_tokens 复用该分支的 token，合入新后缀
        │                │                 │── /generate ─▶             │               │            │     | 发送第二轮 input_ids
        │                │                 ◀─ IDs + logp ─│             │               │            │     | 模型生成 done
        │                │                 │········ record_step ·······▶               │            │     | 沿第一轮的 lineage 写入 StepRecord #2
        │                ◀── OpenAI reply ─│              │             │               │            │     | 外部 Proxy 返回第二轮回复
        ◀───── done ─────│                 │              │             │               │            │     | CLI 收到 Anthropic 回复，本次任务结束

D       │                │                 ◀──────────────────── finalize_session ───────────────────│     | rollout 要求外部 Proxy 收尾
        │                │                 ◀······· session.steps ······│               │            │     | Proxy 读取会话内的步骤，按 lineage 和边界组段
        │                │                 │················ write_many ················▶            │     | 成批发布轨迹段
        │                │                 │─────────────────────── finalized ───────────────────────▶     | 发布完成，rollout 收到收尾确认
        │                │                 ◀──────────────────── read_trajectory ────────────────────│     | rollout 按轨迹、实例取段，drain=True
        │                │                 │·············· pop_trajectory ··············▶            │     | 按标识取出段并移除
        │                │                 ◀················· segments ·················│            │     | Store 把已发布的段交给 Proxy
        │                │                 │──────────────────────── segments ───────────────────────▶     | rollout 收到本例的一段训练轨迹
        │                │                 │              │             │               │            ●     | expand_segments_to_samples 得到一份 Sample
```

</details>

</details>

## 2. 局部放大

<details class="trajectory-group" open>
<summary>展开 / 收起本组内容</summary>

<a id="local-questions"></a>
<a id="model-request-path"></a>
<a id="record-first-turn"></a>

### 2.1 放大 A、B · 第一轮谁转发，谁记录结果？

只跟第一轮 `P → call`。读两张泳道时，先看 `P` 怎样送进模型，再看生成 `call` 后返回了什么、保存了什么。图后对照两边的实现，并接到第二轮如何找回这条记录。

**Slime · Adapter 转发，TrajectoryManager 记下这一轮**

沙箱中的 Claude CLI 回连 rollout 侧的 `AnthropicAdapter`。[服务启动][slime-endpoint] · [CLI 的服务地址][slime-cli]

```text
   Claude CLI       AnthropicAdapter        SGLang Router    TrajectoryManager      | 注释
A       │─── /v1/messages ──▶                     │                  │              | 第一轮输入 P，发给 Harness 配置的地址
        │                   │───── /generate ─────▶                  │              | Adapter 转换消息，编码 P，发送 input_ids
        │                   ◀─── IDs + logprobs ──│                  │              | 模型生成 call，Adapter 构造 JSON 回复
B       │                   │·············· record_turn ·············▶              | 写入 TurnRecord #1，挂在本会话的 call 节点
        │                   ● prompt_prefixes     │                  │              | Adapter 缓存 [P, call]、tools 和第一轮 token
        ◀─────── call ──────│                     │                  │              | aiohttp 返回 Anthropic 回复
```


**Dressage · 两层 Proxy 转发，SessionManager 记下这一步**

Claude CLI 请求容器内 `127.0.0.1` 上的 `RolloutLLMProxy`。它的上游是外部 Dressage Proxy。[本地 HTTP 服务启动][dressage-local-service] · [CLI 的回环地址][dressage-cli]

```text
   Claude CLI     RolloutLLMProxy   Dressage Proxy     SGLang    SessionManager  | 注释
A       │─ /v1/messages ─▶                 │              │             │        | 第一轮输入 P，发给容器内的回环地址
        │                │── OpenAI chat ──▶              │             │        | 转成 POST /v1/chat/completions，附会话标识
        │                │                 │···· session.prefix_tree ···▶        | Proxy 执行 _select_route，首轮无历史，创建 lineage
        │                │                 │── /generate ─▶             │        | Proxy 编码 P，发送 input_ids
        │                │                 ◀─ IDs + logp ─│             │        | 模型生成 call，并返回逐 token 的 logprob
B       │                │                 │········ record_step ·······▶        | 写入 StepRecord #1，索引它的 [P, call] 快照
        │                ◀── OpenAI reply ─│              │             │        | 外部 Proxy 返回 Chat Completions 回复
        ◀───── call ─────│                 │              │             │        | 本地代理转回 Anthropic 回复
```

<a id="first-turn-design"></a>

**2.1 · 第一轮 P → call（只列本轮相关字段）**

<details open>
<summary>A · 请求适配</summary>

```text
  共同做法　CLI 发 Anthropic Messages，两边最终都用 input_ids 请求 SGLang。
  ▾ 实现差异 · 消息在哪里变成 token？
    Slime
      Claude CLI → AnthropicAdapter → SGLang Router
      Adapter 在进程内把 messages + tools 编成 input_ids，直接发 /generate。
    Dressage
      Claude CLI → RolloutLLMProxy → Dressage Proxy → SGLang
      容器内的 RolloutLLMProxy 转成 OpenAI Chat Completions，经 HTTP 发给外部 Proxy。
      外部 Dressage Proxy 再把 messages + tools 编成 input_ids，发 /generate。
```

</details>

<details open>
<summary>B · 生成采集</summary>

```text
  共同做法　SGLang 返回后，CLI 得到可执行的 call，会话留存本轮采样数据。
  ▾ 数据结构差异 · 采样数据和历史归属各放在哪里？
    Slime · record_turn 接收 Adapter 已构造的 TurnRecord
      消息树　P → assistant(call)
                   └─ 节点的 turn 指向 TurnRecord
                      └─ prompt_ids、output_ids、output_log_probs
      prompt_messages = [P] 和 response_message = call 单独传入。
      节点的父子关系表示历史归属。

    Dressage · record_step 用外部 Proxy 传入的字段构造 StepRecord
      session.steps 中的 StepRecord
        ├─ 采样　prompt_token_ids、response_token_ids、response_logprobs
        ├─ 消息　request_messages = [P]，messages_snapshot = [P, call]
        └─ 归属　step_id、lineage_id，首轮 route_base_step_id = None
```

- **Slime** 把 `turn` 挂在消息节点上。想看同一个 `call` 后出现了哪些工具结果，沿 `children` 就能看到各条分支。[消息节点与子节点][slime-message-links]
- **Dressage** 把消息快照和分支归属放进 `StepRecord`。想看某次生成收到了哪些消息、从哪一步接出，读这条记录就能找到。要画逐消息树，再从快照展开工具消息。[步骤字段][dressage-step-fields]

</details>

<details open>
<summary>③ 历史查找 · 首轮留下什么，次轮到哪里找？</summary>

```text
  共同做法　B 留下可匹配的 [P, call]。C 收到 [P, call, 4]，在推理前查回第一轮。
  ▾ 实现差异 · 从消息前缀怎样找到刚才那份记录？
    Slime · B 的 record_turn 查消息树，决定当前结果挂在哪里
      Adapter 随后往 session.prompt_prefixes 追加一个 PromptPrefix
        ├─ messages = [P, call]　供下一轮匹配
        ├─ tools                 一起核对工具定义
        └─ turn                  指向 B 中同一份 TurnRecord
      C 的 _session_prompt_ids 查这份缓存。本例复用 turn.prompt_ids
      和 turn.output_ids，再拼上工具结果 4 的后缀。

    Dressage（TITO）· 首轮 A 的 _select_route 查空历史，创建第一条 lineage
      B 的 record_step 更新活动会话
        ├─ session.prefix_tree          用规范化的 [P, call] 快照索引候选 step_id
        └─ session.steps_by_id[step_id]  指向 B 中那份 StepRecord
      C 的 _select_route 查候选，按 step_id 取回记录，再校验渲染后的前缀。
      本例选中第一步，沿同一条 lineage 续接（append）。
```

</details>

**核对实际请求和回复的边界**

- **A · 请求适配**　[Slime 消息转换][slime-translate] · [Slime 推理请求][slime-post] · [Dressage 容器内服务][dressage-local-service] · [Dressage 协议转换][dressage-bridge] · [Dressage 推理请求][dressage-send]
- **B · 生成采集**　[Slime 登记调用][slime-wire] · [消息树挂接][slime-manager] · [TurnRecord 字段][slime-turn-fields] · [Dressage 登记调用][dressage-wire] · [StepRecord 构造][dressage-step-build] · [StepRecord 字段][dressage-step-fields]
- **③ 历史查找**　[Slime 挂接点][slime-mount] · [前缀缓存][slime-prefix] · [Dressage 建索引][dressage-save] · [候选查找与校验][dressage-route] · [2.2 续接泳道](#match-second-request)

Slime 在 Adapter 内把 Anthropic 的消息与工具定义转成模板输入，再向 Router 发 `POST /generate`。载荷含 `rid`、`input_ids`、`sampling_params` 和 `return_logprob: true`，从回复的 `meta_info.output_token_logprobs` 取各 token 的 ID 和采样对数概率。普通 JSON 路径先构造响应对象，登记后由 aiohttp 写出。流式路径在 `_respond` 中写事件，检测到断连会跳过登记。[消息转换][slime-translate] · [HTTP 发送和解包][slime-post] · [普通与流式回复][slime-reply] · [登记时点][slime-wire]

Adapter 的 `store[sid]` 还保存采样配置和上下文预算，`inflight[sid]` 跟踪在途任务。总图 C 查的是该会话的 `prompt_prefixes`，D 导出时读的是 `TrajectoryManager._trees[sid]`。[Adapter 的内存状态][slime-state] · [会话收尾][slime-finish]

Dressage 的本地代理把 Anthropic Messages 转成 OpenAI 兼容的 Chat Completions，附上会话与实例标识。外部 Proxy 选择历史、构造 token，再经生成控制器和 `SGLangRouterClient` 请求推理。回程由外部 Proxy 构造 OpenAI 回复，本地代理转回 Anthropic 回复。[本地代理][dressage-bridge] · [标识头][dressage-headers] · [生成委派][dressage-send] · [外部 Proxy 的记录与回包][dressage-wire]

<a id="two-turn-sample"></a>
<a id="match-second-request"></a>

### 2.2 放大 C · 第二轮如何接回第一轮？

<details class="trajectory-section" open>
<summary>展开 / 收起本章内容</summary>

输入是 `[P, call, 4]`。沿各自的泳道找到 `/generate`，上方看怎样找回第一轮，下方看怎样登记新生成的 `done`。

<details open>
<summary>Slime · 推理前查缓存，生成后找树节点</summary>

**Slime** 在 Adapter 的前缀缓存里组输入，生成后才在 Manager 的消息树里找挂接点。

```text
  AnthropicAdapter           SGLang Router   TrajectoryManager           | 注释
C         ● _session_prompt_ids    │                 │                   | 在缓存中匹配 [P, call]
          ● input_ids              │                 │                   | 第一轮真实 token 接上工具后缀
          │────── /generate ───────▶                 │                   | 发送第二轮输入
          ◀──── IDs + logprobs ────│                 │                   | 模型生成 done
          │············· record_turn ················▶                   | 提交第二轮记录
          │                        │                 ● _find_mount_point | 沿消息树找到 call
          │                        │                 ● 4 → done          | 挂上工具节点和生成记录
```

本例中，消息前缀和工具定义一致，第一轮正常结束，token 历史唯一且拼接边界可确定。Adapter 复用 `turn1.prompt_ids + turn1.output_ids` 并接入新后缀。稍后 Manager 按消息的 role 和内容匹配到 `call`，将 `4 → done` 接在其后。[缓存匹配][slime-prefix] · [消息树匹配][slime-mount] · [两次 Anthropic 请求的用例][slime-two-http]

</details>

<details open>
<summary>Dressage · 推理前选分支，生成后写入该分支</summary>

**Dressage** 在外部 Proxy 发起推理前，已经选好第二轮接在哪个历史步骤之后。

```text
   Dressage Proxy              SGLang    SessionManager | 注释
C         │········ session.prefix_tree ········▶       | _select_route 用消息前缀找候选
          ◀·············· step #1 ··············│       | 命中 [P, call]，选择 append
          ● _build_prompt_tokens  │             │       | 第一步的 token 接上工具后缀
          │────── /generate ──────▶             │       | 发送第二轮输入
          ◀─── IDs + logprobs ────│             │       | 模型生成 done
          │············ record_step ············▶       | 把 step #2 写入第一步的分支
```

`_select_route` 用新请求查会话的前缀索引，核对候选步骤的快照。本例命中分支末端，第二轮的 `base_step_id` 指向第一步。`_build_prompt_tokens` 随后沿这条历史复用已有 token，接入工具后缀。命中较早步骤时可以从那里分支，全无匹配则新建 lineage。[选择基础步骤][dressage-route] · [增量构造输入][dressage-prompt]

</details>

<a id="context-compaction"></a>

<details open>
<summary>换成摘要 · 旧前缀消失后为什么得到两份 Sample？</summary>

会话和工具都相同，第二轮改为只发 `[summary]`。旧前缀 `[P, call]` 在新请求中完全消失。

<details open>
<summary>Slime · 摘要另走一条消息树路径</summary>

**Slime** 从摘要重新编码。生成的 `done` 在同一棵会话树上另走一条路径。

```text
  AnthropicAdapter           SGLang Router   TrajectoryManager | 注释
C         ● _session_prompt_ids    │                 │         | [summary] 匹配不到旧前缀
          │────── /generate ───────▶                 │         | 使用摘要完整编码的输入 ID
          ◀──── IDs + logprobs ────│                 │         | 模型生成 done
          │············· record_turn ················▶         | 挂出另一条路径 summary → done
D         │············ get_trajectory ··············▶         | 收尾时沿两条叶路径导出
          ◀·············· 2 Samples ·················│         | call 和 done 各归一份样本
```

</details>

<details open>
<summary>Dressage · 摘要开始新的 lineage</summary>

**Dressage** 为摘要新建 lineage。两轮属于不同分支，收尾时组出两段。

```text
   Dressage Proxy              SGLang    SessionManager | 注释
C         │········ session.prefix_tree ········▶       | _select_route 查不到摘要的历史前缀
          ● create                │             │       | 为摘要创建新 lineage
          │────── /generate ──────▶             │       | 使用摘要完整编码的输入 ID
          ◀─── IDs + logprobs ────│             │       | 模型生成 done
          │············ record_step ············▶       | 将 step #2 写入新分支
D         ◀··········· session.steps ···········│       | 收尾时读取两个分支
          ● 2 lineage segments    │             │       | 组出两段，交给 D 中的 Store
```

</details>

本例最终交出 `[P, call]` 和 `[summary, done]` 两份 Sample。Slime 原仓用例发送压缩后的提示并检查两份样本。Dressage 对应测试用新提示 `fresh` 替换历史，读回两段，第二段从 `fresh` 开始。[Slime 压缩输入][slime-compaction] · [样本数][slime-cpu] · [Dressage 新提示的段边界][dressage-replace]

</details>

</details>

<a id="trajectory-export"></a>

### 2.3 放大 D · 两轮怎样成为一份训练样本？

<details class="trajectory-section" open>
<summary>展开 / 收起本章内容</summary>

回到正常续接的 `[P, call, 4] → done`。两轮都已登记，跟着收尾调用看样本在哪个组件里构造出来。

<details open>
<summary>Slime · 从消息树导出 Sample</summary>

**Slime** 在 `TrajectoryManager.get_trajectory` 里沿树叶拼接，再经 Adapter 把样本交回 rollout。

```text
   rollout          AnthropicAdapter      TrajectoryManager           | 注释
D     │·· finish_session ···▶                     │                   | 传入 sid、基础样本和奖励
      │                     │·· get_trajectory ···▶                   | 取出本会话的消息树
      │                     │                     ● _chain_to_samples | 沿叶路径拼 token，构造 mask
      │                     ◀··· list[Sample] ····│                   | 交回带奖励的样本
      ◀··· list[Sample] ····│                     │                   | Adapter 补出文本，rollout 得到一份
```

**导出开销。** Slime 从每个叶子沿父节点回溯到根，取出该条消息路径。多个叶子共用一段长前缀时，每条路径都会再走一遍这段前缀。仅回溯的节点访问次数就是各叶子深度之和。[按叶导出][slime-manager] · [沿父节点回溯][slime-message-links]

</details>

<details open>
<summary>Dressage · 从轨迹段转成 Sample</summary>

**Dressage** 由外部 Proxy 发布段，rollout 取回段后才调用 `expand_segments_to_samples`。

```text
   rollout             Dressage Proxy       TrajectoryStore | 注释
D     │── finalize_session ───▶                    │        | 要求 Proxy 收尾
      │                       ● session.steps      │        | 两步合成一个 lineage 段
      │                       │···· write_many ····▶        | 发布轨迹段
      ◀────── finalized ──────│                    │        | 收尾完成
      │─── read_trajectory ───▶                    │        | 按会话取段，drain=True
      │                       │·· pop_trajectory ··▶        | 从 Store 取出并移除
      │                       ◀····· segments ·····│        | 本例取到一段
      ◀────── segments ───────│                    │        | rollout 接到这段轨迹
      ● 1 Sample              │                    │        | expand_segments_to_samples 转换
```

**导出开销。** Dressage 先为每条 lineage 扫一遍 `session.steps`，筛出所属步骤，再按分段边界拼接已有的 token 和 mask。若有 `L` 条 lineage、`S` 个 step，仅筛选就有 `L × S` 次归属判断。两边的总耗时还取决于路径长度和 token 数量，目前没有同一批轨迹的实测结论。[按 lineage 筛选][dressage-group-lineage] · [段内拼接][dressage-pack-lineage]

</details>

<details open>
<summary>样本结果 · call、工具结果 4 和 done 的 loss mask</summary>

一份样本保留 `[P, call, 4, done]` 的完整 token 序列。`P` 在响应区之前，`call` 和 `done` 的生成位置参与损失，工具结果 `4` 留作上下文，mask 为 0。Slime 测试里的响应区是 `11 | 0000 | 11`，中间四个位置包含工具结果和衔接标记。Dressage 从段的完整 token 和 mask 中取出 Sample 的响应区字段。[Slime 两轮用例][clean-test] · [Slime 拼接边界][slime-builder] · [Adapter 收尾][slime-finish] · [Dressage 发布段][dressage-publish] · [rollout 转样本][dressage-read] · [响应区切片][dressage-mask]

</details>

<a id="shared-prefix"></a>

<details open>
<summary>补充 · 共享前缀、交错请求和分段奖励</summary>

<details open>
<summary>同一个 call 分到两条路径，训练时怎样去重？</summary>

Slime 的两份 Sample 都保留共享 `call` 的 token 和原始采样概率。第一个导出路径把该生成节点的 mask 设为 1，另一路径的同一节点只作上下文，mask 为 0。[共享前缀用例][branch-test] · [跨叶去重][slime-dedup]

</details>

<a id="dressage-lineage"></a>

<details open>
<summary>请求交错到达时，Dressage 能接回较早的步骤吗？</summary>

五次请求按 1、2、3、4、5 到达，实际的三条历史是 `1 → 3 → 5`、`2` 和 `4`。按 lineage 读到三段，按 timeline 能看到五次生成。同一 lineage 内也可能切段，例如增量编码失败时，Proxy 回到完整提示并标出新的段边界。[交错请求测试][dressage-test] · [同一分支的边界][dressage-drift]

</details>

<details open>
<summary>同一次任务导出两份 Sample，reward 怎么归属？</summary>

Slime 给每份导出样本写入这次任务的 reward。Dressage 的段共享 `parent_traj_id`，较早段的原始 reward 占位为 0，末段承接打分。奖励后处理把处理后的训练信号分给同一父轨迹的各段。[Slime 赋奖励][slime-manager] · [Dressage 的段索引][dressage-samples] · [奖励后处理][dressage-anchor]

</details>

</details>

<details open>
<summary>源码版本与测试用例</summary>

源码版本为[Slime `18868a79`][slime-tree]、[Dressage `3e3142fe`][dressage-tree]。样本数和 mask 来自使用测试 tokenizer 和预设模型回复的原仓用例。[Slime 的会话收尾](../../../../repositories/slime/topics/01-coding-agent-rl/steps/step-004-trajectory-to-samples/README.md) · [Dressage 的段转 Sample](../../../../repositories/dressage/topics/01-native-agent-rollout/steps/step-008-segments-to-samples/README.md)

</details>

</details>

</details>

[slime-tree]: https://github.com/THUDM/slime/tree/18868a79b0b083a093798a94ed0f8cb4f71b9c14
[dressage-tree]: https://github.com/Accio-Lab/Dressage/tree/3e3142fe8ea07e4504c3b20a936a4c201a3de44c
[slime-finish]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L314-L345
[slime-manager]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L381-L442
[slime-message-links]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L83-L124
[dressage-group-lineage]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L670-L705
[dressage-pack-lineage]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L1509-L1549
[slime-turn-fields]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L40-L54
[slime-mount]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L450-L463
[slime-two-http]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_prompt_continuity.py#L207-L257
[slime-builder]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L189-L250
[slime-sample]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L311-L345
[slime-dedup]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L554-L575
[clean-test]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_trajectory_manager_branching.py#L624-L641
[branch-test]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_trajectory_manager_branching.py#L811-L835
[dressage-publish]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L2795-L2885
[dressage-read]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L301-L333
[dressage-samples]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/multi_segment.py#L118-L188
[dressage-mask]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/artifacts/samples.py#L235-L338
[dressage-test]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/tests/test_proxy.py#L5455-L5510
[slime-wire]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L387-L473
[dressage-wire]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L2479-L2586
[dressage-send]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L2181-L2227
[slime-prefix]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L93-L136
[dressage-route]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L1000-L1084
[dressage-prompt]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L1665-L1732
[slime-compaction]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_agent_rollout_cpu.py#L113-L131
[slime-cpu]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_agent_rollout_cpu.py#L231-L255
[dressage-replace]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/tests/test_proxy.py#L5407-L5452
[dressage-drift]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L2080-L2107
[dressage-pop]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/trajectory_store.py#L353-L420
[dressage-anchor]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/training/reward_post_process.py#L79-L131
[slime-endpoint]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L167-L222
[slime-cli]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/claude_code.py#L83-L102
[slime-post]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L570-L637
[slime-worker]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/backends/sglang_utils/sglang_engine.py#L235-L262
[slime-state]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L215-L234
[slime-reply]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/anthropic.py#L63-L75
[dressage-local-service]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/adapters/claude_code.py#L609-L645
[dressage-cli]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/adapters/claude_code.py#L211-L228
[dressage-bridge]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/proxy/rollout_llm_proxy.py#L421-L465
[dressage-headers]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/blackbox_server/proxy/rollout_llm_proxy.py#L705-L721
[dressage-http]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/sglang_client.py#L176-L216
[slime-translate]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/anthropic.py#L48-L61
[dressage-save]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/session_manager.py#L556-L568
[dressage-step-fields]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/session_manager.py#L94-L122
[dressage-step-build]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/session_manager.py#L490-L517
