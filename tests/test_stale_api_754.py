#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FR-754-D01 数据新鲜度 API 消费闭环 — 先红后绿判据 (TC-754-D-01)。

纪律（PRD §6.1 铁律 6 / 坑 10）:
- 只 mock 外部边界: 数据目录 / 时钟 / 期望交易日来源；被测端点组装逻辑真跑。
- stale/as_of/reason 必须来自 reliability 中与 FR-750-O02 同源的单一契约，不在端点另造。
- 判据: ①10-20 数据 → API stale:true + as_of；②刷新前后同查询 true→false；③择时缺失空态。
"""
import asyncio
from datetime import date, datetime

import pytest

NOW = datetime(2026, 12, 18, 10, 0, 0)
QUERY_DATE = "2026-12-18"


@pytest.fixture
def fresh_env(monkeypatch, tmp_path):
    """外部边界注入: 隔离数据目录 + 固定时钟 + 固定期望交易日(2026-12-18/calendar)。"""
    import paths
    import db
    import reliability.freshness as f

    monkeypatch.setattr(paths, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(db, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(db, "DB_FILE", str(tmp_path / "app.db"))
    monkeypatch.setattr(f, "cst_now", lambda: NOW)
    monkeypatch.setattr(
        f, "expected_latest_with_source",
        lambda now=None, calendar=None: (date(2026, 12, 18), "calendar"),
    )
    db.init_db()
    return f


def _set_holdings(f, latest_date):
    """模拟数据管道写入最近数据日期（真实 freshness.record_update 落盘）。"""
    f.record_update("strategy_holdings", latest_date=latest_date, count=9,
                    detail="策略持仓矩阵", now=NOW)


# ── 判据①: 策略持仓最近数据 2026-10-20 → API 含 stale:true + as_of ──

def test_view_status_exposes_holdings_stale_contract(fresh_env):
    import api.v1.views as V

    _set_holdings(fresh_env, "2026-10-20")
    res = asyncio.run(V.view_status(QUERY_DATE))  # 端点组装真跑
    fr = res["freshness"]["holdings"]
    assert fr["stale"] is True, fr
    assert fr["as_of"] == "2026-10-20", fr
    assert fr["reason"] and "补数" in fr["reason"], fr
    # 向后兼容: 五分类既有字段一个不丢
    assert res["date"] == QUERY_DATE
    assert res["status"] in {"ok", "inherited", "not_generated", "empty", "failed", "non_trading_day"}
    assert isinstance(res["reason"], str)


def test_focus_results_exposes_same_holdings_contract(fresh_env):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    import api.v1.focus as FC

    _set_holdings(fresh_env, "2026-10-20")
    app = FastAPI()
    app.include_router(FC.router, prefix="/api")
    client = TestClient(app)
    r = client.get("/api/focus/results", params={"date": QUERY_DATE})
    assert r.status_code == 200, r.text
    fr = r.json()["data"]["freshness"]["holdings"]
    assert fr["stale"] is True, fr
    assert fr["as_of"] == "2026-10-20", fr
    assert fr["reason"], fr


# ── 判据②: 对拍 diff — 同一查询刷新前 stale:true → 刷新后 false ──

def test_refresh_diff_stale_true_to_false(fresh_env):
    import api.v1.views as V

    _set_holdings(fresh_env, "2026-10-20")
    before = asyncio.run(V.view_status(QUERY_DATE))
    _set_holdings(fresh_env, "2026-12-18")  # 模拟刷新补齐最近数据
    after = asyncio.run(V.view_status(QUERY_DATE))
    b = before["freshness"]["holdings"]
    a = after["freshness"]["holdings"]
    print(f"[754-D01 diff] query={QUERY_DATE} before={b} after={a}")
    assert (b["stale"], a["stale"]) == (True, False), (b, a)
    assert (b["as_of"], a["as_of"]) == ("2026-10-20", "2026-12-18"), (b, a)
    assert b["reason"] and a.get("reason") in (None, ""), (b, a)


# ── 判据③: 择时信号缺失 → 明确空态（不是静默空数据）──

def test_timing_signal_missing_has_explicit_empty_state(fresh_env):
    import api.v1.views as V

    # 不写 timing 资产记录 → 真实 status_summary 判 missing
    res = asyncio.run(V.view_status(QUERY_DATE))
    t = res["freshness"]["timing_signal"]
    assert t["empty"] is True, t
    assert t["code"] == "TIMING_SIGNAL_MISSING", t
    assert t["stale"] is True and t["as_of"] is None, t
    assert "择时" in (t["reason"] or ""), t


def test_timing_signal_present_clears_empty_state(fresh_env):
    import api.v1.views as V

    fresh_env.record_update("timing", now=NOW)  # age 资产: 刚更新 → fresh
    res = asyncio.run(V.view_status(QUERY_DATE))
    t = res["freshness"]["timing_signal"]
    assert t["empty"] is False and t["code"] is None, t
    assert t["stale"] is False, t
    assert t["as_of"], t


# ── 单一来源: 契约复用 FR-750-O02 的 stale_zombie_report ──

def test_contract_reuses_o02_zombie_report_reason(fresh_env):
    from reliability import heal

    _set_holdings(fresh_env, "2026-10-20")
    o02_reason = "自愈动作 reload_parser 已执行 (成功 1/1), 复检状态=stale, 需责任管道补数"
    cycle = {
        "still_details": [{
            "asset_id": "strategy_holdings", "latest_date": "2026-10-20",
            "pipeline": "策略持仓补数管道", "reason": o02_reason, "unresolved_streak": 3,
        }],
        "unresolved_streak": {"strategy_holdings": 3},
    }
    c = heal.stale_contract("strategy_holdings", cycle=cycle)
    assert c["stale"] is True and c["as_of"] == "2026-10-20", c
    assert c["reason"] == o02_reason, c  # 逐字复用 O02 产出，不另造 reason
