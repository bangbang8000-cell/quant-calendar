# -*- coding: utf-8 -*-
"""v7.27 (FR-4): 策略夜间任务 / 开盘前补齐任务循环 — 覆盖 scheduler/_strategy_tasks.py

拆分到独立模块后，gate 15 原有测试集不再触达新代码（scheduler 包覆盖率一度跌到 29.10%）。
本文件复用 test_scheduler.py 的「循环桩」手法（替换模块内 asyncio/datetime），直接驱动
两个任务循环的主要分支：非交易日跳过、正常生成、0 行告警、异常、补齐 noop/skipped/
成功/失败/异常。真实等待与真实策略执行全部被替身截断，用例无外部副作用。
"""
import asyncio as aio
from datetime import datetime as real_dt
from types import SimpleNamespace

import pytest


class _Stub:
    """最小可运行桩：只提供任务循环依赖的 running / 记录 / 进度字段。"""

    running = True

    def __init__(self):
        self.records = []
        self.freshness = []
        self.alerts = []
        self.execution_progress = {}

    def _record_task_run(self, *args):
        self.records.append(args)

    def _record_freshness(self, *args, **kwargs):
        self.freshness.append((args, kwargs))

    def _alert_bell(self, title, content=""):
        self.alerts.append((title, content))

    def _refresh_after_strategy_run(self, day):
        return True, "reload ok"


def _patch_loop(monkeypatch, stub, now_tuple):
    """替换 _strategy_tasks 内的 asyncio/datetime，第二次 sleep 时退出循环。"""
    from scheduler import _strategy_tasks as T

    state = {"sleeps": 0}

    async def _sleep(_seconds):
        state["sleeps"] += 1
        if state["sleeps"] >= 2:
            stub.running = False

    class _FakeDT:
        @classmethod
        def now(cls):
            return real_dt(*now_tuple)

    monkeypatch.setattr(T, "asyncio", SimpleNamespace(sleep=_sleep, to_thread=aio.to_thread))
    monkeypatch.setattr(T, "datetime", _FakeDT)
    monkeypatch.setattr(T, "_cst_today", lambda: "2026-11-30")
    return T


@pytest.fixture()
def gov_state(monkeypatch):
    import strategy_governance as gov

    monkeypatch.setattr(gov, "get_state",
                        lambda: {"multi_factor": {"enabled": True, "schedule": "20:00"}})


# ─── 夜间任务 strategy_run_task ──────────────────────────────────────────────

def test_nightly_skips_non_trading_day(monkeypatch, gov_state):
    """非交易日：不执行、不记失败、不告警。"""
    stub = _Stub()
    T = _patch_loop(monkeypatch, stub, (2026, 11, 30, 21, 0))
    monkeypatch.setattr(T._m, "is_trading_day", lambda _d: False)
    aio.run(T.SchedulerStrategyTasksMixin.strategy_run_task(stub))
    assert stub.records == []
    assert stub.alerts == []
    assert stub.freshness == []


def test_nightly_success_records_and_freshness(monkeypatch, gov_state):
    """交易日正常生成：记录 ok、写 freshness、进度为 done。"""
    stub = _Stub()
    T = _patch_loop(monkeypatch, stub, (2026, 11, 30, 21, 0))
    monkeypatch.setattr(T._m, "is_trading_day", lambda _d: True)
    monkeypatch.setattr(T, "strategy_effective_date", lambda _d: "2026-12-01")
    monkeypatch.setattr(T, "count_holdings_rows", lambda _d: 5)
    monkeypatch.setattr(T._m, "run_strategy_once", lambda cb: (True, ["multi_factor"], []))

    aio.run(T.SchedulerStrategyTasksMixin.strategy_run_task(stub))

    assert stub.records, "应记录一次任务运行"
    name, ok, detail = stub.records[0]
    assert name == "strategy_run" and ok is True
    assert "2026-12-01" in detail and "持仓行数=5" in detail
    assert stub.freshness and stub.freshness[0][1]["latest_date"] == "2026-12-01"
    assert stub.freshness[0][1]["count"] == 5
    assert stub.execution_progress["phase"] == "done"
    assert stub.alerts == []


def test_nightly_zero_rows_alerts(monkeypatch, gov_state):
    """产出 0 行按失败处理并告警（FR-2 假成功防护）。"""
    stub = _Stub()
    T = _patch_loop(monkeypatch, stub, (2026, 11, 30, 21, 0))
    monkeypatch.setattr(T._m, "is_trading_day", lambda _d: True)
    monkeypatch.setattr(T, "strategy_effective_date", lambda _d: "2026-12-01")
    monkeypatch.setattr(T, "count_holdings_rows", lambda _d: 0)
    monkeypatch.setattr(T._m, "run_strategy_once", lambda cb: (True, ["multi_factor"], []))

    aio.run(T.SchedulerStrategyTasksMixin.strategy_run_task(stub))

    name, ok, detail = stub.records[0]
    assert name == "strategy_run" and ok is False
    assert "持仓0行" in detail
    assert stub.alerts and stub.alerts[0][0] == "策略夜间任务 0 行"
    assert stub.freshness == []


def test_nightly_run_error_recorded(monkeypatch, gov_state):
    """策略引擎抛错：记录失败、进度转 failed，不写 freshness。"""
    stub = _Stub()
    T = _patch_loop(monkeypatch, stub, (2026, 11, 30, 21, 0))
    monkeypatch.setattr(T._m, "is_trading_day", lambda _d: True)
    monkeypatch.setattr(T, "strategy_effective_date", lambda _d: "2026-12-01")

    def boom(_cb):
        raise RuntimeError("模拟引擎失败")

    monkeypatch.setattr(T._m, "run_strategy_once", boom)

    aio.run(T.SchedulerStrategyTasksMixin.strategy_run_task(stub))

    name, ok, detail = stub.records[0]
    assert name == "strategy_run" and ok is False
    assert "模拟引擎失败" in detail
    assert stub.execution_progress["phase"] == "failed"
    assert stub.freshness == []


# ─── 开盘前补齐 strategy_backfill_task ───────────────────────────────────────

def test_backfill_noop_does_not_record(monkeypatch):
    """已有自有持仓（noop）：不记录、不告警。"""
    stub = _Stub()
    T = _patch_loop(monkeypatch, stub, (2026, 11, 30, 9, 0))
    monkeypatch.setattr(T._m, "ensure_holdings_for", lambda _d: {"mode": "noop"})
    aio.run(T.SchedulerStrategyTasksMixin.strategy_backfill_task(stub))
    assert stub.records == []
    assert stub.alerts == []


def test_backfill_skipped_does_not_record(monkeypatch):
    """非交易日等 skipped：不记录、不告警。"""
    stub = _Stub()
    T = _patch_loop(monkeypatch, stub, (2026, 11, 30, 9, 0))
    monkeypatch.setattr(T._m, "ensure_holdings_for", lambda _d: {"mode": "skipped"})
    aio.run(T.SchedulerStrategyTasksMixin.strategy_backfill_task(stub))
    assert stub.records == []
    assert stub.alerts == []


def test_backfill_success_records_and_freshness(monkeypatch):
    """补齐成功：记录 ok、写 freshness（latest_date=当日）。"""
    stub = _Stub()
    T = _patch_loop(monkeypatch, stub, (2026, 11, 30, 9, 0))
    monkeypatch.setattr(T._m, "ensure_holdings_for", lambda _d: {
        "mode": "backfill", "ok": True, "signal_date": "2026-11-27",
        "executed": ["multi_factor"],
    })
    monkeypatch.setattr(T, "count_holdings_rows", lambda _d: 3)

    aio.run(T.SchedulerStrategyTasksMixin.strategy_backfill_task(stub))

    name, ok, detail = stub.records[0]
    assert name == "strategy_backfill" and ok is True
    assert "信号日 2026-11-27" in detail and "持仓行数=3" in detail
    assert stub.freshness and stub.freshness[0][1]["latest_date"] == "2026-11-30"
    assert stub.alerts == []


def test_backfill_failure_alerts(monkeypatch):
    """补齐失败：记录失败并告警。"""
    stub = _Stub()
    T = _patch_loop(monkeypatch, stub, (2026, 11, 30, 9, 0))
    monkeypatch.setattr(T._m, "ensure_holdings_for", lambda _d: {
        "mode": "backfill", "ok": False, "signal_date": "2026-11-27", "executed": [],
    })
    monkeypatch.setattr(T, "count_holdings_rows", lambda _d: 0)

    aio.run(T.SchedulerStrategyTasksMixin.strategy_backfill_task(stub))

    name, ok, detail = stub.records[0]
    assert name == "strategy_backfill" and ok is False
    assert stub.alerts and stub.alerts[0][0] == "开盘前补齐失败"
    assert stub.freshness == []


def test_backfill_exception_recorded(monkeypatch):
    """补齐过程抛异常：记录失败，按 600s 退避等待。"""
    stub = _Stub()
    T = _patch_loop(monkeypatch, stub, (2026, 11, 30, 9, 0))

    def boom(_d):
        raise RuntimeError("模拟补齐失败")

    monkeypatch.setattr(T._m, "ensure_holdings_for", boom)

    aio.run(T.SchedulerStrategyTasksMixin.strategy_backfill_task(stub))

    name, ok, detail = stub.records[0]
    assert name == "strategy_backfill" and ok is False
    assert "模拟补齐失败" in detail
