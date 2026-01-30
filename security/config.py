"""
Security Configuration Loader
==============================

Loads security configuration from YAML file with sensible defaults.
"""

import os
from pathlib import Path
from typing import Optional

# Try to import yaml, but make it optional
try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False
    yaml = None

from .interfaces import SecurityConfig


def load_security_config(config_path: Optional[str] = None) -> SecurityConfig:
    """
    Load security configuration from YAML file.

    Args:
        config_path: Path to config file. Defaults to config/security_config.yaml

    Returns:
        SecurityConfig: Loaded configuration with defaults for missing values
    """
    if config_path is None:
        config_path = "config/security_config.yaml"

    config_file = Path(config_path)

    if not config_file.exists():
        # Return default configuration
        return SecurityConfig()

    # If yaml is not available, return defaults
    if not YAML_AVAILABLE:
        return SecurityConfig()

    with open(config_file, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f) or {}

    security_data = data.get('security', {})

    return SecurityConfig(
        enabled=security_data.get('enabled', True),
        input_guard_enabled=security_data.get('input_guard', {}).get('enabled', True),
        output_sanitizer_enabled=security_data.get('output_sanitizer', {}).get('enabled', True),
        vram_guard_enabled=security_data.get('vram_guard', {}).get('enabled', True),
        vram_warning_threshold=security_data.get('vram_guard', {}).get('warning_threshold', 0.90),
        temp_cleaner_enabled=security_data.get('temp_cleaner', {}).get('enabled', True),
        temp_max_age_seconds=security_data.get('temp_cleaner', {}).get('max_age_seconds', 3600),
        temp_interval_seconds=security_data.get('temp_cleaner', {}).get('interval_seconds', 1800),
        log_path=security_data.get('security_logger', {}).get('log_path', 'logs/security.log'),
        log_max_bytes=security_data.get('security_logger', {}).get('max_bytes', 10 * 1024 * 1024),
        log_backup_count=security_data.get('security_logger', {}).get('backup_count', 5),
        rate_limit_enabled=security_data.get('rate_limit', {}).get('enabled', True),
        rate_limit_concurrency=security_data.get('rate_limit', {}).get('concurrency_limit', 1),
        blacklist=security_data.get('input_guard', {}).get('blacklist', []),
    )


def mask_key(key: str) -> str:
    """
    Mask sensitive key for logging.

    Args:
        key: The sensitive key to mask

    Returns:
        str: Masked key showing only first 4 chars + ***

    Example:
        >>> mask_key("sk-abc123xyz789")
        "sk-a***"
    """
    if not key or len(key) < 4:
        return "***"
    return key[:4] + "***"


def validate_required_keys() -> dict:
    """
    Validate that required environment variables are set.

    Returns:
        dict: Validation results with 'valid' bool and 'missing' list
    """
    required_keys = ['DASHSCOPE_API_KEY']
    missing = []

    for key in required_keys:
        if not os.getenv(key):
            missing.append(key)

    return {
        'valid': len(missing) == 0,
        'missing': missing
    }
