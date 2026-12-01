#!/usr/bin/env bash
# v7.28 (PRD FR-7.28-A5 / 测试计划 §8.1): 日历容器硬编码门禁
# 禁止把"4 个策略"写死在解析层/共识分母/前端名称表; 唯一允许处 = backend/calendar_registry.py
# 例外: 行尾带 `gate-allow` 注释的显式兜底(例如接口不可达时的 4 项默认), 需人工评审。
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
cd "$QC_CI_ROOT"

qc_log "日历容器硬编码扫描"
violations=0

scan() {  # $1=说明; $2=grep 参数串(剩余参数原样传给 grep)
  local desc="$1"; shift
  local hits
  hits=$(grep -rn "$@" 2>/dev/null | grep -v 'gate-allow' | grep -v 'glossary\.' || true)
  if [ -n "$hits" ]; then
    printf 'VIOLATION: %s\n%s\n' "$desc" "$hits" >&2
    violations=$((violations + 1))
  fi
}

# 1) 共识分母不得写死 len(STRATEGY_CONFIG)
scan "共识分母写死 len(STRATEGY_CONFIG) — 应使用当日有效策略数" \
     --include='*.py' "len(STRATEGY_CONFIG)" backend

# 2) 解析/聚合层不得内置策略持仓文件名(应由注册表提供; 只匹配真实 .csv 字面量)
scan "解析/聚合层出现策略文件名硬编码 — 应走 calendar_registry" \
     -E "(多因子策略持仓|行业轮动策略持仓|指数增强策略持仓|资金流策略持仓)[^\"']*\.csv" \
     backend/data_parser.py backend/views_aggregator.py

# 3) 前端不得维护策略名称映射表(跳过 glossary 术语解释, 只查对象字面量键)
scan "前端出现策略名称映射表 — 应由 /api/calendar/strategies 驱动" \
     --include='*.js' -E "(multifactor|industry_rotation|money_flow)[[:space:]]*:[[:space:]]*[\"'](多因子|行业轮动|资金流)" \
     frontend/js

# 4) 策略筛选项不得写成数组常量
scan "策略筛选项被写死为数组常量 — 应初始化为 ref 并由接口填充" \
     --include='*.js' "strategyFilterOptions = \\[" frontend/js

# 5) 日历组件不得出现 4 策略名称硬编码数组
scan "前端出现 4 策略名称数组 — 应由接口驱动" \
     --include='*.js' "多因子策略', '行业轮动策略', '指数增强策略'" frontend/js

if [ "$violations" -gt 0 ]; then
  qc_fail "日历容器硬编码检查未通过: $violations 处违规 (唯一允许处 backend/calendar_registry.py)"
fi
qc_log "日历容器硬编码检查通过: 0 违规"
