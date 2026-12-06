# Post-Training Infra · 端到端场景

[返回专题总表](../README.md) · [按原子机制查阅](../mechanisms/README.md)

## Trajectory Management · 同一项 Claude CLI 任务的两轮请求

第一轮模型发出工具调用，CLI 把工具观察带入第二轮；任务完成后，rollout 从各轮生成记录导出训练样本。沿同一条时间线对照 Slime 与 Dressage，可以看到任务、请求和样本各自在何处交接。[进入完整 walkthrough](trajectory-management/README.md)

| 沿场景观察什么 | 对应阅读单元 | 场景位置 |
| --- | --- | --- |
| CLI 执行工具、Proxy 或 Adapter 把请求交给模型 | [#1 Agent Harness](../mechanisms/agent-sandbox-harness/README.md) · [#4 模型服务入口](../current-reading-list.md#reading-4) | [首轮请求与采集](trajectory-management/trajectory-management-mechanism.md#record-first-turn) |
| 第二轮怎样用回第一轮真实采样的 token IDs | [#3 TITO](../mechanisms/tito-token-continuity/README.md) | [第二轮续接](trajectory-management/trajectory-management-mechanism.md#match-second-request) |
| 任务分数怎样随样本交付；评分器怎样产生分数另见 #14 | [#14 自动化评估](../current-reading-list.md#reading-14) | [样本导出](trajectory-management/trajectory-management-mechanism.md#trajectory-export) |
