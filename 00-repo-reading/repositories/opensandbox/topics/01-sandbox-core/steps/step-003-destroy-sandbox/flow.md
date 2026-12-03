# Step 003 · 阅读讨论

### 用户

好的，那么我们现在来读一下这边的 destroy 吧。

### 助手进度

我会沿着 `Sandbox.destroy()` 的本地源码读这一步，先看它用哪个 ID 删除远端沙箱，再看 `finally` 里关闭的具体是什么。我会用 `repo-reading-scope` 把范围限定在这两次交接。

### 助手回复

Step 002 结束时，Python 手里有两个对象：`execution` 保存刚才那条命令的输出，`sandbox` 标识之前创建的远端环境。所以示例打印完输出，接下来调用的是 **`await sandbox.destroy()`**。这里的 `self` 就是 Step 001 返回的那个 `sandbox`。[官方示例](/home/hongshi/projects/OpenSandbox/README.md:100)

`destroy()` 的函数体只有四行，可以直接读源码：

```python
try:
    await self.kill()
finally:
    await self.close()
```

1. **`kill()` 请求删除远端沙箱。** 看这一行就能认出请求发给谁：`await self._sandbox_service.kill_sandbox(self.id)`。Step 002 用命令客户端向沙箱里的 `execd` 发命令；这里换成生命周期客户端，用 Step 001 保存的 ID 向 **OpenSandbox Server** 发送 `DELETE /sandboxes/{id}`。Server 返回 `204` 表示已受理删除，后端清理可能还在继续。[kill 源码](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:405) · [Server 删除接口](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/api/lifecycle.py:205)

2. **`close()` 清理 Python 这一侧。** 它调用 `close_transport_if_owned()`。如果 HTTP 传输对象是 SDK 自己创建并持有的，就调用 `aclose()` 关闭它。这里放在 `finally` 里，所以即使远端删除请求失败，SDK 也会先尝试本地清理，然后把删除异常传给调用方。[destroy 源码](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:439) · [本地传输清理](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/config/connection.py:224)

这里有两层 `finally`，各管一件事。**示例里的 `finally`** 保证脚本执行出错时也会调用 `destroy()`。**`destroy()` 里的 `finally`** 保证删除请求出错时也会调用 `close()`。

### 用户

好的，那么借鉴一下这里的 step001 和 step002，看一下 step003 这里到底应该怎么采取相同的架构来生成同样信息。

### 助手进度

我会用 `repo-reading-chapter-flow` 对照 Step 001、002 的实际排版，把 Step 003 的章首承接图、章中两张图和章末累计图排成一份终端预览，方便你直接审阅。

### 终端预览

````markdown
# Step 003 · 用 `destroy()` 释放远端沙箱和本地连接

## 导读 · 本章在官方 Python 示例中的位置

### 架构定位 · 调用方、Server 与远端沙箱

```text
Python program
    |
    v
Python SDK / Sandbox handle                            | Python 持有沙箱 ID 和操作接口
    |
    +-- create / destroy --> OpenSandbox Server        | 管理沙箱的生命周期
    |                            |
    |                            v
    |                        Runtime backend           | 按部署配置提供和回收运行环境
    |                            |
    |                            v
    |                       +-----------------------+
    +-- files / commands -->| execd                 |  | 在这份远端沙箱里写文件、执行命令
                            | /tmp/hello.sh         |  | 写入后的脚本留在该沙箱的文件系统
                            +-----------------------+
                              Remote sandbox
```

```text
sandbox = await Sandbox.create("alpine")       |        取得指向远端沙箱的本地句柄
await sandbox.files.write_files(...)           |        把脚本写入这份沙箱
execution = await sandbox.commands.run(...)    |        在同一份沙箱执行脚本，读回输出
await sandbox.destroy()                        | 本章 · 用完后释放沙箱
```

1. **请求删除哪份沙箱？** 跟住句柄里的 `sandbox.id`，看 OpenSandbox Server 收到什么、返回什么。
2. **Python 还有什么要关闭？** 跟住 `finally` 里的 `close()`，看 SDK 自己持有的 HTTP 传输对象。

## 1 章首 · 脚本输出已返回，谁还持有沙箱？

```text
Step       SDK line       Python SDK                        OpenSandbox Server         execd                        | 注释
001 [1]    721            |-- POST /sandboxes ------------->|                          |                            | 提交 alpine 镜像，Server 交给配置的运行后端。
           721–722        |<- 202 + id ---------------------|                          |                            | SDK 取得这份沙箱的标识。

001 [2]    736–739        |-- GET .../endpoints/{port} ---->|                          |                            | 用 ID 查询 execd 的访问地址。
           736–739        |<- Endpoint ---------------------|                          |                            | SDK 取得 execd 的访问地址。
           763            | sandbox = cls(...)              |                          |                            | SDK 已在本地构造 Sandbox 句柄。

001 [3]    781            |-- GET /ping ---------------------------------------------->|                            | 默认就绪检查到达 execd。
           781            |<- 200 OK --------------------------------------------------|                            | 沙箱已可接受本例的操作。
           796            | return sandbox                  |                          |                            | Python 拿到本地句柄。

002 [1]    F:345,490      |-- POST /files/upload ------------------------------------->|                            | 写入指定路径和脚本内容。
           F:347          |<- upload response -----------------------------------------|                            | /tmp/hello.sh 已在远端沙箱中。
002 [2]    C:236–239,179  |-- POST /command ------------------------------------------>|                            | 请求在同一沙箱执行 sh /tmp/hello.sh OpenSandbox。
002 [3]    C:188–192      |<- execution events (SSE) ----------------------------------|                            | execd 依次返回输出和执行事件。
           C:205,224      | return execution                |                          |                            | Python 从 Execution.logs.stdout 读取输出。
```

`execution` 保存刚才那条命令的结果。Python 手里的 `sandbox` 仍然指向 Step 001 创建的远端环境。官方示例打印完输出，在 `finally` 里对这个句柄调用 `await sandbox.destroy()`。 [Step 002 · 写入并执行脚本](../step-002-execute-script/README.md)

## 2 章中 · 一次 destroy() 怎样完成远端和本地的收尾？

**请求交接图**　沿用前两章的三条泳道。从 [1] 看谁接收删除请求，从 [2] 看清理动作在哪一侧执行。S 指 `sandbox.py`，A 指 `sandboxes_adapter.py`，T 指 `config/connection.py`。

```text
Step  SDK line  Python SDK                        OpenSandbox Server         execd                        | 注释
[1]   S:418     |-- DELETE /sandboxes/{id} ------>|                          |                            | 用创建时保存的 ID 请求删除沙箱。
      A:761     |<- 204 No Content ---------------|                          |                            | Server 已受理删除，后端可能仍在清理。
[2]   S:452     | close()                         |                          |                            | SDK 在本地清理自己持有的传输资源。
```

**SDK 函数调用图**　用相同的 [1]、[2] 打开 `destroy()`。图中缩进表示进入被调用的方法，只保留本章追踪的调用。

```text
    Sandbox.destroy()                                                | S:439  此处的 self 是 Step 001 返回的句柄
      try:                                                           |
[1]     await self.kill()                                            | S:450  请求删除远端沙箱
          await self._sandbox_service.kill_sandbox(self.id)          | S:418  生命周期客户端用 ID 发送删除请求
      finally:                                                       |
[2]     await self.close()                                           | S:452  删除请求成功或失败都会进入这里
          await self._connection_config.close_transport_if_owned()   | S:432  检查本地 HTTP 传输对象的归属
            await self.transport.aclose()                            | T:229  仅在 SDK 持有该对象时执行
```

### 2.1 展开 [1] · kill() 用哪个 ID 请求删除，204 确认了什么？

```python
await self._sandbox_service.kill_sandbox(self.id)
```

这里的 `self` 是 Step 001 返回的 `sandbox`，`self.id` 是创建响应中的 ID。Step 002 通过 `sandbox.commands` 把命令交给沙箱里的 execd。现在句柄通过生命周期客户端 `_sandbox_service`，把同一沙箱的 ID 放进发往 Server 的 `DELETE /sandboxes/{id}`。

Server 返回 `204 No Content`，说明删除请求已受理。此时运行后端仍可能在清理资源。

### 2.2 展开 [2] · close() 关闭谁的连接，为什么放在 finally 里？

```python
if self.transport is None or not self._owns_transport:
    return
```

这是 `close_transport_if_owned()` 里的判断。SDK 自己创建并持有 HTTP 传输对象时，才调用它的 `aclose()`。调用方传入的传输对象仍由调用方管理。

两个 `finally` 各自保护一次收尾。示例里的 `finally` 保证执行脚本或打印输出出错时仍会调用 `destroy()`。函数里的 `finally` 保证删除请求失败时仍会尝试 `close()`，随后删除异常传回调用方。正常路径下，`await sandbox.destroy()` 最终返回 `None`。

<details>
<summary>源码对照 · OpenSandbox c86fd198</summary>

- [官方示例 · 打印输出和 finally](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/README.md#L100-L107)
- [SDK · kill、close、destroy](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/sandbox.py#L405-L452)
- [生命周期客户端 · 提交删除请求](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/adapters/sandboxes_adapter.py#L751-L768) · [Server · 204 的含义](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/api/lifecycle.py#L205-L237)
- [连接配置 · 关闭自己持有的传输对象](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/config/connection.py#L224-L232)

</details>

## 3 章末 · 同一份沙箱从创建、使用到释放

```text
Step       SDK line       Python SDK                        OpenSandbox Server         execd                        | 注释
001 [1]    721            |-- POST /sandboxes ------------->|                          |                            | 提交 alpine 镜像，Server 交给配置的运行后端。
           721–722        |<- 202 + id ---------------------|                          |                            | SDK 取得这份沙箱的标识。

001 [2]    736–739        |-- GET .../endpoints/{port} ---->|                          |                            | 用 ID 查询 execd 的访问地址。
           736–739        |<- Endpoint ---------------------|                          |                            | SDK 取得 execd 的访问地址。
           763            | sandbox = cls(...)              |                          |                            | SDK 已在本地构造 Sandbox 句柄。

001 [3]    781            |-- GET /ping ---------------------------------------------->|                            | 默认就绪检查到达 execd。
           781            |<- 200 OK --------------------------------------------------|                            | 沙箱已可接受本例的操作。
           796            | return sandbox                  |                          |                            | Python 拿到本地句柄。

002 [1]    F:345,490      |-- POST /files/upload ------------------------------------->|                            | 写入指定路径和脚本内容。
           F:347          |<- upload response -----------------------------------------|                            | /tmp/hello.sh 已在远端沙箱中。
002 [2]    C:236–239,179  |-- POST /command ------------------------------------------>|                            | 请求在同一沙箱执行 sh /tmp/hello.sh OpenSandbox。
002 [3]    C:188–192      |<- execution events (SSE) ----------------------------------|                            | execd 依次返回输出和执行事件。
           C:205,224      | return execution                |                          |                            | Python 从 Execution.logs.stdout 读取输出。

003 [1]    S:418          |-- DELETE /sandboxes/{id} ------>|                          |                            | 用创建时保存的 ID 请求删除沙箱。
           A:761          |<- 204 No Content ---------------|                          |                            | Server 已受理删除，后端可能仍在清理。
003 [2]    S:452          | close()                         |                          |                            | SDK 在本地清理自己持有的传输资源。
```

Step 001 交回可用句柄，Step 002 用它写文件、运行脚本并取回输出，Step 003 用它请求删除远端环境并清理本地连接。回看 Harbor 时，这三段分别接到 H03 的环境创建、H04 的命令执行和 H05 的环境收尾。 [系列首页](../../../../README.md) · [跨项目对照](../../../../Old%20Policy/README.md)
````

### 助手回复

建议 Step 003 沿用前两章的读法：**章首接住上一章的完整图，章中用两张图对照同一组编号，章末把新增动作接回全程图。** 本章用两个编号就够了，因为 `destroy()` 组织的动作只有 `kill()` 和 `close()`。

完整候选稿已在终端打印，本轮是 README 预览。章节排布如下：

```text
导读    本章在官方示例中的位置：await sandbox.destroy()
1 章首  脚本输出已返回，谁还持有沙箱？
2 章中  一次 destroy() 怎样完成远端和本地的收尾？
        请求交接图 + SDK 函数调用图，共用 [1]、[2]
  2.1   [1] kill() 用哪个 ID 请求删除，204 确认了什么？
  2.2   [2] close() 关闭谁的连接，为什么放在 finally 里？
3 章末  同一份沙箱从创建、使用到释放
```

**章首**直接复用 Step 002 的章末图，一直画到 `return execution`。图下点明交接：刚才读输出用的是 `execution`，现在请求释放环境用的是 Step 001 留下的 `sandbox`。这样读者知道为什么下一行写的是 `await sandbox.destroy()`。

**章中的第一张图看请求发给谁。** 沿用三条泳道，你能直接对照上一章：执行脚本时箭头到达 `execd`，删除沙箱时箭头到达 OpenSandbox Server。`close()` 只占 Python SDK 泳道中的一行。

```text
Step  SDK line  Python SDK                        OpenSandbox Server         execd                        | 注释
[1]   S:418     |-- DELETE /sandboxes/{id} ------>|                          |                            | 用创建时保存的 ID 请求删除沙箱。
      A:761     |<- 204 No Content ---------------|                          |                            | Server 已受理删除，后端可能仍在清理。
[2]   S:452     | close()                         |                          |                            | SDK 在本地清理自己持有的传输资源。
```

**章中的第二张图看哪一行代码完成同一件事。** 两图左边的 [1]、[2] 分别对应下面的 2.1、2.2。S、A、T 分别指 `sandbox.py`、`sandboxes_adapter.py`、`config/connection.py`。

```text
    Sandbox.destroy()                                                | S:439  此处的 self 是 Step 001 返回的句柄
      try:                                                           |
[1]     await self.kill()                                            | S:450  请求删除远端沙箱
          await self._sandbox_service.kill_sandbox(self.id)          | S:418  生命周期客户端用 ID 发送删除请求
      finally:                                                       |
[2]     await self.close()                                           | S:452  删除请求成功或失败都会进入这里
          await self._connection_config.close_transport_if_owned()   | S:432  检查本地 HTTP 传输对象的归属
            await self.transport.aclose()                            | T:229  仅在 SDK 持有该对象时执行
```

2.1 重点读 `self._sandbox_service.kill_sandbox(self.id)`：同一个句柄换用生命周期客户端，以创建时的 ID 定位沙箱。2.2 重点读 `close_transport_if_owned()`：SDK 只关闭自己持有的 HTTP 传输对象。两层 `finally` 的区别放在这一节末尾，用两句话就能讲清楚。

**章末**在 Step 002 的完整累计图末尾追加 `003 [1] DELETE → 204` 和 `003 [2] close()`。这样从第一行的 `202 + id` 读到最后的 `DELETE /sandboxes/{id}`，能看见创建时拿到的 ID 最终用在了哪里。

### 用户

好的，那么按照你的这个方案进行重构。

### 助手进度

我会把上一轮确认的预览稿写入 Step 003 的本地 README，再核对章首是否完整承接 Step 002，以及章中两张图的编号是否与 2.1、2.2 对应。

### 助手回复

已按确认的预览稿重构 [OpenSandbox Step 003 的本地 README](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-003-destroy-sandbox/README.md)。

章首完整接住 Step 002 的章末图。读到 `return execution` 后，下一步跟随的对象是创建时留下的 `sandbox` 句柄。

[章中两张图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-003-destroy-sandbox/README.md:60) 共用编号。`[1]` 对应 2.1，跟踪 `kill()` 如何用沙箱 ID 请求远端删除，以及 `204` 确认了什么。`[2]` 对应 2.2，跟踪 `close()` 关闭哪一侧的连接，以及为什么放在 `finally` 里。

章末把这两个动作接回完整生命周期图。已核对章首图与 Step 002 章末图一致，两张章中图的编号与正文逐项对应。

### 用户

好的，也就是说这里是在删除对应的 ID，然后后面的 close 是切断了和对应 sandbox 的连接。

### 助手进度

我会对照 `kill()` 和 `close()` 各自操作的对象，把这两个词说准确一些，并记到 Step 003 的 `flow.md`。

### 助手回复

顺序对。把两个动作的对象说得更准确一点：

1. **`kill()` 用 ID 指定要删除的远端沙箱。** SDK 把 `sandbox.id` 放进 `DELETE /sandboxes/{id}`。ID 用来定位，删除目标是那份沙箱。Server 返回 `204` 表示已受理删除。
2. **`close()` 清理 Python 客户端这一侧的连接资源。** 具体来说，SDK 会关闭它自己创建并持有的 HTTP 传输对象。如果这个对象是调用方传入的，就由调用方负责关闭。

所以你的理解可以写成一句话：**先按 ID 请求删除远端沙箱，再收起 SDK 自己用来通信的本地资源。**

### 用户

同时，这里的 Q 可能更多是指向客户端声明周期的请求，即客户端使用 ID 发送的请求。然后，当前的客户端获取了这部分信息后，Open Sandbox 的服务器这一端就不再需要处理这里的内容了。它可以通过那个句柄，如果是 K8s 的话，就向 K8s 发出对应的一系列信息。在当前这种情况下，K8s 就可以执行标准的 K8s 生态下的清理请求，做到基于 K8s 原生的服务，包括处理清理对应的文档、extra 等。否则，如果单单依靠这里的内容，即单单依靠当前的 kill 和 close，或者单单依靠 K8s 原生的 Cube API Server，那么 Cube API Server 会被打爆。但是如果是在疯狂调用 poll 的对应节点，那么主流量不经过原生的 K8s，那么 K8s 本身就不会出现这样的问题，对吧？并且同时，主机发送端也不再需要直接连接。

### 助手进度

我会把你说的“反复调用”分成执行命令和轮询状态两种情况，再对照 OpenSandbox 的 Kubernetes 后端源码，看删除请求和这两类流量各自经过哪里。

### 助手回复

如果你说的 Q 是 `kill()`，前半段可以这样理解：**Python 客户端用 ID 向 OpenSandbox Server 发出沙箱生命周期请求。至于 kube-apiserver 会承受多少压力，要看你反复调用的是哪一个接口。**

以本章讨论的 Kubernetes **BatchSandbox** 后端为例，同一份沙箱有三条不同的请求路径：

```text
执行命令    Python SDK → execd 端点                          | POST /command，沿同一响应流读输出
查询状态    Python SDK → OpenSandbox Server → 缓存或 K8s API  | GET /sandboxes/{id}
删除沙箱    Python SDK → OpenSandbox Server → K8s API         | 按 ID 找到 BatchSandbox，提交删除
```

**删除时，Server 确实要做事。** Python 的 `sandbox` 句柄留在 Python 进程里，Server 收到的是 URL 里的 ID。Server 用自己的 Kubernetes 客户端找到对应的 BatchSandbox，提交删除，还会尝试清理为这份沙箱自动创建的 PVC。Python 收到 `204` 后，可以执行本地的 `close()`；集群里的控制器按资源的删除规则继续收尾。至于沙箱中的文件，临时文件随其所在的临时存储回收，挂载卷里的数据则取决于卷的生命周期。[工作负载删除](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:928) · [服务端清理 PVC](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/kubernetes_service.py:1413)

**你说的“主流量绕开 kube-apiserver”，对 Step 002 的命令和文件流量成立。** 在本章的直连路径里，SDK 拿到端点后向 `execd` 发命令，读输出也沿用这次请求的响应流。即使一条命令输出一千行，也不会因此向 kube-apiserver 查询一千次。调用方无需直连 Kubernetes，但仍需能访问 OpenSandbox Server 和返回的执行端点。[命令请求与响应流](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/adapters/command_adapter.py:179)

**如果你说的 poll 是反复查询沙箱状态，结论就不同。** 每次查询都到 OpenSandbox Server。这个后端优先读已经同步的 informer 缓存，能取到对象就直接返回，否则才向 kube-apiserver 发 GET。因此，缓存可以减轻读取压力；大量创建、删除和未命中的状态查询仍会给控制面带来负载。单凭这条架构，不能判断 kube-apiserver 一定会过载或一定扛得住。[状态查询的缓存与回源逻辑](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/client.py:209)

### 用户

好的，那么我们现在是读完了我们需要读的 Open Sandbox 的内容，对吗？

### 助手进度

我会对照 OpenSandbox 首页约定的阅读范围和当前进度，确认这三个步骤是否已经走完。

### 助手回复

对，**按我们最初约定的范围，OpenSandbox 的三个步骤已经读完了。** 我们沿着同一份沙箱走完了它的生命周期：

1. **Step 001 · 创建。** SDK 向 Server 申请沙箱，取得 ID，查询 `execd` 端点，通过就绪检查后把 `sandbox` 句柄交给 Python。
2. **Step 002 · 使用。** Python 通过句柄写入脚本、执行命令，SDK 把响应流中的事件收进 `Execution`，调用方从中读取输出。
3. **Step 003 · 释放。** `destroy()` 先按 ID 请求删除远端沙箱，再清理 SDK 自己持有的本地连接资源。

这也回答了当初从 Harbor 出发的问题：**Harbor 通过同一个句柄使用环境，OpenSandbox Server 管理环境的生命周期，沙箱里的 `execd` 负责文件和命令。** 后续如果要追 Kubernetes 如何创建 Pod、如何暴露执行端点，就进入跨项目对照。本轮独立阅读可以在这里收尾，进度已更新。[阅读进度](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/harbor/README.md:75)

### 用户

好的，那么我记得我们当时还是需要看一下对应的 Kubernetes 的相应内容。我记得 Howard 好像没有单独对接 Kubernetes 或者说 Agent Sandbox，对吗？
然后我记得我们当时是说 agent sandbox 或者说 Kubernetes 的部分，还有需要看的东西。？

### 助手进度

我会用 `repo-reading-order` 核对当时留下的阅读路线，再查 Harbor 的环境实现和 OpenSandbox 的 Kubernetes 后端，分清这条链上谁对接谁、还有哪一段值得读。

### 助手回复

对，你记得还有一段要看：**OpenSandbox 的创建、使用、释放已经读完；当时还留下了“这份沙箱怎样在 Kubernetes 上变成一个可访问的 Pod”这个问题。**

**Harbor 是否直接对接 Kubernetes，取决于选了哪个环境。** 我们读的 H03–H05 选的是 `OpenSandboxEnvironment`，Harbor 调 OpenSandbox SDK，由 OpenSandbox Server 对接 Kubernetes。Harbor 同一版本里也有 GKE、ACK 环境实现，可以直接调用 Kubernetes API 创建 Pod。至于你提到的 Kubernetes SIGs **Agent Sandbox**，在我们核对的 Harbor 版本 `500af913` 里，没有发现单独注册的同名环境适配器。[Harbor 环境注册表](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/factory.py) · [GKE 创建 Pod](https://github.com/harbor-framework/harbor/blob/500af91374dcc43b59fac54cf90295646617b14d/src/harbor/environments/gke.py#L989)

**Agent Sandbox 在这张图里是一个可选分支。** OpenSandbox 的 Kubernetes 后端可以选 `batchsandbox` 或 `agent-sandbox`。我们原定的跨项目案例选了前者，所以接下来的调用链是这样的。[Provider 注册表](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/provider_factory.py:29)

```text
Harbor → OpenSandbox SDK → OpenSandbox Server
                                 |
                                 v
                         BatchSandboxProvider
                                 |
                                 v
                  kube-apiserver 接收 BatchSandbox 对象
                                 |
                                 v
                  BatchSandbox 控制器按模板创建 Pod
```

原计划留了三个具体问题：

1. **O01 · 谁创建 Pod？** H03 的创建请求到了 Server 之后，谁提交 `BatchSandbox`，哪个控制器再按模板创建 Pod？从 Pod 出现的那一刻，就接回你读过的 Kubernetes 调度和 kubelet 启动流程。
2. **O02 · SDK 怎么找到 `execd`？** 你已经知道 SDK 用 ID 和端口查询 endpoint。这里补上 Server 这一侧：在直连案例中，它从哪里取得 Pod IP，怎样交回可访问的地址？
3. **O03 · 大量 Trial 会把流量打到哪里？** 把创建、查状态、运行命令和删除分开，判断哪些请求到 OpenSandbox Server、哪些到 kube-apiserver、哪些到 `execd`。这就是你上一轮追问的问题。[原定跨项目路线](</home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/Old Policy/README.md>)

**我建议下一步先读 O01，聚焦“谁把一份 BatchSandbox 变成了 Pod”。** 这个入口正好填上 Harbor 和你已有的 Kubernetes 知识之间的空白。独立的 Agent Sandbox 专题也有自己的接续位置：上次停在 `SandboxReconciler.updateStatus` 如何把 Ready 状态写回，后面才是预热池、Claim 领取、访问与隔离。[O01 阅读入口](</home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/Old Policy/topics/01-sandbox-lifecycle/steps/step-001-create-workload/README.md>) · [Agent Sandbox 的已有进度](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/agent-sandbox/README.md:80)

### 用户

不应该看 Kubernetes 原生的部分吗？

### 助手进度

我会回看 Kubernetes 自己的阅读入口和原定范围，确认哪些问题适合直接读原生源码，以及它们和刚才推荐的 O01 是什么关系。

### 助手回复

对，应该先回到 **Kubernetes 原生部分**。我上一条把 OpenSandbox 的跨项目案例 O01 提到了前面。O01 解释的是 OpenSandbox 自定义的 `BatchSandbox` 控制器；你现在追问的是 Kubernetes 自己提供了什么。

原定的 Kubernetes 主线是 S01–S05 跟一个 Pod 从创建走到状态上报，S06 再用原生 Job 看控制器怎样按模板创建 Pod。结合你之前一直追问的“容器已经启动，执行端点的地址从哪里来”，**我建议从 S05 已经见过的 `Pod.status` 接下去，这次只看其中的 `podIP`。** 这是针对当前问题选的切入点，原规划列到 S06。[原定六步范围](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/kubernetes/topics/01-agent-sandbox-pod/scope.md:5)

```text
容器运行时报告 Pod sandbox 的网络状态
    → kubelet 从中取出 IP 地址
    → kubelet 把地址写入 Pod.status.podIP / podIPs
    → 客户端通过 kube-apiserver 读到 Pod IP
```

**原生源码先读到 Pod IP 出现在对象里，就可以停。** 入口是 kubelet 的 `determinePodSandboxIPs()`，随后看它怎样填入 API 的 Pod 状态。再接回直连案例时就很清楚了：Kubernetes 提供 Pod IP，`execd` 监听自己的端口，OpenSandbox 用这两项给 SDK 构造执行地址。这样下一段可以直接读 Kubernetes 仓库，Agent Sandbox 留到讨论预热池和领取机制时再接。[kubelet 读取 sandbox IP](/home/hongshi/projects/kubernetes/pkg/kubelet/kuberuntime/kuberuntime_sandbox.go:295) · [写入 Pod 状态](/home/hongshi/projects/kubernetes/pkg/kubelet/kubelet_pods.go:2162)

### 用户

所以你的意思是什么呢？我还是不太清楚。因为在我的视角里，我们需要做的内容有以下几项：首先，我们需要了解当前的 Kubernetes 部分存在一个绕不过去的问题，即它永远会访问当前的 Kube API Server。那么，社区的办法到底是怎么做的，来避免这个 Kube API Server 被打爆的呢？因为大多数情况下，是通过 Kube API Server 来获取对应的 IP 等信息，这一点我是可以理解的。那么，如果它需要创建的杀伤（沙箱）部分，依旧通过传统的 Kube API Server，那 Kube API Server 在分配或者创建的过程当中，依旧会被打爆，对吗？还是说，我们目前只需要看一下当前的 OpenSandbox，按照这样一套流程去申请杀伤的过程中，我们需要如何把之前的内容直接接上去？

### 助手进度

我会按“同时申请很多份沙箱”来核对这个问题，分别看哪些请求一定到 kube-apiserver、哪些可以复用，以及请求超过处理能力时 Kubernetes 会怎么做。

### 助手回复

**你要弄清的是：如果一批任务同时申请沙箱，创建请求都要经过 kube-apiserver，系统怎么承受这个峰值？** 我上一条建议追 `podIP`，偏离了这个问题。这里应该先看 Kubernetes 原生的流量控制，再用 OpenSandbox 的申请流程对照。

先比较两个场景。**一份已经就绪的沙箱执行 1,000 条命令**，沿我们读过的直连路径，命令都发给 `execd`。**同时冷创建 1,000 份沙箱**，假设每份需要一个新 Pod，那 1,000 个 Pod 的创建都要经过 kube-apiserver，后续还有调度绑定和状态更新。你的判断对在这里：创建压力真实存在。但是否过载，取决于这些请求到达的速率和控制面当时的处理能力。[OpenSandbox 并发请求路径](</home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/Old Policy/topics/01-sandbox-lifecycle/steps/step-003-control-plane-load/README.md>)

社区在三个不同位置处理这件事：

| 压力来自哪里 | 怎么处理 | 实际改变了什么 |
| --- | --- | --- |
| 很多任务同时冷创建 | 提交方限制同时在途的创建数。需要低延迟领取时，沙箱系统还可以提前建池 | 限并发把创建摊开。预热把部分建 Pod 的工作移到任务到达前，领取和补池仍可能访问 API。 |
| 请求已经涌入 kube-apiserver | Kubernetes 原生的 **API Priority and Fairness（APF）** 按请求类别分配并发额度，超出额度时按策略排队或返回 `429` | 避免一类流量挤占所有处理能力。客户端要限制并发、退避重试；排队本身不会提高创建吞吐量。[Kubernetes 官方流量控制说明](https://kubernetes.io/docs/concepts/cluster-administration/flow-control/) |
| 很多任务反复查状态或 IP | 共享 List/Watch 维护本地缓存。OpenSandbox Server 可用一次持续订阅服务多个读取者，缓存未命中时再向 API 查询 | 减少重复的 GET。创建新 Pod 所需的写入仍然存在。[OpenSandbox 缓存与回源](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/client.py:209) |

**下一步最合适的入口，其实已经在 Kubernetes S01 里了：打开「高并发时回查 HTTP 429」，跟一条创建请求，看它何时获准执行、何时排队、何时收到 429。** 再回到 OpenSandbox，把一次 `Sandbox.create()` 展开为工作负载创建、Pod 创建和就绪等待，分别标出写入与可缓存的读取。这样就能把原生机制和真实沙箱负载接起来。[Kubernetes S01 · 高并发时回查 HTTP 429](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/kubernetes/topics/01-agent-sandbox-pod/steps/step-001-kube-apiserver/README.md:73)

### 用户

我希望你查看的是 Open Sandbox 的做法，他们是如何接上这边的 Kubernetes 的。
要么是我们需要看一下 agent sandbox 是怎么做的。
或者 OpenCentralBox 它是否有一些原生的方法来避免 K8S 被打爆？

### 助手进度

我会直接查 OpenSandbox 的 Kubernetes 后端，沿一次 `Sandbox.create()` 找到它提交的资源，再核对冷创建、预热池和状态查询各自用了哪些减压机制。

### 助手回复

**有。OpenSandbox 自己就实现了保护 Kubernetes 控制面的机制。** 我前一轮把重点放到了 Kubernetes 的 APF。按你现在的问题，更合适的是直接读 OpenSandbox 怎样向 Kubernetes 提交沙箱，以及它在哪一步限制请求速度。

以我们一直跟的 **BatchSandbox 后端**为例，一次冷创建会有两次关键写入，而且发起者不同：

```text
Harbor / Python SDK
  └─ POST /sandboxes → OpenSandbox Server
                         └─ BatchSandboxProvider → kube-apiserver   | ① 创建 BatchSandbox 对象

OpenSandbox 的 BatchSandbox 控制器观察到这个对象
  └─ 按模板创建 Pod → kube-apiserver                                 | ② 创建实际运行沙箱的 Pod
```

**所以你担心的创建压力确实存在。OpenSandbox 在这两个发起者上分别做了控制。** 我核对的是本地源码版本 `c86fd198`：

| 在哪里 | OpenSandbox 的具体做法 |
| --- | --- |
| **① Server 提交 BatchSandbox** | Kubernetes 客户端有独立的读、写令牌桶。配置了 `write_qps` 后，每次创建先等一个令牌，再向 kube-apiserver 发请求；`write_burst` 决定允许多大的短时突发。**这个版本的 `read_qps` 和 `write_qps` 默认都是 0，即 Server 侧这两个限速器默认关闭。** [创建前取令牌](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/client.py:195) · [配置默认值](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/config.py:766) |
| **② 控制器创建 Pod、协调资源** | 控制器使用自己的 Kubernetes 客户端。启动参数默认设为 `kube-client-qps=100`、`kube-client-burst=200`，并限制同时处理的协调任务数。这些数值约束的是该客户端的 API 请求，不能换算成“每秒创建 100 个沙箱”。[控制器参数](/home/hongshi/projects/OpenSandbox/kubernetes/cmd/controller/main.go:217) · [协调并发限制](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:856) |

此外，OpenSandbox 对**等就绪**和**领取环境**各有一项针对性的做法：

- **等就绪时共享观察。** 同一 Server 内，同类资源、同一命名空间可以共用一个 List/Watch informer。多个沙箱等待各自的状态变化时复用这份订阅；读取命中已同步的缓存就直接返回。这样减少的是反复查状态产生的 GET。[共享订阅](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/client.py:180) · [缓存读取](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/client.py:209)
- **可选的预热池。** 创建请求带 `extensions.poolRef` 时，OpenSandbox 仍会向 Kubernetes 提交一个带 `poolRef` 的 BatchSandbox。池中有可分配的 Pod 时，就能领取已经准备好的 Pod，把现场建 Pod 的工作移到预热和补池阶段。所以预热能削减冷创建峰值，领取本身仍有 API 写入。[池模式创建路径](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:670)

**下一步建议留在 OpenSandbox，先跟一次冷创建。** 从 `BatchSandboxProvider.create_workload()` 读到 `K8sClient.create_custom_object()`，看清“谁写第一个对象、写之前有没有限速”，再接控制器创建 Pod 的第二次写入。这样正好把已经读过的 `Sandbox.create()` 接到 Kubernetes。等问题变成“多个任务怎样从预热池领取环境”，再对照 Agent Sandbox 的 WarmPool 和 Claim。[本次最直接的源码入口](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:375)

### 用户

好的，那么根据你这样子的阅读点，请给出一条具体的执行路径吧。

### 助手进度

我会沿一次不使用预热池的创建请求，把 Server 提交 `BatchSandbox`、控制器创建 Pod、状态回到 SDK 这三段接起来，并在路径上标出限速和共享观察发生的位置。

### 助手回复

我们就沿**一次冷创建**读到底。固定场景为 Harbor 申请一份沙箱，OpenSandbox Server 使用 Kubernetes 的 `BatchSandboxProvider`，请求没有 `poolRef`，需要新建一个 Pod。入口是你已经读过的 `Sandbox.create()`，出口是 SDK 拿回可执行命令的句柄。

```text
[1] Harbor / Python SDK      POST /sandboxes
                                 ↓
[2] OpenSandbox Server       create_workload() → kube-apiserver：创建 BatchSandbox
                                 ↓ 控制器观察到新对象
[3] BatchSandbox 控制器      Reconcile() → kube-apiserver：按模板创建 Pod
                                 ↓ 接回 Kubernetes S03–S05
[4] scheduler / kubelet      绑定节点 → 启动容器 → 上报 Pod.status
                                 ↓ 控制器观察到 Pod 状态变化
[5] BatchSandbox 控制器      写回工作负载状态和端点注解
    OpenSandbox Server       观察到满足返回条件 → 向 SDK 返回 202 + sandbox_id
                                 ↓ 接回 OpenSandbox Step 001
[6] Python SDK               用 ID 查询 execd 端点 → GET /ping → 返回 sandbox 句柄
```

**源码集中读 [2]、[3]、[5]。** 这三处正好回答你关心的“申请很多沙箱时，OpenSandbox 怎么控制对 Kubernetes 的访问”。

1. **[2] 第一笔写入是谁发的？** 从 `KubernetesSandboxService.create_sandbox()` 跟进 `BatchSandboxProvider.create_workload()`。它把镜像、启动命令和资源要求放进 Pod 模板，设置 `replicas: 1`，然后调用 `K8sClient.create_custom_object()`。就在发送前看 `self._write_limiter.acquire()`：配置了 `write_qps` 才等令牌，该版本默认值为 0。这一段读到 **API Server 里已经有了 BatchSandbox 对象**就停。[Server 调用 provider](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/kubernetes_service.py:1166) · [构造工作负载](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:551) · [提交前取令牌](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/client.py:195)
2. **[3] 第二笔写入是谁发的？** 换到集群里运行的 OpenSandbox 控制器。它观察到这个对象，进入 `BatchSandboxReconciler.Reconcile() → scaleBatchSandbox() → r.Create(ctx, pod)`。这里才创建实际的 Pod。控制器使用自己的 Kubernetes 客户端，有自己的 QPS、burst 和协调并发设置。读到 **Pod 已提交，可以交给 scheduler** 就接回已有的 S03–S05。[控制器创建 Pod](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:786) · [控制器客户端限速](/home/hongshi/projects/OpenSandbox/kubernetes/cmd/controller/main.go:217)
3. **[5] 等待期间会不会每份沙箱都反复查 API？** Server 提交工作负载后就在 `_wait_for_sandbox_ready()` 等待，这和控制器创建、启动 Pod 是并行发生的。控制器把观察结果写回 BatchSandbox，Server 可以通过共享 informer 收到变化，缓存不可用或未命中时才回源读取。读到 **Server 返回创建响应**就接回熟悉的端点查询和 `/ping`。这里减少的是重复读取；前面两笔对象创建仍然存在。[控制器写回状态](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_status.go:618) · [Server 订阅工作负载](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/kubernetes_service.py:465) · [返回创建响应](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/kubernetes_service.py:1259)

**第一处就打开 `BatchSandboxProvider.create_workload()`。** 先跟住它交给 Kubernetes 的那个对象。等这条冷创建路径走通，再回到同一个函数看带 `poolRef` 的分支，就能具体比较：领取预热 Pod 时，哪一笔写入仍要发生，哪一笔现场创建可以省下来。[冷创建与预热池的分支入口](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:375)

### 用户

好的，我觉得这里没有问题。但是我们之前都是根据某些特定的 repo 去读的，那么当前的情况下，你打算阅读的这样一个顺序，我们应该放在哪呢？我们应该集成在 Hubber 里面做，还是集成在 OpenSandbox 里面做，还是放在 Cubitance 里面做呢？这件事情呢？

### 助手进度

我会对照三个仓库现有的主题目录，按这次实际要读的源码归属，给出一个具体的放置位置。

### 助手回复

**放在 OpenSandbox 下面，作为第二个 topic。** 建议目录是 `00-repo-reading/repositories/opensandbox/topics/02-kubernetes-backend/`，标题叫 **「OpenSandbox 如何在 Kubernetes 上创建沙箱」**。

按我们一直采用的“跟着具体 repo 读”的原则，归属很清楚：把请求转成 `BatchSandbox` 的 Python provider、按模板创建 Pod 的 Go 控制器，以及刚才讨论的限速和共享观察，都在 **OpenSandbox 仓库**里。尤其容易混淆的是那个 Go 控制器：它运行在 Kubernetes 集群里，源码由 OpenSandbox 提供。[Python provider](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/k8s/batchsandbox_provider.py:375) · [Go 控制器](/home/hongshi/projects/OpenSandbox/kubernetes/internal/controller/batchsandbox_controller.go:108)

两个 topic 的衔接可以这样摆：

```text
opensandbox/topics/
├── 01-sandbox-core/          已读：调用方怎样创建、使用、释放一份沙箱
└── 02-kubernetes-backend/    建议：打开 Step 001 的 POST /sandboxes，跟进 Server 内部
    └── README.md             放本主题的全程图和阅读顺序
```

新主题首页沿用刚确认的三个阅读点：**① Server 如何提交 BatchSandbox、在哪里限速 → ② 控制器如何创建 Pod、怎样控制并发 → ③ Server 怎样共享观察、把创建结果交回 SDK。** 第一章就从 ① 开始。冷创建读通后，再在这个主题里对照预热池的领取路径。

**Harbor 负责交代请求从哪里来**，章首链接 H03 即可。**Kubernetes 负责解释 Pod 提交以后怎样被调度、启动和上报状态**，走到这一步就链接已有的 S03–S05。这样正文只有一份，跨项目进度仍沿用 Harbor 的现有入口。[Harbor 当前阅读位置](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/harbor/README.md:75)

### 用户

好的，那么我们再看一下这边的 step3 的边的张模图。如果需要把这里 step03 的部分给加上去的话，当时我们是否没有具体考虑 Docker 这边会如何处理后续这个 sandbox 的部分？我们当前还需要看一下，我们当前需要在这里展开一下吗？

### 助手进度

我会对照 Step 003 的章末图和 Docker 后端的删除实现，看 `destroy()` 发出后谁找到容器、谁删除它，以及 `204` 在哪一步返回，再把建议补入的几行直接打印出来。

### 助手回复与终端图稿

**需要展开。** 目前 Step 003 的章末从 `DELETE /sandboxes/{id}` 直接跳到 `204 No Content`。它讲清了 SDK 怎么请求删除，但读者看不到 Step 001 创建的那个 Docker 主容器最后去了哪里。

建议在 **§2.1 首次展开 Docker 的删除过程**，章末沿用章首的 19 行，再接上下面这段。这里最值得保留的是 `container.kill()` 和 `container.remove(force=True)` 两次调用。前者结束容器里的进程，后者移除容器本身。OpenSandbox Server 等 Docker 后端的删除方法返回，才向 SDK 返回 `204`。这是当前版本的 Docker 实现，通用 API 对其他后端只承诺删除请求已受理。[Docker 删除实现](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/services/docker/docker_service.py:1174) · [Server 返回 204 的位置](/home/hongshi/projects/OpenSandbox/server/opensandbox_server/api/lifecycle.py:236)

```text
Step       SDK line       Python SDK                        OpenSandbox Server           Docker Engine      execd (in container)   | 注释
003 [1]    S:418          |-- DELETE /sandboxes/{id} ------>|                            |                  |                      | SDK 用句柄中的沙箱 ID 请求删除。
                          |                                 | delete_sandbox(sandbox_id) |                  |                      | Server 进入 Docker 后端。
                          |                                 |-- lookup container ------->|                  |                      | 按沙箱 ID 查找 Step 001 创建的主容器。
                          |                                 |<- container ---------------|                  |                      | 后端取得容器对象。
                          |                                 |-- container.kill() ------->|                  |                      | 终止主容器，里面的 execd 随之退出。
                          |                                 |-- remove(force=True) ----->|                  |                      | 移除已经停止的主容器。
                          |                                 | cleanup                    |                  |                      | 清理到期记录和元数据，按配置回收附属资源。
           A:761          |<- 204 No Content ---------------|                            |                  |                      | 本例收到 204 时，Docker 主容器已删除。
003 [2]    S:452          | close()                         |                            |                  |                      | 进入 finally，收尾 Python SDK 的连接。
           T:229          |   transport.aclose()            |                            |                  |                      | 仅在 SDK 持有该传输对象时执行。
```

这样也能读出两个 `kill` 的区别。SDK 的 `sandbox.kill()` **向 Server 发请求**，Docker 后端的 `container.kill()` **终止主容器**。`execd` 随容器退出，所以这一段保留它的泳道即可。

### 用户

好的，那么按照这个方式来更新一下章中的这个图吧

### 助手进度

我会把确认过的 Docker 删除链放进 Step 003 章中的请求交接图，并核对 §2.1 对 `204` 的解释是否和图一致。

### 助手回复

已按确认稿更新 [Step 003 章中的请求交接图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-003-destroy-sandbox/README.md:68)。沿着图可以看到，SDK 用沙箱 ID 请求删除，Docker 后端找到主容器，先调用 `container.kill()` 终止进程，再调用 `container.remove(force=True)` 移除容器。后端完成收尾后，Server 返回 `204`，SDK 在 `finally` 中关闭自己持有的连接。

[§2.1](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-003-destroy-sandbox/README.md:97) 也同步写清了这个时间点：**本例收到 `204` 时，Docker 主容器已经删除。**

### 用户

那么其实在 Open Sandbox 这边，它只是要给到对应的一些接口，例如 KL 对应的 Sandbox Service；以及在 finally 当中，如果 SDK 本身有 HTTP 传输对象，需要调用对应的 close。
还有什么事需要考虑和做的吗？
如果没有的话，是否需要看一下这边最后的章木图应该如何做对应的修改？

### 助手进度

我会核对 `destroy()` 的收尾条件，再用已确认的章首和章中图拼出完整章末图，先在终端和回复里展示。

### 助手回复与终端图稿

从调用方看，**一次 `await sandbox.destroy()` 就完成本章的收尾**。你说的 `kill()` 和 `close()` 分别负责远端沙箱和本地连接。源码里还有两个值得在图上标清的细节。

- `kill()` 先清除这个 `sandbox.id` 对应的端点缓存，再调用 `_sandbox_service.kill_sandbox(self.id)` 发出删除请求。这样能接回 Step 001 查询过的 Endpoint。[SDK 的 `kill()` 实现](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:417)
- `finally` 保证删除成功或失败都会调用 `close()`。只有 HTTP 传输对象存在并且**归 SDK 所有**时，才执行 `transport.aclose()`。调用方传入的共享传输对象仍由调用方管理。[`destroy()`](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:449) · [传输对象的归属判断](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/config/connection.py:224)

建议沿用现有章末标题 **「同一份沙箱从创建、使用到释放」**。前半张逐行接入章首的 Step 001、002，后半张接入章中的 Docker 删除过程，在 `DELETE` 前补一行 SDK 清除缓存。完整预览如下。

```text
Step       SDK line       Python SDK                        OpenSandbox Server           Docker Engine      execd (in container)   | 注释
001 [1]    721            |-- POST /sandboxes ------------->|                            |                  |                      | 申请使用 alpine 的沙箱。
                          |                                 |-- create container ------->|                  |                      | 创建主容器。
                          |                                 |<- container ID ------------|                  |                      | Server 取得容器 ID。
                          |                                 |-- start container -------->|                  |                      | 启动容器和 execd。
           721–722        |<- 202 + id ---------------------|                            |                  |                      | SDK 取得沙箱 ID。

001 [2]    736–739        |-- GET .../endpoints/{port} ---->|                            |                  |                      | 查询 execd 地址。
                          |                                 |-- lookup container ------->|                  |                      | 按 sandbox_id 查容器。
                          |                                 |<- container metadata ------|                  |                      | 读取端口映射标签。
                          |                                 | build Endpoint             |                  |                      | 生成可访问的地址。
           736–739        |<- Endpoint ---------------------|                            |                  |                      | SDK 取得 Endpoint。
           763            | sandbox = cls(...)              |                            |                  |                      | 构造本地句柄。

001 [3]    781            |-- GET /ping ------------------------------------------------------------------->|                      | 检查 execd 就绪。
           781            |<- 200 OK -----------------------------------------------------------------------|                      | 就绪检查通过。
           796            | return sandbox                  |                            |                  |                      | 句柄交给调用方。

002 [1]    F:345,490      |-- POST /files/upload ---------------------------------------------------------->|                      | 写入指定路径和脚本内容。
           F:347          |<- upload response --------------------------------------------------------------|                      | /tmp/hello.sh 已在远端沙箱中。
002 [2]    C:236–239,179  |-- POST /command --------------------------------------------------------------->|                      | 请求在同一沙箱执行 sh /tmp/hello.sh OpenSandbox。
002 [3]    C:188–192      |<- execution events (SSE) -------------------------------------------------------|                      | execd 依次返回输出和执行事件。
           C:205,224      | return execution                |                            |                  |                      | Python 取得本次命令的 Execution。

003 [1]    S:417          | invalidate_endpoint_cache(id)   |                            |                  |                      | SDK 清除这份沙箱的端点缓存。
           S:418          |-- DELETE /sandboxes/{id} ------>|                            |                  |                      | SDK 用句柄中的沙箱 ID 请求删除。
                          |                                 | delete_sandbox(sandbox_id) |                  |                      | Server 进入 Docker 后端。
                          |                                 |-- lookup container ------->|                  |                      | 按沙箱 ID 查找 Step 001 创建的主容器。
                          |                                 |<- container ---------------|                  |                      | 后端取得容器对象。
                          |                                 |-- container.kill() ------->|                  |                      | 终止主容器，里面的 execd 随之退出。
                          |                                 |-- remove(force=True) ----->|                  |                      | 移除已经停止的主容器。
                          |                                 | cleanup                    |                  |                      | 清理到期记录和元数据，按配置回收附属资源。
           A:761          |<- 204 No Content ---------------|                            |                  |                      | 本例收到 204 时，Docker 主容器已删除。
003 [2]    S:452          | close()                         |                            |                  |                      | 进入 finally，收尾 Python SDK 的连接。
           T:229          |   transport.aclose()            |                            |                  |                      | 仅在传输对象归 SDK 所有时执行。
```

这张图可以收在最后一行。本例收到 `204` 时，Step 001 创建的 Docker 主容器已经移除。随后 `finally` 完成本地收尾，`destroy()` 正常返回 `None`。

### 用户

好的，那么按照这里做对应的修改。

### 助手进度

我会把确认过的完整泳道图写入 Step 003 章末，再逐行核对调用顺序和右侧注释的对齐。

### 助手回复

已更新 [Step 003 章末图「同一份沙箱从创建、使用到释放」](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-003-destroy-sandbox/README.md:128)，并逐行核对了调用顺序和右侧注释的对齐。

现在可以沿同一张图从创建沙箱、上传并执行脚本，一直读到释放。最后一段标出了两个收尾时点。本例收到 `204` 时，Docker 主容器已经移除。随后 SDK 在 `finally` 中调用 `close()`，仅关闭归自己所有的 HTTP 传输对象。
