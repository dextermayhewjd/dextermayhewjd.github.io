# TITO · 第二轮模型输入怎样保住第一轮实际采样的 token？

[专题导航](README.md) · [完整两轮场景 §2.2](../../scenarios/trajectory-management/trajectory-management-mechanism.md#match-second-request) · [阅读记录](flow.md) · [阅读清单 #3](../../current-reading-list.md#reading-3)

## 先看两件事：为什么不能全量重编，又为什么不能无脑硬粘？

沿用两轮交互例子：模型第 1 轮输出传回客户端，第 2 轮客户端带着工具结果 `"4"` 发回下一条消息请求。表面上只是拼出第 2 轮的 `input_ids`，实际卡在两股相反的力之间：

```text
前半个问题 · 不能每轮全量重编（哪怕文字一字未改，decode -> encode 也会丢 token 边界）：
  round 1 sampled IDs:  [64, 65]  -- decode -->  "ab"   （2 步采样，记了 2 个 logprob）
  round 2 full encode:  "ab"      -- encode -->  [370]  （塌成 1 个 token，边界丢失）

后半个问题 · 也不能无脑把新工具结果 encode 后粘到旧 token 后面（外部 Agent 不保证“纯追加”）：
  理想纯追加：round 2 发回 [ P, "ab", "4" ]   --> 过 §1 安检后，走 §2 拼 [ P, 64, 65, E | S ]
  非纯追加：  Claude Code 可能全量 compact 成 [ summary ]、删改旧消息/tools、
              存在隐藏思考歧义，或触发模板跨轮回头改写
              --> 绝不能硬塞旧 token，必须走 §3 回退并切段
```

上面的 `"ab"` 验证用手工构造的两个合法起始 ID，在固定版本 [Qwen2.5-0.5B-Instruct tokenizer](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/blob/7ae557604adf67be50417f59c2c2f167def9a775/tokenizer.json) 上实测得到。**前半个问题把直接重编码堵死在两头**：用 `[370]` 去训，第 1 轮 2 个采样 logprob 对不上位置；第 2 轮看着 `[370]` 生成完再硬换回 `[64, 65]`，又篡改了第 2 轮生成时的条件；推理侧按 token ID 前缀匹配的 Prefix/Radix Cache 也会从分叉点失效、重算 prefill（衔接 [#2 Prefix Cache](../../current-reading-list.md#reading-2)）。

而**后半个问题决定 TITO 绝不是一行 `old_ids + encode(suffix)`**：因为外部黑盒 Agent 随时会打破“只在末尾纯追加”的假设，所以任何可用的 TITO 实现都必须依次闯过三道关——**§1 能不能接 → §2 怎么切出新后缀 → §3 接不上怎么安全退场**。

## 1. 能不能接？—— TITO 的四道“严进”安检

第 2 轮收到客户端发回的消息后，代理层必须先证明**“这确实是在某份已知历史上的无损纯追加”**，才敢把第 1 轮保存的真实 token 接回去：

| 真实运行里会撞上的 4 个坑 | 如果无脑硬粘旧 token 会出什么事？ | 源码里的安检门（Slime `18868a79` / Dressage `3e3142fe`） |
| :--- | :--- | :--- |
| **① 全量 Compact（摘要替换）** | Claude Code 上下文压缩发回 `[summary]`，硬塞旧完整历史会让模型上下文与 CLI 彻底错位 | Slime 核对 `prefix.messages == messages[:depth]`；Dressage 由 `_select_route` 查 `prefix_tree` |
| **② 局部改动 / 换 `tools` / 未正常结束** | 改过 `system`/旧消息/`tools` 定义，或上轮未以 `stop` 正常结束，旧前缀已失效 | 核对 `prefix.tools == tools`、`finish_reason == "stop"`、末尾为合法 `all_special_ids` |
| **③ 可见历史歧义** | 客户端回传同一段可见消息，但会话里它曾对应过两份不同 `<think>` token，无法二选一 | Slime 专门做歧义扫描：同 `(messages, tools)` 对应两份不同 IDs 时直接跳过（[歧义回退用例](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_prompt_continuity.py#L137-L150)） |
| **④ 模板跨轮回头改写** | 即使消息纯追加，新加 `user` 消息也可能触发 chat template 改写前面旧助手消息的格式 | Slime 编 `anchor` 验 `rendered[:len(anchor)] == anchor`；Dressage 验 `rendered_with.startswith(rendered_without)` |

**三个最容易看混的点：**

- **`anchor` 不是失败后另找的备用历史**，而是当前候选必须通过的第 ④ 道模板安检：必须确认完整编码 `rendered` 开头与单独编码的 `anchor` 完全一致，才敢沿 `end + 1` 切出新后缀。
- **歧义检查守住“宁缺毋滥”**：只要同一段可见对话对应过不同的隐藏 `<think>` token 历史，单靠客户端文本无法二选一，直接跳过该候选。
- **回退到 `rendered` 不负责生成摘要**：若 CLI 发回 `[summary]`，只是在上面安检里找不到可信前缀，函数照常返回请求自带消息的完整编码 `rendered`（[历史改变用例](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_prompt_continuity.py#L99-L121)）。

<details>
<summary>沿源码展开 Slime 七步连续检查，核对候选与切口</summary>

第 1 轮回包后，Adapter 将可见消息、工具定义和原始 `turn` 写入 `session.prompt_prefixes`（[记录候选](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L463-L473)）；第 2 轮进入 `_session_prompt_ids` 按从长到短顺序逐一闯关（[选择与拼接](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L93-L136)）：

```text
① _render_token_ids(messages, add_generation_prompt=True) ──► rendered（既作后缀来源，也是最终兜底）
         │
         ▼
② 按历史长度从长到短取 prefix
   ├─ 已无候选 ─────────────────────────────────────────────► return rendered（普通重编码回退）
   └─ 取到 prefix
         │
         ▼
③ 历史、工具与结束态检查 ──(tools / messages[:depth] / finish_reason=="stop" / 末尾 special_id)
   ├─ 任一不满足 ──► continue（回到 ② 试更短候选）
         │ 通过
         ▼
④ 歧义检查 ──(相同可见 messages + tools 是否对应过两份不同的 prompt_ids / output_ids？)
   ├─ 有歧义 ──────► continue（仅靠可见文本无法二选一，回到 ②）
         │ 唯一
         ▼
⑤ 模板安检 anchor ── 只对 messages[:depth] 以 add_generation_prompt=False 编码得 anchor
   ├─ rendered[:len(anchor)] != anchor ──► continue（后续消息改写了旧前缀模板，不能硬接）
         │ 一致
         ▼
⑥ 找切口 end ── 在 anchor 从后往前找 turn.output_ids[-1]，其后 decode 去空白须为空
   ├─ 找不到或留白外仍有内容 ──► continue
         │ 确认切口
         ▼
⑦ 替换前缀：return turn.prompt_ids + turn.output_ids + rendered[end + 1:]
```

</details>

<details>
<summary>展开看局部实测数字（Qwen3.6 独立验证）与候选写入代码</summary>

第 1 轮在 `_respond` 与 `manager.record_turn` 正常返回后写入候选：

```python
s.prompt_prefixes.append(
    PromptPrefix(copy.deepcopy(translated + [reply.manager_message]), copy.deepcopy(tools_schema), turn)
)
```

在 [Slime `_session_prompt_ids` 局部验证](../../../../repositories/slime/topics/01-coding-agent-rl/steps/step-001-harness-to-adapter/02-short-term-memory/functions/slime/agent/adapters/common.py/_session_prompt_ids.md#L368-L383)（另一次独立验证：本地 `Qwen/Qwen3.6-35B-A3B` tokenizer，“读 README 并概括”场景，构造上轮 `277 + 43 = 320` token 含思考）中：
- 仅追加工具结果时，TITO 校验全部通过，返回 `277 + 43 + 22 = 342` token（直接重套模板只有 `332` token）。
- 末尾再加一条用户追问时，默认模板参数下会改写旧助手消息渲染，第 ⑤ 步 `anchor` 检查不通过，自动回退为 `337` token；显式开启 `preserve_thinking=True` 后才通过检查，返回 `351` token——可见**“保存过历史不等于一定能复用”**。

</details>

## 2. 确认能接后，怎么切出新后缀？—— Slime 与 Dressage 两种真实切法

过完 §1 的安检，第 1 轮真实前缀已经在手里；接下来要解决**只把新增的工具结果 `"4"` 和下一轮生成提示变成 `S` 接上去**。Slime 和 Dressage 给出了两种截然不同的切法。

### 2.1 Slime：先全量编码，再在 token 空间按本轮 `end` 切口替换前缀

顺着上面同一组 Qwen2.5-0.5B-Instruct 局部验证数字读图：`P(30)` 是首轮占 30 个 ID 的输入，`E` 是消息结束 token（ID `151645`），`S` 是结束标记后的本轮后缀（含 `"4"` 和下一轮生成提示），`|` 标出拼接边界：

```text
round 1    sampled text IDs [64, 65] -- decode --> "ab"
           saved history    [ P(30), 64, 65, E ]          (len = 33)

round 2    messages include "ab" and tool result "4"
                 |
                 +-- encode full chat --> rendered = [ P(30), 370, E | S ]
                 |                                                 ^
                 |                                              end = 31
                 |
                 +-- §1 安检全通过
                 |     input_ids = [ P(30), 64, 65, E | S ]
                 |                   saved history     rendered[32:]
                 |
                 +-- 无候选通过（走 §3 回退）
                       input_ids = [ P(30), 370, E | S ]  (all of rendered)
```

**为什么不能拿旧历史长度 `33` 去切 `rendered`？** 本例 `P` 占 30 个 ID，加上 `64, 65, E` 共 33 个；重编码合并为 `370` 后少 1 个，`E` 落在下标 `end = 31`。从 `rendered[32:]` 切才能保住后缀开头的换行，从 `rendered[33:]` 切会跳过它。**切哪里由本轮模板边界决定，接到哪段历史由首轮记录决定。** [切口判断与返回值](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L127-L136) · [交给 SGLang](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L414-L425)

Slime 原仓的 CPU 用例（另一次独立验证）另用一段含推理文字与 `"Reading."` 的输出来验证同一件事——完整重编码的前缀与原始 IDs 不同，而 TITO 续接后的前缀逐个相等（[测试输入](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_prompt_continuity.py#L54-L60) · [前缀与后缀断言](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_prompt_continuity.py#L80-L92)）：

```python
original = first.prompt_ids + first.output_ids
assert canonical[: len(original)] != original
assert next_prompt[: len(original)] == original
```

### 2.2 Dressage：模板文本做差，只编码新增字符串

Dressage `3e3142fe` 先通过 `_select_route` 定位可接续的 `base_step`，再在 `_build_prompt_tokens` 里把后缀构造交给 `Qwen35TITOTokenizer._tokenize_rendered_suffix`（[server.py · L1000–1084](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L1000-L1084) · [server.py · L1665–1732](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L1665-L1732) · [tito_tokenizer.py · L112–213](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/tito/tito_tokenizer.py#L112-L213)）：

```python
rendered_without = self._render_messages(base_messages, add_generation_prompt=False, tools=tools)
rendered_with = self._render_messages(
    base_messages + appended_messages, add_generation_prompt=add_generation_prompt, tools=tools
)
if not rendered_with.startswith(rendered_without):
    roles = [message.get("role") for message in appended_messages] or ["generation_prompt"]
    raise ValueError(f"rendered suffix diff failed for {roles}")
return self._encode_text(rendered_with[len(rendered_without) :])
```

**为什么不怕旧前缀和新后缀发生 BPE 跨边界合并？** 因为旧前缀末尾停在消息结束特殊 token（如 `<|im_end|>`），不与后续文本跨边界合并；Qwen 模板还需在结束标记后补边界换行 ID，因此 Dressage 封装了绑定模型族的 `Qwen35TITOTokenizer`，并在工具段路径（`_tokenize_tool_segment`）里用占位消息作 `base_messages`，无需重编整段长历史。

| 对比维度 | Slime（token 空间找切口） | Dressage（模板文本做差） |
| :--- | :--- | :--- |
| **怎么取新后缀** | 整条重编得 `rendered`，验 `anchor` 后按 `end` 切 `rendered[end + 1:]` | 渲染追加前后字符串，验 `startswith` 后只 `_encode_text` 差值切片 |
| **省了什么 / 付了什么** | 多付一次长历史全量 encode 开销，但不绑定模型族换行规则，模板通用性更强 | 省掉重复 encode 长历史，但强依赖特殊结束标记处隔离 BPE，需按模型族定制 |
| **接不上怎么办** | 继续试更短候选；全失败才返回 `rendered` | 抛异常后走完整分词，并主动打分段边界标记（[server.py · L2080–2107](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L2080-L2107)） |

## 3. 接不上怎么退场？—— 推理回退与训练样本切段、`loss_mask`

推理前输入选路与收尾样本导出分成两层，结果会对应两条出口：

```text
情形 A · 第 2 轮成功复用旧前缀（导出 1 份连续 Sample）：
  [ P (prompt) ][ call (mask=1) ][ "4" + 模板标记 (mask=0) ][ done (mask=1) ]
    └─ Slime 两轮用例响应区：11 | 0000 | 11（工具观察留作上下文，不计梯度）

情形 B · 第 2 轮未接回旧前缀（推理改走完整重编码，收尾不再强行拼成 1 条）：
  · B1 摘要替换：CLI 换掉旧历史 → [ P, call ] 与 [ summary, done ] 各自独立成 Sample
  · B2 歧义/漂移：旧消息仍在，但第 2 轮输入变成 [ P, 370, E, 4 ] → 与第 1 轮真实前缀不等，
                 不能硬拼进同一条连续响应区
```

- **Slime**：`_session_prompt_ids` 回退只决定把 `rendered` 送进推理，不向 Manager 传回退标记；收尾由 `TrajectoryManager` 沿消息树叶路径**二次核对相邻轮 token 连续性**再决定合并或拆开。如果从同一个 `call` 分叉出两条路径，导出时会做跨叶去重，仅首条路径该节点 `loss_mask=1`，其余路径置 `0`（[两轮用例](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_trajectory_manager_branching.py#L624-L641) · [分支去重实现](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L554-L575) · [分支用例](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_trajectory_manager_branching.py#L811-L835)）。
- **Dressage**：`_build_prompt_tokens` 失败后主动返回 `tito_incremental_tokenization_failed=True`，由父函数立刻在当前步前打下分段边界，收尾按 `lineage` 与边界切段输出（[替换历史用例](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/tests/test_proxy.py#L5407-L5452)）。详细导出泳道见[完整两轮场景 §2.3](../../scenarios/trajectory-management/trajectory-management-mechanism.md#trajectory-export)。

## 4. 从源码入口到跨框架视角（接回 `#1 Agent Harness`）

沿这两棵极短函数树可以直接走进代码实现，不用先翻全仓：

```text
Slime (18868a79) · common.py
_run_turn()
  ├─ _session_prompt_ids() -> _render_token_ids() -> tokenizer.apply_chat_template()
  ├─ call_sglang_generate(prompt_ids)
  └─ manager.record_turn(...) + s.prompt_prefixes.append(...)

Dressage (3e3142fe) · server.py / tito_tokenizer.py
_chat_completions_pipeline()
  ├─ _select_route()                       # 选历史 base_step
  └─ _build_prompt_tokens()
       └─ merge_tokens() -> _tokenize_rendered_suffix()
```

[Slime 调用方 L414–425](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L414-L425) · [Slime 模板编码 L73–90](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L73-L90) · [Dressage 固定版本报告](../../scenarios/trajectory-management/reports/dressage.md) · [`_tokenize_rendered_suffix` 函数卡](../../../../repositories/dressage/topics/01-native-agent-rollout/steps/step-006-agent-execution/02-short-term-memory/functions/dressage/proxy/tito/tito_tokenizer.py/Qwen35TITOTokenizer._tokenize_rendered_suffix.md)

**把 `#1` 和 `#3` 串成一张网：**

| `#1` 的循环控制方式 | 第 2 轮历史 token 从哪来？ | 仍必须守住什么边界？ |
| :--- | :--- | :--- |
| **外部 CLI + 代理转发**（已核实：Slime `18868a79` · Dressage `3e3142fe`） | CLI 只回传文本/JSON，代理缓存旧 token、按消息反查历史、校验切口后拼接或回退 | 既要防模板改写与歧义误拼，也要保证回退后的训练样本不与旧 logprob 硬拼 |
| **框架内自持循环**（对照方向：如 verl 连续 token 演进） | 循环在框架进程内，可直接沿 token 空间累计，省去“拿客户端文本反查旧历史” | 仍要校验合并后的 token 与 chat template 是否一致（见 [verl #8463](https://github.com/verl-project/verl/pull/8463)），摘要/截断同样需切段 |

待按需核对源码的跨仓 PR 索引：[Slime #133](https://github.com/THUDM/slime/pull/133) · [SkyRL #152](https://github.com/skyrl-project/SkyRL/pull/152) / [#260](https://github.com/skyrl-project/SkyRL/pull/260) · [verl #2759](https://github.com/verl-project/verl/pull/2759) / [#6779](https://github.com/verl-project/verl/pull/6779) / [#6804](https://github.com/verl-project/verl/pull/6804) / [#8463](https://github.com/verl-project/verl/pull/8463) · [Miles #502](https://github.com/radixark/miles/pull/502) · [Prime-RL #1847](https://github.com/PrimeIntellect-ai/prime-rl/pull/1847)。

**证据边界。** 本篇代码摘录、行号与数字对照依据 Slime `18868a79`、Dressage `3e3142fe` 固定提交的静态源码及既有本地 Qwen tokenizer 局部验证；其余框架仅列对照方向与 PR 索引，待按需核对具体提交源码。
