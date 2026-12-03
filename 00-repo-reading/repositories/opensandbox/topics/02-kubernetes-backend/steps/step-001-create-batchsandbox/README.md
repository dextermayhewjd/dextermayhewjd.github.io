# Step 001 · Server 怎样向 Kubernetes 提交一份 BatchSandbox？

## 1 章首 · 同一份沙箱申请，Docker 和 Kubernetes 后端分别怎样处理？

两张图都从一次 `Sandbox.create("alpine")` 开始。`POST /sandboxes` 中的 `/sandboxes` 是沙箱集合的地址。SDK 每调用一次，就申请创建一份沙箱，成功时收到一个 `sandbox_id`。为了看清 Server 收到同一个请求后会做什么，图 A 选 Docker 作对照，图 B 跟随本章的 Kubernetes 冷创建路径。[Topic 01 的创建图](../../../01-sandbox-core/steps/step-001-create-sandbox/README.md) · [本主题全程图](../../README.md)

**图 A · Docker 如何为一份沙箱启动主容器？**

```text
Python SDK              OpenSandbox Server            Docker Engine  | 注释
|-- POST /sandboxes --->|                             |              | 申请一份 alpine 沙箱。
|                       |-- create_container() ------>|              | Server 请求创建主容器。
|                       |<- container ID -------------|              | Docker 返回容器 ID。
|                       |-- container.start() ------->|              | Server 用该 ID 找到主容器并请求启动。
|                       |<- success ------------------|              | Docker 确认启动请求成功。
|<- 202 + sandbox_id ---|                             |              | SDK 收到 OpenSandbox 的沙箱 ID。
```

**图 B · Kubernetes 如何把同一份申请变成一个 Pod？**

```text
Python SDK              OpenSandbox Server            kube-apiserver            BatchSandbox controller  kube-scheduler / kubelet  | 注释
|-- POST /sandboxes --->|                             |                         |                        |                         | 同样申请一份 alpine 沙箱。
|                       | create_workload()           |                         |                        |                         | 组装 Pod 模板。replicas=1 表示请控制器按模板创建一个 Pod。
|                       |-- POST BatchSandbox ------->|                         |                        |                         | 第一笔写入。Server 提交一个 BatchSandbox 类型的对象，以 sandbox_id 命名。
|                       |<- created BatchSandbox -----|                         |                        |                         | 本步读到这里。API Server 已创建工作负载对象。
|                       |                             |-- BatchSandbox event -->|                        |                         | 集群里的 OpenSandbox 控制器观察到对象。
|                       |                             |<- POST Pod -------------|                        |                         | 第二笔写入。控制器按模板提交一个 Pod。
|                       |                             |<- bind Pod --------------------------------------|                         | kube-scheduler 选定节点，向 kube-apiserver 提交绑定。
|                       |                             |-- assigned Pod --------------------------------->|                         | 该节点的 kubelet 通过 Watch 发现分给自己的 Pod，调用容器运行时启动容器。
|                       |                             |<- Pod status ------------------------------------|                         | kubelet 向 kube-apiserver 上报这个 Pod 的状态。
|                       |                             |-- Pod update ---------->|                        |                         | OpenSandbox 控制器看到更新。
|                       |                             |<- status / annotations -|                        |                         | 控制器写回 BatchSandbox 的状态和端点信息。
|                       |<- BatchSandbox update ------|                         |                        |                         | Server 观察到工作负载满足创建请求的返回条件。
|<- 202 + sandbox_id ---|                             |                         |                        |                         | SDK 收到沙箱 ID，接回 Topic 01 的查端点和 ping。
```

读图时先看 Server 发出的第一条后端请求。图 A 请求 Docker 创建主容器，再用容器 ID 启动它。图 B 向 kube-apiserver 提交的是描述所需工作负载的 BatchSandbox，随后由控制器按模板创建 Pod。章中放大图 B 的第一笔写入，读到 Server 收到已创建的 BatchSandbox 为止。[Docker 创建与启动主容器](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/docker/container_ops.py#L515-L564) · [Kubernetes 后端等待工作负载](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/kubernetes_service.py#L1237-L1263)

## 2 章中 · 一份 alpine 沙箱申请，怎样变成第一笔 Kubernetes 写入？

章首图 A 中，Server 把 `alpine` 作为镜像参数交给 Docker Engine。第一笔创建请求成功后，Server 拿到容器 ID，可以用它启动主容器。

现在打开章首图 B 的同一段。Python 仍然申请一份 `alpine` 沙箱。这次 Server 要先写出一份 **Pod 模板**，把它装进一个 **BatchSandbox 对象**，再交给 kube-apiserver。沿着两步读：**[1] 写进去的对象长什么样？[2] 创建成功后，谁拿到什么？**

**请求交接图 · 从 SDK 的请求到 kube-apiserver 的答复**

```text
     Python SDK             OpenSandbox Server               kube-apiserver    | 注释
     |-- POST /sandboxes -->|                                |                 | SDK 申请一份沙箱，镜像为 alpine。
[1]  |                      | create_workload(...)           |                 | Server 组装 BatchSandbox，填入沙箱 ID、镜像和副本数。
[2]  |                      |-- POST BatchSandbox ---------->|                 | Server 将这个对象作为请求体提交。
     |                      |<- created BatchSandbox --------|                 | kube-apiserver 把已创建的对象返回给 Server。
```

**函数调用图 · 打开 Server 泳道里的 [1] 和 [2]**

下面裁出冷创建路径。左侧编号与上图一致，缩进表示进入被调用的方法。

```text
     KubernetesSandboxService.create_sandbox(request)
       sandbox_id = self.generate_sandbox_id()                       | 生成沙箱 ID。
[1]    self.workload_provider.create_workload(...)
         main_container = _build_main_container(...)                 | 镜像进入 Pod 模板。
         batchsandbox = self.template_manager.merge_with_runtime_values(...)
[2]      created = self.k8s_client.create_custom_object(             | 提交 BatchSandbox。
             ..., body=batchsandbox)
           obj = ...create_namespaced_custom_object(..., body=body)
           return obj                                                | 已创建的对象交回 provider。
```

### 2.1 展开 [1] · 请求里的 alpine 最后写在哪？

`create_workload()` 收到 `image_spec=request.image`。它先用 `image_spec.uri` 构造名为 `sandbox` 的主容器规格，再将这份规格放入 Pod 模板。下面从本例提交的对象里裁出相关字段。

```yaml
kind: BatchSandbox
metadata:
  name: <sandbox_id>
spec:
  replicas: 1
  template:
    spec:
      containers:
        - name: sandbox
          image: alpine
```

读这段时看三个值。**`alpine` 来自调用方**，决定主容器使用哪个镜像。**`metadata.name` 来自 Server 生成的沙箱 ID**，把工作负载和本次申请对应起来。**`replicas: 1` 由 provider 写入**，告诉后续控制器按这份模板准备一个 Pod。整个 YAML 描述的是一个 BatchSandbox，其中的 `template` 是以后创建 Pod 时使用的规格。

### 2.2 展开 [2] · 组装好的对象怎样写入，答复又回到哪里？

上一步得到的对象在 provider 里叫 `batchsandbox`。provider 调用 `create_custom_object(..., body=batchsandbox)`，所以进入 Kubernetes 客户端后，参数 `body` 指向的就是刚才那份对象。下面裁出发送与返回的代码。

```python
obj = self.get_custom_objects_api().create_namespaced_custom_object(
    group=group,
    version=version,
    namespace=namespace,
    plural=plural,
    body=body,
)
# 此处省略已配置 informer 时的本地记录。
return obj
```

> 本版本默认 `write_qps=0`，客户端直接提交。配置 `write_qps > 0` 后，客户端在发送前取写令牌，只有令牌耗尽时才等待。

**本步收在返回值。** kube-apiserver 返回已创建的 BatchSandbox，客户端用 `obj` 接住，provider 用 `created` 接住同一个结果，再从中取出对象名和 UID，交回 Server 的创建流程。

拿同一个 `alpine` 例子看，两条路径在这里汇合：

```text
之前的 Kubernetes 示例    Python 提交 Pod
                                      └─→ Pod 已创建 → scheduler 选节点 → kubelet 启动容器
当前的 OpenSandbox 示例   Server 提交 BatchSandbox
                                      └─→ 控制器按模板提交 Pod → 接回上面同一条调度流程
```

本节的 `created BatchSandbox` 对应第二条路径中 Server 提交工作负载后的答复。等控制器按模板创建了 Pod，两条路径才汇合。

<details>
<summary>源码对照 · OpenSandbox c86fd198</summary>

- [接收创建请求](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/api/lifecycle.py#L86-L98) · [生成 ID 并调用 provider](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/kubernetes_service.py#L1115-L1183)
- [冷创建与预热池分支](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/batchsandbox_provider.py#L375-L434) · [构造对象并提交](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/batchsandbox_provider.py#L550-L609)
- [建立令牌桶](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/client.py#L58-L69) · [写入前取令牌](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/client.py#L186-L207) · [QPS 与 burst 默认值](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/config.py#L766-L796)

</details>

## 3 章末 · Server 已提交 BatchSandbox，接下来谁创建 Pod？

```text
      Python SDK              OpenSandbox Server            kube-apiserver            BatchSandbox controller   | 注释
      |-- POST /sandboxes --->|                             |                         |                         | 申请一份 alpine 沙箱。
[1]   |                       | create_workload(...)        |                         |                         | 以 sandbox_id 命名，模板指定 alpine，replicas=1。
[2]   |                       |-- POST BatchSandbox ------->|                         |                         | 第一笔写入。Server 提交组装好的对象。
      |                       |<- created BatchSandbox -----|                         |                         | 本章读到这里。provider 取出 name 和 UID，SDK 仍在等待。

      |                       |                             |-- BatchSandbox event -->|                         | 下一章从这里接手。控制器观察到这份工作负载。
      |                       |                             |<- POST Pod -------------|                         | 第二笔写入。控制器按模板提交一个 Pod。
```

第一笔写入由 Server 提交 BatchSandbox，本章读到 kube-apiserver 返回已创建的对象。图中的空行标出阅读边界。[Step 002 · 控制器按模板创建 Pod](../step-002-create-pod/README.md) 接住这份 BatchSandbox，追踪第二笔写入。[控制器提交 Pod](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_controller.go#L786) · [Kubernetes S01 的原生 Pod 请求](../../../../../kubernetes/topics/01-agent-sandbox-pod/steps/step-001-kube-apiserver/README.md)
