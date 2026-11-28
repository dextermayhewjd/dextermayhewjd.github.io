# S03 阅读讨论

用户沿图 C 复述了 scheduler 提交 Bind、API Server 通过存储层更新 etcd、最后返回绑定成功的顺序，并追问：“此时此刻这里的 Node 本身并不一定已经准备好了，是吗？”

本次核对分三个时刻。入队时排队的是 Pod，尚未选出 Node。选点时，scheduler 根据当时观察到的已有节点、资源请求和调度约束作决定。绑定成功时，已保存的是 Pod 的目标节点名。节点是否仍健康、kubelet 是否已经观察到更新、容器是否已启动，还要分别观察。

本地 Kubernetes 源码版本为 ce9710e510。绑定处理见 pkg/registry/core/pod/storage/storage.go 中的 binding.Target.Name 和 pod.Spec.NodeName 赋值。下一问来自同一个字段：worker-a 上的 kubelet 怎样发现分给自己的 Pod？入口是 pkg/kubelet/config/apiserver.go 的 NewSourceApiserver。
