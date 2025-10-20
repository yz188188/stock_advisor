"""
AI分析模块
使用Claude API进行智能分析
"""

from typing import List, Dict, Any
from datetime import datetime
import json

from anthropic import Anthropic

from ..utils.config import get_config
from ..utils.logger import get_logger
from ..storage.database import get_db

logger = get_logger()


class AIAnalyzer:
    """AI分析器"""

    def __init__(self):
        self.config = get_config()
        self.analyzer_config = self.config.analyzer_config
        self.db = get_db()

        # 初始化Anthropic客户端
        api_key = self.config.anthropic_api_key
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment")

        self.client = Anthropic(api_key=api_key)
        self.model = self.analyzer_config.get('model', 'claude-3-5-sonnet-20241022')

    def generate_daily_summary(self, news_list: List[Dict], posts_list: List[Dict], date: datetime) -> str:
        """
        生成每日市场综述

        Args:
            news_list: 新闻列表
            posts_list: 社交媒体帖子列表
            date: 日期

        Returns:
            市场综述文本
        """
        # 准备数据摘要
        news_summary = self._prepare_news_summary(news_list[:20])
        posts_summary = self._prepare_posts_summary(posts_list[:30])

        prompt = f"""你是一位专业的A股市场分析师。请根据以下{date.strftime('%Y年%m月%d日')}的市场信息，生成一份简洁的市场综述。

**新闻要点：**
{news_summary}

**社交媒体热点：**
{posts_summary}

请生成一份500字以内的市场综述，包括：
1. 市场整体趋势和主要热点
2. 重点关注的板块或主题
3. 投资者情绪分析

要求：
- 客观专业，不做推荐
- 突出重点，语言简洁
- 避免夸张表述
"""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.analyzer_config.get('max_tokens', 4096),
                temperature=self.analyzer_config.get('temperature', 0.7),
                messages=[{"role": "user", "content": prompt}]
            )

            summary = response.content[0].text

            # 保存分析结果
            self.db.add_analysis_result({
                'date': date,
                'type': 'daily_summary',
                'title': f"{date.strftime('%Y-%m-%d')} 市场综述",
                'content': summary,
                'sources': json.dumps({
                    'news_count': len(news_list),
                    'posts_count': len(posts_list)
                }),
                'model': self.model
            })

            logger.info("Generated daily summary successfully")
            return summary

        except Exception as e:
            logger.error(f"Failed to generate daily summary: {e}")
            return ""

    def generate_stock_advice(self, stock_code: str, stock_name: str,
                             related_data: Dict[str, Any], date: datetime) -> str:
        """
        生成个股投资建议

        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            related_data: 相关数据（新闻、帖子、研报等）
            date: 日期

        Returns:
            投资建议文本
        """
        news = related_data.get('news', [])
        posts = related_data.get('posts', [])
        reports = related_data.get('reports', [])

        prompt = f"""你是一位专业的股票分析师。请针对股票 {stock_name}({stock_code}) 生成投资逻辑分析。

**相关新闻：**
{self._prepare_news_summary(news[:10])}

**市场讨论：**
{self._prepare_posts_summary(posts[:10])}

**研报摘要：**
{self._prepare_reports_summary(reports[:5])}

请生成一份300字以内的投资逻辑分析，包括：
1. 当前热度原因分析
2. 主要利好或利空因素
3. 市场情绪和关注度

注意：
- 仅做分析，不做买卖推荐
- 客观陈述事实和逻辑
- 提示风险
"""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.analyzer_config.get('max_tokens', 4096),
                temperature=self.analyzer_config.get('temperature', 0.7),
                messages=[{"role": "user", "content": prompt}]
            )

            advice = response.content[0].text

            # 保存分析结果
            self.db.add_analysis_result({
                'date': date,
                'type': 'stock_advice',
                'stock_code': stock_code,
                'title': f"{stock_name}({stock_code}) 投资逻辑分析",
                'content': advice,
                'sources': json.dumps({
                    'news_count': len(news),
                    'posts_count': len(posts),
                    'reports_count': len(reports)
                }),
                'model': self.model
            })

            logger.info(f"Generated advice for {stock_code} successfully")
            return advice

        except Exception as e:
            logger.error(f"Failed to generate advice for {stock_code}: {e}")
            return ""

    def extract_report_insights(self, reports: List[Dict[str, Any]], date: datetime) -> str:
        """
        提取研报核心观点

        Args:
            reports: 研报列表
            date: 日期

        Returns:
            研报要点总结
        """
        if not reports:
            return ""

        reports_text = self._prepare_reports_summary(reports[:10])

        prompt = f"""请总结以下研报的核心观点和投资建议。

**研报内容：**
{reports_text}

请提取：
1. 主要看好的板块和个股
2. 关键投资逻辑
3. 风险提示

要求简洁，300字以内。
"""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.analyzer_config.get('max_tokens', 4096),
                temperature=self.analyzer_config.get('temperature', 0.7),
                messages=[{"role": "user", "content": prompt}]
            )

            insights = response.content[0].text

            # 保存分析结果
            self.db.add_analysis_result({
                'date': date,
                'type': 'report_extract',
                'title': f"{date.strftime('%Y-%m-%d')} 研报要点",
                'content': insights,
                'sources': json.dumps({'reports_count': len(reports)}),
                'model': self.model
            })

            logger.info("Extracted report insights successfully")
            return insights

        except Exception as e:
            logger.error(f"Failed to extract report insights: {e}")
            return ""

    def _prepare_news_summary(self, news_list: List[Dict]) -> str:
        """准备新闻摘要"""
        lines = []
        for i, news in enumerate(news_list, 1):
            title = news.get('title', '')
            source = news.get('source', '')
            lines.append(f"{i}. [{source}] {title}")
        return '\n'.join(lines) if lines else "无"

    def _prepare_posts_summary(self, posts_list: List[Dict]) -> str:
        """准备社交媒体帖子摘要"""
        lines = []
        for i, post in enumerate(posts_list, 1):
            content = post.get('content', '')[:100]
            platform = post.get('platform', '')
            author = post.get('author', '')
            lines.append(f"{i}. [{platform}@{author}] {content}")
        return '\n'.join(lines) if lines else "无"

    def _prepare_reports_summary(self, reports_list: List[Dict]) -> str:
        """准备研报摘要"""
        lines = []
        for i, report in enumerate(reports_list, 1):
            title = report.get('title', '')
            institution = report.get('institution', '')
            summary = report.get('summary', '')[:100]
            lines.append(f"{i}. [{institution}] {title}\n   {summary}")
        return '\n'.join(lines) if lines else "无"
