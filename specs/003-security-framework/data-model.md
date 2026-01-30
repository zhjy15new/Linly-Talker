# Data Model: Security Framework (MVP)

**Feature**: 003-security-framework
**Date**: 2026-01-30
**Status**: Complete

---

## 1. 核心实体

### 1.1 SecurityCheckResult

输入安全检查结果。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| is_safe | bool | ✅ | 是否安全通过 |
| reason | str | ❌ | 拦截原因（仅当 is_safe=False） |
| matched_pattern | str | ❌ | 匹配的攻击模式 |
| check_time_ms | float | ✅ | 检查耗时（毫秒） |

```python
@dataclass
class SecurityCheckResult:
    is_safe: bool
    reason: Optional[str] = None
    matched_pattern: Optional[str] = None
    check_time_ms: float = 0.0
```

### 1.2 SanitizeResult

输出脱敏结果。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| original_text | str | ✅ | 原始文本 |
| sanitized_text | str | ✅ | 脱敏后文本 |
| replacements | int | ✅ | 替换次数 |
| sanitize_time_ms | float | ✅ | 脱敏耗时（毫秒） |

```python
@dataclass
class SanitizeResult:
    original_text: str
    sanitized_text: str
    replacements: int
    sanitize_time_ms: float
```

### 1.3 VRAMStatus

显存状态信息。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| used_mb | int | ✅ | 已用显存（MB） |
| total_mb | int | ✅ | 总显存（MB） |
| free_mb | int | ✅ | 可用显存（MB） |
| usage_percent | float | ✅ | 使用率（0.0-1.0） |
| is_warning | bool | ✅ | 是否超过警告阈值 |

```python
@dataclass
class VRAMStatus:
    used_mb: int
    total_mb: int
    free_mb: int
    usage_percent: float
    is_warning: bool
```

### 1.4 SecurityEvent

安全事件记录。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| timestamp | datetime | ✅ | 事件时间 |
| event_type | str | ✅ | 事件类型枚举 |
| severity | str | ✅ | 严重级别 (INFO/WARNING/ERROR) |
| message | str | ✅ | 事件描述 |
| details | dict | ❌ | 附加详情（脱敏后） |

```python
@dataclass
class SecurityEvent:
    timestamp: datetime
    event_type: str  # INPUT_BLOCKED, VRAM_WARNING, RATE_LIMIT, etc.
    severity: str    # INFO, WARNING, ERROR
    message: str
    details: Optional[Dict[str, Any]] = None
```

### 1.5 SecurityConfig

安全配置实体。

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| enabled | bool | ✅ | True | 全局开关 |
| input_guard_enabled | bool | ✅ | True | 输入检查开关 |
| output_sanitizer_enabled | bool | ✅ | True | 输出脱敏开关 |
| vram_guard_enabled | bool | ✅ | True | 显存监控开关 |
| vram_warning_threshold | float | ✅ | 0.90 | 显存警告阈值 |
| temp_cleaner_enabled | bool | ✅ | True | 临时清理开关 |
| temp_max_age_seconds | int | ✅ | 3600 | 临时文件最大年龄 |
| temp_interval_seconds | int | ✅ | 1800 | 清理间隔 |
| log_path | str | ✅ | "logs/security.log" | 日志路径 |
| log_max_bytes | int | ✅ | 10485760 | 日志文件大小上限 |
| log_backup_count | int | ✅ | 5 | 日志备份数量 |
| blacklist | List[str] | ❌ | [] | 关键词黑名单 |

```python
@dataclass
class SecurityConfig:
    enabled: bool = True
    input_guard_enabled: bool = True
    output_sanitizer_enabled: bool = True
    vram_guard_enabled: bool = True
    vram_warning_threshold: float = 0.90
    temp_cleaner_enabled: bool = True
    temp_max_age_seconds: int = 3600
    temp_interval_seconds: int = 1800
    log_path: str = "logs/security.log"
    log_max_bytes: int = 10 * 1024 * 1024
    log_backup_count: int = 5
    blacklist: List[str] = field(default_factory=list)
```

---

## 2. 枚举类型

### 2.1 SecurityEventType

安全事件类型枚举。

```python
class SecurityEventType(str, Enum):
    INPUT_BLOCKED = "INPUT_BLOCKED"       # 输入被拦截
    OUTPUT_SANITIZED = "OUTPUT_SANITIZED" # 输出已脱敏
    VRAM_WARNING = "VRAM_WARNING"         # 显存告警
    VRAM_DEGRADED = "VRAM_DEGRADED"       # 显存降级
    RATE_LIMITED = "RATE_LIMITED"         # 请求限流
    TEMP_CLEANED = "TEMP_CLEANED"         # 临时文件清理
    HISTORY_CLEARED = "HISTORY_CLEARED"   # 对话历史清除
    CONFIG_LOADED = "CONFIG_LOADED"       # 配置加载
    SECURITY_ERROR = "SECURITY_ERROR"     # 安全模块错误
```

### 2.2 AttackType

攻击类型枚举。

```python
class AttackType(str, Enum):
    XSS = "XSS"                   # 跨站脚本攻击
    SQL_INJECTION = "SQL_INJECTION"  # SQL 注入
    CMD_INJECTION = "CMD_INJECTION"  # 命令注入
    BLACKLIST = "BLACKLIST"       # 黑名单关键词
```

### 2.3 DegradationMode

降级模式枚举。

```python
class DegradationMode(str, Enum):
    NONE = "NONE"           # 无降级
    CPU_MODE = "CPU_MODE"   # CPU 模式
    LOW_RES = "LOW_RES"     # 低分辨率模式
    BLOCKED = "BLOCKED"     # 完全阻断
```

---

## 3. 实体关系图

```
┌─────────────────┐     produces      ┌────────────────────┐
│   InputGuard    │ ──────────────────▶│ SecurityCheckResult│
└─────────────────┘                    └────────────────────┘
         │
         │ logs
         ▼
┌─────────────────┐     records       ┌────────────────────┐
│ SecurityLogger  │ ◀─────────────────│   SecurityEvent    │
└─────────────────┘                    └────────────────────┘
         ▲                                      ▲
         │ logs                                 │ produces
         │                                      │
┌─────────────────┐     produces      ┌────────────────────┐
│ OutputSanitizer │ ──────────────────▶│  SanitizeResult    │
└─────────────────┘                    └────────────────────┘

┌─────────────────┐     produces      ┌────────────────────┐
│   VRAMGuard     │ ──────────────────▶│    VRAMStatus      │
└─────────────────┘                    └────────────────────┘
         │
         │ logs
         ▼
┌─────────────────┐
│ SecurityLogger  │
└─────────────────┘

┌─────────────────┐     configures    ┌────────────────────┐
│ SecurityConfig  │ ──────────────────▶│   All Components   │
└─────────────────┘                    └────────────────────┘
```

---

## 4. 状态转换

### 4.1 输入检查状态

```
[用户输入] ──▶ [检查中] ──▶ [安全] ──▶ [传递给 LLM]
                  │
                  ▼
              [不安全] ──▶ [记录日志] ──▶ [返回错误]
```

### 4.2 显存监控状态

```
[正常] ◀──────────────────────────────────────┐
   │                                           │
   │ usage > 90%                               │ usage < 85%
   ▼                                           │
[告警] ──▶ [尝试降级] ──▶ [降级成功] ──────────┘
              │
              ▼ 无法降级
           [阻断操作]
```

### 4.3 临时文件清理状态

```
[空闲] ──▶ [等待间隔] ──▶ [执行清理] ──▶ [空闲]
              │               │
              │               ▼
              │          [跳过使用中文件]
              │               │
              └───────────────┘
```

---

## 5. 数据验证规则

### 5.1 输入验证

| 规则 | 说明 |
|------|------|
| 文本长度 | ≤ 10000 字符（超长截断） |
| 空输入 | 允许（跳过检查） |
| 编码 | UTF-8 |

### 5.2 配置验证

| 字段 | 验证规则 |
|------|----------|
| vram_warning_threshold | 0.5 ≤ x ≤ 0.99 |
| temp_max_age_seconds | ≥ 60 |
| temp_interval_seconds | ≥ 60 |
| log_max_bytes | ≥ 1MB |
| log_backup_count | 1 ≤ x ≤ 10 |

---

## 6. 存储规格

### 6.1 日志文件

| 属性 | 值 |
|------|-----|
| 路径 | logs/security.log |
| 格式 | 纯文本，管道分隔 |
| 编码 | UTF-8 |
| 轮转 | 按大小（10MB） |
| 保留 | 5 个备份 |

### 6.2 配置文件

| 属性 | 值 |
|------|-----|
| 路径 | config/security_config.yaml |
| 格式 | YAML |
| 编码 | UTF-8 |
| 加载时机 | 应用启动时 |
