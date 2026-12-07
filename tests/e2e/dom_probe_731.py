#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.31 (FR-B6): 页面 DOM 抽检 —— 确认契约组件真的渲染出内容（不只是标签存在）。

为什么需要：Vue 未注册的自定义标签会静默渲染为空元素，截图/构建都发现不了。
本脚本登录后进入指定页面，直接读 DOM 断言关键类与文本。

用法:
  python tests/e2e/dom_probe_731.py --base-url http://127.0.0.1:8010
"""
import argparse
import json
import os
import sys

DEFAULT_CHROMIUM = os.environ.get('PLAYWRIGHT_CHROMIUM', '')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base-url', default='http://127.0.0.1:8010')
    ap.add_argument('--chromium', default=DEFAULT_CHROMIUM)
    ap.add_argument('--json', default='')
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright

    checks = []
    with sync_playwright() as p:
        launch_kwargs = {}
        if args.chromium:
            launch_kwargs['executable_path'] = args.chromium
        browser = p.chromium.launch(**launch_kwargs)
        page = browser.new_page(viewport={'width': 1280, 'height': 860})
        page.goto(args.base_url, wait_until='domcontentloaded')
        # 登录：本项目的登录页是独立入口（token 只写 localStorage 不足以进入 SPA），
        # 必须走表单；按钮文案是「登 录」(中间带空格)，用 name 选择器更稳。
        try:
            page.wait_for_selector('input[name="username"]', timeout=15000)
            page.fill('input[name="username"]', 'admin')
            page.fill('input[name="password"]', 'admin')
            page.click('button:has-text("登")')
            page.wait_for_selector('.qc-sidebar-link', timeout=20000)
            page.wait_for_timeout(2500)
        except Exception as e:
            print('[warn] 表单登录失败: %s' % e)
        # 进入研究概览：先等侧栏渲染，再点击，再等页面容器出现（懒加载域需要时间）
        try:
            page.wait_for_selector('.qc-sidebar-link[href="#research"]', timeout=15000)
            page.locator('.qc-sidebar-link[href="#research"]').first.click()
        except Exception:
            page.goto(args.base_url.rstrip('/') + '/#research', wait_until='domcontentloaded')
        try:
            page.wait_for_selector('section.qc-page-shell, div.qc-stat', timeout=15000)
        except Exception:
            pass
        page.wait_for_timeout(2000)

        def snap(name, sel, attr='text'):
            loc = page.locator(sel)
            n = loc.count()
            txt = ''
            if n:
                try:
                    txt = (loc.first.inner_text() or '').strip().replace('\n', ' | ')[:160]
                except Exception:
                    txt = ''
            checks.append({'name': name, 'selector': sel, 'count': n, 'text': txt,
                           'ok': n > 0 and (attr != 'text' or bool(txt))})

        snap('page-shell 存在', 'section.qc-page-shell')
        snap('page-shell 标题', 'section.qc-page-shell h1.qc-page-title')
        snap('stat-card 数量(应 >0)', 'div.qc-stat')
        snap('stat-card 数值文本', 'div.qc-stat .qc-stat__value')

        # 切到量化研究（二级导航在 toptab 形态下是 .qc-top-tab，subnav 形态是 .qc-subnav-item）
        tab = page.locator('.qc-top-tab:has-text("量化研究"), .qc-subnav-item:has-text("量化研究")')
        if tab.count():
            tab.first.click()
            page.wait_for_timeout(2000)
            snap('filter-bar（量化研究参数区）', 'div.qc-filter-bar')
            snap('chart-card（IC/分层）', 'section.qc-chart-card')
            # 因子研究页签
            ft = page.locator('button:has-text("因子研究")')
            if ft.count():
                ft.first.click()
                page.wait_for_timeout(1500)
                snap('filter-bar（因子参数区）', 'div.qc-filter-bar')
                snap('chart-card（因子 IC）', 'section.qc-chart-card')

        # 硬伤检测：空的自定义标签（Vue 未注册时会留下空壳）
        empties = page.evaluate("""() => {
          const tags = ['qc-stat-card','qc-page-shell','qc-chart-card','qc-filter-bar','qc-task-progress','qc-data-table'];
          const out = [];
          for (const t of tags) {
            document.querySelectorAll(t).forEach((el) => {
              if (!el.children.length && !(el.textContent || '').trim()) out.push(t);
            });
          }
          return out;
        }""")
        checks.append({'name': '空壳契约标签（应为 0）', 'selector': '(runtime)', 'count': len(empties),
                       'text': ','.join(sorted(set(empties))) or '-', 'ok': len(empties) == 0})

        browser.close()

    if args.json:
        with open(args.json, 'w', encoding='utf-8') as f:
            json.dump(checks, f, ensure_ascii=False, indent=2)

    failed = 0
    for c in checks:
        mark = 'OK ' if c['ok'] else 'FAIL'
        if not c['ok']:
            failed += 1
        print('[%s] %-32s count=%-3d %s' % (mark, c['name'], c['count'], c['text']))
    print('结论: %s（%d 项未通过）' % ('PASS' if failed == 0 else 'FAIL', failed))
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
