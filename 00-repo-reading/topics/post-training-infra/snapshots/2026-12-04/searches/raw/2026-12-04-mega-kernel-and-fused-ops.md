> [← 返回 Post-Training Infra 导航页](../../../../README.md) · [← 返回检索主稿](../2026-12-04-mega-kernel-and-fused-ops.md)

# 原始检索记录 · 2026-12-04 Mega Kernel & Fused Ops

- **数据底座**：`snapshots/2026-12-04` · **检索对象**：`runs/v1-baseline/frameworks/*/`（本地未留存 `raw/`）
- **命令 1（精确匹配 Mega Kernel / Mirage / MPK）**：
  ```bash
  rg -n -i "mega[-_ ]?kernel|megakernel|mirage|mpk" 00-repo-reading/topics/post-training-infra/
  ```
  - **输出**：退出码 1（0 命中）。

- **命令 2（泛化匹配 Kernel / Triton / CUDA Graph / TileLang / Fused）**：
  ```bash
  rg -n -i "kernel|triton|cudagraph|cuda.graph|cutlass|tilelang|fused" 00-repo-reading/topics/post-training-infra/frameworks/*/filtered/
  ```
  - **关键命中摘录**：
    - `slime/filtered/02_recall_audit.md`: `#1050` [CLOSED] `feat: Add Qwen3Moe backward kernel`; `#2383` [OPEN] `feat: add fused Triton log-probability backend for Megatron`
    - `miles/filtered/02_recall_audit.md`: `#4026` [OPEN] `DSA: deterministic generated top-k selection (--miles-dsa-topk-backend cake)`; `#3597` [OPEN] `cake_gdn: deterministic chunked GDN training kernels`; `#3606` [MERGED] `refactor(kernels): move attention kernels to miles/kernels/attention`; `#3607` [MERGED] `refactor(kernels): unify the DSA kernels of GLM-5 and DeepSeek-V4 / V4.1`
    - `miles/filtered/04_shortlist.md`: `#3741` [MERGED, score=0.7359] `perf(loss): fused Triton log-prob + entropy op (--log-probs-backend fused)`
    - `prime-rl/filtered/01_feature_audit.md`: `#3120` [CLOSED] `feat(kernels): add SM100 NVFP4 grouped GEMM`
    - `prime-rl/filtered/04_shortlist.md`: `#3651` [MERGED, score=0.7084] `Mario/overlap moe kernel integration`
    - `nemo-rl/filtered/04_shortlist.md`: `#5514` [MERGED] `fix(single-controller): wire fused linear logprobs into the SC loss`; `#1073` [CLOSED] `feat: Configure the use liger-kernel from Automodel apis`
    - `skyrl/filtered/04_shortlist.md`: `#691` [MERGED] `[tx] accumulate_grads optimisation by fusing with forward backward kernel`
    - `skyrl/filtered/03_rank_audit.md`: `#2685` [MERGED, score=0.7430] `[megatron] Fused sm_100 NVFP4 round-trip kernels for expert_nvfp4`
    - `verl/filtered/04_shortlist.md`: `#8654` [MERGED, score=0.8370] `[perf, fsdp, megatron, veomni] feat: add TileLang fused linear cross...`; `#8096` [MERGED, score=0.8005] `[fsdp, model] fix: run fused LM heads through FSDP2 hooks`
    - `verl/filtered/02_recall_audit.md`: `#3700` [MERGED] `[megatron, model] fix: VLMs using mbridge together with fused kernels`; `#6907` [CLOSED] `Add NPU Triton GDN kernels for Qwen3.5`
