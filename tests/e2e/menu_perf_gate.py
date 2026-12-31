#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""QuantCalendar 一/二级菜单逐页加载耗时实测（Playwright + 真实后端）。

口径：
- 从点击二级 tab（或 hash 导航）开始计时，到本次切页触发的所有 /api 与 /assets 请求
  全部结束，且主内容区不再处于 loading 骨架，记 `ready_ms`。
- 同时记录 `network_ms`（最后一个请求结束）、`api_count`、`slowest_api`、
  `chunk_count`、`loading_ms`（骨架消失时刻）。
- 每个菜单测两轮（warm），取第二轮为主值、第一轮为参考，避免首次 chunk 下载污染。
- 只读测量：不修改业务数据；切页自带 POST /api/analytics/page 埋点。

用法：
  python menu_perf_probe.py --base-url http://127.0.0.1:8000 --out baseline.json
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent.parent
NAV_CORE = ROOT / "frontend" / "js" / "nav-merge-core.js"


def load_nav():
    js = "const m=require(process.argv[1]); console.log(JSON.stringify(m.NEW_NAV));"
    out = subprocess.check_output(["node", "-e", js, str(NAV_CORE)], text=True)
    return json.loads(out)


def login(page, user, password):
    page.goto(os.environ.get("BASE_URL", "http://127.0.0.1:8000"), wait_until="domcontentloaded", timeout=30000)
    page.wait_for_selector(".login-box .login-btn", timeout=25000)
    page.fill('.login-box input[name="username"], .login-box input[type=text]', user)
    page.fill('.login-box input[name="password"], .login-box input[type=password]', password)
    page.locator(".login-box .login-btn:not(.login-guest-btn)").first.click()
    page.wait_for_function("() => !document.querySelector('.login-box')", timeout=25000)
    # 等首屏初始化请求收敛
    page.wait_for_timeout(2500)


def measure(page, primary, member):
    """切到指定二级菜单并采集耗时。"""
    target_page = member["page"]
    target_sub = member["sub"]
    key = member["key"]
    rec = {
        "primary": primary["key"],
        "primary_name": primary["name"],
        "member": key,
        "internal": f"{target_page}/{target_sub}",
        "via": "tab",
    }
    # 先切到该一级，保证二级 tab 渲染出来
    cur_primary = page.evaluate("() => { const h=location.hash.replace(/^#\\/?/,''); return h.split('/')[0]; }")
    if cur_primary != primary["key"]:
        page.evaluate("(k) => { location.hash = '#' + k; }", primary["key"])
        page.wait_for_timeout(600)

    # 构造点击/导航动作
    tab = page.locator(f'.qc-top-tab[data-tab-key="{key}"]')
    use_tab = tab.count() > 0
    if not use_tab:
        rec["via"] = "hash(more)"

    inflight = []
    t0 = None

    def on_request(req):
        if t0 is None:
            return
        u = req.url
        if "/api/" in u or "/assets/" in u:
            inflight.append({"url": u, "start": time.perf_counter() - t0, "end": None, "method": req.method})

    def on_finished(req):
        if t0 is None:
            return
        u = req.url
        if "/api/" in u or "/assets/" in u:
            for item in reversed(inflight):
                if item["url"] == u and item["end"] is None:
                    item["end"] = time.perf_counter() - t0
                    break

    def on_failed(req):
        on_finished(req)

    page.on("request", on_request)
    page.on("requestfinished", on_finished)
    page.on("requestfailed", on_failed)

    t0 = time.perf_counter()
    try:
        if use_tab:
            tab.first.click(timeout=3000)
        else:
            page.evaluate("(h) => { location.hash = h; }", f"#{primary['key']}/{key}")
    except Exception as e:
        rec["click_error"] = str(e)[:160]

    # 轮询直到：loading 骨架消失 + 核心请求无在途 + 500ms 无新核心请求
    # 排除后台轮询噪音（metrics/analytics/health），避免持续轮询导致假超时。
    noise = ("/api/system/metrics", "/api/analytics/", "/api/health")
    def core_items():
        return [x for x in inflight if not any(n in x["url"] for n in noise)]
    deadline = t0 + 15
    last_core = -1
    stable_since = None
    state = {}
    while time.perf_counter() < deadline:
        page.wait_for_timeout(120)
        core = core_items()
        pending = sum(1 for x in core if x["end"] is None)
        state = page.evaluate("""() => ({
          loading: document.querySelectorAll('.qc-state-panel[data-state="loading"], .qc-lazy-fallback, .qc-skeleton-table').length,
          hash: location.hash,
          textLen: (document.querySelector('.qc-workspace, .main-content, #app') || document.body).innerText.length,
        })""")
        key_sig = (len(core), pending, state["loading"])
        if key_sig == (last_core, 0, 0):
            if stable_since is None:
                stable_since = time.perf_counter()
            elif time.perf_counter() - stable_since >= 0.5:
                break
        else:
            stable_since = None
        last_core = len(core)
    else:
        rec["timeout"] = True

    total_s = time.perf_counter() - t0
    page.remove_listener("request", on_request)
    page.remove_listener("requestfinished", on_finished)
    page.remove_listener("requestfailed", on_failed)

    items = [x for x in inflight if x["end"] is not None]
    apis = [x for x in items if "/api/" in x["url"]]
    chunks = [x for x in items if "/assets/" in x["url"]]
    slowest = max(apis, key=lambda x: x["end"] - x["start"], default=None)
    rec.update({
        "ready_ms": int(total_s * 1000),
        "network_ms": int(max((x["end"] for x in items), default=0) * 1000),
        "api_count": len(apis),
        "chunk_count": len(chunks),
        "slowest_api": (slowest["url"].split("?")[0], int((slowest["end"] - slowest["start"]) * 1000)) if slowest else None,
        "apis": sorted([(x["url"].split("?")[0], int((x["end"] - x["start"]) * 1000)) for x in apis], key=lambda a: -a[1])[:8],
        "chunks": [x["url"].split("/")[-1] for x in chunks],
        "loading": state.get("loading"),
        "hash": state.get("hash"),
    })
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8000")
    ap.add_argument("--out", required=True)
    ap.add_argument("--user", default=os.environ.get("QC_USER", "admin"))
    ap.add_argument("--password", default=os.environ.get("QC_PASSWORD", "admin"))
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    os.environ["BASE_URL"] = args.base_url
    nav = load_nav()
    only = set(args.only.split(",")) if args.only else set()

    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        login(page, args.user, args.password)
        for rnd in range(args.rounds):
            for primary in nav:
                if only and primary["key"] not in only:
                    continue
                for member in primary["members"]:
                    rec = measure(page, primary, member)
                    rec["round"] = rnd + 1
                    results.append(rec)
                    print(f"[r{rnd+1}] {rec['primary_name']}/{rec['member']:<20} "
                          f"ready={rec['ready_ms']:>5}ms net={rec['network_ms']:>5}ms "
                          f"api={rec['api_count']:>2} chunk={rec['chunk_count']} "
                          f"slow={rec['slowest_api']}", flush=True)
        browser.close()
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    vals = sorted(r["ready_ms"] for r in results)
    import math
    p95 = vals[min(len(vals) - 1, math.ceil(0.95 * len(vals)) - 1)] if vals else 0
    mx = vals[-1] if vals else 0
    timeouts = sum(1 for r in results if r.get("timeout"))
    print("SUMMARY records=%d p95=%dms max=%dms timeouts=%d" % (len(results), p95, mx, timeouts))
    print("WROTE", args.out)
    expected = 39 * args.rounds
    if len(results) != expected or p95 > 2000 or mx > 3000 or timeouts:
        print("GATE=FAIL (require %d records, p95<=2000ms, max<=3000ms, timeouts=0)" % expected)
        sys.exit(1)
    print("GATE=PASS")


if __name__ == "__main__":
    main()
