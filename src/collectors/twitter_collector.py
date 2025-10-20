"""
Twitter数据采集器
使用snscrape库进行无API采集
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any
import subprocess
import json
import shutil
import sys
import os

from .base import BaseCollector
from ..utils.logger import get_logger

logger = get_logger()


class TwitterCollector(BaseCollector):
    """Twitter采集器"""

    def __init__(self):
        super().__init__()
        self.twitter_config = self.config.collector_config.get('twitter', {})
        self.snscrape_path = self._find_snscrape()

    def _find_snscrape(self) -> str:
        """查找snscrape命令的路径"""
        # 首先尝试在PATH中查找
        snscrape_path = shutil.which('snscrape')
        if snscrape_path:
            return snscrape_path

        # 如果PATH中找不到，尝试常见位置
        possible_paths = [
            os.path.expanduser('~/Library/Python/3.9/bin/snscrape'),
            os.path.expanduser('~/.local/bin/snscrape'),
            '/usr/local/bin/snscrape',
        ]

        # 也检查当前Python环境的bin目录
        python_bin = os.path.dirname(sys.executable)
        possible_paths.insert(0, os.path.join(python_bin, 'snscrape'))

        for path in possible_paths:
            if os.path.isfile(path) and os.access(path, os.X_OK):
                logger.info(f"Found snscrape at: {path}")
                return path

        logger.warning("snscrape command not found")
        return 'snscrape'  # 回退到默认值

    def collect(self, keywords: List[str] = None, max_posts: int = None, **kwargs) -> List[Dict[str, Any]]:
        """
        采集Twitter数据

        Args:
            keywords: 关键词列表
            max_posts: 最大采集数量

        Returns:
            采集到的帖子列表
        """
        if not self.twitter_config.get('enabled', False):
            logger.info("Twitter collector is disabled")
            return []

        keywords = keywords or self.twitter_config.get('keywords', [])
        max_posts = max_posts or self.twitter_config.get('max_posts', 100)

        all_posts = []
        for keyword in keywords:
            try:
                posts = self._search_twitter(keyword, max_posts // len(keywords))
                all_posts.extend(posts)
                logger.info(f"Collected {len(posts)} posts for keyword: {keyword}")
            except Exception as e:
                logger.error(f"Failed to collect Twitter data for '{keyword}': {e}")

        return all_posts

    def _search_twitter(self, keyword: str, limit: int) -> List[Dict[str, Any]]:
        """
        使用snscrape搜索Twitter

        Args:
            keyword: 搜索关键词
            limit: 结果数量限制

        Returns:
            帖子列表
        """
        # 构建搜索查询（最近7天）
        since = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
        until = datetime.now().strftime('%Y-%m-%d')

        # 使用snscrape命令行工具
        command = [
            self.snscrape_path,
            '--jsonl',
            '--max-results', str(limit),
            'twitter-search',
            f'{keyword} lang:zh since:{since} until:{until}'
        ]

        try:
            # 执行命令
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.returncode != 0:
                logger.error(f"snscrape command failed: {result.stderr}")
                return []

            # 解析JSON Lines输出
            posts = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    try:
                        data = json.loads(line)
                        posts.append(self._parse_tweet(data))
                    except json.JSONDecodeError:
                        continue

            return posts

        except subprocess.TimeoutExpired:
            logger.error(f"Twitter search timeout for keyword: {keyword}")
            return []
        except Exception as e:
            logger.error(f"Error searching Twitter: {e}")
            return []

    def _parse_tweet(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """解析推文数据"""
        return {
            'platform': 'twitter',
            'post_id': str(data.get('id', '')),
            'author': data.get('user', {}).get('username', ''),
            'content': data.get('content', ''),
            'url': data.get('url', ''),
            'likes': data.get('likeCount', 0),
            'comments': data.get('replyCount', 0),
            'shares': data.get('retweetCount', 0),
            'published_at': self._parse_datetime(data.get('date')),
        }

    def _parse_datetime(self, date_str: str) -> datetime:
        """解析日期时间"""
        if not date_str:
            return datetime.now()
        try:
            # snscrape返回ISO格式
            return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        except:
            return datetime.now()
