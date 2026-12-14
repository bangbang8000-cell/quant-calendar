#!/usr/bin/env bash
# v7.40 (PRD Q01): 未来函数门禁 —— 截断重算必须与全量逐根一致。
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
cd "$QC_CI_ROOT"

qc_log "形态与结构：无未来函数（截断重算 diff = 0）"
python3 -m pytest tests/test_pattern_no_lookahead.py -q --no-header -p no:cacheprovider
echo "无未来函数：通过"
