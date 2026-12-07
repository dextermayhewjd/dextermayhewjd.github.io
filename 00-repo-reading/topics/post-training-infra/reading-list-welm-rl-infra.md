> [← 返回 Post-Training Infra 导航页](README.md) · [对比：原 Agent 框架岗阅读清单](current-reading-list.md) · [WeLM 专项检索证据](snapshots/2026-12-04/searches/2026-12-07-welm-rl-infra-targets.md)

# Reading List Overlay · 微信 WXG WeLM 强化学习系统研发工程师（RL Infra）

> **为什么单独成页、不混入 `current-reading-list.md`**：
> - [`README.md`](README.md) 是**岗位无关的 9 框架能力总账**（已正式收录本次全量检索补齐的 T1 / T2 / T3 机制，但不代表当前都要读）；
> - [`current-reading-list.md`](current-reading-list.md) 对应 **Research 场景 Agent 强化学习框架工程师**（偏 Agent Harness / 沙箱 / Trace / 自动化评估 / 异步轨迹的 21 项当前主线）；
> - 本页是面向 **微信 WXG · WeLM RL Infra（2026-12-04 JD）** 的**独立岗位增量视图（Overlay）**：底座直接复用现有精读与锚点，只显式标出 **优先级上调项** 与 **3 大 WeLM 专属补强项**，不打乱当前主线清单。

---

## 一、岗位拆解与个人切入策略

WeLM RL Infra 的岗位要求第 3 条给出明确**双轨二选一**，但职责 #1–#5 要求对整条闭环有系统级理解：

- **主攻轨道 — 要求 3(b) Agent 环境与执行系统**：异步编程、分布式任务执行、容器/沙箱、远程执行、环境编排、自动化评测、工具调用、多轮交互与任务状态管理。
  - **已有强项**：Kubernetes 源码、OpenSandbox、Harbor（H01–H05）、Slime/Dressage 轨迹管理与 TITO、自动化评估（Harbor + verl + Miles）、异步任务与队列（`current-reading-list.md` 阶段 0–2 几乎 100% 命中）。
- **重点补强轨道 — 要求 3(a) 训推协同接口、显存/通信瓶颈与性能分析**：分布式训练（TP/PP/EP/CP、FSDP2/Megatron）、SGLang/vLLM 推理协同、Colocate/Offload、权重同步（NCCL/CUDA IPC/Delta）、长序列 OOM、MoE 稳定性、`torch.profiler` / `nsys` 排查。
  - **策略**：不需要把自己伪装成手写 CUDA Kernel 专家，但要做到**能讲清 3(a) 与 3(b) 的交界协议、会用 Profiling / 显存模型定位瓶颈、能结合 `Slime` / `verl` / `AReaL`（JD 加分项 #1 点名框架）给出具体架构取舍**。

---

## 二、WeLM JD → 现有知识库底座与增量盲区映射

| WeLM JD 模块 | 核心关键词 | 复用现有底座（`current-reading-list.md` / `README.md`） | 本岗位需要上调或新增的内容 |
| :--- | :--- | :--- | :--- |
| **职责 #1 完整 RL 链路** | 推理采样、环境交互、奖励评估、模型训练 | `#1` Harness、`#3` TITO、`#4` Server Mode、`#14` 自动化评估 | 补齐“端到端数据面/控制面边界”与训练侧交接（`#9`、`#18`） |
| **职责 #2 训推协同与瓶颈** | 异步 Rollout、权重同步、资源调度、长序列、计算/通信/显存瓶颈 | `#6` 全异步/Staleness、`#8` 缓冲队列、`#7` Partial Rollout | **上调**：`#18` 变长打包、`#21` Delta 同步 + [NIXL/CUDA IPC](README.md#mechanism-nixl_ipc_p2p_weight_sync)、[Fused RL Kernels](README.md#mechanism-fused_rl_kernels)<br>**新增**：**T1 长序列 CP/Chunked Logprobs**、**T2 Colocate/Offload/IPC** |
| **职责 #3 Agent 环境基建** | 代码/工具/多轮、沙箱、环境状态、并发调度、故障恢复、轨迹采集 | `#1` Harness、`#3` TITO、`#5` 沙箱治理、`#17` In-Flight 恢复、`#12` Straggler | **新增**：**T3 多轮环境状态管理、Context Compaction、Overlong/Overflow、Tool Parser 容错与幂等** |
| **职责 #4 算法协作与一致性** | PPO/GRPO、采样/奖励/训练数据与模型版本一致 | `#3` TITO、`#9` Mismatch/TIS、`#13` Replay、`#14` Eval 版本锁定（Miles） | **上调**：`#19` MoE 路由重放（R2/R3）、`#20` Sampling-Support Replay<br>**新增**：T1 下 CP 与 advantage whitening / `loss_mask` 对齐（`slime #2235`、`miles #3219`） |
| **职责 #5 评测、剖析与可观测性** | 自动化评测、性能分析、日志/指标/Trace、区分模型/算法/基建故障 | `#14` 自动化评估（Harbor/verl/Miles）、`#13` Trace/Replay、`#5` 基建故障丢弃 | **新增**：**T2 GPU Profiler（`verl #4320` Agent Loop `torch.profiler`、`nemo-rl #487/#2156` `nsys`）** |
| **加分项 #1–#4** | `Slime`/`verl`/`AReaL`/OpenRLHF、大规模异步/长序列/MoE/多轮、Coding Agent/沙箱、CUDA/NCCL/GPU Profiling | 现有精读已重度锚定 `Slime` / `verl` / `Miles` / `Harbor` | 精读优先从 **`Slime`、`verl`、`AReaL`**（辅以 `Miles`）切入，重点补足 MoE + 长序列 + Profiling 案例 |

---

## 三、相对 `current-reading-list.md` 的三类增量清单

### A. 直接复用主线底座（沿原清单推进，不重复整理）

按 [`current-reading-list.md`](current-reading-list.md) 推进以下高频重合项即可（优先读 `Slime` / `verl` / `AReaL` / `Miles` 锚点）：

- **单次执行与评测闭环**：`#3` TITO（已读）→ `#1` Harness（已读）→ `#14` 自动化评估 → `#13` Trace 与复现 → `#5` 沙箱编排与排障
- **异步调度与容错主干**：`#4` Server Mode → `#6` 全异步与 Staleness → `#8` 缓冲队列 → `#7` Partial Rollout → `#17` In-Flight 恢复 → `#12` Straggler 容错
- **训推最小一致性交接**：`#9` Mismatch / TIS / MIS

### B. 优先级上调项（在 WeLM 应从“单方推荐/未选”提升至 P0/P1）

| 机制 | 原清单状态 | WeLM 建议级别 | 重点回答的面试问题 | 优先阅读入口（侧重 `Slime` / `verl` / `AReaL`） |
| :--- | :---: | :---: | :--- | :--- |
| [权重传输：NIXL / CUDA IPC / P2P](README.md#mechanism-nixl_ipc_p2p_weight_sync) + [#21 Delta 同步](current-reading-list.md#reading-21) | 未入选 / 单方推荐 | **P0** | 共卡（CUDA IPC）与分离（NCCL / RDMA / NIXL / Delta）各自在什么拓扑下最优？如何在更新权重期间处理在途 rollout 与 TP/EP reshard？ | [Delta Weight Sync 正文](mechanisms/delta-weight-sync/delta-weight-sync-mechanism.md) · [NIXL/IPC PR 锚点](snapshots/2026-12-04/anchors/nixl_ipc_p2p_weight_sync.md) |
| [#18 Remove Padding / 变长序列打包](current-reading-list.md#reading-18) | 单方推荐（靠后） | **P0** | 多轮 Agent 轨迹长度方差极大，packed sequence（`cu_seqlens` / THD）如何消除 padding 算力浪费，且保证跨样本 attention 隔离与 `loss_mask` 不串味？ | [变长打包 PR 锚点](snapshots/2026-12-04/anchors/sequence_packing_varlen.md) · `miles` [#2038](https://github.com/radixark/miles/pull/2038) |
| [#19 MoE 路由重放（R2 / R3）](current-reading-list.md#reading-19) | 单方推荐（靠后） | **P1** | 为什么 MoE 模型在 RL 中更容易出现训推 KL 爆炸？R2（训练侧记录）与 R3（rollout 侧记录）分别解决什么问题，打包/重排后路由索引如何对齐？ | [MoE R2/R3 PR 锚点](snapshots/2026-12-04/anchors/moe_routing_replay_r2_r3.md) · `verl` [#4973](https://github.com/verl-project/verl/pull/4973) |
| [FSDP2 / TorchTitan 与 Megatron 后端选型](README.md#mechanism-fsdp2_torchtitan_backend) | 未入选 | **P1** | 同样跑 RL Actor 训练，FSDP2/DTensor 与 Megatron-Core 在显存模型、通信拓扑（TP/PP/EP/CP）与和 SGLang/vLLM 权重重排对接上有什么本质差异？ | [FSDP2 PR 锚点](snapshots/2026-12-04/anchors/fsdp2_torchtitan_backend.md) · [Megatron-Bridge 锚点](snapshots/2026-12-04/anchors/megatron_bridge_unified_adapter.md) |
| [RL 专用融合 Kernel（Fused Linear CE）](README.md#mechanism-fused_rl_kernels) | 未入选 | **P1（概念级）** | 为什么长序列下 `lm_head` + `cross_entropy` 会瞬间打爆显存？Fused Linear Cross-Entropy（TileLang/Triton/Liger）如何把 `[B, S, V]` 大张量消掉？ | [融合 Kernel 检索主稿](snapshots/2026-12-04/searches/2026-12-04-mega-kernel-and-fused-ops.md) · `verl` [#8654](https://github.com/verl-project/verl/pull/8654) / [#8888](https://github.com/verl-project/verl/pull/8888) |

### C. WeLM 专属新增三大专项盲区（全量 26,517 PR 定向检索结果）

> 完整 9 仓检索证据见：[2026-12-07 WeLM 专项检索主稿](snapshots/2026-12-04/searches/2026-12-07-welm-rl-infra-targets.md)

#### 盲区 T1 · [长序列并行与显存治理](README.md#mechanism-long_context_cp_and_chunked_loss)（`9/9` · [PR 锚点](snapshots/2026-12-04/anchors/long_context_cp_and_chunked_loss.md)）
- **核心白板题**：
  1. 32K–256K 长轨迹 RL 训练时，显存到底爆在激活值、KV Cache、优化器还是 `[B, S, V]` logits？分别用什么手段压？
  2. Ulysses SP 与 Ring-Attention 各自的通信模式和限制是什么（head 数、序列长度、混合线性注意力）？为什么 `prime-rl` [#4134](https://github.com/PrimeIntellect-ai/prime-rl/pull/4134) 最终移除了 Ring CP 只保留 Ulysses？
  3. 开了 CP 以后，RL 特有的算子/统计量容易在哪出错？（如 `areal` [#375](https://github.com/areal-project/AReaL/pull/375) 避免 allgather logits、`slime` [#2235](https://github.com/THUDM/slime/pull/2235) advantage whitening 通信组错误、`miles` [#3219](https://github.com/radixark/miles/pull/3219) MTP mask 切片错位、`verl` [#6555](https://github.com/verl-project/verl/pull/6555) 动态 CP 调度）
- **优先精读锚点**：`verl` [#109](https://github.com/verl-project/verl/pull/109) / [#6555](https://github.com/verl-project/verl/pull/6555) / [#6593](https://github.com/verl-project/verl/pull/6593) · `areal` [#375](https://github.com/areal-project/AReaL/pull/375) / [#817](https://github.com/areal-project/AReaL/pull/817) · `slime` [#467](https://github.com/THUDM/slime/pull/467) / [#2235](https://github.com/THUDM/slime/pull/2235) · `skyrl` [#1841](https://github.com/skyrl-project/SkyRL/pull/1841)

#### 盲区 T2 · [CPU / Disk Offload、训推共卡调度与 GPU 性能剖析](README.md#mechanism-offload_and_colocation_scheduling)（`8✅+1🚧` · [PR 锚点](snapshots/2026-12-04/anchors/offload_and_colocation_scheduling.md)）
- **核心白板题**：
  1. **Colocate（共卡分时）vs Disaggregated（训推分离）** 各自的吞吐/显存/延迟/工程复杂度权衡；共卡切换时 `pause admission → free_cache_engine → offload/reload → CUDA IPC` 的精确顺序和常见事故（IPC 缓存泄漏、SGLang 进程挂死、CPU 内存尖峰）。
  2. 在大规模多机 RL 中发现训练步耗时突增或 GPU 利用率跌落，怎么用 `torch.profiler` + `nsys` 区分是 **Rollout 长尾气泡**、**NCCL 权重同步阻塞**、**CPU Offload PCIe 瓶颈** 还是 **沙箱 RPC 阻塞**？
- **优先精读锚点**：`verl` [#4280](https://github.com/verl-project/verl/pull/4280) / [#1464](https://github.com/verl-project/verl/pull/1464) / [#4320](https://github.com/verl-project/verl/pull/4320) · `slime` [#847](https://github.com/THUDM/slime/pull/847) / [#1731](https://github.com/THUDM/slime/pull/1731) / [#2590](https://github.com/THUDM/slime/pull/2590) · `areal` [#1310](https://github.com/areal-project/AReaL/pull/1310) / [#1500](https://github.com/areal-project/AReaL/pull/1500) / [#1749](https://github.com/areal-project/AReaL/pull/1749) · `nemo-rl` [#487](https://github.com/NVIDIA-NeMo/RL/pull/487) / [#2156](https://github.com/NVIDIA-NeMo/RL/pull/2156)

#### 盲区 T3 · [多轮环境状态、上下文压缩/溢出与工具容错](README.md#mechanism-env_state_compaction_and_tool_fault_tolerance)（`6✅+1🚧` · [PR 锚点](snapshots/2026-12-04/anchors/env_state_compaction_and_tool_fault_tolerance.md)）
- **核心白板题**：
  1. 多轮 Coding Agent 撞上下文窗口时，**Context Compaction（摘要压缩）** 如何破坏 TITO token 连续性？训练端应该按物理轨迹分段训练还是丢弃，压缩失败分支怎么剔除？
  2. **Overlong 截断与 Context Overflow 400** 如何精确区分（为什么 `skyrl` [#1319](https://github.com/skyrl-project/SkyRL/pull/1319) 坚持看 `stop_reason` 而不是查 EOS token），以及各自该走“负惩罚”“overlong mask”还是“基建异常丢弃”？
  3. 工具调用解析器（Tool Parser）在生产 RL 中的三类坑：任意代码执行安全（`verl` [#6542](https://github.com/verl-project/verl/pull/6542)）、高并发线程安全（`prime-rl` [#1837](https://github.com/PrimeIntellect-ai/prime-rl/pull/1837)）、畸形调用回退或负奖励（`areal` [#696](https://github.com/areal-project/AReaL/pull/696)、`nemo-rl` [#2656](https://github.com/NVIDIA-NeMo/RL/pull/2656)），以及重试时的幂等提交（`areal` [#1994](https://github.com/areal-project/AReaL/pull/1994)）。
- **优先精读锚点**：`areal` [#696](https://github.com/areal-project/AReaL/pull/696) / [#1973](https://github.com/areal-project/AReaL/pull/1973) / [#1994](https://github.com/areal-project/AReaL/pull/1994) · `verl` [#6542](https://github.com/verl-project/verl/pull/6542) · `miles` [#2125](https://github.com/radixark/miles/pull/2125) / [#2741](https://github.com/radixark/miles/pull/2741) · `skyrl` [#1319](https://github.com/skyrl-project/SkyRL/pull/1319) · `prime-rl` [#3478](https://github.com/PrimeIntellect-ai/prime-rl/pull/3478) · `nemo-rl` [#2656](https://github.com/NVIDIA-NeMo/RL/pull/2656) / [#3642](https://github.com/NVIDIA-NeMo/RL/pull/3642)

---

## 四、投递后并行备战节奏（不打断现有主线）

1. **第一优先级（保主线、稳 3(b) 盘）**：先按 `current-reading-list.md` 收尾 `#14` 自动化评估与 `#13` Trace 复现，接着走通阶段 2 核心主干（`#4 → #6 → #8 → #7 → #17 → #12`）与 `#9` 训推对齐。这一段同时覆盖两个岗位 70% 以上的核心考察面。
2. **第二优先级（补 WeLM 差异项，防一面/二面系统深挖）**：每晚穿插读完上面 **T2（Colocate/Offload/CUDA IPC/Profiler）→ T1（CP/Chunked Logprobs/Fused CE）→ T3（Compaction/Overflow/Tool Parser）** 的高信号 PR 摘要，并把 `#18`（Packing）与 `#21`（Delta + IPC 权重同步）提前过一遍白板图。
3. **面经视角自检（每个专题能用 3 分钟讲清）**：
   - 架构图（控制面/数据面/版本流）
   - 一个真实框架的代码落点（优先 `Slime` / `verl` / `AReaL` / `Miles`）
   - 一个线上事故与排查路径（怎样通过日志/指标/Trace/Profiler 区分模型、算法与基建故障）
