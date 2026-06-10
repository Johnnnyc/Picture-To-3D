# Picture-To-3D

> 🇨🇳 **中文 | [English](#triposr)**

# 图片转 3D 模型

一款桌面端图片一键转换 3D 网格模型的工具，基于 [Tripo AI](https://www.tripo3d.ai/) 和 [Stability AI](https://stability.ai/) 联合开发的 **TripoSR** 模型构建，提供带 Three.js 实时 3D 预览的 PySide6 桌面 GUI 应用。

## 功能特色

| 功能 | 说明 |
|------|------|
| 🚀 **快速生成** | GPU 推理不到 0.5 秒，模型精度可调（64~384） |
| 🖥️ **桌面 GUI** | PySide6 + Three.js（WebEngine），暗色主题现代界面 |
| 🎨 **3D 实时预览** | 鼠标左键旋转、右键平移、滚轮缩放，支持线框模式 |
| 📂 **拖放加载** | 支持拖拽图片到窗口，也可直接加载 OBJ/STL/GLTF/GLB 等 3D 文件预览 |
| 💾 **多格式导出** | 生成结果可导出为 OBJ 或 GLB 格式 |
| 🛡️ **智能降级** | 自动检测显存不足时切换 CPU 模式，避免崩溃 |
| 🌍 **镜像加速** | 已配置 HuggingFace 镜像（hf-mirror.com），国内下载更快 |

## 效果截图

![截图](screenshot.png)

<div align="center">
  <img src="figures/teaser800.gif" alt="Teaser Video">
</div>

## 快速开始

### 环境要求
- Python >= 3.8
- PyTorch（建议带 CUDA，GPU 显存 >= 6GB）
- 纯 CPU 也可运行（速度较慢但稳定）

### 1. 克隆项目
```bash
git clone https://github.com/Johnnnyc/Picture-To-3D.git
cd Picture-To-3D
```

### 2. 安装依赖
```bash
pip install -r TripoSR/requirements.txt
```

### 3. 下载模型权重
```powershell
cd TripoSR
.\download_model.ps1
```
> 模型文件约 1.6GB，下载后放在 `TripoSR/pretrained_models/` 目录下。

### 4. 启动桌面程序
```bash
python TripoSR/tripo_gui.py
```

### 5. 命令行推理（可选）
```bash
python TripoSR/run.py TripoSR/examples/chair.png --output-dir output/
```

## GUI 使用说明

1. **加载图片**：拖放图片到左侧区域，或点击"选择图片"按钮
2. **调整精度**：拖动滑块设置模型精度（越高越精细，但更吃显存）
3. **生成模型**：点击"🚀 开始生成"，等待推理完成
4. **3D 预览**：右侧 Three.js 窗口实时预览生成结果
   - 🖱 左键拖拽 = 旋转
   - 🖱 右键拖拽 = 平移
   - 🖱 滚轮 = 缩放
   - 点击"线框"切换线框模式
   - 点击"重置视角"恢复默认视角
5. **保存模型**：点击"💾 保存模型"，支持 OBJ / GLB 格式
6. **加载本地 3D 文件**：点击"📁 加载3D文件"可直接预览 OBJ/STL/GLTF/GLB/PLY/OFF/3DS/DAE 等格式

## 项目结构

```
Picture-To-3D/
├── TripoSR/
│   ├── tripo_gui.py         # 桌面 GUI 主程序（PySide6 + Three.js）
│   ├── run.py               # 命令行推理脚本
│   ├── gradio_app.py        # Gradio Web 应用
│   ├── download_model.ps1   # 模型下载脚本
│   ├── requirements.txt     # Python 依赖
│   ├── pretrained_models/   # 模型权重目录（需自行下载）
│   ├── examples/            # 示例图片
│   ├── tsr/                 # TripoSR 核心模型代码
│   └── static/              # Three.js 及 3D 预览资源
├── torchmcubes-master/      # marching cubes 依赖库
└── README.md
```

## 常见问题

**Q: torchmcubes CUDA 报错**  
A: 确保本地 CUDA 版本与 PyTorch 编译版本一致，然后：
```bash
pip uninstall torchmcubes
pip install git+https://github.com/tatsy/torchmcubes.git
```

**Q: 模型下载太慢**  
A: 程序已内置 `HF_ENDPOINT=https://hf-mirror.com`，自动走国内镜像。

**Q: 显存不足怎么办**  
A: 程序会自动检测显存，低于 5GB 会弹出提示，选择 CPU 模式即可稳定运行。

# TripoSR

<a href="https://www.tripo3d.ai/research/triposr"><img src="https://img.shields.io/badge/Technical_Blog-gray?logo=data:image/svg%2bxml;base64,PHN2ZyB3aWR0aD0iNjUiIGhlaWdodD0iNjUiIHZpZXdCb3g9IjAgMCA2NSA2NSIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTkuNDk5MSA5LjYzNDc3TDE2LjQzNzQgMjEuNDU1NkMxNi40MzkzIDIxLjQ1ODkgMTYuNDQxMiAyMS40NjIyIDE2LjQ0MzEgMjEuNDY1NUwzMC4yNjU4IDQ1LjA1NDhDMzEuNTMyNyA0Ny4yMTY3IDM0LjcwNDUgNDcuMjE2NyAzNS45NzE0IDQ1LjA1NDhMNDkuMzg2MiAyMi4xNjE2SDU5LjQ2MThMNDEuMjY2IDUzLjE2MkMzNy42NDQ5IDU5LjMzMTMgMjguNTkyMyA1OS4zMzEzIDI0Ljk3MTIgNTMuMTYyTDYuNjM5NjcgMjEuOTMwMkM0LjAyNCAxNy40NzM5IDUuNjU5NTYgMTIuMjEyNyA5LjQ5OTEgOS42MzQ3N1oiIGZpbGw9IndoaXRlIi8+CjxwYXRoIGQ9Ik0yMC4xMTIxIDE2LjYwODdIMzQuNjkyNkwyOC42MjIgMjcuMDQ0MkMyOC4yMDMzIDI3Ljc2NCAyOC4yMDgzIDI4LjY0OTIgMjguNjM1MSAyOS4zNjQ0TDMxLjA1MjcgMzMuNDE5MUMzMS45NjU0IDM0Ljk0NDUgMzQuMjE2MyAzNC45MzY1IDM1LjExNzggMzMuNDAwNkw0NC45NzM5IDE2LjYwODdINDYuOTQyTDQ2Ljk0NTUgMTYuNjA4N0g2MC44NDQ2QzYwLjQ4MzIgMTIuMDU4NyA1Ni42NzMxIDguMDQ4ODMgNTEuNDUwOSA4LjA0ODgzTDE1LjA4NzkgOC4wNDg4M0wyMC4xMTIxIDE2LjYwODdaIiBmaWxsPSIjRjhDRjAwIi8+Cjwvc3ZnPgo="></a> <a href="https://huggingface.co/spaces/stabilityai/TripoSR"><img src="https://img.shields.io/badge/%F0%9F%A4%97%20HuggingFace-Demo-orange"></a> <a href="https://arxiv.org/abs/2403.02151"><img src="https://img.shields.io/badge/Arxiv-2403.02151-B31B1B.svg"></a> <a href="https://discord.gg/mvS9mCfMnQ"><img src="https://img.shields.io/badge/Discord-%235865F2.svg?logo=discord&logoColor=white"></a>

<div align="center">
  <img src="figures/teaser800.gif" alt="Teaser Video">
</div>

This is the official codebase for **TripoSR**, a state-of-the-art open-source model for **fast** feedforward 3D reconstruction from a single image, collaboratively developed by [Tripo AI](https://www.tripo3d.ai/) and [Stability AI](https://stability.ai/).
<br><br>
Leveraging the principles of the [Large Reconstruction Model (LRM)](https://yiconghong.me/LRM/), TripoSR brings to the table key advancements that significantly boost both the speed and quality of 3D reconstruction. Our model is distinguished by its ability to rapidly process inputs, generating high-quality 3D models in less than 0.5 seconds on an NVIDIA A100 GPU. TripoSR has exhibited superior performance in both qualitative and quantitative evaluations, outperforming other open-source alternatives across multiple public datasets. The figures below illustrate visual comparisons and metrics showcasing TripoSR's performance relative to other leading models. Details about the model architecture, training process, and comparisons can be found in this [technical report](https://arxiv.org/abs/2403.02151).

<!--
<div align="center">
  <img src="figures/comparison800.gif" alt="Teaser Video">
</div>
-->
<p align="center">
    <img width="800" src="figures/visual_comparisons.jpg"/>
</p>

<p align="center">
    <img width="450" src="figures/scatter-comparison.png"/>
</p>


The model is released under the MIT license, which includes the source code, pretrained models, and an interactive online demo. Our goal is to empower researchers, developers, and creatives to push the boundaries of what's possible in 3D generative AI and 3D content creation.

## Getting Started
### Installation
- Python >= 3.8
- Install CUDA if available
- Install PyTorch according to your platform: [https://pytorch.org/get-started/locally/](https://pytorch.org/get-started/locally/) **[Please make sure that the locally-installed CUDA major version matches the PyTorch-shipped CUDA major version. For example if you have CUDA 11.x installed, make sure to install PyTorch compiled with CUDA 11.x.]**
- Update setuptools by `pip install --upgrade setuptools`
- Install other dependencies by `pip install -r requirements.txt`

### Manual Inference
```sh
python run.py examples/chair.png --output-dir output/
```
This will save the reconstructed 3D model to `output/`. You can also specify more than one image path separated by spaces. The default options takes about **6GB VRAM** for a single image input.

If you would like to output a texture instead of vertex colors, use the `--bake-texture` option. You may also use `--texture-resolution` to specify the resolution in pixels of the output texture.

For detailed usage of this script, use `python run.py --help`.

### Local Gradio App
```sh
python gradio_app.py
```

## Troubleshooting
> AttributeError: module 'torchmcubes_module' has no attribute 'mcubes_cuda'

or

> torchmcubes was not compiled with CUDA support, use CPU version instead.

This is because `torchmcubes` is compiled without CUDA support. Please make sure that 

- The locally-installed CUDA major version matches the PyTorch-shipped CUDA major version. For example if you have CUDA 11.x installed, make sure to install PyTorch compiled with CUDA 11.x.
- `setuptools>=49.6.0`. If not, upgrade by `pip install --upgrade setuptools`.

Then re-install `torchmcubes` by:

```sh
pip uninstall torchmcubes
pip install git+https://github.com/tatsy/torchmcubes.git
```

## Citation
```BibTeX
@article{TripoSR2024,
  title={TripoSR: Fast 3D Object Reconstruction from a Single Image},
  author={Tochilkin, Dmitry and Pankratz, David and Liu, Zexiang and Huang, Zixuan and and Letts, Adam and Li, Yangguang and Liang, Ding and Laforte, Christian and Jampani, Varun and Cao, Yan-Pei},
  journal={arXiv preprint arXiv:2403.02151},
  year={2024}
}
```