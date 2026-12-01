#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
行业轮动策略 (内置策略)
"""
import logging
from typing import List

import pandas as pd

from strategy_sdk.base import COMMON_TRADING_PARAMS, BaseStrategy, ParamSpec, StrategyContext, FactorSpec

logger = logging.getLogger(__name__)


def _prev_trading_day(as_of: str, back: int) -> str:
    """回退 back 个自然日(近似交易日)的日期 YYYY-MM-DD, 用于取数窗口起点"""
    from datetime import datetime, timedelta
    try:
        d = datetime.strptime(str(as_of), '%Y-%m-%d') - timedelta(days=back)
        return d.strftime('%Y-%m-%d')
    except (ValueError, TypeError):
        return str(as_of)


class SectorRotationStrategy(BaseStrategy):
    id = "sector_rotation"
    name = "行业轮动"
    version = "0.2.0"
    description = "行业轮动: 参数化模板, 因子逻辑由研究端注入"
    ptrade_template = "sector_rotation.py.j2"
    # v3.23: 扫描/回测用股票池(真实可交易, 供 get_panel 取数)
    universe = ['600000.SH', '600004.SH', '600519.SH', '601318.SH', '600036.SH', '601166.SH', '600030.SH', '601888.SH']

    param_specs: List[ParamSpec] = [
        ParamSpec(key="sector_k", label="行业数K", type="int", default=5, min=2, max=20, step=1, ptrade_var="sector_k"),
        ParamSpec(key="stock_per_sector", label="每行业选股数", type="int", default=4, min=1, max=20, step=1, ptrade_var="stock_per_sector"),
        ParamSpec(key="momentum_window", label="动量回看窗口", type="int", default=60, min=10, max=250, step=10, ptrade_var="momentum_window"),
    ] + list(COMMON_TRADING_PARAMS)

    # V4.0 M2-2: 因子研究支持 — 行业轮动核心因子(动量), IC/分层端点可研究
    factor_specs: List[FactorSpec] = [
        FactorSpec('mom60', 'technical', ['close'], {'lookback': 60, 'direction': 'high'}),
    ]

    def generate_signals(self, ctx: StrategyContext) -> pd.DataFrame:
        """行业轮动: 行业动量 → TopK 行业 → 行业内动量 TopN → 等权持仓

        v7.28 (FR-7.28-C3) 口径修复:
        - 行业分类接真实映射(industry_map: 缓存/tushare/名称关键词), 不再按代码前缀分 4 类;
        - 行业动量改为「区间收益率」而非收盘价水平。

        降级: 行业映射覆盖率不足时记录 warning, 未分类归入"未分类"并仍按收益排序,
        不静默伪造行业。
        """
        window = int(ctx.params.get("momentum_window", 60))
        start = _prev_trading_day(ctx.as_of, window + 10)
        panel = ctx.panel(["close"], start=start, universe=self.universe)
        if panel is None or panel.empty:
            return pd.DataFrame()
        close = panel["close"].unstack(level=1).astype(float).sort_index()
        if close.empty:
            return pd.DataFrame()
        dates = list(close.index)
        symbols = list(close.columns)
        sector_k = int(ctx.params.get("sector_k", 5))
        per_sector = int(ctx.params.get("stock_per_sector", 4))
        holdings = pd.DataFrame(0.0, index=dates, columns=symbols)

        # 研究池(8 只)不做网络拉取; 全市场(>=100)才尝试权威行业分类
        try:
            from industry_map import get_industry_map, industry_coverage
            ind_map = get_industry_map(symbols, allow_fetch=len(symbols) >= 100)
            cov = industry_coverage(ind_map)
            if cov["coverage"] < 0.5:
                logger.warning("行业映射覆盖率不足(%.0f%%), 未分类按收益参与排序",
                               cov["coverage"] * 100)
        except Exception as e:
            logger.warning("行业映射不可用, 全部归入未分类: %s", e)
            ind_map = {s: "未分类" for s in symbols}

        for i, d in enumerate(dates):
            base = close.iloc[max(0, i - window)]
            ret = (close.iloc[i] / base - 1.0).replace([float("inf"), float("-inf")], float("nan")).dropna()
            if len(ret) < 2:
                continue
            ind_score = {}
            for code, r in ret.items():
                ind = ind_map.get(code, "未分类")
                ind_score.setdefault(ind, []).append(float(r))
            ind_rank = sorted(((ind, sum(v) / len(v)) for ind, v in ind_score.items()),
                              key=lambda kv: kv[1], reverse=True)[:sector_k]
            picks = []
            for ind, _ in ind_rank:
                members = [c for c in ret.index if ind_map.get(c, "未分类") == ind]
                sub = ret[members].sort_values(ascending=False).head(per_sector)
                picks.extend(sub.index.tolist())
            if not picks:
                continue
            w = 1.0 / len(picks)
            for s in picks:
                holdings.at[d, s] = w
        return holdings
