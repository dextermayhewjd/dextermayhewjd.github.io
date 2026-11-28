# Step 005 · 从节点上的进程接回 Python

[本章正文](README.md) · [S04 交流记录](../step-004-kubelet-container-start/flow.md)

## 从哪个问题开始

你指出，前面已经读到 kubelet 启动容器，但“目前还不知道 Python 这里是如何观察到 Walker 具体情况的”。讨论把观察对象定位到分给 `worker-a` 的 `default/sandbox-demo`：Python 通过 API 观察 Pod 状态，节点上的运行情况由 kubelet 上报。你随后要求沿用 S01–S04 的框架，先构建 S05 初稿。

## 第一版试读位置

本版从 S04 章末的 `[11]` 接出 `[12]` 运行时观察、`[13]` 状态回报和 `[14]` Python 看到对象更新。先读图二，分清启动成功答复和后来上报的 Pod 状态，再看图三中 List 与 Watch 如何使用同一个判断。图、字段示例和 Python 节选依据源码及接口语义整理；本轮未运行集群实验。
