"""
数据库操作模块
提供数据库连接、会话管理和基础CRUD操作
"""

import os
from contextlib import contextmanager
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta

from sqlalchemy import create_engine, desc, func
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError

from .models import Base, Stock, News, SocialPost, Report, StockMention, AnalysisResult, ReportMetadata


class Database:
    """数据库管理类"""

    def __init__(self, db_url: str = None):
        """初始化数据库连接"""
        if db_url is None:
            db_url = os.getenv('DATABASE_URL', 'sqlite:///data/stock_advisor.db')

        self.engine = create_engine(db_url, echo=False)
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.create_tables()

    def create_tables(self):
        """创建所有表"""
        Base.metadata.create_all(self.engine)

    @contextmanager
    def get_session(self) -> Session:
        """获取数据库会话上下文管理器"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except SQLAlchemyError as e:
            session.rollback()
            raise e
        finally:
            session.close()

    # ========== Stock Operations ==========
    def upsert_stock(self, code: str, name: str, market: str = None, sector: str = None) -> Stock:
        """插入或更新股票信息"""
        with self.get_session() as session:
            stock = session.query(Stock).filter_by(code=code).first()
            if stock:
                stock.name = name
                stock.market = market or stock.market
                stock.sector = sector or stock.sector
                stock.updated_at = datetime.now()
            else:
                stock = Stock(code=code, name=name, market=market, sector=sector)
                session.add(stock)
            session.flush()
            return stock

    def get_stock(self, code: str) -> Optional[Stock]:
        """根据代码获取股票"""
        with self.get_session() as session:
            return session.query(Stock).filter_by(code=code).first()

    # ========== News Operations ==========
    def add_news(self, news_data: Dict[str, Any]) -> News:
        """添加新闻"""
        with self.get_session() as session:
            news = News(**news_data)
            session.add(news)
            session.flush()
            return news

    def get_news_by_date(self, date: datetime, limit: int = 100) -> List[News]:
        """获取指定日期的新闻"""
        with self.get_session() as session:
            start = date.replace(hour=0, minute=0, second=0)
            end = date.replace(hour=23, minute=59, second=59)
            return session.query(News).filter(
                News.collected_at.between(start, end)
            ).order_by(desc(News.published_at)).limit(limit).all()

    # ========== Social Post Operations ==========
    def add_social_post(self, post_data: Dict[str, Any]) -> SocialPost:
        """添加社交媒体帖子"""
        with self.get_session() as session:
            # 检查是否已存在
            if 'post_id' in post_data:
                existing = session.query(SocialPost).filter_by(post_id=post_data['post_id']).first()
                if existing:
                    return existing

            post = SocialPost(**post_data)
            session.add(post)
            session.flush()
            return post

    def get_social_posts_by_date(self, date: datetime, platform: str = None, limit: int = 200) -> List[SocialPost]:
        """获取指定日期的社交媒体帖子"""
        with self.get_session() as session:
            start = date.replace(hour=0, minute=0, second=0)
            end = date.replace(hour=23, minute=59, second=59)
            query = session.query(SocialPost).filter(
                SocialPost.collected_at.between(start, end)
            )
            if platform:
                query = query.filter_by(platform=platform)
            return query.order_by(desc(SocialPost.published_at)).limit(limit).all()

    # ========== Report Operations ==========
    def add_report(self, report_data: Dict[str, Any]) -> Report:
        """添加研报"""
        with self.get_session() as session:
            report = Report(**report_data)
            session.add(report)
            session.flush()
            return report

    def get_reports_by_date(self, date: datetime, limit: int = 50) -> List[Report]:
        """获取指定日期的研报"""
        with self.get_session() as session:
            start = date.replace(hour=0, minute=0, second=0)
            end = date.replace(hour=23, minute=59, second=59)
            return session.query(Report).filter(
                Report.collected_at.between(start, end)
            ).order_by(desc(Report.published_at)).limit(limit).all()

    # ========== Stock Mention Operations ==========
    def upsert_stock_mention(self, stock_code: str, date: datetime, **kwargs) -> StockMention:
        """插入或更新股票提及统计"""
        with self.get_session() as session:
            mention = session.query(StockMention).filter_by(
                stock_code=stock_code,
                date=date.date()
            ).first()

            if mention:
                for key, value in kwargs.items():
                    setattr(mention, key, value)
            else:
                mention = StockMention(stock_code=stock_code, date=date, **kwargs)
                session.add(mention)

            session.flush()
            return mention

    def get_top_mentioned_stocks(self, date: datetime, limit: int = 20) -> List[StockMention]:
        """获取当日热度最高的股票"""
        with self.get_session() as session:
            return session.query(StockMention).filter_by(
                date=date.date()
            ).order_by(desc(StockMention.heat_score)).limit(limit).all()

    # ========== Analysis Result Operations ==========
    def add_analysis_result(self, result_data: Dict[str, Any]) -> AnalysisResult:
        """添加分析结果"""
        with self.get_session() as session:
            result = AnalysisResult(**result_data)
            session.add(result)
            session.flush()
            return result

    def get_analysis_by_date(self, date: datetime, type: str = None) -> List[AnalysisResult]:
        """获取指定日期的分析结果"""
        with self.get_session() as session:
            start = date.replace(hour=0, minute=0, second=0)
            end = date.replace(hour=23, minute=59, second=59)
            query = session.query(AnalysisResult).filter(
                AnalysisResult.date.between(start, end)
            )
            if type:
                query = query.filter_by(type=type)
            return query.order_by(desc(AnalysisResult.created_at)).all()

    # ========== Report Metadata Operations ==========
    def create_report_metadata(self, date: datetime, **kwargs) -> ReportMetadata:
        """创建报告元数据"""
        with self.get_session() as session:
            metadata = ReportMetadata(date=date, **kwargs)
            session.add(metadata)
            session.flush()
            return metadata

    def update_report_metadata(self, date: datetime, **kwargs):
        """更新报告元数据"""
        with self.get_session() as session:
            metadata = session.query(ReportMetadata).filter_by(date=date.date()).first()
            if metadata:
                for key, value in kwargs.items():
                    setattr(metadata, key, value)


# 全局数据库实例
_db_instance = None


def get_db() -> Database:
    """获取数据库实例（单例模式）"""
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
    return _db_instance
