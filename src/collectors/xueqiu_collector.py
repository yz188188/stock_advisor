"""
雪球数据采集器
使用Playwright绕过反爬机制
"""

import json
from datetime import datetime
from typing import List, Dict, Any

from .playwright_base import PlaywrightCollector
from ..utils.logger import get_logger

logger = get_logger()


class XueqiuCollector(PlaywrightCollector):
    """雪球采集器（使用Playwright）"""

    BASE_URL = "https://xueqiu.com"
    HOT_URL = "https://xueqiu.com/statuses/hot/listV2.json"

    def __init__(self):
        super().__init__(headless=True)
        self.xueqiu_config = self.config.collector_config.get('xueqiu', {})

    def collect(self, max_posts: int = None, **kwargs) -> List[Dict[str, Any]]:
        """
        采集雪球数据

        Args:
            max_posts: 最大采集数量

        Returns:
            采集到的帖子列表
        """
        if not self.xueqiu_config.get('enabled', False):
            logger.info("Xueqiu collector is disabled")
            return []

        max_posts = max_posts or self.xueqiu_config.get('max_posts', 100)
        all_posts = []

        try:
            # 采集热门帖子
            if self.xueqiu_config.get('hot_topics', True):
                hot_posts = self._get_hot_posts(max_posts)
                all_posts.extend(hot_posts)
                logger.info(f"Collected {len(hot_posts)} hot posts from Xueqiu")

        except Exception as e:
            logger.error(f"Failed to collect Xueqiu data: {e}")

        return all_posts

    def _get_hot_posts(self, limit: int = 100) -> List[Dict[str, Any]]:
        """获取热门帖子（使用Playwright）"""
        posts = []

        try:
            # 先访问首页，建立会话并获取Cookie
            logger.info("Initializing Xueqiu session...")
            self._goto(self.BASE_URL)

            # 等待页面加载完成
            self._wait_for_selector('body', timeout=10000)
            logger.info("Xueqiu session initialized successfully")

            # 访问热门帖子页面（使用今日热门页面）
            hot_page_url = "https://xueqiu.com/today"
            self._goto(hot_page_url, wait_until='load')

            # 等待内容加载（增加超时时间，尝试多个选择器）
            import time
            time.sleep(3)  # 等待JavaScript加载

            # 尝试找到内容区域
            selectors_to_try = ['.timeline', '.today-list', '.stock-list', 'article', 'main']
            for selector in selectors_to_try:
                try:
                    self._wait_for_selector(selector, timeout=5000, state='attached')
                    logger.debug(f"Found selector: {selector}")
                    break
                except:
                    continue

            # 滚动加载更多内容
            self._scroll_to_bottom(max_scrolls=5, scroll_delay=2.0)

            # 解析页面内容
            soup = self._parse_page_html()

            # 提取帖子（雪球使用React渲染，数据可能在__INITIAL_STATE__中）
            try:
                # 尝试从页面脚本中提取数据
                script_tags = soup.find_all('script')
                for script in script_tags:
                    if script.string and 'SNB.data' in script.string:
                        # 提取数据
                        import re
                        match = re.search(r'SNB\.data\s*=\s*({.*?});', script.string, re.DOTALL)
                        if match:
                            data = json.loads(match.group(1))
                            logger.debug(f"Extracted data from SNB.data")
                            break
            except Exception as e:
                logger.warning(f"Failed to extract data from script: {e}")

            # 备用方案：直接解析DOM
            items = soup.select('.timeline .timeline__item')[:limit]
            logger.info(f"Found {len(items)} timeline items")

            for item in items:
                try:
                    # 提取帖子ID
                    post_id = item.get('data-id', '')

                    # 提取作者
                    author_elem = item.select_one('.user-name')
                    author = author_elem.get_text(strip=True) if author_elem else ''

                    # 提取内容
                    content_elem = item.select_one('.timeline-txt-body')
                    content = content_elem.get_text(strip=True) if content_elem else ''

                    # 提取统计数据
                    like_elem = item.select_one('.like-count')
                    likes = int(like_elem.get_text(strip=True) or '0') if like_elem else 0

                    comment_elem = item.select_one('.comment-count')
                    comments = int(comment_elem.get_text(strip=True) or '0') if comment_elem else 0

                    if post_id and content:
                        posts.append({
                            'platform': 'xueqiu',
                            'post_id': post_id,
                            'author': author,
                            'content': content,
                            'url': f"https://xueqiu.com/{post_id}",
                            'likes': likes,
                            'comments': comments,
                            'shares': 0,
                            'published_at': datetime.now(),
                        })

                        if len(posts) >= limit:
                            break

                except Exception as e:
                    logger.debug(f"Error parsing xueqiu item: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error fetching hot posts: {e}")
            # 保存截图用于调试
            try:
                self._screenshot('/Users/yuanzheng/Desktop/Coding/stock_advisor/logs/xueqiu_error.png')
                logger.info("Error screenshot saved to logs/xueqiu_error.png")
            except:
                pass

        return posts

    def _parse_post(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """解析雪球帖子"""
        user = data.get('user', {})

        return {
            'platform': 'xueqiu',
            'post_id': str(data.get('id', '')),
            'author': user.get('screen_name', ''),
            'content': data.get('text', '').replace('<br/>', '\n'),
            'url': f"https://xueqiu.com/{data.get('id', '')}",
            'likes': data.get('fav_count', 0),
            'comments': data.get('reply_count', 0),
            'shares': data.get('retweet_count', 0),
            'published_at': self._parse_timestamp(data.get('created_at')),
        }

    def _parse_timestamp(self, timestamp: int) -> datetime:
        """解析时间戳（毫秒）"""
        if not timestamp:
            return datetime.now()
        try:
            return datetime.fromtimestamp(timestamp / 1000)
        except:
            return datetime.now()
