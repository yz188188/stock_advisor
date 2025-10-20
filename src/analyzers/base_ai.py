"""
AI分析器基类
定义统一的接口，支持多种AI提供商
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any
from datetime import datetime

from ..utils.logger import get_logger
from ..storage.database import get_db

logger = get_logger()


class BaseAIAnalyzer(ABC):
    """AI分析器抽象基类"""

    def __init__(self):
        self.db = get_db()
        self.model_name = "unknown"

    @abstractmethod
    def _call_ai(self, prompt: str, max_tokens: int = 4096, temperature: float = 0.7) -> str:
        """
        调用AI模型（子类必须实现）

        Args:
            prompt: 提示词
            max_tokens: 最大token数
            temperature: 温度参数

        Returns:
            AI生成的文本
        """
        pass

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
        news_summary = self._prepare_news_summary(news_list[:20])
        posts_summary = self._prepare_posts_summary(posts_list[:30])

        prompt = f"""你是一位专业的A股市场分析师。请根据以下{date.strftime('%Y年%m月%d日')}的市场信息，生成一份简洁的市场综述。

**新闻要点：**
{news_summary}

**社交媒体热点：**
{posts_summary}

请生成一份150字以内的简洁市场综述，包括：
1. 市场整体趋势和主要热点
2. 重点关注的板块或主题
3. 投资者情绪分析

要求：
- 客观专业，不做推荐
- 突出重点，语言简洁
- 避免夸张表述
"""

        try:
            summary = self._call_ai(prompt)

            # 保存分析结果
            import json
            self.db.add_analysis_result({
                'date': date,
                'type': 'daily_summary',
                'title': f"{date.strftime('%Y-%m-%d')} 市场综述",
                'content': summary,
                'sources': json.dumps({
                    'news_count': len(news_list),
                    'posts_count': len(posts_list)
                }),
                'model': self.model_name
            })

            logger.info("Generated daily summary successfully")
            return summary

        except Exception as e:
            logger.error(f"Failed to generate daily summary: {e}")
            return ""

    def generate_stock_advice(self, stock_code: str, stock_name: str,
                             related_data: Dict[str, Any], date: datetime) -> Dict[str, str]:
        """
        生成个股投资建议（包含短期和中长期分析）

        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            related_data: 相关数据（新闻、帖子、研报等）
            date: 日期

        Returns:
            包含short_term和long_term的字典
        """
        news = related_data.get('news', [])
        posts = related_data.get('posts', [])
        reports = related_data.get('reports', [])

        # 短期投资逻辑（100字）
        short_prompt = f"""你是一位专业的股票分析师。请针对股票 {stock_name}({stock_code}) 生成短期投资逻辑分析。

**相关新闻：**
{self._prepare_news_summary(news[:10])}

**市场讨论：**
{self._prepare_posts_summary(posts[:10])}

**研报摘要：**
{self._prepare_reports_summary(reports[:5])}

请生成一份100字以内的简洁投资逻辑分析，包括：
1. 当前热度原因分析
2. 主要利好或利空因素
3. 市场情绪和关注度

注意：
- 仅做分析，不做买卖推荐
- 客观陈述事实和逻辑
- 提示风险
"""

        # 中长期投资逻辑（200字）
        long_prompt = f"""你是一位专业的股票分析师。请针对股票 {stock_name}({stock_code}) 生成中长期投资逻辑分析。

相关新闻：
{self._prepare_news_summary(news[:10])}

研报摘要：
{self._prepare_reports_summary(reports[:5])}

请生成一份200字左右的简洁投资逻辑分析，包括：
1. 公司核心竞争力和行业地位
2. 中长期成长逻辑和发展前景
3. 主要风险因素

注意：
- 200字左右，简明扼要
- 聚焦3-12个月维度
- 客观分析，不做买卖推荐
- 直接输出纯文本，不要使用markdown格式（如**加粗**），不要使用特殊符号
"""

        try:
            # 生成短期分析
            short_term = self._call_ai(short_prompt)

            # 生成中长期分析
            long_term = self._call_ai(long_prompt)

            # 保存分析结果
            import json
            self.db.add_analysis_result({
                'date': date,
                'type': 'stock_advice',
                'stock_code': stock_code,
                'title': f"{stock_name}({stock_code}) 投资逻辑分析",
                'content': f"短期：{short_term}\n\n中长期：{long_term}",
                'sources': json.dumps({
                    'news_count': len(news),
                    'posts_count': len(posts),
                    'reports_count': len(reports)
                }),
                'model': self.model_name
            })

            logger.info(f"Generated advice for {stock_code} successfully")
            return {
                'short_term': short_term,
                'long_term': long_term
            }

        except Exception as e:
            logger.error(f"Failed to generate advice for {stock_code}: {e}")
            return {
                'short_term': "",
                'long_term': ""
            }

    def generate_report_longterm_logic(self, report: Dict[str, Any]) -> str:
        """
        基于研报内容生成中长期投资逻辑

        Args:
            report: 研报数据（包含摘要）

        Returns:
            中长期投资逻辑文本
        """
        summary = report.get('summary', '')
        if not summary or len(summary) < 100:
            return ""

        stock_name = report.get('stock_name', '')
        rating = report.get('rating', '')
        institution = report.get('institution', '')

        prompt = f"""你是一位专业的投资分析师。请基于以下研报内容，提炼出{stock_name}的中长期投资逻辑（400字左右）。

研报评级：{rating}
研究机构：{institution}

研报摘要：
{summary}

请提炼：
1. 核心投资主题和逻辑（为什么看好这只股票）
2. 中长期成长驱动力（3-12个月维度）
3. 关键财务数据或业绩预期（如果有）
4. 主要风险提示

要求：
- 400字左右，结构清晰，段落分明
- 客观专业，不夸大
- 聚焦中长期价值
- 直接输出纯文本，不要使用markdown格式（如**加粗**），不要使用特殊符号
- 用自然语言表达，段落之间用句号分隔
"""

        try:
            logic = self._call_ai(prompt)
            logger.debug(f"Generated longterm logic for report: {len(logic)} chars")
            return logic
        except Exception as e:
            logger.debug(f"Failed to generate report longterm logic: {e}")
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
            insights = self._call_ai(prompt)

            # 保存分析结果
            import json
            self.db.add_analysis_result({
                'date': date,
                'type': 'report_extract',
                'title': f"{date.strftime('%Y-%m-%d')} 研报要点",
                'content': insights,
                'sources': json.dumps({'reports_count': len(reports)}),
                'model': self.model_name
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

            # 构建研报信息
            info_parts = [f"[{institution}]"]

            # 如果有股票信息（东方财富研报）
            if report.get('stock_code'):
                stock_info = f"{report.get('stock_name', '')}({report.get('stock_code', '')})"
                info_parts.append(stock_info)

            # 如果有评级信息（东方财富研报）
            if report.get('rating'):
                rating = report.get('rating', '')
                rating_change = report.get('rating_change', '')
                rating_info = f"【{rating}】" if rating else ""
                if rating_change:
                    rating_info += f"({rating_change})"
                if rating_info:
                    info_parts.append(rating_info)

            # 格式化输出
            info_line = " ".join(info_parts)

            # 如果有摘要，添加摘要；否则只显示标题
            summary = report.get('summary', '')[:100]
            if summary:
                lines.append(f"{i}. {info_line}\n   《{title}》\n   {summary}")
            else:
                lines.append(f"{i}. {info_line}\n   《{title}》")

        return '\n\n'.join(lines) if lines else "无"
