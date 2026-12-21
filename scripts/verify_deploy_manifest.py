#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FR-755-O02: 部署清单 / 仓库 HEAD / /api/health 版本 三方只读一致性校验。

只读: 不写任何文件、不发部署请求、不连接远端主机 (health 仅 HTTP GET 本地/给定 URL)。
用法:
  python scripts/verify_deploy_manifest.py \
      --manifest /path/DEPLOY_MANIFEST.json --repo /path/to/repo \
      [--health-json /path/api_health.json | --health-url http://127.0.0.1:8000/api/health]

判定 (三者一致):
  1) DEPLOY_MANIFEST.json.git_commit == git -C <repo> rev-parse HEAD
  2) DEPLOY_MANIFEST.json.version == backend/main_new.py::APP_VERSION == /api/health.version
退出码: 0 一致; 1 不一致; 2 输入缺失/无法读取 (明确结论)。
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request


def _read_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _git_head(repo):
    r = subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout or "git rev-parse HEAD 失败").strip())
    return r.stdout.strip()


def _read_app_version(repo):
    p = os.path.join(repo, "backend", "main_new.py")
    with open(p, "r", encoding="utf-8") as f:
        src = f.read()
    m = re.search(r'^APP_VERSION\s*=\s*"([^"]+)"', src, re.M)
    if not m:
        raise RuntimeError(f"未在 {p} 找到 APP_VERSION")
    return m.group(1)


def _fetch_health(url, timeout):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def verify(manifest_path, repo, health_json=None, health_url=None, timeout=3.0):
    """返回 (exit_code, 文本报告)。全程只读。"""
    lines = []

    def fail_input(msg):
        lines.append(f"[FAIL] {msg}")
        return 2, "\n".join(lines)

    if not os.path.isfile(manifest_path):
        return fail_input(f"部署清单不存在: {manifest_path}")
    try:
        manifest = _read_json(manifest_path)
    except Exception as e:
        return fail_input(f"部署清单解析失败: {manifest_path} ({e})")
    if not isinstance(manifest, dict):
        return fail_input(f"部署清单格式非法(非对象): {manifest_path}")

    try:
        head = _git_head(repo)
    except Exception as e:
        return fail_input(f"无法读取仓库 HEAD ({repo}): {e}")

    try:
        app_version = _read_app_version(repo)
    except Exception as e:
        return fail_input(f"无法读取仓库 APP_VERSION: {e}")

    if health_json:
        if not os.path.isfile(health_json):
            return fail_input(f"/api/health 快照不存在: {health_json}")
        try:
            health = _read_json(health_json)
        except Exception as e:
            return fail_input(f"/api/health 快照解析失败: {health_json} ({e})")
    else:
        url = health_url or "http://127.0.0.1:8000/api/health"
        try:
            health = _fetch_health(url, timeout)
        except Exception as e:
            return fail_input(f"无法获取 /api/health ({url}): {e}")

    manifest_commit = str(manifest.get("git_commit") or "")
    manifest_version = str(manifest.get("version") or "")
    health_version = str((health or {}).get("version") or "")

    head_ok = manifest_commit.lower() == head.lower()
    version_ok = bool(manifest_version) and manifest_version == app_version == health_version

    lines.append("== 部署一致性核对 (只读) ==")
    lines.append(f"repo HEAD            : {head}")
    lines.append(f"manifest.git_commit  : {manifest_commit or '(缺失)'}  "
                 f"[{'OK' if head_ok else 'FAIL'}]")
    lines.append(f"repo APP_VERSION     : {app_version}")
    lines.append(f"manifest.version     : {manifest_version or '(缺失)'}")
    lines.append(f"/api/health version  : {health_version or '(缺失)'}  "
                 f"[{'OK' if version_ok else 'FAIL'}]")

    if head_ok and version_ok:
        lines.append("CONSISTENT: git_commit ↔ HEAD ↔ 版本 (manifest/APP_VERSION/health) 三者一致")
        return 0, "\n".join(lines)

    reasons = []
    if not head_ok:
        reasons.append("git_commit 与仓库 HEAD 不一致")
    if not version_ok:
        reasons.append("version 不一致 (manifest.version / APP_VERSION / health.version)")
    lines.append("INCONSISTENT: " + "; ".join(reasons) + " — 请勿按清单认定线上版本")
    return 1, "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="部署清单/HEAD/health 三方只读一致性校验")
    ap.add_argument("--manifest", default="DEPLOY_MANIFEST.json",
                    help="DEPLOY_MANIFEST.json 路径")
    ap.add_argument("--repo", default=".",
                    help="代码仓库路径 (用于 git HEAD 与 APP_VERSION)")
    ap.add_argument("--health-json", default=None,
                    help="/api/health 响应快照 JSON (离线只读)")
    ap.add_argument("--health-url", default=None,
                    help="/api/health URL (默认本机 8000)")
    ap.add_argument("--timeout", type=float, default=3.0)
    args = ap.parse_args(argv)
    code, report = verify(args.manifest, args.repo, health_json=args.health_json,
                          health_url=args.health_url, timeout=args.timeout)
    print(report)
    return code


if __name__ == "__main__":
    sys.exit(main())
