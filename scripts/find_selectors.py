#!/usr/bin/env python3
"""
查找同花顺新闻列表的选择器
"""

import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from playwright.sync_api import sync_playwright


def find_tonghuashun_selectors():
    """查找同花顺新闻选择器"""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        desktop_ua = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

        context = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent=desktop_ua,
            locale='zh-CN',
        )

        page = context.new_page()

        print("访问同花顺新闻页面...")
        page.goto("https://news.10jqka.com.cn/", wait_until='domcontentloaded')
        page.wait_for_timeout(3000)

        # 尝试查找包含新闻列表的所有div
        print("\n查找新闻列表容器...")

        # 查找包含多个链接的容器
        all_divs = page.query_selector_all('div')

        candidates = []
        for i, div in enumerate(all_divs[:200]):  # 只检查前200个
            links = div.query_selector_all('a')
            if len(links) >= 5:  # 包含至少5个链接
                # 检查链接的href是否像新闻链接
                news_links = []
                for link in links[:10]:
                    href = link.get_attribute('href')
                    text = link.inner_text().strip()

                    if href and text and len(text) > 10:  # 标题长度>10
                        if any(keyword in text for keyword in ['股', '市', '经济', '公司', '板', '证', '金融']):
                            news_links.append((text[:50], href))

                if len(news_links) >= 3:
                    class_name = div.get_attribute('class') or ''
                    id_name = div.get_attribute('id') or ''

                    candidates.append({
                        'index': i,
                        'class': class_name,
                        'id': id_name,
                        'links_count': len(links),
                        'news_links': news_links[:3]
                    })

        # 显示最有可能的候选
        print(f"\n找到 {len(candidates)} 个可能的新闻列表容器：\n")

        for idx, cand in enumerate(candidates[:5], 1):
            print(f"{idx}. 容器信息:")
            if cand['class']:
                print(f"   Class: {cand['class']}")
            if cand['id']:
                print(f"   ID: {cand['id']}")
            print(f"   包含 {cand['links_count']} 个链接")
            print(f"   示例新闻:")
            for title, url in cand['news_links']:
                print(f"     - {title}")
                print(f"       {url}")
            print()

        # 尝试具体的选择器
        print("\n测试具体选择器...")

        test_selectors = [
            'div.main-list',
            'div.newslist',
            'div.news-list',
            '.main .list',
            '#main .list',
            'div[class*="list"]',
            '.bd ul',
            '.mod-newslist',
        ]

        for selector in test_selectors:
            try:
                elements = page.query_selector_all(selector)
                if elements:
                    # 检查第一个元素的内容
                    first = elements[0]
                    links = first.query_selector_all('a')

                    if len(links) >= 5:
                        print(f"✓ {selector}: {len(elements)} 个元素, {len(links)} 个链接")

                        # 显示前3个链接
                        for i, link in enumerate(links[:3]):
                            text = link.inner_text().strip()
                            href = link.get_attribute('href')
                            if text and len(text) > 10:
                                print(f"    [{i+1}] {text[:60]}")
            except Exception as e:
                pass

        browser.close()


if __name__ == '__main__':
    find_tonghuashun_selectors()
