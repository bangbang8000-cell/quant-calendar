#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.27 (FR-4): 策略定时任务 Mixin — 从 _core 拆出以控制单文件体积 (≤700 行门禁)。

包含:
  strategy_run_task       夜间收盘后生成下一交易日持仓 (signal=T, target=next_trade_day(T))
  strategy_backfill_task  开盘前补齐 (默认 08:45, 缺失时 signal=prev_trade_day, 标记 backfilled)

非交易日一律直接跳过: 不执行 / 不校验 / 不记失败 / 不建目录。
"""
import asyncio
import logging
import os
from datetime import datetime, timedelta

import scheduler as _m
from timeutil import cst_today as _cst_today
from ._helpers import (count_holdings_rows, strategy_catchup_due, strategy_effective_date)

logger = logging.getLogger(__name__)


class SchedulerStrategyTasksMixin:
    """v7.27 (FR-4): 策略夜间运行 + 开盘前补齐"""

    async def strategy_run_task(self):
        """每日收盘后按 governance 纳管状态定时运行启用策略 → 持仓文件"""
        last_date = None
        while self.running:
            try:
                import strategy_governance as gov
                state = gov.get_state()
                # 用第一个启用策略的 schedule(全局默认), 单任务统一调度
                schedule_time = gov.DEFAULT_SCHEDULE
                for _sid, _s in state.items():
                    if _s.get("enabled"):
                        schedule_time = _s.get("schedule") or gov.DEFAULT_SCHEDULE
                        break
                now = datetime.now()
                catchup_due = strategy_catchup_due(schedule_time, now)
                th, tm = map(int, schedule_time.split(":"))
                target = now.replace(hour=th, minute=tm, second=0, microsecond=0)
                if target <= now:
                    target += timedelta(days=1)
                if not catchup_due:
                    await asyncio.sleep(max((target - now).total_seconds(), 10))
                if not self.running:
                    break
                today = _cst_today()
                if last_date == today:
                    await asyncio.sleep(60)
                    continue
                last_date = today
                # v7.27 (FR-4): 非交易日直接跳过 — 不执行/不校验/不记失败/不建目录
                if not _m.is_trading_day(today):
                    logger.info("非交易日(%s), 跳过策略定期运行", today)
                    await asyncio.sleep(60)
                    continue
                effective = strategy_effective_date(today)
                logger.info("⏰ 策略定期运行: %s", today)
                try:
                    # V4.7.1 (并发安全): 引擎取数/因子计算同步阻塞事件循环 → 移入后台线程
                    started = datetime.now()
                    self.execution_progress = {
                        "phase": "running", "current_sid": None, "stage": "generating",
                        "started_at": started.strftime("%Y-%m-%d %H:%M:%S"),
                        "updated_at": started.strftime("%H:%M:%S"),
                        "detail": f"策略持仓生成中 {today}",
                    }

                    def _progress_cb(sid, stage):
                        self.execution_progress.update({
                            "current_sid": sid, "stage": stage,
                            "updated_at": datetime.now().strftime("%H:%M:%S"),
                        })
                    run_ok, executed, errors = await asyncio.to_thread(_m.run_strategy_once, _progress_cb)
                    _ok, _detail = self._refresh_after_strategy_run(effective)
                    # v7.30 FR-4/FR-8: 生成后立即冻结目标日集合（历史日不改写）
                    set_status = None
                    try:
                        import calendar_sets as _cs
                        frozen = _cs.sync_day_sets(effective, prev_date=today, mode='nightly')
                        set_status = (frozen or {}).get('status')
                    except Exception as _ce:  # noqa: BLE001
                        logger.warning("冻结集合写入失败 %s: %s", effective, _ce)
                    holdings_count = count_holdings_rows(effective)
                    empty_ok = set_status == 'empty'
                    ok = run_ok and _ok and not errors and (holdings_count > 0 or empty_ok)
                    detail = f"策略持仓已生成 {effective}(信号日 {today}); {_detail}; 执行策略数={len(executed or [])}, 持仓行数={holdings_count}; 策略:{','.join(executed or []) or '无'}"[:200]
                    if holdings_count <= 0 and not empty_ok:
                        detail += "; 持仓0行按失败处理(未标fresh)"
                        logger.error("[FR-2] %s 策略运行产出持仓0行, 按失败处理", today)
                        self._alert_bell("策略夜间任务 0 行",
                                         "目标日 %s(信号日 %s) 持仓行数=0" % (effective, today))
                    if errors:
                        detail += "; 失败:" + ";".join(e["sid"] + ":" + e["error"] for e in errors)[:100]
                    self.execution_progress = {
                        "phase": "done" if ok else "failed", "current_sid": None, "stage": "reloaded",
                        "started_at": started.strftime("%Y-%m-%d %H:%M:%S"), "updated_at": datetime.now().strftime("%H:%M:%S"), "detail": detail[:200]}
                    self._record_task_run("strategy_run", ok, detail[:200])
                    if ok:
                        self._record_freshness("strategy_holdings", latest_date=effective, count=holdings_count,
                                               detail="strategy_run ok; 执行策略数=%d, 持仓行数=%d" % (len(executed or []), holdings_count))
                    # v7.28 (FR-7.28-B8): 缺口/来源异常统一进通知铃铛(签名去重)
                    try:
                        from calendar_health import report_calendar_health
                        report_calendar_health()
                    except Exception as he:  # noqa: BLE001
                        logger.debug("日历健康检查跳过: %s", he)
                except Exception as e:
                    logger.error("策略定期运行失败: %s", e)
                    if self.execution_progress:
                        self.execution_progress["phase"] = "failed"
                        self.execution_progress["updated_at"] = datetime.now().strftime("%H:%M:%S")
                    self._record_task_run("strategy_run", False, str(e)[:120])
                await asyncio.sleep(60)
            except Exception as e:
                logger.info("策略定时任务异常: %s", e)
                await asyncio.sleep(60)

    async def strategy_backfill_task(self):
        """v7.27 (FR-4): 开盘前补齐 — 交易日 08:45 若目标日仍无自有持仓,
        以上一交易日为信号日补生成(标记 backfilled); 幂等, 已有自有持仓直接跳过。
        """
        last_date = None
        while self.running:
            try:
                schedule_time = os.environ.get("QC_STRATEGY_BACKFILL_TIME", "08:45")
                now = datetime.now()
                th, tm = map(int, schedule_time.split(":"))
                target = now.replace(hour=th, minute=tm, second=0, microsecond=0)
                if target <= now:
                    target += timedelta(days=1)
                await asyncio.sleep(max((target - now).total_seconds(), 10))
                if not self.running:
                    break
                today = _cst_today()
                if last_date == today:
                    await asyncio.sleep(60)
                    continue
                last_date = today
                res = await asyncio.to_thread(_m.ensure_holdings_for, today)
                mode = res.get("mode")
                if mode in ("skipped", "noop"):
                    logger.info("开盘前补齐: %s mode=%s, 无需生成", today, mode)
                    continue
                _ok_refresh, _detail = self._refresh_after_strategy_run(today)
                try:
                    import calendar_sets as _cs
                    _cs.sync_day_sets(today, prev_date=res.get("signal_date"), mode='backfill')
                except Exception as _ce:  # noqa: BLE001
                    logger.warning("补齐冻结集合写入失败 %s: %s", today, _ce)
                rows = count_holdings_rows(today)
                ok = bool(res.get("ok")) and _ok_refresh and rows > 0
                detail = ("开盘前补齐 %s(信号日 %s); 执行策略数=%d, 持仓行数=%d; %s"
                          % (today, res.get("signal_date"), len(res.get("executed") or []),
                             rows, _detail))[:200]
                self._record_task_run("strategy_backfill", ok, detail)
                if ok:
                    self._record_freshness("strategy_holdings", latest_date=today,
                                           count=rows, detail="strategy_backfill ok")
                else:
                    self._alert_bell("开盘前补齐失败", detail)
                await asyncio.sleep(60)
            except Exception as e:
                logger.error("开盘前补齐任务异常: %s", e)
                self._record_task_run("strategy_backfill", False, str(e)[:120])
                await asyncio.sleep(600)
