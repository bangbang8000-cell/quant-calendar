#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统监控面板 API (v3.4.0-T4 / FR-3.4.3)
- GET /api/system/monitor   CPU/内存/磁盘/进程信息
- GET /api/system/metrics   请求量/延迟/错误率统计 (基于请求日志)
"""
import logging
import os
import time
from collections import deque
from datetime import datetime

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException

from auth import get_admin_user, get_current_active_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/system", tags=["系统监控"])

# 内存中的请求指标环形缓冲 (最近 N 个请求)
_request_times = deque(maxlen=1000)
_request_statuses = deque(maxlen=1000)


def record_request(status_code: int, elapsed_ms: float):
    """由请求日志中间件调用"""
    _request_times.append(elapsed_ms)
    _request_statuses.append(status_code)


def get_metrics() -> dict:
    """最近请求的延迟/错误率统计 + 数据源健康指标"""
    if not _request_times:
        result = {"requests": 0, "avg_ms": 0, "p95_ms": 0, "error_rate": 0}
    else:
        times = sorted(_request_times)
        n = len(times)
        p95 = times[int(n * 0.95) - 1] if n > 1 else times[0]
        errors = sum(1 for s in _request_statuses if s >= 500)
        result = {
            "requests": n,
            "avg_ms": round(sum(times) / n, 1),
            "p95_ms": round(p95, 2),
            "error_rate": round(errors / n * 100, 2),
        }
    # v3.10 (FR-3.10.3): 数据源健康指标（成功率/延迟/degraded 标记）
    try:
        from data_sources import get_health_metrics
        result["data_sources"] = get_health_metrics()
    except Exception:
        result["data_sources"] = []
    # 6.3.3 (T-6.3.3.2): AI 用量统计 — 调用次数/耗时/失败率 + 比例偏高提示
    try:
        from metrics import ai_usage
        usage = ai_usage()
        result["ai_usage"] = usage
        # 比例偏高 (有量级且失败率 > 20%) → 面板提示
        result["ai_alert"] = (
            usage["calls"] >= 10 and usage["failure_rate"] > 20.0
        )
    except Exception:
        result["ai_usage"] = {"calls": 0, "failures": 0, "failure_rate": 0.0,
                              "avg_ms": 0.0, "p95_ms": 0.0}
        result["ai_alert"] = False
    return result


def _get_cpu_mem() -> dict:
    """CPU/内存 (读取 /proc, 无 psutil 依赖)"""
    result = {"cpu_percent": None, "mem_percent": None, "mem_used_mb": None, "mem_total_mb": None}
    try:
        # 内存
        with open('/proc/meminfo') as f:
            mem = {}
            for line in f:
                k, v = line.split(':')[0], int(line.split(':')[1].strip().split()[0])
                mem[k] = v
        total_kb = mem.get('MemTotal', 0)
        avail_kb = mem.get('MemAvailable', mem.get('MemFree', 0))
        used_kb = total_kb - avail_kb
        result["mem_total_mb"] = round(total_kb / 1024)
        result["mem_used_mb"] = round(used_kb / 1024)
        result["mem_percent"] = round(used_kb / total_kb * 100, 2) if total_kb else None
        # CPU (两次采样)
        def _cpu_times():
            with open('/proc/stat') as f:
                parts = f.readline().split()[1:]
            total = sum(int(x) for x in parts)
            idle = int(parts[3])
            return total, idle
        t1, i1 = _cpu_times()
        time.sleep(0.2)
        t2, i2 = _cpu_times()
        dt = t2 - t1
        di = i2 - i1
        result["cpu_percent"] = round((1 - di / dt) * 100, 1) if dt > 0 else 0
    except Exception:
        logger.warning("[warn] 操作异常 (v3.4.0-T8)")
        pass
    return result


def _get_disk() -> dict:
    """磁盘使用 (data 目录所在分区)"""
    result = {"used_gb": None, "total_gb": None, "free_gb": None, "percent": None}
    try:
        from paths import DATA_DIR
        st = os.statvfs(DATA_DIR)
        total = st.f_blocks * st.f_frsize
        free = st.f_bavail * st.f_frsize
        used = total - free
        result["total_gb"] = round(total / (1024 ** 3), 1)
        result["used_gb"] = round(used / (1024 ** 3), 1)
        result["free_gb"] = round(free / (1024 ** 3), 1)
        result["percent"] = round(used / total * 100, 2) if total else None
    except Exception:
        logger.warning("[warn] 操作异常 (v3.4.0-T8)")
        pass
    return result


@router.get("/monitor")
async def system_monitor(user: dict = Depends(get_current_active_user)):
    """系统资源监控 (admin)"""
    if user.get("role") != "admin":
        return {"success": False, "message": "仅管理员可查看系统监控"}
    # V4.0 bugfix: _get_cpu_mem 只调一次(内含 0.2s CPU 采样, 原调 4 次阻塞事件循环) + 线程化
    import asyncio
    cm = await asyncio.to_thread(_get_cpu_mem)
    disk = await asyncio.to_thread(_get_disk)
    result = {
        "success": True,
        "time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "uptime": None,
        "mem_percent": cm["mem_percent"],
        "mem_used_mb": cm["mem_used_mb"],
        "mem_total_mb": cm["mem_total_mb"],
        "cpu_percent": cm["cpu_percent"],
        **disk,
        "metrics": get_metrics(),
    }
    # V4.0 bugfix: uptime 用 /proc/uptime(系统运行秒数), 原 parts[21]=starttime 无意义
    try:
        with open('/proc/uptime') as f:
            secs = float(f.read().split()[0])
        result["uptime"] = round(secs / 3600, 2)  # 小时
    except Exception:
        logger.warning("[warn] 操作异常 (v3.4.0-T8)")
        pass
    return result


@router.get("/metrics")
async def system_metrics(user: dict = Depends(get_current_active_user)):
    """请求指标统计"""
    return {"success": True, **get_metrics()}


@router.get("/health-detail")
async def system_health_detail(user: dict = Depends(get_current_active_user)):
    """FR-3.17.12: 健康面板详情 — 调度任务状态 / 数据源延迟 / 备份最近成功 / 磁盘剩余

    数据不可达时优雅降级 (对应字段置空), 不抛 500。
    """
    result = {"success": True}
    # 调度器任务状态
    try:
        from scheduler import scheduler
        result["scheduler_tasks"] = scheduler.get_task_status()
    except Exception:
        logger.warning("调度任务状态读取失败 (降级)", exc_info=True)
        result["scheduler_tasks"] = {}
    # 数据源健康 (成功率/延迟/连续失败 degraded)
    try:
        from data_sources import get_health_metrics
        result["data_sources"] = get_health_metrics()
    except Exception:
        logger.warning("数据源健康读取失败 (降级)", exc_info=True)
        result["data_sources"] = []
    # 备份最近成功时间
    try:
        from db import list_backups
        backups = list_backups()
        result["backup_last_success"] = backups[0]["time"] if backups else None
        result["backup_count"] = len(backups)
    except Exception:
        logger.warning("备份状态读取失败 (降级)", exc_info=True)
        result["backup_last_success"] = None
        result["backup_count"] = 0
    # 6.3.2 (T-6.3.2.2): 最近一次备份校验结果 (调度器备份后自动校验写入)
    try:
        from scheduler import scheduler
        result["backup_verify"] = scheduler._backup_verify
    except Exception:
        logger.warning("备份校验状态读取失败 (降级)", exc_info=True)
        result["backup_verify"] = None
    # v7.27 (FR-3/FR-7): 交易日历来源 / 覆盖年份 / 是否降级
    try:
        import trading_calendar
        result["trading_calendar"] = trading_calendar.status()
    except Exception:
        logger.warning("交易日历状态读取失败 (降级)", exc_info=True)
        result["trading_calendar"] = {"degraded": True, "loaded_years": [], "disk_years": []}
    # 磁盘剩余空间
    result["disk"] = _get_disk()
    return result


@router.get("/alerts")
async def system_alerts(user: dict = Depends(get_current_active_user)):
    """v3.12 (FR-3.12.3): 拉取失败告警队列 (供 v3.13 通知通道消费)"""
    try:
        from data_sources import get_alerts
        return {"success": True, "alerts": get_alerts()}
    except Exception as e:
        return {"success": False, "error": str(e), "alerts": []}


@router.post("/review/trigger")
async def trigger_market_review(user: dict = Depends(get_current_active_user)):
    """FR-3.18.1: 手动触发当日 AI 市场复盘 (补齐历史/验收; 返回产出判定)

    产出判定: 数据卡关键字段全不可达 → degraded=True (记失败 + 飞书告警)
    """
    from scheduler import scheduler
    today = datetime.now().strftime('%Y-%m-%d')
    outcome = scheduler.run_daily_review(today)
    produced = scheduler._handle_review_outcome(today, outcome, stage="手动触发")
    return {
        "success": True,
        "date": today,
        "degraded": bool(outcome.get("degraded")),
        "produced": produced,
        "reason": outcome.get("reason", ""),
        "report": outcome.get("report"),
    }


@router.post("/reveal-secret")
async def reveal_secret(req: Dict[str, Any], _: Dict = Depends(get_admin_user)):
    """V4.0 需求2: 查看密钥完整值 (需验证密码, settings.KEY_VIEW_PASSWORD 默认 admin123)

    target: "sxsc_tushare" | "tushare" | "ai:<vendor_key>"
    默认 GET 接口只返回掩码; 本端点验密后返回完整值 (仅本次响应, 不落库/不落日志)。
    """
    from secret_utils import verify_key_view_password
    password = str(req.get("password", ""))
    target = str(req.get("target", ""))
    if not verify_key_view_password(password):
        logger.warning("密钥查看密码校验失败: target=%s", target)
        return {"success": False, "message": "查看密码错误"}
    # 数据源 token (含 config.py 回填, 与 GET /datasource/config 一致)
    if target in ("sxsc_tushare", "tushare"):
        from config import settings
        from data_sources import data_source_manager
        cfg = data_source_manager.get_config()
        token = cfg.get("sources", {}).get(target, {}).get("token", "") or ""
        if not token:
            token = getattr(settings, "SXSC_TUSHARE_TOKEN" if target == "sxsc_tushare" else "TUSHARE_TOKEN", "") or ""
        return {"success": True, "secret": token}
    # v6.7.0 (B1.3): 同花顺 Fuyao Key（只存在于环境变量）
    if target == "fuyao":
        from data_sources._fuyao import resolve_api_key
        return {"success": True, "secret": resolve_api_key()}
    # AI 厂商级 api_key
    if target.startswith("ai:"):
        vendor_key = target[3:]
        from ai_evaluator import ai_evaluator
        for v in ai_evaluator.get_vendors():
            if v.vendor_key == vendor_key:
                return {"success": True, "secret": v.api_key}
        return {"success": False, "message": "未找到该厂商"}
    return {"success": False, "message": "未知的目标类型"}


# ─── V4.9 (P1): 调度执行历史与聚合统计 ───

@router.get("/execution-history")
async def execution_history(
    days: int = 7,
    task: str = '',
    status: str = '',
    limit: int = 200,
    user: dict = Depends(get_current_active_user),
):
    """V4.9 (P1): 调度任务执行历史 — 支持按天数/任务名/状态筛选"""
    from scheduler import scheduler
    history = scheduler.get_execution_history(days=days, task=task, status=status, limit=limit)
    return {"success": True, "data": history, "count": len(history)}


@router.get("/execution-summary")
async def execution_summary(
    days: int = 30,
    user: dict = Depends(get_current_active_user),
):
    """V4.9 (P1): 调度任务聚合统计 — 各任务执行次数/成功率/每日趋势"""
    from scheduler import scheduler
    summary = scheduler.get_execution_summary(days=days)
    return {"success": True, "data": summary}
# ─── V5.0.9 (T-5.0.97): 速率限制配置端点 (契约修复: 前端 system.js 调用) ───────

@router.get("/rate-limit")
async def get_rate_limit_config_endpoint(_: dict = Depends(get_current_active_user)):
    """读取当前速率限制配置 (运行中限流器 + 持久化配置)"""
    import api.v1.user_config as uc
    import rate_limit
    cfg = uc.get_rate_limit_config()
    cfg["active_limit"] = rate_limit.simple_limiter.limit_per_minute
    return {"success": True, "data": cfg}


@router.post("/rate-limit")
async def save_rate_limit_config_endpoint(req: dict, _: dict = Depends(get_admin_user)):
    """保存速率限制配置 (仅 admin): 持久化 + 更新运行中限流器"""
    import api.v1.user_config as uc
    import rate_limit
    raw = req.get("api_limit", req.get("rate_limit", {}).get("api_limit") if isinstance(req.get("rate_limit"), dict) else None)
    try:
        api_limit = int(raw)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="api_limit 必须是正整数")
    if api_limit <= 0:
        raise HTTPException(status_code=400, detail="api_limit 必须是正整数")
    ok = uc.save_rate_limit_config(api_limit)
    if not ok:
        raise HTTPException(status_code=500, detail="保存限流配置失败")
    rate_limit.simple_limiter.limit_per_minute = api_limit
    return {"success": True, "data": uc.get_rate_limit_config()}


@router.get("/precompute/status")
async def precompute_status():
    """v7.25 FR-8: 收盘后分批预计算状态（完成项 / 数据版本 / 预计算时间）"""
    import precompute
    return {"success": True, **precompute.status()}
