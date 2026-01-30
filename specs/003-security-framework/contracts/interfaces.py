"""
Security Framework Interfaces
==============================

This module defines the abstract interfaces for all security components.
Implementation classes must conform to these contracts.

Feature: 003-security-framework
Date: 2026-01-30
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


# =============================================================================
# Enums
# =============================================================================

class SecurityEventType(str, Enum):
    """安全事件类型"""
    INPUT_BLOCKED = "INPUT_BLOCKED"
    OUTPUT_SANITIZED = "OUTPUT_SANITIZED"
    VRAM_WARNING = "VRAM_WARNING"
    VRAM_DEGRADED = "VRAM_DEGRADED"
    RATE_LIMITED = "RATE_LIMITED"
    TEMP_CLEANED = "TEMP_CLEANED"
    HISTORY_CLEARED = "HISTORY_CLEARED"
    CONFIG_LOADED = "CONFIG_LOADED"
    SECURITY_ERROR = "SECURITY_ERROR"


class AttackType(str, Enum):
    """攻击类型"""
    XSS = "XSS"
    SQL_INJECTION = "SQL_INJECTION"
    CMD_INJECTION = "CMD_INJECTION"
    BLACKLIST = "BLACKLIST"


class DegradationMode(str, Enum):
    """降级模式"""
    NONE = "NONE"
    CPU_MODE = "CPU_MODE"
    LOW_RES = "LOW_RES"
    BLOCKED = "BLOCKED"


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class SecurityCheckResult:
    """输入安全检查结果"""
    is_safe: bool
    reason: Optional[str] = None
    matched_pattern: Optional[str] = None
    attack_type: Optional[AttackType] = None
    check_time_ms: float = 0.0


@dataclass
class SanitizeResult:
    """输出脱敏结果"""
    original_text: str
    sanitized_text: str
    replacements: int
    sanitize_time_ms: float


@dataclass
class VRAMStatus:
    """显存状态"""
    used_mb: int
    total_mb: int
    free_mb: int
    usage_percent: float
    is_warning: bool


@dataclass
class SecurityEvent:
    """安全事件记录"""
    timestamp: datetime
    event_type: SecurityEventType
    severity: str  # INFO, WARNING, ERROR
    message: str
    details: Optional[Dict[str, Any]] = None


@dataclass
class SecurityConfig:
    """安全配置"""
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
    
    # Rate Limit
    rate_limit_enabled: bool = True
    rate_limit_concurrency: int = 1
    
    blacklist: List[str] = field(default_factory=list)


# =============================================================================
# Exceptions
# =============================================================================

class SecurityException(Exception):
    """安全模块基础异常"""
    pass


class InputBlockedException(SecurityException):
    """输入被拦截异常"""
    def __init__(self, message: str, attack_type: AttackType, matched_pattern: str):
        super().__init__(message)
        self.attack_type = attack_type
        self.matched_pattern = matched_pattern


class VRAMWarningException(SecurityException):
    """显存告警异常"""
    def __init__(self, message: str, usage_percent: float, degradation_mode: DegradationMode):
        super().__init__(message)
        self.usage_percent = usage_percent
        self.degradation_mode = degradation_mode


# =============================================================================
# Abstract Interfaces
# =============================================================================

class IInputGuard(ABC):
    """输入安全拦截器接口"""

    @abstractmethod
    def check(self, text: str) -> SecurityCheckResult:
        """
        检查输入文本的安全性

        Args:
            text: 待检查的输入文本

        Returns:
            SecurityCheckResult: 检查结果

        Raises:
            InputBlockedException: 当输入被判定为不安全时
        """
        pass

    @abstractmethod
    def add_blacklist(self, keywords: List[str]) -> None:
        """添加关键词到黑名单"""
        pass

    @abstractmethod
    def remove_blacklist(self, keywords: List[str]) -> None:
        """从黑名单移除关键词"""
        pass


class IOutputSanitizer(ABC):
    """输出脱敏处理器接口"""

    @abstractmethod
    def sanitize(self, text: str) -> str:
        """
        对输出文本进行脱敏处理

        Args:
            text: 待脱敏的文本

        Returns:
            str: 脱敏后的文本
        """
        pass

    @abstractmethod
    def sanitize_with_result(self, text: str) -> SanitizeResult:
        """
        对输出文本进行脱敏处理，返回详细结果

        Args:
            text: 待脱敏的文本

        Returns:
            SanitizeResult: 包含脱敏详情的结果
        """
        pass


class IVRAMGuard(ABC):
    """显存监控守卫接口"""

    @abstractmethod
    def get_status(self) -> VRAMStatus:
        """
        获取当前显存状态

        Returns:
            VRAMStatus: 显存状态信息
        """
        pass

    @abstractmethod
    def check_before_operation(self, operation_name: str) -> Tuple[bool, str, DegradationMode]:
        """
        在操作前检查显存

        Args:
            operation_name: 操作名称（用于日志）

        Returns:
            Tuple[bool, str, DegradationMode]:
                - bool: 是否允许操作
                - str: 消息（警告或错误信息）
                - DegradationMode: 建议的降级模式
        """
        pass

    @abstractmethod
    def set_threshold(self, threshold: float) -> None:
        """设置警告阈值 (0.0-1.0)"""
        pass


class ISecurityLogger(ABC):
    """安全日志记录器接口"""

    @abstractmethod
    def log_event(self, event: SecurityEvent) -> None:
        """记录安全事件"""
        pass

    @abstractmethod
    def log_blocked_input(self, input_text: str, reason: str, attack_type: AttackType) -> None:
        """记录被拦截的输入（自动脱敏）"""
        pass

    @abstractmethod
    def log_vram_warning(self, usage_percent: float, action: str) -> None:
        """记录显存告警"""
        pass

    @abstractmethod
    def log_rate_limited(self, client_info: str) -> None:
        """记录限流事件"""
        pass


class ITempCleaner(ABC):
    """临时文件清理器接口"""

    @abstractmethod
    def clean_once(self) -> int:
        """
        执行一次清理

        Returns:
            int: 删除的文件数量
        """
        pass

    @abstractmethod
    def start_background(self) -> None:
        """启动后台清理线程"""
        pass

    @abstractmethod
    def stop(self) -> None:
        """停止后台清理"""
        pass

    @abstractmethod
    def is_running(self) -> bool:
        """检查后台清理是否运行中"""
        pass


class ISecurityManager(ABC):
    """安全管理器接口（门面模式）"""

    @abstractmethod
    def initialize(self, config: SecurityConfig) -> None:
        """初始化所有安全组件"""
        pass

    @abstractmethod
    def shutdown(self) -> None:
        """关闭所有安全组件"""
        pass

    @abstractmethod
    def get_input_guard(self) -> IInputGuard:
        """获取输入拦截器"""
        pass

    @abstractmethod
    def get_output_sanitizer(self) -> IOutputSanitizer:
        """获取输出脱敏器"""
        pass

    @abstractmethod
    def get_vram_guard(self) -> IVRAMGuard:
        """获取显存监控器"""
        pass

    @abstractmethod
    def get_security_logger(self) -> ISecurityLogger:
        """获取安全日志器"""
        pass

    @abstractmethod
    def get_temp_cleaner(self) -> ITempCleaner:
        """获取临时清理器"""
        pass
