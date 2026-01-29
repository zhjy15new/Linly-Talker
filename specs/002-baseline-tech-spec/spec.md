# Linly-Talker 基线技术规格说明书

**功能分支**: `002-baseline-tech-spec`
**创建日期**: 2026-01-29
**状态**: 草稿
**宪法版本**: 2.0.0
**输入**: 基于宪法创建 Linly-Talker 基线技术规格说明书，覆盖 6 大核心模块

---

## 文档概述

本规格说明书基于 Linly-Talker 项目宪法 v2.0.0，为项目落地提供可量化、可执行、无歧义的技术标准。所有参数均适配 **GTX 1660 Ti 6GB 显存** 和 **Debian 12 Bookworm** 系统环境。

**核心架构**: Qwen API（远程对话）+ 本地轻量模块（ASR/TTS/THG）

---

## 模块一：Qwen API 集成规格

### 1.1 核心标准

| 标准项 | 规格值 | 说明 |
|--------|--------|------|
| SDK 名称 | dashscope | 通义千问官方 Python SDK |
| SDK 版本 | ≥1.14.0 | 推荐使用最新稳定版 |
| API 接口 | qwen-turbo | 轻量版，响应快、成本低 |
| 调用方式 | 同步调用 | 简化实现，便于调试 |
| 密钥管理 | 环境变量 | 禁止硬编码 |

### 1.2 技术参数

#### 1.2.1 API 调用参数

| 参数 | 值 | 说明 |
|------|-----|------|
| model | qwen-turbo | 轻量模型，响应速度快 |
| max_tokens | 512 | 单次回复最大 token 数 |
| temperature | 0.7 | 生成多样性控制 |
| top_p | 0.8 | 核采样参数 |
| timeout | 30s | 请求超时时间 |
| retry_count | 3 | 失败重试次数 |
| retry_delay | 1s | 重试间隔（指数退避） |

#### 1.2.2 上下文管理参数

| 参数 | 值 | 说明 |
|------|-----|------|
| max_history_rounds | 5 | 保留最近 N 轮对话 |
| max_context_tokens | 2048 | 上下文最大 token 数 |
| system_prompt_tokens | 256 | 系统提示词预留 token |
| truncation_strategy | oldest_first | 超限时截断最早消息 |

#### 1.2.3 频率控制参数

| 参数 | 值 | 说明 |
|------|-----|------|
| min_request_interval | 500ms | 最小请求间隔 |
| rate_limit_qpm | 60 | 每分钟最大请求数（个人版） |
| burst_limit | 5 | 突发请求容忍数 |

### 1.3 配置文件管理标准

#### 1.3.1 .env 文件规范

**文件命名**: `.env`（项目根目录）

**文件内容格式**:
```bash
# Linly-Talker 环境配置文件
# 创建日期: YYYY-MM-DD
# 警告: 此文件包含敏感信息，禁止提交到版本控制

# ========== Qwen API 配置 ==========
DASHSCOPE_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx

# ========== 可选配置 ==========
# QWEN_MODEL=qwen-turbo
# QWEN_MAX_TOKENS=512
# QWEN_TIMEOUT=30
```

#### 1.3.2 .env 加载规则

| 规则项 | 要求 |
|--------|------|
| 加载库 | python-dotenv ≥1.0.0 |
| 加载时机 | 应用启动时最先加载 |
| 加载顺序 | .env → .env.local → 系统环境变量（后者覆盖前者） |
| 缺失处理 | 若 DASHSCOPE_API_KEY 缺失，启动时抛出明确错误并退出 |
| 编码格式 | UTF-8，无 BOM |

#### 1.3.3 .gitignore 配置

**必须添加以下条目到 `.gitignore`**:
```gitignore
# 环境配置文件（包含敏感信息）
.env
.env.local
.env.*.local

# 备份文件
.env.backup
```

#### 1.3.4 示例文件

**必须提供 `.env.example` 文件**（可提交到版本控制）:
```bash
# Linly-Talker 环境配置示例
# 复制此文件为 .env 并填入实际值

# Qwen API 密钥（必填）
# 获取地址: https://dashscope.console.aliyun.com/
DASHSCOPE_API_KEY=your-api-key-here

# 可选配置
# QWEN_MODEL=qwen-turbo
# QWEN_MAX_TOKENS=512
```

### 1.4 容错阈值

| 异常类型 | 阈值/处理 | 兜底动作 |
|----------|-----------|----------|
| 网络超时 | 30s 后触发 | 重试 3 次，间隔指数退避 |
| HTTP 4xx | 立即触发 | 记录日志，返回友好错误提示 |
| HTTP 5xx | 立即触发 | 重试 3 次，间隔 2s |
| 响应格式异常 | 解析失败时触发 | 记录原始响应，返回默认错误文案 |
| 限额耗尽 (429) | 立即触发 | 返回「API 调用频繁，请稍后重试」 |
| 连续失败 | 5 次连续失败 | 进入熔断状态 60s |

### 1.5 日志输出格式

#### 1.5.1 日志字段定义

```json
{
  "timestamp": "2026-01-29T10:30:45.123+08:00",
  "level": "INFO",
  "module": "qwen_api",
  "action": "api_call",
  "request_id": "req_abc123",
  "request_summary": "用户问候，长度32字符",
  "response_status": "success",
  "response_tokens": 128,
  "latency_ms": 856,
  "error": null
}
```

#### 1.5.2 日志级别规范

| 级别 | 使用场景 |
|------|----------|
| DEBUG | 完整请求/响应内容（脱敏后） |
| INFO | 每次 API 调用摘要 |
| WARNING | 重试、降级、限流触发 |
| ERROR | 调用失败、异常捕获 |

### 1.6 验收指标

| 指标 | 目标值 | 测试方法 |
|------|--------|----------|
| API 调用成功率 | ≥99%（网络正常时） | 100 次连续调用统计 |
| 平均响应延迟 | ≤800ms | 排除网络异常样本 |
| 密钥加载成功 | 100% | .env 存在时必须成功 |
| 日志完整性 | 100% | 每次调用必须有日志记录 |
| 上下文保持准确性 | 100% | 多轮对话验证上下文连贯 |

---

## 模块二：本地 GPU 模块规格

### 2.1 核心标准

| 模块 | 模型 | 用途 |
|------|------|------|
| ASR | Whisper-tiny | 语音识别 |
| TTS | VITS-small / EdgeTTS | 语音合成 |
| THG | SadTalker-lite | 数字人头像生成 |

**全局约束**:
- 显存总占用 ≤5.5GB
- 全局启用 FP16 量化
- 单用户单任务运行

### 2.2 ASR 模块（Whisper-tiny）

#### 2.2.1 技术参数

| 参数 | 值 | 说明 |
|------|-----|------|
| 模型名称 | whisper-tiny | OpenAI Whisper 最小版本 |
| 模型大小 | ~39MB | 参数量约 39M |
| 量化方式 | FP16 | 半精度浮点 |
| 显存占用 | ≤500MB | 推理时峰值 |
| 输入格式 | 16kHz mono WAV/PCM | 单声道音频 |
| 输出格式 | UTF-8 文本 | 识别结果 |
| 语言 | zh (中文) | 固定中文识别 |
| 最大音频长度 | 30s | 超长音频需分段 |

#### 2.2.2 加载/释放规则

| 规则 | 说明 |
|------|------|
| 加载时机 | 首次语音输入时懒加载 |
| 释放时机 | 空闲 60s 后自动释放 |
| 释放方式 | 调用 `torch.cuda.empty_cache()` |
| 重载策略 | 再次需要时重新加载 |

### 2.3 TTS 模块（VITS-small / EdgeTTS）

#### 2.3.1 技术参数（VITS-small - 本地模式）

| 参数 | 值 | 说明 |
|------|-----|------|
| 模型名称 | vits-small-zh | 中文小型 VITS |
| 模型大小 | ~50MB | 轻量版 |
| 量化方式 | FP16 | 半精度浮点 |
| 显存占用 | ≤600MB | 推理时峰值 |
| 输入格式 | UTF-8 文本 | 待合成文本 |
| 输出格式 | 22050Hz mono WAV | 单声道音频 |
| 最大文本长度 | 500 字符 | 超长文本需分段 |
| 采样率 | 22050Hz | 输出音频采样率 |

#### 2.3.2 技术参数（EdgeTTS - 在线备选）

| 参数 | 值 | 说明 |
|------|-----|------|
| 服务类型 | Microsoft Edge TTS | 在线服务 |
| 显存占用 | 0MB | 无本地 GPU 占用 |
| 默认语音 | zh-CN-XiaoxiaoNeural | 中文女声 |
| 输出格式 | MP3/WAV | 可配置 |
| 网络要求 | 必须联网 | 离线不可用 |

#### 2.3.3 加载/释放规则（VITS-small）

| 规则 | 说明 |
|------|------|
| 加载时机 | 首次 TTS 请求时懒加载 |
| 释放时机 | 空闲 60s 后自动释放 |
| 释放方式 | 模型卸载 + `torch.cuda.empty_cache()` |
| 降级策略 | VITS 加载失败时切换 EdgeTTS |

### 2.4 THG 模块（SadTalker-lite）

#### 2.4.1 技术参数

| 参数 | 值 | 说明 |
|------|-----|------|
| 模型名称 | SadTalker-lite | 轻量版数字人生成 |
| 模型大小 | ~200MB | 含所有子模型 |
| 量化方式 | FP16 | 半精度浮点 |
| 显存占用 | ≤3.5GB | 推理时峰值（最大模块） |
| 输入-图像 | 256×256 PNG/JPG | 人脸正面照 |
| 输入-音频 | 16kHz mono WAV | TTS 输出音频 |
| 输出格式 | MP4 (H.264) | 带音频的视频 |
| 输出分辨率 | 480p (默认) / 720p | 可配置 |
| 输出帧率 | 25fps | 固定帧率 |

#### 2.4.2 子模块显存分布

| 子模块 | 显存占用 | 说明 |
|--------|----------|------|
| Face Detection | ~200MB | 人脸检测 |
| Face Parsing | ~300MB | 人脸解析 |
| Audio2Pose | ~500MB | 音频驱动姿态 |
| Pose2Face | ~2.0GB | 姿态渲染人脸 |
| Face Enhancement | 禁用 | 节省显存 |

#### 2.4.3 加载/释放规则

| 规则 | 说明 |
|------|------|
| 加载时机 | 首次视频生成请求时懒加载 |
| 释放时机 | 视频生成完成后立即释放 |
| 释放方式 | 逐子模块卸载 + `torch.cuda.empty_cache()` |
| 分辨率切换 | 720p 模式需确认显存余量 ≥500MB |

### 2.5 显存预算分配

| 模块 | 单独占用 | 并行占用 | 说明 |
|------|----------|----------|------|
| 系统基础 | 300MB | 300MB | CUDA 运行时 |
| Whisper-tiny | 500MB | - | 与 THG 不并行 |
| VITS-small | 600MB | - | 与 THG 不并行 |
| SadTalker-lite | 3500MB | 3500MB | 最大占用模块 |
| **预留缓冲** | 500MB | 500MB | 防溢出 |
| **总计上限** | - | **5500MB** | 严格不超过 |

### 2.6 验收指标

| 指标 | 目标值 | 测试方法 |
|------|--------|----------|
| ASR 识别准确率 | ≥90%（标准普通话） | 100 条标准语音测试 |
| TTS 生成延迟 | ≤500ms（50字） | 计时测试 |
| THG 480p 帧率 | ≥20fps | 实时帧率监控 |
| THG 720p 帧率 | ≥15fps | 实时帧率监控 |
| 显存峰值 | ≤5.5GB | nvidia-smi 监控 |
| 模块释放成功率 | 100% | 显存监控验证 |

---

## 模块三：模块联动逻辑规格

### 3.1 核心标准

**执行模式**: 串行流水线（非并行）
**数据流向**: ASR → Qwen API → TTS → THG → 输出

### 3.2 数据格式定义

#### 3.2.1 ASR 输出 / Qwen API 输入

```python
@dataclass
class ASROutput:
    text: str              # 识别文本，UTF-8 编码
    confidence: float      # 置信度 0.0-1.0
    duration_ms: int       # 音频时长（毫秒）
    timestamp: str         # ISO 8601 格式时间戳
```

#### 3.2.2 Qwen API 输出 / TTS 输入

```python
@dataclass
class LLMOutput:
    text: str              # 回复文本，UTF-8 编码
    tokens_used: int       # 消耗的 token 数
    latency_ms: int        # API 响应延迟
    request_id: str        # 请求追踪 ID
```

#### 3.2.3 TTS 输出 / THG 输入

```python
@dataclass
class TTSOutput:
    audio_path: str        # 临时音频文件路径
    audio_format: str      # "wav" 固定
    sample_rate: int       # 22050 固定
    duration_ms: int       # 音频时长
    text_length: int       # 原文本字符数
```

#### 3.2.4 THG 输出 / 最终输出

```python
@dataclass
class THGOutput:
    video_path: str        # 输出视频文件路径
    video_format: str      # "mp4" 固定
    resolution: str        # "480p" 或 "720p"
    fps: int               # 25 固定
    duration_ms: int       # 视频时长
```

### 3.3 串行执行流程

```
┌─────────────────────────────────────────────────────────────┐
│                    用户输入                                   │
│            (语音 或 文本)                                     │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│ [阶段1] ASR 语音识别 (若为语音输入)                           │
│ - 输入: 16kHz mono WAV                                       │
│ - 输出: ASROutput                                            │
│ - 超时: 10s                                                  │
│ - 失败兜底: 提示用户改用文本输入                               │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│ [阶段2] Qwen API 对话生成                                    │
│ - 输入: 用户文本 + 历史上下文                                 │
│ - 输出: LLMOutput                                            │
│ - 超时: 30s                                                  │
│ - 失败兜底: 返回预设回复「抱歉，我暂时无法回答」                │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│ [阶段3] TTS 语音合成                                         │
│ - 输入: LLM 回复文本                                         │
│ - 输出: TTSOutput                                            │
│ - 超时: 15s                                                  │
│ - 失败兜底: 跳过音频，仅返回文本回复                           │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│ [阶段4] THG 数字人视频生成                                    │
│ - 输入: 音频文件 + 人脸图片                                   │
│ - 输出: THGOutput                                            │
│ - 超时: 60s                                                  │
│ - 失败兜底: 跳过视频，仅返回音频回复                           │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│                    最终输出                                   │
│         (视频 / 音频 / 文本 - 按可用性降级)                   │
└─────────────────────────────────────────────────────────────┘
```

### 3.4 异常联动兜底逻辑

#### 3.4.1 异常传播规则

| 上游异常 | 下游处理 | 最终输出 |
|----------|----------|----------|
| ASR 超时/失败 | 终止流水线 | 提示文本输入 |
| API 超时 | 终止后续模块 | 返回预设文本 |
| API 失败 | 终止后续模块 | 返回错误提示 |
| TTS 超时/失败 | 跳过 THG | 返回文本回复 |
| THG 超时/失败 | 降级输出 | 返回音频回复 |

#### 3.4.2 超时配置

| 阶段 | 超时时间 | 超时动作 |
|------|----------|----------|
| ASR | 10s | 中断识别，提示重试 |
| Qwen API | 30s | 中断请求，返回兜底文案 |
| TTS | 15s | 中断合成，降级为文本 |
| THG | 60s | 中断生成，降级为音频 |
| **端到端总计** | **90s** | 强制终止，返回超时错误 |

#### 3.4.3 显存保护联动

```python
# 伪代码：显存保护逻辑
def check_vram_before_stage(stage_name: str, required_mb: int) -> bool:
    """阶段执行前检查显存"""
    available = get_available_vram_mb()
    if available < required_mb + 500:  # 预留 500MB 缓冲
        logger.warning(f"{stage_name} 显存不足: 可用 {available}MB, 需要 {required_mb}MB")
        trigger_vram_cleanup()  # 触发显存清理
        available = get_available_vram_mb()
        if available < required_mb + 500:
            return False
    return True
```

### 3.5 验收指标

| 指标 | 目标值 | 测试方法 |
|------|--------|----------|
| 端到端延迟（480p） | ≤1500ms | 计时测试（不含 THG 渲染） |
| 端到端延迟（含 THG） | ≤60s | 完整流程计时 |
| 异常捕获率 | 100% | 故障注入测试 |
| 降级成功率 | 100% | 模拟各阶段故障 |
| 数据格式一致性 | 100% | 接口测试验证 |

---

## 模块四：Debian 12 系统环境规格

### 4.1 核心标准

| 组件 | 版本要求 | 说明 |
|------|----------|------|
| 操作系统 | Debian 12 Bookworm | 64-bit |
| 内核版本 | ≥6.1 | Debian 12 默认内核 |
| Python | 3.10.x | 项目主版本 |
| NVIDIA 驱动 | ≥525.60.13 | 支持 CUDA 11.8+ |
| CUDA | 11.8 | 本地 GPU 加速 |
| cuDNN | 8.6.0 | 深度学习加速 |

### 4.2 NVIDIA 驱动/CUDA 安装规格

#### 4.2.1 驱动版本要求

| 组件 | 最低版本 | 推荐版本 | 安装方式 |
|------|----------|----------|----------|
| NVIDIA 驱动 | 525.60.13 | 535.154.05 | apt (non-free) |
| CUDA Toolkit | 11.8.0 | 11.8.0 | runfile 或 apt |
| cuDNN | 8.6.0 | 8.9.7 | tar 解压安装 |

#### 4.2.2 安装命令序列

```bash
# 1. 添加 non-free 仓库
sudo apt update
sudo apt install -y software-properties-common
sudo add-apt-repository contrib non-free-firmware

# 2. 安装 NVIDIA 驱动
sudo apt update
sudo apt install -y nvidia-driver

# 3. 重启并验证
sudo reboot
nvidia-smi  # 应显示 GPU 信息

# 4. 安装 CUDA 11.8 (推荐 runfile 方式)
wget https://developer.download.nvidia.com/compute/cuda/11.8.0/local_installers/cuda_11.8.0_520.61.05_linux.run
sudo sh cuda_11.8.0_520.61.05_linux.run --toolkit --silent --override

# 5. 配置环境变量 (添加到 ~/.bashrc)
export PATH=/usr/local/cuda-11.8/bin:$PATH
export LD_LIBRARY_PATH=/usr/local/cuda-11.8/lib64:$LD_LIBRARY_PATH

# 6. 验证 CUDA
nvcc --version  # 应显示 CUDA 11.8
```

### 4.3 Python 虚拟环境规格

#### 4.3.1 环境配置

| 配置项 | 值 | 说明 |
|--------|-----|------|
| 环境管理工具 | venv (优先) / conda | 轻量优先 |
| Python 版本 | 3.10.x | 必须精确匹配 |
| 环境目录 | `./venv` 或 `~/.conda/envs/linly` | 项目隔离 |
| pip 版本 | ≥23.0 | 支持新特性 |

#### 4.3.2 环境创建命令

```bash
# 方式一：venv（推荐）
python3.10 -m venv venv
source venv/bin/activate
pip install --upgrade pip setuptools wheel

# 方式二：conda
conda create -n linly python=3.10 -y
conda activate linly
pip install --upgrade pip setuptools wheel
```

### 4.4 依赖管理标准

#### 4.4.1 核心依赖包版本

**必须添加到 `requirements_mvp.txt`**:

```txt
# ========== Qwen API 依赖 ==========
dashscope>=1.14.0,<2.0.0
python-dotenv>=1.0.0,<2.0.0

# ========== 深度学习框架 ==========
torch==2.0.1+cu118
torchaudio==2.0.2+cu118
torchvision==0.15.2+cu118

# ========== ASR 依赖 (Whisper-tiny) ==========
openai-whisper>=20231117
# 或使用 faster-whisper 加速版
# faster-whisper>=0.10.0

# ========== TTS 依赖 ==========
edge-tts>=6.1.9
# VITS 依赖（可选本地 TTS）
# scipy>=1.11.0
# librosa>=0.10.0

# ========== THG 依赖 (SadTalker) ==========
face-alignment>=1.3.5
dlib>=19.24.0
imageio>=2.31.0
imageio-ffmpeg>=0.4.8
numpy>=1.24.0,<2.0.0
opencv-python>=4.8.0
Pillow>=10.0.0
scikit-image>=0.21.0
scipy>=1.11.0
tqdm>=4.65.0

# ========== Web 框架 ==========
gradio>=4.0.0,<5.0.0
fastapi>=0.104.0
uvicorn>=0.24.0

# ========== 工具库 ==========
pyyaml>=6.0.1
requests>=2.31.0
aiohttp>=3.9.0

# ========== 显存监控 ==========
gpustat>=1.1.1
pynvml>=11.5.0
```

#### 4.4.2 依赖安装命令

```bash
# 激活虚拟环境
source venv/bin/activate

# 安装 PyTorch (CUDA 11.8 版本)
pip install torch==2.0.1+cu118 torchaudio==2.0.2+cu118 torchvision==0.15.2+cu118 \
    --index-url https://download.pytorch.org/whl/cu118

# 安装项目依赖
pip install -r requirements_mvp.txt

# 验证安装
python -c "import torch; print(f'PyTorch: {torch.__version__}, CUDA: {torch.cuda.is_available()}')"
python -c "import dashscope; print(f'DashScope: {dashscope.__version__}')"
```

#### 4.4.3 依赖更新规范

```bash
# 查看过时依赖
pip list --outdated

# 更新单个依赖（需测试兼容性）
pip install --upgrade <package_name>

# 锁定当前版本
pip freeze > requirements_lock.txt

# 从锁定文件安装（生产环境）
pip install -r requirements_lock.txt
```

### 4.5 显存监控工具

#### 4.5.1 工具选型

| 工具 | 用途 | 安装方式 |
|------|------|----------|
| nvidia-smi | 系统级监控 | 随驱动安装 |
| gpustat | 命令行实时监控 | pip install gpustat |
| pynvml | Python 编程接口 | pip install pynvml |

#### 4.5.2 监控脚本示例

```python
# vram_monitor.py - 显存监控模块
import pynvml
from typing import Tuple

def init_nvml():
    """初始化 NVML"""
    pynvml.nvmlInit()

def get_vram_usage() -> Tuple[int, int, int]:
    """获取显存使用情况 (已用MB, 总量MB, 可用MB)"""
    handle = pynvml.nvmlDeviceGetHandleByIndex(0)
    info = pynvml.nvmlDeviceGetMemoryInfo(handle)
    used_mb = info.used // (1024 * 1024)
    total_mb = info.total // (1024 * 1024)
    free_mb = info.free // (1024 * 1024)
    return used_mb, total_mb, free_mb

def check_vram_threshold(threshold_mb: int = 5500) -> bool:
    """检查显存是否超过阈值"""
    used, total, free = get_vram_usage()
    return used <= threshold_mb

def shutdown_nvml():
    """关闭 NVML"""
    pynvml.nvmlShutdown()
```

### 4.6 验收指标

| 指标 | 目标值 | 测试方法 |
|------|--------|----------|
| NVIDIA 驱动加载 | 成功 | nvidia-smi 输出正常 |
| CUDA 可用 | True | torch.cuda.is_available() |
| Python 版本 | 3.10.x | python --version |
| dashscope 安装 | 成功 | import dashscope |
| 显存识别 | 6GB (6144MB) | nvidia-smi 显示 |
| 虚拟环境隔离 | 成功 | which python 指向 venv |

---

## 模块五：代码架构规格

### 5.1 核心标准

| 标准项 | 要求 |
|--------|------|
| 代码规范 | PEP 8 |
| 类型注解 | 必须使用 typing |
| 文档字符串 | Google 风格 docstring |
| 模块化程度 | 高内聚低耦合 |
| 复用原则 | 最大化复用 Linly-Talker 原有代码 |

### 5.2 目录结构规格

```
Linly-Talker/
├── .env.example              # 环境变量示例文件
├── .env                      # 环境变量文件（不提交）
├── .gitignore                # Git 忽略配置
├── requirements_mvp.txt      # MVP 依赖清单
├── requirements_lock.txt     # 锁定版本依赖
│
├── config/                   # 配置文件目录
│   ├── __init__.py
│   ├── api_config.yaml       # API 参数配置
│   ├── module_config.yaml    # 本地模块参数配置
│   ├── vram_config.yaml      # 显存参数配置
│   └── logging_config.yaml   # 日志配置
│
├── LLM/                      # 大语言模型模块
│   ├── __init__.py
│   ├── base.py               # LLM 基类接口
│   ├── qwen_api.py           # Qwen API 实现 (新增)
│   └── ...                   # 原有 LLM 实现
│
├── ASR/                      # 语音识别模块
│   ├── __init__.py
│   ├── base.py               # ASR 基类接口
│   ├── whisper_tiny.py       # Whisper-tiny 实现
│   └── ...
│
├── TTS/                      # 语音合成模块
│   ├── __init__.py
│   ├── base.py               # TTS 基类接口
│   ├── vits_small.py         # VITS-small 实现
│   ├── edge_tts.py           # EdgeTTS 实现
│   └── ...
│
├── TFG/                      # 数字人生成模块
│   ├── __init__.py
│   ├── base.py               # THG 基类接口
│   ├── sadtalker_lite.py     # SadTalker-lite 实现
│   └── ...
│
├── core/                     # 核心模块 (新增)
│   ├── __init__.py
│   ├── pipeline.py           # 流水线调度器
│   ├── vram_manager.py       # 显存管理器
│   ├── config_loader.py      # 配置加载器
│   └── exceptions.py         # 自定义异常
│
├── utils/                    # 工具模块
│   ├── __init__.py
│   ├── logger.py             # 日志工具
│   ├── env_loader.py         # 环境变量加载 (新增)
│   └── ...
│
├── api/                      # FastAPI 接口
│   ├── __init__.py
│   ├── routes.py
│   └── ...
│
├── webui.py                  # Gradio WebUI 入口
├── configs.py                # 中央配置 (保留兼容)
└── app.py                    # 应用入口
```

### 5.3 核心类接口规格

#### 5.3.1 LLM 基类接口

```python
# LLM/base.py
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class Message:
    role: str      # "user" | "assistant" | "system"
    content: str

@dataclass
class LLMResponse:
    text: str
    tokens_used: int
    latency_ms: int
    request_id: str
    success: bool
    error: Optional[str] = None

class BaseLLM(ABC):
    """LLM 模块基类接口"""

    @abstractmethod
    def chat(self,
             messages: List[Message],
             **kwargs) -> LLMResponse:
        """
        执行对话推理

        Args:
            messages: 对话历史列表
            **kwargs: 额外参数（temperature, max_tokens 等）

        Returns:
            LLMResponse: 响应结果
        """
        pass

    @abstractmethod
    def clear_history(self) -> None:
        """清空对话历史"""
        pass
```

#### 5.3.2 Qwen API 实现规格

```python
# LLM/qwen_api.py
import os
import time
import logging
from typing import List, Optional
from dotenv import load_dotenv
import dashscope
from dashscope import Generation

from .base import BaseLLM, Message, LLMResponse

logger = logging.getLogger(__name__)

class QwenAPI(BaseLLM):
    """
    通义千问 API 实现

    遵循宪法规范：
    - 通过环境变量管理 API 密钥
    - 支持上下文管理
    - 完善的容错处理
    - 详细的日志记录
    """

    def __init__(self,
                 model: str = "qwen-turbo",
                 max_tokens: int = 512,
                 temperature: float = 0.7,
                 timeout: int = 30,
                 max_history_rounds: int = 5):
        """
        初始化 Qwen API 客户端

        Args:
            model: 模型名称，默认 qwen-turbo（轻量版）
            max_tokens: 最大生成 token 数
            temperature: 生成温度
            timeout: 请求超时时间（秒）
            max_history_rounds: 保留的历史对话轮数
        """
        # 加载环境变量
        load_dotenv()

        # 获取 API 密钥
        api_key = os.getenv("DASHSCOPE_API_KEY")
        if not api_key:
            raise ValueError(
                "DASHSCOPE_API_KEY 环境变量未设置。\n"
                "请创建 .env 文件并添加: DASHSCOPE_API_KEY=your-key"
            )

        # 设置 API 密钥
        dashscope.api_key = api_key

        # 保存配置
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.timeout = timeout
        self.max_history_rounds = max_history_rounds

        # 对话历史
        self._history: List[Message] = []

        logger.info(f"QwenAPI 初始化完成: model={model}, max_history={max_history_rounds}")

    def chat(self,
             messages: List[Message],
             **kwargs) -> LLMResponse:
        """执行对话推理"""
        start_time = time.time()
        request_id = f"req_{int(start_time * 1000)}"

        try:
            # 构建消息列表
            api_messages = [
                {"role": m.role, "content": m.content}
                for m in messages
            ]

            # 调用 API
            response = Generation.call(
                model=self.model,
                messages=api_messages,
                max_tokens=kwargs.get("max_tokens", self.max_tokens),
                temperature=kwargs.get("temperature", self.temperature),
                result_format="message"
            )

            latency_ms = int((time.time() - start_time) * 1000)

            # 处理响应
            if response.status_code == 200:
                text = response.output.choices[0].message.content
                tokens = response.usage.total_tokens

                logger.info(
                    f"API 调用成功: request_id={request_id}, "
                    f"tokens={tokens}, latency={latency_ms}ms"
                )

                return LLMResponse(
                    text=text,
                    tokens_used=tokens,
                    latency_ms=latency_ms,
                    request_id=request_id,
                    success=True
                )
            else:
                error_msg = f"API 错误: {response.code} - {response.message}"
                logger.error(f"{error_msg}, request_id={request_id}")

                return LLMResponse(
                    text="",
                    tokens_used=0,
                    latency_ms=latency_ms,
                    request_id=request_id,
                    success=False,
                    error=error_msg
                )

        except Exception as e:
            latency_ms = int((time.time() - start_time) * 1000)
            error_msg = f"调用异常: {str(e)}"
            logger.exception(f"{error_msg}, request_id={request_id}")

            return LLMResponse(
                text="",
                tokens_used=0,
                latency_ms=latency_ms,
                request_id=request_id,
                success=False,
                error=error_msg
            )

    def clear_history(self) -> None:
        """清空对话历史"""
        self._history.clear()
        logger.info("对话历史已清空")
```

### 5.4 配置文件规格

#### 5.4.1 API 配置 (config/api_config.yaml)

```yaml
# Qwen API 配置
qwen:
  model: "qwen-turbo"           # 模型名称
  max_tokens: 512               # 最大生成 token
  temperature: 0.7              # 生成温度
  top_p: 0.8                    # 核采样参数
  timeout: 30                   # 超时时间（秒）
  retry_count: 3                # 重试次数
  retry_delay: 1.0              # 重试间隔（秒）

# 上下文管理
context:
  max_history_rounds: 5         # 保留历史轮数
  max_context_tokens: 2048      # 上下文最大 token
  truncation_strategy: "oldest_first"

# 频率控制
rate_limit:
  min_request_interval: 0.5     # 最小请求间隔（秒）
  max_requests_per_minute: 60   # 每分钟最大请求数
```

#### 5.4.2 显存配置 (config/vram_config.yaml)

```yaml
# 显存管理配置
vram:
  total_limit_mb: 5500          # 总显存上限 (MB)
  buffer_mb: 500                # 预留缓冲 (MB)
  warning_threshold: 0.85       # 警告阈值 (85%)
  critical_threshold: 0.95      # 临界阈值 (95%)

# 模块显存预算
modules:
  asr:
    name: "whisper-tiny"
    budget_mb: 500
    auto_release: true
    release_timeout: 60         # 空闲释放时间（秒）

  tts:
    name: "vits-small"
    budget_mb: 600
    auto_release: true
    release_timeout: 60

  thg:
    name: "sadtalker-lite"
    budget_mb: 3500
    auto_release: true
    release_timeout: 0          # 立即释放

# 监控配置
monitoring:
  enabled: true
  interval: 5                   # 监控间隔（秒）
  log_level: "INFO"
```

### 5.5 验收指标

| 指标 | 目标值 | 测试方法 |
|------|--------|----------|
| PEP 8 合规 | 0 错误 | flake8 检查 |
| 类型注解覆盖 | ≥90% | mypy 检查 |
| 文档注释覆盖 | 100%（公开接口） | pydocstyle 检查 |
| 配置文件加载成功 | 100% | 单元测试 |
| 模块接口兼容 | 100% | 集成测试 |

---

## 模块六：性能/稳定性验收规格

### 6.1 核心标准

| 类别 | 标准 |
|------|------|
| 测试环境 | GTX 1660 Ti 6GB + Debian 12 |
| 测试工具 | pytest + 自定义脚本 |
| 测试覆盖 | 性能 + 稳定性 + 压力 |

### 6.2 性能验收指标

#### 6.2.1 响应时间指标

| 测试项 | 目标值 | P95 目标 | 测试方法 |
|--------|--------|----------|----------|
| ASR 识别 (5s 音频) | ≤1000ms | ≤1500ms | 100 次测试取统计 |
| Qwen API 响应 | ≤800ms | ≤1200ms | 100 次测试取统计 |
| TTS 合成 (50字) | ≤500ms | ≤800ms | 100 次测试取统计 |
| THG 生成 (480p, 5s) | ≤30s | ≤45s | 20 次测试取统计 |
| 端到端（不含 THG） | ≤1500ms | ≤2000ms | 50 次测试取统计 |

#### 6.2.2 帧率指标

| 测试项 | 目标值 | 最低值 | 测试方法 |
|--------|--------|--------|----------|
| THG 480p 渲染帧率 | ≥20fps | ≥15fps | 平均帧率统计 |
| THG 720p 渲染帧率 | ≥15fps | ≥10fps | 平均帧率统计 |

#### 6.2.3 资源占用指标

| 测试项 | 目标值 | 上限 | 测试方法 |
|--------|--------|------|----------|
| 显存峰值 | ≤5.0GB | 5.5GB | nvidia-smi 监控 |
| 内存占用 | ≤8GB | 16GB | 系统监控 |
| CPU 峰值 | ≤80% | 100% | top/htop 监控 |

### 6.3 稳定性验收指标

#### 6.3.1 连续运行测试

| 测试项 | 测试时长 | 通过标准 |
|--------|----------|----------|
| 连续对话 | 30 分钟 | 无崩溃、无卡死 |
| 连续对话 | 2 小时 | 无显存泄漏（波动 ≤200MB） |
| 连续对话 | 8 小时 | 无内存泄漏（波动 ≤500MB） |

#### 6.3.2 异常恢复测试

| 测试场景 | 预期行为 | 通过标准 |
|----------|----------|----------|
| API 网络断开 | 返回兜底响应 | 不崩溃，3s 内响应 |
| API 超时 (30s) | 触发超时处理 | 正确返回超时错误 |
| 显存超限 | 触发清理 | 自动恢复，不崩溃 |
| 模型文件缺失 | 明确错误提示 | 不崩溃，提示下载 |
| 音频格式错误 | 明确错误提示 | 不崩溃，提示格式 |

#### 6.3.3 并发/边界测试

| 测试场景 | 预期行为 | 通过标准 |
|----------|----------|----------|
| 快速连续请求 (10次/s) | 队列处理 | 不丢失请求 |
| 超长文本输入 (5000字) | 截断处理 | 不崩溃，提示截断 |
| 空输入 | 友好提示 | 不崩溃，提示输入 |
| 特殊字符输入 | 正常处理 | 不崩溃，正常响应 |

### 6.4 验收测试脚本

#### 6.4.1 性能测试脚本

```python
# tests/test_performance.py
import time
import statistics
from typing import List

def test_api_latency(client, iterations: int = 100) -> dict:
    """测试 API 响应延迟"""
    latencies: List[float] = []

    for i in range(iterations):
        start = time.time()
        response = client.chat("你好")
        latency = (time.time() - start) * 1000
        latencies.append(latency)

    return {
        "mean": statistics.mean(latencies),
        "median": statistics.median(latencies),
        "p95": sorted(latencies)[int(iterations * 0.95)],
        "max": max(latencies),
        "min": min(latencies)
    }

def test_vram_usage() -> dict:
    """测试显存使用"""
    import pynvml
    pynvml.nvmlInit()
    handle = pynvml.nvmlDeviceGetHandleByIndex(0)

    # 各阶段显存记录
    stages = {}

    # 基准
    info = pynvml.nvmlDeviceGetMemoryInfo(handle)
    stages["baseline"] = info.used // (1024 * 1024)

    # 加载 ASR
    # ... 加载模型
    info = pynvml.nvmlDeviceGetMemoryInfo(handle)
    stages["asr_loaded"] = info.used // (1024 * 1024)

    # 继续其他模块...

    pynvml.nvmlShutdown()
    return stages
```

#### 6.4.2 稳定性测试脚本

```python
# tests/test_stability.py
import time
import logging

def test_continuous_run(client, duration_minutes: int = 30):
    """连续运行测试"""
    start_time = time.time()
    end_time = start_time + duration_minutes * 60

    request_count = 0
    error_count = 0

    while time.time() < end_time:
        try:
            response = client.chat("测试消息")
            request_count += 1

            if not response.success:
                error_count += 1
                logging.warning(f"请求失败: {response.error}")

            time.sleep(2)  # 每 2 秒一次请求

        except Exception as e:
            error_count += 1
            logging.error(f"异常: {e}")

    return {
        "duration_minutes": duration_minutes,
        "total_requests": request_count,
        "errors": error_count,
        "success_rate": (request_count - error_count) / request_count * 100
    }
```

### 6.5 验收检查清单

```markdown
## 性能验收检查清单

### 响应时间 ✓/✗
- [ ] ASR 识别 ≤1000ms (P50)
- [ ] Qwen API 响应 ≤800ms (P50)
- [ ] TTS 合成 ≤500ms (P50)
- [ ] 端到端 ≤1500ms (P50)

### 帧率 ✓/✗
- [ ] THG 480p ≥20fps
- [ ] THG 720p ≥15fps

### 资源占用 ✓/✗
- [ ] 显存峰值 ≤5.5GB
- [ ] 无显存溢出

### 稳定性 ✓/✗
- [ ] 连续运行 30 分钟无崩溃
- [ ] API 异常正确兜底
- [ ] 显存自动释放正常
- [ ] 日志记录完整

### 签字确认
- 测试人员: ___________
- 测试日期: ___________
- 测试环境: GTX 1660 Ti 6GB / Debian 12
```

---

## 附录

### 附录 A：快速验证命令

```bash
# 1. 验证环境
nvidia-smi
python --version
python -c "import torch; print(torch.cuda.is_available())"
python -c "import dashscope; print(dashscope.__version__)"

# 2. 验证配置
cat .env | grep -v "^#" | grep -v "^$"
python -c "from dotenv import load_dotenv; import os; load_dotenv(); print(os.getenv('DASHSCOPE_API_KEY')[:8] + '...')"

# 3. 验证 API 连接
python -c "
from LLM.qwen_api import QwenAPI
client = QwenAPI()
from LLM.base import Message
resp = client.chat([Message(role='user', content='你好')])
print(f'Success: {resp.success}, Text: {resp.text[:50]}...')
"

# 4. 显存监控
watch -n 1 nvidia-smi
# 或
gpustat -i 1
```

### 附录 B：常见问题速查

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| DASHSCOPE_API_KEY not found | .env 文件不存在或格式错误 | 复制 .env.example 为 .env 并填入密钥 |
| CUDA out of memory | 显存超限 | 检查模型选择，确保使用轻量版 |
| Module not found: dashscope | 依赖未安装 | pip install dashscope |
| API timeout | 网络问题或服务繁忙 | 检查网络，稍后重试 |
| Rate limit exceeded | 请求过于频繁 | 降低请求频率，等待限额重置 |

---

**文档版本**: 1.0.0
**最后更新**: 2026-01-29
**关联宪法**: v2.0.0
