# OpenSandbox 源码阅读 · Harbor 的一份沙箱怎样在 Kubernetes 上运行？

Harbor H03 给 Trial #01 拿到了沙箱句柄，H04 用它执行了 `pwd`，H05 按配置释放环境。现在换到服务端，沿同一份 Agent 沙箱的 `sandbox_id` 往下读。谁创建 Pod？SDK 怎么找到 `execd`？多份 Trial 并发时，哪些请求会到达 Kubernetes？

## 图 1 · SDK、Server、Kubernetes 和 execd 各自负责什么？

```text
Harbor process                    | 调用方
  Trial                           | 使用本次尝试的环境。
   `-- OpenSandboxEnvironment     | Harbor 的适配器。
        `-- _sandbox: Sandbox     | 创建完成后保存的 Python SDK 句柄。

OpenSandbox Server                | SDK 通过 HTTP 访问的服务。
  +-- KubernetesSandboxService    | 处理沙箱生命周期。
  |    `-- BatchSandboxProvider   | 向 kube-apiserver 提交 BatchSandbox。
  `-- Server Proxy                | 启用代理时转发命令到 execd。

Kubernetes cluster                |
  +-- kube-apiserver              | 提供 BatchSandbox 和 Pod 的对象 API。
  +-- BatchSandbox controller     | 观察 BatchSandbox，通过 API 创建 Pod。
  `-- Worker node / Pod / execd   | 沙箱里的 execd 接收命令。
```

## 图 2 · 从一次 `start()` 到 `stop()`，三个步骤分别在哪里？

图中跟随 Trial #01 的 Agent 沙箱，采用直连 `execd`、`delete=True` 的配置。

```text
Harbor Environment     Python SDK                 OpenSandbox Server         Kubernetes                execd   | 注释
|-- Sandbox.create() ->|                          |                          |                         |       | H03 启动环境。
|                      |-- POST /sandboxes ------>|                          |                         |       | O01 入口。
|                      |                          |-- create BatchSandbox -->|                         |       | provider 提交资源。
|                      |                          |                          | controller: create Pod  |       | 控制器按模板创建 Pod。
|                      |                          |<-- workload state -------|                         |       | Server 观察 BatchSandbox 状态。
|                      |<-- 202 + id + status ----|                          |                         |       | O01 出口，创建答复回到 SDK。

|                      |-- GET endpoint --------->|                          |                         |       | O02 用这个 id 查询 44772 端口。
|                      |<-- Endpoint -------------|                          |                         |       | SDK 得到执行地址。
|<-- Sandbox handle ---|                          |                          |                         |       | 句柄交回 Harbor。
| _wait_until_ready()  |                          |                          |                         |       | 经 SDK 查工作负载状态、探测 execd。

|-- commands.run(pwd) >|                          |                          |                         |       | H04 发出命令。
|                      |-- POST /command ------------------------------------------------------------->|       | O02 展开命令如何到达 execd。
|                      |<-- StreamEvents --------------------------------------------------------------|       | 执行事件流回到 SDK。
|<-- Execution --------|                          |                          |                         |       | Harbor 整理成 ExecResult。

|-- kill() ----------->|                          |                          |                         |       | H05 按配置释放远端沙箱。
|                      |-- DELETE sandbox ------->|                          |                         |       | 按 id 请求删除。
|                      |                          |-- delete BatchSandbox -->|                         |       | Kubernetes 开始回收资源。
|                      |<-- 204 ------------------|                          |                         |       | 删除请求已被接受。
|-- close() ---------->|                          |                          |                         |       | 释放本地 SDK 资源。
```

**O03 从整批 Trial 回看这张图。** 将创建、探测、执行和回收按接收方计数，分别看 OpenSandbox Server、kube-apiserver 和 execd 收到哪些请求。H05 采用独立验证时，Verifier 环境沿自己的 `sandbox_id` 再走一遍创建与回收。

这里有两个 API 入口。Harbor 的 SDK 把沙箱请求交给 **OpenSandbox Server**。Server 的 provider 和集群里的 `BatchSandbox` 控制器都通过 **kube-apiserver** 读写 Kubernetes 对象。`execd` 在工作节点的沙箱 Pod 内执行命令。

本例沿官方 Kubernetes 示例选择 `workload_provider = "batchsandbox"`、`ingress.mode = "direct"`，从镜像申请一份专用 Pod。直连要求 SDK 能访问 Pod IP。O02 另画 Harbor H04 中出现过的 Server Proxy。 [Kubernetes 后端配置](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/examples/example.config.k8s.toml#L84) · [端点配置](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/examples/example.config.k8s.toml#L94)

## 从哪章开始读？

| 章节 | 从哪里进入 | 读到哪里交回上层 |
| --- | --- | --- |
| [O01 · 从创建请求到沙箱 Pod](topics/01-sandbox-lifecycle/steps/step-001-create-workload/README.md) | [H03 的 `Sandbox.create()`](../../harbor/topics/01-trial-sandbox-backend/steps/step-003-opensandbox-start/README.md) 发出 `POST /sandboxes`。 | 能指出是谁创建 `BatchSandbox`、谁创建 Pod，以及 SDK 收到了什么。 |
| [O02 · 从沙箱 ID 到 execd 端点](topics/01-sandbox-lifecycle/steps/step-002-execd-endpoint/README.md) | SDK 拿 O01 返回的 ID 查端口，[H04](../../harbor/topics/01-trial-sandbox-backend/steps/step-004-opensandbox-exec/README.md) 用句柄执行 `pwd`。 | 能分别画出查地址和发命令的路径，指出输出如何回到 Harbor。 |
| [O03 · 并发 Trial 会给控制面带来哪些请求？](topics/01-sandbox-lifecycle/steps/step-003-control-plane-load/README.md) | [H05 的独立验证与释放](../../harbor/topics/01-trial-sandbox-backend/steps/step-005-trial-job-result/README.md) 把一份 Trial 展开为两份沙箱。 | 能按沙箱数、就绪检查轮数和命令数，分别判断 Server、kube-apiserver 和 execd 的工作量。 |

本系列按本地 OpenSandbox `c86fd198` 核对 SDK、Server 与控制器。Harbor 接口沿用 H03–H05 的 `500af913` 快照，H03/H04 原文中的 SDK 链接固定在 `a4f445319`。跨项目的实际阅读位置统一记在 Harbor 入口。 [OpenSandbox 源码快照](https://github.com/opensandbox-group/OpenSandbox/tree/c86fd198fe45474bfc6394da10b033396e33b3d1) · [Harbor 当前接续](../../harbor/README.md#current-reading)
