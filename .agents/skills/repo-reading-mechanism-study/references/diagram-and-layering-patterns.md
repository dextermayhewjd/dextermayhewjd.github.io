# 机制主文图示设计与概念/源码分层规范

沉淀自 `#13 实验复现与 Trace`（双层解耦样板）与 `#12 Straggler 诊断与弹性容错`（四类 ASCII 原理图与分幕重构样板）。核心目标：**让读者只看第 1 层机制主文和图，就能先真正看懂“机制在解什么问题、怎么解”，再按需钻进第 2 层看具体源码实现**。

---

## 一、机制概念与源码实现的两层分离

当机制同时包含“反直觉原理”与“多仓/多函数实现细节”时，不要把大段 Python 代码和一串源码符号直接堆在机制主文里：

| 层级 | 对应文件 | 放什么 | 不放什么 |
| :--- | :--- | :--- | :--- |
| **第 1 层<br>机制概览** | `<slug>-mechanism.md` | 0. 顶部（`§0` 之上）放极简 **「脑内常驻口袋卡」**（3 条红线 + 4 行“故障症状→翻哪节”地图 + 明确不用背清单，≤15 行）<br>1. `§0` 全局定位与反直觉原理图<br>2. 每节开头用 **2 个“朴素想法为何翻车”**引出问题<br>3. 分幕原理图 / 决策树 / 竖向状态流图<br>4. 跨仓机制演进对照表、白板错觉表与切口导流链接 | 不在 `§1–§3` 主干直接贴多段 Python 实现代码；不在读者懂机制前一口气堆砌十几个内部函数名与字段名 |
| **第 2 层<br>源码切口** | `implementations/<设计问题>.md` | 固定 `commit SHA` 裁剪源码、行号定位、底层边界细节（如 `needs_offload` 显存恢复、单探针在飞等）与跨仓实现对照 | 不重复铺设 `§0` 全局背景，文首直接链回主文概览 |

> **参考样板**：
> - `#13`：[repro-and-observability-trace-mechanism.md](../../../../00-repo-reading/topics/post-training-infra/mechanisms/repro-and-observability-trace/repro-and-observability-trace-mechanism.md) + `implementations/` 2 篇切口；
> - `#12`：[straggler-fault-tolerance-mechanism.md](../../../../00-repo-reading/topics/post-training-infra/mechanisms/straggler-fault-tolerance/straggler-fault-tolerance-mechanism.md) + `implementations/` 2 篇切口。

---

## 二、四类高可读 ASCII 原理图样板

### 样板 1 · 真实执行循环分流图 + 图下速查表

- **适用场景**：整条链路有多个故障/慢点入口，需要先帮读者看清“请求真实怎么走”以及“哪些归本篇、哪些归别的专题”。
- **画法要点**：
  1. 左列严格按**真实请求流向**（含多轮循环）画动作框，**不要在左边框里写跳号数字**（避免出现 `1 → 3 → 2 → 4` 的视觉跳号）；
  2. 右侧箭头直接写**“现象对比 → 归类”**（例如“整台全员超时 vs 只有单题超长”），让单图就能立住直觉；
  3. 详细判据、防误杀红线与跨专题跳转编号（如 `#5 / #7 / #8 / #17`）**剥离到紧跟图下的紧凑小表**，绝不把所有信息全塞进同一张图里。
- **实操参考**：`#12` [图一 · 真实执行路径四路分流](../../../../00-repo-reading/topics/post-training-infra/mechanisms/straggler-fault-tolerance/straggler-fault-tolerance-mechanism.md#L11-L38)。

### 样板 2 · 带具体标尺的双情景对照时间线

- **适用场景**：解释**反直觉的并发/同步假象**（如“陪等导致真凶统计区间反而更短”“并发 `await` 下全局变量为什么串台”）。
- **画法要点**：
  1. 顶部画一把**带具体刻度的时间尺**（如 `0s  2s  4s  6s  8s  10s  12s`），不要只画没有数字的抽象方框；
  2. 把容易混淆的**两种情景上下对齐**（如“情况 A：GPU 真的算慢了” vs “情况 B：GPU 没慢，主机 CPU 卡顿迟到”），右侧直接标出算出来的数字结果，让排除法一眼成立；
  3. 属于不同半场的独立反直觉图，在 `§0` 里拆成**各自独立的两张图**，不要硬拼在同一个代码块里逼读者瞬间切频道。
- **实操参考**：`#12` [图二（训练侧 `0s–12s` 对照）](../../../../00-repo-reading/topics/post-training-infra/mechanisms/straggler-fault-tolerance/straggler-fault-tolerance-mechanism.md#L40-L55) 与 [图三（推理侧权重栅栏）](../../../../00-repo-reading/topics/post-training-infra/mechanisms/straggler-fault-tolerance/straggler-fault-tolerance-mechanism.md#L57-L70)；`#13` [图一（`ContextVar` 时间轴）](../../../../00-repo-reading/topics/post-training-infra/mechanisms/repro-and-observability-trace/repro-and-observability-trace-mechanism.md#L11-L23)。

### 样板 3 · 分幕拆图 + 排除法决策树

- **适用场景**：一个子机制包含“采集/触发 → 判定/分支 → 告警/兜底”多个阶段，单张紧凑泳道图信息过密时。
- **画法要点**：
  1. 按时间顺序拆成 **2–3 幕小图**，采用组内子编号 **`图X-1` / `图X-2` / `图X-3`**，既天然归组又不打乱全篇后续主编号；
  2. 多因归类（如 5 类慢因）优先画成**逐层排除决策树**（第 0 问数据全不全 → 第 1 问自己慢不慢 → 细分具体根因与处置），每幕下方只配 1 句收口总结，删去与图高度重合的冗余正文或重复表格；
  3. 对抗性场景（如防误杀探活）把**“无防抖为什么会翻车”**和**“加代次锁怎么拦住”**上下对照画在一幕里。
- **实操参考**：`#12` [图五-1 / 图五-2 / 图五-3（Relax 三幕）](../../../../00-repo-reading/topics/post-training-infra/mechanisms/straggler-fault-tolerance/straggler-fault-tolerance-mechanism.md#L102-L162) 与 [图六-1 / 图六-2（探活防误杀与按池换血）](../../../../00-repo-reading/topics/post-training-infra/mechanisms/straggler-fault-tolerance/straggler-fault-tolerance-mechanism.md#L175-L212)。

### 样板 4 · 三列竖向状态/阶段流图（`状态/阶段 | 发生了什么 | 说明`）

- **适用场景**：状态机流转、准入栅栏放行、跨 Rank 共识与双线结算等有清晰生命周期推进的机制。
- **画法要点**：
  1. 固定三列：**左列**串起纵向状态/阶段竖轴（`StateInitializing → StatePendingWeights → StateServing` 或 `1. 换权开始 → 2. 并行灌权 → 3. 为什么不能单卡跳过 → 4. 全员对齐`）；**中列**写动作、分叉与正反对比（`✘ / ✔`）；**右列**用大白话写“为什么这样设计”；
  2. **终端宽度护栏**：三列总宽度严格控制在 **~85–92 列以内**，避免在常见终端里自动折行把对齐打散；
  3. 仅源码级才需要关心的局部实现细节（如共卡显存恢复、单探针去重、瞬时过渡态）不要挤进主文流图，统一沉到 `implementations/` 对应小节紧贴源码说明。
- **实操参考**：`#12` [图六-3（`StatePendingWeights` 状态机闭环）](../../../../00-repo-reading/topics/post-training-infra/mechanisms/straggler-fault-tolerance/straggler-fault-tolerance-mechanism.md#L214-L237) 与 [图七-1 / 图七-2（`v11` 换权共识与双线结算）](../../../../00-repo-reading/topics/post-training-infra/mechanisms/straggler-fault-tolerance/straggler-fault-tolerance-mechanism.md#L260-L306)。

---

## 三、常见避坑与带读改图协作边界

| 常见反例 | 正确做法 |
| :--- | :--- |
| 一张图同时塞满流程、判据细节和一堆 `#5/#7/#8/#17` 编号 | 图只管真实路径与现象对比；详细判据与跨专题跳转放图下小表 |
| 反直觉同步/并发图不标具体时间刻度，让读者凭空脑补 | 标出具体时间尺（如 `0s–12s`）并列出具体秒数结果 |
| 三列 ASCII 图超过 100 列，在终端里折行散架 | 压缩列宽至 ~85–92 列，源码微操下沉到 `implementations/` |
| 主文 `§1–§3` 在讲清机制前就贴大段 Python 代码块 | 主文用“朴素想法为何翻车 + 分幕原理图”讲透机制，代码统一放 `implementations/` |
| 未经确认直接跨章节搬移图示或大改结构 | **先在终端打印草图并列出拟修改清单，经用户确认后再落盘修改** |
