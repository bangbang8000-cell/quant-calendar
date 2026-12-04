# -*- coding: utf-8 -*-
"""v7.30 FR-12: 历史迁移脚本 — 信号日 → 生效日重放。"""
import csv
import importlib.util
import os

import pytest

import calendar_registry as calreg
import paths


def _load_script():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "scripts", "migrate_calendar_sets_v730.py")
    spec = importlib.util.spec_from_file_location("mig_v730", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def env(tmp_path, monkeypatch):
    external = tmp_path / "qresult"
    external.mkdir()
    monkeypatch.setattr(paths, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(paths, "EXTERNAL_DATA_DIR", str(external))
    return tmp_path, external


def test_replay_signal_to_effective(env, monkeypatch):
    tmp, external = env
    cfg = calreg.build_parser_config()
    sid = next(iter(cfg))
    fname = cfg[sid]["files"][0]
    with open(external / fname, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["", "AAA", "BBB"])
        w.writerow(["2026-12-03", 1, 1])
    mod = _load_script()
    monkeypatch.setattr(mod.sc, "next_trade_date_str",
                        lambda s: {"2026-12-03": "2026-12-04"}.get(s, s))
    picked = mod.collect()
    assert "2026-12-04" in picked
    assert picked["2026-12-04"][sid][2] == {"AAA", "BBB"}


def test_dry_run_does_not_write(env, monkeypatch):
    tmp, external = env
    cfg = calreg.build_parser_config()
    sid = next(iter(cfg))
    fname = cfg[sid]["files"][0]
    with open(external / fname, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["", "AAA"])
        w.writerow(["2026-12-03", 1])
    mod = _load_script()
    monkeypatch.setattr(mod.sc, "next_trade_date_str",
                        lambda s: {"2026-12-03": "2026-12-04"}.get(s, s))
    mod.run(dry_run=True)
    assert not os.path.isdir(os.path.join(tmp, "calendar_sets"))
