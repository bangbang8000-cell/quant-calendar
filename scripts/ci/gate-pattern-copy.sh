#!/usr/bin/env bash
# v7.40 (PRD Q04): 文案门禁 —— 禁止收益承诺与冒名同花顺 GS。
# 允许显式声明「非同花顺 GS」（我们的自研口径说明），只拦把功能称作官方 GS 的写法。
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
cd "$QC_CI_ROOT"

qc_log "文案门禁：形态/信号相关文案"
TARGETS=(
  backend/patterns backend/frames backend/strength backend/screen
  backend/api/v1/patterns.py backend/api/v1/frames.py
  backend/api/v1/strength.py backend/api/v1/research_lab.py
  frontend/js/charts.js
)

fail=0

# 1) 收益承诺类绝对化措辞
for pat in '保证收益' '必涨' '必跌' '稳赚' '稳赢' '包赚' '预测未来'; do
  if grep -rIn --include='*.py' --include='*.js' -e "$pat" "${TARGETS[@]}" 2>/dev/null; then
    echo "ERROR: 出现收益承诺措辞: $pat" >&2
    fail=1
  fi
done

# 2) 冒名同花顺 GS —— 允许否定式说明（「非同花顺 GS」「不是同花顺 GS」）
python3 - <<'PY' || fail=1
import re, sys, pathlib
targets = [
    "backend/patterns", "backend/frames", "backend/strength", "backend/screen",
]
files = []
for t in targets:
    p = pathlib.Path(t)
    if p.is_dir():
        files += [f for f in p.rglob("*") if f.suffix in (".py", ".js")]
files += [pathlib.Path(x) for x in (
    "backend/api/v1/patterns.py", "backend/api/v1/frames.py",
    "backend/api/v1/strength.py", "backend/api/v1/research_lab.py",
    "frontend/js/charts.js",
)]
bad = []
for f in files:
    if not f.exists():
        continue
    text = f.read_text(encoding="utf-8", errors="ignore")
    cleaned = re.sub(r"(非|不是|≠)\s*同花顺\s*GS", "", text)
    if re.search(r"同花顺\s*GS", cleaned):
        bad.append(str(f))
if bad:
    print("ERROR: 不得将本功能称作同花顺 GS（可写「非同花顺 GS」）: " + ", ".join(bad), file=sys.stderr)
    sys.exit(1)
PY

# 3) 自研口径说明必须存在（防止后续文案被改成暗示官方口径）
if ! grep -rIn '自研' backend/strength/turn.py backend/api/v1/strength.py >/dev/null 2>&1; then
  echo "ERROR: 趋势拐点信号必须标注「自研」口径" >&2
  fail=1
fi

[ "$fail" -eq 0 ] || exit 1
echo "文案门禁：通过"
