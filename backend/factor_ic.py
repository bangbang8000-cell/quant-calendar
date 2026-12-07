#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
因子有效性检验 (FR-3.18.7 / T7) — 因子对未来 N 日收益的横截面 IC/ICIR/胜率

- spearman_corr / compute_cross_section_ic: 纯函数可单测
- compute_ic_series: 多日 IC 时序
- evaluate_ic_series: IC 均值/ICIR/胜率 + 有效/失效/不稳定/样本不足 三档标注
- build_factor_ic_report: 多因子多窗口报告
- get_factor_ic_report: 数据获取（沙箱数据不可达时优雅降级为空报告）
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


# ==================== 报告组装 ====================

def build_factor_ic_report(factor_panels: Dict[str, Dict[str, List[Dict]]]) -> Dict:
    """由 {factor_key: {window: [panel]}} 组装报告。

    返回 {factor_key: {window: {count, ic_mean, icir, win_rate, grade}}}。
    """
    report: Dict[str, Dict[str, Dict]] = {}
    for fkey, windows in factor_panels.items():
        report[fkey] = {}
        for wkey, panel in windows.items():
            ics = compute_ic_series(panel, window=wkey)
            report[fkey][wkey] = evaluate_ic_series([x['ic'] for x in ics])
    return report


def _future_return_matrix(close, window: int):
    """由收盘价矩阵生成未来 N 日收益矩阵 (shift(-window) 前瞻, 供 IC 研究用)

    注意: 仅用于因子研究展示 (研究口径), 不回测/实盘决策。
    """
    fwd = close.shift(-window) / close - 1.0
    return fwd


def load_panel_from_dwh(universe, start, end, fields=None):
    """DWH 优先取面板（v7.0.0 / B4.4）。

    命中条件：`dwh.enabled=true` 且本地库可用且有数据；否则返回 None，
    调用方回落逐票 `RealDataPortal`（**DWH 永不是唯一路径**，PRD FR-7.0.3）。
    """
    try:
        from dwh import get_backend
    except Exception as e:  # noqa: BLE001 — 依赖缺失即回落
        logger.info('因子 IC: DWH 不可用(%s), 回落逐票', e)
        return None
    try:
        backend = get_backend()
        if not getattr(backend, 'enabled', True):
            return None
        st = backend.status()
        if not st.get('available') or not st.get('rows'):
            return None
        # 未来函数守卫：库内最新日期不得晚于窗口右界
        try:
            import pit
            if not pit.available_through(st.get('latest_date'), end):
                logger.info('因子 IC: DWH 最新日期 %s 晚于窗口 %s, 回落逐票',
                            st.get('latest_date'), end)
                return None
        except Exception as pit_err:  # noqa: BLE001 — PIT 模块异常时按"不校验"降级，但要留痕
            logger.debug('因子 IC: PIT 守卫不可用(%s), 跳过日期校验', pit_err)
        sql = ('SELECT thscode, CAST(date AS VARCHAR) AS trade_date, close '
               'FROM v_daily WHERE date >= CAST(? AS DATE) AND date <= CAST(? AS DATE)')
        res = backend.query(sql, [start, end])
        if not res.get('rows'):
            return None
        universe_set = set(universe or [])
        panel = [{'ts_code': r[0], 'trade_date': r[1], 'close': r[2]}
                 for r in res['rows'] if not universe_set or r[0] in universe_set]
        if not panel:
            return None
        return {'source': 'dwh', 'rows': panel, 'latest': st.get('latest_date')}
    except Exception as e:  # noqa: BLE001 — 任何异常都回落逐票, 不影响主流程
        logger.info('因子 IC: DWH 取数失败(%s), 回落逐票', e)
        return None


def get_factor_ic_report() -> Dict:
    """获取因子 IC 报告 (FR-3.18.7 / V4.7.4 落地真实数据)。

    数据链路: registry 内置多因子策略 factor_specs → DataPortal.get_panel 全市场面板
              → compute_cross_section_factors 因子矩阵 → close 生成 n5/n10/n20 未来收益
              → 逐日横截面 IC → 三档标注。
    数据不可达 → 返回空报告 {} (优雅降级, 不抛错)。
    """
    try:
        import pandas as pd
        from strategy_sdk.registry import registry
        from strategy_sdk.data_portal import RealDataPortal
        from strategy_sdk.factor_engine import compute_cross_section_factors

        strategy = registry.get('multi_factor')
        specs = list(getattr(strategy, 'factor_specs', []) or [])
        if not specs:
            logger.warning('因子 IC 报告: multi_factor 无 factor_specs, 返回空')
            return {}
        universe = list(getattr(strategy, 'universe', []) or [])
        if not universe:
            logger.warning('因子 IC 报告: multi_factor 无 universe, 返回空')
            return {}
        # 汇总所有因子输入字段 + close (未来收益基准)
        fields = ['close']
        for s in specs:
            for f in (s.inputs or []):
                if f not in fields:
                    fields.append(f)
        # 近 120 个自然日窗口 (足够 n20 未来收益 + 因子 lookback)
        import datetime as _dt
        end = _dt.date.today().isoformat()
        start = (_dt.date.today() - _dt.timedelta(days=120)).isoformat()
        portal = RealDataPortal()
        panel = portal.get_panel(fields, start=start, end=end, universe=universe)
        if panel is None or panel.empty or 'close' not in panel.columns:
            logger.warning('因子 IC 报告: 面板数据为空, 降级空报告')
            return {}
        factor_values = compute_cross_section_factors(panel, specs)
        if not factor_values:
            logger.warning('因子 IC 报告: 因子计算无有效值, 降级空报告')
            return {}
        close = panel['close'].unstack('symbol')
        report: Dict[str, Dict] = {}
        for fkey, fdf in factor_values.items():
            # 因子矩阵全 NaN (数据源字段不可达) → 跳过, 报告不含该因子
            if fdf.empty or int(fdf.notna().sum().sum()) == 0:
                logger.warning('因子 IC 报告: 因子 %s 无有效值, 跳过', fkey)
                continue
            report[fkey] = {}
            for wkey in TRACK_WINDOWS:
                window = int(wkey[1:])
                fwd = _future_return_matrix(close, window)
                ics = []
                for d in sorted(set(fdf.index) & set(fwd.index)):
                    fv = fdf.loc[d]
                    rt = fwd.loc[d]
                    common = [c for c in fv.index if c in rt.index
                              and pd.notna(fv[c]) and pd.notna(rt[c])]
                    if len(common) < 2:
                        continue
                    ic = compute_cross_section_ic(
                        [float(fv[c]) for c in common],
                        [float(rt[c]) for c in common])
                    ics.append(ic)
                report[fkey][wkey] = evaluate_ic_series(ics)
        return report
    except Exception as e:
        logger.warning('因子 IC 报告数据获取失败 (降级): %s', e)
        return {}


# ==================== IC 衰减分析 (T-5.1.12 / FR-5.1.1.2) ====================

def compute_ic_decay(panel: List[Dict],
                     windows: tuple = ('n1', 'n5', 'n10', 'n20')) -> Dict[str, List[Dict]]:
    """对多个持有期窗口计算横截面 IC 序列 → {window: [{date, ic}]}

    panel: 同 compute_ic_series (每期 stocks 含 factor_value + future_return.{nX})。
    IC 衰减曲线: 短窗口 IC 强、长窗口 IC 弱 → 最优持有期取 |IC| 最强窗口。
    """
    if not panel:
        return {}
    decay: Dict[str, List[Dict]] = {}
    for wkey in windows:
        decay[wkey] = compute_ic_series(panel, window=wkey)
    return decay


def ic_decay_summary(decay: Dict[str, List[Dict]]) -> Dict:
    """由衰减曲线计算 {windows: [{window, ic_mean, icir}], optimal_window, decay_rate}。

    optimal_window: |IC| 均值最强窗口 (平局取短窗口);
    decay_rate: 最长/最短窗口 |IC| 之比 (1.0=不衰减, <1=衰减, 0=长窗无信号)。
    """
    rows = []
    for wkey, ics in decay.items():
        valid = [x['ic'] for x in ics if x.get('ic') is not None]
        if not valid:
            rows.append({'window': wkey, 'ic_mean': None, 'icir': None, 'abs_ic': 0.0})
            continue
        mean = sum(valid) / len(valid)
        std = (sum((ic - mean) ** 2 for ic in valid) / len(valid)) ** 0.5 if len(valid) > 1 else 0.0
        icir = (mean / std) if (std and std > 0) else None
        rows.append({
            'window': wkey,
            # v7.31 (A9 延伸): 衰减表同样保留 4 位 —— IC 量级常在 0.01~0.05，
            # 2 位小数会把 0.012 与 0.019 显示成同一个 0.01，失去比较意义
            'ic_mean': round(mean, 4),
            'icir': round(icir, 2) if icir is not None else None,
            'abs_ic': abs(mean),
        })
    if not rows:
        return {'windows': [], 'optimal_window': None, 'decay_rate': None}
    # 窗口数值排序 (n1 < n5 < n10 < n20)
    def _wnum(w):
        try:
            return int(w[1:])
        except (ValueError, IndexError):
            return 999
    rows_sorted = sorted(rows, key=lambda r: _wnum(r['window']))
    # 最优 = |IC| 最强; 平局取最短窗口 (abs_ic 降序, 再按窗口数升序)
    best = min(rows_sorted, key=lambda r: (-r['abs_ic'], _wnum(r['window'])))
    short_abs = best['abs_ic']
    long_row = max(rows_sorted, key=lambda r: _wnum(r['window']))
    decay_rate = (long_row['abs_ic'] / short_abs) if short_abs > 0 else None
    return {
        'windows': [{'window': r['window'], 'ic_mean': r['ic_mean'], 'icir': r['icir']}
                    for r in rows_sorted],
        'optimal_window': best['window'],
        'decay_rate': round(decay_rate, 2) if decay_rate is not None else None,
    }


def build_ic_decay_report(factor_panels: Dict[str, Dict[str, List[Dict]]]) -> Dict:
    """由 {factor_key: {window: [panel]}} 组装 IC 衰减报告。

    返回 {factor_key: {windows, optimal_window, decay_rate}}。
    """
    report: Dict[str, Dict] = {}
    for fkey, windows in factor_panels.items():
        # 重建衰减结构: 用各窗口的 panel
        decay: Dict[str, List[Dict]] = {}
        for wkey, panel in windows.items():
            decay[wkey] = compute_ic_series(panel, window=wkey)
        report[fkey] = ic_decay_summary(decay)
    return report


# ==================== 换手率分析 (T-5.1.13 / FR-5.1.1.3) ====================

def layer_membership(panel: List[Dict]) -> Dict[str, Dict[int, List[str]]]:
    """提取逐期分层成分 → {date: {layer: [codes]}}。

    panel: [{date, layers: [{layer, stocks: [code]}]}]
    """
    out: Dict[str, Dict[int, List[str]]] = {}
    for day in panel:
        layers = day.get('layers')
        if not layers:
            continue
        out[day.get('date')] = {int(ly.get('layer')): list(ly.get('stocks', []))
                                for ly in layers}
    return out


def single_side_turnover(panel: List[Dict], layer: int = 1) -> float:
    """单边换手率 (相邻两期成分重叠度): 换手 = 1 - 交集/并集占比。

    定义: 换手率 = (size_{t-1} + size_t - 2*|intersection|) / (size_{t-1} + size_t)
    完全不变 → 0; 完全换 → 1。
    """
    members = layer_membership(panel)
    dates = sorted(members.keys())
    if len(dates) < 2:
        return 0.0
    total_union = 0.0
    total_denom = 0.0
    for i in range(1, len(dates)):
        prev = set(members[dates[i - 1]].get(layer, []))
        cur = set(members[dates[i]].get(layer, []))
        if not prev and not cur:
            continue
        inter = len(prev & cur)
        denom = len(prev) + len(cur)
        total_union += (denom - 2 * inter)
        total_denom += denom
    return (total_union / total_denom) if total_denom else 0.0


def annualized_turnover(panel: List[Dict], layer: int = 1,
                        rebalance_days: int = 5, trading_days: int = 250) -> float:
    """年化换手 = 单次换手 × (trading_days / rebalance_days)。"""
    once = single_side_turnover(panel, layer=layer)
    if once <= 0 or rebalance_days <= 0:
        return 0.0
    return once * (trading_days / rebalance_days)


def turnover_cost_drag(annual_turnover: float, cost_rate: float) -> float:
    """年化成本拖累 = 年化换手 × 单边成本 × 2 (双边)。"""
    return annual_turnover * cost_rate * 2.0


def turnover_analysis(panel: List[Dict], layer: int = 1, rebalance_days: int = 5,
                      cost_rate: float = 0.001, trading_days: int = 250) -> Dict:
    """换手分析报告: 单次换手 / 年化换手 / 成本拖累(绝对值与百分比)。"""
    once = single_side_turnover(panel, layer=layer)
    ann = annualized_turnover(panel, layer=layer,
                              rebalance_days=rebalance_days, trading_days=trading_days)
    drag = turnover_cost_drag(ann, cost_rate)
    return {
        'layer': layer,
        'single_turnover': round(once, 4),
        'annual_turnover': round(ann, 2),
        'rebalance_days': rebalance_days,
        'cost_rate': cost_rate,
        'cost_drag': round(drag, 4),
        'cost_drag_pct': round(drag * 100, 2),
    }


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


# ==================== 因子详情面板数据 (T-5.1.16 / FR-5.1.1.6) ====================

def build_factor_detail(ic_panel: List[Dict],
                        layer_panel: List[Dict],
                        meta: Optional[Dict] = None,
                        recent_years: int = 2,
                        n_factors_tested: int = 10,
                        cost_rate: float = 0.001,
                        rebalance_days: int = 5) -> Dict:
    """组装单因子详情面板数据 (纯函数, 不依赖数据源)。

    ic_panel:  IC 研究 panel [{date, stocks:[{code, factor_value, future_return:{nX}}]}]
    layer_panel: 分层 panel [{date, layers:[{layer, stocks}]}] (换手率)
    meta: 因子元信息 {name, category, description, params}
    返回 {meta, coverage, ic_decay, turnover, multiple_testing, recent}
    """
    meta = meta or {}

    # 1. 覆盖度: IC panel 中因子有值占比
    total_cells = 0
    filled = 0
    for day in ic_panel:
        for s in day.get('stocks', []):
            total_cells += 1
            if s.get('factor_value') is not None:
                filled += 1
    coverage = (filled / total_cells) if total_cells else 0.0

    # 2. IC 衰减 (1/5/10/20)
    decay = compute_ic_decay(ic_panel, windows=('n1', 'n5', 'n10', 'n20'))
    decay_summary = ic_decay_summary(decay)

    # 3. 换手率 (top 层 = layer 1)
    turnover = turnover_analysis(layer_panel, layer=1,
                                 rebalance_days=rebalance_days, cost_rate=cost_rate)

    # 4. 多重检验: 用各窗口 IC 均值估 t
    ic_stats = {}
    for wkey, series in decay.items():
        valid = [x['ic'] for x in series if x.get('ic') is not None]
        if len(valid) >= 2:
            mean = sum(valid) / len(valid)
            var = sum((x - mean) ** 2 for x in valid) / (len(valid) - 1)
            t = (mean / ((var / len(valid)) ** 0.5)) if var > 0 else 0.0
            ic_stats[wkey] = {'ic_mean': round(mean, 4), 't_stat': round(t, 4)}
        else:
            ic_stats[wkey] = {'ic_mean': None, 't_stat': None}
    mtest = multiple_testing_report(ic_stats, n_factors=n_factors_tested)

    # 5. 近 1-2 年专测: 只取近 recent_years 年的 IC
    recent_decay = {}
    if ic_panel:
        # 按日期排序取最近 N 年 (年份从日期前缀)
        try:
            dates = sorted({str(day.get('date')) for day in ic_panel})
            cutoff = int(str(dates[-1])[:4]) - recent_years if dates else None
            if cutoff is not None:
                recent_panel = [d for d in ic_panel if int(str(d.get('date'))[:4]) >= cutoff]
                recent_decay = compute_ic_decay(recent_panel, windows=('n1', 'n5', 'n10', 'n20'))
        except (ValueError, TypeError):
            recent_decay = {}
    recent_summary = ic_decay_summary(recent_decay) if recent_decay else         {'windows': [], 'optimal_window': None, 'decay_rate': None}

    return {
        'meta': meta,
        'coverage': round(coverage, 4),
        'ic_decay': decay_summary,
        'turnover': turnover,
        'multiple_testing': mtest,
        'recent': recent_summary,
    }


def build_detail_panels(factor_df, returns_df, n_layers: int = 5,
                        windows: tuple = ('n1', 'n5', 'n10', 'n20'), prices_df=None):
    """由 DataFrame (index=date, columns=symbol) 构造详情 panel。

    v7.31 (FR-A3): 多窗口未来收益必须由 ``prices_df.shift(-N)/prices_df - 1`` 得出。
    未提供 ``prices_df`` 时只保留 n1（单日收益），并在返回值标
    ``multi_window_supported=False`` —— 不再用 ``单日收益 × N`` 近似。

    返回 {ic_panel, layer_panel, decay_report, multi_window_supported, windows}
    """
    import pandas as pd

    fwd_mats = {}
    if prices_df is not None and not getattr(prices_df, 'empty', True):
        for wkey in windows:
            try:
                w = int(wkey[1:])
            except (ValueError, IndexError):
                continue
            fwd_mats[wkey] = prices_df.shift(-w) / prices_df - 1.0
        multi_window_supported = len(fwd_mats) > 1
    else:
        fwd_mats['n1'] = returns_df
        multi_window_supported = False

    dates = sorted(set(factor_df.index) & set(returns_df.index))
    ic_panel = []
    layer_panel = []
    for d in dates:
        fv = factor_df.loc[d]
        rt = returns_df.loc[d]
        fwd_rows = {}
        for wkey, mat in fwd_mats.items():
            if d in mat.index:
                fwd_rows[wkey] = mat.loc[d]
        stocks = []
        for c in fv.index:
            if c in rt.index and pd.notna(fv[c]):
                fr = {}
                for wkey in windows:
                    row = fwd_rows.get(wkey)
                    val = row.get(c) if row is not None else None
                    fr[wkey] = float(val) if (val is not None and pd.notna(val)) else None
                stocks.append({'code': c, 'factor_value': float(fv[c]), 'future_return': fr})
        ic_panel.append({'date': d, 'stocks': stocks})
        # 分层成分 (按 qcut)
        valid = fv.dropna()
        if len(valid) >= n_layers:
            q = pd.qcut(valid.rank(method='first'), n_layers, labels=False)
            layers = {}
            for stock, layer in q.items():
                layers.setdefault(int(layer) + 1, []).append(stock)
            layer_panel.append({'date': d, 'layers': [
                {'layer': k, 'stocks': v} for k, v in sorted(layers.items())]})
    decay_report = ic_decay_summary(
        {wkey: compute_ic_series(ic_panel, window=wkey) for wkey in windows})
    return {'ic_panel': ic_panel, 'layer_panel': layer_panel,
            'decay_report': decay_report,
            'multi_window_supported': multi_window_supported,
            'windows': list(fwd_mats.keys())}
