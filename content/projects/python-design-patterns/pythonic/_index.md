---
title: "Python 工程高频补充"
description: "GoF 之外，现代 Python 框架最常用的扩展发现、资源收尾与边界隔离模式。"
weight: 40
hideMeta: true
---

[返回 Python 设计模式总览](../)

经典 22 种 GoF 模式主要回答“类与对象如何组合”；但在真实 Python 工程（如评测框架、Agent 运行时与服务接口层）中，扩展发现、动态资源清理、结构协议和边界测试往往直接决定可维护性。这里补充 4 个最高频的 Python 工程模式，均使用 Python 3.12 标准库实现并可直接运行。

| 模式 | 解决的问题 |
| --- | --- |
| [注册表 · Registry](registry/) | 用装饰器登记实现、按名称查找调用，新增扩展时不必回头修改中心分支。 |
| [上下文与动态资源栈 · Context Manager & ExitStack](exit-stack/) | 把准备与清理绑定到作用域；资源数量在运行期决定时，用 ExitStack 按逆序安全收尾。 |
| [协议与惰性属性 · Protocol & cached_property](protocol-cached-property/) | 用 Protocol 在不强迫继承的前提下约束接口，用 cached_property 零样板缓存首次计算结果。 |
| [边界隔离与重试 · Fake Adapter & Retry](fake-adapter-retry/) | 用内存 Fake 实现隔离慢速不稳定的外部服务，并只对瞬时错误执行有界重试。 |
