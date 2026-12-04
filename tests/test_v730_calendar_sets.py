# -*- coding: utf-8 -*-
"""v7.30 FR-4: 冻结日集合写入/读取/修订/区间。"""
import os

import pytest

import calendar_sets as cs
import paths


@pytest.fixture(autouse=True)
def iso(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "DATA_DIR", str(tmp_path))
    return tmp_path


def test_build_and_write():
    payload = cs.build_sets("2026-12-04", {"A", "B", "C"}, {"B", "D"},
                            prev_date="2026-12-03")
    out = cs.write_sets(payload)
    assert out["counts"] == {"all": 4, "in_pool": 3, "new": 2, "current": 1, "out": 1}
    assert out["schema_version"] == "1.0"
    read = cs.read_sets("2026-12-04")
    assert read["sets"]["new"] == ["A", "C"]
    assert read["sets"]["out"] == ["D"]
    assert read["frozen"] is True


def test_revision_archive():
    cs.write_sets(cs.build_sets("2026-12-04", {"A"}, set()))
    second = cs.write_sets(cs.build_sets("2026-12-04", {"A", "B"}, {"A"}))
    assert second["revision"] == 2
    assert os.path.isfile(os.path.join(cs.sets_dir(), "2026-12-04.rev1.json"))
    assert cs.read_sets("2026-12-04")["revision"] == 2


def test_list_sets_missing_and_order():
    cs.write_sets(cs.build_sets("2026-12-04", {"A"}, set()))
    items = cs.list_sets("2026-12-03", "2026-12-04",
                         dates=["2026-12-03", "2026-12-04"])
    assert [i["date"] for i in items] == ["2026-12-03", "2026-12-04"]
    assert items[0]["status"] == "missing"
    assert items[1]["counts"]["in_pool"] == 1


def test_period_snapshot_frozen():
    p = cs.build_period_sets("month", "2026-11", {"A", "B"}, {"B", "C"})
    first = cs.write_period(p)
    second = cs.write_period(cs.build_period_sets("month", "2026-11", {"Z"}, set()))
    assert first["counts"]["in_pool"] == 2
    assert second["counts"]["in_pool"] == 2, "已结束周期快照不得被改写"
