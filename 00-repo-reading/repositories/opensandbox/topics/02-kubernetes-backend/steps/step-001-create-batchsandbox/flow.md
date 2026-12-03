# Step 001 · 阅读讨论

### 用户

好的，那么我们就来开始读这边的 Kubernetes 的 backend 的部分吧，就放在 Open Sandbox 的 topic 下面

### 助手进度

我会用 `repo-reading-chapter-flow` 和 `repo-reading-scope` 建立 OpenSandbox 的第二个主题。首页放完整的冷创建路径，第一步只跟到 Server 把 `BatchSandbox` 写入 Kubernetes，并标出写入前的限速位置。

### 助手回复

已在 OpenSandbox 下建立第二个主题 **「OpenSandbox 如何在 Kubernetes 上创建沙箱」**。首页保留完整冷创建路径，第一章聚焦 Server 的第一笔 Kubernetes 写入。[主题全程图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/README.md) · [Step 001](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md)

先看第一章的这三个字段：

```text
kind: BatchSandbox       | Server 提交的对象类型
metadata.name            | 对应本次申请的 sandbox_id
spec.replicas: 1         | 请控制器按 spec.template 准备一个 Pod
```

这一步成功时，**kube-apiserver 接住了描述沙箱需求的 BatchSandbox 对象**。Server 随后等待状态变化，集群里的 OpenSandbox 控制器负责创建实际的 Pod。

你关心的第一个限速点就在提交对象之前：配置 `write_qps > 0` 时，Server 的 Kubernetes 客户端先取写令牌再发送；当前阅读版本默认值为 0。这个设置管的是 Server 的写入，控制器创建 Pod 的限速在下一段看。[第一章 2.2 · 写入前的限速](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:46)

### 用户

也就是说，之前一个是普通的杀香，然后杀香的这样一模式。当前的是 OpenSandbox 针对于 Kubernetes 的 backend 单独推出的 CreateBatchSandbox 这样一个操作吗？我可以这么理解吗？

### 助手进度

我会对照 Step 001 的调用图和 provider 源码，核对你说的 `CreateBatchSandbox` 在哪一层，以及它和之前的 `Sandbox.create()` 是什么关系。

### 助手回复

可以这样理解：**两个 topic 看的是同一次沙箱申请。Topic 01 站在调用方看，Topic 02 打开 Server，看 Kubernetes 后端怎样落实这份申请。**

```text
Topic 01  Python 调用 Sandbox.create("alpine")
              ↓ POST /sandboxes
Topic 02  OpenSandbox Server 选用 BatchSandboxProvider
              ↓ create_workload() 构造 kind: BatchSandbox 的对象
              ↓ create_custom_object() 把它提交给 kube-apiserver
          集群里的 BatchSandbox 控制器按模板创建 Pod
```

你说的“创建 BatchSandbox”作为**后端动作**是准确的。源码里，`BatchSandbox` 是 OpenSandbox 为 Kubernetes 定义的**资源类型名**。Python 调用方只调用一次 `Sandbox.create()`；它不用再调用一个叫 `CreateBatchSandbox()` 的 SDK 方法。[provider 构造并提交资源](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:550)

所以之前说的“普通沙箱”，更准确地说是**尚未展开后端实现的沙箱**。这次申请的仍是一份沙箱，本例写的是 `spec.replicas: 1`，控制器据此准备一个 Pod。

### 用户

那么是否考虑一下在章首或者说章中增加一个对比？就是说我们需要有个对比，能够把这两个东西连在一起：前面的 Python 调用 Sandbox Creator，和后面的 OpenSandbox Server 创建、选择调用的 Sandbox Provider。就是整体的流程，需要有一种对比才能够更好地学习和理解。你打算在这个 topic 的 step 1 怎么和上面的一个普通的 Sandbox 做对比？你觉得应该怎么放在这个 readme 文件里面？

### 助手进度

我会对照两个 Step 001 的章首，核对 provider 是什么时候选定的，再把建议插入 README 的片段直接打印出来。

### 终端预览

见下方助手回复中的章首候选稿。

### 助手回复

**建议放在章首，替换现在「打开 Topic 01 的创建请求」下面的导言。** 你想对照的是同一次调用的两个视角。把 Topic 01 的 `POST /sandboxes` 和 `202 + sandbox_id` 保留在图里，再把 Server 的工作插到这两行之间，读者就能看见 Topic 02 在上一张图里的准确位置。章中再用已有的 [1]、[2] 展开对象和限速。

我建议章首具体写成这样：

## 1 章首 · 同一次 Sandbox.create()，SDK 发出了什么，Server 接手后做了什么？

沿用 Topic 01 的 `await Sandbox.create("alpine")`。这次把后端配置具体化：OpenSandbox Server 初始化 Kubernetes 后端时，按 `workload_provider = "batchsandbox"` 建好并保存 `BatchSandboxProvider`。创建请求到达后，Server 调用这个现成的 provider。

```text
Python SDK                  OpenSandbox Server                kube-apiserver         | 读图位置
| Sandbox.create("alpine")  |                                 |                      | Topic 01：Python 申请一份沙箱。
|-- POST /sandboxes ------->|                                 |                      | 两个 topic 的交接点。
|                           | create_sandbox(request)         |                      | Topic 02：进入 Kubernetes 后端。
|                           | provider.create_workload(...)   |                      | 本例用 BatchSandboxProvider 组装 Pod 模板。
|                           |-- POST BatchSandbox ----------->|                      | Server 发出第一笔 Kubernetes 写入。
|                           |<- created BatchSandbox ---------|                      | 本章读到这里：Server 拿到已创建的资源对象。
|                           | ...                             |                      | 后续：控制器创建 Pod，Server 等待工作负载状态。
|<- 202 + sandbox_id -------|                                 |                      | 接回 Topic 01：SDK 取得 ID，再查端点、做 ping。
```

读图时盯住两个返回箭头：`created BatchSandbox` 返回给 **OpenSandbox Server**；稍后的 `202 + sandbox_id` 返回给 **Python SDK**。就绪检查通过后，`Sandbox.create()` 才把本地句柄交给 Python 调用方。

这样安排还交代了一个容易读反的顺序：**初始化时选 provider，请求到达时用 provider**。因此，“怎么选”在章首用一句配置说明就够了，“怎么用”才进入章中的函数调用图。[初始化 provider](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/kubernetes_service.py:202) · [处理请求时调用 provider](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/kubernetes_service.py:1167)

### 用户

不对啊，后端一样，后端都不一样，这边前端怎么可能直接 sendable，直接 create 一个 airpi 呢？不对啊。
我们应该给的是之前 create airpond 走的是怎样的一个流程，然后现在应该是给出的是 create cube batch sandbox 这样的一个流程，应该这样画才对。

### 助手进度

我会回查 Kubernetes S01 里 Python 创建 Pod 的代码，再和 OpenSandbox 创建 BatchSandbox 的代码并排画出来，看清两条路径在什么位置汇合。

### 终端预览

见下方回复中的章首候选稿。

### 助手回复

上一版只展开了 `Sandbox.create()` 这一条线，漏画了你想拿来对照的 **Kubernetes S01 直接创建 Pod**。我按你说的 “create a Pod” 来画。这里也要把 `alpine` 放对位置：它是沙箱使用的**镜像名**，`Sandbox.create("alpine")` 是 OpenSandbox SDK 的调用，属于下面的路径 B。

我建议章首上下放两张短泳道图：

## 1 章首 · 从直接创建 Pod，到通过 BatchSandbox 创建 Pod

**路径 A · Kubernetes S01：Python 已经准备好一份 Pod 描述**

```text
Python Kubernetes client           kube-apiserver                | 注释
|-- POST /api/v1/.../pods -------->|                             | 提交 kind: Pod。
|<- 201 Created + Pod -------------|                             | Python 收到创建好的 Pod 对象。
```

**路径 B · OpenSandbox Kubernetes 后端：Python 申请一份沙箱**

```text
Python SDK             OpenSandbox Server          kube-apiserver          BatchSandbox controller   | 注释
|-- POST /sandboxes -->|                           |                       |                         | Sandbox.create("alpine") 发给 Server。
|                      |-- POST BatchSandbox ----->|                       |                         | provider 提交副本数和 Pod 模板。
|                      |<- created BatchSandbox ---|                       |                         | 本章读到这里：第一个对象已创建。
|                      |                           |-- BatchSandbox event >|                         | 控制器观察到这份需求。
|                      |                           |<- POST Pod -----------|                         | 控制器按模板创建实际的 Pod。
```

**两条路径在 kube-apiserver 创建出 Pod 对象时汇合。** 路径 A 的 Pod 由 Python 客户端提交；路径 B 的 Pod 由 BatchSandbox 控制器提交。此后，两者都接回已读的 scheduler 绑定节点、kubelet 启动容器。

章中再放大路径 B 的第二行，即 **OpenSandbox Server 怎样把沙箱申请变成 `POST BatchSandbox`**。这样章首回答“比以前多了哪个对象、谁负责创建 Pod”，章中回答“这个新增对象具体怎么写进去”。[原生 Pod 创建请求](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/kubernetes/topics/01-agent-sandbox-pod/steps/step-001-kube-apiserver/README.md:51) · [provider 提交 BatchSandbox](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:602) · [控制器创建 Pod](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:786)

### 用户

对的，我觉得按照这样子的一个路径去写会比较好。

### 助手进度

我会把确认的两条路径写进 Step 001 章首，并在章中标明它展开的是路径 B 的哪一次请求。

### 助手回复

已更新 [Step 001 章首](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:3)，用两张泳道图对照谁向 kube-apiserver 提交 Pod。

- **路径 A**：Python Kubernetes 客户端直接提交 Pod，收到 `201 Created`。
- **路径 B**：Python SDK 向 OpenSandbox Server 申请沙箱，Server 先提交 BatchSandbox，再由控制器按模板提交 Pod。

两条路径在 **Pod 对象创建成功**时汇合，随后接回熟悉的调度和启动流程。[章中的请求交接图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:28) 专门展开路径 B 的第一笔 Kubernetes 写入，说明 Server 怎样构造 BatchSandbox，以及启用限速时在哪里等待令牌。

### 用户

我这里其实没有特别理解这边的 step 另一具体是在做什么。我们应该对比的不应该是之前的 Open Sandbox Topic One 当中的 sandbox 是如何调用 Airpine 的流水线，然后再对比一下这边是如果把后端改为 Kubernetes 了之后，要如何申请到这样子的一份沙箱，做的流程有哪些不一样的地方？

### 助手进度

我会按你现在明确的对照对象重画章首：两边都从 `Sandbox.create("alpine")` 开始，标出 Kubernetes 后端具体展开了哪一段。

### 助手回复与终端图稿

对。上一版把对照起点选错了：你要接的是 **OpenSandbox Topic 01 的 `Sandbox.create("alpine")`**，我却把 Kubernetes S01 的“直接创建 Pod”放到了章首。

这里先分清两个选择。**`alpine` 指定沙箱里运行什么镜像，Kubernetes 指定由哪个后端提供运行环境。** 两者可以同时使用。Topic 01 把后端处理收在一行里，并没有指定它一定是 Docker。因此最贴合前文的画法是保留同一个 Python 调用，把那一行放大：

```text
Topic 01 · Python 怎样申请一份使用 alpine 镜像的沙箱？

Sandbox.create("alpine")
  → SDK 发出 POST /sandboxes
  → Server 交给配置好的后端创建沙箱           ← Topic 02 打开这一行
  ← SDK 收到 202 + sandbox_id
  → 用 ID 查 execd 端点 → GET /ping 成功 → 返回 sandbox 句柄

Topic 02 · 如果配置的是 Kubernetes + BatchSandbox，这一行里面发生什么？

Server 接住同一个 POST /sandboxes
  → provider 把 alpine 和启动配置写进 Pod 模板
  → 向 kube-apiserver 提交 BatchSandbox，要求按模板准备一个副本
  ← kube-apiserver 返回已创建的 BatchSandbox   ← 当前 Step 001 到这里
  → 控制器观察到 BatchSandbox，按模板创建 Pod
  → Pod 启动，控制器更新工作负载状态
  ← Server 观察到满足返回条件，向 SDK 返回 202 + sandbox_id
```

**当前 Step 001 只回答一个问题：Server 收到“给我一份 alpine 沙箱”之后，第一次向 Kubernetes 写入了什么？** 答案是一份 `BatchSandbox` 对象，里面的 Pod 模板带着这次申请的镜像和启动配置。此时收到写入答复的是 **Server**。等工作负载满足返回条件，**SDK** 才收到 Topic 01 里的 `202 + sandbox_id`。

我建议用这张图替换当前章首的 A/B 对照。章中已有的 provider 和写限速图正好接住放大的部分。原生 Pod 的对照放到下一步更自然，因为那时才真正读到“控制器怎样按模板创建 Pod”。

### 用户

但是我还是认可这边的路径 A 比这边选择的涌道图。那么是否可以考虑一下，或者如果要在对比的时候，是否把三个全都放在一块，或许也是一种合适的方式，也就是路径 A 来判断 OpenSandbox 如何打开一个 API，路径 B 显示 OpenSandbox 的 Kubernetes 是如何申请一份刷项，路径 C 显示的是 Kubernetes 原生是如何打开一份对应的沙箱？

### 助手进度

我会保留你认可的泳道图，把 A、B、C 放在同一段终端预览里，分别标清三条路径的入口、返回点，以及本章读到哪一行。

### 助手回复与终端预览

可以。我建议**章首放三张短泳道图，上下排列**。读图时先记住两个关系：**B 放大 A 中的 `POST /sandboxes`；C 对照 B 中的 `POST Pod`。** 这样既能接回 OpenSandbox Topic 01，也能保留你认可的 Kubernetes 原生路径。

```text
A · OpenSandbox 的 Python 调用方怎样拿到句柄？

Python SDK                 OpenSandbox Server          execd                 | 注释
| Sandbox.create("alpine") |                           |                     | alpine 是镜像。
|-- POST /sandboxes ------>|                           |                     | B 展开这次请求在 Server 内的处理。
|<- 202 + sandbox_id ------|                           |                     | SDK 取得 ID。
|-- GET endpoint --------->|                           |                     | 用 ID 和端口查执行地址。
|<- execd endpoint --------|                           |                     |
|-- GET /ping ---------------------------------------->|                     | 默认就绪检查。
|<- 200 OK --------------------------------------------|                     |
| return sandbox           |                           |                     | Python 拿到句柄。

B · A 的后端配置为 Kubernetes 时，Server 怎样落实申请？

OpenSandbox Server           kube-apiserver             BatchSandbox controller   | 注释
|-- POST BatchSandbox ------>|                          |                         | provider 提交一份副本和 Pod 模板。
|<- created BatchSandbox ----|                          |                         | 本章读到这里，收到答复的是 Server。
|                            |-- BatchSandbox event --->|                         | 控制器观察到需求。
|                            |<- POST Pod --------------|                         | 控制器按模板创建 Pod。
|                            |           ...            |                         | 调度、启动、上报状态，控制器写回观察结果。
|<- BatchSandbox update -----|                          |                         | 满足返回条件后，回到 A 的 202 + sandbox_id。

C · Kubernetes 原生客户端怎样直接创建承载程序的 Pod？

Python Kubernetes client      kube-apiserver              | 注释
|-- POST /.../pods ---------->|                           | 客户端直接提交 Pod 描述。
|<- 201 Created + Pod --------|                           | 客户端拿到已创建的 Pod 对象。
```

C 的标题建议写成**“直接创建承载程序的 Pod”**。你之前在 Kubernetes S01 看到的 `201` 表示 Pod 对象已创建。后面才由 kubelet 通过 CRI 准备 Pod sandbox、启动容器。这样三张图里的返回值就各有归属：**A 最终交回 SDK 句柄，B 当前这一步交回 BatchSandbox 对象，C 交回 Pod 对象。**

章中接着展开 **B 的头两行**就够了：Server 用什么字段构造 BatchSandbox，以及发送前在哪里取写令牌。其余两张图放在章首供对照。

### 用户

但是人感觉更多的指示是在两两之间做对比
你有什么更加好的方式来处理这里问题和内容吗？

### 助手进度

我会把章首改写成两组对照预览，各自只回答一个问题，看看能否让读者少在三张图之间来回找。

### 助手回复与终端图稿

你感觉到的是两种不同的关系：**A 和 B 是同一次请求的外层与内层；B 和 C 才是两种创建 Pod 的路径。** 我建议保留三个视角，按这两个问题来排。

**章首放 A ↔ B**，用一张泳道图把 B 插进 A 的请求和答复之间。读者一眼就能区分：kube-apiserver 先把 BatchSandbox 对象交回 Server；稍后，Server 才把沙箱 ID 交回 SDK。

**章中继续只读 B 的第一笔写入**，沿用现有 2.1 和 2.2，看对象怎么构造、哪里限速。**章末再放 B ↔ C**，只取两条路径中相同的 `POST Pod` 动作，对齐接收方，读者就能直接比较谁发起请求。这也自然引出下一步的控制器。

两处图稿可以这样写：

```text
对照一 · Topic 01 的哪一步，由 Kubernetes 后端接手？（A ↔ B）

Python SDK              OpenSandbox Server              kube-apiserver       | 注释
|-- POST /sandboxes --->|                               |                    | A：申请一份 alpine 沙箱。
|                       |-- POST BatchSandbox --------->|                    | B：Server 把这份需求写成 Kubernetes 对象。
|                       |<- created BatchSandbox -------|                    | 本章读到这里。
|                       | ...                           |                    | 控制器创建 Pod；Server 等待工作负载状态。
|<- 202 + sandbox_id ---|                               |                    | 回到 A，SDK 继续查端点、ping、返回句柄。

对照二 · 同样要创建一个 Pod，究竟是谁提交它？（B ↔ C）

B   BatchSandbox controller  -- POST Pod --> kube-apiserver   | Pod 规格取自 BatchSandbox 模板。
C   Python Kubernetes client -- POST Pod --> kube-apiserver   | Pod 规格由 Python 客户端直接提交。
```

这样读完 Step 001，读者能回答一个具体问题：**Server 已经提交了 BatchSandbox，接下来谁还要提交 Pod？** 章末第二组对照给出答案，也把之前读过的 Kubernetes S01 接回来了。

### 用户

好的，那么按照这样子来修改吧。

### 助手进度

我会按刚确认的图稿修改 Step 001：章首把 Kubernetes 后端放进 SDK 的请求与答复之间，章末并排比较两种 `POST Pod` 的发起方。

### 助手回复

已按确认的图稿修改 Step 001，两组对照放在不同的阅读位置。

- [章首 A ↔ B](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:3) 从 `Sandbox.create("alpine")` 出发，把 Kubernetes 后端的处理放进 SDK 发出 `POST /sandboxes` 和收到 `202 + sandbox_id` 之间。本章读到 **Server 收到已创建的 BatchSandbox**。
- [章中](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:18) 展开这次写入，看 Server 怎样构造 BatchSandbox，以及启用写限速时在哪里等待令牌。
- [章末 B ↔ C](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:82) 把两条 `POST Pod` 对齐：B 由 BatchSandbox 控制器按模板提交，C 由 Python Kubernetes 客户端直接提交。两条路径从 Pod 创建成功处接回调度和启动。

### 用户

张手的这个部分还是再加上一个 Topic 1 当中使用的例子，即如何处理或者说修改那些部分，这样可以在 Topic 1 的基础上理解对应的信息和内容。

### 助手进度

我会取 Topic 01 里 `Sandbox.create("alpine")` 的原例放到章首，用它标出 SDK 已经做过的步骤，以及 Topic 02 具体打开的是哪一步。

### 助手回复

已把 Topic 01 的原例放在 [Step 001 章首的泳道图上方](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:5)。现在先读 `sandbox = await Sandbox.create("alpine")`，再按原来的三个编号回顾：**[1] 申请沙箱并取得 ID → [2] 查询 execd 地址 → [3] ping 通过后交回句柄**。

紧接着用同一个 `alpine` 展开 **[1]**：Python 发出的仍是同一个创建请求；配置 Kubernetes 后端后，Server 的 provider 会把 `alpine` 填入 Pod 模板的主容器 `image`，再向 kube-apiserver 提交 BatchSandbox。这样读到泳道图时，就知道 B 具体打开了 Topic 01 中的哪一段。

### 用户

进退回到之前，并且和之前的原则一样：在我们没有确定修改之前，只是把提交的建议在 terminal 当中显示出来。
我的意思是在这边的张手涌道图这边放一个对比。对比的内容是：当前的 server 通过 Open Sandbox Server 向 Kubernetes 发送一份进球，原本 Topic1 当中 Python SDK 向 Open Sandbox 发请求造出来一份对应的 sandbox。在同样的层级和维度上面，应该如何以一份涌道图来展示出来？

### 助手进度

我会先撤回上一次新增的 Alpine 示例，恢复此前确认的章首。然后只在终端预览一张泳道图，把 SDK 向 Server、Server 向 Kubernetes 的两次创建请求放在同一时间轴上。

### 助手回复与终端图稿

已撤回上一次新增的 Alpine 示例，[章首已恢复到此前确认的版本](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:3)。下面是终端预览，新图等你确认后再写入 README。

我建议**用同一张泳道图对照两次创建请求**。每次都看三个问题：谁发请求、请求创建什么、谁收到答复。把 OpenSandbox Server 放在中间，它在 Topic 01 接收 SDK 的请求，在 Topic 02 向 kube-apiserver 发起请求。

```text
Topic     Python SDK                 OpenSandbox Server                kube-apiserver       | 注释
01        |-- POST /sandboxes ------>|                                 |                    | SDK 请求创建一份沙箱，指定镜像 alpine。
02        |                          |-- POST .../batchsandboxes ----->|                    | Server 请求创建一份 BatchSandbox，提交 Pod 模板。
02        |                          |<- created BatchSandbox ---------|                    | Server 收到创建好的 Kubernetes 对象。本章读到这里。
          |                          | ...                             |                    | 控制器按模板创建 Pod，Server 等待工作负载状态。
01        |<- 202 + sandbox_id ------|                                 |                    | SDK 收到沙箱 ID，接着查端点、ping，再返回句柄。
```

左侧的 **01 → 02 → 02 → 01** 表示两次请求的嵌套关系。只读两行 01，就能认出 Topic 01 的创建请求与答复；读中间两行 02，就能看见本章新增的交接。这样，`created BatchSandbox` 和 `202 + sandbox_id` 分别返回给谁，也能直接从箭头读出来。

### 用户

不应该放的是两张用道图，然后才能够对比一下？

### 助手进度

我会在终端把两张章首泳道图上下排好，用相同的列和注释来对比两次请求。这一轮只预览。

### 助手回复与终端图稿

对，**章首放两张上下排列的泳道图**更适合你要做的对比。两张图固定相同的三列，各画一次请求、一次答复。这样一眼就能看到：**OpenSandbox Server 在第一张图是接收方，在第二张图是发起方。**

```text
图 1 · Topic 01：Python SDK 向 OpenSandbox Server 申请沙箱

Python SDK                  OpenSandbox Server                 kube-apiserver     | 注释
|-- POST /sandboxes ------->|                                  |                  | 请求：SDK 指定 alpine 镜像，申请沙箱。
|<- 202 + sandbox_id -------|                                  |                  | 答复：Server 返回沙箱 ID，SDK 接着查端点、ping。

图 2 · Topic 02：处理图 1 的请求时，Server 向 Kubernetes 创建 BatchSandbox

Python SDK                  OpenSandbox Server                 kube-apiserver     | 注释
|                           |-- POST .../batchsandboxes ------>|                  | 请求：Server 提交副本数和 Pod 模板。
|                           |<- created BatchSandbox ----------|                  | 答复：kube-apiserver 把已创建的对象返回给 Server。
```

两图之间只需放一句读图提示：**用图 2 放大图 1 中 `POST /sandboxes` 与 `202 + sandbox_id` 之间的一段。** 图 2 结束时，Server 已收到 BatchSandbox 对象；等控制器创建 Pod、工作负载达到返回条件，才走到图 1 的答复。本章正文就从图 2 的第一根箭头开始读。

这两张图已在终端预览，README 保持在此前确认的版本。

### 用户

但是很明显，他们的后端不一样，怎么能够直接这样简单地画当前的这两张图
而且一个存在 CubeSpray，另外一个压根就不存在相同层级的对应物来做参照。

### 助手进度

我会先核对 Topic 01 有没有指定后端，再查 OpenSandbox 的 Docker 和 Kubernetes 创建路径。这样可以判断两张图里哪些角色能对照，哪些只该出现在其中一张。

### 助手回复与终端图稿

上一版把 `kube-apiserver` 放进了两张图，确实容易让人以为两个后端都有这个角色。**应该对齐的是同一份沙箱申请和最终答复。中间的泳道应当按各自真实参与的组件来画。**

还有一点决定了图 A 怎么命名：Topic 01 只写了「Server 交给配置的运行后端」，`alpine` 指定镜像，并没有确定那次运行用了 Docker。为了做具体的后端对照，我建议图 A 明确写成 **「沿用 Topic 01 的例子，假设配置为 Docker」**。OpenSandbox 仓库确实提供了这套配置和实现。[Topic 01 的原图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:55) · [Docker 示例配置](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/examples/example.config.toml:42)

```text
图 A · 同一份 alpine 申请，Server 配置为 Docker（对照例）

Python SDK                 OpenSandbox Server              Docker Engine       | 注释
|-- POST /sandboxes ------>|                               |                   | SDK 申请沙箱。
|                          |-- create container ---------->|                   | Server 请求创建主容器。
|                          |<- container ID ---------------|                   | Docker 返回容器 ID。
|                          |-- start container ----------->|                   | Server 请求启动容器。
|                          |<- success --------------------|                   | 主容器已启动。
|<- 202 + sandbox_id ------|                               |                   | SDK 收到 OpenSandbox 的沙箱 ID。

图 B · 同一份 alpine 申请，Server 配置为 Kubernetes / BatchSandbox（本章）

Python SDK                 OpenSandbox Server              kube-apiserver          BatchSandbox controller   | 注释
|-- POST /sandboxes ------>|                               |                       |                         | SDK 申请沙箱。
|                          |-- create BatchSandbox ------->|                       |                         | Server 提交副本数和 Pod 模板。
|                          |<- created BatchSandbox -------|                       |                         | 本章停在这里：工作负载对象已创建。
|                          |                               |-- workload event ---->|                         | 控制器观察到这份对象。
|                          |                               |<- create Pod ---------|                         | 控制器按模板提交实际的 Pod。
|                          |                               | ...                   |                         | 节点启动容器，控制器写回工作负载状态。
|                          |<- workload update ------------|                       |                         | Server 观察到满足创建接口的返回条件。
|<- 202 + sandbox_id ------|                               |                       |                         | SDK 收到 OpenSandbox 的沙箱 ID。
```

这两张图最值得对读的是 **Server 发出的第一条后端请求意味着什么**。Docker 路径创建的是主容器，Server 随后用容器 ID 请求启动它。Kubernetes 路径先创建一份描述所需环境的 `BatchSandbox` 对象，Pod 的创建交给控制器。因此图 B 自然多出一条控制器泳道，图 A 无需为它安排对应物。[Docker 创建与启动主容器](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/docker/container_ops.py:515) · [Kubernetes 控制器创建 Pod](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:786)

这版已在终端预览，README 等你确认后再改。

### 用户

我觉得这个版本很好，因为能用这个版本作为章首的这张图

### 助手进度

我会把确认的 Docker 和 Kubernetes 两张泳道图放进章首，注明 Docker 是沿用 Topic 01 镜像的对照配置，并核对章中的写入步骤仍能接上图 B。

### 助手回复

已将确认的两张泳道图写入 [Step 001 章首](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:3)。两图都从 `Sandbox.create("alpine")` 发出的请求开始，以 SDK 收到 `202 + sandbox_id` 收尾。

- **图 A · Docker 对照例**：Server 请求 Docker Engine 创建主容器，取得容器 ID 后启动它。
- **图 B · 本章的 Kubernetes 后端**：Server 先向 kube-apiserver 提交 BatchSandbox，集群里的 BatchSandbox 控制器再按模板创建 Pod。

章首已注明 Docker 是为了对照而选用的配置。两张图已与终端预览逐行核对。[章中](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:35) 从图 B 的第一笔写入继续读。

### 用户

好的，那我现在来理解一下：先请查看这里的内容。如果是同一份 App，按了之后 Server 端配置为 Docker，它就是创建一个 Container，拿到 Container ID，然后启动 Container，最后成功。但是我们之前在 Sandbox Core 里面，为什么没有这一系列的内容？是哪里省略掉了？我们需要倒退回去修改一下。如果申请的 Server 是 Docker，是如何创建的？还是说这个具体的内容是不需要知道的？

### 助手进度

我会回查 Sandbox Core 的创建图，指出 Docker 的动作折叠在哪两行之间，并在终端预览一条可补回原章的注释。

### 助手回复与终端文案

你的理解是对的。沿用同一行 `await Sandbox.create("alpine")`，当 Server 配置为 Docker 时，**Server 请求 Docker Engine 创建主容器，取得容器 ID，再启动它**。启动成功后，Server 向 Python SDK 返回 OpenSandbox 的沙箱 ID；SDK 随后用这个沙箱 ID 查 `execd` 端点并做就绪检查。[Docker 创建与启动源码](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/docker/container_ops.py:515)

**Sandbox Core 把这段折叠在 Step 001 章中请求交接图的 [1]。** 上一行是 SDK 发出 `POST /sandboxes`，下一行就是 Server 返回 `202 + id`。原图用“Server 交给配置的运行后端”一句话带过了中间的工作，因为 Sandbox Core 追的是 **Python 怎样取得可用句柄**。[Sandbox Core 原图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:55)

**建议回去补一条注释就够了。** 放在原请求交接图下方，后面链接现在的 Docker / Kubernetes 对照图。对当前阅读目标，掌握“谁创建、谁启动、哪个 ID 返回给谁”就够了。终端预览的文案如下：

> 本图把后端工作折叠在 [1] 的请求与答复之间。以 Docker 配置为例，Server 请 Docker Engine 创建主容器，取得 container ID，再启动容器。随后 Server 向 SDK 返回 OpenSandbox 的 sandbox_id。两种 ID 分别标识 Docker 容器和 OpenSandbox 沙箱。

这条注释可以补上你刚才遇到的断点，同时让 Sandbox Core 的正文继续沿 [2] 查端点、[3] 检查就绪往下读。当前只做了预览，等你确认后再写入。

### 用户

好的，那也就是说，我们在当前过完了 sandbox 的 steps 的一系列过程之后，需要继续看一下：就当前它变成了以 Docker 为一个后端，但 Docker 是最简单且并不复杂的一个后端的情况下，如何在同等条件下切换到 Quoberdance 之后，需要做哪些对应的变动。所以我们可以进行到当前的 topic 2 了对吗？

### 助手进度

我会用仓库里的阅读进度和 Topic 02 章首图核对，找出从 Docker 切到 Kubernetes 后，第一个发生变化的调用。

### 助手回复

对，可以进入 **Topic 02 · OpenSandbox 的 Kubernetes 后端**。我们沿用 Topic 01 的同一个例子。Python 调用 `await Sandbox.create("alpine")`，SDK 向 OpenSandbox Server 发出 `POST /sandboxes`。**第一个变化发生在 Server 收到请求之后。**

- **Docker 路径**里，Server 请求 Docker Engine 创建主容器，拿到容器 ID，再用这个 ID 启动容器。
- **本章选用的 Kubernetes / BatchSandbox 路径**里，Server 先向 `kube-apiserver` 提交一份 `BatchSandbox`，里面写着「按这份 Pod 模板创建一个副本」。随后，部署在集群里的 OpenSandbox 控制器读到这个对象，再提交实际的 Pod。

所以 **Step 001 的停止点**是 Server 收到 Kubernetes 返回的 `created BatchSandbox`。此时能确认的是工作负载对象已创建。Pod 何时启动、`execd` 何时可用，要沿后面的交接继续看。现在从章首图 A、图 B 对照 **Server 发出的第一条箭头**，再进 §2.1 看这个对象的名字、副本数和 Pod 模板，就能接上 Topic 01。[Topic 02 · Step 001 章首对照图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:3)

### 用户

好了，那么现在重新看一下这边的 step001。之前我们是把图 1 和图 2 当时没有对 Docker Engine 以及之前 create 是以单个的 sandbox，那么现在看一下如果是 create a batch sandbox 的情况下面，张手的这两张涌道图需要做怎样对应的修改，能够体现出需求上面的差异，以及 k8s 对应的框架和组成元件上面涉及的不同。

### 助手进度

我会对照现有两张章首图和 `BatchSandbox` 的创建源码，核实这里申请了几份沙箱，再把 Docker 与 Kubernetes 各自参与创建的组件画到同一层次上，先给你看终端预览。

### 助手回复与终端图稿

我建议章首继续放两张泳道图，标题用 **「同一份沙箱申请，两个后端分别需要创建什么？」**

两图的起点都是 `await Sandbox.create("alpine")`，Python 都只要**一份沙箱**。需求上的差异出现在 Server 对后端提出的要求：对 Docker，它请求「创建并启动这个主容器」；对 Kubernetes，它提交一个名为 `BatchSandbox` 的自定义资源，声明「按这份 Pod 模板准备一个副本」。这里最能说明数量的是 `spec.replicas: 1`。[BatchSandbox 对象的构造源码](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:550)

**图 A · Docker 如何为一份沙箱启动主容器？** 沿用 Topic 01 的三条泳道。读这张图只需分清两个返回值：Docker 把容器 ID 给 Server，Server 把沙箱 ID 给 SDK。

```text
Python SDK              OpenSandbox Server            Docker Engine  | 注释
|-- POST /sandboxes --->|                             |              | 申请一份 alpine 沙箱。
|                       |-- create_container() ------>|              | Server 请求创建主容器。
|                       |<- container ID -------------|              | Docker 返回容器 ID。
|                       |-- container.start() ------->|              | Server 用该 ID 找到主容器并请求启动。
|                       |<- success ------------------|              | Docker 确认启动请求成功。
|<- 202 + sandbox_id ---|                             |              | SDK 收到 OpenSandbox 的沙箱 ID。
```

**图 B · Kubernetes 如何把同一份申请变成一个 Pod？** 把两笔写入分别画出来。第一笔由 Server 内的 `BatchSandboxProvider` 提交，第二笔由部署在集群里的 **OpenSandbox 控制器**提交。最右侧合并展示之前读过的调度与节点执行，具体由谁动作写在注释里。[Server 提交 BatchSandbox](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:601) · [控制器提交 Pod](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:786)

```text
Python SDK              OpenSandbox Server            kube-apiserver            BatchSandbox controller  scheduler / worker  | 注释
|-- POST /sandboxes --->|                             |                         |                        |                   | 同样申请一份 alpine 沙箱。
|                       | create_workload()           |                         |                        |                   | Server 内的 provider 组装 Pod 模板，设 replicas=1。
|                       |-- POST BatchSandbox ------->|                         |                        |                   | 第一笔写入。对象以 sandbox_id 命名。
|                       |<- created BatchSandbox -----|                         |                        |                   | 本步读到这里。API Server 已创建工作负载对象。
|                       |                             |-- BatchSandbox event -->|                        |                   | 集群里的 OpenSandbox 控制器观察到对象。
|                       |                             |<- POST Pod -------------|                        |                   | 第二笔写入。控制器按模板提交一个 Pod。
|                       |                             |<- bind Pod --------------------------------------|                   | kube-scheduler 选定节点并提交绑定。
|                       |                             |-- assigned Pod --------------------------------->|                   | 该节点的 kubelet 观察到 Pod，由容器运行时启动容器。
|                       |                             |<- Pod status ------------------------------------|                   | kubelet 上报 Pod 状态。
|                       |                             |-- Pod update ---------->|                        |                   | OpenSandbox 控制器看到更新。
|                       |                             |<- status / annotations -|                        |                   | 控制器写回 BatchSandbox 的状态和端点信息。
|                       |<- BatchSandbox update ------|                         |                        |                   | Server 观察到工作负载满足创建请求的返回条件。
|<- 202 + sandbox_id ---|                             |                         |                        |                   | SDK 收到沙箱 ID，接回 Topic 01 的查端点和 ping。
```

**Step 001 的阅读边界放在图 B 第一次返回的 `created BatchSandbox`。** 此时 Server 已经知道 Kubernetes 接受了哪份工作负载，SDK 还在等待自己的创建响应。这样读章中 §2.1 时，问题就很具体了：Server 写进这个对象的哪些字段，足以让后面的控制器创建那个 Pod？

### 用户

好的，那么按照当前的这两个图，先替换掉章首的这两张图。

### 助手进度

我会用刚确认的版本替换 Topic 02 Step 001 的两张章首图，并核对图 B 是否在 `created BatchSandbox` 那一行标清了本步的阅读边界。

### 助手回复

已替换 [Topic 02 · Step 001 的两张章首泳道图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:7)，并核对了两图与确认稿一致。

两图从同一份 `alpine` 沙箱申请出发。图 A 展示 Docker 创建并启动主容器。图 B 标出了 Kubernetes 路径的两次写入。Server 先提交 `replicas=1` 的 `BatchSandbox`，随后 OpenSandbox 控制器按模板提交一个 Pod。**本步读到 Server 收到 `created BatchSandbox` 为止。**

### 用户

好的，那么这里其实就可以体现出一个非常大的一系列的差异了，对吧？其实我们使用 Kubernetes 的时候，是使用的是直接 Post 的 Sandbox，还是 Post 的 Sandboxes 要求的是一系列的 Sandbox，还是一个 Sandbox，在对应的 OpenSandbox 当中的框架，这框架里面到底是如何处理这个问题呢？

### 助手进度

我会核对 `POST /sandboxes` 的请求与返回类型，再对照 Kubernetes 后端实际写入的副本数。

### 助手回复

**在本章的 Kubernetes 路径里，一次 `Sandbox.create("alpine")` 申请一份沙箱。** 你在图里看到的两次 POST，发起方和接收方都不同。

1. **Python SDK → OpenSandbox Server：`POST /sandboxes`。** `/sandboxes` 是沙箱集合的地址。向集合 POST，意思是“在这个集合里新建一个成员”。Server 接收的是一份 `CreateSandboxRequest`，成功时返回一份 `CreateSandboxResponse`，其中有一个沙箱 ID。[OpenSandbox 创建接口](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/api/lifecycle.py:86)
2. **OpenSandbox Server → kube-apiserver：创建一个 `BatchSandbox` 对象。** `BatchSandbox` 是 Kubernetes 自定义资源的**类型名**。本例中，Server 用刚生成的 `sandbox_id` 给对象命名，把 Pod 模板放进 `spec.template`，并写入 `spec.replicas: 1`。控制器据此提交一个 Pod。[构造 BatchSandbox](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:550) · [控制器提交 Pod](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:786)

所以这张图可以读成 **一份沙箱申请 → 一个 BatchSandbox 对象 → 一个 Pod**。`sandboxes` 的复数告诉你请求发到哪个集合，`BatchSandbox` 告诉你后端用了哪种资源，**`replicas: 1` 才告诉你控制器在本例里要准备几个 Pod**。

### 用户

要如何把这个对应的概念写在永道图的附近，来避免我不理解或者说产生起因？

### 助手进度

我会把候选文字放在两图共用的导语里，再看图 B 的哪一行最适合提醒读者区分对象数和副本数。先给你看预览。

### 助手回复与终端图稿

建议改两处，让你在第一次看到这两个名字时就能读懂。

**① 图 A 上方，替换章首导语的前两句。** 这里解释两张图共有的 SDK 请求。

> 两张图都从一次 `Sandbox.create("alpine")` 开始。`POST /sandboxes` 中的 `/sandboxes` 是沙箱集合的地址。SDK 每调用一次，就申请创建一份沙箱，成功时收到一个 `sandbox_id`。

**② 图 B 里，调整两行右侧注释。** 把“要几个 Pod”放在组装模板的那一行，把“提交几个对象”放在发请求的那一行。

```text
create_workload()    | 组装 Pod 模板。replicas=1 表示请控制器按模板创建一个 Pod。
POST BatchSandbox    | 第一笔写入。Server 提交一个 BatchSandbox 类型的对象，以 sandbox_id 命名。
```

这样顺着箭头读，就是 **SDK 申请一份沙箱 → Server 提交一个工作负载对象 → 控制器按模板创建一个 Pod**。图 B 原有的 `POST Pod` 那一行正好把最后一步接上。

### 用户

好的 那么按照这样子来修改

### 助手进度

我会按确认稿替换章首导语和图 B 的两条注释，再核对泳道和箭头的对齐。

### 助手回复

已更新 [Topic 02 Step 001 的章首导语和图 B](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:5)，并核对了泳道对齐。现在顺着图读，能区分三个数量：一次 `POST /sandboxes` 申请一份沙箱，Server 提交一个 `BatchSandbox` 对象，控制器按 `replicas=1` 创建一个 Pod。

### 用户

docker不存在 k8s 的 shadula cubelet 等一系列层级的内容，对吗？

### 助手进度

我会对照章首两张图，确认哪些组件属于 Kubernetes，哪些动作在 Docker 路径里由 Docker Engine 接手。

### 助手回复

对。**在图 A 的 Docker 后端路径里，`kube-scheduler` 和 `kubelet` 都不参与。** 最容易看出区别的问题是：这份沙箱要在哪台机器上运行？

- **图 A · Docker**　OpenSandbox Server 已经连到一个具体的 Docker Engine，直接请它创建并启动容器。运行位置就是这个 Engine 所在的主机，无需再从集群里选节点。[Docker 创建与启动源码](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/docker/container_ops.py:515)
- **图 B · Kubernetes**　Server 提交 `BatchSandbox`，OpenSandbox 控制器按模板创建 Pod。接下来才轮到 **`kube-scheduler` 选节点**，再由**该节点上的 `kubelet` 调用容器运行时启动容器**。[章首图 B](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:19)

### 用户

那么有一个问题：在当前的这个图币当中，需要把这里的 CubeShaddler 和 CubeLit 的层级全部展开吗？还是说并不需要？

### 助手进度

我会对照图 B 的阅读边界和已有的 Kubernetes 章节，看哪些交接值得保留在章首。

### 助手回复

**图 B 不需要给 `kube-scheduler` 和 `kubelet` 各开一条泳道。** 本章主要看 OpenSandbox Server 怎样提交 `BatchSandbox`。章首往后多画几步，是为了让你看见这份对象最终怎样变成运行中的 Pod。

我建议保留现有三行交接，只把右侧列名从 `scheduler / worker` 改成 **`kube-scheduler / kubelet`**。`worker` 是节点，`kubelet` 才是在节点上观察 Pod、调用运行时和上报状态的组件。这样逐行读就能分清谁在行动：

- **`bind Pod`** — `kube-scheduler` 选定节点，向 kube-apiserver 提交绑定。
- **`assigned Pod`** — 该节点的 `kubelet` 通过 kube-apiserver 观察到分给自己的 Pod，调用容器运行时启动容器。
- **`Pod status`** — `kubelet` 向 kube-apiserver 上报状态，接回下一行 OpenSandbox 控制器观察到的 `Pod update`。

这三行已经交代了**谁选节点、谁启动容器、状态怎样回到控制器**。要看内部调用时，再回到 [Kubernetes Step 003 · 调度](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/kubernetes/topics/01-agent-sandbox-pod/steps/step-003-kube-scheduler/README.md)、[Step 004 · 节点启动容器](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/kubernetes/topics/01-agent-sandbox-pod/steps/step-004-kubelet-container-start/README.md) 和 [Step 005 · 状态上报](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/kubernetes/topics/01-agent-sandbox-pod/steps/step-005-pod-status-watch/README.md)。

### 用户

出行打算修改的地点以及修改的具体内容。

### 助手进度

我会定位图 B 的列名和三行交接，在终端打印这次建议替换的原文和新稿。

### 助手回复与终端图稿

**修改位置**在 [Topic 02 · Step 001 章首图 B](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:19)。建议保留一条合并泳道，改第 22 行的列名和第 29–31 行的右侧注释。

**当前文字**

```text
第 22 行  列名           scheduler / worker
第 29 行  bind Pod       kube-scheduler 选定节点并提交绑定。
第 30 行  assigned Pod   该节点的 kubelet 观察到 Pod，由容器运行时启动容器。
第 31 行  Pod status     kubelet 上报 Pod 状态。
```

**替换后的文字**

```text
第 22 行  列名           kube-scheduler / kubelet
第 29 行  bind Pod       kube-scheduler 选定节点，向 kube-apiserver 提交绑定。
第 30 行  assigned Pod   该节点的 kubelet 通过 Watch 发现分给自己的 Pod，调用容器运行时启动容器。
第 31 行  Pod status     kubelet 向 kube-apiserver 上报这个 Pod 的状态。
```

排版时将图 B 的注释列整体右移，容纳新列名。这样从第 31 行接着读现有的第 32 行 `Pod update`，就能看清状态的传递方向：**kubelet 上报 → kube-apiserver 更新 Pod → OpenSandbox 控制器观察到更新**。

### 用户

好的，那么先按照这样子来做对应的修改。

### 助手进度

我会按确认稿更新图 B 的列名和三行注释，再检查每一行的注释是否对齐。

### 助手回复

已更新 [Topic 02 · Step 001 章首图 B](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:22)。合并泳道现在标为 `kube-scheduler / kubelet`。三行注释分别说明调度器提交绑定、节点上的 kubelet 通过 Watch 发现分给自己的 Pod 并调用运行时启动容器，以及 kubelet 向 kube-apiserver 上报状态。已核对整张图的右侧注释对齐。

### 用户

好的，那么按照原来的计划，这边的 Topic 2 部分我们需要通过多少轮来解释清楚？

### 助手进度

我会核对 Topic 02 首页的阅读顺序，确认原定有几轮，以及每轮读到哪一次交接。

### 助手回复

原计划是 **三轮讲清从镜像冷创建一份沙箱的主线，之后再做一次预热池对照**。每一轮跟踪图 B 里的一次交接。[Topic 02 原定阅读顺序](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/README.md#阅读顺序)

1. **第一轮，Server 提交什么？** 跟着一份沙箱申请，看 Server 怎样构造 `replicas=1` 的 `BatchSandbox`，启用写限速时在哪里等待令牌。读到 kube-apiserver 返回 `created BatchSandbox` 为止。**我们现在就在这一轮。**
2. **第二轮，谁把模板变成 Pod？** 跟着 OpenSandbox 控制器，看它怎样观察到 `BatchSandbox`、取出模板、提交 `POST Pod`，以及多份申请同时到达时怎样控制并发。Pod 提交后，就接上之前读过的调度和节点启动流程。
3. **第三轮，Server 怎样知道可以答复 SDK？** 跟着状态回传，看控制器怎样写回 `BatchSandbox` 状态，以及 Server 等待很多份沙箱时怎样共享状态观察。读到 SDK 收到 `202 + sandbox_id`，就接回 Topic 01 的查端点和 `GET /ping`。

最后的**预热池对照**只追一个差异：请求带上 `extensions.poolRef`、改为领取已有 Pod 后，前面三轮里的哪些创建和写入仍会发生。

### 用户

我的意思是，如果这边有了张手的图，我们在张中这边需要做哪些调整？
结局是这里需要看的是，请求参数变成了 Kubernetes 的写入，那么会和一般的 Docker 有什么区别？

### 助手进度

我会对照章中的两张图和两个后端的创建源码，找出同一个 `alpine` 参数分别进了哪个对象，再给你看局部修改稿。

### 助手回复与终端图稿

章首已经讲清了**谁调用谁**。章中最值得补的是**同一个请求里的 `alpine`，到两个后端分别变成了什么**。现在 §2.1 把整个模板写成 `spec: <pod_spec>`，恰好把镜像最终落在哪个字段藏起来了。

建议对[章中 §2](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:40) 做三处局部调整，预览如下。

**第一处，在章中请求交接图上方放一个短对照。** 两条路径都从 `Sandbox.create("alpine")` 出发，各自读到第一笔后端创建请求返回。

```text
Docker       container_kwargs["image"] = "alpine"   | 镜像作为创建主容器的参数。
             create_container(**container_kwargs)   | Docker Engine 创建容器，返回 container ID。

Kubernetes   template.spec.containers[].image       | alpine 写入 Pod 模板的主容器规格。
             create_custom_object(body=batchsandbox)| kube-apiserver 创建并返回 BatchSandbox 对象。
```

这里的差别是**第一笔写入已经创建了什么**。Docker 返回容器 ID 时，主容器已经创建，下一步由 Server 请求启动。Kubernetes 返回 `created BatchSandbox` 时，确认的是工作负载对象已创建，实际 Pod 由控制器另行提交。[Docker 创建参数](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/docker/container_ops.py:497) · [Kubernetes 提交对象](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:601)

**第二处，把 §2.1 改为「同一个 alpine 镜像，怎样写进 BatchSandbox？」** 将原来的 `<pod_spec>` 展开到主容器的 `image` 即可。下面是从本例提交对象中裁出的字段。

```yaml
kind: BatchSandbox
metadata:
  name: <sandbox_id>
spec:
  replicas: 1
  template:
    spec:
      containers:
        - name: sandbox
          image: alpine
```

这段可以逐项读：**镜像**来自调用方的请求，**对象名**来自 Server 生成的沙箱 ID，**一个副本**来自 provider 写入的 `replicas: 1`。这样读者也能看出，请求里的镜像被保留下来，Server 又补上了 Kubernetes 后端需要的信息。[主容器的名称与镜像](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/provider_common.py:231) · [BatchSandbox 的名称、副本数和模板](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:550)

**第三处，把 §2.2 的标题改为「组装好的 BatchSandbox 怎样写入 kube-apiserver？」** 沿用现有代码，先看 `body=body` 交出去的就是 §2.1 的对象，再看发送前的条件：配置启用写限速时，客户端先取一个令牌。这样整节从**请求里的镜像**一路读到**提交的对象和返回值**，限速也出现在它实际生效的位置。

### 用户

那么，这里张中部分的函数调用图和泳道图应该如何做对应的修改呢？请从一个整体上的视角给我对这一部分的答案。

### 助手进度

我会把章中的泳道图和函数调用图放在一起核对，让两图沿用同一组编号，并在终端展示完整候选稿。

### 助手回复与终端图稿

我建议章中保留**一张泳道图、一张函数调用图、两个小节**。两张图讲同一次写入，共用 **[1] 组装对象、[2] 提交对象并接收返回值**。读完应该能回答一个问题：Python 只申请了一份 `alpine` 沙箱，为什么 kube-apiserver 收到的却是一份带 Pod 模板的 `BatchSandbox`？

### 2 章中 · 同一份 alpine 申请，怎样变成第一笔 Kubernetes 写入？

**Docker 对照放在两张图前，用一句话接住章首。** Docker 后端把 `alpine` 放进 `create_container()` 的镜像参数，Docker Engine 返回新容器的 ID。Kubernetes 后端把 `alpine` 放进 Pod 模板，kube-apiserver 首先返回新建的 `BatchSandbox` 对象。这个差别决定了章中要跟踪的返回值。[Docker 创建调用](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/docker/container_ops.py:497) · [Kubernetes 创建调用](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:601)

**泳道图 · 谁把什么交给了谁？** 保留 SDK、Server、kube-apiserver 三条泳道。最值得标清的是最后一条箭头向左只回到 **Server**，此时 SDK 仍在等待。

```text
     Python SDK             OpenSandbox Server               kube-apiserver    | 注释
     |-- POST /sandboxes -->|                                |                 | 请求创建一份沙箱，镜像为 alpine。
[1]  |                      | create_workload(...)           |                 | 用 sandbox_id 命名对象，把 alpine 写进 Pod 模板，设 replicas=1。
[2]  |                      |-- POST BatchSandbox ---------->|                 | 发送组装好的对象。启用写限速时，发送前先取令牌。
     |                      |<- created BatchSandbox --------|                 | 本步停在这里。Server 收到已创建的工作负载对象。
```

**函数调用图 · 同一份数据在 Server 内怎样变成请求体？** 把泳道图中的 [1]、[2] 原样移到左侧。以下按源码裁剪，省略其他参数，缩进表示进入被调用的方法。

```text
     KubernetesSandboxService.create_sandbox(request)                     | 接住 SDK 请求。
       sandbox_id = self.generate_sandbox_id()                            | 为本次申请生成 ID。
[1]    self.workload_provider.create_workload(...)                        | 通过 asyncio.to_thread 调用，传入 sandbox_id 和 request.image。
         main_container = _build_main_container(image_spec=..., ...)      | 主容器的 image 取自 image_spec.uri，本例为 alpine。
         runtime_manifest = {...}                                         | 写入 metadata.name、spec.replicas 和包含主容器的 Pod 模板。
         batchsandbox = self.template_manager.merge_with_runtime_values(  | 与配置模板合并，得到要提交的对象。
             runtime_manifest)                                            |
[2]      created = self.k8s_client.create_custom_object(                  | 将上一步的 batchsandbox 作为 body 传给 Kubernetes 客户端。
             ..., body=batchsandbox)                                      |
           if self._write_limiter:                                        | 配置启用写限速时才进入。
               self._write_limiter.acquire()                              | 等待写令牌。
           obj = self.get_custom_objects_api().create_namespaced_custom_object(
               ..., body=body)                                            | 真正向 kube-apiserver 发出创建请求。
           return obj                                                     | 返回的对象由上一层的 created 接住。
```

下面两个小节直接对应图中的编号：

- **§2.1 展开 [1] · 请求里的 alpine 最后写在哪？** 展示裁剪后的 YAML，把原来的 `<pod_spec>` 展开到主容器的 `image: alpine`。读者能在同一个对象里找到三项来源：镜像来自请求，名字来自 Server 生成的 ID，副本数由 provider 设为 1。[主容器的镜像字段](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/provider_common.py:231) · [工作负载对象的字段](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:550)
- **§2.2 展开 [2] · 哪一行真正发出写请求，成功后谁拿到什么？** 沿用现有客户端代码，跟住 `body=batchsandbox → body=body → obj → created`。这条线把提交和返回讲完整，限速就放在实际发送前的 `acquire()` 处解释。[Kubernetes 客户端的写入与返回](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/client.py:186)

章中收在 **Server 已拿到创建后的 BatchSandbox**。下一轮才沿章首图 B 的下一条箭头，看控制器怎样把其中的模板变成实际的 Pod。

### 用户

我的意思是，这里的章中的整体 你打算怎样去写并且做对应的修改

### 助手进度

我会把 §2 从标题一直写到 §2.2 的收尾，作为一段可以直接替换现有正文的完整预览。

### 助手回复与终端图稿

我打算整体替换 [Step 001 README 的 §2 正文](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:40)，写到 §2.2 收尾，再接现有的折叠源码索引。下面是完整正文预览。

## 2 章中 · 一份 alpine 沙箱申请，怎样变成第一笔 Kubernetes 写入？

章首图 A 中，Server 把 `alpine` 作为镜像参数交给 Docker Engine。第一笔创建请求成功后，Server 拿到容器 ID，可以用它启动主容器。

现在打开章首图 B 的同一段。Python 仍然申请一份 `alpine` 沙箱。这次 Server 要先写出一份 **Pod 模板**，把它装进一个 **BatchSandbox 对象**，再交给 kube-apiserver。沿着两步读：**[1] 写进去的对象长什么样？[2] 创建成功后，谁拿到什么？**

**请求交接图 · 从 SDK 的请求到 kube-apiserver 的答复**

```text
     Python SDK             OpenSandbox Server               kube-apiserver    | 注释
     |-- POST /sandboxes -->|                                |                 | SDK 申请一份沙箱，镜像为 alpine。
[1]  |                      | create_workload(...)           |                 | Server 用沙箱 ID、镜像和副本数组装 BatchSandbox。
[2]  |                      |-- POST BatchSandbox ---------->|                 | Server 将这个对象作为请求体提交。
     |                      |<- created BatchSandbox --------|                 | kube-apiserver 把已创建的对象返回给 Server。
```

**函数调用图 · 打开 Server 泳道里的 [1] 和 [2]**

下面裁出冷创建路径。左侧编号与上图一致，缩进表示进入被调用的方法。

```text
     KubernetesSandboxService.create_sandbox(request)                    | 接住 SDK 的创建请求。
       sandbox_id = self.generate_sandbox_id()                           | 为这份沙箱生成 ID。
[1]    self.workload_provider.create_workload(...)                       | 通过 asyncio.to_thread 调用，传入 sandbox_id 和 request.image。
         main_container = _build_main_container(...)                     | 将镜像写入主容器规格。
         runtime_manifest = {...}                                        | 填入对象名、副本数和 Pod 模板。
         batchsandbox = self.template_manager.merge_with_runtime_values( | 合并配置模板，得到待提交的对象。
             runtime_manifest)                                           |
[2]      created = self.k8s_client.create_custom_object(                 | 把 batchsandbox 作为 body 传给 Kubernetes 客户端。
             ..., body=batchsandbox)                                     |
           if self._write_limiter:                                       | 启用写限速时才等待令牌。
               self._write_limiter.acquire()                             |
           ...create_namespaced_custom_object(..., body=body)            | 真正向 kube-apiserver 发出请求。
           return obj                                                    | 返回对象由上一层的 created 接住。
```

### 2.1 展开 [1] · 请求里的 alpine 最后写在哪？

`create_workload()` 收到 `image_spec=request.image`。它先用 `image_spec.uri` 构造名为 `sandbox` 的主容器规格，再将这份规格放入 Pod 模板。下面从本例提交的对象里裁出相关字段。

```yaml
kind: BatchSandbox
metadata:
  name: <sandbox_id>
spec:
  replicas: 1
  template:
    spec:
      containers:
        - name: sandbox
          image: alpine
```

读这段时看三个值。**`alpine` 来自调用方**，决定主容器使用哪个镜像。**`metadata.name` 来自 Server 生成的沙箱 ID**，把工作负载和本次申请对应起来。**`replicas: 1` 由 provider 写入**，告诉后续控制器按这份模板准备一个 Pod。整个 YAML 描述的是一个 BatchSandbox，其中的 `template` 是以后创建 Pod 时使用的规格。

### 2.2 展开 [2] · 组装好的对象怎样写入，答复又回到哪里？

上一步得到的对象在 provider 里叫 `batchsandbox`。provider 调用 `create_custom_object(..., body=batchsandbox)`，所以进入 Kubernetes 客户端后，参数 `body` 指向的就是刚才那份对象。下面裁出发送与返回的代码。

```python
if self._write_limiter:
    self._write_limiter.acquire()

obj = self.get_custom_objects_api().create_namespaced_custom_object(
    group=group,
    version=version,
    namespace=namespace,
    plural=plural,
    body=body,
)
# 此处省略已配置 informer 时的本地记录。
return obj
```

真正发送请求的是 `create_namespaced_custom_object()`。如果配置了 `write_qps > 0`，这个 Server 客户端先取写令牌，令牌耗尽就等待补充。本版本默认 `write_qps=0`，直接发送。这解释了大量沙箱申请同时到达时，**第一笔 Kubernetes 写入可以在哪里限速**。

**本步收在返回值。** kube-apiserver 返回已创建的 BatchSandbox，客户端用 `obj` 接住，provider 用 `created` 接住同一个结果，再从中取出对象名和 UID，交回 Server 的创建流程。此时确认的是 **BatchSandbox 对象已创建**，Python SDK 还在等待。回到章首图 B，下一条交接才是 OpenSandbox 控制器观察到这个对象，按模板提交 Pod。

### 用户

函数代用图只需挑选对应的重点内容进行讲解，并且右边的注释不要给得非常详细和过多。

### 助手进度

我会把函数调用图压到能接上 §2.1 和 §2.2 的几行，把字段来源和限速条件留在对应小节。

### 助手回复与终端图稿

建议把章中的函数调用图缩成下面这样。**[1] 看对象怎样组装，[2] 看对象怎样提交并返回。** 右侧只在数据发生变化或交接的地方写一句。

```text
     KubernetesSandboxService.create_sandbox(request)
       sandbox_id = self.generate_sandbox_id()                       | 生成沙箱 ID。
[1]    self.workload_provider.create_workload(...)
         main_container = _build_main_container(...)                 | 镜像进入 Pod 模板。
         batchsandbox = self.template_manager.merge_with_runtime_values(...)
[2]      created = self.k8s_client.create_custom_object(             | 提交 BatchSandbox。
             ..., body=batchsandbox)
           obj = ...create_namespaced_custom_object(..., body=body)
           return obj                                                | 已创建的对象交回 provider。
```

读图时沿着 `request → batchsandbox → created` 走就够了。镜像具体写在哪个字段，放到 §2.1 的 YAML 里看。`acquire()` 何时等待令牌，放到 §2.2 的发送代码里看。

### 用户

那么这里的等待令牌还需要保留吗，还是说直接不看这些具体的视线细节？

### 助手进度

我会对照 §2.2 的阅读目标和默认配置，判断等待令牌值得在正文里占多少篇幅。

### 助手回复

**这轮可以跳过等待令牌的实现。** 函数调用图和泳道图都沿着 `batchsandbox → 提交给 kube-apiserver → 返回 created` 来画。这就足以回答本章的问题：一份沙箱申请怎样变成一次 Kubernetes 写入。

建议把限速留成 **§2.2 发送代码下面的一句旁注**，因为 Topic 02 后面还要看大量申请同时到达时，Server 怎样控制写入频率。旁注可以直接写成：

> 本版本默认 `write_qps=0`，客户端直接提交。配置 `write_qps > 0` 后，客户端在发送前取写令牌，只有令牌耗尽时才等待。

这样第一次读只需记住**限速发生在发送前，而且需要配置启用**。等读到并发创建时，再回来看 `acquire()`。[写限速配置](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/config.py:782) · [发送前的检查](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/client.py:195)

### 用户

好的，那么按照这个方式，在当前的章节中给出对应的信息和内容。

### 助手进度

我会把确认过的版本写进 Step 001 章中：两张图共用 [1]、[2]，§2.1 展开镜像字段，§2.2 讲清写入和返回，限速只留一句旁注。

### 助手回复

已更新 [Topic 02 · Step 001 章中](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:40)。泳道图和精简后的函数调用图共用两个编号：**[1] 组装 BatchSandbox，[2] 提交对象并接收返回值**。

§2.1 用 YAML 标出 `alpine` 写入主容器的 `image` 字段。§2.2 跟到 kube-apiserver 把创建后的对象交回 Server，此时 Python SDK 还在等待。写限速只在发送代码下方保留一句旁注。

### 用户

好的，也就是说一开始拿到的是 sandbox 对应的 ID，以及这里对于 sandbox 的一系列 specs。这些 specs 符合 k8s 的 YAML 文件组织规范的？

### 助手进度

我会核对源码中沙箱 ID 的生成位置，以及 `spec.template.spec` 是在哪一步组装出来的。

### 助手回复

对，**最终提交的对象符合 Kubernetes 对 `BatchSandbox` 这种资源的字段结构**。顺序上可以再精确一点：

1. **SDK → Server**：SDK 提交 OpenSandbox 的创建参数，例如镜像 `alpine`。Server 收到请求后生成 `sandbox_id`。
2. **Server → provider**：provider 此时拿到的是 **ID 和创建参数**。它根据这些输入组装 Kubernetes 工作负载，把 ID 放进 `metadata.name`，把镜像放进 Pod 模板。[Server 生成 ID 并调用 provider](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/kubernetes_service.py:1115)

图里的两个 `spec` 各管一层：

- **外层 `spec` 是 BatchSandbox 的规格**。`replicas: 1` 表示需要一个副本，`template` 给出这个副本的 Pod 模板。
- **内层 `spec.template.spec` 是 Pod 的规格**。其中的 `containers` 描述容器，本例主容器的 `image` 是 `alpine`。

所以你看到的 **YAML 是 README 展示这个对象的写法**。字段该放哪一层，由 Kubernetes 的资源定义决定。实际源码用 Python 字典组装对象，再把字典作为 `body=batchsandbox` 交给 Kubernetes 客户端。[组装对象并提交](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:550)

### 用户

然后这里的 2.2 的内容是具体做什么的？也就是说，一开始是在 batch sandbox 当中获取到了对应的信息之后，把这个 specs 了之后，在第二步把这个 batch sandbox post 到了 kube 的 API service 上面，要求创建一个满足这里 image spec 的 sandbox，对吗？最后返回的内容是什么呢？
还是热力返回的内容，就是和呃 K8s 部分我们看过的内容一样。

### 助手进度

我会对照 §2.2 的源码和之前 Kubernetes 创建 Pod 的例子，确认 kube-apiserver 返回什么，以及这个返回值最后交给谁。

### 助手回复

对。**§2.1 负责组装对象，§2.2 负责提交对象并接收创建结果。** 到 §2.2 开始时，OpenSandbox Server 手里已经有一份 `batchsandbox` 字典，里面写好了沙箱 ID、`replicas: 1` 和使用 `alpine` 镜像的 Pod 模板。

Server 把整份字典作为请求体 POST 给 kube-apiserver。你说的“创建一个满足 image spec 的沙箱”是**最终目标**。这一笔请求直接创建的是 **BatchSandbox 对象**。之后由 OpenSandbox 控制器读取它，按模板创建 Pod。

**返回方式和之前 Kubernetes Step 001 一样：提交哪种资源，就收到已创建的那种资源对象。**

| 场景 | 提交给 kube-apiserver | kube-apiserver 返回给请求方 |
|---|---|---|
| Kubernetes Step 001 | Pod 对象 | `created Pod` |
| OpenSandbox §2.2 | BatchSandbox 对象 | `created BatchSandbox` |

在 §2.2 的源码里，这个答复先由 Kubernetes 客户端用 `obj` 接住，再返回给 provider，变量叫 `created`。provider 从中取出 **`metadata.name`**（之前填入的沙箱 ID）和 **`metadata.uid`**（Kubernetes 为该对象分配的 UID），连同 `apiVersion`、`kind` 一起交回 Server 的创建流程。[客户端接收对象](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/client.py:197) · [provider 提取返回信息](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:638)

所以读到这里，能确认的是 **Kubernetes 已创建这份 BatchSandbox 对象**。最外层调用 `Sandbox.create("alpine")` 的 Python 程序此时还在等待。

### 用户

我们之前在 Kubernetes 讨论的 Pod 对象和这里的 BatchSendBus 对象有什么不一样？

### 助手进度

我会对照 Kubernetes 的 Pod 定义和 OpenSandbox 的 BatchSandbox 定义，用同一个 `alpine` 例子说明两者分别描述什么、由谁接手。

### 助手回复

你说的 `BatchSendBus` 在源码里叫 **`BatchSandbox`**。两者最直观的区别是：**Pod 描述一个要被调度和运行的单元；BatchSandbox 描述 OpenSandbox 希望控制器按什么模板、准备几个这样的 Pod。**

拿同一个 `alpine` 例子看，两条路径在这里汇合：

```text
之前的 Kubernetes 示例    Python 提交 Pod ────────────────────────────────────┐
                                                                           ├─→ Pod 已创建 → scheduler 选节点 → kubelet 启动容器
当前的 OpenSandbox 示例   Server 提交 BatchSandbox → 控制器按模板提交一个 Pod ──┘
```

| 看哪一点 | Pod | BatchSandbox |
|---|---|---|
| 谁定义它？ | Kubernetes 原生资源 | OpenSandbox 为 Kubernetes 定义的自定义资源 |
| `alpine` 写在哪？ | `spec.containers[].image`，直接描述这个 Pod 的容器 | `spec.template.spec.containers[].image`，描述将来创建 Pod 时采用的模板 |
| 创建成功后谁接手？ | scheduler 为未绑定的 Pod 选节点 | OpenSandbox 控制器读取 `replicas` 和 `template`。本例 `replicas: 1`，因此它再提交一个 Pod |

所以，**BatchSandbox 里的 `template` 是一份 Pod 模板**。控制器按模板创建出来的 Pod，是 kube-apiserver 中另一份有自己 UID 的对象。§2.2 收到 `created BatchSandbox` 时，只能确认前一份对象已经创建。等控制器提交 Pod，才接回你之前读过的 Kubernetes 调度流程。[Pod 定义](/home/hongshi/projects/kubernetes/staging/src/k8s.io/api/core/v1/types.go:6146) · [BatchSandbox 的副本数与 Pod 模板](/home/hongshi/projects/OpenSandbox/kubernetes/apis/sandbox/v1alpha1/batchsandbox_types.go:86) · [控制器创建 Pod](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:786)

### 用户

好的，我们是否需要在这里把这个区别写得非常清楚？

### 助手进度

我会看一下 §2.2 的收尾和章末图，找一个读到 `created BatchSandbox` 时就能分清这两种对象的位置。

### 助手回复与终端图稿

**需要。最合适的位置是 §2.2 的返回值段落**，因为读者正是在看到 `created BatchSandbox` 时，容易把它理解成之前见过的 `created Pod`。建议保留现有的 `obj → created` 返回链，把段末的过渡句换成下面这段。[§2.2 当前收尾](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:109)

> **这里返回的是哪一个对象？** 之前的 Kubernetes 示例直接提交 Pod，收到 `created Pod` 时，供 scheduler 调度的 Pod 对象已经创建。本例提交的是 `BatchSandbox`，收到 `created BatchSandbox` 时，能确认的是带有 `replicas: 1` 和 Pod 模板的工作负载对象已经创建。OpenSandbox 控制器随后按模板提交一个独立的 Pod，调度流程从那个 Pod 接续。

这样 §2.2 回答的是**「此刻已经创建了什么？」**，章末图接着回答**「接下来谁提交 Pod？」**。

### 用户

先给自己觉得比较合理的放置位置。

### 助手进度

我会核对 §2.2 末尾的段落顺序，把建议位置标到具体句子。

### 助手回复

我建议放在 **§2.2 末尾，第 109 行「本步收在返回值」这一段里**。具体是接在「取出对象名和 UID，交回 Server 的创建流程」之后，用 `created Pod` 和 `created BatchSandbox` 的对照替换现有的最后两句。下面紧接折叠的「源码对照」。[查看放置位置](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:109)

这个位置最顺：读者刚弄清 **谁收到了返回值**，下一句正好回答 **这个返回值能证明哪一个对象已经创建**。

### 用户

好的，那么请放在 2.2 的末尾吧。

### 助手进度

我会把这段对照放在 §2.2 的返回值说明之后、折叠源码索引之前。

### 助手回复

已将对照补在 [§2.2 末尾](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:111)，紧接 `obj → created` 的返回链。现在明确区分了两种创建答复：`created Pod` 确认 Pod 对象已创建，`created BatchSandbox` 确认带有 Pod 模板的工作负载对象已创建。后续由 OpenSandbox 控制器按模板提交 Pod。

### 用户

拿同一个 alpine 例子看，两条路径在这里汇合：
 
  之前的 Kubernetes 示例    Python 提交 Pod
                                        └─→ Pod 已创建 → scheduler 选节点 → kubelet 启动容器
  当前的 OpenSandbox 示例   Server 提交 BatchSandbox
                                        └─→ 控制器按模板提交 Pod → 接回上面同一条调度流程
使用这张图

### 助手进度

我会用你给的两条路径图替换 §2.2 末尾的文字对照，让读者直接看到它们在 Pod 创建后汇合。

### 助手回复

已在 [§2.2 末尾](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:111) 换上你给的两条路径图。图下标明了本节的位置：Server 收到 `created BatchSandbox` 后，控制器还要按模板创建 Pod，两条路径才汇合到同一条调度流程。

### 用户

好的，那么现在回到章节的第三个部分：这里的章节末尾这张图需要怎么画？

### 助手进度

我会对照现有章末图、章首图 B 和刚放进 §2.2 的汇合图，先在终端展示一版能接到下一步的章末图。

### 助手回复与终端图稿

建议章末只放**一张累计泳道图**。§2.2 的汇合图已经回答了“直接提交 Pod 和先提交 BatchSandbox 有什么区别”。章末更适合回答另一个问题：**同一份沙箱申请走到哪里了，下一章由谁接手？**

### 3 章末 · Server 已提交 BatchSandbox，接下来谁创建 Pod？

```text
      Python SDK              OpenSandbox Server            kube-apiserver            BatchSandbox controller   | 注释
      |-- POST /sandboxes --->|                             |                         |                         | 申请一份 alpine 沙箱。
[1]   |                       | create_workload(...)        |                         |                         | 以 sandbox_id 命名，模板指定 alpine，replicas=1。
[2]   |                       |-- POST BatchSandbox ------->|                         |                         | 第一笔写入。Server 提交组装好的对象。
      |                       |<- created BatchSandbox -----|                         |                         | 本章读到这里。provider 取出 name 和 UID，SDK 仍在等待。

      |                       |                             |-- BatchSandbox event -->|                         | 下一章从这里接手。控制器观察到这份工作负载。
      |                       |                             |<- POST Pod -------------|                         | 第二笔写入。控制器按模板提交一个 Pod。
```

读图时看两条向 `kube-apiserver` 汇入的箭头。**第一笔由 Server 提交 BatchSandbox**，是本章已经读完的调用。**第二笔由控制器提交 Pod**，是下一章要打开的调用。中间的空行标出阅读边界；控制器通过观察 Kubernetes 对象接手。下一章就从 `spec.template` 出发，看控制器怎样用它构造并提交 Pod。

### 用户

好的，那么先按照这个把张章节末尾的图给换掉。

### 助手进度

我会把 Step 001 的章末换成刚确认的累计泳道图，并核对两笔写入的箭头方向和章节交接位置。

### 助手回复

已替换 [Topic 02 · Step 001 的章末图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:131)。新图沿用章中的 [1]、[2]，在 `created BatchSandbox` 标出本章终点。空行之后接出下一章的第一步：控制器观察到 BatchSandbox，读取 `spec.template`，向 kube-apiserver 提交 Pod。

### 用户

好的，那我们再继续来看一下这里。之前讲述的是在 Python 端的，无论是 Qubitness 里面的实例还是 Open Sandbox 里面的实例，都是提交一个，要么是提交关于 Pod 的 YAML，要么是直接提交这里的 Batch Sandbox 的 YAML。那提交的 Batch Sandbox 的 YAML 也是由控制器，最后按照模板去提交 Pod。多走的一步只是说在这边多增加了一个 Batch Sandbox 的 Controller。那么和我们之前看的 Kubernetes 的 Controller 有什么区别？都是发给了 API Service，API Service 会调用... 好，有 Controller。
我的理解是，原来的情况下，后续的步骤是：先发给 API Server，API Server 记录在 ETCD 当中之后，再发送给 Kube Scheduler；Kube Scheduler 确认之后，再发给一个特定的 Worker node，也就是 Kubelet；然后 Kubelet 创建对应的 Runtime。

在当前的各个 Open Sandbox 步骤当中，到底有哪些不一样的地方？或者说，这边的 Batch Sandbox Controller 就和当时的 ETCD 是一样的，但 ETCD 当时是什么样的缩写？

### 助手进度

我会对照之前的 Pod 调度图和 OpenSandbox 控制器源码，再核实 etcd 的名称来源，把存储、观察和执行这三件事分开讲清楚。

### 助手回复

**BatchSandbox Controller 对应的是你之前读过的 Job 控制器。etcd 在两条路径里都负责保存对象。** 要区分它们，可以问一个具体问题：是谁读了模板，又发出了第二次 `POST`？答案是控制器。

| 路径 | 谁向 kube-apiserver 提交第一个对象？ | 谁提交要运行的 Pod？ |
|---|---|---|
| 之前的原生 Pod 示例 | Python 客户端提交 Pod | 同一个 Python 客户端，第一笔提交就已经是 Pod |
| 之前的原生 Job 示例 | 客户端提交 Job，里面有 Pod 模板 | Kubernetes 内置的 Job 控制器按模板提交 Pod |
| 当前的 OpenSandbox 示例 | Python SDK 先向 **OpenSandbox Server** 申请沙箱，再由 **Server** 向 kube-apiserver 提交 BatchSandbox | OpenSandbox 部署在集群里的 BatchSandbox 控制器按模板提交 Pod |

后两行用的是同一种**协调机制**。Job 控制器观察 Job，目标是让任务达到完成条件。BatchSandbox 控制器观察 BatchSandbox，本例的目标是按 `replicas: 1` 和模板准备一个沙箱 Pod。源码中的 `For(BatchSandbox)` 注册了观察对象，`r.Create(ctx, pod)` 发出了创建 Pod 的请求。kube-apiserver 处理请求、通过 etcd 保存对象，并向已经建立 Watch 的观察者提供更新。[之前读过的 Job 控制器](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/kubernetes/topics/01-agent-sandbox-pod/README.md:53) · [BatchSandbox 控制器注册观察](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:851) · [控制器创建 Pod](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:786)

**一旦有了 Pod，你之前学过的后半段就接上了。** 其中两个箭头可以说得更准确：

1. **scheduler → kube-apiserver**：scheduler 通过 List/Watch 发现待调度的 Pod，选定 `worker-a`，再向 kube-apiserver 提交绑定。绑定成功后，Pod 的 `spec.nodeName` 记录为 `worker-a`。
2. **kubelet → 容器运行时**：`worker-a` 的 kubelet 通过自己的 List/Watch 发现分给本机的 Pod，调用节点上**已经运行的容器运行时**，准备 Pod sandbox、创建并启动容器。scheduler 和 kubelet 通过 API 中的 Pod 对象完成交接。[Kubernetes Step 004 的两条 List/Watch](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/kubernetes/topics/01-agent-sandbox-pod/steps/step-004-kubelet-container-start/README.md:59)

至于 **etcd**，名字来自 Unix 配置目录 **`/etc`** 和 **distributed** 的首字母 **d**，可以记作“分布式的 `/etc`”。它是分布式键值存储。在本例里，kube-apiserver 把 **BatchSandbox 对象**和随后创建的 **Pod 对象**都持久化到 etcd；读取模板、决定要创建 Pod 的是 BatchSandbox 控制器。[etcd 官方名称说明](https://etcd.io/docs/v3.5/learning/why/)

### 用户

也就是说，这边更多像原来的 DropControl，对吧？只不过之前是通过直接 Post 一个 Pod，但现在变成了 Post 一个 Sandboxes。Sandboxes 都是根据对应的模板信息，最后都按照统一的 Pod 转换成统一的 Pod 接口，这是我的理解。

### 助手进度

我会对照章末图确认两次 POST 的接收方，以及哪一步真正创建 Pod。

### 助手回复

对，如果你说的 `DropControl` 是之前的 **Job Controller**，这个类比是合适的。两者都会观察上层资源，再根据其中的 Pod 模板创建 Pod。

你说的“最后走统一的 Pod 接口”抓住了两条路径的汇合点。把 **谁向谁 POST 什么** 分开，就更准确了：

```text
之前直接创建 Pod
Python 客户端           → kube-apiserver       提交 Pod

当前的 OpenSandbox Kubernetes 冷创建路径
Python SDK              → OpenSandbox Server   POST /sandboxes，申请一份沙箱
OpenSandbox Server      → kube-apiserver       提交 BatchSandbox，里面有 Pod 模板
BatchSandbox Controller → kube-apiserver       按模板提交一个新的 Pod
```

所以，“转换”更准确地说是**按模板创建**：原来的 BatchSandbox 继续存在，控制器读取它的 `spec.template`，通过 Kubernetes 原生 Pod API 创建一个独立的 Pod。从这个 Pod 创建成功开始，就接回之前的 scheduler 选节点、kubelet 启动容器。这条路径适用于本章的 Kubernetes / BatchSandbox 后端；之前的 Docker 后端直接创建容器。[Step 001 章末交接图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:131)

### 用户

在原生的 k8s 当中到底有多少个类似的 controller？我已经看到过 job controller，然后在 Open Sandbox 这里面还看到一个 batch sandbox 的 controller，到底有多少个 controller？

### 助手进度

我会按我们读的 Kubernetes 源码版本核对两个数字：内置控制器有多少，以及其中有多少像 Job Controller 一样按 Pod 模板创建 Pod。

### 助手回复

如果你问的是**“像 Job Controller 一样，按模板直接创建 Pod 的原生工作负载控制器有多少？”**，可以先记 **4 个常见的，加 1 个旧的**。如果你问的是 **`kube-controller-manager` 总共注册了多少个控制器条目**，我数了一下本机 Kubernetes 源码版本 `1dc6ca79801`，是 **52 个**。其中还包括节点、存储、证书、垃圾回收等控制器。具体集群启用多少，取决于版本和配置。[本机控制器注册表](/home/hongshi/projects/kubernetes/cmd/kube-controller-manager/app/controller_descriptor.go:138)

| 直接创建 Pod 的控制器 | 它要实现的目标 |
|---|---|
| **Job** | 创建执行任务的 Pod，跟踪任务是否达到完成条件 |
| **ReplicaSet** | 维持指定数量的 Pod 副本 |
| **StatefulSet** | 管理具有稳定身份的 Pod，例如带固定序号的数据库副本 |
| **DaemonSet** | 让每个符合条件的节点运行一个 Pod |
| **ReplicationController**（旧） | 维持指定副本数，现代工作负载通常使用 ReplicaSet |

还有两个常见名字容易一起算进去：**Deployment → ReplicaSet → Pod**，**CronJob → Job → Pod**。它们也属于工作负载控制器，但隔了一层才产生 Pod。[Kubernetes 官方工作负载说明](https://kubernetes.io/docs/concepts/workloads/)

**OpenSandbox 的 BatchSandbox Controller 是额外安装的自定义控制器**，单独于上面的原生注册表。它和 Job Controller 最值得类比的一点是：两者都观察自己的上层对象、读取模板，再通过 kube-apiserver 创建 Pod。本章的 `replicas: 1` 就是让它按模板准备一个沙箱 Pod。[OpenSandbox 控制器创建 Pod](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:786)

### 用户

为什么有这么多控制 K8s 基础组件在我们之前阅读的 K8s 的 6 个步骤中没有完全被包含？哪些是最常用的？

### 助手进度

我会对照六步的原定目标和 Kubernetes 官方的工作负载分类，区分沙箱主线里已经接触的组件，以及日常部署时更常遇到的控制器。

### 助手回复

因为之前六步的目标很具体：**跟住一个 Agent 沙箱 Pod，直到 Python 能观察到它已经运行。** 上一轮数出的 52 个，是本机版本 `kube-controller-manager` 注册的控制器条目。它们各自观察不同资源，一次创建 Pod 并不会依次经过这 52 个控制器。[原定六步阅读范围](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/kubernetes/topics/01-agent-sandbox-pod/scope.md:5)

- **S01–S05 里，Python 已经直接提交了 Pod。** 所以我们追的是 API Server 接收、etcd 保存、scheduler 选节点、kubelet 调用运行时，以及 Python 观察状态。这里已经有了 Pod，自然不会出现“由哪个工作负载控制器按模板创建这个 Pod”这一步。
- **S06 改为提交 Job，才多出一个问题：谁来创建 Pod？** Job Controller 按模板创建 Pod，然后接回 S03。现在的 OpenSandbox 正好复用这层理解：提交的上层对象换成 BatchSandbox，负责创建 Pod 的换成 BatchSandbox Controller。

**哪些最常遇到，取决于你在 Kubernetes 上运行什么。** 对应用开发者，可以按下面几条路径认识它们。[Kubernetes 官方工作负载概览](https://kubernetes.io/docs/concepts/workloads/)

| 你的场景 | 常见的控制器路径 | 它解决的问题 |
|---|---|---|
| 部署长期运行的无状态 API 服务 | **Deployment → ReplicaSet → Pod** | Deployment 管版本滚动更新，ReplicaSet 维持所需副本数。日常一般提交 Deployment。 |
| 跑一次评测或批处理 | **Job → Pod** | 跟踪任务直到完成，按配置重试。定时运行时在前面加一层 **CronJob → Job**。 |
| 在各节点部署日志或监控采集器 | **DaemonSet → Pod** | 在每个符合条件的节点上运行一份。 |
| 部署需要稳定身份或存储的服务 | **StatefulSet → Pod** | 让各副本有稳定身份，并可关联各自的持久存储。 |

**对你当前的阅读，Job Controller 是最有用的参照；如果想补一条日常部署最值得认识的路径，就看 Deployment → ReplicaSet → Pod。** 这也能解释“常见”和“本章需要”为什么会不同：一个长期运行的 OpenSandbox Server 可以由 Deployment 管理，而本章这份按请求创建的沙箱 Pod，沿的是 BatchSandbox Controller 这条路径。

### 用户

不是，我们说的是 controller 这种级别的组件，而不是它子集

### 助手进度

我会回到集群总览，按和控制器管理器并列的组件来回答。

### 助手回复

我上一条数到了控制器管理器里面，层级答错了。你问的是 **Kubernetes 集群架构图上，和 `kube-controller-manager` 并列的基础组件有哪些，以及之前六步覆盖了哪些**。

按官方组件图，控制面列出 **5 类**，节点侧列出 **3 类**。对照我们读过的步骤，可以这样看。[Kubernetes 官方组件图](https://kubernetes.io/docs/concepts/overview/components/)

| 位置 | 基础组件 | 主要职责 | 六步中的位置 |
|---|---|---|---|
| 控制面 | `kube-apiserver` | 接收对象的创建、读取、更新和 Watch 请求 | S01 起贯穿全程 |
| 控制面 | `etcd` | 持久化集群对象 | S02 |
| 控制面 | `kube-scheduler` | 为尚未绑定的 Pod 选择节点 | S03 |
| 控制面 | **`kube-controller-manager`** | 运行 Kubernetes 内置控制器，持续协调对象状态 | S06 通过 Job 看到了它的一项职责 |
| 控制面 | `cloud-controller-manager`（可选） | 对接云厂商的节点、路由、负载均衡等能力 | 六步没有展开 |
| 节点 | `kubelet` | 发现分给本机的 Pod，调用运行时并上报状态 | S04、S05 |
| 节点 | 容器运行时，如 `containerd` | 创建 Pod sandbox，创建并启动容器 | S04 |
| 节点 | `kube-proxy`（可选） | 维护节点上的 Service 流量转发规则 | 总览提过，六步没有深入 |

所以，**对“一个沙箱 Pod 怎样创建、运行并被 Python 观察到”这个目标，最常打交道的六类组件已经读到了。** 只有两类没有专门展开：`kube-proxy` 回答的是“访问 Service 的流量怎样到达后端 Pod”，`cloud-controller-manager` 回答的是“集群怎样调用云厂商的基础设施”。这两个问题都超出了当时六步追踪的任务。[六步原定范围](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/kubernetes/topics/01-agent-sandbox-pod/scope.md:5)

回到当前图 B，**BatchSandbox Controller 应标为 OpenSandbox 部署的扩展组件**。它通过同一个 `kube-apiserver` 观察 BatchSandbox、提交 Pod。原生的 `kube-controller-manager` 则运行在集群控制面，Job Controller 是它管理的控制循环之一。

### 用户

那如果是 GPU 的训练以及对应的算力调度，开源的 Volcano、QQQ 以及 Agent Sandbox 是基于 K8S 构建的吗？
PVC 之类的概念属于同样的基础组件层级吗

### 助手进度

我会按上一轮的集群架构层级来对照，并把你说的「QQQ」先按常和 Volcano 一起讨论的 Kueue 核对。

### 助手回复

如果你说的 **QQQ 是 Kueue**，那么答案是：**Volcano、Kueue、Agent Sandbox 都基于 Kubernetes 构建，属于集群上安装的扩展系统。PVC 属于另一层，它是 Kubernetes 原生的 API 资源对象。**

拿一次“需要 8 张 GPU、还要保存训练 checkpoint”的任务来看：

| 名称 | 在架构里是什么 | 它回答什么问题 |
|---|---|---|
| **Kueue** | 作业排队与配额管理系统 | **这个训练任务现在可以开始吗？** 它检查队列和 GPU 配额，决定等待还是准入。Pod 到具体节点的绑定由调度器完成。[Kueue 官方说明](https://kueue.sigs.k8s.io/docs/overview/) |
| **Volcano** | 包含批处理调度器的系统 | **训练需要的一组 Pod 能放到哪些节点？** 例如 4 个 Pod 各要 2 张 GPU，可以用成组调度（gang scheduling）要求满足整组的最低资源条件后再调度。[Volcano 官方说明](https://volcano.sh/docs/home/introduction/) |
| **Agent Sandbox** | 管理沙箱生命周期的系统 | **Agent 在哪份隔离环境里执行代码？** 它提供 `Sandbox` 自定义资源和控制器，管理背后的 Pod，也可从预热池领取沙箱。这里说的是 Kubernetes SIG Apps 的 Agent Sandbox，与你当前读的 OpenSandbox 是两个项目。[Agent Sandbox 官方说明](https://agent-sandbox.sigs.k8s.io/docs/getting_started/) |
| **PVC** | 原生资源对象，全称 `PersistentVolumeClaim` | **这个 Pod 需要怎样的持久存储？** 例如申请 100 GiB 保存 checkpoint。PVC 描述需求，存储控制器处理绑定，Pod 引用这份 PVC 使用对应的卷。[Kubernetes 持久卷文档](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) |

放回你之前的泳道图，判断层级的方法是看**谁在执行动作，谁是被提交的对象**。比如 `kube-scheduler`、Volcano 调度器、Agent Sandbox 控制器可以占一条泳道；`Pod`、`PVC`、`BatchSandbox` 则写在发往 kube-apiserver 的箭头上。**PVC 和 Pod 同属原生资源层，BatchSandbox 是这一层的自定义资源。**

### 用户

那么有什么事需要了解吗？类似于这里的 Pvc 在当前的强化agent 框架下

### 助手进度

我会对照当前的 OpenSandbox 冷创建路径和 Harbor 的制品交接，看看强化学习里的哪些数据需要跨 Pod 保留，哪些在沙箱结束前取出来就够了。

### 助手回复

在当前的 Agent 强化学习场景里，**PVC 值得了解，但读到能回答一个问题就够了：这份数据在沙箱 Pod 删除以后，谁还需要它，又从哪里拿回来？**

你已经读过的三条路径，答案各不相同：

| 场景 | 数据怎样留下来 | PVC 在这里的作用 |
|---|---|---|
| **OpenSandbox 创建一次性沙箱** | 本章只申请一份 `alpine` 沙箱，没有请求持久卷。 | 这一步可以直接读到 BatchSandbox 和 Pod。以后看到请求的 `volumes` 字段，再打开 Server 处理 PVC 的分支。[OpenSandbox 创建路径](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/kubernetes_service.py:1158) |
| **Harbor 把 Agent 的答案交给独立 verifier** | Agent 写出 `solution.py` → Harbor 在停止沙箱前收集到 Trial 目录 → 上传到验证沙箱。 | 两个沙箱靠**制品传输**交接文件，这条流程本身不依赖共享 PVC。[Harbor H05 §2.1](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/harbor/topics/01-trial-sandbox-backend/steps/step-005-trial-job-result/README.md:137) |
| **GPU 训练中断后恢复** | 新训练 Pod 要能读到上一轮保存的 checkpoint。 | 如果 checkpoint 写在挂载的持久卷上，恢复时需要挂回同一份存储；如果框架上传到了对象存储，就跟踪上传和恢复路径。 |

**关于 PVC，目前掌握三个词就足够读代码：** `PVC` 是存储申请，`PV` 是与申请绑定的存储资源，`volumeMounts.mountPath` 是程序实际读写的容器内路径。看 checkpoint 时，先核对**保存目录是否位于挂载路径下**，再看**销毁沙箱时谁会删除 PVC**。OpenSandbox 对部分由它创建和管理的 PVC 会设置所有者关联，因此“用了 PVC”还不足以判断沙箱销毁后数据会保留多久。[OpenSandbox 的 PVC 所有者处理](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/kubernetes_service.py:1028) · [Kubernetes 持久卷与回收策略](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)

如果你问的是**还有哪些类似 PVC 的概念值得补**，我会随主线只补三项：读 GPU 训练时看 **Pod 的 GPU 资源请求**，读 Agent 隔离时看 **RuntimeClass**，读调用方如何连到沙箱时看 **Pod IP、Service 与 execd endpoint 的关系**。就眼前的 Topic 02，下一步仍是看控制器怎样从 `spec.template` 创建 Pod。

### 用户

先回到一开始的部分，也就是 Open Sandbox 的 topic2 的 kubelet 在 backend 这里。我们知道，通过了 Batch Sandbox Controller 和之前的 controller 其实是一样的，这样的一个 event 转化成 vlpod 之后，依旧通过 kube-scheduler 选定特定的 kubelet，然后返回对应的状态，直到告诉外界 sandbox 已经对应的 sandbox 已经准备好了。

### 助手进度

我会核对控制器创建 Pod、Server 返回沙箱 ID、SDK 确认 execd 就绪这三个位置，把你描述的流程接起来。

### 助手回复

对，**两条路径在 Pod 创建后汇合**，接下来都走 Kubernetes 的调度和节点启动流程。把你刚才的描述校准成四步就很清楚：

1. **控制器看到事件，按模板创建 Pod。** BatchSandbox Controller 和之前的 Job Controller 采用相同的协调机制。事件提醒控制器“这份对象需要处理”，真正用来构造 Pod 的是 `BatchSandbox.spec.template`。控制器据此创建一个独立的 Kubernetes Pod 对象。[控制器创建 Pod](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:786)
2. **scheduler 选的是 Node。** 它把 Pod 绑定到例如 `worker-a` 的节点。该节点上的 kubelet 通过 kube-apiserver 观察到这个 Pod，再调用本机容器运行时启动容器。
3. **状态沿 API 回到 OpenSandbox Server。** kubelet 向 kube-apiserver 上报 Pod 状态；BatchSandbox Controller 观察 Pod 并更新 BatchSandbox；OpenSandbox Server 等待工作负载状态达到 `Allocated` 或 `Running`，向 SDK 返回 `202 + sandbox_id`。[Server 的返回条件](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/kubernetes_service.py:544)
4. **SDK 确认执行服务可用，再把句柄交给 Python。** 默认流程里，SDK 用沙箱 ID 查询 execd 端点，向它发 `GET /ping`。收到 `200 OK` 后，`await Sandbox.create(...)` 才返回可用句柄。[SDK 查询端点并检查就绪](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:736)

所以你说的“告诉外界沙箱准备好了”，要看**外界是谁**：Topic 02 追到的是 **Server 把沙箱 ID 交给 SDK**；再接回 Topic 01，才是 **SDK 确认 execd 可用，把句柄交给调用方**。我们刚读完的 Topic 02 Step 001 只走到 BatchSandbox 对象已创建，下一轮正好从上面第 1 步的控制器接手读起。

### 用户

好的，那么看一下当前这里还有什么需要做的内容吧，还是说我们已经可以到 Topic 2 的下一部分？

### 助手进度

我会对照 Topic 02 的阅读路线和 Step 001 章末，确认本步是否还有未讲清的交接，以及下一部分从哪里开始。

### 助手回复

**可以进入 Topic 02 的第二部分了。** Step 001 的核心交接已经讲清楚：OpenSandbox Server 把一份 `alpine` 沙箱申请组装成 `BatchSandbox`，提交给 kube-apiserver，并收到已创建的对象。此时确认的是第一笔写入成功，Python SDK 仍在等待。限速留作旁注就足够了。[Step 001 章末图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:131)

**Step 002 建议聚焦一个问题：已有 `replicas: 1` 和 Pod 模板，控制器怎样判断还缺一个 Pod，并把它创建出来？** 从 `BatchSandboxReconciler.Reconcile()` 进入，重点看 `scaleBatchSandbox()` 怎样对照期望副本数与已有 Pod、从模板构造 Pod，读到 `r.Create(ctx, pod)` 成功就收尾。这里正好接回你熟悉的 kube-scheduler。至于 Pod 状态怎样传回 Server、Server 何时返回沙箱 ID，属于第三部分。[控制器入口](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:108) · [按模板创建 Pod](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:718)

### 用户

我不是特别理解这里的内容，这里依旧算是 Open Sandbox 的部分，还是说已经到了 Controller 的部分？

### 助手进度

我会对照这一步的源码位置和部署方式，把“属于哪个项目”和“现在由哪个组件执行”放在一起说明。

### 助手回复

**Step 002 仍然属于 OpenSandbox，而且已经走到了它的 Controller 部分。** “OpenSandbox”说的是源码归属，“Controller”说的是现在执行这一步的组件。

- **Step 001 看 OpenSandbox Server（Python）。** 它接收沙箱申请，把 `BatchSandbox` 提交给 kube-apiserver。[Server 提交对象](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:601)
- **Step 002 看 OpenSandbox 的 BatchSandbox Controller（Go）。** 它是部署在 Kubernetes 集群里的独立组件。Server 和 Controller 通过 `BatchSandbox` 对象交接：Server 写入，Controller 观察到后读取模板，再向 kube-apiserver 提交 Pod。[控制器源码](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:108) · [控制器部署清单](/home/hongshi/projects/OpenSandbox/kubernetes/config/manager/manager.yaml:11)

所以你现在的位置是 **OpenSandbox Server → OpenSandbox Controller → Kubernetes 原生 Pod 调度** 中的**中间一段**。读到 Controller 的 `r.Create(ctx, pod)` 成功，下一棒才交给你之前读过的 kube-scheduler。[创建 Pod 的交接点](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:786)

### 用户

那么简单看一下这边的 Open Sandbox 的 Controller。
我是否可以理解它其实类似于一个在 OpenSandbox 体系下的 Kubernetes，按照 Kubernetes Controller 模板专门写出来的一个 Controller，专门只是用来应对 Kubernetes？

### 助手进度

我会看一下这个控制器注册了哪些资源，以及它在这次冷创建中实际做了什么。

### 助手回复

对。更准确地说，**BatchSandbox Controller 是 OpenSandbox 为自己的 Kubernetes 后端编写的自定义控制器**。它部署在 Kubernetes 集群里，沿用和 Job Controller 相同的“观察对象 → 核对期望与实际 → 执行调整”模式。它负责的对象叫 `BatchSandbox`。

拿当前的 `alpine` 例子看，只需抓住两个动作：

1. **观察什么？** OpenSandbox Server 已经提交了一份 `BatchSandbox`。控制器通过 `For(&BatchSandbox{})` 注册观察；收到变化通知后，`Reconcile()` 按名称和命名空间读回这份对象。[注册观察](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:851) · [读回对象](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:117)
2. **具体做什么？** 这份对象要求 `replicas: 1`。在本次冷创建中，当前还缺一个 Pod，控制器就按 `spec.template` 构造它，通过 `r.Create(ctx, pod)` 提交给 kube-apiserver。后面的节点选择和容器启动交给 Kubernetes 原生的 scheduler 和 kubelet。[提交 Pod](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:786)

所以你说“**专门用来应对 Kubernetes**”，对这个控制器是成立的，还可以再缩小一点：**它专门协调 Kubernetes 上的 BatchSandbox 工作负载。** Topic 01 的 Docker 路径由 Server 调用 Docker Engine，不经过这个控制器。
