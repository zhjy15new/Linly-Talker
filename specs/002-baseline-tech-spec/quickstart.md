# 快速开始: Linly-Talker MVP

**功能**: 002-baseline-tech-spec | **日期**: 2026-01-29

## 前置条件

- Debian 12 Bookworm
- NVIDIA GTX 1660 Ti (6GB)
- NVIDIA 驱动 ≥525.60.13
- CUDA 11.8
- Python 3.10

## 1. 环境准备

```bash
# 创建虚拟环境
python3.10 -m venv venv
source venv/bin/activate

# 安装 PyTorch
pip install torch==2.0.1+cu118 torchaudio==2.0.2+cu118 torchvision==0.15.2+cu118 \
    --index-url https://download.pytorch.org/whl/cu118

# 安装依赖
pip install -r requirements_mvp.txt
```

## 2. 配置 API 密钥

```bash
# 复制示例配置
cp .env.example .env

# 编辑 .env，填入 Qwen API 密钥
# DASHSCOPE_API_KEY=sk-your-key-here
```

## 3. 下载模型

```bash
# 运行模型下载脚本
bash scripts/download_models.sh

# 或手动下载轻量版模型到 checkpoints/
```

## 4. 启动服务

```bash
# 启动 WebUI
python webui.py

# 或启动 API 服务
python -m uvicorn api.main:app --host 0.0.0.0 --port 7871
```

## 5. 验证

```bash
# 检查 GPU
nvidia-smi

# 检查 API 连接
python -c "
from LLM.qwen_api import QwenAPI
client = QwenAPI()
print('Qwen API 连接成功')
"

# 访问 WebUI
# http://localhost:7870
```

## 常见问题

| 问题 | 解决方案 |
|------|----------|
| DASHSCOPE_API_KEY not found | 检查 .env 文件是否存在且格式正确 |
| CUDA out of memory | 确保使用轻量版模型，检查其他 GPU 进程 |
| Module not found: dashscope | `pip install dashscope>=1.14.0` |

## 显存监控

```bash
# 实时监控
watch -n 1 nvidia-smi

# 或使用 gpustat
gpustat -i 1
```

**目标**: 显存峰值 ≤5.5GB
