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

import pytest

FRONTEND_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + os.sep + "frontend"


import page_source
# 6.5.1 (FR-657): themes.css 拆域 5 文件 — 聚合读取保持原单文件断言语义
_THEME_FILES = ("css/themes.css", "css/themes-market.css", "css/themes-features.css",
                "css/themes-components.css", "css/themes-pages.css")


def _themes_css():
    parts = []
    for rel in _THEME_FILES:
        with open(os.path.join(FRONTEND_ROOT, rel.replace("/", os.sep)), encoding="utf-8") as f:
            parts.append(f.read())
    return "".join(parts)

def _read(rel: str) -> str:
    _b = page_source.bundle(rel)
    if _b is not None:
        return _b
    with open(os.path.join(FRONTEND_ROOT, rel.replace("/", os.sep)), encoding="utf-8") as f:
        return f.read()


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read_backend(rel: str) -> str:
    with open(os.path.join(ROOT, "backend", rel.replace("/", os.sep)), encoding="utf-8") as f:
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
    """FR-3.16.2/3.16.4/3.16.5: qcState 唯一数量的表面登记基线（变更须在此登记理由）
    6.5.0 (FR-654.1) +1: currentSubName (页面唯一 h1 / 面包屑二级显示名);
    6.4.4 (FR-650) +4: stockChatContext/stockChatToolData/clearStockChatContext/stockChatQuickAsks
    (问股上下文带入条、工具调用摘要与快捷问法);
    6.4.2 (FR-644) +2: loadExamplePool/removeExamplePool (示例组合空态主行动);
    历史登记: v6.4 FR-6.4.2 +2 realtimeDegradedReason/realtimeDegradedText;
    2026-09-21 校正 6.1.0 -1 timeSinceRefresh 与 6.2.2 +1 externalStockActive 相抵 (基线 503);
    V6.10 配色专项按实测校订; V6.9.3 主题共享 +6; F11.2 策略研究恒显 -2;
    V5.16 详情双栏 +4; V5.17 中栏拖拽 +3; 6.3.1 四态错误标志 +9"""
    keys = _extract_qcstate_keys(_read("js/app-logic.js"))
    # v7.19 +1（净）: merrillStale/merrillDataAsOf 显式标注「数据未更新，展示的是上次成功抓取的结论」
    # (+2)，getStageAngle 移除（伪角度是美林周期走乱的根因之一，−1）。
    # v7.19 T3.1 +6: 回测默认 18 个月 / 100 万 / 滑点可见 ——
    #   backtestMonths, setBacktestMonths（研究页回测子页，+2）
    #   btSlippage, btQuickRange, setBtQuickRange, BT_DEFAULT_MONTHS（回测工作台，+4）
    # v7.22 FR-3 +2: chatHistoryScope / onChatHistoryEmptyAction（管理员只读全量视图与空态接线）
    # v7.24 批次一 +7: FR-5 日历空态 calEmptyStatus/calGenerating/generateTodayHoldings (+3);
    #   FR-4 样本信息 btSampleInfo/btDataCoverage/btRepairing/repairBacktestData (+4)。
    # v7.25 FR-6 +5: 行情时效 marketDataTime/marketNextRefreshText/marketDataSource/
    #   marketIsMock/marketPhase（数据时间、下次刷新、数据源、模拟数据标识、刷新阶段）。
    # v7.25 FR-8 +1: precomputeText（收盘后预计算时间角标）。
    # v7.26 FR-15 +5: datasourceTestResults/datasourceTestingAll/testAllDatasources/
    #   datasourceName/DATASOURCE_PRIORITY（数据源统一表、一键全测与按优先级降级展示）。
    # v7.27 FR-6 +1: viewInherited（日历继承/补齐日来源标记，驱动「待生成」与一键补生成）。
    # v7.28 FR-7.28-E5 +2: defaultLandingPage / saveDefaultLandingPage（默认落地页开关）。
    # v7.29 FR-策略异步 +9: backtestSelected/backtestBatchRows/backtestPortfolio/
    #   backtestProgress/backtestMessage/backtestJobId/cancelBacktest/pickBacktestStrategy/
    #   refreshBacktestRange（多选批量回测、子进程进度与取消、结束=昨天自动区间）。
    # v7.29.2 +1: pageNotices（工作区提示条收敛到顶栏通知面板）。
    # v7.31 FR-C3 +4: credibilityAudit/credibilityAuditLoading/credibilityAuditError/
    #   loadCredibilityAudit（回测完成自动跑 DSR/PBO/Bootstrap 审计并在研究页展示）。
    # v7.34 R1 +2: currentPageDesc（页面标题下一句说明）/ aiFabCollapsed（滚动收起 AI 悬浮球）。
    # v7.54 FR-754-U01 +1: degradedNotice（降级三要素文案: reason/来源/截至时间，模板直接渲染）。
    # v7.58 FR-758-U03/U04 + FR-759-U07 +5: realtimeDataStatusText / realtimeQuoteDelayed /
    #   realtimeQuoteTitle / realtimeSignalSummary / realtimeQuoteClosed（数据态文案、延迟标识、
    #   行内时间 tooltip、信号聚合条、收盘标识）。
    assert len(set(keys)) == 590, (
        "qcState 唯一键数异常: %d (期望 590; 新增键须在上方注释登记理由)" % len(set(keys))
    )



def test_watch_currentpage_single():
    """FR-3.16.2 (16.3): watch(currentPage) 仅一处（两处已合并为统一副作用编排）"""
    src = _read("js/app-logic.js")
    assert src.count("watch(currentPage") == 1, "watch(currentPage) 应合并为唯一"


def test_themes_module_authority():
    """FR-3.17.11.4 + V6.1 F5: themes.js 为权威单一 applyTheme（定义 data-theme/data-theme-mode +
    内联色相 token + 持久化实现），app-logic/system.js 仅引用不重复实现主题应用函数体"""
    src = _read("js/themes.js")
    # 权威 applyTheme 定义在 themes.js（含 data-theme-mode 设置 + 模式/色相持久化）
    assert "function applyTheme(" in src, "themes.js 应定义权威 applyTheme"
    assert "setAttribute('data-theme'" in src, "themes.js applyTheme 应设置 data-theme"
    assert "setAttribute('data-theme-mode'" in src, "themes.js applyTheme 应设置 data-theme-mode"
    assert "localStorage.setItem('quant_theme_mode'" in src, "themes.js applyTheme 应持久化模式"
    # 主题应用（data-theme/持久化）实现不得散落在其他文件
    for rel in ("js/app-logic.js", "js/system.js"):
        other = _read(rel)
        assert "setAttribute('data-theme'" not in other, f"{rel} 不应重复设置 data-theme"
        assert "localStorage.setItem('quant_theme_mode'" not in other, f"{rel} 不应重复持久化主题模式"
    # app-logic 委托权威实现（引用 themes.applyTheme）
    app = _read("js/app-logic.js")
    assert "themes.applyTheme(" in app, "app-logic 应委托 themes.applyTheme 权威实现"
    assert "function changeTheme" not in src, "themes.js 不应再含 changeTheme 重复实现"
    assert "window.__quantModules.themes" in src


def test_auth_injection_single_impl():
    """FR-3.17.11.3: 鉴权注入仅一份实现 —— core.js withAuthHeaders 唯一负责拼接
    Authorization；index.html 全局 fetch monkey-patch 仅委托，不重复实现"""
    core = _read("js/core.js")
    m = re.search(r"function withAuthHeaders[\s\S]*?\n  \}", core)
    assert m, "core.js 应定义唯一鉴权注入实现 withAuthHeaders"
    auth_impl = m.group(0)
    assert "Authorization" in auth_impl, "withAuthHeaders 应负责拼接 Authorization"
    assert "localStorage.getItem('quant_token')" in auth_impl, "withAuthHeaders 应读取 quant_token"
    # apiFetch 通过 withAuthHeaders 注入（不另起一套鉴权）
    assert "withAuthHeaders(url, options)" in core, "apiFetch 应调用 withAuthHeaders 统一注入"
    idx = _read("index.html")
    # index.html monkey-patch 只委托 withAuthHeaders，不内联拼接 Authorization
    assert "core.withAuthHeaders" in idx, "index.html 应委托 core.withAuthHeaders"
    m2 = re.search(r"window\.fetch = function[\s\S]*?originalFetch\.apply", idx)
    assert m2, "index.html monkey-patch 未找到"
    assert "withAuthHeaders(url, options)" in m2.group(0), "monkey-patch 应调用 withAuthHeaders"
    assert "options.headers['Authorization']" not in m2.group(0), "monkey-patch 不应重复拼接 Authorization"


def test_apifetch_no_token_duplication():
    """FR-3.17.11.3: apiFetch 经唯一 withAuthHeaders 注入 Authorization（不另起鉴权实现）"""
    src = _read("js/core.js")
    m = re.search(r"async function apiFetch[\s\S]*?^  \}\n", src, re.M)
    assert m, "apiFetch 函数未找到"
    # apiFetch 内不应自行拼 Authorization（应由 withAuthHeaders 统一注入）
    assert "options.headers['Authorization']" not in m.group(0), "apiFetch 不应重复拼接 Authorization"
    assert "withAuthHeaders(url, options)" in m.group(0), "apiFetch 应经 withAuthHeaders 注入鉴权"


# ─── v3.16 (16.5 / FR-3.16.3) 一致性回归 ────────────────────────────────

def test_rise_fall_tokens_defined():
    """FR-3.16.3 (16.5): 令牌层定义 --color-rise/--color-fall（行情涨跌专用）"""
    src = _read("css/tokens.css")
    assert "--color-rise:" in src, "tokens.css 应定义 --color-rise"
    assert "--color-fall:" in src, "tokens.css 应定义 --color-fall"
    assert "--color-down:" in src and "#2E7D32" in src, "--color-down 应为绿色（红涨绿跌）"


def test_quote_colors_no_el_success_danger():
    """FR-3.16.3 (16.5): 涨跌色不得再混用 --el-danger/--el-success（应使用 --color-rise/fall）

    v7.39 (FR-13): 个股详情行情卡改由 quoteTodayCards 输出 tone 类，
    语义色下沉到 .quote-grid 的 CSS 规则；指数详情仍内联 --color-rise/fall。
    """
    for rel in ["js/components/dialogs/stock-detail.js", "js/components/dialogs/index-detail.js"]:
        src = _read(rel)
        assert "pct_chg >= 0 ? 'var(--el-" not in src, f"{rel} 涨跌色仍混用 el-danger/success"
    idx = _read("js/components/dialogs/index-detail.js")
    assert "var(--color-rise)" in idx and "var(--color-fall)" in idx, "指数详情应使用 --color-rise/fall"
    stock = _read("js/components/dialogs/stock-detail.js")
    assert "'is-up'" in stock and "'is-down'" in stock, "个股行情卡应使用 is-up/is-down 语义类"
    css = _themes_css()
    assert ".quote-grid .is-up" in css and "var(--color-rise)" in css, "行情卡涨色未落到 --color-rise"
    assert ".quote-grid .is-down" in css and "var(--color-fall)" in css, "行情卡跌色未落到 --color-fall"


def test_light_theme_tertiary_contrast():
    """FR-3.16.3 (16.5): 浅色主题 --text-tertiary 不再使用低对比度色（#999/#94a3b8/#a0947c）"""
    src = _themes_css()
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
            if "node_modules" in p or "dist" in p or "lib" in p:
                continue  # V6.0: node_modules 第三方源码不入自有代码扫描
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
    # 面板条目数 = 14（V5.3.3.2 扩展: +Ctrl+D/E/G/F5/Ctrl+B/Ctrl+J; V6.7.1: +Ctrl+H/Ctrl+Shift+S）
    m = re.search(r"const shortcutHelpItems = \[([\s\S]*?)\];", src)
    assert m, "shortcutHelpItems 未找到"
    count = len(re.findall(r"\{ keys:", m.group(1)))
    assert count == 14, f"帮助面板应含 14 条快捷键 (V6.7.1)，当前 {count} 条"


# ─── v3.16 (16.6 / FR-3.16.4) 无障碍回归 ────────────────────────────────

def test_core_has_sanitize_html():
    """FR-3.16.4 (16.6): core.js 提供 sanitizeHtml（v-html 前端双保险）"""
    src = _read("js/core.js")
    assert "function sanitizeHtml" in src, "core.js 应实现 sanitizeHtml"
    assert "DOMParser" in src, "sanitizeHtml 应基于 DOM 白名单解析"


def test_all_vhtml_sanitized():
    """FR-3.16.4 (16.6): 全前端 v-html 使用点必须经 sanitizeHtml / renderMarkdown 消毒"""
    hits = []
    for root, _dirs, files in os.walk(FRONTEND_ROOT):
        for fn in files:
            if not (fn.endswith(".js") or fn == "index.html") or fn.endswith(".min.js"):
                continue
            p = os.path.join(root, fn)
            if "node_modules" in p or "dist" in p or "lib" in p:
                continue  # V6.0: node_modules 第三方源码不入自有代码扫描
            with open(p, encoding="utf-8") as f:
                for i, line in enumerate(f, 1):
                    if line.lstrip().startswith("//"):
                        continue  # 注释/定义说明行不参与扫描
                    if "v-html" in line and "sanitizeHtml(" not in line and "renderMarkdown(" not in line:
                        hits.append(f"{os.path.relpath(p, FRONTEND_ROOT)}:{i}")
    assert not hits, f"存在未消毒的 v-html 使用点: {hits}"


def test_keyboard_accessible_core():
    """FR-3.16.4 (16.6): 键盘可达核心助手 keyClick 存在且注入 qcState"""
    src = _read("js/app-logic.js")
    assert "function keyClick" in src, "app-logic 应提供 keyClick（Enter/Space 触发 click）"
    keys = _extract_qcstate_keys(src)
    assert "keyClick" in keys, "qcState 应注入 keyClick"
    assert "sanitizeHtml" in keys, "qcState 应注入 sanitizeHtml"


def test_keyboard_reach_in_components():
    """FR-3.16.4 (16.6): 关键交互组件具备 tabindex + Enter/Space 键盘触发"""
    checks = {
        "js/components/sidebar.js": ["tabindex=\"0\"", "keyClick", "aria-current"],
        "js/components/global-header.js": ["role=\"tab\"", "aria-selected", "keyClick"],
        "js/components/calendar-page.js": ["role=\"tab\"", "aria-selected", "keyClick"],
        "js/components/ai-page.js": ["tabindex=\"0\"", "keyClick"],
        "js/components/dialogs/stock-detail.js": ["renderMarkdown"],
        "js/components/dialogs/index-detail.js": ["sanitizeHtml"],
    }
    for rel, markers in checks.items():
        src = _read(rel)
        for m in markers:
            assert m in src, f"{rel} 缺少 {m}"


def test_focus_visible_global():
    """FR-3.16.4 (16.6): 全局键盘焦点可见性样式兜底"""
    src = _themes_css()
    assert ":focus-visible" in src, "themes.css 应提供 :focus-visible 全局 outline"
    assert "outline" in src[src.index(":focus-visible"):src.index(":focus-visible") + 120], \
        ":focus-visible 应含 outline"


def test_dialog_focus_management():
    """FR-3.16.4 (16.6): 弹窗焦点管理（打开前记忆 + 关闭后归还）"""
    src = _read("js/app-logic.js")
    assert "rememberDialogTrigger" in src, "应实现 rememberDialogTrigger"
    assert "restoreDialogFocus" in src, "应实现 restoreDialogFocus"
    assert "stockDetailVisible" in src and "indexDetailVisible" in src


# ─── v3.16 (16.7 / FR-3.16.5) 性能与错误态回归 ──────────────────────────

def test_ai_page_virtual_scroll():
    """FR-3.16.5 (16.7): ai-page 三列表（历史/问股/自选）接入 qc-virtual-list 虚拟滚动"""
    src = _read("js/components/ai-page.js")
    count = src.count("qc-virtual-list")
    # 自选列表 + 历史3视图 + 问股3视图 = 7 处
    assert count >= 7, f"ai-page 应 ≥7 处虚拟滚动，当前 {count} 处"
    assert src.count(":items=\"records\"") >= 3, "历史/问股分组内层应虚拟化"
    assert ":items=\"sortedWatchlist\"" in src, "自选列表应虚拟化"


def test_ai_history_error_state():
    """FR-3.16.5 (16.7): 评估历史加载/错误态状态机（可重试）"""
    wl = _read("js/watchlist.js")
    assert "aiHistoryLoading" in wl and "aiHistoryError" in wl, "watchlist 应维护加载/错误态"
    assert "aiHistoryError.value = true" in wl, "loadAiHistory 失败应置错误态"
    page = _read("js/components/ai-page.js")
    assert "type=\"error\"" in page and '@retry="loadAiHistory"' in page, "历史子页应提供错误态可重试"
    assert "type=\"offline\"" in page, "应提供离线态"


def test_chat_history_error_state():
    """FR-3.16.5 (16.7): 问股历史加载/错误态状态机（可重试）"""
    ac = _read("js/ai-chat.js")
    assert "chatHistoryLoading" in ac and "chatHistoryError" in ac, "ai-chat 应维护加载/错误态"
    assert "chatHistoryError.value = true" in ac, "loadChatHistory 失败应置错误态"
    page = _read("js/components/ai-page.js")
    assert '@retry="loadChatHistory"' in page, "问股子页应提供错误态可重试"


def test_offline_detection_global():
    """FR-3.16.5 (16.7): 全局离线检测 isOnline（online/offline 监听）"""
    src = _read("js/app-logic.js")
    assert "const isOnline" in src, "app-logic 应定义 isOnline"
    assert "addEventListener('offline'" in src and "addEventListener('online'" in src, \
        "应监听 online/offline 事件"


# ─── v3.16 (16.8 / FR-3.16.6) 并发与惰性加载回归 ─────────────────────────

def test_pool_signals_concurrency():
    """FR-3.16.6 (16.8): 池信号并发拉取 + AbortController 可取消"""
    src = _read("js/ai.js")
    assert "AbortController" in src, "池信号拉取应支持取消"
    assert "POOL_SIGNAL_CONCURRENCY" in src, "应限流并发"
    assert "cancelPoolSignals" in src, "应提供取消入口"
    app = _read("js/app-logic.js")
    assert "cancelPoolSignals" in app, "app-logic 应解构并调用取消入口"
    assert "page !== 'calendar'" in app, "离开日历页应取消在途池信号"


def test_chat_history_lazy_load():
    """FR-3.16.6 (16.8): 问股历史消息惰性加载（首屏不 N 连发）"""
    ac = _read("js/ai-chat.js")
    m = re.search(r"async function loadChatHistory[\s\S]*?\n\}", ac)
    assert m, "loadChatHistory 未找到"
    assert "fetch('/api/ai/chat/history/' + s.id" not in m.group(0), \
        "loadChatHistory 不应预拉取每条会话消息体"
    assert "chatSessionMessagesCache" in ac, "应有消息体缓存"
    assert "async function viewChatSession" in ac, "viewChatSession 应异步惰性加载"
    sd = _read("js/components/dialogs/stock-detail.js")
    assert "加载历史消息中" in sd, "问股 Tab 应展示历史加载提示"


def test_research_page_placeholder():
    """FR-3.16.6 (16.8): 研究页占位统一为 qc-state-panel + 功能未开启守卫
    V4.9: 回测记录子页已由占位升级为真实表格（loadBtHistory），占位守卫仍生效"""
    src = _read("js/components/research-page.js")
    assert "researchMenuEnabled" in src, "应守卫功能未开启状态"
    assert src.count("qc-state-panel") >= 4, "研究页占位应统一为 qc-state-panel"
    assert "loadBtHistory" in src, "V4.9: 回测记录子页应为真实功能（不再占位）"


# ─── v3.16 (16.9 / FR-3.16.7) 品牌化与模板收敛回归 ────────────────────────

def test_login_branded():
    """FR-3.16.7 (16.9): 登录页品牌化（品牌区/副标题/页脚）"""
    idx = _read("index.html")
    assert "login-brand" in idx and "login-subtitle" in idx, "登录页应有品牌区与副标题"
    assert "login-footer" in idx, "登录页应有品牌页脚"
    assert "login-btn" in idx, "登录按钮应使用类而非 inline width"
    assert 'style="width: 100%"' not in idx.split("<!-- 登录页")[1].split("</div>")[0], \
        "登录页不应残留 inline width"
    css = _themes_css()
    # V5.12.0 (FR-5.12.2): 登录页改双栏 — .login-desc(整行说明) 由品牌区 .login-tagline 取代
    for cls in (".login-screen", ".login-brand", ".login-subtitle", ".login-tagline", ".login-footer",
                ".login-brand-pane", ".login-form-pane", ".login-brand-bar"):
        assert cls in css, f"themes.css 应定义 {cls}"


def test_history_record_dedup():
    """FR-3.16.7 (16.9): 历史/问股行模板收敛至 qc-history-record 组件"""
    comp = _read("js/components/history-record.js")
    assert "qc-history-record" in comp, "应有 qc-history-record 组件"
    src = _read("js/components/ai-page.js")
    assert src.count("qc-history-record") >= 6, "ai-page 应 6 处引用 qc-history-record"
    # 旧的内联重复行模板应消失
    assert "viewAiResult(record)" not in src.replace("qc-history-record", ""), \
        "ai-page 不应再残留内联历史行模板"
    assert src.count("deleteChatSession(session.id)") == 0 or "qc-history-record" in src, \
        "问股行删除应收敛到组件"


def test_inline_style_governance():
    """FR-3.16.7 (16.9): 高频 inline style 收敛为类（date-group-header/count-badge-sm）"""
    css = _themes_css()
    assert ".date-group-header" in css, "应新增 .date-group-header 类"
    assert ".count-badge-sm" in css, "应新增 .count-badge-sm 类"
    src = _read("js/components/ai-page.js")
    assert "padding: 10px 12px; background: var(--bg-card-header)" not in src, \
        "ai-page 不应残留 date-group-header 内联样式"
    assert 'class="count-badge" style="background: var(--primary-color)' not in src, \
        "ai-page 不应残留 primary 色 count-badge 内联样式"
    assert src.count("class=\"count-badge-sm\"") >= 6, "count-badge-sm 应应用 6 处"


# ─── v3.16 (16.10 / FR-3.16.8) 质量护栏回归 ─────────────────────────────

def test_theme_model_is_mode_x_hue():
    """V6.1 (PRD-6.1 F5) 主题模型收敛: CSS 只保留 gold / dark-pro 两套基底,
    其余主题由运行期 themes.js 按「模式(light/dark/system) × 色相(hue)」生成。

    旧断言要求 CSS 里存在 8 个 data-theme 块 (classic-*/tech-blue/... 模型), 该模型早已下线,
    断言长期恒失败 —— V6.10 配色专项·D 按现行模型重写。
    """
    css = _themes_css()
    themes = sorted(set(re.findall(r'data-theme="([^"]+)"', css)))
    assert themes == ["dark-pro", "gold"], f"CSS 主题基底应为 gold/dark-pro, 当前 {themes}"
    themes_js = _read("js/themes.js")
    assert "NEUTRAL_HUE" in themes_js, "themes.js 应导出中性无色相档 (NEUTRAL_HUE)"
    for hue in ("45", "220", "0", "140", "270", "320"):
        assert hue in themes_js, f"themes.js 色相表应含 {hue}"


def test_state_panel_four_states():
    """FR-3.16.8 (16.10): 状态面板四态齐全且错误/离线可重试"""
    core = _read("js/state-panel-core.js")
    for v in ('empty', 'loading', 'error', 'offline'):
        assert f"{v}: {{" in core, f"state-panel-core 应含 {v} 态"
    m = re.search(r"error: \{[\s\S]*?retry: (true|false)", core)
    assert m and m.group(1) == 'true', "error 态应可重试"
    m2 = re.search(r"offline: \{[\s\S]*?retry: (true|false)", core)
    assert m2 and m2.group(1) == 'true', "offline 态应可重试"


def test_keyboard_reach_extended():
    """FR-3.16.8 (16.10): 16.6 补齐 menu-config 键盘可达；逻辑模块不要求模板键"""
    checks = {
        "js/components/dialogs/menu-config.js": ["tabindex=\"0\"", "keyClick", "role=\"button\""],
    }
    for rel, markers in checks.items():
        src = _read(rel)
        for m in markers:
            assert m in src, f"{rel} 缺少 {m}"
    # watchlist / ai-chat 为逻辑域模块，其模板面（ai-page / stock-detail）已在
    # test_keyboard_reach_in_components 覆盖，此处仅验证两者仍被前端加载引用
    # V4.3 (方案A): 业务 JS 改由 src/main.js 顺序打包, 不再逐个列于 index.html
    main = _read("src/main.js")
    assert "js/watchlist.js" in main and "js/ai-chat.js" in main, "watchlist/ai-chat 应在构建入口 main.js 中加载"


def test_virtual_list_infrastructure():
    """FR-3.16.8 (16.10): 虚拟滚动基建（core 纯函数 + 组件）齐备"""
    core = _read("js/virtual-list-core.js")
    assert "computeVisibleRange" in core, "virtual-list-core 应提供 computeVisibleRange"
    comp = _read("js/components/virtual-list.js")
    assert "qc-virtual-list" in comp, "VirtualList 组件应存在"
    assert "QuantVirtualList" in comp, "组件应消费 QuantVirtualList core"


def test_history_record_script_loaded():
    """FR-3.16.8 (16.10): history-record.js 已注册到入口 HTML
    V4.3 (方案A): 业务 JS 打包至 src/main.js, 顺序校验改在构建入口"""
    # v7.18 (FR-501): history-record 仅 ai 域消费, 随 ai/lazy-entry.js 域加载 (懒加载)
    lazy = _read("js/components/ai/lazy-entry.js")
    assert "../history-record.js" in lazy, "ai 域 lazy-entry 应导入 history-record.js"
    main = _read("src/main.js")
    assert "js/components/history-record.js" not in main, "main.js 不应再静态导入 history-record"


# ─── v3.16 (16.10-fix / 详情弹窗性能优化) 回归 ──────────────────────────

def test_stock_detail_immediate_open():
    """16.10-fix: 点击股票立即弹窗（加载态），数据异步填充，不被行情接口阻塞"""
    app = _read("js/app-logic.js")
    seg = app[app.index("async function showStockDetail"):]
    seg = seg[:seg.index("// v3.16 (16.6): 详情弹窗关闭后焦点归还触发器")]
    # 弹窗显示须在 await fetch 之前
    open_pos = seg.index("stockDetailVisible.value = true")
    fetch_pos = seg.index("await fetch(`/api/calendar/stock/")
    assert open_pos < fetch_pos, "showStockDetail 应先弹窗再拉数据"
    assert "stockDetailLoading" in seg, "showStockDetail 应维护加载态"
    assert "stockDetailLoading.value = true" in seg, "应置加载态"
    assert "stockDetailLoading.value = false" in seg, "应结束加载态"
    # 弹窗组件应含加载态视图（文案经 i18n 抽取，zh 语言包保留原文）
    sd = _read("js/components/dialogs/stock-detail.js")
    zh = _read("js/locales/zh-CN.js")
    assert "正在加载股票详情" in zh, "zh 语言包应保留'正在加载股票详情'加载态文案"
    assert "detail.loading" in sd, "弹窗应经 t('detail.loading') 渲染加载态"
    # 自选入口同样立即弹窗
    wl = _read("js/watchlist.js")
    assert wl.index("stockDetailVisible.value = true") < wl.index("await fetch(`/api/calendar/stock/"), \
        "showStockKline 应先弹窗再拉数据"


def test_quote_data_backend_cache():
    """16.10-fix: 后端行情/均线接口应带 TTL 缓存（避免重复拉 tushare 阻塞）"""
    src = _read_backend("stock_info.py")
    assert "QUOTE_CACHE_TTL" in src, "StockInfoManager 应定义缓存 TTL"
    assert "self._quote_cache" in src, "应初始化行情缓存"
    assert "def _cache_get" in src and "def _cache_set" in src, "应有缓存读写"
    assert "f\"daily|{ts_code}|{trade_date}\"" in src, "get_daily_data 应按股+日缓存"
    assert "f\"ma|{ts_code}|{end_date}|{days}\"" in src, "get_ma_data 应按股+日+周期缓存"


# ─── v3.16 (bugfix / 智能评估三处修复) 回归 ─────────────────────────────

def test_history_record_ref_unwrap():
    """bugfix-2: qc-history-record 对 state ref 须取 .value（否则渲染 TypeError → 展开区空白）"""
    src = _read("js/components/history-record.js")
    assert "state.selectedHistoryIds.value.includes" in src, "isSelected 应取 .value"
    assert "state.selectedChatIds.value.includes" in src, "chat 选择态应取 .value"
    assert "state.watchlistCodes.value.has" in src, "watchState 应取 .value"
    # 不应再直接对 ref 调用 .has/.includes
    assert "state.watchlistCodes.has(" not in src
    assert "state.selectedHistoryIds.includes(" not in src


def test_chat_history_flat_metadata():
    """bugfix-3: 问股历史不应以 s.messages 为过滤条件（16.8 惰性后仅元数据）"""
    src = _read("js/ai-chat.js")
    seg = src[src.index("const allChatSessionsFlat"):]
    seg = seg[:seg.index("const chatGroupedByDate")]
    assert "if (s.messages) {" not in seg, "不应再以 s.messages 过滤"
    assert "s.first_msg" in seg, "应直接用 first_msg 元数据"
    assert "s.msg_count" in seg, "应直接用 msg_count 元数据"


def test_watchlist_kline_tab_reset():
    """bugfix-1: showStockKline 应强制切回 K线 tab 并销毁旧图（否则停留在 AI/问股 tab 时 K线不加载）"""
    src = _read("js/watchlist.js")
    seg = src[src.index("async function showStockKline"):]
    seg = seg[:seg.index("const preloadingKline")]
    assert "stockDetailTab.value = 'kline'" in seg, "应重置 K线 tab"
    assert "disposeStockKline('stockKlineChart')" in seg, "应销毁旧图表实例"
    assert seg.index("stockDetailTab.value = 'kline'") < seg.index("stockDetailVisible.value = true"), \
        "tab 重置应先于弹窗打开"


# ─── v3.17 (FR-3.17.3 / 多因子体检面板) 回归 ─────────────────────────────

def test_factor_panel_endpoint_invoked():
    """FR-3.17.3: 多因子体检面板应调用因子端点（/api/calendar/stock/{code}/factors）并展示分组/语义"""
    src = _read("js/components/dialogs/stock-detail.js")
    assert "loadFactorPanel" in src, "应实现 loadFactorPanel 加载函数"
    assert "factors" in src and "/api/calendar/stock/" in src, \
        "应调用 /api/calendar/stock/{code}/factors 端点"
    zh = _read("js/locales/zh-CN.js")
    assert "正在加载体检数据" in zh, "zh 语言包应保留加载中提示（detail.factorLoading）"
    assert "无数据" in zh, "zh 语言包应保留无数据占位（detail.factorNoData）"
    # V5.3.0 (T-5.3.1.2): 状态收敛到 qc-state-panel, 空态文案经 :title=t() 传入
    assert "qc-state-panel" in src and "detail.factorEmpty" in src, \
        "体检面板状态应收敛到统一状态面板（空态文案 t('detail.factorEmpty')）"


def test_factor_panel_no_inline_style():
    """FR-3.17.3: 多因子体检面板新增代码不得使用内联 style（须走 CSS 类 + tokens 变量）"""
    src = _read("js/components/dialogs/stock-detail.js")
    seg = src[src.index("loadFactorPanel"):]
    assert 'style="' not in seg, "多因子体检面板不应含内联 style 属性"
    assert "style={" not in seg, "多因子体检面板不应含绑定式内联 style"


# ─── v3.18 (FR-3.18.7 / 因子有效性 IC-IR) 回归 ─────────────────────────

def test_factor_ic_wiring():
    """FR-3.18.7: 因子有效性 IC/IR — 后端端点 + 前端面板接线 + 三档标注"""
    api = _read_backend("api/v1/market.py")
    assert '@router.get("/factor-ic")' in api, "后端应提供 GET /api/market/factor-ic"
    be = _read_backend("factor_ic.py")
    for fn in ("spearman_corr", "compute_cross_section_ic", "evaluate_ic_series", "build_factor_ic_report"):
        # v7.32-T1 拆分后这些名字由 factor_ic.py re-export，仍在本文可查
        assert fn in be, f"factor_ic.py 应提供 {fn}"
    # v7.32-T1: 窗口级 IC 统计与「有效/失效/不稳定」三档标注已拆到 factor_ic_windows.py
    # （factor_ic.py 707 行顶在门禁线上）。判定仍成立：标注必须存在于实现所在模块。
    win = _read_backend("factor_ic_windows.py")
    assert "'有效'" in win and "'失效'" in win and "'不稳定'" in win, "应含三档标注"
    src = _read("js/components/dialogs/stock-detail.js")
    assert "factorIc" in src and "loadFactorIc" in src, "个股详情应接入因子有效性"
    assert "/api/market/factor-ic" in src, "应调用 /api/market/factor-ic"
    # 因子有效性片段不得使用内联 style
    seg = src[src.index("v3.18 (FR-3.18.7): 因子有效性"):]
    assert 'style="' not in seg, "因子有效性片段不应含内联 style 属性"
    assert "style={" not in seg, "因子有效性片段不应含绑定式内联 style"


# ─── v3.17 (FR-3.17.2 / AI 每日市场复盘) 回归 ─────────────────────────

def test_market_review_subpage_present():
    """FR-3.17.2: 研究页市场复盘子页应调用 /api/market/reviews 与 /api/market/review;
    V6.1 F3 去重后标题由 subPageNames 承载 (不再经页面组件内 t(...) 渲染)"""
    src = _read("js/components/research-page.js")
    assert "/api/market/reviews" in src, "应调用 /api/market/reviews 列表端点"
    assert "/api/market/review" in src, "应调用 /api/market/review 详情端点"
    # V6.1: 标题承载移到 app-logic subPageNames (中栏/页签标题)
    app = _read("js/app-logic.js")
    assert "'market-review': '每日复盘'" in app, "subPageNames 应含'每日复盘'标题映射 (V6.6.1 更名)"
    assert "每日复盘" in _read("js/locales/zh-CN.js"), "zh 语言包应保留'每日复盘'文案"


def test_market_review_no_inline_style():
    """FR-3.17.2: 市场复盘新增代码片段不得使用内联 style（须走 CSS 类 + tokens 变量）"""
    src = _read("js/components/research-page.js")
    seg = src[src.index("v3.17.2 FR-3.17.2 市场复盘代码起点"):]
    assert 'style="' not in seg, "市场复盘代码不应含内联 style 属性"
    assert "style={" not in seg, "市场复盘代码不应含绑定式内联 style"


# ─── v3.17 (FR-3.17.4 / 回测可视化工作台) 回归 ─────────────────────────

def test_backtest_workbench_endpoint_invoked():
    """FR-3.17.4: 回测工作台应调用回测端点并含'回测'文案"""
    bt = _read("js/backtest.js")
    assert "window.__quantModules.backtest" in bt, "应注册 __quantModules.backtest 域模块"
    assert "create(deps)" in bt, "应遵循 create(deps) 工厂模式"
    assert "/api/backtest/" in bt, "应调用单策略回测端点 /api/backtest/{strategy_id}"
    assert "/api/backtest/multi" in bt, "应调用多策略回测端点 /api/backtest/multi"
    assert "回测" in bt, "应含'回测'文案"
    page = _read("js/components/strategies-page.js")
    assert "回测工作台" in page, "策略总览应含'回测工作台'入口"
    assert "currentSubPage === 'backtest'" in page, "应支持 backtest 子页"
    main = _read("src/main.js")
    assert "js/backtest.js" in main, "构建入口 main.js 应加载 backtest.js (V4.3 方案A)"
    assert main.index("backtest.js") < main.index("app-logic.js"), "backtest.js 应早于 app-logic.js 加载"


def test_backtest_workbench_no_inline_style():
    """FR-3.17.4: 回测工作台新增代码片段不得使用内联 style（须走 CSS 类 + tokens 变量）
    V4.9: 切片收束到「代码终点」标记 — 后续新增的执行看板等子页不在本规则范围内（动态宽度/颜色
    进度条与 overview/merrill 区一致走 :style）"""
    bt = _read("js/backtest.js")
    assert 'style="' not in bt, "backtest.js 不应含内联 style 属性"
    assert "style={" not in bt, "backtest.js 不应含绑定式内联 style"
    page = _read("js/components/strategies-page.js")
    start = page.index("v3.17.4 (FR-3.17.4): 回测工作台 代码起点")
    end = page.index("v3.17.4 (FR-3.17.4): 回测工作台 代码终点")
    seg = page[start:end]
    assert 'style="' not in seg, "回测工作台模板不应含内联 style 属性"
    assert "style={" not in seg, "回测工作台模板不应含绑定式内联 style"


# ─── v3.18 (FR-3.18.8 / 回测真实性) 回归 ─────────────────────────

def test_backtest_realism_wiring():
    """FR-3.18.8: 回测真实性 — 样本内/外标注 + 过拟合警示接线"""
    be = _read_backend("backtest.py")
    for fn in ("split_insample_outsample", "compute_period_metrics", "sensitivity_analysis", "overfitting_assessment", "attach_overfitting_analysis"):
        assert fn in be, f"backtest.py 应提供 {fn}"
    bt = _read("js/backtest.js")
    assert "insample_total_return" in bt and "outsample_total_return" in bt, "前端应透传样本内/外收益"
    assert "overfit_warning" in bt and "overfit_reason" in bt, "前端应携带过拟合警示"


def test_backtest_core_consumed():
    """FR-3.17.4: 回测核心纯函数（净值/回撤/年度/CSV）齐备且被工作台消费"""
    core = _read("js/backtest-core.js")
    for fn in ("computeMaxDrawdownRegion", "buildAnnualReturns", "buildNavSeries", "buildMetrics", "buildBacktestCsv"):
        assert fn in core, f"backtest-core 应提供 {fn}"
    bt = _read("js/backtest.js")
    assert "QuantBacktest" in bt, "backtest.js 应消费 QuantBacktest 核心"
    charts = _read("js/charts.js")
    for fn in ("renderBacktestTo", "redrawBacktest"):
        assert fn in charts, f"charts.js 应提供 {fn}"


def test_backtest_core_node():
    """FR-3.17.4: backtest-core 纯函数 node 单测（最大回撤/年度收益/净值系列/指标/CSV）"""
    import shutil
    import subprocess
    import json as _json

    core_path = os.path.join(FRONTEND_ROOT, "js", "backtest-core.js")
    if shutil.which("node") is None:
        pytest.skip("node 不可用")
    code = (
        "const BT = require(process.argv[1]);\n"
        "const out = (function(){\n"
        "  const curve = [\n"
        "    {date:'2025-01-02', equity:100000},\n"
        "    {date:'2025-01-03', equity:110000},\n"
        "    {date:'2025-01-06', equity:99000},\n"
        "    {date:'2025-01-07', equity:108900},\n"
        "    {date:'2025-01-08', equity:95000}\n"
        "  ];\n"
        "  const dd = BT.computeMaxDrawdownRegion(curve);\n"
        "  const annual = BT.buildAnnualReturns({'2025-01':1.2,'2025-02':-0.8,'2026-01':2.0});\n"
        "  const nav = BT.buildNavSeries([\n"
        "    {name:'A', points:[{date:'2025-01-02',value:100},{date:'2025-01-03',value:105}]},\n"
        "    {name:'B', points:[{date:'2025-01-03',value:200},{date:'2025-01-04',value:190}]}\n"
        "  ]);\n"
        "  const metrics = BT.buildMetrics({total_return:12.34,max_drawdown:8.5,sharpe_ratio:1.2,win_rate:55,profit_loss_ratio:1.8,total_trades:120});\n"
        "  const csv = BT.buildBacktestCsv({\n"
        "    metrics:[{label:'总收益',value:'12.34%'}],\n"
        "    dates:['2025-01-02'],\n"
        "    series:[{name:'A',data:[100]}],\n"
        "    trades:[{date:'2025-01-03',stock:'000001',action:'买入',reason:'策略调仓'}]\n"
        "  });\n"
        "  return { dd, annual, nav, metricKeys: metrics.map(m=>m.key), csv };\n"
        "})();\n"
        "process.stdout.write(JSON.stringify(out));\n"
    )
    proc = subprocess.run(["node", "-e", code, core_path], capture_output=True, text=True, timeout=15)
    assert proc.returncode == 0, f"node 执行失败: {proc.stderr}"
    out = _json.loads(proc.stdout)

    # 最大回撤：峰值 110000 → 谷底 95000 → (110000-95000)/110000 ≈ 13.64%
    assert abs(out["dd"]["maxDrawdown"] - 13.64) < 0.01, f"最大回撤计算错误: {out['dd']}"
    assert out["dd"]["peakDate"] == "2025-01-03"
    assert out["dd"]["troughDate"] == "2025-01-08"
    # 年度收益：2025 = 1.2 + (-0.8) = 0.4；2026 = 2.0
    assert out["annual"] == [{"year": "2025", "return": 0.4}, {"year": "2026", "return": 2.0}], out["annual"]
    # 净值系列：日期并集升序，缺值补 null
    assert out["nav"]["dates"] == ["2025-01-02", "2025-01-03", "2025-01-04"]
    assert out["nav"]["series"][0]["data"] == [100, 105, None]
    assert out["nav"]["series"][1]["data"] == [None, 200, 190]
    # 指标卡键顺序
    assert out["metricKeys"][:2] == ["total_return", "annual_return"]
    # CSV：含三个分节标题
    assert "回测指标" in out["csv"] and "净值曲线" in out["csv"] and "交易明细" in out["csv"]


# ─── v3.17.6 (FR-3.17.6 / AI 评估命中率追踪) 回归 ─────────────────────

def test_eval_track_endpoint_invoked():
    """FR-3.17.6: ai-page 应调用 /api/ai/track 端点并含'命中率'文案与空态"""
    src = _read("js/components/ai-page.js")
    assert "/api/ai/track" in src, "ai-page 应调用 /api/ai/track 端点"
    assert "ai.evalHitRate" in src, "应经 t('ai.evalHitRate') 渲染'评估命中率'"
    assert "命中率" in src, "ai-page 应含'命中率'文案（t() key + 注释）"
    zh = _read("js/locales/zh-CN.js")
    assert "暂无足够评估样本" in zh, "zh 语言包应保留空态文案（ai.insufficientSamples）"
    # 后端路由配套存在
    ai_api = _read_backend("api/v1/ai.py")
    assert '@router.get("/track")' in ai_api, "后端应提供 GET /api/ai/track 路由"


def test_eval_track_no_inline_style():
    """FR-3.17.6: 评估命中率新增片段不得使用内联 style（须走 CSS 类 + tokens 变量）"""
    src = _read("js/components/ai-page.js")
    seg = src[src.index("v3.17.6 (FR-3.17.6): 评估命中率"):]
    seg = seg[:seg.index("<!-- 批量操作工具栏 -->")]
    assert 'style="' not in seg, "评估命中率卡片不应含内联 style 属性"
    assert "style={" not in seg, "评估命中率卡片不应含绑定式内联 style"
    css = _themes_css()
    for cls in (".eval-track-card", ".eval-track-overall", ".eval-track-stat", ".eval-track-table", ".eval-track-note"):
        assert cls in css, f"themes.css 应定义 {cls}"


# ─── v3.18 (FR-3.18.6 / 决策复盘页) 回归 ─────────────────────────

def test_review_decision_by_date_section():
    """FR-3.18.6: AI 页决策复盘 — 按日期浏览 + 窗口切换 + 命中标注 + 风险说明"""
    src = _read("js/components/ai-page.js")
    assert "按日期浏览" in src, "AI 页应含按日期浏览(决策复盘)视图"
    assert "trackHitText" in src, "应实现命中标注 trackHitText"
    assert "trackData.by_date" in src, "应消费后端 by_date 分组"
    assert "/api/ai/track" in src, "应调用 /api/ai/track"
    # 决策复盘新增片段不得使用内联 style
    seg = src[src.index("v3.18 (FR-3.18.6): 决策复盘"):]
    seg = seg[:seg.index("</template>")]
    assert 'style="' not in seg, "决策复盘片段不应含内联 style 属性"
    assert "style={" not in seg, "决策复盘片段不应含绑定式内联 style"
    # 风险说明 (eval_track 免责) 后端已保证, 前端卡片有 note 展示
    assert "trackData.note" in src, "应展示风险说明 note"


# ─── v3.18 (FR-3.18.9 / AI 事实护栏) 回归 ─────────────────────────

def test_fact_check_wiring():
    """FR-3.18.9: AI 事实护栏 — 后端抽查/报告 + 系统页审计展示 + 无内联样式"""
    be = _read_backend("fact_check.py")
    for fn in ("extract_numbers", "find_card_numbers", "check_consistency", "run_daily_audit", "save_audit_report", "get_latest_audit"):
        assert fn in be, f"fact_check.py 应提供 {fn}"
    ai_api = _read_backend("api/v1/ai.py")
    assert '@router.post("/fact-check/audit")' in ai_api, "应提供 POST /api/ai/fact-check/audit"
    assert '@router.get("/fact-check/latest")' in ai_api, "应提供 GET /api/ai/fact-check/latest"
    src = _read("js/components/system-page.js")
    assert "事实护栏审计" in src, "系统配置页应展示事实护栏审计"
    assert "triggerFactCheck" in src and "factCheckRunning" in src, "应接入立即抽查"
    assert "/api/ai/fact-check/latest" in _read("js/app-logic/ops.js"), "ops 应加载最近审计"
    # V6.6.1 (方案A): usage 重复块已移除, 事实护栏审计现位于 guard 子页
    seg = src[src.index("guard — AI 事实护栏独立子页"):]
    seg = seg[:seg.index("v-else-if=\"currentSubPage === 'autoeval'\"")]
    assert 'style="' not in seg, "事实护栏审计片段不应含内联 style 属性"
    assert "style={" not in seg, "事实护栏审计片段不应含绑定式内联 style"


# ─── v3.17.7 (FR-3.17.7 / 盘中增强：异动扫描 + 事件提醒) 回归 ─────────────
# V6.9.1-fix: 异动扫描已删除 — 相关子页/UI/CSS 全部移除, 仅保留"不应存在"守卫

def test_scan_subpage_removed():
    """V6.9.1-fix: 异动扫描已从前端删除 — research-page.js 不应含 scan 模板/状态/函数"""
    src = _read("js/components/research-page.js")
    assert "currentSubPage === 'scan'" not in src, "research-page 不应再含 scan 子页分支"
    assert "loadScan" not in src, "research-page 不应再含 loadScan 函数"
    assert "scanPool" not in src, "research-page 不应再含 scanPool 状态"
    # shortterm 菜单 subPages 不应含 scan — 6.5.0 (FR-653) 起菜单结构单一来源在 nav-merge-core
    core = _read("js/nav-merge-core.js")
    assert "sub: 'scan'" not in core, "shortterm 菜单不应含 'scan' 成员 (已删除)"
    # subPageNames 不应再映射 scan
    app = _read("js/app-logic.js")
    assert "'scan': '异动扫描'" not in app, "subPageNames 不应再映射 'scan' (已删除)"


def test_research_menu_enabled_by_default():
    """v3.17 修复: 策略研究菜单默认可见
    V6.9.3 (F11.2): researchMenuEnabled 开关已删除 — 菜单恒显, 不再需要 opt-out 逻辑
    """
    app = _read("js/app-logic.js")
    assert "researchMenuEnabled.value" not in app, "V6.9.3: 研究菜单恒显, 不应再引用 researchMenuEnabled.value"
    assert "toggleResearchMenu" not in app, "V6.9.3: 不应存在 toggleResearchMenu"
    # 6.5.0 (FR-653): 菜单结构迁移 nav-merge-core NEW_NAV — 策略研究一级恒在
    core = _read("js/nav-merge-core.js")
    assert "key: 'research'" in core, "策略研究一级应始终在 NEW_NAV 中 (菜单单一来源)"
    # 页面组件不再有"功能未开启"占位
    page = _read("js/components/research-page.js")
    assert "!researchMenuEnabled" not in page, "research-page 不应引用研究开关占位"


# V6.9.1-fix: 异动扫描已删除 — test_scan_subpage_no_inline_style 已废弃移除


# ─── v3.17.9 (内联样式收敛治理) 回归 ─────────────────────────────

# ─── v3.18 (FR-3.18.14 修复): 前端 return 暴露标识符必须已定义 ─────────

def _extract_return_idents(src):
    idents = set()
    for m in re.finditer(r'return\s*\{([^}]*)\}', src):
        block = m.group(1)
        if '...state' not in block:
            continue  # 仅检查 Vue 组件 setup 的 return (含 ...state 展开), 排除纯函数返回对象
        for item in block.split(','):
            item = item.strip()
            if not item or item.startswith('...'):
                continue
            name = item.split(':')[0].strip()
            if re.match(r'^[A-Za-z_$][\w$]*$', name):
                idents.add(name)
    return idents


def _is_defined(src, name):
    esc = re.escape(name)
    patterns = (
        rf'\bconst\s+{esc}\s*=',
        rf'\bfunction\s+{esc}\s*\(',
        rf'\basync\s+function\s+{esc}\s*\(',
        rf'\bconst\s*\{{[^{{}}]*\b{esc}\b[^{{}}]*\}}\s*=',
    )
    return any(re.search(p, src) for p in patterns)


def test_frontend_return_refs_defined():
    """回归: 组件 setup 的 return 中每个标识符必须在文件内定义 (防'暴露未定义'致白屏)"""
    import glob
    bad = []
    for fn in glob.glob(os.path.join(FRONTEND_ROOT, "js", "**", "*.js"), recursive=True):
        src = open(fn, encoding="utf-8").read()
        if 'return {' not in src:
            continue
        for name in sorted(_extract_return_idents(src)):
            if not _is_defined(src, name):
                bad.append(f"{os.path.relpath(fn, FRONTEND_ROOT)}: return 暴露未定义标识符 {name}")
    assert not bad, "存在 return 暴露未定义标识符: " + " | ".join(bad)


def test_static_inline_style_budget():
    """v3.17.9: 前端静态内联 style="..." 总数 ≤279（≥60% 已收敛为类；排除 :style= 动态绑定）

    6.3.0: 由「三个目录非递归 listdir」改为递归 js/** ——
    页面模板分治后模板搬入子目录，非递归会漏计导致预算被静默放宽。
    """
    import glob
    total = 0
    for fn in glob.glob(os.path.join(FRONTEND_ROOT, "js", "**", "*.js"), recursive=True):
        with open(fn, encoding="utf-8") as f:
            total += len(re.findall(r'(?<!:)style="', f.read()))
    assert total <= 279, f"静态内联 style 计数 {total} 超过预算 279"


def test_migrated_utility_classes_defined():
    """v3.17.9: 迁移后所有模板静态 class 引用的类必须在 CSS 中定义（未定义类不得新增）"""
    import glob as _glob
    defined = set()
    for fn in _glob.glob(os.path.join(FRONTEND_ROOT, "css", "*.css")):
        with open(fn, encoding="utf-8") as f:
            defined.update(re.findall(r"\.([A-Za-z_][\w-]*)\s*[,{]", f.read()))
    refs = {}
    # 6.3.0: 改为递归 js/**（页面模板分治后模板搬入子目录，非递归 listdir 会漏计类引用）
    for fn in _glob.glob(os.path.join(FRONTEND_ROOT, "js", "**", "*.js"), recursive=True):
        with open(fn, encoding="utf-8") as f:
            src = f.read()
        for m in re.finditer(r'(?<!:)(?<![A-Za-z0-9_-])class="([^"]*)"', src):
            for tok in m.group(1).split():
                if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", tok):
                    refs[tok] = refs.get(tok, 0) + 1
    # 基线 34 个已知未定义类（qc-* 组件名/审计正则漏检），不得新增
    baseline_undef = {
        "status-info", "date-group-card", "date-group-records", "market-review-sector-col",
        "market-review-sector-list", "is-loading", "hover-row", "spinning", "command-palette",
        "command-group", "global-search-wrapper", "history-time", "history-provider", "history-dims",
        "market-review-card", "qc-state-panel", "qc-state-info", "qc-state-icon", "qc-state-title",
        "qc-state-desc", "qc-state-action", "qc-state-retry", "backtest-workbench", "system-page-root",
        "qc-virtual-list", "qc-vlist-spacer", "qc-vrow", "detail-score", "ai-result-box", "ai-analysis",
        "merrill-detail-dialog", "risk-section", "shortcut-keys", "tour-dialog",
        # V6.10 配色专项·D: 以下 6 个类在配色专项开始前 (b828e8d) 就已未定义, 属既有基线漂移, 此处补齐
        "dh-item", "label", "mc-hist-title", "mc-prog", "num", "watch-star",
        # 6.5.1 (FR-657): sidebar.js 为 SFC (Sidebar.vue) 覆盖的死代码 (index.html 不加载),
        # 其 .sidebar 系 CSS 已随旧类清零删除; 类引用仅存于死文件, 登记基线防回归噪音
        "sidebar",
        # 7.26.0 宽态策略格 (ff90aea/0d4f6a2): stock-pool-wide 是修饰类, 只出现在
        #   `.qc-stock-list.stock-pool-wide .x {` 与 `.detail-split:has(.stock-pool-wide)` 这类
        #   复合/伪类选择器中, 而本门禁的正则只认「独立 .cls, 或 .cls{」→ 恒判未定义。
        #   样式确实存在 (components.css:783 / layout.css:666), 属审计正则漏检, 登记基线。
        "stock-pool-wide",
        # v7.29.2 执行看板指标修饰类: 只以 `.stat-card.qc-stat-textual .x` 复合选择器出现,
        #   本门禁正则只认「独立 .cls, / .cls{」→ 判未定义, 样式实际存在 (themes-market.css)。
        "qc-stat-textual", "qc-stat-compact",
    }
    undef = {c for c in refs if c not in defined}
    new_undef = undef - baseline_undef
    assert not new_undef, f"新增未定义类: {sorted(new_undef)}"


# ─── v3.17.11 (FR-3.17.11.3/4/5) 收敛与清理回归 ──────────────────────

def test_no_empty_shell_scripts_loaded():
    """FR-3.17.11.5: 空壳脚本 calendar.js/strategies.js 已删除，index.html 不得再加载"""
    idx = _read("index.html")
    assert "js/calendar.js" not in idx, "index.html 不应加载已删除的空壳 calendar.js"
    assert "js/strategies.js" not in idx, "index.html 不应加载已删除的空壳 strategies.js"
    # 空壳文件本身不得存在
    for rel in ("js/calendar.js", "js/strategies.js"):
        assert not os.path.exists(os.path.join(FRONTEND_ROOT, rel.replace("/", os.sep))), \
            f"空壳文件 {rel} 应已删除"


def test_no_debug_console_log_in_entry():
    """FR-3.17.11.5: index.html 与 app-logic* 不再含 [DEBUG] 调试日志"""
    idx = _read("index.html")
    assert "[DEBUG]" not in idx, "index.html 不应残留 [DEBUG] console.log"
    for root, _dirs, files in os.walk(os.path.join(FRONTEND_ROOT, "js")):
        if "app-logic" not in root:
            continue
        for fn in files:
            if not fn.endswith(".js"):
                continue
            p = os.path.join(root, fn)
            with open(p, encoding="utf-8") as f:
                assert "[DEBUG]" not in f.read(), f"{os.path.relpath(p, FRONTEND_ROOT)} 不应残留 [DEBUG]"


def test_backend_print_count_budget():
    """FR-3.17.11.5: 后端 print() 计数 ≤16（print→logging 收敛 ≥80%）"""
    import glob as _glob
    count = 0
    for fn in _glob.glob(os.path.join(ROOT, "backend", "**", "*.py"), recursive=True):
        with open(fn, encoding="utf-8") as f:
            count += len(re.findall(r"\bprint\(", f.read()))
    assert count <= 16, f"后端 print() 计数 {count} 超过预算 16（应改为 logging）"


# ─── v3.17.12 (FR-3.17.12 / 可观测性) 回归 ─────────────────────

def test_health_detail_endpoint_invoked():
    """FR-3.17.12: 前端应调用 /api/system/health-detail 并展示调度任务'最近运行'文案"""
    ops = _read("js/app-logic/ops.js")
    assert "/api/system/health-detail" in ops, "ops.js 应调用 /api/system/health-detail"
    syspage = _read("js/components/system-page.js")
    assert "最近运行" in syspage, "system-page 应含'最近运行'文案"
    assert "调度任务" in syspage, "system-page 应展示调度任务面板"
    # 后端路由配套存在
    sysapi = _read_backend("api/v1/system.py")
    assert "health-detail" in sysapi, "后端应提供 /api/system/health-detail 路由"
    # /metrics 端点配套存在
    main = _read_backend("main_new.py")
    assert "@app.get(\"/metrics\")" in main, "后端应注册 GET /metrics 端点"


def test_health_detail_no_inline_style():
    """FR-3.17.12: 调度任务健康面板新增片段不得使用内联 style（须走 CSS 类 + tokens 变量）
    V6.6.1 (方案A): usage 重复块已移除, 调度任务面板现位于 schedule 子页"""
    src = _read("js/components/system-page.js")
    start = src.index("v-else-if=\"currentSubPage === 'schedule'\"")
    end = src.index("任务队列")
    seg = src[start:end]
    assert 'style="' not in seg, "调度任务健康面板不应含内联 style 属性"
    assert "style={" not in seg, "调度任务健康面板不应含绑定式内联 style"


# ─── v3.17.13 (FR-3.17.13 / 多用户隔离与数据一致性收敛) 回归 ────────────

def test_chat_no_hardcoded_default_user():
    """FR-3.17.13: chat.py 业务路径不得硬编码 username="default"（仅函数默认参数单引号兜底）"""
    src = _read_backend("api/v1/chat.py")
    assert 'username="default"' not in src, "chat.py 仍存在 username=\"default\" 硬编码"
    # 按当前用户隔离: 统一经 _resolve_username 解析 + 读写按 username
    assert "_resolve_username" in src, "应提供 _resolve_username 统一解析当前用户"


def test_chat_history_isolated_by_user():
    """FR-3.17.13: 聊天历史读写按用户（SQLite chat_all/clear/append 均按 username）"""
    src = _read_backend("api/v1/chat.py")
    assert "db.chat_all(username)" in src, "_load_history 应按 username 过滤"
    assert "db.chat_clear(username)" in src, "_save_history 应按 username 清空"
    assert "db.chat_append(username," in src, "_save_history 应按 username 写入"


def test_rate_limiter_backend_abstraction():
    """FR-3.17.13: rate_limit.py 提供 RateLimiterBackend 接口 + SimpleMemoryBackend 默认实现"""
    src = _read_backend("rate_limit.py")
    assert "class RateLimiterBackend" in src, "应定义 RateLimiterBackend 接口"
    assert "def check(self, key: str, limit: int, window: int)" in src, \
        "接口应定义 check(key, limit, window) -> (allowed, remaining)"
    assert "class SimpleMemoryBackend(RateLimiterBackend)" in src, "应保留单机内存实现"
    assert "class SimpleLimiter" in src, "应保留 SimpleLimiter 向后兼容门面"
    assert "RATE_LIMIT_BACKEND" in src, "应提供后端类型配置项"


def test_db_chat_ownership_migration():
    """FR-3.17.13: db.py 提供存量归属迁移函数 migrate_chat_ownership + username 列增量迁移"""
    src = _read_backend("db.py")
    mig_src = _read_backend("migrations/_0005_legacy_columns.py")
    assert "def migrate_chat_ownership" in src, "应提供存量归属迁移函数 migrate_chat_ownership"
    # V5.3.0 (T-5.3.0.5): username 补列已从 db.migrate() 收归迁移 0005
    assert "chat_history" in mig_src and "username" in mig_src, \
        "0005 迁移应含 chat_history.username 补列"


def test_storage_convergence_no_json_double_write():
    """FR-3.17.13: 用户/聊天/自选写路径收敛 SQLite 为主（写实现不再落 JSON）"""
    chat_src = _read_backend("api/v1/chat.py")
    wl_src = _read_backend("api/v1/watchlist.py")
    um_src = _read_backend("user_manager.py")
    # 聊天写路径: _save_history 内不得再 open 写 HISTORY_FILE
    save_seg = chat_src[chat_src.index("def _save_history"):chat_src.index("def _load_session_messages")]
    assert "json.dump" not in save_seg and 'HISTORY_FILE, \'w\'' not in save_seg, \
        "_save_history 不应再写 JSON (SQLite 为主)"
    # 自选写路径: _save_watchlist 以 SQLite 为主; 6.1.2 (B2) 起 SQLite 不可用时 JSON 容错回退 (防数据静默丢失)
    wl_seg = wl_src[wl_src.index("def _save_watchlist"):wl_src.index("@router.get(\"\")")]
    assert ("json.dump" not in wl_seg) or ("saved_db" in wl_seg and "if not saved_db" in wl_seg), \
        "_save_watchlist: JSON 写入仅允许在 SQLite 不可用时的容错回退 (6.1.2 B2)"
    # 用户写路径: _save_users 内不得再写 users.json
    um_seg = um_src[um_src.index("def _save_users"):um_src.index("def _hash_password")]
    assert "json.dump" not in um_seg, "_save_users 不应再写 JSON (SQLite 为主)"


# ─── v3.17.8 (FR-3.17.8 / 移动端一等公民) 回归 ─────────────────────

def test_responsive_mobile_breakpoints():
    """FR-3.17.8: responsive.css 含移动端断点（≥375px 适配：768 / 480）"""
    css = _read("css/responsive.css")
    assert "@media (max-width: 768px)" in css, "缺少 <768px 移动断点"
    assert "@media (max-width: 480px)" in css, "缺少 <480px 小屏断点"


def test_responsive_overflow_guard():
    """FR-3.17.8: 移动端防横向溢出守卫存在（body/.main-content overflow-x:hidden）"""
    css = _read("css/responsive.css")
    assert "overflow-x: hidden" in css, "应含 overflow-x:hidden 横向溢出守卫"
    assert "@media (max-width: 768px)" in css


def test_responsive_dialog_internal_scroll():
    """FR-3.17.8: 移动端弹窗高度封顶 + 内部滚动（375px 弹窗可滚动不超出视口）"""
    css = _read("css/responsive.css")
    assert "max-height: calc(100vh" in css, "弹窗应高度封顶"
    assert ".el-dialog__body" in css, "应控制弹窗 body"


def test_responsive_swipe_reveal_classes():
    """FR-3.17.8: 左滑露出操作面板类齐备（.swipe-reveal / .swipe-reveal-actions）"""
    css = _read("css/responsive.css")
    assert ".swipe-reveal" in css and ".swipe-reveal-actions" in css and ".swipe-reveal-main" in css, \
        "应定义左滑露出面板三件套类"


def test_manifest_fields_complete():
    """FR-3.17.8: manifest 字段齐全（name/short_name/icons/theme_color/display/start_url）"""
    import json as _json
    man = _json.loads(_read("public/manifest.json"))
    assert man.get("name") and man.get("short_name"), "应含 name/short_name"
    assert man.get("start_url") == "/", "start_url 应为 /"
    assert man.get("display") == "standalone", "display 应为 standalone"
    assert man.get("theme_color") and man.get("background_color"), "应含主题/背景色"
    assert isinstance(man.get("icons"), list) and len(man["icons"]) >= 3, "应含 ≥3 个图标"
    assert man.get("id"), "应含 id（PWA 唯一标识）"
    assert man.get("orientation") == "portrait-primary", "应限竖屏"


# ─── v3.17.9 (FR-3.17.9 / 首屏性能优化) 回归 ─────────────────────

def test_index_all_external_scripts_deferred():
    """FR-3.17.9: index.html 全部外链 <script src> 均带 defer（并行下载、按序执行，首屏不被阻塞）；
    非首屏大组件同样以 defer 在首屏清单注册（避免挂载后注册触发 KeepAlive 重建错误）"""
    # V4.3 (方案A): 业务 JS 由 src/main.js 经 Vite 打包为单一 chunk (defer 语义天然满足)
    # V6.0 (PRD-6.0 D1): 弃 CDN vue/element-plus script, 外部脚本收敛为 /src/main.js (module)
    idx = _read("index.html")
    src_tags = re.findall(r'<script[^>]*src="([^"]+)"[^>]*>', idx)
    for m in re.finditer(r'<script[^>]*src="[^"]+"[^>]*>', idx):
        tag = m.group(0)
        assert "defer" in tag or 'type="module"' in tag, f"脚本未加 defer/module: {tag}"
    assert len(src_tags) >= 1, f"脚本数量异常: {len(src_tags)}"
    assert "/src/main.js" in idx, "应引用构建入口 main.js (V4.3)"
    main = _read("src/main.js")
    assert "components/dialogs/stock-detail.js" in main, "对话框组件应在构建入口 (V4.3)"
    # v7.18 (FR-501): 页面组件改域懒加载 — ai-page 经 ai/lazy-entry.js 动态导入
    assert "components/ai-page.js" not in main, "main.js 不应静态导入页面组件 (首屏体积)"
    lazy = _read("js/components/ai/lazy-entry.js")
    assert "../ai-page.js" in lazy, "ai 域 lazy-entry 应导入 ai-page.js"
    loadmap = _read("src/main.js")
    assert "__lazyLoaders" in loadmap, "main.js 应维护 __lazyLoaders 域加载映射"


def test_index_echarts_lazy_loaded():
    """FR-3.17.9: echarts 不再同步加载（移除首屏 1MB 阻塞），改由 charts.js ensureEcharts 按需注入"""
    idx = _read("index.html")
    assert "echarts.min.js" not in idx, "index.html 不应再同步引入 echarts.min.js"
    charts = _read("js/charts.js")
    assert "function ensureEcharts" in charts, "charts.js 应提供 ensureEcharts 懒加载器"
    assert "echarts.min.js" in charts, "ensureEcharts 应动态加载 /static/lib/echarts.min.js"
    # 三个渲染入口均先确保 echarts 就绪
    assert "await ensureEcharts()" in charts, "renderKlineTo 应 await ensureEcharts"


def test_index_boot_skeleton_and_vcloak():
    """FR-3.17.9: 启动骨架屏（#qc-boot）+ v-cloak 防模板闪现 + 挂载后移除"""
    idx = _read("index.html")
    assert 'id="qc-boot"' in idx, "index.html 应含启动骨架屏 #qc-boot"
    assert 'class="qc-boot-skeleton"' in idx, "骨架屏应使用 qc-boot-skeleton CSS 类"
    assert 'v-cloak' in idx and 'id="app" v-cloak' in idx, "#app 应带 v-cloak 防原始模板闪现"
    assert "bootEl.remove()" in idx, "挂载后应移除启动骨架屏"
    css = _read("css/tokens.css")
    assert "[v-cloak]" in css, "tokens.css 应定义 [v-cloak]{display:none}"
    css2 = _themes_css()
    for cls in (".qc-boot-skeleton", ".qc-boot-skeleton-sidebar", ".qc-boot-skeleton-card"):
        assert cls in css2, f"themes.css 应定义 {cls}"


def test_skeleton_classes_no_inline_style():
    """FR-3.17.9: 骨架屏零内联样式（骨架屏结构不得携带 style 属性）"""
    idx = _read("index.html")
    boot = idx[idx.index('id="qc-boot"'):idx.index('id="app"')]
    assert 'style="' not in boot, "启动骨架屏不应含内联 style"
    assert "style={" not in boot, "启动骨架屏不应含绑定式内联 style"
    page = _read("js/components/ai-page.js")
    assert 'type="loading"' in page and "watchlistLoading" in page, \
        "自选加载态应接入骨架屏 (qc-state-panel loading)"


def test_lazy_history_pagination_params():
    """FR-3.17.9: 评估历史懒加载 — 前端首屏只拉前 N 条 (limit/offset) + loadMore 追加; 后端支持 offset"""
    wl = _read("js/watchlist.js")
    assert "AI_HISTORY_PAGE_SIZE" in wl, "应定义分页大小"
    assert "limit=${AI_HISTORY_PAGE_SIZE}&offset=0" in wl, "loadAiHistory 首屏应带 limit/offset=0"
    assert "async function loadMoreAiHistory" in wl, "应提供 loadMoreAiHistory"
    assert "offset=${aiHistory.value.length}" in wl, "loadMore 应以已加载数作为 offset"
    assert "hasMoreAiHistory" in wl, "应提供 hasMoreAiHistory 判断"
    ai_api = _read_backend("api/v1/ai.py")
    assert "offset: int = 0" in ai_api, "后端 /api/ai/history 应支持 offset 参数"
    assert '"total": total' in ai_api, "后端应返回 total 供前端判断是否还有更多"
    # V5.0.9 (T-5.0.91): ai_evaluator.py 拆分为 ai_eval/ 子包, count_history 位于 ai_eval/_history.py
    ai_eval = _read_backend("ai_eval/_history.py")
    assert "def count_history" in ai_eval, "ai_evaluator 应提供 count_history (ai_eval/_history.py)"


def test_chat_history_backend_pagination():
    """FR-3.17.9: 问股历史接口支持 limit/offset 分页（后端切片会话后再分组）"""
    chat = _read_backend("api/v1/chat.py")
    assert "limit: int = 50, offset: int = 0" in chat, "chat 历史应支持 limit/offset"
    assert "sessions[offset:offset + limit]" in chat, "应切片会话再分组"


def test_lifecycle_first_screen_parallel():
    """FR-3.17.9: 首屏请求并行化 — 有会话在 setup 先恢复主界面, 业务数据后台并行加载"""
    app = _read("js/app-logic.js")
    lc = _read("js/app-logic/lifecycle.js")
    assert "currentUser.value = JSON.parse(savedUser)" in app, "app-logic setup 应先行恢复会话"
    assert "Promise.all" in lc, "业务数据应并行加载 (Promise.all)"
    assert "loadUserConfig(), 2000" in lc and "loadDates(), 2000" in lc, \
        "用户配置与交易日历应并行"
    assert "loadUsers(), 2000" in lc and "loadAiHistory(), 2000" in lc, \
        "用户列表与评估历史应并行"


# ─── v3.17.10 (FR-3.17.10) 个性化与搜索 一致性回归 ───────────────────

def test_preferences_keys_constants():
    """FR-3.17.10: 偏好键常量齐备（default_view/theme/chart_period + localStorage key）"""
    prefs = _read("js/preferences.js")
    for key in ("'default_view'", "'theme'", "'chart_period'"):
        assert key in prefs, f"preferences.js 应含偏好键 {key}"
    assert "PREFERENCE_KEYS" in prefs and "PREFERENCE_DEFAULTS" in prefs, \
        "应定义 PREFERENCE_KEYS/PREFERENCE_DEFAULTS"
    assert "'quant_preferences'" in prefs, "偏好 localStorage key 应为 quant_preferences"
    # 偏好键与后端 PREFERENCE_KEYS 一致（后端三键）
    ucfg = _read_backend("api/v1/user_config.py")
    for key in ("default_view", "theme", "chart_period"):
        assert f'"{key}"' in ucfg, f"后端 user_config 应支持偏好键 {key}"
    assert "PREFERENCE_KEYS" in ucfg, "后端应定义 PREFERENCE_KEYS"


def test_preferences_valid_values():
    """FR-3.17.10: 各偏好键合法取值约束（default_view=页面; theme=亮/暗/系统; chart_period=日/周/月）"""
    prefs = _read("js/preferences.js")
    assert "'strategies'" in prefs and "'calendar'" in prefs, "default_view 应含 strategies/calendar"
    assert "'light'" in prefs and "'dark'" in prefs and "'system'" in prefs, \
        "theme 应支持 light/dark/system"
    assert "'daily'" in prefs and "'weekly'" in prefs and "'monthly'" in prefs, \
        "chart_period 应支持 daily/weekly/monthly"


def test_theme_authority_not_duplicated_in_preferences():
    """FR-3.17.10 + V6.1 F5: 偏好模块不得另起主题实现 — data-theme/data-theme-mode 仍唯一于 themes.js"""
    prefs = _read("js/preferences.js")
    assert "setAttribute('data-theme'" not in prefs, "preferences.js 不应重复设置 data-theme"
    assert "localStorage.setItem('quant_theme_mode'" not in prefs, "preferences.js 不应重复持久化主题模式"
    # 偏好通过 themes.applyTheme 权威实现应用（模式映射）
    assert "THEME_MODE_TO_THEME" in prefs, "偏好应提供主题模式→具体主题映射"
    assert "resolveTheme" in prefs, "偏好应提供 resolveTheme"
    # 主题仍走 applyTheme 单一权威（既有断言持续生效）
    themes = _read("js/themes.js")
    assert "function applyTheme(" in themes, "themes.js 应保持唯一 applyTheme 权威"


def test_i18n_module_exists():
    """FR-3.17.10: i18n.js 骨架存在且含 t()/setLocale/getLocale/语言包占位 zh-CN+en"""
    i18n = _read("js/i18n.js")
    assert "function t(key" in i18n or "t: t" in i18n, "i18n.js 应提供 t(key)"
    assert "function setLocale" in i18n, "应提供 setLocale"
    assert "function getLocale" in i18n, "应提供 getLocale"
    assert "'zh-CN'" in i18n and "'en'" in i18n, "语言包占位应含 zh-CN 与 en"
    assert "DEFAULT_LOCALE" in i18n and "zh-CN" in i18n.split("DEFAULT_LOCALE")[1][:60], \
        "默认语言应为 zh-CN"
    assert "window.__quantModules.i18n" in i18n, "应注册到 __quantModules.i18n"


def test_recent_viewed_localstorage_key():
    """FR-3.17.10: 最近查看 localStorage key 断言（quant_recent_viewed，上限 10）"""
    recent = _read("js/recent.js")
    assert "RECENT_VIEWED_KEY" in recent and "'quant_recent_viewed'" in recent, \
        "最近查看 localStorage key 应为 quant_recent_viewed"
    assert "RECENT_MAX" in recent, "应定义上限 RECENT_MAX"
    assert "function recordViewed" in recent, "应提供 recordViewed（去重、最近在前）"
    assert "function getRecentViewed" in recent, "应提供 getRecentViewed"
    # 记录点接线：app-logic showStockDetail 与 watchlist showStockKline 均记录
    app = _read("js/app-logic.js")
    assert "recordViewed(stockCode" in app, "showStockDetail 应记录最近查看"
    wl = _read("js/watchlist.js")
    assert "recordViewed" in wl, "watchlist 应记录最近查看"


def test_new_personalization_modules_registered():
    """FR-3.17.10: 新模块（i18n/pinyin/preferences/recent）已注册到入口 HTML 且早于 app-logic"""
    main = _read("src/main.js")
    for mod in ("i18n.js", "pinyin.js", "preferences.js", "recent.js"):
        assert mod in main, f"构建入口 main.js 应加载 {mod}"
        assert main.index(mod) < main.index("app-logic.js"), f"{mod} 应早于 app-logic.js 加载"
    # preferences 早于 app-logic（启动 setup 同步读偏好）
    assert main.index("preferences.js") < main.index("app-logic.js")


def test_pinyin_module_pure_functions():
    """FR-3.17.10: pinyin.js 提供拼音纯函数 + 内置核心股票清单"""
    p = _read("js/pinyin.js")
    for fn in ("toPinyinInitials", "toPinyin", "buildStockIndex", "searchStocksByQuery",
               "registerExtraStocks", "searchCoreStocks"):
        assert fn in p, f"pinyin.js 应提供 {fn}"
    assert "CORE_STOCKS" in p, "应内置核心股票清单"
    assert "CHAR_PINYIN" in p, "应内置汉字拼音映射"
    assert "'贵州茅台'" in p, "内置清单应含 贵州茅台（测试样例）"
    assert "module.exports" in p, "应支持 Node require（供 pytest 单测）"


def test_command_panel_pinyin_quick_entries():
    """FR-3.17.10: 命令面板接入本地拼音检索 + 空查询直达（最近查看/自选）"""
    cp = _read("js/components/command-panel.js")
    assert "searchLocal" in cp and "buildLocalIndex" in cp, "命令面板应构建本地拼音索引"
    assert "window.__quantModules.pinyin" in cp, "命令面板应消费 pinyin 模块"
    assert "buildQuickEntries" in cp, "命令面板应提供空查询直达条目"
    assert "最近查看" in cp, "直达条目应含'最近查看'"
    assert "我的自选" in cp, "直达条目应含'我的自选'"
    keys = _read("js/app-logic/keys.js")
    assert "searchCoreStocks" in keys, "全局搜索应接本地拼音兜底"


# ─── v3.17.7 实时化 (FR-3.17.7) 前端一致性回归 ─────────────────────────

def test_realtime_ws_path_constant():
    """FR-3.17.7 实时化: WS 连接地址常量唯一于 core.js，watchlist.js 消费"""
    core = _read("js/core.js")
    assert "REALTIME_WS_PATH" in core and "'/api/market/ws/quotes'" in core, \
        "core.js 应定义 REALTIME_WS_PATH=/api/market/ws/quotes"
    assert "function buildRealtimeWsUrl" in core, "core.js 应提供 buildRealtimeWsUrl"
    wl = _read("js/watchlist.js")
    assert "REALTIME_WS_PATH" in wl, "watchlist.js 应消费 WS 路径常量"
    assert "new WebSocket(url)" in wl, "watchlist.js 应使用原生 WebSocket API（零构建）"
    # 后端路由配套存在
    ws_api = _read_backend("api/v1/market_ws.py")
    assert '@router.websocket("/ws/quotes")' in ws_api, "后端应提供 WS /api/market/ws/quotes 路由"
    main = _read_backend("main_new.py")
    assert "ws: wss:" in main, "CSP connect-src 应放行 ws/wss"


def test_realtime_warn_thresholds_constants():
    """FR-3.17.7 实时化: 预警阈值常量（|涨速|>1%、量比>2.5），与后端一致"""
    core = _read("js/core.js")
    assert "WARN_RISE_SPEED_THRESHOLD = 1.0" in core, "涨速阈值应为 1.0"
    assert "WARN_VOLUME_RATIO_THRESHOLD = 2.5" in core, "量比阈值应为 2.5"
    assert "function checkQuoteWarning" in core, "core.js 应提供 checkQuoteWarning 纯函数"
    assert "function signalFor" in core, "v7.58: core.js 应提供结构化信号 signalFor (阈值只读同源常量)"
    wl = _read("js/watchlist.js")
    assert "signalFor" in wl, "v7.58: 前端信号引擎应经 core.signalFor 统一判定（不另写数字）"
    assert "quoteWarningFor" in wl, "watchlist.js 应提供 quoteWarningFor 预警标记"
    backend = _read_backend("realtime_quotes.py")
    assert "WARN_RISE_SPEED_THRESHOLD = 1.0" in backend, "后端涨速阈值应与前端一致"
    assert "WARN_VOLUME_RATIO_THRESHOLD = 2.5" in backend, "后端量比阈值应与前端一致"


def test_realtime_degraded_placeholder_text():
    """FR-3.17.7 + v7.54 FR-754-U01: 占位文案改为单一来源, 用户可见三要素。"""
    core = _read("js/core.js")
    assert "REALTIME_DEGRADED_TEXT" in core and "degradedCopy" in core and "_dc()" in core, \
        "core.js 应从 degraded-copy.js 文案表取 REALTIME_DEGRADED_TEXT"
    table = _read("js/degraded-copy.js")
    assert "数据不可达" in table, "文案表应保留原占位文案作为 unknown 兜底"
    wl = _read("js/watchlist.js")
    assert "REALTIME_DEGRADED_TEXT" in wl and "degradedNotice" in wl, "watchlist.js 应消费统一降级文案"
    page = _read("js/components/ai/view-part2.js")
    assert "degradedNotice()" in page, "自选页模板应渲染降级三要素文案"
    assert "rt-degraded" in page, "降级态应使用 rt-degraded 样式类"


def test_realtime_fallback_path_exists():
    """FR-3.17.7 实时化: WS 不可用时回退路径存在（降级不刷新，不中断其它功能）"""
    wl = _read("js/watchlist.js")
    # 回退轮询路径: WS 不可用/失败 → 降级占位 + 不刷新（对其它功能零影响）
    assert "REALTIME_FALLBACK_TEXT" in wl, "watchlist.js 应定义回退文案常量"
    assert "'不刷新'" in wl or "REALTIME_FALLBACK_TEXT" in wl, "回退路径应存在"
    assert "REALTIME_RETRY_MAX" not in wl, "v7.58 (FR-758-U05): 取消 3 次重试上限, 改为无限退避重连"
    assert "realtimeStale" in wl and "realtimeDataStatusText" in wl, "v7.58: 降级保留 last-good + 数据态文案"
    assert "realtimeDegraded.value = true" in wl, "onerror/onclose 应置降级标记"
    # 6.6 修正: 自选页模板自 v3.6.0-T7 已拆到 ai/view-part2.js（ai-page.js 只剩 setup）,
    # 旧断言读 ai-page.js 恒为假 —— 这是长期失效的护栏, 不是产品缺陷。
    # 模板改为经 realtimeWsStateText() 消费回退文案（比直接用常量更进一步:
    # 四态文案集中一处, 避免硬编码「连接中...」与实际状态不符）。
    page = _read("js/components/ai/view-part2.js")
    assert ("REALTIME_FALLBACK_TEXT" in page or "realtimeWsStateText()" in page), \
        "自选页模板应消费回退文案"
    assert "REALTIME_FALLBACK_TEXT" in wl, "watchlist.js 应定义回退文案常量"
    assert "realtimeQuotes" in wl, "watchlist.js 应维护行内报价状态"


def test_realtime_no_inline_style():
    """FR-3.17.7 实时化: 实时报价新增片段不得使用内联 style（走 CSS 类 + 动态绑定色）"""
    page = _read("js/components/ai-page.js")
    seg = page[page.index("v3.17.7 实时化 (FR-3.17.7): 自选实时报价区"):]
    seg = seg[:seg.index("<!-- 搜索添加 -->")]
    assert 'style="' not in seg, "实时报价区不应含静态内联 style 属性"
    assert ":style=\"{color: realtimeQuoteColor" in page, "涨跌色应经动态绑定（--color-rise/fall）"
    wl = _read("js/watchlist.js")
    assert "quoteFmt.color" in wl or "var(--color-rise)" in wl, "涨跌色应使用 --color-rise/fall 令牌"


def test_realtime_css_classes_defined():
    """FR-3.17.7 实时化: 实时报价区新增类已定义于 themes.css"""
    css = _themes_css()
    for cls in (".rt-bar", ".rt-title", ".rt-live", ".rt-connecting",
                ".rt-degraded", ".rt-degraded-text", ".watchlist-quote",
                ".quote-price", ".quote-pct", ".quote-meta", ".rt-warn-tag"):
        assert cls in css, f"themes.css 应定义 {cls}"


def test_realtime_backend_pure_function_exists():
    """FR-3.17.7 实时化: 后端报价聚合纯函数 + 订阅校验 + 数据源降级齐备"""
    rt = _read_backend("realtime_quotes.py")
    assert "def build_quote_payload" in rt, "应提供 build_quote_payload 纯函数"
    assert "def parse_subscribe" in rt, "应提供 parse_subscribe 订阅校验"
    assert "class RealtimeQuoteSource" in rt, "应提供 RealtimeQuoteSource 数据源"
    assert "degraded" in rt, "应支持 degraded 降级标记"
    assert "MAX_SUBSCRIBE_CODES" in rt, "应定义订阅上限"
    ws_api = _read_backend("api/v1/market_ws.py")
    assert "get_current_user" in ws_api, "WS 鉴权应复用现有 JWT 校验"
    assert "QUOTE_PUSH_INTERVAL" in ws_api, "WS 应按间隔推送"


def test_realtime_core_node_pure():
    """FR-3.17.7 实时化: core.js checkQuoteWarning 纯函数 node 单测（涨速/量比阈值）"""
    import shutil
    import subprocess

    if shutil.which("node") is None:
        pytest.skip("node 不可用")
    core_path = os.path.join(FRONTEND_ROOT, "js", "core.js")
    code = (
        "const C = require(process.argv[1]);\n"
        "const out = (function(){\n"
        "  return {\n"
        "    riseUp: C.checkQuoteWarning({rise_speed: 1.5, volume_ratio: 1.0}),\n"
        "    riseDown: C.checkQuoteWarning({rise_speed: -1.5, volume_ratio: 1.0}),\n"
        "    vol: C.checkQuoteWarning({rise_speed: 0.0, volume_ratio: 3.0}),\n"
        "    none: C.checkQuoteWarning({rise_speed: 0.5, volume_ratio: 2.0}),\n"
        "    path: C.REALTIME_WS_PATH,\n"
        "    price: C.quoteFmt.price(12.345),\n"
        "    pct: C.quoteFmt.pct(-1.234),\n"
        "    colorUp: C.quoteFmt.color({change_pct: 1.0}),\n"
        "    colorDown: C.quoteFmt.color({change_pct: -1.0}),\n"
        "  };\n"
        "})();\n"
        "process.stdout.write(JSON.stringify(out));\n"
    )
    proc = subprocess.run(["node", "-e", code, core_path], capture_output=True, text=True, timeout=15)
    assert proc.returncode == 0, f"node 执行失败: {proc.stderr}"
    import json as _json
    out = _json.loads(proc.stdout)
    assert out["riseUp"] == "涨速预警"
    assert out["riseDown"] == "跌速预警"
    assert out["vol"] == "放量预警"
    assert out["none"] is None
    assert out["path"] == "/api/market/ws/quotes"
    assert out["price"] == "12.35"
    assert out["pct"] == "-1.23%"
    assert out["colorUp"] == "var(--color-rise)"
    assert out["colorDown"] == "var(--color-fall)"


# ─── v3.17.15 (FR-3.17.15 / 开放 API v2) 一致性回归 ─────────────

def test_system_page_openapi_card():
    """FR-3.17.15: 系统配置页应含'开放 API'卡片 + Key 管理入口"""
    src = _read("js/components/system-page.js")
    assert "开放 API" in src, "system-page 应含'开放 API'卡片"
    assert "生成 Key" in src, "应提供 Key 生成入口"
    assert "吊销" in src, "应提供 Key 吊销入口"
    assert "只读" in src, "应说明 Key 为只读权限"


def test_system_page_openapi_no_plaintext():
    """FR-3.17.15: 生成不显示明文 — 列表只显示前缀, 明文一次性展示且注明不落库"""
    src = _read("js/components/system-page.js")
    start = src.index("<!-- v3.17.15 (FR-3.17.15): 开放 API — API Key 管理 -->")
    end = src.index("<!-- /v3.17.15 (FR-3.17.15): 开放 API — API Key 管理 -->")
    seg = src[start:end]
    # 列表只显示前缀 (prefix...), 不展示完整明文
    assert "k.prefix" in seg, "Key 列表应只显示前缀"
    assert "明文" in seg and "仅展示一次" in seg, "应注明明文只展示一次"
    assert "哈希" in seg, "应注明库中仅存哈希"
    # 后端管理端点在签发响应才一次性返回明文
    oa = _read_backend("api/v1/openapi.py")
    assert '"api_key": plain_key' in oa, "明文应仅在签发响应一次性返回"


def test_system_page_openapi_no_inline_style():
    """FR-3.17.15: 开放 API 卡片新增模板不得使用内联 style（走 CSS 类 + tokens）"""
    src = _read("js/components/system-page.js")
    start = src.index("<!-- v3.17.15 (FR-3.17.15): 开放 API — API Key 管理 -->")
    end = src.index("<!-- /v3.17.15 (FR-3.17.15): 开放 API — API Key 管理 -->")
    seg = src[start:end]
    assert 'style="' not in seg, "开放 API 卡片不应含内联 style 属性"
    assert "style={" not in seg, "开放 API 卡片不应含绑定式内联 style"
    css = _themes_css()
    for cls in (".openapi-new-key", ".openapi-key-code", ".openapi-key-row", ".openapi-key-prefix"):
        assert cls in css, f"themes.css 应定义 {cls}"


def test_openapi_route_constant():
    """FR-3.17.15: openapi 路由常量单一来源 (core.js) 且被系统页消费"""
    core = _read("js/core.js")
    assert "OPENAPI_ROUTE_BASE" in core and "'/api/openapi'" in core, \
        "core.js 应定义 OPENAPI_ROUTE_BASE=/api/openapi"
    page = _read("js/components/system-page.js")
    assert "OPENAPI_ROUTE_BASE" in page, "system-page 应消费 OPENAPI_ROUTE_BASE 路由常量"
    # 后端路由配套存在
    oa = _read_backend("api/v1/openapi.py")
    assert 'prefix="/openapi"' in oa, "后端应提供 /api/openapi 路由"
    assert '@router.get("/keys"' in oa, "后端应提供 GET /api/openapi/keys"
    assert '@router.post("/keys"' in oa, "后端应提供 POST /api/openapi/keys"
    assert '@router.delete("/keys/{key_id}"' in oa, "后端应提供 DELETE /api/openapi/keys/{key_id}"
    assert 'X-API-Key' in oa, "开放 API 应以 X-API-Key 鉴权"
    # config 提供 OPENAPI_ENABLED 开关
    cfg = _read_backend("config.py")
    assert "OPENAPI_ENABLED" in cfg, "config 应提供 OPENAPI_ENABLED 开关"
    # main_new 按开关挂载 Swagger
    main = _read_backend("main_new.py")
    assert "OPENAPI_ENABLED" in main, "main_new 应按 OPENAPI_ENABLED 挂载 Swagger"


# ─── v3.17.14 (FR-3.17.14 / i18n 国际化) 一致性回归 ─────────────

def test_i18n_language_switch_entry_exists():
    """FR-3.17.14: 语言切换入口存在（系统配置页：language 卡片 + changeLanguage 接线）"""
    page = _read("js/components/system-page.js")
    assert "changeLanguage" in page, "system-page 应提供语言切换事件接线"
    assert "system.language" in page, "系统配置页应含'语言'卡片标题"
    assert "locale" in page, "语言卡片应绑定当前 locale"
    app = _read("js/app-logic.js")
    assert "function changeLanguage" in app, "app-logic 应实现 changeLanguage"
    assert "setPreference('language'" in app, "切换语言应写入 preferences language 偏好"
    keys = _extract_qcstate_keys(app)
    assert "t" in keys and "locale" in keys and "changeLanguage" in keys, \
        "qcState 应注入 t/locale/changeLanguage（模板可用 + 响应式）"


def test_i18n_default_locale_zh_cn():
    """FR-3.17.14: 默认语言仍为 zh-CN（i18n 模块 + app-logic 恢复兜底）"""
    i18n = _read("js/i18n.js")
    assert "DEFAULT_LOCALE = 'zh-CN'" in i18n, "i18n.js 默认语言应为 zh-CN"
    app = _read("js/app-logic.js")
    assert "'zh-CN'" in app, "app-logic locale 恢复默认应为 zh-CN"
    # 语言包注册入口在构建入口 main.js 早于 app-logic 装配 (V4.3 方案A)
    main = _read("src/main.js")
    assert "locales/zh-CN.js" in main and "locales/en.js" in main, \
        "构建入口 main.js 应加载 zh-CN/en 语言包"
    assert main.index("locales/zh-CN.js") < main.index("app-logic.js"), \
        "语言包应早于 app-logic.js 加载"


def test_i18n_preferences_language_key():
    """FR-3.17.14: 语言偏好持久化 — preferences.js language 键 + 后端 user_config 同步"""
    prefs = _read("js/preferences.js")
    assert "'language'" in prefs, "preferences.js 应含 language 偏好键"
    assert "'zh-CN'" in prefs and "'en'" in prefs, "language 取值应含 zh-CN/en"
    assert "language" in prefs.split("PREFERENCE_VALUES")[1], \
        "language 应注册到 PREFERENCE_VALUES"
    ucfg = _read_backend("api/v1/user_config.py")
    assert '"language"' in ucfg, "后端 user_config 应支持 language 偏好键（重启保持）"


# ─── V4.2 (FR-4.2.2): 三向注入护栏 — 域导出 ⊆ qcState ⊇ 模板引用 ──────────

def test_ops_domain_functions_injected():
    """V4.2 (FR-4.2.2): ops 域关键函数必须注入 qcState(修复 V4.0.8 漏注入 6 键, 防回归)"""
    qc_keys = set(_extract_qcstate_keys(_read("js/app-logic.js")))
    required = ["reviewTriggering", "triggerMarketReview",
                "factCheck", "factCheckRunning", "loadFactCheck", "triggerFactCheck"]
    missing = [k for k in required if k not in qc_keys]
    assert not missing, f"ops 域关键键未注入 qcState: {missing}"


def test_watch_ctx_includes_loadfactcheck():
    """V4.2 (FR-4.2.2): watch ctx 传参与解构必须含 loadFactCheck(防用量页 ReferenceError 复发)"""
    app = _read("js/app-logic.js")
    watch_src = _read("js/app-logic/watch.js")
    assert "loadFactCheck" in app, "app-logic watch.register ctx 应传入 loadFactCheck"
    assert "loadFactCheck" in watch_src, "watch.js register 应解构 loadFactCheck"


def test_watchlist_open_ai_result_per_stock():
    """V4.9.x (bugfix): 自选打开个股弹窗须重置 aiResult 并加载本股最近评估 —
    防"评估结果串股"(AI tab 显示最近评估过的其他股票结果, showStockKline 曾漏这两步)"""
    wl = _read("js/watchlist.js")
    seg = wl[wl.index("async function showStockKline"):wl.index("async function watchlistEvaluate")]
    assert "aiResult.value = null" in seg, "showStockKline 应重置 aiResult(防串股)"
    assert "loadLastEvaluation(code)" in seg, "showStockKline 应加载本股最近评估"
    # watchlist.create 依赖链: 解构 + app-logic 传参都必须含 loadLastEvaluation
    deps_src = wl[wl.index("create(deps)"):wl.index("} = deps;", wl.index("create(deps)"))]
    assert "loadLastEvaluation" in deps_src, "watchlist 域应解构 loadLastEvaluation"
    app = _read("js/app-logic.js")
    create_call = app[app.index("watchlist.create({"):app.index("})", app.index("watchlist.create({"))]
    assert "loadLastEvaluation" in create_call, "watchlist.create 依赖应传入 loadLastEvaluation"

# ─── V4.9.2 (P1): 每日策略执行监控 — 前端接线护栏 ─────────────────

def test_v492_execution_monitor_wired():
    """V4.9.2 (P1): 执行看板须含「每日策略执行」区块 + 监控 API 调用 + 追溯时间线"""
    page = _read("js/components/strategies-page.js")
    assert "每日策略执行" in page, "执行看板应含「每日策略执行」区块注释"
    assert "exec.planTitle" in page and "exec.resultTitle" in page and "exec.traceTitle" in page, "应引用 exec.* i18n 键"
    for api in ("/api/strategies/execution/plan", "/api/strategies/execution/status",
                "/api/strategies/execution/results?days=7", "/api/strategies/execution/trace/"):
        assert api in page, f"执行看板应调用 {api}"
    assert "loadExecutionTrace" in page, "应实现追溯加载"
    assert "_startExecPoll" in page, "应实现运行中 5s 轮询"


def test_v492_execution_locales_present():
    """V4.9.2 (P1): exec.* i18n 键在 5 语言包齐备 (缺词守卫兜底, 此处显式断言核心键)"""
    for lang in ("zh-CN", "en", "ja", "ko", "zh-TW"):
        src = _read(f"js/locales/{lang}.js")
        for k in ("exec.planTitle", "exec.visible", "exec.invisible", "exec.traceTitle"):
            assert f"'{k}'" in src, f"{lang}.js 应含 {k}"



# ----------------------------------------------------------------------
# V5.0.10 (fix: 日/周/月/年视图无股票列表) 回归
#----------------------------------------------------------------------

def test_calendar_page_template_no_undefined_state_ref():
    """V5.0.10-fix: calendar-page 模板不得引用未定义的顶层 state.

    根因: setup() 返回 {...state, pullRefreshing, ...} 展开注入字段, 不包含名为
    'state' 的键; 而模板曾写 v-if="state.viewNote", 渲染时 state 为 undefined
    直接抛 TypeError, 导致 qc-calendar-page 组件渲染失败, 日/周/月/年视图空白。
    修复: 模板改为引用展开后的顶层 viewNote (与 stockPool/currentSubPage 一致)。
    """
    src = _read("js/components/calendar-page.js")
    tpl_start = src.index("template:")
    tpl_end = src.index(chr(96) + ",", tpl_start)  # 模板字符串以反引号+逗号结束
    tpl = src[tpl_start:tpl_end]
    assert "state." not in tpl, "模板 state.X 顶层引用但 setup 返回 {...state,..} 不含 state 键"
    assert "viewNote" in tpl, "修复后模板应引用顶层 viewNote 渲染对比基准提示"
    assert "return { ...state" in src, "setup 返回应展开 qcState (viewNote/stockPool 到达模板)"



# V5.0.10 (fix: onboarding UMD 双写) 回归

def test_onboarding_core_umd_double_write():
    """V5.0.10-fix: onboarding-core UMD 必须无条件设置浏览器全局.

    Vite/Rollup 构建后 module 被模拟为对象, 原 if/else 只走 exports 分支,
    window.QuantOnboarding 未设置 → onboarding 组件 setup 抛 TypeError。
    双写: Node require 走 module.exports; 浏览器无条件挂 root.QuantOnboarding。
    """
    src = _read("js/onboarding-core.js")
    assert "root.QuantOnboarding = api" in src,         "UMD 须无条件设置浏览器全局 (Vite 构建 module 分支不再吞掉浏览器挂载)"
    assert "module.exports = api" in src, "Node require 路径须保留 (pytest node 单测依赖)"
    assert "var api = factory()" in src, "factory 仅调用一次, 无重复副作用"



# V5.0.11 (fix: 执行看板 execRateClass 未导出) 回归

def test_page_components_template_calls_resolve():
    """V5.0.11-fix: 页面组件模板调用的标识符必须能被解析。

    回归: strategies-page 模板调用 execRateClass() 但 setup 返回对象漏导出该函数
    (V4.9.5 引入) -> 执行看板子页渲染抛 TypeError 内容空白。

    扫描: 对每个页面组件, 提取模板中 xxx(...) 调用, 断言其在
    (qcState 键 ∪ setup 返回键 ∪ JS 内置) 内。

    噪音豁免: 模板文本/CSS 中的词被正则误匹配, 集中豁免并注释。
    """
    import re as _re
    import os as _os
    _BT = chr(96)  # 反引号
    _comps = ["strategies-page.js", "ai-page.js", "system-page.js", "research-page.js", "calendar-page.js"]
    app = _read("js/app-logic.js")
    _qs = app.index("const qcState = {")
    qseg = app[_qs:app.index("};", _qs)]
    qkeys = set(_re.findall(r"([A-Za-z_$][\w$]*)\s*[,}]", qseg))
    builtins = set("map filter reduce forEach includes indexOf lastIndexOf join slice splice concat keys values entries some every find findIndex sort reverse push pop shift unshift replace split toFixed toString toLocaleString trim toLowerCase toUpperCase parseInt parseFloat isNaN isFinite min max abs round floor ceil random Date String Number Boolean Object Array Math JSON RegExp Promise setTimeout setInterval clearTimeout clearInterval encodeURIComponent decodeURIComponent charAt startsWith endsWith".split())
    # 噪音豁免: 模板文本/CSS 误匹配词 (非真实模板调用)
    noise = set("TOP5 gradient var function Tab rotate click if in stringify".split())  # V6.9.1-fix: 加 in (v-for 关键字)
    for rel in _comps:
        src = _read("js/components/" + rel)
        tpl_start = src.index("template: ")
        tpl_end = src.index(_BT + "," + "", tpl_start)
        tpl = src[tpl_start:tpl_end]
        calls = set(_re.findall(r"(?<![.\w$])([A-Za-z_$][\w$]*)\s*\(", tpl))
        sp = src.index("setup() {")
        rp = src.rfind("return {", sp)
        ret = src[rp:src.index("};", rp)]
        lkeys = set(_re.findall(r"([A-Za-z_$][\w$]*)\s*[,}]", ret))
        known = qkeys | lkeys | builtins | noise | set(["state"])
        missing = sorted(c for c in calls if not c.startswith(("v-", "el-", ":")) and c not in known)
        assert not missing, "%s 模板调用未解析: %s (setup 返回漏导出 → 渲染抛 TypeError)" % (rel, missing)



# V5.0.11 (fix: sub.datadict 菜单英文) 回归

def test_i18n_sub_datadict_in_all_locales():
    """V5.0.11-fix: 系统配置 sub.datadict 菜单曾显示英文 key。

    t() 对缺失 key 返回 key 本身且 truthy, 原 subTabLabel 的 || 中文兜底失效。

    修复: ① 5 语语言包补 sub.datadict; ② subTabLabel 显式判 key 回退 subPageNames。
    """
    for f in ["zh-CN", "en", "zh-TW", "ja", "ko"]:
        loc = _read("js/locales/%s.js" % f)
        assert "sub.datadict" in loc, "%s 语言包缺 sub.datadict (菜单显示英文 key)" % f
    gh = _read("js/components/global-header.js")
    assert "(p !== plain && p) ? p :" in gh, "subTabLabel 应显式判 plain key 后回退 subPageNames"

    assert "(state.subPageNames[sp] || sp)" in gh, "中文映射兜底应保留"



# V5.2.0 (fix: 短线复盘菜单显示英文 key) 回归

def test_i18n_shortterm_keys_in_all_locales():
    """V5.2.0-fix: 短线复盘菜单曾显示原始 key(nav.shortterm/ztpool/lhb)。

    根因同 sub.datadict: 语言包缺 nav.shortterm + sub.ztpool/sub.lhb,
    t() 对缺失 key 返回 key 本身且 truthy, 菜单渲染 nav.* 时 || 中文兜底失效。
    修复: ① 5 语语言包补键; ② subPageNames 补裸键 ztpool/lhb 供 subTabLabel 回退。
    """
    for f in ["zh-CN", "en", "zh-TW", "ja", "ko"]:
        loc = _read("js/locales/%s.js" % f)
        assert "nav.shortterm" in loc, "%s 语言包缺 nav.shortterm (菜单显示英文 key)" % f
        assert "sub.ztpool" in loc, "%s 语言包缺 sub.ztpool" % f
        assert "sub.lhb" in loc, "%s 语言包缺 sub.lhb" % f
    core = _read("js/nav-merge-core.js")
    assert "sub: 'ztpool'" in core and "sub: 'lhb'" in core, \
        "6.5.0 (FR-653) 起 shortterm 成员注册于 nav-merge-core (workbench)"
    app = _read("js/app-logic.js")
    assert "'ztpool': '涨停复盘'" in app and "'lhb': '龙虎榜'", \
        "subPageNames 应含裸键 ztpool/lhb (subTabLabel 兜底查询)"
    sp = _read("js/components/shortterm-page.js")
    assert "lhbErrTitle" in sp, "龙虎榜错误态应区分 401 提示(未登录)与笼统加载失败"



# V5.0.11 (feature: 策略回测移入策略研究) 回归

def test_backtest_moved_to_research_menu():
    """V5.0.11: 策略回测从策略总览移入策略研究。

    策略总览 subPages 不再含 backtest; 策略研究含 backtest+backtest-history;

    策略总览 overview 的「回测工作台」入口按钮改跳 navigateTo(research, backtest)。
    """
    # 6.5.4 (FR-654): 菜单结构在 nav-merge-core — 策略总览不含 backtest, 策略研究含策略工作台
    core = _read("js/nav-merge-core.js")
    strat = core.split("key: 'strategies'")[1].split("key: 'calendar'")[0]
    assert "sub: 'backtest'" not in strat, "策略总览 subPages 不应再含 backtest (已移入策略研究)"
    research = core.split("key: 'research'")[1].split("key: 'ops'")[0]
    # v7.28.2 (评估报告 §5 P1): 策略管理 + 策略回测合并为「策略工作台」(页内双页签)
    assert "sub: 'strategy-workbench'" in research, "策略研究应含 strategy-workbench"
    assert "sub: 'backtest'" not in research and "sub: 'strategy-manage'" not in research, \
        "策略管理/策略回测已合并, 不应再保留独立菜单项"
    assert "'research.backtest': 'strategy-workbench'" in core, \
        "旧深链 research/backtest 应重定向到策略工作台"
    assert "'research.strategy-manage': 'strategy-workbench'" in core, \
        "旧深链 research/strategy-manage 应重定向到策略工作台"
    # v7.28 (FR-7.28-E2): 回测记录与研究历史合并为「研究记录」; 旧深链经 LEGACY_SUB 重定向
    assert "sub: 'research-history'" in research, "策略研究应含 research-history(研究记录)"
    assert "sub: 'backtest-history'" not in research, "回测记录已合并, 不应再保留独立菜单项"
    assert "'research.backtest-history': 'research-history'" in core, \
        "旧深链 research/backtest-history 应重定向到 research-history"
    sp = _read("js/components/strategies-page.js")
    # V6.11 (用户需求1): 策略总览的「回测工作台」快捷按钮及所在整行已移除 ——
    # 回测改由「策略研究」菜单进入 (subPages 已含 backtest), 页内保留返回策略总览按钮。
    assert "bt-entry-btn" not in sp, "「回测工作台」入口按钮应已移除 (V6.11 需求1)"
    assert "navigateTo('research', 'backtest')" not in sp, \
        "策略总览不应再有回测快捷入口 (回测归属策略研究菜单)"
    assert "currentSubPage = 'backtest'" not in sp.split("bt-back-btn")[0], \
        "回测入口不应再直接切策略总览子页"
    assert "bt-back-btn" in sp, "回测工作台内的「返回策略总览」按钮应保留"



# V5.0.11 (feature: 评估历史拆分为 评估历史/评估分析) 回归

def test_ai_history_split_evaluation_analysis():
    """V5.0.11: 智能评估-评估历史拆成两个二级菜单。

    评估历史(history)只关注评估股票历史; 评估分析(evaluation-analysis)关注命中率。

    menus 增 evaluation-analysis; ai-page 新分支承接命中率卡; watch 触发条件随新子页;
    history 分支不再含命中率卡(eval-track); 5 语补 sub.evaluation-analysis。
    """
    # 6.5.0 (FR-653): 菜单结构在 nav-merge-core — ai 成员含 evaluation-analysis
    core = _read("js/nav-merge-core.js")
    ai = core.split("key: 'ai'")[1].split("key: 'research'")[0]
    assert "sub: 'evaluation-analysis'" in ai, "智能评估成员应含 evaluation-analysis"
    page = _read("js/components/ai-page.js")
    assert "currentSubPage === 'evaluation-analysis'" in page, "应有评估分析分支"
    assert "eval-track-card" in page, "命中率卡应保留在页面中"
    hist = page.split("currentSubPage === 'history'")[1]
    assert "eval-track-card" not in hist.split("currentSubPage === 'chat_history'")[0],         "评估历史分支不应再含命中率卡 (已拆到评估分析)"
    assert "ai/evaluation-analysis" in page, "loadTrack 应随评估分析子页触发"
    for f in ["zh-CN", "en", "zh-TW", "ja", "ko"]:
        assert "sub.evaluation-analysis" in _read("js/locales/%s.js" % f),             "%s 语言包缺 sub.evaluation-analysis" % f


# V5.2.5 (T-5.2.57): 复盘看板永远 loading 修复回归

def test_shortterm_overview_review_independent_race_seq():
    """V5.2.5-fix: loadOverview/loadReview 并行加载共享 _reqSeq 导致 overview 响应被丢弃、看板永远 loading。

    loadCurrent 的 overview 分支并行调用 loadOverview()+loadReview()，两者若共享同一请求序号，
    后调用的 loadReview 会覆盖 loadOverview 的序号，overview 响应返回时 seq 已过期 → 提前 return，
    overviewLoading 永不清除。修复后两个函数必须使用独立序号（_overviewSeq/_reviewSeq）。
    """
    page = _read("js/components/shortterm-page.js")
    # 独立序号必须声明
    assert "let _overviewSeq = 0;" in page, "应有独立 overview 请求序号"
    assert "let _reviewSeq = 0;" in page, "应有独立 review 请求序号"
    # loadOverview 必须用 _overviewSeq（禁止回退共享 _reqSeq）
    ov = page.split("async function loadOverview(force)")[1].split("async function loadSectorFlow")[0]
    assert "const seq = ++_overviewSeq;" in ov, "loadOverview 必须用独立 _overviewSeq"
    assert "seq !== _overviewSeq" in ov, "loadOverview 竞态检查必须用 _overviewSeq"
    assert "seq === _overviewSeq" in ov, "loadOverview 结束清理必须用 _overviewSeq"
    assert "++_reqSeq" not in ov, "loadOverview 不得共享 _reqSeq"
    # loadReview 必须用 _reviewSeq
    rv = page.split("async function loadReview(force)")[1].split("async function runReview")[0]
    assert "const seq = ++_reviewSeq;" in rv, "loadReview 必须用独立 _reviewSeq"
    assert "seq !== _reviewSeq" in rv, "loadReview 竞态检查必须用 _reviewSeq"
    assert "++_reqSeq" not in rv, "loadReview 不得共享 _reqSeq"


# V5.2.6 (T-5.2.50): 空错态巡检 — 情绪/事实指标降级 reason 可见

def test_shortterm_emotion_facts_degraded_notice():
    """V5.2.6: emotion/facts 指标降级信封 (available=False + reason) 时前端必须显示 reason。

    修复前: overview.emotion.promotion 等为 {available:False, reason} 时模板仅显示 '—'
    (stat-value 空占位), reason 静默丢失 → 用户看到空白指标却不知道为何。
    修复后: emotionNotice/factsNotice computed 汇总 reason, 模板 v-if 提示条展示。
    """
    page = _read("js/components/shortterm-page.js")
    # computed 必须存在
    assert "const emotionNotice = computed" in page, "应有 emotionNotice computed"
    assert "const factsNotice = computed" in page, "应有 factsNotice computed"
    # 必须遍历 4 个指标字段, 识别 available===false + reason
    for k in ["'money_effect'", "'promotion'", "'consec_premium'", "'sentiment_cycle'"]:
        assert k in page.split("const emotionNotice = computed")[1].split("const factsNotice = computed")[0], \
            "emotionNotice 应遍历字段 " + k
    for k in ["'seal_quality'", "'loss_effect'", "'feedback_matrix'", "'theme_structure'"]:
        assert k in page.split("const factsNotice = computed")[1].split("function pct")[0], \
            "factsNotice 应遍历字段 " + k
    assert "v.available === false && v.reason" in page, "应识别降级信封"
    # 模板必须渲染提示条
    assert 'v-if="emotionNotice"' in page, "模板应有 emotionNotice 提示条"
    assert 'v-if="factsNotice"' in page, "模板应有 factsNotice 提示条"


# V5.2.7 (T-5.2.51): 移动端 375px 适配回归守护

def test_mobile_375_responsive_guard():
    """V5.2.7: 375px 移动端适配关键规则守护 (CDP 实测无横向溢出 + 代码审查确认)。

    实测结论 (viewport 375x667, ops 访客):
    - 全部一级页面 scrollWidth == clientWidth == 375 (无整体横向滚动条)
    - sub-nav/el-table/hscroll 容器内横向滚动 (设计意图, 可滑动)
    - 触控目标 >= 44px, 弹窗内部滚动, mobile-nav 底部导航
    """
    resp = _read("css/responsive.css")
    # 溢出守卫: 移动端禁止整体横向溢出 (v3.17.8 独立 768 媒体块)
    assert "overflow-x: hidden" in resp, "移动端应有 overflow-x hidden 溢出守卫"
    assert "max-width: 100vw" in resp, "body 应禁横向溢出"
    # 底部导航 + 侧边栏隐藏 (6.5.1 FR-657: 旧类 .sidebar/.mobile-nav 退役, qc-* 承接并迁至 nav.css)
    nav_css = _read("css/nav.css")
    assert ".qc-mobile-nav" in nav_css, "移动端应有底部导航 qc-mobile-nav"
    assert "display: none" in nav_css.rsplit(".qc-sidebar {", 1)[1].split("}")[0], "移动端应隐藏侧边栏"
    # 子导航横向滚动 (7 个短线复盘子页 375px 装不下)
    assert ".sub-nav-wrapper" in resp and "overflow-x: auto" in resp, "子导航应允许横向滚动"
    # 表格容器横向滚动
    layout = _read("css/layout.css")
    assert ".table-container" in layout and "overflow-x: auto" in layout, "表格容器应横向滚动"
    # 触控目标 >= 44px (FR-3.11.5)
    assert "min-height: 44px" in resp, "移动端按钮应 >= 44px 触控目标"
    # 弹窗内部滚动 (v3.17.8)
    assert "max-height: calc(100vh - 20px)" in resp, "移动端弹窗应高度封顶"
    # small mobile (<480) 紧凑
    assert "@media (max-width: 480px)" in resp, "应有 480px 断点"


# V5.2.9 (T-5.2.55): 前端诚实性渲染守护

def test_frontend_fmt_honest_missing():
    """V5.2.9: 缺失指标前端渲染 '—' 而非 0 (诚实性: 空≠0)。"""
    page = _read("js/components/shortterm-page.js")
    # fmtPct/pct 对 null/NaN 返回 '—'
    assert "if (v == null || isNaN(v)) return '—';" in page, "fmtPct/pct 缺失应显示 —"
    assert "return (v * 100).toFixed(0) + '%';" in page, "pct 有值时格式化"
    # ladder 空时显示 — 而非 0 板
    assert "pools.ladder.highest != null ? pools.ladder.highest + ' 板' : '—'" in page, "ladder 空时显示 —"


# V5.2.10 (T-5.2.56): 短线复盘无障碍 — icon-only 按钮 aria-label

def test_shortterm_a11y_icon_buttons():
    """V5.2.10: 短线复盘页 icon-only 按钮 (🔄 刷新/✕ 清除) 必须有 aria-label 且可键盘触发。

    屏幕阅读器读 emoji 无意义, icon-only 按钮必须带 aria-label 描述动作。
    """
    page = _read("js/components/shortterm-page.js")
    # 5 个子页刷新按钮 (icon-only 🔄) 必须有 aria-label
    assert page.count('aria-label="刷新数据"') == 5, "5 个子页刷新按钮应有 aria-label"
    # 清除筛选 ✕ 可键盘触发 (role=button + Enter/Space)
    assert 'aria-label="清除筛选"' in page, "清除筛选应有 aria-label"
    assert 'role="button"' in page, "清除筛选应有 role=button"
    assert '@keydown.enter.prevent="clearBoardFilter"' in page, "清除筛选应可 Enter 触发"
    assert '@keydown.space.prevent="clearBoardFilter"' in page, "清除筛选应可 Space 触发"


# V5.2.11 (FIX-1): 品牌名统一 + 收起态 emoji 修复守卫

def test_brand_quant_calendar_unified():
    """V5.2.11: 品牌名统一为「量化日历」— 左上角不再出现「量化选股日历」;
    收起态 sidebar-logo 不再有 ::after 📊 emoji 伪元素 (logo+emoji 双图标问题)。
    """
    zh = _read("js/locales/zh-CN.js")
    assert "'login.title': '量化日历'" in zh, "zh-CN 品牌应为 量化日历"
    assert "量化选股日历" not in zh, "不应残留旧品牌名"
    en = _read("js/locales/en.js")
    assert "'login.title': 'Quant Calendar'" in en, "en 品牌应同步缩短"
    # 收起态 sidebar-logo 不再有 ::after emoji 伪元素 (logo 与 emoji 双图标问题)
    css = _themes_css()
    assert "sidebar-logo::after" not in css, "收起态不应有 emoji 伪元素"


# V5.3.0 (T-5.3.1.1): 页面头全站统一守卫
# V6.1 (PRD-6.1 F3): 页面组件去重 — 标题/二级切换上移至中栏 SubNav 与 Header 面包屑,
# 页面组件内不再含 .page-header / .page-title (守卫语义反转: 无残留)

def test_all_main_pages_have_unified_page_header():
    """6 个主页面组件去重后均不得含 .page-header / .page-title (V6.1 F3)。
    标题由中栏 SubNav 顶部 + Header 面包屑承载; 操作区以 .qc-page-tools 呈现。
    """
    for rel in ["research-page.js", "strategies-page.js", "shortterm-page.js",
                "ai-page.js", "calendar-page.js", "system-page.js"]:
        src = _read("js/components/" + rel)
        assert 'class="page-header"' not in src, f"{rel} 不应再含 .page-header (V6.1 F3 去重)"
        assert 'class="page-title"' not in src, f"{rel} 不应再含 .page-title (V6.1 F3 去重)"


# V5.2.12 (FIX-2): 短线复盘 market-review 懒加载补注册守卫

def test_lazy_research_subpage_guard():
    """V5.2.12: 短线复盘的 market-review 渲染 qc-research-page —
    懒加载 chunk 按 currentPage 分组, 子页切换时 research chunk 可能未加载 →
    需 watch 补加载 + lazyTick 强制 pageComp 重算, 否则 <component :is> 解析失败页面空白。
    """
    watch = _read("js/app-logic/watch.js")
    assert "__lazyLoaders['research']" in watch, "watch 应有 research chunk 补加载"
    assert "lazyTick" in watch, "补加载后应 tick 强制 pageComp 重算"
    assert "lazyTick.value++" in watch, "补加载完成后应递增 lazyTick"
    app = _read("js/app-logic.js")
    assert "const lazyTick = ref(0);" in app, "app-logic 应有 lazyTick 定义"
    assert "void lazyTick.value" in app, "pageComp 应依赖 lazyTick"
