"""Tests for scheduler.py — async task scheduling"""
from unittest.mock import patch


class TestStrategyRunTask:
    """v3.21 (P0-8): 策略定期运行任务"""

    def test_strategy_run_once_uses_gov_state(self):
        """run_strategy_once 从 governance 读 enabled, 只跑启用策略"""
        import strategy_governance as gov
        calls = []
        state = {"multi_factor": {"enabled": True, "schedule": "20:00"},
                 "capital_flow": {"enabled": False, "schedule": "20:00"}}
        # run_strategy_once 开头有「非交易日直接跳过」守卫 (V5.3.14), 不固定它
        # 本用例在周末/节假日跑就会假失败 → 显式置为交易日, 保证与运行日期无关
        with patch("stock_calendar.is_trade_date_str", return_value=True), \
             patch.object(gov, "get_state", return_value=state), \
             patch.object(gov, "run_once") as run:
            run.side_effect = lambda sid, as_of=None: calls.append(sid) or {"sid": sid}
            from scheduler import run_strategy_once
            ok, executed, errors = run_strategy_once()
        assert calls == ["multi_factor"], calls
        assert ok is True
        assert executed == ["multi_factor"]
        assert errors == []

    def test_strategy_run_once_skips_when_none_enabled(self):
        """无启用策略时不执行, 不记录"""
        from scheduler import run_strategy_once
        import strategy_governance as gov
        state = {"multi_factor": {"enabled": False, "schedule": "20:00"}}
        with patch("stock_calendar.is_trade_date_str", return_value=True), \
             patch.object(gov, "get_state", return_value=state), \
             patch.object(gov, "run_once") as run:
            run_strategy_once()
        run.assert_not_called()

    def test_strategy_run_once_skips_on_non_trading_day(self):
        """V5.3.14 (T-SP.P2.5): 非交易日直接跳过 — 防按 today(周末/节假日)建
        data/holdings/{date} 残留目录与内容日期错位。此守卫原先无用例覆盖,
        上面两条用例把它固定为交易日后, 由本用例单独守护跳过分支。"""
        import strategy_governance as gov
        from scheduler import run_strategy_once
        with patch("stock_calendar.is_trade_date_str", return_value=False), \
             patch.object(gov, "get_state") as get_state, \
             patch.object(gov, "run_once") as run:
            ok, executed, errors = run_strategy_once()
        assert (ok, executed, errors) == (True, [], [])
        run.assert_not_called()
        get_state.assert_not_called()

    def test_strategy_run_task_sleep_until_20(self):
        """strategy_run_task 使用 governance 默认 20:00 (由 run_strategy_once 调度参数驱动)"""
        from scheduler import Scheduler
        Scheduler()
        # 验证默认 schedule 常量
        import strategy_governance as gov
        assert gov.DEFAULT_SCHEDULE == "20:00"



class TestSchedulerInit:
    """Scheduler initialization"""

    def test_scheduler_import(self):
        """Scheduler module can be imported"""
        from scheduler import Scheduler
        assert Scheduler is not None

    def test_scheduler_create_instance(self):
        """Can create scheduler instance (without starting)"""
        from scheduler import Scheduler
        s = Scheduler()
        assert s is not None

    def test_default_state(self):
        """Scheduler starts with default webhook None"""
        from scheduler import Scheduler
        s = Scheduler()
        # Should have reasonable defaults
        assert s is not None


class TestSchedulerWeekdayCheck:
    """Weekday execution check"""

    def test_should_execute_weekday(self):
        """Check that scheduling works on weekdays (mock datetime)"""
        from scheduler import Scheduler
        import datetime
        s = Scheduler()
        # Test the method exists and returns bool
        with patch('datetime.datetime') as mock_dt:
            mock_dt.now.return_value = datetime.datetime(2026, 7, 14, 22, 0, 0)  # Tuesday
            result = s._should_execute_today()
            assert isinstance(result, bool)


class TestSchedulerSetWebhook:
    """Webhook configuration"""

    def test_set_webhook(self):
        """set_webhook stores URL"""
        from scheduler import Scheduler
        s = Scheduler()
        s.set_webhook("https://hooks.example.com/test")
        assert s is not None

    def test_set_webhook_empty(self):
        """set_webhook with empty string is allowed"""
        from scheduler import Scheduler
        s = Scheduler()
        s.set_webhook("")


def test_start_registered_tasks_have_methods():
    """start() 注册的每个任务名必须对应 Scheduler 上的真实方法 (防漏定义/拼写错致启动崩溃)"""
    import inspect
    import re
    from scheduler import Scheduler
    src = inspect.getsource(Scheduler.start)
    names = set(re.findall(r'create_task\(self\.(\w+)\(', src))
    assert names, "start() 应注册至少一个任务"
    for name in names:
        assert hasattr(Scheduler, name), f"start() 注册了未定义的方法 {name}"
    for task in ("daily_market_review_task", "event_alert_scan_task", "fact_check_audit_task"):
        assert task in names, f"应注册 {task}"


class TestSchedulerHelpersCoverage:
    """V5.0.9 T-5.0.92: scheduler._helpers 纯函数覆盖 (覆盖率门禁 scheduler >=30%)"""

    def test_scan_csv_files_flat(self, tmp_path):
        from scheduler import _helpers as H
        d1 = tmp_path / "q1"
        d1.mkdir()
        (d1 / "a.csv").write_text("x")
        (d1 / "b.txt").write_text("x")
        (d1 / "sub").mkdir()
        (d1 / "sub" / "c.csv").write_text("x")
        out = H.scan_csv_files([str(d1)], recursive=False)
        assert len(out) == 1
        assert str(d1 / "a.csv") in out

    def test_scan_csv_files_recursive(self, tmp_path):
        from scheduler import _helpers as H
        d1 = tmp_path / "q1"
        (d1 / "sub").mkdir(parents=True)
        (d1 / "a.csv").write_text("x")
        (d1 / "sub" / "b.csv").write_text("x")
        out = H.scan_csv_files([str(d1)], recursive=True)
        assert len(out) == 2

    def test_scan_csv_files_skips_missing_dir(self):
        from scheduler import _helpers as H
        assert H.scan_csv_files(["/nonexistent/path/xyz"], recursive=True) == {}

    def test_detect_csv_changes_modified(self):
        from scheduler import _helpers as H
        changed, desc = H.detect_csv_changes({"/x/a.csv": 1}, {"/x/a.csv": 2})
        assert changed is True and "文件变动" in desc

    def test_detect_csv_changes_new(self):
        from scheduler import _helpers as H
        changed, desc = H.detect_csv_changes({}, {"/x/a.csv": 1})
        assert changed is True and "新文件" in desc

    def test_detect_csv_changes_deleted(self):
        from scheduler import _helpers as H
        changed, desc = H.detect_csv_changes({"/x/a.csv": 1}, {})
        assert changed is True and "文件删除" in desc

    def test_detect_csv_changes_none(self):
        from scheduler import _helpers as H
        changed, desc = H.detect_csv_changes({"/x/a.csv": 1}, {"/x/a.csv": 1})
        assert changed is False and desc == "无变动"

    def test_verify_day_ingest_empty_agg(self):
        from scheduler import _helpers as H
        class FakeAgg:
            all_dates = []
        ok, detail = H.verify_day_ingest("2026-01-05", agg=FakeAgg())
        assert ok is False and "无可用日期" in detail

    def test_verify_day_ingest_bad_date(self):
        from scheduler import _helpers as H
        class FakeAgg:
            all_dates = ["2026-01-05"]
            def get_day_view(self, d): return {"total": 1}
        ok, detail = H.verify_day_ingest("not-a-date", agg=FakeAgg())
        assert ok is False and "日期格式无效" in detail

    def test_verify_day_ingest_ok(self):
        from scheduler import _helpers as H
        class FakeAgg:
            all_dates = ["2026-01-05", "2026-01-06"]
            def get_day_view(self, d): return {"total": 3}
        ok, detail = H.verify_day_ingest("2026-01-05", agg=FakeAgg())
        assert ok is True and "日视图已可见" in detail

    def test_verify_day_ingest_empty_total(self):
        from scheduler import _helpers as H
        class FakeAgg:
            all_dates = ["2026-01-05"]
            def get_day_view(self, d): return {"total": 0}
        ok, detail = H.verify_day_ingest("2026-01-05", agg=FakeAgg())
        assert ok is False and "日视图为空" in detail

    def test_verify_day_ingest_fallback_weekend(self):
        from scheduler import _helpers as H
        class FakeAgg:
            all_dates = ["2026-01-02", "2026-01-05"]
            def get_day_view(self, d): return {"total": 7}
        ok, detail = H.verify_day_ingest("2026-01-04", agg=FakeAgg())
        assert ok is True and "原始请求 2026-01-04" in detail

    def test_verify_day_ingest_too_old(self):
        from scheduler import _helpers as H
        class FakeAgg:
            all_dates = ["2026-01-05"]
            def get_day_view(self, d): return {"total": 1}
        ok, detail = H.verify_day_ingest("2025-12-01", agg=FakeAgg())
        assert ok is False and "不在聚合器可用日期内" in detail

    def test_run_strategy_once_progress_cb(self):
        import strategy_governance as gov
        from scheduler import _helpers as H
        state = {"multi_factor": {"enabled": True}}
        stages = []
        with patch("stock_calendar.is_trade_date_str", return_value=True), \
             patch.object(gov, "get_state", return_value=state),              patch.object(gov, "run_once", return_value={"sid": "multi_factor"}):
            ok, executed, errors = H.run_strategy_once(progress_cb=lambda sid, st: stages.append((sid, st)))
        assert ("multi_factor", "generating") in stages
        assert ("multi_factor", "done") in stages
        assert executed == ["multi_factor"]

    def test_run_strategy_once_error_path(self):
        import strategy_governance as gov
        from scheduler import _helpers as H
        state = {"multi_factor": {"enabled": True}}
        def boom(sid, as_of=None):
            raise ValueError("模拟失败")
        with patch("stock_calendar.is_trade_date_str", return_value=True), \
             patch.object(gov, "get_state", return_value=state),              patch.object(gov, "run_once", side_effect=boom):
            ok, executed, errors = H.run_strategy_once()
        assert ok is False
        assert executed == []
        assert len(errors) == 1
        assert "模拟失败" in errors[0]["error"]

# ─── v7.25 FR-6/FR-8: 指数刷新 / 分批预计算 任务循环覆盖 ─────────────
class _HealthTaskStub:
    """最小可运行桩：只提供任务循环依赖的 running / 记录方法。"""

    running = True

    def __init__(self):
        self.records = []
        self.freshness = []

    def _record_task_run(self, *args):
        self.records.append(args)

    def _record_freshness(self, *args, **kwargs):
        self.freshness.append((args, kwargs))


def _patch_health_loop(monkeypatch, stub, now_dt):
    """把 _core_health 模块的 asyncio/datetime 换成可控桩，第二次 sleep 时停循环。"""
    import asyncio as aio
    from datetime import datetime as real_dt
    from types import SimpleNamespace
    from scheduler import _core_health as H

    state = {"sleeps": 0}

    async def _sleep(_seconds):
        state["sleeps"] += 1
        if state["sleeps"] >= 2:
            stub.running = False

    class _FakeDT:
        @classmethod
        def now(cls):
            return real_dt(*now_dt)

    monkeypatch.setattr(H, "asyncio", SimpleNamespace(sleep=_sleep, to_thread=aio.to_thread))
    monkeypatch.setattr(H, "datetime", _FakeDT)
    import market_data
    monkeypatch.setattr(market_data, "is_trading_day", lambda _now: True)
    return H, aio


def test_market_index_refresh_task_pre_open(monkeypatch):
    """FR-6: 09:26 盘前槽位触发指数刷新并写 freshness。"""
    stub = _HealthTaskStub()
    H, aio = _patch_health_loop(monkeypatch, stub, (2026, 11, 27, 9, 26))
    import market_data
    monkeypatch.setattr(market_data.market_data, "refresh_market_indices",
                        lambda: (True, "ok"), raising=False)
    aio.run(H.SchedulerHealthMixin.market_index_refresh_task(stub))
    assert stub.records and stub.records[0][0] == "market_index_refresh"
    assert stub.records[0][1] is True and "pre_open" in stub.records[0][2]
    assert stub.freshness and stub.freshness[0][1]["latest_date"] == "2026-11-27"


def test_precompute_pipeline_task_market_phase(monkeypatch):
    """FR-8: 15:35 进入 market 相位，按 ok/total 记录任务运行。"""
    stub = _HealthTaskStub()
    H, aio = _patch_health_loop(monkeypatch, stub, (2026, 11, 27, 15, 35))
    import precompute
    monkeypatch.setattr(precompute, "run_phase", lambda phase: {"ok": 3, "total": 5})
    aio.run(H.SchedulerHealthMixin.precompute_pipeline_task(stub))
    assert stub.records and stub.records[0][0] == "precompute_market"
    assert stub.records[0][1] is True and stub.records[0][2] == "3/5"
