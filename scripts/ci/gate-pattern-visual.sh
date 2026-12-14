#!/usr/bin/env bash
# v7.40 (PRD Q05): 视觉门禁 —— 形态标注层不得自造色值，必须走令牌（涨红跌绿）。
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
cd "$QC_CI_ROOT"

qc_log "视觉门禁：形态标注层色值"
fail=0

# 标注层代码块内（attachPatternEvents ~ ensurePatternPanel）不得出现裸 hex
block=$(sed -n '/v7.40 形态标注层/,/function renderKlineChart/p' frontend/js/charts.js)
if printf '%s' "$block" | grep -nE "#[0-9a-fA-F]{6}\b" | grep -v 'qc-allow-hardcode'; then
  echo "ERROR: 形态标注层出现裸色值，请改用 getThemeColors() 令牌" >&2
  fail=1
fi

# 涨跌色必须取自主题令牌
printf '%s' "$block" | grep -q 'colors.up' || { echo "ERROR: 未使用涨色令牌 colors.up" >&2; fail=1; }
printf '%s' "$block" | grep -q 'colors.down' || { echo "ERROR: 未使用跌色令牌 colors.down" >&2; fail=1; }

[ "$fail" -eq 0 ] || exit 1
echo "视觉门禁：通过"
