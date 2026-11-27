# Step 018 · Harbor 怎样取得并使用 Agent Sandbox

## 1. 阅读目标

跟随一个 Trial，看谁选择环境、谁保存本次沙箱的句柄、谁决定停止时机，以及谁实际释放 Claim。最后能指出哪些操作已有实现，哪些需要适配，哪些行为需要实测。Harbor 源码基线为 v0.25.0（fdba28fc）；停止调用另已核对 Dressage 锁定的 Harbor v0.18.0。具体沙箱实现取自上游 PR #2125 的 c00d77bd，三者的组合运行仍待验证。

## 2. 入口与前情

| 之前读到哪里 | Step 018 从那里接什么 |
|---|---|
| [Step 010 · Dressage 发起 Harbor Job](../step-010-harbor-rollout-entry/01-scope.md) | 取本轮 Job 的环境配置，接到 Harbor 工厂选类。 |
| [Step 013 · 启动交接](../step-013-harbor-kubernetes-environment/02-short-term-memory/functions/harbor/trial/trial.py/Trial._start_agent_environment.md) · [Step 013 · 环境停止接口](../step-013-harbor-kubernetes-environment/01-scope.md#environment-stop-contract) | 读 BaseEnvironment.stop 的 delete 参数，回本步看具体实现。 |
| [Step 015 · 正常评测](../step-015-harbor-results-and-samples/01-scope.md#verifier-entry) | 看 verifier 是否还需要原环境，回本步看停止委派。 |
| [Step 016 · 取消后的共同收尾](../step-016-cancellation-and-retries/01-scope.md#trial-finalize) | 看 _finalize 为什么再次调用停止入口，回本步看适配器如何处理句柄。 |


## 3. 核心骨架

### 3.1 整体位置

读图时看两种标记。**Step 编号**标在关键函数旁，说明在哪一步读过这项职责；**方括号编号**对应本步 3.2 阅读表。连续几行属于同一段时合并标注，换到另一步才重新标。

```python
Slime rollout hook → Dressage generate_rollout_harbor_sync（API 评估也可从 Job 进入）
  → _run_harbor_rollout → _run_round → _run_partition              Step 010 · Dressage 发起 Job
    → _temporary_job_config → _CREATE_JOB → plugin.on_job_start → Harbor Job.run
      → TrialQueue → 创建 Trial                                    Step 012 · 配置变成 Trial
        → _init_agent_environment        Step 013 · Trial 取得环境对象
          → create_environment_from_config                         [1] 选择环境类
            → 外部类分支：import_class → 构造实例交回 Trial             [1.1] 类从哪里来
      → Trial.run                                                  Step 011 · 正常生命周期
        → _prepare → _start_agent_environment → environment.start   Step 013 → 本步 [2] · 等待环境就绪
          → 适配器创建 Claim，保存 _sandbox，按 Pod 名绑定 _transport [3.1] 句柄来路
        ├─ try：SingleStepTrial._run()                             Step 011 · 单次 Trial 的执行顺序
        │   ├─ _run_agent()                                        Step 014 · Harbor 委派 Agent 执行
        │   │   └─ OracleAgent.run()                               [3] 本步冒烟用例的参考解法
        │   ├─ _upload_agent_logs()                                Step 015 · 日志与产物
        │   ├─ _collect_artifacts(...)
        │   ├─ _stop_agent_environment()     仅 SEPARATE：评测前停
        │   ├─ _run_verifier()               两种模式都在这里评测   Step 015 · 评测
        │   └─ _stop_agent_environment()     仅 SHARED：评测后停   Step 011 · 正常路径的停止时机
        │       └─ AgentSandboxEnvironment.stop(delete)            Step 018 [3.2] · 未标记停止时，按 delete 处理 Claim
        ├─ except：SingleStepTrial._recover_outputs()              Step 016 · 取消或失败后恢复
        │   ├─ _sync_agent_output(...)
        │   ├─ _collect_artifacts(...)
        │   └─ _stop_agent_environment()
        └─ finally：Trial._finalize()                              Step 016 · 共同收尾
            ├─ try 中 _close_bridge()，其 finally 中 _stop_agent_environment()
            ├─ 设置 finished_at，写 result.json
            └─ _emit(TrialEvent.END) → Dressage 插件收尾
    ← JobResult → plugin.on_job_end → 结果转换                      Step 015 · Job 结果转 Sample

[4] 验证位置：沿同一次 Trial 对照命令结果、产物和停止后的集群资源状态（待实测）。
```

**当前沿 SHARED 分支读。** `_collect_artifacts`、`_stop_agent_environment` 和 `_run_verifier` 都由 `SingleStepTrial._run` 直接调用。树中同一缩进表示同一调用者，上下顺序表示先后；两处 stop 各有模式条件，一次正常 Trial 只走其中一处。图按 Harbor v0.25.0 裁剪；Dressage 锁定的 v0.18.0 也有这两个停止位置，该版的 `_finalize` 直接调用停止方法。[正常路径 v0.25.0](/home/hongshi/projects/harbor/src/harbor/trial/single_step.py:37) · [正常路径 v0.18.0](https://github.com/harbor-framework/harbor/blob/v0.18.0/src/harbor/trial/single_step.py#L38-L55) · [共同收尾 v0.18.0](https://github.com/harbor-framework/harbor/blob/v0.18.0/src/harbor/trial/trial.py#L386-L390)

**图中在 SHARED 处展开一次，其他停止位置也调用同一个 Harbor 方法。** Harbor 的停止方法检查标记后，通过 `Trial.agent_environment` 委派给后端实例的 `stop(delete)`。该实例用 `_sandbox` 找到本次领取。Dressage 插件在 END 关闭的是模型访问路由。

### 3.2 阅读顺序与入口

**本轮源码读到 [3.2] 即可收束。** SDK 用 Claim 名和 namespace 提交删除请求；[4] 留待核对同一次 Trial 的 reward 以及 Claim、Pod 的实际状态。想回查 Harbor 调用时机，可用上方“入口与前情”中的旧步骤链接。

| 阅读顺序与问题 | 从哪里进入 | 读到哪里停、返回哪里 |
|---|---|---|
| [1] 回看 · 配置怎样选出具体的环境对象？ | [EnvironmentFactory.create_environment_from_config 函数卡](02-short-term-memory/functions/harbor/environments/factory.py/EnvironmentFactory.create_environment_from_config.md) | 顺着 import_path 看加载类、调用构造器和返回实例。回到 Trial，区分取得 Python 对象与等待沙箱可用。v0.25.0 的外部类入口要求关闭 stream 模式。 |
| [1.1] 下钻 · 配置字符串怎样变成类？ | [import_class 函数卡](02-short-term-memory/functions/harbor/utils/import_path.py/import_class.md) | 按名字导入模块、取出对象、检查它是类。读完接工厂卡 ②.2 的 return，看到实例交回 Trial，再进第 2 项。 |
| [2] 已定位 · Trial 调用 start 后等什么？ | [Trial._start_agent_environment 函数卡](02-short-term-memory/functions/harbor/trial/trial.py/Trial._start_agent_environment.md) | 读到已有实例的 start 正常完成，返回 Trial._prepare。具体后端怎样保存领取结果见 [3.1]。 |
| [3.1] 已讨论正常路径 · 创建 Claim 后，句柄和 Pod 通道存在哪里？ | [AgentSandboxEnvironment.start 函数卡](02-short-term-memory/functions/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py/AgentSandboxEnvironment.start.md) | 在 Agent 运行前看 start 的两处赋值：_sandbox 保存领取结果，_transport 绑定 Pod。读完接 [3] 的上传和执行。 |
| [3] 冒烟测试 · 为什么先用 oracle 跑一道题？ | [OracleAgent.run 函数卡](02-short-term-memory/functions/harbor/agents/oracle.py/OracleAgent.run.md) | 用已知参考解法验证接入链路：启动 → 上传 → 执行 → 评分。本卡只读上传和执行。执行通道来自 [3.1]，评测与释放接 [3.2]。 |
| [3.2] 已读到删除请求 · 后端 stop 怎样用已有句柄保留或释放本次 Claim？ | <a id="backend-stop"></a>[AgentSandboxEnvironment.stop 函数卡](02-short-term-memory/functions/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py/AgentSandboxEnvironment.stop.md) → [AsyncSandbox.terminate 函数卡](02-short-term-memory/functions/clients/python/agentic-sandbox-client/k8s_agent_sandbox/async_sandbox.py/AsyncSandbox.terminate.md) · [② Kubernetes 删除入口](02-short-term-memory/functions/clients/python/agentic-sandbox-client/k8s_agent_sandbox/async_sandbox.py/AsyncSandbox.terminate.md#claim-delete-api) | 从 start 留下的句柄读到 terminate()。能指出哪一行清空本地字段、哪一行请求删除本次 Claim，就回到 [4] 的验证位置。 |
| [4] 哪里还需要适配或验证？ | [既有接入研究](../../../../references/agent-sandbox-harbor-integration-research.md) | 对照一个固定任务的命令结果、产物回收和停止语义，标明源码已有支持、版本差异与待实测行为，再决定代码改动。 |

**本轮怎么取舍**：已讨论 [3.1] 的 `_sandbox → get_pod_name() → _transport`。然后用已读的 [3] 对上这个 Pod，评分只回顾 [Step 015 的 Verifier.verify](../step-015-harbor-results-and-samples/02-short-term-memory/functions/harbor/verifier/verifier.py/Verifier.verify.md) 如何交出 reward。到 [3.2] 重点读后端怎样取回同一个句柄并 terminate；Harbor 启动包装已在 Step 013 看过，取消与 finally 已在 Step 016 看过，出现对应疑问时再回查。读通到 stop 算本轮源码主线收束。[4] 的运行证据要在 Agent Sandbox 后端单独取得：同一 Trial 有评测结果，且删除模式下该 Trial 的 Claim 和绑定的 Pod 已消失；预热池保有其他 Pod 属正常供给行为。

**从 [3] 回看真实模型 Trial**：2026-11-17 已运行的 hello-world 使用 Harbor 0.18.0、Docker、Claude Code 和 MiniMax。打开同一次 Trial 的[轨迹](/home/hongshi/projects/agent-api-integration/outputs/harbor-minimax-claude-smoke/jobs/hello-world-claude-minimax/hello-world__dMem5H7/agent/trajectory.json)：step 1 给出创建 hello.txt 的指令，step 2 的 Write 工具调用给出目标路径与内容。随后读[评分文件](/home/hongshi/projects/agent-api-integration/outputs/harbor-minimax-claude-smoke/jobs/hello-world-claude-minimax/hello-world__dMem5H7/verifier/reward.txt)，值为 1。这个基线来自 Harbor Job 入口；Agent Sandbox 后端与 Slime 发起路径的实测另行核对。
