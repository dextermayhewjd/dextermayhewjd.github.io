# Step 012 阅读范围

- **阅读目标**　从 Step 004 的下投影求和出发，比较同一行输出在普通 TP 和 TP + SP 下由谁持有，再沿一个稠密 MLP 走完一轮布局变化。
- **入口**　Megatron Core 0.19.2，固定提交 `4b4acac9`。由 `MLP.forward` 串起列并行上投影、本地激活和行并行下投影，选择原生 TP 线性层、可训练权重、无 bias 路径。[MLP 主流程](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/transformer/mlp.py#L239-L327)
- **交接与停止位置**　输入是按序列分片的隐藏状态。依次看逐行归一化、上投影收齐输入、两份下投影贡献求和并按序列交付。到本地残差能与对应行相加时结束。这一轮追前向数据，示例数值用于手算。
