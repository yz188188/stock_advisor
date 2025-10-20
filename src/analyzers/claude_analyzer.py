"""
Claude AI分析器
使用Anthropic Claude API
"""

from anthropic import Anthropic

from .base_ai import BaseAIAnalyzer
from ..utils.config import get_config
from ..utils.logger import get_logger

logger = get_logger()


class ClaudeAnalyzer(BaseAIAnalyzer):
    """Claude分析器"""

    def __init__(self):
        super().__init__()
        self.config = get_config()

        # 获取API密钥
        api_key = self.config.get('api.anthropic_api_key')
        if not api_key or api_key == 'your_anthropic_api_key_here':
            raise ValueError("ANTHROPIC_API_KEY not configured in .env")

        self.client = Anthropic(api_key=api_key)
        self.model_name = self.config.get('ai.model', 'claude-3-5-sonnet-20241022')
        logger.info(f"Initialized Claude analyzer with model: {self.model_name}")

    def _call_ai(self, prompt: str, max_tokens: int = 4096, temperature: float = 0.7) -> str:
        """
        调用Claude API

        Args:
            prompt: 提示词
            max_tokens: 最大token数
            temperature: 温度参数

        Returns:
            AI生成的文本
        """
        try:
            response = self.client.messages.create(
                model=self.model_name,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[{"role": "user", "content": prompt}]
            )

            return response.content[0].text

        except Exception as e:
            logger.error(f"Failed to call Claude API: {e}")
            raise
