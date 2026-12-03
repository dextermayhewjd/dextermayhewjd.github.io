# O01 · Harbor 申请沙箱后，谁在 Kubernetes 里创建 Pod？

[OpenSandbox 首页](../../../../README.md) · [回看 Harbor H03](../../../../../../harbor/topics/01-trial-sandbox-backend/steps/step-003-opensandbox-start/README.md) · [本步交流记录](flow.md)

H03 的 `Sandbox.create()` 先向 Server 创建沙箱，再用返回的 ID 取得端点。本章跟第一件，从一次按镜像创建的请求读到 `CreateSandboxResponse`。

## 0. 读前定位 · 本章在一份沙箱的生命周期中在哪里？

### 首页架构 · SDK、Server、Kubernetes 和 execd 各自负责什么？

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

### 本章在全程图中的位置 · 从创建请求到 SDK 收到答复

图中跟随 Trial #01 的 Agent 沙箱，采用直连 `execd`、`delete=True` 的配置。

```text
Harbor Environment     Python SDK                 OpenSandbox Server         Kubernetes                execd   | 注释
|-- Sandbox.create() ->|                          |                          |                         |       | H03 启动环境。
|                      |-- POST /sandboxes ------>|                          |                         |       | 【本章】O01 入口。
|                      |                          |-- create BatchSandbox -->|                         |       | provider 提交资源。
|                      |                          |                          | controller: create Pod  |       | 控制器按模板创建 Pod。
|                      |                          |<-- workload state -------|                         |       | Server 观察 BatchSandbox 状态。
|                      |<-- 202 + id + status ----|                          |                         |       | 【本章】O01 出口，创建答复回到 SDK。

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

## 1. 章首 · 一次创建请求怎样变成 Pod，再把结果交回 SDK？

Harbor H03 调用 `Sandbox.create()`。O01 从其中的 `POST /sandboxes` 进入，沿本例的 Kubernetes 后端跟踪两次对象创建，再看 Server 怎样返回 `CreateSandboxResponse`。

```text
Python SDK               Server / provider             kube-apiserver            BatchSandbox controller   | 注释
|-- POST /sandboxes ---->|                             |                         |                         | 接住 H03 的创建请求。
|                        |-- create BatchSandbox ----->|                         |                         | provider 提交带 Pod 模板的对象。
|                        |                             |-- BatchSandbox -------->|                         | 控制器观察到需要 1 个 Pod。
|                        |                             |<-- create Pod ----------|                         | 控制器按模板提交 Pod，接回 S03–S05。
|                        |                             |                         |                         |
|                        |                             |-- Pod.status ---------->|                         | 控制器读到 kubelet 上报的运行情况。
|                        |                             |<-- patch status --------|                         | 就绪副本数写入 BatchSandbox.status。
|                        |                             |<-- patch annotation ----|                         | Pod IP 写入 BatchSandbox 的端点注解。
|                        |<-- BatchSandbox state ------|                         |                         | Server 观察到满足返回条件的状态。
|<-- 202 + id + status --|                             |                         |                         | 创建答复回到 SDK，O02 接着用 id 查地址。
```

## 2. 章中 · 创建请求、Pod 和创建答复怎样接起来？

### 2.1 H03 的请求怎样变成一份 BatchSandbox？

```text
Python SDK               Server / provider             kube-apiserver            | 注释
|-- POST /sandboxes ---->|                             |                         | 接住 H03 的创建请求。
|                        |-- create BatchSandbox ----->|                         | provider 提交带 Pod 模板的对象。
```

H03 已经把镜像、入口命令和资源要求交给 OpenSandbox Server。Server 为这次申请生成 `sandbox_id`。在本例的 Kubernetes 后端，`BatchSandboxProvider.create_workload()` 用它作 `metadata.name`，把运行要求写进 `spec.template`，并设置 `spec.replicas = 1`。此时集群里有了一份具名的 `BatchSandbox`，控制器可以据此创建 Pod。 [Harbor H03 · 申请沙箱](../../../../../../harbor/topics/01-trial-sandbox-backend/steps/step-003-opensandbox-start/README.md)

### 2.2 谁按 BatchSandbox 的模板创建 Pod？

```text
kube-apiserver            BatchSandbox controller   | 注释
|-- BatchSandbox -------->|                         | 控制器观察到需要 1 个 Pod。
|<-- create Pod ----------|                         | 控制器按模板提交 Pod，接回 S03–S05。
```

S06 里，Job 控制器观察 Job，按模板创建 Pod。在这里，`BatchSandboxReconciler` 观察 `BatchSandbox`，发现期望有一个副本、当前还没有对应的 Pod，于是用 `spec.template` 构造名为 `<sandbox_id>-0` 的 Pod，向 kube-apiserver 提交。后续调度器绑定节点、kubelet 启动容器，沿用 S03–S04 的流程。 [Kubernetes S06 · 对照 Job 控制器](../../../../../../kubernetes/topics/01-agent-sandbox-pod/steps/step-006-job-controller/README.md) · [S04 · 节点启动容器](../../../../../../kubernetes/topics/01-agent-sandbox-pod/steps/step-004-kubelet-container-start/README.md)

### 2.3 从 Pod.status 到创建答复，谁读、谁写、谁收？

```text
Python SDK               Server / provider             kube-apiserver            BatchSandbox controller   | 注释
|                        |                             |-- Pod.status ---------->|                         | 控制器读到 kubelet 上报的运行情况。
|                        |                             |<-- patch status --------|                         | 就绪副本数写入 BatchSandbox.status。
|                        |                             |<-- patch annotation ----|                         | Pod IP 写入 BatchSandbox 的端点注解。
|                        |<-- BatchSandbox state ------|                         |                         | Server 观察到满足返回条件的状态。
|<-- 202 + id + status --|                             |                         |                         | 创建答复回到 SDK，O02 接着用 id 查地址。
```

S05 跟到 kubelet 把 `Pod.status` 上报给 kube-apiserver。这里接着看它的读者。控制器从 Pod 状态取得就绪情况和 `podIP`，把就绪副本数写进 `BatchSandbox.status.ready`，把 IP 写进同一对象的 `sandbox.opensandbox.io/endpoints` 注解。Server 等待的是这份 `BatchSandbox` 的工作负载状态。 [Kubernetes S05 · 节点上报状态](../../../../../../kubernetes/topics/01-agent-sandbox-pod/steps/step-005-pod-status-watch/README.md)

当 provider 报告 `Allocated`（已分配 IP）时，创建路径会把它归为 `Running`。满足返回条件后，Server 向 **SDK** 返回 HTTP `202` 和含 `id`、`status` 的 `CreateSandboxResponse`。O02 用这个 `id` 查询执行端点。SDK 构造句柄并交回 Harbor 后，Harbor 再用 `is_healthy()` 检查 `execd` 能否回应。

<details>
<summary>源码对照 · 按图中的交接顺序打开</summary>

1. 从 HTTP 入口进服务，跟到它把创建参数交给 provider。 [POST /sandboxes](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/api/lifecycle.py#L86) · [KubernetesSandboxService.create_sandbox](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/kubernetes_service.py#L1083) · [调用 create_workload](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/kubernetes_service.py#L1167)
2. 看 `spec.template` 落在哪个对象上，再找真正的 Pod 创建。 [组装 BatchSandbox](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/batchsandbox_provider.py#L551) · [提交自定义资源](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/batchsandbox_provider.py#L602) · [控制器命名并提交 Pod](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_controller.go#L783)
3. 沿 Pod IP 找到控制器的回写，再对照 Server 的返回条件与 Harbor 的健康检查。 [控制器读取 Pod IP](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_status.go#L452) · [回写状态和端点注解](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_status.go#L645) · [创建状态的归一化](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/status_helpers.py#L25) · [工作负载状态判断](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/kubernetes_service.py#L544) · [创建响应](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/kubernetes_service.py#L1259) · [Harbor 等待 execd](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L459)

</details>

## 3. 章末 · 创建结果交回 SDK

```text
Harbor / SDK                  OpenSandbox Server           Kubernetes       execd     | 注释
|-- POST /sandboxes --------->|                            |                |         | Harbor H03 发起创建。
|                             |-- create BatchSandbox ---->|                |         | 控制器依据模板创建 Pod。
|                             |<-- workload state ---------|                |         | Server 取得可继续创建的状态。
|<-- 202 + id + status -------|                            |                |         | SDK 用这个 id 查询执行端点。
```

从这里接着读，SDK 已经知道是哪一份沙箱。下一章打开它怎样用 `id` 和 `44772` 取得可以发送命令的地址。 [进入 O02](../step-002-execd-endpoint/README.md)
