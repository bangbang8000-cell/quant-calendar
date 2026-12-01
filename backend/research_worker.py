#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.29: 研究任务子进程执行器 (research_worker.py)

用法: python research_worker.py <payload.json> <progress.json> <result.json>

为什么独立进程:
- 回测/参数扫描/因子计算是长时间 CPU/IO 同步计算, 跑在 Web 进程里会占住
  uvicorn 唯一事件循环 —— 计算期间 /api/health、菜单接口、WS 全部卡死。
- 独立解释器进程与 Web 进程完全隔离: 取消 = 父进程 terminate(), 不存在
  "线程无法中断"的问题; 崩溃也不会带走 Web 服务。

约定:
- payload 只含 JSON 基础类型 (跨进程不传对象/连接/门户实例)
- 进度写 progress.json, 结果写 result.json (父进程轮询/读取)
- payload.kind ∈ backtest | backtest_batch | sweep | factor_ic |
  factor_detail | factor_layer | custom_backtest
"""
import json
import logging
import os
import sys
import traceback

logger = logging.getLogger(__name__)


def _write_json(path, obj):
    """原子写 JSON (父进程可能正在轮询同一文件)"""
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, allow_nan=False)
    os.replace(tmp, path)


def _json_safe(obj):
    """把 numpy/pandas 标量与容器降级为可 JSON 序列化的基础类型。

    NaN/Inf → None (allow_nan=False 的 JSON 会让前端 JSON.parse 失败)。
    """
    if obj is None or isinstance(obj, (bool, str)):
        return obj
    if isinstance(obj, int):
        return obj
    if isinstance(obj, float):
        if obj != obj or obj in (float('inf'), float('-inf')):
            return None
        return obj
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_json_safe(v) for v in obj]
    if hasattr(obj, 'tolist'):
        try:
            return _json_safe(obj.tolist())
        except Exception as e:  # noqa: BLE001 — 转换失败则继续走后续降级
            logger.debug('tolist 转换失败, 尝试其他降级: %s', e)
    if hasattr(obj, 'item'):
        try:
            return _json_safe(obj.item())
        except Exception as e:  # noqa: BLE001
            logger.debug('item 转换失败, 尝试其他降级: %s', e)
    if hasattr(obj, 'isoformat'):
        try:
            return obj.isoformat()
        except Exception as e:  # noqa: BLE001
            logger.debug('isoformat 转换失败, 降级为 str: %s', e)
    return str(obj)


def _progress_writer(path):
    def _p(pct, message=''):
        try:
            _write_json(path, {'progress': max(0, min(100, int(pct))),
                               'message': str(message)[:200]})
        except Exception as e:  # noqa: BLE001 — 进度写失败不影响计算
            logger.debug('进度写入失败(忽略): %s', e)
    return _p


def _strategy_name(sid):
    try:
        from strategy_sdk.registry import registry
        return registry.get(sid).name or sid
    except Exception:  # noqa: BLE001
        return sid


def _norm_dates(dates):
    return [str(d).replace('-', '').replace('/', '')[:8] for d in (dates or [])]


def _months_between(d1, d2):
    """两个 YYYYMMDD 之间的近似月数 (按 30.44 天/月)"""
    try:
        from datetime import date
        a = date(int(d1[:4]), int(d1[4:6]), int(d1[6:8]))
        b = date(int(d2[:4]), int(d2[4:6]), int(d2[6:8]))
        return abs((b - a).days) / 30.44
    except Exception:  # noqa: BLE001
        return 0.0


def _curve_values(item):
    """取出某策略的归一化净值序列 (优先无量纲倍数)"""
    r = item.get('result') or {}
    idx = r.get('equity_curve_index')
    raw = idx if idx else (r.get('equity_curve') or [])
    try:
        vals = [float(x) for x in raw]
    except (TypeError, ValueError):
        return []
    if len(vals) < 2:
        return []
    base = vals[0] if vals[0] else 1.0
    return [v / base for v in vals]


def equal_weight_portfolio(items, initial_capital=1000000.0):
    """等权组合: 各策略净值归一化到 1.0 后逐点等权平均。

    同一批次的所有策略使用同一区间/同一数据源, 交易日序列一致, 因此按点序
    对齐 (取各曲线最短长度), 不做日期外连接 —— 避免某策略停牌把组合曲线拉长。
    """
    members = []
    curves = []
    dates = []
    for it in items or []:
        if not it.get('ok'):
            continue
        vals = _curve_values(it)
        if not vals:
            continue
        members.append({'strategy_id': it.get('strategy_id'), 'name': it.get('name')})
        curves.append(vals)
        if not dates:
            dates = _norm_dates((it.get('result') or {}).get('equity_dates'))
    if not curves:
        return {'ok': False, 'message': '无可用于组合的有效净值曲线',
                'metrics': {}, 'equity_curve': []}
    n = min(len(c) for c in curves)
    if n < 2:
        return {'ok': False, 'message': '净值曲线长度不足', 'metrics': {}, 'equity_curve': []}
    values = [sum(c[i] for c in curves) / len(curves) for i in range(n)]
    if len(dates) < n:
        dates = (dates + [''] * n)[:n]
    else:
        dates = dates[:n]

    rets = [values[i] / values[i - 1] - 1.0 for i in range(1, n)]
    total_return = (values[-1] - 1.0) * 100.0
    days = len(rets)
    months = _months_between(dates[0], dates[-1]) if dates[0] and dates[-1] else 0.0
    annual_return = None
    reason = ''
    if months >= 18 and days >= 360:
        annual_return = (pow(values[-1], 252.0 / days) - 1.0) * 100.0
    else:
        reason = '样本不足（<18个月）'
    peak = -1.0
    mdd = 0.0
    for v in values:
        peak = max(peak, v)
        if peak > 0:
            mdd = min(mdd, v / peak - 1.0)
    sharpe = None
    if len(rets) > 1:
        mean = sum(rets) / len(rets)
        var = sum((r - mean) ** 2 for r in rets) / len(rets)
        if var > 0:
            sharpe = (mean - 0.03 / 252.0) / (var ** 0.5) * (252.0 ** 0.5)
    capital = float(initial_capital or 1000000.0)
    amounts = [round(capital * v, 2) for v in values]
    return {
        'ok': True,
        'members': members,
        'weights': 'equal',
        'metrics': {
            'total_return': round(total_return, 4),
            'annual_return': None if annual_return is None else round(annual_return, 4),
            'annual_return_reason': reason,
            'max_drawdown': round(mdd * 100.0, 4),
            'sharpe_ratio': None if sharpe is None else round(sharpe, 4),
            'total_days': days,
            'sample_months': round(months, 2),
            'initial_capital': capital,
            'final_equity': amounts[-1],
            'total_pnl': round(amounts[-1] - capital, 2),
        },
        'equity_curve': [{'date': d, 'value': a} for d, a in zip(dates, amounts)],
        'equity_curve_index': [round(v, 6) for v in values],
    }


def run_backtest_batch(payload, progress):
    """批量回测: 逐策略执行 + 等权组合汇总"""
    from api.v1 import strategy_research_support as sup

    sids = [str(s) for s in (payload.get('strategy_ids') or []) if s]
    if not sids:
        raise ValueError('strategy_ids 不能为空')
    body = dict(payload.get('body') or {})
    progress(3, '准备回测 %d 个策略' % len(sids))
    items = []
    for i, sid in enumerate(sids):
        progress(5 + int(85 * i / len(sids)), '回测 %s (%d/%d)' % (sid, i + 1, len(sids)))
        try:
            resp = sup.run_backtest_impl(sid, dict(body))
            res = resp.get('result') or {}
            ok = bool(res.get('success', True))
            items.append({
                'strategy_id': sid,
                'name': _strategy_name(sid),
                'ok': ok,
                'error': None if ok else (res.get('message') or '回测失败'),
                'data_degraded': bool(resp.get('data_degraded')),
                'used_params': resp.get('used_params') or {},
                'symbol_names': resp.get('symbol_names') or {},
                'result': res,
            })
        except Exception as e:  # noqa: BLE001 — 单策略失败不阻断整批
            items.append({'strategy_id': sid, 'name': _strategy_name(sid),
                          'ok': False, 'error': str(getattr(e, 'detail', e)),
                          'data_degraded': False, 'used_params': {},
                          'symbol_names': {}, 'result': {}})
    progress(92, '汇总等权组合')
    used = next((it.get('used_params') for it in items if it.get('ok') and it.get('used_params')), {}) or {}
    capital = float(used.get('initial_capital') or body.get('initial_capital') or 1000000.0)
    portfolio = equal_weight_portfolio(items, initial_capital=capital)
    summary = [{
        'strategy_id': it.get('strategy_id'),
        'name': it.get('name'),
        'ok': it.get('ok'),
        'error': it.get('error'),
        'total_return': (it.get('result') or {}).get('total_return'),
        'annual_return': (it.get('result') or {}).get('annual_return'),
        'max_drawdown': (it.get('result') or {}).get('max_drawdown'),
        'sharpe_ratio': (it.get('result') or {}).get('sharpe_ratio'),
    } for it in items]
    return {
        'kind': 'backtest_batch',
        'items': items,
        'portfolio': portfolio,
        'used_params': used,
        'data_degraded': any(it.get('data_degraded') for it in items if it.get('ok')),
        'date_range': [used.get('start_date'), used.get('end_date')],
        'summary': summary,
    }


def dispatch(kind, payload, progress):
    from api.v1 import strategy_research_support as sup

    if kind == 'backtest':
        return sup.run_backtest_impl(payload.get('sid'), payload.get('body') or {})
    if kind == 'backtest_batch':
        return run_backtest_batch(payload, progress)
    if kind == 'sweep':
        return sup.run_sweep_impl(payload.get('sid'), payload.get('body') or {})
    if kind == 'factor_ic':
        return sup.run_factor_ic_impl(payload.get('body') or {})
    if kind == 'factor_detail':
        return sup.run_factor_detail_impl(payload.get('body') or {})
    if kind == 'factor_layer':
        return sup.run_factor_layer_impl(payload.get('body') or {})
    if kind == 'custom_backtest':
        return sup.run_custom_backtest_impl(payload.get('sid'), payload.get('body') or {})
    raise ValueError('未知研究任务类型: %s' % kind)


def main(argv=None):
    argv = argv or sys.argv
    if len(argv) < 4:
        print('usage: research_worker.py <payload.json> <progress.json> <result.json>',
              file=sys.stderr)
        return 2
    payload_path, progress_path, result_path = argv[1], argv[2], argv[3]
    progress = _progress_writer(progress_path)
    try:
        with open(payload_path, encoding='utf-8') as f:
            payload = json.load(f)
        progress(2, '子进程已启动')
        data = dispatch(payload.get('kind'), payload, progress)
        progress(100, '完成')
        _write_json(result_path, {'ok': True, 'data': _json_safe(data)})
        return 0
    except Exception as e:  # noqa: BLE001 — 任何异常都必须回传, 否则父进程只能看到退出码
        detail = getattr(e, 'detail', None) or str(e) or type(e).__name__
        _write_json(result_path, {
            'ok': False,
            'error': str(detail),
            'traceback': traceback.format_exc()[-4000:],
        })
        return 1


if __name__ == '__main__':
    sys.exit(main())
