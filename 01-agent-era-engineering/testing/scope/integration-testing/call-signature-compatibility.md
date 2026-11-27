---
name: call-signature-compatibility
description: 依赖升级时，在合并前检查原有调用方式与候选版本是否兼容。
---

# 调用签名不兼容

**判断**　升级后，接收方还能接住调用方实际传来的参数吗？

**提前检查**　在升级 PR 的 CI 中，用实际调用方式匹配候选版本的签名。`bind()` 只匹配参数，不执行业务代码。

```python
from inspect import signature

def send_v1(text, timeout=3): ...
def send_v2(text, timeout): ...

signature(send_v1).bind("hello")  # 通过
signature(send_v2).bind("hello")  # TypeError: missing a required argument: 'timeout'
```

**C01 漏测了什么？**　旧测试只调 `preflight()`。Harbor 0.26 实际调 `preflight(kwargs=...)`，旧 Dressage 接不住这个关键字。

这项修复如何用四组输入验证，见通用测试写法[参数化](../../method/parameterization.md)。

延伸阅读见 [Python · Signature.bind](https://docs.python.org/3/library/inspect.html#inspect.Signature.bind) 和 [《Software Engineering at Google》第 12 章 · Test via Public APIs](https://abseil.io/resources/swe-book/html/ch12.html)。
