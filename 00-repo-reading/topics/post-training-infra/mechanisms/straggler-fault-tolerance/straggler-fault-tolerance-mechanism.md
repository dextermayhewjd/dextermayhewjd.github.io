# Straggler 诊断与弹性容错 · 一批实验突然变慢或卡死，怎样揪出真凶而不拖垮全局？

[专题导航](README.md) · [切口一：训练慢卡归因源码](implementations/per-rank-straggler-attribution.md) · [切口二：推理自愈与换权栅栏源码](implementations/rollout-isolation-and-weight-barrier.md) · [PR 锚点](../../snapshots/2026-12-04/anchors/straggler_fault_tolerance.md) · [检索底稿](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) · [阅读记录](flow.md) · [阅读清单 #12](../../current-reading-list.md#reading-12)

> **🧠 脑内常驻口袋卡（只记下面 3 条红线 + 4 行故障地图，其余阈值、类名与行号用时查下文与切口）**
>
> **3 条红线**：
> 1. **陪等 ≠ 真凶，观测绝不反噬训练**：集合通信全员齐步结束，等 `sync` 最久的是受害者；查慢卡先查 `fwd`（排 GPU 慢），`fwd` 正常但 `bwd + sync` 最短才是主机 CPU 迟到；剖析走短超时独立组、出错交 `NaN` 白卷、连错全员齐步关剖析。
> 2. **卸载/换权防误杀 + 新机必须挡在栅栏外**：卸载或换权期间引擎合法不响应，探活必须绑代次（`epoch`），跨代迟到探针直接丢弃；坏机用外存地址先摘路由再销毁，新机手里还是 `v0` 旧底模，必须停在 `PendingWeights` 挡在 Router 门外，等下轮换权收齐再放行。
> 3. **换权失败跨全训练 Rank 对齐 + 核对身份快照**：单卡写坏机超时绝不能私自跳过（会拖死其他训练卡），必须全员同步坏名单一起跳过；结算前核对换权前拍的身份快照（`workers_hash`），防误杀中途并发换出的新机，全军覆没才回退 Checkpoint。
>
> | 线上出什么事 | 脑子里立刻指向哪 | 细节翻哪 |
> | :--- | :--- | :---: |
> | 整批骤慢，该不该杀机器？ | 先四路分流：排队积压 / 单题与沙箱 = **机器没坏别杀**；整台推理机超时或训练卡慢 = 才进 `#12` | `§0` |
> | 训练步暴涨且全员一样慢 | 先查 `fwd` 再查 `bwd + sync` 两步排除，分清数据不均 / GC / CPU 迟到 / GPU 硬件慢 / 上游陪等 | `§1` |
> | 一换权/卸载，推理机全被判死 | 探活没绑 `epoch` 代次防抖，在途探针撞上卸载被误判宕机 | `§2` |
> | 换血后样本崩坏 / 换权死锁 | 查新机有没有跳过栅栏混进 `v0` 脏样本；或换权单卡失败没全员对齐坏名单 | `§2 / §3` |
>
> *明确不用背*：`312B`、`gc >= 5%`、`近 10 窗错 3 次`、`1800s` 启动超时、具体类名与行号。

## 0. 机制简单介绍

作为阶段 2 批量异步主干的收束篇，继续跟住包含多轮代码任务 `task-42` 的 `v10`（`rollout_id=10`）批次：平时 40 秒跑完的一步突然拖到 300 秒，紧接着推理池里的 `cell-2` 彻底失联。动手限流或杀节点前，先看清两件事：**凭时间线把“慢”分流到哪四条处置路径**，以及**为什么集合通信里耗时最短的区间反而可能是真凶、新拉起的推理实例绝不能立刻挂回 Router**。

### 先看两件事：慢点怎样四路分流，揪凶与换血各守哪道栅栏？

#### 图一 · 含 `task-42` 的 `v10` 批次突然变慢，沿真实执行路径拆成四路去向

```text
整批 v10（含很多道题，task-42 是其中一道）
  │
  ▼  每一道题（比如 task-42）自己循环多轮：
  ┌──► [发给 Router 排队]             ◄── 慢在这里 = ① 排队积压（机器没坏，人太多）
  │         │ Router 挑一台空闲推理机
  │         ▼
  │    [推理机 cell-2 生成回复]        ◄── 整台 cell-2 全员超时 = ③ 推理机挂了（本篇下半场）
  │         │                         ◄── 只有 task-42 自己超长 = ② 单题长尾
  │         ▼
  │    [拿代码去沙箱容器跑测试]        ◄── 沙箱起不来 / 卡死 / OOM = ② 沙箱卡住
  │         │
  └─────────┘ 拿到测试结果，再发回 Router 进入下一轮（直到这道题做完）
  │
  ▼  等这一批所有题都交卷、攒齐样本
  [送进训练卡集群算梯度、更新到 v11]   ◄── 某张卡拖慢整组 = ④ 训练卡慢（本篇上半场）
```

| 慢在哪一路 | 关键判据 | 机器坏了吗？ | 交给谁处理 |
| :--- | :--- | :--- | :--- |
| ① 排队积压 | 引擎单 token 解码正常，请求堵在准入信号量或 Router 队列 | 没坏（别杀节点） | 异步队列反压（`#8`）与自适应并发 / 亲和路由调优（`#15` / `#2`） |
| ② 单题长尾 / 沙箱 | 同实例别的题秒回，唯独 `task-42` 生成超长或卡在容器测试 | 没坏（别摘引擎） | 长生成交主动中断续跑（`#7`），容器卡死 / OOM 交沙箱超时回收（`#5`） |
| ③ 推理实例失联 | 落到 `cell-2` 的请求成批超时，`/health_generate` 连续失败 | **真出问题** | **本篇下半场（`§2–§3 Miles`）**：Router 摘除 → 按池重建 → 卡住权重栅栏（在途单题交 `#17`） |
| ④ 训练侧某张卡慢 | 样本已齐，训练步耗时暴涨且同通信组 rank 看起来一起变慢 | **真出问题** | **本篇上半场（`§1 Relax`）**：按同 PP Stage 留一法拆出 5 类慢因，区分调数据、查主机还是隔离坏卡 |

图一先把职责切干净：只有当慢因落到第 `3`、`4` 路（实例/rank 级退化或失联）时，才轮到 `#12` 的慢卡剖析与节点容错出手；前两路若误当坏节点杀掉，只会白丢在途算力并加剧积压。

#### 图二 · 训练侧：集合通信的“快慢倒挂”假象，怎样区分 GPU 真慢与 CPU 迟到？

```text
时间尺：       0s    2s    4s    6s    8s    10s   12s
               |-----|-----|-----|-----|-----|-----|

【情况 A · GPU 真的算慢了（slow_device）】
rank 0/1 正常：[fwd2][bwd2][===== 等 sync 8s =====]|  fwd=2s, bwd+sync=10s
rank 2   真凶：[======== fwd 9s =========][bwd2][1]|  fwd=9s ◄─ fwd 爆表，抓到 GPU 慢

【情况 B · GPU 没慢，是主机 CPU 卡了 7 秒（late_arrival）】
rank 0/1 正常：[fwd2][bwd2][===== 等 sync 8s =====]|  fwd=2s, bwd+sync=10s
rank 2   真凶：..CPU卡7s(GPU发呆)...[fwd2][bwd2][1]|  fwd=2s(正常), bwd+sync=3s ◄─ 少 7s
```

盯住这组两步排除法：同组所有 rank 的 `bwd + dp_grad_sync` 都在集合通信完成那一刻同时结束。先查 GPU 自己的 `fwd`——若 `fwd` 明显拉长（情况 A），直接定位为计算慢；若 `fwd` 与同组一样正常、但 `bwd + dp_grad_sync` 反而比同组**短了一大截**（情况 B），说明 GPU 没慢、凭空晚进场了 7 秒，锁定主机侧 CPU 卡顿（数据加载、GC、锁争用），而早到的正常卡一直在 `sync` 里陪等。

#### 图三 · 推理侧：替换实例 `cell-2'` 进程活了，为什么必须挡在 `StatePendingWeights` 栅栏外？

```text
v10 采样期（线上都在用 v10 权重）：
  cell-2 探活连败 ─► 从 Router 摘除 ─► 原池重建新机器 cell-2'
                                              │
                                              ▼ 进程活了，但手里还是 v0 旧底模权重！
                                       停在 StatePendingWeights
                                       （挡在 Router 门外，严禁接单，防污染样本）
                                              │
v11 换权期：start_update_weights ─────────────┴─► 收齐 v11 权重 ─► mark_weights_ready ─► 挂回 Router 进 StateServing
```

重启后的 `cell-2'` 虽然进程健康，但手里还是启动时的底模权重（`v0`）；一旦提前注册进 Router，线上就会混出半批 `v0`、半批 `v10/v11` 的脏轨迹，因此必须停在 `StatePendingWeights` 等下一轮换权收齐权重后再放行。

#### 图四 · 各框架分别守哪一环？

```text
               ① 信号采集与防干扰                 ② 根因剥离 / 防误杀判定              ③ 局部隔离、自愈与换权栅栏
               ──────────────────────────        ────────────────────────────        ──────────────────────────────────
Relax          计算流 Event 分段打点              同 PP Stage 留一法中位数/MAD         输出告警 + timeline_step_10.json
（训练侧慢卡    独立短超时 Gloo 组汇总窗口         拆 slow_device / data_imbalance     丢事件标 uncertain，连错自动关剖析器
 诊断主锚点）   坏 rank 发 NaN 占位防集合失步      cpu_bound / late_arrival / 陪等      绝不向训练主循环抛异常

Slime→Miles    Slime 并发 ray.wait 探引擎；       Slime pause() 持 _check_lock 互斥；  Slime 外存 engine_urls 摘路由置空槽；
（推理侧隔离    Miles SimpleHealthChecker 调      Miles ActivenessTracker 跨 Offload/  Miles 按推理池自愈、新 cell 卡
 自愈主锚点）   /health_generate + 换权哈希快照   换权代次直接 probe_discarded          StatePendingWeights + 跨 rank 共识摘除

verl           Router 统计 _inflight_requests     OOM 时 synchronize=False 免死锁     新会话选最少在途副本避让慢实例；已移除
（路由避让与    + torch_memory 滑窗记录分配历史    不触碰已报错的 CUDA 设备流           副本自动清粘性缓存，_rejecting 拒单重路由
 OOM 辅助对照）                                                                       （完整实例级在线 FT #8856 仍在 OPEN）
```

后文 `§1` 展开 `Relax`（9 仓唯一合入的训练侧集合通信慢卡归因器，步骤 `①–②`），`§2–§3` 沿着 `Slime → Miles` 展开推理实例隔离自愈闭环（步骤 `③–⑥`）并对照 `verl` 的已合入诊断与避让边界。

---

## 1. Relax · 集合通信里“全员陪等”，怎样从时间线揪出慢卡真凶？

打开图四第一行。`v10` 的样本已经送进 Megatron 训练侧，整步耗时却翻了几倍。要查出到底哪张卡慢，有两个最朴素的想法会直接翻车：
- **朴素想法 1：把每张卡的耗时顺着默认分布式通信组汇给主卡** → 默认通信组与权重同步共用长超时（常达数十分钟），一旦某张卡失联或本地构造报错跳过汇总，整场训练会反过来被剖析器拖进死锁；
- **朴素想法 2：把每张卡单步总耗时从大到小排个序，最长的就是坏卡** → 像图二展示的，梯度同步会让所有卡在同一时刻结束，早到的无辜卡反而在 `sync` 里等最久，主机卡顿的真凶 `bwd + sync` 反而最短。

`Relax`（`135f5db249`）用下面三幕解决这两道坎：先做**绝不反噬主训练的记账与短超时交卷**，再用**同工种留一法决策树**拆出 5 类慢因，最后用**连中 3 窗告警 + 自关闭保险丝**兜底。

**图五-1 · 第一幕：每张卡怎么记分段小账、怎么走短超时小路交卷？（步骤 ①）**

```text
训练每一步正常跑：  fwd（前向）──► bwd（反向）──► dp_grad_sync（同步梯度）──► optim（更新参数）
                      ▲              ▲                ▲                        ▲
                      └──────────────┴────────────────┴────────────────────────┘
                       Relax 借用 Megatron 现成计时点，悄悄按轻量秒表，记每张卡自己的小账：
                       [fwd耗时, bwd耗时, sync耗时, 等上游pp_recv, Python GC耗时, tokens数]

每满 N 步（一个窗口结束），所有卡要把小账汇给主卡：

  rank 0 [小账 312B] ──┐
  rank 1 [小账 312B] ──┼──►【专用短超时 Gloo 小路】──► 主卡（Primary Rank）拼成全员成绩单
  rank 2 [小账 312B] ──┤     • 不走训练主路（训练主路超时几十分钟，这条小路只等几秒）
  rank 3 [本地报错!] ──┘     • rank 3 算账出错也不能跳过（跳过会让别人死等集合通信）
         └─► 填满 NaN 交白卷    ──► 陪大家走完汇总，主卡看到 NaN 就跳过这一轮，绝不死锁
```

> 第一幕只干两件事：**每张卡记一本分段小账，走专用短超时小路交卷，出错交 `NaN` 白卷，绝不拖死主训练。**

**图五-2 · 第二幕：主卡拿到全员成绩单后，怎样一步步拆出 5 类慢因？（步骤 ②）**

主卡先把**同工种（同一 PP Stage）**的卡放一组，对每张卡算一次**“除了自己之外其他伙伴的中位数”**（留一法，防止真凶自己拉歪及格线），然后按下面这棵决策树逐层排除：

```text
主卡拿到同工种（同 PP Stage）一张窗口成绩单
  │
  ├─ 第 0 问：这一轮有丢事件 / 缺 token / 某卡交了 NaN 白卷吗？
  │     └─ 是 ──► 标 uncertain（跳过不判，清空连续计数，绝不乱报警）
  │
  ├─ 第 1 问：这张卡自己的 GPU 计算（fwd 或 self）明显比伙伴慢吗？
  │     │
  │     ├─【是：自己算得慢】继续追问“为什么算得慢”：
  │     │    ├─ 分到的 tokens 比别人多一大截，但平均每千 token 速度正常？
  │     │    │     └─ 是 ──► ① data_imbalance（干的活多，机器没坏！交接 #18 调数据打包）
  │     │    ├─ 计算期间 Python 垃圾回收（GC）占了 >= 5%？
  │     │    │     └─ 是 ──► ② cpu_bound（主机 GC 卡顿，查内存对象堆积）
  │     │    └─ 活没多、GC 也没高，同等活就是算得慢？
  │     │          └─ 是 ──► ③ slow_device（真·硬件慢卡 / 降频！隔离换卡，必要时保底 ckpt 重排）
  │     │
  │     └─【否：自己 GPU 算得正常】再查是不是“迟到”或“陪等”：
  │          ├─ bwd + sync 反而比同组伙伴短了一大截？（图二情况 B！）
  │          │     └─ 是 ──► ④ late_arrival（GPU 没慢，是主机 CPU 读数据 / GIL / I/O 进场晚了）
  │          └─ 只是等上游流水线发数据（pp_recv）特别久？
  │                └─ 是 ──► ⑤ upstream_wait（无辜陪等！单独计数不记前科，顺着查上游 PP 邻居）
```

> 第二幕是 Relax 的核心：**先查账本全不全，再区分“GPU 自己算得慢”（拆成 ①②③）还是“GPU 正常”（拆成 ④ 进场迟到 / ⑤ 上游陪等）。**

**图五-3 · 第三幕：判完之后怎么防抖、怎么留证据、出错怎么兜底？**

```text
单窗判定结果 ──► 是连续第 3 个窗口命中同一张卡吗？
                   ├─ 否（只抖了一次）──► 记下次数，继续观察（防偶发毛刺误报）
                   └─ 是（连中 3 窗） ──► ① 打正式慢卡告警（写明 5 类里的哪一类）
                                         ② 导出 timeline_step_10.json（拖进 Perfetto 直接看全卡时间条）

保险丝：任意卡报错超阈值（近 10 窗错 3 次或连降级 3 窗）
        ──► 把关闭请求随本卡小账的 health 字段一起 all_gather 传出
        ──► 全员看到同一张汇总表，在同一窗口齐步关闭剖析器（宁可不要监控，绝不拖死训练）
```

> 想直接看 Megatron 计时器接管、短超时 Gloo 组 `NaN` 占位源码、`detector.py` 留一法与 5 类分支源码，以及 `verl #7770` 无同步 OOM 显存快照实现，见 [切口一：训练侧慢卡剖析与归因源码](implementations/per-rank-straggler-attribution.md)。

---

## 2. Slime → Miles · 推理实例 `cell-2` 失联，控制面怎样防抖探活、摘除并按 Pool 重建？

切回图一第 `3` 路：这次训练卡没慢，而是 `v10` 采样中途推理机 `cell-2` 卡死失联，落到它头上的请求（含 `task-42`）成批超时。这里同样有两个最朴素的想法会直接翻车：
- **朴素想法 1：后台开个定时线程循环 ping `/health`，不通就重启** → 共卡部署在**卸载显存（Offload）**或**权重同步**期间，推理引擎本来就不响应生成探针；如果一发刚发出的探针恰好撞上卸载显存而超时返回，控制面就会把健康引擎集体误杀。
- **朴素想法 2：把坏机器杀掉、拉起一台新机器，等进程健康就立刻挂回 Router** → 像图三展示的，刚开机的新机器手里装的是初始底模权重（`v0`），立刻放它接单会把 `v10` 批次污染成跨版本脏样本。

首发仓 **`Slime`（`8ec3d9edd9`）** 先立下了三条基础铁律（卸载前加锁等在途探针结束、在 Actor 外缓存地址以便死机也能摘路由、摘除后置空槽等下次换权前再统一重拉灌权）；同源演进仓 **`Miles`（`c8ccfc541a`）** 则把它升级成异步状态机——允许后台立刻重建新实例，同时用下面三幕守住**代次防误杀**、**按池精确止损**与 **`StatePendingWeights` 准入栅栏**三条红线。

**图六-1 · 第一幕：怎么探活才能在“卸载显存 / 换权”时不误杀？（步骤 ③）**

```text
时间 ──────────────────────────────────────────────────────────────────────────────►

【为什么会误杀？】
  推理机 cell-2：   [ 正常接单 ] ──► [ 卸载显存 / 换权（此时合法不响应）]
  探活器（无防抖）：    发出 /health_generate ──────────► 撞上卸载，超时报错！──► ✘ 误判宕机，杀掉好机器！

【Miles 用 epoch 代次锁防误杀】
  代次 epoch：      epoch = 1（活跃）               epoch = 2（暂停探活）
  推理机 cell-2：   [ 正常接单 ] ──► 切为非活跃 ──► [ 卸载显存 / 换权 ]
  探活器：          带着 epoch=1 发出探针 ──────────────────► 报错返回！
                                                              核对当前 epoch=2 ≠ 1
                                                              └─► 直接丢弃（probe_discarded），不算失败！

【真正宕机时】
  代次始终 epoch = 1（既没卸载也没换权），连续失败 >= 阈值 ──► 确认真挂，标 UNHEALTHY ✔
```

> 对比基线 `Slime`：Slime 是卸载前拿锁阻塞，死等在途探针跑完再卸载；Miles 升级为无锁 `epoch` 代次比对，不拖慢卸载且彻底挡住跨代迟到探针。

**图六-2 · 第二幕：确认 `cell-2` 真挂后，怎么精准换血而不误伤其他池？（步骤 ④）**

```text
集群里的四类池：  [训练池]   [Router 池]   [独立评测池]   [inference_engine 推理池]
                     ╳           ╳             ╳                   ▲
                （容错器全部跳过，绝不误挂起！）                    │ 仅扫描这个池（#3561）
                                                                   │
_MiniFTController 扫到推理池里的 cell-2 = UNHEALTHY：
  1. 触发挂起 → 恢复（suspend → resume）──► 底层给这个槽位换出带新身份（workers_hash）的新机器 cell-2'
  2. 控制面发现 workers_hash 变了，按严格顺序交接：
       ① 先拿控制面外预存的旧地址 ──► 从 Router 注销旧 cell-2（哪怕进程已死也能摘路由！）
       ② 再销毁旧 cell-2（共卡模式须确认旧进程彻底退出释放显存）
       ③ 把新机器 cell-2' 领进初始化阶段（StateInitializing）
```

> 两条红线：**先摘路由再杀进程**（地址必须预存在 Actor 外部）；**只动推理池**，绝不连累 Router、训练池和旁路评测池。

**图六-3 · 第三幕：新机器 `cell-2'` 进程活了，怎么被挡在 `StatePendingWeights` 门外？（步骤 ⑤）**

```text
状态                  发生了什么                                       说明
──────────────────    ─────────────────────────────────────────────    ────────────────────
StateInitializing     新机器 cell-2' 启动中
       │
       ▼
       ● 启动探针 /health_generate 通过                                进程活了，但手里是 v0 旧权
       │
       ▼
       ● 需要同步权重吗？（正常在线 RL 训练？）
       ├── 否（冻结模型）──► 注册进 Router ──► 随即进 StateServing     无需等换权，立刻接单
       │
       └── 是（在线 RL）
               │
               ▼
StatePendingWeights   ✘ 跳过注册 Router                                Router 表里没有它（零流量）
       │              ✔ v10 批次由其余健康机器继续跑完                  绝不混出 v0 脏样本
       │
       │  …… 静候下一轮 v11 换权收齐权重（§3 展开）……
       ▼
StateServing          mark_weights_ready()：注册进 Router 并接单       开门放行，正式恢复吞吐
```

> 对比基线 `Slime`：Slime 摘除坏机后直接置 `None` 空槽，等下次换权前再重拉；Miles 允许后台提前拉起新机省掉启动等待，但用 `StatePendingWeights` 锁死 Router 大门，同样保证零旧权重流量。

对照看 **Slime → Miles** 在三道护栏上的机制演进：

| 护栏问题 | **Slime（首发基线）** | **Miles（异步状态机演进）** | 解决的根本风险 |
| :--- | :--- | :--- | :--- |
| **防卸载/换权期误杀** | 卸载前拿锁阻塞，等在途探针跑完再释放显存 | 无锁递增 `epoch` 代次；跨代返回的在途探针一律 `probe_discarded` 丢弃 | 避免合法卸载/换权被误判成宕机 |
| **坏机摘除与重建时机** | 用 Actor 外缓存的 `engine_urls` 先摘 Router、再杀进程置空槽；等下次换权前统一重拉 | 仅对 `inference_engine` 池触发后台重建，旧机先摘路由销毁，新机后台提前拉起 | 死机时仍能摘路由；提前拉起缩短恢复等待 |
| **防旧权重接单** | 采样中途留空槽不拉新机，天然不会混入 `v0` | 新机初始化完跳过注册 Router，强制停在 `StatePendingWeights` 等下次换权 | 彻底杜绝 `v0` 旧权重污染在线 `v10` 批次 |

> 想直接看 Slime `_check_lock` 与 `retire_engine` 源码、Miles `ActivenessTracker` 跨代丢弃与 `ServerCell` 六态机源码，见 [切口二：推理侧隔离自愈与换权栅栏源码](implementations/rollout-isolation-and-weight-barrier.md)。

---

## 3. Miles · `v11` 换权撞上坏实例与待命新实例，栅栏怎样同时结算与兜底？

`v10` 存活实例跑完批次并完成梯度更新，系统进入 `v11` 权重同步（**步骤 ⑥**）。此时场上同时有两种特殊实例：**等在栅栏外 `StatePendingWeights` 的新机器 `cell-2'`**，以及**可能在传权重半路突然卡死的另一台 `cell-3`**。

这里最容易踩的坑是：**“如果某张训练卡给 `cell-3` 传权重超时了，让这张卡自己 `catch` 跳过不就行了？”**  
**绝对不行！** 多卡并行传权重包含跨 rank 集合收尾：如果只有 1 张训练卡跳过 `cell-3`，其他训练卡还会继续跟它握手或死等；同时，如果后台刚好在这期间把 `cell-3` 并发重拉成了一台新机器，换权结束时盲目按名字标错，还会误杀刚换上的新机器。

**图七-1 · 第一幕：`v11` 换权中途撞上 `cell-3` 超时，为什么不能单卡跳过？（步骤 ⑥ 上半段）**

```text
阶段                  发生了什么                                       说明
──────────────────    ─────────────────────────────────────────────    ──────────────────────
1. 换权开始           start_update_weights()
       │              ① 暂停所有推理机探活（切 epoch）                 防换权期间探活误杀
       │              ② 拍身份快照 snapshot = {                        锁住此刻各槽位身份
       │                  cell-1: h1, cell-2': h2', cell-3: h3 }       把栅栏外 cell-2' 也纳入
       ▼
2. 并行灌入 v11       训练 rank 0 ─► 写 cell-1✔ | cell-2'✔ | cell-3✔
       │              训练 rank 1 ─► 写 cell-1✔ | cell-2'✔ | cell-3✘   cell-3 半路超时报错！
       ▼
3. 为什么不能单卡     ✘ 若 rank 1 自己 catch 跳过 cell-3：             rank 0 还会等它收尾
   私自跳过？           └─► 多卡步调错开 ──► 整个训练集群死锁！
       │
       ▼
4. 全员对齐坏名单     ✔ 全体训练 rank 走一次 Gloo all_gather_object    哪怕仅 1 卡报错也同步
                        rank 0 交 []  +  rank 1 交 ["cell-3"]
                        └─► 全员一致得到 failed_cell_ids={"cell-3"}    所有卡统一短路跳过它
```

**图七-2 · 第二幕：换权结束怎么“一边摘坏机、一边放新机”，防误杀靠什么？（步骤 ⑥ 下半段）**

```text
阶段                  发生了什么                                       说明
──────────────────    ─────────────────────────────────────────────    ──────────────────────
1. 训练端交回结果     weight_version = v11，failed_cell_ids={"cell-3"}
       │
       ▼
2. 核对身份快照锁     end_update_weights() 逐台检查：
       │              当前 workers_hash == 换权前快照里的 hash 吗？
       ├── 否（变了）──► 自动跳过该槽位                                中途后台已并发换新机
       │                                                               防误杀：绝不把新机标错
       └── 是（没变，仍是换权前那台机器）
               │
               ▼
3. 双线结算与兜底     ├── 失败的 cell-3 ──► mark_errored()             立刻摘 Router 标不健康
       │              │                                                交下一轮自愈重拉
       │              ├── 成功的 cell-2'（原在 PendingWeights）
       │              │     ──► mark_weights_ready()                   注册回 Router 进 Serving
       │              │                                                正式开门放行接单 ✔
       │              └── 极端情况：全部目标机均失败
       │                    ──► 抛不可重试错（NonRetryableError）      局部容错兜不住
       ▼                                                               回退保底 Checkpoint 重启
4. 进入 v11 采样      恢复推理机探活（切回活跃态并给宽限期）           开始下一轮 rollout
```

**失败与降级出口：按步骤 ①–⑥ 核对剖析器与集群行为**

| 步骤 | 触发场景 | 剖析器 / 控制面动作 | 对整场训练的影响 |
| :--- | :--- | :--- | :--- |
| ①–② | 队列满丢事件、缺 token、或剖析器连续报错 | 单窗标 `uncertain` 并清连续计数；超阈值全员自动关闭剖析 | **零中断**：不伪造慢卡告警，绝不向训练循环抛错 |
| ④–⑤ | 后台重建调用失败，或新实例初始化超 `1800s` | 自愈进入指数退避（`5s → 300s`）；超时等待下轮重愈 | 其余健康推理 Cell 继续接单，不阻塞在途采样 |
| ⑥ 传输 | 未启用权重同步容错，或**全部**目标 Cell 换权失败 | 上抛不可重试异常 | 局部容错兜不住，终止本轮并回退保底 Checkpoint 重启 |
| ⑥ 结算 | 换权期间某 Cell 已被并发重拉，`workers_hash` 与快照不同 | 结算时哈希过滤自动跳过该 Cell | **防误杀**：不会把刚换好的新机器错标成上一轮的错误态 |

### `verl` 辅助对照（已合入减震原语）与边界反证

在 `verl`（`4f35088dd0`）中，完整的推理实例在线替换（`#8856`）与动态 NCCL 重建（`#7910`）仍在 `[OPEN]`，但主线已合入两项实用的轻量减震机制：
- **推理侧最少在途避让（路由层减震）**：新会话默认挑当前在途请求最少的副本（慢副本积压时新流量自动绕开）；旧绑定副本下线时自动清掉粘性缓存，下线副本直接返回 `aborted` 让客户端重路由。
- **训练侧 OOM 无同步显存快照（`#7770`）**：单卡突发 OOM 时 CUDA 流可能已报错，导出分配器快照时显式关闭设备同步（`synchronize=False`），避免二次报错或跨卡死锁。
- **架构反证（Miles `#2497`）**：不是所有池都该套在线自愈——旁路评测池 `EvalFleet` 并不阻塞训练主循环，强套在线自愈反而引入跨版本 pin 竞态，撤除后直接交 `#14` 记 `eval/skipped_unhealthy` 即可。

> 想直接看 Miles `_mark_cells_errored_on_any_rank` 与 `end_update_weights` 源码、`verl` 路由避让与 `Miles #2497` 细节，见 [切口二：推理侧隔离自愈与换权栅栏源码](implementations/rollout-isolation-and-weight-barrier.md)；`verl #7770` OOM 无同步快照源码见 [切口一](implementations/per-rank-straggler-attribution.md#3-verl-辅助对照训练侧-oom-时为什么必须-synchronizefalse)。

---

## 4. 代码核对清单（二次对照用）<a id="code-check"></a>

`§0–§3` 已经讲完机制。本节用来在拿到真实日志或 PR 时做代码级对照。固定版本：Relax `135f5db249`、Slime `8ec3d9edd9`、Miles `c8ccfc541a`、verl `4f35088dd0`。

| 白板错觉 | 你需要记住的一句话 | 遇到时去哪查 |
| :--- | :--- | :--- |
| 把各 rank 单步耗时排个序，耗时最长的就是慢卡 | 梯度重叠归约会把同组陪等卡一起拉平；主机侧卡顿（`late_arrival`）因进场晚、集合通信结束齐，其 `bwd + dp_grad_sync` 反而显著更短 | Relax `_stage_peers`、`_late_arrival` 与 `_culprit`（[detector.py · L345–417, L600–651](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/analysis/detector.py#L345-L651)） |
| 后台起个定时线程轮询 `/health`，不通就杀掉推理引擎重启 | 共卡 Offload 与换权窗口引擎本就不响应生成探针；不加 `ActiveAndEpoch` 跨代丢弃（`probe_discarded`）与连续阈值防抖，每次换权都会集体误杀健康引擎 | Miles `ActivenessTracker` 与 `SimpleHealthChecker._loop`（[health_checker.py · L90–101, L179–245](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/ft_utils/health_checker.py#L90-L245)） |
| 故障推理引擎重启跑通健康检查后，立刻挂回 Router 就能恢复吞吐 | 刚重启的实例手握初始底模权重，直接进 Router 会混出跨版本脏样本；必须挡在 `StatePendingWeights` 等下一次换权成功才 `mark_weights_ready` 注册接单 | Miles `ServerCell._tick_when_initializing` 与 `mark_weights_ready`（[server_cell.py · L232–248, L268–272](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/server_cell.py#L232-L272)） |
| 换权时某台推理实例超时，负责发它的那个训练 rank 自己 catch 跳过即可 | 多 rank 换权含集合栅栏与会话收尾，单 rank 私自跳过会让其余 rank 死等；必须 Gloo `all_gather_object` 全员对齐 `failed_cell_ids`，再按 `workers_hash` 代次锁统一摘除 | Miles `_mark_cells_errored_on_any_rank`（[updater.py · L240–251](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/backends/training_utils/weight_update/updater.py#L240-L251)）· `end_update_weights`（[inference_controller.py · L256–286](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/inference_controller.py#L256-L286)） |

### 上下游衔接（收束阶段 2：切清 `#4`、`#5`、`#7/#17`、`#13`、`#14` 与 `#2/#15`）

| 机制交接 | 交付给谁 / 从谁取数 | 下一步该去哪里查？ |
| :--- | :--- | :--- |
| **`#13 Trace` / `#4 Server Mode` → `#12 诊断分流`** | 单请求双层 ID 超时取消与 `sample.trace` 阶段耗时帮本篇在图一先排除“单题调用慢”，定位到特定 `cell-2` 或训练窗口异常 | [Trace 与复现专题](../repro-and-observability-trace/README.md) · [Server Mode 专题](../server-mode-rollout/README.md) |
| **`#12` 图一分流 → `#5 沙箱排障` / `#14 自动化评估`** | 查出慢在容器创建/OOM 交 `#5` 超时回收与 `ErrorPolicy` 硬隔离；旁路 `EvalFleet` 引擎失活不走在线 FT，直接交 `#14` 记 `eval/skipped_unhealthy` | [沙箱编排与排障](../sandbox-orchestration-governance/README.md) · [自动化评估专题](../automated-eval-and-judge/README.md) |
| **`#12 cell-2 摘除` → `#7 主动中断` / `#17 前缀恢复`** | 本篇负责把坏 `cell-2` 摘出 Router 并重拉 `cell-2'`；原先跑在 `cell-2` 上的半截 `task-42` 轨迹与工具副作用恢复由 `#17`（对照 `#7` 主动暂停）接手 | [阅读清单 #7](../../current-reading-list.md#reading-7) · [阅读清单 #17（In-Flight 前缀恢复）](../../current-reading-list.md#reading-17) |
| **`#12` 图一排队分支 → `#8 缓冲反压` / `#2` / `#15`** | 查出引擎健康但慢在排队或重复 Prefill 时，按需回读缓冲队列反压、粘性路由缓存权衡与自适应并发限流 | [阅读清单 #8](../../current-reading-list.md#reading-8) · [阅读清单 #2](../../current-reading-list.md#reading-2) · [阅读清单 #15](../../current-reading-list.md#reading-15) |

<details>
<summary>展开看核心源码文件行号速查表与跨仓 PR 线索</summary>

| 仓库（固定提交） | 关键入口函数 | 源码文件与行号 |
| :--- | :--- | :--- |
| **Relax** `135f5db249` | `init_straggler_gather_group` / `gloo_all_gather` | [collectives.py:24-63](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/collectives.py#L24-L63) |
| **Relax** `135f5db249` | `install_straggler_profiler` / `StragglerProfiler.rollout_end` / `report_straggler_window` | [relax_integration.py:150-159](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/relax_integration.py#L150-L159) · [relax_integration.py:220-337](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/relax_integration.py#L220-L337) |
| **Relax** `135f5db249` | `StragglerCollector.end_step` / `WindowAnalyzer` / `timeline_bars` | [collector.py:203-260](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/core/collector.py#L203-L260) · [report.py:104-163](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/analysis/report.py#L104-L163) · [timeline_trace.py:65-95](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/metrics/timeline_trace.py#L65-L95) |
| **Relax** `135f5db249` | `_stage_peers` / `_late_arrival` / `_culprit` / `analyze_window` | [detector.py:345-417](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/analysis/detector.py#L345-L417) · [detector.py:600-651](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/analysis/detector.py#L600-L651) · [detector.py:796-949](https://github.com/redai-studio/Relax/blob/135f5db249afd9a7a82cab864695c2ef0caabcac/relax/utils/straggler/analysis/detector.py#L796-L949) |
| **Miles** `c8ccfc541a` | `ActivenessTracker` / `SimpleHealthChecker._loop` / `_publish_result` | [health_checker.py:90-101](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/ft_utils/health_checker.py#L90-L101) · [health_checker.py:179-270](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/ft_utils/health_checker.py#L179-L270) |
| **Miles** `c8ccfc541a` | `start_api_server` / `_MiniFTController._poll_and_heal` / `apply_cell_observation` | [api_server/server.py:48-86](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/ft_utils/api_server/server.py#L48-L86) · [mini_ft_controller.py:169-237](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/ft_utils/mini_ft_controller.py#L169-L237) · [worker_provider/utils.py:16-31](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/utils/workers/worker_provider/utils.py#L16-L31) |
| **Miles** `c8ccfc541a` | `ServerCell._tick_when_initializing` / `mark_weights_ready` / `mark_errored` | [cell_state.py:10-35](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/cell_state.py#L10-L35) · [server_cell.py:214-323](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/server_cell.py#L214-L323) |
| **Miles** `c8ccfc541a` | `InferenceController.start_update_weights` / `end_update_weights` / `_reconcile` | [inference_controller.py:214-286](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/inference_controller.py#L214-L286) · [inference_controller.py:432-455](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/rollout/inference_controller.py#L432-L455) |
| **Miles** `c8ccfc541a` | `_RolloutCellUpdater.mark_errored` / `_mark_cells_errored_on_any_rank` | [rollout_cell_updater.py:25-50](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/backends/training_utils/weight_update/rollout_cell_updater.py#L25-L50) · [updater.py:240-251](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/backends/training_utils/weight_update/updater.py#L240-L251) · [train/group.py:429-439](https://github.com/radixark/miles/blob/c8ccfc541a95695edd2c9863e051357763064baa/miles/ray/train/group.py#L429-L439) |
| **Slime** `8ec3d9edd9` | `RolloutHealthMonitor.pause` / `retire_engine` / `recover` | [health_monitor.py:83-90, 137-181](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/utils/health_monitor.py#L83-L181) · [engine_group.py:93-137, 362-404](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/backends/sglang_utils/engine_group.py#L93-L404) · [actor.py:633-675](https://github.com/THUDM/slime/blob/8ec3d9edd9d19ac08e989770dad502f9e3d4db89/slime/backends/megatron_utils/actor.py#L633-L675) |
| **verl** `4f35088dd0` | `GlobalRequestLoadBalancer.acquire_server` / `dump_memory_snapshot`（`#7770`） | [router.py:180-204](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/router.py#L180-L204) · [vllm_async_server.py:1381-1390](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/workers/rollout/vllm/vllm_async_server.py#L1381-L1390) · [torch_memory_profile.py:137-170](https://github.com/verl-project/verl/blob/4f35088dd0e9ff4b914a42db3f6b1ba05e07628e/verl/utils/profiler/torch_memory_profile.py#L137-L170) |

跨仓 PR 线索索引（严格对齐维度一 [PR 锚点页](../../snapshots/2026-12-04/anchors/straggler_fault_tolerance.md) 3 个工程子方向，扩散脉络见 [2026-12-04 跨仓盘点](../../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)）：
- **1. Rollout 推理引擎与 Router 故障隔离、在线替换（核心主战场 · 下半场主核）**：`miles` [#100](https://github.com/radixark/miles/pull/100) / [#485](https://github.com/radixark/miles/pull/485) / [#723](https://github.com/radixark/miles/pull/723) / [#1388](https://github.com/radixark/miles/pull/1388) / [#3447](https://github.com/radixark/miles/pull/3447) / [#3561](https://github.com/radixark/miles/pull/3561) · `slime` [#405](https://github.com/THUDM/slime/pull/405) / [#497](https://github.com/THUDM/slime/pull/497) / [#600](https://github.com/THUDM/slime/pull/600) / [#622](https://github.com/THUDM/slime/pull/622) / [#1215](https://github.com/THUDM/slime/pull/1215) / [#1222](https://github.com/THUDM/slime/pull/1222) · `nemo-rl` [#3613](https://github.com/NVIDIA-NeMo/RL/pull/3613)；待合入/试错留白：`verl` [#8856](https://github.com/verl-project/verl/pull/8856) [OPEN] · `skyrl` [#2835](https://github.com/skyrl-project/SkyRL/pull/2835) [OPEN] / [#127](https://github.com/skyrl-project/SkyRL/pull/127) [CLOSED] · `nemo-rl` [#3187](https://github.com/NVIDIA-NeMo/RL/pull/3187) [OPEN] / [#3944](https://github.com/NVIDIA-NeMo/RL/pull/3944) [OPEN] · `slime` [#1480](https://github.com/THUDM/slime/pull/1480) [OPEN]
- **2. Trainer 重启保留服务、动态 NCCL 重建与保底检查点（地基退路简写 + 外溢前沿显式留白）**：地基保底退路 `nemo-rl` [#3157](https://github.com/NVIDIA-NeMo/RL/pull/3157)（`ft_save_period`）· `verl` [#7770](https://github.com/verl-project/verl/pull/7770)（OOM 显存快照）；外溢留白 `slime` [#2444](https://github.com/THUDM/slime/pull/2444) · `miles` [#2647](https://github.com/radixark/miles/pull/2647) / [#2893](https://github.com/radixark/miles/pull/2893) · `verl` [#7910](https://github.com/verl-project/verl/pull/7910) [OPEN]（亚秒级动态 NCCL 重建）/ [#8492](https://github.com/verl-project/verl/pull/8492) [CLOSED]；架构反证 `miles` [#2497](https://github.com/radixark/miles/pull/2497)（EvalFleet 撤除原生 FT 改走 `EvalSkip`）
- **3. Per-Rank Straggler 低开销剖析与慢卡上报（核心主战场 · 上半场辅核）**：`relax` [#363](https://github.com/redai-studio/Relax/pull/363) / [#828](https://github.com/redai-studio/Relax/pull/828) / [#829](https://github.com/redai-studio/Relax/pull/829)；外部平台上报留白 `relax` [#378](https://github.com/redai-studio/Relax/pull/378) [OPEN] / [#423](https://github.com/redai-studio/Relax/pull/423) [OPEN]

</details>

**证据边界。** 本篇源码摘录、状态机、行号与机制说明均依据本地固定提交 Relax `135f5db249afd9a7a82cab864695c2ef0caabcac`、Slime `8ec3d9edd9d19ac08e989770dad502f9e3d4db89`、Miles `c8ccfc541a95695edd2c9863e051357763064baa` 与 verl `4f35088dd0e9ff4b914a42db3f6b1ba05e07628e` 的静态源码核查；`nemo-rl`、`skyrl` 等其余框架的同类容错 PR，以及本轮显式留白的 Trainer 重启保留推理服务、尚处 `[OPEN]` 的 `verl #8856 / #7910` 亚秒级动态 NCCL 重建与外部管控平台上报仅保留分类索引，未在本篇展开静态源码核查或启动多机故障注入实测。
