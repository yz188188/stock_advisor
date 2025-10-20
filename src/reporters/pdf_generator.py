"""
PDF报告生成器
使用reportlab生成格式化的PDF报告
"""

from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from ..utils.config import get_config
from ..utils.logger import get_logger

logger = get_logger()


class PDFGenerator:
    """PDF报告生成器"""

    def __init__(self):
        self.config = get_config()
        self.output_config = self.config.output_config

        # 注册中文字体（使用系统自带字体）
        try:
            # macOS 系统字体
            pdfmetrics.registerFont(TTFont('SimHei', '/System/Library/Fonts/STHeiti Light.ttc'))
            self.chinese_font = 'SimHei'
        except:
            try:
                # Linux 系统字体
                pdfmetrics.registerFont(TTFont('SimHei', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'))
                self.chinese_font = 'SimHei'
            except:
                logger.warning("Chinese font not found, using default font")
                self.chinese_font = 'Helvetica'

        self._setup_styles()

    def _setup_styles(self):
        """设置样式"""
        styles = getSampleStyleSheet()

        # 标题样式
        self.title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontName=self.chinese_font,
            fontSize=24,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=30,
            alignment=TA_CENTER,
        )

        # 一级标题
        self.h1_style = ParagraphStyle(
            'CustomH1',
            parent=styles['Heading1'],
            fontName=self.chinese_font,
            fontSize=18,
            textColor=colors.HexColor('#2c3e50'),
            spaceAfter=12,
            spaceBefore=12,
        )

        # 二级标题
        self.h2_style = ParagraphStyle(
            'CustomH2',
            parent=styles['Heading2'],
            fontName=self.chinese_font,
            fontSize=14,
            textColor=colors.HexColor('#34495e'),
            spaceAfter=10,
            spaceBefore=10,
        )

        # 正文样式
        self.body_style = ParagraphStyle(
            'CustomBody',
            parent=styles['BodyText'],
            fontName=self.chinese_font,
            fontSize=11,
            leading=18,
            alignment=TA_JUSTIFY,
            spaceAfter=10,
        )

        # 小字样式
        self.small_style = ParagraphStyle(
            'CustomSmall',
            parent=styles['BodyText'],
            fontName=self.chinese_font,
            fontSize=9,
            textColor=colors.grey,
        )

    def generate_report(self, data: Dict[str, Any], date: datetime) -> str:
        """
        生成PDF报告

        Args:
            data: 报告数据
            date: 报告日期

        Returns:
            生成的PDF文件路径
        """
        # 生成文件路径
        output_path = self._get_output_path(date)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # 创建PDF文档
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm,
        )

        # 构建内容
        story = []

        # 标题
        story.append(Paragraph(f"A股市场分析报告", self.title_style))
        story.append(Paragraph(
            f"{date.strftime('%Y年%m月%d日')}",
            self.small_style
        ))
        story.append(Spacer(1, 20))

        # 1. 市场综述
        story.append(Paragraph("一、市场综述", self.h1_style))
        if 'daily_summary' in data:
            story.append(Paragraph(data['daily_summary'], self.body_style))
        story.append(Spacer(1, 15))

        # 2. 热门股票
        story.append(Paragraph("二、热门股票Top20", self.h1_style))
        if 'hot_stocks' in data:
            story.extend(self._create_hot_stocks_table(data['hot_stocks']))
        story.append(Spacer(1, 15))

        # 3. 个股分析
        story.append(Paragraph("三、个股投资逻辑分析（Top 20）", self.h1_style))
        if 'stock_analyses' in data:
            for analysis in data['stock_analyses'][:20]:  # Top 20 - 显示所有分析
                story.extend(self._create_stock_analysis(analysis))
        story.append(Spacer(1, 15))

        # 4. 研报列表（逐条展示）
        story.append(Paragraph("四、最新研报", self.h1_style))
        if 'reports' in data and data['reports']:
            story.extend(self._create_report_list(data['reports']))
        else:
            story.append(Paragraph("暂无研报数据", self.body_style))
        story.append(Spacer(1, 15))

        # 5. 数据来源说明
        story.append(Paragraph("五、数据来源", self.h1_style))
        if 'data_sources' in data:
            story.extend(self._create_data_sources(data['data_sources']))

        # 页脚
        story.append(Spacer(1, 20))
        story.append(Paragraph(
            f"报告生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            self.small_style
        ))
        story.append(Paragraph(
            "免责声明：本报告仅供参考，不构成投资建议。投资有风险，入市需谨慎。",
            self.small_style
        ))

        # 生成PDF
        doc.build(story)
        logger.info(f"Generated PDF report: {output_path}")

        return str(output_path)

    def _create_hot_stocks_table(self, hot_stocks: List[Dict]) -> List:
        """创建热门股票表格"""
        elements = []

        # 表格数据（支持两种数据源：市场数据和新闻热度）
        # 检测数据类型
        has_market_data = hot_stocks and 'change_pct' in hot_stocks[0]

        if has_market_data:
            # 市场数据表格：涨跌幅、价格等
            data = [['排名', '股票代码', '股票名称', '涨跌幅', '最新价', '原因']]
            for i, stock in enumerate(hot_stocks[:20], 1):
                data.append([
                    str(i),
                    stock['stock_code'],
                    stock['stock_name'],
                    f"{stock.get('change_pct', 0):.2f}%",
                    f"{stock.get('price', 0):.2f}",
                    stock.get('reason', ''),
                ])
        else:
            # 新闻热度数据表格
            data = [['排名', '股票代码', '股票名称', '热度分数', '提及次数', '正面', '负面']]
            for i, stock in enumerate(hot_stocks[:20], 1):
                data.append([
                    str(i),
                    stock['stock_code'],
                    stock['stock_name'],
                    f"{stock['heat_score']:.1f}",
                    str(stock.get('mention_count', 0)),
                    str(stock.get('positive_count', 0)),
                    str(stock.get('negative_count', 0)),
                ])

        # 创建表格（根据数据类型调整列宽）
        if has_market_data:
            col_widths = [1.5*cm, 2.5*cm, 4*cm, 2*cm, 2*cm, 3*cm]
        else:
            col_widths = [1*cm, 2*cm, 3*cm, 2*cm, 2*cm, 1.5*cm, 1.5*cm]
        table = Table(data, colWidths=col_widths)
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, 0), self.chinese_font),
            ('FONTNAME', (0, 1), (-1, -1), self.chinese_font),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f0f0')]),
        ]))

        elements.append(table)
        elements.append(Spacer(1, 10))

        return elements

    def _create_stock_analysis(self, analysis: Dict) -> List:
        """创建个股分析部分（包含短期和中长期逻辑）"""
        elements = []

        stock_name = analysis.get('stock_name', '')
        stock_code = analysis.get('stock_code', '')
        short_term = analysis.get('short_term', '')
        long_term = analysis.get('long_term', '')

        # 标题
        elements.append(Paragraph(
            f"{stock_name}（{stock_code}）",
            self.h2_style
        ))

        # 短期投资逻辑
        if short_term:
            elements.append(Paragraph(
                f"<b>短期逻辑：</b>{short_term}",
                self.body_style
            ))
            elements.append(Spacer(1, 6))

        # 中长期投资逻辑
        if long_term:
            elements.append(Paragraph(
                f"<b>中长期逻辑：</b>{long_term}",
                self.body_style
            ))

        elements.append(Spacer(1, 12))

        return elements

    def _create_report_list(self, reports: List[Dict]) -> List:
        """创建研报列表（仅显示中长期投资逻辑）"""
        elements = []

        for i, report in enumerate(reports[:20], 1):  # 最多显示20条
            # 标题：股票名称 + 报告标题
            stock_name = report.get('stock_name', '')
            stock_code = report.get('stock_code', '')
            title = report.get('title', '未知标题')

            # 构建标题文本
            if stock_name and stock_code:
                title_text = f"{i}. {stock_name}（{stock_code}）- 《{title}》"
            elif stock_name:
                title_text = f"{i}. {stock_name} - 《{title}》"
            else:
                title_text = f"{i}. 《{title}》"

            elements.append(Paragraph(title_text, self.h2_style))

            # 只显示中长期投资逻辑
            long_term_logic = report.get('long_term_logic', '')
            if long_term_logic:
                elements.append(Paragraph(long_term_logic, self.body_style))
            else:
                elements.append(Paragraph("暂无投资逻辑分析", self.small_style))

            elements.append(Spacer(1, 15))

        return elements

    def _create_data_sources(self, sources: Dict[str, int]) -> List:
        """创建数据来源说明"""
        elements = []

        source_names = {
            'twitter': 'Twitter',
            'xueqiu': '雪球',
            'eastmoney': '东方财富',
            'tonghuashun': '同花顺',
            'cls': '财联社',
            'luobo': '萝卜投研',
            'huibo': '慧博投研',
            'ths': '同花顺研报',
        }

        lines = []
        for source, count in sources.items():
            name = source_names.get(source, source)
            lines.append(f"• {name}：{count}条")

        text = '<br/>'.join(lines)
        elements.append(Paragraph(text, self.body_style))

        return elements

    def _get_output_path(self, date: datetime) -> Path:
        """获取输出文件路径"""
        output_dir = Path(self.output_config.get('path', 'outputs/reports'))
        template = self.output_config.get('filename_template', 'stock_report_{date}.pdf')
        filename = template.format(date=date.strftime('%Y%m%d'))

        return output_dir / filename
