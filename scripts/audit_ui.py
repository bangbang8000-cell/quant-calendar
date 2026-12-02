#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.29 (FR-729-DS): UI 系统静态审计

为设计系统 2.0 的 M0 基线提供「一条命令可复现」的数字：
令牌家族、!important、模板类名、版本前缀类、裸 px、硬编码 hex、契约组件使用量。

用法:
  python scripts/audit_ui.py                 # 打印摘要
  python scripts/audit_ui.py --json out.json # 输出完整 JSON
  python scripts/audit_ui.py --check         # 对照 scripts/ci/ui-budget.json, 超预算 exit 1
"""
import argparse
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND = os.path.join(ROOT, 'frontend')
CSS_DIR = os.path.join(FRONTEND, 'css')
BUDGET = os.path.join(ROOT, 'scripts', 'ci', 'ui-budget.json')

SKIP_DIRS = {'node_modules', 'dist', 'lib', '.git', '__pycache__'}
CSS_EXTS = ('.css',)
CODE_EXTS = ('.js', '.vue', '.html')

TOKEN_DEF_RE = re.compile(r'(--[a-zA-Z0-9-]+)\s*:')
CLASS_ATTR_RE = re.compile(r'(?<!:)\bclass\s*=\s*"([^"]*)"|(?<!:)\bclass\s*=\s*\'([^\']*)\'')
VERSION_CLASS_RE = re.compile(r'^qc\d{3}-')
BARE_PX_RE = re.compile(r'(?:padding|margin|gap|row-gap|column-gap)(?:-[a-z]+)?\s*:\s*[^;{}]*?\b\d+px')
HEX_RE = re.compile(r'#[0-9a-fA-F]{3,8}\b')
SRC_OK = {'tokens.css', 'themes.css'}


def iter_files(exts, roots=(FRONTEND,)):
    for root in roots:
        for dirpath, dirnames, names in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in names:
                if name.endswith(exts):
                    yield os.path.join(dirpath, name)


def _read(path):
    return io.open(path, encoding='utf-8', errors='ignore').read()


def token_families():
    """按令牌前缀家族统计 tokens.css 的声明。"""
    src = _read(os.path.join(CSS_DIR, 'tokens.css'))
    seen = set()
    families = {}
    for name in TOKEN_DEF_RE.findall(src):
        if name in seen:
            continue
        seen.add(name)
        if name.startswith('--qc-'):
            fam = '--qc-'
        elif name.startswith('--el-'):
            fam = '--el-'
        else:
            m = re.match(r'^--([a-zA-Z0-9]+)-', name)
            fam = ('--%s-' % m.group(1)) if m else '--other-'
        families[fam] = families.get(fam, 0) + 1
    return {'total': len(seen), 'families': dict(sorted(families.items(), key=lambda kv: -kv[1]))}


def important_by_file():
    out = {}
    for path in iter_files(CSS_EXTS):
        if os.path.basename(path) == 'app.css':
            continue
        n = _read(path).count('!important')
        if n:
            out[os.path.relpath(path, FRONTEND).replace('\\', '/')] = n
    return {'total': sum(out.values()), 'byFile': dict(sorted(out.items(), key=lambda kv: -kv[1]))}


def class_stats():
    classes = set()
    versioned = set()
    for path in iter_files(CODE_EXTS):
        src = _read(path)
        for m in CLASS_ATTR_RE.finditer(src):
            raw = m.group(1) if m.group(1) is not None else m.group(2)
            if '{{' in raw or '${' in raw:
                continue
            for cls in raw.split():
                cls = cls.strip()
                if not cls or cls.startswith(('{', ':', '@', '[')):
                    continue
                classes.add(cls)
                if VERSION_CLASS_RE.match(cls):
                    versioned.add(cls)
    return {
        'unique': len(classes),
        'versionPrefixed': len(versioned),
        'versionPrefixedList': sorted(versioned),
    }


def bare_px_and_hex():
    px = 0
    hex_outside = 0
    for path in iter_files(CSS_EXTS):
        base = os.path.basename(path)
        if base == 'app.css':
            continue
        src = _read(path)
        code = re.sub(r'/\*.*?\*/', '', src, flags=re.S)
        for m in BARE_PX_RE.finditer(code):
            if 'var(' not in m.group(0):
                px += 1
        if base not in SRC_OK:
            hex_outside += len(HEX_RE.findall(code))
    return {'barePxInSpacing': px, 'hardcodedHexOutsideTokenSources': hex_outside}


def component_usage():
    stats = {'statCardTemplate': 0, 'statCardCssBlocks': 0, 'elTable': 0,
             'elTableFixedWidth': 0, 'fixed280': 0, 'minmax280': 0}
    for path in iter_files(CODE_EXTS):
        src = _read(path)
        if 'js' in path.replace('\\', '/') or path.endswith('.vue'):
            stats['statCardTemplate'] += len(re.findall(r'class="[^"]*\bstat-card\b', src))
            stats['elTable'] += len(re.findall(r'<el-table[\s>]', src))
            stats['elTableFixedWidth'] += len(re.findall(r'<el-table-column[^>]*\bwidth="\d+"', src))
    for path in iter_files(CSS_EXTS):
        if os.path.basename(path) == 'app.css':
            continue
        src = _read(path)
        stats['statCardCssBlocks'] += len(re.findall(r'\.stat-card[^{]*\{', src))
        stats['fixed280'] += len(re.findall(r'min-height\s*:\s*280px', src))
        stats['minmax280'] += len(re.findall(r'minmax\(\s*280px', src))
    return stats


def collect():
    return {
        'tokens': token_families(),
        'important': important_by_file(),
        'classes': class_stats(),
        'spacing': bare_px_and_hex(),
        'components': component_usage(),
    }


def check(data):
    if not os.path.exists(BUDGET):
        print('缺少预算文件 %s' % BUDGET)
        return 1
    budget = json.load(io.open(BUDGET, encoding='utf-8'))
    problems = []
    limit = budget.get('important', {}).get('total')
    if limit is not None and data['important']['total'] > limit:
        problems.append('!important 总数 %d > 预算 %d' % (data['important']['total'], limit))
    for rel, lim in (budget.get('important', {}).get('byFile') or {}).items():
        cur = data['important']['byFile'].get(rel, 0)
        if cur > lim:
            problems.append('!important %s: %d > %d' % (rel, cur, lim))
    max_ver = budget.get('classes', {}).get('versionPrefixed')
    if max_ver is not None and data['classes']['versionPrefixed'] > max_ver:
        problems.append('版本前缀类 %d > 预算 %d' % (data['classes']['versionPrefixed'], max_ver))
    if problems:
        print('\n'.join('✗ ' + p for p in problems))
        return 1
    print('✓ UI 预算检查通过 (!important=%d, 版本前缀类=%d)'
          % (data['important']['total'], data['classes']['versionPrefixed']))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--json')
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()

    data = collect()
    if args.json:
        os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
        with io.open(args.json, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print('已写入 %s' % args.json)
    print('令牌 %d 个 / 家族 %d 个' % (data['tokens']['total'], len(data['tokens']['families'])))
    print('!important %d 处 (Top: %s)' % (
        data['important']['total'],
        ', '.join('%s=%d' % kv for kv in list(data['important']['byFile'].items())[:4])))
    print('模板类名 %d 个 / 版本前缀 %d 个' % (
        data['classes']['unique'], data['classes']['versionPrefixed']))
    print('间距裸 px %d 处 / 非令牌源硬编码 hex %d 处' % (
        data['spacing']['barePxInSpacing'], data['spacing']['hardcodedHexOutsideTokenSources']))
    print('组件: %s' % json.dumps(data['components'], ensure_ascii=False))
    if args.check:
        return check(data)
    return 0


if __name__ == '__main__':
    sys.exit(main())
