# Step 002 · 阅读交流记录

### 用户

好了，那么看一下这里的 step002 吧。
按照我们之前处理这一系列 step 的方式，以及仓库里已有的 skill，创建第一版本。

### 助手进度

我会用仓库里的 `repo-reading-scope` 和 `repo-reading-chapter-flow` 两项 skill 创建本地初版。章首接 Step 001 的最后一张图，章中跟着同一份 `alpine` 申请，看控制器怎样发现缺一个 Pod、按模板构造它，再提交给 kube-apiserver。

源码里判断缺口的依据是副本序号：`replicas=1` 要求序号 `0`，控制器查找这份 BatchSandbox 已有的 Pod，缺 `0` 才创建 `<sandbox_id>-0`。我会把这个例子放在章中，让读者看清事件、Pod 模板和新 Pod 分别起什么作用。

### 助手回复

已创建 [Topic 02 · Step 002 初版：OpenSandbox 控制器怎样按模板创建 Pod？](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-002-create-pod/README.md)，并接入主题目录和当前阅读入口。

章首沿用 Step 001 的章末图。章中围绕同一份 `alpine` 沙箱申请，分两段读：

- **§2.1 为什么要创建？** `replicas=1` 要求序号 `0`，控制器查看属于这份 BatchSandbox 的 Pod，发现还缺这个副本。[查看 §2.1](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-002-create-pod/README.md:49)
- **§2.2 创建出来的是什么？** 控制器从模板复制容器规格，把 Pod 命名为 `<sandbox_id>-0`，记录它归属于哪份 BatchSandbox，再通过 `r.Create(ctx, pod)` 提交。[查看 §2.2](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-002-create-pod/README.md:61)

章末停在 **Pod 对象已创建、等待调度**。初版按固定版本源码核对，已验证上下章交接图、泳道对齐和链接。

### 用户

好的，我们又先考虑一下这里张首部分的这张图
采用的内容应该是上一个步骤里张手与 KBIS 相关的完整图，而张中部分只是选择了其中一个部分做放大来解释。

### 助手进度

我会对照 Step 001 章首的 Kubernetes 完整图和 Step 002 现有章中图，在终端预览怎样标出本章放大的那一段。

### 助手回复与终端图稿

对。初版章首用了 Step 001 的**章末交接图**，它停在 `POST Pod`，看不到这个动作在整个创建流程中的位置。按你的读法，Step 002 章首应该复用 **Step 001 章首图 B 的完整 Kubernetes 路径**，在右侧标出本章入口和出口。章首候选稿如下。

### 1 章首 · 在沙箱创建全程中，控制器从哪里接手？

```text
Python SDK              OpenSandbox Server            kube-apiserver            BatchSandbox controller  kube-scheduler / kubelet  | 注释
|-- POST /sandboxes --->|                             |                         |                        |                         | 申请一份 alpine 沙箱。
|                       | create_workload()           |                         |                        |                         | 组装 Pod 模板。replicas=1 表示请控制器按模板创建一个 Pod。
|                       |-- POST BatchSandbox ------->|                         |                        |                         | 第一笔写入。Server 提交一个 BatchSandbox 类型的对象，以 sandbox_id 命名。
|                       |<- created BatchSandbox -----|                         |                        |                         | 上一步收尾。BatchSandbox 对象已创建。
|                       |                             |-- BatchSandbox event -->|                        |                         | 本章 [3] 从这里进入。控制器读回对象，查找缺少的副本。
|                       |                             |<- POST Pod -------------|                        |                         | 本章 [4] 第二笔写入。控制器按模板提交 Pod，创建成功即收尾。
|                       |                             |<- bind Pod --------------------------------------|                         | kube-scheduler 选定节点，向 kube-apiserver 提交绑定。
|                       |                             |-- assigned Pod --------------------------------->|                         | 该节点的 kubelet 通过 Watch 发现分给自己的 Pod，调用容器运行时启动容器。
|                       |                             |<- Pod status ------------------------------------|                         | kubelet 向 kube-apiserver 上报这个 Pod 的状态。
|                       |                             |-- Pod update ---------->|                        |                         | OpenSandbox 控制器看到更新。
|                       |                             |<- status / annotations -|                        |                         | 控制器写回 BatchSandbox 的状态和端点信息。
|                       |<- BatchSandbox update ------|                         |                        |                         | Server 观察到工作负载满足创建请求的返回条件。
|<- 202 + sandbox_id ---|                             |                         |                        |                         | SDK 收到沙箱 ID，接回 Topic 01 的查端点和 ping。
```

**章中只放大 [3] 到 [4]。** 现有的两条局部泳道正好够用：从 `BatchSandbox event` 进入，看控制器怎样读回对象、找出缺少的序号 `0`、按模板构造 `<sandbox_id>-0`，读到 kube-apiserver 返回 `created Pod` 为止。章首图的下一行 `bind Pod` 让读者一眼看到，随后才轮到 scheduler。

排版上，把章首原来的“从图中空行往下读”换成“**沿右侧 [3]、[4] 读本章**”，把 `For(...)`、`Owns(...)` 的注册说明放到章中 [3] 的入口。这样先在全图找到位置，再读局部调用。

### 用户

好的，先把这张图替换掉，这边这张手这张图。然后后续我们再看张中的这部分图，到底应该长什么样子。

### 助手进度

我会替换 Step 002 的章首图，并同步更新图名和读图提示，让右侧的 [3]、[4] 对上本章范围。

### 助手回复

已替换 [Step 002 的章首图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-002-create-pod/README.md:7)。现在沿用 Step 001 章首图 B 的完整 Kubernetes 流程，右侧 **[3]** 标出控制器观察到 BatchSandbox 的入口，**[4]** 标出按模板创建 Pod 的出口。下一行 `bind Pod` 接回节点调度。

### 用户

但是这里的账首这部分，这个图的注释不应该写得这么详细，应该挑对应的终点。

### 助手进度

我会按“保留完整泳道，只注释关键交接”重排章首图，先在终端给你看。

### 助手回复与终端图稿

章首图建议只留 **4 条短注释**，标出上一步的终点、本章的入口和终点，以及这张全程图的终点。其余行保留调用和箭头，具体怎么执行交给章中解释。

```text
Python SDK              OpenSandbox Server            kube-apiserver            BatchSandbox controller  kube-scheduler / kubelet  | 注释
|-- POST /sandboxes --->|                             |                         |                        |                         |
|                       | create_workload()           |                         |                        |                         |
|                       |-- POST BatchSandbox ------->|                         |                        |                         |
|                       |<- created BatchSandbox -----|                         |                        |                         | 上一步完成：BatchSandbox 已创建。
|                       |                             |-- BatchSandbox event -->|                        |                         | [3] 本章入口：控制器观察到对象。
|                       |                             |<- POST Pod -------------|                        |                         | [4] 本章终点：按模板创建 Pod。
|                       |                             |<- bind Pod --------------------------------------|                         |
|                       |                             |-- assigned Pod --------------------------------->|                         |
|                       |                             |<- Pod status ------------------------------------|                         |
|                       |                             |-- Pod update ---------->|                        |                         |
|                       |                             |<- status / annotations -|                        |                         |
|                       |<- BatchSandbox update ------|                         |                        |                         |
|<- 202 + sandbox_id ---|                             |                         |                        |                         | 全程终点：SDK 收到沙箱 ID。
```

这样从右侧扫一眼，就能看出 **Step 002 只展开 [3] 到 [4]**。下面的调度、状态回传和沙箱 ID 仍然可见，方便把本章放回全程。

### 用户

用数字标记哪些是我们读的，用 1、2、3、4 来标记。内部例如是原生在 K8S 当中，有非常多步骤，采用详细的解释的方法。

### 助手进度

我会把 [1]–[4] 放在左侧，对应两章实际读的动作；原生 Kubernetes 的调度、绑定和状态上报放在箭头旁解释。先给你看章首图预览。

### 助手回复与终端图稿

建议把编号放在最左边，固定表示 **OpenSandbox 已经读到或本章要读的四个动作**：[1]、[2] 属于 Step 001 的 Server，[3]、[4] 属于 Step 002 的 Controller。这样读到章中时，可以直接按同一个编号找到放大图。

原生 Kubernetes 那几行保留真实的调用顺序。右侧重点写清 **谁选节点、谁发现绑定、谁启动容器、谁上报状态**。章首图预览如下。

```text
编号  Python SDK              OpenSandbox Server            kube-apiserver            BatchSandbox controller  kube-scheduler / kubelet  | 注释
      |-- POST /sandboxes --->|                             |                         |                        |                         |
[1]   |                       | create_workload()           |                         |                        |                         | 组装单副本 BatchSandbox。
[2]   |                       |-- POST BatchSandbox ------->|                         |                        |                         | 提交 BatchSandbox。
      |                       |<- created BatchSandbox -----|                         |                        |                         | Step 001 读到对象创建成功。
[3]   |                       |                             |-- BatchSandbox event -->|                        |                         | 观察到变化，读回对象并查找缺少的副本。
[4]   |                       |                             |<- POST Pod -------------|                        |                         | 按模板创建 Pod。Step 002 读到创建成功。
      |                       |                             |<- bind Pod --------------------------------------|                         | scheduler 观察待调度的 Pod，选定节点，向 API Server 提交绑定。
      |                       |                             |-- assigned Pod --------------------------------->|                         | 目标节点的 kubelet 通过 Watch 发现分给本机的 Pod，调用运行时启动容器。
      |                       |                             |<- Pod status ------------------------------------|                         | kubelet 向 API Server 上报 Pod 状态。
      |                       |                             |-- Pod update ---------->|                        |                         | OpenSandbox 控制器观察到 Pod 更新。
      |                       |                             |<- status / annotations -|                        |                         |
      |                       |<- BatchSandbox update ------|                         |                        |                         |
      |<- 202 + sandbox_id ---|                             |                         |                        |                         | SDK 收到沙箱 ID。
```

读图时，**[4] `POST Pod` 是交接点**。往上看，是 OpenSandbox 怎样从沙箱申请创建出 Pod；往下看，是原生 Kubernetes 怎样让这个 Pod 在选定节点上运行。到了 `Pod update`，OpenSandbox 控制器再次接手，写回 BatchSandbox 的状态。

### 用户

好的，那么用这张图来修改一下这边章首的图吧。

### 助手进度

我会把确认的编号图替换到 Step 002 章首，并把读图提示改为从左侧找 [1]–[4]。

### 助手回复

已替换 [Step 002 章首图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-002-create-pod/README.md:7)，并核对了编号和注释列的对齐。左侧 **[1]、[2]** 回顾 Server 组装并提交 BatchSandbox，**[3]、[4]** 标出本章要读的控制器流程。右侧注释说明 Pod 创建后，scheduler 怎样提交绑定、kubelet 怎样发现本机 Pod 并上报状态。

### 用户

好的，我觉得中间没有什么问题。这里，当前的 OpenSandbox 需要创建一份独立的 controller 内容，是为了需要能够在这样的一个 namespace 里面查找对应所有的 port，更加偏好于大规模的 batch 类似于grpo这类的
然后我们再来考虑一下其他种类的其他部分，或者我们可以考虑当时的 Kubernetes 专门对应的 Job-a-Pot、Job-a-Controller，以及这里 OpenSandbox 写的 Batch-Sandbox-Controller。之前为了实现对应 YAML 部分的功能，中间有什么区别？

### 助手进度

我会对照 Job Controller 和 BatchSandbox Controller 的源码，重点看它们各自查找哪些 Pod、怎样使用模板，以及什么条件会触发创建。

### 助手回复

可以把 **Job Controller 和 BatchSandbox Controller** 放在一起理解。它们都观察上层对象，读取其中的 Pod 模板，再通过 kube-apiserver 创建原生 Pod。**差别在于：控制器根据什么目标，判断现在该不该创建 Pod。**

先校准你说的“在 namespace 里找所有的 port”：当前 §2.1 查的是 **Pod**。在这条冷创建路径里，namespace 限定查找范围，**BatchSandbox 的 UID 限定归属**。控制器要回答的是“属于这份沙箱申请的 Pod 已经有哪些？” 即使同一个 namespace 里有一百份沙箱申请，它也只拿当前这份对象所属的 Pod 来计算缺口。[按 namespace 和所有者 UID 查找 Pod](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:492)

拿同一个 `alpine` 镜像来比，YAML 中的 **`1`** 就能说明差别：

| 提交的对象 | `1` 代表什么 | 控制器怎么行动 |
|---|---|---|
| **原生 Pod** | 客户端直接提交一个 Pod 对象 | Pod 已经存在，接下来由 scheduler 选节点。 |
| **原生 Job** | `completions: 1` 表示任务需要**成功完成一次**；`parallelism: 1` 表示目标并行度为一。 | Job Controller 查看已有 Pod 的运行和完成情况。如果还缺一次成功且没有活跃 Pod，就按模板创建 Pod；成功一次后，本例达到完成目标。 |
| **OpenSandbox BatchSandbox** | `replicas: 1` 表示本次申请需要**一个沙箱副本**，对应序号 `0`。 | BatchSandbox Controller 查看所属 Pod 的序号。正常冷创建时缺 `0`，就按模板创建 `<sandbox_id>-0`；已经看到 `0`，本轮就不会再创建这个副本。 |

所以，OpenSandbox 写这个控制器，是为了让 Kubernetes 能持续落实 **BatchSandbox 的沙箱规格**。查找所属 Pod 是实现这个目标的一步。只申请一份沙箱也需要这一步；大规模并发只是让这个机制同时服务更多申请。[Job 如何计算需要的活跃 Pod 数](/home/hongshi/projects/kubernetes/pkg/controller/job/job_controller.go:1792) · [BatchSandbox 如何按缺失序号创建 Pod](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:745)

放回 **GRPO** 的语境，如果某个训练系统要为多条 rollout 提供独立的代码执行环境，它可以发起多份沙箱申请。**rollout 怎样分组由上层训练框架决定；每份 BatchSandbox 需要哪些 Pod，由沙箱控制器决定。** 当前 Step 002 读的就是后者。

### 用户

在特定情况下，根据用户自身的需求来编写对应的接口规范和标准的 Controller？

### 助手进度

我会对照 OpenSandbox 的资源定义和控制器入口，说明哪些约定来自 Kubernetes，哪些行为由框架自己定义。

### 助手回复

对。**框架开发者可以根据业务需求定义一种 Kubernetes 资源，再按 Kubernetes 的控制器模式编写一个自定义 Controller。** 这里要分清“设计规则”和“使用规则”。

拿 OpenSandbox 来说：

1. **框架开发者定义能表达什么需求。** OpenSandbox 用 CRD（自定义资源定义）引入 `BatchSandbox`。其中 `spec.replicas` 表达需要几个沙箱副本，`spec.template` 表达每个副本使用什么 Pod 规格。[BatchSandbox 的字段定义](/home/hongshi/projects/OpenSandbox/kubernetes/apis/sandbox/v1alpha1/batchsandbox_types.go:86)
2. **框架开发者编写怎样落实需求。** Kubernetes 提供“观察对象、触发协调”的机制。OpenSandbox 在 `Reconcile()` 里实现自己的规则：查找属于这份 BatchSandbox 的 Pod，发现缺少某个副本序号，就按模板创建它。[注册观察](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:851) · [创建缺少的 Pod](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:745)
3. **使用者提交这一次的需求。** 在当前例子里，你调用 `Sandbox.create("alpine")`，OpenSandbox Server 据此提交一份 `replicas: 1` 的 BatchSandbox。集群里已经部署好的同一个 Controller 可以处理许多份这样的申请。

所以你说的“标准 Controller”，更准确地叫 **遵循 Kubernetes 标准协调模式的自定义 Controller**。标准的是观察和协调的方式；业务自己决定的是**观察哪种对象、什么算满足需求、还没满足时做什么**。

### 用户

我们当时了解到，这里多出来了一个 BatchController，用来控制一次性到底产生出多少个所需要的 pods，以及创建对应的 index，然后通过同一个 template 创造不同的 pods。那么下一个部分，我们需要看哪些内容？
下一个step

### 助手进度

我会对照 Topic 02 的阅读路线和 Step 002 章末，确认下一步从哪个对象接手，以及读到哪个返回值就可以收尾。

### 助手回复

可以进入 **Topic 02 · Step 003：Pod 创建之后，OpenSandbox Server 怎样知道可以向 SDK 返回沙箱 ID？**

先把 Step 002 的结论说准一点：`spec.replicas` 给出期望副本数，BatchSandbox Controller 对照已有 Pod 的序号，**缺哪个序号，就按模板补哪个**。本例缺序号 `0`，因此创建了 `<sandbox_id>-0`。到这里，kube-apiserver 已经接受 Pod，Python SDK 仍在等待创建响应。

下一步顺着章首图里的 **`Pod update → BatchSandbox update → 202 + sandbox_id`** 读三个问题：

1. **谁把 Pod 的变化写回 BatchSandbox？** kubelet 上报 Pod 状态后，Go 控制器观察到更新，汇总这份沙箱的副本状态和 Pod IP，再写回对应的 BatchSandbox。从 `buildRuntimeView()` 和 `persistRuntimeView()` 接着读。[控制器汇总状态](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_status.go:440)
2. **Server 怎样等到属于这份沙箱的更新？** 回到 Python 的 `_wait_for_sandbox_ready()`，看它怎样按 `sandbox_id` 订阅工作负载变化。这里也回答最初的规模问题：很多创建请求同时等待时，哪些观察可以共享，什么时候才回退到轮询。[Server 订阅工作负载](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/kubernetes_service.py:465)
3. **看到什么状态就可以答复 SDK？** 本版本的等待函数读到 `Allocated` 或 `Running` 就返回，外层据此构造创建响应。**Step 003 收在 SDK 收到 `202 + sandbox_id`。** 之后 SDK 查询 execd 端点、发送 `GET /ping` 并交回可用句柄，正好接回 Topic 01。[等待结束条件](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/kubernetes_service.py:544) · [构造创建响应](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/kubernetes_service.py:1259)
