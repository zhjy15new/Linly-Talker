"""
Security Framework for Linly-Talker
====================================

Lightweight, low-intrusion security module providing:
- Input validation (XSS, SQL injection, command injection protection)
- Output sanitization (phone numbers, ID cards)
- VRAM monitoring and graceful degradation
- Temporary file cleanup
- Security event logging

Usage:
    from security import SecurityManager, SecurityConfig, load_security_config

    # Initialize with config
    config = load_security_config()
    manager = SecurityManager()
    manager.initialize(config)

    # Use individual components
    from security import InputGuard, OutputSanitizer, VRAMGuard

    guard = InputGuard()
    result = guard.check("user input")

    sanitizer = OutputSanitizer()
    clean_text = sanitizer.sanitize("text with 13812345678")

    # Use decorators
    from security.decorators import secure_llm_call, vram_protected

    @secure_llm_call
    def chat(messages):
        pass

    @vram_protected(threshold=0.90)
    def generate_video():
        pass
"""

# Interfaces and data classes
from .interfaces import (
    # Enums
    SecurityEventType,
    AttackType,
    DegradationMode,
    # Data classes
    SecurityCheckResult,
    SanitizeResult,
    VRAMStatus,
    SecurityEvent,
    SecurityConfig,
    # Abstract interfaces
    IInputGuard,
    IOutputSanitizer,
    IVRAMGuard,
    ISecurityLogger,
    ITempCleaner,
    ISecurityManager,
)

# Exceptions
from .exceptions import (
    SecurityException,
    InputBlockedException,
    VRAMWarningException,
    ConfigurationError,
    KeyMissingError,
)

# Configuration
from .config import (
    load_security_config,
    mask_key,
    validate_required_keys,
)

# Logger
from .security_logger import (
    SecurityLogger,
    get_security_logger,
)

# Core components
from .input_guard import InputGuard
from .output_sanitizer import OutputSanitizer
from .vram_guard import VRAMGuard
from .temp_cleaner import TempCleaner
from .history_cleaner import clear_history_enhanced, HistoryCleaner

# Manager
from .manager import SecurityManager, get_security_manager

# Decorators
from .decorators import (
    secure_llm_call,
    vram_protected,
    with_security_logging,
    get_input_guard,
    get_output_sanitizer,
    get_vram_guard,
)

__version__ = "1.0.0"

__all__ = [
    # Version
    "__version__",
    # Enums
    "SecurityEventType",
    "AttackType",
    "DegradationMode",
    # Data classes
    "SecurityCheckResult",
    "SanitizeResult",
    "VRAMStatus",
    "SecurityEvent",
    "SecurityConfig",
    # Abstract interfaces
    "IInputGuard",
    "IOutputSanitizer",
    "IVRAMGuard",
    "ISecurityLogger",
    "ITempCleaner",
    "ISecurityManager",
    # Exceptions
    "SecurityException",
    "InputBlockedException",
    "VRAMWarningException",
    "ConfigurationError",
    "KeyMissingError",
    # Configuration
    "load_security_config",
    "mask_key",
    "validate_required_keys",
    # Logger
    "SecurityLogger",
    "get_security_logger",
    # Core components
    "InputGuard",
    "OutputSanitizer",
    "VRAMGuard",
    "TempCleaner",
    "HistoryCleaner",
    "clear_history_enhanced",
    # Manager
    "SecurityManager",
    "get_security_manager",
    # Decorators
    "secure_llm_call",
    "vram_protected",
    "with_security_logging",
    "get_input_guard",
    "get_output_sanitizer",
    "get_vram_guard",
]
