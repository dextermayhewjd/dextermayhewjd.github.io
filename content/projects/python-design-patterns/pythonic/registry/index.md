---
title: "注册表 · Registry"
description: "用装饰器登记实现、按名称查找调用，新增扩展时不必回头修改中心分支。"
weight: 10
hideMeta: true
ShowToc: true
pythonVersion: "3.12"
---

[总览](../../) / [Python 工程高频补充](../)

## 1. 与已学内容的连接与问题

> **与已学内容的连接**
>
> **复用的旧知识：** 在[工厂方法](../../creational/factory-method/)里，我们已经把“按需要挑选创建函数”集中到一个入口；在[装饰器](../../structural/decorator/)里，看到了 `@` 语法会在函数定义后立即把函数对象交给上层函数。
>
> **本页新增的问题：** 固定用 `if/elif` 分支虽然也能按名字选出不同规则，但每增加一条奖励规则或环境后端，调用方都得回头修改中心分发函数。怎样让新函数在定义时自己“报到”进字典，同时不改变原函数本身的身份和直接调用方式？

**运行前先观察：** `@register("exact")` 是在 `score_answer` 被调用时执行，还是在模块加载、定义 `exact_match` 的那一刻就执行？`REGISTRY["exact"]` 和 `exact_match` 是同一个函数对象吗？

## 2. Python 3.12 完整示例

复制下面代码保存为 `.py` 文件，使用 Python 3.12 运行。示例只使用标准库。[下载完整示例](example.py)。

```python
"""
Registry - Python 3.12+ Example: Decorator Registration & Lookup
"""
from collections.abc import Callable

type RewardFn = Callable[[str], float]

REGISTRY: dict[str, RewardFn] = {}


def register(name: str) -> Callable[[RewardFn], RewardFn]:
    def decorator(func: RewardFn) -> RewardFn:
        # 定义阶段若遇到同名扩展，立即报错防止静默覆盖。
        if name in REGISTRY:
            raise ValueError(f"Duplicate registry key: {name}")
        # 只登记函数对象，不包裹 wrapper，原函数本身仍可直接调用。
        REGISTRY[name] = func
        return func

    return decorator


@register("exact")
def exact_match(answer: str) -> float:
    return 1.0 if answer.strip() == "42" else 0.0


@register("non_empty")
def non_empty_score(answer: str) -> float:
    return 0.5 if answer.strip() else 0.0


def score_answer(kind: str, answer: str) -> float:
    # 分发入口只查字典，新增奖励规则时不必修改这个函数。
    scorer = REGISTRY[kind]
    return scorer(answer)


if __name__ == "__main__":
    print(f"Registered: {sorted(REGISTRY)}")
    print(f"exact -> {score_answer('exact', '42')}")
    print(f"non_empty -> {score_answer('non_empty', 'draft')}")
    print(f"same func: {REGISTRY['exact'] is exact_match}, direct={exact_match('42')}")
```

运行输出：

```text
Registered: ['exact', 'non_empty']
exact -> 1.0
non_empty -> 0.5
same func: True, direct=1.0
```

## 3. 沿执行过程看清变化

1. **模块加载（定义时）**
   1. `REGISTRY` 初始化为空字典。
   2. Python 解释器执行到 `@register("exact")` 与 `def exact_match(...)` 时，先调用 `register("exact")` 返回 `decorator`，再把刚创建好的函数对象 `exact_match` 传给 `decorator`。
   3. `decorator` 检查 `"exact"` 是否冲突，把函数引用存入 `REGISTRY["exact"]`，最后**原封不动返回 `func`**，因此模块名 `exact_match` 仍指向原函数本身。
   4. `non_empty_score` 同理；在进入 `if __name__ == "__main__":` 之前，`REGISTRY` 已经拥有两个条目。
2. **按名称分发（调用时）**
   1. `score_answer("exact", "42")` 通过字符串键在 `REGISTRY` 中 O(1) 取出对应函数对象 `scorer`，再执行 `scorer("42")`。
   2. 以后在另一个子模块新增 `@register("regex")` 时，只要该子模块被导入，`score_answer` 一行代码都不用改。
3. **直接调用原函数（测试时）**
   1. 由于 `decorator` 没有用内层 `wrapper` 替换 `func`，单元测试仍可以直接调用 `exact_match("42")` 而不经过注册表，也不会产生额外的栈帧或签名遮蔽。

## 4. 带走的原子结论与使用边界

1. **只登记不包装的装饰器**：注册装饰器返回原函数 `func`，既完成了 `name -> func` 登记，又保留了 `REGISTRY[name] is func`。
2. **登记发生在导入/定义时，不在调用时**：若扩展函数放在单独的插件文件里，但程序从未 `import` 那个文件，它的 `@register(...)` 就永远不会执行，字典里也就找不到它。
3. **查重防踩坑**：注册表是进程内共享的全局可变字典；显式检查 `if name in REGISTRY` 可以避免重名扩展静默覆盖旧实现。

**自查问题：**
- 如果把新写的 `@register("len_ok")` 放在 `plugins/extra.py`，但主程序里忘记 `import plugins.extra`，运行 `score_answer("len_ok", "hi")` 会发生什么？
- 只有两三个固定分支且永远在同一个文件里维护时，直接写 `if/elif` 和建一个全局 `REGISTRY` 哪一个更直观？

## 5. 按需阅读：变体与本地框架位置

<details id="registry-init-subclass">
<summary>变体：需要登记“类”而不是函数时，可以用 __init_subclass__</summary>

当每个扩展需要保存配置或生命周期方法（例如不同沙箱后端类），可以把登记逻辑写进基类的 `__init_subclass__`，省去每个子类手写装饰器：

```python
class Backend:
    registry: dict[str, type["Backend"]] = {}

    def __init_subclass__(cls, *, kind: str, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        Backend.registry[kind] = cls


class LocalBackend(Backend, kind="local"):
    pass
```

只要模块被导入、类定义语句执行结束，`Backend.registry["local"]` 就会自动指向 `LocalBackend`。

</details>

<details id="registry-framework-refs">
<summary>本地框架位置：Harbor 里的类钩子与插件入口发现</summary>

- **类定义时钩子**：`harbor/environments/base.py` 中的 `BaseEnvironment.__init_subclass__` 在子类定义期完成能力声明检查，避免把校验拖到运行时。
- **跨包发现而不依赖手动 import**：如果插件分布在第三方包里，直接导入所有文件会很难维护。`harbor/cli/plugin_registry.py` 通过标准库 `importlib.metadata.entry_points(group="harbor.plugins")` 先列出已安装包暴露的 `name -> module:Class` 字符串，再按需动态解析导入。

</details>
