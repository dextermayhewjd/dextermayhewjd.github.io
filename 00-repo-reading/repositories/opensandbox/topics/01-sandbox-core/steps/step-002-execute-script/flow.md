# Step 002 · 阅读交流

### 用户

好的，那么借鉴一下之前 step 的一系列内容，我们来看一下：按照当前的 step001 是否能够重构，重构一下这边 step002。

### 助手进度

我会按 Step 001 的结构重构本地 Step 002，保留两章共用的交接图，并用 `/tmp/hello.sh` 串起写文件、执行命令和读回输出三段源码。

### 助手进度

本地 README 会按这份目录展开。两张总图都放在第 2 节，下面的小节按相同编号读：

```text
1 章首 · 接住 Step 001 返回的句柄
2 章中 · 脚本怎样写到远端，输出怎样回到 Python？
  请求交接图 + SDK 函数调用图
  2.1 [1] 写入文件：WriteEntry → /tmp/hello.sh
  2.2 [2] 运行命令：命令字符串 → 远端 sh
  2.3 [3] 收回结果：stdout 事件 → Execution.logs.stdout
3 章末 · 文件留在远端，执行结果回到 Python
```

### 助手回复

已按 Step 001 的结构重构本地 [Step 002 README](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-002-execute-script/README.md)。第 2 节先放请求泳道图和 SDK 函数调用图，两张图共用 `[1]–[3]`，下面依次展开：

1. **2.1 写入文件**：`write_files(...)` 把路径和脚本文本发给 execd，远端留下 `/tmp/hello.sh`。
2. **2.2 执行命令**：`commands.run(...)` 发送命令字符串，远端的 `sh` 按同一路径打开脚本。
3. **2.3 读回输出**：SDK 从这次命令请求的响应流读取事件，把标准输出收进 `Execution.logs.stdout`，交回 Python。

已核对 Markdown 层级、脚本输出，以及 Step 001 章末到 Step 002 章首、Step 002 章末到 Step 003 章首的图。当前阅读入口也已指向 Step 002。

### 用户

我其实比较想知道的一点是：当前的这个张默的三式否，应该采用之前张中的永道图，而并非直接按照这里的这么简短浓缩的，直接传一个 sandbox，而应该保留之前的复杂度。

### 助手进度

我会把 Step 001、Step 002 的章中图和章末图对照一下，看看 `return sandbox` 前面省掉了哪些交接，再把建议的章末图贴在聊天框里。

### 终端预览

同下方回复中的累计泳道图。

### 助手回复

**是。Step 002 的「3 章末」适合采用累计泳道图：上半段沿用 Step 001 章中的创建流程，下半段接上 Step 002 章中的写入、执行和结果返回。** 现在从 `POST /sandboxes` 直接跳到 `return sandbox`，省掉了最值得继承的关系：SDK 怎样取得 `execd` 端点、构造句柄并确认就绪。恰好是这几步，解释了下一章为什么能用同一个句柄写文件和运行命令。

建议的章末图如下：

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

左侧加章号只是为了区分两章各自的 `[1]–[3]`。源码行号沿用章中图，`F` 和 `C` 分别指文件和命令适配器。章末保留这些真实交接就够了，`_launch()` 的内部参数和 SSE 分发细节仍可回章中查。

按这个画法，**Step 001 章末和 Step 002 章首共用上半张图；Step 002 章末和 Step 003 章首共用整张图**。这是排版预览，README 尚未修改。

### 用户

好的，那么首先在 Step 1 的章目中使用这张图，把之前的这张图改掉，然后的话再在 Step 2 里面采用新的这张图。

### 助手进度

我会先把 Step 001 章末换成完整的创建泳道图，再让 Step 002 章首承接同一张图、章末接上写入和执行流程。本次修改范围是这两章。

### 助手回复

已更新本地两章的三处泳道图。

- [Step 001 章末](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-001-create-sandbox/README.md:157) 和 [Step 002 章首](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-002-execute-script/README.md:39) 共用完整的创建图，从取得 ID、查询端点、构造句柄、检查就绪，一直画到 `return sandbox`。
- [Step 002 章末](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-002-execute-script/README.md:166) 在创建图下接上写入脚本、执行命令、接收 SSE 事件和 `return execution`。

已核对 Markdown 渲染，两章交接处的图逐行一致。

### 用户

好的，也就是说，这里因为一开始就已经拿到了对应的 endpoint，去饼的话就不需要再通过 sandbox 的 server，就可以直接向沙箱本身发送对应的 POSTER request 和 POSTER command，就可以发送文件，让执行对应的请求，以及返回对应请求到底在执行什么。

### 助手进度

我会对照 Step 002 的泳道图，确认直连时两次 POST 的接收方，以及每次请求返回什么。

### 助手回复

对，**在 Step 002 画的直连模式下**，SDK 已经在 Step 001 拿到 `execd_endpoint`，并把 `.files` 和 `.commands` 绑定到了这个地址。之后两次 POST 都直接发给**同一份沙箱里的 `execd`**。如果配置了 Server Proxy，请求会经 OpenSandbox Server 转发，最终仍由 `execd` 处理。

1. **`POST /files/upload` 写文件。** 请求带上路径 `/tmp/hello.sh` 和脚本内容。成功响应表示文件已写入；脚本此时还没运行。
2. **`POST /command` 执行命令。** 请求带上 `sh /tmp/hello.sh OpenSandbox`。沙箱里的 `sh` 打开刚写好的文件并执行。
3. **从第 2 个请求的响应里读结果。** `execd` 在同一条响应流中陆续发回标准输出、错误输出或完成事件。SDK 把它们整理成 `Execution`，所以调用方能读到这次执行实际打印了什么，以及命令怎样结束。

也就是说，泳道图里有 **两次请求、三个阅读阶段**。第 [3] 段是接收第 [2] 段的响应流。[Step 002 章中泳道图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-002-execute-script/README.md:59)

### 用户

好的，我是否可以理解为这里有三个部分：一是如何写对应的文件，二是运行一个具体的命令，三是读取响应流并将事件交给同一个执行流程，最终检查执行状态并返回给调用方？

### 助手进度

我会对照命令客户端最后几行源码，核对你说的“同一个执行流程”和“检查执行状态”分别指什么。

### 助手回复

对，Step 002 可以按这三部分读。你说的“同一个执行流程”，更准确地说，是 **SDK 把这次命令的事件收进同一个 `Execution` 结果对象**。

1. **写文件**：`POST /files/upload` 把路径和内容写入沙箱，留下 `/tmp/hello.sh`。
2. **运行命令**：`POST /command` 让沙箱执行 `sh /tmp/hello.sh OpenSandbox`。
3. **收集结果并返回**：SDK 持续读取第 2 个请求的响应流。标准输出事件写入同一个 `execution.logs.stdout`，完成或错误事件也记录在这个对象上。流读完后，SDK 为前台命令整理退出码，再调用 `require_command_terminal(execution)`。

最后这个检查问的是 **“有没有收到完成或错误记录？”** 命令执行报错也可以作为结果返回给调用方查看；如果响应流已经结束，却既没有完成记录也没有错误记录，SDK 才会在这项检查中抛出异常。[终态检查源码](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/adapters/converter/command_execution.py:46)

### 用户

但是我注意到这里的 2.1 为什么是 write entry，而这边是 files write files，然后给出了一个 write entry。为什么要单独给出这样的一个抽象？还给出了对应的 pass 和 datas，甚至还给出了一个 mode，我甚至不知道这里的 mode 是干嘛的。然后后面下面是具体的写入形式，我觉得我暂时不需要看。后面是按照路径找到写入的文档，是 execution 的部分，是 command adapter run command。这里我的理解是基于之前拿到的 endpoint，但这里的 sendable class 到底是如何处理的？它肯定是一个 class，否则它的 commands.run 最后变到了具体的 commands adapter 这边，对吧？它变成了一个 adapter mode，最后才是读取反 execd 返回的 SSE 的事件，解码后按事件类型分发 event node。这里面具体的细节还需要理解和掌握吗？还是说它只是底下的具体的某一些原理部分，并不需要具体的去看？好。

### 助手进度

我会核对 `WriteEntry.mode` 在服务端怎样解释，以及 `sandbox.commands.run(...)` 怎样接到 `CommandsAdapter.run(...)`。这两处弄清后，就能判断哪些上传和事件分发细节可以先跳过。

### 助手回复

**这一轮读到三个交接就够了：一份文件怎么描述、命令由哪个对象发送、事件最后存到哪里。** 你卡住的地方主要是 SDK 把“数据”和“做事的对象”分开了。

**2.1　`write_files` 是动作，`WriteEntry` 描述一份要写的文件。** 我建议把这一节读成 **“`write_files(...)` 要写哪份文件、写什么内容？”** 它接收一个列表，所以每份文件用一个 `WriteEntry` 把自己的路径、内容和权限放在一起。列表里只有一项，就是本例。 [WriteEntry 定义](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/models/filesystem.py:127)

```python
await sandbox.files.write_files([
    WriteEntry(path="/tmp/hello.sh", data="echo hello", mode=755)
])
```

这里 `path` 是**沙箱内的目标路径**，`data` 是**写入的内容**，`mode` 是**文件权限**。SDK 默认就是 `755`：所有者可读、写、执行，同组用户和其他用户可读、执行。本例通过 `sh /tmp/hello.sh` 运行，`sh` 读取脚本就能执行它，因此脚本本身的执行位并非这条命令的必要条件。知道成功返回后文件已在远端，就可以跳过上传编码和分块细节。

**2.2　你对 Adapter 的方向理解对了。** `sandbox` 是 `Sandbox` 类的实例。关键是：**调用 `.run()` 之前，适配器就已经存在。** [句柄构造](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:763) · [commands 属性](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:216)

```text
Step 001  create_command_service(execd_endpoint) → CommandsAdapter
          sandbox._command_service 保存这个对象

Step 002  sandbox.commands      → 返回已保存的 CommandsAdapter
          sandbox.commands.run  → 调用这个对象的 run，向 execd 发 POST /command
```

所以这里抓住一个关系就够了：**`.commands` 是属性，`.run(...)` 是该属性返回的对象上的方法。** 命令发往 Step 001 已经绑定的端点，远端的 `sh` 才是按路径打开脚本的程序。

**2.3　SSE 读到“事件怎样变成结果”就可以停。** 同一条命令的响应流里有多种事件。SDK 将每条事件解码成 `event_node`，按类型更新**同一个 `Execution` 对象**：`stdout` 追加到输出日志，完成或错误事件留下终态记录。前台调用在流结束后检查终态，再把结果返回给 Python。[事件分发源码](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/adapters/converter/execution_event_dispatcher.py:45)

**目前最值得仔细看的是 2.2 的 `return self._command_service`。** 这一行把 Step 001 构造的句柄和 Step 002 真正发送的请求接起来了。2.1 的上传实现、2.3 的逐类事件处理，等遇到“文件为何没写进去”或“输出为何缺失”时再下钻。

### 用户

这仔细看的是什么 self command service？这些内容是看的具体是什么，我真不太懂。

### 助手进度

我会把 `self._command_service` 前后最关键的几行放在一起，看它是什么时候保存的，又是在哪一行被取出来的。

### 助手回复

我说“仔细看”指的是一个具体问题：**你写 `sandbox.commands.run("pwd")` 时，究竟是哪个对象在执行 `run("pwd")`？** 答案是 Python 进程里的命令客户端 `CommandsAdapter`。看清“先存进去，再取出来”这两处就够了。

**① Step 001 创建句柄时，先存进去。** SDK 已经查到了这份沙箱的 `execd_endpoint`，用这个地址创建命令客户端，然后在 `Sandbox` 的构造函数里执行：

```python
self._command_service = command_service
```

这里 **`self` 就是正在创建的那个 `sandbox` 实例**。右边的 `command_service` 是已经创建好的命令客户端；左边的 `_command_service` 是这个实例用来保存它的属性名。[构造函数里的赋值](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:160)

**② Step 002 写 `sandbox.commands` 时，再取出来。** 源码只有这三行：

```python
@property
def commands(self) -> Commands:
    return self._command_service
```

因为有 `@property`，写 `sandbox.commands` 就会取回刚才保存的**同一个客户端对象**。所以可以把原来的一行拆成两行读：

```python
client = sandbox.commands       # 取出命令客户端。这一步没有发请求。
execution = await client.run("pwd")  # 客户端向 execd 发请求，由沙箱执行 pwd。
```

所以，`return self._command_service` **返回的是命令客户端**；等 `await client.run("pwd")` 完成，**返回的才是这次命令的执行结果**。这就是 2.2 要看清的区别。[commands 属性源码](/home/hongshi/projects/OpenSandbox/sdks/sandbox/python/src/opensandbox/sandbox.py:215)

### 用户

那么考虑一下这里的这个部分要怎么写。我觉得我比较好奇的点，或者说这里比较重要的，可能是 2.2 的你说的这个部分。那么我们是否需要考虑的内容是：你当前给出的这一部分解释，是放在哪里比较好？是说作为一个可以折叠的部分，作为一个子内容放在当前的函数调用数里面，还是说作为一个更加详细的 2.2.1 的部分？写在哪里？还是说就……我，我不是特别清楚，在当前的 MD 文件下面，要怎样的一种方式才比较能够比较好地表达。
你有什么好的修改建议吗？

### 助手进度

我会用 `repo-reading-chapter-flow` 对照当前 README 的函数调用图和 2.2 正文，再把建议放置的位置和文案直接展示出来。

### 终端预览

见下方助手回复中从“这行代码里的 `run` 是谁的方法？”开始的候选正文。

### 助手回复

我建议**直接放在 2.2 正文，默认可见，用一个加粗的小问题引出**。具体位置就在官方示例 `execution = await sandbox.commands.run(...)` 下方、现有的 `CommandsAdapter._run_command(...)` 调用图上方。[当前 README 的 2.2](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-002-execute-script/README.md:113)

现在读起来会卡住，是因为上一行的主语是 `sandbox`，下一张图的主语突然变成了 `CommandsAdapter`。中间正好缺了“是谁把这个对象交给我的”。这是读懂 [2] 的前提，放在折叠区容易错过；单列 2.2.1 又容易让人以为多了一步操作。章中的总调用图已经标出了 [2]，在 2.2 第一次遇到这行代码时解释最自然。

我建议插入的正文如下：

**这行代码里的 `run` 是谁的方法？**

Step 001 创建句柄时，SDK 用这份沙箱的 `execd_endpoint` 创建了一个命令客户端 `CommandsAdapter`。构造函数里的 `self._command_service = command_service` 把它保存在当前的 `sandbox` 实例上。

把上面的一行拆成两行读，就能看出什么时候才发出请求：

```python
client = sandbox.commands
execution = await client.run("sh /tmp/hello.sh OpenSandbox")
```

第一行在本地读取属性。`commands` 的实现只有一句 `return self._command_service`，取回的就是之前保存的客户端。第二行调用它的 `run` 方法，客户端向这份沙箱的 `execd` 发送 `POST /command`。远端的 `sh` 打开 2.1 写入的脚本，Python 最终拿到的 `execution` 是这次命令的结果。

这样接着读原有的 `_run_command(...)` 图时，你已经知道图里的 `self` 指的是刚取出的 **命令客户端**。完整源码链接放进章末已有的「源码对照」折叠区即可。

### 用户（消息中断）

好的，那么按照你的张前这个读法，瞎子下面。

### 用户

好的，那么按照你的张前这个读法，加在下面吧

### 助手进度

我会把刚才确认的两行读法加在 2.2 的官方示例下面，让它直接接到现有的 `_run_command(...)` 图。

### 助手回复

已加在 [OpenSandbox Step 002 的 2.2 节](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-002-execute-script/README.md:119)，位于官方示例下方、函数调用图上方，默认展开。现在先读 `sandbox.commands` 怎样取回命令客户端，再沿 `client.run(...)` 看它怎样向沙箱里的 `execd` 发出请求。

### 用户

好的，那么我们当前在看的过程中就已经知道了 2.1、2.2 和 2.3 的内容了。我觉得这里涵盖了如何撰写对应的文档，以及如何利用 adapter mode 运行具体的 command，以及在各种情况下如何让输出变得可读。

### 助手进度

我会对照 Step 002 的例子核对这三句话，并把你的理解记到本章的 `flow.md`。

### 助手回复

对，你抓住了 Step 002 的主线。用这一章的脚本来复述，三节各回答一个问题：

1. **2.1　脚本写到哪里？** Python 把路径和脚本文本交给 `sandbox.files.write_files(...)`。写入成功后，`/tmp/hello.sh` 就在远端沙箱的文件系统里。
2. **2.2　谁让脚本跑起来？** 你说的 adapter 在源码里叫 `CommandsAdapter`，是本地命令客户端。`sandbox.commands` 取回它，`.run(...)` 通过它向 `execd` 发命令，沙箱里的 `sh` 打开并执行刚写好的脚本。
3. **2.3　Python 怎样读到输出？** SDK 继续读取 **2.2 那次命令请求的响应流**，把事件收进同一个 `Execution` 对象。本例跟的是标准输出，Python 从 `execution.logs.stdout` 逐条取出文本，就能读到 `Hello OpenSandbox`。

所以，调用方只做了两次操作：**写文件、运行命令**。2.3 展开的是第二次操作的返回过程。

### 用户

好的，那么这里写完之后，我们需要做的是什么呢？现在需要设计的是这里的 sandbox destroy 了吗，还是说还有别的什么东西？

### 助手进度

我会看一下 Step 002 的章末和 Step 003 的现有内容，用 `repo-reading-order` 确认下一步从哪一行接下去。

### 助手回复

对，下一步就是读 `await sandbox.destroy()`。Step 003 已有初稿，Step 002 和它之间可以直接衔接。[Step 003 · 释放远端沙箱和本地连接](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-003-destroy-sandbox/README.md)

章首最值得讲清的是：**脚本已经执行完，为什么还要调用 `destroy()`？** Step 002 返回的 `execution` 记录这一次命令的结果。此时原来的 `sandbox` 仍可用，Python 还可以用它执行下一条命令。官方示例用完这份环境，才在 `finally` 里释放它。

章中只需沿 `destroy()` 看两个动作：

1. **远端删哪一份沙箱？** `kill()` 用句柄里保存的 `sandbox.id` 向 OpenSandbox Server 发送 `DELETE /sandboxes/{id}`。收到 `204` 表示 Server 已受理删除，后端可能还在清理。
2. **本地还要收什么？** `close()` 释放这份 SDK 连接配置自己持有的传输资源。即使删除请求抛出异常，`finally` 也会执行这一步。

读到这里，同一份沙箱从创建、写入和执行脚本，到最后释放，就完整了。

### 用户

那么看一下这边的张墨的 step2 的这张图，在张手的图更新之后，是否有需要任何压缩的地方，按照原来的规格。
还是直接全量放入

### 助手进度

我会对照 Step 002 的章首、章末和 Step 003 的章首，看看哪些行是跨章要接住的结果，哪些细节可以合并。先给终端预览。

### 助手回复与终端图稿

**建议压缩 Step 001 的 Docker 内部动作，完整保留 Step 002 的五行交接。** 这样章末图和原来一样是 13 行动作，同时沿用更新后的章首四条泳道、SDK 行号和 `001 / 002` 编号。

具体只压缩两处：把“创建容器、取得 container ID、启动容器”收进 `202 + id` 的右注；把“查容器、取元数据、构造端点”收进 `Endpoint` 的右注。**`sandbox = cls(...)` 和 `return sandbox` 必须各占一行**，因为后面正是用这个句柄写文件和运行命令。

章末候选图如下：

```text
Step       SDK line       Python SDK                        OpenSandbox Server           Docker Engine      execd (in container)   | 注释
001 [1]    721            |-- POST /sandboxes ------------->|                            |                  |                      | 提交 alpine 镜像，Server 交给配置的运行后端。
           721–722        |<- 202 + id ---------------------|                            |                  |                      | Docker 已启动主容器，SDK 取得 sandbox_id。

001 [2]    736–739        |-- GET .../endpoints/{port} ---->|                            |                  |                      | SDK 用 sandbox_id 查询 execd 的访问地址。
           736–739        |<- Endpoint ---------------------|                            |                  |                      | Server 根据 Docker 容器信息生成 Endpoint。
           763            | sandbox = cls(...)              |                            |                  |                      | SDK 已在本地构造 Sandbox 句柄。

001 [3]    781            |-- GET /ping ------------------------------------------------------------------->|                      | 默认就绪检查到达 execd。
           781            |<- 200 OK -----------------------------------------------------------------------|                      | 沙箱已可接受本例的操作。
           796            | return sandbox                  |                            |                  |                      | Python 拿到本地句柄。

002 [1]    F:345,490      |-- POST /files/upload ---------------------------------------------------------->|                      | 写入指定路径和脚本内容。
           F:347          |<- upload response --------------------------------------------------------------|                      | /tmp/hello.sh 已在远端沙箱中。
002 [2]    C:236–239,179  |-- POST /command --------------------------------------------------------------->|                      | 请求在同一沙箱执行 sh /tmp/hello.sh OpenSandbox。
002 [3]    C:188–192      |<- execution events (SSE) -------------------------------------------------------|                      | execd 依次返回输出和执行事件。
           C:205,224      | return execution                |                            |                  |                      | Python 取得本次命令的 Execution。
```

这张图最后交回的是 `execution`，Python 手里还持有 `sandbox`。这正好接到 Step 003 的问题：命令已经结束，为什么还要对原句柄调用 `destroy()`？确认这个压缩尺度后，Step 003 章首可以直接复用同一张图。当前仅在终端预览。

### 用户

但是这个内部动作不能省掉调用的具体步骤，这是我的理解。

### 助手进度

我会按“保留调用、精简注释”重排预览，让 Step 001 的 Docker 交接和 Step 002 的执行链都能逐行读出来。

### 助手回复与终端图稿

对。**Step 002 章末应完整继承章首已有的调用和返回，再追加本章的五行交接。** 上一版把 Docker 的动作收进右侧注释，会看不出是谁创建容器、是谁构造 Endpoint。可以压短的是右侧解释，泳道中的箭头和本地动作都应保留。

按这个原则，章末预览如下：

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

这版共 19 行动作。沿着它能分别找到 **Docker 返回的 container ID、Server 返回的 sandbox ID、SDK 构造的 sandbox 句柄，以及最后返回的 Execution**。建议确认后让 Step 003 章首逐行复用这张图。当前只做了终端预览。

### 用户

好的，那么按照这个方式来重新构建一下这里的章末的调用图吧

### 助手进度

我会按刚确认的预览重建 Step 002 的章末调用图，保留 Docker 创建容器、Server 查询端点和 SDK 构造句柄的每一步，再核对 Step 003 的章首是否接上同一张图。

### 助手回复

已按确认稿重建 [Step 002 章末调用图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-002-execute-script/README.md:186)。图中保留了 19 行动作，只压短右侧注释。现在可以逐行看到 Docker 创建并启动容器、Server 查询容器并构造 Endpoint、SDK 构造句柄并检查就绪，再沿同一个句柄上传脚本、执行命令，直到 Python 收到 `Execution`。

[Step 003 章首](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/opensandbox/topics/01-sandbox-core/steps/step-003-destroy-sandbox/README.md:36) 已同步复用这张图，两处已逐行核对一致。下一段从 Python 仍持有的 `sandbox` 句柄接到 `destroy()`。
