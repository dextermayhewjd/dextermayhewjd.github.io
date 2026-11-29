# H02 · 从仓库归属找到 Trial 的交接点

[本章正文](README.md) · [Harbor 主路线](../../../../README.md)

你问 Harbor、OpenHands、OpenSandbox 与 Kubernetes 是否层层包含，又提出“它需要连接，但同时也必须单独独立作为一个个体”。讨论从一次 Trial 区分 Agent 和 Environment，确定按源码职责组织项目：Dressage 保存训练侧集成，Harbor 记录请求的发起与返回，OpenSandbox 再追服务端实现，Kubernetes 的基础步骤供回查。

你确认先建立目录，在主 README 列出全部拟读步骤，然后从 Harbor 开始。本步先定位 Trial._prepare 中的环境启动和 Agent setup，记录的是静态源码交接。个人对两处调用的解释以及后续追问待实际带读时补充。

## 路线调整

你希望先从 Harbor 自身理解 Job 的完整运行过程。本步随原讨论记录一起移至 H02，H01 留给 Job 全景。此前核对的源码仍归属原提交。

## 从 H01 的章末找到 H02 的入口

你希望章首直接在上一章的图上标出本次展开处。H02 沿用 H01 的 24 份配置及结果路径，在 `[+] run one Trial` 旁定位 #01 的准备阶段。正文调用树在 `self.agent_environment.start(...)` 旁标出 H03 的入口，区分章节阅读次序和程序实际执行次序。
