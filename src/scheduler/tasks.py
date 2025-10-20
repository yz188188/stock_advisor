"""
任务编排和调度模块
"""

from datetime import datetime
from typing import List, Dict, Any
from collections import defaultdict

from ..collectors.twitter_collector import TwitterCollector
from ..collectors.xueqiu_collector import XueqiuCollector
from ..collectors.news_collector import NewsCollector
from ..collectors.report_collector import ReportCollector
from ..collectors.hot_stock_collector import HotStockCollector
from ..analyzers.keyword_filter import KeywordFilter
from ..analyzers.ai_factory import get_ai_analyzer
from ..reporters.pdf_generator import PDFGenerator
from ..storage.database import get_db
from ..utils.logger import get_logger

logger = get_logger()


class StockAdvisorTask:
    """股票顾问任务编排器"""

    def __init__(self):
        self.db = get_db()
        self.keyword_filter = KeywordFilter()
        self.ai_analyzer = get_ai_analyzer()  # 根据配置自动选择AI
        self.pdf_generator = PDFGenerator()
        self.hot_stock_collector = HotStockCollector()  # 热门股票采集器

    def run_full_pipeline(self) -> str:
        """
        运行完整的数据采集-分析-报告生成流程

        Returns:
            生成的PDF报告路径
        """
        date = datetime.now()
        logger.info(f"Starting full pipeline for {date.strftime('%Y-%m-%d %H:%M')}")

        try:
            # 1. 数据采集阶段
            logger.info("=== Phase 1: Data Collection ===")
            all_data = self._collect_all_data()

            # 2. 数据筛选阶段
            logger.info("=== Phase 2: Data Filtering ===")
            filtered_data = self._filter_data(all_data)

            # 3. 热度分析阶段
            logger.info("=== Phase 3: Hotness Analysis ===")
            # 使用真实的市场热门股票数据
            hot_stocks = self._get_real_hot_stocks()
            logger.info(f"Identified {len(hot_stocks)} real hot stocks from market")

            # 4. AI分析阶段
            logger.info("=== Phase 4: AI Analysis ===")
            analysis_results = self._ai_analysis(filtered_data, hot_stocks, date)

            # 5. 报告生成阶段
            logger.info("=== Phase 5: Report Generation ===")
            report_path = self._generate_report(analysis_results, hot_stocks, filtered_data, date)

            logger.info(f"Pipeline completed successfully. Report: {report_path}")
            return report_path

        except Exception as e:
            logger.error(f"Pipeline failed: {e}", exc_info=True)
            raise

    def _collect_all_data(self) -> Dict[str, List]:
        """采集所有数据"""
        all_data = {
            'twitter': [],
            'xueqiu': [],
            'news': [],
            'reports': []
        }

        # Twitter采集
        try:
            with TwitterCollector() as collector:
                all_data['twitter'] = collector.collect()
            logger.info(f"Collected {len(all_data['twitter'])} Twitter posts")
        except Exception as e:
            logger.error(f"Twitter collection failed: {e}")

        # 雪球采集
        try:
            with XueqiuCollector() as collector:
                all_data['xueqiu'] = collector.collect()
            logger.info(f"Collected {len(all_data['xueqiu'])} Xueqiu posts")
        except Exception as e:
            logger.error(f"Xueqiu collection failed: {e}")

        # 新闻采集
        try:
            with NewsCollector() as collector:
                all_data['news'] = collector.collect()
            logger.info(f"Collected {len(all_data['news'])} news articles")
        except Exception as e:
            logger.error(f"News collection failed: {e}")

        # 研报采集
        try:
            with ReportCollector() as collector:
                all_data['reports'] = collector.collect()
            logger.info(f"Collected {len(all_data['reports'])} reports")
        except Exception as e:
            logger.error(f"Report collection failed: {e}")

        return all_data

    def _filter_data(self, all_data: Dict[str, List]) -> Dict[str, List]:
        """筛选数据"""
        filtered = {}

        # 合并社交媒体数据
        social_posts = all_data['twitter'] + all_data['xueqiu']
        filtered['social_posts'] = self.keyword_filter.filter_by_keywords(social_posts)

        # 筛选新闻
        filtered['news'] = self.keyword_filter.filter_by_keywords(all_data['news'])

        # 研报不筛选
        filtered['reports'] = all_data['reports']

        # 保存到数据库
        self._save_to_database(filtered)

        logger.info(f"Filtered: {len(filtered['social_posts'])} social posts, "
                   f"{len(filtered['news'])} news, {len(filtered['reports'])} reports")

        return filtered

    def _save_to_database(self, data: Dict[str, List]):
        """保存数据到数据库"""
        # 保存社交媒体帖子
        for post in data.get('social_posts', []):
            try:
                self.db.add_social_post(post)
            except Exception as e:
                logger.debug(f"Failed to save social post: {e}")

        # 保存新闻
        for news in data.get('news', []):
            try:
                self.db.add_news(news)
            except Exception as e:
                logger.debug(f"Failed to save news: {e}")

        # 保存研报
        for report in data.get('reports', []):
            try:
                self.db.add_report(report)
            except Exception as e:
                logger.debug(f"Failed to save report: {e}")

    def _get_real_hot_stocks(self) -> List[Dict]:
        """获取真实的市场热门股票"""
        try:
            # 使用AkShare获取真实的市场热门股票
            hot_stocks = self.hot_stock_collector.collect_hot_stocks(limit=20)
            return hot_stocks
        except Exception as e:
            logger.error(f"Failed to get real hot stocks: {e}")
            # 降级方案：使用新闻提及统计
            return []

    def _analyze_hotness(self, filtered_data: Dict[str, List], date: datetime) -> List[Dict]:
        """分析股票热度（备用方法）"""
        # 合并所有内容进行分析
        all_items = filtered_data['social_posts'] + filtered_data['news']

        hot_stocks = self.keyword_filter.analyze_mentions(all_items, date)
        logger.info(f"Identified {len(hot_stocks)} hot stocks from news")

        return hot_stocks

    def _ai_analysis(self, filtered_data: Dict[str, List],
                     hot_stocks: List[Dict], date: datetime) -> Dict[str, Any]:
        """AI分析"""
        results = {}

        # 1. 每日市场综述
        try:
            results['daily_summary'] = self.ai_analyzer.generate_daily_summary(
                filtered_data['news'],
                filtered_data['social_posts'],
                date
            )
        except Exception as e:
            logger.error(f"Failed to generate daily summary: {e}")
            results['daily_summary'] = ""

        # 2. 个股投资建议（Top 20 - 分析所有热门股票）
        results['stock_analyses'] = []
        for stock in hot_stocks[:20]:
            try:
                stock_code = stock['stock_code']
                stock_name = stock['stock_name']

                # 获取相关数据
                related_data = self._get_stock_related_data(
                    stock_code,
                    filtered_data
                )

                advice_dict = self.ai_analyzer.generate_stock_advice(
                    stock_code,
                    stock_name,
                    related_data,
                    date
                )

                results['stock_analyses'].append({
                    'stock_code': stock_code,
                    'stock_name': stock_name,
                    'short_term': advice_dict.get('short_term', ''),
                    'long_term': advice_dict.get('long_term', '')
                })

            except Exception as e:
                logger.error(f"Failed to analyze {stock.get('stock_code')}: {e}")

        # 3. 研报中长期逻辑分析
        results['reports_with_logic'] = []
        for report in filtered_data['reports'][:10]:  # 为前10个研报生成中长期逻辑
            try:
                long_term_logic = self.ai_analyzer.generate_report_longterm_logic(report)
                report_data = report.copy()
                report_data['long_term_logic'] = long_term_logic
                results['reports_with_logic'].append(report_data)
                logger.info(f"Generated longterm logic for report: {report.get('stock_name', 'Unknown')}")
            except Exception as e:
                logger.error(f"Failed to generate report logic: {e}")
                report_data = report.copy()
                report_data['long_term_logic'] = ""
                results['reports_with_logic'].append(report_data)

        return results

    def _get_stock_related_data(self, stock_code: str,
                                filtered_data: Dict[str, List]) -> Dict[str, List]:
        """获取个股相关数据"""
        related = {
            'news': [],
            'posts': [],
            'reports': []
        }

        # 筛选相关新闻
        for news in filtered_data['news']:
            content = news.get('title', '') + news.get('content', '')
            if stock_code in content:
                related['news'].append(news)

        # 筛选相关帖子
        for post in filtered_data['social_posts']:
            if stock_code in post.get('content', ''):
                related['posts'].append(post)

        # 筛选相关研报
        for report in filtered_data['reports']:
            content = report.get('title', '') + report.get('summary', '')
            if stock_code in content:
                related['reports'].append(report)

        return related

    def _generate_report(self, analysis_results: Dict, hot_stocks: List[Dict],
                        filtered_data: Dict[str, List], date: datetime) -> str:
        """生成PDF报告"""
        # 统计数据来源
        data_sources = defaultdict(int)
        data_sources['hot_stocks'] = len(hot_stocks)

        report_data = {
            'daily_summary': analysis_results.get('daily_summary', ''),
            'hot_stocks': hot_stocks,
            'stock_analyses': analysis_results.get('stock_analyses', []),
            'reports': analysis_results.get('reports_with_logic', []),  # 传递包含中长期逻辑的研报
            'data_sources': dict(data_sources)
        }

        pdf_path = self.pdf_generator.generate_report(report_data, date)
        return pdf_path
