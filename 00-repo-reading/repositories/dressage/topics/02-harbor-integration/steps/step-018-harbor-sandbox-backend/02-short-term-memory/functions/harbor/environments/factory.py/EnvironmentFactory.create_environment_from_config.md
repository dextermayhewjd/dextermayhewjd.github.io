# EnvironmentFactory.create_environment_from_config · Trial 怎样选出沙箱后端？

**当前观察点**：从第 407 行开始。假设同一道题改用 Agent Sandbox，找出哪份配置改变了后端，以及调用方接住了什么。

源码定位：Harbor v0.25.0，`src/harbor/environments/factory.py:363`。Step 013 在调用处接触；Step 018 首次专读选类分支。本轮已提出按配置构造指定环境的理解，并追问三个输入如何分工。

## 三个输入怎么分工

| 工厂收到什么 | 它回答什么问题 | 以 Agent Sandbox 为例 |
|---|---|---|
| `config` | 这次 Trial 选哪个后端？ | 把 `import_path` 指向 Agent Sandbox 后端类。工厂看这一项决定实例化谁。 |
| `environment_dir` | 题目的环境材料放在哪里？ | 一个目录路径，里面可能有题目提供的 Dockerfile 等文件。 |
| `task_env_config` | 这道题声明了哪些环境要求？ | 例如需要多少 CPU、多少内存。这是配置数据。 |

**输出**：成功时返回一个具体后端的 Python 实例，Trial 把它存到 `self.agent_environment`。本函数随后结束；启动环境发生在稍后的 `start()` 调用。

其余输入随构造调用传下去：`environment_name`、`session_id`、`trial_paths` 标明环境和运行上下文，`logger` 与额外关键字参数提供日志和后端选项。

## LLM 整理

1. **使用场合**：Trial 初始化 Agent 环境，手里已有运行配置和题目环境材料。
2. **具体内容**：工厂整理构造参数，按配置选择外部类或内置类型，返回具体后端实例。
3. **心智模型**

   > 先整理构造参数，再按配置选择环境类。两条成功路径都把实例交回 Trial。
   >
   > ```text
   > create_environment_from_config
   >   ↓ 整理构造参数（CPU、内存策略在这里分别判断）
   >   ├─ 有 import_path → 检查有效的 stream 值
   >   │   ├─ False → 加载外部类 → 构造并返回实例  ← 当前路径
   >   │   └─ True  → 抛出 ValueError
   >   ├─ 无 import_path，有 type → 构造并返回内置后端实例
   >   └─ 两者都没有 → 抛出 ValueError
   >
   > 成功返回 → Trial 保存到 self.agent_environment
   > ```

4. **调用代码**（节选）

```python
self.agent_environment = EnvironmentFactory.create_environment_from_config(
    config=self.config.environment,                   # Trial 选择哪种后端
    environment_dir=self.task.paths.environment_dir,  # 题目提供的环境材料
    task_env_config=self.task.config.environment,     # 题目声明的环境要求
    # 其余构造参数省略
)
```

## 本场景的输入与输出

### 先认清条件各自决定什么

前两个独立的 `if` 分别看 CPU、内存的 enforcement policy。哪项显式设成非 `AUTO`，工厂就把哪项策略写入构造参数。两项可以同时生效，随后都走到第 407 行选类。

### 当前路径：从调用另一个函数，到 Trial 接住返回值

假设配置给出 `"k8s_agent_sandbox_harbor:AgentSandboxEnvironment"`，有效的 `stream=False`。下面三个代码块分别标出所在函数；注释注明裁剪处。

**① 在 `EnvironmentFactory.create_environment_from_config` 中，委托另一个工厂方法构造实例。**

```python
return cls.create_environment_from_import_path(  # 先执行这个方法，再把它的结果返回给 Trial
    config.import_path,
    environment_dir=environment_dir,
    task_env_config=task_env_config,
    # 其余参数省略
)
```

**② 进入 `EnvironmentFactory.create_environment_from_import_path`，看清两个表达式各自产生什么。**

```python
environment_class = import_class(import_path, label="environment")  # 返回类：AgentSandboxEnvironment
return environment_class(                                          # 调用这个类，返回本次 Trial 的实例
    environment_dir=environment_dir,
    environment_name=environment_name,
    session_id=session_id,
    trial_paths=trial_paths,
    task_env_config=task_env_config,
    logger=logger,
    **kwargs,
)
```

**②.1** 调用 `import_class` 得到类对象。字符串如何变成类，进入 [import_class 函数卡](../../utils/import_path.py/import_class.md)。

<a id="construct-env-instance"></a>

**②.2 回到工厂的 `return environment_class(...)`**


读第二行时看括号：`environment_class` 是上一步找到的类；`environment_class(...)` 是调用这个类所得的实例。② 把实例交回 ①，① 的 `return` 直接传回同一个实例。

**③ 回到 `Trial._init_agent_environment`，看谁保存了这个实例。**

```python
self.agent_environment = EnvironmentFactory.create_environment_from_config(...)  # 实参见上方调用代码
```

此时 Trial 持有具体后端对象。稍后的启动阶段才会对这个对象调用 `start(...)`。

### 两条成功路径都标注为 `-> BaseEnvironment`，实际交回哪个对象？

| 后端入口 | 怎样选出类 | `return environment_class(...)` 的结果 |
|---|---|---|
| 外部类：`create_environment_from_import_path` | `import_class(import_path, ...)` | 示例配置成功时，得到一个 `AgentSandboxEnvironment` 实例 |
| 内置类型：`create_environment` | `_load_environment_class(type)` | 选择 Docker 时，得到一个 `DockerEnvironment` 实例 |

`-> BaseEnvironment` 表达调用方可以按共同的环境接口使用返回对象。源码中 `class DockerEnvironment(BaseEnvironment)` 给出了具体的继承例子。[内置后端构造](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/factory.py#L251-L254)

## 我的直接表述

> 这里似乎告诉我们这里是通过这些方式来构造制定的env的？

## 尚不清楚

外部后端的 start 怎样取得本次 Trial 可用的沙箱？这是后端使用示例的阅读问题。

<details>
<summary>源码与验证范围</summary>

本卡依据 Harbor v0.25.0 静态源码。配置例子用于追踪分支，尚未实际加载该后端或领取沙箱。[Trial 调用](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/trial/trial.py#L1464) · [工厂选择分支](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/factory.py#L407) · [外部类实例化](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/environments/factory.py#L351)

</details>
