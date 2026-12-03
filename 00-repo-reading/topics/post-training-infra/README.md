# Post Training Infra

后训练基础设施的跨仓库阅读专题。每个子目录围绕一个组件，沿同一份数据对照不同框架如何完成交接。

## Trajectory Management

[从模型请求到训练样本](trajectory-management/README.md) 先用两张完整泳道图跟完同一个 Claude CLI 的两次模型请求，再对照第一轮的记录写到哪里、第二轮如何查历史，以及上下文压缩后 rollout 会取回几份 Sample。
