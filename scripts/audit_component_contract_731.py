#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.31 (FR-B2): 组件契约落地度审计。

统计 7 个契约组件在**业务页面源码**中被真实以标签形式使用的文件数。

判定口径（v7.31.1 修订）：
  - 只认「标签使用」：`<qc-stat-card`，不认 CSS 类名、不认组件自身定义里的 name 字段。
  - 排除组件定义目录与注册表：`src/components/common/`（SFC 实现）、`src/main.js`（注册表）。
  - 通过线（PRD FR-B2）：每组件 >= 3 个业务文件。

用法:
  python scripts/audit_component_contract_731.py               # 人类可读
  python scripts/audit_component_contract_731.py --json out    # 机器可读
  python scripts/audit_component_contract_731.py --check       # 门禁（不达标 exit 1）
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = [
    'qc-page-shell', 'qc-stat-card', 'qc-data-table', 'qc-chart-card',
    'qc-filter-bar', 'qc-task-progress', 'qc-dialog-shell',
]
# 目录/文件级排除：组件实现与注册表，不算「业务接入」
EXCLUDE_PARTS = {'dist', 'lib', 'node_modules', '.venv', 'static', 'common'}
EXCLUDE_FILES = {'src/main.js', 'src/globals.js', 'src/el-registry.js'}
SUFFIXES = ('.js', '.vue', '.html')


def iter_sources():
    for base, patterns in (('frontend/js', ('*.js',)),
                           ('frontend/src', ('*.js', '*.vue'))):
        d = ROOT / base
        if not d.exists():
            continue
        for pat in patterns:
            for p in d.rglob(pat):
                if any(part in EXCLUDE_PARTS for part in p.parts):
                    continue
                if str(p.relative_to(ROOT / 'frontend')).replace('\\', '/') in EXCLUDE_FILES:
                    continue
                yield p
    # 根模板（in-DOM 结构）单独纳入，避免整棵 frontend 重复遍历导致重复计数
    for name in ('frontend/index.html',):
        p = ROOT / name
        if p.exists():
            yield p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--json', default='')
    args = ap.parse_args()

    hits = {c: set() for c in CONTRACTS}
    manual_stat_card = 0
    for p in iter_sources():
        text = p.read_text(encoding='utf-8', errors='ignore')
        rel = str(p.relative_to(ROOT)).replace('\\', '/')
        for c in CONTRACTS:
            # 标签使用: <qc-x  /  <qc-x>  （允许属性同行与换行）
            if re.search(r'<' + re.escape(c) + r'(?=[\s>/])', text):
                hits[c].add(rel)
        manual_stat_card += len(re.findall(r'class="[^"]*\bstat-card\b', text))

    passed_contracts = sum(1 for c in CONTRACTS if len(hits[c]) >= 3)
    report = {
        'contracts': {
            c: {'files': len(hits[c]), 'paths': sorted(hits[c])}
            for c in CONTRACTS
        },
        'contracts_passed': passed_contracts,
        'contracts_required': 6,
        'manual_stat_card': manual_stat_card,
        'manual_stat_card_target': 10,
        'passed': passed_contracts >= 6 and manual_stat_card <= 10,
    }

    if args.json:
        out = Path(args.json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    print('组件契约落地度（每组件 >=3 个业务文件以标签形式使用）')
    for c in CONTRACTS:
        n = len(hits[c])
        print('  %-18s %2d  %s' % (c, n, 'OK' if n >= 3 else 'MISSING'))
    print('通过契约: %d/%d（要求 >=6）' % (passed_contracts, 6))
    print('手写 stat-card 模板: %d（目标 <=10）' % manual_stat_card)
    print('结论: %s' % ('PASS' if report['passed'] else 'FAIL'))

    if args.check and not report['passed']:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
