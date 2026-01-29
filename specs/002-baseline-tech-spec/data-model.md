# 数据模型: Linly-Talker 基线实现

**功能**: 002-baseline-tech-spec | **日期**: 2026-01-29

## 1. 核心数据类型

### Message (对话消息)
```python
@dataclass
class Message:
    role: Literal["user", "assistant", "system"]
    content: str
    timestamp: str = ""
```

### LLMResponse (LLM响应)
```python
@dataclass
class LLMResponse:
    text: str
    tokens_used: int
    latency_ms: int
    request_id: str
    success: bool
    error: Optional[str] = None
```

### ASROutput / TTSOutput / THGOutput
```python
@dataclass
class ASROutput:
    text: str
    confidence: float
    duration_ms: int

@dataclass
class TTSOutput:
    audio_path: str
    sample_rate: int = 22050
    duration_ms: int = 0

@dataclass
class THGOutput:
    video_path: str
    resolution: Literal["480p", "720p"] = "480p"
    fps: int = 25
```

## 2. 流水线数据

### PipelineRequest
```python
@dataclass
class PipelineRequest:
    request_id: str
    input_type: Literal["text", "audio"]
    input_text: Optional[str] = None
    input_audio_path: Optional[str] = None
    avatar_image_path: str = ""
    resolution: Literal["480p", "720p"] = "480p"
```

### PipelineResponse
```python
@dataclass
class PipelineResponse:
    request_id: str
    success: bool
    text_response: str
    audio_path: Optional[str] = None
    video_path: Optional[str] = None
    output_level: Literal["video", "audio", "text"] = "text"
    total_latency_ms: int = 0
    error: Optional[str] = None
```

## 3. 配置数据

### QwenAPIConfig
```python
@dataclass
class QwenAPIConfig:
    model: str = "qwen-turbo"
    max_tokens: int = 512
    temperature: float = 0.7
    timeout: int = 30
    max_history_rounds: int = 5
```

### VRAMConfig
```python
@dataclass
class VRAMConfig:
    total_limit_mb: int = 5500
    buffer_mb: int = 500
    asr_budget_mb: int = 500
    tts_budget_mb: int = 600
    thg_budget_mb: int = 3500
```

## 4. 数据流

```
用户输入 → ASROutput → LLMResponse → TTSOutput → THGOutput → 最终输出
  (音频/文本)   (文本)      (文本)       (音频)      (视频)    (视频/音频/文本)
```
