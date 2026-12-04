# Step 003 阅读范围 · 从 Pod 状态到 SDK 的创建答复

## 1 为什么读，接住什么？

沿用 Step 002 的冷创建例子。kube-apiserver 已接受 `<sandbox_id>-0`，SDK 仍在等创建请求的响应。本步沿同一份沙箱解释状态怎样从 Pod 回到 Server，以及多份请求同时等待时共享了什么。

## 2 入口和核心调用

固定源码版本为 OpenSandbox `c86fd198`。控制器与 Server 各有自己的主函数，通过同一份 BatchSandbox 交接。

- **[5] 写回**　从 `BatchSandboxReconciler.Reconcile()` 读 `buildRuntimeView()` 与 `persistRuntimeView()`。跟住一个就绪副本，看计数、阶段与 IP 分别写在哪里。
- **[6] 观察**　从 `KubernetesSandboxService.create_sandbox()` 进入 `_wait_for_sandbox_ready()`。跟住同一个 `sandbox_id`，区分共享的 List/Watch 与每份请求各自的等待条件。
- **[7] 答复**　看等待函数返回的工作负载如何变成 `CreateSandboxResponse`，读到 SDK 收到 HTTP 202。

## 3 阅读边界

节点上报从 Kubernetes 章节接入。SDK 之后的端点查询与默认健康检查接回 Topic 01。本步只跟单副本正常冷创建，预热池、暂停恢复和异常清理留作其他分支。首次阅读重点保留对象、状态名和返回边界，单函数理解随实际讨论记录。[章中调用图与源码对照](README.md)
