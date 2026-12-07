#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.31 (FR-B5): 图表色值收口审计。

判定口径：
  ECharts 画在 canvas 上，无法解析 CSS 变量，因此**兜底常量是必要的**；
  违规的是「直接写死颜色、没有走令牌」的用法。

  允许: getCSSVar('--x') || '#abc'    /  _cssVar('--x', '#abc')
  违规: color: '#abc'（既无变量读取，也无兜底语义）

用法:
  python scripts/audit_chart_colors_731.py
  python scripts/audit_chart_colors_731.py --check    # 有违规 exit 1
  python scripts/audit_chart_colors_731.py --json out
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = [
    'frontend/js/charts.js',
    'frontend/js/echarts-theme.js',
    'frontend/js/components/research/logic-factor.js',
    'frontend/js/components/strategies/logic-chart.js',
    'frontend/js/components/shortterm/logic-chart.js',
]
HEX = re.compile(r'#[0-9a-fA-F]{3,8}\b')
# 兜底形式：|| '#abc'  /  ?? '#abc'  /  ('--var', '#abc')  /  || "#abc"
FALLBACK = re.compile(r"(\|\||\?\?|,)\s*['\"]?#[0-9a-fA-F]{3,8}['\"]?")
# 显式豁免：必须带理由（qc-allow-hardcode: <非空说明>），空理由不算
EXEMPT = re.compile(r'qc-allow-hardcode:\s*\S+')


def audit_file(path: Path):
    if not path.exists():
        return None
    text = path.read_text(encoding='utf-8', errors='ignore')
    lines = text.splitlines()
    total = 0
    fallback = 0
    violations = []
    for i, line in enumerate(lines, 1):
        hexes = HEX.findall(line)
        if not hexes:
            continue
        stripped = line.strip()
        # 纯注释行不计（说明性文字）
        if stripped.startswith('//') or stripped.startswith('*'):
            continue
        total += len(hexes)
        # 显式豁免（带理由）：如「品牌色底上的白字」由对比度门禁覆盖
        if EXEMPT.search(line):
            fallback += len(hexes)
            continue
        fb = len(FALLBACK.findall(line))
        fallback += fb
        # 同一行内未被兜底覆盖的 hex 视为违规
        if len(hexes) > fb:
            violations.append({'line': i, 'text': stripped[:140],
                               'hex_count': len(hexes), 'fallback': fb})
    return {'file': str(path.relative_to(ROOT)).replace('\\', '/'),
            'hex_total': total, 'fallback': fallback,
            'hardcoded': total - fallback, 'violations': violations}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--json', default='')
    args = ap.parse_args()

    reports = [r for r in (audit_file(ROOT / t) for t in TARGETS) if r]
    total_hard = sum(r['hardcoded'] for r in reports)
    total_hex = sum(r['hex_total'] for r in reports)
    report = {'files': reports, 'hex_total': total_hex,
              'hardcoded': total_hard, 'passed': total_hard == 0}

    if args.json:
        out = Path(args.json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    print('图表色值收口（非兜底硬编码应为 0）')
    for r in reports:
        print('  %-52s hex=%2d 兜底=%2d 违规=%d'
              % (r['file'], r['hex_total'], r['fallback'], r['hardcoded']))
        for v in r['violations'][:5]:
            print('      L%-4d %s' % (v['line'], v['text']))
    print('合计: hex=%d，非兜底硬编码=%d' % (total_hex, total_hard))
    print('结论: %s' % ('PASS' if report['passed'] else 'FAIL'))

    if args.check and not report['passed']:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
