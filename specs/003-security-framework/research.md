# Research: Security Framework (MVP)

**Feature**: 003-security-framework
**Date**: 2026-01-30
**Status**: Complete

---

## 1. 输入过滤最佳实践

### Decision: 正则匹配 + 关键词黑名单

### Rationale
- 正则匹配是轻量级、低延迟的输入验证方式
- 无需引入额外依赖（如 bleach、html-sanitizer）
- 可配置黑名单支持扩展
- 符合「不引入复杂中间件」的约束

### Alternatives Considered
| 方案 | 优点 | 缺点 | 结论 |
|------|------|------|------|
| 正则匹配 | 零依赖、低延迟、可配置 | 可能存在绕过 | ✅ 选用 |
| bleach 库 | 专业 HTML 清洗 | 额外依赖、主要针对 HTML | ❌ 过重 |
| LLM 二次审核 | 语义理解强 | 延迟高、成本高 | ❌ 明确禁止 |
| WAF 集成 | 全面防护 | 复杂、需独立服务 | ❌ 超出范围 |

### Implementation Notes
- XSS 模式: `<script>`, `javascript:`, `on\w+=` 等
- SQL 注入模式: `DROP TABLE`, `DELETE FROM`, `; --` 等
- 命令注入模式: `$(`, 反引号, `|`, `&&` 等
- 大小写不敏感匹配 (`re.IGNORECASE`)
- 预编译正则提升性能

---

## 2. 敏感信息脱敏策略

### Decision: 正则替换（手机号 + 身份证号）

### Rationale
- 手机号和身份证号是最常见的高危敏感字段
- 正则替换简单高效，延迟可忽略
- 脱敏格式清晰：保留前后部分，中间用 `*` 替代

### Alternatives Considered
| 方案 | 优点 | 缺点 | 结论 |
|------|------|------|------|
| 正则替换 | 简单、快速、精准 | 仅支持固定格式 | ✅ 选用 |
| NER 实体识别 | 识别更多类型 | 需要模型、延迟高 | ❌ 超出范围 |
| 全量脱敏库 | 功能全面 | 过重、配置复杂 | ❌ 过重 |

### Implementation Notes
- 手机号正则: `(1[3-9]\d)\d{4}(\d{4})` → `\1****\2`
- 身份证正则: `(\d{6})\d{8}(\d{4})` → `\1********\2`
- 15 位身份证兼容: `(\d{6})\d{6}(\d{3})` → `\1******\2`

---

## 3. 显存监控方案

### Decision: nvidia-ml-py

### Rationale
- NVIDIA 官方 Python 绑定，稳定可靠
- 仅查询显存状态，不占用 GPU 资源
- 项目已有依赖（002 规格中已使用）
- 支持实时获取显存使用率

### Alternatives Considered
| 方案 | 优点 | 缺点 | 结论 |
|------|------|------|------|
| nvidia-ml-py | 官方、轻量、已有依赖 | 仅支持 NVIDIA | ✅ 选用 |
| gpustat | 命令行友好 | 封装层、额外依赖 | ❌ 不必要 |
| subprocess + nvidia-smi | 无需额外依赖 | 解析复杂、性能差 | ❌ 不推荐 |
| torch.cuda.memory_allocated | PyTorch 原生 | 仅限 PyTorch 管理的内存 | ❌ 不全面 |

### Implementation Notes
- 初始化: `pynvml.nvmlInit()`
- 获取句柄: `nvmlDeviceGetHandleByIndex(0)`
- 获取显存: `nvmlDeviceGetMemoryInfo(handle)`
- 阈值: 90% (WARNING_THRESHOLD)
- 关闭: `pynvml.nvmlShutdown()`

---

## 4. 日志轮转方案

### Decision: logging.handlers.RotatingFileHandler

### Rationale
- Python 标准库，零额外依赖
- 支持按文件大小自动轮转
- 支持保留指定数量的备份文件
- 线程安全，适合多组件共享

### Alternatives Considered
| 方案 | 优点 | 缺点 | 结论 |
|------|------|------|------|
| RotatingFileHandler | 标准库、简单 | 功能基础 | ✅ 选用 |
| TimedRotatingFileHandler | 按时间轮转 | 本场景不需要 | ❌ 不适用 |
| loguru | 功能丰富 | 额外依赖 | ❌ 过重 |
| structlog | 结构化日志 | 学习成本、依赖 | ❌ 过重 |

### Implementation Notes
- 单文件上限: 10MB (`maxBytes=10*1024*1024`)
- 备份数量: 5 (`backupCount=5`)
- 编码: UTF-8
- 格式: `%(asctime)s | %(levelname)s | %(message)s`

---

## 5. 临时文件清理策略

### Decision: threading.Thread + pathlib

### Rationale
- 后台守护线程，不阻塞主流程
- pathlib 提供跨平台文件操作
- 使用 Event 实现优雅停止
- 跳过正在使用的文件（OSError 捕获）

### Alternatives Considered
| 方案 | 优点 | 缺点 | 结论 |
|------|------|------|------|
| threading.Thread | 简单、轻量 | 需手动管理生命周期 | ✅ 选用 |
| APScheduler | 功能丰富 | 额外依赖、过重 | ❌ 过重 |
| asyncio | 异步友好 | Gradio 不是异步架构 | ❌ 不适用 |
| cron job | 系统级 | 需要系统配置、不可移植 | ❌ 不推荐 |

### Implementation Notes
- 默认清理间隔: 30 分钟
- 文件最大年龄: 1 小时
- 清理目标: `temp/` 目录
- 守护线程: `daemon=True`

---

## 6. 限流实现方案

### Decision: Gradio concurrency_limit

### Rationale
- Gradio 原生支持 `concurrency_limit` 参数
- 单用户场景下限流需求简单
- 维持 MVP 轻量级架构，移除复杂速率控制
- 无需 Redis 等外部依赖

### Alternatives Considered
| 方案 | 优点 | 缺点 | 结论 |
|------|------|------|------|
| gr.concurrency_limit | Gradio 原生、简单 | 仅限并发数 | ✅ 选用 |
| 内存计数器 | 灵活、可控间隔 | 需自行实现 | ❌ 过重 |
| slowapi/ratelimit | 功能全面 | FastAPI 专用、额外依赖 | ❌ 不适用 |
| Redis 限流 | 分布式支持 | 明确禁止 | ❌ 禁止 |

### Implementation Notes
- Gradio: `gr.Blocks(concurrency_limit=1)`
- 超限行为: Gradio 自动排队或拒绝

---

## 7. 装饰器集成模式

### Decision: 函数装饰器 + 可选启用

### Rationale
- 装饰器是 Python 标准的横切关注点实现方式
- 不修改原有函数签名和逻辑
- 支持配置化启用/禁用
- 易于测试和维护

### Implementation Pattern

```python
# security/decorators.py
from functools import wraps
from .input_guard import InputGuard
from .output_sanitizer import OutputSanitizer
from .security_logger import security_logger

input_guard = InputGuard()
output_sanitizer = OutputSanitizer()

def secure_llm_call(func):
    """LLM 调用安全装饰器"""
    @wraps(func)
    def wrapper(self, messages, *args, **kwargs):
        # 1. 输入检查
        for msg in messages:
            if hasattr(msg, 'role') and msg.role == 'user':
                content = msg.content if hasattr(msg, 'content') else str(msg)
                is_safe, reason = input_guard.check(content)
                if not is_safe:
                    security_logger.log_blocked_input(content, reason)
                    raise SecurityException(f"输入被拦截: {reason}")

        # 2. 调用原函数
        response = func(self, messages, *args, **kwargs)

        # 3. 输出脱敏
        if hasattr(response, 'text') and response.text:
            response.text = output_sanitizer.sanitize(response.text)

        return response
    return wrapper
```

---

## 8. 配置文件格式

### Decision: YAML 配置文件

### Rationale
- 项目已有 YAML 配置模式（config/ 目录）
- 可读性好，支持注释
- PyYAML 是常见依赖，项目可能已有

### Configuration Schema

```yaml
# config/security_config.yaml
security:
  enabled: true

  input_guard:
    enabled: true
    case_insensitive: true
    blacklist:
      - "恶意关键词1"
      - "恶意关键词2"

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
    max_bytes: 10485760  # 10MB
    backup_count: 5

  rate_limit:
    enabled: true
    concurrency_limit: 1
```

---

## 9. 错误处理策略

### Decision: 自定义 SecurityException + 优雅降级

### Rationale
- 安全模块失败不应影响核心功能
- 区分「阻断型」和「降级型」安全检查
- 统一的异常类型便于上层处理

### Exception Hierarchy

```python
class SecurityException(Exception):
    """安全模块基础异常"""
    pass

class InputBlockedException(SecurityException):
    """输入被拦截（阻断型）"""
    pass

class VRAMWarningException(SecurityException):
    """显存告警（可降级）"""
    def __init__(self, message, usage_percent):
        super().__init__(message)
        self.usage_percent = usage_percent
```

---

## 10. 测试策略

### Decision: pytest + 攻击样本库

### Rationale
- pytest 是 Python 标准测试框架
- 预置攻击样本确保覆盖率
- 支持参数化测试批量验证

### Test Categories

| 类别 | 测试内容 | 样本数量 |
|------|----------|----------|
| XSS 攻击 | script, iframe, onerror 等 | 10+ |
| SQL 注入 | DROP, DELETE, UNION 等 | 10+ |
| 命令注入 | $(), 反引号, 管道等 | 5+ |
| 手机号脱敏 | 各运营商号段 | 10+ |
| 身份证脱敏 | 15/18 位、各地区 | 10+ |
| 显存监控 | 模拟高/低使用率 | 5+ |
| 限流 | 并发请求 | 5+ |

---

## Summary

所有技术决策均符合以下约束：
- ✅ 不引入 Redis/SQL/复杂中间件
- ✅ 不修改 webui.py 核心逻辑
- ✅ 安全模块无 GPU 占用
- ✅ 额外延迟 ≤5ms
- ✅ 使用 Python 标准库或已有依赖

**新增依赖**: 无（nvidia-ml-py 已在 002 规格中）
**风险点**: 正则绕过风险（可通过持续更新规则库缓解）
