> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md) · [联立调研：无标签热点聚类](../searches/2026-12-04-unlabeled-cluster-discovery.md)

# PR 锚点 · 推理路由演进：PD 分离 / Dynamo / 自适应并发（`pd_disaggregation_and_routing`）

- **所属 Domain**：`Domain 01 · Rollout 与轨迹样本构建` · **跨仓覆盖**：`4/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/pd_disaggregation_and_routing.json](raw/pd_disaggregation_and_routing.json)
- **检索口径**：属 `v1-baseline` 词表盲区 Cluster 5，源自 [2026-12-04-unlabeled-cluster-discovery.md](../searches/2026-12-04-unlabeled-cluster-discovery.md)（共 9 条聚类锚点）及全量 `01_features` 标题正则补充命中（200 条 PR）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. Prefill-Decode 分离引擎架构** | `slime` [#1080](https://github.com/THUDM/slime/pull/1080)、[#1175](https://github.com/THUDM/slime/pull/1175)、[#1609](https://github.com/THUDM/slime/pull/1609)、[#1735](https://github.com/THUDM/slime/pull/1735)<br>`verl` [#6117](https://github.com/verl-project/verl/pull/6117)、[#6243](https://github.com/verl-project/verl/pull/6243)、[#8645](https://github.com/verl-project/verl/pull/8645) [OPEN]<br>`skyrl` [#1467](https://github.com/skyrl-project/SkyRL/pull/1467)<br>`relax` [#433](https://github.com/redai-studio/Relax/pull/433)<br>`prime-rl` [#2030](https://github.com/PrimeIntellect-ai/prime-rl/pull/2030)<br>`areal` [#1364](https://github.com/areal-project/AReaL/pull/1364) [OPEN] | MERGED<br>OPEN | 拆分 Prefill 与 Decode 独立 EngineGroup；打通 NIXL + Mooncake KV 跨实例传输与多副本 PD 分离推理 |
| **2. 自建 Router 演进与粘性负载路由** | `skyrl` [#1385](https://github.com/skyrl-project/SkyRL/pull/1385)、[#1394](https://github.com/skyrl-project/SkyRL/pull/1394)、[#1791](https://github.com/skyrl-project/SkyRL/pull/1791)、[#1601](https://github.com/skyrl-project/SkyRL/pull/1601)<br>`relax` [#805](https://github.com/redai-studio/Relax/pull/805)<br>`slime` [#1735](https://github.com/THUDM/slime/pull/1735) | MERGED | 引入 `vLLMRouter` 并支持 `sticky_least_loaded` 粘性负载均衡；Relax 用自研原生路由替换 SlimeRouter |
| **3. 接入 Dynamo / ModelExpress 外部控制面** | `nemo-rl` [#4905](https://github.com/NVIDIA-NeMo/RL/pull/4905)、[#4979](https://github.com/NVIDIA-NeMo/RL/pull/4979)、[#5115](https://github.com/NVIDIA-NeMo/RL/pull/5115)、[#4801](https://github.com/NVIDIA-NeMo/RL/pull/4801)、[#4912](https://github.com/NVIDIA-NeMo/RL/pull/4912)、[#2420](https://github.com/NVIDIA-NeMo/RL/pull/2420)<br>`miles` [#3890](https://github.com/radixark/miles/pull/3890)、[#4700](https://github.com/radixark/miles/pull/4700)–[#4702](https://github.com/radixark/miles/pull/4702)、[#4887](https://github.com/radixark/miles/pull/4887)<br>`prime-rl` [#3060](https://github.com/PrimeIntellect-ai/prime-rl/pull/3060)、[#3491](https://github.com/PrimeIntellect-ai/prime-rl/pull/3491)、[#4015](https://github.com/PrimeIntellect-ai/prime-rl/pull/4015) | MERGED | 接入 NVIDIA Dynamo 后端 SDK 与控制面管理多节点会话及 NeMo-Gym；Miles 以 sidecar 集成 Dynamo；Prime-RL 集成 ModelExpress 实现 NIXL 同步与推理服务 |
| **4. 推理积压自适应并发控制** | `prime-rl` [#3285](https://github.com/PrimeIntellect-ai/prime-rl/pull/3285)、[#3309](https://github.com/PrimeIntellect-ai/prime-rl/pull/3309)、[#4273](https://github.com/PrimeIntellect-ai/prime-rl/pull/4273)、[#4403](https://github.com/PrimeIntellect-ai/prime-rl/pull/4403) | MERGED | 根据排队占比与边际吞吐动态调节在途请求并发上限，支持在线评测自适应并发及控制 API 热更新 |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [NIXL / CUDA IPC / P2P 零拷贝权重传输](nixl_ipc_p2p_weight_sync.md)**：`verl` [#6243](https://github.com/verl-project/verl/pull/6243)、`prime-rl` [#3060](https://github.com/PrimeIntellect-ai/prime-rl/pull/3060)（PD 分离同时推动 NIXL / ModelExpress 成为 KV 与权重的共同高速传输层）。
- **交叉 [Server Mode / 独立推理服务化](server_mode_rollout.md)**：`verl` [#6243](https://github.com/verl-project/verl/pull/6243)（PD 分离是 Server Mode 在高并发长上下文下的拓扑细化）。
- **交叉 [Prefix Cache 与会话亲和路由](prefix_cache_session_affinity.md)**：`skyrl` [#1791](https://github.com/skyrl-project/SkyRL/pull/1791)（`sticky_least_loaded` 直接解决长对话粘性与负载均衡冲突）。
- **交叉 [Rollout 投机解码 / MTP 加速](speculative_decoding_rollout.md)**：`prime-rl` [#4795](https://github.com/PrimeIntellect-ai/prime-rl/pull/4795)、`slime` [#1313](https://github.com/THUDM/slime/pull/1313)（PD 分离镜像与 ModelExpress 对 MTP 投机解码的支持）。

---

## 三、底座口径与阅读衔接

- 本项是 `runs/v1-baseline` 无监督聚类浮现的新方向（Cluster 5）；进入阅读清单位置 07（`#15`）精读时，重点先抓第 4 子方向的 **`prime-rl #4403` 自适应并发控制信号与在途上限调节**，再看 PD 分离与外置路由分工。
