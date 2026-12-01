#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
策略回测 API 路由 (v3.9.10: 归因看板端点)
"""
import asyncio
from fastapi import APIRouter, Depends, HTTPException
import logging

from typing import Dict, Any

from backtest import backtest_engine, save_backtest_result, get_backtest_history
from auth import get_non_guest_user, get_current_active_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/backtest", tags=["策略回测"])

# v7.24 FR-4: 最小样本门槛（与 PRD §4 一致）
MIN_SAMPLE_MONTHS = 18
MIN_SAMPLE_DAYS = 360


def _sample_info(summary: Dict[str, Any]) -> Dict[str, Any]:
    """回测表单/结果页展示：实际区间 / 数据跨度 / 有效交易日 / 是否满足 18 个月。"""
    months = float(summary.get('sample_months') or 0.0)
    days = int(summary.get('total_days') or 0)
    meets = months >= MIN_SAMPLE_MONTHS and days >= MIN_SAMPLE_DAYS
    reason = summary.get('annual_return_reason') or ('' if meets else '样本不足（<18个月）')
    return {
        'start_date': summary.get('start_date'),
        'end_date': summary.get('end_date'),
        'data_span_months': round(months, 1),
        'effective_days': days,
        'required_months': MIN_SAMPLE_MONTHS,
        'required_days': MIN_SAMPLE_DAYS,
        'meets_min_sample': meets,
        'reason': reason,
        'repair': {'endpoint': '/api/dwh/refresh', 'kind': 'daily-k'},
    }


def _data_coverage() -> Dict[str, Any]:
    """DWH 行情覆盖（不可用时如实返回 available=False，不阻塞回测响应）。"""
    repair = {'endpoint': '/api/dwh/refresh', 'kind': 'daily-k'}
    try:
        from dwh import get_backend
        st = get_backend().status()
    except Exception as e:  # noqa: BLE001 — 依赖缺失/未构建时如实降级
        return {'available': False, 'reason': f'{type(e).__name__}: {str(e)[:120]}',
                'earliest_date': None, 'latest_date': None,
                'coverage_months': 0.0, 'meets_18m': False, 'repair': repair}
    months = float(st.get('coverage_months') or 0.0)
    return {
        'available': bool(st.get('available')),
        'earliest_date': st.get('earliest_date'),
        'latest_date': st.get('latest_date'),
        'coverage_months': months,
        'meets_18m': months >= MIN_SAMPLE_MONTHS,
        'repair': repair,
    }


@router.post("/export")
async def export_backtest_report(body: Dict[str, Any],
                                 user: dict = Depends(get_current_active_user)):
    """回测报告导出 (V5.0.2 T-5.0.26): {result: {...}, fmt: 'csv'|'html'} → 文件落盘
    零依赖: CSV(UTF-8 BOM Excel 兼容) / 自包含 HTML(浏览器打印 PDF)。"""
    from backtest_report import save_report
    result = body.get("result") or {}
    fmt = body.get("fmt") or "csv"
    if not result:
        raise HTTPException(status_code=400, detail="result 不能为空")
    out = save_report(result, fmt)
    if not out.get("success"):
        raise HTTPException(status_code=400, detail=out.get("message", "导出失败"))
    return {"success": True, "filename": out["filename"],
            "path": out["path"], "bytes": out["bytes"]}


@router.post("/{strategy_id}")
async def run_strategy_backtest(
    strategy_id: str,
    params: Dict[str, Any],
    _: Dict = Depends(get_non_guest_user)
):
    """运行单策略回测 (v7.29: 线程池执行, 引擎计算不再阻塞事件循环)"""
    return await asyncio.to_thread(_run_strategy_backtest_sync, strategy_id, params)


def _run_strategy_backtest_sync(strategy_id: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """单策略回测同步实现 (线程/子进程内可复用)"""
    try:
        result = backtest_engine.run_backtest(
            strategy_id=strategy_id,
            start_date=params.get("start_date"),
            end_date=params.get("end_date"),
            initial_capital=params.get("initial_capital", 100000.0),
            commission_rate=params.get("commission_rate", 0.0003),
            slippage=params.get("slippage", 0.001)
        )

        summary = backtest_engine.get_backtest_summary(result)
        # v7.16 FR-8: 可信度闸门 — 把 credibility_guard 接入回测响应
        # has_benchmark/cost_rate 由请求参数驱动; 未提供则据实标注为不达标(诚实)
        try:
            from credibility_guard import credibility_report
            _cost = float(params.get("commission_rate", 0.0003)) + float(params.get("slippage", 0.001))
            _cred = credibility_report(
                trades=int(summary.get("total_trades") or 0),
                sample_days=int(summary.get("total_days") or 0),
                has_benchmark=bool(params.get("benchmark")),
                cost_rate=_cost,
            )
            summary["credibility"] = _cred
        except Exception as _ce:
            logger.warning("可信度检查失败: %s", _ce)
            summary["credibility"] = {"healthy": False, "grade": "unknown",
                                      "warnings": ["可信度检查未执行"], "checks": {}}
        # V4.9 (P3): 保存回测结果到历史
        save_backtest_result(strategy_id, summary, {
            "start_date": params.get("start_date"),
            "end_date": params.get("end_date"),
            "initial_capital": params.get("initial_capital", 100000.0),
        })
        return {
            "success": result.success,
            "summary": summary,
            "sample_info": _sample_info(summary),
            "data_coverage": _data_coverage(),
            "equity_curve": result.equity_curve,
            "monthly_returns": result.monthly_returns,
            "trade_history": result.trade_history,
            "message": result.message
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"回测失败: {e}")


@router.post("/multi")
async def run_multi_strategy_backtest(
    params: Dict[str, Any],
    _: Dict = Depends(get_non_guest_user)
):
    """运行多策略组合回测 (v7.29: 线程池执行, 不再阻塞事件循环)"""
    return await asyncio.to_thread(_run_multi_strategy_backtest_sync, params)


def _run_multi_strategy_backtest_sync(params: Dict[str, Any]) -> Dict[str, Any]:
    """多策略组合回测同步实现"""
    try:
        result = backtest_engine.run_multi_strategy_backtest(
            strategy_ids=params.get("strategy_ids", []),
            start_date=params.get("start_date"),
            end_date=params.get("end_date"),
            weights=params.get("weights")
        )
        if isinstance(result, dict):
            result["data_coverage"] = _data_coverage()
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"多策略回测失败: {e}")


# ─── v3.9.10: 策略归因看板 ─────────────────────────────────────

@router.get("/attribution/{strategy_id}")
async def get_strategy_attribution(
    strategy_id: str,
    _: Dict = Depends(get_non_guest_user)
):
    """
    策略归因分析 — 收益拆解 + 月度热力图数据

    Returns:
        - monthly_returns: 各月收益 (用于热力图)
        - equity_curve: 净值曲线
        - risk_metrics: 风险指标汇总
        - trade_analysis: 交易统计分析
    """
    try:
        import numpy as np

        # 运行回测获取数据
        result = backtest_engine.run_backtest(strategy_id=strategy_id)
        if not result.success:
            return {"success": False, "message": result.message}

        # 归因分析
        monthly = result.monthly_returns
        equity = result.equity_curve

        # 月度热力图数据: [{year, month, return}]
        heatmap_data = []
        for k, v in sorted(monthly.items()):
            parts = k.split('-')
            heatmap_data.append({
                "year": int(parts[0]),
                "month": int(parts[1]) if len(parts) > 1 else 0,
                "return": round(v * 100, 2)
            })

        # 净值曲线摘要 (按季度采样)
        equity_sampled = equity[::max(1, len(equity) // 60)]

        # 交易分析
        trades = result.trade_history or []
        win_trades = [t for t in trades if t.get("return", 0) > 0]
        lose_trades = [t for t in trades if t.get("return", 0) <= 0]

        trade_analysis = {
            "total": len(trades),
            "wins": len(win_trades),
            "losses": len(lose_trades),
            "win_rate": round(result.win_rate * 100, 2),
            "profit_loss_ratio": round(result.profit_loss_ratio, 2) if result.profit_loss_ratio else 0,
            "avg_win_return": round(np.mean([t.get("return", 0) for t in win_trades]) * 100, 2) if win_trades else 0,
            "avg_loss_return": round(np.mean([t.get("return", 0) for t in lose_trades]) * 100, 2) if lose_trades else 0,
            "turnover_rate": round(result.turnover_rate * 100, 2) if result.turnover_rate else 0,
        }

        return {
            "success": True,
            "data": {
                "strategy_id": strategy_id,
                "period": f"{result.start_date} ~ {result.end_date}",
                "summary": backtest_engine.get_backtest_summary(result),
                "heatmap_data": heatmap_data,
                "equity_sampled": equity_sampled,
                "trade_analysis": trade_analysis,
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"归因分析失败: {e}")


# ─── V5.0.2 T-5.0.22: 基准对比 — 可用基准列表 ───

@router.get("/benchmarks")
async def list_benchmarks(user: dict = Depends(get_current_active_user)):
    """可用回测基准 (沪深300/中证500/中证1000 + 自定义指数代码)。"""
    from benchmark import BENCHMARKS
    return {"success": True, "data": {
        "benchmarks": [
            {"key": k, "code": v["code"], "label": v["label"]}
            for k, v in BENCHMARKS.items()
        ],
        "custom": "可直接传指数代码作为自定义基准 (如 000688.SH)",
    }}


# ─── V4.9 (P3): 回测历史列表 ───

@router.get("/history")
async def list_backtest_history(
    days: int = 30,
    sid: str = '',
    limit: int = 100,
    user: dict = Depends(get_current_active_user),
):
    """V4.9 (P3): 回测历史记录列表"""
    history = get_backtest_history(days=days, sid=sid, limit=limit)
    return {"success": True, "data": history, "count": len(history)}
