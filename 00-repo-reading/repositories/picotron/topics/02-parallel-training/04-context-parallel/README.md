# Topic 02 · 并行训练 / 上下文并行

沿同一条样本上的位置 E 阅读 Picotron 主仓。前向跟住远端 K/V 对输出的贡献，反向追踪这份贡献的梯度回到哪张卡。

| 阅读步骤 | 核心问题 |
| --- | --- |
| [Step 009 · Context Parallel Forward](steps/step-009-context-parallel-forward/README.md) | rank 1 怎样合并本地与远端 K/V 的贡献，从 E 的输出走到对目标 F 的损失？ |
| [Step 010 · Context Parallel Backward](steps/step-010-context-parallel-backward/README.md) | 从 E 的输出梯度出发，A～D 的 K/V 梯度怎样累积并回到 rank 0？ |

[项目阅读路线与当前位置](../../../README.md)
