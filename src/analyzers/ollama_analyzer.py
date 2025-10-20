"""
Ollama本地模型分析器
使用本地运行的开源大模型
"""

import requests
from typing import Dict, Any

from .base_ai import BaseAIAnalyzer
from ..utils.config import get_config
from ..utils.logger import get_logger

logger = get_logger()


class OllamaAnalyzer(BaseAIAnalyzer):
    """Ollama本地模型分析器"""

    def __init__(self):
        super().__init__()
        self.config = get_config()

        # 获取Ollama配置
        self.base_url = self.config.get('ai.ollama_base_url', 'http://localhost:11434')
        self.model_name = self.config.get('ai.model', 'qwen2.5:latest')

        # 测试连接
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                logger.info(f"Connected to Ollama at {self.base_url}")
                logger.info(f"Using model: {self.model_name}")
            else:
                logger.warning(f"Ollama connection test failed: {response.status_code}")
        except Exception as e:
            logger.warning(f"Could not connect to Ollama: {e}")
            logger.info("Please ensure Ollama is running: https://ollama.ai")

    def _call_ai(self, prompt: str, max_tokens: int = 4096, temperature: float = 0.7) -> str:
        """
        调用Ollama本地API

        Args:
            prompt: 提示词
            max_tokens: 最大token数 (Ollama使用num_predict参数)
            temperature: 温度参数

        Returns:
            AI生成的文本
        """
        try:
            url = f"{self.base_url}/api/generate"
            payload = {
                "model": self.model_name,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                }
            }

            response = requests.post(url, json=payload, timeout=180)

            if response.status_code == 200:
                result = response.json()
                return result.get('response', '')
            else:
                error_msg = f"Ollama API error: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)

        except requests.exceptions.Timeout:
            error_msg = "Ollama request timeout (180s). Model may be too slow or not loaded."
            logger.error(error_msg)
            raise Exception(error_msg)
        except requests.exceptions.ConnectionError:
            error_msg = f"Cannot connect to Ollama at {self.base_url}. Is Ollama running?"
            logger.error(error_msg)
            raise Exception(error_msg)
        except Exception as e:
            logger.error(f"Failed to call Ollama API: {e}")
            raise
