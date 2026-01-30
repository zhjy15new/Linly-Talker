"""
History Cleaner
================

Enhanced conversation history clearing with memory cleanup.
"""

import gc
from typing import Any, List, Optional

from .security_logger import get_security_logger


def clear_history_enhanced(
    history: Optional[List[Any]] = None,
    force_gc: bool = True,
    log_event: bool = True
) -> tuple:
    """
    Enhanced history clearing with garbage collection.

    This function provides thorough cleanup of conversation history:
    1. Clears the history list in-place
    2. Forces garbage collection to free memory
    3. Logs the security event

    Args:
        history: The history list to clear. If None, returns empty result.
        force_gc: Whether to force garbage collection after clearing
        log_event: Whether to log the clearing event

    Returns:
        tuple: (empty_list, None) for Gradio compatibility

    Usage in webui.py:
        from security.history_cleaner import clear_history_enhanced

        def clear_callback():
            global history
            clear_history_enhanced(history)
            return [], None
    """
    # Clear the history list
    if history is not None:
        history.clear()

    # Force garbage collection
    if force_gc:
        gc.collect()

    # Log the security event
    if log_event:
        try:
            logger = get_security_logger()
            logger.log_history_cleared()
        except Exception:
            pass  # Don't fail if logging fails

    # Return empty values for Gradio
    return [], None


class HistoryCleaner:
    """
    History cleaner class for managing conversation history lifecycle.

    Provides both immediate clearing and scheduled clearing capabilities.
    """

    def __init__(self, logger: Optional['SecurityLogger'] = None):
        """
        Initialize HistoryCleaner.

        Args:
            logger: Optional SecurityLogger instance
        """
        self._logger = logger
        self._clear_count = 0

    @property
    def logger(self):
        """Lazy-load logger."""
        if self._logger is None:
            self._logger = get_security_logger()
        return self._logger

    def clear(self, history: List[Any], force_gc: bool = True) -> None:
        """
        Clear conversation history.

        Args:
            history: The history list to clear
            force_gc: Whether to force garbage collection
        """
        if history is not None:
            history.clear()

        if force_gc:
            gc.collect()

        self._clear_count += 1
        self.logger.log_history_cleared()

    def get_clear_count(self) -> int:
        """Get total number of times history was cleared."""
        return self._clear_count

    @staticmethod
    def create_clear_callback(history_ref: List[Any]):
        """
        Create a callback function for Gradio clear button.

        Args:
            history_ref: Reference to the history list

        Returns:
            Callable that clears history and returns Gradio-compatible values
        """
        def callback():
            return clear_history_enhanced(history_ref)
        return callback
