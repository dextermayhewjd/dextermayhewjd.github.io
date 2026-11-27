# Kubernetes 入门 · 一个 Agent 沙箱 Pod 是怎样跑起来的

[开始阅读 S01 · kube-apiserver 接收创建请求](steps/step-001-kube-apiserver/README.md) · [继续阅读 S02 · etcd 保存 Pod 对象](steps/step-002-etcd-pod-object/README.md) · [本主题的六个学习单元](scope.md)

假设 Agent 需要一个临时环境来执行命令。你的 Python 脚本提交一个名叫 `sandbox-demo` 的 Pod，指定镜像和启动命令。API 已经返回了 Pod 的名字，集群却可能还没选好运行它的机器。这中间的工作由谁完成？

**Kubernetes（K8s）是一个开源的容器编排系统。** 你描述希望运行什么，集群里的不同组件负责选机器、启动容器、回报状态。这里用一个包含单个容器的 Pod 承载沙箱。**Pod** 是 Kubernetes 调度的最小运行单元，也可以包含多个一起运行的容器。**Node** 是承载 Pod 的机器，可以是物理机或虚拟机。[Kubernetes 项目仓库](https://github.com/kubernetes/kubernetes) · [Pod](https://kubernetes.io/zh-cn/docs/concepts/workloads/pods/)

## 控制面与工作节点各放什么

**控制面（Control Plane）** 面向整个集群，保存资源对象、决定 Pod 应该去哪里，并运行管理工作负载的控制器。**工作节点（Worker Node）** 承载分配给它的 Pod，沙箱里的命令最终在这里执行。图里画了一个工作节点，每个承载 Pod 的节点都有自己的 kubelet 和容器运行时。[Kubernetes 架构与官方组件图](https://kubernetes.io/zh-cn/docs/concepts/architecture/)

```mermaid
flowchart TB
    client["Python 客户端"]
    subgraph cp["控制面 · Control Plane"]
        api["kube-apiserver"]
        db[("etcd")]
        scheduler["kube-scheduler"]
        controllers["kube-controller-manager"]
    end
    subgraph worker["工作节点 · Worker Node"]
        kubelet["kubelet"]
        runtime["容器运行时"]
        process["沙箱 Pod 中的容器进程"]
    end
    client <-->|"创建 Pod、Watch 变化"| api
    api <-->|"读写资源对象"| db
    scheduler <-->|"观察 Pod、提交绑定"| api
    controllers <-->|"管理 Job 等资源"| api
    api <-->|"读取本节点的 Pod、上报状态"| kubelet
    kubelet -->|"通过 CRI 请求启动"| runtime
    runtime -->|"启动进程"| process
```

读图时跟着 **Pod 对象**走。它的 `spec` 记录运行要求，`status` 记录集群最近观察到的情况。调度器和 kubelet 都通过 API Server 看到这份对象，各自处理自己负责的部分。[本地详解 · 对象、spec 与 status](../../legacy/02-resource-model/objects-spec-status.md)

## 直接创建沙箱 Pod 时，谁先后接手

1. **kube-apiserver 接受创建请求。** Python 客户端（如 `kubernetes_asyncio`）向 Kubernetes API 提交 `sandbox-demo` 的描述。API Server 核对权限、验证对象并处理写入。客户端、调度器和 kubelet 访问集群对象时使用这个统一入口。高可用集群可以在同一个入口后部署多个 API Server 实例。[Kubernetes 架构](https://kubernetes.io/zh-cn/docs/concepts/architecture/)
2. **etcd 保存集群的记录。** API Server 把 Pod 对象持久化到 etcd，创建请求就可以成功返回。此时保存的是沙箱的镜像名、启动命令等配置。稍后组件通过 API 写回的节点分配和 Pod 状态，也保存在对象上。真正执行命令的进程位于工作节点。[Kubernetes 组件](https://kubernetes.io/zh-cn/docs/concepts/overview/components/)
3. **kube-scheduler 给 Pod 绑定节点。** 调度器看到这个 Pod 还没有 `spec.nodeName`。假设容器的 `resources.requests.memory` 填了 `256Mi`。调度器会检查节点扣除已分配的请求量后能否再容纳它，也会检查 Pod 能否容忍节点上的 `NoSchedule` 污点。调度器从满足条件的节点中选一个，通过 API 提交绑定。现在你能在 Pod 上读到节点名，例如 `spec.nodeName = worker-a`。[调度器的节点选择](https://kubernetes.io/zh-cn/docs/concepts/scheduling-eviction/kube-scheduler/) · [污点与容忍度](https://kubernetes.io/zh-cn/docs/concepts/scheduling-eviction/taint-and-toleration/)
4. **worker-a 上的 kubelet 和容器运行时把沙箱启动起来。** kubelet 通过 API 看到分给本节点的 Pod，通过容器运行时接口（CRI）请运行时按需拉取镜像、创建并启动容器。在 Linux 节点上，运行时配置 cgroup，内核执行 CPU 或内存限制。这里的 `containerd` 可以提供 CRI 服务。若节点配置了 gVisor 或 Kata Containers，Pod 可以通过 `spec.runtimeClassName` 选择对应的运行方式。[容器运行时接口](https://kubernetes.io/zh-cn/docs/concepts/containers/cri/) · [RuntimeClass](https://kubernetes.io/zh-cn/docs/concepts/containers/runtime-class/) · [容器资源请求和限制](https://kubernetes.io/zh-cn/docs/concepts/configuration/manage-resources-containers/)

## Python 怎样知道可以发命令了

kubelet 把观察到的容器状态报给 API Server。脚本可以先 **List** 取得当前匹配的 Pod，检查它们的状态，再从列表的 `resourceVersion` 开始 **Watch** 后续变化。收到一条 `MODIFIED` 时，脚本读更新后的 Pod 对象，例如从 `status.phase` 看到 Pod 已进入 `Running` 阶段。[Kubernetes API 如何监视变化](https://kubernetes.io/zh-cn/docs/reference/using-api/api-concepts/)

接下来要看命令怎么送进去。用 Kubernetes 的 `pods/exec`，先在 `status.containerStatuses` 中按名字找到**目标容器**，看它是否处于 `state.running`。客户端需要有执行权限，API Server 会把请求转给对应节点的 kubelet。若 Agent 调用的是容器内的 HTTP 服务，则可让就绪探针检查这个服务，再观察 Pod 的 `Ready=True`。只看到 `Running` 时，Pod 中某个容器仍可能正在重启。[Pod 的阶段与就绪条件](https://kubernetes.io/zh-cn/docs/concepts/workloads/pods/pod-lifecycle/) · [API Server 与节点的通信](https://kubernetes.io/zh-cn/docs/concepts/architecture/control-plane-node-communication/)

图外还有 **kube-proxy**。在使用它的集群中，它维护节点上的 Service 转发规则，让发往 Service 地址的流量到达后端 Pod。上面的 `exec` 用的是 Kubernetes API。[Kubernetes 组件](https://kubernetes.io/zh-cn/docs/concepts/overview/components/)

## 提交 Job 时，kube-controller-manager 做什么

上面的脚本直接提交 Pod，第 2 步就有一个 Pod 等待调度。如果脚本提交的是 **Job**，最初保存的是任务的完成目标和 Pod 模板。kube-controller-manager 运行的 **Job 控制器**会对照这个目标与已有的 Pod。需要执行任务时，它按模板通过 API 创建 Pod，此后就接回第 3 步。等 Pod 退出，它又会检查任务是否已经成功完成。这种反复观察和调整的过程叫**协调**。[本地详解 · 一次 Job 的生命周期](../../legacy/00-overview/job-lifecycle.md)

例如 Job 的 Pod 使用 `restartPolicy: Never`。一次执行失败后，Job 控制器可按 `backoffLimit` 等策略创建新的 Pod 再试。达到 Job 配置的 `activeDeadlineSeconds` 时，控制器发起终止仍活跃的 Pod，节点按终止宽限期停止容器。Job 完成或失败后，若配置了 `ttlSecondsAfterFinished`，TTL 控制器会在保留时间到期后清理 Job 及其所属 Pod。[Job 的重试、期限与清理](https://kubernetes.io/zh-cn/docs/concepts/workloads/controllers/job/)

## 卡住时，先看哪个信号

| 看到的现象 | 下一眼看什么 | 能定位到哪一步 |
| --- | --- | --- |
| 创建请求返回 HTTP 429 | 看请求速率和服务端的限流响应。API 并发额度用尽时，请求可能被拒绝 | 这是 API 请求阶段。若脚本每秒把 1,000 个 Pod 各查一次，即使状态都没变，也会多出约 1,000 次读取请求。对这组 Pod 建立 Watch 可以省下这些重复读取，创建请求的速率仍要单独控制。[API 优先级与公平性](https://kubernetes.io/zh-cn/docs/concepts/cluster-administration/flow-control/) |
| Pod 为 `Pending`，`spec.nodeName` 为空 | 查看 Pod 的 Events 中是否有 `FailedScheduling`，读它给出的资源或污点原因 | Pod 尚未绑定节点，可以沿着调度条件查 |
| Pod 仍为 `Pending`，已有 `spec.nodeName` | 查看目标容器的等待原因和 Events。若显示 `ContainerCreating`，再看镜像拉取、卷挂载或 Pod 网络准备的事件 | 节点已经选好，接下来查该节点上的启动过程。`ContainerCreating` 是容器等待原因，Pod 的阶段仍可以是 `Pending`。[调试 Pod](https://kubernetes.io/zh-cn/docs/tasks/debug/debug-application/debug-pods/) |
| 容器退出，退出码为 `137` | 看容器当前或上一次终止记录里的 `reason`。若为 `OOMKilled`，再对照内存限制与节点内存情况 | `OOMKilled` 是运行时报告的内存不足终止原因。其他强制终止也可能留下 137。[官方内存示例](https://kubernetes.io/zh-cn/docs/tasks/configure-pod-container/assign-memory-resource/) |

<details>
<summary>在已有的本地 kind 集群里观察一次</summary>

这个例子使用默认名称的 kind 集群（上下文 `kind-kind`），并假设 `default` 命名空间中的 `sandbox-demo` 名称可用。先在终端 A 观察这个名字，保留窗口。[kind 快速开始](https://kind.sigs.k8s.io/docs/user/quick-start/)

```bash
kubectl --context kind-kind -n default get pods --field-selector metadata.name=sandbox-demo -o wide --watch
```

在终端 B 创建一个只运行 `sleep` 的 Pod。回到 A，看 `NODE` 列何时出现节点名。kind 用容器模拟节点。在默认的单节点集群里，`kind-control-plane` 同时承载控制面和这个 Pod，因此这一列可以是 `kind-control-plane`。再用 `describe` 读 Events 中的调度、拉镜像和启动记录。启动很快时，中间状态可能只出现在事件里。[kind 的节点配置](https://kind.sigs.k8s.io/docs/user/configuration/)

```bash
kubectl --context kind-kind -n default run sandbox-demo --image=busybox:1.36.1 --restart=Never --command -- sleep 600
kubectl --context kind-kind -n default describe pod sandbox-demo
kubectl --context kind-kind -n default wait --for=condition=Ready --timeout=120s pod/sandbox-demo
kubectl --context kind-kind -n default exec sandbox-demo -- echo hello
```

最后一条命令返回的 `hello` 来自容器进程。观察结束后删除本次创建的 Pod，在终端 A 用 Ctrl+C 结束 Watch。

```bash
kubectl --context kind-kind -n default delete pod sandbox-demo
```

</details>

<details>
<summary>本次讨论提供的五个角色说明（原文）</summary>

> 你只需要记住图里 Control Plane（控制面） 和 Worker Node（工作节点） 中这 5 个核心角色，它们直接对应你写 Agent 沙箱时的每一步：
>
> kube-apiserver（唯一大管家）
> 所有请求（包括你的 Python kubernetes_asyncio 脚本、其他组件）都必须经过它。千级并发创建沙箱时触发的 429 限流、为什么要用 Watch 而不是轮询，全是因为它是单点入口，不能被打挂。
>
> etcd（状态数据库）
> 只管把集群的期望状态存下来。你只需要知道“所有 Pod 的配置和状态最终存在这里”，完全不用去学它的 Raft 算法或怎么运维。
>
> kube-scheduler（资源分配员）
> 盯着 kube-apiserver，一旦发现有新 Pod 还没分配机器，就根据 requests 和污点（Taints）挑一台合适的 Worker Node。Pod 卡在 Pending，找它就对了。
>
> kube-controller-manager（状态巡检员）
> 负责把“实际状态”拉齐到“期望状态”。比如 Job 挂了自动重试、超时了触发 activeDeadlineSeconds 强杀、跑完自动清理，都是它在后台干的。
>
> kubelet + container runtime（节点上的包工头）
> 跑在每台工作节点上，收到分配任务后，真正去拉镜像、调 container runtime（containerd / gVisor / Kata）起容器、配 cgroup 限额。容器卡在 ContainerCreating、跑爆内存触发 OOMKilled (137)，全发生在这里。
>
> (图里的 kube-proxy 负责 Service 流量转发，前期知道它管网络转发就行。)
>
> 把它们串成一句话，你就能彻底明白：
>
> 你的 Python 脚本调 kube-apiserver 建一个沙箱 Pod → 写入 etcd → kube-scheduler 给它挑一台空闲节点 → 那台节点上的 kubelet 调 container runtime 把容器拉起来 → 你的脚本通过 Watch 收到 Running 通知，开始往里面发命令。
>
> 架构本身，懂到这一层就已经 100% 够用了。剩下的全靠在本地 kind 里动手触发一遍，把图里的箭头变成真实体感。

</details>

[本主题 S01–S06 学习范围](scope.md) · [返回 Kubernetes 专题目录](../../README.md)
