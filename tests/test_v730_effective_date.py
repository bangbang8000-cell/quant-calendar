# -*- coding: utf-8 -*-
"""v7.30 FR-1: 夜间产物只落目标日一行 + 空结果 + manifest。"""
import csv
import json
import os

import pytest

import strategy_governance as gov


class _At:
    def __init__(self, data):
        self._data = data

    def __getitem__(self, key):
        return self._data.get(key, 0)


class FakeHoldings:
    def __init__(self, dates, cols, values=None):
        self.index = list(dates)
        self.columns = list(cols)
        self.at = _At(values or {})


def _matrix(values):
    """values: {(date, code): 1/0}"""
    dates = sorted({k[0] for k in values})
    cols = sorted({k[1] for k in values})
    return FakeHoldings(dates, cols, values)


@pytest.fixture()
def gov_env(tmp_path, monkeypatch):
    monkeypatch.setattr(gov, "HOLDINGS_ROOT", str(tmp_path / "holdings"))
    monkeypatch.setattr(gov, "get_state", lambda: {sid: {} for sid in gov.BUILTIN_SIDS})
    monkeypatch.setattr(gov, "save_state", lambda st: st)
    return tmp_path


def _patch_generate(monkeypatch, holdings):
    monkeypatch.setattr(gov, "_generate_holdings",
                        lambda sid, as_of=None: (holdings, list(holdings.columns)))


def test_target_single_row_and_manifest(gov_env, monkeypatch):
    h = _matrix({("2026-12-02", "A"): 1, ("2026-12-03", "A"): 1,
                 ("2026-12-03", "B"): 1})
    _patch_generate(monkeypatch, h)
    res = gov.run_once_for_target("multi_factor", "2026-12-03", "2026-12-04")
    path = res["holdings_file"]
    with open(path, encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    assert len(rows) == 2, "文件应仅有表头 + 目标日一行"
    assert rows[1][0] == "2026-12-04"
    manifest = json.load(open(os.path.join(os.path.dirname(path), "_manifest.json"),
                              encoding="utf-8"))
    assert manifest["target_date"] == "2026-12-04"
    assert manifest["signal_date"] == "2026-12-03"
    assert manifest["strategies"]["multi_factor"]["rows"] == 1
    assert manifest["strategies"]["multi_factor"]["empty"] is False


def test_stale_data_rejected(gov_env, monkeypatch):
    holdings = FakeHoldings(["2026-12-02"], ["A"], {("2026-12-02", "A"): 1})
    _patch_generate(monkeypatch, holdings)
    with pytest.raises(RuntimeError) as exc:
        gov.run_once_for_target("multi_factor", "2026-12-03", "2026-12-04")
    assert "数据仅到 2026-12-02" in str(exc.value)
    assert not os.path.isdir(os.path.join(gov.HOLDINGS_ROOT, "2026-12-04"))


def test_empty_result_is_valid(gov_env, monkeypatch):
    # 无行矩阵
    _patch_generate(monkeypatch, FakeHoldings([], ["A"]))
    res = gov.run_once_for_target("multi_factor", "2026-12-03", "2026-12-04")
    assert res["empty"] is True and res["symbols"] == 0
    path = res["holdings_file"]
    with open(path, encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    assert len(rows) == 1, "空结果只写表头"
    manifest = json.load(open(os.path.join(os.path.dirname(path), "_manifest.json"),
                              encoding="utf-8"))
    assert manifest["strategies"]["multi_factor"]["empty"] is True
    assert manifest["strategies"]["multi_factor"]["count"] == 0


def test_all_zero_row_is_empty(gov_env, monkeypatch):
    holdings = FakeHoldings(["2026-12-03"], ["A"], {("2026-12-03", "A"): 0})
    _patch_generate(monkeypatch, holdings)
    res = gov.run_once_for_target("multi_factor", "2026-12-03", "2026-12-04")
    assert res["empty"] is True


def test_backfill_marker_only_when_written(gov_env, monkeypatch):
    holdings = FakeHoldings(["2026-12-03"], ["A"], {("2026-12-03", "A"): 1})
    _patch_generate(monkeypatch, holdings)
    gov.run_once_for_target("multi_factor", "2026-12-03", "2026-12-04", backfill=True)
    marker = os.path.join(gov.HOLDINGS_ROOT, "2026-12-04", ".backfilled")
    assert os.path.isfile(marker)
    # 空结果的补齐不得写 .backfilled
    _patch_generate(monkeypatch, FakeHoldings([], ["A"]))
    gov.run_once_for_target("multi_factor", "2026-12-03", "2026-12-05", backfill=True)
    assert not os.path.isfile(os.path.join(gov.HOLDINGS_ROOT, "2026-12-05", ".backfilled"))
