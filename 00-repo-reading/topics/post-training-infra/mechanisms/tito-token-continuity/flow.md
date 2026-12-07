# TITO · 阅读交流记录

[专题入口](README.md) · [两轮场景](../../scenarios/trajectory-management/README.md)

## 2026-12-06 · 从场景迁移接到第二轮输入

**用户**

> 好的，我们现在把这个 walkthrough 牵引一下，然后同时建立起来这个 token in token out 跟进入的题，然后我们来精读一下这边 token in token out 的部分。

**助手进度**

> 我会把两轮 walkthrough 迁到 `scenarios/trajectory-management/`，同时建好 #3 TITO 的独立入口并更新导航。精读从一个具体问题开始：第二轮请求带回工具结果时，Slime 怎样保住第一轮实际采样的 token IDs？

**助手确认迁移范围**

> 现有网页入口的 readingSource 也指向旧目录。你之前明确要求不操作 Hugo；本轮是否允许只改网页 Markdown 里的这一行路径，让迁移后原入口仍有效？

**用户**

> 只迁本地材料，保留网页旧引用

**助手进度**

> 按你的选择，本轮只迁本地材料。TITO 精读会按 `repo-reading-scope` 的方法收在一个函数上：`_session_prompt_ids`。我核对了场景使用的提交，发现它会先编码整条新请求，再判断能否用第一轮真实采样的 IDs 替换历史前缀；这个区别会写进入口页。

**助手回复**

````text
已经完成本地迁移，两条阅读路径现在可以分别进入：

- **看完整两轮任务**：进入 [Trajectory Management walkthrough](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/scenarios/trajectory-management/README.md)。正文、6 张 SVG、原图稿和两份框架报告均按原样保留。
- **只精读 token 续接**：进入 [#3 TITO 独立专题](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/tito-token-continuity/README.md)。总表、机制对照和阅读清单已切到新入口，6 项导航测试通过。按你的选择，网页仍引用旧路径。

**第一处精读只看一个问题：第二轮来了工具结果 `"4"`，模型看到的历史 token 究竟从哪里来？**

第一轮结束时，Slime 已留下两段真实 ID：当时喂给模型的 `turn.prompt_ids`，以及模型实际生成工具调用的 `turn.output_ids`。第二轮，CLI 发回的是消息。Adapter 先把整条新请求编码成 `rendered`，再查缓存：如果消息前缀、工具定义和结束边界都匹配，而且 token 历史唯一，就执行这行：

```python
return turn.prompt_ids + turn.output_ids + rendered[end + 1:]
```

**前两段拿回第一轮的原始 ID；最后一段才取自第二轮的新请求**，其中包含工具结果及模板分隔符。如果 CLI 把旧历史换成了摘要，没有可信候选，函数就返回整条 `rendered`。[Slime 固定提交的拼接与回退](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L93-L136)

最值得接着读的是原仓测试里的两个断言：**同一段可见对话，直接重新编码得到的前缀和第一轮真实 ID 不同；经过 TITO 续接后，第二轮输入的前缀和第一轮真实 ID 逐个相等。** 这就是本轮要验证的“连续”。[对照断言](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_prompt_continuity.py#L80-L92)
````

## 2026-12-06 · 落地轻量机制工作流，生成 TITO 机制主文第一版

**用户**

> 好的，那么我们是否已经完成了对 Agent Sendbox Harness 这一部分的理解和具体内容？现在，我们打算继续探索 TokenIn 和 TokenOut 的连续性。目前，我们应该需要做什么呢？我在想，或者说，我们是否可以从 Agent Sendbox Harness 过去的具体的这个 Round 当中获取一些经验？我们应该需要如何考虑修改之前这样的 workflow 呢？

**助手要点**

> 从 `#1 Agent Sandbox Harness` 沉淀出 4 条经验并收束为「横向机制 4 步轻量 Workflow」：Step 1 定轻锚点（不先铺 9 仓报告）→ Step 2 最小图解 + 短关键代码/断言 + 交互带读 → Step 3 按需补 1 个对立实现对照（聚焦机制直接收在同一篇主文里）→ Step 4 闭卷 3 问验收。

**用户**

> 好的，我觉得不错。然后，先开始生成这个第一版的 Token inToken out Tenuity 的部分吧

**本轮产出**

- 新建 [tito-token-continuity-mechanism.md](tito-token-continuity-mechanism.md)（第一版草稿）：围绕同一例子 `P → call → "4" → done` 组织 4 个部分——Token 轨对齐对比与 3 行 CPU 单测断言、Slime `18868a79` `_session_prompt_ids` 7 步连续检查及 `anchor` 切口替换、Dressage `3e3142fe` `_tokenize_rendered_suffix` 模板文本做差裁剪源码、续接成功 vs 断链切段的 `loss_mask` 归属与 `#1 Agent Harness` 串联对照。
- 更新 [README.md](README.md)：收敛为轻量专题导航页，直接关联既有的 Slime / Dressage 固定版本报告，暂不另建 `implementations/` 与九仓 `reports/`。
- 当前状态：第 1 版机制主文待用户审阅，尚未开始 Step 2 的逐项带读问答与个人闭卷验收，不计为已掌握或 `published`。

## 2026-12-06 · 审阅 TITO 主图的前缀、切口与回退

**用户**

> 能否看一下这边 token in token out 部分的这个 mechanism 当中，那这里的图是否也有哪些地方出现问题？如果是你的话，你会怎样进行修改？

**助手进度**

> 我会对照 TITO 专题现在的图、两轮 walkthrough 和固定版本源码，看看图里哪些箭头容易让人误解，再在终端给你一版可对照的改稿。

**助手回复（终端预览）**

````text
我会保留当前主文最好的部分：**把两轮 token 排在一起，再用测试断言验证前缀逐个相等。** TITO 这一篇适合用 **token 序列对齐图**做主图。#1 Agent Harness 用泳道图，是因为要追“谁在等谁”；#3 要看清的是另一件事：**第二轮输入的左半段从哪里拿，右半段从哪里切，两段在什么条件下能接上。**

### 现有图里，两处最值得改

1. **首图的“只新编增量后缀”会让人误读 Slime。** 在固定提交 `18868a79` 里，Slime 先编码第二轮的**全部消息**，得到 `rendered`。命中可信历史后，它取回第一轮保存的 IDs，只从 `rendered` **截取新增后缀**。这里“只取后缀”和“只编码后缀”是两种实现。图中的 `prompt_ids` 也应标成“第一轮输入”，`output_ids` 才是“第一轮实际采样的输出”。[当前首图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/tito-token-continuity/tito-token-continuity-mechanism.md:7) · [Slime 的实际拼接](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L93-L136)
2. **第三张图把“输入回退”和“导出两份 Sample”连得太紧。** `_session_prompt_ids` 回退时只决定一件事：这轮把完整的 `rendered` 送去推理。之后 Slime 的 Manager 还会沿消息树的叶路径检查各轮 token 能否合并，再决定导出几份 Sample。“摘要替换后导出两份”可以作为具体例子，图上不应画成每次回退的必然后果。同样，前缀发生偏移意味着**需要重新核对相应位置的 token 与 logprob**；现稿的“全对不上”说得过重。[当前导出图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/tito-token-continuity/tito-token-continuity-mechanism.md:112) · [Slime 的导出判定](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L554-L575)

### 我会换成这样的首图

用一组**教学用 ID**把切口画出来。假设第一轮生成的调用含有客户端回传时省略的内容，`99` 是本例的消息结束标记。`40, 41` 简写工具结果 `"4"` 和下一轮模板后缀；这些数字不代表真实词表编号。

```text
1. Saved after round 1
   prompt_ids     output_ids
   [10, 11]     + [70, 71, 99]
   original = [10, 11, 70, 71, 99]

2. Render all messages from round 2
   rendered = [10, 11, 80, 99 | 40, 41]
                           end   new suffix

3. If the cached history and splice boundary are verified
   next_prompt = [10, 11, 70, 71, 99 | 40, 41]
                  <--- from round 1 --->   <- from rendered ->

   If no candidate passes
   next_prompt = [10, 11, 80, 99 | 40, 41]
                  <--- use all of rendered --->
```

**这张图最值得看的是两个 `99` 的位置。** 第一轮保存的历史有 **5 个 ID**；第二轮重新渲染出来的可见历史只有 **4 个 ID**。因此，不能拿旧历史的长度 5 去切新序列，那样会连工具后缀里的 `40` 都跳过。Slime 在**本轮渲染序列**里验证切口 `end`，然后拼回**上轮保存的真实前缀**。图下只需放决定结果的这一行：

```python
return turn.prompt_ids + turn.output_ids + rendered[end + 1:]
```

原仓测试恰好能给图作证：在那个特定用例中，直接重新编码所得前缀与 `original` 不同，而 `next_prompt[:len(original)] == original`。这样读者能把等号两侧直接指回图上的两行。[原仓前缀及后缀断言](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_prompt_continuity.py#L80-L92)

### 第二张图只比较“后缀怎样得到”

| 同一个问题 | Slime | Dressage 的 Qwen35 TITO 路径 |
|---|---|---|
| 历史 IDs 从哪里取？ | 从当前会话中匹配且无歧义的 `prefix.turn` 取 | 先选定基础步骤，再取对应分支快照或 lineage 的 token 前缀 |
| 新后缀怎么得到？ | 编码完整新请求，在 **token 序列**里验证切口，取 `rendered[end + 1:]` | 按新增消息段渲染对照文本，验证 `startswith` 后，在**文本**里截出后缀再编码；另处理下一轮生成提示和必要的边界换行 |
| 接不上怎么办？ | 继续检查其他候选；全部失败才返回完整 `rendered` | 增量合并抛异常时走完整分词；有基础步骤时，调用方会标记分段边界 |

[Dressage 的后缀编码与边界换行](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/tito/tito_tokenizer.py#L112-L213) · [合并失败后的处理](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L1697-L1732)

**最终顺序我会定为：一张 ID 拼接图 → 一行真实返回代码和原仓断言 → Slime / Dressage 后缀对照。** 原来的七步检查折叠成“为什么这个候选能安全拼接”；`loss_mask` 和样本数放到[完整 walkthrough 的样本导出小节](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/scenarios/trajectory-management/trajectory-management-mechanism.md:341)。主文读完最该记住的是：**旧 IDs 决定要保住什么，本轮渲染决定从哪里接上新内容。**

本轮仅审阅和预览，机制正文尚未修改。
````

## 2026-12-06 · 第二轮重新编码的对象从哪里来

**用户**

`````text
你的直觉非常准。回头看                                                                                                 
  00-repo-reading/topics/post-training-infra/mechanisms/tito-token-continuity/tito-token-continuity-mechanism.md:7-20    
  开篇这张图，它只摆出了“错的结果”和“对的结果”，却把“token 到底是怎么一步步变坏的，以及变坏后为什么会卡死 RL             
  训练”整个跳过去了。                                                                                                    
  
  具体有 4 处硬伤：                                                                                                      
  ──────
  1. 跳过了“怎么变坏的”因果链路（有损文本往返没画出来）                                                                  
  
  图里第 1 排刚画完“第 1 轮真实采样 original”，空了一行，第 2 排就突然跳出“朴素重编码 canonical                          
  坏掉了”。读者自然会问：明明模型刚才吐出来的就是好好的 output_ids，是谁把它弄坏的？                                     
  
  漏掉的是传统 Chat API 强行绕的那一圈 「Token → 文本/JSON → CLI 裁剪 → 文本 → 重新 Tokenize」有损往返：                 
  
  1. 推理引擎吐出的是整数 ID 序列 O1（含 <think>、原始空白、原始 BPE 切分），RL 同时把每个 ID 的采样 logprob             
  记在这串整数上；                                                                                                       
  2. 往外发给 CLI 必须降维成文本/JSON：Adapter 先 decode 再解析出 reasoning / text / tool_calls；CLI                     
  收到后按自己的消息历史保存——通常会剥离隐藏 <think>，或对工具参数的 JSON 做重新序列化（空格、换行、键序变化）；         
  3. 第 2 轮 CLI 发回的只是文本消息 [P, call, 4]：框架若直接重套 chat_template + tokenizer.                              
  encode()，就会发生二次分词（retokenization），得到另一串整数 O1'。                                                     
  ──────
  2. 用抽象名词代替了具体变化（看不出 ID 到底哪里错位）                                                                  
  
  第 2 排只写了一串概念标签：[ 隐藏 think 丢失 / Tool JSON 重排 / BPE 跨边界重切 ]，没有给出“同一段内容绕一圈后，底层    
  token 编号怎么变了”的实感。其实三种触发机制对应三种不同层次的变形：                                                    
  
  • 内容丢失：第 1 轮生成了 <think>算2+2</think> + call，CLI 只回传 call，O1' 直接少了一大截 token；                     
  • 格式微变：原生成是 {"code":"print(2+2)"}，JSON 解析再回传变成 {"code": "print(2 + 2)"}，哪怕语义完全一样，切出的     
  token ID 序列已经不同；                                                                                                
  • BPE 非单射 / 模板上下文敏感：哪怕一字不改，decode(ids) 再 encode(text) 也未必还原原 ID（例如模型采样时分两步吐出     
  [id("a"), id("b")]，合并后重分词可能塌缩成单个 [id("ab")]）；另外像 Qwen                                               
  默认模板，后面多一条消息就会顺带改写前面旧轮次的渲染格式。                                                             
  ──────
  3. 最关键的一步跳太快：没讲清为什么这在 RL 里是“两头死局”                                                              
  
  图里只用半句话带过：▲ 前缀编号一旦错位，旧 logprob 与训练 mask 全对不上。这句话没有说透为什么不能“第 2                 
  轮照常重编码去推理，最后训练时再拿第 1 轮的 O1 拼起来”——而这恰恰是非要叫 Token-In / Token-Out、必须在第 2              
  轮推理前就锁死前缀的根本原因：                                                                                         
  
  假设第 1 轮真实采样出了 O1，而第 2 轮推理时误把重编码后的 O1' 喂给了模型，让模型生成了                                 
  O2（done）。等任务结束要把两轮拼成一条训练序列时，训练端会立刻陷入两头死局：                                           
  
  • 如果拿 [P, O1', 4, O2] 去训练：O1' 里的 token 根本不是第 1 轮实际采样出来的（长度、编号都变了），第 1 轮记下的       
  logprob 根本对不上位置，梯度算在了模型没采过的 token 上；                                                              
  • 如果硬换回 [P, O1, 4, O2] 去训练：第 1 轮对上了，但第 2 轮的 O2 当初推理时是在 O1' 条件下生成出来的，训练端却强行在  
  O1 条件下重算 O2 的概率——推理上下文和训练上下文分裂（顺带还会把推理引擎按 token ID 前缀匹配的 Prefix/Radix Cache       
  直接打穿）。                                                                                                           
  
  所以唯一的解法，就是不能等训练时再补救，必须在第 2 轮进入推理引擎之前（Token-In）就把第 1 轮吐出的原装 O1（Token-      
  Out）直接塞回去，让第 2 轮的 O2 从一开始就长在真正的 O1 后面。                                                         
  ──────
  4. 图里第 2 排的对齐标线本身也画错了范围                                                                               
  
  看原图第 13–14 行：                                                                                                    
  
      [ P ][ 隐藏 think 丢失 / Tool JSON 重排 / BPE 跨边界重切 ][ "4" + 模板 ]                                           
      └────────────────── canonical[:len(original)] != original ───────────────┘
  
  • 这根底部括号一路画到了 [ "4" + 模板 ] 最右端，视觉上像是把整条消息当成了 canonical[:len(original)]，和第 3           
  排只括前两段的标线对不上；                                                                                             
  • 更准确的表现方式，其实是把 O1' 画得与 O1 长度/切分不同，一眼看出按 len(original) 切片时会错位（甚至吞进后面的 "4"）。
  ──────
  总结：这张图真正缺的是下面这一段因果骨架（仅终端示意，未改任何文件）                                                   
  
    第 1 轮推理：  P ──► 模型采样出整数 O1（并记录 O1 每个 token 的 logprob）                                            
                             │
                             ▼  [有损文本往返] decode → JSON 解析 → CLI 删 <think>/改空格 → 第 2 轮回传文本              
                             ▼  [朴素二次分词] apply_chat_template + encode ──► 得到变形前缀 O1' (≠ O1)                  
                             │
    第 2 轮推理：  喂入 [P, O1', 4] ──► 模型在 O1' 条件下生成 O2                                                         
                             │
                             ▼  收尾拼训练样本时陷入死局：                                                               
                                · 训 [P, O1', 4, O2] ──► O1' ≠ 真实采样，第 1 轮 logprob 错位                            
                                · 训 [P, O1,  4, O2] ──► O2 当时看的是 O1'，第 2 轮训推上下文不一致                      
  
    因此必须做 TITO（第 2 轮推理前就止损）：                                                                             
    第 2 轮推理前直接喂入 [P, O1(原装), 4] ──► O2 从一开始就长在真实 O1 后面 ──► 整条轨迹天然对齐                        
  
  本次只做诊断和说明，没有修改任何文件。你看看这 4                                                                       
  点是不是正好戳中你刚才觉得“没讲透”的地方？如果对味，你决定要不要按这个因果骨架重画开篇图，还是先顺着这个认知继续核对 §1
  / §2。                                                                                                                 

这里是 Codex 的建议，我觉得这边主要的问题是 Incode 和 Dcode 的过程中哪里出现了某种问题。修改是这个对吧？
`````

**助手进度**

`````text
我会用 Slime 的固定版本用例核对一下：第一轮保存了什么，第二轮重新编码的又是什么。这个区别能定位图里真正缺的那一步。
`````

**助手回复**

`````text
**对，开篇图最该补的是 `decode` 到下一轮 `encode` 之间发生了什么。** 更精确地说，两次操作处理的对象已经不同了：第一轮 `decode` 的是模型实际采样的 token IDs；第二轮 `encode` 的是客户端回传的消息经过 chat template 后得到的文本。中间一旦少了内容或换了写法，即使用同一个 tokenizer，也可能得到不同的 ID 序列。

Slime 的测试给了一个很直观的例子。它构造的第一轮输出包含推理文字、`Reading.` 和结束标记，但消息历史里的 assistant 内容只保存了 `"Reading."`。第二轮再把这份历史和工具结果一起编码，编码器当然无法从 `"Reading."` 猜回省略的推理文字。**第一轮保存的 IDs 仍然完好；发生变化的是根据回传消息重建出来的那份前缀。** [测试怎样构造两份数据](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_prompt_continuity.py#L54-L60)

我会把首图改成从同一份输出分出的两条路：

```text
round 1: sampled output_ids
             |
             +-- save IDs + logprobs ----------------------> original history
             |
             +-- decode -> API reply -> visible messages
                          -> round 2 chat template + encode -> rebuilt history
```

图下再接一句训练上的后果：**若第二轮在重建前缀上生成了 `done`，收尾时才换回原始前缀，就改变了 `done` 当初生成时的条件。** 所以，要把这两轮作为一条前缀严格连续的轨迹，Slime 在**第二轮推理之前**就做选择：历史和切口校验成功，用保存的 `prompt_ids + output_ids` 接上新后缀；无法确认，则使用本轮完整编码，后续由导出逻辑处理。[Slime 的拼接与回退](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L93-L136)

因此我会先改**开篇的因果图**，保留 §1 / §2 的实现对照。“卡死 RL 训练”也应收准为“无法直接把两轮拼成一条严格对齐的训练轨迹”。本轮只确认改法，机制正文尚未改动。
`````

## 2026-12-06 · 先解释有损往返，再进入 Slime 和 Dressage

**用户**

````text
那么，请看一下，我觉得首先需要给出的是具体的情况，下面到底是哪里出错了。然后，为什么在 encode、decode 之后，重新在 decode 之后在 encode 会出问题？我觉得这里是需要好好考量的内容，对吧？因为一定是发现了之前的 context 哪些地方用不上了，那么才会考虑这样的去生成新的东西，或者说需要单独去做这一步。所以说，按照这样子来看的话，那在看具体的 Slime 和 Dressage 之前，应该首先先把这里的机制给讲清楚。
如果要讲清楚这样一个机制，你会考虑怎么做？
````

**助手进度**

````text
我会把例子停在第二轮请求送进模型之前，对照两份数据：第一轮实际生成的 IDs，以及第二轮从可见消息重建的 IDs。这样能指出差异从哪里开始，再解释为什么需要 TITO。
````

**助手回复**

````text
对。**在讲 Slime 和 Dressage 之前，应该先让读者亲眼看到一次“对话接上了，但 token 历史没接上”。** 我会用一个具体例子讲透，再给 TITO 下定义。

## 1. 先指出哪里出了问题

假设第一轮模型读文件，对外显示 **`Reading.`**。测试里构造的原始输出还包含一段推理文字、空白和结束标记。此时系统手里有两份东西：

| 在哪里看 | 实际保存了什么 |
|---|---|
| 推理侧的第一轮记录 | 原始 `output_ids`，其中包括那段推理文字，以及各输出 token 当时的采样 logprob |
| 客户端的对话历史 | 一条 assistant 消息，内容只有 `"Reading."` |

第二轮，工具返回文件内容，客户端把对话发回来。从人的角度看，对话很连贯：“我去读文件”→“这是文件内容”。**出错的具体位置，是框架把这份可见历史重新编码，然后把得到的前缀当成第一轮实际生成过的前缀。** 原仓用例正好验证了这两份 IDs 在这个例子里不同。[用例构造的原始输出与可见消息](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_prompt_continuity.py#L54-L60) · [对照断言](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_prompt_continuity.py#L80-L92)

## 2. 为什么 decode 之后再 encode，拿不回原来的 IDs？

最直观的解释是：**两段不同的原始输出，可以留下完全相同的一条可见消息。**

```text
original output A: [reasoning A] [Reading.] [end]  --+
                                                     +--> visible message: "Reading."
original output B: [reasoning B] [Reading.] [end]  --+
```

现在只把右边的 `"Reading."` 交给 tokenizer。它可以把这句话编码得完全正确，但凭这句话，**它怎么知道左边当初是 A 还是 B？** 信息是在“原始输出 → 结构化回复 → 客户端保留的消息”这段路上减少的。第二轮 `encode` 接收到的数据已经变了。

即使文本一个字没少，也还有另一种可能：若词表同时允许 `"a"`、`"b"` 和 `"ab"`，模型先后采样两个 token 可以解码成 `"ab"`，而 tokenizer 重新编码这串字符时可能选一个 token。**相同文本足以阅读，精确重现采样过程还需要原来的 token 切分。** 首屏把“可见消息丢了信息”讲清，这个切分例子放旁注就够了。

## 3. 为什么要在第二轮推理之前处理？

这里我会稍微修正你说的“之前的 context 用不上了”：**第一轮保存的原始 IDs 恰恰还用得上。失去的是仅凭客户端消息还原它们的能力。**

假如第二轮已经在重建前缀 `O1'` 上生成了 `done`，收尾时才把前缀换回原始 `O1`，训练记录就会写成“模型看了 `O1` 后生成 `done`”。可它当时实际看到的是 `O1'`。这就是为什么，要把两轮保存在**同一条严格连续的训练轨迹**里，修复点应放在第二轮模型调用之前。

```text
round 1 saved:   [ P IDs ][ sampled O1 IDs ]
round 2 input:   [ P IDs ][ sampled O1 IDs ][ tool result + template suffix ]
                 <------ reuse exactly ----> <--------- append new --------->
```

到这里才引出 **TITO**：**上一轮输出以原始 IDs 保存。下一轮先确认客户端发回的确实是这段历史，再复用这些 IDs，只接入本轮新增的后缀。** 如果 CLI 已把历史换成摘要，或者同一份可见历史能匹配 A、B 两份不同的 token 记录，就没有依据任选一份旧前缀。此时按当前消息构建输入，保留这条边界，后续再决定怎样导出训练样本。[歧义回退用例](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_prompt_continuity.py#L137-L150)

**所以我会把主文开头改成这个顺序：一次真实差异 → 为什么无法逆推 → 为什么必须在下一轮输入处处理 → TITO 的最小拼接图。** 然后才让 Slime 和 Dressage 回答两个实现问题：**怎么确认是哪份旧历史？怎么找到新后缀的切口？** 这样读者先知道这一步为什么值得存在，再去读那七项检查，就有了明确的目的。
````

## 2026-12-06 · 原文未变时的重新分词

**用户**

````text
这里不是应该是原本的文字。如果再重新 encode 了之后，原本如果重新全量 encode 了之后，反而是会发现一些编码可能对不上，一些 token 重新组合了吗？
你会如何考虑先把这边的 Mechanism 这条路讲清楚？
````

**助手进度**

````text
我会先验证你说的这个情况：文字完全相同，模型当时采样的两个 token，重新编码后能不能合成一个。这样可以把 token 边界变化和客户端删减文字这两件事分开讲。
````

**助手回复**

````text
对，你抓到的是更基础的问题：**即使原文一个字都没变，重新全量 encode 时，原来的几个 token 也可能被组合成另一个 token。** 我上一版先讲“客户端省略推理文字”，容易让人以为只有丢了文字才需要 TITO。我会把“文字完全相同，token 边界却变了”放在主文第一屏。

### 先让读者看见一次真的差异

我用本地固定版本的 **Qwen2.5-0.5B-Instruct tokenizer** 做了一个最小验证。起始序列是手工构造的两个合法 token，模拟模型先生成 `a`、再生成 `b`；下面的 decode 和 encode 结果是实际运行得到的：

```text
original IDs     [64, 65]     -> decode -> "ab"
same text        "ab"         -> encode -> [370]
rebuilt IDs      [370]        -> decode -> "ab"
```

**两次看到的都是 `"ab"`。差别在于：原来生成了两步，重新编码只得到一步。** 为什么会这样？模型生成时每一步从词表里选一个 ID，它可以先选 `a` 再选 `b`。tokenizer 重新编码时，输入只有完整字符串 `"ab"`，会按照自己的分词规则选中词表里的 `ab`。两个字符之间原来有一道 **token 边界**，decode 出来的字符串里没有记录它。[验证使用的 tokenizer](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/blob/7ae557604adf67be50417f59c2c2f167def9a775/tokenizer.json)

### 再把这个差异放回两轮 RL 任务

假设第一轮实际生成的是 `[64, 65]`。采样器记录了两个 logprob：第一个对应选中 `64`，第二个对应**已经选中 `64` 之后**再选中 `65`。第二轮，客户端原样带回 `"ab"`，并追加工具结果。如果直接重编码整份消息，在这个例子里，历史回答会变成 `[370]`。这时有两个具体问题：

- 第一轮留下的是两次采样的记录，无法把它们直接当作一次选中 `370` 的 logprob。
- 如果第二轮已经看着 `[370]` 生成了新回答，等训练时才把历史改回 `[64, 65]`，就改变了第二轮实际使用的条件。

**这才引出 TITO 的那一步：第一轮保存实际生成的 IDs；第二轮确认历史确实接得上以后，复用那串 IDs，再接上工具结果和模板后缀。** 对这个例子，第二轮保住的是 `[64, 65]`。如果历史已换成摘要或候选有歧义，就按当前消息构造输入。Slime 的具体做法是先完整编码本轮请求，再从中截取经过验证的新后缀。[Slime 的拼接与回退](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L93-L136)

我会把机制主线写成 **同一文字的两种 ID 序列 → 原采样记录为什么对不上 → 为什么要在第二轮推理前保住旧 IDs → Slime 和 Dressage 各自怎样找切口**。客户端省略推理文字、JSON 重排、模板变化都放到后面作为其他触发条件。这样开头只靠 `"ab"` 两个字符，就能把 TITO 为什么存在讲清楚。
````

## 2026-12-06 · 把同一文字的两种编码接到 Slime 的候选校验

**用户**

````text
好的，我觉得第一部分可以按照这样子来进行修改：考虑一下 Slime 整条编码在逐官教验后选择之前的内容，考虑怎样把这里的真实差异做对应的牵引直接接上去。
给出一张更好理解的图
````

**助手进度**

````text
我会把开篇改成一张连贯的图：先让读者看到同一个 `"ab"` 怎样从 `[64, 65]` 变成 `[370]`，再沿着第二轮请求看 Slime 为什么先全量编码、校验后又从缓存取回旧 IDs。
````

**助手回复**

````text
已改好 [TITO 主文开篇](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/tito-token-continuity/tito-token-continuity-mechanism.md:5)。现在先看同一个 `"ab"` 怎样产生两份不同的历史，再进入 Slime 的候选校验。

```text
round 1   [64, 65] -- decode --> "ab"
          saved history:         [ P, 64, 65, E ]

round 2   "ab" + tool result "4" -- encode full chat --> [ P, 370, E | S ]

          candidate verified:    [ P, 64, 65, E | S ]
          no candidate passes:   [ P, 370, E | S ]
```

这里 `P` 是第一轮输入，`E` 是消息结束标记，`S` 是工具结果和下一轮模板后缀。**最值得看的是两个 `E`：同样的文字，第一轮用了两个 token，第二轮重编码只用了一个，所以切口的位置也变了。**

我用固定版本 Qwen tokenizer 和 Slime 的 `_session_prompt_ids` 做了局部验证：本例里旧历史长 **33** 个 ID，而新后缀从 `rendered[32:]` 开始。拿旧长度去切，会跳过后缀开头的换行。Slime 因此要做两个判断：**从本轮全量编码里确定切口，从已校验的旧记录里取回真实前缀。** [固定提交源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L127-L136)

首轮 IDs 为手工构造，编码、成功拼接和歧义回退均在本地实际验证。七步源码检查已折叠在主图下面，6 项阅读清单测试通过。
````

## 2026-12-06 · 修订开篇标尺、Dressage BPE 前提、导出分层与跨仓表

**用户**

> 看下当前的 Token in token out continuity 这个机制还有哪些地方存在什么问题
> 你会考虑如何修改吗？
> 好的，那么请修改这里的内容，按照你说的四项进行对应的改动。

**本轮修订**

- 更新 [tito-token-continuity-mechanism.md](tito-token-continuity-mechanism.md)：
  1. 开篇图补齐 `P(30)` 与 `len = 33`、把 `end = 31` 精确对准 `E` 下方、解释 `rendered[32:]` 由来，补充推理侧 Prefix/Radix Cache 分叉失效联动，并标注 `"Reading."` CPU 单测与 `Qwen3.6` 局部验证为独立验证；
  2. §2 将对照框改为 3 行取舍表，补充 Dressage 以特殊结束 token 隔离 BPE 合并与 `Qwen35TITOTokenizer` 按模型族定制、`base_messages` 占位的前提说明；
  3. §3 拆清“输入回退”与“收尾切段”两层职责，同时展示摘要替换（B1）与歧义/漂移回退（B2），并区分 Slime 的 Manager 二次核对与 Dressage 的显式失败标记；
  4. §4 修复跨框架对照表列错位，仅保留已核实或明确对照方向的两行，将未逐行核实的跨仓 PR 线索单列至表下。
- 更新 [README.md](README.md)：在停止位置补入 `#2 Prefix Cache` 衔接链接。
- 当前状态：完成第 2 轮修订，尚未记录个人闭卷验收。

## 2026-12-06 · 哪些上下文仍可续接

**用户**

````text
我的理解是，这里的 token in token out 并不是只有这么简单。因为大多数情况下，问题只出现在 encode 和 decode 这边，但还有一些隐藏的问题。

可能是假设 Cloud Code 这边的这部分 message 全量被 compact 了，或者说在对应的 message 当中，哪一些地方出现了对应的问题。那么在这样的一个角度下，原本的全量 message 没有办法直接进行对应的调用。

那么如果是这样的话，就不能单单只是把 tool result decode 的内容直接加在对应的原始 token 的后面，这样简单。这是我的理解。
````

**助手进度**

````text
我会对照 Slime 固定版本里两个具体用例：只追加工具结果，以及用摘要替换原历史。它们正好能说明什么时候可以拼、什么时候应该放弃旧前缀。
````

**助手回复**

````text
**对。你抓到的是比 encode/decode 更前面的一层：框架手里虽然保存着旧 token，但这次请求还要不要沿用那段历史？** `"ab"` 的例子讲的是“文字没变，token 切分变了”；Claude Code 的 compaction 还可能让**本轮实际传给模型的上下文也变了**。

沿用同一轮工具调用。第一轮提示是 `P`，模型生成 `call`，工具随后返回文本 `"4"`。第二轮可能有三种情况：

| 第二轮实际发来的消息 | Slime 应怎样构造输入？ |
|---|---|
| **只在原历史后追加**：`[P, call, "4"]` | 如果 `[P, call]` 匹配唯一的已完成记录，工具定义一致，模板切口也通过校验，就复用该轮的真实 IDs，再接入新后缀。 |
| **CLI 已把历史压缩成摘要**：例如只发 `[summary]` | 即使 `session_id` 相同，缓存里的 `[P, call]` 也不是这次请求的前缀。强行拼回去会把 CLI 已经移出上下文的内容重新喂给模型。没有其他可信候选时，Slime 用本次摘要消息的完整编码继续推理。[摘要替换用例](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_prompt_continuity.py#L99-L121) |
| **可见消息相同，但缓存里有两份不同的 token 历史** | 例如两轮对外都显示 `Reading.`，隐藏推理却不同。仅凭回传文字选不出哪份记录属于这次请求。Slime 跳过有歧义的候选，继续检查其他候选；全部不通过才回退。[歧义用例](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_prompt_continuity.py#L137-L150) |

你最后一句也对，只要把数据方向再说准一点：**工具返回的是文本 `"4"`；要接到旧 IDs 后面的是经过模板编码的后缀 IDs。** 后缀里除了工具输出，还有换行、工具角色和下一轮生成提示。Slime 先完整编码当前请求，再从验证过的切口提取这一段。[原仓对后缀内容的断言](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_prompt_continuity.py#L83-L92)

所以我会把首图中间的判断直接写成这句话：**“这次请求仍在延长哪一段可以唯一确认的历史？”** 能确认，再问“从哪里切出新后缀”；确认不了，就按当前请求构造输入。这样一来，重分词解释了**为什么值得保住旧 IDs**，compaction 和歧义解释了**为什么有时必须放弃复用**。
````

## 2026-12-06 · 用分支、歧义和模板边界组织四节精读

**用户**

````text
完全对，你这一步直接抓到了 TITO 真正的工程难点。                                                                       
  
  顺手只微调一个词：工具结果回来时本来是文本，拼到原始 token 后面要做的是 encode（文本转 token ID），不是                
  decode。除这个小口误外，你的判断一针见血——如果外部 Agent 永远只在历史末尾“纯追加”一条工具结果，TITO 确实只要一行       
  old_ids + encode(suffix) 就完事了；真正把 TITO 变复杂的，正是像 Claude Code 这样的外部 Agent 会打破“纯追加”假设。      
  
  把你说的“隐藏问题”摊开，实际上对应 4 种绝不能直接往旧 token 后面粘的情况：                                             
  
  1. 全量 Compact（你点出的最典型场景）：Claude Code 上下文满了，把前几十轮压缩成一条 [summary]                          
  发回来。此时旧历史已经不在这次请求里了，如果还硬把旧 token 塞回去，模型看到的上下文就和 Claude Code 发来的彻底错位。   
  2. 局部改写 / 截断 / 换配置：Agent 删掉了中间某条过长的工具输出、修改了 system prompt 或增删了 tools                   
  定义，前面整段历史已经不是原来的前缀。                                                                                 
  3. 可见历史歧义：客户端发回的可见消息没变，但会话缓存里这段可见历史曾经对应过两份不同 <think> 的原始                   
  token，仅凭客户端消息根本无法判断该粘在哪一份后面。                                                                    
  4. 模板跨轮回头改写：哪怕 Agent 真的是“纯追加”，某些 chat template（比如 Qwen 默认模板新加一条 user                    
  消息时）也会回头改变前面旧 assistant 消息的渲染格式。                                                                  
  
  所以你再回头看                                                                                                         
  00-repo-reading/topics/post-training-infra/mechanisms/tito-token-continuity/tito-token-continuity-mechanism.md 里的    
  Slime 和 Dressage，就会发现它们 80% 的代码其实都在干两件事，而不是干“拼接”本身：                                       
  
  • 严进（先验明正身，再敢拼接）：Slime 的 prefix.messages == messages[:depth]、tools 一致、歧义检查、anchor             
  模板安检，以及 Dressage 的 _select_route + startswith 校验，本质都是在确认“这确实是原封不动的纯追加”，全通过才拼       
  old_ids + new_suffix。                                                                                                 
  • 安全退场（一旦发现 compact 或任一安检失败，绝不硬粘）：推理侧老老实实对 Claude Code                                  
  发来的新消息做完整重编码；训练收尾时则在这里断开切段（如 Slime 经消息树导出两份 Sample、Dressage 另起 lineage          
  或打分段边界），保证 compact 前后的轨迹各自对齐自己的采样 logprob。                                                    
  ──────
  到这里，你其实已经把 #3 TITO 最核心的机制闭环（为什么单看文本会丢边界 → 为什么不能无脑硬粘 →                           
  什么时候能续接、什么时候必须回退并切段）自己讲通了。       
那么，如果按照这里的解释，是否需要重新构建 SLIME，也就是 1 到 4 的这一系列内容，来解释这里的“工业深水区”？大家到底是怎么做的？
````

**助手进度**

````text
我会把这四种情况逐一对到 Slime 和 Dressage 的固定版本，重点核对两个容易混在一起的问题：一个候选失败后是否还会尝试其他历史，以及推理输入回退后是否一定会导出两个样本。
````

**助手回复**

````text
**需要重排 §1–§4，但开篇的 `"ab"` 图值得保留。** 那张图已经回答“为什么要保存原始 IDs”。接下来要讲的是另一个问题：**手里保存了三轮历史，眼前这个请求究竟能接在哪一轮？选错了，模型就会看到本次请求没有携带的上下文。** 这才是你说的“工业深水区”。

### 我会用一个真实分支用例带出四种风险

Slime 的原仓测试里有个比“直接压成摘要”更能说明问题的例子。第一次工具返回 `left branch`，框架继续生成并存下了更长的历史。随后另一个请求从**同一个工具调用**出发，工具结果却是 `right branch`：

```text
cached:    [P, call] --> "left branch" --> later reply
request:   [P, call] --> "right branch"
reuse:     [P, call]
append:                  "right branch"
```

**两者共享的是 `[P, call]`。** 复制最新缓存会把左分支塞进右分支；直接丢掉全部缓存，又会丢掉本可复用的首轮真实 IDs。Slime 从长到短试候选：较长的左分支不匹配，较短的共同前缀仍可通过。原仓断言明确检查第二轮输入沿用了首轮 IDs、含有 `right branch`，且没有混入 `left branch`。[Slime 的兄弟分支用例](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_prompt_continuity.py#L124-L134)

带着这个例子再读四种风险，每种风险都能对上一个具体检查：

| 本轮发生了什么 | Slime 为什么跳过这个候选 |
|---|---|
| **全量 compact 成摘要** | 旧消息序列已经不是本轮开头。若没有别的候选可用，按摘要请求的完整编码继续。 |
| **局部改写、截断或更换工具定义** | 比较旧消息与 `messages[:depth]`，并核对 `tools`。失效的是这个候选，仍可尝试更短的历史。 |
| **可见历史有歧义** | 相同的消息和工具曾对应两份不同的 ID 历史，无法确定客户端沿用了哪一份。 |
| **消息确实是追加，模板却改写了旧内容** | 单独渲染旧消息得到 `anchor`，核对它是否仍是完整 `rendered` 的开头，再确认消息结束 token 的切口。消息匹配之后还要做这一关。 |

这四项之外，还有一个简单前提：上一轮要正常结束，有实际输出 IDs，最后一个 ID 能提供可信的特殊 token 边界。**一项检查失败执行的是 `continue`；所有候选都走完，才执行 `return rendered`。** [Slime 的完整判断与两个返回出口](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L103-L136)

### §1–§4 我会改成四个工程问题

1. **§1 · Slime 怎样从多个候选里找回可信前缀？** 用上面的左右分支开场，接四种风险表；已有七步源码检查继续折叠。读者先理解为什么要试更短候选，再看条件表达式。
2. **§2 · Dressage 怎样处理同一道分支题？** 它先选基础步骤：命中一条 lineage 的末端就 `append`；命中较早的步骤就从那里 `branch`；找不到合适基础时可新建 lineage。选定以后才取历史 IDs，验证并编码新增后缀。尤其值得保留的差异是：**Slime 对相同可见历史的不同 ID 候选显式拒绝猜测；Dressage 的路由对有效候选按渲染前缀长度、是否末端等条件排序选择。** 两仓解决相近问题，选择候选的规则可以不同。[Dressage 路由选择](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L1000-L1084) · [构造本轮输入](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L1673-L1732)
3. **§3 · 输入已经回退，训练端凭什么切段？** 这是现稿最需要纠正的一节。Slime 的输入函数只返回本轮 IDs；导出时 Manager 另沿消息树检查各轮的实际 token 漂移、分支与共享前缀，再决定怎样组成 Sample。Dressage 若在已有基础步骤上增量合并失败，会先完整分词，再由调用方记下分段边界。**“回退”与“导出恰好两份 Sample”之间不能画一根必然箭头。** [Slime 导出判定](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L554-L575) · [Dressage 登记分段原因](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L2074-L2107)
4. **§4 · 遇到一条可疑轨迹，先查哪三个现场？** 先看客户端本轮实际发来的消息，再看 Adapter/Proxy 实际交给推理引擎的 `input_ids`，最后看导出器把哪些采样 token 放进了哪个 Sample。三处证据分别回答“历史有没有改”“推理时接到了哪里”“训练时怎样计入”。已有函数树留作这三处的源码导航。

我建议主文用 **Slime 讲透候选怎么失效，用 Dressage 对照另一种选路方式**。其余仓库保留为待核对的线索。这样读完能得到一个能用来排障的判断：**先找本轮仍然承认的历史，再决定能复用多少；推理端的选择和训练端的切段分别查证。** 本轮给出的是重构建议，正文尚未改动。
````

## 2026-12-06 · 按「四问因果主线」重构 TITO 主文并记录个人认知

**用户**

> 那么，你会考虑如何重构第 1 到第 4 点吗？请在 Terminal 中给出你的对应方案
> 好的，那么按照你这里的打算，来重构这里的 token in token out 的内容吧。但我其实觉得开头那张图也还好，也挺好的，但它不够完整，它只能解释全量 in code 在 decode 的时候会碰上的工程的具体问题。

**个人认知摘要（对照前文原话，尚待闭卷收口）**

- 已说清的核心逻辑：理解 TITO 并非只做简单的 `old_ids + suffix`；在外部 Agent（如 Claude Code）发生全量 compact 或历史/消息变动时，无法直接拼接旧历史（其中工具文本拼回时应为 `encode` 而非 `decode`，已在交流中澄清）。
- 明确指出的结构不足：认可开篇 `"ab"` 图对说明“全量重编码会在 `decode → encode` 间丢失边界”很有帮助，但指出其只能覆盖前半个问题，尚未在首屏引出“非纯追加场景”。

**本轮重构**

- 重构 [tito-token-continuity-mechanism.md](tito-token-continuity-mechanism.md)：
  1. **开篇双半段视图**：保留 `"ab"`（`[64, 65] → "ab" → [370]`）固定 tokenizer 实测与训练两头死局/Prefix Cache 失效联动，同时在首图并列补齐“外部 Agent 不保证纯追加”的后半个问题，引出 `§1 能不能接 → §2 怎么切后缀 → §3 接不上怎么退场`；
  2. **§1 能不能接**：以四类工程风险对照 Slime `18868a79` 与 Dressage `3e3142fe` 的四道安检门，折叠保留 Slime 7 步流程与 Qwen3.6 独立验证；
  3. **§2 怎么切出新后缀**：集中展示 Slime `[P(30), 64, 65, E | S]`（`end = 31` / `rendered[32:]`）切口图与 Dressage 8 行 `_tokenize_rendered_suffix` 源码，收束在 BPE 隔离前提与 3 行取舍表；
  4. **§3–§4**：保留两层分工导出图（B1 摘要替换 / B2 歧义或漂移回退）、短源码下钻树与已修净的跨框架对照表。
- 更新 [README.md](README.md)：同步推荐起点摘要。
- 当前状态：完成按「四问因果主线」的整篇重构，仍保持 `draft`，待用户通读并决定是否闭卷验收。

## 2026-12-07 · 章首构图试读

**用户**

看一下这里的 tokening token out continuity 的 mechanism。
我感觉这里的这些图似乎还不足够清晰。我在阅读张张手开头的图的时候，能够理解 encode 和 decode。但是如果先 decode 出来是 AB，在 encode 后直接变成另外一个 token，那么一字未改也会丢掉边界和后半个问题。这里文字的方式写的都还不错，但是有没有更好的构图的方法？

**助手进度**

我先找到 token-in/token-out continuity 的原图和后面的例子，再看怎样把 `AB` 的文字、token 边界，以及下一轮接收的输入放在同一张图里。我会用 using-superpowers 和 brainstorming 核对这次图稿讨论的范围。

**助手图稿建议**

我建议章首用两张相连的小图。第一张让读者看见 **A 和 B 之间那条线去了哪里**，第二张让读者看见 **代理手里有旧 token，但本轮请求还认不认这段历史**。现图里，前半段有具体的 IDs 可以追，后半段却一下跳到 `E | S` 和四类异常，读者反而看不见最简单的那个变化。下面沿用原文实测的小写 `ab`。

**图一 · 同一段文字，原来有几个采样位置？**

```text
                         a          b
第 1 轮采样的 token   ┌──────────┬──────────┐
                     │    64    │    65    │
                     └──────────┴──────────┘
采样时记下的概率         logprob₁    logprob₂

        decode 后，客户端保存的文字是 "ab"

把 "ab" 重新 encode  ┌─────────────────────┐
                     │         370         │
                     └─────────────────────┘
```

上下两排占同样的宽度。上排中间有一道边，下排只有一个格子。**单看客户端保存的 `"ab"`，已经分辨不出它原先是一步还是两步生成的。** 如果拿下排做第 1 轮的训练记录，两个采样 logprob 就失去了各自对应的 token 位置。这也给下一张图留下一个自然的问题：既然代理保存了上排，第二轮直接用它行不行？

**图二 · 工具都返回了 `"4"`，两次请求有什么不同？**

```text
代理保存的第 1 轮历史     [原问题] [助手 "ab"]
与它对应的真实 IDs       [原 prompt IDs] [64][65] …

第 2 轮客户端发回什么？                 代理怎样构造本轮输入？

A   [原问题] [助手 "ab"] │ [工具 "4"]    历史匹配，模板与切口也通过检查
    └──── 仍是原历史 ────┘   新增        → [保存的真实 IDs] │ [新增后缀 IDs]

B   [对旧对话的摘要]     │ [工具 "4"]    原历史已被摘要替换，无可复用候选
    └──── 本轮的新历史 ──┘   新增        → [按“摘要 + 工具结果”渲染编码的 IDs]
```

图二里我刻意让两行的工具结果相同，只改竖线左边。这样能直接看出硬拼会错在哪里：**在 B 行接上旧 IDs，模型读到的仍是原问题和逐字回答，而客户端这轮给它的是摘要。** 图里的省略号包含示意时略去的模板或结束标记，右侧的新增后缀也包含模板需要的内容。

我会保留现有正文，把首图停在“第 2 轮模型实际收到哪串 IDs”。隐藏思考、模板改写留给 §1，具体怎么切留给 §2，是否切成多份训练样本留给 §3。这样章首两张图各有一个明确观察点：第一张看 **token 格子中间的边**，第二张看 **新增工具结果左边的历史**。

## 2026-12-07 · 确认并替换机制主文章首图

**用户**

对，通过这种方法来重构这边md机制的介绍图。

**助手进度**

我会把机制主文的章首换成刚确认的两张图，沿用小写 `ab` 的实测 IDs，并核对图二里的两条路径和后文的拼接、回退逻辑是否一致。

**助手回复**

已重构 [TITO 机制主文的章首介绍图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/tito-token-continuity/tito-token-continuity-mechanism.md:9)。

- **图一看格子中间的线。** 上排把 `[64][65]` 和两个采样 logprob 一一对齐，下排用同样的宽度画出 `[370]`。文字始终是 `ab`，消失的是两个采样位置之间的边界。
- **图二看工具结果左边的历史。** 两个请求都带回 `"4"`。保留原对话的请求通过检查后复用旧 IDs，摘要替换了原对话的请求则按本轮消息完整编码。两条路径都画到了模型实际收到的 `input_ids`。
