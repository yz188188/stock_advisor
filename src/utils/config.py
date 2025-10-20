"""
配置加载模块
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, List
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


class Config:
    """配置管理类"""

    def __init__(self, config_path: str = None):
        if config_path is None:
            # 默认配置路径
            root_dir = Path(__file__).parent.parent.parent
            config_path = root_dir / "config" / "config.yaml"

        self.config_path = Path(config_path)
        self._config = self._load_config()
        self._keywords = self._load_keywords()

    def _load_config(self) -> Dict[str, Any]:
        """加载主配置文件"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")

        with open(self.config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        # 替换环境变量
        config = self._replace_env_vars(config)
        return config

    def _load_keywords(self) -> Dict[str, Any]:
        """加载关键词配置"""
        keywords_path = self.config_path.parent / "keywords.yaml"
        if not keywords_path.exists():
            return {}

        with open(keywords_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def _replace_env_vars(self, config: Any) -> Any:
        """递归替换配置中的环境变量"""
        if isinstance(config, dict):
            return {k: self._replace_env_vars(v) for k, v in config.items()}
        elif isinstance(config, list):
            return [self._replace_env_vars(item) for item in config]
        elif isinstance(config, str) and config.startswith('${') and config.endswith('}'):
            # 提取环境变量名
            env_var = config[2:-1]
            return os.getenv(env_var, config)
        return config

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置项（支持点号分隔的路径）"""
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
            if value is None:
                return default
        return value

    def get_keywords(self, key: str = None) -> Any:
        """获取关键词配置"""
        if key is None:
            return self._keywords
        return self._keywords.get(key, [])

    # ========== 快捷访问方法 ==========
    @property
    def anthropic_api_key(self) -> str:
        """获取Anthropic API密钥"""
        return self.get('api.anthropic_api_key') or os.getenv('ANTHROPIC_API_KEY', '')

    @property
    def schedule_times(self) -> List[str]:
        """获取调度时间"""
        return self.get('schedule.times', ['08:00', '12:00', '18:00'])

    @property
    def collector_config(self) -> Dict[str, Any]:
        """获取采集器配置"""
        return self.get('collectors', {})

    @property
    def filter_config(self) -> Dict[str, Any]:
        """获取筛选配置"""
        return self.get('filter', {})

    @property
    def analyzer_config(self) -> Dict[str, Any]:
        """获取分析器配置"""
        return self.get('analyzer', {})

    @property
    def output_config(self) -> Dict[str, Any]:
        """获取输出配置"""
        return self.get('output', {})

    @property
    def database_config(self) -> Dict[str, Any]:
        """获取数据库配置"""
        return self.get('database', {})

    @property
    def logging_config(self) -> Dict[str, Any]:
        """获取日志配置"""
        return self.get('logging', {})

    @property
    def crawler_config(self) -> Dict[str, Any]:
        """获取爬虫配置"""
        return self.get('crawler', {})


# 全局配置实例
_config_instance = None


def get_config() -> Config:
    """获取配置实例（单例模式）"""
    global _config_instance
    if _config_instance is None:
        _config_instance = Config()
    return _config_instance
