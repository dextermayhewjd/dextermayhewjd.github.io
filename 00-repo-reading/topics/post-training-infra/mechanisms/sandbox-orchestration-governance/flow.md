# 沙箱编排、限流、超时回收与健康探测 · 阅读交流记录

[专题导航](README.md) · [机制主文](sandbox-orchestration-governance-mechanism.md) · [上层决策日志](../../flow.md)

## 2026-12-08 · `#5` 范围讨论：回收看 Kubernetes 还是具体框架？既有材料是否有效？

**用户**

> 请考虑一下这里沙箱资源的回收：我们应该看的是 Kubernetes，还是说对应的某一些具体框架里面是如何处理这些沙箱内容的？以及这里的沙箱就绪、RPC 超时和资源回收这些应该怎么读？我们之前各个框架写的内容还有效吗？

**助手要点（摘要）**

- 回收是三层接力：调用方（Harbor Trial 收尾、取消、超时）→ 沙箱服务（OpenSandbox 删除请求只表示受理）→ Kubernetes（控制器、`ownerReference`、到期删除）。Kubernetes 只在交接处回查，不单独通读。
- 就绪、RPC 超时、回收都按「谁发起、凭什么信号、失败后归到哪类」读，并接 `#14` 的 `ErrorPolicy`。
- 既有材料：`primers/d01-6` 与 PR 锚点页是 L1 白板与索引；Harbor H01–H05 使用提交 `500af913`，与 `#14` 的 `fdba28fc` 不同；OpenSandbox Topic 01/02、Kubernetes 与 Agent Sandbox 专题为已核对源码的阅读记录，可复用。

## 2026-12-08 · 四个视角与图法讨论，提出立项四块

**用户**

> 作为一个大厂的架构师、自身的心理与认知专家、教育学家，以及一个强化学习框架的维护者，你会怎么考虑去写这里对应的一个 mechanism？请在接下来的回答中给出他们的见解和一般使用的方法。一般会怎么画数字印的图？

**助手要点（摘要）**

- 架构师看责任分层与故障域（谁发起、谁确认、谁兜底）；认知视角控制一次引入的量，并先让读者预测「受理 ≠ 完成」；教育视角从「闭卷讲通一个正常场景加一个失败场景」倒推脚手架；RL 维护者先问沙箱故障时样本去哪。
- 三条硬不变量：基建故障不伪装成 `reward = 0`；每个沙箱最终有回收责任人；受理不等于完成。
- 图法：按问题选图型（生命周期状态图、时序/泳道、责任分层、嵌套超时、归类表），沿用 `#14` 定下的「一图一主线、分支进表、编号贯通」。“数字印的图”按时序图、状态图理解，待用户更正。
- 立项四块：主战场为就绪、超时、回收；留白冷启动限流、健康监控、基建失败丢弃、Kubernetes 剥离；主锚点 Harbor + OpenSandbox；待确认 Harbor 版本与目录形态。

## 2026-12-08 · 用户确认立项，追问限流与健康监控是否应纳入；建立 v1 草稿

**用户**

> 好的，那么请先创建这里出版的这个 sandbox 限流 超时回收和健康监测部分的内容搭建起来吧
> 我确认你说的这三个点。
> 但是签发能否启动限流，以及这边的健康监控，以及极限失败丢失，我觉得起码需要考虑前两点？
> 还是你觉得这里的前两点属于 OpenWhispr 的范畴，或者说对应 K8s 部分的范畴？

（语音转写：“签发能否启动限流”按“千并发冷启动限流”理解，“极限失败丢失”按“基建失败丢弃”理解，“OpenWhispr”按“OpenSandbox”理解。）

**助手判断（依据本地源码核查）**

- 两者都不只属于 OpenSandbox 或 Kubernetes，各层都有一部分：
  - **限流**：调用方有 SkyRL `AsyncRateLimiter`（速率令牌 + 并发名额，包住整次 `trial.run()`）和 Harbor `TrialQueue` 信号量；Harbor 把就绪探测降到每 2 秒一次以减轻控制面压力；服务端有 OpenSandbox K8s 客户端 `write_qps` / `read_qps` 令牌桶（已在 OpenSandbox Topic 02 Step 001 读过）。调用方这部分与 RL 训练直接相关，纳入主战场。
  - **健康**：就绪前的健康探测（Harbor `_wait_until_ready` 的终态快速失败与 `is_healthy()`、任务级 `run_healthcheck`）纳入主战场；运行期健康看板 Miles #4150 属可观测性，且合入晚于 `#14` 所用的 `cf91d625b3`，留白并归 `#13`。
  - **基建失败丢弃**：分类规则已在 `#14` 读过，本篇只在出口表引用，并加 SkyRL loss mask 对照；`miles #3617` 仍为 OPEN，留白。
- 确认的三点落实为：主战场 = 限流（调用方）+ 就绪与健康探测 + 超时归类 + 回收接力；Harbor 统一用 `#14` 的 `v0.25.0`（`fdba28fc`），H01–H05 的 `500af913` 只回链不混用行号；新建 3 文件轻量目录，主锚点 Harbor + OpenSandbox，SkyRL 作 RL 训练端轻量对照。

**本轮产出**

- 新建 [README.md](README.md)：核心问题、三条不变量、观察点、停止位置、固定版本表与显式留白。
- 新建 [sandbox-orchestration-governance-mechanism.md](sandbox-orchestration-governance-mechanism.md)（v1 草稿）：§0 图一生命周期（①–⑦）与图二三层对照；§1 两道限流闸；§2 三种「就绪」与 `_create_sandbox` 就绪等待；§3 嵌套超时与 `ErrorPolicy` 归类、SkyRL 对照；§4 回收接力、兜底表与按步骤编号的失败出口表；§5 代码核对清单（`code-check`）与上下游衔接。
- 登记：`domains.json`（`draft`）、总表精读列、`mechanisms/README.md`、`current-reading-list.md`（`#5` 保持 `☐`）、PR 锚点页回链、上层 `flow.md`。
- 当前状态：`draft`，待用户审图、带读与闭卷验收。

## 2026-12-09 · 厘清沙箱数据面/控制面接口，并将 §0 重构为纯 ASCII 四泳道图

**用户**

> 梳理 `#5` 图结构时追问：各框架（Harbor / Slime / Dressage / OpenSandbox）的沙箱接口如何划分？上传文件是否属于编排治理？认为原 §0 整体架构显乱、局部模块（如 `is_healthy` 与 `_wait_for_sandbox_ready`）对不上，要求参考 Slime / Dressage / Harbor H05 风格改用纯文本 ASCII 泳道图，并结合三角色审稿意见压短注释、收束跨步骤范围与顺延图号。

**核对与决定**

- 核对本地四仓抽象接口：Harbor `BaseEnvironment`、Slime `Sandbox` Protocol、Dressage `SandboxProvider` Protocol、OpenSandbox SDK `Sandbox` 均拆为「控制面（生命周期/健康/网络）」与「数据面（`exec` + 文件上传下载/读写）」；上传文件属于数据面接口，其失败后果（重试、异常归类、退出清理）归 `#5` 治理兜底。
- 核对固定提交源码确认图一全部符号：`OpenSandbox@c86fd198` `kubernetes_service.py` L1167 `create_workload`、L392/L1240 `_wait_for_sandbox_ready`、L1196/L1285 `delete_workload`，`client.py` L60–70 `write_qps`（默认 `0` 不限）；`Harbor@fdba28fc` `opensandbox.py` L83/L238 `use_server_proxy: bool = False`（默认直连 `execd`，可配置经 Server 代理）。
- 补齐第 4 泳道 `容器(execd)`，区分控制面（`[2][6]` 左三道）与数据面（`[3][4][5]` 穿到最右道）；图内仅作说明简化将 `kube-apiserver` 与 `K8s 控制器` 合并为一列（实际由 Server 写对象给 apiserver，控制器异步 watch）。
- 采用纯 ASCII 框线（`|` / `--->` / `...>` / `*` / `[1]–[7]`）彻底避免 East-Asian-Ambiguous 字符在不同终端下的对齐漂移；每条注释压在 ≤41 列（全行 ≤127 列）；图下保留「三条硬不变量」+「两条跨步骤范围（名额 `[1]→[6]`、`expireTime` `[2]→[7]`）」，600s 启动超时细节留给 §3。

**本轮修改**

- [sandbox-orchestration-governance-mechanism.md](sandbox-orchestration-governance-mechanism.md)：重写 §0 为纯 ASCII 四泳道图（图一），顺延后文图号为图二～图五并统一引用为「图一」。
- [README.md](README.md)：同步 §0–§4 导航表中的图号描述。
- 状态仍保持 `draft` 与清单 `☐` 未读。

## 2026-12-09 · 按 §0 同款纯 ASCII 四泳道重构 §1 限流，并核实读写令牌桶与 `async with` 细节

**用户**

> 读 §1 时追问：外层已限流为何 Server K8s 客户端还要 `write_qps`/`read_qps` 令牌桶？Python 侧各层究竟怎样挡人？要求用 §0 同款四泳道图画清 §1，并结合 7 条审稿意见（区分 SkyRL 与 TrialQueue 路径、补 informer 缓存与读闸条件、说明 `[2]` 读路径与 `[4]–[5]` 走 `execd`、突出 `[6]` 释放名额）确认修改。

**核对与修改**

- 固定提交复核：`SkyRL@0c1a0f02` `rate_limiter.py:61-165`（`__aenter__` 先消耗 `asyncio.Lock+sleep` 速率令牌，再取 `asyncio.Semaphore`；`__aexit__` 仅释放信号量）；`Harbor@fdba28fc` `queue.py:239-242`（独立跑批仅用 `asyncio.Semaphore`，含重试退避）；`OpenSandbox@c86fd198` `client.py:195, 224-235, 347`（同步 `threading.Lock+time.sleep`；建/删均过 `_write_limiter`，读先查 informer 缓存、未命中再过 `_read_limiter`）。
- 更新 [sandbox-orchestration-governance-mechanism.md](sandbox-orchestration-governance-mechanism.md) §1：新增 3 行“各层保护对象表”，将图二改写为与图一同款的纯 ASCII 四泳道图，补充 `[4]–[5]` 不消耗 `apiserver` 额度说明，并更新 4 条源码导读。
- 状态仍保持 `draft` 与清单 `☐` 未读。

## 2026-12-09 · 衍生系统设计推演独立沉淀（不塞入 `#5` 主文）

**用户**

> 追问 OpenSandbox Server Proxy（Python）与 `kube-apiserver`（Go）的多核利用差异、etcd 强一致写入与限流队列瓶颈、WarmPool 防 GPU 空转、以及万级并发下多套 K8s 集群（独立 etcd）与 Rollout 集群的扩展形态；确认通用系统设计推演不混入 `#5` 源码机制主文，单独落入 `post-training-infra/system-design-notes.md`。

**本轮产出**

- 新建 [../../system-design-notes.md](../../system-design-notes.md)（首条 `01 · 千卡/万级并发沙箱集群：控制面瓶颈在哪，怎样水平扩展？`），与 `mechanisms/` 严格保持 1:1 源码实证边界分离。
- `#5` 主文保持不动，状态仍为 `draft` 与清单 `☐` 未读。

## 2026-12-09 · 按 §0 同款四列纯 ASCII 泳道重构 §2 就绪与健康

**用户**

> 读 §2 时第一反应看不清“三层就绪”各自归谁管理；经三视角拆解后放弃纯文字表/伪代码树，改用与 §0 对齐的四列纯 ASCII 泳道图（横看归属、纵看 L1→L2→L3），并结合 7 条评审意见（拆回四列对齐 §0、补 L2 `_safe_kill()->kill()` 发给 Server 箭头、补 L1 失败抛回 Harbor 与 `@retry` 条件、补 L2 循环顺序、核对 `use_server_proxy`、标清 `[2]=L1/[3]=L2/[4]=L3` 与 `Trial._prepare`）确认替换 §2。

**核对与修改**

- 固定提交复核：`Harbor@fdba28fc` `opensandbox.py:83, 232-245` 确认 `use_server_proxy` 默认 `False`（默认直连 `execd`，可配置经 Server 代理）；`L378-502` 核实 `@retry(3)` 仅重试瞬态 SDK 错、`_wait_until_ready` 顺序为「查终态 → `is_healthy` → 判超时 → `sleep(2.0)`」且异常前先 `_safe_kill`。
- 更新 [sandbox-orchestration-governance-mechanism.md](sandbox-orchestration-governance-mechanism.md) §2：用四列纯 ASCII 泳道图（图三）替代原表与伪代码树，并按 `[2] L1 / [3] L2 / [4] L3` 精简对齐 3 条源码说明。
- 状态仍保持 `draft` 与清单 `☐` 未读。

## 2026-12-09 · 将 §2 图三定型为单张 5 泳道融合图（拆开 `Trial` 与 `Env` + `[*分界]` + 波浪线报错调用链）

**用户**

> 反馈 §2 原 4 列泳道存在 `L1/L2/L3` 与架构层级撞车、上下拆两张图翻找痛苦、或只写静态卡片看不到出错函数调用链的问题；选定参考 Harbor H05 拆出 `Harbor Trial` 与 `OpenSandboxEnv` 的单张 5 泳道融合图，并结合源码复核意见补齐 `[*分界]` 后的 `create_dirs/chmod/upload`（仍在 600s 超时内）、`_wait_until_ready` 默认路径说明、SDK 从 Server 获取 `execd` 端点后直连探测、以及 `sandbox_id` 与句柄入账时机提示。

**核对与修改**

- 固定提交复核：`Harbor@fdba28fc` `opensandbox.py:93, 421, 505-568`（默认 `_skip_health_check=False`；`self._sandbox = await self._create_sandbox(sdk)` 后继续执行 `create_directories`、`chmod 777` 与 `_upload_environment_dir_after_start()`，全程位于 `Trial._start_agent_environment` 的 600s `wait_for` 内，此段失败因句柄已入账归 `Trial._finalize` 删箱）；`OpenSandbox@c86fd198` `sandbox.py:750-790`（`create` 时向 Server 取 `execd_endpoint` 注入 `health_service`）及 `kubernetes_service.py:1167, 1240`（`create_workload`、`_wait_for_sandbox_ready`）。
- 更新 [sandbox-orchestration-governance-mechanism.md](sandbox-orchestration-governance-mechanism.md) §2：替换为单张 5 泳道融合图（每关先闭合正常请求返回、下挂 `+-若错` 波浪线真实函数调用链，中间独立 `[*分界]`），补齐 `sandbox_id` 与句柄入账提示及源码链接。
- 状态仍保持 `draft` 与清单 `☐` 未读。

## 2026-12-09 · 按全篇统一 5 泳道风格重构 §3 超时，并补齐 Server `60s` 与 Harbor/SkyRL 双视角表

**用户**

> 审阅 §3 超时部分的三套抉择方案，选定「全篇泳道图统一派」（5 泳道超时触发图 + 去重后的 Harbor 评测 vs SkyRL 训练双视角超时归类表）。

**核对与修改**

- 固定提交复核：`OpenSandbox@c86fd198` `config.py:878-882` 确认 `sandbox_create_timeout_seconds` 默认 `60s`（在 `[2]` 先于 Harbor 外层 `600s` 触发回滚）；`Harbor@fdba28fc` `opensandbox.py:710-727` 确认单条 `exec(timeout_sec)` 超时转换为 `ExecResult(return_code=1)` 返回给 Agent 而非直接终结 Trial；`SkyRL@0c1a0f02` `harbor_generator.py:400-462` 确认 `AgentTimeoutError` 直接 `break` 不重试且置 `loss_mask=[0]`，无 `verifier_result` 则换新 Trial 重试最多 2 次。
- 更新 [sandbox-orchestration-governance-mechanism.md](sandbox-orchestration-governance-mechanism.md) §3：图四改为带 `SkyRL` 左泳道与 `!` 触发点的 5 泳道纯 ASCII 图；下方表格去掉与 §2/§4 重复的 2 条非超时项，新增 `SkyRL 训练端` 对照列。
- 状态仍保持 `draft` 与清单 `☐` 未读。

## 2026-12-09 · 轻收口 §4 回收与失败出口总表，保持 3 文件轻量目录

**用户**

> 确认 `#5` 无需新增 `implementations/`，§4 图五保留现有 3 列结构，按预览更新纯 ASCII 框线、去重兜底说明并补齐失败出口总表。

**本轮修改**

- 更新 [sandbox-orchestration-governance-mechanism.md](sandbox-orchestration-governance-mechanism.md) §4：图五换为纯 ASCII 对齐框线；将与 §2 重复的兜底小表收束为第 1、3 条说明；失败出口总表统一为 `[1]–[6]` 编号，补齐 `[2]` Server 60s 回滚、`[*分界]` 前后删箱交接及 `[5]` Verifier 超时。
- `#5` 主文（§0–§5）至此整篇对齐完毕，状态仍保持 `draft` 与清单 `☐` 未读（待闭卷确认）。

## 2026-12-09 · `#5` 首轮闭卷校准，并在 `§0` 之上补入「脑内常驻口袋卡」

- 完成 `#5` 首轮 3 问闭卷与校准（已抓牢 `exec` 数据面不耗 `apiserver` 额度、基建失败绝不算 `reward=0`；补齐句柄入账前后删箱责任人、`24h expireTime` 兜底、共享 Server 写令牌桶与三类超时归类）。
- 经用户确认，完整保留 `#5` 原有 `§0–§5` 章节结构不动，仅在 [sandbox-orchestration-governance-mechanism.md](sandbox-orchestration-governance-mechanism.md#L5-L21) `§0` 之上新增极简「脑内常驻口袋卡」（3 条红线 + 4 行故障地图 + 不用背边界），把需要内化的直觉与按需查阅的字典彻底切开。已于 2026-12-09 经用户确认在 [current-reading-list.md](../../current-reading-list.md#reading-5) 将 `#5` 勾为 `☑ 已读`（文档状态保持 `draft`）。
