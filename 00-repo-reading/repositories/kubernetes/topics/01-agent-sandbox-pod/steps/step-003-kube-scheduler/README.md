# S03 · kube-scheduler 怎样给已有的 Pod 绑定节点？

[回看 S02 · etcd 保存 Pod 对象](../step-002-etcd-pod-object/README.md)

## 导言 · Pod 已经保存，谁来决定它在哪台节点运行？

S02 结束时，Python 已经收到 `201 Created`。这时查询 `default/sandbox-demo`，能看到容器要执行 `sleep 600`，但 `spec.nodeName` 还是空的。集群已经保存了要运行的任务，接下来由谁选择承载它的节点？

S03 就跟着 `spec.nodeName` 从空值变成 `worker-a` 的过程读下去。先看 kube-scheduler 怎样发现这个 Pod，再看它怎样选出节点并向 kube-apiserver 提交 Bind，最后看这个决定怎样写回同一个 Pod。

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
S03  kube-scheduler 通过 API 看到待调度 Pod，绑定节点   <-- 本章
  |
  v
S04  对应节点的 kubelet 通过容器运行时启动容器
  |
  v
S05  kubelet 上报状态 --> API Server --> Python 通过 Watch 观察

S06  另一种入口：提交 Job --> Job 控制器通过 API 创建 Pod --> 接回 S03
```

读到 `sandbox-demo.spec.nodeName = "worker-a"`，就到了 S03 的终点：节点分配已经生效。`worker-a` 上的 kubelet 怎样发现这个 Pod、容器里的 `sleep 600` 何时真正开始执行，是 S04 接着要看的问题。

**图 A · 回看 S02：从 Python 提交 Pod，到 etcd 确认写入**

```text
                            +--------------- kube-apiserver ---------------+
        Python client       | HTTP handler                     Pod storage |              etcd
             |              +------|--------------------------------|------+                |
             |                     |                                |                       |
 [1]         |-- POST + Pod JSON ->|                                |                       |
 [2]         |                     |-- Create(obj) ---------------->|                       |
 [2a]        |                     |                                |-- create if absent -->|
 [2b]        |                     |                                |<-- OK + revision -----|
 [3]         |                     |<-- created Pod ----------------|                       |
 [4]         |<-- 201 + Pod JSON --|                                |                       |
```

在 `[2b]`，etcd 确认 `default/sandbox-demo` 已经保存；在 `[4]`，Python 收到创建成功的答复。图 B 会把 `[2]` 到 `[3]` 的存储过程收成一行，在右侧接出 scheduler，看看这个 `spec.nodeName` 仍为空的 Pod 怎样被发现。

```text
1. Pod 已经创建，为什么还要选 Node？
   ├── 1.1 Python 已经收到 201，为什么还要选节点？
   └── 1.2 看清 Pod 和 Node 的关系  [整节可折叠]
       ├── 1.2.1 为什么提交 Pod 时，可以先不指定节点？
       ├── 1.2.2 一台 Node 怎样承载多个 Pod？
       └── 1.2.3 从哪个字段看出 Pod 绑定到了哪台机器？

2. kube-scheduler 怎样发现待调度的 Pod？
   ├── 2.1 接上 S02：同一个 Pod 怎样被 scheduler 看到？         [图 B]
   └── 2.2 已经看到 Pod，为什么还要判断是否入队？  [整节可折叠]

3. scheduler 怎样选节点，并让绑定生效？
   ├── 3.1 筛选候选节点：为什么选中已有的 worker-a？            [图 C]
   ├── 3.2 提交 Bind：scheduler 请 API Server 保存哪个决定？  [整节可折叠]
   └── 3.3 写回 Pod：怎样知道绑定已经生效？  [整节可折叠]
```

## 1. Pod 已经创建，为什么还要选 Node？

### 1.1 Python 已经收到 201，为什么还要选节点？

回看章首图 A 的 `[4]`。Python 拿到的 Pod 已经写明容器要执行 `sleep 600`，但此时 `spec.nodeName` 还是空的。集群已经记住了**要运行什么**，接下来还要决定**在哪台已有的机器上运行**。这就是为什么创建成功之后，还需要调度器选节点。

<details open>
<summary><strong>1.2 看清 Pod 和 Node 的关系</strong></summary>

#### 1.2.1 为什么提交 Pod 时，可以先不指定节点？

- `sandbox-demo` 描述了要运行什么：用 `busybox:1.36.1` 镜像启动容器，执行 `sleep 600`。
- 执行这条命令需要一台提供 CPU 和内存的机器，Kubernetes 把这样的机器称为 **Node**。
- S03 要解决的问题是：**这一次，哪台已有的 Node 来承载 `sandbox-demo`？**

- 今天 `worker-a` 有足够的内存；明天再提交同样的配置时，可能只有 `worker-b` 有余量。
- Python 可以继续提交相同的镜像和命令，由 scheduler 根据当时的节点资源和 Pod 的调度要求选择机器。

#### 1.2.2 一台 Node 怎样承载多个 Pod？

**假设这一次选中了 `worker-a`：**

```text
worker-a（Node，一台物理机或虚拟机）
  ├── sandbox-demo（Pod，本例中的 Agent 沙箱）
  │   └── sandbox（容器）
  │       └── 启动命令：sleep 600（无需监听端口）
  └── another-pod（同一台机器上的另一个 Pod）
```

- 从 `worker-a` 往下看，**一台 Node 可以承载多个 Pod**。
- 从 `sandbox-demo` 往上看，**一个已绑定的 Pod 对应一台 Node**。
- 即使 Pod 里有多个容器，也会作为一个整体分配到同一台机器。

#### 1.2.3 从哪个字段看出 Pod 绑定到了哪台机器？

```text
绑定前    sandbox-demo.spec.nodeName    <空>
绑定后    sandbox-demo.spec.nodeName    "worker-a"
```

</details>

## 2. kube-scheduler 怎样发现待调度的 Pod？

### 2.1 接上 S02：同一个 Pod 怎样被 scheduler 看到？

**图 B · Pod 已经保存，scheduler 怎样发现它？**

```text
          Python              kube-apiserver                         kube-scheduler [NEW]
             |                      |                                      |
             |                      |<-- List/Watch Pods ------------------|
 [1]         |-- POST + Pod JSON -->|                                      |
 [2]-[3]     |                      | [Fig A] Pod storage <-> etcd: saved  |
 [4]         |<-- 201 + Pod JSON ---|                                      |
 [5]         |                      |-- ADDED: sandbox-demo, nodeName="" ->|
             |                      |                                      | enqueue Pod
```

左栏沿用图 A 的编号。`[Fig A]` 把 `[2]` 到 `[3]` 的创建、写入确认和返回收成一行。`[NEW]` 标出本章新增的 scheduler 泳道：它可以提前发起 List/Watch。如果启动时 Pod 已经存在，也能通过初始 List 发现它。

Pod 保存后，`[4]` 把创建结果交回 Python，新增的 `[5]` 则通过 Watch 把同一个 Pod 交给 scheduler。两个接收方收到消息的先后顺序可以不同。scheduler 确认自己负责这个尚未绑定的 Pod 后，将它入队；此时 `spec.nodeName` 仍为空。

<details open>
<summary><strong>2.2 已经看到 Pod，为什么还要判断是否入队？</strong></summary>

- 在 2.1，Pod informer 已经把 `sandbox-demo` 交给了 scheduler 的 `addPod`。
- 现在 scheduler 要判断：**这个 Pod 归我负责吗？它还需要我选节点吗？**

```text
Pod 字段               sandbox-demo 当前的值
---------------------  -----------------------
spec.schedulerName     "default-scheduler"
spec.nodeName          <空>
```

**谁填，谁读？**

- **API Server 补默认值。** S01 的 Python 请求省略了 `spec.schedulerName`。API Server 在创建 Pod 时按固定规则填入 `"default-scheduler"`，并把这个字段随 Pod 一起保存。
- **scheduler 读已有的值。** 当前调度器负责 `default-scheduler`，因此名字匹配。它再看 `spec.nodeName`，发现还没有绑定节点，于是把 `sandbox-demo` 加入待调度队列。

**代码里怎样表达这两个判断？** 下面只保留普通新建 Pod 的入队路径：

```go
if responsibleForPod(pod, sched.Profiles) && !assignedPod(pod) {
    sched.addPodToSchedulingQueue(pod)
}
```

- `responsibleForPod(...)` 对应第一个字段：**这个调度器负责 `schedulerName` 指定的名字吗？**
- `!assignedPod(pod)` 对应第二个字段：**`nodeName` 还是空的吗？** `!` 表示取反，`&&` 表示两个条件都要满足。

**到这里，变化发生在哪里？**

```text
scheduler 的队列     sandbox-demo 已入队，等待选节点
etcd 中的 Pod        spec.nodeName 仍为空
```

**接到 3.1：** scheduler 从队列里取出 `sandbox-demo` 后，才开始筛选能承载它的节点。

</details>

## 3. scheduler 怎样选节点，并让绑定生效？

### 3.1 筛选候选节点：为什么选中已有的 worker-a？

**图 C · 从发现待调度 Pod 到绑定成功**

左栏沿用跨图交接编号，右栏按 ①–④ 阅读图 C。① 接住图 B 的入队结果，② 开始展开选点。中间重新画出 etcd，方便对照图 A 的首次写入和本章的绑定更新。

```text
          kube-apiserver                   etcd                    kube-scheduler
                |                            |                            |
 [5]            |-- ADDED: sandbox-demo --------------------------------->| ① 发现待调度 Pod，加入队列
                |                            |                            |   由自己负责，nodeName 为空
                |                            |                            |   入队 ← 图 B 停在这里
                |                            |                            |
                |                            |                            | ② 从队列取出 Pod，选择节点
                |                            |                            |   按资源请求、污点容忍等条件过滤
                |                            |                            |   给候选节点评分，选中 worker-a
                |                            |                            |
 [6]            |<-- Bind(sandbox-demo, worker-a) ------------------------| ③ scheduler 提交绑定请求
                |                            |                            |
 [6a]           |-- spec.nodeName=worker-a ->|                            | ④ API Server 写回绑定结果
 [6b]           |<-- OK + revision ----------|                            |   etcd 确认写入成功
 [7]            |-- bind success ---------------------------------------->|   scheduler 收到绑定成功的答复
```

看图 C 的第 ② 步。假设 `worker-b` 剩余可分配的内存不足以满足 Pod 的请求，而 `worker-a` 资源充足，也没有 Pod 无法容忍的 `NoSchedule` 污点。如果过滤后只剩 `worker-a`，就选择它；如果还剩多个候选节点，调度器再按评分选择。

<details open>
<summary><strong>3.2 提交 Bind：scheduler 请 API Server 保存哪个决定？</strong></summary>

- 接上 3.1，scheduler 已经为 `default/sandbox-demo` 选中了 `worker-a`。
- 图 C 的第 ③ 步是 scheduler 向 kube-apiserver 提交绑定请求。把请求展开，只看两个名字就够了：

```yaml
# Binding 请求体节选
kind: Binding
metadata:
  namespace: default
  name: sandbox-demo    # 要绑定哪个 Pod？
target:
  kind: Node
  name: worker-a        # 要绑定到哪个 Node？
```

- `metadata.name` 指向 S02 已经创建的 Pod。
- `target.name` 是 scheduler 在 3.1 选出的节点。
- 合起来读就是：**“请把 `default/sandbox-demo` 分配给 `worker-a`。”** 请求已经发出，接下来要看 API Server 能否成功写回。

</details>

<details open>
<summary><strong>3.3 写回 Pod：怎样知道绑定已经生效？</strong></summary>

- kube-apiserver 收到 Bind 后，定位到已有的 `default/sandbox-demo`。
- 图 C 的第 ④ 步取出请求里的 `target.name`，填到 Pod 的 `spec.nodeName`，再通过存储层更新 etcd。
- 写入成功后，kube-apiserver 向 scheduler 返回成功。现在集群已经记住了这个 Pod 由哪台机器承载。

```text
跟踪同一个值 worker-a

3.2  Bind 请求里的 target.name      worker-a    scheduler 提出的目标
3.3  Pod 对象里的 spec.nodeName     worker-a    集群已保存的分配结果
```

**Python 从哪里查？** 还是通过 kube-apiserver 查询 S02 里的同一个 Pod。下面两行分别是 API 请求和返回对象中的目标字段：

```text
GET /api/v1/namespaces/default/pods/sandbox-demo
spec.nodeName = "worker-a"
```

</details>

**S03 到这里结束。** 查到 `worker-a`，说明节点分配已经生效。至于 `sleep 600` 有没有开始执行，S04 再看这台节点上的 kubelet。

## S03 章末全图 · 同一个 Pod 怎样从创建走到绑定成功？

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

**图中收起了什么？** S02 单独画出的 `HTTP handler` 和 `Pod storage` 在这里合为 `kube-apiserver` 一列，因此 `[2] Create(obj)` 和 `[3] created Pod` 写在列内；两次真正写入 etcd 的箭头都保留。`[4]` 和 `[5]` 分别交付给 Python 和 scheduler，两者都以首次写入成功为前提，编号不限定谁先收到。

**接到 S04。** 图最后停在 `[7]`，但下一章从 `[6b]` 已经保存的 `spec.nodeName=worker-a` 接出去：`worker-a` 上的 kubelet 怎样发现这个分给自己的 Pod？
