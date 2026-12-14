#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""形态接口单测（v7.40 FR-PS-U01/X04 + 接口契约）。

不依赖网络：取数层用 monkeypatch 注入合成行情，接口行为可确定性验证。
"""

from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))

from api.v1 import patterns as patterns_api  # noqa: E402
from auth import create_access_token  # noqa: E402
from patterns import service  # noqa: E402


def _df(n: int = 260, seed: int = 3) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    close = 10 * np.exp(np.cumsum(rng.normal(0, 0.02, n)))
    open_ = np.concatenate([[close[0]], close[:-1]]) * (1 + rng.normal(0, 0.004, n))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.008, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.008, n)))
    idx = pd.date_range("2024-01-02", periods=n, freq="B")
    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close,
         "volume": rng.integers(1e5, 1e7, n).astype(float)},
        index=idx,
    )


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(service, "_load_frame", lambda code, period, limit: (_df().tail(limit), "mock"))
    monkeypatch.setattr(service, "data_version", lambda: "test-version")
    # 鉴权：令牌里的 sub 必须在 user_manager 中存在，否则 get_current_user 返回 None → 401
    import auth as auth_mod

    monkeypatch.setattr(
        auth_mod.user_manager, "get_user",
        lambda name: {"username": name, "enabled": True, "role": "user"},
    )
    service.invalidate()
    app = FastAPI()
    app.include_router(patterns_api.router, prefix="/api")
    with TestClient(app) as c:
        yield c
    service.invalidate()


def _auth() -> dict:
    return {"Authorization": "Bearer " + create_access_token({"sub": "alice", "role": "user"})}


def test_catalog_endpoint(client):
    """目录接口：61 项 + 默认 8 种。"""
    r = client.get("/api/market/patterns/catalog", headers=_auth())
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert len(body["data"]["items"]) == 61
    assert len(body["data"]["default_set"]) == 8
    assert {"id", "cn", "direction", "default", "abbr"} <= set(body["data"]["items"][0])


def test_single_pattern_endpoint(client):
    """单只接口：返回稀疏事件 + meta 全字段。"""
    r = client.get("/api/market/patterns/600519.SH?period=daily&limit=250&set=core", headers=_auth())
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert body["meta"]["degraded"] is False
    assert body["meta"]["data_version"] == "test-version"
    assert body["meta"]["source"] == "mock"
    assert isinstance(body["events"], list)
    if body["events"]:
        e = body["events"][0]
        assert {"date", "pattern_id", "direction", "ctx_level", "ctx", "abbr"} <= set(e)


def test_second_call_hits_cache(client):
    """TC-740-X-03：二次请求 cached=true。"""
    client.get("/api/market/patterns/000001.SZ?limit=200", headers=_auth())
    r2 = client.get("/api/market/patterns/000001.SZ?limit=200", headers=_auth())
    assert r2.json()["meta"]["cached"] is True


def test_invalid_period_rejected(client):
    r = client.get("/api/market/patterns/600519.SH?period=hourly", headers=_auth())
    assert r.status_code == 400


def test_batch_limit(client):
    codes = ",".join("0000%02d.SZ" % i for i in range(51))
    r = client.get("/api/market/patterns/batch?codes=%s" % codes, headers=_auth())
    assert r.status_code == 400


def test_batch_ok(client):
    r = client.get("/api/market/patterns/batch?codes=600519.SH,000001.SZ&limit=200", headers=_auth())
    assert r.status_code == 200
    items = r.json()["data"]["items"]
    assert [i["ts_code"] for i in items] == ["600519.SH", "000001.SZ"]


def test_degraded_on_data_failure(client, monkeypatch):
    """TC-740-X-04：取数失败必须 degraded=true + reason，不得返回裸空数组。"""
    def _boom(code, period, limit):
        raise LookupError("取不到行情数据: %s" % code)

    monkeypatch.setattr(service, "_load_frame", _boom)
    service.invalidate()
    r = client.get("/api/market/patterns/999999.SH?limit=200", headers=_auth())
    body = r.json()
    assert body["meta"]["degraded"] is True
    assert body["meta"]["reason"]
    assert body["events"] == []


def test_requires_auth(client):
    r = client.get("/api/market/patterns/600519.SH")
    assert r.status_code in (401, 403)
