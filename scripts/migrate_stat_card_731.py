#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.31 (FR-B2): 手写 .stat-card → <qc-stat-card> 结构感知迁移。

为什么用脚本而不是手改：69 处分布在 8 个模板文件中，结构高度同质，
手改易漏属性（v-for / :class / @click / aria-*）。脚本按 DOM 配平解析，
只迁移「div.stat-card 开标签 → 对应闭标签」这一完整块，属性原样搬运。

迁移规则：
  1. 原 div 的非 class 属性 (v-for/:key/@click/@keydown/tabindex/role/aria-*/:style/title)
     全部搬到 <qc-stat-card>，语义不变。
  2. class 中的 stat-card-<tone> / stat-card <tone> → tone 属性（gold/primary→brand 由组件映射）。
  3. 内部 stat-icon 的 <qc-icon name="x"> → icon 属性，该节点删除。
  4. 内部 stat-content 包裹层展开；stat-value 无 :class 绑定 → value 属性；
     stat-label 纯文本 → label 属性；其余（含 :class / 插槽内容）→ 保留为默认插槽。
  5. 无法安全解析的块原样保留并报告（不猜）。

用法:
  python scripts/migrate_stat_card_731.py --dry-run     # 只报告
  python scripts/migrate_stat_card_731.py               # 落盘
"""
import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = [
    'frontend/js/components/research/view-part1.js',
    'frontend/js/components/research/view-part2.js',
    'frontend/js/components/shortterm/view-part1.js',
    'frontend/js/components/shortterm/view-part2.js',
    'frontend/js/components/strategies/view-part1.js',
    'frontend/js/components/strategies/view-part2.js',
    'frontend/js/components/ai/view-part1.js',
    'frontend/js/components/calendar-page.js',
]
TONES = ('info', 'success', 'warning', 'danger', 'gold', 'primary', 'brand', 'rise', 'fall')
# 历史自由类名 → 契约 tone（v7.31 B2 归一）
STATCARD_ALIAS = {'info-border': 'info', 'textual': ''}


def to_vue_expr(raw):
    """把含 {{ x }} 的静态文本转成 Vue 绑定表达式。

    '层 {{ ly.layer }}' -> "'层 ' + (ly.layer)"
    '{{ a }}'           -> 'a'
    纯文本               -> None（保持静态属性）
    """
    s = raw.strip()
    if '{{' not in s:
        return None
    # 单一插值（'{{ x }}'）直接返回表达式本体，避免生成 :value="(x)" 这种冗余括号
    only = re.fullmatch(r'\{\{(.*?)\}\}', s, re.S)
    if only:
        return only.group(1).strip()
    parts, last = [], 0
    for m in re.finditer(r'\{\{(.*?)\}\}', s, re.S):
        lit = s[last:m.start()]
        if lit:
            parts.append("'%s'" % lit.replace("'", "\\'"))
        parts.append('(%s)' % m.group(1).strip())
        last = m.end()
    tail = s[last:]
    if tail:
        parts.append("'%s'" % tail.replace("'", "\\'"))
    return ' + '.join(parts)


def find_div_end(text, start):
    """从 text[start] 的 '<div' 起，返回匹配 '</div>' 结束后的下标；失败返回 -1。"""
    i, depth = start, 0
    while i < len(text):
        nxt_open = text.find('<div', i)
        nxt_close = text.find('</div>', i)
        if nxt_close == -1:
            return -1
        if nxt_open != -1 and nxt_open < nxt_close:
            depth += 1
            i = nxt_open + 4
        else:
            depth -= 1
            i = nxt_close + 6
            if depth == 0:
                return i
    return -1


def split_tags(text):
    """把一个 block 拆成 (open_tag, inner, close_tag)。"""
    m = re.match(r'<div\b[^>]*>', text, re.S)
    if not m:
        return None
    open_tag = m.group(0)
    inner = text[m.end():text.rfind('</div>')]
    return open_tag, inner


def parse_attrs(open_tag):
    body = re.sub(r'^<div\b', '', open_tag).rstrip('>').rstrip('/')
    return body.strip()


def migrate_block(block):
    """返回 (new_html, ok, reason)。"""
    parsed = split_tags(block)
    if not parsed:
        return block, False, 'open tag unparsable'
    open_tag, inner = parsed

    cm = re.search(r'class="([^"]*)"', open_tag)
    if not cm:
        return block, False, 'no class'
    classes = cm.group(1).split()

    # tone 推断：stat-card-info / stat-card-info-border / stat-card gold ...
    tone = ''
    for c in classes:
        if c.startswith('stat-card-'):
            suffix = c[len('stat-card-'):]
            if suffix == 'info-border':
                tone = 'info'
            elif suffix in TONES:
                tone = suffix
        elif c in TONES:
            tone = c
    extra_classes = [
        c for c in classes
        if c != 'stat-card' and not c.startswith('stat-card-') and c not in TONES
    ]

    # 其余属性（非 class）原样搬运
    residual = re.sub(r'\s*class="[^"]*"', '', parse_attrs(open_tag)).strip()
    # p-12 只是旧内边距补丁，契约卡自带 padding；qc-stat-textual/compact 归一到 variant/size
    extra_classes = [c for c in extra_classes if c not in ('p-12', 'qc-stat-textual', 'qc-stat-compact')]
    variant = 'textual' if 'qc-stat-textual' in classes else ''
    size = 'compact' if 'qc-stat-compact' in classes else ''

    # 提取 icon
    icon = ''
    im = re.search(r'<div class="stat-icon[^"]*"[^>]*>\s*<qc-icon\s+name="([^"]+)"', inner)
    if im:
        icon = im.group(1)
        inner = re.sub(r'<div class="stat-icon[^"]*"[^>]*>\s*<qc-icon[^>]*></qc-icon>\s*</div>', '', inner, count=1)
        inner = re.sub(r'<div class="stat-icon[^"]*"[^>]*>\s*<qc-icon[^>]*/>\s*</div>', '', inner, count=1)

    # 展开 stat-content 包裹
    im = re.search(r'<div class="stat-content"[^>]*>', inner)
    if im:
        seg_start = im.end()
        seg_end = find_div_end(inner, im.start())
        if seg_end == -1:
            return block, False, 'stat-content unbalanced'
        content_inner = inner[seg_start:seg_end - 6]
        inner = inner[:im.start()] + content_inner + inner[seg_end:]

    # stat-value / stat-label 提取（仅当无动态 :class 绑定且是单行纯内容）
    value_attr = label_attr = ''
    vm = re.search(r'<div class="stat-value([^"]*)"([^>]*)>(.*?)</div>', inner, re.S)
    if vm and ':class' not in vm.group(2) and 'v-if' not in vm.group(2) and '<' not in vm.group(3):
        raw = vm.group(3).strip()
        if re.search(r'\{\{.*?\}\}', raw) or raw:
            if ':value' not in raw:
                value_attr = raw
                inner = inner[:vm.start()] + inner[vm.end():]

    lm = re.search(r'<div class="stat-label"([^>]*)>(.*?)</div>', inner, re.S)
    if lm and '<' not in lm.group(2) and 'v-' not in lm.group(1):
        label_attr = lm.group(2).strip()
        inner = inner[:lm.start()] + inner[lm.end():]

    inner_rest = inner.strip()

    # 值落在插槽里（如带 :class 的条件着色数字）时，label 必须一起下沉到插槽，
    # 否则契约卡先渲染 label 属性、再渲染插槽数字，出现「标签在上、数字在下」的倒序。
    if label_attr and 'class="stat-value' in inner_rest:
        inner_rest = inner_rest + '\n<div class="stat-label">%s</div>' % label_attr
        label_attr = ''

    attrs = []
    if residual:
        attrs.append(residual)
    if extra_classes:
        attrs.append('class="%s"' % ' '.join(extra_classes))
    if tone:
        attrs.append('tone="%s"' % tone)
    if variant:
        attrs.append('variant="%s"' % variant)
    if size:
        attrs.append('size="%s"' % size)
    if icon:
        attrs.append('icon="%s"' % icon)
    if value_attr:
        v = value_attr.strip()
        expr = to_vue_expr(v)
        if expr:
            attrs.append(':value="%s"' % expr)
        elif v.startswith('{{'):
            attrs.append(':value="%s"' % v[2:-2].strip())
        else:
            attrs.append('value="%s"' % v.replace('"', '&quot;'))
    if label_attr:
        lab = label_attr.strip()
        expr = to_vue_expr(lab)
        if expr:
            attrs.append(':label="%s"' % expr)
        else:
            attrs.append('label="%s"' % lab.replace('"', '&quot;'))

    open_new = '<qc-stat-card' + ((' ' + ' '.join(attrs)) if attrs else '') + '>'
    if inner_rest:
        return open_new + inner_rest + '</qc-stat-card>', True, 'slot'
    return open_new + '</qc-stat-card>', True, 'attrs'


def process(text):
    out, pos, changed, skipped = [], 0, 0, []
    pat = re.compile(r'<div class="[^"]*\bstat-card\b[^"]*"')
    while True:
        m = pat.search(text, pos)
        if not m:
            out.append(text[pos:])
            break
        end = find_div_end(text, m.start())
        if end == -1:
            out.append(text[pos:m.end()])
            pos = m.end()
            skipped.append('unbalanced at %d' % m.start())
            continue
        block = text[m.start():end]
        new_html, ok, reason = migrate_block(block)
        out.append(text[pos:m.start()])
        out.append(new_html)
        if ok:
            changed += 1
        else:
            skipped.append(reason)
        pos = end
    return ''.join(out), changed, skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    total = 0
    for rel in TARGETS:
        p = ROOT / rel
        if not p.exists():
            print('SKIP missing: %s' % rel)
            continue
        src = p.read_text(encoding='utf-8')
        new, n, skipped = process(src)
        total += n
        print('%-58s %3d blocks%s' % (rel, n, ('  skipped=%s' % skipped) if skipped else ''))
        if n and not args.dry_run:
            p.write_text(new, encoding='utf-8')
    print('TOTAL migrated: %d%s' % (total, ' (dry-run)' if args.dry_run else ''))


if __name__ == '__main__':
    main()
