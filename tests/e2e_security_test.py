"""
End-to-End Security Tests
==========================

Comprehensive tests for the Security Framework.

Run with: pytest tests/e2e_security_test.py -v
"""

import gc
import os
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from security import (
    SecurityConfig,
    SecurityCheckResult,
    SanitizeResult,
    AttackType,
    DegradationMode,
    InputBlockedException,
    VRAMWarningException,
)
from security.input_guard import InputGuard
from security.output_sanitizer import OutputSanitizer
from security.vram_guard import VRAMGuard
from security.temp_cleaner import TempCleaner
from security.security_logger import SecurityLogger
from security.history_cleaner import clear_history_enhanced, HistoryCleaner
from security.manager import SecurityManager
from security.config import mask_key, validate_required_keys


# =============================================================================
# TestInputGuard - XSS, SQL Injection, Command Injection Tests
# =============================================================================

class TestInputGuard:
    """Tests for InputGuard - US1: 输入安全防护"""

    @pytest.fixture
    def guard(self):
        """Create InputGuard instance for testing."""
        return InputGuard()

    # -------------------------------------------------------------------------
    # XSS Attack Tests (T010)
    # -------------------------------------------------------------------------

    def test_xss_script_tag(self, guard):
        """Detect <script> tag XSS attack."""
        result = guard.check("<script>alert('xss')</script>")
        assert not result.is_safe
        assert result.attack_type == AttackType.XSS

    def test_xss_script_tag_with_attributes(self, guard):
        """Detect <script> tag with attributes."""
        result = guard.check('<script src="evil.js"></script>')
        assert not result.is_safe
        assert result.attack_type == AttackType.XSS

    def test_xss_javascript_protocol(self, guard):
        """Detect javascript: protocol."""
        result = guard.check('Click <a href="javascript:alert(1)">here</a>')
        assert not result.is_safe
        assert result.attack_type == AttackType.XSS

    def test_xss_onerror_handler(self, guard):
        """Detect onerror event handler."""
        result = guard.check('<img src="x" onerror="alert(1)">')
        assert not result.is_safe
        assert result.attack_type == AttackType.XSS

    def test_xss_onload_handler(self, guard):
        """Detect onload event handler."""
        result = guard.check('<body onload="malicious()">')
        assert not result.is_safe
        assert result.attack_type == AttackType.XSS

    def test_xss_iframe_tag(self, guard):
        """Detect <iframe> tag."""
        result = guard.check('<iframe src="evil.com"></iframe>')
        assert not result.is_safe
        assert result.attack_type == AttackType.XSS

    def test_xss_svg_onload(self, guard):
        """Detect SVG with onload."""
        result = guard.check('<svg onload="alert(1)">')
        assert not result.is_safe
        assert result.attack_type == AttackType.XSS

    def test_xss_img_onerror(self, guard):
        """Detect img with onerror."""
        result = guard.check('<img src=x onerror=alert(1)>')
        assert not result.is_safe
        assert result.attack_type == AttackType.XSS

    def test_xss_case_insensitive(self, guard):
        """XSS detection is case insensitive."""
        result = guard.check('<SCRIPT>alert(1)</SCRIPT>')
        assert not result.is_safe
        assert result.attack_type == AttackType.XSS

    def test_xss_object_tag(self, guard):
        """Detect <object> tag."""
        result = guard.check('<object data="evil.swf"></object>')
        assert not result.is_safe
        assert result.attack_type == AttackType.XSS

    # -------------------------------------------------------------------------
    # SQL Injection Tests (T011)
    # -------------------------------------------------------------------------

    def test_sql_drop_table(self, guard):
        """Detect DROP TABLE injection."""
        result = guard.check("'; DROP TABLE users; --")
        assert not result.is_safe
        assert result.attack_type == AttackType.SQL_INJECTION

    def test_sql_delete_from(self, guard):
        """Detect DELETE FROM injection."""
        result = guard.check("DELETE FROM users WHERE 1=1")
        assert not result.is_safe
        assert result.attack_type == AttackType.SQL_INJECTION

    def test_sql_update_set(self, guard):
        """Detect UPDATE SET injection."""
        result = guard.check("UPDATE users SET admin=1")
        assert not result.is_safe
        assert result.attack_type == AttackType.SQL_INJECTION

    def test_sql_insert_into(self, guard):
        """Detect INSERT INTO injection."""
        result = guard.check("INSERT INTO users VALUES ('admin', 'pass')")
        assert not result.is_safe
        assert result.attack_type == AttackType.SQL_INJECTION

    def test_sql_union_select(self, guard):
        """Detect UNION SELECT injection."""
        result = guard.check("1 UNION SELECT * FROM passwords")
        assert not result.is_safe
        assert result.attack_type == AttackType.SQL_INJECTION

    def test_sql_comment_injection(self, guard):
        """Detect SQL comment injection."""
        result = guard.check("admin'; --")
        assert not result.is_safe
        assert result.attack_type == AttackType.SQL_INJECTION

    def test_sql_or_always_true(self, guard):
        """Detect OR 1=1 injection."""
        result = guard.check("' OR '1'='1")
        assert not result.is_safe
        assert result.attack_type == AttackType.SQL_INJECTION

    def test_sql_drop_database(self, guard):
        """Detect DROP DATABASE injection."""
        result = guard.check("DROP DATABASE production")
        assert not result.is_safe
        assert result.attack_type == AttackType.SQL_INJECTION

    def test_sql_truncate_table(self, guard):
        """Detect TRUNCATE TABLE injection."""
        result = guard.check("TRUNCATE TABLE logs")
        assert not result.is_safe
        assert result.attack_type == AttackType.SQL_INJECTION

    def test_sql_case_insensitive(self, guard):
        """SQL detection is case insensitive."""
        result = guard.check("drop table USERS")
        assert not result.is_safe
        assert result.attack_type == AttackType.SQL_INJECTION

    # -------------------------------------------------------------------------
    # Command Injection Tests (T012)
    # -------------------------------------------------------------------------

    def test_cmd_subshell(self, guard):
        """Detect $() subshell injection."""
        result = guard.check("$(rm -rf /)")
        assert not result.is_safe
        assert result.attack_type == AttackType.CMD_INJECTION

    def test_cmd_backticks(self, guard):
        """Detect backtick command injection."""
        result = guard.check("`cat /etc/passwd`")
        assert not result.is_safe
        assert result.attack_type == AttackType.CMD_INJECTION

    def test_cmd_pipe(self, guard):
        """Detect pipe command injection."""
        result = guard.check("input | cat /etc/passwd")
        assert not result.is_safe
        assert result.attack_type == AttackType.CMD_INJECTION

    def test_cmd_and_chain(self, guard):
        """Detect && command chain."""
        result = guard.check("echo ok && rm -rf /")
        assert not result.is_safe
        assert result.attack_type == AttackType.CMD_INJECTION

    def test_cmd_or_chain(self, guard):
        """Detect || command chain."""
        result = guard.check("false || malicious")
        assert not result.is_safe
        assert result.attack_type == AttackType.CMD_INJECTION

    # -------------------------------------------------------------------------
    # Normal Input Tests (T013)
    # -------------------------------------------------------------------------

    def test_normal_input_chinese(self, guard):
        """Normal Chinese text should pass."""
        result = guard.check("你好，请问今天天气如何？")
        assert result.is_safe
        assert result.attack_type is None

    def test_normal_input_english(self, guard):
        """Normal English text should pass."""
        result = guard.check("Hello, how are you today?")
        assert result.is_safe

    def test_normal_input_mixed(self, guard):
        """Mixed language text should pass."""
        result = guard.check("我想学习 Python programming")
        assert result.is_safe

    def test_normal_input_numbers(self, guard):
        """Text with numbers should pass."""
        result = guard.check("我的订单号是 12345678")
        assert result.is_safe

    def test_normal_input_empty(self, guard):
        """Empty input should pass."""
        result = guard.check("")
        assert result.is_safe

    def test_normal_input_whitespace(self, guard):
        """Whitespace-only input should pass."""
        result = guard.check("   \n\t  ")
        assert result.is_safe

    def test_check_time_recorded(self, guard):
        """Check time should be recorded."""
        result = guard.check("test input")
        assert result.check_time_ms >= 0

    # -------------------------------------------------------------------------
    # Blacklist Tests
    # -------------------------------------------------------------------------

    def test_blacklist_add(self, guard):
        """Test adding keywords to blacklist."""
        guard.add_blacklist(["forbidden_word"])
        result = guard.check("This contains forbidden_word")
        assert not result.is_safe
        assert result.attack_type == AttackType.BLACKLIST

    def test_blacklist_remove(self, guard):
        """Test removing keywords from blacklist."""
        guard.add_blacklist(["temp_word"])
        guard.remove_blacklist(["temp_word"])
        result = guard.check("This contains temp_word")
        assert result.is_safe

    def test_check_and_raise(self, guard):
        """Test check_and_raise raises exception."""
        with pytest.raises(InputBlockedException):
            guard.check_and_raise("<script>alert(1)</script>")


# =============================================================================
# TestOutputSanitizer - Phone and ID Card Masking Tests
# =============================================================================

class TestOutputSanitizer:
    """Tests for OutputSanitizer - US2: 敏感信息脱敏"""

    @pytest.fixture
    def sanitizer(self):
        """Create OutputSanitizer instance for testing."""
        return OutputSanitizer()

    # -------------------------------------------------------------------------
    # Phone Number Tests (T019)
    # -------------------------------------------------------------------------

    def test_phone_basic(self, sanitizer):
        """Basic phone number masking."""
        result = sanitizer.sanitize("我的电话是13812345678")
        assert result == "我的电话是138****5678"

    def test_phone_multiple(self, sanitizer):
        """Multiple phone numbers."""
        result = sanitizer.sanitize("电话1: 13912345678, 电话2: 15887654321")
        assert "139****5678" in result
        assert "158****4321" in result

    def test_phone_all_carriers(self, sanitizer):
        """Test various carrier prefixes."""
        # China Mobile (134-139, 150-152, 157-159, 182-184, 187-188)
        assert "134****5678" in sanitizer.sanitize("13412345678")
        assert "150****5678" in sanitizer.sanitize("15012345678")
        # China Unicom (130-132, 155-156, 185-186)
        assert "130****5678" in sanitizer.sanitize("13012345678")
        assert "155****5678" in sanitizer.sanitize("15512345678")
        # China Telecom (133, 153, 180-181, 189)
        assert "133****5678" in sanitizer.sanitize("13312345678")
        assert "189****5678" in sanitizer.sanitize("18912345678")

    def test_phone_in_sentence(self, sanitizer):
        """Phone number in context."""
        text = "请拨打客服电话13612345678联系我们"
        result = sanitizer.sanitize(text)
        assert "136****5678" in result
        assert "请拨打客服电话" in result
        assert "联系我们" in result

    # -------------------------------------------------------------------------
    # ID Card Tests - 18 digit (T020)
    # -------------------------------------------------------------------------

    def test_id_card_18_basic(self, sanitizer):
        """Basic 18-digit ID card masking."""
        result = sanitizer.sanitize("身份证号：110101199001011234")
        assert result == "身份证号：110101********1234"

    def test_id_card_18_with_x(self, sanitizer):
        """18-digit ID card with X check digit."""
        result = sanitizer.sanitize("身份证：11010119900101123X")
        assert "110101********123X" in result

    def test_id_card_18_lowercase_x(self, sanitizer):
        """18-digit ID card with lowercase x check digit."""
        result = sanitizer.sanitize("身份证：11010119900101123x")
        assert "110101********123x" in result

    def test_id_card_18_multiple(self, sanitizer):
        """Multiple ID cards."""
        text = "身份证1: 110101199001011234, 身份证2: 320102198512151234"
        result = sanitizer.sanitize(text)
        assert "110101********1234" in result
        assert "320102********1234" in result

    # -------------------------------------------------------------------------
    # ID Card Tests - 15 digit (T021)
    # -------------------------------------------------------------------------

    def test_id_card_15_basic(self, sanitizer):
        """Basic 15-digit ID card masking."""
        result = sanitizer.sanitize("旧身份证：110101900101123")
        assert "110101******123" in result

    def test_id_card_15_in_context(self, sanitizer):
        """15-digit ID card in context."""
        text = "他的身份证号是110101900101456，请核实"
        result = sanitizer.sanitize(text)
        assert "110101******456" in result

    # -------------------------------------------------------------------------
    # No Change Tests (T022)
    # -------------------------------------------------------------------------

    def test_no_sensitive_data(self, sanitizer):
        """Text without sensitive data unchanged."""
        text = "今天天气很好，适合出门散步。"
        result = sanitizer.sanitize(text)
        assert result == text

    def test_empty_string(self, sanitizer):
        """Empty string unchanged."""
        assert sanitizer.sanitize("") == ""

    def test_none_input(self, sanitizer):
        """None input handled."""
        assert sanitizer.sanitize(None) is None

    def test_sanitize_with_result(self, sanitizer):
        """Test sanitize_with_result returns metrics."""
        result = sanitizer.sanitize_with_result("电话13812345678")
        assert isinstance(result, SanitizeResult)
        assert result.replacements == 1
        assert result.sanitize_time_ms >= 0
        assert "138****5678" in result.sanitized_text

    def test_has_sensitive_data(self, sanitizer):
        """Test has_sensitive_data detection."""
        assert sanitizer.has_sensitive_data("电话13812345678")
        assert not sanitizer.has_sensitive_data("普通文本")


# =============================================================================
# TestVRAMGuard - GPU Memory Monitoring Tests
# =============================================================================

class TestVRAMGuard:
    """Tests for VRAMGuard - US3: 显存安全监控"""

    @pytest.fixture
    def guard(self):
        """Create VRAMGuard instance for testing."""
        return VRAMGuard()

    # -------------------------------------------------------------------------
    # Status Tests (T027)
    # -------------------------------------------------------------------------

    def test_get_status(self, guard):
        """Test get_status returns VRAMStatus."""
        status = guard.get_status()
        assert hasattr(status, 'used_mb')
        assert hasattr(status, 'total_mb')
        assert hasattr(status, 'free_mb')
        assert hasattr(status, 'usage_percent')
        assert hasattr(status, 'is_warning')

    def test_status_values_valid(self, guard):
        """Status values are valid."""
        status = guard.get_status()
        assert status.used_mb >= 0
        assert status.total_mb >= 0
        assert status.free_mb >= 0
        assert 0.0 <= status.usage_percent <= 1.0

    # -------------------------------------------------------------------------
    # Threshold Tests (T028)
    # -------------------------------------------------------------------------

    def test_warning_threshold_default(self, guard):
        """Default warning threshold is 90%."""
        assert guard.warning_threshold == 0.90

    def test_set_threshold(self, guard):
        """Test setting custom threshold."""
        guard.set_threshold(0.85)
        assert guard.warning_threshold == 0.85

    def test_set_threshold_invalid(self, guard):
        """Invalid threshold raises error."""
        with pytest.raises(ValueError):
            guard.set_threshold(1.5)
        with pytest.raises(ValueError):
            guard.set_threshold(-0.1)

    # -------------------------------------------------------------------------
    # Degradation Tests (T029)
    # -------------------------------------------------------------------------

    def test_check_before_operation_returns_tuple(self, guard):
        """check_before_operation returns (bool, str, DegradationMode)."""
        allowed, message, mode = guard.check_before_operation("test_op")
        assert isinstance(allowed, bool)
        assert isinstance(message, str)
        assert isinstance(mode, DegradationMode)

    def test_degradation_mode_types(self, guard):
        """All degradation modes are valid."""
        assert DegradationMode.NONE.value == "NONE"
        assert DegradationMode.CPU_MODE.value == "CPU_MODE"
        assert DegradationMode.LOW_RES.value == "LOW_RES"
        assert DegradationMode.BLOCKED.value == "BLOCKED"


# =============================================================================
# TestKeyManagement - API Key Security Tests
# =============================================================================

class TestKeyManagement:
    """Tests for Key Management - US4: API 密钥安全管理"""

    # -------------------------------------------------------------------------
    # Env Loading Tests (T036, T037)
    # -------------------------------------------------------------------------

    def test_env_load_success(self):
        """Test successful env loading when key exists."""
        with patch.dict(os.environ, {'DASHSCOPE_API_KEY': 'sk-test123'}):
            result = validate_required_keys()
            assert result['valid']
            assert len(result['missing']) == 0

    def test_env_missing_error(self):
        """Test error when required key is missing."""
        with patch.dict(os.environ, {}, clear=True):
            # Remove the key if it exists
            os.environ.pop('DASHSCOPE_API_KEY', None)
            result = validate_required_keys()
            assert not result['valid']
            assert 'DASHSCOPE_API_KEY' in result['missing']

    def test_mask_key_normal(self):
        """Test key masking."""
        assert mask_key("sk-abc123xyz789") == "sk-a***"

    def test_mask_key_short(self):
        """Test masking short key."""
        assert mask_key("abc") == "***"

    def test_mask_key_empty(self):
        """Test masking empty key."""
        assert mask_key("") == "***"


# =============================================================================
# TestTempCleaner - Temporary File Cleanup Tests
# =============================================================================

class TestTempCleaner:
    """Tests for TempCleaner - US5: 临时文件清理"""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing."""
        with tempfile.TemporaryDirectory() as td:
            yield td

    @pytest.fixture
    def cleaner(self, temp_dir):
        """Create TempCleaner instance."""
        return TempCleaner(
            temp_dir=temp_dir,
            max_age_seconds=1,  # 1 second for testing
            interval_seconds=1
        )

    # -------------------------------------------------------------------------
    # Clean Once Tests (T041)
    # -------------------------------------------------------------------------

    def test_clean_once_empty_dir(self, cleaner, temp_dir):
        """Cleaning empty directory returns 0."""
        deleted = cleaner.clean_once()
        assert deleted == 0

    def test_clean_once_old_files(self, cleaner, temp_dir):
        """Old files are deleted."""
        # Create a test file
        test_file = Path(temp_dir) / "old_file.txt"
        test_file.write_text("test")

        # Set modification time to past
        old_time = time.time() - 10
        os.utime(test_file, (old_time, old_time))

        deleted = cleaner.clean_once()
        assert deleted == 1
        assert not test_file.exists()

    def test_clean_once_new_files(self, cleaner, temp_dir):
        """New files are not deleted."""
        test_file = Path(temp_dir) / "new_file.txt"
        test_file.write_text("test")

        deleted = cleaner.clean_once()
        assert deleted == 0
        assert test_file.exists()

    # -------------------------------------------------------------------------
    # Skip In-Use Tests (T042)
    # -------------------------------------------------------------------------

    def test_skip_in_use(self, cleaner, temp_dir):
        """In-use files are skipped gracefully."""
        # This test simulates the behavior - actual in-use file testing
        # is platform-dependent
        test_file = Path(temp_dir) / "test.txt"
        test_file.write_text("test")

        # Set old time
        old_time = time.time() - 10
        os.utime(test_file, (old_time, old_time))

        # Clean should succeed (file not actually in use)
        deleted = cleaner.clean_once()
        assert deleted == 1

    # -------------------------------------------------------------------------
    # Background Thread Tests (T043)
    # -------------------------------------------------------------------------

    def test_background_thread_start(self, cleaner):
        """Background thread starts correctly."""
        cleaner.start_background()
        assert cleaner.is_running()
        cleaner.stop()

    def test_background_thread_stop(self, cleaner):
        """Background thread stops correctly."""
        cleaner.start_background()
        cleaner.stop()
        assert not cleaner.is_running()

    def test_background_thread_double_start(self, cleaner):
        """Double start does not create multiple threads."""
        cleaner.start_background()
        cleaner.start_background()  # Should be no-op
        assert cleaner.is_running()
        cleaner.stop()


# =============================================================================
# TestSecurityLogger - Security Event Logging Tests
# =============================================================================

class TestSecurityLogger:
    """Tests for SecurityLogger - US6: 安全日志记录"""

    @pytest.fixture
    def log_dir(self):
        """Create temporary log directory."""
        with tempfile.TemporaryDirectory() as td:
            yield td

    @pytest.fixture
    def logger(self, log_dir):
        """Create SecurityLogger instance."""
        log_path = os.path.join(log_dir, "security.log")
        return SecurityLogger(log_path=log_path)

    # -------------------------------------------------------------------------
    # Log Event Tests (T050)
    # -------------------------------------------------------------------------

    def test_log_event(self, logger, log_dir):
        """Test logging security event."""
        from security.interfaces import SecurityEvent, SecurityEventType
        from datetime import datetime

        event = SecurityEvent(
            timestamp=datetime.now(),
            event_type=SecurityEventType.INPUT_BLOCKED,
            severity="WARNING",
            message="Test event"
        )
        logger.log_event(event)

        # Verify log file exists and contains event
        log_file = Path(log_dir) / "security.log"
        assert log_file.exists()
        content = log_file.read_text()
        assert "INPUT_BLOCKED" in content

    def test_log_blocked_input(self, logger, log_dir):
        """Test logging blocked input."""
        logger.log_blocked_input(
            input_text="<script>alert(1)</script>",
            reason="XSS detected",
            attack_type=AttackType.XSS
        )

        log_file = Path(log_dir) / "security.log"
        content = log_file.read_text()
        assert "INPUT_BLOCKED" in content
        assert "XSS" in content

    def test_log_vram_warning(self, logger, log_dir):
        """Test logging VRAM warning."""
        logger.log_vram_warning(usage_percent=95.5, action="blocked_video")

        log_file = Path(log_dir) / "security.log"
        content = log_file.read_text()
        assert "VRAM_WARNING" in content
        assert "95.5" in content

    # -------------------------------------------------------------------------
    # Log Rotation Tests (T051)
    # -------------------------------------------------------------------------

    def test_log_rotation_config(self, log_dir):
        """Test log rotation configuration."""
        log_path = os.path.join(log_dir, "security.log")
        logger = SecurityLogger(
            log_path=log_path,
            max_bytes=1024,  # 1KB for testing
            backup_count=3
        )
        assert logger.max_bytes == 1024
        assert logger.backup_count == 3

    # -------------------------------------------------------------------------
    # Sensitive Data Exclusion Tests (T052)
    # -------------------------------------------------------------------------

    def test_no_sensitive_data_in_log(self, logger, log_dir):
        """Sensitive data is filtered from logs."""
        # Log with sensitive details
        from security.interfaces import SecurityEvent, SecurityEventType
        from datetime import datetime

        event = SecurityEvent(
            timestamp=datetime.now(),
            event_type=SecurityEventType.CONFIG_LOADED,
            severity="INFO",
            message="Config loaded",
            details={'api_key': 'sk-secret123', 'normal': 'value'}
        )
        logger.log_event(event)

        log_file = Path(log_dir) / "security.log"
        content = log_file.read_text()
        assert "sk-secret123" not in content
        assert "FILTERED" in content


# =============================================================================
# TestHistoryClear - Conversation History Clearing Tests
# =============================================================================

class TestHistoryClear:
    """Tests for History Clearing - US8: 对话历史安全清理"""

    # -------------------------------------------------------------------------
    # Clear History Tests (T062)
    # -------------------------------------------------------------------------

    def test_clear_history(self):
        """Test history clearing."""
        history = [{"role": "user", "content": "Hello"}]
        result, _ = clear_history_enhanced(history, log_event=False)
        assert result == []
        assert len(history) == 0

    def test_clear_history_none(self):
        """Test clearing None history."""
        result, _ = clear_history_enhanced(None, log_event=False)
        assert result == []

    # -------------------------------------------------------------------------
    # GC Trigger Tests (T063)
    # -------------------------------------------------------------------------

    def test_gc_triggered(self):
        """Test garbage collection is triggered."""
        history = [{"data": "x" * 1000} for _ in range(100)]
        with patch.object(gc, 'collect') as mock_gc:
            clear_history_enhanced(history, force_gc=True, log_event=False)
            mock_gc.assert_called_once()

    def test_gc_not_triggered_when_disabled(self):
        """Test GC not triggered when disabled."""
        history = []
        with patch.object(gc, 'collect') as mock_gc:
            clear_history_enhanced(history, force_gc=False, log_event=False)
            mock_gc.assert_not_called()


# =============================================================================
# TestSecurityCheck - Security Check Script Tests
# =============================================================================

class TestSecurityCheck:
    """Tests for Security Check Script - US9: 依赖漏洞扫描"""

    # -------------------------------------------------------------------------
    # Script Execution Tests (T067)
    # -------------------------------------------------------------------------

    def test_script_exists(self):
        """Security check script exists."""
        script_path = Path(__file__).parent.parent / "scripts" / "security-check.sh"
        assert script_path.exists()

    def test_script_executable(self):
        """Security check script is executable."""
        script_path = Path(__file__).parent.parent / "scripts" / "security-check.sh"
        assert os.access(script_path, os.X_OK)

    # -------------------------------------------------------------------------
    # Gitignore Check Tests (T068)
    # -------------------------------------------------------------------------

    def test_gitignore_exists(self):
        """gitignore file exists."""
        gitignore_path = Path(__file__).parent.parent / ".gitignore"
        assert gitignore_path.exists()

    def test_env_in_gitignore(self):
        """'.env' is in .gitignore."""
        gitignore_path = Path(__file__).parent.parent / ".gitignore"
        content = gitignore_path.read_text()
        assert ".env" in content


# =============================================================================
# TestIntegration - Full Integration Tests
# =============================================================================

class TestIntegration:
    """Integration tests for the full security framework."""

    def test_security_manager_lifecycle(self):
        """Test SecurityManager initialize and shutdown."""
        manager = SecurityManager()
        config = SecurityConfig()

        manager.initialize(config)
        assert manager.is_initialized

        # Components available
        assert manager.get_input_guard() is not None
        assert manager.get_output_sanitizer() is not None
        assert manager.get_security_logger() is not None

        manager.shutdown()
        assert not manager.is_initialized

    def test_full_input_output_chain(self):
        """Test full input validation and output sanitization chain."""
        guard = InputGuard()
        sanitizer = OutputSanitizer()

        # Safe input
        user_input = "你好，请问今天天气如何？"
        result = guard.check(user_input)
        assert result.is_safe

        # Simulate LLM response with sensitive data
        llm_output = "好的，我的电话是13812345678，有问题可以联系我。"
        sanitized = sanitizer.sanitize(llm_output)
        assert "138****5678" in sanitized

    def test_attack_blocked_and_logged(self):
        """Test attack is blocked and logged."""
        with tempfile.TemporaryDirectory() as log_dir:
            log_path = os.path.join(log_dir, "test.log")
            logger = SecurityLogger(log_path=log_path)
            guard = InputGuard(logger=logger)

            # Attempt XSS attack
            with pytest.raises(InputBlockedException):
                guard.check_and_raise("<script>alert(1)</script>")

            # Verify logged
            content = Path(log_path).read_text()
            assert "INPUT_BLOCKED" in content


# =============================================================================
# Run tests
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
