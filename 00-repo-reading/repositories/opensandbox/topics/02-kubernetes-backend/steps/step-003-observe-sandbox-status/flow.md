# Step 003 · 阅读交流记录

### 用户

好的，那么现在看一下这里的 step03。

### 助手进度

我会从 Step 002 章首图最后三条箭头接着读，核对控制器写回了什么、Server 怎样等到更新，以及 `202` 在哪一步返回，并把这段整理成 Step 003 的本地初稿。

源码里有一个容易混淆的地方：同一个 Pod 正常就绪后，控制器在 BatchSandbox 上写的是 `Succeed`，OpenSandbox Server 对 SDK 报告的是 `Running`。我会沿用仓库的 `repo-reading-scope` 和 `repo-reading-chapter-flow`，把这两个状态放在同一个例子里，再画出多份沙箱如何共享一次观察。

### 助手回复

**Step 003 看的是状态怎样走回来。** 上一步结束时，kube-apiserver 已经接受了 Pod `<sandbox_id>-0`，但 Python SDK 发出的 `POST /sandboxes` 还在等答复。新章沿用同一张图，从 [5] 读到 [7]。[打开 Step 003 章首图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-003-observe-sandbox-status/README.md:7)

1. **[5] 谁把 Pod 的情况写回沙箱？** kubelet 上报的是 **Pod** 状态。OpenSandbox 控制器看到这个 Pod 正常就绪后，更新它所属的 **BatchSandbox**。本例中，`status.ready` 变成 `1`，`status.phase` 变成 `Succeed`，Pod IP 单独写在端点注解里。[看两个对象的字段对照](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-003-observe-sandbox-status/README.md:61)
2. **[6] Server 怎么知道是自己在等的那一份？** Server 按沙箱名称登记等待，并先读一次当前状态。同一进程里等待多份沙箱的请求，可以共享对同一命名空间下 BatchSandbox 的 List/Watch。沙箱 `b` 有更新，就唤醒等 `b` 的请求，等 `a` 的请求继续等。[看两份申请共享观察的图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-003-observe-sandbox-status/README.md:76)
3. **[7] SDK 什么时候得到答复？** 本例中，Server 把 BatchSandbox 的 `Succeed` 映射为沙箱的 `Running`，结束等待，返回 **HTTP 202、沙箱 ID 和状态**。接下来才回到 Topic 01，由 SDK 查询 execd 地址，默认等 `GET /ping` 成功后把句柄交给调用方。[看创建答复与句柄的交接](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/steps/step-003-observe-sandbox-status/README.md:90)
