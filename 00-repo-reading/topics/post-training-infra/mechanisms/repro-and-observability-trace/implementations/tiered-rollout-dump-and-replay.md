# 切口二 · 分层落盘与复现路线：录盘双阀门（Slime/Miles）vs 批不变算子（verl）

[专题导航](../README.md) · [先看概览图](../repro-and-observability-trace-mechanism.md) · [上一刀：跨边界 Trace 接力](cross-boundary-trace-propagation.md) · [PR 锚点](../../../snapshots/2026-12-04/anchors/repro_and_observability_trace.md)

## 1. 一句话核心矛盾

昨晚 `v10`（`rollout_id=10`）的第 `#12` 号题得了异常 `0.0` 分（或训练 loss 炸了）。今天早上排障面临两个硬约束：
1. **存哪、怎么存**：同一批 `samples` 既要让人 1 秒看懂多轮对话、让看板秒级点读 `loss_mask`，又要让机器能原样重跑整步训练——全塞进一个几 GB 的 `.pt` 会让看板反序列化卡死。
2. **怎么确定性重演**：即使固定随机种子，连续批处理（Continuous Batching）的动态拼批和 CUDA 浮点归约（ULP 差异）仍会让在线重跑从第几个 token 起整段分叉。工业界分化出两条路线：
   - **轨迹录盘隔离派（Slime 原生 + Miles 增强）**：承认在线有微漂，把昨晚样本落盘，在管线入口装双阀门按需短路采样或对账注入；
   - **批不变算子派（verl `#8026`）**：正面替换非确定性/批相关前向核与 `log_softmax` 路径，让推理和训练在任意 micro-batch 布局下逐位一致。

---

## 2. Miles 分层落盘：为什么同一批样本要拆成三份文件？

在 [miles/ray/rollout/debug_data.py · L117–134](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L117-L134) 中，`save_debug_rollout_data()` 会把同一批内存 `samples`（以 `rollout_id=10`、第 `#12` 题 `s12` 为例）按**严格顺序**写成三份文件，分别伺候三类读者：

```text
dump_dir/
├── trajectory_data/rollout_10.jsonl              # ① 给人看对话（纯文本 prompt + messages）
├── dashboard_columns/rollout_10.parquet          # ② 给看板画图（只抽 6 列定长数组，按行秒读）
└── rollout_data/rollout_10.pt                    # ③ 给机器重跑（瘦身后的完整对象快照）
```

1. **给人看对话（`rollout_10.jsonl`）**：存纯文本 `prompt` 和完整 `messages`，方便用 `grep` 或肉眼直接排查。
2. **给看板画图（`rollout_10.parquet`）**：看板点开一道题时，只需要画“逐 token 着色视图”（哪些 token 算 loss、采样概率是多少），因此只抽 6 个定长列单独存成列式文件——看板按行秒读，**完全不用去反序列化几个 GB 的 `.pt`**。
3. **给机器重跑（`rollout_10.pt`）**：存瘦身后的完整样本对象，供后续回放或训练复现。

> **关键顺序（不能反）**：写完 `.jsonl` 后，[debug_data.py · L86–103](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L86-L103) 会立刻在 `L102` 原地执行 `s.metadata.pop("messages", None)` 把冗长对话文本删掉，再写 `.pt`。这样 `.pt` 天然瘦身，不会把长文本重复存两份。

```python
# 教学裁剪：合并展示 debug_data.py:47-134 的三个子步骤，省略路径校验与 evaluation 分支

# 1. 写纯文本对话给人看，写完立刻原地剥离长文本，给后面的 .pt 瘦身
save_debug_trajectory_data(args, samples, id=10)   # -> rollout_10.jsonl
#    内部执行: s.metadata.pop("messages", None)     # s12.metadata 变空

# 2. 只抽 6 列（index / 长度 / tokens / loss_mask / rollout_log_probs）给看板秒读
save_dashboard_columns(samples, pq_path)           # -> rollout_10.parquet

# 3. 把瘦身后的样本对象打包落盘，供机器回放
torch.save({"rollout_id": 10, "samples": [s.to_dict() for s in samples]}, pt_path)  # -> rollout_10.pt
```

<details>
<summary>补充 · 三份文件的真实字段切片、<code>sample_occurrence</code> 与 <code>.tmp</code> 原子替换</summary>

- **① `.jsonl` 单行标本与 `sample_occurrence`（`L14–41`）**：
  `{"sample_index": 12, "sample_occurrence": 0, "group_index": 3, "status": "completed", "reward": 0.0, "prompt": "...", "messages": [...]}`
  虽然只为带 `messages` 的样本写行，但 `sample_occurrence` 在**全量 `samples`** 上计数；即使同题前一条分叉叶子没记对话，看板按统一序号定位 `#12` 也不会串行。
- **② `.parquet` 小行组与原子改名（`L58–84`）**：固定 6 列（`sample_index`、`response_length`、`total_length`、`tokens`、`loss_mask`、`rollout_log_probs`），以 `row_group_size=8` 先写 `rollout_10.tmp`，写完再 `tmp.replace(path)`，既让单题点读只解压 8 行小块，又防止读到写了一半的残缺文件。
- **Slime 同源演进简注**：Slime `18868a79`（[rollout_data_utils.py · L113–175](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/observability/rollout_data_utils.py#L113-L175)）已提供 `.pt` 录盘/回放与 `.straw.json` 索引归档（`RolloutArchive`）；Miles 在此基础上拆出了面向 Dashboard 的 `.jsonl` + `.parquet`。

</details>

---

## 3. Miles 双阀门：多步回归测试里，怎样“既测推理没坏，又防微漂滚雪球”？

### 先看痛点：以一次多步回归测试（CI）为例

```text
[昨晚 · 基准运行]
  generate_rollout() ──▶ save_debug_rollout_data() ──▶ 硬盘 rollout_10.pt (尾 token=92)

[今早 · 回归测试 _get_rollout_data()]
  generate_rollout() ──▶ data (尾 token=99，GPU 浮点微漂)
        │
        ├─(留底)──▶ generated_data (99) ───────────────────────┐
        │                                                      ▼
        └─(换壳)──▶ RolloutDataInjectionUtil.load() ──▶ assert_matches_generated()
                         ▲  读回昨晚 data (92)            ├─ 吻合率 3/4 > 0.70 ──▶ 放行，把昨晚 data (92) 交给训练 ✔
                         │                                │                        （锁死输入，第 10/11/12 步不滚雪球）
                   硬盘 rollout_10.pt                     └─ 吻合率 <= 0.70    ──▶ 抛 AssertionError 拦停 CI ✘
```

由此分出两个阀门：
- **阀门 ①（离线短路）**：跳过采样、直接读昨晚 `.pt`，只测下游（loss / 打包 / 评分）；
- **阀门 ②（先采 → 换壳 → 对账）**：真采一遍验推理没崩，对账过关后换回昨晚录盘锁死下游输入，不过关直接报错拦停 CI。

### 再看源码怎么落这三步

对应源码：[rollout_executor.py · L295–325](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/rollout_executor.py#L295-L325) 与 [debug_data.py · L152–211](https://github.com/radixark/miles/blob/cf91d625b3074f480b31ddcfd6604298407899f3/miles/ray/rollout/debug_data.py#L152-L211)。

> 教学裁剪：省略 legacy rollout v1 分支与权重版本断言。背景假设：昨晚录盘 `#12` 题 `tokens = [10, 20, 64, 65, 91, 92]`（前 2 个是 prompt，后 4 个是 response）；今早重跑时尾 token 漂成 `99`；对账阈值 `min_match_ratio = 0.70`。  
> *注：下文 `meta` 是后处理附带的批次元信息，不参与 token 对账。*

```python
# 【阀门 ①】离线短路：完全不跑采样，直接读昨晚 .pt（用于单测下游 loss / 评分逻辑）
if args.load_debug_rollout_data is not None:
    return load_debug_rollout_data(...)

# 【步骤 1 · 真跑采样】今早在线采出新数据：data 指向 [10, 20, 64, 65, 91, 99]
data = await self.generate_rollout(input)
data, meta = postprocess_rollout_data(data)

# 【阀门 ② · 留底 + 换壳 + 门禁对账】
if RolloutDataInjectionUtil.should_inject(...):
    # 【步骤 2a · 留底】把“今早新采（尾 token=99）”存进临时变量
    generated_data = data

    # 【步骤 2b · 换壳】就在这一行！data 被覆盖换成“昨晚录盘（尾 token=92）”
    data, meta = RolloutDataInjectionUtil.load(...)

    # 【步骤 3 · 门禁质检】拿“今早新采” vs “昨晚录盘”逐条对账（不做重分词，纯比对 token ID）
    #   - prompt   [:-4]: [10, 20] == [10, 20]                 -> 必须 100% 全等 ✔
    #   - response [-4:]: [64, 65, 91, 99] vs [64, 65, 91, 92] -> 吻合率 3/4 = 0.75 > 0.70 ✔ 放行
    #   （若代码真改坏导致吻合率 <= 0.70，这里直接抛 AssertionError 拦停 CI）
    assert_matches_generated(generated=generated_data, injected=data)

# 【步骤 4 · 交付下游】传给训练的 data 是“昨晚录盘（尾 token=92）”，后续训练步输入彻底锁死
return data, meta, metrics
```

---

## 4. verl 对照（`#8026`）：不存文件，怎样让推理大 batch 与训练小 batch 算出同一个概率？

读这一节前，先切掉前两节 Miles“昨晚存 `.pt`、今早读 `.pt`”的剧本——**`verl #8026`（本地 commit [2b4ed682](https://github.com/verl-project/verl/commit/2b4ed6826a39205838d0ca004bdd942334dbe4b6)）根本不存文件，也不是在比抽出来的 token ID 变没变。**

### 4.1 这个 PR 到底在解什么真问题？（为什么同一条样本会在不同 batch 里算两次？）

在同一次正常的 PPO / GRPO 训练第 1 步（此时推理侧和训练侧装的是**同一份权重 `W0`**），同一道 `#12` 题、同一个已经生成出来的 token `64`，天然就要在**两个大小完全不同的 batch** 里各算一次概率（`logprob`）：

```text
同一次 RL 训练第 1 步（两边权重都是 W0，看 #12 题生成的同一个 token 64）：

  第一次算（推理引擎 vLLM 采样时）   正巧和当时在途的 37 条请求动态拼成一批 (batch = 38)
                                     ──▶ 算出 rollout_logprob = -0.2000
                                                                  │
                                                    RL 公式每步都要拿它俩做差；排障也要对这笔账！
                                                                  ▼
  第二次算（训练引擎 FSDP 算 loss）  收齐样本后按固定微批切块重算前向       (micro-batch = 8)
                                     ──▶ 算出 train_logprob   = -0.2600   ✘ 权重没变，却差了 0.06！
```

- **为什么明明权重没变，算同一个词却差了 `0.06`？** 默认情况下，GPU 算矩阵乘和 `softmax` 时会看“当前这一批拼了几条数据”来挑最快的并行加法顺序；一边 38 条、一边 8 条，加法顺序不同，有限位浮点小数就会有偏差（`#8026` 实测关闭开关时，8192 个 token 里 8192 个全对不上）。
- **为什么排障时不能忍这 `0.06`？** 这层浮点底噪不清掉，万一你的训练代码真写出了 bug（比如权重同步漏传了一层参数，或者从 1 卡改成 2 卡后微批切分写错），你根本分不清“到底是代码真坏了，还是因为两边 batch 条数不同引起的正常浮点误差”。
- **`batch_invariant`（批不变）开关干了什么？** 打开后，**禁止 GPU 看“这一批有几条”来换并行算法**（每一行永远按同一种固定顺序算），同时让训练侧和推理采样器走完全相同的概率计算公式。这样不管 38 条一批还是 8 条一批（也不管训练跑 1 卡 `micro-batch=8` 还是 2 卡 `micro-batch=4`），同一份权重对 token `64` 算出的 `logprob` **一位不差（`0 mismatch`）**——此时再对不上，应优先怀疑真 bug。**注意**：PR 记录的 `0 mismatch` 还依赖“模型侧算子对齐”（原型，见 verl-omni#637），只开 `batch_invariant` 不保证归零，详见下方证据表。

### 4.2 源码里动了哪两处？

入口在 [transformer_impl.py · L159–167, L1367–1373](https://github.com/verl-project/verl/blob/2b4ed6826a39205838d0ca004bdd942334dbe4b6/verl/workers/engine/fsdp/transformer_impl.py#L159-L167) 与 [torch_functional.py · L74–109, L230–239](https://github.com/verl-project/verl/blob/2b4ed6826a39205838d0ca004bdd942334dbe4b6/verl/utils/torch_functional.py#L74-L109)：

```python
# 1. 训练引擎启动时：换掉“看批次条数变算法”的默认 GPU 计算核（transformer_impl.py:159-167 裁剪）
if self.engine_config.batch_invariant:
    enable_batch_invariance()                   # 装上与 vLLM 推理侧同款的批不变 matmul/softmax/mean 核
if self.engine_config.full_determinism:
    enable_full_determinism(seed=self.engine_config.seed)

# 2. 训练前向算概率时：改走与 vLLM 采样器一模一样的 fp32 公式（torch_functional.py:97-109, 230-239 裁剪）
def _sampler_chunk_logprobs(chunk_logits, chunk_labels, chunk_temperature):
    chunk_logits = chunk_logits.float()         # ① 先转 fp32（传入的是未除温度的原始词表分数 logits）
    if chunk_temperature is not None:
        chunk_temperature = torch.where(chunk_temperature < 1e-5, 1.0, chunk_temperature.float())
        chunk_logits = chunk_logits / chunk_temperature.unsqueeze(-1)
    chunk_logprobs = F.log_softmax(chunk_logits, dim=-1)   # ② 逐行算全词表 log_softmax（结果与本批有几行无关）
    return chunk_logprobs.gather(dim=-1, index=chunk_labels.unsqueeze(-1)).squeeze(-1)  # ③ 取出目标 token 的概率
```

推理侧同时设 `rollout.full_determinism: true`（开启 `VLLM_BATCH_INVARIANT=1`），训练侧设 `actor.fsdp_config.batch_invariant: true`，两边的计算核与概率公式就彻底对齐了。

> **与 `#9` 的阅读边界**：在 `#13（实验复现与 Trace）` 只需知道“开了这个开关能清掉拼批引起的浮点底噪，拿来做 0 误差对账”；至于日常关闭该开关时训推概率偏移怎么治理、不同算子公式为什么有数值差，归属后面的 [#9 训推分布对齐](../../../current-reading-list.md#reading-9)，此处无需深挖。

**证据表**（来源：本地 `verl@2b4ed682` 的 PR #8026 说明与测试文件；GPU 数字引自 PR 作者记录，本机未复跑）：

| 声称 | 证据 | 状态 |
| :--- | :--- | :--- |
| 开启后训练 logprob 与 vLLM rollout logprob 逐位相同 | 8192 个 token 中 mismatch 为 0（step 1 与权重更新同步后的 step 2）；关闭时 8192/8192，平均 \|Δ\| 6.0e-2。条件：2×H20、Qwen3-Omni-30B-A3B 截断 4 层、T=1，且**模型侧算子已对齐（原型）** | 引自 PR 说明 |
| 训练前向与 micro-batch 切分无关 | 1 卡 micro-batch 8 与 2 卡 micro-batch 4，**各自**对同一份 rollout logprob 都是 0 mismatch（比较对象是 rollout，不是 A 与 B 互比） | 引自 PR 说明 |
| 原生路径与采样器不逐位相等 | 4096×152064 bf16 logits：bf16 `log_softmax` 分支 4096/4096 token 不同，fp32 `gather − logsumexp` 分支 559/4096 | 引自 PR 说明 |
| 公式步骤（fp32、÷T、log_softmax）与参考实现一致 | `test_batch_invariant_log_probs_divide_fp32_logits_by_temperature` 用 `torch.equal` 对比（`tests/workers/test_engine_batch_invariant_on_cpu.py` L114–139） | 已读代码，未运行 |
| 反向传播不在声明内 | 梯度范数在第 4 位小数有差异，PR 明确 backward 非 bitwise 可复现 | 引自 PR 说明 |

> PR 提到的 `tests/utils/test_logprobs_from_logits_sampler_on_cpu.py` 在本机 checkout 中不存在，其比较方式未核对；vLLM 批不变核“具体如何固定求和顺序”也未读源码。

<details>
<summary>前提与裁剪说明（深挖底层保护或读完 #9 回查时再展开）</summary>

- **分块省显存（`L98–109`）**：全词表升 `fp32` 占显存大，`logprobs_from_logits(..., batch_invariant=True)` 按 `chunk_size=2048` 行切块并用 `torch.utils.checkpoint` 重算，既不改变逐行计算结果，又限制了 `fp32` 峰值显存。
- **环境与 autograd 保护（`engine/utils.py:67-104`）**：vLLM 的 `init_batch_invariance()` 会顺手改写 `os.environ` 中的 NCCL 配置并覆盖无反向求导（autograd）的 `torch.bmm`；`enable_batch_invariance()` 调用后立刻恢复原 `torch.bmm` 与训练侧环境变量，且不能与自带概率计算路径的融合加速核（`use_fused_kernels`）同时开启。
- **反向传播边界**：`batch_invariant` 保证的是**前向** `logprob` 逐位一致；反向传播的梯度规约仍存在第 4 位小数级浮点差异（见提交 `2b4ed682` 实测说明）。

</details>

### 4.3 两条复现路线的取舍（大白话对照）

| 对照维度 | **Miles / Slime（录盘双阀门）** | **verl `#8026`（批不变开关 `batch_invariant`）** |
| :--- | :--- | :--- |
| **存不存文件 / 比什么** | **存 `.pt` 文件**；比的是重跑抽出来的**词（token ID）**有几个一样（如 `[64,65,91,99]` vs `[64,65,91,92]`） | **不存文件**；词已经固定（如 token `64`），比的是推理大 batch 与训练小 batch（或换卡数后）算出的 **`logprob` 小数**是否一位不差 |
| **在哪一层动手** | 数据管线入口：把昨晚跑完的样本存盘，今天直接读盘跳过推理，或对完账后换回旧盘数据 | GPU 计算层：禁止 GPU 按当前批次条数换并行算法，并让训练与推理用同一套概率公式 |
| **什么时候用它** | 想快速切开“采样坏了还是下游训练/评分代码坏了”；或 Agent 调过外部沙箱工具、没法原样重跑在线环境 | 怀疑权重同步漏传、或换卡数/微批大小后前向结果不一致，想清掉浮点底噪抓真 bug（配合 `#9`） |
| **代价与日常状态** | 推理本身仍会微漂（靠换回旧盘数据盖住）；需占硬盘存三件套 | 固定算法比默认加速慢，因此**日常训练默认关闭**，只在排障对账或确定性回归测试时打开 |

**三条路线怎么归类**：Slime 是**运行时主动追踪**（给每个样本打 `sample.trace`）；Miles 是**事后录盘留证**（存下来再回放、对账）；verl 不属于“观察”，而是**从算子上消除需要观察的差异**。

---

**证据边界。** 本页 Miles 落盘与双阀门源码核对自固定提交 `cf91d625b3074f480b31ddcfd6604298407899f3`，Slime 同源接口核对自 `18868a79b0b083a093798a94ed0f8cb4f71b9c14`，verl 批不变算子核对自本地 commit `2b4ed6826a39205838d0ca004bdd942334dbe4b6`（`#8026`）的静态代码与提交测试说明；§2–§3 中的 `#12` token 数组（`[10, 20, 64, 65, 91, 92]` / `99`）为对齐口算比对构造的教学数据；本机未在 GPU 上实际运行 `torch.save` 大批量落盘或 `VLLM_BATCH_INVARIANT=1` 压测。
