# -*- coding: utf-8 -*-
"""
v3.16 (16.3-16.5 / FR-3.16.2, FR-3.16.3, FR-3.16.8): 前端一致性回归测试
- qcState 导出清单无重复键 / watch(currentPage) 唯一
- themes.js 纯数据模块 / apiFetch 无重复鉴权
- 行情涨跌色统一（--color-rise/fall，红涨绿跌，不混用 el-danger/success）
- 浅色主题 --text-tertiary 对比度达标（≥4.5:1）
- 无原生 confirm()；快捷键帮助面板与实现同步
"""
import os
import re

FRONTEND_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + os.sep + "frontend"


def _read(rel: str) -> str:
    with open(os.path.join(FRONTEND_ROOT, rel.replace("/", os.sep)), encoding="utf-8") as f:
        return f.read()


def _extract_qcstate_keys(src: str) -> list:
    """提取 qcState 对象字面量的全部键（支持一行多键与 saveAiModels: saveAiVendors 别名）"""
    m = re.search(r"const qcState = \{([\s\S]*?)\n\s*\};[\s\S]*?return qcState", src)
    assert m, "qcState 块未找到"
    keys = []
    for line in m.group(1).split("\n"):
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        for seg in line.split(","):
            seg = seg.strip()
            if not seg:
                continue
            name = seg.split(":")[0].strip()
            if re.fullmatch(r"[A-Za-z_$][\w$]*", name):
                keys.append(name)
    return keys


def test_qcstate_no_duplicate_keys():
    """FR-3.16.2 (16.3): qcState 导出清单无重复键（后者覆盖前者的历史遗留已清除）"""
    keys = _extract_qcstate_keys(_read("js/app-logic.js"))
    seen = set()
    dups = [k for k in keys if k in seen or seen.add(k)]
    assert not dups, f"qcState 存在重复键: {dups}"


def test_qcstate_key_count_stable():
    """FR-3.16.2 (16.4): qcState 唯一键数量应为当前基线 410（16.4 移除已下沉的 stockKlineChart/indexKlineChart）"""
    keys = _extract_qcstate_keys(_read("js/app-logic.js"))
    assert len(set(keys)) == 410, f"qcState 唯一键数异常: {len(set(keys))} (期望 410)"


def test_watch_currentpage_single():
    """FR-3.16.2 (16.3): watch(currentPage) 仅一处（两处已合并为统一副作用编排）"""
    src = _read("js/app-logic.js")
    assert src.count("watch(currentPage") == 1, "watch(currentPage) 应合并为唯一"


def test_themes_module_data_only():
    """FR-3.16.2 (16.3): themes.js 收敛为纯主题数据模块（无 applyTheme/changeTheme 重复实现）"""
    src = _read("js/themes.js")
    assert "function applyTheme" not in src, "themes.js 不应再含 applyTheme 重复实现"
    assert "function changeTheme" not in src, "themes.js 不应再含 changeTheme 重复实现"
    assert "window.__quantModules.themes" in src


def test_apifetch_no_token_duplication():
    """FR-3.16.2 (16.3): apiFetch 不重复注入 Authorization（鉴权统一由 index.html 全局拦截器负责）"""
    src = _read("js/core.js")
    m = re.search(r"async function apiFetch[\s\S]*?^  \}\n", src, re.M)
    assert m, "apiFetch 函数未找到"
    assert "Authorization" not in m.group(0), "apiFetch 不应再重复拼接 Authorization"


# ─── v3.16 (16.5 / FR-3.16.3) 一致性回归 ────────────────────────────────

def test_rise_fall_tokens_defined():
    """FR-3.16.3 (16.5): 令牌层定义 --color-rise/--color-fall（行情涨跌专用）"""
    src = _read("css/tokens.css")
    assert "--color-rise:" in src, "tokens.css 应定义 --color-rise"
    assert "--color-fall:" in src, "tokens.css 应定义 --color-fall"
    assert "--color-down:" in src and "#2E7D32" in src, "--color-down 应为绿色（红涨绿跌）"


def test_quote_colors_no_el_success_danger():
    """FR-3.16.3 (16.5): 涨跌色不得再混用 --el-danger/--el-success（应使用 --color-rise/fall）"""
    for rel in ["js/components/dialogs/stock-detail.js", "js/components/dialogs/index-detail.js"]:
        src = _read(rel)
        # 涨跌幅/涨跌额/MA20 偏离 等行情涨跌语义不再用 el-danger/success
        assert "pct_chg >= 0 ? 'var(--el-" not in src, f"{rel} 涨跌色仍混用 el-danger/success"
        assert "var(--color-rise)" in src and "var(--color-fall)" in src, f"{rel} 应使用 --color-rise/fall"


def test_light_theme_tertiary_contrast():
    """FR-3.16.3 (16.5): 浅色主题 --text-tertiary 不再使用低对比度色（#999/#94a3b8/#a0947c）"""
    src = _read("css/themes.css")
    # 仅暗色主题(dark-pro)可保留浅色弱对比；浅色主题的 tertiary 必须加深
    for bad in ["--text-tertiary: #999", "--text-tertiary: #94a3b8", "--text-tertiary: #a0947c"]:
        assert bad not in src, f"浅色主题 --text-tertiary 仍含低对比度值: {bad}"


def test_no_native_confirm():
    """FR-3.16.3 (16.5): 全前端不再使用原生 confirm()（统一 ElMessageBox.confirm）"""
    hits = []
    for root, _dirs, files in os.walk(FRONTEND_ROOT):
        for fn in files:
            if not fn.endswith(".js") or fn.endswith(".min.js"):
                continue
            p = os.path.join(root, fn)
            with open(p, encoding="utf-8") as f:
                for i, line in enumerate(f, 1):
                    if re.search(r"\bconfirm\(", line) and "ElMessageBox" not in line:
                        hits.append(f"{os.path.relpath(p, FRONTEND_ROOT)}:{i}")
    assert not hits, f"仍存在原生 confirm() 调用: {hits}"


def test_shortcut_help_synced():
    """FR-3.16.3 (16.5): 快捷键帮助面板与 handleGlobalKeydown 实现同步（含方向键）"""
    src = _read("js/app-logic.js")
    # 帮助面板须含方向键条目（实现支持 ←/→/↑/↓ 日历导航）
    assert "← / →" in src and "↑ / ↓" in src, "帮助面板应补齐 ←/→/↑/↓ 方向键说明"
    # 面板条目数 = 6（Ctrl+K / Ctrl+/ / 1-5 / R / 左右 / 上下）
    m = re.search(r"const shortcutHelpItems = \[([\s\S]*?)\];", src)
    assert m, "shortcutHelpItems 未找到"
    count = len(re.findall(r"\{ keys:", m.group(1)))
    assert count == 6, f"帮助面板应含 6 条快捷键，当前 {count} 条"
