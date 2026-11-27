# Trial._start_agent_environment · 等本次 Trial 的环境可用

源码定位：Harbor v0.25.0，`trial.py:1853`。首次接触与最近个人表述见 Step 013；Step 018 调取本卡，补充 Agent Sandbox 文档场景。

## LLM 整理：使用场合、具体内容与心智模型

1. **使用场合**：Trial 已取得后端实例，准备阶段需要启动它。
2. **具体内容**：传入 force_build，按已配置的时限等待；启动超时时向上报告环境启动超时。
3. **建议构建的心智模型**

   > 工厂交回一个对象。Trial 此刻等的是这个对象把环境准备到可以使用。

4. **调用代码**（`Trial._setup_agent_environment`）

   ```python
   await self._start_agent_environment()
   ```

## 本场景的输入与输出

### ① Harbor 调用谁，等多久？

```python
async def _start_agent_environment(self) -> None:
    try:
        await asyncio.wait_for(
            self.agent_environment.start(  # 对工厂刚交回的实例调用具体后端的 start
                force_build=self.config.environment.force_build
            ),
            timeout=self._environment_build_timeout_sec,  # Harbor 限定等待时间
        )
    except asyncio.TimeoutError as exc:
        raise EnvironmentStartTimeoutError(
            f"Environment start timed out after {self._environment_build_timeout_sec} seconds"
        ) from exc
```

### ② 在这句 await 里，Agent Sandbox 要做到什么？

沿用官方示例「What runs where」的左右布局，裁剪到 `regex-log` 的一次启动。左栏是 Harbor 所在的运行进程，右栏是 Kubernetes 集群中的真实资源。[查看官方完整图](https://github.com/kubernetes-sigs/agent-sandbox/blob/main/examples/harbor-terminal-bench/README.md#what-runs-where)

```text
Harbor 运行进程                         Kubernetes 集群 / harbor namespace
──────────────────────────────────     ────────────────────────────────────
Trial 持有 AgentSandboxEnvironment      按题目的 Pod 规格复用
  └─ await environment.start(...)        SandboxTemplate   regex-log 镜像，1 CPU / 2 GiB
       │                                 SandboxWarmPool   预热副本数为 0 或 N
       │
       ├─ 为本次 Trial 申请环境 ──────→  SandboxClaim      每次 Trial 各有一个
       │                                   └─ Sandbox
       │                                        └─ Pod     这次任务的容器
       │
       └─ start 返回，Trial 继续 ←─────  Claim Ready，且容器已能接受 exec
```

**读图时分清两种归属**：同一道题再跑一次，规格相同就能复用上方的模板和池；下方是新 Trial 自己的 Claim。池里有匹配的预热 Pod 时可以直接绑定，预热副本数为零时按需创建。两条路最后都回到左栏同一个等待位置。[官方单次 Trial 示例](https://github.com/kubernetes-sigs/agent-sandbox/blob/main/examples/harbor-terminal-bench/README.md#how-one-trial-works)

### ③ 等待结束，控制权交回哪里？

正常路径返回 `None`。上层在 `finally` 里记录结束时间，随后 `Trial._prepare` 继续 Harbor 自己的健康检查。若等待超时，上层同样记录结束时间，启动异常继续向上传递。此处没有观察到后端资源的清理结果。

## 我的直接表述（原话）

> 简单来说就是通过这里这个函数来完成后端沙箱的构建是我的理解 那么是否适合看一下个部分了呢？

这次把“完成构建”定位到两处：Harbor 负责发起并等待；后端负责让本次 Trial 取得能执行命令的环境。历史提问与 Docker 示例保存在 [Step 013 原卡](../../../../../../step-013-harbor-kubernetes-environment/02-short-term-memory/functions/harbor/trial/trial.py/Trial._start_agent_environment.md)。

## 具体后端怎样找回这一次领取？

从此处进入 [[3.1] AgentSandboxEnvironment.start 函数卡](../../../clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py/AgentSandboxEnvironment.start.md)，按领取和绑定两步读源码。

已定位 [上游 PR #2125](https://github.com/kubernetes-sigs/agent-sandbox/pull/2125) 的实现。所核对的 main 文件树（820a382b）含示例，适配器代码来自 PR 提交 c00d77bd。

- [claim_name](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L241-L243) 根据前缀与 session_id 生成名字；请求同时指定 namespace。
- [start 保存 SDK 句柄](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L275-L291)：create_sandbox 成功返回后写入 self._sandbox。若这次创建调用抛出异常，代码按 Claim 名和 namespace 尝试删除，再传播异常。
- [绑定 Pod](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L292-L299)：通过句柄取 Pod 名，用它构造 self._transport，后续命令和文件操作走这个通道。
- [stop 取回句柄](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L323-L349)：清空本地 transport，将 self._sandbox 移入局部变量；delete 为真时调用 sandbox.terminate()，为假则保留 Claim。

## 尚不清楚

真实集群上的删除结果与故障恢复仍待验证。上述结论来自 PR 源码静态核对；Harbor 自身的调用依据 v0.25.0。
