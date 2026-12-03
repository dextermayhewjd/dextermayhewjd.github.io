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
```

`execution` 保存刚才那条命令的结果。Python 手里的 `sandbox` 仍然指向 Step 001 创建的远端环境。官方示例打印完输出，在 `finally` 里对这个句柄调用 `await sandbox.destroy()`。 [Step 002 · 写入并执行脚本](../step-002-execute-script/README.md)

## 2 章中 · 一次 destroy() 怎样完成远端和本地的收尾？

**请求交接图**　沿用章首的 Docker 示例。[1] 跟踪 Server 怎样找到并移除主容器，再向 SDK 返回 `204`。[2] 跟踪 SDK 在 `finally` 中关闭自己持有的 HTTP 连接。S 指 `sandbox.py`，A 指 `sandboxes_adapter.py`，T 指 `config/connection.py`。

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

生命周期 API 用 `204 No Content` 表示删除请求已受理。图中的 Docker 后端先按沙箱 ID 找到主容器，调用 `container.kill()` 终止容器进程，再调用 `container.remove(force=True)` 移除容器。Server 等后端完成收尾才返回，因此本例收到 `204` 时，主容器已经删除。[Docker 后端的删除实现](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/docker/docker_service.py#L1170-L1224)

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

Step 001 交回可用句柄，Step 002 用它写文件、运行脚本并取回输出，Step 003 用它请求删除远端环境并清理本地连接。回看 Harbor 时，这三段分别接到 H03 的环境创建、H04 的命令执行和 H05 的环境收尾。 [系列首页](../../../../README.md) · [跨项目对照](../../../../Old%20Policy/README.md)
