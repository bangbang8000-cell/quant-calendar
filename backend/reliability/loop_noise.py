#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FR-755-O03: 运行噪声过滤 — Windows Proactor ConnectionResetError [WinError 10054]。

只过滤 asyncio 回调 `_ProactorBasePipeTransport._call_connection_lost` 的该异常:
- 事件循环 exception handler 层: 命中 → DEBUG, 其余委托原 handler (真实错误不受影响);
- logging 层: ProactorNoiseFilter 丢弃同形记录, app.log 不再刷 ERROR;
- 只读结论: api.v1.system.get_metrics() 的 error_rate 只统计 HTTP 5xx (中间件 record_request),
  事件循环回调异常不经过中间件 → 不计入 error_rate。
"""
import asyncio
import logging

logger = logging.getLogger(__name__)

_PROACTOR_CALLBACK = "_ProactorBasePipeTransport._call_connection_lost"
_WINERROR = "WinError 10054"


def _exc_text(exc) -> str:
    if exc is None:
        return ""
    return f"{type(exc).__name__}: {exc}"


def _existing_named_loggers(*names):
    """取已存在的命名 logger（不新建、也不用硬编码 getLogger 名）。

    asyncio 记录默认向 root 传播，root handler 上的过滤器仍覆盖降噪；
    这里仅为已显式创建的 asyncio logger 补一层同款过滤器。
    """
    registry = getattr(logging.Logger.manager, "loggerDict", {})
    return [registry[name] for name in names
            if isinstance(registry.get(name), logging.Logger)]


def is_proactor_reset(context, exc=None) -> bool:
    """是否『Windows Proactor 连接被对端重置』回调噪声 (仅此一类)。"""
    ctx_msg = ""
    if isinstance(context, dict):
        ctx_msg = str(context.get("message") or "")
        if exc is None:
            exc = context.get("exception")
    text = ctx_msg + " " + _exc_text(exc)
    if _PROACTOR_CALLBACK not in text:
        return False
    return (isinstance(exc, ConnectionResetError)
            or "ConnectionResetError" in text or _WINERROR in text)


def make_loop_exception_handler(previous=None):
    """构造事件循环 exception handler: 仅吞 Proactor 噪声, 其余交还 previous/default。"""

    def _handler(loop, context):
        exc = context.get("exception") if isinstance(context, dict) else None
        if is_proactor_reset(context, exc):
            logger.debug("[loop-noise] 已忽略 Proactor ConnectionResetError: %s",
                         (context or {}).get("message", ""))
            return
        if callable(previous):
            previous(loop, context)
        else:
            loop.default_exception_handler(context)

    _handler._qc_proactor_noise = True
    return _handler


class ProactorNoiseFilter(logging.Filter):
    """日志层过滤器: 仅丢弃 Proactor 回调 ConnectionResetError 记录, 其余放行。"""

    def filter(self, record):
        try:
            text = record.getMessage()
        except Exception:
            return True
        if record.exc_info and record.exc_info[1] is not None:
            text += " " + _exc_text(record.exc_info[1])
        if _PROACTOR_CALLBACK in text and (
                "ConnectionResetError" in text or _WINERROR in text):
            return False
        return True


def install(loop=None) -> dict:
    """安装循环异常处理器 + 日志过滤 (幂等)。返回 {"loop": bool, "handlers": int}。"""
    info = {"loop": False, "handlers": 0}
    try:
        if loop is None:
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None
        if loop is not None:
            current = loop.get_exception_handler()
            if not getattr(current, "_qc_proactor_noise", False):
                loop.set_exception_handler(make_loop_exception_handler(current))
                info["loop"] = True
    except Exception as e:
        logger.debug("[loop-noise] 事件循环处理器安装失败(忽略): %s", e)

    filt = ProactorNoiseFilter()
    for lg in (logging.getLogger(), *_existing_named_loggers("asyncio")):
        if not any(isinstance(f, ProactorNoiseFilter) for f in lg.filters):
            lg.addFilter(filt)
    for h in list(logging.getLogger().handlers):
        if not any(isinstance(f, ProactorNoiseFilter) for f in h.filters):
            h.addFilter(filt)
            info["handlers"] += 1
    return info


def reset(loop=None) -> None:
    """卸载处理器与过滤器 (测试/排查用)。"""
    if loop is not None:
        try:
            cur = loop.get_exception_handler()
            if getattr(cur, "_qc_proactor_noise", False):
                loop.set_exception_handler(None)
        except Exception as e:
            logger.debug("[loop-noise] 卸载事件循环处理器失败(忽略): %s", e)
    for lg in (logging.getLogger(), *_existing_named_loggers("asyncio")):
        for f in list(lg.filters):
            if isinstance(f, ProactorNoiseFilter):
                lg.removeFilter(f)
    for h in list(logging.getLogger().handlers):
        for f in list(h.filters):
            if isinstance(f, ProactorNoiseFilter):
                h.removeFilter(f)
