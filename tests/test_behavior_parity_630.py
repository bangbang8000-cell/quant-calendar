# -*- coding: utf-8 -*-
"""6.3.0 (T-6.3.0.1): 结构分治行为对拍门禁

结构分治（前端页面按视图/状态/取数三段拆分、后端大模块按职责拆分）不承载功能变更，
因此拆分前先把「拆分前的行为」固化为黄金快照，拆分后逐项复核：

- 前端组件公开面 — 注册名 / 模板指纹 / 样式类清单 / 图标 / 插值键 / 指令 / setup 返回键
- 后端聚合类公开面 — AIEvaluator / Scheduler / DataSourceManager 的方法名集合
- 后端原导入路径公开面 — 拆分后必须仍能从原路径取到同样的公开名
- 状态域注册表模块对拍 — Node 侧加载 state-registry-core.js，比对关键输出

黄金快照重建：设置环境变量 ``QC_PARITY_REGEN=1`` 后再跑本文件（仅在拆分前有意重建时使用）。
"""
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import behavior_parity as bp  # noqa: E402

REGEN = os.environ.get("QC_PARITY_REGEN") == "1"

# v7.52 FR-752-A04: 新增组件登记清单（初始为空；7.51 WaitFeedback 为存量豁免）
ALLOWLIST_PATH = os.path.join(bp.GOLDEN_DIR, "component_allowlist.json")
COMPONENTS_GOLDEN = "frontend_components_630"
_COMP_REG = re.compile(r"window\.__quantComponents\.([A-Za-z_$][\w$]*)\s*=\s*\{")


def _load_component_allowlist(path=ALLOWLIST_PATH):
    """读取新增组件登记清单；缺文件按空清单处理（初始状态）"""
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    assert isinstance(data, dict), "component_allowlist.json 必须是 {注册名: {reason: ...}} 对象"
    return data


def _grouped_fingerprint_diffs(golden, current):
    """按新增/删除/漂移分组比对指纹；REGEN 输出与常规失败信息共用同一份逻辑"""
    added = sorted(set(current) - set(golden))
    removed = sorted(set(golden) - set(current))
    drifted = []
    for key in sorted(set(golden) & set(current)):
        exp, act = golden[key], current[key]
        if exp != act:
            fields = [f for f in sorted(set(exp) | set(act)) if exp.get(f) != act.get(f)]
            drifted.append("%s -> %s" % (key, ", ".join(fields)))
    return {"added": added, "removed": removed, "drifted": drifted}


def _print_grouped_diffs(diff):
    print("[QC_PARITY_REGEN] 分组 diff: 新增=%s | 删除=%s | 漂移=%s" % (
        diff["added"] or "无", diff["removed"] or "无", diff["drifted"] or "无"))


def _assert_registered_additions(current, golden=None, allowlist=None):
    """current-golden 非空默认失败；仅 allowlist 中带非空 reason 的新增组件放行"""
    golden = golden if golden is not None else bp.load_golden(COMPONENTS_GOLDEN)
    allowlist = allowlist if allowlist is not None else _load_component_allowlist()
    unregistered = []
    for name in sorted(set(current) - set(golden)):
        entry = allowlist.get(name)
        if not isinstance(entry, dict) or not str(entry.get("reason", "")).strip():
            unregistered.append(name)
    assert not unregistered, (
        "新增组件未登记（tests/parity_golden/component_allowlist.json 需附 reason）: %s"
        % unregistered)


def _git_changed_files(repo=None, staged=True):
    cwd = repo or bp.BASE
    if not shutil.which("git"):
        return []
    if staged:
        cmd = ["git", "diff", "--cached", "--name-only"]
    else:
        cmd = ["git", "diff", "--name-only", "HEAD^", "HEAD"]
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if proc.returncode != 0:
        return []
    return [line.strip().replace("\\", "/") for line in proc.stdout.splitlines() if line.strip()]


def _allowlist_and_existing_template_overlap(repo=None):
    """禁止同一提交同时更新 allowlist 与已有组件模板（暂存区 + 最近一次提交）"""
    changed = set(_git_changed_files(repo, staged=True)) | set(_git_changed_files(repo, staged=False))
    allowlist_changed = any(p.endswith("tests/parity_golden/component_allowlist.json") for p in changed)
    if not allowlist_changed:
        return []
    golden = bp.load_golden(COMPONENTS_GOLDEN)
    overlap = []
    for rel in sorted(changed):
        if not (rel.startswith("frontend/") and rel.endswith(".js")):
            continue
        full = os.path.join(repo or bp.BASE, rel.replace("/", os.sep))
        if not os.path.isfile(full):
            continue
        with open(full, encoding="utf-8", errors="ignore") as f:
            text = f.read()
        match = _COMP_REG.search(text)
        if match and match.group(1) in golden:
            overlap.append(rel)
    return overlap


# 本批（6.3.0）拆分对象：后端三个大模块 + 其聚合类
SPLIT_MODULES = ["ai_eval._eval", "scheduler._core", "data_sources._manager"]
AGGREGATE_CLASSES = [
    "ai_eval.AIEvaluator",
    "scheduler.Scheduler",
    "data_sources._manager.DataSourceManager",
]

# 状态域注册表：复用 6.1.7 用例语义，改为模块对拍形式（拆分 state-registry-core.js 时直接受守）
STATE_REGISTRY_JS = os.path.join(bp.FRONTEND, "js", "state-registry-core.js")
REGISTRY_CASES = [
    ("define_attach_get",
     "const r = SR.createStateRegistry();"
     "r.defineDomain('theme', ['hue', 'mode']);"
     "let hue = { value: 45 }, mode = { value: 'light' };"
     "r.attach('theme', 'hue', hue); r.attach('theme', 'mode', mode);"
     "return [r.has('theme','hue'), r.get('theme','mode'), r.domains(), r.attachedCount()];"),
    ("duplicate_domain_rejected",
     "const r = SR.createStateRegistry();"
     "r.defineDomain('theme', ['hue']);"
     "let err = '';"
     "try { r.defineDomain('theme', ['x']); } catch (e) { err = e.message; }"
     "return err;"),
    ("cross_domain_duplicate_key_rejected",
     "const r = SR.createStateRegistry();"
     "r.defineDomain('theme', ['hue']);"
     "let err = '';"
     "try { r.defineDomain('auth', ['hue']); } catch (e) { err = e.message; }"
     "return err;"),
    ("attach_unknown_domain_rejected",
     "const r = SR.createStateRegistry();"
     "let err = '';"
     "try { r.attach('nope', 'k', { value: 1 }); } catch (e) { err = e.message; }"
     "return err;"),
    ("attach_undeclared_key_rejected",
     "const r = SR.createStateRegistry();"
     "r.defineDomain('theme', ['hue']);"
     "let err = '';"
     "try { r.attach('theme', 'nope', { value: 1 }); } catch (e) { err = e.message; }"
     "return err;"),
    ("snapshot_restore_parity",
     "const r = SR.createStateRegistry();"
     "r.defineDomain('page', ['loading', 'date']);"
     "let loading = { value: false }, date = { value: '2026-09-21' };"
     "r.attach('page', 'loading', loading); r.attach('page', 'date', date);"
     "const snap = r.snapshot('page');"
     "loading.value = true; date.value = '2026-09-22';"
     "r.restore('page', snap);"
     "return [loading.value, date.value, r.get('page', 'loading')];"),
]


def _run_registry_case(script):
    return bp.node_run(STATE_REGISTRY_JS, "const SR = M;\n" + script)


# ─── 基座自测：归一化 / 捕获 / 差异报告 ───────────────────────

def test_normalize_orders_sets_and_dicts():
    value = {"b": {3, 1, 2}, "a": (1, 2), "c": None}
    assert bp.normalize(value) == {"a": [1, 2], "b": [1, 2, 3], "c": None}


def test_normalize_keeps_scalars_intact():
    assert bp.normalize([0, 1.5, True, "x", None]) == [0, 1.5, True, "x", None]


def test_capture_records_exception_type_without_raising():
    def boom(x):
        if x < 0:
            raise ValueError("负值")
        return x * 2

    record = bp.capture(boom, [2, -1, 3])
    assert [item["ok"] for item in record] == [True, False, True]
    assert record[0]["out"] == 4
    assert record[1]["error"] == "ValueError"
    assert bp.capture(boom, [-1, 2]) != record, "顺序不同的用例不应视为同一份记录"


def test_diff_report_empty_when_identical():
    record = bp.capture(lambda x: x + 1, [1, 2, 3])
    assert bp.diff_report(record, record) == []


def test_diff_report_points_at_first_differing_item():
    expected = bp.capture(lambda x: x + 1, [1, 2, 3])
    actual = bp.capture(lambda x: x + 2, [1, 2, 3])
    diff = bp.diff_report(expected, actual)
    assert diff, "不同实现应产生差异"
    assert "第 0 项" in diff[0]
    with pytest.raises(AssertionError):
        bp.assert_parity("自测", expected, actual)


# ─── 模板引用解析（结构分治后模板搬移到片段模块） ─────────────

def test_template_resolver_joins_module_const_parts():
    """片段常量按 + 顺序拼接，注册处的引用解析回原模板字符串"""
    texts = {
        "a.js": ("window.__quantModules.demo = window.__quantModules.demo || {};\n"
                 "window.__quantModules.demo.head = `<div>`;\n"),
        "b.js": ("window.__quantModules.demo = window.__quantModules.demo || {};\n"
                 "window.__quantModules.demo.body = `<p>{{ x }}</p>`;\n"
                 "window.__quantModules.demo.view = window.__quantModules.demo.head"
                 " + window.__quantModules.demo.body;\n"),
        "c.js": ("window.__quantComponents.Demo = {\n  name: 'qc-demo',\n"
                 "  template: window.__quantModules.demo.view,\n"
                 "  setup() { return { x: 1 }; }\n};\n"),
    }
    resolver = bp.TemplateResolver(texts)
    assert resolver.resolve("window.__quantModules.demo.view", "c.js") == "<div><p>{{ x }}</p>"
    fp = bp.js_component_fingerprint(texts["c.js"], resolver, "c.js")
    assert fp["template_len"] == len("<div><p>{{ x }}</p>")
    assert fp["setup_keys"] == ["x"]


def test_template_resolver_handles_semicolon_inside_fragment():
    """片段常量内含分号（内联 style / 箭头函数体）时，表达式不得被截断"""
    texts = {"a.js": ('window.__quantModules.d.part = `<div style="a:b">x; y;</div>`;\n')}
    assert bp.TemplateResolver(texts).resolve(
        "window.__quantModules.d.part", "a.js") == '<div style="a:b">x; y;</div>'


def test_template_resolver_falls_back_when_reference_unresolved():
    """引用解析不到时退回原行为（无字面量 → 模板为空），不误判为已解析"""
    src = ("window.__quantComponents.Demo = {\n  name: 'qc-demo',\n"
           "  template: UNKNOWN_VIEW,\n  setup() { return {}; }\n};\n")
    fp = bp.js_component_fingerprint(src, bp.TemplateResolver({}), "x.js")
    assert fp["template_len"] == 0
    assert fp["template_sha"] == ""


def test_template_resolver_keeps_identifier_lookup_in_own_file():
    """同名常量跨文件不误解析；同文件顶层常量可解析"""
    texts = {"a.js": "const VIEW = `x`;\n",
             "b.js": "window.__quantComponents.D = { template: VIEW };\n"}
    assert bp.TemplateResolver(texts).resolve("VIEW", "b.js") is None
    assert bp.TemplateResolver({"c.js": "const V = `y`;\n"}).resolve("V", "c.js") == "y"


# ─── 前端组件公开面（拆分不改视图与公开面） ───────────────────

def test_frontend_component_fingerprints_unchanged():
    current = bp.js_component_fingerprints()
    golden = bp.load_golden(COMPONENTS_GOLDEN)
    diff = _grouped_fingerprint_diffs(golden, current)
    if REGEN:
        _print_grouped_diffs(diff)
        bp.save_golden(COMPONENTS_GOLDEN, current)

    _assert_registered_additions(current, golden, _load_component_allowlist())
    assert not diff["removed"], "组件丢失（拆分不得改变注册名）: %s" % diff["removed"]
    assert not diff["drifted"], "组件公开面与拆分前不一致:\n" + "\n".join(diff["drifted"])


def test_frontend_fingerprint_sees_registration_name():
    """指纹以注册名为键，模板搬移到 other-path/index.js 后仍可命中"""
    fps = bp.js_component_fingerprints()
    assert "SystemPage" in fps and fps["SystemPage"]["name"] == "qc-system-page"
    assert "ResearchPage" in fps and fps["ResearchPage"]["name"] == "qc-research-page"


# ─── 后端聚合类与导入面 ───────────────────────────────────────

def _collect_backend_surfaces():
    return {
        "aggregate": {name: bp.py_class_surface(name) for name in AGGREGATE_CLASSES},
        "import_surface": {mod: bp.py_import_surface(mod) for mod in SPLIT_MODULES},
    }


@pytest.fixture(scope="module")
def backend_surfaces():
    current = _collect_backend_surfaces()
    if REGEN:
        bp.save_golden("backend_surfaces_630", current)
    return bp.load_golden("backend_surfaces_630"), current


def test_backend_aggregate_class_surface_unchanged(backend_surfaces):
    golden, current = backend_surfaces
    for name in AGGREGATE_CLASSES:
        lost = sorted(set(golden["aggregate"][name]) - set(current["aggregate"][name]))
        assert not lost, "%s 拆分后丢失方法: %s" % (name, lost)


def test_backend_original_import_path_still_exposes_names(backend_surfaces):
    """薄再导出：原导入路径的公开名不得减少"""
    golden, current = backend_surfaces
    for mod in SPLIT_MODULES:
        lost = sorted(set(golden["import_surface"][mod]) - set(current["import_surface"][mod]))
        assert not lost, "%s 原导入路径丢失公开名: %s（拆分后需保留薄再导出）" % (mod, lost)


# ─── 状态域注册表模块对拍（Node 侧） ──────────────────────────

@pytest.mark.skipif(bp.NEEDS_NODE, reason="node 不可用")
def test_state_registry_module_parity():
    current = {label: _run_registry_case(script) for label, script in REGISTRY_CASES}
    if REGEN:
        bp.save_golden("state_registry_cases_630", current)
    golden = bp.load_golden("state_registry_cases_630")
    for label in golden:
        assert current[label] == golden[label], "模块对拍不一致 [%s]: 期望 %s 实际 %s" % (
            label, golden[label], current[label])


@pytest.mark.skipif(bp.NEEDS_NODE, reason="node 不可用")
def test_node_run_reports_failure():
    """基座在 Node 侧报错时必须失败而非静默返回空结果"""
    with pytest.raises(AssertionError):
        bp.node_run(STATE_REGISTRY_JS, "throw new Error('boom');")


# ─── v7.52 FR-752-A01 / A04 架构护栏（先红后绿） ───────────────

# v7.52 起 allowlist 只降不升：WaitFeedback 为 7.51 存量豁免，不得继续膨胀
ALLOWLIST_MAX_ENTRIES = 1


def _require_fr752(name, fr):
    """先红阶段：实现缺失时给出可执行判据级别的失败信息（不 mock 被测门禁）"""
    assert name in globals(), "FR-%s 未实现: 缺少 %s" % (fr, name)
    return globals()[name]


def _fixture_component(missing=True):
    returned = "" if missing else "missingVar: 1, "
    return (
        "window.__quantComponents.FixtureMissing = {\n"
        "  name: 'qc-fixture-missing',\n"
        "  setup() { return { %sok: 1 }; },\n"
        "  template: `<div>{{ missingVar }}</div>`,\n"
        "};\n" % returned
    )


@pytest.mark.skipif(bp.NEEDS_NODE, reason="node 不可用")
def test_fr752_a01_exposure_gate_red_then_green(tmp_path):
    """TC-752-A-01: 模板引用 missingVar 未 return → 红；return 后 → 绿"""
    script = os.path.join(bp.FRONTEND, "scripts", "check-setup-exposure.js")
    assert os.path.isfile(script), "FR-752-A01 未实现: 缺少 check-setup-exposure.js"
    fixture = tmp_path / "FixtureMissing.js"
    fixture.write_text(_fixture_component(missing=True), encoding="utf-8")
    bad = subprocess.run(["node", script, "--fixture", str(fixture)],
                         cwd=bp.BASE, capture_output=True, text=True, timeout=60)
    assert bad.returncode == 1, "注入 missingVar 后门禁必须退出 1（实际 %s）\n%s" % (
        bad.returncode, bad.stdout + bad.stderr)
    assert "missingVar" in bad.stdout + bad.stderr
    fixture.write_text(_fixture_component(missing=False), encoding="utf-8")
    good = subprocess.run(["node", script, "--fixture", str(fixture)],
                          cwd=bp.BASE, capture_output=True, text=True, timeout=60)
    assert good.returncode == 0, "移除差集后门禁必须全绿\n%s" % (good.stdout + good.stderr)


@pytest.mark.skipif(bp.NEEDS_NODE, reason="node 不可用")
def test_fr752_a01_discovery_matches_fingerprints_and_templates_green():
    """TC-752-A-02: 自动发现集合 == behavior_parity 实时集合；模板编译 failed=0"""
    script = os.path.join(bp.FRONTEND, "scripts", "check-setup-exposure.js")
    assert os.path.isfile(script), "FR-752-A01 未实现: 缺少 check-setup-exposure.js"
    proc = subprocess.run(["node", script, "--json"], cwd=bp.BASE,
                          capture_output=True, text=True, timeout=90)
    assert proc.returncode == 0, "当前源码应 WARN 不 FAIL: %s" % (proc.stdout + proc.stderr)
    manifest = json.loads(proc.stdout)
    current = bp.js_component_fingerprints()
    discovered = {c["name"] for c in manifest["components"]}
    assert discovered == set(current), "自动发现与指纹采集必须同源"
    assert manifest["count"] == len(current) >= 41
    assert manifest["legacy_count"] == len(bp.load_golden("frontend_components_630"))
    tpl = subprocess.run(["node", os.path.join(bp.FRONTEND, "scripts", "check-templates.js")],
                         cwd=bp.BASE, capture_output=True, text=True, timeout=90)
    assert "failed=0" in tpl.stdout, "check-templates.js 必须保持 failed=0"
    # A01 同源断言同时守住 allowlist 纪律：reason 非空、条目数只降不升
    entries = _load_component_allowlist()
    assert len(entries) <= ALLOWLIST_MAX_ENTRIES
    assert all(isinstance(v, dict) and str(v.get("reason", "")).strip()
               for v in entries.values()), "allowlist 每条必须有非空 reason"


def test_fr752_a04_new_components_require_allowlist_reason():
    """TC-752-A-07: current-golden 非空默认红，除非 allowlist 有非空 reason"""
    assert_fn = _require_fr752("_assert_registered_additions", "752-A04")
    load_fn = _require_fr752("_load_component_allowlist", "752-A04")
    current = bp.js_component_fingerprints()
    assert_fn(current, bp.load_golden("frontend_components_630"), load_fn())


def test_fr752_a04_allowlist_entries_monotonic():
    """存量豁免条目数只降不升，且每条必须有 reason"""
    load_fn = _require_fr752("_load_component_allowlist", "752-A04")
    entries = load_fn()
    assert len(entries) <= ALLOWLIST_MAX_ENTRIES, "allowlist 只降不升: %d > %d" % (
        len(entries), ALLOWLIST_MAX_ENTRIES)
    for name, item in entries.items():
        assert isinstance(item, dict) and str(item.get("reason", "")).strip(), (
            "allowlist[%s] 缺少非空 reason" % name)
    if not REGEN:
        # REGEN 会把新增组件一并写入 golden，此时豁免位暂时与 golden 重叠属预期
        golden = bp.load_golden("frontend_components_630")
        assert not (set(entries) & set(golden)), "golden 已有组件不得占用 allowlist 豁免位"


def test_fr752_a04_regen_grouped_diff():
    """TC-752-A-07: REGEN 输出必须按新增/删除/漂移分组"""
    grouped_fn = _require_fr752("_grouped_fingerprint_diffs", "752-A04")
    golden = {"Keep": {"v": 1}, "Gone": {"v": 1}, "Drift": {"v": 1}}
    current = {"Keep": {"v": 1}, "Drift": {"v": 2}, "Fresh": {"v": 1}}
    diff = grouped_fn(golden, current)
    assert diff["added"] == ["Fresh"]
    assert diff["removed"] == ["Gone"]
    assert diff["drifted"] == ["Drift -> v"]


def test_fr752_a04_unregistered_component_is_red(tmp_path):
    """TC-752-A-07: 新增未登记组件必须红；登记 reason 后放行（真实指纹采集，不 mock）"""
    src = tmp_path / "GhostPanel.js"
    src.write_text(
        "window.__quantComponents.GhostPanel = {\n"
        "  name: 'qc-ghost',\n"
        "  setup() { return { ok: 1 }; },\n"
        "  template: `<div>{{ ok }}</div>`,\n};\n", encoding="utf-8")
    current = bp.js_component_fingerprints(str(tmp_path))
    assert "GhostPanel" in current
    golden = bp.load_golden(COMPONENTS_GOLDEN)
    with pytest.raises(AssertionError) as exc:
        _assert_registered_additions(current, golden, {})
    assert "GhostPanel" in str(exc.value)
    _assert_registered_additions(current, golden, {"GhostPanel": {"reason": "fixture 已登记"}})


@pytest.mark.skipif(not shutil.which("git"), reason="git 不可用")
def test_fr752_a04_allowlist_and_existing_template_not_same_change(tmp_path):
    """TC-752-A-07: allowlist 与已有组件模板同提交必须红（暂存区 + HEAD 双重检查）"""
    repo = str(tmp_path)
    allow = tmp_path / "tests" / "parity_golden" / "component_allowlist.json"
    allow.parent.mkdir(parents=True)
    comp = tmp_path / "frontend" / "js" / "components" / "existing.js"
    comp.parent.mkdir(parents=True)
    allow.write_text("{}\n", encoding="utf-8")
    comp.write_text(
        "window.__quantComponents.StatePanel = { template: '<div></div>' };\n", encoding="utf-8")
    env = ["git", "-c", "user.email=gate@example.invalid", "-c", "user.name=gate"]
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "init"]):
        subprocess.run(env + args, cwd=repo, capture_output=True, check=True)
    allow.write_text('{"GhostPanel": {"reason": "fixture"}}\n', encoding="utf-8")
    comp.write_text("window.__quantComponents.StatePanel = { template: '<div>x</div>' };\n",
                    encoding="utf-8")
    subprocess.run(env + ["add", "-A"], cwd=repo, capture_output=True, check=True)
    assert _allowlist_and_existing_template_overlap(repo) == [
        "frontend/js/components/existing.js"]
    subprocess.run(env + ["commit", "-qm", "both"], cwd=repo, capture_output=True, check=True)
    assert _allowlist_and_existing_template_overlap(repo) == [
        "frontend/js/components/existing.js"]
    assert _allowlist_and_existing_template_overlap() == [], "当前工作区不应同提交改动两者"