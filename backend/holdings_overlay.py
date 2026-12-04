#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.30 FR-3: 引擎持仓 overlay 加载（从 data_parser 下沉，控制单文件体积）。

只把目录日期作为该目录的产物；`_manifest.json` 中的空结果同样视为已生成。
运行时动态读 paths.DATA_DIR（测试重定向后仍正确）。
"""
import csv
import logging
import os
from datetime import datetime

logger = logging.getLogger(__name__)


def _store(parser, sid, key, codes, path, mtime):
    parser.holdings_data.setdefault(sid, {})[key] = codes
    parser.own_dates.add(key)
    parser.engine_dates.add(key)
    parser.engine_files.setdefault(key, {})[sid] = {
        "file": os.path.basename(path), "mtime": mtime}


def merge_file(parser, sid, path, dir_date=None):
    """只取目录日期这一行；旧格式目录回退到目录日前最新一行（信号日→生效日）。"""
    want = (dir_date or '')[:10]
    try:
        mtime = datetime.fromtimestamp(os.path.getmtime(path)).strftime('%Y-%m-%d %H:%M:%S')
        with open(path, 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            headers = next(reader)[1:]
            latest = None  # (date, codes) 旧格式：目录内最后一行为该目录的信号日产物
            for row in reader:
                if not row or not row[0]:
                    continue
                date = row[0].strip()
                if len(date) == 8 and date.isdigit():
                    date = date[:4] + '-' + date[4:6] + '-' + date[6:8]
                codes = set()
                for idx, value in enumerate(row[1:]):
                    if idx >= len(headers):
                        break
                    try:
                        v = float(str(value).replace(',', '').strip()) if value else 0.0
                    except (TypeError, ValueError):
                        v = 0.0  # 脏值 'N/A'/'1,000' 不抛错
                    if v > 0:
                        codes.add(headers[idx].strip())
                if not want or date == want:
                    # 目标日行(含空集)即该目录有效产物
                    _store(parser, sid, date, codes, path, mtime)
                    return
                if date < want and (latest is None or date > latest[0]):
                    latest = (date, codes)
            if want and latest:
                # v7.30.1: 7.28 及更早目录只有信号日行，目录日期即生效日
                _store(parser, sid, want, latest[1], path, mtime)
    except Exception as e:  # noqa: BLE001
        logger.warning('引擎持仓 overlay 读取失败 %s: %s', path, e)


def load(parser):
    """加载 data/holdings/{date}/*.csv + `_manifest.json`（空结果也可识别）。"""
    import paths as _paths
    from strategy_db import get_def

    holdings_root = os.path.join(_paths.DATA_DIR, 'holdings')
    if not os.path.isdir(holdings_root):
        return
    try:
        import strategy_governance as _gov
        gov_state = _gov.get_state()
    except Exception as e:  # noqa: BLE001
        logger.warning('策略纳管状态读取失败: %s', e)
        gov_state = {}
    sdk_to_parser = {v: k for k, v in parser._parser_to_sdk_sid().items()}

    def visible(pid):
        sdk = parser._parser_to_sdk_sid().get(pid, pid)
        if sdk in gov_state:
            return bool(gov_state[sdk].get('show_in_calendar', True))
        try:
            return bool(((get_def(sdk) or {}).get('params') or {}).get('__show_in_calendar__', False))
        except Exception:  # noqa: BLE001
            return False

    for date_dir in sorted(os.listdir(holdings_root)):
        dpath = os.path.join(holdings_root, date_dir)
        if not os.path.isdir(dpath):
            continue
        dir_date = date_dir[:10]
        manifest = {}
        try:
            mpath = os.path.join(dpath, '_manifest.json')
            if os.path.isfile(mpath):
                import json
                with open(mpath, 'r', encoding='utf-8') as f:
                    manifest = json.load(f) or {}
        except Exception as e:  # noqa: BLE001
            logger.warning('持仓清单读取失败 %s: %s', dpath, e)
        empty_sids = {k for k, v in (manifest.get('strategies') or {}).items()
                      if (v or {}).get('empty')}
        for fn in sorted(os.listdir(dpath)):
            if not fn.endswith('.csv'):
                continue
            stem = fn[:-4]
            if stem.endswith('持仓'):
                stem = stem[:-2]
            sid = parser._overlay_sid(stem)
            if sid is None:
                logger.warning("引擎持仓文件名未匹配任何策略, 已跳过: %s", fn)
                continue
            if not visible(sid):
                continue
            logger.info('🔗 引擎持仓 overlay: %s (%s)', stem, date_dir)
            merge_file(parser, sid, os.path.join(dpath, fn), dir_date)
        for sdk in empty_sids:
            pid = sdk_to_parser.get(sdk, sdk)
            if pid not in parser.config or not visible(pid):
                continue
            if dir_date not in (parser.holdings_data.get(pid) or {}):
                parser.holdings_data.setdefault(pid, {})[dir_date] = set()
            parser.own_dates.add(dir_date)
            parser.engine_dates.add(dir_date)
            parser.engine_files.setdefault(dir_date, {})[pid] = {
                "file": "_manifest.json", "mtime": manifest.get('generated_at')}
    if parser.own_dates:
        parser.date_list = sorted(set(parser.date_list) | set(parser.own_dates))
