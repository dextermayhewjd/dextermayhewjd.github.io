# D06-1 · VLM / Omni 全模态 RL 训练闭环

[返回 Primers 总览](README.md) · [总表条目](../README.md#mechanism-multimodal_vlm_omni_rl)

## 1. 最基本原理（白板层）

文本模型只有一维 token IDs；但 VLM / Omni RL 的多轮输入里混杂着分辨率各异的图片、视频帧和音频（如 GUI 截图或视觉工具观察）。一张图进入模型会被动态切分并展开成成百上千个视觉占位 token。**全模态 RL 闭环**必须把原始媒体数据、图像网格元数据（`image_grid_thw`）与文本中占位符区间一起保真地从 rollout 推理传到训练前向，确保训练端重建出的视觉-文本交错特征与采样时丝毫不差。

## 2. 一张最小白板图

```text
Rollout（GUI 截图 / 多图对话）：
  [ 文本, <img_1 (展开 256 个占位 token)>, <img_2 (展开 64 个占位 token)>, 生成内容 ]
  连同 原始 pixel_values + grid 元数据 + 占位 token 范围 ──保真打包──► 训练端
                                                                       │
  训练端（ViT 编码 + M-RoPE 3D 位置轴对齐 + mask 对齐）◄───────────────┘
```

## 3. 工业深水区在哪？（留给后续 `mechanisms/` 精读）

1. **动态分辨率打包后的占位符与 M-RoPE 对齐**：同一 batch 打包多条含不同尺寸图片的多模态轨迹后，第二个 `<img_pad>` 区间必须精确对应第二张图网格特征和多维旋转位置编码（M-RoPE）的时空坐标轴。
2. **多轮视觉工具（如截图/看图）下的连续 TITO**：当外部环境在后续轮次返回新图片时，既要避免重复编码历史图像特征、又要保证连续 token ID 与新注入视觉张量严丝合缝。
3. **ViT 视觉编码器与 LLM 主干的异构负载均衡**：部分样本含十几张图、部分纯文本，打包后极易造成各卡 ViT 计算严重倾斜或激活显存突刺。

## 4. 已知锚点与证据边界

- **本地地图与底稿**：[八大暗礁地图](../mechanisms/README.md) · [跨仓集体核心机制盘点](../snapshots/2026-12-04/searches/2026-12-04-cross-framework-convergence.md)
- **代表框架与 PR 线索**：`verl` [#109](https://github.com/verl-project/verl/pull/109) / [#386](https://github.com/verl-project/verl/pull/386) / [#6804](https://github.com/verl-project/verl/pull/6804) · `roll` [#28](https://github.com/alibaba/ROLL/pull/28) · `areal` [#188](https://github.com/areal-project/AReaL/pull/188) · `nemo-rl` [#929](https://github.com/NVIDIA-NeMo/RL/pull/929) / [#3414](https://github.com/NVIDIA-NeMo/RL/pull/3414) · `slime` [#335](https://github.com/THUDM/slime/pull/335) · `skyrl` [#340](https://github.com/skyrl-project/SkyRL/pull/340) · `miles` [#426](https://github.com/radixark/miles/pull/426) · `prime-rl` [#1680](https://github.com/PrimeIntellect-ai/prime-rl/pull/1680) · `relax` [#426](https://github.com/redai-studio/Relax/pull/426) / [#551](https://github.com/redai-studio/Relax/pull/551)

> **证据边界**：本卡为 L1 白板原理，未核对上述 PR 的固定提交源码行号，不计为个人已掌握。
