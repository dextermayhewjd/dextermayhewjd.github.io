# Post-Training Infra · L1 机制基础原理层（全量 30 项）

[返回 Post-Training Infra 导航页](../README.md) · [当前阅读清单](../current-reading-list.md) · [L2 源码精读目录](../mechanisms/README.md)

大多数机制的**最基本原理**用 1 句话 + 1 张白板图就能看懂；真正把工程拖入长篇排查的，是落地时的**工业深水区**。本目录把这两层彻底拆开：

- **L1 基础原理卡（本目录 `primers/`）**：按[跨框架总导航页](../README.md)的全部 **Domain 01–07 共 30 个机制**一一建卡（包括已有 L2 专题的 4 项），每张卡控制在 ~30–40 行，只讲“最基本原理 + 一张白板图 + 3 个工业深水区预告 + 已知 PR/底稿线索”。
- **L2 源码精读专题（[mechanisms/](../mechanisms/README.md)）**：只为已核对固定提交源码、需深入工业深水区的重点项建立。本目录不替用户标记已掌握，也不核对未读 PR 的源码行号。

## Domain 01 · Rollout 与轨迹样本构建（7 项）

| 编号 | 清单 | 机制 | 最基本原理（一句话） | L1 基础卡 | L2 源码精读 |
| :-: | :-: | :--- | :--- | :--- | :--- |
| D01-1 | `#1` | **外部 Agent Harness / 沙箱 / 工具环境** | 用统一外壳接住模型、多轮工具循环与隔离沙箱，任务结束交回产物与轨迹 | [基础卡](d01-1-agent-sandbox-harness.md) | [L2 精读](../mechanisms/agent-sandbox-harness/README.md) |
| D01-2 | — | **Rollout 投机解码 / MTP 加速** | 用草稿模型/MTP 一次猜多枚 token，主模型单次并行验证降延迟 | [基础卡](d01-2-speculative-decoding.md) | — |
| D01-3 | `#2` | **Prefix Cache 与会话亲和路由** | 把同会话后续请求送回存有前缀 KV 的推理实例，跳过重复 prefill | [基础卡](d01-3-prefix-cache-session-affinity.md) | — |
| D01-4 | `#3` | **TITO / Token 级连续轨迹** | 复用第 1 轮实际采样 token IDs，避免 `decode → encode` 边界漂移与 logprob 失位 | [基础卡](d01-4-tito-token-continuity.md) | [L2 精读](../mechanisms/tito-token-continuity/README.md) |
| D01-5 | `#4` | **Server Mode / 独立推理服务化** | 把推理引擎拆成常驻 HTTP 服务，使各条慢速/多轮请求异步推进互不阻塞 | [基础卡](d01-5-server-mode.md) | — |
| D01-6 | `#5` | **沙箱编排、限流与排障** | 外接沙箱后端做并发限流、探活与销毁，并把基建故障剔除不计为负样本 | [基础卡](d01-6-sandbox-orchestration.md) | — |
| D01-7 | `#15` | **推理路由演进：PD 分离 / 自适应并发** | 将算力密集 Prefill 与带宽密集 Decode 拆池接力，随积压动态调在途上限 | [基础卡](d01-7-pd-disaggregation-and-routing.md) | — |

## Domain 02 · 异步调度、缓冲与长尾治理（3 项）

| 编号 | 清单 | 机制 | 最基本原理（一句话） | L1 基础卡 | L2 源码精读 |
| :-: | :-: | :--- | :--- | :--- | :--- |
| D02-1 | `#6` | **全异步解耦与 Staleness 控流** | 解除训推同步等待，按策略版本差 `max_staleness` 控陈旧样本上限 | [基础卡](d02-1-fully-async-and-staleness.md) | — |
| D02-2 | `#7` | **长尾中断续跑（Partial Rollout / Abort）** | 主动抢占超长尾任务并保留前缀/部分结果，下一窗口续跑完剩余部分 | [基础卡](d02-2-partial-rollout-abort.md) | — |
| D02-3 | `#8` | **独立异步缓冲队列（TransferQueue）** | 用有界队列/分区存储平滑生产消费速率，满时反压、空时唤醒并按批交付 | [基础卡](d02-3-transfer-queue.md) | [L2 精读](../mechanisms/transfer-queue/README.md) |

## Domain 03 · 训练打包与训推一致性（7 项）

| 编号 | 清单 | 机制 | 最基本原理（一句话） | L1 基础卡 | L2 源码精读 |
| :-: | :-: | :--- | :--- | :--- | :--- |
| D03-1 | `#18` | **Remove Padding / 变长序列打包** | 去掉无效 pad 把长短样本紧拼一维流，靠 `cu_seqlens` 隔开各样本注意力 | [基础卡](d03-1-sequence-packing.md) | — |
| D03-2 | `#16` | **On-Policy Distillation（OPD）** | 让学生实时采出轨迹后由强教师逐位置打分，提供密集逐 token KL 监督 | [基础卡](d03-2-on-policy-distillation.md) | — |
| D03-3 | `#19` | **MoE 路由重放（R2 / R3）** | 录下前向选中的 Top-K 专家索引并在训练前向重放，防止边界路由翻转 | [基础卡](d03-3-moe-routing-replay.md) | — |
| D03-4 | `#9` | **训推分布对齐（Mismatch / TIS / MIS / TOP）** | 持续对账两端 logprob 偏差，并用截断重要性采样压住极端概率比 | [基础卡](d03-4-train-infer-mismatch.md) | — |
| D03-5 | — | **RL 专用融合 Kernel** | 在 SRAM 分块融合 `lm_head` 与 `logprob/entropy/KL`，避免物化大词表 logits | [基础卡](d03-5-fused-rl-kernels.md) | — |
| D03-6 | `#20` | **Score Centering + 采样支撑重放** | 按截断候选子集同集合重算概率并居中组内得分，消除截断偏移与稳梯度 | [基础卡](d03-6-score-centering-sampling-replay.md) | — |
| D03-7 | — | **Shared-Prefix Packing / Tree Training** | 同组共享前缀只跑 1 次前反向，靠树形 Attention Mask 隔离各分支互看 | [基础卡](d03-7-shared-prefix-tree-training.md) | — |

## Domain 04 · 权重同步与低精度闭环（4 项）

| 编号 | 清单 | 机制 | 最基本原理（一句话） | L1 基础卡 | L2 源码精读 |
| :-: | :-: | :--- | :--- | :--- | :--- |
| D04-1 | — | **NIXL / CUDA IPC / P2P 零拷贝权重传输** | 同机 IPC / 跨机 RDMA 直接搬运 GPU 显存权重，绕开磁盘与 CPU 中转 | [基础卡](d04-1-nixl-ipc-weight-sync.md) | — |
| D04-2 | — | **FP8 / NVFP4 / QAT 训推低精度闭环** | 由训练端导出量化权重与 scale（护住敏感层），推理端原样加载防分布漂移 | [基础卡](d04-2-fp8-fp4-qat-loop.md) | — |
| D04-3 | `#10` | **LoRA 在线发布 / Multi-LoRA RL** | 冻结底座常驻显存，仅轻量推送数十 MB LoRA 热切换或同机多策略并发 | [基础卡](d04-3-lora-online-serving.md) | — |
| D04-4 | `#21` | **增量/差分权重同步（Delta / DTE / DCS）** | 单步更新参数变动极少，在既有基线上只传稀疏增量并原地覆写还原新权重 | [基础卡](d04-4-delta-weight-sync.md) | [L2 精读](../mechanisms/delta-weight-sync/README.md) |

## Domain 05 · 执行引擎、资源拓扑与服务化（4 项）

| 编号 | 清单 | 机制 | 最基本原理（一句话） | L1 基础卡 | L2 源码精读 |
| :-: | :-: | :--- | :--- | :--- | :--- |
| D05-1 | — | **FSDP2 / TorchTitan / DTensor 后端** | 用 PyTorch 原生 `DTensor + DeviceMesh` 统一表达切分，降新模型适配成本 | [基础卡](d05-1-fsdp2-torchtitan-backend.md) | — |
| D05-2 | `#11` | **Tinker API / 训练服务化接口** | 将训练与采样集群抽象为远程原语，让研究代码屏蔽底层分布式调度细节 | [基础卡](d05-2-tinker-training-api.md) | — |
| D05-3 | — | **CPU / Disk Offload & 训推共享 GPU** | 卡数有限时按时间片轮流住，推理前把优化器腾挪到内存/磁盘让出 KV 显存 | [基础卡](d05-3-offload-and-colocation.md) | — |
| D05-4 | — | **Megatron-Bridge + QSA / Chunked Loss** | 自动化互转 HF 与 Megatron 权重格式，并用稀疏注意力与分块算损压峰值显存 | [基础卡](d05-4-megatron-bridge-adapter.md) | — |

## Domain 06 · 多模态与全模态扩展（1 项）

| 编号 | 清单 | 机制 | 最基本原理（一句话） | L1 基础卡 | L2 源码精读 |
| :-: | :-: | :--- | :--- | :--- | :--- |
| D06-1 | — | **VLM / Omni 全模态 RL 训练闭环** | 将像素、网格元数据与图像占位区间保真传到训练端，重建一致视觉-文本前向 | [基础卡](d06-1-multimodal-vlm-omni.md) | — |

## Domain 07 · 千卡稳定性、容错与可观测性（4 项）

| 编号 | 清单 | 机制 | 最基本原理（一句话） | L1 基础卡 | L2 源码精读 |
| :-: | :-: | :--- | :--- | :--- | :--- |
| D07-1 | `#12` | **Straggler 诊断与弹性容错恢复** | 逐 rank/阶段耗时画像找出慢卡与坏节点，局部隔离恢复或迁移在途请求 | [基础卡](d07-1-straggler-fault-tolerance.md) | — |
| D07-2 | `#13` | **实验复现与全链路 Trace / 可观测性** | 绑定 Trace/Witness ID 录下全程输入与版本证据，支持低分反查与确定性重放 | [基础卡](d07-2-repro-and-trace.md) | — |
| D07-3 | `#14` | **自动化评估体系（Eval / Verifier / Judge）** | 把测试/打分拆至独立异步 Verifier 服务，严分“答错”与“基建故障” | [基础卡](d07-3-automated-eval.md) | — |
| D07-4 | `#17` | **In-Flight Rollout Checkpoint / Rollback** | 持久化在途前缀与状态快照，使 worker 意外崩溃重启后从断点恢复不重来 | [基础卡](d07-4-inflight-rollout-recovery.md) | — |
