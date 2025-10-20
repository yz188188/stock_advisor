# Stock Advisor

AI驱动的A股投资顾问系统 - 自动采集Twitter/雪球/财经新闻/研报，智能分析投资逻辑

## 功能特性

- **多源数据采集**：自动采集Twitter、雪球、东方财富、同花顺、财联社、萝卜投研、慧博投研、同花顺研报等多平台数据
- **智能热度分析**：基于关键词和提及频次，动态筛选Top20热门股票
- **AI投资分析**：支持多种AI（Claude/通义千问/Ollama本地），生成市场综述、个股投资逻辑分析、研报要点提取
- **定时自动运行**：支持每日早中晚定时采集和分析
- **PDF报告生成**：自动生成格式化的投资分析PDF报告

## 系统架构

```
stock_advisor/
├── src/
│   ├── collectors/      # 数据采集模块
│   │   ├── twitter_collector.py    # Twitter采集
│   │   ├── xueqiu_collector.py     # 雪球采集
│   │   ├── news_collector.py       # 新闻采集
│   │   └── report_collector.py     # 研报采集
│   ├── analyzers/       # 分析模块
│   │   ├── keyword_filter.py       # 关键词筛选
│   │   └── ai_analyzer.py          # AI分析
│   ├── storage/         # 数据存储
│   │   ├── models.py               # 数据模型
│   │   └── database.py             # 数据库操作
│   ├── reporters/       # 报告生成
│   │   └── pdf_generator.py       # PDF生成器
│   ├── scheduler/       # 定时任务
│   │   └── tasks.py                # 任务编排
│   └── utils/          # 工具函数
│       ├── config.py               # 配置管理
│       └── logger.py               # 日志系统
├── config/
│   ├── config.yaml      # 主配置文件
│   └── keywords.yaml    # 关键词配置
├── data/                # 数据库文件
├── outputs/reports/     # 生成的PDF报告
├── logs/                # 日志文件
├── main.py              # 主入口
└── requirements.txt     # 依赖管理
```

## 快速开始

### 1. 环境要求

- Python 3.10+
- pip 或 conda

### 2. 安装依赖

```bash
# 克隆项目
git clone <your-repo-url>
cd stock_advisor

# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/macOS
# 或
venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 安装snscrape（Twitter采集）
pip install snscrape

# macOS用户可能需要安装中文字体支持
# 系统已有 STHeiti Light 字体，无需额外安装
```

### 3. 配置

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，填入必要的API密钥
nano .env
```

**AI配置（四选一）**：
- `QWEN_API_KEY`: 阿里云通义千问API密钥 **（推荐！免费）**
- `GEMINI_API_KEY`: Google Gemini API密钥（免费）
- `ANTHROPIC_API_KEY`: Claude API密钥（付费）
- Ollama本地模型（完全免费，需要本地安装）

**可选配置**：
- `XUEQIU_COOKIE`: 雪球Cookie（提高访问成功率）
- `HTTP_PROXY`: HTTP代理（如需要）

### AI提供商选择

系统支持四种AI提供商，请在 `config/config.yaml` 中配置：

```yaml
ai:
  provider: "qwen"  # 选项: qwen, gemini, claude, ollama
  model: "qwen-plus"  # 根据provider选择对应模型
```

#### 方案1: 阿里云通义千问（推荐）
**免费额度**: 每天500次免费调用
**优势**: 中文能力强，完全免费，注册即可使用

1. 访问 https://dashscope.aliyun.com/
2. 注册并获取API密钥
3. 在 `.env` 中配置：
   ```
   QWEN_API_KEY=sk-xxx
   ```
4. 在 `config/config.yaml` 中设置：
   ```yaml
   ai:
     provider: "qwen"
     model: "qwen-plus"  # 或 qwen-turbo, qwen-max
   ```

#### 方案2: Google Gemini（免费）
**免费额度**: 每分钟15次免费调用，每天1500次
**优势**: 免费，性能优秀，中文支持良好

1. 访问 https://aistudio.google.com/apikey
2. 使用Google账号登录并创建API密钥
3. 在 `.env` 中配置：
   ```
   GEMINI_API_KEY=your_api_key_here
   ```
4. 在 `config/config.yaml` 中设置：
   ```yaml
   ai:
     provider: "gemini"
     model: "gemini-2.0-flash-exp"  # 或 gemini-2.5-flash, gemini-1.5-flash
   ```

#### 方案3: Ollama本地模型（完全免费）
**优势**: 完全免费，无网络依赖，隐私安全
**要求**: 需要8GB+内存，推荐16GB

1. 安装Ollama: https://ollama.ai
   ```bash
   # macOS/Linux
   curl -fsSL https://ollama.ai/install.sh | sh
   ```

2. 下载中文模型：
   ```bash
   ollama pull qwen2.5:latest  # 阿里Qwen2.5（推荐）
   # 或
   ollama pull deepseek-v2:latest  # Deepseek V2
   ```

3. 在 `config/config.yaml` 中设置：
   ```yaml
   ai:
     provider: "ollama"
     model: "qwen2.5:latest"
     ollama_base_url: "http://localhost:11434"
   ```

#### 方案4: Claude（付费）
需要Claude API密钥，配置 `ANTHROPIC_API_KEY`

### 4. 运行

**单次运行**（立即执行一次完整流程）：
```bash
python main.py run
```

**定时运行**（按配置的时间自动执行）：
```bash
python main.py schedule
```

## 配置说明

### 主配置文件：config/config.yaml

```yaml
# API配置
api:
  anthropic_api_key: "${ANTHROPIC_API_KEY}"

# 调度配置
schedule:
  times:
    - "08:00"  # 早盘前
    - "12:00"  # 午盘
    - "18:00"  # 收盘后

# 数据源配置
collectors:
  twitter:
    enabled: true
    keywords: ["A股", "股市", "上证指数"]
    max_posts: 100

  xueqiu:
    enabled: true
    max_posts: 100

  news:
    enabled: true
    sources: ["eastmoney", "tonghuashun", "cls"]
    max_articles: 50

  reports:
    enabled: true
    sources: ["luobo", "huibo", "ths"]
    max_reports: 30

# 筛选配置
filter:
  min_mentions: 3      # 最少提及次数
  top_n: 20           # 输出Top N股票
  exclude_st: true    # 排除ST股票

# 输出配置
output:
  format: "pdf"
  path: "outputs/reports"
```

### 关键词配置：config/keywords.yaml

可自定义市场关键词、情感关键词、板块关键词等。

## 使用示例

### 单次运行

```bash
$ python main.py run

============================================================
  Stock Advisor - AI驱动的A股投资顾问系统
  Version 1.0.0
============================================================

2025-10-16 20:00:00 | INFO | Starting full pipeline...
2025-10-16 20:01:23 | INFO | Collected 85 Twitter posts
2025-10-16 20:02:45 | INFO | Collected 92 Xueqiu posts
2025-10-16 20:03:12 | INFO | Collected 48 news articles
2025-10-16 20:04:01 | INFO | Collected 25 reports
2025-10-16 20:05:30 | INFO | Identified 23 hot stocks
2025-10-16 20:08:15 | INFO | Generated daily summary
2025-10-16 20:12:40 | INFO | Generated advice for 10 stocks
2025-10-16 20:13:20 | INFO | Report generated: outputs/reports/stock_report_20251016.pdf
```

### 定时运行

```bash
$ python main.py schedule

============================================================
  Stock Advisor - AI驱动的A股投资顾问系统
  Version 1.0.0
============================================================

2025-10-16 20:00:00 | INFO | Starting Stock Advisor - Scheduler Mode
2025-10-16 20:00:00 | INFO | Schedule times: 08:00, 12:00, 18:00
2025-10-16 20:00:00 | INFO | Scheduled task at 08:00
2025-10-16 20:00:00 | INFO | Scheduled task at 12:00
2025-10-16 20:00:00 | INFO | Scheduled task at 18:00
2025-10-16 20:00:00 | INFO | Scheduler started. Press Ctrl+C to stop.
```

## 生成的报告

PDF报告包含以下内容：

1. **市场综述**：当日市场整体趋势、热点板块、投资者情绪分析
2. **热门股票Top20**：按热度排序的股票列表，包含提及次数、情感分析
3. **个股投资逻辑分析**：Top10热门股票的详细投资逻辑分析
4. **研报核心观点**：当日研报的要点提取和投资建议总结
5. **数据来源统计**：各数据源的采集数量统计

报告路径：`outputs/reports/stock_report_YYYYMMDD.pdf`

## 数据源说明

| 数据源 | 类型 | 说明 |
|--------|------|------|
| Twitter | 社交媒体 | 使用snscrape无API采集，需要关键词搜索 |
| 雪球 | 社交媒体 | 热门帖子采集，可能需要Cookie |
| 东方财富 | 财经新闻 | 实时财经新闻 |
| 同花顺 | 财经新闻 | 今日要闻 |
| 财联社 | 财经新闻 | 电报快讯 |
| 萝卜投研 | 研报 | 公开研报摘要 |
| 慧博投研 | 研报 | 公开研报摘要 |
| 同花顺研报 | 研报 | 研报中心公开内容 |

**注意**：由于无付费账号，研报仅能采集公开摘要部分。

## 常见问题

### Q: Twitter采集失败？
A: 确保已安装snscrape：`pip install snscrape`。如果网络问题，可以在config.yaml中禁用Twitter采集。

### Q: 雪球采集被限制？
A: 可以在.env中配置XUEQIU_COOKIE，或降低采集频率（修改crawler.request_delay）。

### Q: 没有Claude API密钥？
A: 推荐使用**阿里云通义千问**（每天500次免费）、**Google Gemini**（每天1500次免费）或**Ollama本地模型**（完全免费）。参见上方"AI提供商选择"章节。

### Q: Claude API报错？
A: 检查.env中的ANTHROPIC_API_KEY是否正确配置，确认API密钥有效且有足够的额度。或切换到免费的通义千问/Gemini/Ollama。

### Q: 中文字体显示问题？
A: macOS用户使用系统自带STHeiti字体。Linux用户需要安装中文字体（如wqy-zenhei）。

### Q: 数据库文件在哪？
A: SQLite数据库文件位于`data/stock_advisor.db`，可以使用SQLite客户端查看。

## 技术栈

- **数据采集**: akshare, snscrape, requests, BeautifulSoup4, Playwright
- **AI分析**:
  - Claude (Anthropic API)
  - 通义千问 (阿里云DashScope)
  - Google Gemini (Google GenAI SDK)
  - Ollama (本地开源模型)
- **数据存储**: SQLAlchemy, SQLite
- **任务调度**: schedule
- **PDF生成**: reportlab
- **日志管理**: loguru

## 免责声明

本系统仅供学习和研究使用，不构成任何投资建议。

- 数据来源于公开网络，准确性和时效性无法保证
- AI生成的分析内容仅供参考，不代表投资建议
- 投资有风险，入市需谨慎
- 使用本系统产生的任何投资损失，开发者不承担责任

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！

## 联系方式

如有问题或建议，请通过GitHub Issues联系。
