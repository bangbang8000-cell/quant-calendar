#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.30 FR-12: 历史持仓 → 冻结日集合 一次性迁移（可 dry-run / 可回滚）。

规则：
- 信号日 S 的持仓矩阵行 → 生效日 next_trade_day(S)（与夜间任务口径一致）；
- 新格式（目录日期 == 行日期）视为已经是生效日，直接使用；
- 同一天多来源冲突：engine > external；同类取 mtime 新者；
- 只补缺失日期，默认不改写既有冻结集合（--force 才覆盖）。

用法：
  python scripts/migrate_calendar_sets_v730.py --dry-run
  python scripts/migrate_calendar_sets_v730.py --from 2024-01-01 --to 2026-12-31
"""
import argparse
import csv
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))

import calendar_registry as calreg  # noqa: E402
import calendar_sets as cs  # noqa: E402
import paths  # noqa: E402
import stock_calendar as sc  # noqa: E402


def _norm(d):
    s = str(d).strip()[:10].replace('/', '-')
    if len(s) == 8 and s.isdigit():
        return "%s-%s-%s" % (s[:4], s[4:6], s[6:8])
    return s


def _read_matrix(path):
    """→ {row_date: set(codes)}"""
    out = {}
    try:
        with open(path, 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            headers = next(reader, [])[1:]
            for row in reader:
                if not row or not row[0]:
                    continue
                d = _norm(row[0])
                codes = set()
                for idx, value in enumerate(row[1:]):
                    try:
                        v = float(str(value).replace(',', '').strip()) if value else 0.0
                    except (TypeError, ValueError):
                        v = 0.0
                    if idx < len(headers) and v > 0:
                        codes.add(headers[idx].strip())
                out[d] = codes
    except Exception as exc:  # noqa: BLE001
        print("  ! 读取失败 %s: %s" % (path, exc))
    return out


def collect(start=None, end=None):
    """→ {effective_date: {sid: (kind, mtime, codes)}}"""
    picked = defaultdict(dict)
    cfg = calreg.build_parser_config()

    def _accept(eff, sid, kind, mtime, codes):
        if not eff or len(eff) != 10:
            return
        if start and eff < start:
            return
        if end and eff > end:
            return
        old = picked[eff].get(sid)
        if old is None:
            picked[eff][sid] = (kind, mtime, codes)
            return
        # engine 优先；同类取 mtime 新
        if kind == "engine" and old[0] != "engine":
            picked[eff][sid] = (kind, mtime, codes)
        elif kind == old[0] and mtime > old[1]:
            picked[eff][sid] = (kind, mtime, codes)

    # 1) external qresult
    for sid, conf in cfg.items():
        for fn in conf.get("files") or []:
            path = os.path.join(paths.EXTERNAL_DATA_DIR, fn)
            if not os.path.isfile(path):
                continue
            mtime = os.path.getmtime(path)
            for signal, codes in _read_matrix(path).items():
                if codes:
                    _accept(sc.next_trade_date_str(signal), sid, "external", mtime, codes)

    # 2) engine holdings（新格式目录日期即生效日；旧格式行日期为信号日）
    holdings_root = os.path.join(paths.DATA_DIR, "holdings")
    if os.path.isdir(holdings_root):
        for date_dir in sorted(os.listdir(holdings_root)):
            dpath = os.path.join(holdings_root, date_dir)
            if not os.path.isdir(dpath):
                continue
            dir_date = _norm(date_dir)
            for fn in sorted(os.listdir(dpath)):
                if not fn.endswith(".csv"):
                    continue
                stem = fn[:-4]
                if stem.endswith("持仓"):
                    stem = stem[:-2]
                sid = calreg.resolve_parser_id(stem)
                if not sid:
                    continue
                path = os.path.join(dpath, fn)
                mtime = os.path.getmtime(path)
                for row_date, codes in _read_matrix(path).items():
                    if not codes:
                        continue
                    eff = row_date if row_date == dir_date else sc.next_trade_date_str(row_date)
                    _accept(eff, sid, "engine", mtime, codes)
    return picked


def run(dry_run=False, start=None, end=None, force=False):
    picked = collect(start, end)
    dates = sorted(picked)
    print("待处理生效日 %d 个 (%s ~ %s)" % (len(dates), dates[0] if dates else "-",
                                            dates[-1] if dates else "-"))
    written = skipped = 0
    prev_date = None
    for d in dates:
        if not dry_run and cs.read_sets(d) and not force:
            skipped += 1
            prev_date = d
            continue
        pools = {sid: v[2] for sid, v in picked[d].items()}
        curr = set().union(*pools.values()) if pools else set()
        prev = set((cs.read_sets(prev_date) or {}).get('sets', {}).get('in_pool') or []) if prev_date else set()
        payload = cs.build_sets(d, curr, prev, prev_date=prev_date,
                                strategies={sid: {'count': len(c), 'empty': not c}
                                            for sid, c in pools.items()},
                                status='empty' if not curr else 'fresh', mode='migration')
        if dry_run:
            print("  [dry-run] %s in=%d new=%d out=%d" % (
                d, len(curr), len(curr - prev), len(prev - curr)))
        else:
            cs.write_sets(payload)
            written += 1
        prev_date = d
    print("完成: 写入 %d, 跳过(已冻结) %d%s" % (written, skipped,
                                          " [dry-run]" if dry_run else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--from", dest="start", default=None)
    ap.add_argument("--to", dest="end", default=None)
    ap.add_argument("--force", action="store_true", help="覆盖已有冻结集合(revision+1)")
    args = ap.parse_args()
    print("DATA_DIR=%s" % paths.DATA_DIR)
    print("EXTERNAL_DATA_DIR=%s" % paths.EXTERNAL_DATA_DIR)
    run(dry_run=args.dry_run, start=args.start, end=args.end, force=args.force)
    if not args.dry_run:
        print("审计: data/calendar_sets/ 下已生成冻结集合与 .revN 归档")


if __name__ == "__main__":
    main()
