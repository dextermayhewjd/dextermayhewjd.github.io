# 实验复现与全链路 Trace / 可观测性 · 阅读交流记录

[专题导航](README.md) · [机制主文](repro-and-observability-trace-mechanism.md) · [上层决策日志](../../flow.md)

## 2026-12-07 · 对齐漏斗 Section 二 PR，按「方案 1 + Slime 内嵌 Span」落地 v1 草稿

**用户**

> 好的，那么先再重新看一下这里的实验复兴和全链路 trace 的可观测性，对这个 mechanism 先按照之前的 skill 或者说对应的方法，借鉴一下 agent sandbox 或者说 token into token out 的 continuity，看一下当时的流程。
> （贴出 2026-12-04 检索主稿全文）你有接见这里当时通过漏斗图筛选下来的 PR 里看那些这里的实验复现和 trace 的部分吗？
> 也就是说，这个方案不仅仅包含自动化评估部分，还有实验复现、全链路垂子可观测性以及沙浆变排部分。那么我们现在需要看的是这里的实验实现复现和全链路垂子可观测性部分，对吗
> 是否能够使用方案 1 的同时再加上 SLIME？因为 SAMPLE 中内嵌 SPAN 的部分，我记得我当时有简单读到过。
> 先给出这里的草稿

**助手核查与选型记录**

- 先对 `2026-12-04-eval-repro-sandbox.md` Section 二的 9 仓 PR 做了本地逐条核查：
  - **本机已落地直击 `#13`**：`verl #2345`（`rollout_trace.py`）、`AReaL #539/#591`（`perf_tracer.py`）、`slime #2298`（`trace_utils.py`）、`miles #1654` + `debug_data.py`。
  - **归口其他编号或非请求 Trace**：`miles #3354`（→ `#20`）、`verl #5986`（→ `#9`）、`miles #1405`（实为权重 witness 容错参数注入）。
  - **晚于本地提交或未 clone 的 PR**：`verl #8026`、`miles #4550/#4571/#1030`、`relax` / `skyrl` / `prime-rl` / `nemo-rl` 等仅作线索保留。
- 按用户最终选定 **方案 1 + Slime 内嵌 Span**，沿用 `#14` v2 轻量范式直接产出 3 文件专题草稿：
  - [README.md](README.md)：固定 4 仓版本表与上下游边界；
  - [repro-and-observability-trace-mechanism.md](repro-and-observability-trace-mechanism.md)：§0 开篇双小图（`ContextVar` 并发防串台 + 为什么裸重跑复现不出）→ §1 三家 Trace 落点对比（Slime `sample.trace` / AReaL `SessionTracer` / verl 外部平台）→ §2 Miles 一式三份录盘（JSONL sidecar / Parquet 看板列 / `.pt` 快照）→ §3 三层复现闭环（离线跳过采样回放 + CI 容忍 ULP 阈值注入 + 确定性边界）→ §4 白板错觉表与折叠函数树；
  - [flow.md](flow.md)：记录本轮核对结论与草稿产出。
- 当前状态：`draft`（v1 草稿待用户审阅开篇图并开展交互带读与闭卷故障验收；`#13` 保持 `☐` 未读）。

## 2026-12-08 · 借鉴 `#1` / `#3` / `#14`（v6）与五类标准图型，将主文重构为 v2

**用户**

> 好的，那我们再来看一下这里的 ripple 和 subseverity 的 trace 部分吧。我总觉得当时这里写的时候完全看不太明白。是否可以借鉴这里前面几个已经完成的 mechanism，例如 agent、sendable_harnessed，或者 token_in、token_out continuity，以及刚做完、刚整理完的 automated_evaluation_and_judge？先给出对应的方案，先不要具体写。
> 作为一个大厂的架构师、自身的心理与认知专家、教育学家，以及一个强化学习框架的维护者，你会怎么考虑去写这里对应的一个 mechanism？请在接下来的回答中给出他们的见解和一般使用的方法。一般会怎么画对应的图
> 好的，那么重新设计这几个核心图稿吧。先不写文件，然后看哪些一眼就能看透，哪些还需要调。
> 那么先按照这样来进行修改，后续再看一下这里的内容是否方便理解。

**诊断与图稿审阅对齐**

- 对比 `#1 Agent Harness`、`#3 TITO` 与 `#14 自动化评估（v6）`，定位 v1 草稿难读的 4 个原因：① 缺生命周期分层坐标图，4 个框架跨阶段混摆；② 案例每节更换主角，工作记忆外在负荷高；③ 主干全是静态概念框，没有真实函数交接泳道与阀门图；④ 首次理解材料与二次代码核对混杂，且漏了维度一 PR 锚点回链与三层分诊留白。
- 结合架构（三平面与读写分离）、RL 维护（动态样本 + 批非确定性 ULP 分叉 + 防监控反噬）、认知（单一恒定具象锚点 + 先单线基模后差分）、教学（先破直觉再给解药）四重视角，先在回复中输出 6 张新图稿供审阅确认后落盘。

**本轮修改（v2）**

- 重写 [repro-and-observability-trace-mechanism.md](repro-and-observability-trace-mechanism.md)：
  - **恒定具象锚点**：全篇锁定 `v10`（`rollout_id=10`）批次里的第 `#12` 号修代码题跑出异常 `0.0` 分；
  - **§0 开篇三图**：图一（同标尺撞墙对照：全局变量串台 vs `ContextVar`）、图二（复现二分对照：裸重跑故障消失 vs 离线短路回放 vs 在线对账注入）、图三（`① 在线留现场 / ② 分层落盘 / ③ 事后重演` × 四仓坐标表）；
  - **§1 在线留证（主锚点收紧为 Slime `18868a79`）**：图四直接叠在 `#1` 熟悉的 `_generate ↔ BaseAdapter` 双道泳道骨架上，标清“跨 HTTP 边界靠 `open_session` 显式传 `s.trace` 载体、协程内靠双 `ContextVar` 栈自动挂父子 Span”；AReaL 与 verl 退为图下 3 行落点对比表，细节收进 `<details>`；
  - **§2 分层落盘（Miles `cf91d625b3`）**：图五改为单对象 `Sample (#12)` 向右扇出 `.jsonl`（并立刻 `pop("messages")` 给 `.pt` 瘦身）、`.parquet` 看板点读列与 `.pt` 快照，`Polars` 行组与 `sample_occurrence` 细节收进 `<details>`；
  - **§3 事后回放（Miles `cf91d625b3`）**：图六将 `RolloutExecutor._get_rollout_data()` 画成管线双阀门盒（阀门 ① 短路采样专查下游，阀门 ② 在线采完对账 `prompt` 全等与 `response` 吻合率阈值后换回录盘），配 3 行排障选路表并显式交接算子级 `#9/#19/#20`；
  - **§4 代码核对清单**：对齐 `#14` v6 改为带 `#code-check` 锚点的三列表（`白板错觉 | 你需要记住的一句话 | 遇到时去哪查`），折叠区改为 7 行源码速查表与按锚点页 3 个子方向对齐的 PR 线索边界。
- 同步更新 [README.md](README.md)：补齐维度一 [PR 锚点](../../snapshots/2026-12-04/anchors/repro_and_observability_trace.md) 回链、`#code-check` 入口与三层分诊显式留白声明。
- 状态边界：`domains.json` 保持 `draft`，`current-reading-list.md` 的 `#13` 保持 `☐` 未读，待用户试读 v2、交互带读与闭卷验收。

## 2026-12-08 · 开始试读 `#13`：这个机制是什么意思？为什么一定要用协程里的 `ContextVar`？

**用户**

> 好的，那么我们现在来看一下这里的 repo and prosperity 中的 trace 部分吧。这里的机制是什么意思？为什么一定要使用携程当中的 context variable？
>
> （语音转写：“repo and prosperity”按 `repro and observability` 理解，“携程”按“协程”理解。）

**助手要点（摘要，非逐字）**

- 机制：给每道题在运行中留一条带时间戳的步骤记录（Span），随 `sample.trace` 走；事后再用录盘回放排障。本轮只讲在线留证与 `ContextVar`，对应主文 §0 图一、§1。
- 为什么用 `ContextVar`：同一线程内多个协程在 `await` 处交错，全局变量会被别的协程改写，线程局部变量也分不开（协程共享一个线程）；`ContextVar` 按 asyncio Task 隔离，使深层调用不改函数签名也能找到“当前是哪道题、父 Span 是谁”。
- 边界修正：“一定”过强——显式传参也能做，只是每层函数都要带 trace 参数；`ContextVar` 管协程内，跨 HTTP 靠 `open_session` 显式传载体（主文 §1 图四）。
- 状态：`#13` 仍为 `☐`，用户尚未复述，不记为已掌握。

## 2026-12-08 · 用户复述 `ContextVar` 与图一至图五，指出“注入”“图四/落盘”读不懂（修改稿待确认，未改主文）

**用户**（语音转写原文，有识别错误）

> 我来讲一下我对这里的理解。斜程 context variable 是为了保证每一个斜程返回的对应的 context 的 ID 是和这里的全局变量不完全绑定的，是绑定在上下我那个斜程真中的，实行完了之后才能回归。图 2 的内容还是说为什么需要整这里的持续采样的过程当中不能重新裸跑原体，这里给出了原因，并且在离线的短路回放的过程当中需要读当时的 rollout 具体是什么样子。在线对象注入，注入指的是这里的内容，我不是特别理解。图 3 的过程当中给出了四个框架具体在那一块做什么：slime 是通过 bind 的 trace 把 span 写进 sample trace 里面，随着样本走；arrow 我的理解应该是根据 session variable 根据对应的某一条 rollout 接入的是 weave 和 mlflow，重新放在了落盘和合放这里，后面会讲到。这里图 4 给出了对应的 trace，虽然我感觉我并没有看懂。图 4 这里强调的是三个不同维度的东西分别落盘：一个是这里的原始对话文本和工具调用，一个是给这里的 token 和 loss mask，一个是给这里的 logout 和 log probabilities。这三个是跟 token 以及对应的 loss mask 和 log probabilities 强相关的，是暗行给出对应的 token 和对应的 mask。瘦身和回放需要做的商量这一部分，我没有特别特别的理解。这里给出的是 miles 具体会怎样落盘对应的内容，但是这里的增加和对应的限似似乎没有对齐，需要修改一下吗？如果确定的话给出对应的修改的内容放在terminal当中

**认知记录（用户表述）**

- 已能说：`ContextVar` 绑在协程上而非全局；图二说明为何不能裸重跑、离线回放要读当时 rollout；图三 Slime 把 Span 写进 `sample.trace` 随样本走。
- 明确未懂：“注入”含义；图四（Slime 泳道）；“瘦身”与回放的关系。
- 待修正的个人表述：AReaL 接 Weave/MLflow（实为 verl，AReaL 写本地 JSONL）；三份落盘按“文本 / token+mask / logprob”分（实为 jsonl / parquet / pt，按谁来读分，parquet 同时含 tokens、loss_mask、logprobs）；“绑定在协程帧”应为按 asyncio 任务的上下文。

**助手要点（摘要）**

- 图号核对：主文图四 = Slime 泳道，图五 = Miles 一拆三，图六 = 双阀门；用户把落盘图称作图 4，是编号读错，主文本身对齐。真正未对齐的是图五“按谁来读分”与用户“按数据维度分”的读法，以及“注入”“瘦身”缺少一句话解释。
- 源码核对 miles@cf91d625b3 `debug_data.py`：parquet 6 列含 `tokens`/`loss_mask`/`rollout_log_probs`；`save_debug_trajectory_data` 写 jsonl 后 `metadata.pop("messages")`；`.pt` 为 `sample.to_dict()` 全量。
- 修改稿见聊天原文，待用户确认后再改主文；`#13` 仍为 `☐`。

## 2026-12-08 · 用户确认 4 处修改，已覆盖主文（v2.1）

**用户**

> 我认可按照这样的信息修改。

**本轮修改**：[主文](repro-and-observability-trace-mechanism.md) 图一后“协程帧”改为 asyncio 任务；图二后新增“注入”定义；图四前新增“首读只看三件事”；图五前新增“谁来读”对照表。`#13` 仍为 `☐`，`domains.json` 仍为 `draft`，用户尚未闭卷复述“注入”“瘦身”。

## 2026-12-08 · 用户自检：已建立最小心智模型，标出跨 HTTP 盲点与“实现过程偏空”体感

**用户**（语音转写原文）

> 这里是否重点应该还是在 Slime 和对应的 Verl 上？
> 我会觉得这里的实验复现全电路的 trace 是有非常多的层级在这里的。或许当前的 repo 和 observability 这里的 mechanism 写的已经足够好了，但是这里的机制并不是原子的机制。或者说，我阅读完原子机制之后，我觉得我知道了这里的 context variable 在这个写回的过程当中是需要对应的参数绑定写成。然后这里的图二，我的理解是这里不可能裸跑原题，因为可能过程当中那些链路是在线采集的，会出现对应的偏差，所以需要离线的能够回放，并且在在线的时候对账的时候，就需要能够做到入库的时候检查没问题
> 会少掉这里的 messages。
> 我的理解是，我当前对于这里的实验复修权的 enltrace 大概有一个对应的最小 meta 认知：即 context 的 variable 是能够保证上下文榜是认定在各自的 asequitinized task 当中的。并且这里需要跑三种两种轨迹：一个是短离线的短路回放，一个是在线的对账注入。并且这边给出了为什么裸充跑原体是会出问题的，并且这里的 slime 给出了跨 ttp http 的请求。这里的部分其实我是不了解的。最后包括 miles 这边给出的几种输出：一个是原始的对话文本，一个是之后的 tokens 和 lossmask 和对应的 log probabilities，以及最终受生之后按照整个 rowalt 存储的 dictionary。这些内容是否都应该存放在一个对应的地方？或者说，我虽然读懂了这些，但是总感觉对应的实现的过程当中会比较空。

**认知记录与未知边界**

- **已建立的最小心智模型**：识别出 `#13` 不是单一原子机制而是多层次叠加；理解 `ContextVar` 将上下文绑定在各自 `asyncio` task 中防串台；理解不能靠裸重跑原题复现故障，需分“离线短路回放”与“在线对账注入”；理解 Miles 三类输出（原始对话文本、tokens/`loss_mask`/logprobs、瘦身后的整步 rollout 字典）。
- **已澄清/待进一步确认的细节**：① 在线对账注入不是“入库前检查”，而是 CI 重跑时拿新采数据与既有基线 `.pt` 对账，通过后换回基线 `.pt` 进下游；② `pop("messages")` 是保留它才会让 `.pt` 少掉 `messages`（瘦身），删掉则会留存。
- **用户明确标出的未知与体感**：① Slime 跨 HTTP 请求透传 Trace 的具体过程尚不了解；② 询问三类落盘产物是否存放在同一处；③ 读完宏观机制后感觉具体实现过程“比较空”，邀请从架构师、认知学与教育学角度给出处理方式。
- **当前状态**：`draft`，`#13` 保持 `☐` 未读，待用户决定是否定点展开 Slime 跨 HTTP 源码、跑极简实感实验，或按当前层级留白收口。

## 2026-12-08 · 二阶内部生长：落地两篇 `implementations/` 源码切口（不建 `examples/` 独立脚本）

**用户**

> 那么，在这个基础上，是否可以按照我们之前面定下来的，给出具体的 implementation、给出具体的实例、给出具体的解释？并且，如果要更新的话，请在当前的 folder 当中给出这里对应的 folder tree 应该长什么样子。
> 好的，我觉得没有问题。那么，按照当前这个目录数，加上两篇 implementation 的切口，以及根本能运行的最小脚本，真的有必要吗？还是说直接把最小的脚本和对应的一份 comment 了解一下在做什么就可以？
> 不是，我的意思是这里需要给出两个 implementation，但是是否并不一定需要这里的 example，即纯 Python 的零依赖最小的脚本，这个部分可能是不太需要？

**本轮决策与落地**

- 按用户明确澄清（需要两篇 `implementations/` 切口填平“空感”，不需要另建独立的 `examples/*.py` 零依赖脚本目录），沿用本仓 `agent-sandbox-harness/` 与 `transfer-queue/` 一致的纯 Markdown L3 结构：
  - 新增 [implementations/cross-boundary-trace-propagation.md](implementations/cross-boundary-trace-propagation.md)：用 Slime `18868a79` 源码裁剪讲清双 `ContextVar` 不可变元组栈、跨 HTTP `open_session` 载体接力与完整 `#12` `sample.trace["events"]` JSON 标本，并对照 verl `e5a627cf` 进程内 `@rollout_trace_op` 抽样短路与 AReaL 批量刷盘；
  - 新增 [implementations/tiered-rollout-dump-and-replay.md](implementations/tiered-rollout-dump-and-replay.md)：用 Miles `cf91d625b3` 展示同一条 `#12` 样本在 `.jsonl`（`sample_occurrence` + `pop("messages")`）/ `.parquet` / `.pt` 三份文件中的真实字段切片与 `_get_rollout_data()` 双阀门源码，并对照本地核实的 verl `2b4ed682`（`#8026`）批不变前向算子路线。
- 同步更新 [README.md](README.md) 与 [repro-and-observability-trace-mechanism.md](repro-and-observability-trace-mechanism.md) 入口跳转；继续不预建 9 仓 `reports/`，状态保持 `draft`，`#13` 保持 `☐` 未读。

## 2026-12-08 · 对齐切口一的「左代码 + 右状态」版式，重构切口二 `tiered-rollout-dump-and-replay.md`

**用户**

> 已经有另外一个 Gemini agent 完成了，你就不需要修改这里了。但是我觉得同样的 cross boundary trace propagation 的部分的机制可以用在当前的切口二，也就是 tile、rollout、dump、and replay 这个部分。请看一下，如果是这样的话，你觉得你会怎么改？
> 先不要直接改，而是在 terminal 中给出大致对应的方案。
> 我也觉得，主要是原本这边只给出了 dump directory。虽然我知道里面具体每一个被 dump 的大概内容长什么样子，但我并不知道这边到底是怎样生成的。我觉得这是一个比较严重的问题。那么先按照你的这个方式去替换吧，后续如果不对的话再考虑调回。

**本轮修改**

- 按终端预览确认稿更新 [implementations/tiered-rollout-dump-and-replay.md](implementations/tiered-rollout-dump-and-replay.md)（未改动切口一 [cross-boundary-trace-propagation.md](implementations/cross-boundary-trace-propagation.md)）：
  - **§2（分层落盘生成过程）**：锁定 `#12` 题 `s12.tokens = [10, 20, 64, 65, 91, 92]`（`resp_len=4`），新增 `save_debug_rollout_data` 的「左执行顺序代码 + 右内存 `s12` 状态与磁盘产出」等宽双列块，直观展示第 ① 步写 `.jsonl` 后第 ② 步原地 `pop("messages")` 如何让第 ④ 步写 `.pt` 自动瘦身；将 `sample_occurrence`、`row_group_size=8` 与 `.tmp` 原子替换收进 `<details>`；
  - **§3（双阀门变量替换过程）**：沿用同一组 `#12` 数字，新增 `RolloutExecutor._get_rollout_data` 的「左代码 + 右变量指向与口算对账状态（`3/4 = 0.75 > 0.70`）」双列块，标清 `data` 在第 ② 步从今早带 ULP 微漂的新采样被换回昨晚录盘的位置与原因；
  - **§4（verl `#8026` 对照）**：补入本地 `verl@2b4ed682` 的 `FSDPEngine.__init__` 与 `_sampler_chunk_logprobs` 真实裁剪代码（纠正原稿按提交文字误写的 `logprobs_from_logits_sampler` 为实际源码函数 `_sampler_chunk_logprobs`），将 `chunk_size=2048` 显存重算与 `torch.bmm`/NCCL 恢复细节收进 `<details>`。
- 状态仍保持 `draft` 与清单 `☐` 未读。

## 2026-12-08 · 诊断切口二 `§4` 理解卡点，补齐「RL 同一步训推两次计算 `logprob`」前提并去黑话

**用户**

> 其他我觉得都能够理解，但是最后面的 "4. verl" 的对照的批不变，到底是什么意思？我这边真的不懂。（贴出此前与其他模型关于 micro-batch 8 vs 4、收银员算账、四舍五入与对照表的问答记录）我之前已经和 Opus 5.5、Sonnet 还有你的小模型 Neo Lo 都聊过了，还是不理解。你现在来帮我看一下吧，你看看能不能从我的回忆、一系列的回复当中判断出来，我到底哪里不理解。并且在最后的 terminal 中打印出来，告诉我我应该怎么看，或者说要做什么。
> 那么我们在这里来修改一下这边的 virl 部分。这代码或许需要保留，但是重要的是，我们当时到底卡在哪里了，以及这里 PR 到底想要解决的是什么东西。按照你刚才的内容在这里进行修改，就只要修改 Viru 对照不靠路盘阀门，怎么从算子源头做到批不变，或许这个标题也可以修改看你把

**卡点诊断与本轮修改**

- 从用户关键追问（“为什么同一条样本会在不同批次里各算一次？最后到底比的是什么？”）定位出三处真正卡点：① 此前解释只谈“1 卡 vs 2 卡单测”，漏讲了 **PPO/GRPO 每一步本来就要对同一条样本在推理侧（动态大 batch）和训练侧（固定小 micro-batch）各算一次 `logprob` 并做差**，拼批差异引起的浮点底噪会掩盖权重漏同步等真 bug；② 未先切掉前两节 Miles“存/读 `.pt` 文件、比 token ID”的剧本，导致与 `verl #8026`（不存文件、比固定 token 的 `logprob` 小数）串戏；③ 末尾对照表提前塞入了属于 `#9 训推分布对齐` 的 `GEMM`、`融合 loss 核` 等黑话。
- 仅重写 [implementations/tiered-rollout-dump-and-replay.md](implementations/tiered-rollout-dump-and-replay.md) 第 4 节（`§1–§3` 未动）：
  - 标题改为 `## 4. verl 对照（#8026）：不存文件，怎样让推理大 batch 与训练小 batch 算出同一个概率？`；
  - `§4.1` 开头先切断“存文件”串戏，用同一次 RL 训练第 1 步（同一权重 `W0` 下推理 `batch=38` vs 训练 `micro-batch=8` 对同一个 token `64` 算出的 `logprob` 对账图）讲明 PR 要清除浮点底噪抓真 bug 的真实动机；
  - `§4.2` 保留 `enable_batch_invariance()` 与 `_sampler_chunk_logprobs` 真实裁剪代码，明确标出与 [#9 训推分布对齐](../../current-reading-list.md#reading-9) 的阅读边界；
  - `§4.3` 将对照表改写为大白话四行（首行直接对比“存不存文件 / 比的是词还是概率小数”）。
- 状态仍保持 `draft` 与清单 `☐` 未读。

## 2026-12-08 · 收尾切口二：核对 `#8026` 证据，修正 `0 mismatch` 的理解，并归类三条路线

**用户**

> 追问“批不变核”“规约”“拼”、A/B 两次运行、Miles 与 verl 各自比什么；要求给证据；最后问 Slime 主动观察、Miles 与 verl 被动观察是否可作为收尾。

**核对与修正**

- 读本地 `verl@2b4ed682`（PR #8026）说明与 `tests/workers/test_engine_batch_invariant_on_cpu.py`：`0 mismatch` 比的是**训练 logprob 对 vLLM rollout logprob**，1 卡 micro-batch 8 与 2 卡 micro-batch 4 各自对同一份 rollout 比较；此前对话中“只在不同切分之间比较”的说法有误，已纠正。
- 该结果依赖“模型侧算子对齐（原型，verl-omni#637）”，反向传播不在声明内；GPU 数字引自 PR 作者记录，本机未复跑；PR 提到的 `test_logprobs_from_logits_sampler_on_cpu.py` 本机不存在。
- 用户的“主动/被动观察”分法修订为三条路线：Slime 运行时主动追踪、Miles 事后录盘留证、verl 从算子消除差异（不属于观察）。

**本轮修改**

- [implementations/tiered-rollout-dump-and-replay.md](implementations/tiered-rollout-dump-and-replay.md)：§4.1 加限定；§4.2 后新增证据表；§4.3 后新增三条路线归类句。未整段覆盖前一轮重写的 §4。
- 状态仍保持 `draft` 与清单 `☐` 未读。

## 2026-12-08 · 闭卷验收第 1 次作答：第 2、3 题通过，第 1 题有一处跨边界原因偏差（`#13` 暂保持 ☐）

**用户**（闭卷作答，语音转写原文）

> 需要在 Open Session 显示传一次载体的原因，是因为 HTTP 需要将推理端的内容放到对应的沙箱当中。写完了 JSON 要 pop，因为已经写进去了。阀门对完账之后，反而把昨晚的路盘换回去交给下游，是因为当前的阀门只是用来查看给训练的内容是否正确。Vero 的批不变，Vero 的批不变是直接在训练批次和推理批次，按照相同的算子和运算方式来确保中间没有任何 mismatch。为什么需要在同一次的二 L 训练里清掉并 PP 带来的浮点底噪？因为如果一个噪音继续往下传的话，那么可能出现滚雪球的效应。去掉底噪也是为了保障当前在框架中的任何内容修改过程当中没有出任何错误。

**核对结果（助手）**

- **第 3 题（verl 批不变）通过**：准确抓住“训练批次和推理批次走相同算子与运算方式保证无 mismatch”，以及“清掉拼批浮点底噪既防误差滚雪球，又保障改框架代码时不掩盖真错”。
- **第 2 题（落盘与双阀门）基本通过**：准确抓住写完 `.jsonl` 后 `pop("messages")` 是因为已写进侧边文件、避免重复存进 `.pt`；对阀门 ② 补齐一句因果——对账是验今早推理没被改坏，换回昨晚录盘交给下游是为了不让本步允许的微小 ULP 漂移在后续多步训练里滚雪球。
- **第 1 题（跨 HTTP 边界）需微调一处方向**：不是“HTTP 把推理端内容放到沙箱中”，而是**沙箱里的 CLI 发 HTTP 请求回调框架外的 `BaseAdapter`，HTTP handler 跑在独立上下文/事件循环里，rollout 协程的 `ContextVar` 跨不过 HTTP 边界（初始栈为空）**，因此必须提前经 `open_session(sid, trace=...)` 把载体存进会话表；verl 的循环在本进程协程内，不跨 HTTP 代理，故无需此步。
- **同步文档修缮**：顺手修正主文 [repro-and-observability-trace-mechanism.md](repro-and-observability-trace-mechanism.md) 图六右框对齐与末尾关于 `verl #8026` 的旧证据边界表述。
- **状态**：待用户一句话补确认第 1 题（或明确指示直接按当前理解勾为 `☑ 已读`），截至本条 `current-reading-list.md` 的 `#13` 仍为 `☐`。

## 2026-12-08 · 用户确认收口：`#13` 勾为 `☑ 已读`（文档保持 `draft`），推进至 `#5`

**用户**

> 好的，我觉得差不多清楚了，可以进下一步。虽然我觉得这里的 context variable 也还是蛮重要的。

**收口记录**

- 经用户明确确认，将 [current-reading-list.md](../../current-reading-list.md#reading-13) 中的 `#13` 勾为 `☑ 已读`；`domains.json` 文档状态保持 `draft`（三态解耦，与 `#14` 一致）。
- 个人重点留痕：用户特别提到 `ContextVar` 很重要，后续可随时结合 Python 异步与并发专题的 `24.2 · ContextVar token/reset` 巩固（在切口一已留好直达入口）。
- 下一步衔接：阶段 1 最后一项 **`04. #5 沙箱编排、限流与排障`**（Harbor + OpenSandbox 双锚点草稿已就绪）。
