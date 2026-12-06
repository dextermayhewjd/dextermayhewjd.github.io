# D03-6 · #20 Score Centering + Bounded Sampling-Support Replay

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-score_centering_and_sampling_replay) · [阅读清单 #20](../current-reading-list.md#reading-20)

## 1. 最基本原理（白板层）

推理引擎开启 `top-k` 或 `top-p` 采样时，实际只在**被截断留下的有限候选子集**里重新归一化概率来抽词；而训练端如果直接拿全词表算 softmax 概率，两者连归一化分母都不是同一个集合，数学上天然存在采样偏差。**Bounded Sampling-Support Replay** 记下当时允许采样的候选边界/支撑集并在训练端按同集合重算概率；**Score Centering** 则在计算策略梯度前对同一组得分做去中心化，稳住优势尺度和梯度方差。

## 2. 一张最小白板图

```text
推理采样（top-p=0.95）：全词表 logits ──► 仅保留前 M 个合法候选（截断尾部）──► 子集内归一化得 π_infer
训练前向重算：
  ├─ 不重放支撑集：全词表 softmax ──► 分母多出一大截尾部概率，与 π_infer 天然错位
  └─ 支撑集重放：  复用推理记录的截断候选集 ──► 在同一候选集合重算 π_train（+ Score Centering 稳梯度）
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **每步截断支撑集的存储与紧凑回传**：长轨迹里每个位置都要把 top-k/top-p 候选支撑集或边界存下来并穿过缓冲队列送到训练 rank，如何在精确保真和网络/内存膨胀间找最小编码格式是工程难点。
2. **与融合 Logprob Kernel 的算子协同**：标准融合交叉熵默认在全词表做 Online Softmax；接入支撑集重算与分数中心化必须改写分块掩码与归一化路径，否则退回全词表 logits 又会显存溢出。
3. **Score Centering 在分段与变长组内的归一化边界**：在全异步与多段轨迹混合的组（Group）内，得分中心化的基准集、边界掩码与极端奖励（全 0 / 全 1 组）的处理直接影响训练稳定性。

## 4. 已知锚点与证据边界

- **本地检索底稿**：[无标签聚类发现主稿 §一](../snapshots/2026-12-04/searches/2026-12-04-unlabeled-cluster-discovery.md)
- **代表框架与 PR 线索**：`nemo-rl` [#4818](https://github.com/NVIDIA-NeMo/RL/pull/4818) · `slime` [#2405](https://github.com/THUDM/slime/pull/2405) / [#2457](https://github.com/THUDM/slime/pull/2457) · `relax` [#440](https://github.com/redai-studio/Relax/pull/440) · `miles` [#3354](https://github.com/radixark/miles/pull/3354) · `skyrl` [#2237](https://github.com/skyrl-project/SkyRL/pull/2237)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
