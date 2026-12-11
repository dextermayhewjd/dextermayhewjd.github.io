# Server Mode / 独立推理服务化 · 阅读交流记录

[专题导航](README.md) · [机制主文](server-mode-rollout-mechanism.md) · [上层决策日志](../../flow.md)

## 2026-12-08 · 阶段 2 只读分诊采证与落地首个 `#14 v6` 范式 3 文件草稿

**用户**

> 我在想的是，我们是否先需要开启多个 agent，批量将这里的阶段二全部按照目前的这个自动化评估（而非 ripple and observability trace）的部分延展下去批量读完？
> 我觉得合适，那么现在就并行派出 Agent A 到 D 吧。
> 你打算具体做什么？然后我觉得，新建五个机制，不是每个单独建立了吗？我觉得应该是每个单独建立吧，对吧？还说其中有一个已经目前建立过了，但我觉得那个 transfer queue 主要我自己其实也没有看。其实你可以再从头完整写一遍，觉得也没有什么问题。
> 写出一个机制的草稿吧

**分诊与立项边界记录**

- 明确目录原则：阶段 2 的每个机制严格遵守 `1 概念 ID = 1 mechanisms/<slug>/`（每个机制独立建夹，绝不合并；`#8 transfer-queue` 后续也可按同一 `#14 v6` 风格重写主文导读），并按用户指示**先落地阶段 2 第一个机制（`05. #4 Server Mode / 独立推理服务化`）的 3 文件草稿**检验可读性，不一口气盲铺全部草稿。
- 对齐 `anchors/server_mode_rollout.md` 4 个工程子方向完成三层分诊：
  - **主战场**：子方向 1（常驻独立服务 / Router 架构下的双层 ID 关联、超时/断连远端 Abort 穿透、先刷回包再记轨迹及训练元数据回传；其中粘性缓存与排队权衡留 `#2`，自适应并发与 PD 分离留 `#15`）；
  - **地基前提**：子方向 2（服务持有当前策略版本号并在换权窗口暂停/中止在途请求；无全收集权重传输留 `#21`/IPC，旁路 `EvalFleet` 已在 `#14` 精读）；
  - **显式留白**：子方向 3（多模态 / OPD / R3 / 采样支撑集载荷分流至对应专题）与子方向 4（未合入统一服务 RFC 留锚点页，折叠区提炼 `prime-rl #1164 → #1187` 猴补丁回退反证）。
- 本轮产出（严格对标 `#14 v6` 与 `#5` 的 3 文件轻量结构，不拆 `implementations/` 与 `reports/`）：
  - 新建 [README.md](README.md)：核心问题、三条硬不变量、观察点、停止位置、三仓固定版本表（Slime `8ec3d9edd9` + verl `4f35088dd0` 双主锚点，附 AReaL `112f6643fc` 轻对照）与显式留白；
  - 新建 [server-mode-rollout-mechanism.md](server-mode-rollout-mechanism.md)（v1 草稿）：沿 `task-42` 在策略 `v7` 下的第 2 轮请求贯通 §0 开篇三图 → §1 Slime 纯 HTTP 网关正常路径（①–⑥）与失败/取消出口表 → §2 `verl` 内嵌 `AsyncLLM` 准入闸门与同进程 `engine.abort` → §3 `AReaL` 租约护栏 Fail-Closed 轻对照 → §4 代码核对清单（`#code-check`）与上下游衔接；
  - 同步登记：`domains.json`（`draft`）、总表精读列、`mechanisms/README.md`、`current-reading-list.md`（`#4` 保持 `☐` 未读）、PR 锚点页回链与上层 `flow.md`。
- 当前状态：`draft`，待用户审阅图稿、交互带读与闭卷验收。

## 2026-12-09 · 进入 `#4` 冲刺带读，于 `§0` 之上补入「脑内常驻口袋卡」

- 完成 `#5` 勾选已读后转入腾讯 JD 第二篇必收项 `#4 Server Mode`。按用户要求在 [server-mode-rollout-mechanism.md](server-mode-rollout-mechanism.md#L5-L21) `§0` 之上先行补入「脑内常驻口袋卡」（3 条红线 + 4 行故障地图 + 不用背边界），随后经用户确认按 `#12` 双层分幕范式重构 `§0` 图一（去程双 ID + 回程内外分流）及 `§1–§3`（替换为图四-1/2、图五-1/2、图六，4 段 Python 源码下沉至 [implementations/server-mode-cancel-and-admission.md](implementations/server-mode-cancel-and-admission.md)），并同步 [README.md](README.md)。状态仍为 `draft` / `☐`，待逐小块带读与闭卷收口。

## 2026-12-10 · 续读 `#4` 图一/图二并重构图三为「第 0 行共通共识 + 三家白话落点」

- 用户准确复述图一（`session_id` 多轮不变、单轮 `rid` 每轮新铸，引擎返回后对外标准回复、对内截留 `output_ids / logprobs / weight_version`，与 Slime 一致），并追问图二两类脏现场（异常捕获发 `abort` 与先 `_respond` 再 `record_turn`）在下文与源码切口的具体位置。
- 讨论图三呈现时，用户指出“共通底座与下方分叉表若换列名会割裂，无法从上到下连贯读出同列对应关系”；经确认，先将 [server-mode-rollout-mechanism.md](server-mode-rollout-mechanism.md#L63-L106) 的**图三**替换为「第 0 行 = `★ 共通设计`，双横线下方三行沿完全相同的 ①/②/③ 列写出白话落点，标明列 ② 为分叉根源 → 决定列 ③」，原版带完整英文类名的 3×3 表收进下方 `<details>` 留作字典；随后将顶部口袋卡中的 4 行表格改为无表格箭头列表（保留图二不动）。
- 续读 `§1 Slime`（用户准确复述图四-1 与图四-2）与 `§2 verl`：澄清每轮新铸单轮 ID 不影响前缀 KV 复用（引擎按 `prompt_token_ids` 前缀树匹配，粘性 `session_id` 送回原机即可命中），并核对本地 `vllm_async_server.py:L1381-1459` 讲清 `_park_until_admitted` 三路判定与 `_admitting +1 / -1` 防门缝竞态。经确认，更新主文 [图五-1](server-mode-rollout-mechanism.md#L173-L195) 展开准入闸门与入队步骤，并在 [切口 §3](implementations/server-mode-cancel-and-admission.md#L67-L105) 补齐 `_park_until_admitted` 与 `finally` 防计数泄漏源码。
- 深入追问 `图五-2` 的 `_admitting -= 1` 与 `await` 竞态边界：对照 `vllm_async_server.py:L1300-1355` 明确“走廊 / 门缝（`await` 缝隙）/ 教室”三区域及 `pause_generation(mode="abort")` 退回 `stop_reason="aborted"`（后续续跑交接 `#7`）；经用户确认，将 [图五-2](server-mode-rollout-mechanism.md#L197-L250) 替换为三区域对照图 + 默认折叠的 14 行并排协程交错速查。同时记下待办：在 `#4` 收尾后单独整理一份实战 `asyncio` 易错用法清单。待续看 `§3 AReaL`。
