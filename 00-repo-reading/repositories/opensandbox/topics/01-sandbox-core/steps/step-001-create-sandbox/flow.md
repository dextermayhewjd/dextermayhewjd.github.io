# Step 001 · 阅读交流

此前关于 execd、Alpine 与 SDK 接口的讨论摘要见[专题记录](../../flow.md)。

## 上次讨论 · 架构图旁注预览

### 用户

基于我们当前更多的是了解 OpenSandbox，而不是特定的某一个后端，所以在讲解时要尽量注意这一点，并且最好标注出来。然后后端这边其实是 K8s 或者 Docker，主要是 K8s 吧，我觉得更多一点，或者 Aden Sandbox，我也不知道，这边我的 OpenSandbox 应该有非常多的选择。

### 助手进度

我会在首页和相关章节标清 OpenSandbox 自己负责什么、哪些行为取决于部署后端，并核对你提到的 Docker、Kubernetes 和 Agent Sandbox 在源码里分别处于哪一层。

### 终端预览

```text
首页架构图与 Step 001 章首图 · 右侧注释预览

Python SDK / Sandbox handle    | 框架：SDK 返回句柄，Python 用它操作同一份沙箱。
OpenSandbox Server             | 框架：受理创建、查询端点和删除请求。
Runtime backend                | 部署：Server 按配置使用 Docker 或 Kubernetes 提供运行环境。
execd                          | 框架：在远端沙箱中接收写文件和执行命令的请求。
/tmp/hello.sh                  | 示例：这次写入的脚本路径。

Step 001 · 创建调用旁

sandbox = await Sandbox.create("alpine")    | create 是 SDK 接口，alpine 是示例选用的镜像。
```

### 助手询问

按你之前定的流程，终端已打印预览。是否把「框架、部署、示例」这三种旁注写入 OpenSandbox 首页和 Step 001 的架构图？

选项：按预览写入两处；只标在首页。

### 助手回复

**这三章以 OpenSandbox 为主线。** 要看懂的是 Python SDK 怎样取得沙箱句柄、Server 怎样管理这份沙箱，以及 `execd` 怎样接收命令、交回结果。Kubernetes 是我们之前深入读过的一种部署方式。

你提到的几个名字分属不同层级：

| 层级 | 谁来选择 | 当前版本中的选择 |
|---|---|---|
| 沙箱镜像 | Python 调用方 | `Sandbox.create("alpine")` 选用 Alpine，也可以传入 `python:3.11` 等镜像 |
| 运行后端 | OpenSandbox Server 的部署配置 | `runtime.type` 可选 `docker` 或 `kubernetes` |
| Kubernetes 上的工作负载实现 | Kubernetes 后端的部署配置 | 从镜像创建沙箱时，内置实现有 `batchsandbox` 和 `agent-sandbox` |

所以，如果你说的 “Aden Sandbox” 是 **Agent Sandbox**，它位于 **Kubernetes 这一层下面**。之前的旧章节选了 `Kubernetes → BatchSandbox`，因此 Pod 和控制器出现得多。单看新示例的 `Sandbox.create("alpine")`，只能知道调用方选了什么镜像；实际使用 Docker 还是 Kubernetes，要看 Server 配置。[运行后端配置](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/config.py:1344) · [Kubernetes 工作负载实现](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/provider_factory.py:30)

我建议首页和 Step 001 的图用三种简短旁注：**「框架」**标 SDK、Server 和 `execd`，**「部署」**标运行后端，**「示例」**标 Alpine 和脚本路径。这样以后看到 `execd`，就知道这是本章要理解的 OpenSandbox 组件；看到 `BatchSandbox`，就知道已经进入 Kubernetes 实现细节。两处图的标注已在终端预览，等你确认后写入 README。

## 2026-12-01 · 恢复阅读位置

### 用户

这里我们之前讨论到哪儿

### 助手进度

我会对照 Harbor 的阅读进度、OpenSandbox Step 001 的记录和两处 README，确认上次讨论停在哪里、图稿是否已经写入。

### 助手回复

我们停在 **OpenSandbox 新首页和 Step 001 的创建流程**。Harbor H05 已经读到 Job 收回结果。现在看的这行代码是 `sandbox = await Sandbox.create("alpine")`。[Step 001 · 创建沙箱](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md)

上次厘清了三个层次：

- **框架**：OpenSandbox Server 把沙箱 ID 和查询到的 `execd` 端点交给 SDK。SDK 默认确认就绪后，把可用的 `sandbox` 句柄返回给 Python。
- **部署**：Server 的配置决定使用 Docker 还是 Kubernetes。之前读的 BatchSandbox 和你问到的 Agent Sandbox，都是 Kubernetes 下面的工作负载实现。
- **示例**：`alpine` 是示例显式选的镜像，可以替换。它决定沙箱里有什么程序；这行 Python 代码本身看不出部署后端。

**具体停点是审图。** 上次已在终端预览「框架／部署／示例」三种右侧旁注，准备加到首页和 Step 001 的架构图里。两处 README 目前仍是原图，旁注等你确认。

## 2026-12-01 · 具体卡点

### 用户

看一下这边的 OpenSandbox 的部分到底卡在哪 看一下这边的 OpenSandbox 的部分到底卡在哪

### 助手进度

我会核对 Step 001 的正文和最近的审图记录，区分阅读上需要理清的交接，以及文档上还待确认的改动。

### 助手回复

**卡在 Step 001 的创建交接。** 你之前看到架构图，会把它读成“Python 要先拿到沙箱里的 `execd`”。图上把 `Python SDK / Sandbox handle` 放在同一格，确实容易漏掉中间的接收者。

这行 `sandbox = await Sandbox.create("alpine")` 里面，实际有三次交接：

1. **Server → SDK**：创建请求被受理，返回沙箱 ID。
2. **Server → SDK**：SDK 用这个 ID 查询，取得访问该沙箱中 `execd` 的地址。
3. **SDK → 你的 Python 程序**：默认就绪检查通过，返回本地 `sandbox` 句柄。下一步调用 `sandbox.commands.run(...)` 用的就是它。

**阅读上，从第 2 行接到第 3 行就能往下走。** Alpine 是示例选的镜像，Docker 或 Kubernetes 是部署选择，这一段可以先只跟 SDK、Server 和 `execd`。[Step 001 章中泳道图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:43)

**文档上，停在审图。** 「框架／部署／示例」三种旁注已经预览，首页和 Step 001 仍是原图，待确认是否写入两处。[上次的图稿](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/flow.md:15)

## 2026-12-02 · 从源码恢复章中交接

### 上轮用户消息（中断）

我感觉这边写的东西，我不是特别的明白。并且你需要做到的是，先在 Terminal 中能显示这些对应的数或许这样解释起来可以，但在实际的部分当中，是否应该需要看一下原码对应是怎么写的，然后来反推这边到底应该怎么推才对，否则就不合理。

### 用户

.看一下我们当时读到哪里了？

### 助手进度

我会核对当前阅读入口和 Step 001 的记录，再把上次想看的几行源码直接打印在终端里。

### 助手回复

我们读到 **OpenSandbox Step 001 的章中**，具体卡在 `sandbox = await Sandbox.create("alpine")`：**SDK 查到 `execd` 的地址后，Python 最终拿到的 `sandbox` 是怎么构造出来的？** [Step 001 章中](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:43)

你上次提出，先在终端看原码，再按真实调用顺序反推图。我刚打印了 `Sandbox._launch()` 的对应行。**最适合接着读的是第 763–767 行**：SDK 在本地构造 `Sandbox` 对象，把服务端返回的 ID 存进去，再用 `execd_endpoint` 建立文件和命令接口。默认就绪检查通过后，第 796 行的 `return sandbox` 才把这个对象交回你的 Python 程序。[从构造句柄处接着读](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:763)

首页和 Step 001 的三种旁注仍是预览稿。当前接续点就是用这段源码核对图里的箭头。

## 2026-12-02 · 整体架构与三个阅读阶段

### 用户

我们现在看一下这里的 OpenSandbox 的第一步。我们现在了解到的是，对 OpenSandbox 它提供了 Sandbox 的 handle，可以用于 create、destroy、run 特定的 command。

我比較想要知道的是 OpenCandlebox 的整體架構。
以及当时我们在阅读的时候，也就是可以看这里的 flow.md，是基于怎样的一个目的，把 Open Sandbox 的 steps 分成这三层。

### 助手进度

我会把 `flow.md` 里当时拆步骤的理由和 OpenSandbox 源码里的职责分工并排看，再在终端打印一张图，标出 `create`、`run` 和 `destroy` 各自走哪条路径。

### 终端图稿

见下方助手回复中的同一张两条请求路径图。

### 助手回复

当时拆成三步，是为了回答你在 `flow.md` 里提出的问题：**把 Harbor 的 Trial 和 Kubernetes 的 Pod 暂时放到两边，OpenSandbox 自己给调用方提供了什么？** 我们选了一个普通 Python 程序，跟着它创建、使用、释放**同一份远端沙箱**。所以这三个 Step 表示任务先后经过的三个阶段；架构图回答的是每个阶段由谁负责。[当时的讨论与拆分理由](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/flow.md:3)

**先看架构。** 对这三个步骤，记住两条请求路径就能读下去：

```text
Python SDK
  |-- create / destroy --> OpenSandbox Server --> Docker / Kubernetes   | 管理这份沙箱的生命周期
  |-- files / commands --> execd (inside the sandbox)                   | 在这份沙箱里写文件、执行命令
```

第一条路径上，Server 接收创建、查端点和删除请求，配置的运行后端负责提供和回收环境。第二条路径上，文件与命令请求最终到达沙箱里的 `execd`。图里的箭头表示最终接收方，具体访问地址可以经过代理。官方全景还单列了协议、网络与安全等部分。[官方架构说明](/home/hongshi/projects/OpenSandbox/docs/architecture/index.md:24)

**再看三步为什么在这里分开。**

| 步骤 | 当时想弄清的问题 | 这一章交出的结果 |
|---|---|---|
| **001 创建** | Python 调用 `Sandbox.create("alpine")` 后，怎样取得可操作的沙箱？ | SDK 取得沙箱 ID，查到 `execd` 端点，把它绑定到文件和命令接口，默认检查就绪后返回本地句柄 `sandbox`。 |
| **002 使用** | 有了这个句柄，怎样证明脚本确实在刚创建的那份沙箱里运行？ | `sandbox.files.write_files(...)` 写入远端文件，`sandbox.commands.run(...)` 执行它，Python 从 `Execution` 读回输出。此时沙箱仍可使用。 |
| **003 释放** | 命令结果已经拿到了，谁负责结束沙箱的生命周期？ | `sandbox.destroy()` 请求 Server 删除远端实例，并关闭 SDK 自己持有的本地连接。删除获受理后，后端清理仍可能继续。 |

回到你对 handle 的理解，最值得分清的是这一步：**先调用类方法 `Sandbox.create(...)`，才得到句柄 `sandbox`；随后在这个句柄上调用 `sandbox.commands.run(...)` 和 `sandbox.destroy()`。** Step 001 的关键源码就是 `sandbox = cls(...)`：同一个本地对象同时保存了生命周期服务和指向 `execd` 的命令服务。后两章沿着这两处各走一次。[句柄构造源码](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:763)


## 统一接口适用于哪些沙箱？

### 用户

我是否可以理解为，它给大多数的沙箱提供了一些统一的系列接口？

### 助手进度

我会用刚才的 `create` 和 `run` 对照源码，确认你说的“统一”具体指哪一层。

### 助手回复

对，你抓到了“统一接口”这一点。更准确地说，**OpenSandbox 给调用方提供一套统一接口，用来操作由 OpenSandbox 管理的沙箱。** “大多数”容易让人想到市面上各种沙箱产品；这里讨论的范围是 OpenSandbox 已经支持并接入的运行后端。

比如，Server 可以配置为使用 Docker 或 Kubernetes，但 Python 程序在这两种部署下都可以用 `Sandbox.create(...)` 创建沙箱，拿到句柄后用 `sandbox.commands.run(...)` 执行命令，最后用 `sandbox.destroy()` 释放它。**统一的是调用方表达这些操作的方式**，具体怎样创建和回收运行环境由后端实现。[OpenSandbox 架构说明](/home/hongshi/projects/OpenSandbox/docs/architecture/index.md:33)

## Harbor 的直接适配与 OpenSandbox 适配

### 用户（中断前）

那么我比较想要知道的是，在提供一种完整抽象的条件下，为什么 Hubber 不直接自行适配对应的沙箱？

### 用户

那么我比较想要知道的是，在提供一种完整抽象的条件下，为什么 Harbor 不直接自行适配对应的沙箱？

### 助手进度

我会对照 Harbor 的环境适配器，看它已经直接适配了哪些后端，以及选用 OpenSandbox 时具体把哪部分工作交给了它。

### 用户

你现在在干嘛？

### 助手进度

我在核对 Harbor 自己的源码。已经确认它有直接适配 Docker 的 `DockerEnvironment`，也有调用 OpenSandbox SDK 的 `OpenSandboxEnvironment`。两条路都存在，我用你读过的 `pwd` 来解释它们的区别。

### 助手回复

我刚核对了 Harbor 的源码。**Harbor 确实可以自己适配沙箱，而且已经直接适配了 Docker。OpenSandbox 是另一种可选的环境实现。** [Harbor 环境注册表](/home/hongshi/projects/harbor/src/harbor/environments/factory.py:39)

拿你读过的 `environment.exec("pwd")` 来看，Agent 写的是同一行代码，选用的环境决定谁接手：

- **选 Docker**：Harbor 的 `DockerEnvironment` 负责通过 Docker 执行命令，把结果交回 Agent。
- **选 OpenSandbox**：Harbor 的 `OpenSandboxEnvironment` 调用 `sandbox.commands.run(...)`，再把 SDK 返回的标准输出、标准错误和退出码整理成 Harbor 的 `ExecResult`。[Harbor H04 对应的适配器源码](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L716-L734)

**为什么保留第二条路？** Harbor 的接口解决的是“怎样让同一个 Agent 在不同环境里完成一次 Trial”。选用 OpenSandbox 后，Harbor 只需适配它的 SDK，就能使用由 OpenSandbox 管理的远端沙箱。底层用 Docker 还是 Kubernetes、如何创建环境和找到命令端点，都由 OpenSandbox 那一侧处理。这是源码体现出的分工。

## 大规模启动沙箱时读哪一层

### 用户

那么k8s呢
如果要大规模起沙箱是不是需要了解的是k8s？
还是说需要看一下opensanbox还有这里的agent sandbox呢？

### 助手进度

我会核对 Harbor 有没有直接的 Kubernetes 环境适配器，以及 OpenSandbox 的 Kubernetes 后端怎样选用 Agent Sandbox，再按“使用沙箱”和“运营集群”区分需要学到哪一层。

### 终端图稿

见下方回复中的同一张路径图。

### 助手回复

**如果你负责让大批沙箱在集群里按时启动，Kubernetes 值得重点了解。如果你负责写 Harbor 评测、调用已经部署好的沙箱服务，先掌握 OpenSandbox 的接口就够走通主线。** Agent Sandbox 要看具体部署选了哪种实现。

Harbor 到 Kubernetes 有两条实际路径。比如 Harbor 自带的 `GKEEnvironment` 就会使用 Kubernetes API；另一条是我们正在读的 OpenSandbox 路径：

```text
Harbor -> GKEEnvironment -> Kubernetes API
Harbor -> OpenSandboxEnvironment -> OpenSandbox Server
                                   -> Kubernetes backend -> BatchSandbox or Agent Sandbox
```

第二条路径里，**OpenSandbox** 给 Harbor 提供创建、执行和释放接口。**Kubernetes** 负责集群资源与 Pod 调度。**Agent Sandbox** 是 OpenSandbox 在 Kubernetes 上可选的工作负载实现之一。我们旧章节实际跟的是另一个实现 **BatchSandbox**。[Harbor 的 GKE 适配器](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/gke.py#L384) · [OpenSandbox 的 Kubernetes 后端](/home/hongshi/projects/OpenSandbox/docs/architecture/index.md:197)

拿一个具体问题来划阅读边界：**同时提交 100 个 Trial，为什么只有一部分沙箱及时可用？**

- **先看 Harbor**：100 个 Trial 中，多少个已经开始申请环境，多少个还在队列里？
- **再看 OpenSandbox**：已发出的创建请求，哪些已经返回沙箱 ID？哪些仍在等执行端点就绪？
- **到 Kubernetes 查原因**：对应工作负载有没有生成 Pod？Pod 是否还在等可用节点，或者已经分配节点但镜像尚未拉好？需要追“谁根据工作负载创建 Pod”时，再读部署实际选用的控制器。

**按你现在的进度，我建议先沿 OpenSandbox 走通一份沙箱，再看旧 O03 的并发问题。** 你以前读过的 scheduler、kubelet 和 Pod 状态，到这里正好用得上。等具体环境选用了 `agent-sandbox`，再单独读它的实现。[旧 O03 · 多份 Trial 并发时哪些请求到达 kube-apiserver](</home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/Old Policy/topics/01-sandbox-lifecycle/steps/step-003-control-plane-load/README.md>)

## 已读 Harbor 后的 OpenSandbox 阅读范围

### 用户（中断前）

那么在基于已经看过花本的情况下，我们其实当前更多的就只是用于了解 Observables 是如何处理这些和请求相关的一部分的内容，或者说是对于 agent 的杀项所需要其用的哪些有限实现的哪些功能？

### 用户

那么在基于已经看过harbor的情况下，我们其实当前更多的就只是用于了解 opensandbox 是如何处理这些和请求相关的一部分的内容，或者说是对于 agent 的杀项所需要其用的哪些有限实现的哪些功能？

### 助手进度

我会对照 Harbor 的适配器和 OpenSandbox 的三个步骤，标出 Agent 完成一次任务时实际用到的接口。

### 助手回复

对。**读完 Harbor，我们已经知道一次 Trial 什么时候需要环境、要执行什么命令、要收集什么制品。现在读 OpenSandbox，是为了弄清这些需求怎样在一份远端沙箱里实现。** 你提到的两个方向可以合在一起：用 Agent 需要的几项能力圈定范围，再沿请求看谁接手、返回什么。

| 步骤 | 这次任务需要的能力 | 在 OpenSandbox 里追什么 |
|---|---|---|
| **001 创建** | Harbor 需要一份可用的环境 | Server 返回沙箱 ID；SDK 用 ID 查到 `execd` 端点，默认检查就绪后，把 `sandbox` 句柄交回调用方。 |
| **002 使用** | Agent 需要执行命令，Harbor 需要传入文件、取回制品 | 同一个句柄上的 `.commands` 和 `.files` 怎样把请求送到沙箱里的 `execd`，再把命令输出、退出码或文件内容带回来。 |
| **003 收尾** | Trial 结束后，Harbor 按配置保留或删除环境 | Harbor 的 `stop(delete=...)` 在需要删除时调用 `kill()`，随后用 `close()` 关闭本地连接。OpenSandbox 官方示例用 `destroy()` 合并这两个动作。 |

这里的 **Agent 沙箱**指给 Agent 执行任务用的远端环境。Kubernetes 的 `agent-sandbox` 是其中一种可选的后端实现，等追到具体部署时再展开。[Harbor 环境适配器源码](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/opensandbox.py#L511-L734)

**当前 Step 001 只抓一个问题就够：Harbor 发起创建后，为什么最后拿到的对象可以直接调用 `sandbox.commands.run(...)`？** 接着读 SDK 构造句柄的几行，就能看到它把刚查到的 `execd_endpoint` 绑定给了命令接口。[句柄构造源码](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:763)

## 创建受理、端点与默认就绪检查

### 用户

进入这么多不同种类的沙箱时，它是否只是用于维护同样的标准和功能？所以我们只需要观察它到底提供了什么服务对吗？
或者说，我们现在知道了 Hubber 需要一份环境，这环境需要执行什么命令、Hubber 并且传入文件取回制品，是使用部分，以及 trial 结束之后，按照配置保留或者删除环境，这一点 OpenSandbox 都需要能够做到。
那么我们需要理解的内容是：在当前的条件下，获取一个对应的 Sandbox。这边是直接通过 Python 对应的 SDK 向 OpenSandbox 的 server 发送这样的请求，然后拿到了一个对应的 ID。然后 OpenSandbox 的 server 去具体地拿一个对应的 Sandbox，创建对应的 Sandbox 之后，拿到对应的 endpoint 以及接口，然后返回了这个 endpoint 以及对应的接口。然后通过 PIN 的方式能够返回 status 200 之后，才能够确认把这个 Sandbox 的 句柄还回去对吗？

### 助手进度

我会把创建响应、端点查询和 `ping` 的源码放在一起看，核对每一步是谁发请求、谁返回结果，以及句柄在哪一行构造。

### 助手回复

对，**在当前示例的默认路径上，SDK 确认 `execd` 能响应 `GET /ping` 后，才把 Sandbox 句柄交回 Harbor。** 你说的顺序大体正确，需要分清的是：**Server 返回沙箱 ID 和端点信息，SDK 在本地构造句柄及其操作接口。**

| 次序 | 谁做什么 | 这一步得到什么 |
|---|---|---|
| 1 | Python SDK 向 OpenSandbox Server 发 `POST /sandboxes`。Server 把创建工作交给配置的后端。 | SDK 从 `202 Accepted` 响应里取出 `response.id`。此时知道申请的是哪份沙箱。 |
| 2 | SDK **再发一次查询**，带上这个 ID 和 `execd` 的服务端口。 | Server 返回 `Endpoint`，SDK 知道后续请求该发往哪里。 |
| 3 | SDK 在本地执行 `sandbox = cls(...)`，用同一个 `execd_endpoint` 建立文件、命令和健康检查接口。 | 此时句柄**已经构造好**，还在 SDK 手里。 |
| 4 | SDK 通过该端点向沙箱内的 `execd` 发 `GET /ping`。 | 默认探测收到成功响应（HTTP 200），就绪检查通过，SDK 执行 `return sandbox`。Harbor 这时才拿到句柄。 |

源码里最能说明顺序的是三行：**第 763 行构造对象，第 781 行用这个对象检查就绪，第 796 行返回对象。** 这里的 `200` 说明 `execd` 已经可以响应；Agent 的具体命令要到下一步调用 `sandbox.commands.run(...)` 才开始执行。[SDK 创建路径](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:721)

所以，当前阅读可以聚焦在 **OpenSandbox 对 Harbor 提供哪些共同操作，以及每个操作何时算完成**。单看接口名只能知道“可以创建沙箱”；沿这段源码走一遍，才知道“创建请求已受理”“已找到执行端点”和“调用方已拿到可用句柄”是三个不同的时刻。

## 章首导言预览

### 用户

是否需要在章首开头部分写一下对应的运行逻辑，或者说有哪些点是在当前这个 step 里面需要了解的？

### 助手进度

我会看一下 Step 001 的开头和章中图，把适合放在章首的总览先打印在终端里供你审阅。

### 终端预览

见下方回复的同一份章首预览。

### 助手回复

需要。建议**替换 Step 001 标题下的导言，放在第一张架构图之前**。现在开头问“两者之间靠什么联系起来”，读者还不知道该跟哪条箭头。用三个具体问题带读，既能交代运行顺序，也能把每个 HTTP 请求的细节留给章中泳道图。

**章首预览**

当调用方执行 `sandbox = await Sandbox.create("alpine")` 时，它要拿到一份可以运行命令的远端环境。读下面的图时，沿这次调用看三件事：

1. **申请的是哪份沙箱？** Server 受理创建请求，SDK 从响应中取得沙箱 ID。
2. **后续命令发到哪里？** SDK 用 ID 和端口向 Server 查询 `execd` 的访问地址，再用这个地址在本地构造带有 `.files` 和 `.commands` 的句柄。
3. **调用方什么时候能用它？** 默认流程中，SDK 先用这个句柄向 `execd` 发 `GET /ping`。就绪检查通过后，`Sandbox.create(...)` 才返回，调用方取得 `sandbox`。

本章读到句柄返回为止。下一章接着用它写文件、执行命令。

这版已打印在终端，README 正文待你审阅后再更新。

## 章首局部替换稿

### 用户（中断前）

给正经量算重构的局部位置的修改过后的具体内容。

### 用户

给一下你打算 重构的局部位置的修改过后的具体内容。
生成一个域来打印在 Terminal 当中

### 助手进度

我会把 Step 001 标题下、第一张架构图前的替换稿作为一个完整区块打印在终端里，方便你按 README 的阅读顺序审阅。

### 用户

为什么这么慢

### 助手进度

刚才我先核对了段落位置，还没打印就中断了。现在直接显示替换稿。

### 终端预览

```markdown
# Step 001 · 从 `alpine` 镜像取得可用的 Sandbox 句柄

当 Python 调用 `sandbox = await Sandbox.create("alpine")` 时，OpenSandbox 要把一份远端沙箱变成调用方可以操作的本地句柄。沿这次调用读三个交接：

1. **怎样认出这份沙箱？** SDK 向 OpenSandbox Server 请求创建沙箱。Server 受理后返回创建响应，SDK 从中取出沙箱 ID。
2. **怎样找到沙箱里的执行服务？** SDK 用 ID 和端口向 Server 查询 `execd` 的访问地址，再用这个地址构造句柄上的 `.files` 和 `.commands` 接口。
3. **什么时候把句柄交给调用方？** 此时句柄已经在 SDK 内构造好。默认流程中，SDK 通过它向 `execd` 发送 `GET /ping`。就绪检查通过后，`Sandbox.create(...)` 才返回这个句柄。

本章读到 `return sandbox` 为止。下一章从同一个句柄出发，写入文件并执行命令。

## 本章在官方 Python 示例中的位置
```

### 助手回复

已在终端打印。下面是 Step 001 标题和第一张架构图之间的拟替换正文：

（正文同上方终端预览的两个标题之间。）

### 用户

你没有在终端显示出来啊
我没有在和你的聊天框中看到

### 助手进度及终端原文

下面直接贴在聊天框里。这个代码框就是 Step 001 章首的 Terminal 预览：

```markdown
# Step 001 · 从 `alpine` 镜像取得可用的 Sandbox 句柄

当 Python 调用 `sandbox = await Sandbox.create("alpine")` 时，SDK 要为远端沙箱
构造一个本地句柄。读下面的图时，跟着这三个问题走：

1. 怎样认出这份沙箱？
   SDK 向 OpenSandbox Server 请求创建沙箱，从创建响应中取出沙箱 ID。

2. 怎样找到沙箱里的执行服务？
   SDK 用 ID 和端口向 Server 查询 execd 的访问地址，再把文件接口 `.files`
   和命令接口 `.commands` 绑定到这个地址。此时句柄已在 SDK 内构造好。

3. 什么时候把句柄交给调用方？
   默认流程中，SDK 通过这个地址发送 `GET /ping`。execd 返回 HTTP 200，
   就绪检查通过，`Sandbox.create(...)` 才把句柄返回给 Python。

本章读到 `return sandbox` 为止。下一章用同一个句柄写文件、执行命令。

## 本章在官方 Python 示例中的位置
```

### 助手回复

刚才我把终端输出放在了工具结果里。下面这份预览直接显示在聊天框中，替换范围是 Step 001 标题与「本章在官方 Python 示例中的位置」之间的导言。

（代码框同本条终端原文。）

### 用户

那么尝试先在 MD文件当中写下来的。

### 助手进度

我会把刚才预览的导言写入 Step 001 的 README，再检查三个问题在 Markdown 中是否按顺序显示。

### 助手回复

已将确认过的导言写入 [Step 001 README](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:3)，放在第一张架构图之前。已核对 Markdown 渲染，三个问题按「取得沙箱 ID → 找到 `execd` 端点 → 就绪后返回句柄」的顺序显示。

### 用户

不需要每次都写到 Hugo 当中，先在本地的 Folder 当中解决完这个问题之后再考虑。

### 助手进度

我会把这个约定记在 OpenSandbox 当前步骤的本地记录里。

### 助手回复

明白。OpenSandbox 这一阶段直接在本地文件夹里阅读和修改 Markdown，预览稿贴在聊天框里供你审阅。上次的章首导言已经写在本地 README，Hugo 只是启动了预览服务。以后等本地内容定稿、你决定做网页时，再接入 Hugo。

### 用户

放在开头的位置我觉得并不是特别好，因为我基本上不会在里面看。
是否应该放在张首，本着打开地图的创建端上方，给出这里大概要做什么。

### 助手进度

我会看一下「章首 · 本章打开全程图的创建段」前后的排版，把你实际读图时会看到的位置直接贴出来。

### 终端预览

见下面回复中的同一份局部预览。

### 助手回复

是。建议把提示放在**全程图下方、«章首 · 本章打开全程图的创建段»标题正上方**。你刚看完创建、使用、释放的完整顺序，在这里告诉你“下面只展开第一行”，正好能接上。

本地 README 的局部预览如下：

~~~~markdown
（上方是官方示例的全程图）

**读图提示**　下面展开全程图里的第一行 `Sandbox.create("alpine")`。
跟着 SDK 看三个问题：它怎样取得沙箱 ID？怎样用 ID 查到 `execd` 的地址？
为什么本地句柄已经构造好，还要等 `GET /ping` 成功才交给调用方？

## 章首 · 本章打开全程图的创建段

```python
sandbox = await Sandbox.create("alpine")
```
~~~~

文件开头原来的三点说明随之移到这里，具体答案由章中泳道图给出。这是位置预览，待你确认后写入本地 README。

### 用户

怎样认出这份沙箱？ SDK 向 OpenSandbox Server 请求创建沙箱，从创建响应中取出沙箱 ID。

怎样找到沙箱里的执行服务？ SDK 用 ID 和端口向 Server 查询 execd 的访问地址，再把文件接口 .files 和命令接口 .commands 绑定到这个地址。此时句柄已在 SDK 内构造好。

什么时候把句柄交给调用方？ 默认流程中，SDK 通过这个地址发送 GET /ping。execd 返回 HTTP 200， 就绪检查通过，Sandbox.create(...) 才把句柄返回给 Python。


按照 1, 2 ，3 的方式去读

### 助手进度

我会把你给的三组问答按 1、2、3 放到全程图之后、章首标题之前，方便你一边读问题，一边对照下面的创建流程。

### 终端预览

读全程图里的 `Sandbox.create("alpine")` 时，按以下顺序看：

（三组问答同下方回复。）

### 助手回复

已把这三组问答移到本地 [Step 001 README](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md#本章在官方-python-示例中的位置) 的全程图下方、章首标题之前。按这个顺序读：

1. **怎样认出这份沙箱？** SDK 向 OpenSandbox Server 请求创建沙箱，从创建响应中取出沙箱 ID。

2. **怎样找到沙箱里的执行服务？** SDK 用 ID 和端口向 Server 查询 `execd` 的访问地址，再把文件接口 `.files` 和命令接口 `.commands` 绑定到这个地址。此时句柄已在 SDK 内构造好。

3. **什么时候把句柄交给调用方？** 默认流程中，SDK 通过这个地址发送 `GET /ping`。`execd` 返回 HTTP 200，就绪检查通过，`Sandbox.create(...)` 才把句柄返回给 Python。

### 用户

通过 Python SDK 使用了 Creator 之后，为了返回 Sandbox，中间进行了哪些操作？首先，Python SDK 向 OpenSandbox Server 发送了一个 POST 请求，拿回了 202G 对应的 ID，然后通过 Git 的方式拿到了对应的 Endpoint。通过 PingEndpoint 的方式，再端口端返回 200 的成功，之后就 Return 了这个 Sandbox。这个句柄
那么这个 step 当中，我们还需要了解别的内容吗？

### 助手进度

我会对照 Step 001 的源码和章末图，看看你复述的顺序里还有哪一步值得补上。

### 助手回复

你的顺序基本正确。**Step 001 只需要再补一个动作：SDK 拿到 Endpoint 后，先在本地构造 Sandbox 句柄，再用它做就绪检查。**

1. **取得 ID。** `Sandbox.create(...)` 让 SDK 向 OpenSandbox Server 发 `POST /sandboxes`。HTTP `202 Accepted` 表示创建请求已受理，沙箱 ID 在响应体里。
2. **构造句柄。** SDK 用 ID 和端口向 Server 发 `GET`，取得 `execd` 的 Endpoint。随后执行 `sandbox = cls(...)`，把 ID 存入对象，并把 `.files`、`.commands` 和健康检查接口绑定到这个 Endpoint。
3. **检查并返回。** 默认流程中，SDK 向沙箱里的 `execd` 发 `GET /ping`。收到 HTTP `200` 后，SDK 把**刚才已经构造好的句柄**返回给调用方。[句柄构造与返回的源码](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:763)

**按当前阅读目标，Step 001 到这里就可以收尾。** 这也解释了下一章的起点：调用方写 `sandbox.commands.run(...)` 时，命令接口已经知道要访问哪份沙箱里的 `execd`。

### 用户

那么你打算把这一部分的内容放在章中的哪些部分？

### 助手进度

我会按 Step 001 现有的章中图和图下两段正文标出具体位置，把拟改的局部直接贴在聊天框里。

### 终端预览

见下方回复中的泳道图和三条正文。

### 助手回复

建议放在**章中的两处**，沿用章首的 1、2、3 阅读顺序。

**第一处在泳道图里，插在 `Endpoint` 返回和 `GET /ping` 之间。** 现在这两行紧挨着，读者容易漏掉“SDK 已经在本地构造好句柄”。给 Python SDK 泳道加一行本地动作，就能看清构造和返回发生在不同时刻。[章中图的位置](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:56)

```text
Python SDK                        OpenSandbox Server         execd                        | 注释
|<- Endpoint ---------------------|                          |                            | Server 返回 execd 的访问地址。
| sandbox = cls(...)              |                          |                            | SDK 在本地构造句柄，把操作接口绑定到该端点。
|-- GET /ping ---------------------------------------------->|                            | SDK 用刚构造的句柄检查 execd。
|<- 200 OK --------------------------------------------------|                            | 默认就绪检查通过。
| return sandbox                  |                          |                            | SDK 把这个句柄交给调用方。
```

**第二处在图下、折叠的「源码对照」之前。** 把现在的「先得到身份」「再得到访问能力」两段换成下面三条，让每个问题都能在图里找到对应动作：[图下正文的位置](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:62)

1. **取得 ID。** HTTP `202` 表示创建请求已受理。SDK 从响应体取出 `id`，用它查询同一份沙箱的端点。
2. **构造句柄。** Server 返回 `Endpoint` 后，SDK 在本地执行 `sandbox = cls(...)`，保存 ID，并把文件、命令和健康检查接口绑定到 `execd_endpoint`。
3. **检查并返回。** 默认流程中，SDK 调用 `await sandbox._check_ready(budget)`。等 `execd` 的 `GET /ping` 检查通过，才执行 `return sandbox`。

这版是章中局部预览，待你确认后写入本地 README。

### 用户

不需要单独通过创建一个 text code 的代码来呈现，还说只要放在用套图里面，显示这边已经有一个 sandbox 被创造就可以，并不需要显示这个 sandbox 提供了具体哪些功能？

### 助手进度

我会对照现有泳道图，直接在聊天里预览需要补的那一行。

泳道图里，`Endpoint` 返回这一行标「SDK 取得 execd 的访问地址」。紧接着在 Python SDK 泳道写 `sandbox = cls(...)`，右侧标「SDK 已在本地构造 Sandbox 句柄」。下一行接原有的 `GET /ping`。

### 终端预览

| sandbox = cls(...)              |                          |                            | SDK 已在本地构造 Sandbox 句柄。

### 助手回复

对，章中泳道图只需标清**本地 Sandbox 句柄何时构造好**。直接写“沙箱已创建”容易让人以为 SDK 此时又创建了一份远端环境。这里发生的是 SDK 收到 Endpoint 后，在本地构造指向那份远端沙箱的句柄。

已把 `sandbox = cls(...)` 放进原有的 Python SDK 泳道，位于 `Endpoint` 返回和 `GET /ping` 之间，右侧只标「SDK 已在本地构造 Sandbox 句柄」。后面的 `return sandbox` 表示就绪检查通过，调用方此时拿到它。具体功能留到 Step 002 使用句柄时再展开。[查看章中泳道图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:56)

### 用户

但是，这里我也想要知道，是如何通过这个 sandbox 的 ID 来直接拿到这里的 endpoints 和 port，也就是说构造这边的 endpoint。我觉得这里是否需要在 MD 文件当中给出这里的一系列内容，是如何构造才能知道返回了对应的 endpoint 或者 sandbox 了之后，拥有怎样的一系列的能力。

### 助手进度

我会沿 `get_sandbox_endpoint` 查三件事：端口从哪里来、Server 怎样找到访问地址，以及 SDK 怎样用这个地址构造句柄。然后把适合插进本地 README 的短段落贴出来。

### 终端预览

见下方回复的同一份三点正文。

### 助手回复

需要。建议**放在章中泳道图下方，替换现有的「再得到访问能力」一段**。图里保留 `GET → Endpoint → 构造句柄 → ping` 的顺序，图下解释你现在追问的关键点：**ID 标识哪份沙箱，端口指定要访问沙箱里的哪个服务。端口在发请求之前就已知。**

本地 README 拟写成下面这样：

**SDK 怎样从沙箱 ID 找到 execd？**

1. **ID 和端口分别从哪里来？** ID 取自创建响应的 `response.id`。端口是 SDK 已知的 `DEFAULT_EXECD_PORT = 44772`。SDK 把两者放进同一次查询：`GET /sandboxes/{id}/endpoints/44772`。
2. **谁构造可访问的地址？** Server 调用 `sandbox_service.get_endpoint(sandbox_id, port)`，由运行后端解析地址。例如，BatchSandbox 直连时，后端找到这份沙箱的 Pod IP，再拼上请求中的端口。假设 Pod IP 是 `10.42.0.17`，返回的端点地址就是 `10.42.0.17:44772`。通过网关或代理访问时，地址形式会随部署变化。
3. **拿到地址后为什么能调用命令？** Endpoint 携带访问地址以及按需使用的请求头。SDK 用它构造本地 Sandbox 句柄上的健康检查、文件和命令接口。先通过健康检查接口发 `GET /ping`，确认就绪后返回句柄；下一章调用 `sandbox.commands.run(...)` 时，命令接口已经知道该把请求发到哪里。

这也是 Step 001 适合停下来的地方：**Endpoint 回答“请求往哪里发”，Sandbox 句柄提供“调用方能做什么”。** 本次是正文预览。[SDK 端口常量](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/constants.py:20) · [Server 解析端点](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/api/lifecycle.py:503) · [BatchSandbox 直连地址](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:1431) · [SDK 构造句柄](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:763)

### 用户

那么在 terminal 当中给出一个比较合理的方法。

### 助手进度

我会把这段排成三行终端预览，直接贴在聊天框里，让你从输入的 ID 和端口一路读到返回的句柄。

### 终端预览

见下面回复中的同一份终端图稿。

### 助手回复

建议放在**现有泳道图下方**。按 1、2、3 读，每一步只看「谁拿什么，得到什么」。终端预览如下：

```text
章中 · SDK 怎样找到这份沙箱里的 execd？（放在泳道图下方）

步骤             输入 / 调用                                  得到什么
1. SDK 查询      response.id + DEFAULT_EXECD_PORT (44772)     GET /sandboxes/{id}/endpoints/44772
2. Server 解析   get_endpoint(sandbox_id, port)               Endpoint：供 SDK 访问 execd 的地址
3. SDK 绑定      sandbox = cls(...)                           本地句柄；文件、命令和健康检查接口共用该端点

直连示例：假设后端查到 Pod IP 为 10.42.0.17，第二步返回的地址就是 10.42.0.17:44772。
默认流程：第三步先构造句柄，再通过该端点 GET /ping；收到 200 后，return sandbox。
```

读第一行时尤其要区分：**ID 来自创建响应，端口 `44772` 来自 SDK 常量。两者都是查询的输入，Server 返回的是访问地址。**

### 用户

你见到每次都没有直接在 terminal 中打印出来，而是放在了对应的 roncat 里面，这是不对的。

### 助手进度

刚才的预览只出现在命令运行结果里。这里直接贴出终端正文：

```text
1. SDK 查询
   response.id + DEFAULT_EXECD_PORT (44772)
   → GET /sandboxes/{id}/endpoints/44772

2. Server 解析
   get_endpoint(sandbox_id, port)
   → 返回 Endpoint。以 BatchSandbox 直连为例，若 Pod IP 是 10.42.0.17，
     则 execd 的访问地址是 10.42.0.17:44772。

3. SDK 构造并交回句柄
   sandbox = cls(...)      用该端点构造本地句柄
   GET /ping → 200         默认就绪检查通过
   return sandbox          调用方取得句柄
```

### 助手回复

以后你说「在 Terminal 打印」，我会把完整输出直接放在聊天正文里，你可以当场看，不用点开运行记录。

（输出同本条进度中的终端正文。）

### 用户

这里是否需要考虑的内容，应该是在当前的 sandbox 部分，或者说下面应该给出如何构造对应的 endpoint 和对应的 sandbox。那是否应该以 OOP 的角度去写？这里的 endpoint 和 sandbox 是如何构建的，给了哪些参数、写了哪些必要的参数，同时 endpoint 有哪些功能，是需要写清楚的。

### 助手进度

我会对照 `SandboxEndpoint` 的定义和 `Sandbox._launch()` 里的构造代码，把“构造时传什么”和“构造后能做什么”分开讲。

### 终端预览

同本条回复中的完整预览。

### 助手回复

**适合用 OOP 的角度写，放在章中泳道图下方，替换「再得到访问能力」那一段。** 泳道图已经说明了调用顺序。图下值得回答的是：Server 返回的地址信息，怎样变成 Python 里可以调用的 `sandbox.commands.run(...)`？关键在于 **SDK 用端点构造服务客户端，再把这些客户端装进 Sandbox 句柄**。

拟放进本地 README 的内容如下：

```text
1. Server 解析 Endpoint：怎样找到服务？
   输入：sandbox_id + port。ID 来自创建响应，execd 的端口由 SDK 指定为 44772。
   输出：endpoint 地址，以及部署要求随请求携带的 headers。
   例子：BatchSandbox 直连时，若 Pod IP 为 10.42.0.17，地址就是 10.42.0.17:44772。

2. SDK 构造 SandboxEndpoint：怎样使用这个地址？
   必填：endpoint。headers 默认是空字典，origin 默认是 None。
   行为：build_request_headers(connection_config) 整理访问该端点所需的请求头。
   命令客户端取它的地址和请求头，把后续请求发往同一份沙箱。

3. SDK 构造 Sandbox：调用方最终能做什么？
   sandbox_id         ← response.id，标识这份远端沙箱
   sandbox_service    ← 生命周期客户端，用于请求删除等操作
   filesystem_service ← 用 execd_endpoint 构造，供 sandbox.files 读写文件
   command_service    ← 用 execd_endpoint 构造，供 sandbox.commands.run(...) 执行命令
   health_service     ← 用 execd_endpoint 构造，供 SDK 在返回句柄前检查就绪
```

第三项列的是**本章需要跟踪的参数**。按实际 `Sandbox.__init__` 签名，必填项还包括 `metrics_service`、`egress_service` 和 `connection_config`。这些由 SDK 在内部准备；调用方在本例写的是 `await Sandbox.create("alpine")`。完整签名适合放在折叠的源码对照里。[Endpoint 的构造](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/adapters/converter/sandbox_model_converter.py:725) · [Endpoint 的字段与方法](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/models/sandboxes.py:1069) · [Sandbox 的构造参数](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:139)

### 用户

这个不太像一个，这里为什么不放在 text code 里面？
这里并不适合完全使用文字来描述和说明。

### 助手进度

我会把它改成能沿箭头读的 `text` 图，把实际字段和构造调用放在中间，中文说明放在右边。

### 终端图稿

见下方回复中的同一份对象构造图。

### 助手回复

上一版虽然用了 `text` 代码框，里面排的仍是三段说明。放到章中泳道图下方，我建议改成下面这张**对象构造图**。从上往下看数据怎样传递，再看底部的两条分支，就能知道为什么返回的句柄可以写文件和运行命令。

```text
response.id + DEFAULT_EXECD_PORT (44772)                       | SDK 用沙箱 ID 和已知端口查询
    |
    v
GET /sandboxes/{id}/endpoints/44772
    |
    v
Endpoint(endpoint="10.42.0.17:44772")                          | Server 返回地址；这里取直连示例
    |
    v
execd_endpoint = SandboxEndpoint(                              | SDK 把响应转换成本地连接信息
    endpoint=api_endpoint.endpoint,                            | 必填：服务地址
    headers=headers,                                           | 默认 {}，可携带路由或认证信息
    origin=origin,                                             | 默认 None，记录沙箱来源
)
    |
    v
sandbox = cls(                                                 | SDK 在本地构造 Sandbox 句柄
    sandbox_id=response.id,                                    | 标识远端实例
    sandbox_service=sandbox_service,                           | 接回 Server 的生命周期接口
    filesystem_service=factory.create_filesystem_service(execd_endpoint),
    command_service=factory.create_command_service(execd_endpoint),
    health_service=factory.create_health_service(execd_endpoint),
    ...                                                        | 其余构造参数在此折叠
)
    |
    +-- await sandbox._check_ready(budget)                     | 默认通过 execd 端点发 GET /ping
    |
    +-- return sandbox                                         | 检查通过，句柄交回调用方
            |
            +-- sandbox.files.write_files(...)                 | 下一章：向这份沙箱写文件
            +-- sandbox.commands.run(...)                      | 下一章：在同一份沙箱执行命令
```

这张图是按源码裁剪的阅读图。**读图时留意同一个 `execd_endpoint` 连续出现了三次**：文件、命令和健康检查客户端都用它构造，所以它们访问的是同一份沙箱里的执行服务。示例 IP 用于展示地址形状。[Endpoint 转换源码](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/adapters/converter/sandbox_model_converter.py:725) · [Sandbox 构造源码](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:763)

### 用户

上面的涌道图是和给助调的关系，但是下面的这张图是否并不太适合。请回看一下 Dressage 或者说 Slime 当中是如何阅读并且构建 scope 的。

### 助手进度

我会用 `repo-reading-scope` 对照 Dressage 和 Slime 的实际 scope，看它们怎样选入口、裁剪调用和确定停止位置，再判断 Step 001 的泳道图下面该放什么。

### 终端图稿

同下方回复中的局部调用骨架。

### 助手回复

回看 Dressage 和 Slime 后，我建议**保留上面的泳道图，把下面拟议的对象构造图换成一段局部调用骨架**。上一版把 Server 返回的地址、SDK 的对象字段、下一章的 `run()` 和 `write_files()` 连成一棵树，读者容易把“对象拥有这个接口”读成“创建时已经执行了这个调用”。

两个已有 scope 的做法很具体：

- **Dressage Step 002** 先在 `generate` 的主线里标出 `get_proxy_client()` 和 `claim_prewarm(...)`，再局部展开怎样取客户端、怎样领取预热结果。拿到 `handle` 后，后续初始化只作为下一段的位置保留。[Dressage · 上层位置与本步阅读](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/dressage/topics/01-native-agent-rollout/steps/step-002-proxy-client-and-prewarm-claim/01-scope.md:29)
- **Slime Step 007** 在 `_generate` 中定位 `baseline = await swe.prepare_workspace(...)`，然后沿 `prepare_workspace` 的正常路径读。等 `baseline` 交回调用方就停止；后面的 `git_diff` 只用来说明这个返回值将被谁消费。[Slime · 局部骨架与停止位置](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/slime/topics/01-coding-agent-rl/steps/step-007-prepare-workspace/01-scope.md:38)

**套回 OpenSandbox，泳道图回答“谁向谁发请求”，下面的骨架回答“SDK 在哪一行把上一步结果交给下一步”。** 入口是 `Sandbox.create("alpine")`；真正组织这段流程的是 `Sandbox._launch()`。建议在现有泳道图正下方这样展示。以下是镜像创建正常路径的教学裁剪，缩进标出相关子调用：

```text
Sandbox.create("alpine")
  return await cls._launch(...)                         | 594      进入创建流程

  [1] response = await create_call(sandbox_service)     | 721      Server 受理创建
      sandbox_id = response.id                          | 722      SDK 取得沙箱 ID

  [2] execd_endpoint, egress_endpoint =                 | 736–743  并发查两个端点，本步只跟 execd
          await _gather_fail_fast(...)
        get_sandbox_endpoint(response.id,               | 737–739  输入是 ID 和已知端口
            DEFAULT_EXECD_PORT, config.use_server_proxy)
      sandbox = cls(...)                                | 763–778  SDK 在本地构造句柄
        command_service=factory.create_command_service(execd_endpoint)
                                                        | 767      端点在这里交给命令客户端

  [3] if not skip_health_check:                         | 780–781  默认检查刚构造的句柄
          await sandbox._check_ready(budget)
      return sandbox                                    | 796      句柄交回调用方，本步到此停止
```

其中最值得单独下钻的是 **[2]**：带着“ID 和端口怎样换回 Endpoint”进入 `get_sandbox_endpoint`，看清返回值后，**回到第 767 行**，观察同一个 `execd_endpoint` 怎样交给命令客户端。这就解释了返回的句柄为什么能执行命令。Endpoint 的完整字段适合放在折叠源码对照里，首次执行命令留给 Step 002。以上是本地 README 的预览稿。[OpenSandbox · 创建主流程](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:700)

### 用户

我觉得那么就先按照这个方式，在当前的涌道图的下方，给出具体的函数调用以及返回的内容。

### 助手进度

我会把确认过的调用骨架写进 Step 001 的本地 README，放在章中泳道图正下方，并核对每个返回值接到哪一行。

### 助手回复

已在 [Step 001 的章中泳道图下方](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:63) 加入源码调用骨架，按 **取得沙箱 ID → 查询端点并构造句柄 → 就绪后返回句柄** 三步阅读。图中标出了每个调用交回什么，以及下一步在哪里使用它。已对照本地源码核对调用顺序，并检查 Markdown 渲染。

### 用户

好的，那让我们再来看一下：我在想的是，当前这里的章中的永道图，是否可以和下面的函数调用图的编号放在一块呢？比如说，最左边可以直接放入下面函数特定某一行函数调用的具体编号。

### 助手进度

我会把上下两张图按现有的 `[1]`、`[2]`、`[3]` 对照起来，在聊天框里预览最左侧的编号，让你看到每组请求和返回对应哪段源码。

### 终端预览

同下方回复中的完整泳道图。

### 助手回复

可以。建议在章中泳道图最左边加两列：**`Step` 沿用下方函数调用图的 `[1] [2] [3]`，`SDK line` 标出对应的 `sandbox.py` 行号。** 每组只在第一行写步骤编号，请求和答复放在同一组里。这样既能按三个阶段读，也能从某一行直接找到源码。

```text
Step  SDK line  Python SDK                        OpenSandbox Server         execd                        | 注释
[1]   721       |-- POST /sandboxes ------------->|                          |                            | 提交 alpine 镜像，Server 交给配置的运行后端。
      721–722   |<- 202 + id ---------------------|                          |                            | SDK 取得这份沙箱的标识。

[2]   736–739   |-- GET .../endpoints/{port} ---->|                          |                            | 用 ID 查询 execd 的访问地址。
      736–739   |<- Endpoint ---------------------|                          |                            | SDK 取得 execd 的访问地址。
      763       | sandbox = cls(...)              |                          |                            | SDK 已在本地构造 Sandbox 句柄。

[3]   781       |-- GET /ping ---------------------------------------------->|                            | 默认就绪检查到达 execd。
      781       |<- 200 OK --------------------------------------------------|                            | 沙箱已可接受本例的操作。
      796       | return sandbox                  |                          |                            | Python 拿到本地句柄。
```

例如，上图看到 **`[2] / 763`**，就能在下图的 **`[2]`** 里找到 `sandbox = cls(...)`。而 `GET /ping` 和 `200 OK` 都对应 **781**，因为这一次往返发生在同一个 `await sandbox._check_ready(budget)` 调用内部。这里的行号始终指 SDK 侧的调用位置。

这是本地 README 的排版预览。

### 用户

是的，我觉得这样联系在一块会比较好。

### 助手进度

我会把刚才确认的两列写进本地 Step 001 的章中泳道图，再核对它们与下方调用骨架的编号和行号。

### 助手回复

已在本地 [Step 001 的章中泳道图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:52) 左侧加入 `Step` 和 `SDK line` 两列，并核对了下方调用骨架和源码行号。现在读到上图 `[2]` 的第 763 行，就能直接在下图找到 `sandbox = cls(...)`，看清句柄在哪一步构造。

### 用户

好的，这里我们可以看到，我们一开始在 call 对应的一个 sandbox service，然后拿到对应 sandbox 的 ID，同时呢，又需要拿到这里的这个 sandbox 的 endpoint。但是这里为什么又会有两个 endpoint？
然后在底下一个是 sandbox 的 class，sandbox 通过 SDK 的 class function 来构建这里的 sandbox 这个 instance，给予了这个 ID 以及 Command Service。Command Service 就是 factory create Command Service 来给出了这里的 execution 的 endpoint。
最后才是通过一个 health check 来查看是否具体 ready，如果 ready 的话才返回这个 sandbox。
那么这里的章钟是否也需要像比如说章首是 1 的话，章钟就应该是 2？2。然后这边的局部调用途算是 2.1 吗？还是不能算 2.1？然后下面是否需要 2.1？需要具体的去看一下这里的两个 endpoint 分别是什么 endpoint 呢？对吧？以及 Command service 到底是什么 service？
这里的颗粒度到底需要多细，你觉得才是比较合适的？

### 助手进度

我会对照 `_launch()` 和工厂方法，确认两个端点各给谁用，再按章中已有的 `[1]–[3]` 给一版小节安排。

### 终端预览

同下方回复中的端点分支图。

### 助手回复

你的理解里需要调一下方向：**先查到 `execd_endpoint`，再把它传给 `create_command_service(...)`。工厂返回的是本地命令客户端 `CommandsAdapter`。** SDK 把这个客户端装进本地 `Sandbox` 实例，调用方以后通过 `sandbox.commands.run(...)` 使用它。创建句柄这一刻还没有执行命令。[工厂方法源码](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/adapters/factory.py:93)

**为什么有两个 Endpoint？** 在本章的 `alpine` 镜像路径上，SDK 用**同一个沙箱 ID、两个不同端口**并发查询。ID 决定是哪份沙箱，端口决定要访问其中哪项服务：

```text
同一个 response.id
  +-- 44772 -> execd_endpoint  -> 文件、命令、健康检查客户端
  |                                create_command_service(execd_endpoint)
  |                                -> CommandsAdapter -> sandbox.commands
  |
  +-- 18080 -> egress_endpoint -> 出站网络策略客户端
```

`execd` 接收命令、文件操作和健康探测。默认就绪检查的 `GET /ping` 走这条路径，通过后才返回句柄。`egress` 用来管理沙箱访问外部网络时的策略，本章知道它为什么单独占一个端点就够了。[两个端点的查询与绑定](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:736)

**章节结构上，我建议把现有局部调用图定为 2.1。** 首页定位图作为导读，正文这样排：

- **1 章首 · 打开创建调用**：从 `Sandbox.create("alpine")` 进入。
- **2 章中 · 从创建响应到可用句柄**：保留泳道图，看 SDK、Server、execd 之间的请求与返回。
  - **2.1 SDK 怎样构造并交回句柄？** 保留现有局部调用骨架，在它的 **[2]** 下面放上面这张小图。第 736 行回答“为什么有两个地址”，第 767 行回答“哪个地址交给了命令客户端”。
- **3 章末 · 调用方拿到了什么？** 收在 `return sandbox`，接到下一章的第一次使用。

**2.1 是文档小节号，方括号 [1]–[3] 是上下两图共用的执行阶段。** 这样颗粒度刚好：本章读到“命令客户端已绑定到这份沙箱”就停；`run()` 怎样发 `POST /command`、怎样取回输出，放到 Step 002。

### 用户

我觉得类似于你，比如说你在这里给出的对于 endpoint 的解释，就比较适合放入 2相关的对应内容当中。
请你给出这里你打算的编号吧。
每一个标题如何分段便好

### 助手进度

我会按当前 README 的内容排一版目录，把两个 Endpoint 的解释放到章中，直接在聊天框里展示标题和编号。

### 终端预览

同下方目录。

### 助手回复

建议**章首、章中、章末分别用 1、2、3，章中拆成 2.1 和 2.2**。你关心的 Endpoint 和 Command Service 放在同一个 2.2，正好能连起来读。

```text
Step 001 · 从镜像取得可用的 Sandbox 句柄

导读 · 本章在全程图中的位置
1 章首 · 从 Sandbox.create("alpine") 进入
2 章中 · 从创建请求到返回 Sandbox 句柄
  2.1 SDK 怎样取得 ID、构造句柄并检查就绪？
  2.2 同一份沙箱为什么有两个 Endpoint？命令客户端用哪一个？
3 章末 · 调用方拿到了什么，下一步怎样使用？
```

| 位置 | 放什么内容 |
|---|---|
| **导读** | 放现有架构图和全程图。让读者先找到本章打开的是哪一段。 |
| **1 章首** | 放创建调用和现有的三个读图问题：怎样认出沙箱、怎样找到执行服务、什么时候交回句柄。 |
| **2 章中** | 标题下直接放主泳道图。看 SDK、Server、execd 之间的请求与返回。 |
| **2.1 局部调用** | 放现有的 `Sandbox._launch()` 调用图，沿 **[1] 取 ID → [2] 查端点并构造句柄 → [3] 检查并返回** 读到 `return sandbox`。 |
| **2.2 展开 [2]** | 放端点分支小图。先解释同一个 ID 为什么查出 `execd_endpoint` 和 `egress_endpoint`，再沿 `execd_endpoint → create_command_service(...) → CommandsAdapter → sandbox.commands` 说明命令客户端从哪里来。 |
| **3 章末** | 用累计图接回调用方：手里已有可用的 `sandbox`，Step 002 从第一次使用这个句柄开始。 |

这样翻到 **2.2** 时，读者知道自己正在放大 **2.1 图里的 [2]**。读到“命令客户端已经绑定执行端点”就可以收住，实际发命令留给下一章。

### 用户

那么，但是这里的 endpoint 是函数调用里面的第 2 部分了。那么你可以先按照当前这样的顺序进行修改吧，然后我们再看一下，这个第 2 部分是否还除了目前你给的 2.1 之外，还有别的部分需要看。

### 助手进度

我会按已确认的顺序更新本地 README：两张总图都放在第 2 节，2.1 展开图里的 `[2]`。改完后我会对照源码，看看 `[2]` 还有哪一次交接值得单独讲。

### 助手回复

已按确认的顺序更新[本地 Step 001 README](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:49)。**第 2 节**直接放泳道图和函数调用图，两图共用 `[1]–[3]`；**2.1** 展开其中的 `[2]`，说明同一个沙箱 ID 为什么查两个端点，以及两个端点分别交给哪个客户端。

就函数调用的 **`[2]`** 而言，除了分清两个端点，最值得看的是**第 767 行的交接**：`create_command_service(execd_endpoint)` 接收已经查到的执行端点，返回本地 `CommandsAdapter`，随后调用方通过 `sandbox.commands` 使用它。这一层已放进 2.1，**目前建议读到这里，不必再拆 2.2**。等 Step 002 真正调用 `run(...)` 时，再看客户端怎样发出命令、收回结果。

### 用户

好的，那么是是否需要看一下这里的 call service，或者说这边的 house check，还是说你觉得当前不需要在这个 step 当中洗揪这些东西？

### 助手进度

我会对照 Step 001 的 `[1]` 和 `[3]`，看 `create_call` 实际调用谁，以及默认健康检查怎样判定就绪，再给出这两处各自的阅读停止点。

### 助手回复

**这两处都值得看一眼，各追一层就够。** 在 Step 001 里，`create_call` 解释“沙箱 ID 从哪里来”，health check 解释“SDK 什么时候才把句柄交回来”。我建议沿现有的 `[1]` 和 `[3]` 读，暂时不用另开小节。

1. **`[1]` 看清谁发起创建。** 在本章的镜像创建路径里，第 602 行把 `create_call` 定义为对 `service.create_sandbox(...)` 的调用。到第 721 行，`_launch()` 执行 `await create_call(sandbox_service)`，取得创建响应，下一行读取 `response.id`。**读到 ID 能接给后面的端点查询，就可以停。** [SDK 创建调用](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:602)
2. **`[3]` 看清为什么要等。** 此时 SDK 已经构造好本地句柄，但刚取得的地址能否访问，还要实际探测。默认情况下，`_check_ready(budget)` 通过健康客户端向 `execd` 发 `GET /ping`。探测成功后才走到 `return sandbox`；如果在规定时间内仍未就绪，这次创建调用会失败。**读到能区分“Server 已受理创建”和“execd 已可访问”，就可以停。** [默认健康探测](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:472)

如果现在只挑一处再看，我建议选 **`[3]`**。你已经能复述“POST 后拿到 ID”，健康检查补上的正是最后一个区别：**有 ID、能查到地址、能通过这个地址访问执行服务，是三个先后的结果。**

### 用户

你会怎么写这边的具体细节？请给出在 terminal 当中的具体细节。

### 助手进度

我会把 `[1]` 和 `[3]` 各展开一层，核对源码里的调用和返回，再把可放进 README 的终端预览完整贴在聊天里。

### 终端预览

同下方回复中的调用图。

### 助手回复

我会把下面两段分别嵌入**第 2 节现有函数调用图的 `[1]` 和 `[3]`**。`[2]` 继续由 2.1 展开。终端预览如下，左边沿调用读，右边是 `sandbox.py` 行号和这一步的交接。

```text
[1] 取得沙箱 ID：create_call 在哪里定义，在哪里执行？

Sandbox.create("alpine")
  create_call=lambda service: service.create_sandbox(...)  | 602  把创建动作交给 _launch

Sandbox._launch(...)
  sandbox_service = factory.create_sandbox_service()       | 720  得到 SDK 本地的生命周期客户端
  response = await create_call(sandbox_service)            | 721  执行上面的创建动作：POST /sandboxes
  sandbox_id = response.id                                 | 722  202 表示已受理，从响应体取出 ID

  -> 接回 [2]：用 response.id 和服务端口查询 Endpoint。


[3] 交回沙箱句柄：句柄已经构造好，SDK 还在等什么？

Sandbox._launch(...)
  if not skip_health_check:                                | 780  本例使用默认就绪检查
      await sandbox._check_ready(budget)                   | 781  等待检查通过
        budget.health(self._probe_health, ...)             | 504  在剩余就绪时间内探测
          await self._health_service.ping(self.id)         | 476  通过已绑定的 execd 端点发 GET /ping
            HTTP 200 -> True                               |      execd 已响应，本次探测成功

  return sandbox                                           | 796  将 [2] 构造的同一个句柄交给调用方
```

这里最值得保留的区别是：`[1]` 返回**创建响应**，SDK 从中取 ID；`[3]` 的检查通过后只是继续执行，真正把 **Sandbox 句柄**交回调用方的是第 796 行。若一直未就绪直到超时，创建调用会报错。这版仅作预览。

### 用户

好的，请把这一系列的部分全都按照顺序展开。那一开始的其实应该作为 2.1，然后的话后面第二个函数选作为 2.2，绕星的最后一个 launch 作为 2.3。

### 助手进度

我会把第 2 节的两张总图保留在一起，下面按图中的 `[1]`、`[2]`、`[3]` 排成 2.1、2.2、2.3。最后一节从 `_launch()` 的就绪检查读到 `return sandbox`。

### 助手回复

已更新本地 [Step 001 README](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:98)。第 2 节先看泳道图和函数调用图，下面按相同编号依次展开：

1. **2.1 对应 [1]**：`create_call` 怎样发起创建，并从响应中取得沙箱 ID。
2. **2.2 对应 [2]**：SDK 怎样用同一个 ID 查询 `execd` 和 `egress` 两个端点，再用它们构造服务客户端和本地句柄。
3. **2.3 对应 [3]**：回到同一次 `_launch()` 调用，看默认健康检查怎样通过 `GET /ping` 确认就绪，最后执行 `return sandbox`。

已核对 Markdown 渲染：两张总图在前，三个小节各有一张局部调用图。

### 用户

好的，那么现在来看一下，你觉得还有什么需要看的地方？

### 助手进度

我会对照 Step 001 的收尾和 Step 002 的开头，看看还有没有会妨碍你理解下一步的缺口。

### 助手回复

**按这次的阅读目标，Step 001 可以收尾。** 2.1 已经讲清谁发起创建、ID 从哪里来；2.2 讲清两个端点各给谁用；2.3 讲清为什么本地句柄已经构造好，SDK 还要等 `GET /ping` 成功才交给调用方。读到 `return sandbox`，这次创建调用就闭环了。[Step 001 章末](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:157)

**下一个值得看的问题是：同一个 `sandbox` 怎样让前一次写入的文件，在后一次命令里被找到？** 建议进入 Step 002 时先跟住一个具体值 `/tmp/hello.sh`：

1. `sandbox.files.write_files(...)` 把**路径和脚本内容**送进远端沙箱。
2. `sandbox.commands.run("sh /tmp/hello.sh OpenSandbox")` 发送**命令字符串**，远端的 `sh` 按同一路径打开刚写好的文件。
3. SDK 收回执行事件，调用方从 `execution.logs.stdout` 读到输出。

这三步正好用上本章的结论：`.files` 和 `.commands` 绑定了同一份沙箱的 `execd` 端点。读下一章时，先看**两次请求分别带了什么、最后返回什么**，就能把它和 Harbor 的 `Environment.exec()` 接起来。[Step 002 · 写入并执行脚本](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-002-execute-script/README.md:25)

### 用户

那么请在每一个部分给我看一下你打算修改的内容在哪里吧，从 Topic 1 的 Step 1 开始。

### 助手进度

我先只看 Topic 01 的 Step 001，在终端把拟插入位置的前后原文和新增段落一起打印出来。

### 助手回复与终端预览

先看 **Topic 01 · Step 001**。我建议只加一处：**放在章中「请求交接图」结束之后、「SDK 函数调用图」之前**，也就是当前 README 的第 65 行和第 67 行之间。[查看插入位置](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:65)

原图的 [1] 只有两根箭头：SDK 发出 `POST /sandboxes`，Server 返回 `202 + id`。你追问的 Docker 创建和启动恰好发生在这两根箭头之间。下面是拟插入的完整内容，已在终端预览。

**展开 [1] · 如果 Server 配置为 Docker，两根箭头之间发生了什么？**

沿用 `Sandbox.create("alpine")`。这里选 Docker 作后端示例，`alpine` 是请求里的镜像名。

```text
Python SDK                 OpenSandbox Server              Docker Engine       | 注释
|-- POST /sandboxes ------>|                               |                   | [1] 开始：申请一份使用 alpine 的沙箱。
|                          |-- create container ---------->|                   | Server 请求创建主容器。
|                          |<- container ID ---------------|                   | Docker 把容器 ID 交给 Server。
|                          |-- start container ----------->|                   | Server 用这个 ID 启动主容器。
|                          |<- success --------------------|                   | 主容器已启动。
|<- 202 + sandbox_id ------|                               |                   | [1] 结束：SDK 收到沙箱 ID。
```

接着回到主图 [2]：SDK 用最后一行的 `sandbox_id` 查询执行端点。

这张局部图沿用主图的 **[1]**。这样，创建时的两个 ID 各自交给谁、后面用来做什么，都能直接从箭头读出来。当前 README 尚未修改。

### 用户

但是问题是，拿到了对应的这样一个 sandbox 之后，git endpoints 这些都与这个具体的 docker engine 无关了吗？全都变成 docker engine 下的 exe cd 这个部分吗？

### 助手进度

我会沿着 Docker 后端的 `GET endpoint` 查一次源码，把“谁查地址”和“谁在这个地址上接收请求”分开画出来。

### 助手回复

**`GET endpoint` 这一步仍然和 Docker 后端有关。** 这里你拿到的是 **sandbox ID**。SDK 还要查地址、做就绪检查，`Sandbox.create()` 才会把可用的 `sandbox` 句柄交给 Python。

沿 Topic 01 的编号，只跟执行服务 `execd` 这一条线：

```text
[1] SDK ← OpenSandbox Server       202 + sandbox_id
[2] SDK → OpenSandbox Server       GET /sandboxes/{id}/endpoints/44772
        Server → Docker 后端       用 sandbox_id 找到容器，按网络配置解析访问地址
    SDK ← OpenSandbox Server       Endpoint
[3] SDK → Endpoint → execd         GET /ping，收到 200 后返回 sandbox 句柄
```

**[2] 是找地址。** 接收查询的是 **OpenSandbox Server**。例如在本章版本的 Docker bridge 网络下，后端会读取容器标签中记录的宿主机映射端口，用它构造可访问的 endpoint。因此，SDK 从 Server 拿地址，而这个地址怎样算出来，取决于 Docker 的网络配置。[Server 接收端点查询](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/api/lifecycle.py:448) · [Docker 后端解析地址](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/docker/networking.py:241)

**[3] 是用地址。** `execd` 是运行在沙箱容器里的服务进程，Docker Engine 负责管理这个容器。SDK 用查到的地址发 `GET /ping`，以及下一章的文件上传和命令请求，最终处理它们的是 `execd`。Topic 01 图里另外查的 egress endpoint 用于出站网络策略，是另一条服务路径。[SDK 查询两个端点](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:736)

所以 Step 001 拟补的 Docker 图下面，值得再接一句：**“拿到 sandbox ID 后，SDK 向 Server 查执行地址；Server 通过 Docker 后端解析地址，SDK 再用这个地址访问容器里的 execd。”**

### 用户

或者说，我们看了这么多的 exe cd，exe cd 到底是什么？我目前知道它只是一个直行的一个端口。
给出你打算在修改的章中，这张图具体打算怎样做出对应的修改。

### 助手进度

我会核对 `execd` 在容器里怎样启动、由谁处理 `/ping` 和 `/command`，再在终端预览 Step 001 的章中图。README 等你确认后再改。

### 助手回复与终端图稿

**`execd` 是 OpenSandbox 放在沙箱容器里运行的 HTTP 服务进程。** 你记住的“执行端口”是它默认监听的 **`44772`**。两者的关系可以从一条命令看出来：SDK 发出 `POST /command`，请求通过端口到达 `execd`，由 `execd` 的命令处理函数接手执行并返回事件流。端口负责让请求找到进程，实际干活的是进程。[默认监听端口](/home/hongshi/projects/OpenSandbox/components/execd/pkg/flag/parser.go:45) · [命令处理入口](/home/hongshi/projects/OpenSandbox/components/execd/pkg/web/router.go:120)

**我建议直接展开 Step 001 章中的「请求交接图」**，保留已有的 [1]–[3]。增加 `Docker Engine` 一列，并把最后一列标成 `execd (in container)`。下面按 Docker 后端、SDK 直连执行端点的例子预览，只跟 `execd` 这一个端点。

```text
Step  Python SDK               OpenSandbox Server          Docker Engine        execd (in container)  | 注释
[1]   |-- POST /sandboxes ---->|                           |                    |                     | 申请使用 alpine 的沙箱。
      |                        |-- create container ------>|                    |                     | Docker 创建主容器。
      |                        |<- container ID -----------|                    |                     | Server 取得 Docker 容器 ID。
      |                        |-- start container ------->|                    |                     | 容器启动，启动脚本拉起 execd。
      |                        |                           |                    | listen :44772       | execd 在容器内监听 HTTP 请求。
      |<- 202 + sandbox_id ----|                           |                    |                     | SDK 取得 OpenSandbox 沙箱 ID。

[2]   |-- GET endpoint(44772) >|                           |                    |                     | SDK 用 sandbox_id 向 Server 查执行服务地址。
      |                        | resolve endpoint          |                    |                     | Docker 后端按容器网络和端口映射解析地址。
      |<- Endpoint ------------|                           |                    |                     | SDK 用这个地址构造 .files 和 .commands。

[3]   |-- GET /ping ----------------------------------------------------------->|                     | 请求沿 Endpoint 到达 execd。
      |<- 200 OK ---------------------------------------------------------------|                     | execd 回应；默认就绪检查通过。
      | return sandbox         |                           |                    |                     | Python 拿到可用句柄。
```

这次改图最重要的是 **[2] 和 [3] 的箭头落在不同列**。[2] 的问题是“我去哪里找执行服务？”，由 OpenSandbox Server 根据 Docker 后端的信息返回可访问的 Endpoint。这个地址可能带宿主机映射端口，所以 SDK 实际连接的地址要以查询结果为准。[3] 的问题是“这个服务现在能回应吗？”，回答者才是容器里的 `execd`。[Docker 端点解析](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/docker/networking.py:241) · [execd 的 ping 路由](/home/hongshi/projects/OpenSandbox/components/execd/pkg/web/router.go:66)

图读到 `return sandbox` 就收尾。下一章的 `POST /files/upload` 和 `POST /command` 都沿用这里找到的执行服务。以上是终端预览，README 尚未修改。

### 用户

这是原本的  sandbox 等于 cluster 的部分被省略掉，原先在章中的第一张图里面的内容应该完整保留。

### 助手进度

我会逐行对照原图，特别核对 `sandbox = cls(...)` 的位置。终端预览会保留原来的行号和 SDK 动作，再补上 Docker 后端的交接。

### 助手回复与终端图稿

上一版确实漏了第 763 行 `sandbox = cls(...)`。这里的 `cls` 指当前要实例化的 `Sandbox` 类。**第 763 行构造句柄，第 781 行用这个句柄检查就绪，第 796 行才把它返回给调用方。** 少了构造这一行，就看不出最后返回的对象是在哪里创建的。[句柄构造源码](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:763)

下面以原来的章中第一张图为底稿，保留全部 SDK 行号、动作和右侧注释。新增的后端动作放在对应请求与答复之间，`SDK line` 留空。图中按 Docker 配置展开，`execd` 是容器内默认监听 `44772` 的 HTTP 服务进程。

```text
Step  SDK line  Python SDK                        OpenSandbox Server           Docker Engine      execd (in container)   | 注释
[1]   721       |-- POST /sandboxes ------------->|                            |                  |                      | 提交 alpine 镜像，Server 交给配置的运行后端。
                |                                 |-- create container ------->|                  |                      | Docker 创建主容器。
                |                                 |<- container ID ------------|                  |                      | Server 取得容器 ID。
                |                                 |-- start container -------->|                  |                      | 容器启动时，启动脚本拉起 execd。
      721–722   |<- 202 + id ---------------------|                            |                  |                      | SDK 取得这份沙箱的标识。

[2]   736–739   |-- GET .../endpoints/{port} ---->|                            |                  |                      | 用 ID 查询 execd 的访问地址。
                |                                 | resolve endpoint           |                  |                      | Docker 后端根据容器网络配置解析地址。
      736–739   |<- Endpoint ---------------------|                            |                  |                      | SDK 取得 execd 的访问地址。
      763       | sandbox = cls(...)              |                            |                  |                      | SDK 已在本地构造 Sandbox 句柄。

[3]   781       |-- GET /ping ------------------------------------------------------------------->|                      | 默认就绪检查到达 execd。
      781       |<- 200 OK -----------------------------------------------------------------------|                      | 沙箱已可接受本例的操作。
      796       | return sandbox                  |                            |                  |                      | Python 拿到本地句柄。
```

读 [2] 时尤其要保留这个顺序：**收到 Endpoint → 在 Python 本地执行 `sandbox = cls(...)` → 进入 [3] 检查就绪**。构造时，SDK 把沙箱 ID 和使用该 endpoint 的文件、命令、健康检查客户端装进同一个句柄。

这版已在终端预览，README 尚未修改。

### 用户

好的，那么直接替换掉当前这里的章钟的第一章图吧
最后标记一下，这边的 image 内部只是简单的一个 Docker Engine。
而 Docker Engine 不可以替换为别的部分，我们需要具体讲解这一点吗？

### 助手进度

我会用已确认的图稿替换章中第一张图，并在图下注明 Docker Engine、`alpine` 镜像和容器内的 `execd` 各自处在哪一层。

### 助手回复

已替换 [Topic 01 · Step 001 章中第一张图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:51)，并核对了原图的 SDK 行号和步骤顺序，包括第 763 行 `sandbox = cls(...)`。

图下补了一条简短说明：**`alpine` 是镜像，Docker Engine 在沙箱容器外负责创建和启动容器，`execd` 在容器内监听请求。**

OpenSandbox Server **可以更换后端**。换成 Kubernetes 后，SDK 仍可调用 `Sandbox.create("alpine")`，但图中 Server 后面的箭头需要重画，因为此时涉及提交 BatchSandbox、控制器创建 Pod 等交接。Topic 01 讲清这个区别就够了，具体路径接到 [Topic 02 的后端对照图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md:3)。

### 用户

我的意思是需要在这个图一里面标注一下，Docker 这个 engine 可以替换为任何一个 engine 吗？还是说并不需要？因为我们当前的这个 step 是在讲 Open Sandbox 的这个特定的这样一个 core的流程

### 助手进度

我会用当前图头预览一个最小改法，让读者看出 Docker 是本例选用的后端，同时保留图一的 SDK 主线。

### 助手回复与终端预览

**建议在图一里标一下，只标“Docker 是本例选用的后端”。** “可以替换为任何 engine”这个说法太宽。Server 可以切换到 OpenSandbox 已支持并配置好的后端，例如 Kubernetes；切换后，创建工作负载和解析端点的具体交接也会变化。

最小改法是给列名加一个星号，再把图下注释的第一句接到这个星号上：

```text
Step  SDK line  Python SDK                        OpenSandbox Server           Docker Engine*     execd (in container)   | 注释

* Docker Engine 是本图选用的后端。切换到 OpenSandbox 支持的其他后端时，[1]–[3] 仍按 SDK 主线阅读，Server 创建工作负载和解析端点的过程随配置变化。
```

这样读者第一眼就知道 Docker 这一列是具体实现，而本章要顺着读的仍是 **[1] 申请沙箱、取得 ID → [2] 查询端点、构造句柄 → [3] 检查就绪、返回句柄**。图内标到这里就够了。这是预览，README 尚未改动。

### 用户

我的意思是，你会考虑如何修改这张图来体现这样的一个点，或者说你打算在哪里写清楚？不要太长。

### 助手进度

我会在终端预览图内的一行注释。

### 终端预览

```text
[1]   721       |-- POST /sandboxes ------------->|                            |                  |                      | 提交 alpine 镜像。本例选用 Docker 后端，也可在 Server 中配置 Kubernetes 等受支持的后端。
```

### 助手回复

我建议直接改**图中 [1] `POST /sandboxes` 这一行最右边的注释**。读者看到创建请求时，就能知道 Docker 是本例的选择：

> 提交 `alpine` 镜像。本例选用 Docker 后端，也可在 Server 中配置 Kubernetes 等受支持的后端。

这一行就够了。已在终端预览，README 尚未改动。

### 用户

我比较想要知道的是，对应的 container 是 Docker 起的，那么我的理解是，这里的 endpoint 应该也是通过 Docker 来拿的。但是当前的涌道图上面，其实并没有展示过多这里的部分。还是说，对应的 sandbox service 在此时，在回拿到这个 sandbox 的时候，或者说选定固定后端的时候，这里的具体拿到 endpoint 的这个操作，是基于特定后端来实现的？不过在接口方面，只是给了这样子的一个单独的接口？

### 助手进度

我会核对端点查询在 SDK、Server 和 Docker 后端之间的调用，再预览图中 [2] 需要展开的几行。

### 助手回复与终端图稿

对，你后面的理解更准确：**SDK 调用统一的端点查询接口，Server 通过负责这份沙箱的后端来解析地址。** 在 [2] 开始时，SDK 手里只有 `sandbox_id`。它向 Server 提交这个 ID 和端口 `44772`，Server 路由里对应的是 `sandbox_service.get_endpoint(sandbox_id, port, ...)`。[Server 路由源码](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/api/lifecycle.py:503)

所以“通过 Docker 拿 endpoint”还可以再说精确一点：**Docker 提供容器信息，OpenSandbox 的 Docker 后端用这些信息构造 Endpoint，最后由 Server 返回给 SDK。** 例如在 bridge 网络下，后端按 `sandbox_id` 找到容器，从标签读取映射端口，再结合对外访问的主机地址生成 endpoint。[按 ID 查容器](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/docker/docker_service.py:247) · [Docker 端点解析](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/docker/networking.py:331)

当前图里的 `resolve endpoint` 把这两件事压成了一行。我建议只展开 **[2]**，按 Docker bridge 网络的首次查询画成这样：

```text
[2]   Python SDK                  OpenSandbox Server              Docker Engine
      |-- GET endpoint(id,44772) >|                               |  SDK 此时持有 sandbox_id。
      |                           |-- lookup container by id ---->|  Docker 后端按 sandbox_id 查容器。
      |                           |<- container metadata ---------|  取得容器信息，包括端口映射标签。
      |                           | build Endpoint                |  Server 结合访问主机和映射端口生成地址。
      |<- Endpoint ---------------|                               |  SDK 拿到可访问的 execd 地址。
      | sandbox = cls(...)        |                               |  此时才在本地构造 Sandbox 句柄。
```

**[2] 找地址时，回答 SDK 的是 Server；[3] 用地址发 `GET /ping` 时，回答 SDK 的才是容器里的 `execd`。** 换成 Kubernetes 后端，SDK 仍然提交 ID 和端口，图中间查容器、读端口映射的几行则换成 Kubernetes 后端自己的解析流程。这是终端预览，README 尚未修改。

### 用户

好的，那么是否需要把这个缺失的部分补在当前这个涌道图里面？

### 助手进度

我会按现有泳道图的列宽预览 [2]，看需要补哪几行才能读清 Docker 和 Server 的分工。

### 助手回复与终端图稿

**需要。建议只把 [2] 里现有的 `resolve endpoint` 一行展开成三行。** 这是理解这张图的关键交接：SDK 向 Server 查地址，Docker Engine 提供容器信息，Server 的 Docker 后端据此构造 Endpoint。

按当前 Docker bridge 网络示例，[2] 的终端预览如下：

```text
Step  SDK line  Python SDK                        OpenSandbox Server           Docker Engine      execd (in container)   | 注释
[2]   736–739   |-- GET .../endpoints/{port} ---->|                            |                  |                      | SDK 用 sandbox_id 查询 execd 的访问地址。
                |                                 |-- lookup container ------->|                  |                      | Server 按 sandbox_id 查找容器。
                |                                 |<- container metadata ------|                  |                      | Docker 返回容器信息，包括端口映射标签。
                |                                 | build Endpoint             |                  |                      | Server 的 Docker 后端用主机地址和映射端口构造 Endpoint。
      736–739   |<- Endpoint ---------------------|                            |                  |                      | SDK 取得 execd 的访问地址。
      763       | sandbox = cls(...)              |                            |                  |                      | SDK 已在本地构造 Sandbox 句柄。
```

这样也能解释为什么 [2] 的 `execd` 泳道是空的：**这一段在找服务地址；到 [3] 发出 `GET /ping`，才真正访问这个服务。** 现有 README 尚未改动。[拟替换的位置](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:62)

### 用户

好的，那么按照这个来修复一下这个章钟的首吧。

### 助手进度

我会把确认的三行交接写进章中第一张泳道图的 [2]，并核对它们的位置和列宽。

### 助手回复

已更新 [Topic 01 · Step 001 章中第一张泳道图的第 2 步](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:61)。图中按 Docker bridge 网络示例展开了三次动作：Server 按 `sandbox_id` 查容器，Docker Engine 返回容器元数据，Server 再用主机地址和映射端口构造 `Endpoint`。

已核对泳道对齐和调用顺序：SDK 收到 `Endpoint` 后执行 `sandbox = cls(...)`，到 [3] 才向 `execd` 发送 `GET /ping`。

### 用户

那么在这个基础上修改一下这里的张墨的这张图，和张首的这张图对齐一下，保持一致。

### 助手进度

我会对照 Step 001 的章中图和章末图，把章末的泳道、编号和端点解析步骤对齐，同时核对 Step 002 章首接过的是哪一版图。

### 助手回复

已按最新章中图更新 [Step 001 章末图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:165)，并同步到 [Step 002 章首图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-002-execute-script/README.md:39)。两张承接图已逐行核对，泳道、箭头、编号和注释一致。

现在从章末翻到下一章，能连续看到 Docker 创建并启动容器、Server 查询容器元数据并构造 Endpoint，以及 SDK 执行 `sandbox = cls(...)`、检查 `/ping` 后返回句柄。
