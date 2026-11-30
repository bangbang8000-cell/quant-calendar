#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V5.0.9 (T-5.0.92): 定时任务调度器子包 — Scheduler 拆分自 scheduler.py
模块级函数与全局单例 scheduler 一并收口于此 (scheduler.py 薄壳因包同名被遮蔽已删除)。"""
import logging
from datetime import datetime  # noqa: F401  # 兼容旧引用(scheduler.datetime)
import os
from paths import DATA_DIR, EXTERNAL_DATA_DIR as EXTERNAL_DATA_DIR  # noqa: F401  # 模块属性: _core.file_watch_task 经 scheduler.EXTERNAL_DATA_DIR 引用 (拆分回归修复)
from views_aggregator import views_aggregator  # noqa: F401  # 薄壳兼容属性

logger = logging.getLogger(__name__)

PULL_ALERT_THRESHOLD = 3
HISTORY_FILE = os.path.join(DATA_DIR, "scheduler_history.json")
_HISTORY_MAX = 5000

from ._records import SchedulerRecordsMixin  # noqa: E402
from ._alerts import SchedulerAlertsMixin  # noqa: E402
from ._core import SchedulerCoreMixin  # noqa: E402
from ._review import SchedulerReviewMixin  # noqa: E402
from ._strategy_tasks import SchedulerStrategyTasksMixin  # noqa: E402
# v7.27 (FR-4): 模块级函数单一来源 — _helpers 承载 mode/补齐逻辑,
# 此处仅再导出, 避免两份实现漂移(旧版 __init__ 与 _helpers 各有一份副本)。
from ._helpers import (  # noqa: E402,F401
    run_strategy_once, verify_day_ingest, scan_csv_files, detect_csv_changes,
    ensure_holdings_for, has_own_holdings, is_trading_day,
)


class Scheduler(SchedulerReviewMixin, SchedulerCoreMixin, SchedulerAlertsMixin,
                SchedulerRecordsMixin, SchedulerStrategyTasksMixin):
    """定时任务调度器 (拆分后聚合 Mixin, 行为与拆分前一致)"""
    pass


# 全局单例
scheduler = Scheduler()
