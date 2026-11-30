#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.27 (FR-3): 交易日历单一事实来源 — 按年预取 + 落盘缓存 + 显式降级。

背景: 旧 stock_calendar 每次 is_trade_day 都要现场问数据源(或 weekday 兜底),
周末/节假日调用方各自判断口径不一, 导致"周一/节后首日新入池=0"与"周末伪数据"。
本模块把「哪些天开市」按年固化到 data/trading_calendar/{YYYY}.json,
一年内重复查询零网络; 数据源不可达时显式降级为 weekday 并在健康页暴露。

获取顺序:
  1. 内存缓存(本进程)  →  2. 本地同年缓存文件  →  3. tushare trade_cal
  4. akshare 交易日历   →  5. weekday 兜底(degraded=true, 不落盘)

禁止硬编码节假日列表 — 法定节假日只能来自权威交易日历。
"""
import json
import logging
import os
from datetime import date, datetime, timedelta
from typing import List, Optional

from paths import DATA_DIR  # noqa: F401  # 兼容旧引用; 实际路径经 _cache_dir() 动态取

logger = logging.getLogger(__name__)

_CACHE_DIR_NAME = "trading_calendar"

# year -> {"year", "source", "fetched_at", "degraded", "days"(set)}
_mem: dict = {}
# 已知交易日(来自 parser 真实持仓日期) — 权威, 无网络
_known: set = set()


def _cache_dir() -> str:
    """缓存目录 — 运行时读取 paths.DATA_DIR（测试可替换 DATA_DIR/本函数）。"""
    import paths
    return os.path.join(paths.DATA_DIR, _CACHE_DIR_NAME)


def _cache_path(year: int) -> str:
    return os.path.join(_cache_dir(), "%d.json" % year)


def _norm(d) -> str:
    """date / datetime / str → 'YYYY-MM-DD'"""
    if isinstance(d, datetime):
        return d.strftime("%Y-%m-%d")
    if isinstance(d, date):
        return d.strftime("%Y-%m-%d")
    s = str(d).strip()[:10]
    return s.replace("/", "-")


def seed_known_trade_days(dates) -> None:
    """注入已知交易日集合(parser.date_list 等真实数据) — 权威且零网络。"""
    global _known
    _known = {_norm(d) for d in (dates or []) if _norm(d)}


def clear_cache() -> None:
    """清空进程内缓存(不含磁盘缓存)。"""
    _mem.clear()


def _weekday_days(year: int) -> set:
    """周一到周五兜底集合(降级用, 不代表真实交易日)。"""
    out = set()
    d = date(year, 1, 1)
    end = date(year, 12, 31)
    while d <= end:
        if d.weekday() < 5:
            out.add(d.strftime("%Y-%m-%d"))
        d += timedelta(days=1)
    return out


def _load_disk(year: int) -> Optional[dict]:
    path = _cache_path(year)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f) or {}
        days = raw.get("days")
        if not isinstance(days, list) or not days:
            logger.warning("trading_calendar: %s 缓存为空/格式不符, 重新预取", path)
            return None
        payload = {
            "year": int(raw.get("year") or year),
            "source": raw.get("source") or "cache",
            "fetched_at": raw.get("fetched_at"),
            "degraded": bool(raw.get("degraded", False)),
            "days": {_norm(x) for x in days if _norm(x)},
        }
        if not payload["days"]:
            return None
        return payload
    except Exception as e:  # 损坏缓存 → 重新预取, 不抛未捕获异常
        logger.warning("trading_calendar: 读取 %s 失败, 将重新预取: %s", path, e)
        return None


def _save_disk(year: int, payload: dict) -> None:
    try:
        os.makedirs(_cache_dir(), exist_ok=True)
        out = {
            "year": payload["year"],
            "source": payload["source"],
            "fetched_at": payload.get("fetched_at"),
            "degraded": bool(payload.get("degraded", False)),
            "days": sorted(payload["days"]),
        }
        tmp = _cache_path(year) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False)
        os.replace(tmp, _cache_path(year))
    except Exception as e:
        logger.warning("trading_calendar: 写缓存 %s 失败: %s", _cache_path(year), e)


def _fetch_from_sources(year: int):
    """从权威数据源取某年交易日集合。返回 (set|空集, source)。失败静默。"""
    start = "%d0101" % year
    end = "%d1231" % year
    # 1) tushare trade_cal (经 data_source_manager 统一客户端)
    try:
        from data_sources import data_source_manager as mgr
        days = mgr.get_trade_dates(start, end) or []
        got = {_fmt_compact_to_dash(d) for d in days if str(d).strip()}
        if got:
            return got, "tushare"
    except Exception as e:
        logger.debug("trading_calendar: tushare 交易日历不可用: %s", e)
    # 2) akshare tool_trade_date_hist_sina
    try:
        import akshare as ak
        df = ak.tool_trade_date_hist_sina()
        if df is not None and len(df) > 0:
            got = set()
            for v in df.iloc[:, 0].tolist():
                ds = _norm(v)
                if ds.startswith(str(year)):
                    got.add(ds)
            if got:
                return got, "akshare"
    except Exception as e:
        logger.debug("trading_calendar: akshare 交易日历不可用: %s", e)
    return set(), ""


def _fmt_compact_to_dash(s: str) -> str:
    """'20260105' → '2026-01-05'; 已带连字符则原样。"""
    s = str(s)
    if len(s) == 8 and s.isdigit():
        return "%s-%s-%s" % (s[:4], s[4:6], s[6:])
    return _norm(s)


def ensure_year(year: int, force: bool = False) -> dict:
    """确保某年交易日历可用(内存 → 磁盘 → 数据源 → 降级)。返回 payload。"""
    year = int(year)
    if not force and year in _mem:
        return _mem[year]
    if not force:
        cached = _load_disk(year)
        if cached:
            _mem[year] = cached
            return cached
    days, source = _fetch_from_sources(year)
    if days:
        payload = {
            "year": year, "source": source,
            "fetched_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00"),
            "degraded": False, "days": days,
        }
        _save_disk(year, payload)
        _mem[year] = payload
        logger.info("trading_calendar: %d 年交易日历已就绪(source=%s, %d 天)", year, source, len(days))
        return payload
    # 显式降级: weekday 兜底, 不落盘(留待下次重试)
    logger.warning("trading_calendar: %d 年交易日历数据源不可达, 降级为 weekday", year)
    payload = {
        "year": year, "source": "fallback",
        "fetched_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00"),
        "degraded": True, "days": _weekday_days(year),
    }
    _mem[year] = payload
    return payload


def ensure_years(years=None) -> dict:
    """启动时确保若干年份缓存存在(默认当前年 + 下一年)。返回 {year: source}。"""
    if years is None:
        now = date.today()
        years = [now.year, now.year + 1]
    out = {}
    for y in years:
        try:
            out[int(y)] = ensure_year(int(y)).get("source")
        except Exception as e:
            logger.warning("trading_calendar: 预取 %s 年失败: %s", y, e)
            out[int(y)] = "error"
    return out


def is_trade_day(d) -> bool:
    """判断是否为交易日。已知交易日(真实持仓日)优先, 其次年度日历。"""
    ds = _norm(d)
    if ds in _known:
        return True
    try:
        year = int(ds[:4])
    except Exception:
        return False
    payload = ensure_year(year)
    return ds in payload["days"]


def is_trade_date_str(date_str: str) -> bool:
    try:
        return is_trade_day(date_str)
    except Exception:
        return False


def is_degraded() -> bool:
    return any(bool(p.get("degraded")) for p in _mem.values())


def _parse(ds: str) -> Optional[date]:
    try:
        return datetime.strptime(_norm(ds), "%Y-%m-%d").date()
    except Exception:
        return None


def next_trade_day(d) -> date:
    """d 之后的下一个交易日(最多向前找 30 天)。"""
    cur = _parse(d)
    if cur is None:
        raise ValueError("非法日期: %r" % (d,))
    for _ in range(30):
        cur = cur + timedelta(days=1)
        if is_trade_day(cur):
            return cur
    return cur


def prev_trade_day(d) -> Optional[date]:
    """d 之前的最近交易日(最多向后找 30 天); 找不到返回 None。"""
    cur = _parse(d)
    if cur is None:
        return None
    for _ in range(30):
        cur = cur - timedelta(days=1)
        if is_trade_day(cur):
            return cur
    return None


def next_trade_date_str(date_str: str) -> str:
    try:
        return next_trade_day(date_str).strftime("%Y-%m-%d")
    except Exception:
        return date_str


def prev_trade_date_str(date_str: str) -> str:
    try:
        d = prev_trade_day(date_str)
        return d.strftime("%Y-%m-%d") if d else date_str
    except Exception:
        return date_str


def sessions_between(start, end) -> List[str]:
    """[start, end] 闭区间内的交易日(YYYY-MM-DD 升序)。"""
    s, e = _parse(start), _parse(end)
    if s is None or e is None or s > e:
        return []
    out = []
    cur = s
    while cur <= e:
        if is_trade_day(cur):
            out.append(cur.strftime("%Y-%m-%d"))
        cur += timedelta(days=1)
    return out


def status() -> dict:
    """健康页用: 已缓存年份/来源/降级/最近刷新。"""
    years = []
    for y in sorted(_mem):
        p = _mem[y]
        years.append({
            "year": y, "source": p.get("source"),
            "fetched_at": p.get("fetched_at"),
            "degraded": bool(p.get("degraded")),
            "days": len(p.get("days") or []),
        })
    disk_years = []
    try:
        cdir = _cache_dir()
        if os.path.isdir(cdir):
            disk_years = sorted(int(f[:4]) for f in os.listdir(cdir)
                                if f.endswith(".json") and f[:4].isdigit())
    except Exception:
        disk_years = []
    return {
        "cache_dir": _cache_dir(),
        "loaded_years": years,
        "disk_years": disk_years,
        "degraded": is_degraded(),
    }
