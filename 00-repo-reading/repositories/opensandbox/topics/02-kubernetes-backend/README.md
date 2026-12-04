# Topic 02 · OpenSandbox 如何在 Kubernetes 上创建沙箱？

Topic 01 中，Python 调用 `Sandbox.create("alpine")` 取得可用句柄。本主题打开其中的 `POST /sandboxes`，沿同一次请求，看谁向 Kubernetes 写入工作负载、谁创建 Pod，以及 Server 怎么知道可以返回沙箱 ID。首轮沿用 OpenSandbox `c86fd198` 的 Kubernetes 示例，选 `batchsandbox` 后端和直连执行端点，从镜像冷创建一份沙箱，省略可选卷和镜像凭据。[示例配置](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/examples/example.config.k8s.toml#L84-L94)

## 架构 · 哪两个组件都向 kube-apiserver 写入？

```text
OpenSandbox Server (Python)                  | 接收 SDK 的生命周期请求
  KubernetesSandboxService                   | 调用配置的工作负载 provider
    BatchSandboxProvider -> kube-apiserver   | 提交 BatchSandbox 自定义资源

OpenSandbox controller (Go)                  | 部署在集群里，源码属于 OpenSandbox
  BatchSandboxReconciler -> kube-apiserver   | 观察 BatchSandbox，按模板创建 Pod

Kubernetes scheduler / kubelet / runtime     | 给 Pod 分配节点并启动容器
  Pod / execd                                | 之后接收 SDK 的文件和命令请求
```

## 全程 · 从创建请求到 SDK 收到沙箱 ID

```text
Python SDK           OpenSandbox Server          kube-apiserver             BatchSandbox controller   | 注释
|-- POST /sandboxes >|                           |                          |                         | SDK 申请一份沙箱。
|                    |-- POST BatchSandbox ----->|                          |                         | ① Server 提交含 Pod 模板的对象。
|                    |<- created BatchSandbox ---|                          |                         | Server 进入等待。
|                    |                           |-- BatchSandbox event --->|                         | ② 控制器观察到新对象。
|                    |                           |<- POST Pod --------------|                         | 控制器创建 Pod，接回 Kubernetes S03–S05。
|                    |                           |-- Pod update ----------->|                         | ③ 控制器观察节点上报的状态。
|                    |                           |<- status / annotations --|                         | 控制器写回副本状态和端点信息。
|                    |<- BatchSandbox update ----|                          |                         | Server 通过共享观察或回源读取取得状态。
|<- 202 + id --------|                           |                          |                         | SDK 接着查 endpoint 并探测 execd。
```

Server 等待就绪与控制器创建 Pod 可以同时进行。节点调度、容器启动和状态上报位于 `POST Pod` 和 `Pod update` 之间。[Kubernetes 原生流程](../../../kubernetes/topics/01-agent-sandbox-pod/README.md)

## 阅读顺序

1. **Server 写入了什么，发送前在哪里限速？** 跟住 `create_workload()` 交给 `create_custom_object()` 的对象。[Step 001 · Server 提交 BatchSandbox](steps/step-001-create-batchsandbox/README.md)
2. **[Step 002 · 谁把模板变成实际的 Pod？](steps/step-002-create-pod/README.md)** 读控制器的 `Reconcile()` 和 `scaleBatchSandbox()`，定位第二笔创建请求和控制器自己的并发设置。[创建 Pod](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_controller.go#L714-L791)
3. **[Step 003 · 同时等待很多份沙箱时，状态如何回到 Server？](steps/step-003-observe-sandbox-status/README.md)** 对照控制器的状态写回和 Server 的共享订阅。创建响应交回 SDK 后，接回 Topic 01 的端点查询和 `GET /ping`。[Server 等待工作负载](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/kubernetes_service.py#L392-L548) · [SDK 取得句柄](../01-sandbox-core/steps/step-001-create-sandbox/README.md)

冷创建路径读通后，再回到同一个 provider，对照带 `extensions.poolRef` 的请求，看领取已有 Pod 时哪些写入仍然发生。
