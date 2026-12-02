# Step 011 阅读范围

- 承接 Picotron 的前馈层和 Step 010 的 token E。问题是 top-2 的两份专家输入怎样分发、计算，再恢复成 E 的一行。
- 源码固定在 Megatron Core 0.19.2（4b4acac9）。入口是 TransformerLayer 的 MLP 调用，编排在 MoELayer.forward。
- 先读 route、preprocess、dispatch、routed_experts_compute、combine、postprocess 的数据交接。局部对照 TopKRouter、MoEAlltoAllTokenDispatcher 和 TEGroupedMLP。
- 在输出恢复原始 token 位置时停下。数值与 splits 为教学示例，本步以固定版本源码为依据。
