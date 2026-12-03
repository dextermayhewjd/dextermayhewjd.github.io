# H05 · 从一次命令的结果回到整批评测

[本章正文](README.md) · [H04 交流记录](../step-004-opensandbox-exec/flow.md)

## 为什么先读 H05？

读完 H04 的命令往返后，你询问 Step 5 要做什么，以及取得 execd 地址是否需要回到 Kubernetes。我们对照路线，区分了 OpenSandbox O02 的端点解析和 Harbor H05 的验证、释放与汇总。你决定先沿 Harbor 跟完这次 Trial，再接 OpenSandbox 的三个步骤。

## 章首、章中和章末怎样接起来？

你要求结合前几步和现有 skill，先在 Terminal 预览 H05 的 Markdown。预览沿用 Task A 的第 #01 次尝试：章首继承 H04 章末图，章中展开验证与环境释放，章末回到 H01 的 [4] 和 [5]。这三个位置分别交代一次命令的 ExecResult、一次尝试的 TrialResult 和整批评测的 JobResult。你确认按这个方向创建正文。

## 源码核对后修正了什么？

预览把共享环境的停止画在 _finalize() 中。核对 Harbor 提交 500af913 后，正文改为：SingleStepTrial._run() 在共享环境中完成验证，随后调用 _stop_agent_environment()；外层 Trial.run() 在 finally 中进入 _finalize()，已停止的环境跳过重复清理，Trial 保存结果并发出 END。这次核对来自静态源码，本轮没有运行实际沙箱。

正文创建后，你明确要求本步的沟通过程也保存在同目录的 flow.md 中。

## 章中改用独立验证环境

你选择在本章示例中显式配置独立验证，要求保留原图的制品交接与评分，在两份环境旁补上 OpenSandbox SDK 泳道。Terminal 预览确认后，正文分别展开 Agent 环境和验证环境的停止过程，并标出制品经 Trial 目录传入新沙箱的位置。

## 章中三节分别跟踪什么？

你确认保留三节。2.1 跟制品从 Agent 环境经过 Trial 本地目录进入验证环境；2.2 跟评分产生、验证环境收尾和 Trial 保存结果；2.3 接回 H01 的整批汇总。

## 从制品到整批统计

你追问了 output.json、奖励文件与 JobResult.stats 各自的数据来源。经 Terminal 预览确认，章中用同一份程序制品串起三节：2.1 画文件的存放位置，2.2 展开脚本写奖励、Harbor 读取奖励的过程，2.3 用三次二值奖励说明 pass@2 怎样算出。

## 两张累计图怎样配合？

你选择沿用 H03 的排法：§2.4 默认展开 #01 的完整路径，§3 压缩同一组泳道与 [1]–[5] 编号。两图都在 [4] 和 [5] 之间保留 Job 汇总 Trial 记录的动作。Terminal 预览确认后写入正文。
