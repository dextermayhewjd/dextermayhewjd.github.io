# D01-1 · #1 外部 Agent Harness / 沙箱 / 工具环境

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-agent_sandbox_harness) · [阅读清单 #1](../current-reading-list.md#reading-1) · [L2 源码精读](../mechanisms/agent-sandbox-harness/README.md)

## 1. 最基本原理（白板层）

大语言模型自己只能吐文本和工具调用意图（比如 `print(2 + 2)`），不会真去跑代码或改仓库。**Agent Harness** 在外层搭起外壳：先拉起或接入执行循环与隔离沙箱，放手让模型跑完多轮“调用工具 → 取回观察 `4` → 继续思考”，等任务停止时，再把工作区产物（diff/退出码）和生成记录一并交回 rollout。

## 2. 一张最小白板图

```text
rollout 交出一道任务 + 模型入口
  ├── 方式 A · 外置黑盒 CLI（Slime）：沙箱 CLI 自管多轮，Adapter 代理记录生成
  └── 方式 B · 仓内 Loop（verl）：框架循环调模型，每次只把代码片段丢进远端沙箱
        │
        ▼
  任务停止 ──► 收回工作区产物（diff/退出码）+ 评分 reward + 样本轨迹 ──► rollout
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **多轮循环控制权归属**：外部 CLI 自驱动、框架内置 Loop 驱动、沙箱反向传球封装为 `env.step`，或整次委托给 Harbor 等外部 Trial 引擎，直接决定中途请求改写与取消边界。
2. **沙箱作用域与清理顺序**：区分“单次代码执行级（工具对象释放 ≠ 远端容器销毁）”与“工作区级（CLI 退出后必须先取 `git diff` 再退出上下文删箱）”。
3. **结果与轨迹交付通道**：工作区产物与逐轮模型 token 往往走双通道（代理会话另取）或单通道（返回对象自带），还要处理流式增量事件与跨版本分支对齐。

## 4. 已知锚点与证据边界

- **已有 L2 专题**：[Agent Sandbox Harness L2 专题](../mechanisms/agent-sandbox-harness/README.md)
- **本地检索底稿**：[跨仓集体核心机制盘点](../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)
- **代表框架与 PR 线索**：`verl` [#233](https://github.com/verl-project/verl/pull/233) / [#2124](https://github.com/verl-project/verl/pull/2124) · `slime` [#2005](https://github.com/THUDM/slime/pull/2005) / [#1956](https://github.com/THUDM/slime/pull/1956) · `skyrl` [#80](https://github.com/skyrl-project/SkyRL/pull/80) · `areal` [#248](https://github.com/areal-project/AReaL/pull/248) · `miles` [#492](https://github.com/radixark/miles/pull/492)

> **证据边界**：本卡为 L1 白板原理，固定提交源码核对见上方 L2 专题，本卡不计为个人已掌握。
