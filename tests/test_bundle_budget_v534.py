# -*- coding: utf-8 -*-
"""V5.3.0 (T-5.3.4.1 / FR-5.3.4.1): 前端源码体积预算门禁

原口径为「零构建架构下 frontend/js 全量源码」。v4.3+ 改为 Vite 构建、v7.18 起 5 个域
按需 import 后，该口径已与首屏实际下载脱节（懒加载域源码不进首屏 chunk）。
现行两层门禁：
  1) 本文件：首屏静态 import 闭包 ≤ 1.4MB；app-logic.js ≤ 104KB；
  2) scripts/report_bundle_size.py：dist 总量 / 首屏 chunk / Element Plus（真正用户侧体积）。
"""
import io
import json
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS_DIR = os.path.join(BASE, "frontend", "js")

# 预算 (字节): 主逻辑文件 ≤ 96KB; 源码 JS 总量 ≤ 1.3MB (当前 ~1.13MB, 含按需组件/locales)
# V6.2 并入主线 v5.4.3 后 app-logic.js ~86KB (超出 V5.3.0 设定的 80KB);
# V6.3 (PRD-6.3 F4) 导航形态状态层接入 +2.6KB → ~88.7KB; 预算上调至 96KB 保留 ~8% 余量
# V6.10 (D): 实测 app-logic.js 100,752B 已超 96KB 预算 (既有超支, 非配色专项引入);
# 按实测 + ~7% 余量校订为 104KB。
# 6.1.5 (E1): 6.1.1-6.1.5 新增核心工具模块 (undo-core/form-memory/session-restore/
# install-prompt/batch-add/context-menu/request-core) 推高总量至 ~1.37MB;
# 总量预算校订为 1.4MB 并保留 ~4% 余量 (门禁继续有效, 防无节制膨胀)。
# 6.3.1 (T-6.3.1.5): i18n 收敛 — 51 个新文案键 × 5 语 (zh-CN/en/ja/ko/zh-TW)
# 净增 ~19KB, 总量触及 1.4MB 上限; 按实测 1,439,122B + ~3% 余量校订为 1.45MB。
# 6.4.2/6.4.3 (FR-644~648): 新增 event-track / error-map / perf-core / perf-observer
# 四个核心模块 (~40KB), 实测 1,523,359B; 按实测 + ~4% 余量校订为 1.55MB。
# 7.1/7.2 (B5.5/B6.5): 短线概览新增「行业强度矩阵」与「情绪脉冲屏」两张数据密集卡
# (~13KB: 20 列模板 + 4 组指标 + 两个逻辑域)。已先做模板压缩/复用宿主格式化函数/去重注释,
# 仍超 1.55MB 4.6KB; 实测 1,591,850B, 按实测 + ~3.6% 余量校订为 1.60MB。
# ⚠️ 这是最后一次上调: v7.3 起若再增长, 必须先把短线卡片拆成按需组件(懒加载)再谈预算。
# v7.11 (FR-7.11 前端收口) 例外说明 —— 本次为「一次性功能补齐」而非自然增长:
#   v7.5~v7.10 六个域后端已交付但前端零入口(C1 曾恒 1/7), 本版补齐 6 个面板
#   (timing-radar/pattern-lab/marketplace/param-lock/exec-plans/stock-report) + 共用件,
#   源码净增 63.5KB, 实测 1,666,758B。构建产物(gzip 主包 284KB)无变化, 用户侧无额外下载压力。
#   预算 1.60MB → 1.62MB(1,700,000B), 仅覆盖实测 +2%。
#   **交付条件**: v7.12 起该类页面面板必须走按需 import 分包(参照 shortterm 卡片拆分口径),
#   且预算只降不升; 若再出现"功能补齐导致体量跳增", 先拆包再谈上调。
MAIN_LOGIC_BUDGET = 104 * 1024
# v7.19: 1,760,000 → 1,800,000（实测 1,788,750，留 ~1% 余量；T3.2 新增策略工作台组件 ~5KB）。
# 增量来源全部是 v7.19 批准项：js/research-lexicon.js 3.5KB（策略/因子/状态中文名单一来源，
# 后端 strategy_sdk/labels.py 的镜像，一致性由 test_v719_i18n 双向校验）+ 美林滞回/错误分级/
# 虚拟行距的注释与防御分支。无新增第三方依赖。
# 仍欠：shortterm-page.js 拆分（PENDING_SPLIT v7.18-T1），拆完后本预算回调至 ≤1,750,000。
# v7.26 收尾: 原「frontend/js 全量源码」口径已与 v4.3+ 的 Vite 构建 / v7.18 按域懒加载脱节 ——
#   源码目录包含 5 个懒加载域（system/ai/research/shortterm/ops），它们不打进首屏 chunk；
#   真正对用户生效的总量门禁是 scripts/report_bundle_size.py（dist raw 2441KB < 2670KB）。
#   这里不再统计「全量源码」，改为统计**首屏静态可达源码**（src/main.js 静态 import 闭包，
#   排除动态 import() 的懒加载域），预算按实测 1,294,438B + ~8% 定 1,400,000B —— 比原
#   1,800,000B 更紧，且只覆盖真正影响首屏下载/解析的代码。总量仍由 dist 门禁兜底。
FIRST_SCREEN_JS_BUDGET = 1400000
# v7.52 (FR-752-A03): 分级预警线 —— 超 WARN 低于硬预算时 CI 显式输出 ::warning:: 但仍 PASS。
# 登记于 docs/DEV-HANDOVER.md §11.2（单一来源）；预算只降不升，WARN 线不得反向抬高预算。
FIRST_SCREEN_JS_WARN = 1395000
# v7.18: +~11.3KB 为批准功能增量(涨停池分页+窄屏卡片降级 FR-1002/骨架屏 FR-1001/
# FR-1003 fmtPct 层); 对价是 dist 首屏 2329KB→1903KB(7 域代码分割 FR-501)。
# 下一刀: shortterm-page.js 拆分(已登记 PENDING_SPLIT v7.18-T1), 目标回到 ≤1740KB。


def _js_files():
    for root, _, files in os.walk(JS_DIR):
        for f in files:
            if f.endswith(".js"):
                yield os.path.join(root, f)


def _resolve_import(src_path, spec):
    """把相对 import 解析为磁盘文件（无扩展名时依次尝试 .js/.mjs/.vue）。"""
    if not spec.startswith("."):
        return None
    p = os.path.normpath(os.path.join(os.path.dirname(src_path), spec))
    if os.path.isfile(p):
        return p
    if not os.path.splitext(p)[1]:
        for ext in (".js", ".mjs", ".vue"):
            if os.path.isfile(p + ext):
                return p + ext
    return None


def _first_screen_source_files(entry_path=None, js_root=JS_DIR):
    """src/main.js 静态 import 闭包（排除 import() 的懒加载域）。

    与运行时一致：静态导入的模块进入首屏 chunk；`import('...')` 的域（system/ai/
    research/shortterm/ops）由 __lazyLoaders 按需加载，不计入首屏预算。
    可选参数仅用于负向 fixture（临时工程树），默认行为与既有门禁完全一致。
    """
    entry = entry_path or os.path.join(BASE, "frontend", "src", "main.js")
    static_re = re.compile(r"""import\s+(?:[^'"]*?from\s*)?['"]([^'"]+)['"]""")
    dynamic_re = re.compile(r"""import\(\s*['"]([^'"]+)['"]\s*\)""")
    seen, stack = set(), [entry]
    while stack:
        cur = stack.pop()
        if cur in seen:
            continue
        seen.add(cur)
        try:
            with io.open(cur, encoding="utf-8", errors="ignore") as f:
                src = f.read()
        except OSError:
            continue
        dynamic = {_resolve_import(cur, m.group(1)) for m in dynamic_re.finditer(src)}
        for m in static_re.finditer(src):
            tgt = _resolve_import(cur, m.group(1))
            if tgt and tgt not in dynamic and tgt not in seen:
                stack.append(tgt)
    return [p for p in seen
            if os.path.abspath(p).startswith(os.path.abspath(js_root) + os.sep)
            and p.endswith(".js")]


def _budget_verdict(total, warn=None, budget=None):
    """分级结果：OK / WARN（仍 PASS，但显式告警）/ OVER（硬预算红）"""
    warn = FIRST_SCREEN_JS_WARN if warn is None else warn
    budget = FIRST_SCREEN_JS_BUDGET if budget is None else budget
    if total > budget:
        return "OVER"
    if total > warn:
        return "WARN"
    return "OK"


def _report_first_screen_budget(total, file_count):
    """输出分级告警（超 WARN 仍 PASS），返回判定供门禁断言 OVER"""
    verdict = _budget_verdict(total)
    if verdict == "WARN":
        print(f"::warning::首屏源码 JS {total} B 超 WARN 线 {FIRST_SCREEN_JS_WARN} B "
              f"但低于硬预算 {FIRST_SCREEN_JS_BUDGET} B（{file_count} 个文件，PASS，须规划懒加载）")
    return verdict


_COMP_REG = re.compile(r"window\.__quantComponents\.([A-Za-z_$][\w$]*)\s*=\s*\{")


def _new_components_in_first_screen(entry_path=None, js_root=None, frontend_root=None,
                                    golden=None, allowlist=None):
    """v7.52 新增组件不得出现在首屏静态闭包（强制 import() 懒加载通道）。

    存量以 frontend_components_630.json 为界；已登记 reason 的存量豁免（component_allowlist.json）
    不追责。返回值为命中的新增组件相对路径列表，空列表表示通道合规。
    """
    frontend_root = frontend_root or os.path.join(BASE, "frontend")
    js_root = js_root or JS_DIR
    if golden is None:
        with io.open(os.path.join(BASE, "tests", "parity_golden", "frontend_components_630.json"),
                     encoding="utf-8") as f:
            golden = json.load(f)
    if allowlist is None:
        allow_path = os.path.join(BASE, "tests", "parity_golden", "component_allowlist.json")
        if os.path.isfile(allow_path):
            with io.open(allow_path, encoding="utf-8") as f:
                allowlist = json.load(f)
        else:
            allowlist = {}
    first = {os.path.abspath(p) for p in _first_screen_source_files(entry_path, js_root)}
    hits = []
    for root, dirs, files in os.walk(js_root):
        dirs[:] = [d for d in dirs if d not in ("node_modules", "dist", ".git")]
        for fn in files:
            if not fn.endswith(".js"):
                continue
            full = os.path.join(root, fn)
            with io.open(full, encoding="utf-8", errors="ignore") as f:
                text = f.read()
            for m in _COMP_REG.finditer(text):
                name = m.group(1)
                if name in golden:
                    continue
                entry = allowlist.get(name)
                if isinstance(entry, dict) and str(entry.get("reason", "")).strip():
                    continue
                if os.path.abspath(full) in first:
                    hits.append(os.path.relpath(full, frontend_root).replace("\\", "/"))
    return sorted(set(hits))


def test_main_logic_budget():
    """app-logic.js (主逻辑) 不超过预算"""
    p = os.path.join(JS_DIR, "app-logic.js")
    size = os.path.getsize(p)
    assert size <= MAIN_LOGIC_BUDGET, f"app-logic.js 超预算: {size} > {MAIN_LOGIC_BUDGET}"


def test_first_screen_js_budget():
    """首屏静态可达源码不超过预算（懒加载域不计入；总量由 dist 门禁兜底）"""
    files = _first_screen_source_files()
    assert files, "首屏静态 import 闭包不应为空（src/main.js 解析失败？）"
    total = sum(os.path.getsize(p) for p in files)
    verdict = _report_first_screen_budget(total, len(files))
    assert verdict != "OVER", (
        f"首屏源码 JS 超预算: {total} > {FIRST_SCREEN_JS_BUDGET} ({len(files)} 个文件)")


def test_no_generated_bundle_in_src():
    """frontend/js 不应含构建产物 (dist 已剥离, 源码保持可读)"""
    bad = [p for p in _js_files() if "min" in os.path.basename(p) or "vendor" in os.path.basename(p)]
    assert not bad, f"源码目录出现疑似构建产物: {bad}"


def test_lazy_pages_are_separate_files():
    """懒加载页面组件保持独立文件 (非全量塞入主逻辑)"""
    for name in ("ai-page", "research-page", "shortterm-page", "system-page", "calendar-page"):
        p = os.path.join(JS_DIR, "components", name + ".js")
        assert os.path.exists(p), f"懒加载页面 {name} 应为独立组件文件"


# ─── v7.52 FR-752-A03 首屏预算分级预警 + 懒加载强制通道（先红后绿） ───

def _require_fr752(name):
    """先红阶段：实现缺失时给出可执行判据级别的失败信息（不 mock 被测门禁自身）"""
    assert name in globals(), "FR-752-A03 未实现: 缺少 %s" % name
    return globals()[name]


def test_fr752_a03_warn_band_and_budget_ceiling(capsys):
    """TC-752-A-05: WARN=1,395,000，硬预算只降不升（≤1,400,000）"""
    warn = _require_fr752("FIRST_SCREEN_JS_WARN")
    verdict = _require_fr752("_budget_verdict")
    report = _require_fr752("_report_first_screen_budget")
    assert warn == 1395000
    assert warn < FIRST_SCREEN_JS_BUDGET <= 1400000
    assert verdict(warn - 1) == "OK"
    assert verdict(warn + 1) == "WARN", "超 WARN 但低于硬预算必须显式告警"
    assert verdict(1400001) == "OVER"
    assert report(warn + 1, 3) == "WARN", "超 WARN 但低于硬预算仍须 PASS"
    assert "::warning::" in capsys.readouterr().out, "CI 必须显式输出告警行"


def test_fr752_a03_new_component_static_import_is_red(tmp_path):
    """TC-752-A-06: 新增组件改静态 import 必须红，改回 import() 才绿"""
    checker = _require_fr752("_new_components_in_first_screen")
    tree = tmp_path / "frontend"
    (tree / "src").mkdir(parents=True)
    (tree / "js" / "components").mkdir(parents=True)
    comp = tree / "js" / "components" / "fresh-panel.js"
    comp.write_text(
        "window.__quantComponents.FreshPanel = {\n"
        "  name: 'qc-fresh-panel',\n"
        "  setup() { return { ok: 1 }; },\n"
        "  template: `<div>{{ ok }}</div>`,\n};\n", encoding="utf-8")
    entry = tree / "src" / "main.js"
    entry.write_text("import '../js/components/fresh-panel.js'\n", encoding="utf-8")
    hits = checker(str(entry), str(tree / "js"), str(tree), golden={}, allowlist={})
    assert hits, "静态 import 的新增组件必须被懒加载通道断言拦住"
    entry.write_text("const lazy = () => import('../js/components/fresh-panel.js')\n",
                     encoding="utf-8")
    assert checker(str(entry), str(tree / "js"), str(tree), golden={}, allowlist={}) == []


def test_fr752_a03_real_repo_new_components_use_lazy_channel():
    """TC-752-A-06（真实仓库）: v7.52 新增组件不得静态进入首屏闭包"""
    hits = _new_components_in_first_screen()
    assert not hits, "本轮新增组件必须走 import() 懒加载通道: %s" % hits
