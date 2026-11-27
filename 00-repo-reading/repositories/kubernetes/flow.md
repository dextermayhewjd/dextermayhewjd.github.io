# Kubernetes 专题的交流过程

## 2026-11-27 · 从五个角色开始

你提出想理解控制面和工作节点的构成，并给出五个角色及一个 Agent 沙箱 Pod 的例子。助手先整理了入门文档。你随后明确，本机已经有 Kubernetes 的 GitHub 源码，应当先商量方案，后续从本地核对实现。[当时整理的介绍和原文](topics/01-agent-sandbox-pod/README.md)

## 从分类查阅转向逐章推演

你提出借鉴 Learn Claude Code，并说明目标是了解框架。我们讨论了怎样跟踪同一个沙箱，让上一章交出的结果成为下一章的起点。直接提交 Pod 能串起保存对象、选择节点、启动容器和反馈状态。随后引入 Job，才能看清控制器怎样把新的 Pod 接回已经走过的路径。[本地 Learn Claude Code 的章节约定](../../../docs/learn-claude-code-writing-rules.md)

## 总览、交流记录与学习范围的分工

你同意保留现有介绍作为总览，后面另起 S01。讨论专题根目录的 flow 时，助手起初建议把路线和写法都放进去。你进一步明确，“flow只是记录我们的交流过程”，而 scope 记录“这里最终需要讨论的具体内容”。后续有关范围的讨论按发生顺序接在本页，商定后的章节问题和深度以学习范围为准。[当前学习范围](topics/01-agent-sandbox-pod/scope.md)

## 2026-11-27 · 用本地源码核对五个角色和章节边界

你要求先判断“五个核心角色”的说明是否准确，再评估 scope。核对本地 Kubernetes 提交 `1dc6ca798017` 后，助手认为四章顺序能覆盖这条沙箱主线，并在范围中写明 API 入口与限流、容器等待与终止原因、Job 控制器与 TTL 控制器的交接。Pod API 的阶段定义还说明，Pending 包含镜像拉取时间，Running 也允许容器正在重启。这次属于静态核对，kind 实验仍待实际开展。[学习范围](topics/01-agent-sandbox-pod/scope.md)

## 2026-11-27 · 评估首轮学习的深度

你接着问当前 scope 的学习范畴是否合适。助手建议沿用总览和四章顺序，把每章的正常交接作为首轮目标。S03 可在同章内先看节点启动，再看状态回到客户端。限流、运行时选择、内存终止与 Job 清理策略按需回查。这是本轮的详略建议，等待你确认。[现行 scope](topics/01-agent-sandbox-pod/scope.md)

## 2026-11-27 · 确认将四个单元拆为六个

你指出讨论的部分多于原来的单元数，并提出分开。我们核对了两处合并。原 S01 同时讲请求进入 API Server 和对象持久化，现拆为 S01、S02。原 S03 同时讲节点启动容器和状态回到 Python，现拆为 S04、S05。你确认采用独立单元。总览继续单列，调度顺延为 S03，Job 放在 S06，沿同一个沙箱回看控制器与已有主线的交接。[六个单元的具体范围](topics/01-agent-sandbox-pod/scope.md)

## 2026-11-27 · 六个单元是否需要共同的 topic

你询问是否用 topic 定义本轮学习。助手建议用“一个 Agent 沙箱 Pod 怎样在 Kubernetes 中跑起来”概括六个单元的共同问题，在 scope 开头标明主题。当前只有这一条路线，独立主题目录可以等第二条实际学习路线出现时再考虑。这是待确认的组织建议。

随后你同意试建这个 topic。主题已写入 scope 开头，专题首页链接到同一处。S01–S05 跟踪直接创建的 Pod，S06 从 Job 控制器接回这条路径。[已确认的主题与学习范围](topics/01-agent-sandbox-pod/scope.md#agent-sandbox-pod)

## 2026-11-27 · 评估目录是否需要整理

你询问当前目录是否需要整理。检查发现，首页已经链接当前 topic，但大部分篇幅仍用于旧分类。旧资料中有 18 处相对文件链接落到不存在的路径，分别指向资料目录入口（14 处）和来源说明（4 处）。助手建议精简首页、把旧分类导航放回资料目录，并核对项目间引用。此次记录的是整理建议。

## 主题在文件夹中的位置

你明确希望打开目录树就能识别 topic。本轮将主题总览与六个单元的学习范围放入 `topics/01-agent-sandbox-pod/`，由主题 README 作为阅读入口。整个 Kubernetes 专题的交流过程继续记在本页。[主题总览](topics/01-agent-sandbox-pod/README.md) · [学习范围](topics/01-agent-sandbox-pod/scope.md)

## 新旧资料集中分放

你要求把旧资料全部放在一个特定文件夹。旧版八类资料、来源记录及原来的两个根目录入口现已归入 [legacy](legacy/README.md)。当前主题的总览与六单元范围继续从 [topics](topics/01-agent-sandbox-pod/README.md) 进入。

## 开始第一单元

你要求构建第一个 step。本轮沿本地 kube-apiserver 的创建处理函数，把沙箱 Pod 的 HTTP 请求、解码后的对象和返回给客户端的创建结果串起来。读到 Pod 存储接口处收束，持久化作为下一问。[S01 · kube-apiserver 接收创建请求](topics/01-agent-sandbox-pod/steps/step-001-kube-apiserver/README.md)

你指出在 topic 的 steps 中找不到第一步。S01 正文已移入本主题的步骤目录，由该步骤自己的 README 承载。

## 理解每个 step 时借鉴哪种方法

你询问这一轮应借鉴此前的 repo reading，还是 Learn Claude Code。助手建议沿用 Learn Claude Code 的逐章递进，用同一个沙箱串起问题、局部机制和下一次交接；遇到需要证实的实现关系，再用 repo reading 的剪枝读法核对本地源码。比如 S01 先判断 201 能说明什么，再用创建处理函数的返回路径检查判断。这是本轮讨论中的建议。

## 先用 Markdown 试读，还是直接在网页展示

你询问这种逐章推演方式适合哪种载体，以及 Markdown 的代码块能否画图。当前总览用 Mermaid 表示组件分组，S01 用文本箭头表示一次请求与响应。助手建议先在 Markdown 中试读，按每章的问题选图；需要跨章导航或点击图中组件联动源码时，再考虑用同一份正文生成网页。

你进一步明确希望直接用终端字符画出关系。S01 的 Markdown 采用三列字符时序图，用横线和箭头标出 Python 客户端、API Server 和 Pod 存储接口之间的请求与返回。

你认可 S01 的字符图，也提到 POST 能看出配置的样子，但字段较多，“API Server 怎样接手”里的代码遮住了实际动作。正文加上请求的一句话读法，并沿同一个 sandbox-demo 解释解码、创建、回传三步，Go 符号移入源码回查。

你询问 S01 是否适合使用此前的调用树。本轮保留跨组件的字符时序图，在 API Server 接手处补入局部调用树，以 obj 和 result 标出正常路径的交接与返回。

你提出参照先前 scope，在调用树左右两侧都用中文。S01 现以左栏标出处理动作，中栏保留调用层级，右栏标明对象和结果交到了谁手里。

你反馈竖线调整后仍显得不齐。S01 改用原生 Markdown 三列表保存中文动作与结果，调用树单独使用纯 ASCII 表示层级，减少字体与空格排版的影响。

Step 001 的具体理解与对 FinishRequest 的追问已归入[本章 flow](topics/01-agent-sandbox-pod/steps/step-001-kube-apiserver/flow.md)。

你确认开始 S02，接续 S01 对创建成功的疑问。[Step 002 正文](topics/01-agent-sandbox-pod/steps/step-002-etcd-pod-object/README.md)与[本步交流记录](topics/01-agent-sandbox-pod/steps/step-002-etcd-pod-object/flow.md)保存在第二个步骤文件夹。

基于 S02 的试读反馈，主题 scope 收录章首的整体定位、前章基线与本章展开约定。[章节写法与样例](topics/01-agent-sandbox-pod/scope.md)
