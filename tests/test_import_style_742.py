"""FR-PF-D01 (v7.42): 顶层导入一致性门禁 —— 防 v7.40 frames 越界导入事故复现.

背景 (memory/2026-12-14.md §部署冒烟): backend 无 __init__.py (非包),
frames/service.py 写了 `from ..periods import ...`, 服务以
`python backend/main_new.py` 启动时二级相对导入越界 → degraded=true.
CI 全绿因为测试把被测函数 mock 掉了. 本门禁从源码静态拦截此类越界导入.

判据:
- backend/**/*.py 不得出现 `from ..` (二级及以上相对导入越出包顶层)
- 门禁自身有效性: 构造一个含越界导入的临时文件, 检测函数必须命中
"""
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
BACKEND = os.path.join(ROOT, 'backend')

# 匹配 from 后跟两个及以上点 (二级相对导入越出包顶层), 排除注释
_OUT_OF_RANGE = re.compile(r'^\s*from\s+\.\.')


def _scan_paths(paths):
    """返回 [(relpath, line_no, line), ...] 越界导入命中."""
    hits = []
    for p in paths:
        with open(p, encoding='utf-8', errors='ignore') as f:
            for ln, line in enumerate(f, 1):
                stripped = line.lstrip()
                if stripped.startswith('#'):
                    continue
                if _OUT_OF_RANGE.search(line):
                    try:
                        rel = os.path.relpath(p, ROOT)
                    except ValueError:  # Windows 跨盘符 (CI Linux 无此问题)
                        rel = os.path.basename(p)
                    hits.append((rel, ln, stripped.strip()))
    return hits


def _all_backend_py():
    out = []
    for root, dirs, files in os.walk(BACKEND):
        dirs[:] = [d for d in dirs if d not in ('__pycache__', '.venv')]
        for name in files:
            if name.endswith('.py'):
                out.append(os.path.join(root, name))
    return out


def test_no_out_of_range_relative_import():
    """backend 下不得有 from .. 二级相对导入."""
    hits = _scan_paths(_all_backend_py())
    assert not hits, "发现越界相对导入 (backend 非包, 会像 v7.40 frames 那样 degraded):\n" + \
        "\n".join(f"  {p}:{ln}  {s}" for p, ln, s in hits[:20])


def test_gate_catches_injected_violation(tmp_path):
    """门禁有效性: 注入一个 from ..periods 违规样本, 检测函数必须命中."""
    bad = tmp_path / 'bad_service.py'
    bad.write_text(
        "# 合法注释 from ..foo\n"
        "def f():\n"
        "    from ..periods import resample  # 越界!\n",
        encoding='utf-8',
    )
    hits = _scan_paths([str(bad)])
    assert len(hits) == 1, f"门禁应命中 1 处越界导入, 实际 {hits}"
    assert 'from ..periods' in hits[0][2]
