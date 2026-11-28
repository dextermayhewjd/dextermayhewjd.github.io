# Step 004 · 从节点绑定追到容器启动

[本章正文](README.md) · [S03 的问题原记录](../step-003-kube-scheduler/flow.md)

## 从 S03 留下的问题开始

你沿着 S03 图 C 复述了绑定过程：scheduler 选出节点，向 API Server 提交 Bind，API Server 通过存储层更新 etcd，再把绑定成功返回给 scheduler。你接着问：“此时此刻这里的 Node 本身并不一定已经准备好了，是吗？”

我们把“准备好了”放回两个具体时刻。Pod 入队时，目标节点还没选出来。Bind 成功时，已经能从 Pod 的 `spec.nodeName` 读到 `worker-a`，但这个字段还不能回答 kubelet 是否收到更新、容器里的 `sleep 600` 是否已经开始执行。由此确定了 S04 的开头：`worker-a` 上的 kubelet 怎样发现这个 Pod，又是谁启动容器？

## 你为什么调整了三张图的安排

我最初建议把三张图依次画成“发现 Pod、交给 Pod worker、启动容器”。你认可导言，也指出三张图需要让读者看出新旧章节的关系：“第一张图是上一个完整的图，第二张图是新加的部分，处于当前的部分在哪里，第三个部分才是关于当前步骤的详细解读。”

按这个反馈，整体位置图继续沿用 S01–S06 的路线，把本章标记移到 S04。三张局部图另行编号：图一完整复用 S03 图 C；图二保留 Bind 和写回结果，接出 kubelet 的 List/Watch；图三展开节点侧的首次启动。阅读表告诉读者每张图要找哪个字段或哪根箭头。详细说明沿用 S03 的折叠方式，默认展开，由读者手动收起。

## 第一版写到了哪里

你提出先从 S01–S03 整理出可复用的 skill，认可 `learn-kubernetes-step` 的正文后，又确认“先生成第一版，然后我们再看一下应该做出怎样的修改”。S04 第一版据此写入本步 README。

源码按本地 Kubernetes 提交 `ce9710e5109` 核对。正文从 `NewSourceApiserver` 按 `spec.nodeName` 观察本机 Pod，追到 Pod worker 调用 `SyncPod`，最后区分运行时的 `CreateContainer` 和 `StartContainer`。

当前停在第一版试读。你随后指出本步目录还缺少单独的 `flow.md`，因此补记上述讨论。关于 S04 源码的个人理解和后续修改意见，待实际阅读时接在这里。

## 试读图一时怎样理解两次写入

你把 API Server 描述为“中转站”，指出 scheduler 的工作是把 Pod 分到某个 Node，并把 etcd 中的记录理解为“当前被执行完之后存续的一个状态”。

沿同一个 Pod 核对，第一次写入时已经保存要执行的命令，此时节点还没选出。第二次写入来自 Binding 请求，其中指出 Pod 和目标 Node。保存后的 `spec.nodeName` 表示节点分配生效，容器启动另由目标节点的 kubelet 和容器运行时接手。图二中的观察由 kubelet 发起，API Server 提供 List/Watch 接口。这些是本轮对照源码给出的解释。

## 图二为什么又出现一次 List/Watch

你记得图一由 scheduler 发起 List/Watch，因此追问图二为什么换成了某个节点的 kubelet，以及能否用原代码核对。两处观察可以同时进行。scheduler 从 Pod informer 接收事件，在普通新建 Pod 的路径上，检查调度器名称和节点名后决定是否入队。kubelet 在建立 List/Watch 时就传入本机的节点名筛选条件。绑定改变的是同一个 Pod 的字段，从而让它进入目标 kubelet 观察的集合。

本次核对使用本地 Kubernetes 提交 `1dc6ca7980` 的 `pkg/scheduler/eventhandlers.go`、client-go 的 `informers/core/v1/pod.go` 和 `pkg/kubelet/config/apiserver.go`。章节原引提交 `ce9710e5109` 在当前本地 Git 对象库中无法读取。

## 为什么调度器经由 API 提交分配结果

你指出 scheduler 与 kubelet 之间没有直接交付，又提出“这个中心的规划者和消息传递者还是 Cube API Server”。核对默认绑定插件时，Binding 的 target 已经带有 scheduler 选好的节点名。API Server 接受绑定后将节点名写入 Pod。目标节点的 kubelet 按本机节点名 List/Watch Pod，自行同步本机状态。讨论中用 kubelet 在绑定后才启动的情形来区分持久化的分配结果与一次性启动通知，也区分了创建 API 对象和在节点上启动容器的时间。

## 图二怎样把泳道和三个读图问题放在一起

你指出箭头上的调用和动作解释混在一起，提出保留 W1–W8 的泳道，再按“谁在观察 Pod、节点如何分配和保存、写入成功后两个组件各收到什么”带读。经你确认，图二单列 scheduler 内部选点的 W3，结尾用 W7 对回 W4 的 Bind、W8 对回 W2 的观察。容器运行时从图三接入。

你随后指出，图一和图二给同一交接用了两套编号。图二已恢复图一的 `[6]`、`[6a]`、`[6b]`、`[7]`，把 kubelet 收到 Pod 接为 `[8]`。图顶两条 List/Watch 按发起方辨认，图下仍用三个问题带读。
