"""
Qwen API 调用实现
使用 dashscope SDK 调用阿里云 Qwen API
替代本地 Qwen 模型，节省显存
"""
import os
import re
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# Security decorator (optional, graceful fallback)
try:
    from security.decorators import secure_llm_call
    SECURITY_AVAILABLE = True
except ImportError:
    SECURITY_AVAILABLE = False
    # Fallback: no-op decorator
    def secure_llm_call(func):
        return func

# 延迟导入 dashscope，避免未安装时启动失败
_dashscope = None
_Generation = None

def _init_dashscope():
    """延迟初始化 dashscope"""
    global _dashscope, _Generation
    if _dashscope is None:
        try:
            import dashscope
            from dashscope import Generation
            _dashscope = dashscope
            _Generation = Generation
        except ImportError:
            raise ImportError(
                "dashscope 未安装，请运行: pip install dashscope>=1.14.0"
            )
    return _dashscope, _Generation


class Qwen:
    """
    Qwen API 调用类

    兼容原有 Qwen 类接口，支持:
    - generate(question, system_prompt) -> str
    - chat(system_prompt, message, history) -> (str, list)
    - clear_history()
    """

    def __init__(self, mode='api', model_path=None, prefix_prompt='请用少于25个字回答以下问题\n\n'):
        """
        初始化 Qwen API 客户端

        Args:
            mode: 兼容参数，忽略（始终使用 API 模式）
            model_path: 兼容参数，忽略（使用 qwen-flash）
            prefix_prompt: 提示词前缀
        """
        self.model = "qwen-flash"
        self.prefix_prompt = prefix_prompt
        self.history = []
        self._api_key = None
        self._initialized = False

    def _ensure_initialized(self):
        """确保 API 已初始化"""
        if self._initialized:
            return True

        dashscope, _ = _init_dashscope()
        self._api_key = os.getenv("DASHSCOPE_API_KEY")

        if not self._api_key:
            print("[Qwen API] 警告: DASHSCOPE_API_KEY 未设置，请配置 .env 文件")
            return False

        dashscope.api_key = self._api_key
        self._initialized = True
        return True

    @secure_llm_call
    def generate(self, question, system_prompt="你是一个有帮助的数字人助手"):
        """
        生成回复

        Args:
            question: 用户问题
            system_prompt: 系统提示词

        Returns:
            str: 模型回复，出错时返回友好提示
        """
        # 检查初始化
        if not self._ensure_initialized():
            return "抱歉，API 密钥未配置，请检查 .env 文件中的 DASHSCOPE_API_KEY。"

        _, Generation = _init_dashscope()

        # 构建消息
        messages = [{"role": "system", "content": system_prompt}]

        # 添加历史对话（最近5轮 = 10条消息）
        for h in self.history[-10:]:
            messages.append(h)

        # 添加当前问题
        full_question = self.prefix_prompt + question if self.prefix_prompt else question
        messages.append({"role": "user", "content": full_question})

        try:
            response = Generation.call(
                model=self.model,
                messages=messages,
                result_format="message",
                timeout=30  # 30秒超时
            )

            if response.status_code == 200:
                answer = response.output.choices[0].message.content
                # 保存历史（不含 prefix_prompt，保持历史干净）
                self.history.append({"role": "user", "content": question})
                self.history.append({"role": "assistant", "content": answer})
                return answer
            else:
                # API 返回错误
                error_msg = f"Qwen API Error: {response.code} - {response.message}"
                print(f"[Qwen API] {error_msg}")
                return "抱歉，我的大脑暂时短路了，请稍后再试。"

        except Exception as e:
            # 网络异常或其他错误
            error_msg = str(e)
            print(f"[Qwen API] Exception: {error_msg}")

            # 根据错误类型返回不同提示
            if "timeout" in error_msg.lower() or "timed out" in error_msg.lower():
                return "抱歉，服务响应超时，请稍后再试。"
            elif "connection" in error_msg.lower() or "network" in error_msg.lower():
                return "抱歉，网络连接似乎有问题，请检查您的网络设置。"
            else:
                return "抱歉，服务暂时不可用，请稍后再试。"

    def chat(self, system_prompt, message, history):
        """
        聊天接口（兼容 webui.py 调用）

        Args:
            system_prompt: 系统提示词
            message: 用户消息
            history: 对话历史列表 [(user_msg, assistant_msg), ...]

        Returns:
            tuple: (回复文本, 更新后的历史)
        """
        response = self.generate(message, system_prompt)
        history.append((message, response))
        return response, history

    def clear_history(self):
        """清空对话历史"""
        self.history = []


def test():
    """测试 Qwen API"""
    print("测试 Qwen API...")
    llm = Qwen()
    answer = llm.generate("你好，请介绍一下你自己")
    print(f"回复: {answer}")

    # 测试多轮对话
    answer2 = llm.generate("你能做什么？")
    print(f"回复2: {answer2}")

    # 清空历史
    llm.clear_history()
    print("历史已清空")


if __name__ == '__main__':
    test()
