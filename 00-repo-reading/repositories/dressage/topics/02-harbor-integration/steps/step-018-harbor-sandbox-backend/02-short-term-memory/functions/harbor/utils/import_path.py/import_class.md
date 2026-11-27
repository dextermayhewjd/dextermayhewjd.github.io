# import_class · 从配置字符串取得类对象

源码定位：Harbor v0.25.0，`src/harbor/utils/import_path.py:30`。首次接触与最近认识更新：Step 018。调用者是 `EnvironmentFactory.create_environment_from_import_path`。

## LLM 整理：使用场合、具体内容与心智模型

1. **使用场合**：Trial 配置给出外部后端的导入路径，工厂需要找到可以调用的类。
2. **具体内容**：`import_symbol` 按模块名和属性名取出一个对象；`import_class` 检查它是类，原样交回工厂。
3. **心智模型**

   > 字符串 → 模块名与属性名 → 模块中该属性指向的对象 → 通过类型检查的类对象。

4. **调用代码**（真实调用，旁注给出本场景的示例输入）

   ```python
   # import_path = "k8s_agent_sandbox_harbor:AgentSandboxEnvironment"
   environment_class = import_class(import_path, label="environment")
   ```

## 本场景的输入与输出

**① 进入 import_symbol。** 用同一个示例值沿正常路径看三行源码：

```python
# 输入：import_path = "k8s_agent_sandbox_harbor:AgentSandboxEnvironment"
module_path, symbol_name = import_path.split(":", 1)
# module_path = "k8s_agent_sandbox_harbor"
# symbol_name = "AgentSandboxEnvironment"

module = importlib.import_module(module_path)  # 得到可访问其属性的模块对象
return getattr(module, symbol_name)            # 相当于取 module.AgentSandboxEnvironment
```

**② 返回 import_class。** 下方是当前路径的源码节选。本例中 `symbol_name` 是字符串，`symbol` 是用这个名字查到的类对象。

```python
symbol = import_symbol(import_path)   # 接住上面 getattr 的返回值
if not isinstance(symbol, type):
    raise TypeError(f"Imported {label} '{import_path}' must be a class")
# 工厂未传 base，本例跳过可选的子类检查
return symbol                         # 输出：AgentSandboxEnvironment 这个类
```

[返回工厂卡 ②.2](../../environments/factory.py/EnvironmentFactory.create_environment_from_config.md#construct-env-instance)。工厂在下一行调用 `environment_class(...)`，才构造本次 Trial 的实例。

**可运行的小样例**：用 Python 自带的 Counter 调用同一份 Harbor 函数。本地已验证下面两步的结果。

```python
from collections import Counter
from harbor.utils.import_path import import_class

cls = import_class("collections:Counter")
print(cls is Counter)  # True：拿到的正是模块里已有的类
print(cls("aba"))      # Counter({'a': 2, 'b': 1})：到这一行才创建实例
```

## 我的直接表述（原话）

> 主要是这个 import class我其实是真的没理解

> 通过一开始输入的这个import path  
> 直接分开path和symbol name  
> 然后导入对应的模块  
> 拿到模块对应的synbol name

## 尚不清楚

本次已验证字符串查找类的机制；项目运行环境里能否导入指定的 Agent Sandbox 后端，仍待接入时验证。

<details>
<summary>来源与验证范围</summary>

[Harbor v0.25.0 的 import_symbol 与 import_class](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/utils/import_path.py#L9-L43)。本地用 runpy 加载这份源码，调用 import_class 并核对 Counter 的类身份和实例结果。Agent Sandbox 的代码旁注是根据同一机制推导的成功路径。

</details>
