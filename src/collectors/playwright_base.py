"""
Playwright基础采集器
使用真实浏览器绕过反爬机制
"""

import time
import random
from typing import Optional, Dict, Any, List
from abc import abstractmethod

from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page, Playwright
from bs4 import BeautifulSoup

from .base import BaseCollector
from ..utils.logger import get_logger

logger = get_logger()


class PlaywrightCollector(BaseCollector):
    """基于Playwright的采集器基类"""

    def __init__(self, headless: bool = True, browser_type: str = 'chromium'):
        """
        初始化Playwright采集器

        Args:
            headless: 是否无头模式（不显示浏览器窗口）
            browser_type: 浏览器类型 ('chromium', 'firefox', 'webkit')
        """
        super().__init__()
        self.headless = headless
        self.browser_type = browser_type
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

    def _init_browser(self):
        """初始化浏览器"""
        if self.playwright is None:
            self.playwright = sync_playwright().start()

            # 选择浏览器类型
            if self.browser_type == 'chromium':
                browser_launcher = self.playwright.chromium
            elif self.browser_type == 'firefox':
                browser_launcher = self.playwright.firefox
            elif self.browser_type == 'webkit':
                browser_launcher = self.playwright.webkit
            else:
                raise ValueError(f"Unsupported browser type: {self.browser_type}")

            # 启动浏览器
            self.browser = browser_launcher.launch(
                headless=self.headless,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                ]
            )

            # 创建浏览器上下文（类似于隐身模式的独立会话）
            # 使用真实的桌面浏览器User-Agent，而不是随机的（避免被识别为移动端）
            desktop_ua = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

            self.context = self.browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent=desktop_ua,
                locale='zh-CN',
                timezone_id='Asia/Shanghai',
                extra_http_headers={
                    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                }
            )

            # 隐藏WebDriver特征
            self.context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """)

            # 创建页面
            self.page = self.context.new_page()

            # 设置默认超时
            timeout = self.crawler_config.get('timeout', 30) * 1000
            self.page.set_default_timeout(timeout)

            logger.debug(f"Playwright browser initialized: {self.browser_type}")

    def _goto(self, url: str, wait_until: str = 'domcontentloaded', **kwargs) -> Page:
        """
        访问URL

        Args:
            url: 目标URL
            wait_until: 等待条件 ('load', 'domcontentloaded', 'networkidle', 'commit')
                       默认使用'domcontentloaded'以提高速度
            **kwargs: 额外参数

        Returns:
            Page对象
        """
        if self.page is None:
            self._init_browser()

        try:
            logger.debug(f"Navigating to {url}")
            self.page.goto(url, wait_until=wait_until, **kwargs)
            self._delay()
            return self.page

        except Exception as e:
            logger.error(f"Failed to navigate to {url}: {e}")
            raise

    def _get_page_content(self) -> str:
        """获取页面HTML内容"""
        if self.page is None:
            raise RuntimeError("Browser not initialized")
        return self.page.content()

    def _parse_page_html(self) -> BeautifulSoup:
        """解析当前页面HTML"""
        html = self._get_page_content()
        return self._parse_html(html)

    def _wait_for_selector(self, selector: str, timeout: int = None, state: str = 'visible'):
        """
        等待元素出现

        Args:
            selector: CSS选择器
            timeout: 超时时间（毫秒）
            state: 等待状态 ('attached', 'detached', 'visible', 'hidden')
        """
        if self.page is None:
            raise RuntimeError("Browser not initialized")

        if timeout is None:
            timeout = self.crawler_config.get('timeout', 30) * 1000

        self.page.wait_for_selector(selector, timeout=timeout, state=state)

    def _click(self, selector: str, **kwargs):
        """点击元素"""
        if self.page is None:
            raise RuntimeError("Browser not initialized")
        self.page.click(selector, **kwargs)
        self._delay()

    def _fill(self, selector: str, value: str, **kwargs):
        """填写表单"""
        if self.page is None:
            raise RuntimeError("Browser not initialized")
        self.page.fill(selector, value, **kwargs)

    def _screenshot(self, path: str, **kwargs):
        """截图"""
        if self.page is None:
            raise RuntimeError("Browser not initialized")
        self.page.screenshot(path=path, **kwargs)
        logger.debug(f"Screenshot saved to {path}")

    def _evaluate(self, expression: str, **kwargs):
        """执行JavaScript"""
        if self.page is None:
            raise RuntimeError("Browser not initialized")
        return self.page.evaluate(expression, **kwargs)

    def _scroll_to_bottom(self, max_scrolls: int = 10, scroll_delay: float = 1.0):
        """
        滚动到页面底部（用于加载动态内容）

        Args:
            max_scrolls: 最大滚动次数
            scroll_delay: 每次滚动后的延迟（秒）
        """
        if self.page is None:
            raise RuntimeError("Browser not initialized")

        for i in range(max_scrolls):
            # 获取当前滚动高度
            prev_height = self._evaluate("document.body.scrollHeight")

            # 滚动到底部
            self._evaluate("window.scrollTo(0, document.body.scrollHeight)")

            # 等待新内容加载
            time.sleep(scroll_delay)

            # 检查是否还有新内容
            new_height = self._evaluate("document.body.scrollHeight")
            if new_height == prev_height:
                break

        logger.debug(f"Scrolled {i + 1} times")

    def _extract_json_from_script(self, script_selector: str, json_key: str = None) -> Dict:
        """
        从<script>标签中提取JSON数据

        Args:
            script_selector: script标签的选择器
            json_key: JSON对象的键名（如果脚本包含多个变量）

        Returns:
            解析后的JSON对象
        """
        import json
        import re

        if self.page is None:
            raise RuntimeError("Browser not initialized")

        script_content = self.page.inner_text(script_selector)

        if json_key:
            # 提取特定变量的值
            pattern = rf'{json_key}\s*=\s*(\{{.*?\}}|\[.*?\])'
            match = re.search(pattern, script_content, re.DOTALL)
            if match:
                json_str = match.group(1)
            else:
                raise ValueError(f"Could not find JSON key: {json_key}")
        else:
            # 假设整个脚本就是JSON
            json_str = script_content

        return json.loads(json_str)

    def close(self):
        """关闭浏览器"""
        try:
            if self.page:
                self.page.close()
            if self.context:
                self.context.close()
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()

            logger.debug("Playwright browser closed")

        except Exception as e:
            logger.warning(f"Error closing browser: {e}")

        finally:
            self.page = None
            self.context = None
            self.browser = None
            self.playwright = None

    def __enter__(self):
        self._init_browser()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    @abstractmethod
    def collect(self, **kwargs) -> List[Dict[str, Any]]:
        """
        采集数据（子类必须实现）

        Returns:
            采集到的数据列表
        """
        pass
