#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
市场行情数据模块
获取中国各交易市场指数数据
"""
import numpy as np
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, date
import logging
from paths import MARKET_CACHE_FILE as CACHE_FILE
import stock_calendar

logger = logging.getLogger(__name__)

# 主要指数配置
INDEX_CONFIG = {
    'sh': {
        'code': '000001.SH',
        'name': '上证指数',
        'market': '上海'
    },
    'sz': {
        'code': '399001.SZ',
        'name': '深证成指',
        'market': '深圳'
    },
    'cyb': {
        'code': '399006.SZ',
        'name': '创业板指',
        'market': '创业板'
    },
    'kc': {
        'code': '000688.SH',
        'name': '科创50',
        'market': '科创板'
    },
    'hs300': {
        'code': '000300.SH',
        'name': '沪深300',
        'market': '全市场'
    },
    'zz500': {
        'code': '000905.SH',
        'name': '中证500',
        'market': '全市场'
    }
}

# 中国股市交易时间
TRADING_START = (9, 30)   # 09:30
TRADING_MID = (11, 30)   # 11:30
TRADING_RESTART = (13, 0) # 13:00
TRADING_END = (15, 0)     # 15:00

# v7.25 FR-6: 行情时效口径
MARKET_REFRESH_INTERVAL = 20       # 交易时段刷新间隔（秒，PRD 要求 15–30s）
POST_CLOSE_RETRY = 60              # 收盘确认窗口短 TTL（秒）
POST_CLOSE_CONFIRM_START = (15, 5) # 15:05 起短 TTL 重试直至确认当日 trade_date
HISTORICAL_CACHE_TTL = 7 * 86400   # 指定历史日期的指数数据（不随时间变化）


class _IndexFlight:
    """FR-759-D04: 同 key 指数取数单飞任务（不引入新缓存底座，仅合并并发请求）"""
    __slots__ = ('event', 'value')

    def __init__(self):
        self.event = threading.Event()
        self.value = None


def _now():
    """当前时间（单点可替换，便于单测注入 mock 时钟）"""
    return datetime.now()


def _as_date(value):
    """datetime/date → date"""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return _now().date()


def is_trading_day(date=None):
    """判断是否为交易日（v7.25 FR-6: 统一走交易日历，覆盖法定节假日）"""
    d = _as_date(date) if date is not None else _now().date()
    try:
        return bool(stock_calendar.is_trade_day(d))
    except Exception:  # noqa: BLE001 — 日历不可用时不阻塞行情链路
        logger.warning("交易日历不可用, 回退 weekday", exc_info=True)
        return d.weekday() < 5


def _next_trade_date(d):
    """返回 d 之后的下一个交易日（节假日跳过）"""
    try:
        return stock_calendar.next_trade_day(d)
    except Exception:  # noqa: BLE001
        cursor = d
        for _ in range(30):
            cursor = cursor + timedelta(days=1)
            if cursor.weekday() < 5:
                return cursor
        return cursor


def is_trading_hours(now=None):
    """判断是否在交易时间内"""
    if now is None:
        now = _now()

    if not is_trading_day(now):
        return False

    current_time = (now.hour, now.minute)

    # 早盘: 9:30 - 11:30
    morning_trading = TRADING_START <= current_time <= TRADING_MID
    # 午盘: 13:00 - 15:00
    afternoon_trading = TRADING_RESTART <= current_time <= TRADING_END

    return morning_trading or afternoon_trading


def get_cache_duration(now=None, confirmed=False):
    """获取缓存有效期（秒）

    v7.25 FR-6:
    - 交易时段 20s（PRD 15–30s）
    - 午休/刚收盘（15:00–15:05）短 TTL，触发一次补刷
    - 15:05 起未确认当日 trade_date → 60s 短 TTL 重试；确认后转长 TTL 至下一交易日 9:25
    - 非交易日/节假日后按交易日历跳到下一交易日 9:25，不缓存到错误日期
    """
    if now is None:
        now = _now()

    # 非交易日：缓存到下一交易日 9:25
    if not is_trading_day(now):
        nxt = _next_trade_date(now.date())
        target = datetime(nxt.year, nxt.month, nxt.day, 9, 25)
        return max(60, int((target - now).total_seconds()))

    current_time = (now.hour, now.minute)

    if is_trading_hours(now):
        return MARKET_REFRESH_INTERVAL

    # 交易日、开盘前
    if current_time < TRADING_START:
        if current_time < (9, 25):
            target = now.replace(hour=9, minute=25, second=0, microsecond=0)
            return max(MARKET_REFRESH_INTERVAL, int((target - now).total_seconds()))
        return MARKET_REFRESH_INTERVAL  # 9:25–9:30 等待开盘

    # 收盘确认窗口（15:05+）：未确认当日终值则短 TTL 重试
    if current_time >= POST_CLOSE_CONFIRM_START:
        if not confirmed:
            return POST_CLOSE_RETRY
        nxt = _next_trade_date(now.date())
        target = datetime(nxt.year, nxt.month, nxt.day, 9, 25)
        return max(60, int((target - now).total_seconds()))

    # 午休（11:30–13:00）或 15:00–15:05：短 TTL，各补刷一次
    return POST_CLOSE_RETRY



class MarketData:
    """市场行情数据获取类"""

    def __init__(self):
        self.cache = self._load_cache()
        # FR-759-D01: 指数取数并发化后，self.cache 与磁盘落盘会被多线程并发访问
        self._cache_lock = threading.RLock()
        self._flight_lock = threading.Lock()
        self._flights = {}  # cache_key -> _IndexFlight
        # 使用统一数据源管理器
        from data_sources import data_source_manager
        self.ds_manager = data_source_manager
        # 向后兼容：标记 tushare 可用性
        self.tushare_available = 'tushare' in data_source_manager._clients
        self.pro = data_source_manager._clients.get('tushare', None)
        logger.info(f"✅ MarketData 初始化完成，数据源: {list(data_source_manager._clients.keys())}")

    def update_tushare_token(self, token: str):
        """动态更新 Tushare Token"""
        if token and token != getattr(self, 'tushare_token', ''):
            self.tushare_token = token
            try:
                import tushare as ts
                ts.set_token(token)
                self.tushare_available = True
                return True, "Token 更新成功"
            except Exception as e:
                self.tushare_available = False
                return False, f"Token 更新失败: {str(e)}"
        return True, "无需更新"

    def test_tushare_connection(self) -> dict:
        """测试 Tushare 连接（向后兼容）"""
        return self.test_datasource_connection('tushare')

    def test_datasource_connection(self, source_name: str = 'tushare') -> dict:
        """测试指定数据源连接"""
        return self.ds_manager.test_connection(source_name)

    def _load_cache(self):
        """加载缓存"""
        if os.path.exists(CACHE_FILE):
            try:
                with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                logger.exception("获取K线数据异常")
                pass
        return {}

    def _save_cache(self):
        """保存缓存（锁内快照 + 原子替换，避免并发写坏 JSON）"""
        with self._cache_lock:
            # v3.15.1: default=str 兜底 — 任何未被规范化的 date/datetime 不阻塞落盘
            payload = json.dumps(self.cache, ensure_ascii=False, indent=2, default=str)
        os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
        tmp = f"{CACHE_FILE}.{os.getpid()}.{threading.get_ident()}.tmp"
        try:
            with open(tmp, 'w', encoding='utf-8') as f:
                f.write(payload)
            os.replace(tmp, CACHE_FILE)
        finally:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError as exc:
                    logger.warning("清理缓存临时文件失败: %s", exc)

    def _is_cache_valid(self, cache_key, historical=False):
        """检查缓存是否有效

        v7.25 FR-6: 收盘后以缓存数据的 trade_date 是否等于今日判定 "已确认当日终值" —
        未确认则短 TTL 重试，确认后转长 TTL，避免把旧收盘价锁一整晚。
        指定历史日期的数据不随时间变化，使用固定长 TTL。
        """
        with self._cache_lock:
            if cache_key not in self.cache:
                return False
            cache_data = self.cache[cache_key]
        try:
            cache_time = datetime.fromisoformat(cache_data['fetch_time'])
        except (KeyError, TypeError, ValueError):
            return False
        now = _now()

        if historical:
            return (now - cache_time).total_seconds() < HISTORICAL_CACHE_TTL

        data = cache_data.get('data') or {}
        confirmed = str(data.get('trade_date') or '') == now.strftime('%Y%m%d')
        cache_duration = get_cache_duration(now, confirmed=confirmed)
        return (now - cache_time).total_seconds() < cache_duration

    def get_index_daily(self, ts_code, trade_date=None):
        """获取指数日线数据（缓存读写持锁 + 同 key 单飞 + 上游取数并发）"""
        cache_key = f"index_{ts_code}_{trade_date or 'latest'}"

        # 快路径：缓存有效
        with self._cache_lock:
            if self._is_cache_valid(cache_key, historical=bool(trade_date)):
                return self.cache[cache_key]['data']

        # 同 key 并发合并：避免多个工作线程同时击穿缓存打同一指数
        with self._flight_lock:
            flight = self._flights.get(cache_key)
            if flight is None:
                flight = _IndexFlight()
                self._flights[cache_key] = flight
                leader = True
            else:
                leader = False
        if not leader:
            flight.event.wait(timeout=30)
            return flight.value if flight.value is not None else self._get_mock_data(ts_code)

        try:
            # 使用统一数据源管理器
            result = self.ds_manager.get_index_daily(ts_code, trade_date)
            if result:
                # v3.15.1: 实时源 trade_date 可能为 datetime.date (tushare/akshare) —
                # 归一化字符串, 否则写缓存 (json.dump) 与 API 响应序列化双双 500
                if isinstance(result.get('trade_date'), (datetime, date)):
                    result['trade_date'] = result['trade_date'].strftime('%Y%m%d')
                # 存入缓存
                with self._cache_lock:
                    self.cache[cache_key] = {
                        'fetch_time': _now().isoformat(),
                        'data': result
                    }
                    self._save_cache()
                flight.value = result
                return result

            # 所有数据源都失败，使用模拟数据
            flight.value = self._get_mock_data(ts_code)
            return flight.value
        finally:
            with self._flight_lock:
                self._flights.pop(cache_key, None)
            flight.event.set()

    def _get_mock_data(self, ts_code):
        """生成模拟数据（API不可用时）"""
        # 固定随机种子，同一天返回相同结果；局部 RandomState 避免并发调用污染全局随机状态
        rng = np.random.RandomState(int(_now().strftime('%Y%m%d')) + hash(ts_code) % 100000)
        # 基础点位映射
        base_points = {
            '000001.SH': 4135,
            '399001.SZ': 12300,
            '399006.SZ': 2750,
            '000688.SH': 1050,
            '000300.SH': 5300,
            '000905.SH': 7800,
        }
        base = base_points.get(ts_code, 3000)

        # 随机波动 ±2%
        change_pct = rng.uniform(-0.02, 0.02)
        point = base * (1 + change_pct)
        change_amount = base * change_pct

        return {
            'ts_code': ts_code,
            'trade_date': _now().strftime('%Y%m%d'),
            'close': round(point, 2),
            'pct_chg': round(change_pct * 100, 2),
            'change': round(change_amount, 2),
            'open': round(point * (1 + rng.uniform(-0.005, 0.005)), 2),
            'high': round(point * (1 + abs(rng.uniform(0, 0.01))), 2),
            'low': round(point * (1 - abs(rng.uniform(0, 0.01))), 2),
            'vol': round(rng.uniform(1000000, 5000000), 0),
            'amount': round(rng.uniform(100000, 500000), 0),
            'data_source': 'mock',
            'is_mock': True,
            'mock_reason': '所有数据源(sxsc-tushare/tushare/akshare)均不可用'
        }

    def _fetch_all_indices(self, date=None, configs=None):
        """并发拉取全部指数，返回 [(idx_key, config, index_data), ...] 且保持 INDEX_CONFIG 顺序。"""
        items = list(INDEX_CONFIG.items() if configs is None else configs)

        def _fetch(item):
            idx_key, config = item
            return idx_key, config, self.get_index_daily(config['code'], date)

        with ThreadPoolExecutor(max_workers=min(len(items), 8)) as pool:
            return list(pool.map(_fetch, items))

    def refresh_market_indices(self, trade_date=None):
        """强制刷新全部指数（忽略缓存），供收盘/盘前调度使用。

        返回 (ok, detail)：ok=至少一个指数拿到真实数据；detail 描述是否确认当日终值。
        mock 数据不会被写入持久缓存。
        """
        with self._cache_lock:
            for config in INDEX_CONFIG.values():
                cache_key = f"index_{config['code']}_{trade_date or 'latest'}"
                self.cache.pop(cache_key, None)
        results = [row[2] for row in self._fetch_all_indices(trade_date)]
        self._save_cache()
        today = _now().strftime('%Y%m%d')
        real = [r for r in results if r and r.get('data_source') != 'mock']
        confirmed = bool(real) and all(str(r.get('trade_date') or '') == today for r in real)
        if not real:
            return False, '数据源不可用（返回模拟数据）'
        return True, ('已确认当日终值' if confirmed else '已刷新但未确认当日终值')

    def get_market_overview(self, date=None):
        """获取市场概览数据"""
        now = _now()
        is_trading = is_trading_day(now)
        in_trading_hours = is_trading_hours(now)

        overview = {
            'date': now.strftime('%Y-%m-%d %H:%M:%S'),
            'update_time': now.isoformat(),
            'is_trading_day': is_trading,
            'in_trading_hours': in_trading_hours,
            'cache_duration': get_cache_duration(now),
            'next_refresh_seconds': get_cache_duration(now),
            'indices': []
        }

        # FR-759-D01: 6 个指数上游取数并发化（原串行 6×上游超时 = 10s 级）
        for idx_key, config, index_data in self._fetch_all_indices(date):
            overview['indices'].append({
                'id': idx_key,
                'code': config['code'],
                'name': config['name'],
                'market': config['market'],
                'close': index_data.get('close', 0),
                'pct_chg': index_data.get('pct_chg', 0),
                'change': index_data.get('change', 0),
                'vol': index_data.get('vol', 0),
                'amount': index_data.get('amount', 0),
                'is_mock': bool(index_data.get('is_mock') or index_data.get('data_source') == 'mock'),
                'data_source': index_data.get('data_source', 'unknown'),
                'mock_reason': index_data.get('mock_reason', ''),
                'trade_date': index_data.get('trade_date', '')
            })

        # v7.25 FR-6: 顶层模拟标识 + 数据源汇总 + 当日终值确认状态（供前端展示）
        sources = sorted({i['data_source'] for i in overview['indices'] if i['data_source']})
        overview['is_mock'] = any(i['is_mock'] for i in overview['indices'])
        overview['data_source'] = sources[0] if len(sources) == 1 else ('mixed' if sources else 'unknown')
        real = [i for i in overview['indices'] if not i['is_mock']]
        overview['confirmed'] = bool(real) and all(i['trade_date'] == now.strftime('%Y%m%d') for i in real)
        # 计算整体市场情绪
        chg_list = [idx['pct_chg'] for idx in overview['indices']]
        avg_chg = np.mean(chg_list)
        if avg_chg > 1:
            sentiment = 'bull'
            sentiment_text = '普涨行情'
        elif avg_chg > 0:
            sentiment = 'weak_bull'
            sentiment_text = '震荡偏强'
        elif avg_chg > -1:
            sentiment = 'weak_bear'
            sentiment_text = '震荡偏弱'
        else:
            sentiment = 'bear'
            sentiment_text = '普跌行情'

        overview['market_sentiment'] = {
            'type': sentiment,
            'text': sentiment_text,
            'avg_pct_chg': round(float(avg_chg), 2)
        }

        return overview


# 全局实例
market_data = MarketData()


if __name__ == '__main__':
    # 测试
    overview = market_data.get_market_overview()
    logger.info(json.dumps(overview, ensure_ascii=False, indent=2))


# ===== K线数据获取 =====


def get_kline_data(ts_code, period='daily', limit=60, max_points=None):
    """获取K线数据（支持股票和指数），通过统一数据源管理器。
    V5.0.7 (T-5.0.74): max_points 非空且数据超过时按 close LTTB 降采样 (年视图/长周期场景)。"""
    try:
        from data_sources import data_source_manager
        result = data_source_manager.get_kline_data(ts_code, period, limit)
        if result and result.get('data'):
            data = result['data']
            if max_points is not None and len(data) > max_points:
                from downsample import downsample_kline
                data = downsample_kline(data, max_points)
            return data  # 直接返回 kline 数组列表，与旧接口兼容
        return None
    except Exception as e:
        import logging
        logging.error(f"获取K线数据失败 {ts_code} {period}: {e}")
        return None
