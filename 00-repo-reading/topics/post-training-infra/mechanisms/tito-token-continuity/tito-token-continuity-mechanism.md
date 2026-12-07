# TITO · 第二轮模型输入怎样保住第一轮实际采样的 token？

[专题导航](README.md) · [完整两轮场景 §2.2](../../scenarios/trajectory-management/trajectory-management-mechanism.md#match-second-request) · [阅读记录](flow.md) · [阅读清单 #3](../../current-reading-list.md#reading-3)

## 0. 机制简单介绍

TITO（Token-In, Token-Out）关注多轮生成中的 token 连续性。上一轮模型实际读过和生成过的 token IDs，可以成为下一轮输入的前缀。代理先确认本轮请求沿用了哪段历史，再把对应的原始 IDs 与本轮新增内容的 IDs 拼起来。如果找不到可信的前缀，代理就按本轮消息完整编码。

### 先看两件事：为什么不能全量重编，又为什么不能无脑硬粘？

第 1 轮结束时，代理保存了模型实际使用的输入 IDs 和采样得到的输出 IDs。客户端看到的是解码后的文字。第 2 轮，客户端带着工具结果 `"4"` 发回消息，代理要据此构造模型的下一份 `input_ids`。

#### 图一 · 同样的 `ab`，采样时占几个位置？

```text
第 1 轮的两步采样
        ┌───────────┬───────────┐
        │  64   a   │  65   b   │
        └───────────┴───────────┘
          logprob₁    logprob₂
                    │ decode
                    ▼
                   "ab"    客户端看到的文字
                    │ encode
                    ▼
        ┌───────────────────────┐
        │        370   ab       │
        └───────────────────────┘
```

看上下两排格子的中线。上排的 `a` 和 `b` 各占一个采样位置，各有一个 logprob。解码后的文字只留下字符顺序，重新编码得到的 `370` 占一个位置。这里用手工选取的两个合法 ID 模拟两步采样，`[64, 65] → "ab" → [370]` 是固定版本 tokenizer 的实测结果。[Qwen2.5-0.5B-Instruct tokenizer](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/blob/7ae557604adf67be50417f59c2c2f167def9a775/tokenizer.json)

用 `[370]` 训练第 1 轮，原来的两个 logprob 找不到各自的位置。如果第 2 轮已经看着 `[370]` 生成，导出训练样本时再换回 `[64, 65]`，又改变了第 2 轮生成时实际看到的上下文。推理侧按 token ID 匹配的前缀缓存也只能复用到分叉点之前。[Prefix Cache](../../current-reading-list.md#reading-2)

#### 图二 · 都拿到工具结果 `"4"`，哪一轮请求还能接上旧 IDs？

```text
代理保存的第 1 轮历史     [原问题] [助手 "ab"]
与它对应的真实 IDs       [原 prompt IDs] [64][65] …

第 2 轮客户端发回什么？                 代理怎样构造本轮输入？

A   [原问题] [助手 "ab"] │ [工具 "4"]    历史匹配，模板与切口也通过检查
    └──── 仍是原历史 ────┘   新增        → [保存的真实 IDs] │ [新增后缀 IDs]

B   [对旧对话的摘要]     │ [工具 "4"]    原历史已被摘要替换，无可复用候选
    └──── 本轮的新历史 ──┘   新增        → [按“摘要 + 工具结果”渲染编码的 IDs]
```

两行右边都是同一个工具结果，区别在竖线左边。A 中，代理保住了图一上排的两个采样位置，再接上包含工具结果和所需模板标记的新后缀。B 中，如果仍接上旧 IDs，模型就会读到原问题和逐字回答，而客户端这轮给它的是摘要。

沿着这处分支往下读，§1 判断哪份历史还能复用，§2 找到新后缀的起点，§3 再看导出器怎样根据各轮实际使用的 IDs 组织训练样本。

## §1 · 能不能接？—— 放大图二的“A/B 分流”，补一张「多候选安检漏斗」

当前 §1 直接甩出一张 4 行纯文字大表，读者看不见一个关键事实：代理手里往往存着多轮历史，某候选没过不是立刻回退，而是 continue
试更短候选（例如兄弟分支退回共同前缀），全部候选都挂了才掉到路径 B。

我会先放 图三 直接接住图二的输入和 A/B 出口，再把原有的“4 个坑对照表”放在图下做逐关注解，七步源码继续折叠：

```text
    第 2 轮收到客户端 messages（含旧消息 + 工具结果 "4"）
                    │
                    ▼  取出缓存的历史候选（按长度从长到短逐个试）
       ┌────────────────────────────────────────────────────────────┐
       │  ① 历史与结束态一致？  messages[:depth] / tools / stop / E │── 否 ─┐
       │         │ 通过（拦截：全量 Compact、改旧消息、换 tools）   │       │
       │         ▼                                                  │       │
       │  ② 隐藏历史唯一？      同可见消息只对应 1 份真实 IDs       │── 否 ─┼─► continue
       │         │ 通过（拦截：同可见文本对应两份不同 <think>）     │       │  (试更短候选)
       │         ▼                                                  │       │
       │  ③ 模板没回头改写？    rendered 开头 == 单独编的 anchor    │── 否 ─┤
       │         │ 通过（拦截：新消息触发模板改写旧轮格式）         │       │
       │         ▼                                                  │       │
       │  ④ 切口干净？          anchor 内找到 E，其后 decode 仅空白 │── 否 ─┘
       └────────────────────────────┬───────────────────────────────┘
                                    │ 4 关全过                 全部候选均未通过
                                    ▼                                │
                     [ 路径 A · 进入 §2 拼接 ]              [ 路径 B · 回退全量 rendered ]
                     复用该候选的真实 IDs + 切后缀          本轮按新消息完整编码（接 §3）
```

这样一来，读者马上把图二里那句“历史匹配，模板与切口也通过检查”和源码里的 for prefix in sorted(...) / continue 对上了号。

| 真实运行里会撞上的 4 个坑 | 如果无脑硬粘旧 token 会出什么事？ |
| :--- | :--- |
| **① 全量 Compact（摘要替换）** | Claude Code 上下文压缩发回 `[summary]`，硬塞旧完整历史会让模型上下文与 CLI 彻底错位 |
| **② 局部改动 / 换 `tools` / 未正常结束** | 改过 `system`/旧消息/`tools` 定义，或上轮未以 `stop` 正常结束，旧前缀已失效 |
| **③ 可见历史歧义** | 客户端回传同一段可见消息，但会话里它曾对应过两份不同 `<think>` token，无法二选一 |
| **④ 模板跨轮回头改写** | 即使消息纯追加，新加 `user` 消息也可能触发 chat template 改写前面旧助手消息的格式 |

## §2 · 确认走路径 A 后，怎么切新后缀？—— 沿用图一的格子标尺，一图看懂 Slime 与 Dressage

你在上一轮提到的那处误解非常关键：要先把“工具结果 "4" 已经在第 2 轮请求里”和“进入 §2.1 之后怎么拼左右两段”拆开。

### §2.1 Slime：在本轮编码上找切口，用上轮真实 IDs 接回前缀

第 2 轮开始时，CLI 已经执行完工具，把结果 `"4"` 连同旧消息发给了 Adapter。此时 Adapter 手里有两份材料：

- **上轮记录**保存了模型当时真正读入的 `turn.prompt_ids` 和真正生成的 `turn.output_ids`。其中，正文 `"ab"` 是分两步生成的，IDs 为 `[64, 65]`。
- **本轮请求**包含旧消息和新增的工具结果 `"4"`。Adapter 对整轮消息套用模板并编码，得到 `rendered`。这一次，同样的 `"ab"` 被编码成 `[370]`。

沿着图四读三排：**第一排保存上轮真实历史，第二排定位本轮新增内容，第三排是实际送给模型的输入。**

#### 图四 · 为什么旧历史长 33 个 token，却要从 `rendered[32:]` 取后缀？

```text
① 上轮真实 IDs：从代理保存的 turn 中取
   下标       0..29        30       31       32
          ┌───────────┬────────┬────────┬────────┐
          │  P (30)   │   64   │   65   │   E    │
          └───────────┴────────┴────────┴────────┘
                         "a"      "b"
          └──────────── 整段保留，共 33 个 IDs ────┘

② 本轮完整编码 rendered：在这一排定位切口
   下标       0..29        30       31       32 起
          ┌───────────┬────────┬────────┬─────────────────────────────┐
          │  P (30)   │  370   │   E    │ S：换行、工具消息、生成提示  │
          └───────────┴────────┴────────┴─────────────────────────────┘
                         "ab"    end=31   ↑ rendered[32:] 从这里取

③ 通过 §1 检查后，实际送给模型的 input_ids
          ┌───────────┬────────┬────────┬────────┬─────────────────────────────┐
          │  P (30)   │   64   │   65   │   E    │ S：换行、工具消息、生成提示  │
          └───────────┴────────┴────────┴────────┴─────────────────────────────┘
          └──────────── 来自①的上轮真实 IDs ─────┘ └──── 来自②的 rendered[32:] ────┘
```

**看图四：为什么从 `32` 开始切？**

- **① 上轮记录**：`[64][65]` 占两格，结束标记 `E` 在下标 `32`，整段共 33 个 IDs。
- **② 本轮编码**：`[370]` 占一格，`E` 左移到下标 `31`。后缀从下一格 `32` 开始；从 `33` 切会漏掉开头的换行。
- **③ 最终输入**：左边取①的全部 33 个 IDs，右边取②的 `rendered[32:]`。

**看源码：怎样确认 `end = 31`？**

- **对齐前缀**：单独编码旧消息 `messages[:depth]` 得到 `anchor`，检查 `rendered[:len(anchor)] == anchor`。
- **定位结束标记**：从 `anchor` 末尾往前找上轮输出的最后一个 ID，即图中的 `E`。本例找到的下标是 `31`。
- **检查切口**：局部解码 `anchor[end + 1:]`，确认去掉空白后为空。由于前缀已对齐，下面的返回语句可以用同一个 `end` 从 `rendered` 取后缀。

```python
return turn.prompt_ids + turn.output_ids + rendered[end + 1 :]
```

这行代码里的工具结果 `"4"` 已经随本轮请求编码进 `rendered`，最后随着 `rendered[end + 1:]` 进入模型。**工具执行产生 `"4"`，局部 `decode` 检查切口，切片取出包含 `"4"` 的完整后缀。** 如果所有历史候选都未通过检查，函数走另一个出口 `return rendered`，按本轮请求的完整编码继续生成。[Slime 固定版本的候选检查、切口与返回值](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L93-L136)

### §2.2 Dressage：不要直接甩 8 行代码，先用一张并排结构图把 Slime 和 Dressage 对齐

当前 §2.1 是 ASCII 图、§2.2 突然变 Python 代码，读者要在脑子里自己做“形态翻译”。把两者画成并排的 图五，再接原本的 8 行源码和 3
行取舍表，差异一秒就能看透：

```text
    Slime · 在 token 空间切后缀                 Dressage · 在文本空间做差，只编后缀
    ────────────────────────────                ────────────────────────────────────
    全消息 ──encode──► rendered                 旧消息 ──模板渲染──► str_without
    旧消息 ──encode──► anchor                   全消息 ──模板渲染──► str_with
      │ 验前缀 + 找 E (end=31)                    │ 验 str_with.startswith(str_without)
      ▼                                           ▼ 文本截出差值 delta_str
    切 token: rendered[32:] ──► S               只编码新增文本: encode(delta_str) ──► S
      │ (不绑模型族换行规则，多付全量编码)          │ (省全量编码，依赖 E 阻断 BPE 粘连)
      ▼                                           ▼
    [ 来源 A 真实 IDs ] + [ S ]                 [ 来源 A 真实 IDs ] + [ S ]
```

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

## §3 · 跑完第 2 轮，训练端怎么退场？—— 把图二的 A/B 向右延伸，画清「推理 vs 导出」两层

原稿 §3 的问题有两个：一是符号突然从 64, 65 / 370 切回 call / done，和前文脱节；二是“推理回退”和“导出拆段”两层关系在图里不够直白。

图六 直接把图二的 路径 A 和 路径 B 往右推进半步，让读者亲眼看到图一里的 logprob₁, logprob₂ 最终落在哪、断链时为什么必须拆 Sample：

```text
    【路径 A · TITO 续接成功】
      推理侧两轮真实序列：
        Round 1: [ P(30) ][ 64 | 65 | E ]                     ← 记下 logprob₁, logprob₂
        Round 2: [ P(30) ][ 64 | 65 | E ][ S("4") ][ O2 ]     ← 记下 O2 的 logprobs
                 └──── 前缀逐位相等 ────┘
                         │ 导出器核对连续性通过 → 合并为 1 条训练 Sample
                         ▼
        Sample 1:  [ P(30) ][ 64 | 65 | E ][ S("4") ][  O2  ]
        loss_mask:   0…0       1    1   1     0…0      1…1
                               └─对齐 R1─┘ (工具结果不计梯度) └─对齐 R2─┘

    【路径 B · 安检未通过，推理回退到全量 rendered】
      推理侧两轮真实序列（两种典型回退）：
        Round 1: [ P(30) ][ 64 | 65 | E ]
        Round 2: [ 摘要  ][ S("4") ][ O2 ]                    ← B1: Compact 摘要替换
           或    [ P(30) ][ 370 | E ][ S("4") ][ O2 ]         ← B2: 歧义/模板漂移回退
                 └─── 与 Round 1 真实序列不等 ───┘
                         │ 导出器核对前缀已断 → 不硬拼，按连续段拆成独立 Sample
                         ▼
        Sample 1:  [ P(30) ][ 64 | 65 | E ]                   (loss_mask: 0…0 | 1 1 1)
        Sample 2:  [ 摘要 或 P+370+E+S ][ O2 ]                (loss_mask: 0…0 | 1…1)
```

**图六的源码口径（Slime `18868a79`）。** 路径 B 画的是导出器决定切段时的结果。若漂移落在最近一次响应范围内，且本轮输出短于阈值，导出器也可以走 `REALIGN`，按本轮实际 prompt 重建该响应范围，将重建区标为 `mask=0` 后继续累积。图中首轮 prompt 下的零表示这些位置不计损失；实际导出的 `Sample.loss_mask` 从响应区起算，省略首段 prompt。[漂移分类与重对齐](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L194-L250) · [导出字段](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L315-L335)

图下保留原稿对两框架分工的精确说明（Slime 由 TrajectoryManager 事后沿消息树二次核对并做跨叶去重；Dressage
由上游打下显式分段边界标记）。这样就严格守住了“推理选路”与“导出拆段”的两层边界。

- **Slime**：`_session_prompt_ids` 回退只决定把 `rendered` 送进推理，不向 Manager 传回退标记；收尾由 `TrajectoryManager` 沿消息树叶路径**二次核对相邻轮 token 连续性**再决定合并或拆开。如果从同一个 `call` 分叉出两条路径，导出时会做跨叶去重，仅首条路径该节点 `loss_mask=1`，其余路径置 `0`（[两轮用例](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_trajectory_manager_branching.py#L624-L641) · [分支去重实现](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L554-L575) · [分支用例](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_trajectory_manager_branching.py#L811-L835)）。
- **Dressage**：`_build_prompt_tokens` 失败后主动返回 `tito_incremental_tokenization_failed=True`，由父函数立刻在当前步前打下分段边界，收尾按 `lineage` 与边界切段输出（[替换历史用例](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/tests/test_proxy.py#L5407-L5452)）。详细导出泳道见[完整两轮场景 §2.3](../../scenarios/trajectory-management/trajectory-management-mechanism.md#trajectory-export)。

## §4 · 源码落点与架构收束（接回 #1 Agent Harness 与更优解视角）

读完 §0–§3，读者其实会自然产生你上一轮问的那个终极问题：“为什么搞得这么复杂？有没有不用做 §1–§2 的办法？”

所以 §4 可以保留原本极短的源码函数树（把 §1 选候选、§2 切后缀、§3 导出拆段钉回 Slime 和 Dressage 的 3
个函数），再把最后的跨框架表扩成 3 行架构视角收束（严守证据边界，标明已核实 vs 对照方向）：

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

```text
   控制循环的方式（接 #1）                           │ §1–§2 还要做多少活？                 │ 仍绝对省不掉的边界（§3）
  ───────────────────────────────────────────────────┼──────────────────────────────────────┼───────────────────────────────────────
   黑盒外部 CLI + 文本代理（已核实：Slime 18868a79 / │ 全套都要做：消息反查历史 + 防歧义 +  │ Compact / 改写历史 /
   Dressage 3e3142fe）                               │ 模板校验 + 切口/做差                 │ 漂移时必须切段导出
   协议透传状态句柄 / 游标（工程演进方向，如         │ 可省去线性扫历史与 <think>           │ 同上，历史一旦被改写仍需切段
   previous_response_id 或透传 token_ids）           │ 歧义猜测，但仍需防旧消息被篡改       │
   框架内自持 Token 循环（对照方向：如 verl 连续     │ 直接在 token 空间累加，省去 §1       │ 仍需守住模板前缀单调性（如
   token 演进）                                      │ 反查与 §2 切口                       │ preserve_thinking）与 Compact 切段
```

表中黑盒代理一行概括两仓共同面对的问题。Slime 显式检查同一可见历史中的 ID 歧义；Dressage 按路由选取基础步骤。漂移后的 Slime 导出条件见图六的源码口径。

待按需核对源码的跨仓 PR 索引：[Slime #133](https://github.com/THUDM/slime/pull/133) · [SkyRL #152](https://github.com/skyrl-project/SkyRL/pull/152) / [#260](https://github.com/skyrl-project/SkyRL/pull/260) · [verl #2759](https://github.com/verl-project/verl/pull/2759) / [#6779](https://github.com/verl-project/verl/pull/6779) / [#6804](https://github.com/verl-project/verl/pull/6804) / [#8463](https://github.com/verl-project/verl/pull/8463) · [Miles #502](https://github.com/radixark/miles/pull/502) · [Prime-RL #1847](https://github.com/PrimeIntellect-ai/prime-rl/pull/1847)。

**证据边界。** 本篇代码摘录、行号与数字对照依据 Slime `18868a79`、Dressage `3e3142fe` 固定提交的静态源码及既有本地 Qwen tokenizer 局部验证；其余框架仅列对照方向与 PR 索引，待按需核对具体提交源码。

### 这套改法改动最小、收益最大的 3 个点

1. 图一、图二一字不动，§1–§3 的 4 张图全沿用同一组数字（P(30)、64/65 vs 370、E、"4"、│），读者不用在章节间重新建立心智映射；
2. 每节只放一张高信息密度的核心图（漏斗 → 标尺 → 并排对照 → 两层导出），消灭原稿里“§1 只有大表、§2.1 和 §2.2 画风割裂、§3
换了例子”的断层；
3. §4 自然回答“为什么这么绕、什么条件下能省掉”，把单点技巧升维回 Post-Training Infra 的架构权衡。
