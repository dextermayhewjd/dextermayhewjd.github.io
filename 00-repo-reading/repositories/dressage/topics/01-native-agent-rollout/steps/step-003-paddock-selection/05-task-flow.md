# 05 · 任务链路：预热未命中后，选择负责初始化环境的 Paddock

> Step 002 返回空 handle 后，generate 更新本次尝试的会话 ID，再取得 Paddock 对象。下一步用这个对象初始化环境并取得 state。

[本步范围](01-scope.md) · [步骤入口](README.md) · [函数记录](02-short-term-memory/overview.md) · [阅读过程](04-flow.md)

## 1. 本步在任务中的位置

这里跟随预热未命中的正常路径。若 Step 002 已经交回 handle，调用方直接接手其中的 paddock 和 state，跳过本段。

## 2. 执行骨架

```text
blackbox_dispatch.generate(...)                                   blackbox_dispatch.py:204–221
├─ ① handle 为 None，更新 session_id                              blackbox_dispatch.py:207–214
│  ├─ 确定性 ID → 在原 ID 后追加 -miss，写回 sample
│  └─ 普通 ID → 清空 sample.session_id，再生成新 ID
│     两条路径都把本次 ID 写入 metadata
├─ ② get_paddock_from_env(allow_whitebox_mode=False)               blackbox_dispatch.py:221
│  ├─ 已有 _PADDOCK → 直接返回该对象                               runtime.py:171–172
│  └─ 尚无对象 → 检查配置，调用 create_paddock_from_env()           runtime.py:174–189
│     ├─ 指定 DRESSAGE_PADDOCK_CLASS → 实例化指定的类               factory.py:31–33
│     └─ 默认黑盒路径 → 创建 BlackboxAgentPaddock，交回并缓存       factory.py:35–41
└─ ③ 回到 generate，交给 paddock.init(...)                         blackbox_dispatch.py:222–228
   → 传入更新后的 session_id、env_type 和 env_args；由 Step 004 展开 state 的取得过程
```

## 3. 两次检查各自回答什么

Step 002 按会话 ID 查找某次任务的预热结果。Step 003 检查进程中可用的 Paddock 对象。因此，即使此次没有预热环境，仍可以复用已有 Paddock，并用它为这次任务调用 init。

## 4. 本步收束与下一次交接

读到能够指出 Paddock 对象从哪里来、用哪个会话 ID 调用它即可。环境状态的创建与返回见 [Step 004 Scope](../step-004-paddock-environment-preparation/01-scope.md)。

<details>
<summary>源码、形成依据与验证范围</summary>

按 Dressage 提交 3e3142f 的 [generate 调用处](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L204-L228)、[运行时选择入口](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/runtime.py#L165-L189)及[工厂](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/paddock/factory.py#L23-L41)静态整理。

</details>
