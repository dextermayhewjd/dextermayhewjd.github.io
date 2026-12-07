> [← 返回 Post-Training Infra 导航页](../../../../README.md) · [← 返回检索主稿](../2026-12-07-welm-rl-infra-targets.md)

# 原始检索记录 · 2026-12-07 微信 WXG WeLM RL Infra 定向盲区检索（T1 / T2 / T3）

- **检索日期**：2026-12-07
- **数据底座**：`snapshots/2026-12-04`
- **检索对象**：本地 9 仓全量 `frameworks/<fw>/raw/prs.jsonl`（共 **26,517 条 PR**，含 `MERGED` / `OPEN` / `CLOSED`，而非仅 385 条 `v1-baseline` shortlist）
  - 各仓 PR 总量：`verl=5985`, `slime=2031`, `miles=4783`, `areal=1583`, `roll=284`, `skyrl=2364`, `relax=698`, `nemo-rl=4269`, `prime-rl=4520`

---

## 一、执行的检索条件与噪音过滤

采用两轮 Python 标题正则扫描（第一轮宽召回摸底并识别误匹配；第二轮收紧正则并显式排除 `context manager`、`compact DSA`、`_compact_for_bucket`、`compact duplicated`、`unittest.mock` 等误命中）：

1. **`T1_long_seq_memory`（长序列 RL 显存与并行治理）**：
   - Include: `(context[-_ ]?parallel|\bulysses\b|ring[-_ ]?(?:flash[-_ ]?)?attn|sequence[-_ ]?parallel|chunked[-_ ]?(?:log[-_ ]?prob|logits|loss|gather)|dynamic[-_ ]?batch(?:ing|\s+balance|\s+size)?|long[-_ ]?context|fused[-_ ]?(?:linear[-_ ]?)?cross[-_ ]?entropy|activation[-_ ]?(?:offload|checkpoint))`
   - Exclude: `(\bdoc[s]?\b.*typo|bump |release note|changelog)`
2. **`T2_colocate_offload_profiling`（训推协同资源调度、Offload/IPC 与 GPU 性能剖析）**：
   - Include: `(colocat(?:e|ed|ion)|sleep[_ ]?(?:mode|level)|wake[_ ]?up|free_cache_engine|reloadable[-_ ]?process[-_ ]?group|cuda[-_ ]?ipc|cpu[-_ ]?offload|offload[-_ ]?(?:train|param|optimizer|model|weight)|\bnsys\b|torch\.?profiler|nvtx|memory[-_ ]?peak|profiler[-_ ]?system)`
   - Exclude: `(\bdoc[s]?\b.*typo|bump |release note)`
3. **`T3_env_state_context_compaction`（多轮环境状态管理、上下文压缩/截断/溢出与工具调用容错）**：
   - Include: `(context[-_ ]?compact(?:ion|ed)?|compaction|context[-_ ]?(?:overflow|window|limit|truncat)|overlong[-_ ]?(?:filter|mask|truncat|prompt|response)|tool[-_ ]?(?:call[-_ ]?)?parser|invalid[-_ ]?tool[-_ ]?call|tool[-_ ]?call[-_ ]?(?:parse|error|fail|timeout|retry)|session[-_ ]?state|env[-_ ]?state|state[-_ ]?(?:snapshot|restore|rollback)|idempoten(?:t|cy))`
   - Exclude: `(context manager|compact DSA|_compact_for_bucket|compact duplicated|unittest\.mock)`

---

## 二、各仓命中统计（`MERGED` / `OPEN` / `TOTAL`）

| 框架 | T1 长序列显存与并行 | T2 训推协同 / Offload / Profiler | T3 多轮环境状态 / 上下文压缩 / 工具容错 |
| :--- | :---: | :---: | :---: |
| `verl` | `44 / 19 / 90` | `50 / 17 / 86` | `8 / 12 / 29` |
| `slime` | `8 / 4 / 15` | `17 / 6 / 29` | `0 / 1 / 1` |
| `miles` | `7 / 5 / 16` | `34 / 22 / 66` | `3 / 2 / 7` |
| `areal` | `19 / 0 / 19` | `16 / 5 / 29` | `4 / 1 / 5` |
| `roll` | `1 / 2 / 3` | `0 / 2 / 3` | `0 / 0 / 0` |
| `skyrl` | `16 / 9 / 28` | `33 / 10 / 50` | `6 / 1 / 9` |
| `relax` | `8 / 3 / 12` | `7 / 8 / 20` | `0 / 0 / 0` |
| `nemo-rl` | `34 / 7 / 50` | `62 / 11 / 85` | `7 / 3 / 12` |
| `prime-rl` | `34 / 4 / 56` | `11 / 7 / 24` | `12 / 1 / 18` |
| **活跃命中仓数（MERGED 或 OPEN）** | **9/9** | **9/9** | **7/9** |

---

## 三、原始高信号命中摘录（经去噪核验）

### 1. T1 长序列 RL 显存与并行治理（9/9 仓）

- **`verl`**：
  - `[MERGED]` [#109](https://github.com/verl-project/verl/pull/109) (2025-01-18, files=22) `[misc][Long Context] feat: support ulysses for long context training`
  - `[MERGED]` [#970](https://github.com/verl-project/verl/pull/970) (2025-04-10, files=14) `[Mcore] context parallel`
  - `[MERGED]` [#1739](https://github.com/verl-project/verl/pull/1739) (2025-05-30, files=5) `[vlm] Support ulysses sequence parallelism for vlm`
  - `[MERGED]` [#2651](https://github.com/verl-project/verl/pull/2651) (2025-07-22, files=26) `[BREAKING][megatron] refactor: activation checkpointing APIs`
  - `[MERGED]` [#6593](https://github.com/verl-project/verl/pull/6593) (2026-06-10, files=3) `[fsdp] feat: chunked gather-logsumexp for top-K loss to avoid OOM at long context`
  - `[MERGED]` [#6660](https://github.com/verl-project/verl/pull/6660) (2026-07-20, files=5) `[model, fsdp] fix: support Qwen3.5 linear attention under Ulysses SP`
  - `[MERGED]` [#6555](https://github.com/verl-project/verl/pull/6555) (2026-08-11, files=21) `[megatron] feat: add dynamic context parallel scheduling`
  - `[MERGED]` [#7945](https://github.com/verl-project/verl/pull/7945) (2026-10-15, files=15) `[megatron] feat: add Liger TP fused cross entropy backend`
  - `[MERGED]` [#8654](https://github.com/verl-project/verl/pull/8654) (2026-11-13, files=52) `[perf, fsdp, megatron, veomni] feat: add TileLang fused linear cross entropy`
  - `[MERGED]` [#8888](https://github.com/verl-project/verl/pull/8888) (2026-11-30, files=31) `[perf, hardware, training_utils] feat: optimize CUDA/Ascend fused linear cross entropy with Triton and TileLang`
  - `[MERGED]` [#9009](https://github.com/verl-project/verl/pull/9009) (2026-12-04, files=18) `[fsdp, megatron, veomni, training_utils] feat: support lm_head bias, logit scaling, and softcap in fused linear_cross_entropy`
- **`slime`**：
  - `[MERGED]` [#59](https://github.com/THUDM/slime/pull/59) & [#61](https://github.com/THUDM/slime/pull/61) (2025-07-16, files=6) `Add support of reinforce++-baseline / reinforce++ with Context Parallelism`
  - `[MERGED]` [#73](https://github.com/THUDM/slime/pull/73) (2025-07-21, files=2) `[bug] fix potential bug in zigzag context parallelism`
  - `[MERGED]` [#467](https://github.com/THUDM/slime/pull/467) (2025-11-16, files=3) `[FSDP] Support Context parallelism for FSDP using ring-flash-attn`
  - `[MERGED]` [#1530](https://github.com/THUDM/slime/pull/1530) (2026-02-02, files=2) `[docker] add alloc_extend_torch_fallback for long context`
  - `[MERGED]` [#2235](https://github.com/THUDM/slime/pull/2235) (2026-08-12, files=4) `fix: whiten advantages over the DP group that includes context parallel`
  - `[MERGED]` [#2479](https://github.com/THUDM/slime/pull/2479) (2026-10-17, files=79) `Fix CI regressions and refresh long-context training examples`
- **`areal`**：
  - `[MERGED]` [#278](https://github.com/areal-project/AReaL/pull/278) (2025-08-27, files=16) `feat: support ulysses sequence parallel for FSDP`
  - `[MERGED]` [#297](https://github.com/areal-project/AReaL/pull/297) (2025-09-05, files=69) `refactor: make fsdp and ulysses use independent device meshes`
  - `[MERGED]` [#375](https://github.com/areal-project/AReaL/pull/375) (2025-10-10, files=4) `[Feature] Allgather logprobs rather than logits in seqlen dim in FSDP Ulysses sp`
  - `[MERGED]` [#786](https://github.com/areal-project/AReaL/pull/786) (2026-01-04, files=48) `refactor: allow dynamic batch size without the dynamic_filtering function`
  - `[MERGED]` [#817](https://github.com/areal-project/AReaL/pull/817) (2026-01-12, files=34) `feat(archon): add Context Parallelism (Ulysses SP) support`
  - `[MERGED]` [#1675](https://github.com/areal-project/AReaL/pull/1675) & [#1672](https://github.com/areal-project/AReaL/pull/1672) (2026-09-03/21) `vision DP with context parallelism` / `VLM context parallelism`
  - `[MERGED]` [#1871](https://github.com/areal-project/AReaL/pull/1871) (2026-11-03, files=51) `perf(megatron): Backport chunked logits optimizations to Ascend`
- **`miles`**：
  - `[MERGED]` [#1754](https://github.com/radixark/miles/pull/1754) (2026-07-23, files=3) `fix(opd): align response signals with context parallelism`
  - `[MERGED]` [#2038](https://github.com/radixark/miles/pull/2038) (2026-09-09, files=12) `[feat] Enable THD packed-sequence training for DeepSeek-V4-Flash, with context parallelism`
  - `[MERGED]` [#3219](https://github.com/radixark/miles/pull/3219) (2026-09-14, files=4) `fix: align MTP loss masks with input tokens before context-parallel slicing`
  - `[MERGED]` [#3320](https://github.com/radixark/miles/pull/3320) (2026-10-06, files=6) `[multi-lora v2] Support context parallelism`
  - `[MERGED]` [#4727](https://github.com/radixark/miles/pull/4727) (2026-11-17, files=6) `[TPU] Context parallelism as Ulysses around the flash attention`
  - `[OPEN]` [#5056](https://github.com/radixark/miles/pull/5056) (2026-11-25, files=11) `feat(glm5_next): support context parallelism with --allgather-cp`
- **`skyrl`**：
  - `[MERGED]` [#902](https://github.com/skyrl-project/SkyRL/pull/902) (2026-01-26) & [#1610](https://github.com/skyrl-project/SkyRL/pull/1610) (2026-05-07) `chunked logprobs` / `Default to chunked logprobs for Megatron`
  - `[MERGED]` [#1841](https://github.com/skyrl-project/SkyRL/pull/1841) (2026-06-29, files=5) `[megatron] fused linear cross-entropy for 23x memory savings at 262k context`
  - `[MERGED]` [#2240](https://github.com/skyrl-project/SkyRL/pull/2240) (2026-09-22, files=11) `[feat][sample-support] Add sample replay support for FSDP with Ulysses SP`
  - `[MERGED]` [#2404](https://github.com/skyrl-project/SkyRL/pull/2404) (2026-10-19) & [#2607](https://github.com/skyrl-project/SkyRL/pull/2607) (2026-11-05) `Context parallelism for Qwen3-VL / Qwen3.8-Flash-Next up to 262K`
- **`nemo-rl`**：
  - `[MERGED]` [#274](https://github.com/NVIDIA-NeMo/RL/pull/274) (2025-05-15, files=34) `feat: dynamic batching for training and log prob stages`
  - `[MERGED]` [#704](https://github.com/NVIDIA-NeMo/RL/pull/704) (2025-07-22, files=56) `feat: Enable Context Parallelism and Sequence Packing for MCore and Dtensor`
  - `[MERGED]` [#3494](https://github.com/NVIDIA-NeMo/RL/pull/3494) (2026-08-14, files=25) `feat(vlm): Nemotron Super Omni GRPO with MTP under context parallelism`
  - `[MERGED]` [#3320](https://github.com/NVIDIA-NeMo/RL/pull/3320) (2026-11-05, files=20) `feat: support sequence packing and context parallelism for DTensor value models`
  - `[MERGED]` [#4973](https://github.com/NVIDIA-NeMo/RL/pull/4973) (2026-11-05, files=31) `fix(model-utils): reuse the logits storage for the chunked logprob grad`
- **`prime-rl`**：
  - `[MERGED]` [#1305](https://github.com/PrimeIntellect-ai/prime-rl/pull/1305) (2025-12-16) `Feat ring flash attn` → `[MERGED]` [#4134](https://github.com/PrimeIntellect-ai/prime-rl/pull/4134) (2026-10-19, files=38) `refactor(trainer)!: remove ring context parallelism; Ulysses is the only CP style`
  - `[MERGED]` [#3419](https://github.com/PrimeIntellect-ai/prime-rl/pull/3419) (2026-08-31, files=30) `refactor(trainer): make activation checkpointing operator-based`
  - `[MERGED]` [#3103](https://github.com/PrimeIntellect-ai/prime-rl/pull/3103) (2026-07-23, files=11) `feat(rl): pack multimodal samples with context parallelism`
  - `[MERGED]` [#4771](https://github.com/PrimeIntellect-ai/prime-rl/pull/4771) (2026-12-01, files=10) `context parallelism for Inkling 2 Small and Mini, 256k Small recipe`
- **`relax`**：
  - `[MERGED]` [#490](https://github.com/redai-studio/Relax/pull/490) (2026-11-02, files=5) `feat(moe): forward native activation offload`
  - `[MERGED]` [#505](https://github.com/redai-studio/Relax/pull/505) (2026-11-02, files=20) `feat: add CPU checkpoint export and long-context SFT memory controls`
  - `[MERGED]` [#884](https://github.com/redai-studio/Relax/pull/884) (2026-12-04, files=10) `perf(sft): select LM and MTP head rows with context parallelism`
- **`roll`**：
  - `[MERGED]` [#376](https://github.com/alibaba/ROLL/pull/376) (2026-04-01) `ref log prob dynamic batching`; `[OPEN]` [#494](https://github.com/alibaba/ROLL/pull/494) `dynamic batching`; `[OPEN]` [#530](https://github.com/alibaba/ROLL/pull/530) `enable Ulysses context parallel on XPU`

### 2. T2 训推协同资源调度、Offload/IPC 与 GPU 性能剖析（9/9 仓）

- **`verl`**：
  - `[MERGED]` [#284](https://github.com/verl-project/verl/pull/284) (2025-02-17, files=30) `[misc] feat: support offload parameter and optimizer during rollout`
  - `[MERGED]` [#1464](https://github.com/verl-project/verl/pull/1464) (2025-06-29, files=28) `[rollout] fix: Make free_cache_engine option workable in latest vLLM/SGLang`
  - `[MERGED]` [#4282](https://github.com/verl-project/verl/pull/4282) (2025-11-25, files=11) `[worker] feat: restore colocate workers based on new splited resource pool`
  - `[MERGED]` [#4320](https://github.com/verl-project/verl/pull/4320) (2026-01-21, files=26) `[perf] feat: verl profiler system support Agent Loop scenario and integrate torch.profiler`
  - `[MERGED]` [#4280](https://github.com/verl-project/verl/pull/4280) (2026-01-23, files=37) `[BREAKING][worker, rollout, vllm] feat: implement vLLM colocated training-inference rollout with process separation`
  - `[MERGED]` [#7099](https://github.com/verl-project/verl/pull/7099) (2026-07-21, files=26) & [#7408](https://github.com/verl-project/verl/pull/7408) (2026-08-19, files=43) `re-support torch profiler` / `profiler post hook & comprehensive torch profiler`
- **`slime`**：
  - `[MERGED]` [#536](https://github.com/THUDM/slime/pull/536) (2025-10-20) & [#847](https://github.com/THUDM/slime/pull/847) (2025-11-20) `[FSDP] Optimizer CPU offload` / `Migrate FSDP CPU Offload from DeepSpeed to Native PyTorch FSDPv2`
  - `[MERGED]` [#928](https://github.com/THUDM/slime/pull/928) (2025-11-26) & [#1625](https://github.com/THUDM/slime/pull/1625) (2026-02-25) `ReloadableProcessGroup` fixes
  - `[MERGED]` [#1731](https://github.com/THUDM/slime/pull/1731) (2026-03-17, files=1) `Fix CUDA IPC cache leaks during weight updates`
  - `[MERGED]` [#1888](https://github.com/THUDM/slime/pull/1888) (2026-05-06, files=1) `Fix(checkpoint): add resume/pause in save_model() for offload_train`
  - `[MERGED]` [#2590](https://github.com/THUDM/slime/pull/2590) (2026-12-04, files=3) `Retire a colocated SGLang engine whose Ray actor died and keep the health monitor running`
- **`areal`**：
  - `[MERGED]` [#779](https://github.com/areal-project/AReaL/pull/779) (2025-12-31, files=22) `feat: support colocated engines in the single-controller mode`
  - `[MERGED]` [#815](https://github.com/areal-project/AReaL/pull/815) (2026-01-09, files=23) `feat: use subprocess to fork colocated workers`
  - `[MERGED]` [#1157](https://github.com/areal-project/AReaL/pull/1157) (2026-04-10, files=22) `feat(infra): allow colocation with offloading and disk weight updates`
  - `[MERGED]` [#1310](https://github.com/areal-project/AReaL/pull/1310) (2026-05-20, files=13) `feat(awex): add colocated CUDA IPC weight transfer`
  - `[MERGED]` [#1500](https://github.com/areal-project/AReaL/pull/1500) (2026-08-07, files=33) `feat(colocate): support AWEX colocated actor-rollout training`
  - `[MERGED]` [#1555](https://github.com/areal-project/AReaL/pull/1555) (2026-08-07, files=32) `perf: reduce Megatron training memory peaks`
  - `[MERGED]` [#1749](https://github.com/areal-project/AReaL/pull/1749) (2026-09-23, files=20) `fix(engine): preserve colocate state across offload and recovery`
- **`miles`**：
  - `[MERGED]` [#719](https://github.com/radixark/miles/pull/719) (2026-03-11, files=2) `[feat] CPU mem: release and realloc gradient buffers when offload train engine`
  - `[MERGED]` [#1572](https://github.com/radixark/miles/pull/1572) & [#2223](https://github.com/radixark/miles/pull/2223) (2026-08-07) `--rematerialize-param-from-master-weight` (省去 colocate 下的 bf16 权重备份)
  - `[MERGED]` [#2753](https://github.com/radixark/miles/pull/2753) (2026-09-03, files=16) `refactor(update-weight): colocated transfer as a protocol on the unified updater`
  - `[MERGED]` [#2988](https://github.com/radixark/miles/pull/2988) & [#2993](https://github.com/radixark/miles/pull/2993) (2026-09-26) `Pair a colocated engine at gpu granularity` / `Open colocate to engines narrower than a node`
  - `[MERGED]` [#3995](https://github.com/radixark/miles/pull/3995) (2026-10-26, files=27) `torchtitan: full-parameter GLM-5.3-Flash on 4×8 H200 with CPU offload and NVMe-backed Adam`
  - `[MERGED]` [#4291](https://github.com/radixark/miles/pull/4291) (2026-10-27, files=13) `Back up only trainable params when the colocated LoRA sync skips the base`
- **`skyrl`**：
  - `[MERGED]` [#385](https://github.com/skyrl-project/SkyRL/pull/385) (2025-10-07, files=9) `[trainer] Add option to separately offload optimizer and model weights`
  - `[MERGED]` [#487](https://github.com/skyrl-project/SkyRL/pull/487) (2025-11-22, files=7) `[megatron] improving weight syncing - bucketed param gather + cuda ipc flattening`
  - `[MERGED]` [#1750](https://github.com/skyrl-project/SkyRL/pull/1750) (2026-07-08, files=22) `feat(profiler): drive torch.profiler around the training loop`
  - `[MERGED]` [#1890](https://github.com/skyrl-project/SkyRL/pull/1890) (2026-07-21, files=9) `Add bounded-memory training and colocation controls`
  - `[MERGED]` [#1934](https://github.com/skyrl-project/SkyRL/pull/1934) (2026-07-22, files=9) `[feat] free kv cache during non-colocated weight sync to allow for higher peak gpu_memory_utilization`
  - `[MERGED]` [#2670](https://github.com/skyrl-project/SkyRL/pull/2670) (2026-11-25, files=9) `[train] Colocated partial rollout as a FullyAsyncRayPPOTrainer subclass`
- **`nemo-rl`**：
  - `[MERGED]` [#487](https://github.com/NVIDIA-NeMo/RL/pull/487) (2025-06-19, files=24) `feat: add nsys profiling for dtensor and vllm workers`
  - `[MERGED]` [#2156](https://github.com/NVIDIA-NeMo/RL/pull/2156) (2026-06-17, files=10) `fix: Fix crashes seen with nsys profiling on vLLM workers when TP > 1`
  - `[MERGED]` [#3490](https://github.com/NVIDIA-NeMo/RL/pull/3490) (2026-08-18, files=29) `feat: colocated Megatron reshard`
  - `[MERGED]` [#3628](https://github.com/NVIDIA-NeMo/RL/pull/3628) (2026-08-18, files=37) `feat(megatron): support fractional optimizer CPU offload`
  - `[OPEN]` [#4090](https://github.com/NVIDIA-NeMo/RL/pull/4090) (2026-09-10, files=24) `fix: capture inner vLLM TP-worker nsys traces for ALL ranks`
- **`relax`**：
  - `[MERGED]` [#85](https://github.com/redai-studio/Relax/pull/85) (2026-08-03, files=10) `feat(megatron): add selective CPU offload`
  - `[MERGED]` [#457](https://github.com/redai-studio/Relax/pull/457) (2026-10-20, files=3) `perf: tune Qwen3.5-9B async training and log per-rank memory peaks`
  - `[MERGED]` [#465](https://github.com/redai-studio/Relax/pull/465) (2026-10-26, files=4) `perf(megatron): speed up CUDA IPC weight sync`
  - `[OPEN]` [#672](https://github.com/redai-studio/Relax/pull/672) (2026-11-13, files=3) `fix(sglang): pause admission before every colocate offload`
- **`prime-rl`**：
  - `[MERGED]` [#3552](https://github.com/PrimeIntellect-ai/prime-rl/pull/3552) (2026-09-15, files=2) `perf(optim): reuse pinned CPU buffers in CPUOffloadOptimizer`
  - `[MERGED]` [#4135](https://github.com/PrimeIntellect-ai/prime-rl/pull/4135) (2026-10-17, files=4) `feat(weights): sparse deltas from the full-offload optimizer step, without a snapshot`
  - `[MERGED]` [#4607](https://github.com/PrimeIntellect-ai/prime-rl/pull/4607) (2026-11-20, files=5) `fix(ckpt): exact resumes under full CPU offload and across offloading strategies`
- **`roll`**：
  - `[OPEN]` [#478](https://github.com/alibaba/ROLL/pull/478) (2026-08-04) `is_offload_optimizer_states_in_train_step`
  - `[OPEN]` [#486](https://github.com/alibaba/ROLL/pull/486) (2026-08-21) `Add opt-in CPU-staging transport for colocated weight sync (ROLL_WEIGHT_SYNC_USE_CPU)`

### 3. T3 多轮环境状态管理、上下文压缩/截断/溢出与工具调用容错（7/9 仓）

- **`verl`**：
  - `[MERGED]` [#2063](https://github.com/verl-project/verl/pull/2063) (2025-06-17) & [#6595](https://github.com/verl-project/verl/pull/6595) (2026-06-05) `multimodal overlong prompt length filtering`
  - `[MERGED]` [#3705](https://github.com/verl-project/verl/pull/3705) (2025-10-11) & [#6406](https://github.com/verl-project/verl/pull/6406) (2026-05-21) `gpt-oss / Gemma4 tool parser for agent loop training`
  - `[MERGED]` [#5725](https://github.com/verl-project/verl/pull/5725) (2026-03-24) `fix(trainer): skip dataloader state restore when resuming at epoch boundary`
  - `[MERGED]` [#6542](https://github.com/verl-project/verl/pull/6542) (2026-06-07, files=2) `[rollout] fix: avoid arbitrary code execution in Qwen3 tool parser`
- **`areal`**：
  - `[MERGED]` [#696](https://github.com/areal-project/AReaL/pull/696) (2025-12-09, files=1) `fix: catch tool call parse errors, fall back to no tool calls`
  - `[OPEN]` [#1691](https://github.com/areal-project/AReaL/pull/1691) (2026-09-09, files=2) `feat(openai): support zero-argument tools and XML-escaped parameter parsing in ToolCallParser`
  - `[MERGED]` [#1930](https://github.com/areal-project/AReaL/pull/1930) (2026-11-12) & [#1973](https://github.com/areal-project/AReaL/pull/1973) (2026-11-23) `recognize SGLang multimodal context overflow 400`
  - `[MERGED]` [#1994](https://github.com/areal-project/AReaL/pull/1994) (2026-11-24, files=4) `fix(infra): make outstanding rollout submissions idempotent`
- **`miles`**：
  - `[MERGED]` [#2125](https://github.com/radixark/miles/pull/2125) (2026-08-05, files=3) `feat(session): add always-branch session state`
  - `[MERGED]` [#2710](https://github.com/radixark/miles/pull/2710) & [#2741](https://github.com/radixark/miles/pull/2741) (2026-08-25) `Log compaction-aware rollout metrics` / `Add Terminus 2 compaction training example`
  - `[OPEN]` [#4516](https://github.com/radixark/miles/pull/4516) (2026-10-29, files=5) `fix(tito): pass each family's reasoning and tool-call parsers to the engines`
- **`slime`**：
  - `[OPEN]` [#1857](https://github.com/THUDM/slime/pull/1857) (2026-04-24, files=1) `fix: make Megatron one-shot train() assumptions idempotent across slime rollouts`
- **`skyrl`**：
  - `[MERGED]` [#111](https://github.com/skyrl-project/SkyRL/pull/111) (2025-07-29) & [#1157](https://github.com/skyrl-project/SkyRL/pull/1157) (2026-02-16) `[DAPO] / [Harbor] overlong filtering`
  - `[MERGED]` [#1319](https://github.com/skyrl-project/SkyRL/pull/1319) (2026-03-12, files=3) `change overlong filtering to use stop reasons over checking eos token`
  - `[MERGED]` [#2035](https://github.com/skyrl-project/SkyRL/pull/2035) (2026-08-13, files=3) `[fix][tinker] Make retried training requests idempotent`
  - `[OPEN]` [#2010](https://github.com/skyrl-project/SkyRL/pull/2010) (2026-08-10, files=15) `[feat][checkpoint] Allow selective state restore on resume`
- **`nemo-rl`**：
  - `[MERGED]` [#724](https://github.com/NVIDIA-NeMo/RL/pull/724) (2025-09-01, files=22) & [#2686](https://github.com/NVIDIA-NeMo/RL/pull/2686) (2026-06-05) `Overlong filtering for GRPO` / `grpo advantage clip overlong filter`
  - `[MERGED]` [#2656](https://github.com/NVIDIA-NeMo/RL/pull/2656) (2026-06-06, files=15) `fix(grpo): penalize invalid tool call and malformed thinking`
  - `[MERGED]` [#3844](https://github.com/NVIDIA-NeMo/RL/pull/3844) & [#4384](https://github.com/NVIDIA-NeMo/RL/pull/4384) (2026-09-07 / 10-07) `fix(vllm): return HTTP 400 for chat completion / plain context overflow`
  - `[OPEN]` [#3642](https://github.com/NVIDIA-NeMo/RL/pull/3642) (2026-08-14, files=49) `feat(osworld): validate GRPO training with context compaction`
  - `[OPEN]` [#3910](https://github.com/NVIDIA-NeMo/RL/pull/3910) (2026-08-29, files=23) `feat(nemo-gym): train context-compacted physical traces`
- **`prime-rl`**：
  - `[MERGED]` [#1837](https://github.com/PrimeIntellect-ai/prime-rl/pull/1837) (2026-02-20) `fix Hermes tool parser thread-safety crash under concurrent load`
  - `[MERGED]` [#1844](https://github.com/PrimeIntellect-ai/prime-rl/pull/1844) & [#1882](https://github.com/PrimeIntellect-ai/prime-rl/pull/1882) (2026-02-21/25) `auto detect tool call parser` / `move tool_call_parser resolution to server startup`
  - `[MERGED]` [#2589](https://github.com/PrimeIntellect-ai/prime-rl/pull/2589) (2026-05-22) `feat(orchestrator): per-env state_columns for extra rollout fields`
  - `[MERGED]` [#3478](https://github.com/PrimeIntellect-ai/prime-rl/pull/3478) (2026-09-03, files=9) `feat: visualize compaction attempts and exclude rejected branches`
