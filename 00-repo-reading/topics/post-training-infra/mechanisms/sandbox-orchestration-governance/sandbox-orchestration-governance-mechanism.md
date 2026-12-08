# 沙箱编排 · 一份沙箱从申请到删除，每一步谁负责？

[专题导航](README.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/sandbox_orchestration_governance.md) · [检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) · [阅读记录](flow.md) · [阅读清单 #5](../../current-reading-list.md#reading-5)

## 0. 机制简单介绍

RL 训练的一步要跑 64 条 Harbor trial，沙箱后端是 OpenSandbox 的 Kubernetes 部署。跟住其中一条 `trial-17`：它先要排队拿到名额，再申请一份沙箱、等它能用、让 Agent 在里面干活，最后把沙箱删掉。下面每一步都问三件事：**谁发起、凭什么信号、失败后归到哪一类**。

### 先看两件事：一份沙箱经过哪几步，每一层各管什么？

#### 图一 · 一份沙箱的一生（正常路径）

```text
① 拿名额        SkyRL AsyncRateLimiter / Harbor TrialQueue 信号量
② 申请沙箱      Sandbox.create(skip_health_check=True) → 拿到 sandbox_id        ← 仅受理
③ 等就绪        _wait_until_ready：先查是否已进终态，再 is_healthy()，每 2 秒一次
④ 任务健康检查  run_healthcheck()（任务配置了才跑）
⑤ Agent 执行    asyncio.wait_for(run(...), timeout=Agent 超时)
⑥ 收尾删除      _finalize → _stop_agent_environment → sandbox.kill() → DELETE  ← 仅受理
⑦ 真正回收      OpenSandbox 控制器 reconcileDeletion 删 Pod；兜底：expireTime 到期删除
```

图里两处「仅受理」对应第三条不变量：② 拿到 ID 时沙箱还不能用，⑥ 删除请求被接受时 Pod 可能还在。每一步失败会怎样，见 §4 末尾的失败出口表，表里沿用这里的编号。

#### 图二 · 三层各管什么？

```text
              限流                      就绪 / 健康                 超时                          回收
              ────                      ───────────                 ────                          ────
调用方        AsyncRateLimiter          _wait_until_ready           环境启动超时（默认 600s）      _finalize → kill()
（SkyRL /     TrialQueue 信号量         run_healthcheck             Agent 超时 / Verifier 超时     _safe_kill（就绪失败时）
 Harbor）     就绪探测每 2s 一次                                    → ErrorPolicy 归类             TrialQueue / SkyRL 重试

沙箱服务      K8s 读写令牌桶            _wait_for_sandbox_ready     sandbox_create_timeout         delete_sandbox → delete_workload
（OpenSandbox write_qps / read_qps      等 Running 且有 IP           max_sandbox_timeout            创建失败时回滚删除
 Server）     （默认 0 = 不限）

Kubernetes    （本篇不展开）            控制器写回状态              expireTime 到期                reconcileDeletion 删 Pod
（OpenSandbox                                                       → 控制器删除 BatchSandbox      finalizer 等清理完成
 控制器）
```

后文 §1–§4 各展开一列。调用方这一行和 RL 训练直接相关，是本篇主线；沙箱服务和 Kubernetes 两行只在交接处回链已读材料。

---

## 1. 限流 · 64 条 trial 同时到达，谁让它们排队？（图一 ①）

限流有两道闸，位置不同，挡的东西也不同。

**图三 · 从 RL 训练端到 kube-apiserver 的两道闸**

```text
RL 训练端 · SkyRL HarborGenerator._harbor_agent_loop
  async with self._rate_limiter:         第 1 道闸（调用方）
      │  acquire()：先取速率令牌（trajectories_per_second）
      │             再取并发名额（max_concurrency）
      └─ results = await trial.run()     名额一直占到 trial.run() 返回，包括 _finalize 删沙箱
           │
           ▼
Harbor OpenSandboxEnvironment._wait_until_ready
      每 health_check_poll_interval_sec = 2.0 秒探一次      不用 SDK 默认的 200ms，减少控制面请求
           │
           ▼
OpenSandbox Server · K8s 客户端
      write_qps / read_qps 令牌桶                            第 2 道闸（服务端，默认 0 = 不限）
           │                                                 已读：OpenSandbox Topic 02 Step 001
           ▼
kube-apiserver（本篇不展开）
```

按顺序读：

- **看第 1 道闸包住了什么。** SkyRL 把 `trial.run()` 整个放进 `async with self._rate_limiter`。名额从起箱前占到删箱后，所以 `max_concurrency` 限的是「同时存在的沙箱数」，不只是「同时发出的创建请求数」。[SkyRL 调用处](https://github.com/skyrl-project/SkyRL/blob/0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95/skyrl/integration/harbor/harbor_generator.py#L400-L404) · [AsyncRateLimiter.acquire](https://github.com/skyrl-project/SkyRL/blob/0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95/skyrl/train/utils/rate_limiter.py#L136-L148)
- **看 Harbor 自己跑批时的闸。** `TrialQueue._run_trial` 用 `async with self._semaphore` 包住 `_execute_trial_with_retries`，并发上限是 `n_concurrent_trials`（默认 4）。重试和两次重试之间的退避等待都在这个块里，所以重试期间名额不释放。[TrialQueue](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/queue.py#L194-L242) · [n_concurrent_trials](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/models/job/config.py#L421-L428)
- **看探测频率也是限流。** Harbor 在注释里写明：不用 SDK 自带的 200ms 健康轮询，因为经过 server proxy 时高并发会压垮控制面并放大 429。[_wait_until_ready 注释](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/opensandbox.py#L453-L462)
- **看第 2 道闸。** OpenSandbox Server 的 K8s 客户端在 `write_qps > 0` 时先取写令牌再提交对象。这是服务端保护 kube-apiserver 的闸，与 RL 训练端的名额无关。[client.py 令牌桶](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/client.py#L60-L70) · [已读：Step 001 · Server 提交 BatchSandbox](../../../../repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md)

---

## 2. 就绪与健康 · 拿到 `sandbox_id` 之后，凭什么说它能用了？（图一 ②–④）

「就绪」有三层，信号各不相同：

| 层 | 谁判断 | 信号 | 失败时 |
| :--- | :--- | :--- | :--- |
| 工作负载已运行 | OpenSandbox Server `_wait_for_sandbox_ready` | BatchSandbox 状态为 Running 且有 IP | Server 回滚删除工作负载，返回错误 |
| 执行端可访问 | Harbor `_wait_until_ready` | `sandbox.is_healthy()`（到达 `execd`） | 见下图 |
| 任务环境可用 | Harbor `run_healthcheck` | 任务配置的检查命令返回 0 | `HealthcheckError` → `SANDBOX_FAILED` |

Harbor 用 `skip_health_check=True` 创建，先拿到 ID 写进日志，再跑自己的就绪等待。这样卡住的沙箱也能在日志里查到 ID。

**图四 · `OpenSandboxEnvironment._create_sandbox` 的就绪等待**

```text
@retry（最多 3 次，只重试 SDK 的瞬态异常：SandboxApiException、PoolEmptyException 等）
_create_sandbox(sdk)
├─ Sandbox.create(..., skip_health_check=True,
│                 timeout=sandbox_timeout_sec,       # 默认 24h → 服务端 expireTime
│                 ready_timeout=ready_timeout_sec)   # 默认 24h
├─ 记录 sandbox_id
└─ _wait_until_ready(sandbox)                        # 循环
     ├─ _terminal_provisioning_failure()             # get_info() 状态为 Failed / Terminated ?
     │     └─ 是 → raise RuntimeError(真实原因，如镜像拉取失败)       快速失败
     ├─ is_healthy()                                 # 探测出错按「还没好」处理，继续等
     ├─ 健康 → return
     ├─ 超过 ready_timeout_sec → raise TimeoutError
     └─ sleep(2.0)
   以上任何异常（含取消）→ _safe_kill(sandbox) 后再抛出
```

按顺序读：

- **看为什么探测出错不往外抛。** `_create_sandbox` 带 `@retry`。如果一次探测异常被当成瞬态 SDK 错误抛出去，重试会再创建一份沙箱，前一份就成了孤儿，要等服务端超时（默认 24 小时）才被删。所以探测异常只记为「还没好」。[就绪等待](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/opensandbox.py#L453-L502)
- **看为什么要 `_safe_kill`。** 就绪失败时，`start()` 还没把沙箱赋给 `self._sandbox`，之后 `stop()` 看到的是 `None`，什么也不删。所以 `_create_sandbox` 必须在抛出前自己删掉它。[_create_sandbox 与 _safe_kill](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/opensandbox.py#L378-L451)
- **看任务健康检查。** `Trial._prepare` 在环境启动后调用 `run_healthcheck()`。启动期内的失败不计数，之后连续失败达到 `retries` 次抛 `HealthcheckError`，归 `SANDBOX_FAILED`。[_prepare](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L641-L658) · [run_healthcheck](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/base.py#L1560-L1612)

---

## 3. 超时 · 几层超时套在一起，哪一层先响，算谁的错？（图一 ②–⑤）

**图五 · `trial-17` 里嵌套的超时**

```text
沙箱寿命 sandbox_timeout_sec（默认 24h）→ 服务端 expireTime，到期由控制器删除        最外层兜底
└─ Trial
   ├─ 环境启动 asyncio.wait_for(start(), environment_build_timeout)  默认 build_timeout_sec = 600s × 倍率
   │    └─ _wait_until_ready 的 ready_timeout_sec（默认 24h，实际先被外层 600s 截断）
   ├─ Agent 执行 asyncio.wait_for(run(...), Agent 超时)
   │    └─ 单条命令 exec(timeout_sec=...)  交给 SDK 的命令选项
   └─ Verifier asyncio.wait_for(verify(), Verifier 超时)
```

| 哪层先响 | 抛出的异常 | `ErrorPolicy` 归类 | 是否重跑 | 分数是否有效 |
| :--- | :--- | :--- | :---: | :---: |
| 环境启动超过 600s | `EnvironmentStartTimeoutError` | `SANDBOX_FAILED` | 是 | 否 |
| 沙箱进入 Failed（如镜像拉取失败） | `RuntimeError`（快速失败） | 不在表内 → `UNCLASSIFIED` | 是 | 否 |
| 任务健康检查连续失败 | `HealthcheckError` | `SANDBOX_FAILED` | 是 | 否 |
| Agent 用完时间 | `AgentTimeoutError` | `AGENT_EXHAUSTED_BUDGET` | 否 | **是**（能力边界） |
| Verifier 超时 | `VerifierTimeoutError` | `VERIFIER_FAILED` | 否 | 否 |
| 整个 trial 被取消 | `CancelledError` | `CANCELLED` | 否 | 否 |

- **看外层超时怎样截断内层。** `ready_timeout_sec` 默认 24 小时，但 `_start_agent_environment` 用 `asyncio.wait_for` 包住 `start()`，600 秒到期时取消里面的就绪等待。取消落到 `_wait_until_ready` 的异常分支，先 `_safe_kill`，再由外层改抛 `EnvironmentStartTimeoutError`。[_start_agent_environment](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1853-L1864) · [build_timeout_sec 默认值](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/models/task/config.py#L436)
- **看「Agent 超时」和「沙箱超时」为什么分开。** 前者是 Agent 在预算内没做完，分数仍是有效测量；后者是基建没准备好，分数无效、可以重跑。这就是第一条不变量落在代码里的样子。[Agent 超时](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L769-L780) · [ErrorPolicy](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/models/trial/error_policy.py#L39-L130)
- **看 RL 训练端怎样用这些结果。** SkyRL 的 `HarborGenerator` 自己再判一次：没有评分结果就换一个新 Trial 重来（每条轨迹最多尝试 2 次），仍失败则 loss mask 置 `[0]`，不进梯度；`AgentTimeoutError` 不重试，也置 loss mask。这与 Harbor 把 Agent 超时视为有效分不同，说明「超时算谁的」最终由接入的框架决定。[SkyRL 重试与 loss mask](https://github.com/skyrl-project/SkyRL/blob/0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95/skyrl/integration/harbor/harbor_generator.py#L380-L462)

> **尚未核对：** Agent 超时取消的是本地协程。远端 `execd` 里正在跑的命令是否随之停止，本篇没有核对；Harbor 在 `_finalize` 删除整份沙箱，命令随沙箱一起结束。

---

## 4. 回收 · 删除请求发出之后，沙箱什么时候真的没了？（图一 ⑥–⑦）

**图六 · 正常收尾时的回收接力**

```text
Harbor · Trial.run()                    OpenSandbox Server                  OpenSandbox 控制器
───────────────────                     ──────────────────                  ──────────────────
finally: _finalize()
 └─ _stop_agent_environment()
     │  已停过则直接返回（幂等）
     └─ asyncio.shield(stop(delete=True))
          └─ sandbox.kill() ──────────► delete_sandbox(id)
             sandbox.close()             └─ delete_workload()
                                             提交 BatchSandbox 删除后立即返回 ──► reconcileDeletion()
             ◄──────── 204 ──────────────                                         ├─ 清理任务
                                                                                  ├─ 直连 Pod：逐个删除，3 秒后再查
                                                                                  └─ Pod 都没了 → 移除 finalizer
```

按顺序读：

- **看 `asyncio.shield`。** trial 被取消时，`Trial.run()` 的 `finally` 仍会走 `_finalize`。删除被 `shield` 包住，外面的取消不会打断它；`_is_agent_environment_stopped` 保证只删一次。删除失败时只记录异常，不再抛出。[run](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L601-L667) · [_stop_agent_environment](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L2039-L2060) · [stop](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/opensandbox.py#L557-L568)
- **看 `204` 确认了什么。** `delete_workload` 的文档写明：删除请求在 Kubernetes 里异步执行，方法返回不代表沙箱里的运行已经终止，之后的 404 也只是「受理层面」的结果。真正删 Pod 的是控制器的 `reconcileDeletion`。[delete_workload](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/batchsandbox_provider.py#L928-L949) · [reconcileDeletion](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_deletion.go#L32-L77) · [已读：Topic 01 Step 003 · destroy()](../../../../repositories/opensandbox/topics/01-sandbox-core/steps/step-003-destroy-sandbox/README.md)

**兜底：调用方没删成时，谁来删？**

| 漏删的情形 | 兜底者 | 依据 |
| :--- | :--- | :--- |
| 就绪失败或取消时 `self._sandbox` 还是 `None` | Harbor `_safe_kill` | [_create_sandbox](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/opensandbox.py#L423-L451) |
| Server 自己等就绪失败 | Server 回滚删除工作负载 | [create_sandbox 回滚](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/kubernetes_service.py#L1238-L1300) |
| 独立 Verifier 沙箱 | `finally` 里 `shield(env.stop(...))` | [separate verifier env](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1112-L1135) |
| `kill()` 本身失败，或调用方进程崩溃 | 控制器在 `expireTime` 到期后删除 BatchSandbox（Harbor 默认寿命 24 小时） | [expireTime 计算](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/create_helpers.py#L73-L75) · [控制器到期删除](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_controller.go#L138-L154) |

最后一行说明：兜底存在，但默认要等 24 小时。高并发下大量漏删的沙箱会在这段时间里占着资源。

**失败出口：按图一的步骤编号**

| 步骤 | 出口 | 异常 → 归类 | 样本去哪 | 沙箱由谁删 |
| :--- | :--- | :--- | :--- | :--- |
| ① | 名额用完 | 不报错，排队等待 | — | 尚未创建 |
| ② | 创建时 SDK 瞬态错误 | `@retry` 最多 3 次 | 重试成功则继续 | 未拿到 ID 时无需删 |
| ③ | 沙箱进入 Failed | `RuntimeError` → `UNCLASSIFIED` | 分数无效，可重跑 | `_safe_kill` |
| ③ | 超过环境启动超时 | `EnvironmentStartTimeoutError` → `SANDBOX_FAILED` | 分数无效，可重跑 | `_safe_kill` |
| ④ | 任务健康检查失败 | `HealthcheckError` → `SANDBOX_FAILED` | 分数无效，可重跑 | `_finalize` |
| ⑤ | Agent 超时 | `AgentTimeoutError` → `AGENT_EXHAUSTED_BUDGET` | Harbor：有效分；SkyRL：loss mask `[0]` | `_finalize` |
| 任意步 | trial 被取消 | `CancelledError` → `CANCELLED` | 分数无效 | `_finalize`（`shield`） |
| ⑥ | `kill()` 失败 | 记录异常，不再抛出 | 取决于此前是否已有异常 | 控制器到期删除 |

「分数无效，可重跑」对应 Harbor 的 `ErrorPolicy`。`TrialQueue` 默认 `max_retries = 0`，是否真的重跑取决于配置；SkyRL 另有自己的重试与 loss mask 规则，见 §3。[RetryConfig](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/models/job/config.py#L292-L324)

---

## 5. 代码核对清单（二次对照用）<a id="code-check"></a>

§0–§4 已经讲完机制。本节用来在拿到真实日志或 PR 时做代码级对照。固定版本：Harbor `fdba28fc`、OpenSandbox `c86fd198`、SkyRL `0c1a0f02`。

| 白板错觉 | 你需要记住的一句话 | 遇到时去哪查 |
| :--- | :--- | :--- |
| 拿到 `sandbox_id` 就能用了 | ID 只说明创建被受理，还要等状态、执行端和任务健康检查三层都通过 | Harbor `_wait_until_ready`、`run_healthcheck`；Server `_wait_for_sandbox_ready` |
| 删除返回 `204` 就删完了 | `204` 只说明删除被受理，Pod 由控制器 `reconcileDeletion` 异步删除 | `delete_workload` 文档、`reconcileDeletion` |
| 限流就是限制创建请求的速率 | 调用方的名额包住整次 trial，限的是同时存在的沙箱数；服务端令牌桶保护的是 kube-apiserver | SkyRL `async with self._rate_limiter`、Harbor `TrialQueue._run_trial`、Server `write_qps` |
| 超时了就是 Agent 做错了 | Agent 超时是有效测量；环境启动超时、健康检查失败是基建故障，分数无效 | `ErrorPolicy`；`EnvironmentStartTimeoutError`、`AgentTimeoutError` |
| 探测失败就该立刻重试创建 | 带重试的创建里，探测异常若往外抛会再起一份沙箱、丢下前一份 | `_wait_until_ready` 里 `is_healthy()` 的异常分支、`@retry` |
| 有超时兜底，漏删也没关系 | 兜底要等 `expireTime`，Harbor 默认 24 小时，期间一直占资源 | `sandbox_timeout_sec`、控制器 `expireTime` 分支 |

### 上下游衔接（接回 `#1`、`#14`、`#13`、`#12`）

| 机制交接 | 交付给谁 / 从谁取数 | 下一步该去哪里查？ |
| :--- | :--- | :--- |
| **`#1 Harness` → `#5 沙箱`** | Harness 通过 `Environment.start / exec / stop` 使用沙箱；本篇展开这三个调用背后的限流、就绪、超时与回收 | [Agent Harness 机制主文](../agent-sandbox-harness/agent-sandbox-harness-mechanism.md) |
| **`#5 沙箱` → `#14 评估`** | 沙箱故障以 `SANDBOX_FAILED` 等异常进入 `TrialResult`，由 `reward_valid` 判为无效分 | [自动化评估机制主文](../automated-eval-and-judge/automated-eval-and-judge-mechanism.md) |
| **`#5 沙箱` → `#13 Trace`** | 漏删、卡住的沙箱靠 `sandbox_id` 日志与运行期健康看板（Miles #4150）回查 | [阅读清单 #13](../../current-reading-list.md#reading-13) |
| **`#5 沙箱` → `#12 Straggler`** | 起箱慢、排队久时，判断慢在限流排队、镜像拉取还是节点 | [阅读清单 #12](../../current-reading-list.md#reading-12) |

<details>
<summary>展开看源码文件与行号速查表、留白子方向的 PR 线索</summary>

| 仓库（固定提交） | 关键入口 | 源码文件与行号 |
| :--- | :--- | :--- |
| **Harbor** `fdba28fc` | `TrialQueue._execute_trial_with_retries` / `_run_trial` | [queue.py:194-242](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/queue.py#L194-L242) |
| **Harbor** `fdba28fc` | `Trial.run` / `_prepare` / `_finalize` | [trial.py:601-667](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L601-L667) |
| **Harbor** `fdba28fc` | `_start_agent_environment` / `_stop_agent_environment` | [trial.py:1853-1864](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1853-L1864) · [trial.py:2039-2060](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L2039-L2060) |
| **Harbor** `fdba28fc` | `OpenSandboxEnvironment._create_sandbox` / `_wait_until_ready` / `stop` | [opensandbox.py:35-49](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/opensandbox.py#L35-L49) · [opensandbox.py:378-568](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/opensandbox.py#L378-L568) |
| **Harbor** `fdba28fc` | `ErrorPolicy` | [error_policy.py:14-138](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/models/trial/error_policy.py#L14-L138) |
| **OpenSandbox** `c86fd198` | K8s 客户端令牌桶 | [client.py:60-70](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/client.py#L60-L70) · [rate_limiter.py](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/rate_limiter.py#L21-L70) |
| **OpenSandbox** `c86fd198` | `create_sandbox` / `delete_sandbox` | [kubernetes_service.py:1083-1300](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/kubernetes_service.py#L1083-L1300) · [kubernetes_service.py:1413-1437](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/kubernetes_service.py#L1413-L1437) |
| **OpenSandbox** `c86fd198` | 控制器到期删除 / `reconcileDeletion` | [batchsandbox_controller.go:138-154](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_controller.go#L138-L154) · [batchsandbox_deletion.go:32-85](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_deletion.go#L32-L85) |
| **SkyRL** `0c1a0f02` | `AsyncRateLimiter` / `HarborGenerator._harbor_agent_loop` | [rate_limiter.py:82-178](https://github.com/skyrl-project/SkyRL/blob/0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95/skyrl/train/utils/rate_limiter.py#L82-L178) · [harbor_generator.py:360-470](https://github.com/skyrl-project/SkyRL/blob/0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95/skyrl/integration/harbor/harbor_generator.py#L360-L470) |

留白子方向的 PR 线索（全量聚类见 [PR 锚点页](../../snapshots/2026-12-04/anchors/sandbox_orchestration_governance.md)）：

- **云/独立沙箱后端抽象（地基）**：`miles` [#2805](https://github.com/radixark/miles/pull/2805) · `skyrl` [#923](https://github.com/skyrl-project/SkyRL/pull/923) · `areal` [#1231](https://github.com/areal-project/AReaL/pull/1231) · `roll` [#384](https://github.com/alibaba/ROLL/pull/384)
- **运行期健康看板（归 #13）**：`miles` [#4150](https://github.com/radixark/miles/pull/4150)，合入晚于 `cf91d625b3`，本篇未按固定提交核对
- **基建失败显式丢弃（分类见 #14）**：`miles` [#3617](https://github.com/radixark/miles/pull/3617) [OPEN] · `slime` [#405](https://github.com/THUDM/slime/pull/405) · `nemo-rl` [#4500](https://github.com/NVIDIA-NeMo/RL/pull/4500)
- **Kubernetes 编排剥离（外溢）**：`prime-rl` [#3767](https://github.com/PrimeIntellect-ai/prime-rl/pull/3767) · `prime-rl` [#4916](https://github.com/PrimeIntellect-ai/prime-rl/pull/4916) [OPEN] · `miles` [#4906](https://github.com/radixark/miles/pull/4906) [OPEN]

</details>

**证据边界。** 本篇源码摘录、默认值、行号与机制说明依据本地固定提交 Harbor `v0.25.0`（`fdba28fc411e47e8765420a1a063b4918fce3def`）、OpenSandbox `c86fd198fe45474bfc6394da10b033396e33b3d1` 与 SkyRL 本机 HEAD `0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95` 的静态源码核查。Harbor H01–H05 阅读记录使用的是另一提交 `500af913`，两边行号不能混用。SkyRL 集成的 Harbor 版本未核对是否为 `v0.25.0`。Agent 超时后远端命令是否停止、`RuntimeError` 在实际运行中的归类、`expireTime` 兜底的实际时延均未上机验证。PR 线索中未列入上表的框架只作索引，未展开源码核查。
