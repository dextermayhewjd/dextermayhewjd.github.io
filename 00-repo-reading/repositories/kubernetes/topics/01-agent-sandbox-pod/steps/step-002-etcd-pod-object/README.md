# S02 · etcd 保存 Pod 对象

[上一步 · kube-apiserver 接收创建请求](../step-001-kube-apiserver/README.md) · [本步交流记录](flow.md) · [六个单元的范围](../../scope.md)

## 导言 · 已经读出了 Pod，为什么还要调用 Pod storage？

S01 的处理函数已经知道 Python 想创建 `default/sandbox-demo`。但如果这个名字已经被占用，同样的 POST 应该返回冲突；如果名字可用，就应新增一条以后还能读到的记录。**读懂请求体之后，还要落实“创建”这条规则。**

| 谁接手 | 在这次请求里具体做什么 |
| --- | --- |
| kube-apiserver 的 HTTP 处理函数 | 从请求里读出 Pod，调用 `Create(Pod)`，等结果回来再答复 Python。 |
| kube-apiserver 内部的 Pod storage | 根据资源类型、命名空间和名字定位存储键，把 Pod 编码后，请求按“键尚未存在”的条件写入。 |
| etcd 数据库 | 执行这次条件写入。成功时保存记录并返回写入版本，存储层据此交回创建好的 Pod。 |

读图 1 时找到右侧的 `[+]`。图 2 展开的正是同一次 `Create(Pod)` 里面的写入和确认。

## 整体位置 · 从创建一个沙箱到可以发命令

沿同一个 `sandbox-demo` 从上往下读。箭头旁写的是这一环节交出的结果，`<-- 本章` 标出当前阅读位置。

```text
Python 提交 sandbox-demo 的 Pod 描述
  |
  v
S01  kube-apiserver 接收 POST，交给 Pod 存储接口
  |
  v
S02  存储接口把 Pod 对象写入 etcd   <-- 本章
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

S06  另一种入口：提交 Job --> Job 控制器通过 API 创建 Pod --> 接回 S03
```

在全程图中，本章停在 S02 的写入确认。下面两张图都沿返回 201 的那条分支看同一次创建。

<a id="storage-comparison"></a>

## 局部位置 · 对照同一次 POST，打开上一章收起的部分

**图 1 · S01 留下的问题：Pod storage 凭什么交回 `created Pod`？**

读右边的两根箭头。进去的是“请创建 `sandbox-demo`”，回来的是“这个 Pod 对象已经创建”。右端的 `[+]` 收起了这中间发生的事。

```text
                            +--------------- kube-apiserver ---------------+
        Python client       | HTTP handler                     Pod storage |
             |              +------|--------------------------------|------+
             |                     |                                |
 [1]         |-- POST + Pod JSON ->|                                |
 [2]         |                     |-- Create(obj) ---------------->|
             |                     |                                | [+]
 [3]         |                     |<-- created Pod ----------------|
 [4]         |<-- 201 + Pod JSON --|                                |
```

**图 2 · 展开 `[+]`：etcd 保存这条 Pod 记录，写入成功后才返回创建结果。**

左边三列保持原位。右边新增的 etcd 是保存集群资源对象的数据库。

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

**`[2a] create if absent →`**　Pod storage 根据资源类型、命名空间和名字定位记录，请求 etcd 仅在键尚未存在时写入。

**`[2b] ← OK + revision`**　etcd 确认记录已保存并交回写入版本。Pod storage 据此交回创建好的 Pod。

## 1. Pod storage 接到的是什么

沿图 1 的 `Create(obj)` 箭头看。kube-apiserver 已经把请求体解码成 `obj`，现在请 Pod storage 在 `default` 中创建它。这个 Pod 名叫 `sandbox-demo`，要求用 `busybox:1.36.1` 运行 `sleep 600`。

## 2. 已经读懂了 Pod，为什么还要经过 Pod storage？

假设两个 Python 客户端同时请求创建 `default/sandbox-demo`。两个 POST 都能读懂，但这个名字只能创建成功一次。谁来保证？

```text
HTTP handler     把请求体读成 Pod 对象，交给 Pod storage
                 |
Pod storage      ① 这个 Pod 符合创建规则吗？
                 |-- 否：返回校验错误，停在写入之前
                 `-- 是：确定存储键，请求“仅当键不存在时写入”
                     |
etcd                 ② 执行这次条件写入
                     |-- 键不存在：写入成功
                     `-- 键已存在：保留原记录，返回条件未满足
```

**谁定规则？** Pod storage 按 Kubernetes 的创建规则校验 Pod，再把“创建这个 Pod”转换为“按指定键新增记录”。

**谁保证只写成一次？** etcd 在同一次事务里判断键是否存在并执行写入。假设这个名字原本可用，两个请求都通过校验，一个客户端会收到 `201 Created`，另一个会收到 `409 AlreadyExists`。

## 3. Python 提交了什么，etcd 最后保存了什么？

以 S01 的 `sandbox-demo` 为例。etcd 保存的是经过编码的 Pod 对象，右栏展示其中五个字段在创建时的值。

```text
字段                        Python 发出 POST 时                   etcd 保存的 Pod 对象
--------------------------  ------------------------------------  --------------------
metadata.name               "sandbox-demo"                        "sandbox-demo"
metadata.namespace          路径 /api/v1/namespaces/default/pods  "default"
metadata.uid                请求体中省略                          服务端分配的 UID
spec.containers[0].command  ["sleep", "600"]                      ["sleep", "600"]
status.phase                请求体中省略                          "Pending"
```

名字和命令来自请求体，命名空间取自请求路径，UID 和初始状态由服务端补上。创建请求结束后，另一个有读取权限的客户端仍可用 GET 按命名空间和名字读到这个 Pod。

<details>
<summary>回查本地源码：写入成功的依据在哪里</summary>

依据本地 Kubernetes 提交 `1dc6ca798017266904fccdceb48f27fee5286723`。以下为静态核对，快照没有取自实际运行的集群。

| 相对 checkout 的位置 | 本章关心的动作 |
| --- | --- |
| `pkg/registry/core/pod/strategy.go:88` | PrepareForCreate 给新 Pod 设置初始 Pending 状态。 |
| `staging/src/k8s.io/apiserver/pkg/registry/generic/registry/store.go:644` | 已计算 key 的通用存储层调用 Storage.Create，传入对象与承接结果的 out。 |
| `staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go:293` | etcd 后端准备键，编码 Pod，并进行配置的存储转换。 |
| `staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go:336` | OptimisticPut 尝试创建新记录；事务未满足条件时返回键已存在，成功时使用事务 revision 填充返回对象。 |
| `staging/src/k8s.io/apiserver/pkg/registry/generic/registry/store.go:989` | 按名字处理 Get，让客户端通过资源 API 取回对象。 |

</details>

## S02 章末全图 · 从 Python 提交 Pod，到 etcd 确认写入并返回创建结果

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

**接到 S03。** `[2b]` 确认 `sandbox-demo` 已经保存；此时它的 `spec.nodeName` 仍为空。S03 接着看谁会发现这个 Pod，并为它选节点。
