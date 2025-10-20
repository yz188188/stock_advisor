"""
研报采集器
支持：萝卜投研、慧博投研、同花顺研报
注：无付费账号，仅采集公开摘要
使用Playwright绕过反爬机制
"""

from datetime import datetime
from typing import List, Dict, Any
from urllib.parse import urljoin
import json

from .playwright_base import PlaywrightCollector
from ..utils.logger import get_logger

logger = get_logger()


class ReportCollector(PlaywrightCollector):
    """研报采集器（使用Playwright）"""

    SOURCES = {
        'eastmoney': {
            'name': '东方财富研报',
            'url': 'https://data.eastmoney.com/report/stock.jshtml'
        },
        'luobo': {
            'name': '萝卜投研',
            'url': 'https://robo.datayes.com/v2/details/report'
        },
        'huibo': {
            'name': '慧博投研',
            'url': 'https://www.hibor.com.cn/'
        },
        'ths': {
            'name': '同花顺研报',
            'url': 'http://data.10jqka.com.cn/market/yanbao/'
        }
    }

    def __init__(self):
        super().__init__(headless=True)
        self.report_config = self.config.collector_config.get('reports', {})

    def collect(self, sources: List[str] = None, max_reports: int = None, **kwargs) -> List[Dict[str, Any]]:
        """
        采集研报数据

        Args:
            sources: 数据源列表
            max_reports: 最大采集数量

        Returns:
            采集到的研报列表
        """
        if not self.report_config.get('enabled', False):
            logger.info("Report collector is disabled")
            return []

        sources = sources or self.report_config.get('sources', ['luobo', 'huibo', 'ths'])
        max_reports = max_reports or self.report_config.get('max_reports', 30)

        all_reports = []
        per_source = max_reports // len(sources)

        for source in sources:
            try:
                if source == 'eastmoney':
                    reports = self._collect_eastmoney(per_source)
                elif source == 'luobo':
                    reports = self._collect_luobo(per_source)
                elif source == 'huibo':
                    reports = self._collect_huibo(per_source)
                elif source == 'ths':
                    reports = self._collect_ths(per_source)
                else:
                    logger.warning(f"Unknown report source: {source}")
                    continue

                all_reports.extend(reports)
                logger.info(f"Collected {len(reports)} reports from {source}")

            except Exception as e:
                logger.error(f"Failed to collect reports from {source}: {e}")

        return all_reports

    def _collect_eastmoney(self, limit: int) -> List[Dict[str, Any]]:
        """采集东方财富研报（使用Playwright）"""
        reports = []

        try:
            # 访问东方财富研报页面
            url = "https://data.eastmoney.com/report/stock.jshtml"
            self._goto(url)

            # 等待页面加载
            import time
            time.sleep(3)  # 等待JavaScript加载表格数据

            # 解析页面
            soup = self._parse_page_html()

            # 获取第2个表格（研报数据表）
            tables = soup.select('table')
            if len(tables) < 2:
                logger.warning("Eastmoney: Could not find report table")
                return reports

            report_table = tables[1]

            # 获取所有数据行（跳过前2行表头）
            rows = report_table.select('tbody tr, tr')[2:limit+2]
            logger.info(f"Found {len(rows)} report rows in eastmoney table")

            for row in rows:
                try:
                    cells = row.select('td')
                    if len(cells) < 13:
                        continue

                    # 提取股票代码（Column 2，去除SH/SZ前缀）
                    stock_code = cells[1].get_text(strip=True)
                    if stock_code.startswith(('SH', 'SZ')):
                        stock_code = stock_code[2:]

                    # 提取股票名称（Column 3）
                    stock_name_elem = cells[2].select_one('a')
                    stock_name = stock_name_elem.get_text(strip=True) if stock_name_elem else ''

                    # 提取报告名称和链接（Column 5）
                    title_elem = cells[4].select_one('a')
                    if not title_elem:
                        continue
                    title = title_elem.get_text(strip=True)
                    report_url = title_elem.get('href', '')
                    if report_url and not report_url.startswith('http'):
                        report_url = urljoin('https://data.eastmoney.com', report_url)

                    # 提取东财评级（Column 6）
                    rating = cells[5].get_text(strip=True)

                    # 提取评级变动（Column 7）
                    rating_change = cells[6].get_text(strip=True)

                    # 提取机构名称（Column 8）
                    institution_elem = cells[7].select_one('a')
                    institution = institution_elem.get_text(strip=True) if institution_elem else cells[7].get_text(strip=True)

                    # 提取行业（Column 12）
                    industry_elem = cells[11].select_one('a')
                    industry = industry_elem.get_text(strip=True) if industry_elem else cells[11].get_text(strip=True)

                    # 提取日期（Column 13）
                    date_str = cells[12].get_text(strip=True)

                    if title and stock_code:
                        # 采集研报摘要内容
                        summary = self._fetch_report_summary(report_url) if report_url else ""

                        reports.append({
                            'title': title,
                            'stock_code': stock_code,
                            'stock_name': stock_name,
                            'institution': institution,
                            'rating': rating,
                            'rating_change': rating_change,
                            'industry': industry,
                            'summary': summary,
                            'url': report_url or 'https://data.eastmoney.com/report/stock.jshtml',
                            'source': 'eastmoney',
                            'published_at': self._parse_date(date_str) if date_str else datetime.now(),
                        })

                except Exception as e:
                    logger.debug(f"Error parsing eastmoney report row: {e}")
                    continue

            logger.info(f"Successfully collected {len(reports)} eastmoney reports")

        except Exception as e:
            logger.error(f"Error collecting eastmoney reports: {e}")
            try:
                self._screenshot('/Users/yuanzheng/Desktop/Coding/stock_advisor/logs/eastmoney_reports_error.png')
            except:
                pass

        return reports

    def _collect_luobo(self, limit: int) -> List[Dict[str, Any]]:
        """采集萝卜投研研报（使用Playwright）"""
        reports = []

        try:
            # 访问萝卜投研主页
            url = "https://robo.datayes.com"
            self._goto(url)

            # 等待页面加载
            self._wait_for_selector('body', timeout=15000)

            # 尝试访问研报列表页面
            self._goto("https://robo.datayes.com/yanbao")

            # 等待研报列表加载
            self._wait_for_selector('.report-list, .list', timeout=15000)

            # 解析页面
            soup = self._parse_page_html()

            # 尝试多种选择器
            items = []
            selectors = [
                '.report-list .report-item',
                '.list .item',
                'ul.report-list li',
                '.yanbao-item'
            ]

            for selector in selectors:
                items = soup.select(selector)[:limit]
                if items:
                    logger.debug(f"Found items with selector: {selector}")
                    break

            for item in items:
                try:
                    # 提取标题
                    title_elem = item.select_one('.title, h3, .report-title')
                    title = title_elem.get_text(strip=True) if title_elem else ''

                    # 提取摘要
                    summary_elem = item.select_one('.summary, .brief, .desc')
                    summary = summary_elem.get_text(strip=True) if summary_elem else ''

                    # 提取机构
                    inst_elem = item.select_one('.institution, .org, .broker')
                    institution = inst_elem.get_text(strip=True) if inst_elem else ''

                    # 提取分析师
                    analyst_elem = item.select_one('.analyst, .author')
                    analyst = analyst_elem.get_text(strip=True) if analyst_elem else ''

                    # 提取链接
                    link_elem = item.select_one('a')
                    report_url = link_elem.get('href', '') if link_elem else ''
                    if report_url and not report_url.startswith('http'):
                        report_url = urljoin('https://robo.datayes.com', report_url)

                    if title:
                        reports.append({
                            'title': title,
                            'summary': summary,
                            'institution': institution,
                            'analyst': analyst,
                            'url': report_url or 'https://robo.datayes.com',
                            'source': 'luobo',
                            'published_at': datetime.now(),
                        })

                except Exception as e:
                    logger.debug(f"Error parsing luobo report: {e}")

        except Exception as e:
            logger.error(f"Error collecting luobo reports: {e}")
            try:
                self._screenshot('/Users/yuanzheng/Desktop/Coding/stock_advisor/logs/luobo_error.png')
            except:
                pass

        return reports

    def _collect_huibo(self, limit: int) -> List[Dict[str, Any]]:
        """采集慧博投研研报（使用Playwright）"""
        reports = []

        try:
            # 访问慧博投研主页
            url = "https://www.hibor.com.cn"
            self._goto(url)

            # 等待页面加载
            self._wait_for_selector('body', timeout=15000)

            # 解析页面
            soup = self._parse_page_html()

            # 尝试多种选择器
            items = []
            selectors = [
                '.doc-list li',
                '.report-list .item',
                'ul.list li',
                '.yanbao-list li'
            ]

            for selector in selectors:
                items = soup.select(selector)[:limit]
                if items:
                    logger.debug(f"Found items with selector: {selector}")
                    break

            for item in items:
                try:
                    link_tag = item.select_one('a')
                    if not link_tag:
                        continue

                    title = link_tag.get_text(strip=True)
                    report_url = link_tag.get('href', '')
                    if report_url and not report_url.startswith('http'):
                        report_url = urljoin('https://www.hibor.com.cn', report_url)

                    info = item.select_one('.doc-info, .info, .meta')
                    institution = ''
                    if info:
                        institution = info.get_text(strip=True)

                    if title:
                        reports.append({
                            'title': title,
                            'institution': institution,
                            'url': report_url or 'https://www.hibor.com.cn',
                            'source': 'huibo',
                            'published_at': datetime.now(),
                    })

                except Exception as e:
                    logger.debug(f"Error parsing huibo report: {e}")

        except Exception as e:
            logger.error(f"Error collecting huibo reports: {e}")
            try:
                self._screenshot('/Users/yuanzheng/Desktop/Coding/stock_advisor/logs/huibo_error.png')
            except:
                pass

        return reports

    def _collect_ths(self, limit: int) -> List[Dict[str, Any]]:
        """采集同花顺研报（使用Playwright）"""
        reports = []

        try:
            # 同花顺研报中心
            url = "http://data.10jqka.com.cn/market/yanbao/"
            self._goto(url)

            # 等待表格加载
            self._wait_for_selector('table, .table', timeout=15000)

            # 解析页面
            soup = self._parse_page_html()

            # 尝试多种选择器
            items = []
            selectors = [
                '.bd table tr',
                'table.table tr',
                '.report-table tr',
                'table tr'
            ]

            for selector in selectors:
                items = soup.select(selector)[1:limit+1]  # 跳过表头
                if items and len(items) > 1:
                    logger.debug(f"Found items with selector: {selector}")
                    break

            for item in items:
                try:
                    cells = item.select('td')
                    if len(cells) < 3:
                        continue

                    # 提取标题和链接
                    link_tag = cells[0].select_one('a')
                    if not link_tag:
                        continue

                    title = link_tag.get_text(strip=True)
                    report_url = link_tag.get('href', '')
                    if report_url and not report_url.startswith('http'):
                        report_url = urljoin('http://data.10jqka.com.cn', report_url)

                    # 提取机构
                    institution = cells[1].get_text(strip=True) if len(cells) > 1 else ''

                    # 提取分析师
                    analyst = cells[2].get_text(strip=True) if len(cells) > 2 else ''

                    # 提取日期
                    date_str = cells[3].get_text(strip=True) if len(cells) > 3 else ''

                    if title:
                        reports.append({
                            'title': title,
                            'institution': institution,
                            'analyst': analyst,
                            'url': report_url or 'http://data.10jqka.com.cn/market/yanbao/',
                            'source': 'ths',
                            'published_at': self._parse_date(date_str) if date_str else datetime.now(),
                        })

                except Exception as e:
                    logger.debug(f"Error parsing ths report: {e}")

        except Exception as e:
            logger.error(f"Error collecting ths reports: {e}")
            try:
                self._screenshot('/Users/yuanzheng/Desktop/Coding/stock_advisor/logs/ths_error.png')
            except:
                pass

        return reports

    def _fetch_report_summary(self, report_url: str, max_length: int = 800) -> str:
        """
        访问研报详情页，获取摘要内容

        Args:
            report_url: 研报详情页URL
            max_length: 最大摘要长度

        Returns:
            研报摘要文本
        """
        if not report_url or not report_url.startswith('http'):
            return ""

        try:
            # 访问详情页
            self._goto(report_url)

            # 等待加载
            import time
            time.sleep(2)

            # 解析页面
            soup = self._parse_page_html()

            # 查找主要内容段落
            paragraphs = []
            for p in soup.select('p'):
                text = p.get_text(strip=True)
                # 过滤太短的段落和导航性文字
                if len(text) > 50 and not any(skip in text for skip in ['首页', '登录', '注册', '更多', '查看']):
                    paragraphs.append(text)
                    if len(paragraphs) >= 5:  # 取前5段，获取更多内容
                        break

            # 拼接摘要
            summary = ' '.join(paragraphs)

            # 截断到指定长度
            if len(summary) > max_length:
                summary = summary[:max_length] + "..."

            logger.debug(f"Fetched summary for report: {len(summary)} chars")
            return summary

        except Exception as e:
            logger.debug(f"Failed to fetch report summary: {e}")
            return ""

    def _parse_date(self, date_str: str) -> datetime:
        """解析日期字符串"""
        if not date_str:
            return datetime.now()

        try:
            formats = [
                '%Y-%m-%d',
                '%Y/%m/%d',
                '%Y年%m月%d日',
            ]

            for fmt in formats:
                try:
                    return datetime.strptime(date_str, fmt)
                except ValueError:
                    continue

        except:
            pass

        return datetime.now()
