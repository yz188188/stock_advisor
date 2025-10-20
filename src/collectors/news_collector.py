"""
财经新闻采集器
支持：东方财富、同花顺、财联社
使用Playwright绕过反爬机制
"""

from datetime import datetime
from typing import List, Dict, Any
from urllib.parse import urljoin

from .playwright_base import PlaywrightCollector
from ..utils.logger import get_logger

logger = get_logger()


class NewsCollector(PlaywrightCollector):
    """新闻采集器（使用Playwright）"""

    SOURCES = {
        'eastmoney': {
            'name': '东方财富',
            'url': 'https://finance.eastmoney.com/a/cyw.html',
            'api': 'https://api.eastmoney.com/api/news/getNewsListWithPage'
        },
        'tonghuashun': {
            'name': '同花顺',
            'url': 'http://news.10jqka.com.cn/today_list/',
        },
        'cls': {
            'name': '财联社',
            'url': 'https://www.cls.cn/telegraph',
        }
    }

    def __init__(self):
        super().__init__(headless=True)
        self.news_config = self.config.collector_config.get('news', {})

    def collect(self, sources: List[str] = None, max_articles: int = None, **kwargs) -> List[Dict[str, Any]]:
        """
        采集新闻数据

        Args:
            sources: 数据源列表
            max_articles: 最大采集数量

        Returns:
            采集到的新闻列表
        """
        if not self.news_config.get('enabled', False):
            logger.info("News collector is disabled")
            return []

        sources = sources or self.news_config.get('sources', ['eastmoney', 'tonghuashun', 'cls'])
        max_articles = max_articles or self.news_config.get('max_articles', 50)

        all_news = []
        per_source = max_articles // len(sources)

        for source in sources:
            try:
                if source == 'eastmoney':
                    news = self._collect_eastmoney(per_source)
                elif source == 'tonghuashun':
                    news = self._collect_tonghuashun(per_source)
                elif source == 'cls':
                    news = self._collect_cls(per_source)
                else:
                    logger.warning(f"Unknown news source: {source}")
                    continue

                all_news.extend(news)
                logger.info(f"Collected {len(news)} articles from {source}")

            except Exception as e:
                logger.error(f"Failed to collect news from {source}: {e}")

        return all_news

    def _collect_eastmoney(self, limit: int) -> List[Dict[str, Any]]:
        """采集东方财富新闻（使用Playwright）"""
        news_list = []

        try:
            # 东方财富财经首页
            url = "https://finance.eastmoney.com/"
            self._goto(url)

            # 等待页面加载（使用更宽松的选择器）
            import time
            time.sleep(2)  # 等待JavaScript加载

            # 尝试关闭弹窗
            try:
                close_selectors = ['.close', '.pop-close', '[class*="close"]', '.dialog-close']
                for selector in close_selectors:
                    elements = self.page.query_selector_all(selector)
                    for elem in elements:
                        try:
                            elem.click(timeout=1000)
                            time.sleep(0.5)
                        except:
                            pass
            except:
                pass

            # 解析页面
            soup = self._parse_page_html()

            # 使用验证过的选择器：.list li
            items = soup.select('.list li')[:limit * 2]  # 获取更多以防过滤后不够
            logger.info(f"Found {len(items)} items with selector: .list li")

            for item in items:
                if len(news_list) >= limit:
                    break

                try:
                    link_tag = item.select_one('a')
                    if not link_tag:
                        continue

                    title = link_tag.get_text(strip=True)
                    news_url = link_tag.get('href', '')

                    # 过滤无效标题
                    if not title or len(title) < 10:
                        continue

                    # 确保URL是完整的
                    if news_url:
                        if not news_url.startswith('http'):
                            news_url = urljoin('https://finance.eastmoney.com/', news_url)
                    else:
                        continue

                    # 提取时间
                    time_tag = item.select_one('.time, .date, .pub-time, span')
                    pub_time = time_tag.get_text(strip=True) if time_tag else ''

                    news_list.append({
                        'title': title,
                        'url': news_url,
                        'source': 'eastmoney',
                        'published_at': self._parse_time(pub_time),
                    })

                except Exception as e:
                    logger.debug(f"Error parsing eastmoney item: {e}")
                    continue

            logger.info(f"Successfully collected {len(news_list)} eastmoney articles")

        except Exception as e:
            logger.error(f"Error collecting eastmoney news: {e}")
            try:
                self._screenshot('/Users/yuanzheng/Desktop/Coding/stock_advisor/logs/eastmoney_error.png')
            except:
                pass

        return news_list

    def _collect_tonghuashun(self, limit: int) -> List[Dict[str, Any]]:
        """采集同花顺新闻（使用Playwright）"""
        news_list = []

        try:
            # 使用同花顺新闻主页
            url = "https://news.10jqka.com.cn/"
            self._goto(url)

            # 等待页面加载
            import time
            time.sleep(3)  # 等待JavaScript加载内容

            # 解析页面
            soup = self._parse_page_html()

            # 使用验证过的选择器：div[class*="list"] 下的所有链接
            # 优先使用要闻直播列表
            items = []

            # 方法1：查找要闻直播列表（包含实时快讯）
            ywzb_div = soup.select('div.ywzb_list, div.item.ywzb_list')
            if ywzb_div:
                items = ywzb_div[0].select('a')[:limit * 2]
                logger.debug(f"Found {len(items)} items in ywzb_list")

            # 方法2：如果没有找到，使用通用的div[class*="list"]
            if not items:
                list_divs = soup.select('div[class*="list"]')
                for div in list_divs:
                    links = div.select('a')
                    if len(links) >= 10:  # 找到包含多个链接的列表
                        items = links[:limit * 2]
                        logger.debug(f"Found {len(items)} items in div[class*='list']")
                        break

            for link in items:
                if len(news_list) >= limit:
                    break

                try:
                    title = link.get_text(strip=True)
                    news_url = link.get('href', '')

                    # 过滤无效标题（去除导航链接和短标题）
                    if not title or len(title) < 15:
                        continue

                    # 过滤掉明显不是新闻的链接
                    if any(skip in title for skip in ['首页', '登录', '注册', '更多', '查看', '返回']):
                        continue

                    # 确保URL是完整的
                    if news_url:
                        if news_url.startswith('//'):
                            news_url = 'https:' + news_url
                        elif not news_url.startswith('http'):
                            news_url = urljoin('https://news.10jqka.com.cn', news_url)
                    else:
                        continue

                    # 提取时间（如果有）
                    time_tag = link.find_previous('span', class_='time')
                    if not time_tag:
                        time_tag = link.find_next('span', class_='time')
                    pub_time = time_tag.get_text(strip=True) if time_tag else ''

                    news_list.append({
                        'title': title,
                        'url': news_url,
                        'source': 'tonghuashun',
                        'published_at': self._parse_time(pub_time),
                    })

                except Exception as e:
                    logger.debug(f"Error parsing tonghuashun item: {e}")
                    continue

            logger.info(f"Successfully collected {len(news_list)} tonghuashun articles")

        except Exception as e:
            logger.error(f"Error collecting tonghuashun news: {e}")
            try:
                self._screenshot('/Users/yuanzheng/Desktop/Coding/stock_advisor/logs/tonghuashun_error.png')
            except:
                pass

        return news_list

    def _collect_cls(self, limit: int) -> List[Dict[str, Any]]:
        """采集财联社新闻（使用Playwright）"""
        news_list = []

        try:
            # 访问财联社电报页面
            url = "https://www.cls.cn/telegraph"
            self._goto(url)

            # 等待内容加载
            self._wait_for_selector('.telegraph-list, .news-list', timeout=15000)

            # 滚动加载更多内容
            self._scroll_to_bottom(max_scrolls=3, scroll_delay=1.5)

            # 解析页面
            soup = self._parse_page_html()

            # 尝试多种选择器
            items = []
            selectors = [
                '.telegraph-list .telegraph-item',
                '.news-list .news-item',
                '.telegraph-item',
                'ul li.item'
            ]

            for selector in selectors:
                items = soup.select(selector)[:limit]
                if items:
                    logger.debug(f"Found items with selector: {selector}")
                    break

            for item in items:
                try:
                    # 提取标题
                    title_elem = item.select_one('.title, h3, .telegraph-title')
                    title = title_elem.get_text(strip=True) if title_elem else ''

                    # 提取内容
                    content_elem = item.select_one('.content, .brief, .telegraph-content')
                    content = content_elem.get_text(strip=True) if content_elem else ''

                    # 提取链接
                    link_elem = item.select_one('a')
                    news_url = link_elem.get('href', '') if link_elem else ''
                    if news_url and not news_url.startswith('http'):
                        news_url = urljoin('https://www.cls.cn', news_url)

                    # 提取时间
                    time_elem = item.select_one('.time, .date, .pub-time')
                    pub_time = time_elem.get_text(strip=True) if time_elem else ''

                    if title or content:
                        news_list.append({
                            'title': title,
                            'content': content,
                            'url': news_url or f"https://www.cls.cn/telegraph",
                            'source': 'cls',
                            'published_at': self._parse_time(pub_time),
                        })

                except Exception as e:
                    logger.debug(f"Error parsing cls item: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error collecting cls news: {e}")
            try:
                self._screenshot('/Users/yuanzheng/Desktop/Coding/stock_advisor/logs/cls_error.png')
            except:
                pass

        return news_list

    def _parse_time(self, time_str: str) -> datetime:
        """解析时间字符串"""
        if not time_str:
            return datetime.now()

        try:
            # 尝试各种格式
            formats = [
                '%Y-%m-%d %H:%M',
                '%Y-%m-%d %H:%M:%S',
                '%m-%d %H:%M',
                '%H:%M',
            ]

            for fmt in formats:
                try:
                    dt = datetime.strptime(time_str, fmt)
                    # 如果没有年份，使用当前年份
                    if '%Y' not in fmt:
                        dt = dt.replace(year=datetime.now().year)
                    return dt
                except ValueError:
                    continue

        except:
            pass

        return datetime.now()

    def _parse_timestamp(self, timestamp: int) -> datetime:
        """解析时间戳"""
        if not timestamp:
            return datetime.now()
        try:
            return datetime.fromtimestamp(timestamp)
        except:
            return datetime.now()
