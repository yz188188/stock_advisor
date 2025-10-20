"""
Google Gemini AI分析器
使用Google GenAI SDK
"""

from google import genai
from google.genai import types

from .base_ai import BaseAIAnalyzer
from ..utils.config import get_config
from ..utils.logger import get_logger

logger = get_logger()


class GeminiAnalyzer(BaseAIAnalyzer):
    """Google Gemini分析器"""

    def __init__(self):
        super().__init__()
        self.config = get_config()

        # 获取API密钥
        api_key = self.config.get('api.gemini_api_key')
        if not api_key or api_key == 'your_gemini_api_key_here':
            raise ValueError("GEMINI_API_KEY not configured in .env")

        # 初始化Gemini客户端
        self.client = genai.Client(api_key=api_key)

        # 获取模型配置（仅当provider=gemini时使用ai.model，否则使用默认Gemini模型）
        provider = self.config.get('ai.provider', '').lower()
        if provider == 'gemini':
            self.model_name = self.config.get('ai.model', 'gemini-2.0-flash-exp')
        else:
            # 如果配置的provider不是gemini，使用默认Gemini模型
            self.model_name = 'gemini-2.0-flash-exp'

        logger.info(f"Initialized Gemini analyzer with model: {self.model_name}")

    def _call_ai(self, prompt: str, max_tokens: int = 4096, temperature: float = 0.7) -> str:
        """
        调用Google Gemini API

        Args:
            prompt: 提示词
            max_tokens: 最大token数
            temperature: 温度参数

        Returns:
            AI生成的文本
        """
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    max_output_tokens=max_tokens,
                    temperature=temperature,
                )
            )

            # 获取生成的文本
            return response.text

        except Exception as e:
            logger.error(f"Failed to call Gemini API: {e}")
            raise
