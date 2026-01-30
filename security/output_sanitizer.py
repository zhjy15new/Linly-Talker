"""
Output Sanitizer
=================

Automatically masks sensitive information in text output:
- Phone numbers (Chinese mobile)
- ID card numbers (15-digit and 18-digit)
"""

import re
import time
from typing import Pattern

from .interfaces import (
    IOutputSanitizer,
    SanitizeResult,
)


class OutputSanitizer(IOutputSanitizer):
    """
    Output sanitizer for masking sensitive information.

    Automatically detects and masks:
    - Chinese mobile phone numbers: 138****5678
    - 18-digit ID cards: 110101********1234
    - 15-digit ID cards: 110101******123
    """

    # Chinese mobile phone number pattern
    # Matches: 1[3-9]X XXXX XXXX (11 digits starting with 1[3-9])
    PHONE_PATTERN: Pattern = re.compile(r'(1[3-9]\d)\d{4}(\d{4})')
    PHONE_REPLACEMENT = r'\1****\2'

    # 18-digit ID card pattern
    # Format: 6 digits (region) + 8 digits (birth date) + 4 digits (sequence + check)
    ID_CARD_18_PATTERN: Pattern = re.compile(r'(\d{6})\d{8}(\d{3}[\dXx])')
    ID_CARD_18_REPLACEMENT = r'\1********\2'

    # 15-digit ID card pattern (legacy format)
    # Format: 6 digits (region) + 6 digits (birth date) + 3 digits (sequence)
    ID_CARD_15_PATTERN: Pattern = re.compile(r'(\d{6})\d{6}(\d{3})(?!\d)')
    ID_CARD_15_REPLACEMENT = r'\1******\2'

    def __init__(
        self,
        mask_phone: bool = True,
        mask_id_card: bool = True
    ):
        """
        Initialize OutputSanitizer.

        Args:
            mask_phone: Whether to mask phone numbers
            mask_id_card: Whether to mask ID card numbers
        """
        self.mask_phone = mask_phone
        self.mask_id_card = mask_id_card

    def sanitize(self, text: str) -> str:
        """
        Sanitize text by masking sensitive information.

        Args:
            text: Input text to sanitize

        Returns:
            str: Sanitized text with masked sensitive data
        """
        if not text:
            return text

        result = text

        # Mask ID cards FIRST (18-digit first, then 15-digit)
        # This prevents phone pattern from incorrectly matching digits within ID cards
        if self.mask_id_card:
            result = self.ID_CARD_18_PATTERN.sub(self.ID_CARD_18_REPLACEMENT, result)
            result = self.ID_CARD_15_PATTERN.sub(self.ID_CARD_15_REPLACEMENT, result)

        # Mask phone numbers AFTER ID cards
        if self.mask_phone:
            result = self.PHONE_PATTERN.sub(self.PHONE_REPLACEMENT, result)

        return result

    def sanitize_with_result(self, text: str) -> SanitizeResult:
        """
        Sanitize text and return detailed result.

        Args:
            text: Input text to sanitize

        Returns:
            SanitizeResult: Contains original text, sanitized text,
                          replacement count, and processing time
        """
        start_time = time.perf_counter()

        if not text:
            return SanitizeResult(
                original_text=text or "",
                sanitized_text=text or "",
                replacements=0,
                sanitize_time_ms=0.0
            )

        # Count replacements
        replacements = 0
        result = text

        # Mask ID cards FIRST (prevents phone pattern from incorrectly matching)
        if self.mask_id_card:
            new_result, count = self.ID_CARD_18_PATTERN.subn(self.ID_CARD_18_REPLACEMENT, result)
            replacements += count
            result = new_result

            new_result, count = self.ID_CARD_15_PATTERN.subn(self.ID_CARD_15_REPLACEMENT, result)
            replacements += count
            result = new_result

        # Mask phone numbers AFTER ID cards
        if self.mask_phone:
            new_result, count = self.PHONE_PATTERN.subn(self.PHONE_REPLACEMENT, result)
            replacements += count
            result = new_result

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        return SanitizeResult(
            original_text=text,
            sanitized_text=result,
            replacements=replacements,
            sanitize_time_ms=elapsed_ms
        )

    def has_sensitive_data(self, text: str) -> bool:
        """
        Check if text contains sensitive data without modifying it.

        Args:
            text: Text to check

        Returns:
            bool: True if sensitive data detected
        """
        if not text:
            return False

        if self.mask_phone and self.PHONE_PATTERN.search(text):
            return True

        if self.mask_id_card:
            if self.ID_CARD_18_PATTERN.search(text):
                return True
            if self.ID_CARD_15_PATTERN.search(text):
                return True

        return False
