# 沙箱编排 · 一份沙箱从申请到删除，每一步谁负责？

[专题导航](README.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/sandbox_orchestration_governance.md) · [检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md) · [阅读记录](flow.md) · [阅读清单 #5](../../current-reading-list.md#reading-5)

> **🧠 脑内常驻口袋卡（只记下面 3 条红线 + 4 行故障地图，其余默认值、函数名与行号用时查下文）**
>
> **3 条红线**：
> 1. **受理 ≠ 完成**：拿到 `sandbox_id` 不代表 `execd` 和任务环境可用；发删拿到 `204` 不代表 Pod 已销毁。
> 2. **所有权分界 + 崩盘兜底**：句柄入账前失败由内层当场删（Server 回滚 / `_safe_kill`）；入账后由外层 `finally + shield` 删；调用方进程崩溃由 K8s 控制器按 TTL（`expireTime`）强删。
> 3. **基建失败 ≠ 模型答错**：起箱超时、探活/自检失败、Verifier 超时均为基建错（无效分、屏蔽梯度），绝不能当 `reward = 0` 混进训练；单条 `exec` 超时返给 Agent 继续，Agent 总超时才算能力边界。
>
> | 线上出什么事 | 脑子里立刻指向哪 | 细节翻哪 |
> | :--- | :--- | :---: |
> | 起箱报 `429` 或打爆 K8s | 查三道闸（单实验并发信号量 / 轮询降频 / 共享 Server 写桶）；`exec` 走数据面不碰 K8s | `§1` |
> | 集群冒出一堆孤儿容器 | 查两点：探活异常是否冒泡触发重试多起箱；句柄入账前后谁删漏了；看 TTL 兜底 | `§2 / §4` |
> | 训练 reward 莫名暴跌 | 查超时归类：是否把起箱 / Verifier 基建超时误算成 `reward = 0` | `§3` |
> | 取消任务后箱子没删掉 | 查外层 `finally` 删箱是否包了 `asyncio.shield` 防二次取消 | `§4` |
>
> *明确不用背*：`60s / 600s / 24h / 2.0s` 具体默认值、`@retry(3)` 次数、`opensandbox.py` 函数名与行号。

## 0. 机制简单介绍

RL 训练的一步要跑 64 条 Harbor trial，沙箱后端是 OpenSandbox 的 Kubernetes 部署。跟住其中一条 `trial-17`：排队拿名额 → 申请并等就绪 → 让 Agent 干活并评分 → 删掉沙箱。每一步都盯住三件事：**谁发起、凭什么信号、失败后归到哪一类**。

### 图一 · 一份沙箱的一生（正常路径四泳道）

> **先抓骨架**：第一遍先只看中间四条竖线——**[2]、[6] 走左三道**是控制面建删，**[3]、[4]、[5] 穿到最右一道**是数据面进容器干活；右边 `| 注释` 随用随查。  
> **图例**：时间向下；实线 `--->` 为跨进程请求，点线 `...>` 为控制器异步驱动或状态写回，`*` 为泳道内动作；步骤 `[1]–[7]` 与后文 `①–⑦` 一一对应。

```text
 SkyRL/Harbor      OpenSandbox Server            K8s 控制器             容器(execd) | 注释
[1]  * acquire()            |                         |                      |      | [§1] 拿并发名额，占到 [6] 删完才放

[2]  |- Sandbox.create() -->|                         |                      |      | [§2] skip_health_check=True，进 600s 超时
     |                      |--- create_workload ---->|                      |      | 建 BatchSandbox，写 24h expireTime
     |                      |                         |... 拉镜像起 Pod ....>|      | 控制器起 Pod，启动容器与 execd
     |                      |<..... Running + IP .....|                      |      | 控制器将状态与 Pod IP 写回对象
     |                      * _wait_for_sandbox_ready |                      |      | 确认 Running+IP；失败原地回滚删除
     |<---- sandbox_id -----|                         |                      |      | 仅受理：记日志，execd 与任务未验

[3]  |---- get_info() ----->|                         |                      |      | [§2] 先查终态，Failed/Terminated 快败
     |------------------------- is_healthy() 每2s -------------------------->|      | 探 execd（默认直连，可配 Server 代理）
     |<--------------------------- healthy = True ---------------------------|      | 探活通过，600s 启动超时结束
[4]  |------------------------- run_healthcheck() -------------------------->|      | [§2] 任务自检，失败归 SANDBOX_FAILED
     |<------------------------------- exit 0 -------------------------------|      | 任务环境确认可用

[5]  |--------------------------- exec / upload ---------------------------->|      | [§3] 数据面：Agent 执行与 Verifier 评分
     |<------------------------- result / download --------------------------|      | Agent 超时有效；基建错不伪装 0 分

[6]  |-- sandbox.kill() --->|                         |                      |      | [§4] finally + shield 发删，防取消打断
     |                      |--- delete_workload ---->|                      |      | 置删除标记，不等 Pod 删完即返回
     |<-------- 204 --------|                         |                      |      | 仅受理：Pod 可能仍在；释放并发名额
[7]  |                      |                         |. reconcileDeletion .>|      | [§4] 异步删 Pod；漏删靠 24h 到期兜底
```

**读图抓住两组要点**：

- **三条硬不变量（对齐专题导航）**：
  1. **受理 ≠ 完成**：`[2]` 拿到 `sandbox_id` 时 `execd` 未验，`[6]` 收到 `204` 时 Pod 可能仍在；
  2. **基建故障 ≠ `reward = 0`**：`[2]–[4]` 沙箱故障与 Verifier 超时是基建错（分数无效），`[5]` Agent 超时是能力边界；
  3. **必有回收责任人**：正常与取消走 `[6]` `_finalize`，就绪失败走 `_safe_kill`，调用方崩溃还有 `[7]` 控制器兜底。
- **两条跨步骤范围**：
  - **并发名额**：`[1]` 拿到，一直占到 `[6]` 发完删除才释放；
  - **兜底寿命（`expireTime`，默认 24h）**：`[2]` 建对象时写入，覆盖到 `[7]`（不依赖调用方是否走到 `[6]`）。

后文按编号逐段放大：**§1 限流**放大 `①`，**§2 就绪与健康**放大 `②–④`，**§3 超时归类**放大 `②–⑤`，**§4 回收**放大 `⑥–⑦`；每一步失败、重试与漏删的去向，见 §4 末尾的**失败出口表**。

---

## 1. 限流 · 64 条 trial 同时到达，谁让它们排队？（图一 ①）

限流分成三处，位置不同，**保护的对象也不同**，上一层替代不了下一层：

| 闸的位置 | 保护谁 | 为什么不能只靠上一层 |
| :--- | :--- | :--- |
| **第 1 道闸（调用方）** | 本次实验的并发配额（同时活多少箱、每秒起多少箱） | 只知道自己这 1 个实验，不知道集群里其他训练/评测任务也在起箱 |
| **中间降频（Harbor 2.0s 轮询）** | 控制面与代理（防等就绪时轮询打爆） | SDK 默认 200ms 问一次；100 个箱子同时等就绪就是 500 QPS，改 2.0s 降 10 倍 |
| **第 2 道闸（Server 读写令牌桶）** | 底层 `kube-apiserver` / etcd | Server 是多实验共享总入口；`create`/`delete` 过写桶，缓存未命中 `get` 过读桶（默认 `0` = 不限） |

**图二 · 从调用方限流到 `kube-apiserver` 的各层闸门**

```text
  调用方限流            Harbor Env           Server(K8sClient)            apiserver  | 注释
[1]  * _acquire_rate_token   |                       |                        |      | 闸1a(仅SkyRL): Lock+sleep 限启动速率，不需释放
     * semaphore.acquire()   |                       |                        |      | 闸1b(SkyRL/TrialQueue): Semaphore 限并发箱数
     |. await trial.run() ..>|                       |                        |      | 拿到准入后才进 trial（TrialQueue 含重试退避）

[2]  |                       |-- Sandbox.create() -->|                        |      | 发出建箱请求
     |                       |                       * _write_limiter.acquire |      | 闸2写: write_qps>0 时 threading+sleep
     |                       |                       |- create BatchSandbox ->|      | 保护 apiserver/etcd 不被多实验写爆

[3]  |                       |- get_info() 每2.0s -->|                        |      | 降频轮询(弃 SDK 200ms)，防压垮控制面
     |                       |                       * _read_limiter.acquire  |      | 闸2读: informer 缓存未命中且 read_qps>0 时限速
     |                       |                       |-- get BatchSandbox --->|      | 读状态判终态（[2] 等 Running 未命中也走此闸）

[6]  |                       |--- sandbox.kill() --->|                        |      | 收尾发删（delete_custom_object 同样过闸2写）
     |<.. trial.run() 返回 ..|                       |                        |      | 退出 async with 块
     * semaphore.release()   |                       |                        |      | 名额占用从 [1] 到这里，此刻才放行下一条
```

> **`[4]–[5]` 为何不在图里**：任务自检（`[4]`）与 Agent / Verifier 执行（`[5]`）走容器 `execd` 数据面，不读写 K8s 对象、不消耗 `apiserver` 额度（若配 `use_server_proxy=True`，仅经 Server 代理转发）。

按图二编号补三处图里画不出的细节：

- **`[1]→[6]` 名额包住整次生命周期（而不只是起箱瞬间）。** SkyRL 用 `async with self._rate_limiter` 包住整次 `trial.run()`（速率令牌消耗后按时间补、无需释放，`__aexit__` 才释并发名额）；Harbor 独立跑批用 `TrialQueue` 的 `asyncio.Semaphore`（默认 `n_concurrent_trials = 4`，无速率令牌），连重试与退避等待也不释放名额。两者限的都是「同时存活的沙箱数」。[SkyRL 调用处](https://github.com/skyrl-project/SkyRL/blob/0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95/skyrl/integration/harbor/harbor_generator.py#L400-L404) · [AsyncRateLimiter](https://github.com/skyrl-project/SkyRL/blob/0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95/skyrl/train/utils/rate_limiter.py#L61-L165) · [TrialQueue](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/queue.py#L194-L242) · [n_concurrent_trials](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/models/job/config.py#L421-L428)
- **`[3]` 轮询从 200ms 降到 2.0s 的真实诱因。** Harbor 注释写明：走 `server proxy` 高并发探活会压垮控制面并放大 `429`，故放弃 SDK 默认 200ms。[_wait_until_ready 注释](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/opensandbox.py#L453-L462)
- **`[2][3][6]` Server 令牌桶默认关闭（`0` = 不限）。** 开启后在同步 K8s 客户端线程里用 `threading.Lock` + `time.sleep` 兜底（建/删过写桶，informer 缓存未命中读过读桶），保护 `kube-apiserver`，与调用方 `asyncio` 限流完全解耦。[client.py 令牌桶](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/client.py#L60-L70) · [读写删调用点](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/client.py#L191-L248) · [已读：Step 001 · Server 提交 BatchSandbox](../../../../repositories/opensandbox/topics/02-kubernetes-backend/steps/step-001-create-batchsandbox/README.md)

---

## 2. 就绪与健康 · 拿到 `sandbox_id` 之后，凭什么说它能用了？（图一 ②–④）

拿到 `sandbox_id` 不代表就能干活——要依次过三关：**`[2]` 申请（Pod 起好有 IP） → `[3]` 探活（`execd` 能收命令） → `[4]` 自检（容器内任务环境可用）**。将 `Harbor` 拆为 `Harbor Trial` 与 `OpenSandboxEnv` 两道泳道后，每一关先走完正常闭环，紧接 `+-若错` 波浪线看报错与删箱函数调用链，中间以 `[*分界]` 标出句柄入账与删箱权移交点。

**图三 · 三关就绪、句柄入账分界与报错删箱调用链（图一 `[2]–[4]`，5 泳道）**

> 图例：`--->` 正常跨进程请求，`...>` 正常进程内/异步，`~~~>` **报错与删箱调用链**；竖线上 `*` **句柄入账分界**、`!` **出事层**、`X` **第一删箱层**、`@` **K8s 24h 兜底**。

```text
   Harbor Trial        OpenSandboxEnv             Server                K8s控制器       容器(execd)      | 注释
[2]申请 |. wait_for(start) ..>|                      |                      |                |           | Trial._prepare 启环境，外层套 600s 超时
        |                     |- create(skip=True) ->|                      |                |           | _create_sandbox 调 SDK(@retry x3)
        |                     |                      |- create_workload() ->|                |           | 建 BatchSandbox，写 24h expireTime
        |                     |                      |                      |. 拉镜像起Pod .>|           | 控制器起 Pod 与容器 execd
        |                     |                      |<.. Running+Pod IP ...|                |           | 写回状态，_wait_for_sandbox_ready 确认
        |                     |<-- sandbox_id+端点 --|                      |                |           | 仅受理：记 ID 日志并拿 execd 端点，进 [3]
 +-若错 |                     |                      |                      ! Pod失败/超时   |           | [错] 出事层: K8s/Pod 或 Server 超时
   回滚 |                     |                      X~ delete_workload() ~>@                |           | [错] 第一删箱 [Server] 回滚（败则@24h）
   抛错 |                     |<~~ raise SDK 异常 ~~~|                      |                |           | [错] 仅瞬态 SDK 错 @retry(x3)，其余上抛

[3]探活 |                     |---- get_info() ----->|                      |                |           | 默认路径循环①：先查终态(Failed快败)
        |                     |--------------------- is_healthy() 每2s --------------------->|           | 循环②：用 Server 给的端点直连探 execd(吞错)
        |                     |<---------------------- healthy = True -----------------------|           | 探活通过，退出 _wait_until_ready
 +-若错 |                     |                      |                      |                ! execd卡住 | [错] 出事层: execd 无响应 / 进 Failed
   触发 !~~ Timeout/Cancel ~~>|                      |                      |                |           | [错] Trial 600s 取消，或 get_info 快败
   自删 |                     X~ _safe_kill->kill ~~>|                      |                |           | [错] 第一删箱 [Env]：_sandbox 仍 None
   落底 |                     |                      |~ delete_workload() ~>@                |           | [错] Server 置删标；失败靠 K8s @24h

[*分界] |                     * self._sandbox=sb     |                      |                |           | 句柄入账！此后删箱权正式移交 Trial
        |                     |----------------- create_dirs/chmod/upload ------------------>|           | 初始化目录与环境文件(仍在600s内，败归Trial删)
        |<... start() 返回 ...|                      |                      |                |           | 600s 环境启动超时到此结束，回 Trial._prepare

[4]自检 |. run_healthcheck ..>|                      |                      |                |           | 任务配置了健康检查才执行
        |                     |---------------------- exec(自检命令) ----------------------->|           | 容器内跑任务自检脚本
        |                     |<-------------------------- exit 0 ---------------------------|           | 环境就绪，交回 Trial 进图一 [5] Agent
 +-若错 |                     |                      |                      |                ! 连续非0   | [错] 出事层: 容器任务环境（达 retries）
   上抛 |                     |<~~~~~~~~~~~~~~~~~~~~~ HealthcheckError ~~~~~~~~~~~~~~~~~~~~~~|           | [错] run_healthcheck 连续非 0 后抛错
   归类 |<~~ SANDBOX_FAILED ~~|                      |                      |                |           | [错] Trial 归类基建错(分数无效)进finally
   收尾 X~ _finalize->stop ~~>|                      |                      |                |           | [错] 第一删箱 [Trial]：shield 调 stop()
   发删 |                     |~~ sandbox.kill() ~~~>|                      |                |           | [错] Env 读 self._sandbox 发删
   落底 |                     |                      |~ delete_workload() ~>@                |           | [错] Server 置删标；失败靠 K8s @24h
```

> **注意**：`[2]` 返回的是 `sandbox_id`（逻辑沙箱 ID），不是 Pod 名；可用句柄要到 `[*分界]` 才写入 `self._sandbox`。

按图三编号补三处源码细节：

- **`[2]` 为何 `skip_health_check=True` 且区分瞬态重试。** `create()` 过了 Server 侧 `_wait_for_sandbox_ready`（Running 且有 IP）就先返回 `sandbox_id`（SDK 同时取好 `execd` 端点）记日志，避免卡在 `[3]` 时无 ID 可查；`[2]` 失败由 Server 原地回滚删除，抛回后仅瞬态 SDK 异常触发 `@retry(最多 3 次)`。[_create_sandbox](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/opensandbox.py#L378-L435) · [SDK _launch 端点注入](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/sdks/sandbox/python/src/opensandbox/sandbox.py#L750-L790) · [Server 创建回滚](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/kubernetes_service.py#L1163-L1300)
- **`[3]` 与 `[*分界]` 为何吞探测异常、分界前后删箱人不同。** Harbor 默认 `_skip_health_check=False` 进入 `_wait_until_ready`（查终态 → 用 Server 所给端点直连 `is_healthy()` 探 `execd`，可配 `use_server_proxy=True` 走代理 → 判超时 → `sleep(2.0)`）；探测异常必须吞掉当「还没好」，防止冒泡触发 `@retry` 再起新箱造孤儿。`[*分界]` 前 `self._sandbox` 仍是 `None`，异常必须由 `_create_sandbox` 调 `_safe_kill` 自删；过 `[*分界]` 入账后，`start()` 还会建目录、`chmod 777` 并上传任务环境目录（仍在 600s 超时内），此后任何失败均由 `Trial._finalize -> stop()` 删箱。[start 与 _safe_kill](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/opensandbox.py#L421-L568)
- **`[4]` 任务健康检查归类。** `Trial._prepare` 在 `start()` 返回后调用 `run_healthcheck()`；启动期内的失败不计数，之后连续失败达到 `retries` 次抛 `HealthcheckError`，归 `SANDBOX_FAILED`，走 `_finalize` 删箱。[_prepare](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L641-L658) · [run_healthcheck](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/base.py#L1560-L1612)

---

## 3. 超时 · 几层超时套在一起，哪一层先响，算谁的错？（图一 ②–⑤）

沿用与前两节一致的 5 泳道，最左加一道 `SkyRL` 看 RL 训练端的二次裁决。竖线上的 `!` 标出**哪一层的计时器先响**，箭头标出它截断了谁、往左传回什么结果。

**图四 · 嵌套超时的触发层、截断方向与双端归类（5 泳道）**

> 图例：`!` 为计时器触发点，`~~~>` 为超时取消/异常传播，`...>` 为向调用方交回结果或状态。

```text
      SkyRL         Harbor Trial            Env / SDK             Server           K8s/execd            | 谁先响 & 算谁的错
[2]    |                  |                     |<~ 60s create超时 ~~!                 |                | Server(60s) 先于600s响：回滚删CR，Env @retry(x3)
[2-3]  |                  !~~ 600s 取消start ~~>|                    |                 |                | 截断内层24h ready_timeout -> SANDBOX_FAILED
       |<.. 无评分结果 ...|                     |                    |                 |                | SkyRL: 换新 Trial 重试(<=2次)，仍败置 mask=[0]

[5]内  |                  |                     |<......... 单命令 exec 超时 ..........!                | 转 ExecResult(rc=1) 回给 Agent，不炸整次 Trial
[5]外  |                  ! AgentTimeout        |                    |                 |                | Harbor: AGENT_EXHAUSTED_BUDGET -> 【有效分】
       |<. agent_timeout .|                     |                    |                 |                | SkyRL 二次裁决: 不重试，置 loss_mask=[0] 不进梯度
[5]评  |                  ! VerifierTimeout     |                    |                 |                | Harbor: VERIFIER_FAILED(无效分)；SkyRL 无评分重试

[任意] |                  ! CancelledError      |                    |                 |                | 外部取消 -> CANCELLED(无效分)，finally shield 删箱
[7]    |                  |                     |                    |                 ! 24h expireTime | 最外层兜底：调用方崩溃漏删时，K8s 控制器到期强删
```

| 哪层先响（图一步骤） | 抛出的异常 / 返回 | Harbor 评测（`ErrorPolicy`） | SkyRL 训练端（`HarborGenerator`） |
| :--- | :--- | :--- | :--- |
| **`[2]` Server 创建超 60s** | SDK 超时异常 | 瞬态错由 `Env` `@retry(x3)` | 若最终无评分：换新 Trial 重试（≤2 次），仍败 `loss_mask=[0]` |
| **`[2]–[3]` 环境启动超 600s** | `EnvironmentStartTimeoutError` | `SANDBOX_FAILED`（无效分，可重跑） | 无评分结果 → 重试 ≤2 次，仍败 `loss_mask=[0]` |
| **`[5]` 单条 `exec` 超时** | `ExecResult(return_code=1)` | 交回 Agent 自行处理，不终结 Trial | 不直接触发 trajectory 失败 |
| **`[5]` Agent 用完总预算** | `AgentTimeoutError` | `AGENT_EXHAUSTED_BUDGET`（**有效分**，能力边界） | **不重试，直接置 `loss_mask=[0]` 不进梯度** |
| **`[5]` Verifier 超时** | `VerifierTimeoutError` | `VERIFIER_FAILED`（无效分，不重跑） | 无评分结果 → 重试 ≤2 次，仍败 `loss_mask=[0]` |
| **任意步外部取消** | `CancelledError` | `CANCELLED`（无效分，不重跑） | 退出或无评分归入失败 |

- **看两处“短计时器先响 / 截断长计时器”。** `[2]` 里 Server 的 `sandbox_create_timeout_seconds` 默认 **60s**，会先于 Harbor 外层 **600s** 触发并原地回滚；到了 `[3]`，内层 `ready_timeout_sec` 默认 **24h**，但外层 `_start_agent_environment` 用 `asyncio.wait_for(..., 600s)` 包住 `start()`，600s 到期直接取消内层轮询（经 `_safe_kill` 后改抛 `EnvironmentStartTimeoutError`）。（非超时的镜像拉取 `Failed` 与 `HealthcheckError` 已在 §2 与 §4 出口表归类，上表不再重复。）[Server 60s 默认值](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/config.py#L878-L882) · [_start_agent_environment](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1853-L1864) · [build_timeout_sec 默认值](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/models/task/config.py#L436)
- **看单命令超时 vs「Agent 超时」vs「沙箱超时」。** 单条 `exec(timeout_sec=...)` 超时在 `opensandbox.py` 里被转成 `ExecResult(return_code=1)` 交回 Agent，不会直接炸掉整次 Trial；整段 `AgentTimeoutError` 是预算耗尽（Harbor 算有效测量），而沙箱/Verifier 超时是基建故障（分数无效）。[exec 返回码兜底](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/opensandbox.py#L710-L727) · [Agent 超时](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L769-L780) · [ErrorPolicy](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/models/trial/error_policy.py#L39-L130)
- **看 RL 训练端的二次裁决。** SkyRL 的 `HarborGenerator` 拿到 `TrialResult` 后再判一次：无 `verifier_result` 则换新 Trial 重来（最多 2 次），仍失败置 `loss_mask = [0]`；遇到 `AgentTimeoutError` 则直接 `break` 不重试，同样置 `loss_mask = [0]` 不进梯度——说明「超时算不算训练信号」最终由接入的 RL 框架决定。[SkyRL 重试与 loss mask](https://github.com/skyrl-project/SkyRL/blob/0c1a0f02cd5726ffe28f41cb8f1e75f14c573a95/skyrl/integration/harbor/harbor_generator.py#L400-L462)

> **尚未核对：** Agent 超时取消的是本地协程。远端 `execd` 里正在跑的命令是否随之停止，本篇没有核对；Harbor 在 `_finalize` 删除整份沙箱，命令随沙箱一起结束。

---

## 4. 回收 · 删除请求发出之后，沙箱什么时候真的没了？（图一 ⑥–⑦）

**图五 · 正常收尾时的回收接力**

```text
Harbor · Trial.run()                    OpenSandbox Server                         OpenSandbox 控制器
--------------------                    ------------------                         ------------------
finally: _finalize()
 +- _stop_agent_environment()
     |  已停过则直接返回 (幂等)
     +- asyncio.shield(stop(delete=True))
          +- sandbox.kill() ----------> delete_sandbox(id)
             sandbox.close()             +- delete_workload()
                                             提交 BatchSandbox 删除后立即返回 ---> reconcileDeletion()
             <-------- 204 -------------                                            +- 清理任务
                                                                                    +- 直连 Pod: 逐个删除, 3s 后再查
                                                                                    +- Pod 都没了 -> 移除 finalizer
```

按顺序读：

- **看 `asyncio.shield` 与独立 Verifier 沙箱。** trial 被取消时，`Trial.run()` 的 `finally` 仍会走 `_finalize`。删除被 `shield` 包住，外面的取消不会打断它；`_is_agent_environment_stopped` 保证只删一次，删除失败时只记录异常、不再抛出。若任务启用了独立 Verifier 沙箱（`separate` 模式），同样在它自己的 `finally` 里用 `shield(env.stop(...))` 独立回收。[run](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L601-L667) · [_stop_agent_environment](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L2039-L2060) · [separate verifier env](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1112-L1135) · [stop](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/opensandbox.py#L557-L568)
- **看 `204` 确认了什么。** `delete_workload` 的文档写明：删除请求在 Kubernetes 里异步执行，方法返回不代表沙箱里的运行已经终止，之后的 404 也只是「受理层面」的结果。真正删 Pod 的是控制器的 `reconcileDeletion`。[delete_workload](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/batchsandbox_provider.py#L928-L949) · [reconcileDeletion](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_deletion.go#L32-L77) · [已读：Topic 01 Step 003 · destroy()](../../../../repositories/opensandbox/topics/01-sandbox-core/steps/step-003-destroy-sandbox/README.md)
- **看终极兜底（调用方没删成或进程直接崩溃时）。** 就绪期（`[*分界]` 前后）的分层回滚与 `_safe_kill` 已在 §2 图三讲清；万一 `kill()` 本身失败或调用方进程直接崩溃，控制器会在 `expireTime` 到期后强制删除 `BatchSandbox`（Harbor 默认寿命 **24 小时**，高并发下大量漏删会在这 24 小时内一直占着集群资源）。[expireTime 计算](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/services/k8s/create_helpers.py#L73-L75) · [控制器到期删除](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/kubernetes/internal/controller/batchsandbox_controller.go#L138-L154)

**失败出口总表：按图一的步骤编号 `[1]–[6]`**

| 步骤 | 出口 | 异常 → Harbor 归类 | 样本去哪（Harbor / SkyRL） | 沙箱由谁删 |
| :--- | :--- | :--- | :--- | :--- |
| `[1]` | 名额用完 | 不报错，排队等待 | — | 尚未创建 |
| `[2]` | Server 60s 创建超时 / SDK 瞬态错 | `@retry` 最多 3 次；耗尽或非瞬态错上抛 | 重试成功则继续；最终无评分则无效（可重跑） | Server 原地回滚删 CR（未拿 ID 则无需删） |
| `[3]` | 沙箱进入 `Failed` 终态 | `RuntimeError` → `UNCLASSIFIED` | 分数无效，可重跑 | `Env._safe_kill`（句柄尚为 `None`） |
| `[3]` | 超过 600s 环境启动超时（`[*分界]` 前） | `EnvironmentStartTimeoutError` → `SANDBOX_FAILED` | 分数无效，可重跑 | `Env._safe_kill`（若在 `[*分界]` 后初始化失败则走 `_finalize`） |
| `[4]` | 任务健康检查连续失败 | `HealthcheckError` → `SANDBOX_FAILED` | 分数无效，可重跑 | `Trial._finalize`（句柄已在 `[*分界]` 入账） |
| `[5]` | Agent 用完总时间 | `AgentTimeoutError` → `AGENT_EXHAUSTED_BUDGET` | Harbor：**有效分**；SkyRL：不重试，置 `loss_mask=[0]` | `Trial._finalize` |
| `[5]` | Verifier 超时 | `VerifierTimeoutError` → `VERIFIER_FAILED` | Harbor：分数无效（不重跑）；SkyRL：无评分重试 ≤2 次，仍败 `mask=[0]` | `Trial._finalize`（独立 Verifier 箱另走自身 `shield(stop)`） |
| 任意步 | trial 被外部取消 | `CancelledError` → `CANCELLED` | 分数无效 | `[*分界]` 前 `_safe_kill`；`[*分界]` 后 `_finalize`（`shield`） |
| `[6]` | `kill()` 失败或调用方崩溃 | 记录异常，不再抛出 | 取决于此前是否已有结果 | K8s 控制器 `expireTime`（默认 24h）到期删除 |

「分数无效，可重跑」对应 Harbor 的 `ErrorPolicy`。`TrialQueue` 默认 `max_retries = 0`，是否真的重跑取决于配置；SkyRL 另有自己的重试（最多 2 次）与 `loss_mask` 规则，见 §3。[RetryConfig](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/models/job/config.py#L292-L324)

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
