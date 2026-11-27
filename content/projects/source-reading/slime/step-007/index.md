---
title: "007 · 准备任务工作区"
weight: 8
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
- **本步问题**：已有沙箱和 CLI 怎样接住题目配置，准备好任务工作区，并留下运行前的比较基准？
- **阅读范围**：沿 `scaleswe` 正常路径，看清用户与目录准备、可选初始化、题目写入，以及初始 Git 树标识 `baseline` 的返回。

### 2. 指挥官函数

- **整体位置**：Step 006 已交出就绪的 `sb`；本步准备工作区，随后同一个 `sb` 交给 `harness.run`。
- **本步指挥官**：[swe.prepare_workspace:187–209](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L187-L209)，入口是 [_generate:285](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L283-L298)。
- **选择理由**：它组织工作区的几项准备，改变沙箱内状态，并把初始快照标识交回调用方，能接清“准备完成后交出什么”。

### 3. 给出真正干活的核心骨架

#### 3.1 继承整体骨架，定位第 3 项

沿用 `evaluation=False` 正常路径。以下为教学裁剪：省略多数参数、配置检查、追踪、日志、超时与失败包装，保留实际顺序及沙箱的使用边界。

```python
adapter.open_session(...)  # 1. Step 005：登记会话
async with boot_agent_sandbox(...) as sb:  # 2. Step 006：沙箱与 CLI 就绪
    baseline = await swe.prepare_workspace(...)  # 3. 本步：准备工作区，取得初始快照标识
    agent_exit_code = await harness.run(...)  # 4. 运行 Agent
    # CLI 运行期间，通过 HTTP 进入 Step 001 的模型请求流程
    agent_metrics = await harness.collect_metrics(...)  # Step 002：收集统计
    diff_text = await swe.git_diff(...)  # 5. 使用 baseline 提取代码补丁

reward, applied_cleanly = await swe.run_evaluation(...)  # 6. Step 003：独立评测
samples = await adapter.finish_session(...)  # 7. Step 004：导出样本
...  # 返回前的结果处理，以及最终会话清理
return samples
```

本步在 `baseline` 交回 `_generate` 时停止。后续 Agent 运行、补丁提取和环境回收在此只保留位置。

#### 3.2 接住已有输入，展开局部骨架

- **`sb`**：Step 006 交出的同一个沙箱操作对象，环境与 CLI 已就绪。本轮沿默认 Sunabako 场景；代码仓库和 `workdir` 已在镜像内，镜像制作不在本步展开。
- **`workdir`**：调用方传入 `md["workdir"]`，指明本题的代码工作目录。已有例子是 `/workspace/auth0-python`。
- **`md`**：复用前序的题目信息。本步只跟踪 `protocol`、`grading.swepro`、`grading.pre_commands` 和 `problem_statement`；需要提醒时先回看 md 字段说明，再回到下面的调用。

下面从当前 `swe.py:195–209` 裁剪，调用参数省略；两个独立的准备条件和最后的返回保留。

```python
await agent_sandbox.ensure_agent_user(...)  # 195：准备用户、目录访问与 Git 设置
if md.get("protocol") == PROTOCOL_SCALESWE:  # 196：本例进入此分支
    grading = md.get("grading") or {}
    swepro = grading.get("swepro")
    if swepro:
        await apply_before_repo_set_cmd(...)  # 200：按 swepro 配置准备
    pre_commands = grading.get("pre_commands")
    if pre_commands:
        await apply_pre_commands(...)  # 203：执行额外准备命令
await sb.write_file(...)  # 204–208：写入 PROBLEM_STATEMENT.md
return await _repository_tree(...)  # 209：返回初始 Git 树标识
```

**本次返回值是 `baseline: str`**：在工作区准备完成、Agent 开始运行之前取得的 Git 树标识。`_generate:285` 保存它，`298` 行将它传给 `git_diff`；这条比较关系可接回 [Step 002 的已有记录](/projects/source-reading/slime/step-002/#card-git_diff)。工作区变化留在原来的沙箱中。

#### 3.3 阅读导航与停止位置

先对照上面的三个输入和新返回值，再沿局部骨架阅读。此前对 `ensure_agent_user` 和两种准备入口的已读事实保留；本轮只为它们定位当前调用与需要复核的边界。

| 阅读位置与入口 | 看清什么 | 返回或继续位置 |
| --- | --- | --- |
| 入口 [prepare_workspace](#card-prepare_workspace) | 跟随沙箱对象、工作目录与题目配置，直到返回初始树标识。 | 先准备账号，再检查两项配置。 |
| ① [ensure_agent_user · 准备账号与目录](#card-ensure_agent_user) | 配置 Git 和目录访问，是否修改目录归属取决于后端。 | 回到 `196` 检查题目协议。 |
| ②.1 [apply_before_repo_set_cmd · 可选初始化](#card-apply_before_repo_set_cmd) | Scaleswe 的 `swepro` 有值时进入，有实际命令才写脚本并执行。本例跳过。 | 回到 `201` 独立检查下一项配置。 |
| ②.2 [apply_pre_commands · 运行额外准备命令](#card-apply_pre_commands) | 本例有 `pre_commands`，将命令写成脚本并在工作目录执行。 | 回到 `204` 写入题目说明。 |
| ③ [在工作区写入题目说明](#card-workspace-problem) | 以 `agent` 身份将题目文字写进工作区。[源码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L204-L208) | 继续 `209`，记录运行前的状态。 |
| ④ [_repository_tree · 取得基准](#card-_repository_tree) | 使用临时 Git 索引生成树标识，保留原有索引。 | `_generate:285` 用 `baseline` 接住结果。 |

`swepro` 和 `pre_commands` 是先后检查的两个条件，两项都有值时都可执行。沿用 auth0-python 真实题目的字段时，只有 `pre_commands` 触发；`swepro` 的旧教学例子独立保留，两份例子不拼成一次运行。题目字段来自既有资料，本轮不重新展开数据集加载。

### 版本说明

- **关键变化**：入口为 `_generate:285`；`prepare_workspace` 在写题目后返回 `_repository_tree` 的结果，旧版的 `None` 返回不再适用。整体骨架同步使用当前 `adapter`、`harness` 与统计收集调用。
- **可复用与需复核处**：两个准备命令函数的 AST 与 `2f231865` 相同，但 `pre_commands` 的脚本路径常量已由 `/workspace` 改到 `/tmp`；`ensure_agent_user` 的后端条件、路径处理和命令预算也有变化。默认 Sunabako 的 `write_file` 委托 SDK，旧 E2B 内部实现仅对应其分支。

{{< step-reading-panes overviewCalls="_generate" stage="3. 本步" tables="0" flow="slime/topics/01-coding-agent-rl/steps/step-007-prepare-workspace" >}}

## 短期记忆（Short-term memory）

<details>
<summary id="card-prepare_workspace"><code>prepare_workspace</code></summary>

[`examples/coding_agent_rl/swe.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L187-L209)

**使用场合**　`_generate` 已从 `boot_agent_sandbox` 取得就绪的 `sb`，接下来让 Agent 在本题工作区中运行。

**具体内容**　准备运行账号与 Git 设置，按题目配置执行可选初始化，写入题目说明，再取得当前工作区的 Git 树标识。

**本场景的输入与输出**

继续使用 auth0-python 真实题目的字段，问题是修复 PAR 请求格式。`row` 指该 JSON 中的 `row`。这里只列本函数需要的字段；原题目与旧版映射说明保留完整来源。

- **`sb`**：Step 006 已准备好的 Sunabako 操作对象，本例沿用默认 `proot`。假定所需代码仓库已在执行环境中；没有实际启动该题目镜像。
- **`workdir`**：下面的 `md["workdir"]`，指定本题代码目录。
- **`md`**：提供协议、准备配置与题目文字。此处的命令和题目直接取自原始字段，不另造一套任务。

```python
md = {
    "protocol": "scaleswe",
    "workdir": "/workspace/auth0-python",
    "grading": {
        "swepro": None,
        "pre_commands": row["pre_commands"],
    },
    "problem_statement": row["problem_statement"],
}
```

**正常交接的结果**：本函数返回 `baseline` 字符串；可选命令产生的变化和 `PROBLEM_STATEMENT.md` 留在同一个工作区。`baseline` 是 Git 树标识，本轮没有取得这道真实题目的具体标识值。下面先按准备命令成功的场景阅读，失败边界单独保留。

**1. 准备工作区的使用者（195）**

```python
await agent_sandbox.ensure_agent_user(sb, workdir)
```

继续使用原来的 `sb` 和 `workdir`，准备 `agent` 账号与 Git 安全目录设置。目录归属处理取决于后端；本例 Sunabako / `proot` 会跳过递归 `chown`。这一步不创建缺失的题目代码仓库。

需要回顾时看本步 ensure_agent_user 卡片，已接入当前执行沙箱的后端条件与命令预算，原认识保留。返回后继续 `196` 行的题目配置。

**2. 按这道题的配置整理工作区（196–203）**

```python
if md.get("protocol") == PROTOCOL_SCALESWE:
    grading = md.get("grading") or {}
    swepro = grading.get("swepro")
    if swepro:
        await apply_before_repo_set_cmd(sb, workdir, swepro)
    pre_commands = grading.get("pre_commands")
    if pre_commands:
        await apply_pre_commands(sb, workdir, pre_commands)
```

**跟住本例**：`swepro=None`，跳过第一项；`pre_commands` 非空，进入第二项。原命令包含 `git checkout 5564a75cd2a85c0a919be6c17883e4c418a7960c -f`，用于切到题目指定的基础版本。完整清理与 Git 命令仍见原始字段，本页不逐个展开。

两项条件独立检查；如果都提供，就先处理 `swepro`，再处理 `pre_commands`。准备命令在执行环境中运行，选择分支和组织调用的 Python 代码仍在 Slime 主机上。

第二段的条件判断、调用顺序和两个辅助函数体均未改变。移动的是脚本文件的存放位置，命令执行目录仍是 `workdir`。源码注释给出的原因是 `/workspace` 在某些后端可能归 root 所有，而脚本由 `agent` 写入；新版使用各沙箱自己的 `/tmp`。父函数新增的 `baseline` 返回在第 4 段，和这里的准备分派分别理解。

<strong id="card-workspace-problem" tabindex="-1">3. 把题目文字放进工作区（204–208）</strong>

```python
await sb.write_file(
    f"{workdir}/PROBLEM_STATEMENT.md",
    md.get("problem_statement") or "",
    user="agent",
)
```

本例写入 `/workspace/auth0-python/PROBLEM_STATEMENT.md`，内容是原题目的问题描述。这里交给 `write_file` 的是字符串；此前安装 CLI 时传的是本机包文件的 `Path`。

写入使用 `agent` 身份。后续默认 `SWE_PROMPT` 要求 Agent 读取这个文件再解决问题；本次写入只放好说明，尚未运行 Agent。写完继续到最后一行。

<strong id="card-workspace-baseline" tabindex="-1">4. 记下准备后的代码状态，交回 baseline（209）</strong>

```python
return await _repository_tree(sb, workdir)
```

`_repository_tree` 记录当前工作区中纳入比较的文件状态，返回 Git 树标识。**取基准的时间是准备完成之后、Agent 运行之前**，所以准备阶段已有的改动属于起点，后续比较关注 Agent 运行期间的变化。

返回 `_generate:285` 后，调用方用 `baseline` 接住字符串；原来的 `sb` 继续交给 `harness.run`。运行结束后，`_generate:298` 把同一个 `baseline` 传给 `git_diff`，与结束时的状态比较。

此处复用 Step 002 对 baseline 与 current 的说明。本轮已确认下钻 _repository_tree 卡片，沿临时索引、文件状态和树标识阅读，读完返回这里继续交回 `baseline`。

</details>

<details>
<summary id="card-_repository_tree"><code>_repository_tree</code></summary>

[`examples/coding_agent_rl/swe.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L241-L262)

**使用场合**　工作区准备完成后，需要记下 Agent 开始修改之前的代码状态；调用方等待 `harness.run` 返回后，`git_diff` 还会复用本函数再取一次状态。

**具体内容**　在执行环境中使用临时 Git 索引，先载入 `HEAD`，再按路径名单记录工作区的当前内容，写成 Git 树，取回并检查树标识。

**本场景的输入与输出**

输入是已有的沙箱操作对象 `sb` 和其中的 Git 仓库目录 `workdir`，仓库需要有可读取的 `HEAD`。为了看清三份状态的区别，本页使用独立的小型 Git 实验，展示路径写作 `/workspace/repo`；它与父卡的 auth0-python 题目分开，不把实验标识当成真实题目的结果。

Git 的索引（index）记录“路径对应哪份文件版本”，平常也是暂存区的依据。本例只展示同一个 `source.py`，完整实验文件见下方来源。

| 位置 | 调用前的 source.py 内容 |
| --- | --- |
| `HEAD` 指向的提交 | `result = 0` |
| 原暂存区 | `result = 1` |
| 工作区文件 | `result = 2` |

**返回值**是本地实验实际取得的 Git 树标识：

```python
tree = "ca43c1d572c91fd0a65fbccc2f3876240af68b0a"
```

这棵树记录工作区中的 `result = 2`；原暂存区仍是 `1`，`HEAD` 仍指向原提交。写入的 Git 对象留在仓库对象库中，临时索引等辅助文件在 Shell 退出时清理；业务文件没有被本函数改写。树标识对应完整实验，不只对应表格中的一个文件。

**下面前两段是源码拼出的 `cmd` 展开成 Shell 后的内容**，只把实验路径展示为 `/workspace/repo`。Python 先拼好这整串命令，到第 3 段的 `sb.exec` 才一次执行；不是分三次提交。Shell 中的动作发生在执行环境，Python 的调用与结果处理在 Slime 进程中。

**1. 准备临时索引，以 HEAD 为起点（245–250）**

```bash
set -e
cd /workspace/repo
agent_index=$(mktemp)
rm -f "$agent_index"
trap 'rm -f "$agent_index" "$agent_index.lock" "$agent_index.paths"' EXIT
export GIT_INDEX_FILE="$agent_index"
git read-tree HEAD
```

- `agent_index` 保存临时文件路径；先移除 `mktemp` 产生的空文件，让 Git 随后创建有效索引。`trap` 登记退出时清理索引、锁文件和路径名单。
- `GIT_INDEX_FILE` 让这次 Shell 中的 Git 命令使用临时索引，原暂存区不参与更新。
- `git read-tree HEAD` 先把原提交的文件状态装进临时索引。本例临时索引中的 `source.py` 此时是 `result = 0`，工作区文件仍是 `2`。

**2. 按工作区更新临时索引，再生成 Git 树（251–254）**

```bash
git ls-files -z --cached --others --exclude-standard -- . \
  ':(top,exclude)PROBLEM_STATEMENT.md' \
  ':(top,exclude).harness' > "$agent_index.paths"
git update-index --add --remove -z --stdin < "$agent_index.paths"
git write-tree
```

- `git ls-files` 列出临时索引中的已跟踪路径，以及未被忽略的未跟踪路径，写进 `.paths` 名单；题目文件和 `.harness` 不参与这次路径更新。
- `git update-index` 按名单读取工作区当前内容；`--add` 纳入新增文件，`--remove` 处理已删除文件。`-z` 让路径以 NUL 分隔，与上一步对应。本例临时索引中的 `source.py` 变为 `result = 2`，原暂存区中的 `1` 不动。
- `git write-tree` 根据临时索引写出树对象，并把树标识打印到标准输出。它没有生成新的提交，也没有把 `HEAD` 移到别处。

**3. 一次执行命令，取回并检查树标识（258–262）**

```python
_, out, _ = await sb.exec(cmd, user="agent", timeout=600, check=True)
tree = out.strip()
if len(tree) not in (40, 64) or any(c not in "0123456789abcdef" for c in tree):
    raise RuntimeError(f"Invalid repository snapshot: {tree!r}")
return tree
```

- `sb.exec` 执行前两段组成的完整命令，使用 `agent` 身份，超时参数为 600 秒，并检查命令失败。三项结果里只接住标准输出 `out`。
- `out` 是树标识加换行；`strip()` 去掉两端空白。随后检查长度为 40 或 64，且只含小写十六进制字符；这一步检查标识的形状。
- 返回到 `prepare_workspace`，再由它交给 `_generate` 的 `baseline`。同一函数在 `git_diff:266` 返回时叫 `current`，区别来自调用时机：前者在调用 `harness.run` 前取得，后者在该调用返回后取得。

`baseline` 和 `current` 各自保存一次快照的标识。工作区文件后来可以改变，已经取得的树标识和它对应的旧内容不会跟着更新；`current` 也不是 `_run_turn` 中维护的实时状态。

读完回到父函数的第 4 段，接清准备效果留在环境、树标识交回调用方这两种结果。

</details>

<details>
<summary id="card-ensure_agent_user"><code>ensure_agent_user</code></summary>

[`slime/agent/sandbox.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/sandbox.py#L409-L420)

**使用场合**　`boot_agent_sandbox` 已交出安装好 CLI 的 `sb`。`prepare_workspace` 在执行任务初始化、以 `agent` 身份写入题目文件前，先调用本函数准备这个用户及目录归属。

**具体内容**　把 `workdir` 拼入一条组合命令，通过 `sb.exec` 以 `root` 身份执行，确保 Linux 用户 `agent` 存在，按后端条件处理目录归属，再设置 Git 安全目录配置。正常返回 `None`。

**本场景的输入与输出**

承接 prepare_workspace 的输入示例：执行沙箱和 CLI 已就绪，镜像中的 `/workspace/auth0-python` 已存在；沿用 Sunabako / `proot` 场景。以下变化按正常路径推导，未在真实远端执行。

**输入：已有沙箱对象与工作目录。**

```python
# sb：boot_agent_sandbox 交出的 Sunabako 对象，运行方式为 proot
workdir = "/workspace/auth0-python"
await agent_sandbox.ensure_agent_user(sb, workdir)
```

调用处的 `agent_sandbox` 是 `sandbox.py` 模块的别名；`agent` 则是沙箱操作系统里的用户名。

| 名称 | 在本次调用中的含义 |
| --- | --- |
| `Sandbox` | 提供 `exec` 能力；本函数还按可选的 `emulates_root` 标记调整准备命令 |
| `sb` | 已有的本地 Sunabako 操作对象，通过它操作此前创建的执行环境 |
| `sb.exec(...)` | 本例进入 Sunabako 的 `exec`，由其 SDK 在对应环境执行命令 |

对象与执行环境的关系可回查 Step 006 的 Sunabako 进入记录；这里沿用已有对象。

**输出：返回 `None`，准备效果留在远端沙箱。**

| 项目 | 正常完成后的结果 |
| --- | --- |
| Linux 用户 | `agent` 已存在；原先没有时创建，并建立其主目录、指定默认 shell |
| 目录归属 | 本例 `emulates_root=True`，跳过递归 `chown`，沿用后端提供的访问条件；标记为假或缺失时才设置 `agent:agent` |
| Git 配置 | 系统级 `safe.directory` 增加 `*`，将所有仓库视为可信目录，避免因目录归属不同而拒绝操作 |
| 返回与交接 | 本函数返回 `None`；`prepare_workspace` 用原来的 `sb` 继续到 196 行查看任务配置 |

**源码与上述结果的对应关系（409–420）：**

</details>

<details>
<summary id="card-apply_before_repo_set_cmd"><code>apply_before_repo_set_cmd</code></summary>

[`examples/coding_agent_rl/swe.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L212-L222)

**使用场合**　`prepare_workspace` 已准备好 `agent` 用户和工作目录；在 `scaleswe` 场景下发现 `grading` 中有 `swepro` 配置，调用本函数补齐这道题指定的工作区准备。采用 `swepro` 评测分支时，`_grade_scaleswe` 也在应用代码补丁前，对独立的评测沙箱调用它。

**具体内容**　从 `swepro["before_repo_set_cmd"]` 读取已经给定的命令，补上脚本设置和进入工作目录的命令；准备脚本存放目录，把内容写到远端 `before.sh`，再以 `agent` 身份用 Bash 执行。生成的是包装这些命令的脚本；没有输入命令时直接返回。

**本场景的输入与输出**

本卡保留独立的 E2B 教学场景：工作目录为 `/workspace/repo`，`swepro` 中有一条构造命令。它用于说明本分支，与 prepare_workspace 当前的 Sunabako / auth0-python 场景分开；父卡的真实题目仍跳过本分支。下面按命令成功执行推导结果，未运行远端沙箱。

**输入：已有沙箱、工作目录、准备配置。**

`swepro` 来自样本的 `metadata.swepro`，经 `_metadata_scaleswe` 放进 `md["grading"]["swepro"]`。`before_repo_set_cmd` 是字典键，它对应的值就是事先提供的命令字符串；本函数读取这个值。

这层配置与 `pre_commands`、评测资料的关系，统一见 md 输入说明中的 grading。

```python
# sb：已就绪的 E2BSandbox；agent 用户与工作目录归属已准备好
workdir = "/workspace/repo"
swepro = {
    "before_repo_set_cmd": "mkdir -p .cache",
}
# swepro 在调用处来自 md["grading"]["swepro"]
```

**输出：远端脚本和它执行后的准备效果。**

远端 `/workspace/swepro_setup/before.sh` 中的完整内容为：

```bash
set -e
cd /workspace/repo
mkdir -p .cache
```

| 项目 | 本例的对应结果 |
| --- | --- |
| 脚本存放目录 | `/workspace/swepro_setup`，属主和属组设为 `agent:agent` |
| 写入的脚本 | `/workspace/swepro_setup/before.sh`，内容如上 |
| 执行脚本的效果 | 在 `/workspace/repo` 下确保 `.cache` 目录存在 |
| 函数返回值 | 正常结束返回 `None`；不返回脚本内容或命令结果 |
| 返回位置 | 回到 `prepare_workspace:201`，继续查看 `pre_commands` |

`.cache` 是脚本中的命令执行后产生的效果，写入 `before.sh` 本身只保存文本。脚本存放目录与命令执行时的工作目录是两个位置。

这里的“初始化工作区”指落实配置指定的前置操作。本例只创建 `.cache` 目录；只有命令本身包含安装动作时才会安装软件。完成这项操作后仍要返回父函数，继续其余准备和题目写入，题目的修复由后续 Agent 运行完成。

**1. 配置中的命令 → 脚本内容（214–217）**

```python
before = swepro.get("before_repo_set_cmd")
if not before:
    return
payload = f"set -e\ncd {workdir}\n{before}\n"
```

- **取出准备命令**：本例 `before` 是字符串 `"mkdir -p .cache"`。字典没有这个键或值为空时，直接返回 `None`，不准备目录、不写脚本，也不执行命令。
- **组装脚本文本**：把进入工作目录的 `cd` 和配置中的命令按行拼起来；`payload` 此时只是本地 Python 字符串。
- **设置脚本行为**：`set -e` 设置遇错退出策略；对于本例顺序执行的简单命令，`cd` 或 `mkdir` 失败时会结束脚本。完整适用条件见折叠来源。

**2. 脚本内容 → 远端文件 → 执行效果（218–222）**

```python
await sb.exec(
    "mkdir -p /workspace/swepro_setup && chown agent:agent /workspace/swepro_setup", user="root", check=True
)
await sb.write_file("/workspace/swepro_setup/before.sh", payload, user="agent")
await sb.exec("bash /workspace/swepro_setup/before.sh", user="agent", check=False, timeout=600)
```

- **第一次 `exec` 准备存放位置**：以 `root` 身份确保 `/workspace/swepro_setup` 存在，并把这个目录的归属设给 `agent`。它准备的是脚本目录，工作目录已经在前面准备好。
- **`write_file` 保存命令**：以 `agent` 身份将 `payload` 写入远端 `before.sh`；此时脚本中的 `mkdir -p .cache` 还没有执行。
- **第二次 `exec` 执行脚本**：以 `agent` 身份运行 `bash /workspace/swepro_setup/before.sh`。Bash 先执行 `cd /workspace/repo`，再运行准备命令；命令超时参数为 600 秒。
- **返回值的边界**：最后一次执行使用 `check=False`。在本例 E2B 实现中，脚本非零退出会作为命令结果返回，但这里没有保存或检查该结果；因此本函数返回 `None` 本身不能证明准备命令成功。文件操作或通信仍可能抛出异常。

这里沿用 E2BSandbox 的操作接口：本地调用 `sb.exec`、`sb.write_file`，对应操作发生在同一个远端沙箱中；SDK 内部实现本轮不深入。

</details>

<details>
<summary id="card-apply_pre_commands"><code>apply_pre_commands</code></summary>

[`examples/coding_agent_rl/swe.py`](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/swe.py#L225-L235)

**使用场合**　`prepare_workspace` 已准备好用户与目录，发现 `md["grading"]["pre_commands"]` 非空，调用本函数执行题目指定的准备命令。后面的独立评测也复用它，使工作与评测从相应的代码基线开始。

**具体内容**　接收一段命令字符串或命令列表，整理为脚本文本；加上 `set -e`，写入远端 `/tmp/__cagent_pre__.sh`；再以 `agent` 身份进入 `workdir`，用 Bash 执行这个脚本。

**本场景的输入与输出**

继续使用父卡中的真实题目 `auth0_auth0-python_pr671`，输入背景见 md 说明。命令来自原始数据节选，本页保留完整输入；只挑其中的切换版本动作解释用途，不逐项展开 Git 清理选项。没有运行远端命令。

**输入：已有沙箱、代码目录、该题目的准备命令。**

```python
# sb：父卡中已就绪的 Sunabako 对象；agent 用户与目录访问条件已准备
workdir = "/workspace/auth0-python"
pre = md["grading"]["pre_commands"]  # 真实题目提供的一整段命令字符串
```

`pre` 包含清理工作区、切换版本、整理 Git 状态等操作，其中一个实际子命令是：

```bash
git checkout 5564a75cd2a85c0a919be6c17883e4c418a7960c -f
```

这条子命令让仓库回到题目指定的基础版本。它是完整命令串的一部分；本函数执行时不会只保留这一句。

**输出：返回 `None`，准备效果留在沙箱中。**

| 项目 | 本例对应的结果 |
| --- | --- |
| 远端脚本 | `/tmp/__cagent_pre__.sh` |
| 脚本内容 | `set -e` 加上换行整理后的完整准备命令；全文保留在折叠区 |
| 执行目录 | `/workspace/auth0-python`，与脚本存放位置不同 |
| 命令成功时的效果 | 工作区按题目要求清理，代码切到指定基础版本，并完成命令中的 Git 状态整理 |
| 函数返回值 | `None`；没有向上交付退出码或输出文本，不能仅凭返回就断言命令成功 |
| 回到调用方 | `prepare_workspace:204`，接着写入题目文件 `PROBLEM_STATEMENT.md` |

**1. 命令字符串或列表 → 脚本文本（230–233）**

```python
if isinstance(pre, str):
    body = pre.replace("\\n", "\n")
else:
    body = "\n".join(c for c in (pre or []) if c)
```

- **当前走字符串分支**：把输入中“反斜杠加 n”这两个字符替换为真正的换行。本例命令末尾就有这样一处标记。
- **列表是另一种输入形式**：保留非空条目，用换行连接成多行脚本文本；本例不走该分支。
- **此时仍是本地文字整理**：`body` 是 Python 字符串，尚未改动远端仓库，也没有根据题目另造命令。

**2. 脚本文本 → 远端文件 → 工作区操作（234–235）**

下面只调整源码排版；`_PRE` 的实际值是 `/tmp/__cagent_pre__.sh`。

```python
await sb.write_file(_PRE, "set -e\n" + body, user="agent")
await sb.exec(
    f"chmod 755 {_PRE} && cd {workdir} && bash {_PRE}",
    user="agent", check=False, timeout=600,
)
```

- **先保存脚本**：`write_file` 把内容写入远端文件，第一行是 `set -e`。这一步保存命令文字，尚未执行其中的 Git 操作。
- **再执行脚本**：`exec` 设置脚本权限，进入 `workdir`，再用 Bash 读取并执行脚本。`cd` 在这一行中，因此脚本虽存放在 `/tmp`，其中的命令却在 `/workspace/auth0-python` 生效。
- **身份和时间参数**：写入与执行都使用 `agent`；执行调用的 `timeout` 为 600 秒。
- **结果处理边界**：`check=False` 时，非零退出可作为命令结果返回；本函数没有保存或检查该结果，随后正常返回 `None`。`set -e` 是脚本内部的执行选项，不能替代调用方检查结果；通信或文件操作仍可能抛出异常。

这里继续操作父卡中的同一个 `sb`；当前 [Sunabako 的执行与写入接口](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/sunabako_sandbox.py#L126-L155)将操作交给 SDK，本轮不继续展开其内部。题目文件的写入属于返回后的父函数操作，不在这个辅助函数中。

</details>

{{< reading-card-navigation >}}
