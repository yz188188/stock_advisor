#!/usr/bin/env python3
"""
调试脚本：测试采集器并保存页面截图
"""

import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from playwright.sync_api import sync_playwright


def debug_tonghuashun():
    """调试同花顺网站"""
    print("=" * 60)
    print("调试同花顺网站")
    print("=" * 60)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # 非无头模式，可以看到浏览器

        desktop_ua = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

        context = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent=desktop_ua,
            locale='zh-CN',
        )

        page = context.new_page()

        # 访问同花顺首页
        print("\n访问同花顺首页...")
        page.goto("https://www.10jqka.com.cn/", wait_until='domcontentloaded')
        page.wait_for_timeout(3000)

        # 保存截图
        page.screenshot(path='logs/debug_tonghuashun_home.png', full_page=True)
        print("截图已保存: logs/debug_tonghuashun_home.png")

        # 查找新闻相关的链接
        print("\n查找新闻链接...")

        # 尝试找到新闻频道
        news_link = page.query_selector('a[href*="news"]')
        if news_link:
            href = news_link.get_attribute('href')
            print(f"找到新闻链接: {href}")

            # 访问新闻页面
            if href.startswith('http'):
                news_url = href
            else:
                news_url = f"https://news.10jqka.com.cn{href if href.startswith('/') else '/' + href}"

            print(f"\n访问新闻页面: {news_url}")
            page.goto(news_url, wait_until='domcontentloaded')
            page.wait_for_timeout(3000)

            page.screenshot(path='logs/debug_tonghuashun_news.png', full_page=True)
            print("截图已保存: logs/debug_tonghuashun_news.png")

        # 直接尝试访问要闻频道
        print("\n尝试访问要闻频道...")
        try:
            page.goto("https://news.10jqka.com.cn/", wait_until='domcontentloaded')
            page.wait_for_timeout(3000)

            # 获取页面HTML
            html = page.content()

            # 查找新闻列表的可能选择器
            print("\n查找新闻列表元素...")

            selectors_to_try = [
                '.newsList',
                '.news-list',
                '.list',
                'ul.list',
                '.article-list',
                '.news_list',
                '#newsList',
            ]

            for selector in selectors_to_try:
                elements = page.query_selector_all(selector)
                if elements:
                    print(f"✓ 找到选择器: {selector} ({len(elements)} 个元素)")

                    # 检查第一个元素的子元素
                    if elements:
                        first = elements[0]
                        items = first.query_selector_all('li')
                        if items:
                            print(f"  └─ 包含 {len(items)} 个 <li> 元素")

                            # 显示前3个新闻
                            for i, item in enumerate(items[:3]):
                                text = item.inner_text()[:100]
                                print(f"  [{i+1}] {text}...")
                else:
                    print(f"✗ 未找到: {selector}")

            page.screenshot(path='logs/debug_tonghuashun_news_final.png', full_page=True)
            print("\n最终截图已保存: logs/debug_tonghuashun_news_final.png")

        except Exception as e:
            print(f"错误: {e}")

        browser.close()


def debug_eastmoney():
    """调试东方财富网站"""
    print("\n" + "=" * 60)
    print("调试东方财富网站")
    print("=" * 60)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)

        desktop_ua = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

        context = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent=desktop_ua,
            locale='zh-CN',
        )

        page = context.new_page()

        # 访问东方财富首页
        print("\n访问东方财富财经频道...")
        page.goto("https://finance.eastmoney.com/", wait_until='domcontentloaded')
        page.wait_for_timeout(3000)

        # 关闭可能的弹窗
        try:
            close_btn = page.query_selector('.close, .pop-close, [class*="close"]')
            if close_btn:
                close_btn.click()
                page.wait_for_timeout(1000)
                print("已关闭弹窗")
        except:
            pass

        page.screenshot(path='logs/debug_eastmoney_finance.png', full_page=True)
        print("截图已保存: logs/debug_eastmoney_finance.png")

        # 查找新闻列表
        print("\n查找新闻列表元素...")

        selectors_to_try = [
            '.newsList',
            '.news-list',
            '.newslist',
            'ul.news',
            '.list',
            '#newslist',
            '.news_list',
        ]

        for selector in selectors_to_try:
            elements = page.query_selector_all(selector)
            if elements:
                print(f"✓ 找到选择器: {selector} ({len(elements)} 个元素)")

                # 检查子元素
                if elements:
                    first = elements[0]
                    items = first.query_selector_all('li')
                    if items:
                        print(f"  └─ 包含 {len(items)} 个 <li> 元素")

                        # 显示前3个新闻
                        for i, item in enumerate(items[:3]):
                            link = item.query_selector('a')
                            if link:
                                title = link.inner_text()[:80]
                                href = link.get_attribute('href')
                                print(f"  [{i+1}] {title}")
                                print(f"       URL: {href}")
            else:
                print(f"✗ 未找到: {selector}")

        # 尝试访问快讯页面
        print("\n尝试访问快讯页面...")
        try:
            page.goto("https://kuaixun.eastmoney.com/", wait_until='domcontentloaded')
            page.wait_for_timeout(3000)

            page.screenshot(path='logs/debug_eastmoney_kuaixun.png', full_page=True)
            print("截图已保存: logs/debug_eastmoney_kuaixun.png")

        except Exception as e:
            print(f"错误: {e}")

        browser.close()


if __name__ == '__main__':
    print("开始调试采集器...")
    print("这将打开浏览器窗口，请观察页面加载情况\n")

    # 调试同花顺
    debug_tonghuashun()

    # 调试东方财富
    debug_eastmoney()

    print("\n调试完成！")
    print("请查看 logs/ 目录下的截图文件")
