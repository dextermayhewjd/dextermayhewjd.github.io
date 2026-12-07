> [← 返回 Post-Training Infra 导航页](../../../README.md) · [← 返回 PR 锚点总索引](README.md)

# PR 锚点 · Prefix Cache 与会话亲和路由（`prefix_cache_session_affinity`）

- **所属 Domain**：`Domain 01 · Rollout 与轨迹样本构建` · **跨仓覆盖**：`7/9`
- **数据底座**：`snapshots/2026-12-04` / `runs/v1-baseline` · **原始证据池**：[raw/prefix_cache_session_affinity.json](raw/prefix_cache_session_affinity.json)
- **扩散基准**：Originator = `verl`（2025-09-09 [#3395](https://github.com/verl-project/verl/pull/3395)） · 1st→4th 扩散时滞 `136d` · 全量 `01_features` 主命中共 **41 条 PR**（`04_shortlist` 主命中 2 条，7/9 仓合入）

---

## 一、按工程子方向聚类的核心 PR

| 工程子方向 | 代表框架与 PR | 状态 | 核心能力 |
| :--- | :--- | :---: | :--- |
| **1. 会话亲和路由与 Radix Cache 分区隔离** | `skyrl` [#1791](https://github.com/skyrl-project/SkyRL/pull/1791)（见 PD 路由）<br>`miles` [#3372](https://github.com/radixark/miles/pull/3372)、[#3373](https://github.com/radixark/miles/pull/3373)、[#2783](https://github.com/radixark/miles/pull/2783) [OPEN]<br>`areal` [#1624](https://github.com/areal-project/AReaL/pull/1624)<br>`slime` [#2206](https://github.com/THUDM/slime/pull/2206) [OPEN]<br>`skyrl` [#2568](https://github.com/skyrl-project/SkyRL/pull/2568) [OPEN]、[#2408](https://github.com/skyrl-project/SkyRL/pull/2408) [OPEN] | MERGED<br>OPEN | 按 rollout 调用、权重版本或轨迹 `cache_salt` 隔离 Radix Cache；在全异步场景中用 `session_id` 做亲和/均衡路由防止跨版本误复用 |
| **2. 权重同步 / 中断 / 休眠时的 KV 失效与重置** | `verl` [#3395](https://github.com/verl-project/verl/pull/3395)、[#4519](https://github.com/verl-project/verl/pull/4519)<br>`skyrl` [#1824](https://github.com/skyrl-project/SkyRL/pull/1824)、[#2439](https://github.com/skyrl-project/SkyRL/pull/2439) [OPEN]<br>`nemo-rl` [#112](https://github.com/NVIDIA-NeMo/RL/pull/112)、[#1987](https://github.com/NVIDIA-NeMo/RL/pull/1987)<br>`prime-rl` [#1650](https://github.com/PrimeIntellect-ai/prime-rl/pull/1650)、[#2266](https://github.com/PrimeIntellect-ai/prime-rl/pull/2266)、[#4101](https://github.com/PrimeIntellect-ai/prime-rl/pull/4101)<br>`areal` [#421](https://github.com/areal-project/AReaL/pull/421)、[#827](https://github.com/areal-project/AReaL/pull/827)、[#1688](https://github.com/areal-project/AReaL/pull/1688)<br>`slime` [#940](https://github.com/THUDM/slime/pull/940)、[#2522](https://github.com/THUDM/slime/pull/2522) [OPEN] | MERGED<br>OPEN | 权重更新、sleep 或 abort 后及时 reset prefix cache 修复 KL 漂移与 NaN；LoRA 场景按加载计数加盐而非全量清缓存；按每次运行 attempt 生成唯一 salt |
| **3. 命中率观测与跨步 / 跨重启 KV 共享** | `slime` [#1318](https://github.com/THUDM/slime/pull/1318)、[#2425](https://github.com/THUDM/slime/pull/2425) [OPEN]<br>`verl` [#7565](https://github.com/verl-project/verl/pull/7565)、[#6990](https://github.com/verl-project/verl/pull/6990) [OPEN]、[#7292](https://github.com/verl-project/verl/pull/7292) [OPEN]<br>`miles` [#960](https://github.com/radixark/miles/pull/960)、[#2767](https://github.com/radixark/miles/pull/2767) [OPEN]<br>`nemo-rl` [#2843](https://github.com/NVIDIA-NeMo/RL/pull/2843)<br>`relax` [#862](https://github.com/redai-studio/Relax/pull/862) [OPEN] | MERGED<br>OPEN | 采集 SGLang/vLLM prefix cache 命中数与抢占指标；探索 LMCache（跨重启）、Mooncake HiCache（跨实例共享）与 ref model 跨步复用 prompt KV |

---

## 二、跨机制交叉点（组合线索）

- **交叉 [全异步解耦与 Staleness 控流](fully_async_and_staleness.md)**：`miles` [#3373](https://github.com/radixark/miles/pull/3373)（全异步与 session server 分区隔离 radix cache）、`skyrl` [#1824](https://github.com/skyrl-project/SkyRL/pull/1824)（异步 RL 重置运行中请求前缀缓存）。
- **交叉 [Server Mode / 独立推理服务化](server_mode_rollout.md)**：`verl` [#4519](https://github.com/verl-project/verl/pull/4519)（abort 后清理缓存）、[#7565](https://github.com/verl-project/verl/pull/7565)（在 TokenOutput 暴露缓存命中计数）。
- **交叉 [On-Policy Distillation（OPD）](on_policy_distillation_opd.md)**：`miles` [#3372](https://github.com/radixark/miles/pull/3372)、`skyrl` [#2311](https://github.com/skyrl-project/SkyRL/pull/2311)（共前缀蒸馏与教师模型调用缓存隔离）。
- **交叉 [LoRA 在线发布 / Multi-LoRA RL](lora_online_serving_rl.md)**：`skyrl` [#2439](https://github.com/skyrl-project/SkyRL/pull/2439) [OPEN]（按 adapter 加载次数加盐防全局刷新）。

---

## 三、底座口径与阅读衔接

- 本项是 `v1-baseline` 既有核心概念（7/9 仓合入）；目前尚未建立 `mechanisms/` 精读专题，后续结合 [TITO](../../../mechanisms/tito-token-continuity/README.md) 精读时，重点核对 **“会话亲和路由命中复用”与“跨权重版本 KV 缓存污染/必须加盐或 reset（`prime-rl #1650` / `miles #3372`）”** 两面。
