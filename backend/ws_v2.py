#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V5.0.4 T-5.0.44: WS 行情 2.0 组件 (ws_v2.py)

- ConnectionManager: 多客户端订阅管理 (注册/注销/订阅读写/计数)
- compute_quote_delta: 增量计算 (仅返回变化的条目)
- build_frame / heartbeat_frame / should_heartbeat: 帧与心跳

纯函数/同步组件, 端点层 (api/v1/market_ws.py) 组合使用。
测试: tests/test_ws_v2.py。
"""


class ConnectionManager:
    """WS 连接注册表: conn_id → {user, subscription}。"""

    def __init__(self):
        self._conns = {}

    def register(self, conn_id, user):
        self._conns[conn_id] = {"user": user, "subscription": None}

    def unregister(self, conn_id):
        self._conns.pop(conn_id, None)

    def active_count(self):
        return len(self._conns)

    def user_of(self, conn_id):
        c = self._conns.get(conn_id)
        return c["user"] if c else None

    def set_subscription(self, conn_id, codes):
        c = self._conns.get(conn_id)
        if c:
            c["subscription"] = list(codes)

    def subscription_of(self, conn_id):
        c = self._conns.get(conn_id)
        return c["subscription"] if c else None

    def all_subscriptions(self):
        """全部活跃连接订阅的并集（保序去重）；共享行情层按并集拉取一次。"""
        out = []
        for c in self._conns.values():
            for code in (c.get("subscription") or []):
                if code not in out:
                    out.append(code)
        return out


def compute_quote_delta(prev_payload, new_payload):
    """增量: 返回 new_payload.data 中相对 prev_payload 变化的条目 (按 code 比较 price/volume)。

    prev_payload 为 None → 全部视为变化 (首帧快照)。
    """
    if prev_payload is None:
        return list((new_payload or {}).get("data") or [])
    prev_by_code = {}
    for item in (prev_payload.get("data") or []):
        prev_by_code[item.get("code")] = item
    delta = []
    for item in (new_payload.get("data") or []):
        code = item.get("code")
        prev = prev_by_code.get(code)
        if prev is None:
            delta.append(item)
            continue
        changed = (prev.get("price") != item.get("price") or
                   prev.get("volume") != item.get("volume"))
        if changed:
            delta.append(item)
    return delta


def build_frame(msg_type, data, full=False, delta=False):
    frame = {"type": msg_type, "data": data}
    if full:
        frame["full"] = True
    if delta:
        frame["delta"] = True
    return frame


def heartbeat_frame():
    return {"type": "ping"}


def error_frame(code, message):
    """v7.58 (FR-758-D01): 错误帧统一结构 — 前端必须展示 message，不得静默丢弃。"""
    return {"type": "error", "code": code or "error", "message": message or ""}


def build_quotes_frame(payload, seq, server_ts, quote_ts=None, push_interval_ms=5000,
                       stale=False):
    """v7.58 (FR-758-D01): quotes 帧 v3 — 每帧全量 (full=True, delta=False) + 时间戳/序号。

    lag_ms 由服务端计算 (server_ts - quote_ts)，前端不比较本机与服务器时钟。
    """
    p = payload or {}
    degraded = bool(p.get("degraded", False))
    st = bool(stale or degraded)
    lag = None
    if quote_ts is not None and server_ts is not None:
        try:
            lag = max(0, int(server_ts) - int(quote_ts))
        except (TypeError, ValueError):
            lag = None
    return {
        "type": "quotes",
        "seq": int(seq),
        "full": True,
        "delta": False,
        "server_ts": int(server_ts),
        "quote_ts": int(quote_ts) if quote_ts is not None else None,
        "lag_ms": lag,
        "push_interval_ms": int(push_interval_ms),
        "degraded": degraded,
        "stale": st,
        "reason": (p.get("reason") or "upstream_unreachable") if (degraded or st) else None,
        "data": list(p.get("data") or []),
    }


def should_heartbeat(elapsed, interval):
    """间隔 elapsed 秒是否应发心跳。interval<=0 → 禁用心跳。"""
    if not interval or interval <= 0:
        return False
    return elapsed >= interval
