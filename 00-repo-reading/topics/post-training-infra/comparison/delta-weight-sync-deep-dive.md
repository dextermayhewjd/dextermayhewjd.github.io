# Delta Weight Sync（增量/差分权重同步）跨 9 框架实证调研与复现蓝图

> **沉淀时间**：2026-12-04  
> **证据来源**：基于本专题 9 个后训练框架全量元数据（26,517 PR / 6,636 Issue / 17,565 Commit）精确核验，所有 PR/Issue 编号与日期均可点击追溯。

---

## 一、核心物理原理（一句话本质）

> **RL 后训练每步更新后，训练端不再把几百 GB 模型全量广播给推理端，而是利用小学习率下 BF16 参数 97%–99% 比特未变的物理特性，只传输真正发生变化的 1%–3% 参数的 `(位置索引, 精确新比特值)`，推理端原地覆写。**

- **为什么只有 1%–3% 在变？**
  训练端维护 FP32 Master Weights，但发给 SGLang/vLLM 采样的是 BF16（或 FP8）。RL 后训练的 Learning Rate 极小（通常 $10^{-6}$ 量级），单步梯度累加后绝大部分参数在 round 回 BF16 时比特位根本没变。
- **物理红利**：以 **355B 模型**（BF16 全量 ~710 GB）为例，3% 稀疏差分包仅约 **~5–20 GB**（传输量直降 **95%+**）。在跨机房/跨集群低带宽链路（SharedFS / S3 / 普通 TCP，几十到几百 MB/s）下，同步耗时从十几分钟降到几秒，使**异构训推彻底分离（Disaggregated RL）**成为可能。
- **为什么无损不漂移？**
  传输的是 **按位对比（`uint16` `cur != prev`）后的精确新比特值（Selective Overwrite）** 或旧值条件无损压缩，而非容易累积浮点舍入误差的 `W_new - W_old`，因此 **Bit-Exact Lossless**，无需定期全量重同步校准。

---

## 二、跨 9 框架实证现状（截至 2026-12-04：8/9 仓已覆盖）

全部集中在 **2026 年 5 月底至 11 月底** 半年内爆发，形成「磁盘/共享存储差分」「NCCL 分片差分」「跨集群稀疏无损编码」三条路线：

### 1. 已合入主干（6 个框架，按首次合入时间排序）

| 框架 | 首次合入 | 技术路线 | 核心 PR / Issue 锚点 | 暴露的典型工业坑 |
| :--- | :---: | :--- | :--- | :--- |
| **`slime`** | 2026-05-26 | Disk + NCCL 双通道（首创源头） | Merged: [`#1806`](https://github.com/THUDM/slime/pull/1806)（1/n）、[`#2089`](https://github.com/THUDM/slime/pull/2089)（disk-level）、[`#2442`](https://github.com/THUDM/slime/pull/2442)（shard index） | [`#2104`](https://github.com/THUDM/slime/issues/2104) apply 失败被静默吞错导致版本漂移；[`#2209`](https://github.com/THUDM/slime/issues/2209) 122B MoE NCCL delta 出 NaN |
| **`miles`** | 2026-07-09 | Disk-Delta 生产加固 + S3 / GPU-Delta（18 标题 PR） | Merged: [`#1235`](https://github.com/radixark/miles/pull/1235)、[`#1643`](https://github.com/radixark/miles/pull/1643)（freshness）、[`#2500`](https://github.com/radixark/miles/pull/2500)（跨 rank baseline）、[`#2692`](https://github.com/radixark/miles/pull/2692)（layout 校验）、[`#3425`](https://github.com/radixark/miles/pull/3425)（resume 拦截）<br>Open: [`#3711`](https://github.com/radixark/miles/pull/3711)（NVFP4）、[`#3886`](https://github.com/radixark/miles/pull/3886)（S3）、[`#3894`](https://github.com/radixark/miles/pull/3894)（gpu-delta）、[`#4436`](https://github.com/radixark/miles/pull/4436)/[`#4821`](https://github.com/radixark/miles/pull/4821)/[`#4822`](https://github.com/radixark/miles/pull/4822) | CPU diff 池打满宿主机、`fsync` 延迟、checkpoint resume 错拿旧 delta、非规范字节排布 |
| **`verl`** | 2026-07-16 | `delta_sharded`（NCCL 分片增量 + 全后端适配，17 标题 PR） | Merged: [`#6974`](https://github.com/verl-project/verl/pull/6974)（首版）→ [`#7144`](https://github.com/verl-project/verl/pull/7144)（FSDP）、[`#7085`](https://github.com/verl-project/verl/pull/7085)（VeOmni EP）、[`#7181`](https://github.com/verl-project/verl/pull/7181)（Megatron TP+EP）、[`#7223`](https://github.com/verl-project/verl/pull/7223)（PP/VPP）、[`#7324`](https://github.com/verl-project/verl/pull/7324)（TorchTitan）、[`#7227`](https://github.com/verl-project/verl/pull/7227)（vLLM）<br>Tracking: [`#7060`](https://github.com/verl-project/verl/issues/7060) | [`#8903`](https://github.com/verl-project/verl/issues/8903) `non_blocking` D2H 缺 CUDA stream 同步；[`#7777`](https://github.com/verl-project/verl/pull/7777) steady sync hang；早期 Rank-0 全量汇总版被淘汰 |
| **`nemo-rl`** | 2026-07-19 | 集合通信差分压缩 + 跨集群稀疏无损编码 | Merged: [`#2444`](https://github.com/NVIDIA-NeMo/RL/pull/2444)（`delta-compressed collective refit`, S3/ZMQ）<br>Open RFC: [`#4724`](https://github.com/NVIDIA-NeMo/RL/issues/4724)（旧值条件编码 bit-exact 压缩） | 跨集群进一步压榨压缩比与 bit-exact 约束 |
| **`skyrl`** | 2026-07-29 | 模块化 Delta Sync + 多 Worker 后台上传 | RFC [`#1903`](https://github.com/skyrl-project/SkyRL/issues/1903) → Merged: [`#1935`](https://github.com/skyrl-project/SkyRL/pull/1935)、[`#2834`](https://github.com/skyrl-project/SkyRL/pull/2834)（32 publish workers 后台上传） | 上传 I/O 成为新瓶颈，需多线程后台流水化 |
| **`areal`** | 2026-08-22 | AWEX / DTE（Delta Transfer Engine） | Merged: [`#1623`](https://github.com/areal-project/AReaL/pull/1623)（AdamW delta transfer）<br>Open: [`#1587`](https://github.com/areal-project/AReaL/pull/1587)（v2 DTE）、[`#1233`](https://github.com/areal-project/AReaL/pull/1233)（LoRA disk incremental） | 同机/解耦传输双形态协同 |

### 2. 正在 RFC / OPEN 落地中（2 个框架）
- **`relax`（小红书 No.1 任务）**：5 选 1 竞标 RFC [`#372/#374/#386/#390`](https://github.com/redai-studio/Relax/issues/372)（Closed）→ 入选 [`#410`](https://github.com/redai-studio/Relax/issues/410)（5.2 万字设计）；系列 PR：[`#568`](https://github.com/redai-studio/Relax/pull/568)（版本化 FULL 导出）、[`#682`](https://github.com/redai-studio/Relax/pull/682)（共享存储消费 delta）、[`#683`](https://github.com/redai-studio/Relax/pull/683)（TCP 传输），另并行推进高性能异步分片发布 [`#780`](https://github.com/redai-studio/Relax/pull/780)（及已合入的 Teacher 原地 delta 切换 [`#746`](https://github.com/redai-studio/Relax/pull/746)）。
- **`prime-rl`**：Issue [`#3884`](https://github.com/PrimeIntellect-ai/prime-rl/issues/3884) & PR [`#3881`](https://github.com/PrimeIntellect-ai/prime-rl/pull/3881)（OPEN，远程 vLLM 无损稀疏增量同步）。
- **`roll`**：开源侧暂无实现。

---

## 三、为什么“白板 3 行，生产 5,000 行”？（5 层工程复杂度 & 老系统同构）

| 复杂度维度 | 白板错觉 vs 生产现实 | 成熟老系统原型（可直接借鉴） |
| :--- | :--- | :--- |
| **1. 版本状态机与静默漂移** | 全量同步天生幂等；增量同步是有状态链 $v_0 \to v_1 \to v_2$，漏一步就静默拼出半旧半新怪物权重 | **数据库 WAL / Raft `InstallSnapshot`**（严格校验 `base_version == local_version`，原子 `.tmp → rename`，断链自动降级 `FULL`） |
| **2. 块编码与自适应回退** | 变化率 >40% 时稀疏索引体积反超全量；需内容寻址与周期性全量截断追赶链 | **视频 I 帧 / P 帧** + **`rsync` / Git / Docker Content-Addressable Layer** |
| **3. 稀疏增量同步范式** | 跨机房低带宽下实时推送小比例更新参数 | **搜广推在线参数同步**（字节 Monolith / 腾讯 Angel / TorchRec） |
| **4. 异构多维张量重映射（LLM 独有）** | 训练按 `TP×PP×VPP×EP` 切分且融合 QKV / gate-up / MoE experts，推理是另一套切分与布局 | **无现成老系统可抄**——必须靠统一 HF Canonical 逻辑坐标 + 分片本地 diff 避免单卡 OOM |
| **5. GPU 异步流与在线热切换（LLM 独有）** | `non_blocking` D2H 缺 CUDA stream 同步会读脏内存；推理端并发生成时需卡屏障且保 Prefix Cache | **无现成老系统可抄**——需显式 CUDA stream 同步 + `custom_weight_loader` / `masked_copy_kernel` |

### 为什么各框架不能直接复制粘贴代码？
设计思想与底层原语（`uint16` diff、CPU pinned snapshot、selective overwrite、`FULL/DELTA` 状态机）**高度通用可抄**；不能直接复用代码是因为各框架在 **控制面模型（Ray WorkerGroup vs Ray Serve 微服务 vs 去 Ray）× 内部数据契约（DataProto vs Sample vs Omni）× 后端策略（水平多后端 vs 垂直强绑定）** 三处地基彼此互斥，85% 的工程量落在各自框架的胶水适配与百B MoE Bit-Exact 边界调试上。

---

## 四、在 Relax 上用「本地 2×3090 + 学校 1×A100」的最小复现路线

个人完全无需 8×H100 即可完成高质量复现与实测验证（3090 `sm_86` 与 A100 `sm_80` 均原生支持 BF16，跳过 FP8/NVFP4 即可）：

1. **三模块解耦切入（MVP 仅 ~600–900 行）**：
   - `relax/distributed/weight_sync/`（纯 CPU）：`uint16` 无损差量编解码 + `FULL/DELTA` `manifest.json` 原子发布 + SHA256 校验与断链报错；
   - `relax/backends/{fsdp_turbo|megatron}/weight_update/`（Producer）：CPU pinned snapshot + 显式 CUDA stream 同步 + 后台线程编码发布；
   - `relax/backends/sglang/`（Consumer）：版本对齐与断链 `FULL` 回退 + 先用本地重建逻辑 checkpoint 复用 SGLang Loader（MVP），再进阶 `custom_weight_loader` 原地覆写。
2. **三轮递进验收**：
   - **纯 CPU 单测**：`FULL` 与 `FULL + 5×DELTA` 逐字节相等；注入单字节篡改、NaN 位模式、`±0.0`、错误 `base_version` 全部 fail-loud；
   - **本地 2×3090 同机闭环**：GPU 0 训 `Qwen2.5-1.5B` / `Qwen3-4B` 10 步（LR=$10^{-6}$）→ GPU 1 SGLang 推理，验收 **1%–5% 稀疏率**、**logprobs max diff = 0.0**、kill 重启推理端后自动 `FULL` 恢复再接 `DELTA`；
   - **学校 A100（训） ↔ 本地 2×3090（推，TP=2）跨公网压测**：跑 `Qwen2.5-7B` 或 `Qwen3-VL-4B`（通过 Tailscale TCP 或 MinIO/S3），实测 **1卡训 → 2卡 TP=2 推** 异构重组与 **10–30× 跨网同步加速比**。
