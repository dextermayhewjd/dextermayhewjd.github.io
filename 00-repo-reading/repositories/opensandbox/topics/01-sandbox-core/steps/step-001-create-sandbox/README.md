# Step 001 · 从 `alpine` 镜像取得可用的 Sandbox 句柄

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
sandbox = await Sandbox.create("alpine")       | 本章 · 取得指向远端沙箱的本地句柄
await sandbox.files.write_files(...)           |        把脚本写入这份沙箱
execution = await sandbox.commands.run(...)    |        在同一份沙箱执行脚本，读回输出
await sandbox.destroy()                        |        用完后释放沙箱
```

读全程图里的 `Sandbox.create("alpine")` 时，按以下顺序看：

1. **怎样认出这份沙箱？** SDK 向 OpenSandbox Server 请求创建沙箱，从创建响应中取出沙箱 ID。

2. **怎样找到沙箱里的执行服务？** SDK 用 ID 和端口向 Server 查询 `execd` 的访问地址，再把文件接口 `.files` 和命令接口 `.commands` 绑定到这个地址。此时句柄已在 SDK 内构造好。

3. **什么时候把句柄交给调用方？** 默认流程中，SDK 通过这个地址发送 `GET /ping`。`execd` 返回 HTTP 200，就绪检查通过，`Sandbox.create(...)` 才把句柄返回给 Python。

## 1 章首 · 从 `Sandbox.create("alpine")` 进入

```python
sandbox = await Sandbox.create("alpine")
```

顺着 `alpine → sandbox.id → execd 端点 → sandbox` 读。后面写脚本时，调用方手里只需要这个 `sandbox`。 [首页架构与全程泳道图](../../../../README.md)

## 2 章中 · 一次创建请求怎样交回可用的 Sandbox 句柄？

**请求交接图**　按 [1]–[3] 看 SDK 取得沙箱 ID、构造句柄并检查就绪。图中展开 Server 配置为 Docker 时的后端交接，[2] 采用 bridge 网络下的端口映射示例。

```text
Step  SDK line  Python SDK                        OpenSandbox Server           Docker Engine      execd (in container)   | 注释
[1]   721       |-- POST /sandboxes ------------->|                            |                  |                      | 提交 alpine 镜像，Server 交给配置的运行后端。
                |                                 |-- create container ------->|                  |                      | Docker 创建主容器。
                |                                 |<- container ID ------------|                  |                      | Server 取得容器 ID。
                |                                 |-- start container -------->|                  |                      | 容器启动时，启动脚本拉起 execd。
      721–722   |<- 202 + id ---------------------|                            |                  |                      | SDK 取得这份沙箱的标识。

[2]   736–739   |-- GET .../endpoints/{port} ---->|                            |                  |                      | SDK 用 sandbox_id 查询 execd 的访问地址。
                |                                 |-- lookup container ------->|                  |                      | Server 按 sandbox_id 查找容器。
                |                                 |<- container metadata ------|                  |                      | Docker 返回容器信息，包括端口映射标签。
                |                                 | build Endpoint             |                  |                      | Server 的 Docker 后端用主机地址和映射端口构造 Endpoint。
      736–739   |<- Endpoint ---------------------|                            |                  |                      | SDK 取得 execd 的访问地址。
      763       | sandbox = cls(...)              |                            |                  |                      | SDK 已在本地构造 Sandbox 句柄。

[3]   781       |-- GET /ping ------------------------------------------------------------------->|                      | 默认就绪检查到达 execd。
      781       |<- 200 OK -----------------------------------------------------------------------|                      | 沙箱已可接受本例的操作。
      796       | return sandbox                  |                            |                  |                      | Python 拿到本地句柄。
```

**后端说明。** 本例的 Docker Engine 位于沙箱容器外，负责用 `alpine` 镜像创建并启动容器；`execd` 是容器内默认监听 `44772` 的 HTTP 服务。Server 可以配置其他后端。换用 Kubernetes 后端时，SDK 仍可请求同一镜像，图中 Server 到后端的交接则要按实际的工作负载创建流程展开。[Topic 02 · Docker 与 Kubernetes 两种创建路径](../../../02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md)

**SDK 函数调用图**　按相同的 [1]–[3] 看 SDK 在哪一行接住上一步的结果。

下面按 `alpine` 镜像创建的正常路径裁剪 `sandbox.py`。右侧数字是源码行号；`...` 表示省略的参数或分支。

```text
Sandbox.create("alpine")                                                   | 调用方入口
  return await cls._launch(...)                                            | 594：把 _launch 返回的句柄交给调用方

Sandbox._launch(...)                                                       | 下面按实际执行顺序读
  [1] response = await create_call(sandbox_service)                        | 721：调用 create_sandbox(...)，得到创建响应
      sandbox_id = response.id                                             | 722：取得沙箱 ID

  [2] execd_endpoint, egress_endpoint = await _gather_fail_fast(           | 736：并发查询两个端点，本步跟随第一个
          budget.endpoint(lambda: sandbox_service.get_sandbox_endpoint(
              response.id, DEFAULT_EXECD_PORT, config.use_server_proxy     | 738：用沙箱 ID 和 execd 端口 44772 查询
          )),                                                              | 返回的 SandboxEndpoint 由 execd_endpoint 接住
          ...                                                              | 另一项返回 egress_endpoint
      )
      sandbox = cls(                                                       | 763：在 SDK 内构造本地 Sandbox 对象
          sandbox_id=response.id,                                          | 764：保存远端沙箱的身份
          command_service=factory.create_command_service(execd_endpoint),  | 767：用刚取得的端点构造命令客户端
          ...                                                              | 其余服务参数省略
      )

  [3] if not skip_health_check:                                            | 780：默认进入就绪检查
          await sandbox._check_ready(budget)                               | 781：检查通过后继续，无需接收返回值
      return sandbox                                                       | 796：这个已构造的句柄交回 Sandbox.create()
```

下面的 2.1、2.2、2.3 分别展开两张总图中的 [1]、[2]、[3]。

### 2.1 展开 [1] · `create_call` 怎样取得沙箱 ID？

```text
Sandbox.create("alpine")
  return await cls._launch(                                 | 594：把创建动作传给 _launch
      create_call=lambda service: service.create_sandbox(...),
      ...                                                   | 602：本例从镜像创建沙箱
  )

Sandbox._launch(...)
  sandbox_service = factory.create_sandbox_service()        | 720：取得本地生命周期客户端
  response = await create_call(sandbox_service)             | 721：通过客户端发 POST /sandboxes
  sandbox_id = response.id                                  | 722：从创建响应中取出 ID
```

HTTP `202` 表示 Server 已受理创建。下一步，SDK 用响应里的同一个 ID 查询这份沙箱的服务地址。

### 2.2 展开 [2] · 同一份沙箱为什么有两个 Endpoint？

在本例从 `alpine` 镜像创建沙箱的路径上，SDK 用同一个 `response.id` 并发查询两个服务端口。ID 指定沙箱，端口指定要访问的服务。

```text
response.id
  +-- DEFAULT_EXECD_PORT  (44772) --> execd_endpoint    | 文件操作、命令执行和健康检查
  |     create_command_service(execd_endpoint)          | 第 767 行用这个端点构造本地命令客户端
  |       -> CommandsAdapter                            | 由句柄上的 sandbox.commands 提供给调用方
  |
  +-- DEFAULT_EGRESS_PORT (18080) --> egress_endpoint   | 管理这份沙箱的出站网络策略
        create_egress_service(egress_endpoint)
          -> EgressAdapter
```

回到第 763 行的 `sandbox = cls(...)`：SDK 保存沙箱 ID，把命令客户端和健康检查客户端都绑定到 `execd_endpoint`。本地句柄已经构造好，接下来用它检查远端服务是否就绪。

### 2.3 展开 [3] · `_launch()` 什么时候交回句柄？

```text
Sandbox._launch(...)
  if not skip_health_check:                                 | 780：本例走默认就绪检查
      await sandbox._check_ready(budget)                    | 781：等待探测成功
        await budget.health(self._probe_health, ...)        | 504：在剩余就绪时间内调用探测函数
          await self._health_service.ping(self.id)          | 476：通过 execd 端点发 GET /ping
            HTTP 200 -> True                                | execd 已能响应
  return sandbox                                            | 796：把 [2] 构造的句柄交回调用方
```

就绪检查通过后，执行回到 `_launch()` 的第 796 行；若到期仍未就绪，本次创建调用会报错。读到 `return sandbox` 即到本章的停止位置。

<details>
<summary>源码对照 · OpenSandbox c86fd198</summary>

- [SDK · create 的镜像创建入口](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/sandbox.py#L511-L622)
- [Server · 接收创建请求](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/api/lifecycle.py#L64-L100)
- [Server · 按 ID 和端口解析端点](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/api/lifecycle.py#L435-L470)
- [SDK · 取 ID、绑定端点、检查就绪并返回句柄](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/sandbox.py#L721-L796)
- [SDK · 命令客户端与出站网络策略客户端的构造](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/adapters/factory.py#L93-L106)

</details>

## 3 章末 · Python 已经持有什么？

```text
Step       SDK line       Python SDK                        OpenSandbox Server           Docker Engine      execd (in container)   | 注释
001 [1]    721            |-- POST /sandboxes ------------->|                            |                  |                      | 提交 alpine 镜像，Server 交给配置的运行后端。
                          |                                 |-- create container ------->|                  |                      | Docker 创建主容器。
                          |                                 |<- container ID ------------|                  |                      | Server 取得容器 ID。
                          |                                 |-- start container -------->|                  |                      | 容器启动时，启动脚本拉起 execd。
           721–722        |<- 202 + id ---------------------|                            |                  |                      | SDK 取得这份沙箱的标识。

001 [2]    736–739        |-- GET .../endpoints/{port} ---->|                            |                  |                      | SDK 用 sandbox_id 查询 execd 的访问地址。
                          |                                 |-- lookup container ------->|                  |                      | Server 按 sandbox_id 查找容器。
                          |                                 |<- container metadata ------|                  |                      | Docker 返回容器信息，包括端口映射标签。
                          |                                 | build Endpoint             |                  |                      | Server 的 Docker 后端用主机地址和映射端口构造 Endpoint。
           736–739        |<- Endpoint ---------------------|                            |                  |                      | SDK 取得 execd 的访问地址。
           763            | sandbox = cls(...)              |                            |                  |                      | SDK 已在本地构造 Sandbox 句柄。

001 [3]    781            |-- GET /ping ------------------------------------------------------------------->|                      | 默认就绪检查到达 execd。
           781            |<- 200 OK -----------------------------------------------------------------------|                      | 沙箱已可接受本例的操作。
           796            | return sandbox                  |                            |                  |                      | Python 拿到本地句柄。
```

下一步沿同一个 `sandbox.files` 和 `sandbox.commands`，在这份远端环境里留下第一个文件。 [Step 002 · 写入并执行脚本](../step-002-execute-script/README.md)
