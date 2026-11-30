#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.27 (FR-4): 调度时序、非交易日跳过、开盘前补齐 — 行为 + 源码守卫。"""
import os
from unittest.mock import patch

import pytest

import strategy_governance as gov
from scheduler import _helpers as H

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _state(*sids):
    return {sid: {"enabled": True} for sid in sids}


def test_nightly_friday_writes_next_trade_day():
    calls = []
    with patch("stock_calendar.is_trade_date_str", return_value=True), \
         patch("stock_calendar.next_trade_date_str", return_value="2026-11-30"), \
         patch.object(gov, "get_state", return_value=_state("multi_factor")), \
         patch.object(gov, "run_once", side_effect=lambda sid, as_of=None: calls.append((sid, as_of))):
        ok, executed, errors = H.run_strategy_once(mode="nightly", signal_date="2026-11-27")
    assert ok and executed == ["multi_factor"] and errors == []
    assert calls == [("multi_factor", "2026-11-27")], "夜间任务应以当日为信号日"


def test_non_trading_day_skips_without_failure():
    with patch("stock_calendar.is_trade_date_str", return_value=False), \
         patch.object(gov, "get_state") as get_state, \
         patch.object(gov, "run_once") as run:
        ok, executed, errors = H.run_strategy_once(mode="nightly", signal_date="2026-11-28")
    assert (ok, executed, errors) == (True, [], [])
    run.assert_not_called()
    get_state.assert_not_called()


def test_backfill_uses_prev_as_signal():
    calls = []
    with patch("stock_calendar.is_trade_date_str", return_value=True), \
         patch("stock_calendar.prev_trade_date_str", return_value="2026-11-27"), \
         patch.object(gov, "get_state", return_value=_state("multi_factor")), \
         patch.object(gov, "run_once_for_target",
                      side_effect=lambda sid, s, t, backfill=False: calls.append((sid, s, t, backfill))):
        ok, executed, errors = H.run_strategy_once(mode="backfill", target_date="2026-11-30")
    assert ok and executed == ["multi_factor"]
    assert calls == [("multi_factor", "2026-11-27", "2026-11-30", True)]


def test_variant_empty_matrix_is_warning_not_error():
    def boom(sid, as_of=None):
        raise ValueError("持仓矩阵为空")
    with patch("stock_calendar.is_trade_date_str", return_value=True), \
         patch.object(gov, "get_state", return_value=_state("my_variant")), \
         patch.object(gov, "_is_variant", return_value=True), \
         patch.object(gov, "run_once", side_effect=boom):
        ok, executed, errors = H.run_strategy_once(mode="nightly", signal_date="2026-11-27")
    assert ok is True and errors == [], "变体空矩阵不应把整批标记失败"


def test_main_strategy_failure_is_error():
    def boom(sid, as_of=None):
        raise RuntimeError("策略运行失败")
    with patch("stock_calendar.is_trade_date_str", return_value=True), \
         patch.object(gov, "get_state", return_value=_state("multi_factor")), \
         patch.object(gov, "_is_variant", return_value=False), \
         patch.object(gov, "run_once", side_effect=boom):
        ok, executed, errors = H.run_strategy_once(mode="nightly", signal_date="2026-11-27")
    assert ok is False and len(errors) == 1


def test_ensure_holdings_noop_when_own_data_exists():
    with patch("stock_calendar.is_trade_date_str", return_value=True), \
         patch.object(H, "has_own_holdings", return_value=True), \
         patch.object(H, "run_strategy_once") as run:
        res = H.ensure_holdings_for("2026-11-30")
    assert res["mode"] == "noop"
    run.assert_not_called()


def test_ensure_holdings_skipped_on_non_trading_day():
    with patch("stock_calendar.is_trade_date_str", return_value=False), \
         patch.object(H, "run_strategy_once") as run:
        res = H.ensure_holdings_for("2026-11-29")
    assert res["mode"] == "skipped"
    run.assert_not_called()


def test_ensure_holdings_backfills_when_missing():
    with patch("stock_calendar.is_trade_date_str", return_value=True), \
         patch("stock_calendar.prev_trade_date_str", return_value="2026-11-27"), \
         patch.object(H, "has_own_holdings", return_value=False), \
         patch.object(H, "run_strategy_once", return_value=(True, ["multi_factor"], [])) as run:
        res = H.ensure_holdings_for("2026-11-30")
    assert res["mode"] == "backfilled" and res["signal_date"] == "2026-11-27"
    assert res["ok"] is True
    run.assert_called_once()
    kwargs = run.call_args.kwargs
    assert kwargs.get("mode") == "backfill"


def test_ensure_holdings_failed_mode():
    with patch("stock_calendar.is_trade_date_str", return_value=True), \
         patch("stock_calendar.prev_trade_date_str", return_value="2026-11-27"), \
         patch.object(H, "has_own_holdings", return_value=False), \
         patch.object(H, "run_strategy_once", return_value=(False, [], [{"sid": "x", "error": "e"}])):
        res = H.ensure_holdings_for("2026-11-30")
    assert res["mode"] == "failed" and res["ok"] is False


def test_governance_run_once_for_target_source_guard():
    src = (open(os.path.join(ROOT, "backend", "strategy_governance.py"), encoding="utf-8").read())
    assert "def run_once_for_target(" in src
    assert 'out_dir = os.path.join(HOLDINGS_ROOT, target)' in src
    assert '"backfilled": bool(backfill)' in src
    # 原子写契约不变
    assert "os.replace(tmp_path, path)" in src


def test_scheduler_skips_non_trading_and_has_backfill_task():
    core = open(os.path.join(ROOT, "backend", "scheduler", "_core.py"), encoding="utf-8").read()
    tasks = open(os.path.join(ROOT, "backend", "scheduler", "_strategy_tasks.py"), encoding="utf-8").read()
    assert "async def strategy_run_task(" in tasks
    assert "async def strategy_backfill_task(" in tasks
    assert "非交易日(" in tasks and "跳过策略定期运行" in tasks
    assert "strategy_backfill_task()" in core, "启动时须注册开盘前补齐任务"
    assert "_alert_bell" in tasks, "0 行/补齐失败须进通知铃铛"


def test_package_reexports_single_source():
    """scheduler 包级 run_strategy_once 应来自 _helpers（单一实现）。"""
    import scheduler as sch
    assert sch.run_strategy_once.__module__ == "scheduler._helpers"
