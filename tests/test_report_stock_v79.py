#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.9 五维护栏复检与五维分析报告测试 (FR-7.9-1/2)"""
import os
import sys

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(ROOT, 'backend'))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))

import numpy as np
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import five_dim_audit
from report_stock import (analyze_events, analyze_fundamental, analyze_moneyflow,
                          analyze_sector, analyze_technical, build_report, render_html)


def _bars(n=80, drift=0.4, seed=7):
    rng = np.random.default_rng(seed)
    close = 20 + np.linspace(0, drift * n, n) + rng.normal(0, 0.3, n)
    out = []
    for i in range(n):
        c = float(close[i])
        out.append({"date": f"2026-{(i // 28) + 1:02d}-{(i % 28) + 1:02d}",
                    "open": round(c * 0.995, 2), "high": round(c * 1.02, 2),
                    "low": round(c * 0.98, 2), "close": round(c, 2),
                    "volume": float(rng.uniform(1e6, 2e6))})
    return out


# ─── 分维分析 ────────────────────────────────────────────────

def test_technical_uptrend_scores_above_neutral():
    got = analyze_technical(_bars())
    assert got["score"] is not None and got["score"] > 50
    assert got["indicators"]["ma20"] is not None
    assert got["reasons"]


def test_technical_downtrend_scores_below_neutral():
    got = analyze_technical(_bars(drift=-0.5))
    assert got["score"] < 50


def test_technical_insufficient_bars_is_unknown():
    got = analyze_technical(_bars(n=10))
    assert got["score"] is None
    assert "不足" in got["reasons"][0]


def test_moneyflow_needs_enough_samples():
    bars = _bars(n=30)
    assert analyze_moneyflow([], bars)["score"] is None
    assert analyze_moneyflow([1e7] * 2, bars)["score"] is None
    strong = analyze_moneyflow([5e7] * 5, bars)
    assert strong["score"] is not None and strong["score"] > 50
    outflow = analyze_moneyflow([-5e7] * 5, bars)
    assert outflow["score"] < 50


def test_fundamental_ladder():
    assert analyze_fundamental({})["score"] is None
    cheap = analyze_fundamental({"pe": 15, "pb": 1.5})
    assert cheap["score"] > 50
    rich = analyze_fundamental({"pe": 80, "pb": 9})
    assert rich["score"] < 50
    loss = analyze_fundamental({"pe": -5})
    assert loss["score"] < 50


def test_sector_and_event_dimensions():
    assert analyze_sector(None)["score"] is None
    assert analyze_sector({"rank_pct": 90, "name": "半导体"})["score"] == 90
    assert analyze_events(None)["score"] is None
    good = analyze_events([{"sentiment": "利好"}, {"sentiment": "利好"}])
    assert good["score"] > 50 and good["veto"] is False
    bad = analyze_events([{"sentiment": "利空", "title": "公司被立案调查"}])
    assert bad["veto"] is True


# ─── 报告组装 ────────────────────────────────────────────────

def test_build_report_full_completeness():
    report = build_report("600000.SH", "浦发银行", "2026-11-18", _bars(),
                          flows=[1e7] * 5, basics={"pe": 12, "pb": 1.1},
                          sector={"rank_pct": 70, "name": "银行"},
                          events=[])
    assert report["data_completeness"] == 1.0
    assert report["missing_dimensions"] == []
    assert report["score"]["total_score"] > 0
    assert "综合评分" in report["conclusion"]["text"]


def test_build_report_marks_missing_dimensions():
    report = build_report("600000.SH", "", "2026-11-18", _bars())
    assert report["data_completeness"] < 1.0
    assert set(report["missing_dimensions"]) >= {"资金", "板块", "事件"}
    assert "缺" in report["conclusion"]["text"]


def test_build_report_veto_overrides_score():
    report = build_report("600000.SH", "X", "2026-11-18", _bars(), flows=[1e7] * 5,
                          basics={"pe": 10}, sector={"rank_pct": 80},
                          events=[{"sentiment": "利空", "title": "涉嫌重大违法"}])
    assert report["score"]["veto_flag"] is True
    assert report["score"]["total_score"] == -100


def test_all_dimensions_missing_is_not_zero_score():
    """全维缺数: 不给 0 分"回避"这种伪结论, 明确标数据不足"""
    report = build_report("600000.SH", "X", "2026-11-18", [])
    assert report["score"]["total_score"] is None
    assert report["score"]["level"] == "数据不足"
    assert "不给综合评分" in report["conclusion"]["text"]
    assert "—" in render_html(report)


def test_collect_facts_normalizes_compact_dates():
    """数据源面板日期为 YYYYMMDD 时也要能正常收敛(修复截断把行情滤空)"""
    import pandas as pd

    from api.v1.stock_report import collect_facts

    dates = ["20261028", "20261029", "20261030"]
    idx = pd.MultiIndex.from_tuples([(d, "600000.SH") for d in dates],
                                    names=["date", "symbol"])
    panel = pd.DataFrame({"close": [10.0, 10.2, 10.4], "volume": [1e6, 1e6, 1e6],
                          "pe": [12.0, 12.0, 12.0], "pb": [1.1, 1.1, 1.1],
                          "total_mv": [1e10, 1e10, 1e10],
                          "main_net_inflow": [1e7, 1e7, 1e7]}, index=idx)

    class _Portal:
        def get_panel(self, fields, start, end, universe=None, max_workers=None):
            return panel

    facts = collect_facts("600000.SH", date="2026-11-18", portal=_Portal())
    assert len(facts["bars"]) == 3
    assert facts["bars"][-1]["date"] == "2026-10-30"
    assert facts["basics"]["pe"] == 12.0
    assert len(facts["flows"]) == 3


def test_render_html_escapes_and_self_contained():
    report = build_report("600000.SH", "<script>alert(1)</script>", "2026-11-18", _bars())
    html = render_html(report)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html
    assert html.startswith("<!DOCTYPE html>")
    assert "http://" not in html and "https://" not in html  # 无外链资源
    assert "不构成任何投资建议" in html


# ─── API ──────────────────────────────────────────────────────

def _client():
    from api.v1.stock_report import router
    from auth import get_current_active_user
    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.dependency_overrides[get_current_active_user] = lambda: {"username": "tester_v79"}
    return TestClient(app)


def test_api_report_json_and_html(monkeypatch):
    from api.v1 import stock_report as mod
    fake = {"symbol": "600000.SH", "date": "2026-11-18", "bars": _bars(),
            "basics": {"pe": 12, "pb": 1.2}, "flows": [1e7] * 5}
    monkeypatch.setattr(mod, "collect_facts", lambda symbol, date=None, portal=None: fake)
    client = _client()
    r = client.get("/api/reports/stock/600000.SH")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["symbol"] == "600000.SH"
    assert body["score"]["dimensions"]["technical"]["score"] is not None
    html_resp = client.get("/api/reports/stock/600000.SH", params={"format": "html"})
    assert html_resp.status_code == 200
    assert "五维分析报告" in html_resp.text


def test_api_report_not_found(monkeypatch):
    from api.v1 import stock_report as mod

    def _boom(*a, **k):
        raise LookupError("无行情数据")
    monkeypatch.setattr(mod, "collect_facts", _boom)
    assert _client().get("/api/reports/stock/000001.SZ").status_code == 404


def test_api_report_requires_auth():
    from api.v1.stock_report import router
    app = FastAPI()
    app.include_router(router, prefix="/api")
    assert TestClient(app).get("/api/reports/stock/600000.SH").status_code in (401, 403)


# ─── 五维复检脚本 ─────────────────────────────────────────────

def test_five_dim_audit_flags_frontend_gap_honestly():
    """五维复检: 全维不得有 FAIL; C1 必须如实反映"前端是否真的接入了新域"

    演进:
      v7.9 的 C1 标记存在误报 —— "/execution/" 命中既有的 /api/strategies/execution/*,
           "/strategies/scores" 在后端并无此路由, 于是把 "0 个新域接入前端" 报成 1/5。
      v7.10 改为真实前缀, 真相是 v7.4~v7.10 新域均未被前端消费 → C1 FAIL(1/7), 如实挂着。
      v7.11 前端收口后 C1 应达 7/7; 本用例从"断言存在缺口"改为"断言缺口已闭合且检测能力仍在"
           —— 检测能力用伪造标记验证, 避免为了绿灯而把检查改瞎。
      v7.12 C1 由子串匹配改为「后端真实路由 × 前端路径字面量」结构化比对, 修掉
           "/score?date=" 被 v6.x 日历评分误命中的假绿; 自证改为"伪造域"与"空前端"两路。
      v7.52 FR-752-D01 域清单改自动发现(44 个已交付域 + 14 个逐条附因的 exclude);
           "待接入"仅允许出现在"待接入(已登记排除)"段落, 不再等于漏接。
           检测能力自证（伪造域/空前端）继续保留, 保证 C1 非恒绿。
    """
    audit = five_dim_audit.run_audit()
    fails = [r["id"] for r in audit["results"] if r["status"] == "fail"]
    assert not fails, f"五维护栏不应有 FAIL, 实际: {fails}"

    c1 = next(r for r in audit["results"] if r["id"] == "C1")
    assert c1["status"] == "pass", "C1 应已收口, 实际 %s: %s" % (c1["status"], c1["detail"])
    # 漏接/未交付一律不许出现；"待接入"只允许作为已登记排除的标签出现。
    assert "已交付但未接入" not in c1["detail"], "C1 仍报漏接: %s" % c1["detail"]
    assert "后端无对应路由" not in c1["detail"], "C1 仍有未交付域: %s" % c1["detail"]
    assert "待接入(已登记排除)" in c1["detail"], "C1 未逐条登记排除项: %s" % c1["detail"]
    total_domains = len(five_dim_audit.FRONTEND_DOMAINS)
    exclusions = five_dim_audit.DOMAIN_EXCLUSIONS
    assert exclusions and 0 < len(exclusions) <= five_dim_audit.MAX_DOMAIN_EXCLUSIONS
    assert set(exclusions) <= set(five_dim_audit.FRONTEND_DOMAINS), \
        "exclude 含未发现域，可能靠加排除项换绿"
    assert all(isinstance(reason, str) and reason.strip()
               for reason in exclusions.values()), "exclude 必须逐条附原因"
    expected_reached = total_domains - len(exclusions)
    assert expected_reached > 0
    assert f"前端已接入 {expected_reached}/{expected_reached} 个自动发现域" in c1["detail"], \
        "C1 分子/分母必须与自动发现域同源: %s" % c1["detail"]
    assert c1["value"] == 1.0
    assert audit["verdict"] == "PASS"

    # 检测能力自证 1: 伪造一个后端不存在的域 → 计为"后端无对应路由", 不得算作可达
    original = dict(five_dim_audit.FRONTEND_DOMAINS)
    try:
        five_dim_audit.FRONTEND_DOMAINS.clear()
        five_dim_audit.FRONTEND_DOMAINS["不存在的域"] = "/api/no-such-domain-xyz/"
        probe = five_dim_audit.check_c1_frontend_reach()
        assert probe["status"] == "fail", "C1 检测能力失效: 伪造缺口未被识别"
        assert "不存在的域" in probe["detail"]
    finally:
        five_dim_audit.FRONTEND_DOMAINS.clear()
        five_dim_audit.FRONTEND_DOMAINS.update(original)

    # 检测能力自证 2: 前端路径集合为空时, 全部域必须报"待接入"(C1 不能恒绿)
    orig_paths = five_dim_audit._frontend_paths
    try:
        five_dim_audit._frontend_paths = lambda: set()
        probe2 = five_dim_audit.check_c1_frontend_reach()
        assert probe2["status"] == "fail", "前端 0 调用时 C1 仍为绿: 检查已失效"
        assert "待接入" in probe2["detail"]
    finally:
        five_dim_audit._frontend_paths = orig_paths


def test_five_dim_audit_covers_all_dimensions():
    audit = five_dim_audit.run_audit()
    dims = {r["dim"] for r in audit["results"]}
    assert dims == {"A", "C", "E", "L", "O"}
    assert set(audit["scores"]) == {"A", "C", "E", "L", "O"}
