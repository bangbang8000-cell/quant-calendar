"""
术语统一回归守卫 (TC-13.2, v3.13) — 「评股」残留检测

v3.13 起全站术语统一为「评估」。此测试静态 grep 活动源码集，
断言「评股」出现次数为 0，防止历史词汇回归。

扫描范围（活动源码）:
- frontend/js/ 全部（含 components/、dialogs/）
- frontend/css/*.css
- frontend/index.html
- backend/**/*.py
- data/groups.json（若存在；gitignore 运行时文件）

已排除:
- frontend/lib/（第三方库，本仓库当前不存在）
- frontend/_new_script.html（废弃草稿）
- docs/（历史记录，不追溯改写）
- tests/ 自身
"""
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TARGET = '评股'


def _source_files():
    """活动源码文件集"""
    files = []
    frontend = os.path.join(BASE, 'frontend')

    # JS 全部（排除 lib/）
    js_root = os.path.join(frontend, 'js')
    for root, dirs, names in os.walk(js_root):
        dirs[:] = [d for d in dirs if d != 'lib']
        for n in sorted(names):
            if n.endswith('.js'):
                files.append(os.path.join(root, n))

    # CSS
    css_dir = os.path.join(frontend, 'css')
    if os.path.isdir(css_dir):
        files += [os.path.join(css_dir, n) for n in sorted(os.listdir(css_dir)) if n.endswith('.css')]

    # 入口 HTML（排除 _new_script.html）
    idx = os.path.join(frontend, 'index.html')
    if os.path.exists(idx):
        files.append(idx)

    # 后端 Python
    bk = os.path.join(BASE, 'backend')
    for root, _, names in os.walk(bk):
        for n in sorted(names):
            if n.endswith('.py'):
                files.append(os.path.join(root, n))

    # 运行时用户组文件（gitignore；存在才扫描）
    gj = os.path.join(BASE, 'data', 'groups.json')
    if os.path.exists(gj):
        files.append(gj)

    return files


def test_no_pinggu_leftover_in_active_sources():
    """活动源码集不得残留「评股」"""
    hits = []
    for path in _source_files():
        for ln, raw in enumerate(open(path, encoding='utf-8'), 1):
            if TARGET in raw:
                hits.append((os.path.relpath(path, BASE), ln, raw.strip()))
    assert not hits, f'「评股」残留 {len(hits)} 处:\n' + '\n'.join(
        f'  {p}:{ln}  {s[:100]}' for p, ln, s in hits)
