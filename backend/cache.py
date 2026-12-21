#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V5.0.7 (T-5.0.71): 两级缓存 (cache.py)

L1 内存 TTL 缓存 (threading-safe, LRU 上限逐出) + L2 磁盘持久缓存 (JSON 原子写) + 统一失效。

- get/set/delete/clear: 双写 L1+L2, 读先 L1 后 L2; TTL 逐级过期
- invalidate_by_namespace(ns): 统一失效指定命名空间 (如 "daily"/"weekly"/"factor")
- 数据版本联动 (5.1 血缘): mark_data_version/is_data_stale/invalidate_stale —
  记录某命名空间消费数据时的 lineage 最新批次 id, 数据刷新 (新批次) 后即视为 stale,
  invalidate_stale 清空该命名空间缓存, 保证"刷新后失效"语义。
- 零外部依赖; 损坏磁盘文件降级为空; 原子写复用 reliability.atomic。

语义边界:
- 磁盘缓存文件 data/cache.json 仅存可 JSON 序列化值; 超大对象不适用。
- TTL 为秒; ttl<=0 表示立即过期 (写入即失效)。
- 并发: L1 操作全程持锁; L2 读时容忍文件不存在/损坏。
"""
import json
import logging
import os
import threading
import time

import lineage
import paths
from reliability.atomic import atomic_write_json

# v7.16 FR-11: 缓存命名空间 → lineage 批次 kind 元组。
# 历史 bug: market_cache 用 ns='kline_daily', data_pipeline 记 lineage kind='kline',
# 两者不一致 → is_data_stale('kline_daily') 恒 False, 缓存血缘失效从未生效。
# 修复: 同时认两种 kind, 取 batch_id 字典序最大者(batch_id 含时间戳, 即最新);
# 保留原 kline_daily 契约 (既有测试/调用方照常工作)。
_LINEAGE_KINDS = {'kline_daily': ('kline_daily', 'kline')}


def _lineage_kinds(ns):
    return _LINEAGE_KINDS.get(ns, (ns,))


def _latest_batch_id(ns):
    """ns 对应所有 lineage kind 中的最新 batch_id (无则空串)。"""
    ids = []
    for kind in _lineage_kinds(ns):
        try:
            batches = lineage.get_batches(kind=kind, limit=1)
        except Exception as e:  # pragma: no cover
            logger.warning('cache lineage 读取失败 kind=%s: %s', kind, e)
            continue
        if batches and batches[0].get('batch_id'):
            ids.append(str(batches[0]['batch_id']))
    return max(ids) if ids else ''

logger = logging.getLogger(__name__)

CACHE_FILE = os.path.join(paths.DATA_DIR, "cache.json")
DEFAULT_TTL = 300        # 默认 5 分钟
MEM_MAX_ENTRIES = 1000   # L1 内存上限 (LRU 逐出)
_NS_SEP = ":"

_mem = {}     # key -> {"v": value, "exp": epoch_ts}
_order = []   # LRU: 最近访问在前
_lock = threading.RLock()


class CacheError(Exception):
    pass


def _now():
    return time.time()


def _touch(key):
    if key in _order:
        _order.remove(key)
    _order.insert(0, key)


def _drop(key):
    if key in _order:
        _order.remove(key)
    _mem.pop(key, None)


def _evict_locked():
    now = _now()
    expired = [k for k in _mem if _mem[k]["exp"] <= now]
    for k in expired:
        _drop(k)
    while len(_mem) > MEM_MAX_ENTRIES and _order:
        _drop(_order[-1])


def _read_disk():
    try:
        with open(CACHE_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _write_disk(obj):
    try:
        dirn = os.path.dirname(CACHE_FILE)
        if dirn and not os.path.isdir(dirn):
            os.makedirs(dirn, exist_ok=True)
        atomic_write_json(CACHE_FILE, obj)
    except Exception as e:  # pragma: no cover
        logger.warning("cache 磁盘写入失败: %s", e)


def get(key, default=None):
    now = _now()
    with _lock:
        item = _mem.get(key)
        if item is not None:
            if item["exp"] <= now:
                _drop(key)
            else:
                _touch(key)
                return item["v"]
    disk = _read_disk()
    entry = disk.get(key)
    if entry is None:
        return default
    if entry.get("exp", 0) <= now:
        disk.pop(key, None)
        _write_disk(disk)
        return default
    return entry.get("v", default)


def set(key, value, ttl=DEFAULT_TTL):
    exp = _now() + ttl
    with _lock:
        _mem[key] = {"v": value, "exp": exp}
        _touch(key)
        _evict_locked()
    disk = _read_disk()
    disk[key] = {"v": value, "exp": exp}
    _write_disk(disk)


def delete(key):
    with _lock:
        _drop(key)
    disk = _read_disk()
    if key in disk:
        disk.pop(key, None)
        _write_disk(disk)


def clear():
    with _lock:
        _mem.clear()
        _order.clear()
    with _flight_lock:
        _flights.clear()
    _write_disk({})


# ─── v7.51 FR-751-E01/E02: TTL + 单飞（single-flight）───────────────────────
# 复用本模块 get/set（L1+L2 + namespace/data_version 单一来源），只在其上叠加
# v7.3.2 已验证的"同 key 并发只算一次"模式（ttl_cache.cached 同构），不另起缓存底座。
_MISSING = object()
_flight_lock = threading.Lock()
_flights = {}     # key -> _Flight（计算中的任务）


class _Flight:
    __slots__ = ('event', 'value', 'error')

    def __init__(self):
        self.event = threading.Event()
        self.value = None
        self.error = None


def _singleflight_enabled():
    """负向测试开关：QC_751_NO_SINGLEFLIGHT=1 时关闭单飞（"改坏即红"取证用）。"""
    return os.getenv('QC_751_NO_SINGLEFLIGHT') != '1'


def cached_singleflight(key, ttl, producer):
    """取缓存或单飞计算 → (value, hit: bool, phase: str)。

    phase 口径（供 FR-751-E03 [req] 阶段归因）：
      - compute  : 命中缓存，纯本地读
      - upstream : 本请求主导外部取数
      - queue    : 等待其它请求的同 key 取数（共享阻塞取证）
    producer 抛异常不缓存，异常透传给调用方（由业务层降级）。
    """
    value = get(key, default=_MISSING)
    if value is not _MISSING:
        return value, True, 'compute'

    if not _singleflight_enabled():
        # 负向开关：无单飞 → 并发惊群（只用于证明护栏有效）
        value = producer()
        set(key, value, ttl)
        return value, False, 'upstream'

    with _flight_lock:
        flight = _flights.get(key)
        if flight is None:
            flight = _Flight()
            _flights[key] = flight
            leader = True
        else:
            leader = False

    if not leader:
        flight.event.wait(timeout=max(5.0, ttl))
        if flight.error is not None:
            raise flight.error
        return flight.value, False, 'queue'

    try:
        value = producer()
        set(key, value, ttl)
        flight.value = value
        return value, False, 'upstream'
    except Exception as exc:  # noqa: BLE001 — 失败也要唤醒等待者
        flight.error = exc
        raise
    finally:
        flight.event.set()
        with _flight_lock:
            _flights.pop(key, None)


def invalidate_by_namespace(ns):
    """统一失效: 清空指定命名空间前缀的所有缓存键 (L1+L2)。"""
    prefix = ns + _NS_SEP
    with _lock:
        for k in list(_mem.keys()):
            if k.startswith(prefix):
                _drop(k)
    disk = _read_disk()
    dirty = False
    for k in [k for k in disk if k.startswith(prefix)]:
        disk.pop(k, None)
        dirty = True
    if dirty:
        _write_disk(disk)


def _meta_get(ns):
    disk = _read_disk()
    return disk.get("__meta__", {}).get(ns)


def _meta_set(ns, value):
    disk = _read_disk()
    meta = disk.get("__meta__", {})
    meta[ns] = value
    disk["__meta__"] = meta
    _write_disk(disk)


def mark_data_version(ns):
    """记录命名空间当前消费的数据版本 = lineage 最新同 kind 批次 id。

    调用点: 缓存写入后 (或业务层加载数据后)。若 lineage 无该 kind 批次,
    记录为 None 并视为"未确认版本" (is_data_stale 返回 False, 避免误失效)。
    """
    latest = _latest_batch_id(ns)
    _meta_set(ns, latest)
    return latest


def is_data_stale(ns):
    """lineage 已有更新的批次 → True (数据已刷新, 缓存过期)。"""
    recorded = _meta_get(ns)
    if recorded is None:
        return False
    try:
        # v7.16 FR-11: 同时认 kline_daily/kline 两种 kind, 取最新批次比较
        current = _latest_batch_id(ns)
        return bool(current) and current != recorded
    except Exception:  # pragma: no cover
        return False


def invalidate_stale(ns):
    """刷新流程收口: 若数据已 stale, 清空命名空间缓存并返回 True。"""
    if is_data_stale(ns):
        invalidate_by_namespace(ns)
        return True
    return False
