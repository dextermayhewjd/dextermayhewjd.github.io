# S04 · Pod 已经绑定节点，kubelet 怎样让容器跑起来？

[回看 S03 · kube-scheduler 怎样给已有的 Pod 绑定节点？](../step-003-kube-scheduler/README.md) · [本步交流记录](flow.md)

## 导言 · 已经选中了 `worker-a`，谁来启动 `sleep 600`？

S03 结束时，查询 `default/sandbox-demo`，已经能看到 `spec.nodeName = "worker-a"`。这个字段回答了“哪台机器承载这个 Pod”。但就在绑定成功的那一刻，`worker-a` 上的 kubelet 可能还没收到更新，容器也可能还没创建。

这一章继续跟着同一个 Pod。先看 `worker-a` 上的 kubelet 怎样发现它，再看 kubelet 怎样把 Pod 描述里的镜像 `busybox:1.36.1` 和命令 `sleep 600` 交给容器运行时，最终在节点上启动一个进程。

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
S04  对应节点的 kubelet 通过容器运行时启动容器   <-- 本章
  |
  v
S05  kubelet 上报状态 --> API Server --> Python 通过 Watch 观察

S06  另一种入口：提交 Job --> Job 控制器通过 API 创建 Pod --> 接回 S03
```

本章接住的是一个已经分配给 `worker-a` 的 Pod，读到这台节点的容器运行时成功启动 `sandbox` 容器为止。

**图一 · 回看 S03：`sandbox-demo` 怎样绑定到 `worker-a`？**

```text
         Python          kube-apiserver                  etcd                 kube-scheduler
            |                  |                           |                        |
            |                  |<-- List/Watch Pods --------------------------------| 持续观察 Pod
            |                  |                           |                        |
 [1]        |-- POST + Pod --->|                           |                        | 创建 sandbox-demo
 [2]        |                  | Create(obj)               |                        |
 [2a]       |                  |-- create if absent ------>|                        | 首次写入，节点名为空
 [2b]       |                  |<-- OK + revision ---------|                        |
 [3]        |                  | created Pod               |                        |
 [4]        |<-- 201 + JSON ---|                           |                        | Python 收到创建结果
            |                  |                           |                        |
 [5]        |                  |-- ADDED: sandbox-demo ---------------------------->| 发现待调度 Pod，入队
            |                  |                           |                        | 出队、筛选，选中 worker-a
 [6]        |                  |<-- Bind: target.name=worker-a ---------------------| 提交绑定请求
 [6a]       |                  |-- spec.nodeName=worker-a >| 更新同一个 Pod         |
 [6b]       |                  |<-- OK + revision ---------| 确认写入成功           |
 [7]        |                  |-- bind success ----------------------------------->| 收到绑定成功答复
```

先看图顶的 List/Watch：这根箭头由 **kube-scheduler** 发向 kube-apiserver，对应 `[5]` 调度器收到新 Pod。再看图底：`[6b]` 确认节点名 `worker-a` 已经写入，`[7]` 把绑定成功答复给 scheduler。图二从 `[6b]` 的结果接出**另一条 List/Watch**：`worker-a` 上的 kubelet 怎样通过 API 发现分给本机的 Pod？

| 图 | 这张图回答什么 | 读图时看哪里 |
| --- | --- | --- |
| 图一 | S03 最终把哪个决定保存了下来？ | 找 `spec.nodeName = "worker-a"`，再看绑定成功返回给谁。 |
| 图二 | `worker-a` 怎样知道有一个 Pod 分给了自己？ | 找 kubelet 发出的 List/Watch，再看哪个对象出现在它观察的结果里。 |
| 图三 | 收到这个对象后，节点上怎样启动容器？ | 跟着 Pod 到 `SyncPod`，再跟着 `sandboxID` 和 `containerID` 找到实际启动动作。 |

## 1. 上一步在哪里结束？

### 1.1 绑定成功时，谁收到了答复？

图一的 `[7]` 回到 kube-scheduler。scheduler 收到绑定成功的答复时，节点上的容器可能还没有创建。

<details open>
<summary><strong>1.2 S04 从哪一处接上？</strong></summary>

在 `[6a]`，API Server 通过存储层更新 Pod 的 **`spec.nodeName`**；在 `[6b]`，etcd 确认写入成功。`worker-a` 上的 kubelet 会通过 API 观察分给本机的 Pod。S04 从这个字段接上。

</details>

## 2. kubelet 怎样发现分给自己的 Pod？

### 2.1 图二 · 从绑定结果接到节点上的启动流程

```text
etcd       kube-apiserver           kube-scheduler       kubelet (worker-a)       runtime
 |              |                        |                      |                    |
 |              |<-------- List/Watch Pods: nodeName=worker-a --|                    |
 |              |<-- Bind(Pod, worker-a)-|                      |                    |
 |<-- update ---|                        |                      |                    |
 |--- success ->|                        |                      |                    |
 |              |--- bind success ------>|                      |                    |
 |              |--- matching Pod: sandbox-demo --------------->|                    |
 |              |                        |                      |--- [+] start ----->|
```

图二收起了图一中的入队、筛选和评分，保留 Bind 与写回结果。右侧新增 kubelet 和容器运行时。kubelet 可以提前建立 Watch；Pod 保存了新的节点名后，便符合它的筛选条件。scheduler 收到绑定答复与 kubelet 收到更新，两者的实际接收顺序可以不同。图三展开右下角的 `[+]`。

<details open>
<summary><strong>2.2 为什么 worker-a 上的 kubelet 会看到这个 Pod？</strong></summary>

在本地源码里，`NewSourceApiserver` 用下面这个条件建立 Pod 的 List/Watch：

```go
fields.OneTermEqualSelector("spec.nodeName", string(nodeName))
```

把本机的 `nodeName` 代成 `worker-a`，读起来就是“给我 `spec.nodeName` 等于 `worker-a` 的 Pod”。如果 kubelet 已在观察，绑定后的 `sandbox-demo` 会进入它观察的集合。如果 kubelet 稍后才启动，第一次 List 也能找到已经分给本机的 Pod。[源码 · NewSourceApiserver](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/config/apiserver.go#L36-L37)

</details>

## 3. 从收到 Pod 到运行 `sleep 600`，中间发生了什么？

### 3.1 图三 · 展开 worker-a 上的首次启动

```text
kubelet on worker-a                                      CRI runtime
  |                                                          |
  |  ADD sandbox-demo                                        |
  |    HandlePodAdditions -> podWorkers.UpdatePod            |
  |    Pod worker -> Kubelet.SyncPod                         |
  |    -> containerRuntime.SyncPod                           |
  |                                                          |
  |--- RunPodSandbox --------------------------------------->|
  |<-- sandboxID --------------------------------------------|
  |                                                          |
  |  EnsureImageExists(busybox:1.36.1)                       |
  |    -> pull image if needed                               |
  |                                                          |
  |--- CreateContainer(sandboxID, container config) -------->|
  |<-- containerID ------------------------------------------|
  |                                                          |
  |--- StartContainer(containerID) ------------------------->|
  |                                                          |  sleep 600
  |<-- success ----------------------------------------------|
```

图三跟踪这个单容器 Pod 的首次正常启动。左列是 kubelet 及其内部调用，跨到右列的箭头是 kubelet 通过 **CRI（容器运行时接口）** 发给节点上容器运行时的请求。

<details open>
<summary><strong>3.2 谁接过什么，又把什么交给下一步？</strong></summary>

**第一步，kubelet 把新 Pod 交给负责它的 Pod worker。** 本机配置更新进入同步循环后，新增 Pod 走 `HandlePodAdditions`。在正常接纳路径上，kubelet 调用 `podWorkers.UpdatePod`，传入这个 Pod，并标记 `SyncPodCreate`。这里的 `worker-a` 是机器名，Pod worker 是 kubelet 内部处理这个 Pod 更新的执行单元。[同步循环处理 ADD](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/kubelet.go#L3007) · [把 Pod 交给 worker](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/kubelet.go#L3242)

**第二步，Pod worker 进入 `Kubelet.SyncPod`。** 它把 Pod 描述和已知的运行状态交给同步逻辑。`Kubelet.SyncPod` 随后调用 `kl.containerRuntime.SyncPod(...)`。这行仍是 kubelet 内部的函数调用；往下读，才能看到发给运行时的具体请求。[Pod worker 调用同步逻辑](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/pod_workers.go#L1348) · [Kubelet.SyncPod 交给运行时管理代码](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/kubelet.go#L2472)

**第三步，运行时准备 Pod sandbox，返回 `sandboxID`。** 这里容易混淆两个名字：`sandbox-demo` 是 API 中的 Pod 名；CRI 的 Pod sandbox 是运行时为这个 Pod 准备的运行环境。后续创建容器时，kubelet 把 `sandboxID` 传回去，运行时才知道要把容器放进哪个 Pod 的环境。[源码 · RunPodSandbox](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/kuberuntime/kuberuntime_sandbox.go#L72)

**第四步，准备镜像，创建容器，再启动进程。** `EnsureImageExists` 按镜像拉取策略确保 `busybox:1.36.1` 可用。`CreateContainer` 接收 `sandboxID` 和包含启动命令的容器配置，返回 `containerID`。随后 `StartContainer(containerID)` 才让运行时启动该容器配置的 `sleep 600`。拿到 `containerID` 后，还有一次启动请求要发。[确保镜像可用](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/kuberuntime/kuberuntime_container.go#L233) · [创建容器](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/kuberuntime/kuberuntime_container.go#L301) · [启动容器](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/kuberuntime/kuberuntime_container.go#L316)

</details>

**S04 到这里结束。** 图一的 `spec.nodeName = "worker-a"` 回答了“分给哪台节点”；图三的 `StartContainer` 成功返回，回答了“谁在那台节点上启动了容器”。这是沿本地源码读出的正常路径。S05 接着看，节点上观察到的运行状态怎样写回 API Server，让最初提交 `sandbox-demo` 的 Python 程序也能看到。
