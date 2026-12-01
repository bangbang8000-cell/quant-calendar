#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
策略研究 API 路由 (FR: 策略研究 P0 / P1-F8 因子研究)
- 策略列表/schema/参数更新
- 手工运行(互斥) / 回测
- 运行历史/结果
- PTrade 代码导出
- 因子研究: 单因子 IC 评价 / 分层回测
"""
import asyncio
import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException

from auth import get_non_guest_user
from strategy_db import StrategyBusyError, append_run, finish_run, get_run, list_runs
from strategy_sdk.base import StrategyContext
from strategy_sdk.labels import localize_run
from strategy_sdk.registry import registry, StrategyNotFoundError

# v7.14: 支撑层拆分 — 动态窗口/门户解析/实验持久化/面板工具 (使主文件回到 ≤700 行门禁内)
from .strategy_research_support import (
    symbol_names as _symbol_names,
    default_end_sync as _default_end_sync,
    resolve_portal as _resolve_portal,
    attach_lookahead_flags,
    run_backtest_impl,
    run_sweep_impl,
    run_factor_ic_impl,
    run_factor_detail_impl,
    run_factor_layer_impl,
    # v7.29: 兼容既有契约测试 — 换算纯函数仍由本模块暴露 (原实现已下沉 support)
    scale_equity_to_capital as _scale_equity_to_capital,  # noqa: F401
    record_experiment as _record_experiment,  # noqa: F401
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix='/strategies', tags=['策略研究'])


@router.get('')
async def list_strategies(_: Dict = Depends(get_non_guest_user)):
    """策略列表(内置注册表)"""
    strategies = registry.list()
    # v7.24 FR-3: 已产出未来函数报告时标注可信状态
    attach_lookahead_flags(strategies)
    # V6.9.4 (F6.1): 持仓数据文件缺失时附加可诊断提示 (策略定义列表不受影响)
    try:
        from data_parser import parser as _parser
        has_holdings = bool(getattr(_parser, 'holdings_data', None))
    except Exception:
        has_holdings = True  # 探测失败不打扰正常返回
    if not has_holdings:
        return {
            "strategies": strategies,
            "warn": "未找到策略持仓数据文件（多因子策略持仓*.csv 等 4 个文件），请检查 data 目录；策略定义列表仍可用",
        }
    return strategies


# ─── v3.21 (P0-6): 策略纳管中心 ────────────────────

@router.get('/lookahead-report')
async def lookahead_report(refresh: bool = False,
                           _: Dict = Depends(get_non_guest_user)):
    """v7.24 FR-3: 内置策略未来函数批量检查报告（通过/不通过 + 原因）。"""
    from lookahead_guard import build_lookahead_report
    return await asyncio.to_thread(build_lookahead_report, refresh)


@router.get('/governance')
async def governance_get(_: Dict = Depends(get_non_guest_user)):
    """纳管状态(4 内置策略)"""
    import strategy_governance as gov
    return {"data": {"strategies": gov.get_state()}}


@router.put('/governance')
async def governance_put(body: Dict, _: Dict = Depends(get_non_guest_user)):
    """更新纳管状态 {strategies: {sid: {enabled, schedule}}}"""
    import strategy_governance as gov
    new_state = gov.save_state(body.get('strategies') or {})
    return {"data": {"strategies": new_state}}


@router.post('/{sid}/run-once')
async def governance_run_once(sid: str, body: Dict = None,
                              _: Dict = Depends(get_non_guest_user)):
    """run-once: 运行策略生成持仓文件(可指定 as_of)"""
    import strategy_governance as gov
    from strategy_sdk.registry import StrategyNotFoundError
    try:
        # V4.7.1 (并发安全): 全市场模式 run-once 60-120s/策略, 移入后台线程防阻塞事件循环
        result = await asyncio.to_thread(gov.run_once, sid, (body or {}).get('as_of'))
    except StrategyNotFoundError:
        raise HTTPException(404, f'策略不存在或非纳管: {sid}')
    except RuntimeError as e:
        raise HTTPException(500, str(e))
    return {"data": result}


@router.get('/{sid}/holdings')
async def governance_holdings(sid: str, _: Dict = Depends(get_non_guest_user)):
    """列出该策略最近持仓文件"""
    import strategy_governance as gov
    return {"data": {"sid": sid, "holdings": gov.list_holdings(sid)}}


# ─── v3.21 (P0-3): 策略参数方案 profiles ────────────

@router.get('/{sid}/profiles')
async def list_profiles_api(sid: str, _: Dict = Depends(get_non_guest_user)):
    """列出策略已保存的参数方案"""
    try:
        registry.get(sid)
    except StrategyNotFoundError:
        raise HTTPException(404, f'策略不存在: {sid}')
    from strategy_db import list_profiles
    return {"data": {"sid": sid, "profiles": list_profiles(sid)}}


@router.post('/{sid}/profiles')
async def save_profile_api(sid: str, body: Dict, _: Dict = Depends(get_non_guest_user)):
    """保存参数方案 {name, params}"""
    try:
        registry.get(sid)
    except StrategyNotFoundError:
        raise HTTPException(404, f'策略不存在: {sid}')
    from strategy_db import save_profile
    try:
        prof = save_profile(sid, body.get('name') or '', body.get('params') or {},
                            bool(body.get('is_default')))
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"data": prof}


@router.delete('/{sid}/profiles/{profile_id}')
async def delete_profile_api(sid: str, profile_id: str,
                             _: Dict = Depends(get_non_guest_user)):
    """删除参数方案"""
    from strategy_db import delete_profile
    if not delete_profile(sid, profile_id):
        raise HTTPException(404, '方案不存在')
    return {"data": {"deleted": True}}


@router.get('/{sid}/schema')
async def get_strategy_schema(sid: str, _: Dict = Depends(get_non_guest_user)):
    """参数表单 schema(前端零构建渲染契约)"""
    try:
        return registry.get(sid).params_schema()
    except StrategyNotFoundError:
        raise HTTPException(status_code=404, detail=f'策略 {sid} 不存在')


@router.put('/{sid}')
async def update_strategy(sid: str, body: Dict[str, Any],
                          _: Dict = Depends(get_non_guest_user)):
    """更新策略参数覆盖/启停 — V4.0 母本制度: 内置 4 策略不可直接修改, 只能复制"""
    import strategy_governance as _gov
    if sid in _gov.BUILTIN_SIDS:
        raise HTTPException(status_code=400,
                            detail='内置策略为不可变母本, 不能直接修改; 请先复制为新策略再调整参数/代码')
    try:
        st = registry.get(sid)
    except StrategyNotFoundError:
        raise HTTPException(status_code=404, detail=f'策略 {sid} 不存在')
    params = body.get('params') or {}
    validated = st.validate_params(params)
    # V4.0 M3: 派生策略 show_in_calendar(默认 False, 研究不污染日历), 存 params 保留键
    show = body.get('show_in_calendar')
    if show is not None:
        validated['__show_in_calendar__'] = bool(show)
    elif '__show_in_calendar__' in params:
        validated['__show_in_calendar__'] = bool(params['__show_in_calendar__'])
    else:
        validated.setdefault('__show_in_calendar__', False)
    from strategy_db import upsert_def
    upsert_def(sid, {
        'name': st.name, 'version': st.version, 'type': st.id,
        'params': validated, 'enabled': body.get('enabled', True),
    })
    return {'id': sid, 'params': validated, 'enabled': body.get('enabled', True),
            'show_in_calendar': validated.get('__show_in_calendar__', False)}


@router.post('/{sid}/run')
async def run_strategy(sid: str, body: Dict[str, Any],
                       _: Dict = Depends(get_non_guest_user)):
    """手工运行(互斥) —— v7.14 (FR-7): 后台线程异步执行, 立即返回 running, 前端轮询 runs/{rid}"""
    try:
        st = registry.get(sid)
    except StrategyNotFoundError:
        raise HTTPException(status_code=404, detail=f'策略 {sid} 不存在')
    params = st.validate_params(body.get('params') or {})
    mode = body.get('mode', 'manual')
    try:
        rid = append_run(sid, st.version, params, mode, 'running')
    except StrategyBusyError as e:
        raise HTTPException(status_code=409, detail=str(e))

    import threading as _threading

    def _worker():
        try:
            # 数据门户: 真实三源优先, 不可达降级模拟
            universe = list(getattr(st, 'universe', []) or []) or [f'{600000 + i:06d}.SH' for i in range(24)]
            portal, is_real = _resolve_portal(universe=universe)
            # v3.21: 评估日支持前端传入 as_of(YYYY-MM-DD), 默认取最近交易日(数据中心最后一个交易日)
            as_of = body.get('as_of') or body.get('run_date')
            if not as_of:
                from data_sources import data_source_manager
                try:
                    latest = data_source_manager.get_index_daily('000300.SH', None)
                    as_of = str(latest.get('trade_date') or '')[:4] + '-' + str(latest.get('trade_date') or '')[4:6] + '-' + str(latest.get('trade_date') or '')[6:8]
                except Exception:
                    as_of = None
            # v7.14 (FR-2): 兜底日期动态化(今天), 不再硬编码 2026-08-18
            if not as_of or len(as_of) != 10:
                from datetime import date as _date
                as_of = _default_end_sync() or _date.today().isoformat()
            ctx = StrategyContext(portal=portal, params=params, as_of=as_of)
            holdings = st.generate_signals(ctx)
            _symbols = list(holdings.columns) if holdings is not None and len(holdings.columns) else []
            summary = {
                'holdings_days': len(holdings) if holdings is not None else 0,
                'symbols': _symbols,
                # v7.19 (FR-9): 名称随运行结果一起返回，前端不再「只有代码没有中文名」
                'symbol_names': _symbol_names(_symbols),
            }
            finish_run(rid, 'success', summary=summary)
        except Exception as e:
            logger.exception('策略 %s 运行失败', sid)
            try:
                finish_run(rid, 'failed', error=str(e))
            except Exception as e2:
                logger.error('运行 %s 失败状态落库异常: %s', rid, e2)

    _threading.Thread(target=_worker, daemon=True, name=f'strategy-run-{sid}').start()
    # V4.0 M1-2: data_degraded 由运行结果决定, 前端轮询 runs/{rid} 获取最终状态
    return {'id': rid, 'status': 'running', 'mode': mode}


@router.post('/{sid}/backtest')
async def backtest_strategy(sid: str, body: Dict[str, Any],
                            _: Dict = Depends(get_non_guest_user)):
    """回测: SDK 信号生成持仓矩阵 → 回测器(复用 backtest.py 绩效口径)

    v7.29: 重计算下沉到同步实现并在线程池执行 —— 单次 18 个月回测不再占住
    事件循环, health / 菜单 / WS 在回测期间保持响应。前端改走异步任务接口。
    """
    return await asyncio.to_thread(run_backtest_impl, sid, body, _resolve_portal)


@router.post('/{sid}/sweep')
async def strategy_param_sweep(sid: str, body: Dict[str, Any],
                               _: Dict = Depends(get_non_guest_user)):
    """参数网格扫描 (V4.0 M2-1 策略实验室): {param_grid: {key: [候选值]}, start_date,
    end_date, metric, max_combos} → 按 metric 降序的绩效表

    v7.29: 下沉同步实现 + 线程池执行, 避免网格扫描阻塞事件循环。
    """
    return await asyncio.to_thread(run_sweep_impl, sid, body, _resolve_portal)


@router.get('/{sid}/runs')
async def strategy_runs(sid: str, limit: int = 50,
                        _: Dict = Depends(get_non_guest_user)):
    """运行历史"""
    # v7.19 (FR-9): 运行记录补 status_cn / mode_cn / sid_cn，中文模式不再裸露 success/manual
    return [localize_run(r) for r in list_runs(sid, limit=limit)]


@router.get('/{sid}/runs/{rid}')
async def strategy_run_detail(sid: str, rid: str,
                              _: Dict = Depends(get_non_guest_user)):
    """单次运行详情"""
    r = get_run(rid)
    if not r or r['strategy_id'] != sid:
        raise HTTPException(status_code=404, detail='运行记录不存在')
    return localize_run(r)


@router.get('/{sid}/ptrade-code')
async def strategy_ptrade_code(sid: str, top_n: Optional[int] = None,
                               benchmark: Optional[str] = None,
                               universe_source: Optional[str] = None,
                               universe_codes: Optional[str] = None,
                               index_code: Optional[str] = None,
                               timing_enabled: Optional[bool] = None,
                               timing_index: Optional[str] = None,
                               timing_ma_window: Optional[int] = None,
                               stop_loss_pct: Optional[float] = None,
                               take_profit_pct: Optional[float] = None,
                               max_drawdown_pct: Optional[float] = None,
                               _: Dict = Depends(get_non_guest_user)):
    """导出 PTrade 可直接运行的策略代码(模板+参数填充+静态校验)
    P2: 三要素参数(选股范围/择时/风控)均可通过 query 透传"""
    try:
        st = registry.get(sid)
    except StrategyNotFoundError:
        raise HTTPException(status_code=404, detail=f'策略 {sid} 不存在')
    params: Dict[str, Any] = {}
    overrides = {
        'top_n': top_n, 'benchmark': benchmark,
        'universe_source': universe_source, 'universe_codes': universe_codes,
        'index_code': index_code, 'timing_enabled': timing_enabled,
        'timing_index': timing_index, 'timing_ma_window': timing_ma_window,
        'stop_loss_pct': stop_loss_pct, 'take_profit_pct': take_profit_pct,
        'max_drawdown_pct': max_drawdown_pct,
    }
    for k, v in overrides.items():
        if v is not None:
            params[k] = v
    try:
        code = st.to_ptrade_code(params)
        return {'strategy_id': sid, 'code': code}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== I3A (v3.22): 策略变体 / SelectionSpec / AI 交易码 ====================

@router.post('/{sid}/clone')
async def clone_strategy_api(sid: str, body: Dict = None,
                             _: Dict = Depends(get_non_guest_user)):
    """复制内置策略为 variant(独立 sid + 参数覆盖 + 母本信号层)"""
    import strategy_variant as sv
    from strategy_sdk.registry import StrategyNotFoundError
    try:
        result = sv.clone_strategy(sid, new_name=(body or {}).get("name"),
                                   params=(body or {}).get("params"))
    except StrategyNotFoundError:
        raise HTTPException(status_code=404, detail=f"策略 {sid} 不存在")
    return {"data": result}

@router.get('/variants')
async def list_variants_api(_: Dict = Depends(get_non_guest_user)):
    """列出全部 variant 策略"""
    import strategy_variant as sv
    return {"data": {"variants": sv.list_variants()}}

@router.get('/{sid}/selection-spec')
async def get_selection_spec_api(sid: str, _: Dict = Depends(get_non_guest_user)):
    """读取 SelectionSpec(可微调选股协议)"""
    import strategy_variant as sv
    return {"data": {"sid": sid, "spec": sv.get_selection_spec(sid),
                     "fields": sv.SPEC_FIELDS}}

@router.put('/{sid}/selection-spec')
async def put_selection_spec_api(sid: str, body: Dict,
                                 _: Dict = Depends(get_non_guest_user)):
    """保存 SelectionSpec"""
    import strategy_variant as sv
    spec = sv.save_selection_spec(sid, body.get("spec") or {})
    return {"data": {"sid": sid, "spec": spec}}

@router.post('/{sid}/ai-trade-code')
async def ai_trade_code_api(sid: str, body: Dict = None,
                            _: Dict = Depends(get_non_guest_user)):
    """AI 交易码: 读持仓矩阵 + SelectionSpec -> LLM 生成 PTrade 交易码(含风控)
    硬约束: 交易标的必须 ⊆ 持仓矩阵内股票(否则 400)"""
    import strategy_variant as sv
    try:
        result = sv.generate_ai_trade_code(
            sid, spec=(body or {}).get("spec"),
            matrix=(body or {}).get("matrix"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"data": result}

# ==================== 因子研究 (FR: P1-F8) ====================


@router.post('/factors/ic')
async def factor_ic_research(body: Dict[str, Any],
                             _: Dict = Depends(get_non_guest_user)):
    """单因子 IC 研究: 因子值 vs 次日收益 的横截面 Rank IC 评价

    v7.29: 下沉同步实现 + 线程池执行, 因子面板计算不再阻塞事件循环。
    """
    return await asyncio.to_thread(run_factor_ic_impl, body, _resolve_portal)


@router.post('/factors/detail')
async def factor_detail_research(body: Dict[str, Any],
                                 _: Dict = Depends(get_non_guest_user)):
    """因子详情面板 (T-5.1.16 / FR-5.1.1.6):
    定义/参数/覆盖度 + IC 衰减 + 换手率 + 多重检验 + 近1-2年专测。
    v7.29: 下沉同步实现 + 线程池执行。
    """
    return await asyncio.to_thread(run_factor_detail_impl, body, _resolve_portal)


@router.post('/factors/layer')
async def factor_layer_research(body: Dict[str, Any],
                                _: Dict = Depends(get_non_guest_user)):
    """因子分层回测: 按因子值分 n 层, 观察分层收益单调性

    v7.29: 下沉同步实现 + 线程池执行。
    """
    return await asyncio.to_thread(run_factor_layer_impl, body, _resolve_portal)


# 6.3.0 (T-6.3.0.4): 自定义策略 / 研究历史路由拆至子模块, 以子路由挂载 (路径与注册顺序不变)
from .strategy_research_custom import router as _custom_router  # noqa: E402
from .strategy_research_history import router as _history_router  # noqa: E402
# v7.29: 研究任务队列接口 (提交/轮询/取消) — 所有重计算走独立子进程
from .strategy_research_tasks import router as _tasks_router  # noqa: E402

router.include_router(_custom_router)
router.include_router(_history_router)
router.include_router(_tasks_router)
