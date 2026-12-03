# 后训练框架的轨迹管理 · 从模型请求到训练样本

第一轮生成工具调用 `call`，工具返回 `4`，第二轮生成 `done`。沿同一次尝试读三组图：**请求与回包 → 前缀与压缩 → 轨迹与 Sample**。对照的是 Slime Coding Agent 和 Dressage 原生 rollout 的 TITO 路径。[Slime 源码][slime-tree] · [Dressage 源码][dressage-tree]

## 1. 从 Harness 发出请求，到模型回复回到 Harness

两轮都走下面的路径。第一轮的 `assistant reply` 是 `call`，第二轮是 `done`。从上往下看，留意模型结果回到中间层之后的**最后两个动作**。

<div class="trajectory-diagrams">
<img src="diagrams/slime-request.svg" alt="Slime 单轮时序。Harness 发给 Adapter，Adapter 请求 SGLang。拿到生成结果后先写出 Harness 回复，再调用 record_turn 写入会话消息树。">
<img src="diagrams/dressage-request.svg" alt="Dressage 单轮时序。Harness 发给 Proxy，Proxy 请求 SGLang。拿到生成结果后先调用 record_step 写入会话，再把模型回复交给 Harness。">
</div>

推理前，Adapter 组装输入，Proxy 选择历史路径，两者都向 SGLang 发 `/generate`。推理后，才能把本轮输入和实际生成的 token、采样 logprob 一起登记。Slime 写回复时检测到断连会跳过登记。Dressage 图取普通 JSON 回复路径。[Slime 的写回复与登记][slime-wire] · [Dressage 发起生成][dressage-send] · [Dressage 的登记与回包][dressage-wire]

<a id="two-turn-sample"></a>
<a id="context-compaction"></a>

## 2. 第二次请求来了，第一轮留下的前缀还能用吗？

保持同一个会话 ID、同一套工具。用 `P` 表示第一轮提示。左图保留旧历史，右图只改一个条件：Harness 已把那段历史换成一条摘要。**看第二轮发给 SGLang 的输入**，再顺着它看样本的边界。

<div class="trajectory-diagrams">
<img src="diagrams/prefix-continued.svg" alt="正常续接。第一轮留下 P 和 call，第二轮输入为 P、call、工具结果 4。Slime 的消息树续接，Dressage 沿原 lineage 续接。两轮合成一份 Sample。">
<img src="diagrams/prefix-compacted.svg" alt="整段历史被摘要替换，找不到完整的旧前缀。Slime 挂出新路径，Dressage 创建新 lineage。分别得到 P 到 call、摘要到 done 两份 Sample。">
</div>

- **Slime** 在发送前检查消息、工具和拼接边界，能确认就复用原始采样 token。导出时再沿消息树逐叶核对实际 token。[发送前的前缀复用][slime-prefix] · [导出时的前缀判断][slime-builder]
- **Dressage** 在发送前寻找可续接的历史步骤。命中分支末端就追加，本例摘要找不到旧步骤，就另起一条 lineage（历史分支）。[Proxy 选分支][dressage-route] · [本轮输入 token][dressage-prompt]

右图是**旧前缀整体被替换**的例子。摘要在这次请求里是输入上下文，`done` 才是这轮采样的动作。Slime 原仓测试真的把第二次请求换成摘要，检查 rollout 从一份 Sample 变成两份。Dressage 的对应测试用新提示 `fresh` 替换旧历史，检查收尾产生两段，第二段从 `fresh` 开始。[Slime 两种输入][slime-compaction] · [返回样本数][slime-cpu] · [Dressage 前缀替换测试][dressage-replace]

<a id="trajectory-export"></a>

## 3. 会话结束后，轨迹归谁管，Sample 又返回给谁？

图中第一行由 rollout 发起。Slime 传入评测得到的 reward。Dressage 先要求 Proxy 发布完整的轨迹段，再读取这些段。

<div class="trajectory-diagrams">
<img src="diagrams/slime-export.svg" alt="Slime rollout 调用 finish_session。TrajectoryManager 将会话树按叶和 token 前缀导出，给每份 Sample 写入 reward，样本列表返回 rollout。">
<img src="diagrams/dressage-export.svg" alt="Dressage rollout 调用 finalize_session。Proxy 按分支和边界组段，TrajectoryStore.write_many 发布。rollout 经 Proxy 取走段，按段转换为 Sample，返回样本列表。">
</div>

**Store 里此刻有什么？**

- **Slime** 的 `adapter.store[sid]` 放采样配置、上下文预算和前缀缓存。逐轮轨迹在 `TrajectoryManager` 的树里，导出后这棵树被消费。[会话收尾][slime-finish] · [Manager 导出][slime-manager]
- **Dressage** 的 `SessionManager` 持有逐请求的 `StepRecord`。到 finalize，`TrajectoryStore.write_many` 才收到带 token、logprob、mask 的完整段。rollout 用 `trajectory_id=session_id` 和 `instance_id` 取段，`drain=True` 在取出后清掉对应记录。[Proxy 发布段][dressage-publish] · [Store 读取与移除][dressage-pop] · [rollout 取回并转换][dressage-read]

**训练端最终看见什么？** 把图 2 左边的那一份 Slime Sample 展开。表里用原仓测试 tokenizer 的实际长度，`4` 一列含工具观察和模板标记。[两轮用例][clean-test] · [Sample 字段][slime-sample]

| 位置 | 初始提示 `P` | 模型 `call` | 工具 `4` | 模型 `done` |
|---|---:|---:|---:|---:|
| `tokens`（共 15 个） | 7 | 2 | 4 | 2 |
| `loss_mask`（响应区 8 个） | — | `1 1` | `0 0 0 0` | `1 1` |
| `rollout_log_probs` | — | `−0.5 × 2` | `0 × 4` | `−0.4 × 2` |

工具观察留在 `tokens` 中，模型生成的四个位置承担损失。Dressage 在 Store 中保存整段的 `full_loss_mask`，转 Sample 时保留完整 token，把 mask 和 logprob 切到响应区。**这一份结果回到 rollout，供训练端消费；Harness 在图 1 收到的是本轮模型回复。** [Dressage 的段转样本][dressage-mask] · [字段转换用例][dressage-expand-test]

<a id="shared-prefix"></a>

## 补图 · 一次尝试出现多条历史

<details>
<summary>共享一次 call，Slime 的两份 Sample 怎样避免重复训练？</summary>

```text
                  ┌─ 工具 x → a2    Sample A：call 的 mask = 1，a2 的 mask = 1
P → call ─────────┤
                  └─ 工具 y → a3    Sample B：call 的 mask = 0，a3 的 mask = 1
```

同一个生成节点被两条路径引用，两份都保留它的 token 和原采样概率，只有第一条导出路径给它算损失。[共享前缀用例][branch-test] · [跨叶去重][slime-dedup]

</details>

<a id="dressage-lineage"></a>

<details>
<summary>Dressage 怎样接回较早的步骤？分支和切段有什么区别？</summary>

```text
请求到达顺序   1   2   3   4   5
历史 A        1 ───── 3 ───── 5
历史 B            2
历史 C                    4
```

这五次生成在默认 lineage 视图中交出三段（3、1、1 步），在 timeline 视图中是五次独立生成。命中已有分支里的较早步骤时，可以从该步另起分支。同一分支里也能切段，例如 TITO 增量编码失败时，本轮回退到完整提示并标记段边界。Slime 在同一条消息路径内也检查 token 偏移，符合局部修正条件时重新对齐，否则开新 Sample。[Dressage 交错用例][dressage-test] · [同一分支的边界][dressage-drift] · [Slime 的对齐与开段][slime-builder]

</details>

<details>
<summary>压缩后导出两份 Sample，任务奖励怎样归回同一次尝试？</summary>

Slime 将这次评测的 reward 写到每份导出样本。Dressage 的段共享 `parent_traj_id`，用 `segment_index` 排序。常规奖励路径中，较早段的原始 reward 占位为 0，末段承接打分；后处理按父轨迹把处理后的训练信号分给各段。[Slime 的 reward 写入][slime-manager] · [Dressage 的索引与末段][dressage-samples] · [奖励后处理][dressage-anchor]

</details>

源码版本为 Slime `18868a79`、Dressage `3e3142fe`。文中的样本数和 mask 用例使用测试 tokenizer 和预设的模型结果。继续沿调用阅读，可回到 [Slime 的会话收尾](../../../repositories/slime/topics/01-coding-agent-rl/steps/step-004-trajectory-to-samples/README.md) 或 [Dressage 的轨迹段转 Sample](../../../repositories/dressage/topics/01-native-agent-rollout/steps/step-008-segments-to-samples/README.md)。

[slime-tree]: https://github.com/THUDM/slime/tree/18868a79b0b083a093798a94ed0f8cb4f71b9c14
[dressage-tree]: https://github.com/Accio-Lab/Dressage/tree/3e3142fe8ea07e4504c3b20a936a4c201a3de44c
[slime-finish]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L314-L345
[slime-manager]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L381-L442
[slime-builder]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L189-L250
[slime-sample]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L311-L345
[slime-dedup]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/trajectory.py#L554-L575
[clean-test]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_trajectory_manager_branching.py#L624-L641
[branch-test]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_trajectory_manager_branching.py#L811-L835
[dressage-publish]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L2795-L2885
[dressage-read]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L301-L333
[dressage-samples]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/multi_segment.py#L118-L188
[dressage-mask]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/artifacts/samples.py#L235-L338
[dressage-test]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/tests/test_proxy.py#L5455-L5510
[slime-wire]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L387-L473
[dressage-wire]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L2479-L2586
[dressage-send]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L2181-L2227
[slime-prefix]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/agent/adapters/common.py#L93-L136
[dressage-route]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L1000-L1084
[dressage-prompt]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L1665-L1732
[slime-compaction]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_agent_rollout_cpu.py#L113-L131
[slime-cpu]: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/tests/test_agent/test_agent_rollout_cpu.py#L231-L255
[dressage-replace]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/tests/test_proxy.py#L5407-L5452
[dressage-drift]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/server.py#L2080-L2107
[dressage-pop]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/proxy/trajectory_store.py#L353-L420
[dressage-anchor]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/training/reward_post_process.py#L79-L131
[dressage-expand-test]: https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/tests/test_multi_segment.py#L118-L175
