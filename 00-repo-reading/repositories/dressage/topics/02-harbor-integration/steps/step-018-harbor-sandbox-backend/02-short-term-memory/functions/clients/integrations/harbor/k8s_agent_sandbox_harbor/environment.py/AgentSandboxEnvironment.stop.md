# AgentSandboxEnvironment.stop · 取回本次 Trial 的句柄，按 delete 保留或释放 Claim

[Step 018 阅读表 · 当前 [3.2]](../../../../../../../01-scope.md#backend-stop) · [上一步怎样取得句柄](AgentSandboxEnvironment.start.md) · [stop 源码，第 323–349 行](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L323-L349)

**[3.2] 上一步领到了沙箱，这一步只追它的句柄。**

```python
# start 成功时，环境实例记住了本次领取
self._sandbox = await clients.sandbox_client.create_sandbox(...)
```

现在这道题评完了。Harbor 只传一个 `delete` 开关，后端怎样找到刚才领的沙箱？首次独立阅读于 Step 018。

## LLM 整理：使用场合、具体内容与心智模型

1. **使用场合**　沿用 `regex-log` 的共享环境例子。verifier 已用完 Pod，Harbor 进入 `_stop_agent_environment()`。
2. **具体内容**　后端放下执行通道，取回本次领取的句柄，按配置保留或请求删除这份 Claim。
3. **建议构建的心智模型**

   > `start` 记住**领的是哪一个**。`stop` 拿回同一个句柄，`delete` 告诉它**这次要不要删**。

4. **调用代码**　Harbor 确认需要停止后，在 `asyncio.shield` 中等待下面这个调用。v0.18.0 默认 `delete=True`。[Harbor 停止委派](https://github.com/harbor-framework/harbor/blob/v0.18.0/src/harbor/trial/trial.py#L1140-L1148) · [配置默认值](https://github.com/harbor-framework/harbor/blob/v0.18.0/src/harbor/models/trial/config.py#L170)

   ```python
   self.agent_environment.stop(delete=self.config.environment.delete)
   ```

## 本场景的输入与输出

### ① 句柄在哪里？② 哪一行决定保留？③ 哪一行请求删除？

先走一次默认路径：`start` 成功，`self._sandbox` 有值，Harbor 传入 `delete=True`。下面保留源码的判断顺序，省略日志、重试和异常处理。

```python
async def stop(self, delete: bool) -> None:
    # ① 放下执行通道，把本次领取的旧句柄留在局部变量 sandbox
    self._transport = None
    sandbox, self._sandbox = self._sandbox, None

    # ② 两种提前结束：没有句柄可处理，或者配置要求保留现场
    if sandbox is None:
        return
    if not delete:
        return                                 # 源码先记录 Claim 名和 namespace

    # ③ 有句柄且 delete=True：通过 SDK 请求删除这一份 Claim
    await asyncio.shield(sandbox.terminate())  # 原源码在重试循环的 try 内执行
    return
```

**把这个例子代入代码。** ① 执行完，`self._sandbox` 已清空，但局部变量 `sandbox` 仍握着原句柄。因此第一个 `if` 跳过；传入的是 `True`，第二个 `if` 也跳过。执行到③，SDK 才收到删除本次 Claim 的请求。共享预热池继续供其他 Trial 使用。

**如果想保留现场，只改一个输入。** 同一次领取传入 `delete=False`，①照常发生，②在 `if not delete` 处返回。实例字段同样清空，集群中的 Claim 这次被保留。这也解释了为什么只看 `self._sandbox is None` 无法判断沙箱是否已释放。

**③ 下钻。** [AsyncSandbox.terminate 函数卡](../../../../python/agentic-sandbox-client/k8s_agent_sandbox/async_sandbox.py/AsyncSandbox.terminate.md)。 在 SDK 的 `AsyncSandbox.terminate` 里，`await self.k8s_helper.delete_sandbox_claim(self.claim_name, self.namespace)` 用句柄上的名字和命名空间定位本次 Claim。删除调用成功后才清空 `claim_name`，失败则留下名字供重试。这里等到 Kubernetes 删除请求返回；对应 Pod 何时消失还要观察集群。[terminate 第 272–297 行](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/python/agentic-sandbox-client/k8s_agent_sandbox/async_sandbox.py#L272-L297) · [提交删除请求](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/python/agentic-sandbox-client/k8s_agent_sandbox/async_k8s_helper.py#L417-L439)

**返回 Harbor** 时，正常返回值是 `None`。Harbor 设置停止标记，之后 `_finalize` 再走到停止入口时会先检查它。[Step 016 · 为什么再次调用停止](../../../../../../../../step-016-cancellation-and-retries/02-short-term-memory/functions/harbor/trial/trial.py/Trial._finalize.md)

## 我的直接表述

> 否则这个pod是否会一直留在这里呢？

本轮表示已大致理解，随后提出希望继续读这张卡。尚无对三个分支的逐项复述。

## 尚不清楚

实际运行时这次 Claim 和绑定 Pod 何时消失，仍待集群验证。[返回 Step 018 阅读表](../../../../../../../01-scope.md#32-阅读顺序与入口)

## 来源与验证

**回查删除失败时**，后端遇到普通异常最多尝试三次，耗尽后记录错误。等待被取消时，`shield` 保护已经发起的终止操作，取消从后端方法继续传播。Harbor 在异常路径也会设置停止标记；要确认实际回收，需要查看对应 Claim 和 Pod 的集群状态。[后端错误处理](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L334-L349) · [Harbor 停止标记](https://github.com/harbor-framework/harbor/blob/v0.18.0/src/harbor/trial/trial.py#L1140-L1161)

Harbor 调用方按 v0.18.0 核对，后端按 PR #2125 的固定提交 `c00d77bd` 核对。`regex-log` 用来说明一条调用路径，两者组合运行的结果仍待实测。[Harbor 停止委派](https://github.com/harbor-framework/harbor/blob/v0.18.0/src/harbor/trial/trial.py#L1140-L1161) · [Agent Sandbox 适配器](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L323-L349)
