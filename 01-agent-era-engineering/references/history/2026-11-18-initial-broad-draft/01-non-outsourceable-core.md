# 01 · 核心判别尺：哪些代码绝不能外包“理解权”？哪些直接放过？

[返回归档入口](README.md) · [返回专题入口](../../../README.md) · [下一篇：冷启动协作法](02-cold-start-collaboration.md) · [三仓实战对照](2026-11-18-slime-dressage-harbor-review.md)

## 1. 先破除一个误区：“二八律”不是硬逼自己手敲 20% 语法

传统的“二八手搓律”建议留 20% 核心代码关掉补全亲手敲，这隐含了一个前提：**人已经知道该怎么设计，只是为了保持语法肌肉记忆。**

但在真实学习与工程进阶中（尤其是面对分布式 Agent 框架、陌生协议或跨语言组件时）：
- 手写语法细节本来就不如 Agent 快、不如 Agent 熟；
- 强行去手敲一堆 `for` 循环、字典取值或 `asyncio` 样板包装，只会把极其有限的工作记忆耗死在**语法体力活（外在负荷）**上，反而没精力去想真正致命的架构问题。

因此，在 Agent 时代，真正的二八分界线不是**“谁敲键盘”**，而是**“理解权与决策权能不能外包”**：
- **80% 机械执行区**：不仅可以让 Agent 写，连读源码时都应该快速折叠略过，绝不逐行抠细节；
- **20% 认知核心区**：哪怕代码是 Agent 敲出来的（甚至只有短短 10 行），你也必须**亲自掰开揉碎想透每一条因果关系**，绝不能当黑盒糊弄过去。

---

## 2. 30 秒黄金判别尺：拿到一段代码，怎么知道它重不重要？

遇到任何一段源码（或 Agent 准备生成的一段代码），只问这 **两个问题**：

1. **如果这段代码写错了，它是“当场显式报错崩溃”，还是“静默跑通但把下游数据/状态搞脏（Silent Corruption）”？**
   - 当场报 `KeyError / TypeError / 400` 的局部代码 → 风险极低，可外包；
   - 不报错但导致多轮历史错乱、训练 mask 错位、并发结果串台、远端容器泄漏 → **绝对核心，必须亲自想透！**
2. **这段代码是“单一输入到单一输出的局部纯转换”，还是“跨越了进程、网络、并发任务或生命周期阶段”？**
   - 局部纯转换 → 看懂输入输出例子即可，内部循环不重要；
   - 跨组件交接点 → **一行都不能放过！**

---

## 3. 可以放心外包、读时一眼扫过的 80%（含大量普通 Loop）

很多代码看起来很长、缩进很深、循环很多，但工程含金量属于“胶水与体力活”，**不要在上面耗费心智**：

| 机械代码类别 | 特征说明 | 我们在当前项目中的真实对应 |
| --- | --- | --- |
| **① 字段搬运与格式拼装 Loop** | 把列表/字典按固定映射重组为另一份 JSON/字典，无跨请求状态 | `minimax_adapter._request_body` 遍历 `messages` 与 `tools` 组装 HTTP 请求体 |
| **② 文件、目录与字节流遍历 Loop** | 磁盘文件扫描、流式分块读写、正则脱敏替换 | Harbor `Trial._scrub_jobs_dir` 扫描输出目录替换敏感词；沙箱 `tar` 上传下载字节流 |
| **③ 局部类型与参数门卫校验** | 检查字符串非空、URL 前缀、字段类型报错信息 | `_validated_endpoint` 检查 `https://`、拼装报错字段路径文本 |
| **④ 标准套路型等待/心跳包装** | 只要你拍板了“重不重试、超时多久”，内部的 `while + sleep` 纯属套路 | SSE 保活心跳循环、固定模式的异步 HTTP 发送包装 |
| **⑤ 测试脚手架与 Mock 样板** | 搭假服务器、造临时目录、塞固定 JSON 响应；**你只管最后的 `assert`** | `test_minimax_adapter.py` 中构造 `httpx.MockTransport` 的准备代码 |

> **关键提醒**：同样是 `for / while` 循环，如果它只是“把 N 个同质元素逐个处理一遍”，它就属于上面的 80%，看懂 1 个元素的输入输出就够了，不需要逐行推演循环体。

---

## 4. 绝对不能外包“理解权与拍板权”的 20%（五大必啃核心）

以下 **5 类代码/设计点**，是系统的骨架与命门，也是高级工程师面试真正追问到底的地方。遇到它们必须停下来彻底想清：

### 核心一：跨层数据契约与“真伪/损益边界”（Data Contract & Honesty）

- **核心追问**：
  1. 这个数据结构里为什么是这几个字段？**删掉其中任何一个，下游哪一步会坏？**
  2. 穿过这一层后，什么信息增加了，什么信息永久丢失了？
  3. 当上游缺失某项能力（例如商业 API 不返回采样 token 和 logprob）时，怎么诚实表达（`None` / 空数组 / 显式拒绝），**绝不伪造看似合法的假数据**？
- **项目实例**：
  - `agent-api-integration` 的 `contracts.py`：为什么 `GenerationResult` 除了 `content` 和 `tool_calls`，还必须原样保留完整 `assistant_message`？（因为多轮工具回合重放时，拆散重建会丢掉厂商特定的推理块或协议字段。）
  - `Dressage` 评测记录合同：为什么无本地模型时 `tokens / full_logprobs / full_loss_mask` 必须留空并配合 `require_trainable_tokens=False`，而绝不能拿本地分词器重编一套 token 塞进去？
  - `Slime` 训练数据转换（Step 016）：`Sample` 变训练数据时，`loss_mask` 的 `0`（环境/提示词）与 `1`（模型生成）怎样精确对齐？错一位训练也不会崩，但梯度全错。

### 核心二：有状态协调循环的“先后闸门”（Stateful Coordinator Gates）

- **它和普通 Loop 的本质区别**：它不是在遍历数据，而是在**指挥多个独立运行的组件切换状态**。
- **核心追问**：为什么步骤 A 必须在步骤 B 之前完成？中间的 `await / ray.get / Condition.wait` 到底在等谁的什么保证？如果把两行颠倒，会出现什么并发事故？
- **项目实例**：
  - `Slime train.py` 主循环：`async_train` → `ray.get` 等待训练算完 → `training_completed` 登记批次消费 → `pause_rollout_admission` 暂停后台接新活并等确认 → `update_weights` 向生成侧同步新权重 → `resume_rollout_admission` 按原状态恢复。这里不看指标打印，只死磕**这 6 个闸门的先后因果**。
  - `Harbor Trial.run` 的生命周期骨架：`prepare → run → collect → verifier` 与 `except CancelledError`、`finally _finalize` 的嵌套顺序——为什么 `_recover_outputs` 停过一次环境，`_finalize` 里还要再兜底停一次？

### 核心三：并发执行下的“身份归属与隔离锁”（Attribution & Isolation）

- **核心追问**：当 10 个任务同时在跑时，请求、日志、奖励和沙箱靠什么唯一凭证对号入座？谁允许并发，谁必须串行加锁？
- **项目实例**：
  - `Harbor` 跑黑盒 Claude Code CLI 时，CLI 自己发出的 HTTP 请求为什么能穿过 `Dressage Gateway` 准确记到第 `k` 号 Trial 的 `SessionManager` 账本上，而不会串到隔壁 Trial？
  - 并发领取预热沙箱（WarmPool / Claim）时，怎样保证两个 Trial 不会领到同一个容器或误删对方的环境？

### 核心四：异常、超时与外部取消时的“双端收口”（Failure & Orphan Cleanup）

- **核心追问**：如果任务跑在半路被 `CancelledError`、进程崩溃或网络超时打断：
  1. **数据侧**：半截残缺结果会不会混进正常评测统计或训练样本池？
  2. **资源侧**：本地内存标了 `stopped=True`，**远端机器（Docker / K8s Pod / Claim）真的释放了吗**？清理自己也抛异常时会不会吞掉原始取消信号？
- **项目实例**：
  - `DressageHarborPlugin` 收到 `CANCEL` 时打上 `cancel_requested / poisoned`，从而在随后必达的 `END` 事件里跳过正常训练 bundle 提交，但依然执行 `finally` 里的路由关闭。
  - `Harbor BaseEnvironment` 接入 K8s `Agent Sandbox` 时，`start()` 等待就绪中途被取消，已创建的 `SandboxClaim` 由谁清理？

### 核心五：可插拔组件的“切口位置（Extension Seam）”与 Trade-off

- **核心追问**：当我们要换模型后端、换沙箱底座、换评测规则时，**刀切在哪一层能做到“上游编排不动、下游协议不脏”**？如果有两种切法，各自牺牲了什么？
- **项目实例**：
  - 为什么接入 MiniMax 消息 API 时，刀切在 `Dressage Proxy` 的分词之前（`message_backend`），而不是去改 SGLang HTTP 客户端，也不是重写一套 Harbor Agent？
  - 为什么 `Harbor` 接入 `Slime` 走批量 `rollout-function` 钩子（由 Harbor `Job` 管队列），而不是塞进单条样本的 `custom-generate` 钩子里叠两层并发队列？

---

## 5. 一张速查对照卡（贴在每次阅读与编码前）

```text
看到代码 / 准备让 Agent 写代码时：
├── 只是拼字典、扫文件、转格式、搭 mock？
│     └── 【80% 外包区】直接让 Agent 写 / 折叠跳过，只看输入输出样例与最终 assert。
└── 涉及以下任一词：Contract 字段、先后顺序等待、Session/Trial 归属、Cancel/Timeout 收尾、换底座切口？
      └── 【20% 必啃区】停下来！不求亲手敲语法，但必须能用自己的话画清状态变化与异常后果。
```
