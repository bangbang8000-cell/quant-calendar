# -*- coding: utf-8 -*-
"""FR-756-I01 (v7.56): AI 降级口径与请求耗时联动

判据 (PRD §5.7 FR-756-I01):
  ① tests/test_ai_fallback_633.py 六组断言全绿（既有门禁不动，另进程跑）
  ② 降级响应 degraded / data_gaps / fallback_reason 三字段齐全
  ③ 对拍 diff：LLM 失败与内置评分两路径输出结构一致（仅 fallback_reason 不同）
  另：/metrics 增加 AI 请求级耗时 P95

单一来源（登记 docs/DEV-HANDOVER.md §11.6）:
  - AI 端点前缀: metrics.AI_PATH_PREFIX = "/api/ai" + metrics.is_ai_path()
  - 降级原因取值: ai_eval._eval_core.FALLBACK_REASON_*
  - record 组装: AIEvalCoreMixin._build_ai_record（LLM 失败 / 内置评分两路径共用，
    结构键集由构造方式保证一致，不靠各路径各自拼 dict）
  - 降级判定: AIEvalCoreMixin._is_degraded_result

mock 纪律：只 mock 外部边界（LLM 网络 requests.post），不 mock 被测函数。
"""
import asyncio
import json
import re
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture(autouse=True)
def clean_metrics():
    """每个用例前清空 metrics 状态，避免 AI 请求序列跨用例污染"""
    import metrics
    metrics.reset()
    yield
    metrics.reset()


@pytest.fixture
def isolated_data_dir(tmp_path):
    """隔离 DATA_DIR（模型配置/历史/缓存写入临时目录，不碰 data/）"""
    import paths
    old = paths.DATA_DIR
    paths.DATA_DIR = str(tmp_path)
    yield tmp_path
    paths.DATA_DIR = old


@pytest.fixture
def partial_market_data():
    """真实但残缺的行情：有 K 线、无基本面、无最近交易日 → data_gaps 非空"""
    return {
        "has_kline": True, "has_fundamentals": False,
        "rsi": 55.0, "ma_alignment": "多头排列",
        "pct_5d": 2.1, "pct_20d": 4.0,
        "price_range": {"close": 12.0, "max60": 13.0, "min60": 10.0},
    }


# ─── 判据 ①（本文件负责的辅助断言）：AI 端点前缀单一来源 ──────────

def test_ai_path_prefix_single_source():
    """AI 端点前缀只有一处定义，且按路径边界匹配（带参数路径同样命中）"""
    import metrics
    assert metrics.AI_PATH_PREFIX == "/api/ai"
    for p in ("/api/ai", "/api/ai/evaluate", "/api/ai/batch-evaluate/stream",
              "/api/ai/index-eval/000001.SH", "/api/ai/chat/stream"):
        assert metrics.is_ai_path(p) is True, p
    for p in ("", "/metrics", "/api/health", "/api/stock/kline",
              "/api/ai2/x", "/api/aiev", "/api/system/metrics", None):
        assert metrics.is_ai_path(p) is False, p


# ─── AI 请求级耗时 P95（PRD 需求原文）──────────────────────────

def test_ai_request_p95_only_counts_ai_paths():
    """AI 请求序列只吃 AI 端点：非 AI 端点再慢也不污染 AI p95"""
    import metrics
    for i in range(1, 21):                       # 20 次 AI 端点: 100ms..2000ms
        metrics.record_request("POST", "/api/ai/evaluate", 200, i * 100.0)
    for _ in range(5):                           # 非 AI 端点: 50s 巨慢
        metrics.record_request("GET", "/api/stock/kline", 200, 50000.0)

    u = metrics.ai_request_usage()
    assert u["requests"] == 20, f"非 AI 请求混入 AI 序列: {u}"
    assert u["avg_ms"] == pytest.approx(1050.0), u
    # 与 slo_report/ai_usage 同源 p95 语义: int(0.95*n)-1 位 → 20 样本取第 19 个 (1900ms)
    assert u["p95_ms"] == pytest.approx(1900.0), u

    out = metrics.render_metrics()
    assert re.search(r"quant_ai_request_latency_p95_seconds 1\.9\b", out), out[-800:]
    assert re.search(r"quant_ai_request_latency_avg_seconds 1\.05\b", out), out[-800:]
    assert "quant_ai_requests_total 20" in out, out[-800:]


def test_ai_request_metrics_zero_when_only_non_ai():
    """只有非 AI 流量时：AI 请求指标块仍在（值为 0），不假报延迟"""
    import metrics
    metrics.record_request("GET", "/api/stock/kline", 200, 50000.0)
    assert metrics.ai_request_usage() == {"requests": 0, "avg_ms": 0.0, "p95_ms": 0.0}
    out = metrics.render_metrics()
    assert "# HELP quant_ai_request_latency_p95_seconds" in out
    assert "# TYPE quant_ai_request_latency_p95_seconds gauge" in out
    assert "quant_ai_request_latency_p95_seconds 0" in out
    assert "quant_ai_requests_total 0" in out


def test_ai_request_p95_ignores_other_metric_series():
    """AI 请求级 P95 与 LLM 调用级 P95 是两条独立序列，互不串味"""
    import metrics
    metrics.record_ai_call(True, 5000.0)          # LLM 调用级 5s
    metrics.record_request("POST", "/api/ai/evaluate", 200, 300.0)  # 请求级 0.3s
    assert metrics.ai_request_usage()["p95_ms"] == pytest.approx(300.0)
    assert metrics.ai_usage()["p95_ms"] == pytest.approx(5000.0)


def test_metrics_endpoint_exposes_ai_request_p95():
    """/metrics 文本里能看到 AI 请求级 P95（管理员 token）"""
    import metrics
    from fastapi.testclient import TestClient
    from main_new import app
    from auth import create_access_token
    metrics.record_request("POST", "/api/ai/evaluate", 200, 400.0)
    client = TestClient(app)
    client.headers.update(
        {"Authorization": "Bearer " + create_access_token({"sub": "admin", "role": "admin"})})
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "quant_ai_request_latency_p95_seconds 0.4" in r.text, r.text[-800:]


def test_middleware_counts_ai_endpoint_requests():
    """真实请求链：中间件把 /api/ai/* 请求耗时记入 AI 口径，非 AI 端点不记"""
    import metrics
    from fastapi.testclient import TestClient
    from main_new import app
    client = TestClient(app)
    before = metrics.ai_request_usage()["requests"]

    r = client.post("/api/ai/evaluate", json={"stock_code": "000001.SZ"})
    assert r.status_code == 401, f"未带 token 应被拒(401), 实际 {r.status_code}"
    assert metrics.ai_request_usage()["requests"] == before + 1, "AI 端点请求未计入 AI 口径"

    assert client.get("/api/health").status_code == 200
    assert metrics.ai_request_usage()["requests"] == before + 1, "非 AI 端点请求混入了 AI 口径"


# ─── 判据 ②：降级 record 三字段齐全（四态矩阵）──────────────────
#
# 口径（v7.56 主理人裁定②）：fallback_reason 非空即降级。四态取值固定为
#   LLM 全部失败 → degraded=True,  FALLBACK_REASON_LLM_FAILED
#   无可用模型   → degraded=True,  FALLBACK_REASON_NO_MODEL
#   内置评分回退 → degraded=True,  FALLBACK_REASON_BUILTIN
#   LLM 正常成功 → degraded=False, FALLBACK_REASON_NONE ("")
# 四态 record 结构键集恒等（同一 _build_ai_record 组装）。

def _llm_failure_record(ev, market_data, code="000001.SZ", name="平安银行"):
    """LLM 全部失败路径：只 mock 网络边界 requests.post"""
    with patch("ai_evaluator.requests.post", side_effect=RuntimeError("llm down")):
        return asyncio.run(ev.evaluate_stock(code, name, stock_data=market_data))


def _no_model_record(ev, market_data, code="000001.SZ", name="平安银行"):
    """无可用模型路径：把基线模型全部置 enabled=False（配置边界，不 mock 被测函数）"""
    baseline = ev.get_models()["vendors"]
    disabled = []
    for v in baseline:
        vv = dict(v)
        vv["models"] = [{**m, "enabled": False} for m in v["models"]]
        disabled.append(vv)
    ev.update_models({"vendors": disabled})
    return asyncio.run(ev.evaluate_stock(code, name, stock_data=market_data))


def _llm_ok_record(ev, market_data, code="000001.SZ", name="平安银行"):
    """LLM 正常成功路径：mock 网络边界的响应体（外部 LLM），其余全真跑"""
    payload = json.dumps({
        "total_score": 78, "level": "推荐", "level_color": "#85ce61",
        "dimensions": {"趋势强度": 80}, "analysis": {"strengths": [], "weaknesses": [],
                                                    "suggestions": []},
        "detailed_report": "测试评估结果",
    })
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = {"choices": [{"message": {"content": payload}}]}
    with patch("ai_evaluator.requests.post", return_value=resp):
        return asyncio.run(ev.evaluate_stock(code, name, stock_data=market_data))


def test_three_fields_matrix_four_states(isolated_data_dir, partial_market_data):
    """四态矩阵：degraded / fallback_reason 取值按裁定口径，data_gaps 同规则"""
    from ai_evaluator import AIEvaluator
    from ai_eval._eval_core import (FALLBACK_REASON_BUILTIN, FALLBACK_REASON_LLM_FAILED,
                                    FALLBACK_REASON_NO_MODEL, FALLBACK_REASON_NONE)
    ev = AIEvaluator()
    # 两种隔离：①同题缓存键是 code|strategy|日期，四态必须用不同股票代码，否则后几态命中缓存
    # 的短路分支（返回 from_cache 形状、无 degraded 三字段）；②_no_model_record 会禁用全部模型
    # 并持久化到隔离 DATA_DIR，故两条 LLM 态须先于它求值。
    llm_fail_row = ("LLM 全部失败", _llm_failure_record(ev, partial_market_data, code="000001.SZ"),
                    True, FALLBACK_REASON_LLM_FAILED)
    llm_ok_row = ("LLM 正常成功", _llm_ok_record(AIEvaluator(), partial_market_data, code="000002.SZ"),
                  False, FALLBACK_REASON_NONE)
    no_model_row = ("无可用模型", _no_model_record(AIEvaluator(), partial_market_data, code="000003.SZ"),
                    True, FALLBACK_REASON_NO_MODEL)
    builtin_row = ("内置评分回退",
                   ev.evaluate_stock_builtin("000004.SZ", "平安银行", partial_market_data),
                   True, FALLBACK_REASON_BUILTIN)
    rows = [llm_fail_row, no_model_row, builtin_row, llm_ok_row]
    assert len({r[3] for r in rows}) == 4, "四态的 fallback_reason 必须互不相同 (含空串档)"
    for label, rec, degraded, reason in rows:
        assert rec["degraded"] is degraded, (label, rec["degraded"])
        assert rec["fallback_reason"] == reason, (label, rec["fallback_reason"])
        assert rec["data_gaps"] == ["基本面数据", "最近交易日数据"], (label, rec["data_gaps"])
    # 四态结构键集恒等（同一组装入口产出，不靠各路径各自拼）
    keysets = [frozenset(r[1]) for r in rows]
    assert len(set(keysets)) == 1, "四态 record 结构键集不一致: %s" % [
        sorted(k) for k in set(keysets)]
    assert FALLBACK_REASON_NONE == "", "正常 LLM 评估的 fallback_reason 必须是空串"


def test_record_three_fields_on_llm_failure(isolated_data_dir, partial_market_data):
    """LLM 全部失败 → degraded / data_gaps / fallback_reason 三字段齐全"""
    from ai_evaluator import AIEvaluator
    from ai_eval._eval_core import FALLBACK_REASON_LLM_FAILED
    rec = _llm_failure_record(AIEvaluator(), partial_market_data)
    assert rec["degraded"] is True, "全部模型失败应标 degraded"
    assert rec["data_gaps"] == ["基本面数据", "最近交易日数据"], rec["data_gaps"]
    assert rec["fallback_reason"] == FALLBACK_REASON_LLM_FAILED, rec["fallback_reason"]
    assert rec["result"]["level"] == "评估失败"


def test_record_three_fields_on_no_model(isolated_data_dir, partial_market_data):
    """无可用模型 → 同一套三字段，fallback_reason 取无模型档"""
    from ai_evaluator import AIEvaluator
    from ai_eval._eval_core import FALLBACK_REASON_NO_MODEL
    rec = _no_model_record(AIEvaluator(), partial_market_data)
    assert rec["result"]["level"] == "无可用模型"
    assert rec["degraded"] is True
    assert rec["data_gaps"] == ["基本面数据", "最近交易日数据"]
    assert rec["fallback_reason"] == FALLBACK_REASON_NO_MODEL


def test_record_three_fields_on_builtin(isolated_data_dir, partial_market_data):
    """内置评分路径 → 同一套三字段齐全（degraded 如实标 True，原因是回退内置引擎）"""
    from ai_evaluator import AIEvaluator
    from ai_eval._eval_core import FALLBACK_REASON_BUILTIN
    rec = AIEvaluator().evaluate_stock_builtin("000001.SZ", "平安银行", partial_market_data)
    assert rec["degraded"] is True
    assert rec["data_gaps"] == ["基本面数据", "最近交易日数据"]
    assert rec["fallback_reason"] == FALLBACK_REASON_BUILTIN, rec["fallback_reason"]
    assert rec["fallback_reason"] == "LLM 不可用，回退内置评分引擎"
    assert rec["model_provider"].startswith("内置引擎")
    assert rec["result"]["level"] in ("强烈推荐", "推荐", "谨慎推荐", "中性", "观望")


def test_llm_success_record_fallback_reason_empty(isolated_data_dir, partial_market_data):
    """正常 LLM 评估：degraded=False / fallback_reason="" （三字段仍齐，值取空档）"""
    from ai_evaluator import AIEvaluator
    from ai_eval._eval_core import FALLBACK_REASON_NONE
    rec = _llm_ok_record(AIEvaluator(), partial_market_data)
    assert rec["degraded"] is False, "正常 LLM 评估不应标降级"
    assert rec["fallback_reason"] == FALLBACK_REASON_NONE == "", rec["fallback_reason"]
    assert rec["data_gaps"] == ["基本面数据", "最近交易日数据"]


# ─── 判据 ③：对拍 diff（LLM 失败 vs 内置评分）──────────────────

def test_parity_llm_failure_vs_builtin(isolated_data_dir, partial_market_data):
    """对拍 diff：两路径 record 结构一致，三字段里仅 fallback_reason 不同"""
    from ai_evaluator import AIEvaluator
    ev = AIEvaluator()
    llm_rec = _llm_failure_record(ev, partial_market_data)
    bi_rec = ev.evaluate_stock_builtin("000001.SZ", "平安银行", partial_market_data)

    assert set(llm_rec) == set(bi_rec), (
        "两路径 record 结构键集不一致: %s" % (set(llm_rec) ^ set(bi_rec)))
    assert set(llm_rec["result"]) == set(bi_rec["result"]), (
        "两路径 result 结构键集不一致: %s" % (set(llm_rec["result"]) ^ set(bi_rec["result"])))
    assert llm_rec["market_data_snapshot"] == bi_rec["market_data_snapshot"]

    diff = {k for k in ("degraded", "data_gaps", "fallback_reason")
            if llm_rec.get(k) != bi_rec.get(k)}
    assert diff == {"fallback_reason"}, f"降级三字段应只有 fallback_reason 不同, 实际: {diff}"
    assert llm_rec["fallback_reason"] and bi_rec["fallback_reason"]
    assert llm_rec["fallback_reason"] != bi_rec["fallback_reason"]


def test_parity_both_paths_on_full_data(isolated_data_dir):
    """对拍 diff（数据完整场景）：data_gaps 两路径同为 []，仍然只有 fallback_reason 不同"""
    from ai_evaluator import AIEvaluator
    full = {"has_kline": True, "has_fundamentals": True,
            "latest": {"close": 12.0, "pct_chg": 1.2, "date": "2026-12-18"},
            "pct_5d": 2.1, "pct_20d": 4.0, "rsi": 58.0, "ma_alignment": "多头排列",
            "price_range": {"close": 12.0, "max60": 13.0, "min60": 10.0}}
    ev = AIEvaluator()
    llm_rec = _llm_failure_record(ev, full)
    bi_rec = ev.evaluate_stock_builtin("000001.SZ", "平安银行", full)
    assert llm_rec["data_gaps"] == [] and bi_rec["data_gaps"] == []
    assert set(llm_rec) == set(bi_rec)
    diff = {k for k in ("degraded", "data_gaps", "fallback_reason")
            if llm_rec.get(k) != bi_rec.get(k)}
    assert diff == {"fallback_reason"}, diff


# ─── 降级口径单一来源（纯规则）─────────────────────────────

def test_fallback_reason_rules_single_source():
    """降级原因取值只有一处定义，且与 degraded 判定联动（纯函数）"""
    from ai_eval._eval_core import (AIEvalCoreMixin, FALLBACK_REASON_BUILTIN,
                                    FALLBACK_REASON_LLM_FAILED, FALLBACK_REASON_NO_MODEL)
    reasons = {FALLBACK_REASON_LLM_FAILED, FALLBACK_REASON_NO_MODEL, FALLBACK_REASON_BUILTIN}
    assert len(reasons) == 3 and all(reasons), "三档降级原因必须互不相同且非空"

    core = AIEvalCoreMixin
    assert core._build_fallback_reason({"level": "评估失败", "provider": "评估失败"}) \
        == FALLBACK_REASON_LLM_FAILED
    assert core._build_fallback_reason({"level": "无可用模型", "provider": "无"}) \
        == FALLBACK_REASON_NO_MODEL
    assert core._build_fallback_reason(
        {"level": "推荐", "provider": "内置引擎 (📡 Tushare 实时数据)"}) == FALLBACK_REASON_BUILTIN
    assert core._build_fallback_reason({"level": "推荐", "provider": "DeepSeek"}) == ""

    # degraded 判定与 fallback_reason 联动：有降级原因即降级
    assert core._is_degraded_result({"level": "推荐"}, "") is False
    assert core._is_degraded_result({"level": "评估失败"}, FALLBACK_REASON_LLM_FAILED) is True
    assert core._is_degraded_result({"level": "推荐"}, FALLBACK_REASON_BUILTIN) is True
