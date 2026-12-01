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
        return {
            'total': len(result),
            'stocks': result[:200],  # 限制返回数量，前端加载更快
            'days_count': len(dates)
        }

    def get_day_view(self, date: str) -> Dict:
        """日视图（含已出池股票）

        v7.28 FR-7.28-B5: pool_size/in_pool_count 只统计当日在池股票,
        out_pool_count 单独统计已出池; total 保留为两者之和(旧前端兼容)。
        """
        cache_key = f"day_{date}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        stocks = self.daily_data.get(date, [])
        # v7.28 (FR-7.28-D3): 上一交易日在池集合 — 用于标注新入选/跌出
        prev_codes = set()
        try:
            _idx = self.all_dates.index(date)
            if _idx > 0:
                for _s in self.daily_data.get(self.all_dates[_idx - 1], []):
                    _c = _s.get('stock', '') or _s.get('code', '')
                    if _c:
                        prev_codes.add(_c)
        except ValueError:
            logger.debug("日视图: 日期不在 all_dates 中 %s", date)
        # 格式化当前持仓
        in_pool = []
        curr_codes = set()
        for s in stocks:
            code = s.get('stock', '') or s.get('code', '')
            if code:
                curr_codes.add(code)
                in_pool.append({
                    'code': code,
                    'name': s.get('name', ''),
                    'strategy_count': s.get('strategy_count', 1),
                    'strategies': s.get('strategies', []),
                    'days_count': 1,
                    'first_appear': date,
                    'last_appear': date,
                    'reason': 'held' if code in prev_codes else 'new'
                })
        # 收集已出池股票（前一日在池、当日不在池）
        out_pool = []
        try:
            curr_idx = self.all_dates.index(date)
            if curr_idx > 0:
                prev_date = self.all_dates[curr_idx - 1]
                for s in self.daily_data.get(prev_date, []):
                    code = s.get('stock', '') or s.get('code', '')
                    if code and code not in curr_codes:
                        out_pool.append({
                            'code': code,
                            'name': s.get('name', ''),
                            'strategy_count': s.get('strategy_count', 1),
                            'strategies': s.get('strategies', []),
                            'days_count': 1,
                            'first_appear': prev_date,
                            'last_appear': prev_date,
                            'reason': 'dropped'
                        })
        except Exception:
            logger.warning("操作异常 (v3.4.0-T8)")
            pass
        formatted = in_pool + out_pool
        # V4.9.4: 显式暴露"上一交易日"(入池/出池对比基准 = 交易日而非日历昨天, 周末/节假日自动跳过)
        _prev = self.get_prev_trading_date(date)
        _has_own = self.has_own_data(date)
        _inherited = self.is_inherited_day(date)
        _missing = (not _has_own) and (not _inherited)
        result = {
            'view': 'day',
            'date': date,
            'total': len(formatted),
            'pool_size': len(in_pool),
            'in_pool_count': len(in_pool),
            'out_pool_count': len(out_pool),
            'stocks': formatted,
            'prev_trading_date': _prev,
            'has_own_data': _has_own,
            'data_inherited': _inherited,
            'inherited_from': _prev if _inherited else None,
            'data_missing': _missing,
            'backfilled': self.is_backfilled(date),
            'provenance': self._provenance_map(date),
            'consensus': self._consensus_meta(date),
            'data_gaps': self._data_gaps(),
            # v7.28 (FR-7.28-F1/D3): 四池并列规模 + 进出池计数; 缺口日显式标注
            'strategy_pools': self._strategy_pools(date),
            'reason': 'data_missing' if _missing else None,
        }
        if _prev:
            if _inherited:
                result['note'] = (
                    date + ' 沿用 ' + _prev + ' 持仓'
                    '(当日尚未生成新持仓矩阵, 20:00 定时运行后自动更新)'
                )
            else:
                result['note'] = '入池/出池对比基准: 上一交易日 ' + _prev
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
        """v7.28 (FR-7.28-F1): 当日各策略池规模与进出池数量(四池并列数据)。"""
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
            pools.append({
                'name': name,
                'count': len(c),
                'in_count': len(c - b),
                'out_count': len(b - c),
            })
        pools.sort(key=lambda x: order.get(x['name'], 999))
        return pools

    def _enrich(self, result: Dict, date: str) -> Dict:
        """周期视图补齐 provenance/consensus/data_gaps (FR-7.28-B1/B3)。"""
        result['provenance'] = self._provenance_map(date)
        result['consensus'] = self._consensus_meta(date)
        result['data_gaps'] = self._data_gaps()
        return result

    def get_week_view(self, date: str) -> Dict:
        """周视图（含已出池股票）"""
        cache_key = f"week_{date}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        week_dates = self._get_week_range(date)
        result = self._aggregate_stocks(week_dates)
        result['view'] = 'week'
        result['week_start'] = week_dates[0] if week_dates else date
        self._enrich(result, date)
        # 收集已出池股票（前一周在池、本周不在池）
        try:
            # V5.3.14 (T-SP.P0.2): 统一上一周口径
            curr_idx = self.all_dates.index(date)
            prev_week_dates = self._prev_week_dates(date)
            prev_stocks = set()
            for d in prev_week_dates:
                for s in self.daily_data.get(d, []):
                    code = s.get('stock', '') or s.get('code', '')
                    if code:
                        prev_stocks.add(code)
            curr_codes = set(s['code'] for s in result['stocks'])
            out_codes = prev_stocks - curr_codes
            for code in out_codes:
                # 从历史数据中取最后一次出现的信息
                info = None
                for d in reversed(self.all_dates[:curr_idx]):
                    for s in self.daily_data.get(d, []):
                        if (s.get('stock', '') or s.get('code', '')) == code:
                            info = s
                            break
                    if info:
                        break
                if info:
                    result['stocks'].append({
                        'code': code,
                        'name': info.get('name', ''),
                        'strategy_count': info.get('strategy_count', 1),
                        'strategies': info.get('strategies', []),
                        'days_count': 1,
                        'first_appear': prev_week_dates[0] if prev_week_dates else d,
                        'last_appear': d if info else (prev_week_dates[-1] if prev_week_dates else date)
                    })
            result['total'] = len(result['stocks'])
        except Exception:
            logger.warning("操作异常 (v3.4.0-T8)")
            pass
        self._cache[cache_key] = result
        return result

    def get_month_view(self, date: str) -> Dict:
        """月视图（含已出池股票）"""
        cache_key = f"month_{date}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        month_dates = self._get_month_range(date)
        result = self._aggregate_stocks(month_dates)
        result['view'] = 'month'
        result['month'] = date[:7]
        self._enrich(result, date)
        # 收集已出池股票（上月有、本月没有的）
        curr_month = date[:7]
        try:
            curr_idx = self.all_dates.index(date)
            prev_month = None
            for i in range(curr_idx - 1, -1, -1):
                d = self.all_dates[i]
                if not d.startswith(curr_month):
                    prev_month = d[:7]
                    break
            if prev_month:
                prev_stocks = set()
                for d in self.all_dates:
                    if d.startswith(prev_month):
                        for s in self.daily_data.get(d, []):
                            code = s.get('stock', '') or s.get('code', '')
                            if code:
                                prev_stocks.add(code)
                curr_codes = set(s['code'] for s in result['stocks'])
                out_codes = prev_stocks - curr_codes
                for code in out_codes:
                    info = None
                    for d in reversed(self.all_dates):
                        if d.startswith(prev_month):
                            for s in self.daily_data.get(d, []):
                                if (s.get('stock', '') or s.get('code', '')) == code:
                                    info = s
                                    break
                            if info:
                                break
                    if info:
                        result['stocks'].append({
                            'code': code, 'name': info.get('name', ''),
                            'strategy_count': info.get('strategy_count', 1),
                            'strategies': info.get('strategies', []),
                            'days_count': 1,
                            'first_appear': d, 'last_appear': d
                        })
                result['total'] = len(result['stocks'])
        except Exception:
            logger.warning("操作异常 (v3.4.0-T8)")
            pass
        self._cache[cache_key] = result
        return result

    def get_year_view(self, date: str) -> Dict:
        """年视图（含已出池股票）"""
        cache_key = f"year_{date}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        year_dates = self._get_year_range(date)
        result = self._aggregate_stocks(year_dates)
        result['view'] = 'year'
        result['year'] = date[:4]
        self._enrich(result, date)
        # 收集已出池股票（去年有、今年没有）+ 新入池由 calculate_status 处理
        curr_year = date[:4]
        prev_year = str(int(curr_year) - 1)
        try:
            # V4.7 (性能): 复用周期集合缓存, 避免重建; out 全量上千只拖慢接口
            prev_stocks = self._period_set('year', prev_year)
            curr_codes = set(s['code'] for s in result['stocks'])
            out_codes = prev_stocks - curr_codes
            # V5.3.14 (T-SP.P1.4): 移除 [:200] 硬截断, out 全量返回 + out_total 供前端展示真实总数
            result['out_total'] = len(out_codes)
            for code in sorted(out_codes):
                info = None
                for d in reversed(self.all_dates):
                    if d.startswith(prev_year):
                        for s in self.daily_data.get(d, []):
                            if (s.get('stock', '') or s.get('code', '')) == code:
                                info = s
                                break
                        if info:
                            break
                if info:
                    result['stocks'].append({
                        'code': code, 'name': info.get('name', ''),
                        'strategy_count': info.get('strategy_count', 1),
                        'strategies': info.get('strategies', []),
                        'days_count': 1,
                        'first_appear': d, 'last_appear': d
                    })
            result['total'] = len(result['stocks'])
        except Exception:
            logger.warning("[warn] 操作异常 (v3.4.0-T8)")
            pass
        self._cache[cache_key] = result
        return result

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
        """当日是否存在真实持仓文件（parser.date_list，含引擎 overlay）。"""
        return date in self.real_dates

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
