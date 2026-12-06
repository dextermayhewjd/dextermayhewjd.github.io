# D03-2 · #16 On-Policy Distillation（OPD）

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-on_policy_distillation_opd) · [阅读清单 #16](../current-reading-list.md#reading-16)

## 1. 最基本原理（白板层）

长程 Agent 任务跑几十步最后只给一个 `0` 或 `1` 的稀疏终局奖励，学生模型很难知道自己错在哪一步；而传统离线蒸馏（用教师生成的静态数据做 SFT）又会出现学生自己跑偏时学不到的分布漂移。**On-Policy Distillation（OPD）**让学生用自己当前策略真实采出多轮轨迹，然后请更强的教师模型在旁边看着这同一条学生轨迹**逐 token 给出概率/KL 监督**——相当于在学生真实踩坑的路径上做逐字批改。

## 2. 一张最小白板图

```text
学生策略（实时 On-Policy 采样） ──► 产出一整条轨迹 [ P, t1, t2, ..., tn ]
                                          │
                                          ▼ 送给旁路强教师做一次前向打分
教师模型对同位置打分 logprob ──► [ _,  p_T(t1), p_T(t2), ..., p_T(tn) ]
                                          │
                                          ▼ 逐位置与学生对齐，回传密集 KL 梯度
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **异构拓扑与教师打分吞吐瓶颈**：教师往往比学生更大（且可能多教师并发），学生早已采完轨迹，训练侧却卡在等教师前向打分；需独立调度教师池并把采样与打分异步重叠。
2. **逐位置概率对齐与近似开销**：全词表逐 token 回传完整 `V` 维分布流量太大，工业界常改用仅对齐采样 token 或 top-k 尾部概率近似（如 `top-k KL`），同时严防序列打包与 `loss_mask` 对偏 1 位。
3. **跨词表 / Hidden-State 蒸馏扩展**：一旦教师和学生根本不是同一套词表（Cross-Tokenizer）或想直接对齐隐藏层表征，连 token 位置都无法直接 1 对 1 对齐，工程复杂度陡增。

## 4. 已知锚点与证据边界

- **本地地图与底稿**：[八大暗礁地图](../mechanisms/README.md) · [跨仓集体核心机制盘点](../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)
- **代表框架与 PR 线索**：`nemo-rl` [#1006](https://github.com/NVIDIA-NeMo/RL/pull/1006) · `skyrl` [#585](https://github.com/skyrl-project/SkyRL/pull/585) · `slime` [#673](https://github.com/THUDM/slime/pull/673) · `verl` [#3975](https://github.com/verl-project/verl/pull/3975) / [#5041](https://github.com/verl-project/verl/pull/5041) / [#6051](https://github.com/verl-project/verl/pull/6051) / [#7855](https://github.com/verl-project/verl/pull/7855) · `prime-rl` [#1458](https://github.com/PrimeIntellect-ai/prime-rl/pull/1458) · `areal` [#964](https://github.com/areal-project/AReaL/pull/964) · `miles` [#993](https://github.com/radixark/miles/pull/993) · `relax` [#746](https://github.com/redai-studio/Relax/pull/746)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
