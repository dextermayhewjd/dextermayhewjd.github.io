# Step 002 · OpenSandbox 控制器怎样按模板创建 Pod？

上一步，Python SDK 申请了一份 `alpine` 沙箱，OpenSandbox Server 已把 `replicas: 1` 和 Pod 模板写进 BatchSandbox。本步换到 **OpenSandbox 的 Go 控制器**。它独立部署在 Kubernetes 集群中，通过 kube-apiserver 观察同一份对象。本章沿冷创建路径，读到 API Server 接受控制器提交的 Pod。[Topic 02 架构与全程图](../../README.md) · [本步范围](01-scope.md)

**阅读顺序**　§1 接住 BatchSandbox → §2.1 找出缺少的副本 → §2.2 构造并提交 Pod → §3 接回调度与状态上报。

## 1 章首 · 在沙箱创建全程中，控制器从哪里接手？

```text
编号  Python SDK              OpenSandbox Server            kube-apiserver            BatchSandbox controller  kube-scheduler / kubelet  | 注释
      |-- POST /sandboxes --->|                             |                         |                        |                         |
[1]   |                       | create_workload()           |                         |                        |                         | 组装单副本 BatchSandbox。
[2]   |                       |-- POST BatchSandbox ------->|                         |                        |                         | 提交 BatchSandbox。
      |                       |<- created BatchSandbox -----|                         |                        |                         | Step 001 读到对象创建成功。
[3]   |                       |                             |-- BatchSandbox event -->|                        |                         | 观察到变化，读回对象并查找缺少的副本。
[4]   |                       |                             |<- POST Pod -------------|                        |                         | 按模板创建 Pod。Step 002 读到创建成功。
      |                       |                             |<- bind Pod --------------------------------------|                         | scheduler 观察待调度的 Pod，选定节点，向 API Server 提交绑定。
      |                       |                             |-- assigned Pod --------------------------------->|                         | 目标节点的 kubelet 通过 Watch 发现分给本机的 Pod，调用运行时启动容器。
      |                       |                             |<- Pod status ------------------------------------|                         | kubelet 向 API Server 上报 Pod 状态。
      |                       |                             |-- Pod update ---------->|                        |                         | OpenSandbox 控制器观察到 Pod 更新。
      |                       |                             |<- status / annotations -|                        |                         |
      |                       |<- BatchSandbox update ------|                         |                        |                         |
      |<- 202 + sandbox_id ---|                             |                         |                        |                         | SDK 收到沙箱 ID。
```

沿左侧编号读图。**[1]、[2]** 回顾 Step 001 的 Server 流程，**[3]、[4]** 是本章要展开的控制器流程。从控制器观察到 BatchSandbox 开始，读到它按模板提交 Pod 成功为止。下一行 `bind Pod` 接回 Kubernetes 的节点调度。[Step 001 章首图 B](../step-001-create-batchsandbox/README.md)

控制器启动时，`For(&BatchSandbox{})` 注册对 BatchSandbox 的观察，`Owns(&corev1.Pod{})` 也让所属 Pod 的变化触发重新协调。事件让一项带有**命名空间和名称**的请求进入协调队列；真正的模板由 `Reconcile()` 按这个键读回。

## 2 章中 · 控制器怎样从一份 BatchSandbox 得到一个 Pod？

**请求交接图**　沿用上章编号。[3] 查出缺哪个副本，[4] 创建这个副本的 Pod。正常冷创建时，读对象和列 Pod 使用控制器客户端的缓存视图，图中的 `POST Pod` 是本章追踪的写请求。

```text
      kube-apiserver            BatchSandbox controller          | 注释
      |-- BatchSandbox event -->|                                | 变化触发一次协调。
[3]   |                         | r.Get(...) / listPods(...)     | 按名称读对象，按归属找 Pod。
      |                         | needCreateIndex = [0]          | 本例缺第 0 个副本。
[4]   |                         | GetPodFromTemplate(...)        | 用模板构造本地 Pod 对象。
      |<- POST Pod -------------|                                | 控制器提交 <sandbox_id>-0。
      |-- created Pod --------->|                                | 创建成功，r.Create 返回 nil。
```

**函数调用图**　正常冷创建路径的教学裁剪。同一个 `batchSbx` 提供期望副本数和 Pod 模板。

```text
     BatchSandboxReconciler.Reconcile(ctx, req)
[3]    r.Get(..., batchSbx)                                | 读回这份工作负载。
       pods, err := r.listPods(..., batchSbx)
       r.scaleBatchSandbox(..., batchSbx.Spec.Template, pods)
         needCreateIndex = append(needCreateIndex, i)      | 只收集缺少的序号。
[4]      pod, err := utils.GetPodFromTemplate(...)
         pod.Name = fmt.Sprintf("%s-%d", batchSandbox.Name, idx)
         r.Create(ctx, pod)                                | 写入原生 Pod 对象。
```

### 2.1 展开 [3] · 有一份模板，为什么这次要创建 Pod？

`r.Get()` 按 `req.Namespace` 和 `req.Name` 读回 BatchSandbox。`listPods()` 在同一命名空间里，按 **BatchSandbox 的 UID** 查找归它所有的 Pod。`scaleBatchSandbox()` 随后按副本序号对照期望与实际。本例的第一次创建可以用三行读完：

```text
spec.replicas   = 1      | 期望的序号只有 0。
indexedPodMap   = {}     | 当前还没有属于它的 Pod。
needCreateIndex = [0]    | 本轮创建第 0 个副本。
```

如果后续协调已经看见序号 `0` 的 Pod，同样的期望值会得到空的 `needCreateIndex`。对于刚发出创建请求、缓存尚未看到 Pod 的间隔，控制器也会记录待观察的创建操作，避免立即重复提交。

### 2.2 展开 [4] · Pod 的镜像、名称和归属分别从哪里来？

`GetPodFromTemplate()` 新建一个 `corev1.Pod`，复制模板的 `spec`，并写入指向 BatchSandbox 的控制器引用。随后 `scaleBatchSandbox()` 设置索引标签、命名空间和名称。下面摘出本例创建请求中的字段，尖括号表示运行时填写的值。

```yaml
kind: Pod
metadata:
  name: <sandbox_id>-0
  namespace: <与 BatchSandbox 相同的 namespace>
  ownerReferences:
    - kind: BatchSandbox
      name: <sandbox_id>
      uid: <BatchSandbox 的 UID>
spec:
  containers:
    - name: sandbox
      image: alpine
```

`image: alpine` 来自 Step 001 的 `spec.template.spec`。名称末尾的 `-0` 来自本轮缺少的副本序号。控制器用 `r.Create(ctx, pod)` 把这个对象交给 kube-apiserver；调用成功时返回的错误值为 `nil`。**这一步得到的是一个可被调度的 Pod**。节点分配、容器启动和 SDK 的 `GET /ping` 都有各自后续的交接。

> 多份申请同时到达时，Go 控制器用 `MaxConcurrentReconciles` 控制并行协调数（本版本默认 32）。这里数的是并行处理的工作项；§2.1 的 `replicas` 数的是同一份 BatchSandbox 需要的 Pod。

<details>
<summary>源码对照 · OpenSandbox c86fd198</summary>

- [部署 Go 控制器](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/config/manager/manager.yaml#L11-L16) · [注册观察与并发设置](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_controller.go#L845-L857) · [默认并行协调数](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/cmd/controller/main.go#L64)
- [Reconcile 读回对象](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_controller.go#L108-L127) · [选择冷创建分支](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_controller.go#L207-L233) · [按归属列 Pod](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_controller.go#L492-L513)
- [核对已提交的创建操作和缺少的序号](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_controller.go#L720-L755) · [从模板复制 Pod 规格和所有者引用](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/utils/pod.go#L83-L109)
- [按序号命名，提交 Pod](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_controller.go#L755-L793)

</details>

## 3 章末 · 一份沙箱申请走到了第二笔写入

```text
      Python SDK              OpenSandbox Server            kube-apiserver            BatchSandbox controller          | 注释
      |-- POST /sandboxes --->|                             |                         |                                | 申请一份 alpine 沙箱。
[1]   |                       | create_workload(...)        |                         |                                | 以 sandbox_id 命名，模板指定 alpine，replicas=1。
[2]   |                       |-- POST BatchSandbox ------->|                         |                                | 第一笔写入。Server 提交组装好的对象。
      |                       |<- created BatchSandbox -----|                         |                                | 上一步交回工作负载对象。SDK 继续等待。
      |                       |                             |-- BatchSandbox event -->|                                | 变化触发一次协调。
[3]   |                       |                             |                         | r.Get(...) / listPods(...)     | 按名称读对象，按归属找 Pod。
      |                       |                             |                         | needCreateIndex = [0]          | 本例缺第 0 个副本。
[4]   |                       |                             |                         | GetPodFromTemplate(...)        | 用模板构造本地 Pod 对象。
      |                       |                             |<- POST Pod -------------|                                | 控制器提交 <sandbox_id>-0。
      |                       |                             |-- created Pod --------->|                                | 本章停在这里。Pod 已创建，等待调度。
```

两笔写入有不同的发起方。**[2] Server 提交 BatchSandbox，[4] 控制器提交 Pod。** 到这里接回 Kubernetes 原生的调度与节点启动。下一步沿相反方向追状态：节点上报 Pod 状态后，控制器怎样写回 BatchSandbox，等候中的 Server 又怎样取得这次更新？[Kubernetes S03 · 给 Pod 选节点](../../../../../kubernetes/topics/01-agent-sandbox-pod/steps/step-003-kube-scheduler/README.md) · [Step 003 · 从 Pod 状态到创建答复](../step-003-observe-sandbox-status/README.md)
