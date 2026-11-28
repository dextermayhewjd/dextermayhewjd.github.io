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
