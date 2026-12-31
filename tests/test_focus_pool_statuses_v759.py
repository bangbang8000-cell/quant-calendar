# -*- coding: utf-8 -*-
"""FR-759-U01: 重点跟踪批量入池状态端点（收敛 90+ API 扇出）

判据:
  * 单请求返回与单股 /api/focus/stock/{code}/pool 字段完全一致。
  * 公共数据（自选/新入池/持仓）只加载一次；去重、上限 200。
"""
import asyncio

import api.v1.focus as focus_api
import focus_list as fl
import focus_pool_history as fph


def _stub_deps(monkeypatch, calls):
    monkeypatch.setattr(fl, "today_str", lambda: "2026-11-03", raising=False)
    monkeypatch.setattr(fl, "load_watchlist_codes",
                        lambda u: (calls.__setitem__("wl", calls["wl"] + 1) or {"000001.SZ"}),
                        raising=False)
    monkeypatch.setattr(fl, "load_all_watchlist_codes", lambda: set(), raising=False)
    monkeypatch.setattr(fl, "load_new_pool_codes",
                        lambda d: (calls.__setitem__("np", calls["np"] + 1)
                                   or ["000001.SZ", "000002.SZ"]), raising=False)
    monkeypatch.setattr(fph, "load_pool_history",
                        lambda c: (calls.__setitem__("hist", calls["hist"] + 1)
                                   or {"first_appear": "2026-10-01"}), raising=False)
    monkeypatch.setattr(fph, "derive_pool_state",
                        lambda sources, hist: "current" if sources else "never", raising=False)
    monkeypatch.setattr(focus_api, "_load_holdings",
                        lambda u: (calls.__setitem__("hold", calls["hold"] + 1)
                                   or ["000001.SZ"]), raising=False)


def test_batch_pool_statuses_field_parity_and_single_public_load(monkeypatch):
    calls = {"wl": 0, "np": 0, "hist": 0, "hold": 0}
    _stub_deps(monkeypatch, calls)
    user = {"username": "admin"}
    codes = ["000001.SZ", "000002.SZ", "000003.SZ", "000001.SZ"]

    res = asyncio.run(focus_api.get_focus_pool_statuses(
        codes=",".join(codes), date="2026-11-03", user=user))
    assert res["success"] is True
    assert res["total"] == 3
    data = res["data"]
    assert data["000001.SZ"]["source"] == "both"
    assert data["000001.SZ"]["holding"] is True
    assert data["000002.SZ"]["source"] == "new_pool"
    assert data["000003.SZ"]["source"] == "none"
    assert calls == {"wl": 1, "np": 1, "hist": 3, "hold": 1}

    single = asyncio.run(focus_api.get_focus_stock_pool_status(
        "000001.SZ", date="2026-11-03", user=user))
    assert set(data["000001.SZ"]) == set(single["data"])
    for k in ("source", "sources", "pool_state", "holding", "pool_history"):
        assert data["000001.SZ"][k] == single["data"][k]


def test_batch_pool_statuses_registered_and_cap(monkeypatch):
    from route_paths_helper import api_paths
    assert "/api/focus/pool-statuses" in api_paths()

    calls = {"wl": 0, "np": 0, "hist": 0, "hold": 0}
    _stub_deps(monkeypatch, calls)
    codes = ["%06d.SZ" % i for i in range(250)]
    res = asyncio.run(focus_api.get_focus_pool_statuses(
        codes=",".join(codes), date="2026-11-03", user={"username": "admin"}))
    assert res["total"] == 200
    assert calls["wl"] == 1 and calls["np"] == 1 and calls["hold"] == 1
