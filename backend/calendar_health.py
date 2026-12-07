#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.28 (PRD FR-7.28-B8): 日历数据健康检查 — 缺口/来源异常统一进通知铃铛。

设计:
- 计算口径与 /api/view 一致(复用 DataParser.get_data_gaps / get_provenance_map);
- 结果按签名去重落盘 data/calendar_health.json, 签名变化才写铃铛, 避免每次启动刷屏;
- 任何异常 best-effort, 不阻断调度任务。
"""
import json
import logging
import os
from typing import Dict, List

logger = logging.getLogger(__name__)

STATE_FILENAME = "calendar_health.json"


def _state_path() -> str:
    import paths
    return os.path.join(paths.DATA_DIR, STATE_FILENAME)


def _read_state() -> Dict:
    try:
        with open(_state_path(), 'r', encoding='utf-8') as f:
            return json.load(f) or {}
    except (OSError, ValueError):
        return {}


def _write_state(state: Dict) -> None:
    try:
        path = _state_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except OSError as e:
        logger.warning("日历健康状态写入失败: %s", e)


def _signature(gaps: List[Dict], st_fallbacks: List[str],
               missing: List[str]) -> str:
    gap_sig = "|".join("%s~%s" % (g.get('from'), g.get('to')) for g in gaps or [])
    return gap_sig + "::" + ",".join(sorted(st_fallbacks or [])) + \
        "::" + ",".join(sorted(missing or []))


def collect_calendar_health(parser=None) -> Dict:
    """计算缺口/来源异常(只读, 不通知)。"""
    if parser is None:
        from data_parser import parser as _p
        parser = _p
    gaps: List[Dict] = []
    st_fallbacks: List[str] = []
    missing: List[str] = []
    latest = None
    degraded = False
    try:
        if hasattr(parser, 'get_gap_state'):
            state = parser.get_gap_state() or {}
            gaps = state.get('gaps') or []
            degraded = bool(state.get('degraded'))
        else:
            gaps = parser.get_data_gaps() or []
        dates = parser.get_available_dates() or []
        latest = dates[-1] if dates else None
        if latest:
            prov = parser.get_provenance_map(latest) or {}
            for sid, info in prov.items():
                info = info or {}
                if info.get('missing'):
                    missing.append(sid)
                if info.get('st_fallback'):
                    st_fallbacks.append(sid)
    except Exception as e:  # noqa: BLE001 — 健康检查不得影响主流程
        logger.warning("日历健康检查失败: %s", e)
    return {
        "latest_date": latest,
        "data_gaps": gaps,
        "gap_count": len(gaps),
        "calendar_degraded": degraded,
        "st_fallbacks": st_fallbacks,
        "missing": missing,
        "signature": _signature(gaps, st_fallbacks, missing),
    }


def report_calendar_health(parser=None, notify: bool = True) -> Dict:
    """检查并(签名变化时)写入通知铃铛; 返回本次健康摘要。"""
    health = collect_calendar_health(parser)
    if not health["gap_count"] and not health["st_fallbacks"] and not health["missing"]:
        return health
    state = _read_state()
    if state.get("signature") == health["signature"]:
        health["notified"] = False
        return health
    if notify:
        try:
            from events import log_system_notice
            parts = []
            if health["gap_count"]:
                parts.append("数据缺口 %d 段: %s" % (
                    health["gap_count"],
                    ", ".join("%s~%s" % (g.get('from'), g.get('to'))
                              for g in health["data_gaps"][:3])))
            if health["st_fallbacks"]:
                parts.append("未剔除ST(回退): " + ",".join(health["st_fallbacks"]))
            if health["missing"]:
                parts.append("当日缺失策略: " + ",".join(health["missing"]))
            log_system_notice("日历数据健康提示", "; ".join(parts), ok=False)
        except Exception as e:  # noqa: BLE001
            logger.warning("日历健康通知写入失败(忽略): %s", e)
    _write_state({"signature": health["signature"],
                  "latest_date": health["latest_date"]})
    health["notified"] = bool(notify)
    return health
