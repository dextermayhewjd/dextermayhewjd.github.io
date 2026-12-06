# D07-3 · #14 自动化评估体系（Eval / Verifier / Judge）

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-automated_eval_and_judge) · [阅读清单 #14](../current-reading-list.md#reading-14)

## 1. 最基本原理（白板层）

RL 训练中算分这件事不能卡在主生成协程里硬等，也不能把所有失败都糊成一句 `reward = 0`。**自动化评估**把测试运行和打分逻辑拆到独立的 Verifier（代码单测 / 规则校验 / Judge 模型）服务里：给定工作区 diff 或最终回答，异步产出 `reward` 和评测指标，同时明确区分“Agent 答错了”还是“评测工具/沙箱出故障了”。

## 2. 一张最小白板图

```text
rollout 交出产物（diff / 最终回答）
         │
         ▼
┌───────────────────────────────────────────┐
│ 独立 Verifier / Judge 集群（异步不卡主链） │
│   ├─ 单测通过 / 判断正确 ──► reward = 1   │  ──► 计入训练样本 & Eval 指标
│   ├─ 代码失败 / 答案错误 ──► reward = 0   │  ──► 计入负样本（策略确实写错了）
│   └─ 超时 / 容器挂 / Judge 崩 ► infra_err │  ──► 隔离/重试/丢弃，绝不污染梯度
└───────────────────────────────────────────┘
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **三类失败严格分账**：代码测试没过（应学到负反馈）、工具评测超时（边界模糊）、评分器或沙箱自身崩溃（必须丢弃或隔离，混入 `reward=0` 会把好策略往错误方向训歪）。
2. **训练期旁路 / 异步 Eval 调度与版本对齐**：高并发训练时要挑“独立 Eval 集群”“暂停训练同步测”还是“外部 Eval CLI 服务”，还要保证评测记录绑定了发出采样时的准确策略权重版本。
3. **LLM-as-Judge 并发与防作弊（Reward Hacking）**：独立 Judge 集群的限流、批处理与超长输出截断；代码评测环境还要防止 Agent 在执行阶段篡改测试用例或伪造退出码骗分。

## 4. 已知锚点与证据边界

- **本地检索底稿**：[评估 / 复现 / 沙箱检索主稿 §一](../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md)
- **代表框架与 PR 线索**：`miles` [#1740](https://github.com/radixark/miles/pull/1740)（异步评估三模式）· `prime-rl` [#4210](https://github.com/PrimeIntellect-ai/prime-rl/pull/4210) / [#4375](https://github.com/PrimeIntellect-ai/prime-rl/pull/4375) · `skyrl` [#171](https://github.com/skyrl-project/SkyRL/pull/171) / [#2174](https://github.com/skyrl-project/SkyRL/pull/2174) · `slime` [#2161](https://github.com/THUDM/slime/pull/2161)（环境评分协议）· `roll` [#364](https://github.com/alibaba/ROLL/pull/364)（LLM-as-Judge 集群）· `relax` [#633](https://github.com/redai-studio/Relax/pull/633)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
