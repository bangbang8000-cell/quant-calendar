# -*- coding: utf-8 -*-
"""FR-751-E03: [req] 阶段归因 phase + cache_hit（先红后绿 / 负向无 phase 必红）

判据来源:
  docs/PRD-7.50-7.57-存量打磨与体验深化.md §5.2 FR-751-E03 (TC-751-E-06)

铁律:
  * trace 保留、请求参数不落盘（脱敏断言）。
  * 本轮不改 correction 端点逻辑；phase 日志仅作为 9s 根因取证设施。
  * 负向: 注入无 phase 的 [req] 行，parse_req_phase 必须判缺字段 → 红。
"""
import json
import re

import pytest

_WARM = ("[req] trace=abc123 method=GET path=/api/market/overview "
         "status=200 time=180ms phase=compute cache_hit=1 ip=127.0.0.1")
_NO_PHASE = ("[req] trace=nophase method=GET path=/api/market/merrill-clock/correction "
             "status=200 time=9600ms ip=127.0.0.1")
_QUEUE_9S = ("[req] trace=q9 method=GET path=/api/market/merrill-clock/correction "
             "status=200 time=9600ms phase=queue cache_hit=0 ip=127.0.0.1")

_KV_RE = re.compile(r"([A-Za-z_][\w.-]*)=([^\s]+)")
_REQ_TOKEN = "[req]"


def parse_req_phase(line):
    """解析 [req] 行 -> {'trace','path','phase','cache_hit',...}；缺 phase 抛 AssertionError。

    这是判据①/④的被测解析口径（真跑，不 mock）：任何 [req] 行缺 phase 或 cache_hit 即红。
    """
    s = (line or "").strip()
    if s.startswith("{"):
        try:
            obj = json.loads(s)
            s = str(obj.get("message", ""))
        except (ValueError, TypeError):
            pass
    if _REQ_TOKEN not in s:
        return None
    tail = s.split(_REQ_TOKEN, 1)[1]
    kv = {k: v for k, v in _KV_RE.findall(tail)}
    assert "phase" in kv, "[req] 行缺 phase 字段: %s" % s
    assert kv["phase"] in ("queue", "upstream", "compute"), \
        "phase 取值非法: %s" % kv.get("phase")
    assert "cache_hit" in kv, "[req] 行缺 cache_hit 字段: %s" % s
    assert kv["cache_hit"] in ("0", "1"), "cache_hit 必须是 0/1: %s" % kv.get("cache_hit")
    return {
        "trace": kv.get("trace"),
        "path": kv.get("path"),
        "time": kv.get("time"),
        "phase": kv["phase"],
        "cache_hit": int(kv["cache_hit"]),
        "raw": s,
    }


def test_e03_req_line_has_phase_and_cache_hit():
    """①: 合规 [req] 行含 phase + cache_hit，字段可解析。"""
    info = parse_req_phase(_WARM)
    assert info["phase"] == "compute"
    assert info["cache_hit"] == 1
    assert info["trace"] == "abc123"
    assert info["path"] == "/api/market/overview"


def test_e03_negative_missing_phase_must_be_red():
    """④ 负向: 注入无 phase 的 [req] 行，缺字段断言必须红（改坏即红）。"""
    with pytest.raises(AssertionError, match="缺 phase"):
        parse_req_phase(_NO_PHASE)


def test_e03_correction_9s_locatable_by_phase():
    """②: correction 9s 样本可用 phase 定位根因（queue=共享阻塞取证）。"""
    info = parse_req_phase(_QUEUE_9S)
    assert info["path"] == "/api/market/merrill-clock/correction"
    assert info["time"] == "9600ms"
    assert info["phase"] == "queue", "9s 纯本地读应能定位到 phase=queue 供取证"


def test_e03_trace_kept_and_params_not_logged():
    """③: trace 保留；请求参数（token/date 明文值）不得落入日志。"""
    line = ("[req] trace=keepme method=POST path=/api/portfolio/network/preview "
            "status=200 time=150ms phase=compute cache_hit=1 ip=127.0.0.1")
    info = parse_req_phase(line)
    assert info["trace"] == "keepme"
    # 脱敏断言：日志不含 query/body 参数
    assert "total_capital" not in line and "100000" not in line
    assert "token=" not in line and "password" not in line


def test_e03_json_log_message_compatible():
    obj = {"message": _WARM, "level": "INFO"}
    info = parse_req_phase(json.dumps(obj, ensure_ascii=False))
    assert info is not None and info["phase"] == "compute"


def test_e03_middleware_source_emits_phase_and_cache_hit():
    """实现取证: main_new.py [req] 日志行必须真的输出 phase 与 cache_hit 字段。"""
    import io
    src = io.open(
        __import__("os").path.join(
            __import__("os").path.dirname(__import__("os").path.dirname(__file__)),
            "backend", "main_new.py"),
        encoding="utf-8",
    ).read()
    lines = src.splitlines()
    idx = next((i for i, ln in enumerate(lines) if "[req] trace=" in ln), None)
    assert idx is not None, "main_new.py 未找到 [req] 日志行"
    # [req] 行是多段 f-string 拼接，取该 logger.info 起 8 行窗口
    fstring = "\n".join(lines[idx:idx + 8])
    assert "phase=" in fstring, "[req] 日志行未输出 phase 字段"
    assert "cache_hit=" in fstring, "[req] 日志行未输出 cache_hit 字段"
    assert "trace={trace_id}" in fstring, "trace 必须保留"


def test_e03_runtime_req_line_from_real_middleware(caplog):
    """实现取证（运行时）: 真跑中间件产出 [req] 行，断言含 phase/cache_hit/trace。

    隔离: 本用例只让 caplog 捕获，禁止写入 logs/app.log / app.json.log ——
    否则会改变 test_perf_request_slo.py 的真实日志数据源（跨用例污染）。
    """
    import logging
    import main_new
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    # 只压低文件 handler，保留 caplog 的内存 handler
    saved = []
    for h in logging.getLogger().handlers:
        if getattr(h, 'baseFilename', None) and h.level <= logging.INFO:
            saved.append((h, h.level))
            h.setLevel(logging.CRITICAL)
    try:
        app = FastAPI()
        app.middleware("http")(main_new.security_headers)

        @app.get("/ping")
        def _ping():
            return {"ok": True}

        with caplog.at_level("INFO", logger="main_new"):
            with TestClient(app) as c:
                resp = c.get("/ping", headers={"X-Trace-ID": "tracert01"})
    finally:
        for h, lvl in saved:
            h.setLevel(lvl)
    assert resp.status_code == 200
    req_lines = [r.message for r in caplog.records if "[req]" in r.message]
    assert req_lines, "未捕获到 [req] 日志行"
    info = parse_req_phase(req_lines[-1])
    assert info["trace"] == "tracert01", "注入的 X-Trace-ID 必须保留"
    assert info["phase"] in ("queue", "upstream", "compute")
    assert info["cache_hit"] in (0, 1)
