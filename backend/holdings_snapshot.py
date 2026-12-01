#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.28 (FR-7.28-C7): 历史持仓快照读取 — 口径变更前后对照。

目录约定: data/snapshots/{version}/{YYYY-MM-DD}/*.csv (与 holdings 同格式)。
"""
import csv
import logging
import os
from typing import Dict

logger = logging.getLogger(__name__)


def load_snapshot_holdings(version: str, date: str) -> Dict:
    """读取某版本某日快照池; 不存在返回空 dict(不伪造)。"""
    import calendar_registry as calreg
    import paths
    from stock_info import stock_manager

    root = os.path.join(paths.DATA_DIR, 'snapshots', version, date)
    if not os.path.isdir(root):
        return {}
    out = {}
    for fn in sorted(os.listdir(root)):
        if not fn.endswith('.csv'):
            continue
        stem = fn[:-4]
        if stem.endswith('持仓'):
            stem = stem[:-2]
        sid = calreg.resolve_parser_id(stem)
        if not sid:
            continue
        stocks = []
        try:
            with open(os.path.join(root, fn), 'r', encoding='utf-8-sig') as f:
                reader = csv.reader(f)
                headers = next(reader)[1:]
                for row in reader:
                    if not row or not row[0]:
                        continue
                    d = row[0].strip()
                    if len(d) == 8 and d.isdigit():
                        d = d[:4] + '-' + d[4:6] + '-' + d[6:8]
                    if d != date:
                        continue
                    for idx, value in enumerate(row[1:]):
                        try:
                            v = float(str(value).replace(',', '').strip()) if value else 0.0
                        except (TypeError, ValueError):
                            v = 0.0
                        if idx < len(headers) and v > 0:
                            stocks.append(headers[idx].strip())
        except (OSError, csv.Error, StopIteration) as e:
            logger.warning("快照文件读取失败 %s: %s", fn, e)
            continue
        if not stocks:
            continue
        out[sid] = {
            'name': (calreg.get_strategy(sid) or {}).get('name', sid),
            'stocks': [{'code': c, 'name': stock_manager.get_name(c)} for c in sorted(stocks)],
            'count': len(stocks),
            'snapshot_version': version,
        }
    return out
