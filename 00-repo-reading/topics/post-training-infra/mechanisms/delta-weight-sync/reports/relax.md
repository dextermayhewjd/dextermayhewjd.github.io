# Relax · 实验分支的 Megatron exporter 与 SGLang loader

[专题导航](../README.md) · [机制正文](../delta-weight-sync-mechanism.md) · 实验分支 [1a6f1ab8622c](https://github.com/redai-studio/Relax/tree/1a6f1ab8622c567fb12450e8d3b956acb1a86e91)

本页的差分调用取自本机保存的远端分支 `origin/RexFlux/feat/delta-verl-core-20261118`。日常 checkout 是 `v0.2.0` · [7ab2134bee3a](https://github.com/redai-studio/Relax/tree/7ab2134bee3a77158c29de82017bd2cd11dd75ac)；两份提交分别定位，不将实验分支当成该 release 的功能。

memory_weight_sync_config 选中支持的配置后，训练侧创建 ShardDeltaExporter。export 按 shard 发布控制信息与 payload；SGLang 注册的 load_delta_weights 解析操作并交给 DeltaReceiver。量化、部分并行布局和适配器等分支在配置阶段仍可选 FULL。

| 交接位置 | 固定版本源码 |
| --- | --- |
| 配置选择 | [relax/backends/megatron/weight_update/delta_export.py:39](https://github.com/redai-studio/Relax/blob/1a6f1ab8622c567fb12450e8d3b956acb1a86e91/relax/backends/megatron/weight_update/delta_export.py#L39) |
| 创建 exporter | [relax/backends/megatron/weight_update/update_weight_from_tensor.py:119](https://github.com/redai-studio/Relax/blob/1a6f1ab8622c567fb12450e8d3b956acb1a86e91/relax/backends/megatron/weight_update/update_weight_from_tensor.py#L119) |
| 训练侧导出 | [relax/backends/megatron/weight_update/delta_export.py:553](https://github.com/redai-studio/Relax/blob/1a6f1ab8622c567fb12450e8d3b956acb1a86e91/relax/backends/megatron/weight_update/delta_export.py#L553) |
| 推理侧应用 | [relax/backends/sglang/delta_loader.py:788](https://github.com/redai-studio/Relax/blob/1a6f1ab8622c567fb12450e8d3b956acb1a86e91/relax/backends/sglang/delta_loader.py#L788) |

## 2026-12-04 调研记录

5 选 1 竞标 RFC [`#372/#374/#386/#390`](https://github.com/redai-studio/Relax/issues/372)（Closed）→ 入选 [`#410`](https://github.com/redai-studio/Relax/issues/410)（5.2 万字设计）；系列 PR：[`#568`](https://github.com/redai-studio/Relax/pull/568)（版本化 FULL 导出）、[`#682`](https://github.com/redai-studio/Relax/pull/682)（共享存储消费 delta）、[`#683`](https://github.com/redai-studio/Relax/pull/683)（TCP 传输），另并行推进高性能异步分片发布 [`#780`](https://github.com/redai-studio/Relax/pull/780)（及已合入的 Teacher 原地 delta 切换 [`#746`](https://github.com/redai-studio/Relax/pull/746)）。

## 原调研提出的复现路线

以下保留原调查的实验设计和目标指标。当前专题没有执行这些实验。

在 Relax 上用「本地 2×3090 + 学校 1×A100」的最小复现路线

个人完全无需 8×H100 即可完成高质量复现与实测验证（3090 `sm_86` 与 A100 `sm_80` 均原生支持 BF16，跳过 FP8/NVFP4 即可）：

1. **三模块解耦切入（MVP 仅 ~600–900 行）**：
   - `relax/distributed/weight_sync/`（纯 CPU）：`uint16` 无损差量编解码 + `FULL/DELTA` `manifest.json` 原子发布 + SHA256 校验与断链报错；
   - `relax/backends/{fsdp_turbo|megatron}/weight_update/`（Producer）：CPU pinned snapshot + 显式 CUDA stream 同步 + 后台线程编码发布；
   - `relax/backends/sglang/`（Consumer）：版本对齐与断链 `FULL` 回退 + 先用本地重建逻辑 checkpoint 复用 SGLang Loader（MVP），再进阶 `custom_weight_loader` 原地覆写。
2. **三轮递进验收**：
   - **纯 CPU 单测**：`FULL` 与 `FULL + 5×DELTA` 逐字节相等；注入单字节篡改、NaN 位模式、`±0.0`、错误 `base_version` 全部 fail-loud；
   - **本地 2×3090 同机闭环**：GPU 0 训 `Qwen2.5-1.5B` / `Qwen3-4B` 10 步（LR=$10^{-6}$）→ GPU 1 SGLang 推理，验收 **1%–5% 稀疏率**、**logprobs max diff = 0.0**、kill 重启推理端后自动 `FULL` 恢复再接 `DELTA`；
   - **学校 A100（训） ↔ 本地 2×3090（推，TP=2）跨公网压测**：跑 `Qwen2.5-7B` 或 `Qwen3-VL-4B`（通过 Tailscale TCP 或 MinIO/S3），实测 **1卡训 → 2卡 TP=2 推** 异构重组与 **10–30× 跨网同步加速比**。
