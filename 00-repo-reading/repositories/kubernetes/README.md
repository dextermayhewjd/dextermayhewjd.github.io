# Kubernetes：知识目录与整体心智模型

## 当前 topic 和六个单元是什么关系

本目录是 Agent Lightning、Agent Sandbox 等项目共用的 Kubernetes 基础专题。当前有一个学习主题 **「一个 Agent 沙箱 Pod 怎样在 Kubernetes 中跑起来」**，总览和六个单元都归在 `topics/01-agent-sandbox-pod/` 下面。第一次来先看控制面与工作节点的组件图，再看各章要解决的问题。[主题总览](topics/01-agent-sandbox-pod/README.md) · [六个单元的学习范围](topics/01-agent-sandbox-pod/scope.md)

S01–S05 跟着同一个 Pod，依次看 **API 接收请求 → etcd 保存对象 → 调度器绑定节点 → kubelet 与运行时启动容器 → Python 通过 Watch 观察状态**。S06 从 Job 出发，Job 控制器创建 Pod 后，接回 S03 的调度环节。目前可阅读总览和前两个单元。后续单元的问题与边界见主题 scope。[进入 S01 · kube-apiserver 接收创建请求](topics/01-agent-sandbox-pod/steps/step-001-kube-apiserver/README.md) · [S02 · etcd 保存 Pod 对象](topics/01-agent-sandbox-pod/steps/step-002-etcd-pod-object/README.md)

## 目录导航

| 入口 | 用途 |
| --- | --- |
| [topics/01-agent-sandbox-pod/](topics/01-agent-sandbox-pod/README.md) | 当前主题的总览、组件图与六单元学习范围 |
| [flow.md](flow.md) | 主题、范围与目录安排的讨论经过 |
| [legacy/](legacy/README.md) | 旧版八类概念资料、来源说明及原入口，供按需回查 |
| [AGENTS.md](AGENTS.md) | 本目录的维护约定 |
