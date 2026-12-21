#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FR-755-O02 部署清单/回滚资产一致性 + qc-service.sh 版本化 — 先红后绿判据 (TC-755-O-03/04)。

只读校验脚本对真实临时 git 仓库 + 清单/health JSON 夹具实跑, 不连网、不触碰远端。
"""
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "verify_deploy_manifest.py")
QC_SERVICE = os.path.join(ROOT, "scripts", "qc-service.sh")


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True, check=True)


def _make_repo(tmp_path, app_version="7.55.0"):
    repo = tmp_path / "repo"
    (repo / "backend").mkdir(parents=True)
    (repo / "backend" / "main_new.py").write_text(
        f'APP_VERSION = "{app_version}"\n', encoding="utf-8")
    _git(repo, "init", "-q")
    _git(repo, "add", ".")
    _git(repo, "-c", "user.email=t@example.com", "-c", "user.name=t",
         "commit", "-q", "-m", "init")
    head = _git(repo, "rev-parse", "HEAD").stdout.strip()
    return repo, head


def _write_json(path, obj):
    path.write_text(json.dumps(obj), encoding="utf-8")
    return path


def _run(args):
    return subprocess.run([sys.executable, SCRIPT, *args],
                          capture_output=True, text=True)


def _fixture(tmp_path, git_commit, version="7.55.0", health_version=None):
    repo, head = _make_repo(tmp_path, app_version=version)
    manifest = _write_json(tmp_path / "DEPLOY_MANIFEST.json", {
        "app": "quant-calendar", "component": "dev",
        "version": version, "git_commit": git_commit,
    })
    health = _write_json(tmp_path / "health.json", {
        "status": "ok", "version": health_version or version,
    })
    return repo, head, manifest, health


def test_verify_consistent_exit_0(tmp_path):
    repo, head, manifest, health = _fixture(tmp_path, git_commit="PLACEHOLDER")
    # 用真实 HEAD 重写清单
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["git_commit"] = head
    manifest.write_text(json.dumps(data), encoding="utf-8")
    r = _run(["--manifest", str(manifest), "--repo", str(repo),
              "--health-json", str(health)])
    assert r.returncode == 0, f"三者一致应退出 0:\n{r.stdout}\n{r.stderr}"
    assert "CONSISTENT" in r.stdout
    assert head[:12] in r.stdout


def test_verify_git_commit_mismatch_exit_nonzero(tmp_path):
    repo, head, manifest, health = _fixture(tmp_path, git_commit="0" * 40)
    r = _run(["--manifest", str(manifest), "--repo", str(repo),
              "--health-json", str(health)])
    assert r.returncode != 0, "git_commit 与 HEAD 不一致必须非 0"
    assert "INCONSISTENT" in r.stdout
    assert "git_commit" in r.stdout or "HEAD" in r.stdout


def test_verify_health_version_mismatch_exit_nonzero(tmp_path):
    repo, head, manifest, health = _fixture(tmp_path, git_commit="x", health_version="7.54.0")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["git_commit"] = head
    manifest.write_text(json.dumps(data), encoding="utf-8")
    r = _run(["--manifest", str(manifest), "--repo", str(repo),
              "--health-json", str(health)])
    assert r.returncode != 0, "health version 与 APP_VERSION/清单不一致必须非 0"
    assert "version" in r.stdout.lower()


def test_verify_missing_manifest_reports_clear_failure(tmp_path):
    repo, head, manifest, health = _fixture(tmp_path, git_commit="x")
    missing = tmp_path / "no_such_manifest.json"
    r = _run(["--manifest", str(missing), "--repo", str(repo),
              "--health-json", str(health)])
    assert r.returncode != 0
    assert "FAIL" in r.stdout and "不存在" in r.stdout


def test_verify_missing_health_source_reports_clear_failure(tmp_path):
    repo, head, manifest, health = _fixture(tmp_path, git_commit="x")
    r = _run(["--manifest", str(manifest), "--repo", str(repo),
              "--health-json", str(tmp_path / "no_health.json")])
    assert r.returncode != 0
    assert "FAIL" in r.stdout and "health" in r.stdout.lower()


def test_qc_service_script_versioned_and_syntax_ok():
    """判据②: qc-service.sh 在仓库可见且有版本号 (入库版本化)。"""
    assert os.path.isfile(QC_SERVICE), "缺少 scripts/qc-service.sh"
    src = open(QC_SERVICE, encoding="utf-8").read()
    m = re.search(r'QC_SERVICE_VERSION="(\d+\.\d+\.\d+)"', src)
    assert m, "qc-service.sh 缺少版本号常量"
    assert "start" in src and "stop" in src and "restart" in src and "status" in src
    bash = shutil.which("bash")
    if bash:
        syntax = subprocess.run([bash, "-n", QC_SERVICE], capture_output=True, text=True)
        assert syntax.returncode == 0, syntax.stderr
        ver = subprocess.run([bash, QC_SERVICE, "--version"], capture_output=True, text=True)
        assert ver.returncode == 0, ver.stderr
        assert m.group(1) in ver.stdout
