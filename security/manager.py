"""
Security Manager
=================

Facade class for managing all security components.
"""

from typing import Optional

from .interfaces import (
    ISecurityManager,
    IInputGuard,
    IOutputSanitizer,
    IVRAMGuard,
    ISecurityLogger,
    ITempCleaner,
    SecurityConfig,
)
from .config import load_security_config, validate_required_keys
from .input_guard import InputGuard
from .output_sanitizer import OutputSanitizer
from .vram_guard import VRAMGuard
from .security_logger import SecurityLogger
from .temp_cleaner import TempCleaner
from .exceptions import KeyMissingError


class SecurityManager(ISecurityManager):
    """
    Central manager for all security components.

    Provides a unified interface to initialize, configure, and
    access all security features.

    Usage:
        from security import SecurityManager, load_security_config

        # Initialize with config
        config = load_security_config()
        manager = SecurityManager()
        manager.initialize(config)

        # Use components
        guard = manager.get_input_guard()
        result = guard.check("user input")

        # Shutdown when done
        manager.shutdown()
    """

    def __init__(self):
        """Initialize SecurityManager with no components."""
        self._config: Optional[SecurityConfig] = None
        self._input_guard: Optional[InputGuard] = None
        self._output_sanitizer: Optional[OutputSanitizer] = None
        self._vram_guard: Optional[VRAMGuard] = None
        self._security_logger: Optional[SecurityLogger] = None
        self._temp_cleaner: Optional[TempCleaner] = None
        self._initialized = False

    @property
    def is_initialized(self) -> bool:
        """Check if manager has been initialized."""
        return self._initialized

    def initialize(
        self,
        config: Optional[SecurityConfig] = None,
        validate_keys: bool = False
    ) -> None:
        """
        Initialize all security components.

        Args:
            config: Security configuration. If None, loads from default path.
            validate_keys: Whether to validate required API keys on startup.

        Raises:
            KeyMissingError: If validate_keys=True and required keys are missing.
        """
        if self._initialized:
            return

        # Load config if not provided
        if config is None:
            config = load_security_config()

        self._config = config

        # Validate API keys if requested
        if validate_keys:
            result = validate_required_keys()
            if not result['valid']:
                raise KeyMissingError(result['missing'][0])

        # Initialize logger first (other components depend on it)
        if config.enabled:
            self._security_logger = SecurityLogger(
                log_path=config.log_path,
                max_bytes=config.log_max_bytes,
                backup_count=config.log_backup_count
            )

            # Log initialization
            self._security_logger.log_config_loaded(config.log_path)

        # Initialize input guard
        if config.enabled and config.input_guard_enabled:
            self._input_guard = InputGuard(
                blacklist=config.blacklist,
                logger=self._security_logger
            )

        # Initialize output sanitizer
        if config.enabled and config.output_sanitizer_enabled:
            self._output_sanitizer = OutputSanitizer()

        # Initialize VRAM guard
        if config.enabled and config.vram_guard_enabled:
            self._vram_guard = VRAMGuard(
                warning_threshold=config.vram_warning_threshold,
                logger=self._security_logger
            )

        # Initialize temp cleaner
        if config.enabled and config.temp_cleaner_enabled:
            self._temp_cleaner = TempCleaner(
                max_age_seconds=config.temp_max_age_seconds,
                interval_seconds=config.temp_interval_seconds,
                logger=self._security_logger
            )

        self._initialized = True

    def shutdown(self) -> None:
        """
        Shutdown all security components.

        Stops background threads and releases resources.
        """
        if not self._initialized:
            return

        # Stop temp cleaner background thread
        if self._temp_cleaner is not None:
            self._temp_cleaner.stop()

        # Clear references
        self._input_guard = None
        self._output_sanitizer = None
        self._vram_guard = None
        self._temp_cleaner = None
        self._security_logger = None
        self._config = None
        self._initialized = False

    def get_input_guard(self) -> IInputGuard:
        """
        Get input guard instance.

        Returns:
            IInputGuard: Input guard or a no-op guard if disabled.
        """
        if self._input_guard is None:
            # Return a permissive guard if not initialized
            return InputGuard()
        return self._input_guard

    def get_output_sanitizer(self) -> IOutputSanitizer:
        """
        Get output sanitizer instance.

        Returns:
            IOutputSanitizer: Output sanitizer or a no-op sanitizer if disabled.
        """
        if self._output_sanitizer is None:
            return OutputSanitizer()
        return self._output_sanitizer

    def get_vram_guard(self) -> IVRAMGuard:
        """
        Get VRAM guard instance.

        Returns:
            IVRAMGuard: VRAM guard or a no-op guard if disabled.
        """
        if self._vram_guard is None:
            return VRAMGuard()
        return self._vram_guard

    def get_security_logger(self) -> ISecurityLogger:
        """
        Get security logger instance.

        Returns:
            ISecurityLogger: Security logger.
        """
        if self._security_logger is None:
            return SecurityLogger()
        return self._security_logger

    def get_temp_cleaner(self) -> ITempCleaner:
        """
        Get temp cleaner instance.

        Returns:
            ITempCleaner: Temp cleaner or a no-op cleaner if disabled.
        """
        if self._temp_cleaner is None:
            return TempCleaner()
        return self._temp_cleaner

    def start_background_services(self) -> None:
        """Start all background services (e.g., temp cleaner)."""
        if self._temp_cleaner is not None:
            self._temp_cleaner.start_background()

    def get_status(self) -> dict:
        """
        Get status of all security components.

        Returns:
            dict: Status information for each component.
        """
        status = {
            'initialized': self._initialized,
            'enabled': self._config.enabled if self._config else False,
        }

        if self._config:
            status['components'] = {
                'input_guard': {
                    'enabled': self._config.input_guard_enabled,
                    'active': self._input_guard is not None,
                },
                'output_sanitizer': {
                    'enabled': self._config.output_sanitizer_enabled,
                    'active': self._output_sanitizer is not None,
                },
                'vram_guard': {
                    'enabled': self._config.vram_guard_enabled,
                    'active': self._vram_guard is not None,
                    'available': self._vram_guard.is_available if self._vram_guard else False,
                },
                'temp_cleaner': {
                    'enabled': self._config.temp_cleaner_enabled,
                    'active': self._temp_cleaner is not None,
                    'running': self._temp_cleaner.is_running() if self._temp_cleaner else False,
                },
                'security_logger': {
                    'enabled': True,
                    'active': self._security_logger is not None,
                },
            }

        return status


# Global manager instance
_security_manager: Optional[SecurityManager] = None


def get_security_manager() -> SecurityManager:
    """Get or create the global security manager instance."""
    global _security_manager
    if _security_manager is None:
        _security_manager = SecurityManager()
    return _security_manager
