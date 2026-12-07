#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.30 FR-4: 日历冻结集合（Frozen Calendar Sets）。

设计要点：
- 日集合 `data/calendar_sets/{YYYY-MM-DD}.json` 在生成后冻结；同日再次生成 revision+1，
  旧版本归档 `{date}.rev{n}.json`（审计可追溯）。
- 四集合口径唯一实现：new = curr − prev；current = curr ∩ prev；out = prev − curr；
  all = curr ∪ prev。差集永远基于全量集合，展示层另行分页。
- 周期（周/月/年）快照 `data/calendar_periods/{view}/{period}.json`，期末冻结不改写。
- 读侧优先冻结集合，缺失回退解析器（兼容期），并记录 `fallback_read`。
"""
import hashlib
import json
import logging
import os
from datetime import datetime, timedelta
from typing import Dict, Iterable, List, Optional

logger = logging.getLogger(__name__)

SCHEMA_VERSION = "1.0"
SETS_DIRNAME = "calendar_sets"
PERIOD_DIRNAME = "calendar_periods"


# ─── 路径（运行时读取 paths.DATA_DIR，测试可重定向） ───────────────────────

def sets_dir() -> str:
    import paths
    return os.path.join(paths.DATA_DIR, SETS_DIRNAME)


def period_dir() -> str:
    import paths
    return os.path.join(paths.DATA_DIR, PERIOD_DIRNAME)


def _sets_path(date: str) -> str:
    return os.path.join(sets_dir(), "%s.json" % str(date)[:10])


def _period_path(view: str, period: str) -> str:
    return os.path.join(period_dir(), view, "%s.json" % period)


# ─── 集合计算（唯一口径） ─────────────────────────────────────────────────

def _norm(codes: Iterable) -> List[str]:
    return sorted({str(c).strip() for c in (codes or []) if str(c).strip()})


def compute_sets(curr_codes: Iterable, prev_codes: Iterable) -> Dict[str, List[str]]:
    """四集合 + all（全部基于全量集合计算）。"""
    curr = set(_norm(curr_codes))
    prev = set(_norm(prev_codes))
    return {
        'all': sorted(curr | prev),
        'in_pool': sorted(curr),
        'new': sorted(curr - prev),
        'current': sorted(curr & prev),
        'out': sorted(prev - curr),
    }


def build_sets(date: str, curr_codes: Iterable, prev_codes: Iterable = None,
               prev_date: str = None, strategies: Dict = None,
               status: str = 'fresh', mode: str = 'nightly',
               generated_at: str = None, revision: int = 1) -> Dict:
    """构造冻结集合 payload（不落盘）。"""
    sets = compute_sets(curr_codes, prev_codes)
    counts = {k: len(v) for k, v in sets.items()}
    counts['all'] = len(sets['all'])
    return {
        'schema_version': SCHEMA_VERSION,
        'date': str(date)[:10],
        'prev_date': prev_date,
        'status': status,
        'mode': mode,
        'revision': int(revision or 1),
        'generated_at': generated_at or datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'frozen': True,
        'sets': sets,
        'counts': counts,
        'strategies': strategies or {},
    }


def sets_hash(payload: Dict) -> str:
    """内容哈希（用于验证冻结后不被改写）。"""
    basis = json.dumps(payload.get('sets') or {}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(basis.encode('utf-8')).hexdigest()[:16]


# ─── 读写 ────────────────────────────────────────────────────────────────

def read_sets(date: str) -> Optional[Dict]:
    path = _sets_path(date)
    try:
        if not os.path.isfile(path):
            return None
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f) or {}
        return data if data.get('sets') else None
    except Exception as e:  # noqa: BLE001
        logger.warning('读取冻结集合失败 %s: %s', path, e)
        return None


def _atomic_write_json(path: str, payload: Dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def write_sets(payload: Dict) -> Dict:
    """写入并冻结；同日重复写入 → revision+1，旧版本归档。"""
    date = str(payload.get('date'))[:10]
    path = _sets_path(date)
    old = read_sets(date)
    if old:
        old_rev = int(old.get('revision') or 1)
        archive = os.path.join(sets_dir(), '%s.rev%d.json' % (date, old_rev))
        try:
            if not os.path.isfile(archive):
                _atomic_write_json(archive, old)
        except Exception as e:  # noqa: BLE001
            logger.warning('归档旧集合失败 %s: %s', archive, e)
        payload['revision'] = old_rev + 1
    payload['schema_version'] = payload.get('schema_version') or SCHEMA_VERSION
    payload['frozen'] = True
    _atomic_write_json(path, payload)
    return payload


def list_sets(start: str, end: str, dates: List[str] = None) -> List[Dict]:
    """区间集合（升序）；缺失交易日返回 status=missing。"""
    if dates is None:
        dates = _session_dates(start, end)
    out = []
    for d in dates:
        item = read_sets(d)
        out.append(item if item else {'date': d, 'status': 'missing', 'sets': None})
    return out


def _session_dates(start: str, end: str) -> List[str]:
    """优先权威交易日历，失败时退回工作日（仅用于区间枚举，不参与缺口判断）。"""
    try:
        import stock_calendar as sc
        days = sc.sessions_between(start, end)
        if days:
            return days
    except Exception as e:  # noqa: BLE001
        logger.warning('权威交易日历不可用, 区间枚举降级为工作日: %s', e)
    out = []
    try:
        d = datetime.strptime(start, '%Y-%m-%d').date()
        e = datetime.strptime(end, '%Y-%m-%d').date()
    except Exception:
        return out
    while d <= e:
        if d.weekday() < 5:
            out.append(d.strftime('%Y-%m-%d'))
        d += timedelta(days=1)
    return out


# ─── 从解析器同步（生成后调用） ───────────────────────────────────────────

def _own_pools(parser, date: str) -> Dict:
    """该日各策略自身持仓（排除继承），返回 {sid: set(codes)}。"""
    pools = {}
    try:
        holdings = parser.get_holdings_by_date(date) or {}
    except Exception as e:  # noqa: BLE001
        logger.warning('读取 %s 持仓失败: %s', date, e)
        return pools
    for sid, entry in holdings.items():
        if entry.get('inherited_from'):
            continue
        codes = set()
        for s in entry.get('stocks') or []:
            code = s if isinstance(s, str) else (s.get('code') or '')
            if code:
                codes.add(code)
        pools[sid] = codes
    return pools


def _prev_codes(parser, prev_date: str, strategies: Dict) -> set:
    if not prev_date:
        return set()
    frozen = read_sets(prev_date)
    if frozen:
        return set((frozen.get('sets') or {}).get('in_pool') or [])
    pools = _own_pools(parser, prev_date)
    if pools:
        return set().union(*pools.values())
    return set()


def sync_day_sets(date: str, prev_date: str = None, parser=None,
                  mode: str = 'nightly', status: str = None,
                  force: bool = False) -> Optional[Dict]:
    """夜间/补齐成功后同步冻结集合。已有冻结集合默认不改写（除非 force/recompute）。"""
    date = str(date)[:10]
    if parser is None:
        from data_parser import parser as _p
        parser = _p
    if not force and read_sets(date):
        return read_sets(date)
    pools = _own_pools(parser, date)
    # 当日无任何策略自身数据 → 不生成（missing），避免把继承集合冻结成"当日"
    own_dates = getattr(parser, 'own_dates', None)
    if not pools and own_dates is not None and date not in own_dates:
        return None
    curr = set().union(*pools.values()) if pools else set()
    prev_set = _prev_codes(parser, prev_date, pools)
    st = status or ('empty' if not curr else 'fresh')
    strategies = {
        sid: {'count': len(codes), 'empty': not codes} for sid, codes in pools.items()
    }
    payload = build_sets(date, curr, prev_set, prev_date=prev_date,
                         strategies=strategies, status=st, mode=mode)
    return write_sets(payload)


def recompute(date: str, operator: str = 'admin', reason: str = 'manual',
              prev_date: str = None, parser=None) -> Dict:
    """显式重算：基于解析器重放当日集合，revision+1 并写审计。"""
    date = str(date)[:10]
    if parser is None:
        from data_parser import parser as _p
        parser = _p
    if prev_date is None:
        try:
            import stock_calendar as sc
            prev_date = sc.prev_trade_date_str(date)
        except Exception:  # noqa: BLE001
            prev_date = None
    pools = _own_pools(parser, date)
    curr = set().union(*pools.values()) if pools else set()
    prev_set = _prev_codes(parser, prev_date, pools)
    strategies = {
        sid: {'count': len(codes), 'empty': not codes} for sid, codes in pools.items()
    }
    payload = build_sets(date, curr, prev_set, prev_date=prev_date,
                         strategies=strategies,
                         status='empty' if not curr else 'fresh', mode='recompute')
    written = write_sets(payload)
    try:
        import audit_log
        audit_log.log('calendar_sets_recompute', username=operator, detail={
            'date': date, 'revision': written.get('revision'), 'reason': reason,
            'counts': written.get('counts'),
        })
    except Exception as e:  # noqa: BLE001
        logger.warning('重算审计写入失败: %s', e)
    return written


# ─── 周期快照（周/月/年） ─────────────────────────────────────────────────

def build_period_sets(view: str, period: str, curr_codes: Iterable,
                      prev_codes: Iterable = None, strategies: Dict = None) -> Dict:
    sets = compute_sets(curr_codes, prev_codes)
    return {
        'schema_version': SCHEMA_VERSION,
        'view': view,
        'period': period,
        'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'frozen': True,
        'sets': sets,
        'counts': {k: len(v) for k, v in sets.items()},
        'strategies': strategies or {},
    }


def read_period(view: str, period: str) -> Optional[Dict]:
    path = _period_path(view, period)
    try:
        if not os.path.isfile(path):
            return None
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f) or None
    except Exception as e:  # noqa: BLE001
        logger.warning('读取周期快照失败 %s: %s', path, e)
        return None


def write_period(payload: Dict) -> Dict:
    """期末冻结：已存在则不改写（保证上期快照稳定）。"""
    view = payload['view']
    period = payload['period']
    path = _period_path(view, period)
    old = read_period(view, period)
    if old:
        return old
    _atomic_write_json(path, payload)
    return payload
