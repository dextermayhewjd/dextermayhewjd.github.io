# Trajectory Management · 阅读导航

[返回场景索引](../README.md) · [原子机制总览](../../mechanisms/README.md) · [完整 walkthrough：从模型请求到训练样本](trajectory-management-mechanism.md)

跟同一个 Claude CLI 的两次请求：先生成工具调用，接回工具结果，再生成最终回复。正文按这条时间线对照两仓，报告按单个仓库列出数据对象与源码位置。

## 从总表的哪个机制进入？

同一次工具交互可以从两头读。模型发出 `call` 后，沿执行过程追到工具返回 `4`。从 `4` 进入下一轮请求开始，再沿轨迹追到训练样本。

| 总表机制 | 这一遍重点看什么 | 正文入口 |
| --- | --- | --- |
| <a id="harness-and-tools"></a>[Domain 01 · 第 1 项 · 外部 Agent Harness / 沙箱 / 工具环境](../../mechanisms/agent-sandbox-harness/README.md) | 谁运行 CLI，谁转发模型请求，工具结果怎样回到 CLI？正文已展示请求和结果的交接。工具实际运行在哪个沙箱，要沿具体 Harness 实现核对。 | [首轮请求与采集](trajectory-management-mechanism.md#record-first-turn) |
| <a id="token-continuity"></a>[Domain 01 · 第 4 项 · TITO / Token 级连续轨迹](../../mechanisms/tito-token-continuity/README.md) | 第二轮怎样复用第一轮真实采样的 token？会话收尾时，模型输出与工具观察分别怎样进入 Sample 和 loss mask？ | [续接历史](trajectory-management-mechanism.md#match-second-request) · [导出样本](trajectory-management-mechanism.md#trajectory-export) |

| 沿时间线找问题 | 正文入口 |
| --- | --- |
| 第一轮请求发给谁，生成结果由谁记录？ | [首轮请求与采集](trajectory-management-mechanism.md#record-first-turn) |
| 第二轮如何找到首轮 token？上下文换成摘要时会怎样？ | [续接历史](trajectory-management-mechanism.md#match-second-request) · [上下文压缩](trajectory-management-mechanism.md#context-compaction) |
| 结束后是谁取样本，哪些 token 参与损失？ | [导出轨迹](trajectory-management-mechanism.md#trajectory-export) · [共享前缀](trajectory-management-mechanism.md#shared-prefix) |

| 框架报告 | 源码版本 | 重点 |
| --- | --- | --- |
| [Slime](reports/slime.md) | [18868a79b0b0](https://github.com/THUDM/slime/tree/18868a79b0b083a093798a94ed0f8cb4f71b9c14) | Adapter 缓存真实前缀，TrajectoryManager 记录树并导出可训练路径。 |
| [Dressage](reports/dressage.md) | [3e3142fe8ea0](https://github.com/Accio-Lab/Dressage/tree/3e3142fe8ea07e4504c3b20a936a4c201a3de44c) | 两层 Proxy 转发，SessionManager 记录步骤，TrajectoryStore 在 finalize 后交付段。 |

[六张 SVG 的原图文候选稿](diagrams/potential-readme.md) · [下一专题：训练端怎样取走这些样本](../../mechanisms/transfer-queue/README.md)
