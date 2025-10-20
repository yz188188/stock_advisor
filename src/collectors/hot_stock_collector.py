"""
热门股票数据采集器
使用AkShare获取实时热门股票
"""

from datetime import datetime
from typing import List, Dict, Any

import akshare as ak
import pandas as pd

from ..utils.logger import get_logger

logger = get_logger()


class HotStockCollector:
    """热门股票采集器"""

    def collect_hot_stocks(self, limit: int = 20) -> List[Dict[str, Any]]:
        """
        采集实时热门股票（基于东方财富热度排名）

        Returns:
            热门股票列表
        """
        hot_stocks = []

        try:
            # 清除代理设置以避免ProxyError
            import os
            proxy_keys = [k for k in os.environ.keys() if 'proxy' in k.lower()]
            old_proxies = {k: os.environ.pop(k) for k in proxy_keys}

            # 使用东方财富热度排名API（更稳定）
            df = ak.stock_hot_rank_em()

            # 恢复代理
            for k, v in old_proxies.items():
                os.environ[k] = v

            if not df.empty:
                for _, row in df.head(limit).iterrows():
                    # 提取股票代码（移除SH/SZ前缀）
                    code = str(row.get('代码', ''))
                    if code.startswith(('SH', 'SZ')):
                        code = code[2:]

                    hot_stocks.append({
                        'stock_code': code,
                        'stock_name': row.get('股票名称', ''),
                        'change_pct': row.get('涨跌幅', 0),
                        'price': row.get('最新价', 0),
                        'rank': row.get('当前排名', len(hot_stocks) + 1),
                        'reason': '东方财富热度榜',
                        'heat_score': 10.0 - len(hot_stocks) * 0.5,
                    })

                logger.info(f"Collected {len(hot_stocks)} hot stocks from Eastmoney hot rank")
        except Exception as e:
            logger.error(f"Failed to get hot stocks: {e}")

        return hot_stocks

    def _get_top_gainers(self, limit: int = 20) -> pd.DataFrame:
        """获取涨幅榜"""
        try:
            # 禁用代理
            import os
            old_http_proxy = os.environ.get('http_proxy')
            old_https_proxy = os.environ.get('https_proxy')
            os.environ.pop('http_proxy', None)
            os.environ.pop('https_proxy', None)
            os.environ.pop('HTTP_PROXY', None)
            os.environ.pop('HTTPS_PROXY', None)

            # 获取实时行情涨幅榜
            df = ak.stock_zh_a_spot_em()

            # 恢复代理设置
            if old_http_proxy:
                os.environ['http_proxy'] = old_http_proxy
            if old_https_proxy:
                os.environ['https_proxy'] = old_https_proxy

            # 过滤ST股票
            df = df[~df['名称'].str.contains('ST|退', na=False)]

            # 按涨跌幅排序
            df = df.sort_values('涨跌幅', ascending=False)

            return df.head(limit)
        except Exception as e:
            logger.error(f"Error getting top gainers: {e}")
            return pd.DataFrame()

    def _get_top_volume(self, limit: int = 20) -> pd.DataFrame:
        """获取成交额榜"""
        try:
            # 禁用代理
            import os
            old_http_proxy = os.environ.get('http_proxy')
            old_https_proxy = os.environ.get('https_proxy')
            os.environ.pop('http_proxy', None)
            os.environ.pop('https_proxy', None)
            os.environ.pop('HTTP_PROXY', None)
            os.environ.pop('HTTPS_PROXY', None)

            # 获取实时行情
            df = ak.stock_zh_a_spot_em()

            # 恢复代理设置
            if old_http_proxy:
                os.environ['http_proxy'] = old_http_proxy
            if old_https_proxy:
                os.environ['https_proxy'] = old_https_proxy

            # 过滤ST股票
            df = df[~df['名称'].str.contains('ST|退', na=False)]

            # 按成交额排序
            df = df.sort_values('成交额', ascending=False)

            return df.head(limit)
        except Exception as e:
            logger.error(f"Error getting top volume: {e}")
            return pd.DataFrame()

    def get_hot_by_concept(self, concept: str = None) -> List[Dict[str, Any]]:
        """
        获取热门概念股

        Args:
            concept: 概念名称（如"人工智能"）

        Returns:
            概念股列表
        """
        try:
            # 获取概念板块行情
            df = ak.stock_board_concept_name_em()

            if concept:
                df = df[df['板块名称'].str.contains(concept, na=False)]

            # 按涨跌幅排序
            df = df.sort_values('涨跌幅', ascending=False).head(10)

            return df.to_dict('records')
        except Exception as e:
            logger.error(f"Error getting concept stocks: {e}")
            return []
