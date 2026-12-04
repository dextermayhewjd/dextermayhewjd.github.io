# OpenSandbox · 从一份沙箱到一次脚本执行

一个 Python 程序要在自己的进程之外运行一段 shell 脚本。OpenSandbox 让它申请一份远端运行环境，通过同一个句柄在里面写文件和执行命令，用完后释放环境。三个步骤沿用官方示例中的 `alpine` 和 `/tmp/hello.sh`。 [官方 Python 示例](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/README.md#L70-L109)

## 架构图 · 一份远端沙箱由谁管理，谁在里面执行命令？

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

`sandbox.id` 标识远端实例，`sandbox` 是 Python 进程里的 SDK 对象。OpenSandbox Server 接收创建、查端点和删除请求，由配置的运行后端提供环境。沙箱里的 `execd` 接收文件和命令请求。图中箭头表示请求的最终接收方，实际访问地址由部署配置决定。 [项目架构](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/docs/architecture/index.md)

## 全程泳道图 · Python 如何写入脚本、取得输出，再释放沙箱？

```text
Python SDK                        OpenSandbox Server         execd                        | 注释
|-- POST /sandboxes ------------->|                          |                            | 提交 alpine 镜像，Server 交给配置的运行后端。
|<- 202 + id ---------------------|                          |                            | SDK 取得这份沙箱的标识。
|-- GET .../endpoints/{port} ---->|                          |                            | SDK 用沙箱 ID 查询执行端点。
|<- Endpoint ---------------------|                          |                            | SDK 把文件与命令接口接到这个端点。
|-- GET /ping ---------------------------------------------->|                            | 默认就绪检查到达 execd。
|<- 200 OK --------------------------------------------------|                            | 沙箱已可接受本例的操作。
| return sandbox                  |                          |                            | Python 拿到本地句柄。

|-- POST /files/upload ------------------------------------->|                            | 写入指定路径和脚本内容。
|-- POST /command ------------------------------------------>|                            | 请求在同一沙箱执行 sh /tmp/hello.sh OpenSandbox。
|<- execution events (SSE) ----------------------------------|                            | execd 依次返回输出和执行事件。
| return execution                |                          |                            | Python 从 Execution.logs.stdout 读取输出。

|-- DELETE /sandboxes/{id} ------>|                          |                            | kill() 使用创建时保存的 ID。
|<- 204 No Content ---------------|                          |                            | Server 已受理删除，后端清理可能还在进行。
| close()                         |                          |                            | 释放这个 SDK 连接配置自己持有的传输资源。
```

## 阅读入口

1. [Step 001 · 从 `alpine` 镜像取得可用的 Sandbox 句柄](topics/01-sandbox-core/steps/step-001-create-sandbox/README.md)　看清 Server 返回的 ID 与 SDK 返回的句柄之间还有哪两次交接。
2. [Step 002 · 在同一份沙箱写入并执行 `/tmp/hello.sh`](topics/01-sandbox-core/steps/step-002-execute-script/README.md)　沿着脚本路径，看文件在哪里、输出怎样回到 Python。
3. [Step 003 · 用 `destroy()` 释放远端沙箱和本地连接](topics/01-sandbox-core/steps/step-003-destroy-sandbox/README.md)　区分远端删除请求与 SDK 在本地做的清理。

## Topic 02 · OpenSandbox 的 Kubernetes 后端

打开 Topic 01 的创建请求，沿 Server 提交 BatchSandbox、控制器创建 Pod、Server 观察状态三段阅读，分别定位写限速和共享观察。[主题首页与全程图](topics/02-kubernetes-backend/README.md) · [Step 001 · Server 提交 BatchSandbox](topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md) · [Step 002 · 控制器创建 Pod](topics/02-kubernetes-backend/steps/step-002-create-pod/README.md) · [Step 003 · Server 等待状态并答复 SDK](topics/02-kubernetes-backend/steps/step-003-observe-sandbox-status/README.md)

## 读完再接回 Harbor 与 Kubernetes

回看 Harbor H03 时，把 `OpenSandboxEnvironment` 放在图中 Python 调用方的位置。回看 Kubernetes 时，从图中的运行后端往下展开，追一次创建如何落到工作负载、一次端点查询如何找到 `execd`。旧首页、O01–O03 和各章讨论都收在 [Old Policy · 跨项目阅读原稿](Old%20Policy/README.md)。

[这次调整的讨论](topics/01-sandbox-core/flow.md) · [跨项目当前阅读位置](../harbor/README.md#current-reading)
