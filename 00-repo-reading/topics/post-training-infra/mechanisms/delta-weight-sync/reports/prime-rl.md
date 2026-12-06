# Prime-RL · 实验分支的共享文件系统 sparse patch

[专题导航](../README.md) · [机制正文](../delta-weight-sync-mechanism.md) · 实验分支 [7db9e05895dc](https://github.com/PrimeIntellect-ai/prime-rl/tree/7db9e05895dc0ddb023ab9dcc26e44373698245a)

本页的差分调用取自本机保存的远端分支 `origin/feat/sparse-filesystem-weight-sync`。日常 checkout 是 `v0.11.1.dev149`、`v0.12.0` · [0c846e03b025](https://github.com/PrimeIntellect-ai/prime-rl/tree/0c846e03b025a65b3c9a62a439f547a48ecc938a)；两份提交分别定位，不将实验分支当成该 release 的功能。

SparseFileSystemWeightBroadcast 从优化器获取差异，按层收集稀疏 patch；主进程将其写入对应 training step 的目录。vLLM worker 读取 manifest 后选择 kernel 或 HF patch 路径；普通 checkpoint 走完整加载路径。

| 交接位置 | 固定版本源码 |
| --- | --- |
| 训练侧收集与发布 | [src/prime_rl/trainer/rl/broadcast/sparse_filesystem.py:209](https://github.com/PrimeIntellect-ai/prime-rl/blob/7db9e05895dc0ddb023ab9dcc26e44373698245a/src/prime_rl/trainer/rl/broadcast/sparse_filesystem.py#L209) |
| 写 patch | [src/prime_rl/trainer/rl/broadcast/sparse_filesystem.py:246](https://github.com/PrimeIntellect-ai/prime-rl/blob/7db9e05895dc0ddb023ab9dcc26e44373698245a/src/prime_rl/trainer/rl/broadcast/sparse_filesystem.py#L246) |
| 推理侧按格式加载 | [src/prime_rl/inference/vllm/worker/sparse_filesystem.py:58](https://github.com/PrimeIntellect-ai/prime-rl/blob/7db9e05895dc0ddb023ab9dcc26e44373698245a/src/prime_rl/inference/vllm/worker/sparse_filesystem.py#L58) |

## 2026-12-04 调研记录

Issue [`#3884`](https://github.com/PrimeIntellect-ai/prime-rl/issues/3884) & PR [`#3881`](https://github.com/PrimeIntellect-ai/prime-rl/pull/3881)（OPEN，远程 vLLM 无损稀疏增量同步）。
