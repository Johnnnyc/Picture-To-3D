# Picture-To-3D  图片转 3D 模型

一款桌面端图片一键转换 3D 网格模型的工具，基于 [Tripo AI](https://www.tripo3d.ai/) 和 [Stability AI](https://stability.ai/) 联合开发的 **TripoSR** 模型构建，提供带 Three.js 实时 3D 预览的 PySide6 桌面 GUI 应用。

*引擎原文档：[TripoSR/README.md](TripoSR/README.md)*

## 功能特色

| 功能 | 说明 |
|------|------|
| 🚀 **快速生成** | GPU 推理不到 0.5 秒，模型精度可调（64 ~ 384） |
| 🖥️ **桌面 GUI** | PySide6 + Three.js（WebEngine），暗色主题现代界面 |
| 🎨 **3D 实时预览** | 鼠标左键旋转、右键平移、滚轮缩放，支持线框模式 |
| 📂 **拖放加载** | 支持拖拽图片到窗口，也可直接加载 OBJ / STL / GLTF / GLB 等 3D 文件预览 |
| 💾 **多格式导出** | 生成结果可导出为 OBJ 或 GLB 格式 |
| 🛡️ **智能降级** | 自动检测显存不足时切换 CPU 模式，避免崩溃 |
| 🌍 **镜像加速** | 已配置 HuggingFace 镜像（hf-mirror.com），国内下载更快 |

## 效果截图

![截图](TripoSR/screenshot.png)

<div align="center">
  <img src="TripoSR/figures/teaser800.gif" alt="Teaser Video">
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
6. **加载本地 3D 文件**：点击"📁 加载3D文件"可直接预览 OBJ / STL / GLTF / GLB / PLY / OFF / 3DS / DAE 等格式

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

---

*Powered by [TripoSR](https://github.com/VAST-AI-Research/TripoSR) · MIT License*