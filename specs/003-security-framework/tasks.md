# Tasks: Security Framework (MVP)

**Input**: Design documents from `/specs/003-security-framework/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Included (e2e_security_test.py specified in Acceptance Test Plan)

**Organization**: Tasks grouped by user story for independent implementation and testing

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1-US9)
- Exact file paths included in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and security module structure

- [x] T001 Create security module directory structure: `security/__init__.py`, `security/config.py`
- [x] T002 [P] Create `config/security_config.yaml` with default configuration
- [x] T003 [P] Create `logs/` directory with `.gitkeep`
- [x] T004 [P] Update `.gitignore` to exclude `logs/*.log` and ensure `.env` is ignored
- [x] T005 Copy interface definitions from `specs/003-security-framework/contracts/interfaces.py` to `security/interfaces.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before user stories

**⚠️ CRITICAL**: SecurityLogger is foundational - all other components depend on it for logging

- [x] T006 Implement SecurityConfig loader in `security/config.py` (load from YAML, provide defaults)
- [x] T007 Implement SecurityLogger in `security/security_logger.py` (RotatingFileHandler, 10MB, 5 backups)
- [x] T008 Implement SecurityException hierarchy in `security/exceptions.py` (SecurityException, InputBlockedException, VRAMWarningException)
- [x] T009 Create security module exports in `security/__init__.py`

**Checkpoint**: Foundation ready - SecurityLogger available for all components

---

## Phase 3: User Story 1 - 输入安全防护 (Priority: P1) 🎯 MVP

**Goal**: 自动拦截 XSS、SQL注入、命令注入等常见攻击

**Independent Test**: 发送 `<script>` 或 `DROP TABLE` 验证拦截功能

### Tests for User Story 1

- [x] T010 [P] [US1] Create XSS attack test cases (10+) in `tests/e2e_security_test.py::TestInputGuard::test_xss_*`
- [x] T011 [P] [US1] Create SQL injection test cases (10+) in `tests/e2e_security_test.py::TestInputGuard::test_sql_*`
- [x] T012 [P] [US1] Create command injection test cases (5+) in `tests/e2e_security_test.py::TestInputGuard::test_cmd_*`
- [x] T013 [P] [US1] Create normal input passthrough test in `tests/e2e_security_test.py::TestInputGuard::test_normal_input`

### Implementation for User Story 1

- [x] T014 [US1] Implement InputGuard class in `security/input_guard.py` with XSS_PATTERNS, SQL_PATTERNS, CMD_PATTERNS
- [x] T015 [US1] Implement `check()` method with regex matching and blacklist support
- [x] T016 [US1] Implement `add_blacklist()` and `remove_blacklist()` methods
- [x] T017 [US1] Add performance optimization: precompile patterns in `_compile_patterns()`
- [x] T018 [US1] Integrate SecurityLogger for blocked input logging (call `log_blocked_input`)

**Checkpoint**: InputGuard independently testable - run `pytest tests/e2e_security_test.py::TestInputGuard -v`

---

## Phase 4: User Story 2 - 敏感信息脱敏 (Priority: P1)

**Goal**: 自动脱敏 LLM 输出中的手机号和身份证号

**Independent Test**: 让 LLM 返回包含 `13812345678` 的文本，验证显示为 `138****5678`

### Tests for User Story 2

- [x] T019 [P] [US2] Create phone number sanitize tests in `tests/e2e_security_test.py::TestOutputSanitizer::test_phone_*`
- [x] T020 [P] [US2] Create ID card sanitize tests (18-digit) in `tests/e2e_security_test.py::TestOutputSanitizer::test_id_card_18`
- [x] T021 [P] [US2] Create ID card sanitize tests (15-digit) in `tests/e2e_security_test.py::TestOutputSanitizer::test_id_card_15`
- [x] T022 [P] [US2] Create no-change passthrough test in `tests/e2e_security_test.py::TestOutputSanitizer::test_no_sensitive_data`

### Implementation for User Story 2

- [x] T023 [US2] Implement OutputSanitizer class in `security/output_sanitizer.py` with PHONE_PATTERN, ID_CARD_PATTERN
- [x] T024 [US2] Implement `sanitize()` method with regex replacement
- [x] T025 [US2] Implement `sanitize_with_result()` method returning SanitizeResult with metrics
- [x] T026 [US2] Add 15-digit ID card support: `(\d{6})\d{6}(\d{3})` pattern

**Checkpoint**: OutputSanitizer independently testable - run `pytest tests/e2e_security_test.py::TestOutputSanitizer -v`

---

## Phase 5: User Story 3 - 显存安全监控 (Priority: P1)

**Goal**: 显存 >90% 时通过 gr.Warning 阻断操作，支持优雅降级

**Independent Test**: 模拟高显存占用场景，验证告警触发

### Tests for User Story 3

- [x] T027 [P] [US3] Create VRAM status query test in `tests/e2e_security_test.py::TestVRAMGuard::test_get_status`
- [x] T028 [P] [US3] Create warning threshold test in `tests/e2e_security_test.py::TestVRAMGuard::test_warning_threshold`
- [x] T029 [P] [US3] Create degradation mode test in `tests/e2e_security_test.py::TestVRAMGuard::test_degradation_mode`

### Implementation for User Story 3

- [x] T030 [US3] Implement VRAMGuard class in `security/vram_guard.py` with pynvml initialization (package: nvidia-ml-py)
- [x] T031 [US3] Implement `get_status()` method returning VRAMStatus dataclass
- [x] T032 [US3] Implement `check_before_operation()` method with threshold check
- [x] T033 [US3] Implement `set_threshold()` method for configurable warning level
- [x] T034 [US3] Add graceful degradation logic: return DegradationMode (CPU_MODE, LOW_RES, BLOCKED)
- [x] T035 [US3] Add `__del__` cleanup for pynvml shutdown

**Checkpoint**: VRAMGuard independently testable - run `pytest tests/e2e_security_test.py::TestVRAMGuard -v`

---

## Phase 6: User Story 4 - API 密钥安全管理 (Priority: P2)

**Goal**: 强制 API 密钥从 .env 读取，禁止硬编码

**Independent Test**: 验证 .env 缺失时抛出明确错误

### Tests for User Story 4

- [x] T036 [P] [US4] Create env loading success test in `tests/e2e_security_test.py::TestKeyManagement::test_env_load_success`
- [x] T037 [P] [US4] Create env missing error test in `tests/e2e_security_test.py::TestKeyManagement::test_env_missing_error`

### Implementation for User Story 4

- [x] T038 [US4] Update `security/config.py` to validate DASHSCOPE_API_KEY presence on load
- [x] T039 [US4] Implement key masking utility: `mask_key(key)` → `sk-a***` (first 4 chars + ***)
- [x] T040 [US4] Add startup validation in SecurityManager to check all required keys

**Checkpoint**: Key management testable - run `pytest tests/e2e_security_test.py::TestKeyManagement -v`

---

## Phase 7: User Story 5 - 临时文件清理 (Priority: P2)

**Goal**: 自动清理 temp/ 目录下超过 1 小时的音视频文件

**Independent Test**: 检查 temp/ 目录在一段时间后的文件数量

### Tests for User Story 5

- [x] T041 [P] [US5] Create single clean test in `tests/e2e_security_test.py::TestTempCleaner::test_clean_once`
- [x] T042 [P] [US5] Create skip-in-use file test in `tests/e2e_security_test.py::TestTempCleaner::test_skip_in_use`
- [x] T043 [P] [US5] Create background thread test in `tests/e2e_security_test.py::TestTempCleaner::test_background_thread`

### Implementation for User Story 5

- [x] T044 [US5] Implement TempCleaner class in `security/temp_cleaner.py` with configurable temp_dir, max_age, interval
- [x] T045 [US5] Implement `clean_once()` method with pathlib.glob and mtime check
- [x] T046 [US5] Implement `start_background()` with threading.Thread (daemon=True)
- [x] T047 [US5] Implement `stop()` method with threading.Event
- [x] T048 [US5] Implement `is_running()` status check method
- [x] T049 [US5] Add OSError handling for in-use files (skip gracefully)

**Checkpoint**: TempCleaner independently testable - run `pytest tests/e2e_security_test.py::TestTempCleaner -v`

---

## Phase 8: User Story 6 - 安全日志记录 (Priority: P2)

**Goal**: 所有安全事件记录到 security.log，支持自动轮转

**Independent Test**: 触发安全事件验证日志记录完整性

### Tests for User Story 6

- [x] T050 [P] [US6] Create log event test in `tests/e2e_security_test.py::TestSecurityLogger::test_log_event`
- [x] T051 [P] [US6] Create log rotation test in `tests/e2e_security_test.py::TestSecurityLogger::test_log_rotation`
- [x] T052 [P] [US6] Create sensitive data exclusion test in `tests/e2e_security_test.py::TestSecurityLogger::test_no_sensitive_data`

### Implementation for User Story 6

- [x] T053 [US6] Enhance SecurityLogger with all event type methods: `log_event()`, `log_rate_limited()`, `log_temp_cleaned()`
- [x] T054 [US6] Add input text truncation in `log_blocked_input()` (max 50 chars + "...")
- [x] T055 [US6] Add sensitive data filtering: never log full API keys or complete conversation content
- [x] T056 [US6] Add log format validation: `%(asctime)s | %(levelname)s | %(message)s`

**Checkpoint**: SecurityLogger fully testable - run `pytest tests/e2e_security_test.py::TestSecurityLogger -v`

---

## Phase 9: User Story 7 - 基础限流保护 (Priority: P3)

**Goal**: 基础请求限流，防止资源滥用

**Independent Test**: 快速连续发送 10 次请求验证限流

### Tests for User Story 7

- [x] T057 [P] [US7] Create rate limit trigger test in `tests/e2e_security_test.py::TestRateLimit::test_rate_limit_trigger`
- [x] T058 [P] [US7] Create rate limit reset test in `tests/e2e_security_test.py::TestRateLimit::test_rate_limit_reset`

### Implementation for User Story 7

- [x] T059 [US7] Implement RateLimiter class in `security/rate_limiter.py` with sliding window counter
- [x] T060 [US7] Implement `check_rate_limit()` method returning (allowed: bool, retry_after: int)
- [x] T061 [US7] Add Gradio concurrency_limit configuration guidance in `security/config.py` comments

**Checkpoint**: RateLimiter testable - run `pytest tests/e2e_security_test.py::TestRateLimit -v`

---

## Phase 10: User Story 8 - 对话历史安全清理 (Priority: P3)

**Goal**: 一键销毁对话历史，彻底清空内存

**Independent Test**: 点击清除按钮后检查 history 是否彻底清空

### Tests for User Story 8

- [x] T062 [P] [US8] Create history clear test in `tests/e2e_security_test.py::TestHistoryClear::test_clear_history`
- [x] T063 [P] [US8] Create gc trigger test in `tests/e2e_security_test.py::TestHistoryClear::test_gc_triggered`

### Implementation for User Story 8

- [x] T064 [US8] Implement `clear_history_enhanced()` function in `security/history_cleaner.py`
- [x] T065 [US8] Add gc.collect() call after history.clear()
- [x] T066 [US8] Add SecurityLogger event logging for HISTORY_CLEARED

**Checkpoint**: History cleaner testable - run `pytest tests/e2e_security_test.py::TestHistoryClear -v`

---

## Phase 11: User Story 9 - 依赖漏洞扫描 (Priority: P3)

**Goal**: 自动化脚本扫描依赖漏洞和 .env 误提交风险

**Independent Test**: 运行 security-check.sh 验证输出

### Tests for User Story 9

- [x] T067 [P] [US9] Create script execution test in `tests/e2e_security_test.py::TestSecurityCheck::test_script_runs`
- [x] T068 [P] [US9] Create gitignore check test in `tests/e2e_security_test.py::TestSecurityCheck::test_gitignore_check`

### Implementation for User Story 9

- [x] T069 [US9] Create `scripts/security-check.sh` with pip-audit dependency check
- [x] T070 [US9] Add .gitignore validation for .env protection
- [x] T071 [US9] Add git tracking check for .env file
- [x] T072 [US9] Make script executable: `chmod +x scripts/security-check.sh`

**Checkpoint**: Security check script testable - run `./scripts/security-check.sh`

---

## Phase 12: Integration & Decorators

**Purpose**: Create decorators and integrate with existing code

- [x] T073 Implement `@secure_llm_call` decorator in `security/decorators.py` (input check + output sanitize)
- [x] T074 Implement `@vram_protected` decorator in `security/decorators.py` (VRAM check + gr.Warning)
- [x] T075 Implement SecurityManager facade class in `security/manager.py` (initialize/shutdown all components)
- [x] T076 Create integration test for full decorator chain in `tests/e2e_security_test.py::TestIntegration`

**Checkpoint**: All decorators ready for integration

---

## Phase 13: Application Integration

**Purpose**: Integrate security module with existing Linly-Talker code

- [x] T077 Add security module import and initialization in `webui.py` (at startup)
- [x] T078 Apply `@secure_llm_call` decorator to chat method in `LLM/Qwen.py`
- [x] T079 Apply `@vram_protected` decorator to `Talker_response` function reference
- [x] T080 Replace clear button callback with `clear_history_enhanced()` in `webui.py`
- [x] T081 Start TempCleaner background thread in `webui.py` startup
- [x] T082 Add graceful shutdown hook for SecurityManager in `webui.py`

**Checkpoint**: Full integration complete

---

## Phase 14: Polish & Validation

**Purpose**: Final validation and documentation

- [x] T083 [P] Run full test suite: `pytest tests/e2e_security_test.py -v`
- [x] T084 [P] Run security check script: `./scripts/security-check.sh`
- [x] T085 [P] Validate quickstart.md examples work correctly
- [x] T086 Update `security/__init__.py` with clean public API exports
- [x] T087 Add inline documentation and type hints to all security modules
- [x] T088 Performance validation: verify security overhead ≤5ms (Result: 0.0215ms - PASS)

---

## Dependencies & Execution Order

### Phase Dependencies

```
Phase 1 (Setup) ──────────────────────────────────────────────────────┐
                                                                       │
Phase 2 (Foundational: SecurityLogger) ◄──────────────────────────────┘
         │
         ├──► Phase 3 (US1: InputGuard) ────────────────┐
         ├──► Phase 4 (US2: OutputSanitizer) ───────────┤
         ├──► Phase 5 (US3: VRAMGuard) ─────────────────┤
         ├──► Phase 6 (US4: Key Management) ────────────┤
         ├──► Phase 7 (US5: TempCleaner) ───────────────┤  Can run in
         ├──► Phase 8 (US6: SecurityLogger enhance) ────┤  parallel
         ├──► Phase 9 (US7: RateLimiter) ───────────────┤
         ├──► Phase 10 (US8: HistoryClear) ─────────────┤
         └──► Phase 11 (US9: security-check.sh) ────────┘
                                                         │
Phase 12 (Decorators) ◄──────────────────────────────────┘
         │
Phase 13 (Application Integration) ◄─────────────────────┘
         │
Phase 14 (Polish & Validation) ◄─────────────────────────┘
```

### User Story Dependencies

| Story | Depends On | Can Parallel With |
|-------|------------|-------------------|
| US1 (InputGuard) | Phase 2 | US2, US3, US4, US5, US6, US7, US8, US9 |
| US2 (OutputSanitizer) | Phase 2 | US1, US3, US4, US5, US6, US7, US8, US9 |
| US3 (VRAMGuard) | Phase 2 | US1, US2, US4, US5, US6, US7, US8, US9 |
| US4 (Key Management) | Phase 2 | US1, US2, US3, US5, US6, US7, US8, US9 |
| US5 (TempCleaner) | Phase 2 | US1, US2, US3, US4, US6, US7, US8, US9 |
| US6 (SecurityLogger) | Phase 2 | US1, US2, US3, US4, US5, US7, US8, US9 |
| US7 (RateLimiter) | Phase 2 | US1, US2, US3, US4, US5, US6, US8, US9 |
| US8 (HistoryClear) | Phase 2 | US1, US2, US3, US4, US5, US6, US7, US9 |
| US9 (security-check.sh) | Phase 2 | US1, US2, US3, US4, US5, US6, US7, US8 |

### Parallel Opportunities per Phase

**Phase 1 (Setup)**:
```
T002, T003, T004 can run in parallel (different files)
```

**Phase 3 (US1 Tests)**:
```
T010, T011, T012, T013 can run in parallel (same test file, different test classes)
```

**All User Story Phases (3-11)**:
```
All 9 user stories can be implemented in parallel after Phase 2 completes
```

---

## Implementation Strategy

### MVP First (P1 Stories Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (SecurityLogger)
3. Complete Phase 3: US1 - InputGuard (P1)
4. Complete Phase 4: US2 - OutputSanitizer (P1)
5. Complete Phase 5: US3 - VRAMGuard (P1)
6. **STOP and VALIDATE**: Run `pytest tests/e2e_security_test.py -v -k "InputGuard or OutputSanitizer or VRAMGuard"`
7. Complete Phase 12: Decorators
8. Complete Phase 13: Integration
9. Deploy MVP with core security features

### Incremental Delivery

| Increment | Stories | Value Delivered |
|-----------|---------|-----------------|
| MVP | US1 + US2 + US3 | 输入防护 + 输出脱敏 + 显存监控 |
| +P2 | US4 + US5 + US6 | 密钥管理 + 文件清理 + 完整日志 |
| +P3 | US7 + US8 + US9 | 限流 + 历史清理 + 漏洞扫描 |

### Single Developer Strategy

1. Phase 1 → Phase 2 → Phase 3 → Phase 4 → Phase 5 (MVP Core)
2. Phase 12 (Decorators) → Phase 13 (Integration)
3. Validate MVP works end-to-end
4. Phase 6 → Phase 7 → Phase 8 (P2 Stories)
5. Phase 9 → Phase 10 → Phase 11 (P3 Stories)
6. Phase 14 (Polish)

---

## Summary

| Metric | Value |
|--------|-------|
| Total Tasks | 88 |
| Setup Tasks | 5 |
| Foundational Tasks | 4 |
| US1 (InputGuard) Tasks | 9 |
| US2 (OutputSanitizer) Tasks | 8 |
| US3 (VRAMGuard) Tasks | 9 |
| US4 (Key Management) Tasks | 5 |
| US5 (TempCleaner) Tasks | 9 |
| US6 (SecurityLogger) Tasks | 7 |
| US7 (RateLimiter) Tasks | 5 |
| US8 (HistoryClear) Tasks | 5 |
| US9 (security-check.sh) Tasks | 6 |
| Integration Tasks | 10 |
| Polish Tasks | 6 |
| Parallel Opportunities | 45+ tasks marked [P] |
| MVP Scope | US1 + US2 + US3 (26 tasks) |

---

## Notes

- All [P] tasks can run in parallel within their phase
- Each user story is independently testable after completion
- SecurityLogger (Phase 2) is the critical path - all components depend on it
- Test tasks use pytest with class-based organization
- Integration phase requires all P1 stories complete
- Run `pytest -v` after each story completion to validate
