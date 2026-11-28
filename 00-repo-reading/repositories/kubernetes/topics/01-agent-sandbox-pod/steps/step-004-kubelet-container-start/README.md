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
| 图二 | `worker-a` 怎样知道有一个 Pod 分给了自己？ | 看图顶两条 List/Watch 各由谁发起，再对照 `[7]` 的绑定答复和 `[8]` 的 Pod 对象。 |
| 图三 | 收到这个对象后，节点上怎样启动容器？ | 跟着 Pod 到 `SyncPod`，再跟着 `sandboxID` 和 `containerID` 找到实际启动动作。 |

## 1. 上一步在哪里结束？

### 1.1 绑定成功时，谁收到了答复？

图一的 `[7]` 回到 kube-scheduler。scheduler 收到绑定成功的答复时，节点上的容器可能还没有创建。

<details open>
<summary><strong>1.2 S04 从哪一处接上？</strong></summary>

在 `[6a]`，API Server 通过存储层更新 Pod 的 **`spec.nodeName`**；在 `[6b]`，etcd 确认写入成功。`worker-a` 上的 kubelet 会通过 API 观察分给本机的 Pod。S04 从这个字段接上。

</details>

## 2. kubelet 怎样发现分给自己的 Pod？

### 2.1 图二 · 节点分配怎样保存，scheduler 和 kubelet 各收到什么？

```text
步骤        编号   kube-apiserver               etcd                     kube-scheduler        kubelet (worker-a)   说明
观察对象           |<- List/Watch Pods ----------------------------------|                     |
                  |<- List/Watch Pods (spec.nodeName=worker-a) -------------------------------|                    只看分给 worker-a 的 Pod。

选定节点           |                            |                        | worker-a            |
提交绑定    [6]    |<- Bind(sandbox-demo, worker-a) ---------------------|                     |                    请求里已经带着选好的节点名。

保存分配    [6a]   |-- spec.nodeName=worker-a ->|                        |                     |                    更新同一个 Pod。
           [6b]   |<- OK + revision -----------|                        |                     |

接收结果    [7]    |-- bind success ------------------------------------>|                     |                    scheduler 收到绑定成功答复。
          [8]    |-- Pod: sandbox-demo ----------------------------------------------------->|                    kubelet 从 Watch 收到 Pod 对象。
```

绑定写入成功后，`[7]` 和 `[8]` 的实际到达顺序可以不同。图三从 `[8]` 接起，跟着 kubelet 收到的 `sandbox-demo` 看容器怎样启动。

<details open>
<summary><strong>2.2 为什么 worker-a 上的 kubelet 会看到这个 Pod？</strong></summary>

在本地源码里，`NewSourceApiserver` 用下面这个条件建立 Pod 的 List/Watch：

```go
fields.OneTermEqualSelector("spec.nodeName", string(nodeName))
```

把本机的 `nodeName` 代成 `worker-a`，读起来就是“给我 `spec.nodeName` 等于 `worker-a` 的 Pod”。如果 kubelet 已在观察，绑定后的 `sandbox-demo` 会进入它观察的集合。如果 kubelet 稍后才启动，第一次 List 也能找到已经分给本机的 Pod。[源码 · NewSourceApiserver](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/config/apiserver.go#L36-L37)

</details>

## 3. 从收到 Pod 到运行 `sleep 600`，中间发生了什么？

### 3.1 图三 · kubelet 拿到 sandbox-demo 后，怎样请运行时启动 sleep 600？

```text
步骤               kubelet（worker-a）                     CRI runtime    这一阶段交付了什么
                   |                                       |
接住图二 [8]       | Kubelet.SyncPod(...)                  |              Pod worker 开始处理分给本机的 Pod。
                   | kl.containerRuntime.SyncPod(...)      |              这两行都在 kubelet 内部执行。
                   |                                       |
准备运行环境 [3A]  |-- RunPodSandbox(...) ---------------->|              运行时为 sandbox-demo 准备环境。
                   |<-- podSandboxID ----------------------|              创建容器时，用这个 ID 指定环境。
                   |                                       |
准备镜像 [3B]      | EnsureImageExists(...)                |              按策略确保 busybox:1.36.1 可用。
                   |                                       |
创建容器 [3C]      |-- CreateContainer(...) -------------->|              传入 podSandboxID 和含 sleep 600 的容器配置。
                   |<-- containerID -----------------------|              容器已创建。这个 ID 用在下一次请求里。
                   |                                       |
启动容器 [3D]      |-- StartContainer(ctx, containerID) -->|              运行时启动容器，开始执行 sleep 600。
                   |<-- success ---------------------------|              kubelet 得知启动请求已成功。
```

图三跟踪这个单容器 Pod 的首次正常启动。跨栏箭头表示 kubelet 通过 CRI（容器运行时接口）发出的请求和收到的答复。函数参数按阅读需要省略。

按主图左侧的编号查看对应小图，点击小图标题可收起或再次展开。每张图都画同一台 `worker-a`，缩进表示归属，图 3C 的箭头表示创建容器时使用哪份镜像。

<details open>
<summary><strong>3A · 准备运行环境</strong> · <code>RunPodSandbox</code></summary>

```text
worker-a
└─ 为 sandbox-demo 准备的共享运行环境（PodSandbox）  [podSandboxID]
   └─ Pod network
```

`RunPodSandbox` 返回 `podSandboxID`。运行时已经为 `sandbox-demo` 准备好 Pod 级环境，其中包括这个 Pod 的容器将共享的网络。此时执行 `sleep 600` 的应用容器还没有创建。

</details>

<details open>
<summary><strong>3B · 准备镜像</strong> · <code>EnsureImageExists</code></summary>

```text
worker-a
├─ Image: busybox:1.36.1
│  └─ sleep
└─ 为 sandbox-demo 准备的共享运行环境（PodSandbox）  [podSandboxID]
   └─ Pod network
```

`EnsureImageExists` 按拉取策略确保节点上有可用的 BusyBox 镜像。镜像提供文件系统里的 `sleep` 程序。这里把镜像画在节点这一层，因为同一份镜像可以用来创建多个 Pod 的容器。

</details>

<details open>
<summary><strong>3C · 创建容器</strong> · <code>CreateContainer</code></summary>

```text
worker-a
├─ Image: busybox:1.36.1 ─────────────────────────────┐
│                                                     │ used to create
└─ 为 sandbox-demo 准备的共享运行环境（PodSandbox）   │
   ├─ Pod network                                     │
   └─ Container [containerID] ◀───────────────────────┘
      └─ command: sleep 600
```

沿缩进读，`podSandboxID` 指定新容器加入哪个环境。沿箭头读，容器配置指定用 BusyBox 镜像创建它，并把启动命令设为 `sleep 600`。`CreateContainer` 返回 `containerID` 时，容器已经创建，命令仍待启动。

</details>

<details open>
<summary><strong>3D · 启动容器</strong> · <code>StartContainer</code></summary>

```text
worker-a
├─ Image: busybox:1.36.1
└─ 为 sandbox-demo 准备的共享运行环境（PodSandbox）
   ├─ Pod network
   └─ Container [containerID]
      └─ running process: sleep 600
```

对照图 3C 的最后一行。kubelet 把刚收到的 `containerID` 传给 `StartContainer`，运行时启动同一个容器。先前写在配置里的 `sleep 600`，现在已经作为进程执行。

</details>

对照下方 3.2，前两步讲 kubelet 内部如何接手 Pod，第三步对应图 3A，第四步展开为图 3B、3C、3D。

<details open>
<summary><strong>3.2 谁接过什么，又把什么交给下一步？</strong></summary>

| 接到哪里 | 谁把什么交给谁 | 源码入口 |
| --- | --- | --- |
| 图二 `[8]` | `worker-a` 上的 kubelet 把 `sandbox-demo` 交给内部的 Pod worker。 | [HandlePodAdditions](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/kubelet.go#L3007) → [podWorkers.UpdatePod](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/kubelet.go#L3242) |
| 图三开头 | Pod worker 发起同步，进入 kubelet 内部的运行时管理代码。 | [Kubelet.SyncPod](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/pod_workers.go#L1348) → [kl.containerRuntime.SyncPod](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/kubelet.go#L2472) |
| 3A | kubelet 请运行时准备共享环境，拿回 `podSandboxID`。 | [RunPodSandbox](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/kuberuntime/kuberuntime_sandbox.go#L72) |
| 3B–3D | kubelet 确保镜像可用，用 `podSandboxID` 创建容器，再用返回的 `containerID` 启动它。 | [EnsureImageExists](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/kuberuntime/kuberuntime_container.go#L233) → [CreateContainer](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/kuberuntime/kuberuntime_container.go#L301) → [StartContainer](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/kubelet/kuberuntime/kuberuntime_container.go#L316) |

</details>

## S04 章末全图 · sandbox-demo 怎样从创建请求走到容器启动？

沿同一个 `default/sandbox-demo` 从左往右读。Python 在 `[1]` 提交的 Pod 已经写明镜像 `busybox:1.36.1` 和命令 `sleep 600`。图顶两条 List/Watch 分别由 scheduler 和 kubelet 发起，最右两列都在 `worker-a` 上。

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

- **创建 Pod（[1]–[4]）。** `[2]–[3]` 把创建时的存储过程收成一次往返。此时节点名为空，Python 在 `[4]` 收到创建结果，scheduler 通过自己的 Watch 在 `[5]` 发现待调度的 Pod。
- **分配节点（[5]–[8]）。** scheduler 选中 `worker-a`，在 `[6]` 提交 Bind。`[6b]` 确认节点名已写回同一个 Pod 后，`[7]` 向 scheduler 返回绑定答复，`[8]` 向 kubelet 交付匹配的 Pod。两方收到消息的先后顺序可以不同。
- **启动容器（[9]–[11]）。** `[8]` 后，kubelet 把 Pod 交给 Pod worker 进入同步流程。`[9]` 返回的 `podSandboxID` 用在 `[10]` 的创建请求里。创建前 kubelet 已按拉取策略确保镜像可用。`[10]` 返回的 `containerID` 用在 `[11]` 的启动请求里。每一步完成后的节点状态见上方图 3A–3D。

**接到 [S05](../step-005-pod-status-watch/README.md)。** 沿本章的正常路径，节点上的运行时已启动 `sleep 600`。接下来要看，节点上观察到的运行状态怎样写回 API Server，让最初提交 Pod 的 Python 程序也能看到。
