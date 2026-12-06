> [← 返回 Post-Training Infra 导航页](../../../../README.md) · [← 返回检索主稿](../2026-12-04-eval-repro-sandbox.md)

# 原始检索记录 · 2026-12-04 自动化评估 / 实验复现 Trace / 沙箱编排与排障

- **数据底座**：`snapshots/2026-12-04` · **检索对象**：`runs/v1-baseline/frameworks/*/`（9 仓共 385 条 `04_shortlist` + `01~04` 审计抽检表；本地不含未入库的 `raw/prs.jsonl`）

## 一、执行的检索命令与正则

1. **三主题 Python 扫描（遍历 9 仓 `04_shortlist.jsonl` + 全部 `*.md` 审计表）**：
   - `1_auto_eval`: `\beval(?:uation|uator|s)?\b|benchmark|verifier|verifiers|pass@|swe[-_ ]?bench|reward[-_ ]?(?:server|manager|worker|model|eval)|harbor|grade|grader|judge`
   - `2_repro_trace`: `reproduc|determinis|bitwise|batch[-_ ]?invariant|seed(?:ing)?|\btrace\b|\btracing\b|telemetry|opentelemetry|\botel\b|timeline|replay|debug|observab|dashboard|langfuse|wandb|mlflow`
   - `3_sandbox_k8s`: `sandbox|container|docker|kubernetes|\bk8s\b|\bpod\b|helm|harbor|openenv|env[-_ ]?(?:worker|server|pool)|tool[-_ ]?(?:server|sandbox|exec)|fusion|cleanup|timeout|oom|health[-_ ]?(?:check|manager)|fault[-_ ]?toleran|recover|failover`

2. **集群编排与云沙箱定向排查**：
   ```bash
   rg -n -i "kubernetes|\bk8s\b|\bhelm\b|\bslurm\b|\be2b\b|daytona|opensandbox|\brock\b|runta|harbor" \
     00-repo-reading/topics/post-training-infra/snapshots/2026-12-04/runs/v1-baseline/frameworks/*/*.md
   ```

---

## 二、原始关键命中摘录（按主题归类）

### 1. 自动化评估（Eval / Benchmark / Verifier / Judge）
- `miles`: `#1740` [MERGED] `feat (async): support evaluation for fully-async training (dedicated fleet / pause-the-world / external service)`
- `prime-rl`: `#4210` [MERGED] `feat(inference): allow independent eval sampling alongside replay`; `#3471` [MERGED] `feat: consolidate eval cli`; `#724` [MERGED] `Improve benchmark suite` (`downstream_touch_count_total=1288`); `#4375` [MERGED] `feat: move the env server from verifiers into prime_rl.env`
- `skyrl`: `#171` [MERGED] `[Feature] Eval Only Entry Point`; `#2174` [MERGED] `[eval] Consolidate Eval Functions for Step-Wise and Non-Step Wise`
- `relax`: `#633` [MERGED] `feat(retool): add end-to-end native SFT, GRPO and K8 evaluation`; `#258` [MERGED] `【Task.31】DPO / Reward Modeling`
- `slime`: `#2161` [MERGED] `feat(coding_agent_rl): env-selectable grading protocol + sandbox RPC robustness`
- `roll`: `#364` [MERGED] `feat: Add Reward Model Cluster for LLM-as-Judge in RLVR Pipeline`
- `nemo-rl`: Issue `#5482` `Async GRPO: generation, a model-judged reward and training`

### 2. 实验复现与全链路 Trace / 可观测性
- `verl`: `#8026` [MERGED] `feat: batch-invariant actor forward and sampler log-prob formula`; `#2345` [MERGED] `feat: trace rollout generation and tool calls using weave`; `#5986` [MERGED] `feat: simplify precision_debugger config behavior`
- `relax`: `#279` [MERGED] `feat(replay): add deterministic trajectory replay`; `#761` [MERGED] `feat(replay): add router and multimodal replay manager`; `#555` [MERGED] `feat(agentic): add trajectory and training observability`; `#484` `【No.12 2/3】feat(fault-events): observe local recovery and export OTel logs`
- `miles`: `#3354` [MERGED] `[Sampling Replay] Bounded sampling-support replay`; `#1030` [OPEN] `feat: rollout-data replay and all-gather CP`; `#1405` [MERGED] `Trace witness ids through the model via injected witness parameters`; `#4550` & `#4571` [MERGED] `observer plugin interface + move built-in dashboard onto observer interface`; `#1654` [MERGED] `feat: miles dashboard`
- `areal`: `#539` [MERGED] `feat: introduces session-centric tracing APIs`; `#591` [MERGED] `chore: automates session tracing context`; `#1360` [OPEN] `Add rollout trace logging with trackio`
- `skyrl`: `#2237` [MERGED] `feat(sample-support): capture the sampler's bounded support and trace it across turns`; `#1636` `[feat] Add prometheus logging`
- `nemo-rl`: `#5410` [MERGED] `feat(telemetry)`; `#1534` [MERGED] `feat: per-worker active/idle timeline + IFB size logging`
- `prime-rl`: `#4466` [MERGED] `feat: live draft swaps and sampling replay under speculative decoding`
- `slime`: `#2298` [MERGED] `[NFC] Add observability subfolder`; `#2472` [OPEN] `Add Qwen3-30B FP8-experts deterministic`

### 3. 沙箱编排、限流与排障（含 Kubernetes / 集群侧真实命中）
- `miles`: Issue `#2804` + `#2805`/`#2806`/`#2876` [MERGED] (in-process Harbor + real E2B sandboxes + session URL/sandbox credentials); `#4150` [MERGED] `dashboard: lightweight sandbox health monitor`; `#3617` [OPEN] `fix(harbor): discard infrastructure-only failures`; `#2851` `Let agents outside the cluster reach session servers on more than one host`; `#260` [MERGED] `add background health check`; `#4264` [MERGED] `Delete output store objects once nothing can read them`; `#4906` [OPEN] `refactor(workers): ask a cluster backend what it can do, not whether it is kubernetes`
- `skyrl`: `#923` [MERGED] `[train][Harbor][1/N] Upstream Harbor integration`; `#1074` [MERGED] `[Harbor] Add rate limit for trials/sec and max concurrency`; `#414` [OPEN] `Liheng sandboxes`
- `slime`: `#1956` [MERGED] `Add slime/agent/ and move sandbox impl inside`; `#2161` [MERGED] `sandbox RPC robustness`; `#405` & `#1222` [MERGED] `fault tolerant for rollout engines + CI`
- `areal`: `#1231` [MERGED] `feat: introduce Daytona cloud sandbox backend`
- `roll`: `#384` & `#251` [MERGED] `support rock native env / sokoban sandbox env for ROCK`; `#522` [OPEN] `feat(agentic): add Runta sandbox env and Python code tool`
- `prime-rl`: `#4375` & `#4381` [MERGED] `env server -> env worker pools`; `#3767` [MERGED] `chore: remove Kubernetes deployment path (Helm chart, trainer metrics server)` (架构墓地); `#4916` [OPEN] `feat(inference): add mooncake-master entrypoint and Kubernetes Mooncake`
- `nemo-rl`: `#4500` [MERGED] `feat(checkpoint): add Gym turn-level rollout recovery`
- `relax`: `#705` [MERGED] `feat(recovery): add local recovery for Rollout and ActorFwd`; `#891` [OPEN] `feat(agentic): support cc harness harbor qwen38`
