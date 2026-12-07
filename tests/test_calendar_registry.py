# -*- coding: utf-8 -*-
"""v7.28 (PRD §8 / 测试计划 §5): 日历容器 — 策略注册表与解析层单元测试。

覆盖:
  U-REG  注册表内置/别名/未知/覆盖/生命周期/排序
  U-PARSE 注册表驱动解析配置; 注入第 5 个策略零代码改动
  U-CON  共识分母动态 / inherited / missing
  U-PRV  provenance 字段完整 / ST 回退标记
  U-GAP  缺口检测默认不伪造
  U-SIZE pool_size 不含已出池
"""
import csv
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import calendar_registry as calreg


# ─── U-REG ───────────────────────────────────────────────────

def test_builtin_registry_has_four_active_pools():
    items = calreg.list_calendar_strategies()
    assert [i["parser_id"] for i in items] == [
        "multifactor", "industry_rotation", "index_enhance", "money_flow"]
    assert all(i["status"] == "active" and i["type"] == "pool" for i in items)


def test_alias_resolution_both_directions():
    assert calreg.resolve_parser_id("多因子策略持仓") == "multifactor"
    assert calreg.resolve_parser_id("资金流策略持仓") == "money_flow"
    assert calreg.resolve_parser_id("multifactor") == "multifactor"
    assert calreg.resolve_parser_id("sector_rotation") == "industry_rotation"
    # 别名 → 规范 SDK id
    assert (calreg.get_strategy("money_flow") or {}).get("id") == "capital_flow"
    assert (calreg.get_strategy("capital_flow") or {}).get("parser_id") == "money_flow"


def test_unknown_stem_returns_none():
    assert calreg.resolve_parser_id("不存在的策略持仓") is None
    assert calreg.get_strategy("nope") is None


def test_registry_override_and_lifecycle(monkeypatch, tmp_path):
    """覆盖文件新增研究态策略: research 不进日历; active 才进。"""
    path = tmp_path / "calendar_strategies.json"
    path.write_text(json.dumps({
        "schema_version": "7.28.0",
        "strategies": [
            {"id": "test_alpha", "parser_id": "test_alpha", "name": "测试Alpha",
             "aliases": ["test_alpha"], "status": "research",
             "calendar": {"visible": True, "order": 90, "group": "extra"},
             "data": {"files": ["测试Alpha持仓.csv"], "use_st_filtered": False}},
        ],
    }, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(calreg, "_registry_path", lambda: str(path))

    visible = [i["parser_id"] for i in calreg.list_calendar_strategies()]
    assert "test_alpha" not in visible, "research 状态不应进日历"
    assert calreg.resolve_parser_id("测试Alpha持仓") == "test_alpha"

    # 切 active → 进日历且排序按 order
    data = json.loads(path.read_text(encoding="utf-8"))
    data["strategies"][0]["status"] = "active"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    ordered = [i["parser_id"] for i in calreg.list_calendar_strategies()]
    assert ordered[-1] == "test_alpha"


def test_legacy_mode_falls_back(monkeypatch, tmp_path):
    path = tmp_path / "calendar_strategies.json"
    path.write_text(json.dumps({"legacy_mode": True}), encoding="utf-8")
    monkeypatch.setattr(calreg, "_registry_path", lambda: str(path))
    assert calreg.is_legacy_mode() is True
    cfg = calreg.build_parser_config()
    assert set(cfg) == {"multifactor", "industry_rotation", "index_enhance", "money_flow"}


def test_card_and_provenance_fields():
    card = calreg.get_card("index_enhance", data_cutoff="2026-11-28")
    assert card["benchmark"].startswith("沪深300")
    assert card["top_n"] == 20
    assert card["data_cutoff"] == "2026-11-28"
    prov = calreg.get_provenance("multifactor", as_of="2026-11-28",
                                 st_filtered=True, params_hash="ab12cd")
    assert prov["provenance"] == "engine"
    assert prov["engine_version"] == calreg.ENGINE_VERSION
    assert prov["params_hash"] == "ab12cd" and prov["st_filtered"] is True


# ─── U-PARSE: 第 5 个策略零代码改动 ──────────────────────────

def _write_matrix(path, dates, codes):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([""] + codes)
        for d in dates:
            w.writerow([d] + ["1"] * len(codes))


def test_parser_container_accepts_fifth_strategy(monkeypatch, tmp_path):
    """仅改配置即可让解析层识别第 5 个策略 (FR-7.28-A2/A3)。"""
    import data_parser

    reg = tmp_path / "calendar_strategies.json"
    reg.write_text(json.dumps({"strategies": [
        {"id": "test_alpha", "parser_id": "test_alpha", "name": "测试Alpha",
         "aliases": ["test_alpha"], "status": "active",
         "calendar": {"visible": True, "order": 50, "group": "extra"},
         "data": {"files": ["测试Alpha持仓.csv"], "use_st_filtered": False}},
    ]}, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(calreg, "_registry_path", lambda: str(reg))

    ext = tmp_path / "ext"
    _write_matrix(ext / "测试Alpha持仓.csv", ["2026-11-27"], ["600000.SH", "000001.SZ"])
    monkeypatch.setattr(data_parser, "DATA_DIR", str(ext))
    # 关闭引擎 overlay 目录依赖(测试环境可能不存在)
    monkeypatch.setattr(data_parser.DataParser, "_load_engine_overlay", lambda self: None)
    monkeypatch.setattr(data_parser.DataParser, "_carry_forward_to_today", lambda self, today=None: None)

    p = data_parser.DataParser()
    assert "test_alpha" in p.config
    holdings = p.get_holdings_by_date("2026-11-27")
    assert holdings["test_alpha"]["count"] == 2
    # 来自 qresult 矩阵(非引擎 overlay) → 来源标记为 external
    assert holdings["test_alpha"]["provenance"]["provenance"] == "external"


# ─── U-CON: 共识分母动态 ─────────────────────────────────────

def _light_parser(holdings, dates):
    from data_parser import DataParser
    p = object.__new__(DataParser)
    p.holdings_data = holdings
    p.date_list = list(dates)
    p.carried_dates = []
    p.stock_info = {}
    p.loaded_files = {}
    return p


def test_consensus_denominator_dynamic_and_inherited():
    p = _light_parser(
        {"multifactor": {"2026-08-28": {"A"}},
         "industry_rotation": {"2026-08-28": {"A", "B"}},
         "index_enhance": {"2026-08-27": {"A"}},
         # money_flow 当日缺失
         },
        ["2026-08-27", "2026-08-28"],
    )
    meta = p.get_consensus_meta("2026-08-28")
    assert meta["denominator"] == 2, "仅当日自身有数据的策略计入分母"
    assert set(meta["active_strategies"]) == {"multifactor", "industry_rotation"}
    assert meta["inherited"] == ["index_enhance"]
    assert meta["missing"] == ["money_flow"]

    items = p.get_strategy_consensus("2026-08-28")
    a = next(i for i in items if i["stock"] == "A")
    assert a["strategy_count"] == 2
    assert a["consensus_level"] == 1.0


def test_consensus_all_inherited_falls_back_and_marks_kind():
    p = _light_parser({"multifactor": {"2026-08-27": {"A"}}}, ["2026-08-27", "2026-08-28"])
    p.carried_dates = ["2026-08-28"]
    meta = p.get_consensus_meta("2026-08-28")
    assert meta["kind"] == "inherited"
    assert meta["denominator"] == 1


# ─── U-PRV / U-GAP ──────────────────────────────────────────

def test_provenance_map_marks_st_fallback():
    p = _light_parser({"multifactor": {"2026-08-28": {"A"}}}, ["2026-08-28"])
    p.loaded_files = {"multifactor": "多因子策略持仓.csv"}  # 未剔除 ST
    prov = p.get_provenance_map("2026-08-28")["multifactor"]
    assert prov["st_fallback"] is True
    assert prov["as_of"] == "2026-08-28"
    assert prov["params_hash"]


def test_provenance_engine_source_and_generated_at():
    """v7.28 (FR-7.28-B2/B6): 引擎 overlay 日期标记 engine 并带生成时间。"""
    p = _light_parser({"multifactor": {"2026-08-28": {"A"}}}, ["2026-08-28"])
    p.engine_dates = {"2026-08-28"}
    p.engine_files = {"2026-08-28": {"multifactor": {
        "file": "多因子策略持仓.csv", "mtime": "2026-08-28 20:00:00"}}}
    prov = p.get_provenance_map("2026-08-28")["multifactor"]
    assert prov["provenance"] == "engine"
    assert prov["generated_at"] == "2026-08-28 20:00:00"
    assert prov["st_fallback"] is True


def test_data_gaps_detects_and_never_fabricates(monkeypatch, tmp_path):
    import paths as paths_mod
    # 保证交易日历缓存不存在 → 工作日降级口径(不触发网络)
    monkeypatch.setattr(paths_mod, "DATA_DIR", str(tmp_path / "empty"))
    p = _light_parser({"multifactor": {"2026-08-24": {"A"}, "2026-08-28": {"A"}}},
                      ["2026-08-24", "2026-08-28"])
    # v7.30 FR-9: 日历降级 → 不产生缺口误报, 单独暴露 degraded
    assert p.get_data_gaps() == []
    assert p.get_gap_state()["degraded"] is True
    # 权威日历可用时应检出真实缺口
    cache_dir = tmp_path / "empty" / "trading_calendar"
    cache_dir.mkdir(parents=True)
    (cache_dir / "2026.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr("trading_calendar.sessions_between",
                        lambda s, e: ["2026-08-24", "2026-08-25", "2026-08-26",
                                      "2026-08-27", "2026-08-28"])
    p._gaps_cache = None
    gaps = p.get_data_gaps()
    assert gaps, "中间缺 3 个交易日应被检出"
    assert gaps[0]["from"] == "2026-08-25"
    assert gaps[0]["to"] == "2026-08-27"
    # 不生成伪造日期: 缺口只做描述, 不进入 holdings
    assert set(p.holdings_data["multifactor"]) == {"2026-08-24", "2026-08-28"}


def test_no_gap_returns_empty():
    p = _light_parser({"multifactor": {"2026-08-28": {"A"}}}, ["2026-08-28"])
    assert p.get_data_gaps() == []


# ─── U-SIZE: pool_size 不含已出池 ───────────────────────────

def test_day_view_pool_size_excludes_out_pool():
    from views_aggregator import ViewsAggregator

    a = ViewsAggregator.__new__(ViewsAggregator)
    a._cache = {}
    a._period_set_cache = {}
    a.all_dates = ["2026-08-27", "2026-08-28"]
    a.real_dates = {"2026-08-27", "2026-08-28"}
    a.daily_data = {
        "2026-08-27": [
            {"stock": "A", "name": "a", "strategy_count": 1, "strategies": ["x"]},
            {"stock": "B", "name": "b", "strategy_count": 1, "strategies": ["x"]},
        ],
        "2026-08-28": [
            {"stock": "A", "name": "a", "strategy_count": 1, "strategies": ["x"]},
        ],
    }
    view = a.get_day_view("2026-08-28")
    assert view["pool_size"] == 1
    assert view["in_pool_count"] == 1
    assert view["out_pool_count"] == 1
    assert view["total"] == 2  # 旧字段兼容: 在池 + 已出池
    assert "provenance" in view and "consensus" in view and "data_gaps" in view
    # v7.28 (FR-7.28-D3): 在池=held, 已出池=dropped
    held = next(s for s in view["stocks"] if s["code"] == "A")
    dropped = next(s for s in view["stocks"] if s["code"] == "B")
    assert held["reason"] == "held" and dropped["reason"] == "dropped"
    # v7.28 (FR-7.28-F1): 四池并列规模
    pool = next(p for p in view["strategy_pools"] if p["name"] == "x")
    assert pool == {"name": "x", "count": 1, "in_count": 0, "out_count": 1,
                    "inherited_from": None, "status": "fresh"}
