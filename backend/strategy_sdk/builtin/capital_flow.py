#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
资金流选股策略 (内置策略)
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


class CapitalFlowStrategy(BaseStrategy):
    id = "capital_flow"
    name = "资金流选股"
    version = "0.2.0"
    description = "资金流选股: 参数化模板, 因子逻辑由研究端注入"
    ptrade_template = "capital_flow.py.j2"
    # v3.23: 扫描/回测用股票池(真实可交易, 供 get_panel 取数)
    universe = ['600000.SH', '600004.SH', '600519.SH', '601318.SH', '600036.SH', '601166.SH', '600030.SH', '601888.SH']

    param_specs: List[ParamSpec] = [
        ParamSpec(key="flow_window", label="资金回看窗口", type="int", default=10, min=3, max=60, step=1, ptrade_var="flow_window"),
        ParamSpec(key="inflow_threshold", label="净流入阈值(万元)", type="float", default=5000, min=0, max=100000, step=500, ptrade_var="inflow_threshold"),
        ParamSpec(key="top_n", label="选股数", type="int", default=20, min=5, max=100, step=5, ptrade_var="top_n"),
    ] + list(COMMON_TRADING_PARAMS)

    # V4.0 M2-2: 因子研究支持 — 资金流主力净流入 + 动量回退
    factor_specs: List[FactorSpec] = [
        FactorSpec('capital_flow', 'capital', ['main_net_inflow'], {'lookback': 10, 'direction': 'high'}),
        FactorSpec('mom60', 'technical', ['close'], {'lookback': 60, 'direction': 'high'}),
    ]

    def generate_signals(self, ctx: StrategyContext) -> pd.DataFrame:
        """资金流选股: 主力净流入(按规模归一)横截面打分 → TopN 等权持仓

        v7.28 (FR-7.28-C4) 口径修复:
        - 净流入不再直接用绝对额排序(大市值单边占优), 改为「区间净流入 / 流通市值」;
          float_mv 缺失时降级为「净流入 / 成交额」, 两者都缺失才退回绝对额并告警;
        - flow_window 参数真实生效(区间累计净流入), 此前未使用。
        """
        window = int(ctx.params.get("flow_window", 10))
        start = _prev_trading_day(ctx.as_of, 70)
        panel = ctx.panel(["close", "main_net_inflow", "float_mv", "amount"],
                          start=start, universe=self.universe)
        if panel is None or panel.empty:
            return pd.DataFrame()
        dates = sorted(panel.index.get_level_values(0).unique())
        symbols = sorted(panel.index.get_level_values(1).unique())
        top_n = int(ctx.params.get("top_n", 20))
        threshold = float(ctx.params.get("inflow_threshold", 5000))
        holdings = pd.DataFrame(0.0, index=dates, columns=symbols)
        if 'main_net_inflow' not in panel.columns:
            return self._fallback_momentum(panel, dates, symbols, top_n, holdings)

        flow = panel['main_net_inflow'].unstack(level=1).astype(float).sort_index()
        flow = flow.reindex(dates)
        flow_sum = flow.rolling(window, min_periods=1).sum()
        norm, basis = _normalize_flow(panel, flow_sum, dates)
        logger.info("资金流口径: 净流入归一基准=%s, 窗口=%d", basis, window)

        for d in dates:
            try:
                score = norm.loc[d].dropna() if d in norm.index else pd.Series(dtype=float)
                if score.empty:
                    continue
                gate = flow_sum.loc[d]
                passed = score[gate.reindex(score.index) >= threshold]
                # 阈值过严导致空池时放宽(记录原因), 避免日历出现空池断崖
                if len(passed) < min(top_n, max(1, len(score) // 10)):
                    logger.info("%s 净流入阈值过滤后候选不足, 放宽为按归一净流入排序", d)
                    passed = score
                picks = passed.sort_values(ascending=False).head(top_n).index.tolist()
                if not picks:
                    continue
                w = 1.0 / len(picks)
                for s in picks:
                    holdings.at[d, s] = w
            except KeyError:
                logger.debug('capital_flow:跳过 (KeyError)')
                continue
        return holdings

    @staticmethod
    def _fallback_momentum(panel, dates, symbols, top_n, holdings):
        """资金流字段完全缺失 → 动量口径兜底(并告警)。"""
        logger.warning("资金流字段缺失, 回退动量口径 (capital_flow)")
        if 'close' not in panel.columns:
            return holdings
        close = panel['close'].unstack(level=1).astype(float).sort_index()
        for i, d in enumerate(dates):
            if d not in close.index:
                continue
            base = close.iloc[max(0, i - 20)]
            ret = (close.loc[d] / base - 1.0).replace(
                [float("inf"), float("-inf")], float("nan")).dropna()
            picks = ret.sort_values(ascending=False).head(top_n).index.tolist()
            if not picks:
                continue
            w = 1.0 / len(picks)
            for s in picks:
                holdings.at[d, s] = w
        return holdings


def _normalize_flow(panel, flow_sum, dates):
    """净流入归一: /流通市值 → /成交额 → 原值(降级)。返回 (norm_df, basis)。"""
    for field, basis in (("float_mv", "float_mv"), ("amount", "amount")):
        try:
            if field not in panel.columns:
                continue
            denom = panel[field].unstack(level=1).astype(float).sort_index().reindex(dates)
            denom = denom.replace(0.0, float("nan"))
            ratio = (flow_sum / denom).replace([float("inf"), float("-inf")], float("nan"))
            if ratio.notna().sum().sum() > 0:
                return ratio, basis
        except Exception as e:
            logger.debug("资金流归一字段 %s 不可用: %s", field, e)
    logger.warning("流通市值/成交额均不可用, 资金流回退绝对额口径")
    return flow_sum, "raw"
