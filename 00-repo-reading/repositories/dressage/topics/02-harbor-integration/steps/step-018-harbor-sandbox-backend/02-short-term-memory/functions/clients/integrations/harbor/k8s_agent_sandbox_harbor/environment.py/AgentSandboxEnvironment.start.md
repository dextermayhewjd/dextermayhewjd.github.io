# AgentSandboxEnvironment.start · 为本次 Trial 领取沙箱，把后续操作绑定到它的 Pod

**[3.1] 先看每一行执行完，手里多了什么。**

```text
self._image                     → 镜像名已确定；节点是否已缓存镜像，要看实际节点
templates.ensure(...)           → 得到池名；池的预热数量可以是 0
create_sandbox(...)             → 本次领取成功；self._sandbox 保存 SDK 句柄
get_pod_name() / PodExecTransport → 找到分配的 Pod，把后续命令发往这个目标
wait_ready(remaining)           → 实际探测容器能否接收 exec；成功就继续准备目录
```

首次在 Step 018 定位，本次单独展开。适配器取自上游 PR #2125 的固定提交 `c00d77bd`；本轮未记录对这两个字段的独立复述。[方法源码，第 261–321 行](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L261-L321)

## LLM 整理：使用场合、具体内容与心智模型

1. **使用场合**：Harbor 工厂已经构造这个 Environment 实例。现在 Trial 要它为一道题准备可执行命令的环境。
2. **具体内容**：复用预构建镜像，确保对应模板与池存在，领取沙箱并绑定 Pod，等执行通道就绪，再准备 Harbor 需要的目录和环境文件。
3. **建议构建的心智模型**

   > 一次领取留下两个字段：后面要**用**这个 Pod，找 `_transport`；后面要**释放**这次领取，找 `_sandbox`。

4. **调用代码**：Harbor 在 `asyncio.wait_for` 里等待下面这个调用。适配器接收 `force_build`；这个实现使用预构建镜像，所以源码第一行就丢弃该参数。[返回 Harbor 调用方卡](../../../../../harbor/trial/trial.py/Trial._start_agent_environment.md)

   ```python
   self.agent_environment.start(force_build=self.config.environment.force_build)
   ```

## 本场景的输入与输出

以官方 `regex-log` 为例：任务提供镜像与资源规格（1 CPU、2 GiB）；环境实例已有本次 Trial 的 `session_id` 和后端配置。进入前 `_sandbox`、`_transport` 均为 `None`。下图框内是适配器直接维护的状态。

```text
Harbor Trial 等待 start()
    ↓
╔═ AgentSandboxEnvironment 实例 ═══════════════════╗
║ _pool       匹配任务规格的池名                   ║
║ _sandbox    SDK 返回的本次领取句柄               ║
║ _transport  已绑定 namespace、Pod 和容器的通道   ║
╚═════════════════════════════════════════════════╝
    ↕ SDK 与 Kubernetes API
集群中：本次 Trial 的 SandboxClaim → Sandbox → Pod
```

### ① 先确定镜像引用，再确保集群里有匹配的模板和池

以 `regex-log` 为例，镜像指定容器用哪套文件和软件启动；1 CPU、2 GiB 是任务要求的运行规格。准备这个规格与取得本次 Trial 的沙箱是两个时刻。

```python
# 创建 Environment 对象时，_validate_definition 已调用 ImageResolver.resolve：
# 先读 task.toml 的 docker_image；缺省时用题目标识查 image_map。
# 进入 start：
del force_build                      # 使用预构建镜像
assert self._image is not None       # 已确定要用哪个镜像；此处只检查引用有值
opts = self._options                 # 本次后端配置，如 namespace、就绪超时
clients = await _clients.get_clients(opts)  # 取得与集群和沙箱 SDK 通信的客户端
```

这里检查到的是镜像引用。仓库里的镜像是否可拉取、节点是否已缓存它，仍需在实际启动时验证。[镜像解析源码](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/images.py#L75-L89)

```python
self._pool = await clients.templates.ensure(     # 返回规格匹配的池名；预热数量可以是 0
    image=self._image, resources=self._resources(),  # 将任务要求整理成 CPU / 内存等请求与上限
    # 省略工作目录与环境标识
)
```

`SandboxTemplate` 描述要启动什么样的 Pod；`SandboxWarmPool` 指定这种规格预先保留几个沙箱。`ensure` 先按规格算名字，命中本地记录就返回；否则向集群提交创建请求，同名对象已存在（HTTP 409）就复用。**拿到池名时，即使预热副本数是 0，池也可以存在。** 此时尚未给本次 Trial 领取 Pod。[ensure 源码](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/templates.py#L221-L252)

### ② 从池里领取本次 Trial 的沙箱，保存 SDK 句柄

正常路径节选。构造 `claim_name` 时使用模板前缀和本次 `session_id`；创建请求同时指定 namespace。这个名字在请求发出前就已知，而 `_sandbox` 到请求成功返回时才有值。[Claim 名的来源](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L241-L243) · [领取与保存](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L267-L289)

```python
t1 = time.monotonic()                                # 从领取开始计时，供后面的 remaining 使用
self._sandbox = await clients.sandbox_client.create_sandbox(  # 用 Claim 申请本次环境
    self._pool, namespace=opts.namespace,            # 池名，以及这些对象所在的集群命名空间
    sandbox_ready_timeout=opts.ready_timeout_s,      # 等待领取就绪的时限
    claim_name=self.claim_name,                      # 请求发出前已知的 Claim 名；Pod 名在领取后查
    shutdown_after_seconds=opts.claim_ttl_s or None, # 配置了 TTL 时，指定领取后的自动关闭期限
    # 省略 labels 与 pod_annotations
)                                                    # 输出：保存在实例上的 SDK 句柄
```

如果这次 `create_sandbox` 抛出异常，适配器会用已知的 Claim 名和 namespace 尝试删除，再传播原异常。这个分支说明了为什么发请求前就要确定领取标识。

### ③ 从句柄取得 Pod 名，把命令和文件传输固定到这个目标

```python
pod = await self._sandbox.get_pod_name()            # 从这次领取找到实际的 Pod
self._transport = PodExecTransport(                # 保存面向指定 Pod / 容器的命令与传输通道
    api_factory=clients.core_v1_factory, pod=pod, namespace=opts.namespace,
    container=CONTAINER, executor=clients.executor, logger=self.logger,
    max_output_bytes=opts.max_output_bytes, slots=clients.exec_slots,
)
remaining = max(30.0, opts.ready_timeout_s - (time.monotonic() - t1))  # 给 exec 探测的预算
await self._transport.wait_ready(remaining)         # 检查这个目标能否接受 exec
```

**remaining 算给谁用？** `t1` 记在选好池、即将调用 `create_sandbox` 的时刻。Claim 领取、查 Pod 名和建立 transport 已花掉一部分时间；随后要用这条通道探测容器能否实际接收 exec。以 `ready_timeout_s=120` 秒为例（教学假设），前面耗时 45 秒，探测预算是 75 秒；耗时 110 秒，按 30 秒下限给探测 30 秒。探测成功立即继续。这个局部预算仍受 Harbor 外层启动超时约束。[PodExecTransport.wait_ready](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/transport/podexec.py#L241-L272)

**正常返回值为 `None`，字段保留在同一个 Environment 实例上。** 在 `wait_ready` 后，源码还探测运行用户、创建 Harbor 的标准目录并调用环境文件上传 helper，才返回 Trial。回到 [3] 时，`upload_dir` 和 `exec` 都通过 `_require_transport()` 取得这条已绑定的通道；到 [3.2] 时，`stop(delete=True)` 取回 `_sandbox` 并尝试 `terminate()`。[启动收尾](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L299-L321) · [命令与目录传输](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L352-L389) · [[3.2] stop 函数卡](AgentSandboxEnvironment.stop.md)

## 我的直接表述（此前讨论节选）

> 就从agent sandbox里面claim一个sanbodx

## 尚不清楚与下一处

本次静态阅读已定位句柄和通道的保存位置。PR 实现能否在 Dressage 固定的 Harbor 0.18.0 上跑通、异常后集群中的 Claim 是否确实释放，仍待实测。正常路径读到两个字段分别交给谁使用，就返回 [OracleAgent.run · 上传解法、执行脚本](../../../../../harbor/agents/oracle.py/OracleAgent.run.md)。

## 来源与验证

Harbor 侧调用按本地 v0.25.0 核对，适配器按 PR 固定版本核对。官方冒烟示例用于说明题目与环境的来路；本卡没有把示例配置当成本地运行结果。[上游 PR #2125](https://github.com/kubernetes-sigs/agent-sandbox/pull/2125) · [官方单次 Trial 示例](https://github.com/kubernetes-sigs/agent-sandbox/blob/820a382b8c3bf07a0eb266a6f2c750ddf268f295/examples/harbor-terminal-bench/README.md#how-one-trial-works)
