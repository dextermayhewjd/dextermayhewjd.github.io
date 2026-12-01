# Topic 02 · 并行训练 / 流水线并行

跟住同一个微批。模型层分属不同 stage，前向时前一阶段把激活交给后一阶段，反向时后一阶段把梯度传回来。两步沿用这一交接，改变各阶段处理微批的次序。

| 阅读步骤 | 这一版打开什么 | 教程入口 |
| --- | --- | --- |
| [Step 007 · AFAB（All Forward, All Backward）](steps/step-007-pipeline-parallel-afab/README.md) | 先跟完一组微批的前向，再看各阶段如何接回反向梯度。 | [train_step_pipeline_afab](../../../../../../../picotron_tutorial/step7_pipeline_parallel_afab/pipeline_parallel.py) |
| [Step 008 · 1F1B](steps/step-008-pipeline-parallel-1f1b/README.md) | 在同一条流水线上观察预热、稳定段的一次前向与一次反向、收尾阶段。 | [train_step_pipeline_1f1b](../../../../../../../picotron_tutorial/step8_pipeline_parallel_1f1b/pipeline_parallel.py) |

[返回项目八步路线](../../../README.md)
