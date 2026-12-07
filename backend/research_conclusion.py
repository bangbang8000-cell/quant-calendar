#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.31 (FR-C4): 研究结论句生成。

为什么需要：IC / ICIR / 分层单调性 / DSR 这些数字，专业用户能自己读，
但"这个因子到底能不能用"必须由系统给出一句可判定的话，并且要写明它是
基于哪几个判据得出的 —— 否则用户只能凭感觉。

设计原则：
  1. 纯函数、无 IO、无随机 —— 同一输入永远同一输出，可单测、可复现。
  2. 每条结论都带 ``criterions``（判据 + 实测值 + 阈值），前端逐条展示，
     不允许出现"看起来有道理但无法追溯"的定性描述。
  3. 证据不足时输出「不足以判定」，绝不因为数据缺失就给出乐观结论。
"""

from typing import Dict, List, Optional

# 判据阈值（与 factor_ic.py 的评级口径保持一致，改一处必须同步另一处）
ICIR_EFFECTIVE = 0.5
WIN_RATE_MIN = 0.55
IC_MIN_ABS = 0.02
MIN_SAMPLES = 20

LEVELS = ('可用', '观察', '不可用', '不足以判定')


def _num(v) -> Optional[float]:
    if v is None or isinstance(v, bool):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if f != f or f in (float('inf'), float('-inf')):  # NaN / inf
        return None
    return f


def _criterion(name: str, value, threshold: str, passed: Optional[bool],
               note: str = '') -> Dict:
    return {'name': name, 'value': value, 'threshold': threshold,
            'passed': passed, 'note': note}


def factor_conclusion(ic_report: Optional[Dict] = None,
                      layer_result: Optional[Dict] = None,
                      detail: Optional[Dict] = None) -> Dict:
    """由 IC 报告 / 分层回测 / 因子详情生成结论句。

    返回:
      level        可用 | 观察 | 不可用 | 不足以判定
      headline     一句话结论（可直接显示在页面顶部）
      criterions   判据列表 [{name, value, threshold, passed, note}]
      missing      缺失的输入项（用于解释为什么判定不足）
    """
    ic = ic_report or {}
    lr = layer_result or {}
    det = detail or {}

    n = _num(ic.get('count'))
    ic_mean = _num(ic.get('ic_mean'))
    icir = _num(ic.get('icir'))
    win = _num(ic.get('win_rate'))
    missing: List[str] = []
    criterions: List[Dict] = []

    if n is None or n < MIN_SAMPLES:
        missing.append('IC 样本数（需 >= %d 个交易日）' % MIN_SAMPLES)
    else:
        criterions.append(_criterion('IC 样本数', int(n), '>= %d' % MIN_SAMPLES, True))

    if ic_mean is None:
        missing.append('IC 均值')
    else:
        criterions.append(_criterion(
            'IC 均值绝对值', round(ic_mean, 4), '>= %.2f' % IC_MIN_ABS,
            abs(ic_mean) >= IC_MIN_ABS,
            '方向强度：绝对值越大，因子对未来收益的区分力越强'))

    if icir is None:
        missing.append('ICIR')
    else:
        criterions.append(_criterion(
            'ICIR', round(icir, 4), '>= %.2f' % ICIR_EFFECTIVE,
            abs(icir) >= ICIR_EFFECTIVE,
            '方向稳定性：IC 均值 / IC 标准差，衡量是否可持续'))

    if win is None:
        missing.append('IC>0 胜率')
    else:
        criterions.append(_criterion(
            'IC>0 胜率', round(win, 4), '>= %.2f' % WIN_RATE_MIN,
            win >= WIN_RATE_MIN,
            '方向一致性：胜率过低说明 IC 正负交替频繁'))

    mono = lr.get('monotonic')
    spread = _num(lr.get('spread'))
    if mono is None and spread is None:
        pass  # 未做分层回测不是缺陷，只是少一条证据
    else:
        if spread is not None:
            criterions.append(_criterion(
                '分层多空价差', round(spread, 4), '> 0',
                spread > 0, '顶组减底组的累计收益差'))
        if mono is not None:
            criterions.append(_criterion(
                '分层单调性', bool(mono), '= True', bool(mono),
                '分层收益随因子值单调变化（Spearman>=0.8 且价差显著）'))

    # 换手成本：因子有信号但成本吃掉收益时，必须明确说出来
    turnover = det.get('turnover') or {}
    cost_drag = _num(turnover.get('cost_drag_pct'))
    if cost_drag is not None:
        criterions.append(_criterion(
            '年化成本拖累', round(cost_drag, 2), '<= 5%',
            cost_drag <= 5.0, '换手越高，成本对净收益侵蚀越大'))

    if missing:
        return {
            'level': '不足以判定',
            'headline': '证据不足，暂不给出可用性结论：缺少 %s。' % '、'.join(missing),
            'criterions': criterions,
            'missing': missing,
        }

    failed = [c for c in criterions if c['passed'] is False]
    hard_failed = [c for c in failed if c['name'] in ('IC 均值绝对值', 'ICIR', 'IC>0 胜率')]

    if not hard_failed:
        level = '可用'
        headline = ('因子具备可用性：IC 均值 %+.4f、ICIR %.2f、胜率 %.0f%%，'
                    '方向与稳定性同时达标。' % (ic_mean, icir, win * 100))
        if failed:
            headline += ' 但 %s 未达标，需在组合层面控制。' % '、'.join(c['name'] for c in failed)
    elif len(hard_failed) >= 2:
        level = '不可用'
        headline = ('建议停用：%s 未达标（IC 均值 %+.4f、ICIR %.2f、胜率 %.0f%%），'
                    '方向与稳定性均不足。'
                    % ('、'.join(c['name'] for c in hard_failed), ic_mean, icir, win * 100))
    else:
        level = '观察'
        headline = ('暂列观察：%s 未达标（IC 均值 %+.4f、ICIR %.2f、胜率 %.0f%%），'
                    '单独使用证据不足，可作组合辅助信号。'
                    % (hard_failed[0]['name'], ic_mean, icir, win * 100))

    return {'level': level, 'headline': headline,
            'criterions': criterions, 'missing': []}


def backtest_conclusion(result: Optional[Dict] = None,
                        audit: Optional[Dict] = None) -> Dict:
    """由回测结果 + 可信度审计生成结论句。

    核心纪律：**没有通过可信度检验的收益，不能表述为「策略有效」**。
    因此 audit 缺失时结论只能是「待验证」，而不是「表现良好」。
    """
    r = result or {}
    criterions: List[Dict] = []
    missing: List[str] = []

    total = _num(r.get('total_return'))
    if total is None:
        total = _num(r.get('total_return_pct'))
        total = None if total is None else total / 100.0
    annual = _num(r.get('annual_return'))
    mdd = _num(r.get('max_drawdown'))
    if mdd is None:
        # 兼容前端摘要：max_drawdown_pct 是百分数（如 -12.3 表示 -12.3%）
        pct_v = _num(r.get('max_drawdown_pct'))
        mdd = None if pct_v is None else pct_v / 100.0
    sharpe = _num(r.get('sharpe_ratio'))

    if total is None:
        missing.append('区间总收益')
    else:
        criterions.append(_criterion('区间总收益', round(total, 4), '> 0', total > 0))
    if mdd is not None:
        criterions.append(_criterion('最大回撤', round(mdd, 4), '<= 0.30', abs(mdd) <= 0.30,
                                     '单策略回撤超过 30% 视为风险过高'))
    if sharpe is not None:
        criterions.append(_criterion('夏普比率', round(sharpe, 4), '>= 1.0', sharpe >= 1.0))

    a = audit or {}
    dsr = a.get('dsr') or {}
    pbo = a.get('pbo') or {}
    dsr_v = _num(dsr.get('dsr'))
    pbo_v = _num(pbo.get('pbo'))

    if dsr_v is None:
        missing.append('DSR 检验（样本不足或未运行）')
    else:
        criterions.append(_criterion('DSR', round(dsr_v, 4), '>= 0.95', dsr_v >= 0.95,
                                     '剔除「多次尝试后挑最好」的多重检验偏差'))
    if pbo_v is not None:
        criterions.append(_criterion('PBO', round(pbo_v, 4), '<= 0.5', pbo_v <= 0.5,
                                     '样本内最优在样本外仍优的概率'))

    if missing:
        return {
            'level': '不足以判定',
            'headline': '回测结果尚不可下结论：缺少 %s。' % '、'.join(missing),
            'criterions': criterions, 'missing': missing,
        }

    passed = [c for c in criterions if c['passed']]
    failed = [c for c in criterions if c['passed'] is False]
    dsr_ok = dsr_v is not None and dsr_v >= 0.95

    if dsr_ok and not failed:
        level = '可用'
        headline = '策略通过可信度检验：DSR %.3f、夏普 %.2f、回撤 %.1f%%，收益并非多重检验的产物。' % (
            dsr_v, sharpe if sharpe is not None else 0.0,
            (abs(mdd) * 100) if mdd is not None else 0.0)
    elif not dsr_ok:
        level = '不可用'
        headline = ('收益不具统计显著性：DSR %.3f < 0.95（零假设门槛 SR₀ %.2f），'
                    '当前表现无法排除「试多了碰巧挑中」的可能。'
                    % (dsr_v, _num(dsr.get('sr0')) or 0.0))
    else:
        level = '观察'
        headline = ('收益显著但风险指标未达标：未通过 %s，可缩小仓位或加风控后再评估。'
                    % '、'.join(c['name'] for c in failed))

    return {'level': level, 'headline': headline,
            'criterions': criterions, 'missing': [],
            'passed_count': len(passed), 'total_count': len(criterions)}
