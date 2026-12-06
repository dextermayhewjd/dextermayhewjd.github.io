# Agent Sandbox Harness · 交流历史

[专题导航](README.md) · [机制主文](agent-sandbox-harness-mechanism.md) · [设计取舍](implementations/README.md) · [上层专题决策日志](../../flow.md)

这份记录从当前会话中与 #1 有关的前置讨论开始，按消息发生顺序保存用户原话、用户贴出的 Gemini 稿件、助手进度与答复。时间使用 America/Los_Angeles。消息按原文展示，保留当时的函数名、语音转写、图稿、路径和版本；具体落盘以当时的执行回执为准。

## 回看顺序

- [从岗位清单和固定版本证据确定阅读对象](#origins)
- [第一次讨论 Harness、工具环境及总表入口](#reading-entry)
- [划分 TITO、两轮母场景与原子机制，安排 #1 试点](#scope)
- [先查九仓与 Harbor，再核对清理和超时归属](#evidence)
- [从 Slime、verl 两个锚点到四篇细读与三道分水岭](#implementations)
- [沙箱框住谁，Adapter、工作区和工具实例活多久](#sandbox)
- [任务判定、轨迹出口、终局奖励与流式交付](#delivery)
- [讨论主图、九仓速查与三个设计选择](#mechanism-map)
- [机制怎样提纯，仓库覆盖与专题文件怎样分工](#learning)
- [区分原理页和设计页，确认合并两张图并删除 01–04](#design-split)
- [校正 verl 远端沙箱泳道，审阅并替换最终机制主文](#swimlanes)
- [将本专题对话落实为历史记录](#archive)

## 最后确认的改动

- 整理材料时先采集固定版本证据。Slime 与 verl 的泳道围绕同一个工具观察 `4` 对齐，Slime 的工作区与 Adapter 会话、verl 的框架循环与远端沙箱各有明确边界。
- 原理页采用两张泳道图、两棵短函数树和一个折叠的 Slime 源码片段。设计选择、跨仓表和排障入口集中在设计页。
- 01–04 四篇旧单线页在用户确认后删除。verl 的状态转换图并入分水岭一，Miles / SkyRL 的返回字段图并入分水岭三。最终主文替换时专题仍登记为 `draft`。

## 按时间保存的消息

<a id="origins"></a>

### 从岗位清单和固定版本证据确定阅读对象

#### 001 · 用户 · 2026-12-04 15:28:44

````text
这些是通过推荐模型挖掘出来的一些特点，那么你觉得放在哪里会比较合适呢？
 一、9/9 与 8/9 强收敛：几乎所有框架都已落地的“行业标配”                                                                                                                        
                                                                                                                                                                                 
  1. 外部 Agent Harness / 沙箱与工具环境 (agent_sandbox_harness) — 9/9 仓核心合入                                                                                                
      • 从单轮 QA 转向多轮代码/工具环境交互（如沙箱执行、外部黑盒 Agent 接入），是当前所有框架 100% 覆盖的入口能力。                                                             
  2. VLM / Omni 全模态 RL 闭环 (multimodal_vlm_omni_rl) — 9/9 仓核心合入                                                                                                         
      • 涵盖多图动态分辨率打包、M-RoPE 位置编码与图像占位符 token 对齐，9 个框架全部已合入主线。                                                                                 
  3. FP8 / NVFP4 / QAT 训推统一低精度闭环 (fp8_fp4_qat_low_precision) — 8/9 核心合入（9/9 命中，扩散仅 91 天）                                                                   
      • 关键不在“推理端单独量化”，而在于训练端导出量化表示、推理端原样加载（同时隔离 Router/Norm 等敏感层），否则单边量化引入的隐性分布漂移会直接把 RL 训崩。                    
  4. On-Policy Distillation（OPD / 多教师实时蒸馏）(on_policy_distillation_opd) — 8/9 核心合入（9/9 命中，扩散仅 67 天，全榜最快）                                               
      • 解决长程任务 0/1 终局奖励过于稀疏的问题：让学生实时采样轨迹，教师模型旁路逐 token 给出 logprob 监督（难点在教师/学生异构拓扑与教师推理吞吐瓶颈）。                       
  5. 全异步解耦与 Staleness 控流 (fully_async_and_staleness) — 8/9 核心合入                                                                                                      
      • 训练与推理不再同步阻塞，靠 max_staleness 控制样本陈旧度，避免异步过头导致 Off-Policy 训崩。                                                                              
  6. Remove Padding / 变长序列打包 (sequence_packing_varlen) — 8/9 核心合入                                                                                                      
      • 去掉 Padding 并叠加 Ulysses/Ring-Attn Context Parallel（CP）与 cu_seqlens 切分，直接决定 64K–128K 长轨迹的训练吞吐与 loss 归一化正确性。                                 
  7. Rollout 投机解码 / MTP 加速 (speculative_decoding_rollout) — 8/9 核心合入（9/9 命中）                                                                                       
      • 针对 RL 中耗时占比最高的 Rollout 生成阶段，普遍引入 MTP / Speculative Decoding 压低生成延迟。                                                                            
  8. FSDP2 / TorchTitan / DTensor 现代 PyTorch 后端 (fsdp2_torchtitan_backend) — 8/9 核心合入                                                                                    
      • 除了 Megatron，各家集体向 PyTorch 原生 FSDP2 / DTensor 后端收敛，降低模型适配与并行切分维护成本。                                                                        
  
  ──────
  二、7/9 强收敛：决定“能不能训稳、省不省显存/算力”的深水区机制                                                                                                                  
  
  9. MoE 路由重放（R2/R3）(moe_routing_replay_r2_r3) — 7/9 核心合入（8/9 命中）                                                                                                  
      • 即使权重完全一致，推理与训练因 Batch 非确定性、融合算子或 FP8 舍入也会导致 MoE Top-K 专家路由翻转；必须记录推理时选中的专家路由并在训练端重放。                          
      • 常配套 训推分布对齐（TIS / MIS / TOP）（train_infer_mismatch_tis_top，5/9 核心合入 / 7/9 命中），用截断重要性采样修正数值偏差。                                          
  10. 长尾中断续跑（Partial Rollout / Abort）(partial_rollout_abort) — 7/9 核心合入                                                                                              
      • 不等最慢长尾轨迹跑完，抢占中断并保存前缀/KV 状态，权重更新后带着版本追踪（per-token version）继续跑完。                                                                  
  11. Prefix Cache 与会话亲和路由 (prefix_cache_session_affinity) — 7/9 核心合入（8/9 命中）                                                                                     
      • 多轮 Agent 连续请求时通过 Session Affinity 将同一会话路由到同一推理实例，最大化复用多轮历史文本/视觉 KV Cache。                                                          
  12. LoRA 在线发布 / Multi-LoRA RL (lora_online_serving_rl) — 7/9 核心合入（8/9 命中，扩散仅 91 天）                                                                            
      • 轻量同步适配器，工程难点在于多轮会话中途发新版 LoRA 时的会话绑定（Session Binding）以及多版本并存时的引用计数安全回收。                                                  
  
  ──────
  三、5–6/9 但被列为“关键暗礁 / 新兴基础设施底座”的内容                                                                                                                          
  
  13. TITO / Token 级轨迹连续性 (tito_token_continuity) — 5/9 核心合入（6/9 命中）                                                                                               
      • 多轮对话不把 token decode 成文本再 re-encode，而是直接保留原始 token IDs 与采样 logprobs，避免 <think> 标签丢失、Tool JSON 改写、BPE 跨轮合并漂移和压缩回滚的 loss_mask  
      错位（目前是 00-repo-reading/topics/post-training-infra/comparison/core-mechanisms-reading-map.md 中的高优先级“八大核心暗礁”之一）。                                       
  14. Server Mode 独立推理服务化 (server_mode_rollout) — 5/9 核心合入（8/9 命中）                                                                                                
      • 将推理引擎拆成独立常驻服务，解耦控制面与推理实例生命周期。                                                                                                               
  15. Straggler 诊断与弹性容错恢复 (straggler_fault_tolerance) — 5/9 核心合入（6/9 命中）                                                                                        
      • 千卡集群长周期训练不塌缩的运维底盘（慢节点定位、故障时间线、局部恢复）。                                                                                                 
  16. Tinker API / 训练服务化接口 (tinker_training_service_api) — 4/9 核心合入                                                                                                   
      • 以 skyrl（447 PRs）、miles、areal、verl 为代表，把后训练能力抽象为标准化的训练服务 API。                                                                                 
  
  ──────
  一句话总结：                                                                                                                                                                   
  如果把 Weight / Delta / Transfer 看作解决 “训推之间参数和数据怎么快而准地搬运”，那么这批框架集体发力的另外四根支柱分别是：                                                     
  
  1. 数据与轨迹保真：TITO + Agent Harness/沙箱 + VLM 多模态闭环                                                                                                                  
  2. 异步与长尾吞吐：Fully Async + Staleness + Partial Rollout + Prefix Cache 亲和 + 投机解码/MTP + Sequence Packing                                                             
  3. 训推数值与路由对齐：MoE R2/R3 + TIS/MIS/TOP + FP8/NVFP4 训推统一闭环                                                                                                        
  4. 新型训练范式与服务化：OPD 在线蒸馏 + 在线 Multi-LoRA + FSDP2/DTensor + Straggler 容错
````

#### 002 · 助手进度 · 2026-12-04 15:28:46

````text
我先看 `post-training-infra` 里已有的横向比较、推荐结果和阅读地图，确认这批特点放在哪一层最容易查找和回溯。
````

#### 003 · 助手回复 · 2026-12-04 15:28:57

````text
我建议放在 **`00-repo-reading/topics/post-training-infra/comparison/mechanism-overview.md`**，标题叫 **《九个后训练框架都在解决哪些工程问题？》**。在专题首页的简介之后、`Trajectory Management` 之前加一个入口。这样第一次进来的人可以先看整体，再沿自己关心的问题进入具体组件。[专题首页](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md)

值得单开这一页，是因为现有材料已经有两个明确用途。收敛报告能查“哪些仓库出现了这个机制、对应哪个 PR”，八大核心机制地图能查“哪些实现细节值得深入读”。你这份整理补上了中间那个问题：**一次后训练从 Agent 发起请求到训练端更新权重，沿途会遇到哪些工程问题，各家分别在解决哪一段？** [收敛报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/comparison/05_convergence_vs_divergence.md) · [核心机制阅读地图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/comparison/core-mechanisms-reading-map.md)

**正文建议按工程问题分组，把 9/9、8/9 等覆盖数放在每项旁边。** 这样 TITO 虽然只有 5/9 核心合入，读者在追踪“Agent 的输出如何成为训练样本”时，仍会在最相关的位置看到它。

| 读者沿主线会问什么 | 放在这里的机制 |
|---|---|
| Agent 怎样与环境交互，交互结果怎样成为可训练的轨迹？ | Agent Harness / 沙箱、TITO、VLM / Omni 多模态闭环 |
| Rollout 怎样持续供给样本，长尾请求和旧版本样本怎样处理？ | Fully Async / Staleness、Partial Rollout、Prefix Cache / 会话亲和、投机解码 / MTP |
| 轨迹到了训练端，怎样组成 batch、分布到设备并获得监督？ | Sequence Packing、FSDP2 / DTensor、OPD |
| 新策略怎样交给推理端，训推之间的行为偏差怎样控制？ | 接回已有的 Weight / Delta / Transfer，再串起在线 LoRA、FP8 / NVFP4 / QAT、MoE 路由重放和 TIS / MIS / TOP |
| 训练和推理怎样作为长期运行的服务对外提供能力？ | Server Mode Rollout、Tinker 训练 API、Straggler 诊断与故障恢复 |

这个分法有两处比原来的“四根支柱”更方便接续源码。**Sequence Packing** 直接接在“轨迹交给训练端”之后，读者可以顺着一条样本追到 batch 边界和 loss mask。**在线 LoRA** 接回已有的权重发布专题，再从“新适配器何时可用”追到“进行中的会话继续绑定哪个版本”。这两个交接点都能自然引出下一篇具体材料。[轨迹管理](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/trajectory-management/README.md) · [Delta Weight Sync 专题](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/comparison/delta-weight-sync-deep-dive.md)

落笔时我会把“行业标配”收紧为 **“本轮九仓样本中的高覆盖机制”**。例如，多模态类别的 9/9 可以写在概览里，M-RoPE、动态分辨率和图像占位符对齐则挂到有对应证据的框架下面。OPD 的 67 天也应写全为“第一个到第四个仓库出现核心合入的间隔”。这样既保留推荐模型挖出的信号，也让读者知道每个数字具体支持什么判断。[跨框架扩散矩阵](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/comparison/05_diffusion_matrix.md)
````

#### 004 · 用户 · 2026-12-04 23:08:20

````text
🔴 第一档：直接命中的核心区（重点啃透）                                                                                                                                        
                                                                                                                                                                                 
   对应 Domain                       │ 需要重点了解的具体机制                             │ 对应 JD 里的原话
  ───────────────────────────────────┼────────────────────────────────────────────────────┼──────────────────────────────────────────────────────────────────────────────────────
   Domain 01Rollout 与轨迹样本构建   │ · 外部 Agent Harness / 沙箱 / 工具环境（9/9）·     │ 职责
                                     │ TITO / Token 级连续轨迹（5/9）· Prefix Cache       │ 2/3：「统一封装模型调用、工具调用、任务执行、上下文管理、结果收集和评估逻辑」职责
                                     │ 与会话亲和路由（7/9）· Server Mode /               │ 4：「并发、链路和行为一致性」加分项 2：「Agent 框架、AI Coding CLI、RL
                                     │ 独立推理服务化（5/9）                              │ 环境或评测框架」
   Domain 02异步调度、缓冲与长尾治理 │ · 全异步解耦与 Staleness 控流（8/9）· 长尾中断续跑 │ 职责 4：「解决实际运行中的并发、资源、链路问题，保障实验流程高效执行」(多轮 Agent
                                     │ Partial Rollout / Abort（7/9）· TransferQueue /    │ 工具调用长尾极严重，这是核心吞吐瓶颈)
                                     │ ReplayBuffer（6/9）                                │
   Domain 07稳定性、容错与可观测性   │ · Straggler 诊断与弹性容错恢复（5/9）              │ 职责 2/4 & 要求 5：「日志 Trace、性能与稳定性治理、实验复现、问题追踪」
                                                                                                                                                                                 
  │ 你手头最强的现成弹药：你已经整理好的 00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/README.md（沿 Claude CLI 两次请求对照 Slime / Dressage      
  │ 的首轮采集、次轮历史查找、上下文压缩分支与 loss_mask 样本导出）100% 精准命中这个岗位最核心的难点。                                                                           
  ──────                                                                                                                                                                         
  🟡 第二档：懂原理 + 讲得清“训推交接边界”即可（对应职责 5 & 要求 4）                                                                                                            
                                                                                                                                                                                 
  • Domain 03（训练打包与训推一致性）：                                                                                                                                          
      • 要懂：训推分布对齐（Mismatch / TIS / MIS / TOP） + MoE 路由重放（R2/R3）（能讲清“为什么模型一样、框架采出的轨迹拿去训会出现行为/概率不一致”，直接呼应职责 4              
      的行为一致性）+ On-Policy Distillation（OPD）（解决长程 Agent 稀疏奖励的新范式，呼应职责 5）+ Sequence Packing（知道变长多轮轨迹怎么打包送进训练）。                       
      • 不必深钻：RL 专用融合 Kernel（TileLang/Triton/NVFP4）。                                                                                                                  
  • Domain 05（引擎与服务化）：                                                                                                                                                  
      • 要懂：Tinker API / 训练服务化接口（Agent 框架侧如何通过清晰接口与后端训练引擎解耦，呼应职责 2/3）。                                                                      
      • 了解即可：FSDP2 / TorchTitan / DTensor。                                                                                                                                 
  • Domain 01 里顺带了解：投机解码 / MTP（知道它能加速长轨迹 Rollout 即可）。                                                                                                    
  ──────                                                                                                                                                                         
  🟢 第三档：果断做减法（知道一句话原理即可，不要花大时间）                                                                                                                      
                                                                                                                                                                                 
  • Domain 04（权重同步与低精度闭环）：NIXL/IPC/P2P、FP8/NVFP4 QAT 偏底层训练引擎与通信组职责。                                                                                  
      • 你已经沉淀了 00-repo-reading/topics/post-training-infra/mechanisms/delta-weight-sync/README.md，面试时用来证明“懂训练全链路”已经绰绰有余；另外 Multi-LoRA                
      的会话绑定（Session Binding） 与多轮 Agent 状态管理有关，顺带了解概念即可。                                                                                                
  • Domain 06（VLM / Omni 多模态）：这份 JD 未要求多模态，现阶段直接跳过。                                                                                                   
这个是 Gemini 给出的答案，请参考，并与你的答案做结合。
````

#### 005 · 助手回复 · 2026-12-04 23:08:33

````text
结合 Gemini 的分档和这份 JD，我建议保留 **Domain 01、02、07 优先**的大方向，再把“重点啃透”具体到一条任务链：**接入一个 Agent 策略 → 并发执行模型和工具调用 → 保存上下文与轨迹 → 评估结果 → 导出训练样本 → 根据 Trace 定位失败。** 这条链覆盖岗位职责 1–4，也能自然接到职责 5 的 RL 训练。

我和 Gemini 的主要差别在**阅读深度**。它把 Prefix Cache、Partial Rollout 和弹性恢复整体列入第一档。我会把这些机制里 **Agent 框架必须负责的行为**放进第一档，把推理引擎和分布式训练内部的优化放到后面。按这个边界，整张表可以这样取舍。[专题能力矩阵](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:15)

| 优先级 | README 中要看的内容 | 针对岗位，读到什么程度 |
|---|---|---|
| **第一档 · Agent 执行与轨迹** | **Domain 01** 的 Agent Harness / 沙箱 / 工具环境、TITO、Server Mode，以及会话亲和的框架侧行为 | 能跟完一次两轮工具任务。指出模型请求由谁发起、工具结果如何进入下一轮、历史由谁保存、上下文压缩后导出什么样本。模型服务超时或换实例时，能说明任务状态从哪里恢复。 |
| **第一档 · 异步调度与长尾** | **Domain 02** 的异步队列、全异步解耦与 Staleness、Partial Rollout / Abort | 重点读队列满、消费者变慢、任务取消三种情况。能区分 **Python 任务取消、远端生成中止、已执行工具的副作用**。再追一个 RL 特有问题：样本由哪版策略生成，跨版本续跑后怎样判断它还能否用于训练。 |
| **第一档 · 诊断与恢复** | **Domain 07** 的 Straggler 诊断与弹性容错 | 给定“这批任务突然变慢”，能沿同一任务的 Trace 分出排队、模型推理、工具执行和结果写入的耗时，再结合 Pod 事件、重启记录或资源指标验证原因。千卡训练局部恢复可以后读。 |
| **第二档 · 从样本进入训练** | **Domain 03** 的 Sequence Packing、训推分布对齐、OPD；MoE 路由重放作为对齐实例 | 顺序建议是 **先样本，再偏差，再算法扩展**。先讲清哪些 token 参与 loss；再区分策略版本过旧与同版本训推数值差异；最后用 OPD 说明接入教师监督时框架要增加哪些调用和字段。MoE 重放理解其针对的偏差即可。 |
| **第二档 · 服务接口与策略发布** | **Domain 05** 的 Tinker API；**Domain 04** 的 Delta Weight Sync、Multi-LoRA 的版本与会话绑定 | 能说明训练请求如何提交和取结果，以及新策略发布后，进行中的会话用哪一版、失败轨迹如何追溯。Delta 先掌握训练端与推理端的交接，LoRA 先掌握会话中途换版本会带来什么问题。 |
| **第三档 · 后端专项** | 投机解码 / MTP、Prefix Cache 的 KV 实现、RL 融合 Kernel、NIXL / IPC / P2P、FP8 / NVFP4 / QAT、FSDP2 / TorchTitan / DTensor；VLM / Omni 按项目需要选读 | 对前几项，能说出它优化的是生成延迟、显存、传输还是训练吞吐就够了。JD 没有点名多模态，有视觉 Agent 项目时再展开 VLM。 |

**按你现有材料，我建议第一篇读 Trajectory Management。** 它用同一个 Claude CLI 的两次请求对照 Slime 和 Dressage，正好能回答三个连续问题：**第一轮留下什么？第二轮从哪里找回历史？压缩以后，实际交给训练端的是什么？** 能沿真实数据讲清这三次交接，比逐个背 Harness、TITO、Prefix Cache 的定义更贴近岗位。材料已经整理好，准备面试时值得检验的是自己能否沿其中一个实现独立讲完。[Trajectory Management 精读](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/README.md)

**两份分档合起来，还要给“自动化评估与实验复现”留出第一档的时间。** JD 反复提到策略接入、评估逻辑、验证机制和复现，矩阵对这一块着墨较少。最值得准备的例子是：同一个工具任务跑了两次，一次模型给错答案，一次工具超时。你能否说明 evaluator 分别怎样判定、结果中保留哪些证据、哪个失败适合重试，以及回查时如何找回当时的输入、策略版本和工具环境？这个例子同时覆盖评估接口、Trace、稳定性和实验复现。

所以，如果现在要在 **继续深挖 Delta** 和 **把 Agent 主链走通**之间分配时间，我会先选后者：**Trajectory Management → 异步队列与取消 → Trace、评估与复现 → 训推版本交接**。到最后一环再回看 Delta，届时你带进去的是一个具体问题：**这条轨迹究竟由哪一版策略生成，我如何证明？**
````

#### 006 · 用户 · 2026-12-04 23:08:52

````text
我目前已经读过《只是 RTrayMajinage》，下一个我需要读什么？
````

#### 007 · 助手进度 · 2026-12-04 23:08:58

````text
我按你刚读过《Trajectory Management》来理解这个标题。我会用 `repo-reading-order` 的选读方法，只读核对现有材料，找一个能接住上一章结果的具体入口。
````

#### 008 · 助手回复 · 2026-12-04 23:09:18

````text
读完《Trajectory Management》，**下一篇建议读《straw 队列调度与腾讯混元岗位》里的“任务领取与归还”**。它对应表中 **Domain 02 的异步队列与长尾续跑**。[打开阅读入口](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/repositories/slime/slime后续阅读顺序/straw-queue-jd-assessment-2026-10-28.md:25)

上一篇跟的是**同一个 Agent 的两次模型请求**，看第一轮留下什么、第二轮怎样接回历史。这次仍然跟同一份任务，只换一个观察点：**如果 worker A 只完成了一部分，worker B 后来领到任务，它怎样知道从哪里继续？** 这个问题直接对应混元岗位里的并发处理、任务执行和行为一致性。

本轮只跟两个函数：

1. **`QueueReader.get_samples`**：看 worker A 怎样领到一组样本，以及随组拿到的 `lease`（本次领取凭据）有什么用。
2. **`QueueReader.add_samples`**：看 A 怎样把可续跑的部分结果交回去。然后回到同一个 `get_samples`，这次站在 worker B 的位置，看它领回了什么。[两个函数的阅读定位](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/repositories/slime/slime后续阅读顺序/straw-queue-jd-assessment-2026-10-28.md:57)

**读到能画出“A 领取 → 产生部分结果 → 归还 → B 重新领取”，并说清 B 接到哪份数据，这一轮就够了。** 你之前的 Slime Step 013 已经记录过“完成的结果怎样交给消费者”。这里新增的是“**尚未完成的任务怎样交给另一个执行者**”，正好接着往前走。[Step 013 的已有记录](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/repositories/slime/topics/02-rollout-reward/steps/step-013-completed-group-handoff/README.md)
````

#### 009 · 用户 · 2026-12-04 23:14:15

````text
请根据之前阅读的内容，判断下一个 Post Training Infra 的功能和机制需要掌握哪些内容。
````

#### 010 · 助手回复 · 2026-12-04 23:14:23

````text
基于你已经读过《Trajectory Management》，我建议下一项选 **Post Training Infra · Domain 02 的「独立异步缓冲队列（TransferQueue / ReplayBuffer）」**。这一轮的核心问题是：**多条 Agent 任务各自按不同速度推进时，框架怎样交接已完成的样本，并保留尚未完成的工作？** [专题矩阵中的对应条目](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:31)

这个选择接得上你已有的两段阅读。《Trajectory Management》跟的是**一条轨迹内部**，从模型请求、工具结果、历史查找到样本导出。Slime Step 013 又跟过**已完成的一组结果**怎样进入 `output_queue`，再被上层取走。接下来最值得补的是：**当多个 worker 并发执行，尤其是某组只完成了一半时，任务归谁、结果放哪、下一位执行者拿到什么。** [轨迹管理](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/README.md) · [已完成结果的交接](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/repositories/slime/topics/02-rollout-reward/steps/step-013-completed-group-handoff/README.md)

| 需要掌握的内容 | 读完后能够回答的问题 |
|---|---|
| **① 队列两端和数据单位** | 当前看到的是待执行任务、可续跑的部分结果，还是已完成样本？谁写入，谁取走？任务领取队列和结果缓冲队列要分别画清楚。 |
| **② 任务领取与归还** | worker A 领到一个 group 时，`lease` 标识哪一次领取？A 只完成一部分时，要交回哪些数据，worker B 才能接着做？ |
| **③ 并发与反压** | rollout 产生结果比下游消费更快时，结果积在哪里？队列满后谁等待、谁还能继续？反过来，队列为空时消费者怎样等新结果？ |
| **④ 取消、重试与重复执行** | A 已经调用了工具，却在提交结果前超时。重新领取后，哪些计算可以重做？怎样判断工具调用会不会重复产生副作用？读具体实现时，要找出框架实际保证了哪一步。 |

**具体入口先选 Slime 的 `QueueReader.get_samples` 和 `QueueReader.add_samples`。** 用同一个 group 跟一遍 **A 领取 → 生成部分结果 → 归还 → B 重新领取**。这两个函数最适合解决上表第 ② 项；第 ① 项可以接回你已有的 Step 013，对照「领任务」和「取完成结果」两条路径。这样也能避免看到 `Queue` 就把不同职责混在一起。[straw 队列的函数入口](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/repositories/slime/slime后续阅读顺序/straw-queue-jd-assessment-2026-10-28.md:57)

**下一项再接「全异步解耦与 Staleness 控流」。** 等你能说清一份样本在哪里等待、由谁取走，再加一个条件就够了：**样本排队期间，训练端已经更新了两版权重，这份样本还能不能用，由谁判断？** 这样，样本陈旧度就有了具体的数据和时间线。[Staleness 对应条目](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:29)
````

#### 011 · 用户 · 2026-12-04 23:28:50

````text
考虑将所有 mechanism 下的具体机制以及 folder 类纳入 Transfer Queue 和 Tradectory Management 的内容，按照同一种方式进行整理。将 Transfer Queue 下的各个 report 中不同的实现机制放在同一个 folder 里面。考虑将具体的 readme 作为导航，然后把核心机制的解释转化为 markdown 文件，并使用另一种方式命名。请给出你的建议方案。
在我确定之前，不要浪费实现
````

#### 012 · 用户 · 2026-12-04 23:28:54

````text
考虑将所有 mechanism 下的具体机制以及 folder 类纳入 Transfer Queue 和 Tradectory Management 的内容，按照同一种方式进行整理。将 Transfer Queue 下的各个 report 中不同的实现机制放在同一个 folder 里面。考虑将具体的 readme 作为导航，然后把核心机制的解释转化为 markdown 文件，并使用另一种方式命名。请给出你的建议方案。
在我确定之前，不要实现
````

#### 013 · 助手进度 · 2026-12-04 23:28:58

````text
我会只读查看 `mechanisms/` 的目录和各篇 README，结合现有内容给出目录、命名和迁移建议。等你确认后再实施。
````

#### 014 · 助手回复 · 2026-12-04 23:29:14

````text
我建议把 `mechanisms/` 下的每个专题统一成三层：**README 负责导航，专题根目录的一篇 Markdown 负责讲完整主线，`implementations/` 集中放不同实现机制的横向对照。** Transfer Queue 已有的九份框架报告再集中放进 `reports/`，保留逐仓源码证据。

这样整理后，你可以用两种方式查同一批材料：想知道“**几个框架怎么解决同一个问题**”，进 `implementations/`；想知道“**Miles 里到底哪个函数调用了什么**”，进 `reports/miles.md`。

### 一、目录和命名建议

```text
mechanisms/
├── README.md
├── core-mechanisms-reading-map.md
├── transfer-queue/
│   ├── README.md
│   ├── from-rollout-group-to-training-batch.md
│   ├── implementations/
│   │   ├── completed-group-buffering.md
│   │   ├── partitioned-sample-storage.md
│   │   ├── training-shard-transfer.md
│   │   └── task-leases-and-retry.md
│   └── reports/
│       ├── verl.md
│       ├── slime.md
│       ├── miles.md
│       └── …其余六份框架报告
├── trajectory-management/
│   ├── README.md
│   ├── from-model-request-to-training-sample.md
│   └── diagrams/
└── delta-weight-sync/
    ├── README.md
    ├── from-weight-update-to-rollout-policy.md
    ├── framework-comparison.md
    └── relax-reproduction-plan.md
```

**主线正文用“起点 → 终点”命名。** 三篇放在一起，文件名就能说明它们各自跟踪什么：模型请求怎样成为训练样本，完成的 rollout group 怎样进入训练 batch，训练后的权重怎样成为 rollout 使用的策略。`implementations/` 里的文件则用具体机制命名，`reports/` 里的文件用框架名命名。

### 二、Transfer Queue 最值得调整的是阅读单位

目前 `slime.md` 同时讲了本地完成队列、straw 任务归还和训练分片交付；`miles.md` 同时讲了 DataBuffer 和 ObjectStore。逐仓查调用时这个结构很好，但如果你想比较“**消费端变慢时，Slime 和 Miles 分别在哪里施加反压**”，就要自己在两份长报告之间拼出答案。[Slime 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/slime.md) · [Miles 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/miles.md)

我建议 `implementations/` 首轮放这四篇。**一个框架可以出现在多篇中**，因为同一个框架可能在不同阶段使用不同机制。

| 文件 | 这篇只回答哪个问题 | 主要对照 |
|---|---|---|
| `completed-group-buffering.md` | 一组生成完成后在哪里等？下游变慢时，谁先停下来？ | Slime `output_queue`、Miles `DataBuffer`、SkyRL 有界队列。重点比较 Slime 在接纳新任务时限流，Miles 在缓冲区满时挂起写入协程。 |
| `partitioned-sample-storage.md` | 训练字段写入分区后，消费者怎样按键、元数据或字段领取？何时清理？ | verl、Relax、NeMo-RL、ROLL。四仓都直接接入 `transfer_queue`，但取组、按列读取和释放的调用位置不同。 |
| `training-shard-transfer.md` | 一批样本已经选好后，训练 rank 收到整批、分片，还是引用？ | Slime 的 `BatchBuilder` 与 Miles 的 `RolloutExecutor` / `ObjectStore`。重点跟一次生产端写入和一次 rank 侧读取。 |
| `task-leases-and-retry.md` | 工作只完成一半时，谁拥有它？归还以后，下一位执行者拿到什么？ | Slime straw 的 lease 与 partial 归还。Miles 的 prompt 重试可作对照，明确各自保留的是哪份数据。 |

每篇都沿同一个场景写：**手上是什么数据 → 谁写 → 在哪里等 → 谁取 → 失败或消费结束后怎样处理**。正文放足以解释差异的关键调用，完整行号和固定版本链接回对应的 `reports/<framework>.md`。这样一份调用清单只需维护一次。

### 三、Trajectory Management 和 Delta Weight Sync 怎么迁

**Trajectory Management 建议先完整保留你读过的那条主线。** 现有 README 已经沿同一个 Claude CLI 的两轮请求，连续讲了首轮记录、第二轮历史查找、上下文压缩和样本导出。把这篇正文整体迁到 `from-model-request-to-training-sample.md`，新 README 用三个问题链接到正文对应小节。六张 SVG 继续由正文引用。现有 `potential-readme.md` 先保留为草稿。这个专题当前已经能在正文里直接对照 Slime 和 Dressage，首轮无需把它拆成多篇才能符合统一结构。[现有轨迹管理正文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/README.md)

**Delta Weight Sync 适合按现有内容自然拆成三份。** 原理和工程难点进入主线正文，九仓调研表进入 `framework-comparison.md`，Relax 的本地复现路线进入 `relax-reproduction-plan.md`。README 给出这三个入口，读者可以直接选择理解原理、查框架现状或看复现路线。[现有 Delta Weight Sync 正文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/delta-weight-sync/README.md)

**实施顺序建议先做 Transfer Queue**，因为它最能检验这套结构：打开 README 后，既能一跳找到“Slime 和 Miles 怎样处理积压”，也能一跳找到“Miles 的全部调用位置”。你认可这个样例后，再迁移另外两篇和顶层阅读地图。迁移时还要逐条核对旧 README 的小节链接、九份报告搬到 `reports/` 后的相对路径，以及轨迹正文的图片引用。

本轮只核对了现有目录和标题，没有创建、移动或修改文件。
````

#### 015 · 用户 · 2026-12-04 23:30:27

````text
差不多意思，但我只需要知道的内容是：在每一个文件夹下面，除了 README 之外，只需要给出 mechanism，或者说 transfer queue mechanism，而不是其他的内容。按照我的表达重新理解之后，给出对应的文件树
````

#### 016 · 助手回复 · 2026-12-04 23:30:36

````text
我理解你要的是：**每个具体机制一个文件夹，里面只放两份 Markdown**。`README.md` 负责导航，`<专题名>-mechanism.md` 负责讲机制。比如 Transfer Queue 在 verl、Slime、Miles 等框架中的实现差异和调用位置，都作为 `transfer-queue-mechanism.md` 里的小节。

```text
mechanisms/
├── README.md
├── transfer-queue/
│   ├── README.md
│   └── transfer-queue-mechanism.md
├── trajectory-management/
│   ├── README.md
│   └── trajectory-management-mechanism.md
└── delta-weight-sync/
    ├── README.md
    └── delta-weight-sync-mechanism.md
```

顶层 `README.md` 导航到各个专题；专题 `README.md` 直接链接到机制正文及其中的框架小节。以上是建议文件树，尚未改动文件。
````

#### 017 · 用户 · 2026-12-04 23:31:04

````text
但是也需要各个不同 repo 当中具体实现大概是长什么样子的，并且每个实现需要给出对应的版本号
````

#### 018 · 助手进度 · 2026-12-04 23:31:11

````text
我会只读核对 verl、Slime、Miles 三份报告对应的提交和 release tag，用它们示范怎样在两份 Markdown 的结构里保留逐仓实现和版本。
````

#### 019 · 助手回复 · 2026-12-04 23:31:20

````text
每个专题仍然只放两份 Markdown。**README 按仓库导航，机制正文按仓库讲具体实现。** 读者可以从 README 直接跳到“我关心的 repo，在这个版本里是怎么做的”。

```text
mechanisms/
├── README.md
├── transfer-queue/
│   ├── README.md
│   └── transfer-queue-mechanism.md
├── trajectory-management/
│   ├── README.md
│   └── trajectory-management-mechanism.md
└── delta-weight-sync/
    ├── README.md
    └── delta-weight-sync-mechanism.md
```

以 `transfer-queue/` 为例，**README 里直接放这张导航表**。下面三行用了已核对的真实版本，正式整理时会列全九仓。

| Repo | 实现版本 | 这一版的实现大概长什么样 |
|---|---|---|
| verl | commit `1d367a4f459a` | Agent worker 把轨迹写进 TransferQueue 分区，`ReplayBuffer` 选组，训练 worker 按元数据读取需要的列。[现有源码对照](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/verl.md) |
| Slime | commit `540ea919e45b` | 本地全异步分支由完成回调把 `(gid, group)` 写入 `output_queue`，收集器按本轮还缺的组数取走。straw 分支另有任务领取与归还路径。[现有源码对照](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/slime.md) |
| Miles | `v0.2.0` · commit `8e419cc739fb` | 生成循环把完成组交给 `DataBuffer`，训练 rollout 取够一批后，`RolloutExecutor` 把整批或分片写入 `ObjectStore`，供训练 rank 读取。[现有源码对照](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/miles.md) |

**`transfer-queue-mechanism.md` 里，每个 repo 有一个独立小节**，用同一种顺序展开：

1. **版本与启用条件**：release tag、commit，以及哪个配置或运行入口会走这条路径。
2. **实现骨架**：沿一份真实数据写出 `生产函数 → 缓冲或存储组件 → 消费函数`，标明传的是 group、tensor 字段还是引用。
3. **关键调用**：给出最短的真实源码片段，以及固定到该 commit 的文件、函数和行号。一个 repo 有多条路径时，在同一小节分别写清启用条件。

**版本按实现标注。** 我核对到 Miles 这份实现正好对应本地 tag `v0.2.0`；verl 和 Slime 的这两个提交没有对应的本地 tag，所以用 commit 精确定位。以后补同一 repo 的新版实现，也可以在该 repo 小节下并列两个版本，保留各自的调用链。

本轮仅核对版本，未改动文件。
````

#### 020 · 用户 · 2026-12-04 23:32:14

````text
我的意思是，底下还是需要有一个具体的 implementation，所谓的 reports 里面放了所有各种不同的框架对应的具体实现，即你一开始给我的目录和命名建议，但是只是把机制的这个部分转化为对应 folder 的名字加上 mechanism。
````

#### 021 · 助手回复 · 2026-12-04 23:32:25

````text
我上一版把逐仓实现也合进了机制正文，这里理解错了。按你的意思，**沿用第一版的目录分工，只调整核心机制正文的命名**。例如，Transfer Queue 的正文叫 `transfer-queue-mechanism.md`，verl、Slime、Miles 的具体实现仍各有一份文件，放在 `reports/` 下。

```text
mechanisms/
├── README.md
├── transfer-queue/
│   ├── README.md
│   ├── transfer-queue-mechanism.md
│   ├── implementations/
│   │   ├── completed-group-buffering.md
│   │   ├── partitioned-sample-storage.md
│   │   ├── training-shard-transfer.md
│   │   └── task-leases-and-retry.md
│   └── reports/
│       ├── verl.md
│       ├── slime.md
│       ├── miles.md
│       ├── relax.md
│       ├── nemo-rl.md
│       ├── roll.md
│       ├── skyrl.md
│       ├── areal.md
│       └── prime-rl.md
├── trajectory-management/
│   ├── README.md
│   ├── trajectory-management-mechanism.md
│   ├── diagrams/
│   └── reports/
│       ├── slime.md
│       └── dressage.md
└── delta-weight-sync/
    ├── README.md
    ├── delta-weight-sync-mechanism.md
    └── reports/
        └── <repo>.md
```

以 **Miles** 为例，四个入口各回答一个问题：

| 入口 | 读者能看到什么 |
|---|---|
| `transfer-queue/README.md` | 导航表。可以按实现方式选“完成组缓冲”，也可以按仓库选“Miles · v0.2.0”。 |
| `transfer-queue-mechanism.md` | 核心机制。沿一份 rollout group 讲清为什么要缓冲、由谁领取，以及怎样交给训练端。 |
| `implementations/completed-group-buffering.md` | 按**实现方式**横向看。同样遇到训练端消费变慢，Slime 在提交新任务前检查积压，Miles 在缓冲区满时挂起生产协程。 |
| `reports/miles.md` | 按**具体 repo**纵向看。以 `v0.2.0` · `8e419cc739fb` 为版本，跟完 `FullyAsyncRolloutFn → DataBuffer → RolloutExecutor → ObjectStore → 训练 rank`，给出启用条件、真实调用和固定版本源码链接。 |

统一约定是：**每个专题都有 `README.md`、`<专题目录名>-mechanism.md` 和逐仓 `reports/`。** 有值得单独横向比较的实现方式时，再设 `implementations/`。每份 repo 报告开头标注对应 commit；有精确匹配的 release tag 时一并标注。

以上是建议结构，尚未改动文件。
````

#### 022 · 用户 · 2026-12-05 00:18:24

````text
一、逐 Domain 精确优先级清单（30 项全覆盖）                                                                                                                                    
                                                                                                                                                                                 
  1. Domain 01 · Rollout 与轨迹样本构建（⭐ 第一主战场：5 项 P0）                                                                                                                
                                                                                                                                                                                 
  • 🔴 外部 Agent Harness / 沙箱 / 工具环境（9/9）：对应职责 2/3、加分项 2（统一封装工具调用、任务执行、AI Coding CLI 与环境接入）                                               
  • 🔴 沙箱编排、限流与排障（8/9）：对应职责 4、要求 3（重点看 评估/复现/沙箱主稿 中的 skyrl #1074 并发限流、miles #4150 沙箱健康监控、miles #3617 丢弃纯基础设施故障样本）      
  • 🔴 TITO / Token 级连续轨迹（5/9）：对应职责 2/4（上下文管理、结果收集、压缩/分支下的行为一致性与 loss_mask —— 你已沉淀的                                                     
  00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/README.md 是王牌）                                                                                 
  • 🔴 Prefix Cache 与会话亲和路由（7/9）：对应职责 2/4（多轮 Agent 模型调用封装时的 KV 复用与延迟优化）                                                                         
  • 🔴 Server Mode / 独立推理服务化（5/9）：对应职责 2/4（解耦推理服务与高并发 Agent 框架链路）                                                                                  
  • 🟡 推理路由演进：PD 分离 / Dynamo / 自适应并发（4/9）：只看其中的自适应并发控制（prime-rl #4403），PD 分离了解概念即可                                                       
  • 🟢 Rollout 投机解码 / MTP 加速（8/9）：偏底层推理加速，一句话了解即可                                                                                                        
                                                                                                                                                                                 
  2. Domain 07 · 稳定性、容错与可观测性（⭐ 第二主战场：4 项全 P0！）                                                                                                            
                                                                                                                                                                                 
  • 🔴 实验复现与全链路 Trace / 可观测性（8/9）：直接命中职责 1/2、加分项 3（看 评估/复现/沙箱主稿 中的 verl #2345 weave trace、areal #539/#591 session-centric tracing、relax   
  #279/#555/#484 确定性轨迹重放 + OTel、miles #4550/#4571 observer + dashboard）                                                                                                 
  • 🔴 自动化评估体系（6✅+1🚧）：直接命中职责 1/2/3（miles #1740 全异步评估三模式、prime-rl #4210/#3471、skyrl #171/#2174、slime #2161 可插拔评分协议、roll #364 LLM-as-Judge） 
  • 🔴 In-Flight Rollout Checkpoint / Rollback & 前缀恢复（4/9）：直接命中职责 1/4（长程多轮 Agent 跑一半挂掉时的断点恢复与原地回滚，看 盲区聚类主稿 中的 prime-rl #4456、nemo-rl
  #4506、slime #2427/#2482、relax #705）                                                                                                                                         
  • 🔴 Straggler 诊断与弹性容错恢复（5/9）：直接命中职责 4、要求 5（长尾卡死任务定位与稳定性治理）                                                                               
                                                                                                                                                                                 
  3. Domain 02 · 异步调度、缓冲与长尾治理（⭐ 第三主战场：2 项 P0）                                                                                                              
                                                                                                                                                                                 
  • 🔴 全异步解耦与 Staleness 控流（8/9）：对应职责 4/5（高并发 Agent 采样与训练解耦、控陈旧度）                                                                                 
  • 🔴 长尾中断续跑（Partial Rollout / Abort）（7/9）：对应职责 4（避免最慢一条多轮 Agent 轨迹拖垮整批实验效率）                                                                 
  • 🟡 独立异步缓冲队列（TransferQueue / ReplayBuffer）（6/9）：懂轨迹采集完如何经缓冲队列交付训练即可                                                                           
                                                                                                                                                                                 
  4. Domain 03 · 训练打包与训推一致性（懂“一致性与新范式”，跳过算子：0 项 P0、4 项 P1）                                                                                          
                                                                                                                                                                                 
  • 🟡 训推分布对齐（Mismatch / TIS / MIS / TOP）（5/9）：呼应职责 4 的「行为一致性」                                                                                            
  • 🟡 Score Centering + Bounded Sampling-Support Replay（5/9）：呼应职责 4/5（前沿加分：top-k/top-p 截断采样下的行为与概率对齐）                                                
  • 🟡 On-Policy Distillation（OPD）（8/9）：呼应职责 5（推进新 Agent 稀疏奖励训练范式落地）                                                                                     
  • 🟡 MoE 路由重放（R2/R3）（7/9）：懂为什么推理与训练会出现隐性行为漂移即可                                                                                                    
  • 🟢 跳过减负：Remove Padding / 变长序列打包、Shared-Prefix / Tree Training、RL 专用融合 Kernel                                                                                
  
  5. Domain 05 · 执行引擎、资源拓扑与服务化（0 项 P0、1 项 P1）                                                                                                                  
  
  • 🟡 Tinker API / 训练服务化接口（4/9）：对应职责 2/3（Agent 框架通过标准接口解耦调用训练侧）                                                                                  
  • 🟢 跳过减负：FSDP2 / TorchTitan / DTensor、CPU/Disk Offload & 共享 GPU、Megatron-Bridge                                                                                      
  
  6. Domain 04 · 权重同步与低精度闭环（0 项 P0、1 项 P1）                                                                                                                        
  
  • 🟡 LoRA 在线发布 / Multi-LoRA RL（7/9）：只看其中的多轮会话绑定（Session Binding），贴合 Agent 上下文管理                                                                    
  • 🟢 跳过减负：Delta Weight Sync（你已精读                                                                                                                                     
  00-repo-reading/topics/post-training-infra/mechanisms/delta-weight-sync/README.md，直接当全局视野加分项用，不必再花时间）、NIXL/IPC/P2P、FP8/NVFP4 QAT                         
  
  7. Domain 06 · 多模态与全模态扩展（0 项 P0）                                                                                                                                   
  
  • 🟢 跳过减负：VLM / Omni（此 JD 未涉及多模态）  
这里是 Gemini 整理出来的内容，请考虑一下你和他给出的优先级的异同。
````

#### 023 · 助手回复 · 2026-12-05 00:18:39

````text
我和 Gemini 对**主攻方向**的判断一致：这份岗位最值得投入的是 **Domain 01 的 Agent 执行、Domain 07 的评估与可观测性、Domain 02 的异步调度**。分歧主要在两点：哪些机制值得第一轮沿源码读透，以及一个机制里应该读到哪一层。

按 Gemini 的 🔴 和我上一轮的「第一优先」对齐，**Gemini 列了 11 项，我列了 9 项，有 8 项完全一致**。Gemini 多列了 **Prefix Cache、Server Mode、In-Flight Checkpoint**；我多列了 **独立异步缓冲队列**。

### 双方一致的 8 项

| Domain | 共同列为第一优先的机制 | 为什么对岗位关键 |
|---|---|---|
| **01** | **外部 Agent Harness / 沙箱 / 工具环境**、**沙箱编排、限流与排障**、**TITO / Token 级连续轨迹** | 分别对应三个实际交接：怎样接入一种新 Agent，怎样让一批任务在集群里可靠执行，怎样把多轮交互原样交给训练端。[Domain 01]( /home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:15) |
| **07** | **自动化评估体系**、**实验复现与全链路 Trace / 可观测性**、**Straggler 诊断与弹性容错恢复** | 算法同学交来一个策略，框架要能给它评分；分数异常时要能查回具体调用；实验变慢时要能定位卡在模型、工具、队列还是 Pod。这三项直接对应 JD 的评估、Trace、复现和排障。[Domain 07](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:71) |
| **02** | **全异步解耦与 Staleness 控流**、**长尾中断续跑** | 前者回答“采样和训练并行时，旧样本还能不能用”；后者回答“一条工具任务拖得很久，能否中断并继续”。两者都需要同时考虑并发效率和实验行为。[Domain 02](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:27) |

### 四处分歧，我会这样定

| 机制 | Gemini | 我的取舍及原因 |
|---|---|---|
| **Domain 01 · Server Mode / 独立推理服务化** | P0 | **我会采纳一半，把服务调用边界提到 P0。** 框架怎样提交请求、关联任务 ID、处理超时，以及取消能否传到远端，都是职责 2、4 的直接工作。推理服务内部如何部署、拆分和调优，第一轮放 P1。[第 23 行](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:23) |
| **Domain 01 · Prefix Cache 与会话亲和路由** | P0 | **我保留 P1。** 你已读过 Trajectory Management，这里最值得补的是一个区别：会话历史决定第二轮模型**看到什么**，KV 缓存复用影响第二轮**算得多快**。先能解释换实例后如何恢复上下文，再按性能问题深入缓存路由。[第 21 行](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:21) |
| **Domain 07 · In-Flight Rollout Checkpoint / Rollback & 前缀恢复** | P0 | **Gemini 补出了我上一轮没有单列的重要机制。我会把恢复语义列 P0，checkpoint 内部实现列 P1。** 建议和 Domain 02 的 Partial Rollout 一起读，但用两个场景区分：调度器主动中断慢任务时，进程可能还活着；Pod 崩溃重启时，只能依靠已持久化的状态。尤其要看“工具已经执行、结果尚未登记”时怎样恢复。[第 78 行](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:78) |
| **Domain 02 · 独立异步缓冲队列** | P1 | **我坚持把缓冲与反压列 P0，把逐仓 TransferQueue API 列 P1。** JD 第一条技术要求就点名了 Asyncio 和并发。读一个具体差异就很值：Slime 在积压时暂缓接纳新任务，Miles 在缓冲区满时挂起生产协程。能指出“谁在等、谁唤醒、为什么内存不会继续涨”，比只知道轨迹经过队列交给训练端更贴近岗位。[完成组缓冲对照](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/implementations/completed-group-buffering.md) |

**其余 Domain 中，我最想调整的是 Domain 03。** Gemini 把变长序列打包放 P2，把 Score Centering / Sampling-Support Replay 放 P1。针对你当前的基础，我会优先读**变长打包的样本边界与 loss mask，列 P1**。你刚跟过一条轨迹从哪里来，接着看它和另一条轨迹拼成 batch 后，哪些 token 参与损失、注意力边界在哪里，是自然的下一层。Score Centering、采样支持集重放和 MoE 路由重放更适合在遇到具体训练偏差时深入。Domain 04–06 我基本同意 Gemini 的减法：先懂策略版本与会话绑定、训练服务接口，多模态和底层通信按项目需要投入。另有一个事实要区分：你明确说读过的是 **Trajectory Management**；Delta Weight Sync 已有材料，不能据此判断你已经精读。[Domain 03](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:35)

**落实到你下一篇读什么，我仍选 Domain 07 的「自动化评估体系」，随后接「实验复现与全链路 Trace」。** 理由是你已经能从一次工具调用跟到轨迹导出，现在最值得补的岗位主链是：**这条轨迹由谁判分？如果判错了，能否从分数追回具体的模型回复、工具结果和评估器版本？** 接着再读 Domain 02 的队列与反压，就可以把同一个例子从一次实验扩到一批并发实验。[自动化评估体系](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:77) · [实验复现与全链路 Trace](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:76)
````

#### 024 · 用户 · 2026-12-05 00:19:14

````text
给出你们都包含的内容以及给出你们都包含的内容，或者说你觉得根据他的意见之后，你做出的对应的调整最后长什么样。
````

#### 025 · 助手回复 · 2026-12-05 00:19:28

````text
**原先我和 Gemini 共同列为第一优先的是 8 项。参考它的意见后，我的最终清单是 11 项 P0、7 项 P1、12 项 P2，覆盖 README 的全部 30 项。** 这里的优先级按混元这份 JD 和你当前的阅读进度来排。

### 一、双方原先就认同的 8 项核心机制

| Domain | 共同列为 P0 的机制 | 共同理由 |
|---|---|---|
| **01 · Rollout 与轨迹样本构建** | ① 外部 Agent Harness / 沙箱 / 工具环境　② 沙箱编排、限流与排障　③ TITO / Token 级连续轨迹 | 分别对应**接入 Agent、在集群中执行任务、把多轮交互交给训练端**。 |
| **02 · 异步调度、缓冲与长尾治理** | ④ 全异步解耦与 Staleness 控流　⑤ 长尾中断续跑 | 采样与训练并行后，框架要处理**样本过旧**和**慢任务拖住整批实验**两类问题。 |
| **07 · 稳定性、容错与可观测性** | ⑥ 自动化评估体系　⑦ 实验复现与全链路 Trace　⑧ Straggler 诊断与弹性容错恢复 | 算法团队需要框架回答三个问题：**这次运行得几分，为什么得这个分，为什么这一批突然变慢？** |

### 二、我看完 Gemini 的意见后，做了哪些调整

| 机制 | 最终判断 | 具体取舍 |
|---|---|---|
| **D01 · Server Mode / 独立推理服务化** | **升为 P0** | 采纳 Gemini 的判断。重点掌握 Agent worker 怎样提交模型请求、关联任务、处理超时，以及取消怎样传到远端。这些直接属于 JD 要求的模型调用封装。 |
| **D07 · In-Flight Rollout Checkpoint / Rollback & 前缀恢复** | **补入 P0** | Gemini 补出了一个重要缺口。调度器主动中断慢任务，与 Pod 崩溃后从持久化状态恢复，是两种不同场景。重点看**哪些状态已经保存、从哪一步继续、工具副作用会不会重复**。 |
| **D02 · 独立异步缓冲队列** | **保留 P0** | Gemini 给 P1，我仍给 P0。JD 明确要求 Asyncio 和并发。你值得读透的是**谁在队列满时等待、谁唤醒、积压怎样限制**；掌握这部分无需逐个深钻九仓的 TransferQueue API。 |
| **D01 · Prefix Cache 与会话亲和路由** | **保留 P1** | Gemini 给 P0。对当前岗位，先讲清“换实例后，会话历史怎样找回、哪些 KV 需要重算”就够。你已读过轨迹管理，缓存命中率和路由策略可以等遇到延迟问题再深入。 |
| **D03 · 变长序列打包** | **列 P1，先于高级概率对齐机制** | Gemini 给 P2。我会沿你已读过的 `Sample` 再走一步：两条长度不同的轨迹拼成 batch 后，序列边界在哪里，工具 token 的 `loss_mask` 是否仍然正确？这比先读 Score Centering 或 MoE 路由重放更贴近你当前的主线。 |

### 三、最终版：README 的 30 项怎么排

**P0** 要能沿源码讲清一次正常交接和一个失败场景；**P1** 要能讲清输入、输出、用途和取舍；**P2** 先知道解决什么问题，遇到对应项目需求再深入。

| Domain | P0 · 优先读透 | P1 · 理解接口与原理 | P2 · 按需深入 |
|---|---|---|---|
| **01 · Rollout 与轨迹样本构建** | 外部 Agent Harness / 沙箱 / 工具环境；沙箱编排、限流与排障；TITO / Token 级连续轨迹；Server Mode / 独立推理服务化 | Prefix Cache 与会话亲和路由；推理路由演进（重点看自适应并发） | Rollout 投机解码 / MTP |
| **02 · 异步调度、缓冲与长尾治理** | 独立异步缓冲队列；长尾中断续跑；全异步解耦与 Staleness 控流 | — | — |
| **03 · 训练打包与训推一致性** | — | Remove Padding / 变长序列打包；训推分布对齐；On-Policy Distillation | MoE 路由重放；Score Centering + Bounded Sampling-Support Replay；Shared-Prefix Packing / Tree Training；RL 专用融合 Kernel |
| **04 · 权重同步与低精度闭环** | — | LoRA 在线发布 / Multi-LoRA RL（重点看策略版本与会话绑定） | Delta Weight Sync；NIXL / IPC / P2P；FP8 / NVFP4 / QAT |
| **05 · 执行引擎、资源拓扑与服务化** | — | Tinker API / 训练服务化接口 | FSDP2 / TorchTitan / DTensor；CPU / Disk Optimizer Offload 与共享 GPU 协调；Megatron-Bridge + QSA / Chunked Loss |
| **06 · 多模态与全模态扩展** | — | — | VLM / Omni 全模态 RL 训练闭环 |
| **07 · 稳定性、容错与可观测性** | 自动化评估体系；实验复现与全链路 Trace；Straggler 诊断与弹性容错恢复；In-Flight Rollout Checkpoint / Rollback & 前缀恢复 | — | — |

**对你个人，下一项选 D07「自动化评估体系」。** TITO 是岗位核心，但你已经沿 Trajectory Management 看过两轮请求如何变成训练样本。现在最自然的下一问是：**同一条轨迹交给谁判分？工具超时、模型答错和评估器异常，最后分别记成什么结果？** 读完接同域的 Trace，追一次失败评分；再进 D02，看同一流程并发执行时哪里会积压。[自动化评估体系](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:77) · [全链路 Trace](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:76) · [异步缓冲队列](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:33)
````

#### 026 · 用户 · 2026-12-05 00:20:56

````text
请给出最后双方都觉得一致需要看的内容和部分的清单。
````

#### 027 · 助手回复 · 2026-12-05 00:21:11

````text
把 Gemini 的清单和我调整后的清单对齐，**双方都认为需要看的共有 17 项：10 项共同列为 P0，5 项共同列为 P1，另有 2 项都建议看，但对深度判断不同。**

### 一、双方都认为要重点掌握的 10 项

| Domain | 机制 | 双方一致值得看的部分 |
|---|---|---|
| **01** | **外部 Agent Harness / 沙箱 / 工具环境** | 跟完一次模型调用 → 工具执行 → 结果回填。看换一个 Agent 策略或 Coding CLI 时，框架需要适配哪些接口。 |
| **01** | **沙箱编排、限流与排障** | 看并发名额如何分配、沙箱如何创建与回收、健康检查怎样触发，以及基建故障怎样与 Agent 答错分开记录。 |
| **01** | **TITO / Token 级连续轨迹** | 看多轮请求如何复用真实采样 token，上下文压缩或分支后怎样导出样本，以及工具结果对应的 `loss_mask`。你已读的 Trajectory Management 覆盖了这一部分。 |
| **01** | **Server Mode / 独立推理服务化** | 重点看 Agent worker 与模型服务的调用边界：请求怎样关联到任务，超时和取消怎样传递，服务异常时框架怎样收尾。 |
| **02** | **全异步解耦与 Staleness 控流** | 看 rollout 与训练怎样并行，样本如何携带生成时的策略版本，消费端怎样判断样本是否过旧。 |
| **02** | **长尾中断续跑（Partial Rollout / Abort）** | 看调度器主动中断慢任务时保留哪些前缀、环境状态和部分结果，下一次从哪里继续。 |
| **07** | **自动化评估体系** | 看 `Verifier / Judge` 接收什么、怎样判分、怎样插入新评估器。能区分任务答错、工具失败和评分器异常。 |
| **07** | **实验复现与全链路 Trace / 可观测性** | 从一次低分结果反查对应的模型请求、工具返回、上下文和版本；知道复查或重跑这次实验需要保存什么。 |
| **07** | **Straggler 诊断与弹性容错恢复** | 能判断慢在排队、推理、工具调用还是特定 worker / Pod，再决定限流、重试或恢复节点。 |
| **07** | **In-Flight Rollout Checkpoint / Rollback & 前缀恢复** | 看进程或 Pod 崩溃后，哪些状态已经持久化。重点追“工具已执行、结果尚未登记”这一时刻，恢复时怎样处理。 |

### 二、双方都认为要理解原理与接口的 5 项

| Domain | 机制 | 共同建议的阅读边界 |
|---|---|---|
| **01** | **推理路由演进** | 重点看**自适应并发**怎样按服务负载调整请求量。PD 分离和 Dynamo 先了解用途。 |
| **03** | **训推分布对齐（Mismatch / TIS / MIS / TOP）** | 能区分**同一版本在不同后端算出不同概率**与**样本来自旧策略**，理解重要性采样修正的是哪类偏差。 |
| **03** | **On-Policy Distillation（OPD）** | 看学生生成轨迹后，教师在哪一步提供逐 token 监督，框架需要多一次什么调用、收集哪些字段。 |
| **04** | **LoRA 在线发布 / Multi-LoRA RL** | 重点看**会话与策略版本绑定**：新适配器发布后，正在进行的多轮任务继续使用哪一版。 |
| **05** | **Tinker API / 训练服务化接口** | 看调用方怎样提交训练工作、取得结果和处理失败，理解 Agent 框架与训练后端之间的接口。 |

### 三、双方都建议看，但深度不同的 2 项

| Domain | 机制 | 双方共同认可的最低掌握范围 |
|---|---|---|
| **01** | **Prefix Cache 与会话亲和路由** | 能解释同一会话路由到同一实例为什么能复用 KV，以及换实例后，对话历史从哪里恢复、哪些缓存需要重算。Gemini 列 P0，我列 P1。 |
| **02** | **独立异步缓冲队列（TransferQueue / ReplayBuffer）** | 能沿一组完成的 rollout 说清**谁写、在哪里等、谁取**。Gemini 列 P1；我把**队列满时谁等待、谁唤醒**也列为重点，逐仓 API 放在后面。 |

如果你要从这份共识清单里选**下一项**，结合已读进度，我建议直接读 **Domain 07 的自动化评估体系**：沿上一章已经导出的轨迹，继续追到评估器怎样判分。随后读同域的 **Trace / 实验复现**，用同一个例子追查一次异常评分。[自动化评估体系](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:77) · [Trace / 实验复现](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:76)
````

#### 028 · 用户 · 2026-12-05 00:26:57

````text
/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md
当前文件夹下有一个名为"Current Reading"的列表，请查看您提供的总结内容是否在此列表中有体现。
````

#### 029 · 助手进度 · 2026-12-05 00:27:01

````text
我会只读核对 `current-reading-list.md`，逐项检查前面总结的 17 项是否列入，以及文件里标的优先级和阅读重点是否一致。
````

#### 030 · 助手回复 · 2026-12-05 00:27:17

````text
**前面总结的 17 项，`current-reading-list.md` 的主表体现了 14 项，缺 3 项。** 现有 14 项全部属于双方都建议看的内容。文件按 Domain 排列，并明确写了“暂不排先后优先级”。[当前阅读清单](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:6)

| 前面总结的类别 | 当前主表已收录 | 缺少的机制 |
|---|---:|---|
| 双方都列为 P0，重点掌握 | 9 / 10 | **Domain 07 · In-Flight Rollout Checkpoint / Rollback & 前缀恢复**。[总导航对应行](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:78) |
| 双方都列为 P1，理解原理与接口 | 3 / 5 | **Domain 01 · 推理路由演进**，共同建议重点看其中的**自适应并发**；**Domain 03 · On-Policy Distillation（OPD）**，重点看教师监督怎样接入学生采样链路。[自适应并发](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:25) · [OPD](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:40) |
| 双方都建议看，阅读深度不同 | 2 / 2 | **Prefix Cache 与会话亲和路由**、**独立异步缓冲队列**均已收录。队列一行还明确写出了反压位置与唤醒机制。[Prefix Cache](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:18) · [异步缓冲队列](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:29) |

**最值得留意的缺口是 Domain 07 的断点恢复。** 当前清单已写了“长尾中断续跑”，关注调度器主动中断慢任务后怎样接续。缺的这一项关注 **worker 或 Pod 已经崩溃时，能从哪个持久化断点恢复，以及工具已经执行但结果尚未登记时怎样处理**。两项对应不同的故障场景。[现有的长尾中断续跑条目](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:28)

你接下来要读的**自动化评估体系**和**全链路 Trace / 实验复现**都已列入，分别是主表 **#14、#13**。另外，文件将 Python `asyncio` 和 Kubernetes 排障列为表外基础，这两项单独保留，不计入上述 17 项。[评估与 Trace](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:54) · [表外基础](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:59)

本次仅核对，未修改文件。
````

#### 031 · 用户 · 2026-12-05 00:44:47

````text
好的，那么考虑一下当前的 Mechanide，我们应该先读哪一部分和内容。
当前我们是否已经讲述过 Trajectory Management 及这里的 Token in Token out 的连续轨迹？
````

#### 032 · 助手进度 · 2026-12-05 00:44:55

````text
我会只读核对机制导航、Trajectory Management 正文和已有带读记录，确认 TITO 讲到了哪一层，再按 `repo-reading-order` 选一个能接住这段内容的下一入口。
````

#### 033 · 助手回复 · 2026-12-05 00:45:14

````text
**是的，Trajectory Management 已经讲过，TITO（Token-in, Token-out）的核心机制也讲过。** 你之前还专门追问过一个区别：2.2 是每次模型调用怎样续接轨迹，2.3 是什么时候把轨迹组装成训练样本。我们当时核对的是：**每轮更新轨迹，整个会话收尾时才导出样本。** [当时的带读记录](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/repositories/slime/topics/01-coding-agent-rl/steps/step-004-trajectory-to-samples/04-flow.md:1774)

TITO 在那一章里对应两个具体观察点：

- **第二轮怎样接回第一轮。** 第一轮模型生成工具调用 `call`，工具返回 `4`。准备第二轮输入时，Slime 从 Adapter 的前缀缓存取回首轮真实 token；Dressage 的 TITO 路径先选中历史分支，再复用该分支的 token，追加工具后缀。换成摘要、旧前缀匹配不上时，我们也看过轨迹怎样分段。[2.2 · 第二轮如何接回第一轮](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.md:245)
- **哪些 token 最终参与训练。** 连续两轮的样本保留 `[P, call, 4, done]`。模型生成的 `call` 和 `done` 参与损失；工具结果 `4` 留在上下文中，对应位置的 `loss_mask` 为 0。[2.3 · 样本导出与 mask](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.md:389)

**如果现在从 `mechanisms/` 已经整理好的专题里选，我建议下一篇读 Transfer Queue 的《完成组缓冲》。** 上一章停在“会话已经导出 `Sample`”，这一篇只往前追一个问题：**一组样本已经生成，但训练端暂时取不走，它在哪里等？**

先对照 **Slime 和 Miles** 就够了。Slime 把完成组放进 `output_queue`，积压时暂停接纳新任务；Miles 的默认 `DataBuffer` 满时，正在写入的生产协程会挂起，等消费方取走数据后再被唤醒。**读到能指出两边各是谁在等、等在哪里，这一小节就可以收住。** [下一篇 · 完成组缓冲：消费端赶不上时谁等待？](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/implementations/completed-group-buffering.md)

之前推荐的 **自动化评估体系** 是从整份岗位阅读清单里选出的下一项，对应“这条轨迹怎么判分”；这次从现有 `mechanisms/` 目录接着读，**完成组缓冲**与上一章的数据交接最直接。[岗位阅读清单 · 自动化评估体系](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:57)
````

#### 034 · 用户 · 2026-12-05 00:46:20

````text
请在当前 Current Reading List 的进度这边给出对应的标记和标志。
````

#### 035 · 助手进度 · 2026-12-05 00:46:24

````text
我会先核对清单现有的进度栏，再把你确认读过的 Trajectory Management / TITO 标为已读，并在表头说明标记的含义。
````

#### 036 · 助手回复 · 2026-12-05 00:46:36

````text
已将 **#3「TITO / Token 级连续轨迹」** 标为 **☑ 已读**，对应你已读过的《Trajectory Management》。其余 16 项显示 **☐ 尚未确认已读**。[查看进度栏](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:20)

清单顶部已补上[进度图例](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:8)，3 项一致性检查均已通过。
````

<a id="reading-entry"></a>

### 第一次讨论 Harness、工具环境及总表入口

#### 037 · 用户 · 2026-12-05 00:51:56

````text
看一下当前的外部沙箱 harness 和工具环境。我们知道在 Slime 中构建了对应的各种 harness 和 adapter。

那么我比较想要知道的，比较重要的点在于：我们当前读的这个 mechanism，真的在之前的 readme 文件里面吗？或者说，你要如何帮我阅读这边，把外部 harness 的沙箱和工具环境，接在外部的做一个统一的表示？

是否可以参考一下这里的 delta weight sync 的方式？

我不是特别清楚，因为之前我们已经了解过这里面的 token in 和 token out。简单来说，是因为每次归还的过程中，需要保留完整的未 decode 的原始 token，避免再次 encode 的情况下出现对应的问题。

以及考虑一下这边的 Post Training Infra 这个 Mechanism 下面的 ReadMe 文件当中，这个 ReadMe 是否不符合对应的规范和要求。

如果你要执行任何指令，请现在把片段中和我确认你要执行的内容。我确认之后，你再具体执行。
````

#### 038 · 助手回复 · 2026-12-05 00:52:11

````text
**按我们前面已经核对过的内容，“外部 Agent Harness / 沙箱 / 工具环境”确实在 Post Training Infra 的总 README 里，是 Domain 01 的机制，也是 Current Reading List 的 #1。** 但上次看到的 `mechanisms/README.md` 只给三个独立专题提供了导航：Trajectory Management、Transfer Queue、Delta Weight Sync。也就是说，**总表已经收录了这个机制，Slime 的历史材料也讲过其中一部分，但当时还没有一篇把 Harness、Adapter、工具执行和沙箱串起来的独立机制正文。** 这是根据之前的核对作出的判断，本轮尚未执行指令。[总表条目](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:19) · [机制导航](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md:8)

### 我建议怎样带你读这个机制

你对 TITO 的理解抓住了核心。更准确一点：**下一轮需要续接上一轮生成的内容时，框架尽量复用模型实际采样出的 token IDs，并保留与它们对齐的 logprob。** 如果先把这段输出解码成文本，再重新套模板、编码，得到的 token 序列可能变化。新出现的工具结果仍要进入下一轮输入；在你读过的例子里，它作为上下文保留，训练时对应的 `loss_mask` 为 0。[两轮轨迹与训练样本](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.md:389)

**这次可以复用同一个 `call → 工具返回 4 → done` 的例子，但换一个观察点：模型生成了 `call` 以后，究竟是谁让工具真正跑起来，又是谁把 `4` 送进第二轮请求？** 我建议用下面四个问题统一表示各框架的实现：

| 一次真实任务中的交接 | 要从源码辨认的角色 |
|---|---|
| 谁把任务交给外部 Agent，并启动、等待或结束这次运行？ | **Harness 的生命周期职责** |
| 外部 Agent 发来的模型请求由谁接住，怎样转给推理服务，又怎样把回复交还？ | **Adapter 或 Proxy 的模型协议职责** |
| 模型提出工具调用后，谁解析它、谁执行它、在哪个环境里执行？ | **工具执行者与执行环境**。这里尤其值得查清工具是在 CLI 进程、本地环境，还是独立沙箱里运行。 |
| 工具返回后，谁维护下一轮上下文，谁收集任务结果，谁清理环境？ | **Agent 会话、rollout 和环境各自的收尾职责** |

这样读，Slime 里已经认识的 Harness 和 Adapter 就有了明确位置。跨框架对照时沿用这四个问题，填入各仓**真实的进程、类、调用和版本**。尤其要避免看见 `tool_call` 就推断 Adapter 执行了工具，或看见 Harness 就推断运行时一定创建了沙箱。

**可以参考 Delta Weight Sync 的组织方式。** 对这个主题，机制正文追踪“一次外部 Agent 任务”，逐仓报告解释各版本怎样完成上述交接。至于 `mechanisms/README.md` 是否合规，要分层判断：它是**总导航**，具体专题目录的 `README.md` 才负责导航到 `<专题名>-mechanism.md` 和 `reports/`。目前值得核实的是两件事：总导航有没有清楚区分“总表已收录”和“已有独立正文”；现有 Slime 材料究竟覆盖到工具执行与沙箱的哪一段。仅凭 #1 还没有独立专题，不能断定总导航不合规。

### 请你确认的第一步

我建议**先只读核对文档和已有记录**。我准备执行的内容是：

```bash
cd /home/fredkeira/projects/dextermayhewjd.github.io

rg -n 'agent_sandbox_harness|sandbox_orchestration_governance|tito_token_continuity|外部 Agent Harness' \
  00-repo-reading/topics/post-training-infra/README.md \
  00-repo-reading/topics/post-training-infra/current-reading-list.md \
  00-repo-reading/topics/post-training-infra/funnel_config/domains.json

rg --files 00-repo-reading/topics/post-training-infra/mechanisms

rg -n '现有机制专题|Harness|沙箱|工具环境|reports/|机制正文' \
  00-repo-reading/topics/post-training-infra/mechanisms/README.md \
  00-repo-reading/topics/post-training-infra/mechanisms/delta-weight-sync/README.md \
  00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/reports/slime.md

rg -n -i 'harness|adapter|sandbox|工具执行|工具调用' \
  00-repo-reading/repositories/slime/topics/01-coding-agent-rl/README.md
```

这一步的交付是**一张现状对照表**：总表在哪里收录、旧材料已经讲了什么、哪些交接仍缺源码证据，以及下一处最值得读的 Slime 入口。此次确认只涉及上面的只读命令，文件修改另行确认。

**是否确认先执行这一步只读核对？**
````

#### 039 · 用户 · 2026-12-05 00:52:18

````text
或者我一共讲了几个点？
````

#### 040 · 助手回复 · 2026-12-05 00:52:26

````text
你一共讲了 **6 个点：4 个要弄清的问题、1 个已有理解、1 个执行要求。**

1. **确认机制是否已收录。** “外部 Agent Harness / 沙箱 / 工具环境”在之前的 Post Training Infra 总 README 里有没有？以前具体讲到了哪里？
2. **确定怎样带读和统一表示。** 从你已经认识的 Slime Harness 和 Adapter 出发，怎样沿一次真实任务讲清外部 Agent、模型调用、工具执行和沙箱之间的关系，并用同一种方式对照其他框架？**这是你最关心的一点。**
3. **判断能否借鉴 Delta Weight Sync。** 能否沿用它的组织方式，先讲共同机制，再按仓库和版本讲具体实现？
4. **核对机制目录的 README 是否合规。** `mechanisms/README.md` 作为总导航，是否符合之前约定的目录和文档职责？这一点和第 1 点查的是两份不同层级的 README。
5. **接续已有的 TITO 理解。** 你已经讲过为什么要保留模型实际采样的原始 token IDs，避免解码后重新编码造成偏差。你希望这次阅读能从已有认识接下去。
6. **执行前先确认。** 任何命令都要先给你看具体片段和用途，等你确认后再执行。
````

#### 041 · 用户 · 2026-12-05 00:54:28

````text
首先，检查一下机制目录的 README 是否符合规范。我认为总的导航已经确定放在了 Post Training Infra 下面，那么当前的 Post Training Infra 的 Mechanism 下面的 README 就不应该放具体的研读地图。
但是这里的一句话白板原理，我觉得和对应的老系统类比，代表实证的锚点 P，我觉得方式是**可以学习的**。如果我们要保留这里的对应机制，需要如何修改这个 topic 下面的 README file 中的这一系列内容呢？
因为当前的 topic post-training infrastructure 下面的 README 给出的是某一个特定的 mechanism，在这些 post-training infrastructure 的框架当中是否有出现，但是并没有给出具体出现的 PR，以及类比老的系统和具体的一句话白板原理，或者说真正的工业深水区都没有给出。是否需要在 mechanism 下面给出已有的核心机制的一句话白板原理？
````

#### 042 · 助手回复 · 2026-12-05 00:54:46

````text
**是，值得在 `mechanisms/` 下保留“一句话白板原理”。我建议把 `mechanisms/README.md` 改成机制索引，每个已有专题只放一句原理和正文入口；工业难点、老系统类比和代表 PR，放到对应机制的正文或逐仓报告里。**

根据前面已经核对过的内容，你指出的层级问题确实存在。`post-training-infra/README.md` 已经承担了全局导航；`mechanisms/README.md` 又同时放了“现有机制专题”“八大核心暗礁”和“推荐学习与动手顺序”。其中最值得保留的是**解释机制的方法**，需要调整的是**这些解释放在哪里**。本轮尚未执行命令或修改文件。[Post Training Infra 总表](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md) · [当前机制目录 README](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md)

### 一、四个位置各回答一个问题

| 位置 | 读者来这里问什么 | 建议保留的内容 |
|---|---|---|
| `post-training-infra/README.md` | **哪些框架出现了这个机制？** | 继续维护 30 项机制的 Domain、九仓覆盖、证据口径，以及检索和精读入口。某一行已有独立专题，就从该行进入。 |
| `mechanisms/README.md` | **这里已经写了哪些机制？每个机制究竟做什么？** | 保留一张短表，只有“机制、**一句话白板原理**、正文入口”。把完整研读地图和学习顺序移出这一层。 |
| `<机制>/<机制>-mechanism.md` | **这个机制怎样工作，真正难在哪里？** | 沿一个具体场景展开原理，指出工业实现最容易出错的交接。老系统类比放在相应难点旁边，写清**哪一部分可以类比、类比到哪里为止**。 |
| `<机制>/reports/<repo>.md` | **哪个版本、哪个调用、哪个 PR 能证明这里的说法？** | 放固定 commit、实际调用点和代表 PR。每个 PR 旁边说明它证明的是首次接入、某次故障修复，还是尚在讨论的提案。专题自己的 `README.md` 继续负责导航到正文和这些报告。 |

这样，总表不需要再加“工业深水区、老系统类比、代表 PR”三大列。**总表的一行告诉你去哪里查；机制正文解释为什么难；逐仓报告给出能核对的证据。**

### 二、`mechanisms/README.md` 可以具体长这样

| 已有机制 | 一句话白板原理 | 正文入口 |
|---|---|---|
| **Trajectory Management** | 多轮 Agent 每次调用都留下输入、真实采样 token 和工具结果；会话收尾时，沿实际经历的路径组装训练样本，并标出哪些 token 参与损失。 | [轨迹管理正文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.md) |
| **Transfer Queue** | 生成端交出已完成的样本，训练端按自己的节奏选组、取字段或取分片；两端速度不一致时，框架需要决定数据在哪里等、谁暂停接纳。 | [样本交接正文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/transfer-queue-mechanism.md) |
| **Delta Weight Sync** | 推理端已有一份基线权重，训练端传送足以重建下一版的变化，接收端在匹配的基线上应用这些变化。 | [增量权重同步正文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/delta-weight-sync/delta-weight-sync-mechanism.md) |

这里有一个你当前阅读中特别重要的区别：**TITO 是 Trajectory Management 正文里的一项关键机制，轨迹管理还包含历史分支、会话收尾和样本导出。** 因此，总表里的 **TITO 行**可以指向这个专题；机制索引里则用一句话概括**整篇专题**。同理，外部 Harness 已在总表收录，等它有了独立正文，再进入这张“已有机制”索引。

### 三、旧研读地图里最值得保留的，是这三种写法

以 **Delta Weight Sync** 为例，它们分别有不同的用途：

- **一句话白板原理**放在机制索引。读者先记住“已有基线，只传变化”。变化率是多少、实际能省多少带宽，要由具体模型和实测支持。
- **工业难点与老系统类比**放在机制正文。可以用“数据库快照 + 后续日志”解释为什么必须先有正确基线、漏掉一版会怎样；接着指出模型权重还有训练与推理分片布局不同的问题，这部分要单独解释。
- **代表 PR**放在逐仓报告，并写出它回答的问题。例如，“Slime 在什么版本选择磁盘差分路径”“推理端先重建本地 checkpoint，还是直接原地改 GPU 参数”。读者点进去应当知道要核对哪项行为。[Slime 的 Delta 实现报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/delta-weight-sync/reports/slime.md)

**迁移旧地图时还应保留尚未形成独立专题的材料。** 已有正文的条目可以归入对应正文和报告；其余条目先把原理、类比和 PR 原样留作历史参考，等专题实际展开时再迁入。这样既能把目录 README 收短，也不会因为调整结构而丢掉前期调研。

如果要继续你说的“首先检查”，我建议先确认下面这一步，**只读取两个 README**，逐段标记哪些内容该保留、迁移或留档：

```bash
sed -n '1,115p' 00-repo-reading/topics/post-training-infra/README.md
cat 00-repo-reading/topics/post-training-infra/mechanisms/README.md
```

**是否确认只执行这两条读取命令，先给你一份段落级调整清单？**
````

#### 043 · 用户 · 2026-12-05 00:55:18

````text
好的，给出你打算如何重构这里的 README.md。
````

#### 044 · 助手进度 · 2026-12-05 00:55:24

````text
我会按刚确认的范围，只读取总表和机制目录这两份 README，然后按现有段落说明哪些保留、哪些迁移，以及重构后的首页怎么排。
````

#### 045 · 助手回复 · 2026-12-05 00:55:36

````text
我会把 `mechanisms/README.md` 重构成一页**机制原理索引**。打开它，读者能马上回答两个问题：**这个机制在一次后训练任务里做什么？我从哪里进入正文和各仓实现？**

核对后，当前 README 确实混合了三种内容：已有专题的入口、一次跨框架调研形成的“八大核心暗礁”地图、按硬件条件安排的学习顺序。特别是 Delta Weight Sync，在上层总表中是 **5/9**，在旧地图中写作 **8/9**。两处使用不同的调研口径，放在两个导航页里，很容易让读者把它们当成同一项统计。[上层机制总表](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:54) · [当前研读地图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md)

### 重构后，首页就是这个样子

> # Post-Training Infra · 机制原理索引
>
> 这里收录已有独立正文的机制专题。查哪些框架出现了某项能力，回到 Post Training Infra 总表；查岗位阅读重点和个人进度，进入 Current Reading List。

| 机制专题 | 一句话白板原理 | 阅读入口 |
|---|---|---|
| **Trajectory Management** | 沿同一次 Agent 会话记录每轮输入、实际采样 token 和工具结果，收尾时沿有效历史组装训练样本，标明哪些位置参与损失。 | [机制正文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.md) · [Slime / Dressage 实现](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/README.md) |
| **Transfer Queue** | 生成端把完成的样本交给缓冲区或分区存储，训练端按自己的节奏选组、取字段或取分片；两端速度不同时，要决定谁等待、谁继续接纳任务。 | [机制正文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/transfer-queue-mechanism.md) · [实现方式与九仓报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/README.md) |
| **Delta Weight Sync** | 推理端已有一份基线权重，训练端传送足以重建下一版的变化，接收端核对基线并应用更新。 | [机制正文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/delta-weight-sync/delta-weight-sync-mechanism.md) · [各仓实现与版本](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/delta-weight-sync/README.md) |

首页表格到这里就结束。**一句话白板原理值得保留**，因为名字往往不足以说明职责。例如，你读过的 **TITO** 解释“下一轮怎样复用真实采样 token”；**Trajectory Management** 还要解释“如何处理分支、何时导出 Sample”。用一句话就能看清两者的范围。

### 现有各段怎么处理

| 当前段落 | 我建议的处理 |
|---|---|
| **标题、筛选标准、数据支撑** | 首页改用“机制原理索引”。旧筛选标准和数据来源随原研读地图留档，因为它们解释的是当时为什么选那八项。 |
| **现有机制专题** | 作为首页主体保留。把“当前问题”一列改成上面示范的“一句话白板原理”，继续链接正文和专题导航。 |
| **八大核心暗礁总表、附列的两个候选方向** | 建议将旧地图原样保存在同目录的 `core-mechanisms-reading-map.md`，标明它是历史调研。这样已有的工业难点、老系统类比和 PR 锚点都能保住，尚无正文的机制也不必提前建空文件夹。 |
| **推荐学习与动手顺序** | 原顺序随历史地图保留。新首页只链接 Current Reading List，日后调整学习重点有一个明确位置。 |

### 你认可的三种写法，今后落到哪里

以 **Delta Weight Sync** 为例：

- **首页放白板原理**：已有基线，只传足以恢复下一版的变化。“每步只有 1%–3% 参数变化”涉及模型和实验条件，适合在正文里带依据解释。
- **机制正文放工业难点和老系统类比**：例如，用“快照 + 后续日志”解释**为什么接收端必须知道自己的基线版本**。然后追问类比解释不到的地方：训练端和推理端切分布局不同，同一个变化位置如何找到目标参数？
- **逐仓报告放代表 PR**：每个锚点说明“这个 PR 证明哪一次交接或修复了什么故障”，并链接对应版本的源码。读者看 Slime 时，能区分差分文件发布、主机本地 checkpoint 重建和推理引擎重载三个动作。[Slime 的 Delta 实现报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/delta-weight-sync/reports/slime.md)

实施时还有一处必要的链接调整：上层总表的快捷入口现在叫“八大暗礁地图”。**用于进入整个目录的链接**应改名为“机制原理索引”，仍指向 `mechanisms/README.md`；**专门引用原来八项调研的链接**应改指历史地图。否则文件路径虽然有效，读者点进去看到的内容已经变了。

至于你最关心的 **外部 Agent Harness / 沙箱 / 工具环境**，它已经在上层总表里。等这个专题真正写清楚“谁启动 Agent、谁转发模型请求、谁执行工具、工具在哪个环境里运行、谁回收资源”，再把它作为第四行加入机制原理索引。[外部 Harness 总表条目](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:19)

本轮只执行了你确认的两条读取命令，以上是重构草案，尚未写入。
````

#### 046 · 用户 · 2026-12-05 00:57:00

````text
我觉得这里的核心机制名称所属的 domain、跨仓覆盖、一句话文白板原理以及对应的工业深水区代表的锚点 PR 和老系统类比，我觉得都是可以保留的。但是问题是，同样的一个时间节点不能同时维护两张表。那么请考虑这一边的一系列的机制如何维系，和我们之前一样的，只通过一张表来确定。

及 topics 下面的对应的 readme 作为总的浏览表，其余的内容和 current reading list 只代表给出对应的阅读顺序。以及这边的 mechanism 下面的 readme 是给出对应的这一系列的表格的内容。请考虑如何通过机制的方式保证不会出现任何冲突。
请给出你打算实践的方案，或者说接下来要怎么做。
````

#### 047 · 助手回复 · 2026-12-05 00:57:21

````text
我会调整上一版方案：**你认可的七项内容全部保留。要解决的问题是同一个机制在两处分别填写，而不是表格列太多。**

我建议采用 **一张机制主表、两个展示页面、一份个人阅读清单**。两个 README 都可以有表格，但表格由同一份记录生成。以后改一个覆盖数字、补一个 PR、修订一句白板原理，都只有一个写入位置。

### 一、三个页面分别给你看什么

| 位置 | 你打开它要回答的问题 | 展示内容 |
|---|---|---|
| `post-training-infra/README.md` | **这个领域有哪些机制，哪些框架出现过？** | 作为总浏览表，保留 30 项机制。按 Domain 展示机制名称、九仓状态、覆盖、证据来源，以及机制解释和精读入口。 |
| `post-training-infra/mechanisms/README.md` | **这个机制究竟怎么工作，难点在哪里，有什么实证？** | 展示你认可的七列：**核心机制、所属 Domain、跨仓覆盖、一句话白板原理、工业难点、代表锚点 PR、老系统类比**。优先展示已有解释材料的机制；有独立正文时，机制名称直接链接到正文。 |
| `post-training-infra/current-reading-list.md` | **我接下来读哪个，重点看什么，读过没有？** | 只维护个人阅读安排。固定编号、阅读顺序、重点、深度和进度跟随机制 ID；名称链接到总表。你已经标记的 **#3 TITO 已读**继续保留。 |

这里最关键的是：**`mechanisms/README.md` 可以显示 Domain 和覆盖率，但这两列直接取自主表。** 你打开机制解释页就能看全，不必来回跳；维护时也不必在两个 README 里各改一次。

### 二、“一张主表”具体放在哪里

我建议在 `post-training-infra/` 下增加 `mechanism-catalog.json`，作为**当前机制事实和解释的唯一维护文件**。沿用已有 `funnel_config/domains.json` 中的机制 ID、名称和 Domain；新文件按 ID 补充调查结果和解释，不再复制这三个字段。

以 `delta_incremental_weight_sync` 为例：

| 信息 | 唯一维护位置 | 两个 README 怎样使用 |
|---|---|---|
| 机制 ID、名称、Domain、精读专题路径 | 已有 `funnel_config/domains.json` | 两页按同一个 ID 取值，继续使用现有固定锚点。 |
| 各仓状态、调查口径、快照或定向检索来源 | `mechanism-catalog.json` 的该机制记录 | 总浏览页展开九仓；机制解释页根据**同一组状态**计算覆盖。 |
| 白板原理、工业难点、老系统类比 | 同一条机制记录 | 在 `mechanisms/README.md` 展开。独立机制正文用实际调用链讲透它。 |
| 代表 PR 及它具体证明了什么 | 同一条机制记录 | 机制解释页展示精选锚点，各仓报告保留固定 commit、函数和完整调用证据。 |
| 是否入选、阅读顺序、深度、个人进度 | `current-reading-list.md` | 只影响你的阅读安排，不改变跨仓调查结论。 |

**我不建议把 PR、工业难点和类比全部塞进 `funnel_config/domains.json`。** 这个文件还被推荐漏斗用于分类和检索。沿用它的稳定 ID 就够了；你修订一句教学解释，不应连带变更推荐模型的探针配置。

### 三、先处理两种真的会冲突的情况

**1. 同一个机制，同一个日期，两个数字。** 目前 Delta Weight Sync 在总表写 **5/9**，旧研读地图写 **8/9**。即使日期相同，“矩阵检出核心合入”和“定向调查跟踪到实现或提案”也可能用不同口径。迁移时，我会保留两条来源和各自含义，给**当前展示**指定一个口径。两个 README 都从这一口径出数；另一条放在证据说明里。例如，`6✅ + 2🚧` 可以表述为“跟踪到 8 仓”，不能直接显示成“8 仓已合入”。[总表中的 Delta 条目](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:54) · [现有研读地图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md)

**2. 一篇解释讲了两个机制，却只有一个覆盖数字。** 旧地图把 **Partial Rollout + Staleness** 放在一行，而总表分别记录“长尾中断续跑”和“全异步与陈旧度控制”。我会保留两个机制 ID、两组覆盖和各自的 PR，再在解释里互相链接。**它们可以一起读，但不能共用一个未经定义的 `7–8/9`。** 同理，TITO 可以链接到更大的 Trajectory Management 专题；该专题的全部内容不自动算成 TITO 的覆盖证据。

### 四、我打算按这个顺序实施

1. **先迁一项做样板。** 选 Delta Weight Sync，因为它同时涉及覆盖口径冲突、已有机制正文、代表 PR 和老系统类比。先给你看它在总浏览页和机制解释页分别长什么样。
2. **再迁移现有材料。** 将 30 项的九仓状态和来源录入主表，把旧地图中已有依据的白板原理、难点、PR 和类比挂到对应 ID。尚无可靠 PR 或恰当类比的字段允许留空。旧地图连同当时的统计口径保留为历史参考。
3. **只生成两个 README 的表格区域。** 总页的快照导航、目录说明，以及机制页的导言继续手工维护。生成过程不重排阅读清单，也不改个人勾选。
4. **扩展现有一致性测试。** `--check` 从同一份数据重新计算两个表格，发现手工改动生成区、覆盖口径不一致、ID 缺失或专题入口断裂，就报出具体机制。实际验收用三个例子：**Delta 的覆盖在两页一致；Transfer Queue 的精读入口可达；刷新两表后 TITO 的已读标记仍在。**

按这个方案，**总表负责看全景，机制页负责看原理和实证，Current Reading List 负责决定你读什么。** 本轮没有执行命令或修改文件。若你认可这个分工，下一步我会先把 **Delta Weight Sync 的单行样板**放在终端给你确认，再进行文件迁移。
````

#### 048 · 用户 · 2026-12-05 00:58:16

````text
不对，当前的总表下面的 README 作为总的表格，然后 mechanism 当中出现的任何核心机制都以这里表格中的内容相对应，所属的 domain 当中的第几个也要对应起来。其余的保持对应的现状，我觉得是比较好的?
如果您有不同意见，请说明相反意见的原因。
````

#### 049 · 助手回复 · 2026-12-05 00:58:31

````text
我赞成你的分工。**`post-training-infra/README.md` 就是唯一总表。`mechanisms/README.md` 里的每个核心机制，都要能指回总表中的具体一行，并看得出它属于哪个 Domain、在该 Domain 排第几。** 我上一版建议再建 `mechanism-catalog.json`，多引入了一个维护入口。按你的目标，这一步可以取消。

### 对应关系具体长什么样

按当前总表的行序，三个已有专题可以这样标：

| 机制专题 | 总表位置 | 总表中对应的机制 |
|---|---|---|
| **Trajectory Management** | **Domain 01 · 第 4 项** | **TITO / Token 级连续轨迹**。Trajectory Management 是专题名，TITO 是它在总表中对应的机制。[总表条目](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:22) |
| **Transfer Queue** | **Domain 02 · 第 3 项** | **独立异步缓冲队列（TransferQueue / ReplayBuffer）**。[总表条目](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:34) |
| **Delta Weight Sync** | **Domain 04 · 第 4 项** | **增量/差分权重同步（Delta / DTE / DCS）**。[总表条目](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:54) |

同样，接下来想读的 **外部 Agent Harness / 沙箱 / 工具环境** 是 **Domain 01 · 第 1 项**；**沙箱编排、限流与排障**是 **Domain 01 · 第 6 项**。两者可以沿同一次 Agent 任务一起讲，但读者应能区分：第 1 项看 **Agent、模型和工具怎样接入**，第 6 项看 **沙箱怎样创建、限流、监控和回收**。[Domain 01 总表](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:15)

### 我建议的最小修改

1. **总表明确显示 Domain 内序号。** 在各 Domain 的表格加一列“序号”，从 1 开始。已有机制 ID 和固定锚点继续使用。这样你在总表和机制页看到的“第 4 项”都能直接核对，不需要手动数行。
2. **机制页保留你认可的字段。** 表头用 **总表位置｜核心机制｜跨仓覆盖｜一句话白板原理｜工业难点｜代表 PR｜老系统类比**。“总表位置”直接链接到对应行。名称、位置和覆盖取总表口径；后四列承载机制页自己的解释。
3. **组合讲解保留多个对应位置。** 例如旧地图里的 **Partial Rollout + Staleness**，分别标 **Domain 02 · 第 2 项**和 **Domain 02 · 第 1 项**，覆盖也分别对应两行。组合讲解的价值可以保留，不必给它另造一个总表编号。
4. **Current Reading List 沿用个人阅读编号和进度。** 例如 TITO 在阅读清单是 **#3**，在总表是 **Domain 01 · 第 4 项**。两个数字回答不同的问题，通过同一个机制锚点相连。已有正文、逐仓报告和已读标记都可以沿用。

**我唯一的保留意见，是 Domain 内序号不能单独充当永久标识。** 将来在 Domain 01 中间插入一项，后面的“第几项”会变化。因此最稳妥的做法是：**给人看 Domain 和序号，给链接和校验程序用已有的稳定 ID**。现有只读测试据此核对机制页的位置和覆盖；总表一旦调整，测试就指出机制页哪一行需要同步。

这次只需要把**现有两张表的对应关系说清楚并校验住**，不必重建数据层，也不必重排阅读路线。本轮未执行命令或修改文件。
````

#### 050 · 用户 · 2026-12-05 00:59:08

````text
对，请给出对应的检验的方法。
````

#### 051 · 助手回复 · 2026-12-05 00:59:25

````text
建议把检验规则定成一句话：**从 `mechanisms/README.md` 的任意一行，都能通过稳定 ID 找到总表中的原始行；两边显示的 Domain、Domain 内序号和跨仓覆盖必须一致。**

### 一、先以总表建立核对依据

测试先读 `post-training-infra/README.md`，在每个 `### Domain` 标题下按机制行从 1 开始计数，同时读取该行已有的固定锚点和覆盖状态。例如，按当前总表应得到：

| 稳定 ID | 实际位置 | 当前覆盖 |
|---|---|---|
| `agent_sandbox_harness` | Domain 01 · 第 1 项 | 9/9 |
| `tito_token_continuity` | Domain 01 · 第 4 项 | 5/9 |
| `transfer_queue_buffer` | Domain 02 · 第 3 项 | 6/9 |
| `delta_incremental_weight_sync` | Domain 04 · 第 4 项 | 5/9 |

这些是**当前验收样例**。测试每次都从总表重新读取，不把“Delta 永远是第 4 项”写死。如果总表增加了显式“序号”列，再检查它和实际行序一致。[当前总表](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md)

### 二、逐行检查机制页

| 检查什么 | 通过条件 | 能发现的实际问题 |
|---|---|---|
| **对应哪一个机制** | “总表位置”链接指向总表中唯一存在的机制锚点。已有专题还要与配置里的 `reading_topic` 对得上。 | `Trajectory Management` 可以使用自己的专题名，但应关联 TITO；即使误链到另一个真实存在的机制，也能发现专题对应错误。 |
| **Domain 和第几项** | 链接文字写的“Domain 02 · 第 3 项”，必须等于测试在链接目标处读出的实际位置。 | 总表中途插入新行后，机制页仍写旧序号。 |
| **跨仓覆盖** | 机制页显示的覆盖与目标行一致；总表自身的覆盖继续按各仓 `✅`、`🚧` 分别校验。 | 总表 Delta 是 `5/9`，机制页仍写 `8/9`；或把 `6✅ + 1🚧` 写成 `7/9 已合入`。 |
| **一篇讲多个机制** | 每个机制分别给出总表链接和对应覆盖，按稳定 ID 一一配对。 | `Partial Rollout + Staleness` 可以放在同一行讲，但要分别标 **D02 第 2 项 · 7/9**、**D02 第 1 项 · 8/9**；写成笼统的 `7–8/9` 就无法核对。 |

**检验方向是“机制页里的每一项都能回到总表”。** 总表里已收录、尚未写机制解释的条目可以暂时只出现在总表。这样不会为了通过测试而提前建立空专题。

### 三、哪些内容适合人工核验

**一句话白板原理、工业难点、代表 PR 和老系统类比**是机制页独有的内容。自动测试能检查入口和引用格式；技术含义需要沿证据核对。尤其是代表 PR，应在旁边写清它支持哪条判断，例如“加入了差分发送路径”或“修复了重载失败后的版本漂移”。只有设计 Issue 或开放 PR 时，应保留对应状态。

`current-reading-list.md` 继续校验机制 ID、Domain、入选数量和阅读进度。**阅读清单 #3 与总表 D01 第 4 项都可以指向 TITO**，两者编号不需要相等。

### 四、怎样验收这套方法

建议在现有只读测试里增加机制页校验，用四个临时改动证明它有效：

1. 把 Transfer Queue 从“D02 第 3 项”改成“第 2 项”——应报出**标注位置与总表位置**。
2. 把 Delta 的覆盖从 `5/9` 改成 `8/9`——应报出**机制页与总表的两个值**。
3. 把 Trajectory Management 的链接改到 Harness——应报出**专题与机制 ID 不匹配**。
4. 只修改白板原理的措辞，或把 TITO 的个人进度勾为已读——**对应关系校验应继续通过**。

实施后仍用现有命令运行，无需 Hugo。[现有一致性测试](/home/fredkeira/projects/dextermayhewjd.github.io/tests/test_post_training_reading_list.py)

```bash
python3 -m unittest discover -s tests -p 'test_post_training_reading_list.py' -v
```

本轮仅给出检验方法，未执行命令或修改文件。
````

#### 052 · 用户 · 2026-12-05 01:00:45

````text
好的，请按照这种方式去做。
给出你打算执行的顺序
这里是否可以通过 Plan 的方法去执行？
````

#### 053 · 助手回复 · 2026-12-05 01:01:00

````text
可以用 **Plan** 分步执行。顺序上我建议**先定总表的位置，再对齐机制页，最后用测试故意制造错误来验收**。这样不会用机制页里的旧数字反过来修改总表。

| 步骤 | 我打算做什么 | 完成标准 |
|---|---|---|
| **1. 建立基线** | 读取总表、机制页、现有 ID 配置和一致性测试，列出每个机制的 **稳定 ID → Domain → Domain 内实际行序 → 覆盖**。先运行一次原测试。 | 得到 30 项对应关系；单独列出机制页里一行合讲多个机制的情况。 |
| **2. 给总表加 Domain 内序号** | 在 `post-training-infra/README.md` 的七个 Domain 表格各加一列“序号”，每个 Domain 从 1 开始。沿用现有机制 ID、行序和证据。 | 在总表能直接看到 **TITO = D01 第 4 项、Transfer Queue = D02 第 3 项、Delta Weight Sync = D04 第 4 项**。 |
| **3. 对齐机制页** | 在 `mechanisms/README.md` 中保留你认可的**核心机制、Domain、覆盖、白板原理、工业难点、代表 PR、老系统类比**。用可点击的“Domain · 第几项”指回总表。组合条目逐项对应。 | Delta 的当前覆盖跟随总表 `5/9`；Partial Rollout 和 Staleness 可以合讲，但分别显示各自的位置和覆盖。其他解释、类比和调查线索保留。 |
| **4. 扩展只读测试** | 修改 `tests/test_post_training_reading_list.py`，校验总表序号、机制页链接目标、Domain、序号、覆盖，以及已有专题与 `reading_topic` 的映射。 | 改错位置、覆盖或专题链接会报告具体条目；调整白板原理措辞或个人勾选可以正常通过。 |
| **5. 验收** | 在临时副本中验证上述错误能被发现，再对正式文件运行测试并检查改动范围。 | 提交给你一份变更摘要、测试结果，以及需要人工判断的证据口径。 |

**预计写入范围是三个文件**：总表 README、机制目录 README、现有测试文件。`domains.json` 用于核对已有 ID。`current-reading-list.md` 沿用现状，其中 **#3 TITO 已读**；这个 `#3` 是阅读编号，与总表的 **D01 第 4 项**各自独立。

按你要求的“先看片段，再执行”，我计划用下面的命令做首轮定位和最终验收：

```bash
rg -n '^### Domain|mechanism-' 00-repo-reading/topics/post-training-infra/README.md
cat 00-repo-reading/topics/post-training-infra/mechanisms/README.md
rg -n '"concepts"|"domain"|"reading_topic"' 00-repo-reading/topics/post-training-infra/funnel_config/domains.json
cat tests/test_post_training_reading_list.py
python3 -m unittest discover -s tests -p 'test_post_training_reading_list.py' -v
```

机制页中，“总表位置”的预期写法例如：

```markdown
[Domain 02 · 第 3 项](../README.md#mechanism-transfer_queue_buffer)
```

校验程序沿链接找到总表行，再核对这行实际是不是 **D02 第 3 项**。以后即使总表中间插入新机制，稳定 ID 仍能定位原条目，过期的序号则会被测试指出。

本轮尚未执行命令。**请确认上述执行顺序和三个文件的写入范围；确认后我会按这个 Plan 完成修改与验收。**
````

#### 054 · 用户 · 2026-12-05 01:01:18

````text
我确认
````

#### 055 · 助手进度 · 2026-12-05 01:01:24

````text
我先跑基线测试，核对总表的实际行序和机制页的组合条目，再按确认的范围修改两份 README 和测试文件。
````

#### 056 · 助手进度 · 2026-12-05 01:01:46

````text
基线的 3 项测试全部通过。我核对出三组需要分别标注覆盖的条目：Partial Rollout 与 Staleness、MoE 路由重放与训推对齐、变长打包与 VLM。Delta 将按总表显示 5/9，历史 PR 线索继续保留。
````

#### 057 · 助手回复 · 2026-12-05 01:02:54

````text
已按约定完成。**Post-Training Infra 总表是机制位置与跨仓覆盖的唯一依据**。30 个机制按所属 Domain 从 1 编号；机制页保留一句话白板原理、工业难点、代表 PR / Issue 和老系统类比，每项都能点击回到总表对应行。[总表](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:18) · [核心机制对照](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md:11)

| 已有专题 | 总表位置 | 跨仓覆盖 |
|---|---|---|
| Trajectory Management 对应的 TITO | Domain 01 · 第 4 项 | 5/9 |
| Transfer Queue | Domain 02 · 第 3 项 | 6/9 |
| Delta Weight Sync | Domain 04 · 第 4 项 | 5/9 |

组合讲解也逐项对应。例如 **Partial Rollout** 指向 Domain 02 第 2 项（7/9），**Staleness** 指向同域第 1 项（8/9）。阅读清单继续使用自己的固定编号，**#3 TITO 仍标为已读**。

4 项一致性测试全部通过。临时副本验证了 5 类错误能被检出，包括总表序号错误、机制页位置过期、覆盖冲突、专题错链，以及组合条目混写覆盖。修改白板原理措辞或个人进度均可正常通过。[一致性测试](/home/fredkeira/projects/dextermayhewjd.github.io/tests/test_post_training_reading_list.py:97)
````

#### 058 · 用户 · 2026-12-05 01:04:15

````text
我觉得这里的内容还是需要按我指的 Mechanism 下面的 readme 文件，应该是保持和 post training 下面的 readme 文件类型是一样的，也就是说它需要给出对应具体是在哪一个 domain，以及在视觉方面是相同的，这样可以简化对照的速度。
请在 Terminal 中给出你对这个 Table 对应修改的方式。
````

#### 059 · 助手回复 · 2026-12-05 01:04:32

````text
我理解你要改的是**读表的方式**。现在 `mechanisms/README.md` 把不同 Domain 的机制放在一张长表里，虽然每行都写了“Domain 02 · 第 3 项”，但你要先找到机制，再读它的位置。上层总表的顺序恰好相反：**先找到 Domain，再按序号找机制。** 我建议让两页都采用上层总表的方式。

### 一、两页使用相同的标题、顺序和前三列

| 页面 | 分组方式 | 每张表的前三列 | 后面的内容 |
|---|---|---|---|
| `post-training-infra/README.md` | `Domain 01` → `Domain 07` | **序号｜功能 / 机制｜覆盖** | 九个框架的状态、来源、精读入口 |
| `mechanisms/README.md` | 同样的 Domain 标题，同样的排列顺序 | **序号｜功能 / 机制｜覆盖** | 一句话白板原理、工业难点、代表 PR / Issue、老系统类比 |

**机制页取消单独的“总表位置”列。** Domain 已经写在小节标题里，位置已经写在第一列。把**机制名称做成指向总表对应行的链接**，就同时保留了视觉对照和点击跳转。

### 二、实际改完会长这样

下面用 **Domain 02** 示范。这三行与上层总表保持相同的名称、序号和覆盖。

#### Domain 02 · 异步调度、缓冲与长尾治理

| 序号 | 功能 / 机制 | 覆盖 | 一句话白板原理 | 工业难点 | 代表 PR / Issue | 老系统类比 |
| :-: | --- | :-: | --- | --- | --- | --- |
| 1 | 全异步解耦与 Staleness 控流 | 8/9 | rollout 持续生产样本，训练端按策略版本决定哪些样本仍可消费。 | 样本排队期间权重已经更新，怎样识别过旧样本并限制继续接纳。 | AReaL #52、verl #1769 | 流水线反压 |
| 2 | 长尾中断续跑（Partial Rollout / APRIL / Abort） | 7/9 | 慢轨迹可以先中断，保留可恢复状态，稍后继续生成。 | 中断时哪些前缀和工具状态已经保存，续跑会不会重复执行工具。 | Slime #2、Miles #190 | 抢占式调度 |
| 3 | 独立异步缓冲队列（TransferQueue / ReplayBuffer） | 6/9 | 生产方交付完成组或轨迹行，消费方按本轮需要领取。 | 消费变慢时，Slime 在接纳新任务前限流，Miles 的默认缓冲区在写满时挂起生产协程。 | verl #3649 · [专题与九仓实现](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/README.md) | 生产者–消费者缓冲区 |

这样，你从总表看到 **Domain 02 第 2 项**，切到机制页，仍然看 **Domain 02 第 2 项**。原先合在一起讲的 Partial Rollout 和 Staleness 可以在表后保留一句关系说明：**一条轨迹中断后如果跨策略版本续跑，就同时涉及第 2 项的状态恢复和第 1 项的陈旧度判断。** 既保留机制之间的联系，也能逐行对照。

### 三、没有精读内容的行，保留总表序号

这是我认为最重要的细节。**总表负责列全 30 项，机制页负责展开已有解释的项。** 例如，Domain 01 当前有内容的是第 **1、3、4** 项，机制页就显示 **1、3、4**。TITO 始终是 **Domain 01 第 4 项**。将来补入第 2 项“Rollout 投机解码 / MTP”，直接插回原位置。

同样，**Trajectory Management 是专题名，TITO 是总表机制名**。机制页的“功能 / 机制”列写 **TITO / Token 级连续轨迹**；该行的精读入口写 **Trajectory Management**。这样能一眼认出是总表里的哪一项，也能找到你已经读过的材料。

我建议保留完整的 **Domain 01–07** 标题。某个 Domain 暂无机制说明时，只放一句“本 Domain 暂无已整理的机制说明”及总表入口。这样翻阅两份文件时，小节顺序也一致。

### 四、对应调整校验方法

现有校验读取每行的“总表位置”文字。改版后，改为从三个视觉位置取值：

1. 从**小节标题**读 Domain。
2. 从**第一列**读序号，从**第二列链接**读稳定机制 ID。
3. 用 ID 找到总表行，核对 Domain、序号和第三列覆盖，并检查同一 Domain 内按总表序号递增。允许跳号，禁止重排编号。

**最终建议：两页同 Domain、同序号、同机制名称、同覆盖；总表向右看“哪些框架有”，机制页向右看“怎么做、难在哪、证据是什么”。** 这次排版调整只涉及机制页及其校验逻辑，`Current Reading List` 继续保留个人阅读编号和进度。本轮仅给出终端草案，未执行命令或修改文件。
````

#### 060 · 用户 · 2026-12-05 01:04:55

````text
但是这里需要横向铺开，而不是纵向展开。
````

#### 061 · 助手回复 · 2026-12-05 01:05:05

````text
可以。**Domain 和序号沿用总表，机制说明横向铺开。** 我会把上一版的七个 Domain 小节收成**一张连续的宽表**：每个机制占一行，向右依次读到覆盖、原理、难点、PR 和类比。同一 Domain 的行排在一起，序号直接沿用总表。

| Domain | 总表序号 | 功能 / 机制 | 跨仓覆盖 | 一句话白板原理 | 工业难点 | 代表 PR / Issue | 老系统类比 | 精读入口 |
|---|---:|---|:---:|---|---|---|---|---|
| 01 · Rollout 与轨迹样本构建 | 4 | TITO / Token 级连续轨迹 | 5/9 | 第二轮复用首轮真实采样的 token，再接上工具结果。 | 压缩或分支后，怎样让 token、logprob 和 loss mask 继续对齐。 | Slime #133 | 编译器保留中间表示 | [Trajectory Management](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/README.md) |
| 02 · 异步调度、缓冲与长尾治理 | 3 | 独立异步缓冲队列 | 6/9 | 生产方交付已完成的组，消费方按本轮需要领取。 | 消费变慢时，哪里停止接纳，哪里挂起写入，谁负责唤醒。 | verl #3649 | 生产者–消费者缓冲区 | [Transfer Queue](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/README.md) |
| 04 · 权重同步与低精度闭环 | 4 | 增量 / 差分权重同步 | 5/9 | 推理端持有基线，训练端发布足以重建下一版的变化。 | 基线版本不一致或分片布局不同时，怎样安全应用更新。 | Slime #1806、verl #6974 | 快照 + 增量日志 | [Delta Weight Sync](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/delta-weight-sync/README.md) |

这样对照时，**先看左侧的 `Domain 02 / 第 3 项` 确认与总表是同一个机制，再沿同一行向右读实现含义**。表里的机制名称链接回总表的稳定锚点；两项机制需要合讲时，仍各占自己的行，在“工业难点”中指出它们的交接关系。

有一个布局区别想和你确认：**你指的“横向铺开”，是上面这样把一个机制的全部属性向右铺开，还是希望把 `Domain 01｜Domain 02｜…｜Domain 07` 本身作为七个并排的列？** 这两种表的阅读方向不同。本轮只展示排版，没有修改文件。
````

#### 062 · 用户 · 2026-12-05 01:06:12

````text
我觉得这样比较合适。需要考量的点是，提前先把对应的 domain 行给空开。我觉得这样比较好，能够直接找到对应的内容。
````

#### 063 · 助手回复 · 2026-12-05 01:06:27

````text
我理解你说的“空开”是：**保留一张横向宽表，但提前为 Domain 01–07 各留一整行作为分组标识。** Domain 名称独占这一行，下面才放具体机制。这样扫第一列就能找到 Domain，再沿机制所在行向右读原理、难点、PR 和类比。

表格局部会像这样：

| Domain | 总表序号 | 功能 / 机制 | 跨仓覆盖 | 一句话白板原理 | 工业难点 | 代表 PR / Issue | 老系统类比 |
|---|---:|---|:---:|---|---|---|---|
| **Domain 01 · Rollout 与轨迹样本构建** | | | | | | | |
| | 1 | 外部 Agent Harness / 沙箱 / 工具环境 | 9/9 | 外部 Agent 经适配接口调用模型和工具，框架收集执行结果。 | 如何区分模型请求的转发者、工具的执行者和沙箱的管理者。 | | |
| | 4 | TITO / Token 级连续轨迹 | 5/9 | 第二轮复用首轮实际采样的 token，再接上工具结果。 | 上下文压缩或分支后，怎样保持 token、logprob 和 loss mask 对齐。 | Slime #133 | 编译器保留中间表示 |
| **Domain 02 · 异步调度、缓冲与长尾治理** | | | | | | | |
| | 1 | 全异步解耦与 Staleness 控流 | 8/9 | 采样与训练独立推进，消费端按策略版本判断样本能否使用。 | 样本排队期间策略已经更新。 | AReaL #52 | 流水线反压 |
| | 2 | 长尾中断续跑 | 7/9 | 暂停慢轨迹，保存可恢复状态，稍后续跑。 | 工具已经执行时，恢复后怎样避免重复副作用。 | Slime #2 | 抢占式调度 |

我建议定下两条排版约定：

- **Domain 行全部预留。** 即使某个 Domain 暂无整理好的机制，也保留它的标题行。用表格内的分组行留白，避免普通 Markdown 空行把宽表拆断。
- **机制行按总表位置插入。** 比如 D01 当前展开第 1、4 项，就保留 `1、4`；以后补第 2 项，直接插到中间。尚未核实的 PR 或类比可以留空。

最终的阅读路径就是 **扫 Domain 分组行 → 找总表序号 → 横向读整行**。本轮只确认排版，未修改文件。
````

#### 064 · 用户 · 2026-12-05 01:07:09

````text
但是还是要给出这边的精毒入口、代表 PR 和工业难点，以及这一系列的东西。我觉得这些是需要保留的?
````

#### 065 · 助手回复 · 2026-12-05 01:07:21

````text
对，**精读入口、代表 PR 和工业难点都要保留**。上一版示意表漏了最右侧的“精读入口”。你说的“空开”只作用于 **Domain 分组行**；每个机制仍然用一整行横向展示全部信息。

我建议最终固定为这 **9 列**：

| Domain | 总表序号 | 功能 / 机制 | 跨仓覆盖 | 一句话白板原理 | 工业难点 | 代表 PR / Issue | 老系统类比 | 精读入口 |
|---|---:|---|:---:|---|---|---|---|---|
| **Domain 02 · 异步调度、缓冲与长尾治理** | | | | | | | | |
| | 3 | 独立异步缓冲队列（TransferQueue / ReplayBuffer） | 6/9 | 生成端交出完成组，训练端按本轮需要领取数据。 | 消费端变慢时，Slime 在接纳新任务前检查积压；Miles 的默认缓冲区满时挂起生产协程。反压发生在哪一步，决定哪些任务还能继续运行。 | [verl #3649 · TransferQueue 集成](https://github.com/verl-project/verl/pull/3649) | 生产者–消费者缓冲区 | [机制正文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/transfer-queue-mechanism.md) · [各仓实现](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/README.md) |

三个容易混淆的入口各有用途：

- **功能 / 机制**链接回上层总表对应行，用来核对 Domain、序号、九仓状态和覆盖口径。
- **代表 PR / Issue**直达具体证据，链接文字写明它支撑哪个判断，例如“首次集成”“故障修复”或“设计提案”。
- **精读入口**优先放“机制正文”和“各仓实现”。只有检索底稿时就明确标为“检索底稿”，避免把材料状态写成已完成精读。

这样，**扫 Domain 行定位主题，看左侧三列对照总表，沿右侧五列读原理、难点、证据、类比和正文**。本轮仅确认表格结构，未修改文件。
````

#### 066 · 用户 · 2026-12-05 01:08:01

````text
以及工业难点和老系统对比之类的，尽量写得稍微全面一点，不要写得太简单。然后，如果你考虑好了的话，请给出最后的你打算按照我们之前或者说这里的内容全部都完整的转换一遍。
````

#### 067 · 助手回复 · 2026-12-05 01:08:39

````text
我打算把 `mechanisms/README.md` 完整转换成**一张按 Domain 分组的横向宽表**。上层 `post-training-infra/README.md` 继续决定机制名称、Domain 内序号和覆盖数字；机制页负责把同一行向右展开，讲清楚**它怎样工作、实现难在哪里、哪个 PR 值得看、可以借助哪个老系统理解、接下来去哪里精读**。

按我们前面核对过的内容，原有八组核心机制、两组补充线索和 Transfer Queue，拆开组合项后对应总表中的 **15 个机制**。这 15 项全部迁入，**Domain 01–07 全部预留分组行**。Domain 05 目前没有来自这批材料的独立条目，先保留分组位置。

下面是我准备采用的完整终端草案。落盘时，**“功能 / 机制”列链接到上层总表的稳定锚点**。PR 列列出原调研中的代表线索；有独立精读的给出正文和逐仓入口，其余明确标为检索底稿。

| Domain | 总表序号 | 功能 / 机制 | 跨仓覆盖 | 一句话白板原理 | 工业难点 | 代表 PR / Issue | 老系统类比 | 精读入口 |
|---|---:|---|:---:|---|---|---|---|---|
| **Domain 01 · Rollout 与轨迹样本构建** | | | | | | | | |
| | **1** | 外部 Agent Harness / 沙箱 / 工具环境 | **9/9** | 框架启动或接入外部 Agent，把模型请求送到推理服务，让工具在指定环境中执行，最后收回任务结果。 | 一次任务可能跨 CLI、Adapter/Proxy 和沙箱三个进程。要沿源码分清谁转发模型请求、谁真正执行工具、谁持有会话。尤其要追工具已执行但回包丢失的情形：框架重试哪一步，结果由谁认领，沙箱由谁回收？ | [verl #233](https://github.com/verl-project/verl/pull/233)；[AReaL #248](https://github.com/areal-project/AReaL/pull/248) | 可借用 **CI Runner** 理解：控制端发任务，Runner 准备环境、启动外部程序、收集产物。Agent 场景多了一层循环：程序运行途中还会反复请求模型、执行工具，因此任务 ID 要贯穿多轮调用。 | [跨框架检索底稿](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)。外部 Harness 专题待整理。 |
| | **3** | Prefix Cache 与会话亲和路由 | **7/9** | 尽量让同一会话回到持有可复用前缀 KV 的推理实例，减少重复 prefill。 | 同一实例可能缓存命中高但已过载，换实例能分散流量却要重算前缀。还要区分两类状态：对话历史由谁保存、推理 KV 放在哪里。实例退出后，即使历史能恢复，下一轮也可能要重新 prefill。 | [verl #3395](https://github.com/verl-project/verl/pull/3395)；[AReaL #421](https://github.com/areal-project/AReaL/pull/421) | 类似 **有状态服务的粘性会话**：请求回到同一节点可以复用本地状态。这里还要考虑前缀是否真正匹配、KV 是否已被驱逐，以及为了命中缓存增加了多少排队时间。 | [跨框架检索底稿](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) |
| | **4** | TITO / Token 级连续轨迹 | **5/9** | 第二轮复用第一轮实际采样出的 token IDs，追加工具结果，并保留与生成位置对齐的 logprob。 | 工具 JSON 改写、模板变化、BPE 跨边界合并，都可能让重新编码的序列偏离原采样序列。上下文压缩或分支后，还要判断哪段历史可以继续拼接、哪里另起一段，以及工具观察和共享前缀怎样设置 `loss_mask`。 | [Slime #133](https://github.com/THUDM/slime/pull/133)；[verl #6804](https://github.com/verl-project/verl/pull/6804) | 类似 **编译器保留精确的中间表示**。重新从展示文本构建内部表示，可能改变边界；直接保留原表示才能追踪当时发生的操作。RL 还要为生成位置保存采样概率和训练掩码。 | [Trajectory Management 正文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.md) · [Slime / Dressage 实现](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/README.md) |
| **Domain 02 · 异步调度、缓冲与长尾治理** | | | | | | | | |
| | **1** | 全异步解耦与 Staleness 控流 | **8/9** | 生成与训练独立推进，训练端根据生成时的策略版本决定哪些样本还能使用。 | 限流放在哪里会改变结果：提交前限流能减少无效生成，消费时淘汰才能看到样本最终有多旧。一条长轨迹还可能跨越模型更新，框架要明确版本记在任务、轨迹还是 token 上。 | [AReaL #52](https://github.com/areal-project/AReaL/pull/52)；[verl #1769](https://github.com/verl-project/verl/pull/1769) | 类似 **流处理流水线的反压**：下游积压会限制上游接纳。RL 多了策略版本这一维，同样排队十秒，期间发生零次或三次模型更新，对样本可用性的影响不同。 | [跨框架检索底稿](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) |
| | **2** | 长尾中断续跑（Partial Rollout / APRIL / Abort） | **7/9** | 先暂停拖慢整批实验的轨迹，保存可恢复状态，稍后接着生成。 | 中断时，生成前缀、模型版本、工具环境可能停在不同位置。要查清恢复的是 token 前缀、环境状态、部分结果，还是仅仅把原始 prompt 重新提交；它们对重复工具调用和训练数据一致性的影响不同。 | [Slime #2](https://github.com/THUDM/slime/pull/2)；[Miles #190](https://github.com/radixark/miles/pull/190) | 类似 **操作系统抢占与恢复**。操作系统有明确的寄存器、栈和程序计数器；Agent 的恢复点分布在模型服务、任务队列和外部工具中，需要框架分别约定。 | [任务领取与重试对照](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/implementations/task-leases-and-retry.md) |
| | **3** | 独立异步缓冲队列（TransferQueue / ReplayBuffer） | **6/9** | 生产端交付完成组或轨迹行，消费端按本轮需要选择数据，再读取字段或分片。 | Slime 本地 worker 在积压时限制新任务接纳，Miles 的默认缓冲区满时挂起写入协程，verl 则在分区里登记状态并选组。要分别定位**等待发生在哪里、读取是否等于领取、谁负责最终清理**。 | [verl #3649 · TransferQueue 集成](https://github.com/verl-project/verl/pull/3649) | 类似 **生产者–消费者队列**，可以用“谁写、谁等、谁唤醒”理解反压。但按键、分区和列读取的实现还像共享数据存储，消费一次未必立即删除。 | [机制正文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/transfer-queue-mechanism.md) · [四类实现与九仓报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/README.md) |
| **Domain 03 · 训练打包与训推一致性** | | | | | | | | |
| | **1** | Remove Padding / 变长序列打包 | **8/9** | 把不同长度的轨迹紧凑拼接，再用边界信息告诉训练算子每条样本从哪里开始、在哪里结束。 | 去掉 padding 后，attention 边界、位置编码、`loss_mask` 和 loss 归一化必须仍然对应原样本。叠加上下文并行时，还要追一条序列跨卡切分后，边界信息怎样交给各 rank。 | [verl #118](https://github.com/verl-project/verl/pull/118)；[NeMo-RL #381](https://github.com/NVIDIA-NeMo/RL/pull/381) | 类似 **紧凑内存布局配合偏移表**：数据连续存放，偏移决定每条记录的范围。边界写错，程序仍可能跑完，却让一条样本读到另一条样本的数据。 | [跨框架检索底稿](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) |
| | **2** | On-Policy Distillation（OPD） | **8/9** | 学生用当前策略生成轨迹，教师对这些实际生成的位置提供逐 token 监督。 | 要将教师输出和学生的 token 位置对齐，并控制教师推理吞吐、跨设备传输量及多教师切换开销。学生采样很快时，教师评分可能成为整个训练流水线的新瓶颈。 | [NeMo-RL #1006](https://github.com/NVIDIA-NeMo/RL/pull/1006)；[verl #7855](https://github.com/verl-project/verl/pull/7855) | 类似 **线上请求的旁路评分服务**：主路径产生真实样本，旁路服务补充评价。蒸馏的特殊之处在于评价结果要逐位置交回，并成为训练输入，因此必须追踪两边使用的序列和版本。 | [OPD 跨仓盘点](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) |
| | **3** | MoE 路由重放（R2 / R3） | **7/9** | 记录 rollout 实际选中的专家，让训练前向能按对应位置复用路由决策。 | 即使权重一致，批次布局、融合算子或低精度舍入也可能改变 Top-K 边界附近的专家选择。保存路由有显存和通信成本；样本重排、打包之后，索引还必须跟着原 token 移动。 | [Slime #387](https://github.com/THUDM/slime/pull/387)；[verl #2953](https://github.com/verl-project/verl/pull/2953) | 类似 **分布式调试的 record/replay**：记录会改变执行路径的决策，再重现它。固定专家选择只覆盖一类差异，其他数值计算仍需独立检查。 | [跨框架检索底稿](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) |
| | **4** | 训推分布对齐（Mismatch / TIS / MIS / TOP） | **5/9** | 对照 rollout 采样概率与训练端重算概率，检测偏移，并按算法约定进行加权、截断或过滤。 | 先排除 token、mask、策略版本和采样设置的错配，再判断剩余偏差是否来自后端数值行为。否则一个异常概率比可能同时混入“样本太旧”和“同版本后端不同”两种原因。 | [SkyRL #145 · 截断重要性采样](https://github.com/skyrl-project/SkyRL/pull/145)；[verl #3984](https://github.com/verl-project/verl/pull/3984) | 排查方式类似 **双系统对账**：先确认同一输入、同一版本，再比较输出。概率修正还涉及统计取舍，权重过大和截断过强会产生不同后果。 | [跨框架检索底稿](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) |
| **Domain 04 · 权重同步与低精度闭环** | | | | | | | | |
| | **2** | FP8 / NVFP4 / QAT 训推低精度闭环 | **8/9** | 训练导出的数值表示、量化参数和布局，需要能被推理后端一致解释。 | 训练端和推理端可能使用不同的量化粒度、scale 布局和算子。还要核对哪些层保留较高精度。只看文件成功加载，会漏掉已经反映在生成 logprob 上的数值偏差。 | [SkyRL #169](https://github.com/skyrl-project/SkyRL/pull/169)；[verl #7971](https://github.com/verl-project/verl/pull/7971) | 类似 **跨系统的序列化协议**：生产端写出的字段要由消费端按同一契约解释。低精度权重除了格式兼容，还涉及舍入和误差传播，因此最终要看模型行为。 | [低精度跨仓盘点](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) |
| | **3** | LoRA 在线发布 / Multi-LoRA RL | **7/9** | 发布新的 adapter 版本，让请求按约定选择版本，并在旧版本不再使用时回收它。 | 长会话进行到一半时发布新版，框架要决定该会话继续绑定旧版还是切换新版。多版本并存还要协调加载、路由和释放，避免正在生成的请求引用已经回收的 adapter。 | [SkyRL #389](https://github.com/skyrl-project/SkyRL/pull/389)；[verl #4632](https://github.com/verl-project/verl/pull/4632) | 类似 **不可变版本发布与 RCU**：新读者取得新版本，旧读者完成后再回收旧对象。这里的“读者”可能是跨多轮请求的 Agent 会话，其寿命长于一次 HTTP 请求。 | [LoRA 跨仓盘点](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) |
| | **4** | 增量 / 差分权重同步（Delta / DTE / DCS） | **5/9** | 推理端持有基线权重，训练端发布足以重建下一版的变化，接收端核对基线并应用更新。 | 漏版本、局部应用失败或跨 rank 布局不匹配，都可能产生一份能够运行但参数混杂的模型。还要区分“差分文件已发布”“主机 checkpoint 已重建”和“推理 GPU 已切换”三个完成时刻。 | [Slime #1806](https://github.com/THUDM/slime/pull/1806)；[verl #6974](https://github.com/verl-project/verl/pull/6974)；[Relax 设计 Issue #410](https://github.com/redai-studio/Relax/issues/410) | 类似 **数据库快照 + 增量日志**：基线正确、更新有序，才能重建目标状态。模型同步额外面对训练与推理分片布局不同，以及多块 GPU 何时共同完成版本切换。 | [机制正文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/delta-weight-sync/delta-weight-sync-mechanism.md) · [九仓报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/delta-weight-sync/README.md) |
| **Domain 05 · 执行引擎、资源拓扑与服务化** | | | | | | | | |
| **Domain 06 · 多模态与全模态扩展（VLM / Omni）** | | | | | | | | |
| | **1** | VLM / Omni 全模态 RL 训练闭环 | **9/9** | 将图像等模态输入与文本 token 的对应关系贯穿生成、轨迹保存和训练重建。 | 动态分辨率会改变视觉 token 数量；多图、占位符、位置编码和序列打包必须保持同一映射。定位错误时，要沿同一张图查它在请求、模型输入和训练 batch 中分别落在哪些位置。 | [verl #8300](https://github.com/verl-project/verl/pull/8300) 等原有组合调研线索；落盘前核对其具体支撑范围 | 类似 **多轨媒体的时间轴对齐**：文本和视觉内容各有表示，但必须共享正确的定位关系。这里对齐的单位进一步细化为 token、视觉网格和位置编码。 | [多模态跨仓盘点](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md) |
| **Domain 07 · 千卡稳定性、容错与可观测性** | | | | | | | | |
| | **1** | Straggler 诊断与弹性容错恢复 | **5/9** | 将任务、worker 和节点事件关联起来，定位拖慢整批实验的环节，再选择隔离、迁移或局部恢复。 | 一个“慢 rollout”可能卡在排队、模型生成、外部工具或结果写入。恢复前还要判断哪些工作已经产生持久化结果，避免把重试放大成重复执行，或把节点故障误记为策略失败。 | [Slime #405](https://github.com/THUDM/slime/pull/405)；[Miles #100](https://github.com/radixark/miles/pull/100)；[verl #7770](https://github.com/verl-project/verl/pull/7770) | 类似 **分布式批处理的长尾任务诊断**：先区分慢任务与慢机器，再决定是否重新调度。Agent 任务还依赖外部工具和沙箱，单看 GPU 利用率往往无法定位瓶颈。 | [检索底稿与扩散矩阵](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/runs/v1-baseline/comparison/05_diffusion_matrix.md) |

**实际落盘时，我会特别处理三件事：**

1. **保留原有调查线索。** 表里放最能说明该行机制的代表 PR；原来一组多个 PR 的补充线索继续放在表后的折叠区。拆分旧组合行时，逐个核对 PR 究竟支持哪一项。证据只支持组合场景的，就保留这个说明。
2. **统一“工业难点”和“老系统类比”的写法。** 工业难点至少写清**什么条件下会出问题、问题落在哪次交接**。类比至少写清**旧系统里哪个对象或动作能帮助理解，以及到了 Agent/RL 场景多了哪一个约束**。这两列才有实际阅读价值。
3. **同步改校验，保护分组行和留空位置。** 测试检查七个 Domain 分组行及其顺序；每条机制行通过链接回到总表，核对所属 Domain、原序号和覆盖；允许跳号和暂时空组。再检查专题正文、框架报告和检索底稿的本地入口。**这次需要修改的只有 `mechanisms/README.md` 和对应测试文件**；上层总表已经具备所需序号与锚点。

本轮给出的是**完整转换草案**，尚未执行命令或修改文件。
````

#### 068 · 用户 · 2026-12-05 01:08:51

````text
好的，那么请按照这种方式，完整地转换一下这里 mechanism 的 readme 内容吧。
````

#### 069 · 助手进度 · 2026-12-05 01:09:09

````text
我会按确认的九列草案转换机制页，保留七个 Domain 分组、原有 PR 线索和精读入口。随后更新本地校验，确认每条机制的序号、覆盖和链接都能对回上层总表。
````

#### 070 · 助手进度 · 2026-12-05 01:10:40

````text
核对 PR 线索时发现了两处需要纠正的归类：verl #8300 是共享前缀打包提案，verl #2953 讲的是截断重要性采样。我会保留这两条线索，把它们放到实际支持的位置，并为多模态和路由重放补上直接对应的 PR。
````

#### 071 · 助手进度 · 2026-12-05 01:11:53

````text
15 项机制已排进同一张九列表，Domain 05 保留了分组空行。现在我会用本地 Markdown 渲染器检查表格是否连续，并验证错组、跳号误填、覆盖写错和精读链接缺失能否被测试发现。
````

#### 072 · 助手回复 · 2026-12-05 01:12:37

````text
已将 `mechanisms/README.md` 转换为**一张连续的九列横向宽表**。Domain 01–07 各占一行，15 项机制按上层总表的原序号排列，Domain 05 已预留空行。[打开核心机制对照表](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md:9)

现在可以先找 Domain，再沿同一行查看**跨仓覆盖、白板原理、工业难点、代表 PR / Issue、老系统类比和精读入口**。工业难点具体写到故障发生在哪次交接；类比也说明了 Agent/RL 场景多出的约束。你关心的**外部 Agent Harness / 沙箱 / 工具环境**就在 Domain 01 第 1 项。[查看 Harness 条目](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md:12)

原调研的 **69 条 PR / Issue 线索全部保留**。拆分组合项时也校正了证据归属，例如 verl #8300 标为共享前缀打包提案，verl #2953 归入训推分布对齐。[补充证据与组合场景](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md:35)

本地渲染确认只有一张完整表格，4 项一致性测试全部通过。上层总表和个人阅读清单均保持原样。
````

#### 073 · 用户 · 2026-12-05 01:17:44

````text
当前每一条，无论是讲一句话白板原理、工业难点，还是老系统对比，是否觉得这边的讲解是得当的？哪些地方需要稍微简单一点？哪些地方需要稍微长一点？
````

#### 074 · 助手回复 · 2026-12-05 01:18:20

````text
整体上，这张表的**工业难点最值得保留**。我会优先改两类地方：一是白板原理里已经开始讲第二层实现，读者还没抓住机制就遇到了术语；二是有些类比只讲了“像什么”，还缺一句说明**这个类比能帮你预测什么行为**。[当前机制对照表](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md:9)

三列可以用三个不同的问题来审：

- **一句话白板原理**：读完能否说清“谁把什么交给谁”？这一列通常应该更短。
- **工业难点**：遇到什么具体条件，原本可行的办法就会出问题？这一列值得给一个故障场景。
- **老系统类比**：熟悉旧系统的人，能借它理解这里的哪一个动作？再点出一处差异就够了。

### 逐条判断

| 总表位置与机制 | 一句话白板原理 | 工业难点 | 老系统类比 |
|---|---|---|---|
| **01-1 · 外部 Agent Harness / 沙箱 / 工具环境** | **要改得更具体。** 现在一句里有启动、模型、工具、收尾四个动作，却看不清角色。可以写成“**Harness 负责一次 Agent 运行，Adapter 接通模型服务，工具执行器在指定环境里执行调用并返回结果。**” | **值得稍长，是最该展开的一行。** 用你熟悉的例子追一次：模型返回 `call` 后，谁发起执行、谁拿到 `4`、谁把它放回下一轮？再加“工具成功、回包丢失”这一处故障，就能看出各层的责任边界。 | **保留 CI Runner，稍短。** Runner 能解释启动、隔离和收集产物；Agent 特有的是同一次运行中会反复调用模型与工具。两句足够。 |
| **01-3 · Prefix Cache 与会话亲和** | **保留。** “把下一轮请求送回持有前缀 KV 的实例，减少重复 prefill”已经说清了动作和收益。 | **保留现有长度。** “有缓存的实例排队，空闲实例要重算”是很好的取舍。再用一句交代实例退出后，会话历史和 KV 分别从哪里来即可。 | **略短。** 粘性会话这个类比准确，保留“回到同一节点复用状态”就好，排队成本已在难点里讲过。 |
| **01-4 · TITO / Token 级连续轨迹** | **略改，比加长更重要。** 建议以“**历史前缀匹配时，下一轮沿用首轮实际采样的 token IDs，只编码新增的工具后缀**”开头。“前缀匹配时”能接上你已经读过的压缩分支。 | **稍短。** JSON 格式化、模板变化、BPE、压缩、共享前缀同时出现太多。主表只留两个后果：重新编码可能改变 token 边界；历史分支后，logprob 和 `loss_mask` 要重新对齐。其他例子已有精读正文。 | **稍短。** 编译器中间表示的类比可以保留，但你已经读过真实两轮请求，`call → 工具返回 4 → done` 比 AST 更容易帮你回忆。 |
| **02-1 · 全异步解耦与 Staleness** | **保留。** 生成与训练独立推进，再按策略版本判断样本是否可用，已经够清楚。 | **用例子替换术语。** “样本由 v7 生成，到训练端领取时已是 v10；框架在提交前限流，还是在领取时丢弃？”比同时罗列任务级、轨迹级、token 级版本更适合第一遍读。 | **保留。** “同样排队十秒，期间更新零版和三版的后果不同”是整张表里很好的类比边界。 |
| **02-2 · 长尾中断续跑** | **保留。** 暂停慢任务、保留恢复点、稍后接续，三步清楚。 | **值得稍长。** 明写两种结果：带着生成前缀继续，或拿原 prompt 从头再跑。两者都可能被界面叫作“重试”，但后者可能再次执行上一个工具。这个区别直接命中岗位的行为一致性。 | **稍短。** OS 抢占负责保存线程上下文；Agent 的恢复状态散在模型服务、队列和工具环境。保留这层映射即可。 |
| **02-3 · Transfer Queue** | **稍短。** 第一遍记住“完成的 rollout 先交给缓冲区，训练端凑够一批再领取”。按字段、分区和引用读取可以放到后面。 | **保留 Slime 与 Miles 的对照。** Slime 在**接纳新任务前**看积压，Miles 在**写入已满缓冲区时**挂起。两个实现回答的是同一个问题“究竟谁在等”，比并排写三个框架名更有帮助。verl 的按键清理可留给精读入口。 | **保留末句。** “读了一列之后，同一行还可能留给另一个组件补列”很重要，它说明了为什么普通 FIFO 队列的直觉到这里会失效。 |
| **03-1 · Remove Padding / 变长打包** | **稍短。** “把长短不同的样本紧凑拼在一起，用边界标记保留各自的范围。” | **加一个后果，减少一串术语。** 最好的一句是“边界错一位，样本 B 就可能看到样本 A 的 token，训练仍然能跑完”。然后再引出 mask、归一化和跨卡切分。 | **保留。** “连续内存 + 偏移表”与数据布局直接对应，是这张表里最准确的类比之一。 |
| **03-2 · OPD** | **保留。** 学生生成自己的轨迹，教师在这些位置提供监督，已经抓住 on-policy 的含义。 | **换一个更贴岗位的展开顺序。** 先讲框架要新增哪次教师调用、结果凭什么关联到学生 token，再讲教师吞吐成为瓶颈。Top-k KL 和异构拓扑适合第二遍读。 | **值得保留。** 旁路评分服务很好理解，只需强调教师输出要逐位置回到训练端。 |
| **03-3 · MoE 路由重放** | **稍短。** 先说“记录每个 token 走过哪些专家，后续计算时重放这些选择”。 | **必须保留 R2/R3 的区别。** 以 verl 为例，R2 复用训练引擎记录的路由，R3 复用 rollout 路由。这个来源差异比先讲 FP8 舍入更重要，也能防止把两个名字当作同一种实现。 | **保留，压成两句。** Record/replay 固定了执行分支；同一分支里的数值计算仍可能有差异。 |
| **03-4 · 训推分布对齐** | **稍短。** “把同一 token 在生成端和训练端算出的 logprob 配对，查明偏差，再决定怎样使用这份样本。” | **值得稍长，但只展开一个关键区别。** **旧策略生成的样本**和**同一版策略在不同后端算出不同概率**，表面都可能出现异常概率比，排查入口却不同。这比铺开 TIS、MIS、TOP 三组缩写更有用。 | **保留双系统对账。** 先对业务键和版本，再对数值；最后一句提醒读者还要决定怎样给样本加权。 |
| **04-2 · FP8 / NVFP4 / QAT** | **稍短。** “训练端发布低精度权重及其量化参数，推理端按同一套表示加载。” | **用一次热更新讲透。** 例如权重更新到了 v2，某些块仍用了 v1 的 scale。文件能加载、请求能返回，但生成概率已经偏了。这个例子比同时列 Router、Norm、块布局更有辨识度。 | **稍短。** 序列化协议能解释字段和布局兼容；低精度计算还须验证数值行为。 |
| **04-3 · LoRA 在线发布** | **保留。** 发布版本、绑定请求、释放旧版本，生命周期很清楚。 | **用一条会话稍微展开。** “会话用 v3 的 adapter 开始，第十轮时发布 v4。谁决定第十一轮用哪版？谁还持有 v3？”这两个问题足以串起会话绑定和安全回收。 | **保留。** RCU 的“旧读者结束后才能回收”很贴切。把“读者可能是一整段会话”保留下来。 |
| **04-4 · Delta Weight Sync** | **保留。** 基线、变化、新版本三个对象清楚，也避免把某个稀疏率当作通用前提。 | **保留现有长度。** “差分文件已发布 → 主机 checkpoint 已重建 → GPU 已切换”是三个不同的完成时刻。这句话比再列一个通信后端更能解释故障。 | **保留快照 + 增量日志即可。** 它已经解释基线、顺序与恢复；视频关键帧的第二个类比可以留在正文。 |
| **06-1 · VLM / Omni** | **保留。** 图像等输入与文本 token 的对应关系要从请求一直保存到训练端。 | **改成一个具体例子。** 两张不同分辨率的图产生不同数量的视觉 token。打包以后，第二个占位符还能否找到第二张图？先讲通这个问题，再提 M-RoPE。 | **建议换类比。** “多轨媒体时间轴”容易让人以为主要问题是时间同步。**文档排版里的图像占位符与素材索引**更贴近这里的问题；模型额外需要记录一张图展开成哪些 token 位置。 |
| **07-1 · Straggler 诊断与弹性恢复** | **保留。** 先定位慢在哪里，再选隔离、迁移或恢复，顺序正确。 | **值得稍长，也是岗位重点。** 用一个现场问题展开：“同一批任务里只有一个 Pod 慢。时间花在等模型、跑工具，还是写结果？其他 Pod 上的同类任务也慢吗？”比较同类任务与同一节点，才能决定该重试任务还是隔离节点。 | **保留批处理长尾诊断。** 最值得留的一句是“GPU 空闲可能意味着工具仍在执行”，它把旧系统的诊断经验接回了 Agent 场景。 |

**如果只改五处，我会优先改外部 Harness、TITO、Transfer Queue、训推分布对齐和 VLM。** 前三项与你已有的 Slime 阅读直接相连，第四项需要把两种偏差分清，第五项的旧系统类比可以更准确。**Delta、LoRA、变长打包已经比较得当**，保留它们各自最具体的那句话就好。

本轮是内容评审，未修改文件。
````

#### 075 · 用户 · 2026-12-05 01:18:32

````text
按照这样修改吧
````

#### 076 · 助手进度 · 2026-12-05 01:18:43

````text
我会按刚才的逐条评审修改 15 项机制的解释：白板原理突出核心动作，工业难点写清具体故障和交接，老系统类比保留最有帮助的一层。改完会核对表格结构、PR 和精读入口，并运行本地一致性测试。
````

#### 077 · 助手回复 · 2026-12-05 01:19:45

````text
已按逐条评审修改了 15 项机制的讲解。8 条白板原理做了精简或澄清，15 条工业难点和老系统类比都已调整。[查看完整对照表](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md:9)

- **Harness 与 TITO** 现在沿同一次 `call → 工具返回 4 → 下一轮请求` 展开：前者讲清谁转发、谁执行，后者讲清什么时候可以复用真实 token、哪些位置参与损失。[Domain 01](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md:11)
- **异步与长尾** 改用具体场景：v7 生成的样本到 v10 才被领取、中断后只能从原 prompt 重跑，以及 Slime 和 Miles 的生产者分别在哪里等待。[Domain 02](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md:15)
- **VLM** 改用“图像占位符与素材索引”作类比，用两张不同分辨率的图说明打包后怎样核对视觉 token 的归属。[Domain 06](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md:29)

已核对改动仅涉及三列讲解文字。九列表格渲染正常，4 项一致性测试通过。
````

#### 078 · 用户 · 2026-12-05 01:25:45

````text
好的，那么看一下，根据我们之前的判断，我们下一步需要看哪个内容。
````

#### 079 · 助手回复 · 2026-12-05 01:26:12

````text
**这轮建议先看 Domain 01 · 第 1 项「外部 Agent Harness / 沙箱 / 工具环境」**。之前按岗位优先级，我们推荐过 Domain 07 的「自动化评估体系」；而你后来明确想弄清 **Slime 的 Harness、Adapter 和外部工具环境怎样接在一起**。现在表格已经整理好，可以接回这个具体问题。[机制表中的 Harness 条目](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md:12)

**下一步只跟一次工具调用，由 Slime 启动 Claude CLI 开始。** 沿用你在 TITO 里读过的 `call → 工具返回 4 → 下一轮请求`，这次观察三个交接：

1. **启动**：谁启动 CLI？Harness 把哪个模型服务地址和会话标识交给它？
2. **调用**：模型生成 `call` 后，Adapter 把回复交给谁？谁真正发起工具执行，工具在哪个环境运行？
3. **返回**：工具得到 `4` 后，谁把它放进第二轮请求？沿同一任务，能否区分模型回复、工具结果和最终任务结果？

**读到能画清 `Harness → CLI → Adapter → 模型服务`，并在图上指出工具执行与结果返回的位置，这一轮就够了。** 随后接 **Domain 07 · 第 3 项「自动化评估体系」**，沿同一个任务继续追“最终产物由哪个 Verifier 接收、怎样得到分数”。[Slime 的 CLI 接入位置]‌(https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/claude_code.py#L83-L102) · [自动化评估条目](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:78)
````

#### 080 · 用户 · 2026-12-05 01:33:58

````text
好的，那么记得，你推荐我现在要看的是《Trajectory Man》，是这里的沙箱，外部 Agent Harness 的沙箱和工具环境，对吗？
问题是我现在想要知道的内容是：这里的 Agent Harness 的沙箱环境，说的是 Kachaba 的 Harness。那么其实我们在这里的 Trajectory 的部分已经了解了对吗？或者说，当前的这个机制已经在 Trajectory Management 当中显示出来了。但是，我们之前阅读的内容，只有 SLIME 和 Dressage。那么我现在在想的事情是，我们是否要采用和 DeltaWaterSync 一样的方式来完善这里的这个 Trajectory Management？你觉得呢？因为这里的这个 Trajectory Management 其实既包含了沙箱，同时也包含了 Token In、Token Out 的部分，这个部分是耦合的?
你打算怎么修改这里的 Tradery Management？当然，我们肯定不需要修改其中的 ReadMe 文件本身，不是 ReadMe 文件，而是这个 Tradery Management 文件本身。因为我觉得这里 Tradery Management 的这个处理方式还是挺好的?
````

#### 081 · 助手回复 · 2026-12-05 01:34:15

````text
**现在建议你读的是 Domain 01 · 第 1 项「外部 Agent Harness / 沙箱 / 工具环境」。可以从已经读过的《Trajectory Management》接过去。** 如果你说的 “Kachaba” 指的是**可插拔 Harness**，那正是 Slime 这一侧值得观察的入口。[机制表中的 Harness 条目](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md:12)

### 之前在 Trajectory Management 里，已经看到了哪一部分？

| 部分 | 之前已经讲到 | 这次值得继续追 |
|---|---|---|
| **Harness 与模型接入** | Slime 给 Claude CLI 配置 Adapter 地址；Dressage 让 CLI 先访问容器内的 `RolloutLLMProxy`，再转给外部 Proxy。我们已经看到**外部 Agent 怎样接入模型调用链**。 | 换一个 Agent 或 Coding CLI 时，框架要求 Harness 提供什么接口？启动、等待、结果收集和清理由谁负责？ |
| **工具与沙箱** | 已经跟过模型生成 `call`、CLI 发起工具调用、结果 `4` 进入下一轮请求。 | **工具真正在哪个进程、哪个环境里运行？** 谁创建和回收环境？工具执行成功但结果没有送回时，谁决定重试？之前的轨迹讲解没有把这段生命周期完整展开。 |
| **TITO 与训练轨迹** | 已经对照两仓讲过历史前缀怎样匹配、真实 token 怎样续接、上下文压缩后怎样分段，以及会话收尾时怎样导出 `Sample` 和 `loss_mask`。 | 以后补其他框架时，可以沿用这套观察方法，查它在哪一层保留 token、在哪里导出样本。 |

[Slime 的两轮调用记录](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/reports/slime.md) · [Dressage 的两层 Proxy 与轨迹交付](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/reports/dressage.md)

**Harness、沙箱和 TITO 在同一次任务里有交接，但实现上可以独立变化。** 用你熟悉的例子说，**工具结果 `4` 是最清楚的交接点**：往前追，是谁执行工具、在哪里算出 `4`；往后追，是谁把 `4` 放进第二轮上下文、怎样接回首轮 token、训练时为什么把工具位置的 mask 设为 0。换一个沙箱后端，后一段轨迹逻辑可以继续复用；同一个 Harness 也可以接入采用不同轨迹记录方式的框架。

### 我建议借用 Delta Weight Sync 的逐仓报告方式，保留 Trajectory Management 正文

你认可的《Trajectory Management》已经有一条连贯主线：**同一个 CLI 的两次请求 → 历史续接 → 训练样本**。我的建议是保留这篇正文和现有 README，把扩充工作放在两处：

1. **完善轨迹专题，就补 `trajectory-management/reports/`。** 先在 Slime、Dressage 两份报告里各补一个很短的“与 Harness 的交接”小节，标明源码版本、谁交出工具结果、谁接成下一轮请求。以后增加第三个框架时，也用同一份两轮场景写报告。这样可以扩展框架覆盖，同时保留原正文的阅读体验。
2. **系统读沙箱，就单独展开 Domain 01 · 第 1 项。** 这个专题的主问题是“外部 Agent 怎样启动、工具在哪里执行、任务怎样结束”。可以沿用 Delta Weight Sync 的组织方式，先写共同机制，再按**框架 + 固定版本**记录真实调用。读到工具结果进入下一轮时，直接链接回已有的轨迹正文。

**就你现在的学习进度，我会先追 Slime 的一个问题：Claude CLI 收到模型返回的 `call` 后，究竟是谁、在哪个环境里执行它并得到 `4`？** 这个入口既复用了你已经读过的内容，又能把 Harness 与沙箱真正缺的那一段补出来。本轮仅给出建议，未执行命令或修改文件。
````

#### 082 · 用户 · 2026-12-05 01:36:17

````text
SLIME 的 Cloud CLI 是在沙箱中发送的请求，接收到的是对应的 TRAJECTORY STORE 直接和沙箱进行的连接。之后的内容是通过 CLI 去向 TRAJECTORY STORE 或者说 Management 的部分去发送对应的信息。发送完了之后，这样一轮轮的循环，环境是在沙箱当中执行的环境。
````

#### 083 · 助手回复 · 2026-12-05 01:36:32

````text
你说的**多轮循环**是对的。需要校正的是其中一条连接：在我们读过的 Slime 示例里，**Claude CLI 每一轮都把 HTTP 请求发给 `AnthropicAdapter`。轨迹由 Adapter 调用 `TrajectoryManager.record_turn` 写入。** CLI 通过发起模型请求间接留下轨迹，没有直接调用 `TrajectoryManager` 的接口。[Slime 实现报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/reports/slime.md)

沿你熟悉的工具结果 `4` 看，这个区别最清楚：

1. **第一轮**：Claude CLI 向 Adapter 发请求。Adapter 请求 SGLang，拿到模型生成的工具调用 `call`，构造给 CLI 的回复，并把本轮生成记录交给 `TrajectoryManager`。
2. **工具执行**：CLI 发起工具调用，得到结果 `4`。如果这次运行把工具部署在沙箱里，沙箱就是这一步的执行环境。仅凭轨迹图，还不能确定具体使用了哪个沙箱后端。
3. **第二轮**：CLI 把包含 `call` 和 `4` 的消息再次发给 **Adapter**。Adapter 查回首轮真实 token，接上工具结果，再请求模型生成 `done`。随后，Manager 的轨迹树里就有了这两轮的关系。
4. **会话收尾**：rollout 侧发起收尾，从累计轨迹组装训练 `Sample`。[两轮怎样成为训练样本](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.md:341)

你提到的 **`TrajectoryStore`** 是我们对照 **Dressage** 时看到的组件：逐轮记录先由 `SessionManager` 管理，外部 Proxy 在会话收尾时把完整轨迹段发布给 `TrajectoryStore`，再由 rollout 取回。[Dressage 实现报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/reports/dressage.md)

所以，你这段理解可以收成一句准确的话：**Claude CLI 在任务环境里运行工具，并把工具结果带进下一轮模型请求；Adapter 接收请求并记录模型交互；TrajectoryManager 在会话收尾时把这些记录交成训练样本。** 下一处最值得核对的，就是第 2 步里 **工具执行器和沙箱的实际边界**。
````

#### 084 · 用户 · 2026-12-05 01:41:01

````text
别烦我了。我的意思是，这里的 Traceory Management 同时既归 Sandbox，它同时又属于 Token in Token out 的部分。那么我不知道在当前的 Mekanism 当中，它应该是分开来呢，还是说直接把这一个机制全都放在 Traceory Management 的对应的下面？我想是这样的一件事情。然后整体上面又需要如何和 Delta Weight Thinx 来对齐，这样能够了解绝大多数别的框架是如何实现的。
````

#### 085 · 助手回复 · 2026-12-05 01:41:10

````text
我刚才把你的**专题归类问题**答成了调用链问题。我的建议是：**保留一个 `Trajectory Management` 专题，让 Sandbox / Harness 和 TITO 成为同一篇专题里的两个观察点。总表仍保留两行，两行都指向这个专题。**

| 总表位置 | 在 `Trajectory Management` 里看什么 |
|---|---|
| **Domain 01 · 第 1 项：外部 Agent Harness / 沙箱 / 工具环境** | 一条轨迹**怎样产生**：谁启动 Agent，工具在哪里执行，工具结果怎样回到下一轮请求。 |
| **Domain 01 · 第 4 项：TITO / Token 级连续轨迹** | 同一条轨迹**怎样保真并交给训练端**：谁保存真实 token 和 logprob，下一轮如何续接，最后如何导出 `Sample`。 |

两部分在**工具结果进入下一轮请求**这个位置接起来，所以沿同一个任务读最自然。沙箱的创建限流、Pod 排障和资源回收，继续归 **Domain 01 · 第 6 项「沙箱编排、限流与排障」**。

**与 Delta Weight Sync 对齐的地方，是逐仓报告的写法。** 保留你认可的 Trajectory Management 正文，以现有 Slime、Dressage 两仓为起点。以后每增加一个框架，就在 `trajectory-management/reports/` 下加一份带版本的报告，用同一条链来对照：

**Agent 入口 → 工具执行环境 → 工具结果回流 → token / logprob 留存 → 训练样本导出。**

这样，即使某个框架接入了外部 Harness，但只保留文本轨迹，也能准确写出它实现到了哪一步。**现有正文保留，后续主要扩充 `reports/`，让不同框架回答同一组问题。**
````

#### 086 · 用户 · 2026-12-05 01:42:19

````text
我也觉得这样比较合理。那么，你打算如何修改当前的某些 README 文件？请给出具体方案。
````

#### 087 · 助手回复 · 2026-12-05 01:42:39

````text
我建议改 **3 份 README，加 1 处机制映射**。核心是把关系写清楚：**总表中的两个机制，共用一个 Trajectory Management 专题；专题内部沿同一条轨迹，从两个角度观察。**

| 文件 | 具体修改 |
|---|---|
| [Post Training Infra 总表](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md) | **Domain 01 第 1 项**增加「Trajectory Management · Harness 与工具结果回流」入口。**第 4 项**已有轨迹管理入口，把链接文字明确为「Trajectory Management · TITO 与样本导出」。两行保留各自的总表序号、证据和覆盖率。 |
| [机制对照表]( /home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md) | 保留第 1 项和第 4 项两行，只调整最右侧的**精读入口**。第 1 项从「Agent 如何接入、工具结果怎样回到下一轮」进入；第 4 项从「真实 token 如何续接、`loss_mask` 如何导出」进入。两处都能打开同一组逐仓报告。 |
| [Trajectory Management 专题 README](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/README.md) | 这是主要修改。开头说明本专题对应总表 **D01 第 1 项和第 4 项**，给两个观察点各设一个固定锚点。保留现有按两轮请求展开的正文导航，把下面的框架报告表扩成可持续添加其他仓库的对照入口。 |
| [机制配置 `domains.json`](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/funnel_config/domains.json) | 给 `agent_sandbox_harness` 增加与 `tito_token_continuity` 相同的 `reading_topic`，都指向 `mechanisms/trajectory-management/README.md`。这样共享专题的关系可以由现有一致性测试核验。 |

**专题 README 中，最重要的是这张逐仓对照表。** 我会在现有两行的基础上改成下面这样：

| 框架 / 固定版本 | Harness、工具与沙箱这一侧 | TITO、轨迹与训练这一侧 | 逐仓报告 |
|---|---|---|---|
| Slime · `18868a79` | Claude CLI 通过 Adapter 接入模型，工具结果随下一轮请求返回。具体工具执行位置以该运行路径的源码为准。 | Adapter 续接真实 token，TrajectoryManager 沿消息树导出 `Sample`。 | [Slime 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/reports/slime.md) |
| Dressage · `3e3142fe` | CLI 请求容器内的本地 Proxy，再转给外部 Proxy；这条路径可以定位模型请求如何跨越容器边界。 | SessionManager 记录逐轮步骤，收尾时发布轨迹段，rollout 取段后转成 `Sample`。 | [Dressage 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/reports/dressage.md) |

**与 Delta Weight Sync 对齐的方式**，就是以后每研究一个框架，都用这两列提出相同的问题，再把真实函数、调用位置和版本证据写进 `reports/<repo>.md`。其中，“CLI 在容器里”“工具在沙箱里执行”“框架保留原始 token”是三个需要分别核实的事实；证据只支持其中一部分，就只填写那一部分。

你已经读过并认可的 **`trajectory-management-mechanism.md` 正文保留**。这次先把专题归属和逐仓导航接好。个人进度也继续按总表条目记录：**TITO 已读**是第 4 项的记录，Harness 的阅读进度单独确认。此轮仅给出方案，未修改文件。
````

#### 088 · 用户 · 2026-12-05 01:44:11

````text
但我在想，第一部分是否应该采取一种集联的方式？因为外部 Agent Harness 的沙箱等，目前社区的一种方案是 Dressage 中提到的直接定义一个黑箱的 Agent Harness，或者白箱的 Agent Harness。那么按照这样子的话，需要考虑的内容是，是否应该把这样的一个概念对应到 Mechanism 当中？但是相对应的 Mechanism 应该是有多种不同的实现方法，这是我的理解?
````

#### 089 · 助手回复 · 2026-12-05 01:44:25

````text
**对，你的理解是合理的：一个 Mechanism 对应一个共同的工程问题，社区可以用多种方式实现它。** 如果你说的“集联”是把**总表机制 → 接入方式 → 各仓具体实现**逐层连起来，我建议第一部分就这样组织。

总表仍保留 **Domain 01 第 1 项「外部 Agent Harness / 沙箱 / 工具环境」**。进入 Trajectory Management 后，第一部分先问一个能区分实现的问题：**Agent 的多轮执行循环由谁控制，训练框架能在哪个位置观察和记录它？**

| 接入方式 | 循环由谁控制 | 轨迹从哪里采集 |
|---|---|---|
| **黑箱 Harness 接入** | 外部 Agent 或 Coding CLI 自己决定何时请求模型、执行工具、进入下一轮。 | 框架从可观察的边界采集，例如模型请求、模型响应和最终产物。Dressage 的黑箱 CLI 经本地 Proxy 转到外部 Proxy，就是一个具体例子。仅观察模型请求时，工具内部执行细节还需要其他证据。 |
| **白箱 Harness 接入** | Agent 向框架开放执行步骤或回调。具体实现中，可以由框架驱动循环，也可以由 Agent 驱动并暴露事件。 | 框架能在开放的步骤上直接记录模型调用、工具调用、观察结果和终止原因。哪些步骤真正可见，需要逐仓查源码。 |

这里有一个重要区别：**黑箱／白箱描述的是 Agent 向框架开放多少控制和观测能力；沙箱描述的是工具或进程在哪里运行、如何隔离。** 一个黑箱 CLI 可以在容器里运行，白箱 Agent 也可以把工具送进同一个沙箱。所以逐仓比较时，应该分别填写“循环归谁”和“工具在哪里执行”。

这也解释了为什么它们适合与 TITO 放在同一篇专题里。沿你熟悉的例子：

- **Harness 这一侧**追到：模型生成 `call` 后，谁执行工具，结果 `4` 从哪个边界回到下一轮？
- **TITO 这一侧**从同一处接着追：准备下一轮输入时，谁还能拿到首轮真实 token，怎样把工具结果接上，最后如何导出训练样本？

**两部分通过同一次交互连起来，逐仓报告分别核实两种能力。** Dressage 的黑箱模型接入路径已经能从现有报告展开；白箱路径可以先作为待对照的实现方式，等找到具体入口和版本再填写。Slime 也应按具体 Harness 和运行路径判断，一个仓库可以同时提供多种接入方式。[Dressage 现有报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/reports/dressage.md) · [Slime 现有报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/reports/slime.md)

我的具体建议是：**在机制表第 1 项的工业难点中点出“循环控制权与观测边界”，在 Trajectory Management 的专题 README 中展开黑箱／白箱两种接入方式，再按 Delta Weight Sync 的做法，用带版本的 `reports/<repo>.md` 记真实实现。** 现有轨迹正文继续保留。
````

#### 090 · 用户 · 2026-12-05 01:45:16

````text
总表应该只保留路由功能对应的具体 mechanism 中才需要保留对应的月经毒入口，经毒入口当中才会给出不同的 repo 的实现方式。我觉得是这样的一种层级。
如果按照这样的层级，应该如何修改对应文件夹的 README、两个 README 以及子对应 mechanism 当中，是应该如何使用链接将它们连在一起？
````

#### 091 · 助手回复 · 2026-12-05 01:45:36

````text
我赞成这个层级。**总表负责“找到机制”，机制对照页负责“理解机制并进入精读”，具体专题负责“比较各个 repo 的实现”。** 我会调整上一版方案中的一处：**上层总表的机制行，只链接到 `mechanisms/README.md` 的对应行；逐仓报告的入口统一放在具体专题里。**

### 三层 README 怎样分工

| 层级 | 文件 | 这一层放什么 | 点击后去哪里 |
|---|---|---|---|
| **① 总浏览表** | `post-training-infra/README.md` | Domain、总表序号、机制名称、九仓覆盖和调查来源。将现有“精读 / 锚点”列改成**机制入口**。 | 跳到 `mechanisms/README.md` 中**该机制的具体行**。 |
| **② 机制对照表** | `post-training-infra/mechanisms/README.md` | 保留现在的九列宽表，包括白板原理、工业难点、代表 PR、老系统类比。最右侧**精读入口**链接到具体专题的对应小节。 | 跳到 `<专题>/README.md#对应观察点`。 |
| **③ 专题精读入口** | 例如 `mechanisms/trajectory-management/README.md` | 给出完整机制正文，并按**框架、固定版本、实现方式、源码报告**组织阅读。黑箱／白箱、模型代理、工具执行位置、TITO 采集点等差异在这里展开。 | 读共同主线点 `trajectory-management-mechanism.md`；查具体框架点 `reports/slime.md` 或 `reports/dressage.md`。 |

其中，**代表 PR 和逐仓实现报告职责不同**。机制对照页可以保留一个代表 PR，帮助读者核实这一行的关键判断；完整的调用链、启用条件、版本和框架差异由第③层承接。

### 用你关心的 Harness 和 TITO 看实际链接

这两个机制**各有自己的总表行和机制解释行，但共享同一个 Trajectory Management 精读专题，进入不同小节**。

| 总表行 | 总表的“机制入口” | 机制对照页的“精读入口” |
|---|---|---|
| **D01 · 第 1 项：外部 Agent Harness / 沙箱 / 工具环境** | `mechanisms/README.md#mechanism-agent_sandbox_harness` | `trajectory-management/README.md#harness-and-tools` |
| **D01 · 第 4 项：TITO / Token 级连续轨迹** | `mechanisms/README.md#mechanism-tito_token_continuity` | `trajectory-management/README.md#token-continuity` |

这样，从 **Harness** 点进来，专题先回答：**谁控制 Agent 循环、工具在哪里执行、框架从哪个边界观察到结果？** 从 **TITO** 点进来，先回答：**谁保留真实 token、下一轮怎样接回前缀、最后怎样导出训练样本？** 两个小节都可以引用同一份 Slime 或 Dressage 报告。以后扩展第三个 repo，只需在专题内增加一份带版本的报告和对应入口。

### 具体需要改什么

1. **总表 README**：将已整理机制的阅读链接统一改为机制对照页的行锚点。尚未在对照页整理的机制，入口标“待整理”；调查来源仍可查看。这样总表 30 项和目前已有解释的 15 项可以自然共存。
2. **`mechanisms/README.md`**：为每个机制行加稳定锚点。机制名称仍可点回总表核对序号和覆盖；最右列只放**专题精读入口**。像 Transfer Queue 的“四类实现、九仓报告”，统一由 `transfer-queue/README.md` 导航。
3. **`trajectory-management/README.md`**：增加 **“Harness、工具与沙箱的观测边界”**、**“TITO、轨迹续接与样本导出”** 两个固定锚点，然后保留一张共享的逐仓报告表。**本次需要调整的是这个专题入口，你已经认可的 `trajectory-management-mechanism.md` 正文可以原样保留。**
4. **阅读清单与校验**：个人清单继续记录“先读什么、读到哪里”，沿机制入口进入。测试沿真实链接逐跳检查 **总表行 → 机制行 → 专题小节 → 报告文件**，并允许两个机制指向同一专题的不同小节。Harness 和 TITO 的覆盖、编号及已读状态继续分别核对。

最终，**新增 repo 实现只改第③层；新增机制解释才改第②层；新增总表机制或更新覆盖才改第①层。** 这正是这个层级最有价值的地方。本轮仅给出链接方案，未修改文件。
````

#### 092 · 用户 · 2026-12-05 01:48:33

````text
好的，我觉得这样子的方式是合适的。请一步一步给出对应的修改，并记住当前需要修改的内容。按照步骤列出来，然后我们主项把对应的每一部分内容先打印在 Terminal 当中，我确认之后再执行。
````

#### 093 · 助手回复 · 2026-12-05 01:48:48

````text
我们按**逐项预览、逐项确认、逐项执行**来做。先把链接的目标页面准备好，再改指向它的入口。每一步我都会在 Terminal 里先给你看**文件路径、拟修改的 Markdown 和校验方法**。你确认哪一步，我就只执行哪一步。

### 本轮修改清单

| 步骤 | 修改对象 | 具体改动 | 状态 |
|---|---|---|---|
| **1** | `mechanisms/trajectory-management/README.md` | 新增 **Harness / 工具环境** 和 **TITO / 轨迹连续性** 两个精读锚点，共用一张带版本的逐仓报告表。 | **本轮预览，等你确认** |
| **2** | `mechanisms/README.md` | 给现有 15 个机制行加稳定锚点。九列宽表继续保留；最右列指向具体专题或专题小节。已有检索底稿与正式精读入口明确标注。 | 待预览 |
| **3** | `post-training-infra/README.md` 与 `funnel_config/domains.json` | 总表的“机制入口”指向第 2 步对应行；配置登记 Harness 与 TITO 共享 Trajectory Management，并分别记录目标小节。总表尚无机制解释的行显示“待整理”。 | 待预览 |
| **4** | `current-reading-list.md` | 核对个人清单的入口。保留固定编号、阅读顺序和进度；TITO 的 **#3 已读**与 Harness 的 **#1** 各自独立。只调整与新层级冲突的直达链接。 | 待预览 |
| **5** | `tests/test_post_training_reading_list.py` | 完整验收 **总表行 → 机制行 → 专题小节 → 报告**。特别检查 Harness 和 TITO 的锚点互换时能否发现错误。涉及现有校验的调整，会随对应步骤一起预览。 | 待预览 |

### 第 1 步预览：Trajectory Management 专题入口

**本步只修改专题的 `README.md`。** 你认可的 `trajectory-management-mechanism.md` 正文继续作为完整的两轮请求讲解。现有的时间线导航、图解入口和逐仓报告都保留。[当前专题 README](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/README.md)

我打算在现有时间线导航前放入下面这段：

```markdown
## 从哪个机制进入？

同一个 Claude CLI 先生成工具调用 `call`，拿到工具结果 `4`，再继续生成。
这次交互有两个观察点。两者在“工具结果进入下一轮请求”处接起来。

<a id="harness-and-tools"></a>

### Domain 01 · 第 1 项 · 外部 Agent Harness / 沙箱 / 工具环境

沿 `call → 工具执行 → 结果 4`，先看谁运行 Agent 循环，谁转发模型请求，
谁真正执行工具，以及框架从哪里取得这次调用的结果。

比较不同实现时，分别记录两件事：框架能观察到哪些执行步骤，工具实际运行在哪里。
例如，代理能看到模型请求和回复；仅凭这段通信，还不能确定工具是否在独立沙箱中执行。

<a id="token-continuity"></a>

### Domain 01 · 第 4 项 · TITO / Token 级连续轨迹

从工具结果 `4` 进入第二轮请求继续读。历史前缀匹配时，谁取回首轮真实采样的
token IDs？如果上下文换成摘要，从哪里开始新的一段？会话收尾后，哪些位置
保留为上下文，哪些位置的 logprob 和 loss mask 进入训练样本？
```

随后将现有逐仓表调整为下面这四列。**一个框架占一行，两个观察点共用同一份版本证据。**

| 框架 / 固定版本 | Harness、工具与沙箱的观测边界 | TITO、轨迹续接与导出 | 逐仓报告 |
|---|---|---|---|
| Slime · `18868a79` | Claude CLI 向 Adapter 发模型请求，工具结果随下一轮请求返回。工具实际执行位置需沿对应 Harness 路径核对。 | Adapter 复用真实前缀 token，TrajectoryManager 沿会话树导出 `Sample`。 | [Slime 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/reports/slime.md) |
| Dressage · `3e3142fe` | 黑箱 CLI 先请求容器内的本地 Proxy，再转给外部 Proxy。这里能定位模型请求怎样跨越容器边界。 | 外部 Proxy 沿匹配的 lineage 续接 token，收尾时把段发布到 TrajectoryStore，供 rollout 取回。 | [Dressage 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/reports/dressage.md) |

**第 1 步的验收条件**是两个锚点各出现一次，现有正文小节、两份报告和图解链接都能从专题入口到达。这里先如实填写已有证据；白箱实现和其他 repo 等读到固定版本的实际调用后，再加入同一张表。

当前停在**第 1 步预览**，尚未执行命令或写入文件。你回复 **“确认第 1 步”** 后，我只落盘这一部分，核对结果，再把第 2 步的具体内容打印给你。
````

#### 094 · 用户 · 2026-12-05 01:50:12

````text
我其实比较好奇的是，这边的 README 你打算做出怎样的修改？我觉得别的部分似乎应该都没有问题。
````

#### 095 · 助手回复 · 2026-12-05 01:50:21

````text
如果你指的是 **`mechanisms/trajectory-management/README.md`**，我同意你的判断：**这份 README 已经有两轮请求的时间线、Slime 和 Dressage 的版本及报告入口。它只缺一句交代：同一篇 Trajectory Management，可以从总表里的两个机制进入。** [当前专题 README](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/README.md)

所以我会把上一版方案收小：**只在现有导言之后、时间线表格之前，加下面这段 Markdown。**

```markdown
## 从总表的哪个机制进入？

同一次工具交互可以从两头读。模型发出 `call` 后，沿执行过程追到工具返回 `4`；
从 `4` 进入下一轮请求开始，再沿轨迹追到训练样本。

| 总表机制 | 这一遍重点看什么 | 正文入口 |
| --- | --- | --- |
| <a id="harness-and-tools"></a>Domain 01 · 第 1 项 · 外部 Agent Harness / 沙箱 / 工具环境 | 谁运行 CLI，谁转发模型请求，工具结果怎样回到 CLI？正文已展示请求和结果的交接；工具实际运行在哪个沙箱，要沿具体 Harness 实现核对。 | [首轮请求与采集](trajectory-management-mechanism.md#record-first-turn) |
| <a id="token-continuity"></a>Domain 01 · 第 4 项 · TITO / Token 级连续轨迹 | 第二轮怎样复用第一轮真实采样的 token？会话收尾时，模型输出与工具观察分别怎样进入 Sample 和 loss mask？ | [续接历史](trajectory-management-mechanism.md#match-second-request) · [导出样本](trajectory-management-mechanism.md#trajectory-export) |
```

这样改的直接作用是：**以后机制对照表里的 Harness 行可以链接到 `#harness-and-tools`，TITO 行可以链接到 `#token-continuity`。** 两个入口下方自然接回你已经认可的时间线和逐仓报告。

这次也不必在 README 里先写一套“黑箱 / 白箱”的通用分类。等读到某个框架的具体实现，再在它的报告里说明 **Agent 循环归谁控制、框架能观察到什么、工具在哪里运行**，依据会更扎实。

当前只是预览，尚未修改文件。
````

#### 096 · 用户 · 2026-12-05 01:50:57

````text
好的，我觉得合适，请全部按照当前的内容进行修改。
````

#### 097 · 助手进度 · 2026-12-05 01:51:01

````text
我会只在 Trajectory Management 的专题 README 导言后加入确认的双入口表，然后核对两个锚点及其指向的正文小节。
````

#### 098 · 助手回复 · 2026-12-05 01:51:25

````text
已在 [Trajectory Management 专题 README](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/README.md:7) 的导言后加入两个阅读入口：

- **Domain 01 · 第 1 项 · Harness / 沙箱 / 工具环境**：沿 `call → 工具结果 4` 看谁运行 CLI、谁转发模型请求、谁执行工具。
- **Domain 01 · 第 4 项 · TITO / Token 级连续轨迹**：从 `4` 进入下一轮请求开始，看真实 token 怎样续接，以及 `Sample` 和 `loss_mask` 怎样导出。

本次只修改了专题 README。两个入口及三个正文锚点均已核对，4 项一致性测试通过。
````

<a id="scope"></a>

### 划分 TITO、两轮母场景与原子机制，安排 #1 试点

#### 099 · 用户 · 2026-12-05 02:07:30

````text
还是说你觉得这里只应该放 trajectory management，但对应的 token in token out 的部分应该在另一个地方讲述？
````

#### 100 · 助手回复 · 2026-12-05 02:07:46

````text
**我建议把 TITO 放在 `trajectory-management/` 下面，单独写成一篇机制讲解。** 总表继续保留 **Domain 01 · 第 4 项「TITO / Token 级连续轨迹」**，从这一行直接进入该讲解。

原因是两者回答的问题层次不同：

- **Trajectory Management** 追踪一条轨迹的生命周期：第一轮留下什么，第二轮怎样找到历史，分支或压缩后怎样导出训练 `Sample`。
- **TITO** 专门解释其中一次关键交接：第二轮收到工具结果 `4` 时，第一轮生成 `call` 的那些 token IDs 和 logprob 怎样保留下来？聊天模板要重新渲染什么？tokenizer 最终编码哪一段？

现有 §2.2 已经把这次交接放在了正确的位置。Slime 复用 `turn1.prompt_ids + turn1.output_ids`，Dressage 沿匹配到的 lineage 接入新后缀。这里适合顺着两轮请求读下去；如果把模板渲染、前缀校验、后缀编码和失败回退全部插进去，会打断你已经认可的正文节奏。[现有 §2.2](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.md:245)

我建议这样落位：

```text
trajectory-management/
├── README.md
├── trajectory-management-mechanism.md
├── implementations/
│   └── token-in-token-out.md
└── reports/
    ├── slime.md
    └── dressage.md
```

新篇就用一个标题：**《TITO：第二轮哪些 token 原样保留，哪些内容重新编码？》** 沿同一个 `call → 4 → done` 例子，并排讲清 **Slime 的“先渲染，再校验能否复用历史前缀”** 和 **Dressage 的“匹配分支后，截取并编码新增后缀”**。旧的 tokenizer 函数卡作为源码依据链接进去。12 月 4 日的盘点则作为这篇的来源，保留它当时提出的 `decode → re-encode` 边界问题。[12 月 4 日的 TITO 记录](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md:42)

这样只需**一份 TITO 正文、两个阅读入口**：从机制对照表进入的人可以直接读 TITO；从 Trajectory Management 顺读的人，可以在 §2.2 通过一行链接展开它。现有轨迹管理正文只需补这行链接。
````

#### 101 · 用户 · 2026-12-05 02:08:43

````text
但是这里的机制是 Tradery Management，这里的机制和我们说的 Token in、Token out 是耦合的关系，还是应该保持一个独立的关系？
````

#### 102 · 助手回复 · 2026-12-05 02:08:56

````text
**我建议把 Trajectory Management 和 TITO 保持为两个独立概念，在轨迹续接的地方讲清它们的依赖关系。**

还是用你熟悉的例子：第一轮模型生成 `call`，工具返回 `4`，现在要发起第二轮请求。

- **Trajectory Management 回答“接到哪段历史上？”** 它找到这次会话的第一轮记录，判断第二轮是延续原分支，还是因上下文压缩而新开一段。会话结束后，它还负责把这些记录组织成训练样本。
- **TITO 回答“这段历史怎样准确变成下一轮的模型输入？”** 前缀匹配时，它复用第一轮实际生成 `call` 的 token IDs，再接入工具结果 `4` 对应的后缀。这样，第一轮保存的采样 logprob 仍然对应当时真正生成的 token。

**耦合点就是第一轮留下的那份记录。** 一个框架即使只按会话保存消息文本，也可以做轨迹管理；要实现这里的跨轮 TITO，它还需要保留并取回匹配的原始 token 前缀。光有 `session_id` 和消息历史，不足以保证 token 连续。

所以在你的仓库里，我会采用这个关系：**Trajectory Management 作为端到端专题，TITO 保留独立的机制名、总表位置和精读入口。** 在轨迹正文 §2.2 讲两者如何交接，再从那里链接到 TITO 的详细实现。这样既能沿同一条轨迹读下去，也能准确区分“这个框架会管理轨迹”和“这个框架支持 token 级连续续接”。
````

#### 103 · 用户 · 2026-12-05 02:09:11

````text
我的意思是，如果当前的 Machad 下面都是每个独立的机制，那么当前的这个 TokenIn 和 TokenOut 应该放在哪里？
````

#### 104 · 助手回复 · 2026-12-05 02:09:21

````text
**如果 `mechanisms/` 的约定是“一个独立机制一个目录”，那么 TITO 应该直接放在 `mechanisms/token-in-token-out/`，与 `trajectory-management/` 同级。** 按这个约定，我前面建议把它放进 `trajectory-management/implementations/`，层级放低了。

```text
mechanisms/
├── trajectory-management/
│   ├── README.md
│   └── trajectory-management-mechanism.md
└── token-in-token-out/
    ├── README.md
    ├── token-in-token-out-mechanism.md
    └── reports/
        ├── slime.md
        └── dressage.md
```

两篇正文的分工很清楚：**Trajectory Management** 沿一次会话讲“轨迹怎样记录、续接、分支，最后怎样导出 Sample”；**TITO** 专门讲“原始 token IDs 怎样保留，`apply_chat_template` 在哪一步使用，新增后缀怎样编码，前缀失配时怎样回退”。

入口也随之对齐：**Domain 01 · 第 4 项「TITO / Token 级连续轨迹」直接指向 `token-in-token-out/README.md`**。现有 Trajectory Management 正文保留，只在 §2.2“第二轮如何接回第一轮”加一条链接到 TITO 精读。这样，目录表达机制的独立性，链接表达它们在同一次模型调用中的交接。
````

#### 105 · 用户 · 2026-12-05 02:14:58

````text
├── trajectory-management/                 # 【阶段一】多轮请求 → 训练 Sample（母专题）                                                                                      
    │   ├── README.md                          # 1. 专题导航（也作为 Hugo readingSource 稳定入口）                                                                               
    │   ├── trajectory-management-mechanism.md # 2. 端到端主线正文（同一两轮案例走完全程）                                                                                       
    │   ├── implementations/                   # 3. 按核心子问题横向拆解（体现「包含关系」的层）                                                                                 
    │   │   ├── tito-token-continuity.md       #    ★ TITO 专题：白盒原生拼接 vs 黑盒 Proxy 重建、retokenization 漂移                                                            
    │   │   ├── prefix-branching-compaction.md #    前缀匹配、分支树 / lineage、上下文压缩切段                                                                                   
    │   │   └── sample-export-and-loss-mask.md #    loss_mask 切片、共享前缀去重、多段 reward 归属                                                                               
    │   ├── reports/                           # 4. 单仓固定版本证据（各子题共用，避免重复）                                                                                     
    │   │   ├── slime.md                       #    已有（黑盒 Proxy）                                                                                                           
    │   │   ├── dressage.md                    #    已有（黑盒 Proxy + TITO）                                                                                                    
    │   │   ├── verl.md                        #    后续按需补（白盒原生 TITO + 多模态连续 token）                                                                               
    │   │   ├── skyrl.md                       #    后续按需补（白盒原生 TITO）                                                                                                  
    │   │   ├── miles.md                       #    后续按需补（TITO）                                                                                                           
    │   │   └── prime-rl.md                    #    后续按需补（可选 TITO 客户端）     
这个是 Gemini 给出的对应的层架构，你觉得是否合理？
````

#### 106 · 助手回复 · 2026-12-05 02:15:11

````text
**我赞成 Gemini 的结构。对你这个仓库，我会选这版：把 TITO 放在 `trajectory-management/implementations/tito-token-continuity.md`，同时保留它在总表中独立的机制身份——Domain 01 第 4 项。**

这和我上一条建议的差别在于**一级目录按什么组织**。如果一级目录必须和总表机制逐项对应，TITO 就该独立建目录。但你现有的 `trajectory-management/` 已经是一条完整任务主线：**同一个 Agent 发出两轮请求，框架记录历史，最后导出训练 Sample**。沿这条主线，把 TITO 作为可单独进入的精读问题，更符合你已经认可的阅读方式，也能让它与 `reports/slime.md`、`reports/dressage.md` 共用同一份版本证据。

我会对 Gemini 的方案做三处调整：

| 位置 | 我的建议 | 原因 |
|---|---|---|
| `implementations/tito-token-continuity.md` | 保留文件名，标题建议用 **《TITO：第二轮复用哪些原始 token，哪些后缀需要重新编码？》** | “白盒原生拼接 vs 黑盒 Proxy 重建”容易混淆两个维度。**黑盒／白盒**描述框架能看到 Agent 的哪些步骤；**TITO**描述历史 token 怎样保真。黑盒 CLI 经 Proxy 接入时，Proxy 同样可以保存真实采样 IDs 并增量拼接。 |
| `reports/` | Slime 写成 **“外部 CLI 经 AnthropicAdapter 接入，Adapter 复用历史前缀”**；Dressage 写成 **“本地 Proxy 转发，外部 Proxy 选择 lineage 并续接 token”**。 | 这样能一眼看出两个已读版本的实际差异。后续 verl、SkyRL、Miles、Prime-RL 等读到具体调用和固定版本时再建报告，避免现在就给整个框架贴“白盒”或“黑盒”标签。 |
| 两个入口 | 总表 **D01 第 4 项**保留独立行；机制对照页的 TITO 精读入口落到专题导航的 `#token-continuity`，再进入 TITO 专文。轨迹正文 §2.2 也链接到同一篇。 | 从总表来的人可以直奔 TITO；从轨迹主线来的人读到第二轮再展开。两条阅读路径共用一份讲解。 |

另外两个子题也划分得合理。三篇各回答一个不同的问题：

- **`prefix-branching-compaction.md`**：第二轮应该**接在哪条历史**？压缩后什么时候要新开一段？
- **`tito-token-continuity.md`**：找到历史以后，怎样**复用原始 token 并编码新增后缀**？`apply_chat_template` 在哪一步参与？
- **`sample-export-and-loss-mask.md`**：会话结束以后，怎样**组成 Sample，并确定哪些位置参与损失**？

**实际落地时，我建议先只写 TITO 这一篇。** 它正好补上你一直在找的 tokenizer、`apply_chat_template` 和跨轮续接之间的讲解。前缀分支、样本导出目前在主线正文中都已有内容，等确实需要新增跨框架对照时，再拆成独立文件。这样既保住现有 Trajectory Management 的完整叙事，又能像 Delta Weight Sync 一样逐仓扩充。
````

#### 107 · 用户 · 2026-12-05 02:15:47

````text
好的，那么按照这个方式来重构这里的架构吧
你打算怎么做
````

#### 108 · 助手回复 · 2026-12-05 02:16:04

````text
我会把 **Trajectory Management 保留为母专题，TITO 保留为总表中的独立机制**。这次重构的核心是：**给 TITO 一篇可以单独阅读的正文，同时让它继续使用轨迹管理里的两轮案例和逐仓报告。**

### 这次实际落地的结构

```text
trajectory-management/
├── README.md
├── trajectory-management-mechanism.md
├── implementations/
│   └── tito-token-continuity.md       ← 本次新增
├── reports/
│   ├── slime.md
│   └── dressage.md
└── diagrams/
```

先只新增 TITO。前缀匹配、压缩切段、样本导出和 `loss_mask` 已经在主线正文里有讲解，等有新的跨框架实现需要比较时，再拆另外两篇。

### 第 1 步：先写 TITO 专文

拟定标题是 **《TITO：第二轮复用哪些原始 token，哪些后缀需要重新编码？》**。沿用你熟悉的 `P → call → 工具返回 4 → done`，依次讲四个问题：

| 小节 | 具体要讲清楚的内容 |
|---|---|
| **1. 第一轮到底留下了什么？** | 区分 CLI 看见的回复文本、模型实际采样的 `output_ids` 和对应的 `logprob`。说明为什么第二轮带回同样的文字，也不能直接断定分词边界相同。 |
| **2. Slime 怎样得到第二轮 `prompt_ids`？** | 沿 `_render_token_ids → tokenizer.apply_chat_template` 讲清模板渲染与编码，再看 `_session_prompt_ids` 怎样检查历史候选。这里要准确保留一个细节：Slime 会先得到普通编码结果；满足复用条件时，再用首轮真实 IDs 接上新增后缀。 |
| **3. Dressage 怎样只编码新增后缀？** | 沿 `_build_prompt_tokens → _tokenize_rendered_suffix → merge_tokens`，展示前后两次模板渲染怎么用来识别新增文本、哪部分交给 tokenizer、哪部分直接沿用历史 IDs，以及何时回到完整分词路径。 |
| **4. 两个框架保住了什么，做法又差在哪里？** | 用一张横向表比较**历史 IDs 由谁保存、模板在哪里参与、复用条件是什么、失败怎样回退**。最后接回已有的样本导出小节，指出原始 IDs 为什么必须与原位置的 logprob、mask 对齐。 |

源码证据沿用已读版本 **Slime `18868a79`** 和 **Dressage `3e3142fe`**。会把已有的 tokenizer 函数卡、两仓报告和 12 月 4 日的 TITO 盘点链接到对应段落。此前提到的“23 个字符”尚未找到原稿，正文采用已有记录可核对的 `call → 4 → done` 案例。

### 第 2 步：接好两个阅读入口

- **从专题导航进入**：在 `trajectory-management/README.md` 现有的 `#token-continuity` 行加入 **“TITO 专文：原始 IDs、聊天模板与新增后缀”**。同页继续保留 Slime 和 Dressage 的版本报告入口。
- **从主线顺读进入**：在 `trajectory-management-mechanism.md` 的 **§2.2 两仓续接对照之后、上下文压缩之前**加一行链接。读者刚看到“复用真实 token”，就可以展开“到底怎么复用”，读完再回到压缩场景。

### 第 3 步：对齐机制表与校验

让 `mechanisms/README.md` 中 **D01 第 4 项 TITO** 的精读入口准确指向专题导航的 `#token-continuity`。校验时从两个方向各走一遍：

```text
机制对照表 D01 第 4 项 → 专题导航 #token-continuity → TITO 专文 → 固定版本报告
轨迹管理正文 §2.2      → TITO 专文                → 返回 §2.2
```

以后补 verl、SkyRL、Miles 或 Prime-RL 时，先在 `reports/<repo>.md` 写清固定版本的真实调用，再把确认过的差异加入 TITO 专文的对照表。这样可以按 Delta Weight Sync 的方式扩仓，同时避免在拿到源码证据前就把某个框架定性为白箱或黑箱。

**按之前约定的节奏，下一步先在 Terminal 打印第 1 步的 TITO 正文草稿。** 你可以先判断 `apply_chat_template`、tokenizer 和历史 IDs 三者是否讲清楚；确认正文后，再落盘并接导航。本轮未执行命令或修改文件。
````

#### 109 · 用户 · 2026-12-05 02:37:56

````text
我们先不在此查看 TradireTreeManage 的标记，暂时未解决。我们先去看之前定下的其他话题内容吧。
````

#### 110 · 助手回复 · 2026-12-05 02:38:12

````text
Trajectory Management 的标记和 TITO 图稿先挂起，保持待讨论。我们接回之前定下的另一个话题：**Domain 07 · 第 3 项「自动化评估体系」**，对应 Current Reading List 的 **#14**。[总表条目](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:78) · [阅读清单 #14](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:57)

**第一部分先看 Verifier：Agent 做完任务以后，谁来判定它做对了？** 沿用你熟悉的 Coding Agent。假设它提交了一份代码修改，评估时可能遇到两种结果：

| 发生了什么 | 框架需要区分什么 |
|---|---|
| 测试实际运行，有一条断言失败 | 已经取得验证结果，可以按任务的评分规则判定。 |
| 沙箱 RPC 超时，测试结果没有返回 | 还没有足够证据判断这份代码修改是否正确，需要保留执行异常。 |

这两种情况在汇总表里都可能表现为“没有成功”，但对算法团队含义不同。**这一轮就追一个交接：Verifier 收到什么任务产物，又通过哪个接口把评分或异常交回框架？**

首选入口是已有检索主稿中的 **「评分协议、Verifier 与 Judge 集群」**，先看 **Slime #2161**。它把可选择的评分协议和沙箱 RPC 健壮性放在同一次改动里，正好承接上面这个问题。Eval Fleet 的并发调度可以放到评分链路读通之后。[检索主稿对应行](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md:17) · [Slime PR #2161](https://github.com/THUDM/slime/pull/2161)
````

#### 111 · 用户 · 2026-12-05 02:49:20

````text
在这一系列内容当中，我们当时提到过针对"Research 长诊”的 Agent 强化学习框架工程师这个岗位，我们需要按照怎样的方式去阅读对应的内容呢？
或者我记得，我们当时和 Gemini 和你都给出了对应的第一优先阅读的梯队。我们是否能够按照当前的这个阅读顺序来执行？
````

#### 112 · 助手回复 · 2026-12-05 02:49:34

````text
可以。我们就按 **Current Reading List 里你、Gemini 和我对齐过的梯队**来读。这里要区分两件事：**P0 表示优先读透；清单里的 #1、#14 是固定引用编号。** 清单按 Domain 排列，同一梯队内可以按任务的实际交接顺序推进。[当前阅读清单](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:6)

### 当时定下的第一梯队

| Domain | 双方共同列为 P0 的内容 |
|---|---|
| **01 · Agent 执行与轨迹** | **#1** 外部 Agent Harness / 沙箱 / 工具环境、**#3** TITO、**#4** 独立推理服务、**#5** 沙箱编排与排障 |
| **02 · 异步与长尾** | **#6** 全异步与 Staleness、**#7** 长尾中断续跑 |
| **07 · 评估、复现与稳定性** | **#12** Straggler 诊断与容错、**#13** 实验复现与全链路 Trace、**#14** 自动化评估、**#17** 在途 Rollout Checkpoint 与恢复 |

另外，**#8 Transfer Queue** 双方都建议看，对深度的判断不同。读 Domain 02 时，用它理解“结果在哪里等、谁被反压、谁唤醒”就可以接上主线。

### 针对 Research 场景，怎样读

每个机制都从**算法同学交给框架的一次具体实验**开始。先在一个框架里跟清楚：**输入是什么 → 谁执行 → 结果交给谁 → 出错时留下什么证据**。读通一条正常路径和一个失败场景后，再拿第二个框架比较同一次交接。这样读到的是可复用的框架职责，也能解释实现为什么不同。

### 现在的执行顺序

**先读 #14 自动化评估，再接 #13 全链路 Trace。** TITO 已有阅读记录，刚才未解决的图稿与标记先挂起。用同一个 Coding Agent 任务把下面两步连起来：

1. **#14 自动化评估**：Agent 提交代码修改后，Verifier 收到哪些产物？测试断言失败和沙箱 RPC 超时，分别怎样返回给框架？先从 Slime 的可插拔评分协议看这次交接。[评分协议入口](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md:17) · [Slime #2161](https://github.com/THUDM/slime/pull/2161)
2. **#13 全链路 Trace**：拿上一步的一条异常结果，反向追到任务、模型请求、工具返回和评估器版本。读到能说明“凭哪些记录判断是代码答错、工具失败，还是评分器出错”，这一段就收束。[Trace 与实验复现入口](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/searches/2026-12-04-eval-repro-sandbox.md:21)

**当前先聚焦 #14 的 Verifier 接口。** Eval Fleet 的并发和多仓对照，都等单次任务怎样得到评估结果讲清楚后再展开。
````

#### 113 · 用户 · 2026-12-05 23:30:26

````text
记得，已直接对照当时的完整对话记录核对过。两方都锁定了同一个核心主战场——Domain 01、Domain 02、Domain 07，也共同排除了 9
  项底层算子/硬件/多模态机制；但在 Domain 先后顺序 和 具体机制的 P0/P1 分级 上确实有明显不同：                           
  ──────
  一、Domain 主线先后顺序的差异                                                                                          
  
   维度               │ 我的优先顺序                      │ Codex 的优先顺序   │ 背后视角差别
  ────────────────────┼───────────────────────────────────┼────────────────────┼─────────────────────────────────────────
   三大主战场排序     │ Domain 01 → Domain 07 → Domain 02 │ Domain 01 → Domain │ 我按岗位区分度排，把自动化评估、全链路
                      │                                   │ 02 → Domain 07     │ Trace/复现和断点回滚提前到第二位；Codex
                      │                                   │                    │ 按系统执行顺序排：「单次怎么跑 →
                      │                                   │                    │ 一批怎么并发稳住 → 结果怎么评估复查」
   次要 Domain（P1）  │ Domain 03 → Domain 05 → Domain 04 │ Domain 01(余项) →  │ 我把 Domain 03 的新范式（OPD、Score
                      │                                   │ Domain 03 → Domain │ Centering）放得更靠前；Codex 更强调各
                      │                                   │ 04 → Domain 05     │ Domain 与 Agent 框架的接口交接
   当时给出的实战步序 │ 1. 复盘 trajectory-management2.   │ 按 3 Domain × 3    │ 我偏「先拿高区分度检索主稿快速覆盖」；C
                      │ 啃透                              │ 机制 = 9 项 P0     │ odex 偏「对称 3×3 框架逐层打通」
                      │ 00-repo-reading/topics/post-train │ 推进：Domain 01（3 │
                      │ ing-infra/snapshots/2026-12-04/se │ 项）→ Domain 02（3 │
                      │ arches/2026-12-04-eval-repro-sand │ 项）→ Domain 07（3 │
                      │ box.md（评估 + Trace + 沙箱）3.   │ 项），再补第二优先 │
                      │ 串通 Domain 02 + In-Flight        │ 4 组接口           │
                      │ Rollback4. 表外 Asyncio + K8s     │                    │
  ──────
  二、逐 Domain 具体机制的 P0 / P1 差异明细                                                                              
  
  1. 两方核心重合的 8 项 P0                                                                                              
  
  • Domain 01：外部 Agent Harness/沙箱、TITO 连续轨迹、沙箱编排与限流排障                                                
  • Domain 02：全异步解耦与 Staleness 控流、长尾中断续跑（Partial Rollout / APRIL / Abort）                              
  • Domain 07：自动化评估体系、实验复现与全链路 Trace、Straggler 诊断与弹性容错恢复                                      
  
  2. 优先级分级或选材存在分歧的机制                                                                                      
  
   机制（所属 Domain）                    │     我的评级     │        Codex 评级        │ 现在的
                                          │                  │                          │ 00-repo-reading/topics/post-tr
                                          │                  │                          │ aining-infra/current-reading-l
                                          │                  │                          │ ist.md 状态
  ────────────────────────────────────────┼──────────────────┼──────────────────────────┼────────────────────────────────
   独立异步缓冲队列（TransferQueue /      │        P1        │ P0（强调 Asyncio 反压）  │ #8 标为 深度有分歧（已有
   ReplayBuffer）（D02）                  │                  │                          │ mechanisms/transfer-queue/）
   Prefix Cache 与会话亲和路由（D01）     │        P0        │            P1            │ #2 标为 深度有分歧
   Server Mode / 独立推理服务化（D01）    │        P0        │            P1            │ #4 已列为 P0
   In-Flight Rollout Checkpoint /         │        P0        │    原回复未单列（并入    │ #17 已单列为 P0
   Rollback（D07）                        │                  │  Partial Rollout 语义）  │
   推理路由演进：自适应并发（D01）        │        P1        │       原回复未纳入       │ #15 已纳入为 P1
   On-Policy Distillation（OPD）（D03）   │        P1        │       原回复未纳入       │ #16 已纳入为 P1
   Remove Padding / 变长序列打包（D03）   │       跳过       │    P1（只看 loss_mask    │ 未入 17 项主表（仅在文末注明）
                                          │                  │          对齐）          │
   Delta Weight Sync（D04）               │ 跳过（你已精读） │  P1（强调策略版本边界）  │ 已有 mechanisms/delta-weight-
                                          │                  │                          │ sync/，未入 17 项主表
   MoE 路由重放（R2/R3）、Score           │        P1        │          未纳入          │ 未入 17 项主表（仅在文末注明）
   Centering（D03）                       │                  │                          │
  ──────
  三、总结一句话                                                                                                         
  
  现在 00-repo-reading/topics/post-training-infra/current-reading-list.md 里的 17 项已经基本吸收了两边的并集（保留了 #2  
  和 #8 两处深度分歧），唯一还没决定的是接下来开读/建专题的先后推进顺序：                                                
  
  • 走 我的顺序（D01 → D07 → D02）：下一步直接啃评估/Trace/沙箱排障（和 JD 职责文字最贴合）；                            
  • 走 Codex 的顺序（D01 → D02 → D07）：趁着 transfer-queue/ 已经建好，先沿着 Domain 01 把 Domain 02                     
  的异步调度、反压与长尾续跑彻底闭环，再去攻 Domain 07 的评估与可观测。  
看一下这里的内容，Gemini 生成的阅读顺序和我们当前的 current reading list 里的阅读顺序，有怎样的区别？或者说，当前的 current reading list 给出的只是一个列表，我们是否需要给出对应的、特定的阅读顺序？
然后，如果我们需要的话，首先我记得当时的决策是按照两个集合的交集，但我希望现在做的事情是两个集合的并集。
````

#### 114 · 助手回复 · 2026-12-05 23:31:03

````text
**是的，当前的 `current-reading-list.md` 主要回答“哪些机制要读、读多深、读过没有”，还没有给出明确的执行顺序。** 它按 Domain 分组，`#1–#17` 是固定引用编号。比如后来补入的 **#15 自适应并发**放在 Domain 01，**#16 OPD** 放在 Domain 03；按编号从头读到尾，并不是当时约定的路线。[当前阅读清单](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md)

我建议现在做两个独立的调整：**选材改成两方原始建议的并集；执行顺序另写一节。**

### 一、从交集改成并集，清单应从 17 项扩为 21 项

按你贴出的**原始两份方案**计算：只要任一方曾建议作为 P0 或 P1 阅读，就纳入。总表 30 项，双方共同跳过 9 项，因此并集是 **21 项**。Gemini 所说的“当前 17 项基本吸收了并集”还差四项。

| 建议新增编号 | 机制 | 纳入理由与阅读边界 |
|---|---|---|
| **#18 · D03** | **Remove Padding / 变长序列打包** | 来自 Codex 的建议。沿已读的 `Sample` 再走一步：两条不同长度的轨迹拼进 batch 后，样本边界和 `loss_mask` 怎样保持正确。 |
| **#19 · D03** | **MoE 路由重放（R2/R3）** | 来自 Gemini 的建议。读到能区分“路由由训练端记录”与“路由由 rollout 记录”，以及为什么同一权重仍可能选出不同专家。 |
| **#20 · D03** | **Score Centering + Bounded Sampling-Support Replay** | 来自 Gemini 的建议。先理解 top-k/top-p 采样实际允许了哪些 token，以及训练侧回放这份采样支持集要解决什么偏差。 |
| **#21 · D04** | **Delta Weight Sync** | 来自 Codex 原始方案。重点读**策略版本交接**：推理端持有什么基线、何时确认新版可用、失败后怎样恢复。已有专题可直接复用；个人进度按你的实际反馈记录。 |

现有 **#2 Prefix Cache** 和 **#8 TransferQueue** 已经属于双方都建议读、但深度不同的条目，保留原编号和分歧说明。新增四项则应标为**单方推荐、按并集纳入**，不要写成“双方共同 P1”。

还有一处值得校正：我较早的回复已把 **OPD 和 Tinker API** 放在“理解算法与训练服务交接”的第二层。它们没有出现在最初的九项 P0 里，但此前确实提到过。这一点不影响 21 项的并集结果。

### 二、阅读顺序：我现在推荐采用 Gemini 的主线，保留 Codex 的局部读法

**主战场顺序采用 D01 → D07 → D02。** 原因与你现在的位置有关：你已经用 Slime、Dressage 跟过一次 Agent 请求怎样形成轨迹，TITO 图稿又决定暂缓。此时沿同一个任务去看**怎样评估、怎样复查**，比先深入九个框架的队列实现，更直接贴合 Research Agent 岗位。到了 D02，再采用之前 Codex 的读法，从一份完成组出发，追缓冲、反压、陈旧度和恢复。

我会把具体路线写成下面这样：

| 阶段 | 按什么顺序读 | 这一阶段要回答的问题 |
|---|---|---|
| **起点：复用已有 D01 场景** | **#3 TITO** 已读，图稿暂缓。用已有 **#1 Harness** 案例定位任务、工具和轨迹的交接。 | 一次 Agent 运行结束时，框架手里已经有什么可供评估的产物？ |
| **1. 先走评估与排障** | **#14 自动化评估 → #13 Trace / 实验复现 → #5 沙箱编排与排障 → #12 Straggler 诊断** | 任务怎样得分？低分怎样追回具体调用？怎样区分 Agent 答错、沙箱故障和慢节点？ |
| **2. 再走并发与恢复** | **#8 TransferQueue → #6 Staleness → #7 Partial Rollout → #17 In-Flight Checkpoint** | 一批任务在哪里积压？样本何时过旧？主动中断怎样续跑？进程已经退出时又从哪里恢复？ |
| **3. 补齐 D01 服务边界** | 回到 **#1 Harness** 补未核实的工具执行边界，再读 **#4 Server Mode → #2 会话亲和 → #15 自适应并发**。 | 外部 Agent 怎样接服务？换推理实例时会怎样？服务积压时在哪里收紧并发？ |
| **4. 从轨迹进入训练** | **#18 变长打包 → #9 训推分布对齐 → #19 MoE 路由重放 → #20 采样支持集回放 → #16 OPD** | 样本怎样进 batch？概率和路由偏差从哪里来？接入教师监督时，框架还要交付哪些数据？ |
| **5. 最后看服务与版本发布** | **#11 Tinker API → #10 在线 LoRA → #21 Delta Weight Sync** | 算法侧怎样提交训练工作？新策略怎样发布？在途会话和训练样本分别绑定哪一版？ |

其中我特意把 **#17 放在 #7 后面**。虽然 #17 属于 D07，但把“调度器主动暂停、进程还活着”和“Pod 已退出、只能从持久化状态恢复”挨着读，更容易弄清两种恢复机制的区别。**Domain 决定材料归在哪里，任务交接决定实际先读哪一项。**

### 三、文件只需要改两处逻辑

1. 将开头的筛选口径从“双方都建议阅读”改为**“任一方原始方案建议 P0/P1 即纳入”**，追加 #18–#21，并更新相应计数。
2. 在主表前增加 **「当前执行顺序」**，用固定编号引用条目。主表继续按 Domain 排列，保留岗位重点、深度和个人进度。相应的一致性测试要能识别新增的“单方推荐”类别。

**因此，当前下一项仍然是 #14 自动化评估，从 Verifier / Judge 的接口开始。** 这次改变的是后续覆盖范围和路线表达：原来的 17 项阅读清单，扩成一份**21 项并集清单 + 明确执行顺序**。本轮先给出方案，未修改文件。
````

#### 115 · 用户 · 2026-12-05 23:31:47

````text
现在优先按照原来的格式，把之前没有放进去的 Domain 里面的某种机制，现在全都放在这个 Domain 里面。
然后，我们再讨论一下，到底的阅读顺序应该是怎样的。
````

#### 116 · 助手进度 · 2026-12-05 23:31:58

````text
我会先按两方原始建议的并集补齐清单：在 Domain 03 加三项，在 Domain 04 加 Delta Weight Sync。沿用现有六列、编号和进度标记，阅读顺序留到下一轮讨论。
````

#### 117 · 助手回复 · 2026-12-05 23:32:31

````text
已按原有六列格式，将两方原始建议的并集补齐到 [Current Reading List](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md)。清单从 **17 项扩为 21 项**。

- **Domain 03 · 训练打包与训推一致性**新增 **#18 变长序列打包、#19 MoE 路由重放、#20 Score Centering 与采样支持集重放**。[查看 Domain 03](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:33)
- **Domain 04 · 权重同步与低精度闭环**新增 **#21 Delta Weight Sync**。[查看 Domain 04](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:43)

四项均标为“单方推荐”，并附岗位阅读重点和材料入口。原编号及 **#3 TITO 已读**标记保留，4 项一致性测试通过。阅读顺序留待下一步讨论。
````

#### 118 · 用户 · 2026-12-05 23:33:06

````text
好的，请在这里创建一个包含 4 个内容的阅读顺序，把这里提到的 21 个机制给出一个阅读顺序。
````

#### 119 · 助手进度 · 2026-12-05 23:33:26

````text
我会在 `current-reading-list.md` 的 Domain 主表前加一个四阶段阅读顺序，复用现有编号，把 21 项各安排一次。已读的 TITO 作为起点，下一项接自动化评估。
````

#### 120 · 助手回复 · 2026-12-05 23:34:04

````text
已在 [Current Reading List](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:12) 中加入四阶段阅读顺序。**#3 TITO 是已读起点，下一项是 #14 自动化评估。**

| 阶段 | 阅读顺序 |
|---|---|
| **1 · 单次实验的评分与排障** | #3 TITO → **#14 自动化评估** → #13 全链路 Trace → #1 Agent Harness → #5 沙箱编排与排障 → #12 Straggler 诊断 |
| **2 · 并发、长尾与恢复** | #4 独立推理服务 → #2 Prefix Cache 与会话亲和 → #15 自适应并发 → #8 异步缓冲队列 → #6 Staleness → #7 长尾中断续跑 → #17 在途 Checkpoint 与回滚 |
| **3 · 训练样本与训推一致性** | #18 变长序列打包 → #9 训推分布对齐 → #19 MoE 路由重放 → #20 得分中心化与采样支持集重放 → #16 On-Policy Distillation |
| **4 · 训练服务与策略发布** | #11 Tinker API → #10 在线 LoRA 与会话绑定 → #21 Delta Weight Sync |

已验证 **21 项各出现一次**，每个编号都能跳到清单中对应的阅读重点和材料入口。5 项一致性测试通过。
````

#### 121 · 用户 · 2026-12-05 23:34:47

````text
首先，在四阶段的阅读顺序中，请在 Terminal 直接给出，而不要直接让我在这里的 Terminal 或 MD 文件里面直接显示。并且在你修改之前，先问我你想怎样修改。
````

#### 122 · 助手回复 · 2026-12-05 23:34:58

````text
先在 Terminal 里看四阶段顺序。上一轮我已经把它写进了 `current-reading-list.md`，这次没有改文件。后续先把拟修改的内容贴出来，等你确认再落盘。

**第一阶段 · 一次 Agent 实验怎样评分、复查和排障**

#3 TITO（已读起点） → **#14 自动化评估（下一项）** → #13 全链路 Trace 与实验复现 → #1 外部 Agent Harness → #5 沙箱编排与排障 → #12 Straggler 诊断与恢复

**第二阶段 · 一批 Agent 任务怎样并发运行、中断和恢复**

#4 独立推理服务 → #2 Prefix Cache 与会话亲和 → #15 自适应并发 → #8 异步缓冲队列 → #6 Staleness 控流 → #7 长尾中断续跑 → #17 在途 Checkpoint 与回滚

**第三阶段 · 轨迹怎样变成训练批次，并保持训推一致**

#18 变长序列打包 → #9 训推分布对齐 → #19 MoE 路由重放 → #20 得分中心化与采样支持集重放 → #16 On-Policy Distillation

**第四阶段 · 训练能力怎样对外提供，新策略怎样发布**

#11 Tinker API → #10 在线 LoRA 与会话绑定 → #21 Delta Weight Sync

这四段覆盖全部 **21 项**，编号沿用原清单。**你希望先保留上一轮已写入的版本，在 Terminal 里继续调整；还是先撤回新增的“四阶段阅读顺序”，让 Markdown 暂时只保留按 Domain 分组的 21 项清单？**
````

#### 123 · 用户 · 2026-12-05 23:35:54

````text
================================================================================
    Post-Training Infra · 推荐阅读顺序（全 21 项，对齐 current-reading-list 编号）                                       
    ================================================================================
  
    [阶段 0 · 已有起点]                                                                                                  
      00. #3  TITO / Token 级连续轨迹                [D01 · P0 · ☑ 已读]                                                 
              └─ 锚点已就位（mechanisms/trajectory-management/），后续往上游和下游延展                                   
  
    [阶段 1 · 打穿「单次 Agent 实验怎样接入与执行」（Domain 01）]                                                        
      01. #1  外部 Agent Harness / 沙箱 / 工具环境   [D01 · P0]                                                          
              └─ 紧接 #3 上游：看框架与外部 CLI / 工具环境的解耦边界                                                     
      02. #5  沙箱编排、限流与排障                   [D01 · P0 · 已有检索底稿]                                           
              └─ 看并发建箱限流、超时回收、把基建/Pod 故障与 Agent 答错严格拆开                                          
      03. #4  Server Mode / 独立推理服务化           [D01 · P0]                                                          
              └─ 看模型调用如何解耦成独立 HTTP/OpenAI 服务，以及超时/取消透传                                            
      04. #2  Prefix Cache 与会话亲和路由            [D01 · 深度有分歧]                                                  
              └─ 顺着 #4 往下看：多轮粘性路由，以及换实例时对话恢复 vs KV 重算                                           
  
    [阶段 2 · 拿下 Research JD 区分度最高的「评估 + Trace 复现」（Domain 07 核心）]                                      
      05. #14 自动化评估体系（Eval / Verifier / Judge）[D07 · P0 · 已有检索底稿]                                         
              └─ 紧接单次运行结束：产物收集、评测器插拔、区分答错 vs 评分器异常                                          
      06. #13 实验复现与全链路 Trace / 可观测性      [D07 · P0 · 已有检索底稿]                                           
              └─ 从低分评估结果反查全链路：Session Trace / OTel / 确定性 Replay                                          
  
    [阶段 3 · 攻克「一批并发怎样跑稳、不卡死、挂了能恢复」（Domain 02 + Domain 07）]                                     
      07. #8  独立异步缓冲队列（TransferQueue）      [D02 · 深度有分歧 · 已有精读]                                       
              └─ 先读现成 mechanisms/transfer-queue/：反压位置、谁等待、谁唤醒                                           
      08. #6  全异步解耦与 Staleness 控流            [D02 · P0]                                                          
              └─ 在 #8 队列上叠加策略版本维度：在途限流、版本滞后阈值与过期丢弃                                          
      09. #7  长尾中断续跑（Partial Rollout / Abort）[D02 · P0]                                                          
              └─ 主动中断慢轨迹：保留哪些状态、跨步续跑与工具副作用一致性                                                
      10. #17 In-Flight Rollout Checkpoint/Rollback  [D07 · P0]
              └─ 紧挨 #7 对照读：#7 是主动中断，#17 是 worker/Pod 意外崩掉后的断点恢复                                   
      11. #12 Straggler 诊断与弹性容错恢复           [D07 · P0]                                                          
              └─ 并发稳定性收口：定位慢在排队/模型/工具/节点，决定重试还是隔离                                           
  
    [阶段 4 · 补齐「与训练后端的行为一致性、版本边界与服务接口」（P1 懂边界）]                                           
      12. #9  训推分布对齐（Mismatch / TIS / TOP）   [D03 · P1]                                                          
              └─ 排查 logprob 漂移：先分版本陈旧，再查 token/mask 错位与数值差异                                         
      13. #18 Remove Padding / 变长序列打包          [D03 · 单方推荐]                                                    
              └─ 只看接口边界：多条轨迹打包后 attention 隔离与工具 loss_mask 对齐                                        
      14. #10 LoRA 在线发布 / Multi-LoRA RL          [D04 · P1]                                                          
              └─ 聚焦多策略并行时的 adapter 热切换、版本路由与多轮会话绑定回收                                           
      15. #21 增量/差分权重同步（Delta Weight Sync） [D04 · 单方推荐 · 已有精读]                                         
              └─ 速览现成 mechanisms/delta-weight-sync/：重点记版本切换边界与失败回退                                    
      16. #11 Tinker API / 训练服务化接口            [D05 · P1]                                                          
              └─ 抽象收束：面向算法团队暴露的稳定训练/采样接口形态                                                       
  
    [阶段 5 · 前沿范式与余力加分项（按时间余量推进）]                                                                    
      17. #15 推理路由演进：PD 分离 / 自适应并发     [D01 · P1]                                                          
              └─ 重点只看自适应并发控流（接 #4/#6），PD 分离了解职责即可                                                 
      18. #16 On-Policy Distillation（OPD）          [D03 · P1]                                                          
              └─ 看学生采样 → 教师打分对齐 → 异步监督交付（职责 5 新范式）                                               
      19. #20 Score Centering + 采样支持集重放       [D03 · 单方推荐]                                                    
              └─ 看 top-k/top-p 截断后的候选集记录与训练端同分布重算                                                     
      20. #19 MoE 路由重放（R2 / R3）                [D03 · 单方推荐]                                                    
              └─ 区分 R2 vs R3 来源与打包后索引对齐，补全 MoE 行为漂移归因                                               
  
    --------------------------------------------------------------------------------
    [两条全程并行线 · 随阶段穿插，不单独往后拖]                                                                          
      * Python asyncio 并发工程  ──▶ 配合 阶段 1(#4/#5 超时取消) & 阶段 3(#8/#6/#7 反压)                                 
      * Kubernetes 容器集群排障  ──▶ 配合 阶段 1(#5 沙箱编排) & 阶段 3(#17/#12 Pod 故障)                                 
    ================================================================================
  
这里是 Gemini 推荐的内容，请辩证地看，看看和他推荐阅读阶段的区别。
````

#### 124 · 助手回复 · 2026-12-05 23:36:12

````text
**Gemini 和我的路线覆盖的是同一批 21 项，真正的分歧在于：读完一条轨迹以后，下一问应该是“这次运行是谁执行的”，还是“这次运行怎样评分”。** Gemini 先回到 Harness、沙箱和模型服务；我上一版先进入 Verifier 和 Trace。两种顺序各有道理，但结合你现在的进度，我会吸收 Gemini 的一部分调整。

### 两条路线的关键区别

| 交接点 | Gemini 的顺序 | 我上一版的顺序 | 我现在的判断 |
|---|---|---|---|
| **从已读 TITO 接到下一项** | `#3 → #1 → #5 → #4 → #2 → #14`，先走完执行侧 | `#3 → #14 → #13`，先沿轨迹走到评分 | **先短读 #1，再进入 #14。** 你前面明确提出过“工具到底在哪里执行、Harness 能看到什么”。这确实是当前缺口。但理解 Verifier 并不要求先掌握 Prefix Cache，所以不必等四项执行机制全部读完才开始评估。 |
| **慢任务诊断放在哪里** | `#8 → #6 → #7 → #17 → #12`，最后用 Straggler 诊断收束 | 把 `#12` 放在第一阶段，紧跟 Trace 和沙箱排障 | **这点我更赞成 Gemini。** 先知道队列在哪里等、任务怎样暂停、故障后恢复什么，再看一条慢请求，才有依据区分该限流、续跑、重试还是隔离节点。`#13 Trace` 可以提前读，`#12` 留到并发阶段结尾。 |
| **自适应并发放在哪里** | `#15` 放到最后的加分阶段 | `#4 → #2 → #15`，紧接服务化和路由 | **我保留原来的安排。** 路由器在多个实例间选择、服务端调整在途请求上限、下游队列产生反压，这三件事值得连续比较。`#15` 只读自适应并发，PD 分离和 Dynamo 先了解职责，投入仍可控制。 |
| **先读训推偏差还是变长打包** | `#9 → #18`，先提出 logprob 漂移问题 | `#18 → #9`，先跟一条样本进入训练 batch | **对你来说，#18 在前更顺。** 你已经读过工具位置的 `loss_mask`。先看两个样本拼起来后，某个 token 还能否找到原来的位置，再比较它在 rollout 和训练端的 logprob，就有具体对象可追。 |
| **训练服务接口与权重发布** | `#10 → #21 → #11`，最后用 Tinker API 收束 | `#11 → #10 → #21`，先看服务接口 | **我倾向采纳 Gemini。** 先看 adapter 怎样绑定会话、增量权重怎样切版，再看训练服务应该向算法同学暴露什么接口。这样更容易分清哪些版本与失败信息必须让调用方看到。 |

Gemini 还有一个值得保留的判断：**Python asyncio 和 Kubernetes 应随场景穿插。** 读 `#8` 时看谁挂起、谁唤醒；读 `#17` 时看 Pod 退出后哪些状态还能取回。它们是岗位基础，不需要占用 21 项中的独立序号。

### 如果继续采用你要求的四阶段，我建议这样排

下表是 **Terminal 中的讨论稿**。`#3` 是已读起点，暂缓的 TITO 图稿无需在这里重新展开。

| 阶段 | 阅读顺序 |
|---|---|
| **1 · 跟完一次 Agent 实验，从执行到评分和复查** | `#3 TITO（已读起点）` → **`#1 外部 Agent Harness`** → `#14 自动化评估` → `#13 Trace 与复现` → `#5 沙箱编排与排障` |
| **2 · 把同一实验扩成一批并发任务，看到故障恢复** | `#4 独立推理服务` → `#2 会话亲和` → `#15 自适应并发` → `#8 异步缓冲队列` → `#6 Staleness` → `#7 主动中断续跑` → `#17 在途断点恢复` → `#12 Straggler 诊断` |
| **3 · 沿一枚 token 进入训练，检查一致性和监督信号** | `#18 变长打包` → `#9 训推分布对齐` → `#19 MoE 路由重放` → `#20 得分中心化与采样支持集重放` → `#16 OPD` |
| **4 · 把训练结果发布回 Agent，再看服务接口** | `#10 在线 LoRA` → `#21 Delta Weight Sync` → `#11 Tinker API` |

**对下一步的具体建议是读 #1，但只追一个问题：模型返回 `call` 后，谁执行工具、结果从哪里回到本次任务？** 一旦能区分 Harness、Adapter 和工具执行环境，就转入 **#14**，继续追同一份任务产物由谁判分。这样既吸收了 Gemini 对执行边界的重视，也把这份 Research 岗位反复强调的评估链路放在了前面。

本轮只比较路线，未修改 Markdown。
````

#### 125 · 用户 · 2026-12-05 23:37:27

````text
那么请按照 Gemini 编排的格式，重新在 Terminal 当中打印出来。
````

#### 126 · 助手回复 · 2026-12-05 23:37:42

````text
## Post-Training Infra · 推荐阅读顺序（21 项）

按 Gemini 的格式排成 **已读起点 + 四个阶段**。`00–20` 表示阅读顺序，`#` 表示 Current Reading List 的固定编号。**下一项是 01 · #1 外部 Agent Harness。**

---

### [阶段 0 · 已有起点] 一条轨迹怎样形成训练样本

**00. #3　TITO / Token 级连续轨迹**　[D01 · P0 · ☑ 已读]  
└─ 沿用已读的 `call → 工具返回 4 → done` 案例。TITO 图稿暂缓，从同一次任务向上游的工具执行、下游的结果评估延展。

### [阶段 1 · 单次实验] 工具由谁执行，结果怎样评分和复查？

**01. #1　外部 Agent Harness / 沙箱 / 工具环境**　[D01 · P0 · 下一项]  
└─ 先追一个交接：模型返回 `call` 后，谁执行工具，谁把结果 `4` 带回下一轮？读到能区分 Harness、Adapter 和工具执行环境即可。

**02. #14　自动化评估体系（Eval / Verifier / Judge）**　[D07 · P0 · 已有检索底稿]  
└─ 接着追同一任务的最终产物：Verifier 接收什么、返回什么？测试断言失败与评分器异常怎样分别记录？

**03. #13　实验复现与全链路 Trace / 可观测性**　[D07 · P0 · 已有检索底稿]  
└─ 拿上一步的一条低分结果，反查模型请求、工具返回、运行版本和评分器版本，判断能否重放当时的失败。

**04. #5　沙箱编排、限流与排障**　[D01 · P0 · 已有检索底稿]  
└─ 如果 Trace 停在工具执行处，继续查沙箱是否创建成功、Pod 是否就绪、RPC 是否超时，以及这类基建故障怎样进入评估结果。

### [阶段 2 · 批量实验] 一批任务怎样并发运行、消化积压并恢复？

**05. #4　Server Mode / 独立推理服务化**　[D01 · P0]  
└─ 跟一次 Agent worker 发出的远端模型请求，定位任务 ID、超时、取消和响应分别在哪一端处理。

**06. #2　Prefix Cache 与会话亲和路由**　[D01 · 深度有分歧]  
└─ 同一会话的第二次请求该发给哪个实例？比较留在原实例排队和换实例重算前缀的代价。

**07. #15　推理路由演进 / 自适应并发**　[D01 · P1]  
└─ 本轮重点看服务积压后，调度器根据什么信号降低在途请求上限，又何时恢复接纳。PD 分离和 Dynamo 先定位职责。

**08. #8　独立异步缓冲队列（TransferQueue / ReplayBuffer）**　[D02 · 深度有分歧 · 已有精读材料]  
└─ 一组 rollout 已经完成，训练端还取不走。对照 Slime 和 Miles，找出谁在提交前限流、谁在队列写满时挂起、谁负责唤醒。

**09. #6　全异步解耦与 Staleness 控流**　[D02 · P0]  
└─ 给队列里的样本加上策略版本：v7 生成，到 v10 才被领取。框架在哪里判断它还能否用于训练？

**10. #7　长尾中断续跑（Partial Rollout / Abort）**　[D02 · P0]  
└─ 调度器主动暂停慢任务时，跟清保存的是 token 前缀、部分工具结果，还是原始 prompt；这些状态决定下次从哪里继续。

**11. #17　In-Flight Rollout Checkpoint / Rollback**　[D07 · P0]  
└─ 紧挨 #7 对照读。这次换成 worker 或 Pod 意外退出：哪些状态已经持久化？工具已执行但结果尚未登记时，恢复后怎样避免重复副作用？

**12. #12　Straggler 诊断与弹性容错恢复**　[D07 · P0]  
└─ 用一条慢任务的时间线收束本阶段：先定位耗时落在排队、推理、工具还是节点，再决定限流、重试、迁移或隔离。

### [阶段 3 · 训练数据] 沿同一枚 token 检查打包、概率与监督

**13. #18　Remove Padding / 变长序列打包**　[D03 · 单方推荐]  
└─ 把两条长短不同的轨迹拼进一个 batch，检查 attention 边界，以及工具结果的 `loss_mask` 是否还落在原位置。

**14. #9　训推分布对齐（Mismatch / TIS / MIS / TOP）**　[D03 · P1]  
└─ 找到上一步的同一枚 token，对照 rollout 与训练端的 logprob。先核对上下文、位置和策略版本，再追后端数值差异。

**15. #19　MoE 路由重放（R2 / R3）**　[D03 · 单方推荐]  
└─ 以 verl 为例，分清 R2 使用训练端记录的路由、R3 使用 rollout 路由；再看打包后专家索引怎样跟随同一枚 token。

**16. #20　Score Centering + 采样支持集重放**　[D03 · 单方推荐]  
└─ top-k / top-p 截断以后，生成端实际允许采哪些 token？追候选集合怎样留存、训练端怎样重算概率，以及得分中心化作用在哪一步。

**17. #16　On-Policy Distillation（OPD）**　[D03 · P1]  
└─ 在学生实际采出的轨迹上增加教师调用，追教师监督怎样对回同一条序列、同一个生成位置。

### [阶段 4 · 策略发布] 训练结果怎样回到 Agent，算法侧怎样调用？

**18. #10　LoRA 在线发布 / Multi-LoRA RL**　[D04 · P1]  
└─ 一段会话用 v3 adapter 开始，中途发布 v4。下一轮用哪版，谁还持有 v3，何时可以回收？

**19. #21　增量 / 差分权重同步（Delta Weight Sync）**　[D04 · 单方推荐 · 已有精读材料]  
└─ 从 adapter 扩展到基座权重，区分“差分已发布”“主机已重建”“推理 GPU 已切换”三个时刻。部分 rank 失败时，要能说明哪份基线仍可用。

**20. #11　Tinker API / 训练服务化接口**　[D05 · P1]  
└─ 回到算法团队的视角：提交训练工作以后，接口怎样交回结果、版本和失败信息？用前面读过的训练与发布流程判断哪些细节需要暴露给调用方。

---

### [两条全程并行线]

- **Python asyncio 与并发工程** → 随 **#4、#15、#8、#7** 看远端取消、在途上限、队列唤醒和任务中断。
- **Kubernetes 与容器排障** → 随 **#5、#17、#12** 看 Pod 生命周期、持久化恢复、慢节点定位与隔离。

本次仅在 Terminal 展示阅读顺序，未修改 Markdown。
````

#### 127 · 用户 · 2026-12-05 23:38:22

````text
结论：不完全一致，但主干已经高度收敛。                                                                                 
  
  Codex 这一版吸收了我上一轮的 3 个关键调整后，两版在核心起点和两条最长的关键链上已经完全一致；真正的差异集中在 4        
  处具体重排——其中 3 处我赞成 Codex 的改法（比我原版更顺），只有 1 处需要留意优先级倒挂风险。                            
  ──────
  一、Terminal 并列对照编排（标出具体改动位置）                                                                          
  
    ====================================================================================================
    我的原版（5 阶段 · 按优先级分层）                 vs     Codex 修订版（4 阶段 · 按数据闭环流动）                     
    ====================================================================================================
  
    [阶段 0 + 1 · 单次执行侧]                                [阶段 1 · 单次实验：执行 → 评分 → 复查]                     
      #3(已读) → #1                                            #3(已读) → #1                     [一致]                  
      → #5 沙箱编排                                            → #14 自动化评估                  [▲ 提前]                
      → #4 Server Mode   ──┐                                   → #13 Trace 与复现                [▲ 提前]                
      → #2 Prefix Cache  ──┼─► (整体移入阶段 2 开头)            → #5  沙箱编排与排障              [▼ 后移]               
                           │
    [阶段 2 · 评估与复现]  │                                                                                             
      #14 → #13          ──┘ (前移到 #1 之后)                                                                            
  
    [阶段 3 · 并发与容错]                                    [阶段 2 · 扩成并发批任务与故障恢复]                         
      (缺上游路由限流)                                         #4 独立推理服务                   [◀ 从阶段 1 移来]       
                                                               → #2 会话亲和                     [◀ 从阶段 1 移来]       
                                                               → #15 自适应并发                  [▲ 从阶段 5 提前]       
      #8 → #6 → #7 → #17 → #12                                 → #8 → #6 → #7 → #17 → #12        [完全一致 ✓]            
  
    [阶段 4 · 训练边界与发布]                                [阶段 3 · 沿 token 进训练与监督信号]                        
      #9 训推对齐 → #18 变长打包                               #18 变长打包 → #9 训推对齐        [⇄ 局部互换]            
                                                               → #19 MoE → #20 Score → #16 OPD   [▲ 从阶段 5 提前!]      
      #10 → #21 → #11    ──┐
                           │                                 [阶段 4 · 权重发布与服务接口]                               
    [阶段 5 · 余力加分项]  └───────────────────────────────►   #10 → #21 → #11                   [完全一致 ✓]            
      #15 → #16 → #20 → #19  (已被拆散：#15 进阶段 2；#19/#20/#16 进阶段 3)                                              
  
    [并行基础线] Python asyncio + Kubernetes 随场景穿插      [并行基础线] 同左                   [完全一致 ✓]            
    ====================================================================================================
  ──────
  二、异同拆解：哪里一致，哪里发生了修改？                                                                               
  
  1. 已经完全一致的部分（直接定稿，不用再纠结）                                                                          
  
  • 第一步完全一致：从已读的 #3 TITO 接着看 #1 外部 Agent Harness（弄清工具在哪执行、结果怎么回到任务）。                
  • 并发与故障恢复 5 连链完全一致：#8 缓冲队列 → #6 Staleness → #7 主动中断续跑 → #17 崩溃断点恢复 → #12 Straggler       
  诊断（一字不差）。                                                                                                     
  • 发布与接口 3 连链完全一致：#10 在线 LoRA → #21 Delta Weight Sync → #11 Tinker API（一字不差）。                      
  • 两条表外基础线一致：asyncio 与 Kubernetes 随对应场景穿插，不单占序号。                                               
  
  2. 出现修改的 4 处位置与逐项评判                                                                                       
  
   修改点                 │ 谁动了什么                           │ 我的客观评判
  ────────────────────────┼──────────────────────────────────────┼───────────────────────────────────────────────────────
   改动 1：把 #4/#2       │ 我把 D01 全读完再进评估；Codex       │ 赞成 Codex。 读 Verifier/Judge 和 Trace 确实不依赖
   移出阶段 1，让 #1      │ 把推理服务化和路由挪进阶段           │ Prefix Cache；先 #1 → #14 → #13 → #5 能最快把 JD
   直接接 #14 → #13 → #5  │ 2，先跑通一次实验到评分和复查        │ 最重的「单次执行 → 评测 → Trace →
                          │                                      │ 沙箱排障」打通成闭环。
   改动 2：把 #15         │ 我放阶段 5 当余力项；Codex 放阶段 2  │ 赞成 Codex。 服务接入（#4）→ 会话路由（#2）→
   自适应并发             │ 串联起上游流控和下游队列             │ 服务端限流（#15）→
   从末尾提到阶段 2（#4 → │                                      │ 下游队列反压（#8）是同一条流量控制链，连读更省脑子；
   #2 → #15 → #8）        │                                      │ 只要守住「#15 只看自适应并发，不深挖 PD
                          │                                      │ 分离」就不会膨胀。
   改动 3：#18 变长打包   │ 我先抛 logprob                       │ 赞成 Codex。 承接你已经读过的
   与 #9 训推对齐 互换为  │ 漂移问题再看打包；Codex 先看打包再看 │ loss_mask，先看两条样本拼在一起时 token 坐标和 mask
   #18 → #9               │ logprob                              │ 怎样不错位，再追它在 rollout/train 两端的 logprob
                          │                                      │ 偏差，抓手更具体。
   改动 4：把 #19         │ 我单列阶段 5 作为余力项，保证先看完  │ 唯一需要注意的风险点。 按数据流这样排很工整，但按岗位
   MoE、#20 Score         │ #10/#21/#11；Codex                   │ ROI 看，#10 LoRA 会话绑定、#21
   Centering、#16 OPD     │ 按“训练数据流”把这三项接在了 #9 后面 │ Delta（已有现成精读）、#11 Tinker API 比 #19 MoE 路由
   放进了阶段 3（排在阶段 │                                      │ 和 #20 Score Centering 更贴合 Agent 框架工程师
   4 的 #10/#21/#11       │                                      │ JD。别因为卡在阶段 3 后半截，耽误了快速收掉阶段 4。
   前面）                 │                                      │
  ──────
  三、一句话收口（可以直接按 Codex 的 4 阶段走，只加一条截断线）                                                         
  
  Codex 这版 4 阶段已经吸收了我原版的核心逻辑，并在 3 处排得更顺，完全可以直接采用 Codex 的 4 阶段主线，只需要在阶段 3   
  内部划一条「必读 / 余力选读」分界线：                                                                                  
  
    阶段 1：#3(已读) → #1 → #14 → #13 → #5                                                                               
    阶段 2：#4 → #2 → #15(仅自适应并发) → #8 → #6 → #7 → #17 → #12                                                       
    阶段 3（必读段）：#18 → #9  ──► [时间紧时先跳去阶段 4，有余力再回补：#16 OPD → #20 → #19]                            
    阶段 4：#10 → #21(已有精读) → #11                                                                                    
  
  这样既保留了 Codex 的完整数据流连贯性，也守住了我原版的「高 ROI 优先、低优先级可随时截断」原则。
这里是 Gemini 最后给出的判断，请看一下和你当前的判断是否一致。
````

#### 128 · 助手回复 · 2026-12-05 23:38:31

````text
**基本一致。我接受 Gemini 最后提出的调整：在阶段 3 的 `#18 → #9` 后设置一个可以提前转入阶段 4 的位置。** 这是它与我上一版真正有影响的差别。

我赞成的原因是：读完 **#18 变长打包**和 **#9 训推对齐**，你已经能沿同一枚 token 说明它在训练 batch 中的位置、mask 和 logprob。接下来读 **#10 LoRA 会话绑定 → #21 Delta Weight Sync → #11 Tinker API**，就能回答更贴近这个岗位的问题：**新策略何时可用，在途 Agent 会话使用哪一版，算法侧怎样知道发布成功或失败？** 这些问题可以先读，MoE 路由重放和 Score Centering 留到回访具体训练偏差时再展开。

### 我认可的最终路线

| 阶段 | 阅读顺序 |
|---|---|
| **1 · 单次 Agent 实验** | **#3 TITO（已读起点）** → **#1 外部 Agent Harness** → #14 自动化评估 → #13 Trace 与复现 → #5 沙箱编排与排障 |
| **2 · 并发、长尾与恢复** | #4 独立推理服务 → #2 会话亲和 → **#15 自适应并发（本轮只看限流）** → #8 缓冲队列 → #6 Staleness → #7 主动中断续跑 → #17 崩溃恢复 → #12 Straggler 诊断 |
| **3 · 训练侧的基本交接** | **#18 变长打包 → #9 训推对齐**。时间充足，接着读 **#16 OPD → #20 采样支持集重放 → #19 MoE 路由重放**；时间紧，先进入阶段 4，之后按这个顺序回补。 |
| **4 · 策略发布与服务接口** | **#10 在线 LoRA → #21 Delta Weight Sync → #11 Tinker API** |

有一个措辞我会稍作调整：Gemini 称 `#18 → #9` 为“必读段”，我更愿意叫它**阶段 3 的最小阅读范围**。**#18 仍是单方推荐**；把它放在这里，是因为你已读过 `loss_mask`，用两条轨迹拼成一个 batch 就能接上 #9。对 #16 也一样：OPD 仍是双方认可的 P1，只是可以后读。**阅读位置和投入深度分别决定。**

所以，**现在的第一个新内容是 #1 外部 Agent Harness**。范围收在一个问题上：**模型返回 `call` 后，工具究竟由谁、在哪个环境里执行，结果 `4` 又从哪里回到任务？** 这点讲清楚就接 #14，追同一份任务产物怎样得到评分。

以上是 Terminal 中的最终判断，尚未改写 Markdown 中的旧顺序。
````

#### 129 · 用户 · 2026-12-05 23:38:52

````text
好的，那么在终端中最后再答应一遍吧，按照你之前的格式。
````

#### 130 · 助手回复 · 2026-12-05 23:39:03

````text
## Post-Training Infra · 最终推荐阅读顺序（21 项）

`00–20` 是推荐阅读位置，`#` 是 Current Reading List 中的固定编号。**当前从 `01 · #1 外部 Agent Harness` 开始。**

---

### [阶段 0 · 已读起点] 多轮交互怎样形成训练轨迹

**00. #3　TITO / Token 级连续轨迹**　[D01 · P0 · ☑ 已读]  
└─ 沿用已经读过的 `call → 工具返回 4 → done`。TITO 图稿暂缓，这个例子继续作为后面阅读的起点。

### [阶段 1 · 单次 Agent 实验] 执行 → 评分 → 复查 → 排障

**01. #1　外部 Agent Harness / 沙箱 / 工具环境**　[D01 · P0 · **下一项**]  
└─ 模型返回 `call` 后，谁执行工具、执行发生在哪里、结果 `4` 怎样回到任务？读到能画清 Harness、Adapter 和工具执行环境的交接即可。

**02. #14　自动化评估体系（Eval / Verifier / Judge）**　[D07 · P0 · 已有检索底稿]  
└─ 沿同一任务追到 Verifier：它收到什么产物、怎样返回分数，代码测试失败和评分器异常如何分别记录？

**03. #13　实验复现与全链路 Trace / 可观测性**　[D07 · P0 · 已有检索底稿]  
└─ 从一条低分结果反查模型请求、工具返回、运行版本和评分器版本，判断能否复现当时的失败。

**04. #5　沙箱编排、限流与排障**　[D01 · P0 · 已有检索底稿]  
└─ Trace 停在工具执行处时，查沙箱是否创建、Pod 是否就绪、RPC 是否超时，以及资源由谁回收。

### [阶段 2 · 批量 Agent 实验] 服务接入 → 路由限流 → 队列反压 → 故障恢复

**05. #4　Server Mode / 独立推理服务化**　[D01 · P0]  
└─ 跟一次 worker 发往模型服务的请求，定位任务 ID、超时、取消和响应分别由哪一端处理。

**06. #2　Prefix Cache 与会话亲和路由**　[D01 · 深度有分歧]  
└─ 多轮请求留在原实例可以复用多少 KV？原实例过载时，比较继续排队和换实例重新 prefill 的代价。

**07. #15　推理路由演进 / 自适应并发**　[D01 · P1]  
└─ **本轮只读自适应并发**：服务积压后，框架根据什么信号收紧在途请求上限，又何时恢复接纳？

**08. #8　独立异步缓冲队列（TransferQueue / ReplayBuffer）**　[D02 · 深度有分歧 · 已有精读材料]  
└─ 对照 Slime 和 Miles：一个在提交新任务前检查积压，一个在缓冲区写满时挂起生产协程。找出谁等待、谁唤醒。

**09. #6　全异步解耦与 Staleness 控流**　[D02 · P0]  
└─ 给队列里的样本加上策略版本：样本由 v7 生成，到 v10 才被领取。消费端依据什么判断它还能否用于训练？

**10. #7　长尾中断续跑（Partial Rollout / Abort）**　[D02 · P0]  
└─ 调度器**主动暂停**慢任务时，保存的是 token 前缀、工具结果还是原始 prompt？这决定下一次从哪里继续。

**11. #17　In-Flight Rollout Checkpoint / Rollback 与前缀恢复**　[D07 · P0]  
└─ 紧接 #7，把场景换成 **worker 或 Pod 意外退出**。哪些状态已经持久化？工具已执行、结果尚未登记时怎样恢复？

**12. #12　Straggler 诊断与弹性容错恢复**　[D07 · P0]  
└─ 用一次慢任务收束本阶段：依据时间线判断慢在排队、模型、工具还是节点，再决定限流、迁移、重试或隔离。

### [阶段 3 · 训练侧交接] 沿同一枚 token 查位置、概率与监督

**13. #18　Remove Padding / 变长序列打包**　[D03 · 单方推荐]  
└─ 把两条轨迹拼进一个 batch，确认 attention 边界和工具 token 的 `loss_mask` 仍然对准各自的样本。

**14. #9　训推分布对齐（Mismatch / TIS / MIS / TOP）**　[D03 · P1]  
└─ 在上一步定位的 token 上比较两端 logprob。先查策略版本、上下文与 mask，再追同一版本下的后端数值差异。

**到这里已完成阶段 3 的最小阅读范围。时间紧时，从 `14` 直接进入阶段 4 的 `18`；完成阶段 4 后，再按 `15 → 16 → 17` 回补。**

**15. #16　On-Policy Distillation（OPD）**　[D03 · P1]  
└─ 学生实际生成一条轨迹后，教师在哪一步提供监督？返回结果怎样对应到同一序列的同一个位置？

**16. #20　Score Centering + 采样支持集重放**　[D03 · 单方推荐]  
└─ 追踪 top-k / top-p 截断后允许采样的候选集合，看训练端怎样利用它重算概率，以及中心化作用于哪一段训练信号。

**17. #19　MoE 路由重放（R2 / R3）**　[D03 · 单方推荐]  
└─ 以 verl 为例，区分 R2 的训练端路由和 R3 的 rollout 路由，再看打包后专家索引怎样跟随原 token。

### [阶段 4 · 策略发布] 会话版本 → 权重切换 → 对外训练接口

**18. #10　LoRA 在线发布 / Multi-LoRA RL**　[D04 · P1]  
└─ 会话使用 v3 adapter 开始，中途发布 v4。下一轮用哪一版？谁还持有 v3，何时可以回收？

**19. #21　增量 / 差分权重同步（Delta Weight Sync）**　[D04 · 单方推荐 · 已有精读材料]  
└─ 区分差分已发布、主机 checkpoint 已重建、推理 GPU 已切换三个时刻。部分 rank 更新失败时，确认各自还能从哪份基线恢复。

**20. #11　Tinker API / 训练服务化接口**　[D05 · P1]  
└─ 最后回到算法团队的视角：提交训练工作后，接口怎样交回结果、版本与失败信息？用前面读过的实际链路判断哪些状态应向调用方公开。

---

### [两条并行基础线]

- **Python asyncio 与并发工程**：随 **#4、#15、#8、#7** 看远端取消、并发上限、队列唤醒和任务中断。
- **Kubernetes 与容器排障**：随 **#5、#17、#12** 看 Pod 生命周期、持久化恢复、节点故障与隔离。

本轮仅在 Terminal 展示最终顺序，未修改文件。
````

#### 131 · 用户 · 2026-12-05 23:41:33

````text
好的，那么请按照这里的内容，在末尾把阅读顺序放在末尾，可以吗？
也就是直接替换掉原来的三阅读深度和范围。
可以直接采用当前方式直接放进去。
请给出你的理解，并在 Terminal 中打印出你认为需要修改的地方。
````

#### 132 · 助手进度 · 2026-12-05 23:41:44

````text
我的理解是：采用刚才确认的 21 项最终顺序，全文件只保留一份阅读路线，放在末尾。具体改动是：

- 删去文件开头的旧版「四阶段阅读顺序」。
- 保留「一、按 Domain 归类的岗位阅读机制」和「二、表外两项硬性基础补充」。
- 将「三、阅读深度与范围」替换为「三、推荐阅读顺序」，沿用上一轮的 `00–20` 阅读位置、固定 `#编号`、阅读提示和两条并行基础线。

末尾的顺序如下：

```text
00       #3
01–04    #1 → #14 → #13 → #5
05–12    #4 → #2 → #15 → #8 → #6 → #7 → #17 → #12
13–17    #18 → #9 → #16 → #20 → #19
18–20    #10 → #21 → #11
```

读完位置 `14` 的 `#9` 后，时间紧就先去位置 `18` 的 `#10`，再回来补 `15–17`。我会按你这次“直接放进去”的确认落盘，并同步校验新位置和顺序。
````

#### 133 · 助手回复 · 2026-12-05 23:42:27

````text
已将最终路线放在文件末尾，以 **「三、推荐阅读顺序」** 替换原来的「三、阅读深度与范围」，并移除了文件开头的旧路线。[查看末尾的阅读顺序](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:74)

现在文件依次是：

1. **按 Domain 归类的岗位阅读机制**：保留 21 项的固定编号、阅读深度和进度。
2. **表外两项硬性基础补充**：Python asyncio 与 Kubernetes。
3. **推荐阅读顺序**：从已读的 **#3 TITO** 出发，下一项是 **#1 外部 Agent Harness**。阶段 3 读完 **#9 训推对齐**后，时间紧可先进入阶段 4，再回补 **#16 → #20 → #19**。

已核对 21 项各出现一次，所有编号链接均能跳回对应条目；5 项一致性测试通过。
````

#### 134 · 用户 · 2026-12-05 23:50:10

````text
好的，我们现在来看一下这边的 TokenInTokenOut 的内容。在阅读的过程中，我会从阶段 0 这里的 TokenInTokenOut 开始查看，然后在 ReadingList 中点击 TokenIn 和 TokenOut，再去查看 TokenIn 和 TokenOut。

这为什么目前被放在了轨迹管理这里？然后发现了一个问题：轨迹管理其实当中混合了多个步骤。也就是说，这里既有从一开始把东西发出去的部分，还包含了接收回来的部分，以及如何构建对应的 Tradictory 这几个机制。

我想知道的是，这个和当前的 ReadingList 当中是否有耦合和嵌入的部分？
或者说，我在这里看到的 rollout 和轨迹构建本身，这里一方面出现了沙箱及 Slime 当中的通过沙箱向外面发送请求，同时也出现了对应的 Harbor 里面向对应的工具环境直接放进去什么的，同时出现了内部的轨迹采集的逻辑。这一系列都可以归为机制一。但是同时，Token in Token out 的连续轨迹是在其中发送请求和回收请求的部分当中的一个内部分支。如果全都放在了 Mechanism 当中的 Trajectory Management，那这里的 Trajectory Management 里面的那一张，那一个 Trajectory Management Mechanism 里面就会涵盖非常多的内容。虽然它们确实都长在一样的根枝下面，但是对应的在内部的 MD 文件以及函数图中就会显得这里的一个 Mechanism 涵盖了其他所有内部的内容，就会不能够构成比较基本的原子的概念进行消化。
反而变成了一种涵盖所有内容。
我在想的是，我们当前把所有的 Mechandes 全部拆开，并且单独建立 folder。碰到这样子的问题，我们应该怎么做？

不要修改任何内容，请告诉我你的计划以及你的判断。
````

#### 135 · 助手回复 · 2026-12-05 23:50:28

````text
**我的判断是：TITO 应该从 Trajectory Management 的“默认阅读入口”中拆出来，成为独立机制；现有 Trajectory Management 保留为跨机制的端到端 walkthrough。** 你指出的问题确实存在，而且关键在于**从 Reading List 点击后，读者预期看到什么**。

阶段 0 写的是 **#3 TITO**。读者点进去，想回答的是一个很窄的问题：**第一轮实际生成的 token，怎样原样成为第二轮输入的一部分？** 目前清单的优先入口却打开了整篇《从模型请求到训练样本》：先看 CLI 和代理，再看模型回包、历史分支，最后看样本导出。那篇文章本身讲得通，但作为 **#3 的第一站**，范围确实过大。[当前 Reading List](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:20) · [现有端到端正文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.md)

### 为什么当初放在一起，现在又值得拆开？

当初是在**跟一次任务**：Claude CLI 请求模型，模型生成工具调用 `call`，工具返回 `4`，模型接着生成 `done`。把全过程放在一起，最容易看清哪个对象交给了谁。

现在是在**按机制学习**。同一个 `4`，在不同机制里要回答的问题完全不同：

| 观察点 | 当前应该消化的原子问题 | 归属 |
|---|---|---|
| CLI 收到 `call`，工具返回 `4` | 谁启动 Agent？谁执行工具？结果怎样跨过进程或沙箱边界回到 CLI？ | **#1 外部 Agent Harness / 沙箱 / 工具环境** |
| 第二轮请求带回 `[P, call, 4]` | `call` 对应的真实采样 IDs 从哪里取回？`apply_chat_template` 用来确定什么？新增的 `4` 和角色标记怎样编码、拼接？ | **#3 TITO**，对应总表 **D01 第 4 项** |
| 同一会话出现第二个请求或一份摘要 | 新请求接在哪段历史？何时新建分支，何时切段？ | **轨迹的历史归属与分支管理** |
| 会话结束 | 哪些记录组成一份 `Sample`？哪些位置参与 loss？ | **样本导出与训练掩码** |

所以，**从沙箱发出请求本身还不能说明发生了 TITO**。第一轮回包时保存真实输出 IDs、第二轮构造输入时有条件地复用它们，这两个时刻合起来，才构成你想读的机制。类似地，Harbor 把工具或运行材料交给环境，属于任务执行侧的交接；仅凭这一步，也无法推断模型轨迹采用了哪种 token 续接方式。

### 我建议怎样处理目录与链接

**原则是：Reading List 的一个条目，默认打开一篇能独立回答该条目问题的正文；端到端文章负责把这些机制串起来。** 两篇文章可以复用同一个案例和同一份源码证据。

我的具体计划是：

1. **先只拆 TITO。** 建立独立的 `mechanisms/token-in-token-out/`。它的正文从“第一轮已经留下采样 IDs”开始，到“第二轮 `input_ids` 已构造或已回退”结束。用之前确认的两张局部图对照 Slime 和 Dressage。沙箱如何启动是前置，训练 Sample 如何导出是下游，各用一个链接接回。
2. **让阶段 0 的入口与标题一致。** `阶段 0 → Reading List #3 → TITO 精读`。总表 D01 第 4 项和机制对照表的 TITO 行也指向同一个专题。这样，点“Token In / Token Out”就直接看到 **tokenizer、模板、真实前缀和新增后缀**。
3. **保留现有 Trajectory Management 正文。** 继续用它回答“这次 Agent 运行怎样走到训练 Sample”。只需在 §2.2 的续接位置链接到 TITO 专文；TITO 专文反向链接回来。现阶段不必为了目录整齐而移动这篇已经读顺的文章。
4. **其余内容按真实阅读需求再拆。** 当你开始读 #1，而且已有足够证据对照“谁运行 Agent、谁执行工具、谁管理环境”，再建立独立 Harness 专题。历史分支、压缩和样本导出暂时留在原 walkthrough。函数多、步骤多，本身不足以成为建新目录的理由。

**判断一段内容该不该独立，最有效的问题是：同一任务的其他部分保持原样，这一段的实现能不能单独替换？** 同一个 Harness 可以改用不同的 token 续接算法；同一套 TITO 也可以接到不同的 CLI、代理或沙箱上。它们有明确的交接，又各自有实现选择，这正是值得拆成两个学习机制的情况。

本轮只给出判断和计划，未修改任何内容。
````

#### 136 · 用户 · 2026-12-05 23:53:09

````text
你这次抓到的正是整个知识库结构最核心的根因。                                                                           
  
  我先坦诚修正我上一轮的前提：之前我建议把 TITO 留在 trajectory-management/ 里，前提是把 mechanisms/                     
  顶层当成少数几个“粗粒度阶段目录”（轨迹阶段、缓冲阶段、权重阶段）。但一旦你决定按                                       
  00-repo-reading/topics/post-training-infra/current-reading-list.md 把机制全部拆成原子                                  
  folder，原来那种“大阶段包圆”的做法就会彻底失效——你点 #3 TITO 却掉进一个同时装着 Harness、Proxy                         
  转发、前缀缓存、分支树、摘要切段和奖励归属的大文件，恰恰暴露了「端到端场景图」和「原子机制」混在一起的问题。           
  ──────
  一、为什么会出现耦合与膨胀？                                                                                           
  
  00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.md 是在总表
  30 项机制拆出来之前写的，它本质上是一张「端到端场景全程图」（跟踪一个 Claude CLI                                       
  两轮工具调用从头到尾的所有步骤），天然横跨了清单里的至少 3 个原子机制：                                                
  
  1. #1 外部 Agent Harness / 工具环境：拉起 CLI、执行工具、把 4 传回；                                                   
  2. #4 Server Mode / Proxy 转发：把 /v1/messages 转成模型服务调用；                                                     
  3. #3 TITO / Token 级连续轨迹：复用上一轮真实 token_ids、只编增量后缀、保住 loss_mask 不错位（以及分支/摘要断链）。    
  
  当它们挤在同一份 *-mechanism.md 里，每个概念都不是原子的；后面再写 #1、#4、#5                                          
  时，就会反复把同一条链路画三四遍，或者互相打架。                                                                       
  ──────
  二、如果所有 Mechanism 全部拆成独立原子 Folder，应该怎么处理耦合？                                                     
  
  核心原则只有一句话：每个 folder 只拥有「一个原子问题 +                                                                 
  严格的黑盒边界」；上下游长在同一根枝上的相邻机制，一律折叠成黑盒方块并外链出去，不重复展开。                           
  
  具体落地靠 3 条固定规则：                                                                                              
  
  规则 1：每个原子 Folder 先划「输入边界 → 本章只展开一格 → 输出边界」                                                   
  
  同样是 Claude CLI → Proxy → SGLang → 训练 Sample 这根枝条，拆成三个独立原子目录后，各自只画自己那一格：                
  
    整条主线： [① Harness/工具(#1)] ──► [② Server/Proxy(#4)] ──► [③ TITO 连续轨迹(#3)] ──► [④ 评估(#14)]                 
  
  • mechanisms/agent-sandbox-harness/（#1）                                                                              
      • 只展开：谁启动外部 Agent / Harbor 环境、模型返回 call 后谁在沙箱里跑工具、工具结果 4 怎么回填给下一轮。          
      • 折叠成黑盒：请求进了 Proxy 后怎么变 input_ids 和复用旧 token？→ 图里只画一个方块 [模型服务 / TITO → 见 #4 /      
      #3]，绝不展开消息树和前缀缓存。                                                                                    
  • mechanisms/server-mode-rollout/（#4）                                                                                
      • 只展开：推理引擎怎样暴露独立 HTTP/OpenAI 服务、请求如何带 session_id 关联到任务、超时/取消信号如何从 rollout     
      传到远端推理实例。                                                                                                 
      • 折叠成黑盒：工具怎么执行（见 #1）、token 怎么拼成样本（见 #3）。                                                 
  • mechanisms/tito-token-continuity/（#3）                                                                              
      • 只展开：为什么不能把多轮文本重分词？ 给定上一轮真实采样的 (prompt_ids, output_ids, logprobs)                     
      和本轮新增工具观察，如何复用前缀、只编后缀（白盒直接拼 verl/SkyRL vs 黑盒查前缀缓存重建                            
      Slime/Dressage）、断链时如何切段、以及 loss_mask 如何标记。                                                        
      • 折叠成黑盒：CLI 怎么起（见 #1）、HTTP 服务怎么部署和超时取消（见 #4）。                                          
  

  规则 2：用「1 行定位条 + 共享局部案例」保持连贯，而不是把大图复制到每个文件                                            
  
  每个原子机制的 *-mechanism.md 顶部放一行极简定位条，高亮自己当前在哪一格（就像读源码时的调用栈位置）：                 
  
  • #1 顶部：[▶ #1 Harness/工具执行] → #4 模型服务 → #3 TITO 连续轨迹 → #14 评估                                         
  • #3 顶部：#1 Harness/工具执行 → #4 模型服务 → [▶ #3 TITO 连续轨迹] → #14 评估                                         
  
  这样每一篇机制图都只有 2–3 列泳道、1 个核心问题、1                                                                     
  组清晰的输入/输出，真正做到原子化可消化，同时读完几篇自然能拼回整棵树。                                                
  
  规则 3：给「跨机制的端到端案例」留一个独立角色，不要拿它顶替原子机制                                                   
  
  对于已经写得很好的 trajectory-management/，不要为了原子化把它撕碎或删掉——它恰恰是最宝贵的「端到端串联案例（Slime vs    
  Dressage 两轮全景）」。                                                                                                
  
  如果以后你决定让 mechanisms/ 严格 1:1 对应清单里的原子机制，有两种很干净的安置法：                                     
  
  1. 定位升级（改动最小）：把 trajectory-management/ 单独定位为端到端综合案例（例如移到同级的 scenarios/trajectory-      
  management/，或者保留原路径但在导航里显式标为「综合案例」而非单个原子机制），然后为 #1、#3、#4 各自建立轻量的原子      
  folder；其中 #3 tito-token-continuity/ 的黑盒证据直接链接指向这份综合案例的第 2.2 节，无需重写一遍。                   
  2. 新旧分治（零迁移成本）：trajectory-management/ 暂时不动（不碰现有 Hugo readingSource                                
  链接），但从现在开始所有新立项的机制目录（#1、#14、#13、#5……）全部严格按原子黑盒边界建夹；等回头补 verl / SkyRL 的白盒 
  TITO 时，再把独立的原子 tito-token-continuity/ 抽出来。                                                                
  ──────
  三、给你一把以后随时可用的「原子拆分判别尺」                                                                           
  
  遇到任何两个看似“长在同一根枝下”的机制（比如 #1 vs #5、#7 vs #17、#4 vs #2），只要问两个问题：                         
  
  1. 换掉它时，只改接口的哪一侧？核心失败模式是不是独立的？（是 → 拆成独立原子 folder，互指黑盒）                        
  2. 如果合在同一张图里，图会不会同时回答两个不同的“为什么”？（会 → 说明那是端到端场景图，不是原子机制图，必须拆开）     
  
  按这套边界来看，你现在的 00-repo-reading/topics/post-training-infra/current-reading-list.md 里那 21                    
  项本身划分得已经非常接近原子粒度——唯一“超重”的正是历史遗留的 trajectory-management/ 这一个目录。你接下来打算采用「方案 
  1（把 trajectory-management 单独标成端到端案例，给 #3 TITO 独立原子位）」还是「方案 2（旧的暂不动，从 #1               
  开始全部严格按原子边界建夹）」？ 
请查看一下当前 Gemini 的内容和你的方案有什么区别，以及你会推荐怎么去使用。
或者说，安装后，当前这个内容是否成熟，适合做成一个技能。
````

#### 137 · 用户 · 2026-12-05 23:53:22

````text
你这次抓到的正是整个知识库结构最核心的根因。                                                                           
  
  我先坦诚修正我上一轮的前提：之前我建议把 TITO 留在 trajectory-management/ 里，前提是把 mechanisms/                     
  顶层当成少数几个“粗粒度阶段目录”（轨迹阶段、缓冲阶段、权重阶段）。但一旦你决定按                                       
  00-repo-reading/topics/post-training-infra/current-reading-list.md 把机制全部拆成原子                                  
  folder，原来那种“大阶段包圆”的做法就会彻底失效——你点 #3 TITO 却掉进一个同时装着 Harness、Proxy                         
  转发、前缀缓存、分支树、摘要切段和奖励归属的大文件，恰恰暴露了「端到端场景图」和「原子机制」混在一起的问题。           
  ──────
  一、为什么会出现耦合与膨胀？                                                                                           
  
  00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.md 是在总表
  30 项机制拆出来之前写的，它本质上是一张「端到端场景全程图」（跟踪一个 Claude CLI                                       
  两轮工具调用从头到尾的所有步骤），天然横跨了清单里的至少 3 个原子机制：                                                
  
  1. #1 外部 Agent Harness / 工具环境：拉起 CLI、执行工具、把 4 传回；                                                   
  2. #4 Server Mode / Proxy 转发：把 /v1/messages 转成模型服务调用；                                                     
  3. #3 TITO / Token 级连续轨迹：复用上一轮真实 token_ids、只编增量后缀、保住 loss_mask 不错位（以及分支/摘要断链）。    
  
  当它们挤在同一份 *-mechanism.md 里，每个概念都不是原子的；后面再写 #1、#4、#5                                          
  时，就会反复把同一条链路画三四遍，或者互相打架。                                                                       
  ──────
  二、如果所有 Mechanism 全部拆成独立原子 Folder，应该怎么处理耦合？                                                     
  
  核心原则只有一句话：每个 folder 只拥有「一个原子问题 +                                                                 
  严格的黑盒边界」；上下游长在同一根枝上的相邻机制，一律折叠成黑盒方块并外链出去，不重复展开。                           
  
  具体落地靠 3 条固定规则：                                                                                              
  
  规则 1：每个原子 Folder 先划「输入边界 → 本章只展开一格 → 输出边界」                                                   
  
  同样是 Claude CLI → Proxy → SGLang → 训练 Sample 这根枝条，拆成三个独立原子目录后，各自只画自己那一格：                
  
    整条主线： [① Harness/工具(#1)] ──► [② Server/Proxy(#4)] ──► [③ TITO 连续轨迹(#3)] ──► [④ 评估(#14)]                 
  
  • mechanisms/agent-sandbox-harness/（#1）                                                                              
      • 只展开：谁启动外部 Agent / Harbor 环境、模型返回 call 后谁在沙箱里跑工具、工具结果 4 怎么回填给下一轮。          
      • 折叠成黑盒：请求进了 Proxy 后怎么变 input_ids 和复用旧 token？→ 图里只画一个方块 [模型服务 / TITO → 见 #4 /      
      #3]，绝不展开消息树和前缀缓存。                                                                                    
  • mechanisms/server-mode-rollout/（#4）                                                                                
      • 只展开：推理引擎怎样暴露独立 HTTP/OpenAI 服务、请求如何带 session_id 关联到任务、超时/取消信号如何从 rollout     
      传到远端推理实例。                                                                                                 
      • 折叠成黑盒：工具怎么执行（见 #1）、token 怎么拼成样本（见 #3）。                                                 
  • mechanisms/tito-token-continuity/（#3）                                                                              
      • 只展开：为什么不能把多轮文本重分词？ 给定上一轮真实采样的 (prompt_ids, output_ids, logprobs)                     
      和本轮新增工具观察，如何复用前缀、只编后缀（白盒直接拼 verl/SkyRL vs 黑盒查前缀缓存重建                            
      Slime/Dressage）、断链时如何切段、以及 loss_mask 如何标记。                                                        
      • 折叠成黑盒：CLI 怎么起（见 #1）、HTTP 服务怎么部署和超时取消（见 #4）。                                          
  

  规则 2：用「1 行定位条 + 共享局部案例」保持连贯，而不是把大图复制到每个文件                                            
  
  每个原子机制的 *-mechanism.md 顶部放一行极简定位条，高亮自己当前在哪一格（就像读源码时的调用栈位置）：                 
  
  • #1 顶部：[▶ #1 Harness/工具执行] → #4 模型服务 → #3 TITO 连续轨迹 → #14 评估                                         
  • #3 顶部：#1 Harness/工具执行 → #4 模型服务 → [▶ #3 TITO 连续轨迹] → #14 评估                                         
  
  这样每一篇机制图都只有 2–3 列泳道、1 个核心问题、1                                                                     
  组清晰的输入/输出，真正做到原子化可消化，同时读完几篇自然能拼回整棵树。                                                
  
  规则 3：给「跨机制的端到端案例」留一个独立角色，不要拿它顶替原子机制                                                   
  
  对于已经写得很好的 trajectory-management/，不要为了原子化把它撕碎或删掉——它恰恰是最宝贵的「端到端串联案例（Slime vs    
  Dressage 两轮全景）」。                                                                                                
  
  如果以后你决定让 mechanisms/ 严格 1:1 对应清单里的原子机制，有两种很干净的安置法：                                     
  
  1. 定位升级（改动最小）：把 trajectory-management/ 单独定位为端到端综合案例（例如移到同级的 scenarios/trajectory-      
  management/，或者保留原路径但在导航里显式标为「综合案例」而非单个原子机制），然后为 #1、#3、#4 各自建立轻量的原子      
  folder；其中 #3 tito-token-continuity/ 的黑盒证据直接链接指向这份综合案例的第 2.2 节，无需重写一遍。                   
  2. 新旧分治（零迁移成本）：trajectory-management/ 暂时不动（不碰现有 Hugo readingSource                                
  链接），但从现在开始所有新立项的机制目录（#1、#14、#13、#5……）全部严格按原子黑盒边界建夹；等回头补 verl / SkyRL 的白盒 
  TITO 时，再把独立的原子 tito-token-continuity/ 抽出来。                                                                
  ──────
  三、给你一把以后随时可用的「原子拆分判别尺」                                                                           
  
  遇到任何两个看似“长在同一根枝下”的机制（比如 #1 vs #5、#7 vs #17、#4 vs #2），只要问两个问题：                         
  
  1. 换掉它时，只改接口的哪一侧？核心失败模式是不是独立的？（是 → 拆成独立原子 folder，互指黑盒）                        
  2. 如果合在同一张图里，图会不会同时回答两个不同的“为什么”？（会 → 说明那是端到端场景图，不是原子机制图，必须拆开）     
  
  按这套边界来看，你现在的 00-repo-reading/topics/post-training-infra/current-reading-list.md 里那 21                    
  项本身划分得已经非常接近原子粒度——唯一“超重”的正是历史遗留的 trajectory-management/ 这一个目录。你接下来打算采用「方案 
  1（把 trajectory-management 单独标成端到端案例，给 #3 TITO 独立原子位）」还是「方案 2（旧的暂不动，从 #1               
  开始全部严格按原子边界建夹）」？ 
请查看一下当前 Gemini 的内容和你的方案有什么区别，以及你会推荐怎么去使用。
或者说，安装后，当前这个内容是否成熟，适合做成一个技能。
请先在 Terminal 中给出判断，不要立马修改已有的内容。
````

#### 138 · 助手回复 · 2026-12-05 23:53:41

````text
**我推荐 Gemini 方案 1 的“原址标注”版本：把 `trajectory-management/` 明确定位为端到端案例，保留现有正文和路径；给 TITO 一个独立的原子机制入口。** 实施节奏沿用方案 2：读到哪个机制、拿到足够源码证据，再建哪个目录。这样能解决你已经遇到的导航问题，也能保住那篇好读的两轮 walkthrough。

### Gemini 和我的方案，真正差在哪里？

我的上一版主要解决了 **“点击 #3 TITO 应该看到什么”**。Gemini 多给出了一层可复用的方法：**每篇先写输入、核心动作和输出，再用一个共享案例指向相邻机制。** 这部分值得采纳。但有三处需要调整。

| Gemini 的建议 | 我的判断 |
|---|---|
| 用 `#1 Harness → #4 Server → #3 TITO → #14 评估` 做定位条 | 适合表示**阅读关系**，容易被误读成源码调用顺序。在我们读过的 Slime 路径里，Adapter 先为本轮构造 `input_ids`，再向 SGLang 发请求。看到 Proxy 转发也只能确认请求经过哪一层；要确认 #4 Server Mode，还得看服务如何启动、由谁持有、生命周期怎样管理。 |
| 用“白盒直接拼接、黑盒 Proxy 重建”组织各仓 TITO | **把两件事分开记录更准确。** 黑盒／白盒回答“框架能观察 Agent 的哪些步骤”；TITO 回答“旧 IDs 从哪里取、新后缀怎样编码、接不上时返回什么”。黑箱 CLI 经 Proxy 接入，同样可以保留真实采样 IDs。给具体调用路径定性，比给整个仓库贴标签可靠。 |
| 每个机制都限制成一格、2–3 列泳道；一张图回答两个“为什么”就拆 | **保留问题边界，放宽图的形式。** TITO 的正常拼接和失败回退回答的是同一个问题：“本轮最终使用哪一份 `input_ids`？”这两个分支放在一张图里反而更清楚。如果开始解释 Pod 怎样启动、工具副作用怎样恢复、reward 怎样分配，才真正越出了 TITO 的范围。 |

### 我会怎样用这套方法？

就拿你最在意的 **“从阶段 0 点击 #3”** 做验收。理想的阅读路径是：

```text
Current Reading List · #3 TITO
  └─ tito-token-continuity/README.md
      ├─ 本轮问题：第二轮最终送给模型的 input_ids 是怎样构造的？
      ├─ Slime：先编码完整请求，再校验能否复用历史前缀
      ├─ Dressage：选定 lineage，再编码新增后缀、拼回历史 IDs
      └─ 放回完整任务：链接到 Trajectory Management §2.2
```

**TITO 的停止位置可以定得很具体：本轮 `input_ids` 已经得到，或者已经决定回退到完整编码。** 首轮 logprob 值得出现，因为它解释了为什么必须保住采样 token 的身份；它不必作为拼接函数的输入来画。`loss_mask` 用一句话交代下游用途，然后链接到样本导出。这样，读完 #3 就能回答一个完整问题，而且知道往哪里看它的前因后果。[现有两轮续接案例](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.md:245)

我倾向**现在就确定 TITO 的独立位置**，不必等 verl、SkyRL 的报告写完才决定。Slime 和 Dressage 已经展示了两种可对照的具体实现，足以支撑首版。#1 Harness、#4 Server Mode 则按实际阅读逐个展开。现有导航校验还要留意一点：它目前把 `mechanisms/` 下的专题目录与 `reading_topic` 对应起来。将来切换入口时，需要让校验能识别“原子机制入口”和“关联的综合案例”这两种角色。

### 现在成熟到可以做成技能了吗？

**成熟到可以试做一个仓库级技能；我会先试用，再决定是否安装为跨项目通用技能。** 已经稳定的是“怎样决定一个机制专题的边界”。还需要验证的是：离开 TITO 这个例子，它能否同样自然地处理队列、故障恢复和服务接口。

这个技能最值得负责的只有一个动作：**给定阅读清单中的一项和一个真实场景，判断应该新建原子专题、扩充已有报告，还是只链接综合案例。** 输出固定到四个问题就够了：

1. **本篇唯一要回答的问题是什么？**
2. **输入是什么，读到哪个结果就停？**
3. **哪段调用有固定版本证据，哪些上下游只需给链接？**
4. **从 Reading List 点击后，读者能否直接找到这个问题的答案？**

我会用 **#3 TITO** 检验它能否把原子机制从综合案例中抽出来，再用 **#7 主动中断续跑 / #17 崩溃恢复**检验它能否分清相邻机制：前者追“调度器主动暂停时交回什么”，后者追“进程消失后还能从哪里恢复”。这两类案例都处理顺了，再把规则固化进技能。已有 `repo-reading-scope` 继续负责单步源码范围，新技能只补**专题归属、边界和导航**这一层。

本轮只在 Terminal 给出判断，未执行命令或修改文件。
````

#### 139 · 用户 · 2026-12-05 23:55:19

````text
请先给出你最后的判断标准，以及你打算如何以 folder 作为运行的层级。
在终端中给出对应的文件夹具体应该长什么样子
及对应合适的文件夹创建树
````

#### 140 · 助手回复 · 2026-12-05 23:55:39

````text
**我的最终判断是：`mechanisms/` 下以“能独立读完的机制”为工作单元；现有 `trajectory-management/` 原址保留，明确标为“跨机制综合案例”。TITO 单独放在 `mechanisms/tito-token-continuity/`。**

这样安排，首先解决你实际遇到的问题：**从 Reading List 点 #3 TITO，第一眼就该看到“第二轮的 `input_ids` 怎样构造”，而从综合案例进入，才沿 CLI、模型请求、工具返回、历史续接和 Sample 导出走完全程。**

## 一、什么情况下值得单独建 folder？

我会用下面四条标准判断。**决定是否拆分的是问题和交接边界，函数多少、涉及几个框架、可以画几列泳道，都只影响讲解篇幅。**

| 判断标准 | 具体问法 | 以 TITO 为例 |
|---|---|---|
| **① 有独立的问题** | 能否用一句问句说明读者点进来要弄清什么？ | 有了首轮真实 token 和第二轮工具结果，怎样得到本轮最终使用的 `input_ids`？ |
| **② 有清楚的起点和停止位置** | 从什么已经准备好的数据开始？读到哪个结果就可以返回主线？ | 从历史 token、当前消息和工具定义开始；读到成功拼接，或回退到完整编码为止。 |
| **③ 有自己的失败判断** | 哪个条件失败会改变本机制的结果？同一任务中，能否单独替换这段实现？ | 前缀匹配有歧义、模板边界无法确认时，需要换一份 `input_ids`。Slime 和 Dressage 对这个问题已有不同实现。 |
| **④ 有足以开读的源码证据** | 至少能否在一个固定版本里指出实际入口、关键数据和返回结果？ | 已有 Slime `18868a79` 和 Dressage `3e3142fe` 的函数记录，可以直接做第一版逐仓对照。 |

再用 **#7 与 #17** 检验这个标准：同样叫“恢复”，#7 从**调度器主动暂停任务**开始，要查运行中的 worker 能交回什么；#17 从**worker 或 Pod 已经消失**开始，要查持久化状态还能恢复到哪里。起点、可用状态和失败判断都不同，值得分别建专题。

## 二、怎样以 folder 作为执行层级？

以后选定一个 Reading List 条目，就以它指向的 **一个机制 folder** 作为本轮工作范围。

| 层级 | 本轮在这里做什么 |
|---|---|
| **Reading List** | 决定现在读哪项，保留固定编号、深度和个人进度。 |
| **机制 folder 的 `README.md`** | 交代这次的问题、输入、停止位置和可读版本。读者从这里选择“先读机制”或“直接查某个 repo”。 |
| **`<folder>-mechanism.md`** | 用同一个小案例画清本机制的正常路径、关键分支和回退。遇到上游或下游，用一句交接说明和链接带过。 |
| **`reports/<repo>.md`** | 放该 repo 的固定版本、启用条件、真实函数与数据字段。以后新增一个框架，先补报告，有了可核对的差异再更新机制正文。 |
| **综合案例** | 把机制放回完整任务，供读者看全景。原子专题引用案例中的具体一节，案例也能链接回来。 |

这里有一个实用的停止规则：**读 TITO 时，如果下一问变成“沙箱是谁创建的”或“最终 reward 归给哪份 Sample”，就在本篇标出交接，跳到对应材料。** 反过来，“前缀不匹配怎么办”仍属于 TITO，应该在本篇讲完。

## 三、我推荐的具体文件夹树

下面是**本次结构定型后的目标树**，只展开与当前讨论有关的目录。新增的是 TITO 原子专题；现有轨迹案例继续用原路径。

```text
00-repo-reading/topics/post-training-infra/
├── README.md
├── current-reading-list.md
├── funnel_config/
│   └── domains.json
└── mechanisms/
    ├── README.md
    │
    ├── tito-token-continuity/
    │   ├── README.md
    │   ├── tito-token-continuity-mechanism.md
    │   └── reports/
    │       ├── slime.md
    │       └── dressage.md
    │
    ├── trajectory-management/
    │   ├── README.md
    │   ├── trajectory-management-mechanism.md
    │   ├── diagrams/
    │   └── reports/
    │       ├── slime.md
    │       └── dressage.md
    │
    ├── transfer-queue/
    │   ├── README.md
    │   ├── transfer-queue-mechanism.md
    │   ├── implementations/
    │   └── reports/
    │
    └── delta-weight-sync/
        ├── README.md
        ├── delta-weight-sync-mechanism.md
        └── reports/
```

**两个地方都有 `reports/slime.md`，它们各自负责不同的问题。** TITO 报告只需要展开 `_render_token_ids → _session_prompt_ids` 的模板编码、候选校验、切口和回退，并链接已有函数卡。Trajectory Management 的 Slime 报告继续说明 `TurnRecord` 如何进入会话、历史如何挂接、什么时候导出 Sample。这样可以共用源码证据，也能避免复制同一张全程图。

## 四、下一批 folder 按阅读进度建立

按已定路线，**#3 TITO 是已读起点，#1 Harness 才是下一个新阅读对象**。结构调整与个人阅读顺序可以分别推进。下一批预计是：

```text
mechanisms/
├── agent-sandbox-harness/          #1
├── automated-eval-and-judge/       #14
├── repro-and-observability-trace/  #13
└── sandbox-orchestration-governance/  #5
```

这四个是**候选创建顺序**。实际进入哪一项，就建立哪一项。尤其是 `#1` 和 `#5`：前者追“模型返回 `call` 后，谁执行工具、结果怎样回来”；后者追“同时启动很多沙箱时，谁限流、谁回收、故障怎样归因”。这两篇可以沿用同一个任务，正文的观察点各自清楚。

**本次结构的验收标准只有一个最直观的动作：从阶段 0 点击 #3，直接进入独立的 TITO 专题；想看这些 token 最后怎样成为训练 Sample，再从 TITO 跳回 Trajectory Management §2.2–2.3。** 现有 `reading_topic` 映射和校验也应按这个关系更新，明确识别原子入口与综合案例。技能可以在这条路径和另一组机制上验证后再提炼。

本轮仅给出判断标准与目标树，未执行命令或修改文件。
````

#### 141 · 用户 · 2026-12-05 23:56:42

````text
但如果按照同一个层级给出的内容是一样的东西，那这里的 Trajectory management 明显和这里的 Token in, Token in, Token out, Token continuity 是不同层级的内容。为什么放在了同样的一个 Mechanism 下面呢？
````

#### 142 · 助手回复 · 2026-12-05 23:56:57

````text
你指出得对。**如果 `mechanisms/` 的每个直接子目录都代表一个可独立阅读的机制，那么当前这篇 Trajectory Management 和 TITO 不应该并列放在里面。** 我上一版把它们画成同级，是为了保留旧路径、减少迁移改动。那是过渡安排；作为最终目录树，确实会让读者误以为两者粒度相同。

关键要看**当前这篇文档实际回答什么**：

- **Trajectory Management 回答一个端到端问题**：一次 Claude CLI 两轮工具交互，怎样经过请求转发、工具执行、历史续接和轨迹记录，最后成为训练 Sample？
- **TITO 回答其中一个局部问题**：给定首轮真实采样的 token 和第二轮新增消息，怎样构造这次使用的 `input_ids`？前缀无法可靠复用时，怎样回退？

所以，我会修正最终方案：**把现有 Trajectory Management 归到 `scenarios/`，把 TITO 归到 `mechanisms/`。** 两者通过链接关联。

```text
post-training-infra/
├── README.md
├── current-reading-list.md
│
├── scenarios/
│   └── trajectory-management/
│       ├── README.md
│       ├── trajectory-management-walkthrough.md
│       ├── diagrams/
│       └── reports/
│           ├── slime.md
│           └── dressage.md
│
└── mechanisms/
    ├── README.md
    ├── tito-token-continuity/
    │   ├── README.md
    │   ├── tito-token-continuity-mechanism.md
    │   └── reports/
    ├── transfer-queue/
    └── delta-weight-sync/
```

这样，两个阅读动作就很清楚：

1. **从 Reading List 点 #3 TITO** → 进入 `mechanisms/tito-token-continuity/`，直接看 tokenizer、聊天模板、真实前缀和新增后缀。
2. **从 Trajectory Management 顺读** → 在 §2.2 遇到“第二轮怎样复用首轮 token”时，链接到 TITO 专题；读完返回案例，继续看 §2.3 的 Sample 导出。

还有一个值得保留的区别：**Trajectory Management 的确可以成为原子机制，但前提是把问题收窄。** 例如将来专门研究“给定会话历史和本轮记录，怎样选定分支并挂接新节点”，这可以形成一个独立机制。你现在认可的这篇文章覆盖了整条任务链，保留为综合案例才符合它原来的价值。

因此，最终判断是：**同一条任务链上的内容靠链接串联；同一目录层级里的内容按相同职责归类。** 这次只修正方案，未移动或修改文件。
````

#### 143 · 用户 · 2026-12-05 23:58:14

````text
一、拆解核心思路：把「端到端场景」与「原子机制」彻底分层                                                               
  
  当前问题的根源，是 mechanisms/ 里同时混了两种粒度的东西：                                                              
                                                                                                                         
  • 端到端综合场景：现有的 trajectory-management/，用同一条 Claude CLI 两轮案例横跨了 #1 Harness、#4 Proxy/Server、#3    
  TITO 和分支树导出；                                                                                                    
  • 原子机制：现有的 transfer-queue/（#8）、delta-weight-sync/（#21）以及清单里其余 19 项。                              
                                                                                                                         
  拆解后，把两者在顶层目录上明确分开：scenarios/ 负责串联全景，mechanisms/ 严格 1:1 对应清单里的原子机制。               
  
    00-repo-reading/topics/post-training-infra/
    ├── README.md                              # 30 项总表 + 九仓覆盖矩阵（唯一总入口）                                  
    ├── current-reading-list.md                # 21 项阅读清单（拆出「专题状态」×「阅读进度」两列）                      
    ├── flow.md                                # 决策日志                                                                
    ├── funnel_config/                         # domains.json（新增 topic_status: scaffolded | published）               
    ├── frameworks/                            # 单仓纵向底稿（不变）                                                    
    ├── snapshots/                             # 不可变抓取、推荐运行、定向检索（不变）                                  
    │
    ├── scenarios/                             # ★【新增层】跨机制端到端母场景（不与单个原子机制 1:1 绑定）              
    │   └── trajectory-management/             #   原样迁出，完整保留两轮泳道、6 张 SVG、Slime/Dressage 报告             
    │                                          #   定位：作为阶段 0–1 的共同案例母本，供 #1/#3/#4/#14 反向引用           
    │                                                                                                                    
    └── mechanisms/                            # ★【纯化层】严格 1:1 对应原子机制（只展开 1 个核心问题）                 
        ├── README.md                          # 机制总对照表（原子机制 → mechanisms/<slug>/；全景案例 → scenarios/）    
        │
        │   ── 阶段 0/1：单次 Agent 实验（5 夹）──                                                                       
        ├── tito-token-continuity/             # #3  新建原子夹（黑盒证据外链 scenarios/trajectory-management，补白盒    
        TITO）                                                                                                           
        ├── agent-sandbox-harness/             # #1  新建原子夹（CLI/工具环境适配、call→执行→4回填；Proxy 折叠黑盒）     
        ├── automated-eval-and-judge/          # #14 新建原子夹（产物输入→Verifier/Judge→答错 vs 评分器异常分离）        
        ├── repro-and-observability-trace/     # #13 新建原子夹（Trace 串链、Replay 复现、模型/工具/评分器版本归因）     
        ├── sandbox-orchestration/             # #5  新建原子夹（沙箱限流、Pod 就绪/超时回收、基建失败丢弃）             
        │
        │   ── 阶段 2：批量并发与故障恢复（8 夹）──                                                                      
        ├── server-mode-rollout/               # #4  新建原子夹（独立推理 HTTP 服务、任务 ID 关联、超时/取消透传）       
        ├── prefix-cache-affinity/             # #2  新建原子夹（会话亲和路由、排队 vs 重算 KV 代价、换实例恢复）        
        ├── adaptive-concurrency/              # #15 新建原子夹（本轮只聚焦自适应并发限流，PD/Dynamo 仅概览）            
        ├── transfer-queue/                    # #8  已有原子夹（保持不动；其 task-leases-and-retry 供 #7 外链引用）     
        ├── fully-async-staleness/             # #6  新建原子夹（策略版本差、在途限流、过旧样本丢弃）                    
        ├── partial-rollout-abort/             # #7  新建原子夹（调度器主动暂停慢任务、状态留存与跨步续跑）              
        ├── inflight-rollout-recovery/         # #17 新建原子夹（worker/Pod 意外退出后的持久化恢复与工具防重）           
        ├── straggler-fault-tolerance/         # #12 新建原子夹（慢任务时间线归因、迁移、重试与节点隔离）                
        │
        │   ── 阶段 3：训练侧交接（5 夹，后 3 夹为余力段）──                                                             
        ├── sequence-packing-varlen/           # #18 新建原子夹（变长打包 attention 边界与工具 loss_mask 对齐）          
        ├── train-infer-mismatch/              # #9  新建原子夹（两端 logprob 偏移归因与 TIS/MIS/TOP 校正）              
        ├── on-policy-distillation/            # #16 新建原子夹（余力段：教师打分时机与逐 token 监督对齐）               
        ├── score-centering-replay/            # #20 新建原子夹（余力段：截断采样支持集记录与得分中心化）                
        ├── moe-routing-replay/                # #19 新建原子夹（余力段：R2 vs R3 来源与打包后专家索引对齐）             
        │
        │   ── 阶段 4：策略发布与对外接口（3 夹）──                                                                      
        ├── lora-online-serving/               # #10 新建原子夹（不可变 LoRA 会话绑定、热切与安全回收）                  
        ├── delta-weight-sync/                 # #21 已有原子夹（保持不动）                                              
        └── tinker-training-api/               # #11 新建原子夹（面向算法团队的训练/采样服务接口与状态暴露）             
  ──────
  二、关键拆解边界：现有 trajectory-management/ 如何与 #1 / #3 / #4 解耦？                                               
  
  不是把旧文撕碎重写，而是「母场景保留全景 + 原子夹各取一面 + 相邻环节折叠黑盒」：                                       
  
    整条链路：  [ #1 Harness/工具 ] ──(HTTP)──► [ #4 Server/Proxy ] ──(token_ids)──► [ #3 TITO 连续轨迹 ] ──► [ #14 Eval 
    ]
  
    1. scenarios/trajectory-management/（保留完整旧文，不重写）                                                          
       └─ 展示 Slime / Dressage 怎么把上面三格串起来跑完两轮（作为共同参照系）                                           
  
    2. mechanisms/agent-sandbox-harness/（#1 原子边界）                                                                  
       ├─ 展开：谁拉起 CLI/工具环境、收到 call 后谁执行、结果 4 怎么回到下一轮、沙箱由谁释放                             
       ├─ 黑盒折叠：[模型请求代理与 token 编码 → 见 #4 / #3]                                                             
       └─ 补充母场景没有的仓：Harbor / verl / SkyRL 工具环境接入                                                         
  
    3. mechanisms/server-mode-rollout/（#4 原子边界）                                                                    
       ├─ 展开：独立推理 HTTP/OpenAI 协议、request/session ID 绑定、超时与取消如何透传远端                               
       ├─ 黑盒折叠：[外部工具执行 → 见 #1]  [token 前缀拼接 → 见 #3]                                                     
       └─ 补充母场景没有的仓：SGLang Router / vLLM Server / AReaL                                                        
  
    4. mechanisms/tito-token-continuity/（#3 原子边界）                                                                  
       ├─ 展开：为什么不能二次分词、真实 token 复用 + 增量编后缀、摘要/漂移断链、loss_mask 对齐                          
       ├─ 黑盒路线：直接外链 scenarios/trajectory-management/#match-second-request（不重复写）                           
       └─ 重点补齐母场景缺口：白盒原生 TITO（verl / SkyRL / Miles / Prime-RL）                                           
  
  同理，现有另一处轻微跨界——00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/implementations/task-lea
  ses-and-retry.md 留在 #8 transfer-queue/（从「队列租约与归还」视角），#7 partial-rollout-abort/                        
  只聚焦「调度器主动暂停与前缀续跑」，需要队列归还细节时反向引用它即可。                                                 
  ──────
  三、每个原子 Folder 内部的「两阶段生长模板」（对齐你的监督边界）                                                       
  
    mechanisms/<atomic-slug>/
    │
    ├── 【阶段 A · 建夹脚手架（清单标：专题状态 = 已建立 ｜ 进度 = ☐ 未读）】                                            
    │   ├── README.md                  # 1. 一行全景定位条（标出上游黑盒 → [▶ 本机制] → 下游黑盒）                       
    │   │                              # 2. 边界声明：输入 / 输出 / 本夹不展开的相邻机制（附外链）                       
    │   │                              # 3. 本轮唯一核心追问 + 停止条件                                                  
    │   │                              # 4. 显式标注：主图 (<slug>-mechanism.md) 与 implementations/ 待本人监督          
    │   └── reports/                   # （可选）先放固定 commit 的单仓源码入口，只定位、不越权定结论                    
    │       └── <framework>.md
    │
    └── 【阶段 B · 你亲自监督定稿（清单标：专题状态 = 已成稿 ｜ 读完确认后勾 ☑ 已读）】                                  
        ├── <slug>-mechanism.md        # 严格 2–4 列泳道主图，只放大本机制一格，上下游全画黑盒方块                       
        └── implementations/           # 按实现维度横比子页（如 tito 下的白盒原生 vs 黑盒 Proxy）                        
            └── <sub-axis>.md
  ──────
  四、如果后续决定落地，需要同步联动的 4 处现有文件（影响面清点）                                                        
  
  1. 搬迁 trajectory-management/ 的引用同步（仅 3 处外部 + 夹内 2 行回跳）                                               
      • content/projects/source-reading/post-training-infra/trajectory-management/index.md:8 的 readingSource 改为       
      scenarios/trajectory-management/README.md；                                                                        
      • 00-repo-reading/README.md:49 更新链接；                                                                          
      • scenarios/trajectory-management/ 与 mechanisms/trajectory-management/ 目录深度同为 2 层，内部指向 ../../../..    
      /repositories/... 的所有源码笔记相对路径完全不用动，只需更新 README.md 里回跳 mechanisms/README.md 和 transfer-    
      queue 的 2 条链接。                                                                                                
  2. **00-repo-reading/topics/post-training-infra/funnel_config/domains.json**
      • 给已建原子夹的 concept 注册 reading_topic 与 topic_status（"scaffolded" 或 "published"）；                       
      • 将 tito_token_continuity 的 reading_topic 改指向 mechanisms/tito-token-continuity/README.md。                    
  3. **tests/test_post_training_reading_list.py:94-156**
      • 识别 topic_status: "scaffolded"（已建立）只校验 <slug>/README.md 存在且索引一致，不要求存在空壳 <slug>-mechanism.
      md；"published"（已成稿）保持现有强校验。                                                                          
  4. **00-repo-reading/topics/post-training-infra/current-reading-list.md**
      • 在表头增加「专题状态」列（未建 / 已建立 / 已成稿），与「进度」（☐ / ☑ 已读）彻底解耦。                           
  
  ──────
  五、落地节奏建议（避免一次制造十几个空目录）                                                                           
  
  结构按上面蓝图一次定死，但建夹动作建议分批推进：                                                                       
  
  • 第 1 批（立即可落地）：先迁出 scenarios/trajectory-management/ + 建完 阶段 1 的 5 个原子夹脚手架（tito-token-        
  continuity、agent-sandbox-harness、automated-eval-and-judge、repro-and-observability-trace、sandbox-                   
  orchestration），并同步改好测试与清单的 已建立 状态；                                                                  
  • 第 2–4 批：每当你推进到下一阶段开头，再批量立下一阶段的原子夹脚手架。                                                
  
  你看这套拆解蓝图（尤其是 scenarios/ 独立分层 + mechanisms/ 纯原子化 + 阶段 1                                           
  先行落地）是否贴合你想要的架构？确认方向或有哪一处想调，告诉我后再动文件。    
请看一下这里给出的方案，你是否理解并且接受？批判性地看，这样子的方案有哪些缺点？你会如何改进？
````

#### 144 · 助手回复 · 2026-12-05 23:58:49

````text
**我理解，也接受它的核心架构：`scenarios/` 放跨机制的完整案例，`mechanisms/` 放可以独立阅读的机制，`current-reading-list.md` 决定你先读什么。** 这比把 Trajectory Management 和 TITO 放在同一级更符合你的阅读方式。

我会调整蓝图里的三个决定：**不一次建五个脚手架，不在阅读清单里手工维护第二份专题状态，也不把案例中的机制画成一条固定调用链。**

### 批判性地看，主要有五个问题

| 蓝图中的做法 | 可能出现的问题 | 我建议的改法 |
|---|---|---|
| `mechanisms/` 严格 1:1 对应当前清单的 21 项 | **21 项是这份岗位的阅读选择，30 项总表才是机制目录的身份来源。** 如果以后把某项移出个人清单，已有专题仍然有价值；以后补读另外 9 项，也应有位置可放。 | 采用“**一个原子 folder 对应一个稳定机制 ID**”。清单决定优先级，实际材料决定什么时候建夹。目录可以只是总表的一个子集。 |
| 把 `Harness → Server/Proxy → TITO → Eval` 作为各篇顶部的定位条 | 这串箭头容易被读成真实执行顺序。Slime 在发给 SGLang **之前**就要构造本轮 `input_ids`；生成结果回来以后，又要保存实际采样 IDs 供下一轮复用。评估器也可能直接消费任务产物。 | 定位条只写**本篇的数据交接**。TITO 写“上轮真实 IDs + 本轮消息 → 前缀校验与续接 → 本轮 `input_ids`”。完整的多轮执行顺序留给场景泳道图。[已有两轮案例](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.md:245) |
| 把 TITO 预先分成“verl/SkyRL 白盒直接拼接、Slime/Dressage 黑盒重建”，并纳入切段和 loss mask | **Agent 对框架的可见性**与**token 的构造方式**是两条轴。黑箱 CLI 后面的 Proxy 仍可保存真实采样 IDs。若把完整分支树、样本导出、mask 和奖励归属也写进来，新的 TITO 专题会再次膨胀。 | TITO 的停止条件定为：**本轮最终采用了哪份 `input_ids`，或者为什么回退到普通编码。** `logprob` 说明保真的动机，`loss_mask` 用一行链接交回场景正文。新框架按固定版本查实际调用后，再给实现命名。 |
| 第一批同时建 #1、#3、#5、#13、#14，并规定每篇必须有 2–4 列泳道 | 有 README 但没有具体实现时，点击多个入口都会看到“待补”。而且不同机制适合不同的图：TITO 适合前缀拼接图，Verifier 适合输入输出与失败分支，Straggler 更适合事件时间线。 | **保留分阶段成稿，按一个阅读单元开夹。** 脚手架至少要让人看到核心问题、一个固定版本入口和停止位置。图随问题选。下一项是 #1，就把 #1 做到能读，再开 #14。 |
| 在 `domains.json` 和阅读清单里分别维护「已建立 / 已成稿」 | 这会重新引入你之前一直在消除的问题：**同一事实要改两遍**。而 #3 已经读过旧案例，即使独立 TITO 专文尚未定稿，个人进度仍然可以是“已读”。 | **专题状态只维护一次，个人进度只在阅读清单维护。** 如果“已成稿”需要你确认，就在机制登记处记录该状态；清单若要展示它，应引用或生成。现阶段也可以先只展示“专题导航 / 正文”两个可用入口，避免马上增加状态列。 |

### 这份蓝图还有一个容易低估的迁移风险

“只有三处外部引用要改”目前只能作为估计。现有关系至少涉及**总表的 `reading_topic`、机制对照页的精读列、Reading List 的 #3、相关专题的交叉链接、目录校验，以及 Hugo 的 `readingSource`**。还有一个更实际的约束：当前测试要求每个已登记的独立专题都出现在机制对照页里。因此，一次登记五个脚手架，还会连带要求对照页出现相应条目。仅放宽“正文可暂缺”的检查，解决不了整个问题。[现有目录与专题一致性检查](/home/fredkeira/projects/dextermayhewjd.github.io/tests/test_post_training_reading_list.py)

### 我推荐的实际落地顺序

1. **先把两种身份定清。** `trajectory-management/` 的最终位置是 `scenarios/trajectory-management/`，职责是保留 Slime/Dressage 两轮全景。`tito_token_continuity` 的独立入口是 `mechanisms/tito-token-continuity/`。保留现有场景正文和六张图。
2. **第一次只打通一条导航链。** 验收动作就是你实际做的那一次点击：**阶段 0 → Reading List #3 → TITO 专文 → Slime/Dressage 两张局部图 → 返回场景 §2.2**。专题未定稿时保留草稿状态，#3 原有的个人已读记录照常保留。
3. **场景目录做一次完整迁移。** 先核清引用，再一起移动目录、调整回跳和校验。你此前要求只处理本地 Markdown，因此涉及 `readingSource` 的变更需要单独确认；在此之前，可以先准备 TITO 原子入口和本地阅读材料。
4. **学习仍从 #1 继续。** 用 #1 验证同一套方法能否回答另一个独立问题：“模型产生 `call` 后，谁执行工具，结果如何回到任务？”然后按已定顺序进入 **#14 评估 → #13 Trace → #5 沙箱治理**。结构迁移不要求你重读已暂停的 TITO 图稿。

**我的最终建议是接受“场景与机制分层”，把“21 个目录规划”当作路线图，把“一个可读专题”当作实际建设单位。** 第一次验收看 #3 的点击是否准确，第二次验收看 #1 能否独立讲清工具执行而不重复 token 拼接。如果这两次都成立，这套方法才值得固定成仓库级技能。

本轮仅给出判断，未执行命令或修改文件。
````

#### 145 · 用户 · 2026-12-06 00:04:06

````text
那么，请给出当前几句：你判断下来，结合 Gemini 之后，这里的文件数据题应该长什么样子？打印在 Terminal 当中。
````

#### 146 · 助手回复 · 2026-12-06 00:04:14

````text
我建议最终分成两层：**`scenarios/` 放完整任务，`mechanisms/` 放原子机制。** Trajectory Management 保留 Slime 和 Dressage 的两轮全景；TITO 单独回答“第二轮怎样复用真实 token、拼接新增后缀、处理回退”。

下面是建议的**目标文件树**。`#1` Harness 是下一项准备建设的专题，其余机制按阅读进度建夹。

```text
00-repo-reading/topics/post-training-infra/
├── README.md
├── current-reading-list.md
├── flow.md
├── funnel_config/
│   └── domains.json
├── frameworks/
├── snapshots/
│
├── scenarios/
│   └── trajectory-management/
│       ├── README.md
│       ├── trajectory-management-walkthrough.md
│       ├── diagrams/
│       └── reports/
│           ├── slime.md
│           └── dressage.md
│
└── mechanisms/
    ├── README.md
    ├── tito-token-continuity/
    │   ├── README.md
    │   ├── tito-token-continuity-mechanism.md
    │   └── reports/
    │       ├── slime.md
    │       └── dressage.md
    ├── agent-sandbox-harness/
    │   └── README.md
    ├── transfer-queue/
    │   ├── README.md
    │   ├── transfer-queue-mechanism.md
    │   ├── implementations/
    │   └── reports/
    └── delta-weight-sync/
        ├── README.md
        ├── delta-weight-sync-mechanism.md
        └── reports/
```

**用一次点击验收这棵树**：从 Reading List 点 **#3 TITO**，直接进入 `mechanisms/tito-token-continuity/`；想看这段 token 续接在整个 Agent 任务中的位置，再跳到 `scenarios/trajectory-management/` 的 §2.2。点 **#1 Harness**，则沿工具调用 `call → 执行 → 结果 4` 阅读。

总表的稳定机制 ID 决定目录归属，Reading List 的固定编号决定阅读顺序。上面仅是 Terminal 预览，尚未移动或创建文件。
````

#### 147 · 用户 · 2026-12-06 00:05:29

````text
00-repo-reading/topics/post-training-infra/
    │
    ├── README.md                                  # 唯一总导航（30 项稳定机制总表 + 9 仓覆盖矩阵，机制身份来源）        
    ├── current-reading-list.md                    # 岗位阅读视图（只管 21 项顺序、阅读深度与个人 ☐/☑                    
    进度，不重复存专题状态）                                                                                             
    ├── flow.md                                    # 架构与阅读决策日志                                                  
    │
    ├── funnel_config/                             # 配置与唯一专题登记处（SSOT）                                        
    │   ├── domains.json                           # 30 项稳定机制 ID；已建专题在此登记 reading_topic +                  
    topic_status(draft|published)
    │   ├── noise_rules.json
    │   ├── ranking_policy.json
    │   └── repos.json
    │
    ├── frameworks/                                # 纵向长期底稿（1 框架 × 长期画像与核心 PR 深读）                     
    │   └── README.md
    │
    ├── snapshots/                                 # 不可变数据底座（抓取周期 / 推荐版本 / 定向检索）                    
    │   ├── README.md
    │   └── 2026-12-04/
    │       ├── crawl_summary.md
    │       ├── repos_manifest.json
    │       ├── runs/
    │       └── searches/
    │
    ├── scenarios/                                 # ★ 跨机制「端到端母场景」（保留完整多轮泳道，不强绑单个原子机制）    
    │   ├── README.md                              # 场景索引：标明每个场景串起了哪几个原子机制                          
    │   └── trajectory-management/                 # （固化时从 mechanisms/ 原样迁入，正文与 6 张 SVG 零重写）           
    │       ├── README.md
    │       ├── trajectory-management-mechanism.md # Slime vs Dressage 两轮全景泳道                                      
    │       ├── diagrams/                          # 6 张 SVG 与原图稿                                                   
    │       └── reports/                           # slime.md, dressage.md
    │
    └── mechanisms/                                # ★ 严格原子机制层（只按 30 项稳定 ID 按需生长，1 个可读单元开 1 夹） 
        ├── README.md                              # 机制对照总表（链接原子专题；全景案例反链 scenarios/）               
        │
        ├── transfer-queue/                        # [published · 已有] #8 独立异步缓冲队列（四层完整范本）              
        │   ├── README.md                          # 专题导航（本篇数据交接 + 停止条件 + 入口表）                        
        │   ├── transfer-queue-mechanism.md        # 机制正文（图随问题选，不限泳道）                                    
        │   ├── implementations/                   # 按子问题横比实现（反压 / 分片 / 租约等）                            
        │   └── reports/                           # 按仓固定 commit 证据（一仓一档）                                    
        │
        ├── delta-weight-sync/                     # [published · 已有] #21 增量/差分权重同步                            
        │   ├── README.md
        │   ├── delta-weight-sync-mechanism.md
        │   └── reports/
        │
        ├── tito-token-continuity/                 # [draft → published · 验证夹 1] #3 原子 TITO                         
        │   ├── README.md                          # [建夹即有] 数据交接(上轮                                            
        IDs+本轮消息→input_ids)、停止条件、固定版本入口、链回 scenarios/ §2.2                                            
        │   ├── tito-token-continuity-mechanism.md # [待你监督定稿] 前缀拼接与回退判定图（不再塞入分支树与 loss_mask）   
        │   ├── implementations/                   # [按需/待监督] 核完新仓固定版本源码后再命名，不预设标签              
        │   └── reports/                           # [按需补仓] 固定 commit 入口（先接 Slime/Dressage，后续按需补        
        verl/skyrl）                                                                                                     
        │
        ├── agent-sandbox-harness/                 # [draft → published · 验证夹 2] #1 外部 Agent Harness（下一读单元）  
        │   ├── README.md                          # [建夹即有]                                                          
        数据交接(call→工具执行→结果4回填)、停止条件、至少1个固定版本入口                                                 
        │   ├── agent-sandbox-harness-mechanism.md # [待你监督定稿] 角色边界与工具调用流图（不展开 token 拼接）          
        │   ├── implementations/                   # [按需/待监督] 查完源码后再拆实现对照                                
        │   └── reports/                           # [按需补仓] Slime / Dressage / Harbor 等固定 commit 定位             
        │
        └── <后续稳定机制 slug>/                   # 按阅读顺序逐个按需开夹（#14 → #13 → #5 → #4 → ...，绝不预建空壳）   
  ──────
  这棵文件树背后的 4 条极简铁律                                                                                          
  
  1. 三层职责零重叠：scenarios/ 讲端到端全景、mechanisms/ 讲单个原子机制、current-reading-list.md 只管岗位排序和个人 ☐ / 
  ☑。                                                                                                                    
  2. 单个原子夹极简固定形态：                                                                                            
      • draft 态（已建立、主图待监督）：至少包含 README.md（写清数据交接 + 停止条件 + ≥1 个固定版本源码入口）与可选的    
      reports/<fw>.md，保证点进去绝不是空壳；                                                                            
      • published 态（你亲自监督定稿）：补齐 <slug>-mechanism.md（图随问题选）与按需的 implementations/。                
  3. 单一状态源：专题是 draft 还是 published 只在 00-repo-reading/topics/post-training-infra/funnel_config/domains.json  
  登记一次，不在阅读清单里手工双写。                                                                                     
  4. 先试跑、后固化：现在先保持磁盘原样，直接从 #1 外部 Agent Harness 试跑验证这套边界是否真好用；跑通 1–2               
  个单元确认顺手后，再一次性按这棵树落盘固化。                                               
看一下这里的一个机制，和你的机制是否有什么不同？如果没有什么不同的话，是否已经可以开始执行？如果有什么不同的话，先在这里和我说清楚。
````

#### 148 · 助手回复 · 2026-12-06 00:05:45

````text
**架构上已经一致，可以开始试跑 #1 外部 Agent Harness。** 我接受你这棵树：`scenarios/` 保存完整任务，`mechanisms/` 按稳定机制 ID 建立原子专题，`current-reading-list.md` 管阅读顺序、深度和个人进度。

和我上一版相比，有三处具体差别，其中最重要的是**先做什么**。

| 差别 | 我上一版 | 你这版 | 我的判断 |
|---|---|---|---|
| **落地时机** | 先打通 #3 TITO 的独立入口，再读 #1 | 保持磁盘原样，先用 #1 验证边界，跑通后再迁移 | **采用你这版。** 你已决定暂缓 TITO 图稿，当前真正想弄清的是工具在哪里执行。先读这段源码，最容易检验“原子专题”是否真的让阅读更清楚。 |
| **综合案例的命名** | 建议迁移时将正文改名为 `trajectory-management-walkthrough.md` | 增加 `scenarios/README.md`，迁移时保留原正文文件名 | **采用你这版。** `scenarios/` 和场景索引已经说明它的职责，保留文件名能减少链接迁移。场景索引只需写清“这个案例在哪一节用到了哪个机制”。 |
| **专题状态** | 曾建议先根据可用材料判断，必要时再登记状态 | 明确在 `domains.json` 登记 `draft / published` | **接受，约定好两种状态的含义即可。** `draft` 表示已有可读的问题、停止位置和固定版本入口；`published` 表示你确认了本地专题正文。它与 Hugo 发布、个人是否读过各自独立。 |

我只会把“**三层职责零重叠**”改成“**同一个问题只有一处负责完整解释**”。同一份 `call → 4` 案例可以出现在两层里，否则读者反而接不上：

- 在 **scenario** 中，这一箭头说明工具结果怎样进入第二轮模型请求。
- 在 **#1 Harness** 中，放大这条箭头，查清谁发起执行、谁持有环境、谁拿回 `4`。
- 在 **#3 TITO** 中，把 `4` 当成已经取得的观察，只追它和上一轮真实 token 怎样构成本轮 `input_ids`。

**因此，“开始执行”现在具体指一次只读试跑。** 我建议沿已经读过的 Slime 固定版本 `18868a79`，从 Claude CLI 拿到模型的 `call` 开始，到工具结果回到下一轮请求为止。最终在 Terminal 给出一张局部图，标明**调用者、进程或沙箱边界、传递的数据、源码位置**。如果 Slime 源码只能证明“启动了外部 CLI”，工具执行发生在 CLI 内部，就把这个外部边界明确标出来，不把它猜成 Adapter 或沙箱的职责。

这次试跑的验收问题很简单：**读完 #1，你能否指出“谁执行 `call`、谁收到 `4`”，同时不用重新读 tokenizer、前缀树和 `loss_mask`？** 能做到，就说明这套拆分值得固化。当前无需再调整树，也无需先建空目录。本轮未执行命令或修改文件。
````

#### 149 · 用户 · 2026-12-06 00:08:46

````text
好的，那么是否可以在这里开始迁移部分了呢？
以及给出你打算实践的一个具体方案
````

#### 150 · 助手回复 · 2026-12-06 00:09:11

````text
**可以开始部分迁移。我建议分两批：第一批先让 `#1 外部 Agent Harness` 成为可独立进入的阅读单元；第二批把 Trajectory Management 的物理迁移和 `#3 TITO` 的入口切换放在一起完成。**

这样安排有一个实际原因：现在 `tito_token_continuity` 仍登记到 `mechanisms/trajectory-management/`，现有校验也把该目录识别为机制专题。**单独先搬目录，会让 #3 暂时失去入口；单独先改 #3 的登记，旧目录又会成为未登记的机制目录。** 两项同批处理更干净。

## 第一批：先打通 #1，作为第一次实际试跑

| 顺序 | 操作 | 交付与验收 |
|---|---|---|
| **1. 核对源码边界** | 沿 Slime 固定版本 `18868a79`，只追“谁启动 CLI → 模型回复 `call` 给谁 → 工具结果 `4` 从哪里回到任务”。 | 先在 Terminal 给你一张局部图。每条箭头标出调用者、数据和源码位置；进入外部 CLI 后，本地框架源码无法证明的动作明确留白。 |
| **2. 建立 #1 草稿入口** | 你确认图里的边界后，创建 `mechanisms/agent-sandbox-harness/README.md`。 | README 写清本轮问题、输入、输出、停止位置和至少一个固定版本源码入口。读者点进去就能开始读。 |
| **3. 登记并接通导航** | 在 `domains.json` 为 `agent_sandbox_harness` 登记 `reading_topic` 和 `topic_status: draft`；同步总表 D01 第 1 项、机制对照页第 1 项、Reading List 的 #1 阅读入口。 | 从阶段 1 的 **#1** 能进入 Harness 草稿，个人进度仍为 **☐**。专题状态只登记一次。 |
| **4. 调整并运行校验** | 让现有测试区分 `draft` 和 `published`。 | `draft` 要有可达的 README；`published` 还要有对应机制正文。其余总表位置、覆盖、阅读编号与链接检查继续生效。 |

**第一批实际新增的专题文件只有一个：**

```text
mechanisms/
└── agent-sandbox-harness/
    └── README.md
```

这一步尤其值得先做，因为我们目前已有的 Trajectory Management 材料能证明 **Adapter 如何收到模型请求、工具结果如何出现在下一轮消息里**；“哪个执行器在哪个沙箱里真正跑了工具”还要沿具体版本核对。第一次试跑正好检验这套目录能否容纳一个**边界明确、证据尚待补全**的机制。

## 第二批：物理迁移综合案例，同时切出 #3 TITO

第一批读通后，我会先打印全部待迁路径和引用，再执行以下操作：

1. **迁移案例目录**：将 `mechanisms/trajectory-management/` 移到 `scenarios/trajectory-management/`，新增 `scenarios/README.md` 作为场景索引。正文、六张 SVG、原图稿和两仓报告整体保留，只修正因移动而改变的链接。
2. **建立 TITO 原子入口**：创建 `mechanisms/tito-token-continuity/README.md`。本篇从“首轮已有真实 IDs，第二轮收到新消息”开始，到“得到本轮 `input_ids` 或回退到完整编码”结束。Slime、Dressage 的已有证据按固定版本引用，完整两轮案例回链到场景 §2.2。
3. **同批切换 #3 的登记和链接**：将 `tito_token_continuity.reading_topic` 改到新原子目录。验收时从阶段 0 点击 **#3**，应先看到 TITO；再点击“返回两轮案例”，才进入 Trajectory Management。**#3 的已读标记保留。**
4. **单独处理网页引用**：旧目录还有 Hugo `readingSource` 使用者。你此前要求只处理本地 Markdown，所以我会在物理搬迁前把这个具体引用和影响列出来，由你确认兼容方式。第一批不依赖这个决定。

**现在最合适的起步动作是第一批第 1 步：只读核对 #1 的源码，把图打印在 Terminal。你确认这张图确实把 Harness 与 TITO 的职责分清后，再落盘第一个草稿目录。** 本轮仅给出迁移方案，尚未执行命令或修改文件。
````

#### 151 · 用户 · 2026-12-06 00:09:55

````text
好的，那么请给出这里的这个文件夹具体长什么样子吧。
````

#### 152 · 助手回复 · 2026-12-06 00:10:08

````text
按刚才的两批迁移方案，**第一批只新建 `agent-sandbox-harness/`；第二批才迁出 Trajectory Management，并建立独立的 TITO 目录。** 下面都是目标树，尚未落盘。

### 第一批完成后

```text
post-training-infra/
├── README.md
├── current-reading-list.md
├── funnel_config/
│   └── domains.json
└── mechanisms/
    ├── README.md
    ├── agent-sandbox-harness/          ← 新建，#1
    │   └── README.md
    ├── trajectory-management/          ← 本批保留原路径
    ├── transfer-queue/
    └── delta-weight-sync/
```

**#1 的草稿 README** 只需要写清四件事：谁启动外部 CLI，模型返回 `call` 后由谁执行工具，结果 `4` 怎样回到任务，以及哪些交接能在固定版本源码里定位。此时点进目录就有内容可读，下一轮的 token 拼接留给 #3。

### 第二批完成后的完整层级

```text
00-repo-reading/topics/post-training-infra/
├── README.md
├── current-reading-list.md
├── flow.md
├── funnel_config/
│   ├── domains.json
│   ├── noise_rules.json
│   ├── ranking_policy.json
│   └── repos.json
├── frameworks/
│   └── README.md
├── snapshots/
│   └── ...
│
├── scenarios/
│   ├── README.md
│   └── trajectory-management/
│       ├── README.md
│       ├── trajectory-management-mechanism.md
│       ├── diagrams/
│       │   └── ...                     ← 六张 SVG 与原图稿
│       └── reports/
│           ├── slime.md
│           └── dressage.md
│
└── mechanisms/
    ├── README.md
    ├── agent-sandbox-harness/           ← #1 · 工具在哪里执行，结果怎样回来
    │   └── README.md
    ├── tito-token-continuity/           ← #3 · 第二轮的 input_ids 怎样构造
    │   └── README.md
    ├── transfer-queue/                  ← #8
    │   ├── README.md
    │   ├── transfer-queue-mechanism.md
    │   ├── implementations/
    │   └── reports/
    └── delta-weight-sync/               ← #21
        ├── README.md
        ├── delta-weight-sync-mechanism.md
        └── reports/
```

`agent-sandbox-harness/` 和 `tito-token-continuity/` 先以 `README.md` 建立 **draft** 入口。你确认正文后，再分别加入 `agent-sandbox-harness-mechanism.md` 和 `tito-token-continuity-mechanism.md`；有具体的单仓实现需要展开时，再建 `reports/`。

最后用三个点击检查层级是否清楚：

- **点 #1** → `mechanisms/agent-sandbox-harness/` → 看 `call → 工具执行 → 结果 4`。
- **点 #3** → `mechanisms/tito-token-continuity/` → 看 `历史 IDs + 新消息 → 本轮 input_ids`。
- **点“完整两轮案例”** → `scenarios/trajectory-management/` → 跟同一个任务从首次请求走到训练 `Sample`。
````

#### 153 · 用户 · 2026-12-06 00:16:29

````text
• 第一批零历史扰动、零 Hugo 改动：不动 mechanisms/trajectory-management/，直接拿真正要读的新单元 #1 agent-sandbox-     
  harness/ 验证原子读法（只需让测试识别 topic_status: "draft" 允许暂缺 *-mechanism.md）。                                
  • 第二批一次性原子切换，没有悬空中间态：把 trajectory-management/ 迁去 scenarios/ 与新建 mechanisms/tito-token-        
  continuity/ 同步完成，永远保持 mechanisms/ 目录与 domains.json 登记项严格 1:1                                          
  对齐，同时彻底用你列的那三个点击路径完成验收。                                                                         
  ──────
  最终对齐的 mechanisms/ 文件树与每层数据体结构                                                                          
  
  下面给出第二批完成后的共识目录树，以及单个原子夹从 draft（已建入口、待监督）→ published（监督定稿） 的完整文件职责：   
  
    00-repo-reading/topics/post-training-infra/mechanisms/
    │
    ├── README.md                                  # 机制对照总表（只登记独立原子机制入口；完整两轮案例反链              
    ../scenarios/trajectory-management/）                                                                                
    │
    ├── agent-sandbox-harness/                     # [#1 · draft 态示例] 刚建夹：只有一个可读 README.md，零空目录        
    │   └── README.md
    │
    ├── tito-token-continuity/                     # [#3 · draft 态示例] 刚建夹：只有一个可读 README.md，回链 scenarios/ 
    §2.2
    │   └── README.md
    │
    ├── transfer-queue/                            # [#8 · published 态完整范本]                                         
    │   ├── README.md                              # 1. 入口导航 + 本机制数据交接 + 停止条件 + 逐仓索引                  
    │   ├── transfer-queue-mechanism.md            # 2. 机制主文与主图（图随问题选，经你监督后落盘）                     
    │   ├── implementations/                       # 3. [按需] 子维度横向对照（有明确多路线差异时才建）                  
    │   │   ├── completed-group-buffering.md
    │   │   ├── partitioned-sample-storage.md
    │   │   ├── training-shard-transfer.md
    │   │   └── task-leases-and-retry.md
    │   └── reports/                               # 4. [按需] 单仓固定 commit 证据（有单仓实现需展开时才建）            
    │       └── <framework>.md
    │
    ├── delta-weight-sync/                         # [#21 · published 态精简范本：无 implementations/ 同样合法]          
    │   ├── README.md
    │   ├── delta-weight-sync-mechanism.md
    │   └── reports/
    │       └── <framework>.md
    │
    └── <后续稳定机制 slug>/                       # 后续按阅读顺序逐个按需开夹（#14 → #13 → #5 → ...），默认从 draft    
    态单文件起步                                                                                                         
  ──────
  单个原子夹内部「文件数据体」契约（每个文件只放什么）                                                                   
  
   文件 / 子目录        │           出现阶段           │ 必须包含的数据内容                 │ 明确不放的内容
  ──────────────────────┼──────────────────────────────┼────────────────────────────────────┼────────────────────────────
   README.md            │          draft 即有          │ 1. 本篇数据交接（1 句，如 #1：call │ 不放未核实的源码结论；不放
                        │                              │ → 工具执行 → 结果 4 回填；#3：历史 │ 空壳占位子目录链接
                        │                              │ IDs + 新消息 → 本轮 input_ids）2.  │
                        │                              │ 核心问题与停止条件（读到什么程度停 │
                        │                              │ ，哪些相邻机制外链出去）3.         │
                        │                              │ 固定版本源码入口（至少 1           │
                        │                              │ 个可点击的 commit +                │
                        │                              │ 文件行号定位）4.                   │
                        │                              │ 当前边界声明（draft                │
                        │                              │ 时标明主图与实现待监督；若关联母场 │
                        │                              │ 景，附直链）                       │
   <slug>-mechanism.md  │ published 才有（你监督定稿） │ 围绕本原子问题的主图（前缀拼接图 / │ 不重画相邻原子机制内部（上
                        │                              │ 输入输出与失败分支图 / 事件时间线  │ 游/下游折叠成黑盒并外链）
                        │                              │ / 泳道，按问题选）+                │
                        │                              │ 关键交接与失败边界对照             │
   implementations/*.md │ published 按需（你监督定稿） │ 仅当同一原子机制在不同框架有结构性 │ 不预先按臆测标签拆空文件
                        │                              │ 路线分叉时建立；每篇只钉 1         │
                        │                              │ 个具体子问题横比关键调用           │
   reports/<fw>.md      │           按需建立           │ 一仓一档：固定 commit              │ 不堆砌概念综述，只存可核验
                        │                              │ SHA、数据结构/函数入口、源码行号与 │ 的单仓事实
                        │                              │ 测试用例锚点                       │
  ──────
  配套的唯一状态登记数据体（funnel_config/domains.json）                                                                 
  
  专题是 draft 还是 published 只在 00-repo-reading/topics/post-training-infra/funnel_config/domains.json                 
  维护这一份，00-repo-reading/topics/post-training-infra/current-reading-list.md 只管个人进度（☐ / ☑ 已读）：            
  
    "agent_sandbox_harness": {
      "reading_topic": "mechanisms/agent-sandbox-harness/README.md",
      "topic_status": "draft",
      "domain": "01-rollout-and-trajectory",
      "label": "外部 Agent Harness / 沙箱 / 工具环境",                                                                   
      "patterns": ["..."]
    }
  
  • topic_status: "draft"：校验只要求 <slug>/README.md 存在且与总表/对照页一致；                                         
  • topic_status: "published"（默认省略即为 published）：校验要求同时存在 <slug>/<slug>-mechanism.md 并已挂入对照页。    
  
  这套架构、两批顺序和文件数据体已经完全对齐、最小且闭环。等你确认，我们可以随时直接启动 第一批（先核查 #1 agent-sandbox-
  harness 的固定版本源码，写它的 draft 版 README.md）。 
好的，能不能开始这里的迁移部分吧
    ================================================================================
    00-repo-reading/topics/post-training-infra/ · 最终共识文件树与数据形态                                               
    ================================================================================
  
    00-repo-reading/topics/post-training-infra/
    │
    ├── README.md                                # 30 项机制总表 + 9 仓覆盖矩阵（机制身份唯一来源）                      
    ├── current-reading-list.md                  # 21 项岗位阅读视图（先后顺序 + 阅读深度 + 个人 ☐/☑ 进度）              
    ├── flow.md                                  # 架构与阅读决策日志                                                    
    │
    ├── funnel_config/
    │   ├── domains.json                         # 30 项稳定 ID + 唯一专题登记（reading_topic + topic_status:            
    draft|published）                                                                                                    
    │   ├── noise_rules.json
    │   ├── ranking_policy.json
    │   └── repos.json
    │
    ├── frameworks/                              # 纵向长期底稿（1 框架 × 长期画像）                                     
    │   └── README.md
    │
    ├── snapshots/                               # 不可变抓取周期层（抓取底座 / 推荐运行 / 定向检索）                    
    │   ├── README.md
    │   └── 2026-12-04/
    │       ├── crawl_summary.md
    │       ├── repos_manifest.json
    │       ├── runs/
    │       └── searches/
    │
    ├── scenarios/                               # 【跨机制端到端母场景】保留完整多轮全景，不强绑单一原子机制            
    │   ├── README.md                            # 场景索引（写明串联了哪些原子机制）                                    
    │   └── trajectory-management/               # 第二批从 mechanisms/ 原样迁入（零重写）                               
    │       ├── README.md
    │       ├── trajectory-management-mechanism.md
    │       ├── diagrams/                        # 6 张 SVG 与原图稿                                                     
    │       └── reports/
    │           ├── slime.md
    │           └── dressage.md
    │
    └── mechanisms/                              # 【原子机制层】严格按 30 项稳定 ID 按需生长（1 个可读单元开 1 夹）     
        ├── README.md                            # 机制对照总表（挂原子机制入口；完整两轮案例反链 ../scenarios/）        
        │
        ├── agent-sandbox-harness/               # #1 [第一批新建 · draft 态]                                            
        │   └── README.md                        #   刚立项仅此 1 文件（零空目录）                                       
        │   # ── 经你亲自监督定稿升 published 后再按需长出 ──                                                            
        │   # ├── agent-sandbox-harness-mechanism.md   (主图随问题选)                                                    
        │   # ├── implementations/                     (有明确路线分叉时再建)                                            
        │   # └── reports/                             (需展开单仓源码时再建)                                            
        │
        ├── tito-token-continuity/               # #3 [第二批新建 · draft 态]                                            
        │   └── README.md                        #   只讲「历史 IDs + 新消息 → 本轮 input_ids」；loss_mask 链回          
        scenarios/ §2.2
        │   # ── 经你监督定稿后再长出 tito-token-continuity-mechanism.md / reports/ ──                                   
        │
        ├── transfer-queue/                      # #8 [已有 · published 完整范本]                                        
        │   ├── README.md
        │   ├── transfer-queue-mechanism.md
        │   ├── implementations/                 # completed-group-buffering / partitioned-sample-storage /              
        │   │                                    # training-shard-transfer / task-leases-and-retry
        │   └── reports/                         # 9 仓固定版本核查                                                      
        │
        ├── delta-weight-sync/                   # #21 [已有 · published 精简范本，无 implementations/ 同样合法]         
        │   ├── README.md
        │   ├── delta-weight-sync-mechanism.md
        │   └── reports/                         # 9 仓固定版本核查                                                      
        │
        └── <后续稳定机制 slug>/                 # 按阅读顺序逐个开夹（#14 → #13 → #5 → #4 → ...），一律先单文件 draft   
        起步                                                                                                             
  
    --------------------------------------------------------------------------------
    单个 draft 夹内 README.md 的最小数据骨架（例：mechanisms/agent-sandbox-harness/README.md）                           
    --------------------------------------------------------------------------------
      # <机制名> · 阅读导航（草稿）                                                                                      
      [返回机制总览](../README.md) · [关联完整场景](../../scenarios/trajectory-management/README.md)                     
  
      > **本篇数据交接**：模型输出 call → Harness / 执行环境运行工具 → 结果 4 回到任务（不展开 token 拼接）              
      > **停止条件**：能画清谁启动 CLI、谁执行工具、结果怎样回来、环境由谁回收即可停止                                   
      > **状态**：`draft`（主图 `<slug>-mechanism.md` 与 `implementations/` 待本人监督定稿）                             
  
      ## 固定版本源码入口                                                                                                
      | 框架 | 固定提交 | 本机制观察点 | 源码定位 |                                                                      
      | ...  | ...      | ...          | ...      |
  
    --------------------------------------------------------------------------------
    三条点击验收路径                                                                                                     
    --------------------------------------------------------------------------------
      点 #1           ──► mechanisms/agent-sandbox-harness/     (看 call → 工具执行 → 结果 4)                            
      点 #3           ──► mechanisms/tito-token-continuity/     (看 历史 IDs + 新消息 → 本轮 input_ids)                  
      点完整两轮案例  ──► scenarios/trajectory-management/      (跟同一任务从首轮请求走到训练 Sample)                    
    ================================================================================
这是 Gemini 给你的，你觉得和你的答案有什么不一样吗
````

#### 154 · 助手进度 · 2026-12-06 00:16:39

````text
我会对照你贴出的蓝图和现有目录，并先做第一批的只读核查：在 Slime 固定版本 `18868a79` 中确认谁启动 CLI、它在哪个沙箱运行，以及源码能把工具结果追到哪一步。先把差异和图稿给你看，文件暂不移动。
````

#### 155 · 助手回复 · 2026-12-06 00:17:09

````text
**架构上已经一致，可以开始第一批。** Gemini 把我上一版的目标树写成了更明确的落盘契约：`scenarios/` 保存跨机制案例，`mechanisms/` 下每个已建专题对应一个稳定机制 ID，`current-reading-list.md` 单独记录个人阅读进度。**我接受这份蓝图，有三处实施细节需要校正。**

| 位置 | 我的判断 |
|---|---|
| **第一批 #1 的“关联完整场景”链接** | Gemini 示例提前写了 `../../scenarios/trajectory-management/README.md`，但第一批结束时这个目录还不存在。第一批应链接现有的 `../trajectory-management/README.md#harness-and-tools`，第二批搬迁时再一起更新。这样第一批本身就能独立验收。 |
| **`draft / published` 的唯一来源** | 我接受在 `domains.json` 登记一次状态。草稿 README 写清“现在能读哪段源码、主图待确认”即可，避免在正文再手填一份状态值。还有一个边界：**只有已登记 `reading_topic` 的机制，省略 `topic_status` 时才按既有 `published` 处理**；尚未建夹的机制仍是未建。 |
| **第二批 TITO 的回链** | **§2.2** 对应真实前缀的匹配、拼接和回退；**§2.3** 才对应 `loss_mask` 和 Sample 导出。TITO 主文到“得到本轮 `input_ids` 或决定回退”即停止，这两个下游阅读入口要分别标明。[§2.2 前缀续接](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.md:245) · [§2.3 样本导出](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.md:341) |

### 第一批已经核对出的源码边界

我只读核对了 Slime 固定提交 `18868a79`。这里可以把你之前关于沙箱的判断说得更准确：**在这一版 Coding Agent 示例中，Claude CLI 确实由 Harness 在沙箱中启动。** `SWE_SANDBOX_PROVIDER` 默认选 `sunabako`，也支持 `e2b`；Harness 将 `ANTHROPIC_BASE_URL` 设为 Adapter 地址。这个结论有直接调用依据。[沙箱后端选择]‌(https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/sandbox.py#L8-L16) · [Claude CLI 启动与 Adapter 地址]‌(https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/harness/claude_code.py#L86-L109)

```text
rollout
  └─ boot_agent_sandbox(image)
       ├─ create_sandbox(image)
       ├─ harness.install_cli(sb)
       ├─ prepare_workspace(sb)
       ├─ harness.run(sb, session_id, adapter_url, prompt)
       │    └─ ClaudeCodeHarness.launch_and_wait
       │         └─ run_agent(sb, ...) → CLI running in sandbox
       │                                  └─ model requests → Adapter
       ├─ git_diff(sb, workdir, baseline)
       └─ sb.__aexit__()
```

这张图也帮助确定 **#1 的停止位置**。Slime 源码能直接证明谁建箱、谁装 CLI、谁传入模型服务地址、谁等待退出、谁取回工作区 diff、谁清理环境。至于示意案例里的某个 `call` 在 Claude CLI 内部怎样调度、工具怎样算出 `4`，这段启动源码还不能证明。草稿应把它画成外部 CLI 的执行边界。**每轮工具观察 `4` 与整个 Coding Agent 任务结束后的 `diff_text` 是两次不同的结果交付**，这恰好是 #1 最值得读清的一点。[任务启动与 diff 取回](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L283-L305) · [沙箱清理](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/examples/coding_agent_rl/generate.py#L157-L164)

**我的建议：按 Gemini 的两批方案走，以上述三处修正为准。** 第一批的源码核查已经完成；下一步只需把这张图整理成 `mechanisms/agent-sandbox-harness/README.md` 的 draft 预览，确认后再建夹、登记和接导航。当前尚未移动目录、写入文件或操作 Hugo。
````

<a id="evidence"></a>

### 先查九仓与 Harbor，再核对清理和超时归属

#### 156 · 用户 · 2026-12-06 00:18:33

````text
但是，如果这是一个机制，首先应该给出的是所有文件夹中是如何处理这个机制的。先找到所有内部对应的代码仓库，也就是说九个仓库里面必须找到对应的 Agent Harness 的部分，甚至包括这里的 Harbor，这样我们才能够找到对应的共识。
````

#### 157 · 助手进度 · 2026-12-06 00:18:45

````text
这次我会把观察单位从“一条 Slime 调用链”改成“九仓各自怎样接入和执行 Agent”。我会只读核对九个本地 checkout，另外追 Harbor 的执行接口；用固定版本和调用位置区分外部 CLI Harness、框架内 Agent loop、工具环境适配，以及仅在示例中出现的集成。
````

#### 158 · 助手进度 · 2026-12-06 00:19:40

````text
九仓都找到了可定位的执行入口，但同一个“Agent Harness”标签覆盖了不同实现。Miles 和 SkyRL 都直接调用 Harbor `Trial.run()`；verl 展示的是框架内工具循环。ROLL 还有一个文件名很像完整实现、实际只有 TODO，我已改沿示例配置真正启用的 ROCK 环境核对。
````

#### 159 · 助手回复 · 2026-12-06 00:20:02

````text
我按同一个问题核对了 **9 个后训练框架 + Harbor**：**框架把一次任务交给谁运行，模型产生工具调用后由谁继续循环，最后又把什么交回 rollout？**

**九仓都能定位到 Agent、工具或环境的实际调用入口，但“9/9”覆盖的是一个宽类别。** 有的框架在沙箱里启动外部 CLI，有的在 Python 中自己运行工具循环，还有的把整个 episode 委托给 Harbor、NeMo Gym 或 verifiers。这个差别应当成为 #1 专题的主线。

### 九仓代表实现

每一行都对应本地核对过的固定提交。下面列的是能追通的一条代表路径；示例集成和框架主包分别标明。

| 框架 / 提交 | 谁运行 Agent 或工具循环 | 具体调用与返回边界 |
|---|---|---|
| **Slime** · `540ea919` | **外部 Claude CLI**。Coding Agent 示例建沙箱并准备工作区，`ClaudeCodeHarness` 在其中启动 CLI，模型请求经 Adapter 返回 rollout 侧。 | `generate → boot_agent_sandbox → harness.run(sb, ...)`。Harness 等待 CLI 退出；rollout 随后从同一工作区取 `git_diff`。**逐轮工具观察**和**任务结束时的代码 diff**是两次不同的交付。该例默认 Sunabako，也可选择 E2B。[任务入口](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L283-L301) · [CLI 启动](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/harness/claude_code.py#L86-L109) |
| **verl** · `1d367a4f` | **框架内 `ToolAgentLoop`**。worker 按注册名选择 Agent loop；loop 自己调用模型、分派工具和追加观察。 | `agent_loop.run → _call_tool → tool.execute`。工具返回文本或多模态结果后，loop 构造 `role="tool"` 的消息继续运行。工具具体在哪里执行，要继续看所选工具实现。[loop 分派](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/agent_loop.py#L695-L711) · [工具执行](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L443-L496) · [工具消息回填](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L325-L348) |
| **Miles** · `8e419cc7` | **实验性 Harbor 集成**。Miles rollout worker 调自定义 Agent 函数，该函数把一次执行委托给 Harbor。 | `harbor_agent_function.run → build_trial_config → Trial.create → trial.run()`。适配层把 verdict、reward、exit status 和 trial 目录交回 Miles。这个示例明确指定 **`harbor-miles-v0.20.0` 分支**，阅读其内部实现应沿该分支。[Miles 调用点](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L475-L519) · [版本约定](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/README.md#L24-L31) |
| **AReaL** · `298412a4` | **可插拔 workflow / Agent 类**。训练示例可将执行交给 OpenAI Agents SDK；另一条 Agent Service 路径按配置加载 Agent 类。 | 训练路径里，`trainer.train(workflow=...)` 进入 `OpenAIAgentWorkflow`，后者调用 `OpenAIRunner.run`。服务路径里，worker 调 `agent.run(request, emitter)`；Claude SDK 示例按 `session_key` 取得 client，发送查询并收集文本与工具事件。这两条路径不能直接推断出同一个沙箱后端。[训练 workflow](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/examples/openai_agents/train_agents.py#L136-L140) · [SDK 执行](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/examples/openai_agents/train_agents.py#L43) · [Agent Service 调用](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/v2/agent_service/worker/app.py#L115-L136) |
| **ROLL** · `581046ab` | **ROCK 沙箱中的 Agent 与 ROLL 环境逐轮交接**。示例配置选择 `RockTBNativeEnv`。 | 环境用 `start_agent(prompt)` 启动 Agent、取出首轮模型请求。后续 `step(action)` 将模型响应送回沙箱，再取下一次请求，解析新的 messages/tools 或终止状态。这是一条特别适合对照 Slime 的路径。[配置选择](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/examples/agentic_demo/agent_rollout_rock_swe.yaml#L148) · [启动与首请求](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/env/sandbox/rock_tb_native_env.py#L472-L506) · [逐轮交接](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/env/sandbox/rock_tb_native_env.py#L260-L310) |
| **SkyRL** · `87d19653` | **`HarborGenerator` 委托 Harbor Trial**。SkyRL 为每次尝试创建 session，在限流器内运行 trial。 | `_harbor_agent_loop → Trial.create → trial.run()`。返回后分别读取 verifier reward 和 `agent_result.rollout_details`，组装 `HarborTrajectoryOutput`。**Miles 与 SkyRL 调的是同一种 Trial 接口，但 SkyRL 这里还明确取回逐轮 rollout 数据。** [Trial 调用](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L380-L403) · [结果消费](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L420-L429) |
| **Relax** · `7ab2134b` | **框架管理 Agent 进程，示例实现工具循环**。runner 以配置的命令启动子进程；ReTool 示例的 `run_episode` 决定何时请求模型、何时调用工具。 | ReTool 把解析出的代码交给 `client.execute(code)`，把反馈写成 `role="tool"` 消息，再进入下一轮。最终结果通过 `RELAX_OUTPUT_JSON` 交回。这里能分别定位**谁管理进程**和**谁拥有工具循环**。[进程启动](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/agentic/runner/ipc.py#L1042-L1061) · [工具执行](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/protocol.py#L80-L93) · [观察回填与结果输出](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/agent.py#L151-L186) |
| **NeMo-RL** · `5e012b45` | **委托 NeMo Gym 的 Agent / 环境服务**。NeMo-RL 侧的对应入口是 `NemoGym` 环境适配器。 | `_stream_rollouts` 调 `rch.run_examples(examples, head_server_config)`，核对解析出的 `agent_ref`，等待并后处理结果，再交回行号、Agent 身份、rollout 结果和耗时。工具究竟在哪个执行环境运行，需要沿该 `agent_ref` 继续查 Gym 实现。[提交与结果接收](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/environments/nemo_gym.py#L868-L882) · [交回训练侧](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/environments/nemo_gym.py#L944-L952) |
| **Prime-RL** · `0c846e03` | **EnvWorker 委托 verifiers 环境执行 episode**。worker 按配置加载环境，每次请求构造 task、模型上下文与运行 slot。 | `load_environment → env.slots(task) → env.run_slot(...)`。执行过程中可流式交回 trace 变化，结束后构造 `RunResponse`，包含 episode head。具体工具处理由所加载的环境决定。[环境加载](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/env/worker.py#L230-L242) · [episode 执行与返回](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/env/worker.py#L317-L363) |

### Harbor 应该放在哪里？

**Harbor 应作为第十个对照对象，单列为九仓中部分框架调用的执行层。** 它最有价值的地方是：到了 Miles 或 SkyRL 的 `await trial.run()`，可以继续往下读，回答“这次任务究竟交给谁、运行环境怎样进入调用”。

以已经选定的 Harbor **v0.25.0** 为例，关键交接是：

```text
TrialConfig
    → AgentFactory.create_agent_from_config(...)
    → agent_environment.start(...)
    → agent.setup(environment=...)
    → agent.run(instruction=..., environment=..., context=...)
    → verifier.verify()
    → agent_environment.stop(...)
```

这里最值得看的是 **`agent.run` 同时收到 instruction、environment 和 context**：任务要求、可操作的环境与结果记录在同一处交给 Agent。Miles 的特定 fork 也能定位到对应的 `agent.run`、verifier 和环境释放位置，应与 v0.25.0 分开引用。[Harbor v0.25.0 的 Agent 调用](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L758-L777) · [环境启动与 setup](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1853-L1889) · [Miles 对应分支的调用](https://github.com/harbor-framework/harbor/blob/53a6e92a2793633cc23d79992b52457ef85459de/src/harbor/trial/trial.py#L464-L479)

### 从这些实现中能提炼的共识

**#1 的共同问题可以定为：给定一个任务和模型访问入口，框架怎样选定执行者、启动或推进一次交互，并把该次运行的结果交回 rollout？**

这比“框架怎样启动沙箱 CLI”更准确，也能容纳九仓的实际差异。画图时，建议固定观察这三个交接：

1. **谁拥有循环？** 是外部 CLI、框架内 `ToolAgentLoop`、自定义 workflow，还是 Harbor/Gym/verifiers 这样的受托运行器？
2. **模型与工具怎样交接？** 是 CLI 经 Adapter 发模型请求，框架直接调 `tool.execute`，还是框架提交整次 episode、由外部环境处理内部步骤？
3. **这一层实际返回什么？** 工具观察、任务 diff、verdict/reward、逐轮 rollout details、episode head，分别属于不同边界。Slime 的工具结果 `4` 和任务结束时的 `diff_text` 就不能画成同一个产物。

因此，**第一批 #1 的 draft 应以这张九仓对照为依据，正文首轮优先画三条代表路径：Slime 的沙箱 CLI、verl 的框架内工具循环、Miles/SkyRL → Harbor 的整次任务委托。** 三条放在一起，读者才能真正看到 Harness 的共同职责以及实现边界。此次是静态源码核对，未运行环境、未创建目录或修改文件。
````

#### 160 · 用户 · 2026-12-06 00:21:48

````text
你的理解完全准确，而且直接修正了刚才我们和 Codex 都没说透的一个关键顺序问题。                                          
  
  刚才我们只画了最终的目录树，却把「建成后的阅读顺序（Top-Down）」和「研究时的构建顺序（Bottom-Up）」混在了一起：        
  
  • 写完后给未来的自己复习（自顶向下）：先看高度抽象的 <slug>-mechanism.md（抓跨框架共性与演化脉络）→ 再看               
  implementations/（几类实践分叉）→ 最后按需下钻 reports/<fw>.md（查某仓固定 commit 代码）。                             
  • 但你真正研究、提炼这个机制时（必须自底向上）：不能先拍脑袋写抽象的 *-mechanism.md 再补                               
  reports/，必须反过来——先在各仓找到真实代码，最后才能抽象出 Mechanism！                                                 
  
  你仓库里现有的两份成熟专题恰好印证了这一点：                                                                           
  
  • 00-repo-reading/topics/post-training-infra/mechanisms/transfer-queue/transfer-queue-mechanism.md 之所以能抽象出“交付 
  → 组批 → 取字段/分片 → 消费恢复”四步通用模型和 4 类实践分叉，正是建立在下面 9 份 reports/ 具体代码核查之上；           
  • 00-repo-reading/topics/post-training-infra/mechanisms/delta-weight-sync/delta-weight-sync-mechanism.md
  之所以能收束成“建立基线 → 编码传输 → 应用切版”三阶段抽象协议与演化权衡，同样是先核完 9 仓代码之后才提炼出来的；        
  •
  反过来看，00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/trajectory-management-mechanism.m
  d 之所以更像 scenarios/ 而不是抽象 mechanisms/，正是因为它紧紧贴着 Slime 和 Dressage                                   
  两仓的逐行具体时序，而不是多仓归纳后的高度抽象模型。                                                                   
  ──────
  修正后的「单夹内部自底向上构建流」（目录树不变，生长顺序翻转）                                                         
  
    mechanisms/<atomic-slug>/   最终还是这 4 样，但「长出来的顺序」是 1 → 2 → 3：                                        
  
      第 1 步（draft · 先沉到多仓代码采证）                                                                              
      ├── README.md                    ← 先钉住 1 句数据交接 + 停止条件（约束采证范围，防发散）                          
      └── reports/                     ← ★ 先建这里！去多个代表仓库把同类真实代码（固定 commit + 入口行号）找出来        
          ├── slime.md                   （不必一次采满 9 仓，先采 2–4 个有代表性分叉的仓即可起步）                      
          ├── dressage.md
          └── verl.md / harbor.md ...
  
      第 2 步（你亲自监督 · 横向归类实践与演化）                                                                         
      └── implementations/             ← 把 reports/ 摆在一起对比，自然归出 2–4 类典型实践或演化路线                     
          └── <practice-pattern>.md      （每篇讲清：同一种问题为什么演化出不同做法、各在什么条件下选）                  
  
      第 3 步（你亲自监督 · 最后提炼高度抽象的机制正文 → 升 published）                                                  
      └── <slug>-mechanism.md          ← ★ 最后定稿！站在多仓实证和实践分叉之上，抽象出跨框架通用的：                    
                                          ① 问题本质与核心不变量（数据交接契约）                                         
                                          ② 通用抽象模型图（不绑死在单个框架的类名上）                                   
                                          ③ 不同实践/演化形态的适用边界与典型失败模式                                    
  ──────
  这条修正带来的直接好处                                                                                                 
  
  1. 杜绝“假抽象”和“单仓偏见”：先有 reports/ 里的多仓真实代码（哪怕先采 3 个典型仓），最后写出来的 <slug>-mechanism.md   
  才是真正跨框架成立的高度抽象，而不是把 Slime 一个仓的实现当成行业标准，也不是脱离源码的空泛概念。                      
  2. 和你“亲自监督”的切入点严丝合缝：                                                                                    
      • 第 1 步（reports/ 找各仓代码）：可以由助手先按你的停止条件去各仓把固定 commit                                    
      的源码位置和原始交接采回来，给你省下大量翻仓库的机械时间；                                                         
      • 第 2、3 步（归类 implementations/ + 抽象定稿 <slug>-mechanism.                                                   
      md）：交给你亲自把关监督，确认抽象层级够高、演化脉络对得上源码，再正式定稿。                                       
  

  按这套自底向上的节拍，如果我们马上试跑 #1 agent-sandbox-harness，第一步就是先定好 #1                                   
  的停止条件，然后去几个代表仓把“模型返回 call → 执行工具 →                                                              
  结果回来”的同类代码先采出来，采完再一起归纳实践类型和抽象主图。你觉得这个节拍对路吗？  
这是 Gemini 分析的过程和你的分析的过程一样吗？如果一样的话，那么我们是否可以考虑如何构建这样一个固定的流程，并开始创建第一个 mechanism 这样的方案呢？
````

#### 161 · 助手回复 · 2026-12-06 00:22:08

````text
**研究顺序上，我和 Gemini 一致：先找各仓真实调用，再比较实现，最后写机制正文。** 成稿后的阅读顺序正好反过来：先看机制图，想知道为什么有不同做法时看 `implementations/`，需要核对某个框架时再打开 `reports/<fw>.md`。

我会保留两点修正：

1. **对 #1，采证范围按你明确要求的“九仓 + Harbor”执行。** 可以先拿 Slime、verl、Miles → Harbor 三条路径讨论，但其余六仓也要留下入口和证据。Miles 和 SkyRL 都调用 Harbor，能证明两个框架怎样消费同一执行层的结果；不能把它们算成两套独立的沙箱实现。
2. **横向差异可以从固定版本源码中归纳；“演化”还需要时间证据。** 看到 Slime 启动 CLI、verl 运行 Python 工具循环、Miles 委托 Trial，可以说它们采用不同做法。要说“某种做法后来演化成另一种”，还要有同仓前后提交、PR 或设计记录支持。

## 我建议固定下来的工作流

| 步骤 | 产物 | 谁来做、什么时候进入下一步 |
|---|---|---|
| **1. 定阅读边界** | `README.md` 的 draft，写明一个问题、输入、输出和停止位置 | 助手在 Terminal 给出草案，你确认它问的是你想读的问题。此处可以提出观察点，暂不宣布跨仓共识。 |
| **2. 采各仓证据** | `reports/<repo>.md`，每仓一份，绑定 commit 和源码行号 | 助手完成。每份至少追通一次**调用方 → 实际执行入口 → 返回给调用方的数据**，标清框架主包、示例集成或外部依赖，以及源码尚不能证明的部分。 |
| **3. 横向比较** | 先在 Terminal 给一张对照表；有值得展开的结构差异，再写 `implementations/` | 你把关“分类依据是什么”。多个仓只是类名不同、数据交接相同，可以合讲；同一个仓也可以有多条实现路径。 |
| **4. 提炼机制** | `<slug>-mechanism.md`，含一张主图、关键交接、失败边界和来源 | 助手先展示图稿，你确认后定稿。**图里的每个关键动作都能回到具体报告；只在部分框架成立的动作，画成分支。** 此时才把专题登记为 `published`。 |

这个流程固定的是**证据怎样支撑结论**。报告数量由本次范围决定，`implementations/` 的篇数由实际差异决定。第一次先用 #1 跑通，之后用 **#7 主动中断与 #17 崩溃恢复**检验它能否分清相邻问题，再考虑固化成技能。

## 第一个试点：#1 外部 Agent Harness / 沙箱 / 工具环境

**九仓入口定位已经做过。下一步应该把这些结果落成可复查的报告，而不是重新搜索，或抢先写一张“行业通用 Harness 架构图”。**

我建议 draft README 开头直接用以下边界：

> **核心问题**：后训练框架收到一个任务后，怎样选定 Agent 执行者，向它提供模型或环境接口，并把本次运行的结果交回 rollout？
>
> **观察案例**：当模型产生工具调用 `call` 时，谁拥有下一步控制权？工具在哪里执行？工具结果 `4` 返回给谁？整次任务结束后，框架最后拿到什么？
>
> **停止位置**：定位到任务执行结果交回框架。若框架把整个 episode 委托给 Harbor、Gym 或 verifiers，就记录委托接口和返回值；需要了解工具内部动作时，再沿依赖的固定版本继续核对。TITO 的 token 拼接和 Verifier 的评分算法各自链接到相应主题。

这里有一个关键改进：**`call → 4` 是用来观察各仓的局部案例，`任务 → 执行者 → 结果` 才是九仓都能核对的外层边界。** 如果把 `call → 4` 定成每仓都必须直接暴露的 API，遇到 Miles 的 `Trial.run()` 就会错误地判定证据缺失。

最先摆到你面前的对照会是这三条：

| 源码代表 | 能直接看到的交接 | 它帮助我们分清什么 |
|---|---|---|
| **Slime** | `harness.run(sb, ...)` 启动沙箱中的 CLI；CLI 退出后，rollout 从工作区取 `git_diff`。 | **逐轮工具结果与整个任务产物不同。** `4` 进入下一轮模型请求，`diff_text` 在任务结束时交给后续评估。[源码](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L283-L305) |
| **verl** | `ToolAgentLoop` 调 `tool.execute(...)`，拿回工具结果后构造 `role="tool"` 消息。 | **工具循环由框架代码直接推进。** 从 loop 可以看到结果回填；具体工具运行在哪里，要继续查该工具的实现。[工具执行](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L487-L496) · [结果回填](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L325-L348) |
| **Miles / SkyRL → Harbor** | 两个调用方都执行 `Trial.run()`；Miles 的示例取 verdict 等元数据，SkyRL 还读取逐轮 `rollout_details`。 | **相同的受托执行接口，可以对应不同的训练侧消费方式。** Harbor 单列为执行层，Miles 使用的特定分支也单独注明。[Miles 调用点](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L475-L519) · [SkyRL 结果消费](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L420-L429) |

**我的建议是开始 #1 的采证批次。** 第一批目标是 `agent-sandbox-harness/README.md` 加 `reports/` 下九仓和 Harbor 的固定版本记录，状态为 `draft`。随后由你看第一张跨仓对照表，决定哪些差异值得进入 `implementations/`。Trajectory Management 的物理迁移、TITO 的独立建夹和机制主文定稿，仍按各自批次进行。

本轮给出的是固定流程和 #1 的建稿方案，尚未创建文件。
````

#### 162 · 用户 · 2026-12-06 00:23:15

````text
好的，那么先开始这样一个试点吧。创建这样一个文件夹，并按照我们的顺序采集不同的内容，放在对应的文件夹当中。在执行之前，最后和我确认一下打算构建的这个 Agent Harness 的部分具体长什么样子，并且给出对应的文件夹的执行顺序。不是给出你打算具体的执行顺序，反正最后给出两个东西：一个是执行顺序，一个是这个 Folder Mechanism 的文件夹最后具体会长成什么样子。
````

#### 163 · 助手回复 · 2026-12-06 00:23:35

````text
## 一、执行顺序：这个专题怎样长出来

这次只启动 **#1 外部 Agent Harness / 沙箱 / 工具环境**。核心问题定为：**后训练框架把任务交给谁运行，工具结果怎样回到 Agent，整次任务的产物又怎样交回 rollout？**

| 顺序 | 产物 | 这一层具体放什么 |
|---|---|---|
| **① 定边界** | `README.md`，登记为 `draft` | 写清输入、核心问题和停止位置。用 `call → 工具执行 → 结果 4` 观察单轮交互，追到**整次任务结果交回 rollout** 为止。 |
| **② 采证据** | `reports/`，九仓各一份，Harbor 另加一份 | 先对照 **Slime、verl、Miles / SkyRL → Harbor**，看清沙箱 CLI、框架内工具循环、整次 Trial 委托这几处实际差异；再补 AReaL、ROLL、Relax、NeMo-RL、Prime-RL。每份记录固定提交、调用入口、执行者、运行环境、返回数据和证据边界。Harbor 单列为受托执行层，并标明调用方使用的版本。 |
| **③ 比实现** | 经你确认后建立 `implementations/` | 把十份报告放到同一张 Terminal 对照表里，比较**谁拥有循环、谁调用工具、哪一层只看得见最终结果**。确认哪些差异值得独立讲解后，再为它们命名、建文件。 |
| **④ 提炼机制** | `agent-sandbox-harness-mechanism.md`，确认后登记为 `published` | 从已核对的实现中提炼共同交接，画主图，并标出只在部分框架出现的分支。比如 Slime 的 workspace diff、verl 的工具消息和 Harbor 的 TrialResult，要在图里落到各自正确的返回边界。 |

**构建顺序是 `README → reports → implementations → 机制正文`。** 将来复习时，从 README 进入机制正文，再按需要看实现对照和单仓源码。

## 二、Agent Harness 专题最终的文件夹

```text
00-repo-reading/topics/post-training-infra/mechanisms/
└── agent-sandbox-harness/
    ├── README.md
    ├── agent-sandbox-harness-mechanism.md
    ├── implementations/
    │   └── <经多仓对照确认的实现问题>.md
    └── reports/
        ├── slime.md
        ├── verl.md
        ├── miles.md
        ├── skyrl.md
        ├── harbor.md
        ├── areal.md
        ├── roll.md
        ├── relax.md
        ├── nemo-rl.md
        └── prime-rl.md
```

**本次请你确认的是第一批范围：① + ②。** 实际落盘 **1 份 draft README + 10 份证据报告**，同步 #1 的专题登记、阅读入口和 draft 校验。`implementations/` 和机制正文留到你看过跨仓对照后再建；Trajectory Management 迁移属于第二批。

当前尚未执行。你回复 **“确认第一批”**，我就按这个范围开始。
````

#### 164 · 用户 · 2026-12-06 00:24:09

````text
好的，我认定，那么从这里开始吧，让我们开始吧。
````

#### 165 · 助手进度 · 2026-12-06 00:24:20

````text
我开始第一批：核对九仓和 Harbor 的固定版本调用，把证据分别写进 `reports/`，再用 draft README 串起入口。最后会检查 #1 的导航、版本链接和草稿状态；跨仓分类与机制主图留到你看过报告后。
````

#### 166 · 助手进度 · 2026-12-06 00:25:00

````text
已核实两处容易混淆的版本边界：SkyRL 的 Harbor 可选依赖锁定为 `0.14.0`，Miles 的示例指定 `harbor-miles-v0.20.0` 分支。我会把两端的调用分别链接到相应版本，Harbor `v0.25.0` 单列为执行层对照。
````

#### 167 · 助手回复 · 2026-12-06 00:28:46

````text
第一批已完成。现在可以从 [Reading List 的 #1]( /home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:18) 进入 [Agent Harness 专题导航](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md)。专题已登记为 `draft`，包含 **九个框架的固定版本报告，加一份 Harbor 执行层报告**；个人阅读进度仍为 `☐`。

建议先拿同一个问题读三条路径：**谁执行下一步，哪个结果交回 rollout？**

1. **Slime**：Harness 在沙箱里启动 Claude CLI。单轮工具观察进入下一次请求；CLI 退出后，rollout 读取工作区 diff，评分后交回训练样本。[Slime 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/slime.md)
2. **verl**：`ToolAgentLoop` 直接调用工具，把反馈追加为 `role="tool"` 消息，继续下一轮。[verl 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/verl.md)
3. **Miles / SkyRL → Harbor**：两个调用方都等待 `Trial.run()`，但 Miles 映射任务判定和元数据，SkyRL 还读取逐轮 rollout details。他们使用的 Harbor 版本已分别标注。[Miles]( /home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/miles.md) · [SkyRL](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/skyrl.md) · [Harbor](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/harbor.md)

已核对 **98 处固定提交源码行段、36 个本地链接**，5 项一致性测试通过。本批属于静态源码采证，未运行外部 Agent 或沙箱。下一次适合依据这些报告讨论实现分叉，再决定 `implementations/` 怎样拆。
````

#### 168 · 用户 · 2026-12-06 00:30:52

````text
好的，我的理解是，在当前这么多 Pulse Training Infra 上面，基本上最后收敛下来就只有这三种方向，或者三种 Infra，这是我的理解。
也就是说，这一个 Agent、Harnessed 和 Infra 的机制，只存在最后收敛到了这三种作为主流，是这个意思吗？
````

#### 169 · 助手回复 · 2026-12-06 00:31:02

````text
**你的理解对了一半：对 #1「Agent Harness / 沙箱 / 工具环境」，目前可以用三种代表路径来读九仓；现有证据还不足以断言行业最终只剩三种主流 Infra。**

这三条路径是按**“站在 rollout 调用方的位置，谁负责推进下一步？”**分出来的：

| 代表路径 | 谁推进任务 | 源码例子 |
|---|---|---|
| **启动外部 Agent，等待任务结果** | 外部 CLI 自己运行多轮循环。Harness 准备环境、启动 CLI，并在结束后收集产物。 | Slime 在沙箱里启动 Claude CLI，退出后取工作区 diff。 |
| **框架或接入的 workflow 逐轮调用工具** | 循环代码能直接看到模型的 tool call、工具执行和结果回填，然后决定是否请求下一轮。 | verl 的 `ToolAgentLoop` 调用 `tool.execute`，再追加 `role="tool"` 消息。 |
| **把整次任务委托给另一个执行层** | rollout 提交任务并等待结果，由受托运行器选择 Agent、管理环境和推进内部步骤。 | Miles、SkyRL 调用 Harbor 的 `Trial.run()`，各自消费所需的结果字段。 |

关键在于，**三条路径可以嵌套**。例如，从 Miles 看，它把任务委托给 Harbor，属于第三条；进入 Harbor，如果该 Trial 选择 Claude CLI，内部又出现第一条。反过来，“工具实际跑在哪里”是另一个维度：框架自己推进工具循环时，工具仍然可以交给远端沙箱执行。

所以，对这次九仓采证，最准确的结论是：**各框架面对共同的交接问题——选定执行者、推进交互、收回结果；目前用这三条代表路径，最容易看清执行权放在哪一层。** 至于它们是否穷尽所有实现、哪种采用最广，还需要逐仓清点多条路径、默认配置与实际采用情况。当前 `9/9` 表示该宽类别在九仓都有命中，并没有给三条路径排市场份额。[九仓与 Harbor 采证入口](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md)
````

#### 170 · 用户 · 2026-12-06 00:35:44

````text
总评：整体非常合适、方向和边界都很扎实，已经是一份高质量的 draft 采证基线。                                            
  
  我已完整审阅 00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md 及全部 10 份        
  reports/*.md，并核对完关联的                                                                                           
  00-repo-reading/topics/post-training-infra/funnel_config/domains.json:105-111、00-repo-reading/topics/post-training-inf
  ra/mechanisms/README.md:12、00-repo-reading/topics/post-training-infra/current-reading-list.md:18 和                   
  tests/test_post_training_reading_list.py:159-161。                                                                     
  ──────
  一、确认做对的地方（可放心保留）                                                                                       
  
  1. 严格守住了我们刚对齐的架构契约                                                                                      
      • domains.json 登记了 topic_status: "draft"，没有越权提前生成 agent-sandbox-harness-mechanism.md 和                
      implementations/，把分类与抽象主图留给了你的监督环节；                                                             
      • 没有动 trajectory-management/、没有动 Hugo、没有替你勾选 #1 已读；                                               
      • test_post_training_reading_list.py 5/5 全绿；11 份文件里的所有本地链接与锚点（含 #harness-and-tools、#miles-     
      fork、#skyrl-version）核查结果 0 断链。                                                                            
  2. 版本纪律和证据边界非常严谨                                                                                          
      • 九仓固定 commit SHA 与 transfer-queue/reports/ 9/9 完全一致，没有版本漂移；                                      
      • 单列出第 10 份                                                                                                   
      00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/harbor.md，而且精准区分了      
      Harbor 的 3 个版本（v0.25.0 基准、Miles 的 harbor-miles-v0.20.0 / 53a6e92a、SkyRL 锁定的 v0.14.                    
      0），避免把不同版本的 Trial 混为一谈；                                                                             
      • 多份报告主动排除了容易误导的伪证据（例如                                                                         
      00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/roll.md:14 排除仓内未接入的    
      sandbox_tool_runner.py
      TODO，00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/areal.md:14 指出         
      DaytonaRunner 不能推导默认配方使用 Daytona）。                                                                     
  3. 原子边界把控得很稳，且已足以支撑下一步抽象                                                                          
      • 每份报告都停在“执行结果交回 rollout”，把 token 续接交回 #3、把评分规则交回 #14，没有像旧文那样重新膨胀成大杂烩。 
  
  ──────
  二、严格挑刺：发现的 4 处细节缺口（建议顺手补齐，无需推倒重来）                                                        
  
  1. 4 份报告漏写了「清理入口 / 超时回收归属」，与 README.md 的停止位置承诺略有落差                                      
      • 00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md:9
      明确写了停止位置须「标出环境或工具的所有者及可核对的清理入口」。                                                   
      • slime、verl、harbor、roll、skyrl、prime-rl 6 份都交代了清理边界；但另外 4 份有缺失：                             
          • 00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/miles.md:11-12：只写了   
          asyncio.wait_for(trial.run(), ...) 超时映射 TimeLimitExceeded，没交代取消/超时后 Miles 侧是否有清理，还是全托给
          Harbor 的停止入口；                                                                                            
          •
          00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/relax.md:9-12：没交代子进程
          超时/退出由谁回收，以及 SandboxClient 会话何时关闭；                                                           
          • 00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/nemo-rl.md:9-14 与       
          00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/areal.md:11-14：同样没显式 
          写出环境/复用 client 的回收归属（哪怕清理归外部服务，也应像 prime-rl.md 那样在表内或证据边界里写明）。         
  
  2. mechanisms/README.md 第 12 行的旧代表 PR 与新采证已出现小错位                                                       
      • 00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/verl.md:14
      自己指出了「旧矩阵使用的奖励验证沙箱 PR 属于另一个观察点」；                                                       
      • 但总对照表 00-repo-reading/topics/post-training-infra/mechanisms/README.md:12 的代表 PR 列目前仍写着 [verl #233] 
      奖励验证沙箱。等本专题推进到 published 定稿时，顺手把对照表里的代表锚点对齐到 ToolAgentLoop 相关线索即可。         
  3. 两处轻量格式/导航微调                                                                                               
      • Dressage 归属说明：00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md:7 链向了
      00-repo-reading/topics/post-training-infra/mechanisms/trajectory-management/README.md（里头对照 Slime 与           
      Dressage），但 README.md 主表是 9 仓 + Harbor，未提 Dressage。在末尾「九仓之外的执行层」旁补半句话说明 Dressage    
      在既有两轮场景里对照，体验更连贯。                                                                                 
      • ASCII 小图统一性：10 份报告里只有                                                                                
      00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/slime.md:16-28 带了 ASCII      
      流程图，其余 9 份是纯表格。这不算错，但若希望 reports/ 体例一致，后续可保持纯表（把图集中放到你监督的              
      implementations/ 和 *-mechanism.md），或仅给 3 个主入口仓（Slime / verl / Harbor）统一配图。                       
  4. 本次核查的客观边界说明                                                                                              
      • 当前工作区沙箱内不包含这 10 个上游仓库的本地代码 checkout，所以我已完整校验了仓库内链接、测试、commit SHA        
      一致性、边界划分与自洽性，但未逐行打开外部上游仓库核实每条 Lxxx–Lyyy 行号（每条都已绑定 40 位 commit SHA 的 GitHub 
      链接，你可以直接点开 2–3 条核心链接做人工抽检）。                                                                  
  
  ──────
  三、结论与下一步建议                                                                                                   
  
  这批采证已经完全够格作为 #1 的底层实证——从这 10 份报告里，4 类跨仓实践原型已经非常清晰地浮现出来了：                   
  
  1. 框架内建工具循环（verl 的 ToolAgentLoop 直接调 tool.execute 并拼回 role="tool"）                                    
  2. 外部黑盒 CLI / 子进程自持循环（Slime 沙箱跑 Claude CLI + 取 git_diff；Relax 子进程跑 retool_agentic +               
  RELAX_OUTPUT_JSON）                                                                                                    
  3. 委托外部统一执行层 / Trial 托管（Miles & SkyRL → Harbor、NeMo-RL → NeMo Gym、Prime-RL → verifiers）                 
  4. 控制反转 / SDK 与服务化适配（ROLL 用 anti_call_llm 把沙箱内 Agent 反包成 gym step；AReaL 接 OpenAI/Claude SDK 或    
  Agent Service）                                                                                                        
  
  你如果认可这份质检结论，下一步可以先补完上面那 4 份报告的一句话清理边界，然后就由你亲自把关，我们一起讨论 #1           
  的跨仓分类（implementations/）和高度抽象的 agent-sandbox-harness-mechanism.md 主图该怎么画。  
这里是 Gemini 给出的反馈，请你看一下是否合适。
````

#### 171 · 助手进度 · 2026-12-06 00:35:53

````text
我会用 `receiving-code-review` 的核查方法，对照现有报告和固定提交，分别判断哪些反馈可以采纳、哪些需要限定范围。重点看四仓的清理归属，以及“三类还是四类”是否有一致的分类依据。本轮只读。
````

#### 172 · 助手回复 · 2026-12-06 00:36:26

````text
**Gemini 的质检反馈基本合适。最值得立即采纳的是补清四仓的清理归属；最需要保留判断的是最后的“四类原型”。** 我回到报告对应的固定提交核对过，这两件事的证据强度不同。

### 1. 四份报告确实应该补，但要写清“清理的是什么”

| 框架 | 源码支持的补充结论 |
|---|---|
| **Miles** | Miles 用 `asyncio.wait_for` 等待 `Trial.run()`，超时后取消等待并返回 `TimeLimitExceeded`。在报告所引的 Harbor fork 提交中，`Trial.run()` 捕获取消、恢复输出，并在 `finally` 中调用 `_finalize()`；停止环境和是否删除由 Harbor 及其配置负责。应把**超时结果由 Miles 映射，环境由 Harbor 收尾**这两层写在一起。[Miles 调用点](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L497-L508) · [Harbor fork 的收尾](https://github.com/harbor-framework/harbor/blob/53a6e92a2793633cc23d79992b52457ef85459de/src/harbor/trial/trial.py#L346-L395) |
| **Relax** | 这里有三个对象：**Agent 子进程、工具 client、工具服务**。runner 有终止并等待进程组的入口；ReTool 在 `finally` 调 `client.close()`，但这个版本的 `SandboxClient.close()` 是空实现。示例自己启动的工具服务由外层训练入口的上下文管理，显式传入的外部服务继续保留。若只写“finally 关闭了沙箱”，读者会得到错误结论。[runner 收尾](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/relax/agentic/runner/ipc.py#L418-L439) · [client.close](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/sandbox.py#L82-L88) · [服务归属](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/train.py#L20-L35) |
| **AReaL** | Claude SDK 示例按 `session_key` 复用 client。显式关闭会话时，`close_session` 从缓存取出 client 并调用 `__aexit__`；worker shutdown 时会调用 Agent 提供的 `close_all_sessions`。这能证明 **SDK 会话**的回收。Daytona 沙箱的删除属于另一条配置路径，应继续分开描述。[Claude 会话清理](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/examples/agent_service/agent.py#L80-L99) · [worker 关闭入口](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/v2/agent_service/worker/app.py#L82-L93) |
| **NeMo-RL** | 可以比“清理归外部服务”写得更精确：结束本次结果流时会关闭内部异步生成器；关闭 Gym 服务时，`NemoGym.shutdown()` 取出并清空 RunHelper 引用，再调用 `rh.shutdown()`；shard set 另有 actor 和 placement group 的收尾逻辑。**结束一次 rollout 流**与**关闭整组 Gym 服务**是不同生命周期。[结果流收尾](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/environments/nemo_gym.py#L831-L841) · [Gym 服务关闭](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/environments/nemo_gym.py#L1414-L1429) |

这个提醒也适用于其余报告。例如 Prime-RL 的 `finally` 删除本地 `request_id → slot` 关联，这句话本身只证明 **slot 登记已释放**。建议报告统一回答一个小问题：**哪个对象，在什么时刻，由谁清理？** 这样比统一增加一行“有清理逻辑”更有价值。

### 2. PR 和导航建议可以采纳，配图按问题决定

- **verl PR 应对齐到实际讲解。** `#233` 确实是奖励验证沙箱，放在总表的宽类别里有依据；目前这份报告重点讲的是 `ToolAgentLoop`。本地 Git 历史能定位到 **`#2124 · add agent loop`**。我建议把 `#2124` 作为工具循环的代表锚点，`#233` 保留作奖励验证沙箱的补充线索。这个校正现在就有证据，无需等到 `published`。[verl #2124](https://github.com/verl-project/verl/pull/2124) · [verl #233](https://github.com/verl-project/verl/pull/233)
- **Dressage 归属值得加一句。** 可以直接写：“两轮教学案例取自 Slime / Dressage；本页采证范围为九个推荐框架，Harbor 另列为受托执行层。”这样读者会明白为什么能点到 Dressage，但报告表里没有第十一份。
- **只有 Slime 报告有 ASCII 图，不构成质量缺口。** Slime 的图有具体用途：区分工具观察、CLI 退出码、工作区 diff 和最终训练样本。下一张最值得画的是 **Miles/SkyRL → Harbor** 的嵌套调用，因为一张图就能说明“同一个 `Trial.run()`，两个调用方取走了不同结果”。没有必要为十份报告补齐同一种图。

### 3. 我不建议现在把四类写成最终结论

Gemini 找到了一个值得单独讲的实现差异：**ROLL 的 `anti_call_llm` 改变了逐轮请求的方向**。框架把模型 action 交回沙箱，随后取回 Agent 的下一次请求。这一点确实比“外部 CLI 自持循环”更具体。[ROLL 的实际交接](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/pipeline/agentic/env/sandbox/rock_tb_native_env.py#L291-L312)

但把它和 AReaL 的 SDK / Agent Service 合为“第四类”，会混用两把尺度：**ROLL 这里描述的是谁向谁发请求，AReaL 这里描述的是怎样加载或调用 Agent。** 同理，Relax 的 Agent 在独立子进程中运行，但 ReTool 的工具循环可以直接逐行阅读，把它整体叫“黑盒”会掩盖这条证据。[Relax 工具结果回填](https://github.com/redai-studio/Relax/blob/7ab2134bee3a77158c29de82017bd2cd11dd75ac/examples/retool_agentic/agent.py#L143-L161) · [AReaL worker 调用 Agent](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/areal/v2/agent_service/worker/app.py#L113-L130)

**下一步我建议先补四份报告的清理边界，再拿三个问题做横向对照：谁拥有循环？跨边界发起的是一次工具调用、一轮模型请求，还是整次 episode？返回的是工具观察、任务产物还是训练轨迹？** 表填完后，再决定 ROLL 的控制反转是否值得单开 `implementations/` 子页。

结论是：**这批材料已经足够进入横向比较，专题继续保持 `draft` 合适。** Gemini 关于上游源码不可用的说明适用于它自己的审阅环境；本轮我能读取本机固定提交，以上四仓清理行为已做静态核对。此次仅评审，未修改文件。
````

#### 173 · 用户 · 2026-12-06 00:38:34

````text
非常合适，我完全赞成 Codex 这份回应，而且它的源码核查补出了几个极有含金量的真实发现。                                  
  ──────                                                                                                                 
  一、完全赞同的地方                                                                                                     
                                                                                                                         
  1. 四仓清理边界的源码核查极其到位                                                                                      
      • 尤其是核实出 Relax 的 SandboxClient.close() 其实是空实现、NeMo-RL 存在“结束单次 rollout 流”与“关闭整组 Gym       
      服务”两层生命周期、Miles 映射 TimeLimitExceeded 而 Harbor fork 在 finally._finalize() 里收尾环境、以及 AReaL 区分  
      Claude SDK 会话回收与 Daytona 沙箱删除——如果不去核固定提交直接泛泛写“有清理逻辑”，就会误导读者。                   
      • 把报告里的清理问题统一收束成                                                                                     
      「哪个对象、在什么时刻、由谁清理？」，这个标准非常硬核，完全应该作为后续所有机制采证的固定口径。                   
  2. 接受它对我上一轮「四类原型」的纠偏                                                                                  
      • 我上一轮随手勾勒的四类确实混用了两把尺子（把 ROLL 的请求方向控制反转和 AReaL 的加载/服务化硬塞进了同一类，也把   
      Relax 可逐行读代码的子进程笼统标成了黑盒）。                                                                       
      • 按 Codex 的做法——先按正交维度填事实对照表，等聚类自然浮现后再决定怎么拆                                          
      implementations/——严格守住了“自底向上归纳、不预设标签”的原则。                                                     
  3. 其余三点也很稳：verl #2124 对齐 ToolAgentLoop（#233 留作奖励验证沙箱线索）、补一句 Dressage                         
  归属说明、以及按问题决定配图（下一张画 Miles / SkyRL → Harbor 的嵌套调用图，一眼看懂同一个 Trial.run()                 
  怎样取走不同字段）。                                                                                                   
  ──────                                                                                                                 
  二、只补 1 个小建议（顺手并进下一轮横向表）                                                                            
                                                                                                                         
  Codex 提议用 3 个问题 做十仓横向对照：                                                                                 
                                                                                                                         
  1. 谁拥有循环？                                                                                                        
  2. 跨边界传递的粒度是一次工具调用、一轮模型请求，还是整次 episode？                                                    
  3. 返回给上层的是工具观察、任务产物，还是训练轨迹？                                                                    
                                                                                                                         
  建议把刚刚定下来的 第 4 问 直接放进同一张横向对照表作为第 4 列：                                                       
  4. 核心资源（沙箱 / 进程 / 会话）在什么时刻由谁清理（超时或异常时谁兜底）？                                            
                                                                                                                         
  前 3 列定清正常路径的接口抽象，第 4 列直接把 Relax 空 close()、Miles 超时取消 vs Harbor finally、NeMo-RL 两层生命周期  
  这些最贴合 JD 稳定性和排障的真实差异收进机制正文，后面提炼 agent-sandbox-harness-mechanism.md                          
  时主图和失败边界就能一次成型。                                                                                         
  ──────                                                                                                                 
  可以直接按 Codex 的节奏往下推：先补完 4 份报告的清理边界 + verl #2124 + Dressage 一句话说明，然后由你审阅那张 4        
  问横向对照表，再定稿 implementations/ 和抽象的 agent-sandbox-harness-mechanism.md。                                    

这是 Gemini 给出的对应内容。那么，请按照这里的对应内容往下继续，或者说，按照你觉得比较合适的方式，在终端中给出你想要做的东西的顺序，然后给出一个对应的计划。考虑执行，在最终执行之前，先和我确认对应的方案。
````

#### 174 · 助手回复 · 2026-12-06 00:38:48

````text
我建议按 **“补单仓证据 → 在 Terminal 横向比较 → 你确认后再提炼机制”** 三步推进。专题继续保持 `draft`。这一轮先把正常交接和清理归属查准，不预设最后会分成三类还是四类。

### 第一步 · 补齐证据，预计修改 6 个 Markdown 文件

| 文件 | 准备补什么 |
|---|---|
| `agent-sandbox-harness/reports/miles.md` | 写清两端的责任：Miles 的 `wait_for` 超时后取消 `Trial.run()`，并将结果映射为 `TimeLimitExceeded`；对应 Harbor fork 在 `finally → _finalize()` 中停止环境，删除行为取决于配置。 |
| `agent-sandbox-harness/reports/relax.md` | 分开写 **Agent 进程组、工具 client、工具服务**。runner 终止并等待进程组；ReTool 调用的 `SandboxClient.close()` 在该版本是空实现；自建工具服务由外层上下文收尾，外部传入的服务继续保留。 |
| `agent-sandbox-harness/reports/nemo-rl.md` | 分别定位**单次 rollout 结果流关闭**、**整组 Gym 服务 shutdown**，以及 shard set 负责的 Ray actor 和 placement group 清理。 |
| `agent-sandbox-harness/reports/areal.md` | 标出 Claude SDK client 的三个关闭入口：显式关闭指定会话、运行异常时关闭该会话、worker shutdown 时批量关闭。Daytona 沙箱删除单独标明适用路径。 |
| `mechanisms/README.md` | 在 #1 的代表证据列保留 Slime #2005，补上 **verl #2124** 作为 Agent loop 的直接入口；**verl #233** 明确标为奖励验证沙箱的补充线索。 |
| `agent-sandbox-harness/README.md` | 补一句范围说明：Slime / Dressage 提供两轮教学案例，本专题采证九个后训练框架，Harbor 另列为受托执行层。读者由此能区分 Dressage 和 Harbor 在本页的角色。 |

四份报告都用同一个检查标准：**清理哪个对象、何时触发、由谁执行、异常时由谁兜底。** 如果源码只证明删除了本地登记，就只写“删除登记”；进一步断言远端沙箱已销毁，需要另一处调用证据。

### 第二步 · 在 Terminal 打印四问横向表，供你审阅

左侧用“框架 / 固定版本 / 实际路径”定位，右侧四列回答：

| ① 谁拥有循环？ | ② 跨边界传递什么？ | ③ 上层取回什么？ | ④ 哪个资源何时由谁清理？ |
|---|---|---|---|
| 指出推进下一轮的具体调用者 | 区分工具调用、模型请求、整次任务或 episode | 区分单轮观察、任务产物、评分和训练轨迹 | 分开说明正常结束、超时或异常，并标明所有者 |

这张表按**已核实的路径**填。AReaL 的训练 workflow 和 Agent Service 可以分成两行；Miles、SkyRL 分别保留调用方视角；Harbor 单列执行层。这样能直接看出：**两个框架都调用 `Trial.run()`，但它们拿走的字段、依赖的版本和承担的清理责任并不相同。**

我会配一张 **Miles / SkyRL → Harbor** 的局部图。它只解释两件事：**调用在哪里委托出去，结果和清理责任在哪里分开。** 横向表和图先展示在 Terminal。

### 第三步 · 根据你的审阅决定专题怎样成稿

你确认四问表后，我们再判断哪些差异值得单独建 `implementations/`。例如，ROLL 的 `anti_call_llm` 可能值得专门对照**请求方向**；Relax 则更适合说明**谁管理进程、谁拥有工具循环**。分类成立后，再起草 `agent-sandbox-harness-mechanism.md` 的主图，另行确认定稿。

**现在请你确认的范围是第一步和第二步**：修改上表列出的 6 个文件，核对固定提交、源码行号和本地链接，运行一致性测试，然后把四问表与 Harbor 局部图打印在 Terminal，停在你的审阅点。**本轮尚未执行命令或修改文件。**
````

#### 175 · 用户 · 2026-12-06 00:39:20

````text
我觉得合适，那么按照这样子来执行吧。
````

#### 176 · 助手进度 · 2026-12-06 00:39:35

````text
我会先把四仓的清理边界补到对应报告，再校正 verl 的 PR 入口和 Dressage 的范围说明。核对固定版本与链接后，我会在 Terminal 给出四问对照表和 Harbor 局部图，停在这次审阅点。
````

#### 177 · 助手回复 · 2026-12-06 00:40:45

````text
已按确认范围更新 **6 个 Markdown 文件**。四份报告补上了清理对象、触发时机和负责人；机制对照页用 **verl #2124** 对应工具循环，保留 **#233** 作为奖励验证沙箱线索；专题入口说明了 **Dressage 属于两轮教学案例，Harbor 是九仓之外的受托执行层**。[专题入口](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md:27) · [代表 PR](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/README.md:12)

### Terminal 审阅稿 · 九仓与 Harbor 的四问对照

**先选定一条实际运行路径，再比较四件事。** AReaL 占两行，因为训练 workflow 和 Agent Service 的调用者、返回值与资源生命周期确实不同。

| 框架 / 实际路径 | ① 谁推进循环？ | ② 跨边界传递什么？ | ③ 上层取回什么？ | ④ 哪个资源何时由谁清理？ |
|---|---|---|---|---|
| [Slime · Claude CLI](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/slime.md) | 沙箱内的 CLI 推进多轮任务，Harness 负责启动和等待 | 外层给 CLI 一项任务；内层模型请求经 Adapter 往返 | Harness 得到退出码；rollout 在沙箱里取 `diff_text`，评分后返回 `samples` | rollout 先取 diff，再退出 `boot_agent_sandbox`；上下文的 `finally` 调 `sb.__aexit__`。安装失败也有清理入口 |
| [verl · ToolAgentLoop](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/verl.md) | `ToolAgentLoop` 在生成与工具处理状态之间推进 | 一次模型生成、一次或一组工具调用 | 单轮得到 `ToolResponse` 并回填 `role="tool"`；结束时得到 `AgentLoopOutput` | 已创建的 `BaseTool` 实例在 `_call_tool` 的 `finally` 中 `release(instance_id)`；函数型工具没有这一实例生命周期 |
| [Miles · Harbor 适配](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/miles.md:14) | Harbor 编排 Trial，所选 Agent 推进内部任务 | Miles 一次提交整个 Trial | 将 verdict 映射为 `reward`、`exit_status` 等元数据，正常返回还附 `trial_dir` | Miles 等待超时会取消 `trial.run()` 并映射 `TimeLimitExceeded`；对应 Harbor fork 在 `finally → _finalize()` 中停止环境，是否删除取决于配置 |
| [SkyRL · HarborGenerator](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/skyrl.md) | Harbor 编排 Trial，SkyRL 管理每次尝试与重试 | 每次尝试一个 Trial，并分配独立模型 session | 同时读取 verifier reward、逐轮 `rollout_details` 和轮数 | 每次尝试结束，SkyRL 在 `finally` 中 `finish_session(session_id)`；Trial 环境由其依赖的 Harbor v0.14.0 收尾 |
| [AReaL · OpenAI Agents workflow](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/areal.md) | workflow 委托 `OpenAIRunner.run` | 一个 episode 的输入与模型 provider | SDK 返回 `final_output`；workflow 计算 reward，导出带奖励的 interactions | 已查入口展示了本轮 client 的创建和结果导出。远端沙箱的创建、删除归属在这条路径上尚未得到证明 |
| [AReaL · Agent Service / Claude SDK](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/areal.md:14) | Worker 调可插拔 `agent.run`；Claude SDK 示例按会话推进 | 一次 `/run` 请求；运行中上报文本和工具事件 | `AgentResponse` 含摘要和工具元数据 | 显式关闭或查询异常时关闭该 key 的 SDK client；worker shutdown 时批量关闭。DaytonaRunner 删除沙箱属于另一条配置路径 |
| [ROLL · ROCK 沙箱](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/roll.md) | 沙箱内 Agent 发起下一次模型请求；ROLL 环境逐步推进 `step(action)` | ROLL 把本轮模型 action 送回沙箱，经 `anti_call_llm` 取下一请求 | 每个 step 返回 observation、reward、终止/截断标志和 info | 普通非 debug 路径在环境 `close()` 时调用 `stop_sandbox()`。交互失败另有 failure mode 可查 |
| [Relax · ReTool 子进程](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/relax.md:14) | ReTool 的 `run_episode` 持有工具循环，Relax runner 管进程 | 进程接整次任务，内部逐轮请求模型并向工具服务提交代码 | 工具反馈进入下一轮消息；整次 episode 元数据经 `RELAX_OUTPUT_JSON` 交付 | runner 在活跃时限耗尽时请求终止进程。episode 的 `SandboxClient.close()` 在此版本是空实现。自建工具服务随作业退出，外部 URL 指向的服务保留 |
| [NeMo-RL · NeMo Gym](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/nemo-rl.md:14) | NeMo-RL 提交任务行，Gym 将其解析到具体 `agent_ref` 执行 | 一批任务行；结果按完成顺序流回 | 行索引、Agent 身份、处理后的 rollout 结果和耗时信息 | 一次调用结束时 `inner.aclose()` 关闭结果流；Gym shutdown 时由 RunHelper 停服务；shard set 另行处理 Ray actors 和 placement group |
| [Prime-RL · verifiers](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/prime-rl.md) | `EnvWorker` 将 slot 委托给加载的 verifiers 环境 | 一次 `RunRequest` / episode；执行中可推送 trace delta | 最终返回 episode head，按请求可附完整 record | `finally` 移除请求到 slot 的本地登记。具体沙箱的释放责任需沿选中的环境继续查 |
| [Harbor · 受托执行层](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/harbor.md) | Trial 编排环境、Agent 与 verifier；工具行为由所选 Agent 实现 | `agent.run(instruction, environment, context)` | `TrialResult` 分别承载 Agent 与 verifier 的记录 | Harbor 管理环境停止及删除选项。v0.25.0 的 single-step 路径中，独立 verifier 模式在验证前停 Agent 环境，共享环境模式在验证后停 |

### Terminal 局部图 · Miles 和 SkyRL 在哪里分开？

```text
Miles rollout worker                     SkyRL HarborGenerator
        |                                        |
        | wait_for(trial.run())                  | rate limiter + trial.run()
        v                                        v
Harbor: harbor-miles-v0.20.0              Harbor: v0.14.0
        |                                        |
        +---- Trial -> Agent + Environment ------+
        |                                        |
        v                                        v
TrialResult                              TrialResult
        |                                        |
        +-> reward / exit_status                 +-> verifier reward
        +-> agent_metrics / trial_dir            +-> per-turn rollout_details
                                                 +-> num_turns

Timeout / cleanup                        End of each attempt
        |                                        |
Miles: cancel wait, map timeout           SkyRL: finish_session(session_id)
Harbor: finalize, stop environment        Harbor: finalize, stop environment
```

左侧 Harbor 分支的源码对照固定在 `53a6e92a`；右侧 `0.14.0` 来自 SkyRL 的依赖锁定。**共用 `Trial.run()` 只能说明两边都委托整次任务。实际返回给训练侧的字段，以及调用方还要清理哪个资源，必须分别查。**

本轮核验了 **116 处固定提交源码行段、37 个本地链接**，5 项一致性测试全部通过。以上属于静态源码核查，未运行真实沙箱故障实验。专题保持 `draft`；四问表和局部图只在 Terminal 展示，停在你的审阅点。
````

<a id="implementations"></a>

### 从 Slime、verl 两个锚点到四篇细读与三道分水岭

#### 178 · 用户 · 2026-12-06 00:41:16

````text
好的，那么如果按照这种方式推进下去，我们应该需要怎么做呢？
````

#### 179 · 助手回复 · 2026-12-06 00:41:38

````text
**下一步进入 `implementations/` 的横向对照阶段。** 九仓和 Harbor 的报告已经能回答“各家怎么做”，现在要用它们回答一个更具体的问题：**同一份任务交出去以后，rollout 还能看见哪些执行步骤，又要负责哪些资源？**

我建议按下面三步推进。

| 步骤 | 具体做什么 | 审阅通过的标准 |
|---|---|---|
| **1. 先做一篇证据最清楚的对照** | 从 **Miles / SkyRL → Harbor** 开始，拟题为《整次 Trial 委托：调用方取回什么，谁负责收尾？》。两边都调用 `Trial.run()`，可以直接对照各自的配置、返回字段和清理责任。 | 读者能解释：为什么 Miles 重点取任务判定和元数据，SkyRL 还需要逐轮 `rollout_details`；为什么 SkyRL 结束模型 session 后，Harbor 仍有环境要收尾。 |
| **2. 再做一篇“循环由谁推进”的对照** | 用 **Slime、verl、Relax** 跟同一个 `call → 工具结果 → 下一轮请求`。Slime 在框架侧看到 CLI 启动与退出；verl 可以直接追到 `tool.execute` 和消息回填；Relax 则能分别看到框架管理子进程、ReTool 脚本推进循环。 | 能在图上指出**进程由谁管理、工具由谁调用、观察由谁回填**。这三个动作可以属于不同组件。 |
| **3. 用其余路径检验，再写机制主文** | 拿 ROLL 的反向请求、AReaL 的 SDK 与服务入口、NeMo Gym 和 verifiers 的 episode 委托，检查前两篇解释不了的地方。确有独立问题时再加对照页。最后才起草 `agent-sandbox-harness-mechanism.md`。 | 主图能解释九仓共同的任务交接；CLI、沙箱、逐轮工具消息等只在部分路径出现的动作，明确画在对应分支。每个结论都能回到固定版本报告。 |

**我会先选 Harbor 这篇，而不会先把整个专题分成“三类”或“四类”。** 它有一个很好的比较条件：**相同的调用接口，不同的消费需求。** 这能帮助我们把“谁执行任务”和“训练框架需要拿回什么”分开观察，也最容易判断一篇 `implementations/` 对照页到底值不值得写。[Miles 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/miles.md) · [SkyRL 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/skyrl.md) · [Harbor 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/harbor.md)

**下一次的具体交付**就是在 Terminal 打印第一篇草稿：**一张委托调用图、一张返回字段与清理责任表、一段证据边界**。你确认它确实提炼出了单仓报告里不容易看出的差异，再保存为 `implementations/harbor-trial-handoff.md`。当前仍保持 `draft`。
````

#### 180 · 用户 · 2026-12-06 00:43:27

````text
我记得当时是需要你去阅读各个对应的版本，然后在对应的各个版本中找出比较有代表性的几种方案。可以主要以 Slime 和 Viral 为主体来向外进行推进，即按照他们在沙箱、工具调用和对应 Agent 的环境这个方面去做出对应的判断，看出是否会有几种不同的机制。这是我们的理解，也就是这里的 implementation 让我们来做一种横向的对比和比较，最终才去写一个对应的 mechanism。这是我们当时的想法。
````

#### 181 · 用户 · 2026-12-06 00:43:31

````text
我记得当时是需要你去阅读各个对应的版本，然后在对应的各个版本中找出比较有代表性的几种方案。可以主要以 Slime 和 Viral 为主体来向外进行推进，即按照他们在沙箱、工具调用和对应 Agent 的环境这个方面去做出对应的判断，看出是否会有几种不同的机制。这是我们的理解，也就是这里的 implementation 让我们来做一种横向的对比和比较，最终才去写一个对应的 mechanism。这是我们当时的想法吗?
````

#### 182 · 助手回复 · 2026-12-06 00:43:40

````text
**是的，这就是当时定下的思路。** 你说的 “Viral” 我按 **verl** 理解。顺序是：**先读各仓固定版本的真实调用，以 Slime 和 verl 为起点做横向比较，再从差异中提炼有代表性的实现方式，最后才写机制正文。** 我上一轮把 Miles / SkyRL → Harbor 放在第一篇，偏离了你希望的主线。Harbor 更适合在 Slime 和 verl 之后引入。

Slime 和 verl 适合作为第一对，因为沿同一个 **“模型发出工具调用，结果怎样回到下一轮”** 的问题，能看到三个具体差异：

| 观察点 | Slime · `540ea919` 的 Claude CLI 路径 | verl · `1d367a4f` 的 ToolAgentLoop 路径 |
|---|---|---|
| **谁推进 Agent 循环？** | Harness 在沙箱中启动 CLI 并等待退出，多轮交互由 CLI 推进。 | rollout worker 创建 `ToolAgentLoop`，loop 在模型生成和工具处理之间切换。 |
| **工具在哪里调用？** | Slime 能证明 CLI 的启动位置，也能看到后续请求带回 `tool_result`。具体工具在 CLI 内部怎样调度，要沿 CLI 或工具实现继续查。 | 能直接定位 `tool.execute(...)` 或函数型工具的 `tool.call(...)`。实际运行环境由所选工具决定。 |
| **框架收回什么？** | 单轮工具观察随下一次请求回流；任务结束后，rollout 另取退出码和工作区 diff。 | loop 先取 `ToolResponse`，追加为 `role="tool"` 消息；整段循环结束后交回 `AgentLoopOutput`。 |

[Slime 固定版本报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/slime.md) · [verl 固定版本报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/verl.md)

**然后再向外比较。** 用 Relax 检查“框架管理进程”和“谁推进工具循环”能否分属两层；用 ROLL 检查沙箱内 Agent 反向请求模型时，交接方向怎样变化；用 Miles / SkyRL → Harbor 检查框架一次委托整个 Trial 时，还能看到哪些逐轮数据。AReaL、NeMo-RL 和 Prime-RL 再用来核对这些判断适用于哪些 SDK、服务和环境接口。

所以，**第一篇 `implementations/` 最合适的问题是《Slime 与 verl：谁推进工具循环，结果回到哪里？》**。先把这对实现画清楚，再决定其他框架哪些可以放进同一篇、哪些值得另开一篇。等这些比较经你确认后，`agent-sandbox-harness-mechanism.md` 才收束共同职责与实现分叉。当前不预定最终有几类。
````

#### 183 · 用户 · 2026-12-06 00:45:41

````text
我在想，我们这样归类的东西，属于某一种程度上的大类吗？如果是大类的话，我们应该怎样判断这里各个方面的对应维度，才能找到一个合适的 K 来进行这样的区分呢？
````

#### 184 · 助手回复 · 2026-12-06 00:46:02

````text
**是。#1「外部 Agent Harness / 沙箱 / 工具环境」是一个机制大类。** 它把九仓中面对同一工程问题的实现放到了一起：**给框架一个任务和模型入口，怎样让 Agent 与工具环境交互，并把结果交回 rollout？** 但这个共同问题本身还不能推出“有三种”或“有四种”实现。

如果你说的 **K** 是“最终分成几类”，我的建议是：**先选一个主维度，用其他维度检验分组是否有解释力，再决定 K。**

### 1. 先确定比较单位：一条固定版本的执行路径

比较单位应该细到 **`仓库 + 固定提交 + 具体入口`**。例如：

- Slime 的 **Claude CLI 路径**与 verl 的 **`ToolAgentLoop` 路径**可以直接比较。
- AReaL 的训练 workflow 和 Agent Service 应分开观察，同一仓库里可以出现两条不同路径。
- Miles 和 SkyRL 都委托 Harbor。研究 **Trial 如何执行**时，它们共用一个受托执行层；研究 **训练框架怎样消费 TrialResult** 时，它们是两个有价值的对照样本。

这一步决定了后面的 K 是否有意义。若强行给每个仓库只贴一个标签，很多真实差异在分类前就已经被抹掉了。

### 2. 对 #1，我会选“谁掌握下一轮推进权”作为主维度

具体问一句：**模型已经返回 `tool_call`，哪段代码决定接下来执行工具、继续请求模型，还是结束任务？**

| 维度 | 源码中看什么 | 在分类中的作用 |
|---|---|---|
| **① 循环推进权** | 找到实际选择“调用工具 / 继续生成 / 终止”的函数。如果当前仓把这项决定交出去，就记录委托对象。 | **主维度**。它直接回答你最关心的 Slime 与 verl 的差别。 |
| **② 调用边界与粒度** | 跨边界交付的是一次工具调用、一轮模型请求，还是整次任务？请求由哪一方发起？ | 帮助解释为什么有的框架能逐轮干预，有的只在 Trial 返回时拿结果。 |
| **③ 工具执行位置与可见性** | 工具实际跑在本进程、沙箱还是远端服务？框架看得到调用参数、工具观察，还是只收到最终产物？ | 区分**谁决定调用**与**谁实际执行**。同一个框架内循环可以调用远端沙箱工具。 |
| **④ 返回与清理契约** | 返回的是 `ToolResponse`、diff、reward、轨迹还是 episode head？超时后谁收进程、谁关会话、谁释放环境？ | **验收维度**。检查分组能否帮助工程师找到故障归属，以及哪些责任仍需单独标注。 |

### 3. 从 Slime 和 verl 起步，先用 K=2 做对照实验

| 第一轮对照 | Slime · Claude CLI | verl · `ToolAgentLoop` |
|---|---|---|
| 模型发出工具调用后，去哪里找下一步？ | 进入外部 CLI 所持有的循环。Slime 能定位 Harness 启动、Adapter 收到下一轮请求，以及任务结束后的退出码和工作区 diff。 | 直接进入框架里的工具处理状态，沿 `_call_tool → tool.execute → role="tool"` 看结果怎样进入下一轮。 |
| 如果工具结果没有回来，先查哪里？ | 查 CLI/沙箱执行记录，以及后续请求有没有抵达 Adapter。 | 查工具调用是否返回、异常怎样转成反馈、loop 是否进入下一状态。 |

**这个二分有价值，因为它改变了实际排查的第一步。** 但它只是对照起点。接下来最值得拿来挑战它的是这三条路径：

- **Relax** 检验“独立进程是否等于黑盒”。Agent 跑在子进程里，但 ReTool 的循环可以逐行阅读。因此，**进程位置与代码可见性应分别记录**。
- **Miles / SkyRL → Harbor** 检验“外部 CLI 与整次 Trial 委托是否值得分开”。Slime 直接负责启动 CLI、取得工作区产物；Miles/SkyRL 面对的是 `Trial.run()`，环境与 Agent 生命周期由 Harbor 再编排。**如果这种差异稳定改变框架能干预的时机、拿回的数据和清理负责人，就有理由拆出第三类。**
- **ROLL** 检验“控制反转是否值得再拆”。沙箱内 Agent 发起下一次模型请求，框架通过 `step(action)` 回送响应。先把它记录为**请求方向的差异**；如果研究的问题正是“训练侧怎样逐轮控制沙箱 Agent”，它才值得成为独立对照页。

### 4. 最后怎样裁定 K？

我会用一个很实用的判据：**增加一类以后，读者能否更准确地预测下一处该读哪段代码、在哪个边界取结果、出了问题先找谁？**

- 如果新增标签只是在换 SDK、换沙箱供应商或换函数名，保留为表格中的差异字段即可。
- 如果新增一类能解释**原分类解释不了的控制交接或失败归属**，并且能用固定版本源码指出边界，就值得拆。
- 如果同一路径在不同观察层看起来属于两类，就把层级标出来。例如 Miles 外层是 Trial 委托，Harbor 内层又可能启动 CLI。**不要为了得到一个漂亮的 K，把嵌套调用硬压成互斥分类。**

**我的判断：当前适合从 `K=2` 起步，用 Slime 和 verl 建立第一条有解释力的分界；Harbor 是最值得检验的第三类候选。** `implementations/` 先按**问题**命名，例如《模型返回工具调用后，谁推进下一轮？》和《委托整个 Trial 后，调用方还能看到什么？》。等这两篇放在一起确实解释了九仓的差异，再决定机制主图最终画几条分支。[九仓与 Harbor 的固定版本证据](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md)
````

#### 185 · 用户 · 2026-12-06 00:47:26

````text
> 按照更新程度和社区使用量，首先要固定的是 Vero 和 Slime
  这两个机制，然后再向外推广。其他仓库中针对这里的一系列机制是否相同，可以变成另一种某种程度上的聚类?

▸ Thought for 37s, 2.7k tokens

  这个思路非常对，而且是研究多仓库机制时投入产出比最高的方法——前提是把 verl + Slime                                      
  当成「先行锚点坐标系」，而不是“非此即彼的二分类筐”。                                                                   
  ──────
  一、为什么先固定 verl 和 Slime 再向外聚类很有效？                                                                      
  
  1. 社区权重最高 + 天然常落在两个端点                                                                                   
      • 在已做完的 #8 TransferQueue 里：verl（外部 transfer_queue 分区列存储）和 Slime（本地完成队列 + 分布式            
      lease）直接切出了 9 仓的两大主流簇。                                                                               
      • 在现在的 #1 Agent Harness 里，两者同样天然站在一头一尾：                                                         
          • verl 端点：框架自己持有循环，直接调 tool.execute 并追加 role="tool"；                                        
          • Slime 端点：沙箱里的外部 CLI 自己持有循环，框架通过旁路 Adapter 收模型请求，CLI 退出后再取退出码与 git_diff。
  
  2. 先吃透这俩，再看其余 7 仓就能快速做「归类 + 找增量差异」                                                            
      • 不用把 10 份报告平权死记，只要问：“这个新框架相对 verl 和 Slime，哪一层是一样的？哪一层多抽了一层或改了方向？”   
  
  ──────
  二、拿 #1 实测：从 verl + Slime 向外推广后，其余仓库如何聚类？                                                         
  
  基于刚核过的 10 份固定版本报告，以 verl 和 Slime 为双锚点往外扫，其余仓库会很自然地形成 「2 个基准簇 + 1 个外包层簇 + 1
  个方向变体」（属于开放式聚类，而不是硬塞进 2 个筐）：                                                                  
  
   聚类形态（按结构命名，不按框架命名） │ 锚点 / 归入仓库                  │ 相对 verl / Slime 的同与异
  ──────────────────────────────────────┼──────────────────────────────────┼─────────────────────────────────────────────
   簇 A · 框架内建工具循环              │ 锚点：verl                       │ 框架直接驱动 PENDING → GENERATING →
                                        │                                  │ PROCESSING_TOOLS，自己 create / execute /
                                        │                                  │ release 工具并拼消息。
   簇 B · 外部进程 / SDK 自持循环       │ 锚点：Slime延展：Relax、AReaL    │ 循环交给外部 CLI / 子进程 /
                                        │                                  │ SDK，框架通过代理或回调旁路收流。其中
                                        │                                  │ Relax（子进程隔离但循环是透明 ReTool
                                        │                                  │ 脚本）落在 verl 和 Slime 的中间态；AReaL
                                        │                                  │ 则把这一层接到了 SDK / Agent Service。
   簇 C ·                               │ Miles / SkyRL → HarborNeMo-RL →  │ 把“启环境 + 跑 Agent +
   托管给独立执行层（超出双锚点的新演化 │ NeMo GymPrime-RL → verifiers     │ 清理环境”整体外包给独立标准执行层，RL
   簇）                                 │                                  │ 框架只提交任务并收回各自想要的交付物（Miles
                                        │                                  │ 取 verdict/trial_dir，SkyRL 额外取逐轮
                                        │                                  │ rollout_details，Prime-RL 流式收 trace
                                        │                                  │ delta）。
   特例变体 · 控制反转包装              │ ROLL（RockTBNativeEnv）          │ 沙箱里跑的仍是外部 CLI，但用 anti_call_llm
                                        │                                  │ 把请求方向反转，硬包回框架侧的 gym
                                        │                                  │ reset/step 控制流。
  ──────
  三、用好这套「双锚点推广聚类」必须守住的 2 条护栏                                                                      
  
  1. 允许长出 verl / Slime 之外的新簇，不硬凑                                                                            
      • 就像上面 #1 里的 簇 C（独立执行层托管） 和 ROLL 控制反转，都不在 verl 或 Slime 的主路径里；另外在 #5             
      沙箱编排、#11 Tinker API、#15 自适应并发 等机制里，verl 或 Slime                                                   
      甚至有空白（—），遇到那些机制时要自动把锚点换成该机制的社区主力仓（如 SkyRL / Miles / Prime-RL），不机械死守。     
  2. 聚类名字按「结构边界」起，不叫“类 verl 派 / 类 Slime 派”                                                            
      • 框架半年就会互相抄作业（例如未来 verl 也可能接入 Harbor）；锚点只用来降低你的认知起步成本，最终落进              
      implementations/ 和 *-mechanism.md 的分类名必须按正交机制特征命名（循环归属、跨边界粒度、返回物、资源清理）。      
  
  ──────
  四、对刚才 #1 推进顺序的一个直接优化                                                                                   
  
  如果你认可「先锚定 verl + Slime，再向外推广聚类」，那把 Codex 刚才的 Step 1 和 Step 2 对调一下会更顺：                 
  
  1. 先写 Slime vs verl（+ Relax 中间态）——先把社区用量最大的两大标杆坐标系立稳；                                        
  2. 再向外推广写 Miles / SkyRL → Harbor——站在 verl / Slime 坐标系上，一眼就能看明白为什么演化出独立 Trial 执行层、以及  
  Miles（偏 Slime 旁路取 verdict）和 SkyRL（偏逐轮展开 rollout_details）为何用同一个接口拿不同东西；                     
  3. 最后拿 NeMo-RL / Prime-RL / ROLL / AReaL 校验聚类完整性，定稿高度抽象的 agent-sandbox-harness-mechanism.md。
这里是Gemini的看法：你觉得和你的看法有什么共同点？然后，我们需要如何结合两者的最优部分？请你辩证地看。
````

#### 186 · 助手回复 · 2026-12-06 00:47:43

````text
**我赞成用 verl 和 Slime 作为 #1 的双锚点，再向其余框架推广。** 这也是我们上一轮已经对齐的顺序。Gemini 最有价值的补充，是把“往外看”变成了一个具体问题：**读到第三个框架时，先找它与两个锚点相同的交接，再找它多出来的边界。**

### 共同点与需要修正的地方

| 判断 | 我的意见 |
|---|---|
| **先读 verl 和 Slime** | 同意。最扎实的理由是两条固定版本路径形成了鲜明对照：verl 的 `ToolAgentLoop` 直接执行工具并回填消息；Slime 的 Harness 启动沙箱中的 Claude CLI，由 CLI 推进多轮任务。至于“社区使用量最高”，现有报告核对的是源码和提交，缺少实际采用量数据。这不影响把它们选作阅读锚点。[verl 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/verl.md) · [Slime 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/slime.md) |
| **用 Relax 检验双锚点** | 同意，而且我会把它作为第一篇最重要的第三例。按**谁启动进程**看，Relax 接近 Slime；按**能否在项目代码里追到工具执行和消息回填**看，ReTool 又接近 verl。把它简单叫作“中间态”，会丢掉这两个可独立变化的事实。[Relax 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/relax.md) |
| **把 Harbor、NeMo Gym、verifiers 归为“整次执行委托”** | 可以作为**候选分组**。在调用方这一层，它们确实都能接住整次任务或 episode；但资源归属还要分别查。比如 SkyRL 自己在 `finally` 里结束模型 session，Harbor 停止 Trial 环境。若写成“RL 框架把启动、执行和清理全部外包”，就会漏掉调用方承担的责任。[SkyRL 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/skyrl.md) · [Harbor 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/harbor.md) |
| **把 ROLL 视为请求方向的变体** | 同意。`RockTBNativeEnv.step(action)` 把本轮模型响应送回沙箱，再取 Agent 的下一次请求。这解释了**请求怎样往返**。是否值得单独成篇，要看这一方向变化是否也改变我们定位超时、结果或清理的办法。[ROLL 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/roll.md) |

另外有一个用词值得纠正：**Slime 的 Adapter 位于模型请求的实际转发路径上。** Claude CLI 把请求发给 Adapter，Adapter 再请求模型服务并回包。“旁路”用来形容它，会让读者误以为它只在一旁观察流量。

### 怎样结合两版的优点

我会把 **Gemini 的双锚点阅读顺序**和**我们已有的四问证据表**结合起来，分三轮推进：

1. **先写《Slime 与 verl：模型返回工具调用后，谁推进下一轮？》**  
   两边都从同一个 `call` 起步，画到工具结果进入下一轮为止。图下只加一个 Relax 对照：**进程由 runner 管，循环由 ReTool 脚本推进**。这篇读完，应能分别指出循环负责人、工具执行入口和结果接收方。

2. **再写《Miles 与 SkyRL：同样调用 Harbor Trial，为什么取回不同的数据？》**  
   在这里引入第二个观察层级。外层看 RL 框架提交什么、收回什么；内层看 Harbor 把 `instruction + environment + context` 交给哪个 Agent。用同一张图标出返回与清理两条线。这样解释“整次委托”时，有实际接口和字段作依据。

3. **最后用其余路径挑战分类，再决定 K。**  
   用 AReaL 检查 SDK 调用和服务 worker 是否需要分开描述；用 NeMo-RL、Prime-RL 检查整次委托是否覆盖流式结果与多层资源回收；用 ROLL 检查请求方向反转是否值得独立展开。**每增加一类，都要能更准确地回答至少一个实际问题：下一轮由谁推进？失败先查哪里？哪个资源由谁释放？** 只是换了 SDK 名称或沙箱供应商，就保留为对照表字段。

因此，**现在可以确定第一篇、第二篇要比较什么，还不必确定最终有三类还是四类。** 双锚点解决“从哪里开始读”，四问表解决“怎样公平比较”，其余七仓和 Harbor 用来发现反例。经过这三轮后，`agent-sandbox-harness-mechanism.md` 才有依据画出共同主干和真正需要分开的实现分支。
````

#### 187 · 用户 · 2026-12-06 00:49:54

````text
这个思路非常对，而且是研究多仓库机制时投入产出比最高的方法——前提是把 verl + Slime                                      
  当成「先行锚点坐标系」，而不是“非此即彼的二分类筐”。                                                                   
  ──────                                                                                                                 
  一、为什么先固定 verl 和 Slime 再向外聚类很有效？                                                                      
                                                                                                                         
  1. 社区权重最高 + 天然常落在两个端点                                                                                   
      • 在已做完的 #8 TransferQueue 里：verl（外部 transfer_queue 分区列存储）和 Slime（本地完成队列 + 分布式            
      lease）直接切出了 9 仓的两大主流簇。                                                                               
      • 在现在的 #1 Agent Harness 里，两者同样天然站在一头一尾：                                                         
          • verl 端点：框架自己持有循环，直接调 tool.execute 并追加 role="tool"；                                        
          • Slime 端点：沙箱里的外部 CLI 自己持有循环，框架通过旁路 Adapter 收模型请求，CLI 退出后再取退出码与 git_diff。
                                                                                                                         
  2. 先吃透这俩，再看其余 7 仓就能快速做「归类 + 找增量差异」                                                            
      • 不用把 10 份报告平权死记，只要问：“这个新框架相对 verl 和 Slime，哪一层是一样的？哪一层多抽了一层或改了方向？”   
  
  ──────                                                                                                                 
  二、拿 #1 实测：从 verl + Slime 向外推广后，其余仓库如何聚类？                                                         
                                                                                                                         
  基于刚核过的 10 份固定版本报告，以 verl 和 Slime 为双锚点往外扫，其余仓库会很自然地形成 「2 个基准簇 + 1 个外包层簇 + 1
  个方向变体」（属于开放式聚类，而不是硬塞进 2 个筐）：                                                                  
                                                                                                                         
   聚类形态（按结构命名，不按框架命名） │ 锚点 / 归入仓库                  │ 相对 verl / Slime 的同与异
  ──────────────────────────────────────┼──────────────────────────────────┼─────────────────────────────────────────────
   簇 A · 框架内建工具循环              │ 锚点：verl                       │ 框架直接驱动 PENDING → GENERATING →
                                        │                                  │ PROCESSING_TOOLS，自己 create / execute /
                                        │                                  │ release 工具并拼消息。
   簇 B · 外部进程 / SDK 自持循环       │ 锚点：Slime延展：Relax、AReaL    │ 循环交给外部 CLI / 子进程 /
                                        │                                  │ SDK，框架通过代理或回调旁路收流。其中
                                        │                                  │ Relax（子进程隔离但循环是透明 ReTool
                                        │                                  │ 脚本）落在 verl 和 Slime 的中间态；AReaL
                                        │                                  │ 则把这一层接到了 SDK / Agent Service。
   簇 C ·                               │ Miles / SkyRL → HarborNeMo-RL →  │ 把“启环境 + 跑 Agent +
   托管给独立执行层（超出双锚点的新演化 │ NeMo GymPrime-RL → verifiers     │ 清理环境”整体外包给独立标准执行层，RL
   簇）                                 │                                  │ 框架只提交任务并收回各自想要的交付物（Miles
                                        │                                  │ 取 verdict/trial_dir，SkyRL 额外取逐轮
                                        │                                  │ rollout_details，Prime-RL 流式收 trace
                                        │                                  │ delta）。
   特例变体 · 控制反转包装              │ ROLL（RockTBNativeEnv）          │ 沙箱里跑的仍是外部 CLI，但用 anti_call_llm
                                        │                                  │ 把请求方向反转，硬包回框架侧的 gym
                                        │                                  │ reset/step 控制流。
  ──────                                                                                                                 
  三、用好这套「双锚点推广聚类」必须守住的 2 条护栏                                                                      
                                                                                                                         
  1. 允许长出 verl / Slime 之外的新簇，不硬凑                                                                            
      • 就像上面 #1 里的 簇 C（独立执行层托管） 和 ROLL 控制反转，都不在 verl 或 Slime 的主路径里；另外在 #5             
      沙箱编排、#11 Tinker API、#15 自适应并发 等机制里，verl 或 Slime                                                   
      甚至有空白（—），遇到那些机制时要自动把锚点换成该机制的社区主力仓（如 SkyRL / Miles / Prime-RL），不机械死守。     
  2. 聚类名字按「结构边界」起，不叫“类 verl 派 / 类 Slime 派”                                                            
      • 框架半年就会互相抄作业（例如未来 verl 也可能接入 Harbor）；锚点只用来降低你的认知起步成本，最终落进              
      implementations/ 和 *-mechanism.md 的分类名必须按正交机制特征命名（循环归属、跨边界粒度、返回物、资源清理）。      
  
  ──────                                                                                                                 
  四、对刚才 #1 推进顺序的一个直接优化                                                                                   
                                                                                                                         
  如果你认可「先锚定 verl + Slime，再向外推广聚类」，那把 Codex 刚才的 Step 1 和 Step 2 对调一下会更顺：                 
                                                                                                                         
  1. 先写 Slime vs verl（+ Relax 中间态）——先把社区用量最大的两大标杆坐标系立稳；                                        
  2. 再向外推广写 Miles / SkyRL → Harbor——站在 verl / Slime 坐标系上，一眼就能看明白为什么演化出独立 Trial 执行层、以及  
  Miles（偏 Slime 旁路取 verdict）和 SkyRL（偏逐轮展开 rollout_details）为何用同一个接口拿不同东西；                     
  3. 最后拿 NeMo-RL / Prime-RL / ROLL / AReaL 校验聚类完整性，定稿高度抽象的 agent-sandbox-harness-mechanism.md。        
                                                                                                                         
  你觉得就按这个「先 verl + Slime 立基准 → 再 Harbor 外推簇 → 最后其余 4 仓校验收束」的顺序来推进 #1 吗？  
那么，按照这种方式向外推进，或者说制作对应的内容?
因为我觉得 Vero 和 Slime 比较合适，其余的都不是特别合适。或者说，它结合 harbor的我也可以理解
````

#### 188 · 助手回复 · 2026-12-06 00:50:08

````text
我建议按你的偏好收窄：**#1 的第一篇 `implementations/` 就写 verl 和 Slime。Harbor 用来回答这两个锚点之外的一个问题；其余框架先留在 `reports/`，等它们确实能解释新差异时再引入。**

verl 和 Slime 适合放在一起，是因为**从同一个 `tool_call` 出发，下一步要读的代码明显不同**。这比先判定哪几个框架属于哪一簇，更适合作为你的第一篇横向阅读材料。

## 第一篇 Terminal 草稿：模型返回工具调用后，谁推进下一轮？

拟放在 `implementations/tool-loop-ownership.md`。两张图使用同一个教学观察点：模型生成 `call`，工具返回 `4`。先看这一步在两份固定版本的源码里分别能追到哪里。

**verl · `ToolAgentLoop` 持有逐轮循环**

```text
ToolAgentLoop.run
  ├─ GENERATING
  │    └─ server_manager.generate(...) → tool_call
  ├─ PROCESSING_TOOLS
  │    └─ _call_tool(tool_call)
  │         └─ tool.execute(...) → ToolResponse("4")
  └─ append {role: "tool", content: "4"}
       └─ next model request
```

这一条路径能在 verl 里连续读完：**模型调用之后谁分派工具、谁拿到返回值、谁把 `4` 写进下一轮消息**。图中画的是 `BaseTool` 分支；函数型工具走 `tool.call(...)`。至于工具实际在本进程还是远端沙箱运行，还要看所选工具的实现。[verl · 工具执行与结果回填](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/verl.md)

**Slime · Harness 启动 CLI，CLI 持有逐轮循环**

```text
rollout → harness.run(sb, ...) → Claude CLI in sandbox

          Claude CLI ── model request ──► Adapter ──► SGLang
          Claude CLI ◄──── tool_use ───── Adapter ◄── SGLang
              │
              └─ next request with tool_result("4") ──► Adapter

CLI exits → agent_exit_code
rollout   → git_diff(workspace) → evaluation → samples
```

Slime 这里最值得看的是**两个不同的返回时刻**：工具结果 `4` 随 CLI 的下一轮请求抵达 Adapter；整个 CLI 退出后，rollout 才去工作区取 `git_diff`。源码能确认 CLI 在沙箱中启动、Adapter 位于模型请求的实际转发路径上。要把某个具体工具在 CLI 内部怎样执行也画实，还需要该工具或 CLI 的证据。[Slime · CLI 启动、工具结果与任务产物](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/slime.md)

**这篇读到一个判断就可以停：如果模型已经发出 `call`，但下一轮迟迟没开始，先去哪里查？** 在 verl，先查 `_call_tool` 是否返回、工具消息是否追加；在 Slime，先查沙箱内 CLI 的执行记录，以及带 `tool_result` 的后续请求有没有抵达 Adapter。这个差异足以支撑第一篇独立的实现对照。

## Harbor 怎样接进来

等第一篇读通，再把观察位置往外移一层：**如果 rollout 调用方连 CLI 的启动和等待也委托出去，它手里还能看到什么？**

这时再读 **Miles / SkyRL → Harbor** 就有意义了。两边都 `await trial.run()`，Miles 的示例取任务判定、指标和 `trial_dir`，SkyRL 还取逐轮 `rollout_details`。它补上的是**整次任务的委托与结果消费**，可以独立成为第二篇 `implementations/harbor-trial-handoff.md`。[Miles 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/miles.md) · [SkyRL 报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/skyrl.md)

**我建议当前只审第一篇。** 两篇是两个阅读问题，不预设行业里只有两种实现。其余报告以后用来检验：这些边界能否解释新路径，还是确实需要第三篇。当前仅在 Terminal 展示草稿，尚未创建文件。
````

#### 189 · 用户 · 2026-12-06 00:50:52

````text
好的，那么你看一下，我们是不是应该把具体的 implementation 放到一个具体的文件夹里面了？然后，放具体实现后，后续的文件夹你打算放成什么样子？
````

#### 190 · 助手回复 · 2026-12-06 00:51:03

````text
**是，现在适合在 `agent-sandbox-harness/` 下建立 `implementations/`。** 第一篇就放我们刚讨论的 Slime 与 verl 对照。**按问题命名文件**最合适：你下次打开它，是为了回答“模型返回工具调用后，谁推进下一轮？”，而逐仓的源码位置已经可以从 `reports/slime.md` 和 `reports/verl.md` 查到。

### 当前准备落地的结构

```text
mechanisms/agent-sandbox-harness/
├── README.md
├── implementations/
│   └── tool-loop-ownership.md
└── reports/
    ├── slime.md
    ├── verl.md
    ├── miles.md
    ├── skyrl.md
    ├── harbor.md
    ├── areal.md
    ├── roll.md
    ├── relax.md
    ├── nemo-rl.md
    └── prime-rl.md
```

这一步只有两处变动：

1. **新增 `implementations/tool-loop-ownership.md`**。用同一个 `call → 工具结果 4 → 下一轮请求`，先画 verl 的 `ToolAgentLoop`，再画 Slime 沙箱中的 Claude CLI。最后用一个故障问题收束：**如果工具调用已经发出、下一轮却迟迟没有开始，在两个实现里分别先查哪里？**
2. **在专题 `README.md` 增加「按实现问题阅读」入口**，链接到这篇对照。正文中的关键调用再链接回两份固定版本报告。

### 后续怎样长出来

| 什么时候 | 新增文件 | 核心问题 |
|---|---|---|
| **现在：先读透 Slime 与 verl** | `implementations/tool-loop-ownership.md` | 谁拥有逐轮循环？谁执行工具、接收观察并发起下一轮？ |
| **下一步：向 Harbor 外推** | `implementations/harbor-trial-handoff.md` | 当 rollout 委托整个 `Trial`，Miles 和 SkyRL 分别取回哪些字段？模型 session 和 Trial 环境分别由谁收尾？ |
| **两篇经你审阅，再用其余仓检验后** | `agent-sandbox-harness-mechanism.md` | 哪些交接是跨框架共同成立的？哪些责任随循环归属、委托粒度和资源所有者而变化？ |

**其余仓先留在 `reports/` 就够了。** 例如，只有当 ROLL 的 `anti_call_llm` 能说明前两篇都没讲清的请求方向或故障边界时，才值得增加第三篇 `implementations/`。因此，第一步只建一个目录、一篇横向稿；专题继续保持 `draft`，等机制主文确认后再升为 `published`。

本轮是目录预览，尚未创建文件。
````

#### 191 · 用户 · 2026-12-06 00:51:29

````text
为什么不是每个都写一篇？也就是说，SLIM 写一篇、Vero 一篇、Harber 外推一篇，其余的再写一篇。
````

#### 192 · 助手回复 · 2026-12-06 00:51:41

````text
**可以，而且按你想要的阅读节奏，我现在更推荐四篇：Slime 一篇、verl 一篇、Harbor 外推一篇、其余框架检验一篇。**

我之前把 Slime 和 verl 合成一篇，是因为 `reports/` 已经各有一份单仓报告，我优先考虑的是让你快速看到两者的差异。但你的阅读目标还有一步：**先独立读懂 Slime 的完整执行路径，再独立读懂 verl 的路径，最后才判断哪些交接相同、哪些不同。** 按这个目标，拆成两篇更合适。

### 我建议的文件夹

```text
mechanisms/agent-sandbox-harness/
├── README.md
├── implementations/
│   ├── 01-slime-sandbox-cli.md
│   ├── 02-verl-tool-agent-loop.md
│   ├── 03-harbor-trial-handoff.md
│   └── 04-cross-framework-variants.md
├── reports/
│   └── ...                            # 已有九仓 + Harbor 的固定版本报告
└── agent-sandbox-harness-mechanism.md  # 四篇审阅后再定稿
```

### 四篇分别讲什么

| 篇章 | 核心问题 | 读完后应该能说清什么 |
|---|---|---|
| **01 · Slime：沙箱里的 Claude CLI 怎样完成一次任务？** | 从 `harness.run(sb, ...)` 开始，谁启动 CLI，模型请求经过谁，工具结果怎样回到下一轮，CLI 结束后 rollout 又取走什么？ | 能画出两次不同的交付：**单轮的工具结果 `4`** 回到 CLI 的消息历史；**整次任务的工作区 diff** 在 CLI 退出后由 rollout 读取。并能指出哪一段在 Slime 源码里可见，哪一段要进入 CLI 内部才能确认。 |
| **02 · verl：框架怎样自己推进工具循环？** | 从 `ToolAgentLoop.run` 开始，模型生成 `tool_call` 后，哪段代码选择工具、执行它、回填消息并再次请求模型？ | 能沿 `generate → _call_tool → ToolResponse → role="tool" → 下一轮` 走一遍。**篇末再放 Slime / verl 的并列小图**，这时两条路径都已经读懂，对照才有意义。 |
| **03 · Harbor 外推：框架把整次 Trial 交出去后，还能观察什么？** | 从 Miles 和 SkyRL 各自的 `await trial.run()` 进入 Harbor，再跟返回路径走回来。 | 能解释为什么同一个 Trial 接口，Miles 主要消费 verdict、指标和 `trial_dir`，SkyRL 还消费逐轮 `rollout_details`；也能区分调用方关闭模型 session 和 Harbor 停止任务环境。 |
| **04 · 其余五仓：前面的理解能解释哪些实现？** | 用 Relax、AReaL、ROLL、NeMo-RL、Prime-RL 检验前面三篇建立的认识。 | 每仓重点回答一个新增问题。例如 Relax 用来辨别**谁管理进程、谁拥有循环**；ROLL 用来看**请求方向怎样反转**；NeMo-RL 和 Prime-RL 用来看**委托执行后，上层还能收到哪些流式结果**。 |

同一仓可以同时有 `reports/slime.md` 和 `implementations/01-slime-sandbox-cli.md`，因为读者使用它们的方式不同：**报告供你查证某个固定版本的函数和行号；实现篇带你沿一个任务，从入口连续读到返回。** 实现篇引用报告里的证据，把篇幅留给执行图、数据变化和失败边界。

最后有一个重要区分：**四篇是阅读编排，不代表预先判定行业有四类机制。** 先用两篇立住 Slime 和 verl 两个锚点，用 Harbor 展开一层委托，再拿其余五仓检验。到那时，才决定 `agent-sandbox-harness-mechanism.md` 的主图究竟需要画几条分支。

本轮只调整方案，未修改文件。
````

#### 193 · 用户 · 2026-12-06 00:53:19

````text
好的，那么开始吧。让我们来看一下这边的 Slimes and Sandbox，开始建立。首先先建立这几篇，然后我们再具体对应看一下。
````

#### 194 · 助手进度 · 2026-12-06 00:53:30

````text
我会按刚确认的顺序建立四篇实现讲解：Slime、verl、Miles/SkyRL → Harbor，以及其余五仓的对照。先从 Slime 的沙箱 CLI 写起，每篇都链接已有固定版本报告，并在专题 README 中加上阅读入口。
````

#### 195 · 助手回复 · 2026-12-06 00:55:18

````text
已在 `agent-sandbox-harness/implementations/` 建立四篇实现讲解，并按阅读顺序接入[专题导航](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md:11)。

1. [Slime：沙箱中的 Claude CLI](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/01-slime-sandbox-cli.md) — 分清单轮工具结果 `4`、CLI 退出码和整次任务的工作区 diff。
2. [verl：框架内的工具循环](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/02-verl-tool-agent-loop.md) — 从 `tool.execute` 追到 `role="tool"` 消息回填，篇末与 Slime 并列对照。
3. [Harbor：Miles 与 SkyRL 的 Trial 交付](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/03-harbor-trial-handoff.md) — 比较同样调用 `Trial.run()` 后，两边分别取回什么、由谁清理。
4. [其余五仓：执行边界的差异](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/04-cross-framework-variants.md) — 用 Relax、AReaL、ROLL、NeMo-RL 和 Prime-RL 检验前三篇的理解。

**现在从第一篇 Slime 开始。** 先盯住 `agent_exit_code = await harness.run(sb, ...)`：rollout 等待 CLI 退出的这段时间里，CLI 可以发出多轮模型请求。工具结果 `4` 随下一轮请求回到 Adapter；等整个 CLI 退出，rollout 才从工作区取 diff。这是第一篇最重要的两次交接。

5 项一致性测试通过，四篇引用的 10 份报告、52 个本地链接和 22 处固定提交源码行段均已核对。专题保持 `draft`，待逐篇审阅后再提炼总机制。
````

#### 196 · 用户 · 2026-12-06 01:53:57

````text
二、为什么读完这 4 篇觉得「大家都差不多」？出了什么问题？                                                              
  
  两重原因叠加在一起：                                                                                                   
  
  1. 物理本质上，大家确实都在拼「同一组 4 块积木」                                                                       
  
  任何框架干 #1 这件事，都是把这 4 块积木连起来：模型推理 + 多轮循环(Agent Loop) + 工具/沙箱 + RL                        
  收集器。如果每篇都只是顺着时间线讲“先启动谁、再调哪个函数、最后拿到返回值”，那看 10 个框架当然都长得很像。             
  
  2. 真正的结构失误：这 4 篇滑成了「按框架名分篇」，而不是「按架构分叉切」                                               
  
  把现在的目录和 transfer-queue/implementations/ 摆在一起，差距一目了然：                                                
  
  • transfer-queue/implementations/ 是按工程矛盾切的（completed-group-buffering 反压谁等谁、partitioned-sample-storage   
  怎么按列读、training-shard-transfer 谁切分片、task-leases-and-retry                                                    
  中断怎么归还），每一篇都在回答一个“不这么做就会出事”的工程选择；                                                       
  • agent-sandbox-harness/implementations/ 现在的 4 篇是：01-slime、02-verl、03-harbor、04-其余五仓——除了第 3            
  篇真正对比了 Miles vs SkyRL，另外三篇本质上是在按仓库名单把 reports/                                                   
  又展开讲了一遍，导致你只看到不同函数名，看不到真正的架构对立！                                                         
  ──────
  三、真正把 9 个框架彻底拉开的「3 道分水岭」（这才是机制的本质）                                                        
  
  只要用下面这 3 个不可兼得的工程权衡（Trade-off） 去切，原本看起来差不多的代码瞬间就泾渭分明了：                        
  
    分水岭 1（最核心）：要「复用现成最强外部 CLI」，还是「自己掌控多轮循环」？                                           
    ├─ 自己掌控循环（verl）                                                                                              
    │   └─ 好处：原生透明，直接拿 token_ids 和 tool.execute，排障一眼到底                                                
    │   └─ 代价：接不进 Claude Code / Codex 这类外部黑盒 CLI，必须自己写工具循环和 parser                                
    └─ 复用外部 CLI / SDK（Slime / Harbor / ROLL / AReaL）                                                               
        └─ 好处：零改造接入最强 Agent                                                                                    
        └─ 代价：RL 框架丢掉了循环控制权！为了把轨迹和训练接回来，被迫分化出 3 种补救架构：                              
             ① 旁路劫持代理（Slime / Miles / Relax）：改 BASE_URL 拦下每次模型请求偷录轨迹                               
             ② 反向控制反转（ROLL）：用 anti_call_llm 把主动发请求的 CLI 硬掰回 env.step(action)                         
             ③ 委托标准执行层（Miles/SkyRL → Harbor、NeMo-RL → Gym、Prime-RL → verifiers）                               
  
    分水岭 2：沙箱隔离的是「单次工具执行」，还是「整个有状态工作区 + Agent 进程」？                                      
    ├─ 工具级沙箱（verl BaseTool、Relax SandboxClient）：Agent 在外面，每次跑代码发一次 RPC 拿 stdout                    
    └─ 工作区级沙箱（Slime Sunabako/E2B、Harbor Environment、ROLL ROCK）：Agent 住在容器里改仓库，退出前才 git diff      
  
    分水岭 3：执行层交回 rollout 的是「任务判定」，还是「训练样本数据源」？                                              
    ├─ 只交任务产物/判定（Slime 取 diff+退出码、Miles 取 verdict+trial_dir），训练轨迹靠旁路代理收                       
    ├─ 直接吐出逐轮训练数据（verl AgentLoopOutput、SkyRL 强校验 rollout_details）                                        
    └─ 执行过程中就流式外吐（Prime-RL 的 trace delta）                                                                   
  
  这三刀切下去，立刻能解释你所有的困惑：                                                                                 
  
  • 为什么 verl 没看到外部沙箱？因为它在分水岭 1 选了「自控循环」、在分水岭 2 选了「工具级接口」；                       
  • 为什么 Harbor 要包一层标准 Trial？因为它在分水岭 1 选了「外部执行层托管」，把分水岭 2                                
  的工作区沙箱生命周期彻底封装掉；                                                                                       
  • 为什么 ROLL 要搞 anti_call_llm？因为它在分水岭 2 用了工作区级 ROCK 沙箱，却又想把外部 CLI 塞进框架的 env.step        
  循环里。                                                                                                               
  ──────
这里是 Gemini 给出的理解
  四、怎么处理现在的 4 篇，不需要推倒重来                                                                                
  
  这 4 篇的源码核查都很准，问题只在“缺了顶层的分水岭视角”。你有两个改法可选：                                            
  
  1. 改法 A（最省力，先出主文拔高）：保留现有的 01–04 作为单线细读材料，直接把上面这 「4 块固定积木 × 3 道分水岭权衡」   
  写进高度抽象的 agent-sandbox-harness-mechanism.md（先在 Terminal 给你审阅主图和表格），让主文承担“拉开本质区别”的职责；
  2. 改法 B（最干净，对齐 transfer-queue 体例）：把 implementations/ 从“按仓库分 4 篇”重组成按上面 3 道分水岭分的 3      
  篇真正跨仓对照页（每篇内部并排比较不同框架在同一分水岭上的取舍和排障区别），单仓顺叙留给 reports/。                    
  
  你更倾向 改法 A（现有 4 篇不动，直接用高度抽象的机制主文拉出 3 道分水岭），还是 改法 B（先把 implementations/ 重构成按 
  3 道分水岭切分）？                                                                                                     

请看一下我们应该如何进行重构。
````

#### 197 · 助手回复 · 2026-12-06 01:54:49

````text
**我推荐改法 B，但保留你当初要求的读法：每篇先读 Slime，再读 verl，然后才向其他框架推广。** 要调整的是**文章按什么问题分篇**，不是把 Slime 和 verl 两个锚点撤掉。

Gemini 指出的主要问题成立：现在的 `01-slime`、`02-verl` 很适合第一次熟悉代码，但读者翻完两篇，要自己回头拼出“同一种故障，在两边为什么要查不同位置”。不过，第 2 篇末尾已经有循环归属对照，第 3 篇已经有 Harbor 返回字段与清理责任对照；这些正是重构时最值得保留的材料。[现有四篇入口](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md:11)

### 先修正 Gemini 对“三道分水岭”的定义

我会采用这三个**观察维度**，但不会把它们写成三个“不可兼得”的选项。固定版本的源码已经给出了反例：

| 观察维度 | 我会怎样写得更准确 |
|---|---|
| **谁控制下一轮？** | verl 的 `ToolAgentLoop` 自己推进工具循环，Slime 的 Claude CLI 路径由 CLI 推进。这说明**所选路径的控制权不同**，不足以推出“verl 接不进外部 CLI”或“外部 CLI 都能零改造接入”。Slime 的 Adapter 也位于模型请求实际经过的路径上。 |
| **什么资源被隔离，活多久？** | `BaseTool.create/execute/release` 能证明 verl 管理了一个工具实例；它是否创建容器，要查具体工具。Relax 每轮可以发工具 RPC，但工具服务可以活到整个作业结束。**调用粒度与隔离资源的寿命要分别标注。** |
| **上层在什么时候拿到什么？** | Slime 一轮内能看到工具结果，CLI 退出后能取 diff，评估后还会返回训练 `samples`。Prime-RL 既能在执行中流出 trace delta，也会在结束时交回 episode head。这里最重要的是**写明调用方和时间点**，不能给一个框架只贴一种返回物标签。 |

### 我建议把 `implementations/` 重构成这三篇

```text
agent-sandbox-harness/
├── README.md
├── implementations/
│   ├── 01-loop-control-and-model-requests.md
│   ├── 02-sandbox-scope-and-lifecycle.md
│   └── 03-rollout-results-and-trace-delivery.md
└── reports/
    └── ... 既有九仓与 Harbor 的固定版本报告
```

| 新篇章 | 开篇就问这个问题 | 文内怎样对照 | 读完应当会判断什么 |
|---|---|---|---|
| **01 · 模型返回 `tool_call` 后，谁能推进下一轮？** | 模型已经给出 `call`，下一次模型请求却迟迟没有来，第一处应该查哪里？ | **Slime** 看 CLI 是否收到回复、后续 HTTP 请求是否抵达 Adapter；**verl** 看 `_call_tool` 是否返回、工具消息是否追加、状态是否回到 `GENERATING`。随后用 **Relax** 分开“谁管进程”和“谁写循环”，用 **ROLL** 展示请求方向反转。 | 能指出**下一步在哪段代码里决定**，知道该查 CLI、框架 loop，还是沙箱与 `step(action)` 的交接。 |
| **02 · 工具执行结束后，谁还持有沙箱、工作区和会话？** | 工具已经返回 `4`，此时可以释放哪些资源？哪一份工作区还必须留下来？ | **Slime** 要等 CLI 结束并取出 diff 后才离开沙箱上下文；**verl** 可在单次调用的 `finally` 中释放已创建的工具实例。再用 **Relax** 的空 `SandboxClient.close()` 和 **SkyRL/Harbor** 分别关闭模型 session、Trial 环境的路径检验这个区别。 | 能把**工具调用结束、Agent 进程退出、任务环境回收**标成不同的事件，超时时也能找到相应负责人。 |
| **03 · 一轮结束、任务结束、训练消费，各自交回什么？** | 同样写着 `await trial.run()`，为什么一边能用 verdict 收尾，另一边还要等逐轮数据？ | 先用 **Slime** 区分 `tool_result → diff → samples`，用 **verl** 区分 `ToolResponse → AgentLoopOutput`；再以 **Miles/SkyRL → Harbor** 为主图，比较 `TrialResult` 的两个消费方。最后用 **NeMo-RL、Prime-RL** 补充按行返回和执行中流式交付。 | 能判断**“没有结果”究竟是缺工具观察、缺任务判定，还是缺训练所需数据**。这一篇自然接到后面的 #14 自动化评估。 |

### 现有四篇怎么处理

**先重构第一篇，在 Terminal 审它是否真的拉开了差异。** 把现在的 01 Slime 和 02 verl 各取一张最关键的局部图，上下排列，都停在“下一轮为什么还没开始”。保留各自的固定版本链接；完整启动步骤、字段和源码行号仍可回到 `reports/` 查。

第一篇通过后，再整理后两篇：旧 03 Harbor 的**结果消费图**进新 03，**环境收尾部分**进新 02；旧 04 的五仓材料按它们真正能证明的差异分配，不为凑仓数反复出现。最后一起更新专题导航和篇间链接，再考虑写 `agent-sandbox-harness-mechanism.md`。

**我不建议现在直接选 A 写总主文。** 最好的验收不是先画出“三类”或“四类”，而是拿一个具体故障问你：**“模型已经给出工具调用，但下一轮没来。在 Slime 和 verl 中，你会分别打开哪个函数或哪份日志？”** 如果重构后的第一篇让你不用翻两份报告就能回答，那么 `implementations/` 这一层就真正有价值了。

本轮仅给出重构方案，未修改文件。
````

#### 198 · 用户 · 2026-12-06 01:55:54

````text
三、真正把 9 个框架彻底拉开的「3 道分水岭」（这才是机制的本质）                                                        
  
  只要用下面这 3 个不可兼得的工程权衡（Trade-off） 去切，原本看起来差不多的代码瞬间就泾渭分明了：                        
  
    分水岭 1（最核心）：要「复用现成最强外部 CLI」，还是「自己掌控多轮循环」？                                           
    ├─ 自己掌控循环（verl）                                                                                              
    │   └─ 好处：原生透明，直接拿 token_ids 和 tool.execute，排障一眼到底                                                
    │   └─ 代价：接不进 Claude Code / Codex 这类外部黑盒 CLI，必须自己写工具循环和 parser                                
    └─ 复用外部 CLI / SDK（Slime / Harbor / ROLL / AReaL）                                                               
        └─ 好处：零改造接入最强 Agent                                                                                    
        └─ 代价：RL 框架丢掉了循环控制权！为了把轨迹和训练接回来，被迫分化出 3 种补救架构：                              
             ① 旁路劫持代理（Slime / Miles / Relax）：改 BASE_URL 拦下每次模型请求偷录轨迹                               
             ② 反向控制反转（ROLL）：用 anti_call_llm 把主动发请求的 CLI 硬掰回 env.step(action)                         
             ③ 委托标准执行层（Miles/SkyRL → Harbor、NeMo-RL → Gym、Prime-RL → verifiers）                               
  
    分水岭 2：沙箱隔离的是「单次工具执行」，还是「整个有状态工作区 + Agent 进程」？                                      
    ├─ 工具级沙箱（verl BaseTool、Relax SandboxClient）：Agent 在外面，每次跑代码发一次 RPC 拿 stdout                    
    └─ 工作区级沙箱（Slime Sunabako/E2B、Harbor Environment、ROLL ROCK）：Agent 住在容器里改仓库，退出前才 git diff      
  
    分水岭 3：执行层交回 rollout 的是「任务判定」，还是「训练样本数据源」？                                              
    ├─ 只交任务产物/判定（Slime 取 diff+退出码、Miles 取 verdict+trial_dir），训练轨迹靠旁路代理收                       
    ├─ 直接吐出逐轮训练数据（verl AgentLoopOutput、SkyRL 强校验 rollout_details）                                        
    └─ 执行过程中就流式外吐（Prime-RL 的 trace delta）                                                                   
  
  这三刀切下去，立刻能解释你所有的困惑：                                                        
不是按照这种方式切换吗？
````

#### 199 · 助手回复 · 2026-12-06 01:56:14

````text
**对，你说的是按这三道工程权衡来切 `implementations/`：第一篇对比循环控制权，第二篇对比沙箱隔离范围，第三篇对比交付给 rollout 的结果。** 我上一版把标题写成了三个排障问题，弱化了你最想看到的内容：**采用一种做法，得到了什么，又要自己承担什么。** 排障问题适合放在篇末，检验读者是否读懂了取舍。

| 篇章 | 主要分叉 | 真正要讲清的取舍 |
|---|---|---|
| **01 · 复用外部 Agent，还是由框架掌控多轮循环？** | **verl** 的 `ToolAgentLoop` 直接推进生成、工具执行和消息回填；**Slime** 启动沙箱中的 Claude CLI，由 CLI 推进内部循环。 | 自持循环时，可以精确观察和干预每一步，也要维护 parser、工具协议和状态机。复用 CLI 时，可以沿用它已有的 Agent 行为，但框架需要通过模型协议入口、进程状态和任务产物找回可观测性。Slime 的 Adapter 是请求实际经过的转发点，“旁路劫持”这个说法会把图画错。 |
| **02 · 隔离单次工具执行，还是隔离整个有状态工作区？** | **Relax ReTool** 可以把一次代码执行发给工具服务；**Slime** 把 CLI 和任务工作区置于沙箱中，任务结束前还要取出代码 diff。 | 按工具调用划边界，框架能清楚跟踪一次输入和观察，但跨轮状态要另有归属。按工作区划边界，Agent 可以连续读写同一环境，但超时、产物提取和环境回收必须协调。**verl 的 `BaseTool` 能证明工具实例有 `create/execute/release` 生命周期；是否真的隔离在沙箱里，要查所选工具。** |
| **03 · 交付任务判定，还是交付训练所需的逐轮数据？** | 最有辨识度的是 **Miles 与 SkyRL**：都等待 Harbor 的 `Trial.run()`，Miles 的适配层主要取 verdict、指标和 `trial_dir`；SkyRL 还要取 `rollout_details`，才能按模型轮次展开。 | 只需要判分时，接口可以较小；需要训练时，还要约定每轮数据怎样关联到任务、何时算完整。**流式还是结束后交付**是这一篇里的第二个维度：Prime-RL 可以边运行边发 trace delta，最后再返回 episode head。 |

我会保留你提出的 **代理转发、反向请求、Trial 委托**，作为第一篇从 Slime 和 verl 向外扩展的三条路径。这里只需注意：它们可以嵌套。例如 Miles 在外层委托 Harbor，Harbor 所选的 CLI 在内层仍可以通过模型代理发送请求。

因此，**三道分水岭是三把用来比较同一实现的尺子，不是把九个框架只分成三个互斥的筐。** Slime 就能同时落在三个位置：**复用外部 CLI｜隔离整个工作区｜单轮收工具观察，任务结束取 diff，评分后交回 samples**。把这三层放在一起，正好能解释为什么只看 `harness.run()` 的返回值会漏掉训练数据的来路。

所以最终应该是：**三篇按权衡命名，每篇先用 Slime 和 verl 建基准，再用最能说明该权衡的其他框架对照。** 这才是你要的切法。本轮未修改文件。
````

#### 200 · 用户 · 2026-12-06 01:58:26

````text
为什么不直接按这种方式来区分，然后生成对应的三种实现的分水岭查看？
````

#### 201 · 助手进度 · 2026-12-06 01:58:43

````text
可以直接按这三道分水岭写。我会生成三篇横向对照，分别讲循环控制权、沙箱隔离范围、rollout 的交付物。每篇都用源码说明两边的收益、代价和适用条件，原有四篇保留作单条路径的细读入口。
````

#### 202 · 助手回复 · 2026-12-06 01:59:52

````text
### Active task

The user wants the `#1 Agent Harness` materials organized by **three engineering trade-offs** so they can see architectural differences. They asked “为什么不直接按这种方式来区分，然后生成对应的三种实现的分水岭查看？” I began implementing and told them I would make the three new pages the primary reading route, retain the existing four for optional close reading, and keep the topic in `draft`.

### Workspace and constraints

- Repository: `/home/fredkeira/projects/dextermayhewjd.github.io`
- Topic: `00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/`
- Use Chinese teaching prose with concrete trade-offs, fixed versions, and diagrams. ASCII diagram alignment blocks should contain ASCII labels, with Chinese explanations outside.
- Only local Markdown for this task. Do not touch Hugo, mark personal progress, create `agent-sandbox-harness-mechanism.md`, change `topic_status`, or delete the existing four pages. No commit or external publication requested.
- Distinguish **three comparative axes** from three mutually exclusive framework clusters. Compare specific fixed-version paths. Slime and verl are the reading anchors, not a market share ranking.

### Completed this turn

Read existing navigation, four implementation walkthroughs, and fixed-version reports. Checked actual upstream source for an especially useful example: at verl `1d367a4f…`, the tutorial `examples/tutorial/agent_loop_get_started/sandbox.py` defines `SandboxTool(BaseTool)`, posts code to `sandbox_fusion_url` and returns `ToolResponse`, so there is direct evidence of per-call remote execution **in the tutorial**, while `BaseTool` itself does not prove a fresh container per call.

Created these **three complete Markdown files** under `implementations/` with readable diagrams, trade-off tables, failure scenarios, cross-framework comparisons and links to pinned source and existing reports:

1. `loop-control-and-model-routing.md` — framework-owned tool loop vs external Agent; Slime, verl, Relax, ROLL, AReaL and Harbor delegation; benefits/costs and where to inspect a missing round.
2. `sandbox-scope-and-lifecycle.md` — request-scoped tool interface vs task workspace; distinguishes instance, process group, tool-service and sandbox lifetimes. Slime diff before cleanup, verl SandboxTool, Relax no-op client close, Harbor/SkyRL ownership and ROLL cleanup.
3. `rollout-results-and-trace-delivery.md` — observation vs verdict/artifact vs training data, independently distinguishing timing; Miles/SkyRL TrialResult differences, Slime/verl returns, Prime-RL trace delta vs final episode head, NeMo-RL per-completed-row streaming.

These were added successfully via `tools.apply_patch`. No existing file has yet been changed during this active turn.

### Remaining steps

1. **Update the topic `README.md`**. Before the existing “按实现问题阅读” four-page table, introduce a primary section e.g. “按三道分水岭阅读”, with a table of the three newly created files, what alternatives they compare, and the practical decision. Retitle the original four-item section “沿单仓调用链细读” or similar, ideally compact/disclose it, preserve all existing links. Keep the nine-plus-Harbor report index, `draft` registry and existing evidence intact.
2. **Validate**:
   - Run `python3 -B -m unittest discover -s tests -p 'test_post_training_reading_list.py' -v` (previously 5 tests passing).
   - Run standalone check of the 3 pages and updated topic README: resolve all relative links, ensure internal anchors exist when applicable, check next/previous navigation and all 3 primary entries. Validate new pinned GitHub `blob/<sha>/...#Lx-Ly` ranges against `git show <sha>:<file>` in `/home/fredkeira/projects/{slime,verl,SkyRL,...}`. Optionally render with installed `markdown_it` and `bs4` to ensure diagrams/tables render. Previous pilot-specific `/tmp/.../verify.py` assumed no `implementations/`, so use a fresh one-off check or independent verifier. Do not change tests needlessly.
3. **Final response** in Chinese: link the 3 pages and navigation, concisely explain the dimensions are concurrent (e.g. same framework has different answers to all three), and verify test outcomes. Confirm old four remain secondary, no final abstract/published transition.

### Key conceptual guardrails

- Slime Adapter is on the actual model request/response path, not a “旁路劫持” or a tool executor. External CLI can require integration.
- verl’s known `ToolAgentLoop` illustrates internal loop control, not an inability to support external CLI; tool-instance lifecycle does not itself establish remote isolation.
- Miles/SkyRL use different Harbor versions and consume different results. Delegation can nest CLI execution and doesn't offload all caller-side resource cleanup.
- Slime returns tool observations during CLI execution, takes `agent_exit_code` and `git_diff` afterward, and ultimately returns training `samples`; streaming vs final payload are independent axes.
- All changes should remain scoped to the three new docs plus the topic README.
````

#### 203 · 助手进度 · 2026-12-06 01:59:56

````text
我会把三道分水岭放到专题首页的首要阅读位置，再核对三篇对照页的源码引用和跳转。这样从同一个 Slime 或 verl 示例出发，就能分别看清谁控制下一轮、沙箱隔离什么，以及 rollout 收到什么。
````

#### 204 · 助手回复 · 2026-12-06 02:00:23

````text
可以直接按这三道分水岭切。原来的四篇方便追踪某个框架的调用链，但要回答“同一个工程问题，各家怎样取舍”，读者得自己来回翻页。现在已经把三篇跨仓对照设为专题的首要阅读入口。[Agent Harness 专题导航](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md:11)

| 分水岭 | 放在一起看，差别在哪里？ | 对照页 |
| --- | --- | --- |
| **一 · 谁决定下一轮？** | Slime 的 Claude CLI 拿到工具结果后发起下一次模型请求。verl 的 `ToolAgentLoop` 自己分派工具、回填消息并决定是否继续生成。想改“工具返回以后做什么”，两边要找的代码不同。 | [循环控制权与模型请求](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/loop-control-and-model-routing.md) |
| **二 · 沙箱隔离什么，保留多久？** | verl 教程里的 `SandboxTool` 每次提交代码、取回输出，远端容器寿命要查服务端。Slime 的 SWE 任务需要跨轮保留同一工作区，CLI 退出后还得先取 diff，才能释放沙箱。 | [隔离范围与资源回收](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/sandbox-scope-and-lifecycle.md) |
| **三 · rollout 收到什么，何时收到？** | Miles 和 SkyRL 各自调用固定版本的 Harbor Trial。Miles 取任务判定和结果目录。SkyRL 即使已有 reward，还要检查逐轮记录和首轮的 completion token IDs，才把这次尝试标为成功。 | [任务结果与训练轨迹交付](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/rollout-results-and-trace-delivery.md) |

**三道分水岭可以同时用在同一个实现上。** 例如 Slime 的 SWE 训练路径，三个答案依次是 **CLI 控制循环 → 工作区跨轮保留 → diff 用于评分，最终交回训练样本**。这样既能看见 Slime 和 verl 从哪里开始不同，也能解释为什么同样接入 Harbor，Miles 和 SkyRL 对“任务完成”的要求仍有差异。

原四篇保留为调用链细读入口，专题仍为 `draft`。本次完成静态核查，5 项阅读清单测试全部通过，首页与三篇新文的 53 个本地链接、其中 6 个锚点，以及 5 处固定提交源码行段均已核对。
````

#### 205 · 用户 · 2026-12-06 02:04:53

````text
00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md
  全部通读了一遍——源码事实几乎全对（甚至还新挖出了 verl 教程里 SandboxTool 调 sandbox_fusion_url                         
  的一手证据），但你觉得“奇奇怪怪、难理解”，100% 是呈现方式出了 4 个具体问题。                                           
  ──────
  一、到底怪在哪里？（4 个直击痛点的呈现问题）                                                                           
  
  1. 满篇「审计免责腔」，只说“不能推出什么”，不直接说透“为什么被迫这么设计”                                              
  
  你读着别扭，很大程度是因为 Codex 把写给审计员看的免责声明写成了教学正文：                                              
  
  •
  00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/loop-control-and-model-rout
  ing.md:23-26 讲 Slime vs verl 的取舍时，只平铺直叙写“要维护协议翻译 / 工具 schema                                      
  要明确实现”，完全没用人话点破那把最痛的刀：选 verl 就接不进现成 Claude Code / Codex；选 Slime 复用外部                 
  CLI，框架就丢掉了循环控制权，所以后面才被迫衍生出 Proxy 劫持、anti_call_llm 和 Harbor 外包三种补救方案。               
  • 三篇里反复穿插防御性句子，如：“仅看到一次 RPC                                                                        
  无法判断后端是否每次新建容器”、“这条适配函数的返回字段本身不足以重建每一轮                                             
  token”、“判断谁能改下一轮时，应查持有这段决策的代码；进程位置只告诉你去哪里观察它”。每句话在法律上都 100%              
  严谨，但每隔两行就被打断一次，脑子根本建不出直觉模型。                                                                 
  
  2. 开头先抛晦涩的排障假设，而不是先给「一句大白话的矛盾骨架」                                                          
  
  • 我在聊天里写给你看时，是先立矛盾（要 A 就得牺牲 B）→ 再给树状因果分支 → 最后放框架名；                               
  • Codex 这三篇是反着写的：开头先扔一个局部断点假设（如“工具已返回                                                      
  4，下一轮还没开始，五者的寿命可以不同”），紧接着堆满具体类名和行号，读完一整页你还在拼“这几个词到底谁和谁是对立面”。   
  
  3. ASCII 图画的是「扁平文本行」，没有画出「空间边界框」                                                                
  
  以                                                                                                                     
  00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/sandbox-scope-and-lifecycle
  .md:7-12 为例，现在的图长这样：                                                                                        
  
    Tool request     loop -> execute(call) -> observation -> loop
    Tool service     [---------- may serve many calls / episodes ----------]
    Task workspace   [ prepare | launch CLI | call | next turn | take diff ] -> close
  
  看这张图，你根本感受不到“沙箱到底框住了谁、Agent 住在容器里面还是外面”。如果换成带物理边界框的空间对比图，3            
  秒钟就看懂了：                                                                                                         
  
    【方式 A · 工具级沙箱（verl / Relax）】             【方式 B · 工作区级沙箱（Slime / Harbor / ROLL）】               
      ┌─ RL 框架 / Agent ──┐      ┌─ 远端执行服务 ─┐      ┌─ RL 框架 ────┐     ┌─ 沙箱容器（有状态仓库）─────┐           
      │ Agent Loop         ├─RPC─►│ 跑一段代码      │      │ 启动并等待   ├────►│ Agent CLI ◄─► 本地改代码   │           
      │ (存多轮对话历史)    │◄─输出┤ (用完即返)      │      │ 退出前取diff │◄────┤ (Agent 住在容器里直到结束) │          
      └────────────────────┘      └────────────────┘      └──────────────┘     └────────────────────────────┘            
  
  4. 目录出现「三层套娃」，同一个框架要被重复讲三遍                                                                      
  
  看现在的 00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md:11-34 和                
  implementations/ 目录，里面同时并存了：                                                                                
  
  • 3 篇按分水岭写的（loop-control...、sandbox-scope...、rollout-results...）                                            
  • 4 篇按仓库名写的（01-slime、02-verl、03-harbor、04-cross-framework-variants）                                        
  • 10 份固定版本源码报告（reports/*.md）                                                                                
  
  读者点进 README.md 看到三张大表、17 个文件，同一个 Slime / verl / Harbor 在三层里反复拆开重讲，定位变模糊了。          
  ──────
  二、好懂的呈现方式应该长什么样？（4 段式固定模板）                                                                     
  
  如果你希望每篇分水岭读起来像刚才聊天的解释一样一眼通透、又不丢源码严谨性，只需要把写作结构反过来，严格按这 4 段排：    
  
    1. 【一句话矛盾】（大白话，不出现任何类名）                                                                          
       例：“想直接训现成 Claude CLI，框架就会丢掉循环控制权；想完全掌控循环，就接不进现成 CLI。”                         
  
    2. 【一张带空间边界框的对比图】（一眼看出谁包着谁、箭头方向有何不同）                                                
  
    3. 【因果权衡表】（按「选择 / 换来什么 / 必须吞下什么代价 / 谁选了它、怎么补救」四列，写透“被迫演化”的因果链）       
  
    4. 【源码锚点与证据边界】（统一收在文末！）                                                                          
       把固定 commit 行号、清理表和“不能由此推出……”这类严谨限定统一放到底部核查区，绝不插在前面打断理解流。              
  ──────
  三、给你的下一步建议                                                                                                   
  
  1. 先把「三层套娃」减成清晰的两层：既然已经决定用三道分水岭做 implementations/，就没必要同时保留 01–04 这 4            
  篇按仓库顺叙的中间层（它们里的有效代码细节 reports/ 里全都有，只保留 03-harbor-trial-handoff                           
  里的精华并入分水岭三即可）。这样结构回归极简：3 篇分水岭（implementations/） + 10 份实证（reports/） + 最终 1          
  篇总抽象（agent-sandbox-harness-mechanism.md）。                                                                       
  2. 用上面的「4 段式模板」重写呈现方式（把大白话因果权衡放前面，带边界框画图，把审计免责句全收到文末）。                
  
  要不要我现在先直接在 Terminal 里，拿分水岭一（或分水岭二）按这套 4                                                     
  段式模板改写一份示范稿给你对比手感，看看是不是立刻好懂多了？
````

#### 206 · 助手回复 · 2026-12-06 02:05:07

````text
我会先选**分水岭二**做终端示范，因为它最适合用一张图讲清楚。读者只要找到 **Agent 在框里还是框外、上一轮改的文件留在哪里**，就能理解两种实现为什么长得不同。

## 分水岭二 · 沙箱里只跑一次工具，还是住着整个 Agent？

### 1. 一句话矛盾

**下一轮只需要上一步的答案，沙箱把答案传回来就够了。下一轮还要接着改上一步的文件，那份工作区就得留着，直到任务结束、改动被取出来。**

### 2. 把沙箱的边界画出来

**A · verl 教程里的工具调用。** 模型要算 `2 + 2`。Agent 在框外保存对话，把代码发给工具服务，拿到 `4` 就能继续下一轮。

```text
+-----------------------+                 +-----------------------+
| Agent loop            | -- code ----->  | Tool service          |
|                       |                 |                       |
| Conversation history  | <-- "4" ------  | Execute code          |
+-----------------------+                 +-----------------------+
```

**B · Slime 的修代码任务。** 第一轮改了 `app.py`，第二轮要测试刚改的版本。Claude CLI 和仓库都在任务沙箱里。CLI 退出后，外层 rollout 还要从这个工作区取出 diff，才能释放沙箱。

```text
+-----------------------+                 +----------------------------+
| Rollout               | -- launch --->  | Task sandbox               |
|                       |                 |                            |
| Wait for CLI to exit  |                 | Claude CLI                 |
|                       |                 |    |                       |
|                       |                 |    v                       |
|                       |                 | Git workspace              |
|                       |                 |   turn 1: edit app.py      |
|                       |                 |   turn 2: test app.py      |
| Read diff, then close | <-- diff -----  |                            |
+-----------------------+                 +----------------------------+
```

把两张图里的沙箱都在第一轮结束后关掉，差异就出来了。A 中，如果 `4` 已经回到对话，下一轮仍能使用它。B 中，如果工作区随沙箱一起销毁，第二轮就失去了刚改过的 `app.py`。**决定沙箱要活多久的是下一轮要用什么。**

### 3. 两种选择各自换来了什么？

| 选择 | 换来什么 | 必须承担什么 | 谁这样做、怎样处理 |
| --- | --- | --- | --- |
| 每次把代码交给工具服务 | Agent 可以拿着返回值继续对话，执行服务可以独立部署 | 如果下一轮需要上轮生成的文件，接口还得能找回它。只传回 stdout，只解决了“答案是什么” | verl 教程把 stdout 和 stderr 收成工具观察，交回框架里的循环 |
| 为整项任务保留一个工作区 | Agent 可以连续执行“改文件 → 跑测试 → 再修”，每一轮都能看到此前的改动 | 等模型回复时工作区仍占资源。任务收尾也有先后，提前销毁就会丢掉补丁 | Slime 在 CLI 退出后读取 Git diff，再退出沙箱上下文，随后用 diff 评估任务 |

### 4. 回源码核对两个动作

- **verl 看一次请求究竟带出、带回什么。** 教程的 `SandboxTool` 向 `sandbox_fusion_url` 提交代码，读取 stdout 和 stderr，再包装为 `ToolResponse`。这里确定的是工具请求的粒度。远端是否为每次请求新建容器，要看工具服务自身的实现。[HTTP 请求与回包](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/examples/tutorial/agent_loop_get_started/sandbox.py#L28-L45) · [返回工具观察](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/examples/tutorial/agent_loop_get_started/sandbox.py#L51-L69)
- **Slime 看 `git_diff` 写在哪一层缩进。** `harness.run` 和 `swe.git_diff` 都在同一个沙箱 `async with` 内，`swe.run_evaluation` 已经在外面。这个缩进直接给出了收尾顺序：**CLI 退出 → 取补丁 → 释放沙箱 → 用补丁评分**。[工作区准备、运行、取 diff 与评估](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L281-L307) · [沙箱上下文的清理入口](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L157-L165)

我赞成把三篇都改成这种读法。**分水岭一也要把代价说透，但要说准**：如果要原样复用 Claude CLI 的工具行为，那么“工具返回后下一步做什么”由 CLI 决定；如果实验恰好要修改这条决策，verl 的框架内循环提供了直接修改的位置。这样已经讲清了工程取舍，无须断言整个 verl 都接不进外部 CLI。

这次是终端示范稿，仓库文件尚未改动。
````

#### 207 · 用户 · 2026-12-06 02:14:22

````text
你看一下现在这里的内容是不是好了很多，比如当前的 Loop Control and Mode Routing 的 MD 部分。
````

#### 208 · 助手进度 · 2026-12-06 02:14:28

````text
我会用 `code-reading-chapter` 的阅读视角通读当前 Markdown，重点看第一张图能否讲清谁决定下一轮，以及后面的源码例子是否支撑这个判断。
````

#### 209 · 助手回复 · 2026-12-06 02:14:38

````text
是，当前这篇 **Loop Control and Model Routing 明显比上一版好读**。最值得保留的是“工具已经返回 `4`，谁来发起下一轮”这个例子。读者可以沿同一个结果看出差别：在 verl，`ToolAgentLoop` 把 `4` 写回消息，再决定是否继续生成；在 Slime，Claude CLI 拿到 `4` 后发起下一次模型请求。后面的排障也因此讲得通了：同样是下一轮迟迟没来，verl 查状态机，Slime 查 CLI 与 Adapter 之间的请求。固定版本依据收在文末，读这一段时不用来回跳转。[当前对照图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/loop-control-and-model-routing.md:14) · [排障对照](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/loop-control-and-model-routing.md:60)

我会保留现在的四段结构，修三处会影响理解的表述。

1. **开头把取舍说得太绝对。** “接不进现成外部 CLI”把一条具体实现扩大成了整个框架的能力限制。首页的“谁决定下一轮”其实更准。正文可以直接写成：“沿用 Claude CLI 自带的循环，工具返回后由 CLI 决定下一步。要在框架里改这条规则，就要让这一步经过框架自己的循环，verl 的 `ToolAgentLoop` 展示了这种做法。”这样既点出了取舍，也说清了工程师究竟能改哪里。[当前开头](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/loop-control-and-model-routing.md:5)

2. **Slime 图里的“旁路偷录”会让人把箭头看反。** Claude CLI 把 `ANTHROPIC_BASE_URL` 指向 Adapter，模型请求和回复都经过它。图上最值得补的一条箭头是 **`CLI → 下一轮请求（带 tool_result="4"）→ Adapter`**。这样读者能同时看清两件事：CLI 决定何时继续，Adapter 能看到继续时发来的内容。[Slime 图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/loop-control-and-model-routing.md:30) · [固定版本报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/slime.md)

3. **把 B1、B2、B3 的层级关系提前讲出来。** Slime 的代理和 ROLL 的 `step(action)` 讲的是**一轮模型请求怎么往返**；Miles 委托 Harbor 讲的是**整项任务交给谁运行**。两层可以同时出现。Miles 就是现成的例子：外层等待 Harbor 的 `trial.run()`，内层又可以给 Claude Code 配置模型服务入口。把这个例子放在分支图前面，读者看到 Miles 出现两次，就知道自己正在看同一任务的两个尺度。[当前分支图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/loop-control-and-model-routing.md:27) · [Miles 的两层调用](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/miles.md)

如果只改一处，我会先改 **Slime 图中 `4` 回到 Adapter 的那条箭头**。verl 那一侧已经把循环画闭合了；Slime 这边也闭合以后，读者直接看图就能回答本篇标题。
````

#### 210 · 用户 · 2026-12-06 02:22:50

````text
那么，你再看一下当前的 Loop Control and Mode Routing 还有什么问题吗？现在应该修改过来了。
````

#### 211 · 助手进度 · 2026-12-06 02:22:54

````text
我会重新打开当前文件，逐项核对上次提到的三处，再看图、正文和源码报告是否讲的是同一条路径。
````

#### 212 · 助手回复 · 2026-12-06 02:23:06

````text
是，上次指出的三处都改到了。开头现在直接问“工具返回 `4` 后，谁决定下一轮”，Slime 图补出了 CLI 带 `4` 再次请求 Adapter 的箭头，Miles 的例子也在图前解释了单轮请求怎样嵌在整次 Harbor Trial 里。**作为 Slime 与 verl 的对照，这篇已经讲清楚了。** [当前正文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/loop-control-and-model-routing.md:5)

剩下两处值得修，都出在把具体案例推广到其他仓库时。

1. **B1 的图画的是 Slime，标题和表格却让人以为几家都走同一条链。** `Claude CLI → Adapter → SGLang` 可以直接标成“以 Slime 为例”。Relax 的循环在仓内的 ReTool 脚本里。AReaL 的训练示例则把模型 client 交给 SDK 的 `model_provider`，由 `OpenAIRunner.run()` 推进循环。它们共同回答了“谁决定下一轮”，具体的模型接入方式各有不同。建议保留 Slime 图，把 Relax 和 AReaL 放在图下用一句话对照。[当前 B1 表格](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/loop-control-and-model-routing.md:58) · [AReaL 固定提交源码](https://github.com/areal-project/AReaL/blob/298412a40f5b84ae6b2042987e81777e6dd0f284/examples/openai_agents/train_agents.py#L33-L45)

2. **B3 的“等结束收结果 / delta”把两种交付时机合在了一起。** Miles 等 `trial.run()` 返回后读取结果。Prime-RL 在 `run_slot()` 尚未结束时就能发送 trace delta。表里“清理都交给执行层”也说得过满，SkyRL 自己就在 `finally` 中关闭模型 session。这里写成 **“外层提交整项任务，执行层推进 Agent；外层按接口接收事件或最终结果，并清理自己持有的资源”**，就能同时解释这几条路径。[当前 B3 图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/loop-control-and-model-routing.md:44) · [Prime-RL 的运行中回调](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/env/worker.py#L329-L342) · [SkyRL 的会话清理](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L445-L446)

我的判断是**保留现在的标题、四段结构和 Slime／verl 主图**。把 B1 的图注明具体配方，把 B3 的事件时机和清理归属写准，这篇就可以作为第一道分水岭的阅读入口。
````

<a id="sandbox"></a>

### 沙箱框住谁，Adapter、工作区和工具实例活多久

#### 213 · 用户 · 2026-12-06 02:25:01

````text
好的，那我们再来看一下这里的分水 022 吧。沙箱框柱是一次调用还是整个工作区？这里我有点不太理解。我以为沙箱框柱，就是把对应的 agent 直接放在沙箱里面的话，那么它只是执行一次，只是把对应的需求发给了 sg run，然后在最后停止环境的时候才取出。但是中间这里的分水 022 的部分是不是漏掉了对应的 adapter？比如说 Slime 里面它有对应的一个 adapter，那些 adapter 是用来作为一个 state，会用来收集对应的轨迹和数据的，并且生成最后的 sample。
````

#### 214 · 助手进度 · 2026-12-06 02:25:05

````text
我会对照分水岭二的图和 Slime 固定版本的调用链，核清三件事：CLI 启动几次、每轮模型请求经过谁，以及任务结束时 diff 和训练样本分别从哪里取。
````

#### 215 · 助手回复 · 2026-12-06 02:25:51

````text
是，原来分水岭二的图漏画了 Slime 的 Adapter。你的理解里要分清两个“一次”：**rollout 启动一次 Claude CLI，等待它完成一项任务；这一次 CLI 运行里，可以向 SGLang 发起多轮模型请求。** 我已经把 Adapter 和两轮请求补进图里。[分水岭二 · 修订后的图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/sandbox-scope-and-lifecycle.md:23)

拿工具返回 `4` 的例子看，**两轮用的是同一个 CLI、同一个工作区、同一个 `session_id`**。第一轮，CLI 经 Adapter 问模型，SGLang 返回工具调用。CLI 拿到工具结果 `4` 后，带着它再次请求 Adapter，才有第二轮生成。整个过程中，外层 rollout 一直等在同一次 `await harness.run(...)` 上。[Slime 两轮调用图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/01-slime-sandbox-cli.md)

你记得 Adapter 会收轨迹、最后生成 sample，这个方向是对的。具体要看**两份状态分别留在哪里**：

| 位置 | 运行中留下什么 | 结束时怎么用 |
| --- | --- | --- |
| **沙箱里的 Git 工作区** | CLI 各轮修改过的文件，下一轮还能继续改、继续测 | CLI 退出后，rollout **趁沙箱还在**取出 diff，随后释放沙箱，用 diff 评估得到 reward |
| **沙箱外的 Adapter** | Adapter 用 `session_id` 关联请求。`Session` 保存采样配置和提示前缀，`TrajectoryManager` 记录各轮模型交互 | 得到 reward 后，rollout 调 `adapter.finish_session(...)`，用轨迹、`base_sample` 和 reward 导出训练样本列表 |

所以，**分水岭二问的是哪部分执行需要跨轮保留**。verl 教程里，一次跨过工具服务边界的是一段待执行代码，返回值交回框外的 Agent。Slime 这里，沙箱承载整项任务的 CLI 和工作区，而每一轮模型请求都会跨出沙箱，经过 Adapter。这样也就解释了为什么**沙箱已经释放，训练样本仍然能导出**。[逐轮轨迹记录](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/adapters/common.py#L438-L473) · [样本导出](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/adapters/common.py#L314-L345)
````

#### 216 · 用户 · 2026-12-06 02:28:29

````text
──────
  一、Codex 重构后的图：好在哪，偏在哪？                                                                                 
  
  看当前的                                                                                                               
  00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/sandbox-scope-and-lifecycle
  .md:16-38：                                                                                                            
  
  • 真正加分的地方（1 处）：第 35–37                                                                                     
  行点透了一个非常关键的事实——状态分两处存：代码改动留在沙箱内，模型会话轨迹留在沙箱外（Adapter），所以销毁沙箱后轨迹并不
  会丢，会丢的只有还没取出来的 git diff。                                                                                
  • 明显变弱、甚至偏题的地方（3 处）：                                                                                   
      1. 图 B 重画了分水岭一，却把分水岭二的终点画丢了：L26–32 花了整张图重画 CLI → Adapter → SGLang                     
      两轮往返（和分水岭一的 B1 高度重复），反而没画出“退出前取 diff →                                                   
      最后释放沙箱”这两步最核心的寿命终点，被迫退化成图下文字。                                                          
      2. 图 A 把“寿命陷阱”砍没了：L19–20 缩成两行简单箭头，图上完全看不出「客户端 release 工具对象 ≠ 远端容器已销毁」。  
      3. 开始轻微越界到 #3 和分水岭三：L29–37 展开了 Session 的采样配置/上下文预算/提示前缀、TrajectoryManager.          
      record_turn 和 finish_session 导出 list[Sample]——在分水岭二里讲太深容易冲淡“沙箱隔离与寿命”主线。                  
  
  ──────
  二、融合两家长处的最优版图（不重复分水岭一，又保住 Codex 的洞察）                                                      
  
  以我原来的左右寿命对比图为主干，把 Codex「沙箱内留代码改动、沙箱外留会话轨迹」的亮点直接标在盒子标题和底部一句话里：   
  
    【路线 A · 工具级沙箱（verl SandboxTool · Relax ReTool）】                                                           
      ┌─ RL 框架 / Agent 进程 ─┐   一次一段代码   ┌─ 远端工具服务 ────┐                                                  
      │ 保存多轮 messages      ├──── RPC ────────►│ 执行 → stdout     │                                                  
      │ 工具对象 create/release│◄─── 输出 ────────┤ （容器寿命归服务端）│                                                
      └────────────────────────┘                  └───────────────────┘
      寿命关键点：release 的是客户端工具对象，不等于远端容器已销毁                                                       
  
    【路线 B · 工作区级沙箱（Slime SWE · Harbor Trial · ROLL ROCK）】                                                    
      ┌─ RL 框架（沙箱外留会话轨迹）┐  启动并等待  ┌─ 沙箱容器（沙箱内留代码改动）┐                                      
      │ 1. rollout / Trial 启动     ├─────────────►│ Agent CLI ◄──► 多轮改代码测试│                                      
      │ 2. CLI 退出：先取 diff!     │◄── 产物 ─────┤ （同一次运行复用同一份仓库） │                                      
      │ 3. 最后离开上下文/删环境    ├── 删除环境 ─►│ 销毁容器                     │                                      
      └─────────────────────────────┘              └──────────────────────────────┘
      寿命关键点：轨迹记在沙箱外，但代码改动只在沙箱内；先删箱再取 diff 会丢评分输入                                     
  
  图下只需要补 2 行精炼说明（保留 Codex 刚补好的源码锚点放进文末折叠区），既不重画分水岭一的两轮代理箭头，也不展开       
  TrajectoryManager 细节，一图同时讲清“框住谁 + 寿命终点 + 为什么删箱前必须取 diff”。                                    
  
  要不要我同时把：                                                                                                       
  
  1.
  00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/loop-control-and-model-rout
  ing.md 里 Codex 刚才指出的 2 处精修，和                                                                                
  2.
  00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/sandbox-scope-and-lifecycle
  .md 的这张融合版主图                                                                                                   
  
  一起收口更新好？             
这里是 Gemina 的意见，看一下你觉得这个 Gemina 的意见怎么样。
````

#### 217 · 助手进度 · 2026-12-06 02:28:33

````text
我会对照现在的两篇 Markdown，看 Gemini 指出的偏题是否还在，也核对它建议的新图里哪些标签只适用于 Slime 或 verl 的具体实现。
````

#### 218 · 助手回复 · 2026-12-06 02:28:41

````text
我赞成 Gemini 把分水岭二的主图拉回**资源寿命**。上一轮你指出漏了 Adapter，这个问题确实存在；我补图时把每轮模型请求都画了进去，却把 **CLI 退出 → 取 diff → 释放沙箱** 留在了图下。结果是读者能从图上看懂模型怎么调用，却看不出**沙箱最早什么时候可以关**。这是 Gemini 判断最准的地方。[当前分水岭二主图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/sandbox-scope-and-lifecycle.md:23)

融合图可以采用，但我会修正两个容易让读者记错的标签。

| 图 | 应该一眼看懂什么 | Gemini 稿里需要收准的地方 |
| --- | --- | --- |
| **A · 工具级执行** | 一段代码跨过服务边界，执行结果回到 Agent。客户端工具实例和远端执行环境各有自己的寿命。 | `create → execute → release` 明确标成 **verl 的例子**。Relax 的 ReTool 在 episode 收尾时调用 `client.close()`，该版本的方法体是 `pass`。两者都通过服务执行代码，清理动作不同。 |
| **B · 工作区级执行** | 同一个 CLI 跨轮使用同一份仓库。**CLI 已退出，工作区仍要留着取 diff；diff 取出后，rollout 才能释放沙箱。** | 主图明确标成 **Slime SWE 的正常路径**。Harbor 和 ROLL 可以留在下方清理表里，各自写实际停止入口。把三家并列在主图标题，会让人误以为都按 Slime 的顺序取 Git diff、删除容器。 |

你关心的 **Adapter 应该留在 B 图里**，在沙箱外标一句“按会话记录模型轨迹”就够了。图下最值得留下的一句话是：

> **Slime 关闭沙箱前要取 diff，因为待评分的代码改动还在工作区里。已经记入 Adapter 侧的模型轨迹有独立的寿命，关闭工作区后仍可用于生成训练样本。**

这个说法也比“会丢的只有 diff”准确。有些日志或任务产物同样可能只存在工作区里；在这个 SWE 配方中，源码明确要求提前提取、随后用于评分的是 diff。至于 `record_turn` 和 `finish_session` 的具体行为，保留文末源码锚点即可。[Slime 取 diff 与评分的顺序](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L281-L305) · [会话轨迹导出](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/adapters/common.py#L314-L345)

**两篇可以一起做这次小修。** 分水岭一把 B1 明确标为 Slime 的模型路由示例，把 B3 的“运行中收事件”和“结束后取结果”写清；分水岭二用 verl 和 Slime 各画一条具体路径，让读者直接看到每种资源活到哪一步。这样第一篇回答**谁发起下一轮**，第二篇回答**下一轮和任务收尾还需要什么资源**。本轮只做了审阅，文件尚未改动。
````

#### 219 · 用户 · 2026-12-06 02:33:06

````text
好的，我是否可以理解为：原本的杀箱（Agent Loop）本来是在这里有两个不同以 Vero 为核心的 Agent Loop。

依旧在 RL 的框架端，或者说 Agent 的进程端，然后剩下的一个部分负责保存对应的 Message。任何其他跑的东西都会放在杀箱里。杀箱只负责执行。

那么现在换过来的部分是：直接把对应的 Agent 放在杀箱里面，作为杀箱内部的 Agent，直接向外发送请求。在最后的时候，Rollout 部分只会先取出这里的 Difference，最后离开杀箱之后删除掉杀箱。然后 Adapter 在杀箱之外记录对应的轨迹。

也就是说，把记录轨迹的部分和对应的具体 Agent 完整地拆开了。这是这里的水分岭2，对吗？
````

#### 220 · 助手回复 · 2026-12-06 02:33:15

````text
大体对。你已经抓住了 **Slime 里 Agent 在沙箱内、Adapter 在沙箱外**。分水岭二再说准一点就是：**沙箱框住了谁？为了让下一轮继续，框里的哪些东西必须留着？**

| | verl 的 `SandboxTool` 教程路径 | Slime 的 SWE 路径 |
|---|---|---|
| **谁推进下一轮？** | 框架里的 `ToolAgentLoop` 保存对话消息，把工具结果追加进去，再决定是否继续生成。 | 沙箱里的 Claude CLI 推进循环，带着工具结果向沙箱外的 Adapter 发起下一次模型请求。 |
| **什么进入沙箱执行？** | 需要运行的那段代码被送到远端工具服务，输出回到 loop。模型生成另外走推理服务。 | CLI 和任务仓库都在沙箱里。CLI 启动一次，可以在同一份工作区里改代码、跑测试、再改代码。 |
| **什么结束时可以释放？** | 一次调用拿到输出后，框架可以释放这次工具实例。远端容器活多久由工具服务决定。 | CLI 退出后，rollout 还要从工作区取 `git diff`；随后退出沙箱上下文，触发环境清理。 |

所以，你说的“把 Agent 和轨迹记录拆开”，**准确描述了 Slime 在这条路径上的实现**。沙箱内留下代码改动，沙箱外的 Adapter 按会话记录模型交互。收尾时，两边的数据还要汇合：rollout 用 diff 评出 reward，再把 reward 交给 Adapter，用已记录的轨迹生成训练样本。[Slime 收尾源码](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L295-L336)

记住分水岭二，可以用一个具体问题：**工具刚返回 `4`，下一轮还需要框里的什么？** 在 verl 的这个例子里，`4` 已回到框外的对话，loop 可以继续。在 Slime 的修代码任务里，下一轮还要测试刚改过的文件，**即使 Adapter 已记下上一轮，工作区也得留着**。这就是两种沙箱边界真正拉开差别的地方。
````

#### 221 · 用户 · 2026-12-06 02:38:45

````text
我还是没有太理解这边的区分度到底在哪，你能再帮我说一下吗？
我的理解是
我的理解是，以 Viverr 为核心，只把杀箱作为对应的修改文件存放的位置；而以 Slime 为核心，干脆直接把对应的 Agent 直接放在沙箱内部 对吗?
````

#### 222 · 助手回复 · 2026-12-06 02:38:52

````text
你对 **Slime** 的理解是对的。**verl** 那半句，把“沙箱是修改文件的存放位置”改成“沙箱是 Agent 把代码送去执行的地方”，就抓住区别了。

拿同一件事来比：**Agent 想运行一段测试代码。**

- **verl 的教程里**，Agent Loop 在沙箱外。它把测试代码发给远端工具服务，服务执行后把输出发回来。Loop 读到“测试失败”，把这条结果写进自己的对话，再决定下一步。**跨进沙箱的是这次要执行的代码。**
- **Slime 的 SWE 示例里**，rollout 一开始就把 Claude CLI 启动在任务沙箱里。CLI 在里面改 `app.py`、跑测试；测试失败后，下一轮还能接着改同一个文件。需要模型判断时，CLI 才向沙箱外的 Adapter 发请求。**在沙箱里持续运行的是 Agent，供它反复操作的是同一份仓库。**

所以你的理解可以收成一句：**verl 这个例子是“Agent 在外面，把一次工作送进去”；Slime 这个例子是“Agent 在里面，连续做完整项工作”。** “一次”说的是一次工具请求，远端服务可以继续存在。

至于 Adapter，它回答的是另一个问题——**模型轨迹记在哪里**。判断分水岭二时，先只看一件事就够了：**工具执行完，负责下一步的 Agent 此刻在沙箱外，还是仍在沙箱里和那份工作区一起运行？**
````

#### 223 · 用户 · 2026-12-06 02:40:15

````text
好的，那也就是说我的理解是：对，对吧？也就是说，这张图画的内容也是完整且正确的
````

#### 224 · 用户 · 2026-12-06 02:40:18

````text
好的，那也就是说我的理解是：对，对吧？也就是说，这张图画的内容也是完整且正确的?
````

#### 225 · 助手进度 · 2026-12-06 02:40:24

````text
我再核对一下当前图里实际画出的内容，分别看它有没有讲清 Agent 的位置和沙箱的收尾时机。
````

#### 226 · 助手回复 · 2026-12-06 02:40:29

````text
对。**按你最后修正的理解，当前这张图已经把分水岭二画完整了。** [查看当前图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/sandbox-scope-and-lifecycle.md:16)

- **verl 教程**里，Agent Loop 在沙箱外保存对话，每次把一段代码送进去执行，再把输出拿回来。你最初说的“存放修改文件”要改成**“执行这一轮交给它的代码”**。一次工具调用结束后，远端容器的寿命仍由服务端管理。
- **Slime SWE** 里，rollout 把 Claude CLI 启动在沙箱内。CLI 在同一份仓库里多轮修改、测试；CLI 退出后，rollout **先取 diff，再释放沙箱**。Adapter 在沙箱外记录模型轨迹，所以工作区释放后，已记录的轨迹仍可用于导出训练样本。

图里只有一个措辞可以更严谨：把“`__aexit__` → 销毁容器”读成“**退出上下文 → 触发沙箱清理**”。这不影响你对两条路线的判断。
````

<a id="delivery"></a>

### 任务判定、轨迹出口、终局奖励与流式交付

#### 227 · 用户 · 2026-12-06 02:41:15

````text
好的，那么这里的“一张的分学领三”是什么，我没有看懂。
````

#### 228 · 助手进度 · 2026-12-06 02:41:19

````text
我看一下分水岭三当前的图，用你刚弄清楚的 Slime 沙箱例子接着解释。
````

#### 229 · 助手回复 · 2026-12-06 02:41:25

````text
**分水岭二问“任务在哪里跑”，分水岭三接着问“任务跑完，上层拿回什么”。**

从你刚弄懂的 Slime 接着看。假设 Claude CLI 在沙箱里改好了一个 bug，测试通过了。现在有两个不同的人要拿结果：

| 谁要结果 | 他想知道什么 | Slime 这条路径给他什么 |
|---|---|---|
| **评估方** | 这次到底改了什么？改对了吗？ | rollout 从工作区取出 `git diff`，交给评估器，得到一个分数 `reward`。 |
| **训练方** | 得了这个分数的那次运行里，模型究竟生成了哪些内容？ | Adapter 已经记录了模型交互。rollout 把 `reward` 交给 `finish_session`，导出带有轨迹和分数的训练样本。 |

**想象你手里只有一张纸，上面写着“测试通过，reward = 1”。** 你已经能统计任务成功率了。但如果我问“模型第二轮具体生成了哪些 token，这个分数要配给哪段输出”，你从这张纸上找不到答案。这就是**任务判定**和**训练数据**的区别。Slime 的同一次运行里可以同时产生两者。

回到图里，**Miles 和 SkyRL 放在一起，是为了让你在同一个调用位置看出这个区别**。两边都等 Harbor 的 `trial.run()` 返回。Miles 的这段适配代码取出分数、退出状态和结果目录，够上层汇总这次任务；SkyRL 在这个位置还要取逐轮记录，即使已有分数，也会检查首条记录里有没有模型生成的 token IDs。[分水岭三对照图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/rollout-results-and-trace-delivery.md:16)

所以图里的“第一层、第二层、第三层”容易让人误以为要顺着走三步。**先看懂一个问题就够了：接口交回的东西，能告诉我“这次得了几分”，还是还能告诉我“模型做了什么才得到这几分”？** 至于是结束时一次交，还是运行中陆续交，那是另外一个关于时间的问题。
````

#### 230 · 用户 · 2026-12-06 02:51:02

````text
这里其实我没有理解这边的 rollout result 和 trace delivery 是在做什么的。我的理解是 Slime 那边是在沙箱退出的时候得到对应的一个产物，然后放在评估器里面给出评估方。但是，然后结尾的时候通过 finish session 调出 samples viral，是把这两个东西改成一种抽象，即把 tools agent loop 和 agent loop output 改成了对应的内容。是我的理解，有点直接出来的感觉。然后其余的都是通过 Harbour，Harbour 的话直接调用对应的 Harbour 拿到对应的 trial 的 result。这边的 result 是代表着有 reward 的 exit status、evaluate report，甚至 trial 的 dictionary。然后对应的 Sky Isle 的强调页，是会跑 verify reward 和 rollout detail。但是感觉还是就是说 rollout，就是说只要给出 trajectory，我总归能够看到对应的到底是哪里能够拿分，是我的理解。

然后看这边时间维度，Slime、Viral、Miles、Sky、RL 等整个任务过程结束。Nimble RL 的话是完成一行提交一行，我觉得不是特别的靠谱，因为每一行单独成功不代表整个部分是成功的，或者说是颗粒度都太细了。Prime RL 是 request id 和 trace 的 delta 和 episode head，突发什么样的一个事件，但事件本身也可以被记录，只需要对应的 CLR 提供对应的功能?
````

#### 231 · 助手进度 · 2026-12-06 02:51:06

````text
我会核对 Prime-RL 的 delta 由谁发出、NeMo-RL 的“一行”代表什么，再把它们接回你熟悉的 Slime 例子。
````

#### 232 · 助手回复 · 2026-12-06 02:51:22

````text
你已经把 Slime 的顺序串起来了。**分水岭三看的，是执行端把什么数据交给上层，以及上层什么时候能拿到。** 你现在卡住的地方，是把“看得到轨迹”和“看得出哪一步得分”连成了一件事。

假设 Agent 做了三步：**读文件 → 改文件 → 跑测试**，最终得到 `reward = 1`。轨迹告诉你这三步发生过、模型各轮输出了什么；评估结果告诉你最后的补丁通过了测试。把两者放在一起，你能说“**这条轨迹得了 1 分**”。至于读文件、改文件、跑测试各贡献多少，单凭这个最终分数无法确定。Slime 这条路径正是这样：CLI 退出后先从仍在的沙箱工作区取 diff，评估器给补丁打分；随后 `finish_session` 把这次任务的 reward 和已记录的轨迹交成训练样本。[Slime 的评估与样本交付](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L295-L336)

**沿着这个区别看其他框架，你的几个判断就能对齐。**

- **verl 确实显得更直接。** `ToolAgentLoop` 是跑循环的代码，`AgentLoopOutput` 是这段代码结束时交回的数据对象。因为循环就在框架里，它已经持有各轮的 token IDs 和 mask，可以直接打包返回。mask 能标出哪些位置参与训练；某一步为什么值得几分，仍是评分和训练方法要回答的问题。[verl 的输出构造](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L182-L209)
- **调用 Harbor 的这一组是 Miles 和 SkyRL。** 两者都拿 `TrialResult`，然后各取所需。Miles 的适配函数把结果整理成 reward、退出状态等，并附上 `trial_dir`，也就是供回查的**目录路径**。SkyRL 读取 verifier 已算出的 reward，还检查 `rollout_details` 里有没有生成 token，因为上层要按轮构造训练条目。区别在于**调用方消费哪些字段**。[Miles 的字段映射](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L399-L429) · [SkyRL 的成功条件](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L420-L440)

**时间维度上，NeMo-RL 和 Prime-RL 的“陆续交回”发生在两个不同尺度。**

| | 上层提前看到了什么？ | 能得出什么结论？ |
|---|---|---|
| **NeMo-RL** | 假设批次有 A、B、C 三道题。B 先跑完，就先交 B 的完整任务行结果，用 `rowidx` 对回 B。 | 你说“一行成功不能代表整批成功”完全对。这里的“一行”是一项输入任务；先收到 B，只表示 B 的结果已经可用，A、C 仍可在运行。 |
| **Prime-RL** | B **还没跑完**，worker 就可以发出 B 的轨迹增量，比如模型调用用量或错误信息。每条带 `request_id`，结束时再交 episode 摘要，按请求可附完整记录。 | 上层能看到 B 的中途进展。收到一次 delta，本身不意味着 B 完成或得分。 |

如果你最后说的 “CLR” 指 **CLI**，你的想法成立一半：CLI 或 SDK 暴露出来的事件可以记录，但要让上层**当场收到**，还得有人采集并转发。Prime-RL 的具体做法是执行环境通过 `on_trace` 暴露变化，worker 再把 delta 连同请求 ID 发出去。只有 CLI 本地日志时，也可以事后读取，只是上层在运行当时还看不到。[NeMo-RL 的按行返回](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/environments/nemo_gym.py#L805-L814) · [Prime-RL 的事件采集与发送](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/env/worker.py#L329-L342)
````

#### 233 · 用户 · 2026-12-06 02:58:24

````text
好的，那我的理解是：这里说的是 Slime 给出的是最后的结果以及对应的一系列 samples，但其中并没有给出对应的轨迹，或者说对应的分数到底应该是怎么去算。这一部分是评估器的。

然后 Vero 呢，它其实给出的也是 Agent Loop 的 output，但它没有说给和某一种具体的结合在一块。

然后 Hurl 这边，Miles 和 SkyRL 都连上了，但是问题变成了 Miles 的直统计成功率。接口本身并不包含逐轮的 token，或者说这边还有给出了 Evaluate Report。那么相关的内容更多的是在 Hurl 当中。

那 SkyRL 它给出的强较艳的模型，为什么得这点分？是包含了 Completion 的 token 以及逐个展开的 LLM 的 turn。也就是说，它最后返回的，是不仅是按照对应的 Verify 拿到了怎样的 reward，还给出了具体的轨迹里面哪一条有 reward。

我的理解是对吧？这边我不知道是不是这样子。

那 SkyRL，反正 Miles 里面它只有一个 reward，但是接口本身并不包含逐轮的 token，但 SkyRL 这边就比较奇怪。
然后，下面的独立时间围的 Prime RL 和 Nemo RL，我就更不清楚它到底在干嘛。我觉得好像时间围度什么时候提交 Slime Miles 和 Sky RL 给出的都是等待整个任务，中间 Nemo RL 一行一行提交，途中中途发生某一个事件记录。感觉好像算是比较细粒度，但是和 Slime 一样，这个中间的东西是可以通过调整对应的 Hardless 中的某些支持来提供的?
````

#### 234 · 助手进度 · 2026-12-06 02:58:29

````text
我会核对 SkyRL 把一次 Trial 展开成多轮训练条目时，每轮的 reward 从哪来。这能直接回答你最不确定的地方。
````

#### 235 · 助手回复 · 2026-12-06 02:58:54

````text
你对 SkyRL 的理解已经接近了。**如果你问“展开后的哪一条记录带着 reward”，答案是最后一轮。如果你问“究竟是哪一轮做对了，才挣到这个分数”，这份记录回答不了。** 上一轮我漏讲了 SkyRL 把分数写在哪一行，这恰好是你困惑的地方。

假设 Agent 用三轮修好一个 bug，Harbor 的 verifier 给**整项任务**打了 `1` 分。SkyRL 读取这个分数和逐轮轨迹，再把它们展开成三条训练记录。按当前固定版本的代码，结果是这样的：

| 训练记录 | 这一轮模型生成的内容（示意） | 记录里的 reward |
|---|---|---:|
| 第 1 轮 | 请求读取文件 | 0 |
| 第 2 轮 | 请求修改代码 | 0 |
| 第 3 轮 | 看完测试结果，报告完成 | 1 |

这里即使**第 2 轮改代码才是解决问题的关键**，分数仍写在第 3 轮。因为源码的规则就是 `reward = traj.reward if is_last else 0.0`。SkyRL 校验 `completion_token_ids`，是为了确认有模型输出可展开成训练条目；评估器另行决定整项任务得几分。[SkyRL 读取评分与检查轨迹](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L420-L436) · [终局奖励写入最后一轮](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L144-L169)

再对齐你提到的另外三个接口：

- **Slime** 的 `samples` **已经包含从轨迹导出的训练数据**。沙箱工作区提供 diff，评估器据此算 reward；Adapter 用收集的轨迹和这个 reward 导出样本。这个版本会把完整的任务 reward 赋给每个导出的 Sample。一个 Sample 可以包含多个模型轮次，所以也不能把它理解为逐轮独立打分。[Slime 的样本与奖励约定](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/trajectory.py#L405-L420)
- **verl** 的 `ToolAgentLoop` 直接构造 `AgentLoopOutput`，交回 prompt IDs、response IDs、mask、轮数等。你理解的“它先交出循环的输出”是对的；这个构造位置没有解释任务评分规则。[verl 的输出构造](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L182-L209)
- **Miles → Harbor** 的适配函数交回的是**一次任务的结果**。其中有 `reward`、`exit_status`、`eval_report`、`agent_metrics` 和 `trial_dir`。这里的 `eval_report` 具体是 verifier 的奖励字典；`trial_dir` 是供回查的目录。这组字段可以用来汇总成功率，但接口本身没有按轮交回 completion token IDs。[Miles 的返回字典](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L465) · [附上任务目录](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L510-L513)

**时间维度换一个问题就容易懂了：假设同时跑 A、B、C 三道题，此刻 B 还在做第 2 轮，上层能收到什么？**

- **Prime-RL** 可以在 **B 还没做完**时发出 B 的轨迹变化，用 `request_id` 标明属于 B；B 结束后再交 episode 摘要。[运行中的 delta 与最终响应](https://github.com/PrimeIntellect-ai/prime-rl/blob/0c846e03b025a65b3c9a62a439f547a48ecc938a/src/prime_rl/env/worker.py#L329-L370)
- **NeMo-RL** 的“一行”是**一道完整任务**。B 还在运行时，如果 A 已结束，上层就先收到 A 的结果，用 `rowidx` 对回 A。你说得对，收到 A 并不能说明整批成功；这个接口解决的是“先完成的任务可以先交”。[NeMo-RL 的按任务交付约定](https://github.com/NVIDIA-NeMo/RL/blob/5e012b45e8206bc293c4882abe5c205e5c6e2d09/nemo_rl/environments/nemo_gym.py#L805-L814)
- **Slime** 在 B 的第 2 轮就可以由 Adapter **记下**那轮交互，但这条训练路径要等任务结束、取得 reward 后，才把最终 `samples` **交给**训练侧。你说 Harness 可以扩展，这个方向成立。要让上层实时看到模型轮次，Adapter 已经有观察点，还需要把事件发给订阅方；要看到 CLI 内部某个工具何时启动，则需要 CLI、工具或 Harness 暴露那个事件。[Slime 的逐轮记录位置](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/adapters/common.py#L438-L473)

所以读分水岭三时，可以始终问两句：**“这个分数是给整项任务、某个样本，还是某一轮？”以及“这条数据何时被记下，何时真正交到上层？”** 你觉得几家做法相似，是因为它们都能留下运行记录；区别要到具体返回接口里才看得见。
````

#### 236 · 用户 · 2026-12-06 02:59:48

````text
但是这里真的是这样子吗？因为我记得的内容是：slime 在返回对应的退出码的时候，和对应的 difference 产出的是对应的 samples。但是 samples 里面其实是包含了一条一条的轨迹。我不知道这边的 3 具体是干嘛的，或者说这我主要是不太清楚这两张图也好、后面的因果权衡也好，在讨论的具体是什么内容。请你再先通过一个通俗易懂的话，来给我简单描述一下。
````

#### 237 · 助手回复 · 2026-12-06 02:59:55

````text
**分水岭三问的是：Agent 做完一道题，上层拿到的是这道题的成绩，还是连做题过程也一起拿到了？这些东西什么时候交？**

你记得对：**Slime 最后返回的 `samples` 里有轨迹数据。** 只是中间有三样东西，容易混在一起：

- **退出码**告诉 rollout，CLI 这次是怎么结束的。
- **diff**告诉评估器，Agent 最后把代码改成了什么。评估器用它打分。
- **samples**交给训练侧。Adapter 已经记下模型各轮的输入输出，`finish_session` 把这段过程和任务分数整理成样本。一个样本可以包含多轮。

所以，你没有记错 Slime。**分水岭三拿 Slime 来比较，恰恰是因为同一次运行可以交出几种不同的东西。** Miles 的 Harbor 接口交回分数和报告目录，上层可以统计这道题做对了没有。SkyRL 还取出每轮模型生成的内容，上层可以拿这些记录训练。后面的“因果权衡”讨论的就是：**只统计成绩，交一个结果就够了；要用做题过程训练，就得把过程也记录并交出来。**

图里的时间维度可以单独读：Slime 是**边做边记，做完打分后再交样本**；NeMo-RL 是**一批题里，哪道先做完就先交哪道**；Prime-RL 是**一道题还没做完，也能先交中途进展**。这和“哪一步贡献了多少分”是两个独立的问题。
````

#### 238 · 用户 · 2026-12-06 03:04:11

````text
重构方案完整预览（确认后再落盘）                                                                                       
  
    # 分水岭三 · 训练轨迹从哪条路回来，结果又在什么时候交？                                                              
  
    [专题导航](../README.md) · [上一道：沙箱隔离范围](sandbox-scope-and-lifecycle.md)                                    
  
    ## 1. 一句话核心矛盾                                                                                                 
                                                                                                                         
    做 RL 训练，所有框架最终都要同时拿到两样东西：**模型生成的轨迹（token）** 和                                         
    **任务分数（reward）**。真正的架构分叉不在于“要不要轨迹”，而在于**执行器出口要不要把轨迹一起带回来**：               
  
    - **两条路分头收（双通道）**：CLI 交互时，模型请求已走代理 /                                                         
    会话通道把轨迹录下来；执行器退出时**只交回任务结果**（退出码、diff、分数或目录），最后再把轨迹和分数拼成训练样本。   
    - **一条路打包带回（单通道）**：执行器这一个函数出口**直接返回逐轮 token 数据**；哪怕 Verifier                       
    已经算出分数，只要缺了关键 token 字段，这次运行也会被判失败。                                                        
  
    另有一个**独立的时间问题**：结果是等**整道题做完一次交**、**一批里谁先完先交（为吞吐）**，还是**一题没做完就往外推事 
    件（为在线监控排障）**？                                                                                             
  
    ---
  
    ## 2. 一张图看懂「走几条路回来」与「多早交出来」                                                                     
  
    ### 主问题：轨迹走哪条路回来？                                                                                       
  
    ```text
    【路线 A · 两条路分头收（以 Slime 为例；Miles 的 Harbor 适配出口同理）】                                             
      ┌─ 路 1：模型代理 / 会话通道（Adapter / session_url）──┐                                                           
      │  CLI 每轮模型请求经过这里 ──► 记下各轮生成轨迹       │──┐                                                        
      └──────────────────────────────────────────────────────┘  ├──► finish_session
      ┌─ 路 2：执行器返回出口（harness.run / TrialResult）───┐  │    拼成 samples                                        
      │  任务结束 ──► 只交回 exit_code / git diff / reward   │──┘    （轨迹 + 分数）                                     
      └──────────────────────────────────────────────────────┘
      注：Miles 的 harbor_agent_function.run 同理——把 session_url 交给 Agent，                                           
          函数返回值本身只映射 reward / exit_status / eval_report / trial_dir。                                          
  
    【路线 B · 一条路打包带回（verl · SkyRL → Harbor）】                                                                 
      ┌─ verl：ToolAgentLoop.run() ──────────────────────────┐                                                           
      │  循环就在框架内 ──► 结束直接交回 AgentLoopOutput     │                                                           
      │                     （prompt/response IDs + mask）   │                                                           
      └──────────────────────────────────────────────────────┘
      ┌─ SkyRL：HarborGenerator 等待 trial.run() ────────────┐                                                           
      │  同一个 TrialResult ──► 取 verifier reward           │                                                           
      │                     ──► 强校验 rollout_details 非空  │                                                           
      │                         且含 completion_token_ids    │                                                           
      │                     ──► 展开成逐 LLM turn 训练条目   │                                                           
      │                         （总分只填最后一轮，前轮 0） │                                                           
      └──────────────────────────────────────────────────────┘
  
  独立时间维：多早交给上层？（假设同时跑 A、B、C 三道题，B 正在第 2 轮）                                                 
  
      做完一题交一题（Slime / verl / Miles / SkyRL）                                                                     
        ──► 最简单；但 B 跑 10 分钟，外层中途看不到进展                                                                  
  
      一批里谁先完先交（NeMo-RL → NeMo Gym）          ← 解决「批量吞吐」                                                 
        ──► A 先结束就先交 A 的完整结果（靠 rowidx 归位），不等还在跑的 B、C                                             
  
      一题没完就推事件（Prime-RL → verifiers）        ← 解决「在线监控与排障」                                           
        ──► B 跑到第 2 轮就通过 on_trace 发 trace delta（带 request_id），                                               
            B 结束后再交 episode head（按需附完整 record）                                                               
  ──────
  3. 因果权衡：怎么选？                                                                                                  
  
   设计维度 │ 方案                  │ 换来什么                 │ 需要承担什么                 │ 代表路径
  ──────────┼───────────────────────┼──────────────────────────┼──────────────────────────────┼──────────────────────────
   数据通道 │ 路线 A · 双通道分头收 │ 执行器出口极轻，容易对接 │ 轨迹与分数分成两条链路，必须 │ Slime（Adapter +
            │                       │ 只吐分数/目录的外部黑盒  │ 靠 session_id                │ git_diff）；Miles →
            │                       │ CLI 或 Harbor 适配       │ 在收尾时严密对齐；单看执行器 │ Harbor（session_url +
            │                       │                          │ 返回值重构不出逐轮 token     │ metadata/目录）
   数据通道 │ 路线 B · 单通道打包交 │ 一个出口交齐训练所需字段 │ 执行层与训练侧强耦合在 token │ verl（AgentLoopOutput）
            │                       │ ，训练端可直接按轮展开   │ 字段契约上；有分缺 token     │ ；SkyRL →
            │                       │                          │ 也会判失败或重试             │ Harbor（HarborTrajectory
            │                       │                          │                              │ Output）；AReaL
            │                       │                          │                              │ workflow（interactions）
   交付时机 │ 按任务行完成流式交    │ 快任务不傻等慢任务，提升 │ 到达顺序不等于输入顺序，要靠 │ NeMo-RL → NeMo Gym
            │                       │ 批量吞吐                 │ rowidx                       │
            │                       │                          │ 归位；批次汇总耗时随最后一条 │
            │                       │                          │ 到达                         │
   交付时机 │ 任务中途流式推事件    │ 不必等超时就能在线观察卡 │ 需要环境暴露回调（如         │ Prime-RL（trace delta +
            │                       │ 死、用量与报错           │ on_trace）并由 worker 带     │ episode head）；AReaL
            │                       │                          │ request_id                   │ Agent Service（emitter
            │                       │                          │ 转发，区分中途事件与终态结果 │ 事件）
  
  两个立刻用得上的实战判断                                                                                               
  
  1. 别把“展开逐轮训练条目”误解成“给每一步单独算分”。 无论是 Slime（把整题总分写入导出的 Sample）还是 SkyRL（展开多轮后按
  traj.reward if is_last else 0.0 把总分只写在最后一轮、前面填 0），逐轮 token                                           
  解决的是“模型到底生成了什么”，并不是评估器算出了“读文件还是改文件各贡献几分”。                                         
  2. 遇到“明明有 reward 分数，训练却没收到样本”，按通道分头查：                                                          
      • 路线 A（Slime / Miles）：先查路 1（代理会话是否录到有效生成、finish_session 是否正常收尾）；                     
      • 路线 B（SkyRL / verl）：直接查执行器返回值本身是否缺关键 token 字段（如 SkyRL 的 completion_token_ids）；        
      • 流式接口：先分清收到的一条消息是整道题完成（NeMo-RL）还是单题中途进展（Prime-RL），两者都不代表整批成功。        
  
  ──────
  4. 源码核查入口与证据边界                                                                                              
  展开固定提交源码索引与证据边界（核对代码时查这里）                                                                     
  • 路线 A（双通道与任务元数据）：Slime 报告 /reports/slime.md · Miles 报告 /reports/miles.md                            
  • 路线 B（单通道逐轮输出）：verl 报告 /reports/verl.md · SkyRL 报告 /reports/skyrl.md · SkyRL 成功条件                 
  https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_ge
  nerator.py#L412-L440 · SkyRL 逐轮展开                                                                                  
  https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_ge
  nerator.py#L64-L74 · 两版本的委托与收尾图 /03-harbor-trial-handoff.md                                                  
  • 交付时机（流式）：NeMo-RL 报告 /reports/nemo-rl.md · Prime-RL 报告 /reports/prime-rl.md · AReaL 报告 /reports/areal. 
  md 
  • 其余对照：ROLL 报告 /reports/roll.md · Relax 报告 /reports/relax.md · 其余五仓的逐路径对照 /04-cross-framework-      
  variants.md
  • 证据边界：以上为固定提交的静态核查。Miles 报告仅核查到 harbor_agent_function.py 注入 session_url 并返回任务级        
  metadata/目录，未展开该路径之外的 Miles 代理层轨迹收集细节；Slime、verl 等也可以通过扩展 Adapter/Harness               
  转发中途事件，本文仅描述所列固定提交的默认训练路径。                                                                   
  ```──────
  你看这版重构（把主轴定在**「两条路分头收 vs 一条路打包带回」** + 明确拆清**「为吞吐 vs 为在线监控」**两个时间痛点 +    
  补上 SkyRL 终局分填最后一轮的实证）是不是彻底不模糊了？确认后我就直接落盘并跑测试。                                    

你觉得这个重购方案怎么样？
````

#### 239 · 助手回复 · 2026-12-06 03:04:20

````text
我赞成这版重构的方向。它解决了前面最让你困惑的一点：**Slime 最终交回的 `samples` 本来就包含轨迹。真正值得比较的是，这些轨迹从哪里来、在哪个接口和任务分数汇合。**

但我会把主问题定成 **“站在调用方，执行器返回时，我手里已经有什么，还要去哪里取什么？”** “双通道 / 单通道”可以作为看图后的归纳。直接拿它给整个框架分类，会遇到一个反例：同一条 Slime 路径，站在 `harness.run()` 外面只拿到退出码，站在整个 rollout 外面却已经拿到完整的 `samples`。**观察哪个出口，决定了答案。**

我会用下面这张表作为主图的骨架：

| 观察的出口 | 调用方当场拿到什么 | 接下来怎样得到训练数据 |
|---|---|---|
| **Slime · `harness.run()`** | CLI 退出码。rollout 随后另从尚未释放的工作区读取 diff。 | diff 送去评分；各轮生成已经记在 Adapter 侧。`finish_session` 用轨迹和 reward 导出 `samples`。 |
| **Miles · Harbor 适配函数** | `reward`、`exit_status`、`eval_report`、指标和 `trial_dir`。 | 这个返回字典没有逐轮 token。已有证据能确认它给 Agent 配置了 `session_url`，还不能把 Slime 的 `finish_session` 收尾链直接画到 Miles 名下。 |
| **verl · `ToolAgentLoop.run()`** | `AgentLoopOutput` 直接携带 prompt IDs、response IDs、mask 等。 | 循环自己就持有这些数据，可以直接交回。这个出口说明了轨迹怎么交，没有说明任务 reward 在这里算出。 |
| **SkyRL · `await trial.run()`** | 从同一份 `TrialResult` 读取 verifier reward 和 `rollout_details`。 | 成功路径按 LLM turn 展开。**三轮任务若总分为 1，写出的 reward 是 `[0, 0, 1]`。** 这是终局分数的存放规则，不能据此判断只有第三轮对成功有贡献。[逐轮展开与奖励赋值](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L144-L169) |

**时间图也值得保留，建议把“为吞吐 vs 为监控”改成“上层最早能收到什么”。** 这一问更具体，也避免把可能的工程收益写成已验证的效果：

- **Slime** 边运行边记录，最终训练样本在任务评分后交回。“样本还没返回”不等于“中途没有任何可观察信息”。
- **NeMo-RL** 在批次里先交已完成的那道题。A 做完就可以收 A，不用等 B；这直接说明缩短了等待首个结果的时间，总吞吐是否提升还取决于下游。
- **Prime-RL** 在 B 尚未完成时就能交 B 的轨迹变化，结束后再交 episode 摘要。它的粒度是**一道题内部的进展**，NeMo-RL 的粒度是**批次里一道题的完成**。

所以，**这版适合采用，落盘前最值得改的是主图的标签**：把 Slime 的 `退出码 → 另取 diff → 评分 → 合并轨迹` 画准，把 Miles 的证据停在适配函数出口，把“有分但缺 token 会失败”明确放在 SkyRL 的成功条件下。这样读者沿任何一行都能说清三件事：**谁返回、返回什么、还缺什么。**
````

#### 240 · 用户 · 2026-12-06 03:15:57

````text
好的，那么看完这里的 rollout result and trace delivery，我是否可以理解为 Slime Harbor 都是通过 finish session 来拼成 samples？但是 Miles Harbor agent 连同会把对应的 session url 交给了 agent，函数本身只返回 reward。那这边到底是返回轨迹还是不返回轨迹呢？我真的

这里的这个路线 A 和路线 B，我是否可以理解为：路线 A 直接是连……我还是没看懂。这边的路线 A 和路线 B 具体是什么？不过早交出来那个部分因果去，因为我看时间尾巴上面走几条路回来，我就看不懂了。
````

#### 241 · 助手回复 · 2026-12-06 03:16:09

````text
**Slime 的这个示例用 `finish_session` 拼出 `samples`。Miles 调 Harbor 的那个适配函数，返回值里没有逐轮轨迹。** 它返回的是 `reward`、退出状态、评估信息、指标和任务目录。传给 Agent 的 `session_url` 是一个**请求地址**，告诉 Agent 去哪里发模型请求；这个地址本身不包含轨迹。[Slime 的收尾调用](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L325-L336) · [Miles 的返回值](https://github.com/radixark/miles/blob/8e419cc739fb09b5f21085aeacc7f6fd951084e1/examples/experimental/harbor/harbor_agent_function.py#L495-L513)

你卡住，是因为图里用了好几次“返回”，却换了正在看的函数。**先把时间维度放在一边，只问一句：执行器跑完，我打开它的返回值，能直接找到模型每轮生成的 token 吗？**

- **路线 A，以 Slime 为例：要去另一个地方取。** rollout 等 `harness.run()` 跑完，拿到的是 **CLI 退出码**。想找“模型第二轮说了什么”，要去 **Adapter 已经记下的会话轨迹**里取。rollout 另从工作区取 diff、算出 reward，然后调用 `finish_session`。所以，**内层 `harness.run()` 没返回轨迹，外层 rollout 最终返回的 `samples` 有轨迹**。你记得的是外层，图画的是内层，两者都对。
- **路线 B，以 SkyRL 调 Harbor 为例：就在返回值里取。** SkyRL 等 `trial.run()` 跑完，打开返回的 `TrialResult`，从 `verifier_result` 取分数，从 `agent_result.rollout_details` 取逐轮 token。调用方在**同一份返回对象**里就能找到两样东西。[SkyRL 读取两个字段的位置](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L420-L435)

**那 Miles 到底算哪边？** 只看 `harbor_agent_function.run()` 这个出口，它和路线 A 相似：**返回字典没有逐轮 token**。但现有材料只核实到它传入 `session_url`、取回任务结果，还没有核实 Miles 如何在别处组装训练样本。因此，不能把 Slime 的 `finish_session → samples` 也画成 Miles 的步骤。

如果给图换两个更直白的标题，我会写成 **A「执行器返回后，去会话记录取轨迹」** 和 **B「执行器返回时，从返回对象取轨迹」**。区别就在**到哪里取**。
````

#### 242 · 用户 · 2026-12-06 03:18:24

````text
哦，这样子就明白了。就是第一个返回的时候，执行器返回的时候要需要到绘画记录里面去取轨迹；第二个里面是直接从返回对象取轨迹。也就是说，一个是最后的话，只是某个 Agent 跑完了，他只告诉你跑完了，但是轨迹的话他要专门在轨迹的记录里面去找；然后另外一个跑完的时候就会直接把 Agent output 直接给你了。就是一个是放在一块，有一个是没放在一块?
````

#### 243 · 助手回复 · 2026-12-06 03:18:29

````text
对，你抓住了。**“放没放在一块”指的是：执行器这次返回的对象里，有没有带上逐轮轨迹。**

- **Slime 这条路径是分开取。** `harness.run()` 返回退出码。要看模型每轮生成了什么，rollout 再从 Adapter 的会话记录里取，最后通过 `finish_session` 交回含轨迹的 `samples`。
- **SkyRL 调 Harbor 这条路径是一起取。** `trial.run()` 返回 `TrialResult`。调用方打开这一个对象，既能读到任务分数，也能从 `rollout_details` 读到逐轮轨迹。

所以你说的“一个跑完只告诉我运行结果，另一个跑完把过程也交给我了”，用来理解这张图是对的。只要记住你站在**执行器返回的那一刻**看，就不会和 Slime 最终也会返回 `samples` 混淆。
````

#### 244 · 用户 · 2026-12-06 03:20:02

````text
但我觉得这个还是跟 Agent 是否直接调用 Agent Harness 相关。因为如果直接调用 Agent Harness，那么函数内部具体的这个 message 是通过或者传输的信息是基于 Harness 的，所以需要单独立出来一个 Trajectory Manager。那么如果不是的话，就是说 Virtual World 这种，因为它的轨迹是自定义的，那么所以在结束的时候可以返回全部对应的内容。缺点就是它是一个白盒的，也就意味着终点哪一步到底要怎样改，应该是通过人来去控制和设计。这里的 Harness 是我的理解，所以说它能够返回对应，结束的时候直接返回对应的一个 Prompt?
````

#### 245 · 助手回复 · 2026-12-06 03:20:08

````text
如果你说的 “Virtual World” 是 **verl 的 `ToolAgentLoop`**，那你的直觉对了一半：**谁掌握每一轮消息，确实会影响轨迹最方便从哪里交回来。** 但“调用了 Harness”本身，还不能决定返回值里有没有轨迹。

拿同一个工具结果 `4` 看就很清楚：

- **Slime** 里，Harness 负责启动 Claude CLI 并等它退出。CLI 拿到 `4` 后，自己向 Adapter 发下一轮模型请求。于是，**等待 CLI 退出的 Harness 拿到退出码，经过每轮模型请求的 Adapter 最适合记录轨迹**。Slime 把这份记录交给 `TrajectoryManager` 管理，最后通过 `finish_session` 导出样本。
- **verl** 里，`ToolAgentLoop` 自己拿到 `4`、追加工具消息、调用下一轮生成。因此循环结束时，**它手里已经有输入和输出**，可以直接构造 `AgentLoopOutput`。你最后问“是不是直接返回一个 prompt”——更准确地说，它返回的是一个对象，里面有 **`prompt_ids`、`response_ids`、`response_mask` 和轮数**。只返回 prompt，只能告诉你模型看到了什么，少了模型实际生成了什么。[verl 构造输出的位置](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L182-L209)

你说的“白盒需要人来设计”也可以再说准一点：**工程师设计的是规则**，例如怎样分派工具、什么时候停止；运行时模型根据上下文生成具体调用，循环按规则推进。工程师并不需要提前指定“第二轮必须改哪个文件”。

**为什么还要单独讲分水岭三？** 因为 SkyRL 提供了一个反例：它把执行委托给外部 Harbor，照样能从返回的 `TrialResult.agent_result.rollout_details` 直接取到逐轮轨迹。也就是说，**分水岭一看谁控制循环；分水岭三看执行器的返回接口有没有把轨迹带回来。** 两者有关，但知道前一个，还要打开返回对象才能确定后一个。[SkyRL 读取轨迹的位置](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L423-L435)
````

#### 246 · 用户 · 2026-12-06 03:20:58

````text
好的，我大概理解了。你或者说你觉得我理解了吗？
````

#### 247 · 助手回复 · 2026-12-06 03:21:02

````text
我觉得你**已经理解了分水岭三的核心**。判断依据是你自己说的这句：“一个跑完以后要去会话记录里找轨迹，另一个跑完就把过程一起给我。”你已经知道要站在**执行器刚返回的那一刻**看，所以也能解释为什么 Slime 的 `harness.run()` 只返回退出码，而外层 rollout 最后仍然能返回含轨迹的 `samples`。

你还在厘清的是两道分水岭之间的关系。**谁控制循环**，会影响谁最方便记录每一轮；**调用方从哪里拿轨迹**，则由返回接口决定。SkyRL 就是帮你记住这个区别的例子：它让 Harbor 跑任务，自己仍能直接从 Harbor 的返回对象里读到逐轮轨迹。

所以我的判断是：**你已经懂了图里的 A 和 B，也抓到了它们背后的设计原因。只要把“外部 Harness 一定要另取轨迹”里的“一定”去掉，你的理解就准确了。**
````

#### 248 · 用户 · 2026-12-06 03:21:33

````text
好的，那么要如何修改这里的分水岭，才能够让人看得更清楚呢？
````

#### 249 · 助手进度 · 2026-12-06 03:21:36

````text
我会按我们刚说清楚的那个问题来改：“执行器刚返回时，轨迹就在这个对象里，还是要另外取？”我会先看现稿，再把 Slime 和 SkyRL 放在同一张对照图里。
````

#### 250 · 用户 · 2026-12-06 03:21:54

````text
不要尝试这里任何与 Hugo 相关的内容。
````

#### 251 · 助手进度 · 2026-12-06 03:21:58

````text
收到。刚才我尝试了 Hugo 预览，现在已停止这方面的操作。接下来只修改本地 Markdown，并检查文档链接和阅读清单。
````

#### 252 · 用户 · 2026-12-06 03:22:25

````text
请把图切回去，好吗？
````

#### 253 · 助手进度 · 2026-12-06 03:22:29

````text
我会把上一版的 A/B 路线图和交付时机图放回分水岭三，保留刚补的文字说明，只检查 Markdown。
````

#### 254 · 助手回复 · 2026-12-06 03:22:42

````text
已把分水岭三的两张图切回上一版，保留了刚补的文字说明。[A/B 路线图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/rollout-results-and-trace-delivery.md:16) · [交付时机图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/rollout-results-and-trace-delivery.md:59)
````

<a id="mechanism-map"></a>

### 讨论主图、九仓速查与三个设计选择

#### 255 · 用户 · 2026-12-06 03:25:58

````text
那么，考虑一下，有了这么多的 implementation 之后，这边的 mechanism 的具体 mechanism 这张图到底要怎么写？
````

#### 256 · 助手进度 · 2026-12-06 03:26:03

````text
我会对照三篇 implementation 和已有机制主文，先在这里给出一张能审阅的主图，重点看哪些交接属于 Agent Harness 的共性，哪些只在具体实现里出现。
````

#### 257 · 助手回复 · 2026-12-06 03:26:16

````text
我建议这张 mechanism 主图只追**一次 Agent 任务**，标题就写：

## Agent Harness · rollout 交出一项任务，工具结果怎样推动下一轮，最后又收回什么？

图的中心放 **Agent Loop**。因为你前面反复追问的三个问题，刚好对应它的三个位置：**谁推动这个循环，循环依赖的状态放在哪里，循环结束后调用方手里有什么。** 这样，三篇 implementation 就成了同一张图的三个放大位置。

```text
                         +-------- one agent run --------+
                         |                               |
rollout -- task -------->|  Agent loop                   |
                         |      |                        |
                         |      |-- messages --> model   |
                         |      |<- tool call --- model  |
                         |      |                        |
                         |      |-- call ------> tool    |
                         |      |<- result: 4 -- tool    |
                         |      |                        |
                         |      +-- continue: next turn  |
                         |      +-- stop: return         |
                         +--------------------|----------+
                                              v
rollout <---------------------------- execution result
```

**外框表示一次任务从开始到结束。** 物理沙箱的边界要到具体实现里才画得准。图里最重要的细节是两个不同的“返回”：**工具返回 `4`，接收方是 Agent Loop，任务还可以继续；整次执行返回，接收方才是 rollout。** 如果把这两个箭头都标成 `result`，前面关于“一次调用还是一整个任务”的困惑就会回来。

主图下面，我会紧接着放这张对照表。读者沿着同一列往下看，就能把一项任务走完：

| 在主图上看哪里 | Slime · Claude CLI 修代码 | verl · `ToolAgentLoop` 配教程工具 |
|---|---|---|
| **① 工具返回 `4` 后，谁发起下一轮？** | Claude CLI 带着工具结果，再向沙箱外的 Adapter 发模型请求。 | `ToolAgentLoop` 将工具反馈追加到消息，由框架状态机推进下一轮生成。 |
| **② 两轮之间，什么必须留下？** | CLI 和同一份 Git 工作区留在任务沙箱里。CLI 退出后，rollout 还要取 diff，才能释放沙箱。 | 对话留在工具服务外的 Loop 里。每次向服务提交代码、取回输出；服务端管理远端容器的寿命。 |
| **③ 执行器刚返回，轨迹在哪里？** | `harness.run()` 交回退出码。rollout 另取 diff 评分，再用 Adapter 的会话轨迹和 reward 导出 `samples`。 | `ToolAgentLoop.run()` 直接交回 `AgentLoopOutput`。调用方从这个对象读取 prompt IDs、response IDs 和 mask。 |

**Harbor 放在表后，用一个例子检验这张主图。** Miles 和 SkyRL 都把整项任务委托给 Harbor，外层都等 `trial.run()`。回来以后，Miles 的适配函数交付任务判定、指标和目录；SkyRL 还从 `TrialResult` 读取 `rollout_details`，展开为逐轮训练条目。这个例子恰好说明了你刚理解的关系：**知道谁运行 Agent，还得看返回接口，才能知道去哪里取轨迹。** [Miles / SkyRL 的 Harbor 交接对照](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/03-harbor-trial-handoff.md)

机制正文到这里就能收住。**主图交代一次任务怎样走通，对照表指出工程选择发生在哪里，Harbor 例子说明这些选择可以独立变化。** Adapter 的逐轮代理箭头、沙箱清理顺序、Prime-RL 与 NeMo-RL 的不同交付时机，都已经有对应的 implementation 可下钻。本轮给出的是终端图稿，专题仍为 `draft`。
````

#### 258 · 用户 · 2026-12-06 03:28:56

````text
> 好的，那么现在先看一下根据这边的三个 implementation 的区别，即 LoopControl、LoopResult 和 TraceDelivery，以及
  SandboxScope 和 Lifecycle，我们需要如何画这里最终的这个 mechanism 的 MD 文件呢？
▸ Thought for 36s
  基于三道已经定型的分水岭，最终的 agent-sandbox-harness-mechanism.md 不应该复述任何一篇 implementations/                
  的细节，而应该做一张站在 9 仓 + Harbor 之上的「总装配图 + 坐标总表 + 演化脉络」——让未来的你 3                          
  分钟就能看透整套机制，想深挖哪一刀再点进对应的分水岭或单仓报告。                                                       
  
  我建议整篇按 4 个高度抽象的模块来画（先给设计蓝图给你把关，暂未写盘）：                                                
  ──────
  模块 1 · 抽象主图：跨 9 仓不变的「4 步骨架 × 3 道分水岭开关」                                                          
  
  把所有框架共有的 4                                                                                                     
  步生命周期画成一条竖线，直接标出三道分水岭分别卡在哪一步（一眼看懂为什么刚好是这三道分水岭，而不是随便凑的三篇）：     
  
    输入：任务 + 模型访问入口                                                                                            
      │
      ▼
    [ 1. 准备与选定执行者 ]   ◄── 分水岭二（入口）：只备远端工具服务，还是拉起有状态任务沙箱？                           
      │                           （也可整次委托给 Harbor / NeMo Gym / verifiers 等独立执行层）                          
      ▼
    [ 2. 多轮交互循环 ]       ◄── 分水岭一：工具返回 "4" 后，谁来发起下一轮？                                            
      生成 ──► call ──► 执行工具    ├─ 框架内状态机（verl）                                                              
        ▲                  │        ├─ 外部 CLI / 脚本 / SDK 接入模型入口（Slime / Relax / AReaL）                       
        └──── 结果 "4" ────┘        └─ 控制反转塞回 env.step（ROLL）                                                     
      │
      ▼（任务结束，或运行中途按回调外吐事件）                                                                            
    [ 3. 取结果与取轨迹 ]     ◄── 分水岭三：执行器刚返回，模型轨迹在哪里取？多早交给上层？                               
      │                             ├─ 出口通道：双通道分头收（Slime / Miles 适配） vs 单通道打包交（verl / SkyRL）      
      │                             └─ 交付时机：题完一次交 vs 按题流式（NeMo-RL） vs 题中推 delta（Prime-RL）           
      ▼
    [ 4. 分层清理与释放 ]     ◄── 分水岭二（收尾）：先取工作区产物，再按对象逐层找清理负责人！                           
      │                             （工具对象 / 模型 session / Agent 进程 / 沙箱容器 / 外部服务各有寿命）               
      ▼
    输出交回 rollout ──► 下游机制（#3 TITO 续接 · #14 自动化评估 · #8 异步缓冲队列）                                     
  ──────
  模块 2 · 全景坐标总表：9 仓 + Harbor 在 3 道分水岭上的完整落点                                                         
  
  三篇分水岭里每篇只拎了最典型的 3–5 个仓，主文里终于用一张 10                                                           
  行全景表把所有固定版本一次对齐（横向读一个框架的完整架构画像，纵向看同一维度的分化）：                                 
  
   框架（固定版本）       │ 分水岭一 ·      │ 分水岭二 ·                   │ 分水岭三 · 轨迹出口   │ 分水岭三 · 交付时机
                          │ 循环控制与接入  │ 沙箱范围与清理归属           │                       │
  ────────────────────────┼─────────────────┼──────────────────────────────┼───────────────────────┼─────────────────────
   Slime (540ea919)       │ 外部 CLI +      │ 工作区级（先取 git diff 再   │ 双通道（出口交退出码/ │ 题完交
                          │ Adapter         │ __aexit__ 删箱）             │ diff，Adapter 交      │
                          │ 代理转发        │                              │ samples）             │
   verl (1d367a4f)        │ 框架内          │ 工具级（release              │ 单通道（直接返回      │ 题完交
                          │ ToolAgentLoop   │ 工具对象，远端容器归服务端） │ AgentLoopOutput）     │
   Miles (8e419cc7)       │ 委托 Harbor     │ 工作区级（超时映射归         │ 适配出口交判定与      │ 题完交
                          │ Trial（内层可配 │ Miles，停环境归 Harbor       │ trial_dir（不含逐轮   │
                          │ CLI 代理）      │ fork）                       │ token）               │
   SkyRL (87d19653)       │ 委托 Harbor     │ 工作区级（SkyRL 关           │ 单通道（强校验        │ 题完交
                          │ Trial           │ session，Harbor 停环境）     │ rollout_details       │
                          │                 │                              │ 并展开 [0,0,1]）      │
   Relax (7ab2134b)       │ 子进程 +        │ 工具级（client.close 为      │ 元数据写              │ 题完交
                          │ 仓内透明 ReTool │ pass，服务归外层）           │ RELAX_OUTPUT_JSON（工 │
                          │ 脚本            │                              │ 具回包进脚本）        │
   AReaL (298412a4)       │ SDK             │ 回收 SDK 会话（Daytona       │ workflow 导           │ 题完 / 运行中事件
                          │ model_provider  │ 属独立配置路径）             │ interactions /        │
                          │ / Agent Service │                              │ Service 发事件与摘要  │
   ROLL (581046ab)        │ RockTBNativeEnv │ 工作区级 ROCK 沙箱（close()  │ 每 step 交            │ 逐轮 step
                          │ + anti_call_llm │ 调 stop_sandbox()）          │ observation / reward  │
                          │ 控制反转        │                              │ / done / info         │
   NeMo-RL (5e012b45)     │ 委托 NeMo Gym   │ 流结束关异步生成器；停 Gym   │ 返回任务行结果（rowid │ 按完成行流式交
                          │ actor           │ 走 shutdown()                │ x 归位）              │
   Prime-RL (0c846e03)    │ EnvWorker 委托  │ finally 释本地 slot          │ 结束交 episode        │ 题中推 trace delta
                          │ verifiers       │ 映射；沙箱归 verifiers 环境  │ head（可附完整        │
                          │ (run_slot)      │                              │ record）              │
   Harbor（九仓外执行层） │ Trial.run()     │ 持有 Environment，finally 按 │ 返回统一              │ 题完交
                          │ 托管所选 Agent  │ delete 停环境                │ TrialResult（供 Miles │
                          │                 │                              │ / SkyRL 各取所需）    │
  ──────
  模块 3 · 演化脉络与 3 条跨框架不变铁律（提炼“为什么会演化出这些实践”）                                                 
  
  用极短的两段把“现象”升维成“规律”：                                                                                     
  
  1. 三代实践的演化逻辑（注：是工程复杂度驱动的形态演化，不是严格年代先后，同一框架常并存多代入口）：                    
      • 形态 1 · 框架内置循环 + 工具级 RPC（verl、Relax）：最先服务数学代码执行 / 检索工具，循环透明可控、天然对齐训练   
      token。                                                                                                            
      • 形态 2 · 外部 Coding CLI 住进工作区沙箱 + 代理/反转接回（Slime、ROLL）：面向 SWE / 真实 Coding                   
      Agent，复用现成外部 CLI，被迫演化出代理转发（Slime）或控制反转（ROLL）把模型交互接回框架。                         
      • 形态 3 · 独立执行层解耦 + 流式交付（Miles/SkyRL → Harbor、NeMo-RL → Gym、Prime-RL → verifiers）：当镜像、沙箱、多
      Agent 与 Verifier 组合爆炸后，把执行和环境生命周期外包给标准执行层，并按需求分化出按题流式（提吞吐）与题中推       
      delta（在线监控排障）。                                                                                            
  2. 3 条跨框架通用的排障铁律（无论换哪个仓库都成立）：                                                                  
      • 三个维度互相独立：「循环归谁」「进程在哪」「轨迹从哪取」可以自由组合（Relax 独立进程仍可改循环；SkyRL            
      外包循环仍可从返回对象直接取逐轮 token）。                                                                         
      • 沙箱内改代码、沙箱外留轨迹时，销毁顺序不可逆：关箱前必须先提工作区产物（如 git                                   
      diff），模型轨迹若存在沙箱外则有独立寿命。                                                                         
      • 清理按对象分层，不能把单一 close/release 当成“环境已销毁”：工具对象、模型 session、Agent                         
      进程、沙箱容器、外部服务各有负责人和日志。                                                                         
  
  ──────
  模块 4 · 下钻导航与静态核查边界                                                                                        
  
  • 3 行直达入口分别指回三道分水岭（loop-control-and-model-routing.md、sandbox-scope-and-lifecycle.md、rollout-results-  
  and-trace-delivery.md）+ 1 行指回 README.md 下的 10 份固定版本报告 + 2 行证据边界声明。                                
  ──────
  请你监督确认两件事                                                                                                     
  
  1. 主文结构：上面这 4 个模块（主图 + 十仓全景坐标表 + 三代演化与三条铁律 +                                             
  下钻导航）的抽象高度和篇幅，是不是你心目中最终 agent-sandbox-harness-mechanism.md 该有的样子？有没有哪一块想增删？     
  2. 落盘后的收尾同步（等你确认主文定稿后再一并做）：                                                                    
      • 写完 agent-sandbox-harness-mechanism.md 后，是否把                                                               
      00-repo-reading/topics/post-training-infra/funnel_config/domains.json:105-111 的 topic_status 升为                 
      published（同时同步 README.md 与 mechanisms/README.md 的入口链接，current-reading-list.md 的 #1 仍保持 ☐           
      未读直到你确认读完）？                                                                   
这里是对应的 Gemini 给出的图
你觉得怎么样
````

#### 259 · 助手回复 · 2026-12-06 03:29:10

````text
我赞成 Gemini 把三篇 implementation 汇成一张机制图。它抓住了一个比上一版更好的地方：**分水岭二管的是一段资源寿命**。工作区在任务开始时准备，中间跨轮复用，CLI 退出后还要保留到 diff 取出。把这段寿命画出来，比只在图上放一个“沙箱”方框更能解释 Slime。

但作为最终主文，我会调整三处。

### 1. 主图保留一次任务的主线，把清理画在对应资源旁边

Gemini 的四步竖线容易读成“先拿齐结果与轨迹 → 再清理 → 最后交付”。**Slime 就是这条顺序的反例**：它先取 diff，再释放工作区，随后评分，最后才从 Adapter 会话导出 samples。verl 释放客户端工具实例又可能发生在单次调用结束时，整个 Agent Loop 还在继续。

我建议主图追一项任务，让三道分水岭标在读者真正要作判断的位置：

```text
rollout -- task + model endpoint --> executor
                                        |
                                +-------v--------+
                                |   Agent loop   | <---------+
                                +-------+--------+           |
                                        |                    |
                                    tool call         observation: 4
                                        |                    |
                                        +--> tool / workspace+
                                        |
                                   task finishes
                                        |
                                        v
                              executor return value
                                        |
                                        v
                       where does rollout get the trace?
                          /                         \
                 session record               return object
```

图上只需配三句中文，正好承接你已经读懂的内容：

- **① 看 `4` 回到哪里。** 收到工具观察后，谁决定发起下一轮模型请求？
- **② 看下一轮还依赖什么。** 工具调用结束后能释放哪个对象？如果下一轮还要测试刚改过的文件，工作区就得继续活着。
- **③ 停在执行器刚返回的一刻。** 打开返回对象，逐轮记录就在里面，还是 rollout 要凭会话 ID 另取？图中这两条支路表示调用方需要轨迹时的两种取法。运行中的事件可以在旁边标一条虚线。

**工具把 `4` 交回循环，执行器把任务结果交回 rollout。** 这两个不同的“返回”是整张图最值得保留的区别。#3 TITO、#14 评估、#8 队列放在文末做相邻专题导航即可；特别是评分，在 Slime 里发生于最终样本交付之前。

### 2. 十份证据保留，首屏用 Slime、verl、SkyRL 讲透

这三条路径已经足够检验主图是否好懂：

| 固定版本路径 | 谁决定下一轮 | 执行器刚返回，轨迹在哪里 |
|---|---|---|
| **Slime · Claude CLI** | 沙箱里的 CLI | `harness.run()` 返回退出码。rollout 另取工作区 diff 评分，再从 Adapter 会话取轨迹生成 samples。 |
| **verl · ToolAgentLoop** | 框架内的 Loop | `run()` 直接返回含 prompt IDs、response IDs 和 mask 的 `AgentLoopOutput`。 |
| **SkyRL → Harbor** | Trial 所选的 Agent | SkyRL 把任务交给 Harbor，仍然可以直接从 `TrialResult.agent_result.rollout_details` 取逐轮记录。 |

**第三行尤其重要**：只看 Slime 和 verl，读者很容易得出“外部 Agent 就得另取轨迹，框架内循环就能直接返回”的规律。SkyRL 让人一眼看出，**循环归属和返回接口要分别核对**。完整的九仓表放在这三行之后折叠，Harbor 单列为 Miles、SkyRL 调用的执行层。Miles 那一行写到“适配函数返回任务元数据与 `trial_dir`”即可，现有证据还不足以把 Slime 的 `finish_session` 画给 Miles。[Harbor 两个调用方的固定版本对照](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/03-harbor-trial-handoff.md)

### 3. 把“三代演化”改成“什么需求会改变设计”

这是我对 Gemini 方案最大的保留。固定提交能说明代码怎样工作，但不能单凭这些快照证明九仓经历了三代演化。即使撇开年代，“独立执行层 + 流式交付”也绑得太紧：Miles 可以委托 Harbor 并等待终态结果，Prime-RL 则能在题目进行中推送 delta。

用三个工程需求来收束更准确：**想修改逐轮决策，就找循环的控制点；想跨轮修改和测试同一份代码，就保住工作区；想训练或实时观察，就查调用方能拿到哪些数据、何时拿到。** 这样还能保留 Gemini 最有价值的排障思路：每次看到 `close`、`release` 或 `finish_session`，先说出它收尾的究竟是哪个对象。

我的结论是：**采用“任务主图 → 三个代表路径 → 按需展开九仓与 Harbor → 下钻链接”**。这个篇幅足以把 #1 写成独立机制，也足以让第一次阅读的人看懂。当前是设计审阅，专题继续保持 `draft`；等你审定主文，再同步 `published` 和导航。个人阅读进度仍按你的实际阅读单独记录。
````

#### 260 · 用户 · 2026-12-06 03:32:23

````text
把我和 Codex 的两套主文蓝图放一起辩证来看：Codex 纠掉了我方案里 3                                                      
  处真实硬伤（特别是主图的清理时序反例和“三代演化”的过度归因），而我的方案在「视觉锚点」「全景速查」和「排障铁律」上更有 
  抓手。两家一融合，正好是最佳终稿。                                                                                     
  ──────
  一、逐块辩证对比：各自好在哪、短板在哪                                                                                 
  
   模块        │ 我的优点（应保留）              │ Codex 的优点（应采纳）            │ 各自短板（要避开）
  ─────────────┼─────────────────────────────────┼───────────────────────────────────┼───────────────────────────────────
   1. 主图     │ 直接在图的关节标出 ①②③          │ 严格沿单次任务流画清两个“返回”（  │ 我的短板：四步竖线把“清理”画死在
               │ 三道分水岭，一眼看懂分叉在哪    │ 工具把 4 交回循环 vs              │ 最后一步，被
               │                                 │ 执行器把结果交回                  │ Slime（先删箱再导出样本）和
               │                                 │ rollout），不造假顺序             │ verl（单次调用完就
               │                                 │                                   │ release）直接证伪；Codex
               │                                 │                                   │ 短板：图里全是英文且未标出
               │                                 │                                   │ ①②③、清理位置和运行中虚线事件，看
               │                                 │                                   │ 图本身抓不住分水岭
   2. 框架总表 │ 一张 10 行表覆盖全部 3 道分水岭 │ 首屏只用 Slime / verl / SkyRL 3   │ 我的短板：首屏直接砸 10
               │ + 交付时机，适合复查全貌        │ 行就能打破“外部 Agent =           │ 行大表，初次阅读负担重；Codex
               │                                 │ 必须另取轨迹”的错觉，新人零压迫感 │ 短板：首屏 3
               │                                 │ ；且严守 Miles 证据边界           │ 行表只列了分水岭一和三，漏掉了分
               │                                 │                                   │ 水岭二（沙箱范围与清理时机）
   3. 抽象收束 │ 提炼出「3                       │ 用「什么工程需求改变设计」替代“三 │ 我的短板：“三代演化”单靠固定提交
               │ 条跨框架排障铁律」，面试和实战  │ 代演化”，既不依赖编年史假设，也不 │ 快照证不出来，且 Miles 委托
               │ 直接能用                        │ 硬绑“外包执行层 = 流式交付”       │ Harbor 并不流式；Codex
               │                                 │                                   │ 短板：三句需求总结偏文字，如果配
               │                                 │                                   │ 上 3 条排障铁律会更有力
  ──────
  二、融合两家长处的最终主文设计（4 段定型）                                                                             
  
  1. 融合版主图（用 Codex 的准确时序 + 我的中文关节锚点）                                                                
  
    rollout ── 任务 + 模型入口 ──► 执行器（内建循环 / 外部 CLI / 委托层）                                                
                                      │
                              ┌───────▼────────┐
                              │   Agent 循环   │◄───────────────┐  ◄── ① 分水岭一：拿到 "4" 后，                         
                              └───────┬────────┘                │      谁决定发起下一轮？                                
                                      │                         │
                                tool call                 观察结果 "4"                                                   
                                      │                         │
                                      ▼                         │
                              ┌───────────────┐                 │  ◄── ② 分水岭二：框住单次工具                          
                              │ 工具 / 工作区 ├─────────────────┘      还是整个工作区？                                  
                              └───────┬───────┘                        （按对象各自寿命清理，                            
                                      │                                 不一定等到最后）                                 
                                 任务结束         ┄┄ 运行中事件/delta ┄┄►（Prime-RL 等）                                 
                                      │
                                      ▼
                              执行器返回对象                                                                             
                                      │
                                      ▼                            ◄── ③ 分水岭三：打开返回值，                          
                            rollout 在哪里取轨迹？                      模型轨迹就在里面，                               
                             /                \                        还是去代理会话另取？                              
                      会话记录另取          返回对象自带                                                                 
                   （Slime / Miles*）     （verl / SkyRL）                                                               
  
  2. 首屏 3 仓精讲 + 折叠 9 仓与 Harbor 全景表                                                                           
  
  • 首屏只放 Slime / verl / SkyRL 三行，补齐全部 3 列：① 谁决定下一轮 | ② 沙箱范围与清理时机 | ③                         
  执行器刚返回，轨迹在哪里（一目了然又不压屏）；                                                                         
  • 紧接 <details> 折叠完整的「九仓 + Harbor 四维速查表」（Miles 严守“返回任务元数据与 trial_dir”，Harbor                
  单列为受托执行层）。                                                                                                   
  
  3. 抽象收束：「工程需求 → 设计选择」+「3 条跨框架排障铁律」                                                            
  
  • 需求驱动（采纳 Codex，弃用“三代演化”）：                                                                             
      • 想改写逐轮工具决策 → 把循环留在框架侧或透明可控脚本里；                                                          
      • 想跨轮修改并测试同一仓库 → 保住任务级工作区，严守「先取产物再删环境」；                                          
      • 要做训练或在线排障 → 先查轨迹走单通道还是双通道，再查运行中是否转发事件。                                        
  • 3 条排障铁律（保留我的，经 Codex 认可）：                                                                            
      1. 「循环归属」「进程位置」「轨迹出口」三个维度独立，不可互相推导；                                                
      2. 沙箱内代码改动与沙箱外会话轨迹寿命分离，关箱顺序不可逆；                                                        
      3. 每次看见 close / release / finish_session，先问收尾的究竟是五个对象里的哪一个。                                 
  

  4. 下钻与相邻专题导航                                                                                                  
  
  • 指向 3 道分水岭、README.md 的 10 份固定版本报告，以及相邻专题（#3 TITO、#14 自动化评估、#8                           
  TransferQueue），不强行把评分画在主图底端。                                                                            
  ──────
  这套融合蓝图同时接住了 Codex 的全部严谨纠偏和我原本的清晰度。你确认的话，我们下一步就可以正式起草 agent-sandbox-       
  harness-mechanism.md（先落草稿保持 draft 供你通读验收，等你验收通过再升 published                                      
  同步总表与导航）。你看这样安排合适吗？                                                                                 

这里的内容给出的是我考虑一下，你觉得他画这个，这个是 Gemini 生成内容，你觉得他画的内容好吗?
````

#### 261 · 助手回复 · 2026-12-06 03:32:31

````text
我赞成这版的整体设计。**最值得保留的是两个“返回”**：工具把 `4` 返回给 Agent 循环，执行器把任务结果返回给 rollout。前者意味着任务还可以继续，后者才引出你刚弄懂的问题——**打开这个返回对象，轨迹就在里面，还是要去会话记录另取？** 用这两个时刻串起三道分水岭，主图就有了清楚的阅读顺序。

不过，Gemini 的图还有三处会让读者沿箭头得出错误结论。我会在起草前改掉：

1. **“任务结束”应从循环或执行器引出。** 现在向下的箭头从“工具 / 工作区”通往“任务结束”，看起来像工具做完一次，整个任务就结束了。恰恰相反，工具返回 `4` 以后，循环有两条路：继续问模型，或者满足停止条件后交回任务结果。这是整张图最重要的一笔。
2. **运行中事件的虚线应从运行过程引出，指向调用方。** 原图把虚线放在“任务结束”旁边，终点还写着“Prime-RL 等”。读者容易看成事件在结束时才发生。Prime-RL 是实现这条路径的例子；箭头实际表示 **任务仍在运行 → worker 转发 trace delta → 调用方收到进展**。
3. **“会话记录另取”下面只放已核实的 Slime。** Miles 的证据确认了两件事：它给 Agent 配置 `session_url`，它的适配函数返回任务元数据和 `trial_dir`。这些证据还没有说明训练端最终怎样取回逐轮轨迹。把 `Miles*` 放到 Slime 身边，星号挡不住读者把两者记成同一种收尾方式。Miles 留在速查表里写清这个出口，反而更好懂。

修完以后，图最核心的几根箭头可以收成这样：

```text
rollout -> executor -> agent loop
                         |  ^
                         |  +--- observation "4" ---+
                         +--------- tool call ----> tool / workspace
                         |
                         +-- while running: event ........> caller
                         |
                         +-- stop: execution result ------> rollout
                                                              |
                                                      need the trajectory?
                                                       /               \
                                                session record      return object
                                                   (Slime)          (verl / SkyRL)
```

中文的 **① 谁决定下一轮、② 哪些资源要跨轮保留、③ 轨迹从哪取** 放在相应箭头旁边。② 尤其要保留“**CLI 已退出，工作区还得留到取完 diff**”这个 Slime 例子；它比笼统写“按生命周期清理”更能让人记住这道分水岭。

其余结构我认可：**首屏用 Slime、verl、SkyRL 三行覆盖全部三个维度，九仓与 Harbor 放进折叠表**。SkyRL 是值得保留的第三行，因为它用一个真实例子说明了“把执行委托给 Harbor，仍然可以从返回对象里直接取轨迹”。末尾的排障段落，用“看到 `close` 时，究竟关了什么？”这样的具体问题，比称为“铁律”更适合源码阅读；沙箱内外状态寿命分离，也应写明是 Slime 这条路径的结论。

**我的判断是，这版适合按上述三处修图后起草。** 先保持 `draft` 供你通读，验收后再升 `published`，这个节奏合适。
````

#### 262 · 用户 · 2026-12-06 03:43:31

````text
你点中了核心痛点：你想要的是「看图就能直接做出架构决策」，而不是「画个抽象空壳，逼你去图外读三段文字」。               
  
  把机制压到最简单，其实设计任何一个框架的 Agent Harness，本质上就只是拨动 3 个开关（做 3 个选择题）。与其画一张把 ①②③   
  硬塞在箭头旁边的抽象流程图，不如直接画一张把全部具体选项和对应框架都写进图里的「3                                      
  开关决策架构图」——只看这张图，不用读大段正文就能把整篇机制拿下：                                                       
  
                    ┌──────────────────────────────────────────────┐
                    │  目标：给定一道任务 + 模型入口，跑完交回结果  │                                                    
                    └───────────────────────┬──────────────────────┘
                                            ▼
    ┌──────────────────────────────────────────────────────────────────────────────┐
    │ 【开关 1 · 谁驱动多轮循环？】（拿到工具结果 "4" 后，谁决定发下一轮？）         │                                   
    │                                                                              │
    │  [A] RL 框架自己跑循环                  ──► verl (ToolAgentLoop)             │                                     
    │  [B] 外部 CLI/脚本/SDK 跑循环 + 接入口  ──► Slime · Relax · AReaL            │                                     
    │  [C] 沙箱 CLI + 反向传球包成 env.step   ──► ROLL (anti_call_llm)             │                                     
    │  [D] 整次委托外部执行层（内层可再套 B） ──► Miles/SkyRL→Harbor               │                                     
    │                                            NeMo-RL→Gym · Prime-RL→verifiers  │
    └───────────────────────────────────────┬──────────────────────────────────────┘
                                            ▼
    ┌──────────────────────────────────────────────────────────────────────────────┐
    │ 【开关 2 · 沙箱框住什么？何时清理？】（下一轮还要不要读改过的文件？）          │                                   
    │                                                                              │
    │  [A] 工具级沙箱（只跑单次代码 RPC）     ──► verl 教程 · Relax ReTool         │                                     
    │      └─ 清理：每次调用完释工具对象/客户端（≠ 远端容器已销毁）                 │                                    
    │                                                                              │
    │  [B] 工作区级沙箱（Agent + 仓库同住）   ──► Slime · Harbor · ROLL (ROCK)     │                                     
    │      └─ 清理：须先取工作区产物（如 Slime 先取 diff），最后再删容器            │                                    
    └───────────────────────────────────────┬──────────────────────────────────────┘
                                            ▼
    ┌──────────────────────────────────────────────────────────────────────────────┐
    │ 【开关 3 · 轨迹从哪取？多早交回 rollout？】（执行器返回时）                    │                                   
    │                                                                              │
    │  ▸ 轨迹出口（怎么拿到各轮 token）：                                           │                                    
    │    [A] 执行器只交结果/目录，轨迹去代理会话另取 ──► Slime（Miles 出口只交元数据）│                                  
    │    [B] 执行器返回对象直接自带逐轮 token        ──► verl · SkyRL              │                                     
    │                                                                              │
    │  ▸ 交付时机（与上面自由组合）：                                               │                                    
    │    [T1] 题完一次交（常规）          ──► Slime · verl · Miles · SkyRL         │                                     
    │    [T2] 谁先完先交（提批量吞吐）    ──► NeMo-RL（按完成行流式 + rowidx）     │                                     
    │    [T3] 题中推事件（在线监控排障）  ──► Prime-RL（on_trace 发 trace delta）  │                                     
    └───────────────────────────────────────┬──────────────────────────────────────┘
                                            ▼
                    ┌──────────────────────────────────────────────┐
                    │  交付：任务结果 + 模型轨迹 ──► 交回 rollout   │                                                    
                    └──────────────────────────────────────────────┘
  ──────
  为什么这张图比前面所有版本更适合「读图为主、少读文字」？                                                               
  
  1. 零“黑话占位符”：图里不再写空洞的“分水岭一/二/三”，直接把每个位置上有哪些选项 + 选完要注意什么 +                     
  哪个框架选了它全摊在眼前。                                                                                             
  2. 不再和运行时顺序打架：这是设计期三道选择题（选型装配面板），所以不会出现“画成先取轨迹再删箱、结果被 Slime           
  证伪”的时序硬伤；同时每个选项内部已经把最关键的清理/出口要点一句点透。                                                 
  3. 正文文字可以直接砍掉 70%：有这张总图镇场，整篇 agent-sandbox-harness-mechanism.md 只需要配：                        
      • 这 1 张总图（看清全局设计空间）；                                                                                
      • 1 张 3 行组合示例表（Slime = B + B + A/T1、verl = A + A + B/T1、SkyRL = D + B +                                  
      B/T1，一眼看懂三道开关如何拼出完整框架）；                                                                         
      • 1 个折叠的 9 仓 + Harbor 速查表与下钻链接。                                                                      
  
  ──────
  顺便回答你问的「如何彻底解决不喜欢读大段文字、想画更好的图？」                                                         
  
  纯 ASCII 受限于黑白字符，最适合在 Terminal 里看；如果你平时主要在 VS Code 预览 / Obsidian / GitHub / 浏览器            
  里读这些笔记，有两个视觉效果高一个量级的升级选项：                                                                     
  
  1. Mermaid 彩色架构图（直接写在 .md 里就能渲染色块、分组框和虚线边，维护成本最低，改一个字不用重画图）；               
  2. 独立 SVG 图（就像你之前给 trajectory-management/diagrams/ 画的那 6 张 SVG，视觉最干净，适合定稿后沉淀）。           
  
  你平时主要是 在 Terminal 直接看 Markdown，还是 在编辑器 / Obsidian / 网页看渲染后的图？如果你认可上面这张「3           
  开关选项图」的画法，告诉我你偏好的图格式（ASCII 保留 / 加 Mermaid / 画 SVG），我们就按这个极简少字版本直接起草 agent-  
  sandbox-harness-mechanism.md。           
这个是 Gemini 对你的回复，你觉得有什么对的地方。
````

#### 263 · 助手回复 · 2026-12-06 03:43:39

````text
我赞成 Gemini 最重要的改动：**把主图画成三个设计问题，让读者直接对照真实实现。** 你前面真正想弄清楚的，就是“工具返回 `4` 后谁继续跑”“下一轮还要保留什么”“执行器刚返回时从哪里取轨迹”。把这三句话直接写进图，比只在箭头旁标 `①②③` 更容易读。

我尤其赞成它提出的**三行组合示例**。这张表甚至可以放在选项图前面，因为横着读完一行，就能看到一套完整实现：

| 具体路径 | 工具返回后，谁继续？ | 下一轮保留什么？ | 执行器刚返回，轨迹在哪？ |
|---|---|---|---|
| **Slime · Claude CLI** | 沙箱里的 CLI | 同一个 CLI 和 Git 工作区，退出后先取 diff | `harness.run()` 交回退出码，rollout 去 Adapter 会话取轨迹 |
| **verl · 教程工具** | 框架里的 `ToolAgentLoop` | Loop 保留对话，每次把代码发给工具服务 | 直接读 `AgentLoopOutput` 的 token IDs 和 mask |
| **SkyRL → Harbor** | Trial 所选的 Agent | Harbor 管任务环境，SkyRL 管模型会话 | 直接读 `TrialResult.agent_result.rollout_details` |

**这三行比 `Slime = B+B+A/T1` 更值得保留。** 从 Slime 横读，你能解释为什么 CLI 退出后还要去 Adapter 找轨迹；从 Slime 纵向看到 SkyRL，你又能发现，**两家都让外部 Agent 执行任务，却在不同地方取轨迹**。这是整张机制图最有价值的对照。

Gemini 的选项图还需要收准三处：

- **第一个问题里，“委托 Harbor”可以和“外部 CLI 驱动循环”同时成立。** 外层把整道题交给 Harbor，内层仍可由 Claude CLI 决定下一轮。图里适合把“整次任务交给谁”画成外框，把“工具返回后谁继续”放在框里。这样读者不会误以为 B 和 D 必须二选一。
- **清理动作要写到具体对象。** verl 的 `release` 作用于本次工具实例；Relax 的 `client.close()` 在 episode 收尾时调用，该版本还是空实现。两者可以共用“工具服务执行代码”这个选项，却不能共用“每次调用完就释放客户端”这句话。
- **交付时机要标明观察的是一题还是一批。** NeMo-RL 可以等每道题完成，同时把一批里先完成的那道先交出去。Prime-RL 则能在一道题尚未完成时推事件。最后的输出框写成“**rollout 收到本接口约定的结果**”更准确：Miles 的适配出口交元数据和目录，Slime 的外层 rollout 才交含轨迹的 `samples`。

所以我会采用 Gemini 的**少文字、选项直接入图、九仓证据折叠**这三点。主文用**一张三问图 + 一张三行实例表**就足以站住。图上每个选项写动作和对象，读者看见“去 Adapter 会话取”或“打开 `TrialResult` 取”，就已经知道这项架构选择具体意味着什么。
````

#### 264 · 用户 · 2026-12-06 03:45:14

````text
你会如何构建这里的图?
````

#### 265 · 助手回复 · 2026-12-06 03:45:23

````text
我会画成一张**三问对照图**。图顶端放一句话：**给 rollout 一道任务和一个模型入口，设计者需要决定谁推进任务、哪些状态要留下、结果从哪里取。** 三个问题并排展开，彼此之间不画箭头，这样不会被读成三个先后执行的步骤。

```mermaid
flowchart TB
    H["Agent Harness<br/>给定一道任务和模型入口，跑完后向 rollout 交付结果"]

    H --- Q1["① 工具返回 4 后，谁发起下一轮？"]
    H --- Q2["② 下一轮还要用什么，何时可以释放？"]
    H --- Q3["③ 执行器刚返回，去哪里取模型轨迹？"]

    Q1 --- C1["verl：ToolAgentLoop 收到工具消息<br/>由框架状态机继续生成"]
    Q1 --- C2["Slime：Claude CLI 收到工具结果<br/>由 CLI 向 Adapter 发下一次请求"]
    Q1 --- C3["SkyRL → Harbor：外层等待整个 Trial<br/>内层由选中的 Agent 推进"]

    Q2 --- S1["verl 教程：对话留在 Loop<br/>一次送一段代码，回来一份输出<br/>工具实例释放，远端服务管理容器"]
    Q2 --- S2["Slime SWE：CLI 和仓库跨轮保留<br/>CLI 退出 → 取 diff → 释放工作区"]

    Q3 --- R1["另取 · Slime<br/>harness.run 返回退出码<br/>rollout 从 Adapter 会话取轨迹"]
    Q3 --- R2["直接取 · verl / SkyRL<br/>打开 AgentLoopOutput 的 token IDs<br/>或 TrialResult 的 rollout_details"]
    Q3 --- R3["仅交任务结果 · Miles 的适配出口<br/>返回评分、状态、指标和目录<br/>这个字典没有逐轮 token 字段"]
```

这张图里，我最想让读者一眼看到的是 **SkyRL 在①和③的位置**：它把任务委托给 Harbor，却能直接从 `TrialResult` 取逐轮轨迹。再回头看 Slime，同样由外部 Agent 跑任务，`harness.run()` 却只交退出码。**这两个例子摆在一起，就解释了为什么“谁控制循环”和“轨迹从哪里取”值得各画一栏。**

**“多早交付”我会单独画成一条很短的时间图。** 用同一批里的两道题做例子：A 已完成，B 正在跑第二轮。

| 此刻看哪个接口 | 上层能看到什么 |
|---|---|
| **Slime · B 的训练样本** | Adapter 已经在记 B 的轨迹，最终 `samples` 等 B 结束并得到 reward 后交付。 |
| **NeMo-RL · 整批结果流** | 先交已完成的 A，用 `rowidx` 对回输入，B 可以继续跑。 |
| **Prime-RL · B 的事件流** | B 还在跑，就可以收到带 `request_id` 的 trace delta；结束时再收 episode head。 |

这样读图时有两个明确的停顿：**第一张图看“去哪里取”，第二张图看“现在能取到什么”**。主图保留 Slime、verl、SkyRL 三个视觉锚点，Miles 用来交代“这个出口只有任务结果”的证据边界；其余仓库放进折叠速查表。以上是主图预览，尚未写入机制主文。
````

<a id="learning"></a>

### 机制怎样提纯，仓库覆盖与专题文件怎样分工

#### 266 · 用户 · 2026-12-06 03:53:25

````text
虽然我感觉在阅读过程中，通过书中各种不同的 implementation 过程，大概清楚了，但总有种感觉：我其实是了解了各种不同的框架，但我觉得似乎我最后想要知道的，只是其中的一种到底是如何实现的。好像就是我们在通读 SLIME 的过程中的一种感觉，或者说 Harvest 的一种感觉。我在想，如果我们在学习一种机制，当前的内容是否是最好的呢？
还是说，我们应该通过别的方式来学习？如果你是一位专业、资深的软件工程师以及教育学家，你会如何考虑这一点？
````

#### 267 · 助手进度 · 2026-12-06 03:53:30

````text
我会用仓库里的 `repo-reading-order` 阅读方法来判断：如果目标是能独立解释一种实现，现有的三篇横向对照应该在什么时候读，哪一段值得沿源码亲自走通。
````

#### 268 · 助手回复 · 2026-12-06 03:53:44

````text
**如果你的目标是“我想真正看懂一种 Agent Harness 是怎么实现的”，我会调整现在的学习顺序。** 现有材料适合回答“不同框架有哪些设计选择”，但把三道分水岭和九仓对照放在最前面，会让你花很多精力记住谁选了什么。等你想在脑子里从头跑一遍任务时，还得自己把散落在三篇文章里的 Slime 拼回来。

这次讨论里已经有一个很具体的信号。你看了好几轮“路线 A / 路线 B”，真正弄清区别是在你说出这句话的时候：**“Agent 跑完只告诉我跑完了，我要去会话记录找轨迹；另一种是打开返回对象就能取到。”** 这时你把自己放在了调用方的位置，知道手里有什么、下一步要去哪里找。对你这次的学习目标，这比记住四个框架各属哪一类更有价值。

### 我会这样学这一项机制

**第一，选 Slime 作主例，只走通一道题。** 你已经读过它，无须从建箱和安装 CLI 重新开始。就停在这行你最熟悉、也最有解释力的代码上：

```python
agent_exit_code = await harness.run(sb, ...)
```

围绕它只追三个问题：**它在等什么？它等待期间，谁还在工作？它返回以后，rollout 还缺什么？** 第一问带你找到沙箱里的 CLI；第二问带你看到 CLI 多轮请求模型、Adapter 留下会话轨迹；第三问带你看到退出码已经拿到，但还要从工作区取 diff、评分，再从会话导出 samples。沿着一行真实代码，前面三道分水岭就自然连起来了。[Slime 单任务源码细读](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/01-slime-sandbox-cli.md)

**第二，用一个故障检验自己有没有走通。** 我会选这道题：**“CLI 正常退出，Git diff 也取到了，但训练端没有收到 samples。你先查哪里？”** 如果你能指出“先确认评分是否完成、是否走到 `finish_session`；再按本次 `session_id` 查 Adapter 有没有记录有效生成”，你已经在用这个机制排障了。这比照着图复述所有框更接近工程上的理解。

**第三，只换一个实现，只对照一个问题。** 打开 verl，先只看：“上一例要去 Adapter 会话里取的生成记录，在这里从哪里拿？”读到 `ToolAgentLoop.run()` 返回的 `AgentLoopOutput` 里已经有 prompt IDs、response IDs 和 mask，就可以停。此时再回看分水岭三，你能把两个具体返回值放到同一个问题下比较。若以后关心的是“谁创建环境、超时后谁收尾”，再把 **Harbor 的一次 Trial** 换成主例。**主例随想弄懂的工程问题来选。**

### 我会怎样安排最终的 mechanism 主文

我会把之前提议的“三开关决策图”**放到复习位置**。正文第一屏只给一条阅读路线：

**先跟 Slime 跑完一道题 → 用一个故障检查自己的理解 → 用 verl 对照一个关键返回值 → 最后看三道分水岭和九仓速查。**

作为研究者，先核查九仓，能避免把 Slime 的做法误当成通用规律。作为学习者，你完全可以**先吃透一仓，再用另一仓检验自己提炼出的规律**。这两种顺序服务不同的目的，材料也可以同时支持它们。

对你现在这个阶段，我会用一个朴素的停止标准：**合上文档，你能沿一项任务说清谁在等谁、数据存在哪里，以及少了某个结果该先查哪段源码。** 达到这里，这一种实现就值得算作读通了；其余框架可以等真正需要比较时再打开。
````

#### 269 · 用户 · 2026-12-06 03:56:40

````text
其实，我一开始想到有一种出入。我开始在想的是，我不希望阅读某一个特定的框架。框架提炼出来、提纯的那个内容，是适应于某一个特定框架的。但是在这里，我看到的是我把各个框架对于某一个“如何起 Agent 的沙箱和工具环境”放在了一块。

但是其实我没有……我现在或许提炼出来了：不同的设计会有怎样不同的选项和分支，但是没有提纯出来最纯的一个步骤。或者说，这种东西本身是根据其中的一种特定的实现，来得到对应的某种判断的。

那么，如果作为一种学习者，我应该如何学习对应的某个 mechanism 呢？这一点是我不太清楚的。
````

#### 270 · 助手回复 · 2026-12-06 03:56:50

````text
我上一轮把你的目标理解成了“先吃透 Slime”。你现在说清楚了：**你想学的是，即使把 Slime、verl、Harbor 这些名字全部擦掉，我还能说清这套机制怎样工作。** 现有三篇 implementation 已经提炼出了设计分支，但读者还得自己从分支里拼出共同的那一步。这是材料真正缺的一层。

对 #1 Agent Harness，我会先给你下面这个最小模型。

### 把框架名擦掉，一次任务怎样走通？

| 时刻 | 必须完成的交接 | 用一道题来理解 |
|---|---|---|
| **接手任务** | 让执行者拿到任务、模型入口，以及本题需要的工具或工作区。 | Agent 收到“修好这个测试”，知道去哪里问模型、在哪里读写代码。环境可以现建，也可以复用。 |
| **推进一轮** | 把模型提出的动作交给能执行它的环境，再把执行结果交回本次交互，让负责循环的一方决定下一步。 | 模型要求“运行测试”；工具返回“第 8 行断言失败”；下一轮能据此决定去读第 8 行。 |
| **交回任务** | 当循环决定停止，让调用方取得约定的结果。仍依赖工作区的产物，要在释放它前取出。 | 调用方可能拿到补丁、运行状态或逐轮记录。具体拿哪一种，由这个接口的用途决定。 |

如果你要找**最纯的一个步骤**，我会让你先抓住表里的第二行：

> **模型提出一个动作 → 环境执行这个动作 → 执行结果回到同一次交互 → Agent 据此决定下一步。**

这一步解释了**为什么要有 Harness**。光把 Agent 放进容器，只解决了“它在哪里运行”。假如测试确实跑出了“第 8 行断言失败”，但这条反馈没有回到负责下一轮的地方，容器可以很健康，模型也可以很健康，**这道题还是推进不了**。反过来，只要这次交接成立，循环住在框架里还是 CLI 里、工具是本地调用还是远端服务，就都有了选择空间。

### 作为学习者，怎样得到这个模型？

我建议采用一个很具体的顺序：**追一个交接 → 换一种实现 → 判断什么仍然必须成立。**

1. **先追一个数据，而非通读一仓。** 就追“第 8 行断言失败”这一条反馈。只问：谁产生它？谁收到它？收到后什么动作才变得可能？追到下一轮能使用这条信息，就先停。
2. **换一个实现，只核对同一件事。** 在 verl，这条反馈由框架循环写进工具消息；在 Slime 的 Claude CLI 路径，它随 CLI 的后续请求进入 Adapter。具体函数和进程都换了，**下一轮要获得上一次动作的结果**这个关系还在。此时你学到的已经能跨框架使用。
3. **用一个反例检验自己提炼得够不够准。** 如果去掉“每道题新建一个容器”，工具仍然可以通过共享服务执行，说明新建容器属于实现选择。如果去掉“把执行结果交回本次交互”，下一轮就无法根据刚才的测试结果行动，说明这条交接属于当前机制的核心。

所以，我会把最终 mechanism 主文的顺序定成：**先用一道无框架名的题讲通最小交接，再用两个固定版本证明这条交接可以落在不同位置，最后才放三道分水岭。** 九仓报告给抽象提供证据，三道分水岭帮你做设计选择；你作为学习者，第一遍真正要带走的，是**哪一步一旦断掉，这项任务就走不下去，以及为什么**。
````

#### 271 · 用户 · 2026-12-06 03:57:49

````text
──────────────────────────────────────────────────────────
> › 虽然我感觉在阅读过程中，通过书中各种不同的 implementation 过程，大概清楚了，但总有种感觉：我其实是了解了各种不同
    的框架，但我觉得似乎我最后想要知道的，只是其中的一种到底是如何实现的。好像就是我们在通读 SLIME 的过程中的一种感
    觉，或者说 Harvest 的一种感觉。我在想，如果我们在学习一种机制，当前的内容是否是最好的呢？
    还是说，我们应该通过别的方式来学习？如果你是一位专业、资深的软件工程师以及教育学家，你会如何考虑这一点？

▸ Thought for 39s, 2.8k tokens

  你刚刚捕捉到的这种感觉，恰恰是一个成熟工程师最敏锐的学习直觉。                                                         
  
  站在资深软件工程师和学习科学（教育学）的双重视角，我直接给你最诚实的答案：当前这种「九仓横评 + 三道分水岭 +            
  总图」的内容，是极好的“行业地图”，但单靠它绝对不是学懂一个机制最好的方式——甚至如果后面 19                              
  个机制都照这个规格做，反而会拖垮你的真实掌握度。                                                                       
  ──────
  一、为什么你会产生这种「看懂了好多框架，但还是不踏实」的感觉？                                                         
  
  这在认知心理学和工程教育里有一个很经典的现象，叫 「横向调研的漂浮感（Survey Vertigo）」：                              
  
  1. 工作记忆被“切命名空间”吃光了：过去几轮我们横跨了 10                                                                 
  个仓库、几十个不同的类名和函数名。大脑一直在做“分类、贴标签、比边界”，这是识别层（Recognition）的工作——看的时候频频点头
  觉得“我都懂了”，但因为没有沿着任何一条真实代码链走透数据结构、异步状态机和异常处理，脑子里并没有长出一个可运行的心理模 
  拟器（Runnable Mental Model）。                                                                                        
  2. 你怀念读 Slime / Harbor                                                                                             
  时的踏实感，原因极其简单：那时候你只盯一个系统，亲眼看着一个对象从创建、传递、报错到销毁的每一行代码。只要把 1         
  个真实系统打穿到底，你的脑子里就有了“母版”——之后哪怕碰到 8 个新框架，你只需要看一眼“它和我的母版差在哪”，3             
  分钟就能吸收，完全不累。                                                                                               
  3. 警惕「整理者的勤奋陷阱（Collector's Fallacy）」：把文档打磨得像出版物一样严谨、覆盖 9                               
  个仓库的每一个细节，很容易产生“我已经学了很多”的错觉；但对工程师和面试来说，能把 1                                     
  个真实系统的正常路径、超时异常、清理代码讲到行级（甚至手写 50 行最小原型），远胜过能背出 9 个仓库的功能对照表。        
  ──────
  二、资深工程师 + 教育学家会怎么设计「学透一个机制」？                                                                  
  
  原则只有六个字：「一井打穿，余者看差」（Anchor-First，先深后广，而不是先广后深）：                                     
  
   阶段                │ 占比 │ 具体做什么                                         │ 为什么有效（教育学 / 工程依据）
  ─────────────────────┼──────┼────────────────────────────────────────────────────┼─────────────────────────────────────
   1. 看 5 分钟地图    │ 10%  │ 只看 1 张总图（比如刚画好的 3                      │ 建立先行组织者（Advance
                       │      │ 开关总图），知道这个机制有哪些主要选择即可，绝不展 │ Organizer），防止钻进代码后迷路。
                       │      │ 开读 10 份报告。                                   │
   2. 钉死 1           │ 55%  │ 只挑 1 个最贴合目标岗位的真实代码路径（如 Slime 或 │ 建出可运行的心理模型；单命名空间、
   个主力实现读穿代码  │      │ verl 或                                            │ 低认知负荷、深度到位。
                       │      │ Harbor），沿调用栈读透真实源码：数据结构、控制流、 │
                       │      │ 并发/超时、失败清理。                              │
   3. 闭卷输出 /       │ 20%  │ 关掉笔记，用自己的话讲通「1 条正常交接 + 1         │ 生成效应（Generation
   最小代码验证        │      │ 个失败场景」，或用 40–60 行纯 Python               │ Effect）：能不能讲出来、写出来，是
                       │      │ 写个最小可运行骨架（例如极简 ToolAgentLoop 或      │ 真懂和假懂的唯一试金石。
                       │      │ Adapter + Sandbox 超时回收）。                     │
   4. 拿母版扫 1–2     │ 15%  │ 带着你的“母版”回头只看 1                           │ 迁移学习：把 9 个仓库压缩成「1
   个对照仓（只看      │      │ 个最能打破盲区的对照实现（比如读完 Slime 后，只看  │ 个母版 + 2 条核心差异」。
   Diff）              │      │ verl 怎么在框架内跑循环，或只看 SkyRL 怎么从       │
                       │      │ Harbor 取回逐轮 token）。                          │
  ──────
  三、回头看现在的 #1，以及后面剩下的 20 项该怎么调整？                                                                  
  
  1. 已经建好的 #1（10 仓报告 + 3 篇分水岭 + 3 开关总图）没有白做，但角色要摆正：                                        
      • 它现在是你极好的一本“架构工具书 / 面试速查字典”；                                                                
      • 但对你自己真正掌握 #1 来说，还差最踏实的那一步——选 1 个你最想吃透的具体实现（比如 Slime 的 coding_agent_rl       
      全链路，或者 verl 的 ToolAgentLoop 源码，或者 Harbor Trial.run()），直接下钻读穿真实代码（甚至写一个 50            
      行最小原型跑一下超时取消和清理），那股“不踏实的感觉”立刻就会消失。                                                 
  2. 从下一项 #14 自动化评估 开始，立刻把节奏从「9 仓重工业调研」切回「1 主仓深读 + 1 对照仓看差」：                     
      • 清单里还有 19 个机制要过，不要再为每个机制先写 10 份报告、3 篇分水岭、反复打磨出版级措辞；                       
      • 每个机制只做 3 步：选 1 个主力仓把源码读穿 + 挑 1 个反差最大的对照仓看 Diff +                                    
      你闭卷讲通一个正常场景和一个失败场景，过关就果断勾 ☑ 已读 进入下一项。等你真正读完 3–4 个机制，反而比现在整理完 10 
      份报告扎实得多。                                                                                                   
  
  ──────
  现在的两个具体选择，看你当下最想补哪一块踏实感：                                                                       
  
  1. 就地把 #1 的“那一口井”打穿：选 verl ToolAgentLoop、Slime coding_agent_rl 或 Harbor Trial.run() 中的任意 1           
  个，我们直接按源码（或写一个 50 行最小 Python 原型）走通「启动 → 工具调用 → 超时取消 → 清理回收」，让你亲手摸到实感；  
  2. 把 #1 先按现有成果收口，立刻用新节奏开打下一项 #14 自动化评估（只钉 1 个主力仓如 Slime/Harbor Verifier              
  读穿代码，不再铺 9 仓）。                                                                                              
  
  你更想先打穿 #1 的哪一个具体实现，还是直接带着新节奏切去 #14？                                                         

这个是 Gemini 生成的对应内容，你觉得是否合适？
````

#### 272 · 助手回复 · 2026-12-06 03:58:00

````text
**Gemini 的建议适合“读透一个实现”，但只解决了你问题的一半。** 我会保留它的两点：沿真实代码追一条数据，用一个失败场景检验理解。我会改掉它最核心的安排——你已经明确说了，你想提纯的是跨框架的 mechanism。如果把 Slime 或 Harbor 整条链读穿设成第一目标，很可能读完更熟悉这个框架，却仍然不知道哪些步骤换个框架也必须成立。

我上一轮给出的“模型提出动作 → 工具执行 → 观察回到下一轮”，其实也还差一层。**那句话解释了 Agent Loop 怎样工作。你问的 Agent Harness，还要解释：rollout 把任务交给哪个执行者，执行者怎样拿到模型和工具环境，以及执行结束后，rollout 凭什么取回这一次任务的结果。** 这才是这个专题值得单独学的东西。

### 我会怎样学 #1

**先钉一道题，让框架来回答它。** 比如：“模型要求跑测试，测试回报第 8 行失败。谁把这条反馈交到下一轮？最后，谁把这次任务的结果交回 rollout？”只追这条反馈和最后那个返回值，就够开始了。

| 读哪一小段 | 能提炼出什么 |
|---|---|
| **verl** 把工具反馈追加到消息，再继续生成 | 看清第一次交接：工具已经执行完，Agent 的任务仍在继续。 |
| **Slime** 的 CLI 在下一次模型请求里带回工具反馈，而 `harness.run()` 最终交回退出码 | 同样的交接可以跨进程发生。同时看清第二次交接：执行器结束与工具返回，是两个不同的事件。 |
| **SkyRL** 从 Harbor 的 `TrialResult` 里直接读取逐轮记录 | 检验抽象的边界：使用外部执行者，也可以从返回对象里直接取轨迹。Slime 的 Adapter 是一种实现选择。 |

然后合上文档，只问一个工程问题：**“工具日志里明明有‘第 8 行失败’，模型下一轮却继续声称测试通过。你先查哪里？”** 如果你想到的是“先看那条反馈有没有进入**同一次任务的下一轮输入**”，再根据实现去查 verl 的消息追加或 Slime 的下一次 CLI 请求，你就已经在用机制定位问题了。此时换个新框架，即使函数名全陌生，你也知道自己要找哪一段代码。

Gemini 给的 `55%`、`40–60 行原型` 可以当练习选项；我不会把它们定成学习标准。“Survey Vertigo”这类标签也无需当成正式的学习科学诊断。对你而言，更有说服力的证据来自刚才真实发生的那一刻：**一旦把问题改成“我刚等完哪个函数，现在手里有什么”，你就说清了之前几张分类图都没说清的区别。**

所以我对现有材料的建议是：**研究时保留九仓采证；学习时先读一个交接，用第二个实现找出不变量，再用一个反例剔除过度概括。** 对 #1，最近的下一步也不必是重读 Slime 全仓或立刻切去 #14。最值得补的是主文第一页：让你擦掉所有框架名，仍能画清**工具把观察交回 Agent、执行器把任务结果交回 rollout**这两个返回。三道分水岭放在它后面，到那时每一种设计选择都有了具体含义。
````

#### 273 · 用户 · 2026-12-06 03:58:55

````text
在这之前，其实我有一个想问的：Slime 是否包含了我们现在需要学的所有部分？应该怎么做？
````

#### 274 · 助手进度 · 2026-12-06 03:58:59

````text
我会分两个范围核对：Slime 的 Coding Agent 示例能否走通当前的 #1 Agent Harness，以及它在整张阅读清单里覆盖到哪里。这样可以判断哪些内容值得在 Slime 里读，哪些需要换一个实现来验证。
````

#### 275 · 助手回复 · 2026-12-06 03:59:16

````text
**如果你问的是当前的 #1 Agent Harness，Slime 足够把一条完整任务链学清楚。** 它能让你看到谁启动 Agent、沙箱里保留什么、工具结果怎样进入下一轮模型请求，以及任务结束后怎样取 diff、评分、交回 samples。**有一段在 Slime 源码之外：Claude CLI 收到 `tool_use` 后，内部怎样选中并调用具体工具。** Slime 能看到 CLI 收到模型回复，也能看到下一轮请求带回 `tool_result`，中间那段由 CLI 实现。[Slime 固定版本报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/slime.md)

**如果你问的是整份 21 项岗位阅读清单，Slime 可以做多数专题的起点，但覆盖不了全部。** 我按稳定机制 ID 核对了现有矩阵：Slime 在 21 项中有 **18 项**标为已检出主线合入，另 3 项是 **#10 LoRA 在线发布、#11 Tinker 训练服务化接口、#15 推理路由与自适应并发**。这里的数字表示当前证据底座检出了什么；一个大类有合入记录，也不保证它的每个子问题都能在 Slime 里读透。[岗位阅读清单](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md) · [九仓覆盖矩阵与符号口径](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:12)

**对眼前的 #1，我建议只做一次有目的的跨仓阅读：**

1. **在 Slime 追一个结果 `4`。** 从 `await harness.run(...)` 出发，区分两个返回：`4` 随 CLI 的后续请求回到 Adapter；CLI 最终退出时，退出码才回到等待中的 rollout。再看 rollout 从哪里取 diff、从哪里取轨迹。这一步足以画清一次任务的边界。[Slime 单任务细读](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/01-slime-sandbox-cli.md)
2. **只在看不见的那一段切到 verl。** 问一个问题：“如果工具分派由框架自己写，`call` 怎样变成下一轮能读到的工具消息？”沿 `_call_tool → ToolResponse → role="tool"` 读到回填就停。你补到的是一种可直接检查的工具循环实现，也由此看出 Slime 的 CLI 和 Adapter 是具体设计选择。[verl 固定版本报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/verl.md)

**读到哪里算够？** 给你一条新故障：“工具明明算出了 `4`，模型下一轮却没看到。”如果你能先定位到**工具观察交回下一轮输入**这一处，再分别指出 Slime 查 CLI 发来的请求、verl 查 Loop 追加的工具消息，你就已经从两个框架里提炼出了同一个机制。到这一步，#1 的核心学习目标已经清楚；Harbor 可以留到你具体要问“整项任务委托出去，谁负责环境收尾”时再读。
````

#### 276 · 用户 · 2026-12-06 03:59:18

````text
不，我的意思是他是否包含当前 current reading list 当中的所有内容，或者说直接包含 readme 当中所有的内容？
````

#### 277 · 助手进度 · 2026-12-06 03:59:21

````text
我会直接核对两个清单的 Slime 列，分别给出 21 项岗位清单和 30 项机制总表的覆盖数与缺项。
````

#### 278 · 助手回复 · 2026-12-06 03:59:26

````text
**没有全部覆盖。** 按专题 README 的九仓矩阵逐项核对，Slime 在岗位阅读清单里有 **18/21 项**检出主线合入，在完整机制总表里有 **24/30 项**检出主线合入。

| 范围 | Slime 已检出主线合入 | 有 Open / RFC 进展 | 当前底座未检出主线合入 |
|---|---:|---:|---:|
| [current-reading-list.md 的 21 项岗位机制](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md) | **18** | 0 | **3** |
| [README.md 的 30 项机制总表](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/README.md:12) | **24** | **1** | **5** |

**21 项岗位清单中，Slime 未检出主线合入的三项**是 **#10 LoRA 在线发布 / Multi-LoRA RL**、**#11 Tinker API / 训练服务化接口**、**#15 推理路由演进（PD 分离 / Dynamo / 自适应并发）**。

扩大到 **README 的 30 项**，除上述三项外，还有两项未检出主线合入：**Shared-Prefix Packing / Tree Training** 和 **Megatron-Bridge 统一桥接 + QSA / Chunked Loss**。另有一项 **RL 专用融合 Kernel** 只检出 Open / RFC 进展。

这里的覆盖数按仓库现有证据矩阵统计。`—` 表示本次证据底座未检出主线合入，不能据此断言 Slime 永远没有相关代码；`✅` 也只说明该机制有合入证据。阅读清单另列的 **Python asyncio 与并发工程、Kubernetes 与容器集群排障**是表外基础，不计入 21 项。
````

#### 279 · 用户 · 2026-12-06 04:00:21

````text
所以，再看一下，那些没检测出来的，在verl中实现了吗
````

#### 280 · 助手进度 · 2026-12-06 04:00:26

````text
我会查刚才列出的六项在 verl 列里的状态，再对照对应的 PR 或固定版本源码，说明每项具体实现了哪一部分。
````

#### 281 · 助手回复 · 2026-12-06 04:00:50

````text
**就 `current-reading-list.md` 里 Slime 未检出的三项而言，verl 可以补上 #10 LoRA 在线发布和 #11 Tinker 风格训练接口。#15 能补到 Prefill/Decode 分离，但清单重点要求的“根据服务积压自动收紧、恢复并发上限”，这次没有在 verl 中核实到。** 这一点只看覆盖矩阵会漏掉：矩阵把 verl 的 #15 标为 `—`，固定提交里却已经有可选用的 PD rollout 实现。

我把刚才涉及的六项都对照了专题采用的 verl 提交 `1d367a4f`：

| Slime 的缺项或在研项 | verl 矩阵 | 固定版本里实际能读到什么 |
|---|---|---|
| **#10 LoRA 在线发布 / Multi-LoRA RL** | ✅ | vLLM rollout 接收 adapter 权重，构造 `TensorLoRARequest`，调用 `add_lora`。可以读通“训练侧更新的 adapter 怎样装到推理侧”。多租户版本路由与旧版本回收还要分别核查。[verl 源码](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/workers/rollout/vllm_rollout/utils.py#L386-L396) |
| **#11 Tinker API / 训练服务化接口** | ✅ | `TinkerTrainingWorker` 明确拆出 `forward_backward()` 和 `optimizer_step()`。适合学习调用方怎样分步驱动训练；这里核实的是 Tinker 风格的 worker 接口。[verl 源码](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/workers/engine_workers_tinker.py#L110-L189) |
| **#15 PD 分离 / Dynamo / 自适应并发** | — | **PD 分离有实现**：开启配置后，rollout 会选 `SGLangPDReplica` 或 `vLLMPDReplica`。这回答了“prefill 和 decode 怎样分开部署”。Dynamo 接入与反馈式并发调节，本次未确认；清单给后者的直接入口是 Prime-RL。[verl 的 replica 选择](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/workers/rollout/replica.py#L398-L411) · [Prime-RL #4403](https://github.com/PrimeIntellect-ai/prime-rl/pull/4403) |
| **RL 专用融合 Kernel** | ✅ | 有融合线性交叉熵、logprob 等具体实现，可以从实际 kernel 下钻。这个大类里的 MoE Overlap、NVFP4 仍要按子项查证。[verl kernel 源码](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/utils/kernel/linear_cross_entropy.py) |
| **共享前缀打包 / Tree Training** | 🚧 | 快照把树状训练 PR #8300 记为 Open，但 **verl 已有另一条可读路径 `PrefixGrouper`**：按共享 prompt 给 GRPO 样本分组，减少重复前缀计算，并提供 FSDP 示例。可以学共享前缀优化；完整树状训练要单独看。[PrefixGrouper 示例与限制](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/examples/prefix_grouper/README.md#L3-L31) · [树状训练 PR](https://github.com/verl-project/verl/pull/8300) |
| **Megatron-Bridge + QSA / Chunked Loss** | ✅ | 可以确认 **Megatron-Bridge 集成**，包括 `AutoBridge` 和训练辅助接口。此次核查没有确认同一项标题里的 QSA 与 Chunked Loss 都在 verl 落地。[verl Bridge 源码](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/models/mcore/bridge.py#L16-L25) |

**对你的 21 项阅读路线，最省事的安排是：Slime 做主要参照，#10、#11 换 verl；#15 在 verl 看 PD 分离，在 Prime-RL 看自适应并发。** 这样每次换仓都对应一个清楚的问题。以上是固定版本的静态源码核查，未运行训练或部署。
````

#### 282 · 用户 · 2026-12-06 04:04:39

````text
现在先切回到之前的吧。我到底要如何具体了解一个对应的机制？

我这里其实还是不太明白。我总觉得，之前阅读 Slime 的方法是针对一个 repo 读得过细；但是后面发现在阅读别的地方时，会觉得有些地方它可能分层分得更好，发现具体的内容就变成了它不是作为一个单个的机制。

但是如果挑单个的机制去跨九个仓库分别去看，又会觉得非常的空。那么结合一下之前面你说的那一些内容，你觉得我们到底应该怎样去做呢？
````

#### 283 · 助手回复 · 2026-12-06 04:04:51

````text
我的建议是：**研究范围按机制定，阅读顺序按一次真实任务走；需要换仓时，带着同一个问题过去。**

之前读 Slime 容易过细，是因为沿调用栈一路往下，每个函数都会引出新的前置知识。后来横看九仓容易觉得空，是因为你看到了九种答案，但一直在换场景，很难看见某个答案究竟解决了什么。两种读法之间缺的，是一个**足够具体、又不依赖框架名的问题**。

### 拿眼前的 Agent Harness 来说，我会这样读

**第一步，先选一个能观察到的断点。** 就用你已经熟悉的例子：“工具算出了 `4`。怎样确认模型的下一轮真的用到了这个 `4`？”这句话指定了起点、终点和一个可能的失败。比“研究 Agent Harness”小得多，又比“通读某个类”更接近你想学的机制。

**第二步，在最容易看清这段交接的实现里走一遍。** 对这个问题，我会**先读 verl**。你已经认识 Slime，但 Slime 的工具分派发生在外部 Claude CLI 内；verl 把这段交接直接写在框架里。只跟三个动作：`_call_tool` 得到工具反馈 → 文本反馈被追加成 `role="tool"` 的消息 → Loop 带着更新后的上下文继续生成。读到能指出“如果 `4` 没有被追加，下一轮就看不到它”，这一段就够了。工具服务怎样建容器、训练端怎样算 loss，都可以留到各自的问题出现时再读。[verl 的工具交接](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L325-L354)

**第三步，回到 Slime，只查同一个 `4`。** 这次你会看到变化：工具反馈由 CLI 带进下一轮 HTTP 请求，Adapter 收到 `tool_result`，按工具调用 ID 把它整理成工具消息。于是可以提炼出一句有用的机制描述：**一次工具执行要影响下一轮模型决策，反馈必须和对应调用关联，并进入下一轮模型输入。** verl 在框架循环里完成这件事；Slime 在 CLI 与 Adapter 的交界处让你观察到它。这里你真正学会的是一段交接，两个仓库负责证明它可以有不同的落点。[Slime 的工具结果翻译](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/adapters/anthropic.py#L81-L110)

**第四步，用一个故障判断能否停。** “工具日志里有 `4`，下一轮模型却像没见过它。”如果你能说出 **verl 先看工具消息是否追加，Slime 先看下一轮请求是否携带正确的 `tool_result`**，这一段就读通了。再翻七个仓，收益很小。只有遇到新的疑问，例如“整个 Agent 委托给 Harbor 后，调用方还能在哪看到逐轮数据”，才值得打开第三个实现。

### 整个 #1 怎样收束

刚才的 `4` 只解决了 #1 的中段。要理解完整的 Agent Harness，我会沿同一道任务再接上前后两段：

| 任务走到哪里 | 你要能说清的一个问题 |
|---|---|
| **启动** | rollout 怎样把任务、模型入口和可用环境交给这一次 Agent 运行？ |
| **执行** | 工具结果怎样回到同一次交互，推动下一轮？ |
| **收尾** | 工具已经结束、CLI 已经退出、训练样本已经可取，这三个时刻各由什么证据确认？ |

**这三段可以用不同仓库讲得最清楚。** 启动与工作区收尾用 Slime，透明的工具回填用 verl，委托执行后的返回接口按需用 SkyRL。你提到“别的仓库有时分层更好”，这恰好是跨仓阅读最有价值的理由：**哪份实现能把当前交接暴露得最清楚，就在那里读；不用认定一个框架负责教会你整套机制。**

所以，针对你现在的困惑，我会先把九仓报告当作备查，把三道分水岭当作读完后的总结。**下一次实际带读，就从 verl 里“工具返回 `4` 到消息回填”这一小段开始，再用 Slime 的一处请求验证同一件事。** 这样既能摸到真实代码，也能在离开仓库名字之后，留下一个属于机制本身的认识。
````

#### 284 · 用户 · 2026-12-06 04:07:08

````text
你刚刚捕捉到的这种感觉，恰恰是一个成熟工程师最敏锐的学习直觉。                                                         
                                                                                                                         
  站在资深软件工程师和学习科学（教育学）的双重视角，我直接给你最诚实的答案：当前这种「九仓横评 + 三道分水岭 +            
  总图」的内容，是极好的“行业地图”，但单靠它绝对不是学懂一个机制最好的方式——甚至如果后面 19                              
  个机制都照这个规格做，反而会拖垮你的真实掌握度。                                                                       
  ──────                                                                                                                 
  一、为什么你会产生这种「看懂了好多框架，但还是不踏实」的感觉？                                                         
                                                                                                                         
  这在认知心理学和工程教育里有一个很经典的现象，叫 「横向调研的漂浮感（Survey Vertigo）」：                              
                                                                                                                         
  1. 工作记忆被“切命名空间”吃光了：过去几轮我们横跨了 10                                                                 
  个仓库、几十个不同的类名和函数名。大脑一直在做“分类、贴标签、比边界”，这是识别层（Recognition）的工作——看的时候频频点头
  觉得“我都懂了”，但因为没有沿着任何一条真实代码链走透数据结构、异步状态机和异常处理，脑子里并没有长出一个可运行的心理模 
  拟器（Runnable Mental Model）。                                                                                        
  2. 你怀念读 Slime / Harbor                                                                                             
  时的踏实感，原因极其简单：那时候你只盯一个系统，亲眼看着一个对象从创建、传递、报错到销毁的每一行代码。只要把 1         
  个真实系统打穿到底，你的脑子里就有了“母版”——之后哪怕碰到 8 个新框架，你只需要看一眼“它和我的母版差在哪”，3             
  分钟就能吸收，完全不累。                                                                                               
  3. 警惕「整理者的勤奋陷阱（Collector's Fallacy）」：把文档打磨得像出版物一样严谨、覆盖 9                               
  个仓库的每一个细节，很容易产生“我已经学了很多”的错觉；但对工程师和面试来说，能把 1                                     
  个真实系统的正常路径、超时异常、清理代码讲到行级（甚至手写 50 行最小原型），远胜过能背出 9 个仓库的功能对照表。        
  ──────
  二、资深工程师 + 教育学家会怎么设计「学透一个机制」？                                                                  
  
  原则只有六个字：「一井打穿，余者看差」（Anchor-First，先深后广，而不是先广后深）：                                     
  
   阶段                │ 占比 │ 具体做什么                                         │ 为什么有效（教育学 / 工程依据）
  ─────────────────────┼──────┼────────────────────────────────────────────────────┼─────────────────────────────────────
   1. 看 5 分钟地图    │ 10%  │ 只看 1 张总图（比如刚画好的 3                      │ 建立先行组织者（Advance
                       │      │ 开关总图），知道这个机制有哪些主要选择即可，绝不展 │ Organizer），防止钻进代码后迷路。
                       │      │ 开读 10 份报告。                                   │
   2. 钉死 1           │ 55%  │ 只挑 1 个最贴合目标岗位的真实代码路径（如 Slime 或 │ 建出可运行的心理模型；单命名空间、
   个主力实现读穿代码  │      │ verl 或                                            │ 低认知负荷、深度到位。
                       │      │ Harbor），沿调用栈读透真实源码：数据结构、控制流、 │
                       │      │ 并发/超时、失败清理。                              │
   3. 闭卷输出 /       │ 20%  │ 关掉笔记，用自己的话讲通「1 条正常交接 + 1         │ 生成效应（Generation
   最小代码验证        │      │ 个失败场景」，或用 40–60 行纯 Python               │ Effect）：能不能讲出来、写出来，是
                       │      │ 写个最小可运行骨架（例如极简 ToolAgentLoop 或      │ 真懂和假懂的唯一试金石。
                       │      │ Adapter + Sandbox 超时回收）。                     │
   4. 拿母版扫 1–2     │ 15%  │ 带着你的“母版”回头只看 1                           │ 迁移学习：把 9 个仓库压缩成「1
   个对照仓（只看      │      │ 个最能打破盲区的对照实现（比如读完 Slime 后，只看  │ 个母版 + 2 条核心差异」。
   Diff）              │      │ verl 怎么在框架内跑循环，或只看 SkyRL 怎么从       │
                       │      │ Harbor 取回逐轮 token）。                          │
  ──────
  三、回头看现在的 #1，以及后面剩下的 20 项该怎么调整？                                                                  
                                                                                                                         
  1. 已经建好的 #1（10 仓报告 + 3 篇分水岭 + 3 开关总图）没有白做，但角色要摆正：                                        
      • 它现在是你极好的一本“架构工具书 / 面试速查字典”；                                                                
      • 但对你自己真正掌握 #1 来说，还差最踏实的那一步——选 1 个你最想吃透的具体实现（比如 Slime 的 coding_agent_rl       
      全链路，或者 verl 的 ToolAgentLoop 源码，或者 Harbor Trial.run()），直接下钻读穿真实代码（甚至写一个 50            
      行最小原型跑一下超时取消和清理），那股“不踏实的感觉”立刻就会消失。                                                 
  2. 从下一项 #14 自动化评估 开始，立刻把节奏从「9 仓重工业调研」切回「1 主仓深读 + 1 对照仓看差」：                     
      • 清单里还有 19 个机制要过，不要再为每个机制先写 10 份报告、3 篇分水岭、反复打磨出版级措辞；                       
      • 每个机制只做 3 步：选 1 个主力仓把源码读穿 + 挑 1 个反差最大的对照仓看 Diff +                                    
      你闭卷讲通一个正常场景和一个失败场景，过关就果断勾 ☑ 已读 进入下一项。等你真正读完 3–4 个机制，反而比现在整理完 10 
      份报告扎实得多。                                                                                                   
  
  ──────
  现在的两个具体选择，看你当下最想补哪一块踏实感：                                                                       
                                                                                                                         
  1. 就地把 #1 的“那一口井”打穿：选 verl ToolAgentLoop、Slime coding_agent_rl 或 Harbor Trial.run() 中的任意 1           
  个，我们直接按源码（或写一个 50 行最小 Python 原型）走通「启动 → 工具调用 → 超时取消 → 清理回收」，让你亲手摸到实感；  
  2. 把 #1 先按现有成果收口，立刻用新节奏开打下一项 #14 自动化评估（只钉 1 个主力仓如 Slime/Harbor Verifier              
  读穿代码，不再铺 9 仓）。                                                                                              
  
  你更想先打穿 #1 的哪一个具体实现，还是直接带着新节奏切去 #14？                                                         

────────────────────────────────────────────────────────────
>  Gemini 的建议适合“读透一个实现”，但只解决了你问题的一半。 我会保留它的两点：沿真实代码追一条数据，用一个失败场景
    检验理解。我会改掉它最核心的安排——你已经明确说了，你想提纯的是跨框架的 mechanism。如果把 Slime 或 Harbor 整条链读
    穿设成第一目标，很可能读完更熟悉这个框架，却仍然不知道哪些步骤换个框架也必须成立。
  
    我上一轮给出的“模型提出动作 → 工具执行 → 观察回到下一轮”，其实也还差一层。那句话解释了 Agent Loop 怎样工作。你问
    的 Agent Harness，还要解释：rollout 把任务交给哪个执行者，执行者怎样拿到模型和工具环境，以及执行结束后，rollout
    凭什么取回这一次任务的结果。 这才是这个专题值得单独学的东西。
  
    ### 我会怎样学 #1
  
    先钉一道题，让框架来回答它。 比如：“模型要求跑测试，测试回报第 8 行失败。谁把这条反馈交到下一轮？最后，谁把这次任
    务的结果交回 rollout？”只追这条反馈和最后那个返回值，就够开始了。
  
     读哪一小段                                               能提炼出什么
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
     verl 把工具反馈追加到消息，再继续生成                    看清第一次交接：工具已经执行完，Agent 的任务仍在继续。
    ───────────────────────────────────────────────────────  ────────────────────────────────────────────────────────
     Slime 的 CLI 在下一次模型请求里带回工具反馈，而          同样的交接可以跨进程发生。同时看清第二次交接：执行器结
     harness.run() 最终交回退出码                             束与工具返回，是两个不同的事件。
    ───────────────────────────────────────────────────────  ────────────────────────────────────────────────────────
     SkyRL 从 Harbor 的 TrialResult 里直接读取逐轮记录        检验抽象的边界：使用外部执行者，也可以从返回对象里直接
                                                              取轨迹。Slime 的 Adapter 是一种实现选择。
  
    然后合上文档，只问一个工程问题：“工具日志里明明有‘第 8 行失败’，模型下一轮却继续声称测试通过。你先查哪里？” 如果
    你想到的是“先看那条反馈有没有进入同一次任务的下一轮输入”，再根据实现去查 verl 的消息追加或 Slime 的下一次 CLI 请
    求，你就已经在用机制定位问题了。此时换个新框架，即使函数名全陌生，你也知道自己要找哪一段代码。
  
    Gemini 给的 55%、40–60 行原型 可以当练习选项；我不会把它们定成学习标准。“Survey Vertigo”这类标签也无需当成正式的
    学习科学诊断。对你而言，更有说服力的证据来自刚才真实发生的那一刻：一旦把问题改成“我刚等完哪个函数，现在手里有什
    么”，你就说清了之前几张分类图都没说清的区别。
  
    所以我对现有材料的建议是：研究时保留九仓采证；学习时先读一个交接，用第二个实现找出不变量，再用一个反例剔除过度概
    括。 对 #1，最近的下一步也不必是重读 Slime 全仓或立刻切去 #14。最值得补的是主文第一页：让你擦掉所有框架名，仍能画
    清工具把观察交回 Agent、执行器把任务结果交回 rollout这两个返回。三道分水岭放在它后面，到那时每一种设计选择都有了
    具体含义。
  这里是 Codex 给出的建议，请你结合它的建议以及你之前给出的判断，辩证地看，我到底应该如何构建这里的一系列的 mechanism
  的原理部分?
▸ Thought for 39s, 2.7k tokens

  把我和 Codex                                                                                                           
  的判断放在一起辩证看，其实我们俩分别抓住了「学会一个工程机制」的左半边和右半边，各自也都有一处盲区。把两边合起来，正好 
  就能得到你构建后面 20 个机制「原理部分」的最优方法。                                                                   
  ──────
  一、辩证拆解：两方各自对在哪、盲区在哪？                                                                               
  
   维度                 │ Codex 说得更准的地方         │ 我之前说得更准的地方          │ 两边各自要避开的坑
  ──────────────────────┼──────────────────────────────┼───────────────────────────────┼─────────────────────────────────
   怎么提纯「机制原理」 │ 「擦掉所有框架名后仍成立的不 │ 强调先深后广，不能靠平铺 9    │ 我的坑：如果先通读 Slime
                        │ 变量」+「最小三点定标」（样  │ 个仓库的功能摘要建立真实手感  │ 整条长链，容易把 Slime
                        │ 本 1 落地交接 → 样本 2       │                               │ 的实现特例错当成通用规律；Codex
                        │ 找跨进程不变量 → 样本 3      │                               │ 的坑：如果每个机制还保留“研究时
                        │ 用反例剔除假规律，如 verl +  │                               │ 九仓全采证”，后面还有 19
                        │ Slime + SkyRL）              │                               │ 个机制，时间成本会直接爆炸
   怎么消除“漂浮感”     │ 用具体的故障定位题检验理解（ │ 尊重你直觉里要的「摸到一种真  │ 我的坑：给出了过死的百分比（55%
                        │ “日志有第 8                  │ 实代码怎么写、超时报错怎么清  │ /20%）和没必要的学术标签；Codex
                        │ 行失败，模型却说测试通过，你 │ 理」的工程踏实感，并且坚持读  │ 的坑：只看 3
                        │ 先查哪？”），比空谈理论标签  │ 图少读字                      │ 处极短代码切片能建立“概念边界”
                        │ 管用                         │                               │ ，但未必补足“亲手跟通一条含异常
                        │                              │                               │ /清理的完整实现”的踏实感
  ──────
  二、融合后的定案：后面所有 Mechanism「原理部分」的 4 块构建法                                                          
                                                                                                                         
  以后每进入一个新机制（从 #14 自动化评估、#13 Trace、#5 沙箱编排 开始），不再先铺 9 份单仓报告，直接按这 4              
  块自上而下构建原理页：                                                                                                 
                                                                                                                         
    1. 【擦掉框架名的最小原理】（先立不变量，3~5 行图）                                                                  
       └─ 用一道具体场景题开场（如 #1：工具返回第 8 行失败；#14：单测挂了 vs 评分器崩了）                                
       └─ 擦掉所有框架名，只画这个机制绕不开的核心交接（如 #1 的两个不同“返回”）                                         
       └─ 目的：换一个完全陌生的新框架，你也知道必然要找哪几个交接点                                                     
  
    2. 【最小 3 点定标】（绝不先铺 9 仓！只取 2~3 个仓的核心切片）                                                       
       ├─ 样本 1（锚点实现）：在 1 个主力仓把交接落到真实代码（如 verl）                                                 
       ├─ 样本 2（跨界对照）：换 1 个结构相反的仓逼出不变量（如 Slime）                                                  
       └─ 样本 3（反例纠偏）：用 1 个打破直觉的仓剔除过度概括（如 SkyRL → Harbor）                                       
       └─ 其余 6 仓平时只留在总导航矩阵按需查，不再强行一仓一报告                                                        
  
    3. 【1 张选项开关图】（视觉优先，少读大段文字）                                                                      
       └─ 把 3 点定标逼出来的分叉，画成带具体选项的决策开关图（像刚画好的 3 开关图）                                     
       └─ 正文文字严格压短，让图本身承担 70% 的信息量                                                                    
                                                                                                                         
    4. 【1 条关键实现深潜 + 1 道闭卷故障题】（补足你的工程踏实感）                                                       
       ├─ 挑你最想摸实感的 1 条实现，把跟本机制直接相关的几十行核心代码（含 1 个超时/异常清理分支）读穿                  
       └─ 合上文档答 1 道真故障题（如“工具报错了但模型没看到，先查哪？”），答得出才勾 ☑ 已读                             
  ──────                                                                                                                 
  三、这套方法立刻落在眼前的两个行动上                                                                                   
  
  1. 对已经写好的                                                                                                        
  #1（00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md）： 
      • 其实它已经具备了上面第 1、2、3 块，只需做 1 个极小的顺序对调：把目前放在开关图下面的那 4                         
      行「擦掉框架名的两个“返回”骨架」提到最顶部，紧接着才是「3 开关选项图」和「Slime / verl / SkyRL 3                   
      点表」——先看清不变量，再看清设计选项，逻辑一气呵成。                                                               
      • 而要立刻消掉你对 #1 的那点“不踏实感”，不需要再写更多对比文档——直接来做第 4 块：你可以现在闭卷试试 Codex          
      出的那道题（“工具日志里明明有‘第 8 行失败’，模型下一轮却继续声称测试通过，在 verl 和 Slime                         
      里你分别先查哪一步？”），顺手把其中 1 条你最关心的核心代码（例如 verl ToolAgentLoop 或 Harbor Trial.run            
      超时清理）看穿，就可以安心给 #1 封板了。                                                                           
  2. 从 #14 自动化评估 开始：全面切换成上面的 「最小不变量 → 3 点定标（不铺 9 仓）→ 开关总图 → 1 条代码深潜 + 故障验收」 
  轻量节奏，推进速度会比 #1 快 3 倍以上，而且每学完一个都会更踏实。                                                      
  
  你觉得这套融合了双方所长的 4 块构建法 顺手吗？如果顺手，我们是先微调 #1 顶部顺序并拿那道故障题当场验收，还是你想先挑 #1
  里某一个框架（如 verl / Harbor）把那几十行核心代码看透？                                                               

────────────────────────────────────────────────────────────
> 我不知道他具体会怎么做。这里其实都给出了一些顺序和建议，但我不确定具体实现时会变成什么样子。

○ Thought for 17.7s (Abstract recommendations and structural frameworks fail to address the core uncertainty about conc...)
● Explored 2 files (2026-12-04-eval-repro-sandbox.md, README.md) (ctrl+o to expand)

▸ Thought for 24s, 1.6k tokens

  不用在脑子里抽象猜——直接把按这套新方法落盘后，下一个机制 #14 自动化评估 真实会长成的样子摊开给你看，对比一下刚才 #1    
  的体积，你一眼就能判断好不好用。                                                                                       
  ──────
  一、目录体积对比（从 18 个文件瘦身到 3~5 个文件）                                                                      
  
    【之前 #1 的重工业形态 · 共 18 个文件】                                                                              
    mechanisms/agent-sandbox-harness/
    ├── README.md
    ├── agent-sandbox-harness-mechanism.md
    ├── implementations/     (7 篇：01~04 + 3 篇分水岭)                                                                  
    └── reports/             (10 篇：9 仓 + Harbor 全采证)                                                               
  
    【新版轻量形态 · 以 #14 自动化评估为例 · 只建 1 页核心主文 + 2~3 份短切片】                                          
    mechanisms/automated-eval-and-judge/
    ├── README.md                              # 10 行导航（核心问题 + 停止条件 + 入口）                                 
    ├── automated-eval-and-judge-mechanism.md  # ★ 你 90% 的阅读都在这一页完成（总长约 60 行）                           
    └── reports/                               # ★ 不铺 9 仓！只放 2~3 个定标仓的关键切片                                
        ├── slime.md                           #   样本 1（接你已有的 step-003：独立评测沙箱打分）                       
        ├── harbor.md                          #   样本 2（shared vs separate verifier 生命周期）                        
        └── miles.md (或 roll.md)              #   样本 3（反例/扩展：异步 Eval Fleet 或 LLM-as-Judge）                  
  
  不再为每个机制强行写 10 份报告，也不再单独拆 3~7 篇 implementations/ 反复复述——其余 6                                  
  个仓平时留在总导航矩阵按需查即可。                                                                                     
  ──────
  二、核心那一页（automated-eval-and-judge-mechanism.md）真实会长这样                                                    
  
  整页严格只有 4 块、以图和短表为主、不写大段散文：                                                                      
  
    --------------------------------------------------------------------------------
    1. 【擦掉框架名的最小原理】（先看 5 行图，换任何新框架都成立）                                                       
    --------------------------------------------------------------------------------
      任务产物（git diff / 回答文本）                                                                                    
            │
            ▼
      [ 准备验证现场 ] ──► [ 运行 Verifier / Judge ] ──► 必须分清三类结果：                                              
                                                          ├─ ① 任务答错（单测挂 → 有效 0 分）                            
                                                          ├─ ② 任务答对（单测过 → 有效 1 分）                            
                                                          └─ ③ 评分器/环境异常（超时/崩溃 → 不可记成答错!）              
  
    --------------------------------------------------------------------------------
    2. 【3 个核心设计开关】（选项 + 代表框架直接画进图里，少读字）                                                       
    --------------------------------------------------------------------------------
      开关 1 · 用什么评？                                                                                                
        [A] 确定性单测 / 规则脚本（Slime swe.py · Harbor Verifier）                                                      
        [B] LLM-as-Judge 独立评分服务（ROLL #364）                                                                       
  
      开关 2 · 在哪评 & 何时评？                                                                                         
        [A] 另起干净沙箱评（Slime _evaluation_sandbox · Harbor separate）vs 复用任务沙箱（Harbor shared）                
        [B] 训练中同步阻塞拿 reward（Slime）vs 训练期旁路异步 Eval Fleet（Miles #1740 · Prime-RL）                       
  
      开关 3 · 异常怎么不污染训练/指标？                                                                                 
        [A] 返回结构把「任务失败(score=0)」和「基础设施/评分器异常(error/discard)」分成不同字段                          
  
    --------------------------------------------------------------------------------
    3. 【最小 3 点源码定标表】（只查 3 份短切片，不再铺 9 仓）                                                           
    --------------------------------------------------------------------------------
      | 角色     | 代表路径（固定版本）                 | 只追这一小段代码                                    |          
      | 样本 1   | Slime（复用你已读过的 step-003）     | run_evaluation → _grade_scaleswe → 独立沙箱打分     |          
      | 样本 2   | Harbor（接 #1 刚看过的 Trial）       | SingleStepTrial 的 shared vs separate verifier 边界 |          
      | 样本 3   | Miles #1740 / ROLL #364（打破单调）  | 异步 Eval Fleet 或 LLM-as-Judge 如何解耦评分与训练  |          
  
    --------------------------------------------------------------------------------
    4. 【1 条实现深潜 + 1 道闭卷故障验收】（给你工程踏实感，答完就勾 ☑ 已读）                                            
    --------------------------------------------------------------------------------
      ▸ 深潜只看 1 条：顺着 Slime swe.py 那几十行代码，看清「单测返回非零码」和「评测沙箱启动抛异常」                    
        在返回值上怎么分道扬镳（复用仓库里已有的 step-003-swe-evaluation 函数卡）。                                      
      ▸ 闭卷验收题：一批 SWE 任务成功率突然从 40% 跌到 5%，打开一条 0 分样本，                                           
        按哪 3 步区分是「模型变差了」「单测超时了」还是「评测沙箱挂了」？                                                
  ──────
  三、现在摆在你面前的选择非常具体                                                                                       
  
  这就是新方法落地后的真实成品——不再靠理论想象，一眼就能看到体积、密度和读图手感。你可以直接选下一步：                   
  
  1. 先用 #1 收个干净尾巴：把                                                                                            
  00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md 顶部那 4
  行无框架名骨架提上去（1 分钟小修），然后由你挑 #1 里 1 条实现（verl / Slime /                                          
  Harbor）把核心代码或故障题过一遍，确认掌握就给 #1 封板；                                                               
  2. 或者直接拿 #14 自动化评估 当试验田，按上面这套「1 页主图 + 2~3                                                      
  份短切片」的轻量模板真跑出一个实物来，跑完你就彻底知道这套模式合不合手了。                                             
  
  你更想先收 #1 的尾巴，还是直接开 #14 跑出第一个轻量实物？            
我还是有点晕，你能告诉我我们最后应该采取哪种方式来提纯这边的机制吗?
我真的不是很懂了
````

#### 285 · 助手回复 · 2026-12-06 04:07:14

````text
我建议就用一种方法：**拿同一道题，先在一个实现里跟通，再换一个实现，看哪一步仍然必须发生。把那一步写成机制原理。**

就拿现在的 #1 Agent Harness 来做。题目只有一句：**工具算出了 `4`，它怎样影响模型的下一轮？**

1. **先看 verl。** 工具返回 `4`，`ToolAgentLoop` 把它追加到对话里，再发起下一轮生成。
2. **再看 Slime。** 同样是 `4`，这次由 Claude CLI 把它带进下一轮请求，Adapter 接到请求后转成工具消息。
3. **擦掉框架名，写下共同原理。** 要让模型根据工具结果继续做事，**工具的输出必须作为这次交互的反馈，进入下一轮模型输入。** 至于是框架自己追加消息，还是外部 CLI 发来新请求，属于实现选择。

到这里，你就已经提纯出了 #1 的**中间一段**。再把前后的交接接上，机制主文的骨架就有了：

**rollout 将任务、模型入口和工具环境交给执行者 → 执行者让工具反馈回到同一次交互 → 任务结束后，调用方取回约定的结果。**

这也是我建议你现在采取的顺序：**先用 verl 和 Slime 把这一条交接讲透，就在 #1 收住。** 九仓报告留作查证；三道分水岭放在原理后面，用来解释哪些地方可以换一种做法。以后读 #14 也沿用这个方法，只把问题换成“同一份任务产物，怎样得到一个可用的评分”。

判断自己有没有提纯出来，只问一句：**如果明天换一个从没见过的框架，我还知道要找什么吗？** 对眼前这个例子，答案就是：去找工具结果在哪里进入下一轮输入。能说到这里，这一段原理就清楚了。
````

#### 286 · 用户 · 2026-12-06 04:10:36

````text
但怎么说呢，因为我之前读过 Slime，所以说对于这边的所有内容，其实我都非常的清楚。那所以说，是否需要考虑在最终的 Mechanism 这里，只需要放一个我觉得实现比较好的一个框架？框架具体是怎么走的内容呢？或者说，因为我这边读过了 Harbour，也读过了 Slime，那么所以这边所有的跟沙箱相关的内容，其实我都是知道，包括 Harbour 他到底在每一步到底在大概做了什么，我也是知道的。

但是问题变成了，如果我没有读过的话，那么通过这一系列的方向来去提纯，好像在看别的框架的时候，没有办法立马反应过来。那么我是否应该在对应的一个框架里面，先找到当前这一条龙到底是怎么样具体的实现的？

但是这里只适合是 Agent Harness 和沙箱和工具环境。在比于在对在和别的地方，类似于如果只是要看 Delta Weight Sink，那它的原理其实非常简单，那似乎只需要在某一个特定的地方，看一下这个东西到底是如何实现的，或者是然后再去看别的框架到底是怎么做的，是这样子吗？

所以说我还是不太清楚，我们这边的顺序到底哪里出了问题，会让我有这样的一种感觉。
你能从教育学家和资深计算机工程师从认知心理学的角度告诉我吗
````

#### 287 · 助手回复 · 2026-12-06 04:10:58

````text
**是的，我建议每篇 Mechanism 主文默认只放一个完整实现。** 选哪一个，看它能不能把这个机制的因果关系讲清楚。其他框架只在能改变你对原理的判断时出现。你已经读熟了 Slime 和 Harbor，这一篇就可以压缩主例；换到陌生机制，主例要展开到你能亲自跟通为止。

你现在这种感觉，我判断主要是**把研究材料的构建顺序，当成了学习者的阅读顺序**。研究时横看九仓，是为了知道有哪些设计、避免把一个框架的习惯当成规律。学习时如果先看到九仓和三道分水岭，你面对的第一个任务就成了“给这些实现分类”。但你真正想学的是：“给我一个陌生仓库，我从哪行代码进，盯住什么数据，怎样知道这项机制真的发生了？”

从认知心理学看，这两件事有一个具体区别。你看到 Slime 的 `harness.run()`，能立刻补出背后的 CLI、工作区和 Adapter，因为你已经建立了这条调用链的心智模型。换到陌生仓库，即使有人告诉你“它也是工作区级沙箱”，这个标签也不会自动告诉你谁创建环境、谁等待进程、谁最终消费结果。**已有经验让熟悉框架变得好读；要把理解迁移出去，还需要学会从源码中认出同一件事。**

### “跟通一个实现”要跟多长，由机制决定

| 机制 | 主文值得跟通的范围 | 什么时候停 |
|---|---|---|
| **Agent Harness / 沙箱 / 工具环境** | 跟一项任务跨过几个边界：rollout 把任务交给谁，工具反馈怎样回到下一轮，任务结束后调用方取回什么。可以用 Slime 串起全程。 | 能区分“工具返回了”“CLI 退出了”“训练样本可取了”三个时刻。Claude CLI 的内部实现只在当前问题需要时下钻。 |
| **Delta Weight Sync** | 跟**一次版本更新**：接收端已有哪版权重，发送端据此生成什么增量，接收端怎样应用它并得到目标版本。通常只需读发送端和接收端的相关路径。 | 能解释“接收端基线正确时为什么能还原新权重；如果漏掉一次更新，下一份增量还能不能直接用”。 |

所以你对 Delta Weight Sync 的判断基本对。它的**概念入口**比 Harness 短，先跟一份增量就能建立直觉。真正决定读多深的是你还有哪个因果环节解释不了。比如你已经知道“只传变化部分”，却不知道接收端怎么判断基线是否一致，那就只读这一段。单次更新跟通以后，如果另一个框架在基线丢失时有不同的恢复方式，这个对照才值得展开。

### 我会把最终主文写成什么样

1. **开头只立一道题。** 读者先知道这页追的是“一项 Agent 任务”还是“一次权重更新”，以及走到哪里算完成。
2. **中间用一个真实实现跟到底。** 优先选交接最清楚、能看到生产方和消费方的版本。对于你已熟悉的 #1，Slime 用一张图就够；对于你没读过的机制，这里才应该花主要篇幅。
3. **结尾才做一次迁移。** 擦掉框架名，写下必须成立的关系。再用一个有价值的差异检验它。例如“外部 Agent 的轨迹都必须去代理另取”，SkyRL 的 `TrialResult` 就能推翻这句话。一处对照已经完成它的教学任务。

**对你眼前的 #1，我不会建议重新通读 Slime，也不会继续扩充九仓表。** 我会保留 Slime 作为那条熟悉的完整主线，然后把结尾换成一个真正考察迁移的问题：**“面对一个没见过的 Harness，你如何从 rollout 的调用点找到执行者，再从返回值判断轨迹在哪里？”** 你若能顺着调用和数据回答，Slime 就已经发挥了主例的作用。下一篇机制从自己的题目重新决定深度，无须复制 #1 的篇幅和目录。
````

#### 288 · 用户 · 2026-12-06 04:16:28

````text
那么问题就来了，那你觉得在这边的 Agent Sandbox Harness，我们应该如何使用 Slime 来讲清楚这里的内容呢？或者说，因为这里的内容其实还不只是包括 Slime，它还包括 Harper。那我们之前读过了 Harper，所以说我知道，OK，Harper 有这么多的内容，可以直接挑进来。但我之前如果没有读过 Harper 的话，那这边其实我压队就不清楚。
````

#### 289 · 助手回复 · 2026-12-06 04:16:38

````text
我会用 **Slime 讲完整的一次任务，再让 Harbor 回答一个 Slime 主例自然引出来的问题**。这样，即使读者从没读过 Harbor，也知道为什么要看它、看到哪里就可以停。

### 第一段用 Slime 讲清楚：rollout 到底在等谁？

开篇直接给读者一道题：**让 Agent 修一个仓库里的 bug。它改完代码、跑完测试后，rollout 怎样知道任务结束，又怎样得到训练样本？**

从一行真实代码进入：

```python
agent_exit_code = await harness.run(sb, ...)
```

这行特别适合当入口，因为**右边等待的是一次完整的 CLI 运行，左边收到的却只是退出码**。沿着这个落差，读者有理由往下追：

| 现在停在哪里 | 此时发生了什么 |
|---|---|
| **调用之前** | rollout 为这项任务打开 Adapter 会话、准备沙箱和工作区，把任务、工作目录和模型入口交给 Harness。 |
| **等待期间** | Claude CLI 在同一工作区里改代码、跑测试。假设测试回报“第 8 行失败”，CLI 可以带着这条反馈再次请求模型。外层 rollout 仍在等同一个 `harness.run()`。 |
| **等待结束** | rollout 收到退出码。它趁工作区还在取出 diff，释放沙箱，再评估 diff 得到 reward。最后从 Adapter 会话导出带奖励的 samples。 |

读到这里，一个第一次接触机制的人已经能分清：**工具反馈交给 Agent，让任务继续；退出码交给 rollout，表示 CLI 已结束；训练样本还需要另外组装。** 你自己已经熟悉这条链，复习时可以直接看表的最后一行。[Slime 的任务调用与收尾](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L281-L336)

### 第二段引入 Harbor：如果外层想把整道题委托出去呢？

这里最容易写错的是直接来一句“再看 Harbor 的 `Trial.run()`”。熟悉 Harbor 的你能自行补齐背景，第一次读的人只会看到一个陌生类名。我会在主文里先放这样一段：

> 在刚才的 Slime 示例里，rollout 自己安排建箱、启动 Agent、取 diff 和评分。现在换一个调用方 SkyRL：它希望提交一项任务，由一个执行层按配置选环境、运行 Agent、调用验证器，最后把这次运行的结果交回来。**Harbor 提供的 `Trial` 就代表这样一次任务运行。**

这时候再放一行代码，读者就知道自己在看哪个边界：

```python
results = await trial.run()
```

只追两个问题就够了。**谁接走了执行责任？** Harbor 把任务说明和环境交给选中的 Agent，随后组织验证和收尾。**调用方拿回什么？** 在这条固定版本的 SkyRL 路径里，调用方从 `results.verifier_result` 读分数，从 `results.agent_result.rollout_details` 读逐轮记录。至于 Harbor 支持多少环境后端、还有哪些 Trial 模式，都可以等相应问题出现时再读。[Harbor 执行层与版本对照](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/harbor.md) · [SkyRL 实际消费的结果字段](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L420-L436)

**我会把整篇主文收在这两个 `await` 上。** Slime 等一个 CLI 跑完，剩下的收尾工作由 rollout 接着做；SkyRL 等一个 Harbor Trial 跑完，再从结果对象里取需要的字段。两行代码看起来相似，**委托出去的工作范围不同**。读者只要能解释这个差别，就已经从熟悉的 Slime 走到了陌生的 Harbor，并提炼出了可以带到第三个框架的问题：**调用方在等谁，等待期间谁负责环境和 Agent，返回以后还剩什么要做？**
````

#### 290 · 用户 · 2026-12-06 04:17:14

````text
我的意思是，我们这里的每一个机制当中，到底应该包含哪些文件？以及对应的顺序最后应该是什么？
````

#### 291 · 助手进度 · 2026-12-06 04:17:21

````text
我会核对现有专题的目录和测试约定，然后给出一套具体结构，把建文件的顺序和读文件的顺序分别写清楚。
````

#### 292 · 助手回复 · 2026-12-06 04:17:30

````text
我建议定成：**每个机制默认有一个入口、一篇主文；固定版本源码证据放在 `reports/`，需要单独讲清的设计分叉才放进 `implementations/`。** 第一次阅读的人，点两次就能走完主线。

## 1. 每个机制的文件夹长这样

```text
mechanisms/<slug>/
├── README.md
├── <slug>-mechanism.md
├── reports/
│   └── <framework>.md
└── implementations/
    └── <design-question>.md
```

| 文件 | 什么时候建 | 放什么 |
|---|---|---|
| `README.md` | 建专题时 | 一句话说明要解决的问题、读到哪里停、先点哪篇。下面列已有的对照页和源码报告。 |
| `<slug>-mechanism.md` | 核实主例后起草，发布时必有 | **学习主线。** 用一道具体任务跟完一个真实实现，再提炼出换框架后仍成立的原理。第一次读这个机制，正文就在这里读完。 |
| `reports/<framework>.md` | 实际核查一个仓库时 | **证据。** 固定提交、调用者、关键函数、输入输出、源码行号，以及核查停在哪里。报告数量随实际研究范围决定。 |
| `implementations/<design-question>.md` | 某个分叉值得单独展开时 | **横向比较。** 一篇回答一个工程问题，比如“执行器返回后，轨迹从哪里取？”如果主文里一张小表就能讲清，整个目录都可以省略。 |

**主例就放在 `<slug>-mechanism.md` 里。** 这点最重要：读者即使没读过 Slime 或 Harbor，也能在一篇文章里看到任务如何开始、数据经过谁、最后交给谁。遇到具体源码疑问，再点 `reports/`；想知道还有哪些设计选择，再点 `implementations/`。

## 2. 建文件和读文件，用两种顺序

**作者构建顺序：**

1. **写 `README.md`**，定下本篇只追什么问题，以及停止位置。
2. **核查主例，写第一份 `reports/<framework>.md`**。如果有一个结论可能只是该框架的特例，再核查一个最能检验它的实现。
3. **写 `<slug>-mechanism.md`**。正文顺序固定为 **具体任务 → 主例的真实交接 → 跨框架仍成立的原理 → 一个有意义的差异或故障**。
4. **按需拆 `implementations/`**，把较长的分叉移进去，回到 `README.md` 挂入口。主文审定后再升 `published`；个人已读进度单独记录。

**学习者阅读顺序：**

**`README.md` → `<slug>-mechanism.md` → 按自己的问题继续。**  
如果问题是“这行代码真的这么做吗”，点对应的 `reports/<framework>.md`。如果问题是“换一种设计会怎样”，点对应的 `implementations/<design-question>.md`。两类材料都可以从主文直接跳转。

## 3. 用你现在的两个专题检验这套结构

- **Agent Sandbox Harness** 的主文值得跟完一次 Slime 任务，再用 SkyRL → Harbor 对照“委托出去以后，从哪里拿轨迹”。循环控制、沙箱寿命、轨迹交付各自都有足够多的差异，可以保留三篇 `implementations/` 供下钻。现在磁盘上已有主文草稿。[Agent Harness 主文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md)
- **Delta Weight Sync** 的主文只需跟完一次更新：接收端有什么基线、发送端交付什么增量、接收端怎样应用。这个专题目前就是 `README.md + 主文 + reports/`，没有 `implementations/`，结构已经成立。[Delta Weight Sync 主文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/delta-weight-sync/delta-weight-sync-mechanism.md)

所以后面每开一个新机制，**先交付一篇能独立读懂的主文**。机制简单，一篇就收住；机制复杂，再为读者实际会追问的分叉开文件。
````

<a id="design-split"></a>

### 区分原理页和设计页，确认合并两张图并删除 01–04

#### 293 · 用户 · 2026-12-06 04:23:23

````text
那么你觉得当前的 Agent、Sendbox、Hornyx、Machasms、DotMD，我觉得它这里更多像是一个综合了 9 个框架。是分别如何选出这样一个机制的？但是它没有告诉我这样的一个机制具体应该是长什么样的，或者说如何有一个比较实感，通过函数调用图的方式来理解某一个特定的框架到底是如何实现这样的一个机制的。
那么，在当前这个下面，是否适合放入一个具体的框架？如果是的话，具体做法是什么？或者说，我们到底应该在哪里加入什么样的内容？
单纯地看一堆函数和一堆代码也是可以的，但如果结合函数调用图和代码来看，我觉得会更好。

的理解非常准确：agent-sandbox-harness-mechanism.md 本身就应该是一篇跨框架的「How to Design / Understand Agent Sandbox
  & Harness」，它本来就不属于某一个特定框架。                                                                            
  
  你之所以觉得“不够接地气”，不是因为主文定位错了，而是它现在只有“高空设计总图”，缺了上下两根把人接上去的梯子：           
  
  • 上面缺一根梯子：让没看过 Slime 和 Claude Code 的人 30 秒看懂最朴素的代码长什么样；                                   
  • 中间缺一根梯子：把高空选项钉到真实仓库的 5 个核心函数上（不用读整仓，但一眼能摸到真代码）。                          
  ──────
  具体怎么做：当前 agent-sandbox-harness/ 的「保留 · 调整 · 增加」方案                                                   
  
  1. 保留（质量已过关，不动）                                                                                            
  
  • 3 篇分水岭（loop-control...、sandbox-scope...、rollout-results...）：作为三道开关的按需展开页保留。                  
  • 10 份 reports/*.md：已核清固定提交和清理边界，留在底层当证据库（注意：以后新机制不必铺满 10 份，但 #1                
  已做好，保留即可）。                                                                                                   
  • **00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md**   
  里现有的「3 开关总图」「Slime / verl / SkyRL 三仓表」「折叠 10 仓速查表」「排障三问」全部保留。                        
  
  2. 调整（2 处极小改动）                                                                                                
  
  • 在 agent-sandbox-harness-mechanism.md 里，把现有的「4 行运行时两个“返回”骨架」提到「3                                
  开关总图」上方（先看共同流程，再看设计开关）。                                                                         
  • 在 00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md 里，把 agent-sandbox-       
  harness-mechanism.md 标为唯一首选入口；把早期的 01–04 四篇单线页退到折叠/可选位置，避免和 3 篇分水岭抢主干焦点。       
  
  3. 增加（只在 agent-sandbox-harness-mechanism.md 里加这 2 块，共约 35 行）                                             
  
  新增块 A · 第 0 节「0 → 1 最小教学示意代码」（明确标注非真实仓源码，给零基础 30 秒建立代码画面）：                     
  
    # 教学示意（不含真实框架细节）：只看懂最基本的两种代码形态                                                           
  
    # 形态 A · 循环在 RL 框架内（对应 verl 原型）                                                                        
    def run_in_framework(prompt):
        msgs = [prompt]
        while True:
            reply = llm(msgs)                    # 1. 问模型                                                             
            if not reply.tool_call:
                return collect_tokens(msgs)      # ──► 任务返回：直接带回轨迹                                            
            obs = run_tool_rpc(reply.tool_call)  # 2. 调工具（可发给远端沙箱服务）                                       
            msgs.append(obs)                     # ──► 单轮返回 "4"：继续下一轮                                          
  
    # 形态 B · 外部 CLI 住在工作区沙箱里（对应 Slime 原型）                                                              
    def run_external_cli(prompt):
        sid = adapter.open_session()             # 轨迹通道：各轮请求会经 Adapter 录下来                                 
        with create_sandbox() as sb:             # 工作区沙箱：CLI 和代码仓库同住                                        
            exit_code = sb.exec_cli(prompt, base_url=adapter.url(sid))
            diff = sb.git_diff()                 # 顺序关键：CLI 退出后，关箱前先取 diff！                               
        reward = evaluate(diff)                  # 离开 with 删箱后再评分                                                
        return adapter.finish_session(sid, reward)  # ──► 汇合会话轨迹 + 分数交回 rollout                                
  
  新增块 B · 第 2 节「落地真实源码：2 条 5 函数剪枝调用图」（放在 3 开关总图之后、3 仓表之前，一比一对回真实代码）：     
  
    形态 A 真实代码落点 · verl ToolAgentLoop（固定提交 1d367a4f）：                                                      
      worker 调 agent_loop.run()                          [agent_loop.py · L695–711]                                     
        ──► server_manager.generate()                     [tool_agent_loop.py · L169–180]
        ──► _call_tool(): create → execute → release      [tool_agent_loop.py · L476–496]
        ──► 构造 role="tool" 追加 agent_data.messages     [tool_agent_loop.py · L325–354]                                
        ──► 终止返回 AgentLoopOutput(token IDs + mask)    [tool_agent_loop.py · L182–209]                                
  
    形态 B 真实代码落点 · Slime Coding Agent（固定提交 540ea919）：                                                      
      _generate 调 adapter.open_session()                 [generate.py · L254–271]                                       
        ──► async with boot_agent_sandbox()（出块删箱）    [generate.py · L281–295]                                      
        ──► harness.run(sb, ...) 注入 BASE_URL 跑 CLI     [claude_code.py · L86–109]                                     
        ──► CLI 退出、关箱前 swe.git_diff() 取补丁        [generate.py · L295–307]                                       
        ──► 离箱评分得 reward ──► adapter.finish_session  [generate.py · L325–341]                                       
  ──────
  改完之后，整份 #1 就成了一套真正统一的「四层自洽模板」                                                                 
  
  1. 第 0 节（18 行示意代码）：零基础 30 秒建直觉；                                                                      
  2. 第 1 节（2 个返回骨架 + 3 开关总图）：看清“How to Design”全局设计空间；                                             
  3. 第 2 节（2 条 5 函数剪枝调用图 + 源码行号）：不读全仓也能精准摸到真实代码骨头；                                     
  4. 第 3–4 节（3 仓对比表 + 折叠 10 仓表 + 排障三问 + 3 篇分水岭下钻）：打破单仓偏见、验收理解。                        
  
  你看这套「保留 / 调整 / 增加」落到                                                                                     
  00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md         
  上，是不是就把“像设计指南但不接地气”的问题彻底补齐了？确认的话，我现在就把这两块补进去并把顺序调顺。
````

#### 294 · 助手进度 · 2026-12-06 04:23:29

````text
我会只看本地 Markdown 和两个固定提交的源码，核对这两份示意里哪些是真实调用、哪些跨了 CLI 或 HTTP 边界，再给你一段可以直接放进主文的图文预览。
````

#### 295 · 用户 · 2026-12-06 04:23:50

````text
请在当前终端中给出您的回答，但请不要直接进行修改，而是先告诉我您打算做出怎样的修改。
````

#### 296 · 助手回复 · 2026-12-06 04:24:00

````text
**我建议在机制主文里放一个完整的 Slime 主例，用函数调用图配真实源码。** 现在主文一打开就是“三道开关”，读者先看到了设计选项，却还没有见过一项任务到底怎样跑完。我会把顺序调成 **先跟完一次任务，再回头看哪些地方可以换一种实现**。[当前机制主文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md)

### 1. 在“三道开关总图”之前，加一节 Slime 主例

标题我会写成 **「一次修代码任务：rollout 在等谁，最后从哪里拿到训练样本？」**。先用一句话介绍读图所需的角色：rollout 发起任务，Harness 在沙箱里启动 Claude CLI，沙箱外的 Adapter 接收 CLI 的模型请求并记录各轮生成。

然后给出这张**剪枝调用图**。缩进表示调用归属，`HTTP` 标出跨进程请求：

```text
_generate(...)
  |
  +-- adapter.open_session(session_id, ...)
  |
  +-- async with boot_agent_sandbox(...) as sb
  |     +-- baseline = await swe.prepare_workspace(sb, ...)
  |     +-- agent_exit_code = await harness.run(sb, ...)
  |     |     +-- ClaudeCodeHarness.launch_and_wait(...)
  |     |           +-- run_agent(...) -> exec_and_wait(...)
  |     |                 |
  |     |                 +-- Claude CLI in sandbox
  |     |                       <-- HTTP --> Adapter <-- generate --> SGLang
  |     |
  |     +-- diff_text = await swe.git_diff(sb, workdir, baseline)
  |
  +-- reward, applied_cleanly = await swe.run_evaluation(...)
  +-- samples = await adapter.finish_session(session_id, ...)
  +-- return samples
```

图下只解释两个停顿。**停在 `await harness.run(...)` 时**，外层正在等 CLI 退出；里面可以已经完成多轮模型请求，工具结果 `4` 随下一轮请求回到 Adapter。**等这一行返回后**，外层手里只有退出码，还要趁工作区仍在取 diff，评估后再从会话导出 samples。读者由此能看懂三个真实返回值的区别：`4` 给下一轮，退出码给 rollout，samples 给训练侧。[Slime 的外层调用](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L281-L336) · [CLI 启动与模型入口](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/harness/claude_code.py#L86-L109)

**代码只摘最值得看缩进的那几行**：`harness.run` 和 `swe.git_diff` 在同一个沙箱 `async with` 内，`swe.run_evaluation` 在外面。这一小段真代码能回答一个图也容易画糊的问题：**为什么 CLI 已经退出，沙箱还得多活一会儿？** 我会直接裁剪固定版本源码，并标出省略处。Gemini 提议的 `run_external_cli()`、`collect_tokens(msgs)` 这层教学接口可以省掉，读者从第一眼看到的就是随后能在源码里找到的名字。

### 2. 在主例之后，用 verl 和 Harbor 各回答一个对照问题

| 放在主例后面的问题 | 主文里展示到哪里 |
|---|---|
| **如果循环就在框架里，工具结果 `4` 怎样回来？** | 给 verl 一张短图：`ToolAgentLoop.run` 进入生成状态 → 解析工具调用 → `_call_tool` 返回反馈 → 追加 `role="tool"` 消息 → 继续生成或结束时返回 `AgentLoopOutput`。函数细读链接到已有页面。[verl 调用链](</home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/02-verl-tool-agent-loop.md>) |
| **如果把整次任务委托出去，外层到底在等什么？** | 先给第一次接触 Harbor 的读者一句定义：一次 `Trial` 按配置组织任务环境、Agent 运行和验证。然后只看 `results = await trial.run()`，以及 SkyRL 从 `results` 的哪里取 reward 和逐轮记录。读者无需预先读过 Harbor。[Harbor 交接图](</home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/03-harbor-trial-handoff.md>) |

### 3. 最终文件与阅读顺序

只涉及两个已有文件。**主文**按「两个返回的一句话骨架 → Slime 调用图和代码 → verl / Harbor 短对照 → 三道开关总图 → 折叠的九仓速查与排障入口」排列。**专题 README** 把主文列为首次阅读入口，把已有的 01–04 单线细读页收进可展开的源码导航。[专题 README](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md)

这样安排后，**第一次来的读者靠 Slime 看懂机制怎样发生；已经读过 Slime 的你，可以直接跳到 verl / Harbor，检验哪些关系换了框架仍然成立。** 以上是终端预览，本轮没有修改文件。
````

#### 297 · 用户 · 2026-12-06 04:24:39

````text
你的理解非常准确：agent-sandbox-harness-mechanism.md 本身就应该是一篇跨框架的「How to Design / Understand Agent Sandbox
  & Harness」，它本来就不属于某一个特定框架。                                                                            
  
  你之所以觉得“不够接地气”，不是因为主文定位错了，而是它现在只有“高空设计总图”，缺了上下两根把人接上去的梯子：           
  
  • 上面缺一根梯子：让没看过 Slime 和 Claude Code 的人 30 秒看懂最朴素的代码长什么样；                                   
  • 中间缺一根梯子：把高空选项钉到真实仓库的 5 个核心函数上（不用读整仓，但一眼能摸到真代码）。                          
  ──────
  具体怎么做：当前 agent-sandbox-harness/ 的「保留 · 调整 · 增加」方案                                                   
  
  1. 保留（质量已过关，不动）                                                                                            
  
  • 3 篇分水岭（loop-control...、sandbox-scope...、rollout-results...）：作为三道开关的按需展开页保留。                  
  • 10 份 reports/*.md：已核清固定提交和清理边界，留在底层当证据库（注意：以后新机制不必铺满 10 份，但 #1                
  已做好，保留即可）。                                                                                                   
  • **00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md**   
  里现有的「3 开关总图」「Slime / verl / SkyRL 三仓表」「折叠 10 仓速查表」「排障三问」全部保留。                        
  
  2. 调整（2 处极小改动）                                                                                                
  
  • 在 agent-sandbox-harness-mechanism.md 里，把现有的「4 行运行时两个“返回”骨架」提到「3                                
  开关总图」上方（先看共同流程，再看设计开关）。                                                                         
  • 在 00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md 里，把 agent-sandbox-       
  harness-mechanism.md 标为唯一首选入口；把早期的 01–04 四篇单线页退到折叠/可选位置，避免和 3 篇分水岭抢主干焦点。       
  
  3. 增加（只在 agent-sandbox-harness-mechanism.md 里加这 2 块，共约 35 行）                                             
  
  新增块 A · 第 0 节「0 → 1 最小教学示意代码」（明确标注非真实仓源码，给零基础 30 秒建立代码画面）：                     
  
    # 教学示意（不含真实框架细节）：只看懂最基本的两种代码形态                                                           
  
    # 形态 A · 循环在 RL 框架内（对应 verl 原型）                                                                        
    def run_in_framework(prompt):
        msgs = [prompt]
        while True:
            reply = llm(msgs)                    # 1. 问模型                                                             
            if not reply.tool_call:
                return collect_tokens(msgs)      # ──► 任务返回：直接带回轨迹                                            
            obs = run_tool_rpc(reply.tool_call)  # 2. 调工具（可发给远端沙箱服务）                                       
            msgs.append(obs)                     # ──► 单轮返回 "4"：继续下一轮                                          
  
    # 形态 B · 外部 CLI 住在工作区沙箱里（对应 Slime 原型）                                                              
    def run_external_cli(prompt):
        sid = adapter.open_session()             # 轨迹通道：各轮请求会经 Adapter 录下来                                 
        with create_sandbox() as sb:             # 工作区沙箱：CLI 和代码仓库同住                                        
            exit_code = sb.exec_cli(prompt, base_url=adapter.url(sid))
            diff = sb.git_diff()                 # 顺序关键：CLI 退出后，关箱前先取 diff！                               
        reward = evaluate(diff)                  # 离开 with 删箱后再评分                                                
        return adapter.finish_session(sid, reward)  # ──► 汇合会话轨迹 + 分数交回 rollout                                
  
  新增块 B · 第 2 节「落地真实源码：2 条 5 函数剪枝调用图」（放在 3 开关总图之后、3 仓表之前，一比一对回真实代码）：     
  
    形态 A 真实代码落点 · verl ToolAgentLoop（固定提交 1d367a4f）：                                                      
      worker 调 agent_loop.run()                          [agent_loop.py · L695–711]                                     
        ──► server_manager.generate()                     [tool_agent_loop.py · L169–180]
        ──► _call_tool(): create → execute → release      [tool_agent_loop.py · L476–496]
        ──► 构造 role="tool" 追加 agent_data.messages     [tool_agent_loop.py · L325–354]                                
        ──► 终止返回 AgentLoopOutput(token IDs + mask)    [tool_agent_loop.py · L182–209]                                
  
    形态 B 真实代码落点 · Slime Coding Agent（固定提交 540ea919）：                                                      
      _generate 调 adapter.open_session()                 [generate.py · L254–271]                                       
        ──► async with boot_agent_sandbox()（出块删箱）    [generate.py · L281–295]                                      
        ──► harness.run(sb, ...) 注入 BASE_URL 跑 CLI     [claude_code.py · L86–109]                                     
        ──► CLI 退出、关箱前 swe.git_diff() 取补丁        [generate.py · L295–307]                                       
        ──► 离箱评分得 reward ──► adapter.finish_session  [generate.py · L325–341]                                       
  ──────
  改完之后，整份 #1 就成了一套真正统一的「四层自洽模板」                                                                 
  
  1. 第 0 节（18 行示意代码）：零基础 30 秒建直觉；                                                                      
  2. 第 1 节（2 个返回骨架 + 3 开关总图）：看清“How to Design”全局设计空间；                                             
  3. 第 2 节（2 条 5 函数剪枝调用图 + 源码行号）：不读全仓也能精准摸到真实代码骨头；                                     
  4. 第 3–4 节（3 仓对比表 + 折叠 10 仓表 + 排障三问 + 3 篇分水岭下钻）：打破单仓偏见、验收理解。                        
  
  你看这套「保留 / 调整 / 增加」落到                                                                                     
  00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md         
  上，是不是就把“像设计指南但不接地气”的问题彻底补齐了？确认的话，我现在就把这两块补进去并把顺序调顺。          
这里是 Gemini 给出的对应内容，请结合其中的优质点，然后变证来看一下。
````

#### 298 · 助手回复 · 2026-12-06 04:24:51

````text
**我赞成 Gemini 增加“函数调用图 + 对应代码”。但我会改它的顺序：先让读者跟通一次真实任务，再看三道开关。** 你现在缺的是能亲眼看到“机制在哪里发生”的主文。如果先读两套示意代码，再读开关图，最后才见真实函数，读者要把同一件事重新映射三次。

### Gemini 方案里最值得采用的地方

- **把两个“返回”提到第一页。** 工具返回 `4`，接收方是 Agent，任务还能继续；CLI 返回退出码，接收方是 rollout，接下来才开始取产物。这两句话就能给没读过 Slime 的人一个读图起点。
- **让图上的每个关键动作都能点回固定版本源码。** 尤其是 `await harness.run(...)`。读者会看到一个很具体的问题：外层只写了一次 `await`，等待期间怎么会发生多轮模型请求？这正好引出沙箱里的 CLI、沙箱外的 Adapter，以及两者之间的 HTTP 边界。
- **把已有材料分出阅读优先级。** 主文讲通一次任务，三篇分水岭负责对照，十份报告用于核查。README 把主文列为首次阅读入口，01–04 单线细读页放进可选导航。这样初读者知道先点哪里。

### 我会改掉两处容易让人学错的示意

**第一，用真实源码裁剪出短例子。** Gemini 写的 `sid = adapter.open_session()` 改变了 Slime 的真实契约：实际是 rollout 先生成 `session_id`，再调用 `adapter.open_session(session_id, ...)`。这个差别恰好关系到你之前一直追问的“多轮请求怎样归到同一次任务”。verl 那边的 `collect_tokens(msgs)` 也会让人误以为从消息文本就能还原原始采样 token；实际循环维护 token IDs 和 mask，再构造 `AgentLoopOutput`。这两处都值得保留真实对象名。[Slime 创建会话](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L269-L279) · [verl 构造输出](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L182-L209)

**第二，调用图要画出调用者和返回位置。** 例如 verl 的 `run()` 在第 169–180 行做状态分派，真正调用 `server_manager.generate()` 的是 `_handle_generating_state()`。Slime 则是 `_generate` 等待 `harness.run()`，与此同时，CLI 通过 HTTP 请求 Adapter。前者适合画函数树，后者需要在函数树旁标出一条跨进程箭头。图上分清这两种关系，比凑齐“五个函数”更重要。[verl 状态分派](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L169-L180) · [实际生成调用](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L234-L249)

### 我建议主文最终按这个顺序排

| 顺序 | 内容 | 读完能回答什么 |
|---|---|---|
| **1** | 一道修代码任务，点出工具返回与任务返回 | 测试已经返回，为什么 Agent 还在跑？ |
| **2** | **Slime 主例：一张调用图 + 一段真实源码剪枝**。图上跟 CLI 与 Adapter，代码里看 `git_diff` 和 `finish_session` 的位置 | 谁启动 CLI？谁记录模型交互？为什么 CLI 退出后还不能立即释放工作区？ |
| **3** | **verl 短对照**，只追 `ToolResponse → role="tool" → 下一轮生成`。**Harbor 短对照**，先交代一次 `Trial` 负责什么，再看 SkyRL 从返回值取哪些字段 | 同一个交接放进框架循环里会怎样？把整次运行委托出去又会怎样？ |
| **4** | 三道开关总图、三仓对照、折叠的九仓与 Harbor 速查、排障入口 | 哪些关系换框架仍然成立？哪些属于可以替换的设计选择？ |

**最关键的编辑决定，是把 Slime 的真实调用图放在三道开关总图之前，并把那几行代码紧贴调用图。** 图让人看见“谁在等谁”，代码里的缩进让人看见“什么必须在沙箱释放前完成”。有这两样，主文就能既教会陌生读者一种具体实现，又保留跨框架设计指南的价值。本轮是终端审阅，尚未修改文件。
````

#### 299 · 用户 · 2026-12-06 04:25:04

````text
如果按照它来做修改，你会怎样去画对应的图？或者说，直接生成怎样的一个 Markdown 文件？又或者，在已有的哪些 Markdown 文件上做出对应的修改？
````

#### 300 · 助手回复 · 2026-12-06 04:25:17

````text
我会**改两份已有 Markdown**。正文的主要改动集中在 `agent-sandbox-harness-mechanism.md`，把一个能跟着读的真实实现放到现有“三道开关总图”前面。`README.md` 只调整阅读入口。

| 文件 | 具体改动 |
|---|---|
| [agent-sandbox-harness-mechanism.md](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md) | 开头放“两个返回”，接一张 **Slime 任务调用图**和一段真实源码剪枝。再用一张 **verl 局部图**讲清 Slime 源码里看不到的工具回填，用 Harbor 的一个返回对象说明整次委托。最后读现有三道开关图。 |
| [README.md](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md) | 首页首选入口写成“第一次读：跟一次 Slime 任务理解 Agent Harness”。三篇分水岭列为按问题下钻，01–04 细读页放入折叠导航，固定版本报告供查证。 |

下面是我会放进**主文前半段**的具体预览。

---

# Agent Harness · 一项任务怎样交给 Agent，又怎样回到 rollout？

给 Agent 一道修代码的题。第一轮它运行测试，工具返回“第 8 行失败”；第二轮它根据这个结果继续修改。读图时先认清两个返回：**测试结果交回 Agent，让任务继续；Agent 进程的退出码交回 rollout，让任务进入收尾。**

## 1. Slime：外层只写了一次 `await`，里面为什么能跑多轮？

图里的缩进表示函数调用或上下文范围。标有 `HTTP` 的一行表示 CLI 运行期间发出的网络请求。读图时，先把手指停在 `agent_exit_code = await harness.run(...)` 上。

```text
_generate(...)
  |
  +-- adapter.open_session(session_id, ...)
  |
  +-- async with boot_agent_sandbox(...) as sb:
  |     |
  |     +-- baseline = await swe.prepare_workspace(sb, ...)
  |     |
  |     +-- agent_exit_code = await harness.run(sb, ...)
  |     |     +-- ClaudeCodeHarness.launch_and_wait(...)
  |     |           +-- run_agent(...) -> exec_and_wait(...)
  |     |                 |
  |     |                 +-- Claude CLI in sandbox
  |     |                       <-- HTTP --> Adapter <-- generate --> SGLang
  |     |
  |     +-- diff_text = await swe.git_diff(sb, workdir, baseline)
  |
  +-- reward, applied_cleanly = await swe.run_evaluation(...)
  +-- samples = await adapter.finish_session(session_id, ...)
  +-- return samples
```

**在 `await` 期间**，CLI 可以收到工具调用、取得测试输出，再把“第 8 行失败”放进下一轮请求。Adapter 在沙箱外按同一个 `session_id` 关联这些模型交互。**在 `await` 返回之后**，rollout 手里拿到的是退出码。它还要取补丁、评分、导出训练样本。

紧接这张图，我会放下面这段代码。它只保留固定提交正常训练路径的关键行，`...` 表示省略参数或中间步骤。这里最值得看的是**缩进**：

```python
async with boot_agent_sandbox(...) as sb:
    baseline = await swe.prepare_workspace(sb, md["workdir"], md)
    agent_exit_code = await harness.run(sb, ...)
    ...
    diff_text = await swe.git_diff(sb, md["workdir"], baseline)

reward, applied_cleanly = await swe.run_evaluation(md, diff_text=diff_text, ...)
samples = await adapter.finish_session(
    session_id, base_sample=base_sample, reward=float(reward), ...
)
...
return samples
```

`git_diff` 在沙箱上下文里面，因为它还需要读取工作区。`finish_session` 在外面，因为模型轨迹记录在 Adapter 一侧。**同一段缩进，就解释了为什么工作区可以先释放，训练样本稍后才导出。** [Slime 固定提交源码](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L281-L336)

## 2. 换成 verl：工具结果写回下一轮，具体是哪段代码？

上一张图里，工具分派发生在外部 CLI 内。这里换到 verl，只放大**工具返回后怎样继续**这一段。图中两次状态处理都由 `ToolAgentLoop.run()` 调度：

```text
ToolAgentLoop.run()
  |
  +-- GENERATING
  |     +-- _handle_generating_state(...)
  |           +-- server_manager.generate(...)
  |           +-- tool_parser.extract_tool_calls(...)
  |
  +-- PROCESSING_TOOLS
  |     +-- _handle_processing_tools_state(...)
  |           +-- _call_tool(...) -> ToolResponse
  |           +-- add role="tool" message
  |
  +-- next GENERATING turn, or TERMINATED
        +-- on termination: return AgentLoopOutput
```

这样 Slime 和 verl 的差别落在一个看得见的动作上：**Slime 的 CLI 把工具结果随下一次 HTTP 请求带回来；verl 的循环自己把工具结果组织成 `role="tool"` 消息。** 读者能从函数图找到这项差别，再进源码核对。[verl 状态分派](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L169-L180) · [工具反馈回填](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L310-L354)

## 3. 换成 Harbor：外层等待的范围扩大到哪里？

给第一次接触 Harbor 的读者一句背景就够：**一次 Harbor `Trial` 按配置组织任务环境、Agent 执行和验证。** 因此 SkyRL 写下 `results = await trial.run()` 时，等待的是整次 Trial。它随后从 `results.verifier_result` 取分数，从 `results.agent_result.rollout_details` 取逐轮记录。把这个 `await` 和 Slime 的 `await harness.run()` 放在一起，读者就能看见：**委托出去的工作范围不同，返回对象能提供的内容也不同。** [SkyRL 实际读取的字段](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L420-L435)

---

**到这里才接回已有的“三道开关总图”。** 读者已经亲眼见过一次任务怎样跑通，也见过两处真实差异。这时再问“谁决定下一轮、哪些资源跨轮保留、轨迹从哪里取”，每个问题都能指回图里的一行代码。

以上是终端预览，本轮没有修改文件。
````

#### 301 · 用户 · 2026-12-06 04:27:03

````text
把 Codex 这版预览和我上一版放在一起对照，客观说，Codex                                                                 
  在「零基础教学顺序」和「真实代码呈现」这两件最核心的事上做得比我更好；而我这边在「复习效率」「开关 2                   
  对照完整性」和「总图收束」上有 3 处补充价值。两版一合，就是真正可复制给全部 21 个机制的终极模板。                      
  ──────
  一、Codex 做得明显比我好的 3 个地方（完全服气）                                                                        
  
  1. 用 10 行「真实裁剪代码」替代我写的假伪代码（最大亮点）                                                              
      • 我写了 def run_external_cli() / create_sandbox() 这类自造伪代码，读者看完还得再去源码里做一次二次映射（也违背了你
      AGENTS.md 里“优先从真实源码裁剪、不另造包装函数”的约定）；                                                         
      • Codex 直接把 Slime 的 async with boot_agent_sandbox(...) as sb: 裁出 10 行真代码——光是 Python                    
      缩进本身，一眼就讲清了为什么 git_diff 必须在箱内、而 run_evaluation 和 finish_session 可以在箱外，零二次映射成本！ 
  2. 「先看 3 个具体画面，最后才揭晓三道开关总图」的认知顺序更科学                                                       
      • 我的版本一上来就甩出包含 9 个仓库的「3 开关总图」，对没看过 Slime / Claude Code 的零基础读者依然偏重；           
      • Codex 先让你亲眼看懂 1 个 Slime 完整调用树 + 10 行真代码，再只换 verl 看 1 处真差异，再只换 SkyRL → Harbor 看 1  
      处真差异，最后才亮出「3 开关总图」——此时总图里的每一个选项都能直接指回前面刚看过的某一行真代码，完全不发飘！       
  3. 嵌套树形调用图比我扁平的 5 行箭头更忠实于真实执行作用域                                                             
      • 把手指停在 agent_exit_code = await harness.run(...)，树形缩进直接把「CLI 在等待期间多次走 HTTP 经 Adapter 问     
      SGLang」和「async with 沙箱作用域」表达得清清楚楚。                                                                
  
  ──────
  二、我这边值得保留、用来补齐 Codex 短板的 3 个地方                                                                     
  
  1. 给复习模式留一条 1 秒直达总图的快捷入口                                                                             
      • Codex 的“先具体后抽象”对第一次学最好，但以后复习或面试前速查时，每次都要先滚过 3 节代码才能看到总图。在文档第 1  
      行加一句 第一次读从 §1 跟起 · 复习速查：[直达三道开关总图](#switches) 就能两全其美。                               
  2. 在 §2 verl 的调用树里补进 1 行清理边界（create → execute → finally: release）                                       
      • Codex 的 §1 Slime 已经用 async with 展示了工作区沙箱寿命（开关 2），但 §2 verl 的树只写了 _call_tool(...) ->     
      ToolResponse，漏掉了 BaseTool 的 create / execute / finally: release（及教程远端工具服务）。只补这 1 行，前面 §1 vs
      §2 就同时埋好了开关 1 和开关 2 的全部伏笔，到 §4 总图时一点不突兀。                                                
  3. 保留总图里的完整设计选项 + 折叠 10 仓表 + 排障三问                                                                  
      • Codex 这版预览停在“接回三道开关总图”之前；把我们刚定型的「三道开关选项总图 + 3 仓组合表 + 折叠 10 仓速查表 +     
      排障三问」完整接在 §4 后面，整篇既有落地源码骨头，又有高空设计全景和验收题。                                       
  
  ──────
  三、合体后的「终极统一构建模板」（同时解决你前面所有的困惑）                                                           
  
  把两家最强的部分拼起来，你就得到了今后 21                                                                              
  个机制全部通用的同一套结构（熟悉机制和陌生机制都能用，绝不需要通读全仓，也绝不再飘在空中）：                           
  
    顶部快捷栏：初次学习从 §1 真实代码跟起 ｜ 复习直达：[§4 三道开关总图]                                                
  
    §1. 【1 个主力仓的真实树形调用图 + 10 行真实裁剪代码】  ← 采纳 Codex（真缩进替代假伪代码）                           
    §2. 【对照仓 1：只放大第 1 处核心分叉】                  ← 采纳 Codex + 补 1 行清理边界（verl）                      
    §3. 【对照仓 2：只放大反例 / 边界扩展】                  ← 采纳 Codex（SkyRL → Harbor）                              
    §4. 【抽象收束：三道开关总图 + 3 仓表 + 折叠全景表 + 排障三问】 ← 保留我的总图与收束框架                             
  
  你看这个合体结构——用真实裁剪代码建立 0→1 实感（零基础也能读懂），用 2 个最小切片逼出分叉，最后用三道开关总图把 9       
  仓和排障三问一次收拢——是不是已经完全达到了你心目中“既具体、又抽象、还能统一复用”的理想状态？                           
  
  如果认同，我们就按这套合体版直接升级                                                                                   
  00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md（继续保 
  持 draft 供你最后通读验收）。              
这里是 Gemini 给出的意见，请看。请编织看一下，他的意见中有哪些科学的地方，以及你原本的意见当中有哪些科学的地方，哪里做得更好。然后看一下你 Skated 出的最终版本应该是什么样的。
````

#### 302 · 助手回复 · 2026-12-06 04:27:18

````text
**对 #1 Agent Sandbox Harness，我会采用合体版。** 我的版本更适合第一次读，Gemini 的版本更适合读完后复习。两者真正值得统一的是阅读顺序：**先跟通一个真实实现，再用对照说明哪些地方可以换，最后看设计总图。** 至于是否需要两个对照仓、三道开关和十行代码，要由每个机制自己决定。

### 两版分别好在哪里

| 问题 | 哪个做法更好 | 理由 |
|---|---|---|
| 第一次读，怎样获得实现的实感？ | **我的版本：先看 Slime 的一次任务，调用图紧贴真实代码。** | 这符合先看完整实例再抽象的学习思路。图告诉你“谁在等谁”，代码缩进告诉你“取 diff 时沙箱还在不在”。读者可以拿两种表示相互核对。 |
| 怎样从一个实现提炼出机制？ | **我的版本：每次换仓只回答一个问题。** | 看 verl 时仍然追同一个工具结果 `4`，只改变循环的所有者；看 SkyRL 时仍然站在 `await` 的返回点，只改变委托范围。读者更容易判断差异究竟由什么引起。 |
| 怎样把沙箱寿命讲完整？ | **Gemini 的补充更好：在 verl 图里画出 `BaseTool` 的清理。** | Slime 的 CLI 退出后，工作区还要保留到取完 diff。verl 的 `BaseTool` 实例则在单次调用结束时由 `finally` 释放。两个真实时刻摆在一起，“资源寿命”才有具体含义。远端工具服务的容器寿命另由服务端管理。[verl 的工具分派与释放](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L476-L496) |
| 已经读过 Slime，怎样快速复习？ | **Gemini 的双入口更好：顶部直达总图，九仓表折叠。** | 初学者需要逐步建立调用关系；熟悉这条链的读者往往只想查一个分叉。两个入口能服务这两种任务。 |

我会收回两种过强的说法。第一，“先具体后抽象”对你这次有直接依据：你是在把自己放到 `harness.run()` 的返回点之后，才分清退出码和训练样本。它不意味着所有读者都必须先读代码。第二，**固定十行、两个对照仓、三道开关**没有同样的依据。以后讲 Delta Weight Sync，一次基线与增量的交接若已足够，一张发送端到接收端的图就能成立。

### 我会交付的 #1 主文长这样

顶部导航放在标题下面：

**第一次读：一次 Slime 任务从启动到收尾 ｜ 已读过：直达三道开关总图 ｜ 核对实现：固定版本报告**

**§1　Slime：一次 `await`，里面怎么跑了多轮？**

先给一道题：“让 Agent 修一个 bug。第一轮测试失败，第二轮继续修改。”然后把读者放在 rollout 的调用位置。主图我会画成这样：

```text
_generate()
  +-- adapter.open_session(session_id, ...)
  |
  +-- async with boot_agent_sandbox(...) as sb:
  |     +-- baseline = await swe.prepare_workspace(sb, ...)
  |     +-- agent_exit_code = await harness.run(sb, ...)
  |     |     +-- launch_and_wait() -> run_agent() -> exec_and_wait()
  |     |           |
  |     |           +-- Claude CLI in sandbox
  |     |                 <-- HTTP --> Adapter <-- generate --> SGLang
  |     |
  |     +-- diff_text = await swe.git_diff(sb, workdir, baseline)
  |
  +-- reward, applied_cleanly = await swe.run_evaluation(...)
  +-- samples = await adapter.finish_session(session_id, ...)
  +-- return samples
```

图旁边放一段固定提交的源码裁剪，保留 `async with` 的真实缩进。文字只解释读者最容易混淆的两次返回：**工具把测试结果交给 CLI，任务可以继续；`harness.run()` 把退出码交给 rollout，任务开始收尾。** 再让读者看缩进回答：“CLI 已退出，为什么沙箱还要多活一会儿？”因为 `git_diff` 还要从里面读取工作区。[Slime 启动、取 diff、评分和导出样本](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L269-L336)

**§2　verl：只放大 Slime 图里看不到的那一段。**

Slime 的工具分派发生在外部 CLI 内。到了 verl，正好能打开这段代码，看到工具输出怎样进入下一轮：

```text
ToolAgentLoop.run()
  +-- _handle_generating_state()
  |     +-- server_manager.generate()
  |     +-- tool_parser.extract_tool_calls()
  |
  +-- _handle_processing_tools_state()
  |     +-- _call_tool()
  |     |     +-- BaseTool: create -> execute -> finally: release
  |     +-- append role="tool" message
  |
  +-- continue generating, or return AgentLoopOutput
```

这里只引出两个差异：**verl 的框架循环自己回填工具消息；释放这次工具实例之后，整个 Agent 任务仍然可以继续。** 读者由此看懂了开关一和开关二，无需再通读一遍 verl。[生成与工具回填](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L234-L354)

**§3　SkyRL → Harbor：只看一个不同的返回对象。**

先给没读过 Harbor 的人一句定义：**一次 Harbor `Trial` 按配置组织任务环境、Agent 运行和验证。** 然后只追这一行：

```python
results = await trial.run()
```

SkyRL 从 `results.verifier_result` 取分数，从 `results.agent_result.rollout_details` 取各轮生成记录。对照 §1，Slime 等的是 CLI 退出，SkyRL 等的是整个 Trial 返回。**外部 Agent 同样可以直接交回轨迹**，所以“谁控制循环”和“调用方去哪取轨迹”要分别看。这一处已经足以解释 Harbor 为什么值得出现在主文里。[SkyRL 消费 TrialResult 的位置](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L420-L436)

**§4　回到三道开关，做设计和排障。**

这里接回现有总图、三仓组合表、折叠的九仓与 Harbor 速查，以及排障三问。总图里的每个问题都能让读者回指前面的实物：**谁决定下一轮，看工具消息回到哪里；什么必须跨轮保留，看 `release` 和 `git_diff` 的位置；轨迹从哪里取，看 `await` 左边拿到的对象。**

落到仓库，只需要调整[机制主文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md)和[专题导航](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md)。我认为这版最有价值的变化是：**第一次来的读者能沿代码学会一个实现；已经读过 Slime 和 Harbor 的你，点一次就能回到跨框架设计问题。** 本轮是终端预览，尚未修改文件。
````

#### 303 · 用户 · 2026-12-06 04:28:52

````text
但我觉得这边的 mechanism 也有好地方，就是说它能告诉我们如何设计，或者说每个框架对应的这样一个取舍。只不过它不应该作为 mechanism 的存在。
````

#### 304 · 助手回复 · 2026-12-06 04:29:00

````text
我同意。**你认可的是现有内容的价值，质疑的是它被放在了“机制原理”这个位置。** 那张三开关图回答得很好的是：**“如果我要设计一个 Agent Harness，有哪些选择，各框架为什么选得不同？”** 而你点开 `agent-sandbox-harness-mechanism.md` 时，首先想知道的是：**“给一个 Agent 一道任务，这套东西究竟怎样跑起来？”** 这是两篇各自值得写的文章。

我会据此修改之前的建议：**把现有设计总图升格成独立的设计对照入口，而不是继续在机制主文前面叠加教学章节。** 具体放法如下：

```text
agent-sandbox-harness/
├── README.md
├── agent-sandbox-harness-mechanism.md
├── implementations/
│   ├── README.md
│   ├── loop-control-and-model-routing.md
│   ├── sandbox-scope-and-lifecycle.md
│   └── rollout-results-and-trace-delivery.md
└── reports/
    └── <framework>.md
```

这里画的是主要阅读入口。现有 01–04 四篇细读材料也可以从 `implementations/README.md` 链进去。

| 文件 | 读者带着什么问题进来 | 具体放什么 |
|---|---|---|
| `agent-sandbox-harness-mechanism.md` | **它是怎么工作的？** | 一道真实任务、一张 Slime 函数调用图、一段保留作用域的源码。跟完之后提炼出跨框架的关系：rollout 把任务与环境交给执行者；工具观察回到本次交互；执行结束后调用方取回约定的结果。 |
| `implementations/README.md` | **我要设计或选择一种实现，该怎样取舍？** | 现有三开关总图、Slime / verl / SkyRL 组合表、折叠的九仓与 Harbor 速查、排障三问，以及三篇分水岭的入口。 |
| 专题 `README.md` | **我今天从哪里读？** | 给两个清楚的链接：**理解工作原理**、**比较架构取舍**。固定版本源码报告另列为查证入口。 |

**机制主文也不等于 Slime 教程。** Slime 在里面承担的是“给原理一个真实实现”。例如，正文带你停在 `agent_exit_code = await harness.run(...)`，看清等待期间可以发生多轮工具交互，等待结束后 rollout 还要取 diff 和样本。最后擦掉函数名，读者仍能留下一个认识：**工具返回给 Agent，推进的是一轮交互；执行器返回给 rollout，结束的是一次任务。** 到这里，主文就完成了职责。想进一步知道“能不能让框架自己跑循环”“能不能从 Trial 的返回对象直接拿轨迹”，再打开设计对照页。

这条分工也适用于其他机制。以 Delta Weight Sync 为例，**原理页**跟一次更新，讲清接收端怎样从已有基线应用增量并得到目标版本；**设计对照页**再比较增量怎么编码、经哪里传输、基线失配时怎样恢复。如果分叉很少，一小节就够，无需为了目录一致另开一篇。

所以，对眼前的 #1，**我会保留 Gemini 那张图，换它的职责和入口；把 `*-mechanism.md` 留给“通过一个真实实现讲透工作原理”。** 这样你以后复习设计时仍能一键看到全景，第一次学机制时也终于有一条可以沿代码走通的路。本轮只是结构建议，未修改文件。
````

#### 305 · 用户 · 2026-12-06 04:31:48

````text
那么现在这里的 01 Slime Sandbox CR、Apivero Tool、Agent Loop、Harper Trial、Handoff 和 Cross Framework、VariationMD 这几个部分的文件是否可以删掉了呢？
在删除之前，请跟我确认一下，你打算删除掉哪些东西？
````

#### 306 · 助手进度 · 2026-12-06 04:31:55

````text
我会先核对这四篇的实际文件名、哪些页面还链接到它们，以及有没有其他页面尚未承接的内容，再给你一份待确认的删除清单。此时只做检查。
````

#### 307 · 助手回复 · 2026-12-06 04:32:15

````text
可以删掉这四篇独立页面。我的建议是**先保留两张有用的调用图，再删四个文件并修复引用**。本轮只做了核查，尚未修改或删除文件。

| 待确认删除的文件 | 内容怎么处理 |
|---|---|
| [01-slime-sandbox-cli.md](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/01-slime-sandbox-cli.md) | 当前机制主文已经有 Slime 的调用图、真实代码剪枝和收尾顺序。原来指向这篇的链接改指主文。 |
| [02-verl-tool-agent-loop.md](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/02-verl-tool-agent-loop.md) | 把 `生成 → 工具调用 → 工具消息回填 → 再次生成` 的函数图并入分水岭一，保留这条能沿源码读下去的路径。 |
| [03-harbor-trial-handoff.md](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/03-harbor-trial-handoff.md) | 把 Miles 与 SkyRL 从 `TrialResult` 分别取哪些字段的并排图并入分水岭三，链接到各自实际依赖的 Harbor 版本。 |
| [04-cross-framework-variants.md](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/04-cross-framework-variants.md) | 五仓的差异已有三篇分水岭、设计速查表和逐仓报告承接。原入口改指对应报告。 |

删除后，`implementations/` 里保留 **设计对照 README + 三篇分水岭**。机制主文和十份 `reports/` 继续作为原理与源码证据入口。我会一起检查全仓旧文件名引用和本地链接。

**这四个文件目前均未被 Git 跟踪，删除后无法用 `git restore` 恢复。请确认：是否按上表先合并两张图，再删除这四个文件？**
````

#### 308 · 用户 · 2026-12-06 04:32:26

````text
是的，就删掉这些。
````

#### 309 · 助手进度 · 2026-12-06 04:32:30

````text
我会先把 verl 和 Harbor 的两张调用图并入对应的分水岭，再删除已确认的四篇文件，最后检查旧链接并运行阅读清单测试。
````

#### 310 · 助手回复 · 2026-12-06 04:32:52

````text
已删除确认的 01–04 四篇单线细读页。`implementations/` 现在只保留设计对照 README 和三篇分水岭，10 份固定版本报告均保留。

两张原图已迁入对应正文：verl 从工具调用到消息回填的函数图在[分水岭一](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/loop-control-and-model-routing.md:53)，Miles 与 SkyRL 从 `TrialResult` 取不同字段的并排图在[分水岭三](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/rollout-results-and-trace-delivery.md:49)。

旧文件名引用为 0。专题内 119 个本地链接均已通过校验，5 项阅读清单测试全部通过。
````

<a id="swimlanes"></a>

### 校正 verl 远端沙箱泳道，审阅并替换最终机制主文

#### 311 · 用户 · 2026-12-06 04:38:07

````text
你看一下当前这个 Agent Sandbox，Harnix、Mechanism、DotaMD 文件，你觉得这里符合你一开始的期待了吗？我怎么觉得他又放了弹数调整图，他又放了具体的函数，总觉得好像有一点点怪怪的。还是说你觉得他这里比较应该适合放永道图？到底应该放哪种图呢？或者说这里有办法去做对应的精炼吗？如果可以，如果你有一个比较好的方案，你是否能够在 terminal 中显示出来？
````

#### 312 · 助手进度 · 2026-12-06 04:38:14

````text
我会先读当前主文，把图、代码和相邻的实现对照放在一起看，再在终端给你一版精简图稿，方便直接比较。
````

#### 313 · 助手回复 · 2026-12-06 04:38:30

````text
**我会给这篇主文选一张三泳道时序图。** 当前版本达到了“能找到真实源码”的目标，但还没有达到“看一眼就懂这个机制怎样运转”的目标。

你觉得怪，主要有两个具体原因。第一，开头的 Slime 函数树和紧接着的 Python 代码都在重复 `_generate → harness.run → git_diff → finish_session`，而最值得弄懂的事情——**rollout 正在等，CLI 却还在连续工作**——被压缩成了函数树里的一行 HTTP 箭头。第二，主文 §4 又放了一遍三开关总图、三仓表、九仓表和排障题，这些在设计对照页已经有完整入口。读到后半篇，问题从“这次任务怎么跑”换成了“九个框架怎么选”。[当前主文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md:11) · [设计对照页](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/README.md:9)

## 我会在主文里放这张图

**一道修代码任务，三个参与者。** 左边的 rollout 负责启动和收尾；中间是任务沙箱里的 Claude CLI 与工作区；右边合并展示 Adapter 和模型服务。时间从上往下走。测试返回“第 8 行失败”是教学示例。

```text
rollout                  sandbox: CLI + workspace         Adapter / SGLang
   |                                |                            |
   |-- open_session(sid) --------------------------------------->|
   |-- harness.run() -------------->|                            |
   |                                |-- messages --------------->|
   |   waiting for CLI              |<-- tool_use ---------------|
   |                                |                            |
   |                                |   run test: line 8 fails   |
   |                                |-- messages + tool_result ->|
   |                                |<-- next model reply -------|
   |                                |                            |
   |<-- exit_code ------------------|                            |
   |-- git_diff() ----------------->|                            |
   |<-- diff -----------------------|                            |
   |   leave sandbox context        x                            |
   |                                                             |
   |   evaluate(diff) -> reward                                  |
   |-- finish_session(sid, reward) ----------------------------->|
   |<-- samples -------------------------------------------------|
```

这张图只要求读者看懂三个位置：

1. **看左边的空白。** `await harness.run()` 等待整次 CLI 运行结束。在这段等待里，CLI 已经可以调用工具、收到“第 8 行失败”，再向模型发起下一轮请求。工具返回了一次，任务仍然在跑。
2. **看中间的 `x`。** `exit_code` 到达时，CLI 已退出，但工作区还在。rollout 趁此时取出 diff，随后才离开沙箱上下文。这就是 CLI 和工作区各自的寿命。
3. **看最下面的箭头。** 沙箱已释放，Adapter 侧的会话轨迹仍可读取。rollout 评估 diff 得到 reward，再调用 `finish_session` 取回训练样本。**退出码、补丁、样本来自三个不同的交接。** [Slime 固定提交的调用与收尾](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L281-L336)

## 正文怎样精炼

我会把标题改成 **《Agent Harness · 一次任务由谁运行，结果怎样回到 rollout？》**，正文只留三块：

| 位置 | 放什么 |
|---|---|
| **首屏** | 上面这张泳道图和三个读图点。这是唯一主图。 |
| **图下** | 一个默认折叠的“对回真实源码”。保留 `async with` 的源码剪枝，让读者展开就能验证 `git_diff` 的确在块内、评估和 `finish_session` 在块外。详细的 `launch_and_wait → run_agent → exec_and_wait` 链回 Slime 报告。 |
| **篇末** | 用两行做跨框架检验：verl 由框架循环把工具反馈写回消息；SkyRL 等 Harbor Trial 返回后，直接从返回对象取逐轮轨迹。随后链接到三道分水岭和设计总图。 |

**泳道图适合当主图，是因为这里最难的关系是“同一时刻谁在等待、谁在工作、数据交给谁”。** 函数树适合回答“接下来打开哪个函数”，开关图适合回答“设计时有哪些选择”。三种图都有价值，把它们放在各自的问题旁边，主文就能短下来。

以上是终端预览，本轮没有修改文件。
````

#### 314 · 用户 · 2026-12-06 04:42:01

````text
、四种表达工具的分工铁律（以后全部 21 个机制通用）                                                                   
  
   表达方式                   │ 专门解决什么问题？（什么  │ 什么时候不要用             │ 在 #1 里的准确位置
                              │ 时候用）                  │                            │
  ────────────────────────────┼───────────────────────────┼────────────────────────────┼─────────────────────────────────
   1. 泳道时序图              │ 多参与者跨边界交互：表现“ │ 单进程纯同步调用，或列举架 │ agent-sandbox-harness-
                              │ 同一时刻谁在等、谁在忙”、 │ 构选项                     │ mechanism.md 唯一主图
                              │ 消息往返与资源销毁点（x） │                            │
   2. 真实裁剪代码（8–15 行） │ 代码结构本身就是设计真相  │ 不要贴超过 20              │ 紧贴泳道图下方直接展开（10 行
                              │ ：async with              │ 行的冗长代码，不要自造假伪 │ async with 真缩进，与图上的 x
                              │ 缩进决定关箱时机、try/fin │ 代码                       │ 双重印证）
                              │ ally 决定取消清理、if     │                            │
                              │ is_last 决定奖励赋值      │                            │
   3. 函数调用树              │ 单进程内源码导航：回答“点 │ 跨进程等待关系（会像刚才那 │ reports/<fw>.md
                              │ 开哪个文件、函数按什么嵌  │ 样把多轮 HTTP 压成一行）   │ 或折叠源码定位区（如
                              │ 套顺序往下追”             │                            │ launch_and_wait → run_agent →
                              │                           │                            │ exec_and_wait）
   4. 开关总图 / 空间框图     │ 跨框架架构选型与权衡：回  │ 拿它冒充零基础的“工作原理” │ implementations/README.md（3
                              │ 答“有哪些设计开关、边界框 │                            │ 开关总图） 与 3 篇分水岭
                              │ 套在谁身上、各家怎么选”   │                            │
  ──────
  二、针对你提的两点疑虑（只画 Slime？要不要露代码？）                                                                   
  
  1. 主文只用 Slime 画完整过程，完全合适                                                                                 
      • 原理页的目标是让零基础读者先亲眼看懂一条完整任务怎样跑通；同时画两张大泳道图反而互相干扰。                       
      • 只需要在篇末用极简 2 行跨仓检验（verl + SkyRL） 提醒读者“Slime 只是其中一种选择”，把完整的多框架设计选择交给     
      00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/README.md              
      承接，职责就彻底干净了。                                                                                           
  2. 唯一建议微调 Codex 的地方：那 10 行 async with 源码不要折叠，直接展开在图下面                                       
      • 才 10 行，紧挨着泳道图放出来，读者一眼就能把图里的 x（离开沙箱上下文） 和代码里的 async with                     
      退缩进对上号，既看懂了图，又摸到了真代码；真正该省掉的是和它重复的那棵 Slime 嵌套函数树（放到 reports/slime.md     
      即可）。                                                                                                           
  
  ──────
  三、最终 agent-sandbox-harness/ 的零重复定稿形态                                                                       
  
   文件                                   │ 唯一职责                            │ 具体保留什么（删掉什么）
  ────────────────────────────────────────┼─────────────────────────────────────┼────────────────────────────────────────
   **00-repo-reading/topics/post-training │ 原理页（~55 行，30 秒读懂怎么运转） │ 保留 3 块：1. 首屏唯一主图：Codex
   -infra/mechanisms/agent-sandbox-harnes │                                     │ 的三泳道时序图 + 3
   s/agent-sandbox-harness-mechanism.md** │                                     │ 个看图要点（左边空白、中间 x、底部
                                          │                                     │ Adapter 独立存活）2. 图下直接展开：10
                                          │                                     │ 行 Slime async with 真实裁剪代码 +
                                          │                                     │ 固定提交链接3. 篇末 2 行跨仓检验（verl
                                          │                                     │ 框架循环回填 + release；SkyRL 等
                                          │                                     │ Harbor 返回直接取 rollout_details）→
                                          │                                     │ 链向
                                          │                                     │ implementations/README.md删掉：与代码
                                          │                                     │ 重复的 Slime 函数树、与设计页重复的 §4
                                          │                                     │ 三开关总图和九仓表
   **00-repo-reading/topics/post-training │ 设计取舍页（已建好，几乎零改动）    │ 保留 三开关总图 + 3 仓组合表 +
   -infra/mechanisms/agent-sandbox-harnes │                                     │ 折叠十仓表 + 排障三问 + 3 篇分水岭入口
   s/implementations/README.md**          │                                     │
   **00-repo-reading/topics/post-training │ 专题双入口                          │ 门 1（怎么运转）→ agent-sandbox-
   -infra/mechanisms/agent-sandbox-harnes │                                     │ harness-mechanism.md；门
   s/README.md**                          │                                     │ 2（怎么设计取舍）→
                                          │                                     │ implementations/README.md；下方保留 10
                                          │                                     │ 份 reports/
  
  这套分工把「泳道图」「10                                                                                               
  行真代码」「函数树」「三开关总图」全部放到了各自最擅长的单一位置，彻底消除重复。确认的话，我现在就把                   
  00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md         
  精炼成这份 3 块版本，并把 00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md        
  的两扇门对回它和 implementations/README.md！                             
这里是 Gemina 给出的对应内容，请看一下他想表达的具体内容是什么，以及你打算如何最后按照他这样的一个意思做对应的修改的话，当前的这个 mechanism 的mD 到底应该改成什么样子。
````

#### 315 · 助手进度 · 2026-12-06 04:42:10

````text
我会核对当前主文、专题导航和 Slime 的固定版本源码，然后在终端给出一份完整预览，让你能直接判断哪些内容该留在原理页、哪些该去设计页。
````

#### 316 · 助手回复 · 2026-12-06 04:42:21

````text
Gemini 想表达的是：**让原理页讲清一次任务怎样运转，让设计页讲清不同框架怎样取舍。** 现在读起来有点怪，原因很具体：主文先用函数树和 Python 代码讲了两次 Slime 的调用顺序，后半篇又重画了一遍 `implementations/README.md` 已经有的三开关总图和九仓表。

我赞成 Gemini 的一个关键调整：**短代码直接展开。** 泳道图能画清“rollout 等待时，CLI 在做什么”；代码里的 `async with` 能让读者亲眼验证“CLI 已退出，为什么还能取 diff”。两者回答的问题不同，紧挨着放有价值。至于“每篇必须 8–15 行代码、必须一张泳道图”，我会把它当作 #1 的合适选择，其他机制再按实际问题选图。

下面是我建议的**主文完整预览**。

---

# Agent Harness · 一次任务怎样交给 Agent，又怎样回到 rollout？

给 Agent 一道修代码的题。第一轮它要求运行测试，测试返回“第 8 行失败”，于是它继续修改。这里有两个不同的返回：**测试结果交给 Agent，任务继续；Agent 进程的退出码交给 rollout，任务进入收尾。**

## 1. 一次 `await` 里可以发生多轮交互

以 Slime 的 SWE 正常训练路径为例。左边的 rollout 启动任务并等待 CLI；中间的 Claude CLI 在任务沙箱里使用同一份工作区；右边合并画出 Adapter 和模型服务。CLI 通过 Adapter 请求模型，Adapter 按会话记录模型交互。“第 8 行失败”是教学例子。

```text
rollout                  sandbox: CLI + workspace         Adapter / SGLang
   |                                |                            |
   |-- open_session(sid) --------------------------------------->|
   |-- prepare workspace ---------->|                            |
   |-- harness.run() -------------->|                            |
   |                                |-- messages --------------->|
   |   waiting for CLI              |<-- tool_use ---------------|
   |                                |   test -> CLI: line 8 fails|
   |                                |-- messages + tool_result ->|
   |                                |<-- next model reply -------|
   |                                |                            |
   |<-- exit_code ------------------|                            |
   |-- git_diff() ----------------->|                            |
   |<-- diff -----------------------|                            |
   |   leave sandbox context        x                            |
   |                                                             |
   |   evaluate(diff) -> reward                                  |
   |-- finish_session(sid, reward) ----------------------------->|
   |<-- samples -------------------------------------------------|
```

- **看左边的等待。** rollout 只调用一次 `await harness.run(...)`。等待期间，CLI 可以收到测试反馈，再带着它请求模型。工具返回一次，整项任务仍在运行。
- **看中间的 `x`。** CLI 退出时，工作区还要留给 rollout 读取补丁。`x` 表示退出沙箱上下文、触发环境清理。
- **看底部的 `samples`。** 工作区的 diff 用于评分，各轮生成记录保存在沙箱外。得到 reward 后，rollout 才通过 Adapter 导出这次任务的训练样本。

## 2. 从源码的缩进看清沙箱寿命

下面按 Slime 固定提交裁剪正常路径，省略外围超时、追踪、指标和部分参数，保留与沙箱寿命有关的作用域。

```python
async with boot_agent_sandbox(md["image"], instance_id, harness=harness, trace=base_sample) as sb:
    baseline = await swe.prepare_workspace(sb, md["workdir"], md)
    agent_exit_code = await harness.run(sb, ...)  # 等到 CLI 退出
    diff_text = await swe.git_diff(sb, md["workdir"], baseline)

reward, applied_cleanly = await swe.run_evaluation(
    md, diff_text=diff_text, timeout_sec=CONFIG.eval_timeout_sec, trace=base_sample
)
samples = await adapter.finish_session(
    session_id, base_sample=base_sample, reward=float(reward)
)
return samples
```

判断图里的 `x` 应画在哪里，只需看两个变量：`git_diff` 需要还活着的 `sb`，所以在块内；评估器拿到的是已经取出的 `diff_text`，所以可以在块外评分。[Slime 的沙箱、评估与会话收尾](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L281-L367)

## 3. 换一个框架，哪一处会变？

- **verl 改变了工具反馈的接收位置。** `ToolAgentLoop` 自己把工具输出写成 `role="tool"` 消息，再决定是否继续生成。对于 `BaseTool`，已创建的工具实例会在 `finally` 中释放，Agent 任务此时仍可继续。[verl 固定版本报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/verl.md)
- **SkyRL 改变了外层等待的范围。** 它委托 Harbor 运行整个 Trial，随后直接从 `TrialResult.agent_result.rollout_details` 取逐轮记录。Slime 等到 CLI 退出后，还要去 Adapter 会话取轨迹。[SkyRL 固定版本报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/skyrl.md)

想比较**谁驱动循环、资源保留多久、轨迹从哪个出口交付**，从这里进入[设计取舍总图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/README.md)。

---

**对应的文件改动只有两处。** [机制主文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md)精炼成上面三节；[专题 README](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md)把“怎么运转”指向主文，把目前仍指向主文 `#three-switches` 的“怎么设计”改指已有的设计页。函数定位由 Slime 报告承接，三开关图、组合表和排障三问由设计页承接。

本轮仅在终端预览，尚未修改文件。
````

#### 317 · 用户 · 2026-12-06 04:44:54

````text
但问题是我在对比看的时候，我觉得非常清楚。这个永道图应该一下子就能看出来是 Slime 的吧？然后我在想的内容是，两座对比的时候其实看起来最清楚。如果把这个部分换一个框架，哪里会变的话，我觉得最好的是把对应的几种框架的永道图直接对应的写出来放在下面，还是怎么样？就是说肯定有哪里是不一样的，还是说其实只需要放一个 Slime，当中去认识是如何实现的？然后的话，其余到底 Viral 是怎么样子的？当前的 Sandbox 的里面其实已经写清楚了。或者说它其实这边我觉得有些地方其实也还好，就是说原本现在这个的样子，我说它好的原因是因为它有些想略得当上面。其实其实如果我看一下后面的这个三道回到三道开关这边，其实我大概就能够清楚。其实如果具体往下看的话，也就是说我的认知，认知层面这一个机制到底是怎么样的，已经被 Slime 所框死了，或者说也不叫框死了。就是说如果需要看别的的话，那在别的 Mechanism 里面能够看到。但是我其实不知道这边最后一到底应该做是怎样修改的。我觉得我也有点混乱，就是这边的每一项对应的层级到底是应该通过怎样的方式，让我的大脑能够更快的理解这里的机制。
````

#### 318 · 助手回复 · 2026-12-06 04:45:08

````text
**我的建议是：保留 Slime 的完整泳道图，在它下面直接放一张 Slime ↔ verl 的局部对照图。** 你已经发现自己在对比时看得最快，所以“换一个框架，哪里会变”值得用图回答。Harbor 用两行补充，三道开关留在篇末收束。这样既能沿一条真实路径走通，也能当场辨认哪些细节只属于 Slime。

你觉得原稿有些地方详略得当，我同意。特别是**读完实例再回看三道开关**，这段顺序值得保留。需要精炼的是重复的部分：同一条 Slime 路径先画函数树、再贴代码、再用另一张图重述，而真正让你看懂的 **Slime 与 verl 的差别**反倒要自己跨段落拼起来。

### 主文里，两张图分别回答什么？

**第一张明确叫「Slime 的一次任务」**。它回答“这个实现怎样跑通”：rollout 等 CLI，CLI 可以多轮请求模型；CLI 退出后先取 diff，再释放工作区，评分后从 Adapter 会话导出 samples。图下保留短代码，因为 `git_diff` 在 `async with` 里面、评分在外面，这个缩进确实比文字讲得清楚。

**第二张叫「把同一个工具结果交回去，换成 verl 会怎样？」** 它只截取第一张图中最值得比较的一段。两边都从“模型要求调用工具”开始，沿同样的三个时刻往下读。终端里可以这样放：

```text
                       Slime: Claude CLI              verl: ToolAgentLoop
                       -----------------              -------------------
Tool returns "4"       observation -> CLI             ToolResponse -> loop
                               |                              |
Next model request     CLI sends tool_result          loop appends role="tool"
                       via Adapter                    and calls generate again
                               |                              |
Executor returns       harness.run() -> exit_code     run() -> AgentLoopOutput
                       trace: Adapter session         token IDs: in the output
```

这张小图的价值是你可以**横着读一行**：

- 看第一行，两边都得把 `4` 交回负责下一轮的循环。**这是共同机制。**
- 看第二行，Slime 跨了 CLI 与 Adapter 之间的 HTTP 边界；verl 在框架循环里追加工具消息。**这是实现选择。**
- 看最后一行，Slime 的 `harness.run()` 交回退出码，verl 的 `run()` 直接交回带 token IDs 的对象。**这是调用方能观察到的后果。**

到了这里，读者就能把 Slime 的名字擦掉，仍然知道去陌生框架里找什么。**这正是两种实现应当出现在同一篇机制主文里的理由。** [Slime 固定版本报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/slime.md) · [verl 固定版本报告](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/reports/verl.md)

### 最终的阅读层级

| 顺序 | 读者脑子里正在问什么 | 主文给什么 |
|---|---|---|
| **1. 看一次运行** | 一道任务到底怎么开始、怎么结束？ | Slime 完整泳道图 + `async with` 短代码 |
| **2. 看一处变化** | 我刚看到的哪些步骤，换个框架还成立？ | 同一段 `call → 4 → 下一轮` 的 Slime / verl 对照图 |
| **3. 检验一个推断** | 外部执行的 Agent 都需要另取轨迹吗？ | 两行 Harbor 反例：SkyRL 委托整个 Trial，仍可从返回对象取 `rollout_details` |
| **4. 回到设计问题** | 我自己设计时，要决定什么？ | 篇末保留三问：**谁推进下一轮？什么状态要跨轮保留？执行器返回后轨迹在哪里？** 完整选项和九仓表链接到[设计取舍页](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/README.md) |

**所以最后这一刀，我会切在“图的范围”上：Slime 画全程，verl 画同一段对照，Harbor 只画出不同的返回边界。** 核心原则是每换一个框架，保留同一道题、同一个观察位置。这样你的注意力会落在“哪里变了”，而不会重新花一遍力气认识整个框架。本轮只是终端方案，未修改文件。
````

#### 319 · 用户 · 2026-12-06 04:47:01

````text
但这里画的太少，其实我不知道它对应的函数调用的关系具体是什么样的。我觉得还是需要有一个函数调用图，或者说一张函数调用图，能够帮我理解一个东西具体是怎样最快实现的。所以说很麻烦，函数调用图我觉得可能太多了，而且并且这个函数调用图和具体的函数，我觉得其实长得差不太多。那么到最后的情况下，其实我就缺的是一个永道图。我觉得永道图会或者说和两个放在稍微近一点的，放在一块，那可能就能够说得比较清楚。

但是谈数调用图，我还是需要去读一个具体的函数，才能够大概明白它具体在干嘛。而且这个函数其实我之前读过，所以我知道它在干什么。但是如果是一个永道图，它每一个地方发给什么东西，它其实就非常清楚。那是否适合把两张函数的一个永道图给具体写出来？但是这边函数调用图在我没有完全理解它具体在干嘛的时候，好像也挺有用的。

能不能从一个大资深的心理学专家以及资深的大厂员工、架构师以及认知学家的角度来看一下，这边到底这个 MD 应该怎么写？
````

#### 320 · 助手回复 · 2026-12-06 04:47:14

````text
**适合放两张泳道图，而且我会把真实函数名直接写在箭头上。** 第一张跟 Slime，第二张跟 verl，两张图用同一道题、同样的阅读方向，紧挨着放。这样你看箭头就知道“谁把什么交给谁”，想下钻时也知道“该点开哪个函数”。主文里不需要再摆一棵重复描述同一路径的完整函数树。

从认知角度看，你卡住的地方是**要在几种表示之间自己做翻译**：函数树说 A 调 B，泳道图说两个进程交换消息，源码又用另一组局部变量表示交付物。你熟悉 Slime 时能自动对上，换到 verl 就要重新拼。解决办法是让一条箭头同时给出三样东西：**调用者、真实函数、返回的数据**。

从工程角度看，这也更准确。`await harness.run()` 是 Python 调用；等待期间，沙箱里的 CLI 又会经 HTTP 请求 Adapter。这两种关系在函数树里都容易被画成“下面还有一层”，在泳道里却一眼能分清。

## 主文预览：同一条测试反馈，在两个框架里怎么走？

两张图都假设测试返回 `test failed`。从上往下是时间；从左往右固定为**等待整项任务的调用方、推进下一轮的执行者、被它调用的模型或工具**。右栏里的模型和工具用名字分别标出。

**图一 · Slime：rollout 等 CLI，CLI 自己推进下一轮**

```text
rollout / _generate           Claude CLI in sandbox          Adapter / model or tool
        |                              |                               |
        |-- harness.run(sb, ...) ----->|                               |
        |                              |-- HTTP messages ------------->| Adapter -> SGLang
        |   awaiting CLI exit          |<-- reply: tool_use -----------|
        |                              |-- run test ------------------>| tool
        |                              |<-- "test failed" -------------|
        |                              |-- HTTP with tool_result ----->| Adapter -> SGLang
        |                              |<-- next model reply ----------|
        |<-- agent_exit_code ----------|                               |
        |                                                              |
        |   swe.git_diff(sb, ...) -> diff_text                          |
        |   leave sandbox context                                      |
        |   swe.run_evaluation(..., diff_text=...) -> reward            |
        |-- adapter.finish_session(session_id, ..., reward=...) ------->| Adapter
        |<-- samples --------------------------------------------------|
```

读这张图，先盯住左栏的 **`awaiting CLI exit`**。这段时间在左栏只占一行，右边却已经完成了“问模型 → 跑工具 → 带反馈再问模型”。再找 `agent_exit_code` 和 `samples` 两条向左的箭头：前者结束 CLI 的运行，后者才是外层 rollout 要交给训练侧的数据。[Slime 的外层调用与收尾](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L281-L336)

**图二 · verl：worker 等 Loop，Loop 在框架里推进下一轮**

```text
worker                        ToolAgentLoop                  model service or tool
   |                               |                                  |
   |-- agent_loop.run(...) ------->|                                  |
   |                               |-- server_manager.generate(...) ->| model
   |                               |<-- generated tokens -------------|
   |                               |   extract_tool_calls(...)         |
   |   awaiting loop output        |                                  |
   |                               |-- _call_tool -> tool.execute --->| BaseTool
   |                               |<-- ToolResponse("test failed") --|
   |                               |   release(instance_id)            |
   |                               |   append role="tool" message      |
   |                               |-- server_manager.generate(...) ->| model
   |                               |<-- next generation --------------|
   |<-- AgentLoopOutput -----------|                                  |
```

这里选的是 `BaseTool` 分支：`_call_tool` 创建工具实例，执行后在 `finally` 中释放已创建的实例，随后 Loop 把工具反馈写入消息。**请横着对比两张图里 `test failed` 的下一步**：Slime 是 CLI 发下一次 HTTP 请求；verl 是 `ToolAgentLoop` 写入 `role="tool"`，再调模型。这里才是两种实现真正分开的地方。[verl 的生成与工具回填](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L234-L354) · [BaseTool 的执行与释放](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L476-L496)

## 函数调用树放在哪里？

**只在泳道图留下了一个具体疑问时，用一小段调用树回答它。** 例如，读者看懂图一，却还不知道“`harness.run()` 怎么真的把 CLI 启动起来”。图下放一个可展开的源码入口就足够：

```text
BaseHarness.run()
  -> ClaudeCodeHarness.launch_and_wait()
     -> run_agent()
        -> exec_and_wait()
```

这四行提供了泳道图没有的信息：启动命令在哪里组装，哪个函数等待进程退出。已经读过 Slime 的你可以跳过；第一次接触的人可以从这里进源码。旁边保留一小段展开的 `async with` 裁剪代码，只验证一个问题：**`git_diff` 为什么在沙箱块内，而评估和样本导出在块外？** [Harness 的启动链](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/harness/common.py#L91-L126)

**最终我会把这篇 MD 排成：一道任务 → 两张相邻的带函数名泳道图 → 一小段源码验证 → 三句原理总结。** 总结只回答：谁等整项任务、谁把工具反馈送进下一轮、执行器返回后调用方还缺什么。Harbor 用一行反例说明“委托给外部 Trial 也能从返回对象取轨迹”，完整的三开关和九仓对照留在[设计取舍页](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/README.md)。

这次我会保留你最看重的**对比阅读**，也保留函数入口。精炼掉的是读者自己把三份重复表示对齐的工作。本轮是终端预览，未修改文件。
````

#### 321 · 用户 · 2026-12-06 04:52:59

````text
但之前函数调用图或者对比的 implementation 里，区别报告里不是说 viral 会把所有东西直接传送给对应的远端沙箱和服务器吗？为什么这里的函数调用图里没有出现沙箱的内容，或者说没有在 viral 的这张图里出现沙箱的内容？
````

#### 322 · 助手进度 · 2026-12-06 04:53:03

````text
我会核对 verl 的 `ToolAgentLoop` 和教程里的 `SandboxTool`，把模型请求、工具服务请求和工具结果回到 Loop 的路径分别画出来。
````

#### 323 · 助手回复 · 2026-12-06 04:53:13

````text
**你记得对：verl 的 `SandboxTool` 教程确实会把代码发给远端沙箱执行。上一张图把“模型服务”和“工具”合在同一栏，又只画到 `tool.execute()`，漏掉了真正跨进沙箱的 HTTP 请求。** 这让人看不出沙箱在哪里。

“把所有东西都发过去”需要收准一点。这个例子里，`ToolAgentLoop` 在框架侧持有对话，并分别向两个端点发不同的数据：

- **给模型服务**的是 `prompt_ids`、采样参数等，用来生成下一段输出。
- **给远端沙箱**的是本次要执行的代码。教程实际发送的 HTTP 请求体是 `{"code": code}`，沙箱返回执行结果，工具从中读取 `stdout` 和 `stderr`。[模型调用参数](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L243-L253) · [沙箱 HTTP 请求与回包](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/examples/tutorial/agent_loop_get_started/sandbox.py#L28-L45)

**verl 这张泳道图应该让 Loop 居中，左边画模型服务，右边明确画远端沙箱。** 用 `print(2 + 2)` 作教学例子：

```text
Model server              ToolAgentLoop + SandboxTool              Remote sandbox
     |                                 |                                  |
     |<-- generate(prompt_ids, ...) ---|                                  |
     |--- output with tool call ------>|                                  |
     |                                 | extract_tool_calls(...)          |
     |                                 | _call_tool -> SandboxTool.execute|
     |                                 |                                  |
     |                                 |-- POST /run_code --------------->|
     |                                 |   {"code": "print(2 + 2)"}       | execute code
     |                                 |<-- stdout: "4", stderr: "" ------|
     |                                 |                                  |
     |                                 | ToolResponse(text="4")           |
     |                                 | append role="tool" message       |
     |<-- generate(updated input) -----|                                  |
```

图里最值得盯住的是 **`4` 回到哪里**。远端沙箱执行完代码，把输出交回框架侧的 `SandboxTool`；`ToolAgentLoop` 把它写进工具消息，再请求模型继续。源码里，**调用工具**的边界是 `_call_tool → tool.execute`，**跨进远端沙箱**的边界是 `SandboxTool.code_interpreter → HTTP POST`。这两处都画出来，才能看懂“调用发生在哪里”和“代码执行在哪里”。[工具分派](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L483-L496) · [输出包装为 ToolResponse](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/examples/tutorial/agent_loop_get_started/sandbox.py#L66-L69) · [工具消息回填](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L343-L352)

和 Slime 并排看，差别可以直接从图上读出来：**verl 教程里，Agent Loop 在沙箱外，每次把一段代码送进去；Slime 的 SWE 示例里，Claude CLI 和工作区在任务沙箱内，CLI 从里面向外请求模型。** 这个对比就是主文值得保留两张泳道图的理由。本轮只校正了终端图稿。
````

#### 324 · 用户 · 2026-12-06 04:54:00

````text
好的，那么整体现在重新看一下这里的 mechanism 这张图到底应该怎么画吧，通过一系列的泳道图
以及函数调用最好涌到图下面再放两个能够对比的函数调用图，这样子就会比较清晰了。或者说直接给出关键位置的代码。
````

#### 325 · 助手回复 · 2026-12-06 04:54:18

````text
我会把这篇 `mechanism.md` 的核心改成 **两张紧挨着的泳道图，下面再放两棵短函数树**。泳道图负责让你看见“谁把什么交给谁”；函数树负责告诉你“刚才那根箭头，源码从哪里进去”。两种图沿用同一个例子：**模型请求执行一段代码，工具返回 `4`，Agent 继续下一轮。**

下面是我建议放进主文的终端预览。

## 1. Slime：rollout 启动一次 CLI，CLI 在沙箱里跑多轮

中间泳道是**任务沙箱里的 Claude CLI 和工作区**。右边是沙箱外的 Adapter 和 SGLang。这里沿用 SWE 训练路径，用 `4` 示意某一轮的工具观察；最终取出的 diff 是整项任务留下的文件改动。

```text
rollout / _generate          task sandbox: CLI + workspace       Adapter / SGLang
        |                                  |                            |
        |-- open_session(sid) ----------------------------------------->|
        |-- prepare_workspace() ---------->|                            |
        |-- harness.run(sb, ...) --------->| start Claude CLI           |
        |                                  |                            |
        |   awaiting CLI exit              |-- messages --------------->|
        |                                  |<-- reply: tool_use --------|
        |                                  |   tool observation: "4"    |
        |                                  |-- messages + tool_result ->|
        |                                  |<-- next model reply -------|
        |                                  |                            |
        |<-- agent_exit_code --------------| CLI exits                  |
        |-- swe.git_diff(sb, ...) -------->| workspace still exists     |
        |<-- diff_text --------------------|                            |
        |   leave sandbox context          x                            |
        |                                                               |
        |   evaluate(diff_text) -> reward                               |
        |-- finish_session(sid, reward) ------------------------------->|
        |<-- samples ---------------------------------------------------|
```

**先盯住左边的 `awaiting CLI exit`。** rollout 只等了一次，CLI 却可以在这段时间内多次请求模型。再看中间的 `x`：CLI 退出时，工作区仍在；rollout 取完 diff，才离开沙箱上下文。模型轨迹记录在右边，所以 `samples` 可以在工作区释放后导出。[Slime 任务调用与收尾](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L269-L336)

## 2. verl：Agent Loop 在框架里，执行代码时才跨进远端沙箱

这张图选用 **verl 的 `SandboxTool` 教程配方**。模型服务和远端沙箱必须分列，因为 Loop 发给它们的数据不同：模型服务收到生成输入，沙箱服务收到 `{"code": code}`。外层 worker 正在等待整段 `ToolAgentLoop.run()`。

```text
Model server                framework: ToolAgentLoop + SandboxTool       Remote sandbox
     |                                      |                                  |
     |<-- generate(prompt_ids, ...) --------|                                  |
     |--- output with tool call ----------->|                                  |
     |                                      | extract_tool_calls()             |
     |                                      | _call_tool() -> tool.execute()   |
     |                                      |                                  |
     |                                      |-- POST /run_code --------------->|
     |                                      |   {"code": "print(2 + 2)"}       | run code
     |                                      |<-- stdout: "4", stderr: "" ------|
     |                                      |                                  |
     |                                      | build ToolResponse; release(id)  |
     |                                      | append role="tool" message       |
     |<-- generate(updated input) ----------|                                  |
     |--- next model output --------------->|                                  |
     |                                      |                                  |
     |                        loop ends: AgentLoopOutput -> worker             |
```

**把两张图里 `4` 之后的第一步对起来看。** Slime 是 **CLI 带着 `tool_result` 再次发 HTTP 请求**；verl 是 **框架里的 Loop 把 `ToolResponse` 写进消息，再调用 `generate`**。两者都让工具观察影响下一轮，负责这次交接的组件不同。verl 图中的 `release(id)` 释放本次 `BaseTool` 实例，远端容器的寿命由工具服务管理。[沙箱 HTTP 请求与回包](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/examples/tutorial/agent_loop_get_started/sandbox.py#L28-L45) · [工具实例的释放](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L483-L496)

## 3. 泳道图下面，只放两棵能带你进源码的函数树

这里我会刻意选**两处最容易看懂箭头、却找不到实现的地方**。这样函数树能提供新信息，也不用把上面的时间线再画一遍。

**Slime：图里的“启动 Claude CLI”，到底是哪几个函数做的？**

```text
_generate()
  -> BaseHarness.run(sb, ...)
     -> ClaudeCodeHarness.launch_and_wait(...)
        |  sets ANTHROPIC_BASE_URL and session credentials
        -> run_agent(...)
           -> exec_and_wait(...) -> exit_code
```

沿这棵树，你能找到 CLI 的启动命令、模型入口和退出码。CLI 启动后的多轮 HTTP 往返看上面的泳道图。[Harness 的公共启动步骤](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/harness/common.py#L91-L126) · [Claude CLI 的启动参数](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/harness/claude_code.py#L86-L109)

**verl：图里的“发给远端沙箱”，到底藏在 `tool.execute()` 的哪一层？**

```text
ToolAgentLoop.run()
  -> _handle_processing_tools_state()
     -> _call_tool(...)
        -> SandboxTool.execute(instance_id, parameters, ...)
           -> code_interpreter(code)
              -> session.post(sandbox_fusion_url, json={"code": code})
```

关键就是最后一行：**`_call_tool()` 选中工具，`SandboxTool.execute()` 准备代码，`session.post(...)` 才真正跨到远端沙箱。** 这是此前那张图最值得补清楚的关系。[verl 的工具分派](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L310-L321) · [SandboxTool 的执行入口](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/examples/tutorial/agent_loop_get_started/sandbox.py#L51-L69)

**主文到这里收束最合适。** 篇末留一句 Harbor 对照：“SkyRL 等待的是整次 `Trial.run()`，可以直接从返回对象读取 `rollout_details`。” 然后链接到[三道开关设计对照页](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/README.md)。

这样的阅读顺序是：**先用泳道看懂一次交接，再用函数树找到实现，最后带着已经看懂的实例比较架构取舍。** 本轮是终端图稿，尚未修改文件。
````

#### 326 · 用户 · 2026-12-06 04:56:24

````text
非常合适，而且比上一版「单图 + 一句话提 verl」明显更好，很适合作为 #1 机制主文的定稿基础。                             
  
  这版为什么特别适合用来讲机制                                                                                           
  
  1. 两张对立的泳道图一并排，核心机制不用解释就立住了                                                                    
      • 上一版只画了 Slime，新手容易误以为“Agent 必须放进沙箱跑 CLI + 靠 Adapter 代理记轨迹”。                           
      • 这版把最对立的两种范式（Slime vs verl）各画成一张三泳道图，再用工具观察 4                                        
      之后的第一步对齐——谁拿控制权、沙箱框住什么、轨迹从哪出，扫完两张图就明白了，不用先背抽象分类。                     
  2. 函数树终于不再和泳道图重复，而是精准补了“从图进源码”的缺口                                                          
      • §3 没有把外层主线再画一遍，而是只下钻泳道图里最黑盒的两个箭头（Slime 怎么起 CLI 并注入 ANTHROPIC_BASE_URL；verl  
      怎么从 tool.execute() 走到 session.                                                                                
      post）。这正好解决了你前面说的“看图明白箭头，但不知道源码躲在哪一层，又不想全仓细读”的痛点。                       
  3. 全篇沿用观察 "4"，和已有主线对齐                                                                                    
      • 直接接上了 00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md 和              
      两轮场景，同时篇末收在 SkyRL / Harbor 一句话对照后直接交给 设计取舍总图，跟设计页零重复。                          
  
  ──────
  落盘前值得顺手微调的 3 个小地方（不改整体骨架）                                                                        
  
  1. 在 §2 开头点破一句“谁站到了中间”                                                                                    
      • 图 1 里模型服务在最右、沙箱里的 CLI 站中间；图 2 里模型服务换到了最左、框架自己的 Loop                           
      站中间（向左调模型，向右调远端沙箱）。                                                                             
      • 不需要改列顺序（图 2                                                                                             
      这样画反而最直观），只要导语顺口点破这句视角切换，读者既不会觉得左右换位突兀，还能一眼记住两者的本质差异。         
  2. 图 2 的 POST /run_code 建议改成 POST sandbox_fusion_url                                                             
      • 这样和 §3 函数树最后一行 session.post(sandbox_fusion_url, json={"code": code}) 逐字对得上，避免读者去 verl       
      源码里搜 /run_code 搜不到（sandbox.py 源码里直接用的是配置变量 sandbox_fusion_url）。                              
  3. 一个可选小取舍：是否保留 6 行 async with 缩进                                                                       
      • 这版为了篇幅克制，拿掉了上一版 Slime 的 async with 裁剪代码，靠文字链接去 Slime 报告 核对 x 的位置。             
      • 默认不加也完全没问题（当前结构最干净，长度刚好）；如果你特别想在不跳页的情况下亲眼验证“CLI 退出后为何还能取      
      diff_text”，只在 §1 图下加一个 <details> 折起 6 行 async with 即可，不会破坏节奏。                                 
  

  另外落盘时，按我们前面的约定顺手补齐标题下的 1 行顶部导航和篇末 1                                                      
  句静态源码核查边界即可。你如果认可这版（以及要不要折起那 6 行 async with），说一声我就按这版更新                       
  00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md 和      
  00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md。                                

这里是Gemini 给出的对应答案，你看一下是否合适。
````

#### 327 · 助手回复 · 2026-12-06 04:56:34

````text
**合适。我会采用这版作为 #1 主文的定稿基础，并选择把 Slime 的 `async with` 源码折叠在第一张图下面。**

Gemini 判断得最准的是：**两张泳道图要围绕同一个观察结果 `4` 来比较。** 在 Slime 图里，沿着 `4` 往下看，下一步是沙箱里的 CLI 带着 `tool_result` 发 HTTP 请求；在 verl 图里，下一步是框架侧 `ToolAgentLoop` 追加 `role="tool"` 消息，再调用模型。这一处差异同时讲清了循环在哪里、沙箱负责什么。两棵短函数树再分别回答“CLI 从哪里启动”和“哪一行真正把代码发给远端”，各有用途。

落盘前的三个微调，我会这样定：

1. **保留图 2 的列顺序，加一句视角提示。** 导语直接写：“上一张图站在中间的是沙箱里的 Claude CLI；这一张站在中间的是框架侧的 `ToolAgentLoop`。它向左请求模型，向右提交待执行代码。”读者马上就能理解为什么模型服务换了位置。
2. **图上写 `POST sandbox_fusion_url`，函数树末端写真实调用。** `sandbox.py` 用的是 `session.post(self.config.get("sandbox_fusion_url"), json={"code": code})`。教程把这个地址配置成 `/run_code`，所以原图的路径有依据；用配置名标箭头更方便读者直接对回源码。[verl 的实际 HTTP 调用](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/examples/tutorial/agent_loop_get_started/sandbox.py#L37-L45)
3. **折叠 Slime 源码，标题就用读者的问题：“CLI 已经退出，为什么还能取 diff？”** 展开后只看 `harness.run` 和 `swe.git_diff` 在同一个 `async with` 里，`run_evaluation` 在块外。图里的 `x` 标成“退出沙箱上下文，触发清理”，这和调用方能直接确认的行为一致。[Slime 的工作区与评估边界](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L281-L307)

**最终阅读顺序就定为：顶部双入口 → Slime 泳道图 → verl 泳道图 → 两棵短函数树 → SkyRL/Harbor 一句对照 → 设计取舍页。** 折叠源码贴在 Slime 图下；篇末注明 `4` 是教学观察，结论来自固定提交的静态核查。专题 README 的“怎么运转”指向主文，“怎么选型”直接指向 `implementations/README.md`。

这套顺序最值得保留的一点是：**第一次读，只看两张图就能解释 `4` 如何进入下一轮；想找实现，再沿两棵函数树点进源码。** 本轮是方案审阅，尚未修改文件。
````

#### 328 · 用户 · 2026-12-06 04:56:44

````text
好的，那么给出你认为最终比较合适的定告，然后在 Terminal 中打印出来。
````

#### 329 · 助手回复 · 2026-12-06 04:56:57

````text
# Agent Harness · 工具返回以后，谁推进下一轮？

[专题导航](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md) · [设计取舍总图](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/README.md)

假设模型要求执行 `print(2 + 2)`，工具输出 `4`。**沿着这个 `4` 看：谁收到它，谁把它交给模型，谁决定再跑一轮？** 等整项任务结束，再看外层调用方拿到了什么。Slime 和 verl 都能跑通这件事，关键交接发生在不同的位置。

## 1. Slime：rollout 等一次 CLI，CLI 在沙箱里推进多轮

在 Slime 的 Coding Agent 示例里，rollout 准备任务工作区，通过 Harness 在沙箱里启动 Claude CLI。CLI 的模型请求发往沙箱外的 Adapter，由 Adapter 调 SGLang 并按会话记录生成。图中 `4` 是单轮工具观察，`diff_text` 是整项修代码任务留下的文件改动。

```text
rollout / _generate          task sandbox: CLI + workspace       Adapter / SGLang
        |                                  |                            |
        |-- open_session(sid) ----------------------------------------->|
        |-- prepare_workspace() ---------->|                            |
        |-- harness.run(sb, ...) --------->| start Claude CLI           |
        |                                  |                            |
        |   awaiting CLI exit              |-- messages --------------->|
        |                                  |<-- reply: tool_use --------|
        |                                  |   tool returns "4" to CLI  |
        |                                  |-- messages + tool_result ->|
        |                                  |<-- next model reply -------|
        |                                  |                            |
        |<-- agent_exit_code --------------| CLI exits                  |
        |-- swe.git_diff(sb, ...) -------->| workspace still exists     |
        |<-- diff_text --------------------|                            |
        |   leave sandbox context          x                            |
        |                                                               |
        |   evaluate(diff_text) -> reward                               |
        |-- finish_session(sid, reward) ------------------------------->|
        |<-- samples ---------------------------------------------------|
```

**看左边的等待。** `await harness.run(...)` 还没返回时，CLI 已经可以拿到 `4`，把它放进下一轮请求，再问模型。等 `harness.run()` 真正返回，rollout 收到的是 **CLI 退出码**。

**看中间的 `x`。** CLI 退出后，rollout 仍需要工作区来取 diff。取完补丁才退出沙箱上下文、触发清理。图中最下面的 `samples` 来自沙箱外的 Adapter 会话，此时工作区可以已经释放。[Slime 的执行与收尾](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/examples/coding_agent_rl/generate.py#L281-L336)

<details>
<summary>CLI 已经退出，为什么还能取 diff？展开看源码缩进</summary>

下面裁剪了正常训练路径，省略追踪、指标和部分参数，保留沙箱上下文的作用域。

```python
async with boot_agent_sandbox(...) as sb:
    baseline = await swe.prepare_workspace(sb, md["workdir"], md)
    agent_exit_code = await harness.run(sb, ...)
    diff_text = await swe.git_diff(sb, md["workdir"], baseline)

reward, applied_cleanly = await swe.run_evaluation(md, diff_text=diff_text, ...)
samples = await adapter.finish_session(session_id, base_sample=base_sample, reward=float(reward))
```

`git_diff` 需要 `sb`，所以位于块内。评估器需要的是已取出的 `diff_text`，所以可以在块外运行。

</details>

## 2. verl：Loop 在框架里，一段代码被送到远端沙箱

上一张图站在中间的是沙箱里的 Claude CLI。这一张站在中间的是框架侧的 `ToolAgentLoop`。在 verl 的 `SandboxTool` 教程配方里，它**向左请求模型，向右提交待执行代码**。外层 worker 等待整段 `agent_loop.run()` 完成。

```text
Model server             framework: ToolAgentLoop + SandboxTool        Remote sandbox
     |                                   |                                   |
     |<-- generate(prompt_ids, ...) -----|                                   |
     |--- output with tool call -------->|                                   |
     |                                   | extract_tool_calls(...)           |
     |                                   | _call_tool -> SandboxTool.execute |
     |                                   |                                   |
     |                                   |-- POST sandbox_fusion_url ------->|
     |                                   |   {"code": "print(2 + 2)"}        | execute
     |                                   |<-- stdout: "4", stderr: "" -------|
     |                                   |                                   |
     |                                   | build ToolResponse(text="4")      |
     |                                   | release(instance_id)              |
     |                                   | append role="tool" message        |
     |<-- generate(updated input) -------|                                   |
     |--- next model output ------------>|                                   |
     |                                   |                                   |
     |                     loop ends: AgentLoopOutput -> worker              |
```

**把两张图中 `4` 后面的第一步对齐。** Slime 的 CLI 收到工具观察，带着它发出下一次 HTTP 请求。verl 的 `SandboxTool` 收到远端输出，将它包装成 `ToolResponse`；框架里的 Loop 把文本追加为 `role="tool"` 消息，再进入下一轮生成。[远端代码执行与输出](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/examples/tutorial/agent_loop_get_started/sandbox.py#L28-L45) · [工具消息回填](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L343-L352)

**再看这张图里的 `release`。** 这里释放的是本次调用创建的 `BaseTool` 实例。Loop 可以继续生成，远端容器的寿命由沙箱服务管理。等整个 Loop 结束，worker 才拿到包含 prompt IDs、response IDs 和 mask 的 `AgentLoopOutput`。[工具实例收尾](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L476-L496) · [最终输出构造](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L182-L209)

## 3. 从两根关键箭头进入源码

**Slime 的 `harness.run()` 怎样真的把 CLI 启动起来？** 沿这条调用链可以找到启动命令、给 CLI 注入的模型入口，以及退出码返回的位置。

```text
_generate()
  -> BaseHarness.run(sb, ...)
     -> ClaudeCodeHarness.launch_and_wait(...)
        |  sets ANTHROPIC_BASE_URL and ANTHROPIC_AUTH_TOKEN
        -> run_agent(...)
           -> exec_and_wait(...) -> exit_code
```

[Harness 公共启动流程](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/harness/common.py#L91-L126) · [Claude CLI 的环境变量与启动命令](https://github.com/THUDM/slime/blob/540ea919e45b8b929198abce008a103be9cfc779/slime/agent/harness/claude_code.py#L86-L109)

**verl 的 `tool.execute()` 在哪一行跨进远端沙箱？** `_call_tool` 找到工具，`SandboxTool.execute` 取出并处理代码，真正发出 HTTP 请求的是 `code_interpreter` 中的 `session.post`。

```text
ToolAgentLoop.run()
  -> _handle_processing_tools_state()
     -> _call_tool(...)
        -> SandboxTool.execute(instance_id, parameters, ...)
           -> code_interpreter(code)
              -> session.post(self.config.get("sandbox_fusion_url"),
                              json={"code": code})
```

[Loop 分派工具调用](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/verl/experimental/agent_loop/tool_agent_loop.py#L310-L321) · [SandboxTool 执行与回包](https://github.com/verl-project/verl/blob/1d367a4f459a43768f76312c0d3430a99ec46b8c/examples/tutorial/agent_loop_get_started/sandbox.py#L28-L69)

**换到陌生框架时，先找两个接收者：工具观察交给谁，整项任务的结果又交给谁。** 找到这两处，再打开外层返回对象，看轨迹在哪里取。SkyRL 就给出了第三种组合：它让 Harbor 执行整次 Trial，却能直接从 `TrialResult.agent_result.rollout_details` 读取逐轮记录。[SkyRL 的实际返回字段](https://github.com/skyrl-project/SkyRL/blob/87d1965324200dcfa73f57f1e58de86514f14172/skyrl/integration/harbor/harbor_generator.py#L420-L436) · [继续比较架构取舍](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/README.md)

以上调用关系依据 Slime `540ea919` 和 verl `1d367a4f` 的静态源码；`print(2 + 2) → 4` 用于对齐两张图的观察位置。本轮为终端定稿预览，未写入文件。
````

#### 330 · 用户 · 2026-12-06 04:58:21

````text
好的，那么就用这个来替换当前这里的 Mechanism。这个md文件吧
````

#### 331 · 助手进度 · 2026-12-06 04:58:33

````text
我会用你确认的终端定稿替换机制主文，把专题 README 中原来指向主文 §4 的链接改到设计取舍页，再检查 Markdown 链接和阅读清单测试。
````

#### 332 · 助手回复 · 2026-12-06 04:59:17

````text
已按确认的定稿替换 [Agent Harness 机制主文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md)。正文用两张泳道图对照同一个工具结果 `4` 在 Slime 和 verl 中怎样进入下一轮，再用两棵短函数树定位 CLI 的启动入口和远端沙箱的 HTTP 调用。

[专题导航](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/README.md) 已分别指向机制主文和设计取舍页。专题状态保留为 `draft`，供你通读验收。

5 项阅读清单测试全部通过，27 个本地链接和 10 处固定提交源码行段已核对。
````

<a id="archive"></a>

### 将本专题对话落实为历史记录

#### 333 · 用户 · 2026-12-06 04:59:19

````text
以及把我们之前关于这里的对话，都应该放在对应的这个 mechanism 下面的 flow 里面，用于作为历史记录。
````

#### 334 · 助手进度 · 2026-12-06 04:59:23

````text
我会先找 `agent-sandbox-harness/` 下已有的 flow 和仓库的历史记录格式，再把这次讨论按消息顺序归档，区分当时的提案、后来的纠正和已经落盘的决定。
````

#### 335 · 助手进度 · 2026-12-06 05:00:17

````text
找到了这次会话的原始消息，连最早那份在聊天界面中被截断的分层方案也有完整文本。我会把原话、终端图稿和纠正按时间保存，在 flow 顶部加阶段索引，方便直接跳到某次决定。
````

### 本次归档回执

````text
已将本次会话中与 Agent Sandbox Harness 有关的 335 条历史消息按时间写入 [flow.md](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/flow.md)，并逐条核对原文。

文件顶部有 12 个阶段入口，可直接回看方案讨论、图稿纠正、删除确认和最终落盘记录。专题 README 已加入「交流历史」链接，5 项阅读清单测试全部通过。
````

### 接续讨论 · #1 收口与第二批场景迁移

#### 336 · 用户 · 2026-12-06 05:01:17

````text
好的，那你是否觉得这样子应该是处于某种最终的形态？
````

#### 337 · 助手回复 · 2026-12-06 05:01:25

````text
**是。就 #1 Agent Sandbox Harness 的内容和目录而言，我认为这一版可以收口了。** 最重要的理由是，你一开始觉得混在一起的两个问题，现在各有一个清楚的入口：

- **“它到底怎么运转？”** 读[机制主文](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/agent-sandbox-harness-mechanism.md)。两张泳道图都追同一个 `4`，读者能直接看出 Slime 和 verl 分别由谁接回工具结果、谁推进下一轮。想知道箭头落在哪行代码，再看下面两棵短函数树。
- **“如果我来设计，该怎么选？”** 读[设计取舍页](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/implementations/README.md)。三道分水岭和跨仓对照在这里发挥作用。需要核实某个说法时查 `reports/`，需要回看一个判断为什么被修正时查 [flow.md](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/flow.md)。

**后续机制值得复用的是这套分工。** #1 有跨进程等待、工具往返和沙箱寿命，所以两张泳道图很合适。Delta Weight Sync 的核心是一次版本更新，一张“已有基线 → 应用增量 → 得到目标版本”的图配关键源码，就可能足够。每篇的图数和仓库数可以不同。

当前 #1 仍登记为 `draft`。我的判断是**结构已定型，内容已可验收**；你通读后确认这就是要保留的版本，再升为 `published`。个人阅读进度单独按你的确认记录。
````

#### 338 · 用户 · 2026-12-06 05:01:48

````text
但我们之前讨论过，应该把这里的 trajectory management 放到 walkthrough 文件夹里，而不应该放到 mechanism 文件夹里?
````

#### 339 · 助手进度 · 2026-12-06 05:01:53

````text
我会核对 `trajectory-management` 现在的位置、TITO 的登记入口，以及当时讨论迁移时用的目录名和切换条件。
````

#### 340 · 助手回复 · 2026-12-06 05:02:09

````text
对，你记得的是之前定下的分层。`trajectory-management` 应该作为跨机制的 **walkthrough** 独立出去。当时蓝图里给这一层定的目录名是 `scenarios/`，目标路径是 `scenarios/trajectory-management/`。[当时的分层决定](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/flow.md:3263)

它跟的是同一项 Claude CLI 任务，从首轮工具调用、第二轮 token 续接，一直走到训练样本导出。按原方案，**看完整两轮案例**就进 `scenarios/trajectory-management/`；**单独学 #1 Harness** 就进 `mechanisms/agent-sandbox-harness/`；**单独学 #3 TITO** 就进 `mechanisms/tito-token-continuity/`。

**这次完成的是 #1 试点，第二批迁移仍待执行。** 我核对了磁盘：完整案例目前仍在 `mechanisms/trajectory-management/`，`domains.json` 的 TITO 入口也仍指向它。原计划是将案例整体迁出、建立独立 TITO 入口并同步切换导航，一次完成。我上一条说“可以收口”，指的是 **#1 专题本身**；整个 `post-training-infra` 的目录分层还有这一步。[当前 TITO 登记](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/funnel_config/domains.json:95) · [两批迁移约定](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/mechanisms/agent-sandbox-harness/flow.md:3447)
````

### #1 已读确认与下一项阅读

#### 341 · 用户 · 2026-12-06 05:03:59

````text
好的，那么你还记得我们当前需要做什么吗？因为我们现在应该可以把这个 Agent Harness 的部分给勾掉了。
````

#### 342 · 助手进度 · 2026-12-06 05:03:59

````text
我会把 #1 Agent Harness 按你这次确认标为已读，核对清单里的下一项，并把这次进度确认接到机制的 flow 里。
````

#### 343 · 助手回复 · 2026-12-06 05:03:59

````text
**#1 Agent Harness 已勾选为 ☑ 已读。** 当前 21 项清单已读 2 项：#3 TITO 和 #1 Agent Harness。进度确认已记入专题 flow，5 项清单测试通过。[阅读清单](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:18)

接下来有两件事：

1. **目录整理**：按之前的第二批方案，把完整两轮 walkthrough 迁到 `scenarios/trajectory-management/`，同时建立 `mechanisms/tito-token-continuity/` 并切换 #3 的入口。
2. **阅读接续**：下一项已标为 **#14 自动化评估**。沿刚读完的 Slime 任务，从工作区的 `git diff` 追到 Verifier 给出的 `reward`，重点看“补丁没通过测试”和“评分器自己出错”怎样区分。[下一项](/home/fredkeira/projects/dextermayhewjd.github.io/00-repo-reading/topics/post-training-infra/current-reading-list.md:88)
````
