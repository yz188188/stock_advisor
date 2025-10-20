"""
关键词筛选和热度分析引擎
"""

import re
from typing import List, Dict, Any, Set
from collections import defaultdict, Counter
from datetime import datetime

import akshare as ak

from ..utils.config import get_config
from ..utils.logger import get_logger
from ..storage.database import get_db

logger = get_logger()


class KeywordFilter:
    """关键词筛选器"""

    def __init__(self):
        self.config = get_config()
        self.keywords = self.config.get_keywords()
        self.filter_config = self.config.filter_config
        self.db = get_db()

        # 股票代码到名称的映射
        self.stock_name_map = {}
        self._load_stock_info()

    def _load_stock_info(self):
        """加载股票基本信息"""
        try:
            # 使用akshare获取A股列表
            df = ak.stock_info_a_code_name()
            self.stock_name_map = dict(zip(df['code'], df['name']))
            logger.info(f"Loaded {len(self.stock_name_map)} stocks")
        except Exception as e:
            logger.error(f"Failed to load stock info: {e}")

    def extract_stocks_from_text(self, text: str) -> Set[str]:
        """
        从文本中提取股票代码和名称

        Args:
            text: 文本内容

        Returns:
            股票代码集合
        """
        stocks = set()

        # 提取股票代码（6位数字）
        code_pattern = r'\b[036]\d{5}\b'
        codes = re.findall(code_pattern, text)
        stocks.update(codes)

        # 提取股票名称
        for code, name in self.stock_name_map.items():
            if name in text and len(name) >= 2:
                stocks.add(code)

        return stocks

    def analyze_mentions(self, data_list: List[Dict[str, Any]], date: datetime) -> List[Dict[str, Any]]:
        """
        分析股票提及情况

        Args:
            data_list: 数据列表（新闻、社交媒体帖子等）
            date: 分析日期

        Returns:
            热门股票列表
        """
        # 统计每个股票的提及次数和情感
        stock_stats = defaultdict(lambda: {
            'mention_count': 0,
            'positive_count': 0,
            'negative_count': 0,
            'neutral_count': 0,
            'sources': []
        })

        for item in data_list:
            content = item.get('content', '') or item.get('title', '')
            if not content:
                continue

            # 提取股票代码
            stocks = self.extract_stocks_from_text(content)

            # 分析情感
            sentiment = self._analyze_sentiment(content)

            for stock_code in stocks:
                stats = stock_stats[stock_code]
                stats['mention_count'] += 1

                if sentiment == 'positive':
                    stats['positive_count'] += 1
                elif sentiment == 'negative':
                    stats['negative_count'] += 1
                else:
                    stats['neutral_count'] += 1

                # 记录来源
                source = item.get('source', 'unknown')
                if source not in stats['sources']:
                    stats['sources'].append(source)

        # 计算热度分数并排序
        hot_stocks = []
        for stock_code, stats in stock_stats.items():
            if stats['mention_count'] < self.filter_config.get('min_mentions', 3):
                continue

            # 排除ST股票
            if self.filter_config.get('exclude_st', True):
                stock_name = self.stock_name_map.get(stock_code, '')
                if 'ST' in stock_name:
                    continue

            # 计算热度分数（考虑提及次数和情感倾向）
            heat_score = (
                stats['mention_count'] * 1.0 +
                stats['positive_count'] * 0.5 -
                stats['negative_count'] * 0.3
            )

            stock_name = self.stock_name_map.get(stock_code, stock_code)

            hot_stocks.append({
                'stock_code': stock_code,
                'stock_name': stock_name,
                'heat_score': heat_score,
                **stats
            })

            # 保存到数据库
            try:
                self.db.upsert_stock_mention(
                    stock_code=stock_code,
                    date=date,
                    mention_count=stats['mention_count'],
                    positive_count=stats['positive_count'],
                    negative_count=stats['negative_count'],
                    neutral_count=stats['neutral_count'],
                    heat_score=heat_score
                )
            except Exception as e:
                logger.error(f"Failed to save stock mention: {e}")

        # 按热度排序并返回Top N
        top_n = self.filter_config.get('top_n', 20)
        hot_stocks.sort(key=lambda x: x['heat_score'], reverse=True)

        return hot_stocks[:top_n]

    def _analyze_sentiment(self, text: str) -> str:
        """
        简单的情感分析

        Args:
            text: 文本内容

        Returns:
            情感倾向 (positive/negative/neutral)
        """
        positive_keywords = self.keywords.get('trend_keywords', {}).get('positive', [])
        negative_keywords = self.keywords.get('trend_keywords', {}).get('negative', [])

        positive_score = sum(1 for kw in positive_keywords if kw in text)
        negative_score = sum(1 for kw in negative_keywords if kw in text)

        if positive_score > negative_score:
            return 'positive'
        elif negative_score > positive_score:
            return 'negative'
        else:
            return 'neutral'

    def filter_by_keywords(self, data_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        根据关键词过滤数据

        Args:
            data_list: 数据列表

        Returns:
            过滤后的数据列表
        """
        market_keywords = self.keywords.get('market_keywords', [])
        exclude_keywords = self.keywords.get('exclude_keywords', [])

        filtered = []
        for item in data_list:
            content = item.get('content', '') or item.get('title', '')

            # 检查排除关键词
            if any(kw in content for kw in exclude_keywords):
                continue

            # 检查市场关键词或包含股票代码
            has_market_keyword = any(kw in content for kw in market_keywords)
            has_stock = len(self.extract_stocks_from_text(content)) > 0

            if has_market_keyword or has_stock:
                filtered.append(item)

        return filtered
