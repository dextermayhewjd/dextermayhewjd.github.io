# ROLL · 当前核对到的 SGLang 权重更新接口

[专题导航](../README.md) · [机制正文](../delta-weight-sync-mechanism.md) · 核查范围 `v0.4.0` · [581046abce14](https://github.com/alibaba/ROLL/tree/581046abce143e643221f8e292895c46a3b20112)

SGLang strategy 可将更新转发给模型或 tokenizer_manager，另有 HTTP 客户端向推理服务发送更新请求。在所查固定版本的框架权重更新路径中，未定位到变化检测、差分 payload 和应用补丁的完整调用链。现有接口只能作为继续核查的起点。

| 交接位置 | 固定版本源码 |
| --- | --- |
| 分布式更新入口 | [roll/distributed/strategy/sglang_strategy.py:334](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/strategy/sglang_strategy.py#L334) |
| tensor 更新入口 | [roll/distributed/strategy/sglang_strategy.py:345](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/strategy/sglang_strategy.py#L345) |
| 本地 engine 接口 | [roll/distributed/strategy/sglang_strategy.py:400](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/strategy/sglang_strategy.py#L400) |
| HTTP 接口 | [roll/distributed/strategy/sglang_strategy.py:495](https://github.com/alibaba/ROLL/blob/581046abce143e643221f8e292895c46a3b20112/roll/distributed/strategy/sglang_strategy.py#L495) |

## 2026-12-04 调研记录

开源侧暂无实现。
