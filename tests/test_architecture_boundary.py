# -*- coding: utf-8 -*-
"""FR-752-A02 分层边界断言 + FR-752-D01 五维 C1 域自动发现（静态门禁）。

A02：扫描 ``backend/`` 非 ``api/`` 目录的反向 import
     （``from api.v1`` / ``from api.v3`` / ``import api.v1``）。
     组合根 ``backend/main_new.py`` 不计违规；存量 7 行登记在
     ``tests/parity_golden/layer_exemptions.json``，条目数只降不升。

D01：五维 C1 域清单由 ``scripts/five_dim_audit.py`` 从 APIRouter 注册 +
     OpenAPI tag 自动发现；exclude 清单只降不升；已交付域必须 100% 前端可达，
     待接入域显式标注而非恒绿。

本模块真跑扫描/审计逻辑：负向用例只注入「输入」（临时领域模块、前端只读副本），
不 mock 被测门禁自身。
"""
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parent.parent
BACKEND = BASE / "backend"
TESTS = BASE / "tests"
EXEMPTION_FILE = TESTS / "parity_golden" / "layer_exemptions.json"
SCRIPTS = BASE / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import five_dim_audit as audit  # noqa: E402  （真脚本，不 mock）

# 只降不升基线上限（与 layer_exemptions.json 的 max_exemptions 双重断言）
MAX_EXEMPTIONS = 7
MAX_DOMAIN_EXCLUSIONS = 14

COMPOSITION_ROOT = "backend/main_new.py"
REVERSE_IMPORT_RE = re.compile(r"^\s*(?:from\s+api\.(?:v1|v3)\b|import\s+api\.v1\b)")

# v7.11+ 新增/扩域，旧硬编码 7 项不含它们 —— C1 明细必须出现，否则仍是假绿
V7_11_DOMAINS = ("短线复盘", "研究模式", "强度与拐点", "参数治理")


# ───────────────────────── A02 扫描与断言工具（门禁本体，不得 mock） ─────────────────────────

def _norm(statement: str) -> str:
    """归一化 import 语句：折叠空白，忽略行尾注释差异之外的排版。"""
    return re.sub(r"\s+", " ", statement).strip()


def scan_reverse_imports():
    """返回 backend/ 非 api/ 目录的全部反向 import 行。

    :return: [{file, line, statement}]，file 为相对仓库根的 POSIX 路径
    """
    hits = []
    api_dir = BACKEND / "api"
    for path in sorted(BACKEND.rglob("*.py")):
        try:
            path.relative_to(api_dir)  # backend/api/** 本身不算违规
            continue
        except ValueError:
            pass
        if "__pycache__" in path.parts or ".venv" in path.parts:
            continue
        rel = path.relative_to(BASE).as_posix()
        if rel == COMPOSITION_ROOT:  # 组合根：启动装配处允许依赖 API 层
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for lineno, raw in enumerate(text.splitlines(), 1):
            if REVERSE_IMPORT_RE.match(raw):
                hits.append({"file": rel, "line": lineno, "statement": _norm(raw)})
    return hits


def load_exemptions():
    return json.loads(EXEMPTION_FILE.read_text(encoding="utf-8"))


def unexempted(hits, entries):
    """返回未被引用的违规行；豁免按 (file, statement) 逐条消费，支持同文件重复语句。"""
    used = set()
    leftover = []
    for hit in hits:
        key = (hit["file"], hit["statement"])
        match = next(
            (
                i
                for i, entry in enumerate(entries)
                if i not in used
                and entry.get("file") == hit["file"]
                and _norm(entry.get("statement", "")) == key[1]
            ),
            None,
        )
        if match is None:
            leftover.append(hit)
        else:
            used.add(match)
    return leftover


def _fmt_hits(hits):
    return "\n".join(f"  {h['file']}:{h['line']}  {h['statement']}" for h in hits)


# ───────────────────────── A02 用例 ─────────────────────────

def test_no_unexempted_reverse_imports():
    """冻结存量 + 守增量：除登记豁免外，任何领域→API 反向 import 即红。"""
    hits = scan_reverse_imports()
    entries = load_exemptions()["entries"]
    leftover = unexempted(hits, entries)
    assert not leftover, (
        "发现未登记的反向 import（领域模块不得依赖 API 层）：\n" + _fmt_hits(leftover)
    )


def test_exemption_registry_only_decreases():
    """豁免清单只降不升：条目数 ≤ max_exemptions ≤ 7，且每条有理由、指向真实文件。"""
    data = load_exemptions()
    assert data.get("schema") == "layer_exemptions/v1"
    assert data["max_exemptions"] <= MAX_EXEMPTIONS
    assert len(data["entries"]) <= data["max_exemptions"], "豁免数只降不升"
    for entry in data["entries"]:
        assert entry.get("reason", "").strip(), f"豁免缺少理由: {entry}"
        assert (BASE / entry["file"]).is_file(), f"豁免指向不存在的文件: {entry['file']}"


def test_injected_reverse_import_is_detected():
    """负向：临时在领域模块加 ``from api.v1 import market`` 必须被抓到；跑完恢复。"""
    probe = BACKEND / "_boundary_probe_752.py"
    probe.write_text("# injected by test_architecture_boundary\nfrom api.v1 import market\n",
                     encoding="utf-8")
    try:
        hits = scan_reverse_imports()
        injected = [h for h in hits if h["file"] == "backend/_boundary_probe_752.py"]
        assert injected, "扫描器漏检注入的反向 import"
        leftover = unexempted(hits, load_exemptions()["entries"])
        assert any(h["file"] == "backend/_boundary_probe_752.py" for h in leftover), (
            "注入的越界 import 被误判为豁免"
        )
    finally:
        probe.unlink(missing_ok=True)


# ───────────────────────── D01 用例 ─────────────────────────

def test_c1_domains_auto_discovered():
    """域清单来自 APIRouter/OpenAPI tag 自动发现，数量 > 旧硬编码 7 项且覆盖 v7.11+ 新域。"""
    domains = getattr(audit, "FRONTEND_DOMAINS", {})
    assert isinstance(domains, dict)
    assert len(domains) > 7, (
        f"仍是硬编码/未自动发现：仅 {len(domains)} 个域（旧清单 7 项，v7.11+ 新域恒绿）"
    )
    exclusions = getattr(audit, "DOMAIN_EXCLUSIONS", {})
    for tag in V7_11_DOMAINS:
        assert tag in domains or tag in exclusions, f"v7.11+ 新域未纳入自动发现: {tag}"


def test_c1_exclusion_registry_only_decreases():
    """exclude 清单只降不升，逐条附理由，并在 DEV-HANDOVER 登记为单一来源。"""
    exclusions = getattr(audit, "DOMAIN_EXCLUSIONS", {})
    cap = getattr(audit, "MAX_DOMAIN_EXCLUSIONS", 0)
    assert exclusions, "exclude 清单缺失"
    assert cap <= MAX_DOMAIN_EXCLUSIONS, "exclude 基线只降不升"
    assert len(exclusions) <= cap, "exclude 条目数只降不升"
    assert all(str(reason).strip() for reason in exclusions.values()), "exclude 每项须附理由"
    handover = (BASE / "docs" / "DEV-HANDOVER.md").read_text(encoding="utf-8")
    assert "DOMAIN_EXCLUSIONS" in handover, "exclude 单一来源未登记到 DEV-HANDOVER"


def test_c1_audit_all_green_with_new_domains():
    """五维总分 100.0 PASS，C1 明细覆盖新域且待接入域显式标注（非恒绿）。"""
    result = audit.run_audit()
    assert result["verdict"] == "PASS"
    assert result["overall"] == 100.0
    c1 = next(r for r in result["results"] if r["id"] == "C1")
    assert c1["status"] == "pass"
    assert c1["value"] == 1.0, "已交付域必须 100% 前端可达"
    assert "短线复盘" in c1["detail"], "C1 明细未覆盖 v7.11+ 新域"
    assert "待接入" in c1["detail"], "待接入域未显式标注"


def test_c1_negative_removed_literal_degrades(tmp_path, monkeypatch):
    """负向：移除「策略市场」域前端路由字面量，C1 必须从 pass 降为 warn/fail。

    只复制前端源码到临时目录作为输入（只读副本），真跑 check_c1_frontend_reach。
    """
    baseline = audit.check_c1_frontend_reach()
    assert baseline["status"] == "pass", "基线 C1 非 pass，负向用例无意义"

    root = tmp_path / "frontend"
    for sub in ("js", "src"):
        source = BASE / "frontend" / sub
        if source.is_dir():
            shutil.copytree(source, root / sub)
    # 抹掉「策略市场」域的全部前端路由字面量（items/stats 等），使该域不可达
    removed = 0
    for path in root.rglob("*.js"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "/api/marketplace" not in text:
            continue
        removed += text.count("/api/marketplace")
        path.write_text(text.replace("/api/marketplace", "/api/mkt"), encoding="utf-8")
    assert removed > 0, "策略市场字面量已不存在，无法构造负向"

    monkeypatch.setattr(audit, "FRONTEND", root)
    degraded = audit.check_c1_frontend_reach()
    assert degraded["status"] in ("warn", "fail"), (
        f"移除域字面量后 C1 仍为 {degraded['status']}（假绿未修）"
    )
    assert degraded["value"] < baseline["value"]
