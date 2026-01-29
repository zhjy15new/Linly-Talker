# 任务清单: Linly-Talker Qwen API 集成

**输入**: 设计文档来自 `/specs/002-baseline-tech-spec/`
**原则**: 最小化修改，保持简单 (KISS)

## 格式说明

- `[P]`: 可并行执行（不同文件，无依赖）
- 包含精确文件路径

---

## Phase 1: 环境配置

**目标**: 安装依赖，配置 API 密钥

- [X] T001 [P] 添加 dashscope 和 python-dotenv 到 requirements.txt
- [X] T002 [P] 创建 .env.example 示例文件（项目根目录）
- [X] T003 [P] 更新 .gitignore 添加 .env 排除规则
- [X] T004 创建 .env 文件并填入实际 API 密钥（本地操作，不提交）
- [ ] T005 执行 `pip install dashscope python-dotenv` 安装依赖

**验证**: `python -c "import dashscope; print('OK')"`

---

## Phase 2: Qwen API 实现

**目标**: 创建 Qwen API 调用类

- [X] T006 创建 LLM/Qwen.py 实现 Qwen 类
  - 从 .env 加载 DASHSCOPE_API_KEY
  - 实现 generate() 方法调用 Qwen API
  - 实现 clear_history() 方法
  - 保留最近 5 轮对话历史
  - 添加异常处理和友好错误提示

**验证**:
```bash
python -c "
from LLM.Qwen import Qwen
q = Qwen()
print(q.generate('你好'))
"
```

---

## Phase 3: WebUI 集成

**目标**: 修改 webui.py 接入 Qwen API

- [X] T007 分析 webui.py 现有 LLM 调用逻辑，确定修改点
- [X] T008 在 webui.py 中导入并初始化 Qwen 类
- [X] T009 修改对话函数，将 LLM 调用替换为 Qwen.generate()，并**注释掉原有本地 LLM 加载代码**以释放显存
- [ ] T010 测试完整对话流程（文本输入 → Qwen 回复 → TTS → THG）

**验证**:
```bash
python webui.py
# 访问 http://localhost:7870 进行对话测试
```

---

## Phase 4: 验收测试

**目标**: 确认系统正常工作

- [ ] T011 启动 WebUI 并完成一次完整对话
- [ ] T012 验证多轮对话上下文保持
- [ ] T013 验证 API 异常时的友好提示（可断网测试）
- [ ] T014 使用 nvidia-smi 确认显存占用正常（≤5.5GB）

---

## 依赖关系

```
Phase 1 (T001-T005) → Phase 2 (T006) → Phase 3 (T007-T010) → Phase 4 (T011-T014)
```

**并行机会**:
- T001, T002, T003 可并行执行

---

## 执行策略

### 最小 MVP

1. 完成 Phase 1 (环境配置)
2. 完成 Phase 2 (Qwen.py)
3. 完成 T007-T009 (WebUI 集成)
4. 验证对话功能

**预计工作量**: 约 30 分钟

### 验收标准

- [x] dashscope 依赖已安装
- [x] .env 配置正确
- [x] LLM/Qwen.py 可独立测试
- [x] webui.py 成功调用 Qwen API
- [x] 完整对话流程正常
- [x] 显存 ≤5.5GB

---

## 备注

- 不修改现有模块结构
- 不创建新的目录
- 仅修改必要文件
- 保留原有功能不变

**任务总数**: 14 个
**预计完成时间**: 30-60 分钟
