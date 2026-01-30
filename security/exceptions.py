"""
Security Exceptions
====================

Custom exception hierarchy for security module.
"""

from .interfaces import AttackType, DegradationMode


class SecurityException(Exception):
    """Base exception for all security-related errors."""
    pass


class InputBlockedException(SecurityException):
    """
    Raised when input is blocked due to detected attack pattern.

    Attributes:
        attack_type: Type of attack detected (XSS, SQL_INJECTION, CMD_INJECTION, BLACKLIST)
        matched_pattern: The pattern that matched the malicious input
    """

    def __init__(self, message: str, attack_type: AttackType, matched_pattern: str):
        super().__init__(message)
        self.attack_type = attack_type
        self.matched_pattern = matched_pattern

    def __str__(self) -> str:
        return f"{self.args[0]} (type={self.attack_type.value}, pattern={self.matched_pattern})"


class VRAMWarningException(SecurityException):
    """
    Raised when VRAM usage exceeds warning threshold.

    Attributes:
        usage_percent: Current VRAM usage percentage (0.0-1.0)
        degradation_mode: Suggested degradation mode
    """

    def __init__(self, message: str, usage_percent: float, degradation_mode: DegradationMode):
        super().__init__(message)
        self.usage_percent = usage_percent
        self.degradation_mode = degradation_mode

    def __str__(self) -> str:
        return f"{self.args[0]} (usage={self.usage_percent*100:.1f}%, mode={self.degradation_mode.value})"


class ConfigurationError(SecurityException):
    """Raised when security configuration is invalid or missing."""
    pass


class KeyMissingError(ConfigurationError):
    """Raised when required API key is missing from environment."""

    def __init__(self, key_name: str):
        super().__init__(f"Required environment variable '{key_name}' is not set. "
                        f"Please add it to your .env file.")
        self.key_name = key_name
