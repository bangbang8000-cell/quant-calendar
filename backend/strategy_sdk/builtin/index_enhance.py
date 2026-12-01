#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
指数增强策略 (内置策略)
"""
import logging
from typing import List

import pandas as pd

from strategy_sdk.base import BaseStrategy, ParamSpec, StrategyContext, COMMON_TRADING_PARAMS, FactorSpec

logger = logging.getLogger(__name__)


def _prev_trading_day(as_of: str, back: int) -> str:
    """回退 back 个自然日(近似交易日)的日期 YYYY-MM-DD, 用于取数窗口起点"""
    from datetime import datetime, timedelta
    try:
        d = datetime.strptime(str(as_of), '%Y-%m-%d') - timedelta(days=back)
        return d.strftime('%Y-%m-%d')
    except (ValueError, TypeError):
        return str(as_of)


class IndexEnhanceStrategy(BaseStrategy):
    id = "index_enhance"
    name = "指数增强"
    version = "0.2.0"
    description = "指数增强: 参数化模板, 因子逻辑由研究端注入"
    ptrade_template = "index_enhance.py.j2"
    # v3.23: 扫描/回测用股票池(真实可交易, 供 get_panel 取数)
    universe = ['600000.SH', '600004.SH', '600519.SH', '601318.SH', '600036.SH', '601166.SH', '600030.SH', '601888.SH']

    param_specs: List[ParamSpec] = [
        ParamSpec(key="benchmark", label="基准指数", type="enum", default="000300.SH", options=["000300.SH", "000905.SH", "000852.SH"], ptrade_var="benchmark"),
        ParamSpec(key="excess_target", label="超额收益目标", type="float", default=0.05, min=0.0, max=0.5, step=0.01, ptrade_var="excess_target"),
        ParamSpec(key="tracking_error_max", label="跟踪误差上限", type="float", default=0.05, min=0.01, max=0.2, step=0.01, ptrade_var="tracking_error_max"),
        ParamSpec(key="industry_neutral", label="行业中性", type="bool", default=True, ptrade_var="industry_neutral"),
    ] + list(COMMON_TRADING_PARAMS)

    # V4.0 M2-2: 因子研究支持 — 指数增强动量+估值双因子
    factor_specs: List[FactorSpec] = [
        FactorSpec('mom60', 'technical', ['close'], {'lookback': 60, 'direction': 'high'}),
        FactorSpec('pe', 'valuation', ['pe'], {'direction': 'low'}),
        FactorSpec('pb', 'valuation', ['pb'], {'direction': 'low'}),
    ]

    def generate_signals(self, ctx: StrategyContext) -> pd.DataFrame:
        """指数增强: 收益率动量 + 估值双因子合成打分 → 行业中性下 TopN 等权持仓

        v7.28 (FR-7.28-C2) 口径修复:
        - 动量改为「区间收益率」(原为收盘价水平的 z 分数, 会误判高价股);
        - 基准(benchmark)真实参与: 动量取「个股区间收益 − 基准区间收益」的超额动量,
          基准不可达时退化为全市场相对强弱并告警(不输出超额结论);
        - 行业中性改用真实行业映射(industry_map), 不再按代码前缀分 4 类。

        跟踪误差上限仅用于持仓分散度(tracking_error_max 越小持股越多),
        实盘跟踪误差约束在回测/实盘模板生效(见口径卡 known_limits)。
        """
        window = 60
        start = _prev_trading_day(ctx.as_of, window + 10)
        panel = ctx.panel(["close", "pe", "pb"], start=start, universe=self.universe)
        if panel is None or panel.empty:
            return pd.DataFrame()
        close = panel["close"].unstack(level=1).astype(float).sort_index()
        if close.empty:
            return pd.DataFrame()
        dates = list(close.index)
        symbols = list(close.columns)
        top_n = int(ctx.params.get("top_n", 20))
        te_max = float(ctx.params.get("tracking_error_max", 0.05))
        industry_neutral = bool(ctx.params.get("industry_neutral", True))
        bench_code = str(ctx.params.get("benchmark") or "000300.SH")
        # 跟踪误差上限 → 持仓数量下限(越小越分散): n >= max(5, 1/te_max * 2)
        min_hold = max(5, int(round(1.0 / max(te_max, 0.02) * 2)))
        holdings = pd.DataFrame(0.0, index=dates, columns=symbols)

        bench_ret = _benchmark_window_return(bench_code, window)
        if bench_ret is None:
            logger.warning("基准 %s 区间收益不可达, 动量退化为全市场相对强弱(不输出超额)",
                           bench_code)

        try:
            from industry_map import get_industry_map
            ind_map = get_industry_map(symbols, allow_fetch=len(symbols) >= 100)
        except Exception:
            ind_map = {s: "未分类" for s in symbols}

        def _z(series: pd.Series) -> pd.Series:
            s = series.dropna().astype(float)
            if len(s) < 2:
                return pd.Series(dtype=float)
            m, sd = s.mean(), s.std()
            if sd == 0 or sd != sd:
                return pd.Series(0.0, index=s.index)
            return (s - m) / sd

        for i, d in enumerate(dates):
            try:
                base = close.iloc[max(0, i - window)]
                ret = (close.iloc[i] / base - 1.0).replace(
                    [float("inf"), float("-inf")], float("nan")).dropna()
                if ret.empty:
                    continue
                excess = ret - bench_ret if bench_ret is not None else (ret - ret.mean())
                mom = _z(excess)
                val = pd.Series(dtype=float)
                if panel.index.nlevels >= 2:
                    try:
                        cross = panel.xs(d, level=0)
                        if "pe" in cross.columns:
                            pe = _z(cross["pe"])
                            if not pe.empty:
                                val = -pe  # 低 PE 得分高
                    except KeyError:
                        val = pd.Series(dtype=float)
                score = pd.concat([mom, val], axis=1).sum(axis=1).dropna()
                if score.empty:
                    continue
                if industry_neutral:
                    per = max(1, top_n // max(1, len({ind_map.get(s, "未分类") for s in score.index})))
                    picks = []
                    by_ind = {}
                    for s in score.index:
                        by_ind.setdefault(ind_map.get(s, "未分类"), []).append(s)
                    for ind, members in by_ind.items():
                        sub = score[members].sort_values(ascending=False).head(per)
                        picks.extend(sub.index.tolist())
                    picks = picks[:max(top_n, min_hold)]
                else:
                    picks = score.sort_values(ascending=False).head(max(top_n, min_hold)).index.tolist()
                if not picks:
                    continue
                w = 1.0 / len(picks)
                for s in picks:
                    holdings.at[d, s] = w
            except KeyError:
                logger.debug('index_enhance:跳过 (KeyError)')
                continue
        return holdings


def _benchmark_window_return(bench_code: str, window: int):
    """基准最近 window 个交易日的复利区间收益; 不可达返回 None。"""
    try:
        from benchmark import fetch_benchmark_series
        rets = fetch_benchmark_series(bench_code, None, None) or []
        tail = rets[-window:] if window and len(rets) > window else rets
        if not tail:
            return None
        cum = 1.0
        for r in tail:
            cum *= (1.0 + float(r))
        return cum - 1.0
    except Exception as e:
        logger.info("基准区间收益获取失败(%s): %s", bench_code, e)
        return None
