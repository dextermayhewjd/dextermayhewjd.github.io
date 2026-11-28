# S05 · 容器已经启动，Python 怎样知道？

[回看 S04 · kubelet 怎样让容器跑起来？](../step-004-kubelet-container-start/README.md) · [本步交流记录](flow.md)

## 导言 · 谁能看到 `sleep 600` 已经在运行？

S04 的 `[11]` 停在 `worker-a`。容器运行时启动了 `default/sandbox-demo` 中名为 `sandbox` 的 BusyBox 容器，成功答复回到 kubelet。最初提交这个 Pod 的 Python 程序，此前在 `[4]` 收到的是创建成功的 `201`。它怎样知道此刻可以尝试向这个容器发出第一条命令？

跟着同一个 Pod 看两次交接。先看 kubelet 怎样把节点上观察到的运行情况写进 Pod 的 `status`，再看 Python 怎样通过 API 读到这次更新。

## 整体位置 · 从创建一个沙箱到可以发命令

```text
Python 提交 sandbox-demo 的 Pod 描述
  |
  v
S01  kube-apiserver 接收 POST，交给 Pod 存储接口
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
S05  kubelet 上报状态 --> API Server --> Python 通过 Watch 观察   <-- 本章

S06  另一种入口：提交 Job --> Job 控制器通过 API 创建 Pod --> 接回 S03
```

本章接住的是已启动的进程，读到 Python 在 Pod 对象里找到目标容器的运行状态。

| 图 | 这张图回答什么 | 读图时看哪里 |
| --- | --- | --- |
| 图一 | 上一步的启动答复交给了谁？ | 对照左端的 `[4]` 和右端的 `[11]`。 |
| 图二 | 节点上的运行状态怎样经 API Server 传到 Python？ | 跟着 `[12]` 的运行时观察、`[13]` 的状态上报和 `[14]` 的对象更新。 |
| 图 3A | kubelet 怎样写出运行状态？ | 看运行时的答复如何成为目标容器的 `state.running`。 |
| 图 3B | Python 怎样读到运行状态？ | 先检查 List 快照，尚未看到目标容器运行时才接续 Watch。 |

## 1. 上一步的整体框架｜S04 的 `StartContainer` 成功答复到了谁手里？（图 1）

```text
         Python               kube-apiserver            etcd              kube-scheduler     kubelet (worker-a)                         CRI runtime
         |                    |<- List/Watch Pods ------------------------|                  |                                          |
         |                    |<- List/Watch Pods (spec.nodeName=worker-a) ------------------|                                          |

[1]      |-- POST + Pod ----->|                         |                 |                  |                                          |
[2]-[3]  |                    |-- save Pod ------------>|                 |                  |                                          |
         |                    |<- OK + revision --------|                 |                  |                                          |
[4]      |<- 201 + Pod -------|                         |                 |                  |                                          |

[5]      |                    |-- ADDED: sandbox-demo ------------------->|                  |                                          |
[6]      |                    |<- Bind: target=worker-a ------------------|                  |                                          |
[6a]     |                    |-- nodeName=worker-a --->|                 |                  |                                          |
[6b]     |                    |<- OK + revision --------|                 |                  |                                          |
[7]      |                    |-- bind success -------------------------->|                  |                                          |
[8]      |                    |-- Pod: sandbox-demo ---------------------------------------->|                                          |

[9]      |                    |                         |                 |                  |-- RunPodSandbox ------------------------>|
         |                    |                         |                 |                  |<- podSandboxID --------------------------|
[10]     |                    |                         |                 |                  |-- CreateContainer(podSandboxID, ...) --->|
         |                    |                         |                 |                  |<- containerID ---------------------------|
[11]     |                    |                         |                 |                  |-- StartContainer(containerID) ---------->|
         |                    |                         |                 |                  |                                          | sleep 600
         |                    |                         |                 |                  |<- success -------------------------------|
```

`[11]` 右边已有 `sleep 600` 进程。要让 Python 看见这个事实，还需要有人观察容器并更新 `default/sandbox-demo`。图二从这里接出状态回报路径。

## 2. 本章新增的整体流程｜节点上的运行状态怎样传到 Python？（图 2）

```text
         Python                     kube-apiserver          etcd                    kubelet (worker-a)                      CRI runtime   这一行在做什么
         |- LIST Pods ------------->|                       |                       |                                       |             Python 查询 default 里名叫 sandbox-demo 的 Pod。
         |< PodList + RV -----------|                       |                       |                                       |             API Server 返回匹配的 Pod 列表和列表版本 RV。
         |- WATCH from RV --------->|                       |                       |                                       |             Python 从这个版本接着观察这个 Pod。

[11]     |                          |                       |                       |- StartContainer(containerID) -------->|             kubelet 请运行时启动目标容器。
         |                          |                       |                       |< success -----------------------------|             运行时把启动成功的答复交给 kubelet。

[12]     |                          |                       |                       |- ContainerStatus(containerID) ------->|             kubelet 查询这个容器现在是什么状态。
         |                          |                       |                       |< CONTAINER_RUNNING -------------------|             运行时回答：容器正在运行。
[13]     |                          |< PATCH pods/sandbox-demo/status --------------|                                       |             kubelet 向 API Server 上报同一个 Pod 的新状态。
[13a]    |                          |- update Pod status -->|                       |                                       |             API Server 把更新后的 Pod 状态写入 etcd。
[13b]    |                          |< OK + revision -------|                       |                                       |             etcd 向 API Server 确认写入成功。
[14]     |< MODIFIED: Pod ----------|                       |                       |                                       |             Python 从刚才的 Watch 收到更新后的 Pod。
```

图顶三行画的是 Python 已开始观察的情形。RV 是 List 返回的列表版本（`metadata.resourceVersion`）。从 `[12]` 往下读，可以看到 kubelet 查询运行时、上报状态，直到 Python 在 `[14]` 收到更新后的 Pod。

## 3. 展开图 2｜谁写出运行状态，谁根据它作判断？

### 3.1 节点端｜kubelet 怎样写出运行状态？（图 3A）

```text
       kube-apiserver           etcd                 kubelet (worker-a)          CRI runtime    这一行在做什么
[12]   |                        |                    |-- ContainerStatus(id) --->|              查询容器现在的状态。
       |                        |                    |<-- CONTAINER_RUNNING -----|              运行时答复：容器正在运行。
       |                        |                    |  state.running            |              kubelet 记下目标容器的启动时间。
       |                        |                    |  SetPodStatus(...)        |              将整理好的 Pod 状态交给 status manager。
[13]   |<-- PATCH /status ---------------------------|                           |              status manager 异步上报状态。
[13a]  |-- update Pod status -->|                    |                           |              API Server 将更新后的 Pod 持久化到 etcd。
[13b]  |<-- OK + revision ------|                    |                           |              etcd 向 API Server 确认这次写入。
```

下面两行分别摘自整理容器状态和同步 Pod 的函数。第一行记下启动时间，第二行把整理好的 Pod 状态交给 status manager，由它异步上报。

```go
status.State.Running = &v1.ContainerStateRunning{StartedAt: metav1.NewTime(cs.StartedAt)}
kl.statusManager.SetPodStatus(logger, pod, apiPodStatus)
```

<details>
<summary><strong>源码对照｜查询运行时、整理状态、上报变化</strong></summary>

| 交接 | 谁拿到什么 | 源码入口 |
| --- | --- | --- |
| `[12]` 查询容器 | 以 kubelet 周期性检查运行时的正常路径为例，按容器 ID 取得状态。节点侧的 Pod 状态缓存保存观察结果，Pod worker 在后续同步时取出。 | [ContainerStatus](https://github.com/kubernetes/kubernetes/blob/1dc6ca798017266904fccdceb48f27fee5286723/pkg/kubelet/kuberuntime/kuberuntime_container.go#L720) · [更新缓存](https://github.com/kubernetes/kubernetes/blob/1dc6ca798017266904fccdceb48f27fee5286723/pkg/kubelet/pleg/generic.go#L565) · [取出观察结果](https://github.com/kubernetes/kubernetes/blob/1dc6ca798017266904fccdceb48f27fee5286723/pkg/kubelet/pod_workers.go#L1312) |
| 生成 API 状态 | kubelet 把运行中的目标容器记入 `containerStatuses` 的 `state.running`，汇总 Pod 的 `phase`，再把这份状态交给 status manager。 | [写入 running](https://github.com/kubernetes/kubernetes/blob/1dc6ca798017266904fccdceb48f27fee5286723/pkg/kubelet/kubelet_pods.go#L2612) · [计算 phase](https://github.com/kubernetes/kubernetes/blob/1dc6ca798017266904fccdceb48f27fee5286723/pkg/kubelet/kubelet_pods.go#L1983) · [SetPodStatus](https://github.com/kubernetes/kubernetes/blob/1dc6ca798017266904fccdceb48f27fee5286723/pkg/kubelet/kubelet.go#L2316) |
| `[13]` 上报变化 | status manager 异步同步发生变化的状态，通过 API 对同一个 Pod 的 `status` 子资源发起 PATCH。API Server 持久化变更，Watch 客户端随后可以读到更新后的对象。 | [后台同步](https://github.com/kubernetes/kubernetes/blob/1dc6ca798017266904fccdceb48f27fee5286723/pkg/kubelet/status/status_manager.go#L306) · [PatchPodStatus](https://github.com/kubernetes/kubernetes/blob/1dc6ca798017266904fccdceb48f27fee5286723/pkg/util/pod/pod.go#L43) · [Pod 状态存储入口](https://github.com/kubernetes/kubernetes/blob/1dc6ca798017266904fccdceb48f27fee5286723/pkg/registry/core/pod/storage/storage.go#L109) |

读 `[11]` 和 `[12]` 时留意这段时间差。前者是启动请求成功返回，后者是 kubelet 在一次后续观察中取得容器的实际状态。这里跟的是本地 Kubernetes 源码 `1dc6ca79801` 的普通运行时轮询路径。

</details>

### 3.2 客户端｜Python 怎样读到运行状态？（图 3B）

```text
       Python                               kube-apiserver       这一行在做什么
       |-- LIST Pods ---------------------->|                    Python 查询 default 中名为 sandbox-demo 的 Pod。
       |<-- PodList + RV -------------------|                    返回列表快照和列表版本。先检查 sandbox 是否已运行。
       |-- WATCH from RV ------------------>|                    尚未运行才发起第二次 GET，请求从该版本接续观察。
       |  async for event                   |  response open     Python 等下一条事件；API Server 保持这次响应打开。
[14]   |<-- MODIFIED + Pod -----------------|                    匹配的 Pod 更新后，事件沿这条响应流到达。
       |  sandbox_running(event["object"])  |                    读取事件中的 Pod；看到 sandbox 已运行就退出。
       |<-- next matching event ------------|                    若继续观察，下一条事件仍沿同一条流返回。
```

收到 `[14]` 后，沿着 Python 的循环读三步：

1. **收到事件。** Python 查看 `event["type"]`，本例只对 `ADDED` 和 `MODIFIED` 事件检查容器状态。
2. **检查对象。** `sandbox_running(event["object"])` 核对 Pod 的 UID，再检查名为 `sandbox` 的容器是否已有 `state.running`。
3. **决定是否继续等。** 已运行就执行 `break`，结束这次观察。尚未运行就回到 `async for`，等待下一条事件。

例如，这次 `MODIFIED` 只改了 Pod 的标签，容器仍在等待。Python 会收到事件，但 `sandbox_running()` 返回 `False`，于是继续等。

图里的 `LIST Pods` 是请求，`PodList` 是答复类型，在代码中由变量 `pods` 接住。Watch 沿用同一个 Pods 接口，发起带 `watch=true` 和列表 RV 的新请求。`[14]` 标的是从这次响应流读到更新事件的时刻。

找到同一个 Pod 中名为 `sandbox` 的容器后，Python 用同一行代码检查 List 或 Watch 交来的对象：

```python
return container.state is not None and container.state.running is not None
```

List 先交给 Python 一份当前快照。如果这份快照已显示目标容器在运行，就可以直接使用它。如果还在等待，从**列表**的 `resourceVersion` 开始 Watch。即使状态恰好在 List 返回和 Watch 建立之间更新，也能从这一位置接续。版本已过期而收到 HTTP 410 时，重新 List 取得当前状态与新版本。[Kubernetes API 的 List/Watch 语义](https://kubernetes.io/docs/reference/using-api/api-concepts/#efficient-detection-of-changes)

<details open>
<summary><strong>字段对照｜在 Pod 里读哪三个字段？</strong></summary>

| 想知道什么 | Python 读哪里 | 对 `sandbox-demo` 意味着什么 |
| --- | --- | --- |
| Pod 整体走到哪一步？ | `pod.status.phase` | 这个单容器例子可以进入 `Running`。这是 Pod 层的阶段。 |
| 可以向哪个容器尝试 exec？ | 在 `pod.status.container_statuses` 找到 `name == "sandbox"`，检查 `state.running` | 最近的观察表明这一具名容器正在运行，可以尝试向它发命令，例如 `echo hello`。实际成功还取决于执行权限以及请求到达时容器仍在运行。 |
| 一个沙箱服务已能接请求了吗？ | 在 `pod.status.conditions` 找 `type == "Ready"`、`status == "True"` | 对有服务的 Pod，应让 readiness probe 检查真正的服务条件，再用 Ready 判断。本例只运行 `sleep 600`，没有业务服务或相应的探针。 |

例如，只有 `phase: Running` 的更新还不够回答“名为 sandbox 的容器是否在运行”。下面是目标容器已运行时的字段节选，时间用于说明字段形状。[Pod 阶段和条件](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)

```yaml
status:
  phase: Running
  containerStatuses:
    - name: sandbox
      state:
        running:
          startedAt: "2026-11-28T08:30:00Z"
```

</details>

<details open>
<summary><strong>Python 教学示例｜怎样等到 sandbox 容器运行，再尝试执行命令？</strong></summary>

本章用 `kubernetes_asyncio` 编写这个示例，通过 List 或 Watch 检查目标容器的 `state.running`。一旦观察到容器运行，示例就结束等待（Watch 循环中执行 `break`），实际的 `exec` 请求留给调用方。

```python
# 本章示例，置于 async 函数中。v1 是已连接集群的 CoreV1Api，
# created 是 S01 创建请求返回的 Pod，uid 用来认出同一个对象。
from kubernetes_asyncio import watch

selector = "metadata.name=sandbox-demo"

def sandbox_running(pod):
    if pod.metadata.uid != created.metadata.uid or pod.status is None:
        return False
    for container in pod.status.container_statuses or []:
        if container.name == "sandbox":
            return container.state is not None and container.state.running is not None
    return False

pods = await v1.list_namespaced_pod("default", field_selector=selector)  # List 请求；pods 接住返回的 PodList。
running = any(sandbox_running(pod) for pod in pods.items)                # 先检查快照；已运行就跳过下面的 Watch。
if not running:
    async with watch.Watch() as stream:                                  # 准备 Watch 客户端，退出时清理连接。
        async for event in stream.stream(                                # 从 Watch 响应逐条取事件；收到一条才进入循环体。
            v1.list_namespaced_pod, "default",                           # 沿用 Pods 接口，由 Watch 客户端启用 watch 参数。
            field_selector=selector,                                     # 只观察 sandbox-demo。
            resource_version=pods.metadata.resource_version,             # 使用上面 PodList 的 RV 作为起点。
            timeout_seconds=60,                                          # 本次 Watch 请求的时间窗口为 60 秒。
        ):
            if event["type"] not in ("ADDED", "MODIFIED"):
                continue                                                 # 跳过这类事件，继续等。
            if sandbox_running(event["object"]):                         # 检查这次事件里的 Pod。
                running = True
                break                                                    # 已运行，结束观察。
            # 尚未运行，本轮结束，回到 async for 等下一条事件。
```

`running` 为真时，程序已经从 List 或 Watch 中找到了同一个 Pod 的目标容器。这个教学节选只跟踪一次正常观察，设定 60 秒的 Watch 窗口。窗口结束仍未读到目标状态时，`running` 保持为假。按名字筛选、按创建响应中的 UID 核对，可以区分删除后以同名重新创建的 Pod。[Python 客户端的 Watch.stream](https://github.com/tomplus/kubernetes_asyncio/blob/master/kubernetes_asyncio/watch/watch.py)

</details>

<details>
<summary><strong>Watch 有哪些事件？本例怎样处理？</strong></summary>

| 事件类型 | 含义 | 本例的处理 |
| --- | --- | --- |
| `ADDED` | Pod 加入观察范围 | 检查目标容器是否运行。 |
| `MODIFIED` | 观察中的 Pod 有更新 | 从更新后的 Pod 再检查一次。 |
| `DELETED` | Pod 被删除 | 执行 `continue`，跳过这条事件。 |
| `BOOKMARK` | 到指定 RV 为止的变化已交付 | 本例未请求这类进度通知。 |
| `ERROR` | Watch 出错，例如起始 RV 已过期 | Python 客户端将错误事件转成异常。 |

[Kubernetes Watch 事件类型](https://github.com/kubernetes/kubernetes/blob/1dc6ca798017266904fccdceb48f27fee5286723/staging/src/k8s.io/apimachinery/pkg/watch/watch.go) · [Python 客户端的事件处理](https://github.com/tomplus/kubernetes_asyncio/blob/master/kubernetes_asyncio/watch/watch.py)

</details>

## 4. 本章结束时的整体框架｜从 Python 提交 Pod，到 Python 看见容器运行

**本章新增的交接分布在两处：** `[4]` 后看 Python 怎样开始观察，`[12]–[14]` 看节点上的运行状态怎样传回 Python。

```text
         Python               kube-apiserver            etcd              kube-scheduler     kubelet (worker-a)                         CRI runtime
         |                    |<- List/Watch Pods ------------------------|                  |                                          |
         |                    |<- List/Watch Pods (spec.nodeName=worker-a) ------------------|                                          |

[1]      |-- POST + Pod ----->|                         |                 |                  |                                          |
[2]-[3]  |                    |-- save Pod ------------>|                 |                  |                                          |
         |                    |<- OK + revision --------|                 |                  |                                          |
[4]      |<- 201 + Pod -------|                         |                 |                  |                                          |
         |- LIST Pods ------->|                         |                 |                  |                                          |
         |< PodList + RV -----|                         |                 |                  |                                          |
         |- WATCH from RV --->|                         |                 |                  |                                          |

[5]      |                    |-- ADDED: sandbox-demo ------------------->|                  |                                          |
[6]      |                    |<- Bind: target=worker-a ------------------|                  |                                          |
[6a]     |                    |-- nodeName=worker-a --->|                 |                  |                                          |
[6b]     |                    |<- OK + revision --------|                 |                  |                                          |
[7]      |                    |-- bind success -------------------------->|                  |                                          |
[8]      |                    |-- Pod: sandbox-demo ---------------------------------------->|                                          |

[9]      |                    |                         |                 |                  |-- RunPodSandbox ------------------------>|
         |                    |                         |                 |                  |<- podSandboxID --------------------------|
[10]     |                    |                         |                 |                  |-- CreateContainer(podSandboxID, ...) --->|
         |                    |                         |                 |                  |<- containerID ---------------------------|
[11]     |                    |                         |                 |                  |-- StartContainer(containerID) ---------->|
         |                    |                         |                 |                  |                                          | sleep 600
         |                    |                         |                 |                  |<- success -------------------------------|

[12]     |                    |                         |                 |                  |- ContainerStatus(containerID) ---------->|
         |                    |                         |                 |                  |< CONTAINER_RUNNING ----------------------|
         |                    |                         |                 |                  | SetPodStatus(...)                        |
[13]     |                    |< PATCH pods/sandbox-demo/status -----------------------------|                                          |
[13a]    |                    |- update Pod status ---->|                 |                  |                                          |
[13b]    |                    |< OK + revision ---------|                 |                  |                                          |
[14]     |< MODIFIED: Pod ----|                         |                 |                  |                                          |
         | state.running?     |                         |                 |                  |                                          |
         | True -> break      |                         |                 |                  |                                          |
```

- **创建 Pod（[1]–[4]）。** Python 提交 Pod，API Server 将对象存入 etcd。Python 收到 `201 + Pod`，知道创建成功。
- **分配节点（[5]–[8]）。** scheduler 为 Pod 选定 `worker-a` 并提交绑定。节点名保存后，scheduler 收到绑定答复，worker-a 的 kubelet 通过自己的 Watch 发现分给本机的 Pod。
- **启动容器（[9]–[11]）。** kubelet 准备 Pod sandbox 和镜像，请运行时创建并启动容器。此时 `sleep 600` 已在节点上运行，启动答复回到 kubelet。
- **观察运行状态（本章新增，[12]–[14]）。** kubelet 查到 `CONTAINER_RUNNING`，整理 Pod 状态并上报。Python 从 Watch 读到更新后的对象，确认容器 `sandbox` 已有 `state.running`，于是结束等待，可以尝试 exec。

图中走的是第一次 List 时容器尚未运行的路径。如果列表快照已经显示目标容器运行，Python 在那次查询后就能结束等待。

**接到 S06。** 这次 Pod 由 Python 直接提交。如果 Python 提交的是 Job，又是谁根据 Job 的模板创建 Pod，把它送回已经读过的调度和启动流程？
