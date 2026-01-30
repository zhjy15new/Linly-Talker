"""
Security Decorators
====================

Decorators for applying security checks to functions.
"""

from functools import wraps
from typing import Callable, Optional

from .input_guard import InputGuard
from .output_sanitizer import OutputSanitizer
from .vram_guard import VRAMGuard
from .interfaces import DegradationMode
from .exceptions import InputBlockedException, VRAMWarningException


# Global instances (lazy initialization)
_input_guard: Optional[InputGuard] = None
_output_sanitizer: Optional[OutputSanitizer] = None
_vram_guard: Optional[VRAMGuard] = None


def get_input_guard() -> InputGuard:
    """Get or create global InputGuard instance."""
    global _input_guard
    if _input_guard is None:
        _input_guard = InputGuard()
    return _input_guard


def get_output_sanitizer() -> OutputSanitizer:
    """Get or create global OutputSanitizer instance."""
    global _output_sanitizer
    if _output_sanitizer is None:
        _output_sanitizer = OutputSanitizer()
    return _output_sanitizer


def get_vram_guard() -> VRAMGuard:
    """Get or create global VRAMGuard instance."""
    global _vram_guard
    if _vram_guard is None:
        _vram_guard = VRAMGuard()
    return _vram_guard


def secure_llm_call(func: Callable) -> Callable:
    """
    Decorator that applies input validation and output sanitization to LLM calls.

    Usage:
        @secure_llm_call
        def chat(self, messages, **kwargs):
            # Original implementation
            return response

    The decorator will:
    1. Check all user messages for security threats (XSS, SQL injection, etc.)
    2. Raise InputBlockedException if threats detected
    3. Sanitize output text (mask phone numbers, ID cards)
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        input_guard = get_input_guard()
        output_sanitizer = get_output_sanitizer()

        # Extract messages from args or kwargs
        messages = None
        if len(args) > 1:
            messages = args[1]  # Assuming (self, messages, ...)
        elif 'messages' in kwargs:
            messages = kwargs['messages']

        # Check input security
        if messages:
            for msg in messages:
                # Handle both dict and object formats
                if isinstance(msg, dict):
                    role = msg.get('role', '')
                    content = msg.get('content', '')
                else:
                    role = getattr(msg, 'role', '')
                    content = getattr(msg, 'content', '')

                if role == 'user' and content:
                    # This will raise InputBlockedException if unsafe
                    input_guard.check_and_raise(content)

        # Call original function
        response = func(*args, **kwargs)

        # Sanitize output
        if response is not None:
            # Handle response object with text attribute
            if hasattr(response, 'text') and response.text:
                response.text = output_sanitizer.sanitize(response.text)
            # Handle dict response
            elif isinstance(response, dict) and 'text' in response:
                response['text'] = output_sanitizer.sanitize(response['text'])
            # Handle string response
            elif isinstance(response, str):
                response = output_sanitizer.sanitize(response)

        return response

    return wrapper


def vram_protected(
    threshold: float = 0.90,
    enable_degradation: bool = True,
    operation_name: Optional[str] = None
) -> Callable:
    """
    Decorator that checks VRAM before executing a function.

    Args:
        threshold: VRAM usage threshold (0.0-1.0)
        enable_degradation: Whether to allow degraded operation
        operation_name: Custom operation name for logging

    Usage:
        @vram_protected(threshold=0.90)
        def generate_video(audio, image):
            # Original implementation
            return video

    The decorator will:
    1. Check VRAM usage before execution
    2. Show gr.Warning if threshold exceeded
    3. Suggest degradation mode or block operation
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            vram_guard = get_vram_guard()

            # Set threshold if different from default
            if threshold != vram_guard.warning_threshold:
                vram_guard.set_threshold(threshold)

            # Determine operation name
            op_name = operation_name or func.__name__

            # Check VRAM
            allowed, message, mode = vram_guard.check_before_operation(op_name)

            if not allowed:
                # Try to import gradio for warning
                try:
                    import gradio as gr
                    gr.Warning(message)
                except ImportError:
                    pass

                if mode == DegradationMode.BLOCKED:
                    raise VRAMWarningException(
                        message=message,
                        usage_percent=vram_guard.get_status().usage_percent,
                        degradation_mode=mode
                    )

            # Pass degradation mode to function if it accepts it
            if mode != DegradationMode.NONE and 'degradation_mode' in kwargs:
                kwargs['degradation_mode'] = mode

            # Show warning even if allowed with degradation
            if message and allowed:
                try:
                    import gradio as gr
                    gr.Warning(message)
                except ImportError:
                    pass

            return func(*args, **kwargs)

        return wrapper
    return decorator


def with_security_logging(event_type: str = "OPERATION") -> Callable:
    """
    Decorator that logs function execution as security event.

    Args:
        event_type: Type of event to log

    Usage:
        @with_security_logging("USER_ACTION")
        def sensitive_operation():
            pass
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            from .security_logger import get_security_logger
            from .interfaces import SecurityEvent, SecurityEventType
            from datetime import datetime

            logger = get_security_logger()

            try:
                result = func(*args, **kwargs)

                # Log successful execution
                logger.log_event(SecurityEvent(
                    timestamp=datetime.now(),
                    event_type=SecurityEventType.CONFIG_LOADED,  # Generic success
                    severity="INFO",
                    message=f"{event_type}: {func.__name__} completed successfully"
                ))

                return result

            except Exception as e:
                # Log error
                logger.log_error(
                    f"{event_type}: {func.__name__} failed",
                    exception=e
                )
                raise

        return wrapper
    return decorator
