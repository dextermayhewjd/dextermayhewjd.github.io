# O01 · 交流记录

[本步正文](README.md) · [OpenSandbox 首页](../../../../README.md)

## 从 Harbor 带来的问题

H03 已把一次 `Environment.start()` 跟到 SDK 返回沙箱句柄。讨论下一站时，你问还能从哪里继续看 `execd` 的地址，并决定给 OpenSandbox 建一个独立目录，用三个步骤承接 Harbor。

## O01 初稿选了哪个交接？

先打开地址查询之前的创建请求。初稿用 `batchsandbox` 的专用 Pod 路径区分 provider 提交的对象、控制器创建的 Pod 和 SDK 取得的创建响应。

## 试读时接着问

看到 `id + status` 时，Server 已经确认了哪一层的状态？Harbor 要用什么请求来判断能否执行第一条命令？

## 为什么这次会出现 BatchSandbox 控制器？

你把 O01 接回了 Harbor H03 的创建请求，又问为什么 S01–S05 记得调度器、etcd 和 kubelet，却没见到这个控制器。

S01 的 Python 已经直接向 kube-apiserver 提交 Pod。S06 换成提交 Job，才需要 Kubernetes 的 Job 控制器按模板创建 Pod。O01 同样从一个含 Pod 模板的对象开始。OpenSandbox Server 的 Kubernetes 后端通过 `BatchSandboxProvider` 提交 `BatchSandbox`，OpenSandbox 自己的 `BatchSandboxReconciler` 观察到需要一个 Pod，再向同一 kube-apiserver 提交 Pod。之后由调度器选节点、kubelet 启动容器。 [Kubernetes S06](../../../../../../kubernetes/topics/01-agent-sandbox-pod/steps/step-006-job-controller/README.md) · [控制器提交 Pod](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_controller.go#L786)

图中 `Pod status` 是控制器从 Kubernetes API **读到**的节点运行情况，由 kubelet 上报。`patch status / IP` 这一行才是控制器**写回** `BatchSandbox` 的动作。就绪副本数进入 `status.ready`，观测到的 Pod IP 进入端点注解。等 O02 查执行地址时，provider 才将 IP 与 SDK 指定的 `execd` 端口 `44772` 配在一起。 [kubelet 上报 Pod 状态](https://github.com/kubernetes/kubernetes/blob/1dc6ca798017266904fccdceb48f27fee5286723/pkg/kubelet/status/status_manager.go#L1423) · [控制器回写状态与端点](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_status.go#L645)

## 架构图和全程图怎样分工？

你指出，首页把 Trial、OpenSandboxEnvironment 和 Sandbox 串成一行，让人难以分辨它们之间的关系，也难以定位 O01。这轮在终端预览了两张草图。架构图按调用方、OpenSandbox Server 和集群分组，标出适配器持有的 SDK 句柄。全程图把 O01 的请求与响应放进 H03 的 `Sandbox.create()` 内，让 O02 从返回的 ID 接续。

章中建议明确控制器读的是 `Pod.status`，写的是 `BatchSandbox`。章末建议留下 provider 和控制器的两次创建，供 O02 章首继承。以上为待审图稿。

你认可了分组后的架构图，又提出用泳道呈现首页全程图。终端草图分开 Harbor Environment 与 Python SDK，让读者能看到 O01 的创建答复先到 SDK，O02 用 ID 取得执行地址后，句柄才交给 Harbor。O03 放在图下注明整批统计视角。泳道方案待审阅。

你随后确认采用分组架构图和全程泳道图，并要求在写入 README 前最后完整预览一次。两图已按终端定稿写入首页，同步到三章的读前定位。

## 章首的创建答复和 H03 的沙箱句柄分别交给谁？

你问章首图里最后返回的是否就是 sandbox handle。O01 打开的是 SDK 内部的 HTTP 请求。Server 对 `POST /sandboxes` 返回 HTTP 202 和含 `id`、`status` 的创建响应，接收方是 SDK。SDK 再用这个 ID 查询端点，在本地构造 `Sandbox` 对象。外层 `Sandbox.create()` 才把这个句柄交给 Harbor 的环境适配器。

你接着问章首和章中各要解释什么。这轮预览的章首图把 Harbor 和 SDK 分开，定位 O01 所打开的 HTTP 请求与答复。章中图沿同一对请求和答复展开两次对象创建，并区分控制器读到的 Pod 状态与它写回的 BatchSandbox 状态、端点注解。此处记录的是两张图的修改建议。

你又从总分顺序追问两张图的位置。全程图已经标出请求与答复，因此建议章首用一条短主线交代本章全貌，章中在四泳道图下依次展开 provider 提交 BatchSandbox、控制器创建 Pod、状态回写与创建答复三个问题。章末从响应的 ID 接到 O02。这个组织方案留待确认。

你要求先替换章首位置，再考虑章中各点从哪里裁图，并借用 Harbor 或 Kubernetes 已有的交接。章首现已采用从创建请求到 SDK 收到答复的四泳道总图。章中局部图的建议依次取请求到 BatchSandbox、BatchSandbox 到 Pod、Pod 状态到创建答复三段，分别承接 H03、S06 和 S05。

你随后要求试写 2.1–2.3。初稿按章首的原始箭头裁出三张局部图，分别停在 BatchSandbox 已提交、Pod 已提交、SDK 收到创建答复。H03、S06 和 S05 各用来接入一段已有流程。

## 2.1 的两个 POST 如何对应，etcd 在哪里？

你指出 `create BatchSandbox` 那根箭头隐藏了第二次 POST，也问为什么后面的状态更新图没有 etcd。SDK 的 `POST /v1/sandboxes` 请求由 OpenSandbox Server 接收。Server 生成 ID，provider 把该 ID 用作 `BatchSandbox.metadata.name`，向 kube-apiserver 的 `batchsandboxes` 集合 POST 这个对象。kube-apiserver 持久化它，控制器通过 Watch 观察到期望副本数后，另外向 `pods` 集合 POST 一份 Pod。

已有的 S05 解释的是 kubelet 上报 Pod 状态。O01 增加了一个读者和一个被更新的对象。控制器读取 Pod 状态，通过 kube-apiserver 更新 `BatchSandbox.status` 和它的端点注解。图中将 kube-apiserver 后面的 etcd 持久化省略了。 [provider 调用 Kubernetes 客户端](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/client.py#L197)

你接着问，控制器收到 Pod 状态时是否还要创建 Pod，以及模板从哪里接回 Kubernetes。这里有两次观察。控制器先观察 BatchSandbox，从 `spec.template` 构造 Pod 对象并向 API 提交，从而接回 S03 的节点绑定和 S04 的容器启动。随后 kubelet 上报已有 Pod 的运行状态，控制器观察所管理 Pod 的变化，把结果汇总回 BatchSandbox。

## 同一次创建里，中间传输的内容怎么变？

你指出三张泳道图能看见调用方，却难以辨认各次传输的内容，希望参照 Kubernetes 的具体样例。终端预览沿 S01 的 `busybox:1.36.1` 和 `sleep 600`，用 `<id>` 代表 Server 新生成的 UUID。请求里的镜像与 entrypoint 进入 BatchSandbox 的 Pod 模板，Linux 主容器的 command 在 entrypoint 前加 bootstrap.sh。控制器按模板创建 `<id>-0`，通过 ownerReferences 指向 `<id>`。示例接着对照了 Pod IP 和就绪条件、BatchSandbox 端点注解和就绪数，以及 SDK 收到的 HTTP 202 创建响应。所列字段是源码节选，IP 是示例值。

## 理解 OpenSandbox 自己的职责，需要记到哪些细节？

你指出 Harbor 有 Job、Trial、队列、skills 和制品这些清楚的观察点，而逐个看请求参数仍难定位 OpenSandbox 的职责。这轮建议以一份远端沙箱为追踪对象，先看 Server 怎样赋予它 ID、SDK 怎样按 ID 取得执行端点、调用方怎样使用并释放它。Harbor 提供一个实际需求，Kubernetes 提供一种实现。镜像、Pod 名和端点注解只在说明具体交接时回查。

## 是否先独立阅读 OpenSandbox，再回到 Harbor 与 Kubernetes？

你提出将现有 topic 归入 legacy，先提炼 OpenSandbox 自身。终端草案以官方快速入门中的同一份沙箱为例，依次追踪创建句柄、写入并执行脚本、销毁沙箱。拟将原首页、O01–O03 正文和交流记录作为 Harbor 与 Kubernetes 的集成案例归档，保留 Harbor 的回查入口。这是路线建议，目录迁移待确认。 [官方快速入门](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/README.md#L70)
