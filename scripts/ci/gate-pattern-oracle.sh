#!/usr/bin/env bash
# v7.40 (PRD Q02): 形态口径对拍 —— 核心 8 形态与 pandas-ta-classic 方向一致率 100%。
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
cd "$QC_CI_ROOT"

qc_log "形态口径对拍（TA-Lib vs pandas-ta-classic）"
python3 -m pytest tests/test_pattern_oracle.py -q --no-header -p no:cacheprovider
echo "口径对拍：通过"
