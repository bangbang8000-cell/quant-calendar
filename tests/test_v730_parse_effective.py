# -*- coding: utf-8 -*-
"""v7.30 FR-3: 解析按目录日期读取 + own_dates + 空结果识别。"""
import csv
import json
import os

import pytest

import calendar_registry as calreg
import data_parser
import paths

PID = calreg.resolve_parser_id("多因子策略") or "multi_factor"
NAME = calreg.get_strategy(PID).get("name") if calreg.get_strategy(PID) else "多因子策略"
FILE = (NAME or "多因子策略") + "持仓.csv"


def _write_csv(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["", "AAA", "BBB"])
        for r in rows:
            w.writerow(r)


@pytest.fixture()
def parser_env(tmp_path, monkeypatch):
    external = tmp_path / "external"
    external.mkdir()
    monkeypatch.setattr(data_parser, "DATA_DIR", str(external))
    monkeypatch.setattr(paths, "DATA_DIR", str(tmp_path))
    return tmp_path


def test_only_dir_date_is_ingested(parser_env):
    # 40+ 历史行 + 目录日期行
    rows = [["2026-11-%02d" % (i % 28 + 1), 1, 0] for i in range(40)]
    rows.append(["2026-12-04", 1, 1])
    _write_csv(str(parser_env / "holdings" / "2026-12-04" / FILE), rows)
    p = data_parser.DataParser()
    hd = p.holdings_data.get(PID, {})
    assert "2026-12-04" in hd
    assert hd["2026-12-04"] == {"AAA", "BBB"}
    # 历史行不得因该目录被重新写入
    assert "2026-11-01" not in hd
    assert "2026-12-04" in p.own_dates


def test_empty_result_registered(parser_env):
    d = parser_env / "holdings" / "2026-12-05"
    _write_csv(str(d / FILE), [])
    with open(d / "_manifest.json", "w", encoding="utf-8") as f:
        json.dump({"target_date": "2026-12-05", "signal_date": "2026-12-04",
                   "strategies": {PID: {"file": FILE, "rows": 0, "count": 0,
                                        "empty": True}}}, f)
    p = data_parser.DataParser()
    assert "2026-12-05" in p.own_dates
    assert p.holdings_data.get(PID, {}).get("2026-12-05") == set()
    # 空结果不应回退继承上一交易日
    assert p._resolve_holdings_date(PID, "2026-12-05") == "2026-12-05"


def test_duplicate_history_not_contributed(parser_env):
    _write_csv(str(parser_env / "holdings" / "2026-12-04" / FILE),
               [["2026-11-20", 1, 0], ["2026-12-04", 1, 0]])
    _write_csv(str(parser_env / "holdings" / "2026-12-03" / FILE),
               [["2026-11-20", 0, 1], ["2026-12-03", 0, 1]])
    p = data_parser.DataParser()
    hd = p.holdings_data.get(PID, {})
    assert "2026-11-20" not in hd
    assert hd.get("2026-12-04") == {"AAA"}
    assert hd.get("2026-12-03") == {"BBB"}


def test_historical_sets_unchanged_after_new_run(parser_env):
    _write_csv(str(parser_env / "holdings" / "2026-12-03" / FILE),
               [["2026-12-03", 1, 0]])
    p1 = data_parser.DataParser()
    before = set(p1.holdings_data.get(PID, {}).get("2026-12-03") or [])
    _write_csv(str(parser_env / "holdings" / "2026-12-04" / FILE),
               [["2026-12-04", 1, 1]])
    p2 = data_parser.DataParser()
    after = set(p2.holdings_data.get(PID, {}).get("2026-12-03") or [])
    assert before == after == {"AAA"}
