#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""因子 IC 的窗口级统计与多重检验（纯函数层）

v7.32-T1（M0 模块拆分）从 ``factor_ic.py`` 抽出两段**无 IO、无 DataFrame**
的统计代码，动机同 ``backtest_metrics``：``factor_ic.py`` 已 707 行顶在门禁线上，
而 v7.32 批次 C 还要动它。

抽出范围：

1. **窗口级 IC 统计**：Spearman 秩相关 → 单日横截面 IC → 按 ``n1/n5/n10/n20``
   窗口的 IC 时序 → 三档标注（有效/失效/不稳定/样本不足）+ naive & Newey-West t。
2. **多重检验校正**：``ic_t_statistic`` / Bonferroni / BH-FDR / 警示文案。

口径注意（不要在别处重算）：
- 重叠持有期（n5/n10/n20）的 IC 序列**天然自相关**，naive t 会高估显著性，
  故 ``evaluate_ic_series`` 同时给 ``ic_t_stat_nw``；
- IC 量级常在 0.01~0.10，一律保留 4 位小数（2 位会把 0.012 与 0.019 抹成同一个数）。

本模块不 import ``factor_ic``（避免成环）；``factor_ic`` 反向 re-export 全部公开名，
保证 ``from factor_ic import compute_ic_series`` 等存量调用不改。
"""
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# 三档标注阈值
ICIR_EFFECTIVE = 0.5      # |ICIR| >= 0.5 视为显著
WIN_RATE_MIN = 0.55       # 胜率(IC>0 占比) >= 0.55 视为一致
MIN_IC_SAMPLES = 20       # v7.16 FR-8: 最少有效 IC 样本数 (3→20, 3点判'有效'无统计意义)
TRACK_WINDOWS = ('n5', 'n10', 'n20')


# ==================== Spearman 秩相关 (纯函数) ====================

def _rank(values: List[float]) -> List[float]:
    """平均秩 (并列取平均), 输入已过滤非法值"""
    n = len(values)
    order = sorted(range(n), key=lambda i: values[i])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def _pearson(x: List[float], y: List[float]) -> Optional[float]:
    n = len(x)
    if n < 2:
        return None
    mx = sum(x) / n
    my = sum(y) / n
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    dx = (sum((a - mx) ** 2 for a in x)) ** 0.5
    dy = (sum((b - my) ** 2 for b in y)) ** 0.5
    if dx == 0 or dy == 0:
        return None
    return num / (dx * dy)


def spearman_corr(x: List[float], y: List[float]) -> Optional[float]:
    """Spearman 秩相关系数 (对秩做 Pearson); 长度 <2 → None"""
    if len(x) != len(y) or len(x) < 2:
        return None
    return _pearson(_rank(x), _rank(y))


# ==================== 横截面 IC ====================

def compute_cross_section_ic(factor_values: List[Optional[float]],
                             future_returns: List[Optional[float]]) -> Optional[float]:
    """单日横截面 IC: 因子值与未来 N 日收益的 Spearman 相关 (FR-3.18.7)

    - None/NaN/非法值剔除; 有效对 <2 → None (无法计算)
    """
    xs, ys = [], []
    for fv, r in zip(factor_values, future_returns):
        try:
            x = float(fv)
            y = float(r)
        except (TypeError, ValueError):
            logger.debug('factor_ic:77 跳过 ((TypeError, ValueError))')
            continue
        if x != x or y != y:  # NaN
            continue
        xs.append(x)
        ys.append(y)
    if len(xs) < 2:
        return None
    return spearman_corr(xs, ys)


def compute_ic_series(panel: List[Dict], window: str = 'n5') -> List[Dict]:
    """对 panel 每个交易日的横截面计算 IC → [{date, ic}]

    panel: [{date, stocks: [{code, factor_value, future_return: {n5/n10/n20}}]}]
    """
    series = []
    for day in panel:
        fv = [s.get('factor_value') for s in day.get('stocks', [])]
        fr = [
            (s.get('future_return') or {}).get(window)
            if isinstance(s.get('future_return'), dict) else s.get('future_return')
            for s in day.get('stocks', [])
        ]
        ic = compute_cross_section_ic(fv, fr)
        series.append({'date': day.get('date'), 'ic': ic})
    return series


# ==================== 三档标注 ====================

def evaluate_ic_series(ics: List[Optional[float]]) -> Dict:
    """由 IC 时序计算 {count, ic_mean, ic_std, icir, win_rate, grade}

    标注 (FR-3.18.7): IC 均值/ICIR/胜率 → 有效/失效/不稳定/样本不足
    """
    valid = [ic for ic in ics if ic is not None]
    n = len(valid)
    if n == 0:
        return {'count': 0, 'ic_mean': None, 'ic_std': None,
                'icir': None, 'win_rate': None, 'grade': '样本不足',
                'ic_t_stat_naive': None, 'ic_t_stat_nw': None, 'nw_lags': 0}
    mean = sum(valid) / n
    std = (sum((ic - mean) ** 2 for ic in valid) / n) ** 0.5 if n > 1 else 0.0
    icir = (mean / std) if (std and std > 0) else None
    win_rate = sum(1 for ic in valid if ic > 0) / n
    if n < MIN_IC_SAMPLES:
        grade = '样本不足'
    elif icir is None:
        grade = '不稳定'
    elif icir >= ICIR_EFFECTIVE and win_rate >= WIN_RATE_MIN:
        grade = '有效'
    elif icir <= -ICIR_EFFECTIVE and win_rate <= (1 - WIN_RATE_MIN):
        grade = '失效'
    else:
        grade = '不稳定'
    # v7.31 (FR-A9): IC 量级常在 0.01~0.10, 2 位小数会抹掉有效信息 → 4 位
    return {
        'count': n,
        'ic_mean': round(mean, 4),
        'ic_std': round(std, 4),
        'icir': round(icir, 4) if icir is not None else None,
        'win_rate': round(win_rate, 4),
        'grade': grade,
        'ic_t_stat_naive': round(_ic_t_stat(valid, 0), 4) if _ic_t_stat(valid, 0) is not None else None,
        'ic_t_stat_nw': (round(_ic_t_stat(valid, None), 4)
                         if _ic_t_stat(valid, None) is not None else None),
        'nw_lags': _nw_lags(n),
    }


def _nw_lags(n: int) -> int:
    """Newey-West 带宽（常用经验式 floor(4*(n/100)^(2/9))，至少 1）。"""
    if n <= 1:
        return 0
    return max(1, int(round(4 * (n / 100.0) ** (2.0 / 9.0))))


def _ic_t_stat(values: List[float], lags) -> Optional[float]:
    """IC 序列 t 统计量；lags=None 用 Newey-West 异方差自相关一致估计。

    v7.31 (FR-A9): 重叠持有期（n5/n10/n20）的 IC 序列天然自相关，
    naive t 会高估显著性，故默认同时输出 NW 调整版。
    """
    n = len(values)
    if n < 2:
        return None
    mean = sum(values) / n
    demeaned = [v - mean for v in values]
    gamma0 = sum(d * d for d in demeaned) / n
    if lags is None:
        lags = _nw_lags(n)
    var = gamma0
    for lag in range(1, min(int(lags), n - 1) + 1):
        gamma = sum(demeaned[t] * demeaned[t - lag] for t in range(lag, n)) / n
        weight = 1.0 - lag / (lags + 1.0)
        var += 2.0 * weight * gamma
    if var <= 0:
        return 0.0
    se = (var / n) ** 0.5
    return mean / se if se > 0 else None


# ==================== 多重检验提示 (T-5.1.15 / FR-5.1.1.5) ====================

def ic_t_statistic(ics: List[Optional[float]]) -> Optional[float]:
    """IC 的 t 统计量 = IC均值 / (IC标准差 / sqrt(n)); 样本 <2 → None。"""
    valid = [x for x in ics if x is not None]
    n = len(valid)
    if n < 2:
        return None
    mean = sum(valid) / n
    var = sum((x - mean) ** 2 for x in valid) / (n - 1)  # 样本方差
    if var <= 0:
        return 0.0  # 无变差 → t=0 (无证据)
    se = (var / n) ** 0.5
    return mean / se if se > 0 else None


def bonferroni_alpha(n_factors: int, alpha: float = 0.05) -> float:
    """Bonferroni 校正显著性: alpha / n_factors; n<=1 → alpha。"""
    if n_factors <= 1:
        return alpha
    return alpha / n_factors


def fdr_alpha(p_values: List[float], alpha: float = 0.05) -> List[float]:
    """Benjamini-Hochberg FDR 校正: 返回每个 p 对应的拒绝阈值 alpha*i/m。

    p_values 升序输入; 阈值 = alpha * rank / m。
    """
    m = len(p_values)
    if m == 0:
        return []
    return [alpha * (i + 1) / m for i in range(m)]


def multiple_testing_warning(n_factors: int, t_stats: List[float],
                             alpha: float = 0.05) -> Dict:
    """多重检验警示: 试验因子数越多, 名义 t 显著越可疑。

    判定: Bonferroni 校正后的 t 阈值 (t >= ~2 对应 p<0.05, 依自由度)。
    返回 {n_factors, bonferroni_alpha, n_survive, flagged, note}。
    """
    if n_factors <= 0:
        n_factors = len(t_stats) or 1
    bonf_alpha = bonferroni_alpha(n_factors, alpha)
    # v7.31 (FR-A9): 用双尾正态分位数求临界值, 不再用 sqrt 反比粗估
    from statistics import NormalDist
    t_crit = NormalDist().inv_cdf(1.0 - bonf_alpha / 2.0)
    n_survive = sum(1 for t in t_stats if t is not None and abs(t) >= t_crit)
    flagged = n_factors > 5 and n_survive < len([t for t in t_stats if t is not None])
    note = ('试验因子数 %d 偏多, 名义显著需按 Bonferroni 校正 (α=%.4f, |t|≥%.2f); '
            '仅 %d 个因子在校正后仍显著' % (n_factors, bonf_alpha, t_crit, n_survive)) if flagged else            ('试验因子数 %d, 多重检验风险低 (α=%.4f)' % (n_factors, bonf_alpha))
    return {
        'n_factors': n_factors,
        'bonferroni_alpha': round(bonf_alpha, 6),
        't_crit': round(t_crit, 4),
        'n_survive': n_survive,
        'flagged': flagged,
        'note': note,
    }


def fdr_reject(p_values: List[float], alpha: float = 0.05) -> List[Dict]:
    """Benjamini-Hochberg FDR: 返回每个 p 的阈值 alpha*rank/m 与是否拒绝。

    v7.31 (FR-A9): 多重检验优先用 FDR(BH)，Bonferroni 作为更保守的对照。
    """
    m = len(p_values)
    if m == 0:
        return []
    ordered = sorted(enumerate(p_values), key=lambda x: x[1])
    kmax = 0
    for rank, (_, p) in enumerate(ordered, start=1):
        if p <= alpha * rank / m:
            kmax = rank
    out: List[Optional[Dict]] = [None] * m
    for rank, (idx, p) in enumerate(ordered, start=1):
        out[idx] = {
            'p': round(float(p), 6),
            'threshold': round(alpha * rank / m, 6),
            'reject': rank <= kmax,
        }
    return out  # type: ignore[return-value]


def multiple_testing_report(results: Dict[str, Dict], n_factors: int,
                            alpha: float = 0.05) -> Dict:
    """综合报告: 每个因子的 t 统计量 + 多重检验校正 + 存活因子。"""
    t_stats = []
    for fkey, r in results.items():
        t = r.get('t_stat')
        if t is None:
            t = ic_t_statistic([r.get('ic_mean')] if r.get('ic_mean') is not None else [])
        t_stats.append(t)
    warning = multiple_testing_warning(n_factors, t_stats, alpha)
    t_crit = warning['t_crit']
    survive = []
    for fkey, r in results.items():
        t = r.get('t_stat') or ic_t_statistic([r['ic_mean']] if r.get('ic_mean') is not None else [])
        survive.append({'factor': fkey, 't_stat': round(t, 4) if t is not None else None,
                        'survive': t is not None and abs(t) >= t_crit})
    warning['survive'] = survive
    return warning
