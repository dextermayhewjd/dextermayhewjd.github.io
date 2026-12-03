# O02 · 交流记录

[本步正文](README.md) · [OpenSandbox 首页](../../../../README.md)

## 从 Harbor 带来的问题

H04 讨论 `POST /command` 时，你要求在章中单独画出 Server Proxy。随后你问，SDK 怎样拿到 `execd` 的端口，是否应该回 Kubernetes 看。

## O02 初稿选了哪个交接？

先沿 `sandbox_id` 找出提供 IP 的 `BatchSandbox` 注解，再把直连与代理放在同一张图中。Kubernetes 的 `pods/exec` 在执行入口处对照。

## 试读时接着问

SDK 初次查询的是谁的地址？切到代理后，哪一方还要在 `pwd` 的请求到达时重新找一次目标？
