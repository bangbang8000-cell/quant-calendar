#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.31.4: 指标卡「同行等高」闸门 —— 防止某一格多一行内容把同排卡片撑高。

背景（2026-12-08 用户报障）:
  「策略概览 → 概览」四个 KPI 卡里, 第 4 个「当前在池股票」用默认插槽塞了一个
  趋势徽标(↑48), 于是比同排其余三张高出一行; 因为 `.dashboard-grid` 是
  `align-items: start`, 格子高度不一致肉眼可见。
  这不是孤例 —— 只要有人往 StatCard 插槽里追加内容, 同一类问题就会复发。

本闸门做两件事:
  1) 结构断言: 同一行(相同 top)的指标卡高度差 <= TOLERANCE_PX;
  2) 内容断言: 每张卡的数值/标签完整可见(不被 ellipsis 截断成空、不溢出卡片边界)。

用法:
  python tests/e2e/stat_row_gate.py --base-url http://127.0.0.1:8010
  python tests/e2e/stat_row_gate.py --json tests/e2e/reports/stat_row.json
"""
import argparse
import json
import os
import sys

TOLERANCE_PX = 1.0
# 指标卡容器: 现状里这几类都装 StatCard, 且历史上都用 align-items: start。
# .flex-wrap 只收「子元素全是 .qc-stat」的那种行, 避免误扫普通 flex 布局。
GRID_SELECTORS = ['.dashboard-grid', '.qc-stat-row', '.stats-grid', '.qc-kpi-grid', '.flex-wrap']

# 某些页面的指标卡不在默认子页签里(日历默认是「日历视图」, 指标卡在「股票池」)
PRE_ACTIONS = {'calendar': 'text=股票池'}

PROBE_JS = r"""
(gridSelectors) => {
  const out = [];
  for (const sel of gridSelectors) {
    for (const grid of document.querySelectorAll(sel)) {
      const rect = grid.getBoundingClientRect();
      if (rect.width < 2 || rect.height < 2) continue;
      const kids = Array.from(grid.children).filter(el => {
        const r = el.getBoundingClientRect();
        const st = getComputedStyle(el);
        return r.width > 2 && r.height > 2 && st.display !== 'none';
      });
      if (kids.length < 2) continue;
      // 只认「整行都是指标卡」的容器: 混合内容栅格(.flex-wrap 里混着按钮/输入框等)
      // 本来就不该等高, 扫进来只会制造噪音。
      if (!kids.every(k => k.classList.contains('qc-stat'))) continue;
      const cards = kids.map(el => {
        const r = el.getBoundingClientRect();
        const value = el.querySelector('.qc-stat__value, .stat-value');
        const label = el.querySelector('.qc-stat__label, .stat-label');
        const trunc = (node) => {
          if (!node) return false;
          return node.scrollWidth > node.clientWidth + 1;
        };
        return {
          top: Math.round(r.top + window.scrollY),
          left: Math.round(r.left),
          w: Math.round(r.width),
          h: Math.round(r.height),
          value: value ? (value.textContent || '').trim() : '',
          label: label ? (label.textContent || '').trim() : '',
          labelTruncated: trunc(label),
          // 内容溢出卡片: 子元素底边超出卡片底边(圆整误差 1px)
          overflowY: Math.round(r.bottom - el.getBoundingClientRect().bottom) ,
          innerOverflow: (() => {
            const kids2 = Array.from(el.querySelectorAll('*'));
            let maxBottom = 0;
            for (const k of kids2) {
              const kr = k.getBoundingClientRect();
              if (kr.height > 0) maxBottom = Math.max(maxBottom, kr.bottom);
            }
            return Math.round(maxBottom - r.bottom);
          })(),
        };
      });
      out.push({ selector: sel, gridTop: Math.round(rect.top + window.scrollY), cards });
    }
  }
  return out;
}
"""


def _rows(cards):
    """按 top 分行（容差 2px，兼容小数像素）。"""
    rows = {}
    for c in cards:
        key = None
        for k in rows:
            if abs(k - c['top']) <= 2:
                key = k
                break
        rows.setdefault(key if key is not None else c['top'], []).append(c)
    return [rows[k] for k in sorted(rows)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base-url', default='http://127.0.0.1:8010')
    ap.add_argument('--chromium', default=os.environ.get('PLAYWRIGHT_CHROMIUM', ''))
    ap.add_argument('--json', default='')
    ap.add_argument('--pages', default='strategies,calendar,research,shortterm,ai')
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright

    pages = [p.strip() for p in args.pages.split(',') if p.strip()]
    problems = []
    report = {}

    with sync_playwright() as p:
        launch = {}
        if args.chromium:
            launch['executable_path'] = args.chromium
        browser = p.chromium.launch(**launch)
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        page.goto(args.base_url, wait_until='domcontentloaded')
        try:
            page.wait_for_selector('input[name="username"]', timeout=15000)
            page.fill('input[name="username"]', 'admin')
            page.fill('input[name="password"]', 'admin')
            page.click('button:has-text("登")')
            page.wait_for_selector('.qc-sidebar-link', timeout=20000)
            page.wait_for_timeout(2000)
        except Exception as e:
            print('[warn] 登录失败: %s' % e)

        for name in pages:
            try:
                page.goto(args.base_url.rstrip('/') + '/#' + name, wait_until='domcontentloaded')
                page.wait_for_timeout(2200)
                page.wait_for_function(
                    "() => document.querySelectorAll('.qc-state-panel.qc-state-loading').length === 0",
                    timeout=15000)
            except Exception:
                pass
            page.wait_for_timeout(600)
            if name in PRE_ACTIONS:
                try:
                    page.click(PRE_ACTIONS[name], timeout=6000)
                    page.wait_for_timeout(2200)
                except Exception:
                    print('[warn] %s 前置点击失败: %s' % (name, PRE_ACTIONS[name]))
            grids = page.evaluate(PROBE_JS, GRID_SELECTORS)
            report[name] = grids
            for g in grids:
                for row in _rows(g['cards']):
                    if len(row) < 2:
                        continue
                    hs = [c['h'] for c in row]
                    if max(hs) - min(hs) > TOLERANCE_PX:
                        problems.append({
                            'page': name, 'selector': g['selector'], 'kind': 'height-mismatch',
                            'heights': hs,
                            'cards': [{'label': c['label'], 'value': c['value'], 'h': c['h']} for c in row],
                        })
                    for c in row:
                        if c['labelTruncated']:
                            problems.append({'page': name, 'selector': g['selector'],
                                             'kind': 'label-truncated', 'label': c['label']})
                        if c['innerOverflow'] > 1:
                            problems.append({'page': name, 'selector': g['selector'],
                                             'kind': 'content-overflow', 'label': c['label'],
                                             'overflow': c['innerOverflow']})
        browser.close()

    if args.json:
        os.makedirs(os.path.dirname(args.json), exist_ok=True) if os.path.dirname(args.json) else None
        with open(args.json, 'w', encoding='utf-8') as f:
            json.dump({'report': report, 'problems': problems}, f, ensure_ascii=False, indent=2)

    print('== 指标卡同行等高闸门 ==')
    total_rows = 0
    for name, grids in report.items():
        for g in grids:
            for row in _rows(g['cards']):
                if len(row) < 2:
                    continue
                total_rows += 1
                hs = [c['h'] for c in row]
                flag = 'OK  ' if max(hs) - min(hs) <= TOLERANCE_PX else 'FAIL'
                print('%s %-10s %-16s h=%s  %s' % (
                    flag, name, g['selector'], hs,
                    ' | '.join('%s=%s' % (c['label'] or c['value'], c['h']) for c in row)))
    print('\n共检查 %d 行, 问题 %d 条' % (total_rows, len(problems)))
    for p in problems:
        print('  - [%s] %s %s %s' % (p['page'], p['kind'], p.get('selector', ''), p.get('label', '')))
    if total_rows == 0:
        # 一行都没扫到 = 页面没起来/选择器全失效, 属于「闸门自己瞎了」, 不能算通过
        print('  - 未扫到任何指标卡行：检查登录/路由/选择器，闸门不得静默通过')
        return 1
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main())
