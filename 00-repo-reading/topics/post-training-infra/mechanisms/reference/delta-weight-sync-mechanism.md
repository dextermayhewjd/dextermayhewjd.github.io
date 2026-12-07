# Delta Weight Sync · 从基线权重到下一版 rollout 策略

[专题导航与九仓版本](README.md)

训练端已经产生下一版权重。推理端持有上一版时，一次增量发布要回答三个问题：双方使用哪一份基线、怎么编码发生的变化、接收方什么时候可以宣布新版本可用。

| 一次发布的阶段 | 源码里应看到的交接 |
| --- | --- |
| 建立基线 | 确定目标 dtype、布局和版本。基线可来自完整 seed 或共同的 HF checkpoint。后续比较必须采用双方可重建的表示。[verl](reports/verl.md) · [Miles](reports/miles.md) |
| 编码并传输 | 发送索引和新值、编码后的字节差异，或按布局切分的增量。并行 rank 的局部位置要能映射到接收端的参数位置。[Slime](reports/slime.md) · [AReaL](reports/areal.md) |
| 应用并推进版本 | 可能先在磁盘重建再重载，也可能直接在推理 worker 应用。部分接收方失败、版本跳步、重复应用时要按具体协议决定重试或回到 FULL。[SkyRL](reports/skyrl.md) · [NeMo-RL](reports/nemo-rl.md) |

## 原调研的原理示例

以下保留 2026-12-04 报告的估算、类比与原文说明。文中的变化率、耗时、加速比和工程量是当时采用的例子，不是这些固定版本共同测出的性能指标。按位无损仍以基线正确、编码可逆和成功应用为前提；实际框架的全量回退与校验条件见各仓报告。

> **RL 后训练每步更新后，训练端不再把几百 GB 模型全量广播给推理端，而是利用小学习率下 BF16 参数 97%–99% 比特未变的物理特性，只传输真正发生变化的 1%–3% 参数的 `(位置索引, 精确新比特值)`，推理端原地覆写。**

- **为什么只有 1%–3% 在变？**
  训练端维护 FP32 Master Weights，但发给 SGLang/vLLM 采样的是 BF16（或 FP8）。RL 后训练的 Learning Rate 极小（通常 $10^{-6}$ 量级），单步梯度累加后绝大部分参数在 round 回 BF16 时比特位根本没变。
- **物理红利**：以 **355B 模型**（BF16 全量 ~710 GB）为例，3% 稀疏差分包仅约 **~5–20 GB**（传输量直降 **95%+**）。在跨机房/跨集群低带宽链路（SharedFS / S3 / 普通 TCP，几十到几百 MB/s）下，同步耗时从十几分钟降到几秒，使**异构训推彻底分离（Disaggregated RL）**成为可能。
- **为什么无损不漂移？**
  传输的是 **按位对比（`uint16` `cur != prev`）后的精确新比特值（Selective Overwrite）** 或旧值条件无损压缩，而非容易累积浮点舍入误差的 `W_new - W_old`，因此 **Bit-Exact Lossless**，无需定期全量重同步校准。

## 原调研的工程复杂度对照

| 复杂度维度 | 白板错觉 vs 生产现实 | 成熟老系统原型（可直接借鉴） |
| :--- | :--- | :--- |
| **1. 版本状态机与静默漂移** | 全量同步天生幂等；增量同步是有状态链 $v_0 \to v_1 \to v_2$，漏一步就静默拼出半旧半新怪物权重 | **数据库 WAL / Raft `InstallSnapshot`**（严格校验 `base_version == local_version`，原子 `.tmp → rename`，断链自动降级 `FULL`） |
| **2. 块编码与自适应回退** | 变化率 >40% 时稀疏索引体积反超全量；需内容寻址与周期性全量截断追赶链 | **视频 I 帧 / P 帧** + **`rsync` / Git / Docker Content-Addressable Layer** |
| **3. 稀疏增量同步范式** | 跨机房低带宽下实时推送小比例更新参数 | **搜广推在线参数同步**（字节 Monolith / 腾讯 Angel / TorchRec） |
| **4. 异构多维张量重映射（LLM 独有）** | 训练按 `TP×PP×VPP×EP` 切分且融合 QKV / gate-up / MoE experts，推理是另一套切分与布局 | **无现成老系统可抄**——必须靠统一 HF Canonical 逻辑坐标 + 分片本地 diff 避免单卡 OOM |
| **5. GPU 异步流与在线热切换（LLM 独有）** | `non_blocking` D2H 缺 CUDA stream 同步会读脏内存；推理端并发生成时需卡屏障且保 Prefix Cache | **无现成老系统可抄**——需显式 CUDA stream 同步 + `custom_weight_loader` / `masked_copy_kernel` |

### 为什么各框架不能直接复制粘贴代码？
设计思想与底层原语（`uint16` diff、CPU pinned snapshot、selective overwrite、`FULL/DELTA` 状态机）**高度通用可抄**；不能直接复用代码是因为各框架在 **控制面模型（Ray WorkerGroup vs Ray Serve 微服务 vs 去 Ray）× 内部数据契约（DataProto vs Sample vs Omni）× 后端策略（水平多后端 vs 垂直强绑定）** 三处地基彼此互斥，85% 的工程量落在各自框架的胶水适配与百B MoE Bit-Exact 边界调试上。

[查各仓实际调用与实验分支](README.md) · [查原调研的 Relax 复现计划](reports/relax.md#原调研提出的复现路线)
