#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V5.0.9 (T-5.0.92): scheduler 模块级函数 — 拆自原 scheduler.py 顶层
独立模块避免 __init__ 循环导入。"""
import logging
import os

logger = logging.getLogger(__name__)

import scheduler as _m  # 共享状态经包级解析 (测试 patch("scheduler.X") 有效)  # noqa: E402

PULL_ALERT_THRESHOLD = 3
HISTORY_FILE = os.path.join(_m.DATA_DIR, "scheduler_history.json")
_HISTORY_MAX = 5000


def count_holdings_rows(date):
    """v7.16 FR-2 / v7.30 FR-8: 统计某交易日目标日自身在池数。

    优先读冻结集合 counts.in_pool; 回退日视图 in_pool_count/total。异常返回 0。
    """
    try:
        import calendar_sets as _cs
        frozen = _cs.read_sets(date)
        if frozen:
            return int((frozen.get('counts') or {}).get('in_pool') or 0)
    except Exception as e:  # noqa: BLE001 — 集合不可读时回退日视图
        logger.warning("冻结集合不可读, 回退日视图计数: %s", e)
    try:
        view = _m.views_aggregator.get_day_view(date) or {}
        return int(view.get('in_pool_count', view.get('total')) or 0)
    except Exception:
        return 0

def strategy_effective_date(today: str) -> str:
    """v7.24 FR-5: 信号日 → 下一交易日（生效日），异常时原样返回。"""
    try:
        import stock_calendar as _sc
        return _sc.next_trade_date_str(today)
    except Exception:  # noqa: BLE001
        return today


def strategy_catchup_due(schedule_time: str, now=None) -> bool:
    """v7.24 FR-5: 交易日已过计划时间且当日尚无生效日持仓 → 需要补跑。"""
    try:
        from datetime import datetime
        from timeutil import cst_today
        import stock_calendar as _sc
        now = now or datetime.now()
        today = cst_today()
        if not _sc.is_trade_date_str(today) or now.strftime('%H:%M') < schedule_time:
            return False
        try:
            import calendar_sets as _cs
            if _cs.read_sets(_sc.next_trade_date_str(today)):
                return False  # v7.30: 已有冻结集合(含空结果) → 不算缺失
        except Exception as e:  # noqa: BLE001
            logger.warning("补齐判定读取冻结集合失败: %s", e)
        return count_holdings_rows(_sc.next_trade_date_str(today)) <= 0
    except Exception:  # noqa: BLE001
        return False


CORE_SIDS = {"multi_factor", "sector_rotation", "capital_flow", "index_enhance"}


def run_strategy_once(progress_cb=None, mode="nightly", signal_date=None, target_date=None):
    """执行所有启用策略的 run-once (同步, 供调度任务与手工触发共用)
    返回 (ok, executed, errors)

    v7.27 (FR-4): 显式模式
      mode="nightly"  — 收盘后: signal=今日(或指定), target=next_trade_day(signal)
      mode="backfill" — 开盘前补齐: target=今日(或指定), signal=prev_trade_day(target)
    非交易日直接跳过(不执行/不校验/不记失败/不建目录)。
    progress_cb(sid, stage): V4.9.2 可选进度回调 (stage: generating/done), 供执行监控
    """
    import strategy_governance as gov
    from timeutil import cst_today
    import stock_calendar as _sc
    if mode == "backfill":
        target = str(target_date or cst_today())[:10]
        if not _sc.is_trade_date_str(target):
            logger.info("非交易日(%s), 跳过开盘前补齐", target)
            return True, [], []
        signal = str(signal_date or _sc.prev_trade_date_str(target))[:10]
    else:
        signal = str(signal_date or cst_today())[:10]
        if not _sc.is_trade_date_str(signal):
            logger.info("非交易日(%s), 跳过策略定期运行", signal)
            return True, [], []
        target = str(target_date or _sc.next_trade_date_str(signal))[:10]
    state = gov.get_state()
    executed = []
    errors = []
    for sid, s in state.items():
        if not s.get("enabled"):
            continue
        try:
            if progress_cb:
                progress_cb(sid, "generating")
            if mode == "backfill":
                gov.run_once_for_target(sid, signal, target, backfill=True)
            else:
                gov.run_once(sid, signal)
            executed.append(sid)
            if progress_cb:
                progress_cb(sid, "done")
        except Exception as e:
            # v7.27 (FR-4) / v7.30 (FR-8): 空矩阵属正常研究结果 → warning, 不把整批标记失败
            if "持仓矩阵为空" in str(e) and sid not in CORE_SIDS:
                logger.warning("非核心策略 %s 无信号(空矩阵), 跳过: %s", sid, e)
                continue
            logger.error("策略 %s 定期运行失败: %s", sid, e)
            errors.append({"sid": sid, "error": str(e)[:120]})
    return (not errors, executed, errors)


def _is_variant_sid(gov, sid):
    try:
        return bool(gov._is_variant(sid))
    except Exception:  # noqa: BLE001 — 判定失败按主策略处理(更保守)
        return False


def is_trading_day(date_str):
    """v7.27 (FR-4): 交易日判断(经 stock_calendar, 便于测试打桩)。
    日历不可用时保守按交易日处理(宁跑不停)。"""
    try:
        import stock_calendar as _sc
        return bool(_sc.is_trade_date_str(str(date_str)[:10]))
    except Exception:  # noqa: BLE001
        return True


def has_own_holdings(date):
    """v7.27 (FR-4): 目标日是否已有自有持仓 CSV(非继承/非空目录)。"""
    try:
        d = os.path.join(_m.DATA_DIR, "holdings", str(date)[:10])
        if not os.path.isdir(d):
            return False
        return any(f.endswith(".csv") for f in os.listdir(d))
    except Exception:  # noqa: BLE001
        return False


def ensure_holdings_for(target_date, progress_cb=None):
    """v7.27 (FR-4): 开盘前补齐 — 交易日无自有持仓时以上一交易日为信号日补生成。

    幂等: 已有自有持仓直接 noop; 非交易日 skipped; 其余 backfilled/failed。
    返回 dict: {mode, signal_date, target_date, executed, errors}
    """
    import stock_calendar as _sc
    target = str(target_date)[:10]
    if not _sc.is_trade_date_str(target):
        return {"mode": "skipped", "signal_date": None, "target_date": target,
                "executed": [], "errors": []}
    if has_own_holdings(target):
        return {"mode": "noop", "signal_date": _sc.prev_trade_date_str(target),
                "target_date": target, "executed": [], "errors": []}
    signal = _sc.prev_trade_date_str(target)
    logger.info("开盘前补齐: 信号日 %s → 目标日 %s", signal, target)
    ok, executed, errors = run_strategy_once(
        progress_cb=progress_cb, mode="backfill", signal_date=signal, target_date=target)
    return {"mode": "backfilled" if ok else "failed", "signal_date": signal,
            "target_date": target, "executed": executed, "errors": errors,
            "ok": bool(ok)}

def verify_day_ingest(date, agg=None):
    """V4.9.2 (F1.2) / v7.30 (FR-8): 校验目标日持仓已进入日视图。

    严格口径: 交易日必须校验**目标日自身产物**（不能再拿"最近可用日"包装成功）；
    仅非交易日允许回退到最近交易日校验。空结果(status=empty)视为有效产物。
    """
    from views_aggregator import views_aggregator as _default_agg
    agg = agg or _default_agg
    dates = list(getattr(agg, "all_dates", None) or [])
    if not dates:
        return False, "聚合器无可用日期"
    probe = date
    try:
        import datetime as _dt
        _d = _dt.datetime.strptime(date, "%Y-%m-%d").date()
        _first = _dt.datetime.strptime(dates[0], "%Y-%m-%d").date()
    except Exception as _e:
        return False, f"{date} 日期格式无效: {str(_e)[:40]}"
    # 早于聚合器最早日期 → 不可校验
    if _d < _first:
        return False, f"{date} 不在聚合器可用日期内(共{len(dates)}天, 最早 {dates[0]})"
    # 交易日: 严格校验目标日
    if is_trading_day(date) and date not in dates:
        return False, f"{date} 日视图为空(目标日无自身产物; 最近可用 {dates[-1]})"
    # 非交易日: 回退到最近可用日期
    while probe not in dates:
        _d -= _dt.timedelta(days=1)
        if _d < _first:
            return False, f"{date} 不在聚合器可用日期内(共{len(dates)}天, 最早 {dates[0]})"
        probe = _d.strftime("%Y-%m-%d")
    try:
        day = agg.get_day_view(probe) or {}
        total = int(day.get("in_pool_count", day.get("total")) or 0)
        status = day.get("status")
    except Exception as e:
        return False, f"{probe} 日视图查询失败: {str(e)[:60]}"
    if status == "empty" and probe == date:
        return True, f"{probe} 日视图已生成(当日无入选, total=0)"
    if total <= 0:
        return False, f"{probe} 日视图为空(目标日无自身产物; 最近可用 {probe}, 原始请求 {date})"
    return True, f"{probe} 日视图已可见(total={total}, 原始请求 {date})"

def scan_csv_files(dirs, recursive=False):
    """扫描多个目录下 .csv 的 mtime (V4.9.2 扩展: 含 data/holdings 递归目录).

    recursive=True 时遍历子目录(适配 holdings/{日期}/*.csv 结构).
    返回 {绝对路径: mtime}
    """
    import os as _os
    mtimes = {}
    for d in dirs:
        if not d or not _os.path.isdir(d):
            continue
        if recursive:
            for root, _subdirs, files in _os.walk(d):
                for fname in files:
                    if fname.endswith(".csv"):
                        fpath = _os.path.join(root, fname)
                        try:
                            mtimes[fpath] = _os.path.getmtime(fpath)
                        except OSError as e:
                            # 可降级: 单个 CSV 取 mtime 失败仅该文件不参与变动检测
                            logger.warning("[scheduler] CSV mtime 读取失败, 跳过该文件: %s", e)
        else:
            for fname in _os.listdir(d):
                if fname.endswith(".csv"):
                    fpath = _os.path.join(d, fname)
                    try:
                        mtimes[fpath] = _os.path.getmtime(fpath)
                    except OSError as e:
                        # 可降级: 单个 CSV 取 mtime 失败仅该文件不参与变动检测
                        logger.warning("[scheduler] CSV mtime 读取失败, 跳过该文件: %s", e)
    return mtimes

def detect_csv_changes(prev_mtimes: dict, current_mtimes: dict):
    """检测 CSV 文件变动 (FR-3.12.1 / task 12.3, 纯函数可测)

    返回 (changed, description); changed=True 表示有 变动/新增/删除。
    """
    for fpath, mtime in current_mtimes.items():
        if fpath in prev_mtimes and prev_mtimes[fpath] != mtime:
            return True, f"文件变动: {os.path.basename(fpath)}"
    for fpath in current_mtimes:
        if fpath not in prev_mtimes:
            return True, f"新文件: {os.path.basename(fpath)}"
    for fpath in prev_mtimes:
        if fpath not in current_mtimes:
            return True, f"文件删除: {os.path.basename(fpath)}"
    return False, "无变动"
