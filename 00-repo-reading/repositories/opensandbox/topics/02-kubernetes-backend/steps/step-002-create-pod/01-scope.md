# Step 002 阅读范围 · 从 BatchSandbox 模板到原生 Pod

## 1 阅读目标

沿用 Step 001 的单副本 alpine 冷创建请求。跟踪集群里的 OpenSandbox 控制器，解释它怎样识别缺少的副本、构造 Pod，直到 kube-apiserver 接受第二笔创建请求。

## 2 指挥官函数

固定源码版本为 OpenSandbox `c86fd198`。入口是 `BatchSandboxReconciler.Reconcile()`。它按命名空间和名称读回对象，列出该工作负载的 Pod，再将模板和已有 Pod 交给 `scaleBatchSandbox()`。每次进入协调循环都会根据当前对象重新判断。[入口与冷创建分支](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_controller.go#L108-L233)

## 3 核心骨架与观察点

- [3] 从 `Reconcile → listPods → scaleBatchSandbox` 跟住对象的 UID 与副本序号。当前要求序号 0，已有 Pod 中尚无该序号。
- [4] 从 `scaleBatchSandbox → GetPodFromTemplate → r.Create` 跟住模板规格、Pod 名称和所有者引用。观察点是新的 Pod 对象被创建。
- 当前样本使用普通冷创建；预热池、暂停与恢复属于其他业务分支。Pod 状态回传和 Server 的创建答复留到 Topic 02 第三部分。[阅读正文与调用图](README.md)
