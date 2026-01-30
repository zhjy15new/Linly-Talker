"""
VRAM Guard
===========

GPU memory monitoring and protection with graceful degradation.
"""

import logging
from typing import Optional, Tuple

from .interfaces import (
    DegradationMode,
    IVRAMGuard,
    VRAMStatus,
)
from .security_logger import get_security_logger

# Try to import pynvml, handle missing dependency gracefully
try:
    import pynvml
    PYNVML_AVAILABLE = True
except ImportError:
    PYNVML_AVAILABLE = False
    pynvml = None


class VRAMGuard(IVRAMGuard):
    """
    GPU VRAM monitoring guard with warning threshold and degradation support.

    Features:
    - Real-time VRAM usage monitoring via pynvml (nvidia-ml-py)
    - Configurable warning threshold (default: 90%)
    - Graceful degradation recommendations
    - Automatic cleanup on destruction
    """

    DEFAULT_WARNING_THRESHOLD = 0.90  # 90%

    def __init__(
        self,
        warning_threshold: float = DEFAULT_WARNING_THRESHOLD,
        device_index: int = 0,
        enable_degradation: bool = True,
        logger: Optional['SecurityLogger'] = None
    ):
        """
        Initialize VRAMGuard.

        Args:
            warning_threshold: VRAM usage threshold (0.0-1.0) that triggers warning
            device_index: GPU device index to monitor
            enable_degradation: Whether to suggest degradation modes
            logger: Optional SecurityLogger instance
        """
        self.warning_threshold = warning_threshold
        self.device_index = device_index
        self.enable_degradation = enable_degradation
        self._logger = logger
        self._initialized = False
        self._handle = None

        # Initialize pynvml if available
        if PYNVML_AVAILABLE:
            try:
                pynvml.nvmlInit()
                self._handle = pynvml.nvmlDeviceGetHandleByIndex(device_index)
                self._initialized = True
            except Exception as e:
                logging.warning(f"Failed to initialize pynvml: {e}")
                self._initialized = False

    @property
    def logger(self):
        """Lazy-load logger."""
        if self._logger is None:
            self._logger = get_security_logger()
        return self._logger

    @property
    def is_available(self) -> bool:
        """Check if VRAM monitoring is available."""
        return self._initialized and PYNVML_AVAILABLE

    def get_status(self) -> VRAMStatus:
        """
        Get current VRAM status.

        Returns:
            VRAMStatus: Current VRAM usage information
        """
        if not self.is_available:
            # Return dummy status when GPU monitoring unavailable
            return VRAMStatus(
                used_mb=0,
                total_mb=0,
                free_mb=0,
                usage_percent=0.0,
                is_warning=False
            )

        try:
            info = pynvml.nvmlDeviceGetMemoryInfo(self._handle)
            used_mb = info.used // (1024 * 1024)
            total_mb = info.total // (1024 * 1024)
            free_mb = info.free // (1024 * 1024)
            usage_percent = info.used / info.total if info.total > 0 else 0.0

            return VRAMStatus(
                used_mb=used_mb,
                total_mb=total_mb,
                free_mb=free_mb,
                usage_percent=usage_percent,
                is_warning=usage_percent > self.warning_threshold
            )
        except Exception as e:
            logging.error(f"Failed to get VRAM status: {e}")
            return VRAMStatus(
                used_mb=0,
                total_mb=0,
                free_mb=0,
                usage_percent=0.0,
                is_warning=False
            )

    def check_before_operation(
        self,
        operation_name: str
    ) -> Tuple[bool, str, DegradationMode]:
        """
        Check VRAM before performing an operation.

        Args:
            operation_name: Name of the operation (for logging)

        Returns:
            Tuple containing:
            - bool: Whether operation is allowed
            - str: Message (warning or empty)
            - DegradationMode: Suggested degradation mode
        """
        if not self.is_available:
            # Allow operation if monitoring unavailable
            return True, "", DegradationMode.NONE

        status = self.get_status()

        if not status.is_warning:
            return True, "", DegradationMode.NONE

        # VRAM exceeds threshold
        usage_pct = status.usage_percent * 100
        msg = f"VRAM usage is high ({usage_pct:.1f}%). "

        # Log the warning
        self.logger.log_vram_warning(
            usage_percent=usage_pct,
            action=f"checking_{operation_name}"
        )

        # Determine degradation mode
        if not self.enable_degradation:
            msg += "Please try again later or close other applications."
            return False, msg, DegradationMode.BLOCKED

        # Suggest degradation based on usage level
        if status.usage_percent > 0.95:
            # Critical - block operation
            msg += "Operation blocked. Please free up GPU memory."
            self.logger.log_vram_warning(usage_pct, f"blocked_{operation_name}")
            return False, msg, DegradationMode.BLOCKED
        elif status.usage_percent > 0.92:
            # Very high - suggest CPU mode
            msg += "Switching to CPU mode for stability."
            return True, msg, DegradationMode.CPU_MODE
        else:
            # High - suggest low resolution
            msg += "Using low resolution mode to conserve memory."
            return True, msg, DegradationMode.LOW_RES

    def set_threshold(self, threshold: float) -> None:
        """
        Set warning threshold.

        Args:
            threshold: New threshold value (0.0-1.0)

        Raises:
            ValueError: If threshold is out of range
        """
        if not 0.0 <= threshold <= 1.0:
            raise ValueError(f"Threshold must be between 0.0 and 1.0, got {threshold}")
        self.warning_threshold = threshold

    def get_device_name(self) -> str:
        """Get the name of the monitored GPU device."""
        if not self.is_available:
            return "Unknown (monitoring unavailable)"

        try:
            name = pynvml.nvmlDeviceGetName(self._handle)
            if isinstance(name, bytes):
                name = name.decode('utf-8')
            return name
        except Exception:
            return "Unknown"

    def __del__(self):
        """Cleanup pynvml on destruction."""
        if self._initialized and PYNVML_AVAILABLE:
            try:
                pynvml.nvmlShutdown()
            except Exception:
                pass
