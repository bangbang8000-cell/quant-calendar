#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FR-759-D05: /api/market/overview 过期后台刷新（stale-while-revalidate）

背景（2026-12-31 实测）：
  6 指数已并发取数，上游连接超时 5s；TTL 10s 到期后同步阻塞页面请求，
  实测 /api/market/overview 冷耗时 1.2s–5.2s，导致 39 页门禁单页超 3s。

口径（大师 2026-12-31 拍板）：
  - TTL 数值保持 10s 不变，数据源/降级文案/新鲜度契约其余部分不变；
  - 主缓存复用 backend/cache.py（namespace + data_version 单一来源）的
    cached_singleflight；SWR 的「上次值」也存于 cache.py 的 <key>:swr 槽，
    随 cache.clear() 一并失效，不自建独立缓存存储；
  - 首次冷加载（无旧值）仍同步单飞，避免返回空；
  - 过期但已有旧值时立即返回旧值并后台单飞刷新，刷新不阻塞页面请求；
  - 最坏新鲜度滞后 = 原 TTL + 一次刷新耗时（≤5s）。
"""
import logging
import threading

import cache as _cache

logger = logging.getLogger(__name__)

_MISSING = object()
_SWR_SUFFIX = ':swr'


class OverviewSWRCache:
    """短 TTL + 冷单飞 + 过期后台刷新，全部状态落在 cache.py 单一来源。"""

    def __init__(self, ttl_sec):
        self.ttl_sec = ttl_sec
        self._lock = threading.Lock()
        self._bg = set()

    def get(self, key, producer):
        """返回 (value, cache_hit, phase)。phase ∈ compute|stale|upstream|queue。"""
        swr_key = key + _SWR_SUFFIX
        value = _cache.get(key, default=_MISSING)
        if value is not _MISSING:
            return value, 1, 'compute'

        stale = _cache.get(swr_key, default=_MISSING)
        if stale is not _MISSING:
            with self._lock:
                start_bg = key not in self._bg
                if start_bg:
                    self._bg.add(key)
            if start_bg:
                threading.Thread(
                    target=self._bg_refresh, args=(key, swr_key, producer),
                    daemon=True, name='overview-swr-refresh',
                ).start()
            return stale, 1, 'stale'

        # 首次冷加载（或 cache.clear() 后）：同步单飞，复用 cache.py 既有语义
        value, hit, phase = _cache.cached_singleflight(key, self.ttl_sec, producer)
        _cache.set(swr_key, value, self.ttl_sec * 6)
        return value, int(hit), phase

    def _bg_refresh(self, key, swr_key, producer):
        try:
            value, _, _ = _cache.cached_singleflight(key, self.ttl_sec, producer)
            _cache.set(swr_key, value, self.ttl_sec * 6)
        except Exception as e:  # noqa: BLE001 — 后台失败保留上次值，下个请求可再次触发
            logger.warning('overview 后台刷新失败 key=%s: %s', key, e)
        finally:
            with self._lock:
                self._bg.discard(key)

    def clear(self):
        """测试隔离用：清后台标志（缓存本体由 cache.clear() 统一清除）。"""
        with self._lock:
            self._bg.clear()
