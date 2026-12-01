# 阅读范围 · 从 dout 到本地 Q/K/V 的梯度

- **输入**：后续层传回的 `dout` 和前向保存的 `q, k, v, out, softmax_lse`。沿用 CP=2 的因果注意力，只放大 rank 1 的 E。
- **入口**：在 `RingAttentionFunc.backward` 中先定位块内调用 `ring_attention_backward`，跟住它返回的 `block_dq_buffer, block_dk_buffer, block_dv_buffer`。[本地源码](../../../../../../../../../picotron/picotron/context_parallel/context_parallel.py)
- **交接**：对照 `dq += block_dq_buffer` 与 `d_kv_comm.send_recv(...)`，查清哪份梯度在当前 rank 累积，哪份跟着 K/V 块的归属传递。
- **停止位置**：到 `return dq, next_dk, next_dv, None, None` 为止。读完要能说明 rank 0 的 A～D 如何收到来自 E 的贡献。共享参数同步与优化器更新另行验证。
