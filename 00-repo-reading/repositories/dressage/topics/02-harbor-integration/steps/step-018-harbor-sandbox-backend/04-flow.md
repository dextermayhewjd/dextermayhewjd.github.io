# Step 018 · 阅读过程

## 从 Step 013 回到工厂

Step 013 已读到 Trial 调用环境的 start。本轮先回到工厂选类的位置，追问 Trial 如何取得具体后端对象，再决定如何对照 Agent Sandbox。

## 构造对象时，三份输入各管什么？

用户问：“题目提供的环境资料还有这里的环境要求？有点没懂”。对照 Harbor v0.25.0 的调用处和工厂分支后，把三项并列：config 决定后端，environment_dir 指向题目材料，task_env_config 声明题目的环境要求。用户要求把这个表保存在函数卡开头附近，便于从参数接回分支代码。

当前证据来自静态源码。工厂返回实例，由 Trial 保存到 self.agent_environment。下一问是具体后端的 start 如何为本次 Trial 取得可执行的环境；尚未运行集群验证。

## 从条件回到输入与输出

用户希望展开当前一条路径，同时认清其他条件。核对工厂函数后，将 CPU 与内存策略的参数整理放在选类之前，再按 import_path、有效 stream 和 type 列出返回实例或抛出异常的条件，仅沿外部类正常分支追到 Trial 接住实例。

## 从一个 return 进入另一个方法

用户追问下游两行属于哪个函数、返回的是类还是实例。按调用现场拆成三段：外层工厂委托，外部类工厂调用 import_class 得到类并实例化，Trial 接住同一个实例。

用户随后追问返回标注 BaseEnvironment 是否表示返回类本身。对照内置与外部工厂：两者选类方式不同，均调用选中的类并返回实例。DockerEnvironment 的基类声明提供了具体例子。

用户指出 import_class 仍是黑盒。回查 import_symbol 的拆分、模块导入与按名取值，再回到 import_class 的类型检查。已将这段机制折叠在工厂卡的真实调用旁。

按用户反馈，将 import_class 下钻同时放进 scope 3.2 的 1.1 和工厂卡 ②.1，明确查找返回类、工厂实例化后再回 Trial 的阅读顺序。

用户希望沿独立函数阅读。将已讨论的 import_class 抽为子卡，工厂卡保留调用与实例化，scope 1.1 直达子卡，子卡回链工厂 ②.2。

用户复述了拆分路径、导入模块和按名查找的顺序，并指出正文高亮容易略过。函数卡现用同一组输入在代码旁标出 symbol_name 与 symbol 的值，另以本地 Harbor 函数和 collections:Counter 验证类身份与实例化的分界。

## 从环境实例进入 start

Harbor v0.25.0 的 Trial._start_agent_environment:1853 用 wait_for 等待具体后端的 start(force_build=...)，返回值未赋给变量。Agent Sandbox 示例用 regex-log 说明适配层确保模板和池存在、为 Trial 创建 Claim，等到 Claim Ready 且容器接受 exec。此处后端流程依据[官方示例](https://github.com/kubernetes-sigs/agent-sandbox/blob/main/examples/harbor-terminal-bench/README.md#how-one-trial-works)，尚未核到适配器 Python 方法体或运行集群。

用户希望将 Harbor 的等待与示例的就绪条件放进函数卡。第 2 项链接本步调取的启动卡；下一处建议沿同一 Trial 看首次命令执行。

用户指出启动卡主文的组织不像已有短期记忆。按认可样例恢复定位、四项整理、场景输入输出、原话、未知与折叠来源，保留此前关于 Harbor 等待与后端就绪的两段讲解。

按用户偏好取消启动卡折叠，合并为调用、等待期间的环境变化和返回交接三个连续观察点；历史全文回链 Step 013 原卡。

用户希望第②段沿用官方示例的图。启动卡改为 Harbor 进程与 Kubernetes 集群两栏，保留每种资源的归属，并将就绪条件回接到左侧 start。图标明按本次启动裁剪，链接官方原图。

## 已经领取的沙箱由谁记住和释放？

用户追问 environment 是否在 Dressage 登记，以及 Pod 会不会一直留下。核对 Harbor v0.25.0：Trial 初始化时把工厂结果赋给 self.agent_environment（trial.py:1464），启动与收尾都经由这个实例；_finalize 调用 _stop_agent_environment（:664），后者把配置的 delete 传给后端 stop（:2045）。官方示例的每次 Trial 有独立 Claim，正常删除路径释放 Claim，保留模式留下 Claim。适配器如何保存或重建 Claim 标识尚未从方法体核实。Harbor 的 stopped 标志也在异常路径设置，不能作为集群实际删除证据。

核对 main 的完整 Git 树（820a382b）并查 PR，找到 [PR #2125 实现](https://github.com/kubernetes-sigs/agent-sandbox/blob/c00d77bd26269b3a4db54ad1305680867eb287d3/clients/integrations/harbor/k8s_agent_sandbox_harbor/environment.py#L275-L349)。start 保存 SDK 句柄，stop 使用同一实例里的句柄终止；此前字段未知现已有 PR 层面证据。

回接 Dressage：_run_partition 从数据源选 job_config 或 eval_job_config；_temporary_job_config 在 native 模式保留源 environment，在 bwrap 分支覆盖 type 与 import_path。Harbor v0.25.0 job.py:635 将环境配置传给 Trial。运行时 sandbox 句柄归具体后端实例。Dressage 固定 Harbor 0.18.0，以上跨版本关系是阅读与候选接入位置，尚未端到端验证。

用户回忆的 stop 对应 Harbor SingleStepTrial 的正常路径、_recover_outputs 和 Trial._finalize 的兜底。核对 Dressage 锁定的 Harbor v0.18.0 标签：single_step.py:50/55/61，trial.py:387/1146，models/trial/config.py:170 的 delete 默认 True。插件的 attempt 收尾与 Harbor 调用环境后端 stop 是不同资源的收尾；Agent Sandbox PR 是否兼容该版本仍待验证。

用户询问 [3] 的官方示例是否需要函数卡。将 [3] 收窄到 oracle 上传参考解法并在同一个 Pod 内执行，直接从 scope 链到固定版本的用例。后端句柄和清理各沿 [3.1]、[3.2] 回查。

用户指出外部 README 缺少直接可读的观察点。[3] 现从阅读表跳到本页提炼的两步例子，正文展示目录传输方向与脚本执行位置，原文仅作核对。

用户希望独立阅读官方示例，并在卡内标出重点。回查 Harbor 源码定位到 OracleAgent.run：第 102 行上传参考解法目录，第 137 行通过同一 environment 执行构建好的脚本命令。已把本页小例子迁入函数卡，由 scope [3] 和短期索引进入。

用户追问解法是否是答案、file_filter 是检查文件还是检查解题结果。核对 require_included 与 select 的 .harborignore 语义；在 oracle 卡中对照 solve.sh 的退出码和 verifier 读回的 reward。

按用户反馈，将 OracleAgent.run 的做题与后续 verifier 判分置于卡首醒目框，并把筛文件、上传、执行三处标记对应到源码。

用户希望扫标题就能看到函数职责与每一段的作用。将 OracleAgent.run 的主标题与三个源码小标题改为直接陈述动作、对象和结果。

用户联系 Slime 双沙箱，追问上传 solution 是否等于上传待评分答案。对照 Slime 的 _grade_swebench 与 Harbor 的 _run_verifier：oracle 上传的是做题输入，独立 verifier 消费的是做题产物，评测隔离由后续路径决定。

用户问双沙箱是否保护测试，以及 script 能否直接充当 test。Slime 的 SWE-bench 路径在新环境运行 eval.sh 并解析报告；MiMo 路径另有隐藏测试与评分前还原官方测试补丁涉及路径的处理。隔离工作区、保护评分输入与测试覆盖分别回答不同问题。

用户追问为什么不是“先给题目、后给答案”。在 Oracle 卡开头区分 Trial 通过参数传 instruction、oracle 向沙箱上传已知参考解法、verifier 后续评测三个时刻，并并列普通模型 Agent 的做题路线。

用户将 oracle 用途概括为“冒烟测试，看看能不能正常启动”。本次澄清：官方 kind 冒烟用例还覆盖上传、命令执行与评分，OracleAgent.run 本身负责中间两步。本轮记录为源码与示例阅读。

用户希望从 oracle 冒烟示例进入真实流程。回查已有 MiniMax + Claude Code 的 hello-world Docker Trial：轨迹包含用户指令、Write 的路径和内容，同一 Trial 的 verifier/reward.txt 为 1。本轮回看既有产物，未重新运行。

用户希望先沿官方方案理解具体沙箱的来路。以同一次 Trial 的 start → Agent → verifier → stop 排序，表中先读 [3.1] 的 _sandbox 与 _transport，再回到 [3]。Step 004 的 lease 属于原生 blackbox，Step 013 读的是 Harbor 环境合同，本地 Docker 模型轨迹仅作后续对照。

用户核对官方冒烟路径的阅读顺序和复用范围。把 Claim 明确放在试跑的 start 内；新增阅读重点是后端句柄的取得、使用、释放，评分主干复用 Step 015，取消收尾按需回查 Step 016。源码接通到 stop 与同次 Trial 的运行证据分别验收。

用户确认精读适配器 start，并要求独立短期卡。按 PR c00d77bd 核对 Claim 名、池名、SDK 句柄和 Pod 执行通道；scope [3.1] 与 Harbor 启动卡现可进入适配器卡，再返回 oracle 的使用现场。

用户追问镜像是否真实存在，以及是否先查已有资源。按 PR 的 ImageResolver.resolve 与 templates.ensure 复核后，在 start 卡的短函数名旁分别注明：取镜像引用、整理资源规格、创建或复用模板与池、为 Trial 领取、绑定执行通道。

用户复述镜像、Pod、句柄与通道并追问 remaining。区分镜像引用、池定义、实际领取及 exec 探测；核对 t1 位于 create_sandbox 前，剩余预算有 30 秒下限，并补入两个教学数值。

将镜像引用、池名、领取句柄、Pod 目标与 exec 就绪提到 start 卡开头，逐行对应操作与实际所得；在领取代码旁标注 t1 的计时起点。

用户表示大致理解，并确认 create_sandbox 成功返回时已取得本次句柄。区分领取成功和整个 start 完成，下一处接同一实例的 stop(delete)，先看句柄如何取回。

用户确认继续看 [3.2]。沿 Harbor 的停止委派看适配器：旧句柄先交给局部变量 sandbox，两个实例字段置空；保留模式直接返回，删除模式才用该句柄调用 terminate()。本轮依据固定源码，没有在集群运行 Trial。

用户表示大致理解 stop，询问阅读表是否还有必读函数。当前源码主线可以在 [3.2] 收束；若要为 [4] 做准备，建议回看已有 OracleAgent.run 卡中的 upload_dir 和 exec，以便把一次冒烟测试的操作与评分、清理证据对应起来。[4] 仍待确认和实测。

用户指出 stop 还要继续读，并希望恢复之前函数卡的呈现方式。按 start 卡的两个实例字段和 Step 016 收尾卡的调用现场重排：从同一次领取进入，顺着 delete 的两条路径读，再回到 Harbor 的停止标记。当前仍在 [3.2]。

用户指出整体图在评测、恢复和后端停止处反复标 [3.2]，难以判断该读哪一处。现将这些调用汇入同一 Harbor 停止入口，只在具体后端 stop 标本步编号；在 Step 013 的停止合同、015 的评测和 016 的共同收尾之间补了双向导航。

用户希望看清第一次 _stop_agent_environment 和谁并列。3.1 改为按直接调用者缩进，展开正常 _run、异常 _recover_outputs 与共同 _finalize；保留后端 stop 的唯一阅读编号，并注明两个 Harbor 版本在 _finalize 的差异。

用户希望在 SHARED 评测后停止的位置直接看到 [3.2] 指什么。整体图将唯一的后端 stop 编号移到这一行的下一层，并标出 Harbor 检查停止标记后的委派。

用户希望 3.1 在关键函数旁标明阅读步骤，方便回看。图中用 Step 编号标对应职责的既有阅读位置，用方括号连接本步函数卡；同一函数在不同步骤观察不同职责时，按本图的调用场景标注。

用户明确 3.1 的呈现方式为 Python 代码块，并用独立的 # 注释标注当前精读调用。现将 [3.2] 的注释放在 Harbor 调用具体后端 stop 的上一行；旧步骤用行尾注释或段落回查。

用户确认从 stop 的③进入 SDK 的 AsyncSandbox.terminate。按固定版本核对关闭连接、按名字和命名空间请求删除 Claim、随后注销句柄和清名三个动作。[3.2] 保留同一入口，集群回收仍待实测。

用户询问 Kubernetes 在哪里接手删除、本轮能否结束。定位到 async_k8s_helper.py:427 的 delete_namespaced_custom_object；固定版本控制器设置 Claim → Sandbox → Pod 的所有者引用，常规级联回收由集群完成。本轮源码收束，实测仍待进行。
