# O03 · 多份 Harbor Trial 并发时，哪些请求会到 kube-apiserver？

[OpenSandbox 首页](../../../../README.md) · [回看 O02](../step-002-execd-endpoint/README.md) · [回看 Harbor H05](../../../../../../harbor/topics/01-trial-sandbox-backend/steps/step-005-trial-job-result/README.md) · [本步交流记录](flow.md)

H05 的独立验证给 Trial #01 先后用了 Agent 环境和 Verifier 环境。这一章先跟其中一份沙箱，分清创建、查询、执行和释放各自的接收方，再把次数放大到整批 Job。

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

**【本章】O03 从整批 Trial 回看这张图。** 将创建、探测、执行和回收按接收方计数，分别看 OpenSandbox Server、kube-apiserver 和 execd 收到哪些请求。H05 采用独立验证时，Verifier 环境沿自己的 `sandbox_id` 再走一遍创建与回收。

</details>

## 1. 章首 · 沿用 O02 的请求路径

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

此时有两种可观察的结果。Server 知道这份工作负载是什么状态，`execd` 知道一次命令执行产生了什么输出。要判断控制面负载，先看每一个 HTTP 请求发给谁。

## 2. 章中 · 创建、就绪检查、命令和回收分别算在哪里？

### 2.1 等就绪的一轮检查，会产生哪些读取？

```text
Harbor / SDK                OpenSandbox Server            kube-apiserver     execd      | 注释
|                           |-- List / Watch ------------>|                  |          | 共享 informer 先取对象，再订阅变更。
|                           |<-- workload updates --------|                  |          | Server 用收到的变化维护本地缓存。
|                           |                             |                  |          |
|-- GET /sandboxes/{id} --->|                             |                  |          | Harbor 等就绪时，get_info() 查看沙箱状态。
|                           | get_if_synced(name)         |                  |          | 缓存已同步且命中时，从本地取对象。
|                           |-- GET BatchSandbox -------->|                  |          | 缓存没给出对象时才发起这个读取。
|<-- SandboxInfo -----------|                             |                  |          | Server 返回工作负载的状态。
|-- GET /ping -------------------------------------------------------------->|          | 同一轮的健康探测。直连时由 execd 回答。
```

图中 `informer` 是 Server 内共享的 Kubernetes 对象缓存，通过 List 取得快照，再从列表的 `resourceVersion` 接着 Watch。对同类资源和命名空间的多份等待可以共用它。Harbor 的 `get_info()` 到达 OpenSandbox Server，只有需要回源读取对象时才产生图中的 Kubernetes GET。同一轮的 `is_healthy()` 走执行端点，代理模式下会多经过 Server。

### 2.2 把一次沙箱的操作按接收方计数

| 操作 | 首先由谁处理 | 怎样影响 kube-apiserver |
| --- | --- | --- |
| 创建 `POST /sandboxes` | OpenSandbox Server | provider 写入一个 BatchSandbox，控制器另行创建 Pod，并在有变化时回写状态和端点。 |
| 查 `get_info()` 或首次取端点 | OpenSandbox Server | 服务端读取工作负载。已同步的 informer 命中可就地返回，未命中时回源 GET。共享 List/Watch 本身也占用 Kubernetes API。 |
| 健康检查 `/ping` 或命令 `/command` | 直连由 execd 处理。选代理时 Server 先接收、再转发。 | 直连的数据请求发往 Pod。代理每次解析后端端点，查询工作负载时可能产生 Kubernetes 读取。 |
| 停止 `stop(delete=...)` | Harbor 按配置调用 SDK | `delete=True` 时 `kill()` 经 Server 请求删除 BatchSandbox，之后由 Kubernetes 回收。`delete=False` 时 Harbor 仅调用 `close()` 释放本地客户端资源。 |

### 2.3 Harbor 示例的 24 次 Trial，能从配置算出什么？

沿 H05 的正常路径，假设 **24 次 Trial 都走到独立验证、每个环境新建一次、无重试、`delete=True`**。每次有一份 Agent 沙箱和一份 Verifier 沙箱，整批会向 OpenSandbox Server 发出 **48 次创建和 48 次删除**。这是任务全程的总数。H05 先收尾 Agent 环境，再启动独立验证环境，两份沙箱在一个 Trial 中先后申请。

就绪检查的频率取决于同时等待的环境数。比如有 4 个环境持续等待，假设每两秒各完成一轮检查，平均每秒约有 2 次 `get_info()` 发给 Server、2 次 `/ping` 发给执行端点。要换算 kube-apiserver 实际每秒处理多少次，还需要缓存命中、Watch 重连及控制器写入等运行数据。

<details>
<summary>源码对照 · 按图中的交接顺序打开</summary>

1. 从 Harbor 的等待循环进入，找到每一轮的状态读取、健康探测和间隔。 [等待循环](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L459) · [状态读取](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L497) · [SDK 健康探测](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/sandbox.py#L454)
2. 在服务端区分缓存读取、回源读取和共享订阅。 [缓存与 GET 回退](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/client.py#L209) · [按资源范围获取 informer](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/client.py#L113) · [List 快照](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/informer.py#L332) · [从 RV 接续 Watch](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/informer.py#L388)
3. 把代理的端点查询与环境删除分开计数。 [代理每次解析目标](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/api/proxy.py#L448) · [Harbor 按配置停止环境](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L563) · [kill 和 close](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/sandbox.py#L405) · [provider 提交删除](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/batchsandbox_provider.py#L928)
4. 回 H05 对照为什么一次 Trial 可以使用两个环境。 [独立验证分支](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/trial/trial.py#L1029)

</details>

## 3. 章末 · 把回收接回同一份沙箱的生命周期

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
|                             |                            |                |         |
|-- DELETE /sandboxes/{id} -->|                            |                |         | H05 选择 delete=True 时调用 kill()。
|                             |-- delete BatchSandbox ---->|                |         | Kubernetes 接受资源删除，继续回收。
|<-- 204 ---------------------|                            |                |         | Server 确认删除请求已被接受。
| close()                     |                            |                |         | Harbor 释放本地句柄。
```

图中跟到一份沙箱的删除请求被接受和本地句柄关闭。独立 Verifier 环境沿自己的 ID 再走一遍。回到 Harbor 后，`TrialResult` 和整批 `JobResult.stats` 的去向可以接回 H05。 [回到 Harbor H05](../../../../../../harbor/topics/01-trial-sandbox-backend/steps/step-005-trial-job-result/README.md)
