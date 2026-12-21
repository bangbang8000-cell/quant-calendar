# -*- coding: utf-8 -*-
"""FR-750-E01: 请求级 P95 门禁与慢路径清单（先红后绿）

判据来源:
  docs/PRD-7.50-7.57-存量打磨与体验深化.md §5.1 FR-750-E01 行
  docs/DEV&TEST-PLAN-7.50-7.57-存量打磨与体验深化.md §2 (TC-750-E-01 / TC-750-E-02)

口径声明（严禁冒充实测）:
  * 阈值均为「建议目标，待 POC 校准」，不是已实测达标值。
  * 当前 logs/app.log 与 logs/app.json.log 均无 [req] 行 —— CI 场景走内嵌
    SYNTHETIC fixture，仅用于验证门禁逻辑本身；来源在用例输出中显式标注，
    绝不冒充线上实测。
  * 一旦出现真实 [req] 行，门禁自动切换为真实值聚合（source=real:...）。
  * 历史轮转日志 (app.log.2026-12-*) 中 30s/48s 样本属已知存量慢路径项。
    根因未证实前本 FR 不改任何业务端点（属 7.51 FR-751-E03 phase 日志前置）。

铁律:
  * 不 mock 被测函数：解析 / 聚合 / P95 / 判定全部真跑；文件读取为真实 IO。
  * 负向验证: PERF_REQ_SLO_INJECT_9S=1 注入一条 9000ms 且无 degraded 的样本，
    主门禁用例 test_request_slo_gate 必须变红（"改坏即红"）。
  * 既有 tests/test_perf_hot_apis_611.py 的 7 项纯函数 800ms 门禁保持不动。
"""
import json
import math
import os
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import pytest

# ─── 阈值常量：单一来源。改这里必须同步 docs/PERF-BASELINE.md §6 ──────────
P95_LOCAL_READ_MS = 1000        # 纯本地读（建议目标，待 POC 校准）
P95_WARM_EXTERNAL_MS = 2000     # 含外部数据源 warm（建议目标，待 POC 校准）
HARD_SAMPLE_MS = 8000           # 单样本硬上限：超过且未标 degraded 即违规

SLOW_PATHS = (
    "/api/market/merrill-clock/correction",
    "/api/portfolio/network/preview",
    "/api/market/overview",
)

# 分层：correction 按"纯本地读"；preview / overview 含外部数据源 warm
PATH_PROFILE = {
    "/api/market/merrill-clock/correction": "local_read",
    "/api/portfolio/network/preview": "warm_external",
    "/api/market/overview": "warm_external",
}
PROFILE_LIMIT = {
    "local_read": P95_LOCAL_READ_MS,
    "warm_external": P95_WARM_EXTERNAL_MS,
}

ROOT = Path(__file__).resolve().parent.parent
REAL_LOGS = (ROOT / "logs" / "app.log", ROOT / "logs" / "app.json.log")
BASELINE_DOC = ROOT / "docs" / "PERF-BASELINE.md"

SYNTHETIC_SOURCE = "fixture:SYNTHETIC-warm-set(NOT-real-measurement)"
INJECT_TAG = "INJECTED-NEGATIVE-9000ms-no-degraded"
_INJECT_LINE = (
    "[req] trace=inject9s method=GET path=/api/market/overview "
    "status=200 time=9000ms ip=127.0.0.1"
)

_REQ_TOKEN = "[req]"
_KV_RE = re.compile(r"([A-Za-z_][\w.-]*)=([^\s]+)")
_DEGRADED_RE = re.compile(r"\bdegraded\s*=\s*(?:true|1|yes)\b", re.I)
_TIME_RE = re.compile(r"^(\d+(?:\.\d+)?)\s*(ms|s)?$", re.I)


@dataclass(frozen=True)
class ReqSample:
    path: str
    time_ms: float
    degraded: bool
    status: int
    raw: str


@dataclass
class SloReport:
    by_path: dict
    violations: list
    degraded_count: int
    degraded_p95: float


# ─── 被测函数（真跑，不 mock）─────────────────────────────────────────────
def _message_of(line):
    """兼容纯文本 [req] 行与结构化 app.json.log 的 JSON 行。"""
    s = (line or "").strip()
    if not s:
        return ""
    if s.startswith("{"):
        try:
            obj = json.loads(s)
            if isinstance(obj, dict):
                return str(obj.get("message", ""))
        except (ValueError, TypeError):
            pass
    return s


def parse_req_line(line):
    """解析一条 [req] 日志为 ReqSample；非 [req] 行返回 None。

    真实 [req] 行形如:
      [req] trace=xxx method=GET path=/api/... status=200 time=9632ms ip=127.0.0.1
    降级标记当前未写入 [req] 行；本解析器同时识别可选的 degraded=true 字段，
    "未标 degraded" 即 degraded=False（正是门禁要拦截的情形）。
    """
    msg = _message_of(line)
    if _REQ_TOKEN not in msg:
        return None
    tail = msg.split(_REQ_TOKEN, 1)[1]
    kv = {k: v for k, v in _KV_RE.findall(tail)}
    path = kv.get("path")
    t_raw = kv.get("time")
    if not path or not t_raw:
        return None
    m = _TIME_RE.match(t_raw)
    if not m:
        return None
    num = float(m.group(1))
    unit = (m.group(2) or "ms").lower()
    time_ms = num * (1000 if unit == "s" else 1)
    try:
        status = int(kv.get("status", "0"))
    except ValueError:
        status = 0
    return ReqSample(
        path=path,
        time_ms=time_ms,
        degraded=bool(_DEGRADED_RE.search(tail)),
        status=status,
        raw=msg.strip(),
    )


def parse_req_lines(lines):
    return [s for s in (parse_req_line(ln) for ln in lines) if s is not None]


def p95_ms(values):
    """nearest-rank P95：排序后取第 ceil(0.95*n) 个（小而确定，适配日志样本）。"""
    vals = sorted(float(v) for v in values)
    if not vals:
        return 0.0
    if len(vals) == 1:
        return vals[0]
    idx = max(0, math.ceil(0.95 * len(vals)) - 1)
    return vals[min(idx, len(vals) - 1)]


def split_profiles(samples):
    """分层：degraded 样本单列，不进入 warm 硬断言。"""
    return (
        [s for s in samples if not s.degraded],
        [s for s in samples if s.degraded],
    )


def evaluate_warm_slo(samples):
    """按 path 聚合 warm P95 并施加分层 SLO。

    规则:
      1) 每条纳入清单的 path: warm P95 <= PROFILE_LIMIT[profile]；
      2) 全局: warm 样本中不得出现 time > HARD_SAMPLE_MS（未标 degraded）；
      3) degraded 样本单列计数/ P95，不触发上面两条硬断言。
    """
    warm, degraded = split_profiles(samples)
    violations = []
    by_path = defaultdict(list)
    for s in warm:
        by_path[s.path].append(s.time_ms)

    report = {}
    for path, times in by_path.items():
        profile = PATH_PROFILE.get(path, "warm_external")
        limit = PROFILE_LIMIT[profile]
        p95 = p95_ms(times)
        report[path] = {
            "profile": profile,
            "limit_ms": limit,
            "p95_ms": p95,
            "count": len(times),
            "max_ms": max(times),
        }
        if p95 > limit:
            violations.append(
                "%s(%s) warm P95=%.0fms > %dms"
                % (path, profile, p95, limit)
            )

    # 全局硬上限：warm 样本中 time > HARD_SAMPLE_MS 且未标 degraded。
    for s in warm:
        if s.time_ms > HARD_SAMPLE_MS:
            violations.append(
                "%s time=%.0fms > %dms 且未标 degraded"
                % (s.path, s.time_ms, HARD_SAMPLE_MS)
            )

    return SloReport(
        by_path=dict(report),
        violations=violations,
        degraded_count=len(degraded),
        degraded_p95=p95_ms([s.time_ms for s in degraded]),
    )


def read_real_req_lines():
    """真实 IO：优先 logs/app.log，其次结构化 logs/app.json.log。"""
    for p in REAL_LOGS:
        if not p.is_file():
            continue
        try:
            raw_lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        lines = [ln for ln in raw_lines if _REQ_TOKEN in ln]
        if lines:
            return str(p.relative_to(ROOT)).replace("\\", "/"), lines
    return "", []


def effective_lines():
    source, lines = read_real_req_lines()
    if lines:
        return lines, "real:" + source
    return list(_FIXTURE_LINES), SYNTHETIC_SOURCE


def _mk_req(path, t_ms, degraded=False, trace="synt"):
    line = ("[req] trace=%s method=GET path=%s status=200 time=%sms ip=127.0.0.1"
            % (trace, path, t_ms))
    if degraded:
        line += " degraded=true"
    return line


# SYNTHETIC warm 样本集：三条慢路径各 12 条，P95(nearest-rank)=最大值，均低于各自阈值；
# 另附 1 条 degraded=true 的 9000ms 样本，用于验证分层单列（非实测）。
_FIXTURE_LINES = tuple(
    [_mk_req(SLOW_PATHS[0], t, trace="synt-c")
     for t in (120, 150, 180, 200, 220, 250, 280, 300, 350, 400, 450, 500)]
    + [_mk_req(SLOW_PATHS[1], t, trace="synt-p")
       for t in (600, 650, 700, 750, 800, 900, 1000, 1100, 1200, 1400, 1600, 1800)]
    + [_mk_req(SLOW_PATHS[2], t, trace="synt-o")
       for t in (700, 750, 800, 850, 900, 950, 1000, 1100, 1200, 1400, 1600, 1900)]
    + [_mk_req(SLOW_PATHS[2], 9000, degraded=True, trace="synt-deg")]
)


@pytest.fixture
def gated_samples():
    lines, source = effective_lines()
    samples = parse_req_lines(lines)
    if os.getenv("PERF_REQ_SLO_INJECT_9S") == "1":
        samples.append(parse_req_line(_INJECT_LINE))
        source += " + " + INJECT_TAG
    return samples, source


# ─── 解析 / 数学 ───────────────────────────────────────────────────────────
def test_parse_req_line_extracts_fields():
    s = parse_req_line(_mk_req(SLOW_PATHS[0], 9632, trace="u"))
    assert s is not None
    assert s.path == SLOW_PATHS[0]
    assert s.time_ms == 9632
    assert s.status == 200
    assert s.degraded is False  # 真实 [req] 不带该字段 = 未标 degraded
    dg = parse_req_line(_mk_req(SLOW_PATHS[0], 9632, degraded=True, trace="u"))
    assert dg is not None and dg.degraded is True
    assert parse_req_line("not a req line") is None


def test_parse_json_log_message():
    obj = {"message": _mk_req(SLOW_PATHS[2], 38161, trace="j")}
    s = parse_req_line(json.dumps(obj, ensure_ascii=False))
    assert s is not None and s.path == SLOW_PATHS[2] and s.time_ms == 38161


def test_p95_ms_nearest_rank():
    assert p95_ms([1, 2, 3, 4]) == 4
    assert p95_ms([100, 200]) == 200
    assert p95_ms([500]) == 500
    assert p95_ms([]) == 0


# ─── 分层 SLO 判定（负向用例在此）────────────────────────────────────────
def test_degraded_slow_sample_is_limited_separately():
    dg = parse_req_line(_mk_req(SLOW_PATHS[2], 9000, degraded=True, trace="dg"))
    warm, degraded = split_profiles([dg])
    assert warm == [] and len(degraded) == 1
    rep = evaluate_warm_slo([dg])
    assert rep.degraded_count == 1, "degraded 样本须被强制标记并单列"
    assert not rep.violations, "标 degraded 的慢样本不应触发 warm 硬断言"


def test_gate_rejects_9s_without_degraded():
    """TC-750-E-02 负向自检：9s 无 degraded 样本必须被判违规（改坏即红）。"""
    bad = parse_req_lines(_FIXTURE_LINES) + [parse_req_line(_INJECT_LINE)]
    rep = evaluate_warm_slo(bad)
    assert rep.violations, "9s 且未标 degraded 的样本必须让门禁变红"


def test_gate_accepts_synthetic_warm_fixture():
    rep = evaluate_warm_slo(parse_req_lines(_FIXTURE_LINES))
    assert not rep.violations, "SYNTHETIC warm 样本集应通过门禁: %s" % rep.violations
    assert set(rep.by_path) == set(SLOW_PATHS)


def test_request_slo_gate(gated_samples):
    """主门禁：有真实 [req] 用真实值；无则 SYNTHETIC。注入 9s 时本用例必须红。"""
    samples, source = gated_samples
    rep = evaluate_warm_slo(samples)
    assert not rep.violations, "[%s] 请求级 warm 门禁红: %s" % (source, rep.violations)


# ─── 清单 / 来源 / 文档同步 ────────────────────────────────────────────────
def test_slow_paths_registered():
    for p in SLOW_PATHS:
        assert p in PATH_PROFILE, "慢路径未纳入分层清单: %s" % p
        assert PATH_PROFILE[p] in PROFILE_LIMIT
    assert PROFILE_LIMIT["local_read"] == P95_LOCAL_READ_MS
    assert PROFILE_LIMIT["warm_external"] == P95_WARM_EXTERNAL_MS


def test_sample_source_explicitly_labeled(gated_samples):
    _, source = gated_samples
    assert source.startswith(("real:", "fixture:")), source
    if source.startswith("fixture:"):
        assert "SYNTHETIC" in source and "NOT-real-measurement" in source


def test_real_log_aggregation_shape():
    """真实 [req] 日志按 path 聚合 P95 必须真跑。

    优先当前 app.log / app.json.log；若无 [req] 行，回退历史轮转日志做清单取证，
    来源显式标注 "rotated historical"，只证明聚合链路可用，不冒充当前实测达标。
    """
    # v7.56 (FR-756-I01): read_real_req_lines() 返回 (source, lines) —— 旧版解包写反，
    # 导致真日志里只要出现 1 行 [req]，「有 [req] 行却解析不出样本」必红。
    source, lines = read_real_req_lines()
    if not lines:
        for p in sorted(ROOT.glob("logs/app.log.*"), reverse=True):
            try:
                raw_lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                continue
            lines = [ln for ln in raw_lines if _REQ_TOKEN in ln]
            if lines:
                source = "real:%s(rotated historical, NOT current)" % p.name
                break
    samples = parse_req_lines(lines)
    agg = defaultdict(list)
    for s in samples:
        agg[s.path].append(s.time_ms)
    result = {p: p95_ms(v) for p, v in agg.items()}
    assert all(v >= 0 for v in result.values())
    if lines:
        assert samples, "有 [req] 行却解析不出样本"
        slow_p95 = {p: result[p] for p in SLOW_PATHS if p in result}
        print("[real-log] source=%s samples=%d paths=%d slow_paths_p95=%s"
              % (source, len(samples), len(result), slow_p95))
    else:
        print("[real-log] 无任何 [req] 日志；不伪造实测值，门禁逻辑由 SYNTHETIC fixture 覆盖")


def test_real_log_aggregation_with_single_req_line(tmp_path, monkeypatch):
    """v7.56 (FR-756-I01) 回归：真日志里出现 [req] 行时聚合链路必须可用。

    背景缺陷：read_real_req_lines() 返回 (source, lines)，旧版 test_real_log_aggregation_shape
    把解包写反 (lines, source = ...) —— 无 [req] 行时走 rotated 兜底侥幸通过，
    一旦 logs/app.log(.json.log) 真出现 1 行 [req] 就必红（"有 [req] 行却解析不出样本"）。
    此处用 tmp 目录注入 1 行 [req]（不写仓库 logs/），钉死返回顺序 + 可解析性。
    """
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    (log_dir / "app.log").write_text(_mk_req(SLOW_PATHS[0], 320, trace="tmp756") + "\n",
                                     encoding="utf-8")
    monkeypatch.setitem(globals(), "ROOT", tmp_path)
    monkeypatch.setitem(globals(), "REAL_LOGS", (log_dir / "app.log",))

    source, lines = read_real_req_lines()
    assert isinstance(source, str) and source == "logs/app.log", source
    assert isinstance(lines, list) and len(lines) == 1, lines
    samples = parse_req_lines(lines)
    assert samples, "有 [req] 行却解析不出样本（解包顺序写反会复现本断言失败）"
    assert samples[0].path == SLOW_PATHS[0] and samples[0].time_ms == 320
    # 聚合链路同一条真跑路径
    agg = defaultdict(list)
    for s in samples:
        agg[s.path].append(s.time_ms)
    assert {p: p95_ms(v) for p, v in agg.items()} == {SLOW_PATHS[0]: 320.0}

    # 端到端：在同一 tmp 日志环境下复跑既有用例本体 —— 解包方向写反时此处必红
    test_real_log_aggregation_shape()


def test_thresholds_sync_with_baseline():
    """阈值常量单一来源：改测试常量不同步文档，本用例即红。"""
    doc = BASELINE_DOC.read_text(encoding="utf-8")
    for token in (str(P95_LOCAL_READ_MS), str(P95_WARM_EXTERNAL_MS), str(HARD_SAMPLE_MS)):
        assert token in doc, "PERF-BASELINE.md 未同步阈值 %sms" % token
    for p in SLOW_PATHS:
        assert p in doc, "PERF-BASELINE.md 慢路径清单缺失: %s" % p
