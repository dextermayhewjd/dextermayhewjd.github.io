# create_app 内的 _build_prompt_tokens

- 源码：`dressage/proxy/server.py:1665`，固定提交 `3e3142fe8ea07e4504c3b20a936a4c201a3de44c`。
- 首次独立建卡：2026-11-17，Step 006；从 pipeline 第 2 段的回查说明拆出。
- 当前状态：用户希望定位文字转 token 的位置；以下为助手静态核对，未验证个人已掌握，也未实际运行 tokenizer。

## LLM 整理：使用场合、具体内容与心智模型

1. **使用场合**：pipeline 已得到规范化消息、工具定义及历史 route，需要构建这次推理的 token 输入。
2. **具体内容**：根据模式和历史条件选择完整分词或 TITO 历史 token 合并，并返回输入 token 与记录所需的附加字段。
3. **心智模型**：本函数决定“怎样构建 token”；真正调用 tokenizer 的语句位于下游。首轮完整编码；后续轮次有可复用历史且没有新分段边界时，尝试保留历史 token ID，只编码新增内容。
4. **调用现场**：来自 [pipeline 第 2 段](create_app._chat_completions_pipeline.md#pipeline-prepare-input)，返回后读取 input_ids，再交给第 3 段生成调用。

## 本场景的输入与输出

**场景**：沿用父卡的 TITO 模式、会话首条有效请求，没有可复用的 base_step。输入为 `session`、`route`、`lineage_segment_boundary_before`、`normalized_request_messages` 和 `tools`。

### ① 选中完整分词分支

```python
# 源码裁剪：这里保留首请求的选择条件和返回。
base_step = (
    None
    if route.base_step_id is None
    else session.steps_by_id.get(route.base_step_id)
)
if (
    token_build_mode != "tito"
    or base_step is None                 # 当前首请求命中这里
    or lineage_segment_boundary_before
):
    input_ids = _full_prompt_token_ids(
        normalized_request_messages=normalized_request_messages,
        tools=tools,
    )
    return {
        "input_ids": input_ids,          # 真正交给生成调用的整数 token IDs
        "context_delta_ids": list(input_ids),  # 本分支把整份输入作为上下文增量
        "used_tito_for_prompt": False,
        "tito_incremental_tokenization_failed": False,
    }
```

### ② 定位实际 tokenizer 调用

```text
_full_prompt_token_ids                           # server.py:1653
  → mask_builder.tokenize_messages               # prompt_assistant_mask.py:166
      → _apply_chat_template(..., tokenize=True)
          → self._tokenizer.apply_chat_template  # :145
  ← list[int]
```

`tokenize=True` 要求按对话模板处理消息并完成分词；工具定义也作为输入传入。这里先认清委派关系，不逐层深入模板与 tokenizer 算法。

### ③ 带着结果返回父函数

```python
# 回到 _chat_completions_pipeline：这句取结果，不做分词。
input_ids = prompt_payload["input_ids"]
# 随后生成阶段把 input_ids 交给 generate_preemptible。
```

**接入边界**：MiniMax 消息接口的候选分支在父函数仍保留 messages/tools、尚未进入 token 构建路径时；不是把本函数输出的整数直接当成消息发送。初始化与结果记录兼容性仍待处理，这里没有实现 API 适配。

**正常 TITO 接续的两步交接**　`_tokenize_rendered_suffix` 比较两次模板渲染得到的文本，只编码新增后缀。随后 `merge_tokens` 把新增消息和生成提示的 ID 接到已有前缀 ID 后面；`_build_prompt_tokens` 将拼接结果作为本轮 `input_ids` 返回。历史 ID 无需重新解码和编码。

后续轮次怎样只编码工具结果和模板后缀？[打开 `_tokenize_rendered_suffix` 函数卡](../tito/tito_tokenizer.py/Qwen35TITOTokenizer._tokenize_rendered_suffix.md)。

**源码在第 1692 行结束的是完整分词的提前返回。** 如果三个条件都为假，执行会越过这个 `return`。第 1694–1700 行检查 TITO tokenizer 是否已初始化并选择历史前缀，第 1702 行才调用 `merge_tokens`。是否进入这条路径取决于模式、历史步骤和分段边界。

<details>
<summary>第二轮请求怎样复用历史 token？拼接失败怎么办？</summary>

假设第一轮 Agent 请求模型调用工具，第二轮工具把“文件不存在”追加到消息历史。首轮已经用 tokenizer 将完整输入编码成 ID。第二轮若启用 TITO、能找到历史步骤且当前没有新的 lineage 分段边界，就进入 `merge_tokens`。

下面是第 1701–1723 行的控制流摘录，省略日志和返回字段：

```python
try:
    merged_tokens = tito_tokenizer.merge_tokens(
        old_messages=base_step.normalized_messages_snapshot,
        new_messages=normalized_request_messages,
        pretokenized_token_ids=prefix_tokens,
        tools=tools,
    )
except Exception:
    input_ids = _full_prompt_token_ids(
        normalized_request_messages=normalized_request_messages,
        tools=tools,
    )
    ...  # 此处返回完整编码的结果，并标记增量合并失败。
# 成功时，下面的 return 使用 merged_tokens。
```

1. **接续历史。** 调用者传入旧消息快照、当前消息、已保存的前缀 token ID 和工具定义。Qwen 的增量实现检查消息是否仅追加了允许的角色，再按模板编码新增的用户消息或工具结果，以及下一轮生成提示。保留的前缀 ID 与新增 ID 拼成 `input_ids`；复用旧 ID 无需先将它们 decode 成文字。[增量编码与拼接](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/tito/tito_tokenizer.py#L159-L213)
2. **识别无法拼接的情况。** 一个具体检查是分别渲染追加前后的模板文本。若追加后的文本没有完整保留原文本作为开头，就无法通过截取末尾得到新增内容，函数会抛出 `ValueError`。这是源码中的一种触发条件，本例没有实际触发异常。[模板后缀检查](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/tito/tito_tokenizer.py#L112-L135)
3. **回到本轮推理。** 如果 `merge_tokens` 抛出异常，`_build_prompt_tokens` 改用当前完整消息重新编码。成功后返回新的 `input_ids`，并置 `used_tito_for_prompt=False`、`tito_incremental_tokenization_failed=True`。第一轮同样走完整编码，但失败标记为 `False`，因为首轮没有尝试拼接。[输入构建与回退](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L1665-L1732)

**交给 Step 007 的信息。** 父函数看到失败标记且存在历史步骤时，把分段边界记在当前步之前。本轮继续用完整编码得到的输入请求推理；会话收尾时，Proxy 再按已记录的边界组织轨迹。[边界标记](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L2088-L2107)

</details>

## 我的直接表述（原话）

> 主要是哪里从文字被tokenizer 变成token的是需要了解的对吗？

> 我的意思是把这个分之在这里单独拆开成为一个函数卡片同时的放在scope的3.2里面？

> 例如如果多次token in 这里是需要通过tokenizer decode的吗？

## 尚不清楚

- 具体模板如何排列消息、工具定义及生成提示，尚未展开。
- 具体模型模板下的增量 ID 和失败日志尚未用真实请求对照。
- 本轮没有真实 tokenizer 输出；不填写虚构的 token 编号。

<details>
<summary>来源与验证边界</summary>

- [分支及完整分词委派](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L1653)。
- [tokenize_messages 及 tokenize=True](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/last_step/prompt_assistant_mask.py#L166)。
- [实际调用 tokenizer 的包装](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/last_step/prompt_assistant_mask.py#L119)。
- 本地静态源码核对；未修改 Dressage、未运行模型或 API。

</details>
