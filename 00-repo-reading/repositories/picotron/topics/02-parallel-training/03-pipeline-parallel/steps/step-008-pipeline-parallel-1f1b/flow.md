# Step 008 · 激活的保存与释放

用户追问 1F1B 更早收到梯度是否意味着能提前更新权重，又问“激活值”和 Dropout 的关系。沿用 Step 007 的三卡示例，带读区分了中间激活、累计梯度与参数更新。用户提出在同一时刻比较末段手里还留着哪些微批的激活。正文据此在完整时间图下加入第③–⑤格的局部对照，再沿 GPU 1 的记录队列阅读一次更新。时间格和峰值份数来自教学时间图；源码依据为教程提交 `8c14c925` 的静态阅读。[本步正文](README.md)

## 接续讨论 · 从激活队列到本地调度

以下按可见交流补记。图中时间格是教学示意，源码核对是静态阅读。

1. **保留输入和输出各有什么用？** 用户追问“我理解了为什么保留当时输入的 input tensor，但我不理解为什么这里要保留当时输出的 output tensor”。以 GPU 1 的乘法 `y = w × x` 说明：收到下游的 `g = ∂loss/∂y` 后，PyTorch 从保存的输出沿本地计算图反向，权重梯度累积 `g × x`，对输入的梯度为 `g × w`。Picotron 读取输入梯度并显式发回上游。用户要求在 §2.1 保留具体算例、两个梯度的去向和源码引用。
2. **怎样取到同一个微批的记录？** 用户指出 §2.1.4 应说明队列的数据结构。教程中两个列表同步追加输入和输出，反向时各取队首。同一微批的本地记录与下游返回的梯度依靠一致的调度顺序配对。能做反向所需的是匹配的记录和梯度，队列长度大于 1 并非启动条件。
3. **四个微批为什么有时只看到两个？** 用户要求把 A、B、C、D 全部展开，沿 GPU 2 看从预热到排空的队列。四卡例子中，本轮处理四个微批，GPU 2 队列峰值为两条。⑤ B 已完成前向、尚未入队，A、B 的激活仍要用；⑪ D 已出队，队列为空，仍需 D 的记录做最后一次反向。这个计数按微批区分，无法直接换算成显存字节数。
4. **图怎么读得快？** 用户比较终端稿与 Markdown 后选择两张图：图一沿四卡时间轴读，图二按预热、稳定、排空展开 GPU 2。用户要求先在终端和回复中显示完整候选稿，确认后再改正文。后续补齐⑦～⑩的队列内外数据，保留⑥的单步放大。
5. **§2.3 是否值得单独讲上游通信？** 用户指出那是图二已有的一次交接，同意并回⑥～⑦：`send_bwd_recv_fwd` 发回 A 的输入梯度并接住 C 的隐藏状态。原 §2.4 顺延为 §2.3，仍看 GPU 2。⑪与⑫的队列均为空，只有做完 D 的反向，本地参数梯度才含 A、B、C、D 的全部贡献。
6. **是否实时检查下游，优先反向？** 用户先提出这个猜想，后来明确“在某一个特定的轮次到底是属于预热轮、稳定循环还是排空循环，这个是提前优先知道的”。核对教程和 Picotron 主仓的 `train_step_pipeline_1f1b`，以及 Megatron 非交错 1F1B。预热轮数取下游段数和微批数的较小值，稳定轮数取剩余微批数，排空轮数等于预热轮数。图中的 GPU 2 得到 1、3、1；④～⑥属于同一轮稳定循环。梯度到达决定等待何时结束。用户确认将轮数计算放在 §2.2 图二前，并在⑤标出等待原因。[当前正文](README.md) · [教程调度](../../../../../../../../../picotron_tutorial/step8_pipeline_parallel_1f1b/pipeline_parallel.py) · [Megatron 固定版本](https://github.com/NVIDIA/Megatron-LM/blob/4b4acac9a1d28ea6829c8d4f566d75698a21249d/megatron/core/pipeline_parallel/schedules.py#L2055-L2059)

## 记录接续

用户问如何让每次交流进入对应步骤的 flow。检查时本文件仅有首段。此次补记上述可核实的讨论，并在仓库 AGENTS.md 中明确每轮定位、追加、回读及中断接续的做法。

### 逐条保存 step 交流的机制

**用户**

我强烈建议，每次在阅读一个特定的 folder 或特定的 repo 中的某一个 step 时，只要检测到对应的 folder 是以"step"开头的，那么所有对应的消息都应该放到 step folder 下面的 flow 的 md 文件里面。如何在机制上确保这件事情一定会发生？

**助手 · 检查进度**

我先检查仓库里的 `step*` 目录、已有 flow 文件名，以及当前 Codex 环境有没有逐轮写入的钩子。这样可以区分哪些能自动保证，哪些仍依赖助手执行。

仓库里已有 `flow.md`、`04-flow.md` 和历史的 `03-flow.md`。我会沿用各步骤已有的文件，再用 openai-docs 核对 Codex 支持的事件和配置，避免把一条写作约定说成自动归档。

**助手 · 答复**

要做到“每条都能查到”，需要让**会话事件负责写入，步骤目录负责归属**。只靠助手读 `AGENTS.md` 并记得追加，仍然可能漏轮。

我已把本仓库的约定从 Picotron 推广到所有正在阅读的 `step*` 步骤。用户提问、助手可见回复、终端候选稿、纠正和确认都按原顺序保留。已有 `flow.md`、`04-flow.md` 或历史 `03-flow.md` 时沿用原文件。[仓库规则](/home/hongshi/projects/dextermayhewjd.github.io/AGENTS.md:21)

要进一步做成自动保证，有三个必要环节：

1. **绑定当前步骤。** 从 `step-008-…` 或它的子目录启动时，向上找到最近的步骤目录。在仓库根目录聊天时，要把本会话正在读的步骤显式绑定起来。像“为什么这里要等？”这样的追问本身没有路径；只检查终端工作目录会漏掉它。切换步骤时更新绑定。
2. **按事件保存原文。** `UserPromptSubmit` 到达时先保存用户消息，中途打断也能留下问题。结束时用 `Stop` 保存最终回复，并从本轮可见消息记录补齐进度说明和图稿。只保存最后一条回复会丢掉中间交流。[Codex Hooks](https://developers.openai.com/codex/hooks)
3. **按消息标识核对。** 用会话、轮次和消息标识防止重试重复追加。写入后校验，失败要留下待补记录；恢复会话时对照事件记录补齐缺口。这样才能回答“哪条漏了”，而不仅是“这个文件最近更新过”。

**当前已生效的是仓库级记录规则。** 我核实了本机 Codex 已启用 hooks 功能，但本项目还没有安装和验证上述自动归档钩子。因此现在可以要求每轮落盘、回读核对，仍不能声称已经有运行时的零遗漏保证。

### Hook 的触发时机

**用户**

也就是说，我们需要在修改 MD 文件的同时，加上一个特定的 hook，对吧？

**助手 · 进度**

我会把这次关于 hook 触发时机的澄清记入当前 Step 的 flow。

**助手 · 答复**

如果目标是**自动把每轮交流写入当前 Step 的 flow**，对，需要配置会话 hook。它在仓库里配置一次，触发时机是**收到用户消息、完成助手回复**，与是否修改 Markdown 无关。

比如你只问“GPU 2 为什么要等？”，这一轮即使没有改 README，也应写入 Step 008 的 `flow.md`。如果下一轮你确认修改正文，确认消息和对应回复也按同一机制归档。

目前已经写入的是仓库记录规则，自动归档 hook 尚未安装。

### §2.3 · 梯度什么时候累积，权重什么时候更新？

**用户**

那么在阅读完"one forward, one backward"这样的机制之后，我更加清楚的部分是
为什么需要有记录 Input Tensor 和 Output Tensor？是为了能够更好地直接更新本地的 gradient，同时得到对应的计算图。然后在 oneForward、oneBackward 这样一个机制下面，本地保留的激活可以尽量地少。而这点只是通过改变了通信的顺序。并且，通信的顺序到底是处于预热阶段、还是稳定阶段、还是排空阶段，这一部分是提前计算得到的，是我对于这里的理解。？
那么我们现在是否需要看一下这边 2.3 部分什么时候更新权重？

**助手 · 进度**

我会对照 §2.3 和训练循环，把你刚才总结的“本地梯度算出来了”和“本地权重更新了”对应到两个具体时刻。

**助手 · 答复**

对，现在正好读 §2.3。你对三个阶段的理解是准确的：每个 rank 预先算好预热、稳定和排空各有几轮，运行时按本地循环推进。

前两点可以再说精确一点：

- **为什么保存输入和输出？** 前向时计算图已经建立。保存输出 `y_A`，让 PyTorch 在 A 的梯度回来时找到 A 的本地计算图；保留输入 `x_A`，让 Picotron 在反向结束后读出 `x_A.grad` 并发回上游。同一次反向也会把 A 对本地权重的贡献累积到参数梯度里。
- **为什么能少留激活？** 1F1B 调整的是前向、反向和通信的执行顺序。比如 GPU 2 做完 A 的反向才开始 C 的前向，因此 C 的激活产生时，A 的激活已经用完了。

**§2.3 只看⑪和⑫就够了。** 两个时刻的队列都是空的，但参数梯度和权重的状态如下：

| GPU 2 的时刻 | 本地参数梯度包含的贡献 | 本地权重 |
|---|---|---|
| ⑪ 取出 D，等待 D 的输出梯度 | A、B、C | 仍是本轮开始时的权重 |
| ⑫ 做完 D 的反向，发回 D 的输入梯度 | A、B、C、D | 仍是本轮开始时的权重 |
| 调度函数返回，外层执行 `optimizer.step()` | 使用四个微批的累计梯度 | **在这里更新一次** |

所以，**⑫是 GPU 2 的梯度攒齐的时刻，`optimizer.step()` 才是它的权重发生变化的时刻。** 教程把 `optimizer.step()` 写在 1F1B 调度函数调用之后。四个微批共享这一次更新。[排空阶段源码](/home/hongshi/projects/picotron_tutorial/step8_pipeline_parallel_1f1b/pipeline_parallel.py:249) · [外层训练循环](/home/hongshi/projects/picotron_tutorial/step8_pipeline_parallel_1f1b/train.py:191)

### §2.3 · 队列清空能否推出梯度已齐？

**用户**

这些评论是在自己的反向传播阶段，对列已经空了。那么也就意味着本地的参数梯度已经全部包含，那么也就可以通过循环外层调用一次 Optimizer 的 step。
通过优化器修正本地参数

**助手 · 进度**

我把你这次对“队列已空”和“梯度已齐”的判断记入 Step 008 的 flow，并用⑪、⑫核对这两个时刻。

**助手 · 答复**

你说的最后一步是对的：外层训练循环调用一次 `optimizer.step()`，优化器用本轮累积的梯度更新本地参数。需要修正的是，**队列为空，只能说明最后一份前向记录已经取出。**

- **⑪**：GPU 2 取出 D，队列已经空了，但还在等 D 的输出梯度。本地参数梯度只包含 A、B、C。
- **⑫**：GPU 2 做完 D 的反向，D 的贡献才累积进去。此时本地参数梯度包含 A、B、C、D。

因此，你的总结只需改一个条件：**本轮所有微批的本地反向都完成后，调度函数返回，外层训练循环调用一次 `optimizer.step()` 更新本地权重。** [Picotron 外层训练循环](/home/hongshi/projects/picotron_tutorial/step8_pipeline_parallel_1f1b/train.py:197)

### 谁触发本地 optimizer.step()？

**用户**

所以具体是在哪一个步骤才发现需要使用 Optimizer 的 Stap？是在所有的 MicroBatch 在每一个 Model 层面的梯度都结束的情况下，还是说每一个层只要对应的 T2 参数更新完了，就可以开始使用 Optimizer 来更新本地参数？

**助手 · 进度**

我看一下调度函数返回到 `optimizer.step()` 之间还有哪些调用，区分本地阶段完成和全流水线同步。

**助手 · 答复**

在 Picotron Step 008 里，**每个 rank 的外层训练循环固定调用一次 `optimizer.step()`。调用的粒度是这个 rank 持有的整个模型阶段**。单层梯度就绪不会触发更新，这段代码也没有要求所有流水线 rank 先到达同一个全局屏障。[训练循环第 197–205 行](/home/hongshi/projects/picotron_tutorial/step8_pipeline_parallel_1f1b/train.py:197)

沿着图里的 GPU 2 看：

1. **⑪**：D 已经出队，本地参数梯度只累积了 A、B、C。权重仍是旧值。
2. **⑫**：GPU 2 做完 D 在本段的反向，把 D 的输入梯度发给 GPU 1。本段参数已收到本轮四个微批的贡献，`train_step_pipeline_1f1b()` 返回。[排空与返回](/home/hongshi/projects/picotron_tutorial/step8_pipeline_parallel_1f1b/pipeline_parallel.py:253)
3. **返回外层后**：代码先处理统计用的 loss，再执行第 205 行的 `optimizer.step()`。这时优化器才用累计梯度更新本地参数。[参数更新位置](/home/hongshi/projects/picotron_tutorial/step8_pipeline_parallel_1f1b/train.py:205)

所以，**GPU 2 要等 A、B、C、D 全部走完自己的本地反向；GPU 0 是否已经做完 D 的反向，并不是 GPU 2 调用优化器的判断条件。** 各 rank 按自己的执行进度走到同一行代码，各更新一次本地权重。

### 本地阶段何时可以更新

**用户**

对应的 GPU 只要完成了 MicroBatch，在所有的 MicroBatch 的本地返传了之后，就可以调用优化器来优化本地的参数，而并不需要等待 GPU 这一端做完所有 P 次的 MicroBatch 之后才能开始调用优化器。所以说，这里的 Optimizer Step 的地点是在当前的 GPU 这一端。进行完了所有的反向传播之后就可以开始了。

**助手 · 进度**

我把你这次关于本地更新时机的表述补进 Step 008 的 flow。

**助手 · 答复**

对。**在这个 1F1B 例子里，GPU 2 做完本轮所有微批的本地反向，并完成最后一次梯度交接后，就可以返回外层训练循环，由自己的优化器更新本地参数一次。**

具体到⑫，GPU 2 已经累积了 A、B、C、D 对本段参数的梯度，也把 D 的输入梯度发给了 GPU 1。GPU 1 接下来还要用这份梯度做自己的反向；它何时做完，不是 GPU 2 调用 `optimizer.step()` 的条件。[Picotron 外层训练循环](/home/hongshi/projects/picotron_tutorial/step8_pipeline_parallel_1f1b/train.py:197)

另外，若用 **P** 表示流水线阶段数、**M** 表示本轮微批数，那么每个 rank 要完成的是 **M 个微批的本地反向**。这张图里恰好 P = 4、M = 4，两者可以取不同的值。

### §2.3 候选稿 · 突出本地更新边界

**用户**

好的，那么基于当前的发现，这里的 2.3 应该做出怎样的修改呢？我觉得图上显示的差不太多，但是这里的强调点可能并不是那么突出？

**助手 · 进度**

我会沿用 §2.3 现有的⑩～⑫，把“GPU 2 梯度已齐”和“GPU 2 的权重已更新”放进同一张图，先在终端预览。

**助手 · 回复（含终端候选稿）**

现有图已经讲清楚⑪和⑫的区别。我建议只改两处：**标题点名谁在更新，把 `optimizer.step()` 从图下的一句说明提到表内，作为独立的一行。** 这样沿着“本段权重”一列，就能直接看到更新发生在哪里。

### 2.3 GPU 2 什么时候更新自己的权重？还要等 GPU 1 做完吗？

沿着 §2.2 的最后三格，只看 GPU 2 持有的这段模型。

```text
GPU 2 的执行位置     本地动作                                Q₂     梯度已包含       本段权重

⑩  稳定段结束        D 已前向，C 已反向                     [D]    A、B、C          旧权重
⑪  排空              取出 D，等待 GPU 3 返回 g_D             []     A、B、C          旧权重
⑫  排空结束          做完 D 的本地反向，发回 D 的输入梯度    []     A、B、C、D       旧权重
                     ↓ 本段调度返回，外层循环处理统计用的 loss
    外层训练循环     optimizer.step()                        []     使用全部四份     更新一次
```

**⑪ 队列已空，⑫ 梯度已齐，执行 `optimizer.step()` 时本段权重才更新。** GPU 2 把 D 的输入梯度交给 GPU 1 后，GPU 1 还要完成 D 在自己那一段的反向。教程中的 GPU 2 按自己的外层循环更新本段参数，无需等待 GPU 1 或 GPU 0 完成本轮的全部反向。

[Picotron 的排空循环](/home/hongshi/projects/picotron_tutorial/step8_pipeline_parallel_1f1b/pipeline_parallel.py:249) · [外层训练循环与参数更新](/home/hongshi/projects/picotron_tutorial/step8_pipeline_parallel_1f1b/train.py:197)

这是终端候选稿。

### §2.3 表后说明 · 上游仍有反向工作

**用户**

我觉得更加重要的是后面的这段话，也就是在表格之外的这部分。关于其他 GPU 是否依旧在进行反向传播，需要写清楚？

**助手 · 进度**

我会把表格下面的段落单独打印出来，用⑬、⑭说明 GPU 1 和 GPU 0 接下来还要做什么。

**助手 · 回复（表后文字为候选稿）**

是的。§2.3 最值得说清楚的是：**GPU 2 完成本段反向，和 D 完成整条流水线的反向，是两个时刻。** 建议把下面两段直接放在表格之后。

**GPU 2 做完 D 的本地反向时，D 在整条流水线上的反向还没有结束。** 看 §2.2 的四卡图：⑫，GPU 2 做完自己的 `R_D`，把 D 的输入梯度发给 GPU 1；⑬，GPU 1 用这份梯度做自己的 `R_D`，再把梯度发给 GPU 0；⑭，GPU 0 才做完 D 在首段的反向。

**GPU 2 更新本段权重，需要完成的是⑫的梯度交接。** 交接完成后，GPU 2 的本段调度返回，外层循环处理统计用的 loss，随后调用一次 `optimizer.step()`。GPU 1 和 GPU 0 是否已经做完⑬、⑭，不是这次调用的前置条件。因此各卡的本地更新可以错开。图中能确定的是这些依赖关系；GPU 2 实际在哪个时刻更新，要看运行时的计算和通信耗时。

[Picotron 的梯度发送与调度返回](/home/hongshi/projects/picotron_tutorial/step8_pipeline_parallel_1f1b/pipeline_parallel.py:253) · [本地优化器调用位置](/home/hongshi/projects/picotron_tutorial/step8_pipeline_parallel_1f1b/train.py:197)

### §2.3 · 完整终端候选稿

**用户**

请在当前终端上显示最终你认为比较合适的版本。

**助手 · 进度**

我会把 §2.3 的标题、表格和表后说明合在一起打印，让⑫之后 GPU 2 的更新和上游的反向都能看清。

**助手 · 终端预览及回复**

### 2.3 GPU 2 什么时候更新本段权重？还要等 GPU 1 和 GPU 0 吗？

沿用 §2.2 的四卡图。先看 GPU 2 手里的三样东西：待反向队列、本地参数梯度、本段权重。

```text
GPU 2 的执行位置    本地动作                               Q₂    参数梯度已包含    本段权重
⑩  稳定段结束       D 已前向，C 已反向                     [D]   A、B、C           旧权重
⑪  排空             取出 D，等待 GPU 3 返回 D 的梯度       []    A、B、C           旧权重
⑫  排空结束         做完 D 的反向，把输入梯度发给 GPU 1    []    A、B、C、D        旧权重
                    ↓ 本段调度返回，外层循环处理统计用的 loss
    外层训练循环    optimizer.step()                       []    使用累计梯度      更新一次
```

**⑫之后，D 还要在上游经过两次反向。** ⑬，GPU 1 用 GPU 2 发来的梯度完成自己这一段的反向，再把算出的输入梯度发给 GPU 0。⑭，GPU 0 完成首段的反向。这时，D 才走完整条流水线。

**GPU 2 可以在上游继续反向时更新本段权重。** 到⑫，它已经累积了四个微批对本段参数的梯度，也把 GPU 1 接下来要用的梯度交了出去。本段调度返回后，GPU 2 的外层训练循环就能调用 `optimizer.step()`，无需等待 GPU 1、GPU 0 做完⑬、⑭。图中的⑬、⑭标的是上游反向的顺序；GPU 2 实际何时执行更新，取决于运行时的计算与通信耗时。

### §2.3 用分叉图展示上游反向与本地更新

**用户**

能否把对应的文字在图中直接表示出来，还是说需要作为文字显示在表格下面更加清楚？
有没有更优的展现方式

**助手 · 进度**

我会试排一张从⑫分成两条路径的图，让你直接看到 GPU 2 更新本段权重、GPU 1 和 GPU 0 继续反向，各自依赖哪一步。

**助手 · 终端候选稿与回复**

我建议用**一张图，上半段是状态表，下半段从⑫分叉**。上半段看 GPU 2 的权重什么时候变，下半段看其他 GPU 在做什么。表格下面只留一句读图说明。

### 2.3 GPU 2 更新本段权重，还要等 GPU 1 和 GPU 0 吗？

```text
时间    GPU 2 的本地动作                         Q₂     梯度已包含       本段权重
⑩       D 已前向，C 已反向                       [D]    A、B、C          旧权重
⑪       取出 D，等待 GPU 3 返回梯度              []     A、B、C          旧权重
⑫       做完 D 的反向，把输入梯度交给 GPU 1      []     A、B、C、D       旧权重
        │
        ├── GPU 2 · 本段梯度已齐
        │   本段调度返回 → 外层循环处理统计用的 loss → optimizer.step() → 本段权重更新一次
        │
        └── 上游 · D 的反向继续
            ⑬ GPU 1 用收到的梯度做本段反向 → 把输入梯度交给 GPU 0
                                                   ↓
            ⑭ GPU 0 用收到的梯度做首段反向 → D 完成整条流水线的反向
```

**两条路径都从⑫的梯度交接出发。** GPU 2 调用 `optimizer.step()` 无需等待⑬、⑭完成；两条路径实际重叠多久，由运行时的计算和通信耗时决定。

### §2.3 去掉表格后的调用树形状（候选稿）

**用户**

这里是怎么做到一个表格，再加上类似于雕用树的呈现方式，我觉得这个非常奇怪。

**助手 · 进度**

我会在终端试排一个只有表格的版本，把 GPU 2 的更新时机放在表内，把⑬、⑭的上游反向放在表下。

**助手 · 终端预览与回复**

你的感觉有道理。表格里的每一行都在回答“**这一刻 GPU 2 是什么状态**”，但到了⑫突然分叉，读者就容易把 `optimizer.step()` 和上游的反向理解成 GPU 2 发起的两个子调用。这里用**一张状态表，加一段上游说明**更清楚。

### 2.3 GPU 2 什么时候更新本段权重？还要等上游吗？

| GPU 2 的执行位置 | 本地动作 | 待反向队列 | 参数梯度已包含 | 本段权重 |
|---|---|---|---|---|
| ⑩ 稳定段结束 | D 已前向，C 已反向 | `[D]` | A、B、C | 旧权重 |
| ⑪ 排空 | 取出 D，等待 GPU 3 返回梯度 | `[]` | A、B、C | 旧权重 |
| ⑫ 排空结束 | 做完 D 的反向，把输入梯度交给 GPU 1 | `[]` | A、B、C、D | 旧权重 |
| 返回外层训练循环后 | 处理统计用的 loss，调用 `optimizer.step()` | `[]` | 使用四个微批的累计梯度 | **更新一次** |

**此时上游还有什么要做？** ⑫的梯度交接完成后，GPU 1 在⑬做 D 的本段反向，再把输入梯度传给 GPU 0；GPU 0 在⑭做 D 的首段反向。GPU 2 已经交出了上游需要的梯度，因此可以按自己的外层循环更新权重，**无需等到⑭**。表中把更新位置写成“返回外层训练循环后”，因为源码确定了这次调用在 GPU 2 本地的先后顺序，却没有把它固定在上游的⑬或⑭。

### §2.3 单表预览

**用户**

全放在 testcode，並非正式；正式的只要申請一個表格。

**助手 · 进度**

我会把预览放在 `text` 代码块里，正式内容收成一张表，把 GPU 2 是否需要等待上游也写进表内。

**助手 · 预览**

```text
§2.3　GPU 2 什么时候更新本段权重？

GPU 2 的执行位置    本地动作                    Q₂     梯度已包含    本段权重    与上游 GPU 1、GPU 0 的关系
─────────────────   ─────────────────────────   ────   ──────────    ────────    ───────────────────────────
⑩ 稳定段结束        D 已前向，C 已反向          [D]    A、B、C       旧权重      D 的输入梯度尚未算出
⑪ 排空              取出 D，等 GPU 3 回传梯度   []     A、B、C       旧权重      GPU 1 仍需 GPU 2 算出 D 的输入梯度
⑫ 排空结束          做完 D 的反向，发回梯度     []     A、B、C、D    旧权重      GPU 1 接手，在⑬反向 D，再把梯度发给 GPU 0
返回外层训练循环    处理统计 loss，执行         []     使用累计梯度  更新一次    GPU 2 无需等待 GPU 1 做完⑬或 GPU 0 做完⑭
                    optimizer.step()
```

### §2.3 单表正式写入正文

**用户**

我觉得通过这种方式重写是最好的，那么直接把最后一次这个表格替换原文的 Markdown 文件。

**助手 · 进度**

我会把 Step 008 的 §2.3 替换为刚确认的六列表格，正文使用 Markdown 表格，并核对它与 §2.2 和章末的边界。

**助手 · 回复**

已将 [Step 008 §2.3](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/03-pipeline-parallel/steps/step-008-pipeline-parallel-1f1b/README.md:252) 替换为确认的六列 Markdown 表格。最后一行明确标出 GPU 2 在外层调用 `optimizer.step()` 更新一次本段权重，无需等待上游完成⑬、⑭。

### §2.3 恢复终端等宽代码块

**用户**

还是表格，不是说了要写在对应的 textcode 当中
而不是表格的形式？

**助手 · 进度**

我上一轮把 `text` 代码块误改成了 Markdown 表格。现在按你确认的终端样式恢复，并检查 §2.3 使用的是 `text` 围栏。

**助手 · 回复**

已把 [Step 008 §2.3](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/03-pipeline-parallel/steps/step-008-pipeline-parallel-1f1b/README.md:252) 恢复为你确认的 `text` 代码块。已核对围栏、列对齐和换行，正文会按终端的等宽文本样式显示。

### §2.2 图二的等宽排版预览

**用户**

有没有办法优化一下当前这里的图 2 点 2 的图 2 的第二张大图？
这里感觉呈现的方式还是非常奇怪。是由于中文和英文没有办法完全对齐，对吗？还是说在计算对应的 px 值的时候，没有办法做到完全对齐？？

**助手 · 进度**

我先检查 §2.2 图二各列在源码里的实际起始位置，再在终端预览一种不靠中文空格对齐的排法。

**助手 · 回复和预览图**

**有字宽的影响，也有排版顺序的问题。** 当前图是 `text` 代码块，用空格排版。按汉字占两格、圈号和箭头占一格来数，源码每行在队列列之前都是 66 格。如果显示环境把 `③`、`→` 等符号按两格处理，同一列前面的宽度就会变成 66～69 格。这里没有计算 `px`。即便完全对齐，读者也得越过一大段长短不一的动作说明，才能比较右侧的状态。

我建议继续用 **`text` 代码块，把短状态列放左边，中文动作放最后**。这样后续列的位置只由 ASCII 字符决定。下面是第二张大图的终端预览：

`t` 对应图一的时间格（`05` 就是⑤）。`Q2` 是待反向队列，`outside` 是队列外仍需保留激活的微批，`total` 按微批计数。每行显示该动作发生时的状态。

```text
t       Q2       outside   total   GPU 2 的动作
------  -------  --------  ------  ------------------------------
预热
03      [A]      -         1       前向 A，向 GPU 3 发出 y_A，存入 A

稳定
04      [A]      B         2       前向 B，向 GPU 3 发出 y_B
05      [A]      B         2       下一步已排定反向 A，等 GPU 3 返回 g_A
06      [A,B]    -         2       收到 g_A，先把 B 追加到队尾
06      [B]      A         2       取出队首 A，用 g_A 做 A 的反向
06      [B]      -         1       A 反向完成，与 GPU 1 双向收发
                                   发给 GPU 1：A 的输入梯度 dx_A
                                   收自 GPU 1：C 的隐藏状态 x_C

07      [B]      C         2       用 x_C 前向 C，发 y_C，等 g_B
08      [C]      -         1       存 C、取 B、完成反向 B；发 dx_B，收 x_D

09      [C]      D         2       前向 D，发 y_D，等 g_C
10      [D]      -         1       存 D、取 C、完成反向 C；发 dx_C

排空
11      []       D         1       取出 D，等 GPU 3 返回 g_D
12      []       -         0       D 反向完成，向 GPU 1 发回 dx_D
```

竖着看 `total`，⑥的三行是 **2、2、1**；横着看⑤，能直接读出 **A 在队列里，B 在队列外，GPU 2 正在等 A 的梯度**。

### §2.2 图二采用两位数时间格

**用户**

我觉得这样的时间方式特别好，按照最新的时间方式来修改一下图 2 的 2.2 节。

**助手 · 进度**

我会把 §2.2 图二换成刚确认的 `03`～`12` 时间格排法，把队列和激活数量放在左侧，并同步调整图题和读图说明。

**助手 · 回复**

已更新 [Step 008 §2.2 图二](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/03-pipeline-parallel/steps/step-008-pipeline-parallel-1f1b/README.md:210)，采用 `03`～`12` 时间格。左侧对齐队列、队列外微批和激活总数，右侧显示中文动作。`06` 分成三行，可以直接看出激活总数在 A 的反向完成时从 2 降到 1。

### Step 008 章末图 · 回到一次完整更新（候选）

**用户**

好的，那么我们目前需要在章末如何构建这张图呢？？
传统意义上的章末图是基于代码整体架构的。那么目前因为是在讲解各种机制，所以你会考虑如何构建这里的章末图。？
看一下之前的各个 steps，包括其他 repo 中的章目图是如何呈现的，可以看一下 Kubernetes 或者 harbor

**助手 · 进度**

我会用 repo-reading-chapter-flow 的方法，对照 Picotron 前几步、Kubernetes 和 Harbor 的实际章末图，再把适合 Step 008 的候选图打印在终端里。

**助手 · 终端候选图与回复**

**我建议 Step 008 的章末继承 Step 007 的流水线边界，同时把 1F1B 放回一次完整的参数更新。** 现在的章末只列了三卡例子的队列峰值，而读者刚在 §2.2、§2.3 跟完了四卡图里的 GPU 2。章末继续用四卡、四个微批，能直接认出刚读过的位置。

对照几个已有章节，我会借用这些做法：

- **Picotron Step 006、007** 都回到一次权重更新。006 把梯度桶放回本地累计、跨 rank 归约和 AdamW 更新；007 保留阶段间的隐藏状态和反向梯度。008 最适合继承这两点。[Step 006 章末](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/02-data-parallel/steps/step-006-data-parallel-bucket/README.md:182) · [Step 007 章末](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/03-pipeline-parallel/steps/step-007-pipeline-parallel-afab/README.md:189)
- **Kubernetes S02** 保留「Python 提交 Pod → 收到创建结果」，只在已有的 `Create(obj)` 处展开 etcd 写入。**Harbor H04** 保留整个 Job，只在 Trial 执行命令的位置展开 `environment.exec()` 和结果返回。对应到本章，值得展开的位置就是 `zero_grad()` 与 `optimizer.step()` 之间的本地调度。[Kubernetes S02 章末](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/kubernetes/topics/01-agent-sandbox-pod/steps/step-002-etcd-pod-object/README.md:141) · [Harbor H04 章末](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/harbor/topics/01-trial-sandbox-backend/steps/step-004-opensandbox-exec/README.md:188)

### 章末候选图 · 四个微批怎样经过流水线，完成一次本地权重更新？

```text
一次训练更新 · PP=4，微批 A、B、C、D
各 rank 先执行 optimizer.zero_grad()

前向交接    input_ids → GPU 0 → h1 → GPU 1 → h2 → GPU 2 → h3 → GPU 3 → logits → loss
反向交接                GPU 0 ← g1 ← GPU 1 ← g2 ← GPU 2 ← g3 ← GPU 3
                        每段留下本地参数梯度，把对输入的梯度交给上游

本地调度    warmup       steady                             cooldown       Q peak
                                                                         AFAB  1F1B
GPU 0       FA FB FC     FD/RA                              RB RC RD       4     4
GPU 1       FA FB        FC/RA  FD/RB                       RC RD          4     3
GPU 2       FA           FB/RA  FC/RB  FD/RC                RD             4     2
GPU 3       —            FA/RA  FB/RB  FC/RC  FD/RD         —              4     1

各 rank 的出口    本段 A、B、C、D 的反向完成，完成所需梯度交接
                  → 返回外层训练循环 → 本地 optimizer.step() → updated weights
```

**按 GPU 横着读。** `FB/RA` 表示同一张卡先做 B 的前向，再做 A 的反向。三列表示各卡自己的阶段，同列动作可以发生在不同时间。以 GPU 2 为例，它在 `FB/RA` 这一轮就用完了 A 的前向记录，队列峰值由 AFAB 的 4 条降到 2 条。到 `RD` 完成并发回梯度，四个微批对本段权重的贡献才齐，本地优化器更新一次。峰值按微批记录数计；实际显存与耗时需要运行测量。

这张图适合做章末，因为读完 GPU 2 那一行，读者可以再看 GPU 0 和 GPU 3，自行解释**为什么同一种调度在首段仍需留 4 份记录，在末段只需留 1 份**。

### 章末压缩图与具体时间格（预览）

**用户**

好的，我也觉得这样比较合适。但是有一个问题：虽然这里显示了 Warmarm、Steady、Cooldown 和 Peak，但无法显示在某个特定时间节点具体在做什么。因为在压缩过程当中，部分信息缺失了。

**助手 · 进度**

我会保留预热、稳定、排空的压缩表，再把 §2.2 的时间格标回每个动作。用 `05` 和 `06` 试读，就能看出同一时刻各卡在做什么。

**助手 · 终端候选图与回复**

确实，原图里的 `FB/RA` 只说明 GPU 2 先前向 B、后反向 A，读者很容易把它看成两个紧挨着的时间格。实际上 **B 的前向在 04，A 的反向在 06，中间的 05 正是 GPU 2 等梯度的时刻**。

我建议保留章末图的前向交接、反向交接和本地更新，只调整中间的调度部分。每个动作前标上 §2.2 的时间格，斜杠仍表示同一轮稳定循环。比如 `04:FB / 06:RA` 表示这一轮跨过了 05。

```text
GPU     warmup                steady                                  cooldown             Q peak
                                                                                          AFAB / 1F1B
GPU 0   01:FA  02:FB  03:FC   04:FD / 08:RA                           10:RB  12:RC  14:RD    4 / 4
GPU 1   02:FA  03:FB          04:FC / 07:RA   08:FD / 09:RB           11:RC  13:RD           4 / 3
GPU 2   03:FA                 04:FB / 06:RA   07:FC / 08:RB           12:RD                  4 / 2
                              09:FD / 10:RC
GPU 3   -                     04:FA / 05:RA   06:FB / 07:RB           -                      4 / 1
                              08:FC / 09:RC   10:FD / 11:RD
```

图下只放大 **04～06** 这一个窗口，按同一时刻横着读。圆点表示该格没有本段前向或反向计算。

```text
t    GPU 0    GPU 1    GPU 2                  GPU 3
04   F(D)     F(C)     F(B)                   F(A)
05   ·        ·        等 A 的输出梯度 g_A    R(A)
06   ·        ·        R(A)                   F(B)
```

这三格把本章的机制直接显示出来：**04 四张卡都在前向，却各算一个不同的微批；05 末段先反向 A；06 GPU 2 接着反向 A，同时末段已经在前向 B。** 章末主图仍能看完整的一次更新，这个小窗口则保留了压缩时最容易丢掉的等待和并发关系。

### 章末回到四卡流水线时间图（候选）

**用户**

我觉得还是让流水线图可能更好一点。

我还是觉得之前的流水仙图可能还更好一点？

**助手 · 进度**

我会用 §2.2 那张四卡流水线图做章末主图，让同一时间格的动作继续上下对齐，只在右侧补上峰值对照。

**助手 · 终端候选图和回复**

我也建议用**之前那张四卡流水线图**做章末主图。它有一个决定性的好处：**横着能跟一张 GPU，竖着能看同一时刻四张卡在做什么。** 上一版把动作按阶段收进单元格，读者反而要搜索时间编号，才能把 GPU 2 的等待和 GPU 3 的反向对上。

章末可以沿用 §2.2 的布局，右侧加队列峰值，上下各留一行交代一次参数更新的起点和出口。时间轴展示 1F1B，右侧两列比较同样四个微批在 AFAB 和 1F1B 下的峰值。

```text
一次参数更新 · 四张 GPU，四个微批 A、B、C、D
开始：各 rank 执行 optimizer.zero_grad()

t       01   02   03   04   05   06   07   08   09   10   11   12   13   14   | 队列峰值
                                                                              | AFAB / 1F1B
GPU 0   FA   FB   FC   FD    ·    ·    ·   RA    ·   RB    ·   RC    ·   RD   |   4  /  4
GPU 1    ·   FA   FB   FC    ·    ·   RA   FD   RB    ·   RC    ·   RD    ·   |   4  /  3
GPU 2    ·    ·   FA   FB    ·   RA   FC   RB   FD   RC    ·   RD    ·    ·   |   4  /  2
GPU 3    ·    ·    ·   FA   RA   FB   RB   FC   RC   FD   RD    ·    ·    ·   |   4  /  1

GPU 2 的阶段         03 预热       04～10 稳定       11～12 排空
本地更新             本段完成四个微批的反向与梯度交接 → 返回训练循环 → optimizer.step()
```

`FA` 表示前向 A，`RA` 表示反向 A，`·` 表示该格没有本段前向或反向计算。章末配两句读图提示就够了：

- **竖看 05～06。** 05 时 GPU 3 反向 A，GPU 2 等它传回梯度。06 时 GPU 2 接着反向 A，GPU 3 已经开始前向 B。这两列直接呈现了跨卡交接。
- **横看 GPU 2。** 12 时它做完 D 的本地反向并交回梯度，此后可以返回外层更新本段权重。沿 D 的反向继续看，GPU 1 在 13 接手，GPU 0 在 14 接手。因此图里把 `optimizer.step()` 放在本地出口，不绑定到某个全局时间格。

### 确认四卡章末流水线图

**用户**

我觉得这样非常合适，把当前讲的每一个点都涵盖在张摩图列，那么按照这个部分进行对应的修改。

**助手 · 进度**

我会用刚确认的四卡流水线图替换 Step 008 的章末，并逐格对照 §2.2，核对队列峰值和本地更新的位置。

**助手 · 回复**

已更新 [Step 008 章末图](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/03-pipeline-parallel/steps/step-008-pipeline-parallel-1f1b/README.md:266)。四张 GPU 共用 14 个时间格，右侧对照 AFAB 与 1F1B 的队列峰值，图下保留 GPU 2 的三个阶段和本地更新出口。已逐格核对 §2.2 的时间线及四个 rank 的峰值。

### PP 的覆盖边界与后续阅读候选

**用户**

我在想的是，我们当前穷尽了目前所有的 Pipeline Parallel 呈现的形式了吗？还是说只是穷尽了在 Picatron Tutorial 里面的形式？还是说我们需要补充一下 Picatron 主仓或者说 Megatron 所有的 Pipeline Parallel 的最新实现？
也就是说，下一步具体做什么？下一步是查看主舱中已有的 context parallel 还是 expert parallel？

**助手 · 进度**

我会核对 Picotron 教程和主仓的实际训练入口，再对照 Megatron 官方当前的流水线调度入口，判断下一步读 CP、EP，还是继续深挖 PP。这次先确定阅读方向。

本地训练入口确认了两个 PP 选项：`afab` 和 `1f1b`。接下来我会用 repo-reading-order 和 repo-reading-scope 核对 CP、EP 的候选入口，把推荐范围限定到一个能从源码回答的问题。

**助手 · 推荐（尚未开启新步骤）**

**Step 008 可以作为 Picotron 的 PP 收尾。下一步我建议读 Picotron 主仓的上下文并行（CP），随后再用 Megatron 读专家并行（EP）。**

你现在覆盖的范围比“只读完教程”多一点，边界可以这样划：

| 范围 | 已覆盖什么 | 还值得单独读什么 |
|---|---|---|
| Picotron Tutorial | 官方 PP 两步：Step 007 的 AFAB、Step 008 的非交错 1F1B | 官方八步到这里结束 |
| Picotron 主仓 | 本地固定版本 `59714b1b` 的训练入口同样只接受 `afab` 和 `1f1b`。按**可选 PP 调度**这个口径，两种都已覆盖 | 主仓新增的 CP，以及它怎样接入已有训练循环。[本地训练入口](/home/hongshi/projects/picotron/train.py:224) · [官方主仓训练入口](https://github.com/huggingface/picotron/blob/main/train.py) |
| Megatron Core | 已对照过非交错 1F1B | 官方 `main` 的普通 PP 入口还会根据虚拟流水线配置选择**交错调度**。你之前贴的“一张设备分配多个 stage”的图，正适合留到这里读。[Megatron 调度选择](https://github.com/NVIDIA/Megatron-LM/blob/main/megatron/core/pipeline_parallel/schedules.py#L142-L151) |

**为什么先读 CP？** 你已经知道 PP 怎样让同一个微批依次经过不同模型段。CP 提出一个新问题：**同一层里，如果两张 GPU 各持有同一条序列的一半，后半段的 token 怎样看到前半段？** Picotron 主仓已经有从数据切片到 Ring Attention 的完整入口，可以继续沿真实训练程序读。EP 则会进入 MoE 的另一条路径：token 先经过 router，再送给选中的专家。当前固定版本的 Picotron 用的是稠密 MLP；已有的 EP 专题以 Megatron 为源码对照。[CP 专题](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/04-context-parallel/README.md) · [Picotron 的 DecoderLayer](/home/hongshi/projects/picotron/picotron/model.py:214) · [EP 专题](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/05-expert-parallel/README.md)

**下一次具体只读一个函数：`MicroBatchDataLoader.collate_batch`。** 设 `CP=2`，其余并行维度都为 1，沿用 Step 003 的 token 例子。读完能画出两个 rank 各自的 `input_ids`、`target_ids` 和 `position_ids`，并解释**切片边界处最后一个输入 token 要预测谁**，这一步就收住。下一次再沿后半段的一个 Q 看前半段的 K、V 怎样传过来。[数据切片源码](/home/hongshi/projects/picotron/picotron/data.py:102) · [Ring Attention 前向入口](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:17)

这样走，**CP 是主线的下一步，Megatron 的交错 PP 是保留的 PP 深入题**。补齐所有高级 PP 调度并不是进入 CP 的前置条件。

### 衔接 CP · 环上交换哪些张量？

**用户**

也就是说，这里的 ring attention 支持的是 context parallel。？

也就是说，这里的 ring attention 支持的是 context parallel。？
之前我一直不太清楚 Ring Attention 到底是什么。Ring Attention 实在强调的是通信量，就是在通信上如何使传统的 Attention 在非常长的 Context 的情况下，能够针对不同节点进行运算。？

**助手 · 进度**

我会对照 Picotron 主仓的前向实现和 Ring Attention 原论文，确认环上实际传什么，以及它对通信量和长序列计算分别有什么影响。

**助手 · 回复**

对。**在 Picotron 里，Context Parallel（CP）把同一条序列的不同 token 位置分给不同 GPU；Ring Attention 负责让这些 GPU 合作算完同一层的注意力。** 你说的“长上下文怎样跨节点计算”是准确的。关于通信，可以再精确一点：它关注的是 **传什么、按什么顺序传、传输时能否继续计算**。[Picotron 的 Ring Attention 前向](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:17)

假设一条序列是 `A B C D E F G H`，沿用 Llama 的因果注意力。只盯住 **GPU 1 上的 token E**：

```text
GPU 0 持有 A B C D                  GPU 1 持有 E F G H

第一轮                              Q_E 对本地 K/V 块计算
                                    因果掩码下，E 在这块里只看自己

块交换      K/V[A B C D] ────────→  GPU 1
            GPU 0        ←────────  K/V[E F G H]

第二轮                              Q_E 对收到的 K/V[A B C D] 计算
                                    E 又看到了 A、B、C、D
```

**E 的 Q 一直留在 GPU 1，沿环移动的是一块块 K 和 V。** GPU 1 用两轮各自的 softmax 归一化信息合并结果，得到 E 对 `A B C D E` 的完整注意力输出。GPU 0 虽然也收到后半段的 K/V，但 A～D 都不能看未来的位置，Picotron 会跳过这块计算。[块间合并与因果条件](/home/hongshi/projects/picotron/picotron/context_parallel/context_parallel.py:30)

所以核心收益是：**长序列可以分散存放，每张卡拿到一块 K/V 就能计算并累计结果。** 跨卡数据仍要传输，稠密注意力总体的计算量仍随序列长度平方增长。环形调度提供了另一个机会：在送出当前块、接收下一块的同时，用手头这块做计算，从而减少暴露出来的通信等待。这也解释了为什么“通信量变小”和“通信等待变少”是两个不同的问题。[Ring Attention 原论文](https://arxiv.org/abs/2310.01889)

### 章首之前的阅读目录（终端预览）

**用户**

在做这件事情之前，我们是否考虑一下在 step008 这边，在张手之前，给出一个类似于 folder 的文件目录数一样的 table，让人能够了解到这边的 step008 具体讲述哪些东西？？
和之前说的一样，我们要先把对应的内容放在 Terminal 提前预览一下

**助手 · 进度**

我会先核对 Step 008 的现有标题，再把章首之前的阅读目录按 `text` 目录树排出来，在终端和回复里都显示预览。

**助手 · 终端预览与回复**

建议放在 **Step 008 标题和现有导言之后、§1 章首之前**，用一个 `text` 代码块，标题叫「本章阅读目录」。保留 §2.1 的四个小节和 §2.2 的两张图，这样回来看时，可以直接找到“为什么留输出张量”或“GPU 2 为什么要等”。

```text
Step 008 · 交替前后向（1F1B）
│
├─ §1  章首 · 三张 GPU，同一份模型，两种调度
│  ├─ 图一       跟住微批 A：前向传隐藏状态，反向传梯度
│  └─ 图二与放大图  对照 AFAB 和 1F1B：A 何时反向？末段还留着哪些激活？
│
├─ §2  章中 · 从一份前向记录，走到一次本地更新
│  ├─ 2.1  为什么要保存微批 A 的输入和输出？
│  │  ├─ 2.1.1  前向：中段保存什么，末段怎样算出 loss
│  │  ├─ 2.1.2  反向：权重梯度留在本地，输入梯度发回上游
│  │  ├─ 2.1.3  计算图：为什么反向还要用到保存的输出张量
│  │  └─ 2.1.4  待反向队列：为什么刚放入 B，先取出的却是 A
│  │
│  ├─ 2.2  四张 GPU、四个微批：队首已有 A，GPU 2 还在等什么？
│  │  ├─ 图一  看四卡时间轴：哪张卡在前向、反向或等待
│  │  └─ 图二  只看 GPU 2：预热、稳定、排空各走几轮，激活留在哪里
│  │
│  └─ 2.3  本地更新：队列已空、梯度已齐、权重已更新，分别在哪一步？
│
└─ §3  章末 · 把 1F1B 放回一次完整训练更新
   └─ 四卡流水线全图：横看一张卡，竖看同一时刻，对照两种调度的队列峰值
```

### 阅读目录的插入位置

**用户**

我觉得这个非常合适，那么你觉得放在哪里比较好？

**助手 · 进度**

我会对照 Step 008 开头的实际顺序，把建议的插入位置记到本步 flow。

**助手 · 回复**

我建议放在**现有导言之后、§1 章首之前**，也就是紧接“沿用 Step 007 的模型分段……”这一段。读者先知道这一章接着解决什么问题，再用目录找到对应的图或小节。复习时也能在第一张大图之前直接定位到 §2.1、§2.2 或 §2.3。

页面开头的顺序建议是 **章节标题 → 专题导航 → 导言 → 本章阅读目录 → §1 章首图**。“本章阅读目录”用一行加粗文字引出 `text` 目录树即可，不单独编号。

### 确认放置本章阅读目录

**用户**

那么就按照这样子来放置。

**助手 · 进度**

我会把已确认的 `text` 目录树插在导言与 §1 章首之间，用加粗的“本章阅读目录”引出，并核对目录中的小节编号。

**助手 · 回复**

已将 [本章阅读目录](/home/hongshi/projects/dextermayhewjd.github.io/00-repo-reading/repositories/picotron/topics/02-parallel-training/03-pipeline-parallel/steps/step-008-pipeline-parallel-1f1b/README.md:7) 放在 Step 008 的导言之后、§1 章首之前，采用加粗标题和 `text` 目录树。已核对目录与正文的小节编号。
