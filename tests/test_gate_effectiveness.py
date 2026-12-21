# -*- coding: utf-8 -*-
"""FR-753 (v7.53) 门禁有效性套件 —— 先红后绿的「红」侧固化。

覆盖：
- FR-753-T01/T02: 接线断言 + 负向「注入违规 → 门禁红 → 恢复 → 绿」
- FR-753-T03: ≥7 道关键门禁的注入即红（不 mock 被测门禁自身，只重定向输入或注入被测体的违规实现）
- FR-753-T04/T05/T06: 配置存在性与字段对齐断言

铁律：本文件不 mock 任何被测门禁本身；所有注入都在 tmp_path 或被测体的违规替身上完成，
且用 try/finally 严格恢复，避免污染同会话其他用例。
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
META_KEYS = ("CASE_ID", "RUN_ID", "QA_PROJECT", "DUT", "LINK", "SW_BUILD")


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8", errors="replace")


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _load_mod(name: str, path: Path):
    """按文件路径导入测试/脚本模块（tests/ 不是包，不能用 importlib.import_module）。"""
    spec = importlib.util.spec_from_file_location(name, str(path))
    assert spec and spec.loader, f"无法加载模块: {path}"
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@contextmanager
def _repo_workdir(name: str):
    """本机 Python 子进程命中的 bash!/python3 为 WSL（只稳定看到 /mnt/d/...），
    故跨壳传路径的用例统一在仓库内建临时目录，退出即清理。"""
    work = ROOT / "reports" / f".qa753-{name}"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)
    try:
        yield work
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _run(cmd: list[str], cwd: Path | None = None, timeout: int = 180):
    return subprocess.run(
        cmd, cwd=str(cwd or ROOT), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout,
    )


# ───────────────────────── FR-753-T01 增量覆盖率接线 ─────────────────────────
DIFF_COV_CMD = "python scripts/check_diff_coverage.py --cov coverage.json --diff-file changes.diff"


def test_t01_diff_coverage_wired_in_both_scripts_and_ci():
    """①命令出现在两处脚本；③覆盖率百分比写入 CI 工件（--json + upload）。"""
    for rel in ("scripts/ci/gate-unit.sh", "scripts/local-ci-gate.sh"):
        txt = _read(rel)
        assert DIFF_COV_CMD in txt, f"{rel} 缺少增量覆盖率接线命令"
        assert "--gate" in txt, f"{rel} 未启用 --gate（负向注入不会红）"
        assert "--json" in txt, f"{rel} 未输出覆盖率百分比 JSON"
    ci = _read(".github/workflows/ci.yml")
    assert "check_diff_coverage.py" in ci, "CI layer2 未接线"
    assert "diff-coverage" in ci and "upload-artifact" in ci, "CI 未上传覆盖率工件"


def test_t01_inject_uncovered_line_red_then_green(tmp_path: Path):
    """②负向：diff 注入 1 行未覆盖代码 → 红；撤销 → 绿。真跑门禁脚本，不 mock。"""
    cov = {"files": {"backend/demo.py": {"executed_lines": [1, 2, 3]}}}
    cov_path = tmp_path / "coverage.json"
    cov_path.write_text(json.dumps(cov), encoding="utf-8")

    def run_gate(line: int):
        diff = (
            "diff --git a/backend/demo.py b/backend/demo.py\n"
            "--- a/backend/demo.py\n"
            "+++ b/backend/demo.py\n"
            f"@@ -1,0 +{line},1 @@\n"
            f"+demo_line = {line}\n"
        )
        diff_path = tmp_path / "changes.diff"
        diff_path.write_text(diff, encoding="utf-8")
        return _run([PY, "scripts/check_diff_coverage.py", "--cov", str(cov_path),
                     "--diff-file", str(diff_path), "--gate"])

    red = run_gate(99)          # 注入未覆盖行
    assert red.returncode != 0, "注入未覆盖行后门禁应红，实际绿:\n" + red.stdout
    assert "变更行覆盖率" in red.stdout
    green = run_gate(2)         # 撤销：行号回到已覆盖集合
    assert green.returncode == 0, "撤销后门禁应绿，实际红:\n" + green.stdout


# ───────────────────────── FR-753-T02 报告 metadata ─────────────────────────
def _metadata_payload() -> dict:
    return {
        "CASE_ID": "tests/demo.py::test_demo",
        "RUN_ID": "run753-20261218T210000Z",
        "QA_PROJECT": "quant-calendar",
        "DUT": "ci-ubuntu",
        "LINK": "gate:unit/demo",
        "SW_BUILD": "f01f75f5@7.49.0",
    }


def _bash_path(path: Path) -> str:
    """跨壳兼容：Windows 路径转 POSIX；本机 Python 子进程命中的 bash 为 WSL（/mnt/<drive>）。"""
    p = path.as_posix()
    if len(p) >= 2 and p[1] == ":":
        return "/mnt/" + p[0].lower() + p[2:]
    return p


def _gate_metadata(path: Path):
    return _run(["bash", "scripts/ci/gate-report-metadata.sh", _bash_path(path)])


def test_t02_metadata_gate_and_conftest_hooks_wired():
    """①gate 脚本存在；conftest 钩子 + 双写路径接线。"""
    assert (ROOT / "scripts/ci/gate-report-metadata.sh").is_file(), "校验门禁脚本缺失"
    conf = _read("tests/conftest.py")
    assert "def pytest_configure" in conf and "def pytest_sessionfinish" in conf
    for key in META_KEYS:
        assert key in conf, f"conftest 未登记 metadata 字段 {key}"
    assert "junitxml" in conf or "record_property" in conf, "未接线 junitxml 双写"
    unit = _read("scripts/ci/gate-unit.sh")
    assert "--junitxml" in unit and "gate-report-metadata.sh" in unit


def test_t02_delete_any_field_red_then_green():
    """⑤负向：删任一字段 → 门禁红；恢复 → 绿。逐字段实测。"""
    payload = _metadata_payload()
    with _repo_workdir("metadata") as work:
        path = work / "qa-metadata.json"
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        ok = _gate_metadata(path)
        assert ok.returncode == 0, "完整报告应通过:\n" + ok.stdout + ok.stderr

        for key in META_KEYS:
            broken = dict(payload)
            broken.pop(key)
            path.write_text(json.dumps(broken, ensure_ascii=False), encoding="utf-8")
            red = _gate_metadata(path)
            assert red.returncode != 0, f"删 {key} 后门禁应红，实际绿:\n" + red.stdout
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        green = _gate_metadata(path)
        assert green.returncode == 0, "恢复后门禁应绿:\n" + green.stdout + green.stderr


def test_t02_credential_leak_red():
    """④报告全文含 token/密码/密钥 → 门禁红。"""
    payload = _metadata_payload()
    payload["EXTRA"] = "ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    with _repo_workdir("credential") as work:
        path = work / "qa-metadata.json"
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        red = _gate_metadata(path)
        assert red.returncode != 0, "含凭据的报告必须红:\n" + red.stdout


# ───────────────────────── FR-753-T03 注入即红适配器 ─────────────────────────
def _adapter_top_level_import(tmp: Path):
    """GATE 3 顶层导入一致性：重定向 ROOT 到临时 backend，注入 from .. 违规。"""
    mod = _load_mod("qc_gate_import_753", ROOT / "tests/test_import_style_742.py")
    backend = tmp / "backend"
    target = backend / "bad_service.py"
    old = mod.BACKEND
    try:
        _write(target, "def f():\n    from ..periods import resample  # 越界!\n")
        mod.BACKEND = str(backend)
        with pytest.raises(AssertionError):
            mod.test_no_out_of_range_relative_import()
        _write(target, "# clean\ndef f():\n    return 1\n")
        mod.test_no_out_of_range_relative_import()
    finally:
        mod.BACKEND = old


def _adapter_no_self_mock(tmp: Path):
    """GATE 4 反 self-mock：注入 patch.object(service, '_load') 到临时被测文件。"""
    mod = _load_mod("qc_gate_selfmock_753", ROOT / "tests/test_no_self_mock_742.py")
    target = tmp / "tests/test_service_load_paths.py"
    old = mod.ROOT
    try:
        _write(target, 'from unittest.mock import patch\npatch.object(service, "_load_frame")\n')
        mod.ROOT = str(tmp)
        with pytest.raises(AssertionError):
            mod.test_frames_test_does_not_mock_itself()
        _write(target, 'dsm.get_kline_data  # 只 mock 外部边界\n')
        mod.test_frames_test_does_not_mock_itself()
    finally:
        mod.ROOT = old


def _adapter_pattern_mount(tmp: Path):
    """GATE 1 形态标注接线：移除 charts.js 的 attachPatternLayer 调用即红。"""
    mod = _load_mod("qc_gate_mount_753", ROOT / "tests/test_pattern_mount_core.py")
    charts = _read("frontend/js/charts.js")
    detail = _read("frontend/js/app-logic/detail.js")
    target = tmp / "frontend/js/charts.js"
    old = mod.BASE
    try:
        _write(target, charts.replace("attachPatternLayer(", "removedLayer("))
        _write(tmp / "frontend/js/app-logic/detail.js", detail)
        mod.BASE = str(tmp)
        with pytest.raises(AssertionError):
            mod.test_kline_actually_triggers_pattern_layer()
        _write(target, charts)
        mod.test_kline_actually_triggers_pattern_layer()
    finally:
        mod.BASE = old


def _adapter_frames_real_path(tmp: Path):
    """GATE 2 frames 真实加载：注入越界导入样本，真实检测函数必须命中。"""
    mod = _load_mod("qc_gate_import_753b", ROOT / "tests/test_import_style_742.py")
    bad = tmp / "frames_service.py"
    _write(bad, "def build():\n    from ..periods import resample\n")
    hits = mod._scan_paths([str(bad)])
    assert any("from ..periods" in h[2] for h in hits), "frames 越界导入未被检出"
    _write(bad, "def build():\n    from .periods import resample  # 合法同级\n")
    assert mod._scan_paths([str(bad)]) == [], "恢复后不应仍有命中"


def _adapter_diff_cov(tmp: Path):
    """GATE 5 增量覆盖率：未覆盖行红 / 已覆盖行绿（复用 T01 的真实脚本）。"""
    cov = {"files": {"backend/demo.py": {"executed_lines": [1, 2, 3]}}}
    cov_path = tmp / "coverage.json"
    cov_path.write_text(json.dumps(cov), encoding="utf-8")
    diff_path = tmp / "changes.diff"

    def gate(line: int):
        _write(diff_path, "diff --git a/backend/demo.py b/backend/demo.py\n"
                          "--- a/backend/demo.py\n+++ b/backend/demo.py\n"
                          f"@@ -1,0 +{line},1 @@\n+demo = {line}\n")
        return _run([PY, "scripts/check_diff_coverage.py", "--cov", str(cov_path),
                     "--diff-file", str(diff_path), "--gate"])

    assert gate(99).returncode != 0
    assert gate(2).returncode == 0


def _adapter_metadata_gate(tmp: Path):
    """GATE 6 报告 metadata：删字段红 / 补齐绿。"""
    payload = _metadata_payload()
    with _repo_workdir("meta-adapter") as work:
        path = work / "qa-metadata.json"
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        broken = dict(payload)
        broken.pop("RUN_ID")
        path.write_text(json.dumps(broken, ensure_ascii=False), encoding="utf-8")
        assert _gate_metadata(path).returncode != 0
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        assert _gate_metadata(path).returncode == 0


def _adapter_no_lookahead(tmp: Path):
    """GATE 7 无未来函数：注入「依赖未来数据」的 compute_events → 真实门禁断言失败。"""
    mod = _load_mod("qc_gate_nolook_753", ROOT / "tests/test_pattern_no_lookahead.py")
    original = mod.engine.compute_events

    def injected(df, ids):
        events = list(original(df, ids))
        # 违规：末根事件由「截断后不存在」的未来窗口决定
        events.append({"date": df.index[-1].strftime("%Y%m%d"),
                       "pattern_id": "injected_future", "direction": 1})
        return events

    try:
        mod.engine.compute_events = injected
        with pytest.raises(AssertionError):
            mod.test_no_lookahead_on_truncation(0.55)
    finally:
        mod.engine.compute_events = original
    mod.test_no_lookahead_on_truncation(0.55)


def _adapter_pattern_oracle(tmp: Path):
    """GATE 8 口径对拍：翻转 ours 方向 → 与 oracle 不一致率 > 0 即红。"""
    mod = _load_mod("qc_gate_oracle_753", ROOT / "tests/test_pattern_oracle.py")
    original = mod.engine.compute_arrays

    def injected(df, ids):
        out = original(df, ids)
        return {k: (-v) for k, v in out.items()}

    try:
        mod.engine.compute_arrays = injected
        with pytest.raises(AssertionError):
            mod.test_core_pattern_matches_oracle("morningstar", "CDL_MORNINGSTAR")
    finally:
        mod.engine.compute_arrays = original
    mod.test_core_pattern_matches_oracle("morningstar", "CDL_MORNINGSTAR")


def _adapter_five_dim_c1(tmp: Path):
    """GATE 9 五维 C1：移除已接入域的前端路径字面量 → C1 从 pass 降级。"""
    mod = _load_mod("qc_gate_c1_753", ROOT / "scripts/five_dim_audit.py")
    original = mod._frontend_paths
    try:
        mod._frontend_paths = lambda: set()
        result = mod.check_c1_frontend_reach()
        assert result["status"] != "pass", "注入漏接后 C1 不应仍 pass"
    finally:
        mod._frontend_paths = original
    assert mod.check_c1_frontend_reach()["status"] == "pass", "恢复后 C1 应 pass"


def _adapter_dist_sync(tmp: Path):
    """GATE 10 dist-sync：在临时 git 仓库复刻 gate-dist-sync.sh 的逐字节比对命令。"""
    target = tmp / "frontend/dist/index.html"
    _write(target, "<html>clean</html>")
    for cmd in (["git", "init", "-q"], ["git", "add", "."],
                ["git", "-c", "user.email=q@local", "-c", "user.name=q", "commit", "-qm", "init"]):
        r = _run(cmd, cwd=tmp)
        assert r.returncode == 0, r.stderr
    check = ["git", "diff", "--exit-code", "--", "frontend/dist/index.html"]
    assert _run(check, cwd=tmp).returncode == 0, "干净态应绿"
    _write(target, "<html>injected</html>")
    assert _run(check, cwd=tmp).returncode != 0, "注入改动后逐字节比对应红"
    _write(target, "<html>clean</html>")
    assert _run(check, cwd=tmp).returncode == 0, "恢复后应绿"


GATE_CASES = {
    "01-pattern-mount": _adapter_pattern_mount,
    "02-frames-real-path": _adapter_frames_real_path,
    "03-top-level-import": _adapter_top_level_import,
    "04-no-self-mock": _adapter_no_self_mock,
    "05-diff-coverage": _adapter_diff_cov,
    "06-metadata": _adapter_metadata_gate,
    "07-no-lookahead": _adapter_no_lookahead,
    "08-pattern-oracle": _adapter_pattern_oracle,
    "09-five-dim-c1": _adapter_five_dim_c1,
    "10-dist-sync": _adapter_dist_sync,
}


@pytest.mark.parametrize("gate_id", sorted(GATE_CASES))
def test_gate_inject_red_restore_green(gate_id: str, tmp_path: Path):
    """每条门禁：注入违规 → 目标门禁非 0/断言失败 → 恢复 → 通过。"""
    GATE_CASES[gate_id](tmp_path)


def test_gate_audit_doc_records_at_least_7_gates():
    """③GATE-AUDIT.md 更新为 ≥7 道，含注入方式与日期。"""
    txt = _read("docs/GATE-AUDIT.md")
    for token in ("FR-753-T03", "no-lookahead", "pattern-oracle", "C1", "dist-sync", "2026-"):
        assert token in txt, f"GATE-AUDIT.md 缺少 {token}"
    assert txt.count("注入") >= 7, "注入方式登记不足 7 道"


# ───────────────────────── FR-753-T04/T05/T06 ─────────────────────────
def test_t04_e2e_env_verdict_configured():
    ci = _read(".github/workflows/ci.yml")
    for token in ("BROWSER_OK=1", "ENV_FAIL", "PRODUCT_FAIL", "--no-sandbox", "health"):
        assert token in ci, f"CI e2e 缺少 {token}"
    assert "continue-on-error: true" in ci, "不得改 CI 阻塞开关"


def test_t05_win_env_xfail_registry():
    conf = _read("tests/conftest.py")
    assert "WIN-ENV" in conf and "pytest_collection_modifyitems" in conf
    doc = ROOT / "docs/07_testing/local-known-failures.md"
    assert doc.is_file(), "本地已知失败清单缺失"
    txt = doc.read_text(encoding="utf-8", errors="replace")
    for token in ("test_seed_extract_strategy", "test_seed_run_publishes_and_is_idempotent",
                  "test_no_pinggu_leftover_in_active_sources",
                  "test_tc_1_7_api_accepts_conservative_profile"):
        assert token in txt, f"清单缺少 {token}"


def test_t06_flaky_report_alignment(tmp_path: Path):
    """flaky-report.json 字段与 T02 对齐（SW_BUILD/RUN_ID）。"""
    assert "pytest-rerunfailures" in _read("requirements-dev.in")
    assert "flaky-report.json" in _read(".github/workflows/ci.yml")
    conf = _load_mod("qc_conftest_probe_753", ROOT / "tests/conftest.py")
    out = tmp_path / "flaky-report.json"
    conf._qc_write_flaky_report(str(out))
    data = json.loads(out.read_text(encoding="utf-8"))
    for key in ("SW_BUILD", "RUN_ID"):
        assert data.get(key), f"flaky-report 缺少/空 {key}"
    assert data["RUN_ID"] == conf._qc_run_id(), "RUN_ID 与 T02 非单一来源"
    assert data["SW_BUILD"] == conf._qc_sw_build(), "SW_BUILD 与 T02 非单一来源"
