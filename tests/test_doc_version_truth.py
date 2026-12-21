# -*- coding: utf-8 -*-
"""FR-750-D01 (7.50 P0) · 文档版本真值收口门禁

判据来源: PRD-7.50-7.57 §5.1 FR-750-D01 / DEV&TEST-PLAN-7.50-7.57 §2 T-750-D1

单一来源: backend/main_new.py 的 APP_VERSION (当前 7.49.0)。
本测试断言 docs/CHANGELOG.md、docs/DEV-HANDOVER.md、README.md、AGENTS.md
中不存在与 APP_VERSION 不一致的「当前开发版本 vX.Y.Z」/「当前版本 vX.Y.Z」
手写标注 —— 这类标注曾漂移为 v7.3.3 / v7.26.0 / v7.11.0，且不在
scripts/bump_version.py 的 5 类来源管理范围内（漏网之鱼）。

「改坏即红」: 把任一文档改回 v7.3.3 之类的不一致标注，test_no_stale_*
必须失败；移除/改为动态引用后转绿。

说明 README.md 的表格行标记: bump_version.py 的 README_ROW_RE 只认
「首个」**当前开发版本** 行为受管标记（read_version 取首个匹配）。
本测试沿用同一语义：仅校验首个表格标记，与版本门禁保持单一口径。
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SEMVER = r"[0-9]+\.[0-9]+\.[0-9]+"
APP_RE = re.compile(rf'^APP_VERSION\s*=\s*"({SEMVER})"', re.MULTILINE)

# 行内手写标注: 「当前开发版本/当前版本」+ 可选冒号/加粗 + vX.Y.Z
# 例: "当前开发版本 **v7.3.3**" / "当前版本：**v7.11.0**" / "当前版本 **v7.49.0**"
INLINE_LABEL_RE = re.compile(
    rf"(当前开发版本|当前版本)\s*[：:]?\s*\*{{0,2}}v?({SEMVER})"
)
# 表格行受管标注: "| **vX.Y.Z** | 2026-MM | **当前开发版本**"（bump_version 管理格式）
TABLE_LABEL_RE = re.compile(
    rf"^\|\s*\*\*v({SEMVER})\*\*\s*\|\s*2026-[0-9]{{2}}\s*\|\s*\*\*当前开发版本\*\*"
)

SCAN_FILES = (
    "docs/CHANGELOG.md",
    "docs/DEV-HANDOVER.md",
    "README.md",
    "AGENTS.md",
)


def _app_version() -> str:
    text = (ROOT / "backend" / "main_new.py").read_text(encoding="utf-8")
    m = APP_RE.search(text)
    assert m, "backend/main_new.py 缺少 APP_VERSION = \"x.y.z\"（单一来源丢失）"
    return m.group(1)


def _scan_drifts() -> list:
    """返回与 APP_VERSION 不一致的手写版本标注列表（文件:行号 + 标注词 + 版本）。"""
    app = _app_version()
    drifts = []
    for name in SCAN_FILES:
        path = ROOT / name
        assert path.exists(), f"待扫描文档缺失: {name}"
        seen_managed_row = False  # README 首个 **当前开发版本** 行 = bump 受管标记
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for m in INLINE_LABEL_RE.finditer(line):
                if m.group(2) != app:
                    drifts.append((name, lineno, m.group(1), m.group(2)))
            row = TABLE_LABEL_RE.match(line)
            if row:
                if name == "README.md":
                    # 与 bump_version.read_version 一致: 只认首个表格标记
                    if seen_managed_row:
                        continue
                    seen_managed_row = True
                if row.group(1) != app:
                    drifts.append((name, lineno, "当前开发版本(表格行)", row.group(1)))
    return drifts


def test_app_version_is_single_source():
    """真值可读且为 x.y.z 形式 —— 防止测试自身拿不到基准而假绿。"""
    assert re.fullmatch(SEMVER, _app_version()), f"APP_VERSION 格式异常: {_app_version()}"


def test_scan_targets_present():
    """四个扫描目标必须都在，避免「扫描范围缩水」造成假绿。"""
    for name in SCAN_FILES:
        assert (ROOT / name).is_file(), f"扫描目标缺失: {name}"


def test_no_stale_current_version_annotations():
    """核心判据: 四个文档内不得有与 APP_VERSION 不一致的当前版本手写标注。"""
    drifts = _scan_drifts()
    assert not drifts, (
        "发现与 APP_VERSION 不一致的手写版本标注（应移除或改为动态引用 "
        "APP_VERSION）：\n"
        + "\n".join(
            f"  {f}:{n}  [{label}] = v{v} (APP_VERSION={_app_version()})"
            for f, n, label, v in drifts
        )
    )


def test_bump_version_check_passes():
    """判据②: 版本治理门禁（O1 依赖）必须继续通过。"""
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "bump_version.py"), "--check"],
        capture_output=True, text=True, timeout=60, cwd=str(ROOT),
    )
    assert proc.returncode == 0, (
        "bump_version.py --check 未通过:\n" + (proc.stdout or "") + (proc.stderr or "")
    )
