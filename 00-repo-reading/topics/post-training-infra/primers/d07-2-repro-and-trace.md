# D07-2 · #13 实验复现与全链路 Trace / 可观测性

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-repro_and_observability_trace) · [阅读清单 #13](../current-reading-list.md#reading-13)

## 1. 最基本原理（白板层）

一条多轮 Agent 轨迹要经过调度器、Proxy、推理引擎、工具沙箱、评估器和训练 rank。任何一处抽风（模型版本漂移、工具超时、截断）都会让奖励骤降。**全链路 Trace** 给整次任务绑定唯一的 Trace / Witness ID，把每轮真实输入、工具返回值、策略与评估器版本挂在同一条时间线上；**可复现（Replay）** 则要求给定同一批 Trace 记录，能按当初条件把问题轨迹原样回放出来定位根因。

## 2. 一张最小白板图

```text
一次低分轨迹（reward = 0，为什么错？）
         │
         ▼ 顺同一条 Trace / Witness ID 反查 5 段现场
[调度/版本] ──► [Proxy/TITO input_ids] ──► [工具/沙箱事件] ──► [Eval 判分证据] ──► [训练 rank]
  v12 权重        第2轮是否重分词?          是否触发超限/超时?     错在答偏还是崩溃?    mask 是否对齐?
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **批不变性（Batch Invariance）与数值非确定性**：即使随机种子和提示完全相同，不同并发 batch 拼法导致的浮点归约顺序差异、投机解码验证、或 MoE 路由翻转仍会让采样/前向 logprob 对不上，重放必须对准确定性前向/采样支撑边界。
2. **跨进程透传与高吞吐落盘开销**：Trace ID 与 OpenTelemetry span 既要穿过异步协程、HTTP Proxy 和沙箱容器边界，又要在千并发采样下避免全量日志把磁盘和存储打穿。
3. **外部状态副作用的重放隔离**：纯文本输入容易保存，但 Agent 改过的本地文件、数据库或远端 API 副作用往往不可逆，重放时要分清“确定性数据回放”还是“只重演模型与历史工具观察”。

## 4. 已知锚点与证据边界

- **本地检索底稿**：[评估 / 复现 / 沙箱检索主稿 §二](../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md)
- **代表框架与 PR 线索**：`relax` [#279](https://github.com/redai-studio/Relax/pull/279)（确定性重放）/ [#555](https://github.com/redai-studio/Relax/pull/555) / [#484](https://github.com/redai-studio/Relax/pull/484)（OTel）· `verl` [#8026](https://github.com/verl-project/verl/pull/8026)（批不变性）/ [#2345](https://github.com/verl-project/verl/pull/2345) / [#5986](https://github.com/verl-project/verl/pull/5986) · `miles` [#3354](https://github.com/radixark/miles/pull/3354) / [#1405](https://github.com/radixark/miles/pull/1405) / [#4550](https://github.com/radixark/miles/pull/4550) · `areal` [#539](https://github.com/areal-project/AReaL/pull/539) / [#591](https://github.com/areal-project/AReaL/pull/591) · `skyrl` [#2237](https://github.com/skyrl-project/SkyRL/pull/2237) · `nemo-rl` [#5410](https://github.com/NVIDIA-NeMo/RL/pull/5410) / [#1534](https://github.com/NVIDIA-NeMo/RL/pull/1534)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
