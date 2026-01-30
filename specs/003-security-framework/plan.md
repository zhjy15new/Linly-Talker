# Implementation Plan: Security Framework (MVP)

**Branch**: `003-security-framework` | **Date**: 2026-01-30 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/003-security-framework/spec.md`

## Summary

为 Linly-Talker 项目建立轻量级、低侵入的安全防线框架，包含输入过滤（InputGuard）、输出脱敏（OutputSanitizer）、显存监控（VRAMGuard）、临时文件清理（TempCleaner）和安全日志（SecurityLogger）五大核心组件。采用装饰器/工具类形式注入，不修改 webui.py 核心业务逻辑。

## Technical Context

**Language/Version**: Python 3.10 (与项目宪法一致)
**Primary Dependencies**:
- gradio ≥4.0.0 (现有 WebUI 框架)
- nvidia-ml-py ≥11.5.0 (显存监控)
- python-dotenv ≥1.0.0 (环境变量管理)
- logging (Python 标准库，日志轮转)

**Storage**: 文件系统 (logs/security.log, config/security_config.yaml)
**Testing**: pytest + 自定义 e2e_security_test.py
**Target Platform**: Debian 12 Bookworm + GTX 1660 Ti 6GB
**Project Type**: 单体 Gradio 应用扩展模块
**Performance Goals**: 安全模块额外延迟 ≤5ms
**Constraints**:
- 不引入 Redis/SQL/复杂中间件
- 不修改 webui.py 核心逻辑
- 显存监控本身占用可忽略不计

**Scale/Scope**: 单用户/少用户场景，6 个安全组件类

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 宪法原则 | 合规状态 | 说明 |
|----------|----------|------|
| 一、模块化流水线架构 | ✅ 通过 | 安全模块独立于 ASR/LLM/TTS/THG，通过装饰器注入 |
| 二、MVP 优先开发 | ✅ 通过 | 仅实现基础安全功能，不过度设计 |
| 三、严格显存控制 (≤5.5GB) | ✅ 通过 | 安全模块无 GPU 占用，VRAMGuard 使用 pynvml 仅查询不占用 |
| 四、Qwen API 核心集成 | ✅ 通过 | InputGuard 在 API 调用前拦截，不影响 API 调用逻辑 |
| 五、优雅降级与容错 | ✅ 通过 | VRAMGuard 支持降级策略，安全模块失败不影响核心功能 |
| 硬性约束-显存上限 | ✅ 通过 | 安全模块纯 CPU 运行 |
| 硬性约束-禁止本地大模型 | ✅ 通过 | 无 LLM 审核，纯正则过滤 |
| 代码复用原则 | ✅ 通过 | 复用现有 LLM/Qwen.py 结构，装饰器形式扩展 |

**Gate Status**: ✅ 全部通过，可进入 Phase 0

## Project Structure

### Documentation (this feature)

```text
specs/003-security-framework/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output (internal Python interfaces)
└── tasks.md             # Phase 2 output (/speckit.tasks command)
```

### Source Code (repository root)

```text
Linly-Talker/
├── security/                    # 新增：安全模块目录
│   ├── __init__.py              # 模块初始化，导出公共接口
│   ├── input_guard.py           # 输入安全拦截器
│   ├── output_sanitizer.py      # 输出脱敏处理器
│   ├── security_logger.py       # 安全日志记录器
│   ├── temp_cleaner.py          # 临时文件清理器
│   ├── vram_guard.py            # 显存监控守卫
│   ├── decorators.py            # 安全装饰器集合
│   └── config.py                # 安全配置加载
│
├── scripts/
│   └── security-check.sh        # 新增：安全检查脚本
│
├── config/
│   └── security_config.yaml     # 新增：安全配置文件
│
├── logs/
│   └── security.log             # 新增：安全日志文件（运行时生成）
│
├── tests/
│   └── e2e_security_test.py     # 新增：安全端到端测试
│
├── LLM/
│   └── Qwen.py                  # 修改：集成安全装饰器
│
└── webui.py                     # 最小修改：增强清除按钮回调
```

**Structure Decision**: 新建独立 `security/` 模块目录，通过装饰器和工具类形式集成到现有代码。保持 webui.py 和 LLM/Qwen.py 的最小修改原则。

## Complexity Tracking

> **无违规项，无需记录**

本方案完全符合宪法要求，未引入任何额外复杂性。
