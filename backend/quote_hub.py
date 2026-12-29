#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实时行情共享层 (v7.58 FR-758-E01 / FR-758-D03)

- QuoteHub: 多连接共享一次上游抓取 (单飞 + TTL 节拍)，失败回 last-good 快照；
- RiseSpeedTracker: 服务端 60s 窗口自算 1 分钟涨速（不采信上游自带涨速字段）；
- 纯内存、线程安全；时钟 / 数据源可注入，便于确定性单测。
"""
import logging
import threading
import time
from datetime import datetime, timedelta, timezone

from realtime_quotes import RealtimeQuoteSource, degrade_reason

logger = logging.getLogger(__name__)

CST = timezone(timedelta(hours=8))
RISE_WINDOW_MS = 60000
RISE_TOLERANCE_MS = 5000
_MAX_SAMPLES = 240          # 5s 采样下约 20 分钟，足够覆盖 60s 窗口


class RiseSpeedTracker:
    """1 分钟涨速 = (P_t - P_{t-60s}) / P_{t-60s} * 100；不足 60s / 跨日 / 无基准 → None。"""

    def __init__(self, window_ms=RISE_WINDOW_MS, tolerance_ms=RISE_TOLERANCE_MS):
        self._window = int(window_ms)
        self._tol = int(tolerance_ms)
        self._samples = {}          # code -> [(ts_ms, price)]
        self._lock = threading.Lock()

    @staticmethod
    def _day(ts_ms):
        return datetime.fromtimestamp(ts_ms / 1000.0, tz=CST).strftime('%Y%m%d')

    def add(self, code, ts_ms, price):
        try:
            ts = int(ts_ms)
            p = float(price)
        except (TypeError, ValueError):
            return
        if not code or p <= 0 or ts <= 0:
            return
        with self._lock:
            arr = self._samples.setdefault(code, [])
            if arr and self._day(arr[-1][0]) != self._day(ts):
                arr.clear()                     # 跨日/新交易日 → 旧样本作废
            arr.append((ts, p))
            if len(arr) > _MAX_SAMPLES:
                del arr[:-_MAX_SAMPLES]

    def get(self, code, now_ms):
        try:
            now = int(now_ms)
        except (TypeError, ValueError):
            return None
        with self._lock:
            arr = list(self._samples.get(code) or [])
        if len(arr) < 2:
            return None
        day = self._day(now)
        today = [(ts, p) for ts, p in arr if self._day(ts) == day]
        if len(today) < 2:
            return None
        # 历史跨度不足 60s 不计算（进程刚启动/刚订阅的预热期）
        if now - today[0][0] < self._window:
            return None
        latest = today[-1]
        target = now - self._window
        best = None
        for ts, p in today:
            d = abs(ts - target)
            if d <= self._tol and (best is None or d < best[0]):
                best = (d, ts, p)
        if best is None:
            return None
        base_price = best[2]
        if base_price <= 0 or latest[0] <= best[1]:
            return None
        return round((latest[1] - base_price) / base_price * 100, 2)

    def ready_count(self, now_ms):
        with self._lock:
            codes = list(self._samples.keys())
        return sum(1 for c in codes if self.get(c, now_ms) is not None)

    def reset(self):
        with self._lock:
            self._samples.clear()


class QuoteHub:
    """共享抓取 + last-good 缓存。poll() 是唯一入口，线程安全。"""

    def __init__(self, clock=None, wall_clock=None, rise_tracker=None, ttl=5.0):
        self._clock = clock or time.monotonic
        self._wall = wall_clock or (lambda: int(time.time() * 1000))
        self._ttl = float(ttl)
        self._rise = rise_tracker or RiseSpeedTracker()
        self._lock = threading.Lock()
        self._cache = {}                # code -> 最近一次成功抓取的原始报价
        self._last_success = None       # {'quotes': {...}, 'quote_ts': ms|None}
        self._last_fetch_mono = None
        self._degraded = True
        self._stale = True
        self._reason = None
        self._fetch_count = 0
        self._fail_count = 0
        self._last_latency_ms = 0
        self._last_error = None

    def reset(self):
        with self._lock:
            self._cache = {}
            self._last_success = None
            self._last_fetch_mono = None
            self._degraded = True
            self._stale = True
            self._reason = None
            self._fetch_count = 0
            self._fail_count = 0
            self._last_latency_ms = 0
            self._last_error = None
            self._rise.reset()

    def snapshot(self, now_ms=None):
        now = self._wall() if now_ms is None else int(now_ms)
        with self._lock:
            return {
                'fetch_count': self._fetch_count,
                'fail_count': self._fail_count,
                'last_latency_ms': self._last_latency_ms,
                'last_error': self._last_error,
                'degraded': self._degraded,
                'stale': self._stale,
                'reason': self._reason,
                'cached_codes': len(self._cache),
                'rise_speed_ready_codes': self._rise.ready_count(now),
            }

    def poll(self, codes, source, ttl=None, now_ms=None):
        """返回 {quotes, rise_speed_by_code, degraded, stale, reason, quote_ts, server_ts}。"""
        codes = [c for c in dict.fromkeys(codes or []) if c]
        ttl = self._ttl if ttl is None else float(ttl)
        now = self._wall() if now_ms is None else int(now_ms)
        with self._lock:
            mono = self._clock()
            due = self._last_fetch_mono is None or (mono - self._last_fetch_mono) >= ttl
            if due and codes:
                self._last_fetch_mono = mono
                self._fetch_count += 1
                t0 = self._clock()
                try:
                    quotes_map, degraded = source.fetch_quotes(list(codes))
                except Exception as e:                      # fetch_quotes 自身不抛，纯防御
                    quotes_map, degraded = {}, True
                    self._last_error = str(e)
                self._last_latency_ms = int(max(0.0, self._clock() - t0) * 1000)
                if degraded or not quotes_map:
                    self._fail_count += 1
                    self._degraded = True
                    self._stale = True
                    self._reason = degrade_reason()
                else:
                    qts = None
                    clean = {}
                    for c, q in quotes_map.items():
                        if not isinstance(q, dict):
                            continue
                        clean[c] = dict(q)
                        ts = q.get('ts')
                        if isinstance(ts, (int, float)) and ts > 0:
                            qts = int(ts) if qts is None else max(qts, int(ts))
                            self._rise.add(c, int(ts), q.get('price'))
                        else:
                            self._rise.add(c, now, q.get('price'))
                    self._cache = clean
                    self._last_success = {'quotes': clean, 'quote_ts': qts}
                    self._degraded = False
                    self._stale = False
                    self._reason = None
            base = self._cache if self._last_success else {}
            out_quotes, rise = {}, {}
            for c in codes:
                q = base.get(c)
                if not q:
                    continue
                out_quotes[c] = q
                rise[c] = self._rise.get(c, now)
            quote_ts = self._last_success.get('quote_ts') if self._last_success else None
            return {
                'quotes': out_quotes,
                'rise_speed_by_code': rise,
                'degraded': bool(self._degraded),
                'stale': bool(self._stale or self._degraded),
                'reason': (self._reason or 'upstream_unreachable') if self._degraded else None,
                'quote_ts': quote_ts,
                'server_ts': now,
            }


_default_source = RealtimeQuoteSource


def default_source():
    return _default_source()
