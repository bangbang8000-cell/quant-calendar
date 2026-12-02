# -*- coding: utf-8 -*-
"""v7.29 (FR-729-DS): 设计系统 2.0 静态契约

覆盖:
- 令牌存在性 (圆角短名 / 密度 / 角色排版 / 层级 / 动效)
- 别名解析一致性 (运行时级联解析后取真值)
- !important / 版本前缀类预算
- 设计文档路径存在性
- 审计命令可复现
"""
import io
import json
import os
import re
import subprocess
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "tests"))
sys.path.insert(0, os.path.join(BASE, "scripts"))

import color_gate as g  # noqa: E402
import audit_ui  # noqa: E402

TOKENS = os.path.join(BASE, "frontend", "css", "tokens.css")
BUDGET = os.path.join(BASE, "scripts", "ci", "ui-budget.json")

NEW_TOKENS = [
    "--qc-radius-sm", "--qc-radius-md", "--qc-radius-lg",
    "--qc-card-pad", "--qc-card-gap", "--qc-row-height", "--qc-section-gap", "--qc-page-pad",
    "--qc-role-page-title-size", "--qc-role-page-title-weight",
    "--qc-role-section-title-size", "--qc-role-section-title-weight",
    "--qc-role-card-title-size", "--qc-role-card-title-weight",
    "--qc-role-metric-size", "--qc-role-metric-weight",
    "--qc-role-body-size", "--qc-role-body-weight",
    "--qc-role-table-head-size", "--qc-role-table-head-weight",
    "--qc-role-caption-size", "--qc-role-caption-weight",
    "--qc-role-code-size", "--qc-role-code-weight",
    "--qc-elev-resting", "--qc-elev-raised", "--qc-elev-overlay", "--qc-elev-inset",
    "--qc-motion-fast", "--qc-motion-base", "--qc-motion-slow", "--qc-motion-ease",
]


def _read(path):
    return io.open(path, encoding="utf-8").read()


def test_new_tokens_defined():
    src = _read(TOKENS)
    missing = [t for t in NEW_TOKENS if not re.search(re.escape(t) + r"\s*:", src)]
    assert not missing, "tokens.css 缺少设计系统 2.0 令牌: %s" % missing


def test_radius_alias_resolves_to_single_scale():
    r = g.resolved("light", 45)
    assert r["--qc-radius-sm"] == "6px", r["--qc-radius-sm"]
    assert r["--qc-radius-md"] == "8px", r["--qc-radius-md"]
    assert r["--qc-radius-lg"] == "12px", r["--qc-radius-lg"]
    # 旧名必须是别名, 不得各自为政
    assert r["--card-radius"] == "12px", "--card-radius 未指向 12px: %s" % r["--card-radius"]
    assert r["--radius-2"] == "8px", "--radius-2 未指向 8px: %s" % r["--radius-2"]
    assert r["--r-sm"] == r["--qc-radius-sm"]
    assert r["--r-md"] == r["--qc-radius-md"]
    assert r["--r-lg"] == r["--qc-radius-lg"]


def test_density_defaults_to_standard():
    r = g.resolved("light", 45)
    assert r["--qc-card-pad"] == "16px", r["--qc-card-pad"]
    assert r["--qc-card-gap"] == "12px", r["--qc-card-gap"]
    assert r["--qc-row-height"] == "40px", r["--qc-row-height"]
    assert r["--qc-section-gap"] == "20px", r["--qc-section-gap"]
    assert r["--qc-page-pad"] == "16px", r["--qc-page-pad"]


def test_density_tiers_defined():
    src = _read(TOKENS)
    for selector in ('html[data-density="compact"]', 'html[data-density="spacious"]',
                     ".qc-density-compact", ".qc-density-standard", ".qc-density-comfortable"):
        assert selector in src, "缺少密度档选择器: %s" % selector


def test_neutral_base_is_cool_low_chroma():
    """""冷中性基底" — 中性 50 必须是低饱和、且蓝分量不低于红分量。"""
    r = g.parse_color(g.css_defs()["root"]["--qc-neutral-50"])
    assert r is not None
    red, green, blue = r[0], r[1], r[2]
    assert blue >= red, "中性底色仍偏暖: r=%.0f b=%.0f" % (red, blue)
    assert max(red, green, blue) - min(red, green, blue) <= 12, "中性底色彩度过高"


def test_important_and_version_budget():
    data = audit_ui.collect()
    budget = json.loads(_read(BUDGET))
    assert data["important"]["total"] <= budget["important"]["total"], (
        "!important 增长到 %d (预算 %d)" % (data["important"]["total"], budget["important"]["total"]))
    for rel, limit in budget["important"]["byFile"].items():
        cur = data["important"]["byFile"].get(rel, 0)
        assert cur <= limit, "%s !important %d > 预算 %d" % (rel, cur, limit)
    assert data["classes"]["versionPrefixed"] <= budget["classes"]["versionPrefixed"], (
        "版本前缀类增长到 %d" % data["classes"]["versionPrefixed"])


def test_design_docs_paths_exist():
    for rel in ("docs/DESIGN-SYSTEM.md", "docs/design/tokens-inventory.md", "docs/design/pages-inventory.md"):
        assert os.path.exists(os.path.join(BASE, rel)), "缺少文档 %s" % rel
    doc = _read(os.path.join(BASE, "docs", "DESIGN-SYSTEM.md"))
    refs = set(re.findall(r"`((?:frontend|scripts|tests|docs)/[^`\s]+)`", doc))
    missing = []
    for ref in sorted(refs):
        p = ref.split(" ")[0].rstrip("，。,")
        if "*" in p:
            continue
        if not os.path.exists(os.path.join(BASE, p)):
            missing.append(p)
    assert not missing, "设计文档引用不存在的路径: %s" % missing


def test_audit_command_passes():
    proc = subprocess.run([sys.executable, os.path.join(BASE, "scripts", "audit_ui.py"), "--check"],
                          cwd=BASE, capture_output=True, text=True, timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
