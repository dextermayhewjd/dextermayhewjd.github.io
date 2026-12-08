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
