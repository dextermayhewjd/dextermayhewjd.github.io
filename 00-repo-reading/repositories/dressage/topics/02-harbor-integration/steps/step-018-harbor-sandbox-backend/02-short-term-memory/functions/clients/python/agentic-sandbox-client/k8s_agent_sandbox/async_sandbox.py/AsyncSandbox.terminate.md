# AsyncSandbox.terminate · 按名字删除本次 Claim，结束客户端对它的跟踪

Step 018 [3.2]，从后端 stop 的③进入，首次单独阅读。这里的 `self` 是 `create_sandbox(...)` 交回的 SDK 句柄。[返回 stop 函数卡](../../../../integrations/harbor/k8s_agent_sandbox_harbor/environment.py/AgentSandboxEnvironment.stop.md) · [SDK 源码，第 272–297 行](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/python/agentic-sandbox-client/k8s_agent_sandbox/async_sandbox.py#L272-L297)

## LLM 整理：使用场合、具体内容与心智模型

1. **使用场合**　Harbor 后端拿到了句柄，且本次 `delete=True`，于是请 SDK 终止这次领取。
2. **具体内容**　先关闭客户端连接。句柄上仍有 Claim 名字时，向 Kubernetes 请求删除它，随后通知客户端停止跟踪并清空名字。
3. **建议构建的心智模型**

   > `stop` 拿到的是一个 Python 句柄。到了 `terminate`，句柄上的 `namespace` 和 `claim_name` 才指出集群里具体要删哪份 Claim。名字保留到删除调用成功，失败还可以用它重试。

4. **调用代码**　回到后端时，正常返回值为 `None`，后端继续完成自己的收尾。

   ```python
   await asyncio.shield(sandbox.terminate())
   ```

## 本场景的输入与输出

以同一个 Trial 为例。假设句柄的 `namespace="research"`、`claim_name="trial-a"`，这两个值只用来说明去向。方法无需外部再传名字。以下保留完整执行语句，中文注释对应三个动作。

```python
async def terminate(self) -> None:
    # ① 关闭 SDK 在客户端这一侧的连接
    await self.close_connection()

    if not self.claim_name:
        return  # 例如上次已成功删除，再调用时在这里结束

    # ② 当前步骤：请求删除 research 命名空间里的 trial-a 这份 Claim
    await self.k8s_helper.delete_sandbox_claim(self.claim_name, self.namespace)

    # ③ 清理 Python 客户端的跟踪记录，此处的三个动作都在本地
    if self._on_terminated is not None:
        self._on_terminated(self)   # 把本句柄交给已登记的回调，名字仍可作为查找键
        self._on_terminated = None  # 放下回调引用
    self.claim_name = None          # 再次 terminate 时跳过删除请求
```

<a id="claim-delete-api"></a>

### ② 从 SDK 到 Kubernetes，删除请求在哪一行发出？

```python
# ② AsyncSandbox.terminate → AsyncK8sHelper.delete_sandbox_claim → Kubernetes API
# async_k8s_helper.py 第 427–434 行：请求删除本次 Trial 的 SandboxClaim
await self.custom_objects_api.delete_namespaced_custom_object(
    group=CLAIM_API_GROUP,
    version=CLAIM_API_VERSION,
    namespace=namespace,       # 在哪里找：本例为 "research"
    plural=CLAIM_PLURAL_NAME,  # 哪类对象：SandboxClaim 的复数资源名
    name=name,                 # 具体哪份：本例为 "trial-a"
    **delete_kwargs,
)

# SDK 返回路径：删除请求返回 → 回到 terminate 的③ → 客户端注销句柄
# 集群回收路径：SandboxClaim → Sandbox → Pod（按归属回收，Pod 消失时间从集群观察）
```

**为什么最后才清名字？** ② 如果抛出删除异常，执行就停在那里，`claim_name` 仍是 `"trial-a"`，外层可以再试。② 正常返回后才走③，下次再调用时就跳过删除。helper 将 HTTP 404 视为目标已不存在，按成功处理。[删除请求及 404 分支](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/python/agentic-sandbox-client/k8s_agent_sandbox/async_k8s_helper.py#L417-L439)

## 我的直接表述

此前追问“否则这个pod是否会一直留在这里呢？”。本轮追问“这里sandbox 可以理解为通过这个helpre function来删掉名民空间里面的这个具体的一个pod？”并指出第③步还不清楚。上面按删除目标与本地跟踪记录分别核对。

本轮复述：

> 也就是说是先要求k8s注销
> 然后再通过这个self sanbdox这里删掉对应的句柄是我的理解

**顺序要看是哪一个对象的字段。** 调用方 `stop` 先把 `self._sandbox` 置空，旧句柄由局部变量 `sandbox` 接住。`sandbox.terminate()` 请求 Kubernetes 删除 Claim；删除调用成功返回后，SDK 才通知客户端停止跟踪该句柄（若已登记回调），最后把句柄上的 `self.claim_name` 置空。

## 尚不清楚

本方法等到 Claim 的删除调用返回，代码中没有等待绑定 Pod 消失的循环。Pod 何时完成回收，留给同一次 Trial 的集群观察。

## 来源与验证

按上游提交 `c00d77bd` 静态核对，示例名称为教学假设。[关闭 SDK 连接](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/python/agentic-sandbox-client/k8s_agent_sandbox/async_sandbox.py#L239-L262) · [本步阅读表](../../../../../../../01-scope.md#backend-stop)

源码回查：[helper 源码，第 427–434 行](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/python/agentic-sandbox-client/k8s_agent_sandbox/async_k8s_helper.py#L427-L434) · [预热 Sandbox 由 Claim 接管](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/extensions/controllers/sandboxclaim_controller.go#L1505) · [新建 Sandbox 的归属](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/extensions/controllers/sandboxclaim_controller.go#L2093) · [Pod 的归属](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/controllers/sandbox_controller.go#L2037) · [Kubernetes 级联删除](https://kubernetes.io/docs/concepts/architecture/garbage-collection/#cascading-deletion)
