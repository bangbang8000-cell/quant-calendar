#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""回测绩效指标（纯函数层）

v7.32-T1（M0 模块拆分）：从 ``backtest.py`` 抽出全部无状态指标计算，目的有二：

1. `backtest.py` 越过 700 行模块门禁（798 行），而 v7.32 批次 C 还要往里加
   bar 字段补齐逻辑，不先拆会二次返工；
2. 指标层与引擎（``BacktestEngine``）分开后，"成本/约束改动是否动了指标口径"
   可以被独立验证 —— 引擎只负责撮合，指标只负责算，边界清晰。

本模块**不得** import ``backtest``（否则成环）；``backtest`` 反向 re-export
本模块全部公开名字，保证 ``from backtest import compute_period_metrics`` 这类
存量调用（12 处）不改一行。
"""
from typing import Dict, List
import logging
import math

logger = logging.getLogger(__name__)

# ==================== 回测真实性 (FR-3.18.8 / T8) ====================

OUT_SAMPLE_RATIO = 0.2        # 后 20% 交易日为样本外
SENSITIVITY_PCTS = (-0.2, -0.1, 0.1, 0.2)  # 核心参数 ±10% / ±20% 扰动
OUTSAMPLE_RETURN_RATIO = 0.7  # 样本外收益 < 样本内 70% → 疑似过拟合
SENSITIVITY_SPREAD_RATIO = 0.5  # 参数扰动收益极差 > |基准| 50% → 过度敏感

# v7.24 FR-1: 回测最小样本门槛（用户决策：18 个自然月且 ≥360 有效交易日）
TRADING_DAYS_PER_MONTH = 20.0
MIN_SAMPLE_MONTHS = 18
MIN_SAMPLE_DAYS = 360


def split_insample_outsample(daily_returns, out_ratio: float = OUT_SAMPLE_RATIO):
    """按位置切分样本内/样本外 (默认后 20% 交易日为样本外)"""
    daily_returns = list(daily_returns)
    n = len(daily_returns)
    if n == 0:
        return [], []
    cut = int(n * (1 - out_ratio))
    cut = max(1, min(cut, n - 1))
    return daily_returns[:cut], daily_returns[cut:]


def compute_profit_factor(daily_returns, initial_capital: float = 1.0) -> float:
    """金额口径 profit_factor (v7.4 FR-7.4-5, 移植 KHunter 严谨口径)。

    PF = 盈利交易总金额 / 亏损交易总金额绝对值。按净值曲线的逐笔盈亏(金额)计算,
    而非简单胜率统计; 无亏损时返回 +inf, 无盈利时返回 0.0。
    """
    gains, losses = 0.0, 0.0
    equity = float(initial_capital)
    for r in daily_returns:
        if r is None:
            continue
        pnl = equity * float(r)  # 该笔盈亏金额(以期初净值计)
        equity *= (1 + float(r))
        if pnl > 0:
            gains += pnl
        elif pnl < 0:
            losses += abs(pnl)
    if losses == 0:
        return float('inf') if gains > 0 else 0.0
    return round(gains / losses, 4)


def kelly_fraction(win_rate: float, avg_win: float, avg_loss: float,
                   fraction: float = 0.5) -> float:
    """Kelly 建议仓位 (v7.4 FR-7.4-5, 移植 KHunter)。

    f* = W - (1-W)/R, R = 平均盈利/平均亏损; fraction=0.5 为半 Kelly(保守)。
    返回 [0, 1] 区间内的建议仓位, 参数非法返回 0(不造数)。
    """
    try:
        w = float(win_rate)
        aw, al = abs(float(avg_win)), abs(float(avg_loss))
        if not (0 <= w <= 1) or al <= 0 or aw <= 0:
            return 0.0
        r = aw / al
        f = w - (1 - w) / r
        f = max(0.0, min(1.0, f)) * float(fraction)
        return round(max(0.0, min(1.0, f)), 4)
    except (ValueError, TypeError):
        return 0.0


def compute_period_metrics(daily_returns, annual_trading_days: int = 252,
                           risk_free_rate: float = 0.03, dates=None,
                           require_min_sample: bool = False,
                           min_sample_months: float = MIN_SAMPLE_MONTHS,
                           min_sample_days: int = MIN_SAMPLE_DAYS) -> Dict:
    """由日收益率序列计算绩效指标（v7.24 FR-1：复利口径 + 样本门槛）。

    - total_return 一律按净值复利：期末净值 / 期初净值 - 1，禁止日收益算术和。
    - annual_return 使用复利净值与实际区间跨度；``require_min_sample=True`` 时
      样本不足（跨度 <18 自然月或有效交易日 <360）返回 ``None`` 并给出去因。
    - 默认 ``require_min_sample=False`` 保留旧调用方（因子分层/滚动评估等）语义。
    """
    rets = [float(r) for r in daily_returns if r is not None]
    n = len(rets)
    sample_months = _sample_months(dates, n)
    if n == 0:
        return {'total_return': 0.0, 'annual_return': None if require_min_sample else 0.0,
                'max_drawdown': 0.0, 'volatility': 0.0, 'sharpe_ratio': 0.0,
                'win_rate': 0.0, 'total_days': 0, 'sample_months': 0.0,
                'annual_return_reason': '无有效交易日' if require_min_sample else '',
                'annual_return_anomaly': False}
    equity, peak, max_dd = 1.0, 1.0, 0.0
    for r in rets:
        equity *= (1 + r)
        peak = max(peak, equity)
        max_dd = min(max_dd, (equity - peak) / peak)
    total = equity - 1.0
    samples_ok = sample_months >= min_sample_months and n >= min_sample_days
    years = n / float(annual_trading_days) if annual_trading_days else 0.0
    annual_reason = ''
    annual = None
    annual_anomaly = False
    try:
        annual = math.exp(math.log(equity) / years) - 1 if years > 0 and equity > 0 else 0.0
    except (OverflowError, ValueError):
        annual = None
        annual_reason = '年化数值溢出（收益异常），请核查样本与成交约束'
    if annual is not None and abs(annual) > 10:  # >1000%
        annual_anomaly = True
        annual_reason = '年化超过 1000%，请核查样本、成本与成交约束'
    if require_min_sample and not samples_ok:
        annual = None
        annual_reason = '样本不足（<18个月）'
    # v7.31 (FR-A8): 均值口径修正 —— 用算术平均日收益, 不用"复利总收益 / 天数"
    mean = sum(rets) / n
    std = (sum((r - mean) ** 2 for r in rets) / n) ** 0.5 if n > 1 else 0.0
    vol = std * (annual_trading_days ** 0.5)
    rf_daily = risk_free_rate / annual_trading_days
    sharpe = ((mean - rf_daily) / std * (annual_trading_days ** 0.5)) if (n > 1 and std > 0) else 0.0
    # v7.31 (FR-A8): Sortino —— 下行标准差 (目标收益 = 无风险日收益)
    downside = [min(r - rf_daily, 0.0) for r in rets]
    dd_std = (sum(d * d for d in downside) / n) ** 0.5 if n > 0 else 0.0
    sortino = ((mean - rf_daily) / dd_std * (annual_trading_days ** 0.5)) if (n > 1 and dd_std > 0) else 0.0
    win = sum(1 for r in rets if r > 0) / n * 100
    return {'total_return': round(total * 100, 2),
            'annual_return': None if annual is None else round(annual * 100, 2),
            'max_drawdown': round(max_dd * 100, 2), 'volatility': round(vol * 100, 2),
            'sharpe_ratio': round(sharpe, 2), 'sortino_ratio': round(sortino, 2),
            'win_rate': round(win, 2),
            'total_days': n, 'sample_months': sample_months,
            'annual_return_reason': annual_reason,
            'annual_return_anomaly': annual_anomaly}


def _sample_months(dates, n: int) -> float:
    """样本跨度（自然月）：有日期用首尾日期差，否则按 20 交易日/月估算。"""
    if dates and len(dates) >= 2:
        try:
            first = _parse_ymd(dates[0])
            last = _parse_ymd(dates[-1])
            if first and last and last >= first:
                return round((last - first).days / 30.4375, 2)
        except Exception:  # noqa: BLE001
            logger.debug('样本跨度解析失败，回退交易日估算', exc_info=True)
    return round(n / TRADING_DAYS_PER_MONTH, 2)


def _parse_ymd(value):
    from datetime import date as _date
    s = str(value or '').strip().replace('-', '').replace('/', '')[:8]
    if len(s) != 8 or not s.isdigit():
        return None
    try:
        return _date(int(s[:4]), int(s[4:6]), int(s[6:8]))
    except ValueError:
        return None


def sensitivity_analysis(base_value, evaluate, pcts=SENSITIVITY_PCTS) -> Dict:
    """对核心参数 ±pcts 扰动, 返回 {base, variants, min, max, spread_ratio}

    evaluate(pct) -> 扰动后指标值 (如总收益率); 数据不可用返回 None。
    """
    variants = {}
    for pct in pcts:
        try:
            variants[pct] = evaluate(pct)
        except Exception:
            variants[pct] = None
    values = [v for v in variants.values() if v is not None]
    lo = min(values) if values else None
    hi = max(values) if values else None
    spread_ratio = None
    if base_value is not None and values and abs(base_value) > 1e-9:
        spread_ratio = abs(hi - lo) / abs(base_value)
    return {'base': base_value, 'variants': variants, 'min': lo, 'max': hi, 'spread_ratio': spread_ratio}


def overfitting_assessment(in_metrics, out_metrics, sensitivity) -> Dict:
    """样本外收益显著低于样本内 或 参数过度敏感 → {overfit, reason} (FR-3.18.8)"""
    reasons = []
    in_ret = (in_metrics or {}).get('total_return', 0.0)
    out_ret = (out_metrics or {}).get('total_return', 0.0)
    if in_ret > 0 and out_ret < in_ret * OUTSAMPLE_RETURN_RATIO:
        reasons.append(f"样本外收益({out_ret}%)显著低于样本内({in_ret}%)")
    if sensitivity and sensitivity.get('spread_ratio') is not None and sensitivity['spread_ratio'] > SENSITIVITY_SPREAD_RATIO:
        reasons.append(f"核心参数扰动收益极差过大(spread={sensitivity['spread_ratio']:.2f})")
    return {'overfit': bool(reasons), 'reason': '；'.join(reasons)}


def attach_overfitting_analysis(result, out_ratio: float = OUT_SAMPLE_RATIO,
                                evaluate=None):
    """在回测结果上计算样本内/外收益 + 参数敏感性 + 过拟合警示 (FR-3.18.8)。

    v7.31 (FR-A1): 参数敏感性必须由 ``evaluate(pct) -> 指标值`` **真实重跑**得出。
    - ``evaluate`` 缺省时不再线性缩放伪造, 而是标记 ``available=False`` 并给出原因;
    - ``evaluate`` 返回 None 表示该扰动点数据不可用, 由 sensitivity_analysis 跳过,
      不补 0、不参与极差。
    """
    ins, outs = split_insample_outsample(result.daily_returns, out_ratio)
    result.insample_total_return = compute_period_metrics(ins)['total_return']
    result.outsample_total_return = compute_period_metrics(outs)['total_return']
    result.out_sample_ratio = out_ratio
    base_ret = float(result.total_return or 0.0)

    if evaluate is None:
        result.parameter_sensitivity = {
            'base': base_ret, 'variants': {}, 'min': None, 'max': None,
            'spread_ratio': None, 'available': False,
            'legacy_linear_approximation': False,
            'reason': '未注入参数重跑函数，敏感性不可计算（不再用线性缩放伪造）',
        }
    else:
        result.parameter_sensitivity = sensitivity_analysis(base_ret, evaluate)
        result.parameter_sensitivity['available'] = True
        result.parameter_sensitivity['legacy_linear_approximation'] = False
        if not result.parameter_sensitivity.get('variants'):
            result.parameter_sensitivity['reason'] = '所有扰动点数据不可用'

    assess = overfitting_assessment(
        {'total_return': result.insample_total_return},
        {'total_return': result.outsample_total_return},
        result.parameter_sensitivity,
    )
    result.overfit_warning = assess['overfit']
    result.overfit_reason = assess['reason']
    return result


def compute_monthly_returns(equity_curve: List[Dict]) -> Dict[str, float]:
    """由净值曲线算月度收益率 {YYYY-MM: pct}。

    首个月份的基准取该月首日净值（不臆造月初值），与 ``BacktestEngine``
    原实现逐字一致 —— 拆分只搬代码，不改口径。
    """
    monthly: Dict[str, float] = {}
    if len(equity_curve) < 2:
        return monthly
    month_data: Dict[str, List[float]] = {}
    for item in equity_curve:
        # v7.32: 撮合层给的日期是 YYYYMMDD（无横线），旧实现 ``date[:7]`` 会切出
        # '2026010' 这种假月份，导致"月度收益"实际是按 10 天分组。统一归一化。
        raw = str(item.get('date') or '').replace('-', '').replace('/', '')
        if len(raw) < 6:
            continue
        month = f'{raw[:4]}-{raw[4:6]}'
        month_data.setdefault(month, []).append(item['equity'])

    prev_equity = None
    for month in sorted(month_data.keys()):
        equities = month_data[month]
        if prev_equity is None:
            prev_equity = equities[0]
        month_return = (equities[-1] - prev_equity) / prev_equity * 100
        monthly[month] = round(month_return, 2)
        prev_equity = equities[-1]
    return monthly


def compute_max_drawdown(equity_curve: List[Dict]):
    """返回 (最大回撤百分比, 回撤持续天数)；与原 ``_calculate_max_drawdown`` 同口径。"""
    if not equity_curve:
        return 0.0, 0
    peak = 0
    max_dd = 0
    dd_start = 0
    max_dd_duration = 0
    for i, item in enumerate(equity_curve):
        equity = item['equity']
        if equity > peak:
            peak = equity
            dd_start = i
        drawdown = (peak - equity) / peak * 100
        if drawdown > max_dd:
            max_dd = drawdown
            max_dd_duration = i - dd_start
    return round(max_dd, 2), max_dd_duration
