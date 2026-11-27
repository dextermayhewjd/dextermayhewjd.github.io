---
title: "003 · 从代码补丁到评测奖励"
weight: 4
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
- **本步问题**：Step 002 得到的代码补丁，怎样在独立环境中接受评测，并返回奖励 `reward` 和补丁应用状态 `applied_cleanly`？
- **阅读范围**：选用 `scaleswe → eval_cmd` 场景，读清环境准备、补丁应用、命令评分和结果返回，到评测结果交回 `_generate` 为止。

### 2. 指挥官函数

- **整体位置**：主流程取得 `diff_text` 并离开执行沙箱后，由 `_generate` 调用 `swe.run_evaluation`，进入独立评测。
- **本步指挥官**：`examples/coding_agent_rl/swe.py` 中的 [_grade_scaleswe（304–340 行）](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L304-L340)；从 [run_evaluation（290–298 行）](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L290-L298)的协议分派进入。
- **选择理由**：它串联评测环境、补丁应用、评分命令和结果封装，可以围绕它看清奖励怎样产生、结果怎样返回。

### 3. 给出真正干活的核心骨架

#### 3.1 继承整体骨架，定位第 6 项

沿用 Step 0 的 `evaluation=False` 正常路径。下面是教学裁剪，参数通常用 `...`，保留与补丁来路相关的 `baseline`；配置、前置检查、追踪、日志及外层异常清理暂时折叠。

```python
adapter.open_session(...)                              # 1. 登记本次会话
async with boot_agent_sandbox(...) as sb:                # 2. 启动执行沙箱
    baseline = await swe.prepare_workspace(...)         # 3. 准备工作区，保存初始快照
    agent_exit_code = await harness.run(...)             # 4. 运行 CLI，等待结束
    # CLI 运行期间通过 HTTP 进入 Step 1 的 _run_turn
    agent_metrics = await harness.collect_metrics(...) # Step 002 · 取得运行统计
    diff_text = await swe.git_diff(sb, ..., baseline)     # 5. 提取工作区补丁

reward, applied_cleanly = await swe.run_evaluation(...)  # 6. 本步 · 在独立沙箱评测补丁
samples = await adapter.finish_session(...)              # 7. 导出训练样本
...  # 附加结果与截断状态；最终还有会话清理
return samples
```

离开执行沙箱以后才进入评分。多轮请求的轨迹已经记录在 manager；本步接收任务信息与 `diff_text`。运行统计另交给后续样本记录和状态处理。

#### 3.2 接住补丁，补齐评测所需的任务信息

- **上一步交来什么**：`diff_text`，是 Step 002 提取的代码补丁，说明“改了什么”。
- **评测还需要什么**：`md`，是一份任务信息字典，说明“在哪个环境、按什么规则检查”。

`md` 在 CLI 启动前已准备好，`diff_text` 在 CLI 结束后取得；这里回查 `md`，补齐评测输入的含义。

下面是 `calc.py` 场景的教学字段节选。镜像名为占位，假设镜像中已有仓库与测试，未运行真实环境：

```python
md = {
    "protocol": "scaleswe",          # 交给哪一类评分器
    "image": "teaching/calc:v1",     # 新评测环境从哪份镜像开始
    "workdir": "/workspace/repo",    # 新评测环境中的仓库目录
    "grading": {                    # 评分设置
        "eval_cmd": "python -m pytest -q tests/test_calc.py",  # 用什么命令检查
    },
}
```

- **接下来交给谁**：`md` 与 `diff_text` 一起交给 `run_evaluation`；它按 `protocol` 选择评分器，本例进入 `_grade_scaleswe` 使用这些环境信息和评分设置。

需要看这份字典怎样整理出来时，回查 [_metadata_scaleswe 函数卡片](#card-_metadata_scaleswe)，再回到评分入口①。

#### 3.3 局部执行骨架

先在评分入口保留分派关系。以下裁剪自 `swe.py:296–298`，调用参数省略：

```python
if md.get("protocol") == PROTOCOL_SWEBENCH:
    return await _grade_swebench(...)   # 本步只定位，脚本与报告解析暂不展开
return await _grade_scaleswe(...)       # 本例 protocol 为 scaleswe
```

然后进入 `_grade_scaleswe`。下列代码只展示本例的 `eval_cmd` 路径；其他评分材料的分支和无评分材料的提前返回暂时折叠。保留补丁失败出口，因为它直接影响结果含义。

```python
# examples/coding_agent_rl/swe.py:320–340，教学裁剪
async with _evaluation_sandbox(...) as ev:         # 取得并使用新评测环境
    with trace_span(..., "evaluation_prepare", record_error=False):
        await agent_sandbox.ensure_agent_user(...) # 准备用户、权限与 Git 设置
        applied = await _apply_diff(...)           # 把 diff_text 应用到该环境
        if not applied:
            return EvalResult(0.0, False)
    with trace_span(..., "evaluation_tests", record_error=False):
        r = await _run_eval_cmd(...)               # 本例：执行指定评分命令
    return EvalResult(r, True)                     # 先形成结果，退出环境后交回
```

`_evaluation_sandbox` 在进入时调用 `create_sandbox` 选择对象，再等待其 `__aenter__` 并交出 `ev`；使用期结束后调用同一对象的 `__aexit__`。创建与清理的追踪位于这个包装内部。这里先看交付、使用和退出的时机，后端的连接与执行机制保持接口边界。

准备和测试阶段的追踪范围以上述真实嵌套为准。`trace_span` 的既有模型可从 [Step 001 卡片](/projects/source-reading/slime/step-001/#card-trace_span)唤起；完整追踪传播与导出仍留在后续专题。

#### 3.4 每次读哪一段，读到什么程度

这张图是本次校准的阅读导航，指明下一处如何进入与返回；它不表示所有新版细节已经读懂。先在 3.2 补齐最小输入例子，再看评分分派，随后沿选定编排逐项补齐。图中 `swe.py` 指 `examples/coding_agent_rl/swe.py`。

```text
先看 3.2：接住 diff_text，认识最小 md 字典；其余参数先看用途
   └─ get_metadata → _metadata_scaleswe              swe.py:86–120
      对照原始 Sample 属性与返回字典，只补清本例的输入来源
    ↓
① run_evaluation                                     swe.py:290–298
   看清：md + diff_text + 时间预算 → 选择 grader → EvalResult
   └─ 对照小例子，先确认 protocol 怎样选择评分器
    ↓
② _grade_scaleswe                                    swe.py:304–340
   先看：本例如何把环境、补丁和命令评分串起来
    ↓ 遇到环境入口，局部回查
③ _evaluation_sandbox                                swe.py:278–287
   ├─ create_sandbox                                 coding_agent_rl/sandbox.py:8–16
   │  看清后端选择；具体实现先按进入、退出接口理解
   └─ 接住 ev，返回 _grade_scaleswe:322
    ↓
④ ensure_agent_user                                  slime/agent/sandbox.py:409–420
   看清：同一个 ev 上准备用户、权限与 Git 设置
   └─ 返回 _grade_scaleswe:329
    ↓
⑤ _apply_diff                                        swe.py:352–366
   看清：先写补丁文件，再执行应用命令 → applied
   └─ 返回 330–331 判断：失败则结束；成功才继续评分
    ↓ 成功路径
⑥ _run_eval_cmd                                      swe.py:394–418
   看清：命令 + 执行用户 + 时间预算 → 退出码 → r
   └─ 先读短命令路径，再定位长命令分支，返回 340
    ↓
⑦ 回到 _grade_scaleswe：形成 EvalResult
   → 离开 _evaluation_sandbox，等待环境退出处理
   → 经 run_evaluation 返回 _generate:301
```

| 观察点与材料 | 本处看清什么就停 | 读完回到哪里 |
| --- | --- | --- |
| 输入来源 [_metadata_scaleswe](#card-_metadata_scaleswe) | `Sample` 的原始信息怎样整理为 `md`，重点看镜像、目录、问题描述和 `grading.eval_cmd` | 接回①，使用这份字典和 `diff_text` 进入评分 |
| ① [run_evaluation](#card-run_evaluation) | `md` 如何选择 grader，`trace` 怎样向下传递，共同返回的两个字段是什么。[run_evaluation 源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L290-L298) | 进入②；最终返回 `_generate:301` |
| ② [_grade_scaleswe](#card-_grade_scaleswe) | 先看环境、准备、评分、返回的组织；保持本例 `eval_cmd` 边界。[_grade_scaleswe 源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L304-L340) | 遇到 `320` 的环境入口，去③ |
| ③ [_evaluation_sandbox](#card-_evaluation_sandbox) | 选择对象、进入并交出 `ev`、退出时回收的边界；后端内部先不下钻。[create_sandbox 源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/sandbox.py#L8-L16) | `_grade_scaleswe:322` 使用 `ev`；到⑦再回看退出 |
| ④ [ensure_agent_user](#card-ensure_agent_user) | 准备哪些基础条件，`emulates_root` 怎样影响目录归属处理；`exec` 先按接口理解。[ensure_agent_user 源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/sandbox.py#L409-L420) | 返回 `329`，把同一 `ev` 交给补丁应用 |
| ⑤ [_apply_diff](#card-_apply_diff) | 补丁文本、临时文件与真实工作区修改怎样交接；核对新路径和应用顺序。[_apply_diff 源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L352-L366) | `330–331` 根据 `applied` 决定是否继续 |
| ⑥ [_run_eval_cmd](#card-_run_eval_cmd) | 先看指定用户执行短命令及退出码评分；再定位超长命令如何转为脚本，不在此展开全部 shell 处理。[_run_eval_cmd 源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L394-L418) | `340` 接住分数 `r`，进入⑦ |
| ⑦ [EvalResult 与环境退出](#card-_grade_scaleswe-result) | 结果形成后先完成上下文退出，再向调用方交回；区分补丁失败、命令非零和异常传播。[结果与退出](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L278-L298) · [EvalResult](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L79-L83) | `_generate:301` 接住 `reward, applied_cleanly`，本步收束 |

每次从当前观察点局部下钻，看清所需交接后返回。上述导航跨越多次观察，不要求从 `run_evaluation` 一次追到底；后端 SDK、shell 解析和追踪内部不成为本轮的全链前置。

#### 3.5 环境部分需要读到多深

沿用已确认的评测主线，本步先掌握调用环境所需的关系。此前运行方式的讨论保留在 运行环境讨论，其中原后端说明按当时版本理解。

| 深度 | 具体内容 |
| --- | --- |
| 本步读清 | grader 分派与共同返回值；主例怎样取得新环境、应用补丁、执行命令、取得退出码并返回奖励；正常和异常退出时调用谁做环境收尾 |
| 本步知道边界 | 环境由工厂选择；`exec` 返回退出码、stdout、stderr，文件操作改变环境工作区；评分协议不决定底层部署，E2B 旧卡只对应其分支 |
| 后续单独展开 | 具体后端的创建与就绪、并发与资源限制、网络和文件访问、日志、取消与回收；|
| 遇到问题再深入 | SDK 连接池与重试、容器或虚拟机运行时内部、gVisor / Kata / Firecracker 的实现；不要求本步逐个掌握所有方案 |

**停止条件**：能够连续说明“任务信息与补丁 → 选择评分器 → 新环境中的准备与测试 → `EvalResult` 回到调用方”，并区分两个结果字段及关键失败含义。奖励与轨迹怎样导出为训练样本，接回已有 Step 004；新版内部细节待对应步骤校准。

### 版本说明

- **源码基准**：`18868a79b0b083a093798a94ed0f8cb4f71b9c14`；本页入口、骨架和源码行号按此版本校准。
- **本轮卡片**：`02` 的 `_metadata_scaleswe`、`_evaluation_sandbox`、`ensure_agent_user`、`_apply_diff`、`_run_eval_cmd`、`_grade_scaleswe` 和 `run_evaluation` 卡片使用本版本，见函数索引。
- **历史证据**：两张 E2B 卡片的实现经核对未变，保留原版本证据；`03` 继续保留累计快照。

{{< step-reading-panes overviewCalls="_generate" stage="6. 本步" tables="0" aliases="swe.run_evaluation=run_evaluation,EvalResult=card-_grade_scaleswe-result" flow="slime/topics/01-coding-agent-rl/steps/step-003-swe-evaluation" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-_metadata_scaleswe"><code>_metadata_scaleswe</code></summary>

[`examples/coding_agent_rl/swe.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L92-L120)

**使用场合**　`_generate` 准备一次任务时调用 `get_metadata`；当前采用 `scaleswe` 场景，后者进入 `_metadata_scaleswe`。现在为读懂评测输入，回查这份任务字典的生成位置；实际运行时它在启动沙箱、执行 CLI 之前已经生成。

**具体内容**　接收 `Sample` 对象，从其 `metadata`、`prompt`、`label` 等属性取得题目资料；整理出题目编号、镜像、目录、问题描述和 `grading` 评测配置，返回一个新的 `md` 字典。配置缺项按源码回退或保留为空，不在这里检查镜像或测试能否运行。

**本场景的输入与输出**

沿用本步 `calc.py` 的教学场景：修复加法函数，后续用指定命令检查。镜像名为占位，未创建真实环境。输入只设置本场景需要的 `Sample` 属性；输出展示本函数返回的全部字段。本页局部验证方式见末尾来源。

**输入：一个 `Sample` 对象。** `metadata` 是其中的原始信息字典，本例的 `eval_cmd` 直接放在它里面，尚未整理进 `grading`。

```python
from slime.utils.types import Sample

sample = Sample(
    prompt="请修复 calc.py 中的 add 函数，使 add(2, 3) 返回 5。",
    label=None,
    metadata={
        "instance_id": "calc-demo",
        "image": "teaching/calc:v1",
        "workdir": "/workspace/repo",
        "eval_cmd": "python -m pytest -q tests/test_calc.py",
    },
)
```

**输出：`_metadata_scaleswe(sample)` 返回的字典，外层用 `md` 接住。**

```python
md = {
    "protocol": "scaleswe",                  # 当前资料组织方式
    "instance_id": "calc-demo",              # 题目编号
    "image": "teaching/calc:v1",              # 创建环境时使用的镜像标识
    "workdir": "/workspace/repo",             # 环境内的项目目录
    "problem_statement": "请修复 calc.py 中的 add 函数，使 add(2, 3) 返回 5。",
    "looks_swebench": False,                  # 输入是否呈现出另一种协议的特征
    "grading": {
        "swepro": None,                      # 本例没有这类评测配置
        "eval_cmd": "python -m pytest -q tests/test_calc.py",
        "eval_user": "agent",                # 未提供时，命令执行用户默认是 agent
        "f2p_script": None,                  # 本例没有自带的 pytest 脚本
        "pre_commands": None,                # 本例没有额外前置命令
    },
}
```

对照输入输出，只跟住这四个关系：

- **题目与环境字段保留**：本例直接使用 `sample.metadata` 中的编号、镜像和目录；`protocol` 由本函数写为 `"scaleswe"`。
- **问题描述补齐**：本例未提供 `metadata["problem_statement"]`，于是调用 `_coerce_prompt(sample.prompt)`；输入已经是字符串，原样成为问题描述。
- **评测资料集中到 `grading`**：原始 `metadata["eval_cmd"]` 放到 `md["grading"]["eval_cmd"]`；未提供 `eval_user` 时补上 `"agent"`，本例未提供的其他评测资料保留为 `None`。这些是配置值，此时还没有运行命令。
- **格式提示与结果分开**：`looks_swebench` 是供后续检查使用的输入特征标记；本例为 `False`。奖励和补丁状态不在这个返回字典里，`diff_text` 也由另一段流程提供。

读完回到 scope 的评分入口①：`run_evaluation` 接收这份 `md` 和 Step 002 生成的 `diff_text`，再选择评分器。这里的 `md` 提前准备，不能把本次回查的阅读顺序当成实际运行顺序。

</details>

<details>
<summary id="card-run_evaluation"><code>run_evaluation</code></summary>

[`examples/coding_agent_rl/swe.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L290-L298)

**使用场合**　`_generate` 已等待 CLI 退出、取得 `diff_text` 并离开执行沙箱，现在评估这份代码改动。训练路径也会调用评测，并非只有 `evaluation=True` 才评分。

**具体内容**　读取任务信息 `md` 中的协议，选择相应评分器，将任务信息、补丁文本、时间预算和追踪上下文 `trace` 传入；返回评分器的 `EvalResult`。本例选择 `_grade_scaleswe`。

**本场景的输入与输出**

教学构造，采用源码支持的 `scaleswe → eval_cmd` 路径。假设任务镜像中已有 Git 仓库与测试，原来的 `add(2, 3)` 错误返回 `-1`，测试要求结果为 `5`。镜像名为占位，未创建真实沙箱、未运行 pytest。`md` 是 `get_metadata` 处理后的字段节选；保留本条评测路径会读取的字段。

输入：

```python
md = {
    "protocol": "scaleswe",
    "instance_id": "calc-demo",
    "image": "teaching/calc:v1",
    "workdir": "/workspace/repo",
    "grading": {
        "swepro": None,
        "eval_cmd": "python -m pytest -q tests/test_calc.py",
        "eval_user": "agent",
        "f2p_script": None,
        "pre_commands": None,
    },
}
diff_text = """diff --git a/calc.py b/calc.py
--- a/calc.py
+++ b/calc.py
@@ -1,2 +1,2 @@
 def add(a, b):
-    return a - b
+    return a + b
"""
timeout_sec = 60
trace = base_sample  # 外层传入本任务的追踪上下文，继续交给评分器
```

输出：明确假设补丁成功应用，且测试命令退出码为 `0`。

```python
result = EvalResult(reward=1.0, applied_cleanly=True)

# _generate 中的解包
reward, applied_cleanly = result
# reward == 1.0
# applied_cleanly is True
```

`EvalResult` 是有字段名的 tuple，定义在 `swe.py:79–83`。两个字段分别来自评分结果与补丁处理状态；不是两份模型回复，也不是训练后的权重。训练路径随后把 `reward` 交给 `finish_session`，本步先停在评测交接。

实际分派只有这几行：

```python
if md.get("protocol") == PROTOCOL_SWEBENCH:
    return await _grade_swebench(md, diff_text, timeout_sec, trace=trace)
return await _grade_scaleswe(md, diff_text, timeout_sec, trace=trace)
```

- **`md["protocol"]` → 评分器**：本例值为 `"scaleswe"`，进入最后一行。该函数对不是 `"swebench"` 的值均走这条后备路径，未在这里验证未知协议。
- **输入 → 评分执行**：继续使用同一个任务信息、补丁文本和秒数，额外透传 `trace` 供下层记录阶段；本层不修改补丁。
- **评分器返回值 → 外层结果**：直接返回 `EvalResult`；评分器抛出的异常也不会在此层转换成分数。

**为什么有两个 grader，本例却只进入一个**

这是按任务协议选择的两个并列实现。一次 `run_evaluation` 只调用一个 grader；两者都接收 `md、diff_text、timeout_sec` 和 `trace`，但 `md["grading"]` 内需要的材料不同。

| 比较项 | `_grade_scaleswe` | `_grade_swebench` |
| --- | --- | --- |
| 本次进入条件 | 非 `"swebench"` 的后备分支；主例为 `"scaleswe"` | `md["protocol"] == "swebench"` |
| 评分材料 | `swepro`、`eval_cmd`、`f2p_script` 按优先级选一个；主例只给 `eval_cmd` | `grading["sweb_instance"]`，用于构造测试规格与评测脚本 |
| 评分依据 | 主例按命令退出码评分；另外两种材料有各自处理逻辑 | 执行评测脚本，解析测试日志，按报告中的 `resolved` 得到奖励 |
| 共同交接 | 在新环境中应用补丁并评分，返回 `EvalResult` | 在新环境中应用补丁并评分，返回 `EvalResult` |

- **先读主例的理由**：默认训练协议为 `scaleswe`，其中的 `eval_cmd` 能用较少调用展示“补丁 → 测试 → 奖励”。这是教学取舍，尚未证明真实任务使用哪一种评分材料。
- **共用接口仍须看见差异**：只读这一条命令路径，无法了解其他任务协议如何接入。先对照上表，再逐层阅读选中的实现；不能把 `eval_cmd` 的退出码规则套到所有 grader。
- **切换需要匹配的数据**：不能只把本页示例的 `protocol` 改为 `"swebench"` 就认为输入有效，还需提供该协议的任务实例材料。训练或评估模式会选择对应配置，但 `run_evaluation` 自身依据的是协议值，不是两个 grader 分别固定负责训练和评估。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| _grade_scaleswe：本例怎样准备环境并评分 | 接住 `EvalResult`，返回给 `_generate` |
| [_grade_swebench 源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L515-L569)：另一种协议的实现 | 已比较输入与评分依据；内部细节尚未展开 |

</details>

<details>
<summary id="card-_grade_scaleswe"><code>_grade_scaleswe</code></summary>

[`examples/coding_agent_rl/swe.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L304-L340)

**使用场合**　`run_evaluation` 选择 ScaleSWE 评分协议以后，进入这里评估 Agent 已生成的补丁。执行 Agent 的旧沙箱已经离开，本函数创建新的评测沙箱。

**具体内容**　读取镜像、工作目录和评分材料，准备独立环境，应用补丁，再按 `swepro → eval_cmd → f2p_script` 的优先级选择一种评分方法，返回 `EvalResult`。本例展开 `eval_cmd`，通过测试命令的退出码得到分数。

**本场景的输入与输出**

沿用本步 `calc.py` 的加法修复场景，选 `scaleswe → eval_cmd`。下面列出本函数相关的 `md` 字段，完整字典见 _metadata_scaleswe；补丁沿用 _apply_diff 的输入。假定任务镜像已含仓库和测试，未配置额外准备命令，未运行真实环境。

输入：

```python
md = {
    "protocol": "scaleswe",
    "instance_id": "calc-demo",
    "image": "teaching/calc:v1",
    "workdir": "/workspace/repo",
    "grading": {
        "swepro": None,
        "eval_cmd": "python -m pytest -q tests/test_calc.py",
        "eval_user": "agent",
        "f2p_script": None,
        "pre_commands": None,
    },
}
diff_text = """diff --git a/calc.py b/calc.py
--- a/calc.py
+++ b/calc.py
@@ -1,2 +1,2 @@
 def add(a, b):
-    return a - b
+    return a + b
"""
timeout_sec = 60
trace = base_sample  # 外层沿调用链传入的本任务追踪上下文
```

输出与副作用：假设补丁成功、测试命令退出码为 `0`。

| 结果 | 本场景的形态 | 去向 |
| --- | --- | --- |
| 返回值 | `EvalResult(reward=1.0, applied_cleanly=True)` | 经 `run_evaluation` 返回给 `_generate` |
| 环境内的变化 | 新沙箱里的 `/workspace/repo/calc.py` 应用补丁，随后运行测试 | 发生在本次评测环境中，不写回原执行环境 |
| 资源退出 | 离开 `async with` 时由 `_evaluation_sandbox` 等待所选后端的 `__aexit__` | 具体回收策略由后端决定；真实资源回收未验证 |

**函数内部怎样完成这次评测**

各段保留原执行顺序与所示调用的实参。`...` 省略本例不会进入的准备分支或检查；片段不是独立运行程序。每段使用“代码块 → 分条逻辑说明 → 子函数入口”的组织方式。

**1. 任务配置 → 新的评测环境（308–327）**

首次阅读先认出 `image`、`workdir` 和本例的 `eval_cmd`，再停在第 320 行。从 _evaluation_sandbox 回查“怎样选择后端、进入并交付 `ev`”，读完回到第 322 行。

```python
image = md["image"]
workdir = md["workdir"]
grading = md.get("grading") or {}
swepro = grading.get("swepro")
eval_cmd = grading.get("eval_cmd")
f2p_script = grading.get("f2p_script")
pre_commands = grading.get("pre_commands")
...  # 没有任何评分材料时提前返回，本例 eval_cmd 有值
async with _evaluation_sandbox(image, trace) as ev:
    with trace_span(trace or [], "evaluation_prepare", record_error=False):
        await agent_sandbox.ensure_agent_user(ev, workdir)
        ...  # 本例无 swepro 准备、无 pre_commands；随后仍在此追踪阶段内应用补丁
```

- **`md` → 环境与评分配置**：`image` 指定任务镜像，`workdir` 指出仓库位置，`eval_cmd` 保存稍后执行的测试命令；后端类型另由工厂配置选择。
- **镜像与追踪上下文 → 环境包装**：`_evaluation_sandbox(image, trace)` 负责取得后端对象，等待其进入方法，随后交付 `ev`。工厂默认选择 Sunabako，配置为 `e2b` 时才进入原 E2B 分支。
- **进入上下文 → `ev`**：`ev` 是用于访问本次新评测环境的对象，与先前运行 CLI 的 `sb` 是不同实例；后续准备、补丁应用和测试共用这个 `ev`。
- **本次局部展开的停止点**：看清交付与退出接口后返回第 322 行，准备执行用户和目录权限。后端连接、重试等内部机制按需另读。
- **环境接口 → 部署边界**：两个 grader 都使用共同环境包装；选择 grader 决定评测协议，选择后端决定环境实现，实际部署仍需另查，不能据此断言使用 Kubernetes。
- **`ev`、`workdir` → 可用的执行用户**：`ensure_agent_user` 准备 agent 用户和目录权限；本例镜像已提供仓库与测试，不把此调用误解成克隆仓库。
- **已有环境基线 → 后续补丁应用**：如果任务提供 `pre_commands`，实际代码会在这里执行；本例为 `None`。执行侧与评测侧基线是否一致，会影响补丁能否应用。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| _evaluation_sandbox，swe.py:278–287 | 接住就绪的 `ev`，返回第 322 行准备用户与目录权限 |
| ensure_agent_user，sandbox.py:409–420 | 用户与目录权限准备后，继续应用补丁 |

**2. 补丁文本 → 环境中的代码改动（329–331）**

```python
# 仍在同一个 async with 环境和 evaluation_prepare 追踪阶段内
applied = await _apply_diff(ev, workdir, diff_text)
if not applied:
    return EvalResult(0.0, False)
```

- **`diff_text` → 新沙箱里的工作区**：将补丁写入环境并尝试应用；不是把原执行沙箱的整个目录复制过来。
- **补丁命令结果 → `applied`**：本例假设成功，得到 `True`，继续评分。失败时返回 `(0.0, False)`，跳过测试。
- **提前返回 → 环境退出**：失败返回也会离开当前上下文，触发资源回收尝试。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| _apply_diff：文本怎样进入工作区 | 接住 `applied`，决定是否可以继续测试 |

**3. 测试执行 → 评分结果与环境退出（333–340）**

```python
# 仍在同一个 async with 环境中，已离开 evaluation_prepare
with trace_span(trace or [], "evaluation_tests", record_error=False):
    if swepro:
        r = await _run_swepro(ev, workdir, swepro, timeout_sec)
    elif eval_cmd:
        r = await _run_eval_cmd(ev, workdir, eval_cmd, timeout_sec, user=grading.get("eval_user", "agent"))
    else:
        r = await _run_f2p_script(ev, workdir, f2p_script, timeout_sec)
return EvalResult(r, True)
```

- **评分材料 → 一种评分方式**：本例 `swepro` 无值、`eval_cmd` 有值，进入中间分支。实际优先级保留，避免将三种方法误读为依次运行。
- **测试命令 → `r`**：本例命令退出码假设为 `0`，得到 `r = 1.0`；这条命令型路径不会在这里逐项解析测试断言。
- **`r`、已成功的补丁处理 → `EvalResult`**：第一个字段 `reward` 接收 `_run_eval_cmd` 返回的 `r`；第二个字段 `applied_cleanly` 写为 `True`，因为前面的 `if not applied` 已经让补丁处理失败的路径提前返回。两个字段分别记录评分与补丁状态。
- **对照返回值**：两个字段分工如下。`EvalResult` 定义在 `swe.py:79–83`，是带字段名的 tuple，不是两份评分。
- **退出上下文 → 交回结果**：先构造 `EvalResult`，随后 `return` 触发离开已进入的 `async with`；`_evaluation_sandbox` 在 `finally` 中等待后端退出。正常退出完成后，结果才经 `run_evaluation` 交回 `_generate:301`，解包为 `reward, applied_cleanly`。若退出处理抛异常，这次正常返回会被打断。

<strong id="card-_grade_scaleswe-result" tabindex="-1">交回 _generate 的两个字段</strong>

| 本例路径 | `reward` | `applied_cleanly` |
| --- | --- | --- |
| 补丁成功，测试命令退出码为 0 | `1.0` | `True` |
| 补丁成功，测试命令非零退出 | `0.0` | `True` |
| 补丁失败，在第 331 行提前返回，未执行测试 | `0.0` | `False` |

空白补丁按 `_apply_diff` 的规则视为处理成功；“没有评分材料”的提前返回属于下面单列的边界，不混入这三条正常评测路径。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| _run_eval_cmd：命令退出码怎样变成分数 | 接住 `r`，组成 `EvalResult(r, True)` |
| _evaluation_sandbox：使用结束后怎样退出 | 退出处理完成后，继续交回已有 `EvalResult` |
| run_evaluation | 原样交回结果，`_generate` 接住两项字段，本步停在这里 |

</details>

<details>
<summary id="card-_evaluation_sandbox"><code>_evaluation_sandbox</code></summary>

[`examples/coding_agent_rl/swe.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L278-L287)

**使用场合**　`_grade_scaleswe` 已从 `md` 取出镜像、工作目录和评测配置，在应用补丁之前，通过 `async with` 取得一个新的评测环境。另一个评分器 `_grade_swebench` 也使用这层环境管理。

**具体内容**　接收 `image` 和追踪上下文 `trace`，经 `create_sandbox` 取得后端对象，等待其 `__aenter__` 完成，将就绪对象交给调用方作为 `ev`。调用方结束环境内的工作后，等待同一后端对象的 `__aexit__`；创建和清理分别记录追踪阶段。

**本场景的输入与输出**

继续使用 _metadata_scaleswe 的 `calc.py` 教学场景。镜像名是占位，本页只核对接口和局部控制流，没有创建真实环境。

**输入**：调用方从任务字典取出镜像；`trace` 沿评分调用传入，本任务实际由外层传入 `base_sample`。

```python
image = md["image"]             # "teaching/calc:v1"
trace = base_sample             # 本任务已有的追踪上下文
```

工作目录、补丁、测试命令保留在 `_grade_scaleswe`，不作为本函数的参数。`create_sandbox` 另读取环境变量 `SWE_SANDBOX_PROVIDER`：未设置时选择 `SunabakoSandbox`，值为 `"e2b"` 时选择 `E2BSandbox`。两者仍使用传入的同一镜像标识。

**输出与副作用**：本函数由 `@asynccontextmanager` 装饰；调用得到异步上下文管理器，进入时交付的是 `as ev` 绑定的对象。

| 时点 | 调用方得到什么，环境发生什么 |
| --- | --- |
| 成功进入后 | `ev` 是所选后端 `__aenter__` 交出的沙箱访问对象；可继续调用 `exec`、`write_file` 等能力 |
| 使用期间 | `_grade_scaleswe` 在同一个 `ev` 上准备用户、应用补丁、运行评测；本函数暂停在 `yield ev` |
| 离开时 | 本函数继续执行 `finally`，等待后端的 `__aexit__`；没有在此生成奖励或评测结果 |

这里的 `ev` 是本地用于访问评测环境的对象，不是镜像文件本身。当前两个后端的 `__aenter__` 均返回自身；本函数保留 `sandbox` 用于最后退出，调用方使用 `ev` 操作环境。

本函数的完整实现很短，可以沿四个动作读：

```python
@asynccontextmanager
async def _evaluation_sandbox(image, trace):
    sandbox = create_sandbox(image)                                      # 1. 取得后端对象
    with trace_span(trace or [], "evaluation_sandbox_create", record_error=False):
        ev = await sandbox.__aenter__()                                  # 2. 等待环境就绪
    try:
        yield ev                                                        # 3. 交给调用方使用
    finally:
        with trace_span(trace or [], "evaluation_sandbox_cleanup", record_error=False):
            await sandbox.__aexit__(*sys.exc_info())                     # 4. 使用结束后退出
```

- **选择对象**：`create_sandbox(image)` 选择并构造具体后端对象。此处先保存访问环境所需的配置；创建环境的工作在随后进入后端时进行。
- **等待进入**：`await sandbox.__aenter__()` 成功完成后，才能继续交付 `ev`。调用方尚未在这之前执行自己的环境内代码。
- **交给调用方**：`yield ev` 让 `_grade_scaleswe` 的 `as ev` 接到对象，继续执行 `async with` 内部的语句。这里是暂时交出执行权，稍后还会回来收尾。
- **退出环境**：成功进入后，调用方正常离开或因异常离开，都会来到 `finally`。`sys.exc_info()` 提供当前异常信息，正常情况为三个 `None`；具体资源回收由后端的退出方法实现。

相对旧版，入口从直接 `async with E2BSandbox(image) as ev` 改为这层共同包装。因此本轮先看共同的交付与退出，再按需要回查具体后端；原 E2B 进入、退出方法本身没有变化。

| 需要展开时进入 | 读完回到这里，接着使用什么 |
| --- | --- |
| [create_sandbox 源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/sandbox.py#L8-L16) | 取得后端对象，继续调用其 `__aenter__`；这次只看选择规则 |
| [返回 `_grade_scaleswe:322`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L320-L329) | 使用已经交付的 `ev` 准备用户，再应用补丁 |

</details>

<details>
<summary id="card-e2bsandbox-__aenter__"><code>E2BSandbox.__aenter__</code></summary>

[`slime/agent/sandbox.py`](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/sandbox.py#L281-L300)

**使用场合**　`_grade_scaleswe` 已取得任务镜像 `image`，即将进入 `async with E2BSandbox(image) as ev`。构造器先保存配置，本方法随后申请远端沙箱，供块内的补丁应用和测试使用。

**具体内容**　把对象已有的镜像、规格整理为 `metadata`，连同存活时间交给 `AsyncSandbox.create`。等待创建成功后，将 SDK 对象保存到 `self._sb`，从中取出 `sandbox_id`，最后返回 `self`。

**本场景的输入与输出**

承接 _grade_scaleswe 的评测场景。以下是教学配置与状态示意，镜像名为占位值。

**输入：构造器已将这些配置保存在 `self` 中。** 本方法读取这些字段；`image` 已由前面的 `E2BSandbox(image)` 传入。

```python
# 假设 SLIME_AGENT_SANDBOX_IMAGE_METADATA_KEY=image，其余采用默认配置。
# 以下展示进入时的字段值。
self.image = "teaching/calc:v1"
self.image_metadata_key = "image"
self.size = "md"
self.timeout = 3600  # 沙箱存活时间，秒
self.rpc_retries = 6
```

`image` 是镜像标识字符串；`image_metadata_key` 指定用哪个 metadata 键把它传给兼容网关。

**成功后的输出与状态变化：**

| 项目 | 进入前 | 成功后 |
| --- | --- | --- |
| 返回值 | — | 原对象 `self`，由 `ev` 接住 |
| `self._sb` | `None` | 用于操作远端沙箱的 SDK 对象 |
| `self.sandbox_id` | `""` | SDK 返回的沙箱 ID |
| `self.image` | `"teaching/calc:v1"` | 保留原值；其他配置也保留 |

正常创建的远端副作用是新建一份沙箱环境。`ev` 在本地保存配置、SDK 对象与 ID，环境中的文件和进程仍在远端。

**输入怎样得到上述结果（`sandbox.py:291–300`）：**

第 291–296 行先整理创建参数。按本例配置推导，局部字典 `md` 为：

```python
md = {"image": "teaching/calc:v1", "size": "md"}
```

接下来执行以下关键代码（第 298–300 行，仅将调用换行展示）：

```python
self._sb = await self._rpc_retry(
    "create",
    lambda: AsyncSandbox.create(timeout=self.timeout, metadata=md),
)
self.sandbox_id = self._sb.sandbox_id
return self
```

- **配置 → 创建请求**：本例把 `timeout=3600` 和上述 `md` 交给 SDK。`md` 只描述镜像与规格；后续的工作目录、补丁、测试命令在其他调用中使用。
- **创建结果 → `self._sb`**：`_rpc_retry` 执行这里的创建操作，并处理符合条件的重试。等待成功后，返回的 SDK 对象存入 `_sb`；这个本地对象负责与远端沙箱交互。
- **SDK 对象 → `self.sandbox_id`**：从 `_sb` 读取沙箱标识，再保存到外层对象，供后续直接访问。
- **`self` → `ev`**：`return self` 返回原来的 `E2BSandbox` 对象，`as ev` 接住它。此时才执行块内第一句 `ensure_agent_user(ev, workdir)`，继续准备评测环境。
- **失败边界**：缺少镜像键名或创建最终失败时抛出异常，缩进块不会开始执行。

</details>

<details>
<summary id="card-e2bsandbox-__aexit__"><code>E2BSandbox.__aexit__</code></summary>

[`slime/agent/sandbox.py`](https://github.com/THUDM/slime/blob/2f2318653f6f794dddd321eff7c9d4b7b174643f/slime/agent/sandbox.py#L302-L307)

**使用场合**　本例 `_grade_scaleswe` 已完成评分，准备从 `async with E2BSandbox(image) as ev` 内返回。Python 等待本方法执行完退出处理，之后调用方才能接到评测结果。

**具体内容**　检查进入时保存的 SDK 对象 `self._sb`；存在时等待其 `kill()` 调用，尝试回收远端沙箱。捕获到回收异常时记录 warning，本方法自身返回 `None`。

**本场景的输入与输出**

承接 _grade_scaleswe 的教学成功例。父函数已形成 `EvalResult(1.0, True)`；这是退出时的背景结果，不是本方法的实参。未运行真实沙箱。

**输入：同一个环境操作对象，以及退出时的异常信息。**

| 输入 | 本例的值或状态 |
| --- | --- |
| `self` | 当前的 `ev`，即原来的 `E2BSandbox` 对象 |
| `self._sb` | `__aenter__` 保存的 SDK 对象，用于操作已创建的远端沙箱 |
| `self.sandbox_id` | 教学标识 `"demo-sandbox-001"`，用于回收失败时的日志 |
| `exc_type`、`exc`、`tb` | 正常返回时均为 `None`；本实现没有读取这三个参数 |

**输出与副作用：**

- 本方法直接返回 `None`。
- 通过 SDK 请求回收对应远端沙箱，并等待调用结束；本方法没有把本地 `_sb` 或 `sandbox_id` 清空。
- 正常退出后的外层结果仍为 `EvalResult(1.0, True)`，由 `_grade_scaleswe` 交回，不会被本方法返回的 `None` 替换。

**输入怎样得到上述结果（`sandbox.py:302–307`，完整方法）：**

```python
async def __aexit__(self, exc_type, exc, tb) -> None:
    try:
        if self._sb is not None:
            await self._sb.kill()
    except Exception as e:
        logger.warning("[agent.sandbox] kill %s failed: %s", self.sandbox_id[:8], e)
```

- **已有对象 → 回收调用**：`self._sb` 存在时，调用它的 `kill()`；若为 `None`，跳过回收调用。
- **`await` → 等待退出处理**：本方法等待 SDK 调用结束，调用方随后才接到评测结果；SDK 如何在服务端销毁环境暂不展开。
- **回收异常 → 日志**：被 `except Exception` 捕获的异常会记为 warning，原评分仍可返回。因此收到评分不证明远端一定已成功销毁。
- **返回 `None` → 保留外层控制流**：正常路径继续返回父函数已有结果；如果评测块原本抛出异常，本方法也不会将它压下或改成零分。异常与取消的更细边界见参考。

读完回到 _grade_scaleswe 的退出交接：退出完成后，评测结果经 `run_evaluation` 返回给 `generate`。

</details>

<details>
<summary id="card-ensure_agent_user"><code>ensure_agent_user</code></summary>

[`slime/agent/sandbox.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/sandbox.py#L409-L420)

**使用场合**　`_grade_scaleswe` 已取得评测环境对象 `ev`，在应用补丁、执行测试前，先准备执行用户和工作目录权限。

**具体内容**　将用户准备、按后端条件调整目录归属、Git 安全目录配置拼成一条命令，通过传入对象的 `exec` 以 `root` 执行。后端模拟 root 时跳过 `chown`；工作目录经过 shell 引用，命令时间预算为 600 秒。成功后返回 `None`。

**本场景的输入与输出**

承接 _evaluation_sandbox 交出的 `ev`，假定镜像中的 `/workspace/repo` 已存在。以下环境变化按成功路径推导，未在真实沙箱执行；后端条件决定是否执行目录归属调整。

**输入：已有沙箱对象与工作目录。**

```python
# ev：_evaluation_sandbox 交付的已就绪后端对象；传入后由形参 sb 引用。
workdir = "/workspace/repo"
```

**参数 `sb: Sandbox` 中的协议关系：**

| 名称 | 在本次调用中的含义 |
| --- | --- |
| `Sandbox` | 约定沙箱应提供的接口，包括 `exec`、文件读写、进入和退出等；本函数使用 `exec`，另读取可选的 `emulates_root` 标记 |
| `sb` | 引用传入的同一个 `ev`；类型取决于上一层选中的后端 |
| `sb.exec(...)` | 调用所选后端的实际执行方法，例如 `SunabakoSandbox.exec` 或 `E2BSandbox.exec` |

- `sb: Sandbox` 表达对参数能力的要求；进入本函数时直接使用已有对象。`Sandbox.exec` 的协议声明用于说明接口，具体执行体由后端提供。
- 调用处的 `agent_sandbox` 是 `sandbox.py` 模块的别名，用于定位这里的 `ensure_agent_user` 函数。

**成功后的输出与环境变化：**

**本函数怎样使用 `exec`（第 409–420 行）：**

本例没有 `swepro` 或 `pre_commands`，因此返回后继续到 `_grade_scaleswe:329` 的 `_apply_diff(ev, workdir, diff_text)`，使用同一个环境应用补丁。

</details>

<details>
<summary id="card-_apply_diff"><code>_apply_diff</code></summary>

[`examples/coding_agent_rl/swe.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L352-L366)

**使用场合**　`_grade_scaleswe` 已创建新评测环境并完成必要准备，需要把 Agent 交出的补丁应用到该环境的工作区，随后才能测试。

**具体内容**　先把 `diff_text` 保存为沙箱里的临时补丁文件，再执行补丁命令，按照其中的修改说明更新 `workdir` 中的仓库文件；最后返回是否应用成功。空补丁直接返回 `True`。

**本场景的输入与输出**

沿用本步加法修复的教学场景；`ev` 已由 _evaluation_sandbox交付，并经过 ensure_agent_user 准备。镜像和仓库未实际运行，下面假设补丁能够应用；本轮仅用替身验证调用与返回。

**输入：已有评测沙箱、仓库目录和补丁文本。**

```python
# ev：父函数持有的已就绪评测沙箱对象，由所选后端提供
workdir = "/workspace/repo"
diff_text = """diff --git a/calc.py b/calc.py
--- a/calc.py
+++ b/calc.py
@@ -1,2 +1,2 @@
 def add(a, b):
-    return a - b
+    return a + b
"""
```

**成功后的输出与文件变化：**

| 项目 | 结果 |
| --- | --- |
| 返回值 | `True`，由调用方的 `applied` 接住 |
| 沙箱内的 `/tmp/__cagent_patch__.diff` | 保存输入的 `diff_text`；本函数应用后不删除它 |
| 沙箱内的 `/workspace/repo/calc.py` | 原来的 `return a - b` 已改成 `return a + b` |

**输入怎样得到上述结果（`swe.py:352–366`，完整函数）：**

```python
async def _apply_diff(ev: Sandbox, workdir: str, diff_text: str) -> bool:
    if not diff_text.strip():
        return True
    await ev.write_file(_PATCH, diff_text, user="agent")
    # First-success-wins ladder collapsed into one exec (one sandbox round-trip).
    ladder = " || ".join(
        f"({cmd})"
        for cmd in (
            f"git apply --whitespace=nowarn {_PATCH}",
            f"git apply --3way --whitespace=nowarn {_PATCH}",
            f"patch -p1 --no-backup-if-mismatch < {_PATCH}",
        )
    )
    ec, _, _ = await ev.exec(f"cd {shlex.quote(workdir)} && ({ladder})", user="agent", check=False, timeout=120)
    return ec == 0
```

- **补丁文本 → 补丁文件**：`write_file` 把 `diff_text` 原样写到 `_PATCH` 指定的 `/tmp/__cagent_patch__.diff`，包括其中的 `-`、`+` 修改行。这已经是真实的文件写入；写哪个文件由路径决定，本例写的是补丁文件，仓库中的 `calc.py` 仍是减法。
- **候选命令 → `ladder`**：先普通 `git apply`，失败再尝试 `git apply --3way`，仍失败才尝试 `patch -p1`。三条命令用 `||` 连接，任一个成功便停止尝试。这几行只组装命令字符串，尚未执行。
- **补丁文件 → 仓库修改**：`exec` 在同一个沙箱中执行整条命令，先 `cd` 到 `workdir`，再运行补丁工具；工作目录经过 `shlex.quote`，作为一个路径参数传入。工具通过 `_PATCH` 读取刚才保存的说明，找到 `calc.py` 并把指定的减法语句改成加法。两次调用靠这份文件衔接；`exec` 负责运行命令，`git apply` 或 `patch` 负责解释补丁并修改文件。
- **执行结果 → 调用方**：`exec` 返回 `(exit_code, stdout, stderr)`，这里只保留退出码 `ec`。`check=False` 让非零退出码交回这里判断：为 `0` 时返回 `True`，否则返回 `False`；[新版调用方](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L329-L340) 用 `applied` 判断是否继续测试。补丁应用成功与测试通过分别由两步判断。

本函数不删除补丁文件，也不负责回收环境。后续保留或清理由所选后端的退出策略决定，不能把“离开 `async with`”直接等同于所有后端都立即删除文件。

空白补丁在入口直接返回 `True`，不写文件、不执行命令，允许调用方继续测试；这不表示已经修改了文件。

返回后，父函数在 `330–331` 行处理应用失败；成功则进入评分阶段。本例有 `eval_cmd`，因此下一处是 `337` 行的 `_run_eval_cmd`，届时才运行测试命令。

</details>

<details>
<summary id="card-_run_eval_cmd"><code>_run_eval_cmd</code></summary>

[`examples/coding_agent_rl/swe.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L394-L418)

**使用场合**　父函数已成功处理补丁，并选择 `eval_cmd` 作为评分方式。接下来在同一个评测沙箱的工作目录内执行测试命令。

**具体内容**　用指定用户在 `workdir` 内运行 `cmd`；默认用户为 `agent`。命令编码后超过 64 KiB 时，先写成评测脚本，再执行加载脚本的命令。最后保留退出码：`0` 对应 `1.0`，其他正常返回的退出码对应 `0.0`。

**本场景的输入与输出**

教学构造，承接 _apply_diff 的成功结果。沙箱内的 `calc.py` 已假设改为正确加法；测试脚本检查 `add(2, 3) == 5`，本轮未实际运行。

**输入：同一个评测沙箱、仓库目录、测试命令、时间预算与执行用户。** `cmd` 接收父函数的 `eval_cmd`，来自任务配置 `md["grading"]["eval_cmd"]`；`user` 来自其中的 `eval_user`。这些字段见 _metadata_scaleswe 的完整字典。本函数使用已提供的命令，测试文件在当前教学场景的仓库中已存在。

```python
# ev：已经应用补丁的同一个评测沙箱
workdir = "/workspace/repo"
cmd = "python -m pytest -q tests/test_calc.py"
timeout = 60
user = "agent"
```

输出：假设 `ev.exec` 返回的退出码为 `0`。

```python
r = 1.0  # 当前函数直接返回的 float

# 父函数随后才组成：
# EvalResult(reward=1.0, applied_cleanly=True)
```

两条路径只改变命令怎样交给沙箱，返回值都是分数：

```text
① 按 cmd 编码后的长度准备执行入口
   ├─ 不超过 64 KiB → 保留 cmd                    ← 本例
   └─ 超过 64 KiB   → write_file 保存评测脚本
                      → cmd 改为加载脚本的命令

② 两条路径汇合：ev.exec(...) → 退出码 ec
                              ├─ 0    → 1.0
                              └─ 非 0 → 0.0
```

长命令分支会额外写入 `/tmp/__cagent_eval__.sh`；本例短命令跳过该分支。

**主例实际执行的末尾两行（`swe.py:417–418`，函数内片段）：**

```python
ec, _, _ = await ev.exec(f"cd {shlex.quote(workdir)} && {cmd}", user=user, check=False, timeout=timeout)
return 1.0 if ec == 0 else 0.0
```

- **`workdir`、`cmd` → 实际命令**：本例在 `/workspace/repo` 执行 `python -m pytest -q tests/test_calc.py`，使用 agent 用户，命令时间预算为 60 秒。
- **`exec` 结果 → `ec`**：接口返回 `(exit_code, stdout, stderr)`，本函数只用第一个值，输出文本没有随评分返回。
- **`ec` → 分数**：`0` 对应 `1.0`；例如测试失败的非零退出，或者找不到命令的退出码 `127`，在此规则下都会得到 `0.0`。单看分数无法区分原因。
- **返回父函数**：父函数把分数与此前补丁处理状态组合；本函数既不产生 `applied_cleanly`，也不导出训练样本。

`check=False` 允许后端将命令非零退出作为结果交回。超时或通信异常仍可能抛出，不会由这两行统一改成零分。真实调用中的超时行为需要后续运行验证。

返回 [_grade_scaleswe:340](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L340) 继续组成结果并退出环境；本函数已经完成的交接是“评测命令 → 退出码 → 分数”。

</details>

{{< reading-card-navigation >}}
