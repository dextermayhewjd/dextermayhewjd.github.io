# OracleAgent.run · 上传并执行题目自带的参考解法，检查命令退出码

> [!IMPORTANT]
> **为什么用 oracle？这是一次接入冒烟测试。** 官方 kind 示例选用题目作者已经写好的参考解法，固定解题方式，先验证 Harbor 能否通过 Agent Sandbox 跑完一道题。沙箱启动成功只是第一关。
>
> **整次试跑**：启动沙箱 → **上传参考解法、执行 solve.sh（本函数）** → verifier 运行测试并给分。
>
> `OracleAgent.run` 检查的是脚本退出码；verifier 根据任务结果评分。这个冒烟用例固定使用参考解法，评估模型独立解题能力时才换成模型 Agent。

Step 018 [3] 首次单独展开。源码为 Harbor v0.25.0，示例采用官方 Terminal-Bench 的 Linux 单步任务 `regex-log`。[函数源码](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/agents/oracle.py#L83-L159)

## 为什么这条路径一开始就有参考解法？

Trial 先选好任务，把题目文本作为 `instruction` 参数传给本次 Agent 的 `run`。这是方法调用；下图中的“上传”特指后来向沙箱传送目录。

```text
Trial 传入 instruction 和已就绪的 environment
  ├─ 模型 Agent：根据题目执行操作，产生自己的解题结果
  └─ oracle（本卡）：找到随题提供的 solution/ → 上传 → 执行 solve.sh
                       ↓ 两条路线各自完成做题阶段
                 verifier 运行测试，检查留下的结果
```

Oracle 在这里扮演已知参考解法的执行者。`instruction` 也传到了它的 `run`，但这段实现从任务目录寻找脚本。运行结束后还要经过评分；参考脚本正常退出并不能保证测试通过。

## LLM 整理：使用场合、具体内容与心智模型

1. **使用场合**：环境已就绪，Harbor 选了 oracle agent，用题目自带的参考解法完成任务。
2. **具体内容**：找到本题的解法目录与脚本，上传选中的文件，执行脚本并记录执行信息。
3. **心智模型**

   > `solution/` 从 Harbor 这一侧进入本次 Trial 的容器；`solve.sh` 在该容器里执行。
4. **调用代码**：在正常执行分支，Trial 取 `run = running_agent.run`，随后等待下面这个调用。本例的 `run` 对应 `OracleAgent.run`。[Trial 调用现场](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L757-L775)

   ```python
   run(
       instruction=instruction,
       environment=self.agent_environment,  # 本次 Trial 已启动的后端实例
       context=target.agent_result,
   )
   ```

## 本场景的输入与输出

### ① file_filter 从 solution/ 筛出要上传的解法文件

```python
solution_dir, solve_path = self._resolve_solution_paths()  # 本例：solution/ 与 solution/solve.sh
# 此前已检查 solve_path 存在
self._task.file_filter.require_included(solve_path)   # 若 .harborignore 排除了必需脚本则报错
selection = self._task.file_filter.select(solution_dir)  # ① 筛文件：得到上传清单
```

### ② upload_dir 把选中的文件传到容器的 /solution

```python
with selected_directory(selection) as source_dir:
    await environment.upload_dir(                # ② 上传：从 Harbor 侧复制到容器
        source_dir=source_dir,                   # Harbor 侧选中的参考解法文件
        target_dir=str(env_paths.solution_dir),  # Linux 容器内：/solution
    )
```

读到这里，容器里已经有 `/solution/solve.sh`。接下来构建命令时要用这个**容器内路径**。

### ③ exec 在同一容器运行 solve.sh，Oracle 检查退出码

```python
command = build_execution_command(
    container_solve_path,                 # 本例：/solution/solve.sh
    stdout_path=container_oracle_log_path,
    task_os=task_os,
)
# 中间按需 chmod，并准备超时和环境变量
with environment.scoped_exec_env(solution_env):
    result = await environment.exec(       # ③ 执行：在同一环境运行解法，取得命令结果
        command=command,                  # 执行参考解法的这一次 exec
        env={"DEBIAN_FRONTEND": "noninteractive"},
        timeout_sec=timeout_sec,
    )
```

**读到 `result` 就抓住了本步的交接。** 它是这次命令执行的结果，由 oracle 检查 `result.return_code`，非零时写入 `exit-code.txt`。`OracleAgent.run` 自身正常返回 `None`；题目评分随后由 verifier 完成。

例如，脚本正常退出却写错了目标文件，`result.return_code` 可以是 0，后续测试仍可能失败。

**为什么筛 solution？** 进入 OracleAgent.run 时 Trial 已经选好题目。`select(solution_dir)` 只选择这道题随附的参考解法文件，供 oracle 执行。若要判断评测是否隔离，回到 SingleStepTrial._run_verifier 看 shared / separate 分支。独立评测环境接收已收集的任务产物；Slime 的 SWE-bench 示例则传模型生成的 patch 到新沙箱，应用后再跑评测脚本。在 SWE-bench 路径中，第二个沙箱应用提交的 patch、运行评测方准备的 eval.sh，再按报告的 resolved 字段给分。脚本可以承担测试职责；判断它是在做题还是在评分，要看谁提供脚本、它检查什么，以及评分器采信哪个结果。

## 我的直接表述

本轮要求把官方例子单独做成函数卡，并标出该关注什么。尚无对此函数执行过程的个人复述。

## 尚不清楚与回查位置

若想知道两次调用如何命中同一个 Pod，回到 scope 的 **[3.1]** 看后端保存的 `_transport`。若想知道容器何时释放，接 **[3.2]** 的停止调用。[返回 Step 018 阅读表](../../../../../01-scope.md)

## 来源与验证

函数与调用现场已按 Harbor v0.25.0 本地源码核对。官方示例说明 oracle 在 Agent Sandbox 上传参考解法并执行脚本，本轮未运行该 Trial。[官方用例对应段落](https://github.com/kubernetes-sigs/agent-sandbox/blob/820a382b8c3bf07a0eb266a6f2c750ddf268f295/examples/harbor-terminal-bench/README.md#L43-L44)
