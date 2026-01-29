# 实现计划: Linly-Talker Qwen API 集成 (简化版)

**分支**: `002-baseline-tech-spec` | **日期**: 2026-01-29 | **规格**: [spec.md](./spec.md)

## 摘要

在 Linly-Talker 现有代码基础上，**最小化修改**接入 Qwen API，实现数字人对话功能。

**核心原则**: 侵入式修改，非重构式重写。保持简单 (KISS)。

## 核心改动清单

只做 4 件事：

| 序号 | 任务 | 文件 | 说明 |
|------|------|------|------|
| 1 | 安装 dashscope | requirements.txt | 添加 `dashscope>=1.14.0` | [Done] |
| 2 | 配置 .env | .env / .env.example | 管理 API 密钥 | [Done] |
| 3 | 实现 QwenAPI | LLM/Qwen.py | 新增 Qwen API 调用类 | [Done] |
| 4 | 接入 WebUI | webui.py | 修改 LLM 调用逻辑 | [Done] |

**完成情况**:
- **安装依赖**: 已完成。
- **配置 .env**: 已完成，包含 API Key。
- **实现 QwenAPI**: `LLM/Qwen.py` 已实现，并支持 `chat` 接口。
- **接入 WebUI**: 
  - `webui.py` 初始化逻辑已修改，强制使用 `Qwen (API)` 模式。
  - 修复了 `configs.py` 中的配置冲突。
  - 修复了 `webui.py` 中 Dropdown 默认值覆盖初始化模型的问题。
  - 修复了 `LLM/__init__.py` 中 `init_model` 的逻辑隐患。
  - 通过 E2E 测试验证了对话功能正常（非复读机）。

**不做的事**:
- ❌ 不新建 core/ 目录
- ❌ 不新建 config/ 目录
- ❌ 不实现复杂的 vram_manager
- ❌ 不重构现有模块结构
- ❌ 不添加 base.py 抽象接口

## 技术上下文

**硬件约束**: GTX 1660 Ti 6GB，显存 ≤5.5GB
**系统**: Debian 12 + Python 3.10 + CUDA 11.8
**显存控制策略**: 串行执行 + 不加载本地大模型（依赖 Qwen API）

## 实现步骤

### Step 1: 安装依赖

```bash
# 添加到 requirements.txt
dashscope>=1.14.0
python-dotenv>=1.0.0

# 安装
pip install dashscope python-dotenv
```

### Step 2: 配置 .env

创建 `.env.example`:
```bash
# Qwen API 密钥
DASHSCOPE_API_KEY=your-api-key-here
```

创建 `.env` (不提交):
```bash
DASHSCOPE_API_KEY=sk-xxxxxxxx
```

更新 `.gitignore`:
```
.env
.env.local
```

### Step 3: 实现 LLM/Qwen.py

```python
"""
Qwen API 调用实现
简化版：直接调用，不做过度封装
"""
import os
from dotenv import load_dotenv
import dashscope
from dashscope import Generation

# 加载环境变量
load_dotenv()

class Qwen:
    def __init__(self, model="qwen-turbo", api_key=None):
        self.model = model
        dashscope.api_key = api_key or os.getenv("DASHSCOPE_API_KEY")
        if not dashscope.api_key:
            raise ValueError("DASHSCOPE_API_KEY 未设置，请配置 .env 文件")
        self.history = []

    def generate(self, question, system_prompt="你是一个有帮助的数字人助手"):
        """生成回复"""
        messages = [{"role": "system", "content": system_prompt}]

        # 添加历史（最近5轮）
        # history 存储结构: [{"role": "user",...}, {"role": "assistant",...}]
        # 取最后10条消息(即5轮对话)
        for h in self.history[-10:]:
            messages.append(h)

        messages.append({"role": "user", "content": question})

        try:
            response = Generation.call(
                model=self.model,
                messages=messages,
                result_format="message"
            )

            if response.status_code == 200:
                answer = response.output.choices[0].message.content
                # 保存历史
                self.history.append({"role": "user", "content": question})
                self.history.append({"role": "assistant", "content": answer})
                return answer
            else:
                # 记录错误但不中断程序，返回友好提示
                print(f"Qwen API Error: {response.code} - {response.message}")
                return "抱歉，我的大脑暂时短路了，请稍后再试。"

        except Exception as e:
            # 捕获所有异常（如网络中断），返回友好提示
            print(f"Qwen Call Exception: {str(e)}")
            return "抱歉，网络连接似乎有问题，请检查您的网络设置。"

    def clear_history(self):
        """清空历史"""
        self.history = []
```

### Step 4: 修改 webui.py

在 webui.py 中找到 LLM 调用部分，替换为：

```python
from LLM.Qwen import Qwen

# 初始化 Qwen
llm = Qwen(model="qwen-turbo")

# 在对话函数中调用
def chat(user_input, ...):
    response = llm.generate(user_input)
    # 后续 TTS、THG 处理保持不变
    ...
```

## 显存控制

**策略**: 不依赖复杂的显存管理器，而是：

1. **串行执行**: ASR → Qwen API (0显存) → TTS → THG
2. **轻量模型**: 使用项目已有的轻量版模型
3. **简单监控**: 使用 `nvidia-smi` 手动检查

```bash
# 监控命令
watch -n 1 nvidia-smi
```

## 验证步骤

```bash
# 1. 检查依赖
python -c "import dashscope; print('OK')"

# 2. 检查 API 连接
python -c "
from LLM.Qwen import Qwen
q = Qwen()
print(q.generate('你好'))
"

# 3. 启动 WebUI
python webui.py
```

## 风险与兜底

| 风险 | 兜底方案 |
|------|----------|
| API 超时 | 返回 "服务繁忙，请稍后重试" |
| API 密钥无效 | 启动时报错，提示检查 .env |
| 网络不通 | 捕获异常，返回友好提示 |

## 下一步

完成上述 4 步后，运行 `/speckit.tasks` 生成具体任务清单。

---

**计划版本**: 2.0.0 (简化版)
**最后更新**: 2026-01-29
