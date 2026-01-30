# Feature Specification: Security Framework (MVP)

**Feature Branch**: `003-security-framework`
**Created**: 2026-01-30
**Status**: Draft
**Constitution Version**: 2.0.0
**Input**: 基于 Linly-Talker 002 MVP 现状，设计轻量级、低侵入的安全防线框架

---

## 文档概述

本规格说明书为 Linly-Talker 项目建立基础安全防线，遵循「左移防御 + 运行时监控」的分层体系。

**核心原则**:
- 轻量级：不引入 Redis、SQL 数据库或复杂中间件
- 低侵入：不重构现有单体架构 (webui.py)
- 装饰器/工具类形式注入安全功能

---

## User Scenarios & Testing

### User Story 1 - 输入安全防护 (Priority: P1)

作为系统运维者，我希望系统能够自动拦截常见的注入攻击（XSS、SQL注入等），防止恶意用户通过输入框攻击系统。

**Why this priority**: 输入是攻击的第一入口，必须首先建立防线。注入攻击是 OWASP Top 10 首位威胁。

**Independent Test**: 可通过发送包含 `<script>` 或 `DROP TABLE` 的输入验证拦截功能，独立于其他安全模块。

**Acceptance Scenarios**:

1. **Given** 用户输入包含 `<script>alert('xss')</script>`, **When** 提交到 LLM 接口, **Then** InputGuard 拦截并返回安全警告，请求不到达 API
2. **Given** 用户输入包含 `'; DROP TABLE users; --`, **When** 提交到 LLM 接口, **Then** InputGuard 拦截并记录安全日志
3. **Given** 用户输入正常对话文本, **When** 提交到 LLM 接口, **Then** 请求正常通过，无延迟增加

---

### User Story 2 - 敏感信息脱敏 (Priority: P1)

作为用户，我希望系统输出中的敏感信息（手机号、身份证号）被自动脱敏，保护我的隐私。

**Why this priority**: 数据泄露是严重的合规风险，输出脱敏是基本的隐私保护措施。

**Independent Test**: 可通过让 LLM 返回包含手机号的文本，验证输出是否被正确脱敏。

**Acceptance Scenarios**:

1. **Given** LLM 输出包含手机号 `13812345678`, **When** 响应返回给用户, **Then** 显示为 `138****5678`
2. **Given** LLM 输出包含身份证号 `110101199001011234`, **When** 响应返回给用户, **Then** 显示为 `110101********1234`
3. **Given** LLM 输出不包含敏感信息, **When** 响应返回给用户, **Then** 输出无变化，无额外延迟

---

### User Story 3 - 显存安全监控 (Priority: P1)

作为用户，我希望在显存不足时系统能提前警告并阻止操作，而不是崩溃。

**Why this priority**: 显存溢出会导致服务不可用，影响用户体验和系统稳定性。

**Independent Test**: 可通过模拟高显存占用场景，验证警告机制是否正常触发。

**Acceptance Scenarios**:

1. **Given** 显存占用 > 90%, **When** 用户请求生成视频, **Then** gr.Warning 弹窗阻断操作，提示用户稍后重试
2. **Given** 显存占用 > 90% 且支持降级, **When** 用户请求生成视频, **Then** 自动回退到 CPU 模式或低分辨率模式
3. **Given** 显存占用 < 90%, **When** 用户请求生成视频, **Then** 正常执行，无额外检查延迟

---

### User Story 4 - API 密钥安全管理 (Priority: P2)

作为开发者，我希望所有 API 密钥从 .env 文件读取，禁止硬编码，防止密钥泄露。

**Why this priority**: 密钥泄露会导致 API 滥用和费用损失，是基本的安全卫生。

**Independent Test**: 可通过代码扫描验证无硬编码密钥，并测试 .env 缺失时的明确错误提示。

**Acceptance Scenarios**:

1. **Given** .env 文件存在且包含有效密钥, **When** 应用启动, **Then** 成功加载密钥，日志不记录明文
2. **Given** .env 文件不存在或密钥缺失, **When** 应用启动, **Then** 抛出明确错误并退出，提示创建 .env
3. **Given** 代码仓库, **When** 执行安全扫描, **Then** 无硬编码密钥被检测到

---

### User Story 5 - 临时文件清理 (Priority: P2)

作为系统运维者，我希望临时音视频文件能自动清理，防止磁盘耗尽。

**Why this priority**: 临时文件堆积会导致磁盘空间耗尽，影响系统运行。

**Independent Test**: 可通过检查 temp/ 目录在一段时间后的文件数量验证清理机制。

**Acceptance Scenarios**:

1. **Given** 应用启动, **When** TempCleaner 初始化, **Then** 清理 temp/ 目录下超过 1 小时的文件
2. **Given** 应用运行中, **When** 每 30 分钟定时触发, **Then** 自动清理过期临时文件
3. **Given** 临时文件正在被使用, **When** 清理触发, **Then** 跳过正在使用的文件，不影响当前操作

---

### User Story 6 - 安全日志记录 (Priority: P2)

作为安全审计员，我希望所有安全事件被记录到独立的 security.log，便于事后分析。

**Why this priority**: 安全日志是事后分析和合规审计的基础。

**Independent Test**: 可通过触发安全事件（如注入拦截）验证日志记录是否完整。

**Acceptance Scenarios**:

1. **Given** InputGuard 拦截一次注入攻击, **When** 事件发生, **Then** security.log 记录时间戳、事件类型、脱敏后的输入摘要
2. **Given** security.log 超过 10MB, **When** 写入新日志, **Then** 自动轮转，保留最近 5 个备份
3. **Given** 任何安全事件, **When** 记录日志, **Then** 严禁记录明文 API Key 和完整对话内容

---

### User Story 7 - 基础限流保护 (Priority: P3)

作为系统运维者，我希望有基础的请求限流，防止资源滥用。

**Why this priority**: 限流是防止 DoS 的基本措施，但针对单用户场景优先级较低。

**Independent Test**: 可通过快速连续发送请求验证限流是否生效。

**Acceptance Scenarios**:

1. **Given** 用户在 1 秒内发送 10 次请求, **When** 超过限流阈值, **Then** 返回 429 状态码和友好提示
2. **Given** 使用 Gradio 界面, **When** 配置 concurrency_limit, **Then** 并发请求被正确队列化

---

### User Story 8 - 对话历史安全清理 (Priority: P3)

作为用户，我希望能一键销毁对话历史，确保隐私。

**Why this priority**: 用户隐私控制权，但 Gradio 已有基础清除功能。

**Independent Test**: 可通过点击清除按钮后检查内存中 history 是否被彻底清空。

**Acceptance Scenarios**:

1. **Given** 用户点击「清除对话」按钮, **When** 触发清理, **Then** 内存中 history 列表被彻底清空
2. **Given** 清理完成, **When** 检查后端状态, **Then** 无残留对话数据

---

### User Story 9 - 依赖漏洞扫描 (Priority: P3)

作为开发者，我希望有自动化脚本扫描依赖漏洞，保障供应链安全。

**Why this priority**: 供应链攻击日益增多，但属于开发流程改进。

**Independent Test**: 可通过运行 security-check.sh 脚本验证扫描功能。

**Acceptance Scenarios**:

1. **Given** 运行 `scripts/security-check.sh`, **When** 执行完成, **Then** 输出依赖漏洞报告
2. **Given** .env 文件存在于 git 暂存区, **When** 执行检查, **Then** 警告 .env 误提交风险

---

### Edge Cases

- 当正则匹配误判正常内容为攻击时，如何处理？（白名单机制）
- 当显存监控模块本身占用资源过多时，如何降级？
- 当 security.log 写入失败（磁盘满）时，如何处理？
- 当多个安全检查同时触发时，优先级如何？

---

## Requirements

### Functional Requirements

#### 模块一：安全架构总览

- **FR-001**: System MUST 实现「左移防御 + 运行时监控」的分层安全体系
- **FR-002**: System MUST 所有安全状态在内存中管理或使用简单文件系统，禁止引入 Redis/SQL/复杂中间件
- **FR-003**: System MUST 所有安全功能以装饰器或工具类形式注入，不修改 webui.py 核心业务逻辑

#### 模块二：输入输出安全

- **FR-010**: System MUST 在 LLM/Qwen.py 调用 API 前，通过 InputGuard 拦截器过滤输入
- **FR-011**: InputGuard MUST 使用正则匹配过滤以下注入攻击模式：
  - XSS: `<script>`, `javascript:`, `onerror=`, `onload=` 等
  - SQL 注入: `DROP TABLE`, `DELETE FROM`, `UPDATE SET`, `INSERT INTO`, `; --` 等
  - 命令注入: `$(`, `` ` ``, `|`, `&&`, `||` 等危险 shell 字符
- **FR-012**: InputGuard MUST 支持关键词黑名单配置（可扩展）
- **FR-013**: System MUST 对 LLM 输出中的手机号进行脱敏，格式: `138****5678`
- **FR-014**: System MUST 对 LLM 输出中的身份证号进行脱敏，格式: `110101********1234`
- **FR-015**: System MUST NOT 引入第二轮 LLM 审核（避免增加延迟）

#### 模块三：API/接口安全

- **FR-020**: System MUST 强制所有外部服务密钥（DashScope, TTS 等）从 .env 读取
- **FR-021**: System MUST 在密钥缺失时启动失败并输出明确错误提示
- **FR-022**: System MUST 实现基础限流，使用 `gr.concurrency_limit` 或内存计数器
- **FR-023**: System MUST 实现 SecurityLogger，将安全事件写入 `logs/security.log`
- **FR-024**: SecurityLogger MUST 支持日志自动轮转（单文件 ≤10MB，保留 5 个备份）
- **FR-025**: SecurityLogger MUST NOT 记录明文 API Key 和完整对话内容

#### 模块四：数据安全

- **FR-030**: System MUST 实现 TempCleaner，在启动时清理 temp/ 目录下超过 1 小时的文件
- **FR-031**: TempCleaner MUST 支持定期清理（建议间隔 30 分钟）
- **FR-032**: System MUST 增强「清除对话」按钮的后端清理逻辑，彻底清空 history 列表
- **FR-033**: System MUST NOT 强制要求 AES 落盘加密（除非用户主动导出）

#### 模块五：依赖与环境安全

- **FR-040**: 开发流程 MUST 引入 pip-audit 进行依赖漏洞扫描
- **FR-041**: System MUST 提供 `scripts/security-check.sh` 脚本
- **FR-042**: security-check.sh MUST 扫描依赖漏洞（pip-audit）
- **FR-043**: security-check.sh MUST 检查 .env 误提交风险（.gitignore 验证）

#### 模块六：运行时安全

- **FR-050**: System MUST 在 Talker_response 生成视频前检查显存余量
- **FR-051**: System MUST 当显存 > 90% 时，通过 `gr.Warning` 弹窗阻断操作
- **FR-052**: System SHOULD 当显存不足时，自动回退到 CPU 模式或低分辨率模式（如果支持）
- **FR-053**: System MUST NOT 使用 Webhook 进行显存告警（简化实现）

---

### Key Entities

- **InputGuard**: 输入安全拦截器，负责过滤注入攻击和黑名单关键词
- **OutputSanitizer**: 输出脱敏处理器，负责敏感信息（手机号、身份证）脱敏
- **SecurityLogger**: 安全日志记录器，负责记录安全事件到 security.log
- **TempCleaner**: 临时文件清理器，负责定期清理过期临时文件
- **VRAMGuard**: 显存监控守卫，负责在操作前检查显存并触发告警/降级

---

## Technical Specifications

### 模块一：安全架构总览

#### 1.1 架构原则

| 原则 | 说明 |
|------|------|
| 左移防御 | 在数据进入系统前进行过滤和验证 |
| 运行时监控 | 实时监控资源使用和异常行为 |
| 最小侵入 | 装饰器/中间件形式，不修改业务代码 |
| 内存优先 | 安全状态存储在内存，日志写入文件 |

#### 1.2 目录结构

```
Linly-Talker/
├── security/                    # 安全模块目录 (新增)
│   ├── __init__.py
│   ├── input_guard.py           # 输入安全拦截器
│   ├── output_sanitizer.py      # 输出脱敏处理器
│   ├── security_logger.py       # 安全日志记录器
│   ├── temp_cleaner.py          # 临时文件清理器
│   ├── vram_guard.py            # 显存监控守卫
│   └── config.py                # 安全配置
├── scripts/
│   └── security-check.sh        # 安全检查脚本
├── logs/
│   └── security.log             # 安全日志文件
└── config/
    └── security_config.yaml     # 安全配置文件
```

---

### 模块二：输入输出安全规格

#### 2.1 InputGuard 规格

```python
# security/input_guard.py
from typing import Tuple, List
import re

class InputGuard:
    """输入安全拦截器"""

    # XSS 攻击模式
    XSS_PATTERNS = [
        r'<script[^>]*>',
        r'javascript:',
        r'on\w+\s*=',
        r'<iframe[^>]*>',
        r'<object[^>]*>',
    ]

    # SQL 注入模式
    SQL_PATTERNS = [
        r'\bDROP\s+TABLE\b',
        r'\bDELETE\s+FROM\b',
        r'\bUPDATE\s+\w+\s+SET\b',
        r'\bINSERT\s+INTO\b',
        r';\s*--',
        r'\bUNION\s+SELECT\b',
    ]

    # 命令注入模式
    CMD_PATTERNS = [
        r'\$\(',
        r'`[^`]+`',
        r'\|\s*\w+',
        r'&&\s*\w+',
        r'\|\|\s*\w+',
    ]

    def __init__(self, blacklist: List[str] = None):
        self.blacklist = blacklist or []
        self._compile_patterns()

    def check(self, text: str) -> Tuple[bool, str]:
        """
        检查输入安全性

        Returns:
            Tuple[bool, str]: (是否安全, 拦截原因)
        """
        pass
```

#### 2.2 OutputSanitizer 规格

```python
# security/output_sanitizer.py
import re

class OutputSanitizer:
    """输出脱敏处理器"""

    # 手机号正则: 1[3-9]\d{9}
    PHONE_PATTERN = re.compile(r'(1[3-9]\d)\d{4}(\d{4})')
    PHONE_REPLACEMENT = r'\1****\2'

    # 身份证正则: 18位
    ID_CARD_PATTERN = re.compile(r'(\d{6})\d{8}(\d{4})')
    ID_CARD_REPLACEMENT = r'\1********\2'

    def sanitize(self, text: str) -> str:
        """
        脱敏处理

        Args:
            text: 原始文本

        Returns:
            str: 脱敏后文本
        """
        text = self.PHONE_PATTERN.sub(self.PHONE_REPLACEMENT, text)
        text = self.ID_CARD_PATTERN.sub(self.ID_CARD_REPLACEMENT, text)
        return text
```

#### 2.3 集成方式（装饰器）

```python
# 在 LLM/Qwen.py 中使用装饰器
from security.input_guard import InputGuard
from security.output_sanitizer import OutputSanitizer

input_guard = InputGuard()
output_sanitizer = OutputSanitizer()

def secure_chat(func):
    """安全对话装饰器"""
    def wrapper(self, messages, **kwargs):
        # 输入检查
        for msg in messages:
            if msg.role == 'user':
                is_safe, reason = input_guard.check(msg.content)
                if not is_safe:
                    security_logger.log_blocked_input(msg.content, reason)
                    raise SecurityError(f"输入被拦截: {reason}")

        # 调用原函数
        response = func(self, messages, **kwargs)

        # 输出脱敏
        if response.success:
            response.text = output_sanitizer.sanitize(response.text)

        return response
    return wrapper
```

---

### 模块三：API/接口安全规格

#### 3.1 密钥管理规格

| 配置项 | 要求 |
|--------|------|
| 存储位置 | .env 文件（项目根目录） |
| 加载库 | python-dotenv ≥1.0.0 |
| 加载时机 | 应用启动时最先加载 |
| 缺失处理 | 抛出明确错误并退出 |
| 日志脱敏 | 仅记录密钥前 4 位 + `***` |

#### 3.2 限流规格

| 参数 | 值 | 说明 |
|------|-----|------|
| 实现方式 | `gr.concurrency_limit` 或内存计数器 | 简单实现 |
| 默认并发数 | 1 | 单用户场景 |
| 队列大小 | 5 | 超出返回 429 |
| 重置间隔 | 60s | 计数器重置周期 |

#### 3.3 SecurityLogger 规格

```python
# security/security_logger.py
import logging
from logging.handlers import RotatingFileHandler

class SecurityLogger:
    """安全日志记录器"""

    def __init__(self, log_path: str = "logs/security.log"):
        self.logger = logging.getLogger("security")
        self.logger.setLevel(logging.INFO)

        # 轮转配置: 10MB 单文件，保留 5 个备份
        handler = RotatingFileHandler(
            log_path,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )

        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)s | %(message)s'
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

    def log_blocked_input(self, input_text: str, reason: str):
        """记录被拦截的输入（脱敏）"""
        # 仅记录前 50 字符
        summary = input_text[:50] + "..." if len(input_text) > 50 else input_text
        self.logger.warning(f"INPUT_BLOCKED | reason={reason} | summary={summary}")

    def log_vram_warning(self, usage_percent: float, action: str):
        """记录显存告警"""
        self.logger.warning(f"VRAM_WARNING | usage={usage_percent:.1f}% | action={action}")
```

---

### 模块四：数据安全规格

#### 4.1 TempCleaner 规格

```python
# security/temp_cleaner.py
import os
import time
import threading
from pathlib import Path

class TempCleaner:
    """临时文件清理器"""

    def __init__(self,
                 temp_dir: str = "temp",
                 max_age_seconds: int = 3600,  # 1 小时
                 interval_seconds: int = 1800):  # 30 分钟
        self.temp_dir = Path(temp_dir)
        self.max_age = max_age_seconds
        self.interval = interval_seconds
        self._stop_event = threading.Event()

    def clean_once(self) -> int:
        """执行一次清理，返回删除的文件数"""
        if not self.temp_dir.exists():
            return 0

        deleted = 0
        now = time.time()

        for file_path in self.temp_dir.glob("*"):
            if file_path.is_file():
                age = now - file_path.stat().st_mtime
                if age > self.max_age:
                    try:
                        file_path.unlink()
                        deleted += 1
                    except OSError:
                        pass  # 文件正在使用

        return deleted

    def start_background(self):
        """启动后台清理线程"""
        def _run():
            while not self._stop_event.is_set():
                self.clean_once()
                self._stop_event.wait(self.interval)

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()

    def stop(self):
        """停止后台清理"""
        self._stop_event.set()
```

#### 4.2 对话历史清理增强

```python
# 在 webui.py 清除按钮回调中增强
def clear_history_enhanced():
    """增强的历史清理"""
    global history

    # 清空列表
    history.clear()

    # 强制垃圾回收
    import gc
    gc.collect()

    # 记录安全日志
    security_logger.log_event("HISTORY_CLEARED", "对话历史已销毁")

    return [], None
```

---

### 模块五：依赖与环境安全规格

#### 5.1 security-check.sh 脚本

```bash
#!/bin/bash
# scripts/security-check.sh
# 一键安全检查脚本

set -e

echo "========== Linly-Talker 安全检查 =========="
echo ""

# 1. 检查 pip-audit 是否安装
echo "[1/4] 检查 pip-audit..."
if ! command -v pip-audit &> /dev/null; then
    echo "  pip-audit 未安装，正在安装..."
    pip install pip-audit
fi

# 2. 运行依赖漏洞扫描
echo "[2/4] 扫描依赖漏洞..."
pip-audit --desc || true

# 3. 检查 .env 是否在 .gitignore 中
echo ""
echo "[3/4] 检查 .env 保护..."
if grep -q "^\.env$" .gitignore 2>/dev/null; then
    echo "  .env 已在 .gitignore 中"
else
    echo "  警告: .env 未在 .gitignore 中！"
fi

# 4. 检查 .env 是否已被 git 跟踪
echo ""
echo "[4/4] 检查 .env 误提交风险..."
if git ls-files --error-unmatch .env &> /dev/null; then
    echo "  严重警告: .env 已被 git 跟踪！请立即移除！"
    echo "  运行: git rm --cached .env"
else
    echo "  .env 未被 git 跟踪"
fi

echo ""
echo "========== 检查完成 =========="
```

---

### 模块六：运行时安全规格

#### 6.1 VRAMGuard 规格

> **注意**: 依赖 `nvidia-ml-py`，需添加到 `requirements.txt`。

```python
# security/vram_guard.py
import pynvml

class VRAMGuard:
    """显存监控守卫"""

    WARNING_THRESHOLD = 0.90  # 90%

    def __init__(self):
        pynvml.nvmlInit()
        self.handle = pynvml.nvmlDeviceGetHandleByIndex(0)

    def get_usage_percent(self) -> float:
        """获取显存使用率"""
        info = pynvml.nvmlDeviceGetMemoryInfo(self.handle)
        return info.used / info.total

    def check_before_operation(self, operation_name: str) -> tuple[bool, str]:
        """
        操作前检查显存

        Returns:
            Tuple[bool, str]: (是否允许, 消息)
        """
        usage = self.get_usage_percent()

        if usage > self.WARNING_THRESHOLD:
            msg = f"显存使用率过高 ({usage*100:.1f}%)，请稍后重试或关闭其他程序"
            security_logger.log_vram_warning(usage * 100, f"blocked_{operation_name}")
            return False, msg

        return True, ""

    def __del__(self):
        try:
            pynvml.nvmlShutdown()
        except:
            pass
```

#### 6.2 Gradio 集成示例

```python
# 在 Talker_response 函数中集成
import gradio as gr
from security.vram_guard import VRAMGuard

vram_guard = VRAMGuard()

def Talker_response_with_guard(audio, image, ...):
    """带显存保护的视频生成"""

    # 显存检查
    is_ok, msg = vram_guard.check_before_operation("video_generation")
    if not is_ok:
        gr.Warning(msg)
        return None  # 或返回降级结果

    # 原有逻辑
    return original_Talker_response(audio, image, ...)
```

#### 6.3 优雅降级策略

| 条件 | 降级动作 |
|------|----------|
| 显存 > 90% 且支持 CPU | 切换到 CPU 模式 |
| 显存 > 90% 且支持低分辨率 | 切换到 480p / 256p |
| 显存 > 90% 且无降级选项 | 阻断操作，提示用户 |

---

## Success Criteria

### Measurable Outcomes

- **SC-001**: InputGuard 拦截率 ≥ 99%（针对 OWASP Top 10 注入攻击测试集）
- **SC-002**: 输出脱敏准确率 = 100%（手机号、身份证号无遗漏）
- **SC-003**: 安全模块引入的额外延迟 ≤ 5ms（输入检查 + 输出脱敏）
- **SC-004**: 显存告警触发准确率 = 100%（> 90% 时必须告警）
- **SC-005**: 临时文件清理有效率 ≥ 95%（1 小时后清理）
- **SC-006**: security.log 日志完整性 = 100%（所有安全事件被记录）
- **SC-007**: 代码扫描零硬编码密钥
- **SC-008**: e2e_security_test.py 全部测试用例通过

### Acceptance Test Plan

提供 `tests/e2e_security_test.py`，包含以下测试：

1. **注入攻击测试**
   - XSS 攻击样本（10 种）
   - SQL 注入样本（10 种）
   - 命令注入样本（5 种）

2. **脱敏测试**
   - 手机号脱敏（多种格式）
   - 身份证号脱敏（15位/18位）

3. **显存监控测试**
   - 模拟高显存场景
   - 验证告警触发

4. **并发测试**
   - 快速连续请求（10 次/秒）
   - 验证限流机制

---

## Clarifications

*(预留澄清记录区)*

---

**文档版本**: 1.0.0
**最后更新**: 2026-01-30
**关联规格**: 002-baseline-tech-spec
