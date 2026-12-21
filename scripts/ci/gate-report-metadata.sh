#!/usr/bin/env bash
# v7.53 FR-753-T02: 报告 6 项 metadata 校验门禁。
# 用法: bash scripts/ci/gate-report-metadata.sh <sidecar.json> [junitxml]
# 退出码: 0=6 项齐全非空且无凭据; 1=任一判据不满足（打印 ERROR 明细）。
set -eu
# 自包含：不 source _lib.sh（不同环境下的 bash/sh 对 pipefail 支持不一，门禁须壳无关）。
QC_CI_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
qc_fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
cd "$QC_CI_ROOT"

REPORT="${1:-}"
JUNIT="${2:-}"
if [ -z "$REPORT" ] || [ ! -f "$REPORT" ]; then
  qc_fail "用法: gate-report-metadata.sh <sidecar.json> [junitxml]（报告不存在: ${REPORT:-空}）"
fi

PY=""
# 按文件系统选解释器：Linux/WSL 用 PATH 里的 python3（认 /mnt/<drive> 路径）；
# Windows 原生 bash 优先项目 venv 的 python.exe（认 D:/... 路径）。
if [ "$(uname -s 2>/dev/null || echo unknown)" = "Linux" ]; then
  CANDIDATES="$(command -v python3 || true) $(command -v python || true) $QC_CI_ROOT/.venv/Scripts/python.exe"
else
  CANDIDATES="$QC_CI_ROOT/.venv/Scripts/python.exe $QC_CI_ROOT/.venv/bin/python $(command -v python3 || true) $(command -v python || true)"
fi
for cand in $CANDIDATES; do
  if [ -n "$cand" ] && { [ -x "$cand" ] || command -v "$cand" >/dev/null 2>&1; }; then PY="$cand"; break; fi
done
[ -z "$PY" ] && qc_fail "找不到 Python 解释器"

"$PY" - "$REPORT" "$JUNIT" <<'PYEOF'
# -*- coding: utf-8 -*-
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

report = sys.argv[1]
junit = sys.argv[2] if len(sys.argv) > 2 else ""
KEYS = ("CASE_ID", "RUN_ID", "QA_PROJECT", "DUT", "LINK", "SW_BUILD")
MAX = 40
errors = []

try:
    with open(report, encoding="utf-8") as f:
        data = json.load(f)
except Exception as exc:
    print("ERROR: sidecar JSON 无法解析: %s" % exc)
    sys.exit(1)
if not isinstance(data, dict):
    print("ERROR: sidecar JSON 顶层必须是对象")
    sys.exit(1)

for key in KEYS:
    val = data.get(key)
    if not isinstance(val, str) or not val.strip():
        errors.append("缺字段或空值: %s" % key)
    elif len(val) > MAX:
        errors.append("字段超 %d 字符: %s (%d)" % (MAX, key, len(val)))

if data.get("QA_PROJECT") not in (None, "quant-calendar"):
    errors.append("QA_PROJECT 口径应为 quant-calendar")
run_id = data.get("RUN_ID") or ""
if not re.match(r"^[\w.-]+-\d{8}T\d{6}Z$", run_id):
    errors.append("RUN_ID 应为 <CI run id>-<UTC 时间戳>: %r" % run_id)
sw = data.get("SW_BUILD") or ""
if not re.match(r"^[0-9a-fA-F]{7,12}@\d+\.\d+\.\d+$", sw):
    errors.append("SW_BUILD 应为 <git HEAD 短哈希>@<APP_VERSION>: %r" % sw)
case_id = data.get("CASE_ID") or ""
if "::" not in case_id:
    errors.append("CASE_ID 应为 <测试文件>::<用例名>: %r" % case_id)

# ④ 报告全文禁写凭据：sidecar 全文 + junitxml 的 metadata properties 区。
# 不扫描 junitxml 的 system-out：测试输出可能合法包含占位 token（如 mock 用例），
# 扫全文会把测试夹具误判为凭据泄漏，制造假红；metadata 写入区才是本报告的可信面。
raw = open(report, encoding="utf-8", errors="replace").read()
if junit and os.path.isfile(junit):
    try:
        jroot = ET.parse(junit).getroot()
        raw += "\n" + "\n".join(
            (p.get("name") or "") + "=" + (p.get("value") or "")
            for p in jroot.iter("property"))
    except Exception:
        pass
SECRET_PATTERNS = (
    r"ghp_[A-Za-z0-9]{20,}",
    r"sk-[A-Za-z0-9]{20,}",
    r"Bearer\s+[A-Za-z0-9._\-]{16,}",
    r"(?i)(password|passwd|secret|api[_-]?key|access[_-]?token)\s*[:=]\s*[\"']?[A-Za-z0-9_/\-]{8,}",
)
for pattern in SECRET_PATTERNS:
    hit = re.search(pattern, raw)
    if hit:
        errors.append("报告疑似含凭据，命中规则 %s: %r" % (pattern, hit.group(0)[:24]))

# 双写校验：junitxml 至少一个用例含全部 6 项 property
if junit:
    if not os.path.isfile(junit):
        errors.append("junitxml 不存在: %s" % junit)
    else:
        try:
            root = ET.parse(junit).getroot()
            props = set()
            for tc in root.iter("testcase"):
                found = {p.get("name") for p in tc.iter("property")}
                props |= found & set(KEYS)
            missing = sorted(set(KEYS) - props)
            if missing:
                errors.append("junitxml properties 缺字段: %s" % ",".join(missing))
        except Exception as exc:
            errors.append("junitxml 解析失败: %s" % exc)

if errors:
    for err in errors:
        print("ERROR: %s" % err)
    print("gate-report-metadata: FAIL (%d 项)" % len(errors))
    sys.exit(1)
print("gate-report-metadata: PASS (%s)" % ",".join(KEYS))
PYEOF
