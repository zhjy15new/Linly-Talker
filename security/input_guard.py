"""
Input Guard
============

Input security validator that detects and blocks:
- XSS (Cross-Site Scripting) attacks
- SQL injection attacks
- Command injection attacks
- Custom blacklist keywords
"""

import re
import time
from typing import List, Optional, Pattern, Tuple

from .interfaces import (
    AttackType,
    IInputGuard,
    SecurityCheckResult,
)
from .exceptions import InputBlockedException
from .security_logger import get_security_logger


class InputGuard(IInputGuard):
    """
    Input security validator with pattern-based attack detection.

    Features:
    - Pre-compiled regex patterns for performance
    - Case-insensitive matching
    - Extensible blacklist support
    - Detailed attack type classification
    """

    # XSS attack patterns
    XSS_PATTERNS = [
        r'<script[^>]*>',
        r'</script>',
        r'javascript\s*:',
        r'on\w+\s*=',
        r'<iframe[^>]*>',
        r'</iframe>',
        r'<object[^>]*>',
        r'<embed[^>]*>',
        r'<svg[^>]*onload',
        r'<img[^>]*onerror',
        r'expression\s*\(',
        r'vbscript\s*:',
    ]

    # SQL injection patterns
    SQL_PATTERNS = [
        r'\bDROP\s+TABLE\b',
        r'\bDROP\s+DATABASE\b',
        r'\bDELETE\s+FROM\b',
        r'\bTRUNCATE\s+TABLE\b',
        r'\bUPDATE\s+\w+\s+SET\b',
        r'\bINSERT\s+INTO\b',
        r'\bUNION\s+SELECT\b',
        r'\bUNION\s+ALL\s+SELECT\b',
        r';\s*--',
        r"'\s*OR\s+'?\d*'?\s*=\s*'?\d*",
        r"'\s*OR\s+'\w+'\s*=\s*'\w+",
        r'\bEXEC\s*\(',
        r'\bEXECUTE\s*\(',
        r'\bxp_cmdshell\b',
    ]

    # Command injection patterns
    CMD_PATTERNS = [
        r'\$\([^)]+\)',
        r'`[^`]+`',
        r'\|\s*\w+',
        r'&&\s*\w+',
        r'\|\|\s*\w+',
        r';\s*\w+',
        r'>\s*/\w+',
        r'<\s*/\w+',
        r'\brm\s+-rf\b',
        r'\bchmod\s+777\b',
        r'\bwget\s+',
        r'\bcurl\s+.*\|',
    ]

    def __init__(
        self,
        blacklist: Optional[List[str]] = None,
        case_insensitive: bool = True,
        logger: Optional['SecurityLogger'] = None
    ):
        """
        Initialize InputGuard.

        Args:
            blacklist: Optional list of custom keywords to block
            case_insensitive: Whether to use case-insensitive matching
            logger: Optional SecurityLogger instance
        """
        self.blacklist = list(blacklist) if blacklist else []
        self.case_insensitive = case_insensitive
        self._logger = logger

        # Compile patterns for performance
        self._compiled_patterns: List[Tuple[Pattern, AttackType, str]] = []
        self._compile_patterns()

    @property
    def logger(self):
        """Lazy-load logger."""
        if self._logger is None:
            self._logger = get_security_logger()
        return self._logger

    def _compile_patterns(self) -> None:
        """Pre-compile all regex patterns for performance."""
        flags = re.IGNORECASE if self.case_insensitive else 0
        self._compiled_patterns = []

        # Compile XSS patterns
        for pattern in self.XSS_PATTERNS:
            compiled = re.compile(pattern, flags)
            self._compiled_patterns.append((compiled, AttackType.XSS, pattern))

        # Compile SQL patterns
        for pattern in self.SQL_PATTERNS:
            compiled = re.compile(pattern, flags)
            self._compiled_patterns.append((compiled, AttackType.SQL_INJECTION, pattern))

        # Compile CMD patterns
        for pattern in self.CMD_PATTERNS:
            compiled = re.compile(pattern, flags)
            self._compiled_patterns.append((compiled, AttackType.CMD_INJECTION, pattern))

        # Compile blacklist patterns
        for keyword in self.blacklist:
            # Escape special regex characters in blacklist keywords
            escaped = re.escape(keyword)
            compiled = re.compile(escaped, flags)
            self._compiled_patterns.append((compiled, AttackType.BLACKLIST, keyword))

    def check(self, text: str) -> SecurityCheckResult:
        """
        Check input text for security threats.

        Args:
            text: Input text to validate

        Returns:
            SecurityCheckResult with is_safe=True if no threats detected,
            or is_safe=False with attack details if threat found.
        """
        start_time = time.perf_counter()

        # Empty or whitespace-only input is safe
        if not text or not text.strip():
            return SecurityCheckResult(
                is_safe=True,
                check_time_ms=(time.perf_counter() - start_time) * 1000
            )

        # Check against all compiled patterns
        for compiled_pattern, attack_type, original_pattern in self._compiled_patterns:
            match = compiled_pattern.search(text)
            if match:
                check_time = (time.perf_counter() - start_time) * 1000
                return SecurityCheckResult(
                    is_safe=False,
                    reason=f"Detected {attack_type.value} attack pattern",
                    matched_pattern=original_pattern,
                    attack_type=attack_type,
                    check_time_ms=check_time
                )

        # No threats detected
        return SecurityCheckResult(
            is_safe=True,
            check_time_ms=(time.perf_counter() - start_time) * 1000
        )

    def check_and_raise(self, text: str) -> SecurityCheckResult:
        """
        Check input and raise exception if unsafe.

        Args:
            text: Input text to validate

        Returns:
            SecurityCheckResult if safe

        Raises:
            InputBlockedException: If input contains security threat
        """
        result = self.check(text)

        if not result.is_safe:
            # Log the blocked input
            self.logger.log_blocked_input(
                input_text=text,
                reason=result.reason or "Unknown",
                attack_type=result.attack_type or AttackType.BLACKLIST
            )

            raise InputBlockedException(
                message=result.reason or "Input blocked",
                attack_type=result.attack_type or AttackType.BLACKLIST,
                matched_pattern=result.matched_pattern or ""
            )

        return result

    def add_blacklist(self, keywords: List[str]) -> None:
        """
        Add keywords to the blacklist.

        Args:
            keywords: List of keywords to add
        """
        for keyword in keywords:
            if keyword and keyword not in self.blacklist:
                self.blacklist.append(keyword)

        # Recompile patterns to include new blacklist
        self._compile_patterns()

    def remove_blacklist(self, keywords: List[str]) -> None:
        """
        Remove keywords from the blacklist.

        Args:
            keywords: List of keywords to remove
        """
        for keyword in keywords:
            if keyword in self.blacklist:
                self.blacklist.remove(keyword)

        # Recompile patterns
        self._compile_patterns()

    def get_blacklist(self) -> List[str]:
        """Get current blacklist."""
        return list(self.blacklist)

    def clear_blacklist(self) -> None:
        """Clear all blacklist entries."""
        self.blacklist.clear()
        self._compile_patterns()
