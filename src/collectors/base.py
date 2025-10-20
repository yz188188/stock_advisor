"""
基础爬虫类
提供反爬虫策略和重试机制
"""

import time
import random
from typing import Optional, Dict, Any
from abc import ABC, abstractmethod

import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from retrying import retry

from ..utils.config import get_config
from ..utils.logger import get_logger

logger = get_logger()


class BaseCollector(ABC):
    """基础采集器抽象类"""

    def __init__(self):
        self.config = get_config()
        self.crawler_config = self.config.crawler_config
        self.ua = UserAgent()
        self.session = self._create_session()

    def _create_session(self) -> requests.Session:
        """创建带配置的Session"""
        session = requests.Session()
        session.headers.update(self._get_headers())

        # 代理配置
        if self.crawler_config.get('use_proxy', False):
            proxies = self.crawler_config.get('proxy_pool', [])
            if proxies:
                proxy = random.choice(proxies)
                session.proxies.update(proxy)

        return session

    def _get_headers(self) -> Dict[str, str]:
        """生成随机请求头"""
        return {
            'User-Agent': self.ua.random,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }

    def _delay(self):
        """请求延迟"""
        delay = self.crawler_config.get('request_delay', 2)
        time.sleep(delay + random.uniform(0, 1))

    @retry(stop_max_attempt_number=3, wait_exponential_multiplier=1000, wait_exponential_max=10000)
    def _fetch(self, url: str, method: str = 'GET', **kwargs) -> requests.Response:
        """
        发起HTTP请求（带重试）

        Args:
            url: 请求URL
            method: 请求方法
            **kwargs: 额外的请求参数

        Returns:
            Response对象
        """
        timeout = self.crawler_config.get('timeout', 30)

        try:
            # 更新headers
            if 'headers' in kwargs:
                headers = self._get_headers()
                headers.update(kwargs['headers'])
                kwargs['headers'] = headers
            else:
                kwargs['headers'] = self._get_headers()

            logger.debug(f"Fetching {method} {url}")
            response = self.session.request(method, url, timeout=timeout, **kwargs)
            response.raise_for_status()

            self._delay()
            return response

        except requests.RequestException as e:
            logger.error(f"Request failed: {url}, error: {e}")
            raise

    def _parse_html(self, html: str) -> BeautifulSoup:
        """解析HTML"""
        return BeautifulSoup(html, 'lxml')

    @abstractmethod
    def collect(self, **kwargs) -> list:
        """
        采集数据（子类必须实现）

        Returns:
            采集到的数据列表
        """
        pass

    def extract_stock_codes(self, text: str) -> list:
        """
        从文本中提取股票代码

        支持格式：
        - 600000
        - SH600000
        - 000001.SZ
        """
        import re
        patterns = [
            r'\b(?:SH|SZ|BJ)?[036]\d{5}\b',  # 6位股票代码
            r'\b[036]\d{5}\.(?:SH|SZ|BJ)\b',  # 带市场后缀
        ]

        codes = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            codes.extend(matches)

        # 标准化代码格式
        normalized = []
        for code in codes:
            # 移除市场前缀和后缀
            code = code.replace('SH', '').replace('SZ', '').replace('BJ', '').replace('.', '')
            if len(code) == 6 and code.isdigit():
                normalized.append(code)

        return list(set(normalized))

    def close(self):
        """关闭Session"""
        if self.session:
            self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
