# Step 002 · 在同一份沙箱写入并执行 `/tmp/hello.sh`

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
await sandbox.files.write_files(...)           | 本章 · 把脚本写入这份沙箱
execution = await sandbox.commands.run(...)    | 本章 · 在同一份沙箱执行脚本，读回输出
await sandbox.destroy()                        |        用完后释放沙箱
```

读全程图中间的两次调用时，跟住一个路径 `/tmp/hello.sh`：

1. **写到哪里？** `write_files(...)` 把路径和脚本文本一起送入沙箱。
2. **谁打开它？** 下一次请求带上命令字符串，远端的 `sh` 从同一份沙箱的文件系统打开脚本。
3. **输出在哪里？** SDK 读取执行事件，调用方在返回的 `execution.logs.stdout` 里取到输出。

## 1 章首 · 接住 Step 001 返回的句柄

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

Step 001 已经把 `.files` 和 `.commands` 绑定到这份沙箱的 `execd` 端点。本章从这个现成的 `sandbox` 开始，沿官方示例追一次文件写入和一次前台命令执行。 [首页架构与全程泳道图](../../../../README.md)

## 2 章中 · 脚本怎样写到远端，输出怎样回到 Python？

**请求交接图**　按 [1]–[3] 跟踪请求、返回和远端文件。图中展开 SDK 直连 execd 的路径。行号取自固定源码版本，F 指 `filesystem_adapter.py`，C 指 `command_adapter.py`。

```text
Step  SDK line       Python SDK                        OpenSandbox Server         execd                        | 注释
[1]   F:345,490      |-- POST /files/upload ------------------------------------->|                            | 写入指定路径和脚本内容。
      F:347          |<- upload response -----------------------------------------|                            | /tmp/hello.sh 已在远端沙箱中。
[2]   C:236–239,179  |-- POST /command ------------------------------------------>|                            | 请求在同一沙箱执行 sh /tmp/hello.sh OpenSandbox。
[3]   C:188–192      |<- execution events (SSE) ----------------------------------|                            | execd 依次返回输出和执行事件。
      C:205,224      | return execution                |                          |                            | Python 从 Execution.logs.stdout 读取输出。
```

**SDK 函数调用图**　图中的 [2] 和 [3] 共用一次 HTTP 请求：[2] 发出命令，[3] 持续读取这次请求的响应流。下面只展开直连上传和前台执行的正常路径。

```text
[1] FilesystemAdapter.write_files(entries)                                   | F:324　接收 WriteEntry 列表
      response = await self._write_files_chunked(url, client, entries)       | F:345　直连路径上传文件
      response.raise_for_status()                                            | F:347　成功返回 None，远端留下文件

[2] CommandsAdapter.run(command, ...)                                        | C:207　接收命令字符串
      execution = await self._run_command(command, opts, handlers)           | C:221
        return await self._execute_streaming_request(...)                    | C:238　把命令发送和事件读取放在同一次请求中
          async with client.stream("POST", url, json=json_body) as response: | C:179　请求 /command

[3]         async for event in aiter_sse_events(response):                   | C:188　沿上一步的响应流读取事件
              await dispatcher.dispatch(event_node)                          | C:192　将解码后的事件交给同一个 Execution
          return execution                                                   | C:205　交回 _run_command
      require_command_terminal(execution)                                    | C:223　检查前台命令的终止状态
      return execution                                                       | C:224　交回调用方
```

### 2.1 展开 [1] · `WriteEntry` 怎样成为远端文件？

官方示例把目标路径放在 `path`，把脚本文本放在 `data`：

```python
await sandbox.files.write_files([
    WriteEntry(
        path="/tmp/hello.sh",
        data="echo \"Hello $1\"\necho '2 + 2 =' $((2 + 2))",
        mode=755,
    )
])
```

```text
write_files(entries)                                      | 取得 execd 的 /files/upload 地址
  await self._write_files_chunked(url, client, entries)   | 直连路径，将文件元数据与内容编码为 multipart
    await client.post(url, content=_body(), ...)          | F:490　上传路径与脚本内容
      FilesystemController.UploadFile()                   | execd 解析上传请求并写入目标文件
  response.raise_for_status()                             | F:347　确认请求成功，write_files 返回 None
```

这一步的结果在远端文件系统中。调用方等待写入成功，再用同一个路径发出下一条命令。若部署启用 Server Proxy，SDK 选择带 Content-Length 的上传分支；本例的目标路径和文件内容相同。

### 2.2 展开 [2] · 谁按路径找到刚写入的脚本？

```python
execution = await sandbox.commands.run("sh /tmp/hello.sh OpenSandbox")
```

**这行代码里的 `run` 是谁的方法？**

Step 001 创建句柄时，SDK 用这份沙箱的 `execd_endpoint` 创建了一个命令客户端 `CommandsAdapter`。构造函数里的 `self._command_service = command_service` 把它保存在当前的 `sandbox` 实例上。

把上面的一行拆成两行读，就能看出什么时候才发出请求：

```python
client = sandbox.commands
execution = await client.run("sh /tmp/hello.sh OpenSandbox")
```

第一行在本地读取属性。`commands` 的实现只有一句 `return self._command_service`，取回的就是之前保存的客户端。第二行调用它的 `run` 方法，客户端向这份沙箱的 `execd` 发送 `POST /command`。远端的 `sh` 打开 2.1 写入的脚本，Python 最终拿到的 `execution` 是这次命令的结果。

```text
CommandsAdapter._run_command(command, opts, handlers)
  json_body = _build_run_command_request_body(command, opts).to_dict()   | C:236　请求体携带命令
  url = self._get_execd_url(self.RUN_COMMAND_PATH)                       | C:237　使用句柄上的端点和 /command 路径
  return await self._execute_streaming_request(...)                      | C:238　发送请求，等待执行结果
    CodeInterpretingController.RunCommand()                              | execd 解析命令并设置事件回调
      codeRunner.Execute(runCodeRequest)                                 | 远端执行 sh /tmp/hello.sh OpenSandbox
```

两次调用访问同一份沙箱：第一次写下的 `/tmp/hello.sh` 正是这次 `sh` 打开的文件。最后一个词 `OpenSandbox` 是传给脚本的参数，脚本用 `$1` 读取它。

### 2.3 展开 [3] · 执行事件怎样成为 Python 可读的输出？

```text
execution = Execution(...)                                       | C:171　SDK 为本次命令创建本地结果对象
async for event in aiter_sse_events(response):                   | C:188　读取 execd 发回的 SSE 事件
  await dispatcher.dispatch(event_node)                          | C:192　按解码后的事件类型分发
    _handle_stdout(...) -> execution.logs.add_stdout(message)    | 默认把 stdout 文本追加到执行日志
return execution                                                 | C:205　响应流读完，交回已填充的结果对象
```

调用方从 `commands.run(...)` 拿到 `Execution`，按顺序打印日志文本：

```python
for log in execution.logs.stdout:
    print(log.text)
```

```text
Hello OpenSandbox
2 + 2 = 4
```

示例沿用官方脚本，裁剪了之前单独执行的 `echo` 和上传后的 `read_file(...)` 演示。读到两行标准输出回到 Python，本章结束。

<details>
<summary>源码对照 · OpenSandbox c86fd198</summary>

- [官方示例 · 脚本、命令和读取输出的循环](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/README.md#L86-L104)
- [SDK · 创建 CommandsAdapter](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/adapters/factory.py#L93-L102) · [保存命令客户端](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/sandbox.py#L160) · [通过 commands 属性取回客户端](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/sandbox.py#L215-L217)
- [SDK · 上传文件内容](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/adapters/filesystem_adapter.py#L324-L495)
- [execd · 接收文件和命令的路由](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/components/execd/pkg/web/router.go#L83-L125)
- [SDK · 把执行事件收进 Execution](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/adapters/command_adapter.py#L171-L205)
- [execd · 写入文件](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/components/execd/pkg/web/controller/filesystem_upload.go#L50-L108) · [execd · 执行命令并发回事件](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/components/execd/pkg/web/controller/command.go#L30-L85)
- [SDK · 将 stdout 事件追加到执行日志](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/adapters/converter/execution_event_dispatcher.py#L45-L87)

</details>

## 3 章末 · 文件留在远端，命令结果回到 Python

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

Python 可以继续使用这个句柄。官方示例在用完后进入 `finally`，由最后一步负责释放沙箱。 [Step 003 · 释放远端沙箱和本地连接](../step-003-destroy-sandbox/README.md)
