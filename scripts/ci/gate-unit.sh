#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
cd "$QC_CI_ROOT"

# v7.53 (FR-753-T02/T06): 报告输出路径单一来源，由本脚本唯一指定。
mkdir -p reports
export QC_QA_METADATA_JSON="${QC_QA_METADATA_JSON:-$QC_CI_ROOT/reports/qa-metadata.json}"
export QC_FLAKY_REPORT="${QC_FLAKY_REPORT:-$QC_CI_ROOT/reports/flaky-report.json}"
export QC_JUNIT_XML="${QC_JUNIT_XML:-$QC_CI_ROOT/reports/junit-unit.xml}"

# 本地 Windows venv 可能只有 python.exe（无 python3）；由调用方经 QC_PYTHON 指定。
if [ -n "${QC_PYTHON:-}" ] && [ -x "$QC_PYTHON" ]; then
  export PATH="$(dirname "$QC_PYTHON"):$PATH"
fi

qc_log "全量单测 + 总覆盖率 >= 40%"
bash scripts/ci/setup-test-data.sh

# v7.53 (FR-753-T06): 插件可用才加 --reruns，缺依赖时降级为「不重跑但仍产出 flaky 清单」。
RERUN_ARGS=""
if python -c 'import pytest_rerunfailures' >/dev/null 2>&1; then
  RERUN_ARGS="--reruns 1 --reruns-output=$QC_FLAKY_REPORT"
fi

python3 -m pytest tests/ -v --tb=short \
  --cov=backend --cov-report=term --cov-report=json:coverage.json \
  --cov-fail-under=40 -m "not e2e and not network" \
  --junitxml="$QC_JUNIT_XML" $RERUN_ARGS

# v7.53 (FR-753-T02): 报告 6 项 metadata 校验（sidecar JSON + junitxml 双写）。
bash scripts/ci/gate-report-metadata.sh "$QC_QA_METADATA_JSON" "$QC_JUNIT_XML"

# v7.53 (FR-753-T01): 增量覆盖率门禁接线（阈值单一来源 scripts/check_diff_coverage.py）。
# diff 单一来源：PR 用 GITHUB_BASE_REF，其它触发对比 HEAD（无 Python 变更行时天然通过）。
BASE="${GITHUB_BASE_REF:-}"
if [ -n "$BASE" ]; then
  git fetch origin "$BASE" --depth=1 || true
  git diff -U0 --no-color "origin/$BASE" > changes.diff
else
  git diff -U0 --no-color HEAD > changes.diff
fi
python scripts/check_diff_coverage.py --cov coverage.json --diff-file changes.diff --gate \
  --json reports/diff-coverage.json

# 覆盖率百分比写入 CI 工件（step summary + 结构化 JSON 上传由 ci.yml 负责）。
if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  PCT="$(python -c 'import json;print(json.load(open("reports/diff-coverage.json"))["overall_pct"])' 2>/dev/null || echo n/a)"
  printf '增量覆盖率(新增/修改行): %s%%\n' "$PCT" >> "$GITHUB_STEP_SUMMARY"
fi
