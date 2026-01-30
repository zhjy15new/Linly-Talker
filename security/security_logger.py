"""
Security Logger
================

Centralized security event logging with automatic rotation.
"""

import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

from .interfaces import (
    AttackType,
    ISecurityLogger,
    SecurityEvent,
    SecurityEventType,
)


class SecurityLogger(ISecurityLogger):
    """
    Security event logger with file rotation support.

    Features:
    - Automatic log rotation (default: 10MB per file, 5 backups)
    - Structured log format with timestamps
    - Automatic sensitive data masking
    - Thread-safe logging
    """

    LOG_FORMAT = '%(asctime)s | %(levelname)s | %(message)s'
    DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

    def __init__(
        self,
        log_path: str = "logs/security.log",
        max_bytes: int = 10 * 1024 * 1024,  # 10MB
        backup_count: int = 5,
        level: int = logging.INFO
    ):
        """
        Initialize security logger.

        Args:
            log_path: Path to log file
            max_bytes: Maximum size per log file before rotation
            backup_count: Number of backup files to keep
            level: Logging level (default: INFO)
        """
        self.log_path = log_path
        self.max_bytes = max_bytes
        self.backup_count = backup_count

        # Ensure log directory exists
        log_dir = Path(log_path).parent
        log_dir.mkdir(parents=True, exist_ok=True)

        # Create logger with unique name based on log path to support multiple instances
        logger_name = f"security.{hash(log_path) & 0xFFFFFFFF}"
        self.logger = logging.getLogger(logger_name)
        self.logger.setLevel(level)

        # Clear existing handlers to support re-initialization with different paths
        self.logger.handlers.clear()

        # Create rotating file handler
        handler = RotatingFileHandler(
            log_path,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        handler.setLevel(level)

        # Set formatter
        formatter = logging.Formatter(self.LOG_FORMAT, datefmt=self.DATE_FORMAT)
        handler.setFormatter(formatter)

        self.logger.addHandler(handler)

    def log_event(self, event: SecurityEvent) -> None:
        """
        Log a security event.

        Args:
            event: SecurityEvent to log
        """
        level_map = {
            'INFO': logging.INFO,
            'WARNING': logging.WARNING,
            'ERROR': logging.ERROR,
        }
        level = level_map.get(event.severity, logging.INFO)

        details_str = ""
        if event.details:
            # Filter sensitive data from details
            safe_details = self._filter_sensitive_data(event.details)
            details_str = f" | details={safe_details}"

        self.logger.log(
            level,
            f"{event.event_type.value} | {event.message}{details_str}"
        )

    def log_blocked_input(
        self,
        input_text: str,
        reason: str,
        attack_type: AttackType
    ) -> None:
        """
        Log blocked input event with automatic truncation.

        Args:
            input_text: The blocked input (will be truncated)
            reason: Reason for blocking
            attack_type: Type of attack detected
        """
        # Truncate input to max 50 chars for privacy
        summary = self._truncate_text(input_text, max_length=50)

        self.logger.warning(
            f"{SecurityEventType.INPUT_BLOCKED.value} | "
            f"type={attack_type.value} | "
            f"reason={reason} | "
            f"input_summary={summary}"
        )

    def log_vram_warning(self, usage_percent: float, action: str) -> None:
        """
        Log VRAM warning event.

        Args:
            usage_percent: Current VRAM usage (0-100)
            action: Action taken (e.g., 'blocked_video_generation')
        """
        self.logger.warning(
            f"{SecurityEventType.VRAM_WARNING.value} | "
            f"usage={usage_percent:.1f}% | "
            f"action={action}"
        )

    def log_rate_limited(self, client_info: str) -> None:
        """
        Log rate limit event.

        Args:
            client_info: Information about the rate-limited client
        """
        self.logger.warning(
            f"{SecurityEventType.RATE_LIMITED.value} | "
            f"client={client_info}"
        )

    def log_temp_cleaned(self, deleted_count: int, directory: str) -> None:
        """
        Log temporary file cleanup event.

        Args:
            deleted_count: Number of files deleted
            directory: Directory that was cleaned
        """
        self.logger.info(
            f"{SecurityEventType.TEMP_CLEANED.value} | "
            f"deleted={deleted_count} | "
            f"directory={directory}"
        )

    def log_history_cleared(self) -> None:
        """Log conversation history cleared event."""
        self.logger.info(
            f"{SecurityEventType.HISTORY_CLEARED.value} | "
            f"message=Conversation history destroyed"
        )

    def log_config_loaded(self, config_path: str) -> None:
        """Log configuration loaded event."""
        self.logger.info(
            f"{SecurityEventType.CONFIG_LOADED.value} | "
            f"path={config_path}"
        )

    def log_error(self, error_message: str, exception: Optional[Exception] = None) -> None:
        """
        Log security error.

        Args:
            error_message: Error description
            exception: Optional exception object
        """
        exc_info = str(exception) if exception else "N/A"
        self.logger.error(
            f"{SecurityEventType.SECURITY_ERROR.value} | "
            f"message={error_message} | "
            f"exception={exc_info}"
        )

    def _truncate_text(self, text: str, max_length: int = 50) -> str:
        """Truncate text and add ellipsis if needed."""
        if len(text) <= max_length:
            return text
        return text[:max_length] + "..."

    def _filter_sensitive_data(self, data: dict) -> dict:
        """
        Filter sensitive data from dictionary.

        Removes or masks:
        - API keys
        - Full conversation content
        - Passwords
        """
        sensitive_keys = {'api_key', 'key', 'password', 'token', 'secret', 'conversation', 'content'}
        filtered = {}

        for key, value in data.items():
            key_lower = key.lower()
            if any(s in key_lower for s in sensitive_keys):
                filtered[key] = "***FILTERED***"
            elif isinstance(value, str) and len(value) > 100:
                filtered[key] = value[:50] + "..."
            else:
                filtered[key] = value

        return filtered


# Global logger instance (lazy initialization)
_security_logger: Optional[SecurityLogger] = None


def get_security_logger() -> SecurityLogger:
    """Get or create the global security logger instance."""
    global _security_logger
    if _security_logger is None:
        _security_logger = SecurityLogger()
    return _security_logger
