#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.29 (FR-729-DS): 空间效率 DOM 审计

在真实浏览器里测量「卡片文字覆盖率 / 无效空白卡占比 / 拉伸率 / 首屏信息块数」，
为设计系统 2.0 的密度规范提供可复现证据（PRD §3.7）。

口径:
- 文字覆盖率 = 卡片内所有文本节点矩形面积之和 ÷ 卡片面积（DOM 实测，非估算）
- 无效空白卡 = 文字覆盖率 < 15% 的卡片
- 拉伸率     = 卡片实际宽度 ÷ 内容自然宽度（临时改 width:max-content 测得）
- 首屏信息块 = 视口内可见的卡片 / 状态页签 / 策略 chip / 池卡数量

用法:
  python tests/e2e/ui_layout_audit.py --base-url http://127.0.0.1:8000/ \
      --out reports/ui-audit/space-baseline.json
  python tests/e2e/ui_layout_audit.py --pages calendar,research
"""
import argparse
import json
import os
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(BASE_DIR))
sys.path.insert(0, BASE_DIR)

import visual_regression as vr  # noqa: E402

PAGES = [
    ('calendar', 'calendar', '日历视图 - '),
    ('calendar-pool', 'calendar', '日历视图 - '),
    ('strategies', 'overview', '概览 - '),
    ('research', 'research-overview', '研究总览 - '),
    ('ai', 'overview', '概览 - '),
    ('ops', 'status', '系统状态 - '),
    ('system', 'config', '系统配置 - '),
]

MEASURE_JS = r"""
() => {
  const vis = (el) => {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 2 && r.height > 2 && s.display !== 'none' &&
           s.visibility !== 'hidden' && s.opacity !== '0';
  };
  const sel = '.card, .stat-card, .qc-stat, .cal-pool-card, .qc-card, .today-hero';
  let cards = [...document.querySelectorAll(sel)].filter(vis);
  // 只保留最内层卡片: 外层容器若包含其它命中卡片, 其面积由内层代表, 避免重复计入
  cards = cards.filter((c) => !cards.some((o) => o !== c && c.contains(o)));

  const textAreaOf = (el) => {
    let area = 0;
    let top = Infinity, bottom = -Infinity;
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = walker.nextNode())) {
      if (!n.nodeValue || !n.nodeValue.trim()) continue;
      const range = document.createRange();
      range.selectNodeContents(n);
      for (const tr of range.getClientRects()) {
        if (tr.width > 1 && tr.height > 1) {
          area += tr.width * tr.height;
          top = Math.min(top, tr.top);
          bottom = Math.max(bottom, tr.bottom);
        }
      }
    }
    return { area, band: bottom > top ? (bottom - top) : 0 };
  };

  const naturalWidthOf = (el) => {
    const prev = {
      position: el.style.position, width: el.style.width,
      maxWidth: el.style.maxWidth, display: el.style.display,
    };
    el.style.position = 'absolute';
    el.style.width = 'max-content';
    el.style.maxWidth = 'none';
    el.style.display = 'block';
    const w = el.getBoundingClientRect().width;
    el.style.position = prev.position;
    el.style.width = prev.width;
    el.style.maxWidth = prev.maxWidth;
    el.style.display = prev.display;
    return w;
  };

  const vh = window.innerHeight;
  const measured = cards.map((el) => {
    const r = el.getBoundingClientRect();
    const area = r.width * r.height;
    const text = textAreaOf(el);
    const textArea = text.area;
    const natural = naturalWidthOf(el);
    return {
      cls: (el.className || '').toString().slice(0, 80),
      w: Math.round(r.width),
      h: Math.round(r.height),
      chars: (el.innerText || '').replace(/\s+/g, '').length,
      coverage: area > 0 ? Math.min(1, textArea / area) : 0,
      bandFill: r.height > 0 ? Math.min(1, text.band / r.height) : 0,
      naturalW: Math.round(natural),
      stretch: natural > 4 ? r.width / natural : 0,
      firstScreen: r.top < vh && r.bottom > 0,
    };
  });

  const infoSel = '.card, .stat-card, .cal-pool-card, .status-tab, .cal-strategy-chip, .qc-top-tab';
  const blocks = [...document.querySelectorAll(infoSel)].filter((el) => {
    if (!vis(el)) return false;
    const r = el.getBoundingClientRect();
    return r.top < vh && r.bottom > 0;
  }).filter((el) => {
    const all = [...document.querySelectorAll(infoSel)];
    return !all.some((o) => o !== el && o.contains(el));
  });

  return { cards: measured, infoBlocks: blocks.length };
}
"""


def _summarize(measured):
    cards = measured['cards']
    n = len(cards)
    cov = [c['coverage'] for c in cards]
    band = [c.get('bandFill', 0) for c in cards]
    blank = [c for c in cards if c.get('bandFill', 0) < 0.15]
    stretch = [c['stretch'] for c in cards if c['stretch'] > 0]
    return {
        'cards': n,
        'avgCoverage': round(sum(cov) / n, 4) if n else 0,
        'avgBandFill': round(sum(band) / n, 4) if n else 0,
        'blankCards': len(blank),
        'blankRatio': round(len(blank) / n, 4) if n else 0,
        'avgStretch': round(sum(stretch) / len(stretch), 3) if stretch else 0,
        'maxStretch': round(max(stretch), 3) if stretch else 0,
        'infoBlocks': measured['infoBlocks'],
        'detail': cards[:40],
    }


def crawl(base_url, out_path, label):
    """全站爬取: 枚举所有可见一级菜单与二级页签, 逐页测量空间效率。"""
    vr.BASE_URL = base_url
    from playwright.sync_api import sync_playwright

    result = {'label': label, 'baseUrl': base_url, 'mode': 'crawl',
              'generated': time.strftime('%Y-%m-%d %H:%M:%S'), 'pages': {}}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        vr._goto_login(page)
        vr._ensure_login(page)
        keys = page.eval_on_selector_all(
            '.qc-sidebar-link[href]',
            'els => [...new Set(els.map(e => (e.getAttribute("href") || "").replace(/^#/, "")).filter(Boolean))]')
        labels = dict(zip(
            keys,
            page.eval_on_selector_all(
                '.qc-sidebar-link[href]', 'els => els.map(e => (e.innerText || "").trim())')))
        print('一级菜单: %s' % [(k, labels.get(k)) for k in keys])
        for nav_key in keys:
            label_text = labels.get(nav_key) or nav_key
            try:
                vr._click_nav(page, nav_key)
                time.sleep(1.0)
                nav = vr._read_state(page).get('nav')
                tabs = page.eval_on_selector_all(
                    '.qc-top-tab[data-tab-key]',
                    'els => els.map(e => [e.getAttribute("data-tab-key"), (e.innerText || "").trim()])')
                if not tabs:
                    _measure_into(result, page, str(nav), label_text)
                    continue
                for tab_key, tab_label in tabs:
                    try:
                        page.evaluate(
                            """(k) => {
                                const el = document.querySelector('.qc-top-tab[data-tab-key="' + k + '"]');
                                if (el) el.click();
                            }""", tab_key)
                        time.sleep(0.9)
                        _measure_into(result, page, '%s.%s' % (nav, tab_key),
                                      '%s / %s' % (label_text, tab_label))
                    except Exception as exc:  # noqa: BLE001
                        result['pages']['%s.%s' % (nav, tab_key)] = {'error': str(exc)[:160]}
                        print('[SKIP] %s.%s %s' % (nav, tab_key, str(exc)[:80]))
            except Exception as exc:  # noqa: BLE001
                result['pages'][str(label_text)] = {'error': str(exc)[:160]}
                print('[SKIP] %s %s' % (label_text, str(exc)[:80]))
        browser.close()

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print('已写入 %s' % out_path)
    return result


def _wait_loaded(page, timeout=3500):
    try:
        page.wait_for_function(
            "() => document.querySelectorAll('.qc-state-panel.qc-state-loading').length === 0",
            timeout=timeout)
    except Exception:  # noqa: BLE001
        pass
    time.sleep(0.2)


def _measure_into(result, page, key, title):
    _wait_loaded(page)
    measured = page.evaluate(MEASURE_JS)
    rec = _summarize(measured)
    rec['title'] = title
    result['pages'][key] = rec
    print('[OK] %-28s cards=%2d cov=%5.1f%% band=%3.0f%% blank=%d stretch=%.2f blocks=%d' % (
        key, rec['cards'], rec['avgCoverage'] * 100, rec['avgBandFill'] * 100,
        rec['blankCards'], rec['avgStretch'], rec['infoBlocks']))


def run(base_url, pages, out_path, label):
    vr.BASE_URL = base_url
    from playwright.sync_api import sync_playwright

    result = {'label': label, 'baseUrl': base_url, 'generated': time.strftime('%Y-%m-%d %H:%M:%S'), 'pages': {}}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        vr._goto_login(page)
        for key, tab, title in pages:
            try:
                vr._open_page(page, key.replace('calendar-pool', 'calendar'), tab)
                if key == 'calendar-pool':
                    page.click('text=股票池')
                time.sleep(1.0)
                _wait_loaded(page)
                measured = page.evaluate(MEASURE_JS)
                result['pages'][key] = _summarize(measured)
                print('[OK] %-10s cards=%d cov=%.1f%% blank=%d stretch=%.2f blocks=%d' % (
                    key, result['pages'][key]['cards'],
                    result['pages'][key]['avgCoverage'] * 100,
                    result['pages'][key]['blankCards'],
                    result['pages'][key]['avgStretch'],
                    result['pages'][key]['infoBlocks']))
            except Exception as exc:  # noqa: BLE001
                result['pages'][key] = {'error': str(exc)[:200]}
                print('[SKIP] %-10s %s' % (key, str(exc)[:120]))
        browser.close()

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print('已写入 %s' % out_path)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base-url', default='http://127.0.0.1:8001/')
    ap.add_argument('--pages', default='')
    ap.add_argument('--out', default=os.path.join(ROOT, 'reports', 'ui-audit', 'space-latest.json'))
    ap.add_argument('--label', default='latest')
    ap.add_argument('--crawl', action='store_true', help='枚举全部一级菜单与二级页签')
    args = ap.parse_args()

    if args.crawl:
        crawl(args.base_url, args.out, args.label)
        return

    wanted = {x.strip() for x in args.pages.split(',') if x.strip()}
    pages = [p for p in PAGES if not wanted or p[0] in wanted]
    run(args.base_url, pages, args.out, args.label)


if __name__ == '__main__':
    main()
