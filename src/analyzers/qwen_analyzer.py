"""
阿里云通义千问AI分析器
使用DashScope API
"""

import dashscope
from dashscope import Generation

from .base_ai import BaseAIAnalyzer
from ..utils.config import get_config
from ..utils.logger import get_logger

logger = get_logger()


class QwenAnalyzer(BaseAIAnalyzer):
    """阿里云通义千问分析器"""

    def __init__(self):
        super().__init__()
        self.config = get_config()

        # 获取API密钥
        api_key = self.config.get('api.qwen_api_key')
        if not api_key or api_key == 'your_qwen_api_key_here':
            raise ValueError("QWEN_API_KEY not configured in .env")

        dashscope.api_key = api_key

        # 获取模型配置
        self.model_name = self.config.get('ai.model', 'qwen-plus')
        logger.info(f"Initialized Qwen analyzer with model: {self.model_name}")

    def _call_ai(self, prompt: str, max_tokens: int = 4096, temperature: float = 0.7) -> str:
        """
        调用通义千问API

        Args:
            prompt: 提示词
            max_tokens: 最大token数
            temperature: 温度参数

        Returns:
            AI生成的文本
        """
        try:
            response = Generation.call(
                model=self.model_name,
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                result_format='message'
            )

            if response.status_code == 200:
                # 获取生成的文本
                result = response.output.choices[0].message.content
                return result
            else:
                error_msg = f"Qwen API error: {response.code} - {response.message}"
                logger.error(error_msg)
                raise Exception(error_msg)

        except Exception as e:
            logger.error(f"Failed to call Qwen API: {e}")
            raise
