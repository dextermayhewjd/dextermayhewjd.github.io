---
title: "006 · 启动执行沙箱"
weight: 7
draft: true
hideMeta: true
hideSummary: true
ShowToc: true
ShowPostNavLinks: false
disableShare: true
---

## 阅读范围（Scope）

### 1. 阅读目标

- **整体目标**：理解 Coding Agent / Coding RL 的运行流程。
- **本步问题**：已有任务镜像怎样变成可供 Agent 使用的执行沙箱 `sb`，并在使用结束后回收？
- **阅读范围**：沿 `boot_agent_sandbox` 一次正常启动的路径，读清对象创建、环境就绪、CLI 准备、交付与退出；具体后端和失败机制按需展开。

### 2. 指挥官函数

- **整体位置**：`_generate` 已登记本次会话，现在准备执行环境；取得 `sb` 后，调用方才能准备工作区并运行 Agent。
- **本步指挥官**：[boot_agent_sandbox:111–164](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L110-L164)，入口是 [_generate:283](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L283-L298) 的 `async with`。
- **选择理由**：它串起取得沙箱、安装 CLI、交出对象和退出回收，能够在同一条主线中看清环境的完整使用边界。

### 3. 给出真正干活的核心骨架

#### 3.1 继承整体骨架，定位第 2 项

沿用前几步的 `evaluation=False` 正常路径。以下为教学裁剪：省略多数参数、配置检查、追踪、日志、超时和失败包装，保留实际调用顺序与环境上下文；`baseline` 和运行统计接回 Step 002。

```python
adapter.open_session(...)  # 1. Step 005：登记会话
async with boot_agent_sandbox(...) as sb:  # 2. 本步：准备并交出执行沙箱
    baseline = await swe.prepare_workspace(...)  # 3. 准备工作区，取得初始快照
    agent_exit_code = await harness.run(...)  # 4. 运行 CLI，等待结束
    # CLI 运行期间，通过 HTTP 进入 Step 001 的模型请求流程
    agent_metrics = await harness.collect_metrics(...)  # Step 002：收集运行统计
    diff_text = await swe.git_diff(...)  # 5. Step 002：提取代码补丁

reward, applied_cleanly = await swe.run_evaluation(...)  # 6. Step 003：独立评测
samples = await adapter.finish_session(...)  # 7. Step 004：导出样本
...  # 返回前的结果处理，以及最终会话清理
return samples
```

本步进入第 2 项。沙箱在上下文块中持续供后续调用使用，离开该块时回收；本页只展开沙箱的准备与交接，块内工作区和 CLI 运行保留位置。

#### 3.2 接住已有输入，展开局部骨架

- **题目输入，复用前序认识**：`image` 来自 `md["image"]`，`instance_id` 来自同一份题目信息。`md` 的整理已在 [Step 003](/projects/source-reading/slime/step-003/#card-_metadata_scaleswe) 阅读；本步只跟住镜像标识怎样交给沙箱工厂。
- **执行工具**：调用方传入本次 Agent 对应的 `harness`，供安装 CLI 使用。本轮沿用 Claude Code 示例，先看未指定 native 安装包时的 npm 路径；其他安装方式保留分支入口。
- **追踪上下文**：调用处传入 `trace=base_sample`。本步保留其传递关系，追踪实现暂不展开。

完整传参位置见 [_generate:283](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L283)。

以下从 `boot_agent_sandbox` 裁剪：只保留一次准备成功的路径，暂时折叠并发限流、重试、日志、追踪与失败回收；保留成功交付后的退出清理。

```python
cand = create_sandbox(...)  # 121：按后端配置构造沙箱对象
await cand.__aenter__()  # 132：使该对象对应的执行环境就绪
await (harness or HARNESS_CLS()).install_cli(...)  # 135：在环境中准备 CLI
sb = cand  # 143：接住已经准备好的对象
try:
    yield sb  # 161：交给调用处的 as sb，本函数暂停
finally:
    await sb.__aexit__(...)  # 164：调用方离开上下文后执行回收
```

`yield sb` 将同一个对象交到 `_generate:283`，随后供 `285–298` 的工作区准备、CLI 运行和结果收集使用。外层离开这个 `async with` 后，才继续这里的 `finally`；正常退出后，调用方在 `301` 行进入评测。

#### 3.3 阅读导航与停止位置

先从主函数看完整交接，再进入下面的局部职责。**后端选择决定实际执行体**：当前 [create_sandbox](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/sandbox.py#L8-L16) 默认选择 Sunabako；`SWE_SANDBOX_PROVIDER=e2b` 时选择 E2B。已有 E2B 卡片用于相应分支的回顾，不能将它当成新版的唯一实现。

| 阅读位置与入口 | 看清什么 | 返回或继续位置 |
| --- | --- | --- |
| 入口 [boot_agent_sandbox](#card-boot_agent_sandbox) | 跟随一次成功启动、交付和退出。 | 按①–⑤跟住同一个沙箱对象。 |
| ① [选择后端并取得操作对象](#card-sandbox-create) | 镜像标识交给后端工厂。[工厂源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/sandbox.py#L8-L16) | 默认创建 Sunabako 对象，配置 E2B 时走另一分支。 |
| ①.1 [SunabakoSandbox.__init__ · 初始字段](#card-sunabakosandbox-__init__) | 将镜像和初始运行状态记录在本地对象中。 | 回到 `boot_agent_sandbox:132` 进入环境。 |
| ② [SunabakoSandbox.__aenter__ · 创建环境](#card-sunabakosandbox-__aenter__) | 读取节点与镜像信息，保存 SDK 返回的环境对象及编号。 | 回到 `135`，将同一个对象交给安装方法。 |
| ② 对照 [E2BSandbox · 可选后端](#card-e2bsandbox) | 选择 E2B 时通过对应的进入和退出方法创建与回收环境。[本版方法](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/sandbox.py#L298-L324) | 两种后端都将已就绪的对象交给安装阶段。 |
| ③ [ClaudeCodeHarness.install_cli · 选择安装路径](#card-claudecodeharness-install_cli) | 按配置选择原生安装包或 npm 安装。[本版源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/claude_code.py#L38-L55) | 原生包安装后返回。npm 路径进入公共安装函数。 |
| ③.1 [install_npm_cli · 安装并检查](#card-install_npm_cli) | 安装 Node，上传 CLI 包，等待安装和检查。 | 正常返回后在 `143` 保存准备好的对象。 |
| ④ [yield sb · 交付调用方](#card-sandbox-delivery) | `_generate` 接住操作对象，准备工作区、运行 Agent 并收集补丁。 | 调用方离开 `async with` 后继续执行清理。 |
| ⑤ [SunabakoSandbox.__aexit__ · 回收环境](#card-sunabakosandbox-__aexit__) | 按配置保存产物，然后请求回收。 | 正常退出后回到 `_generate:301` 开始独立评测。 |

安装内部需要时再下钻一层：[install_npm_cli:129–155](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/common.py#L129-L155)。已有[公共安装卡片](#card-install_npm_cli)与 [E2B 类卡](#card-e2bsandbox)保留旧版内容，当前源码与旧认识分开核对。两个后端的退出入口分别见 [Sunabako](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/sunabako_sandbox.py#L84-L103) 和 [E2B](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/sandbox.py#L319-L324)。

**停止条件**：能接清“镜像输入 → 环境就绪与 CLI 准备 → 交出 sb → 使用后退出回收”。单次下钻不超过两层，SDK 传输、后端部署、命令等待、完整并发限流与故障重试留待按需深入；工作区准备仍属于后续步骤。

### 版本说明

- **主要变化**：通过 `create_sandbox` 选择后端；调用处传入本次 `harness` 和追踪上下文；最终回收使用当前异常信息。Claude Code 安装还增加了 native 包分支，本页主例保留 npm 路径。
- **历史与本轮边界**：旧版 scope保留原文。scope、[boot_agent_sandbox 主卡](#card-boot_agent_sandbox)、Sunabako 三张方法卡与 task flow均已对应当前主线。npm 安装已核对实现未变并补当前调用说明，完整旧例和认识日期保留；E2B 与长期继承仍保留各自历史来源。过程见scope 校准、方法连读与本次收束。

{{< step-reading-panes overviewCalls="_generate" stage="2. 本步" tables="0" flow="slime/topics/01-coding-agent-rl/steps/step-006-agent-sandbox" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-boot_agent_sandbox"><code>boot_agent_sandbox</code></summary>

[`examples/coding_agent_rl/generate.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L110-L164)

**使用场合**　`_generate` 已登记会话，接下来准备供工作区、Agent 运行和结果收集使用的执行沙箱。

**具体内容**　按镜像与后端配置创建沙箱对象，进入环境并安装当前 Harness 的 CLI；成功后交出同一个对象，调用方退出上下文时请求回收。

**本场景的输入与输出**

沿用 md 参考 中的 `image="example-image"`、`instance_id="issue-123"`。本页采用默认的 Sunabako 后端，假设第一次准备成功；下面始终跟踪同一个 `cand`。值为教学构造，未创建真实沙箱。

- **输入**：镜像 `image`、已经选好的 `harness`；另有题目编号 `instance_id` 用于失败日志，`trace=base_sample` 用于追踪记录。
- **交付**：成功进入 `async with` 后，`as sb` 取得环境与 CLI 都已就绪的沙箱操作对象。
- **退出**：调用方离开这个上下文时，本函数请求后端回收对应环境。

<strong id="card-sandbox-create" tabindex="-1">1. 得到 cand：一个沙箱操作对象（121）</strong>

进入 `async with` 时，才开始执行下面的准备；仅调用 `boot_agent_sandbox(...)` 得到的是上下文管理器。

```python
cand = create_sandbox(image)  # 根据镜像和后端配置，取得候选沙箱对象
```

**此时的 `cand`**：本地的 SunabakoSandbox 对象，保存了准备所需的信息；下一段才让对应执行环境就绪。

需要展开时进入 [create_sandbox:8–16](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/sandbox.py#L8-L16)；Sunabako 对象的初始字段见 __init__ 卡片，读完回到下面的 `132` 行。

<strong id="card-sandbox-enter" tabindex="-1">2. 让同一个 cand 具备运行条件（132–143）</strong>

以下是成功路径的源码节选，省略追踪、限流和失败包装。

```python
await cand.__aenter__()  # 让这个对象对应的执行环境就绪
await (harness or HARNESS_CLS()).install_cli(cand)  # 在同一环境中准备 CLI
sb = cand  # 交付前换一个变量名，仍指向同一个对象
```

**此时的 `cand`**：已经能操作执行环境，CLI 也已准备好。`sb` 与它指向同一对象，没有新建第二份沙箱。

需要展开时：环境进入卡片读完回到 `135` 行；[CLI 安装](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/claude_code.py#L38-L55)读完回到 `143` 行。

<strong id="card-sandbox-delivery" tabindex="-1">3. 交出 sb，使用结束后回收环境（160–164）</strong>

下面只裁掉追踪包装，保留实际的交付与退出调用：

```python
try:
    yield sb  # 交给调用处的 as sb，本函数暂停
finally:
    await sb.__aexit__(*sys.exc_info())  # 调用方离开上下文后，请求回收环境
```

**现在由调用方使用 `sb`**：`_generate:283` 接住这个 `sb`，在 `285–298` 行使用它准备工作区、运行 Agent、收集结果。等调用方离开 `async with`，本函数才从暂停处继续到 `finally`。

回收由 SunabakoSandbox.__aexit__完成；正常退出后回到 `_generate:301` 的评测。

</details>

<details>
<summary id="card-sunabakosandbox-__init__"><code>SunabakoSandbox.__init__</code></summary>

[`examples/coding_agent_rl/sunabako_sandbox.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/sunabako_sandbox.py#L21-L27)

**使用场合**　工厂选中 Sunabako 后，构造供本次任务使用的本地操作对象。

**具体内容**　保存镜像标识，给沙箱编号、SDK 操作对象、命令记录、工作目录和运行方式设置初始值。

**本场景的输入与输出**

沿用父函数的教学镜像 `image="example-image"`，始终跟踪同一个 `cand`。

- **输入**：镜像标识字符串 `image`。
- **构造结果**：`SunabakoSandbox(image)` 得到本地实例，由工厂交回 `cand`；`__init__` 方法本身返回 `None`。
- **此时状态**：尚未调用 SDK 创建环境，`_sandbox` 为 `None`。

以下是完整方法，仅添加注释：

```python
def __init__(self, image: str) -> None:
    self.image = image                 # 之后按此标识查找镜像配置
    self.sandbox_id = ""               # 进入成功后再填写实际编号
    self._sandbox = None              # 进入成功后再保存 SDK 操作对象
    self._commands: list[dict] = []    # 后续 exec 累积命令与执行结果
    self._workdir = "/testbed"         # 默认工作目录路径，进入时可由配置覆盖
    self._runtime = None              # 进入成功后记录实际采用的运行方式
```

这里的 `self` 就是正在初始化的对象；工厂返回后，父函数用 `cand` 指向它。`_workdir` 此时只是一个字符串，赋值没有创建目录或切换执行位置。下一步在 `__aenter__` 中重点看 `_sandbox` 从 `None` 变成什么。

</details>

<details>
<summary id="card-sunabakosandbox-__aenter__"><code>SunabakoSandbox.__aenter__</code></summary>

[`examples/coding_agent_rl/sunabako_sandbox.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/sunabako_sandbox.py#L35-L82)

**使用场合**　`cand` 已有初始字段，现在需要准备本次任务的执行环境。

**具体内容**　读取节点与镜像配置，调用 Sunabako SDK 创建环境，保存 SDK 操作对象、运行方式和沙箱编号；按配置记录创建清单，最后返回自身。

**本场景的输入与输出**

接住 `__init__` 得到的 `cand`。沿用 `image="example-image"`，假设创建成功、未设置 `SUNABAKO_ARTIFACTS`，运行方式采用默认的 `proot`。这是教学场景，未读取真实部署配置。

- **输入**：`self.image`，以及主机环境变量指向的集群配置文件和镜像映射 JSON；资源与环境选项保留在下方折叠区。
- **输出**：返回原对象 `self`。父函数没有接这个返回值，继续使用已经更新的 `cand`。
- **状态变化**：`_sandbox` 得到 SDK 操作对象，`sandbox_id` 得到其编号，`_runtime` 记录运行方式，`_workdir` 按镜像配置更新。CLI 随后才由父函数安排安装。

**1. 根据镜像标识找到创建资料（38–41）**

```python
cluster = Cluster.from_file(os.environ["SUNABAKO_CLUSTER"])
images = json.loads(Path(os.environ["SUNABAKO_IMAGES"]).read_text())
info = images[self.image]  # 用初始化时保存的镜像标识查这一项
self._workdir = info.get("workdir", "/testbed")
```

`SUNABAKO_CLUSTER` 指向提供可分配节点信息的配置文件；`SUNABAKO_IMAGES` 指向镜像映射 JSON。两份文件在运行 Slime 的主机上读取，`info` 是本次镜像的配置。

只展示本例用到的镜像配置形状，路径为占位：

```python
images = {
    "example-image": {
        "rootfs": "/shared/images/example-rootfs",
        "workdir": "/testbed",
    }
}
```

`rootfs` 指向所选节点能够访问的镜像或根文件系统材料；`workdir` 是环境内的工作目录路径。本段取得资料并更新路径字段，实际创建发生在下一段。

**2. 创建环境，把操作入口保存回 cand（59–72、82）**

以下为成功路径的教学裁剪，省略创建调用中的资源、网络和环境变量参数，以及日志、可选清单与失败包装；完整创建参数紧随其后折叠保存。

```python
runtime = os.environ.get("SUNABAKO_RUNTIME", "proot")
self._sandbox = await AsyncSandbox.create(
    info["rootfs"],
    cluster=cluster,
    runtime=runtime,
)
self._runtime = runtime
self.sandbox_id = self._sandbox.sandbox_id
return self
```

这里的 `AsyncSandbox` 来自 `sunabako` SDK。`self._sandbox` 保存的是本地 SDK 操作对象，后续通过它控制节点上的执行环境；`self` / `cand` 仍是外面那层 Slime 封装对象。二者都不能直接等同于环境内运行的进程。

返回 `boot_agent_sandbox:135` 后，同一个 `cand` 才交给 `install_cli`。本方法使环境就绪，未执行那次 CLI 安装。配套的退出方法随后用 `_sandbox` 请求回收。

</details>

<details>
<summary id="card-sunabakosandbox-__aexit__"><code>SunabakoSandbox.__aexit__</code></summary>

[`examples/coding_agent_rl/sunabako_sandbox.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/sunabako_sandbox.py#L84-L103)

**使用场合**　调用方用完执行环境，`boot_agent_sandbox` 进入 `finally`；安装失败时也会调用本方法清理候选环境。

**具体内容**　已有 SDK 操作对象时，按配置保存产物，再请求回收；之后将一种已停止环境的 SDK 错误转换成 Slime 的异常。

**本场景的输入与输出**

沿用同一个 `cand`，父函数通过 `sb = cand` 交给调用方。主例正常使用结束、未设置 `SUNABAKO_ARTIFACTS` 和 `SUNABAKO_DEFER_ROOTFS_DELETE`。

- **输入**：`self._sandbox` 已保存 SDK 操作对象；正常退出时 `exc_type`、`exc`、`tb` 都是 `None`。产物目录与延后清理选项从主机环境变量读取。
- **输出与作用**：正常完成返回 `None`，通过 SDK 请求回收环境；本地 `_sandbox`、`sandbox_id` 等字段仍保留。
- **本例实际路径**：跳过产物保存，等待 `kill(defer_cleanup=False)` 完成，再返回父函数。

**1. 用已有操作入口保存产物并请求回收（84–93）**

以下为源码前半段，仅添加注释：

```python
async def __aexit__(self, exc_type, exc, tb) -> None:
    if self._sandbox is None:
        return  # 没有保存 SDK 操作对象，直接结束
    try:
        if destination := os.environ.get("SUNABAKO_ARTIFACTS"):
            await self._save_artifacts(Path(destination) / self.sandbox_id)
    except Exception:
        logger.exception("[sunabako] could not save artifacts for %s", self.sandbox_id)
    finally:
        await self._sandbox.kill(defer_cleanup=os.environ.get("SUNABAKO_DEFER_ROOTFS_DELETE") == "1")
```

- **先取回，再回收**：设置 `SUNABAKO_ARTIFACTS` 时，在本机按沙箱编号保存指定的记录和日志文件；这里不保存整个执行环境的快照。未设置时直接进入回收。
- **保存失败仍尝试回收**：普通保存异常被记录；`finally` 中继续调用 `kill`。`kill` 自身抛出的异常会向外传播，不能把发出请求等同于已验证回收成功。
- **操作对象保留**：此处没有把 `_sandbox` 设回 `None`。对象还在，不意味着对应环境仍能使用。

**2. 回到父函数的退出交接**

主例的 `exc` 是 `None`，后半段异常转换不触发。方法正常返回后，父函数结束本次沙箱使用期；外层 `_generate:301` 随后进入独立评测。

</details>

<details>
<summary id="card-e2bsandbox"><code>E2BSandbox</code></summary>

[`slime/agent/sandbox.py`](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/sandbox.py#L160-L387)

**使用场合**　`boot_agent_sandbox` 为 Agent 准备执行环境时创建该类的实例；此前 `_grade_scaleswe` 也使用同一个类创建独立的评测环境。

**具体内容**　保存镜像、规格、存活时间等配置；进入后持有 E2B SDK 客户端与沙箱 ID，通过它们提供执行命令、读写文件和回收环境的接口。

**本场景的输入与输出**

承接 boot_agent_sandbox 的执行场景，沿用教学镜像名。以下是静态推导，没有申请真实沙箱。

**输入：构造时传入镜像字符串。**

```python
image = "example-image"
```

调用处只传 `image`。类还支持 `timeout`、`image_metadata_key`、`rpc_retries`、`size` 四个可选关键字参数；本例均未传。为展示具体状态，假设 `SLIME_AGENT_SANDBOX_IMAGE_METADATA_KEY=image`，其余相关环境变量及旧名称均未设置，采用源码默认值。

**输出：`E2BSandbox(image)` 得到一个本地实例；进入成功后仍使用同一个实例。**

| 实例字段 | 构造完成后 | `__aenter__` 成功后 |
| --- | --- | --- |
| `cand.image` | `"example-image"` | 保留 |
| `cand.image_metadata_key` | `"image"` | 保留 |
| `cand.size` | `"md"` | 保留 |
| `cand.timeout` | `3600`，远端环境存活时间，单位秒 | 保留 |
| `cand.rpc_retries` | `6`，RPC 尝试次数配置 | 保留 |
| `cand._sb` | `None` | 操作这份远端环境的本地 `e2b.AsyncSandbox` 客户端 |
| `cand.sandbox_id` | `""` | 从 SDK 客户端读取的沙箱编号，具体值未取得 |

- **构造 → 保存配置**：此时还没有远端环境；`image` 是环境标识，`image_metadata_key` 是向网关传递它的键名。
- **进入 → 补齐操作入口**：`__aenter__` 用配置申请环境，将返回的客户端保存进 `_sb`，再保存 ID，并返回同一个对象。创建失败时抛出异常，不能把它当作已就绪。
- **返回调用方 → 继续使用**：当前调用没有接收 `__aenter__` 的返回值，直接将已更新的 `cand` 交给 CLI 安装。安装由调用方另行组织，`__aenter__` 本身不安装 CLI。

**本地对象与远端环境**

```text
运行 Slime 的 Python 进程
  cand → E2BSandbox 实例
          ├─ image 等配置
          ├─ sandbox_id
          └─ _sb → E2B AsyncSandbox 客户端
                     └─ 网络请求 → 远端沙箱中的文件与进程
```

- **地址从哪里来**：Slime 这段创建调用不显式传 URL，由 SDK 配置决定。前轮核对的官方 SDK 支持 `E2B_API_URL`、`E2B_DOMAIN`，认证使用 `E2B_API_KEY`；创建响应与连接配置共同用于定位具体沙箱。详细规则和版本边界见地址与客户端的展开。
- **操作怎样过去**：例如 `cand.exec(cmd)` 内部调用 `cand._sb.commands.run(...)`，SDK 发送请求并接收结果。创建成功提供后续访问所需的信息；每次远端操作仍需通信，不能据此假定一条永久连接。`_rpc_retry` 负责调用与重试，实际请求由 SDK 发出。
- **退出后怎样看对象**：`__aexit__` 尝试销毁远端环境，但不会清空本地 `_sb` 或 ID。保留这些字段不证明远端仍可用，也不证明销毁一定成功。

**操作入口：需要时再进入对应实现**

| 入口 | 接收什么，交回什么或改变什么 | 继续查哪里 |
| --- | --- | --- |
| `__aenter__` | 已保存的配置 → 申请环境、更新 `_sb` 与 ID，返回 `self` | 已有进入卡片 |
| `exec` | 命令与执行选项 → 远端执行，返回 `(exit_code, stdout, stderr)` | [源码 309–340](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/sandbox.py#L309-L340) |
| `write_file` | 远端路径与内容（字符串、字节或本地 `Path`）→ 写入远端文件，返回 `None` | [源码 342–378](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/sandbox.py#L342-L378) |
| `read_file` | 远端路径 → 文件文本；当前实现捕获普通异常时返回空字符串 | [源码 380–387](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/sandbox.py#L380-L387) |
| `__aexit__` | 退出时调用 → 尝试回收远端环境，返回 `None`，捕获到的回收错误记日志 | 已有退出卡片 |

这是一组能力入口，不代表按表格顺序执行。已有进入、退出卡片采用评测场景的 `ev`；此处采用执行场景的 `cand`，复用同一类的方法，不是共用同一次运行中的远端沙箱。其余方法本轮只定位职责与接口。

读完回到 boot_agent_sandbox 的准备阶段，继续理解它如何将这个对象交给安装过程，再通过 `yield sb` 交付调用方。

</details>

<details>
<summary id="card-install_npm_cli"><code>install_npm_cli</code></summary>

[`slime/agent/harness/common.py`](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/harness/common.py#L125-L151)

**使用场合**　`ClaudeCodeHarness.install_cli` 已选好两份安装包路径与检查命令，把它们交给本函数，为已创建的沙箱准备 CLI。

**具体内容**　先准备远端的 Node 22，再把本机的 Claude Code npm 包上传到远端 `/tmp/harness-cli.tgz`，在沙箱中执行 npm 安装和检查，等待完成后返回。

**本场景的输入与输出**

本例用 Claude Code 展示公共安装函数的一次调用，沿用此前的教学路径。两份本机文件均未实际读取；以下环境变化是依据源码描述的正常成功路径。

**输入：同一个已就绪的沙箱、两份本机包文件的路径、一条检查命令。**

| 参数 | 本例传入什么 | 调用方从哪里取得 |
| --- | --- | --- |
| `sb` | 前面已进入的 `cand`，即 E2BSandbox 本地对象，用于操作已有远端沙箱 | `boot_agent_sandbox` 创建并进入的对象；沿用 `image="example-image"` 场景 |
| `node_runtime` | `Path("/host/packages/node22.tar.xz")`，本机的 Node 运行包 | `SLIME_AGENT_NODE_TARBALL` 环境变量 |
| `npm_package` | `Path("/host/packages/claude-code.tgz")`，本机的 Claude Code npm 包 | `SLIME_AGENT_CC_TARBALL` 环境变量 |
| `check_cmd` | `"ls -la /usr/local/bin/claude && /usr/local/bin/claude --version"` | Claude Code 的 `install_cli` 指定 |

这里的“本机”指运行 Slime 这段 Python 的主机。调用方先从环境变量取字符串并转成 `Path`；缺少相应变量会在调用方报错。传入本函数后，才继续读取、上传文件内容。

**输出：返回 `None`；同一远端沙箱中增加可用的 Node 和 Claude CLI。**

```text
远端沙箱中的正常成功结果：
  /opt/node22/                已展开的 Node 运行文件
  /usr/local/bin/node、npm、npx  指向上述运行文件的链接
  /usr/local/bin/claude       npm 安装后可执行，并通过指定检查
```

返回后，`ClaudeCodeHarness.install_cli` 也返回 `None`，再回到 `boot_agent_sandbox:115` 的 `sb = cand`。继续使用原沙箱对象，版本文本不作为本函数的返回值。

**1. 本机 Node 包 → 远端 Node 运行环境（135）**

```python
await install_node22(sb, node_runtime)
```

- **已有材料**：`node_runtime` 指向本机包文件。本例是 `.tar.xz`，子函数先在本机去掉 `.xz` 压缩层，得到可上传的 tar 文件；其中的运行文件随后在远端展开。
- **跨到远端**：子函数通过 `sb.write_file` 把文件上传为沙箱中的 `/tmp/node22.tar`。
- **远端准备**：再通过 `sb.exec` 在沙箱内把 tar 展开到 `/opt/node22`，创建 `node`、`npm`、`npx` 的命令链接并检查版本。完成后回到本函数，才开始处理 CLI 包。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| [install_node22，154–178](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/harness/common.py#L154-L178)：本机解压、上传、远端展开 | 沙箱已有 Node 和 npm，继续 137 行上传 CLI 包；本轮只接清这三项动作 |

**2. 本机 CLI 包 → 远端包文件（137）**

```python
await sb.write_file("/tmp/harness-cli.tgz", npm_package)
```

- **第一个参数是远端目的地**：`/tmp/harness-cli.tgz` 在沙箱的文件系统中。
- **第二个参数是本机来源**：`npm_package` 是 `Path`；`E2BSandbox.write_file` 会打开本机文件，把文件内容交给 SDK 上传。CLI 的 `.tgz` 包直接上传，本地不先解压它。
- **这一行完成后的变化**：远端多了一个包文件。安装动作在下一段发生，本机源文件继续保留。

**3. 远端包文件 → 安装并检查 Claude CLI（138–146）**

以下裁剪出首次执行成功的路径，暂时省略重试循环和失败分支；命令与实参保留原文。

```python
install_cmd = "npm install -g --prefix=/usr/local --no-audit --no-fund /tmp/harness-cli.tgz && " + check_cmd
exit_code, last_log = await exec_and_wait(
    sb, cmd=install_cmd, user="root", time_budget_sec=300, tag="harness-npm-install"
)
if exit_code == 0:
    return
```

- **先在本机组装字符串**：赋值给 `install_cmd` 还没有执行安装。
- **再把命令交给远端执行**：`exec_and_wait` 通过 `sb` 在同一沙箱里运行该命令，并等待结果。npm 从沙箱内的 `/tmp/harness-cli.tgz` 安装 CLI，安装前缀为 `/usr/local`。
- **安装成功后检查**：命令中的 `&&` 接上 `check_cmd`，因此 npm 成功后才执行 Claude 文件与版本检查。
- **把结果交回调用方**：`exit_code == 0` 时本函数返回 `None`；`last_log` 是辅助结果，不会被本函数返回。这里仅为后续运行 Agent 做准备。

外层 `for`（141–151）控制这条安装及检查命令的重试边界：

- 退出码只分为 **零与非零**：零表示成功并立即返回；非零都进入相同的重试判断，没有针对各个错误码分别处理。
- `NPM_INSTALL_RETRIES = 3`，`attempt` 依次为 `0、1、2`。还有下一次机会时分别等待 2 秒、4 秒；三次都返回非零退出码，最后抛出 `RuntimeError`。
- 每次重跑的是 `install_cmd`。Node 准备和 CLI 包上传位于循环之前，重试继续使用同一份沙箱和已上传的包。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| [exec_and_wait，sandbox.py:82–145](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/sandbox.py#L82-L145)：怎样执行并等待命令 | 用退出码判断成功或重试；后台执行、轮询与标记文件的实现留待独立问题 |

</details>

<details>
<summary id="card-claudecodeharness-install_cli"><code>ClaudeCodeHarness.install_cli</code></summary>

本步的 `18868a79` 在设置原生包路径时上传并安装该包，完成后直接返回。其余情况进入 `install_npm_cli` 准备 Node 和 npm 包。[本步源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/claude_code.py#L38-L55)

**早期版本的安装示例**

[`slime/agent/harness/claude_code.py`](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/harness/claude_code.py#L36-L42)

由 boot_agent_sandbox 传入已启动的沙箱。根据配置安装 Claude Code 原生包，或把 Node、npm 包路径和检查命令交给 install_npm_cli。安装成功后调用方继续使用该沙箱。

</details>

{{< reading-card-navigation >}}
