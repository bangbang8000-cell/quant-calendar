#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""择时雷达 × 回测效能（v7.33 FR-5 / FR-6）

## 解决的问题

v7.32 的择时雷达只显示**当前快照**：某策略今天在某标的上是 buy 还是 hold。
但"今天喊买"和"这个策略在这个标的上有效吗"是两件事。EVAL-7.33 测出 8 个策略
在 12 只蓝筹 2 年样本上的平均附加超额是 **−4.91pp**（多数为负），而雷达上
它们全都显示得像个能用的信号源 —— 用户看不到这个落差，因为雷达背后没有回测。

本模块把雷达的每个单元格接到**共用回测引擎**上：同一标的、同一策略、最近 N 个月，
跑一遍 T+1 开盘价 + 五项成本 + 涨跌停约束的真实回测，给出**超额收益**与是否过门禁。

## 三条口径纪律

1. **只走共用引擎**。不写第二套绩效算法（v7.31 那套 ``_simple_performance``
   零成本单标的，已经因为"和回测不是一回事"被删掉一次）。
2. **不足样本不出结论**。样本 < 120 个交易日或 0 笔成交 → ``insufficient``，
   不给"有效/无效"的判定。没有交易不等于策略无效，等于**没被检验**。
3. **门禁阈值写在这里，不散落在前端**。前端只负责上色。

## 性能与缓存

单标的单策略 12 个月 ≈ 250 次逐日评估，实测 2~4 秒。8 策略 × 8 标的 = 2~4 分钟，
不能塞进一个请求。所以：

- API 接受 ``sids``，前端**按策略逐列请求**，每列 8 标的 ≈ 15~30 秒，可渐进展示；
- 结果进内存缓存（TTL 6 小时，键含 ``as_of``），同一交易日重复打开雷达是秒开；
- 缓存**只在进程内**（重启失效）。这是有意的：写库要迁移表结构，而效能本身
  是"当日快照"，持久化价值低。
"""
import hashlib
import json
import logging
import threading
import time
from typing import Dict, List, Optional

import pandas as pd

logger = logging.getLogger(__name__)

#: 判定阈值（pp，百分点）。写死在这里，页面不参与判定逻辑。
EFFECTIVE_EXCESS = 3.0      # 跑赢买入持有 ≥ 3pp 且成交 ≥ MIN_TRADES → effective
INEFFECTIVE_EXCESS = -3.0   # 跑输 ≥ 3pp → ineffective
MIN_TRADES = 4              # 少于 4 笔（≈2 次往返）样本太少，不给结论
MIN_DAYS = 120              # 少于半年不出结论（EVAL-7.32 的"18 个月门槛"教训）

WARMUP = 60                 # 逐日评估起始位置（MA60 门槛需要 60 根历史）

_CACHE: Dict[str, dict] = {}
_CACHE_LOCK = threading.Lock()
_CACHE_TTL = 6 * 3600


def _key(symbol: str, sid: str, months: int, params: Optional[dict],
         as_of: str, profile: str) -> str:
    raw = json.dumps([symbol, sid, months, params or {}, as_of, profile],
                     sort_keys=True, ensure_ascii=False)
    # usedforsecurity=False：这里只是给缓存做键，不承担任何安全职责。
    # 不写这一句 bandit B324 会判 High，CI security:sast 直接红。
    return hashlib.md5(raw.encode('utf-8'), usedforsecurity=False).hexdigest()


def clear_cache() -> None:
    with _CACHE_LOCK:
        _CACHE.clear()


def _dash(value) -> str:
    """YYYYMMDD / 'YYYY-MM-DD hh:mm:ss' → 'YYYY-MM-DD'（只用于展示）"""
    raw = str(value).replace('-', '').replace('/', '').strip()[:8]
    return f'{raw[:4]}-{raw[4:6]}-{raw[6:8]}' if len(raw) == 8 else str(value)


def _verdict(excess: Optional[float], trades: int, days: int) -> Dict[str, str]:
    if days < MIN_DAYS:
        return {'verdict': 'insufficient',
                'reason': f'样本仅 {days} 个交易日（< {MIN_DAYS}），不出结论'}
    if trades < MIN_TRADES:
        return {'verdict': 'insufficient',
                'reason': f'区间内只有 {trades} 笔成交，没被检验（不等于无效）'}
    if excess is None:
        return {'verdict': 'insufficient', 'reason': '缺少基准，无法算超额'}
    if excess >= EFFECTIVE_EXCESS:
        return {'verdict': 'effective',
                'reason': f'跑赢买入持有 {excess:.2f}pp（门槛 +{EFFECTIVE_EXCESS:.0f}pp）'}
    if excess <= INEFFECTIVE_EXCESS:
        return {'verdict': 'ineffective',
                'reason': f'跑输买入持有 {abs(excess):.2f}pp（门槛 {INEFFECTIVE_EXCESS:.0f}pp）'}
    return {'verdict': 'neutral', 'reason': f'超额 {excess:+.2f}pp，落在噪声带内'}


def compute_cell(asc_full: pd.DataFrame, sid: str, symbol: str,
                 months: int = 12, params: Optional[Dict] = None,
                 profile_name: str = 'standard') -> Dict:
    """单格：逐日评估 → 买卖点 → 共用引擎回测 → 超额与判定。

    ``asc_full`` 必须**比分窗更长**（含 warmup 尾巴），否则 MA60/布林都算不出来，
    前 60 根会全 hold，等于把"数据不足"记成"策略不做"。
    """
    from timing import gates
    from timing.api_bridge import run_timing_backtest
    from timing.registry import get_timing

    if asc_full is None or len(asc_full) <= WARMUP + 20:
        return {'symbol': symbol, 'sid': sid, 'available': False,
                'reason': '行情不足，无法评估'}

    st = get_timing(sid)
    points: List[Dict] = []
    for i in range(WARMUP, len(asc_full)):
        sig = gates.evaluate(st, sid, asc_full.iloc[:i + 1],
                            use_prev_day_signal=False, params=params)
        if sig.action in ('buy', 'sell', 'add', 'reduce'):
            points.append({'date': str(asc_full['date'].iloc[i]),
                           'exposure': float(sig.target_exposure)})

    # 只回测最近 months 个月（前面的数据仅用于 warmup）
    #
    # 注意：**不要拿带横线的日期去比不带横线的日期**。行情源给的 date 是
    # ``YYYYMMDD``，而 ``str(Timestamp)`` 是 ``YYYY-MM-DD``；两者字符串比较时
    # ``'20250425' >= '2025-12-08'`` 会返回 **True**（'0' > '-'），过滤静默失效 ——
    # 实测"近 12 个月"返回了 19 个月的数据，而且不报错。统一归一化到 YYYYMMDD 再比。
    ds = asc_full['date'].astype(str).str.replace('-', '').str[:8]
    end = str(ds.iloc[-1])
    start_key = (pd.Timestamp(end) - pd.DateOffset(months=int(months))).strftime('%Y%m%d')
    win = asc_full[ds >= start_key].reset_index(drop=True)
    if len(win) < 20:
        return {'symbol': symbol, 'sid': sid, 'available': False,
                'reason': f'窗口内仅 {len(win)} 根 K 线'}

    perf = run_timing_backtest(win, points, sid, symbol=symbol,
                               profile_name=profile_name)
    if not perf.get('available'):
        return {'symbol': symbol, 'sid': sid, 'available': False,
                'reason': perf.get('note') or '回测失败'}

    trades = int(perf.get('trade_count') or 0)
    days = int(perf.get('total_days') or len(win))
    v = _verdict(perf.get('excess_return'), trades, days)
    return {
        'symbol': symbol, 'sid': sid, 'available': True, 'months': months,
        # 展示用带横线，便于人读；内部比较一律 YYYYMMDD
        'start': _dash(win['date'].iloc[0]), 'end': _dash(end), 'days': days,
        'total_return': perf.get('total_return'),
        'buy_hold_return': perf.get('buy_hold_return'),
        'excess_return': perf.get('excess_return'),
        'trade_count': trades,
        'max_drawdown': perf.get('max_drawdown'),
        'win_rate': perf.get('win_rate'),
        **v,
        'cost_profile': (perf.get('cost_profile') or {}).get('name'),
    }


def compute_symbols(symbols: List[str], sids: List[str], months: int = 12,
                    params: Optional[Dict] = None,
                    profile_name: str = 'standard',
                    resolver=None, use_cache: bool = True) -> Dict:
    """多标的 × 多策略 → 矩阵结果（含按策略聚合与门禁统计）。

    ``resolver(symbol) -> (df, source)`` 由 API 层注入（复用 ``_resolve_bars``，
    这样测试可以传桩、生产走真实行情，不用各写一份取数逻辑）。
    """
    if resolver is None:
        raise ValueError('compute_symbols 需要 resolver(symbol) -> (df, source)')

    cells: List[Dict] = []
    sources: set = set()
    as_of = ''
    for sym in symbols:
        try:
            df, source = resolver(sym)
        except Exception as e:  # noqa: BLE001
            logger.warning('[efficacy] %s 取数失败: %s', sym, e)
            cells.extend({'symbol': sym, 'sid': sid, 'available': False,
                          'reason': f'取数失败: {e}'} for sid in sids)
            continue
        if df is None or df.empty:
            cells.extend({'symbol': sym, 'sid': sid, 'available': False,
                          'reason': '无行情'} for sid in sids)
            continue
        asc = df.copy()
        asc['date'] = asc['date'].astype(str).str.slice(0, 10)
        asc = asc.sort_values('date').reset_index(drop=True)
        sources.add(source)
        as_of = max(as_of, str(asc['date'].iloc[-1]))

        for sid in sids:
            key = _key(sym, sid, months, params, as_of, profile_name)
            hit = None
            if use_cache:
                with _CACHE_LOCK:
                    item = _CACHE.get(key)
                    if item and (time.time() - item[0]) < _CACHE_TTL:
                        hit = item[1]
            if hit is not None:
                cells.append(dict(hit, cached=True))
                continue
            try:
                cell = compute_cell(asc, sid, sym, months=months, params=params,
                                    profile_name=profile_name)
            except Exception as e:  # noqa: BLE001
                logger.warning('[efficacy] %s/%s 失败: %s', sym, sid, e)
                cell = {'symbol': sym, 'sid': sid, 'available': False,
                        'reason': f'计算失败: {e}'}
            if use_cache:
                with _CACHE_LOCK:
                    _CACHE[key] = (time.time(), cell)
            cells.append(cell)

    # 按策略聚合：池均超额 / 过门禁数 / 无效数
    by_sid: Dict[str, Dict] = {}
    for sid in sids:
        mine = [c for c in cells if c['sid'] == sid]
        ok = [c for c in mine if c.get('available')]
        ex = [c['excess_return'] for c in ok if c.get('excess_return') is not None]
        verdicts = [c.get('verdict') for c in ok]
        by_sid[sid] = {
            'avg_excess': round(sum(ex) / len(ex), 2) if ex else None,
            'effective': verdicts.count('effective'),
            'ineffective': verdicts.count('ineffective'),
            'neutral': verdicts.count('neutral'),
            'insufficient': len(mine) - len(ok) + verdicts.count('insufficient'),
            'evaluated': len(ok),
            'avg_trades': round(sum(c.get('trade_count') or 0 for c in ok) / len(ok), 1) if ok else None,
        }

    return {
        'cells': cells, 'by_sid': by_sid,
        'symbols': symbols, 'sids': sids, 'months': months,
        'as_of': as_of or None, 'data_sources': sorted(sources),
        'gate_thresholds': {'effective_excess': EFFECTIVE_EXCESS,
                            'ineffective_excess': INEFFECTIVE_EXCESS,
                            'min_trades': MIN_TRADES, 'min_days': MIN_DAYS},
        'cost_profile': profile_name,
        'note': ('近 %d 个月效能：共用回测引擎口径（T 日收盘判 → 次日开盘成交、'
                 '含佣金/印花/过户费/滑点/冲击、涨跌停约束）。'
                 '超额 = 策略收益 − 同期买入持有。' % months),
    }
