# Post-Training Infra · 系统设计与规模化架构推演笔记

> [← 返回 Post-Training Infra 导航页](README.md) · [阅读清单](current-reading-list.md)
>
> **边界说明**：本文件沉淀在阅读各机制（`mechanisms/`）过程中衍生出的**通用分布式系统、Kubernetes 基础设施与大规模集群架构推演**，供系统设计复盘使用。与 `mechanisms/` 中严格绑定固定源码提交的实证主文解耦；文中如引用某仓库具体实现，会显式标注源码位置，其余均属通用工程推演。

---

## 01 · 千卡/万级并发沙箱集群：控制面瓶颈在哪，怎样水平扩展？

**衍生自**：[#5 沙箱编排、限流与排障](mechanisms/sandbox-orchestration-governance/README.md) §1（限流与 Server Proxy 429 诱因）  
**日期**：2026-12-09

### 1. 两层“总入口”的并发模型差异

| 组件 | 语言与并发模型 | 单进程能否吃满多核 CPU | 真实先打爆的点 |
| :--- | :--- | :--- | :--- |
| **`kube-apiserver`** | Go（每请求一 goroutine，运行时自动调度到多核） | 能（生产可多副本） | 后端 **etcd 强一致写入** 与 apiserver 自身限流队列（返回 429） |
| **OpenSandbox Server**（含 Server Proxy） | Python + FastAPI + `uvicorn`（[main.py](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/main.py#L350-L363)） | **单进程不能**（GIL + 单线程事件循环，只吃 1 核；需靠 `--workers N` 或 K8s 多副本吃多核） | 单核事件循环 + 有限大小的阻塞线程池（[proxy.py](https://github.com/opensandbox-group/OpenSandbox/blob/c86fd198fe45474bfc6394da10b033396e33b3d1/server/opensandbox_server/api/proxy.py#L432-L449) 每次 proxy 转发前需在线程池调 `get_endpoint`）；扩多副本后压力最终仍汇聚到 `kube-apiserver` |

### 2. 为什么多核 CPU 依旧突破不了 `kube-apiserver` 限流队列？

瓶颈不在 JSON 编解码算力，而在三道加 CPU 核也绕不开的硬墙：

1. **etcd 单主串行共识 + 磁盘落盘**：所有写请求最终汇聚到唯一 Raft Leader 串行定序、多数派确认并 `fsync` 刷盘。**etcd 不挑顶级 CPU，真正挑的是低延迟高 IOPS 的本地 NVMe SSD**。
2. **1 次起箱引发 1 对 N 级联放大**：创建 1 个 `BatchSandbox` → 控制器建 Pod → 调度器绑节点 → kubelet 多次回写状态（`Pending → Running + IP`）→ 全集群 Watch 组件收到推送。高并发起箱瞬间放大成十倍级控制面读写。
3. **限流队列（APF）是主动保命保险丝**：不是等 CPU 100% 才排队，而是防止慢请求积压导致 apiserver OOM 或挤超时节点心跳（kubelet Lease），进而误判大批 GPU 节点失联——宁可对外部沙箱高频请求直接返回 **429**。

### 3. 区分两个上限与硬件选型

- **起箱速率上限（每秒新起多少箱）**：卡在控制面（`apiserver + etcd + scheduler`）与节点拉镜像/起容器速度；单套 K8s 管理面加 CPU 提升有限。
- **同时存活总量上限（并发跑多少箱）**：卡在工作节点（Worker Node）总 CPU / 内存；**无需昂贵顶级 CPU**，用普通高性价比多核 CPU 机型横向多铺节点（Scale-out）即可。

### 4. 工业界突破控制面天花板的三招

1. **预热池（WarmPool / OpenSandbox `poolRef`）防 GPU 空转**：由后端控制器提前在多台工作节点起好空闲 Pod；RL 一轮开始时直接领现成 Pod，把冷启动几十秒挪出训练关键路径（注：这是沙箱后端能力，不是调用方 Harbor 提前发 job）。
2. **削减无效控制面流量**：调用方并发/速率限流、将探活轮询从 200ms 降至 2.0s（砍掉 90% 代理/控制面查询）、Server 端启用 informer 本地缓存。
3. **超大规模 Cell 分片（多集群）+ 沙箱路由网关（M:N 解耦）**：
   ```text
   [多个 Rollout 集群/Worker] ──▶ [沙箱路由网关] ──▶ [K8s 沙箱集群 A (独立 etcd + 普通 CPU 节点池)]
    (只认统一 API，独立扩容)     (按余量/健康选路)   [K8s 沙箱集群 B (独立 etcd + 普通 CPU 节点池)]
                                                     [K8s 沙箱集群 C (独立 etcd + 普通 CPU 节点池)]
   ```
   每套沙箱集群各自维护独立控制面与 etcd（故障与吞吐隔离）；Rollout 侧不必死绑固定 K8s 管理节点，通过路由网关按余量和健康度选路，单集群满载或维护时训练不停机（中小规模也可简化为静态分片直连）。
