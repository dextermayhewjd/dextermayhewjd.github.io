# D01-6 · #5 沙箱编排、限流与排障

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-sandbox_orchestration_governance) · [阅读清单 #5](../current-reading-list.md#reading-5)

## 1. 最基本原理（白板层）

单条任务启动一个沙箱很简单，但 RL 训练同时需要几百上千个隔离环境跑代码或 CLI。**沙箱编排与治理**在 RL 框架外接一层专业后端（Harbor / E2B / Daytona / ROCK / EnvWorker 池），统一解决创建限流、后台健康探活和超时清理；更重要的是，**当基础设施或容器自己挂掉时，必须识别并丢弃该样本，防止把环境故障当成模型策略做错了**。

## 2. 一张最小白板图

```text
RL Rollout (并发请求创建/执行)
     │  ── rate limit（控新建速率 & 最大并发，防冷启动打爆后端）
     ▼
外部沙箱编排层（Harbor / E2B / Daytona / ROCK / K8s）
     ├─ 健康探活 & 超时看门狗 ──► 正常产出或任务失败 → 回流训练/评估
     └─ 拉镜像失败 / OOMKilled / RPC 断连 ──► 标为基建故障（丢弃/重试，不计入负样本）
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **基建故障精准剔除**：容器 OOM、镜像拉取超时、沙箱网关 502 等纯基建异常若没有明确错误分类，就会以 `reward = 0` 混进训练批次，导致训练信号失真甚至训崩。
2. **千并发冷启动风暴与僵尸回收**：大批 rollout 同时起箱会挤爆宿主机磁盘/网络；任务被异步 cancel 或超时后，还要用 `asyncio.shield`、租约 TTL 等机制确保远端容器不会漏删泄漏。
3. **跨层 K8s 排障边界**：开源 RL 框架普遍剥离了仓内 K8s/Helm 编排逻辑（交由外部沙箱服务调度）；Trace 一旦卡在工具处，排障必须能从 RL 调用超时一路穿透到沙箱 RPC 与 K8s Pod 调度/OOM 事件。

## 4. 已知锚点与证据边界

- **本地专题与检索底稿**：[评估 / 复现 / 沙箱检索主稿 §三](../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) · [OpenSandbox 阅读入口](../../../repositories/opensandbox/README.md) · [Kubernetes 专题入口](../../../repositories/kubernetes/README.md)
- **代表框架与 PR 线索**：`skyrl` [#1074](https://github.com/skyrl-project/SkyRL/pull/1074)（沙箱创建限流与最大并发）· `miles` [#4150](https://github.com/radixark/miles/pull/4150)（健康监控）/ [#3617](https://github.com/radixark/miles/pull/3617)（丢弃纯基建失败）/ [#2805](https://github.com/radixark/miles/pull/2805) · `slime` [#2161](https://github.com/THUDM/slime/pull/2161) · `roll` [#384](https://github.com/alibaba/ROLL/pull/384) · `areal` [#1231](https://github.com/areal-project/AReaL/pull/1231) · `prime-rl` [#4375](https://github.com/PrimeIntellect-ai/prime-rl/pull/4375) / [#3767](https://github.com/PrimeIntellect-ai/prime-rl/pull/3767)（剥离仓内 K8s 编排）

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
