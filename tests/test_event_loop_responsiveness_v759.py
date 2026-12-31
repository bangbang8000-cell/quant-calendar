# -*- coding: utf-8 -*-
"""FR-759-A01/A02: 事件循环响应性门禁（先红后绿）

背景（EVAL-v7.59 §2/§3）：
  单进程 uvicorn 上 54 个 async def 路由在事件循环中同步执行重计算/外部取数，
  任一慢端点会把全部并发请求一起卡住 10s 级；生产日志出现多个不同端点同毫秒齐慢。

两条门禁：
  1) 静态 AST 扫描：async def 路由中「无 await 且含同步重调用」必须全部改 to_thread
     或登记白名单（白名单仅允许纯本地毫秒读，且必须写明 FR 与理由）。
  2) 动态真实 uvicorn 回环：受控注入 600ms 同步耗时到 /api/dashboard 的下游函数，
     并发请求 dashboard 与 /api/health，health 延迟必须 < 200ms。
     不 mock 被测路由函数本身，仅注入可控下游耗时（"改坏即红"负向自检见
     TEST-PLAN TC-759-A-03）。
"""
import ast
import concurrent.futures
import socket
import threading
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
API_DIR = ROOT / "backend" / "api" / "v1"

# 白名单：仅允许纯本地毫秒读（须注明 FR 与理由）。禁止登记任何外部取数/重计算。
WHITELIST = {
    # (文件名, 函数名): 理由
    ("user_config.py", "get_my_config"): "FR-759-A01: 纯本地 JSON 配置读取，毫秒级，无外部 IO",
    ("user_config.py", "get_base_config"): "FR-759-A01: 纯本地 JSON 配置读取，毫秒级，无外部 IO",
    ("user_config.py", "get_config"): "FR-759-A01: 纯本地 JSON 配置读取，毫秒级，无外部 IO",
}

HEAVY_MARKERS = (
    "ttl_cache.cached", "cached_singleflight", "backend.query", "fetch_",
    "analyzer.", "get_overview", "walkforward", "run_scan", "load_",
    "requests.get", "requests.post", "urllib",
    # FR-759-A01 回归补充：短线/事件流外部取数与派生计算（get_auction 漏网教训）
    "auction.auction_bundle", "market_facts.build_facts", "verification.summarize",
    "weekly.industry_heat", "hot_rank.fetch_", "anomaly_notes.fetch_",
    "fuyao_event_provider.fetch_", "latest_session()", "build_topology",
    "build_facts", "build_pulse", "fetch_lhb", "fetch_flash",
)


def _sync_heavy_async_routes():
    """返回 (文件名, 行号, 函数名) 列表：async def 路由且无 await/to_thread 且含同步重调用。"""
    out = []
    for p in sorted(API_DIR.glob("*.py")):
        src = p.read_text(encoding="utf-8")
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.AsyncFunctionDef):
                continue
            decs = [
                d for d in node.decorator_list
                if isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute)
                and d.func.attr in ("get", "post", "put", "delete")
            ]
            if not decs:
                continue
            body = ast.get_source_segment(src, node) or ""
            if "await " in body or "to_thread" in body:
                continue
            if any(m in body for m in HEAVY_MARKERS):
                out.append((p.name, node.lineno, node.name))
    return out


def test_no_unregistered_sync_heavy_async_routes():
    """TC-759-A-01：同步重路由必须卸载或登记理由。"""
    found = _sync_heavy_async_routes()
    unregistered = [x for x in found if (x[0], x[2]) not in WHITELIST]
    assert not unregistered, (
        "发现 %d 个未登记的同步重 async 路由（可能阻塞事件循环）: %s"
        % (len(unregistered), unregistered[:20])
    )


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _get(url, timeout=5):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status, r.read()


def _start_app(app_mod):
    """启动真实 uvicorn 回环，返回 (base, server, thread)。"""
    import uvicorn
    port = _free_port()
    config = uvicorn.Config(app_mod.app, host="127.0.0.1", port=port,
                            log_level="error", lifespan="off")
    server = uvicorn.Server(config)
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}"
    for _ in range(40):
        try:
            if _get(base + "/api/health", timeout=1)[0] == 200:
                return base, server, t
        except Exception:
            time.sleep(0.05)
    server.should_exit = True
    t.join(timeout=3)
    pytest.fail("uvicorn 未能在 2s 内就绪")


def _stop_app(server, t):
    server.should_exit = True
    t.join(timeout=3)


def _login_token(base):
    import json
    body = json.dumps({"username": "admin", "password": "admin"}).encode("utf-8")
    req = urllib.request.Request(
        base + "/api/login", data=body,
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        data = json.loads(r.read().decode("utf-8"))["data"]
        return data if isinstance(data, str) else data["access_token"]


def _get_auth(url, token, timeout=5):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def test_event_loop_stays_responsive_under_sync_heavy_work(monkeypatch):
    """TC-759-A-02：真实 uvicorn 回环，下游 600ms 同步重活不得拖慢 /api/health。"""
    import dashboard_api  # 与 backend/api/v1/dashboard.py 的 `from dashboard_api import analyzer` 同一模块实例
    from backend import main_new as app_mod

    def _slow_downstream():
        time.sleep(0.6)
        return {"slow": True}

    monkeypatch.setattr(dashboard_api.analyzer, "get_overview", _slow_downstream)
    base, server, t = _start_app(app_mod)
    try:
        def call_dashboard():
            return _get(base + "/api/dashboard", timeout=5)

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            fut = ex.submit(call_dashboard)
            time.sleep(0.08)  # 确保 dashboard 已进入下游重活
            t0 = time.perf_counter()
            status, _ = _get(base + "/api/health", timeout=5)
            health_ms = (time.perf_counter() - t0) * 1000
            assert fut.result()[0] == 200
        assert status == 200
        assert health_ms < 200, (
            "事件循环被同步重活阻塞：/api/health 耗时 %.0fms >= 200ms" % health_ms
        )
    finally:
        _stop_app(server, t)


def test_auction_does_not_block_event_loop(monkeypatch):
    """TC-759-A-04：回归门禁 — /api/shortterm/auction 外部取数不得阻塞事件循环。"""
    import auction
    from backend import main_new as app_mod

    def _slow_downstream(**kwargs):
        time.sleep(0.6)
        return {'available': False, 'reason': 'injected'}

    monkeypatch.setattr(auction, 'auction_bundle', _slow_downstream)
    base, server, t = _start_app(app_mod)
    try:
        token = _login_token(base)

        def call_auction():
            return _get_auth(base + '/api/shortterm/auction', token, timeout=5)

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            fut = ex.submit(call_auction)
            time.sleep(0.08)
            t0 = time.perf_counter()
            status, _ = _get(base + '/api/health', timeout=5)
            health_ms = (time.perf_counter() - t0) * 1000
            assert fut.result()[0] == 200
        assert status == 200
        assert health_ms < 200, (
            "/api/shortterm/auction 阻塞事件循环：/api/health %.0fms >= 200ms" % health_ms
        )
    finally:
        _stop_app(server, t)
