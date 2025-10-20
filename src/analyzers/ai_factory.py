"""
AI分析器工厂
根据配置选择合适的AI提供商
"""

from .base_ai import BaseAIAnalyzer
from .claude_analyzer import ClaudeAnalyzer
from .qwen_analyzer import QwenAnalyzer
from .gemini_analyzer import GeminiAnalyzer
from .ollama_analyzer import OllamaAnalyzer
from ..utils.config import get_config
from ..utils.logger import get_logger

logger = get_logger()


def get_ai_analyzer() -> BaseAIAnalyzer:
    """
    根据配置获取AI分析器实例

    Returns:
        AI分析器实例

    Raises:
        ValueError: 如果提供商不支持或配置错误
    """
    config = get_config()
    provider = config.get('ai.provider', 'qwen').lower()

    logger.info(f"Loading AI analyzer: {provider}")

    try:
        if provider == 'claude':
            return ClaudeAnalyzer()
        elif provider == 'qwen':
            return QwenAnalyzer()
        elif provider == 'gemini':
            return GeminiAnalyzer()
        elif provider == 'ollama':
            return OllamaAnalyzer()
        else:
            raise ValueError(f"Unsupported AI provider: {provider}. "
                           f"Supported: claude, qwen, gemini, ollama")

    except ValueError as e:
        # API密钥未配置等错误
        logger.error(f"Failed to initialize {provider} analyzer: {e}")
        logger.info("Trying fallback to Ollama (if available)...")

        # 尝试fallback到Ollama
        if provider != 'ollama':
            try:
                return OllamaAnalyzer()
            except Exception as fallback_error:
                logger.error(f"Fallback to Ollama also failed: {fallback_error}")

        raise ValueError(f"Cannot initialize any AI analyzer. Please configure at least one: {e}")


# 向后兼容：保留旧的AIAnalyzer类名
AIAnalyzer = get_ai_analyzer
