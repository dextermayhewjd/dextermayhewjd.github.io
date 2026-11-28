# S01 · kube-apiserver 接收创建请求

Python 想在 `default` 里创建一个叫 `sandbox-demo` 的 Pod。**谁接收这个请求，又凭什么告诉 Python 创建成功？**

请求到达 kube-apiserver 后，里面有两段代码接手。**HTTP 处理函数**把 POST 请求体读成 Pod 对象；**Pod storage** 是它调用的存储接口，负责创建这条 Pod 记录。处理函数等接口交回创建好的对象，再向 Python 返回 `201 Created` 和对象内容。

## 整体位置 · 从创建一个沙箱到可以发命令

沿同一个 `sandbox-demo` 从上往下读。箭头旁写的是这一环节交出的结果，`<-- 本章` 标出当前阅读位置。

```text
Python 提交 sandbox-demo 的 Pod 描述
  |
  v
S01  kube-apiserver 接收 POST，交给 Pod 存储接口   <-- 本章
  |
  v
S02  存储接口把 Pod 对象写入 etcd
  |    +-- 写入成功 --> API Server 把创建结果（201）交回 Python
  |
  v
S03  kube-scheduler 通过 API 看到待调度 Pod，绑定节点
  |
  v
S04  对应节点的 kubelet 通过容器运行时启动容器
  |
  v
S05  kubelet 上报状态 --> API Server --> Python 通过 Watch 观察

S06  另一种入口：提交 Job --> Job 控制器通过 API 创建 Pod --> 接回 S03
```

下面把 kube-apiserver 内部的两段代码画成相邻两列。Python 到中间列是 HTTP 请求，中间列到右列的 `Create(obj)` 是服务端内部调用。[主题总览](../../README.md)

```text
                            +--------------- kube-apiserver ---------------+
        Python client       | HTTP handler                     Pod storage |
             |              +------|--------------------------------|------+
             |                     |                                |
 [1]         |-- POST + Pod JSON ->|                                |
 [2]         |                     |-- Create(obj) ---------------->|
             |                     |                                | [+]
 [3]         |                     |<-- created Pod ----------------|
 [4]         |<-- 201 + Pod JSON --|                                |
```

沿左栏从 [1] 读到 [4]，每个编号对应一次交接。`[+]` 表示存储接口内部暂时收起，下一章从这里打开。右边的 Pod storage 是 API Server 调用的 Pod 存储接口。它先交回创建结果，API Server 才向 Python 返回 201。

## 1. Python 交出去的是什么

假设脚本已连接到集群。把下面的 POST 读成一句话就够了：**请在 `default` 中创建一个叫 `sandbox-demo` 的 Pod，容器用 `busybox:1.36.1` 镜像，启动后运行 `sleep 600`。** 对着请求找出名字、镜像和命令这三个值，其他字段可以在回查时再看。

```http
POST /api/v1/namespaces/default/pods
Content-Type: application/json

{
  "apiVersion": "v1",
  "kind": "Pod",
  "metadata": {"name": "sandbox-demo"},
  "spec": {
    "restartPolicy": "Never",
    "containers": [
      {"name": "sandbox", "image": "busybox:1.36.1", "command": ["sleep", "600"]}
    ]
  }
}
```

第一行告诉服务端**要做什么、在哪里做**。`POST` 表示创建，路径末尾的 `namespaces/default/pods` 指向 `default` 里的 Pod 集合。下面的 JSON 告诉服务端**要创建什么样的 Pod**。`metadata.name` 给整个 Pod 起名，`spec.containers` 描述里面要运行的容器。

<details>
<summary>高并发时回查 HTTP 429</summary>

多个 API Server 实例可以共同提供统一入口。若创建请求收到 429，先看客户端提交速率和服务端的限流响应。流量控制过滤器拒绝请求时会写入 `Retry-After` 和 429。

</details>

## 2. kube-apiserver 怎样接手

顺着图中间的 `HTTP handler` 一列，看同一个 `sandbox-demo` 的描述怎样进来、又怎样出去。

先看三个动作和它们交出的结果，再用下面的树看第 2 步里面是谁调用谁。

| 动作 | 关键调用 | 谁拿到什么 |
| --- | --- | --- |
| 1. 读配置 | `decoder.Decode` | 处理函数拿到 Pod 描述 `obj` |
| 2. 请求创建 | `finisher.FinishRequest` | 创建回调完成后，处理函数接回 `result` |
| 3. 回传结果 | `transformResponseObject` | Python 收到 HTTP 201 和创建好的 Pod |

下面是同一次普通创建请求的局部调用树。根是 `createHandler` 返回的 HTTP 处理函数。

```text
HTTP handler
|-- [1] decoder.Decode(...)
|-- [2] finisher.FinishRequest(...)
|   `-- callback
|       `-- requestFunc()
|           `-- r.Create(..., obj, ...)
`-- [3] transformResponseObject(..., result)
```

代入请求里的 `command: ["sleep", "600"]` 看一遍。第 1 步从 JSON 读出这个字段，第 2 步把它作为 Pod 的启动配置交给存储接口。创建结果沿第 2 步的缩进返回，处理函数才接着走第 3 步。这样就能在树上找到 **201 的依据**：Pod 对象已经创建成功。容器何时执行这条命令，还要看后面工作节点的动作。

**创建是异步的吗？** 先看 API Server 正在等谁。正常创建时，`FinishRequest` 让回调在另一个 goroutine 中执行，处理当前 HTTP 请求的一方仍等它交回创建结果。Pod storage 成功写入 Pod 对象并返回后，API Server 才回复 HTTP 201，响应体里是创建好的 Pod 对象。Python 用异步客户端 `await` 这次请求，等到的就是这个响应。调度节点和启动容器由其他组件独立推进，属于另一次等待。[本章交流记录](flow.md)

<details>
<summary>对照本地 Go 源码看这三次交接</summary>

本节按本地 checkout `/home/hongshi/projects/kubernetes` 的提交 `1dc6ca798017266904fccdceb48f27fee5286723` 静态核对。请求和响应是教学示例。

| 位置（相对 checkout） | 看什么 |
| --- | --- |
| `pkg/registry/core/rest/storage_core.go:238` | 核心资源名称 pods 对应的存储实现 |
| `staging/src/k8s.io/apiserver/pkg/endpoints/installer.go:937` | 安装 POST 路由 |
| `staging/src/k8s.io/apiserver/pkg/endpoints/handlers/create.go:245` | CreateResource 接到 createHandler |
| `staging/src/k8s.io/apiserver/pkg/endpoints/handlers/create.go:127` | 解码请求体 |
| `staging/src/k8s.io/apiserver/pkg/endpoints/handlers/create.go:184` | requestFunc 内部调用 r.Create |
| `staging/src/k8s.io/apiserver/pkg/endpoints/handlers/create.go:227` | 设置成功响应码并写回结果 |
| `staging/src/k8s.io/apiserver/pkg/server/filters/priority-and-fairness.go:377` | 流量控制过滤器返回 429 |

</details>

## 3. Python 收到的 Pod 对象长什么样？

回到章首的三条泳道，从上往下跟同一次请求。中间一列把 POST 请求体解码成 `obj`，交给右侧的 Pod storage。这一节重点读向左的两根箭头 `[3]` 和 `[4]`。

```text
                            +--------------- kube-apiserver ---------------+
        Python client       | HTTP handler                     Pod storage |
             |              +------|--------------------------------|------+
             |                     |                                |
 [1]         |-- POST + Pod JSON ->|                                |
 [2]         |                     |-- Create(obj) ---------------->|
             |                     |                                | [+]
 [3]         |                     |<-- created Pod ----------------|
 [4]         |<-- 201 + Pod JSON --|                                |
```

右侧交回的 `result` 是创建好的 Pod。中间的 HTTP 处理函数把它编码成 JSON，随 HTTP 201 交回左侧的 Python。

**创建响应节选**（教学示例，UID 和资源版本用占位值表示）

```http
HTTP/1.1 201 Created
Content-Type: application/json

{
  "apiVersion": "v1",
  "kind": "Pod",
  "metadata": {
    "name": "sandbox-demo", "namespace": "default",
    "uid": "<集群分配的 UID>", "resourceVersion": "<资源版本>"
  },
  "spec": {
    "containers": [
      {"name": "sandbox", "image": "busybox:1.36.1", "command": ["sleep", "600"]}
    ]
  },
  "status": {"phase": "Pending"}
}
```

对照第 1 节的 POST，`spec` 里还能找到你提交的 `sleep 600`。返回对象多了集群分配的 UID 和资源版本，创建时的 `status.phase` 是 `Pending`。所以 Python 已经拿到了这个 Pod 的身份和配置，容器启动还要等后续状态更新。

## S01 章末全图 · 从 Python 提交 Pod，到收到创建结果

```text
                            +--------------- kube-apiserver ---------------+
        Python client       | HTTP handler                     Pod storage |
             |              +------|--------------------------------|------+
             |                     |                                |
 [1]         |-- POST + Pod JSON ->|                                |
 [2]         |                     |-- Create(obj) ---------------->|
             |                     |                                | [+]
 [3]         |                     |<-- created Pod ----------------|
 [4]         |<-- 201 + Pod JSON --|                                |
```

Pod storage 在 `[3]` 把创建好的 Pod 对象交回 handler，handler 才在 `[4]` 向 Python 返回 HTTP 201 和 Pod JSON。

**接到 S02。** 下一章打开 `[2]` 和 `[3]` 之间的 `[+]`，看 Pod storage 怎样把对象写入 etcd，以及凭什么能交回 `created Pod`。[沿这次创建继续看 S02](../step-002-etcd-pod-object/README.md)
