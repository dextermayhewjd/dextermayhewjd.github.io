# O02 · SDK 怎样从沙箱 ID 找到 execd，并把 pwd 送进去？

[OpenSandbox 首页](../../../../README.md) · [回看 O01](../step-001-create-workload/README.md) · [回看 Harbor H04](../../../../../../harbor/topics/01-trial-sandbox-backend/steps/step-004-opensandbox-exec/README.md) · [本步交流记录](flow.md)

O01 的创建响应给出了 `sandbox_id`。H04 执行 `pwd` 时，用的已经是带有执行地址的 SDK 句柄。两处之间还发生了一次端点查询。先追地址的来源，再跟命令的去向。

## 0. 读前定位 · 本章在一份沙箱的生命周期中在哪里？

<details>
<summary>展开首页架构和本章在全程图中的位置</summary>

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

图中跟随 Trial #01 的 Agent 沙箱，沿直连 `execd`、`delete=True` 的配置阅读。

```text
Harbor Environment     Python SDK                 OpenSandbox Server         Kubernetes                execd   | 注释
|-- Sandbox.create() ->|                          |                          |                         |       | H03 启动环境。
|                      |-- POST /sandboxes ------>|                          |                         |       | O01 入口。
|                      |                          |-- create BatchSandbox -->|                         |       | provider 提交资源。
|                      |                          |                          | controller: create Pod  |       | 控制器按模板创建 Pod。
|                      |                          |<-- workload state -------|                         |       | Server 观察 BatchSandbox 状态。
|                      |<-- 202 + id + status ----|                          |                         |       | O01 出口，创建答复回到 SDK。

|                      |-- GET endpoint --------->|                          |                         |       | 【本章】O02 用这个 id 查询 44772 端口。
|                      |<-- Endpoint -------------|                          |                         |       | SDK 得到执行地址。
|<-- Sandbox handle ---|                          |                          |                         |       | 句柄交回 Harbor。
| _wait_until_ready()  |                          |                          |                         |       | 经 SDK 查工作负载状态、探测 execd。

|-- commands.run(pwd) >|                          |                          |                         |       | H04 发出命令。
|                      |-- POST /command ------------------------------------------------------------->|       | 【本章】O02 展开命令如何到达 execd。
|                      |<-- StreamEvents --------------------------------------------------------------|       | 执行事件流回到 SDK。
|<-- Execution --------|                          |                          |                         |       | Harbor 整理成 ExecResult。

|-- kill() ----------->|                          |                          |                         |       | H05 按配置释放远端沙箱。
|                      |-- DELETE sandbox ------->|                          |                         |       | 按 id 请求删除。
|                      |                          |-- delete BatchSandbox -->|                         |       | Kubernetes 开始回收资源。
|                      |<-- 204 ------------------|                          |                         |       | 删除请求已被接受。
|-- close() ---------->|                          |                          |                         |       | 释放本地 SDK 资源。
```

**O03 从整批 Trial 回看这张图。** 将创建、探测、执行和回收按接收方计数，分别看 OpenSandbox Server、kube-apiserver 和 execd 收到哪些请求。H05 采用独立验证时，Verifier 环境沿自己的 `sandbox_id` 再走一遍创建与回收。

</details>

## 1. 章首 · 接住 O01 的 id 和状态

```text
Harbor / SDK                  OpenSandbox Server           Kubernetes       execd     | 注释
|-- POST /sandboxes --------->|                            |                |         | Harbor H03 发起创建。
|                             |-- create BatchSandbox ---->|                |         | 控制器依据模板创建 Pod。
|                             |<-- workload state ---------|                |         | Server 取得可继续创建的状态。
|<-- 202 + id + status -------|                            |                |         | SDK 用这个 id 查询执行端点。
```

SDK 构建句柄时，用 `sandbox_id` 和 `execd` 的默认端口 `44772` 向 Server 查地址。图中简写为 `GET endpoint(id, 44772)`，SDK 发出的完整路由是 `GET /v1/sandboxes/{id}/endpoints/44772`。这个镜像创建分支还并行查询 egress 端点，下面沿执行命令用到的 `execd_endpoint` 阅读。

## 2. 章中 · 地址从哪里来，一条命令怎样往返？

### 2.1 在直连配置中，哪个字段提供 Pod IP？

```text
Source / field                                                               | 注释
Pod.status.podIP                                                             | 节点上报 Pod 的 IP。
  -> BatchSandbox.metadata.annotations["sandbox.opensandbox.io/endpoints"]   | 控制器把观测到的 IP 列表写回这个注解。
  -> BatchSandboxProvider.get_internal_endpoint(workload, port, id)          | provider 读取第一个 IP，配上 SDK 指定的端口。
  -> Endpoint.endpoint = <pod-ip>:44772                                      | SDK 用返回的地址构建命令服务。
```

这个注解属于 `BatchSandbox`。Server 取得这个对象后，provider 就能从注解拼出 `IP:端口`。SDK 把 `Endpoint` 交给命令服务和健康检查服务，后续的 `/command` 和 `/ping` 都使用它。

### 2.2 直连和 Server Proxy 分别把 POST 交给谁？

```text
SDK                                 OpenSandbox Server               execd          | 注释
|-- GET endpoint(id, 44772) ------->|                                |              | 两条路径都先向 Server 要地址。
|<-- Endpoint ----------------------|                                |              | 返回 Pod 地址或 Server Proxy 地址。
|                                   |                                |              |
|-- POST /command (pwd) -------------------------------------------->|              | 直连，由 execd 执行。
|<-- StreamEvents ---------------------------------------------------|              | 事件流直接回到 SDK。
|                                   |                                |              |
|-- POST .../proxy/44772/command -->|                                |              | 选择代理时，请求先到 Server。
|                                   | get_endpoint(id, 44772)        |              | 代理为这次请求重新解析后端地址。
|                                   |-- POST /command (pwd) -------->|              | Server 转发到同一沙箱的 execd。
|                                   |<-- StreamEvents ---------------|              | execd 返回输出与终止事件。
|<-- StreamEvents ------------------|                                |              | 代理把同一条流交还 SDK。
```

Harbor 的 `use_server_proxy` 默认是 `False`。设为 `True` 时，Server 返回以 `/sandboxes/{id}/proxy/44772` 结尾的地址，SDK 在后面拼上 `/command`。每次调用按配置选一条路径。执行后的返回过程相同。`execd` 发回事件流，SDK 汇成 `Execution`，Harbor 再取出 `stdout`、`stderr` 和 `return_code`。这个 OpenSandbox 版本把外部 Server Proxy 标为已弃用，启用 execd 签名密钥时会拒绝该代理选项。

**什么时候回查 Kubernetes？** 看到 `Pod IP` 可以回看 S05 的状态上报。部署若配置 `ingress.mode = "gateway"`，该 provider 会返回网关地址。Service DNS 是 Kubernetes 给 Service 的名称，本例从注解直接取得 Pod IP。另一种执行入口 `kubectl exec` 使用 `pods/exec` 子资源，经 kube-apiserver 转到 kubelet。图中的 `POST /command` 由沙箱内的 `execd` 接收。 [Kubernetes S05](../../../../../../kubernetes/topics/01-agent-sandbox-pod/steps/step-005-pod-status-watch/README.md) · [Service 的 DNS](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/) · [控制面与节点的通信](https://kubernetes.io/docs/concepts/architecture/control-plane-node-communication/)

<details>
<summary>源码对照 · 按图中的交接顺序打开</summary>

1. 先看谁查询 `44772`，以及端点绑定在哪个服务上。 [Server API 基址](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/config/connection.py#L276) · [端口常量](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/constants.py#L20) · [查询端点](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/sandbox.py#L736) · [构建命令服务](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/sandbox.py#L767)
2. 由 Pod 状态找到 BatchSandbox 注解，再沿 provider 解析地址。 [控制器读取 Pod IP](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_status.go#L452) · [控制器写入注解](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_status.go#L669) · [provider 读取第一个 IP](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/batchsandbox_provider.py#L1244) · [直连或网关地址](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/batchsandbox_provider.py#L1431)
3. 对照请求的入口、代理转发和执行端。 [返回代理地址的条件](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/api/lifecycle.py#L448) · [代理解析地址并转发](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/api/proxy.py#L432) · [execd 的 /command 路由](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/components/execd/pkg/web/router.go#L120)
4. 跟结果返回调用方，再对照 Kubernetes 的另一条执行路径。 [SDK 消费事件流](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/adapters/command_adapter.py#L179) · [Harbor 返回 ExecResult](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L716) · [kube-apiserver 的 pods/exec](https://github.com/kubernetes/kubernetes/blob/1dc6ca798017266904fccdceb48f27fee5286723/pkg/registry/core/pod/rest/subresources.go#L190)

</details>

## 3. 章末 · 从同一个 id 跟到 pwd 的返回

```text
Harbor / SDK                  OpenSandbox Server           Kubernetes       execd     | 注释
|-- POST /sandboxes --------->|                            |                |         | Harbor H03 发起创建。
|                             |-- create BatchSandbox ---->|                |         | 控制器依据模板创建 Pod。
|                             |<-- workload state ---------|                |         | Server 取得可继续创建的状态。
|<-- 202 + id + status -------|                            |                |         | SDK 用这个 id 查询执行端点。
|                             |                            |                |         |
|-- GET endpoint(id, 44772) ->|                            |                |         | 在构建句柄时查询 execd 地址。
|<-- Endpoint ----------------|                            |                |         | SDK 绑定命令和健康检查服务。
|-- GET /ping ------------------------------------------------------------->|         | 图中沿直连路径画，Harbor 等到探测成功。
|-- POST /command (pwd) --------------------------------------------------->|         | 可选代理路径在 O02 局部图展开。
|<-- StreamEvents ----------------------------------------------------------|         | SDK 汇成 Execution，Harbor 返回 ExecResult。
```

章末图保留默认直连路径。O03 从这些已经出现过的请求接下去，把等待就绪和 H05 释放沙箱的请求一起放回整批 Trial。 [进入 O03](../step-003-control-plane-load/README.md)
