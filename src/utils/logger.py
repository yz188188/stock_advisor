"""
日志管理模块
使用loguru库
"""

import sys
from pathlib import Path
from loguru import logger
from .config import get_config


def setup_logger():
    """配置日志系统"""
    config = get_config()
    log_config = config.logging_config

    # 移除默认处理器
    logger.remove()

    # 控制台输出
    logger.add(
        sys.stdout,
        format=log_config.get('format', '{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}'),
        level=log_config.get('level', 'INFO'),
        colorize=True
    )

    # 文件输出
    log_path = Path(log_config.get('path', 'logs/stock_advisor.log'))
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger.add(
        str(log_path),
        format=log_config.get('format', '{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}'),
        level=log_config.get('level', 'INFO'),
        rotation=log_config.get('rotation', '1 day'),
        retention=log_config.get('retention', '30 days'),
        compression='zip',
        encoding='utf-8'
    )

    return logger


def get_logger():
    """获取logger实例"""
    return logger
