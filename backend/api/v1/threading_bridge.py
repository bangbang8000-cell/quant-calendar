#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FR-759-A01: 同步重路由事件循环卸载桥接层

保留路由函数可 await 的既有测试契约（asyncio.run(route(...))），
同时将同步重逻辑放到受控共享线程池执行，避免阻塞 uvicorn 事件循环。

2026-12-31 修正：原实现使用 asyncio.to_thread（默认池仅 min(32, cpu+4)，本机 12），
当短线概览页并发扇出 17 个端点且内部还有嵌套 ThreadPoolExecutor 时，
工作线程排队引发 19–28s 级齐慢。改为受控 32 线程共享池统一调度。
"""
import asyncio
import functools
from concurrent.futures import ThreadPoolExecutor

_SHARED_POOL = ThreadPoolExecutor(max_workers=32, thread_name_prefix='qc-route')


async def run_sync(fn, *args, **kwargs):
    """在共享工作线程执行同步函数，对外仍可 await。"""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        _SHARED_POOL, functools.partial(fn, *args, **kwargs))


def run_in_thread(fn):
    """把同步路由函数体放到工作线程执行，对外仍是可 await 的 async 路由。"""
    @functools.wraps(fn)
    async def _async(*args, **kwargs):
        return await run_sync(fn, *args, **kwargs)
    return _async
