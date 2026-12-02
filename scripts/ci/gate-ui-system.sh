#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
cd "$QC_CI_ROOT"

# v7.29 (DS2 M4): 设计系统 2.0 门禁
#   1) !important / 版本前缀类预算 (只减不增)
#   2) 组件契约层不得新增裸 px / hex
#   3) 契约组件必须全部注册
#   4) 设计文档引用的路径必须存在

qc_log "设计系统 2.0 门禁"

PY=python3
command -v python3 >/dev/null 2>&1 || PY=python

$PY scripts/audit_ui.py --check

$PY - <<'PY'
import io, os, re, sys

ROOT = os.getcwd()
problems = []

# ── 组件契约层: 只允许令牌, 不允许裸 px / hex ──
css = io.open(os.path.join(ROOT, 'frontend', 'css', 'components.css'), encoding='utf-8').read()
marker = 'v7.29 (DS2 M2): 组件契约层'
idx = css.find(marker)
if idx < 0:
    problems.append('components.css 缺少组件契约层标记')
else:
    block = css[idx:]
    for i, line in enumerate(block.splitlines(), 1):
        st = line.strip()
        if not st or st.startswith(('/*', '*', '//')):
            continue
        if re.search(r'#[0-9a-fA-F]{3,8}\b', st):
            problems.append('契约层出现硬编码颜色: %s' % st[:80])
        if re.search(r'(?:padding|margin|gap|row-gap|column-gap)(?:-[a-z]+)?\s*:[^;]*\b\d+px', st):
            problems.append('契约层出现裸 px 间距: %s' % st[:80])

# ── 组件注册 ──
mainjs = io.open(os.path.join(ROOT, 'frontend', 'src', 'main.js'), encoding='utf-8').read()
for comp in ('PageShell', 'StatCard', 'DataTable', 'ChartCard', 'FilterBar', 'TaskProgress', 'DialogShell'):
    if 'window.__quantComponents.%s =' % comp not in mainjs:
        problems.append('组件未注册: %s' % comp)

# ── 文档路径存在性 ──
doc = io.open(os.path.join(ROOT, 'docs', 'DESIGN-SYSTEM.md'), encoding='utf-8').read()
for path in sorted(set(re.findall(r'`((?:frontend|scripts|tests|docs)/[^`\s]+)`', doc))):
    p = path.split(' ')[0].rstrip('，。,')
    if '*' in p:
        continue
    if p and not os.path.exists(os.path.join(ROOT, p)):
        problems.append('文档引用不存在的路径: %s' % p)

if problems:
    for p in problems[:30]:
        print('  ✗ ' + p)
    print('::error::设计系统门禁失败 (%d 项)' % len(problems))
    sys.exit(1)
print('✓ 组件契约层无裸 px/hex; 7 个组件已注册; 文档路径全部存在')
PY

qc_log "设计系统 2.0 门禁通过"
