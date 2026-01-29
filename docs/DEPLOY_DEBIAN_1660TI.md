# Linly-Talker Deployment Guide (Debian 12 + GTX 1660 Ti)

此文档基于 `v1.0.0` 规格说明书，指导在 Debian 12 环境下部署针对 6GB 显存优化的 Linly-Talker。

## 1. 系统环境准备

### 1.1 安装系统依赖
确保 Debian 12 已安装必要的构建工具：
```bash
sudo apt update && sudo apt install -y \
    build-essential \
    python3-dev \
    python3-venv \
    ffmpeg \
    libasound2-dev \
    portaudio19-dev
```

### 1.2 显卡驱动与 CUDA
对于 GTX 1660 Ti，建议使用 Debian `non-free-firmware` 源安装驱动：
```bash
# 编辑 /etc/apt/sources.list 添加 non-free-firmware non-free
sudo apt update
sudo apt install -y nvidia-driver firmware-misc-nonfree
```
推荐 CUDA 版本: **11.8**
推荐 Python 版本: **3.10**

## 2. 项目环境搭建

### 2.1 创建虚拟环境
```bash
conda create -n linly python=3.10
conda activate linly
```

### 2.2 安装 Python 依赖
```bash
# 核心依赖 (包含 DashScope SDK)
pip install -r requirements_app.txt

# 额外安装 PyTorch (适配 CUDA 11.8)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

## 3. 配置 API Key

本项目强制使用 Qwen API 以节省本地显存。

1. 复制配置模板：
   ```bash
   cp .env.example .env
   ```
2. 编辑 `.env` 文件，填入您的通义千问 API Key：
   ```bash
   nano .env
   # DASHSCOPE_API_KEY=sk-......
   ```

## 4. 模型下载 (轻量版)

为满足 6GB 显存限制，请仅下载以下模型：

- **ASR**: Whisper `tiny` (自动下载)
- **TTS**: VITS `vits-small`
- **THG**: SadTalker `checkpoints` (不下载 heavy 增强模型)

## 5. 启动

```bash
python app.py
```
*注意：启动后请在 WebUI 中选择 "Qwen (API)" 模式，不要加载本地 LLM。*
