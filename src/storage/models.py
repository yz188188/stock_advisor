"""
数据模型定义
使用SQLAlchemy ORM
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class Stock(Base):
    """股票基本信息表"""
    __tablename__ = 'stocks'

    id = Column(Integer, primary_key=True)
    code = Column(String(10), unique=True, nullable=False, index=True)  # 股票代码
    name = Column(String(50), nullable=False)  # 股票名称
    market = Column(String(10))  # 市场（SH/SZ/BJ）
    sector = Column(String(50))  # 所属板块
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 关系
    news = relationship("News", back_populates="stock")
    reports = relationship("Report", back_populates="stock")
    mentions = relationship("StockMention", back_populates="stock")


class News(Base):
    """财经新闻表"""
    __tablename__ = 'news'

    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)  # 标题
    content = Column(Text)  # 内容
    source = Column(String(50))  # 来源（eastmoney/tonghuashun/cls）
    url = Column(String(500))  # 链接
    author = Column(String(100))  # 作者
    published_at = Column(DateTime)  # 发布时间
    stock_code = Column(String(10), ForeignKey('stocks.code'), index=True)  # 相关股票
    sentiment = Column(String(20))  # 情感倾向（positive/negative/neutral）
    collected_at = Column(DateTime, default=datetime.now, index=True)

    # 关系
    stock = relationship("Stock", back_populates="news")


class SocialPost(Base):
    """社交媒体帖子表"""
    __tablename__ = 'social_posts'

    id = Column(Integer, primary_key=True)
    platform = Column(String(20), nullable=False, index=True)  # 平台（twitter/xueqiu）
    post_id = Column(String(100), unique=True)  # 平台上的帖子ID
    author = Column(String(100))  # 作者
    content = Column(Text, nullable=False)  # 内容
    url = Column(String(500))  # 链接
    likes = Column(Integer, default=0)  # 点赞数
    comments = Column(Integer, default=0)  # 评论数
    shares = Column(Integer, default=0)  # 转发数
    published_at = Column(DateTime)  # 发布时间
    sentiment = Column(String(20))  # 情感倾向
    collected_at = Column(DateTime, default=datetime.now, index=True)


class Report(Base):
    """研报表"""
    __tablename__ = 'reports'

    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)  # 标题
    summary = Column(Text)  # 摘要
    source = Column(String(50))  # 来源（luobo/huibo/ths）
    url = Column(String(500))  # 链接
    institution = Column(String(100))  # 机构
    analyst = Column(String(100))  # 分析师
    stock_code = Column(String(10), ForeignKey('stocks.code'), index=True)  # 相关股票
    rating = Column(String(50))  # 评级（买入/增持/持有等）
    target_price = Column(Float)  # 目标价
    published_at = Column(DateTime)  # 发布时间
    collected_at = Column(DateTime, default=datetime.now, index=True)

    # 关系
    stock = relationship("Stock", back_populates="reports")


class StockMention(Base):
    """股票提及统计表"""
    __tablename__ = 'stock_mentions'

    id = Column(Integer, primary_key=True)
    stock_code = Column(String(10), ForeignKey('stocks.code'), nullable=False, index=True)
    date = Column(DateTime, nullable=False, index=True)  # 统计日期
    mention_count = Column(Integer, default=0)  # 提及次数
    positive_count = Column(Integer, default=0)  # 正面提及
    negative_count = Column(Integer, default=0)  # 负面提及
    neutral_count = Column(Integer, default=0)  # 中性提及
    heat_score = Column(Float, default=0.0)  # 热度分数

    # 关系
    stock = relationship("Stock", back_populates="mentions")


class AnalysisResult(Base):
    """AI分析结果表"""
    __tablename__ = 'analysis_results'

    id = Column(Integer, primary_key=True)
    date = Column(DateTime, nullable=False, index=True)  # 分析日期
    type = Column(String(50), nullable=False)  # 类型（daily_summary/stock_advice/report_extract）
    stock_code = Column(String(10), index=True)  # 相关股票（可为空，如市场综述）
    title = Column(String(200))  # 标题
    content = Column(Text, nullable=False)  # 分析内容
    sources = Column(Text)  # 数据来源（JSON格式）
    model = Column(String(50))  # 使用的AI模型
    created_at = Column(DateTime, default=datetime.now)


class ReportMetadata(Base):
    """报告元数据表"""
    __tablename__ = 'report_metadata'

    id = Column(Integer, primary_key=True)
    date = Column(DateTime, nullable=False, unique=True, index=True)  # 报告日期
    pdf_path = Column(String(500))  # PDF文件路径
    status = Column(String(20), default='pending')  # 状态（pending/generated/failed）
    error_message = Column(Text)  # 错误信息
    data_sources = Column(Text)  # 数据来源统计（JSON格式）
    created_at = Column(DateTime, default=datetime.now)
    completed_at = Column(DateTime)  # 完成时间
