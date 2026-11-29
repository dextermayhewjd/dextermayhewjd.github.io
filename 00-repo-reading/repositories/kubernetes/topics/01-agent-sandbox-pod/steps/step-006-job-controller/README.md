# S06 · Python 提交 Job 后，谁来创建 Pod？

[上一章 · Python 观察容器状态](../step-005-pod-status-watch/README.md) · [本步交流记录](flow.md) · [六个单元的范围](../../scope.md)

## 导言 · 收到 201，手里多了哪个对象？

S05 的 Python 在 `[4]` 拿到创建好的 Pod，知道它的名字，因此可以继续观察这个 Pod。现在 Python 要求集群把同一条 `sleep 600` 命令成功执行一次，于是提交名为 `sandbox-job` 的 Job。第一次 201 的响应体是 **Job**。里面的 `spec.template` 描述了要运行怎样的 Pod，此时 Python 还需要找到控制器实际创建的 Pod，才能沿用 S05 的观察方法。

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
S04  对应节点的 kubelet 通过容器运行时启动容器
  |
  v
S05  kubelet 上报状态 --> API Server --> Python 通过 Watch 观察

S06  另一种入口：提交 Job --> Job 控制器通过 API 创建 Pod --> 接回 S03   <-- 本章
```

| 图 | 这张图回答什么？ | 读图时看哪里？ |
| --- | --- | --- |
| 图一 | 以前谁提交 Pod，谁拿到 Pod？ | 对读 S05 的 `[1]` 与 `[4]`，再看 `[14]` 观察的对象。 |
| 图二 | 改为 Job 后，创建 Pod 的请求从哪里来？ | 两个 POST 的对象、发起方和 201 的接收方。 |
| 图三 | 控制器凭什么再创建一个 Pod，又何时停止创建？ | 同一个 Job 的成功目标、已有 Pod 的状态，以及下一次协调的决定。 |

### 1.1 图一 · 回看 S05，从直接提交 Pod 到看到容器运行

```text
         Python               kube-apiserver            etcd              kube-scheduler     kubelet (worker-a)                         CRI runtime
         |                    |<- List/Watch Pods ------------------------|                  |                                          |
         |                    |<- List/Watch Pods (spec.nodeName=worker-a) ------------------|                                          |

[1]      |-- POST + Pod ----->|                         |                 |                  |                                          |
[2]-[3]  |                    |-- save Pod ------------>|                 |                  |                                          |
         |                    |<- OK + revision --------|                 |                  |                                          |
[4]      |<- 201 + Pod -------|                         |                 |                  |                                          |
         |- LIST Pods ------->|                         |                 |                  |                                          |
         |< PodList + RV -----|                         |                 |                  |                                          |
         |- WATCH from RV --->|                         |                 |                  |                                          |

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

[12]     |                    |                         |                 |                  |- ContainerStatus(containerID) ---------->|
         |                    |                         |                 |                  |< CONTAINER_RUNNING ----------------------|
         |                    |                         |                 |                  | SetPodStatus(...)                        |
[13]     |                    |< PATCH pods/sandbox-demo/status -----------------------------|                                          |
[13a]    |                    |- update Pod status ---->|                 |                  |                                          |
[13b]    |                    |< OK + revision ---------|                 |                  |                                          |
[14]     |< MODIFIED: Pod ----|                         |                 |                  |                                          |
         | state.running?     |                         |                 |                  |                                          |
         | True -> break      |                         |                 |                  |                                          |
```

<details open>
<summary><strong>1.2 从直接提交 Pod 改为提交 Job，哪些组件的职责变了？</strong></summary>

| 组件 | S05 · Python 直接提交 Pod | S06 · Python 提交 Job |
| --- | --- | --- |
| Python 客户端 | 提交 Pod，收到 `201 + Pod` | **提交 Job，收到 `201 + Job`** |
| kube-apiserver | 接收 Python 的 Pod 创建请求 | **两次创建请求**：Python 提交 Job；Job 控制器提交 Pod |
| etcd | 保存 Pod 记录 | 同一个 etcd，**分别保存 Job 和 Pod** |
| Job 控制器 | 未参与这条路径 | **按 Job 模板创建 Pod**；观察执行结果，判断重试或完成 |
| kube-scheduler | 为 Pod 选节点并提交绑定 | 同左 |
| kubelet | 通过运行时启动容器，上报 Pod 状态 | 同左 |
| CRI 容器运行时 | 创建并启动容器 | 同左 |

**从哪一行接回旧流程？** Job 控制器创建出 Pod 后，就接回 `kube-scheduler` 这一行。接着选节点、启动容器、上报 Pod 状态，沿用 S03–S05 的流程。

</details>

## 2. 两次创建请求怎样接回旧流程？

### 2.1 图二 · 谁提交 Job，谁根据模板创建 Pod？

```text
Python             kube-apiserver                 etcd             Job controller [NEW]
  |                      |                          |                       |
  |                      |<-- List/Watch Jobs ------------------------------| 观察 Job
  |-- POST Job --------->|                          |                       |
  |                      |-- create Job ----------->|                       |
  |                      |<-- OK + revision --------|                       |
  |<-- 201 + Job --------|                          |                       |
  |                      |-- ADDED: Job ----------------------------------->| 读取目标和 Pod 模板
  |                      |                          |                       | 判断需要一个 Pod
  |                      |<-- POST Pod -------------------------------------| 按模板创建 Pod
  |                      |-- create Pod ----------->|                       |
  |                      |<-- OK + revision --------|                       |
  |                      |-- 201 + Pod ------------------------------------>| 收到创建好的 Pod
```

**两次 POST 分别是谁发的？**

| 看什么 | `POST Job` | `POST Pod` |
| --- | --- | --- |
| 谁发起？ | Python 客户端 | Job 控制器 |
| 提交什么？ | Job，包含成功目标和 Pod 模板 `spec.template` | 根据模板构造的 Pod |
| 谁处理？ | kube-apiserver | kube-apiserver |
| etcd 保存什么？ | Job 记录，模板是其中一个字段 | 独立的 Pod 记录，有自己的名字和 UID |
| `201` 返回给谁？ | Python 收到创建好的 Job | Job 控制器收到创建好的 Pod |

Job 写入成功后，Python 收到创建答复 `201 + Job`，控制器通过 Watch 收到 `ADDED: Job`。两者的实际接收顺序可以不同。稍后启动的控制器也能通过 List 找到这个 Job。

本例要求成功一次，当前成功数为零，也没有活跃 Pod，于是控制器读取模板并发起 `POST Pod`。创建好的 Pod 接回 S03，由 scheduler 发现并调度。图三再展开控制器怎样根据已有 Pod 的状态决定下一步。

<details open>
<summary><strong>2.2 同一个 sleep 600，直接提交 Pod 和提交 Job 分别怎样写？</strong></summary>

左栏是 S05 中 Python 向 `/api/v1/namespaces/default/pods` 提交的 Pod，右侧与它并排的是 S06 中 Python 向 `/apis/batch/v1/namespaces/default/jobs` 提交的 Job。先看左栏留空的几行，再横向对照两栏底部的容器配置。

```text
Python -> POST Pod               | Python -> POST Job                   | 本节重点
---------------------------------+--------------------------------------+------------
apiVersion: v1                   | apiVersion: batch/v1                 |
kind: Pod                        | kind: Job                            |
metadata:                        | metadata:                            |
  name: sandbox-demo             |   name: sandbox-job                  |
                                 | spec:                                | ① Job 的任务规则
                                 |   completions: 1                     |
                                 |   parallelism: 1                     |
                                 |   backoffLimit: 1                    |
                                 |   template:                          | ② 控制器用它创建 Pod
spec:                            |     spec:                            | ③ 新 Pod 的运行配置
  restartPolicy: Never           |       restartPolicy: Never           |
  containers:                    |       containers:                    |
    - name: sandbox              |         - name: sandbox              |
      image: busybox:1.36.1      |           image: busybox:1.36.1      |
      command: ["sleep", "600"]  |           command: ["sleep", "600"]  |
```

**Python 提交一个 Job 后，控制器从哪里读出任务的目标，又从哪里读出要创建怎样的 Pod？**

**① `Job.spec`｜这项任务怎样执行、怎样算完成？**

- `completions: 1` → **需要成功几次？** 一个 Pod 成功完成，便达到本例的目标。
- `parallelism: 1` → **同时运行几个 Pod？** 本例的目标并行度是一个。
- `backoffLimit: 1` → **失败后还能再试吗？** 本例允许首次失败后再尝试一次。

**② `Job.spec.template`｜需要一个新 Pod 时，控制器拿什么来创建它？**

- `template` → **新 Pod 从哪里来？** 控制器读取这份模板，构造 Pod 对象，再向 kube-apiserver 发起图二的 `POST Pod`。重试时可以沿用同一份模板，新 Pod 有自己的 UID。

**③ `Job.spec.template.spec`｜新 Pod 里的容器具体怎样运行？**

- `containers[].image` → **用哪个镜像？** `busybox:1.36.1`。
- `containers[].command` → **启动时做什么？** 执行 `sleep 600`。
- `restartPolicy: Never` → **容器退出后，kubelet 会在原 Pod 里重启它吗？** 不会。本例若需重试，由 Job 控制器创建新 Pod。

横看两栏：**① 的成功目标留在 Job 上；③ 的镜像、命令和重启策略随模板进入新 Pod 的 `spec`。**

<details>
<summary>回查 S05：怎样找到这个 Job 创建的 Pod？</summary>

在同一命名空间用 `batch.kubernetes.io/controller-uid=<Job UID>` 筛选 Pod，核对 `metadata.ownerReferences` 中的 Job UID 和目标容器的 `state.running`，再用具体 Pod 名尝试 exec。重试后，列表里可能还有前一次的 Pod。

</details>

</details>

## 3. Job 控制器怎样决定下一步？

### 3.1 图三 · 为什么一开始创建两个 Pod，后来只补一个？

**同一个 Job 配置始终没变，控制器为什么先创建两个 Pod，然后等待，后来又只创建一个？**

沿用 2.2 的 BusyBox、`sleep 600` 和 `restartPolicy: Never`。为了看见并行，把成功目标和并行度都从 1 调到 2：

| `completions` | `parallelism` | `backoffLimit` |
| --- | --- | --- |
| **2**：需要两个 Pod 成功完成 | **2**：可以同时推进两个活跃 Pod | **1**：本例允许一次失败重试 |

假设 A 先成功，B 随后失败。A、B、C 是控制器根据同一份模板创建的三个不同 Pod。左栏 [1]–[4] 表示四个观察时刻，右栏给出当时的决定。

```text
     kube-apiserver                             Job controller
           |                                          |
 [1]       |--- Job: sandbox-job -------------------->| 成功 0/2，活跃 0
           |<-- POST Pod A ---------------------------| 还差 2 次成功，有 2 个并行名额
           |<-- POST Pod B ---------------------------| 创建 A 和 B
           |                                          |
 [2]       |--- Pod A: Succeeded -------------------->| 成功 1/2，活跃 1（B）
           |                                          | 还差 1 次，B 正在执行，等待
           |                                          |
 [3]       |--- Pod B: Failed ----------------------->| 成功 1/2，活跃 0，失败 1
           |                                          | 允许重试，等待退避时间
           |<-- POST Pod C ---------------------------| 只补 1 个：还差 1 次成功
           |                                          |
 [4]       |--- Pod C: Succeeded -------------------->| 成功 2/2，活跃 0
           |<-- update Job status: Complete=True -----| A 和 C 合计成功 2 次，任务完成
```

图二已经展开每次创建 Pod 后的 etcd 写入和 201 答复，这里将它们收起。创建 A、B 的请求分行画出，两个 Pod 可以同时运行。

1. **[1] 为什么创建两个？** 还差两次成功，`parallelism: 2` 允许 A、B 同时工作。
2. **[2] 为什么等？** A 已成功一次，B 仍在运行。剩余的一次成功已有一个活跃 Pod 在尝试。
3. **[3] 为什么能补，又为什么只补一个？** B 失败后，`backoffLimit: 1` 允许这次重试。成功目标还差一次，所以退避后只创建 C。
4. **[4] 为什么结束？** A 和 C 各成功一次，合计达到 `completions: 2`。

<details open>
<summary><strong>3.2 只改一个字段，图三的哪一步会变？</strong></summary>

每行都与图三的基准 **2 / 2 / 1** 单独比较，加粗的是本次改动。

| `completions` | `parallelism` | `backoffLimit` | 第一次出现差异 | 会发生什么？ |
| ---: | ---: | ---: | --- | --- |
| 2 | 2 | 1 | 基准 | [1] 创建 A、B；[3] B 失败后补 C；[4] A、C 成功，Job 完成。 |
| **1** | 2 | 1 | **[1] 创建几个** | 只创建 A。只差一次成功，第二个并行名额用不上。A 成功，Job 完成。 |
| 2 | **1** | 1 | **[1] 创建几个** | 也只创建 A，因为只有一个并行名额。A 成功后还差一次，再创建 B。 |
| 2 | 2 | **0** | **[3] 能否补 C** | [1]、[2] 与基准相同。A 成功、B 失败后，没有重试预算，Job 走向失败。 |
| **省略** | 2 | 1 | **[2] 首次成功之后** | [1] 可以同时创建 A、B。[2] A 成功后停止补充新 Pod，已运行的 B 继续。若 B 随后失败，如图[3]，此时也不会补 C。 |

**① 怎样才算成功？**

- 填写 `completions` 时，成功的 Pod 数必须达到指定目标。
- 省略 `completions` 且显式设置 `parallelism` 时，至少一个 Pod 成功即可满足成功次数要求。
- 两种情况都要等活跃 Pod 归零，且未触发失败条件，Job 才会标为 `Complete=True`。

**② 现在需要同时跑几个 Pod？**

- 填写 `completions` 时，期望活跃数取“还差的成功次数”和 `parallelism` 中较小的值。
- 省略 `completions` 时，首次成功前按显式设置的并行度启动，首次成功后停止补新 Pod，等待已有 Pod 结束。

**③ 失败后，是重启容器，还是创建新 Pod？**

- `restartPolicy` 决定 kubelet 是否在原 Pod 内重启容器，本例的 `Never` 表示不重启。
- `backoffLimit` 限制 Job 的失败重试，本例仍缺成功次数且预算允许时，由 Job 控制器创建新 Pod。

[源码 · manageJob计算期望活跃数](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/controller/job/job_controller.go#L1792)

</details>

### 3.3 Python 读回 Job 时，看哪个字段决定结束等待？

假设省略 `spec.completions`，显式设置 `parallelism: 2`、`backoffLimit: 1`，Pod 的 `restartPolicy` 是 `Never`。A 成功，B 随后失败。等 Job 控制器写入终态后，Python 按名读取 `default/sandbox-job`，返回的 Job 对象可以包含以下字段（教学节选）：

```yaml
spec:
  parallelism: 2
  backoffLimit: 1
  # completions 创建时缺省，完成后仍然缺省

status:
  succeeded: 1       # A 成功
  failed: 1          # B 失败
  # active 为 0，序列化时通常省略
  conditions:
    - type: Complete
      status: "True"
```

**Python 凭什么结束等待？** 在 `status.conditions` 中找到 `type: Complete` 且 `status: "True"`，就知道整个 Job 已成功完成。这里的 `failed: 1` 记录失败的 **Pod 数**，并不表示 Job 的终态是失败。

| 返回的 Job 中读到了什么？ | 等待 Job 终态的客户端怎样处理？ |
| --- | --- |
| 条件 `Complete=True` | 结束等待，记录 Job 成功完成。 |
| 条件 `Failed=True` | 结束等待，记录 Job 失败；查看该条件的 `reason` 和 `message` 了解原因。 |
| 两个终态条件都尚未出现为 `True` | 继续观察后续的 Job 更新。仅凭当前的成功数、失败数或缺省的 `active` 无法断定终态。 |

**回看这个返回值。** A 成功时已有 `succeeded: 1`，但 B 仍在运行。到 B 结束时，活跃数降到 0，一次失败也未超过本例的失败上限。控制器因此写出上面的完成条件。配置始终留在 `spec`，Python 要等的最终结果出现在 `status.conditions`。

<details>
<summary>源码回查 · 控制器在哪里发出创建 Pod 的请求？</summary>

按本地 Kubernetes 提交 `ce9710e5109` 静态核对。在这个普通、未暂停的 Job 示例里，先从管理 Pod 的分支找到 API 调用，再回看协调入口。

| 源码入口 | 本次交接 |
| --- | --- |
| [Job Controller.syncJob](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/controller/job/job_controller.go#L929) | 按队列里的 Job 键读取当前状态，根据所属 Pod 的情况评估进度。 |
| [Controller.manageJob](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/controller/job/job_controller.go#L1771) | 计算需要的活跃 Pod 数；需要补足时，把模板和指向 Job 的控制器引用传给 [CreatePodsWithGenerateName](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/controller/job/job_controller.go#L1951)。 |
| [GetPodFromTemplate](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/controller/controller_utils.go#L577) | 复制模板 spec，设置生成名称的前缀和 ownerReferences，构造 Pod 对象。 |
| [RealPodControl.createPods](https://github.com/kubernetes/kubernetes/blob/ce9710e510979a14cdbe27f70fd695cf5a703db7/pkg/controller/controller_utils.go#L606) | 调用 `CoreV1().Pods(namespace).Create(...)`，此处接回图二的 Pod POST。 |

按需要回查三个边界。示例的 `backoffLimit: 1` 允许第一次失败后重试，重试额度耗尽时 Job 可进入失败状态。`activeDeadlineSeconds` 限制 Job 的活动时长，到期可以结束执行。`ttlSecondsAfterFinished` 则从 Job 进入完成或失败状态后计时，由 TTL 控制器在到期后清理 Job 及其依赖对象。任务完成和对象删除有各自的时刻。

</details>

## 章末累计图 · 从 Python 提交 Job，到 Python 读到任务完成

```text
Python            kube-apiserver                kubelet              Job controller [NEW]
  |                     |                          |                           |
  |-- POST Job -------->|                          |                           |
  |                     | [etcd: save Job]         |                           |
  |<-- 201 + Job -------|                          |                           | Job 已创建
  |                     |-- Job: sandbox-job --------------------------------->| 目标成功 2 次，并行度 2
  |                     |<-- POST Pod A / POST Pod B --------------------------| 按同一模板分别创建 A、B
  |                     | [etcd: save each Pod]    |                           |
  |                     |-- 201 + Pod per request ---------------------------->| 两次创建，各自返回
  |                     |                          |                           |
  |                     | [S03] scheduler: bind    |                           |
  |                     |-- bound Pod ------------>| [S04] 通过 CRI 启动容器
  |                     |<-- Pod status -----------| [S05] 上报运行状态和终止结果
  |                     |                          |                           |
  |                     |-- A: Succeeded, B: Failed -------------------------->| 成功 1/2，允许重试
  |                     |<-- POST Pod C ---------------------------------------| 还差一次成功，补 C
  |                     | [C: same S03-S05 path]   |                           |
  |                     |-- C: Succeeded ------------------------------------->| 成功 2/2，活跃 0
  |                     |<-- update Job status --------------------------------| 控制器写入 Complete=True
  |                     | [etcd: save Job status]  |                           |
  |-- GET Job --------->|                          |                           |
  |<-- Job + status ----|                          |                           | Python 读到任务结果
```

- **看新增角色。** Job 控制器读取目标和模板，创建 Pod，根据执行结果决定是否重试，最后更新 Job 状态。
- **看压缩位置。** 图二展开过的 etcd 写入、S03 的节点绑定和 S04 的 CRI 启动各收成一行。kubelet 上报 Pod 状态的箭头说明控制器从哪里得知 A、B、C 的结果。
- **看 Python 的两个观察终点。** 要尝试 exec，沿用 S05 观察目标 Pod 的容器状态。要判断 Job 是否完成，读取 Job 的 `status.conditions`。图三的基准示例最终得到 `succeeded: 2`、`failed: 1`、`Complete=True`。
