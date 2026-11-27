# 05 · 任务链路：取得 Proxy 客户端，领取本次会话的预热环境

> 本步接住 Step 001 准备的 session_id。generate 先取得 Proxy 客户端，再用会话 ID 到预热存储中领取环境。两个调用使用不同的对象；领取环境不经过 Proxy。

[本步范围](01-scope.md) · [步骤入口](README.md) · [函数与类记录](02-short-term-memory/overview.md) · [阅读过程](04-flow.md)

## 1. 本步在任务中的位置

入口是 blackbox_dispatch.generate 的第 182 行。本步还在准备运行环境，Agent 的模型请求发生在后续执行阶段。

## 2. 三段主线与一处上游回查

```text
blackbox_dispatch.generate(...)                                  blackbox_dispatch.py:182–204
├─ ① get_proxy_client()                                          blackbox_dispatch.py:182
│  → 首次创建或复用客户端，保存在 proxy_client，供后续会话操作使用
├─ ② await claim_prewarm(session_id)                             blackbox_dispatch.py:185
│  └─ PrewarmStore.claim(session_id)                             prewarm/store.py:115–123
│     ├─ 按 ID 取记录；没有对应记录 → 返回 None
│     └─ 有记录 → await record.task                              prewarm/store.py:123
│        │  ↳ 回查上游：PrewarmStore.start 先创建任务并登记记录    prewarm/store.py:99–106
│        └─ 初始化成功 → 返回 PrewarmHandle                       prewarm/store.py:135–141
└─ ③ 回到 generate，根据 handle 分支
   ├─ 命中 → 接手 paddock、state、env_args，标记初始化完成         blackbox_dispatch.py:187–191
   └─ 未命中 → 进入 else，下一步选择 Paddock                      blackbox_dispatch.py:204
```

## 3. 两份结果各自交给谁

Proxy 客户端留在 generate 中，稍后用于会话登记、收尾和读取轨迹。预热 handle 则把已有环境从预热存储交给当前 rollout。领取时即使能找到记录，初始化也可能还在运行，因此需要等待 record.task。若初始化抛出普通异常，claim 返回 None；取消按取消路径传播。

## 4. 本步收束与下一次交接

命中时沿用已有环境，接到 [Step 005 注册准备](../step-005-agent-registration/01-scope.md)。未命中时按 Step 000 所选路径，进入 [Step 003 选择 Paddock](../step-003-paddock-selection/01-scope.md)。上游如何批量安排预热可按需回查。

<details>
<summary>源码、形成依据与验证范围</summary>

依据 Dressage 提交 3e3142f 的 [generate 调用处](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/generate/blackbox_dispatch.py#L182-L204) 和 [预热存储](https://github.com/Accio-Lab/Dressage/blob/3e3142fe8ea07e4504c3b20a936a4c201a3de44c/dressage/rollout/prewarm/store.py#L78-L141) 静态整理。回查标记表示从等待处追溯记录来源。

</details>
