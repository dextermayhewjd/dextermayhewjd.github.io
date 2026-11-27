---
title: "协议与惰性属性 · Protocol & cached_property"
description: "用 Protocol 在不强迫继承的前提下约束接口，用 cached_property 零样板缓存首次计算结果。"
weight: 30
hideMeta: true
ShowToc: true
pythonVersion: "3.12"
---

[总览](../../) / [Python 工程高频补充](../)

## 1. 与已学内容的连接与问题

> **与已学内容的连接**
>
> **复用的旧知识：** 在[桥接](../../structural/bridge/)里我们用 `Protocol` 定义渲染后端需要具备的方法；在[代理](../../structural/proxy/)里我们手动维护了 `_target: T | None = None`，把昂贵对象的创建推迟到第一次访问属性时。
>
> **本页新增的问题：** 如果每个需要惰性计算的属性都自己手写 `_foo = None` 加 `@property` 判空，样板代码会迅速膨胀；怎样既用 `Protocol` 在不强迫第三方继承基类的前提下约束依赖接口，又用标准库一行装饰器实现“首次访问计算、后续直接复用”？

**运行前先观察：** `PromptSample(...)` 创建完成并打印 `"created sample"` 时，`computing token_count...` 打印了吗？第二次读取 `sample.token_count` 还会重新进入方法体吗？

## 2. Python 3.12 完整示例

复制下面代码保存为 `.py` 文件，使用 Python 3.12 运行。示例只使用标准库。[下载完整示例](example.py)。

```python
"""
Protocol & cached_property - Python 3.12+ Example: Structural Typing & Lazy Caching
"""
from dataclasses import dataclass
from functools import cached_property
from typing import Protocol


class Tokenizer(Protocol):
    # 只约定需要的方法签名，不强迫实现类继承基类。
    def count_tokens(self, text: str) -> int: ...


class WhitespaceTokenizer:
    def count_tokens(self, text: str) -> int:
        return len(text.split())


@dataclass
class PromptSample:
    text: str
    tokenizer: Tokenizer

    @cached_property
    def token_count(self) -> int:
        # 仅首次读取 token_count 时计算一次，结果随后写入实例 __dict__。
        print("computing token_count...")
        return self.tokenizer.count_tokens(self.text)


if __name__ == "__main__":
    sample = PromptSample("hello modern python world", WhitespaceTokenizer())
    print("created sample")
    print(f"first read: {sample.token_count}")
    print(f"second read: {sample.token_count}")
    print(f"cached in __dict__: {'token_count' in sample.__dict__}")
```

运行输出：

```text
created sample
computing token_count...
first read: 4
second read: 4
cached in __dict__: True
```

## 3. 沿执行过程看清变化

1. **构造实例时（尚未触发计算）**
   1. `WhitespaceTokenizer` 没有继承 `Tokenizer`，但因为它定义了签名兼容的 `count_tokens(self, text: str) -> int`，在结构类型上满足 `Tokenizer` 协议。
   2. `PromptSample(...)` 只保存了 `text` 与 `tokenizer` 引用，此时 `sample.__dict__` 里还没有 `"token_count"` 键，也没有执行分词计数。
2. **首次读取 `sample.token_count`（写入实例字典）**
   1. Python 在 `sample.__dict__` 里找不到 `"token_count"`，于是触发类上的非数据描述符 `cached_property.__get__`。
   2. 方法体执行，打印 `computing token_count...`，算出整数 `4`，**并把 `4` 直接存进 `sample.__dict__["token_count"]`**，然后返回 `4`。
3. **再次读取 `sample.token_count`（跳过方法体）**
   1. 因为 `cached_property` 是非数据描述符（只定义了 `__get__` 没有 `__set__`），在 Python 属性查找顺序中，实例 `__dict__` 中的同名键优先级高于非数据描述符。
   2. 第二次读取直接从 `sample.__dict__["token_count"]` 取出 `4`，不再进入 `token_count` 方法。

## 4. 带走的原子结论与使用边界

1. **`Protocol` 做静态结构约束，不改变运行时继承树**：实现方只需具备同名兼容方法即可接入，适合包裹外部 SDK 或轻量化解耦测试替身。
2. **`cached_property` 依赖实例 `__dict__`**：把 `@dataclass(slots=True)`（未保留 `__dict__`）和 `@cached_property` 一起用时，**首次读取该属性**会直接抛出 `TypeError: No '__dict__' attribute on ...`。
3. **结果一旦缓存不会自动失效**：若后续修改了 `sample.text = "new"`，直接再读 `sample.token_count` 仍会返回旧值 `4`，必须先 `del sample.token_count` 清掉缓存键；另外在 Python 3.12+ 中，标准库 `cached_property` 不再自带线程锁，多线程并发首读可能计算多次。

**自查问题：**
- 执行 `del sample.token_count` 后再次读取 `sample.token_count`，`computing token_count...` 会再次打印吗？
- 如果把 `PromptSample` 改成 `@dataclass(frozen=True)`（有 `__dict__` 但禁止普通 `sample.x = ...` 赋值），首次读取 `sample.token_count` 能成功吗？（提示：`cached_property` 直接写入 `sample.__dict__`，不经过 `__setattr__`）

## 5. 按需阅读：变体与本地框架位置

<details id="protocol-vs-abc">
<summary>对照：什么时候用 Protocol，什么时候用 ABC？</summary>

| 维度 | `typing.Protocol` | `abc.ABC` |
| --- | --- | --- |
| 耦合方式 | 结构子类型，不用继承即可兼容（甚至兼容第三方库对象） | 名义子类型，子类必须显式继承 |
| 共享代码 | 主要声明接口契约 | 适合把公共模板步骤和默认状态放进基类 |
| 运行时检查 | 默认只在静态检查期生效；`@runtime_checkable` 也只检查方法名存在与否 | 实例化缺失 `@abstractmethod` 的子类时立即在运行期报错 |

</details>

<details id="protocol-framework-refs">
<summary>本地框架位置：Harbor 里的 Protocol 与 cached_property</summary>

- `harbor/environments/sbx/local.py` 用 `CommandRunner(Protocol)` 抽象命令执行器，使业务编排逻辑与具体 `SbxCli` 可执行实现解耦。
- `harbor/environments/compose_service_ops.py` 定义 `ComposeServiceTransport(Protocol)`，统一多容器编排辅助层所需的 `service_exec`、`service_download_file` 等操作。
- `harbor/environments/base.py` 用 `@cached_property` 修饰 `environment_id`，只在真正需要内容哈希标识时计算一次并缓存。

</details>
