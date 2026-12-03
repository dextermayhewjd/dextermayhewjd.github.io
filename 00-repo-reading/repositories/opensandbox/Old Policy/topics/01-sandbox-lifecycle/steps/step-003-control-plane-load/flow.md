# O03 · 交流记录

[本步正文](README.md) · [OpenSandbox 首页](../../../../README.md)

## 从 Harbor 带来的问题

H05 讨论中，你选择用独立 Verifier 环境跟踪制品、评分和两次环境收尾，也提出过独立环境的启动会不会带来等待。该轮决定先沿独立验证的正常路径阅读。

## O03 初稿选了哪个交接？

沿 Harbor 入口原定的控制面问题，把两份环境的创建、探测、命令、回收分别归给 OpenSandbox Server、kube-apiserver 和 execd。24 次 Trial 的示例按列出的配置做静态计数。

## 试读时接着问

哪几类请求能从 Trial 数量算出来？要从健康检查的轮数推到 Kubernetes 实际读取次数，还缺哪项运行数据？
