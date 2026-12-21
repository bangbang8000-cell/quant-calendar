#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FR-755-O03 运行噪声收敛与体积守住 — 先红后绿判据 (TC-755-O-05)。

- get_auto_config 缺文件: 单行 WARNING 无堆栈; JSON 损坏仍保留 exception
- Windows Proactor ConnectionResetError [WinError 10054] 回调: 事件循环/日志层过滤, 真实错误不受影响
- get_metrics() error_rate 只读结论: 仅统计 HTTP 5xx, 回调异常不计入
"""
import asyncio
import logging
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class _ListHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        self.records.append(record)


def _evaluator():
    from ai_eval import _history as H

    class _Ev(H.AIHistoryMixin):
        pass

    return _Ev()


def test_get_auto_config_missing_file_warning_no_stack(tmp_path, monkeypatch, caplog):
    import paths
    monkeypatch.setattr(paths, "AUTO_EVALUATE_CONFIG_FILE",
                        str(tmp_path / "auto_evaluate_config.json"))
    ev = _evaluator()
    with caplog.at_level(logging.DEBUG, logger="ai_eval._history"):
        cfg = ev.get_auto_config()
    assert cfg["enabled"] is False
    recs = [r for r in caplog.records if "自动评估配置" in r.getMessage()]
    assert recs, [r.getMessage() for r in caplog.records]
    assert recs[0].levelno == logging.WARNING, f"缺文件应为 WARNING, 实际 {recs[0].levelname}"
    assert recs[0].exc_info is None, "缺文件不得打印堆栈"


def test_get_auto_config_corrupt_file_keeps_exception(tmp_path, monkeypatch, caplog):
    import paths
    p = tmp_path / "auto_evaluate_config.json"
    p.write_text("{broken", encoding="utf-8")
    monkeypatch.setattr(paths, "AUTO_EVALUATE_CONFIG_FILE", str(p))
    ev = _evaluator()
    with caplog.at_level(logging.ERROR, logger="ai_eval._history"):
        cfg = ev.get_auto_config()
    assert cfg["enabled"] is False
    assert any(r.exc_info for r in caplog.records), "JSON 损坏仍应保留堆栈便于排障"


def test_ai_evaluation_history_missing_file_no_error(tmp_path, monkeypatch, caplog):
    import paths
    monkeypatch.setattr(paths, "DATA_DIR", str(tmp_path))
    ev = _evaluator()
    with caplog.at_level(logging.DEBUG, logger="ai_eval._history"):
        assert ev._load_history_for("guest") == []
    assert not [r for r in caplog.records if r.levelno >= logging.ERROR]


def test_proactor_noise_ignored_and_real_error_delegated():
    from reliability import loop_noise

    class _FakeLoop:
        def default_exception_handler(self, ctx):  # pragma: no cover - 不应走到
            raise AssertionError("噪声不应落到 default handler")

    prev = []

    def _prev(lp, ctx):
        prev.append(ctx)

    handler = loop_noise.make_loop_exception_handler(_prev)
    noise = {
        "message": "Exception in callback _ProactorBasePipeTransport._call_connection_lost(None)",
        "exception": ConnectionResetError(10054, "远程主机强迫关闭了一个现有的连接。"),
    }
    assert loop_noise.is_proactor_reset(noise, noise["exception"]) is True
    handler(_FakeLoop(), noise)
    assert not prev, "Proactor 噪声不应进入真实错误处理"

    real = {"message": "Task exception was never retrieved", "exception": ValueError("real")}
    assert loop_noise.is_proactor_reset(real, real["exception"]) is False
    handler(_FakeLoop(), real)
    assert prev == [real], "真实错误必须照常上报"


def test_proactor_logging_filter_drops_only_noise():
    from reliability.loop_noise import ProactorNoiseFilter
    lg = logging.getLogger("tests.loop_noise.755")
    lg.propagate = False
    lg.setLevel(logging.DEBUG)
    h = _ListHandler()
    h.addFilter(ProactorNoiseFilter())
    lg.addHandler(h)
    try:
        exc = ConnectionResetError(10054, "x")
        lg.error("Exception in callback _ProactorBasePipeTransport._call_connection_lost(None)",
                 exc_info=(ConnectionResetError, exc, None))
        lg.error("真实错误: 数据库写入失败")
    finally:
        lg.removeHandler(h)
    msgs = [r.getMessage() for r in h.records]
    assert len(msgs) == 1 and "真实错误" in msgs[0], msgs


def test_get_metrics_error_rate_excludes_callback_exception():
    """只读结论: get_metrics().error_rate 仅统计 HTTP 5xx; 事件循环回调异常不计入。"""
    from api.v1 import system
    from reliability import loop_noise

    system._request_times.clear()
    system._request_statuses.clear()
    loop = asyncio.new_event_loop()
    try:
        system.record_request(200, 12.0)
        loop_noise.install(loop)
        loop.call_exception_handler({
            "message": "Exception in callback _ProactorBasePipeTransport._call_connection_lost(None)",
            "exception": ConnectionResetError(10054, "reset"),
        })
        m = system.get_metrics()
        assert m["requests"] == 1
        assert m["error_rate"] == 0.0, "回调异常不得混入 HTTP error_rate"
    finally:
        loop_noise.reset(loop)
        loop.close()
        system._request_times.clear()
        system._request_statuses.clear()


def test_run_checks_installs_loop_noise_filter(monkeypatch):
    from reliability import checks, loop_noise
    called = []
    monkeypatch.setattr(loop_noise, "install",
                        lambda *a, **k: called.append(True) or {"loop": False, "handlers": 0})
    checks.run_checks()
    assert called, "启动自检必须安装运行噪声过滤 (生产入口 wiring)"
