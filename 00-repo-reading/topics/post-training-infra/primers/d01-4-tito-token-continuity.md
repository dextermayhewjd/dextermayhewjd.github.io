# D01-4 · #3 TITO / Token 级连续轨迹

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-tito_token_continuity) · [阅读清单 #3](../current-reading-list.md#reading-3) · [L2 源码精读](../mechanisms/tito-token-continuity/README.md)

## 1. 最基本原理（白板层）

第 1 轮推理吐出的是一串整数 token ID（例如 `[64, 65]`）并绑定各自的采样 `logprob`；若按普通文本对话路由传给外部 CLI，第 2 轮再把文本重套模板 encode 回整数，哪怕文字一字未改（`[64, 65] → "ab" → [370]`）也会丢失 token 边界，直接导致旧 `logprob` 位置错位并打穿 Prefix Cache。**TITO** 在第 2 轮送进推理前直接复用第 1 轮真实采样 IDs，只新编后面追加的工具后缀。

## 2. 一张最小白板图

```text
round 1 sampled:   [64, 65]  ── decode ──► "ab"   （2 步采样，记了 2 个 logprob）
naive re-encode:   "ab"      ── encode ──► [370]  （塌成 1 个 token，两头不对齐）
TITO continuity:   round 2 送推理前直接拼接 [ P, 64, 65, E | encode(工具输出 "4") ]
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **外部黑盒 Agent 打破“纯追加”假设**：Claude Code 等 CLI 可能做全量 Compact（替换成摘要）、删改旧消息/换 `tools` 定义，或同一段可见回复曾对应两条不同 `<think>` token 历史（歧义），必须四道严进安检才敢拼。
2. **模板跨轮改写与后缀切法取舍**：某些 chat template 新加消息会回头改写旧助手渲染；具体切后缀又有“全量重编码后按特殊标记切口（Slime）”与“模板文本做差只编新增串并隔离 BPE（Dressage）”两条路线。
3. **推理回退与训练样本切段分层**：输入安检不通过回退为全量重编码时，推理侧安全放行，收尾导出端必须独立二次校验或显式打分段边界、避免把失配前缀硬拼进同一条 `loss_mask` 序列。

## 4. 已知锚点与证据边界

- **已有 L2 专题**：[TITO Token 级连续轨迹 L2 专题](../mechanisms/tito-token-continuity/README.md) · [八大暗礁地图](../mechanisms/README.md)
- **代表框架与 PR 线索**：`slime` [#133](https://github.com/THUDM/slime/pull/133) · `skyrl` [#152](https://github.com/skyrl-project/SkyRL/pull/152) · `verl` [#2759](https://github.com/verl-project/verl/pull/2759) / [#6779](https://github.com/verl-project/verl/pull/6779) / [#6804](https://github.com/verl-project/verl/pull/6804) / [#8463](https://github.com/verl-project/verl/pull/8463) · `miles` [#502](https://github.com/radixark/miles/pull/502) · `prime-rl` [#1847](https://github.com/PrimeIntellect-ai/prime-rl/pull/1847)

> **证据边界**：本卡为 L1 白板原理，固定提交源码核对见上方 L2 专题，本卡不计为个人已掌握。
