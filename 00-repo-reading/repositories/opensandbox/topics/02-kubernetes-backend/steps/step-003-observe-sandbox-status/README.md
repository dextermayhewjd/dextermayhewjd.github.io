# Step 003 · Pod 启动后，OpenSandbox Server 怎样知道可以返回沙箱 ID？

Step 002 结束时，kube-apiserver 已接受 Pod `<sandbox_id>-0`，Python SDK 发出的 `POST /sandboxes` 还在等待答复。本章跟住同一份 `alpine` 沙箱，沿着状态返回的方向，看 Go 控制器怎样把 Pod 的变化写回 BatchSandbox，以及 Server 怎样据此答复 SDK。[Topic 02 全程图](../../README.md) · [本步阅读范围](01-scope.md)

**阅读顺序**　§2.1 看控制器写了什么 → §2.2 看很多创建请求怎样共享观察 → §2.3 看这一次请求何时收到答复。

## 1 章首 · 在同一张创建图上，状态从哪里往回走？

```text
编号  Python SDK              OpenSandbox Server            kube-apiserver            BatchSandbox controller  kube-scheduler / kubelet  | 注释
      |-- POST /sandboxes --->|                             |                         |                        |                         | SDK 申请一份 alpine 沙箱。
[1]   |                       | create_workload()           |                         |                        |                         | 组装单副本 BatchSandbox。
[2]   |                       |-- POST BatchSandbox ------->|                         |                        |                         | 提交 BatchSandbox。
      |                       |<- created BatchSandbox -----|                         |                        |                         | Server 开始等候。
[3]   |                       |                             |-- BatchSandbox event -->|                        |                         | 控制器发现缺少序号 0。
[4]   |                       |                             |<- POST Pod -------------|                        |                         | 创建 <sandbox_id>-0。
      |                       |                             |<- bind Pod --------------------------------------|                         | scheduler 为 Pod 绑定节点。
      |                       |                             |-- assigned Pod --------------------------------->|                         | kubelet 发现本机 Pod，调用运行时。
      |                       |                             |<- Pod status ------------------------------------|                         | kubelet 上报 Pod 状态。
      |                       |                             |-- Pod update ---------->|                        |                         | 所属 Pod 的变化触发再次协调。
[5]   |                       |                             |<- status / annotations -|                        |                         | 写回 BatchSandbox 的状态和 Pod IP。
[6]   |                       |<- BatchSandbox update ------|                         |                        |                         | Server 取得这份沙箱的新状态。
[7]   |<- 202 + sandbox_id ---|                             |                         |                        |                         | SDK 收到创建答复。
```

左侧沿用上章的编号。**[5] 看控制器写哪个对象，[6] 看 Server 怎样读到它，[7] 回到最初发请求的 SDK。** 图按交接顺序排列。Server 在 [2] 创建 BatchSandbox 后就可以开始等，与 [3]、[4] 的控制器工作并行。[Step 002 章首图](../step-002-create-pod/README.md)

## 2 章中 · 从一次 Pod 更新，到一次创建答复

```text
      Python SDK              OpenSandbox Server                kube-apiserver                  BatchSandbox controller       | 注释
      |                       | subscribe_workload(...)         |                               |                             | Server 按当前沙箱 ID 登记等待。
      |                       |                                 |-- Pod update ---------------->|                             | 控制器读到所属 Pod 的变化。
[5]   |                       |                                 |<- PATCH BatchSandbox/status --|                             | 写回副本计数和阶段。
      |                       |                                 |<- PATCH BatchSandbox ---------|                             | 端点变化时更新 IP 注解。
[6]   |                       |<- BatchSandbox update ----------|                               |                             | 共享观察收到更新，唤醒对应请求。
      |                       | get_status(workload)            |                               |                             | 用这一版对象判断能否结束等待。
[7]   |<- HTTP 202 + id ------|                                 |                               |                             | 答复最初的 POST /sandboxes。
```

两次 PATCH 可以触发各自的更新。[6] 画的是一次让 Server 重新判断的机会。只要读到的对象满足条件，Server 就可以答复。

**函数调用图**　从两个进程分别进入。连接上下两段的是 kube-apiserver 保存的同一份 BatchSandbox。

```text
     BatchSandboxReconciler.Reconcile(...)
[5]    runtimeView := buildRuntimeView(...)            | 汇总所属 Pod。
       r.persistRuntimeView(...)
         r.updateStatus(...)
         r.patchBatchSandboxEndpoints(...)

     KubernetesSandboxService.create_sandbox(...)
[6]    workload = await self._wait_for_sandbox_ready(...)
         self.workload_provider.subscribe_workload(...) | 按沙箱名称订阅。
         self.workload_provider.get_workload(...)       | 初次读取，之后按需补读。
         self.workload_provider.get_status(workload)    | 判断这次读到的状态。
[7]    response = CreateSandboxResponse(...)           | 将沙箱 ID 和状态交回 SDK。
       return response
```

### 2.1 展开 [5] · 一个 Pod 就绪后，控制器向哪里写什么？

kubelet 把状态写在 **Pod** 上。OpenSandbox 控制器观察到所属 Pod 的变化后，在下一轮 `Reconcile()` 中读取这些 Pod，把结果写到它们所属的 **BatchSandbox** 上。沿用序号 0 的副本，假设它已正常就绪，Pod IP 为 `10.42.0.7`。下面并排展示两个对象的相关字段。

```text
Pod <sandbox_id>-0                       BatchSandbox <sandbox_id>
status.phase = Running                   status.replicas = 1
Ready condition = True                   status.ready = 1
                                         status.phase = Succeed
status.podIP = 10.42.0.7                 annotations["sandbox.opensandbox.io/endpoints"]
                                           = '["10.42.0.7"]'
```

`status.ready` 数的是正在运行、已就绪且未进入删除的 Pod。正常冷创建时，有就绪副本便可得到 `Succeed`。控制器先按需更新 `/status`，再检查端点注解是否需要更新。注解里保存 Pod IP，SDK 稍后还要按端口向 Server 查询 execd 的访问地址。

### 2.2 展开 [6] · 同时创建很多份沙箱，Server 怎样只唤醒对应的请求？

假设同一个 Server 进程在同一命名空间里同时等候两份 BatchSandbox，名称为 `a` 和 `b`。等待函数各自登记名称。Server 的 Kubernetes 客户端为同一种资源和命名空间复用一个 informer，由它向 kube-apiserver 做 List/Watch、维护本地缓存，并按事件中的对象名称分发。

```text
kube-apiserver                 Server: shared informer          Server: waiting requests
|-- BatchSandbox b updated --->|-- notify("b") ---------------->| create(b)  | 醒来，检查 b。
|                              |                                | create(a)  | 继续等 a。
```

订阅之后，等待函数先读当前对象，已经满足条件就立即返回。还要继续等时，匹配的更新可以将它唤醒；同名、同 UID 等条件符合时，可以直接使用事件携带的对象。到了复查间隔还没有事件，也会再读。普通读取优先取已同步的缓存，取不到才向 kube-apiserver 发 GET。订阅不可用时，等待函数按间隔复查。

这解释了并发申请时省下的开销：每份沙箱仍有自己的创建写入和等待条件，同一进程中的这些等待请求可以共用到 kube-apiserver 的观察。

### 2.3 展开 [7] · 哪个状态结束等待，谁收到 202？

沿用 §2.1 的例子，注意下面三个值分别属于哪个对象或接口。

```text
BatchSandbox.status.phase        Succeed      | 控制器看到已有就绪副本。
get_status(workload)["state"]    Running      | Server 映射出的沙箱状态。
POST /sandboxes                  HTTP 202     | SDK 收到响应，内含原 sandbox_id 和状态。
```

等待函数接受 `Running` 或 `Allocated`。本例走 `Running`。在缺少可映射阶段、需要依据 IP 和副本状态判断的分支里，provider 也可能给出 `Allocated`。两者都会让 `_wait_for_sandbox_ready()` 把工作负载对象交回 `create_sandbox()`，由外层构造创建响应。

**202 回答的是 Server 何时答复创建请求。** SDK 拿到 ID 后会查询 execd 端点，默认还要等 `GET /ping` 成功，才把可用的 `Sandbox` 句柄返回给调用方。[Topic 01 · SDK 何时交回句柄](../../../01-sandbox-core/steps/step-001-create-sandbox/README.md)

<details>
<summary>源码对照 · OpenSandbox c86fd198</summary>

- **[5] 控制器**　[协调入口](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_controller.go#L235-L278) · [汇总 Pod 计数和 IP](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_status.go#L440-L486) · [就绪副本与 Succeed](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_status.go#L556-L566) · [按顺序写状态和端点注解](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_status.go#L629-L707)
- **[6] Server**　[按名称订阅工作负载](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/batchsandbox_provider.py#L887-L909) · [共享 informer](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/client.py#L113-L150) · [按名称分发事件](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/informer.py#L450-L464) · [缓存与 GET](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/client.py#L209-L247) · [订阅、读取与等待](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/kubernetes_service.py#L440-L531)
- **[7] 创建响应**　[阶段映射](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/batchsandbox_provider.py#L119-L130) · [按 IP 与副本状态判断的后备分支](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/batchsandbox_provider.py#L1387-L1410) · [等待成功条件](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/kubernetes_service.py#L530-L545) · [返回创建响应](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/kubernetes_service.py#L1240-L1278) · [POST 路由和 HTTP 状态码](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/api/lifecycle.py#L62-L97)

</details>

## 3 章末 · 把状态返回放回同一次沙箱创建请求

```text
编号  Python SDK              OpenSandbox Server            kube-apiserver            BatchSandbox controller  kube-scheduler / kubelet  | 注释
      |-- POST /sandboxes --->|                             |                         |                        |                         | SDK 申请一份 alpine 沙箱。
[1]   |                       | create_workload()           |                         |                        |                         | 组装单副本 BatchSandbox。
[2]   |                       |-- POST BatchSandbox ------->|                         |                        |                         | 提交 BatchSandbox。
      |                       |<- created BatchSandbox -----|                         |                        |                         | Server 开始等候。
      |                       | subscribe_workload(...)     |                         |                        |                         | 原请求进入等待，可以与控制器并行。
[3]   |                       |                             |-- BatchSandbox event -->|                        |                         | 控制器发现缺少序号 0。
      |                       |                             |                         | GetPodFromTemplate(...)|                         | 控制器用模板补序号 0。
[4]   |                       |                             |<- POST Pod -------------|                        |                         | 创建 <sandbox_id>-0。
      |                       |                             |<- bind Pod --------------------------------------|                         | scheduler 为 Pod 绑定节点。
      |                       |                             |-- assigned Pod --------------------------------->|                         | kubelet 发现本机 Pod，调用运行时。
      |                       |                             |<- Pod status ------------------------------------|                         | kubelet 上报 Pod 状态。
      |                       |                             |-- Pod update ---------->|                        |                         | 所属 Pod 的变化触发再次协调。
      |                       |                             |                         | buildRuntimeView(...)  |                         | 从所属 Pod 汇总副本状态和 IP。
[5]   |                       |                             |<- status / annotations -|                        |                         | 写回 BatchSandbox 的状态和 Pod IP。
[6]   |                       |<- BatchSandbox update ------|                         |                        |                         | Server 取得这份沙箱的新状态。
      |                       | get_status(workload)        |                         |                        |                         | 本例将 Succeed 映射为 Running。
[7]   |<- 202 + sandbox_id ---|                             |                         |                        |                         | SDK 收到创建答复。
```

沿一份申请看，**[2] 和 [4] 创建了 BatchSandbox 与 Pod，[5] 把实际运行情况写回 BatchSandbox，[6] 和 [7] 让等待这份沙箱的 SDK 收到答复。** 至此可以接回 Topic 01 的下一行：拿这个 ID 去找 execd。[SDK 查询执行端点](../../../01-sandbox-core/steps/step-001-create-sandbox/README.md)
