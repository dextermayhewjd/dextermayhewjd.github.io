# 讨论记录 · 为什么先独立阅读 OpenSandbox

**原来的阅读入口。** 从 Harbor H03 的创建请求一路追到 Kubernetes 工作负载。讨论 O01 时，问题逐渐集中到 Server、控制器与 Pod 之间的交接。

**读者提出的问题。** “Harbor 部分，我们可以通过 trial job、try queue 以及对应的 upload agent skills 和 artifact 这一系列的内容，它们都是独属于 Harbor 的。那么 Open Sandbox 是作为怎样的一种浇水层的存在？”随后提出先独立理解 OpenSandbox，再把它带回 Harbor 和 Kubernetes。

**本次决定。** 原首页、O01–O03 及其交流记录整体归入 `Old Policy/`。新正文沿官方 Python 示例追同一份沙箱。创建阶段辨认 ID、端点和句柄，使用阶段跟着脚本路径与输出，结束阶段区分远端回收与本地关闭。

[新首页](../../README.md) · [原阅读路线与讨论](../../Old%20Policy/README.md)

## 读首页时的疑问 · 谁需要拿到 execd？

读者看到 SDK 指向沙箱内的箭头，问：“我目前看到的是，在这边是直接需要拿到对应 sandbox 的 execd。”

源码里有两次不同的返回。Server 根据沙箱 ID 和服务端口把 `execd` 的访问端点返回给 SDK。SDK 把文件与命令接口绑定到该端点，按默认设置检查就绪，然后把 `Sandbox` 句柄返回给 Python。首页把 “Python SDK / Sandbox handle” 放在同一格，省略了两次返回的接收者，这正是本次讨论的图示问题。 [SDK 创建路径](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/sandbox.py#L721-L796)

## 示例边界 · 镜像、SDK 接口和命令各属于哪里？

读者追问 Alpine 是否默认，并明确“我们在当前是要学习更多 Open Sandbox 的内容”。官方示例显式传入 `"alpine"`，SDK 自身的用法示例也传入过 `"python:3.11"`。此版本的 `Sandbox.create()` 要求调用方在镜像和快照 ID 中指定一项。 [创建参数校验](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/sandbox.py#L566-L569) · [Python 镜像示例](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/__init__.py#L30)

阅读时跟随 SDK 的 `create`、`files.write_files`、`commands.run` 和 `destroy`，以及 SDK、Server 和沙箱内的 `execd` 之间的交接。镜像名、脚本路径和命令字符串都是本例传入的数据。Shell 输出用来观察命令是否在远端执行。
