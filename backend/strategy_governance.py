#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
策略纳管中心 (v3.21 / P0-6/7/8)
- 纳管状态: data/strategy_governance.json (gitignore)
  { sid: { enabled, schedule(默认20:00), last_run, last_holdings } }
- run-once: 运行策略 + 生成持仓文件(qresult 完全一致矩阵)
  data/holdings/{YYYY-MM-DD}/{策略名}持仓.csv
- 定时策略运行: strategy_run_task(调度器)每日收盘后(默认20:00)
"""
import csv
import json
import logging
import os
from datetime import datetime

from paths import DATA_DIR

logger = logging.getLogger(__name__)

GOV_FILE = os.path.join(DATA_DIR, "strategy_governance.json")
HOLDINGS_ROOT = os.path.join(DATA_DIR, "holdings")
GOV_SCHEMA_VERSION = "7.28"  # PRD §6.1: 治理状态 schema 版本

# 内置策略(纳管对象, 默认启用但不可删除)
BUILTIN_SIDS = ["multi_factor", "sector_rotation", "capital_flow", "index_enhance",
                # v7.4 KHunter 移植形态策略(受控入库: 默认不进日历, FR-7.4-9)
                "golden_triangle", "oversold_rebound", "main_uptrend_dip_buy", "leader",
                # v7.12 补齐的 8 个形态策略(同样受控入库, 默认不进日历)
                "limit_up_pullback", "morning_star", "multi_golden_cross",
                "multi_party_cannon", "resistance_breakout", "immortal_guidance",
                "new_stock_drawdown", "strategy_2560"]
# 默认不进日历的策略(研究不污染日历, variant 同理默认 False)
CALENDAR_OPT_IN_SIDS = {"golden_triangle", "oversold_rebound",
                        "main_uptrend_dip_buy", "leader",
                        "limit_up_pullback", "morning_star", "multi_golden_cross",
                        "multi_party_cannon", "resistance_breakout",
                        "immortal_guidance", "new_stock_drawdown", "strategy_2560"}
DEFAULT_SCHEDULE = "20:00"


def _default_state() -> dict:
    """4 内置策略默认纳管状态"""
    return {
        sid: {"enabled": True, "schedule": DEFAULT_SCHEDULE,
              "universe": "all",  # V4.7: 默认全市场5530(批量取数已提速); default=策略自带池8只(开发占位)
              # V4.0 M3: 内置策略持仓默认进日历; v7.4 形态策略受控入库默认关(FR-7.4-9)
              "show_in_calendar": sid not in CALENDAR_OPT_IN_SIDS,
              "last_run": None, "last_holdings": None}
        for sid in BUILTIN_SIDS
    }


def get_state() -> dict:
    """读取纳管状态(缺失项补默认)"""
    state = _default_state()
    try:
        if os.path.exists(GOV_FILE):
            with open(GOV_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f) or {}
            for sid in state:
                if sid in saved:
                    state[sid].update(saved[sid] or {})
            # v7.28 (FR-7.28-C1): 读取时纠正历史脏值 —— 注册表声明 universe=all 的策略
            # 不应停留在 default(8 只开发占位池), 否则生产池被截断为个位数。
            import calendar_registry as _calreg
            for sid, s in state.items():
                if s.get("universe") != "default":
                    continue
                try:
                    item = _calreg.get_strategy(sid) or {}
                    if (item.get("pool") or {}).get("universe") == "all":
                        s["universe"] = "all"
                        logger.warning("策略 %s 的 universe=default 已按注册表纠正为 all", sid)
                except Exception as e:
                    logger.debug("策略 %s universe 纠正跳过: %s", sid, e)
    except Exception as e:
        logger.warning("读取纳管状态失败: %s", e)
    return state


def save_state(state: dict) -> dict:
    """持久化纳管状态

    V4.7.1 (修复): 部分更新时缺失 sid 合并现有 json 状态, 避免 universe 等字段被重置回 default。
    此前 PUT /strategies/governance 只传 1 个 sid 时, 其余 3 个 sid 用空字典 → universe 归 default。
    """
    os.makedirs(DATA_DIR, exist_ok=True)
    # 读取现有状态, 供部分更新补缺
    existing = {}
    try:
        if os.path.exists(GOV_FILE):
            with open(GOV_FILE, "r", encoding="utf-8") as f:
                existing = json.load(f) or {}
    except Exception:
        logger.warning("读取纳管状态失败(保存时), 以空态继续")
    # 仅保留内置策略 + 合法字段, 防止注入
    clean = {"_meta": {"schema_version": GOV_SCHEMA_VERSION}}
    for sid in BUILTIN_SIDS:
        s = (state or {}).get(sid) or existing.get(sid) or {}
        clean[sid] = {
            "enabled": bool(s.get("enabled", True)),
            "schedule": str(s.get("schedule") or DEFAULT_SCHEDULE)[:5],
            "universe": "all" if s.get("universe") == "all" else "default",
            "show_in_calendar": bool(s.get("show_in_calendar", sid not in CALENDAR_OPT_IN_SIDS)),
            "last_run": s.get("last_run"),
            "last_holdings": s.get("last_holdings"),
        }
    # V5.0 T-5.0.5: 原子写 (tmp+replace)
    from reliability.atomic import atomic_write_json
    atomic_write_json(GOV_FILE, clean)
    return clean


def _is_variant(sid: str) -> bool:
    """是否 variant 策略(基于内置母本复制, 存 strategy_defs)"""
    from strategy_db import get_def
    if sid in BUILTIN_SIDS:
        return False
    d = get_def(sid)
    return bool(d and d.get("type") in BUILTIN_SIDS)


def _generate_holdings(sid: str, portal=None, universe_mode: str = None, as_of: str = None):
    """运行策略生成持仓矩阵 (复用 registry + generate_signals)

    variant 策略: 读取已存参数覆盖(strategy_defs.params)后调母本信号层。
    universe_mode: None=读纳管状态 | 'default'=策略自带池 | 'all'=全市场5530
    as_of: v7.30 FR-1 — 数据面板截止信号日, 禁止内部取 now() 导致口径漂移。
    """
    from strategy_sdk.base import StrategyContext
    from strategy_sdk.registry import registry
    from strategy_db import get_def
    st = registry.get(sid if sid in BUILTIN_SIDS else (get_def(sid) or {}).get("type") or sid)
    if sid in BUILTIN_SIDS:
        params = st.validate_params({})
    else:
        d = get_def(sid) or {}
        params = st.validate_params(d.get("params") or {})
    if portal is None:
        from strategy_sdk.data_portal import RealDataPortal
        portal = RealDataPortal()
    if universe_mode is None:
        universe_mode = (get_state().get(sid) or {}).get("universe") or "default"
    universe = list(getattr(st, "universe", []) or [])
    # v7.28 (FR-7.28-C1): top_n 超过自带研究池时自动切换全市场, 防止生产池被截断为个位数
    try:
        _top_n = int((params or {}).get("top_n") or 0)
    except (TypeError, ValueError):
        _top_n = 0
    if universe_mode != "all" and _top_n and len(universe) < _top_n:
        logger.warning("%s 自带股票池 %d < top_n %d, 自动切换全市场 universe",
                       sid, len(universe), _top_n)
        universe_mode = "all"
    max_workers = 1
    if universe_mode == "all" or not universe:
        try:
            from stock_info import stock_manager
            universe = sorted(stock_manager.stock_map.keys())
        except Exception:
            universe = []
        max_workers = int(os.environ.get("STRATEGY_FETCH_WORKERS", "8"))
    if not universe:
        raise ValueError("策略无可用股票池")
    st.universe = universe
    as_of = (as_of or datetime.now().strftime("%Y-%m-%d"))[:10]
    ctx = StrategyContext(portal=portal, params=params, as_of=as_of,
                          max_workers=max_workers)
    return st.generate_signals(ctx), universe


def _holdings_matrix_rows(holdings, universe) -> list:
    """持仓矩阵 → qresult 风格行 (表头 + 日期行)"""
    # holdings: DataFrame(date index, symbol columns) 值=权重
    idx_dates = list(holdings.index) if hasattr(holdings, "index") else []
    cols = list(holdings.columns) if hasattr(holdings, "columns") else []
    if not idx_dates:
        return [], cols
    rows = [[""] + cols]
    for dt in idx_dates:
        row = [str(dt)]
        for c in cols:
            v = holdings.at[dt, c] if c in holdings.columns else None
            try:
                val = float(v)
                row.append("1" if val > 0 else "")
            except Exception:
                row.append("")
        rows.append(row)
    return rows, cols


def _write_holdings_matrix(holdings, sid, out_dir: str, universe=None) -> str:
    """写持仓文件 (qresult 完全一致矩阵: 行=日期, 列=股票代码, 值=1持有)

    V4.7.1 (并发安全): 原子写入 — 先写同目录临时文件, 再 os.replace 原子重命名。
    避免 data_parser/file_watch 在生成期间读到半截 CSV (截断行/脏数据)。
    """
    os.makedirs(out_dir, exist_ok=True)
    name = _display_name(sid)
    path = os.path.join(out_dir, name + "持仓.csv")
    tmp_path = path + ".tmp"
    rows, cols = _holdings_matrix_rows(holdings, universe or [])
    if not rows:
        raise ValueError("持仓矩阵为空")
    # 先写临时文件 (同目录 → 同文件系统, os.replace 原子)
    with open(tmp_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        for r in rows:
            w.writerow(r)
    os.replace(tmp_path, path)  # 原子替换: 读者要么看到旧完整文件, 要么看到新完整文件
    return path


def _display_name(sid: str) -> str:
    """策略 sid → 展示名 (与 qresult 命名一致); v7.28 由注册表派生, variant 用其存名称"""
    try:
        import calendar_registry as calreg
        item = calreg.get_strategy(sid) or {}
        if item.get("name"):
            return str(item["name"])
    except Exception:
        logger.debug("注册表展示名读取失败, 回退 sid: %s", sid)
    if _is_variant(sid):
        from strategy_db import get_def
        d = get_def(sid) or {}
        if d.get("name"):
            return str(d["name"])
    return sid


def effective_date_for(signal_date: str) -> str:
    """v7.24 FR-5: 信号日 → 持仓生效日（下一交易日），解析失败原样返回。"""
    try:
        import stock_calendar as _sc
        return _sc.next_trade_date_str(signal_date)
    except Exception:  # noqa: BLE001
        return signal_date


def _norm_date(value) -> str:
    """日期归一化: 20260824 / 2026/08/24 / Timestamp → YYYY-MM-DD。"""
    s = str(value).strip()[:10].replace('/', '-')
    if len(s) == 8 and s.isdigit():
        return "%s-%s-%s" % (s[:4], s[4:6], s[6:8])
    return s


def _engine_version() -> str:
    try:
        from backend_info import APP_VERSION as _v
        return str(_v)
    except Exception:  # noqa: BLE001
        return "7.30.0"


def _write_single_row(holdings, sid: str, out_dir: str, target: str,
                      signal: str, universe=None):
    """v7.30 FR-1: 只写目标日一行（矩阵末行重标为目标日）。

    返回 (path, count, empty)。空矩阵/全 0 行时写 0 行文件并返回 empty=True。
    """
    rows, cols = _holdings_matrix_rows(holdings, universe or [])
    data_rows = rows[1:] if rows else []
    has_holding = any(any(str(v).strip() for v in r[1:]) for r in data_rows)
    name = _display_name(sid)
    path = os.path.join(out_dir, name + "持仓.csv")
    tmp_path = path + ".tmp"
    if not data_rows or not has_holding:
        os.makedirs(out_dir, exist_ok=True)
        with open(tmp_path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow([""] + list(cols))
        os.replace(tmp_path, path)  # 原子替换: 读者要么看到旧完整文件, 要么看到新完整文件
        return path, 0, True
    last = data_rows[-1]
    last_dt = _norm_date(last[0])
    if last_dt < signal:
        raise RuntimeError("数据仅到 %s, 未覆盖信号日 %s, 拒绝以陈旧数据冒充目标日 %s"
                           % (last_dt, signal, target))
    row = [target] + list(last[1:])
    os.makedirs(out_dir, exist_ok=True)
    with open(tmp_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([""] + list(cols))
        w.writerow(row)
    os.replace(tmp_path, path)  # 原子替换: 读者要么看到旧完整文件, 要么看到新完整文件
    return path, sum(1 for v in row[1:] if str(v).strip()), False


def _update_manifest(out_dir: str, sid: str, info: dict, target: str,
                     signal: str, mode: str) -> str:
    """v7.30 FR-1: 每策略旁车清单 data/holdings/{D}/_manifest.json（原子合并写）。"""
    path = os.path.join(out_dir, "_manifest.json")
    data = {}
    try:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f) or {}
    except Exception:  # noqa: BLE001
        data = {}
    strategies = data.get("strategies") or {}
    strategies[sid] = info
    data.update({
        "target_date": target,
        "signal_date": signal,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "mode": mode,
        "engine_version": _engine_version(),
        "strategies": strategies,
    })
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
    return path


def run_once_for_target(sid: str, signal_date: str, target_date: str, backfill: bool = False) -> dict:
    """v7.27 (FR-4) / v7.30 (FR-1): 显式指定信号日 / 生效日运行策略。

    signal_date: 策略计算使用的收盘数据日期 (T)
    target_date: 持仓实际生效/展示日期 (通常 = next_trade_day(T); 补齐时 = 今日)
    backfill:    是否为"开盘前补齐"(留痕, 供前端/调度可见)

    v7.30: 只落目标日一行（矩阵末行重标），并写 _manifest.json；空结果合法。
    """
    from strategy_sdk.registry import StrategyNotFoundError
    if sid not in BUILTIN_SIDS and not _is_variant(sid):
        raise StrategyNotFoundError(sid)
    signal = _norm_date(signal_date or datetime.now().strftime("%Y-%m-%d"))
    target = _norm_date(target_date or effective_date_for(signal))
    try:
        holdings, universe = _generate_holdings(sid, as_of=signal)
    except Exception as e:
        raise RuntimeError("策略运行失败: %s" % e)
    out_dir = os.path.join(HOLDINGS_ROOT, target)
    path, count, empty = _write_single_row(holdings, sid, out_dir, target, signal, universe)
    _update_manifest(out_dir, sid, {
        "file": os.path.basename(path), "rows": 0 if empty else 1,
        "count": count, "empty": bool(empty),
    }, target, signal, "backfill" if backfill else "nightly")
    # v7.27 (FR-4): 补齐留痕 — 仅在真正写出目标日行后写 .backfilled
    _marker = os.path.join(out_dir, ".backfilled")
    try:
        if backfill and not empty:
            with open(_marker, "w", encoding="utf-8") as f:
                f.write(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        elif not backfill and os.path.isfile(_marker):
            os.remove(_marker)
    except Exception as _e:  # noqa: BLE001 — 标记失败不影响持仓产物
        logger.warning("补齐标记写入/清理失败(%s): %s", target, _e)
    if sid in BUILTIN_SIDS:
        state = get_state()
        state[sid]["last_run"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        state[sid]["last_holdings"] = path
        save_state(state)
    else:
        from strategy_db import get_def, upsert_def
        d = get_def(sid) or {}
        upsert_def(sid, {
            "name": d.get("name") or _display_name(sid),
            "version": d.get("version") or "0.1.0",
            "type": d.get("type") or sid,
            "params": d.get("params") or {},
            "enabled": True,
        })
    return {"sid": sid, "date": target, "signal_date": signal,
            "holdings_file": path, "symbols": count, "empty": bool(empty),
            "backfilled": bool(backfill)}


def run_once(sid: str, as_of: str = None) -> dict:
    """run-once: 运行策略 + 生成持仓文件 + 更新纳管状态

    v7.27 (FR-4): 委托 run_once_for_target — 信号日 = as_of/今日，生效日 = 下一交易日。
    variant(基于内置复制)同样支持: 走 strategy_defs 参数 + 母本信号层。
    """
    from strategy_sdk.registry import StrategyNotFoundError
    if sid not in BUILTIN_SIDS and not _is_variant(sid):
        raise StrategyNotFoundError(sid)
    date = (as_of or datetime.now().strftime("%Y-%m-%d"))[:10]
    # v7.24 FR-5: 收盘 T 日计算，产物落盘生效日 T+1（下一交易日）
    return run_once_for_target(sid, date, effective_date_for(date), backfill=False)


def list_holdings(sid: str) -> list:
    """列出该策略最近生成的持仓文件

    v3.21 (遗留3): 无本地持仓记录时回退随发布入库的 reference_holdings 预览样例
    (docs/reference_holdings/, 0 token, 供无 key 部署预览)。
    匹配用 _display_name(sid) (文件名=中文策略名, sid=英文)。
    """
    name = _display_name(sid)
    files = []
    if os.path.isdir(HOLDINGS_ROOT):
        for d in sorted(os.listdir(HOLDINGS_ROOT), reverse=True):
            dd = os.path.join(HOLDINGS_ROOT, d)
            if not os.path.isdir(dd):
                continue
            for fn in os.listdir(dd):
                if name in fn and fn.endswith(".csv"):
                    files.append({"date": d, "file": os.path.join(dd, fn)})
    if files:
        return files[:20]
    # 回退: 随发布入库的参考样例 (基准文件随仓库同步到部署目录)
    ref_root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "docs", "reference_holdings")
    if os.path.isdir(ref_root):
        for fn in os.listdir(ref_root):
            if name in fn and fn.endswith("-预览.csv"):
                files.append({"date": "参考样例", "file": os.path.join(ref_root, fn)})
    return files[:20]
