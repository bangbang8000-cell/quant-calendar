#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
策略回测引擎
支持多策略历史表现回溯、收益率计算、风险指标分析
"""
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
import logging

from data_parser import parser

logger = logging.getLogger(__name__)


@dataclass
class BacktestResult:
    """回测结果数据结构"""
    strategy_id: str
    start_date: str
    end_date: str
    # v7.31 (FR-A7): 请求区间与实际采用区间分离, 禁止静默回退
    requested_start: str = ""
    effective_start: str = ""
    total_days: int = 0

    # 收益率指标
    total_return: float = 0.0  # 总收益率（复利）
    annual_return: Optional[float] = 0.0  # 年化收益率；样本不足时为 None
    annual_return_reason: str = ""  # 年化缺省原因（如"样本不足（<18个月）"）
    sample_months: float = 0.0  # 样本跨度（自然月）
    daily_returns: List[float] = field(default_factory=list)  # 日收益率序列

    # v7.24 FR-1: 结果口径契约
    engine_version: str = ""
    caliber_version: str = ""
    cost_model_version: str = ""
    adjust_mode: str = "qfq"
    execution_mode: str = "T+1_open"
    warnings: List[str] = field(default_factory=list)
    # v7.31 (FR-A5/A10): 约束与幸存者覆盖率（None=未知，不得当作 0 或 1）
    constraint_coverage: float = 0.0
    survivorship_coverage: Optional[float] = None
    # v7.32 (FR-1): 资金/费用口径原样回显（页面看不到 = 口径在黑箱里）
    cost_profile: Dict[str, Any] = field(default_factory=dict)

    # 风险指标
    max_drawdown: float = 0.0  # 最大回撤
    max_drawdown_duration: int = 0  # 最大回撤持续天数
    volatility: float = 0.0  # 波动率 (年化)
    sharpe_ratio: float = 0.0  # 夏普比率
    sortino_ratio: float = 0.0  # 索提诺比率
    win_rate: float = 0.0  # 胜率
    profit_loss_ratio: float = 0.0  # 盈亏比

    # 持仓统计
    avg_positions_per_day: float = 0.0  # 日均持仓数量
    total_trades: int = 0  # 总交易次数
    turnover_rate: float = 0.0  # 换手率

    # 净值曲线
    equity_curve: List[Dict[str, Any]] = field(default_factory=list)

    # 月度统计
    monthly_returns: Dict[str, float] = field(default_factory=dict)

    # 详细交易记录
    trade_history: List[Dict[str, Any]] = field(default_factory=list)

    # v3.18 (FR-3.18.8): 回测真实性 — 样本内/外 + 参数敏感性 + 过拟合警示
    insample_total_return: float = 0.0
    outsample_total_return: float = 0.0
    out_sample_ratio: float = 0.2
    parameter_sensitivity: Dict[str, Any] = field(default_factory=dict)
    overfit_warning: bool = False
    overfit_reason: str = ""

    # 状态
    success: bool = False
    message: str = ""


# ─── v7.32-T1（M0）: 指标层与区间解析已拆出 ───
# 本模块保留引擎与结果结构；纯函数指标在 backtest_metrics，取数/区间在 backtest_loader。
# 下面 re-export 保证 "from backtest import compute_period_metrics"（存量 12 处调用）不改一行。
from backtest_metrics import (  # noqa: E402,F401
    OUT_SAMPLE_RATIO,
    OUTSAMPLE_RETURN_RATIO,
    SENSITIVITY_PCTS,
    SENSITIVITY_SPREAD_RATIO,
    TRADING_DAYS_PER_MONTH,
    MIN_SAMPLE_MONTHS,
    MIN_SAMPLE_DAYS,
    _parse_ymd,
    _sample_months,
    attach_overfitting_analysis,
    compute_max_drawdown,
    compute_monthly_returns,
    compute_period_metrics,
    compute_profit_factor,
    kelly_fraction,
    overfitting_assessment,
    sensitivity_analysis,
    split_insample_outsample,
)
from backtest_loader import (  # noqa: E402,F401
    _normalize_date,
    _resolve_end_date,
    _resolve_start_date,
    build_signal_weights,
)


class BacktestEngine:
    """策略回测引擎"""

    def __init__(self, cost_model=None):
        from paths import DATA_DIR
        self.data_dir = DATA_DIR
        self.cache = {}  # 回测结果缓存
        # V5.0.2 T-5.0.21: 可插拔成本模型 2.0 (缺省=旧费率佣金万3+滑点千1+印花税)
        self.cost_model = cost_model

    def run_backtest(
        self,
        strategy_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        initial_capital: float = None,
        commission_rate: float = 0.0003,  # 万分之三手续费
        slippage: float = 0.0005,  # 万五滑点（v7.32 FR-1：与成本模型声明值归一）
        cost_model=None  # V5.0.2: 可插拔成本模型 (覆盖 commission_rate/slippage)
    ) -> BacktestResult:
        """
        运行单策略回测

        Args:
            strategy_id: 策略ID
            start_date: 开始日期 (YYYY-MM-DD), None 表示从最早数据开始
            end_date: 结束日期 (YYYY-MM-DD), None 表示到最新数据
            initial_capital: 初始资金
            commission_rate: 手续费率
            slippage: 滑点率

        Returns:
            BacktestResult 回测结果对象
        """
        # v7.32 FR-1: 资金默认值统一取 CostProfile（此前这里是 10 万，其余路径 100 万）
        if initial_capital is None:
            from cost_model import DEFAULT_INITIAL_CAPITAL
            initial_capital = float(DEFAULT_INITIAL_CAPITAL)
        result = BacktestResult(
            strategy_id=strategy_id,
            start_date=start_date or "",
            end_date=end_date or ""
        )

        try:
            # 获取所有可用日期
            all_dates = parser.get_available_dates()
            if not all_dates:
                result.message = "没有可用的持仓数据"
                return result

            # v7.31 (FR-A7): bisect 解析 + 请求/实际日期回显; 禁止静默回退到最早日
            requested_start = start_date
            if start_date:
                resolved_start = _resolve_start_date(start_date, all_dates)
                if resolved_start is None:
                    result.success = False
                    result.message = f"起始日期 {start_date} 晚于可用数据末端 {all_dates[-1]}"
                    return result
                start_date = resolved_start
            else:
                start_date = all_dates[0]

            if end_date:
                resolved_end = _resolve_end_date(end_date, all_dates)
                if resolved_end is None:
                    result.success = False
                    result.message = f"结束日期 {end_date} 早于可用数据起点 {all_dates[0]}"
                    return result
                end_date = resolved_end
            else:
                end_date = all_dates[-1]

            if _normalize_date(start_date) > _normalize_date(end_date):
                result.success = False
                result.message = f"区间无效：起始 {start_date} 晚于结束 {end_date}"
                return result

            result.requested_start = requested_start or start_date
            result.effective_start = start_date
            result.start_date = start_date
            result.end_date = end_date

            # 提取回测范围内的日期
            start_idx = all_dates.index(start_date) if start_date in all_dates else 0
            end_idx = all_dates.index(end_date) if end_date in all_dates else len(all_dates) - 1
            backtest_dates = all_dates[start_idx:end_idx + 1]

            if not backtest_dates:
                result.message = "指定日期范围内没有数据"
                return result

            # v3.2.0 fix: 校验策略是否存在, 无效策略直接返回失败 (不静默 fallback)
            from data_parser import STRATEGY_CONFIG
            valid_ids = list(STRATEGY_CONFIG.keys())
            if not any(strategy_id in sid or sid in strategy_id for sid in valid_ids):
                result.success = False
                result.message = f"未知策略: {strategy_id} (可用: {', '.join(valid_ids)})"
                return result

            result.total_days = len(backtest_dates)

            # ========== 运行回测（v7.24 FR-2：T+1 开盘撮合，禁止随机模拟） ==========
            from backtest_execution import (ExecutionConfig, load_qfq_bars,
                                            run_execution)

            signal_weights, codes = build_signal_weights(parser, strategy_id, backtest_dates)

            if not codes:
                result.success = False
                result.message = "回测区间内无该策略持仓，无法回测"
                return result

            bars = load_qfq_bars(sorted(codes), start=start_date, end=end_date)
            if not bars:
                result.success = False
                result.message = "无前复权行情面板（DWH 不可用或数据缺失），已拒绝随机模拟"
                return result

            # v7.31 (FR-A6): 外部 cost_model 优先, 结果落成本版本; 不再忽略形参
            if cost_model is not None:
                _cc = getattr(cost_model, 'config', None)
                cfg = ExecutionConfig(
                    initial_capital=float(initial_capital or 1.0),
                    commission_rate=getattr(_cc, 'commission_rate', commission_rate),
                    stamp_duty_rate=getattr(_cc, 'stamp_duty_rate', 0.0005),
                    slippage=getattr(_cc, 'slippage', slippage),
                    impact=getattr(_cc, 'impact', 0.0003),
                    min_commission=getattr(_cc, 'min_commission', 5.0),
                    transfer_fee_rate=getattr(_cc, 'transfer_fee_rate', 0.00001),
                )
                result.cost_model_version = getattr(cost_model, 'version', '') or 'cost_model_v2'
            else:
                cfg = ExecutionConfig(initial_capital=float(initial_capital or 1.0),
                                      commission_rate=commission_rate,
                                      slippage=slippage)
                result.cost_model_version = 'default_v7.32'
            # v7.32 FR-1: 无论走哪条分支，结果里都要能读回这套口径
            result.cost_profile = {
                'name': 'legacy_engine',
                'initial_capital': float(initial_capital or 0.0),
                'commission_rate': cfg.commission_rate,
                'stamp_duty_rate': cfg.stamp_duty_rate,
                'transfer_fee_rate': cfg.transfer_fee_rate,
                'slippage': cfg.slippage,
                'impact': cfg.impact,
                'min_commission': cfg.min_commission,
                'round_trip_rate': round(cfg.cost_model().round_trip_rate(), 6),
                'turnover_rate': round(cfg.cost_model().turnover_rate(), 6),
            }
            exec_res = run_execution(signal_weights, bars, cfg)
            if not exec_res.success:
                result.success = False
                result.message = exec_res.message or "撮合失败"
                return result

            result.equity_curve = [{
                "date": e["date"], "equity": e["equity"], "return": e["return"],
                "stocks": list(e.get("positions", {}).keys()),
            } for e in exec_res.equity_curve]
            result.daily_returns = exec_res.daily_returns
            result.trade_history = [{
                "date": t["date"], "stock": t["code"], "action": t["side"],
                "shares": t["shares"], "price": t["price"], "reason": "策略调仓",
            } for t in exec_res.trades]
            result.total_trades = len(result.trade_history)
            result.total_days = int(exec_res.metrics.get("total_days") or 0)
            result.total_return = float(exec_res.metrics.get("total_return") or 0.0)
            result.annual_return = exec_res.metrics.get("annual_return")
            result.annual_return_reason = exec_res.metrics.get("annual_return_reason", "")
            result.sample_months = float(exec_res.metrics.get("sample_months") or 0.0)
            result.max_drawdown = abs(float(exec_res.metrics.get("max_drawdown") or 0.0))
            result.volatility = float(exec_res.metrics.get("volatility") or 0.0)
            result.sharpe_ratio = float(exec_res.metrics.get("sharpe_ratio") or 0.0)
            result.sortino_ratio = float(exec_res.metrics.get("sortino_ratio") or 0.0)
            result.win_rate = float(exec_res.metrics.get("win_rate") or 0.0)
            # FR-12: 空序列/零基数除零保护（v7.24 起撮合层已保证 ≥2 个交易日）
            _n_days = len(result.daily_returns) or 0
            if _n_days <= 0:
                logger.warning("回测无有效交易日, 绩效指标置零")
            result.engine_version = "7.31.0"
            result.caliber_version = "7.31"
            result.adjust_mode = "qfq"
            result.execution_mode = "T+1_open"
            result.warnings = list(exec_res.warnings or [])
            result.constraint_coverage = float(
                getattr(exec_res, 'constraint_coverage', 0.0) or 0.0)
            # v7.31 (FR-A10): 幸存者覆盖率如实入报告（未知则 None + 警示）
            try:
                from survivorship import coverage as _surv_cov
                _universe = 0
                try:
                    from dwh.adapter import get_backend as _get_dwh
                    _st = _get_dwh().status() or {}
                    _universe = int(_st.get('symbols') or _st.get('stocks')
                                    or _st.get('stock_count') or 0)
                except Exception:
                    _universe = 0
                _sc = _surv_cov(_universe)
                result.survivorship_coverage = _sc['coverage']
                if _sc['coverage'] is not None and not _sc['governed']:
                    result.warnings.append(_sc['note'])
            except Exception as e:  # noqa: BLE001
                # 有意忽略: 覆盖率是**披露项**而非计算项, 取数失败时宁可不写也不伪造数字,
                # 缺失会体现为 survivorship_coverage=None, 前端按「未披露」展示。
                logger.debug('幸存者覆盖率计算失败, 按未披露处理: %s', e)
            _pos_counts = [len(e.get("positions") or {}) for e in exec_res.equity_curve]
            result.avg_positions_per_day = (
                sum(_pos_counts) / len(_pos_counts)) if _pos_counts else 0.0
            # v7.31 (FR-A8): 换手率统一为「期间累计成交额 / 平均净值」
            _notional = sum(float(t.get('notional') or 0.0) for t in exec_res.trades)
            _avg_equity = (sum(e['equity'] for e in exec_res.equity_curve) / len(exec_res.equity_curve)
                           if exec_res.equity_curve else 0.0)
            result.turnover_rate = round(_notional / _avg_equity * 100, 2) if _avg_equity > 0 else 0.0
            # v7.31 (FR-A8): 盈亏比按日收益金额口径（盈利日金额 / 亏损日金额），不再恒 0
            _pf = compute_profit_factor(result.daily_returns)
            result.profit_loss_ratio = 0.0 if _pf == float('inf') else float(_pf)
            result.monthly_returns = self._calculate_monthly_returns(result.equity_curve)

            # v7.31 (FR-A1): 参数敏感性真实重跑（扰动成本与滑点后完整撮合）
            try:
                def _eval_exec(pct):
                    c = ExecutionConfig(
                        initial_capital=cfg.initial_capital,
                        commission_rate=cfg.commission_rate * (1 + pct),
                        stamp_duty_rate=cfg.stamp_duty_rate,
                        slippage=cfg.slippage * (1 + pct),
                        impact=cfg.impact,
                        min_commission=cfg.min_commission,
                        lot_size=cfg.lot_size,
                        star_lot_size=cfg.star_lot_size,
                        max_defer_days=cfg.max_defer_days,
                        rebalance_tolerance=cfg.rebalance_tolerance,
                        max_adv_ratio=cfg.max_adv_ratio,
                    )
                    r = run_execution(signal_weights, bars, c)
                    return float(r.metrics.get('total_return')) if r.success else None

                attach_overfitting_analysis(result, evaluate=_eval_exec)
            except Exception as e:
                logger.warning(f"回测真实性分析失败 (忽略): {e}")

            result.success = True
            result.message = "回测完成"

        except Exception as e:
            logger.error(f"回测失败: {e}")
            result.message = f"回测失败: {e}"

        return result

    def run_multi_strategy_backtest(
        self,
        strategy_ids: List[str],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        weights: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        多策略组合回测

        Args:
            strategy_ids: 策略ID列表
            start_date: 开始日期
            end_date: 结束日期
            weights: 各策略权重, None表示等权

        Returns:
            组合回测结果
        """
        # 运行单策略回测
        results = {}
        for sid in strategy_ids:
            results[sid] = self.run_backtest(sid, start_date, end_date)

        # 默认等权分配
        if not weights:
            weights = {sid: 1.0 / len(strategy_ids) for sid in strategy_ids}

        # 计算组合净值曲线
        all_dates = set()
        for res in results.values():
            if res.success:
                all_dates.update(item['date'] for item in res.equity_curve)

        date_list = sorted(all_dates)

        portfolio_equity = []
        for date in date_list:
            total_equity = 0
            for sid, res in results.items():
                if res.success:
                    equity_item = next((e for e in res.equity_curve if e['date'] == date), None)
                    if equity_item:
                        total_equity += equity_item['equity'] * weights[sid]

            if total_equity > 0:
                portfolio_equity.append({
                    'date': date,
                    'equity': round(total_equity, 2)
                })

        return {
            'strategy_results': {sid: res.__dict__ for sid, res in results.items()},
            'weights': weights,
            'portfolio_equity': portfolio_equity
        }

    def _calculate_max_drawdown(self, equity_curve: List[Dict]) -> Tuple[float, int]:
        """计算最大回撤和回撤持续天数（v7.32-T1：委托 backtest_metrics）"""
        return compute_max_drawdown(equity_curve)

    def _calculate_monthly_returns(self, equity_curve: List[Dict]) -> Dict[str, float]:
        """计算月度收益率（v7.32-T1：委托 backtest_metrics）"""
        return compute_monthly_returns(equity_curve)

    def _next_trading_day(self, date: str, all_dates: List[str]) -> Optional[str]:
        """查找下一个交易日（v7.32-T1：委托 backtest_loader）"""
        from backtest_loader import next_trading_day
        return next_trading_day(date, all_dates)

    def _prev_trading_day(self, date: str, all_dates: List[str]) -> Optional[str]:
        """查找上一个交易日（v7.32-T1：委托 backtest_loader）"""
        from backtest_loader import prev_trading_day
        return prev_trading_day(date, all_dates)

    def get_backtest_summary(self, result: BacktestResult) -> Dict[str, Any]:
        """获取回测摘要（用于前端展示）"""
        return {
            'strategy_id': result.strategy_id,
            'start_date': result.start_date,
            'end_date': result.end_date,
            'requested_start': getattr(result, 'requested_start', ''),
            'effective_start': getattr(result, 'effective_start', ''),
            'total_days': result.total_days,

            # 收益指标
            'total_return': round(result.total_return, 2),
            'annual_return': None if result.annual_return is None else round(result.annual_return, 2),
            'annual_return_reason': getattr(result, 'annual_return_reason', ''),
            'sample_months': getattr(result, 'sample_months', 0.0),
            'engine_version': getattr(result, 'engine_version', ''),
            'caliber_version': getattr(result, 'caliber_version', ''),
            'cost_model_version': getattr(result, 'cost_model_version', ''),
            'adjust_mode': getattr(result, 'adjust_mode', 'qfq'),
            'execution_mode': getattr(result, 'execution_mode', 'T+1_open'),
            'warnings': list(getattr(result, 'warnings', []) or []),
            'constraint_coverage': getattr(result, 'constraint_coverage', 0.0),
            'cost_profile': getattr(result, 'cost_profile', {}) or {},
            'survivorship_coverage': getattr(result, 'survivorship_coverage', None),

            # 风险指标
            'max_drawdown': round(result.max_drawdown, 2),
            'volatility': round(result.volatility, 2),
            'sharpe_ratio': round(result.sharpe_ratio, 2),
            'sortino_ratio': round(result.sortino_ratio, 2),
            'win_rate': round(result.win_rate, 2),
            'profit_loss_ratio': round(result.profit_loss_ratio, 2),

            # 交易统计
            'avg_positions': round(result.avg_positions_per_day, 2),
            'total_trades': result.total_trades,
            'turnover_rate': round(result.turnover_rate, 2),

            'success': result.success,
            'message': result.message
        }


# 全局单例
backtest_engine = BacktestEngine()


if __name__ == "__main__":
    # 测试回测引擎
    logger.info("=" * 60)
    logger.info("📊 策略回测引擎测试")
    logger.info("=" * 60)

    from data_parser import STRATEGY_CONFIG

    for sid in STRATEGY_CONFIG.keys():
        logger.info(f"\n🔍 回测策略: {sid}")
        result = backtest_engine.run_backtest(sid)
        summary = backtest_engine.get_backtest_summary(result)
        logger.info(f"   总收益率: {summary['total_return']}%")
        logger.info(f"   年化收益: {summary['annual_return']}%")
        logger.info(f"   最大回撤: {summary['max_drawdown']}%")
        logger.info(f"   夏普比率: {summary['sharpe_ratio']}")
        logger.info(f"   胜率: {summary['win_rate']}%")


# ─── V4.9 (P3): 回测历史持久化 ───

# v7.15 (FR-6 / E1): 回测历史存取拆至 backtest_history_store — 本模块仅转发保持兼容
from backtest_history_store import (  # noqa: E402,F401
    BACKTEST_HISTORY_FILE,
    _get_history_file,
    save_backtest_result,
    get_backtest_history,
)


