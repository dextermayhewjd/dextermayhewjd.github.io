# Qwen35TITOTokenizer._tokenize_rendered_suffix

源码定位：[tito_tokenizer.py，第 112–135 行](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/tito/tito_tokenizer.py#L112-L135)。首次接触与本次讨论：2026-11-25，Dressage Step 006。

**使用场合**　TITO 增量路径需要取得新增工具消息、用户消息或下一轮生成提示的 token ID。

**具体内容**　用同一聊天模板渲染两份字符串，检查第一份是否是第二份的前缀。检查通过后只切取并编码后缀；检查失败则抛出 `ValueError`。

**正常 TITO 接续的两步交接**

1. **`_tokenize_rendered_suffix` 编码新增后缀。** 先分别渲染追加前后的消息，确认旧文本仍是新文本的前缀，再截取并编码多出来的部分。处理工具结果时，后缀包括结果文字及模板添加的角色标记、分隔符。历史 token ID 无需先 decode 再 encode。
2. **`merge_tokens` 拼接本轮输入。** 它保留已有前缀 ID，接上新增消息和下一轮生成提示的 ID，返回模型本轮使用的完整输入。

**调用现场与输入输出**　以 Qwen3.5 收到工具结果“文件不存在”为例。`_tokenize_tool_segment` 提供用于渲染的占位 system 和 assistant 消息作为 `base_messages`，把新增工具消息放进 `appended_messages`，两次渲染都使用同一份 `tools`。`_render_messages` 使用 `tokenize=False` 生成模板文本；这一步的输入是消息，没有对历史 ID 调用 decode。

```python
def _tokenize_rendered_suffix(
    self,
    base_messages: list[dict[str, Any]],
    appended_messages: list[dict[str, Any]],
    *,
    tools: list[dict[str, Any]] | None = None,
    add_generation_prompt: bool = False,
) -> list[int]:
    rendered_without = self._render_messages(
        base_messages,
        add_generation_prompt=False,
        tools=tools,
    )
    rendered_with = self._render_messages(
        base_messages + appended_messages,
        add_generation_prompt=add_generation_prompt,
        tools=tools,
    )
    if not rendered_with.startswith(rendered_without):
        roles = [message.get("role") for message in appended_messages]
        if not roles:
            roles = ["generation_prompt"]
        raise ValueError(f"rendered suffix diff failed for {roles}")
    return self._encode_text(rendered_with[len(rendered_without) :])
```

**返回到哪里**　返回的 `list[int]` 对应新增工具结果及模板为这段消息渲染出的角色标记、分隔符等。`tokenize_additional_non_assistant` 还会单独调用本函数一次，传入完整新消息作为基底、空追加列表和 `add_generation_prompt=True`，取得生成提示的增量。最后由 `merge_tokens` 接续已有前缀 ID；Qwen 在特定结束标记后还会补换行 ID。[工具消息与生成提示的调用](<https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/tito/tito_tokenizer.py#L137-L190>) · [历史 ID 的拼接](<https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/tito/tito_tokenizer.py#L192-L213>)

## 我的直接表述（原话）

> 我的理解是当前只会encode新的message和其他的template？
> 但是不会完整的重新decode再encode
> 而是在之前的基础上把这里的token 拼接起来？

## 尚不清楚

本例基于固定版本源码推演，未运行真实 tokenizer，工具结果对应的具体后缀文本和 token ID 尚未实测。

<details>
<summary>来源与验证范围</summary>

固定提交 `3e3142fe8ea07e4504c3b20a936a4c201a3de44c`，函数代码摘自该版本。上层处理失败回退的位置见 [Step 006 的输入构建卡](../../server.py/create_app._build_prompt_tokens.md)。

</details>
