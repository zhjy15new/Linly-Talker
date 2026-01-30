# Quickstart: Security Framework (MVP)

**Feature**: 003-security-framework
**Date**: 2026-01-30

---

## 1. 快速开始

### 1.1 前置条件

- Linly-Talker 002 MVP 已正常运行
- Python 3.10 环境
- NVIDIA GPU (用于 VRAMGuard)

### 1.2 安装依赖

```bash
# nvidia-ml-py 通常已在 002 中安装，如未安装：
pip install nvidia-ml-py>=11.5.0

# 开发依赖（可选）
pip install pip-audit
```

### 1.3 创建配置文件

```bash
# 创建配置目录（如不存在）
mkdir -p config logs

# 创建安全配置文件
cat > config/security_config.yaml << 'EOF'
security:
  enabled: true

  input_guard:
    enabled: true
    case_insensitive: true
    blacklist: []

  output_sanitizer:
    enabled: true
    mask_phone: true
    mask_id_card: true

  vram_guard:
    enabled: true
    warning_threshold: 0.90
    enable_degradation: true

  temp_cleaner:
    enabled: true
    temp_dir: "temp"
    max_age_seconds: 3600
    interval_seconds: 1800

  security_logger:
    enabled: true
    log_path: "logs/security.log"
    max_bytes: 10485760
    backup_count: 5
EOF
```

### 1.4 基本使用

```python
# 在应用启动时初始化安全模块
from security import SecurityManager, SecurityConfig

# 加载配置
config = SecurityConfig.from_yaml("config/security_config.yaml")

# 初始化安全管理器
security_manager = SecurityManager()
security_manager.initialize(config)

# 应用关闭时
security_manager.shutdown()
```

---

## 2. 组件使用示例

### 2.1 InputGuard - 输入安全检查

```python
from security.input_guard import InputGuard

# 创建实例
guard = InputGuard()

# 检查输入
result = guard.check("你好，请问今天天气如何？")
print(result.is_safe)  # True

# 检测 XSS 攻击
result = guard.check("<script>alert('xss')</script>")
print(result.is_safe)  # False
print(result.reason)   # "检测到 XSS 攻击模式"
print(result.attack_type)  # AttackType.XSS

# 添加自定义黑名单
guard.add_blacklist(["敏感词1", "敏感词2"])
```

### 2.2 OutputSanitizer - 输出脱敏

```python
from security.output_sanitizer import OutputSanitizer

# 创建实例
sanitizer = OutputSanitizer()

# 脱敏手机号
text = "我的电话是13812345678，请联系我"
result = sanitizer.sanitize(text)
print(result)  # "我的电话是138****5678，请联系我"

# 脱敏身份证
text = "身份证号：110101199001011234"
result = sanitizer.sanitize(text)
print(result)  # "身份证号：110101********1234"

# 获取详细结果
result = sanitizer.sanitize_with_result("电话13812345678")
print(result.replacements)  # 1
print(result.sanitize_time_ms)  # 0.05
```

### 2.3 VRAMGuard - 显存监控

```python
from security.vram_guard import VRAMGuard

# 创建实例
vram_guard = VRAMGuard()

# 获取当前状态
status = vram_guard.get_status()
print(f"显存使用: {status.used_mb}MB / {status.total_mb}MB")
print(f"使用率: {status.usage_percent * 100:.1f}%")

# 操作前检查
is_ok, msg, mode = vram_guard.check_before_operation("video_generation")
if not is_ok:
    print(f"操作被阻止: {msg}")
    print(f"建议降级模式: {mode}")
```

### 2.4 SecurityLogger - 安全日志

```python
from security.security_logger import SecurityLogger
from security.contracts.interfaces import SecurityEvent, SecurityEventType
from datetime import datetime

# 创建实例
logger = SecurityLogger(log_path="logs/security.log")

# 记录被拦截的输入
logger.log_blocked_input(
    input_text="<script>alert('xss')</script>",
    reason="XSS 攻击检测",
    attack_type=AttackType.XSS
)

# 记录显存告警
logger.log_vram_warning(usage_percent=92.5, action="blocked_video_generation")

# 记录自定义事件
event = SecurityEvent(
    timestamp=datetime.now(),
    event_type=SecurityEventType.HISTORY_CLEARED,
    severity="INFO",
    message="用户清除对话历史"
)
logger.log_event(event)
```

### 2.5 TempCleaner - 临时文件清理

```python
from security.temp_cleaner import TempCleaner

# 创建实例
cleaner = TempCleaner(
    temp_dir="temp",
    max_age_seconds=3600,   # 1 小时
    interval_seconds=1800   # 30 分钟
)

# 手动执行一次清理
deleted_count = cleaner.clean_once()
print(f"已删除 {deleted_count} 个过期文件")

# 启动后台清理
cleaner.start_background()

# 检查运行状态
print(cleaner.is_running())  # True

# 停止清理（应用关闭时）
cleaner.stop()
```

---

## 3. 装饰器集成

### 3.1 在 LLM 调用中使用

```python
from security.decorators import secure_llm_call

class QwenAPI:
    @secure_llm_call
    def chat(self, messages, **kwargs):
        # 原有的 API 调用逻辑
        # 装饰器会自动：
        # 1. 检查输入安全性
        # 2. 脱敏输出内容
        pass
```

### 3.2 在视频生成中使用

```python
from security.decorators import vram_protected
import gradio as gr

@vram_protected(threshold=0.90, enable_degradation=True)
def Talker_response(audio, image, ...):
    # 原有的视频生成逻辑
    # 装饰器会自动：
    # 1. 检查显存
    # 2. 触发 gr.Warning 或降级
    pass
```

---

## 4. Gradio 集成

### 4.1 增强清除按钮

```python
import gradio as gr
from security import security_manager

def clear_history_enhanced():
    """增强的历史清理"""
    global history

    # 清空列表
    history.clear()

    # 强制垃圾回收
    import gc
    gc.collect()

    # 记录安全日志
    security_manager.get_security_logger().log_event(
        SecurityEvent(
            timestamp=datetime.now(),
            event_type=SecurityEventType.HISTORY_CLEARED,
            severity="INFO",
            message="对话历史已销毁"
        )
    )

    return [], None

# 绑定到 Gradio 按钮
clear_btn.click(fn=clear_history_enhanced, ...)
```

### 4.2 显存告警弹窗

```python
import gradio as gr
from security.vram_guard import VRAMGuard

vram_guard = VRAMGuard()

def generate_with_vram_check(audio, image, ...):
    # 检查显存
    is_ok, msg, mode = vram_guard.check_before_operation("video_generation")

    if not is_ok:
        gr.Warning(msg)
        if mode == DegradationMode.LOW_RES:
            # 降级到低分辨率
            return generate_low_res(audio, image, ...)
        elif mode == DegradationMode.BLOCKED:
            return None

    # 正常生成
    return generate_normal(audio, image, ...)
```

---

## 5. 安全检查脚本

### 5.1 运行安全检查

```bash
# 赋予执行权限
chmod +x scripts/security-check.sh

# 运行检查
./scripts/security-check.sh
```

### 5.2 预期输出

```
========== Linly-Talker 安全检查 ==========

[1/4] 检查 pip-audit...
  pip-audit 已安装

[2/4] 扫描依赖漏洞...
No known vulnerabilities found

[3/4] 检查 .env 保护...
  .env 已在 .gitignore 中

[4/4] 检查 .env 误提交风险...
  .env 未被 git 跟踪

========== 检查完成 ==========
```

---

## 6. 测试验证

### 6.1 运行安全测试

```bash
# 运行所有安全测试
pytest tests/e2e_security_test.py -v

# 运行特定测试
pytest tests/e2e_security_test.py::test_xss_injection -v
pytest tests/e2e_security_test.py::test_phone_sanitize -v
pytest tests/e2e_security_test.py::test_vram_warning -v
```

### 6.2 手动验证

```python
# 快速验证脚本
from security import SecurityManager, SecurityConfig

# 初始化
config = SecurityConfig()
manager = SecurityManager()
manager.initialize(config)

# 测试输入检查
guard = manager.get_input_guard()
print("XSS 检测:", not guard.check("<script>").is_safe)  # True
print("正常输入:", guard.check("你好").is_safe)  # True

# 测试脱敏
sanitizer = manager.get_output_sanitizer()
print("脱敏结果:", sanitizer.sanitize("电话13812345678"))  # 电话138****5678

# 测试显存
vram = manager.get_vram_guard()
status = vram.get_status()
print(f"显存状态: {status.usage_percent*100:.1f}%")

# 清理
manager.shutdown()
print("验证完成!")
```

---

## 7. 常见问题

### Q1: pynvml 初始化失败

```
错误: pynvml.NVMLError_LibraryNotFound
解决: 确保已安装 NVIDIA 驱动，运行 nvidia-smi 验证
```

### Q2: 日志文件权限问题

```bash
# 确保 logs 目录存在且可写
mkdir -p logs
chmod 755 logs
```

### Q3: 正则误判正常内容

```python
# 添加白名单（待实现）
# 或调整正则模式的严格程度
guard = InputGuard(strict_mode=False)
```

### Q4: 显存监控不准确

```python
# 使用 nvidia-smi 交叉验证
import subprocess
result = subprocess.run(['nvidia-smi'], capture_output=True, text=True)
print(result.stdout)
```

---

## 8. 下一步

1. 运行 `/speckit.tasks` 生成任务列表
2. 按任务顺序实现各组件
3. 运行 `e2e_security_test.py` 验证
4. 集成到 webui.py
