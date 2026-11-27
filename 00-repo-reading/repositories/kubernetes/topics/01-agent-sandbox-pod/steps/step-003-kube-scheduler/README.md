# S03 · kube-scheduler 怎样给已有的 Pod 绑定节点？

[回看 S02 · etcd 保存 Pod 对象](../step-002-etcd-pod-object/README.md)

S02 结束时，`default/sandbox-demo` 已经保存在 etcd 中。它的配置写明了要运行 `sleep 600`，但 `spec.nodeName` 还是空的。S03 就沿着这个字段往下读：**谁发现它是空的，谁选出已有节点 `worker-a`，又是谁把节点名写回这个 Pod？**

```text
1. Pod 已经创建，为什么还要选 Node？
   ├── 1.1 回到 S02 的终点：Pod 已保存，节点名仍为空             [图 A]
   └── 1.2 看清 Pod 和 Node 的关系  [整节可折叠]
       ├── 1.2.1 为什么提交 Pod 时，可以先不指定节点？
       ├── 1.2.2 一台 Node 怎样承载多个 Pod？
       └── 1.2.3 从哪个字段看出 Pod 绑定到了哪台机器？

2. kube-scheduler 怎样发现待调度的 Pod？
   ├── 2.1 接上 S02：同一个 Pod 怎样被 scheduler 看到？         [图 B]
   └── 2.2 已经看到 Pod，为什么还要判断是否入队？

3. scheduler 怎样选节点，并让绑定生效？
   ├── 3.1 筛选候选节点：为什么选中已有的 worker-a？            [图 C]
   ├── 3.2 提交 Bind：scheduler 请 API Server 保存哪个决定？
   └── 3.3 写回 Pod：怎样知道绑定已经生效？
```

## 1. Pod 已经创建，为什么还要选 Node？

### 1.1 回到 S02 的终点：Pod 已保存，节点名仍为空

**图 A · S02 的创建请求和返回路径**

```text
                     +------------ kube-apiserver ------------+
Python client        | HTTP handler               Pod storage |        etcd
     |               +------|--------------------------|------+          |
     |--- POST + Pod ------>|                          |                 |
     |                      |--- Create(obj) --------->|                 |
     |                      |                          |--- write ------>|
     |                      |                          |<-- success -----|
     |                      |<-- created Pod ----------|                 |
     |<-- 201 + Pod JSON ---|                          |                 |
```

Python 提交的 Pod 要求运行 `sleep 600`。当 Python 收到 201 时，Pod 对象已经创建成功。沿用 S02 刚写入时的快照，`spec.nodeName` 还是空的。**这个已存在、等待绑定的 Pod 就是两章的交接点。**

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

**图 B · 从 S02 的创建结果接到调度器的观察**

图 A 中，从 HTTP handler 发出 `Create(obj)` 到它接回 `created Pod`，中间经过 Pod storage 和 etcd。图 B 把这四根箭头折叠为一行，保留 Python 的 POST 和 201，在右侧加入 scheduler。

```text
Python client              kube-apiserver                         kube-scheduler
     |                           |                                      |
     |                           |<--- List / Watch Pods ----------------|
     |--- POST + Pod ----------->|                                      |
     |                           | [图 A] Create(obj) → created Pod      |
     |                           |        sandbox-demo，nodeName 为空    |
     |<-- 201 + Pod JSON --------|                                      |
     |                           |--- Watch：新增 sandbox-demo --------->|
```

向左的 201 回答 Python 的创建请求；向右的 Watch 事件让 scheduler 看到同一个 Pod。两者都依赖对象已保存，实际接收顺序可以不同。图中 scheduler 已建立观察；如果它启动时 Pod 就已存在，也能从初始 List 中发现它。

### 2.2 已经看到 Pod，为什么还要判断是否入队？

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

## 3. scheduler 怎样选节点，并让绑定生效？

### 3.1 筛选候选节点：为什么选中已有的 worker-a？

**图 C · 从发现待调度 Pod 到绑定成功**

沿用图 B 的最后一根箭头。左侧重新展开 etcd，方便对照图 A 的首次写入和本章的绑定更新。

```text
etcd                      kube-apiserver                       kube-scheduler
  |                             |                                    |
  |                             |--- Watch：新增 sandbox-demo ------>| ① 发现待调度 Pod
  |                             |                                    |    由自己负责，nodeName 为空
  |                             |                                    |    加入调度队列
  |                             |                                    |
  |                             |                                    | ② 选择已有节点
  |                             |                                    |    按资源请求、污点容忍等条件过滤
  |                             |                                    |    给候选节点评分，选中 worker-a
  |                             |                                    |
  |                             |<-- Bind(sandbox-demo, worker-a) ----| ③ 提交绑定
  |                             |                                    |
  |<-- 更新同一个 Pod ----------| ④ 通过存储层写回绑定结果            |
  |    spec.nodeName = "worker-a"                                    |
  |--- 更新成功 --------------->|                                    |
  |                             |--- 绑定成功 ----------------------->|
```

看图 C 的第 ② 步。假设 `worker-b` 剩余可分配的内存不足以满足 Pod 的请求，而 `worker-a` 资源充足，也没有 Pod 无法容忍的 `NoSchedule` 污点。如果过滤后只剩 `worker-a`，就选择它；如果还剩多个候选节点，调度器再按评分选择。

### 3.2 提交 Bind：scheduler 请 API Server 保存哪个决定？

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

### 3.3 写回 Pod：怎样知道绑定已经生效？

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

**S03 到这里结束。** 查到 `worker-a`，说明节点分配已经生效。至于 `sleep 600` 有没有开始执行，S04 再看这台节点上的 kubelet。
