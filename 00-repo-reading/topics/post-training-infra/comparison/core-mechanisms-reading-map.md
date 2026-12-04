# Post-Training Infra「八大核心暗礁」研读地图

> **筛选标准**：和 **Delta Weight Sync** 一样，具备 **「白板原理一句话极简 × 工业落地坑深似海 × 跨 9 框架高度收敛（2025–2026）」** 特征的核心机制，覆盖 [domains/](../domains/) 全部五大问题域及多模态/可观测扩展。  
> **数据支撑**：所有锚点 PR 均直接核验自 [05_diffusion_matrix.md](05_diffusion_matrix.md) 与各仓全量原始数据。

---

## 总览：除了 Delta Weight Sync 之外，还有哪 7 个同级别硬核机制？

| # | 核心机制 | 归属 Domain | 跨仓覆盖 | 一句话白板原理 | 真正的工业深水区（为什么难） | 代表实证锚点 PR | 老系统类比 |
| :-: | :--- | :---: | :---: | :--- | :--- | :--- | :--- |
| **1** | **Delta Weight Sync（增量权重同步）** | `04` | **8/9** | 只传每步发生 BF16 比特变化的 1%–3% 参数并原地覆写 | 异构 TP/PP/EP 坐标映射、静默版本漂移、断点续训基线、CUDA D2H stream 竞态 | `slime #1806`、`verl #6974`、`miles #1235`、`nemo-rl #2444`、`relax #410/#682/#780` | 搜广推 Monolith + Raft Snapshot/WAL + 视频 I/P 帧 |
| **2** | **TITO / Continuous Token（Token 级轨迹连续性）** | `01` | **5–8/9** | 多轮对话别把 token decode 成文本再 re-encode，直接保留 token IDs 与采样 logprobs | `<think>` 丢失、Tool JSON 格式化改写、BPE 跨轮合并漂移、上下文压缩回滚的 `loss_mask=0`、多模态图像占位符 token 对齐 | `slime #133`、`skyrl #152`、`verl #2759/#6779/#6804`、`miles #502`、`prime-rl #1847` | 编译器保留精确 AST/Bytecode 而非反编译再编译 |
| **3** | **Partial Rollout + Staleness 控流（长尾中断续跑）** | `02` | **7–8/9** | 不等最慢轨迹生成完，先中断保存前缀、换新权重续跑，并用 `max_staleness` 控陈旧度 | 中断瞬间 KV Cache/工具沙箱状态一致性、单条轨迹横跨 2–3 个策略版本的 per-token version 追踪、Staleness 过大导致 Off-Policy 训崩 | `slime #2`、`areal #52/#1091`、`verl #1769/#5253`、`miles #190`、`relax #839` | OS 抢占式调度（Preemptive Scheduling）+ 流水线反压（Backpressure） |
| **4** | **MoE 路由重放（R2/R3）+ 训推对齐（TIS/MIS/TOP）** | `03` | **7/9** | 把推理端 MoE 选中的专家路由记下来给训练端重放，并用截断重要性采样修数值漂移 | 权重一模一样但 Batch 非确定性/融合算子/FP8 舍入导致 MoE Top-K 路由翻转；路由索引显存开销；区分“训推数值偏差”与“异步 Off-Policy 偏差” | `slime #387/#690`、`verl #2953/#3984/#4973`、`miles #486`、`skyrl #145/#1273`、`relax #350/#518` | 分布式回放调试（Deterministic Record-Replay） |
| **5** | **Sequence Packing × Context Parallel × VLM 多图打包** | `03` / `06` | **8–9/9** | 去掉 Padding，把变长轨迹拼成紧凑长序列算 Attention | 叠加 64K–128K CP（Ulysses/Ring-Attn）与 VLM 动态分辨率多图后，`cu_seqlens` 切分、M-RoPE 位置编码、跨卡负载不均、token-level vs sample-level loss 归一化偏差 | `verl #118/#8300`、`prime-rl #185`、`nemo-rl #381`、`skyrl #274`、`relax #551` | 内存紧凑分配（Arena/Slab Packing）+ 分布式负载均衡 |
| **6** | **On-Policy Distillation（OPD / 多教师蒸馏）** | `03` | **8/9**（67天扩散！） | 终局 0/1 奖励太稀疏，让教师模型对学生实时采样的轨迹逐 token 给 logprob 监督 | 教师/学生异构模型与并行拓扑、多教师原地权重热切（如 `relax #746` 用 per-rank delta 切教师）、Top-K KL 截断通信压缩（`verl #7855`）、教师推理吞吐成为新瓶颈 | `nemo-rl #1006`、`skyrl #585`、`slime #673`、`verl #3975/#5041/#6051/#7855`、`relax #257/#746` | 在线 Shadow Traffic / 旁路打分服务 |
| **7** | **FP8 / NVFP4 / QAT 训推统一低精度闭环** | `04` | **8/9**（91天扩散！） | 训练和推理端统一跑低精度，兼顾吞吐和显存 | 训练 BF16 + 推理单方面量化 FP8 会引入隐性分布漂移导致训崩；必须由**训练端导出量化表示、推理端原样加载**；区分 Linear 与 MoE Router/Norm 敏感层 | `skyrl #169`、`nemo-rl #543`、`slime #561`、`verl #3519/#7971/#8287`、`miles #383` | 端到端单一事实源（Single Source of Truth）序列化协议 |
| **8** | **不可变 LoRA 在线发布 + 会话绑定 + 安全回收** | `04` / `01` | **7/9**（91天扩散！） | 只同步轻量 LoRA 适配器给推理端，降低显存与同步开销 | 多轮 Agent 会话跑 20 轮中途发新版 LoRA 时需保证会话粘性（Session Binding）；多版本并存时靠引用计数实现零悬空指针、零显存泄漏的安全回收 | `skyrl #389`、`prime-rl #1073`、`verl #3523/#4632/#8805`、`miles #896`、`relax #476` | 不可变数据结构 + 引用计数 GC / RCU（Read-Copy-Update） |

> **附：两项正在向第 9、10 位收敛的基础设施能力**
> - **Prefix Cache 亲和路由 + 透明 Agent Proxy**（`verl #3395`、`areal #421`、`sgl-router`、Harbor/OpenEnv）：解决外部黑盒 Agent 零侵入接入与多轮历史视觉/文本 KV 复用。
> - **Straggler 根因诊断 + 故障时间线与局部恢复**（`slime #405`、`miles #100`、`verl #7770`、`relax #363/#455/#705`）：千卡集群跑多天不塌缩的运维底盘。

---

## 推荐学习与动手顺序（适配「本地 2×3090 + 学校 1×A100」）

按 **“硬件门槛低 → 面试区分度高 → 形成闭环”** 排优先级，不需要一次全吞，逐个击穿即可：

1. **第一顺位（纯逻辑 + 3090 可 100% 实测）**：**TITO（#2）** 与 **Delta Weight Sync（#1）**
   - 两者都不依赖 H100/Blackwell，在你的 2×3090 + A100 上就能跑出 100% Bit-Exact 验证与跨网压测数据。
2. **第二顺位（面试超高频算法+系统交叉点）**：**Partial Rollout & Staleness（#3）** + **R2/R3 & TIS/TOP 训推对齐（#4）**
   - 直接打通「为什么异步和 MoE 会把 RL 训崩、怎么从系统与数学两侧同时兜住」的核心叙事。
3. **第三顺位（前沿加分项）**：**不可变 LoRA 会话绑定与回收（#8）** + **OPD 多教师蒸馏（#6）**
   - 极贴合长程 Agentic RL 与多任务服务化（Tinker API）趋势；且 LoRA 在 3090 上极省显存，非常容易做多版本并发回收实验。
4. **第四顺位（理解设计协议为主，不必强求本地复现）**：**FP8/NVFP4 QAT（#7）** 与 **超长上下文 CP + VLM Packing（#5）**
   - 受限于 3090/A100 无原生 FP8/NVFP4 Tensor Core，读透 `verl #8287`、`miles #383` 的「训练端导出 / 推理端加载」架构边界即可。
