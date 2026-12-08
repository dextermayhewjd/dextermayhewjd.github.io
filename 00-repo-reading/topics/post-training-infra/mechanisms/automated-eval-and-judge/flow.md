# 自动化评估体系 · 阅读交流记录

[专题导航](README.md) · [机制主文](automated-eval-and-judge-mechanism.md) · [上层决策日志](../../flow.md)

## 2026-12-07 · 确定 3 文件轻量结构与「Harbor + Miles（附 verl 对照）」双锚点，生成 v1 草稿

**用户**

> 好的，那么按照当前的 token in、token out 和外部 agent harness 的杀向，那我们现在应该看的是自动化评估体系、实验线完整的 trace 可可观测性以及杀向编排，对吗？
> 好的，那么按照之前的 agent sandbox harness 和 token in token out 的方式，当前应该如何在 mechanism 当中具体查看这个自动化评估，到底应该如何构建？
> 重点看一下 agent、sandbox、harnessed 文件夹下的文件数，以及 token in、token out 的文件数，还有当时应该有的针对的 flow。应该有讨论类似 mechanism 的构建顺序。
> 好的，那么按照这里的对应结构来展开这里的 automatic evaluation and judge。呃，毛点使用的是，你推荐哪一个呢？因为我们其实已经看过 SLIME 和 HARBOR，但没有看过一步旁路的 miles。国内使用 verl 的方案会比较多。那还是看这里的 B 呢，还是 A？但是 HARBOR 目前似乎变成了主流的方式。
> 按照这里的推荐方式，我选择 1。

**助手对齐与范围确认**

- 对照 `agent-sandbox-harness/`（17 文件）与 `tito-token-continuity/`（3 文件）及两份 `flow.md` 的复盘结论，确立沿用 **3 文件轻量结构 + 4 步顺序**构建 `#14 自动化评估体系`（不先建 `implementations/` 与 9 仓 `reports/`）。
- 按用户最终选定的 **方案 1**：以 **Harbor `v0.25.0`（`fdba28fc411e47e8765420a1a063b4918fce3def`）** 作为微观单任务 Verifier / 异常硬隔离主锚点，以 **Miles（`cf91d625b3074f480b31ddcfd6604298407899f3`）** 作为宏观训练期异步旁路 `EvalDispatcher` / `EvalFleet` 主锚点，并附 **verl（`e5a627cf55c94d85406556854c2c1a22db4ff5e7`）** `RewardLoopWorker` + `RateLimitedRewardManager` 作为 LLM-as-Judge 轻量对照。

**本轮产出**

- 新建 [README.md](README.md)：定义核心问题、观察点、停止位置与双锚点固定版本入口表。
- 新建 [automated-eval-and-judge-mechanism.md](automated-eval-and-judge-mechanism.md)（v1 草稿）：
  - §0 · 开篇双图（图一：确定性 Verifier vs 启发式 LLM-as-Judge 的输入输出；图二：合法失败 / 预算耗尽 / 评分器异常 / 基建故障四路分流）；
  - §1 · Harbor `SingleStepTrial` 到 `Verifier.verify()` 与 `ErrorPolicy` / `TrialResult.reward_valid` 的硬隔离机制（图三 + 决策表）；
  - §2 · `verl` `RateLimitedRewardManager` 三层限流与 `reward = 0.0` 软兜底工程坑对照（含 Miles `none_reward_ratio` 防呆旁注）；
  - §3 · Miles `EvalDispatcher` + `InferenceControllerEvalFleet` 双轨时序（图四）、3 种部署形态、Pin 回读纪律与 7 种 `EvalSkip` 归因 / `--ci-test` 门禁；
  - §4 · 3 条极短源码入口树、串联 `#1 → #14 → #13 / #5` 上下游交接及跨仓 PR 线索。
- 登记更新 `domains.json`、`README.md`、`mechanisms/README.md`、`current-reading-list.md` 与上层 `flow.md`。
- 当前状态：`draft`（v1 草稿完成，待用户审阅图稿并展开交互带读与闭卷故障验收；`#14` 保持 `☐` 未读）。

## 2026-12-07 · 按「先双小图 + 主干瘦身 + 细节折叠」重构主文为 v2

**用户反馈与方向对齐**

- 用户提出改进意见与示例结构：保留同篇双主线（Harbor 单题评分 + Miles 异步批次），但原 v1 一上来过于细碎；应先用两张最小图交代“一道题怎样得有效分”和“`v10 → v12` 分数记到哪版”，把详细的函数调用树与重表收进折叠区按需打开，章末用“白板错觉 vs 生产现实”三行表收束。

**本轮重构（v2）**

- 重写 [automated-eval-and-judge-mechanism.md](automated-eval-and-judge-mechanism.md)：
  - **§0 开篇双图**：改为“补丁 → 4 路分流（含沙箱故障跳评重试、有效 1/0 与无效分）”和“`v10` 前台导快照 → 校验引擎版本 → `v12` 返回记回 `v10`”时间轴，点破评测滞后（观测延迟）与 `#6 Staleness`（样本漂移）的区别；
  - **§1 Harbor**：主干只留 4 路简图与紧贴图下的 6 行 `TrialResult.reward_valid` 源码，把 `SHARED/SEPARATE`、`Verifier.verify()` 5 步及完整 `ErrorPolicy` 表格收进 `<details>`；
  - **§2 verl 对照**：主干直接并排展示真实 `0.0` vs 超时兜底 `0.0` 返回字典与 3 行硬隔离/软打标对照表，`RewardLoopWorker` 路由与 RPM/TPM 三层限流收进 `<details>`；
  - **§3 Miles 异步旁路**：主干保留精简双轨泳道图（标清前台导出短等与后台并行）及 3 条核心纪律，3 种部署形态、7 种 `EvalSkip` 归因与 `_retire` GC 收进 `<details>`；
  - **§4 收束与入口**：新增 3 行“白板错觉 vs 生产现实”对照表与上下游交接表，将 3 棵带行号函数调用树与跨仓 PR 线索收进 `<details>`。
- 同步更新 [README.md](README.md) 主入口标题与节次简介；状态仍保持 `draft`（未做闭卷验收）。

## 2026-12-07 · 按 `repo-reading-mechanism-study` 审计修复（补齐锚点回链与显式留白）

- 对照新建立的 [repo-reading-mechanism-study](../../../../../.agents/skills/repo-reading-mechanism-study/SKILL.md) 7 项量表与维度一 [PR 锚点页](../../snapshots/2026-12-04/anchors/automated_eval_and_judge.md)，补齐三处合规修正：
  1. 在 [README.md](README.md) 与 [automated-eval-and-judge-mechanism.md](automated-eval-and-judge-mechanism.md) 顶部和检索条目补充维度一 PR 锚点页直接回链；
  2. 在 [README.md](README.md) 显式声明“主战场（单题 Verifier/Judge 异常隔离 + 异步旁路 EvalFleet）”与“外围显式留白（统一 Eval CLI / Step-Wise / Eval-Only）”三层分诊边界；
  3. 修正主文 `L51` 错误处理注释表述，并将末尾折叠区跨仓 PR 线索按锚点页 3 个工程子方向重新归类（不再把 Eval CLI 混入全异步旁路条目），补齐未核查/未 clone 框架边界说明。
- 状态仍保持 `draft` 与清单 `☐` 未读，待进入 `§0` 审图与闭卷验收。

## 2026-12-07 · 对齐 H05 风格重构主文为 v3（§1–§3 函数调用树 / 真实函数泳道图 + §4 去重收束）

**用户反馈与设计定稿**

- 对比既有 [Harbor H05](../../../../repositories/harbor/topics/01-trial-sandbox-backend/steps/step-005-trial-job-result/README.md) 阅读体验后，确认调整方案：**§0 保留跨框架概念双图**；**§1（Harbor）** 按用户要求保留原 v2 图三与 `reward_valid` 结构；**§2（verl）** 改为带真实函数名的限流调用树（直出真/假 `0.0` 返回）；**§3（Miles）** 升级为 H05 同款带真实函数名与注释列的 3 列横向泳道图；**§4** 删除与正文重复的三棵函数树，改为 7 行源码文件与行号速查表。

**本轮更新（v3）**

- 重写 [automated-eval-and-judge-mechanism.md](automated-eval-and-judge-mechanism.md)（全部函数名经本地 `harbor@fdba28fc`、`verl@e5a627cf`、`miles@cf91d625b3` 核验）；
- 同步更新 [README.md](README.md) 入口简介；状态仍保持 `draft`，待完成闭卷验收。

## 2026-12-08 · 澄清：Harbor / verl / Miles 不在同一层，Miles EvalFleet ≠ Judge 模型

**用户**

> 我记得我们当时已经看过 Harbour 通过 RUN 一次具体的 agent 来完成对应的 solution，然后收集任务指定的制品后，停掉对应的环境，再单独打开对应的 verify。verify 要么是在原定的沙箱当中进行评分，要么是在另一个沙箱当中评分。所选的分支首先需要上传对应的 direction，然后再运行对应的测试代码，最后达到最终的 verifiable result。这是 Harbour 的解法。
>
> 然后换成 verbal 之后的话，变成的是采用 discriminative reward model 或者说 generative reward model 评分函数，来得到对应的 reward 以及一系列的 extra information。
>
> 然后如果是 Miles 这里，Miles 反而是在训练完成之后，对应的达到对应的 model 的快照了之后，放在后台进行独立的验证。但是和 reward 之后，单独的推理部分的 model 合起来有什么区别，我不是特别理解。

**助手要点（摘要，非逐字）**

- 用户对 Harbor、verl 的复述基本正确；小修正：`SEPARATE` 上传的是 Agent 产物（`solution.py`），`Verifier.verify()` 上传的是题目作者的测试目录；“verbal”指 verl。
- Miles 修正：不是“训练完成后”，而是训练途中到评测间隔时导出快照（如 v10），训练继续推进，后台用独立引擎评测。
- 区分两个维度：**谁在生成回答**（被训练策略的某版快照 vs 固定 Agent）与**谁在打分**（测试脚本 / 规则 / DisRM / GenRM）。Harbor Verifier、verl RewardLoop 属“打分”侧；Miles EvalFleet 属“用哪版权重生成并记到哪版”的编排侧，对应 Harbor 里 `_run_agent` 一侧而不是 `Verifier`。
- Judge/RM 服务 = 冻结的另一个模型给已有回答打分；EvalFleet = 被训练模型的快照副本生成回答，结果只进 eval 指标不进梯度，须 pin 版本。一个 eval 点上两者可同时出现：EvalFleet(v10) 生成 → 评分函数/Judge 打分。
- 证据边界：`_eval_checkpoint` 通过 `eval_generate_rollout`（`--eval-function-path`，可与 rollout 函数相同）取得带 reward 的样本（miles@cf91d625b3 `rollout_executor.py`）；Miles 默认评分的具体函数未逐行核对。尚未记为用户已掌握。

## 2026-12-08 · 追问：Miles 评测数据与 Slime 评测的区别；PPO/GRPO/DPO 与奖励来源；后台评测是否真与训练无关

**用户**

> 那么，这里自动 Miles 部分的自动化评估得到的 RolloutData 和即根据 SLIME 直接修改构建得到的评测方式有什么不同呢？也就是在一般情况下，是通过要么通过 PPO，要么通过 GRPO 的方式来得到对应的奖励函数。那 PPO 的方式或者 DPO 的方式，应该是 Virro 当中的 Discriminative Reward Model 或者 Generative Reward Model，或者像 Hubber 一样直接跑对应的 Test。但是 Miles 的部分的后台，后台独立评测是真的只针对于评测而和训练无关吗？

**助手要点（摘要，非逐字）**

- PPO/GRPO/DPO 是“奖励怎样变成优势/损失”的优化算法；规则、测试、DisRM、GenRM 是“奖励从哪来”。二者正交，不能一一对应。评测不做优势/损失计算。
- 数据格式：Slime `eval_rollout_single_dataset` 返回 `{dataset: {rewards, truncated, samples}}`（`generate_and_rm(evaluation=True)`，同训练的生成+奖励路径，评测时关闭 `use_score_centering`）；Miles `log_eval_rollout_data` 消费同形态的 `data[key]["rewards"/"samples"]`。形态相同，差别在运行位置、版本绑定和失败处理。
- 数据流：评测样本只进 `log_eval_rollout_data` / debug 落盘，不经 `convert_samples_to_train_data`，不进梯度。控制流/资源：HF 导出占用训练侧（`_export` 可能 onload/offload actor）、`eval_max_in_flight` 队满且非 skip 时训练循环等待最老评测、共享引擎模式直接阻塞、`--ci-test` 下跳过会抛 `RuntimeError`、`metric_checker.on_eval`。
- 证据：slime@本地 HEAD `8ec3d9ed`（`slime/rollout/sglang_rollout.py`，与此前引用的阅读版本未必一致）、miles@cf91d625b3（`train_async.py`、`eval_dispatch.py`、`metrics.py`、`rollout_executor.py`）。尚未记为用户已掌握；评测结果是否被用于自动选 checkpoint 未核对。

## 2026-12-08 · 追问：Miles 是否只是“快照 + 引擎 + 评测”，不产生 reward？

**用户**

> 那么我是否可以理解为，这边的 Miles 他做的内容只是一个对应的 model，得到一个对应的快照之后，单独开启一个 model 的引擎，然后进行对应的测试，但本身并不产生 reward 或者一系列其他的内容，而只是使用一个训练的特定版本来做对应的评测？是我的理解？
> 但 Hubber 本身可以返回对应的 reward，但 Vero 也可以，Vero 这里也是 reward loop worker。那么我是否可以理解，我这边也是产生对应的 reward，但 Miles 更多的只是像评分，而并不一定产生对应的 reward 对吗

**助手要点（摘要，非逐字）**

- 前半句对 `EvalFleet` 层成立：`eval_fleet.py` 文档为 “Weight delivery only”，只 pin 快照并校验版本，“Who generates is the eval fn's business”。
- 后半句需修正：评测函数 `eval_rollout_single_dataset` 对每条样本调用 `generate_and_rm(evaluation=True)`，其中经 `rm_hub.async_rm`（规则型 / `remote_rm` / `--custom-rm-path`）写入 `sample.reward`。所以 Miles 评测同样产生 reward 数值，来源与训练同一套 rm_hub；差别只在去向（指标，不进梯度）。`remote_rm` / 自定义 RM 位置对应 verl 的 GenRM 一类。
- 修正后的分工：Harbor `Verifier` / verl `RewardLoopWorker` / Miles `rm_hub` = 打分；Miles `EvalFleet` + `EvalDispatcher` = 权重交付与评测编排。reward 与“评分”是同一个数，不是两个概念。
- 证据：miles@cf91d625b3 `inference_rollout_eval.py`、`rm_hub/__init__.py`。尚未记为用户已掌握。

## 2026-12-08 · 三张图的复核结论与终端图稿（待用户审阅，尚未改主文）

**用户**

> 那你觉得当前的 automated evaluation, judge 部分的三张图给清楚了吗？还是说有需要修改的地方？
> 那么请先在 terminal 中给出当前你觉得比较合适的对应方法，在 terminal 中进行打印，然后我来看对应的图。

**助手要点（摘要）**

- 复核：图三/四/五单看清楚，合看缺三件事：生成/打分/编排分层对照；Miles 图中 reward 来源（`rm_hub.async_rm`）；评测样本与训练样本的分叉及耦合点。图四需注明奖励来源与优化算法正交。
- 终端图稿三份（A 分层对照、B Miles 图五修订、C 评测与训练两条路径 + 奖励来源/算法正交），见聊天原文；用户确认前不改 [主文](automated-eval-and-judge-mechanism.md)。

## 2026-12-08 · 按确认方案修改主文（v4：新增图三、图六替换、图七、§4 补行）

**用户**

> 好的，我觉得可行。那么，按照你这样的方法进行修改。

**本轮修改**（对应上一条的处理表；图 A 放 §0 末尾，图 C 拆成两半）

- [主文](automated-eval-and-judge-mechanism.md)：§0 末尾新增图三（生成 / 打分 / 管控 × Harbor / verl / Miles）；Harbor、verl、Miles 图依次顺延为图四、图五、图六；§1 开头回指图三；§2 图五下新增“奖励来源与优化算法互相独立”小图；§3 图六替换为带 `_export`、训练等待、`--ci-test` 中断、`rm_hub.async_rm → sample.reward` 与“不进梯度”分叉的版本，并新增“看 reward 在哪里产生”条目与图七（训练 / 评测路径对照）；§4 白板错觉表加 2 行，行号速查表加 1 行；证据边界补 Slime 本地 HEAD `8ec3d9ed` 与 `rm_hub` 未逐个核对两句。折叠区与图一、图二、图四（Harbor）内容未改。
- [README.md](README.md)：入口表“开篇双图”改为“开篇三图”，§3 描述补 reward 来源与分叉。
- 状态仍为 `draft`，不记为用户已掌握。

## 2026-12-08 · 用户复述：Miles 评测有 reward 但不产生训练数据；reward 来源与算法解耦；“critic”混淆待澄清

**用户**

> 好的，问题解释：Miles 这个部分它只给出对应的 evaluation，但是它也产生 reward，即同样的一份套打分机制，但是其并不产生具体 T2。然后之前的 Vero 的部分，它是通过这里的 reward-loot-walker 来给出对应的 reward，也就是通过 discriminate reward model 或者说 generative reward model。但是具体的优化算法 PPO 或者 GIPO 或者 DPO 是基于对应的算法来选择的。也就是说这里更多指向一个 critic，但它并不直接会对应的所有的奖励，是我的理解。

**助手要点（摘要）**

- 用户前三句（Miles 同一套打分、不产生训练样本——“T2”按训练样本/数据理解，待用户确认；verl 经 RewardLoopWorker 用 DisRM/GenRM 打分；算法按所选算法而定）基本成立。
- 需修正：reward model（打分）≠ critic（价值函数）。RM/Judge 对整份回答给 reward，通常冻结；critic 是 PPO 内部为估计优势而在线训练的价值网络，吃 reward；GRPO 无 critic；DPO 不在线打分。DisRM 输出一个标量，形似 critic，但角色不同。用户个人表述尚不清楚的部分：“并不直接会对应所有奖励”的具体含义。
- 未核对 verl critic worker 的具体源码；此为概念层说明。

## 2026-12-08 · 用户反馈：Miles 一节偏乱，询问更好的图法与整理方式（终端图稿待审，未改主文）

**用户**

> 对，DPU 只是给出对应的偏好。不对，是我说错了
> 那么这里的这个 mechanism 你觉得还有什么地方需要改的吗？主要是我觉得这里的这个 miles 的部分写得还是有一点点乱，你觉得有更好的方法来修整这里的函数调整图以及对应的框架吗
> 有什么更好的画图的方法吗？

**助手要点（摘要）**

- DPO 用偏好对直接优化，不在线打分（用户已自行更正，无新增认识记录）。
- 诊断：图六把主线、四类失败出口、训练侧耦合和 `--ci-test` 中断画在同一张三列图里；正文还要靠折叠区补七种跳过原因；与 §0 图二的时间轴有重复。
- 建议：一图一主线只画正常路径（步骤编号 ①–⑥），分支改为按步骤编号的“出口表”；单线程调用链用调用树，只有并发交接才用泳道且不超过两道；§3 顺序调整为 主线图 → 三条读图提示 → 图七 → 出口表 → 折叠（仅部署形态与快照回收）。图稿见聊天原文，确认后再改主文。

## 2026-12-08 · 按确认方案重排 §3（v5：图六只画正常路径 + 失败出口表）

**用户**

> 我觉得这样子会好很多。

**本轮修改**

- [主文](automated-eval-and-judge-mechanism.md) §3：图六改为两道泳道、只画正常路径（步骤 ①–⑥）；新增“按编号读图”四条（②导出、④版本核对、⑤reward 来源、⑥记账）；保留图七；七种跳过原因升为按步骤编号的“失败出口表”（含对训练的影响）；折叠区只留部署形态、评测锁与快照回收。§0–§2、§4 未改。
- [README.md](README.md)：§3 描述改为“正常路径泳道图 + 训练 / 评测路径对照 + 失败出口表”。
- 状态仍为 `draft`，不记为用户已掌握。

## 2026-12-08 · 用户复述 §4 五行并提出：§4 更适合做代码级二次对照，而非首次理解（建议待确认，未改主文）

**用户**（语音转写原文，有识别错误，复述如下）

> 也就是说，如果拿到了我的旧钻，可能是真的打错了，也有可能是豆底超时折成了零。要看有效性的记号，一步结果回来就当起到当前这一步，成绩属于提销时，那个快涨的一半不属于返回的训练步。发出加持请求的时候，就可以直接开跑要回每台引擎的版本，否则会出现半新半旧的分数。后台评测独立，所以跟训练无关。数据不仅剔除，但会占用训练课资源，在 CIN 下还可能中断训练。评测指控快兆不只产生 reward，评测同样 reward 执行指标不仅剔除。我觉得我理解，然后这里的版本错觉，我觉得更好，更多的比较和生产现实以及圆满粗查的部分，更加适合用来做后续对应的代码级别的对照，但不是合作第一次的理解。所以你觉得这一个部分有什么比较好的修改的意见吗？

**认知记录（用户表述）**

- 用户已能复述五行要点：0.0 需看有效性标记；成绩属于提交快照那一版；需回读每台引擎版本否则混版本；评测样本不进梯度但占用训练资源、CI 下可能中断；评测同样产生 reward 但只进指标。转写中“发出加载请求就可以直接开跑”按上下文理解为错觉的引用，非用户主张，待确认。
- 用户判断：§4 的白板错觉、生产现实与源码速查适合做后续代码级对照，不是第一次理解的材料。

**助手要点（摘要）**

- 建议把 §4 改为“代码核对清单”：按“现象 → 先怀疑什么 → 去哪查 → 核对状态”组织，去掉与 §3 图七 / reward 条目重复的两行，核对状态默认 ☐（尚未用真实运行或 PR 对照）。具体稿见聊天原文，确认后再改。

## 2026-12-08 · 用户确认 §4 改为代码核对清单，不设核对状态列（终端稿待确认，未改主文）

**用户**

> 这里并不需要一个具体的核对状态，只需要把核对的内容放在一个可供 agent 查找的地方，但是并不用我具体去写。然后使用刚才你总结出来的内容，我觉得会比较好。
> 在具体修改前，先在 terminal 中打印出来，我确定之后再做对应的覆盖。

**助手要点（摘要）**

- 去掉“核对状态”列，表格为“现象 → 先怀疑什么 → 去哪查”三列，五行；删去与 §3 重复的两行（按上一轮建议，实际保留五行现象，见聊天原文）；§4 加稳定锚点 `code-check`，README 入口表加一行指向它，供 agent 与后续核对查找。聊天稿经用户确认后再覆盖主文。

## 2026-12-08 · 用户追问：为什么新 §4 没有沿用“五行各自提醒什么”的原话（修订稿待确认，未改主文）

**用户**

> 五行各自提醒什么（白板错觉 / 你需要记住的一句话 五行表）……为什么不使用这里的原话？

**助手要点（摘要）**

- 承认上一版终端稿在改成“现象→先怀疑→去哪查”时丢掉了五行“记住的一句话”，并删去其中两行，没有向用户说明理由；用户已复述并确认理解这五行。
- 修订稿：保留五行与“一句话”原文，新增一列“遇到时去哪查”（带固定版本链接），曲线缺点单独一行说明（看 `eval/skipped_{reason}`）。待用户确认后覆盖主文。

## 2026-12-08 · 按确认的修订稿覆盖 §4（v6：代码核对清单，保留五行与“一句话”原文）

**用户**

> 好的，那么就按照这样子来修改。

**本轮修改**

- [主文](automated-eval-and-judge-mechanism.md) §4 改为“代码核对清单”，带锚点 `code-check`：保留五行“白板错觉 / 你需要记住的一句话”，新增“遇到时去哪查”一列（固定版本链接）；表下补一句“评测曲线缺点 → 看 `eval/skipped_{reason}`”。“上下游衔接”表和折叠区源码速查表未改。
- [README.md](README.md)：入口表新增“以后拿日志或 PR 做代码级对照（供 agent 查找）”一行指向 `#code-check`；原 §4 简介改为“代码核对清单与源码行号速查”。
- 更正：本记录上一条中“保留五行现象 / 删去两行”的措辞有歧义，以本条为准：五行全部保留。
- 状态仍为 `draft`，不记为用户已掌握。其他机制主文的 §4 仍沿用“白板错觉 vs 生产现实”写法，未统一。

## 2026-12-08 · 闭卷验收第 1 次作答（未通过，`#14` 保持 ☐）

**用户**（闭卷作答，语音转写原文）

> Harper 是一道测试题，测试完断言失败，平分教本中图崩溃，没有写出 reward 文档。这种条件在 reward valid 有怎样的区别？那么就不应该标注为 reward valid，训练端应该不使用这里的数据。v10 的快照只属于 v10，如果另一台的评测引擎还停留在 v9，那么对应的内容应该还在，那么产出的内容应该标记为 v9。第三题我并不理解，但是我觉得这里不属于自动化评测的需要了解的内容？更多像是某种架构的设计？如果我需要知道的话，请在下面的评论中打印出来。

**核对结果（助手）**

- 第 1 题：评分脚本崩溃、无 reward 文件 → `reward_valid=False`、训练端不用，正确。遗漏另一半：测试跑完、断言失败写出 `0` → `reward_valid=True`，是有效的 0 分，训练端应作负样本使用。两者区别未讲出。
- 第 2 题：“`v10` 快照只属于 `v10`”正确。引擎停在 `v9` 时“产出标记为 `v9`”不正确：Miles 的 `_pin_fleet` 回读不齐（默认试两次）则整个评测点记 `eval/skipped_pin_violation`，不产出分数，也不填 0；混版本的一批无法标成单一版本。未按 ①–⑥ 讲正常路径。
- 第 3 题：用户判断“更像架构设计、不属于自动化评测必须了解的内容”部分成立：“按什么顺序排查”属 `#13` 复现与 Trace、`#5` 沙箱排障；题中“缺点原因”部分对应 §3 失败出口表，属本专题。该题表述混杂，改写为只问缺点原因和是否记 0，并给出参考答案。
- 结论：未通过，不勾 ☑；第 1、2 题需重答。上述用户作答是个人表述，其中第 2 题的“标 v9”为待修正理解，不作为技术结论。

## 2026-12-08 · 闭卷验收第 2 次作答：第 1 题通过，第 2 题待重答

**用户**（语音转写原文）

> 我真的需要重打才能把这个标记回。我已经理解了吗？我的理解是：没有写出 reward 文档，是 reward violated with false；但是如果测试正常，断言失败脚本写出的是 0，reward violated true，那么是有效的。理论的确实就应该记住。我觉得这里没有问题。下面的其他部分我觉得暂时不需要考虑才比较合理。

**核对结果（助手）**

- 第 1 题通过：用户把“reward violated”应理解为 `reward_valid`；无 reward 文件 → `False`，断言失败写出 `0` → `True`，有效 0 分。
- 第 2 题：用户未重答。上一次的偏差（引擎停在 `v9` 时标 `v9`）尚未修正；第 3 题已说明可不做。
- `#14` 是否勾 ☑ 由用户决定；助手建议先补答第 2 题一句。截至本条，清单仍为 ☐。

## 2026-12-08 · 闭卷验收第 2 题补答：对 `pin` 含义的追问

**用户**（语音转写原文）

> 这里说的 PIN 的意思是引擎版本和对应产出的 reward，或者说对应产出的评测不一致，对吧？那么应该使用当前的评测引擎再重新跑一遍，或者是默认标记为错误。因为整个这里的 PIN 的意义是否在于确定当前引擎的版本是什么，以及这里的引擎版本是根据训练或者说 rollout 单独切出来的。所以全量都是在异步的情况下，不应该是这样子，对吧？

**核对结果（助手）**

- 依据 miles@cf91d625b3 `eval_fleet.py`：`pin` = 对每台评测引擎 `update_weights_from_disk(checkpoint_dir, weight_version)` 加载快照，再 `get_weight_version()` 回读，全部等于期望版本才放行；它发生在生成之前，并不比较“产出的 reward 与版本”。`_pin_fleet(retries=2)`：加载或回读异常、版本不齐都重试（重新加载），两次后仍不齐返回 `False` → `pin_violation` → 该评测点被跳过。评测引擎是 `servers["eval"]` 这组独立引擎，版本号取自提交评测的 `rollout_id`。
- 用户理解中正确的部分：不齐时要重试或判失败；`pin` 的意义是确认评测引擎当前是哪一版；评测引擎与训练 rollout 引擎分开。
- 需修正：`pin` 不比较 reward；重试的是“重新加载并回读”，不是重跑整批评测；最终不是“错误 / 0 分”，而是记 `eval/skipped_pin_violation`。末句“全量都是在异步的情况下，不应该是这样子”语义不明，未据此下结论，已向用户确认。
- 评测引擎是否完全不在训练权重同步路径上，本轮只确认它是独立的 `servers["eval"]`，未逐行核对训练同步代码。

## 2026-12-08 · 闭卷验收通过，`#14` 勾为已读

**用户**

> 失败之后会再试一次，如果还失败的话就直接跳过，也不填0

**核对结果（助手）**

- 与源码一致：`_pin_fleet(retries=2)` 即首次加载回读失败后再试一次，仍不齐 → `pin_violation` → 该评测点跳过，记 `eval/skipped_pin_violation`，不填 0。
- 验收汇总：第 1 题（`reward_valid` 的无文件 `False` / 断言失败 `0` 为 `True`）通过；第 2 题（`v10` 快照只属 `v10`；`pin` 不齐重试后跳过）经一次修正后通过；第 3 题的排障部分属 `#13` / `#5`，按用户判断略去，用户未作答，参考答案已在聊天打印。
- 修改：[current-reading-list.md](../../current-reading-list.md) 中 `#14` 由 ☐ 改为 ☑ 已读，并同步阅读顺序条目与第 76 行说明；[README.md](README.md) 状态句更新。按“`draft` 与已读状态解耦”的约定，主文仍保持 `draft`。
- 这是用户个人理解通过验收的记录，不含第 3 题的排障能力；其他机制未随之改动。

## 2026-12-08 · 用户澄清：排障能力不属于 `#14` 的范围

**用户**

> 我不觉得牌账（排障）能力属于当前自动化评估和 judge 当中的内容。属于具体如何实践，但是不同框架会不同版本。

**助手回应（摘要）**

- 认同：具体怎样排障依赖框架与版本，属实践层面，不是 `#14` 要掌握的机制；第 3 题的排障部分归 `#13` / `#5`。
- 更正上一条中的措辞：“不含第 3 题的排障能力”不表示 `#14` 有缺口，而是该能力本就不在本专题范围内；`#14` 的已读验收范围为第 1、2 题所覆盖的机制（`reward_valid` 分流、`pin` 与按版本记账、跳过不填 0）。
- 范围内但本次验收未单独追问的内容（如七种 `eval/skipped_*` 原因、`--ci-test`）仍以主文 §3 失败出口表为准，不额外记为用户已复述。
