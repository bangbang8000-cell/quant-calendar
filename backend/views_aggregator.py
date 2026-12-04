#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多视图股票池聚合器
支持：日视图、周视图、月视图、年视图
"""
import logging
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from data_parser import STRATEGY_CONFIG

logger = logging.getLogger(__name__)


class ViewsAggregator:
    def __init__(self, data_file: str = None):
        if data_file is None:
            from paths import CONSENSUS_DATA_FILE
            data_file = CONSENSUS_DATA_FILE
        self.data_file = data_file
        self.daily_data = {}  # date -> stocks
        self.all_dates = []
        # v7.27 (FR-5): 真实持仓日期集合（parser.date_list，含引擎 overlay）——
        # 继承判定改为来源判定，不再用"当日集合 == 上一交易日集合"猜测。
        self.real_dates = set()
        # v7.30 FR-3: 自身产物日期（含合法空结果），优先于 real_dates 判定"已生成"
        self.own_dates = set()
        self._frozen_cache = {}
        self._cache = {}  # 视图结果缓存: key="view_date" → result dict
        self._parser = None  # v7.28: 供 provenance / data_gaps 查询
        # V4.7 (性能): 周期股票集合缓存 — 年/月视图 calculate_status O(N×D) → O(N)
        # key: ("year", 年份) → set | ("month", YYYY-MM) → set
        self._period_set_cache = {}
        self._load_data()

    def _load_data(self):
        """从data_parser加载历史共识数据"""
        try:
            from data_parser import parser
            self._build_from_parser(parser)
            logger.info(f"✅ 加载完成: {len(self.all_dates)}个交易日, {sum(len(v) for v in self.daily_data.values())}条股票记录")
        except Exception as e:
            logger.warning(f"加载数据失败: {e}")
            import traceback
            traceback.print_exc()
            self.daily_data = {}
            self.all_dates = []

    def _build_from_parser(self, parser):
        """从 parser 构建内部数据结构（供 _load_data 和 reload 共用）"""
        self._parser = parser
        self.all_dates = parser.get_available_dates()
        self.real_dates = set(getattr(parser, 'date_list', None) or [])
        self.own_dates = set(getattr(parser, 'own_dates', None) or self.real_dates)
        self._frozen_cache = {}
        self.daily_data = {}
        cfg = getattr(parser, 'config', None) or STRATEGY_CONFIG

        for d in self.all_dates:
            holdings = parser.get_holdings_by_date(d)
            stock_set = set()
            stock_info = {}

            for strategy_id, strategy_data in holdings.items():
                for s in strategy_data.get('stocks', []):
                    code = s if isinstance(s, str) else (s.get('code') or s.get('stock', ''))
                    name = '' if isinstance(s, str) else s.get('name', '')
                    if code:
                        stock_set.add(code)
                        if code not in stock_info:
                            stock_info[code] = {'name': name, 'strategies': set()}
                        stock_info[code]['strategies'].add(strategy_id)

            self.daily_data[d] = [
                {'stock': code, 'name': info['name'], 'strategy_count': len(info['strategies']), 'strategies': [cfg.get(sid, {}).get('name', sid) for sid in info['strategies']]}
                for code, info in stock_info.items()
            ]

    # V4.7 (性能): 缓存某年/某月全部交易日的股票集合(避免 calculate_status 每只股票重建 O(D×S))
    def _period_set(self, kind: str, prefix: str) -> set:
        key = (kind, prefix)
        if key in self._period_set_cache:
            return self._period_set_cache[key]
        s = set()
        for d in self.all_dates:
            if d.startswith(prefix):
                for st in self.daily_data.get(d, []):
                    c = st.get('stock', '') or st.get('code', '')
                    if c:
                        s.add(c)
        self._period_set_cache[key] = s
        return s

    def _clear_period_cache(self):
        self._period_set_cache.clear()

    def reload(self) -> dict:
        """重新从 DataParser 加载数据"""
        from data_parser import parser
        self._build_from_parser(parser)
        self._cache.clear()  # 清空视图缓存
        self._period_set_cache.clear()
        self._frozen_cache = {}
        stats = {
            "dates_count": len(self.all_dates),
            "stocks_count": sum(len(v) for v in self.daily_data.values()),
            "latest_date": self.all_dates[-1] if self.all_dates else None
        }
        logger.info(f"✅ ViewsAggregator 刷新完成: {stats['dates_count']}个交易日, {stats['stocks_count']}条股票记录")
        # V5.0 T-5.0.1: 记录日历视图新鲜度 (best-effort; 生成策略后/文件变动/定时刷新均经此中央点)
        try:
            from reliability.freshness import record_update
            record_update("calendar_views", latest_date=stats.get("latest_date"),
                          count=stats["dates_count"], detail="views_aggregator reload")
            # 6.4.0 (fix): 行情日线资产在同一中央点记录 — reload 即日线数据已刷新,
            # 此前 market_daily 仅依赖被停用的定时任务, 横幅恒报 missing (接线缺口)
            record_update("market_daily", latest_date=stats.get("latest_date"),
                          count=stats["stocks_count"], detail="views_aggregator reload")
        except Exception as e:
            logger.warning("日历视图新鲜度记录失败: %s", e)
        return stats

    def _get_week_range(self, date_str: str) -> List[str]:
        """获取某一天所在周的所有交易日"""
        d = datetime.strptime(date_str, '%Y-%m-%d')
        # 找到本周一
        monday = d - timedelta(days=d.weekday())
        week_dates = []
        for i in range(7):
            day = monday + timedelta(days=i)
            day_str = day.strftime('%Y-%m-%d')
            if day_str in self.daily_data:
                week_dates.append(day_str)
        return sorted(week_dates)

    # V5.3.14 (T-SP.P0.2): 统一「上一周」口径 — get_week_view 与 calculate_status('week') 共用
    def _prev_week_dates(self, date_str: str) -> List[str]:
        """返回当前周之前、与当前周交易日数量相同的连续交易日(上一周).

        根因修复: 原先 get_week_view 与 calculate_status 用不同切片公式计算上一周,
        导致同一股票在展示(已出池)与状态徽标间口径不一致. 现统一: 当前周 N 个交易日
        → prev = 当前周首个交易日之前的连续 N 个交易日.
        """
        week_dates = self._get_week_range(date_str)
        if not week_dates:
            return []
        try:
            curr_idx = self.all_dates.index(date_str)
        except ValueError:
            return []
        n = len(week_dates)
        # 当前周首个交易日的前一天在 all_dates 中的位置
        week_first_idx = curr_idx - n + 1
        start = max(0, week_first_idx - n)
        prev = self.all_dates[start:week_first_idx]
        return prev if len(prev) == n else (self.all_dates[max(0, week_first_idx - n):week_first_idx])

    def _get_month_range(self, date_str: str) -> List[str]:
        """获取某月的所有交易日"""
        year_month = date_str[:7]  # YYYY-MM
        return [d for d in self.all_dates if d.startswith(year_month)]

    def _get_year_range(self, date_str: str) -> List[str]:
        """获取某年的所有交易日"""
        year = date_str[:4]
        return [d for d in self.all_dates if d.startswith(year)]

    def _aggregate_stocks(self, dates: List[str]) -> Dict:
        """聚合多个日期的股票池（优化版）"""
        stock_map = {}

        for d in dates:
            stocks = self.daily_data.get(d, [])
            for s in stocks:
                code = s.get('stock', '') or s.get('code', '')
                if not code:
                    continue
                if code not in stock_map:
                    stock_map[code] = {
                        'code': code,
                        'name': s.get('name', ''),
                        'strategy_count': s.get('strategy_count', 1),
                        'days_count': 1,
                        'first_appear': d,
                        'last_appear': d,
                        'strategies': set(s.get('strategies', []))
                    }
                else:
                    info = stock_map[code]
                    info['days_count'] += 1
                    info['strategy_count'] = max(info['strategy_count'], s.get('strategy_count', 1))
                    info['strategies'].update(s.get('strategies', []))
                    if d < info['first_appear']:
                        info['first_appear'] = d
                    if d > info['last_appear']:
                        info['last_appear'] = d

        # 转换格式
        result = []
        for code, info in stock_map.items():
            info['strategies'] = list(info['strategies'])
            result.append(info)

        # 按出现天数排序
        result.sort(key=lambda x: (-x['days_count'], x['code']))
        shown = result[:500]  # v7.30: 展示层分页(500/页), 差集与计数使用全量集合
        return {
            'total': len(result),
            'stocks': shown,
            'days_count': len(dates),
            'truncated': len(result) > len(shown),
        }

    def _own_set(self) -> set:
        return set(getattr(self, 'own_dates', None) or getattr(self, 'real_dates', None) or set())
    def _frozen_day(self, date: str) -> Optional[Dict]:
        cache = getattr(self, '_frozen_cache', None)
        if cache is None:
            cache = self._frozen_cache = {}
        if date not in cache:
            try:
                import calendar_sets
                cache[date] = calendar_sets.read_sets(date)
            except Exception as exc:  # noqa: BLE001
                logger.warning('读取冻结集合失败 %s: %s', date, exc)
                cache[date] = None
        return cache[date]
    @staticmethod
    def _codes_of(rows) -> set:
        out = set()
        for s in rows or []:
            c = s.get('stock', '') or s.get('code', '')
            if c:
                out.add(c)
        return out
    def _codes_at(self, date: Optional[str]) -> set:
        if not date:
            return set()
        return self._codes_of(self.daily_data.get(date, []))
    def _prev_codes_for(self, date: str, prev_date: Optional[str]) -> set:
        frozen = self._frozen_day(prev_date) if prev_date else None
        if frozen:
            return set((frozen.get('sets') or {}).get('in_pool') or [])
        return self._codes_at(prev_date)
    def _out_entries(self, codes, search_dates) -> List[Dict]:
        """从历史数据补全已出池股票的展示信息（取最后一次出现）。"""
        out = []
        for code in sorted(codes or []):
            info = None
            for d in reversed(list(search_dates or [])):
                for s in self.daily_data.get(d, []):
                    if (s.get('stock', '') or s.get('code', '')) == code:
                        info = (d, s)
                        break
                if info:
                    break
            base = {'code': code, 'name': '', 'strategy_count': 1,
                    'strategies': [], 'days_count': 1,
                    'first_appear': None, 'last_appear': None, 'reason': 'dropped'}
            if info:
                d, s = info
                base.update({'name': s.get('name', ''), 'first_appear': d,
                             'last_appear': d,
                             'strategy_count': s.get('strategy_count', 1),
                             'strategies': s.get('strategies', [])})
            out.append(base)
        return out

    def get_day_view(self, date: str) -> Dict:
        """日视图（v7.30 FR-5: 四集合 + 状态机）。

        状态: fresh / backfilled / empty / missing / non_trading_day / inherited_fallback。
        冻结集合优先；缺失时回退解析器（兼容期）。
        """
        cache_key = f"day_{date}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        own = date in self._own_set()
        inherited = self.is_inherited_day(date)
        prev_date = self.get_prev_trading_date(date)
        frozen = self._frozen_day(date)
        curr_codes = self._codes_at(date)
        prev_codes = self._prev_codes_for(date, prev_date)
        backfilled = self.is_backfilled(date)
        frozen_status = None
        if frozen:
            frozen_status = (frozen.get('status') or
                             ('empty' if (frozen.get('counts') or {}).get('in_pool') == 0 else 'fresh'))
        if frozen_status in ('fresh', 'empty', 'backfilled'):
            # v7.30.1: 冻结集合优先 — 旧格式目录可能未标记 own，仍以冻结集合为准
            status = 'backfilled' if backfilled and frozen_status == 'fresh' else frozen_status
        elif not own:
            if inherited:
                status = 'inherited_fallback'
            else:
                # 非交易日由 /api/view/status 结合交易日历单独标注；聚合层不重复查日历
                status = 'missing'
        else:
            if backfilled:
                status = 'backfilled'
            elif not curr_codes:
                status = 'empty'
            else:
                status = 'fresh'

        # 冻结集合优先（fresh/empty/backfilled）
        if frozen and status in ('fresh', 'empty', 'backfilled'):
            sets = {k: list(v) for k, v in (frozen.get('sets') or {}).items()}
            curr_codes = set(sets.get('in_pool') or [])
            prev_codes = set(prev_codes) | set(sets.get('out') or [])
        else:
            sets = None

        # 四集合
        if status in ('missing', 'non_trading_day'):
            counts = {'all': None, 'in_pool': None, 'new': None, 'current': None, 'out': None}
            out_codes, new_codes, curr_keep = set(), set(), curr_codes
        elif status == 'inherited_fallback':
            # 只读兜底：入池展示，但不参与新入池/已出池计算
            counts = {'all': len(curr_codes), 'in_pool': len(curr_codes),
                      'new': None, 'current': None, 'out': None}
            out_codes, new_codes, curr_keep = set(), set(), curr_codes
        else:
            if sets is None:
                from calendar_sets import compute_sets
                sets = compute_sets(curr_codes, prev_codes)
            new_codes = set(sets.get('new') or [])
            out_codes = set(sets.get('out') or [])
            curr_keep = set(sets.get('in_pool') or [])
            counts = {k: len(v or []) for k, v in sets.items()}
            counts['all'] = len(sets.get('all') or [])
            if status == 'empty':
                # v7.30 FR-2: 已生成但当日无入选 — 四集合均为 0（不把上一日算作已出池）
                sets = {k: [] for k in ('all', 'in_pool', 'new', 'current', 'out')}
                counts = {k: 0 for k in sets}
                out_codes, new_codes, curr_keep = set(), set(), set()

        # 展示列表（在池 + 已出池）
        in_pool = []
        for s in self.daily_data.get(date, []):
            code = s.get('stock', '') or s.get('code', '')
            if not code:
                continue
            if status in ('fresh', 'backfilled', 'empty') and code not in curr_keep:
                continue
            in_pool.append({
                'code': code, 'name': s.get('name', ''),
                'strategy_count': s.get('strategy_count', 1),
                'strategies': s.get('strategies', []),
                'days_count': 1, 'first_appear': date, 'last_appear': date,
                'reason': 'new' if code in new_codes else 'held',
            })
        out_pool = self._out_entries(out_codes, self.all_dates[:self.all_dates.index(date)]
                                     if date in self.all_dates else self.all_dates)
        formatted = in_pool + out_pool

        _missing = status in ('missing', 'non_trading_day')
        result = {
            'view': 'day',
            'date': date,
            'status': status,
            'prev_date': prev_date,
            'frozen': bool(frozen),
            'revision': int((frozen or {}).get('revision') or 0) or None,
            'sets': counts,
            'total': counts.get('all') if counts.get('all') is not None else 0,
            'pool_size': len(curr_codes),
            'in_pool_count': counts.get('in_pool') if counts.get('in_pool') is not None else 0,
            'out_pool_count': counts.get('out') if counts.get('out') is not None else 0,
            'stocks': formatted,
            'prev_trading_date': prev_date,
            'has_own_data': own,
            'data_inherited': status == 'inherited_fallback',
            'inherited_from': prev_date if status == 'inherited_fallback' else None,
            'data_missing': _missing,
            'backfilled': backfilled,
            'provenance': self._provenance_map(date),
            'consensus': self._consensus_meta(date),
            'data_gaps': self._data_gaps(),
            'strategy_pools': self._strategy_pools(date),
            'reason': 'data_missing' if _missing else ('inherited_fallback' if status == 'inherited_fallback' else None),
        }
        # 展示层分页：差集基于全量，stocks 截断到 500
        if len(result['stocks']) > 500:
            result['stocks'] = result['stocks'][:500]
            result['truncated'] = True
        else:
            result['truncated'] = False
        if status == 'empty':
            result['note'] = '当日无入选（已生成）'
        elif status == 'inherited_fallback':
            result['note'] = (date + ' 沿用 ' + str(prev_date) + ' 持仓'
                              '(当日尚未生成新持仓矩阵, 20:00 定时运行后自动更新)')
        elif status in ('fresh', 'backfilled') and prev_date:
            result['note'] = '入池/出池对比基准: 上一交易日 ' + str(prev_date)
        self._cache[cache_key] = result
        return result


    # ─── v7.28: 注册表/一致性增量字段 ───
    def _provenance_map(self, date: str) -> Dict:
        p = getattr(self, '_parser', None)
        if p is not None and hasattr(p, 'get_provenance_map'):
            try:
                return p.get_provenance_map(date)
            except Exception as exc:
                logger.warning("provenance 构建失败: %s", exc)
        return {}

    def _consensus_meta(self, date: str) -> Dict:
        p = getattr(self, '_parser', None)
        if p is not None and hasattr(p, 'get_consensus_meta'):
            try:
                return p.get_consensus_meta(date)
            except Exception as exc:
                logger.warning("共识元信息构建失败: %s", exc)
        return {}

    def _data_gaps(self) -> List[Dict]:
        p = getattr(self, '_parser', None)
        if p is not None and hasattr(p, 'get_data_gaps'):
            try:
                return p.get_data_gaps()
            except Exception as exc:
                logger.warning("缺口检测失败: %s", exc)
        return []

    def _strategy_pools(self, date: str) -> List[Dict]:
        """v7.28 (FR-7.28-F1) / v7.30 (FR-7): 当日各策略池规模与进出池数量。

        继承策略（当日无自身产物）的 in_count/out_count 返回 None，前端显示 "—"。
        """
        try:
            idx = self.all_dates.index(date)
        except ValueError:
            idx = -1
        prev_date = self.all_dates[idx - 1] if idx > 0 else None

        def _map(d):
            m = {}
            for s in self.daily_data.get(d, []) if d else []:
                code = s.get('stock', '') or s.get('code', '')
                for name in s.get('strategies', []):
                    m.setdefault(name, set()).add(code)
            return m

        cur, before = _map(date), _map(prev_date)
        inherited_names = {}
        p = getattr(self, '_parser', None)
        if p is not None and hasattr(p, 'get_holdings_by_date'):
            try:
                for _sid, entry in (p.get_holdings_by_date(date) or {}).items():
                    inherited_names[entry.get('name')] = entry.get('inherited_from')
            except Exception as exc:  # noqa: BLE001
                logger.debug('策略池继承状态读取失败: %s', exc)
        order = {}
        try:
            import calendar_registry as calreg
            for item in calreg.load_registry():
                order[item.get('name')] = int(
                    (item.get('calendar') or {}).get('order') or 999)
        except Exception as e:
            logger.debug("策略顺序读取失败: %s", e)
        pools = []
        for name in set(cur) | set(before):
            c, b = cur.get(name, set()), before.get(name, set())
            inherited_from = inherited_names.get(name)
            inherited = bool(inherited_from and inherited_from != date) or \
                (not inherited_from and name not in cur and name in before)
            pools.append({
                'name': name,
                'count': len(c),
                'in_count': None if inherited else len(c - b),
                'out_count': None if inherited else len(b - c),
                'inherited_from': inherited_from if inherited else None,
                'status': 'inherited' if inherited else 'fresh',
            })
        pools.sort(key=lambda x: order.get(x['name'], 999))
        return pools

    def _enrich(self, result: Dict, date: str) -> Dict:
        """周期视图补齐 provenance/consensus/data_gaps (FR-7.28-B1/B3)。"""
        result['provenance'] = self._provenance_map(date)
        result['consensus'] = self._consensus_meta(date)
        result['data_gaps'] = self._data_gaps()
        return result

    def _period_view(self, view: str, date: str, dates: List[str],
                     prev_dates: List[str], period: str, label_key: str) -> Dict:
        """v7.30 FR-6: 周期视图统一实现 — 全量集合算差集，展示层截断。"""
        cache_key = f"{view}_{date}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        curr_set = set()
        for d in dates:
            curr_set |= self._codes_at(d)
        prev_set = set()
        for d in prev_dates:
            prev_set |= self._codes_at(d)
        try:
            from calendar_sets import compute_sets, build_period_sets, write_period
        except Exception:  # noqa: BLE001
            compute_sets, build_period_sets, write_period = None, None, None
        sets = compute_sets(curr_set, prev_set) if compute_sets else {
            'all': sorted(curr_set | prev_set), 'in_pool': sorted(curr_set),
            'new': sorted(curr_set - prev_set), 'current': sorted(curr_set & prev_set),
            'out': sorted(prev_set - curr_set)}
        result = self._aggregate_stocks(dates)
        out_entries = self._out_entries(sets.get('out') or [], prev_dates)
        result['view'] = view
        result[label_key] = period
        result['sets'] = {k: len(v or []) for k, v in sets.items()}
        result['total'] = len(curr_set) + len(sets.get('out') or [])
        result['in_pool_count'] = len(curr_set)
        result['out_pool_count'] = len(sets.get('out') or [])
        result['out_total'] = len(sets.get('out') or [])
        stocks = list(result.get('stocks') or []) + out_entries
        result['truncated'] = bool(result.get('truncated')) or len(stocks) > 500
        result['stocks'] = stocks[:500]
        result['prev_period_dates'] = list(prev_dates)
        self._enrich(result, date)
        # 期末冻结快照（本期已结束才写，未结束不改写上期）
        try:
            from timeutil import cst_today
            if dates and max(dates) < cst_today():
                write_period(build_period_sets(view, period, curr_set, prev_set))
        except Exception as exc:  # noqa: BLE001
            logger.debug('周期快照写入跳过: %s', exc)
        self._cache[cache_key] = result
        return result

    def get_week_view(self, date: str) -> Dict:
        """周视图（v7.30: 全量集合算差集，无 200 截断伪出池）。"""
        week_dates = self._get_week_range(date)
        prev_week_dates = self._prev_week_dates(date)
        return self._period_view('week', date, week_dates, prev_week_dates,
                                 week_dates[0] if week_dates else date, 'week_start')

    def get_month_view(self, date: str) -> Dict:
        """月视图（v7.30: 全量集合算差集）。"""
        month_dates = self._get_month_range(date)
        curr_month = date[:7]
        prev_month, prev_dates = None, []
        try:
            curr_idx = self.all_dates.index(date)
            for i in range(curr_idx - 1, -1, -1):
                d = self.all_dates[i]
                if not d.startswith(curr_month):
                    prev_month = d[:7]
                    break
        except Exception:  # noqa: BLE001
            logger.debug('月视图上一期定位失败: %s', date)
        if prev_month:
            prev_dates = [d for d in self.all_dates if d.startswith(prev_month)]
        return self._period_view('month', date, month_dates, prev_dates,
                                 date[:7], 'month')

    def get_year_view(self, date: str) -> Dict:
        """年视图（v7.30: 全量集合算差集）。"""
        year_dates = self._get_year_range(date)
        prev_year = str(int(date[:4]) - 1)
        prev_dates = [d for d in self.all_dates if d.startswith(prev_year)]
        return self._period_view('year', date, year_dates, prev_dates,
                                 date[:4], 'year')

    def calculate_status(self, stock_code: str, current_date: str, view: str = 'day') -> str:
        """
        计算股票状态:
        - new: 新入池 (本周期新出现)
        - current: 当前持仓 (持续在池)
        - out: 已出池 (本周期调出)
        """
        try:
            curr_idx = self.all_dates.index(current_date)
        except Exception:
            logger.exception("聚合视图数据失败")
            return 'current'

        if view == 'day':
            # 日视图：和前一天对比
            if curr_idx > 0:
                prev_date = self.all_dates[curr_idx - 1]
                prev_stocks = set(s.get('stock', '') or s.get('code', '') for s in self.daily_data.get(prev_date, []))
                curr_stocks = set(s.get('stock', '') or s.get('code', '') for s in self.daily_data.get(current_date, []))

                if stock_code in curr_stocks and stock_code not in prev_stocks:
                    return 'new'
                elif stock_code in curr_stocks:
                    return 'current'
                return 'out'

        elif view == 'week':
            # 周视图：和上一周所有交易日对比
            week_dates = self._get_week_range(current_date)
            if not week_dates:
                return 'current'
            # V5.3.14 (T-SP.P0.2): 统一上一周口径
            prev_week_dates = self._prev_week_dates(current_date)

            prev_stocks = set()
            curr_stocks = set()
            for d in prev_week_dates:
                prev_stocks.update(s.get('stock', '') or s.get('code', '') for s in self.daily_data.get(d, []))
            for d in week_dates:
                curr_stocks.update(s.get('stock', '') or s.get('code', '') for s in self.daily_data.get(d, []))

            if stock_code in curr_stocks and stock_code not in prev_stocks:
                return 'new'
            elif stock_code in curr_stocks:
                return 'current'
            return 'out'

        elif view == 'month':
            # 月视图：和上个月对比 (V4.7: 用周期集合缓存)
            curr_month = current_date[:7]
            prev_month = None
            for i in range(curr_idx, -1, -1):
                d = self.all_dates[i]
                if not d.startswith(curr_month):
                    prev_month = d[:7]
                    break
            if prev_month:
                prev_stocks = self._period_set('month', prev_month)
                curr_stocks = self._period_set('month', curr_month)

                if stock_code in curr_stocks and stock_code not in prev_stocks:
                    return 'new'
                elif stock_code in curr_stocks:
                    return 'current'
                return 'out'

        elif view == 'year':
            # 年视图：和去年对比 (V4.7: 用周期集合缓存, O(D×S) → O(N))
            curr_year = current_date[:4]
            prev_year = str(int(curr_year) - 1)
            prev_stocks = self._period_set('year', prev_year)
            curr_stocks = self._period_set('year', curr_year)

            if stock_code in curr_stocks and stock_code not in prev_stocks:
                return 'new'
            elif stock_code in curr_stocks:
                return 'current'
            return 'out'

        return 'current'

    # ─── V4.9.4: 入池/出池对比基准 — 上一交易日(非日历昨天) ───
    def get_prev_trading_date(self, date: str) -> Optional[str]:
        """返回 date 的"上一交易日"(all_dates 前一项; 周末/节假日自动跳过).

        供日视图/入池出池对比使用: 周一 8/31 的基准是上周五 8/28, 而非周日 8/30.
        """
        try:
            idx = self.all_dates.index(date)
        except ValueError:
            return None
        return self.all_dates[idx - 1] if idx > 0 else None

    def is_inherited_day(self, date: str) -> bool:
        """当日是否"继承"上一交易日持仓（尚未生成当日自有矩阵）。

        v7.27 (FR-5): 改为来源判定 —— 真实持仓日期(real_dates)一律非继承;
        非真实日期但当日有沿用的股票集合且存在上一交易日 → 继承。
        修复旧实现"集合恰好与上一日相同就判继承"，把「真实未调仓」误判为继承(new=0)。
        """
        if date in self.real_dates:
            return False
        prev = self.get_prev_trading_date(date)
        if not prev:
            return False
        return bool(self.daily_data.get(date))

    def has_own_data(self, date: str) -> bool:
        """v7.30: 当日是否存在自身产物（含合法空结果）。"""
        return date in self._own_set()

    def get_frozen_sets(self, date: str) -> Optional[Dict]:
        """v7.30 FR-4: 对外暴露冻结集合（缺失返回 None）。"""
        return self._frozen_day(date)
    def is_backfilled(self, date: str) -> bool:
        """v7.27 (FR-4): 当日持仓是否由开盘前补齐生成（holdings/{date}/.backfilled 标记）。"""
        try:
            import paths
            marker = os.path.join(paths.DATA_DIR, 'holdings', str(date)[:10], '.backfilled')
            return os.path.isfile(marker)
        except Exception:
            return False


def pool_changes_between(curr_codes, prev_codes):
    """v7.16 FR-3: 新入池/出池的唯一口径 — 当日集合 − 上一交易日集合。

    日历与总览共用此函数, 消除两处实现漂移。继承日两集合相同 → 差集为空,
    调用方应配合 data_inherited 明示, 而非把 0 误读为"当日无新增"。
    """
    curr = set(c for c in (curr_codes or []) if c)
    prev = set(c for c in (prev_codes or []) if c)
    return {'new': sorted(curr - prev), 'out': sorted(prev - curr)}


# 全局实例
views_aggregator = ViewsAggregator()
