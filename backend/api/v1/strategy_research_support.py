#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""策略研究支撑层 (v7.14 自 strategy_research.py 拆出, 使主路由文件回到 ≤700 行门禁内)

- 动态研究窗口 (FR-7.14 FR-2)
- 数据门户解析 (FR: 数据层, 真实三源优先 / FakePortal 降级)
- 研究实验持久化 (T-5.1.2)
- 面板工具 (日期序列 / 次日收益近似)
"""
import asyncio
import logging
from typing import Optional

from research_store import save_experiment

logger = logging.getLogger(__name__)


# ─── v7.14 (FR-2 / P0-2): 动态研究窗口 — 替代硬编码默认日期 ────────────────────
async def default_research_range(months: int = 6) -> tuple:
    """动态研究窗口: end=数据中心最近交易日(兜底今天), start=end-约 months 个月。

    取数失败(数据源不可用)时兜底为今天, 保证窗口永远跟随当前时间而非过期硬编码。
    """
    from datetime import date, timedelta
    end = ''
    try:
        from data_sources import data_source_manager
        latest = await asyncio.to_thread(data_source_manager.get_index_daily, '000300.SH', None)
        td = str(latest.get('trade_date') or '')
        if len(td) == 8:
            end = td[:4] + '-' + td[4:6] + '-' + td[6:8]
    except Exception as e:
        logger.info('最近交易日探测失败, 兜底今天: %s', e)
    if not end or len(end) != 10:
        end = date.today().isoformat()
    start = (date.fromisoformat(end) - timedelta(days=int(months * 30))).isoformat()
    return start, end


def scale_equity_to_capital(result: dict, initial_capital: float) -> dict:
    """v7.19 (T3.1): 把回测引擎的「净值倍数」序列换算成金额序列。

    引擎产出 equity_curve 起点为 1.0（无量纲倍数），金额本身不参与收益计算 ——
    这里按 initial_capital 换算，并给出期末权益与总盈亏；原始倍数保留在
    equity_curve_index，避免破坏需要无量纲曲线的既有图表口径。
    """
    if not isinstance(result, dict):
        return result
    result['initial_capital'] = initial_capital
    curve = result.get('equity_curve') or []
    if not curve:
        return result
    # v7.24 FR-2: T+1 撮合路径产出的是金额序列，不再二次放大
    if result.get('execution_mode') == 'T+1_open':
        amounts = [round(float(x), 2) for x in curve if x is not None]
        if not amounts:
            return result
        result['equity_curve_index'] = [round(x / initial_capital, 6) for x in amounts]
        result['equity_curve'] = amounts
        result['final_equity'] = amounts[-1]
        result['total_pnl'] = round(amounts[-1] - initial_capital, 2)
        return result
    try:
        index = [float(x) for x in curve]
    except (TypeError, ValueError):
        return result
    result['equity_curve_index'] = [round(x, 6) for x in index]
    amounts = [round(initial_capital * x, 2) for x in index]
    result['equity_curve'] = amounts
    result['final_equity'] = amounts[-1]
    result['total_pnl'] = round(amounts[-1] - initial_capital, 2)
    return result


def attach_lookahead_flags(strategies) -> None:
    """v7.24 FR-3: 策略列表标注未来函数检查状态（未检查过则不阻塞列表）。"""
    try:
        from lookahead_guard import get_strategy_lookahead
        for s in strategies or []:
            rep = get_strategy_lookahead(s.get('id'), compute=False)
            if rep:
                s['lookahead_passed'] = bool(rep.get('passed'))
                s['lookahead_reason'] = rep.get('reason', '')
                s['credible'] = bool(rep.get('passed'))
    except Exception as e:  # noqa: BLE001
        logger.info('未来函数报告标注跳过: %s', e)


def attach_lookahead_credibility(result: dict, sid: str) -> None:
    """v7.24 FR-3: 回测结果挂未来函数结论并重算可信度（未通过即阻断展示）。"""
    try:
        from credibility_guard import evaluate_backtest_credibility
        from lookahead_guard import get_strategy_lookahead
        rep = get_strategy_lookahead(sid)
        if not rep:
            return
        result['lookahead'] = rep
        result['lookahead_passed'] = bool(rep.get('passed'))
        result['lookahead_reason'] = rep.get('reason', '')
        result['credibility'] = evaluate_backtest_credibility(result)
    except Exception as e:  # noqa: BLE001
        logger.info('未来函数门禁跳过(%s): %s', sid, e)


def default_end_sync() -> str:
    """同步版动态终点(最近工作日), 供 FakePortal 模拟窗口与 as_of 兜底使用。"""
    from datetime import date, timedelta
    d = date.today()
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d.isoformat()


def date_range(start: str, end: str, max_days: int) -> list:
    """生成日期序列(最多 max_days 个, 简化按工作日近似交易日)"""
    from datetime import date, timedelta
    s = date.fromisoformat(start)
    e = date.fromisoformat(end)
    days = (e - s).days
    step = max(1, days // max_days) if days > max_days else 1
    out = []
    d = s
    while d <= e and len(out) < max_days:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=step)
    return out or [start]


def future_returns(panel):
    """由面板收盘价生成次日收益(近似未来收益, 研究演示用)"""
    close = panel['close'].unstack('symbol')
    return close.pct_change().shift(-1)


def record_experiment(etype: str, subject: str, params: dict,
                      date_range_: list, summary: dict, result: dict = None,
                      app_version: str = '5.1.0') -> str | None:
    """研究历史持久化 (T-5.1.2 / FR-5.1.0.2): 把一次研究运行写入实验存储。

    静默失败(不阻塞主流程): 存储异常仅记录日志, 不影响研究结果返回。
    返回实验 id (写入成功) 或 None (跳过)。
    """
    try:
        from backend_info import APP_VERSION as _V  # 运行时取真实版本号
        _ver = _V
    except Exception:
        _ver = app_version
    try:
        return save_experiment({
            'type': etype,
            'subject': subject,
            'params': params or {},
            'date_range': date_range_ or [],
            'app_version': _ver,
            'summary': summary or {},
            'result': result or {},
        })
    except Exception as e:
        logger.warning('[research_store] 实验记录跳过: %s', e)
        return None


def resolve_portal(universe: Optional[list] = None, seed: int = 2026) -> tuple:
    """优先真实三源 DataPortal; 数据不可达(无网络/无 universe)时降级 FakePortal。

    Returns (portal, is_real): is_real=False 表示降级到可复现模拟数据。
    """
    # 有 universe 才尝试真实数据(无 universe 无从取数)
    if universe:
        try:
            from strategy_sdk.data_portal import RealDataPortal
            portal = RealDataPortal()
            # 探测: 用完整三源 fallback(get_kline_data 含东财→新浪兜底)
            probe = portal.source.get_kline_data(universe[0], period='daily', limit=5)
            probe_data = (probe or {}).get('data') or []
            if probe_data:
                return portal, True
            logger.info('真实数据探测为空(首源失败), 降级模拟')
        except Exception as e:
            logger.info('真实数据门户不可用, 降级模拟: %s', e)
    from strategy_sdk.testsupport import FakePortal
    # v7.14 (FR-2): 模拟数据窗口动态化(最近工作日往前约4个月), 不再硬编码
    from datetime import date, timedelta
    _end = date.fromisoformat(default_end_sync())
    _start = _end - timedelta(days=120)
    dates = date_range(_start.isoformat(), _end.isoformat(), 40)
    symbols = universe or [f'{600000 + i:06d}.SH' for i in range(24)]
    return FakePortal(dates=dates, symbols=symbols, seed=seed), False


def symbol_names(symbols):
    """v7.19 (FR-9): 代码 → 中文名批量映射（只查本地名称库，不发网络请求）。

    缺失的代码**不写入**（前端据此渲染 `—`），避免旧行为「代码即名称」的伪装。
    """
    if not symbols:
        return {}
    try:
        from stock_info import stock_manager
    except Exception:  # noqa: BLE001
        return {}
    out = {}
    for code in symbols:
        try:
            name = stock_manager.get_name(code)
        except Exception:  # noqa: BLE001
            name = ''
        if name and name != code:
            out[code] = name
    return out


# ─── v7.29: 研究计算同步实现 ────────────────────────────────────────────────
# 背景: 回测/扫描/因子计算都是 CPU/IO 密集的同步代码, 原先直接写在 async 路由内,
# 会占住 uvicorn 唯一事件循环 —— 一次 18 个月回测期间 /api/health、WS、菜单全部卡死。
# 现在: 路由层只做 `await asyncio.to_thread(...)`; 重计算本体放在这里,
# 独立子进程 (research_worker) 也可直接 import 本函数执行, 彻底与 Web 进程隔离。


def _strategy_or_404(sid):
    from fastapi import HTTPException
    from strategy_sdk.registry import StrategyNotFoundError, registry
    try:
        return registry.get(sid)
    except StrategyNotFoundError:
        raise HTTPException(status_code=404, detail=f'策略 {sid} 不存在')


def run_backtest_impl(sid: str, body: dict, portal_resolver=None) -> dict:
    """单策略回测 (同步实现, 语义与原 async 路由完全一致)

    portal_resolver: 路由层传入 _resolve_portal, 保持既有 monkeypatch/测试替换行为;
    独立子进程不传, 走本模块默认实现。
    """
    from fastapi import HTTPException
    from strategy_sdk.base import StrategyContext

    _portal_fn = portal_resolver or resolve_portal
    st = _strategy_or_404(sid)
    params = st.validate_params(body.get('params') or {})
    try:
        from strategy_sdk.backtest import backtest_holdings
        universe = list(getattr(st, 'universe', []) or []) or [f'{600000 + i:06d}.SH' for i in range(24)]
        portal, is_real = _portal_fn(universe=universe)
        if body.get('start_date') and body.get('end_date'):
            start, end = body.get('start_date'), body.get('end_date')
        else:
            months = int(body.get('months') or 18)
            _dstart, _dend = asyncio.run(default_research_range(months=months))
            end = body.get('end_date') or _dend
            start = body.get('start_date') or _dstart
        _raw_capital = body.get('initial_capital')
        if _raw_capital is None or _raw_capital == '':
            initial_capital = 1_000_000
        else:
            try:
                initial_capital = float(_raw_capital)
            except (TypeError, ValueError):
                raise HTTPException(status_code=400, detail='initial_capital 必须是数字')
            if initial_capital <= 0:
                raise HTTPException(status_code=400, detail='initial_capital 必须大于 0')
        try:
            fee_rate = float(body.get('fee_rate', body.get('commission_rate', 0.0003)))
            slippage = float(body.get('slippage', 0.001))
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail='fee_rate / slippage 必须是数字')
        if fee_rate < 0 or slippage < 0:
            raise HTTPException(status_code=400, detail='fee_rate / slippage 不能为负')
        ctx = StrategyContext(portal=portal, params=params, as_of=end)
        holdings = st.generate_signals(ctx)
        returns = prices = None
        if is_real:
            try:
                from backtest_execution import panel_to_returns_and_prices
                returns, prices = panel_to_returns_and_prices(
                    portal.get_panel(['open', 'close', 'high', 'low'], start, end, universe=universe))
            except Exception as e:
                logger.info('行情面板取数失败(%s), 回退收盘价近似', e)
        result = backtest_holdings(
            holdings, returns=returns, start_date=body.get('start_date'),
            end_date=body.get('end_date'), commission_rate=fee_rate,
            slippage=slippage, prices=prices, initial_capital=initial_capital,
        )
        if isinstance(result, dict) and result.get('success', True):
            scale_equity_to_capital(result, initial_capital)
            attach_lookahead_credibility(result, sid)
            _r = result
            record_experiment(
                'backtest', sid,
                {'params': params, 'initial_capital': initial_capital,
                 'commission_rate': fee_rate, 'slippage': slippage,
                 'engine_version': _r.get('engine_version', ''),
                 'execution_mode': _r.get('execution_mode', ''),
                 'adjust_mode': _r.get('adjust_mode', '')},
                [start, end],
                {'total_return': _r.get('total_return'),
                 'annual_return': _r.get('annual_return'),
                 'max_drawdown': _r.get('max_drawdown'),
                 'sharpe_ratio': _r.get('sharpe_ratio'),
                 'win_rate': _r.get('win_rate')},
                {'result': result})
        _bt_symbols = list(holdings.columns) if holdings is not None else []
        used_params = {'initial_capital': initial_capital, 'fee_rate': fee_rate,
                       'slippage': slippage, 'start_date': start, 'end_date': end,
                       'months': int(body.get('months') or 18)}
        return {'strategy_id': sid, 'params': params, 'data_degraded': not is_real,
                'symbol_names': symbol_names(_bt_symbols),
                'used_params': used_params,
                'result': result}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception('策略 %s 回测失败', sid)
        raise HTTPException(status_code=500, detail=f'回测失败: {e}')


def run_sweep_impl(sid: str, body: dict, portal_resolver=None) -> dict:
    """参数网格扫描 (同步实现)"""
    from fastapi import HTTPException

    _portal_fn = portal_resolver or resolve_portal
    st = _strategy_or_404(sid)
    param_grid = body.get('param_grid') or {}
    if not param_grid:
        raise HTTPException(status_code=400, detail='param_grid 不能为空')
    if body.get('start_date') and body.get('end_date'):
        start, end = body.get('start_date'), body.get('end_date')
    else:
        _dstart, _dend = asyncio.run(default_research_range(months=int(body.get('months') or 6)))
        start = body.get('start_date') or _dstart
        end = body.get('end_date') or _dend
    metric = body.get('metric') or 'annual_return'
    universe = list(getattr(st, 'universe', []) or []) or [f'{600000 + i:06d}.SH' for i in range(24)]
    portal, is_real = _portal_fn(universe=universe)
    try:
        from strategy_sdk.sweep import param_sweep
        results = param_sweep(
            st, param_grid, portal, start, end,
            metric=metric, max_combos=int(body.get('max_combos', 50)),
            universe=universe)
    except Exception as e:
        logger.exception('策略 %s 参数扫描失败', sid)
        raise HTTPException(status_code=500, detail=f'参数扫描失败: {e}')
    resp = {'sid': sid, 'data_degraded': not is_real, 'count': len(results),
            'metric': metric, 'results': results}
    try:
        if len(param_grid) == 1:
            from param_stability import overfit_diagnosis
            pkey = next(iter(param_grid))
            resp['param_stability'] = overfit_diagnosis(results, pkey, perf_key=metric)
        else:
            resp['param_stability'] = {'verdict': 'unknown',
                                       'note': '多维网格: 请按单参数维度查看稳定性'}
    except Exception as e2:
        logger.warning('参数稳定性诊断失败: %s', e2)
        resp['param_stability'] = {'verdict': 'unknown', 'note': '诊断不可用'}
    _best = (results[0] if results else {})
    _ps = resp.get('param_stability') or {}
    record_experiment(
        'sweep', sid,
        {'param_grid': param_grid, 'metric': metric},
        [start, end],
        {'count': len(results), 'best_param': _best.get('params'),
         'best_' + metric: _best.get(metric),
         'stability_verdict': _ps.get('verdict')},
        {'results': results, 'param_stability': _ps})
    return resp


def _factor_context(body: dict):
    """因子研究公共前置: 策略/因子/窗口解析"""
    from fastapi import HTTPException

    sid = body.get('sid', 'multi_factor')
    factor_key = body.get('factor_key', 'mom20')
    if body.get('start_date') and body.get('end_date'):
        start_date, end_date = body.get('start_date'), body.get('end_date')
    else:
        _dstart, _dend = asyncio.run(default_research_range(months=int(body.get('months') or 6)))
        start_date = body.get('start_date') or _dstart
        end_date = body.get('end_date') or _dend
    st = _strategy_or_404(sid)
    spec = next((s for s in st.factor_specs if s.name == factor_key), None)
    if spec is None:
        raise HTTPException(status_code=404, detail=f'策略 {sid} 无因子 {factor_key}')
    return sid, factor_key, start_date, end_date, st, spec


def run_factor_ic_impl(body: dict, portal_resolver=None) -> dict:
    """因子 IC 研究 (同步实现)"""
    from fastapi import HTTPException

    _portal_fn = portal_resolver or resolve_portal
    sid, factor_key, start_date, end_date, st, spec = _factor_context(body)
    try:
        from strategy_sdk.factor_engine import (compute_cross_section_factors,
                                                 evaluate_factor_ic)
        symbols = list(getattr(st, 'universe', []) or [])
        if not symbols:
            symbols = [f'{600000 + i:06d}.SH' for i in range(24)]
        portal, is_real = _portal_fn(universe=symbols)
        fields = list(spec.inputs or ['close'])
        panel = portal.get_panel(fields, start=start_date, end=end_date, universe=symbols)
        factor_values = compute_cross_section_factors(panel, [spec])
        if not factor_values:
            return {'factor_key': factor_key, 'sid': sid, 'report': {},
                    'data_degraded': not is_real,
                    'message': '因子计算无有效值(数据不足)'}
        fv = factor_values[factor_key]
        returns = future_returns(panel)
        report = evaluate_factor_ic(fv, returns, window_labels={'n1': 'n1'})
        _rpt = (report or {}).get('n1') or {}
        record_experiment(
            'factor_ic', f'{sid}/{factor_key}',
            {'factor_key': factor_key, 'window': 'n1'},
            [start_date, end_date],
            {'ic_mean': _rpt.get('ic_mean'), 'icir': _rpt.get('icir'),
             'win_rate': _rpt.get('win_rate'), 'grade': _rpt.get('grade')},
            {'report': report})
        return {'factor_key': factor_key, 'sid': sid, 'report': report,
                'data_degraded': not is_real,
                'fields': fields, 'date_range': [start_date, end_date]}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception('因子 IC 研究失败: %s', e)
        raise HTTPException(status_code=500, detail=f'因子 IC 研究失败: {e}')


def run_factor_detail_impl(body: dict, portal_resolver=None) -> dict:
    """因子详情面板 (同步实现)"""
    from fastapi import HTTPException

    _portal_fn = portal_resolver or resolve_portal
    sid, factor_key, start_date, end_date, st, spec = _factor_context(body)
    n_layers = int(body.get('n_layers', 5))
    try:
        from strategy_sdk.factor_engine import compute_cross_section_factors
        from factor_ic import build_detail_panels, build_factor_detail
        symbols = list(getattr(st, 'universe', []) or [])
        if not symbols:
            symbols = [f'{600000 + i:06d}.SH' for i in range(24)]
        portal, is_real = _portal_fn(universe=symbols)
        fields = list(spec.inputs or ['close'])
        panel = portal.get_panel(fields, start=start_date, end=end_date, universe=symbols)
        factor_values = compute_cross_section_factors(panel, [spec])
        if not factor_values:
            return {'factor_key': factor_key, 'sid': sid, 'detail': {},
                    'data_degraded': not is_real,
                    'message': '因子计算无有效值(数据不足)'}
        fv = factor_values[factor_key]
        returns = future_returns(panel)
        # v7.31 (FR-A3): 传价格矩阵, 多窗口未来收益用 shift(-N) 真实计算
        prices = panel['close'].unstack('symbol')
        panels = build_detail_panels(fv, returns, n_layers=n_layers, prices_df=prices)
        meta = {
            'name': factor_key,
            'category': getattr(spec, 'category', ''),
            'description': getattr(spec, 'description', ''),
            'params': dict(getattr(spec, 'params', {}) or {}),
            'inputs': list(getattr(spec, 'inputs', []) or []),
        }
        detail = build_factor_detail(panels['ic_panel'], panels['layer_panel'],
                                     meta, n_factors_tested=int(body.get('n_factors_tested', 10)))
        detail['decay_report'] = panels['decay_report']
        return {'factor_key': factor_key, 'sid': sid, 'detail': detail,
                'data_degraded': not is_real,
                'date_range': [start_date, end_date]}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception('因子详情失败: %s', e)
        raise HTTPException(status_code=500, detail=f'因子详情失败: {e}')


def run_factor_layer_impl(body: dict, portal_resolver=None) -> dict:
    """因子分层回测 (同步实现)"""
    from fastapi import HTTPException

    _portal_fn = portal_resolver or resolve_portal
    sid, factor_key, start_date, end_date, st, spec = _factor_context(body)
    n_layers = int(body.get('n_layers', 5))
    try:
        from strategy_sdk.factor_engine import (compute_cross_section_factors,
                                                 layer_backtest)
        symbols = list(getattr(st, 'universe', []) or [])
        if not symbols:
            symbols = [f'{600000 + i:06d}.SH' for i in range(24)]
        portal, is_real = _portal_fn(universe=symbols)
        fields = list(spec.inputs or ['close'])
        panel = portal.get_panel(fields, start=start_date, end=end_date, universe=symbols)
        factor_values = compute_cross_section_factors(panel, [spec])
        if not factor_values:
            return {'factor_key': factor_key, 'sid': sid, 'layers': [],
                    'message': '因子计算无有效值(数据不足)'}
        fv = factor_values[factor_key]
        returns = future_returns(panel)
        result = layer_backtest(fv, returns, n_layers=n_layers)
        result['factor_key'] = factor_key
        result['sid'] = sid
        result['data_degraded'] = not is_real
        record_experiment(
            'layer', f'{sid}/{factor_key}',
            {'factor_key': factor_key, 'n_layers': n_layers},
            [start_date, end_date],
            {'layers': result.get('layers'), 'monotonic': result.get('monotonic'),
             'spread': result.get('spread')},
            {'result': result})
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.exception('因子分层回测失败: %s', e)
        raise HTTPException(status_code=500, detail=f'因子分层回测失败: {e}')


def run_custom_backtest_impl(sid: str, body: dict) -> dict:
    """自定义策略本地回测 (同步实现)"""
    from fastapi import HTTPException
    from strategy_custom import backtest_custom

    body = body or {}
    try:
        result = backtest_custom(
            sid,
            start_date=body.get('start_date'),
            end_date=body.get('end_date'),
            capital=float(body.get('capital') or 100000.0),
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, '回测失败: ' + str(e))
    return {'data': result}
